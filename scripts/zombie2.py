"""Zombies, partie 2 : base militaire, scanner, laboratoire, base attaquée la nuit."""
import math
import random

from PIL import Image, ImageDraw

import dessin
import nuit
import zombie3  # partie 3 : métro, grand labo
from dessin import H, L, SOL

DECORS = {"base_militaire", "base_scanner", "base_alerte", "laboratoire", "base_nuit"} | zombie3.DECORS
VOILE = {"base_nuit": 0.42, **zombie3.VOILE}
ROUGE = Image.new("RGB", (L, H), (200, 20, 20))

_r = random.Random(23)
BULLES = [(_r.uniform(0, 1), _r.uniform(0, 1), _r.uniform(60, 140)) for _ in range(30)]


def _degrade(d, haut, bas, y0, y1, x0=0, x1=L):
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        d.line([x0, y, x1, y], fill=tuple(int(a + (b - a) * k) for a, b in zip(haut, bas)))


def _mur_base(d, couleur, sombre):
    d.rectangle([0, 860, L, SOL - 40], fill=couleur)
    for x in range(0, L, 180):
        d.line([x, 860, x, SOL - 40], fill=sombre, width=5)
    d.rectangle([0, 840, L, 870], fill=sombre)
    for x in range(0, L + 60, 60):  # barbelés
        d.line([x, 800, x + 30, 830], fill="#3a3a3a", width=3)
        d.line([x + 30, 830, x + 60, 800], fill="#3a3a3a", width=3)
    for x in range(0, L, 120):
        d.line([x, 800, x, 845], fill="#3a3a3a", width=4)


def _tour(d, x):
    d.rectangle([x - 14, 560, x + 14, 860], fill="#4a4d52")
    d.rectangle([x - 70, 500, x + 70, 580], fill="#5a5e64")
    d.polygon([(x - 90, 500), (x, 450), (x + 90, 500)], fill="#3e4146")
    d.ellipse([x + 40, 520, x + 80, 560], fill="#f5e6a8")


def _tente(d, x, larg):
    d.polygon([(x, SOL - 40), (x + larg / 2, SOL - 330), (x + larg, SOL - 40)], fill="#4b5d3a")
    d.polygon([(x + larg * 0.4, SOL - 40), (x + larg / 2, SOL - 200), (x + larg * 0.6, SOL - 40)], fill="#2f3a24")


def _sacs(d, x0, x1):
    for rang, y in enumerate((SOL - 60, SOL - 105, SOL - 150)):
        x = x0 + (rang % 2) * 35
        while x < x1:
            d.rounded_rectangle([x, y, x + 70, y + 46], radius=18, fill="#b59a6a", outline="#8c7650")
            x += 72


def _scanner(devant, d_fond):
    """Portique de scan : piliers au premier plan, panneau au fond."""
    d_fond.rectangle([0, 0, L, H], fill="#8c9096")
    d_fond.rectangle([0, 0, L, 300], fill="#7b7f85")
    for x in range(0, L, 150):
        d_fond.line([x, 300, x, SOL - 40], fill="#80848a", width=4)
    d_fond.rectangle([0, SOL - 40, L, H], fill="#5b5f66")
    d_fond.rectangle([0, SOL - 40, L, SOL - 20], fill="#f2c230")
    dd = ImageDraw.Draw(devant)
    dd.rectangle([300, 820, 380, SOL + 20], fill="#c9ccd2")
    dd.rectangle([700, 820, 780, SOL + 20], fill="#c9ccd2")
    dd.rectangle([380, 820, 700, 900], fill="#b6b9c0")
    dd.rectangle([310, 830, 370, SOL + 10], outline="#9a9da4", width=4)
    dd.rectangle([710, 830, 770, SOL + 10], outline="#9a9da4", width=4)
    dd.rectangle([440, 835, 640, 885], fill="#1d2128")
    dessin._texte_centre(dd, 540, 836, "SCAN", 40, "#d9dde4")


def decor(nom):
    if nom in zombie3.DECORS:
        return zombie3.decor(nom)
    img = Image.new("RGB", (L, H), "#000000")
    d = ImageDraw.Draw(img)
    devant = None
    rnd = random.Random(nom)
    if nom == "base_militaire":
        _degrade(d, (120, 150, 190), (246, 200, 150), 0, 860)
        _tour(d, 170)
        _mur_base(d, "#8d8f86", "#6f716a")
        d.rectangle([0, SOL - 40, L, H], fill="#7a705c")
        for _ in range(40):
            x, y = rnd.randint(0, L), rnd.randint(SOL - 30, H - 20)
            d.ellipse([x, y, x + rnd.randint(6, 18), y + rnd.randint(4, 10)], fill="#6a604e")
        _tente(d, 640, 300)
        _tente(d, 880, 240)
        _sacs(d, 0, 260)
    elif nom in ("base_scanner", "base_alerte"):
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        _scanner(devant, d)
    elif nom == "laboratoire":
        d.rectangle([0, 0, L, H], fill="#e6ecf0")
        for x in (150, 500, 850):
            d.rectangle([x, 110, x + 180, 136], fill="#fbfdff")
        d.rectangle([640, 720, 1020, 1000], fill="#2a3138")  # écran (rythme cardiaque)
        d.rectangle([655, 735, 1005, 985], fill="#0d1a14")
        d.rectangle([80, 700, 520, 1000], fill="#cfd8de")  # affiche ADN
        for k in range(12):
            y = 730 + k * 22
            dx = math.sin(k * 0.8) * 120
            d.line([300 - dx, y, 300 + dx, y], fill="#5a8fd6", width=6)
            d.ellipse([300 - dx - 8, y - 8, 300 - dx + 8, y + 8], fill="#d64a4a")
            d.ellipse([300 + dx - 8, y - 8, 300 + dx + 8, y + 8], fill="#4ac07a")
        dessin._texte_centre(d, 300, 960, "IMMUNITÉ ?", 30, "#2a3138")
        d.rectangle([0, SOL - 40, L, H], fill="#c9d2d8")
        for x in range(0, L, 120):
            d.line([x, SOL - 40, x, H], fill="#b9c2c8", width=3)
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        dd.rectangle([0, 1420, L, 1450], fill="#e9eef2")  # paillasse au premier plan
        dd.rectangle([0, 1450, L, SOL + 40], fill="#9aa3ab")
        for k, x in enumerate((90, 160, 230, 850, 920, 990)):  # tubes à essai
            dd.rectangle([x, 1290, x + 34, 1420], fill=(220, 240, 255, 190), outline="#8a96a0")
            dd.rectangle([x + 3, 1350 - (k % 3) * 18, x + 31, 1417], fill="#59e08a" if k % 2 else "#59c9e0")
        dd.rectangle([70, 1410, 270, 1422], fill="#6c757d")
        dd.rectangle([830, 1410, 1030, 1422], fill="#6c757d")
    elif nom == "base_nuit":
        _degrade(d, (8, 12, 36), (30, 40, 80), 0, 860)
        _tour(d, 170)
        _tour(d, 930)
        _mur_base(d, "#5b5d58", "#454741")
        d.rectangle([380, 900, 700, SOL - 40], fill="#0d0f18")  # portail ouvert
        d.polygon([(380, 900), (250, 950), (250, SOL - 10), (380, SOL - 40)], fill="#6b6e72")
        d.polygon([(700, 900), (830, 950), (830, SOL - 10), (700, SOL - 40)], fill="#6b6e72")
        for x in (260, 840):
            d.rectangle([x - 20, 780, x + 20, 820], fill="#5a1010")
        d.rectangle([0, SOL - 40, L, H], fill="#3a3830")
    else:
        raise ValueError(f"Décor inconnu : {nom}")
    return dessin.vignette(img, 0.4), devant


def fond(img, nom, t):
    if nom in zombie3.DECORS:
        return zombie3.fond(img, nom, t)
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "base_nuit":
        nuit.dessiner_etoiles(d, nuit.ETOILES["ville_nuit"], t)
        for k in range(4):  # silhouettes dans l'ouverture du portail
            x = 420 + ((k * 80 + t * 22) % 260)
            y = 1240 + (k % 2) * 30
            d.ellipse([x - 26, y - 60, x + 26, y - 6], fill=(40, 70, 45, 255))
            d.rectangle([x - 34, y, x + 34, y + 300], fill=(34, 58, 40, 255))
            d.rectangle([x + 34, y + 20, x + 70, y + 36], fill=(40, 70, 45, 255))
    elif nom == "laboratoire":
        pts = []
        for i in range(0, 351, 6):  # rythme cardiaque qui défile
            u = ((i / 350) * 2.2 - t * 0.9) % 1.0
            pic = 0
            if 0.40 < u < 0.43:
                pic = -90
            elif 0.43 <= u < 0.46:
                pic = 60
            elif 0.46 <= u < 0.48:
                pic = -20
            pts.append((655 + i, 860 + pic))
        d.line(pts, fill=(80, 255, 140, 255), width=5)


def effets(img, nom, t, prog):
    if nom in zombie3.DECORS:
        return zombie3.effets(img, nom, t, prog)
    d = ImageDraw.Draw(img, "RGBA")
    if nom == "base_militaire":
        a = math.radians(-60 + 25 * math.sin(t * 0.8))  # projecteur qui balaye
        x0, y0 = 230, 540
        x1, y1 = x0 + math.cos(a) * 1400, y0 + math.sin(a) * 1400
        nx, ny = -math.sin(a) * 160, math.cos(a) * 160
        d.polygon([(x0, y0), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny)], fill=(255, 245, 200, 34))
        nuit.coller_halo(img, 900, 860, 520, (255, 190, 120), 0.45)
    elif nom in ("base_scanner", "base_alerte"):
        rouge = nom == "base_alerte" or prog > 0.62
        coul = (255, 40, 40) if rouge else (60, 255, 120)
        d.rectangle([382, 900, 698, SOL - 40], fill=coul + (46,))  # rideau de lumière
        y = 900 + (SOL - 940) * (0.5 + 0.5 * math.sin(t * 3.2))
        d.rectangle([382, y, 698, y + 10], fill=coul + (200,))
        nuit.coller_halo(img, 540, 860, 330, coul, 0.7)
        if rouge:
            p = max(0.0, math.sin(t * 8))
            if p > 0.05:
                img.paste(Image.blend(img, ROUGE, 0.16 * p))
    elif nom == "laboratoire":
        for k, x in enumerate((107, 177, 247, 867, 937, 1007)):
            nuit.coller_halo(img, x, 1380, 70, (90, 255, 150) if k % 2 else (90, 220, 255), 0.5)
        for bx, by, v in BULLES:
            x = (107, 177, 247, 867, 937, 1007)[int(bx * 6) % 6] + (by - 0.5) * 16
            y = 1415 - ((t * v + by * 120) % 70)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 200))
    elif nom == "base_nuit":
        for x in (260, 840):  # gyrophares
            if math.sin(t * 7 + x) > 0:
                nuit.coller_halo(img, x, 800, 220, (255, 30, 30), 0.9)
        for k, x0 in enumerate((210, 970)):  # projecteurs affolés
            a = math.radians(70 + 40 * math.sin(t * 1.6 + k * 2) + (180 if k else 0) * 0)
            x1, y1 = x0 + math.cos(a) * 1300 * (1 if k == 0 else -1), 540 + math.sin(a) * 1300
            nx, ny = -math.sin(a) * 150, math.cos(a) * 150
            d.polygon([(x0, 540), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny)], fill=(255, 245, 210, 30))
        p = max(0.0, math.sin(t * 6))
        if p > 0.3:
            img.paste(Image.blend(img, ROUGE, 0.08 * p))
