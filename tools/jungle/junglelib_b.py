"""Bibliotheque du GROUPE B des decorations de jungle (1.37.0) : ruines de pierre d'une civilisation ancienne.

    jungle_statue_moussue, jungle_arche_ruinee, jungle_colonne_brisee, jungle_autel_sacrificiel,
    jungle_disque_ancien, jungle_statue_serpent, jungle_arche_naturelle
    (generateurs tools/jungle/generate_jungle_<cle>.py ; tout le groupe : python3 tools/jungle/junglelib_b.py all)

Copie adaptee de tools/necro/necrolib_c.py (meme resolveur, meme audit, meme lumiere cuite), avec UNE seule
variante (jungle) et la vegetation en PLANS :

    import junglelib_b as jb
    m = jb.Model("jungle_statue_moussue")       # os racine, os "detail", atlas du groupe (textures/entity/jungle_b.png)
    m.box(m.root, "socle", x0, y0, z0, x1, y1, z1, "rock")         # boite alignee, coordonnees en BLOCS
    m.plane(bone, "cut_liane", lo, hi, "+z", ("vine_0", "crop"))  # PLAN : epaisseur 0, UNE face, decoupe alpha
    jb.fern(m, bone, "fougere", base, n, L, rng)                  # fougere en plans tournes (frondes)
    m.fx("fx_leaf_0", (0, 2.1, 0.25))            # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    jb.finish(m, light=3)                       # resolve + export + descripteur + icone + audit + planche

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face.

MATERIAUX (atlas 512 x 512, textures/entity/jungle_b.png, une seule version) :
  - tuiles 64 px plaquees a 16 px par bloc sur les coordonnees du monde (pierre appareillee, mousse, ecorce, cannelures,
    grecques, tissu, bois) ;
  - "rock" / "rock_moss" / "rock_top" / "rock_dark" : pierre taillee biseautee, image CHOISIE A L'EXPORT selon la
    taille de la face (8, 12, 16, 24 px ; rectangulaires) pour rester pres de 16 px par bloc, 3 tirages par forme ;
  - decalcomanies ("decal") ancrees dans le monde (disque sculpte, bout de colonne) : plusieurs boites voisines lisent
    la meme image au bon endroit ;
  - sprites a decoupe alpha 0 / 255 (fougeres, palmes, herbes, lianes, franges de mousse, fleurs, tissu dechire)
    poses sur des PLANS (cube d'epaisseur 0, UNE face, nom cut_* : le chargeur BbModel la dessine des deux cotes) ;
  - lueurs (glow*) : flammes, runes turquoise, yeux.

QUALITE (audit() ci-dessous, ZERO defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64
(deux sens, plans compris), cubes < 1/64 (sauf PLANS a une face), texels alpha hors {0, 255}, faces pleines sur texels
non opaques (sauf plans cut_*), trous parasites (rendus de couverture, methode de tools/forge/forge_audit.py),
contrat (os fx_* vides et de type connu, os pulse_* / flicker_* = cubes glow*, os wave_* / wavez_* / sway_* au pivot
en haut, plans = une seule face, os requis, <= 400 cubes, bornes, rien sous le sol).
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
import forgelib_deco as fd  # noqa: E402  (Painter, resolveur de reference)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out137")
REF_DIR = os.path.join(SCRATCH, "ref137")
GROUP = "b"
VAR = "jungle"
VARIANTS = (VAR,)
ATLAS_NAME = "jungle_b"
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")

# numero de case de la planche (ref137/jungle_<NN>.png)
CELLS = {"jungle_statue_moussue": 3, "jungle_arche_ruinee": 9, "jungle_colonne_brisee": 10,
         "jungle_autel_sacrificiel": 11, "jungle_disque_ancien": 12, "jungle_statue_serpent": 17,
         "jungle_arche_naturelle": 18}

# ---------------------------------------------------------------- palette (relevee sur ref137/jungle.png)
_PAL = dict(
    stone="857a62", stone_l="a89b80", stone_h="c8bb9e", stone_d="5a5444", mortar="38342a", stone_y="9a9a3a",
    moss="5f9a22", moss_l="8cc834", moss_h="b8e05a", moss_d="3a6614", moss_dd="22420c",
    leaf="5cb424", leaf_l="88d834", leaf_h="b8f050", leaf_d="337414", leaf_dd="1c4a0a",
    bark="6e5232", bark_l="967046", bark_d="40301c",
    wood="7a5430", wood_l="9e7044", wood_d="4a3018",
    cloth="8c2618", cloth_l="b83c28", cloth_d="5a140c", gold="e0b040", gold_d="9c7420",
    bone="e0d6ba", bone_l="f6f0de", bone_d="a2967a",
    turq="2fb4a4", turq_l="7ce8d8", turq_d="17706a", turq_w="dafff6",
    flame="ffae36", flame_l="ffe07a", flame_d="e0601a", flame_w="fff4cc",
    eye="ecd832", eye_l="fff7a0", eye_d="9a8a10",
    fl_or="ff8a22", fl_or_l="ffc45a", fl_or_d="c4520a",
    fl_red="f0261e", fl_red_l="ff6a5a", fl_red_d="a8100c",
    fl_lil="c8a8e0", fl_lil_l="ece0ff", fl_lil_d="8a6ca8",
    blue="86a8a2", blue_l="b6d2ca", blue_d="527470",
    cave="181a10", cave_l="2a2e1a",
    wax="e8dcb8", wax_d="b8a880", flesh="22100c", flesh_l="3c1e16", tongue="8a2a26",
)
V = {k: rgb(c) for k, c in _PAL.items()}
PAL = {VAR: V}


# ---------------------------------------------------------------- peintres
class Spr(fd.Painter):
    """Painter d'un sprite a decoupe : clear() rend tout transparent (alpha 0, couleur de fond sombre)."""

    def clear(self, c=(30, 40, 20)):
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w, :3] = c
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w, 3] = 0

    def line(self, x0, y0, x1, y1, c, noise=0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for k in range(n + 1):
            t = k / n
            self.put(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), self.jit(c, noise))


def _specks(p, n, cols):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, p.jit(rng.choice(cols), 5))


def p_stone_tile(p):
    """Pierre appareillee (grandes faces) : assises de 8 px, pierres de 8-14 px biseautees, mousse en taches."""
    rng = p.rng
    j0 = 0
    row = 0
    while j0 < p.h:
        h = 8
        x = rng.randrange(8)
        while x < p.w + 8:
            L = rng.choice((8, 10, 12, 14, 9, 11))
            tone = p.jit(V["stone"], 12)
            for dj in range(h):
                for di in range(L):
                    i = (x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = V["mortar"]
                    elif dj == 0 or di == 0:
                        c = mix(tone, V["stone_h"], 0.45)
                    elif dj == h - 2 or di == L - 2:
                        c = mix(tone, V["stone_d"], 0.35)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 5))
            if rng.random() < 0.35:
                ci = (x + rng.randrange(2, max(3, L - 2))) % p.w
                for d in range(rng.randint(2, 4)):
                    p.put(ci + (d % 2), j0 + 1 + d, V["stone_d"])
            x += L
        j0 += h
        row += 1
    _moss_spots(p, 0.6)


def _moss_spots(p, amount):
    rng = p.rng
    for _ in range(int(p.w * p.h / 70 * amount)):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.choice((0, 0, 1, 1, 2))
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r + (1 if r else 0) and rng.random() < 0.8:
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r and r else V["stone_y"])
                    if rng.random() < 0.4:
                        c = V["moss"]
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 7))


def p_moss_tile(p):
    """Mousse en touffes : fond moyen, amas clairs (dessus des touffes) ombres en dessous, points sombres."""
    rng = p.rng
    p.rect(0, p.w, 0, p.h, V["moss"], 10)
    for _ in range(int(p.w * p.h / 14)):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.choice((1, 1, 2))
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.85:
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    if dj == -r and rng.random() < 0.5:
                        c = V["moss_h"]
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 8))
    _specks(p, 40, (V["moss_dd"], V["leaf_h"]))


def p_moss_dark_tile(p):
    p.cells(V["moss_d"], V["moss"], V["moss_dd"], 2, 2, 10, 0.4, 0.4, True)


def p_bark_tile(p):
    """Ecorce de palmier : anneaux horizontaux (cicatrices des palmes) tous les 4-5 px."""
    rng = p.rng
    for j in range(p.h):
        ring = (j % 5) in (0,)
        for i in range(p.w):
            c = V["bark"]
            if ring:
                c = V["bark_d"]
            elif (j % 5) == 1:
                c = V["bark_l"]
            if (i + (j // 5) * 3) % 7 == 0 and not ring:
                c = mix(c, V["bark_d"], 0.5)
            p.put(i, j, p.jit(c, 7))
    for _ in range(30):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["moss_d"])


def p_wood_tile(p):
    p.planks(V["wood"], V["wood_d"], V["wood_l"], ph=4, noise=8)


def p_cloth_tile(p):
    rng = p.rng
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 6.0)
        base = mix(V["cloth"], V["cloth_l"], 0.4 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.5 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 6))
    for _ in range(40):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["cloth_d"])


def p_flutes_h(p):
    """Cannelures le long de x (colonne couchee) : rayures de 4 px (arete claire, creux sombre), joints de tambour."""
    for j in range(p.h):
        k = j % 4
        base = (V["stone_h"], V["stone_l"], V["stone"], V["stone_d"])[k]
        for i in range(p.w):
            c = base
            if i % 24 == 23:
                c = V["mortar"]
            elif i % 24 == 0:
                c = mix(base, V["stone_h"], 0.4)
            p.put(i, j, p.jit(c, 6))
    _moss_spots(p, 0.35)


def p_flutes_v(p):
    for i in range(p.w):
        k = i % 4
        base = (V["stone_h"], V["stone_l"], V["stone"], V["stone_d"])[k]
        for j in range(p.h):
            c = base
            if j % 16 == 15:
                c = V["mortar"]
            elif j % 16 == 0:
                c = mix(base, V["stone_h"], 0.4)
            p.put(i, j, p.jit(c, 6))
    _moss_spots(p, 0.35)


def p_meander(p):
    """Grecque gravee (bague de la colonne) : motif de cle de 8 px en creux sombre sur pierre claire."""
    key = ["########",
           "#......#",
           "#.####.#",
           "#.#..#.#",
           "#.#.##.#",
           "#.#....#",
           "#.######",
           "#......."]
    for j in range(p.h):
        for i in range(p.w):
            ch = key[j % 8][i % 8]
            c = V["mortar"] if ch == "#" else mix(V["stone_l"], V["stone_h"], 0.3)
            if ch == "." and (j % 8 == 1 or i % 8 == 1):
                c = V["stone_h"]
            p.put(i, j, p.jit(c, 5))
    _moss_spots(p, 0.25)


def p_carved(p):
    """Pierre sculptee lisse (traits du visage) : grain fin, quelques eclats, taches de mousse."""
    p.cells(V["stone_l"], V["stone_h"], V["stone"], 2, 2, 7, 0.15, 0.2)
    rng = p.rng
    for _ in range(14):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 4)):
            p.put(i + d, j + (d // 2), V["stone_d"])
    _moss_spots(p, 0.3)


def p_dark_tile(p):
    p.cells(V["cave_l"], mix(V["cave_l"], V["stone_d"], 0.5), V["cave"], 2, 2, 6, 0.3, 0.3)
    _specks(p, 30, (V["moss_dd"],))


def p_skull_tile(p):
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 2, 2, 6, 0.3, 0.3)


def p_flesh(p):
    p.cells(V["flesh"], V["flesh_l"], shade(V["flesh"], 0.6), 2, 2, 6, 0.3, 0.3)


def p_tongue(p):
    p.cells(V["tongue"], mix(V["tongue"], V["fl_red_l"], 0.3), shade(V["tongue"], 0.6), 2, 2, 6, 0.3, 0.3)


def p_wax(p):
    p.rect(0, p.w, 0, p.h, V["wax"], 5)
    for i in range(0, p.w, 3):
        for j in range(p.rng.randint(1, 4)):
            p.put(i, j, mix(V["wax"], (255, 255, 255), 0.4))
    for i in range(p.w):
        p.put(i, p.h - 1, V["wax_d"])


def p_bowl_in(p):
    p.cells(rgb("6a1c10"), rgb("9a3020"), rgb("3a0c06"), 2, 2, 8, 0.3, 0.3)


def p_bone(p):
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 1, 2, 5, 0.3, 0.35)


def p_skull_face(p):
    """Face d'un crane (6 x 6) : grandes orbites noires, cavite nasale, pommettes."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["bone"], 4)
    for i in range(w):
        p.put(i, 0, V["bone_l"])
    blk = rgb("140c08")
    for (i, j) in ((1, 2), (1, 3), (4, 2), (4, 3), (2, 2), (3, 2)):
        p.put(i, j, blk if (i, j) not in ((2, 2), (3, 2)) else V["bone_l"])
    p.put(2, 3, V["bone_d"])
    p.put(3, 3, V["bone_d"])
    p.put(2, 4, rgb("2a1a10"))
    p.put(3, 4, rgb("2a1a10"))
    for i in range(w):
        p.put(i, h - 1, V["bone_d"])


def p_skull_jaw(p):
    """Machoire (6 x 3) : rangee de dents."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["bone"], 4)
    for i in range(w):
        p.put(i, 0, V["bone_l"] if i % 2 else rgb("2a1a10"))
        p.put(i, h - 1, V["bone_d"])


def p_cloth_top(p):
    """Dessus du tissu rouge (tuile etiree) : bordure doree, losange dore au centre, plis."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            f = math.sin(i * 2 * math.pi / 8.0)
            c = mix(V["cloth"], V["cloth_l"], 0.3 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.4 * f)
            if i in (1, w - 2) or j in (1, h - 2):
                c = V["gold"]
            elif abs(i - w / 2 + 0.5) + abs(j - h / 2 + 0.5) in (3, 4):
                c = V["gold_d"] if (i + j) % 2 else V["gold"]
            p.put(i, j, p.jit(c, 5))


def p_glow_flame(p):
    w, h = p.w, p.h
    for j in range(h):
        t = j / max(1, h - 1)         # 0 = haut
        for i in range(w):
            if t > 0.7:
                c = mix(V["flame_l"], V["flame_w"], (t - 0.7) / 0.3)
            elif t > 0.3:
                c = mix(V["flame"], V["flame_l"], (t - 0.3) / 0.4)
            else:
                c = mix(V["flame_d"], V["flame"], t / 0.3)
            if i in (0, w - 1):
                c = mix(c, V["flame_d"], 0.3)
            p.put(i, j, p.jit(c, 6))


def p_glow_core(p):
    p.rect(0, p.w, 0, p.h, V["flame_w"], 4)
    p.rect(0, p.w, p.h - 2, p.h, V["flame_l"], 4)


def p_glow_turq(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["turq"]
            if (i + j) % 5 == 0:
                c = V["turq_l"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = mix(V["turq"], V["turq_d"], 0.5)
            p.put(i, j, p.jit(c, 6))
    p.put(w // 2, h // 2, V["turq_w"])
    p.put(w // 2 - 1, h // 2, V["turq_w"])


def p_glow_turq_l(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["turq_l"], V["turq_w"], 0.25)
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["turq"]
            p.put(i, j, p.jit(c, 5))


def p_glow_eye(p):
    """Oeil de serpent (5 x 4) : jaune, reflet clair en haut, pupille fendue au centre."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["eye"], 5)
    p.rect(0, w, 0, 1, V["eye_l"], 3)
    for j in range(h):
        p.put(w // 2, j, rgb("2a1e04") if 0 < j < h - 1 else V["eye_d"])
    p.put(0, h - 1, V["eye_d"])
    p.put(w - 1, h - 1, V["eye_d"])


# ---- pierre taillee biseautee (images choisies selon la taille de la face)
BEVEL_SHAPES = ((8, 8), (12, 12), (16, 16), (24, 24), (32, 32), (16, 8), (8, 16), (24, 12), (12, 24), (24, 8), (8, 24),
                (32, 16), (16, 32), (8, 4), (16, 4), (24, 6), (16, 6), (4, 8), (4, 16), (6, 24), (6, 16), (12, 6), (6, 12))
BEVEL_KINDS = ("rock", "rock_moss", "rock_top", "rock_dark")
BEVEL_N = 3


def p_bevel(kind):
    def paint(p):
        w, h = p.w, p.h
        rng = p.rng
        if kind == "rock_dark":
            base, light, dark = mix(V["stone_d"], V["cave"], 0.55), mix(V["stone_d"], V["cave"], 0.2), V["cave"]
        else:
            k = rng.uniform(0.9, 1.08)
            base, light, dark = shade(V["stone"], k), shade(V["stone_l"], k), V["stone_d"]
        p.cells(base, light, dark, 2, 2, 8, 0.12, 0.12)
        for i in range(w):
            p.put(i, 0, mix(light, V["stone_h"], 0.5) if kind != "rock_dark" else light)
            p.put(i, h - 1, V["mortar"] if kind != "rock_dark" else V["cave"])
            if h > 8:
                p.put(i, h - 2, mix(p.get(i, h - 2), dark, 0.45))
        for j in range(h):
            p.put(0, j, light)
            p.put(w - 1, j, dark if kind != "rock_dark" else V["cave"])
        if min(w, h) >= 12 and rng.random() < 0.7:     # fissure
            i, j = rng.randrange(3, w - 3), 1
            for _k in range(rng.randint(3, max(4, h // 2))):
                p.put(i, j, V["mortar"] if kind != "rock_dark" else V["cave"])
                i += rng.choice((-1, 0, 1))
                j += 1
        if kind == "rock_dark":
            _specks(p, max(1, w * h // 40), (V["moss_dd"], V["moss_d"]))
            return
        # taches de mousse jaune-vert (la reference en est piquetee)
        for _ in range(max(1, w * h // 36)):
            i, j = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
            p.put(i, j, p.jit(rng.choice((V["stone_y"], V["moss_l"], V["moss"])), 6))
            if rng.random() < 0.5:
                p.put(i + 1, j, p.jit(V["stone_y"], 6))
        if kind == "rock_moss":
            for i in range(w):
                d = 2 + int(0.25 * h * (0.5 + 0.5 * math.sin(i * 1.1 + rng.random() * 3))) + rng.randint(0, 2)
                if rng.random() < 0.18:
                    d += rng.randint(2, max(3, h // 2))
                for j in range(min(h - 1, d)):
                    c = V["moss_h"] if j == 0 else (V["moss_d"] if j == d - 1 else (V["moss_l"] if j < 2 else V["moss"]))
                    p.put(i, j, p.jit(c, 9))
        elif kind == "rock_top":
            for j in range(h):
                for i in range(w):
                    edge = min(i, j, w - 1 - i, h - 1 - j)
                    if edge >= 1 or rng.random() < 0.6:
                        c = V["moss"] if rng.random() < 0.6 else (V["moss_l"] if rng.random() < 0.6 else V["moss_d"])
                        if rng.random() < 0.12:
                            c = V["moss_h"]
                        p.put(i, j, p.jit(c, 9))
    return paint


# ---- sprites a decoupe
def p_frond(kind):
    """Fronde de fougere (16 x 64, base en bas, pointe en haut) : rachis, folioles en diagonale qui montent
    (fougere) ou retombent (palme), raccourcies vers la pointe ; decoupe alpha."""
    def paint(p):
        p.clear(V["leaf_dd"])
        w, h = p.w, p.h
        cx = w / 2 - 0.5
        rng = p.rng
        palm = kind.startswith("palm")
        if kind == "fern_blue":
            cols = (V["blue_l"], V["blue"], V["blue_d"], V["blue_d"])
        elif palm:
            cols = (V["leaf_h"], V["leaf_l"], V["leaf"], V["leaf_d"])
        else:
            cols = (V["leaf_h"], V["leaf_l"], V["leaf"], V["leaf_d"])
        step = 4 if not palm else 3
        for j in range(h - 1, -1, -1):
            t = (h - 1 - j) / (h - 1)                  # 0 = base, 1 = pointe
            if palm:
                prof = math.sin(math.pi * min(1.0, 0.1 + 0.92 * t)) ** 0.6
            else:
                prof = math.sin(math.pi * min(1.0, 0.16 + 0.9 * t)) ** 0.8
            L = (w / 2 - 0.5) * prof
            if (h - 1 - j) % step == 0 and L >= 1.2 and t > 0.04:
                for side in (-1, 1):
                    Ls = L * rng.uniform(0.8, 1.0)
                    dy = -0.75 * Ls if not palm else 0.7 * Ls
                    n = int(Ls * 2) + 1
                    for k in range(n + 1):
                        f = k / n
                        x = cx + side * (0.7 + f * Ls)
                        y = j + dy * f
                        c = cols[1] if f < 0.55 else cols[0]
                        if (k + side) % 4 == 0:
                            c = cols[2]
                        if palm:
                            c = (cols[1], cols[0], cols[2])[((h - 1 - j) // step + (side > 0)) % 3] if f > 0.15 else cols[3]
                        p.put(round(x), round(y), p.jit(c, 7))
                        if not palm:
                            p.put(round(x), round(y) + 1, p.jit(cols[2] if f < 0.6 else cols[1], 6))
            if t < 0.985:
                p.put(round(cx), j, p.jit(cols[3] if not palm else mix(cols[3], V["bark_l"], 0.35), 5))
                if t < 0.3:
                    p.put(round(cx) + 1, j, p.jit(cols[3], 5))
    return paint


def p_grass(seed_cols=None):
    def paint(p):
        p.clear(V["leaf_dd"])
        rng = p.rng
        w, h = p.w, p.h
        for b in range(9):
            x = rng.uniform(1, w - 2)
            hh = rng.randint(h // 2, h - 1)
            lean = rng.uniform(-0.35, 0.35)
            c0 = rng.choice((V["leaf_l"], V["leaf"], V["leaf_h"], V["moss_l"]))
            for d in range(hh):
                xx = x + lean * d + 0.02 * d * d * (1 if lean > 0 else -1)
                c = mix(V["leaf_d"], c0, min(1, d / (hh * 0.5)))
                p.put(round(xx), h - 1 - d, p.jit(c, 6))
                if d < hh * 0.4:
                    p.put(round(xx) + 1, h - 1 - d, p.jit(mix(c, V["leaf_d"], 0.4), 6))
    return paint


def p_vine(p):
    """Liane pendante (8 x 64, accroche en haut) : tige qui ondule, feuilles de 2-3 px de part et d'autre."""
    p.clear(V["leaf_dd"])
    rng = p.rng
    w, h = p.w, p.h
    ph = rng.uniform(0, 6.28)
    for j in range(h):
        x = 3.5 + 1.2 * math.sin(j * 0.21 + ph)
        p.put(round(x), j, p.jit(V["leaf"] if j % 5 else V["leaf_d"], 6))
        if j < h * 0.3:
            p.put(round(x) + 1, j, p.jit(V["moss"], 6))
    j = rng.randint(0, 3)
    side = 1
    while j < h - 2:
        x = 3.5 + 1.2 * math.sin(j * 0.21 + ph)
        L = rng.choice((2, 2, 3))
        for k in range(1, L + 1):
            xx = round(x) + side * k
            p.put(xx, j, p.jit(V["moss_h"] if k == L else V["leaf_h"], 8))
            p.put(xx, j + 1, p.jit(V["leaf_l"], 8))
            if k < L:
                p.put(xx, j + 2, p.jit(V["leaf"], 6))
        side = -side
        j += rng.choice((3, 3, 4, 4))


def p_fringe(p):
    """Frange de mousse (64 x 12) : 2-3 rangs pleins en haut, coulures de longueurs variees."""
    p.clear(V["moss_dd"])
    rng = p.rng
    w, h = p.w, p.h
    L = [rng.randint(2, 5) for _ in range(w)]
    for _ in range(14):
        i = rng.randrange(w)
        n = rng.randint(5, h)
        for di in range(rng.choice((1, 2, 2, 3))):
            L[(i + di) % w] = max(L[(i + di) % w], n - di)
    for i in range(w):
        for j in range(min(h, L[i])):
            c = V["moss_h"] if j == 0 else (V["moss_l"] if j == 1 else V["moss"])
            if j == L[i] - 1 and j > 1:
                c = V["moss_d"]
            if rng.random() < 0.1:
                c = V["leaf_l"]
            p.put(i, j, p.jit(c, 8))


def p_flower(kind):
    """Fleur (16 x 16) : grande corolle etoilee (11 px) lumineuse, coeur dore, tige courte et feuilles."""
    def paint(p):
        p.clear(V["leaf_dd"])
        w, h = p.w, p.h
        c, cl, cd = {"or": (V["fl_or"], V["fl_or_l"], V["fl_or_d"]), "red": (V["fl_red"], V["fl_red_l"], V["fl_red_d"]),
                     "lil": (V["fl_lil"], V["fl_lil_l"], V["fl_lil_d"])}[kind]
        cx = w // 2
        for j in range(10, h):                      # tige
            p.put(cx, j, p.jit(V["leaf_d"], 5))
        for (i, j) in ((cx - 3, 13), (cx - 2, 12), (cx - 1, 13), (cx + 2, 14), (cx + 3, 13), (cx + 4, 12), (cx - 2, 14),
                       (cx + 1, 12), (cx - 4, 12), (cx + 3, 12)):
            p.put(i, j, p.jit(V["leaf_l"], 7))
        cy = 5.5
        for j in range(0, 12):
            for i in range(0, w):
                x, y = i + 0.5 - cx, j + 0.5 - cy
                a = math.atan2(y, x)
                rr = math.hypot(x, y)
                lim = 5.6 * (0.5 + 0.5 * abs(math.cos(2.5 * (a + 0.31))))
                if rr < lim:
                    col = cl if rr < lim - 1.3 else (c if rr < lim - 0.5 else cd)
                    if y < -0.5 and rr > 1.5 and rr < lim - 1.3:
                        col = mix(cl, (255, 255, 255), 0.15)
                    p.put(i, j, p.jit(col, 7))
        for (i, j) in ((cx - 1, 5), (cx, 5), (cx - 1, 6), (cx, 6)):
            p.put(i, j, V["gold"] if (i + j) % 2 else V["flame_l"])
    return paint


def p_bloom_top(kind):
    def paint(p):
        p.clear(V["leaf_dd"])
        c, cl = {"or": (V["fl_or"], V["fl_or_l"]), "red": (V["fl_red"], V["fl_red_l"]), "lil": (V["fl_lil"], V["fl_lil_l"])}[kind]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                x, y = i + 0.5 - w / 2, j + 0.5 - h / 2
                r = math.hypot(x, y)
                a = math.atan2(y, x)
                lim = (w / 2 - 0.3) * (0.62 + 0.38 * abs(math.cos(2.5 * a)))
                if r < lim:
                    p.put(i, j, p.jit(cl if r < lim * 0.55 else c, 8))
                if r < 1.2:
                    p.put(i, j, V["gold"])
    return paint


def p_cloth_cut(p):
    """Tissu rouge de l'autel (32 x 40) : bandeau dore, symbole dore (figure a trident), plis, bas dechire et trous."""
    p.clear(V["cloth_d"])
    rng = p.rng
    w, h = p.w, p.h
    bottom = []
    for i in range(w):
        b = h - 1 - (3 if (i // 3) % 2 else 0) - rng.randint(0, 3)
        if i % 7 == 3:
            b -= rng.randint(3, 7)
        bottom.append(b)
    for i in range(w):
        f = math.sin(i * 2 * math.pi / 8.0)
        base = mix(V["cloth"], V["cloth_l"], 0.35 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.45 * f)
        for j in range(bottom[i] + 1):
            c = base
            if j >= bottom[i] - 1:
                c = V["cloth_d"]
            p.put(i, j, p.jit(c, 6))
    for i in range(1, w - 1):                      # bandeau dore en haut et franges laterales
        p.put(i, 2, V["gold"])
        p.put(i, 3, V["gold_d"] if i % 2 else V["gold"])
    for j in range(4, h - 8):
        p.put(1, j, V["gold_d"])
        p.put(w - 2, j, V["gold_d"])
    cx = w // 2
    for j in range(9, 30):                         # le symbole : hampe, trident, bras, losange
        p.put(cx, j, V["gold"])
        p.put(cx - 1, j, V["gold_d"] if j > 13 else V["gold"])
    for (i, j) in ((cx - 4, 9), (cx - 4, 10), (cx - 4, 11), (cx - 3, 12), (cx - 2, 12), (cx + 2, 9), (cx + 2, 10), (cx + 2, 11),
                   (cx + 1, 12), (cx, 12), (cx - 5, 18), (cx - 4, 17), (cx - 3, 16), (cx - 2, 16), (cx + 1, 16), (cx + 2, 16),
                   (cx + 3, 17), (cx + 4, 18), (cx - 3, 23), (cx - 2, 22), (cx + 1, 22), (cx + 2, 23), (cx - 3, 6), (cx + 2, 6),
                   (cx - 1, 7), (cx, 7)):
        p.put(i, j, V["gold"])
    for k in range(3):                             # trous de la toile
        i, j = rng.randrange(4, w - 4), rng.randrange(h // 2, h - 8)
        for (a, b) in ((0, 0), (1, 0), (0, 1)):
            p.a[p.v0 + j + b, p.u0 + i + a, 3] = 0


def p_disc(p):
    """Face du disque ancien (48 x 48, 16 px par bloc, centre (24, 24)) : jante segmentee, gorge, couronne de
    cartouches a glyphes (un sur deux turquoise), anneau clair, anneau turquoise segmente, couronne interieure a
    8 rayons et glyphes turquoise, anneau et coeur turquoise (les incrustations vives sont ajoutees en lueurs)."""
    w, h = p.w, p.h
    rng = p.rng
    cx = cy = 24.0
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(x, y)
            a = (math.degrees(math.atan2(y, x)) + 360) % 360
            c = V["stone"]
            if r >= 23.4:
                c = V["stone_d"]                              # arete exterieure
            elif r >= 20:                                     # jante : 12 blocs biseautes
                seg = a % 30
                c = mix(V["stone_l"], V["stone_h"], 0.35)
                if seg < 2.4:
                    c = V["mortar"]
                elif seg < 4.5 or r < 20.9:
                    c = mix(V["stone_h"], (255, 255, 255), 0.15)
                elif seg > 27.4 or r > 22.5:
                    c = V["stone"]
            elif r >= 18.2:
                c = V["mortar"] if r < 19.6 else V["stone_d"]  # gorge
            elif r >= 12:                                     # couronne de glyphes : 10 cartouches
                seg = a % 36
                c = mix(V["stone_l"], V["stone"], 0.35)
                if seg < 2.5:
                    c = V["mortar"]
                else:
                    # glyphe : crochet / spirale grave selon le cartouche
                    k = int(a // 36)
                    u = (seg - 2.5) / 33.5
                    v = (r - 12) / 6.6
                    pat = (k % 3)
                    g = False
                    if pat == 0:
                        g = (0.2 < u < 0.8 and abs(v - 0.3) < 0.1) or (abs(u - 0.2) < 0.08 and 0.3 < v < 0.8) or \
                            (0.2 < u < 0.6 and abs(v - 0.75) < 0.1)
                    elif pat == 1:
                        g = (abs(u - 0.5) < 0.08 and 0.15 < v < 0.85) or (0.25 < u < 0.75 and abs(v - 0.5) < 0.1)
                    else:
                        g = (abs(u - 0.3) < 0.08 and 0.2 < v < 0.8) or (abs(u - 0.7) < 0.08 and 0.2 < v < 0.8) or \
                            (0.3 < u < 0.7 and abs(v - 0.2) < 0.1)
                    if g:
                        c = mix(V["turq_d"], V["turq"], 0.45) if k % 2 == 0 else V["mortar"]
                    elif v < 0.12 or u < 0.06:
                        c = V["stone_h"]
                    elif v > 0.88 or u > 0.94:
                        c = V["stone_d"]
            elif r >= 11:
                c = V["mortar"]
            elif r >= 9.6:                                    # anneau clair (relief peint)
                c = V["stone_h"] if y < -0.5 else (V["stone_l"] if r < 10.6 else V["stone_d"])
            elif r >= 8.4:                                    # anneau turquoise en 16 segments
                c = V["turq"] if (a % 22.5) > 3.5 else V["mortar"]
            elif r >= 3.6:                                    # couronne interieure : rayons et glyphes turquoise
                c = mix(V["stone_d"], V["turq_d"], 0.45)
                am = a % 45
                if am < 5.5 or am > 39.5:
                    c = V["turq"]
                elif 5.4 < r < 6.8 and 14 < am < 31:
                    c = mix(V["turq"], V["turq_l"], 0.4)
                elif r > 7.6:
                    c = mix(V["stone_d"], V["turq_d"], 0.25)
            elif r >= 2.3:
                c = V["turq"]                                 # anneau turquoise central
            elif r >= 1.5:
                c = V["stone_l"]
            else:
                c = V["turq_l"]
            p.put(i, j, p.jit(c, 5))
    _moss_spots(p, 0.4)


def p_col_end(p):
    """Bout de la colonne couchee (24 x 24, centre (12, 12)) : octogone, anneau, creux central circulaire."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5 - w / 2, j + 0.5 - h / 2
            r = math.hypot(x, y)
            c = mix(V["stone_l"], V["stone"], 0.3)
            if r < 7.2:
                c = mix(V["stone_d"], V["stone"], 0.45)
                if r < 5:
                    c = mix(V["stone_d"], V["mortar"], 0.3)
                if y < -r * 0.3 and r > 5:
                    c = V["stone_d"]
            elif r < 8.2:
                c = V["mortar"]
            elif r < 9.4:
                c = V["stone_h"]
            p.put(i, j, p.jit(c, 6))
    _moss_spots(p, 0.5)


# (nom: largeur, hauteur, peintre)  ; les entrees "sub" designent une partie d'un sprite peint
MATERIALS = {
    # tuiles 64 (mode tile par defaut)
    "stone": (64, 64, p_stone_tile), "moss": (64, 64, p_moss_tile), "moss_dark": (64, 64, p_moss_dark_tile),
    "bark": (64, 64, p_bark_tile), "wood": (64, 64, p_wood_tile), "cloth": (64, 64, p_cloth_tile),
    "flutes_h": (64, 64, p_flutes_h), "flutes_v": (64, 64, p_flutes_v), "meander": (64, 64, p_meander),
    "dark": (64, 64, p_dark_tile), "carved": (64, 64, p_carved),
    # sprites (mode stretch / crop / decal)
    "disc": (48, 48, p_disc), "fern_frond": (16, 64, p_frond("fern")), "palm_frond": (16, 64, p_frond("palm")),
    "fern2_frond": (16, 64, p_frond("fern")), "blue_frond": (16, 64, p_frond("fern_blue")),
    "vine_0": (8, 64, p_vine), "vine_1": (8, 64, p_vine), "vine_2": (8, 64, p_vine), "vine_3": (8, 64, p_vine),
    "cloth_cut": (32, 40, p_cloth_cut), "col_end": (24, 24, p_col_end),
    "fringe_0": (64, 12, p_fringe), "fringe_1": (64, 12, p_fringe),
    "grass_0": (16, 16, p_grass()), "grass_1": (16, 16, p_grass()), "grass_2": (16, 16, p_grass()),
    "flower_or": (16, 16, p_flower("or")), "flower_red": (16, 16, p_flower("red")), "flower_lil": (16, 16, p_flower("lil")),
    "bloom_or": (8, 8, p_bloom_top("or")), "bloom_red": (8, 8, p_bloom_top("red")), "bloom_lil": (8, 8, p_bloom_top("lil")),
    "skull": (16, 16, p_skull_tile), "skull_face": (6, 6, p_skull_face), "bone": (16, 16, p_bone),
    "cloth_top": (16, 16, p_cloth_top), "skull_jaw": (6, 3, p_skull_jaw),
    "flesh": (16, 16, p_flesh), "tongue": (16, 16, p_tongue), "wax": (8, 16, p_wax), "bowl_in": (8, 8, p_bowl_in),
    "glow_flame": (8, 16, p_glow_flame), "glow_core": (8, 8, p_glow_core), "glow_turq": (16, 16, p_glow_turq),
    "glow_turq_l": (8, 8, p_glow_turq_l), "glow_eye": (5, 4, p_glow_eye),
}
for _k in BEVEL_KINDS:
    for _w, _h in BEVEL_SHAPES:
        for _n in range(BEVEL_N):
            MATERIALS["%s_%dx%d_%d" % (_k, _w, _h, _n)] = (_w, _h, p_bevel(_k))
# moities de frondes (base / pointe) : sous-regions des sprites peints entiers
SUBS = {}
for _f in ("fern_frond", "palm_frond", "fern2_frond", "blue_frond"):
    SUBS[_f.replace("_frond", "_a")] = (_f, 0, 32, 16, 32)
    SUBS[_f.replace("_frond", "_b")] = (_f, 0, 0, 16, 32)
    for _h, _y in (("a", 32), ("b", 0)):
        SUBS[_f.replace("_frond", "_%sL" % _h)] = (_f, 0, _y, 8, 32)
        SUBS[_f.replace("_frond", "_%sR" % _h)] = (_f, 8, _y, 8, 32)
TILES = {k for k, (w, h, _p) in MATERIALS.items() if w == 64 and h == 64}
CUT_MATS = {"fern_frond", "palm_frond", "fern2_frond", "blue_frond", "vine_0", "vine_1", "vine_2", "vine_3", "cloth_cut",
            "fringe_0", "fringe_1", "grass_0", "grass_1", "grass_2", "flower_or", "flower_red", "flower_lil", "bloom_or",
            "bloom_red", "bloom_lil"} | set(SUBS)
BASE_ROWS = 300          # les materiaux occupent y < 300 ; dessous, 4 zones de lumiere cuite
ZONES = {"jungle_autel_sacrificiel": (0, 300), "jungle_disque_ancien": (256, 300), "jungle_statue_serpent": (0, 406),
         "jungle_statue_moussue": (256, 406)}
ZONE_W, ZONE_H = 256, 106


class Atlas:
    """Atlas du groupe : materiaux ranges par hauteur decroissante (y < BASE_ROWS), puis les zones de lumiere cuite.
    save(owner) repeint les materiaux et la zone de owner, et garde les zones des autres decorations telles qu'elles
    sont dans le fichier deja ecrit."""

    def __init__(self):
        self.regions = {}
        order = sorted(MATERIALS, key=lambda n: (-MATERIALS[n][1], -MATERIALS[n][0], list(MATERIALS).index(n)))
        x = y = row = 0
        for name in order:
            w, h, _pa = MATERIALS[name]
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS (%d)" % (y + row))
        for s, (parent, dx, dy, w, h) in SUBS.items():
            U, Vv, _w, _h = self.regions[parent]
            self.regions[s] = (U + dx, Vv + dy, w, h)
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["stone_d"]
        a[..., 3] = 255
        for i, name in enumerate(MATERIALS):
            w, h, painter = MATERIALS[name]
            u0, v0, _w, _h = self.regions[name]
            painter(Spr(a, u0, v0, w, h, 1000 + i * 37))
        self.arr = {VAR: a}
        self.base = {VAR: a.copy()}

    def reset_zone(self, owner):
        zx, zy = ZONES[owner]
        self.arr[VAR][zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[VAR][zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self, v=VAR):
        return os.path.join(ASSETS, "textures/entity/%s.png" % ATLAS_NAME)

    def save(self, owner=None):
        p = self.path()
        if owner is not None and os.path.exists(p):
            old = np.array(Image.open(p).convert("RGBA"))
            if old.shape == self.arr[VAR].shape:
                for other, (zx, zy) in ZONES.items():
                    if other != owner:
                        self.arr[VAR][zy:zy + ZONE_H, zx:zx + ZONE_W] = old[zy:zy + ZONE_H, zx:zx + ZONE_W]
        os.makedirs(os.path.dirname(p), exist_ok=True)
        Image.fromarray(self.arr[VAR], "RGBA").save(p)
        with open(p, "rb") as f:
            return {VAR: f.read()}


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


# ---------------------------------------------------------------- modele (boites alignees + plans + resolveur)
class Bone(fd.Bone):
    pass


UVAX = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
        "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}


def bevel_for(kind, wpx, hpx, seed):
    """Image biseautee la plus proche de la taille de la face (w x h px a 16 px par bloc)."""
    best = None
    for (w, h) in BEVEL_SHAPES:
        s = abs(math.log(max(wpx, 1.0) / w)) + abs(math.log(max(hpx, 1.0) / h))
        if best is None or s < best[0] - 1e-9:
            best = (s, w, h)
    return "%s_%dx%d_%d" % (kind, best[1], best[2], seed % BEVEL_N)


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco), plans a une face, atlas du groupe B."""
    grow_only = True

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self._names = {}
        self._group = None
        self.group_rot = {}

    def set_group(self, name):
        """Groupe rigide courant : les boites creees ensuite lui appartiennent (resolues et cachees entre elles
        seulement) ; group_rot[name] = [(R, pivot), ...] les tourne en bloc apres la resolution (apply_groups)."""
        self._group = name

    def apply_groups(self):
        """Tourne chaque groupe rigide (transformations dans l'ordre) : les faces cachees restent cachees, les paires
        deja ecartees le restent (mouvement rigide)."""
        for b in self.boxes:
            tr = self.group_rot.get(b.group)
            if not tr or getattr(b, "keep_culled", None) is not None:
                continue
            c = (b.lo + b.hi) / 2
            R = np.eye(3) if b.rot is None else b.rot
            for Rg, pv in tr:
                pv = np.array(pv, float)
                c = pv + np.array(Rg) @ (c - pv)
                R = np.array(Rg) @ R
            dl = c - (b.lo + b.hi) / 2
            b.keep_culled = set(b.culled)
            b.lo, b.hi = b.lo + dl, b.hi + dl
            b.rot = R
            b.cover = False

    def gpoint(self, group, p):
        """Position d'un point du groupe apres sa rotation (pivot d'un os, point fx)."""
        c = np.array(p, float)
        for Rg, pv in self.group_rot.get(group, ()):
            pv = np.array(pv, float)
            c = pv + np.array(Rg) @ (c - pv)
        return tuple(float(v) for v in c)

    def uniq(self, base):
        n = self._names.get(base, 0)
        self._names[base] = n + 1
        return base if n == 0 else "%s_%d" % (base, n)

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    @staticmethod
    def _spec(mm):
        if mm is None:
            return None
        if isinstance(mm, tuple):
            return mm
        if mm in BEVEL_KINDS or mm == "rock_cap":
            return (mm, "auto")
        if mm not in MATERIALS and mm not in SUBS:
            raise KeyError("materiau inconnu: %s" % mm)
        return (mm, "tile" if mm in TILES else "stretch")

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, **kw):
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if lo[1] < 0 and rot is None:
            hi[1] -= lo[1]
            lo[1] = 0.0
        if not isinstance(mat, dict):
            mat = {"all": mat}
        faces = {k: self._spec(mat.get(k, mat.get("all"))) for k in KEYS}
        b = fd.Box(bone, name, lo, hi, faces)
        b.group = self._group
        b.rot = None if rot is None else np.array(rot, float)
        b.plane = None
        b.only = None
        if b.rot is not None:
            b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def plane(self, bone, name, lo, hi, key, mat):
        """PLAN aligne : lo / hi egaux sur l'axe de `key`, une seule face (key) ; nom cut_* (decoupe alpha)."""
        k, s = fd._axis(key)
        lo, hi = [float(v) for v in lo], [float(v) for v in hi]
        lo[k] = hi[k] = float(lo[k])
        lo2 = [min(lo[i], hi[i]) for i in range(3)]
        hi2 = [max(lo[i], hi[i]) for i in range(3)]
        if not name.startswith(("cut_", "glow_cut_")):
            name = "cut_" + name
        faces = {kk: None for kk in KEYS}
        faces[key] = self._spec(mat)
        b = fd.Box(bone, name, lo2, hi2, faces)
        b.group = self._group
        b.rot = None
        b.plane = k
        b.only = None
        b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def rplane(self, bone, name, center, R, w, h, mat):
        """PLAN tourne : rectangle w x h dans le plan local x-y (face +z locale), centre `center`, rotation R."""
        c = np.array(center, float)
        if not name.startswith(("cut_", "glow_cut_")):
            name = "cut_" + name
        faces = {kk: None for kk in KEYS}
        faces["+z"] = self._spec(mat)
        b = fd.Box(bone, name, c - np.array([w / 2, h / 2, 0.0]), c + np.array([w / 2, h / 2, 0.0]), faces)
        b.group = self._group
        b.rot = np.array(R, float)
        b.plane = 2
        b.only = None
        b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def rbox(self, bone, name, lo, hi, mat, R, pivot):
        """Boite (lo, hi) d'un ensemble rigide tourne de R autour de `pivot` : boite tournee autour de son centre
        deplace. Une decalcomanie ('decal', ancre) suit la boite."""
        lo, hi = np.array(lo, float), np.array(hi, float)
        c = (lo + hi) / 2
        c2 = np.array(pivot, float) + np.array(R) @ (c - np.array(pivot, float))
        dl = c2 - c
        if isinstance(mat, dict):
            mat = {k: ((v[0], v[1], tuple(np.array(v[2], float) + dl)) if isinstance(v, tuple) and len(v) == 3 else v)
                   for k, v in mat.items()}
        return self.box(bone, name, *(lo + dl), *(hi + dl), mat, rot=R)

    def remove(self, b):
        self.boxes.remove(b)
        b.bone.boxes.remove(b)

    def _rot_faces(self):
        out = []
        for b in self.boxes:
            if b.rot is None:
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            corners = np.array([c + b.rot @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
            hidden = set(getattr(b, "keep_culled", None) or ())
            for k in range(3):
                for j in range(3):
                    if abs(b.rot[k, j]) > 0.9999:
                        o = [q for q in range(3) if q != k]
                        for s in (1, -1):
                            # seules les faces DESSINEES de la boite tournee sont des obstacles (pas les tranches
                            # d'un plan, ni les faces cachees d'un groupe)
                            lkey = ("+" if s * b.rot[k, j] > 0 else "-") + "xyz"[j]
                            if b.faces[lkey] is None or lkey in hidden:
                                continue
                            out.append((k, s, float(c[k] + s * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name))
        return out

    def face_list(self, boxes=None, drawn_only=True):
        return fd.Model.face_list(self, [b for b in (self.boxes if boxes is None else boxes) if b.rot is None], drawn_only)

    def face_region(self, b, key):
        """(nom de region, mode) effectifs d'une face : 'auto' -> image biseautee choisie selon la taille."""
        mat, mode = b.faces[key][0], b.faces[key][1]
        if mode == "auto":
            (ua, _us), (va, _vs) = UVAX[key]
            wpx, hpx = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            kind = mat
            if key == "-y":
                kind = "rock" if mat != "rock_dark" else "rock_dark"
            elif key == "+y" and mat in ("rock_moss", "rock_top", "rock_cap"):
                kind = "rock_top"
            elif mat == "rock_top":
                kind = "rock_moss"
            elif mat == "rock_cap":
                kind = "rock"
            seed = zlib.crc32(("%s/%s/%s" % (self.name, b.name, key)).encode())
            return bevel_for(kind, wpx, hpx, seed), "stretch"
        return mat, mode

    def face_uv(self, b, key):
        spec = b.faces[key]
        mat, mode = spec[0], spec[1]
        if mode == "@":
            U, Vv, w, h = mat
            return [round(U, 4), round(Vv, 4), round(U + w, 4), round(Vv + h, 4)]
        mat, mode = self.face_region(b, key)
        U, Vv, rw, rh = self.atlas.regions[mat]
        (ua, us), (va, vs) = UVAX[key]
        if mode == "stretch":
            return [U, Vv, U + rw, Vv + rh]
        if mode == "crop":                     # u : toute la largeur ; v : depuis le haut, longueur de la face
            hv = (b.hi[va] - b.lo[va]) * 16
            return [U, Vv, U + rw, round(Vv + min(rh, hv), 4)]
        if mode == "htile":                    # u en tuile (raccord au monde) ; v : depuis le haut, recadre
            hv = (b.hi[va] - b.lo[va]) * 16
            start = b.lo[ua] if us > 0 else b.hi[ua]
            w = (b.hi[ua] - b.lo[ua]) * 16
            off = (us * start * 16) % rw
            if w >= rw:
                off, w = 0, rw
            elif off + w > rw:
                off = rw - w
            return [round(U + off, 4), Vv, round(U + off + w, 4), round(Vv + min(rh, hv), 4)]
        if mode == "decal":                    # image ancree au monde : anchor = coin haut-gauche (point 3D)
            A = spec[2]
            su = b.lo[ua] if us > 0 else b.hi[ua]
            sv = b.lo[va] if vs > 0 else b.hi[va]
            u1 = (us * su - us * A[ua]) * 16
            v1 = (vs * sv - vs * A[va]) * 16
            w = (b.hi[ua] - b.lo[ua]) * 16
            h = (b.hi[va] - b.lo[va]) * 16
            u1 = min(max(u1, 0), rw - w) if w <= rw else 0
            v1 = min(max(v1, 0), rh - h) if h <= rh else 0
            return [round(U + u1, 4), round(Vv + v1, 4), round(U + u1 + min(w, rw), 4), round(Vv + v1 + min(h, rh), 4)]
        # tile
        out = []
        for (ax, sg), R0, RW in ((UVAX[key][0], U, rw), (UVAX[key][1], Vv, rh)):
            start = b.lo[ax] if sg > 0 else b.hi[ax]
            w = (b.hi[ax] - b.lo[ax]) * PPB
            off = (sg * start * PPB) % RW
            if w >= RW:
                off, w = 0, RW
            elif off + w > RW:
                off = RW - w
            out.append((R0 + off, R0 + off + w))
        return [round(out[0][0], 4), round(out[1][0], 4), round(out[0][1], 4), round(out[1][1], 4)]

    def cbox(self, bone, name, c, s, mat):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat)

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Comme forgelib_deco._conflicts, mais chaque paire est rangee selon l'ordre des faces (et non l'adresse
        memoire des objets) : le resultat du resolveur est le meme a chaque execution."""
        buckets = {}
        for f in fs_b:
            buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
        rank = {id(f): i for i, f in enumerate(fs_b)} if same else None
        out = []
        for ia, fa in enumerate(fs_a):
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is fa[7] or (same and rank[id(fb)] <= ia):
                        continue
                    if abs(fa[2] - fb[2]) >= MIN_GAP + 1e-4:      # marge : 1/64 tout juste compte (groupes tournes)
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    @staticmethod
    def _count(fs, buckets, exclude):
        n = 0
        for fa in fs:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= MIN_GAP + 1e-4:
                        continue
                    if fb[7] is not None and fa[7] is not None and fb[7].group != fa[7].group:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    def resolve(self, fixed=(), passes=60, verbose=True):
        """Comme necrolib_c.resolve ; un PLAN en conflit se deplace en entier le long de sa normale."""
        fixed = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        for it in range(passes):
            self._cull()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed)
            pairs = [(a, b) for a, b in pairs if b[7] is None or a[7].group == b[7].group]
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine + fixed:
                buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
            # contacts : TOUTES les faces (meme cachees) ; une face collee a une voisine ne recule jamais
            allb = {}
            for f in self.face_list(drawn_only=False) + fixed:
                allb.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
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
                        and (c[7] is None or c[7].plane is None)
                        for dd in (-1, 0, 1) for c in allb.get((k, int(math.floor(f[2] * 64)) + dd), ()))
                    for d in (1.125, -1.125, 1.5, -1.5, 2, -2, 3, -3, 4, -4):   # 1.125 : marge (rotations des groupes)
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        recede = 1 if (self.grow_only and b.plane is None and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane is not None:
                            lo[k] = hi[k] = target
                            if lo[1] < -1e-9:
                                continue
                        else:
                            if s > 0:
                                hi[k] = target
                            else:
                                lo[k] = target
                            if hi[k] - lo[k] < MIN_TH - 1e-9 or lo[1] < -1e-9:
                                continue
                        old = (b.lo, b.hi)
                        b.lo, b.hi = lo, hi
                        score = self._count(self.face_list([b], drawn_only=True), buckets, b)
                        b.lo, b.hi = old
                        vol = float(np.prod(b.size())) + (0.0 if b.plane is None else -10.0)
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
                b.culled = set(getattr(b, "keep_culled", None) or ())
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
                    if c is b or c.group != b.group:
                        continue
                    if not all(c.lo[j] - e <= lo[j] and hi[j] <= c.hi[j] + e for j in range(3)):
                        continue
                    if b.plane is not None:
                        inside = c.lo[k] + 1e-4 < p < c.hi[k] - 1e-4
                        if inside:
                            b.culled.add(key)
                            n += 1
                            break
                        continue
                    beyond = (c.hi[k] > p + 1e-4) if s > 0 else (c.lo[k] < p - 1e-4)
                    if beyond:
                        b.culled.add(key)
                        n += 1
                        break
        return n

    def to_json(self, png):
        elements = []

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
        tname = ATLAS_NAME + ".png"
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


# ---------------------------------------------------------------- rotations
def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def frame_from(d, roll=0.0):
    """Matrice dont l'axe local y = d (direction de la fronde), x = largeur horizontale (tournee de `roll` degres
    autour de d), z = normale."""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    up = np.array([0.0, 1.0, 0.0])
    w = np.cross(up, d)
    if np.linalg.norm(w) < 1e-6:
        w = np.array([1.0, 0, 0])
    w /= np.linalg.norm(w)
    n = np.cross(w, d)
    if roll:
        a = math.radians(roll)
        w, n = w * math.cos(a) + n * math.sin(a), -w * math.sin(a) + n * math.cos(a)
    return np.column_stack([w, d, n])


def _dir(yaw, pitch):
    a, e = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])


# ---------------------------------------------------------------- vegetation (plans)
def _lowest(b):
    c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
    return min((c + b.rot @ (half * np.array([sx, sy, 0])))[1] for sx in (-1, 1) for sy in (-1, 1))


def frond(m, bone, name, base, yaw, p1, p2, L1, L2, w, kind="fern", roll=0.0, v=True, vang=24.0):
    """Fronde en deux troncons : base qui monte (pente p1), pointe qui retombe (pente p2). v : chaque troncon est
    fait de DEUX demi-plans releves en V de part et d'autre du rachis (+-vang degres), la fronde a du volume sous
    tous les angles. Renvoie la pointe."""
    base = np.array(base, float)
    d1 = _dir(yaw, p1)
    j = base + d1 * (L1 - P * 0.6)
    d2 = _dir(yaw, p2)
    out = []
    for seg, (d, start, L, ww, rl) in enumerate(((d1, base, L1, w, roll), (d2, j, L2, w * 0.92, roll * 0.8))):
        c = start + d * L / 2
        h = "ab"[seg]
        if not v:
            out.append(m.rplane(bone, m.uniq("cut_%s_%s" % (name, h)), c, frame_from(d, rl), ww, L, "%s_%s" % (kind, h)))
            continue
        RL, RR = frame_from(d, rl - vang), frame_from(d, rl + vang)
        out.append(m.rplane(bone, m.uniq("cut_%s_%sL" % (name, h)), c - RL[:, 0] * ww / 4, RL, ww / 2, L, "%s_%sL" % (kind, h)))
        out.append(m.rplane(bone, m.uniq("cut_%s_%sR" % (name, h)), c + RR[:, 0] * ww / 4, RR, ww / 2, L, "%s_%sR" % (kind, h)))
    for b in out:
        low = _lowest(b)
        if low < 0.004:
            b.lo[1] += 0.004 - low
            b.hi[1] += 0.004 - low
    return j + d2 * L2


def fern(m, bone, name, base, n, L, rng, kind="fern", pitch=(48, 72), droop=(10, 40), yaw0=None, spread=360.0,
         w=0.42, v=True):
    """Touffe de fougere : n frondes en V (deux troncons), rayonnantes (spread degres autour de yaw0), longueurs
    et largeurs variees (frondes du coeur plus courtes et plus droites)."""
    y0 = rng.uniform(0, 360) if yaw0 is None else yaw0
    for i in range(n):
        if spread >= 359:
            yaw = y0 + 360.0 * i / n + rng.uniform(-14, 14)
        else:
            yaw = y0 - spread / 2 + spread * (i + 0.5) / n + rng.uniform(-8, 8)
        inner = i % 3 == 2
        p1 = rng.uniform(*pitch) + (10 if inner else 0)
        p2 = p1 - rng.uniform(*droop) - (12 if inner else 25)
        ll = L * (rng.uniform(0.55, 0.75) if inner else rng.uniform(0.8, 1.08))
        frond(m, bone, "%s_%d" % (name, i), base, yaw, min(p1, 86), p2, ll * 0.52, ll * 0.5, w * rng.uniform(0.85, 1.12),
              kind, roll=rng.uniform(-20, 20), v=v)


def palm(m, bone, name, base, h, rng, lean=(0.25, 0.0), n=7, L=1.1, kind="palm", trunk_w=0.22, p1=(18, 40),
         p2=(-48, -22), w=0.5, fbone=None):
    """Petit palmier : tronc en troncons decales (ecorce annelee) qui penche vers lean (dx, dz), couronne de n palmes
    (pente de la base p1, de la pointe p2) dans l'os fbone (par defaut celui du tronc)."""
    x, y, z = base
    segs = max(3, int(round(h / 0.36)))
    sh = h / segs
    tw = trunk_w
    for i in range(segs):
        f = (i + 0.5) / segs
        cx = x + lean[0] * f * f
        cz = z + lean[1] * f * f
        ww = max(0.12, tw - 0.012 * i)
        m.box(bone, m.uniq("%s_tronc" % name), cx - ww / 2, y + i * sh, cz - ww / 2, cx + ww / 2, y + (i + 1) * sh + P / 2,
              cz + ww / 2, "bark")
    top = np.array([x + lean[0], y + h, z + lean[1]])
    if kind == "palm":
        m.box(bone, m.uniq("%s_coeur" % name), top[0] - 0.1, top[1] - 0.04, top[2] - 0.1, top[0] + 0.1, top[1] + 0.1,
              top[2] + 0.1, "moss_dark")
    y0 = rng.uniform(0, 360)
    for i in range(n):
        yaw = y0 + 360.0 * i / n + rng.uniform(-12, 12)
        frond(m, fbone or bone, "%s_palme_%d" % (name, i), top + np.array([0, 0.05, 0]), yaw, rng.uniform(*p1),
              rng.uniform(*p2), L * 0.5 * rng.uniform(0.85, 1.05), L * 0.55 * rng.uniform(0.85, 1.1),
              w * rng.uniform(0.9, 1.1), kind, roll=rng.uniform(-22, 22))
    return top


def tuft(m, bone, name, base, h, rng, mat=None, w=None, n=3):
    """Touffe d'herbe : n plans verticaux croises (lacet aleatoire), hauteurs et largeurs variees."""
    y0 = rng.uniform(0, 180)
    x, y, z = base
    for i in range(n):
        hh = h * rng.uniform(0.75, 1.15)
        ww = w or hh * rng.uniform(1.0, 1.4)
        mm = mat or rng.choice(("grass_0", "grass_1", "grass_2"))
        R = _ry(y0 + 180.0 * i / n + rng.uniform(-12, 12))
        m.rplane(bone, m.uniq("cut_%s" % name), (x + rng.uniform(-0.04, 0.04), y + hh / 2 + 0.003, z + rng.uniform(-0.04, 0.04)),
                 R, ww, hh, mm)


def flower(m, bone, name, base, h, rng, kind="or"):
    """Fleur : deux plans croises (tige, feuilles, corolle) + corolle vue de dessus (plan horizontal incline)."""
    x, y, z = base
    y0 = rng.uniform(0, 90)
    for i in range(2):
        R = _ry(y0 + 90 * i + rng.uniform(-8, 8))
        m.rplane(bone, m.uniq("cut_%s" % name), (x, y + h / 2 + 0.003, z), R, h * 1.05, h, "flower_" + kind)
    R = _ry(rng.uniform(0, 90)) @ _rx(-90 + rng.uniform(-14, 14))
    m.rplane(bone, m.uniq("cut_%s_top" % name), (x, y + h * 0.67, z), R, h * 0.68, h * 0.68, "bloom_" + kind)


def vine_plane(m, bone, name, top, L, key="+z", w=0.5, mat=None, rng=None):
    """Liane pendante en PLAN (largeur w, longueur L) accrochee en `top` (x, y, z) ; key = face dessinee
    ('+z' : plan x-y vu de face ; '+x' / '-x' : plan z-y sur un flanc)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    mat = mat or "vine_%d" % rng.randrange(4)
    x, y, z = top
    k, _s = fd._axis(key)
    if k == 2:
        lo, hi = (x - w / 2, y - L, z), (x + w / 2, y, z)
    elif k == 0:
        lo, hi = (x, y - L, z - w / 2), (x, y, z + w / 2)
    else:
        raise ValueError("liane horizontale")
    return m.plane(bone, name, lo, hi, key, (mat, "crop"))


def fringe(m, bone, name, b, key, h=0.5, off=1.5 / 32, a0=None, a1=None, y_top=None, mat=None):
    """Frange de mousse (PLAN) devant la face laterale `key` de la boite b, accrochee sous son arete haute."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    p_ = (b.hi[k] if s > 0 else b.lo[k]) + s * off
    yt = b.hi[1] if y_top is None else y_top
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k] = hi[k] = p_
    lo[along] = b.lo[along] - P / 2 if a0 is None else a0
    hi[along] = b.hi[along] + P / 2 if a1 is None else a1
    lo[1], hi[1] = yt - h, yt
    mat = mat or ("fringe_%d" % (zlib.crc32(name.encode()) % 2))
    return m.plane(bone, name, lo, hi, key, (mat, "htile"))


def moss_cap(m, bone, name, b, rng, th=2 * P, cover=1.0, over=P, sides=("+z", "-z", "+x", "-x"), fr=0.45, frb=None):
    """Tapis de mousse sur le dessus de la boite b (debord `over`), franges pendantes sur les cotes `sides`."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    cap = m.box(bone, name, cx - sx / 2 - over, b.hi[1], cz - sz / 2 - over, cx + sx / 2 + over, b.hi[1] + th,
                cz + sz / 2 + over, {"all": "moss", "-y": "moss_dark"})
    out = [cap]
    frb = frb or m.detail
    for key in sides:
        k, s = fd._axis(key)
        edge = (cap.hi[k] if s > 0 else cap.lo[k])
        bedge = (b.hi[k] if s > 0 else b.lo[k])
        if abs(edge - bedge) > over + 1e-6 and cover < 1:
            continue                     # la mousse n'atteint pas ce bord
        along = 0 if k == 2 else 2
        h = fr * rng.uniform(0.6, 1.2)
        out.append(fringe(m, frb, m.uniq("cut_frange_%s" % name), b, key, h=min(h, b.hi[1] - b.lo[1] - P),
                          off=P / 2 + rng.choice((0, 1, 2)) / 64.0, a0=max(b.lo[along], cap.lo[along] + P / 2),
                          a1=min(b.hi[along], cap.hi[along] - P / 2)))
    return out


def moss_lumps(m, bone, name, x0, x1, z0, z1, y, n, rng, size=(0.25, 0.6), th=(1, 2, 2, 3)):
    """Mottes de mousse posees sur un dessus (y), tailles et epaisseurs (px) au hasard."""
    out = []
    for i in range(n):
        sx, sz = rng.uniform(*size), rng.uniform(*size)
        cx, cz = rng.uniform(x0 + sx / 2, x1 - sx / 2), rng.uniform(z0 + sz / 2, z1 - sz / 2)
        out.append(m.box(bone, m.uniq(name), cx - sx / 2, y, cz - sz / 2, cx + sx / 2, y + rng.choice(th) * P, cz + sz / 2,
                         {"all": "moss", "-y": "moss_dark"}))
    return out


# ---------------------------------------------------------------- pierres
def rock(m, bone, name, x0, y0, z0, x1, y1, z1, mat="rock"):
    return m.box(bone, m.uniq(name), x0, y0, z0, x1, y1, z1, mat)


def rubble(m, bone, name, c, s, mat="rock"):
    y = 0.0 if c[1] is None else c[1]
    return m.box(bone, m.uniq(name), c[0] - s[0] / 2, y, c[2] - s[2] / 2, c[0] + s[0] / 2, y + s[1], c[2] + s[2] / 2, mat)


def courses(m, bone, name, x0, x1, y0, y1, z0, z1, rng, heights=(0.42, 0.5, 0.46), lengths=(0.5, 0.62, 0.75),
            jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), top=None, mat="rock", moss_rows=1, moss_p=0.6):
    """Mur / pilier d'assises de pierres traversantes (toute l'epaisseur z0..z1), joints decales, pierres en saillie
    de 0-2 px devant (jz) et derriere (jzb), bouts qui debordent de 0-1 px (jx). top(x) : hauteur du mur ruine au point
    x (None = y1). Les `moss_rows` assises du haut sont moussues. Renvoie (boites, hauts) : toutes les boites et celles
    dont le dessus est decouvert."""
    hs, y = [], y0
    while y < y1 - 0.06:
        h = min(rng.choice(heights), y1 - y)
        if y1 - (y + h) < 0.12:
            h = y1 - y
        hs.append((y, h))
        y += h
    boxes, tops = [], []
    nrow = len(hs)
    for r, (ya, h) in enumerate(hs):
        xs = [x0]
        x = x0 + rng.choice(lengths) * (0.5 if r % 2 else 1.0)
        while x < x1 - 0.18:
            xs.append(x)
            x += rng.choice(lengths)
        xs.append(x1)
        for i in range(len(xs) - 1):
            a, bx = xs[i], xs[i + 1]
            cxm = (a + bx) / 2
            ytop = ya + h
            if top is not None and ya >= top(cxm) - 0.05:
                continue
            if top is not None and ytop > top(cxm) + 0.05:
                ytop = max(ya + 0.12, round(top(cxm) * 16) / 16)
            ja = rng.choice(jx) * P if i == 0 else 0
            jb = rng.choice(jx) * P if i == len(xs) - 2 else 0
            zf = z1 + rng.choice(jz) * P
            zb = z0 - rng.choice(jzb) * P
            mm = mat
            if mat == "rock" and (r >= nrow - moss_rows or (top is not None and ytop + h > top(cxm))) and rng.random() < moss_p:
                mm = "rock_moss"
            b = m.box(bone, m.uniq("%s_%d_%d" % (name, r, i)), a - ja, ya, zb, bx + jb, ytop, zf, mm)
            boxes.append(b)
        # dessus decouverts : calcules apres coup
    for b in boxes:
        cx = (b.lo[0] + b.hi[0]) / 2
        above = [c for c in boxes if c is not b and abs(c.lo[1] - b.hi[1]) < 1e-6 and c.lo[0] < cx < c.hi[0]]
        if not above:
            tops.append(b)
    return boxes, tops


def rock_mass(m, bone, name, x0, x1, z0, z1, hfun, rng, cell=0.5, layers=(0.36, 0.44, 0.5), y0=0.0, mat="rock",
              face_mat=None, jit=(0, 1), top_mat="rock_moss"):
    """Massif de rochers en blocs empiles : colonnes de `cell` sur la grille x0..x1 / z0..z1, hauteur hfun(x, z)
    (None ou <= y0 : pas de colonne), blocs de hauteurs `layers`, bords qui debordent de jit px. Les colonnes
    interieures sont d'un seul bloc (invisible sous le dessus). face_mat(b, key) -> materiau force pour une face
    (ex. parois sombres d'une grotte). Renvoie (boites, dessus)."""
    nx = max(1, int(round((x1 - x0) / cell)))
    nz = max(1, int(round((z1 - z0) / cell)))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
    H = {}
    for i in range(nx):
        for k in range(nz):
            h = hfun((xs[i] + xs[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2)
            if h is not None and h > y0 + 0.1:
                H[(i, k)] = round(h * 16) / 16
    boxes, tops = [], []
    for (i, k), h in H.items():
        nb = [H.get((i + di, k + dk), y0) for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        edge = min(nb) < h - 1e-6 or i in (0, nx - 1) or k in (0, nz - 1)
        ys = [y0]
        if edge:
            while ys[-1] < h - 0.12:
                ys.append(min(h, ys[-1] + rng.choice(layers)))
            if h - ys[-2] < 0.12 and len(ys) > 2:
                ys.pop(-2)
            ys[-1] = h
        else:
            ys.append(h)
        for L in range(len(ys) - 1):
            ja = [rng.choice(jit) * P for _ in range(4)]
            bx0 = xs[i] - (ja[0] if i == 0 or H.get((i - 1, k), y0) < ys[L + 1] else 0)
            bx1 = xs[i + 1] + (ja[1] if i == nx - 1 or H.get((i + 1, k), y0) < ys[L + 1] else 0)
            bz0 = zs[k] - (ja[2] if k == 0 or H.get((i, k - 1), y0) < ys[L + 1] else 0)
            bz1 = zs[k + 1] + (ja[3] if k == nz - 1 or H.get((i, k + 1), y0) < ys[L + 1] else 0)
            top = L == len(ys) - 2
            tm = top_mat(rng) if callable(top_mat) else top_mat
            spec = {"all": (tm if top else mat)}
            b = m.box(bone, m.uniq("%s_%d_%d_%d" % (name, i, k, L)), bx0, ys[L], bz0, bx1, ys[L + 1], bz1, spec)
            if face_mat:
                for key in KEYS:
                    fm = face_mat(b, key)
                    if fm:
                        b.faces[key] = m._spec(fm)
            boxes.append(b)
            if top:
                tops.append(b)
    return boxes, tops


def arc_stones(m, bone, name, cx, cy, Ro, Roy, Ri, Riy, z0, z1, rng, h=0.25, piece=0.6, mat="rock", gap_top=None,
               jz=(0, 1, 2), jtop=(0, 0, 1)):
    """Arc en assises fines dont les bords suivent deux ellipses (exterieure Ro x Roy, intrados Ri x Riy), centre
    (cx, cy) ; renvoie les boites."""
    y, c = cy, 0
    arc = []
    while y < cy + Roy - 0.06:
        hh = min(h, cy + Roy - y)
        ym = min(y + hh / 2 - cy, Roy * 0.999)
        xo = Ro * math.sqrt(max(0.0, 1 - (ym / Roy) ** 2))
        xi = Ri * math.sqrt(max(0.0, 1 - ((y - cy) / Riy) ** 2)) if y - cy < Riy else 0.0
        spans = [(-xo, -xi), (xi, xo)] if xi > 0.22 else [(-xo, xo)]
        for si, (x0, x1) in enumerate(spans):
            n = max(1, int(round((x1 - x0) / piece)))
            cuts = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
            for k in range(n):
                jz0 = rng.choice(jz) * P
                jz1 = rng.choice(jz) * P
                top = y + hh + rng.choice(jtop) * P
                mm = "rock_moss" if (c >= 3 and rng.random() < 0.5) else mat
                arc.append(m.box(bone, m.uniq("%s_%d_%d_%d" % (name, c, si, k)), cx + cuts[k], y, z0 - jz0, cx + cuts[k + 1],
                                 top, z1 + jz1, mm))
        y += hh
        c += 1
    return arc


# ---------------------------------------------------------------- lumiere cuite (reflets colores sur la pierre)
def _light(P_, n, sources):
    f = np.zeros(len(P_))
    col = np.zeros((len(P_), 3))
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
        g = src.get("k", 1.0) * np.clip(1 - d / src["r"], 0, 1) ** 1.5 * face
        f += g
        col += g[:, None] * np.array(src.get("c", V["flame"]), float)[None, :]
    colr = col / np.maximum(f, 1e-6)[:, None]
    return np.clip(f, 0, 1), colr


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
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


def bake(m, sources, threshold=0.05, verbose=True):
    """Faux eclairage cuit : chaque face (pierre, non lumineuse, non tournee, hors plans et detail) que les sources
    eclairent recoit sa propre pastille dans la zone de la decoration = son materiau + reflet de la couleur de la source."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.rot is not None or b.plane is not None or b.name.startswith(("glow", "cut_")) or \
                "detail" in [x.name for x in _chain(b.bone)]:
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] in ("@", "decal", "crop", "htile"):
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
            fm = float(_light(pts, n, sources)[0].max())
            if fm >= threshold:
                cands.append((fm, b, key, W, H, wu, hv))
    cands.sort(key=lambda c: (-c[0], -c[4]))
    placed = []
    x = y = rowh = 0
    keep, area = [], 0
    for c in cands:
        if area + c[3] * c[4] <= 0.85 * ZONE_W * ZONE_H:
            keep.append(c)
            area += c[3] * c[4]
    for fm, b, key, W, H, wu, hv in sorted(keep, key=lambda c: (-c[4], -c[3])):
        if x + W > ZONE_W:
            x, y, rowh = 0, y + rowh, 0
        if y + H > ZONE_H:
            continue
        placed.append((b, key, W, H, wu, hv, zx + x, zy + y))
        x += W
        rowh = max(rowh, H)
    arr = A.arr[VAR]
    for b, key, W, H, wu, hv, px, py in placed:
        mat, mode = m.face_region(b, key)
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
        base = A.base[VAR][Vv + tv, U + tu, :3].astype(float)
        k, s = fd._axis(key)
        n = np.zeros(3)
        n[k] = s
        f, colr = _light(pts, n, sources)
        f = (f ** 0.8)[:, None]
        col = base * (1 - 0.45 * f) + colr * (0.9 * f) * (0.35 + 0.65 * base / 255.0)
        arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
        arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed:
        b.faces[key] = ((px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed), len(cands)))
    return len(placed)


# ---------------------------------------------------------------- rendu
def quads(model, hide_detail=False):
    out = []
    for f in DA.faces_of(model):
        if hide_detail and "detail" in f["chain"]:
            continue
        out.append((f["corners"], f["uvs"], f["glow"], 0))
    return out


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30)):
    return DL.render(quads(model), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-32.0, pitch=24.0, dist=None, fov=26.0, cy=None):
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


def icon_png(model, tex, path, yaw=-32.0, pitch=24.0):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (64 px) cadre sur la PIERRE (sans la vegetation, qui deborde un
    peu), fond transparent, reduit par moyenne des pixels couverts, contraste et saturation releves."""
    S = 64
    key = (255, 0, 255)
    solid = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    pts = np.vstack([f["corners"] for f in solid])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    rr = np.linalg.norm(hi - lo) / 2
    fov = 24.0
    dd = rr / math.tan(math.radians(fov / 2)) * 0.82
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + dd * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    im = np.asarray(render(model, tex, S, S, bg=key, eye=tuple(eye), target=tuple(c), fov=fov)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 6:
                cc = blk[cov].astype(float)
                col = cc[np.argsort(cc.sum(1))[len(cc) // 2]] * 0.5 + cc.mean(0) * 0.5   # mediane + moyenne : net
                g = col.mean()
                col = g + (col - g) * 1.35
                col = np.clip((col - 70) * 1.25 + 84, 0, 255)
                out[j, i, :3] = col.astype(np.uint8)
                out[j, i, 3] = 255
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


def hole_spots(model, tex):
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


def _sub_cubes(g, elements):
    out = []
    for c in g["children"]:
        if isinstance(c, dict):
            out.extend(_sub_cubes(c, elements))
        else:
            out.append(elements[c])
    return out


def audit(model, tex, required=(), verbose=True, max_cubes=400):
    """Rapport d'audit ; rep["defects"] doit valoir 0."""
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
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    # plans : epaisseur nulle <=> une seule face, sur l'axe nul, nom cut_*
    nplanes = 0
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float))
        drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
        zero = [k for k in range(3) if s[k] < 1e-6]
        if DA.is_cut(e["name"]):
            if len(zero) != 1:
                probs.append("decoupe non plane: %s" % e["name"])
                continue
            nplanes += 1
            ax = zero[0]
            allowed = {0: ("west", "east"), 1: ("up", "down"), 2: ("north", "south")}[ax]
            if len(drawn) != 1 or drawn[0] not in allowed:
                probs.append("plan a %d faces / mauvaise face: %s %s" % (len(drawn), e["name"], drawn))
        elif zero:
            probs.append("cube d'epaisseur nulle hors plan: %s" % e["name"])
        if not drawn:
            probs.append("cube sans face: %s" % e["name"])
    names = set()
    for g, parent in _bones(model):
        n = g["name"]
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or any(isinstance(c, dict) for c in g["children"]):
                probs.append("os fx non vide: " + n)
            if n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
        if n.startswith(("pulse_", "flicker_")):
            if not cubes:
                probs.append("os %s sans cube" % n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith(("wave_", "wavez_", "sway_")):
            sub = _sub_cubes(g, elements)
            if not sub:
                probs.append("os anime sans cube: " + n)
            else:
                ytop = max(max(e["from"][1], e["to"][1]) for e in sub) / 16
                if g["origin"][1] / 16 < ytop - P:
                    probs.append("pivot de %s sous le haut de ses cubes (%.2f < %.2f)" % (n, g["origin"][1] / 16, ytop))
        if n.startswith("only_"):
            probs.append("os only_* interdit en jungle: " + n)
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
    if np.any(hi - lo > 8.0):
        probs.append("trop grand")
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["planes"] = nplanes
    rep["defects"] = (len(rep["coplanar"]) + len(rep["alpha"]) + rep["alpha_texels"] + len(rep["holes"]) +
                      len(rep["thin"]) + len(probs))
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d" % (
            model["name"], len(rep["coplanar"]), len(rep["alpha"]), rep["alpha_texels"], len(rep["holes"]), len(rep["thin"])))
        for p in rep["coplanar"][:8]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for p in rep["alpha"][:6]:
            print("     alpha", p)
        for h in rep["holes"][:6]:
            print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (dont %d plans) contrat=%s" % (model["name"], rep["cubes"], nplanes, probs))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites : grossit de 1/32 (au plus deux fois chacune) les plus petites boites qui bordent
    un trou, puis le resolveur repasse."""
    A = m.atlas
    grown = {}
    for it in range(passes):
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        model = m.to_json(b"")
        spots = hole_spots(model, A.base[VAR])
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
            boxes = [bx for nm in sorted(near) for bx in byname.get(nm, ())]
            common = sorted([bx for bx in boxes if bx.rot is None and bx.plane is None and grown.get(id(bx), 0) < 2],
                            key=lambda bx: float(np.prod(bx.hi - bx.lo)))
            for bx in common[:3]:
                grow.add(id(bx))
        if verbose:
            print("  fix_holes passe %d: %d trous, %d boites grossies" % (it + 1, len(spots), len(grow)))
        if not grow:
            break
        for bx in list(m.boxes):
            if id(bx) in grow:
                bx.lo = bx.lo - P / 2
                bx.hi = bx.hi + P / 2
                if bx.lo[1] < 0:
                    bx.lo[1] = 0.0
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        m.resolve(verbose=False)
    return passes


# ---------------------------------------------------------------- planche de comparaison
def board(model, name, yaw=-32.0, pitch=24.0, label="", tag=""):
    A = atlas()
    tex = A.arr[VAR]
    ref = Image.open(os.path.join(REF_DIR, "jungle_%02d.png" % CELLS[name])).convert("RGB")
    H = 440
    rs = H / ref.height
    ref = ref.resize((int(ref.width * rs), H), Image.LANCZOS)
    W = 620
    cm = cam(model, yaw, pitch)
    e, tg = np.array(cm["eye"]), np.array(cm["target"])
    cm["eye"] = tuple(tg + (e - tg) * 0.84)
    main = render(model, tex, W, H, **cm)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    w2, h2 = 300, 260
    row = [("face ortho", render(model, tex, w2, h2, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
           ("profil droit", render(model, tex, w2, h2, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
           ("3/4 dos", render(model, tex, w2, h2, **cam(model, 150, 22))),
           ("dessus", render(model, tex, w2, h2, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]
    Wt = max(ref.width + W + 24, 4 * (w2 + 8) + 8)
    sh = Image.new("RGB", (Wt, H + h2 + 70), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + H + 8
    for k, (t, im) in enumerate(row):
        sh.paste(im, (8 + k * (w2 + 8), y + 16))
        dr.text((12 + k * (w2 + 8), y + 2), t, fill=(235, 225, 200))
    out = os.path.join(OUT, "jb_%s%s.png" % (name.replace("jungle_", ""), tag))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light, required=(), sources=(), yaw=-32.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", tag=""):
    m.resolve(verbose=verbose)
    if m.group_rot:
        m._cull()
        m.apply_groups()
        m.resolve(verbose=verbose)
    fix_holes(m)
    m._cull()
    for b in list(m.boxes):              # boites entierement cachees (plan noye dans la pierre...) : retirees
        if all(b.faces[k] is None or k in b.culled for k in KEYS):
            m.remove(b)
    A = m.atlas
    if sources:
        bake(m, list(sources))
    pngs = A.save(m.name if write else None)
    model = m.to_json(pngs[VAR])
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
    # etendue (place a liberer avant la pose, distance de rendu) : la pierre + au plus 0.5 bloc de vegetation
    spts = np.vstack([f["corners"] for f in faces if not DA.is_cut(f["el"])])
    slo, shi = spts.min(0), spts.max(0)
    lo = np.maximum(lo, slo - 0.5)
    hi = np.minimum(hi, shi + 0.5)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    if write:
        data = {"model": "models/entity/%s.bbmodel" % m.name,
                "texture": "textures/entity/%s.png" % ATLAS_NAME,
                "decor": None,
                "extent": [round(float(x), 3) for x in ext],
                "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                "light": int(max(0, min(15, light))),
                "group": GROUP}
        p = os.path.join(ASSETS, "jungle/%s.json" % m.name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(data, f, indent=1)
        icon_png(model, A.arr[VAR], os.path.join(ASSETS, "textures/item/%s.png" % m.name),
                 yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch)
    print("%s: %d cubes, etendue %s, %d colliders, light %d" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr[VAR], required, verbose=True)
    rep["extent"] = ext
    board(model, m.name, yaw=yaw, pitch=pitch, tag=tag,
          label=label or ("audit: %d defaut(s), %d cubes (%d plans)" % (rep["defects"], rep["cubes"], rep["planes"])))
    return model, rep


GENERATORS = ("statue_moussue", "arche_ruinee", "colonne_brisee", "autel_sacrificiel", "disque_ancien", "statue_serpent",
              "arche_naturelle")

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
    print("GROUPE B (jungle) : DEFAUTS TOTAUX = %d" % total)
