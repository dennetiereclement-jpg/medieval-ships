"""Bibliotheque du GROUPE K des decorations « Champ de bataille & siege » (1.40.0, serie 2) : stock de projectiles,
obstacles de siege, palissade de camp, drapeau de victoire et leurs pieces.

    bataille_stock_projectiles (V), bataille_obstacles_siege, bataille_palissade_camp (V), bataille_drapeau_victoire (V),
    bataille_tas_boulets, bataille_panneau_palissade, bataille_pieu_defense
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_k.py all)

Copie adaptee de tools/bataille/batlib_e.py (1.39 : Painter a alpha 0/255, boites tournees, PLANS a une face,
resolveur, fix_rot, fix_holes, search, rendu, icone, audit par atlas, pieux tailles, pointes (1.40.1 : a facettes), ligatures,
croix de poutres, bannieres a embleme), avec les tonneaux / caisses de batlib_c.py et l'epee plantee de batlib_d.py
recrits sur ce socle. Palette relevee sur scratchpad/ref140/siege.png (cases 13, 14, 15, 19) : bois plus chaud et plus
clair que la serie 1, pointes creme, ferrures grises, pierres claires.

ATLAS DU GROUPE : textures/entity/bataille_k_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seuls les materiaux de TISSU (CLOTH : drapeau, bannieres, nappe du stock) changent d'une couleur a l'autre (meme
graine, meme decoupe ; teinte de la couleur, embleme d'epees croisees or, or fonce sur beige et blanc). Les objets
sans variante utilisent bataille_k_rouge.png.

    import batlib_k as bk
    m = bk.Model("bataille_tas_boulets")              # os racine, os "detail" (masque au loin)
    bk.ball(m, bone, "boulet", (x, y, z), r)          # boulet de pierre arrondi : 3 gradins en croix, ombres
    bk.barrel(m, bone, "tonneau", (x, y, z), h, R)    # tonneau octogonal cercle de fer (batlib_c)
    bk.crate(m, bone, "caisse", lo, hi)               # caisse de planches a coins de fer
    bk.bolt(m, bone, "fleche", a, b)                  # grande fleche : hampe, fer en losange, empennage
    bk.stake(...) / bk.tip(...) / bk.band(...)        # pieux tailles, pointes claires, frettes de fer rivetees
    bk.sword(m, bone, "epee", base, R)                # epee plantee (batlib_d)
    bk.flag(m, parent, "drapeau", ...)                # grand drapeau en lanes, chaine d'os wave_ (bat au vent)
    bk.finish(m, light=0, variant=True)               # polish + export + descripteur(s) + icone(s) + audit des 6
                                                      # atlas + planche out140/<nom>_cmp.png

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Materiaux "tuile" (64 px) plaques a 16 px par bloc ; materiaux "image" (< 64 px)
etires sur chaque face ; SPRITES DECOUPES (nom cut_*) a texels alpha 0 / 255 etires sur un PLAN.

QUALITE (audit() ci-dessous, ZERO defaut exige, sur les 6 atlas pour un objet a variantes) : paires de faces
paralleles qui se recouvrent a moins de 1/64, cubes < 1/64 (sauf plans a une face), texels alpha hors {0, 255}, faces
pleines (nom non cut_) sur texels non opaques, trous parasites (methode tools/forge/forge_audit.py), contrat (os fx_*
vides et de type connu, os animes non vides, <= 400 cubes par decoration / 120 par element modulaire, bornes, plans).
"""
import base64
import json
import math
import os
import random
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(TOOLS, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "forge"))
sys.path.insert(0, os.path.join(TOOLS, "doors"))
import forgelib_deco as fd  # noqa: E402  (Painter, Box, conflits du resolveur)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out140")
REFDIR = os.path.join(SCRATCH, "ref140")
GROUP = "k"
COLORS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
ATLAS_NAME = "bataille_k_rouge.png"          # texture embarquee dans le .bbmodel (et des objets sans variante)
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
BB_FACE = {v: k for k, v in FACE_BB.items()}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# case de la planche de reference (ref140/siege_<nn>.png) de chaque objet (elements modulaires : la case ou on les a
# tailles)
REF_CELL = {"bataille_stock_projectiles": 13, "bataille_obstacles_siege": 14, "bataille_palissade_camp": 15,
            "bataille_drapeau_victoire": 19, "bataille_tas_boulets": 13, "bataille_panneau_palissade": 15,
            "bataille_pieu_defense": 14}

# types de points de particules du contrat (1.36 + 1.37 + 1.39 + 1.40)
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint", "ember",
            "blacksmoke", "steam", "cartsmoke", "spark", "impact", "dust")
# os animes du contrat : (prefixe, exige des cubes glow*)
ANIM = {"float_": False, "spin_": False, "pulse_": True, "sway_": False, "wave_": False, "wavez_": False,
        "flicker_": True, "bob_": False}

# ---------------------------------------------------------------- palette (relevee sur siege.png, cases 13 14 15 19)
_B = dict(
    wood="b8722e", wood_l="e29c50", wood_d="663a16",           # pieux, poutres (bois chaud orange)
    rwood="8a4e22", rwood_l="b26c34", rwood_d="4a2810",        # pieux plus sombres (palissade)
    plank="bc7630", plank_l="e49c4c", plank_d="66381a",        # tonneaux, caisses, rateliers
    tip="e6b67e", tip_l="fadcac", tip_d="b07e4c",               # bois taille a vif (pointes creme)
    tipg="e6d6c2", tipg_l="fbf3e6", tipg_d="ab9b86",           # pointes blanchies (obstacles)
    split="e8c48c", split_l="f8e4b8", split_d="9e7444",        # bois eclate / scie clair
    rope="8e6a3a", rope_l="b48e54", rope_d="4e3618",           # ligatures (corde sombre de la case 14)
    iron="6e6862", iron_l="a29c94", iron_d="3a3632",           # frettes, cercles, ferrures
    steel="bcb8b2", steel_l="eceae4", steel_d="76726c",        # fers de fleche (presque blancs)
    stone="aca69e", stone_l="d8d2ca", stone_d="6e6862", mortar="46423e",
    ball="9c9896", ball_l="d2cecb", ball_d="625e5c",           # boulets de pierre (gris plus froid)
    moss="5e7a26", moss_l="86a034", moss_d="34481a",
    dwood="4e3420", dwood_l="664630", dwood_d="2a1c12",        # planches de fond (jours dans l'ombre)
    grass="a4ae2e", grass_l="d4da56", grass_d="56661a",
    soil="5c4026", soil_l="7c5836", soil_d="342214",
    gold="d8a43c", gold_l="f6d478", gold_d="8e6420",
    bone="ece6da", bone_l="fffaf0", bone_d="aca292",           # plumes d'empennage
    blade="b0b4ba", blade_l="dfe2e6", blade_d="72767c", blade_e="f2f4f6",
    leather="6a3a22", leather_l="925434", leather_d="3c1e10",
)
BASE = {k: rgb(c) for k, c in _B.items()}

# tissus : (teinte de base, lame de l'embleme, garde / poignee de l'embleme) ; embleme or, or fonce sur beige et blanc
_CLOTH = {"rouge": ("7a1c1c", "f0d08a", "d8a43c"), "bleu": ("22345e", "f0d08a", "d8a43c"),
          "vert": ("4b5a2c", "f0d08a", "d8a43c"), "beige": ("b9a37b", "7c5a1a", "5a3e10"),
          "noir": ("232020", "f0d08a", "d8a43c"), "blanc": ("d2c9b2", "7c5a1a", "5a3e10")}


def palette(color):
    V = dict(BASE)
    c, e, g = (rgb(x) for x in _CLOTH[color])
    if color == "noir":
        V.update(cloth=c, cloth_l=mix(c, (120, 112, 104), 0.35), cloth_d=shade(c, 0.55))
    elif color in ("beige", "blanc"):
        V.update(cloth=c, cloth_l=mix(c, (255, 250, 236), 0.4), cloth_d=shade(c, 0.66))
    else:
        V.update(cloth=c, cloth_l=mix(c, (255, 236, 210), 0.22), cloth_d=shade(c, 0.58))
    light = color not in ("beige", "blanc")
    V.update(emb=e, emb_l=mix(e, (255, 255, 240), 0.45) if light else mix(e, (200, 150, 50), 0.3),
             emb_d=shade(e, 0.7), hilt=g, hilt_l=mix(g, (255, 240, 180), 0.4), hilt_d=shade(g, 0.62))
    # galon (bordure doree des tissus) : or ; or fonce sur beige et blanc
    V.update(trim=V["gold"] if light else rgb("8a6418"), trim_l=V["gold_l"] if light else rgb("b08a2c"),
             trim_d=V["gold_d"] if light else rgb("5a3e10"))
    return V


PAL = {c: palette(c) for c in COLORS}


# ---------------------------------------------------------------- peintre a alpha (0 / 255 seulement)
class Painter(fd.Painter):
    def put(self, i, j, c, a=255):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            self.a[self.v0 + j, self.u0 + i] = (c[0], c[1], c[2], 255 if a >= 128 else 0)

    def clear(self, i, j):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            self.a[self.v0 + j, self.u0 + i] = (0, 0, 0, 0)

    def alpha(self, i, j):
        if not (0 <= i < self.w and 0 <= j < self.h):
            return 0
        return int(self.a[self.v0 + j, self.u0 + i, 3])

    def clear_all(self):
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w] = 0


# ---------------------------------------------------------------- peintres (p = Painter, V = palette de la couleur)
def _spots(p, cols, n, r=(1, 2), bottom=False):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if bottom and rng.random() < 0.7:
            j = p.h - 1 - rng.randrange(max(1, p.h // 4))
        rr = rng.randint(*r)
        c = rng.choice(cols)
        for di in range(-rr, rr + 1):
            for dj in range(-rr, rr + 1):
                if di * di + dj * dj <= rr * rr and rng.random() < 0.75:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 6))


def _grain(p, V, key, vertical, knots=3, mud=0.0, moss=0.0):
    """Bois de pieu / poutre : fibres le long de la piece, veines sombres, noeuds, eraflures claires, boue en bas."""
    rng = p.rng
    b, l, d = V[key], V[key + "_l"], V[key + "_d"]
    n_lines = p.w if vertical else p.h
    L = p.h if vertical else p.w
    for a in range(n_lines):
        ph = rng.uniform(0, 6.28)
        base = b if (a // 3) % 2 else mix(b, l, 0.25)
        if rng.random() < 0.15:
            base = mix(b, d, 0.22)
        for t in range(L):
            k = 1.0 + 0.08 * math.sin(t * 0.27 + ph)
            c = shade(base, k)
            if a % 5 == 4 and (t + int(ph * 3)) % 13 < 9:
                c = mix(c, d, 0.6)
            i, j = (a, t) if vertical else (t, a)
            p.put(i, j, p.jit(c, 5))
    for _ in range(knots):
        i, j = rng.randrange(2, p.w - 3), rng.randrange(2, p.h - 3)
        for di in range(-1, 2):
            for dj in range(-1, 2):
                if abs(di) + abs(dj) < 2:
                    p.put(i + di, j + dj, d)
        p.put(i, j, mix(d, l, 0.3))
    for _ in range(p.w // 3):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for s in range(rng.randint(2, 6)):
            ii, jj = (i, (j + s) % p.h) if vertical else ((i + s) % p.w, j)
            p.put(ii, jj, mix(l, b, 0.2))
    if mud:
        _spots(p, (V["soil"], V["soil_d"]), int(p.w * p.h / 300 * mud), (1, 2), bottom=True)
    if moss:
        _spots(p, (V["moss"], V["moss_l"], V["moss_d"]), int(p.w * p.h / 400 * moss), (1, 2))


def p_wood(key, vertical, mud=0.5, moss=0.15):
    def paint(p, V):
        _grain(p, V, key, vertical, mud=mud, moss=moss)
    return paint


def p_log(key):
    """Fut de pieu rond (image etiree sur chaque face, fil vertical) : ombre de cylindre (bords sombres, reflet clair
    au milieu-gauche), fibres et veines verticales, noeuds, ecorce arrachee par endroits, boue en bas."""
    def paint(p, V):
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        w, h = p.w, p.h
        rng = p.rng
        for i in range(w):
            u = (i + 0.5) / w
            k = math.sin(math.pi * u) ** 0.8
            base = mix(d, l, 0.12 + 0.78 * k)
            if abs(u - 0.38) < 0.09:
                base = mix(base, l, 0.35)
            ph = rng.uniform(0, 6.28)
            for j in range(h):
                c = shade(base, 1.0 + 0.06 * math.sin(j * 0.31 + ph))
                if i % 4 == 3 and (j + int(ph * 5)) % 11 < 7:
                    c = mix(c, d, 0.35)
                p.put(i, j, p.jit(c, 4))
        i, j = rng.randrange(3, w - 4), rng.randrange(h // 3, h - 6)
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)):
            p.put(i + di, j + dj, mix(d, b, 0.3 if dj != 1 else 0.05))
        _spots(p, (V["soil"], V["soil_d"]), 3, (1, 1), bottom=True)
    return paint


def p_tip(key, dark=0.0):
    """Bois taille a vif (bout du fut sous la pointe, image etiree) : clair, fibres en long, arete claire en haut, coups de
    lame plus sombres."""
    def paint(p, V):
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = mix(l, b, 0.3 + 0.5 * j / max(1, h - 1))
                if dark:
                    c = mix(b, d, dark)
                if i % 3 == 2:
                    c = mix(c, d, 0.2)
                if j == 0:
                    c = mix(l, (255, 255, 255), 0.15)
                if i == w - 1:
                    c = mix(c, d, 0.3)
                p.put(i, j, p.jit(c, 5))
        rng = p.rng
        for _ in range(2):
            i, j = rng.randrange(w), rng.randrange(1, h)
            p.put(i, j, mix(d, b, 0.3))
    return paint


def p_split(p, V):
    """Bois eclate (echardes, cassure) : fibres claires en long, fentes sombres."""
    w, h = p.w, p.h
    rng = p.rng
    for i in range(w):
        base = V["split"] if i % 2 else mix(V["split"], V["split_l"], 0.4)
        for j in range(h):
            c = mix(base, V["split_d"], 0.35 * j / max(1, h - 1))
            p.put(i, j, p.jit(c, 6))
    for _ in range(max(2, w // 3)):
        i, j = rng.randrange(w), rng.randrange(h // 2)
        for d in range(rng.randint(2, h)):
            p.put(i, j + d, V["split_d"])


def p_split_top(p, V):
    """Bout casse vu de dessus : coeur clair, cernes, fissures sombres en etoile, bord d'ecorce."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            c = V["split_l"] if int(r * 1.4) % 2 else V["split"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(3):
        a = rng.uniform(0, 6.28)
        for s in range(w // 2):
            p.put(int(w / 2 + s * math.cos(a)), int(h / 2 + s * math.sin(a)), V["split_d"])


def p_wood_end(p, V):
    """Bout scie (poutre, pied de pieu) : cernes clairs, bord sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            c = V["split_l"] if int(r * 1.3) % 2 else mix(V["split"], V["wood_l"], 0.5)
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 4))


def p_rope(p, V):
    """Corde a gros brins : grains de 2 x 2 px clairs bordes d'un joint sombre, decales d'une rangee a l'autre."""
    for j in range(p.h):
        for i in range(p.w):
            ii = i + (1 if (j // 2) % 2 else 0)
            a, b = ii % 3, j % 2
            if a == 2:
                c = V["rope_d"]
            elif b == 0 and a == 0:
                c = V["rope_l"]
            else:
                c = V["rope"]
            p.put(i, j, p.jit(c, 6))


def p_iron(p, V):
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w * p.h // 60):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["iron_l"])
        p.put(i + 1, j + 1, V["iron_d"])
    _spots(p, (mix(V["iron"], V["soil"], 0.6),), p.w * p.h // 300, (1, 2))


def p_band(p, V):
    """Frette de fer rivetee (image etiree, en long) : arete claire en haut, ombre en bas, rivets clairs ombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["iron"]
            if j == 0:
                c = V["iron_l"]
            elif j == h - 1:
                c = V["iron_d"]
            p.put(i, j, p.jit(c, 5))
    for i in range(2, w - 1, 6):
        p.put(i, h // 2 - 1 if h > 3 else 1, mix(V["iron_l"], (255, 255, 255), 0.25))
        p.put(i + 1, h // 2 if h > 3 else 2, V["iron_d"])
    _spots(p, (mix(V["iron"], V["soil"], 0.6),), 2, (0, 1))


def p_steel(p, V):
    """Fer de fleche (image etiree) : pans clairs, arete vive en haut, fil sombre a droite."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["steel_l"], V["steel"], 0.2 + 0.6 * j / max(1, h - 1))
            if i == w - 1 or i == 0:
                c = mix(c, V["steel_d"], 0.45)
            if j == 0:
                c = V["steel_l"]
            p.put(i, j, p.jit(c, 4))


def p_gold(p, V):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["gold"]
            if i == 0 or j == 0:
                c = V["gold_l"]
            if i == w - 1 or j == h - 1:
                c = V["gold_d"]
            p.put(i, j, p.jit(c, 5))
    p.put(1, 1, mix(V["gold_l"], (255, 255, 255), 0.4))


def p_block(moss=0):
    """Pierre taillee claire biseautee (image etiree) : arete claire en haut / a gauche, sombre en bas / a droite,
    fissures, mousse au sommet (moss=1)."""
    def paint(p, V):
        w, h = p.w, p.h
        p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 8, 0.1, 0.1)
        rng = p.rng
        for i in range(w):
            p.put(i, 0, mix(V["stone_l"], (255, 255, 255), 0.15))
            p.put(i, h - 1, V["stone_d"])
            p.put(i, h - 2, mix(p.get(i, h - 2), V["stone_d"], 0.4))
        for j in range(h):
            p.put(0, j, V["stone_l"])
            p.put(w - 1, j, V["stone_d"])
        for _c in range(2):
            i, j = rng.randrange(3, w - 3), rng.randrange(1, h // 2)
            for _k in range(rng.randint(3, 6)):
                p.put(i, j, V["mortar"])
                i += rng.choice((-1, 0, 1))
                j += 1
        if moss:
            for i in range(w):
                d = 1 + int(1.5 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 2)
                for j in range(max(0, d)):
                    p.put(i, j, p.jit(V["moss_l"] if j == 0 else V["moss"], 8))
    return paint


def p_cobble(p, V):
    """Caillou (image etiree) : bosse claire en haut a gauche, ombre en bas a droite."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            t = (i / max(1, w - 1) + j / max(1, h - 1)) / 2
            c = mix(V["stone_l"], V["stone_d"], t)
            p.put(i, j, p.jit(c, 7))
    p.put(1, 1, mix(V["stone_l"], (255, 255, 255), 0.3))


def p_ball(kind):
    """Faces d'un boulet de pierre (images etirees) : kind 0 dessous (sombre), 1 flanc haut (degrade clair en haut ->
    sombre en bas), 2 flanc court (panse : bande mediane, bords assombris), 3 dessus (clair, reflet en haut a gauche),
    4 bout (disque : centre clair, bord sombre). Piqures et eclats sombres de la pierre."""
    def paint(p, V):
        w, h = p.w, p.h
        rng = p.rng
        b, l, d = V["ball"], V["ball_l"], V["ball_d"]
        for j in range(h):
            for i in range(w):
                t = j / max(1, h - 1)
                u = abs(i + 0.5 - w / 2) / (w / 2)
                rr = math.hypot(i + 0.5 - w * 0.42, j + 0.5 - h * 0.42) / (w / 2)
                if kind == 0:
                    c = mix(b, d, 0.55 + 0.3 * t)
                elif kind == 1:
                    c = mix(l, d, 0.08 + 0.72 * t)
                    c = mix(c, d, 0.4 * max(0.0, u - 0.6) / 0.4)
                elif kind == 2:
                    c = mix(l, d, 0.25 + 0.45 * t)
                    c = mix(c, d, 0.45 * max(0.0, u - 0.55) / 0.45)
                elif kind == 3:
                    c = mix(mix(l, (255, 255, 255), 0.15), b, min(1.0, 0.05 + 0.75 * rr))
                else:
                    c = mix(l, d, min(1.0, 0.1 + 0.5 * rr))
                p.put(i, j, p.jit(c, 5))
        for _ in range(max(2, w * h // 12)):
            i, j = rng.randrange(w), rng.randrange(h)
            p.put(i, j, mix(p.get(i, j), d, 0.5))
        if kind in (1, 3, 4):
            p.put(int(w * 0.3), int(h * 0.25), mix(l, (255, 255, 255), 0.35))
    return paint


def p_barrel_side(p, V):
    """Flanc de tonneau (etire sur chaque face) : douelles verticales de 3-4 px, ton propre, joint sombre fin, reflet
    au milieu (cercles de fer en relief : barrel())."""
    rng = p.rng
    w, h = p.w, p.h
    x = 0
    while x < w:
        sw = rng.choice((3, 4, 4))
        tone = p.jit(mix(V["plank"], V["plank_l"], 0.35), 12)
        for di in range(sw):
            for j in range(h):
                c = tone
                if di == sw - 1:
                    c = V["plank_d"]
                elif di == 0:
                    c = mix(tone, V["plank_l"], 0.4)
                if abs(j - h / 2 + 0.5) < 3 and di == 1:
                    c = mix(c, V["plank_l"], 0.25)
                p.put(x + di, j, p.jit(c, 4))
        x += sw
    for i in range(w):
        p.put(i, 0, V["plank_d"])
        p.put(i, h - 1, V["plank_d"])
    _spots(p, (V["soil"],), 2, (0, 1), bottom=True)


def p_barrel_top(p, V):
    """Fond de tonneau : planches claires, jable sombre fin au bord."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["plank_l"] if (j // 4) % 2 else mix(V["plank"], V["plank_l"], 0.6)
            if j % 4 == 3:
                c = V["plank"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["plank_d"]
            p.put(i, j, p.jit(c, 5))


def p_crate_side(p, V):
    """Flanc de caisse : cadre de 2 px (montants plus clairs, clous), planches horizontales, jours sombres."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        tone = mix(V["plank"], V["plank_l"], 0.2) if (j // 4) % 2 else mix(V["plank"], V["plank_l"], 0.55)
        for i in range(w):
            c = tone
            if j % 4 == 3:
                c = V["plank_d"]
            p.put(i, j, p.jit(c, 6))
    for i in range(w):
        for j in (0, 1, h - 2, h - 1):
            p.put(i, j, p.jit(V["plank_l"] if j in (0, h - 2) else V["plank_d"], 4))
    for j in range(h):
        for i in (0, 1, w - 2, w - 1):
            p.put(i, j, p.jit(V["plank_l"] if i in (0, w - 2) else V["plank_d"], 4))
    for (i, j) in ((0, 0), (w - 2, 0), (0, h - 2), (w - 2, h - 2)):
        p.put(i, j, V["iron_l"])
    for _ in range(3):
        i, j = rng.randrange(3, w - 3), rng.randrange(3, h - 3)
        p.put(i, j, V["plank_d"])


def p_crate_top(p, V):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["plank_l"] if (i // 4) % 2 else mix(V["plank"], V["plank_l"], 0.5)
            if i % 4 == 3:
                c = V["plank_d"]
            if j in (0, h - 1):
                c = V["plank_d"]
            p.put(i, j, p.jit(c, 6))


def p_dark(p, V):
    """Interieur sombre (caisse ouverte)."""
    p.cells(V["dwood"], V["dwood_l"], V["dwood_d"], 2, 2, 5, 0.2, 0.3)


def p_blade(p, V):
    """Lame d'epee (image etiree, haut = garde) : deux pans (gauche clair, droit plus sombre), arete, fils clairs."""
    w, h = p.w, p.h
    mid = w // 2
    for j in range(h):
        for i in range(w):
            if i == 0:
                c = V["blade_e"]
            elif i == w - 1:
                c = V["blade_d"]
            elif i < mid:
                c = mix(V["blade_l"], V["blade"], i / mid * 0.35)
            elif i == mid:
                c = V["blade_e"]
            else:
                c = mix(V["blade"], V["blade_d"], 0.25 + (i - mid) / (w - mid) * 0.5)
            p.put(i, j, p.jit(c, 3))
    _spots(p, (V["soil"],), 2, (0, 1), bottom=True)


def p_blade_edge(p, V):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(V["blade_l"] if (i + j) % 5 else V["blade_e"], 3))


def p_grip(p, V):
    """Poignee de cuir (image, fil horizontal) : lanieres enroulees en biais."""
    for j in range(p.h):
        for i in range(p.w):
            t = (j * 2 + i) % 6
            c = V["leather_l"] if t == 0 else (V["leather_d"] if t >= 4 else V["leather"])
            p.put(i, j, p.jit(c, 4))


def p_soil(p, V):
    p.cells(V["soil"], V["soil_l"], V["soil_d"], 2, 2, 8, 0.3, 0.3)
    _spots(p, (V["moss"], V["moss_d"], V["stone_d"]), p.w * p.h // 160, (0, 1))


def p_moss(p, V):
    rng = p.rng
    for cj in range(0, p.h, 2):
        for ci in range(0, p.w, 2):
            r = rng.random()
            tone = p.jit(V["moss_l"] if r < 0.3 else (V["moss"] if r < 0.8 else V["moss_d"]), 10)
            for dj in range(2):
                for di in range(2):
                    c = tone
                    if di == 0 and dj == 0:
                        c = mix(tone, (240, 255, 160), 0.18)
                    if di == 1 and dj == 1:
                        c = mix(tone, V["moss_d"], 0.35)
                    p.put(ci + di, cj + dj, p.jit(c, 4))


# ------------------------------------------------ sprites decoupes (alpha 0 / 255), etires sur des plans
def p_grass(tall):
    """Touffe d'herbe jaune-vert (comme la planche) : brins de 1 px, hauteurs et inclinaisons variees, epis clairs."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        rng = p.rng
        for k in range(10 if tall else 8):
            x = rng.uniform(1, w - 2)
            top = rng.randint(0 if tall else 2, h // 2)
            lean = rng.uniform(-0.3, 0.3)
            c = rng.choice((V["grass"], V["grass_l"], V["moss_l"], V["grass"]))
            for j in range(h - 1, top - 1, -1):
                i = int(x + lean * (h - j))
                p.put(i, j, p.jit(c if j > top + 1 else V["grass_l"], 6))
                if j > h - 4:
                    p.put(i + 1, j, p.jit(V["grass_d"], 4))
            if tall and rng.random() < 0.5:
                i = int(x + lean * (h - top))
                p.put(i, top, V["grass_l"])
                p.put(i, top + 1, V["grass_l"])
    return paint


def p_flowers(p, V):
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for k in range(4):
        x = 1 + k * (w - 2) // 4 + rng.randint(0, 1)
        top = rng.randint(2, h // 2)
        for j in range(top, h):
            p.put(x, j, V["grass_d"])
        c = V["bone"] if k % 2 else V["gold_l"]
        for di, dj in ((0, -1), (-1, 0), (1, 0), (0, 0)):
            p.put(x + di, top + dj, c if (di, dj) != (0, 0) else V["gold"])


def p_patch(kind):
    """Plaque de sol irreguliere (vue de dessus, posee a plat) : contour dechiquete, jamais carre ; kind 0 mousse,
    1 terre et cailloux, 2 mousse jaune (case 14)."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        rng = random.Random(70 + kind)
        ph = [rng.uniform(0, 6.3) for _ in range(4)]
        if kind == 0:
            cols = (V["moss"], V["moss_l"], V["moss_d"], V["grass"])
        elif kind == 1:
            cols = (V["soil"], V["soil_l"], V["soil_d"], V["stone"])
        else:
            cols = (V["grass"], V["grass_l"], V["moss_l"], V["grass_d"])
        for j in range(h):
            for i in range(w):
                dx, dy = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
                a = math.atan2(dy, dx)
                r = math.hypot(dx, dy)
                lim = 0.78 + 0.12 * math.sin(3 * a + ph[0]) + 0.07 * math.sin(5 * a + ph[1]) + 0.05 * math.sin(9 * a + ph[2])
                if r < lim - (0.06 if (i + j) % 3 == 0 else 0):
                    q = rng.random()
                    c = cols[0] if q < 0.55 else (cols[1] if q < 0.75 else (cols[2] if q < 0.94 else cols[3]))
                    p.put(i, j, p.jit(c, 7))
    return paint


def p_fletch(p, V):
    """Empennage (image 10 x 12, haut = vers la pointe) : deux barbes creme symetriques autour du tuyau sombre (au
    milieu), etroites devant, pleines ensuite, bout arriere coupe en biais, barbes ombrees."""
    p.clear_all()
    w, h = p.w, p.h
    mid = w // 2
    for j in range(h):
        half = min(mid, 1 + j * mid // 4)
        if j >= h - 3:
            half = max(1, mid - (j - (h - 3)) * 2)
        for i in range(mid - half, mid + half):
            c = V["bone_l"] if i < mid else V["bone"]
            if (i + j) % 4 == 0:
                c = mix(c, V["bone_d"], 0.35)
            if i in (mid - half, mid + half - 1):
                c = V["bone_d"]
            p.put(i, j, p.jit(c, 3))
        p.put(mid, j, V["plank_d"])
        p.put(mid - 1, j, mix(V["plank_d"], V["bone_d"], 0.5))


def _swords(p, V, cx, cy, s, th=1):
    """Embleme : deux epees croisees, pointes en haut (lames claires de 2 px, gardes et poignees or, pommeaux)."""
    def dot(i, j, c):
        if 0 <= i < p.w and 0 <= j < p.h and p.alpha(i, j):
            p.put(i, j, c)
    for sg in (-1, 1):
        x0, y0 = cx - sg * s, cy - s              # pointe
        x1, y1 = cx + sg * s * 0.6, cy + s * 0.6  # garde
        n = int(2.4 * s) + 2
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            xi, yi = int(round(x)), int(round(y))
            dot(xi, yi, V["emb_l"])
            dot(xi + sg, yi, V["emb"])
            if th > 1:
                dot(xi - sg, yi, V["emb_l"])
            dot(xi, yi + 1, V["emb_d"])
        gx, gy = int(round(x1)), int(round(y1))
        for d in range(-2 - (th > 1), 3 + (th > 1)):          # garde perpendiculaire
            dot(gx + d, gy - sg * d, V["hilt"])
            dot(gx + d, gy - sg * d + 1, V["hilt_d"])
        for d in range(1, 3 + (th > 1)):                      # poignee + pommeau
            dot(gx + sg * d, gy + d, V["hilt_d"])
        q = 3 + (th > 1)
        dot(gx + sg * q, gy + q, V["hilt_l"])
        dot(gx + sg * q + sg, gy + q, V["hilt"])
        dot(gx + sg * q, gy + q + 1, V["hilt"])


def _cloth_fill(p, V, i, j, f, edge=False):
    c = mix(V["cloth_d"], V["cloth_l"], 0.18 + 0.6 * f)
    if f < 0.15:
        c = mix(V["cloth"], V["cloth_d"], 0.55)
    if edge:
        c = mix(c, V["cloth_d"], 0.4)
    p.put(i, j, p.jit(c, 4))


def _holes(p, V, rng, n, i0, i1, j0, j1, big=1):
    for _ in range(n):
        ci, cj = rng.randrange(i0, max(i0 + 1, i1)), rng.randrange(j0, max(j0 + 1, j1))
        rx, ry = rng.randint(1, 1 + big), rng.randint(1, 1 + big)
        for j in range(cj - ry - 1, cj + ry + 2):
            for i in range(ci - rx - 1, ci + rx + 2):
                if not (0 <= i < p.w and 0 <= j < p.h):
                    continue
                d = ((i - ci) / (rx + 0.5)) ** 2 + ((j - cj) / (ry + 0.5)) ** 2
                if d <= 1.0:
                    p.clear(i, j)
                elif d <= 1.9 and p.alpha(i, j):
                    p.put(i, j, p.jit(V["cloth_d"], 4))


def p_flag(p, V):
    """Grand drapeau de victoire (image 72 x 48, hampe a GAUCHE) : fourreau sombre a la hampe, ondes verticales ombrees
    (plis du vent), embleme d'epees croisees or pres de la hampe, bord libre (a droite) dechire en trois longues
    flammes effilochees, bas en dents, accrocs (alpha 0)."""
    p.clear_all()
    rng = random.Random(1919)
    w, h = p.w, p.h
    # contour : haut presque droit (1 px de jeu), bord libre en 3 flammes de longueurs inegales
    tongues = ((0, 14, 0), (14, 31, 7), (31, 48, 2))        # (j0, j1, recul du bout en px)
    right = []
    for j in range(h):
        for (j0, j1, back) in tongues:
            if j0 <= j < j1:
                t = (j - j0) / max(1, j1 - j0 - 1)
                notch = int(19 * (1 - math.sin(math.pi * t)) ** 2.4)  # echancrures entre les flammes
                right.append(w - 1 - back - notch - rng.randint(0, 2))
    top = [rng.randint(0, 1) if i > 6 else 0 for i in range(w)]
    bottom = []
    for i in range(w):
        b = h - 1 - (rng.randint(0, 1) if i < 30 else rng.randint(0, 4))
        bottom.append(b)
    for j in range(h):
        for i in range(w):
            if j < top[i] or j > bottom[i] or i > right[j]:
                continue
            f = 0.5 + 0.5 * math.sin(i * 0.33 + j * 0.05 + 0.4)
            _cloth_fill(p, V, i, j, f, edge=(i >= right[j] - 1 or j >= bottom[i] - 1 or j <= top[i]))
            if i < 4:                                         # fourreau (ourlet de la hampe)
                p.put(i, j, p.jit(mix(V["cloth"], V["cloth_d"], 0.35 + 0.2 * (i == 3)), 3))
    # effilochage : fils isoles qui depassent du bord libre et du bas
    for j in range(h):
        if rng.random() < 0.35:
            for d in range(1, rng.randint(2, 4)):
                p.put(right[j] + d, j, p.jit(V["cloth_d"], 4))
    _swords(p, V, 22, 21, 11.5, th=2)
    _holes(p, V, rng, 2, 40, 58, 6, h - 10, big=1)
    _holes(p, V, rng, 2, 30, 50, h - 14, h - 5, big=0)
    # dechirures franches : fentes qui remontent du bas
    for i0 in (37, 52):
        L = rng.randint(6, 10)
        for d in range(L):
            for di in (0, 1):
                p.clear(i0 + di + d // 4, bottom[i0] - d)


def p_banner(kind):
    """Banniere de palissade (case 15) : galons or verticaux sur les bords, ourlet sombre en haut, embleme d'epees
    croisees, bas dechire en dents (alpha 0), accrocs."""
    def paint(p, V):
        p.clear_all()
        rng = random.Random(150 + kind)
        w, h = p.w, p.h
        bottom = []
        i = 0
        while i < w:
            cw = rng.randint(1, 3)
            L = h - 1 - (rng.randint(0, 2) if rng.random() < 0.4 else rng.randint(3, 10))
            for d in range(cw):
                bottom.append(L - (1 if d == cw - 1 and rng.random() < 0.5 else 0))
            i += cw
        for i in range(w):
            for j in range(bottom[i] + 1):
                f = 0.5 + 0.5 * math.sin(i * 0.55 + 0.8)
                _cloth_fill(p, V, i, j, f, edge=(j >= bottom[i] - 1))
                if j <= 1:
                    p.put(i, j, p.jit(mix(V["cloth"], V["cloth_d"], 0.6), 3))
                if i in (1, 2, w - 3, w - 2) and j < h * 0.78:          # galons or
                    p.put(i, j, p.jit(V["trim_l"] if i in (1, w - 3) else V["trim"], 4))
                if i in (0, w - 1):
                    p.put(i, j, p.jit(V["cloth_d"], 3))
        _swords(p, V, (w - 1) / 2, int(h * 0.36), 0.26 * w, th=1 + (w >= 24))
        _holes(p, V, rng, 1 + kind, 4, w - 4, int(h * 0.62), h - 8, big=0)
    return paint


def p_drape(p, V):
    """Nappe de la couleur jetee sur la caisse du stock (pan avant, haut = arete de la caisse) : plis verticaux,
    galon or en bas et sur les cotes, bas en dents, accroc."""
    p.clear_all()
    rng = random.Random(1313)
    w, h = p.w, p.h
    bottom = [h - 1 - (rng.randint(0, 1) if rng.random() < 0.6 else rng.randint(2, 4)) for _ in range(w)]
    for i in range(w):
        for j in range(bottom[i] + 1):
            f = 0.5 + 0.5 * math.sin(i * 0.7 + 0.3)
            _cloth_fill(p, V, i, j, f, edge=(j == 0))
            if bottom[i] - 4 <= j <= bottom[i] - 2 or i in (0, 1, w - 2, w - 1):
                p.put(i, j, p.jit(V["trim_l"] if (j == bottom[i] - 4 or i in (0, w - 2)) else V["trim"], 4))
    _holes(p, V, rng, 1, 6, w - 6, 3, h - 7, big=0)


def p_drape_top(p, V):
    """Dessus de la nappe (vu de dessus) : plis, galon or sur les deux cotes."""
    p.clear_all()
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            f = 0.5 + 0.5 * math.sin(i * 0.7 + 0.3)
            _cloth_fill(p, V, i, j, f)
            if i in (0, 1, w - 2, w - 1):
                p.put(i, j, p.jit(V["trim_l"] if i in (0, w - 2) else V["trim"], 4))


# ---------------------------------------------------------------- POINTES (1.40.1) : peintres des sprites
# Pointes de bois a FACETTES (triangles decoupes en alpha poses en pyramide), fers d'acier en PLANS croises, douille
# octogonale, ligature, empennage en plans croises a encoches, encoche (nock). Meme code dans batlib_e / _k / _h.
SHINE = dict(st=rgb("c2c7cc"), st_l=rgb("e4e8ec"), st_d=rgb("7a8088"), st_e=rgb("fbfcfd"), st_o=rgb("2a2c30"))
CHAR = rgb("4c2e16")                 # extreme pointe durcie au feu
FEATHER_RED = (rgb("a8261c"), rgb("d0483a"), rgb("641410"))     # plumes rouges (base, claire, sombre)


def _tri_in(w, h, i, j, grow=0.4):
    """Texel (i, j) dans le triangle isocele du sprite w x h (sommet en haut au milieu, base = toute la ligne du bas),
    agrandi de grow texel : les facettes voisines se rejoignent sur leurs aretes sans fente."""
    hw = (w / 2.0) * (j + 0.5) / h
    return abs(i + 0.5 - w / 2.0) <= hw + grow


def p_facet(key, bark=("wood_d", "wood"), fire=0.62, strokes=3, ss=2):
    """Facette de pointe taillee (sprite decoupe, sommet en haut). La DECOUPE est calculee a ss fois la resolution du
    dessin (aretes droites, sans dents) ; le dessin est en pixel art a la resolution 1/ss : bois clair et chaud
    fraichement taille, fil du bois en lignes qui CONVERGENT vers la pointe, coups de hache (courts traits obliques
    sombres, reprise claire dessous), aretes ombrees, extreme pointe plus sombre (durcie au feu), bas = transition
    nette et irreguliere vers l'ecorce (copeaux)."""
    def paint(p, V):
        p.clear_all()
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        bk_ = mix(V[bark[0]], V[bark[1]], 0.3)
        W, H = p.w, p.h
        w, h = W / ss, H / ss
        rng = p.rng
        cx = w / 2.0
        ph = rng.uniform(0, 6.28)
        cuts = []                                       # coups de hache : courts traits obliques sombres
        for k in range(strokes):
            cuts.append((rng.uniform(-0.45, 0.45), (0.3 + 0.55 * (k + rng.uniform(0.15, 0.85)) / strokes) * h,
                         rng.choice((-1, 1)) * rng.uniform(0.18, 0.3) * h, rng.uniform(0.3, 0.42)))
        nb = int(math.ceil(w))
        jb, cur = [], rng.choice((2, 3))                # copeaux : bord de l'ecorce en marche lente (2 a 4 px)
        for i in range(nb):
            if i % 2 == 0:
                cur = max(2, min(4, cur + rng.choice((-1, 0, 0, 1))))
            jb.append(h - cur)
        lines = (-0.78, -0.42, -0.1, 0.22, 0.52, 0.84) if w > 9 else (-0.6, 0.0, 0.6)   # fil qui converge
        noise = {}
        for J in range(H):
            for I in range(W):
                if not _tri_in(W, H, I, J):
                    continue
                i, j = I // ss, J // ss
                key_ = (i, j)
                if key_ not in noise:
                    yc = j + 0.5
                    t = yc / h
                    hw = max(cx * t, 0.5)
                    dx = i + 0.5 - cx
                    u = max(-1.0, min(1.0, dx / hw))
                    c = mix(l, b, 0.15 + 0.5 * t)
                    near = min(abs(dx - uk * hw + 0.25 * math.sin(j * 0.5 + ph + k)) for k, uk in enumerate(lines))
                    if near < 0.5:
                        c = mix(c, d, 0.5)
                    elif near < 1.5 and t > 0.25:
                        c = mix(c, l, 0.22)
                    for u0, t0, sl, ln in cuts:
                        if abs(u - u0) > ln:
                            continue
                        lip = t0 + sl * (u - u0)
                        if 0.0 <= lip - yc < 1.0:
                            c = mix(c, d, 0.72)
                        elif 0.0 <= yc - lip < 1.0:
                            c = mix(c, l, 0.5)
                        elif 0.0 < lip - yc < 4.0:
                            c = mix(c, d, 0.14 * (1.0 - (lip - yc) / 4.0))
                    if abs(dx) > hw - 1.0:
                        c = mix(c, d, 0.3)
                    if t < 0.22:
                        c = mix(c, CHAR, fire * (1.0 - t / 0.22) ** 1.1)
                    if j >= jb[min(i, nb - 1)]:
                        c = mix(bk_, V[bark[0]], 0.3 if (i + j) % 3 == 0 else 0.0)
                    elif j == jb[min(i, nb - 1)] - 1:
                        c = mix(c, l, 0.5)
                    noise[key_] = p.jit(c, 3)
                p.put(I, J, noise[key_])
    return paint


def p_facet_gold(p, V, ss=2):
    """Facette de fleuron dore (sprite decoupe, decoupe a ss x la resolution du dessin) : or clair au milieu, aretes
    ombrees, reflet le long de l'axe."""
    p.clear_all()
    W, H = p.w, p.h
    w, h = W / ss, H / ss
    cx = w / 2.0
    for J in range(H):
        for I in range(W):
            if not _tri_in(W, H, I, J):
                continue
            i, j = I // ss, J // ss
            t = (j + 0.5) / h
            hw = max(cx * t, 0.5)
            dx = i + 0.5 - cx
            c = mix(V["gold_l"], V["gold"], 0.2 + 0.6 * t)
            if abs(dx) < 0.6 and t < 0.8:
                c = mix(c, (255, 250, 220), 0.45)
            if abs(dx) > hw - 1.0:
                c = mix(c, V["gold_d"], 0.5)
            if j >= h - 1:
                c = V["gold_d"]
            p.put(I, J, c)


def p_head(p, V):
    """Fer d'acier (sprite decoupe de largeur impaire, pointe en haut, douille en bas) en feuille de laurier : collet
    etroit, epaules arrondies, flancs droits a peine creuses jusqu'a une pointe ACEREE d'un texel ; nervure centrale
    blanche, pan gauche clair, pan droit plus sombre, fil vif le long du bord gauche, liseré sombre tout autour."""
    p.clear_all()
    w, h = p.w, p.h
    cx = w / 2.0
    S = SHINE
    neck = 1.2

    def half(j):
        t = 1.0 - (j + 0.5) / h                         # 0 = bas (collet), 1 = pointe
        if t < 0.12:
            return neck
        if t < 0.34:
            s = (t - 0.12) / 0.22
            return neck + (cx - 0.5 - neck) * math.sqrt(max(0.0, 1.0 - (1.0 - s) ** 2))
        s = (t - 0.34) / 0.66
        return (cx - 0.5) * (1.0 - s) ** 1.12

    inside = [[abs(i + 0.5 - cx) <= half(j) + 0.45 for i in range(w)] for j in range(h)]

    def ins(i, j):
        return 0 <= i < w and 0 <= j < h and inside[j][i]

    for j in range(h):
        t = 1.0 - (j + 0.5) / h
        for i in range(w):
            if not inside[j][i]:
                continue
            dx = i + 0.5 - cx
            edge = not (ins(i - 1, j) and ins(i + 1, j) and ins(i, j - 1) and ins(i, j + 1))
            if abs(dx) < 0.6:
                c = S["st_e"] if t > 0.12 else S["st_d"]
                if t > 0.12 and edge and j > 1:
                    c = S["st_o"]
            elif edge:
                c = S["st_o"]
            elif t < 0.12:
                c = S["st"]
            elif dx < 0:
                c = S["st_e"] if not ins(i - 2, j) else S["st_l"]
            else:
                c = S["st_d"] if not ins(i + 2, j) else mix(S["st"], S["st_d"], 0.35)
            p.put(i, j, p.jit(c, 2))


def p_feather(red=False):
    """Empennage (sprite decoupe, haut = vers la pointe, bas = encoche) : deux barbes symetriques de part et d'autre
    de la hampe (colonnes du milieu transparentes : la hampe passe la), basses devant, pleines ensuite, coupees en
    biais au talon, deux ENCOCHES dans le bord ; barbes en diagonale ombrees, tuyau sombre, liseré au bord."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        mid = w // 2
        full = mid - 1
        base = FEATHER_RED[0] if red else V["bone"]
        lite = FEATHER_RED[1] if red else V["bone_l"]
        dark = FEATHER_RED[2] if red else V["bone_d"]
        notches = (int(h * 0.52), int(h * 0.7))
        for j in range(h):
            t = j / max(1, h - 1)
            if t < 0.38:
                ht = 1 + (full - 1) * (t / 0.38) ** 0.75
            elif t > 0.84:
                ht = full * (1.0 - 0.45 * (t - 0.84) / 0.16)
            else:
                ht = full
            ht = int(round(ht))
            for n in notches:
                if j in (n, n + 1):
                    ht = max(1, ht - (2 if j == n else 1))
            for s in (-1, 1):
                for k in range(ht):
                    i = mid + k if s > 0 else mid - 1 - k
                    if k == 0:
                        c = mix(dark, V["plank_d"], 0.4)
                    else:
                        c = lite if s < 0 else base
                        if (k + j) % 3 == 0:
                            c = mix(c, dark, 0.35)
                        if k == ht - 1:
                            c = mix(c, dark, 0.55)
                    p.put(i, j, p.jit(c, 3))
    return paint


def p_socket(p, V):
    """Douille d'acier (image etiree) : reflet vertical, flancs plus sombres, LISERE sombre en haut et en bas."""
    S = SHINE
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            u = (i + 0.5) / w
            c = mix(S["st_l"], S["st_d"], abs(u - 0.38) * 1.4)
            if abs(u - 0.38) < 0.12:
                c = S["st_e"]
            if j in (0, h - 1):
                c = S["st_o"]
            elif j in (1, h - 2):
                c = mix(S["st_d"], S["st_o"], 0.4)
            p.put(i, j, p.jit(c, 3))


def p_nock(p, V):
    """Encoche (image etiree) : corne sombre, fente noire au milieu, bords plus clairs."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["plank_d"], V["bone_d"], 0.35)
            if i in (0, w - 1) or j in (0, h - 1):
                c = mix(c, V["bone_d"], 0.4)
            if w // 2 - 1 <= i <= w // 2 and j < h - 1:
                c = (34, 24, 18)
            p.put(i, j, p.jit(c, 3))


def p_lash(key):
    """Ligature (image etiree, fil horizontal) : tours de corde / de cuir serres en biais, joints sombres."""
    def paint(p, V):
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        for j in range(p.h):
            for i in range(p.w):
                t = (j * 3 + i) % 6
                c = l if t == 0 else (d if t >= 5 else b)
                p.put(i, j, p.jit(c, 4))
    return paint


# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree ; cut_* = sprite decoupe
MATERIALS = {
    "wood_v": (64, 64, p_wood("wood", True, mud=0.2)), "wood_h": (64, 64, p_wood("wood", False, mud=0.2)),
    "rwood_v": (64, 64, p_wood("rwood", True, mud=0.4, moss=0.2)),
    "rwood_h": (64, 64, p_wood("rwood", False, mud=0.4, moss=0.2)),
    "plank_v": (64, 64, p_wood("plank", True, mud=0.2, moss=0.0)),
    "plank_h": (64, 64, p_wood("plank", False, mud=0.2, moss=0.0)),
    "dwood_v": (64, 64, p_wood("dwood", True, mud=0.0, moss=0.1)),
    "rope": (64, 64, p_rope), "iron": (64, 64, p_iron), "soil": (64, 64, p_soil), "moss": (64, 64, p_moss),
    "log_v": (12, 48, p_log("wood")), "rlog_v": (12, 48, p_log("rwood")),
    "tip": (8, 8, p_tip("tip")), "tipg": (8, 8, p_tip("tipg")), "tip_ring": (8, 8, p_tip("tip", 0.5)),
    "tipg_ring": (8, 8, p_tip("tipg", 0.4)), "split": (8, 16, p_split), "split_top": (8, 8, p_split_top),
    "wood_end": (8, 8, p_wood_end), "block": (16, 16, p_block(0)), "block_moss": (16, 16, p_block(1)),
    "cobble": (8, 8, p_cobble), "gold": (8, 8, p_gold), "gold_ring": (8, 8, p_gold), "band": (16, 4, p_band),
    "steel": (8, 8, p_steel),
    "ball_0": (8, 8, p_ball(0)), "ball_1": (8, 10, p_ball(1)), "ball_2": (8, 6, p_ball(2)), "ball_3": (8, 8, p_ball(3)),
    "ball_4": (8, 8, p_ball(4)),
    "barrel_side": (16, 16, p_barrel_side), "barrel_top": (16, 16, p_barrel_top), "crate_side": (16, 16, p_crate_side),
    "crate_top": (16, 16, p_crate_top), "dark": (16, 16, p_dark), "blade": (8, 16, p_blade),
    "blade_edge": (4, 16, p_blade_edge), "grip": (8, 8, p_grip),
    "cut_grass": (16, 16, p_grass(False)), "cut_grass_tall": (16, 24, p_grass(True)),
    "cut_flowers": (12, 10, p_flowers), "cut_patch_moss": (32, 32, p_patch(0)), "cut_patch_dirt": (32, 32, p_patch(1)),
    "cut_patch_yellow": (32, 32, p_patch(2)), "cut_fletch": (10, 12, p_fletch),
    "cut_flag": (72, 48, p_flag), "cut_banner_a": (24, 44, p_banner(0)), "cut_banner_b": (20, 36, p_banner(1)),
    "cut_drape": (32, 20, p_drape), "cut_drape_top": (32, 16, p_drape_top),
}

# POINTES (1.40.1) : sprites ajoutes HORS de la disposition d'origine (bande du bas de l'atlas, EXTRA_Y) : les
# regions et les graines des materiaux existants ne bougent pas.
EXTRA_Y = 448
EXTRA = {
    "cut_tip4": (34, 64, p_facet("tip", bark=("rwood_d", "rwood"))),
    "cut_tip8": (18, 64, p_facet("tip", bark=("rwood_d", "rwood"), strokes=2)),
    "cut_tipg4": (34, 64, p_facet("tipg", bark=("wood_d", "wood"), fire=0.45)),
    "cut_tipg8": (18, 64, p_facet("tipg", bark=("wood_d", "wood"), fire=0.45, strokes=2)),
    "cut_goldtip4": (34, 64, p_facet_gold),
    "cut_head": (13, 28, p_head), "cut_feather": (14, 20, p_feather()), "cut_feather_r": (14, 20, p_feather(True)),
    "socket": (8, 8, p_socket), "nock": (6, 6, p_nock), "lash": (8, 8, p_lash("leather")),
}
MATERIALS.update(EXTRA)
CUT = {k for k in MATERIALS if k.startswith("cut_")}
CLOTH = {"cut_flag", "cut_banner_a", "cut_banner_b", "cut_drape", "cut_drape_top"}


class Atlas:
    """Atlas du groupe en 6 couleurs de MEME disposition ; arr[couleur] = tableau RGBA. Chaque materiau est peint avec
    la meme graine pour toutes les couleurs : seuls les tissus (CLOTH) different."""

    def __init__(self):
        self.regions = {}
        x = y = row = 0
        order = sorted([kv for kv in MATERIALS.items() if kv[0] not in EXTRA],
                       key=lambda kv: (-(kv[1][0] >= T), -kv[1][1]))
        for name, (w, h, _pa) in order:
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > EXTRA_Y:
            raise ValueError("materiaux trop nombreux pour l'atlas")
        x, y, row = 0, EXTRA_Y, 0                  # sprites des pointes (1.40.1) : bande du bas, a part
        for name, (w, h, _pa) in EXTRA.items():
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > TEX:
            raise ValueError("sprites des pointes hors de l'atlas")
        self.arr = {}
        for c in COLORS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = BASE["wood_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 3000 + i * 53), PAL[c])
            self.arr[c] = a
        self.base = {c: a.copy() for c, a in self.arr.items()}
        self.base_ref = self.base["rouge"]

    def path(self, c):
        return os.path.join(ASSETS, "textures/entity/bataille_k_%s.png" % c)

    def save(self):
        out = {}
        for c in COLORS:
            p = self.path(c)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(self.arr[c], "RGBA").save(p)
            with open(p, "rb") as f:
                out[c] = f.read()
        return out


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]



# ---------------------------------------------------------------- modele (boites alignees, boites tournees, plans)
# ---------------------------------------------------------------- modele (boites alignees, boites tournees, plans)
class Bone(fd.Bone):
    pass


def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def animated(bone):
    """Prefixe d'animation de l'os ou d'un de ses parents (son contenu bouge : il ne cache jamais rien), sinon None."""
    b = bone
    while b is not None:
        for pre in ANIM:
            if b.name.startswith(pre):
                return pre
        if b.name.startswith("flip_"):
            return "flip_"
        b = b.parent
    return None


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe K ; boites tournees et plans."""
    grow_only = True

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self.ladders = []
        self._el_box = {}

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def ladder(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.ladders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def _faces(self, mat):
        if isinstance(mat, str):
            mat = {"all": mat}
        faces = {}
        for k in KEYS:
            mm = mat.get(k, mat.get("all"))
            if mm is None:
                faces[k] = None
            elif isinstance(mm, tuple):
                faces[k] = mm
            else:
                faces[k] = (mm, "tile" if MATERIALS[mm][0] >= T else "stretch")
        return faces

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, ground=True, **kw):
        """Boite (lo, hi) ; rot = matrice 3x3 : boite tournee autour de son centre (hors resolveur et masquage, l'audit
        la verifie sur la geometrie reelle). ground : une boite alignee posee au sol (y0 = 0) n'a pas de face du dessous
        (jamais vue, et jamais en conflit avec ses voisines)."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if lo[1] < 0 and rot is None:
            hi[1] -= lo[1]
            lo[1] = 0.0
        faces = self._faces(mat)
        if ground and rot is None and lo[1] <= 1e-6:
            faces["-y"] = None
        b = fd.Box(bone, name, lo, hi, faces)
        b.rot = None if rot is None else np.array(rot, float)
        b.plane = None
        b.only = None
        b.anim = animated(bone)
        if b.rot is not None or b.anim:
            b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, rot=None):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot=rot)

    def rbox(self, bone, name, c, s, mat, R):
        """Boite tournee par la matrice R autour de son centre c, tailles locales s."""
        return self.cbox(bone, name, c, s, mat, rot=R)

    def plane(self, bone, name, c, size, mat, R=None, key="+z", glow=False):
        """PLAN : cube d'epaisseur 0 avec UNE seule face `key` (axe local), tailles size = (w, h) dans le plan de cette
        face, centre c, tourne de R autour de c. Nom prefixe cut_ (glow_cut_ si glow)."""
        k, _s = fd._axis(key)
        o = [j for j in range(3) if j != k]
        half = np.zeros(3)
        half[o[0]], half[o[1]] = size[0] / 2, size[1] / 2
        if k == 1:          # face du dessus / dessous : size = (x, z)
            half[0], half[2] = size[0] / 2, size[1] / 2
        if k == 0:          # face laterale x : size = (z, y)
            half[2], half[1] = size[0] / 2, size[1] / 2
        if k == 2:
            half[0], half[1] = size[0] / 2, size[1] / 2
        c = np.array(c, float)
        lo, hi = c - half, c + half
        mm = mat if isinstance(mat, tuple) else (mat, "stretch" if MATERIALS[mat][0] < T else "tile")
        faces = {kk: (mm if kk == key else None) for kk in KEYS}
        pre = "glow_cut_" if glow else "cut_"
        b = fd.Box(bone, pre + name, lo, hi, faces)
        b.rot = None if R is None else np.array(R, float)
        b.plane = k
        b.only = None
        b.anim = animated(bone)
        b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def remove(self, b):
        self.boxes.remove(b)
        b.bone.boxes.remove(b)

    # ------------------------------------------------------------ resolveur (copie de necrolib_c, plans deplaces en bloc)
    def _rot_faces(self):
        out = []
        for b in self.boxes:
            if b.rot is None:
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            corners = np.array([c + b.rot @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
            for k in range(3):
                for j in range(3):
                    if abs(b.rot[k, j]) > 0.9999:
                        if b.plane is not None and j != b.plane:
                            continue
                        o = [q for q in range(3) if q != k]
                        for s in ((1, -1) if b.plane is None else (1,)):
                            out.append((k, s, float(c[k] + s * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name))
        return out

    def face_list(self, boxes=None, drawn_only=True):
        return fd.Model.face_list(self, [b for b in (self.boxes if boxes is None else boxes) if b.rot is None], drawn_only)

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode == "@":
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        return fd.Model.face_uv(self, b, key)

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Paires (fa, fb) de faces paralleles a moins de 1/64 qui se recouvrent (dedoublonnage par rang dans la liste,
        pas par adresse memoire : le resultat est le meme a chaque execution)."""
        buckets = {}
        for j, f in enumerate(fs_b):
            buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append((j, f))
        out = []
        for i, fa in enumerate(fs_a):
            for d in (-1, 0, 1):
                for j, fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is fa[7] or (same and j <= i):
                        continue
                    if abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    def resolve(self, fixed=(), passes=60, verbose=True):
        fixed = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        for it in range(passes):
            self._cull()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed)
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine + fixed:
                buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
            H = 1.0 / 64
            for fa, fb in pairs:
                if id(fa[7]) in touched or (fb[7] is not None and id(fb[7]) in touched):
                    continue
                best = None
                for f, g in ((fa, fb), (fb, fa)):
                    b = f[7]
                    if b is None:
                        continue
                    k, s = f[0], f[1]
                    contact = b.plane is None and any(
                        c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                        and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                        for dd in (-1, 0, 1) for c in buckets.get((k, int(math.floor(f[2] * 64)) + dd), ()))
                    for d in (1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane is not None:       # un plan se deplace en bloc
                            lo[k] = hi[k] = target
                            recede = 0
                        else:
                            recede = 1 if (self.grow_only and (target - f[2]) * s < 0) else 0
                            if s > 0:
                                hi[k] = target
                            else:
                                lo[k] = target
                            if hi[k] - lo[k] < MIN_TH - 1e-9:
                                continue
                        if lo[1] < -1e-9:
                            continue
                        old = (b.lo, b.hi)
                        b.lo, b.hi = lo, hi
                        score = self._count(self.face_list([b], drawn_only=True), buckets, b)
                        b.lo, b.hi = old
                        vol = float(np.prod(np.maximum(b.size(), 1e-3)))
                        cand = (score, recede, self._moves.get(id(b), 0), abs(target - f[2]), vol, id(b), b, lo, hi)
                        if best is None or cand[:5] < best[:5]:
                            best = cand
                if best is None:
                    continue
                b = best[6]
                b.lo, b.hi = best[7], best[8]
                self._moves[id(b)] = self._moves.get(id(b), 0) + 1
                touched.add(id(b))
                moved += 1
        mine = self.face_list()
        left = self._conflicts(mine, mine, same=True)
        print("  resolve: %d conflits restants apres %d passes: %s" % (
            len(left), passes, sorted({(a[7].name, a[8], b[7].name, b[8]) for a, b in left})[:8]))
        return moved

    def _cull(self):
        """Retire les faces cachees : face contenue dans une autre boite statique QUI DEPASSE du cote de la normale."""
        n = 0
        cov = [b for b in self.boxes if b.cover]
        grid = {}
        for b in cov:
            for gx in range(int(math.floor(b.lo[0] * 2)), int(math.floor(b.hi[0] * 2)) + 1):
                for gy in range(int(math.floor(b.lo[1] * 2)), int(math.floor(b.hi[1] * 2)) + 1):
                    grid.setdefault((gx, gy), []).append(b)
        e = 1e-7
        for b in self.boxes:
            b.culled = set()
            if b.rot is not None:
                continue
            for key in KEYS:
                if b.faces[key] is None:
                    continue
                k, s = fd._axis(key)
                p = b.hi[k] if s > 0 else b.lo[k]
                lo, hi = b.lo.copy(), b.hi.copy()
                lo[k] = hi[k] = p
                cands = []
                for gx in range(int(math.floor(lo[0] * 2)), int(math.floor(hi[0] * 2)) + 1):
                    for gy in range(int(math.floor(lo[1] * 2)), int(math.floor(hi[1] * 2)) + 1):
                        cands.extend(grid.get((gx, gy), ()))
                for c in cands:
                    if c is b:
                        continue
                    if not all(c.lo[j] - e <= lo[j] and hi[j] <= c.hi[j] + e for j in range(3)):
                        continue
                    beyond = (c.hi[k] > p + 1e-4) if s > 0 else (c.lo[k] < p - 1e-4)
                    if beyond:
                        b.culled.add(key)
                        n += 1
                        break
        return n

    def to_json(self, png):
        elements = []
        self._el_box = {}

        def bb(p):
            return [round(-p[0] * 16, 4), round(p[1] * 16, 4), round(-p[2] * 16, 4)]

        def group(bone):
            children = []
            for b in bone.boxes:
                frm = [round(-b.hi[0] * 16, 4), round(b.lo[1] * 16, 4), round(-b.hi[2] * 16, 4)]
                to = [round(-b.lo[0] * 16, 4), round(b.hi[1] * 16, 4), round(-b.lo[2] * 16, 4)]
                euler = None
                if b.rot is not None:
                    c = bb((b.lo + b.hi) / 2)
                    half = (b.hi - b.lo) * 8.0
                    frm = [round(c[k] - half[k], 4) for k in range(3)]
                    to = [round(c[k] + half[k], 4) for k in range(3)]
                    euler = [round(float(x), 4) for x in GG.matrix_to_euler_zyx(GG.to_bb_rot(b.rot))]
                faces = {}
                for key in KEYS:
                    if b.faces[key] is None or key in b.culled:
                        faces[FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    else:
                        faces[FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                u = self._uuid()
                self._el_box[u] = b
                c = (b.lo + b.hi) / 2
                el = {"name": b.name, "box_uv": False, "rescale": False, "locked": False,
                      "render_order": "default", "allow_mirror_modeling": True, "from": frm, "to": to,
                      "autouv": 0, "color": 0, "origin": bb(c), "faces": faces, "type": "cube", "uuid": u}
                if euler is not None and any(abs(x) > 1e-4 for x in euler):
                    el["rotation"] = euler
                elements.append(el)
                children.append(u)
            for ch in bone.children:
                children.append(group(ch))
            return {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": self._uuid(), "export": True,
                    "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                    "children": children}

        outliner = [group(self.root)]
        texture = {"path": "", "name": ATLAS_NAME, "folder": "entity", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": self._uuid(),
                   "relative_path": "../src/main/resources/assets/medievalships/textures/entity/" + ATLAS_NAME,
                   "source": "data:image/png;base64," + base64.b64encode(png).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.name,
                "model_identifier": self.name, "visible_box": [8, 6, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}


# ---------------------------------------------------------------- correction des paires des boites tournees / plans
def _shift_face(b, key, d):
    """Deplace la face `key` (axe local) de la boite b de d le long de sa normale (plan : translation en bloc)."""
    k, s = fd._axis(key)
    R = b.rot if b.rot is not None else np.eye(3)
    c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
    e = np.zeros(3)
    e[k] = 1.0
    if b.plane is not None:
        c = c + R @ (e * s * d)
    else:
        if half[k] * 2 + d < MIN_TH:
            return False
        half[k] += d / 2
        c = c + R @ (e * s * d / 2)
    b.lo, b.hi = c - half, c + half
    if b.rot is None and b.lo[1] < -1e-9:
        return False
    if b.rot is not None and _corners((b.lo + b.hi) / 2, b.hi - b.lo, b.rot)[:, 1].min() < -1e-9:
        return False            # une boite tournee ne passe jamais sous le sol
    return True


def _box_faces(b):
    """Faces dessinees de la boite b (geometrie reelle, rotation comprise) : dicts corners / n / centre (comme DA)."""
    R = b.rot if b.rot is not None else np.eye(3)
    c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
    out = []
    for key in KEYS:
        if b.faces[key] is None or key in b.culled:
            continue
        k, s = fd._axis(key)
        o = [j for j in range(3) if j != k]
        e = np.eye(3)
        base = c + R @ (e[k] * s * half[k])
        u, v = R @ (e[o[0]] * half[o[0]]), R @ (e[o[1]] * half[o[1]])
        corners = np.array([base - u - v, base + u - v, base + u + v, base - u + v])
        if np.linalg.norm(np.cross(corners[1] - corners[0], corners[3] - corners[0])) < 1e-12:
            continue
        out.append(dict(corners=corners, n=R @ (e[k] * s), centre=base, key=key))
    return out


def _count_against(bf, others):
    n = 0
    for f in bf:
        for g in others:
            if abs(float(np.dot(f["n"], g["n"]))) < 0.99999:
                continue
            if abs(float(np.dot(f["n"], f["centre"] - g["centre"]))) >= MIN_GAP - 1e-6:
                continue
            if DA.overlap(f, g):
                n += 1
    return n


def fix_rot(m, passes=30, verbose=True):
    """Ecarte les paires de faces paralleles a moins de 1/64 ou intervient une boite tournee ou un plan (que le
    resolveur aligne ne traite pas) : pour chaque paire, on essaie de deplacer la face de la boite tournee / du plan
    de +-1/32, +-1/16, +-3/32 et on garde le deplacement qui laisse le moins de paires (puis le plus petit)."""
    for it in range(passes):
        model = m.to_json(b"")
        faces = DA.faces_of(model)
        prs = DA.parallel_pairs(faces)
        if not prs:
            if verbose and it:
                print("  fix_rot: %d passes" % it)
            return it
        touched = set()
        nfix = 0
        for f, g, _dd in prs:
            best = None
            for h in (f, g):
                b = m._el_box.get(h["uuid"])
                if b is None or id(b) in touched or (b.rot is None and b.plane is None):
                    continue
                others = [x for x in faces if x["uuid"] != h["uuid"]]
                key = BB_FACE[h["fname"]]
                for d in (P / 2, -P / 2, P, -P, 1.5 * P, -1.5 * P):
                    lo0, hi0 = b.lo.copy(), b.hi.copy()
                    if _shift_face(b, key, d):
                        sc = _count_against(_box_faces(b), others)
                        cand = (sc, abs(d), 0 if b.plane is not None else 1, id(b), b, b.lo.copy(), b.hi.copy())
                        if best is None or cand[:4] < best[:4]:
                            best = cand
                    b.lo, b.hi = lo0, hi0
            if best is None:
                continue
            b = best[4]
            b.lo, b.hi = best[5], best[6]
            touched.add(id(b))
            for h in (f, g):
                bb_ = m._el_box.get(h["uuid"])
                if bb_ is not None:
                    touched.add(id(bb_))
            nfix += 1
        if verbose:
            print("  fix_rot passe %d: %d paires, %d corrigees" % (it + 1, len(prs), nfix))
        m.resolve(verbose=False)
        if not nfix:
            break
    return passes


# ---------------------------------------------------------------- primitives de forme
# ---------------------------------------------------------------- primitives de forme
def snap(v, q=P):
    return round(v / q) * q


def beam(m, bone, name, x0, y0, z0, x1, y1, z1, wood="wood", end=True):
    """Piece de bois dont les fibres suivent l'axe long ; faces d'extremite en bois de bout."""
    lo = np.array([min(x0, x1), min(y0, y1), min(z0, z1)])
    hi = np.array([max(x0, x1), max(y0, y1), max(z0, z1)])
    k = int(np.argmax(hi - lo))
    v, h = ("%s_v" % wood, "%s_h" % wood)
    e = "wood_end" if end else None
    if k == 0:
        mat = {"+z": h, "-z": h, "+y": h, "-y": h, "+x": e or h, "-x": e or h}
    elif k == 1:
        mat = {"+z": v, "-z": v, "+x": v, "-x": v, "+y": e or v, "-y": e or v}
    else:
        mat = {"+x": h, "-x": h, "+y": v, "-y": v, "+z": e or v, "-z": e or v}
    return m.box(bone, name, *lo, *hi, mat)


def rbeam(m, bone, name, a, b, th, wood="wood_v", R_extra=None, mat=None):
    """Piece (section carree th) tournee allant du point a au point b (bras de force, montant d'echelle)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    y = d / L
    ref = np.array([0, 0, 1.0]) if abs(y[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(y, ref)
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    R = np.column_stack([x, y, z])
    if R_extra is not None:
        R = R @ R_extra
    return m.rbox(bone, name, (a + b) / 2, (th, L, th), mat or wood, R)


def rope_path(m, bone, name, pts, th=2 * P, mat="rope", knots=0):
    """Corde en escalier de petites boites alignees le long d'une polyligne (points en blocs) ; knots = un noeud
    (bourrelet) tous les `knots` troncons."""
    out = []
    pts = [np.array(p, float) for p in pts]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        lo = np.minimum(a, b) - th / 2
        hi = np.maximum(a, b) + th / 2
        out.append(m.box(bone, "%s_%d" % (name, i), *lo, *hi, mat))
        if knots and i % knots == knots - 1:
            c = b
            out.append(m.cbox(bone, "%s_n%d" % (name, i), c, (th + P, th + P, th + P), mat))
    return out


def sag_points(p0, p1, sag, step=0.25, q=P):
    """Points d'une corde detendue (parabole) de p0 a p1, flèche `sag`, quantifies a 1/16, pas ~ step."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = float(np.linalg.norm((p1 - p0)[[0, 2]]))
    n = max(2, int(round(L / step)))
    pts = []
    for i in range(n + 1):
        t = i / n
        p = p0 + (p1 - p0) * t
        p[1] -= sag * 4 * t * (1 - t)
        pts.append(np.array([snap(p[0], q), snap(p[1], q), snap(p[2], q)]))
    out = [pts[0]]
    for p in pts[1:]:          # escalier : un troncon horizontal puis un vertical
        prev = out[-1]
        if abs(p[1] - prev[1]) > 1e-6 and (abs(p[0] - prev[0]) > 1e-6 or abs(p[2] - prev[2]) > 1e-6):
            out.append(np.array([p[0], prev[1], p[2]]))
        out.append(p)
    return out


def grass(m, bone, name, pos, h=0.32, w=0.42, rng=None, mat="cut_grass"):
    """Touffe d'herbe : deux plans croises (a 45 deg et 135 deg)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    a = rng.uniform(0, 90)
    out = []
    for i, yaw in enumerate((a + 45, a + 135)):
        R = _ry(yaw)
        c = np.array(pos, float) + np.array([0, h / 2 + 0.004, 0])
        out.append(m.plane(bone, "%s_%d" % (name, i), c, (w, h), mat, R))
    return out


def rubble(m, bone, name, c, s, mat="block_moss"):
    return m.box(bone, name, c[0] - s[0] / 2, 0.0 if c[1] is None else c[1], c[2] - s[2] / 2,
                 c[0] + s[0] / 2, (0.0 if c[1] is None else c[1]) + s[1], c[2] + s[2] / 2, mat)




# ---------------------------------------------------------------- rendu
# ---------------------------------------------------------------- rendu
def _plane_normals(model):
    """Normale voulue (repere de la decoration) des faces des PLANS : celle de la face Blockbench tournee par le cube
    (le chargeur Java l'eclaire ainsi) ; DA.faces_of ne peut pas l'orienter (cube sans epaisseur)."""
    out = {}
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float))
        if s.min() > 1e-6:
            continue
        R = DA.pv.rot_zyx(np.array(e.get("rotation", [0, 0, 0]), float))
        for fname, face in e["faces"].items():
            if face.get("texture") is None:
                continue
            n = R @ np.array(DA.pv.FACES[fname][0], float)
            out[(e["uuid"], fname)] = np.array([-n[0], n[1], -n[2]])
    return out


def quads(model, hide_detail=False):
    """Quads pour le rasteriseur (l'ombrage suit la normale du quad : celle des plans est remise dans le bon sens)."""
    out = []
    pn = _plane_normals(model)
    for f in DA.faces_of(model):
        if hide_detail and "detail" in f["chain"]:
            continue
        c, uv = f["corners"], f["uvs"]
        want = pn.get((f["uuid"], f["fname"]))
        if want is not None:
            n = np.cross(c[1] - c[0], c[3] - c[0])
            if float(np.dot(n, want)) < 0:
                c = c[[0, 3, 2, 1]]
                uv = [uv[0], uv[3], uv[2], uv[1]]
        out.append((c, uv, f["glow"], 0))
    return out


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 22)):
    return DL.render(quads(model), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-28.0, pitch=24.0, dist=None, fov=26.0, cy=None):
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    if cy is not None:
        c[1] = cy
    r = np.linalg.norm(hi - lo) / 2
    d = dist or r / math.tan(math.radians(fov / 2)) * 0.86
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def icon_png(model, tex, path, yaw=-28.0, pitch=24.0):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (96 px) cadre sur la structure (sans les plans de vegetation, qui
    peuvent deborder), fond transparent, chaque pixel = moyenne des sous-pixels couverts, contraste et saturation
    releves, liseré sombre sur le bord de la silhouette (lisible a 16 px)."""
    S, k = 96, 6
    key = (255, 0, 255)
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"])]
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    rad = np.linalg.norm(hi - lo) / 2
    fov = 24.0
    d = rad / math.tan(math.radians(fov / 2)) * 0.92
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    big = np.asarray(render(model, tex, 2 * S, 2 * S, eye=tuple(eye), target=tuple(c), fov=fov, bg=key))
    cov_ = ~np.all(big == key, axis=2)          # recadrage serre sur la silhouette (objets larges et bas)
    js, is_ = np.nonzero(cov_)
    if len(js):
        side = max(js.max() - js.min(), is_.max() - is_.min()) + 6
        cj, ci = (js.max() + js.min()) // 2, (is_.max() + is_.min()) // 2
        j0, i0 = cj - side // 2, ci - side // 2
        pad = np.zeros((4 * S, 4 * S, 3), np.uint8)
        pad[...] = key
        pad[S:3 * S, S:3 * S] = big
        crop = pad[S + j0:S + j0 + side, S + i0:S + i0 + side]
        big = np.asarray(Image.fromarray(crop).resize((S, S), Image.NEAREST))
    else:
        big = np.asarray(Image.fromarray(big).resize((S, S), Image.NEAREST))
    im = big.astype(float)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * k:j * k + k, i * k:i * k + k].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= k * k * 0.3:
                col = blk[cov].mean(0)
                g = col.mean()
                col = g + (col - g) * 1.35                     # saturation
                col = np.clip((col - 70) * 1.25 + 82, 0, 255)  # contraste
                out[j, i, :3] = col.astype(np.uint8)
                out[j, i, 3] = 255
    a_ = out[..., 3] > 0
    edge = a_ & ~(np.roll(a_, 1, 0) & np.roll(a_, -1, 0) & np.roll(a_, 1, 1) & np.roll(a_, -1, 1))
    out[edge, :3] = (out[edge, :3].astype(float) * 0.72).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out



# ---------------------------------------------------------------- audit (methode portes / forge)
# ---------------------------------------------------------------- audit (methode portes / forge)
def _bones(model):
    out = []

    def walk(g, parent):
        out.append((g, parent))
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c, g)
    for g in model["outliner"]:
        walk(g, None)
    return out


def hole_spots(model, tex):
    """Trous parasites (methode de forge_audit.holes) : [(vue, aire, u, v)] ; plans / decoupes et os detail exclus."""
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    out = []
    ppb = FA.PPB
    k = max(1, int(round(ppb / 32)))
    for view, d in FA.VIEW_DIRS.items():
        cov, frame = FA.coverage(faces, tex, d, ppb)
        enc = DA.enclosed(cov)
        thick = FA.erode(enc, k)
        for comp in FA.components(enc):
            area = len(comp) / ppb ** 2
            if area < FA.HOLE_AREA or not thick[comp[:, 0], comp[:, 1]].any():
                j, i = comp.mean(0)
                out.append((view, area, float(frame[0] + i / ppb), float(frame[1] - j / ppb)))
    return out


def plane_problems(model):
    """Contrat des PLANS : un cube d'epaisseur < 1/64 doit avoir exactement une face, perpendiculaire a son axe nul,
    et un nom cut_ / glow_cut_."""
    probs = []
    axes = {"west": 0, "east": 0, "up": 1, "down": 1, "north": 2, "south": 2}
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float)) / 16
        drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
        thin = [k for k in range(3) if s[k] < MIN_GAP - 1e-6]
        if not thin:
            continue
        if len(thin) > 1:
            probs.append("cube degenere: " + e["name"])
            continue
        if len(drawn) != 1 or axes[drawn[0]] != thin[0]:
            probs.append("plan a %d face(s) ou face non perpendiculaire: %s %s" % (len(drawn), e["name"], drawn))
        if not DA.is_cut(e["name"]):
            probs.append("plan sans prefixe cut_: " + e["name"])
    return probs



NOGROW = ("rope", "iron", "steel", "gold", "tip", "tipg", "split", "band", "blade", "blade_edge", "grip")


def _nogrow(b):
    """Cordes, ferrures, pointes, echardes : jamais grossis par fix_holes (ils perdraient leur finesse)."""
    if getattr(b, "nogrow", False):
        return True
    if getattr(b, "grow_ok", False):
        return False
    return any(f is not None and f[1] != "@" and f[0] in NOGROW for f in b.faces.values())


def _grow_max(b):
    """Nombre de grossissements de 1/32 permis : les petites pieces (balustres, barreaux, cales) deux fois, les pieces
    moyennes une fois, les grosses (poteaux, pierres, poutres) jamais (elles perdraient leurs proportions)."""
    s = b.hi - b.lo
    vol = float(np.prod(s))
    if float(s.min()) > 0.22 or vol > 0.06:
        return 0
    return 2 if vol < 0.006 else 1


def hole_report(model, tex):
    """Trous parasites restants et les pieces qui les bordent (aide au reglage des variantes de search)."""
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    for view, area, u, v in hole_spots(model, tex):
        d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
        near = set()
        for f in faces:
            c = f["corners"]
            X, Y = c @ r, c @ up
            if X.min() - 0.02 <= u <= X.max() + 0.02 and Y.min() - 0.02 <= v <= Y.max() + 0.02:
                near.add(f["el"])
        print("     trou %s (%.2f, %.2f) aire %.4f : %s" % (view, u, v, area, sorted(near)))


def _grow_safe(b):
    """Une boite tournee n'est grossie que si elle reste au-dessus du sol."""
    if b.rot is None:
        return True
    return _corners((b.lo + b.hi) / 2, b.hi - b.lo + P, b.rot)[:, 1].min() >= 0.0


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites : on grossit de 1/32 les petites boites alignees statiques qui bordent chaque trou
    (voir _grow_max), puis le resolveur repasse ; une passe qui ne fait pas baisser le nombre de trous est annulee."""
    A = m.atlas
    grown = {}

    def snapshot():
        return [(b, b.lo.copy(), b.hi.copy()) for b in m.boxes]

    def restore(snap):
        for b, lo, hi in snap:
            b.lo, b.hi = lo, hi
        m._cull()

    model = m.to_json(b"")
    spots = hole_spots(model, A.base_ref)
    for it in range(passes):
        if not spots:
            if verbose and it:
                print("  fix_holes: %d passes, %d boites grossies" % (it, len(grown)))
            return it
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        faces = [f for f in DA.faces_of(model) if "detail" not in f["chain"] and not DA.is_cut(f["el"])]
        grow = set()
        for view, area, u, vv in spots:
            d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            near = set()
            for f in faces:
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.03 <= u <= X.max() + 0.03 and Y.min() - 0.03 <= vv <= Y.max() + 0.03:
                    near.add(f["el"])
            boxes = [bx for nm in near for bx in byname.get(nm, ())]
            common = sorted([bx for bx in boxes if bx.plane is None and not bx.anim and not _nogrow(bx)
                             and grown.get(id(bx), 0) < _grow_max(bx) and _grow_safe(bx)],
                            key=lambda bx: float(np.prod(bx.hi - bx.lo)))
            for bx in common[:2]:
                grow.add(id(bx))
        if not grow:
            break
        snap = snapshot()
        for bx in m.boxes:
            if id(bx) in grow:
                bx.lo = bx.lo - P / 2
                bx.hi = bx.hi + P / 2
                if bx.lo[1] < 0 and bx.rot is None:
                    bx.lo[1] = 0.0
        m.resolve(verbose=False)
        model2 = m.to_json(b"")
        spots2 = hole_spots(model2, A.base_ref)
        if verbose:
            print("  fix_holes passe %d: %d -> %d trous, %d boites grossies" % (it + 1, len(spots), len(spots2), len(grow)))
        if len(spots2) >= len(spots):
            restore(snap)
            for bx in m.boxes:          # ces boites ne seront plus essayees
                if id(bx) in grow:
                    grown[id(bx)] = 99
            continue
        for bx in m.boxes:
            if id(bx) in grow:
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        model, spots = model2, spots2
    return passes


def polish(m, verbose=False):
    """Chaine de finition (identique dans search et finish) : resolve, fix_rot, puis fix_holes / fix_rot jusqu'a zero
    trou et zero paire coplanaire (4 tours au plus). Rend le nombre de trous + paires restants."""
    m.resolve(verbose=verbose)
    fix_rot(m, verbose=verbose)
    n = 0
    for _round in range(4):
        fix_holes(m, verbose=verbose)
        fix_rot(m, verbose=False)
        model = m.to_json(b"")
        n = len(hole_spots(model, m.atlas.base_ref)) + len(DA.parallel_pairs(DA.faces_of(model)))
        if not n:
            break
    m.polished = True
    return n


def search(build, variants, verbose=True):
    """Essaie build(**v) pour chaque jeu de parametres v (petits decalages de pieces fines, graine de variation) et
    garde le premier modele qui sort de polish() sans trou parasite ni paire coplanaire (sinon celui qui en a le
    moins). Le modele rendu est deja fini (finish ne le retouche pas) : ce qui a ete mesure est ce qui est exporte.
    Les coincidences de projection entre pieces eloignees (deux baguettes qui se frolent vues de 3/4) ne se
    corrigent pas en grossissant une piece : on deplace un peu la piece."""
    best = None
    for k, v in enumerate(variants):
        m = build(**v)
        n = polish(m)
        if verbose:
            print("  search %d %s: %d trou(s) / paire(s)" % (k, v, n))
        if best is None or n < best[0]:
            best = (n, v, m)
        if n == 0:
            break
    return best[2], best[1]


# ---------------------------------------------------------------- primitives du groupe E (pieux, reperes, sol)
def rot(x=0.0, y=0.0, z=0.0):
    """Matrice Ry(y) @ Rx(x) @ Rz(z) (degres)."""
    return _ry(y) @ _rx(x) @ _rz(z)


def axis_frame(d, up=(0.0, 1.0, 0.0), roll=0.0):
    """Matrice dont l'axe local y suit la direction d (x local horizontal si possible), tournee de roll autour de d."""
    y = np.array(d, float)
    y /= np.linalg.norm(y)
    ref = np.array(up, float) if abs(float(np.dot(y, up))) < 0.95 else np.array([0, 0, 1.0])
    x = np.cross(y, ref)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0, 0])
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    R = np.column_stack([x, y, z])
    return R @ _ry(roll) if roll else R


def _corners(c, s, R):
    c, half = np.array(c, float), np.array(s, float) / 2
    return np.array([c + R @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])


class Frame:
    """Repere local (origine, rotation R) : les pieces d'une structure penchee (tour, croix de l'obstacle, pieu
    incline) sont donnees en coordonnees locales ; R = identite -> boites alignees (resolveur), sinon boites tournees."""

    def __init__(self, m, origin=(0.0, 0.0, 0.0), R=None):
        self.m = m
        self.o = np.array(origin, float)
        self.R = np.eye(3) if R is None else np.array(R, float)

    def pt(self, p):
        return self.o + self.R @ np.array(p, float)

    def dir(self, v):
        return self.R @ np.array(v, float)

    def aligned(self, Rl=None):
        R = self.R if Rl is None else self.R @ Rl
        return np.allclose(R, np.eye(3), atol=1e-9), R

    def cbox(self, bone, name, c, s, mat, Rl=None):
        """Boite de centre local c, tailles s, tournee en plus de Rl (autour de son centre)."""
        al, R = self.aligned(Rl)
        w = self.pt(c)
        if al:
            s = np.array(s, float)
            return self.m.box(bone, name, *(w - s / 2), *(w + s / 2), mat, ground=True)
        return self.m.rbox(bone, name, w, s, mat, R)

    def box(self, bone, name, lo, hi, mat, Rl=None):
        lo, hi = np.array(lo, float), np.array(hi, float)
        return self.cbox(bone, name, (lo + hi) / 2, np.abs(hi - lo), mat, Rl)

    def beam(self, bone, name, a, b, th, mat, roll=0.0, ext=0.0, th2=None):
        """Piece de section th x th2 de a a b (coordonnees locales), prolongee de ext a chaque bout."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        L = float(np.linalg.norm(d))
        Rl = axis_frame(d, roll=roll)
        return self.m.rbox(bone, name, self.pt((a + b) / 2), (th, L + 2 * ext, th2 or th), mat, self.R @ Rl)

    def min_y(self, c, s, Rl=None):
        _al, R = self.aligned(Rl)
        return float(_corners(self.pt(c), s, R)[:, 1].min())


def wood_mat(wood, along="y", end="wood_end", top=None, bottom=None):
    """Faces d'une piece de bois dont les fibres suivent l'axe local `along`."""
    v, h = wood + "_v", wood + "_h"
    if along == "y":
        m = {"+x": v, "-x": v, "+z": v, "-z": v, "+y": end, "-y": end}
    elif along == "x":
        m = {"+z": h, "-z": h, "+y": h, "-y": h, "+x": end, "-x": end}
    else:
        m = {"+x": h, "-x": h, "+y": v, "-y": v, "+z": end, "-z": end}
    if top is not None:
        m["+y"] = top
    if bottom is not None:
        m["-y"] = bottom
    return m


# ---------------------------------------------------------------- POINTES (1.40.1) : geometrie
TIP_FACETS = 4
_T8 = math.tan(math.radians(22.5))


def facets(f, bone, name, y0, w, d, L, n=4, mat=None, up=True, core=None):
    """Pointe taillee a FACETTES dans le repere local f d'un pieu (axe y), du niveau y0 sur la longueur L (vers +y si
    up, sinon vers -y) : n triangles decoupes en alpha (PLANS a une face, normale vers l'exterieur) dont les bases
    sont les cotes du bout du fut (4 : rectangle w x d du pieu equarri ; 8 : octogone regulier inscrit, rondin) et
    qui se rejoignent au sommet sur l'axe. Silhouette a bords droits, sans marche ; les sprites se recouvrent d'un
    demi-texel sur les aretes (aucune fente). mat : sprite (cut_tip4 / cut_tip8 / cut_tipg4 ...). core : noyau plein
    INSCRIT dans la pyramide, invisible : liste de tranches (a, b) en fractions de L (une boite chacune) ; sert a
    garder un volume plein dans la pointe pour l'audit des jours (projection des pieces pleines)."""
    if n == 8:
        if abs(w - d) > 2e-3:
            n = 4
        else:
            w = d = (w + d) / 2
    mat = mat or "cut_tip%d" % n
    hx, hz = w / 2.0, d / 2.0
    if n == 4:
        poly = [(hx, hz), (-hx, hz), (-hx, -hz), (hx, -hz)]
    else:
        a, b = hx, hx * _T8
        poly = [(a, b), (b, a), (-b, a), (-a, b), (-a, -b), (-b, -a), (b, -a), (a, -b)]
    sg = 1.0 if up else -1.0
    apex = np.array([0.0, y0 + sg * L, 0.0])
    out = []
    for k in range(len(poly)):
        p0 = np.array([poly[k][0], y0, poly[k][1]])
        p1 = np.array([poly[(k + 1) % len(poly)][0], y0, poly[(k + 1) % len(poly)][1]])
        mid = (p0 + p1) / 2
        e = float(np.linalg.norm(p1 - p0))
        ex = (p1 - p0) / e
        v = apex - mid
        s = float(np.linalg.norm(v))
        ey = v / s
        nz = np.cross(ex, ey)
        if float(np.dot(nz, np.array([mid[0], 0.0, mid[2]]))) < 0:
            ex, nz = -ex, -nz
        Rl = np.column_stack([ex, ey, nz])
        out.append(f.m.plane(bone, "%s_%d" % (name, k), f.pt(mid + v / 2), (e, s), mat, f.R @ Rl))
    if core:
        cm = "gold" if "gold" in mat else mat[4:].rstrip("0123456789")
        k8 = 0.68 if n == 8 else 0.96            # carre inscrit dans l'octogone / dans le carre de la section
        for k, (a, b) in enumerate(core):
            fr = (1.0 - b) * k8
            ya, yb = y0 + sg * a * L, y0 + sg * b * L
            out.append(f.box(bone, "%s_noyau_%d" % (name, k), (-w * fr / 2, min(ya, yb), -d * fr / 2),
                             (w * fr / 2, max(ya, yb), d * fr / 2), {"all": cm, ("-y" if up else "+y"): None}))
    return out


def tip(f, bone, name, y0, w, d, L, mat="tip", steps=None, up=True, n=None):
    """Pointe taillee (1.40.1) : pyramide a facettes (facets) au lieu des anciens gradins. mat : bois du bout ("tip",
    bois taille clair ; "tipg", blanchi ; "gold", fleuron) -> sprite cut_<mat><n> ; n = 4 (equarri) ou 8 (rondin).
    steps : ignore (compatibilite des anciens appels)."""
    n = n or TIP_FACETS
    spr = {"gold": "cut_goldtip"}.get(mat, "cut_" + mat)
    if n == 8 and spr + "8" not in MATERIALS:
        n = 4
    return facets(f, bone, name, y0, w, d, L, n=n, mat="%s%d" % (spr, n), up=up)


def octo(f, bone, name, y0, y1, r, mat, rl=0.0, tilt=0.0):
    """Prisme OCTOGONAL regulier d'apotheme r (repere local f, axe y) de y0 a y1 : quatre boites (deux alignees, deux
    tournees de 45 deg) dont l'union est l'octogone. Faces du haut / du bas : celles des deux boites alignees,
    etagees de 1/60 (jamais deux faces coplanaires) ; les boites a 45 deg n'en ont pas (petits coins sans couvercle)."""
    out = []
    a, b = r, r * _T8
    st = 1.0 / 60
    for k, (yaw, sx, sz) in enumerate(((0.0, a, b), (0.0, b, a), (45.0, a, b), (45.0, b, a))):
        lo, hi = (y0 + st * k, y1 - st * k) if k < 2 else (y0, y1)
        faces = mat if k < 2 else {"all": mat, "+y": None, "-y": None}
        out.append(f.cbox(bone, "%s_%d" % (name, k), (0.0, (lo + hi) / 2, 0.0), (2 * sx, hi - lo, 2 * sz), faces,
                          _rx(tilt) @ _ry(yaw + rl)))
    return out


def spearhead(f, bone, name, y0, L, W, th, sock=0.11, rim=False, lash=0.07, lash_mat="lash", mat="cut_head",
              roll=0.0, sock_mat="socket", plane_roll=0.0, tilt=0.0):
    """Fer metallique sur une hampe de section th (repere local f, axe y ; le fut s'arrete sous y0) : douille d'acier
    OCTOGONALE 3D (octo) de y0 - sock a y0 a liseré sombre peint, bague en relief en plus si rim, ligature
    (corde / cuir) sur la hampe sous la douille, fer en DEUX PLANS croises a 90 deg decoupes en alpha (sprite cut_head :
    feuille de laurier acérée, nervure claire, trois tons d'acier, liseré sombre) de y0 - sock / 3 a y0 + L, large W,
    tournes en plus de plane_roll autour de l'axe (jamais paralleles aux faces de la douille). tilt : douille et
    ligature inclinees de +-tilt deg (fleches paralleles voisines : signes alternes, leurs bouts ne sont jamais
    coplanaires d'une fleche a l'autre ; 3 deg = moins d'un vingtieme de pixel au bord)."""
    out = []
    r = th / 2 + 0.024
    out += octo(f, bone, name + "_douille", y0 - sock, y0, r, sock_mat, roll, tilt)
    if rim:
        out += octo(f, bone, name + "_lisere", y0 - sock * 0.62, y0 - sock * 0.62 + 0.034, r + 0.018, sock_mat, roll)
    if lash:
        yl = y0 - sock - 0.022
        out.append(f.cbox(bone, name + "_ligature", (0.0, yl - lash / 2, 0.0), (th + 0.036, lash, th + 0.036), lash_mat,
                          _rx(tilt) @ _ry(roll)))
    yb = y0 - sock / 3
    c = f.pt((0.0, (yb + y0 + L) / 2, 0.0))
    for k, a in enumerate((0.0, 90.0)):
        out.append(f.m.plane(bone, "%s_fer_%d" % (name, k), c, (W, y0 + L - yb), mat, f.R @ _ry(roll + plane_roll + a)))
    return out


def fletching(f, bone, name, y0, fl, fw, roll=45.0, mat="cut_feather", nock=True, th=0.075, tail=0.0, nock_len=0.05,
              nock_roll=45.0):
    """Empennage : deux PLANS croises a 90 deg (sprite cut_feather : plumes a encoches, haut vers la pointe) de y0 a
    y0 + fl (repere local f, axe y, le talon de la fleche en y = tail) ; encoche (nock) : petite boite tournee de 45 deg
    qui prolonge la hampe au-dela du talon (fente sombre), a nock_roll (45 deg) des faces de la hampe. Si la
    fleche est retournee (talon en haut), passer fl < 0."""
    out = []
    up = fl > 0
    a, b = (y0, y0 + fl) if up else (y0 + fl, y0)
    c = f.pt((0.0, (a + b) / 2, 0.0))
    Rf = _rx(180.0) if not up else np.eye(3)
    for k, rl in enumerate((roll, roll + 90.0)):
        out.append(f.m.plane(bone, "%s_plume_%d" % (name, k), c, (fw, abs(fl)), mat, f.R @ _ry(rl) @ Rf))
    if nock:
        s = th * 0.8
        sg = -1.0 if up else 1.0
        yc = tail + sg * (nock_len / 2 - 0.012)
        faces = {"all": "nock", ("+y" if up else "-y"): None}
        out.append(f.cbox(bone, name + "_encoche", (0.0, yc, 0.0), (s, nock_len, s), faces, _ry(nock_roll)))
    return out


def splinters(f, bone, name, y0, w, d, rng, n=5, hmax=0.34, wood="wood"):
    """Bout casse : echardes claires de hauteurs inegales dressees sur le pourtour de la cassure (deux gradins
    chacune : base, pointe fine), repere local du pieu (axe y)."""
    out = []
    spots = [(-1, -1), (1, -1), (1, 1), (-1, 1), (0, 1), (-1, 0), (1, 0), (0, -1)]
    rng.shuffle(spots)
    for k, (sx, sz) in enumerate(spots[:n]):
        H = rng.uniform(0.35, 1.0) * hmax
        bw = w * rng.uniform(0.22, 0.32)
        bd = d * rng.uniform(0.22, 0.32)
        cx = sx * (w / 2 - bw / 2 - 0.022) if sx else rng.uniform(-0.05, 0.05)
        cz = sz * (d / 2 - bd / 2 - 0.022) if sz else rng.uniform(-0.05, 0.05)
        outer = {}
        if sx:
            outer["+x" if sx > 0 else "-x"] = wood + "_v"
        if sz:
            outer["+z" if sz > 0 else "-z"] = wood + "_v"
        faces = dict({"all": "split", "-y": None}, **outer)
        h1 = H * 0.6
        out.append(f.box(bone, "%s_%d" % (name, k), (cx - bw / 2, y0 - 0.03, cz - bd / 2), (cx + bw / 2, y0 + h1, cz + bd / 2), faces))
        tw, td = min(bw * 0.5, bw - 0.04), min(bd * 0.5, bd - 0.04)     # pointe centree, faces a >= 1/50 du pied
        if tw < MIN_TH or td < MIN_TH:
            continue
        out.append(f.box(bone, "%s_%dp" % (name, k), (cx - tw / 2, y0 + h1 - 0.03, cz - td / 2), (cx + tw / 2, y0 + H, cz + td / 2),
                         {"all": "split", "-y": None}))
    return out


def stake(m, bone, name, base, h, w, top="point", yaw=0.0, lean=(0.0, 0.0), d=None, wood="wood", tip_mat="tip",
          tip_len=None, rng=None, R=None, shards=5, shard_h=0.3, y_base=None, bottom=None, shard_bone=None,
          n_facets=None):
    """Pieu de section w x d plante en base = (x, z), de longueur h (pointe comprise), tourne de yaw autour de son axe
    puis penche de lean = (ax, az) degres (ax > 0 : vers l'avant +z ; az > 0 : vers -x), ou oriente par R.
    top : "point" (pointe taillee a facettes, voir facets ; n_facets = 4 equarri ou 8 rondin), "broken" (cassure : bout eclate et echardes claires),
    "flat" (bout scie). Le pied est souleve juste ce qu'il faut pour ne jamais passer sous le sol (y >= 0) ; bottom :
    materiau du bout inferieur s'il se voit (poutre couchee en biais), sinon pas de face.
    Rend (Frame du pieu, hauteur locale du fut)."""
    d = d or w
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    if R is None:
        R = _rx(lean[0]) @ _rz(lean[1]) @ _ry(yaw)
    tl = tip_len if tip_len is not None else 1.6 * max(w, d)
    hs = h - (tl if top == "point" else (shard_h * 0.6 if top == "broken" else 0.0))
    f = Frame(m, (base[0], 0.0, base[1]), R)
    if y_base is None:
        lift = -f.min_y((0, hs / 2, 0), (w, hs, d)) + 0.004
    else:
        lift = y_base
    f.o[1] = lift
    end = {"point": tip_mat, "broken": "split_top", "flat": "wood_end"}[top]
    shaft = f.box(bone, name, (-w / 2, 0.0, -d / 2), (w / 2, hs, d / 2), wood_mat(wood, "y", end=end, bottom=None))
    shaft.faces["-y"] = None if bottom is None else (bottom, "stretch" if MATERIALS[bottom][0] < T else "tile")
    if top == "point":
        tip(f, bone, name + "_pointe", hs, w, d, tl, tip_mat, n=n_facets)
    elif top == "broken":
        splinters(f, shard_bone or bone, name + "_eclat", hs, w, d, rng, n=shards, hmax=shard_h, wood=wood)
    return f, hs


def lash(m, bone, name, c, s, R=None):
    """Ligature de corde (boite de corde autour d'un assemblage), alignee ou tournee de R."""
    if R is None:
        return m.cbox(bone, name, c, s, "rope")
    return m.rbox(bone, name, c, s, "rope", R)


def patch(m, bone, name, c, sx, sz, y=0.02, mat="cut_patch_moss", yaw=0.0):
    """Plaque de sol irreguliere (PLAN horizontal a une face, contour dechiquete)."""
    return m.plane(bone, name, (c[0], y, c[1]), (sx, sz), mat, _ry(yaw), key="+y")


def rock(m, bone, name, c, s, yaw=0.0, mat="cobble"):
    """Caillou pose au sol (boite, tournee autour de y si yaw) ; pas de face du dessous."""
    x, z = c
    if abs(yaw) < 1e-6:
        return m.box(bone, name, x - s[0] / 2, 0.0, z - s[2] / 2, x + s[0] / 2, s[1], z + s[2] / 2, mat)
    return m.rbox(bone, name, (x, s[1] / 2, z), s, {"all": mat, "-y": None}, _ry(yaw))


def tuft(m, bone, name, pos, h=0.32, w=0.42, rng=None, tall=False):
    return grass(m, bone, name, pos, h, w, rng, "cut_grass_tall" if tall else "cut_grass")


# ---------------------------------------------------------------- audit (methode portes / forge), par atlas
def audit(model, texs, required=(), verbose=True, max_cubes=400, colors=COLORS):
    """texs = {couleur: tableau RGBA}. Geometrie (faces coplanaires, cubes fins, contrat) une fois ; texels alpha,
    faces pleines sur texels transparents et trous parasites pour CHAQUE atlas de `colors`. rep["defects"] == 0."""
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    cop = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    rep = dict(coplanar=cop, per={})
    tex_def = 0
    for c in colors:
        tex = np.asarray(texs[c])
        alpha = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        atex = int(((a != 0) & (a != 255)).sum())
        holes = hole_spots(model, tex)
        rep["per"][c] = dict(alpha=alpha, alpha_texels=atex, holes=holes)
        tex_def += len(alpha) + atex + len(holes)
    rep["thin"] = DA.thin_cubes(model)
    probs = plane_problems(model)
    elements = {e["uuid"]: e for e in model["elements"]}
    names = set()
    for g, parent in _bones(model):
        n = g["name"]
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        sub = [c for c in g["children"] if isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or sub:
                probs.append("os fx non vide: " + n)
            if n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
        for pre, need_glow in ANIM.items():
            if n.startswith(pre):
                if not cubes:
                    probs.append("os anime sans cube: " + n)
                if need_glow and not any(e["name"].startswith("glow") for e in cubes):
                    probs.append("os %s sans cube glow: %s" % (pre, n))
        if n.startswith("only_"):
            probs.append("os only_ interdit: " + n)
    for r in required:
        if r not in names:
            probs.append("os requis absent: " + r)
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d > %d" % (len(model["elements"]), max_cubes))
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        probs.append("sous le sol: y=%.3f" % lo[1])
    if np.any(hi - lo > 9.0):
        probs.append("trop grand")
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["planes"] = sum(1 for e in model["elements"] if DA.is_cut(e["name"]))
    rep["defects"] = len(cop) + tex_def + len(rep["thin"]) + len(probs)
    if verbose:
        print("  AUDIT %s: coplanaires=%d fins=%d" % (model["name"], len(cop), len(rep["thin"])))
        for p in cop[:10]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for c in colors:
            pc = rep["per"][c]
            print("  AUDIT %s [%s]: alpha=%d texels_alpha=%d trous=%d" % (model["name"], c, len(pc["alpha"]),
                                                                          pc["alpha_texels"], len(pc["holes"])))
            for p in pc["alpha"][:4]:
                print("     alpha %s" % (p,))
            for h in pc["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d, max %d) contrat=%s" % (model["name"], rep["cubes"], rep["planes"],
                                                                     max_cubes, probs))
        print("  AUDIT %s DEFAUTS = %d (atlas audites : %s)" % (model["name"], rep["defects"], ", ".join(colors)))
    return rep


# ---------------------------------------------------------------- planche de comparaison
def zcam(model, yaw, pitch, z=0.8):
    """Camera de cam() rapprochee (le modele remplit la vignette de la planche)."""
    cm = cam(model, yaw, pitch)
    t, e = np.array(cm["target"]), np.array(cm["eye"])
    cm["eye"] = tuple(t + (e - t) * z)
    return cm


def board(model, name, variant, yaw=-28.0, pitch=24.0, label="", zoom=0.8):
    """<scratchpad>/out140/<nom>_cmp.png : la case de reference a cote du rendu 3/4 (cadrage de la case) ; pour un
    objet a variantes, les 6 couleurs ; sinon d'autres vues (face, 3/4 droite, dos, dessus)."""
    A = atlas()
    W, H = 460, 320
    ref = Image.open(os.path.join(REFDIR, "siege_%02d.png" % REF_CELL[name])).convert("RGB")
    rs = min(W / ref.width, H / ref.height)
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    cm = zcam(model, yaw, pitch, zoom)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    sfront = max((hi[0] - lo[0]) * H / W, hi[1] - lo[1]) / 1.5 * 1.08
    stop = max((hi[0] - lo[0]) * H / W, hi[2] - lo[2]) / 1.5 * 1.08
    sside = max((hi[2] - lo[2]) * H / W, hi[1] - lo[1]) / 1.5 * 1.08
    R = A.arr["rouge"]
    row1 = [("reference (case %d)" % REF_CELL[name], ref), ("rendu 3/4 (rouge)", render(model, R, W, H, **cm)),
            ("face ortho", render(model, R, W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=sfront))]
    if variant:
        row2 = [(col, render(model, A.arr[col], W, H, **cm)) for col in ("bleu", "vert", "beige")]
        row3 = [(col, render(model, A.arr[col], W, H, **cm)) for col in ("noir", "blanc")]
        row3.append(("3/4 dos (rouge)", render(model, R, W, H, **zcam(model, 150, 22, zoom))))
    else:
        row2 = [("3/4 droite", render(model, R, W, H, **zcam(model, 35, 24, zoom))),
                ("3/4 dos", render(model, R, W, H, **zcam(model, 150, 22, zoom))),
                ("dessus", render(model, R, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=stop))]
        row3 = [("profil gauche", render(model, R, W, H, eye=(c[0] - 40, c[1], c[2]), target=tuple(c), ortho=sside)),
                ("3/4 proche", render(model, R, W, H, **cam(model, yaw, 12, fov=34))),
                ("3/4 gauche haut", render(model, R, W, H, **cam(model, -60, 38)))]
    rows = [row1, row2, row3]
    sh = Image.new("RGB", (3 * (W + 8) + 8, len(rows) * (H + 24) + 30), (16, 14, 12))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    y = 26
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (W + 8) + (W - im.width) // 2, y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 24
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light=0, variant=False, required=(), yaw=-28.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", max_cubes=400, zoom=0.8):
    """resolve + fix_rot + fix_holes, export (.bbmodel + copie blockbench/), atlas (6 couleurs), descripteur(s),
    icone(s), audit, planche. variant : 6 descripteurs / icones bataille_<cle>_<couleur>, sinon un seul."""
    if not getattr(m, "polished", False):
        polish(m, verbose=verbose)
    A = m.atlas
    hole_report(m.to_json(b""), A.base_ref)
    pngs = A.save() if write else {"rouge": b""}
    model = m.to_json(pngs["rouge"])
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name), os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                if "resources" in p:
                    json.dump(model, f, separators=(",", ":"))
                else:
                    json.dump(model, f, indent=1)
    faces = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    iy = yaw if icon_yaw is None else icon_yaw
    ip = (pitch + 8) if icon_pitch is None else icon_pitch
    if write:
        for col in (COLORS if variant else ("rouge",)):
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/bataille_k_%s.png" % col,
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if variant:
                data["variant"] = col
            if m.ladders:
                data["ladders"] = [[round(float(x), 3) for x in b] for b in m.ladders]
            key = "%s_%s" % (m.name, col) if variant else m.name
            p = os.path.join(ASSETS, "bataille/%s.json" % key)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[col], os.path.join(ASSETS, "textures/item/%s.png" % key), iy, ip)
    print("%s: %d cubes, etendue %s, %d colliders, %d echelles, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], len(m.colliders), len(m.ladders), light))
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes, colors=COLORS if variant else ("rouge",))
    board(model, m.name, variant, yaw=yaw, pitch=pitch, zoom=zoom,
          label=label or ("audit: %d defaut(s), %d cubes (max %d)" % (rep["defects"], rep["cubes"], max_cubes)))
    return model, rep



# ---------------------------------------------------------------- primitives du groupe K (boulets, tonneaux, caisses,
# grandes fleches, frettes, epee, drapeau en chaine)
# boites d'un boulet (demi-tailles x, y, z en fractions du rayon) : trois dalles croisees (une par axe) et un noyau ;
# aucune demi-taille commune a deux boites sur un meme axe (aucune face coplanaire)
BALL_BOXES = ((1.0, 0.64, 0.58), (0.58, 1.0, 0.64), (0.64, 0.58, 1.0), (0.73, 0.74, 0.75))


def ball(m, bone, name, c, r, yaw=0.0):
    """Boulet de pierre arrondi (centre c, rayon r), voxel en gradins : trois dalles croisees (une par axe, chacune
    pleine dans sa direction et etroite dans les deux autres) et un noyau a coins abattus, de sorte que chaque vue montre
    un disque en marches ; faces ombrees comme une sphere (dessus clair a reflet, flancs en degrade clair -> sombre,
    bouts en disque, dessous sombre). yaw : tourne le boulet autour de la verticale."""
    x, y, z = c
    R = None if abs(yaw) < 1e-6 else _ry(yaw)
    out = []
    for k, (hx, hy, hz) in enumerate(BALL_BOXES):
        if k == 0:
            faces = {"+x": "ball_4", "-x": "ball_4", "+z": "ball_2", "-z": "ball_2"}
        elif k == 1:
            faces = {"+x": "ball_1", "-x": "ball_1", "+z": "ball_1", "-z": "ball_1"}
        elif k == 2:
            faces = {"+x": "ball_2", "-x": "ball_2", "+z": "ball_4", "-z": "ball_4"}
        else:
            faces = {"all": "ball_1"}
        faces.update({"+y": "ball_3", "-y": "ball_0"})
        s_ = (2 * hx * r, 2 * hy * r, 2 * hz * r)
        nm = "%s_%d" % (name, k)
        if R is None:
            out.append(m.box(bone, nm, x - s_[0] / 2, y - s_[1] / 2, z - s_[2] / 2, x + s_[0] / 2, y + s_[1] / 2,
                             z + s_[2] / 2, faces))
        else:
            out.append(m.rbox(bone, nm, (x, y, z), s_, faces, R))
    return out


def barrel(m, bone, name, c, h, R, lid=True, hoops=(0.17, 0.72), hoop_th=2 * P):
    """Tonneau debout (base au centre c = (x, y, z)), de batlib_c : prisme octogonal de 3 boites (douelles cerclees
    etirees sur chaque face), fond en planches ; cerclages de fer rivetes en relief (anneaux de 3 boites)."""
    x, y, z = c
    out = []
    for i, (hx, hz, dy) in enumerate(((R, R * 0.5, -P / 2), (R * 0.5, R, -P), (R * 0.84, R * 0.84, 0.0))):
        top = ("barrel_top" if lid else "dark") if i == 2 else "wood_end"
        out.append(m.box(bone, "%s_%d" % (name, i), x - hx, y, z - hz, x + hx, y + h + dy, z + hz,
                         {"all": "barrel_side", "+y": top, "-y": "wood_end"}))
    o = P / 2
    for k, fr in enumerate(hoops):
        yb = y + h * fr
        for i, (hx, hz) in enumerate(((R, R * 0.5), (R * 0.5, R), (R * 0.84, R * 0.84))):
            out.append(m.box(bone, "%s_cercle_%d%d" % (name, k, i), x - hx - o, yb + i * P / 3, z - hz - o,
                             x + hx + o, yb + hoop_th + i * P / 3, z + hz + o, {"all": "band", "+y": "iron", "-y": "iron"}))
    return out


def crate(m, bone, name, lo, hi, lid=True, corners=True, top=None):
    """Caisse de planches (flancs encadres, dessus en planches ou ouvert : fond sombre), coins de fer en equerre sur
    les quatre aretes verticales du haut."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    out = [m.box(bone, name, x0, y0, z0, x1, y1, z1, {"all": "crate_side", "+y": top or ("crate_top" if lid else "dark")})]
    if corners:
        o, s, hh = P / 2, 0.11, 0.13
        for k, (cx, cz) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
            sx = 1 if cx == x0 else -1
            sz = 1 if cz == z0 else -1
            a = (cx - o * sx, cx + s * sx)
            b = (cz - o * sz, cz + s * sz)
            out.append(m.box(bone, "%s_coin_%d" % (name, k), min(a), y1 - hh, min(b), max(a), y1 + P / 4, max(b), "iron"))
    return out


def bolt(m, bone, name, a, b, th=0.075, head=0.34, hw=0.17, fl=0.36, fw=0.2, roll=0.0, nock=True, feather="cut_feather", **kw):
    """Grande fleche (carreau de baliste) du talon a a la pointe b (1.40.1) : hampe de bois clair, ligature de cuir,
    douille d'acier OCTOGONALE a liseré sombre, fer en deux PLANS croises decoupes (feuille de laurier acérée, acier
    clair et brillant, nervure blanche, liseré sombre), empennage de deux plans croises a encoches pres du talon,
    encoche (nock) au bout. La longueur totale (talon -> pointe) ne change pas. Rend (repere, longueur)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    R = axis_frame(d, roll=roll)
    f = Frame(m, a, R)
    bolt_parts(f, bone, name, L, th=th, head=head, hw=hw, fl=fl, fw=fw, nock=nock, feather=feather, **kw)
    return f, L


def bolt_parts(f, bone, name, L, th=0.075, head=0.34, hw=0.17, fl=0.36, fw=0.2, nock=True, feather="cut_feather",
               sock=0.11, lash=0.07, turn=0.0, tilt=0.0):
    """Pieces de la grande fleche dans son repere f (talon en y = 0, pointe en y = L) : voir bolt. sock / lash :
    longueurs de la douille et de la ligature ; turn : rotation propre du fer, de la douille, de la ligature, de
    l'empennage et de l'encoche autour de l'axe (fleches paralleles voisines : 9 deg de plus a chacune, jamais deux
    faces coplanaires d'une fleche a l'autre)."""
    ys = L - head
    s0 = 0.04 if nock else 0.0
    f.box(bone, name, (-th / 2, s0, -th / 2), (th / 2, ys - 0.45 * sock, th / 2),
          {"all": "plank_v", "+y": "wood_end", "-y": "wood_end"})
    spearhead(f, bone, name, ys, head, hw, th, sock=sock, lash=lash, roll=22.5 + turn, plane_roll=-10.5, tilt=tilt)
    fletching(f, bone, name, 0.09, fl, fw, roll=45.0 + turn, mat=feather, nock=nock, th=th, tail=s0,
              nock_roll=45.0 + turn)


def band(f, bone, name, y0, y1, w, d, out=0.022, mat="band"):
    """Frette de fer rivetee autour d'un pieu (repere local du pieu, axe y), un peu plus large que le fut."""
    return f.box(bone, name, (-w / 2 - out, y0, -d / 2 - out), (w / 2 + out, y1, d / 2 + out),
                 {"all": mat, "+y": "iron", "-y": "iron"})


def sword(m, bone, name, base, R, blade=0.9, W=0.15, Th=0.06):
    """Epee plantee (de batlib_d) : lame d'acier a deux pans qui part de base (le pied, cache dans les pierres), garde
    doree a quillons evases, fusee de cuir, bague et pommeau dores. Repere tourne R. Toutes les demi-tailles different
    d'au moins 1/50 d'une piece a l'autre (aucune face coplanaire). Rend le repere."""
    f = Frame(m, base, R)
    L = blade
    f.box(bone, name + "_lame", (-W / 2, 0.0, -Th / 2), (W / 2, L + 0.05, Th / 2),
          {"+z": "blade", "-z": "blade", "+x": "blade_edge", "-x": "blade_edge", "+y": "gold", "-y": "blade_edge"})
    f.box(bone, name + "_garde", (-0.1, L, -0.07), (0.1, L + 0.1, 0.07), "gold")
    for s in (-1, 1):
        f.box(bone, "%s_quillon_%d" % (name, s > 0), (min(s * 0.05, s * 0.2), L + 0.02, -0.048),
              (max(s * 0.05, s * 0.2), L + 0.08, 0.048), "gold")
        f.box(bone, "%s_quillon_bout_%d" % (name, s > 0), (min(s * 0.17, s * 0.25), L - 0.02, -0.07),
              (max(s * 0.17, s * 0.25), L + 0.125, 0.07), "gold")
    f.box(bone, name + "_fusee", (-0.04, L + 0.09, -0.04), (0.04, L + 0.33, 0.04), {"all": "grip", "+y": None, "-y": None})
    f.box(bone, name + "_bague", (-0.06, L + 0.3, -0.06), (0.06, L + 0.35, 0.06), "gold")
    f.box(bone, name + "_pommeau", (-0.08, L + 0.33, -0.08), (0.08, L + 0.47, 0.08), "gold")
    f.cbox(bone, name + "_pommeau_pans", (0, L + 0.4, 0), (0.12, 0.12, 0.05), "gold", _rz(45.0))
    return f


def flag(m, parent, name, attach, width, height, lanes=4, pleat=11.0, lean=6.0, mat="cut_flag", ext=0.0, droop=0.0):
    """Grand drapeau qui flotte vers +x depuis la hampe (coin haut du guindant en attach = (x, y, z)) : `lanes` lanes
    verticales (PLANS decoupes dans le sprite, zigzag de +-pleat degres autour de la verticale : le vent creuse la
    toile), penchees de `lean` degres comme la hampe (guindant le long de la hampe, bord haut qui retombe vers le bout
    libre ; droop : chaque lane retombe de droop degres de plus que la precedente, le bas de ses coutures passe sous
    la lane voisine, jamais de jour). Chaque lane est dans un os wave_<k> ENFANT du precedent (chaine), pivot au haut
    de sa couture gauche : le bout libre cumule les battements de toute la chaine, il bat fort. Rend la liste des os."""
    U, V0, rw, rh = m.atlas.regions[mat]
    wl = width / lanes
    seam = np.array(attach, float)
    bone = parent
    bones = []
    for k in range(lanes):
        a = pleat if k % 2 == 0 else -pleat
        R = _rz(-(lean + droop * k)) @ _ry(a)
        Lk = wl / math.cos(math.radians(a))
        ex = R @ np.array([1.0, 0, 0])
        ey = R @ np.array([0, 1.0, 0])
        bone = m.bone("wave_%d" % k, parent=bone, pivot=tuple(seam))
        bones.append(bone)
        c = seam + ex * (Lk / 2) - ey * (height / 2)
        sub = ((U + rw * k / lanes, V0, rw / lanes, rh), "@")
        m.plane(bone, "%s_%d" % (name, k), c, (Lk + ext, height), sub, R)
        seam = seam + ex * Lk
    return bones


def palisade(m, bone, name, stakes, bands=((0.5, 0.62), (1.55, 1.67)), rng=None, back=(-0.16, -0.1), tip_len=0.56,
             collide=True):
    """Rangee de pieux tailles (palissade de camp, case 15) : stakes = [(x, h, w, ax, az, yaw, bois, z)] ; chaque pieu
    est un fut de bois (fibres en long) a pointe claire a 8 facettes (rondin), ceint de frettes de fer rivetees aux hauteurs
    `bands` ; des planches sombres bouchent les jours entre les pieux (on voit du bois dans l'ombre, pas le vide).
    Rend [(repere, hauteur du fut, x, w)]."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    frames = []
    for i, (x, h, w, ax, az, yaw, wood, z) in enumerate(stakes):
        f, hs = stake(m, bone, "%s_%d" % (name, i), (x, z), h, w, top="point", yaw=yaw, lean=(ax, az), wood=wood,
                      tip_len=tip_len, rng=rng, n_facets=8 if wood.endswith("log") else 4)
        for k, (y0, y1) in enumerate(bands):
            if y1 < hs - 0.05:
                band(f, bone, "%s_%d_frette_%d" % (name, i, k), y0 + 0.012 * (i % 3), y1 + 0.012 * (i % 3), w, w)
        frames.append((f, hs, x, w))
        if collide:
            cs = _corners(f.pt((0, hs / 2, 0)), (w, hs, w), f.R)
            lo, hi = cs.min(0), cs.max(0)
            m.collide((lo[0], 0.0, lo[2], hi[0], hi[1], hi[2]))
    for i in range(len(frames) - 1):
        xa = frames[i][2] + frames[i][3] / 2
        xb = frames[i + 1][2] - frames[i + 1][3] / 2
        top = min(frames[i][1], frames[i + 1][1]) - 0.02
        if xb - xa > -0.02:
            m.box(bone, "%s_fond_%d" % (name, i), xa - 0.05, 0.0, back[0], xb + 0.05, top, back[1],
                  {"all": "dwood_v", "+y": "wood_end"})
    return frames


def stone_pile(m, bone, name, pts, rng, mat=("block", "block", "block_moss")):
    """Pierres taillees claires eboulees au pied d'un ouvrage : pts = [(x, z, sx, sy, sz, yaw)] ; une pierre posee sur
    une autre si sy est donne avec y (tuple de 7)."""
    out = []
    for k, p in enumerate(pts):
        x, z, sx, sy, sz, yaw = p[:6]
        y = p[6] if len(p) > 6 else 0.0
        mm = mat[k % len(mat)]
        faces = {"all": mm, "-y": None if y <= 1e-6 else mm}
        if abs(yaw) < 1e-6:
            out.append(m.box(bone, "%s_%d" % (name, k), x - sx / 2, y, z - sz / 2, x + sx / 2, y + sy, z + sz / 2, faces))
        else:
            out.append(m.rbox(bone, "%s_%d" % (name, k), (x, y + sy / 2, z), (sx, sy, sz), faces, _ry(yaw)))
    return out


def banner_bar(m, bone, name, x0, x1, y, z, th=0.09, brackets=(), zb=0.0):
    """Barre de banniere (bois, le long de x) a embouts dores et bagues dorees, tenue par des pattes de fer qui
    viennent des pieux (brackets : x des pattes ; zb : face avant des pieux)."""
    beam(m, bone, name, x0, y - th / 2, z - th / 2, x1, y + th / 2, z + th / 2, wood="wood")
    for k, (a, b) in enumerate(((x0 - 0.035, x0 + 0.07), (x1 - 0.07, x1 + 0.035))):
        m.box(bone, "%s_embout_%d" % (name, k), a, y - th / 2 - 0.02, z - th / 2 - 0.02, b, y + th / 2 + 0.02,
              z + th / 2 + 0.02, "gold")
    for k, xb in enumerate(brackets):
        m.box(bone, "%s_patte_%d" % (name, k), xb - 0.035, y - 0.03, zb - 0.02, xb + 0.035, y + 0.03, z - th / 2 + 0.01,
              "iron")
        m.box(bone, "%s_bague_%d" % (name, k), xb - 0.05, y - th / 2 - 0.012, z - th / 2 - 0.012, xb + 0.05,
              y + th / 2 + 0.012, z + th / 2 + 0.012, "gold")



GENERATORS = ("stock_projectiles", "obstacles_siege", "palissade_camp", "drapeau_victoire", "tas_boulets",
              "panneau_palissade", "pieu_defense")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    for w in which:
        mod = importlib.import_module("generate_bataille_" + w)
        _model, rep = mod.main()
        total += rep["defects"]
    print("GROUPE K (bataille, serie 2) : DEFAUTS TOTAUX = %d" % total)
