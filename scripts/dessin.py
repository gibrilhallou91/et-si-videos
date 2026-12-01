"""Décors, personnages en blocs et objets, dessinés avec Pillow."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

L, H = 1080, 1920
SOL = 1600  # ligne où les pieds touchent le sol
POLICE = str(Path(__file__).resolve().parent.parent / "assets/fonts/ArchivoBlack-Regular.ttf")


def police(taille):
    return ImageFont.truetype(POLICE, taille)


def teinte(couleur, f):
    """f < 1 assombrit, f > 1 éclaircit."""
    r, g, b = ImageColor.getrgb(couleur)[:3]
    if f < 1:
        return (int(r * f), int(g * f), int(b * f))
    return tuple(int(c + (255 - c) * (f - 1)) for c in (r, g, b))


def bloc(d, x0, y0, x1, y1, couleur):
    """Rectangle façon bloc 3D : côté droit plus sombre, haut plus clair."""
    d.rectangle([x0, y0, x1, y1], fill=couleur)
    lw, lh = (x1 - x0), (y1 - y0)
    d.rectangle([x1 - lw * 0.16, y0, x1, y1], fill=teinte(couleur, 0.80))
    d.rectangle([x0, y0, x1 - lw * 0.16, y0 + lh * 0.07], fill=teinte(couleur, 1.18))


# --------------------------------------------------------------------- personnages
PERSOS = {
    "heros": dict(peau="#f2c79a", haut="#d62828", bas="#2b3a55", cheveux="#5a3418",
                  coiffure="courte", capuche=True, echelle=1.0),
    "leo": dict(peau="#f6d2ad", haut="#2a9d4b", bas="#30343f", cheveux="#e8c547",
                coiffure="courte", couronne=True, echelle=1.0),
    "maman": dict(peau="#eabf95", haut="#8e44ad", bas="#3b3b58", cheveux="#2d1b10",
                  coiffure="longue", echelle=1.3),
    "papa": dict(peau="#e5b88c", haut="#2f6fb3", bas="#2b2b2b", cheveux="#1c1c1c",
                 coiffure="courte", cravate=True, echelle=1.32),
    "adulte": dict(peau="#e0b58b", haut="#7f8c8d", bas="#34495e", cheveux="#3d2b1f",
                   coiffure="courte", echelle=1.3),
    "enfant": dict(peau="#f2c79a", haut="#f39c12", bas="#34495e", cheveux="#3d2b1f",
                   coiffure="courte", echelle=1.0),
    "frere": dict(peau="#f2c79a", haut="#1d6fd1", bas="#2b3a55", cheveux="#5a3418",
                  coiffure="courte", echelle=0.82),
    "zombie": dict(peau="#86b36b", haut="#5d6b78", bas="#3f4a3c", cheveux="#2b2b2b",
                   coiffure="courte", dechire=True, expression="zombie", echelle=1.25),
    "zombie2": dict(peau="#9cbf7a", haut="#8a4f3a", bas="#2f3a4a", cheveux="#5a3418",
                    coiffure="longue", dechire=True, expression="zombie", echelle=1.2),
    "soldat": dict(peau="#d9a77c", haut="#4b5d3a", bas="#3d4a2e", cheveux="#222222",
                   coiffure="courte", casque=True, echelle=1.3),
}

# tailles de base (enfant), en pixels
TETE, TRONC_L, TRONC_H, BRAS_L, MEMBRE_H, JAMBE_L = 150, 150, 170, 66, 170, 72


def _membre(d, pivot, largeur, longueur, angle, couleur, bout_couleur, part_bout=0.26):
    """Rectangle qui pend d'un pivot (épaule ou hanche) et tourne d'un angle (degrés)."""
    a = math.radians(angle)
    dx, dy = math.sin(a), math.cos(a)
    nx, ny = math.cos(a), -math.sin(a)
    px, py = pivot
    w = largeur / 2

    def quad(l0, l1):
        return [(px + dx * l0 + nx * w, py + dy * l0 + ny * w),
                (px + dx * l1 + nx * w, py + dy * l1 + ny * w),
                (px + dx * l1 - nx * w, py + dy * l1 - ny * w),
                (px + dx * l0 - nx * w, py + dy * l0 - ny * w)]

    def bande(l0, l1):  # côté ombré du membre
        return [(px + dx * l0 + nx * w, py + dy * l0 + ny * w),
                (px + dx * l1 + nx * w, py + dy * l1 + ny * w),
                (px + dx * l1 + nx * w * 0.45, py + dy * l1 + ny * w * 0.45),
                (px + dx * l0 + nx * w * 0.45, py + dy * l0 + ny * w * 0.45)]

    coupe = longueur * (1 - part_bout)
    d.polygon(quad(0, coupe), fill=couleur)
    d.polygon(bande(0, coupe), fill=teinte(couleur, 0.80))
    d.polygon(quad(coupe, longueur), fill=bout_couleur)
    d.polygon(bande(coupe, longueur), fill=teinte(bout_couleur, 0.82))


def dessiner_tete(d, cx, haut, s, spec, t, expression="normal", parle=False):
    """Tête carrée style blocs. (cx, haut) = centre horizontal et haut de la tête."""
    tt = TETE * s
    x0, y0 = cx - tt / 2, haut
    coiffure = spec.get("coiffure", "courte")
    if coiffure == "longue":  # cheveux longs derrière la tête
        d.rectangle([x0 - 12 * s, y0 - 8 * s, x0 + tt + 12 * s, y0 + tt * 1.15], fill=spec["cheveux"])
    bloc(d, x0, y0, x0 + tt, y0 + tt, spec["peau"])
    d.rectangle([x0 - 6 * s, y0 - 14 * s, x0 + tt + 6 * s, y0 + tt * 0.26], fill=spec["cheveux"])
    d.rectangle([x0 - 6 * s, y0, x0 + 14 * s, y0 + tt * 0.5], fill=spec["cheveux"])
    d.rectangle([x0 + tt * 0.55, y0 + tt * 0.2, x0 + tt * 0.8, y0 + tt * 0.32], fill=spec["cheveux"])

    if expression == "zombie":
        _visage_zombie(d, cx, y0, tt, s, t)
        _accessoires_tete(d, cx, x0, y0, tt, s, spec)
        return

    # yeux (clignent toutes les ~3 s)
    cligne = (t % 3.1) < 0.12
    ye_l, ye_h = 18 * s, (30 if expression == "surpris" else 24) * s
    for ex in (cx - tt * 0.2, cx + tt * 0.2):
        ey = y0 + tt * 0.46
        if cligne:
            d.rectangle([ex - ye_l / 2, ey + ye_h / 2 - 3 * s, ex + ye_l / 2, ey + ye_h / 2 + 2 * s], fill="#1b1b1b")
        else:
            d.rectangle([ex - ye_l / 2, ey, ex + ye_l / 2, ey + ye_h], fill="#1b1b1b")
            d.rectangle([ex - ye_l / 2 + 3 * s, ey + 3 * s, ex - ye_l / 2 + 8 * s, ey + 9 * s], fill="white")

    # bouche
    by = y0 + tt * 0.78
    if expression == "triste":
        for sens in (-1, 1):  # sourcils tombants
            ex = cx + sens * tt * 0.2
            d.polygon([(ex - 14 * s, y0 + tt * 0.38 - (6 * s if sens < 0 else -2 * s)),
                       (ex + 14 * s, y0 + tt * 0.38 - (-2 * s if sens < 0 else 6 * s)),
                       (ex + 14 * s, y0 + tt * 0.38 + (4 * s if sens < 0 else -2 * s)),
                       (ex - 14 * s, y0 + tt * 0.38 + 2 * s)], fill=spec["cheveux"])
        d.rectangle([cx - 22 * s, by + 2 * s, cx + 22 * s, by + 8 * s], fill="#6b1d1d")
        d.rectangle([cx - 28 * s, by + 8 * s, cx - 20 * s, by + 14 * s], fill="#6b1d1d")
        d.rectangle([cx + 20 * s, by + 8 * s, cx + 28 * s, by + 14 * s], fill="#6b1d1d")
    elif expression == "surpris":
        d.rectangle([cx - 14 * s, by - 8 * s, cx + 14 * s, by + 18 * s], fill="#6b1d1d")
    elif parle and math.sin(t * 13) > -0.1:
        ouv = 10 + 10 * abs(math.sin(t * 13))
        d.rectangle([cx - 22 * s, by - 4 * s, cx + 22 * s, by + ouv * s], fill="#6b1d1d")
    else:
        d.rectangle([cx - 26 * s, by, cx + 26 * s, by + 8 * s], fill="#6b1d1d")
        d.rectangle([cx - 26 * s, by - 8 * s, cx - 18 * s, by], fill="#6b1d1d")
        d.rectangle([cx + 18 * s, by - 8 * s, cx + 26 * s, by], fill="#6b1d1d")

    _accessoires_tete(d, cx, x0, y0, tt, s, spec)


def _visage_zombie(d, cx, y0, tt, s, t):
    """Yeux vides, cernes, bouche ouverte avec dents."""
    for ex in (cx - tt * 0.2, cx + tt * 0.2):
        ey = y0 + tt * 0.44
        d.rectangle([ex - 15 * s, ey - 4 * s, ex + 15 * s, ey + 30 * s], fill="#4f6b3f")
        d.rectangle([ex - 11 * s, ey, ex + 11 * s, ey + 22 * s], fill="#f1eeb0")
        d.rectangle([ex - 3 * s, ey + 8 * s, ex + 3 * s, ey + 14 * s], fill="#b01818")
    by = y0 + tt * 0.74
    ouv = 18 + 6 * abs(math.sin(t * 2.5))
    d.rectangle([cx - 28 * s, by - 4 * s, cx + 28 * s, by + ouv * s], fill="#3a1010")
    for k in range(4):
        x = cx - 24 * s + k * 14 * s
        d.rectangle([x, by - 4 * s, x + 8 * s, by + 4 * s], fill="#e8e4c8")
    d.line([cx + tt * 0.28, y0 + tt * 0.2, cx + tt * 0.38, y0 + tt * 0.42], fill="#4f6b3f", width=max(1, int(4 * s)))


def _accessoires_tete(d, cx, x0, y0, tt, s, spec):
    if spec.get("casque"):
        d.rectangle([x0 - 12 * s, y0 - 34 * s, x0 + tt + 12 * s, y0 + tt * 0.28], fill="#4b5d3a")
        d.rectangle([x0 - 18 * s, y0 + tt * 0.22, x0 + tt + 18 * s, y0 + tt * 0.32], fill="#3a4a2c")
        d.rectangle([x0 + tt * 0.15, y0 - 20 * s, x0 + tt * 0.35, y0], fill="#5d7048")
        d.line([x0 + 4 * s, y0 + tt * 0.3, cx - 20 * s, y0 + tt * 0.95], fill="#2a2a2a", width=max(1, int(4 * s)))
        d.line([x0 + tt - 4 * s, y0 + tt * 0.3, cx + 20 * s, y0 + tt * 0.95], fill="#2a2a2a", width=max(1, int(4 * s)))
    if spec.get("couronne"):
        cy = y0 - 14 * s
        pts = [(x0, cy), (x0, cy - 50 * s), (x0 + tt * 0.25, cy - 22 * s), (cx, cy - 62 * s),
               (x0 + tt * 0.75, cy - 22 * s), (x0 + tt, cy - 50 * s), (x0 + tt, cy)]
        d.polygon(pts, fill="#f5c518", outline="#b8860b")
        d.rectangle([cx - 8 * s, cy - 30 * s, cx + 8 * s, cy - 14 * s], fill="#e63946")
    if spec.get("casquette"):
        d.rectangle([x0 - 8 * s, y0 - 26 * s, x0 + tt + 8 * s, y0 + 18 * s], fill=spec.get("casquette_couleur", "#1d3557"))
        d.rectangle([cx, y0 + 6 * s, x0 + tt + 50 * s, y0 + 22 * s], fill=spec.get("casquette_couleur", "#1d3557"))


def dessiner_perso(d, cx, pieds, spec, t, anim="idle", expression="normal", taille=1.0):
    s = spec.get("echelle", 1.0) * taille
    tete, tronc_l, tronc_h = TETE * s, TRONC_L * s, TRONC_H * s
    bras_l, membre_h, jambe_l = BRAS_L * s, MEMBRE_H * s, JAMBE_L * s

    # angles des bras : bras gauche (écran) négatif = vers l'extérieur, bras droit positif = vers l'extérieur
    rebond, jambe_a, bras_g, bras_d, decal_x = 0.0, (0, 0), -6, 6, 0.0
    if anim in ("idle", "parle"):
        rebond = abs(math.sin(t * 2.4)) * 6 * s
        bras_g, bras_d = -6 - 3 * math.sin(t * 2), 6 + 3 * math.sin(t * 2)
        if anim == "parle":
            bras_d = 25 + 20 * abs(math.sin(t * 3))
    elif anim == "marche":
        ph = math.sin(t * 2 * math.pi * 1.8)
        jambe_a = (22 * ph, -22 * ph)
        bras_g, bras_d = -8 - 22 * ph, 8 - 22 * ph
        rebond = abs(math.sin(t * 2 * math.pi * 1.8)) * 12 * s
    elif anim == "saute":
        rebond = abs(math.sin(t * math.pi * 1.7)) * 120 * s
        bras_g, bras_d = -150 - 10 * math.sin(t * 9), 150 + 10 * math.sin(t * 9)
        jambe_a = (12, -12)
    elif anim == "panique":
        decal_x = math.sin(t * 22) * 10 * s
        bras_g = -160 + 25 * math.sin(t * 16)
        bras_d = 160 - 25 * math.sin(t * 16 + 1)
        rebond = abs(math.sin(t * 8)) * 14 * s
    elif anim == "grelotte":  # tremble de froid, bras serrés
        decal_x = math.sin(t * 45) * 3 * s
        bras_g, bras_d = 28 + 3 * math.sin(t * 40), -28 - 3 * math.sin(t * 40)
        rebond = abs(math.sin(t * 30)) * 3 * s
    elif anim == "zombie":  # bras tendus, démarche lente et chaloupée
        decal_x = math.sin(t * 1.7) * 9 * s
        bras_g = -96 + 7 * math.sin(t * 2.2)
        bras_d = 96 + 7 * math.sin(t * 2.2 + 1.3)
        ph = math.sin(t * 3.2)
        jambe_a = (12 * ph, -12 * ph)
        rebond = abs(ph) * 5 * s
    elif anim == "montre":  # montre son bras
        bras_g = -78 + 3 * math.sin(t * 2)
        bras_d = 8 + 3 * math.sin(t * 2)
        rebond = abs(math.sin(t * 2.4)) * 3 * s
    elif anim == "leve_main":
        bras_d = 172 + 10 * math.sin(t * 7)
        rebond = abs(math.sin(t * 2.4)) * 4 * s

    cx += decal_x
    hanche_y = pieds - membre_h - rebond
    tronc_haut = hanche_y - tronc_h

    # ombre au sol (rétrécit quand le perso saute)
    k = max(0.45, 1 - rebond / (260 * s))
    ow, oh = tronc_l * 1.05 * k, 22 * s * k
    d.ellipse([cx - ow, pieds - oh, cx + ow, pieds + oh], fill=(0, 0, 0, int(70 * k)))

    # jambes
    for i, sens in enumerate((-1, 1)):
        _membre(d, (cx + sens * jambe_l / 2, hanche_y), jambe_l, membre_h, jambe_a[i],
                spec["bas"], "#2a2a2a", 0.14)
    # tronc
    bloc(d, cx - tronc_l / 2, tronc_haut, cx + tronc_l / 2, hanche_y + 2, spec["haut"])
    if spec.get("capuche"):
        d.rectangle([cx - tronc_l * 0.32, tronc_haut + tronc_h * 0.6, cx + tronc_l * 0.32, hanche_y - 10 * s], fill="#b01f1f")
        for sx in (-0.15, 0.15):
            d.rectangle([cx + tronc_l * sx - 3 * s, tronc_haut, cx + tronc_l * sx + 3 * s, tronc_haut + 46 * s], fill="#f1f1f1")
    if spec.get("dechire"):  # vêtements abîmés
        sombre = teinte(spec["haut"], 0.6)
        for k in range(5):
            x = cx - tronc_l / 2 + k * tronc_l / 5
            d.polygon([(x, hanche_y + 2), (x + tronc_l / 10, hanche_y - 26 * s), (x + tronc_l / 5, hanche_y + 2)], fill=sombre)
        d.ellipse([cx - 40 * s, tronc_haut + 40 * s, cx - 8 * s, tronc_haut + 70 * s], fill=sombre)
        d.ellipse([cx + 14 * s, tronc_haut + 90 * s, cx + 44 * s, tronc_haut + 112 * s], fill="#5a2a22")
    if spec.get("cravate"):
        d.polygon([(cx - 12 * s, tronc_haut), (cx + 12 * s, tronc_haut), (cx + 16 * s, tronc_haut + 110 * s),
                   (cx, tronc_haut + 128 * s), (cx - 16 * s, tronc_haut + 110 * s)], fill="#9b1c31")
    # bras (gauche de l'écran = angle négatif pour lever vers l'extérieur)
    epaule_y = tronc_haut + 10 * s
    _membre(d, (cx - tronc_l / 2 - bras_l / 2, epaule_y), bras_l, membre_h, bras_g, spec["haut"], spec["peau"],
            0.6 if spec.get("morsure") else 0.26)  # manche remontée si morsure
    _membre(d, (cx + tronc_l / 2 + bras_l / 2, epaule_y), bras_l, membre_h, bras_d, spec["haut"], spec["peau"])
    if spec.get("morsure"):  # morsure sur l'avant-bras gauche
        a = math.radians(bras_g)
        mx = cx - tronc_l / 2 - bras_l / 2 + math.sin(a) * membre_h * 0.62
        my = epaule_y + math.cos(a) * membre_h * 0.62
        d.ellipse([mx - 22 * s, my - 15 * s, mx + 22 * s, my + 15 * s], fill="#6b2f4f", outline="#3a1428")
        for k in range(5):
            dx = (k - 2) * 8 * s
            d.rectangle([mx + dx - 2 * s, my - 9 * s, mx + dx + 2 * s, my - 4 * s], fill="#c0182a")
            d.rectangle([mx + dx - 2 * s, my + 4 * s, mx + dx + 2 * s, my + 9 * s], fill="#c0182a")
    # tête
    dessiner_tete(d, cx, tronc_haut - tete, s, spec, t, expression, parle=(anim == "parle"))
    return s


def dessiner_pupitre(d, cx, s):
    w = 300 * s
    haut = SOL - 260 * s
    d.rectangle([cx - w / 2, haut, cx + w / 2, haut + 36 * s], fill="#9c6b3e")
    d.rectangle([cx - w / 2 + 14 * s, haut + 36 * s, cx + w / 2 - 14 * s, SOL], fill="#7c5230")
    d.rectangle([cx - 60 * s, haut - 14 * s, cx + 40 * s, haut], fill="#f4f1e8")  # cahier


# --------------------------------------------------------------------- objets
def dessiner_bus(d, x, t, enfant=PERSOS["heros"], penche=False):
    """Bus scolaire en blocs ; x = centre. Le héros conduit (visible par la vitre avant)."""
    lb, hb = 760, 380
    y_bas = SOL - 40 + (math.sin(t * 15) * 3 if not penche else 0)
    x0 = x - lb / 2
    calque = Image.new("RGBA", (lb + 120, hb + 120), (0, 0, 0, 0))
    c = ImageDraw.Draw(calque)
    ox, oy = 60, 60
    c.rectangle([ox, oy + 40, ox + lb, oy + hb], fill="#f4b400")
    c.rectangle([ox + lb - 150, oy, ox + lb, oy + hb], fill="#f4b400")
    c.rectangle([ox, oy + hb - 60, ox + lb, oy + hb - 40], fill="#1f1f1f")
    for i in range(4):  # fenêtres passagers
        wx = ox + 30 + i * 140
        c.rectangle([wx, oy + 80, wx + 110, oy + 190], fill="#9fd8ff")
    # vitre conducteur + héros
    c.rectangle([ox + lb - 135, oy + 30, ox + lb - 15, oy + 190], fill="#bfe6ff")
    dessiner_tete(c, ox + lb - 75, oy + 62, 0.72, {**enfant, "casquette": True}, t, "normal")
    c.rectangle([ox + lb - 135, oy + 168, ox + lb - 15, oy + 190], fill="#d62828")
    c.rectangle([ox + lb - 20, oy + hb - 120, ox + lb, oy + hb - 80], fill="#fff3a0")  # phare
    c.text((ox + 40, oy + 210), "BUS ÉCOLE", font=police(44), fill="#1f1f1f")
    for wx in (ox + 140, ox + lb - 170):  # roues
        c.ellipse([wx - 62, oy + hb - 62, wx + 62, oy + hb + 62], fill="#222")
        c.ellipse([wx - 26, oy + hb - 26, wx + 26, oy + hb + 26], fill="#999")
    if penche:
        calque = calque.rotate(-18, expand=True, resample=Image.BICUBIC)
    return calque, (int(x0 - 60), int(y_bas - hb - 60 - (40 if penche else 0)))


# --------------------------------------------------------------------- décors
def _sol_bois(d, couleur, ligne):
    d.rectangle([0, SOL - 40, L, H], fill=couleur)
    for y in range(SOL - 40, H, 70):
        d.line([0, y, L, y], fill=ligne, width=4)
    for i, y in enumerate(range(SOL - 40, H, 70)):
        for x in range((i % 2) * 140, L, 280):
            d.line([x, y, x, y + 70], fill=ligne, width=4)


def _texte_centre(d, cx, y, texte, taille, couleur):
    f = police(taille)
    w = d.textlength(texte, font=f)
    d.text((cx - w / 2, y), texte, font=f, fill=couleur)


def _immeubles(d, rnd, couleurs, fenetre="#ffe9a8"):
    x = -40
    while x < L:
        w = rnd.randint(170, 280)
        h = rnd.randint(520, 980)
        coul = rnd.choice(couleurs)
        d.rectangle([x, SOL - 40 - h, x + w, SOL - 40], fill=coul)
        for fy in range(SOL - 40 - h + 40, SOL - 120, 90):
            for fx in range(x + 25, x + w - 45, 70):
                d.rectangle([fx, fy, fx + 38, fy + 50], fill=fenetre if rnd.random() > 0.25 else "#4a5568")
        x += w + rnd.randint(-10, 20)


def decor(nom):
    """Renvoie (fond RGB, premier plan RGBA ou None)."""
    img = Image.new("RGB", (L, H), "#87ceeb")
    d = ImageDraw.Draw(img)
    devant = None
    rnd = random.Random(nom)

    if nom == "chambre":
        d.rectangle([0, 0, L, H], fill="#8fb8de")
        d.rectangle([0, 1180, L, 1200], fill="#6f98be")
        d.rectangle([90, 980, 470, 1330], fill="#ffffff")
        d.rectangle([110, 1000, 450, 1310], fill="#ffd27f")  # lever de soleil
        d.ellipse([220, 1120, 340, 1240], fill="#ff9f1c")
        d.rectangle([110, 1240, 450, 1310], fill="#7ec850")
        d.rectangle([272, 1000, 288, 1310], fill="#ffffff")
        d.rectangle([680, 980, 960, 1160], fill="#264653")  # poster
        _texte_centre(d, 820, 1030, "GAME", 70, "#e9c46a")
        _texte_centre(d, 820, 1100, "ON", 40, "#f4a261")
        _sol_bois(d, "#a0703c", "#8a5e30")
        d.rectangle([700, 1340, L + 20, 1500], fill="#d62828")  # lit
        d.rectangle([700, 1300, 840, 1350], fill="#ffffff")
        d.rectangle([690, 1500, L + 20, 1560], fill="#6d4c2f")
    elif nom == "salon":
        d.rectangle([0, 0, L, H], fill="#e9d6b0")
        for x in range(0, L, 90):
            d.rectangle([x, 0, x + 45, SOL - 40], fill="#e2cca2")
        d.rectangle([60, 930, 560, 1240], fill="#1b1b1b")  # télé
        d.rectangle([80, 950, 540, 1220], fill="#14213d")
        d.rectangle([80, 1050, 540, 1110], fill="#e63946")
        _texte_centre(d, 310, 1056, "FLASH SPÉCIAL", 40, "#ffffff")
        _texte_centre(d, 310, 975, "LES ENFANTS", 44, "#ffd166")
        _texte_centre(d, 310, 1135, "AU POUVOIR !", 44, "#ffd166")
        d.rectangle([150, 1240, 470, 1270], fill="#3a3a3a")
        d.rectangle([100, 1270, 520, 1560], fill="#6d4c2f")
        _sol_bois(d, "#7a5236", "#664328")
        d.rectangle([620, 1330, L + 20, 1450], fill="#2a9d8f")  # canapé
        d.rectangle([600, 1300, 660, 1500], fill="#21867a")
    elif nom == "classe":
        d.rectangle([0, 0, L, H], fill="#f1e6c8")
        d.rectangle([80, 340, 1000, 700], fill="#7c5230")
        d.rectangle([100, 360, 980, 680], fill="#2f5d3a")
        _texte_centre(d, 540, 395, "LEÇON 1 :", 64, "#ffffff")
        _texte_centre(d, 540, 490, "PAYER LES FACTURES", 60, "#ffffff")
        _texte_centre(d, 540, 585, "(SANS PLEURER)", 40, "#c8e6c9")
        d.rectangle([80, 700, 1000, 720], fill="#9c6b3e")
        _sol_bois(d, "#b5895a", "#9c7448")
    elif nom == "bureau":
        d.rectangle([0, 0, L, H], fill="#22314d")
        for x in (120, 760):
            d.rectangle([x, 980, x + 200, 1420], fill="#9fd8ff")
            d.rectangle([x + 95, 980, x + 105, 1420], fill="#22314d")
        d.polygon([(540, 380), (575, 470), (670, 470), (595, 525), (625, 615), (540, 560),
                   (455, 615), (485, 525), (410, 470), (505, 470)], fill="#f5c518")
        d.rectangle([0, SOL - 40, L, H], fill="#8b1e2d")
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        dd.rectangle([150, 1330, 760, 1380], fill="#5a3a22")
        dd.rectangle([170, 1380, 740, SOL + 10], fill="#6d4c2f")
        dd.rectangle([230, 1400, 680, 1520], fill="#f5c518")
        _texte_centre(dd, 455, 1408, "PRÉSIDENT", 50, "#22314d")
        _texte_centre(dd, 455, 1462, "LÉO", 44, "#22314d")
        for i, coul in enumerate(("#e63946", "#ffd166", "#06d6a0", "#118ab2")):  # bonbons
            dd.ellipse([200 + i * 60, 1290, 245 + i * 60, 1335], fill=coul)
    elif nom == "ville":
        for y in range(0, SOL):
            k = y / SOL
            d.line([0, y, L, y], fill=(int(110 + 80 * k), int(198 + 40 * k), 255))
        d.ellipse([760, 240, 1000, 480], fill="#fff1a8")
        d.ellipse([780, 260, 980, 460], fill="#ffe066")
        _immeubles(d, rnd, ["#e76f51", "#2a9d8f", "#e9c46a", "#457b9d", "#8d99ae"])
        d.rectangle([0, SOL - 40, L, H], fill="#3d3d3d")
        for x in range(0, L, 200):
            d.rectangle([x + 40, SOL + 110, x + 150, SOL + 130], fill="#ffffff")
    elif nom == "chaos":
        for y in range(0, SOL):
            k = y / SOL
            d.line([0, y, L, y], fill=(255, int(120 + 60 * k), int(60 + 40 * k)))
        for cx, cy, r in ((180, 600, 120), (420, 520, 150), (820, 640, 130), (650, 760, 90)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#6c6c6c")
        _immeubles(d, rnd, ["#8d5a4a", "#5e6b73", "#7a6a53", "#4f5d75"], fenetre="#3b3b3b")
        d.rectangle([0, SOL - 40, L, H], fill="#3d3d3d")
        d.rectangle([520, SOL - 140, 1080, SOL + 40], fill="#9aa5b1")  # fontaine
        d.rectangle([545, SOL - 120, 1060, SOL - 20], fill="#4cc9f0")
        bus, pos = dessiner_bus(d, 820, 0, penche=True)
        bus = bus.resize((int(bus.width * 0.55), int(bus.height * 0.55)))
        img.paste(bus, (600, SOL - 380), bus)
        d = ImageDraw.Draw(img)
        d.rectangle([545, SOL - 70, 1060, SOL - 20], fill="#4cc9f0")
        for _ in range(26):  # papiers et bonbons partout
            x, y = rnd.randint(0, L), rnd.randint(SOL - 20, H - 40)
            d.rectangle([x, y, x + rnd.randint(20, 46), y + rnd.randint(14, 30)],
                        fill=rnd.choice(["#ffffff", "#e63946", "#ffd166", "#06d6a0"]))
    else:
        import zombie  # décors zombies (fichier zombie.py)
        if nom in zombie.DECORS:
            return zombie.decor_zombie(nom)
        from nuit import decor_nuit  # décors de nuit (fichier nuit.py)
        return decor_nuit(nom)
    return vignette(img), devant


def vignette(img, force=0.28):
    """Bords légèrement assombris : image plus « cinéma »."""
    yy, xx = np.mgrid[0:H, 0:L]
    dist = np.sqrt(((xx - L / 2) / (L / 2)) ** 2 + ((yy - H * 0.55) / (H / 2)) ** 2)
    masque = 1 - force * np.clip(dist - 0.55, 0, 1) ** 1.5
    arr = np.asarray(img, dtype=np.float32) * masque[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def nuages(d, t):
    """Nuages qui avancent doucement (décor ville)."""
    for cx0, cy, v, e in ((200, 420, 14, 1.0), (620, 300, 9, 1.25), (-150, 560, 11, 0.8)):
        cx = (cx0 + v * t) % (L + 400) - 200
        for dx, r in ((-60, 55), (0, 75), (70, 55)):
            d.ellipse([cx + (dx - r) * e, cy - r * e, cx + (dx + r) * e, cy + r * e], fill=(255, 255, 255, 235))
