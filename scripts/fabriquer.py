"""Fabrique une vidéo verticale « Et si ? » à partir d'un fichier histoire.json.

Usage :
    python scripts/fabriquer.py stories/enfants-adultes/histoire.json --sortie sortie/enfants-adultes.mp4
    (ajouter --hors-ligne pour tester l'image sans voix)
"""
import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dessin  # noqa: E402
import musique  # noqa: E402
import voix  # noqa: E402

FPS = 30
PAUSE = 0.45        # silence entre deux scènes (s)
FIN = 1.4           # temps laissé à la fin (s)
SR = voix.SR
L, H = dessin.L, dessin.H
Y_SOUS_TITRES = 820


# --------------------------------------------------------------------- sous-titres
def decouper(mots, max_mots=3, max_car=16):
    """Regroupe les mots en petits blocs de 1 à 3 mots."""
    blocs, courant = [], []
    for m in mots:
        texte = " ".join(x["mot"] for x in courant + [m])
        if courant and (len(courant) >= max_mots or len(texte) > max_car
                        or m["debut"] - courant[-1]["fin"] > 0.35):
            blocs.append(courant)
            courant = []
        courant.append(m)
        if m.get("coupure"):
            blocs.append(courant)
            courant = []
    if courant:
        blocs.append(courant)
    for i, b in enumerate(blocs):
        b_fin = blocs[i + 1][0]["debut"] if i + 1 < len(blocs) else b[-1]["fin"] + 0.4
        blocs[i] = {"mots": b, "debut": b[0]["debut"], "fin": min(b_fin, b[-1]["fin"] + 0.6)}
    return blocs


def image_sous_titre(bloc, t):
    f = dessin.police(96)
    mots = [m["mot"].upper() for m in bloc["mots"]]
    esp = 26
    largeurs = [f.getlength(m) for m in mots]
    # retour à la ligne si trop large
    lignes, ligne, larg = [], [], 0
    for i, w in enumerate(largeurs):
        if ligne and larg + esp + w > 960:
            lignes.append(ligne)
            ligne, larg = [], 0
        ligne.append(i)
        larg += w + (esp if len(ligne) > 1 else 0)
    lignes.append(ligne)
    h_ligne = 120
    img = Image.new("RGBA", (1040, h_ligne * len(lignes) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for n, ligne in enumerate(lignes):
        total = sum(largeurs[i] for i in ligne) + esp * (len(ligne) - 1)
        x = (1040 - total) / 2
        for i in ligne:
            m = bloc["mots"][i]
            actif = m["debut"] <= t < m["fin"] + 0.08
            d.text((x, 20 + n * h_ligne), mots[i], font=f, fill="#ffe14d" if actif else "#ffffff",
                   stroke_width=11, stroke_fill="#000000")
            x += largeurs[i] + esp
    # petit effet « pop » quand le bloc apparaît
    age = t - bloc["debut"]
    zoom = 1.0 + 0.18 * max(0.0, 1 - age / 0.12)
    if zoom > 1.001:
        img = img.resize((int(img.width * zoom), int(img.height * zoom)), Image.BILINEAR)
    return img


def bandeau_titre(titre):
    f = dessin.police(58)
    mots, lignes, ligne = titre.upper().split(), [], ""
    for m in mots:
        essai = (ligne + " " + m).strip()
        if f.getlength(essai) > 860 and ligne:
            lignes.append(ligne)
            ligne = m
        else:
            ligne = essai
    lignes.append(ligne)
    h = 80 * len(lignes) + 50
    img = Image.new("RGBA", (960, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 959, h - 1], radius=36, fill="#ffffff", outline="#000000", width=8)
    for i, l in enumerate(lignes):
        d.text((480 - f.getlength(l) / 2, 25 + i * 80), l, font=f, fill="#111111")
    return img


# --------------------------------------------------------------------- scène
def dessiner_scene(scene, cache, t_local, duree):
    fond, devant = cache[scene["decor"]]
    img = fond.copy()
    d = ImageDraw.Draw(img)
    prog = min(1.0, t_local / max(duree, 0.1))

    for obj in scene.get("objets", []):
        if obj["type"] == "bus":
            x = (obj["x0"] + (obj["x1"] - obj["x0"]) * min(1, prog * 1.6)) * L
            calque, pos = dessin.dessiner_bus(d, x, t_local)
            img.paste(calque, pos, calque)
            d = ImageDraw.Draw(img)

    persos = sorted(scene.get("personnages", []), key=lambda p: dessin.PERSOS[p["type"]].get("echelle", 1), reverse=True)
    for p in persos:
        spec = {**dessin.PERSOS[p["type"]], **p.get("style", {})}
        if "x0" in p:
            x = p["x0"] + (p["x1"] - p["x0"]) * min(1, prog * 1.5)
            anim = p.get("anim", "marche") if prog * 1.5 < 1 else "idle"
        else:
            x, anim = p["x"], p.get("anim", "idle")
        decal = sum(map(ord, p["type"])) % 100 / 37  # décale les animations entre persos
        s = dessin.dessiner_perso(d, x * L, dessin.SOL, spec, t_local + decal, anim,
                                  p.get("expression", "normal"), p.get("taille", 1.0))
        if p.get("pupitre"):
            dessin.dessiner_pupitre(d, x * L, s)

    if devant is not None:
        img.paste(devant, (0, 0), devant)

    # zoom caméra : petit « punch » au début de chaque scène puis lent zoom avant
    z = 1.0 + 0.045 * prog + 0.07 * max(0.0, 1 - t_local / 0.3) ** 2
    cw, ch = L / z, H / z
    x0, y0 = (L - cw) / 2, (H - ch) * 0.62
    return img.resize((L, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# --------------------------------------------------------------------- principal
def fabriquer(chemin_histoire, sortie, hors_ligne=False):
    histoire = json.loads(Path(chemin_histoire).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="etsi_"))
    voix_nom = histoire.get("voix", "fr-FR-HenriNeural")
    vitesse = histoire.get("vitesse", "+0%")

    print("1/4 Voix off…")
    morceaux, scenes, tous_mots, t = [], [], [], 0.3
    morceaux.append(np.zeros(int(0.3 * SR), dtype=np.float32))
    for n, sc in enumerate(histoire["scenes"]):
        signal, mots = voix.scene_audio(sc["texte"], voix_nom, vitesse, tmp, n, hors_ligne)
        duree = len(signal) / SR + PAUSE + (FIN if n == len(histoire["scenes"]) - 1 else 0)
        scenes.append({**sc, "debut": t, "duree": duree})
        for m in mots:
            tous_mots.append({**m, "debut": m["debut"] + t, "fin": m["fin"] + t, "scene": n})
        morceaux.append(signal)
        morceaux.append(np.zeros(int((duree - len(signal) / SR) * SR), dtype=np.float32))
        t += duree
    narration = np.concatenate(morceaux)
    duree_totale = len(narration) / SR
    print(f"   durée : {duree_totale:.1f} s")

    print("2/4 Musique…")
    if histoire.get("musique"):
        fichier = Path(chemin_histoire).parent / histoire["musique"]
        brut = tmp / "musique.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(fichier),
                        "-t", str(duree_totale), "-ac", "1", "-ar", str(SR), str(brut)], check=True)
        fond_musical = voix._lire_wav(brut)
    else:
        fond_musical = musique.generer(duree_totale)
    fond_musical = np.pad(fond_musical, (0, max(0, len(narration) - len(fond_musical))))[: len(narration)]
    mix = narration * 0.95 + fond_musical * histoire.get("volume_musique", 0.13)
    mix /= max(1.0, np.abs(mix).max() / 0.98)
    audio = tmp / "audio.wav"
    with wave.open(str(audio), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    print("3/4 Images + montage…")
    blocs = []
    for n in range(len(scenes)):
        blocs += decouper([m for m in tous_mots if m["scene"] == n])
    cache = {sc["decor"]: dessin.decor(sc["decor"]) for sc in scenes}
    titre = bandeau_titre(histoire["titre"])

    Path(sortie).parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(FPS), "-i", "-",
         "-i", str(audio),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(sortie)],
        stdin=subprocess.PIPE)

    nb_images = int(duree_totale * FPS)
    i_scene, i_bloc = 0, 0
    for f in range(nb_images):
        t = f / FPS
        while i_scene + 1 < len(scenes) and t >= scenes[i_scene + 1]["debut"]:
            i_scene += 1
        sc = scenes[i_scene]
        img = dessiner_scene(sc, cache, t - sc["debut"], sc["duree"])

        if i_scene == 0:  # titre en haut pendant la première scène
            img.paste(titre, ((L - titre.width) // 2, 170), titre)
        while i_bloc + 1 < len(blocs) and t >= blocs[i_bloc + 1]["debut"]:
            i_bloc += 1
        if blocs and blocs[i_bloc]["debut"] <= t < blocs[i_bloc]["fin"]:
            st = image_sous_titre(blocs[i_bloc], t)
            img.paste(st, ((L - st.width) // 2, Y_SOUS_TITRES - st.height // 2), st)

        ff.stdin.write(img.tobytes())
        if f % (FPS * 10) == 0:
            print(f"   {t:5.1f} s / {duree_totale:.1f} s")
    ff.stdin.close()
    ff.wait()
    if ff.returncode != 0:
        sys.exit("ffmpeg a échoué")
    print(f"4/4 Terminé → {sortie}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("histoire")
    ap.add_argument("--sortie", default="sortie/video.mp4")
    ap.add_argument("--hors-ligne", action="store_true", help="sans voix (test de l'image)")
    a = ap.parse_args()
    fabriquer(a.histoire, a.sortie, a.hors_ligne)
