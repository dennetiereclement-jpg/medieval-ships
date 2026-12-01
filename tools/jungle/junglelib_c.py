"""Bibliotheque du GROUPE C des decorations de jungle (1.37.0) : structures et objets.

    jungle_pont_corde, jungle_bannieres_rituelles, jungle_lanternes_suspendues, jungle_paniers_tresses,
    jungle_plateforme_observation, jungle_bassin_ancien
    (generateurs tools/jungle/generate_jungle_<cle>.py ; tout le groupe : python3 tools/jungle/junglelib_c.py all)

Copie adaptee de tools/necro/necrolib_c.py (1.36) : UNE seule variante (palette naturelle de jungle relevee sur
scratchpad/ref137/jungle.png), un seul atlas textures/entity/jungle_c.png (512 x 512).

    import junglelib_c as jc
    m = jc.Model("jungle_bassin_ancien")            # os racine, os "detail" (masque au loin)
    m.box(m.root, "pierre", x0, y0, z0, x1, y1, z1, "block_moss")    # boite alignee, coordonnees en BLOCS
    m.rbox(bone, "tige", centre, tailles, "wood_v", R)                # boite tournee (matrice 3x3) autour de son centre
    m.plane(bone, "fougere", centre, (w, h), "cut_fern_a", R)         # PLAN : cube d'epaisseur 0, UNE seule face (+z local)
    s = m.bone("sway_0", pivot=(x, y, z))           # os anime (contrat 1.37 : sway_ wave_ wavez_ flicker_ bob_ float_ ...)
    m.fx("fx_flame_0", (x, y, z))                   # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1)) ; m.ladder((x0, y0, z0, x1, y1, z1))
    m, v = jc.search(build, variantes)              # petits decalages de pieces fines jusqu'a zero trou parasite
    jc.finish(m, light=12)                          # resolve + fix_rot + fix_holes + export + descripteur + icone
                                                    # + audit + planche (scratchpad/out137/c_<cle>.png)

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Materiaux "tuile" (64 px) plaques a 16 px par bloc sur les coordonnees du monde ;
materiaux "image" (< 64 px) etires sur chaque face (pierres taillees, lueurs, fruits) ; SPRITES DECOUPES (nom cut_*)
a texels alpha 0 / 255 etires sur un PLAN (fougeres, herbes, lianes, tissus, toile, nenuphars).

PLANS : un plan est un cube d'epaisseur 0 avec UNE SEULE face (le chargeur BbModel la dessine des deux cotes : face
sans face opposee = twoSided). Son nom commence par cut_ (ou glow_cut_) : ses texels transparents sont permis. Le
resolveur deplace un plan EN BLOC (jamais d'epaisseur) ; l'audit l'accepte (epaisseur 0 -> exactement une face,
perpendiculaire a l'axe nul) et l'ecarte des rendus de trous (une decoupe n'est pas un trou parasite).

QUALITE (audit() ci-dessous, ZERO defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux
sens, boites tournees et plans compris), cubes < 1/64 (sauf plans a une face), texels alpha hors {0, 255}, faces
pleines (nom non cut_) sur texels non opaques, trous parasites (methode tools/forge/forge_audit.py), contrat (os fx_*
vides et de type connu, os animes non vides, flicker_/pulse_ = cubes glow*, <= 400 cubes, bornes, plans).
"""
import base64
import json
import math
import os
import random
import sys
import uuid as _uuid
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
OUT = os.path.join(SCRATCH, "out137")
REFDIR = os.path.join(SCRATCH, "ref137")
GROUP = "c"
ATLAS_NAME = "jungle_c.png"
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

# case de la planche de reference de chaque decoration
REF_CELL = {"jungle_pont_corde": 5, "jungle_bannieres_rituelles": 13, "jungle_lanternes_suspendues": 14,
            "jungle_paniers_tresses": 15, "jungle_plateforme_observation": 16, "jungle_bassin_ancien": 20}

# types de points de particules du contrat (1.36 + 1.37)
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
# os animes du contrat : (prefixe, exige des cubes glow*)
ANIM = {"float_": False, "spin_": False, "pulse_": True, "sway_": False, "wave_": False, "wavez_": False,
        "flicker_": True, "bob_": False}

# ---------------------------------------------------------------- palette (relevee sur jungle.png, cases 5, 13-16, 20)
_J = dict(
    stone="948e80", stone_l="bcb6a6", stone_d="625c50", mortar="3a362e",
    moss="86ba2a", moss_l="b4e04a", moss_d="4e801c", moss_dd="2c5012",
    wood="8a5c32", wood_l="b27c46", wood_d="4e321c",
    plank="a87444", plank_l="d4a262", plank_d="5e3c1e",
    rope="bc945a", rope_l="e2c488", rope_d="7a5a30",
    canvas="dcc69a", canvas_l="f0e2c0", canvas_d="a8906a",
    red="ac3824", red_l="cc5636", red_d="66190e", motif="dc8a2a", motif_l="f2c24c", motif_d="5e3416",
    wick="d6a05c", wick_l="f4d090", wick_d="80582e",
    wick2="a27244", wick2_l="cc9a5e", wick2_d="5c3c1e",
    fruit_r="d2302a", fruit_rl="f66c48", fruit_rd="8a1a14",
    fruit_g="84c034", fruit_gl="bce45c", fruit_gd="4a7a1c",
    bone="d6c6a2", bone_l="eee2c4", bone_d="8a7a5a",
    water="22a4a8", water_l="56ccc6", water_d="137278", water_w="b4f2ee",
    pad="5aae2c", pad_l="90d646", pad_d="2e6a18",
    pink="ee78b2", pink_l="ffb6da", pink_d="b2407a", yel="f6d44a",
    fern="88d43c", fern_l="c8f46a", fern_d="3c8422",
    glow="ffbc3a", glow_l="ffe48a", glow_d="cc7618", glow_w="fff6d2",
    iron="4a423a", iron_l="7a7064", iron_d="282220",
    wax="f4dc96", wax_d="c8a45a", soil="4a3420", soil_d="2e2014",
    lilac="b48ce0", white="f0eee4", brass="9a7230", brass_l="d0a450", brass_d="5a3e16",
)
J = {k: rgb(c) for k, c in _J.items()}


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
        return int(self.a[self.v0 + j, self.u0 + i, 3])

    def clear_all(self):
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w] = 0


# ---------------------------------------------------------------- peintres (p = Painter, V = palette)
def _moss_spots(p, V, amount=1.0, top_bias=False):
    rng = p.rng
    n = int(p.w * p.h / 90 * amount)
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top_bias and rng.random() < 0.6:
            j = rng.randrange(max(1, p.h // 3))
        r = rng.randint(1, 3)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r + 1 and rng.random() < 0.75:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put(ii, jj, p.jit(c, 7))


def p_stone(p, V):
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
    _moss_spots(p, V, 0.7)


def p_bricks(p, V):
    """Blocs de pierre appareilles (rangees de 7-8 px), joints sombres, mousse en amas."""
    rng = p.rng
    j = 0
    while j < p.h:
        h = min(8 if (j // 8) % 2 else 7, p.h - j)
        lens, tot = [], 0
        while tot < p.w:
            L = min(rng.choice((10, 12, 14, 9, 11)), p.w - tot)
            if 0 < p.w - tot - L < 6:
                L = p.w - tot
            lens.append(L)
            tot += L
        off, x = rng.randrange(p.w), 0
        for L in lens:
            tone = p.jit(V["stone"], 12)
            for dj in range(h):
                for di in range(L):
                    i = (off + x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = V["mortar"]
                    elif dj == 0 or di == 0:
                        c = mix(tone, V["stone_l"], 0.45)
                    elif dj == h - 2:
                        c = mix(tone, V["stone_d"], 0.35)
                    else:
                        c = tone
                    p.put(i, j + dj, p.jit(c, 4))
            if rng.random() < 0.4:
                ci = (off + x + rng.randrange(1, max(2, L - 1))) % p.w
                for d in range(rng.randint(2, 4)):
                    p.put(ci + (d // 2), j + 1 + d, V["mortar"])
            x += L
        j += h
    _moss_spots(p, V, 0.8)


def p_block(moss=0, dark=False, joint=False):
    """Pierre taillee biseautee (image etiree sur chaque face) ; moss = 0 rien, 1 mousse en haut, 2 mousse lourde qui
    coule ; joint = joint vertical (deux pierres sur la face)."""
    def paint(p, V):
        w, h = p.w, p.h
        base = V["stone"] if not dark else mix(V["stone"], V["stone_d"], 0.4)
        p.cells(base, V["stone_l"], V["stone_d"], 2, 2, 8, 0.1, 0.1)
        rng = p.rng
        for i in range(w):
            p.put(i, 0, mix(V["stone_l"], (255, 255, 255), 0.12))
            p.put(i, h - 1, V["mortar"])
            p.put(i, h - 2, mix(p.get(i, h - 2), V["stone_d"], 0.5))
        for j in range(h):
            p.put(0, j, V["stone_l"])
            p.put(w - 1, j, V["stone_d"])
        if joint:
            m = w // 2 + rng.choice((-1, 0, 1))
            for j in range(h):
                p.put(m, j, V["mortar"])
                p.put(m + 1, j, V["stone_l"])
        for _c in range(2):
            i, j = rng.randrange(3, w - 3), rng.randrange(1, h // 2)
            for _k in range(rng.randint(3, 6)):
                p.put(i, j, V["mortar"])
                i += rng.choice((-1, 0, 1))
                j += 1
        for _ in range(3):
            i, j = rng.randrange(1, w - 2), rng.randrange(2, h - 2)
            p.put(i, j, V["stone_d"])
        if moss == 3:              # dessus : quelques touffes de mousse au hasard
            for _ in range(3):
                ci, cj = rng.randrange(2, w - 2), rng.randrange(2, h - 2)
                for di in range(-2, 3):
                    for dj in range(-1, 2):
                        if rng.random() < 0.7:
                            p.put(ci + di, cj + dj, p.jit(V["moss"] if dj >= 0 else V["moss_l"], 8))
        elif moss:
            for i in range(w):
                d = (2 if moss == 1 else 4) + int(2.0 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 2)
                if moss == 2 and rng.random() < 0.35:
                    d += rng.randint(3, 7)
                for j in range(min(h - 1, d)):
                    c = V["moss_l"] if j == 0 else (V["moss_d"] if j == d - 1 else V["moss"])
                    p.put(i, j, p.jit(c, 8))
            for _ in range(2 + 3 * (moss == 2)):
                i, j = rng.randrange(w), rng.randrange(h // 2, h)
                p.put(i, j, V["moss"])
                p.put(i, j + 1, V["moss_d"])
    return paint


def p_wood(vertical):
    """Bois ancien des poteaux : fibres le long de la piece, veines sombres, noeuds, rares taches de mousse."""
    def paint(p, V):
        rng = p.rng
        n_lines = p.w if vertical else p.h
        L = p.h if vertical else p.w
        for a in range(n_lines):
            ph = rng.uniform(0, 6.28)
            base = V["wood"] if (a // 3) % 2 else mix(V["wood"], V["wood_l"], 0.22)
            for b in range(L):
                k = 1.0 + 0.08 * math.sin(b * 0.3 + ph)
                c = shade(base, k)
                if a % 5 == 4 and (b + int(ph * 3)) % 11 < 8:
                    c = V["wood_d"]
                i, j = (a, b) if vertical else (b, a)
                p.put(i, j, p.jit(c, 5))
        for _ in range(3):
            i, j = rng.randrange(2, p.w - 2), rng.randrange(2, p.h - 2)
            p.put(i, j, V["wood_d"])
            p.put(i + 1, j, V["wood_d"])
            p.put(i, j + 1, V["wood_d"])
            p.put(i + 1, j + 1, mix(V["wood_d"], V["wood"], 0.5))
        for _ in range(p.w // 3):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for d in range(rng.randint(2, 5)):
                ii, jj = (i, j + d) if vertical else (i + d, j)
                p.put(ii, jj, V["wood_l"])
        _moss_spots(p, V, 0.12)
    return paint


def p_plank_top(p, V):
    """Dessus d'UNE planche (image etiree : largeur en u, longueur en v) : fibres en long, bords sombres, clous aux
    bouts, une fente."""
    w, h = p.w, p.h
    rng = p.rng
    for i in range(w):
        base = V["plank"] if i % 3 else mix(V["plank"], V["plank_l"], 0.3)
        for j in range(h):
            c = shade(base, 1.0 + 0.06 * math.sin(j * 0.4 + i * 1.7))
            if i == 0:
                c = mix(V["plank_l"], V["plank"], 0.4)
            if i == w - 1:
                c = V["plank_d"]
            if j in (0, h - 1):
                c = mix(c, V["plank_d"], 0.6)
            p.put(i, j, p.jit(c, 5))
    for j in (2, h - 3):
        p.put(1, j, V["iron"])
        p.put(w - 2, j, V["iron"])
    i0, j0 = rng.randrange(2, w - 2), rng.randrange(6, h - 10)
    for d in range(rng.randint(4, 8)):
        p.put(i0, j0 + d, V["plank_d"])


def p_wood_end(p, V):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            c = V["wood_l"] if int(r * 1.3) % 2 else mix(V["wood"], V["wood_l"], 0.5)
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 4))


def p_plank(vertical):
    """Planche usee (tablier, plancher) : fibres le long, bords eclaircis, fentes, clous."""
    def paint(p, V):
        rng = p.rng
        n_lines = p.w if vertical else p.h
        L = p.h if vertical else p.w
        for a in range(n_lines):
            ph = rng.uniform(0, 6.28)
            base = V["plank"] if a % 4 not in (0,) else mix(V["plank"], V["plank_l"], 0.35)
            for b in range(L):
                k = 1.0 + 0.07 * math.sin(b * 0.25 + ph)
                c = shade(base, k)
                if a % 4 == 3:
                    c = mix(c, V["plank_d"], 0.35)
                i, j = (a, b) if vertical else (b, a)
                p.put(i, j, p.jit(c, 5))
        for _ in range(p.w // 4):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for d in range(rng.randint(3, 9)):
                ii, jj = (i, j + d) if vertical else (i + d, j)
                p.put(ii, jj, V["plank_d"])
        for _ in range(4):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            p.put(i, j, V["iron"])
        _moss_spots(p, V, 0.08)
    return paint


def p_rope(p, V):
    """Corde a gros brins (comme la planche) : grains de 2 x 2 px clairs bordes d'un joint sombre, decales d'une
    rangee a l'autre (aspect perle / tresse vu sous tous les angles)."""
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


def p_wicker(light):
    """Osier tresse (comme la planche) : petits grains de 2 x 2 px (dessus clair, dessous plus sombre) separes par un
    joint sombre d'un px, rangees de 3 px decalees de moitie (brins qui passent dessus / dessous), tons varies, un peu
    de mousse."""
    def paint(p, V):
        b, l, d = (V["wick"], V["wick_l"], V["wick_d"]) if light else (V["wick2"], V["wick2_l"], V["wick2_d"])
        rng = p.rng
        for j in range(p.h):
            row, dj = j // 3, j % 3
            off = (row % 2) * 2
            for i in range(p.w):
                ii = (i + off) % p.w
                blk, di = ii // 3, ii % 3
                rnd = random.Random(row * 977 + blk * 131 + (7 if light else 3))
                tone = mix(b, l, rnd.uniform(-0.1, 0.45)) if rnd.random() > 0.15 else mix(b, d, 0.35)
                if dj == 2:
                    c = mix(d, b, 0.5)
                elif di == 2:
                    c = mix(d, b, 0.62)
                elif dj == 0:
                    c = mix(tone, l, 0.35)
                else:
                    c = tone
                p.put(i, j, p.jit(c, 4))
        _moss_spots(p, V, 0.1)
    return paint


def p_moss(p, V):
    """Mousse : touffes de 2 x 2 px de trois tons tires au hasard (clair dominant), reflet en haut a gauche, points
    sombres entre les touffes."""
    rng = p.rng
    for cj in range(0, p.h, 2):
        for ci in range(0, p.w, 2):
            r = rng.random()
            tone = V["moss_l"] if r < 0.34 else (V["moss"] if r < 0.8 else V["moss_d"])
            tone = p.jit(tone, 10)
            for dj in range(2):
                for di in range(2):
                    c = tone
                    if di == 0 and dj == 0:
                        c = mix(tone, (240, 255, 160), 0.18)
                    if di == 1 and dj == 1:
                        c = mix(tone, V["moss_d"], 0.35)
                    p.put(ci + di, cj + dj, p.jit(c, 4))
    for _ in range(p.w * p.h // 40):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["moss_dd"])


def p_leaves(p, V):
    rng = p.rng
    for cj in range(0, p.h, 2):
        for ci in range(0, p.w, 2):
            r = rng.random()
            tone = p.jit(V["fern_l"] if r < 0.3 else (V["fern"] if r < 0.75 else V["fern_d"]), 10)
            for dj in range(2):
                for di in range(2):
                    p.put(ci + di, cj + dj, p.jit(tone if (di, dj) != (1, 1) else mix(tone, V["fern_d"], 0.4), 4))
    for _ in range(p.w):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["moss_dd"])


def p_water(p, V):
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            s = math.sin(i * 0.33 + 2.0 * math.sin(j * 0.21)) + math.sin(j * 0.29 + 1.7 * math.sin(i * 0.17))
            c = V["water"] if s < 0.5 else (V["water_l"] if s < 1.45 else V["water_w"])
            if s < -1.3:
                c = mix(V["water"], V["water_d"], 0.6)
            p.put(i, j, p.jit(c, 4))
    for _ in range(30):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["water_w"])


def p_iron(p, V):
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    _moss_spots(p, V, 0.1)


def p_bone(p, V):
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 2, 2, 7, 0.3, 0.25)
    for _ in range(p.w // 4):
        p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), V["bone_d"])


def p_soil(p, V):
    p.cells(V["soil"], mix(V["soil"], V["wood_l"], 0.4), V["soil_d"], 2, 2, 8, 0.3, 0.3)


def p_flat(key, key_l=None, key_d=None, noise=6):
    def paint(p, V):
        if key_l:
            p.cells(V[key], V[key_l], V[key_d], 2, 2, noise, 0.35, 0.3)
        else:
            p.rect(0, p.w, 0, p.h, V[key], noise)
    return paint


def p_glow_lantern(p, V):
    """Vitre de lanterne allumee : ambre, coeur clair (flamme), meneau sombre au milieu et petits croisillons."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.6) / (h / 2))
            c = mix(V["glow_w"], V["glow"], min(1, d * 1.05))
            if d > 1.0:
                c = mix(V["glow"], V["glow_d"], 0.45)
            if i in (w // 2 - 1, w // 2) or j in (h // 2 - 1, h // 2) or j == 0 or j == h - 1:
                c = mix(V["glow_d"], (70, 40, 20), 0.55)
            p.put(i, j, p.jit(c, 5))


def p_glow_flame(p, V):
    w, h = p.w, p.h
    for j in range(h):
        t = j / max(1, h - 1)
        for i in range(w):
            if t > 0.65:
                c = mix(V["glow"], V["glow_d"], (t - 0.65) / 0.35 * 0.6)
            elif t > 0.3:
                c = mix(V["glow_l"], V["glow"], (t - 0.3) / 0.35)
            else:
                c = mix(V["glow_w"], V["glow_l"], t / 0.3)
            p.put(i, j, p.jit(c, 4))


def p_wax(p, V):
    for j in range(p.h):
        for i in range(p.w):
            c = V["wax"] if i < p.w - 1 else V["wax_d"]
            if j == 0:
                c = mix(V["wax"], (255, 255, 255), 0.3)
            p.put(i, j, p.jit(c, 4))
    p.put(0, 1, V["wax_d"])
    p.put(0, 2, V["wax_d"])


def p_fruit(k):
    def paint(p, V):
        b, l, d = V["fruit_" + k], V["fruit_%sl" % k], V["fruit_%sd" % k]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = b
                if i == 0 or j == 0:
                    c = l
                if i == w - 1 or j == h - 1:
                    c = d
                p.put(i, j, c)
        p.put(1, 1, mix(l, (255, 255, 255), 0.4))
    return paint


def p_skull(p, V):
    """Face du crane (image etiree sur la face avant) : orbites, nez, rangee de dents."""
    w, h = p.w, p.h
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 1, 1, 6, 0.2, 0.2)
    dark = (24, 18, 14)
    for (i0, i1) in ((1, 3), (5, 7)):
        for j in range(2, 4):
            for i in range(i0, i1):
                p.put(i, j, dark)
    p.put(3, 4, dark)
    p.put(4, 4, dark)
    for i in range(1, 7):
        p.put(i, 6, dark if i % 2 else V["bone_l"])
    for i in range(w):
        p.put(i, 0, V["bone_l"])


def p_petal(p, V):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["pink"] if j > 0 else V["pink_l"]
            if i == w - 1 or j == h - 1:
                c = V["pink_d"]
            p.put(i, j, p.jit(c, 5))


def p_yellow(p, V):
    p.rect(0, p.w, 0, p.h, V["yel"], 6)


# ------------------------------------------------ sprites decoupes (alpha 0 / 255), etires sur des plans
def p_fern(tone):
    """Fronde de fougere (base en bas au milieu, pointe en haut), comme la planche : nervure de 2 px, grandes folioles
    rectangulaires (2 px d'epaisseur, dessus clair, dessous sombre) qui partent vers l'exterieur en montant un peu,
    longues au milieu, courtes a la base et vers la pointe, separees par un px vide."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        b = V["fern"] if tone == 0 else mix(V["fern"], V["moss"], 0.45)
        l = V["fern_l"] if tone == 0 else mix(V["fern_l"], V["moss_l"], 0.5)
        d = V["fern_d"]
        cx = w // 2
        j = h - 3
        k = 0
        while j > 1:
            t = 1.0 - j / h                 # 0 en bas, 1 en haut
            env = math.sin(math.pi * min(1.0, 0.1 + t * 0.95)) * (1.0 - 0.35 * t)
            L = int(round(1.0 + (w / 2 - 1.0) * env)) + (k % 2)
            L = max(1, min(cx - 1, L))
            for side in (-1, 1):
                for s in range(1, L + 1):
                    i = cx + s if side > 0 else cx - 1 - s
                    jj = j - (s // 2)
                    p.put(i, jj, p.jit(l if s < L else b, 5))
                    p.put(i, jj + 1, p.jit(b, 5))
                    p.put(i, jj + 2, p.jit(d if s > 1 else b, 4))
            j -= 4
            k += 1
        for jj in range(0, h):
            p.put(cx, jj, p.jit(mix(b, d, 0.45), 3))
            p.put(cx - 1, jj, p.jit(mix(b, d, 0.2) if jj > 2 else mix(b, d, 0.45), 3))
    return paint


def p_grass(p, V):
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for k in range(9):
        x = rng.uniform(1, w - 2)
        top = rng.randint(1, h // 2)
        lean = rng.uniform(-0.25, 0.25)
        c = rng.choice((V["fern"], V["moss"], V["fern_l"], V["moss_l"]))
        for j in range(h - 1, top - 1, -1):
            i = int(x + lean * (h - j))
            p.put(i, j, p.jit(c if j > top + 1 else V["moss_l"], 6))
            if j > h - 4:
                p.put(i + 1, j, p.jit(V["fern_d"], 4))


def p_vine(variant):
    """Liane qui pend : brin ondulant, feuilles en grappes (3 x 2 px, bord clair en haut, sombre en bas) des deux
    cotes, serrees en haut, plus clairsemees en bas ; bourrelet de mousse au point d'accroche."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        rng = random.Random(77 + variant)
        x = w / 2
        cols = (V["moss"], V["moss_l"], V["fern"], V["fern_l"])
        for j in range(h):
            x += rng.choice((-0.5, 0, 0, 0.5))
            x = min(w - 3.0, max(2.0, x))
            p.put(int(x), j, V["moss_d"])
        x = w / 2
        j = 0
        side = 1
        while j < h - 1:
            dens = 0.9 if j < h * 0.55 else 0.55
            if rng.random() < dens:
                L = rng.randint(2, 3) if j < h * 0.7 else rng.randint(1, 2)
                col = rng.choice(cols)
                x0 = int(w / 2) + (0 if side > 0 else -1)
                for s in range(L + 1):
                    i = x0 + side * s
                    p.put(i, j, p.jit(mix(col, (255, 255, 160), 0.15) if s < L else col, 5))
                    p.put(i, j + 1, p.jit(col if s < L else V["moss_d"], 5))
                    if s == L // 2 and rng.random() < 0.5:
                        p.put(i, j + 2, p.jit(V["moss_d"], 4))
            side = -side
            j += rng.choice((1, 2, 2))
        for i in range(w):
            if rng.random() < 0.85:
                p.put(i, 0, V["moss_l"])
                p.put(i, 1, V["moss"] if rng.random() < 0.6 else V["moss_d"])
    return paint


def p_drape(p, V):
    """Mousse qui retombe d'un rebord : bord du haut plein, filets irreguliers vers le bas."""
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for i in range(w):
        L = 2 + rng.randint(0, 2)
        if rng.random() < 0.4:
            L += rng.randint(2, h - 4)
        for j in range(min(h, L)):
            c = V["moss_l"] if j == 0 else (V["moss_d"] if j == L - 1 else V["moss"])
            p.put(i, j, p.jit(c, 7))


def p_banner(kind):
    """Banniere tribale rouge (image etiree sur un plan) : ourlet sombre en haut, bande de chevrons orange, grand
    embleme sur un ecu brun sombre cerne d'orange (0 : arbre-totem a tete ronde et racines ; 1 : soleil-masque a
    rayons et oeil), frise de losanges, liseres pointilles sur les bords, bas dechire en lanieres (alpha 0), accrocs."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        rng = random.Random(5 + kind)
        o, y, dk = V["motif"], V["motif_l"], V["motif_d"]
        bottom = []
        for i in range(w):
            bottom.append(h - 1 - (rng.randint(0, 4) if (i // 2) % 2 else rng.randint(5, 12)))
        for i in range(w):
            for j in range(0, bottom[i] + 1):
                c = V["red"] if (i // 2 + j // 2) % 2 else mix(V["red"], V["red_l"], 0.25)
                if i in (0, w - 1):
                    c = V["red_d"]
                if j <= 1:
                    c = V["red_d"]
                if j > bottom[i] - 2:
                    c = mix(V["red"], V["red_d"], 0.65)
                p.put(i, j, p.jit(c, 6))

        def dot(i, j, c):
            if 0 <= i < w and 0 <= j < h and p.alpha(i, j):
                p.put(i, j, c)
        for i in range(1, w - 1):            # bande de chevrons sous l'ourlet
            k = i % 6
            jj = 3 + (k if k < 3 else 6 - k)
            dot(i, jj, o)
            dot(i, jj + 1, dk)
        cx, cy = (w - 1) / 2, int(h * 0.44)
        rx, ry = w * 0.36, h * 0.25
        for j in range(h):                   # ecu brun sombre cerne d'orange
            for i in range(w):
                d = ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2
                if d <= 1.0:
                    dot(i, j, dk if d < 0.78 else o)
        ic = int(round(cx))
        if kind == 0:     # arbre-totem
            for j in range(cy - 6, cy + 7):
                dot(ic, j, y)
                dot(ic - 1, j, y)
            for r_ in range(3):              # tete ronde
                for a in range(0, 360, 20):
                    dot(int(round(cx + 2.2 * math.cos(math.radians(a)))), int(round(cy - 7 + 2.2 * math.sin(math.radians(a)))), o)
            dot(ic, cy - 7, y)
            dot(ic - 1, cy - 7, y)
            for s_ in (-1, 1):               # branches en V et racines
                for k in range(5):
                    dot(ic + (s_ * (k + 1) if s_ > 0 else -1 - k - 1), cy - 1 - k, o)
                    dot(ic + (s_ * (k + 1) if s_ > 0 else -1 - k - 1), cy + 3 - k // 2, y)
                for k in range(4):
                    dot(ic + (s_ * (k + 1) if s_ > 0 else -1 - k - 1), cy + 6 + k // 2, o)
        else:             # soleil-masque
            for k in range(6):
                for s_ in (-1, 1):
                    dot(ic + s_ * k - (1 if s_ < 0 else 0), cy - 6 + k, o)
                    dot(ic + s_ * k - (1 if s_ < 0 else 0), cy + 6 - k, o)
            for k in range(4):
                for s_ in (-1, 1):
                    dot(ic + s_ * k - (1 if s_ < 0 else 0), cy - 3 + k, y)
                    dot(ic + s_ * k - (1 if s_ < 0 else 0), cy + 3 - k, y)
            dot(ic, cy, (30, 16, 10))
            dot(ic - 1, cy, (30, 16, 10))
            for a in range(0, 360, 45):      # rayons
                for rr in (7, 8):
                    dot(int(round(cx + rr * math.cos(math.radians(a)))), int(round(cy + rr * 1.3 * math.sin(math.radians(a)))), y)
        jl = int(h * 0.76)                   # frise de losanges
        for i0 in range(2, w - 3, 5):
            for di, dj in ((1, 0), (0, 1), (2, 1), (1, 2)):
                dot(i0 + di, jl + dj, o)
            dot(i0 + 1, jl + 1, y)
        for j in range(6, jl - 1):           # liseres pointilles
            if j % 3 < 2:
                dot(2, j, o)
                dot(w - 3, j, o)
        for _ in range(3):                   # accrocs
            i, j = rng.randrange(3, w - 3), rng.randrange(h // 2, h - 8)
            p.clear(i, j)
            p.clear(i, j + 1)
    return paint


def p_bush(variant):
    """Touffe de feuillage (plans croises) : feuilles en traits de 3-4 px orientes vers l'exterieur (dessus clair,
    dessous sombre), silhouette en demi-ellipse posee sur le sol, jours entre les feuilles."""
    def paint(p, V):
        p.clear_all()
        w, h = p.w, p.h
        rng = random.Random(91 + variant)
        cols = (V["fern_l"], V["fern"], V["moss_l"], V["fern"], V["moss"])
        for _ in range(int(w * h / 4.5)):
            i, j = rng.uniform(1, w - 1), rng.uniform(1, h - 1)
            dx, dy = (i - w / 2) / (w / 2), (h - j) / h
            if dx * dx + dy * dy > 0.92:
                continue
            c = rng.choice(cols)
            sx = 1 if dx >= 0 else -1
            L = rng.randint(2, 4)
            for k in range(L):
                ii, jj = int(i) + sx * k, int(j) - (k // 2)
                p.put(ii, jj, p.jit(mix(c, (255, 255, 200), 0.15) if k < L - 1 else c, 6))
                p.put(ii, jj + 1, p.jit(mix(c, V["fern_d"], 0.5), 5))
        for i in range(w):                   # pied plus sombre et plein au centre
            if abs(i - w / 2) < w * 0.3:
                p.put(i, h - 1, p.jit(V["fern_d"], 5))
                p.put(i, h - 2, p.jit(mix(V["fern"], V["fern_d"], 0.5), 5))
    return paint


def p_tarp(p, V):
    """Toile du toit (vue de dessus, image etiree sur le plan +y) : toile beige rapiecee, coutures, taches ; bord AVANT
    (rangees du haut de l'image = avant) dechire en dents, deux trous."""
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for i in range(w):
        edge = 2 + (rng.randint(0, 4) if (i // 3) % 2 else 0)
        right = 0
        for j in range(h):
            if j < edge:
                continue
            c = V["canvas"]
            if (i // 2 + j // 2) % 2 == 0:
                c = mix(c, V["canvas_l"], 0.25)
            if j % 16 == 15 or i % 21 == 20:
                c = V["canvas_d"]
            p.put(i, j, p.jit(c, 6))
    for _ in range(5):                       # taches
        i, j = rng.randrange(w), rng.randrange(h)
        for di in range(-2, 3):
            for dj in range(-1, 2):
                if p.alpha((i + di) % w, (j + dj) % h) and rng.random() < 0.7:
                    p.put((i + di) % w, (j + dj) % h, mix(V["canvas"], V["canvas_d"], 0.5))
    for _ in range(2):                       # piece rapportee
        i0, j0 = rng.randrange(4, w - 14), rng.randrange(10, h - 14)
        for i in range(i0, i0 + 9):
            for j in range(j0, j0 + 8):
                c = mix(V["canvas"], V["wick_l"], 0.3)
                if i in (i0, i0 + 8) or j in (j0, j0 + 7):
                    c = V["canvas_d"]
                p.put(i, j, p.jit(c, 4))
    for (i, j) in ((w // 3, h // 2), (int(w * 0.72), int(h * 0.3))):
        for di in range(-1, 2):
            for dj in range(-1, 1):
                p.clear(i + di, j + dj)


def p_valance(p, V):
    """Bande de toile qui pend (bord libre en bas dechire en dents, alpha 0)."""
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for i in range(w):
        L = h - (rng.randint(0, 3) if (i // 4) % 2 else rng.randint(3, h - 3))
        for j in range(L):
            c = V["canvas"] if j > 0 else V["canvas_d"]
            if j == L - 1:
                c = V["canvas_d"]
            p.put(i, j, p.jit(mix(c, V["canvas_l"], 0.15 if (i // 2) % 2 else 0), 5))


def p_pad(p, V):
    """Nenuphar vu de dessus : disque vert, encoche, nervures."""
    p.clear_all()
    w, h = p.w, p.h
    cx, cy = (w - 1) / 2, (h - 1) / 2
    r = w / 2 - 0.5
    for j in range(h):
        for i in range(w):
            dx, dy = i - cx, j - cy
            if dx * dx + dy * dy > r * r:
                continue
            a = math.degrees(math.atan2(dy, dx))
            if -18 < a < 18 and dx > 0:
                continue               # encoche
            c = V["pad"]
            if abs(dx) < 0.6 or abs(dy) < 0.6 or abs(abs(dx) - abs(dy)) < 0.6:
                c = V["pad_d"]
            elif dx * dx + dy * dy > (r - 1.2) ** 2:
                c = V["pad_l"]
            p.put(i, j, p.jit(c, 6))


def p_flowers(p, V):
    """Petites fleurs (lilas / blanc) sur tiges, pour le pied des poteaux."""
    p.clear_all()
    w, h = p.w, p.h
    rng = p.rng
    for k in range(4):
        x = 1 + k * (w - 2) // 4 + rng.randint(0, 1)
        top = rng.randint(2, h // 2)
        for j in range(top, h):
            p.put(x, j, V["fern_d"])
        c = V["lilac"] if k % 2 else V["white"]
        for di, dj in ((0, -1), (-1, 0), (1, 0), (0, 0)):
            p.put(x + di, top + dj, c if (di, dj) != (0, 0) else V["yel"])


# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree ; cut_* = sprite decoupe
MATERIALS = {
    "stone": (64, 64, p_stone), "bricks": (64, 64, p_bricks), "wood_v": (64, 64, p_wood(True)),
    "wood_h": (64, 64, p_wood(False)), "plank_h": (64, 64, p_plank(False)), "plank_v": (64, 64, p_plank(True)),
    "rope": (64, 64, p_rope), "wicker": (64, 64, p_wicker(True)), "wicker_d": (64, 64, p_wicker(False)),
    "moss": (64, 64, p_moss), "leaves": (64, 64, p_leaves), "water": (64, 64, p_water), "iron": (64, 64, p_iron),
    "bone": (64, 64, p_bone), "soil": (64, 64, p_soil), "brass": (64, 64, p_flat("brass", "brass_l", "brass_d")),
    "canvas": (64, 64, p_flat("canvas", "canvas_l", "canvas_d")), "red": (64, 64, p_flat("red", "red_l", "red_d")),
    "block": (16, 16, p_block(0)), "block_j": (16, 16, p_block(0, joint=True)), "block_moss": (16, 16, p_block(1)),
    "block_moss_j": (16, 16, p_block(1, joint=True)), "block_moss2": (16, 16, p_block(2)),
    "block_dark": (16, 16, p_block(0, dark=True)), "block_top": (16, 16, p_block(3)), "block_dark_moss": (16, 16, p_block(1, dark=True, joint=True)),
    "wood_end": (8, 8, p_wood_end), "plank_top": (8, 32, p_plank_top), "glow_lantern": (16, 16, p_glow_lantern), "glow_flame": (8, 16, p_glow_flame),
    "wax": (8, 8, p_wax), "fruit_r": (4, 4, p_fruit("r")), "fruit_g": (4, 4, p_fruit("g")),
    "skull": (8, 8, p_skull), "petal": (4, 4, p_petal), "yellow": (4, 4, p_yellow),
    "cut_fern_a": (16, 36, p_fern(0)), "cut_fern_b": (16, 36, p_fern(1)), "cut_grass": (16, 16, p_grass),
    "cut_vine_a": (10, 32, p_vine(0)), "cut_vine_b": (10, 32, p_vine(1)), "cut_vine_c": (10, 20, p_vine(2)),
    "cut_drape": (16, 12, p_drape), "cut_banner_a": (24, 44, p_banner(0)), "cut_banner_b": (24, 40, p_banner(1)),
    "cut_bush_a": (20, 16, p_bush(0)), "cut_bush_b": (20, 16, p_bush(1)),
    "cut_tarp": (56, 56, p_tarp), "cut_valance": (56, 10, p_valance), "cut_pad": (14, 14, p_pad),
    "cut_flowers": (12, 10, p_flowers),
}
CUT = {k for k in MATERIALS if k.startswith("cut_")}
MAT_ROWS = 384           # materiaux dans y < 384 ; dessous, zones de lumiere cuite (une par decoration eclairee)
ZONES = {"jungle_lanternes_suspendues": (0, 384), "jungle_plateforme_observation": (256, 384)}
ZONE_W, ZONE_H = 256, 128


class Atlas:
    """Atlas unique du groupe. Les materiaux occupent y < MAT_ROWS (rangement en etageres, tuiles d'abord) ; dessous,
    les zones de lumiere cuite : save(owner) repeint les materiaux et la zone de owner, et garde les zones des autres
    decorations telles qu'elles sont dans le fichier deja ecrit."""

    def __init__(self):
        self.regions = {}
        x = y = row = 0
        order = sorted(MATERIALS.items(), key=lambda kv: (-(kv[1][0] >= T), -kv[1][1]))
        for name, (w, h, _pa) in order:
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > MAT_ROWS:
            raise ValueError("materiaux trop nombreux pour MAT_ROWS")
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = J["stone_d"]
        a[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
            u0, v0, _w, _h = self.regions[name]
            painter(Painter(a, u0, v0, w, h, 2000 + i * 41), J)
        self.arr = a
        self.base = a.copy()

    def reset_zone(self, owner):
        zx, zy = ZONES[owner]
        self.arr[zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self):
        return os.path.join(ASSETS, "textures/entity/" + ATLAS_NAME)

    def save(self, owner=None):
        p = self.path()
        if owner is not None and os.path.exists(p):
            old = np.array(Image.open(p).convert("RGBA"))
            if old.shape == self.arr.shape:
                for other, (zx, zy) in ZONES.items():
                    if other != owner:
                        self.arr[zy:zy + ZONE_H, zx:zx + ZONE_W] = old[zy:zy + ZONE_H, zx:zx + ZONE_W]
        os.makedirs(os.path.dirname(p), exist_ok=True)
        Image.fromarray(self.arr, "RGBA").save(p)
        with open(p, "rb") as f:
            return f.read()


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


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
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe C ; boites tournees et plans."""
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


def fern(m, bone, name, base, scale=1.0, n=7, rng=None, yaw0=0.0, tilt=(30, 62), mats=("cut_fern_a", "cut_fern_b"),
         width=0.56):
    """Fougere : n frondes (PLANS a une face) en etoile autour de base, chacune penchee vers l'exterieur."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    out = []
    for i in range(n):
        yaw = yaw0 + 360.0 * i / n + rng.uniform(-14, 14)
        t = rng.uniform(*tilt)
        L = scale * rng.uniform(0.85, 1.15)
        R = _ry(yaw) @ _rx(-t)        # la fronde (plan x-y local, face +z) penche vers +z local puis tourne
        c = np.array(base, float) + R @ np.array([0, L / 2, 0]) + np.array([0, 0.004, 0])
        out.append(m.plane(bone, "%s_%d" % (name, i), c, (width * scale, L), mats[i % len(mats)], R))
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


def bush(m, bone, name, pos, w=0.6, h=0.45, rng=None, n=3, mats=("cut_bush_a", "cut_bush_b")):
    """Buisson / touffe de feuillage : n plans verticaux croises (tous les 180/n deg) poses au sol en pos."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    a0 = rng.uniform(0, 180)
    out = []
    for i in range(n):
        R = _ry(a0 + 180.0 * i / n)
        c = np.array(pos, float) + np.array([0, h / 2 + 0.004, 0])
        out.append(m.plane(bone, "%s_%d" % (name, i), c, (w, h), mats[i % len(mats)], R))
    return out


def vine(m, bone, name, top, length, face="+z", width=0.28, mat="cut_vine_a", tilt=0.0):
    """Liane qui pend (PLAN vertical) sous le point top ; face +z (plan x-y) ou +x (plan z-y)."""
    x, y, z = top
    c = (x, y - length / 2, z)
    if face == "+z":
        R = _rx(tilt) if tilt else None
        return m.plane(bone, name, c, (width, length), mat, R, key="+z")
    R = _rz(tilt) if tilt else None
    return m.plane(bone, name, c, (width, length), mat, R, key="+x")


def chain(m, bone, name, top, length, link=0.1, mat="iron"):
    """Chaine verticale : maillons alternes (plan x-y puis z-y) qui se chevauchent."""
    x, y, z = top
    k = 0
    out = []
    while length > 1e-6:
        L = min(link + P, length + P / 2)
        if k % 2:
            out.append(m.box(bone, "%s_%d" % (name, k), x - P / 2, y - L, z - 1.5 * P, x + P / 2, y, z + 1.5 * P, mat))
        else:
            out.append(m.box(bone, "%s_%d" % (name, k), x - 1.5 * P, y - L, z - P / 2, x + 1.5 * P, y, z + P / 2, mat))
        y -= link
        length -= link
        k += 1
    return out


def rubble(m, bone, name, c, s, mat="block_moss"):
    return m.box(bone, name, c[0] - s[0] / 2, 0.0 if c[1] is None else c[1], c[2] - s[2] / 2,
                 c[0] + s[0] / 2, (0.0 if c[1] is None else c[1]) + s[1], c[2] + s[2] / 2, mat)


def crust(m, bone, name, b, mat="moss", th=P, cover=1.0, rng=None, over=P / 2):
    """Croute de mousse posee sur le dessus de la boite b (alignee), debordant de `over`."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - over, b.hi[1] - P / 2, cz - sz / 2 - over, cx + sx / 2 + over, b.hi[1] + th,
                 cz + sz / 2 + over, mat)


# ---------------------------------------------------------------- lumiere cuite (reflet chaud des lanternes / bougies)
UVAX = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
        "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}


def _light(P_, n, sources):
    f = np.zeros(len(P_))
    for src in sources:
        if "box" in src:
            lo, hi = np.array(src["box"][0], float), np.array(src["box"][1], float)
            d = np.linalg.norm(np.maximum(np.maximum(lo - P_, 0), P_ - hi), axis=1)
            c = (lo + hi) / 2
        else:
            c = np.array(src["p"], float)
            d = np.linalg.norm(P_ - c, axis=1)
        dirv = c - P_
        L = np.linalg.norm(dirv, axis=1)
        cos = np.where(L > 1e-6, (dirv @ n) / np.maximum(L, 1e-6), 1.0)
        face = np.where(cos > -0.15, 0.15 + 0.85 * np.clip(cos, 0, 1), 0.0)
        f += src.get("k", 1.0) * np.clip(1 - d / src["r"], 0, 1) ** 1.5 * face
    return np.clip(f, 0, 1)


def _chain_names(bone):
    out = []
    while bone is not None:
        out.append(bone.name)
        bone = bone.parent
    return out


def _face_points(b, key, ii, jj):
    k, s = fd._axis(key)
    (ua, us), (va, vs) = UVAX[key]
    ii, jj = np.asarray(ii, float).ravel(), np.asarray(jj, float).ravel()
    if len(ii) != len(jj):
        ii, jj = [a.ravel() for a in np.meshgrid(ii, jj)]
    P_ = np.zeros((len(ii), 3))
    P_[:, k] = b.hi[k] if s > 0 else b.lo[k]
    su = b.lo[ua] if us > 0 else b.hi[ua]
    sv = b.lo[va] if vs > 0 else b.hi[va]
    P_[:, ua] = su + us * ii / 16
    P_[:, va] = sv + vs * jj / 16
    return P_


def bake(m, sources, threshold=0.06, color=None, verbose=True):
    """Faux eclairage cuit : chaque face (alignee, non lumineuse, statique, hors detail / plans) que les sources
    eclairent recoit sa propre pastille dans la zone de la decoration = son materiau + reflet chaud."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.rot is not None or b.plane is not None or b.name.startswith(("glow", "cut_")) or b.anim \
                or "detail" in _chain_names(b.bone):
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] == "@" or spec[0] in CUT:
                continue
            (ua, us), (va, vs) = UVAX[key]
            wu, hv = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            W, H = int(math.ceil(wu - 1e-6)), int(math.ceil(hv - 1e-6))
            if W < 1 or H < 1 or W > 96 or H > 64:
                continue
            pts = _face_points(b, key, np.linspace(0.5, W - 0.5, min(W, 5)), np.linspace(0.5, H - 0.5, min(H, 5)))
            k, s = fd._axis(key)
            n = np.zeros(3)
            n[k] = s
            fm = float(_light(pts, n, sources).max())
            if fm >= threshold:
                cands.append((fm, b, key, W, H, wu, hv))
    cands.sort(key=lambda c: (-c[0], -c[4]))
    keep, area = [], 0
    for c in cands:
        if area + c[3] * c[4] <= 0.85 * ZONE_W * ZONE_H:
            keep.append(c)
            area += c[3] * c[4]
    placed = []
    x = y = rowh = 0
    for fm, b, key, W, H, wu, hv in sorted(keep, key=lambda c: (-c[4], -c[3])):
        if x + W > ZONE_W:
            x, y, rowh = 0, y + rowh, 0
        if y + H > ZONE_H:
            continue
        placed.append((b, key, W, H, wu, hv, zx + x, zy + y))
        x += W
        rowh = max(rowh, H)
    arr = A.arr
    glowc = np.array(color or mix(J["glow"], J["glow_l"], 0.3), float)
    for b, key, W, H, wu, hv, px, py in placed:
        mat, mode = b.faces[key]
        U, Vv, RW, RH = A.regions[mat]
        ii, jj = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
        pts = _face_points(b, key, ii.ravel(), jj.ravel())
        (ua, us), (va, vs) = UVAX[key]
        if mode == "tile":
            tu = np.floor((us * pts[:, ua] * 16) % RW).astype(int) % RW
            tv = np.floor((vs * pts[:, va] * 16) % RH).astype(int) % RH
        else:
            tu = np.clip(np.floor(np.minimum(ii.ravel() / wu, 0.999) * RW), 0, RW - 1).astype(int)
            tv = np.clip(np.floor(np.minimum(jj.ravel() / hv, 0.999) * RH), 0, RH - 1).astype(int)
        base = A.base[Vv + tv, U + tu, :3].astype(float)
        k, s = fd._axis(key)
        n = np.zeros(3)
        n[k] = s
        f = _light(pts, n, sources)[:, None] ** 0.8
        col = base * (1 - 0.35 * f) + glowc * (0.6 * f)
        arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
        arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed:
        b.faces[key] = ((px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed), len(cands)))
    return len(placed)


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
    im = np.asarray(render(model, tex, S, S, eye=tuple(eye), target=tuple(c), fov=fov, bg=key)).astype(float)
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


def audit(model, tex, required=(), verbose=True, max_cubes=400):
    """Rapport ; rep["defects"] doit valoir 0."""
    tex = np.asarray(tex)
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    cop = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    alpha = DA.alpha_defects(model, tex)
    a = tex[..., 3]
    atex = int(((a != 0) & (a != 255)).sum())
    holes = hole_spots(model, tex)
    rep = dict(coplanar=cop, alpha=alpha, alpha_texels=atex, holes=holes)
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
                if pre == "pulse_":
                    for e in cubes:
                        if not e["name"].startswith("glow"):
                            probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("only_"):
            probs.append("os only_ interdit (une seule variante): " + n)
    for r in required:
        if r not in names:
            probs.append("os requis absent: " + r)
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d" % len(model["elements"]))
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
    rep["defects"] = len(cop) + len(alpha) + atex + len(holes) + len(rep["thin"]) + len(probs)
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d" % (
            model["name"], len(cop), len(alpha), atex, len(holes), len(rep["thin"])))
        for p in cop[:10]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for p in alpha[:6]:
            print("     alpha %s" % (p,))
        for h in holes[:8]:
            print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d) contrat=%s" % (model["name"], rep["cubes"], rep["planes"], probs))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


NOGROW = ("rope", "iron", "petal", "yellow", "fruit_r", "fruit_g")


def _nogrow(b):
    """Cordes, maillons, petales, fruits : jamais grossis par fix_holes (ils perdraient leur finesse)."""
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
    spots = hole_spots(model, A.base)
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
                             and grown.get(id(bx), 0) < _grow_max(bx)], key=lambda bx: float(np.prod(bx.hi - bx.lo)))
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
        spots2 = hole_spots(model2, A.base)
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


def search(build, variants, verbose=True):
    """Essaie build(**v) pour chaque jeu de parametres v (petits decalages de pieces fines : jambes de force,
    suspentes...) et garde le premier dont les rendus de couverture n'ont aucun trou parasite apres resolve / fix_rot
    (sinon celui qui en a le moins). Les coincidences de projection entre pieces eloignees (deux baguettes qui se
    frolent vues de 3/4) ne se corrigent pas en grossissant une piece : on deplace un peu la piece."""
    best = None
    for k, v in enumerate(variants):
        m = build(**v)
        m.resolve(verbose=False)
        fix_rot(m, verbose=False)
        n = len(hole_spots(m.to_json(b""), m.atlas.base))
        if verbose:
            print("  search %d %s: %d trou(s)" % (k, v, n))
        if best is None or n < best[0]:
            best = (n, v)
        if n == 0:
            break
    return build(**best[1]), best[1]


# ---------------------------------------------------------------- planche de comparaison
def board(model, name, yaw=-28.0, pitch=24.0, label="", tag=""):
    A = atlas()
    W, H = 520, 400
    ref = Image.open(os.path.join(REFDIR, "jungle_%02d.png" % REF_CELL[name])).convert("RGB")
    rs = min(W / ref.width, H / ref.height)
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.1
    row1 = [("reference", ref), ("rendu 3/4 (cadrage de la case)", render(model, A.arr, W, H, **cam(model, yaw, pitch)))]
    row2 = [("face ortho", render(model, A.arr, W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
            ("3/4 droite", render(model, A.arr, W, H, **cam(model, 35, 26)))]
    row3 = [("3/4 dos", render(model, A.arr, W, H, **cam(model, 150, 24))),
            ("dessus", render(model, A.arr, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]
    rows = [row1, row2, row3]
    sh = Image.new("RGB", (2 * (W + 8) + 8, len(rows) * (H + 24) + 30), (16, 14, 12))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    y = 26
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (W + 8) + (W - im.width) // 2, y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 24
    out = os.path.join(OUT, "c_%s%s.png" % (name.replace("jungle_", ""), tag))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light, required=(), sources=(), yaw=-28.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", tag=""):
    m.resolve(verbose=verbose)
    fix_rot(m)
    for _round in range(4):
        fix_holes(m)
        fix_rot(m, verbose=False)
        model = m.to_json(b"")
        if not hole_spots(model, m.atlas.base) and not DA.parallel_pairs(DA.faces_of(model)):
            break
    A = m.atlas
    if sources:
        bake(m, list(sources))
    png = A.save(m.name if write else None)
    model = m.to_json(png)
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
    if write:
        data = {"model": "models/entity/%s.bbmodel" % m.name,
                "texture": "textures/entity/" + ATLAS_NAME,
                "decor": None,
                "extent": [round(float(x), 3) for x in ext],
                "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                "light": int(max(0, min(15, light))),
                "group": GROUP}
        if m.ladders:
            data["ladders"] = [[round(float(x), 3) for x in b] for b in m.ladders]
        p = os.path.join(ASSETS, "jungle/%s.json" % m.name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(data, f, indent=1)
        icon_png(model, A.arr, os.path.join(ASSETS, "textures/item/%s.png" % m.name),
                 yaw if icon_yaw is None else icon_yaw, (pitch + 8) if icon_pitch is None else icon_pitch)
    print("%s: %d cubes, etendue %s, %d colliders, %d echelles, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], len(m.colliders), len(m.ladders), light))
    rep = audit(model, A.arr, required, verbose=True)
    board(model, m.name, yaw=yaw, pitch=pitch, label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])),
          tag=tag)
    return model, rep


GENERATORS = ("pont_corde", "bannieres_rituelles", "lanternes_suspendues", "paniers_tresses", "plateforme_observation",
              "bassin_ancien")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    for w in which:
        mod = importlib.import_module("generate_jungle_" + w)
        _model, rep = mod.main()
        total += rep["defects"]
    print("GROUPE C (jungle) : DEFAUTS TOTAUX = %d" % total)
