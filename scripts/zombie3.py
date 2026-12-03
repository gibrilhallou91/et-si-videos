"""Zombies, partie 3 : tunnel de métro et grand laboratoire du vaccin."""
import math
import random

from PIL import Image, ImageDraw

import dessin
import nuit
from dessin import H, L, SOL

DECORS = {"metro", "grand_labo"}
VOILE = {"metro": 0.45}
FUITE = (540, 1130)  # point de fuite du tunnel

_r = random.Random(31)
POUSSIERE = [(_r.uniform(0, 1), _r.uniform(0, 1), _r.uniform(8, 25), _r.uniform(0, 6.3)) for _ in range(45)]
LAMPES = [(70, 760), (1010, 760), (240, 960), (840, 960)]


def _degrade(d, haut, bas, y0, y1, x0=0, x1=L):
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        d.line([x0, y, x1, y], fill=tuple(int(a + (b - a) * k) for a, b in zip(haut, bas)))


def decor(nom):
    img = Image.new("RGB", (L, H), "#000000")
    d = ImageDraw.Draw(img)
    rnd = random.Random(nom)
    if nom == "metro":
        fx, fy = FUITE
        d.rectangle([0, 0, L, H], fill="#2c3634")
        for i, y in enumerate(range(380, SOL, 46)):  # carrelage
            d.line([0, y, L, y], fill="#26302e", width=3)
            for x in range((i % 2) * 40, L, 80):
                d.line([x, y, x, y + 46], fill="#26302e", width=3)
        d.ellipse([-260, -420, L + 260, 820], fill="#1a201f")  # voûte
        for k in range(5):  # anneaux du tunnel vers le fond
            r = 520 - k * 95
            d.ellipse([fx - r, fy - r * 1.05, fx + r, fy + r * 0.25], outline="#3a4644", width=6)
        d.ellipse([fx - 90, fy - 100, fx + 90, fy + 30], fill="#050606")
        d.polygon([(0, SOL - 40), (fx - 60, fy), (fx + 60, fy), (L, SOL - 40), (L, H), (0, H)], fill="#2a2622")
        for k in range(14):  # traverses
            t = (k / 14) ** 1.8
            y = fy + (H - fy) * t
            demi = 60 + (L / 2) * t
            d.line([fx - demi * 0.6, y, fx + demi * 0.6, y], fill="#4a3a2a", width=max(2, int(14 * t)))
        for sens in (-1, 1):  # rails
            d.line([fx + sens * 20, fy, fx + sens * 330, H], fill="#9aa1a8", width=10)
            d.line([fx + sens * 40, fy, fx + sens * 520, H], fill="#9aa1a8", width=10)
        for x, y in LAMPES:  # lampes murales
            d.rectangle([x - 22, y - 14, x + 22, y + 14], fill="#55605c")
            d.rectangle([x - 14, y - 8, x + 14, y + 8], fill="#e8e2b0")
        for k in range(3):  # câbles
            d.arc([-200, 300 + k * 30, L + 200, 900 + k * 30], 200, 340, fill="#111414", width=6)
        devant = None
    elif nom == "grand_labo":
        d.rectangle([0, 0, L, H], fill="#dfe8ee")
        for x in range(0, L, 270):  # baies vitrées
            d.rectangle([x + 20, 160, x + 250, 640], fill="#b9d6e6")
            d.line([x + 135, 160, x + 135, 640], fill="#dfe8ee", width=8)
        d.rectangle([180, 700, 900, 1000], fill="#20262c")  # grand écran
        d.rectangle([200, 720, 880, 980], fill="#0b1620")
        dessin._texte_centre(d, 540, 740, "VACCIN", 60, "#7dffb0")
        d.rectangle([260, 860, 820, 910], outline="#7dffb0", width=4)
        for x in (60, 960):  # machines
            d.rectangle([x - 40, 1050, x + 60, 1560], fill="#c4cdd3")
            d.ellipse([x - 25, 1100, x + 45, 1170], fill="#8fa0aa")
            d.rectangle([x - 20, 1220, x + 40, 1260], fill="#6fd39a")
        d.rectangle([0, SOL - 40, L, H], fill="#ccd6dc")
        for x in range(0, L, 120):
            d.line([x, SOL - 40, x, H], fill="#bcc6cc", width=3)
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        dd.rectangle([120, 1440, 960, 1470], fill="#eef3f6")
        dd.rectangle([140, 1470, 940, SOL + 40], fill="#98a4ad")
        for k in range(9):  # flacons de vaccin
            x = 200 + k * 85
            dd.rectangle([x, 1360, x + 34, 1440], fill=(220, 245, 255, 200), outline="#8a96a0")
            dd.rectangle([x + 4, 1380, x + 30, 1436], fill="#5df29a")
            dd.rectangle([x + 6, 1350, x + 28, 1362], fill="#4a5560")
    else:
        raise ValueError(f"Décor inconnu : {nom}")
    return dessin.vignette(img, 0.42), devant


def fond(img, nom, t):
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "metro":
        fx, fy = FUITE
        for dx in (-22, 22):  # deux yeux verts au fond du tunnel
            r = 7 + 2 * math.sin(t * 3)
            d.ellipse([fx + dx - r, fy - 40 - r, fx + dx + r, fy - 40 + r], fill=(120, 255, 120, 220))
    elif nom == "grand_labo":
        k = min(1.0, (t % 8) / 6)  # barre de progression du vaccin
        d.rectangle([266, 866, 266 + 548 * k, 904], fill=(125, 255, 176, 255))


def effets(img, nom, t, prog):
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "metro":
        fx, fy = FUITE
        nuit.coller_halo(img, fx, fy - 40, 120, (120, 255, 120), 0.35 + 0.15 * math.sin(t * 3))
        for i, (x, y) in enumerate(LAMPES):  # néons qui grésillent
            on = math.sin(t * (13 + i * 4) + i) > -0.4 if i % 2 else (t * 3 + i) % 2.3 > 0.25
            if on:
                nuit.coller_halo(img, x, y, 170, (240, 230, 170), 0.6)
        for px, py, v, ph in POUSSIERE:  # poussière en suspension
            x = (px * L + math.sin(t * 0.5 + ph) * 30) % L
            y = (py * H - t * v) % H
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(230, 225, 200, 120))
    elif nom == "grand_labo":
        for k in range(9):
            nuit.coller_halo(img, 217 + k * 85, 1405, 60, (90, 255, 150), 0.45 + 0.2 * math.sin(t * 3 + k))
        for k in range(12):  # petites étincelles
            x = 200 + (k * 137 + t * 40) % 700
            y = 1340 - ((t * 60 + k * 53) % 260)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 255, 220, 180))
