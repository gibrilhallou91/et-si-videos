"""Fond « gameplay » généré par le code (aucun droit d'auteur) :
un personnage en blocs fait un parcours de plateformes au-dessus de la lave, la nuit,
vu de derrière comme dans un jeu de parkour.

Utilisation :
    jeu = Gameplay(duree=60)
    img = jeu.image(t)   # image PIL RGB 1080×1920 à l'instant t (en secondes)
"""
import bisect
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

L, H = 1080, 1920
SUR = 2.0                 # suréchantillonnage (bords plus lisses)
FOCALE = 860.0
CY_REL = 0.44             # hauteur du centre de l'image (0 = haut)
PROCHE = 0.35
LOIN = 85.0
VITESSE = 9.5             # vitesse de course (unités / s)
Y_LAVE = -7.0

BROUILLARD = np.array([34.0, 16.0, 38.0])
LUMIERE = np.array([-0.35, 0.85, -0.4])
LUMIERE = LUMIERE / np.linalg.norm(LUMIERE)
ORANGE = np.array([255.0, 110.0, 30.0])

COULEURS = ["#3fa7ff", "#9b5cff", "#2ee6a6", "#ff4fa3", "#ffd23f", "#d9dce8", "#ff7a3d"]

# sommets d'une boîte : indice = x + 2y + 4z (0 = min, 1 = max)
FACES = [(0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 5, 4), (2, 3, 7, 6), (0, 1, 3, 2), (4, 5, 7, 6)]
BITS = np.array([[i & 1, (i >> 1) & 1, (i >> 2) & 1] for i in range(8)], dtype=float)


def hexa(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def doux(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def boite(x0, x1, y0, y1, z0, z1):
    mini = np.array([x0, y0, z0])
    return mini + BITS * (np.array([x1, y1, z1]) - mini)


def rot_x(v, a, pivot):
    c, s = math.cos(a), math.sin(a)
    p = v - pivot
    y = p[:, 1] * c - p[:, 2] * s
    z = p[:, 1] * s + p[:, 2] * c
    return np.stack([p[:, 0], y, z], 1) + pivot


def rot_y(v, a, pivot):
    c, s = math.cos(a), math.sin(a)
    p = v - pivot
    x = p[:, 0] * c + p[:, 2] * s
    z = -p[:, 0] * s + p[:, 2] * c
    return np.stack([x, p[:, 1], z], 1) + pivot


class Gameplay:
    def __init__(self, duree, graine=7):
        self.duree = duree
        self.l, self.h = int(L * SUR), int(H * SUR)
        self.cx, self.cy = self.l / 2, self.h * CY_REL
        self.f = FOCALE * SUR
        self._parcours(graine, VITESSE * duree + LOIN + 30)
        self.ciel = self._ciel()
        self.vignette = self._vignette()
        hb = int(260 * SUR)
        a = np.exp(-((np.arange(hb) - hb / 2) / (hb / 4.2)) ** 2)
        a = (a * 235).astype(np.uint8)[:, None].repeat(self.l, 1)
        couleur = Image.new("RGB", (self.l, hb), tuple(int(v) for v in BROUILLARD + np.array([14, 4, 2])))
        couleur.putalpha(Image.fromarray(a))
        self.bande = couleur
        # rayons de la caméra pour la lave (calculée en basse définition puis agrandie)
        self.lw, self.lh = L // 2, H // 2
        u, v = np.meshgrid(np.arange(self.lw) + 0.5, np.arange(self.lh) + 0.5)
        f2 = FOCALE * self.lw / L
        self.ray_x = ((u - self.lw / 2) / f2).astype(np.float32)
        self.ray_y = (-(v - self.lh * CY_REL) / f2).astype(np.float32)
        # braises qui montent de la lave
        rnd = np.random.default_rng(graine + 2)
        nb = int((VITESSE * duree + LOIN + 40) / 80 * 70)
        self.braises = np.stack([rnd.uniform(-16, 16, nb), rnd.uniform(-10, VITESSE * duree + LOIN + 30, nb),
                                 rnd.uniform(0, 9, nb), rnd.uniform(0.7, 1.7, nb), rnd.uniform(0, 6.28, nb)], 1)
        rnd = np.random.default_rng(graine + 1)
        self.grain = [Image.fromarray((rnd.normal(0, 7, (H // 2, L // 2)) + 128).clip(0, 255).astype(np.uint8))
                      .resize((L, H), Image.NEAREST) for _ in range(4)]

    # ------------------------------------------------------------------ parcours
    def _parcours(self, graine, longueur):
        rnd = np.random.default_rng(graine)
        plats = [dict(x=0.0, larg=6.0, z0=-30.0, z1=7.0, y=0.0, coul=hexa("#d9dce8"))]
        z, x, y, n = 7.0, 0.0, 0.0, 0
        while z < longueur:
            n += 1
            saut = rnd.uniform(2.6, 4.4)
            long = float(rnd.choice([2.4, 2.4, 3.2, 4.5, 7.0, 10.0]))
            larg = float(rnd.uniform(2.0, 3.4)) if long < 5 else float(rnd.uniform(2.6, 4.0))
            x = float(np.clip(x + rnd.uniform(-2.4, 2.4), -4.5, 4.5))
            y = float(np.clip(y + rnd.choice([-0.9, 0, 0, 0.5, 0.9]), -2.0, 3.0))
            coul = hexa(COULEURS[rnd.integers(len(COULEURS))])
            plats.append(dict(x=x, larg=larg, z0=z + saut, z1=z + saut + long, y=y, coul=coul,
                              damier=n % 9 == 0))
            z = z + saut + long
        self.plats = plats
        self.debuts = [p["z0"] for p in plats]
        # pièces : au sommet de chaque saut et le long des grandes plateformes
        pieces = []
        for a, b in zip(plats, plats[1:]):
            za, zb = a["z1"] - 0.3, b["z0"] + 0.5
            zm = (za + zb) / 2
            xm, ym = self.position(zm)[:2]
            pieces.append(np.array([xm, ym + 1.3, zm]))
            if b["z1"] - b["z0"] > 6:
                for k in (0.35, 0.65):
                    zz = b["z0"] + k * (b["z1"] - b["z0"])
                    pieces.append(np.array([b["x"], b["y"] + 1.3, zz]))
        self.pieces = pieces

    def _segment(self, z):
        i = max(0, bisect.bisect_right(self.debuts, z) - 1)
        return i

    def position(self, z):
        """(x, y des pieds, en_l_air, progression du saut) du joueur quand il est en z."""
        i = self._segment(z)
        p = self.plats[i]
        if z <= p["z1"] - 0.3 or i + 1 >= len(self.plats):
            if i > 0 and z < p["z0"] + 0.5:  # fin d'atterrissage du saut précédent
                return self._saut(self.plats[i - 1], p, z)
            return p["x"], p["y"], False, 0.0
        return self._saut(p, self.plats[i + 1], z)

    def _saut(self, a, b, z):
        za, zb = a["z1"] - 0.3, b["z0"] + 0.5
        t = min(1.0, max(0.0, (z - za) / (zb - za)))
        h = 1.4 + 0.22 * (zb - za) + max(0.0, b["y"] - a["y"])
        y = a["y"] + (b["y"] - a["y"]) * t + 4 * h * t * (1 - t)
        x = a["x"] + (b["x"] - a["x"]) * doux(t)
        return x, y, 0.0 < t < 1.0, t

    def _y_camera(self, z):
        """Hauteur lissée (sans les bonds) pour une caméra qui ne secoue pas."""
        acc, poids = 0.0, 0.0
        for dz in np.linspace(-6, 6, 13):
            i = self._segment(z + dz)
            w = math.exp(-(dz / 4) ** 2)
            acc += self.plats[i]["y"] * w
            poids += w
        return acc / poids

    # ------------------------------------------------------------------ fonds
    def _ciel(self):
        y = np.linspace(0, 1, self.h)[:, None]
        haut, bas = np.array([6, 4, 18]), BROUILLARD
        k = np.clip(y / (CY_REL * 1.05), 0, 1) ** 1.6
        img = (haut * (1 - k) + bas * k)[:, None, :].repeat(self.l, 1).reshape(self.h, self.l, 3)
        ciel = Image.fromarray(img.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(ciel)
        rnd = np.random.default_rng(3)
        for _ in range(260):
            sx, sy = rnd.uniform(0, self.l), rnd.uniform(0, self.cy * 0.85) ** 1.0
            r = rnd.uniform(0.8, 2.6) * SUR
            v = int(rnd.uniform(120, 255) * (1 - sy / self.cy * 0.7))
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(v, v, min(255, v + 20)))
        # lune
        lx, ly, r = self.l * 0.78, self.h * 0.12, 95 * SUR
        halo = Image.new("L", ciel.size, 0)
        ImageDraw.Draw(halo).ellipse([lx - r * 2.6, ly - r * 2.6, lx + r * 2.6, ly + r * 2.6], fill=70)
        halo = halo.filter(ImageFilter.GaussianBlur(60 * SUR))
        ciel = Image.composite(Image.new("RGB", ciel.size, (190, 190, 230)), ciel, halo)
        d = ImageDraw.Draw(ciel)
        d.ellipse([lx - r, ly - r, lx + r, ly + r], fill=(236, 236, 250))
        for (ox, oy, rr) in [(-0.3, -0.2, 0.22), (0.25, 0.25, 0.16), (0.1, -0.4, 0.1)]:
            d.ellipse([lx + ox * r - rr * r, ly + oy * r - rr * r, lx + ox * r + rr * r, ly + oy * r + rr * r],
                      fill=(214, 214, 232))
        return ciel

    def _vignette(self):
        y, x = np.mgrid[0:H, 0:L]
        dx, dy = (x - L / 2) / (L / 2), (y - H / 2) / (H / 2)
        r = np.sqrt(dx ** 2 * 1.1 + dy ** 2 * 0.9)
        garde = np.clip(1.15 - 0.55 * r ** 2.2, 0.25, 1.0) * 0.9
        return Image.fromarray((garde * 255).astype(np.uint8))

    # ------------------------------------------------------------------ 3D
    def _camera(self, t):
        z = t * VITESSE
        x, _, _, _ = self.position(z)
        xs = np.mean([self.position(z + dz)[0] for dz in (-3, -1.5, 0, 1.5, 3)])
        yc = self._y_camera(z)
        balance = 0.25 * math.sin(t * 0.7)
        pos = np.array([xs * 0.9 + balance, yc + 4.0, z - 7.0])
        cible = np.array([xs * 0.95, yc + 0.9, z + 10.0])
        av = cible - pos
        av /= np.linalg.norm(av)
        dr = np.cross([0.0, 1.0, 0.0], av)
        dr /= np.linalg.norm(dr)
        ht = np.cross(av, dr)
        return pos, dr, ht, av

    def _projeter(self, pts, cam):
        pos, dr, ht, av = cam
        p = pts - pos
        return np.stack([p @ dr, p @ ht, p @ av], -1)

    def _ecran(self, pc):
        return np.stack([self.cx + self.f * pc[..., 0] / pc[..., 2],
                         self.cy - self.f * pc[..., 1] / pc[..., 2]], -1)

    def _couper(self, poly):
        """Coupe un polygone (coordonnées caméra) au plan proche."""
        sortie = []
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            ia, ib = a[2] >= PROCHE, b[2] >= PROCHE
            if ia:
                sortie.append(a)
            if ia != ib:
                k = (PROCHE - a[2]) / (b[2] - a[2])
                sortie.append(a + (b - a) * k)
        return np.array(sortie) if len(sortie) >= 3 else None

    def _teinte(self, base, normale, hauteur, prof):
        lum = 0.42 + 0.58 * max(0.0, float(normale @ LUMIERE))
        c = base * lum
        lueur = max(0.0, -normale[1]) * 0.55 + 0.18
        c = c + ORANGE * lueur * math.exp(-(hauteur - Y_LAVE) / 7.0)
        k = min(1.0, max(0.0, (prof - 18) / (LOIN - 18))) ** 1.3
        c = c * (1 - k) + BROUILLARD * k
        return tuple(int(v) for v in np.clip(c, 0, 255))

    def _boites(self, d, boites, cam, contour=True, biseau=False):
        """boites : liste de (sommets 8×3, couleur de base, couleurs par face ou None)."""
        pos = cam[0]
        polys = []
        for sommets, base, speciales in boites:
            centre = sommets.mean(0)
            pc = self._projeter(sommets, cam)
            if pc[:, 2].max() < PROCHE:
                continue
            for k, face in enumerate(FACES):
                fc = sommets[list(face)].mean(0)
                n = fc - centre
                n /= np.linalg.norm(n) + 1e-9
                if n @ (pos - fc) <= 0:
                    continue
                poly = pc[list(face)]
                if poly[:, 2].min() < PROCHE:
                    poly = self._couper(poly)
                    if poly is None:
                        continue
                ecran = self._ecran(poly)
                if (ecran[:, 0].max() < 0 or ecran[:, 0].min() > self.l
                        or ecran[:, 1].max() < 0 or ecran[:, 1].min() > self.h):
                    continue
                coul_base = speciales[k] if speciales and speciales[k] is not None else base
                coul = self._teinte(coul_base, n, fc[1], max(PROCHE, poly[:, 2].mean()))
                polys.append((poly[:, 2].mean(), ecran, coul, biseau and k == 3))
        for _, ecran, coul, bord in sorted(polys, key=lambda p: -p[0]):
            pts = [tuple(v) for v in ecran]
            fonce = tuple(int(c * 0.55) for c in coul)
            if bord:  # biseau clair sur le dessus des plateformes
                clair = tuple(min(255, int(c * 1.18 + 18)) for c in coul)
                d.polygon(pts, fill=clair, outline=fonce, width=int(2 * SUR))
                centre = ecran.mean(0)
                d.polygon([tuple(centre + (v - centre) * 0.84) for v in ecran], fill=coul)
                continue
            d.polygon(pts, fill=coul, outline=fonce if contour else None, width=int(2 * SUR) if contour else 0)

    def _lave(self, img, cam, t):
        """Lave continue et animée : chaque pixel est projeté sur le plan de lave."""
        pos, dr, ht, av = cam
        dx = self.ray_x[..., None] * dr + self.ray_y[..., None] * ht + av
        dy = dx[..., 1]
        touche = dy < -1e-3
        k = np.where(touche, (Y_LAVE - pos[1]) / np.where(touche, dy, -1.0), 0.0)
        x = pos[0] + k * dx[..., 0]
        z = pos[2] + k * dx[..., 2]
        w1 = np.sin(0.23 * z + 0.8 * np.sin(0.17 * x + 0.5 * t) + 0.35 * t)
        w2 = np.sin(0.21 * x + 0.9 * np.sin(0.19 * z - 0.4 * t) - 0.3 * t)
        veines = np.exp(-((w1 + w2) * 2.6) ** 2) * np.clip(1.15 - k / 55, 0.25, 1.0)
        croute = np.sin(0.62 * x + np.sin(0.5 * z + t)) * np.sin(0.55 * z - 0.3 * t)
        base = 0.5 + 0.5 * np.sin(0.07 * x - 0.05 * z + 0.25 * t) * np.sin(0.05 * x + 0.08 * z - 0.2 * t)
        sombre, orange, jaune = np.array([105, 12, 6.0]), np.array([235, 78, 16.0]), np.array([255, 214, 96.0])
        c = sombre + (orange - sombre) * (0.12 + 0.62 * base * (0.8 + 0.2 * croute))[..., None]
        c = c * (1 - veines[..., None]) + jaune * veines[..., None]
        f = (np.clip((k - 10) / (LOIN - 10), 0, 1) ** 1.1)[..., None]
        c = c * (1 - f) + (BROUILLARD + np.array([40, 6, 0])) * f
        lave = Image.fromarray(c.clip(0, 255).astype(np.uint8)).resize((self.l, self.h), Image.BILINEAR)
        masque = Image.fromarray((touche * 255).astype(np.uint8)).resize((self.l, self.h), Image.BILINEAR)
        img.paste(lave, (0, 0), masque)

    def _braises(self, d, cam, t):
        pos = cam[0]
        b = self.braises
        b = b[(b[:, 1] > pos[2] + 1) & (b[:, 1] < pos[2] + 60)]
        if not len(b):
            return
        h = (b[:, 2] + t * b[:, 3]) % 9.0
        pts = np.stack([b[:, 0] + 0.4 * np.sin(t * 1.3 + b[:, 4]), Y_LAVE + h, b[:, 1]], 1)
        pc = self._projeter(pts, cam)
        ok = pc[:, 2] > PROCHE
        ecran = self._ecran(pc[ok])
        for (sx, sy), prof, hh in zip(ecran, pc[ok, 2], h[ok]):
            r = max(1.2, 0.09 * self.f / prof)
            a = int(230 * (1 - hh / 9) * min(1, (60 - prof) / 20))
            if a <= 8:
                continue
            d.ellipse([sx - r * 2.2, sy - r * 2.2, sx + r * 2.2, sy + r * 2.2], fill=(255, 120, 40, a // 5))
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 200, 110, a))

    def _joueur(self, t):
        z = t * VITESSE
        x, y, en_air, ts = self.position(z)
        x2 = self.position(z + 0.6)[0]
        lacet = math.atan2(x2 - x, 0.6) * 0.8
        phase = z / 2.4 * math.pi
        bob = 0.0 if en_air else 0.09 * abs(math.sin(phase))
        pied = np.array([x, y + bob, z])
        skin, sweat, jean, chev = hexa("#f1c27d"), hexa("#2bb3a3"), hexa("#2b3550"), hexa("#3b2416")
        w = doux(min(ts / 0.18, 1.0)) * doux(min((1 - ts) / 0.18, 1.0)) if en_air else 0.0
        course = (0.75 * math.sin(phase), -0.75 * math.sin(phase), -0.8 * math.sin(phase), 0.8 * math.sin(phase))
        air = (0.9, -0.5, -2.3, -2.0)
        a_g, a_d, b_g, b_d = (c * (1 - w) + s * w for c, s in zip(course, air))
        parts = []

        def membre(dx, y0, y1, ep, angle, couleur, pivot_y):
            v = boite(x + dx - ep / 2, x + dx + ep / 2, y + bob + y0, y + bob + y1, z - ep / 2, z + ep / 2)
            v = rot_x(v, angle, np.array([x, y + bob + pivot_y, z]))
            return v, couleur

        parts.append(membre(-0.22, 0.0, 0.85, 0.4, a_g, jean, 0.85))
        parts.append(membre(0.22, 0.0, 0.85, 0.4, a_d, jean, 0.85))
        parts.append((boite(x - 0.46, x + 0.46, y + bob + 0.85, y + bob + 1.75, z - 0.24, z + 0.24), sweat))
        parts.append(membre(-0.62, 0.95, 1.75, 0.3, b_g, sweat, 1.62))
        parts.append(membre(0.62, 0.95, 1.75, 0.3, b_d, sweat, 1.62))
        parts.append((boite(x - 0.3, x + 0.3, y + bob + 1.78, y + bob + 2.38, z - 0.3, z + 0.3), skin))
        parts.append((boite(x - 0.32, x + 0.32, y + bob + 2.22, y + bob + 2.46, z - 0.34, z + 0.3), chev))
        res = []
        for v, c in parts:
            v = rot_y(v, lacet, pied)
            res.append((v, c, [None, None, None, None, None, None]))
        # ombre portée simplifiée sur la plateforme
        return res, pied

    def _pieces(self, d, cam, t):
        z = t * VITESSE
        pos = cam[0]
        for i, p in enumerate(self.pieces):
            if p[2] < z - 4 or p[2] > pos[2] + LOIN:
                continue
            age = (z - p[2]) / VITESSE
            if age > 0.15:
                continue
            spin = t * 3.2 + i + max(0.0, age) * 40
            r = 0.42 * (1 - max(0.0, age) / 0.15)
            ang = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            local = np.stack([r * np.cos(ang) * math.cos(spin), r * np.sin(ang), r * np.cos(ang) * math.sin(spin)], 1)
            pc = self._projeter(local + p + np.array([0, 0.12 * math.sin(t * 3 + i), 0]), cam)
            if pc[:, 2].min() < PROCHE:
                continue
            ecran = self._ecran(pc)
            prof = pc[:, 2].mean()
            k = min(1.0, max(0.0, (prof - 18) / (LOIN - 18)))
            alpha = 255
            c = np.array([255, 214, 64]) * (1 - k) + BROUILLARD * k
            bord = np.array([190, 120, 20]) * (1 - k) + BROUILLARD * k
            d.polygon([tuple(q) for q in ecran], fill=tuple(int(v) for v in c) + (alpha,),
                      outline=tuple(int(v) for v in bord) + (alpha,), width=int(3 * SUR))

    def image(self, t, sombre=0.0):
        cam = self._camera(t)
        img = self.ciel.copy()
        self._lave(img, cam, t)
        _, dr, ht, av = cam
        y_hor = self.cy - self.f * ht[2] / max(1e-3, av[2])
        bande = self.bande
        img.paste(bande, (0, int(y_hor - bande.height / 2)), bande)
        d = ImageDraw.Draw(img, "RGBA")
        self._braises(d, cam, t)
        pos = cam[0]
        visibles = [p for p in self.plats if p["z1"] > pos[2] - 2 and p["z0"] < pos[2] + LOIN]
        boites = []
        for p in sorted(visibles, key=lambda p: -abs(((p["z0"] + p["z1"]) / 2) - pos[2])):
            hl = p["larg"] / 2
            v = boite(p["x"] - hl, p["x"] + hl, p["y"] - 1.0, p["y"], p["z0"], p["z1"])
            dessus = hexa("#f2f2f2") if p.get("damier") else None
            boites.append((v, p["coul"], [None, None, None, dessus, None, None]))
        self._boites(d, boites, cam, biseau=True)
        # ombre douce du joueur sur sa plateforme
        joueur, pied = self._joueur(t)
        i = self._segment(pied[2])
        sol = self.plats[i]
        if sol["z0"] <= pied[2] <= sol["z1"]:
            haut = pied[1] - sol["y"]
            r = 0.55 / (1 + haut * 0.3)
            ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
            cercle = np.stack([pied[0] + r * np.cos(ang), np.full(16, sol["y"] + 0.01), pied[2] + r * 0.8 * np.sin(ang)], 1)
            pc = self._projeter(cercle, cam)
            if pc[:, 2].min() > PROCHE:
                d.polygon([tuple(q) for q in self._ecran(pc)], fill=(0, 0, 0, 90))
        self._pieces(d, cam, t)
        self._boites(d, joueur, cam)
        img = img.resize((L, H), Image.LANCZOS)
        # ambiance horreur : vignette, grain léger, assombrissement réglable
        noir = Image.new("RGB", (L, H), (0, 0, 0))
        img = Image.composite(img, noir, self.vignette)
        if sombre > 0:
            img = Image.blend(img, noir, min(0.85, sombre))
        g = self.grain[int(t * 24) % len(self.grain)]
        img = Image.blend(img, Image.merge("RGB", (g, g, g)), 0.05)
        return img


if __name__ == "__main__":
    import sys
    import time
    jeu = Gameplay(20)
    t0 = time.time()
    for k, t in enumerate([0.5, 3.2, 7.7, 12.0]):
        jeu.image(t).save(f"/tmp/gameplay_{k}.png")
    print(f"{(time.time() - t0) / 4 * 1000:.0f} ms / image", file=sys.stderr)
