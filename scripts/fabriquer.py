"""Fabrique une vidéo verticale « Et si ? » à partir d'un fichier histoire.json.

Usage :
    python scripts/fabriquer.py stories/enfants-adultes/histoire.json --sortie sortie/enfants-adultes.mp4
    (ajouter --hors-ligne pour tester l'image sans voix)
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dessin  # noqa: E402
import musique  # noqa: E402
import nuit  # noqa: E402
import seul  # noqa: E402
import voix  # noqa: E402
import zombie  # noqa: E402

FPS = 60
PAUSE = 0.55        # silence entre deux scènes (s)
FIN = 1.6           # temps laissé à la fin (s)
FONDU = 0.4         # durée du fondu entre deux scènes (s)
SR = voix.SR
L, H = dessin.L, dessin.H
Y_SOUS_TITRES = 820


def doux(x):
    """Courbe d'accélération douce (ease-in-out)."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def sortie_douce(x):
    """Ralentit en arrivant (ease-out)."""
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def rebond_sortie(x):
    """Petit dépassement puis retour (ease-out-back) pour l'effet « pop »."""
    x = min(1.0, max(0.0, x))
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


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
    lignes, ligne, larg = [], [], 0
    for i, w in enumerate(largeurs):
        if ligne and larg + esp + w > 960:
            lignes.append(ligne)
            ligne, larg = [], 0
        ligne.append(i)
        larg += w + (esp if len(ligne) > 1 else 0)
    lignes.append(ligne)
    h_ligne = 120
    img = Image.new("RGBA", (1040, h_ligne * len(lignes) + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for n, ligne in enumerate(lignes):
        total = sum(largeurs[i] for i in ligne) + esp * (len(ligne) - 1)
        x = (1040 - total) / 2
        for i in ligne:
            m = bloc["mots"][i]
            actif = m["debut"] <= t < m["fin"] + 0.08
            y = 20 + n * h_ligne
            d.text((x + 5, y + 8), mots[i], font=f, fill=(0, 0, 0, 110), stroke_width=11, stroke_fill=(0, 0, 0, 110))
            d.text((x, y), mots[i], font=f, fill="#ffe14d" if actif else "#ffffff",
                   stroke_width=11, stroke_fill="#000000")
            x += largeurs[i] + esp
    # apparition « pop » douce + fondu
    age = t - bloc["debut"]
    zoom = 0.82 + 0.18 * rebond_sortie(age / 0.2)
    img = img.resize((max(1, int(img.width * zoom)), max(1, int(img.height * zoom))), Image.BILINEAR)
    if age < 0.08:
        alpha = img.getchannel("A").point(lambda a: int(a * age / 0.08))
        img.putalpha(alpha)
    return img


def badge(texte):
    """Petite étiquette « JOUR 7 » en haut de l'écran."""
    f = dessin.police(54)
    w = int(f.getlength(texte)) + 90
    img = Image.new("RGBA", (w + 12, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 12, w + 8, 106], radius=46, fill=(0, 0, 0, 100))
    d.rounded_rectangle([0, 0, w, 94], radius=46, fill="#111111", outline="#ffd23f", width=6)
    d.text((45, 14), texte, font=f, fill="#ffd23f")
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
    img = Image.new("RGBA", (980, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 14, 979, h + 13], radius=36, fill=(0, 0, 0, 90))  # ombre
    d.rounded_rectangle([0, 0, 959, h - 1], radius=36, fill="#ffffff", outline="#000000", width=8)
    for i, l in enumerate(lignes):
        d.text((480 - f.getlength(l) / 2, 25 + i * 80), l, font=f, fill="#111111")
    return img


# --------------------------------------------------------------------- scène
def dessiner_scene(scene, n, cache, t_local, duree):
    fond, devant = cache[scene["decor"]]
    img = fond.copy()
    d = ImageDraw.Draw(img, "RGBA")
    prog = min(1.0, t_local / max(duree, 0.1))

    if scene["decor"] == "ville":
        dessin.nuages(d, t_local + n * 7)
    if scene["decor"] in seul.DECORS:
        seul.arriere(img, d, scene, t_local, prog)
    if scene["decor"] in zombie.DECORS:
        zombie.fond(img, scene["decor"], t_local + n * 3)

    for obj in scene.get("objets", []):
        if obj["type"] == "bus":
            x = (obj["x0"] + (obj["x1"] - obj["x0"]) * sortie_douce(prog * 1.5)) * L
            calque, pos = dessin.dessiner_bus(d, x, t_local)
            img.paste(calque, pos, calque)
            d = ImageDraw.Draw(img, "RGBA")
        elif obj["type"] == "telescope":
            nuit.dessiner_telescope(d, obj["x"])
        elif obj["type"] == "helico":
            zombie.dessiner_helico(img, obj["x"], t_local)
            d = ImageDraw.Draw(img, "RGBA")

    persos = sorted(scene.get("personnages", []),
                    key=lambda p: (p.get("plan", 0), -dessin.PERSOS[p["type"]].get("echelle", 1)))
    lampes = []
    for p in persos:
        spec = {**dessin.PERSOS[p["type"]], **p.get("style", {})}
        if "x0" in p:
            avance = prog * 1.5
            x = p["x0"] + (p["x1"] - p["x0"]) * sortie_douce(avance)
            anim = p.get("anim", "marche") if avance < 0.92 else "idle"
        else:
            x, anim = p["x"], p.get("anim", "idle")
        decal = sum(map(ord, p["type"])) % 100 / 37  # décale les animations entre persos
        s = dessin.dessiner_perso(d, x * L, dessin.SOL, spec, t_local + decal, anim,
                                  p.get("expression", spec.get("expression", "normal")), p.get("taille", 1.0))
        if p.get("pupitre"):
            dessin.dessiner_pupitre(d, x * L, s)
        if p.get("lampe"):
            lampes.append((x * L + (dessin.TRONC_L / 2 + dessin.BRAS_L) * s,
                           dessin.SOL - (dessin.MEMBRE_H + dessin.TRONC_H * 0.45) * s, s))

    if devant is not None:
        img.paste(devant, (0, 0), devant)

    decor = scene["decor"]
    if decor in nuit.VOILE:  # ambiance de nuit : on assombrit, puis on ajoute les lumières
        img = Image.blend(img, nuit.BLEU_NUIT, nuit.VOILE[decor])
    if decor in zombie.VOILE:
        img = Image.blend(img, nuit.BLEU_NUIT, zombie.VOILE[decor])
    if decor in zombie.DECORS:
        zombie.effets(img, decor, t_local + n * 3, prog)
    if decor in nuit.NUIT or (lampes and decor in zombie.DECORS):
        nuit.lumieres(img, decor, t_local + n * 3, prog, lampes)
    if decor in seul.DECORS:
        img = seul.avant(img, scene, t_local, prog, duree)

    # caméra : lent zoom avant + léger travelling, sens alterné à chaque scène
    e = doux(prog)
    tx, ty, dz = seul.tremblement(scene, t_local)
    if scene.get("secousse"):  # tremblement de caméra (alarme, impact, hélico)
        f = scene["secousse"]
        tx += f * 14 * (math.sin(t_local * 37) + 0.6 * math.sin(t_local * 23 + 1))
        ty += f * 14 * (math.sin(t_local * 31 + 2) + 0.6 * math.sin(t_local * 19))
        dz += 0.03
    z = 1.0 + scene.get("zoom", 0.07) * e + dz
    sens = 1 if n % 2 == 0 else -1
    cw, ch = L / z, H / z
    x0 = (L - cw) / 2 + sens * (L - cw) * 0.35 * (e - 0.5)
    y0 = (H - ch) * 0.62
    x0 = min(max(0.0, x0 + tx), L - cw)
    y0 = min(max(0.0, y0 + ty), H - ch)
    img = img.resize((L, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    return seul.finale(img, scene, t_local, duree)


# --------------------------------------------------------------------- principal
def fabriquer(chemin_histoire, sortie, hors_ligne=False):
    histoire = json.loads(Path(chemin_histoire).read_text(encoding="utf-8"))
    if histoire.get("format") == "gameplay":  # histoires d'horreur sur fond de parcours
        import horreur
        return horreur.fabriquer_video(chemin_histoire, sortie, hors_ligne)
    tmp = Path(tempfile.mkdtemp(prefix="etsi_"))
    voix_nom = histoire.get("voix", "fr-FR-RemyMultilingualNeural")
    vitesse = histoire.get("vitesse", "+0%")
    hauteur = histoire.get("hauteur", "+0Hz")
    duree_min = float(histoire.get("duree_min", 0))

    print("1/4 Voix off…")
    pistes = [voix.scene_audio(sc["texte"], sc.get("voix", voix_nom), sc.get("vitesse", vitesse), sc.get("hauteur", hauteur), tmp, n, hors_ligne)
              for n, sc in enumerate(histoire["scenes"])]
    nb = len(pistes)
    debut_voix = 0.4
    base = debut_voix + sum(len(s) / SR + PAUSE for s, _ in pistes) + FIN
    bonus = max(0.0, duree_min - base) / nb  # allonge les pauses si la vidéo est trop courte

    morceaux, scenes, tous_mots, t = [np.zeros(int(debut_voix * SR), dtype=np.float32)], [], [], debut_voix
    for n, (signal, mots) in enumerate(pistes):
        duree = len(signal) / SR + PAUSE + bonus + (FIN if n == nb - 1 else 0) + histoire["scenes"][n].get("rallonge", 0)
        scenes.append({**histoire["scenes"][n], "debut": t if n else 0.0, "duree": duree + (t if n == 0 else 0)})
        for m in mots:
            tous_mots.append({**m, "debut": m["debut"] + t, "fin": m["fin"] + t, "scene": n})
        morceaux.append(signal)
        morceaux.append(np.zeros(int((duree - len(signal) / SR) * SR), dtype=np.float32))
        t += duree
    narration = np.concatenate(morceaux)
    if not hors_ligne:
        narration = voix.embellir(narration, tmp)
    duree_totale = len(narration) / SR
    print(f"   durée : {duree_totale:.1f} s")

    print("2/4 Musique et effets…")
    if histoire.get("musique"):
        fichier = Path(chemin_histoire).parent / histoire["musique"]
        brut = tmp / "musique.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(fichier),
                        "-t", str(duree_totale), "-ac", "1", "-ar", str(SR), str(brut)], check=True)
        fond_musical = voix._lire_wav(brut)
    else:
        fond_musical = musique.generer(duree_totale, histoire.get("ambiance", "douce"))
    fond_musical = np.pad(fond_musical, (0, max(0, len(narration) - len(fond_musical))))[: len(narration)]
    fond_musical = seul.couper_musique(fond_musical, scenes, SR)
    v = histoire.get("volume_musique", 1.0)
    fond_musical = musique.baisser_sous_voix(fond_musical, narration, fort=0.20 * v, doux=0.075 * v)
    mix = narration + fond_musical
    for n, sc in enumerate(scenes[1:], start=1):  # whoosh à chaque changement de scène
        w = musique.whoosh(graine=n) * 0.07
        a = max(0, int((sc["debut"] - 0.2) * SR))
        mix[a:a + len(w)] += w[: len(mix) - a]
    gains = {"vent": 0.10, "feu": 0.12, "reveil": 0.09, "tension": 0.16,
             "alarme": 0.022, "grognements": 0.13, "conserve": 0.15, "helico": 0.045, **seul.GAINS}
    for n, sc in enumerate(scenes):  # sons d'ambiance de chaque scène
        if sc.get("son"):
            bruit = (seul.son if sc["son"] in seul.SONS else musique.son)(sc["son"], sc["duree"], graine=n) * gains.get(sc["son"], 0.1)
            a = int(sc["debut"] * SR)
            mix[a:a + len(bruit)] += bruit[: max(0, len(mix) - a)]
    mix /= max(1.0, np.abs(mix).max() / 0.98)
    audio = tmp / "audio.wav"
    voix.ecrire_wav(audio, mix)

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
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-shortest", "-movflags", "+faststart", str(sortie)],
        stdin=subprocess.PIPE)

    nb_images = int(duree_totale * FPS)
    i_scene, i_bloc, badges = 0, 0, {}
    for f in range(nb_images):
        t = f / FPS
        while i_scene + 1 < len(scenes) and t >= scenes[i_scene + 1]["debut"]:
            i_scene += 1
        sc = scenes[i_scene]
        t_local = t - sc["debut"]
        img = dessiner_scene(sc, i_scene, cache, t_local, sc["duree"])
        if i_scene > 0 and t_local < FONDU:  # fondu enchaîné avec la scène d'avant
            prec = scenes[i_scene - 1]
            avant = dessiner_scene(prec, i_scene - 1, cache, prec["duree"] + t_local, prec["duree"])
            img = Image.blend(avant, img, doux(t_local / FONDU))

        if i_scene == 0:  # titre en haut pendant la première scène, avec apparition douce
            a = rebond_sortie(t / 0.5)
            tw = titre.resize((max(1, int(titre.width * (0.85 + 0.15 * a))), max(1, int(titre.height * (0.85 + 0.15 * a)))))
            if t > sc["duree"] - 0.4:
                tw.putalpha(tw.getchannel("A").point(lambda v: int(v * max(0, (sc["duree"] - t) / 0.4))))
            img.paste(tw, ((L - tw.width) // 2, 170), tw)
        if sc.get("etiquette"):
            if sc["etiquette"] not in badges:
                badges[sc["etiquette"]] = badge(sc["etiquette"])
            b = badges[sc["etiquette"]]
            k = 0.75 + 0.25 * rebond_sortie((t_local - FONDU * 0.5) / 0.35)
            bw = b.resize((max(1, int(b.width * k)), max(1, int(b.height * k))))
            img.paste(bw, ((L - bw.width) // 2, 330 - bw.height // 2), bw)
        while i_bloc + 1 < len(blocs) and t >= blocs[i_bloc + 1]["debut"]:
            i_bloc += 1
        if blocs and blocs[i_bloc]["debut"] <= t < blocs[i_bloc]["fin"]:
            st = image_sous_titre(blocs[i_bloc], t)
            img.paste(st, ((L - st.width) // 2, sc.get("y_sous_titres", Y_SOUS_TITRES) - st.height // 2), st)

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
