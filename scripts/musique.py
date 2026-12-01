"""Petite musique douce générée par le code (aucun droit d'auteur)."""
import numpy as np

SR = 44100

# La mineur - Fa - Do - Sol, en fréquences (Hz)
ACCORDS = [
    [110.00, 220.00, 261.63, 329.63],
    [87.31, 174.61, 220.00, 261.63],
    [65.41, 130.81, 164.81, 196.00],
    [98.00, 196.00, 246.94, 293.66],
]
DUREE_ACCORD = 4.0

AMBIANCES = {
    "douce": ACCORDS,
    # La mineur - Fa - Ré mineur - Mi : plus mystérieux
    "mystere": [
        [110.00, 220.00, 261.63, 329.63],
        [87.31, 174.61, 220.00, 261.63],
        [73.42, 146.83, 174.61, 220.00],
        [82.41, 164.81, 207.65, 246.94],
    ],
}


def generer(duree, ambiance="douce"):
    accords = AMBIANCES.get(ambiance, ACCORDS)
    n = int(duree * SR) + SR
    sortie = np.zeros(n, dtype=np.float32)
    t_acc = np.arange(int((DUREE_ACCORD + 1.5) * SR)) / SR
    enveloppe = np.minimum(1, t_acc / 1.2) * np.clip((DUREE_ACCORD + 1.5 - t_acc) / 1.5, 0, 1)

    debut, i = 0.0, 0
    while debut < duree:
        notes = accords[i % len(accords)]
        nappe = np.zeros_like(t_acc)
        for f in notes:  # nappe : deux sinus un peu désaccordés = son chaud
            nappe += np.sin(2 * np.pi * f * t_acc) + 0.6 * np.sin(2 * np.pi * f * 1.004 * t_acc)
        nappe *= enveloppe * 0.05
        # arpège doux, une note toutes les 0,5 s
        for k in range(8):
            f = notes[1 + k % 3] * 2
            t0 = k * 0.5
            tt = t_acc - t0
            masque = tt >= 0
            nappe[masque] += 0.07 * np.sin(2 * np.pi * f * tt[masque]) * np.exp(-tt[masque] * 2.2)
        a = int(debut * SR)
        b = min(n, a + len(t_acc))
        sortie[a:b] += nappe[: b - a].astype(np.float32)
        debut += DUREE_ACCORD
        i += 1

    sortie = sortie[: int(duree * SR)]
    sortie /= max(1e-6, np.abs(sortie).max())
    fondu = int(1.5 * SR)
    sortie[:fondu] *= np.linspace(0, 1, fondu)
    sortie[-fondu:] *= np.linspace(1, 0, fondu)
    return sortie


def baisser_sous_voix(fond, voix, fort=0.20, doux=0.08):
    """« Ducking » : la musique baisse quand la voix parle et remonte dans les silences."""
    energie = _moyenne_glissante(np.abs(voix), int(0.25 * SR))
    parle = np.clip(energie / 0.02, 0, 1)
    parle = _moyenne_glissante(parle, int(0.4 * SR))  # transitions douces
    return fond * (fort - (fort - doux) * parle)


def _moyenne_glissante(x, fen):
    c = np.cumsum(np.concatenate([np.zeros(fen // 2 + 1), x, np.full(fen // 2 + 1, x[-1] if len(x) else 0)]))
    return ((c[fen:] - c[:-fen]) / fen)[: len(x)]


def whoosh(duree=0.45, graine=0):
    """Petit « whoosh » doux pour les changements de scène."""
    rnd = np.random.default_rng(graine)
    n = int(duree * SR)
    bruit = rnd.standard_normal(n)
    noyau = np.hanning(60)
    bruit = np.convolve(bruit, noyau / noyau.sum(), mode="same")  # bruit plus sourd
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return (bruit * env / max(1e-6, np.abs(bruit).max())).astype(np.float32)


def son(nom, duree, graine=0):
    """Sons d'ambiance générés : vent, feu, reveil, tension."""
    rnd = np.random.default_rng(graine)
    n = int(duree * SR)
    t = np.arange(n) / SR
    if nom == "vent":
        b = _moyenne_glissante(_moyenne_glissante(rnd.standard_normal(n), 40), 40)
        s = b * (0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + 1) * np.sin(2 * np.pi * 0.05 * t + 2))
    elif nom == "feu":
        s = _moyenne_glissante(rnd.standard_normal(n), 30) * 0.4
        for i in rnd.integers(0, max(1, n - 400), int(duree * 16)):  # crépitements
            k = np.arange(300)
            s[i:i + 300] += rnd.uniform(0.3, 1.0) * rnd.choice([-1, 1]) * np.exp(-k / 35) * rnd.standard_normal(300)
    elif nom == "reveil":
        carre = np.sign(np.sin(2 * np.pi * 1760 * t))
        porte = ((t % 0.2) < 0.11) & ((t % 1.0) < 0.8) & (t < 2.6)
        s = carre * porte * 0.6
    elif nom == "tension":
        env = np.linspace(0.3, 1.0, n)
        s = (np.sin(2 * np.pi * 55 * t) + np.sin(2 * np.pi * 55.6 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t)
             + 0.12 * np.sin(2 * np.pi * 880 * t) * np.sin(2 * np.pi * 0.5 * t)) * env
    elif nom == "alarme":  # sirène à deux tons
        f = np.where(np.sin(2 * np.pi * 1.3 * t) > 0, 960, 720)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.8
    elif nom == "grognements":
        s = _grognements(n, t, rnd)
    elif nom == "conserve":  # boîte qui tombe à 1,3 s, puis grognements qui montent
        s = np.zeros(n)
        a = int(1.3 * SR)
        k = np.arange(n - a) / SR
        for fq, g in ((523, 1.0), (1187, 0.7), (1840, 0.5), (2630, 0.35)):
            s[a:] += g * np.sin(2 * np.pi * fq * k) * np.exp(-k * 5)
        for r in (0.35, 0.6, 0.8):  # rebonds
            b = a + int(r * SR)
            if b < n:
                kk = np.arange(n - b) / SR
                s[b:] += 0.4 * np.sin(2 * np.pi * 1187 * kk) * np.exp(-kk * 14)
        g = _grognements(n, t, rnd) * np.clip((t - 3.0) / 3.0, 0, 1) * 1.3
        s = s + g
    elif nom == "helico":  # battement du rotor
        bruit = _moyenne_glissante(rnd.standard_normal(n), 25)
        env = (0.5 + 0.5 * np.cos(2 * np.pi * 17 * t)) ** 6
        s = bruit * env * 3 + 0.4 * np.sin(2 * np.pi * 34 * t) * env
    else:
        return np.zeros(n, dtype=np.float32)
    s = s / max(1e-6, np.abs(s).max())
    f = min(n // 2, int(0.5 * SR))
    if f > 0:
        s[:f] *= np.linspace(0, 1, f)
        s[-f:] *= np.linspace(1, 0, f)
    return s.astype(np.float32)


def _grognements(n, t, rnd):
    """Plusieurs voix de zombies : notes graves rauques qui gonflent et retombent."""
    s = np.zeros(n)
    for v in range(5):
        f0 = rnd.uniform(62, 110)
        f = f0 * (1 + 0.06 * np.sin(2 * np.pi * rnd.uniform(0.3, 0.9) * t + v))
        phase = 2 * np.pi * np.cumsum(f) / SR
        voix = sum(np.sin(k * phase) / k for k in range(1, 7))
        env = np.clip(np.sin(2 * np.pi * rnd.uniform(0.12, 0.3) * t + rnd.uniform(0, 6)), 0, 1) ** 2
        s += voix * env
    s += _moyenne_glissante(rnd.standard_normal(n), 12) * 0.6 * (s != 0)
    return s
