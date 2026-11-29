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


def generer(duree):
    n = int(duree * SR) + SR
    sortie = np.zeros(n, dtype=np.float32)
    t_acc = np.arange(int((DUREE_ACCORD + 1.5) * SR)) / SR
    enveloppe = np.minimum(1, t_acc / 1.2) * np.clip((DUREE_ACCORD + 1.5 - t_acc) / 1.5, 0, 1)

    debut, i = 0.0, 0
    while debut < duree:
        notes = ACCORDS[i % len(ACCORDS)]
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


def generer(duree):
    n = int(duree * SR) + SR
    sortie = np.zeros(n, dtype=np.float32)
    t_acc = np.arange(int((DUREE_ACCORD + 1.5) * SR)) / SR
    enveloppe = np.minimum(1, t_acc / 1.2) * np.clip((DUREE_ACCORD + 1.5 - t_acc) / 1.5, 0, 1)

    debut, i = 0.0, 0
    while debut < duree:
        notes = ACCORDS[i % len(ACCORDS)]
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
