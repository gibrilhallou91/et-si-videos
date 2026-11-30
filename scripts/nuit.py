"""Décors de nuit et effets de lumière : étoiles, neige, feu, aurores, halos, lampe torche."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import dessin
from dessin import H, L, SOL

# décors où l'on assombrit les personnages (force du voile bleu nuit)
VOILE = {"chambre_nuit": 0.30, "ville_nuit": 0.30, "neige": 0.20, "abri": 0.42, "toit": 0.30}
NUIT = set(VOILE) | {"espace"}
BLEU_NUIT = Image.new("RGB", (L, H), (10, 16, 48))

LUNE = {"chambre_nuit": (280, 1110, 50), "ville_nuit": (820, 330, 80), "neige": (830, 360, 70), "toit": (220, 330, 70)}


# --------------------------------------------------------------------- halos
_halos = {}


def halo(rayon, couleur, force=1.0):
    """Disque lumineux dégradé (mis en cache)."""
    rayon = max(4, int(rayon) // 4 * 4)
    force = round(force * 20) / 20
    cle = (rayon, couleur, force)
    if cle not in _halos:
        yy, xx = np.mgrid[-rayon:rayon, -rayon:rayon]
        dist = np.sqrt(xx ** 2 + yy ** 2) / rayon
        alpha = np.clip(1 - dist, 0, 1) ** 2.2 * 255 * force
        arr = np.zeros((2 * rayon, 2 * rayon, 4), np.uint8)
        arr[..., :3] = couleur
        arr[..., 3] = alpha.clip(0, 255)
        _halos[cle] = Image.fromarray(arr, "RGBA")
    return _halos[cle]


def coller_halo(img, x, y, rayon, couleur, force=1.0):
    h = halo(rayon, couleur, force)
    img.paste(h, (int(x - h.width / 2), int(y - h.height / 2)), h)


# --------------------------------------------------------------------- particules
def _etoiles(graine, n, ymax):
    rnd = random.Random(graine)
    return [(rnd.uniform(0, L), rnd.uniform(0, ymax), rnd.choice([2, 3, 3, 4, 6]),
             rnd.uniform(0, 6.3), rnd.uniform(1.2, 3.5)) for _ in range(n)]


ETOILES = {
    "ville_nuit": _etoiles("ville", 150, 560),
    "neige": _etoiles("neige", 70, 520),
    "toit": _etoiles("toit", 240, 1050),
    "espace": _etoiles("espace", 360, H),
}
_rnd = random.Random(7)
FLOCONS = [(_rnd.uniform(0, L), _rnd.uniform(0, H), _rnd.uniform(90, 260), _rnd.uniform(3, 11), _rnd.uniform(0, 6.3))
           for _ in range(170)]
BRAISES = [(_rnd.uniform(-90, 90), _rnd.uniform(0, 3), _rnd.uniform(120, 260), _rnd.uniform(2, 6)) for _ in range(40)]


def dessiner_etoiles(d, liste, t):
    for x, y, r, ph, v in liste:
        a = int(110 + 145 * (0.5 + 0.5 * math.sin(t * v + ph)))
        d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(255, 252, 235, a))
        if r >= 6:  # petites étincelles en croix
            d.line([x - 10, y, x + 10, y], fill=(255, 252, 235, a // 2), width=2)
            d.line([x, y - 10, x, y + 10], fill=(255, 252, 235, a // 2), width=2)


def dessiner_neige(d, t):
    for x0, y0, v, r, ph in FLOCONS:
        y = (y0 + v * t) % (H + 40) - 20
        x = (x0 + math.sin(t * 0.9 + ph) * 35 + t * 25) % L
        d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(255, 255, 255, 140 + int(r * 9)))


def dessiner_aurore(d, t):
    for i, (coul, base, amp) in enumerate((((90, 255, 170), 420, 70), ((150, 110, 255), 520, 55), ((80, 220, 255), 330, 45))):
        haut, bas = [], []
        for x in range(-40, L + 41, 40):
            y = base + math.sin(x / 170 + t * 0.6 + i * 2) * amp + math.sin(x / 63 + t * 1.1) * 15
            haut.append((x, y))
            bas.append((x, y + 150 + math.sin(x / 90 + t + i) * 40))
        for k in range(4):  # bandes de plus en plus fines = effet voile
            ep = 1 - k * 0.22
            poly = haut + [(x, ya + (yb - ya) * ep) for (x, ya), (_, yb) in zip(reversed(haut), reversed(bas))]
            d.polygon(poly, fill=coul + (20,))


# --------------------------------------------------------------------- objets
def dessiner_telescope(d, x):
    cx, base = x * L, SOL
    for dx in (-70, 0, 70):  # trépied
        d.line([cx, base - 230, cx + dx, base], fill="#c9ced8", width=9)
    d.polygon([(cx - 30, base - 225), (cx - 230, base - 470), (cx - 195, base - 500), (cx + 5, base - 255)], fill="#e8ecf4")
    d.polygon([(cx - 230, base - 470), (cx - 250, base - 495), (cx - 210, base - 530), (cx - 195, base - 500)], fill="#3a4258")
    d.ellipse([cx - 22, base - 262, cx + 22, base - 218], fill="#9aa3b5")


# --------------------------------------------------------------------- décors
def _degrade(d, haut, bas, y1):
    for y in range(0, y1):
        k = y / y1
        d.line([0, y, L, y], fill=tuple(int(a + (b - a) * k) for a, b in zip(haut, bas)))


def _lune(d, x, y, r):
    d.ellipse([x - r, y - r, x + r, y + r], fill="#f4f0d6")
    for dx, dy, rr in ((-0.3, -0.2, 0.22), (0.25, 0.15, 0.16), (-0.05, 0.35, 0.12)):
        d.ellipse([x + dx * r - rr * r, y + dy * r - rr * r, x + dx * r + rr * r, y + dy * r + rr * r], fill="#dcd6b8")


def _maison(d, x, larg, haut, coul):
    d.rectangle([x, SOL - 40 - haut, x + larg, SOL - 40], fill=coul)
    d.polygon([(x - 25, SOL - 40 - haut), (x + larg / 2, SOL - 40 - haut - larg * 0.55), (x + larg + 25, SOL - 40 - haut)], fill="#f2f6fc")
    d.rectangle([x + larg * 0.3, SOL - 40 - haut * 0.6, x + larg * 0.7, SOL - 40 - haut * 0.25], fill="#ffd27a")
    for i in range(5):  # stalactites de glace
        xi = x + 10 + i * (larg - 20) / 4
        d.polygon([(xi - 8, SOL - 40 - haut), (xi + 8, SOL - 40 - haut), (xi, SOL - 40 - haut + 40)], fill="#cfe6ff")


def _sapin(d, x, h):
    for k in range(3):
        y = SOL - 40 - h + k * h * 0.28
        w = h * (0.25 + k * 0.12)
        d.polygon([(x, y), (x - w, y + h * 0.38), (x + w, y + h * 0.38)], fill="#1f4a3a")
        d.polygon([(x, y), (x - w * 0.55, y + h * 0.2), (x + w * 0.55, y + h * 0.2)], fill="#eef5ff")
    d.rectangle([x - 12, SOL - 70, x + 12, SOL - 40], fill="#3b2a1e")


def decor_nuit(nom):
    img = Image.new("RGB", (L, H), "#000000")
    d = ImageDraw.Draw(img)
    devant = None
    rnd = random.Random(nom)

    if nom == "chambre_nuit":
        d.rectangle([0, 0, L, H], fill="#3e5290")
        d.rectangle([0, 1180, L, 1200], fill="#33467d")
        d.rectangle([90, 980, 470, 1330], fill="#c9d3f5")
        for y in range(1000, 1310):
            k = (y - 1000) / 310
            d.line([110, y, 450, y], fill=(int(8 + 18 * k), int(12 + 26 * k), int(40 + 50 * k)))
        _lune(d, *LUNE["chambre_nuit"])
        for _ in range(14):
            x, y = rnd.uniform(120, 440), rnd.uniform(1010, 1290)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill="#fffbe6")
        d.rectangle([272, 1000, 288, 1310], fill="#c9d3f5")
        d.rectangle([680, 980, 960, 1160], fill="#1d3440")  # poster
        dessin._texte_centre(d, 820, 1030, "GAME", 70, "#c9a95a")
        dessin._texte_centre(d, 820, 1100, "ON", 40, "#c98a5a")
        dessin._sol_bois(d, "#6a4a2c", "#563b22")
        d.rectangle([790, 1340, L + 20, 1500], fill="#9c2323")  # lit
        d.rectangle([790, 1300, 920, 1350], fill="#d8def0")
        d.rectangle([780, 1500, L + 20, 1560], fill="#4d3622")
        d.rectangle([600, 1430, 740, 1560], fill="#5a3f28")  # table de nuit + réveil
        d.rectangle([610, 1365, 730, 1430], fill="#151515")
    elif nom == "ville_nuit":
        _degrade(d, (8, 12, 40), (30, 42, 98), SOL)
        _lune(d, *LUNE["ville_nuit"])
        dessin._immeubles(d, rnd, ["#2b3352", "#343c60", "#283049", "#3a3457"], fenetre="#ffcf6b")
        d.rectangle([0, SOL - 40, L, H], fill="#1c1f2c")
        for x in range(0, L, 200):
            d.rectangle([x + 40, SOL + 110, x + 150, SOL + 130], fill="#8a8fa3")
        for x in (120, 960):  # lampadaires
            d.rectangle([x - 9, SOL - 560, x + 9, SOL - 40], fill="#262a36")
            d.rectangle([x - 40, SOL - 580, x + 40, SOL - 555], fill="#262a36")
            d.rectangle([x - 30, SOL - 555, x + 30, SOL - 535], fill="#ffe9a8")
    elif nom == "neige":
        _degrade(d, (16, 24, 58), (64, 80, 128), SOL)
        _lune(d, *LUNE["neige"])
        _maison(d, 40, 260, 300, "#4b4f6e")
        _maison(d, 760, 280, 340, "#56486a")
        for x, h in ((380, 330), (470, 260), (690, 300), (1010, 280)):
            _sapin(d, x, h)
        d.rectangle([0, SOL - 40, L, H], fill="#e4edf8")
        d.ellipse([140, SOL + 60, 940, SOL + 250], fill="#a9d3f2")  # rivière gelée
        for k in range(6):
            x = 220 + k * 120
            d.line([x, SOL + 100, x + 60, SOL + 200], fill="#e7f4ff", width=4)
    elif nom == "abri":
        d.rectangle([0, 0, L, H], fill="#4a3a33")
        for i, y in enumerate(range(0, SOL - 40, 60)):
            d.line([0, y, L, y], fill="#3a2c26", width=4)
            for x in range((i % 2) * 70, L, 140):
                d.line([x, y, x, y + 60], fill="#3a2c26", width=4)
        d.rectangle([0, 200, L, 240], fill="#5c6068")  # tuyaux
        d.rectangle([0, 270, L, 296], fill="#4c5058")
        d.rectangle([0, SOL - 40, L, H], fill="#2f2b29")
        d.rectangle([460, 1400, 620, 1600], fill="#5a5f66")  # baril
        for y in (1430, 1500, 1570):
            d.rectangle([455, y, 625, y + 12], fill="#454950")
        d.rectangle([70, 1320, 300, 1560], fill="#6b5640")  # caisses
        d.rectangle([800, 1360, 1010, 1560], fill="#6b5640")
        for x0, x1, y0 in ((70, 300, 1320), (800, 1010, 1360)):
            d.line([x0, y0, x1, 1560], fill="#57452f", width=8)
    elif nom == "toit":
        _degrade(d, (5, 8, 28), (22, 32, 76), SOL)
        _lune(d, *LUNE["toit"])
        x = -30
        while x < L:  # ville lointaine
            w, h = rnd.randint(90, 170), rnd.randint(160, 420)
            d.rectangle([x, SOL - 300 - h, x + w, SOL - 300], fill="#141a30")
            for _ in range(rnd.randint(2, 6)):
                fx, fy = rnd.randint(x + 8, x + w - 20), rnd.randint(SOL - 290 - h, SOL - 330)
                d.rectangle([fx, fy, fx + 12, fy + 16], fill="#c9a24e")
            x += w + rnd.randint(4, 20)
        d.rectangle([0, SOL - 300, L, H], fill="#3a3f4f")
        d.rectangle([0, SOL - 300, L, SOL - 270], fill="#4c5266")
        d.rectangle([840, SOL - 520, 960, SOL - 300], fill="#5a4a44")  # cheminée
        d.rectangle([825, SOL - 540, 975, SOL - 505], fill="#6a5a52")
        d.line([120, SOL - 300, 120, SOL - 620], fill="#7b8294", width=6)  # antenne
        d.line([70, SOL - 560, 170, SOL - 560], fill="#7b8294", width=5)
    elif nom == "espace":
        _degrade(d, (2, 3, 12), (8, 10, 32), H)
        d.ellipse([-260, 1450, 520, 2230], fill="#1f5fae")  # la Terre
        d.ellipse([-120, 1520, 220, 1760], fill="#2f8f5a")
        d.ellipse([250, 1600, 460, 1760], fill="#2f8f5a")
        d.ellipse([-260, 1450, 520, 2230], outline="#7fc3ff", width=8)
    else:
        from seul import decor_seul  # décors de « seul sur Terre » (seul.py)
        return decor_seul(nom)
    return dessin.vignette(img, 0.38), devant


# --------------------------------------------------------------------- lumières (après le voile nuit)
def lumieres(img, nom, t, prog, lampes=()):
    d = ImageDraw.Draw(img, "RGBA")
    if nom in LUNE:
        x, y, r = LUNE[nom]
        coller_halo(img, x, y, r * 3.2, (200, 210, 255), 0.45)
    if nom in ETOILES and nom != "espace":
        dessiner_etoiles(d, ETOILES[nom], t)

    if nom == "chambre_nuit":
        coller_halo(img, 670, 1398, 150, (255, 60, 60), 0.55)
        texte = "12:00" if (t % 1.0) < 0.5 else "12 00"
        dessin._texte_centre(d, 670, 1372, texte, 44, (255, 70, 70, 255))
    elif nom == "ville_nuit":
        for x in (120, 960):
            p = 0.75 + 0.1 * math.sin(t * 3 + x)
            coller_halo(img, x, SOL - 540, 300, (255, 220, 140), p)
            d.polygon([(x - 30, SOL - 535), (x + 30, SOL - 535), (x + 170, SOL - 40), (x - 170, SOL - 40)], fill=(255, 230, 160, 28))
    elif nom == "neige":
        dessiner_neige(d, t)
    elif nom == "abri":
        f = 0.85 + 0.15 * math.sin(t * 11) * math.sin(t * 7.3)
        coller_halo(img, 540, 1360, 620 * f, (255, 140, 50), 0.75)
        for k in range(7):  # flammes
            ph = t * 9 + k * 1.7
            w = 26 + 10 * math.sin(ph)
            h = 110 + 60 * abs(math.sin(ph * 0.7 + k))
            x = 470 + k * 20 + math.sin(ph * 1.3) * 6
            coul = (255, 200 - k * 12, 60, 230) if k % 2 else (255, 120, 30, 220)
            d.polygon([(x - w, 1405), (x + math.sin(ph) * 14, 1405 - h), (x + w, 1405)], fill=coul)
        coller_halo(img, 540, 1360, 160 * f, (255, 230, 150), 0.9)
        for dx, ph, v, r in BRAISES:  # braises qui montent
            y = 1380 - ((t + ph) * v) % 700
            x = 540 + dx + math.sin(t * 2 + ph * 3) * 25
            d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(255, 190, 90, int(230 * (y - 680) / 700)))
    elif nom == "toit":
        dessiner_aurore(d, t)
    elif nom == "espace":
        dessiner_etoiles(d, ETOILES["espace"], t)
        cx, cy, r = 560, 760, 300
        p = 1 + 0.05 * math.sin(t * 2.2)
        coller_halo(img, cx, cy, 980 * p, (255, 170, 60), 0.85)
        coller_halo(img, cx, cy, 560 * p, (255, 230, 160), 1.0)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 14, 20, 255))  # la sphère
        for k in range(-4, 5):  # panneaux de la structure
            d.line([cx - r * 0.95, cy + k * r * 0.2, cx + r * 0.95, cy + k * r * 0.2], fill=(40, 42, 55, 255), width=3)
            d.line([cx + k * r * 0.2, cy - r * 0.95, cx + k * r * 0.2, cy + r * 0.95], fill=(40, 42, 55, 255), width=3)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 210, 140, 200), width=5)
        # l'œil rouge s'allume dans la 2e moitié de la scène
        o = max(0.0, min(1.0, (prog - 0.45) / 0.2))
        if o > 0:
            puls = 0.85 + 0.15 * math.sin(t * 6)
            coller_halo(img, cx, cy, 380 * o * puls, (255, 30, 30), 0.9 * o)
            ow, oh = 120 * o, 46 * o
            d.polygon([(cx - ow, cy), (cx, cy - oh), (cx + ow, cy), (cx, cy + oh)], fill=(255, 60, 50, int(255 * o)))
            d.ellipse([cx - 14 * o, cy - 34 * o, cx + 14 * o, cy + 34 * o], fill=(20, 0, 0, int(255 * o)))

    for hx, hy, s in lampes:  # faisceaux de lampe torche
        long, larg = 720 * s, 190 * s
        a = math.radians(-32)
        ex, ey = hx + math.cos(a) * long, hy + math.sin(a) * long
        nx, ny = -math.sin(a) * larg, math.cos(a) * larg
        d.polygon([(hx, hy), (ex + nx, ey + ny), (ex - nx, ey - ny)], fill=(255, 244, 200, 30))
        d.polygon([(hx, hy), (ex + nx * 0.45, ey + ny * 0.45), (ex - nx * 0.45, ey - ny * 0.45)], fill=(255, 248, 215, 34))
        coller_halo(img, hx, hy, 70 * s, (255, 250, 220), 0.9)
