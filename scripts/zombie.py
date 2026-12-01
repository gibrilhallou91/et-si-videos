"""Décors et effets de l'histoire de zombies : ville envahie, alarme, supermarché, hélicoptère."""
import math
import random

from PIL import Image, ImageDraw

import dessin
import nuit
import zombie2  # partie 2 : base militaire, scanner, labo
from dessin import H, L, SOL

DECORS = {"ville_zombie", "classe_alarme", "supermarche", "supermarche_nuit", "toit_helico", "helico_interieur"}
DECORS = DECORS | zombie2.DECORS
VOILE = {"supermarche_nuit": 0.48, **zombie2.VOILE}
ROUGE = Image.new("RGB", (L, H), (200, 20, 20))

_r = random.Random(11)
CENDRES = [(_r.uniform(0, L), _r.uniform(0, H), _r.uniform(40, 110), _r.uniform(3, 7), _r.uniform(0, 6.3)) for _ in range(70)]
BROUILLARD = [(_r.uniform(-300, L), _r.uniform(SOL - 260, SOL + 120), _r.uniform(180, 330), _r.uniform(10, 26)) for _ in range(9)]
NUAGES = [(_r.uniform(0, 600), _r.uniform(760, 1380), _r.uniform(40, 90), _r.uniform(500, 900)) for _ in range(9)]


def _degrade(d, haut, bas, y0, y1, x0=0, x1=L):
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        d.line([x0, y, x1, y], fill=tuple(int(a + (b - a) * k) for a, b in zip(haut, bas)))


def _voiture(d, x, y):
    d.polygon([(x, y - 70), (x + 40, y - 140), (x + 200, y - 140), (x + 250, y - 70)], fill="#6e2020")
    d.rectangle([x - 20, y - 75, x + 290, y - 10], fill="#8a2a2a")
    d.polygon([(x + 55, y - 130), (x + 120, y - 130), (x + 120, y - 78), (x + 30, y - 78)], fill="#2c3440")
    d.polygon([(x + 132, y - 130), (x + 195, y - 130), (x + 232, y - 78), (x + 132, y - 78)], fill="#2c3440")
    d.line([x + 60, y - 120, x + 100, y - 90], fill="#9aa6b5", width=3)  # vitre fissurée
    for wx in (x + 40, x + 225):
        d.ellipse([wx - 38, y - 48, wx + 38, y + 28], fill="#1c1c1c")
        d.ellipse([wx - 15, y - 25, wx + 15, y + 5], fill="#777777")
    d.rectangle([x - 22, y - 62, x - 6, y - 44], fill="#ffb347")
    d.rectangle([x + 276, y - 62, x + 292, y - 44], fill="#ffb347")


def _supermarche(d, rnd, de_nuit):
    d.rectangle([0, 0, L, H], fill="#cfc8b8" if not de_nuit else "#9a9384")
    for x in (120, 470, 820):  # néons
        d.rectangle([x, 120, x + 160, 146], fill="#fbfbf2" if not de_nuit else "#6c6c66")
    d.rectangle([0, 430, L, 520], fill="#b3261e")
    dessin._texte_centre(d, 540, 438, "MARCHÉ", 70, "#fff4d6")
    d.rectangle([410, 860, 670, SOL - 40], fill="#6a6f78")  # porte vitrée
    if de_nuit:
        d.rectangle([425, 875, 655, SOL - 40], fill="#0c1230")
    else:
        _degrade(d, (170, 205, 235), (220, 230, 238), 875, SOL - 40, 425, 655)
    for k, y in enumerate((980, 1110, 1240, 1370)):  # planches de barricade
        a = 8 if k % 2 else -8
        d.polygon([(400, y), (680, y + a * 4), (680, y + a * 4 + 46), (400, y + 46)], fill="#8a5a32")
        d.ellipse([414, y + 16, 426, y + 28], fill="#2a2a2a")
        d.ellipse([654, y + a * 4 + 16, 666, y + a * 4 + 28], fill="#2a2a2a")
    for x0, x1 in ((20, 380), (700, 1060)):  # rayons
        d.rectangle([x0, 760, x1, SOL - 40], fill="#7d828c")
        for y in range(800, SOL - 80, 150):
            d.rectangle([x0 + 10, y + 120, x1 - 10, y + 132], fill="#5f646d")
            x = x0 + 16
            while x < x1 - 40:
                w = rnd.randint(28, 52)
                h = rnd.randint(60, 112)
                coul = rnd.choice(["#d94f3d", "#f2b134", "#3d8bd9", "#4caf63", "#e8e2d0", "#9b59b6"])
                d.rectangle([x, y + 120 - h, x + w, y + 120], fill=coul)
                d.rectangle([x + 4, y + 120 - h + 10, x + w - 4, y + 120 - h + 24], fill="#fdfbf5")
                x += w + 6
    d.rectangle([0, SOL - 40, L, H], fill="#d8d3c6")
    for i, y in enumerate(range(SOL - 40, H, 90)):
        for x in range((i % 2) * 90, L, 180):
            d.rectangle([x, y, x + 90, y + 90], fill="#bfb9ab")
    for bx, by in ((300, SOL - 120), (360, SOL - 200), (680, SOL - 110)):  # cartons
        d.rectangle([bx, by, bx + 120, by + 90], fill="#b88a55")
        d.line([bx, by + 20, bx + 120, by + 20], fill="#9c7444", width=4)


def decor_zombie(nom):
    if nom in zombie2.DECORS:
        return zombie2.decor(nom)
    img = Image.new("RGB", (L, H), "#000000")
    d = ImageDraw.Draw(img)
    rnd = random.Random(nom)
    if nom == "ville_zombie":
        _degrade(d, (44, 20, 52), (222, 98, 52), 0, SOL)
        d.ellipse([630, 760, 890, 1020], fill="#ff7a3d")
        for cx, top in ((180, 340), (560, 220), (900, 420)):  # colonnes de fumée
            for k in range(7):
                r = 70 + k * 18
                y = top + k * 110
                d.ellipse([cx - r + k * 12, y - r * 0.6, cx + r + k * 12, y + r * 0.6], fill=(58 + k * 4, 40 + k * 3, 50 + k * 2))
        dessin._immeubles(d, rnd, ["#2a1f2e", "#33263a", "#3b2a33", "#271d26"], fenetre="#e0873f")
        d.rectangle([0, SOL - 40, L, H], fill="#2b2a30")
        for x in range(0, L, 200):
            d.rectangle([x + 40, SOL + 110, x + 150, SOL + 130], fill="#8c8576")
        _voiture(d, 760, SOL + 20)
        for _ in range(22):  # papiers et débris
            x, y = rnd.randint(0, L), rnd.randint(SOL - 10, H - 30)
            d.rectangle([x, y, x + rnd.randint(16, 40), y + rnd.randint(10, 24)], fill=rnd.choice(["#d9d4c4", "#8a8a8a", "#5a4a3a"]))
    elif nom == "classe_alarme":
        d.rectangle([0, 0, L, H], fill="#e8dcc0")
        d.rectangle([80, 340, 1000, 700], fill="#7c5230")
        d.rectangle([100, 360, 980, 680], fill="#2f5d3a")
        dessin._texte_centre(d, 540, 395, "MATHS", 64, "#ffffff")
        dessin._texte_centre(d, 540, 490, "2x + 3 = 11", 60, "#ffffff")
        dessin._texte_centre(d, 540, 585, "x = ?", 44, "#c8e6c9")
        d.rectangle([80, 700, 1000, 720], fill="#9c6b3e")
        d.rectangle([50, 960, 380, 1320], fill="#ffffff")  # fenêtre
        _degrade(d, (160, 200, 235), (200, 225, 240), 975, 1240, 65, 365)
        d.rectangle([65, 1240, 365, 1305], fill="#6fb35a")
        dessin.dessiner_perso(d, 250, 1290, {**dessin.PERSOS["zombie"], "echelle": 0.42}, 0.7, "zombie", "zombie")
        d.rectangle([207, 975, 223, 1305], fill="#ffffff")
        d.ellipse([950, 200, 1030, 280], fill="#7a1010")  # gyrophare
        d.rectangle([955, 270, 1025, 290], fill="#3a3a3a")
        dessin._sol_bois(d, "#b5895a", "#9c7448")
    elif nom in ("supermarche", "supermarche_nuit"):
        _supermarche(d, rnd, nom == "supermarche_nuit")
    elif nom == "toit_helico":
        _degrade(d, (120, 150, 190), (246, 196, 150), 0, SOL - 300)
        x = -30
        while x < L:  # ville au loin
            w, h = rnd.randint(90, 170), rnd.randint(160, 460)
            d.rectangle([x, SOL - 300 - h, x + w, SOL - 300], fill="#5d6577")
            x += w + rnd.randint(4, 20)
        for cx in (230, 760):
            for k in range(5):
                r = 50 + k * 16
                d.ellipse([cx - r + k * 20, 700 + k * 90 - r * 0.6, cx + r + k * 20, 700 + k * 90 + r * 0.6], fill=(90 + k * 6, 92 + k * 6, 100 + k * 6))
        d.rectangle([0, SOL - 300, L, H], fill="#5b6170")
        d.rectangle([0, SOL - 300, L, SOL - 272], fill="#6e7484")
        d.ellipse([160, SOL - 250, 920, SOL - 40], outline="#f2c230", width=14)
        dessin._texte_centre(d, 540, SOL - 225, "H", 150, "#f2c230")
    elif nom == "helico_interieur":
        d.rectangle([0, 0, L, H], fill="#59606b")
        for y in range(80, SOL, 160):
            for x in range(40, L, 120):
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill="#474d57")
        d.rectangle([60, 640, 560, 1440], fill="#3a3f48")  # porte ouverte
        d.rectangle([80, 660, 540, 1420], fill="#a9c1d8")
        d.rectangle([600, 1300, L, 1420], fill="#3f4f33")  # banquette
        d.rectangle([600, 1240, L, 1300], fill="#4b5d3a")
        d.rectangle([0, SOL - 40, L, H], fill="#3c414a")
        for x in range(0, L, 60):
            d.line([x, SOL - 40, x, H], fill="#353a42", width=3)
        d.rectangle([700, 60, 780, 110], fill="#5a1010")  # lampe rouge
    else:
        raise ValueError(f"Décor inconnu : {nom}")
    return dessin.vignette(img, 0.4), None


# --------------------------------------------------------------------- objets
def dessiner_helico(img, x, t):
    d = ImageDraw.Draw(img, "RGBA")
    cx, base = x * L, SOL - 330
    d.polygon([(cx + 180, base - 230), (cx + 520, base - 260), (cx + 540, base - 210), (cx + 180, base - 170)], fill="#425234")  # queue
    d.ellipse([cx + 500, base - 310, cx + 590, base - 220], fill=(40, 40, 40, 90))
    d.ellipse([cx - 300, base - 380, cx + 260, base - 80], fill="#4b5d3a")  # cabine
    d.ellipse([cx - 280, base - 350, cx - 40, base - 170], fill="#9fc4dc")  # vitre
    d.line([cx - 160, base - 350, cx - 160, base - 175], fill="#3a4a2c", width=6)
    dessin._texte_centre(d, cx + 90, base - 260, "SECOURS", 34, "#e8e2c0")
    for dx in (-200, 160):  # patins
        d.line([cx + dx, base - 90, cx + dx - 20, base + 10], fill="#2f2f2f", width=10)
    d.rectangle([cx - 280, base + 4, cx + 230, base + 20], fill="#2f2f2f")
    d.rectangle([cx - 20, base - 420, cx + 20, base - 375], fill="#2f2f2f")  # mât
    d.ellipse([cx - 520, base - 440, cx + 520, base - 400], fill=(30, 30, 30, 55))  # flou du rotor
    long = 520 * abs(math.cos(t * 23))
    d.rectangle([cx - long, base - 426, cx + long, base - 414], fill=(25, 25, 25, 200))
    long2 = 520 * abs(math.sin(t * 23))
    d.rectangle([cx - long2 * 0.35, base - 428, cx + long2 * 0.35, base - 412], fill=(25, 25, 25, 160))


# --------------------------------------------------------------------- effets animés
def effets(img, nom, t, prog):
    if nom in zombie2.DECORS:
        return zombie2.effets(img, nom, t, prog)
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "ville_zombie":
        for x0, y, v, a in BROUILLARD:  # brume verdâtre au sol
            x = (x0 + v * t * 0.25) % (L + 600) - 300
            d.ellipse([x - 300, y - 70, x + 300, y + 70], fill=(140, 200, 130, int(a)))
        if (t % 1.0) < 0.5:  # warnings de la voiture
            nuit.coller_halo(img, 750, SOL - 32, 70, (255, 170, 60), 0.9)
            nuit.coller_halo(img, 1044, SOL - 32, 70, (255, 170, 60), 0.9)
        for x0, y0, v, r, ph in CENDRES:  # cendres qui tombent
            y = (y0 + v * t) % H
            x = (x0 + math.sin(t + ph) * 30) % L
            d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(70, 60, 60, 150))
    elif nom == "classe_alarme":
        p = max(0.0, math.sin(t * 7))
        nuit.coller_halo(img, 990, 240, 260, (255, 40, 40), 0.9 * p)
        if p > 0.05:
            img.paste(Image.blend(img, ROUGE, 0.14 * p))
    elif nom == "supermarche_nuit":
        nuit.coller_halo(img, 540, 1000, 300, (120, 255, 140), 0.18 + 0.08 * math.sin(t * 3))
    elif nom == "toit_helico":
        nuit.coller_halo(img, 900, 980, 520, (255, 190, 120), 0.55)
        for k in range(16):  # vent / poussière soulevée par l'hélico
            x = (k * 97 + t * 900) % (L + 200) - 100
            y = SOL - 250 + (k * 53) % 300
            d.line([x, y, x + 90, y], fill=(255, 255, 255, 70), width=3)
    elif nom == "helico_interieur":
        nuit.coller_halo(img, 740, 90, 230, (255, 40, 40), 0.35 + 0.15 * math.sin(t * 2))


def fond(img, nom, t):
    """Animations derrière les personnages."""
    if nom in zombie2.DECORS:
        return zombie2.fond(img, nom, t)
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "supermarche_nuit":
        porte = Image.new("RGBA", (230, SOL - 40 - 875), (0, 0, 0, 0))
        dp = ImageDraw.Draw(porte)
        for k in range(5):  # silhouettes de zombies derrière la vitre
            x = (k * 75 + t * (18 + k * 4)) % 330 - 50
            y = 230 + (k % 2) * 40
            dp.ellipse([x - 32, y - 70, x + 32, y - 6], fill=(36, 60, 42, 235))
            dp.rectangle([x - 42, y, x + 42, y + 280], fill=(32, 52, 38, 235))
            dp.rectangle([x - 70, y + 20, x - 42, y + 40], fill=(36, 60, 42, 235))
            dp.rectangle([x + 42, y + 20, x + 70, y + 40], fill=(36, 60, 42, 235))
        for k in range(3):  # mains plaquées sur la vitre
            hx = 40 + k * 70 + math.sin(t * 2 + k) * 6
            hy = 120 + k * 90
            dp.rectangle([hx, hy, hx + 34, hy + 40], fill=(70, 100, 70, 220))
        img.paste(porte, (425, 875), porte)
    elif nom == "helico_interieur":
        for x0, y, v, w in NUAGES:  # nuages qui défilent par la porte
            x = 540 - ((x0 + v * t * 6) % 900)
            if 80 < x + w * 0.2 and x - w * 0.2 < 540:
                d.ellipse([max(80, x - w * 0.2), y - 40, min(540, x + w * 0.2), y + 40], fill=(255, 255, 255, 170))
