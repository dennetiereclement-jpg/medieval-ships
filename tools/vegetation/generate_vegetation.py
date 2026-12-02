#!/usr/bin/env python3
"""Vegetation necromantique (1.37.0) : textures pixel art, modeles, blockstates, items, loot tables, tags, traductions.

    python3 tools/vegetation/generate_vegetation.py              # ecrit tout dans src/main/resources
    python3 tools/vegetation/generate_vegetation.py --preview D  # + planches de controle (agrandies) dans le dossier D

Reproductible : chaque texture vient d'une graine fixe (modele, forme, variante) ; relancer le script redonne les memes
fichiers octet pour octet.

10 modeles x 4 variantes = 40 plantes `medievalships:<modele>_<variante>` + 4 terres (`terre_sanguine`, `terre_impie`,
`terre_necrotique`, `terre_spectrale`). Pour chaque plante, 3 FORMES reellement differentes (nombre de brins, hauteurs,
disposition, silhouette), chacune tournee de 0/90/180/270 degres au hasard du bloc (blockstate a 12 entrees) : avec le
decalage aleatoire XZ du bloc (comme l'herbe vanilla), un grand champ ne montre pas de motif repete.

Rendu :
  - plantes : deux plans CROISES (modele vanilla `cross`), textures transparentes 16x16 (l'herbe haute : deux moities
    16x16 d'un dessin 16x32) ; sang / impie / necrotique : chaque texel opaque (alpha 255) ou vide (alpha 0), couche
    CUTOUT ; spectral : texels partiellement transparents (alpha 150-225, fantome), couche TRANSLUCENT ;
  - extremites lumineuses : texture SEPAREE `<...>_lueur.png` posee sur les MEMES plans (elements de geometrie identique
    avec "light_emission", comme le modele vanilla `cross_emissive` de l'oeil de nuit) ; ses texels ne recouvrent JAMAIS
    un texel non vide de la base (verifie ici et par le test JUnit) ; animee lentement (.mcmeta, 4 images interpolees :
    une pulsation douce, chaque texel avec sa phase) ;
  - racines rampantes : une plaque plate a 0.25 px du sol (comme la litiere de feuilles vanilla), sans decalage ;
  - terres : cube plein + fissures lumineuses (meme cube, texture de fissures emissive par-dessus, comme la surcouche du
    bloc d'herbe vanilla), 4 rotations x (normal / miroir).

Ce script ecrit aussi : modeles de bloc et d'item, definitions d'items (assets/<ns>/items), blockstates, loot tables
(herbes : cisailles ou Toucher de soie, comme l'herbe vanilla ; les autres plantes et les terres se donnent toujours
elles-memes), tags (sol des plantes, pelle pour les terres, epee, remplacables) et les 44 noms FR / EN (ajoutes a la fin
des fichiers de langue, sans toucher aux autres entrees).
"""
import json
import math
import os
import random
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", "medievalships")
DATA = os.path.join(RES, "data", "medievalships")
MC_DATA = os.path.join(RES, "data", "minecraft")
NS = "medievalships"

# ---------------------------------------------------------------------------------------------------------- catalogue
# (cle, nom FR, nom EN, forme) -- meme ordre que fr.medievalships.core.VegetationTypes.Model
MODELS = [
    ("herbe_courte", "Herbe courte", "Short Grass", "cross"),
    ("herbe_moyenne", "Herbe moyenne", "Medium Grass", "cross"),
    ("herbe_haute", "Herbe haute", "Tall Grass", "double"),
    ("touffe_herbe", "Touffe d'herbe dense", "Dense Grass Tuft", "cross"),
    ("fougere_corrompue", "Fougère corrompue", "Corrupted Fern", "cross"),
    ("plante_epineuse", "Petite plante épineuse", "Small Thorny Plant", "cross"),
    ("buisson_mort", "Buisson mort contaminé", "Contaminated Dead Bush", "cross"),
    ("fleurs_necromantiques", "Petites fleurs nécromantiques", "Small Necromantic Flowers", "cross"),
    ("racines_rampantes", "Racines rampantes", "Creeping Roots", "flat"),
    ("ronces_corrompues", "Ronces corrompues", "Corrupted Brambles", "cross"),
]
GRASSES = {"herbe_courte", "herbe_moyenne", "herbe_haute", "touffe_herbe"}
# (suffixe, libelle FR, libelle EN, id de la terre, nom FR, nom EN) -- ordre de VegetationTypes.Variant
VARIANTS = [
    ("sang", "sang", "Blood", "terre_sanguine", "Terre sanguine", "Sanguine Soil"),
    ("impie", "impie", "Unholy", "terre_impie", "Terre impie", "Unholy Soil"),
    ("necrotique", "nécrotique", "Necrotic", "terre_necrotique", "Terre nécrotique", "Necrotic Soil"),
    ("spectral", "spectral", "Spectral", "terre_spectrale", "Terre spectrale", "Spectral Soil"),
]
SHAPES = 3  # formes par plante
ROTATIONS = (0, 90, 180, 270)

# ---------------------------------------------------------------------------------------------------------- palettes
# blade : degrade des brins / tiges, du pied (sombre) vers le haut ; leaf : feuilles ; wood : brindilles mortes ;
# tip : extremite NON lumineuse ; glow : extremite lumineuse (texture emissive) ; accent : veines / pourriture / runes ;
# petal : petales des fleurs ; glow_models : modeles qui ont des texels emissifs ; emission : "light_emission" (0-15) ;
# frametime : duree d'une image de l'animation des lueurs (ticks) ; alpha : (pied, sommet) des texels de la base.
PALETTES = {
    "sang": dict(
        blade=[(22, 8, 10), (34, 10, 13), (48, 12, 17), (66, 14, 22), (92, 17, 27)],
        leaf=[(30, 9, 12), (52, 12, 18), (78, 16, 25), (104, 20, 31)],
        wood=[(26, 14, 14), (40, 20, 19), (58, 28, 26), (74, 36, 32)],
        tip=[(176, 22, 32), (214, 40, 46)],
        glow=[(255, 64, 60), (236, 30, 40)],
        accent=[(150, 14, 26), (122, 10, 20)],
        petal=[(124, 12, 24), (168, 22, 34), (96, 10, 20)],
        extra=[(152, 64, 72)],
        glow_models={"fleurs_necromantiques", "plante_epineuse", "racines_rampantes"},
        emission=7, frametime=10, alpha=(255, 255),
    ),
    "impie": dict(
        blade=[(14, 26, 10), (22, 40, 14), (32, 56, 18), (46, 78, 22), (62, 102, 28)],
        leaf=[(18, 34, 12), (30, 54, 16), (46, 80, 22), (66, 108, 30)],
        wood=[(30, 30, 18), (44, 42, 24), (60, 56, 30), (76, 70, 36)],
        tip=[(122, 196, 52), (150, 224, 64)],
        glow=[(176, 255, 84), (128, 236, 52)],
        accent=[(78, 62, 26), (98, 80, 30), (176, 190, 60)],
        petal=[(84, 140, 34), (110, 170, 44), (60, 100, 26)],
        extra=[(194, 208, 72)],
        glow_models={"herbe_courte", "herbe_moyenne", "herbe_haute", "touffe_herbe", "fougere_corrompue", "plante_epineuse",
                     "fleurs_necromantiques", "racines_rampantes", "ronces_corrompues"},
        emission=10, frametime=20, alpha=(255, 255),
    ),
    "necrotique": dict(
        blade=[(10, 6, 14), (18, 10, 26), (28, 16, 40), (42, 22, 60), (58, 30, 84)],
        leaf=[(14, 8, 20), (26, 14, 38), (42, 22, 62), (62, 34, 92)],
        wood=[(16, 12, 20), (26, 20, 32), (38, 28, 46), (52, 38, 62)],
        tip=[(132, 54, 220), (160, 80, 244)],
        glow=[(214, 140, 255), (160, 70, 255)],
        accent=[(90, 44, 140), (120, 52, 176), (196, 64, 214)],
        petal=[(58, 28, 92), (84, 40, 128), (36, 18, 58)],
        extra=[(196, 64, 214)],
        glow_models={m[0] for m in MODELS},
        emission=15, frametime=14, alpha=(255, 255),
    ),
    "spectral": dict(
        blade=[(8, 66, 70), (12, 96, 98), (20, 130, 128), (34, 172, 164), (70, 214, 202)],
        leaf=[(10, 82, 86), (18, 116, 116), (32, 160, 154), (76, 210, 198)],
        wood=[(22, 80, 84), (34, 108, 110), (54, 144, 142), (92, 190, 184)],
        tip=[(90, 230, 216), (150, 250, 238)],
        glow=[(196, 255, 248), (96, 240, 226)],
        accent=[(60, 170, 164), (120, 220, 210), (200, 255, 250)],
        petal=[(60, 180, 172), (100, 214, 204), (40, 140, 136)],
        extra=[(220, 255, 252)],
        glow_models={m[0] for m in MODELS},
        emission=14, frametime=24, alpha=(150, 225),
    ),
}

SOILS = {
    # base (sombre -> clair), taches (pourriture), fissures (sombres), lueur des fissures, emission
    "sang": dict(base=[(34, 12, 12), (46, 16, 15), (58, 21, 19), (72, 27, 24)], spot=[(88, 18, 22), (26, 8, 9), (110, 74, 66)],
                 crack=(16, 5, 6), glow=[(198, 26, 34), (150, 14, 24)], emission=4, seed=11),
    "impie": dict(base=[(22, 28, 14), (30, 38, 18), (40, 48, 22), (52, 60, 28)], spot=[(70, 56, 26), (16, 20, 10), (150, 168, 54)],
                  crack=(10, 14, 6), glow=[(150, 240, 64), (100, 200, 40)], emission=6, seed=23),
    "necrotique": dict(base=[(18, 12, 24), (26, 17, 34), (35, 23, 45), (46, 30, 58)], spot=[(60, 32, 84), (10, 6, 14), (86, 70, 96)],
                       crack=(6, 4, 9), glow=[(186, 96, 255), (140, 56, 236)], emission=8, seed=37),
    "spectral": dict(base=[(18, 40, 40), (24, 52, 52), (31, 64, 64), (40, 78, 77)], spot=[(52, 104, 104), (12, 28, 28), (150, 210, 204)],
                     crack=(8, 20, 20), glow=[(130, 255, 240), (70, 222, 208)], emission=8, seed=41),
}


def seed_of(*parts):
    h = 2166136261
    for p in "|".join(str(x) for x in parts).encode("utf-8"):
        h = ((h ^ p) * 16777619) & 0xFFFFFFFF
    return h


# ---------------------------------------------------------------------------------------------------------- canevas
class Tex:
    """Deux couches RGBA : la base (plan de la plante) et la lueur (texels emissifs, disjoints de la base)."""

    def __init__(self, w, h, pal):
        self.w, self.h, self.pal = w, h, pal
        self.base = np.zeros((h, w, 4), dtype=np.int32)
        self.glow = np.zeros((h, w, 4), dtype=np.int32)

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def px(self, x, y, c, over=True):
        x, y = int(x), int(y)
        if not self.inside(x, y):
            return
        if not over and self.base[y, x, 3] > 0:
            return
        self.base[y, x, :3] = c
        self.base[y, x, 3] = 255
        self.glow[y, x, 3] = 0

    def gx(self, x, y, c):
        """Texel lumineux : dans la texture de lueur, et vide dans la base (jamais superposes)."""
        x, y = int(x), int(y)
        if not self.inside(x, y):
            return
        self.glow[y, x, :3] = c
        self.glow[y, x, 3] = 255
        self.base[y, x, 3] = 0

    def tip(self, x, y, k=0, glows=None):
        """Extremite d'un brin : lumineuse si la variante allume ce modele, sinon couleur de pointe dans la base."""
        glows = self.glows if glows is None else glows
        if glows:
            self.gx(x, y, self.pal["glow"][k % len(self.pal["glow"])])
        else:
            self.px(x, y, self.pal["tip"][k % len(self.pal["tip"])])

    def solid(self, x, y):
        x, y = int(x), int(y)
        return self.inside(x, y) and (self.base[y, x, 3] > 0 or self.glow[y, x, 3] > 0)

    def clear(self, x, y):
        x, y = int(x), int(y)
        if self.inside(x, y):
            self.base[y, x, 3] = 0
            self.glow[y, x, 3] = 0


def grad(colors, t):
    t = max(0.0, min(1.0, t))
    i = min(len(colors) - 1, int(t * len(colors)))
    return colors[i]


def line_points(x0, y0, x1, y1):
    """Pixels d'un segment, connexes (8 voisins) : extremites arrondies d'abord."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    pts = []
    n = max(abs(x1 - x0), abs(y1 - y0)) + 1
    for i in range(n):
        t = i / max(1, n - 1)
        pts.append((int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))))
    return pts


def blade(tx, x0, y0, h, lean, curve, colors, rng, tip_len=1, tip_chance=1.0, wide=0, droop=0.0, back=False):
    """Un brin d'herbe : du pied (x0, y0) vers le haut sur h pixels ; lean = pente, curve = courbure, droop = pointe qui
    retombe vers l'exterieur ; wide = nombre de pixels doubles au pied ; back = brin du fond (plus sombre). Les pixels
    successifs se touchent (diagonale au plus)."""
    pix = []
    for i in range(h):
        d = droop * max(0.0, i - h * 0.55) ** 2
        x = x0 + lean * i + curve * i * i + (d if lean >= 0 else -d)
        p = (int(round(x)), int(y0 - i))
        if pix and abs(p[0] - pix[-1][0]) > 1:
            step = 1 if p[0] > pix[-1][0] else -1
            for xx in range(pix[-1][0] + step, p[0], step):
                pix.append((xx, pix[-1][1]))
        pix.append(p)
    cols = colors[:-1] if back else colors[1:] if len(colors) > 3 else colors
    n = len(pix)
    for k, (x, y) in enumerate(pix):
        tx.px(x, y, grad(cols, k / max(1, n - 1)))
        if wide and k < wide:
            tx.px(x + (1 if lean >= 0 else -1), y, cols[0], over=False)
    if not back and rng.random() < tip_chance:
        for k in range(min(tip_len, n)):
            x, y = pix[n - 1 - k]
            tx.tip(x, y, k)
    return pix


def walk(x0, y0, ang0, length, bend, rng=None, wobble=0.0):
    """Un trace qui tourne peu a peu : angle de depart ang0 (radians, pi/2 = vers le haut), bend = rotation totale ;
    renvoie des pixels connexes (de 8 voisins) et l'angle a chaque pixel."""
    pts, angs = [], []
    x, y = float(x0), float(y0)
    for i in range(length):
        t = i / max(1, length - 1)
        a = ang0 + bend * t + (rng.uniform(-wobble, wobble) if rng and wobble else 0.0)
        p = (int(round(x)), int(round(y)))
        if not pts or p != pts[-1]:
            if pts and max(abs(p[0] - pts[-1][0]), abs(p[1] - pts[-1][1])) > 1:
                for q in line_points(pts[-1][0], pts[-1][1], p[0], p[1])[1:-1]:
                    pts.append(q)
                    angs.append(a)
            pts.append(p)
            angs.append(a)
        x += math.cos(a)
        y -= math.sin(a)
    return pts, angs


# ---------------------------------------------------------------------------------------------------------- details
def variant_details(tx, rng, variant, kind):
    """Le caractere de chaque variante, ajoute sur la silhouette : veines de sang, pourriture et trous, eclats magiques,
    reflets fantomes."""
    pal = tx.pal
    H, W = tx.h, tx.w
    cells = [(x, y) for y in range(H) for x in range(W) if tx.base[y, x, 3] > 0]
    if not cells:
        return
    if variant == "sang":
        # petites veines sanguines : des texels rouge sombre dans les tiges et les feuilles, et quelques gouttes
        for (x, y) in rng.sample(cells, max(1, len(cells) // 11)):
            tx.base[y, x, :3] = pal["accent"][rng.randrange(len(pal["accent"]))]
        if kind in ("plant", "tall"):
            for _ in range(rng.randint(1, 3)):
                x, y = rng.choice(cells)
                if y < H - 3 and not tx.solid(x, y + 1) and not tx.solid(x, y + 2):
                    tx.px(x, y + 1, pal["tip"][0])
    elif variant == "impie":
        # pourriture : taches brunes et jaunatres, quelques texels manquants (feuilles rongees)
        for (x, y) in rng.sample(cells, max(1, len(cells) // 9)):
            tx.base[y, x, :3] = pal["accent"][rng.randrange(len(pal["accent"]))]
        if kind != "flat":
            for (x, y) in rng.sample(cells, max(0, len(cells) // 32)):
                if y < H - 3:
                    tx.clear(x, y)
    elif variant == "necrotique":
        # eclats violets (non lumineux) dans le noir des tiges
        for (x, y) in rng.sample(cells, max(1, len(cells) // 10)):
            tx.base[y, x, :3] = pal["accent"][rng.randrange(2)]
    elif variant == "spectral":
        # quelques reflets pales
        for (x, y) in rng.sample(cells, max(1, len(cells) // 12)):
            tx.base[y, x, :3] = pal["accent"][rng.randrange(len(pal["accent"]))]


def finish_alpha(tx, variant, kind):
    """Alpha final de la base : 255 (cutout) ; spectral : de alpha[0] au pied a alpha[1] au sommet (plat : uniforme)."""
    a0, a1 = tx.pal["alpha"]
    if a0 == 255 and a1 == 255:
        return
    H = tx.h
    for y in range(H):
        t = 1.0 - y / max(1, H - 1)
        a = int(round(a0 + (a1 - a0) * (0.5 if kind == "flat" else t)))
        row = tx.base[y]
        mask = row[:, 3] > 0
        row[mask, 3] = a


# ---------------------------------------------------------------------------------------------------------- modeles
def grass_field(tx, rng, roots, hs, lean, curve=0.03, droop=(0.0,), wide=(0, 0, 2), tip_chance=0.7, tip_len=(1,), out_from=None,
                back_share=0.35):
    """Des brins : d'abord ceux du fond (sombres), puis ceux de devant ; out_from = x d'un centre dont les brins s'ecartent."""
    g = tx.h - 1
    order = [(rng.random() < back_share, x) for x in roots]
    order.sort(key=lambda o: not o[0])
    for back, x in order:
        h = rng.randint(*hs)
        ln = rng.uniform(-lean, lean)
        if out_from is not None:
            ln = (x - out_from) * 0.11 + rng.uniform(-lean, lean) * 0.5
        blade(tx, x, g, h, ln, rng.uniform(-curve, curve) - ln * 0.02, tx.pal["blade"], rng, tip_len=rng.choice(tip_len),
              tip_chance=tip_chance, wide=rng.choice(wide), droop=rng.choice(droop), back=back)


def draw_herbe_courte(tx, rng, n):
    if n == 0:
        grass_field(tx, rng, [2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 14], (4, 9), 0.3)
    elif n == 1:
        grass_field(tx, rng, [3, 4, 5, 5, 6, 7], (3, 8), 0.2, out_from=5)
        grass_field(tx, rng, [10, 11, 11, 12, 13], (4, 9), 0.2, out_from=11.5)
    else:
        grass_field(tx, rng, [3, 5, 7, 8, 10, 12, 13], (5, 9), 0.35, curve=0.05, droop=(0.0, 0.15, 0.2))
        grass_field(tx, rng, [4, 6, 9, 11], (2, 4), 0.5, tip_chance=0.3)


def draw_herbe_moyenne(tx, rng, n):
    if n == 0:
        grass_field(tx, rng, [1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14], (8, 13), 0.3, tip_len=(1, 2))
    elif n == 1:
        grass_field(tx, rng, [2, 3, 5, 6, 8, 9, 11, 12, 13], (9, 14), 0.25, droop=(0.08, 0.12, 0.0), tip_len=(1, 2))
    else:
        grass_field(tx, rng, [3, 4, 6, 7, 8, 9, 10, 12], (7, 12), 0.15, out_from=7.5, wide=(0, 2, 3), tip_len=(1, 2))
        grass_field(tx, rng, [2, 13], (5, 8), 0.4)


def draw_herbe_haute(tx, rng, n):
    """Dessin 16x32 (les deux moities)."""
    g = tx.h - 1
    cfg = [([2, 4, 5, 7, 8, 10, 11, 13], (21, 30)), ([3, 4, 6, 8, 9, 11, 12], (23, 31)), ([1, 3, 5, 7, 8, 10, 12, 14], (17, 28))][n]
    order = sorted(cfg[0], key=lambda x: rng.random())
    for i, x in enumerate(order):
        h = rng.randint(*cfg[1])
        lean = rng.uniform(-0.16, 0.16)
        blade(tx, x, g, h, lean, rng.uniform(-0.005, 0.005), tx.pal["blade"], rng, tip_len=2, tip_chance=0.85,
              wide=rng.choice([0, 4, 6]), droop=rng.choice([0.0, 0.04, 0.07]), back=i < 3)
    grass_field(tx, rng, rng.sample(range(1, 15), 6), (5, 12), 0.4, tip_chance=0.0)


def draw_touffe(tx, rng, n):
    g = tx.h - 1
    cx = [8, 7, 8][n]
    count = [18, 20, 16][n]
    spread = [3, 2, 4][n]
    roots = [cx + rng.randint(-spread, spread) for _ in range(count)]
    order = sorted(range(count), key=lambda i: rng.random())
    for k, i in enumerate(order):
        x = roots[i]
        h = rng.randint(6, [11, 10, 12][n])
        lean = (x - cx) * 0.09 + rng.uniform(-0.25, 0.25)
        blade(tx, x, g, h, lean, lean * 0.03, tx.pal["blade"], rng, tip_chance=0.75, droop=rng.choice([0, 0, 0.12]),
              back=k < count // 3)
    # le pied dense
    for x in range(cx - spread - 1, cx + spread + 2):
        for y in range(g - 2, g + 1):
            if rng.random() < (0.9 if y == g else 0.55):
                tx.px(x, y, tx.pal["blade"][rng.randrange(2)], over=False)


def draw_fougere(tx, rng, n):
    """Des frondes en eventail depuis le pied : un rachis un peu arque, une foliole a chaque pas (alternees), plus courtes
    vers la pointe ; quelques folioles rongees, des spores lumineuses dessous."""
    g = tx.h - 1
    fronds = [[(2.45, 9), (1.95, 12), (1.45, 13), (0.95, 11), (0.55, 7)],
              [(2.3, 11), (1.75, 14), (1.2, 12), (0.7, 9)],
              [(2.6, 7), (2.05, 11), (1.57, 12), (1.1, 11), (0.6, 8)]][n]
    leaf = tx.pal["leaf"]
    order = sorted(range(len(fronds)), key=lambda i: abs(fronds[i][0] - 1.57), reverse=True)
    for fi in order:
        ang, ln = fronds[fi]
        outward = 1 if math.cos(ang) > 0.1 else -1 if math.cos(ang) < -0.1 else 0
        x0 = 8 + (outward if abs(math.cos(ang)) > 0.6 else 0)
        pts, angs = walk(x0, g, ang, ln, -outward * 0.45, rng, 0.03)
        for k, (x, y) in enumerate(pts):
            tx.px(x, y, grad(tx.pal["blade"], 0.15 + 0.6 * k / len(pts)))
        for k in range(1, len(pts) - 1):
            x, y = pts[k]
            a = angs[k]
            t = k / len(pts)
            fl = max(1, int(round((1.0 - t) * 3.0 + 0.6)))
            s = 1 if k % 2 else -1
            if rng.random() < 0.08:
                continue  # foliole rongee
            pa = a + s * 1.0
            for j in range(1, fl + 1):
                xx = int(round(x + math.cos(pa) * j))
                yy = int(round(y - math.sin(pa) * j))
                tx.px(xx, yy, grad(leaf, 0.3 + 0.55 * t + 0.15 * j / fl), over=False)
        x, y = pts[-1]
        tx.tip(x, y, 0)
        # spores lumineuses sous les frondes
        if tx.glows:
            for k in range(3, len(pts) - 2, 4):
                x, y = pts[k]
                if tx.inside(x, y + 1) and not tx.solid(x, y + 1) and rng.random() < 0.6:
                    tx.gx(x, y + 1, tx.pal["glow"][1])


def draw_epineuse(tx, rng, n):
    g = tx.h - 1
    stem = tx.pal["blade"]
    main = blade(tx, [8, 7, 8][n], g, [10, 9, 11][n], rng.uniform(-0.1, 0.1), 0, stem, rng, tip_chance=0.0, wide=2)
    branches = [[(3, -1, 4), (5, 1, 4), (7, -1, 3)], [(2, 1, 5), (4, -1, 4), (6, 1, 3)], [(3, 1, 3), (4, -1, 5), (6, 1, 4), (8, -1, 3)]][n]
    ends = []
    for (at, side, ln) in branches:
        if at >= len(main):
            continue
        x, y = main[at]
        pts = line_points(x, y, x + side * ln, y - ln + 1)
        for i, (px_, py_) in enumerate(pts[1:]):
            tx.px(px_, py_, grad(stem, 0.4 + 0.5 * i / max(1, len(pts))))
        ends.append(pts[-1])
        # epines : un pixel clair en biais
        for (px_, py_) in pts[1:-1:2]:
            tx.px(px_, py_ - 1, stem[4], over=False)
        # une petite feuille epineuse
        mx, my = pts[len(pts) // 2]
        tx.px(mx, my + 1, tx.pal["leaf"][2], over=False)
    for (x, y) in main[1:-1:2]:
        tx.px(x - 1, y - 1, stem[4], over=False)
        tx.px(x + 1, y, stem[4], over=False)
    # pointes (lumineuses : gouttes de sang, lueurs) et bourgeon du sommet
    for (x, y) in ends:
        tx.tip(x, y - 1, 0)
    x, y = main[-1]
    tx.tip(x, y - 1, 0)
    if n != 1:
        tx.tip(x - 1, y - 1, 1)
        tx.tip(x, y - 2, 1)


def draw_buisson(tx, rng, n):
    """Un buisson mort : des brindilles qui fourchent depuis le pied, comme le buisson mort vanilla."""
    g = tx.h - 1
    wood = tx.pal["wood"]
    ends = []

    def branch(x, y, ang, ln, depth, k=2, spread=0.45):
        x1 = x + math.cos(ang) * ln
        y1 = y - math.sin(ang) * ln
        pts = line_points(x, y, x1, y1)
        for i, (px_, py_) in enumerate(pts):
            tx.px(px_, py_, grad(wood, 0.15 + 0.25 * depth + 0.1 * i / len(pts)))
        ex, ey = pts[-1]
        if depth >= 3 or ln < 1.8 or ey <= 1:
            ends.append((ex, ey))
            return
        for j in range(k):
            a = ang + (j - (k - 1) / 2) * spread * 2 / max(1, k - 1) + rng.uniform(-0.15, 0.15)
            a = max(0.45, min(math.pi - 0.45, a))
            branch(ex, ey, a, LENGTHS[depth + 1] * rng.uniform(0.85, 1.1), depth + 1)

    LENGTHS = [3.0, 3.6, 2.8, 2.1]
    if n == 0:
        branch(8, g, math.pi / 2, 3.0, 0, k=3, spread=0.8)
    elif n == 1:
        branch(7, g, math.pi / 2 + 0.35, 4.0, 1)
        branch(9, g, math.pi / 2 - 0.4, 3.6, 1)
    else:
        for a in (2.25, 1.57, 0.9):
            branch(8, g, a, 3.4, 1)
    # bourgeons lumineux ou taches aux extremites
    for (x, y) in rng.sample(ends, min(len(ends), [4, 4, 5][n])):
        if tx.glows:
            tx.gx(x, y, tx.pal["glow"][rng.randrange(2)])
        else:
            tx.px(x, y, tx.pal["accent"][0])


def draw_fleurs(tx, rng, n):
    g = tx.h - 1
    stem = tx.pal["blade"]
    petal = tx.pal["petal"]
    flowers = [[(3, 5, "plus"), (7, 9, "ring"), (12, 6, "plus"), (10, 3, "bud")],
               [(3, 5, "bell"), (6, 8, "star"), (9, 4, "plus"), (13, 8, "bell")],
               [(4, 9, "ring"), (8, 5, "star"), (12, 7, "plus"), (2, 3, "bud"), (14, 4, "bud")]][n]
    for (x0, h, kind) in flowers:
        pix = blade(tx, x0, g, h, rng.uniform(-0.12, 0.12), 0, stem, rng, tip_chance=0.0)
        if len(pix) > 3:
            x, y = pix[len(pix) // 3]
            s = rng.choice([-1, 1])
            tx.px(x + s, y, tx.pal["leaf"][2])
            tx.px(x + 2 * s, y - 1, tx.pal["leaf"][3], over=False)
        cx, cy = pix[-1]
        cy -= 1
        center = []
        if kind == "plus":
            for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                tx.px(cx + dx, cy + dy, petal[rng.randrange(2)])
            center = [(cx, cy)]
        elif kind == "ring":
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        tx.px(cx + dx, cy + dy, petal[1 if (dx + dy) % 2 else 0])
            for (dx, dy) in ((0, -2), (-2, 0), (2, 0)):
                tx.px(cx + dx, cy + dy, petal[2])
            center = [(cx, cy)]
        elif kind == "star":
            for (dx, dy) in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, -1)):
                tx.px(cx + dx, cy + dy, petal[rng.randrange(3)])
            center = [(cx, cy)]
        elif kind == "bell":
            for (dx, dy) in ((0, 0), (1, 0), (1, 1), (2, 1), (0, 1), (2, 2)):
                tx.px(cx + dx, cy + dy, petal[(dx + dy) % 2])
            center = [(cx + 1, cy + 2)]
        else:  # bouton
            tx.px(cx, cy + 1, petal[2])
            center = [(cx, cy)]
        for (x, y) in center:
            tx.tip(x, y, 0, glows=tx.glows)


def draw_racines(tx, rng, n):
    """Vue de dessus 16x16 : racines qui serpentent sur le sol."""
    stem = tx.pal["blade"]
    starts = [[(1, 4, 0.2), (14, 12, 3.4), (6, 15, -1.4)], [(0, 9, 0.05), (9, 0, 1.7), (15, 3, 2.9)], [(2, 1, 0.8), (13, 14, 3.9), (1, 13, -0.4)]][n]
    veins = []
    for (x, y, ang) in starts:
        cx, cy = float(x), float(y)
        ln = rng.randint(11, 16)
        for i in range(ln):
            ang += rng.uniform(-0.45, 0.45)
            cx += math.cos(ang)
            cy += math.sin(ang)
            if not (0.5 <= cx < 15.5 and 0.5 <= cy < 15.5):
                break
            t = i / ln
            tx.px(cx, cy, grad(stem, 0.8 - 0.6 * t))
            if i < ln * 0.55:
                tx.px(cx + math.sin(ang) * 0.9, cy - math.cos(ang) * 0.9, stem[1], over=False)
            if i % 3 == 1:
                veins.append((int(cx), int(cy)))
            if rng.random() < 0.2:
                # radicelle
                a2 = ang + rng.choice([-1, 1]) * rng.uniform(0.9, 1.4)
                bx, by = cx, cy
                for _ in range(rng.randint(2, 4)):
                    bx += math.cos(a2)
                    by += math.sin(a2)
                    a2 += rng.uniform(-0.3, 0.3)
                    if 0.5 <= bx < 15.5 and 0.5 <= by < 15.5:
                        tx.px(bx, by, stem[2], over=False)
    # veines lumineuses le long des racines (sang : veines de sang qui pulsent)
    if tx.glows:
        for (x, y) in veins:
            if tx.base[y, x, 3] > 0 and rng.random() < 0.6:
                tx.gx(x, y, tx.pal["glow"][rng.randrange(2)])
    else:
        for (x, y) in veins:
            tx.px(x, y, tx.pal["accent"][0])


def draw_ronces(tx, rng, n):
    """Des ronces : des tiges arquees (elles montent, se courbent et retombent), epines claires vers l'exterieur."""
    g = tx.h - 1
    stem = tx.pal["wood"]
    canes = [[(2, 11, 11, 0.0), (9, 7, -7, 0.2), (13, 9, 2, 0.0)],
             [(1, 9, 8, 0.1), (5, 12, 9, 0.0), (14, 8, -6, 0.0)],
             [(3, 12, 10, 0.3), (12, 10, -9, 0.0), (7, 5, 4, 0.0)]][n]
    tips = []
    for (x0, h, w, skew) in canes:
        cane = []
        steps = 40
        for i in range(steps + 1):
            t = i / steps
            x = x0 + w * t
            y = g - h * math.sin(math.pi * min(1.0, t * (1.0 + skew))) ** 0.8
            p = (int(round(x)), int(round(y)))
            if cane and max(abs(p[0] - cane[-1][0]), abs(p[1] - cane[-1][1])) > 1:
                for q in line_points(cane[-1][0], cane[-1][1], p[0], p[1])[1:-1]:
                    cane.append(q)
            if not cane or p != cane[-1]:
                cane.append(p)
        L = len(cane)
        for i, (x, y) in enumerate(cane):
            tx.px(x, y, grad(stem, 0.15 + 0.75 * math.sin(math.pi * i / max(1, L - 1))))
        # epines vers l'exterieur de l'arc (vers le haut et le cote)
        for i in range(2, L - 1, 2):
            x, y = cane[i]
            dx = 1 if cane[min(L - 1, i + 1)][0] >= x else -1
            side = -dx if i < L / 2 else dx
            tx.px(x + (side if rng.random() < 0.5 else 0), y - 1, tx.pal["blade"][4], over=False)
            if rng.random() < 0.3:
                tips.append((x + side, y - 1))
        # feuilles seches
        for _ in range(2):
            x, y = cane[rng.randrange(L)]
            tx.px(x, y + 1, tx.pal["leaf"][2], over=False)
    # baies / pointes lumineuses
    for (x, y) in tips[:6]:
        if tx.inside(x, y) and not tx.solid(x, y):
            tx.tip(x, y, rng.randrange(2))


DRAW = {
    "herbe_courte": draw_herbe_courte,
    "herbe_moyenne": draw_herbe_moyenne,
    "herbe_haute": draw_herbe_haute,
    "touffe_herbe": draw_touffe,
    "fougere_corrompue": draw_fougere,
    "plante_epineuse": draw_epineuse,
    "buisson_mort": draw_buisson,
    "fleurs_necromantiques": draw_fleurs,
    "racines_rampantes": draw_racines,
    "ronces_corrompues": draw_ronces,
}


def make_plant(model, variant, n):
    pal = PALETTES[variant]
    form = dict((m[0], m[3]) for m in MODELS)[model]
    tx = Tex(16, 32 if form == "double" else 16, pal)
    tx.glows = model in pal["glow_models"]
    # la silhouette ne depend que du modele et de la forme (les 4 variantes se ressemblent), les details de la variante
    DRAW[model](tx, random.Random(seed_of(model, n)), n)
    variant_details(tx, random.Random(seed_of(model, n, variant)), variant, "flat" if form == "flat" else "tall" if form == "double" else "plant")
    finish_alpha(tx, variant, "flat" if form == "flat" else "plant")
    # disjonction stricte base / lueur
    both = (tx.base[:, :, 3] > 0) & (tx.glow[:, :, 3] > 0)
    tx.base[both, 3] = 0
    return tx


# ---------------------------------------------------------------------------------------------------------- terres
def make_soil(variant):
    s = SOILS[variant]
    rng = random.Random(seed_of("terre", variant, s["seed"]))
    N = 16
    # bruit periodique (la texture se raccorde sur ses quatre bords)
    noise = np.zeros((N, N))
    for scale, amp in ((2, 0.55), (4, 0.3), (8, 0.15)):
        grid = np.array([[rng.random() for _ in range(scale)] for _ in range(scale)])
        for y in range(N):
            for x in range(N):
                gx, gy = x * scale / N, y * scale / N
                x0, y0 = int(gx) % scale, int(gy) % scale
                x1, y1 = (x0 + 1) % scale, (y0 + 1) % scale
                fx, fy = gx - int(gx), gy - int(gy)
                fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
                v = (grid[y0, x0] * (1 - fx) + grid[y0, x1] * fx) * (1 - fy) + (grid[y1, x0] * (1 - fx) + grid[y1, x1] * fx) * fy
                noise[y, x] += v * amp
    noise += np.array([[rng.uniform(-0.12, 0.12) for _ in range(N)] for _ in range(N)])
    base = np.zeros((N, N, 4), dtype=np.int32)
    for y in range(N):
        for x in range(N):
            base[y, x, :3] = grad(s["base"], noise[y, x])
            base[y, x, 3] = 255
    # mottes (un texel clair au-dessus d'un texel sombre, comme la terre vanilla) et taches de pourriture
    for _ in range(12):
        x, y = rng.randrange(N), rng.randrange(N)
        base[y, x, :3] = s["base"][3]
        base[(y + 1) % N, x, :3] = s["base"][0]
        if rng.random() < 0.5:
            base[y, (x + 1) % N, :3] = s["base"][2]
    for _ in range(9):
        x, y = rng.randrange(N), rng.randrange(N)
        c = s["spot"][rng.randrange(len(s["spot"]))]
        base[y, x, :3] = c
        if rng.random() < 0.4:
            base[y, (x + 1) % N, :3] = c
    glow = np.zeros((N, N, 4), dtype=np.int32)
    # fissures : traces continus qui se raccordent d'un bord a l'autre ; l'energie de la variante luit dans quelques
    # troncons (2 a 4 texels) au fond des fissures
    lit = 0
    for k in range(4):
        x, y = rng.randrange(N), rng.randrange(N)
        ang = rng.uniform(0, 2 * math.pi)
        path = [(x, y)]
        for i in range(rng.randint(6, 10)):
            ang += rng.uniform(-0.7, 0.7)
            nx_, ny_ = x + int(round(math.cos(ang) * 1.4)), y + int(round(math.sin(ang) * 1.4))
            for q in line_points(x, y, nx_, ny_)[1:]:
                path.append((q[0] % N, q[1] % N))
            x, y = nx_ % N, ny_ % N
        for (cx, cy) in path:
            base[cy, cx, :3] = s["crack"]
        i = 0
        while i < len(path):
            if rng.random() < 0.2 and lit < 16:
                for j in range(rng.randint(1, 2)):
                    if i + j < len(path):
                        cx, cy = path[i + j]
                        glow[cy, cx, :3] = s["glow"][rng.randrange(2)]
                        glow[cy, cx, 3] = 255
                        lit += 1
                i += 3
            i += 1
    return base, glow


# ---------------------------------------------------------------------------------------------------------- sorties
def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def save_png(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    to_img(arr).save(path, optimize=True)


def animate(glow, frames=4, seed=0):
    """Lueur animee : 4 images empilees, chaque texel pulse doucement avec sa propre phase (interpolation du jeu)."""
    rng = random.Random(seed)
    levels = [1.0, 0.86, 0.72, 0.86]
    h, w = glow.shape[:2]
    out = np.zeros((h * frames, w, 4), dtype=np.int32)
    phase = np.array([[rng.randrange(frames) for _ in range(w)] for _ in range(h)])
    for f in range(frames):
        for y in range(h):
            for x in range(w):
                if glow[y, x, 3] > 0:
                    k = levels[(f + phase[y, x]) % frames]
                    out[f * h + y, x, :3] = (glow[y, x, :3] * k).astype(np.int32)
                    out[f * h + y, x, 3] = 255
    return out


NUM_LIST = re.compile(r"\[\s*(-?[0-9.]+(?:\s*,\s*-?[0-9.]+)*)\s*\]")


def write_json(path, obj):
    """JSON indente, les listes de nombres (coordonnees, uv) sur une ligne."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    text = NUM_LIST.sub(lambda m: "[" + ", ".join(v.strip() for v in m.group(1).split(",")) + "]", text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")


def tex_id(name):
    return f"{NS}:block/vegetation/{name}"


def cross_elements(texture, emissive=None, level=0):
    def plane(axis_x, tex, light):
        e = {"from": [0.8, 0, 8], "to": [15.2, 16, 8]} if axis_x else {"from": [8, 0, 0.8], "to": [8, 16, 15.2]}
        e["rotation"] = {"origin": [8, 8, 8], "axis": "y", "angle": 45, "rescale": True}
        e["shade"] = False
        if light:
            e["light_emission"] = light
        faces = ("north", "south") if axis_x else ("west", "east")
        e["faces"] = {f: {"uv": [0, 0, 16, 16], "texture": tex} for f in faces}
        return e

    els = [plane(True, texture, 0), plane(False, texture, 0)]
    if emissive:
        els += [plane(True, emissive, level), plane(False, emissive, level)]
    return els


def plate_elements(texture, emissive=None, level=0):
    def plate(tex, light):
        e = {"from": [0, 0.25, 0], "to": [16, 0.25, 16]}
        if light:
            e["light_emission"] = light
            e["shade"] = False
        e["faces"] = {"up": {"uv": [0, 0, 16, 16], "texture": tex}, "down": {"uv": [0, 16, 16, 0], "texture": tex}}
        return e

    els = [plate(texture, 0)]
    if emissive:
        els.append(plate(emissive, level))
    return els


def cube_elements(mirrored, level):
    uv = [16, 0, 0, 16] if mirrored else [0, 0, 16, 16]

    def cube(tex, light, cull=True):
        e = {"from": [0, 0, 0], "to": [16, 16, 16]}
        if light:
            e["light_emission"] = light
            e["shade"] = False
        e["faces"] = {f: {"uv": uv, "texture": tex, "cullface": f} for f in ("down", "up", "north", "south", "west", "east")}
        return e

    return [cube("#all", 0), cube("#lueur", level)]


def lang_entries():
    fr, en = {}, {}
    for (suffix, vfr, ven, soil, sfr, sen) in VARIANTS:
        for (key, mfr, men, form) in MODELS:
            fr[f"block.{NS}.{key}_{suffix}"] = f"{mfr} ({vfr})"
            en[f"block.{NS}.{key}_{suffix}"] = f"{men} ({ven})"
    for (suffix, vfr, ven, soil, sfr, sen) in VARIANTS:
        fr[f"block.{NS}.{soil}"] = sfr
        en[f"block.{NS}.{soil}"] = sen
    return fr, en


def update_lang(path, entries):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for k, v in entries.items():
        data[k] = v  # nouvelle cle : ajoutee a la fin ; cle existante : remplacee a sa place
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def tag(path, values):
    write_json(path, {"replace": False, "values": values})


def merge_tag(path, values):
    """Ajoute des valeurs a un tag existant du mod (sans retirer les autres)."""
    old = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f).get("values", [])
    out = list(old)
    for v in values:
        if v not in out:
            out.append(v)
    tag(path, out)


def loot_self(block_id, conditions=None):
    pool = {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": f"{NS}:{block_id}"}],
            "conditions": conditions or [{"condition": "minecraft:survives_explosion"}]}
    return {"type": "minecraft:block", "pools": [pool], "random_sequence": f"{NS}:blocks/{block_id}"}


SHEARS_OR_SILK = {"condition": "minecraft:any_of", "terms": [
    {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:shears"}},
    {"condition": "minecraft:match_tool", "predicate": {"predicates": {"minecraft:enchantments": [
        {"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}]}}},
]}


def loot_tall_grass(block_id):
    full = f"{NS}:{block_id}"
    pools = []
    for half, other, dy in (("lower", "upper", 1), ("upper", "lower", -1)):
        pools.append({"rolls": 1.0, "bonus_rolls": 0.0,
                      "entries": [{"type": "minecraft:item", "name": full}],
                      "conditions": [
                          {"condition": "minecraft:block_state_property", "block": full, "properties": {"half": half}},
                          {"condition": "minecraft:location_check", "offsetY": dy,
                           "predicate": {"block": {"blocks": full, "state": {"half": other}}}},
                          SHEARS_OR_SILK,
                      ]})
    return {"type": "minecraft:block", "pools": pools, "random_sequence": f"{NS}:blocks/{block_id}"}


def generate(preview_dir=None):
    vdir = os.path.join(ASSETS, "textures", "block", "vegetation")
    idir = os.path.join(ASSETS, "textures", "item", "vegetation")
    mdir = os.path.join(ASSETS, "models", "block", "vegetation")
    written = 0
    previews = {}
    for (suffix, vfr, ven, soil, sfr, sen) in VARIANTS:
        pal = PALETTES[suffix]
        level = pal["emission"]
        for (key, mfr, men, form) in MODELS:
            pid = f"{key}_{suffix}"
            glows = key in pal["glow_models"]
            states = []
            item_img = None
            for n in range(SHAPES):
                tx = make_plant(key, suffix, n)
                name = f"{pid}_{n + 1}"
                has_glow = glows and (tx.glow[:, :, 3] > 0).any()
                previews.setdefault(suffix, []).append((pid, n, tx))
                if form == "double":
                    halves = {"haut": (tx.base[:16], tx.glow[:16]), "bas": (tx.base[16:], tx.glow[16:])}
                    for hn, (b, g) in halves.items():
                        save_png(b, os.path.join(vdir, f"{name}_{hn}.png"))
                        hg = has_glow and (g[:, :, 3] > 0).any()
                        if hg:
                            save_png(animate(g, seed=seed_of(name, hn)), os.path.join(vdir, f"{name}_{hn}_lueur.png"))
                            write_json(os.path.join(vdir, f"{name}_{hn}_lueur.png.mcmeta"),
                                       {"animation": {"frametime": pal["frametime"], "interpolate": True}})
                        model = {"ambientocclusion": False, "textures": {"particle": tex_id(f"{name}_{hn}"), "cross": tex_id(f"{name}_{hn}")}}
                        if hg:
                            model["textures"]["lueur"] = tex_id(f"{name}_{hn}_lueur")
                        model["elements"] = cross_elements("#cross", "#lueur" if hg else None, level)
                        write_json(os.path.join(mdir, f"{name}_{hn}.json"), model)
                        written += 1
                else:
                    save_png(tx.base, os.path.join(vdir, f"{name}.png"))
                    if has_glow:
                        save_png(animate(tx.glow, seed=seed_of(name)), os.path.join(vdir, f"{name}_lueur.png"))
                        write_json(os.path.join(vdir, f"{name}_lueur.png.mcmeta"), {"animation": {"frametime": pal["frametime"], "interpolate": True}})
                    model = {"ambientocclusion": False, "textures": {"particle": tex_id(name), "cross": tex_id(name)}}
                    if has_glow:
                        model["textures"]["lueur"] = tex_id(f"{name}_lueur")
                    els = plate_elements if form == "flat" else cross_elements
                    model["elements"] = els("#cross", "#lueur" if has_glow else None, level)
                    write_json(os.path.join(mdir, f"{name}.json"), model)
                    written += 1
                if n == 0:
                    comp = tx.base.copy()
                    m = tx.glow[:, :, 3] > 0
                    comp[m] = tx.glow[m]
                    if form == "double":
                        comp = comp[1::2]  # l'icone : le dessin entier tasse sur 16 pixels de haut
                    item_img = comp
            # blockstate : 3 formes x 4 rotations, tirees au hasard de la position (les deux moities de l'herbe haute
            # tirent la meme entree : meme graine, listes de meme structure)
            if form == "double":
                variants = {f"half={hn}": [{"model": f"{NS}:block/vegetation/{pid}_{n + 1}_{'haut' if hn == 'upper' else 'bas'}", **({"y": r} if r else {})}
                                            for n in range(SHAPES) for r in ROTATIONS] for hn in ("lower", "upper")}
            else:
                variants = {"": [{"model": f"{NS}:block/vegetation/{pid}_{n + 1}", **({"y": r} if r else {})} for n in range(SHAPES) for r in ROTATIONS]}
            write_json(os.path.join(ASSETS, "blockstates", f"{pid}.json"), {"variants": variants})
            save_png(item_img, os.path.join(idir, f"{pid}.png"))
            write_json(os.path.join(ASSETS, "models", "item", f"{pid}.json"),
                       {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/vegetation/{pid}"}})
            write_json(os.path.join(ASSETS, "items", f"{pid}.json"), {"model": {"type": "minecraft:model", "model": f"{NS}:item/{pid}"}})
            if form == "double":
                write_json(os.path.join(DATA, "loot_table", "blocks", f"{pid}.json"), loot_tall_grass(pid))
            elif key in GRASSES:
                write_json(os.path.join(DATA, "loot_table", "blocks", f"{pid}.json"), loot_self(pid, [SHEARS_OR_SILK]))
            else:
                write_json(os.path.join(DATA, "loot_table", "blocks", f"{pid}.json"), loot_self(pid))
        # la terre de la variante
        s = SOILS[suffix]
        base, glow = make_soil(suffix)
        save_png(base, os.path.join(vdir, f"{soil}.png"))
        save_png(glow, os.path.join(vdir, f"{soil}_fissures.png"))
        for mirrored in (False, True):
            nm = soil + ("_miroir" if mirrored else "")
            write_json(os.path.join(mdir, f"{nm}.json"), {
                "parent": "minecraft:block/block",
                "textures": {"particle": tex_id(soil), "all": tex_id(soil), "lueur": tex_id(f"{soil}_fissures")},
                "elements": cube_elements(mirrored, s["emission"])})
        write_json(os.path.join(ASSETS, "blockstates", f"{soil}.json"), {"variants": {"": [
            {"model": f"{NS}:block/vegetation/{soil}{m}", **({"y": r} if r else {})} for r in ROTATIONS for m in ("", "_miroir")]}})
        write_json(os.path.join(ASSETS, "items", f"{soil}.json"), {"model": {"type": "minecraft:model", "model": f"{NS}:block/vegetation/{soil}"}})
        write_json(os.path.join(DATA, "loot_table", "blocks", f"{soil}.json"), loot_self(soil))
        previews.setdefault("terres", []).append((soil, base, glow))

    # ---- tags
    plants = [f"{NS}:{m[0]}_{v[0]}" for v in VARIANTS for m in MODELS]
    grasses = [f"{NS}:{m[0]}_{v[0]}" for v in VARIANTS for m in MODELS if m[0] in GRASSES]
    soils = [f"{NS}:{v[3]}" for v in VARIANTS]
    tag(os.path.join(DATA, "tags", "block", "sol_vegetation_necromantique.json"), [
        "#minecraft:dirt", "#minecraft:base_stone_overworld", "#minecraft:base_stone_nether", "#minecraft:sand", "#minecraft:nylium",
        "minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:stone_bricks", "minecraft:mossy_stone_bricks",
        "minecraft:cracked_stone_bricks", "minecraft:cobbled_deepslate", "minecraft:gravel", "minecraft:soul_sand",
        "minecraft:soul_soil", "minecraft:mud", "minecraft:packed_mud", "minecraft:clay", "minecraft:farmland", "minecraft:dirt_path",
        "minecraft:calcite", "minecraft:smooth_basalt", "minecraft:end_stone", *soils])
    merge_tag(os.path.join(MC_DATA, "tags", "block", "mineable", "shovel.json"), soils)
    merge_tag(os.path.join(MC_DATA, "tags", "block", "sword_efficient.json"), plants)
    merge_tag(os.path.join(MC_DATA, "tags", "block", "replaceable.json"), grasses)
    merge_tag(os.path.join(MC_DATA, "tags", "block", "replaceable_by_trees.json"), grasses)

    # ---- traductions (a la fin des fichiers, les autres entrees intactes)
    fr, en = lang_entries()
    update_lang(os.path.join(ASSETS, "lang", "fr_fr.json"), fr)
    update_lang(os.path.join(ASSETS, "lang", "en_us.json"), en)
    print(f"vegetation : {len(plants)} plantes, {len(soils)} terres, {written} modeles de plante")
    if preview_dir:
        write_previews(previews, preview_dir)


# ---------------------------------------------------------------------------------------------------------- apercus
def write_previews(previews, out):
    os.makedirs(out, exist_ok=True)
    Z = 8
    for suffix, items in previews.items():
        if suffix == "terres":
            T = 16 * 3 * Z // 2
            sheet = Image.new("RGBA", (len(items) * (T + 12), 2 * (T + 12)), (40, 40, 40, 255))
            for i, (soil, base, glow) in enumerate(items):
                for night in (0, 1):
                    b = base.copy()
                    if night:
                        b[:, :, :3] = (b[:, :, :3] * 0.3).astype(np.int32)
                    m = glow[:, :, 3] > 0
                    b[m] = glow[m]
                    tile = to_img(b)
                    big = Image.new("RGBA", (48, 48))
                    for a in range(3):
                        for c in range(3):
                            big.paste(tile, (a * 16, c * 16))
                    sheet.paste(big.resize((T, T), Image.NEAREST), (i * (T + 12), night * (T + 12)))
            sheet.save(os.path.join(out, "terres.png"))
            continue
        cols = SHAPES * 2
        rows = len(MODELS)
        cw, ch = 16 * Z, 32 * Z
        sheet = Image.new("RGBA", (cols * (cw + 8), rows * (ch + 8)), (70, 74, 70, 255))
        for idx, (pid, n, tx) in enumerate(items):
            r = idx // SHAPES
            for night in (0, 1):
                b = tx.base.copy()
                if night:
                    b[:, :, :3] = (b[:, :, :3] * 0.28).astype(np.int32)
                comp = b
                m = tx.glow[:, :, 3] > 0
                comp[m] = tx.glow[m]
                im = to_img(comp).resize((16 * Z, tx.h * Z), Image.NEAREST)
                bg = Image.new("RGBA", (cw, ch), (24, 22, 30, 255) if night else (120, 150, 190, 255))
                bg.alpha_composite(im, (0, ch - tx.h * Z))
                sheet.paste(bg, ((n * 2 + night) * (cw + 8), r * (ch + 8)))
        sheet.save(os.path.join(out, f"planche_{suffix}.png"))
        # un champ vu de face : 120 plantes au hasard en rangees qui se recouvrent
        field_preview(items, os.path.join(out, f"champ_{suffix}.png"), night=False)
        field_preview(items, os.path.join(out, f"champ_{suffix}_nuit.png"), night=True)


def field_preview(items, path, night):
    rng = random.Random(5)
    W, H, Z = 96, 40, 6
    canvas = Image.new("RGBA", (W * Z, H * Z), (16, 14, 22, 255) if night else (128, 160, 200, 255))
    ground = Image.new("RGBA", (W * Z, 12 * Z), (20, 16, 16, 255) if night else (70, 52, 40, 255))
    canvas.paste(ground, (0, (H - 12) * Z))
    weights = {"herbe_courte": 30, "herbe_moyenne": 20, "herbe_haute": 8, "touffe_herbe": 10, "fougere_corrompue": 6, "plante_epineuse": 5,
               "buisson_mort": 3, "fleurs_necromantiques": 8, "racines_rampantes": 0, "ronces_corrompues": 4}
    pool = [it for it in items if weights.get(it[0].rsplit("_", 1)[0], 0) > 0]
    wts = [weights[it[0].rsplit("_", 1)[0]] for it in pool]
    for row in range(10):
        y = H - 12 + row
        for _ in range(16):
            pid, n, tx = rng.choices(pool, wts)[0]
            b = tx.base.copy()
            if night:
                b[:, :, :3] = (b[:, :, :3] * 0.28).astype(np.int32)
            m = tx.glow[:, :, 3] > 0
            b[m] = tx.glow[m]
            im = to_img(b)
            if rng.random() < 0.5:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            x = rng.randrange(-8, W - 8)
            canvas.alpha_composite(im.resize((16 * Z, tx.h * Z), Image.NEAREST), (x * Z, (y - tx.h + 1) * Z))
    canvas.save(path)


if __name__ == "__main__":
    prev = None
    if "--preview" in sys.argv:
        prev = sys.argv[sys.argv.index("--preview") + 1]
    generate(prev)
