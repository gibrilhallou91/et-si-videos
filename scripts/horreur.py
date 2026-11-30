"""Histoires d'horreur racontées sur un fond « gameplay » (parcours au-dessus de la lave).

Une histoire utilise ce format quand son histoire.json contient "format": "gameplay".
Options de scène en plus de "texte", "voix", "vitesse", "hauteur" :
    "effet": "babyphone"   voix filtrée comme dans un babyphone, avec grésillement
    "son": "gresillement" | "berceuse" | "coeur" | "drone" | "boum"
    "sombre": 0.3          assombrit l'image pendant la scène (0 à 0.8)
    "choc": true           secousse + flash rouge au début de la scène
    "rallonge": 1.5        secondes de silence en plus après la phrase
"""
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
import fabriquer  # noqa: E402
import gameplay  # noqa: E402
import musique  # noqa: E402
import voix  # noqa: E402

FPS = 30
SR = voix.SR
L, H = gameplay.L, gameplay.H
PAUSE = 0.32
FIN = 1.8
Y_SOUS_TITRES = 760


# --------------------------------------------------------------------- sons
def _lisse(x, fen):
    return np.convolve(x, np.ones(fen) / fen, mode="same")


def effet_babyphone(signal, dossier, n):
    """Voix « radio » : bande étroite, petit écho et souffle."""
    brut, sortie = dossier / f"bb{n}_in.wav", dossier / f"bb{n}_out.wav"
    voix.ecrire_wav(brut, signal)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(brut), "-af",
                    "highpass=f=480,lowpass=f=3100,acompressor=threshold=-24dB:ratio=4:makeup=3,"
                    "aecho=0.8:0.6:45|90:0.22|0.12",
                    "-ac", "1", "-ar", str(SR), str(sortie)], check=True)
    s = voix._lire_wav(sortie)[: len(signal)]
    s = np.pad(s, (0, len(signal) - len(s)))
    rnd = np.random.default_rng(n)
    souffle = _lisse(rnd.standard_normal(len(s)), 3) * 0.018
    return (s * 0.9 + souffle).astype(np.float32)


def son(nom, duree, graine=0):
    rnd = np.random.default_rng(graine)
    n = int(duree * SR)
    t = np.arange(n) / SR
    if nom == "gresillement":  # crépitement de babyphone qui s'allume
        b = rnd.standard_normal(n)
        crepite = (rnd.random(n) < 0.004).astype(float) * rnd.uniform(-1, 1, n) * 6
        env = np.exp(-t / 1.6) * 0.8 + 0.2 * np.exp(-t / 6)
        s = (_lisse(b, 2) * 0.5 + _lisse(crepite, 4)) * env
    elif nom == "berceuse":  # fredonnement doux et lointain (mélodie originale)
        notes = [(659.3, .6), (587.3, .3), (523.3, .6), (587.3, .3), (659.3, .9), (493.9, .6),
                 (523.3, .3), (440.0, 1.2), (523.3, .6), (493.9, .3), (440.0, .6), (415.3, .3), (440.0, 1.6)]
        s = np.zeros(n)
        pos = 0.4
        for f, d in notes:
            a, b = int(pos * SR), min(n, int((pos + d * 1.15) * SR))
            if a >= n:
                break
            u = t[a:b] - t[a]
            vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * u)
            ph = 2 * np.pi * f / 2 * np.cumsum(vib) / SR
            ton = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph) + 0.08 * np.sin(5 * ph)
            env = np.minimum(1, u / 0.09) * np.exp(-u * 0.5) * np.clip((b / SR - t[a:b] + 0.01) / 0.12, 0, 1)
            s[a:b] += ton * env
            pos += d * 1.1
    elif nom == "coeur":  # battements de cœur sourds
        s = np.zeros(n)
        k = 0.3
        while k < duree:
            for dec, amp in ((0, 1.0), (0.23, 0.7)):
                a = int((k + dec) * SR)
                if a < n:
                    u = t[a:] - t[a]
                    s[a:] += amp * np.sin(2 * np.pi * 48 * u) * np.exp(-u * 18)
            k += 0.95
    elif nom == "drone":  # nappe grave inquiétante
        s = (np.sin(2 * np.pi * 55 * t) + np.sin(2 * np.pi * 55.7 * t) + 0.6 * np.sin(2 * np.pi * 77.8 * t)
             + 0.15 * np.sin(2 * np.pi * 1244 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t)))
        s *= np.minimum(1, t / 1.5)
    elif nom == "boum":  # coup grave au début de la scène
        boum = np.sin(2 * np.pi * (70 - 35 * np.minimum(t, 1)) * t) * np.exp(-t * 2.0)
        bruit = _lisse(rnd.standard_normal(n), 6) * np.exp(-t * 7) * 0.7
        s = 1.6 * boum + bruit
    else:
        return np.zeros(n, dtype=np.float32)
    s = s / max(1e-6, np.abs(s).max())
    f = min(n // 3, int(0.35 * SR))
    if f > 0:
        s[-f:] *= np.linspace(1, 0, f)
        if nom not in ("boum", "gresillement"):
            s[:f] *= np.linspace(0, 1, f)
    return s.astype(np.float32)


GAINS = {"gresillement": 0.16, "berceuse": 0.10, "coeur": 0.30, "drone": 0.13, "boum": 0.45}


# --------------------------------------------------------------------- image
def bandeau(titre):
    """Titre en haut : cadre noir, bord rouge sang."""
    f = dessin.police(64)
    mots, lignes, ligne = titre.upper().split(), [], ""
    for m in mots:
        essai = (ligne + " " + m).strip()
        if f.getlength(essai) > 840 and ligne:
            lignes.append(ligne)
            ligne = m
        else:
            ligne = essai
    lignes.append(ligne)
    h = 84 * len(lignes) + 56
    img = Image.new("RGBA", (980, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 14, 979, h + 15], radius=30, fill=(0, 0, 0, 120))
    d.rounded_rectangle([0, 0, 959, h - 1], radius=30, fill=(12, 8, 10, 235), outline="#d81f2a", width=8)
    for i, l in enumerate(lignes):
        d.text((480 - f.getlength(l) / 2, 26 + i * 84), l, font=f, fill="#ffffff")
    return img


def flash_rouge(img, force):
    if force <= 0:
        return img
    rouge = Image.new("RGB", img.size, (150, 0, 8))
    return Image.blend(img, rouge, min(0.6, force))


def secouer(img, t_local, duree=0.5):
    if t_local > duree:
        return img
    k = (1 - t_local / duree) ** 2
    dx = int(math.sin(t_local * 90) * 28 * k)
    dy = int(math.cos(t_local * 77) * 22 * k)
    z = 1.04
    cw, ch = L / z, H / z
    x0 = (L - cw) / 2 + dx
    y0 = (H - ch) / 2 + dy
    return img.resize((L, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


# --------------------------------------------------------------------- principal
def fabriquer_video(chemin_histoire, sortie, hors_ligne=False):
    histoire = json.loads(Path(chemin_histoire).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="horreur_"))
    voix_nom = histoire.get("voix", "fr-FR-RemyMultilingualNeural")
    vitesse = histoire.get("vitesse", "+0%")
    hauteur = histoire.get("hauteur", "+0Hz")
    sc_json = histoire["scenes"]

    print("1/4 Voix off…")
    pistes = []
    for n, sc in enumerate(sc_json):
        signal, mots = voix.scene_audio(sc["texte"], sc.get("voix", voix_nom), sc.get("vitesse", vitesse),
                                        sc.get("hauteur", hauteur), tmp, n, hors_ligne)
        pistes.append((signal, mots))

    debut_voix = 0.25
    morceaux, scenes, tous_mots, t = [np.zeros(int(debut_voix * SR), dtype=np.float32)], [], [], debut_voix
    for n, (signal, mots) in enumerate(pistes):
        sc = sc_json[n]
        duree = len(signal) / SR + sc.get("pause", PAUSE) + sc.get("rallonge", 0) + (FIN if n == len(pistes) - 1 else 0)
        scenes.append({**sc, "debut": t if n else 0.0, "duree": duree + (t if n == 0 else 0)})
        for m in mots:
            tous_mots.append({**m, "debut": m["debut"] + t, "fin": m["fin"] + t, "scene": n})
        morceaux.append(signal)
        morceaux.append(np.zeros(int((duree - len(signal) / SR) * SR), dtype=np.float32))
        t += duree
    narration = np.concatenate(morceaux)
    if not hors_ligne:
        narration = voix.embellir(narration, tmp)
        # l'effet babyphone s'applique après l'embellissement, sur la voix de la scène concernée
        for n, sc in enumerate(scenes):
            if sc.get("effet") == "babyphone":
                a = int(sc["debut"] * SR)
                b = min(len(narration), a + int(sc["duree"] * SR))
                narration[a:b] = effet_babyphone(narration[a:b], tmp, n)
    duree_totale = len(narration) / SR
    print(f"   durée : {duree_totale:.1f} s")

    print("2/4 Musique et effets…")
    fond_musical = musique.generer(duree_totale, histoire.get("ambiance", "mystere"))
    fond_musical = np.pad(fond_musical, (0, max(0, len(narration) - len(fond_musical))))[: len(narration)]
    fond_musical = fabriquer.seul.couper_musique(fond_musical, scenes, SR)
    vm = histoire.get("volume_musique", 0.8)
    fond_musical = musique.baisser_sous_voix(fond_musical, narration, fort=0.18 * vm, doux=0.065 * vm)
    mix = narration + fond_musical
    for n, sc in enumerate(scenes):
        sons = sc.get("son", [])
        for nom in ([sons] if isinstance(sons, str) else sons):
            debut = sc["debut"] + (sc.get("decalage_son", 0) if nom == "berceuse" else 0)
            if nom == "berceuse":  # après la phrase de la scène
                debut = sc["debut"] + sc["duree"] - sc.get("rallonge", 0) - 0.2
                s = son(nom, sc.get("rallonge", 0) + 4.0, graine=n)
                s = effet_babyphone(s, tmp, 100 + n) if not hors_ligne else s
            else:
                s = son(nom, sc["duree"] + (0.6 if nom == "drone" else 0), graine=n)
            s = s * GAINS.get(nom, 0.12)
            a = int(debut * SR)
            mix[a:a + len(s)] += s[: max(0, len(mix) - a)]
    mix /= max(1.0, np.abs(mix).max() / 0.98)
    audio = tmp / "audio.wav"
    voix.ecrire_wav(audio, mix)

    print("3/4 Images + montage…")
    blocs = []
    for n in range(len(scenes)):
        blocs += fabriquer.decouper([m for m in tous_mots if m["scene"] == n])
    titre = bandeau(histoire["titre"])
    jeu = gameplay.Gameplay(duree_totale + 1, graine=histoire.get("graine", 7))

    Path(sortie).parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(FPS), "-i", "-",
         "-i", str(audio),
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-shortest", "-movflags", "+faststart", str(sortie)],
        stdin=subprocess.PIPE)

    nb_images = int(duree_totale * FPS)
    i_scene, i_bloc, sombre = 0, 0, 0.0
    for f in range(nb_images):
        t = f / FPS
        while i_scene + 1 < len(scenes) and t >= scenes[i_scene + 1]["debut"]:
            i_scene += 1
        sc = scenes[i_scene]
        t_local = t - sc["debut"]
        cible = sc.get("sombre", 0.0)
        sombre += (cible - sombre) * 0.06  # transition douce
        fondu_fin = max(0.0, (t - (duree_totale - 1.0)) / 1.0)  # fondu au noir final
        img = jeu.image(t, sombre=max(sombre, fondu_fin * 0.9))
        if sc.get("choc"):
            img = secouer(img, t_local)
            img = flash_rouge(img, 0.55 * max(0.0, 1 - t_local / 0.35))

        if t < 3.2:  # titre en haut au début
            a = fabriquer.rebond_sortie(t / 0.5)
            k = 0.85 + 0.15 * a
            tw = titre.resize((max(1, int(titre.width * k)), max(1, int(titre.height * k))))
            if t > 2.8:
                tw.putalpha(tw.getchannel("A").point(lambda v: int(v * max(0, (3.2 - t) / 0.4))))
            img.paste(tw, ((L - tw.width) // 2, 230), tw)

        while i_bloc + 1 < len(blocs) and t >= blocs[i_bloc + 1]["debut"]:
            i_bloc += 1
        if blocs and blocs[i_bloc]["debut"] <= t < blocs[i_bloc]["fin"]:
            st = fabriquer.image_sous_titre(blocs[i_bloc], t)
            img.paste(st, ((L - st.width) // 2, Y_SOUS_TITRES - st.height // 2), st)

        ff.stdin.write(img.tobytes())
        if f % (FPS * 10) == 0:
            print(f"   {t:5.1f} s / {duree_totale:.1f} s", flush=True)
    ff.stdin.close()
    ff.wait()
    if ff.returncode != 0:
        sys.exit("ffmpeg a échoué")
    print(f"4/4 Terminé → {sortie}")
