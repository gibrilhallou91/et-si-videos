"""« Et si tu te réveillais seul sur Terre ? » : décors (cuisine, rue vide, place vide, cabine),
effets animés (vapeur, feu orange, échos, sonnerie, silhouette), sons et carte de fin."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import dessin
from dessin import H, L, SOL, bloc, teinte
from nuit import coller_halo

DECORS = {"cuisine", "rue_vide", "place_vide", "cabine", "cabine_dedans", "sms"}
SONS = {"telephone", "impact", "souffle", "vibreur"}
GAINS = {"telephone": 0.20, "impact": 0.45, "souffle": 0.14, "vibreur": 0.22}
VIBRE = (0.5, 1.9)  # arrivée des SMS (s après le début de la scène)
SR = 44100

SONNERIE_DEBUT = 2.1          # la cabine se met à sonner (s après le début de la scène)
OMBRE_T0, OMBRE_T1 = 1.0, 1.45  # apparition de la silhouette (scène finale)
VOILE_FROID = {"cuisine": 0.10, "rue_vide": 0.16, "place_vide": 0.18}
FROID = Image.new("RGB", (L, H), (70, 84, 110))
CREPUSCULE = {"cabine": 0.30, "cabine_dedans": 0.42}
NUIT_VIOLETTE = Image.new("RGB", (L, H), (16, 12, 42))


def sonne(t):
    """Vrai pendant les « DRING » (même rythme pour l'image et le son)."""
    if t < SONNERIE_DEBUT:
        return False
    u = (t - SONNERIE_DEBUT) % 2.2
    return u < 0.45 or 0.6 < u < 1.05


def _t0(scene):
    """Début de l'apparition de la silhouette (réglable avec "ombre_debut")."""
    return scene.get("ombre_debut", OMBRE_T0)


def _t1(scene):
    return _t0(scene) + (OMBRE_T1 - OMBRE_T0)


def _couper(texte, f, largeur):
    lignes, ligne = [], ""
    for m in texte.split():
        essai = (ligne + " " + m).strip()
        if ligne and f.getlength(essai) > largeur:
            lignes.append(ligne)
            ligne = m
        else:
            ligne = essai
    return lignes + [ligne]


def _doux(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _sortie_douce(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _heros(scene, t_local, prog):
    """Position de la tête du héros (mêmes calculs que dessin.dessiner_perso)."""
    for p in scene.get("personnages", []):
        if p["type"] != "heros":
            continue
        s = dessin.PERSOS["heros"].get("echelle", 1.0) * p.get("taille", 1.0)
        if "x0" in p:
            avance = prog * 1.5
            x = p["x0"] + (p["x1"] - p["x0"]) * _sortie_douce(avance)
            anim = p.get("anim", "marche") if avance < 0.92 else "idle"
        else:
            x, anim = p["x"], p.get("anim", "idle")
        t = t_local + sum(map(ord, "heros")) % 100 / 37
        rebond, dx = 0.0, 0.0
        if anim in ("idle", "parle"):
            rebond = abs(math.sin(t * 2.4)) * 6 * s
        elif anim == "marche":
            rebond = abs(math.sin(t * 2 * math.pi * 1.8)) * 12 * s
        elif anim == "panique":
            dx = math.sin(t * 22) * 10 * s
            rebond = abs(math.sin(t * 8)) * 14 * s
        tronc_haut = SOL - dessin.MEMBRE_H * s - rebond - dessin.TRONC_H * s
        return x * L + dx, tronc_haut - dessin.TETE * s, s
    return L / 2, SOL - 500, 1.0


# --------------------------------------------------------------------- éléments de décor
def _degrade(d, haut, bas, y0, y1):
    for y in range(int(y0), int(y1)):
        k = (y - y0) / max(1, y1 - y0)
        d.line([0, y, L, y], fill=tuple(int(a + (b - a) * k) for a, b in zip(haut, bas)))


def _route(d):
    d.rectangle([0, SOL - 40, L, H], fill="#3a3c44")
    d.rectangle([0, SOL - 40, L, SOL - 10], fill="#8c8f99")  # trottoir
    for x in range(-60, L, 240):
        d.rectangle([x + 40, SOL + 150, x + 170, SOL + 168], fill="#d8d8d0")


def _voiture(d, cx, bas, coul, e=1.0, sens=1, porte=True):
    """Voiture en blocs vue de côté ; porte ouverte (abandonnée)."""
    lw, hc = 470 * e, 125 * e
    x0, x1 = cx - lw / 2, cx + lw / 2
    yc = bas - 42 * e - hc
    c0 = x0 + lw * (0.20 if sens > 0 else 0.32)
    c1 = c0 + lw * 0.48
    d.polygon([(c0, yc), (c0 + 45 * e, yc - 105 * e), (c1 - 35 * e, yc - 105 * e), (c1 + 15 * e, yc)], fill=teinte(coul, 0.85))
    d.polygon([(c0 + 18 * e, yc - 6 * e), (c0 + 52 * e, yc - 92 * e), (cx - 4 * e, yc - 92 * e), (cx - 4 * e, yc - 6 * e)], fill="#9fb3c8")
    d.polygon([(cx + 8 * e, yc - 6 * e), (cx + 8 * e, yc - 92 * e), (c1 - 40 * e, yc - 92 * e), (c1 - 4 * e, yc - 6 * e)], fill="#9fb3c8")
    bloc(d, x0, yc, x1, bas - 42 * e, coul)
    phare = (x1 - 22 * e, x1) if sens > 0 else (x0, x0 + 22 * e)
    d.rectangle([phare[0], yc + 22 * e, phare[1], yc + 50 * e], fill="#fff4b0")
    for wx in (x0 + lw * 0.2, x1 - lw * 0.2):
        d.ellipse([wx - 48 * e, bas - 96 * e, wx + 48 * e, bas], fill="#1d1d1f")
        d.ellipse([wx - 20 * e, bas - 68 * e, wx + 20 * e, bas - 28 * e], fill="#9aa0a8")
    if porte:  # trou de la porte + porte ouverte vers nous
        gx0, gx1 = c0 + 14 * e, cx - 6 * e
        d.rectangle([gx0, yc - 96 * e, gx1, bas - 52 * e], fill="#202128")
        h = gx0 if sens > 0 else gx1
        o = -150 * e if sens > 0 else 150 * e
        pts = [(h, yc - 96 * e), (h, bas - 50 * e), (h + o * 0.75, bas - 18 * e), (h + o * 0.75, yc - 70 * e)]
        d.polygon(pts, fill=teinte(coul, 1.1))
        d.polygon([(h, yc - 92 * e), (h, yc - 10 * e), (h + o * 0.75, yc + 14 * e), (h + o * 0.75, yc - 66 * e)], fill="#b8c9da")
        d.line(pts + [pts[0]], fill=teinte(coul, 0.6), width=max(2, int(4 * e)))


def _feu_tricolore(d, x, haut):
    d.rectangle([x - 10, haut, x + 10, SOL - 30], fill="#2b2d33")
    d.rectangle([x - 46, haut - 230, x + 46, haut], fill="#22242a")
    for k in range(3):
        y = haut - 195 + k * 72
        d.ellipse([x - 28, y, x + 28, y + 56], fill="#3a3d45")


def _cabine(d, x, bas, e=1.0):
    """Cabine téléphonique rouge, porte vitrée (x = centre)."""
    w, h = 270 * e, 600 * e
    x0, x1, y0 = x - w / 2, x + w / 2, bas - h
    d.rectangle([x0, y0, x1, bas], fill="#b3171d")
    d.rectangle([x1 - w * 0.12, y0, x1, bas], fill="#8d1116")
    d.rectangle([x0 - 10 * e, y0 - 30 * e, x1 + 10 * e, y0 + 10 * e], fill="#c71f26")
    d.rectangle([x0 + 22 * e, y0 + 18 * e, x1 - 22 * e, y0 + 62 * e], fill="#1a1a1a")
    dessin._texte_centre(d, x, y0 + 22 * e, "TÉLÉPHONE", int(30 * e), "#f4f1e0")
    gx0, gx1, gy0, gy1 = x0 + 26 * e, x1 - 40 * e, y0 + 84 * e, bas - 70 * e
    d.rectangle([gx0, gy0, gx1, gy1], fill="#2c3d4f")
    for k in range(1, 4):  # petits carreaux
        y = gy0 + (gy1 - gy0) * k / 4
        d.line([gx0, y, gx1, y], fill="#b3171d", width=int(8 * e))
    d.line([(gx0 + gx1) / 2, gy0, (gx0 + gx1) / 2, gy1], fill="#b3171d", width=int(8 * e))
    return (gx0, gy0, gx1, gy1)


def decor_seul(nom):
    img = Image.new("RGB", (L, H), "#000000")
    d = ImageDraw.Draw(img)
    devant = None
    rnd = random.Random(nom)

    if nom == "cuisine":
        d.rectangle([0, 0, L, H], fill="#dfe6ea")
        for y in range(1040, SOL - 40, 60):  # carrelage mural
            for x in range((y // 60 % 2) * 30, L, 60):
                d.rectangle([x, y, x + 56, y + 56], fill="#cfd9df")
        d.rectangle([0, 560, L, 820], fill="#7d93a3")  # placards hauts
        for x in range(30, L, 210):
            d.rectangle([x, 575, x + 190, 805], fill="#8fa6b5")
            d.rectangle([x + 150, 680, x + 164, 720], fill="#e9eef2")
        d.rectangle([600, 880, 1000, 1240], fill="#f6f8fa")  # fenêtre : ciel gris et rue vide
        _degrade(d, (150, 162, 178), (198, 204, 212), 900, 1220)
        for x, h in ((620, 150), (700, 220), (790, 120), (870, 260), (950, 170)):
            d.rectangle([x, 1220 - h, x + 70, 1220], fill="#8a929e")
        d.rectangle([795, 900, 805, 1220], fill="#f6f8fa")
        d.rectangle([620, 1055, 980, 1063], fill="#f6f8fa")
        d.rectangle([40, 860, 300, SOL - 30], fill="#e8ecef")  # frigo
        d.rectangle([270, 860, 300, SOL - 30], fill="#c9d0d6")
        d.rectangle([40, 1150, 300, 1158], fill="#b8c0c7")
        d.rectangle([250, 940, 262, 1100], fill="#9aa3ab")
        d.rectangle([90, 920, 190, 1010], fill="#ffd166")  # post-it
        dessin._texte_centre(d, 140, 945, "MAMAN", 22, "#5a4a1a")
        d.ellipse([400, 300, 560, 460], fill="#2b2f36")  # horloge (aiguilles animées)
        d.ellipse([412, 312, 548, 448], fill="#f4f4f0")
        d.rectangle([0, SOL - 40, L, H], fill="#bfc6cc")  # sol carrelé
        for y in range(SOL - 40, H, 90):
            for x in range(((y - SOL) // 90 % 2) * 90, L, 180):
                d.rectangle([x, y, x + 90, y + 90], fill="#9fa8b0")
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        dd.rectangle([110, 1440, 1000, 1478], fill="#8a5a36")  # table au premier plan
        dd.rectangle([110, 1478, 1000, 1500], fill="#6d4429")
        dd.rectangle([150, 1500, 190, H], fill="#6d4429")
        dd.rectangle([920, 1500, 960, H], fill="#6d4429")
        dd.ellipse([600, 1420, 760, 1452], fill="#f2f2ee")  # assiette + croissant
        dd.polygon([(625, 1430), (650, 1398), (690, 1390), (730, 1398), (750, 1430)], fill="#d9a04a")
        dd.line([(660, 1396), (668, 1428)], fill="#b07a2e", width=5)
        dd.line([(700, 1391), (700, 1428)], fill="#b07a2e", width=5)
        dd.rectangle([800, 1360, 880, 1446], fill="#f1f1f1")  # tasse de café
        dd.rectangle([866, 1360, 880, 1446], fill="#cfcfcf")
        dd.rectangle([880, 1378, 904, 1386], fill="#f1f1f1")
        dd.rectangle([896, 1378, 904, 1420], fill="#f1f1f1")
        dd.rectangle([880, 1412, 904, 1420], fill="#f1f1f1")
        dd.rectangle([806, 1362, 864, 1372], fill="#4a2c17")
        dd.rectangle([180, 1300, 330, 1440], fill="#7a4e2f")  # chaise reculée (vide)
        dd.rectangle([180, 1300, 330, 1320], fill="#946140")
    elif nom == "rue_vide":
        _degrade(d, (138, 150, 168), (196, 200, 206), 0, SOL - 40)
        dessin._immeubles(d, rnd, ["#7d8696", "#6f7887", "#8a8f9c", "#757083"], fenetre="#4a5160")
        _route(d)
        _feu_tricolore(d, 930, 960)
        _voiture(d, 300, SOL - 20, "#3f6fb5", e=0.82, sens=1)
        _voiture(d, 850, SOL - 25, "#c9b037", e=0.7, sens=-1, porte=False)
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        _voiture(dd, 790, H - 40, "#b23a3a", e=1.25, sens=-1)
        for _ in range(9):  # papiers au sol
            x, y = rnd.randint(0, L), rnd.randint(SOL + 20, H - 300)
            dd.rectangle([x, y, x + rnd.randint(24, 44), y + rnd.randint(14, 24)], fill=(236, 236, 228, 230))
    elif nom == "place_vide":
        _degrade(d, (126, 138, 158), (190, 194, 204), 0, SOL - 40)
        dessin._immeubles(d, rnd, ["#857a74", "#6c7480", "#7a7f8e", "#8c8270"], fenetre="#4a5160")
        d.rectangle([0, SOL - 40, L, H], fill="#a39d93")  # pavés
        for y in range(SOL - 40, H, 46):
            for x in range(((y - SOL) // 46 % 2) * 40, L, 80):
                d.rectangle([x, y, x + 76, y + 42], fill="#968f85")
        d.ellipse([380, SOL - 110, 700, SOL - 10], fill="#6e6a64")  # fontaine à sec
        d.ellipse([400, SOL - 100, 680, SOL - 30], fill="#3e3c3a")
        d.rectangle([520, SOL - 300, 560, SOL - 60], fill="#6e6a64")
        d.ellipse([470, SOL - 330, 610, SOL - 280], fill="#7c7872")
        d.rectangle([60, SOL - 150, 300, SOL - 120], fill="#5b3f2a")  # banc
        d.rectangle([60, SOL - 220, 300, SOL - 196], fill="#5b3f2a")
        d.rectangle([80, SOL - 120, 96, SOL - 40], fill="#2e2e2e")
        d.rectangle([264, SOL - 120, 280, SOL - 40], fill="#2e2e2e")
        d.rectangle([880, SOL - 520, 892, SOL - 40], fill="#2e3138")  # arrêt de bus vide
        d.rectangle([840, SOL - 560, 932, SOL - 470], fill="#2a6fb0")
        dessin._texte_centre(d, 886, SOL - 545, "BUS", 36, "#ffffff")
    elif nom == "cabine":
        _degrade(d, (34, 24, 70), (238, 126, 72), 0, SOL - 40)
        x = -40
        while x < L:  # immeubles en ombre chinoise, fenêtres éteintes
            w, h = rnd.randint(150, 260), rnd.randint(500, 950)
            d.rectangle([x, SOL - 40 - h, x + w, SOL - 40], fill="#241c33")
            x += w + rnd.randint(-10, 15)
        _route(d)
        d.rectangle([0, SOL - 40, L, SOL - 10], fill="#4b4552")
        _cabine(d, 800, SOL - 20, 1.0)
    elif nom == "cabine_dedans":
        _degrade(d, (14, 10, 36), (60, 34, 70), 0, SOL - 40)
        for _ in range(60):
            sx, sy = rnd.uniform(0, L), rnd.uniform(0, 700)
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill="#cfc8ff")
        x = -40
        while x < L:
            w, h = rnd.randint(150, 260), rnd.randint(500, 900)
            d.rectangle([x, SOL - 40 - h, x + w, SOL - 40], fill="#140f22")
            x += w + rnd.randint(-10, 15)
        d.rectangle([0, SOL - 40, L, H], fill="#2a2532")
        d.rectangle([150, 900, 162, SOL - 40], fill="#0f0c18")  # lampadaire éteint au loin
        d.rectangle([120, 880, 200, 900], fill="#0f0c18")
        devant = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(devant)
        dd.rectangle([0, 0, 120, H], fill="#a6151b")  # montants de la cabine
        dd.rectangle([96, 0, 120, H], fill="#7d0f14")
        dd.rectangle([L - 120, 0, L, H], fill="#a6151b")
        dd.rectangle([L - 120, 0, L - 96, H], fill="#c92a30")
        dd.rectangle([0, 0, L, 190], fill="#a6151b")  # bandeau du haut
        dd.rectangle([150, 50, L - 150, 150], fill="#151515")
        dessin._texte_centre(dd, L / 2, 62, "TÉLÉPHONE", 64, "#f4f1e0")
        for gx in (380, 700):  # croisillons de la vitre
            dd.rectangle([gx - 7, 190, gx + 7, 1225], fill=(166, 21, 27, 255))
        dd.rectangle([0, 700, L, 714], fill=(166, 21, 27, 255))
        for k in range(3):  # reflets sur la vitre
            x0 = 160 + k * 330
            dd.polygon([(x0, 190), (x0 + 60, 190), (x0 - 250, 1225), (x0 - 310, 1225)], fill=(255, 255, 255, 14))
        dd.rectangle([0, 1225, L, H], fill="#a6151b")  # panneau plein du bas (cache les bras)
        dd.rectangle([0, 1225, L, 1250], fill="#c92a30")
        dd.rectangle([170, 1310, L - 170, 1760], fill="#8d1116")
        dd.rectangle([200, 1340, L - 200, 1730], fill="#9e141a")
    elif nom == "sms":  # gros plan sur le téléphone du héros, dans le noir
        _degrade(d, (16, 12, 36), (44, 26, 62), 0, H)
        for _ in range(30):  # lumières floues de la chambre
            x, y, r = rnd.uniform(0, L), rnd.uniform(0, H), rnd.uniform(20, 70)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(60, 44, 90))
        d.rounded_rectangle([170, 200, 910, 1720], radius=90, fill="#050507")
        d.rounded_rectangle([196, 226, 884, 1694], radius=70, fill="#111218")
        d.rounded_rectangle([470, 246, 610, 282], radius=18, fill="#050507")  # encoche
        d.text((250, 246), "4:12", font=dessin.police(30), fill="#e8e8f0")
        d.rectangle([196, 300, 884, 470], fill="#1c1d26")  # en-tête de la conversation
        dessin.dessiner_tete(d, 300, 330, 0.72, dessin.PERSOS["heros"], 1.0)
        d.text((390, 330), "MOI", font=dessin.police(54), fill="#ffffff")
        d.text((390, 405), "TON PROPRE NUMÉRO", font=dessin.police(28), fill="#8a8fa3")
        d.line([196, 470, 884, 470], fill="#2c2e3a", width=3)
        d.rounded_rectangle([230, 1580, 850, 1650], radius=35, fill="#22232d")  # barre de saisie
        d.text((272, 1597), "Message…", font=dessin.police(30), fill="#5d6070")
    else:
        raise ValueError(f"Décor inconnu : {nom}")
    return dessin.vignette(img, 0.34), devant


# --------------------------------------------------------------------- animations
def arriere(img, d, scene, t, prog):
    """Éléments animés derrière les personnages."""
    decor = scene["decor"]
    if decor == "cuisine":  # l'horloge avance
        cx, cy = 480, 380
        for ang, lg, ep in ((t * 6 + 200, 52, 9), (t * 90 + 40, 60, 5)):
            a = math.radians(ang)
            d.line([cx, cy, cx + math.sin(a) * lg, cy - math.cos(a) * lg], fill="#1b1b1b", width=ep)
    elif decor == "rue_vide":  # feu orange qui clignote
        if (t % 1.0) < 0.5:
            d.ellipse([902, 837, 958, 893], fill="#ffb22e")
            coller_halo(img, 930, 865, 120, (255, 180, 60), 0.6)
    elif decor == "place_vide":  # un ballon rouge s'envole, seul
        bx = 760 + math.sin(t * 1.3) * 30
        by = 1150 - t * 70
        d.line([bx, by + 70, bx - 10 + math.sin(t * 2) * 12, by + 190], fill="#e8e8e8", width=3)
        d.ellipse([bx - 45, by - 55, bx + 45, by + 70], fill="#d62828")
        d.ellipse([bx - 25, by - 35, bx - 8, by - 5], fill="#ff8a8a")
    elif decor == "cabine_dedans" and scene.get("ombre"):
        o = _doux((t - _t0(scene)) / (OMBRE_T1 - OMBRE_T0))
        if o > 0:  # grande silhouette derrière le héros
            sil = Image.new("RGBA", (L, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sil)
            cx = 770
            sd.rectangle([cx - 120, 410, cx + 120, 650], fill=(4, 3, 8, 255))
            sd.rectangle([cx - 210, 650, cx + 210, H], fill=(4, 3, 8, 255))
            sd.rectangle([cx - 300, 670, cx - 210, 1400], fill=(4, 3, 8, 255))
            sd.rectangle([cx + 210, 670, cx + 300, 1400], fill=(4, 3, 8, 255))
            sil.putalpha(sil.getchannel("A").point(lambda v: int(v * o)))
            img.paste(sil, (0, 0), sil)


def avant(img, scene, t, prog, duree):
    """Éléments animés devant les personnages + lumières (après le premier plan)."""
    decor = scene["decor"]
    d = ImageDraw.Draw(img, "RGBA")
    if decor in VOILE_FROID:  # monde vide : couleurs un peu froides
        img.paste(Image.blend(img, FROID, VOILE_FROID[decor]))
        d = ImageDraw.Draw(img, "RGBA")
    if decor == "cuisine":  # la vapeur du café encore chaud
        for k in range(7):
            ph = (t * 0.55 + k / 7) % 1.0
            y = 1350 - ph * 260
            x = 840 + math.sin(ph * 7 + k * 1.9 + t) * (12 + ph * 30)
            r = 14 + ph * 26
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(90 * math.sin(ph * math.pi))))
    elif decor == "rue_vide":  # papiers emportés par le vent
        rnd = random.Random(3)
        for k in range(6):
            v, y0, ph = rnd.uniform(160, 300), rnd.uniform(1250, 1750), rnd.uniform(0, 6)
            x = (rnd.uniform(0, L) + v * t) % (L + 200) - 100
            y = y0 + math.sin(t * 3 + ph) * 40
            a = t * 4 + ph
            w, h = 34 * math.cos(a), 22
            d.polygon([(x - w, y - h), (x + w, y - h * 0.4), (x + w, y + h), (x - w, y + h * 0.4)], fill=(240, 240, 232, 220))
    elif decor == "place_vide":  # l'écho du cri
        hx, hy, s = _heros(scene, t, prog)
        for k in range(4):
            age = (t - 0.25 - k * 0.32)
            if 0 < age < 1.6:
                r = 120 + age * 520
                a = int(170 * (1 - age / 1.6))
                cy = hy + 120 * s
                d.arc([hx - r, cy - r * 0.62, hx + r, cy + r * 0.62], 200, 340, fill=(255, 255, 255, a), width=10)
    elif decor == "sms":  # les messages arrivent un par un
        f = dessin.police(46)
        y = 520
        coller_halo(img, L / 2, 900, 700, (120, 130, 200), 0.18)
        for i, m in enumerate(scene.get("sms", [])):
            arrivee = m.get("t", VIBRE[min(i, len(VIBRE) - 1)])
            age = t - arrivee
            if age < -0.8:
                break
            if age < 0:  # « en train d'écrire… »
                d.rounded_rectangle([230, y, 380, y + 80], radius=40, fill="#2a2c38")
                for k in range(3):
                    a = 0.5 + 0.5 * math.sin(t * 9 - k * 0.9)
                    d.ellipse([262 + k * 36, y + 28, 286 + k * 36, y + 52], fill=(200, 200, 215, int(110 + 145 * a)))
                break
            lignes = _couper(m["texte"], f, 540)
            h = 34 + 62 * len(lignes)
            w = max(f.getlength(x) for x in lignes) + 64
            dy = (1 - _doux(age / 0.2)) * 30
            coul = "#c62828" if m.get("rouge") else "#2f3140"
            d.rounded_rectangle([230, y + dy, 230 + w, y + h + dy], radius=36, fill=coul)
            for j, x in enumerate(lignes):
                d.text((262, y + 16 + j * 62 + dy), x, font=f, fill="#ffffff")
            y += h + 30
    elif decor in CREPUSCULE:
        img.paste(Image.blend(img, NUIT_VIOLETTE, CREPUSCULE[decor]))
        d = ImageDraw.Draw(img, "RGBA")
        if decor == "cabine":
            on = sonne(t)
            gx0, gy0, gx1, gy1 = 691, 1064, 895, 1510
            lum = 1.0 if on else 0.55 + 0.08 * math.sin(t * 17) * math.sin(t * 5.3)
            d.rectangle([gx0, gy0, gx1, gy1], fill=(255, 236, 170, int(120 * lum)))
            coller_halo(img, 790, 1250, 330, (255, 220, 140), 0.55 * lum)
            d.rectangle([780, 1200, 830, 1290], fill="#2a2a2a")  # le téléphone
            vib = math.sin(t * 60) * 5 if on else 0
            d.rectangle([772 + vib, 1196, 838 + vib, 1214], fill="#111111")
            if on:  # ondes de sonnerie
                for k in range(3):
                    r = 70 + k * 45 + ((t * 3) % 1) * 30
                    for sx in (-1, 1):
                        d.arc([805 - r, 1240 - r, 805 + r, 1240 + r], 300 if sx > 0 else 120, 60 if sx > 0 else 240,
                              fill=(255, 240, 180, 200 - k * 55), width=8)
                f = dessin.police(70)
                d.text((560 + math.sin(t * 40) * 6, 880), "DRING !", font=f, fill="#ffe14d", stroke_width=8, stroke_fill="#000000")
        else:  # dans la cabine : le néon du plafond, le combiné à l'oreille
            gres = scene.get("ombre") and t > _t1(scene) - 0.05
            clig = 1.0
            if gres:  # le néon grésille quand la silhouette apparaît
                clig = 0.25 if (t * 13) % 1 < 0.35 else 1.0
            coller_halo(img, L / 2, 260, 520, (210, 235, 255), 0.42 * clig)
            hx, hy, s = _heros(scene, t, prog)
            tete = dessin.TETE * s
            px = hx + tete / 2
            d.rectangle([px - 8, hy + tete * 0.22, px + 34, hy + tete * 0.95], fill="#1a1a1a")  # combiné
            d.rectangle([px - 14, hy + tete * 0.40, px + 30, hy + tete * 0.78], fill=(150, 122, 108))  # main
            pts = []
            for k in range(41):  # cordon en spirale jusqu'au boîtier
                u = k / 40
                x = px + 34 + (900 - px - 34) * u + math.sin(u * 40) * 10
                y = hy + tete * 0.9 + (1180 - hy - tete * 0.9) * u + math.sin(u * math.pi) * 90 + math.cos(u * 40) * 10
                pts.append((x, y))
            d.line(pts, fill="#151515", width=7)
            d.rectangle([880, 1020, 960, 1225], fill="#3a3d44")  # boîtier du téléphone
            for i in range(3):
                for j in range(4):
                    d.rectangle([892 + i * 22, 1080 + j * 26, 906 + i * 22, 1096 + j * 26], fill="#c9ccd2")
            if scene.get("ombre"):
                o = _doux((t - _t1(scene) + 0.05) / 0.25)
                if o > 0:  # les yeux de la silhouette
                    for ex in (735, 805):
                        coller_halo(img, ex, 535, 70, (255, 255, 255), 0.7 * o)
                        d.rectangle([ex - 14, 527, ex + 14, 543], fill=(255, 255, 255, int(255 * o)))
    return img


def tremblement(scene, t):
    """Petite secousse de caméra au moment de l'apparition."""
    if scene.get("ombre") and _t1(scene) - 0.05 < t < _t1(scene) + 0.5:
        k = 1 - (t - _t1(scene) + 0.05) / 0.55
        return math.sin(t * 70) * 14 * k, math.cos(t * 53) * 10 * k, 0.04 * k
    if scene["decor"] == "sms":  # le téléphone vibre à chaque SMS
        for v in VIBRE:
            if 0 <= t - v < 0.3:
                return math.sin(t * 90) * 9, 0.0, 0.0
    return 0.0, 0.0, 0.0


def finale(img, scene, t, duree):
    """Carte de fin « PARTIE 2 / ABONNE-TOI » (scène avec "carte_fin")."""
    if not scene.get("carte_fin"):
        return img
    debut = duree - scene.get("carte_fin", 1.6)
    if t < debut:
        return img
    u = t - debut
    noir = Image.new("RGB", (L, H), (6, 5, 10))
    img = Image.blend(img, noir, _doux(u / 0.25))
    d = ImageDraw.Draw(img, "RGBA")
    k = 1 + 0.25 * (1 - _doux(u / 0.35))
    f1, f2, f3 = dessin.police(int(150 * k)), dessin.police(int(76 * k)), dessin.police(44)
    if u > 0.1:
        titre = scene.get("carte_titre", "PARTIE 2")
        w = d.textlength(titre, font=f1)
        d.text((L / 2 - w / 2, 720), titre, font=f1, fill="#ffe14d", stroke_width=12, stroke_fill="#000000")
    if u > 0.35:
        w = d.textlength("ABONNE-TOI", font=f2)
        bw = w + 110
        y = 960
        d.rounded_rectangle([L / 2 - bw / 2, y, L / 2 + bw / 2, y + 140], radius=70, fill="#e02424")
        d.text((L / 2 - w / 2, y + 22), "ABONNE-TOI", font=f2, fill="#ffffff")
    if u > 0.6:
        txt = scene.get("carte_texte", "POUR SAVOIR QUI APPELAIT…")
        w = d.textlength(txt, font=f3)
        d.text((L / 2 - w / 2, 1160), txt, font=f3, fill=(235, 235, 245, int(255 * _doux((u - 0.6) / 0.3))))
    return img


# --------------------------------------------------------------------- sons
def couper_musique(fond, scenes, sr):
    """Coupe la musique (fondu) à partir de la première scène "sans_musique"."""
    for sc in scenes:
        if sc.get("sans_musique"):
            a = int(sc["debut"] * sr)
            f = int(0.35 * sr)
            fond = fond.copy()
            fin = min(len(fond), a + f)
            fond[a:fin] *= np.linspace(1, 0, fin - a)
            fond[fin:] = 0
            break
    return fond


def _lisse(x, fen):
    c = np.cumsum(np.concatenate([np.zeros(1), x]))
    y = (c[fen:] - c[:-fen]) / fen
    return np.pad(y, (fen // 2, len(x) - len(y) - fen // 2))


def son(nom, duree, graine=0):
    rnd = np.random.default_rng(graine)
    n = int(duree * SR)
    t = np.arange(n) / SR
    if nom == "telephone":  # vieille sonnerie à clochette, un peu lointaine
        ton = np.sin(2 * np.pi * 620 * t) + 0.8 * np.sin(2 * np.pi * 935 * t) + 0.35 * np.sin(2 * np.pi * 1870 * t)
        battant = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 24 * t))
        porte = np.array([sonne(x) for x in t[::100]], dtype=np.float32)
        porte = np.repeat(porte, 100)[:n]
        porte = _lisse(porte, 300)
        s = ton * battant * porte
        e = int(0.11 * SR)
        s[e:] += 0.3 * s[:-e]  # petit écho de rue vide
    elif nom == "souffle":  # nappe grave + souffle
        b = _lisse(_lisse(rnd.standard_normal(n), 60), 60)
        b /= max(1e-6, np.abs(b).max())
        s = 0.6 * (np.sin(2 * np.pi * 49 * t) + 0.7 * np.sin(2 * np.pi * 73.4 * t)) * np.minimum(1, t / 1.0) + 0.7 * b
    elif nom == "impact":  # « BOUM » grave + crissement au moment de la silhouette
        s = 0.25 * (np.sin(2 * np.pi * 49 * t) + 0.7 * np.sin(2 * np.pi * 51.5 * t))
        a = int((OMBRE_T1 - 0.05) * SR)
        if a < n:
            u = t[a:] - t[a]
            boum = np.sin(2 * np.pi * (60 - 25 * np.minimum(u, 1)) * u) * np.exp(-u * 2.2)
            bruit = _lisse(rnd.standard_normal(n - a), 8) * np.exp(-u * 6) * 0.8
            cri = (np.sin(2 * np.pi * 2300 * u + 6 * np.sin(2 * np.pi * 7 * u))
                   + np.sin(2 * np.pi * 3110 * u)) * np.exp(-u * 1.6) * 0.12
            s[a:] += 1.6 * boum + bruit + cri
    elif nom == "vibreur":  # bzz bzz du téléphone posé sur la table
        s = np.zeros(n)
        for v in VIBRE:
            for k in range(2):
                a = int((v + k * 0.32) * SR)
                b = min(n, a + int(0.22 * SR))
                if a < n:
                    u = t[a:b] - t[a]
                    s[a:b] += np.sign(np.sin(2 * np.pi * 165 * u)) * np.sin(np.pi * u / 0.22) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * u))
    else:
        return np.zeros(n, dtype=np.float32)
    s = s / max(1e-6, np.abs(s).max())
    f = min(n // 3, int(0.3 * SR))
    if f > 0:
        s[-f:] *= np.linspace(1, 0, f)
        if nom != "impact":
            s[:f] *= np.linspace(0, 1, f)
    return s.astype(np.float32)
