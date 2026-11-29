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
