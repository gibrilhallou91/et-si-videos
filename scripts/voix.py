"""Voix off : edge-tts (gratuit) + horaires de chaque mot pour les sous-titres."""
import asyncio
import re
import subprocess
import wave

import numpy as np

SR = 44100
PONCT = ",.!?:;…"


def _lire_wav(chemin):
    with wave.open(str(chemin)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float32) / 32768.0


async def _tts(texte, voix, vitesse, hauteur, mp3):
    import edge_tts

    try:
        com = edge_tts.Communicate(texte, voix, rate=vitesse, pitch=hauteur, boundary="WordBoundary")
    except TypeError:  # anciennes versions d'edge-tts
        com = edge_tts.Communicate(texte, voix, rate=vitesse, pitch=hauteur)
    mots = []
    with open(mp3, "wb") as f:
        async for bloc in com.stream():
            if bloc["type"] == "audio":
                f.write(bloc["data"])
            elif bloc["type"] == "WordBoundary":
                debut = bloc["offset"] / 1e7
                mots.append({"mot": bloc["text"], "debut": debut, "fin": debut + bloc["duration"] / 1e7})
    return mots


def _marquer_ponctuation(texte, mots):
    """Repère les mots suivis d'une virgule, d'un point… pour couper les sous-titres."""
    bas = texte.lower()
    curseur = 0
    for m in mots:
        i = bas.find(m["mot"].lower(), curseur)
        m["coupure"] = False
        if i >= 0:
            curseur = i + len(m["mot"])
            suite = texte[curseur:curseur + 3].strip()
            m["coupure"] = bool(suite) and suite[0] in PONCT
    return mots


def _horaires_estimes(texte):
    """Mode hors-ligne : pas de voix, horaires estimés (pour tester l'image)."""
    t, mots = 0.0, []
    for brut in texte.split():
        mot = brut.strip(PONCT + "«»\"")
        if not mot:
            continue
        duree = 0.12 + 0.055 * len(mot)
        mots.append({"mot": mot, "debut": t, "fin": t + duree, "coupure": brut[-1] in PONCT})
        t += duree + (0.25 if brut[-1] in PONCT else 0.04)
    return mots, t


def scene_audio(texte, voix, vitesse, hauteur, dossier, n, hors_ligne=False):
    """Renvoie (signal mono float32 à 44,1 kHz, liste de mots horodatés)."""
    if hors_ligne:
        mots, duree = _horaires_estimes(texte)
        return np.zeros(int(duree * SR), dtype=np.float32), mots
    mp3 = dossier / f"scene{n:02d}.mp3"
    wav = dossier / f"scene{n:02d}.wav"
    mots = asyncio.run(_tts(texte, voix, vitesse, hauteur, mp3))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3),
                    "-ac", "1", "-ar", str(SR), str(wav)], check=True)
    signal = _lire_wav(wav)
    if not mots:  # au cas où le service ne renvoie pas les horaires
        mots, _ = _horaires_estimes(texte)
        echelle = (len(signal) / SR) / max(mots[-1]["fin"], 0.1)
        for m in mots:
            m["debut"] *= echelle
            m["fin"] *= echelle
        return signal, mots
    return signal, _marquer_ponctuation(re.sub(r"\s+", " ", texte), mots)


# égaliseur + compression + petite réverbération : voix plus chaude, plus pleine, plus douce
FILTRE_VOIX = ",".join([
    "highpass=f=75",
    "equalizer=f=160:t=q:w=1.0:g=2.5",     # chaleur
    "equalizer=f=3000:t=q:w=1.4:g=-2",     # moins agressif
    "equalizer=f=8000:t=q:w=1.0:g=1.5",    # un peu d'air
    "acompressor=threshold=-21dB:ratio=3:attack=8:release=180:makeup=2",
    "aecho=0.9:0.85:35|60:0.10|0.06",      # pièce douce
])


def embellir(signal, dossier):
    """Passe la voix complète dans les filtres ffmpeg."""
    brut, propre = dossier / "voix_brute.wav", dossier / "voix_propre.wav"
    ecrire_wav(brut, signal)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(brut), "-af", FILTRE_VOIX,
                    "-ac", "1", "-ar", str(SR), str(propre)], check=True)
    sortie = _lire_wav(propre)[: len(signal)]
    return np.pad(sortie, (0, len(signal) - len(sortie)))


def ecrire_wav(chemin, signal):
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(signal, -1, 1) * 32767).astype(np.int16).tobytes())
