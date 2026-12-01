"""Bibliotheque du GROUPE A des decorations de jungle (1.37.0) : bois, camps, tissus, metal.

    jungle_charrette_renversee, jungle_camp_abandonne, jungle_totem_casse, jungle_piege_pointes,
    jungle_cage_prisonnier, jungle_caisses_exploration, jungle_epave_tente
    (generateurs tools/jungle/generate_jungle_<cle>.py ; tout le groupe : python3 tools/jungle/junglelib_a.py all)

Copie adaptee de tools/necro/necrolib_c.py (meme chaine : boites, materiaux peints, resolveur, lumiere cuite, audit,
planches, finish) pour UNE seule variante (couleurs naturelles de jungle relevees sur la planche jungle.png) :

    import junglelib_a as ja
    m = ja.Model("jungle_camp_abandonne")        # os racine, os "detail", atlas unique du groupe
    m.box(m.root, "poteau", x0, y0, z0, x1, y1, z1, "bark")       # boite alignee, coordonnees en BLOCS
    f = m.frame((x, y, z), ja.rot(z=12))         # repere tourne (charrette basculee, totem penche) : les boites
    m.box(bone, "caisse", ..., "planks", frame=f) # y restent alignees, le resolveur travaille dans ce repere
    m.plane_xy(bone, "toile", x0, y0, x1, y1, z, "cut_canvas_a")  # PLAN : cube d'epaisseur 0, UNE face
    m.sprite(bone, "fronde", c, w, h, R, "cut_fern_a")            # plan tourne (feuilles, palmes, herbes)
    m.fx("fx_leaf_0", (x, y, z))                 # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    ja.finish(m, light=0)                        # resolve + export + descripteur + icone + audit + planche

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Materiaux "tuile" (64 px) plaques a 16 px par bloc ; materiaux "image" etires
sur la face (option sub = sous-rectangle, flip = miroir).

DECOUPES : les materiaux cut_* (fougeres, palmes, herbes, lianes, mousse pendante, toiles dechirees, fleurs, plaques
de sol irregulieres) ont des texels alpha 0 (trous, decoupes) ; tout cube qui en porte s'appelle cut_* (prefixe
automatique, regle de DA.is_cut). Les PLANS (epaisseur 0, une seule face : le chargeur BbModel la dessine des deux
cotes, twoSided) portent les feuillages et les tissus ; jamais deux faces coplanaires opposees.

AUDIT (zero defaut exige pour tout le reste) : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux
sens, plans compris), cubes < 1/64 (sauf plans a une seule face), plans a plusieurs faces, texels alpha hors
{0, 255}, faces pleines (non cut_*) sur texels transparents, trous parasites (couverture des faces pleines, methode
de tools/forge/forge_audit.py), contrat d'animation (os fx_* vides et de type connu, pulse_/flicker_ = cubes glow*,
sway_/wave_/wavez_/bob_ non vides, noms d'os uniques, <= 400 cubes, bornes).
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
import forgelib_deco as fd  # noqa: E402  (Painter, Bone, Box, Model)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out137")
REFDIR = os.path.join(SCRATCH, "ref137")
GROUP = "a"
ATLAS = "jungle_a"
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
SAFE_GAP = MIN_GAP * 1.12      # marge du resolveur (arrondis des rotations a 1e-4 px)
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# numero de case de la planche jungle.png
REF_NUM = {"jungle_charrette_renversee": 1, "jungle_camp_abandonne": 2, "jungle_totem_casse": 4,
           "jungle_piege_pointes": 6, "jungle_cage_prisonnier": 7, "jungle_caisses_exploration": 8,
           "jungle_epave_tente": 19}
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")

# ---------------------------------------------------------------- palette naturelle (relevee sur jungle.png)
_PAL = dict(
    wood="82603a", wood_l="a88250", wood_d="45301a", wood_g="7a6a52",
    crate="6c4a29", crate_l="98703f", crate_d="382410",
    bark="6e5536", bark_l="927248", bark_d="3a2a18",
    moss="5e8a14", moss_l="9abc2b", moss_d="34500a", moss_h="c4dc5a",
    fern="62aa1c", fern_l="94d43a", fern_d="336e10", fern_h="c8ee5c", fern2="4e9a18", fern2_l="7fc42e", fern2_d="2a5c0c",
    fern2_h="b2e24a", stake="9c7446", stake_l="c09a64", stake_d="5a3e20",
    stone="8a8780", stone_l="b2afa6", stone_d="55524c", mortar="3a3834",
    dirt="5a4028", dirt_l="7a5a3a", dirt_d="34241a",
    iron="645e56", iron_l="958c80", iron_d="36322c", rust="8a5226", rust_l="b06a30",
    canvas="b49c78", canvas_l="d6c09a", canvas_d="7e6648", canvas_dd="54442f",
    white="c4bcac", white_l="e2dccf", white_d="8a8272",
    purple="5e3c6a", purple_l="7e5a8c", purple_d="38223f",
    red="a8301e", red_l="d04a2a", red_d="641a10",
    teal="3c8c86", teal_l="6cbcb0", teal_d="245a56", cream="dcc89c",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    bone="e4dac2", bone_l="f6f0e2", bone_d="a8987a",
    ash="7a7670", ash_l="a8a49c", ash_d="3c3a36", char="2c2622", char_l="524840",
    gl="ffe08a", g="ffb43c", gd="d0741a", gw="fff6d0",
    paper="e6d6b0", paper_d="b49e74", ink="6a4a2a", pale="e2d2b6", pale_l="f4ead8", pale_d="b4a07e",
    gold="e8b84a", gold_d="9a6a1c", gem_g="3cc070", gem_b="3a9ad8",
    flower="c8283a", flower_l="f05060", flower_d="7a1424",
)
V = {k: rgb(c) for k, c in _PAL.items()}


# ---------------------------------------------------------------- peintres
class Painter(fd.Painter):
    def clear(self, i, j, c=None):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            c = c or V["moss_d"]
            self.a[self.v0 + j, self.u0 + i] = (c[0], c[1], c[2], 0)

    def clear_all(self, c=None):
        for j in range(self.h):
            for i in range(self.w):
                self.clear(i, j, c)

    def alpha(self, i, j):
        return 0 <= i < self.w and 0 <= j < self.h and self.a[self.v0 + j, self.u0 + i, 3] > 0


def _specks(p, cols, n):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        c = rng.choice(cols)
        p.put(i, j, p.jit(c, 6))
        if rng.random() < 0.5:
            p.put(i + 1, j, p.jit(c, 6))


def _moss_clumps(p, n, top=False):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top:
            j = rng.randrange(max(1, p.h // 4))
        r = rng.randint(1, 2)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.8:
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 8))


def _boards(p, base, light, dark, horizontal=True, bh=(4, 5), knots=True, nails=False):
    """Planches : lames de 4-5 px, joint sombre, arete claire, veines, noeuds, abouts."""
    rng = p.rng
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)

    def put(i, j, c):
        if horizontal:
            p.put(i, j, c)
        else:
            p.put(j, i, c)
    j = 0
    while j < H:
        h = min(rng.choice(bh), H - j)
        if H - j - h < 3:
            h = H - j
        tone = p.jit(base, 10)
        ph = rng.uniform(0, 6.3)
        for dj in range(h):
            for i in range(W):
                if dj == h - 1:
                    c = dark
                elif dj == 0:
                    c = mix(tone, light, 0.4)
                else:
                    k = 1.0 + 0.06 * math.sin(i * 0.33 + ph + dj * 1.7)
                    c = shade(tone, k)
                put(i, j + dj, p.jit(c, 3))
        for _ in range(rng.randint(2, 4)):          # veines
            i0, L = rng.randrange(W), rng.randint(4, 14)
            dj = rng.randint(1, max(1, h - 2))
            for d in range(L):
                put((i0 + d) % W, j + dj, mix(tone, dark, 0.45))
        for _ in range(rng.randint(0, 2)):          # abouts
            x = rng.randrange(W)
            for dj in range(h - 1):
                put(x, j + dj, dark)
            put((x + 1) % W, j + 1, mix(tone, light, 0.5))
        if knots and rng.random() < 0.5:
            i0, dj = rng.randrange(W), rng.randint(1, max(1, h - 2))
            put(i0, j + dj, dark)
            put((i0 + 1) % W, j + dj, mix(tone, dark, 0.6))
        if nails:
            for x in range(3, W, 16):
                put(x, j + 1, V["iron_d"])
        j += h


def p_planks(p):
    _boards(p, V["wood"], V["wood_l"], V["wood_d"], True)
    _moss_clumps(p, 3)


def p_planks_v(p):
    _boards(p, V["wood"], V["wood_l"], V["wood_d"], False)
    _moss_clumps(p, 3)


def p_crate(p):
    _boards(p, V["crate"], V["crate_l"], V["crate_d"], True, (4, 4, 5), nails=True)
    _specks(p, [V["moss"], V["moss_d"]], 6)


def p_crate_v(p):
    _boards(p, V["crate"], V["crate_l"], V["crate_d"], False, (4, 4, 5))
    _specks(p, [V["moss"], V["moss_d"]], 6)


def _grain(p, base, light, dark, horizontal):
    """Bois de poutre : fibres continues, quelques fentes et noeuds (sans joints)."""
    rng = p.rng
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)
    rows = [rng.uniform(-1, 1) for _ in range(H)]
    for j in range(H):
        for i in range(W):
            k = 1.0 + 0.08 * rows[j] + 0.05 * math.sin(i * 0.21 + j * 0.9)
            c = shade(base, k)
            if (j % 4 == 3 and (i + j * 5) % 11 < 7):
                c = mix(c, dark, 0.35)
            if j % 4 == 0 and (i + j * 3) % 13 < 5:
                c = mix(c, light, 0.25)
            if horizontal:
                p.put(i, j, p.jit(c, 3))
            else:
                p.put(j, i, p.jit(c, 3))
    for _ in range(W // 8):
        i0, j0, L = rng.randrange(W), rng.randrange(H), rng.randint(5, 16)
        for d in range(L):
            if horizontal:
                p.put((i0 + d) % W, j0, dark)
            else:
                p.put(j0, (i0 + d) % W, dark)


def p_beam_h(p):
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], True)
    _moss_clumps(p, 2)


def p_beam_v(p):
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], False)
    _moss_clumps(p, 2)


def p_bark(p):
    """Ecorce de poteau / tronc : fibres verticales sombres, plaques claires, mousse en taches."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        base = V["bark"] if (i // 3) % 2 else mix(V["bark"], V["bark_l"], 0.3)
        for j in range(p.h):
            c = shade(base, 1.0 + 0.1 * math.sin(j * 0.35 + ph))
            if i % 5 == 4 and (j + int(ph * 3)) % 9 < 6:
                c = V["bark_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 4):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 6)):
            p.put(i, j + d, V["bark_l"] if d == 0 else mix(V["bark"], V["bark_l"], 0.5))
    _moss_clumps(p, 5)


def p_palm(p):
    """Tronc de palmier : anneaux horizontaux tous les 3-4 px, ecailles."""
    rng = p.rng
    for j in range(p.h):
        ring = j % 4
        for i in range(p.w):
            c = V["bark"] if ring else V["bark_d"]
            if ring == 1:
                c = mix(V["bark"], V["bark_l"], 0.5)
            if (i + (j // 4) * 3) % 6 == 0 and ring:
                c = mix(c, V["bark_d"], 0.4)
            p.put(i, j, p.jit(c, 5))
    _specks(p, [V["moss"], V["moss_d"]], 10)


def p_end(p):
    """Bois de bout : cernes concentriques."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = mix(V["wood_l"], V["wood"], min(1, r))
            if int(r * 5) % 2:
                c = shade(c, 0.88)
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["bark_d"]
            p.put(i, j, p.jit(c, 4))


def p_stone(p):
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 10, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 7)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
    _moss_clumps(p, 6)


def p_block(p):
    """Pierre biseautee (image etiree) : pierres du foyer, socle."""
    w, h = p.w, p.h
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 7, 0.1, 0.1)
    for i in range(w):
        p.put(i, 0, V["stone_l"])
        p.put(i, h - 1, V["mortar"])
    for j in range(h):
        p.put(0, j, V["stone_l"])
        p.put(w - 1, j, V["stone_d"])
    rng = p.rng
    i, j = rng.randrange(3, w - 3), 1
    for _k in range(rng.randint(3, 5)):
        p.put(i, j, V["mortar"])
        i += rng.choice((-1, 0, 1))
        j += 1


def p_dirt(p):
    p.cells(V["dirt"], V["dirt_l"], V["dirt_d"], 2, 2, 10, 0.2, 0.3)
    _specks(p, [V["stone"], V["stone_d"], V["dirt_d"]], 30)


def p_moss(p):
    p.cells(V["moss"], V["moss_l"], V["moss_d"], 2, 2, 12, 0.4, 0.4, True)
    _specks(p, [V["moss_h"]], 12)


def p_iron(p):
    """Fer rouille : plaques sombres, rouille orangee en taches et coulures, rivets clairs."""
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(18):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 4)):
            p.put(i, j + d, p.jit(V["rust"] if d else V["rust_l"], 8))
    for i in range(4, p.w, 8):
        for j in range(4, p.h, 8):
            p.put(i, j, V["iron_l"])


def _rope(p, horizontal):
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)
    for j in range(H):
        for i in range(W):
            t = (i + j) % 4
            c = (V["rope_l"], V["rope"], V["rope"], V["rope_d"])[t]
            if horizontal:
                p.put(i, j, p.jit(c, 5))
            else:
                p.put(j, i, p.jit(c, 5))


def p_rope_h(p):
    _rope(p, True)


def p_rope_v(p):
    _rope(p, False)


def p_canvas(p):
    """Toile delavee opaque (bords epais, sacs) : trame, plis, taches."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            f = math.sin(i * 0.45) * 0.5 + 0.5
            c = mix(V["canvas"], V["canvas_l"], 0.35 * f)
            if (i + j) % 2 == 0:
                c = shade(c, 0.96)
            p.put(i, j, p.jit(c, 4))
    for _ in range(8):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for di in range(-2, 3):
            for dj in range(-1, 2):
                if rng.random() < 0.6:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(V["canvas_d"], 6))


def p_sack(p):
    """Toile de jute (sac) : trame grossiere."""
    for j in range(p.h):
        for i in range(p.w):
            c = V["canvas_d"] if (i % 3 == 0) ^ (j % 3 == 0) else mix(V["canvas_d"], V["canvas"], 0.5)
            p.put(i, j, p.jit(c, 6))


def p_ash(p):
    p.cells(V["ash"], V["ash_l"], V["ash_d"], 2, 2, 10, 0.35, 0.3)
    _specks(p, [V["char"], V["char_l"], V["ash_l"]], 40)


def p_char(p):
    """Bois carbonise : craquelures, aretes de cendre."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["char"] if (i // 3 + j // 2) % 3 else V["char_l"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(30):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["ash"])
        p.put(i + 1, j, V["ash_d"])


def p_paint(base, light, dark):
    def paint(p):
        _grain(p, base, light, dark, False)
        rng = p.rng
        for _ in range(14):                   # peinture ecaillee : bois nu dessous
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for di in range(rng.randint(1, 3)):
                p.put(i + di, j, p.jit(V["wood"], 6))
        _moss_clumps(p, 3)
    return paint


def p_totem_face(p):
    """Visage du totem (image etiree 16 x 16) : front rouge, sourcils cremes, yeux blancs a pupille, nez."""
    w, h = p.w, p.h
    _grain(p, V["red"], V["red_l"], V["red_d"], False)
    for i in range(w):
        for j in range(4):
            p.put(i, j, p.jit(V["wood"] if (i + j) % 5 else V["wood_d"], 4))
    for i in range(2, 7):
        p.put(i, 5, V["cream"])
        p.put(w - 1 - i, 5, V["cream"])
    for (i0, i1) in ((2, 6), (w - 6, w - 2)):
        for i in range(i0, i1):
            for j in (6, 7):
                p.put(i, j, V["bone_l"])
        p.put(i0 + 2, 7, V["char"])
        p.put(i0 + 1, 7, V["char"])
    for j in range(6, 13):
        p.put(w // 2 - 1, j, V["wood_d"])
        p.put(w // 2, j, mix(V["red"], V["wood"], 0.5))
    for i in range(w // 2 - 2, w // 2 + 2):
        p.put(i, 12, V["wood_d"])
    for j in range(9, 15):
        p.put(1, j, V["teal"])
        p.put(w - 2, j, V["teal"])
    for i in range(w):
        p.put(i, h - 1, V["red_d"])


def p_totem_mouth(p):
    """Bouche ouverte du totem : levres rouges, dents cremes, gorge sombre."""
    w, h = p.w, p.h
    _grain(p, V["red"], V["red_l"], V["red_d"], False)
    p.rect(2, w - 2, 4, h - 3, V["char"])
    p.rect(3, w - 3, 6, h - 4, rgb("1a1410"))
    for i in range(3, w - 3):
        if i % 2:
            p.put(i, 4, V["bone_l"])
            p.put(i, 5, V["bone"])
            p.put(i, h - 4, V["bone"])
    for i in range(w):
        p.put(i, 0, V["cream"] if i % 3 else V["red_d"])
        p.put(i, h - 1, V["red_d"])
    for j in range(h):
        p.put(0, j, V["red_d"])
        p.put(w - 1, j, V["red_d"])


def p_totem_band(p):
    """Bande peinte du totem : motifs rouges, sarcelle et cremes sur le bois."""
    w, h = p.w, p.h
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], False)
    for i in range(w):
        q = (i // 4) % 3
        c = (V["red"], V["teal"], V["red_l"])[q]
        for j in range(1, h - 1):
            if (j + i) % 4 != 0:
                p.put(i, j, p.jit(c, 6))
        if i % 4 == 0:
            for j in range(h):
                p.put(i, j, V["cream"])
    for i in range(w):
        p.put(i, 0, V["wood_d"])
        p.put(i, h - 1, V["wood_d"])


def p_skull(p):
    """Crane vu de face (8 x 8) : orbites, nez, dents."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["bone"], 5)
    for i in range(w):
        p.put(i, 0, V["bone_l"])
    for (i0, j0) in ((1, 3), (w - 3, 3)):
        p.rect(i0, i0 + 2, j0, j0 + 2, V["char"])
    p.put(w // 2 - 1, 5, V["bone_d"])
    p.put(w // 2, 5, V["bone_d"])
    for i in range(1, w - 1):
        p.put(i, h - 1, V["bone_d"] if i % 2 else V["bone_l"])


def p_pale(p):
    """Bois taille a vif (pointes des pieux) : clair, fibres longitudinales."""
    _grain(p, V["pale"], V["pale_l"], V["pale_d"], False)


def p_bone(p):
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 2, 2, 6, 0.3, 0.3)


def p_paper(p):
    """Parchemin / carte : lignes d'encre, bords jaunis."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["paper"], 5)
    for j in range(2, h - 1, 2):
        for i in range(1, w - 1):
            if p.rng.random() < 0.7:
                p.put(i, j, V["ink"])
    for i in range(w):
        p.put(i, 0, V["paper_d"])
        p.put(i, h - 1, V["paper_d"])
    for j in range(h):
        p.put(0, j, V["paper_d"])
        p.put(w - 1, j, V["paper_d"])


def p_gold(p):
    p.cells(V["gold"], rgb("ffe08a"), V["gold_d"], 2, 2, 10, 0.4, 0.3)


def p_gem(col):
    def paint(p):
        for j in range(p.h):
            for i in range(p.w):
                c = mix(col, (255, 255, 255), 0.45) if (i + j) < 2 else (shade(col, 0.7) if i + j > 4 else col)
                p.put(i, j, c)
    return paint


def p_wax(p):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(mix(rgb("efe2b8"), rgb("c8b07a"), j / p.h), 4))


def p_glow_lantern(p):
    """Vitre de lanterne allumee : verre orange, coeur clair, montants sombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.55) / (h / 2))
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, d * 1.05)), 5))
    for i in range(w):
        p.put(i, 0, V["gd"])
        p.put(i, h - 1, V["gd"])


def p_glow_flame(p):
    w, h = p.w, p.h
    for j in range(h):
        t = j / max(1, h - 1)
        for i in range(w):
            c = mix(V["g"], V["gw"], t) if t > 0.3 else mix(V["gd"], V["g"], t / 0.3)
            if i in (0, w - 1):
                c = mix(c, V["gd"], 0.4)
            p.put(i, j, p.jit(c, 5))


# ---------------------------------------------------------------- materiaux decoupes (alpha 0 / 255)
def _ragged_cloth(p, base, light, dark, holes=3, teeth=(3, 9), strips=False, folds=0.45, seed_top=0, sag=0, seed=None,
                  big=0):
    """Toile dechiree : haut droit, bas en dents irregulieres (ou longues lanieres), trous ourles de sombre. seed :
    meme decoupe pour deux couleurs (toile exterieure claire / interieure dans l'ombre)."""
    if seed is not None:
        p.rng = random.Random(seed)
    rng = p.rng
    w, h = p.w, p.h
    p.clear_all(dark)
    length = []
    i = 0
    while i < w:
        cw = rng.randint(1, 3)
        if strips and rng.random() < 0.35:
            L = h - rng.randint(0, 2)
        else:
            L = h - rng.randint(*teeth)
        L = max(seed_top + 3, min(h, L))
        for d in range(cw):
            length.append(L - (1 if d == cw - 1 and rng.random() < 0.5 else 0))
        i += cw
    top = [int(round(sag * (1 - (2.0 * (i + 0.5) / w - 1) ** 2))) for i in range(w)]
    for i in range(w):
        length[i] = min(h, length[i] + (top[i] * 2) // 3)
        for j in range(top[i], length[i]):
            f = math.sin(i * folds + 0.7) * 0.5 + 0.5
            c = mix(base, light, 0.45 * f)
            if f < 0.18:
                c = mix(base, dark, 0.35)
            if (i * 3 + j * 7) % 17 == 0:
                c = mix(c, dark, 0.3)
            if j >= length[i] - 2:
                c = mix(c, dark, 0.45)          # bord effiloche sombre
            p.put(i, j, p.jit(c, 4))
    for _ in range(holes):
        ci, cj = rng.randrange(2, w - 2), rng.randrange(seed_top + 3, max(seed_top + 4, h - 4))
        rx, ry = rng.randint(1, 3 + big), rng.randint(1, 2 + big)
        for j in range(cj - ry - 1, cj + ry + 2):
            for i in range(ci - rx - 1, ci + rx + 2):
                d = ((i - ci) / (rx + 0.5)) ** 2 + ((j - cj) / (ry + 0.5)) ** 2
                if d <= 1.0:
                    p.clear(i, j, dark)
                elif d <= 1.9 and p.alpha(i, j):
                    p.put(i, j, p.jit(dark, 5))
    for _ in range(int(w * h / 60)):        # taches de moisissure / boue
        i, j = rng.randrange(w), rng.randrange(h)
        if p.alpha(i, j):
            p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.5), 4))


def p_cut_canvas_a(p):
    _ragged_cloth(p, V["canvas"], V["canvas_l"], V["canvas_d"], holes=3, teeth=(3, 15))


def p_cut_canvas_b(p):
    _ragged_cloth(p, mix(V["canvas"], V["canvas_d"], 0.25), V["canvas_l"], V["canvas_dd"], holes=5, teeth=(2, 12))


def p_cut_canvas_swag(p):
    _ragged_cloth(p, V["canvas"], V["canvas_l"], V["canvas_d"], holes=1, teeth=(4, 13), sag=7)


def p_cut_tent_out(p):
    _ragged_cloth(p, V["canvas"], V["canvas_l"], V["canvas_d"], holes=4, teeth=(2, 12), seed=4242)


def p_cut_tent_in(p):
    _ragged_cloth(p, shade(V["canvas_d"], 0.72), shade(V["canvas_d"], 0.95), shade(V["canvas_dd"], 0.7), holes=4,
                  teeth=(2, 12), seed=4242)


def p_cut_wreck_a(p):
    """Toile d'epave : grands trous ourles, bas en longues dents effilochees."""
    _ragged_cloth(p, V["canvas"], V["canvas_l"], V["canvas_d"], holes=6, teeth=(3, 16), strips=True, big=3, seed=777)


def p_cut_wreck_b(p):
    _ragged_cloth(p, mix(V["canvas"], V["canvas_l"], 0.3), V["canvas_l"], V["canvas_d"], holes=5, teeth=(2, 14), big=2,
                  seed=778)


def p_cut_tent_back(p):
    """Fond triangulaire d'une tente (interieur dans l'ombre) : toile sombre en triangle, bas effiloche."""
    w, h = p.w, p.h
    _ragged_cloth(p, shade(V["canvas_d"], 0.62), shade(V["canvas_d"], 0.8), shade(V["canvas_dd"], 0.6), holes=1,
                  teeth=(0, 3))
    for j in range(h):
        half = (j + 1) / float(h) * (w / 2.0)
        for i in range(w):
            if abs(i + 0.5 - w / 2.0) > half:
                p.clear(i, j, V["canvas_dd"])


def p_cut_canvas_c(p):
    _ragged_cloth(p, V["canvas"], V["canvas_l"], V["canvas_d"], holes=1, teeth=(4, 14), strips=True)


def p_cut_cloth_white(p):
    _ragged_cloth(p, V["white"], V["white_l"], V["white_d"], holes=4, teeth=(4, 10), strips=True, folds=0.6)


def p_cut_cloth_purple(p):
    _ragged_cloth(p, V["purple"], V["purple_l"], V["purple_d"], holes=1, teeth=(2, 8))


def p_cut_cloth_red(p):
    """Laniere de tissu rouge du totem : motifs cremes, bas en franges."""
    _ragged_cloth(p, V["red"], V["red_l"], V["red_d"], holes=0, teeth=(1, 6), folds=1.2)
    for j in range(2, p.h - 6, 5):
        for i in range(1, p.w - 1):
            if p.alpha(i, j):
                p.put(i, j, V["gold"] if (i + j) % 3 else V["cream"])


def p_cut_fern(base, light, dark, hl):
    """Fronde de fougere (u = long de la fronde, base a gauche) : rachis, folioles obliques de 2 px vers la pointe,
    de plus en plus courtes, separees par une encoche."""
    def paint(p):
        w, h = p.w, p.h
        p.clear_all(dark)
        mid = h // 2
        for i0 in range(0, w - 2, 3):
            t = i0 / float(w)
            L = max(1, int(round((h / 2.0 - 0.5) * (1 - t ** 1.5) + 0.3)))
            for side in (-1, 1):
                for d in range(1, L + 1):
                    x = i0 + int(d * 0.75)
                    y = mid + side * d - (1 if side > 0 else 0)
                    c = light if d == 1 else base
                    if d == L:
                        c = dark if side > 0 else base
                    if side < 0 and d == 2 and p.rng.random() < 0.4:
                        c = hl
                    p.put(x, y, p.jit(c, 6))
                    p.put(x + 1, y, p.jit(mix(c, dark, 0.25), 6))
        for i in range(w - 1):
            p.put(i, mid - 1 if i < w * 0.8 else mid, p.jit(mix(base, dark, 0.45), 4))
    return paint


def p_cut_fern_bush(base, light, dark, hl):
    """Touffe de fougere vue de cote (plan vertical, base en bas au centre) : 7 a 9 frondes pennees qui partent du
    pied en eventail, se courbent vers l'exterieur et retombent ; folioles perpendiculaires qui raccourcissent."""
    def paint(p):
        w, h = p.w, p.h
        p.clear_all(dark)
        rng = p.rng
        nf = 9
        order = sorted(range(nf), key=lambda k: abs(k - (nf - 1) / 2.0), reverse=True)
        for k in order:                       # les frondes laterales d'abord, celles du centre par-dessus
            a0 = math.radians(-78 + 156.0 * k / (nf - 1) + rng.uniform(-6, 6))
            L = h * rng.uniform(0.95, 1.2) * (1.0 + 0.25 * abs(math.sin(a0)))
            x, y = w / 2.0 + rng.uniform(-1.5, 1.5), h - 0.5
            n = int(L * 1.15)
            for st in range(n):
                t = st / float(n)
                ang = a0 * (0.5 + 0.8 * t)
                dx, dy = math.sin(ang), -math.cos(ang) + 1.1 * t * t * abs(math.sin(a0))
                nn = math.hypot(dx, dy)
                dx, dy = dx / nn, dy / nn
                x += dx * 0.9
                y += dy * 0.9
                p.put(int(x), int(y), p.jit(mix(base, dark, 0.35), 4))
                p.put(int(x + 1), int(y), p.jit(mix(base, dark, 0.2), 4))
                if st % 2 == 0 and st > 0:
                    ll = max(1, int(round((1 - t) * 4.6 + 0.6)))
                    px, py = -dy, dx
                    for side in (-1, 1):
                        for d in range(1, ll + 1):
                            c = light if side < 0 else base
                            if d == ll:
                                c = hl if (side < 0 and rng.random() < 0.4) else (dark if side > 0 else base)
                            p.put(int(x + px * d * side + dx * d * 0.45), int(y + py * d * side + dy * d * 0.45), p.jit(c, 6))
    return paint


def p_stake(p):
    """Bois de pieu (clair, fibres verticales, noeuds)."""
    _grain(p, V["stake"], V["stake_l"], V["stake_d"], False)
    _moss_clumps(p, 2)


def p_cut_palm(p):
    """Palme (u = long de la palme, base a gauche) : nervure haute, folioles longues pendantes, separees."""
    w, h = p.w, p.h
    p.clear_all(V["fern_d"])
    rng = p.rng
    rib = 2
    for i in range(w):
        p.put(i, rib, V["moss_d"] if i < w - 2 else V["fern_d"])
        p.put(i, rib - 1, V["fern"] if i % 3 else V["fern_l"])
    i = 1
    while i < w - 1:
        t = i / w
        L = int(round((h - rib - 1) * (1 - 0.6 * t) * rng.uniform(0.75, 1.0)))
        for d in range(L):
            x = i + d // 4
            c = V["fern_l"] if d < 2 else (V["fern"] if d < L - 2 else V["fern_d"])
            p.put(x, rib + 1 + d, p.jit(c, 6))
            if d < L - 2:
                p.put(x + 1, rib + 1 + d, p.jit(mix(c, V["fern_d"], 0.3), 6))
        if rng.random() < 0.7:
            p.put(i, rib - 2, V["fern_h"])
        i += 3


def p_cut_grass(p):
    """Touffe d'herbe : brins de 1 px, hauteurs et inclinaisons variees."""
    w, h = p.w, p.h
    p.clear_all(V["moss_d"])
    rng = p.rng
    for i in range(0, w):
        if rng.random() < 0.25:
            continue
        L = rng.randint(h // 3, h)
        lean = rng.choice((-1, 0, 0, 1))
        x = i
        for d in range(L):
            j = h - 1 - d
            if d and d % 4 == 0:
                x += lean
            c = V["moss_d"] if d < 2 else (V["moss"] if d < L * 0.6 else V["moss_l"])
            if d == L - 1:
                c = V["moss_h"]
            p.put(x, j, p.jit(c, 7))


def p_cut_vine(p):
    """Liane pendante (haut = attache) : brin ondulant, feuilles de 2-3 px alternees."""
    w, h = p.w, p.h
    p.clear_all(V["moss_d"])
    rng = p.rng
    x = w // 2
    for j in range(h):
        if j % 5 == 4:
            x = max(2, min(w - 3, x + rng.choice((-1, 1))))
        p.put(x, j, V["moss_d"])
        if j % 4 == 1 and j < h - 2:
            side = 1 if (j // 4) % 2 else -1
            for di in range(1, 3 + (1 if j < h * 0.7 else 0)):
                p.put(x + side * di, j, p.jit(V["moss_l"] if di == 1 else V["moss"], 6))
                p.put(x + side * di, j + 1, p.jit(V["moss"] if di < 3 else V["moss_d"], 6))


def p_cut_moss(p):
    """Rideau de mousse pendante : brins de 1-2 px de longueurs inegales, haut plein."""
    w, h = p.w, p.h
    p.clear_all(V["moss_d"])
    rng = p.rng
    i = 0
    while i < w:
        cw = rng.randint(1, 2)
        L = rng.randint(h // 3, h)
        for d in range(cw):
            for j in range(min(h, L - d)):
                c = V["moss_l"] if j < 2 else (V["moss"] if (j + i) % 5 else V["moss_d"])
                if j > L - 3:
                    c = V["moss_d"]
                if rng.random() < 0.06:
                    c = V["moss_h"]
                p.put(i + d, j, p.jit(c, 6))
        i += cw
    for i in range(w):
        p.put(i, 0, V["moss_l"])


def p_cut_flower(p):
    """Fleur rouge (case du piege) : petales en etoile, coeur, tige et feuilles."""
    w, h = p.w, p.h
    p.clear_all(V["flower_d"])
    cx, cy = w // 2, h // 3
    for j in range(h):
        for i in range(w):
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            if r < 2.0 + 1.6 * abs(math.cos(a * 2.5)):
                c = V["flower_l"] if dy < 0 else V["flower"]
                if r > 3.0:
                    c = V["flower_d"]
                p.put(i, j, p.jit(c, 6))
    p.put(cx, cy, V["gold"])
    p.put(cx - 1, cy, V["gold"])
    for j in range(cy + 3, h):
        p.put(cx, j, V["fern_d"])
    for d in range(3):
        p.put(cx - 1 - d, h - 3 + d // 2, V["fern"])
        p.put(cx + 1 + d, h - 4 + d // 2, V["fern_l"])


def p_cut_patch(base, light, dark, extra):
    """Plaque de sol irreguliere (vue de dessus, posee a plat) : contour dechiquete, jamais carre."""
    def paint(p):
        w, h = p.w, p.h
        p.clear_all(dark)
        rng = p.rng
        ph = [rng.uniform(0, 6.3) for _ in range(4)]
        for j in range(h):
            for i in range(w):
                dx, dy = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
                a = math.atan2(dy, dx)
                r = math.hypot(dx, dy)
                lim = 0.78 + 0.12 * math.sin(3 * a + ph[0]) + 0.07 * math.sin(5 * a + ph[1]) + 0.05 * math.sin(9 * a + ph[2])
                if r < lim - (0.06 if (i + j) % 3 == 0 else 0):
                    c = base if rng.random() < 0.6 else (light if rng.random() < 0.5 else dark)
                    if rng.random() < 0.07:
                        c = rng.choice(extra)
                    p.put(i, j, p.jit(c, 7))
    return paint


def p_cut_fletch(p):
    p.clear_all(V["bone_d"])
    for j in range(p.h):
        for i in range(p.w):
            if i >= (p.h - 1 - j) // 2:
                p.put(i, j, V["bone_l"] if j < p.h // 2 else V["bone"])


def p_cut_bars(p):
    """Barreaux de fer (comme les barreaux vanilla) : colonnes de 2 px tous les 5 px, rouille, fond decoupe."""
    w, h = p.w, p.h
    p.clear_all(V["iron_d"])
    for i in range(w):
        if i % 5 not in (2, 3):
            continue
        for j in range(h):
            c = V["iron_l"] if i % 5 == 2 else V["iron"]
            if p.rng.random() < 0.05:
                c = V["rust"] if p.rng.random() < 0.6 else V["rust_l"]
            p.put(i, j, p.jit(c, 5))


def p_cut_dome(p):
    """Pan de dome de cage (trapeze) : aretiers epais sur les cotes obliques, barreaux qui convergent vers le haut."""
    w, h = p.w, p.h
    p.clear_all(V["iron_d"])
    top = 0.22

    def line(x0, y0, x1, y1, th):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for k in range(n + 1):
            t = k / float(n)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for d in range(th):
                c = V["iron_l"] if d == 0 else V["iron"]
                if p.rng.random() < 0.1:
                    c = V["rust"]
                p.put(int(x) + d, int(y), p.jit(c, 5))
    for k in range(5):
        xb = 2.5 + k * (w - 5) / 4.0
        xt = w / 2 + (xb - w / 2) * top
        line(xb - 1, h - 1, xt - 1, 0, 2 if 0 < k < 4 else 3)


def p_cut_rope_coil(p):
    """Rouleau de corde vu de dessus (anneaux concentriques), centre vide."""
    w, h = p.w, p.h
    p.clear_all(V["rope_d"])
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            if 0.32 < r <= 1.0:
                ring = int(r * 7) % 2
                p.put(i, j, p.jit(V["rope_l"] if ring else V["rope_d"], 5))


# (nom: largeur, hauteur, peintre) ; largeur 64 = tuile au monde, sinon image etiree ; cut_* = alpha 0 / 255
MATERIALS = {
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "bark": (64, 64, p_bark), "palm": (64, 64, p_palm),
    "stone": (64, 64, p_stone), "dirt": (64, 64, p_dirt), "moss": (64, 64, p_moss), "iron": (64, 64, p_iron),
    "rope_h": (64, 64, p_rope_h), "rope_v": (64, 64, p_rope_v), "canvas": (64, 64, p_canvas),
    "sack": (64, 64, p_sack),
    "ash": (64, 64, p_ash), "char": (64, 64, p_char),
    "paint_red": (64, 64, p_paint(V["red"], V["red_l"], V["red_d"])),
    "paint_teal": (64, 64, p_paint(V["teal"], V["teal_l"], V["teal_d"])),
    "bone": (64, 64, p_bone), "gold": (64, 64, p_gold), "pale": (64, 64, p_pale), "stake": (64, 64, p_stake),
    # images
    "cut_canvas_a": (48, 32, p_cut_canvas_a), "cut_canvas_b": (48, 32, p_cut_canvas_b),
    "cut_canvas_c": (40, 32, p_cut_canvas_c), "cut_canvas_swag": (48, 24, p_cut_canvas_swag),
    "cut_tent_out": (48, 32, p_cut_tent_out), "cut_tent_in": (48, 32, p_cut_tent_in),
    "cut_tent_back": (32, 24, p_cut_tent_back),
    "cut_wreck_a": (48, 32, p_cut_wreck_a), "cut_wreck_b": (48, 32, p_cut_wreck_b),
    "cut_fern_bush": (32, 24, p_cut_fern_bush(V["fern"], V["fern_l"], V["fern_d"], V["fern_h"])),
    "cut_fern_bush_b": (32, 24, p_cut_fern_bush(V["fern2"], V["fern2_l"], V["fern2_d"], V["fern2_h"])), "cut_cloth_white": (48, 32, p_cut_cloth_white),
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["dirt"]])),
    "cut_patch_dirt": (32, 32, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["ash_d"]])),
    "cut_patch_ash": (32, 32, p_cut_patch(V["ash"], V["ash_l"], V["ash_d"], [V["char"], V["char_l"]])),
    "cut_palm": (32, 12, p_cut_palm), "cut_cloth_purple": (32, 24, p_cut_cloth_purple),
    "cut_fern_a": (32, 14, p_cut_fern(V["fern"], V["fern_l"], V["fern_d"], V["fern_h"])),
    "cut_fern_b": (32, 14, p_cut_fern(V["fern2"], V["fern2_l"], V["fern2_d"], V["fern2_h"])),
    "cut_moss": (16, 24, p_cut_moss), "cut_vine": (8, 32, p_cut_vine), "cut_grass": (16, 12, p_cut_grass),
    "cut_cloth_red": (8, 24, p_cut_cloth_red), "cut_flower": (12, 12, p_cut_flower),
    "cut_rope_coil": (16, 16, p_cut_rope_coil), "cut_bars": (24, 32, p_cut_bars), "cut_dome": (24, 12, p_cut_dome), "cut_fletch": (4, 6, p_cut_fletch),
    "totem_face": (16, 16, p_totem_face), "totem_mouth": (16, 16, p_totem_mouth), "totem_band": (16, 8, p_totem_band),
    "end": (16, 16, p_end), "block": (16, 16, p_block), "skull": (8, 8, p_skull), "paper": (8, 10, p_paper),
    "wax": (4, 8, p_wax), "gem_g": (4, 4, p_gem(V["gem_g"])), "gem_b": (4, 4, p_gem(V["gem_b"])),
    "glow_lantern": (8, 10, p_glow_lantern), "glow_flame": (4, 8, p_glow_flame),
}
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 448          # materiaux en y < 448 ; dessous, zones de lumiere cuite des decorations eclairees
ZONES = {"jungle_cage_prisonnier": (0, 448), "jungle_camp_abandonne": (256, 448)}
ZONE_W, ZONE_H = 256, 64


class Atlas:
    """Atlas unique du groupe (512 x 512). save(owner) repeint les materiaux et la zone de owner, et garde les zones
    des autres decorations telles qu'elles sont dans le fichier deja ecrit."""

    def __init__(self):
        self.regions = {}
        x = y = row = 0
        for name, (w, h, _pa) in MATERIALS.items():
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS")
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["dirt_d"]
        a[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
            u0, v0, _w, _h = self.regions[name]
            painter(Painter(a, u0, v0, w, h, 2000 + i * 41))
        self.arr = a
        self.base = a.copy()

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy = ZONES[owner]
            self.arr[zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self):
        return os.path.join(ASSETS, "textures/entity/%s.png" % ATLAS)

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


# ---------------------------------------------------------------- rotations et reperes
def rot(x=0.0, y=0.0, z=0.0):
    """Matrice de rotation : d'abord x, puis y, puis z (degres)."""
    return _rz(z) @ _ry(y) @ _rx(x)


def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def basis(u, v):
    """Matrice dont les colonnes sont u (normalise), v (orthogonalise) et u x v."""
    u = np.array(u, float)
    u /= np.linalg.norm(u)
    v = np.array(v, float)
    v = v - u * np.dot(u, v)
    v /= np.linalg.norm(v)
    return np.column_stack([u, v, np.cross(u, v)])


class Frame:
    """Repere tourne : p_monde = parent(R (p - pivot) + pivot). Les boites d'un repere sont alignees sur ses axes ;
    le resolveur les traite entre elles (faces cachees, ecarts de 1/64)."""
    _n = 0

    def __init__(self, pivot, R, parent=None):
        Frame._n += 1
        self.id = Frame._n
        self.pivot = np.array(pivot, float)
        self.R = np.array(R, float)
        self.parent = parent

    def apply(self, p):
        q = self.R @ (np.asarray(p, float) - self.pivot) + self.pivot
        return self.parent.apply(q) if self.parent else q

    def Rw(self):
        return self.parent.Rw() @ self.R if self.parent else self.R


# ---------------------------------------------------------------- modele
class Bone(fd.Bone):
    pass


def _fkey(b):
    return 0 if b.frame is None else b.frame.id


def _wminy(b):
    """Plus bas point (monde) de la boite b."""
    if b.frame is None:
        return float(b.lo[1])
    return min(float(b.frame.apply([(b.lo, b.hi)[i][0], (b.lo, b.hi)[j][1], (b.lo, b.hi)[k][2]])[1])
               for i in (0, 1) for j in (0, 1) for k in (0, 1))


class Model(fd.Model):
    """Modele a boites alignees (dans le monde ou dans un repere tourne) + plans, atlas du groupe A."""

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self._names = {}
        self._prop = None

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def prop(self, name):
        """Contexte : les boites creees dedans forment un objet DEPLACABLE d'un bloc par jiggle_holes (caillou,
        bougies, lance...). Les boites tournees sur elles-memes (rot=) sont deplacables par defaut."""
        m = self

        class _Ctx:
            def __enter__(self):
                self.prev = m._prop
                m._prop = name

            def __exit__(self, *a):
                m._prop = self.prev
        return _Ctx()

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def frame(self, pivot, R, parent=None):
        return Frame(pivot, R, parent)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def uniq(self, name):
        n = self._names.get(name, 0)
        self._names[name] = n + 1
        return name if n == 0 else "%s_%d" % (name, n)

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, frame=None, rot=None, plane=None, flip=False, vflip=False,
            sub=None, ground=True, kw_own=False):
        """Boite (lo, hi) ; frame = repere tourne ; rot = matrice : boite tournee autour de son centre (son propre
        repere) ; plane = axe (0, 1, 2) d'un PLAN d'epaisseur 0 (une seule face, celle de mat). sub = sous-rectangle
        (fu0, fv0, fu1, fv1) d'une image ; flip / vflip = miroir. Une boite posee au sol (y0 = 0, repere monde) n'a
        pas de face du dessous."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):
            if k == plane:
                c = (hi[k] + lo[k]) / 2
                lo[k] = hi[k] = c
            elif hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        own = rot is not None or kw_own
        if rot is not None:
            frame = Frame([(lo[k] + hi[k]) / 2 for k in range(3)], rot, frame)
        if frame is None and plane is None and lo[1] < 0:
            hi[1] -= lo[1]
            lo[1] = 0.0
        if isinstance(mat, str):
            mat = {"all": mat}
        faces = {}
        cut = False
        for k in KEYS:
            mm = mat.get(k, mat.get("all"))
            if plane is not None and k != "+" + "xyz"[plane]:
                mm = None
            if mm is None:
                faces[k] = None
            elif isinstance(mm, tuple):
                faces[k] = mm
            else:
                faces[k] = (mm, "tile" if MATERIALS[mm][0] >= T else "stretch")
                cut = cut or mm in CUT
        if ground and frame is None and plane is None and abs(lo[1]) < 1e-9:
            faces["-y"] = None
        if cut and not name.startswith(("cut_", "glow_cut_")):
            name = ("glow_cut_" + name[4:].lstrip("_")) if name.startswith("glow") else "cut_" + name
        b = fd.Box(bone, name, lo, hi, faces)
        b.frame = frame
        if own and frame is not None and frame.parent is None:
            cs = np.array([frame.apply([(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]])
                           for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            dy = 0.003 - cs[:, 1].min()
            if dy > 0:
                frame.pivot[1] += dy
                b.lo[1] += dy
                b.hi[1] += dy
            if ground and plane is None and abs(frame.R[1, 1]) > 0.999 and cs[:, 1].min() + max(dy, 0) < 0.08:
                b.faces["-y"] = None      # boite tournee autour de y posee au sol : dessous jamais vu
        b.plane = plane
        b.flip, b.vflip, b.sub = flip, vflip, sub
        b.prop = self._prop or (name if (rot is not None and plane is None) else None)
        b.cover = not cut and plane is None
        b.rot = None if frame is None else True
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, **kw):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, **kw)

    # ------------------------------------------------------------ plans
    def plane_xy(self, bone, name, x0, y0, x1, y1, z, mat, **kw):
        """Plan vertical dans le plan x-y (face +z ; vu de face, l'image est droite)."""
        return self.box(bone, name, x0, y0, z, x1, y1, z, mat, plane=2, **kw)

    def plane_zy(self, bone, name, z0, y0, z1, y1, x, mat, **kw):
        """Plan vertical dans le plan z-y (face +x)."""
        return self.box(bone, name, x, y0, z0, x, y1, z1, mat, plane=0, **kw)

    def plane_xz(self, bone, name, x0, z0, x1, z1, y, mat, **kw):
        """Plan horizontal (face +y : plaque de sol, dessus de tissu)."""
        return self.box(bone, name, x0, y, z0, x1, y, z1, mat, plane=1, **kw)

    def sprite(self, bone, name, c, w, h, R, mat, frame=None, **kw):
        """Plan tourne : image w x h (u = colonne 0 de R, v vers le bas = -colonne 1), centre c."""
        fr = Frame(c, R, frame)
        return self.box(bone, name, c[0] - w / 2, c[1] - h / 2, c[2], c[0] + w / 2, c[1] + h / 2, c[2], mat,
                        frame=fr, plane=2, kw_own=True, **kw)

    def beam(self, bone, name, x0, y0, z0, x1, y1, z1, frame=None, kind="beam", end="end", **kw):
        """Poutre : fil du bois le long de son plus grand axe (beam_h / beam_v ou bark), bouts en bois de bout."""
        s = [abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]
        ax = int(np.argmax(s))
        if kind == "bark":
            h = v = "bark"
        elif kind == "planks":
            h, v = "planks", "planks_v"
        elif kind == "crate":
            h, v = "crate", "crate_v"
        else:
            h, v = "beam_h", "beam_v"
        if ax == 0:
            mat = {"+z": h, "-z": h, "+y": h, "-y": h, "+x": end, "-x": end}
        elif ax == 1:
            mat = {"+z": v, "-z": v, "+x": v, "-x": v, "+y": end, "-y": end}
        else:
            mat = {"+x": h, "-x": h, "+y": v, "-y": v, "+z": end, "-z": end}
        if kind == "bark":
            mat = {k: ("bark" if mm != end else end) for k, mm in mat.items()}
        return self.box(bone, name, x0, y0, z0, x1, y1, z1, mat, frame=frame, **kw)

    # ------------------------------------------------------------ faces et resolveur (par repere)
    def face_list(self, boxes=None, drawn_only=True):
        out = []
        for b in (self.boxes if boxes is None else boxes):
            for key in KEYS:
                if drawn_only and (b.faces[key] is None or key in b.culled):
                    continue
                k, s = fd._axis(key)
                o = [j for j in range(3) if j != k]
                p = b.hi[k] if s > 0 else b.lo[k]
                out.append((k, s, p, b.lo[o[0]], b.hi[o[0]], b.lo[o[1]], b.hi[o[1]], b, key))
        return out

    @staticmethod
    def _bk(f):
        return (_fkey(f[7]), f[0], int(math.floor(f[2] * 64)))

    def _conflicts(self, fs_a, fs_b, same=False):
        buckets = {}
        for f in fs_b:
            buckets.setdefault(self._bk(f), []).append(f)
        out = []
        for fa in fs_a:
            fk, k, q = self._bk(fa)
            for d in (-1, 0, 1):
                for fb in buckets.get((fk, k, q + d), ()):
                    if fb[7] is fa[7] or (same and id(fb) <= id(fa)):
                        continue
                    if abs(fa[2] - fb[2]) >= SAFE_GAP:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    def _count(self, fs, buckets, exclude):
        n = 0
        for fa in fs:
            fk, k, q = self._bk(fa)
            for d in (-1, 0, 1):
                for fb in buckets.get((fk, k, q + d), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= SAFE_GAP:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    def resolve(self, passes=80, verbose=True):
        """Retire les faces cachees puis ecarte (de 1/64 a 1/16) les faces paralleles en conflit, repere par repere.
        Un plan se deplace en bloc (il garde son epaisseur nulle)."""
        moved = 0
        self._moves = {}
        H = 1.0 / 64
        for it in range(passes):
            self._cull()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True)
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine:
                buckets.setdefault(self._bk(f), []).append(f)
            for fa, fb in pairs:
                if id(fa[7]) in touched or id(fb[7]) in touched:
                    continue
                best = None
                for f, g in ((fa, fb), (fb, fa)):
                    b = f[7]
                    k, s = f[0], f[1]
                    contact = b.plane is None and any(
                        c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                        and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                        for dd in (-1, 0, 1) for c in buckets.get((_fkey(b), k, int(math.floor(f[2] * 64)) + dd), ()))
                    if self._moves.get(id(b), 0) >= 6:     # jamais de derive cumulee d'une boite
                        continue
                    for d in (1.5, -1.5, 2, -2, 3, -3, 4, -4):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5.5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        recede = 1 if (b.plane is None and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane is not None:
                            lo[k] = hi[k] = target
                        elif s > 0:
                            hi[k] = target
                        else:
                            lo[k] = target
                        if b.plane is None and hi[k] - lo[k] < MIN_TH - 1e-9:
                            continue
                        if b.frame is None and lo[1] < -1e-9:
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

    def _wfaces(self):
        """Faces dessinees en coordonnees du monde : (boite, cle, normale, coins)."""
        out = []
        for b in self.boxes:
            for key in KEYS:
                if b.faces[key] is None or key in b.culled:
                    continue
                k, s = fd._axis(key)
                o = [j for j in range(3) if j != k]
                p = b.hi[k] if s > 0 else b.lo[k]
                cs = []
                for ua, va in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = np.zeros(3)
                    q[k] = p
                    q[o[0]] = b.lo[o[0]] if ua == 0 else b.hi[o[0]]
                    q[o[1]] = b.lo[o[1]] if va == 0 else b.hi[o[1]]
                    cs.append(q)
                if b.frame is not None:
                    cs = [b.frame.apply(q) for q in cs]
                    n = b.frame.Rw()[:, k] * s
                else:
                    n = np.zeros(3)
                    n[k] = s
                out.append(dict(b=b, key=key, n=np.array(n, float), corners=np.array(cs), uuid=id(b),
                                centre=np.mean(cs, axis=0)))
        return out

    def cross_resolve(self, verbose=True):
        """Paires de faces paralleles en conflit entre boites de reperes DIFFERENTS (boites tournees dont des faces
        restent paralleles a d'autres) : on pousse vers l'exterieur la face de la plus petite boite (un plan se
        deplace en bloc) pour un ecart de 1/32."""
        fs = self._wfaces()
        prs = [(f, g, dd) for f, g, dd in DA.parallel_pairs(fs, gap=SAFE_GAP)]
        done = set()
        n = 0
        for f, g, dd in prs:
            if id(f["b"]) in done or id(g["b"]) in done:
                continue
            cands = []
            for a, o in ((f, g), (g, f)):
                b = a["b"]
                vol = float(np.prod(np.maximum(b.hi - b.lo, 1e-3)))
                cands.append((b.frame is None, vol, id(b), a, o))
            cands.sort(key=lambda c: c[:3])
            for _w, _v, _i, a, o in cands:
                b = a["b"]
                if getattr(b, "_xmoves", 0) >= 4:
                    continue
                k, s = fd._axis(a["key"])
                na = a["n"]
                gap = float(np.dot(na, a["centre"]) - np.dot(na, o["centre"]))
                old = (b.lo.copy(), b.hi.copy())
                if b.plane is not None:
                    delta = (1.0 / 32 - gap) if gap >= 0 else -(1.0 / 32 + gap)
                    # deplacer le plan de delta le long de na (= s * axe local k)
                    b.lo[k] += s * delta
                    b.hi[k] += s * delta
                else:
                    g_ = 1.0 / 32 - gap
                    if g_ <= 0:
                        continue
                    if s > 0:
                        b.hi[k] += g_
                    else:
                        b.lo[k] -= g_
                if _wminy(b) < -1e-6 and _wminy(b) < min(old[0][1], 0.0) - 1e-6 + (0 if b.frame is None else -1):
                    b.lo, b.hi = old
                    continue
                if b.frame is not None and _wminy(b) < -1e-6:
                    b.lo, b.hi = old
                    continue
                done.add(id(b))
                b._xmoves = getattr(b, "_xmoves", 0) + 1
                n += 1
                break
        if verbose and prs:
            print("  cross_resolve: %d paires, %d faces deplacees" % (len(prs), n))
        return len(prs)

    def resolve_all(self, verbose=False):
        for it in range(8):
            self.resolve(verbose=verbose)
            if not self.cross_resolve(verbose=True):
                return
        self.resolve(verbose=verbose)

    def _cull(self):
        """Retire les faces cachees : face contenue dans une autre boite pleine du meme repere QUI DEPASSE du cote
        de la normale."""
        n = 0
        groups = {}
        for b in self.boxes:
            if b.cover:
                groups.setdefault(_fkey(b), []).append(b)
        grids = {}
        for fk, cov in groups.items():
            g = {}
            for b in cov:
                for gx in range(int(math.floor(b.lo[0] * 2)), int(math.floor(b.hi[0] * 2)) + 1):
                    for gy in range(int(math.floor(b.lo[1] * 2)), int(math.floor(b.hi[1] * 2)) + 1):
                        g.setdefault((gx, gy), []).append(b)
            grids[fk] = g
        e = 1e-7
        for b in self.boxes:
            b.culled = set()
            grid = grids.get(_fkey(b), {})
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

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode == "@":               # lumiere cuite : pastille propre a la face dans la zone de la decoration
            U, Vv, w, h = mat
            return [round(U, 4), round(Vv, 4), round(U + w, 4), round(Vv + h, 4)]
        if mode == "stretch":
            U, Vv, w, h = self.atlas.regions[mat]
            fu0, fv0, fu1, fv1 = b.sub or (0, 0, 1, 1)
            u0, v0, u1, v1 = U + fu0 * w, Vv + fv0 * h, U + fu1 * w, Vv + fv1 * h
            if b.flip:
                u0, u1 = u1, u0
            if b.vflip:
                v0, v1 = v1, v0
            return [round(u0, 4), round(v0, 4), round(u1, 4), round(v1, 4)]
        return fd.Model.face_uv(self, b, key)

    def to_json(self, png):
        elements = []

        def bb(p):
            return [round(-p[0] * 16, 4), round(p[1] * 16, 4), round(-p[2] * 16, 4)]

        def group(bone):
            children = []
            for b in bone.boxes:
                frm = [round(-b.hi[0] * 16, 4), round(b.lo[1] * 16, 4), round(-b.hi[2] * 16, 4)]
                to = [round(-b.lo[0] * 16, 4), round(b.hi[1] * 16, 4), round(-b.lo[2] * 16, 4)]
                c = (b.lo + b.hi) / 2
                euler = None
                if b.frame is not None:
                    cw = b.frame.apply(c)
                    ob = bb(cw)
                    half = (b.hi - b.lo) * 8.0
                    frm = [round(ob[0] - half[0], 4), round(ob[1] - half[1], 4), round(ob[2] - half[2], 4)]
                    to = [round(ob[0] + half[0], 4), round(ob[1] + half[1], 4), round(ob[2] + half[2], 4)]
                    euler = [round(float(x), 4) for x in GG.matrix_to_euler_zyx(GG.to_bb_rot(b.frame.Rw()))]
                    c = cw
                faces = {}
                for key in KEYS:
                    if b.faces[key] is None or key in b.culled:
                        faces[FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    else:
                        faces[FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                u = self._uuid()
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

        self._uid = 0
        outliner = [group(self.root)]
        tname = ATLAS + ".png"
        texture = {"path": "", "name": tname, "folder": "entity", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": self._uuid(),
                   "relative_path": "../src/main/resources/assets/medievalships/textures/entity/" + tname,
                   "source": "data:image/png;base64," + base64.b64encode(png).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.name,
                "model_identifier": self.name, "visible_box": [8, 6, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}


# ---------------------------------------------------------------- primitives : vegetation, tissus, objets
def snap(v, q=P):
    return round(v / q) * q


def frond(m, bone, name, base, yaw, elev, L, W, roll=35.0, mat="cut_fern_a", droop=30.0, frame=None, flip=False):
    """Fronde en deux plans : une moitie interieure qui monte (elev) puis une moitie exterieure qui retombe
    (elev - droop). yaw : direction horizontale (degres, 0 = +x, 90 = -z) ; roll : inclinaison du limbe."""
    out = []
    p0 = np.array(base, float)
    for half, (e, f0, f1) in enumerate(((elev, 0.0, 0.52), (elev - droop, 0.5, 1.0))):
        a, el = math.radians(yaw), math.radians(e)
        d = np.array([math.cos(a) * math.cos(el), math.sin(el), -math.sin(a) * math.cos(el)])
        hz = np.array([math.sin(a), 0.0, math.cos(a)])          # horizontale perpendiculaire
        up = np.cross(hz, d)
        r = math.radians(roll + 6 * half)
        wv = math.cos(r) * hz + math.sin(r) * up
        R = basis(d, wv)
        Lh = L * (f1 - f0)
        c = p0 + d * Lh / 2
        out.append(m.sprite(bone, "%s_%d" % (name, half), c, Lh, W * (1 - 0.25 * half), R, mat, frame=frame,
                            sub=(f0, 0, f1, 1) if not flip else (f1, 0, f0, 1)))
        p0 = p0 + d * (Lh - 0.01)
    return out


def fern(m, bone, name, base, n=6, L=0.75, W=0.3, rng=None, yaw0=0.0, spread=360.0, elev=(55, 82),
         mats=("cut_fern_a", "cut_fern_b"), droop=40.0, bush=True):
    """Touffe de fougere : 2-3 plans verticaux croises (touffe en eventail vue de cote) + n frondes rayonnantes de
    tailles variees (angles tous differents, jamais coplanaires)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    out = []
    if bush:
        a0 = rng.uniform(0, 180)
        nb = 3 if L >= 0.9 else 2
        for i in range(nb):
            a = math.radians(a0 + i * 180.0 / nb + rng.uniform(-9, 9))
            R = basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0))
            bw, bh = L * 1.55 * rng.uniform(0.9, 1.1), L * 1.0 * rng.uniform(0.9, 1.1)
            out.append(m.sprite(bone, "%s_touffe_%d" % (name, i), (base[0], base[1] + bh / 2 + 0.012, base[2]), bw, bh, R,
                                "cut_fern_bush" if i % 2 == 0 else "cut_fern_bush_b", flip=bool(i % 2)))
    for i in range(n):
        yaw = yaw0 + (i + rng.uniform(-0.25, 0.25)) * spread / n
        e = rng.uniform(*elev)
        out += frond(m, bone, "%s_%d" % (name, i), (base[0], base[1] + 0.02, base[2]), yaw, e,
                     L * rng.uniform(0.65, 1.2), W * rng.uniform(0.85, 1.15), roll=rng.uniform(25, 60),
                     mat=mats[i % len(mats)], droop=droop + rng.uniform(-8, 8), flip=bool(i % 2))
    return out


def palm(m, bone, name, base, height, lean=(0.0, 0.0), n=7, L=1.1, rng=None, trunk_w=0.2,
         mats=("cut_fern_a", "cut_fern_b", "cut_fern_a", "cut_palm")):
    """Palmier : tronc annele en troncons decales (penche vers lean = deplacement x, z du sommet), couronne de n
    palmes arquees (deux plans chacune)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    segs = max(3, int(height / 0.28))
    x, z = base[0], base[2]
    y = base[1]
    m._prop, _prev = name, m._prop
    for i in range(segs):
        t = (i + 1) / segs
        nx, nz = base[0] + lean[0] * t ** 1.6, base[2] + lean[1] * t ** 1.6
        w = trunk_w * (1.0 - 0.25 * t) + (P if i % 2 == 0 else 0)
        h = height / segs + (P if i < segs - 1 else 0)
        m.box(bone, "%s_tronc_%d" % (name, i), (x + nx) / 2 - w / 2, y, (z + nz) / 2 - w / 2,
              (x + nx) / 2 + w / 2, y + h, (z + nz) / 2 + w / 2, {"all": "palm", "+y": "end"})
        x, z = nx, nz
        y += height / segs
    top = (x, y, z)
    m.box(bone, "%s_coeur" % name, x - 0.12, y - 0.06, z - 0.12, x + 0.12, y + 0.08, z + 0.12, {"all": "bark", "+y": "moss"})
    m._prop = _prev
    for i in range(n):
        yaw = (i + rng.uniform(-0.2, 0.2)) * 360.0 / n + rng.uniform(0, 20)
        frond(m, bone, "%s_palme_%d" % (name, i), (x, y + 0.04, z), yaw, rng.uniform(22, 48), L * rng.uniform(0.85, 1.1),
              0.56, roll=rng.uniform(-25, 25), mat=mats[i % len(mats)], droop=rng.uniform(45, 65), flip=bool(i % 2))
    for i in range(4):                     # jeunes palmes dressees au centre
        frond(m, bone, "%s_jeune_%d" % (name, i), (x, y + 0.06, z), i * 90 + rng.uniform(0, 40), rng.uniform(58, 76),
              L * 0.55, 0.4, roll=rng.uniform(60, 85), mat=mats[0], droop=30, flip=False)
    return top


def grass(m, bone, name, c, h=0.4, w=0.5, rng=None, n=2):
    """Touffe d'herbe : n plans verticaux croises (lacets au hasard)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    a0 = rng.uniform(0, 180)
    for i in range(n):
        a = math.radians(a0 + i * 180.0 / n + rng.uniform(-12, 12))
        R = basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0))
        m.sprite(bone, "%s_%d" % (name, i), (c[0], c[1] + h / 2 + 0.005, c[2]), w, h, R, "cut_grass", flip=bool(i % 2))


def vine(m, bone, name, top, length, width=0.25, axis="z", mat="cut_vine", flip=False):
    """Liane pendante : plan vertical (axis z : dans le plan x-y ; x : dans le plan z-y), haut = top."""
    x, y, z = top
    yb = max(0.03, y - length)            # jamais sous le sol
    if axis == "z":
        return m.plane_xy(bone, name, x - width / 2, yb, x + width / 2, y, z, mat, flip=flip)
    return m.plane_zy(bone, name, z - width / 2, yb, z + width / 2, y, x, mat, flip=flip)


def patch(m, bone, name, c, sx, sz, y=0.02, mat="cut_patch_grass", flip=False):
    """Plaque de sol irreguliere posee a plat (plan a une face, decoupe : jamais une plateforme carree)."""
    return m.plane_xz(bone, name, c[0] - sx / 2, c[1] - sz / 2, c[0] + sx / 2, c[1] + sz / 2, y, mat, flip=flip)


def rock(m, bone, name, c, s, rng=None, mat="stone"):
    """Caillou : deux boites decalees."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    x, z = c
    with m.prop(name):
        m.box(bone, name, x - s[0] / 2, 0, z - s[2] / 2, x + s[0] / 2, s[1], z + s[2] / 2, mat)
        dx, dz = rng.uniform(-0.3, 0.3) * s[0], rng.uniform(-0.3, 0.3) * s[2]
        m.box(bone, name + "_h", x + dx - s[0] * 0.3, 0, z + dz - s[2] * 0.3, x + dx + s[0] * 0.3, s[1] * 1.35,
              z + dz + s[2] * 0.3, mat)


def crate(m, bone, name, lo, hi, frame=None, brace="x", bands=False, lid=True, mat="crate", frame_mat="beam"):
    """Caisse d'expedition : panneaux de planches, montants d'angle et ceinture en saillie de 1 px, croisillon en
    diagonale sur la face avant (et arriere), bandes de fer optionnelles."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    t = P * 2
    e = P
    m.box(bone, name + "_corps", x0 + e, y0, z0 + e, x1 - e, y1 - e, z1 - e, mat, frame=frame)
    kind = "crate" if frame_mat == "crate" else "beam"
    for i, (xa, za) in enumerate(((x0, z0), (x1 - t, z0), (x0, z1 - t), (x1 - t, z1 - t))):
        m.beam(bone, "%s_mont_%d" % (name, i), xa, y0, za, xa + t, y1, za + t, frame=frame, kind=kind)
    for j, (ya, yb) in enumerate(((y0, y0 + t), (y1 - t, y1))):
        m.beam(bone, "%s_trav_av_%d" % (name, j), x0 + t, ya, z1 - t, x1 - t, yb, z1, frame=frame, kind=kind)
        m.beam(bone, "%s_trav_ar_%d" % (name, j), x0 + t, ya, z0, x1 - t, yb, z0 + t, frame=frame, kind=kind)
        m.beam(bone, "%s_trav_g_%d" % (name, j), x0, ya, z0 + t, x0 + t, yb, z1 - t, frame=frame, kind=kind)
        m.beam(bone, "%s_trav_d_%d" % (name, j), x1 - t, ya, z0 + t, x1, yb, z1 - t, frame=frame, kind=kind)
    if brace:
        W, H = x1 - x0 - 2 * t, y1 - y0 - 2 * t
        ang = math.degrees(math.atan2(H, W))
        Ld = math.hypot(W, H) - 2 * P
        # croisillon : dos enfonce de 1 px dans le panneau, face a 1/2 px devant les traverses (ecarts >= 1/32)
        for za, zb, nm in ((z1 - 2 * P, z1 + 0.5 * P, "av"), (z0 - 0.5 * P, z0 + 2 * P, "ar")):
            if nm == "ar" and brace != "x":
                continue
            c = ((x0 + x1) / 2, (y0 + y1) / 2, (za + zb) / 2)
            fr = Frame(c, _rz(ang if nm == "av" else -ang), frame)
            m.box(bone, "%s_croix_%s" % (name, nm), c[0] - Ld / 2, c[1] - t / 2, za, c[0] + Ld / 2, c[1] + t / 2, zb,
                  {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
    if bands:
        for i, xc in enumerate((x0 + (x1 - x0) * 0.25, x0 + (x1 - x0) * 0.75)):
            m.box(bone, "%s_bande_%d" % (name, i), xc - P, y1 - e - P * 0.5, z0 + t - P, xc + P, y1 + P * 0.5,
                  z1 - t + P, "iron", frame=frame)


def rope_line(m, bone, name, a, b, th=1.5 * P, mat="rope_h", sag=0.0, n=None):
    """Corde tendue (ou affaissee de sag) entre a et b : troncons tournes de section th."""
    a, b = np.array(a, float), np.array(b, float)
    n = n or max(1, int(np.linalg.norm(b - a) / 0.22))
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a + (b - a) * t
        p[1] -= sag * 4 * t * (1 - t)
        pts.append(p)
    out = []
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        d = q - p
        L = np.linalg.norm(d) + th * 0.6
        side = np.cross(d, [0, 1, 0])
        if np.linalg.norm(side) < 1e-6:
            side = np.array([1.0, 0, 0])
        R = basis(d, np.cross(side, d))
        c = (p + q) / 2
        fr = Frame(c, R)
        sz = th * (1.0 + 0.1 * (i % 2))
        out.append(m.box(bone, "%s_%d" % (name, i), c[0] - L / 2, c[1] - sz / 2, c[2] - sz / 2, c[0] + L / 2,
                         c[1] + sz / 2, c[2] + sz / 2, mat, frame=fr))
    return out


def lashing(m, bone, name, c, w, h=0.16, axis=1, mat="rope_h", frame=None):
    """Ligature de corde autour d'un poteau (trois tours de 1 px en saillie)."""
    x, y, z = c
    out = []
    for i in range(3):
        yy = y - h / 2 + i * h / 3
        g = w / 2 + P * (0.5 + 0.25 * (i % 2))
        out.append(m.box(bone, "%s_%d" % (name, i), x - g, yy, z - g, x + g, yy + P, z + g, mat, frame=frame))
    return out


# ---------------------------------------------------------------- lumiere cuite (reflet chaud des lanternes)
UVAX = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
        "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}


def _light(P_, n, sources):
    f = np.zeros(len(P_))
    for src in sources:
        c = np.array(src["p"], float)
        d = np.linalg.norm(P_ - c, axis=1)
        dirv = c - P_
        L = np.linalg.norm(dirv, axis=1)
        cos = np.where(L > 1e-6, (dirv @ n) / np.maximum(L, 1e-6), 1.0)
        face = np.where(cos > -0.15, 0.15 + 0.85 * np.clip(cos, 0, 1), 0.0)
        f += src.get("k", 1.0) * np.clip(1 - d / src["r"], 0, 1) ** 1.5 * face
    return np.clip(f, 0, 1)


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


def bake(m, sources, threshold=0.06, verbose=True):
    """Faux eclairage cuit : chaque face pleine (repere monde, non lumineuse, hors detail) que la lanterne eclaire
    recoit sa propre pastille dans la zone de la decoration = son materiau + reflet orange."""
    if m.name not in ZONES:
        return 0
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.frame is not None or b.plane is not None or b.name.startswith(("glow", "cut_")) or \
                "detail" in [x.name for x in _chain(b.bone)]:
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] not in ("tile", "stretch"):
                continue
            (ua, us), (va, vs) = UVAX[key]
            wu, hv = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            W, H = int(math.ceil(wu - 1e-6)), int(math.ceil(hv - 1e-6))
            if W < 1 or H < 1 or W > 64 or H > 40:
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
    glowc = np.array(mix(V["g"], V["gl"], 0.35), float)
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
        col = base * (1 - 0.35 * f) + glowc * (0.7 * f)
        arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
        arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed:
        b.faces[key] = ((px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed), len(cands)))
    return len(placed)


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


# ---------------------------------------------------------------- rendu
def quads(model, hide_detail=False):
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in DA.faces_of(model)
            if not (hide_detail and "detail" in f["chain"])]


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30)):
    return DL.render(quads(model), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-20.0, pitch=26.0, dist=None, fov=26.0, cy=None, zoom=0.86):
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    if cy is not None:
        c[1] = cy
    r = np.linalg.norm(hi - lo) / 2
    d = dist or r / math.tan(math.radians(fov / 2)) * zoom
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def icon_png(model, tex, path, yaw=-20.0, pitch=26.0, zoom=0.8):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (64 px), fond transparent, moyenne des pixels couverts, contraste
    releve, liseré sombre."""
    S = 64
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24, zoom=zoom)
    im = np.asarray(render(model, tex, S, S, bg=key, **cm)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 6:
                c = blk[cov].mean(0)
                c = np.clip((c - 70) * 1.2 + 80, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = np.zeros_like(a)
    edge[1:, :] |= a[:-1, :]
    edge[:-1, :] |= a[1:, :]
    edge[:, 1:] |= a[:, :-1]
    edge[:, :-1] |= a[:, 1:]
    rim = edge & ~a
    out[rim] = (28, 22, 14, 255)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out


# ---------------------------------------------------------------- audit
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


def _cubes_rec(g, elements):
    out = []
    for c in g["children"]:
        if isinstance(c, dict):
            out += _cubes_rec(c, elements)
        else:
            out.append(elements[c])
    return out


def hole_spots(model, tex):
    """Trous parasites (methode de forge_audit.holes) : [(vue, aire, u, v)] ; faces pleines seulement (ni cut_*,
    ni detail)."""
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


def plane_defects(model):
    """Cubes d'epaisseur < 1/64 : doivent etre des PLANS (une seule face, celle de l'axe mince, cotes >= 1/64)."""
    bad = []
    names = ("west", "east", "down", "up", "north", "south")
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float)) / 16
        drawn = [k for k in names if e["faces"].get(k, {}).get("texture") is not None]
        thin = [k for k in range(3) if s[k] < MIN_GAP - 1e-6]
        if not thin:
            continue
        if len(thin) > 1:
            bad.append((e["name"], "cube degenere"))
            continue
        k = thin[0]
        if len(drawn) != 1 or drawn[0] not in names[2 * k:2 * k + 2]:
            bad.append((e["name"], "plan a %d faces %s" % (len(drawn), drawn)))
    return bad


def audit(model, tex, required=(), verbose=True, max_cubes=400):
    tex = np.asarray(tex)
    rep = {}
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    rep["alpha"] = DA.alpha_defects(model, tex)
    a = tex[..., 3]
    rep["alpha_texels"] = int(((a != 0) & (a != 255)).sum())
    rep["holes"] = hole_spots(model, tex)
    rep["thin"] = DA.thin_cubes(model)
    rep["planes"] = plane_defects(model)
    rep["n_planes"] = sum(1 for e in model["elements"] if np.min(np.abs(np.array(e["to"]) - np.array(e["from"]))) < 0.25)
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = []
    for g, parent in _bones(model):
        n = g["name"]
        names.append(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        rec = _cubes_rec(g, elements)
        if n.startswith("fx_"):
            if g["children"]:
                probs.append("os fx non vide: " + n)
            if n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
        if n.startswith("pulse_"):
            if not cubes:
                probs.append("os pulse sans cube: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("flicker_"):
            if not rec or not all(e["name"].startswith("glow") for e in rec):
                probs.append("os flicker sans flamme glow (ou cube non glow): " + n)
        if n.startswith(("sway_", "wave_", "wavez_", "bob_", "float_", "spin_")) and not rec:
            probs.append("os anime vide: " + n)
        if n.startswith("only_"):
            probs.append("os only_ interdit (une seule variante): " + n)
    for n in set(names):
        if names.count(n) > 1 and (n.startswith(ANIM) or n.startswith("fx_")):
            probs.append("nom d'os en double: " + n)
    for r in required:
        if r not in names:
            probs.append("os requis absent: " + r)
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d" % len(model["elements"]))
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        low = min(faces, key=lambda f: f["corners"][:, 1].min())
        probs.append("sous le sol: y=%.3f (%s)" % (lo[1], low["el"]))
    if np.any(hi - lo > 8.0):
        probs.append("trop grand")
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["anim"] = sorted(n for n in names if n.startswith(ANIM))
    rep["fx"] = sorted(n for n in names if n.startswith("fx_"))
    rep["defects"] = (len(rep["coplanar"]) + len(rep["alpha"]) + rep["alpha_texels"] + len(rep["holes"]) +
                      len(rep["thin"]) + len(rep["planes"]) + len(probs))
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d plans_invalides=%d" % (
            model["name"], len(rep["coplanar"]), len(rep["alpha"]), rep["alpha_texels"], len(rep["holes"]),
            len(rep["thin"]), len(rep["planes"])))
        for p in rep["coplanar"][:10]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for h in rep["holes"][:8]:
            print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        for p in rep["alpha"][:6]:
            print("     alpha %s" % (p,))
        for p in rep["planes"][:6]:
            print("     plan %s" % (p,))
        print("  AUDIT %s: cubes=%d contrat=%s anim=%s fx=%s" % (model["name"], rep["cubes"], probs, rep["anim"], rep["fx"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites : grossit de 1/32 (au plus deux fois chacune) les plus petites boites pleines qui
    bordent le trou, puis le resolveur repasse."""
    A = m.atlas
    grown = {}
    for it in range(passes):
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        model = m.to_json(b"")
        spots = hole_spots(model, A.base)
        if not spots:
            if verbose and it:
                print("  fix_holes: %d passes, %d boites grossies" % (it, len(grown)))
            return it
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
            common = sorted([bx for bx in boxes if bx.plane is None and bx.cover and grown.get(id(bx), 0) < 2
                             and bx.prop is None and bx.frame is None and float(np.min(bx.hi - bx.lo)) >= 2.5 * P],
                            key=lambda bx: float(np.prod(bx.hi - bx.lo)))
            for bx in common[:3]:
                grow.add(id(bx))
        if verbose:
            print("  fix_holes passe %d: %d trous, %d boites grossies" % (it + 1, len(spots), len(grow)))
        if not grow:
            break
        for bx in m.boxes:
            if id(bx) in grow:
                bx.lo = bx.lo - P / 4
                bx.hi = bx.hi + P / 4
                if bx.frame is None and bx.lo[1] < 0:
                    bx.lo[1] = 0.0
                if bx.frame is not None and _wminy(bx) < 0:
                    bx.lo[1] += P / 4
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        m.resolve_all(verbose=False)
    return passes


def _view_holes(model, tex, view, around=None, R=0.7):
    """Nombre d'enclaves parasites dans une vue ; around = (u, v) : seulement les faces proches de ce point (fenetre
    de +-R bloc, bien plus rapide ; une enclave qui touche le bord de la fenetre ne compte pas)."""
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
    if around is not None:
        u, v = around
        sel = []
        allc = np.vstack([f["corners"] for f in faces])
        for f in faces:
            c = f["corners"]
            X, Y = c @ r, c @ up
            if X.max() >= u - R and X.min() <= u + R and Y.max() >= v - R and Y.min() <= v + R:
                sel.append(f)
        if not sel:
            return 0
        # deux faces degenerees aux extremites : meme grille de pixels que la vue complete (memes trous d'un pixel)
        for p in (allc[np.argmin(allc @ r)], allc[np.argmax(allc @ r)], allc[np.argmin(allc @ up)], allc[np.argmax(allc @ up)]):
            sel.append({"corners": np.array([p, p, p, p]), "uvs": [(0, 0)] * 4})
        faces = sel
    ppb = FA.PPB
    cov, frame = FA.coverage(faces, tex, FA.VIEW_DIRS[view], ppb)
    if around is not None:
        u, v = around
        x0, ytop = frame[0], frame[1]
        i0, i1 = int((u - R - x0) * ppb), int((u + R - x0) * ppb)
        j0, j1 = int((ytop - (v + R)) * ppb), int((ytop - (v - R)) * ppb)
        cov = cov[max(0, j0):max(0, j1), max(0, i0):max(0, i1)]
        if cov.size == 0:
            return 0
    enc = DA.enclosed(cov)
    thick = FA.erode(enc, max(1, int(round(ppb / 32))))
    n = 0
    for comp in FA.components(enc):
        if len(comp) / ppb ** 2 < FA.HOLE_AREA or not thick[comp[:, 0], comp[:, 1]].any():
            n += 1
    return n


def shift_prop(m, prop, d):
    """Translation rigide d'un objet (toutes ses boites et tous leurs reperes, parents compris)."""
    d = np.array(d, float)
    frames = set()
    for b in m.boxes:
        if b.prop == prop:
            b.lo = b.lo + d
            b.hi = b.hi + d
            f = b.frame
            while f is not None:
                frames.add(f)
                f = f.parent
    for f in frames:
        f.pivot = f.pivot + d


def jiggle_holes(m, passes=14, verbose=True):
    """Les petites enclaves de fond entre objets poses (cailloux, batons, bougies, lances...) comptent comme trous
    parasites : on deplace d'un bloc (1/16 a 1/8 de bloc en x / z, ou 1/16 vers le haut) le plus petit objet
    deplacable qui borde l'enclave, tant que cela fait baisser le nombre d'enclaves de la vue."""
    A = m.atlas
    moved = 0
    for it in range(passes):
        model = m.to_json(b"")
        spots = hole_spots(model, A.base)
        if not spots:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        progress = False
        tried = set()
        for view, area, u, vv in spots:
            model = m.to_json(b"")
            before = _view_holes(model, A.base, view, (u, vv))
            if before == 0:
                continue
            d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            near = set()
            for f in DA.faces_of(model):
                if DA.is_cut(f["el"]) or "detail" in f["chain"]:
                    continue
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.04 <= u <= X.max() + 0.04 and Y.min() - 0.04 <= vv <= Y.max() + 0.04:
                    near.add(f["el"])
            props = {}
            for nm in near:
                for b in byname.get(nm, ()):
                    if b.prop is not None:
                        props[b.prop] = props.get(b.prop, 0) + float(np.prod(np.maximum(b.hi - b.lo, 1e-3)))
            for pr in sorted(props, key=lambda k: props[k])[:4]:
                if (pr, view, round(u, 1), round(vv, 1)) in tried:
                    continue
                tried.add((pr, view, round(u, 1), round(vv, 1)))
                ok = False
                for dv in ((P, 0, 0), (-P, 0, 0), (0, 0, P), (0, 0, -P), (2 * P, 0, 0), (-2 * P, 0, 0), (0, 0, 2 * P),
                           (0, 0, -2 * P), (0, P, 0), (P, 0, P), (-P, 0, -P), (P, 0, -P), (-P, 0, P), (3 * P, 0, 0),
                           (-3 * P, 0, 0), (0, 0, 3 * P), (0, 0, -3 * P)):
                    shift_prop(m, pr, dv)
                    after = _view_holes(m.to_json(b""), A.base, view, (u, vv))
                    if after < before:
                        ok = True
                        moved += 1
                        break
                    shift_prop(m, pr, [-x for x in dv])
                if ok:
                    progress = True
                    break
        if not progress:
            break
        m.resolve_all(verbose=False)
    if verbose and moved:
        print("  jiggle_holes: %d objets deplaces" % moved)
    return moved


# ---------------------------------------------------------------- planche de comparaison
def ref_image(name):
    return Image.open(os.path.join(REFDIR, "jungle_%02d.png" % REF_NUM[name])).convert("RGB")


def board(model, name, tex, yaw=-20.0, pitch=26.0, label="", zoom=0.62):
    big = 520
    ref = ref_image(name)
    rs = big / ref.height
    ref = ref.resize((int(ref.width * rs), big), Image.LANCZOS)
    cm = cam(model, yaw, pitch, zoom=zoom)
    main = render(model, tex, int(big * 1.4), big, **cm)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.62
    W, H = 330, 260
    row = [("face ortho", render(model, tex, W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
           ("profil droit", render(model, tex, W, H, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
           ("3/4 dos", render(model, tex, W, H, **cam(model, 150, 22, zoom=zoom))),
           ("dessus", render(model, tex, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]
    Wt = max(ref.width + main.width + 24, 4 * (W + 8) + 8)
    sh = Image.new("RGB", (Wt, big + H + 70), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + big + 8
    for k, (t, im) in enumerate(row):
        sh.paste(im, (8 + k * (W + 8), y + 16))
        dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
    out = os.path.join(OUT, "%s.png" % name)
    os.makedirs(OUT, exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light=0, required=(), sources=(), yaw=-20.0, pitch=26.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", zoom=0.62, icon_zoom=0.62):
    m.resolve_all(verbose=verbose)
    fix_holes(m)
    jiggle_holes(m)
    m.resolve_all(verbose=verbose)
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
                "texture": "textures/entity/%s.png" % ATLAS,
                "decor": None,
                "extent": [round(float(x), 3) for x in ext],
                "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                "light": int(max(0, min(15, light))),
                "group": GROUP}
        p = os.path.join(ASSETS, "jungle/%s.json" % m.name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(data, f, indent=1)
        icon_png(model, A.arr, os.path.join(ASSETS, "textures/item/%s.png" % m.name),
                 yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True)
    board(model, m.name, A.arr, yaw=yaw, pitch=pitch, zoom=zoom,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


GENERATORS = ("charrette_renversee", "camp_abandonne", "totem_casse", "piege_pointes", "cage_prisonnier",
              "caisses_exploration", "epave_tente")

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
    print("JUNGLE GROUPE A : DEFAUTS TOTAUX = %d" % total)
