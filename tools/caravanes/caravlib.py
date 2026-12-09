"""Bibliotheque des CARAVANES DE VOYAGE (1.42.0, equipe C) : caravanes 1 a 5 -- royale, guerrier, druide, arcanique,
ingenieur (generateurs tools/caravanes/generate_caravane_<id>.py ; les cinq : python3 tools/caravanes/caravlib.py all).

Copie adaptee de la chaine des tentes de guerre 1.41 (tools/bataille/batlib_p.py : Painter, boites alignees dans le
monde ou dans un repere tourne, resolveur des faces paralleles, export .bbmodel, audit a zero defaut, rendus) avec :
  * un ATLAS PAR CARAVANE (textures/entity/caravane_<id>.png, 512 x 512) peint avec la palette du theme (bois noble,
    panneaux peints, ferrures dorees ou laiton, toile beige ou toit de metal rivete, tissus, banniere au symbole) ;
  * les primitives des caravanes : roues a rayons (jante en troncons cercles de fer, moyeu octogonal), essieux,
    ressorts a lames, sellette, brancards, toit arrondi en lattes tournees, arc du fronton, lanternes suspendues,
    banniere, rideaux, ourlets festonnes, coffres, malles, rouleaux, tonneaux, marches, banquettes ;
  * le contrat d'animation du brief 1.42 (section 6) : os roue_av_g / roue_av_d / roue_ar_g / roue_ar_d (pivot =
    moyeu, axe X), train_avant (pivot = cheville ouvriere), caisse (tout ce qui est suspendu), brancards (pivot =
    point d'attelage), lanterne_* (pivot = crochet), tissu_* / rideau_* (pivot = bord fixe ; 1.44.0 : plus de
    banniere_*), bagage_*,
    engrenage_x_* / _y_ / _z_, piston_*, cristal_* (elements glow*), cheminee (pivot = sommet, emetteur) ;
  * le descripteur caravanes/caravane_<id>.json (places, attelage, brancards, cheval, rênes, roues, collisions,
    dimensions avec le cheval, foyer camera, ancres sonores, lumieres, particules, profil sonore, theme).

REPERE (contrat du brief) : blocs, origine au sol sous le centre de la caisse, y vers le haut, +z = AVANT de la caravane
(Blockbench nord), +x = gauche de la caravane (= droite vue de face ; le flanc +x est celui que montrent les images de
reference). Export Blockbench : x_bb = -16 x, y_bb = 16 y, z_bb = -16 z (comme BbModel.java).

AUDIT (zero defaut) : paires de faces paralleles qui se recouvrent a moins de 1/64 de bloc, cubes plus fins que 1/64
qui ne sont pas des plans a une face, faces pleines sur des texels transparents, texels alpha hors {0, 255}, trous
parasites (rendus de couverture a 64 px par bloc depuis six directions), rien sous le sol, UV dans l'atlas, os du
contrat presents avec les bons pivots, <= 900 cubes.
"""
import base64
import json
import math
import os
import random
import re
import sys
import uuid as _uuid
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
OUT = os.path.join(SCRATCH, "out145")
REF = os.path.join(SCRATCH, "ref142")
IDS = ("royale", "guerrier", "druide", "arcanique", "ingenieur")
TEX = 1024
T = 64
PPB = 16
TK = 2                  # facteur de resolution de l'atlas : 32 px par bloc de construction (25.6 px / bloc final)
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
SAFE_GAP = MIN_GAP * 1.06
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
UVAX = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
        "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# os animes du contrat (section 6 du brief) ; le prefixe suffit pour les familles *
ANIM_EXACT = ("roue_av_g", "roue_av_d", "roue_ar_g", "roue_ar_d", "train_avant", "caisse", "brancards", "cheminee")
ANIM_PREFIX = ("lanterne_", "banniere_", "tissu_", "rideau_", "bagage_", "engrenage_x_", "engrenage_y_",
               "engrenage_z_", "piston_", "cristal_", "aube_", "porte")


def is_anim(name):
    return name in ANIM_EXACT or name.startswith(ANIM_PREFIX)


# 1.45.0 : groupe INTERIEUR (enfant de caisse, pivot neutre) : tout ce qui ne se voit que de l'interieur ; le moteur
# ne le dessine pas camera dehors et porte fermee. Ses elements (sauf glow* et cut_*) sont exportes "lit_*" : eclaires
# par la lanterne interieure. Une face exterieure n'est jamais retiree parce qu'un element interieur la cache.
INTERIOR = "interieur"
# 1.45.0 : modele de NIVEAU DE DETAIL (caravane_<id>_lod.bbmodel) : primitives simplifiees quand LOD est vrai
LOD = False


def in_interior(bone):
    b = bone
    while b is not None:
        if b.name == INTERIOR:
            return True
        b = b.parent
    return False


# ---------------------------------------------------------------- palette neutre
_PAL = dict(
    iron="4e4a46", iron_l="7c766e", iron_d="26221f", rust="8a5226", rust_l="b06a30",
    gold="d8a83a", gold_l="f6d878", gold_d="8a5c18", gold_dd="5a3a0e",
    brass="b8802e", brass_l="e0aa52", brass_d="6e4616",
    copper="b0683a", copper_l="dc9864", copper_d="6a3418",
    leather="6a4022", leather_l="8e5a32", leather_d="3a220e",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    steel="aeb2b6", steel_l="e6eaec", steel_d="62666a",
    linen="ddd2b8", linen_l="f2ead6", linen_d="a8987a",
    dirt="5a4230", dirt_d="33251a", soot="2a2624", soot_l="4a4440",
    g="ffc860", gl="fff0b8", gd="e0802a", gw="fffbe8",
    shadow="1e1610",
)
V = {k: rgb(c) for k, c in _PAL.items()}

# ---------------------------------------------------------------- les cinq themes
_THEMES = {
    "royale": dict(
        wood=("94602c", "bc8440", "50300f"), dwood=("6a4220", "8e5c30", "33200c"),
        paint=("24427e", "3a62aa", "142650", "0a1430"), trim="gold",
        canvas=("dec597", "f5e3b6", "a68155"), canvas2=None,
        curtain=("9a9254", "bab070", "5e5830"), cloth=("2a4c8e", "4068b0", "16285a"),
        roll=("c8a878", "e2c898", "8c6c44"),
        banner=("22408a", "3458a8", "13224e"), emb=("e2b040", "fbe08a", "8a5c18"), emblem="lion",
        glow=("fff0b8", "ffc860", "e0802a"), win=("fff2c0", "ffc868", "c87a2a"),
        rug=("8e1e22", "b83a30", "4e0c10"), upper="damas", moss=False, metal=False,
        sag=((1.2, 1.0), (0.0, 1.0), (-1.15, 1.0), (0.62, 0.5), (-0.6, 0.5))),
    "guerrier": dict(
        wood=("8a5228", "b2743c", "4a2a10"), dwood=("5e381c", "80502a", "2e1a0a"),
        paint=("7e2218", "a8362a", "4e120c", "2a0806"), trim="gold",
        canvas=("dec597", "f5e3b6", "a68155"), canvas2=None,
        curtain=("8e2018", "b4342a", "520e0a"), cloth=("8e2018", "b4342a", "520e0a"),
        roll=("a0302a", "c4483a", "5e1610"),
        banner=("8e1c1c", "b02c28", "520c0c"), emb=("e8e4dc", "fffaf0", "8e8a84"), emblem="epees",
        glow=("fff0b8", "ffc860", "e0802a"), win=("fff2c0", "ffc868", "c87a2a"),
        rug=("3e2a1e", "5c4230", "1e140c"), upper="rayures", moss=False, metal=False,
        sag=((1.2, 1.0), (0.0, 1.0), (-1.15, 1.0), (0.62, 0.5), (-0.6, 0.5))),
    "druide": dict(
        wood=("a2763e", "c89a5c", "5c3e1c"), dwood=("74522a", "98703c", "3c2810"),
        paint=("4a6a2a", "6a8e3c", "2c4216", "16240a"), trim="brass",
        canvas=("dcc496", "f3e1b4", "a48054"), canvas2=None,
        curtain=("4e7a2a", "6e9c3c", "2c4a14"), cloth=("4e7a2a", "6e9c3c", "2c4a14"),
        roll=("e4dcc6", "f6f0e0", "aea486"),
        banner=("3a5a26", "4e7434", "1e3212"), emb=("ece4c8", "fffaee", "a49c80"), emblem="arbre",
        glow=("fff0b8", "ffc860", "e0802a"), win=("fff2c0", "ffc868", "c87a2a"),
        rug=("6e7a3a", "929e56", "3c461c"), upper="feuilles", moss=True, moss_k=2.2, metal=False,
        sag=((1.2, 1.0), (0.0, 1.0), (-1.15, 1.0), (0.62, 0.5), (-0.6, 0.5))),
    "arcanique": dict(
        wood=("7a4c28", "a06a3a", "40240c"), dwood=("54341a", "74502a", "2a180a"),
        paint=("56287e", "7840aa", "321450", "1a0a2c"), trim="gold",
        canvas=("dcc598", "f3e2b6", "a48156"), canvas2=("5e2a8a", "7e44b0", "36165a"),
        curtain=("8a8a58", "aaa874", "54522e"), cloth=("6a2e9a", "8c4cc4", "3c1660"),
        roll=("6a2e9a", "8c4cc4", "3c1660"),
        banner=("5a2888", "7438a8", "331454"), emb=("f0a090", "ffd0b8", "a85a50"), emblem="roue",
        glow=("f8e0ff", "d088ff", "8a3ad8"), win=("fff2c0", "ffc868", "c87a2a"),
        rug=("34184e", "52287a", "1a0a2a"), upper="etoiles", moss=False, metal=False),
    "ingenieur": dict(
        wood=("80542c", "a6743e", "44280e"), dwood=("5a3a1e", "7c542c", "2c1c0a"),
        paint=("5e4632", "7c5e42", "3a2a1c", "1e160e"), trim="brass",
        canvas=("6a625a", "8e867c", "403a34"), canvas2=None,
        curtain=("8a5a30", "aa7a44", "52341a"), cloth=("7a3e22", "9c5630", "4a2410"),
        roll=("b06a3a", "dc9864", "6a3418"),
        banner=("7a3620", "9a4a2c", "4a1e10"), emb=("e8aa3c", "fcd878", "8a5c18"), emblem="engrenage",
        glow=("fff0b8", "ffb848", "e0702a"), win=("fff0b8", "ffb848", "c8702a"),
        rug=("4a3a2c", "6a5440", "261c14"), upper="toles", moss=False, metal=True),
}
TH = {}
THEME = None


def set_theme(tid):
    """Palette du theme tid (dans TH) : triplets (base, clair, sombre) convertis en RGB."""
    global THEME
    THEME = tid
    src = _THEMES[tid]
    TH.clear()
    for k, v in src.items():
        if isinstance(v, tuple) and v and isinstance(v[0], str):
            TH[k] = tuple(rgb(c) for c in v)
        else:
            TH[k] = v
    t = TH["trim"]
    TH["tr"] = (V[t], V[t + "_l"], V[t + "_d"])
    return TH


set_theme("royale")


# ---------------------------------------------------------------- peintres
class Painter(fd.Painter):
    def clear(self, i, j, c=None):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            c = c or V["dirt_d"]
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


def _grime(p, n, col=None, top=False, bottom=False):
    """Taches de salete / usure (mélange vers col)."""
    rng = p.rng
    col = col or V["dirt_d"]
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top:
            j = rng.randrange(max(1, p.h // 4))
        if bottom:
            j = p.h - 1 - rng.randrange(max(1, p.h // 4))
        r = rng.randint(1, 2)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.6:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    p.put(ii, jj, p.jit(mix(p.get(ii, jj), col, 0.35), 4))


def _moss(p, n):
    n = int(n * TH.get("moss_k", 1.0))
    """Mousse verte en coussinets (theme druide) : touffes irregulieres plus claires au sommet."""
    rng = p.rng
    mo, ml, md = rgb("5e7e2a"), rgb("8aaa3e"), rgb("34501a")
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.uniform(1.5, 3.6)
        for di in range(-4, 5):
            for dj in range(-4, 5):
                d = math.hypot(di, dj * 1.3)
                if d <= r and rng.random() < 0.85 - 0.12 * d:
                    c = ml if dj < -r * 0.3 else (md if dj > r * 0.5 else mo)
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 8))


def _boards(p, base, light, dark, horizontal=True, bh=(4, 5), knots=True, nails=False, chips=None):
    """Planches : lames de 4-5 px, joint sombre, arete claire, veines, noeuds, abouts ; chips = (couleur du bois) :
    peinture ecaillee qui laisse voir le bois."""
    rng = p.rng
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)

    def put(i, j, c):
        if horizontal:
            p.put(i, j, c)
        else:
            p.put(j, i, c)

    def get(i, j):
        return p.get(i % p.w, j % p.h) if horizontal else p.get(j % p.w, i % p.h)
    rows, joints = [], []
    j = 0
    while j < H:
        h = min(rng.choice(bh), H - j)
        if H - j - h < 3:
            h = H - j
        tone = p.jit(base, 9)
        rows.append((j, h, tone))
        ph = rng.uniform(0, 6.3)
        for dj in range(h):
            for i in range(W):
                if dj == h - 1:
                    c = dark
                elif dj == 0:
                    c = mix(tone, light, 0.45)
                else:
                    k = 1.0 + 0.06 * math.sin(i * 0.33 + ph + dj * 1.7)
                    c = shade(tone, k)
                put(i, j + dj, p.jit(c, 3))
        for _ in range(rng.randint(2, 4)):
            i0, L = rng.randrange(W), rng.randint(4, 14)
            dj = rng.randint(1, max(1, h - 2))
            for d in range(L):
                put((i0 + d) % W, j + dj, mix(tone, dark, 0.4))
        for _ in range(rng.randint(0, 2)):
            x = rng.randrange(W)
            joints.append((x, j, h))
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
                put(x + 1, j + 1, V["iron_l"])
        if chips is not None:
            for _ in range(rng.randint(1, 3)):
                i0, dj = rng.randrange(W), rng.randint(0, max(0, h - 2))
                L = rng.randint(1, 4)
                for d in range(L):
                    put((i0 + d) % W, j + dj, p.jit(chips, 6))
        j += h
    # 1.45.0 : details ajoutes apres coup, avec un generateur a part (le dessin des lames ne change pas) : occlusion
    # peinte au-dessus de chaque joint, usure claire de l'arete, clous de part et d'autre des abouts, noeuds cernes
    r2 = random.Random(W * 7919 + H * 104729 + base[0] * 31 + base[1] * 7 + base[2])
    for (j0, h, tone) in rows:
        if h >= 4:
            for i in range(W):
                c = get(i, j0 + h - 2)
                put(i, j0 + h - 2, shade(c, 0.9))
        for _ in range(W // 12):
            i0 = r2.randrange(W)
            for d in range(r2.randint(1, 3)):
                put((i0 + d) % W, j0, mix(get(i0 + d, j0), light, 0.45))
        if knots and h >= 4 and r2.random() < 0.4:
            i0, jc = r2.randrange(2, W - 3), j0 + 1 + (h - 3) // 2
            for di in (-2, -1, 0, 1, 2):
                for dj in (0, 1):
                    q = abs(di) + (0.5 if dj else 0)
                    if q <= 2:
                        put(i0 + di, jc + dj, mix(get(i0 + di, jc + dj), dark, 0.75 if q < 1 else 0.35))
            put(i0, jc - 1, mix(get(i0, jc - 1), dark, 0.25))
            if jc + 2 < j0 + h - 1:
                put(i0, jc + 2, mix(get(i0, jc + 2), light, 0.3))
    if chips is None:
        for (x, j0, h) in joints:
            if h >= 4:
                for xx, jj in ((x - 2, j0 + 1), (x + 2, j0 + h - 3)):
                    put(xx % W, jj, V["iron_d"])
                    put((xx + 1) % W, jj, mix(V["iron_l"], light, 0.4))


def _grain(p, base, light, dark, horizontal):
    """Bois de poutre : fibres continues, fentes, noeuds."""
    rng = p.rng
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)
    rows = [rng.uniform(-1, 1) for _ in range(H)]
    for j in range(H):
        for i in range(W):
            k = 1.0 + 0.08 * rows[j] + 0.05 * math.sin(i * 0.21 + j * 0.9)
            c = shade(base, k)
            if j % 4 == 3 and (i + j * 5) % 11 < 7:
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


def p_planks(p):
    b, l, d = TH["wood"]
    _boards(p, b, l, d, True)
    _grime(p, 2)
    if TH["moss"]:
        _moss(p, 7)


def p_planks_v(p):
    b, l, d = TH["wood"]
    _boards(p, b, l, d, False)
    _grime(p, 2)
    if TH["moss"]:
        _moss(p, 7)
    _wear_v(p, 0.8)                     # 1.48.0 : poussiere en bas des parois, ombre de l'avant-toit


def p_dplanks(p):
    b, l, d = TH["dwood"]
    _boards(p, b, l, d, True, nails=True)
    _grime(p, 4)
    if TH["moss"]:
        _moss(p, 5)


def p_beam_h(p):
    b, l, d = TH["wood"]
    _grain(p, b, l, d, True)
    if TH["moss"]:
        _moss(p, 5)


def p_beam_v(p):
    b, l, d = TH["wood"]
    _grain(p, b, l, d, False)
    if TH["moss"]:
        _moss(p, 5)
    _wear_v(p, 0.8)                     # 1.48.0


def p_dbeam_h(p):
    b, l, d = TH["dwood"]
    _grain(p, b, l, d, True)
    _grime(p, 4)


def p_dbeam_v(p):
    b, l, d = TH["dwood"]
    _grain(p, b, l, d, False)
    _grime(p, 4)
    _wear_v(p, 1.0, eave=False)         # 1.48.0


def p_paint_v(p):
    """Panneau peint de la couleur du theme : lames verticales, peinture ecaillee (bois visible), coulures sombres en
    bas, petits clous dores."""
    b, l, d, dd = TH["paint"]
    _boards(p, b, l, d, False, bh=(5, 6), knots=False, chips=TH["wood"][0])
    rng = p.rng
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for k in range(rng.randint(2, 6)):
            p.put(i, (j + k) % p.h, p.jit(mix(p.get(i, (j + k) % p.h), dd, 0.35), 3))
    tr = TH["tr"]
    for i in range(2, p.w, 12):
        for j in range(5, p.h, 16):
            p.put(i, j, tr[1])
            p.put(i, j + 1, tr[2])
    if TH["moss"]:
        _moss(p, 6)
    _wear_v(p, 0.9)                     # 1.48.0


def p_panel(p):
    """Panneau encadre (image etiree sur un caisson) : cadre de bois sculpte (biseau clair en haut / a gauche,
    sombre en bas / a droite), filet dore interieur, clous dores aux coins et au milieu des cotes, champ de la
    couleur du theme en lames verticales ombrees, losange dore au centre."""
    w, h = p.w, p.h
    b, l, d, dd = TH["paint"]
    wb, wl, wd = TH["wood"]
    tr = TH["tr"]
    fr = 2 if min(w, h) < 16 else 3
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            if e < fr:                                   # cadre sculpte
                if e == 0:
                    c = shade(wd, 0.8)
                elif i - j < w - h and (j <= e or i <= e) and not (j >= h - 1 - e or i >= w - 1 - e):
                    c = wl
                elif j >= h - 1 - e or i >= w - 1 - e:
                    c = wd
                else:
                    c = wb
            elif e == fr:                                # filet dore
                c = tr[1] if (i + j) % 3 == 0 else tr[0]
            elif e == fr + 1:                            # ombre portee du cadre dans le champ
                c = dd if (j == fr + 1 or i == fr + 1) else d
            else:                                        # champ : lames verticales
                c = mix(b, l, 0.25 + 0.25 * math.sin(i * 0.9))
                if (i - fr) % 5 == 0:
                    c = mix(c, d, 0.6)
                if j > h - fr - 4:
                    c = mix(c, dd, 0.25)
            p.put(i, j, p.jit(c, 3))
    studs = [(fr // 2 + 0, fr // 2 + 0), (w - 1 - fr // 2, fr // 2), (fr // 2, h - 1 - fr // 2),
             (w - 1 - fr // 2, h - 1 - fr // 2), (w // 2, fr // 2), (w // 2, h - 1 - fr // 2)]
    if h >= 16:
        studs += [(fr // 2, h // 2), (w - 1 - fr // 2, h // 2)]
    for i, j in studs:
        p.put(i, j, tr[1])
        if i + 1 < w:
            p.put(i + 1, j, tr[0])
        if j + 1 < h:
            p.put(i, j + 1, tr[2])
    if h >= 16:                                          # losange central
        ci, cj, R = w // 2, h // 2, max(2, min(w, h) // 8)
        for j in range(-R, R + 1):
            for i in range(-R, R + 1):
                if abs(i) + abs(j) <= R:
                    c = tr[1] if abs(i) + abs(j) < R - 1 else (tr[0] if j < 0 else tr[2])
                    p.put(ci + i, cj + j, c)
    # 1.48.0 : ornement du theme sur le champ, salissure au pied des panneaux bas
    x0, y0, x1, y1 = fr + 2, fr + 2, w - fr - 2, h - fr - 2
    if h >= 16:
        if THEME == "royale":
            _filigree(p, x0, y0, x1, y1, tr)
        elif THEME == "druide":
            _runes_panel(p, x0, y0, x1, y1, mix(b, wl, 0.6), shade(dd, 0.9))
        elif THEME == "guerrier":
            _iron_cross(p, x0, y0, x1, y1)
        elif THEME == "ingenieur":
            _plate(p, x0, y0, x1, y1, tr)
        elif THEME == "arcanique":
            for (i, j) in ((x0 + 2, y0 + 3), (x1 - 3, y0 + 5), (x0 + 4, y1 - 4), (x1 - 4, y1 - 3)):
                for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    p.put(i + di, j + dj, tr[1] if (di, dj) == (0, 0) else tr[0])
    else:
        if THEME == "royale":
            for i in range(x0 + 1, x1 - 1, 3):
                p.put(i, (y0 + y1) // 2, tr[1])
        elif THEME == "guerrier":
            for i in range(x0, x1):
                p.put(i, (y0 + y1) // 2, V["iron"])
                if i % 4 == 1:
                    p.put(i, (y0 + y1) // 2, mix(V["iron_l"], V["steel_l"], 0.4))
        for j in range(h - fr - 2, h):
            for i in range(w):
                p.put(i, j, mix(p.get(i, j), V["dirt"], 0.12 + 0.05 * (j - (h - fr - 2))))
    if TH["moss"]:
        _moss(p, 3)


def p_paint_h(p):
    b, l, d, dd = TH["paint"]
    _boards(p, b, l, d, True, bh=(5, 6), knots=False, chips=TH["wood"][0])
    _grime(p, 3)
    if TH["moss"]:
        _moss(p, 6)


def p_end(p):
    b, l, d = TH["wood"]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = mix(l, b, min(1, r))
            if int(r * 5) % 2:
                c = shade(c, 0.88)
            if i in (0, w - 1) or j in (0, h - 1):
                c = d
            p.put(i, j, p.jit(c, 4))


def p_iron(p):
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 3)):
            p.put(i, j + d, p.jit(V["rust"] if d else V["rust_l"], 8))
    for i in range(3, p.w, 8):
        for j in range(3 + 4 * ((i // 8) % 2), p.h, 8):
            p.put(i, j, mix(V["iron_l"], V["steel_l"], 0.3))   # 1.45.0 : rivet (tete eclairee, ombre douce)
            p.put(i + 1, j, V["iron_l"])
            p.put(i, j + 1, V["iron_l"])
            p.put(i + 1, j + 1, mix(V["iron"], V["iron_d"], 0.4))


def p_trim(p):
    """Ferrure du theme (or ou laiton) : metal martele, reflets, rivets sombres."""
    b, l, d = TH["tr"]
    p.cells(b, l, d, 2, 2, 8, 0.45, 0.3)
    for i in range(3, p.w, 8):
        for j in range(3, p.h, 8):
            p.put(i, j, d)
            p.put(i - 1, j - 1, l)


def p_gold(p):
    p.cells(V["gold"], V["gold_l"], V["gold_d"], 2, 2, 8, 0.45, 0.3)


def p_brass(p):
    p.cells(V["brass"], V["brass_l"], V["brass_d"], 2, 2, 8, 0.45, 0.3)


def p_copper(p):
    """Cuivre : bandes de martelage horizontales, vert-de-gris par endroits."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            k = (j % 6)
            c = V["copper_l"] if k == 0 else (V["copper_d"] if k == 5 else V["copper"])
            p.put(i, j, p.jit(c, 7))
    for _ in range(8):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 3)):
            p.put(i + d, j, p.jit(rgb("5e9a7a"), 8))


def p_leather(p):
    for j in range(p.h):
        for i in range(p.w):
            k = j % 8
            c = V["leather"] if 2 <= k <= 5 else (V["leather_l"] if k == 1 else V["leather_d"])
            if (i * 3 + j) % 11 == 0:
                c = mix(c, V["leather_d"], 0.4)
            p.put(i, j, p.jit(c, 5))
    for i in range(0, p.w, 3):
        p.put(i, 0, V["leather_l"])


def p_strap(p):
    """Sangle de cuir du toit (image etiree le long de la sangle) : cuir, coutures claires, boucle du theme."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["leather"]
            if j in (0, h - 1):
                c = V["leather_d"]
            elif j == 1:
                c = V["leather_l"]
            if i % 4 == 0 and j in (1, h - 2):
                c = V["linen_d"]
            p.put(i, j, p.jit(c, 5))
    tr = TH["tr"]
    for bi in (w // 5, w - w // 5 - 3):
        for j in range(h):
            for i in range(bi, bi + 3):
                edge = j in (0, h - 1) or i in (bi, bi + 2)
                p.put(i, j, tr[0] if edge else V["leather_d"])
        p.put(bi + 1, h // 2, tr[1])


def p_rope_h(p):
    for j in range(p.h):
        for i in range(p.w):
            c = (V["rope_l"], V["rope"], V["rope"], V["rope_d"])[(i + j) % 4]
            p.put(i, j, p.jit(c, 5))


def _cloth(p, base, light, dark, stripes=0, s2=None):
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            f = math.sin(i * 0.45) * 0.5 + 0.5
            c = mix(base, light, 0.4 * f)
            if f < 0.15:
                c = mix(base, dark, 0.4)
            if stripes and s2 is not None and (j // stripes) % 3 == 2:
                c = mix(s2, c, 0.25)
            if (i + j) % 2 == 0:
                c = shade(c, 0.96)
            p.put(i, j, p.jit(c, 3))
    for _ in range(6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for di in range(-2, 3):
            for dj in range(-1, 2):
                if rng.random() < 0.5:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(mix(dark, V["dirt"], 0.3), 4))


def p_cloth(p):
    _cloth(p, *TH["cloth"])


def p_roll(p):
    """Couverture roulee (rouleau de couchage) : laine du theme, bandes, plis."""
    b, l, d = TH["roll"]
    _cloth(p, b, l, d, stripes=4, s2=d)


def p_roll_end(p):
    """Bout d'un rouleau : spirale de couches."""
    b, l, d = TH["roll"]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5 - w / 2, j + 0.5 - h / 2
            r = math.hypot(x, y) / (w / 2)
            a = math.atan2(y, x)
            s = (r * 4.0 + a / (2 * math.pi)) % 1.0
            c = l if s < 0.45 else (b if s < 0.8 else d)
            if r > 0.92:
                c = d
            p.put(i, j, p.jit(c, 4))


def p_cushion(p):
    """Coussin capitonne : tissu du theme, boutons en losange."""
    b, l, d = TH["cloth"]
    for j in range(p.h):
        for i in range(p.w):
            u, v = i % 8, j % 8
            dd = min(abs(u - 4) + abs(v - 4), 8)
            c = mix(l, b, dd / 6.0)
            if u == 0 and v == 0:
                c = TH["tr"][0]
            elif abs(u - v) == 0 or abs(u + v - 8) == 0:
                c = mix(c, d, 0.35)
            p.put(i, j, p.jit(c, 3))


def p_chest(p):
    """Bois de coffre (planches horizontales cloutees, plus sombre)."""
    b, l, d = TH["dwood"]
    _boards(p, mix(b, TH["wood"][0], 0.4), mix(l, TH["wood"][1], 0.4), d, True, (4, 4, 5), nails=True)
    _grime(p, 2)


def p_chest_paint(p):
    """Coffre peint de la couleur du theme."""
    b, l, d, dd = TH["paint"]
    _boards(p, b, l, d, True, (4, 5), knots=False, nails=True, chips=TH["dwood"][0])


def _canvas_px(p, base, light, dark, seed, inner=False, seams=20, wear=1.0, runes=False):
    """Toile epaisse : trame, grands plis doux, coutures transversales (v = le long de la caravane), salissures."""
    w, h = p.w, p.h
    cr = random.Random(seed)
    jj, ii = np.mgrid[0:h, 0:w].astype(float)
    fold = 0.2 * np.sin(ii * 0.05 + jj * 0.11 + cr.uniform(0, 6.28))
    for _ in range(6 + (w * h) // 1200):
        cu, cv = cr.uniform(-0.1 * w, 1.1 * w), cr.uniform(-0.1 * h, 1.1 * h)
        ru, rv = cr.uniform(0.15, 0.35) * w, cr.uniform(0.1, 0.3) * h
        fold += cr.uniform(-0.7, 0.7) * np.exp(-((ii - cu) / ru) ** 2 - ((jj - cv) / rv) ** 2)
    fold = np.clip(fold, -1, 1)
    k0 = cr.randrange(4, seams)
    seam_rows = set(range(k0, h, seams))
    for j in range(h):
        for i in range(w):
            fv = fold[j, i]
            c = mix(base, light, 0.65 * fv) if fv > 0 else mix(base, dark, -0.75 * fv)
            if (i + j) % 2 == 0:
                c = shade(c, 0.965)
            if j in seam_rows:
                c = mix(c, dark, 0.65)
                if i % 4 == 2:
                    c = mix(c, light, 0.45)             # 1.45.0 : points de couture
            elif (j - 1) in seam_rows and i % 3 == 1:
                c = mix(c, light, 0.3)
            elif (j + 1) in seam_rows:
                c = shade(c, 0.93)                      # 1.45.0 : ombre du recouvrement des les
            if inner:
                c = shade(mix(c, dark, 0.3), 0.82)
            p.put(i, j, p.jit(c, 3))
    rng = p.rng
    for _ in range(int(8 * wear)):
        i, j = rng.randrange(w), rng.randrange(h)
        r = rng.uniform(1.0, 2.8)
        for di in range(-3, 4):
            for dj in range(-3, 4):
                if math.hypot(di, dj) <= r and rng.random() < 0.6:
                    ii_, jj_ = (i + di) % w, (j + dj) % h
                    p.put(ii_, jj_, p.jit(mix(p.get(ii_, jj_), V["dirt"], 0.22), 3))
    if runes:
        tr = TH["emb"]
        for k in range(5):
            ci, cj = rng.randrange(4, w - 4), rng.randrange(4, h - 4)
            pattern = rng.choice(((0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-1, -2), (1, 2), (-2, 0), (2, 0)),)
            for (di, dj) in (pattern, (0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-1, -1), (1, 1), (1, -2), (-1, 2)):
                p.put(ci + di, cj + dj, tr[0] if (di + dj) % 2 else tr[1])


def p_canvas(p):
    _canvas_px(p, *TH["canvas"], seed=11)
    if TH.get("sag"):
        _sag(p, TH["canvas"][1], TH["canvas"][2], TH["sag"], 2.36, -2.28)        # 1.48.0
    if TH["moss"]:
        _moss(p, 9)


def p_canvas_in(p):
    _canvas_px(p, *TH["canvas"], seed=11, inner=True)


def p_canvas2(p):
    c = TH["canvas2"] or TH["canvas"]
    _canvas_px(p, *c, seed=23, runes=TH["canvas2"] is not None)
    if THEME == "arcanique":
        _stars(p, TH["emb"][0], TH["emb"][1])          # 1.48.0 : etoiles et constellations brodees


def p_canvas2_in(p):
    c = TH["canvas2"] or TH["canvas"]
    _canvas_px(p, *c, seed=23, inner=True)


def p_metal(p):
    """Toit de metal (ingenieur) : toles grises-brunes, rangs de rivets a chaque joint (16 px), coulures de rouille."""
    rng = p.rng
    b, l, d = TH["canvas"]
    for j in range(p.h):
        for i in range(p.w):
            pj, pi = j % 16, i % 20
            c = mix(b, l, 0.25) if pj < 2 else (mix(b, d, 0.35) if pj > 13 else b)
            c = shade(c, 1.0 + 0.05 * math.sin(i * 0.3 + (j // 16) * 1.7))
            if pi == 0:
                c = d
            elif pi == 1:
                c = mix(c, l, 0.4)
            p.put(i, j, p.jit(c, 4))
    # rivets : tete claire, ombre douce dessous (pas de trou noir une fois la texture etiree sur la voute)
    for j in range(2, p.h, 16):
        for i in range(3, p.w, 6):
            p.put(i, j, mix(V["iron_l"], l, 0.3))
            p.put(i, j + 1, mix(b, d, 0.45))
    for i in range(0, p.w, 20):
        for j in range(6, p.h, 6):
            p.put(i + 3, j, mix(V["iron_l"], l, 0.3))
            p.put(i + 3, j + 1, mix(b, d, 0.45))
    for _ in range(18):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for k in range(rng.randint(2, 7)):
            p.put(i, (j + k) % p.h, p.jit(mix(V["rust"], b, 0.3 * k / 7), 6))
    _specks(p, [V["rust_l"], V["copper"]], 14)


def p_metal_in(p):
    b, l, d = TH["canvas"]
    p.cells(shade(b, 0.7), shade(b, 0.85), shade(d, 0.7), 3, 3, 5, 0.3, 0.3)
    for j in range(0, p.h, 16):
        for i in range(p.w):
            p.put(i, j, shade(d, 0.7))


def p_soot(p):
    p.cells(V["soot"], V["soot_l"], rgb("161412"), 2, 2, 6, 0.3, 0.3)


def p_hem(p):
    """Ourlet festonne de la toile (decoupe) : bande pleine en haut (couture), festons arrondis irreguliers, bord
    effiloche sombre."""
    w, h = p.w, p.h
    b, l, d = TH["canvas"]
    g = random.Random(301)
    i = 0
    prof = [0] * w
    while i < w:
        sw = g.randint(5, 7)
        L = g.randint(h - 4, h)
        for k in range(sw):
            if i + k < w:
                t = (k + 0.5) / sw
                prof[i + k] = max(3, int(round(3 + (L - 3) * math.sin(math.pi * t) ** 0.5)))
        i += sw
    for i in range(w):
        for j in range(h):
            if j >= prof[i]:
                p.clear(i, j, d)
                continue
            c = b if j > 1 else l
            if j == 2:
                c = mix(b, d, 0.5)
            if j >= prof[i] - 1:
                c = d
            elif (i + j) % 2 == 0:
                c = shade(c, 0.96)
            p.put(i, j, p.jit(c, 3))


def p_hem_metal(p):
    """Bord de toit de metal (ingenieur) : larmier de tole rivetee, bords francs (aucune decoupe)."""
    w, h = p.w, p.h
    b, l, d = TH["canvas"]
    for j in range(h):
        for i in range(w):
            c = b if 1 < j < h - 2 else (l if j <= 1 else d)
            if i % 6 == 2 and j == h // 2:
                c = V["iron_l"]
            p.put(i, j, p.jit(c, 4))


def p_valance(p):
    """Lambrequin a festons (guerrier : tissu rouge drape entre les points d'accroche, galon dore) -- decoupe."""
    w, h = p.w, p.h
    b, l, d = TH["cloth"]
    tr = TH["tr"]
    per = 16
    for i in range(w):
        t = (i % per) / per
        bottom = 4 + (h - 5) * math.sin(math.pi * t) ** 0.7
        for j in range(h):
            if j > bottom:
                p.clear(i, j, d)
                continue
            f = math.sin(math.pi * t)
            c = mix(b, l, 0.35 * f) if j < bottom - 2 else d
            if j <= 1:
                c = tr[0] if j == 0 else tr[2]
            if abs(j - (bottom - 1)) < 0.6:
                c = tr[0]
            if (j + int(t * 8)) % 4 == 0 and 2 < j < bottom - 2:
                c = mix(c, d, 0.3)
            p.put(i, j, p.jit(c, 3))


def p_curtain(p):
    """Rideau retrousse (decoupe) : bord gauche droit, se resserre a l'embrasse (58 %), plis, ourlet du theme."""
    w, h = p.w, p.h
    b, l, d = TH["curtain"]
    tr = TH["tr"]
    tie = int(h * 0.6)
    for j in range(h):
        if j < tie:
            right = w - (w - w * 0.34) * ((j / tie) ** 1.3)
        else:
            right = w * 0.34 + w * 0.4 * ((j - tie) / max(1, h - tie)) ** 0.8
        for i in range(w):
            if i + 0.5 > right:
                p.clear(i, j, d)
                continue
            xs = i * (1.0 if j >= tie else (w / max(right, 1.0)))
            f = math.sin(xs * 1.3 + j * 0.05) * 0.5 + 0.5
            c = mix(b, l, 0.45 * f)
            if f < 0.18:
                c = mix(b, d, 0.45)
            if abs(j - tie) <= 1:
                c = tr[0] if j == tie else tr[2]
            if j >= h - 2:
                c = tr[2] if j == h - 1 else tr[0]
            p.put(i, j, p.jit(c, 4))


def p_door(p):
    """Porte de planches verticales : traverses, pentures du theme, anneau, petit judas."""
    w, h = p.w, p.h
    b, l, d = TH["wood"]
    for j in range(h):
        for i in range(w):
            k = i % 4
            c = mix(b, l, 0.35) if k == 0 else (d if k == 3 else shade(b, 1.0 + 0.05 * math.sin(j * 0.4 + i)))
            p.put(i, j, p.jit(c, 4))
    for jb in (4, h // 2, h - 6):
        for i in range(w):
            p.put(i, jb, mix(d, b, 0.3))
            p.put(i, jb + 1, d)
    tr = TH["tr"]
    for jb in (5, h - 5):
        for i in range(0, w // 2):
            p.put(i, jb - 1, tr[0])
            p.put(i, jb, tr[2])
        p.put(w // 2, jb - 1, tr[1])
    for jb in (4, h // 2, h - 6):                     # 1.45.0 : clous des traverses
        for i in range(2, w - 1, 4):
            p.put(i, jb, V["iron_l"])
            p.put(i, jb + 1, V["iron_d"])
    for j in (h - 3, h - 2):                          # pied de porte salit
        for i in range(w):
            p.put(i, j, mix(p.get(i, j), V["dirt_d"], 0.25 if j == h - 3 else 0.4))
    if THEME == "guerrier":                           # 1.48.0 : porte cloutee de fer
        for j in range(8, h - 7, 3):
            for i in range(2 + (j // 3) % 2 * 2, w - 1, 4):
                p.put(i, j, mix(V["iron_l"], V["steel_l"], 0.3))
                p.put(i, j + 1, V["iron_d"])
    p.put(w - 4, h // 2 + 2, V["iron_l"])
    p.put(w - 4, h // 2 + 3, V["iron_d"])
    p.put(w - 5, h // 2 + 3, V["iron"])
    p.put(w - 3, h // 2 + 3, V["iron"])
    for i in range(w):
        p.put(i, 0, d)
        p.put(i, h - 1, d)


def p_glow_window(p):
    """Fenetre eclairee (glow, 1.45.0 : vitrail au plomb) : lumiere chaude (centre clair), silhouettes d'une
    etagere et de flacons au fond, rideaux de la couleur du theme retenus par une embrasse, puis le vitrail devant :
    croisillon central de 2 px (dans l'axe des meneaux du modele complet : le niveau de detail, sans meneaux, garde
    la croisee), resille de losanges au plomb, cadre de plomb et reflets sur quelques losanges."""
    w, h = p.w, p.h
    gc, gm, ge = TH["win"]
    cb, cl, cd = TH["curtain"]
    tr = TH["tr"]
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.42) / (h / 2))
            c = mix(gc, gm, min(1, dd * 1.1))
            if dd > 0.9:
                c = mix(gm, ge, min(1, (dd - 0.9) * 3))
            p.put(i, j, p.jit(c, 3))
    ys = int(h * 0.64)                                 # etagere et flacons
    for i in range(5, w - 5):
        p.put(i, ys, shade(ge, 0.55))
        p.put(i, ys + 1, shade(ge, 0.75))
    for i0, hh in ((8, 4), (11, 3), (19, 5), (23, 3)):
        for di in (0, 1):
            for dj in range(1, hh + 1):
                p.put(i0 + di, ys - dj, shade(ge, 0.5 if dj < hh else 0.62))
    for side in (0, 1):                                # rideaux : plis verticaux, embrasse
        for j in range(h):
            cw = 6 if j < h * 0.5 else (4 if j < h * 0.58 else 5)
            for k in range(cw):
                i = k if side == 0 else w - 1 - k
                fold = 0.35 if k % 2 == 0 else 0.0
                c = mix(mix(cb, cl, fold), gm, 0.32)
                if k == cw - 1:
                    c = mix(c, cd, 0.35)
                p.put(i, j, p.jit(c, 3))
        jt = int(h * 0.53)
        for k in range(5):
            i = k if side == 0 else w - 1 - k
            p.put(i, jt, tr[1])
            p.put(i, jt + 1, tr[2])
    lead = mix(ge, (34, 22, 14), 0.78)
    lead_l = mix(ge, (34, 22, 14), 0.55)
    c0, c1 = w // 2 - 1, h // 2 - 1
    for j in range(h):
        for i in range(w):
            cross = i in (c0, c0 + 1) or j in (c1, c1 + 1)
            edge = i in (0, w - 1) or j in (0, h - 1)
            lattice = (i + j) % 8 == 3 or (i - j) % 8 == 3
            if cross or edge:
                p.put(i, j, lead)
            elif lattice:
                p.put(i, j, mix(p.get(i, j), lead_l, 0.8))
    for (i, j) in ((4, 3), (5, 3), (4, 4), (20, 4), (21, 4), (6, 20), (21, 19), (22, 19)):
        if 0 < i < w - 1 and 0 < j < h - 1 and p.get(i, j) != lead:
            p.put(i, j, mix(p.get(i, j), (255, 252, 236), 0.55))


def p_glow_lantern(p):
    """Vitre de lanterne allumee (couleur du theme) : verre teinte sur les bords, flamme / coeur au milieu."""
    w, h = p.w, p.h
    gc, gm, ge = TH["glow"]
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.6) / (h / 2))
            c = mix(mix(gm, ge, 0.3), mix(ge, (70, 30, 50), 0.4), min(1, d))
            p.put(i, j, p.jit(c, 3))
    cx = w / 2.0
    for j in range(h):
        t = (j - h * 0.3) / (h * 0.5)
        if 0 <= t <= 1:
            half = (w * 0.24) * math.sin(math.pi * min(1, t * 1.1)) ** 0.8
            for i in range(w):
                dx = abs(i + 0.5 - cx)
                if dx <= half:
                    q = dx / max(half, 0.1)
                    c = gc if q < 0.45 and t > 0.4 else (gm if q < 0.8 else ge)
                    p.put(i, j, c)
    for i in range(w):
        p.put(i, 0, mix(ge, (40, 20, 10), 0.6))
        p.put(i, h - 1, mix(ge, (40, 20, 10), 0.6))
    # 1.45.0 : suie au haut du verre, reflet en biais, barreaux de la cage
    for j in (1, 2):
        for i in range(w):
            p.put(i, j, mix(p.get(i, j), (52, 30, 18), 0.4 if j == 1 else 0.2))
    for k in range(4):
        i, j = 1 + k // 2, 3 + k
        if i < w and j < h - 1:
            p.put(i, j, mix(p.get(i, j), (255, 248, 226), 0.5))
    for i in (0, w - 1):
        for j in range(h):
            p.put(i, j, mix(ge, (30, 16, 8), 0.7))


def p_glow_crystal(p):
    """Cristal arcanique lumineux : facettes violettes, aretes claires, coeur blanc."""
    w, h = p.w, p.h
    c0, c1, c2 = rgb("f4dcff"), rgb("c47cff"), rgb("7a34c8")
    for j in range(h):
        for i in range(w):
            f = (i + j * 0.5) % 6
            c = c1 if f < 3 else mix(c1, c2, 0.5)
            if i == 0 or j == 0:
                c = c0
            if i == w - 1:
                c = c2
            if abs(i - w // 2) <= 1 and h * 0.2 < j < h * 0.8:
                c = mix(c, c0, 0.5)
            p.put(i, j, p.jit(c, 5))


def p_glow_vial(col):
    def paint(p):
        w, h = p.w, p.h
        base = rgb(col)
        for j in range(h):
            for i in range(w):
                c = mix(base, (255, 255, 255), 0.35) if j < h * 0.35 else base
                if i == 1 and j > 1:
                    c = mix(base, (255, 255, 255), 0.7)
                if i == w - 1:
                    c = shade(base, 0.7)
                p.put(i, j, p.jit(c, 4))
    return paint


def p_glass(p):
    """Verre de fiole (vide, epaule)."""
    for j in range(p.h):
        for i in range(p.w):
            c = rgb("cfe6e6") if i % 3 else rgb("eef8f8")
            p.put(i, j, p.jit(c, 4))


def p_cork(p):
    p.cells(rgb("a07848"), rgb("c49a64"), rgb("6a4c2a"), 1, 1, 8, 0.3, 0.3)


def p_candle(p):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(mix(rgb("f2e6c0"), rgb("c8b07a"), j / p.h), 4))


def p_glow_flame(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            t = j / max(1, h - 1)
            c = mix(V["gw"], V["g"], t) if abs(i + 0.5 - w / 2) < w * 0.3 else mix(V["g"], V["gd"], t)
            p.put(i, j, c)


def p_steel(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["steel_l"] if i == 0 else (V["steel_d"] if i == w - 1 else V["steel"])
            if w > 2 and i == w // 2 and 1 < j < h - 2:
                c = mix(V["steel"], V["steel_d"], 0.5)
            p.put(i, j, p.jit(c, 4))


def p_shadow(p):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(V["shadow"], 3))


def p_medallion(p):
    """Medaillon du fronton (or ou laiton) : disque bombe, anneau, symbole simplifie du theme au centre."""
    w, h = p.w, p.h
    b, l, d = TH["tr"]
    em = _emblem(TH["emblem"], 10)
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
            r = math.hypot(x, y)
            c = mix(l, b, min(1, r * 1.2)) if r < 0.75 else (d if r > 0.92 else b)
            if 0.75 <= r <= 0.82:
                c = l
            p.put(i, j, p.jit(c, 3))
    o = (w - 10) // 2
    for j in range(10):
        for i in range(10):
            if em[j, i] == 1:
                p.put(o + i, o + j, d)
            elif em[j, i] == 2:
                p.put(o + i, o + j, mix(d, b, 0.5))


# ---------------------------------------------------------------- symboles des bannieres
_LION = """
.......##.........
......####........
.....##o##........
.....#####.#......
..##.######.......
.#..########......
....#########.....
..##.#########....
.#....#########.#.
......##########..
.......#########.#
.......########..#
......####.####..#
.....###....###.#.
.....##.....###...
....###.....##....
...###.....###....
..####....####....
"""


def _emblem(kind, S):
    """Symbole en grille S x S : 0 fond, 1 figure, 2 ombre / detail de la figure."""
    g = np.zeros((S, S), int)
    if kind == "lion":
        rows = [r for r in _LION.strip("\n").split("\n")]
        H0, W0 = len(rows), len(rows[0])
        for j in range(S):
            for i in range(S):
                sj = int(j * H0 / S)
                si = int(i * W0 / S)
                ch = rows[sj][si] if si < len(rows[sj]) else "."
                if ch == "#":
                    g[j, i] = 1
                elif ch == "o":
                    g[j, i] = 2
        return g
    c = (S - 1) / 2.0
    for j in range(S):
        for i in range(S):
            x, y = (i - c) / (S / 2), (j - c) / (S / 2)
            r = math.hypot(x, y)
            a = math.atan2(y, x)
            v = 0
            if kind == "epees":
                for sg in (1, -1):
                    # lame : diagonale (bas-gauche vers haut-droite et inverse), garde pres du bas, pommeau
                    t = (x * sg - y) / math.sqrt(2)          # le long de la lame
                    n = (x * sg + y) / math.sqrt(2)          # en travers
                    if -0.55 < t < 0.95 and abs(n) < 0.085:
                        v = 1 if v != 3 else v
                    if abs(t + 0.55) < 0.07 and abs(n) < 0.3:
                        v = 3
                    if -0.85 < t < -0.55 and abs(n) < 0.06:
                        v = 3
                    if abs(t + 0.9) < 0.07 and abs(n) < 0.1:
                        v = 3
            elif kind == "arbre":
                trunk = abs(x) < 0.09 + 0.1 * max(0, y - 0.45) and -0.05 < y < 0.75
                roots = 0.6 < y < 0.8 and abs(x) < 0.45 and abs(abs(x) - (y - 0.55) * 2.2) < 0.12
                crown = abs(math.hypot(x, (y + 0.25) * 1.15) - 0.62) < 0.07 and y < 0.15
                br = False
                for ang in (-0.9, -0.45, 0.0, 0.45, 0.9):
                    dx, dy = math.sin(ang), -math.cos(ang)
                    t = (x * dx + (y + 0.0) * dy)
                    n = abs(x * dy - (y + 0.0) * dx)
                    if 0.0 < t < 0.85 and n < 0.06 and y < 0.05:
                        br = True
                for ang in (-1.2, -0.7, -0.25, 0.25, 0.7, 1.2):
                    ox, oy = math.sin(ang) * 0.45, -0.25 - math.cos(ang) * 0.35
                    if math.hypot(x - ox, y - oy) < 0.09:
                        br = True
                if trunk or roots or crown or br:
                    v = 1
            elif kind == "roue":
                ring = abs(r - 0.55) < 0.08
                hub = r < 0.17
                spokes = r < 0.86 and min(abs(((a / (math.pi / 4)) % 1.0) - 0.5) for _ in (0,)) > 0.43 and r > 0.15
                knob = 0.78 < r < 0.95 and abs(((a / (math.pi / 4)) % 1.0) - 0.5) > 0.36
                if hub and r > 0.07:
                    v = 1
                if ring or spokes or knob:
                    v = 1
            elif kind == "engrenage":
                tooth = 0.62 < r < 0.86 and ((a / (2 * math.pi / 10)) % 1.0) < 0.45
                ring = 0.45 < r <= 0.64
                hub = 0.1 < r < 0.22
                spokes = 0.2 <= r <= 0.46 and abs(((a / (2 * math.pi / 6)) % 1.0) - 0.5) > 0.42
                if tooth or ring or hub or spokes:
                    v = 1
            g[j, i] = v
    if kind != "lion":
        sh = np.zeros_like(g)
        sh[1:, 1:] = (g[:-1, :-1] > 0) & (g[1:, 1:] == 0)
        g[sh.astype(bool)] = 2
    return g


def p_banner(p):
    """Banniere suspendue (decoupe) : fond du theme, galon du theme sur le pourtour, fourreau de la hampe en haut,
    bas en pointe a franges dorees, symbole au centre."""
    w, h = p.w, p.h
    b, l, d = TH["banner"]
    tr = TH["tr"]
    e0, e1, e2 = TH["emb"]
    tip = int(h * 0.24)
    top = h - tip - 4
    for j in range(h):
        for i in range(w):
            q = abs(i + 0.5 - w / 2) / (w / 2)
            edge_y = top + tip * (1 - q)
            if j > edge_y + 3:
                p.clear(i, j, d)
                continue
            f = math.sin(i * 0.55) * 0.5 + 0.5
            c = mix(b, l, 0.3 * f)
            if j > edge_y:                                  # franges dorees
                c = tr[0] if (i % 2 == 0) else tr[2]
                if (i % 2 == 1) and j > edge_y + 1.5:
                    p.clear(i, j, d)
                    continue
            elif j > edge_y - 1.5 or i in (1, w - 2) or j in (3,):
                c = tr[0] if (i + j) % 4 else tr[1]
            elif i in (0, w - 1):
                c = d
            elif j < 3:
                c = mix(d, b, 0.3) if j < 2 else d
            p.put(i, j, p.jit(c, 3))
    S = min(w - 6, 24)
    em = _emblem(TH["emblem"], S)
    oi, oj = (w - S) // 2, 6 + max(0, (top - 6 - S) // 2)
    for j in range(S):
        for i in range(S):
            v = em[j, i]
            if v == 1:
                c = e0 if (i + j) % 5 else e1
                if TH["emblem"] == "epees":
                    c = e1 if (i + j) % 3 else e0
                p.put(oi + i, oj + j, c)
            elif v == 3:
                p.put(oi + i, oj + j, tr[0] if (i + j) % 3 else tr[1])
            elif v == 2:
                p.put(oi + i, oj + j, mix(d, b, 0.2))


def p_shield(p):
    """Bouclier (guerrier, decoupe) en ecu : bord dore, champ rouge, croix d'or."""
    w, h = p.w, p.h
    b, l, d = TH["banner"]
    tr = TH["tr"]
    for j in range(h):
        y = j / (h - 1)
        half = w / 2 if y < 0.55 else (w / 2) * math.cos((y - 0.55) / 0.45 * math.pi / 2) ** 0.7
        for i in range(w):
            dx = abs(i + 0.5 - w / 2)
            if dx > half:
                p.clear(i, j, d)
                continue
            c = mix(b, l, 0.3 * (1 - dx / (w / 2)))
            if dx > half - 1.3 or j < 1:
                c = tr[0] if (i + j) % 3 else tr[1]
            elif abs(i + 0.5 - w / 2) < 1.2 or abs(j - h * 0.38) < 1.0:
                c = tr[0]
            p.put(i, j, p.jit(c, 3))


def p_vine(p):
    """Liane pendante (druide, decoupe) : tige sinueuse, feuilles en coeur de deux verts, quelques fleurs."""
    w, h = p.w, p.h
    p.clear_all(rgb("2e4a16"))
    g = random.Random(4401)
    leaf, leaf_l, leaf_d = rgb("5e8e2a"), rgb("8cbc44"), rgb("2e5216")
    x = w / 2
    for j in range(h):
        x += g.uniform(-0.6, 0.6)
        x = max(3, min(w - 4, x))
        if j < h - 2:
            p.put(int(x), j, rgb("4a6a22"))
        if j % 5 == 2 and j < h - 3:
            sd = 1 if (j // 5) % 2 else -1
            cx, cy = x + sd * 2.5, j + 1
            for di in range(-2, 3):
                for dj in range(-2, 3):
                    if abs(di) + abs(dj) <= 2:
                        c = leaf_l if dj < 0 else (leaf_d if dj > 0 else leaf)
                        p.put(int(cx + di), int(cy + dj), p.jit(c, 8))
        if j % 13 == 7 and g.random() < 0.7:
            p.put(int(x) + 1, j, rgb("c070e0"))
            p.put(int(x) + 1, j + 1, rgb("e8a0f0"))


def p_leaves(p):
    """Touffe de feuillage (druide, decoupe) : feuilles en amas, bords dechiquetes."""
    w, h = p.w, p.h
    p.clear_all(rgb("2e4a16"))
    g = random.Random(4503)
    leaf, leaf_l, leaf_d = rgb("5e8e2a"), rgb("8cbc44"), rgb("2e5216")
    for _ in range(int(w * h / 9)):
        cx, cy = g.uniform(1.5, w - 2.5), g.uniform(h * 0.25, h - 1.5)
        for di in range(-2, 2):
            for dj in range(-1, 2):
                if abs(di + 0.5) + abs(dj) <= 2 and g.random() < 0.9:
                    c = leaf_l if dj < 0 else (leaf_d if dj > 0 else leaf)
                    p.put(int(cx + di), int(cy + dj), p.jit(c, 8))


def p_flowers(p):
    """Bouquet de petites fleurs violettes et roses sur feuillage (druide, decoupe)."""
    w, h = p.w, p.h
    p.clear_all(rgb("2e4a16"))
    g = random.Random(4607)
    leaf, leaf_l, leaf_d = rgb("5e8e2a"), rgb("8cbc44"), rgb("2e5216")
    for i in range(w):
        top = int(h * 0.45 + g.uniform(-1, 2))
        for j in range(top, h):
            if g.random() < 0.85:
                p.put(i, j, p.jit(leaf if (i + j) % 3 else leaf_d, 8))
    cols = (rgb("b46ae0"), rgb("e48ac4"), rgb("d0a0f4"))
    for _ in range(int(w * h / 14)):
        cx, cy = g.randrange(1, w - 1), g.randrange(1, int(h * 0.6))
        c = g.choice(cols)
        for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(cx + di, cy + dj, p.jit(c, 10))
        p.put(cx, cy, rgb("fff0a0"))
        for k in range(1, h - cy):
            if not p.alpha(cx, cy + k + 1):
                p.put(cx, cy + k + 1, leaf_d)


def p_moss_tile(p):
    p.cells(rgb("5e7e2a"), rgb("8aaa3e"), rgb("34501a"), 2, 2, 12, 0.4, 0.4, True)


def p_gauge(p):
    """Cadran de manometre : fond ivoire, graduations sombres en arc, zone rouge, aiguille rouge, axe laiton."""
    w, h = p.w, p.h
    cx, cy = (w - 1) / 2, (h - 1) / 2
    R = min(w, h) / 2
    for j in range(h):
        for i in range(w):
            d = math.hypot(i - cx, j - cy)
            a = math.degrees(math.atan2(j - cy, i - cx))
            if d > R - 1:
                c = rgb("6a4a1c")
            elif d > R - 2.2 and (int((a + 180) / 30) % 2 == 0) and j < h * 0.75:
                c = rgb("2a2622")
            elif d > R - 2.6 and -40 < a < 10:
                c = rgb("c0302a")
            else:
                c = mix(rgb("efe6cc"), rgb("cfc4a4"), d / R)
            p.put(i, j, c)
    for t in range(int(R) - 1):                      # aiguille vers le haut-droite
        p.put(int(round(cx + t * 0.6)), int(round(cy - t * 0.8)), rgb("b8221c"))
    p.put(int(cx), int(cy), rgb("e8c050"))


def p_volute(p):
    """Volutes de fer forge (decoupe) qui remplissent le triangle bras / jambe de force d'une potence : grande crosse
    pres du mur, petite crosse en C vers le crochet, rinceau qui les relie (traits epais de fer, arete claire en
    haut). u = le long du bras (mur a gauche), v vers le bas (bras en haut, jambe de force sur la diagonale)."""
    w, h = p.w, p.h
    p.clear_all(rgb("26262c"))
    dark, mid, hi = rgb("303038"), rgb("55555f"), rgb("8a8a96")
    pts = []

    def stroke(x, y):
        pts.append((x, y))

    def spiral(cx, cy, r0, turns, sgn, a0):
        n = int(160 * turns)
        for k in range(n + 1):
            t = k / n
            a = a0 + sgn * t * turns * 2 * math.pi
            r = r0 * (1 - 0.78 * t)
            stroke(cx + r * math.cos(a), cy + r * math.sin(a))
    spiral(w * 0.24, h * 0.44, h * 0.36, 1.2, 1, -math.pi / 2)
    spiral(w * 0.56, h * 0.22, h * 0.17, 1.0, -1, -math.pi / 2)
    for k in range(60):                                 # rinceau entre les deux crosses
        t = k / 59
        stroke(w * (0.24 + 0.32 * t), h * (0.08 + 0.04 * t) + math.sin(t * math.pi) * h * 0.05)
    for k in range(120):                                # jambe de force (diagonale, trait plus epais)
        t = k / 119
        stroke(w * t * 0.97 + 0.6, h * (1 - t) - 0.9)
        stroke(w * t * 0.97 + 0.6, h * (1 - t) - 1.9)
    rr = 1.05
    for j in range(h):
        for i in range(w):
            if (i + 0.5) / w + (j + 0.5) / h > 1.0:
                continue
            d = min(math.hypot(i + 0.5 - x, j + 0.5 - y) for x, y in pts)
            if d <= rr:
                dy = min((j + 0.5 - y for x, y in pts if math.hypot(i + 0.5 - x, j + 0.5 - y) <= rr), key=abs)
                p.put(i, j, hi if dy < -0.35 else (dark if dy > 0.45 else mid))


def p_glow_rune(p):
    """Rune lumineuse (arcanique) : cercle et signes roses / dores sur fond violet sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
            r = math.hypot(x, y)
            c = rgb("3a1660")
            if abs(r - 0.75) < 0.12:
                c = rgb("f0a8ff")
            if r < 0.6 and (abs(x) < 0.1 or abs(y) < 0.1 or abs(abs(x) - abs(y)) < 0.1):
                c = rgb("ffd890")
            p.put(i, j, c)


# ---------------------------------------------------------------- interieur (1.43.0, equipe M1)
LAMBRIS_RAIL = 31           # ligne de la cimaise peinte (rangee de la tuile au niveau y = 2.0 des parois)


def _upper(p, i, j):
    """Couleur de la tenture du haut des parois (theme : damas, rayures, feuilles, etoiles, toles) au texel (i, j)."""
    b, l, d, dd = TH["paint"]
    tr = TH["tr"]
    st = TH.get("upper", "damas")
    u, v = i % 16, j % 16
    if st == "damas":
        c = mix(d, b, 0.55 + 0.15 * math.sin(i * 0.8))
        dx, dy = abs(u - 8), abs(v - 8)
        if dx + dy in (6, 7):
            c = mix(c, tr[0], 0.55)
        elif dx + dy <= 2:
            c = tr[1] if dx + dy == 0 else mix(tr[0], c, 0.3)
        elif (u, v) in ((0, 0), (8, 0), (0, 8)):
            c = mix(c, tr[1], 0.5)
    elif st == "rayures":
        cb, cl_, cd = TH["cloth"]
        k = i % 12
        c = mix(cb, cl_, 0.25) if k < 5 else (cd if k < 10 else mix(cd, V["shadow"], 0.4))
        if k == 5:
            c = mix(tr[0], cd, 0.35)
        c = shade(c, 1.0 + 0.04 * math.sin(j * 0.5))
    elif st == "feuilles":
        cb, cl_, cd = TH["cloth"]
        c = mix(cb, cd, 0.35) if (i + j) % 2 else mix(cb, cl_, 0.12)
        if (u - 4) ** 2 + (v - 5) ** 2 <= 3 or (u - 12) ** 2 + (v - 13) ** 2 <= 3:
            c = mix(cl_, rgb("c8dc7a"), 0.4)
        elif (u, v) in ((5, 7), (13, 15), (6, 8)):
            c = mix(cd, V["shadow"], 0.3)
    elif st == "etoiles":
        c = mix(dd, d, 0.5 + 0.2 * math.sin(i * 0.37 + j * 0.21))
        h = (i * 7 + j * 13) % 29
        if (u, v) in ((3, 4), (11, 12)):
            c = tr[1]
        elif (u, v) in ((2, 4), (4, 4), (3, 3), (3, 5), (10, 12), (12, 12), (11, 11), (11, 13)):
            c = mix(tr[0], c, 0.35)
        elif h == 0:
            c = mix(c, rgb("e8c8ff"), 0.6)
    else:                                                    # toles rivetees
        c = mix(V["iron"], TH["dwood"][0], 0.35)
        c = shade(c, 1.0 + 0.06 * math.sin(i * 0.3 + j * 0.2))
        if u == 0 or v == 0:
            c = V["iron_d"]
        elif u == 1 or v == 1:
            c = mix(V["iron_l"], c, 0.5)
        if u in (3, 13) and v in (3, 13):
            c = TH["tr"][1]
        elif u in (3, 13) and v in (4, 14):
            c = TH["tr"][2]
    return c


def p_lambris(p):
    """Doublage interieur des parois (tuile plaquee au monde : la rangee LAMBRIS_RAIL tombe a y = 2.0 sur toutes les
    parois, de 1.07 a 2.76) : tenture du theme en haut, cimaise moulure, lambris a panneaux saillants en bas et
    plinthe sombre."""
    w, h = p.w, p.h
    wb, wl, wd = TH["dwood"]
    lb, ll, ld = TH["wood"]
    tr = TH["tr"]
    R = LAMBRIS_RAIL
    for j in range(h):
        for i in range(w):
            jj = j % 64
            if R - 1 <= jj <= R + 1:                         # cimaise
                c = (wl if jj == R - 1 else (wb if jj == R else wd))
                if jj == R and i % 8 == 0:
                    c = tr[0]
            elif R + 2 <= jj <= R + 13 or jj < 4:          # lambris a panneaux (pas de 16)
                u = i % 16
                v = (jj - (R + 2)) % 64
                if u in (0, 1) or v in (0, 11):
                    c = wd if u == 0 or v == 11 else wb
                elif u == 2 or v == 1:
                    c = mix(wl, lb, 0.3)
                elif u == 15 or v == 10:
                    c = shade(wb, 0.85)
                else:
                    c = mix(lb, ll, 0.18 + 0.12 * math.sin(i * 0.9 + jj * 0.2))
                    if u in (3, 14) or v in (2, 9):
                        c = mix(c, ld, 0.35)
            elif R + 14 <= jj <= R + 16:                     # plinthe
                c = wd if jj != R + 14 else wb
            else:
                c = _upper(p, i, jj)
                if jj == R - 2:
                    c = mix(c, V["shadow"], 0.35)
            p.put(i, j, p.jit(c, 3))


def p_carpet(p):
    """Tapis de l'allee (image etiree sur le dessus, u = travers, v = long) : bordure double, champ a losanges, medaillon
    central, franges aux deux bouts."""
    w, h = p.w, p.h
    b, l, d = TH["rug"]
    tr = TH["tr"]
    acc = tr[0] if THEME in ("royale", "arcanique") else mix(TH["cloth"][1], tr[0], 0.3)
    for j in range(h):
        for i in range(w):
            if j < 2 or j >= h - 2:                            # franges
                c = rgb("e8dcc0") if i % 2 == 0 else rgb("b8a888")
                p.put(i, j, p.jit(c, 3))
                continue
            e = min(i, j - 2, w - 1 - i, h - 3 - j)
            if e == 0:
                c = d
            elif e in (1, 2):
                c = acc if (i + j) % 4 else mix(acc, d, 0.4)
            elif e == 3:
                c = d
            else:
                x, y = i - (w - 1) / 2, j - (h - 1) / 2
                r = abs(x) / 4.5 + abs(y) / 9.0
                if r < 0.55:
                    c = mix(acc, l, 0.3) if r > 0.35 else (l if r > 0.18 else acc)
                elif r < 0.68:
                    c = d
                else:
                    k = (abs(int(x)) + abs(j - h // 2)) % 6
                    c = b if k > 1 else (mix(b, l, 0.5) if k == 1 else mix(b, d, 0.5))
            p.put(i, j, p.jit(c, 4))


def p_bench_front(p):
    """Devant des banquettes (image etiree, 2 blocs de long) : trois panneaux encadres (1.44.0 : sans poignees, la
    banquette ne doit pas passer pour un coffre)."""
    w, h = p.w, p.h
    wb, wl, wd = TH["dwood"]
    lb, ll, ld = TH["wood"]
    n = 3
    for j in range(h):
        for i in range(w):
            u = i % (w // n)
            pw = w // n
            if j in (0, h - 1) or u in (0, pw - 1):
                c = wd
            elif j == 1 or u == 1:
                c = wl
            elif j == h - 2 or u == pw - 2:
                c = wb
            else:
                c = mix(lb, ll, 0.2 + 0.1 * math.sin(i * 1.3))
            p.put(i, j, p.jit(c, 3))


def p_herbs(p):
    """Bouquet d'herbes sechees pendu tete en bas (decoupe) : ficelle, lien, tiges brun-vert, fleurs seches."""
    w, h = p.w, p.h
    p.clear_all(rgb("3a3220"))
    g = random.Random(5101 + sum(map(ord, THEME)) % 7)
    stem = (rgb("6a6a32"), rgb("8a8a44"), rgb("4a4a22"))
    flo = (rgb("9a78c0"), rgb("c8a060"), rgb("b05a4a"), rgb("d8c88a"))
    for j in range(0, 4):
        p.put(w // 2, j, rgb("c8b890"))
    for j in range(4, 6):
        for i in range(w // 2 - 1, w // 2 + 2):
            p.put(i, j, rgb("8a5a32"))
    for k in range(9):
        x0 = w / 2 + g.uniform(-0.8, 0.8)
        x1 = g.uniform(0.5, w - 1.5)
        L = g.randint(int(h * 0.65), h - 1)
        col = g.choice(stem)
        for j in range(6, L):
            t = (j - 6) / max(1, L - 6)
            p.put(int(round(x0 + (x1 - x0) * t)), j, p.jit(col, 8))
        fc = g.choice(flo)
        for dj in range(3):
            p.put(int(round(x1)), L - dj, p.jit(fc, 12))
            if g.random() < 0.5:
                p.put(int(round(x1)) + g.choice((-1, 1)), L - dj, p.jit(fc, 12))


def p_plan(p):
    """Plan d'ingenieur : papier bleu, trait blanc (engrenage, cotes, cartouche)."""
    w, h = p.w, p.h
    bg, ln = rgb("2a4a7a"), rgb("d8e4f0")
    for j in range(h):
        for i in range(w):
            c = bg if (i + j) % 5 else shade(bg, 1.08)
            if i in (0, w - 1) or j in (0, h - 1):
                c = rgb("e8e0c8")
            p.put(i, j, p.jit(c, 3))
    cx, cy, r = w * 0.36, h * 0.48, min(w, h) * 0.3
    for a in range(0, 360, 12):
        rr = r + (1.0 if (a // 30) % 2 else 0)
        p.put(int(cx + rr * math.cos(math.radians(a))), int(cy + rr * math.sin(math.radians(a))), ln)
    p.put(int(cx), int(cy), ln)
    for i in range(int(w * 0.62), w - 2):
        p.put(i, 2, ln)
        p.put(i, h - 3, ln)
    for j in range(2, h - 2):
        p.put(int(w * 0.62), j, ln)
    for i in range(int(w * 0.68), w - 3, 2):
        p.put(i, h // 2, mix(ln, bg, 0.3))


def p_carte(p):
    """Carte sur parchemin : cotes, rivieres, routes en pointilles, croix rouge."""
    w, h = p.w, p.h
    g = random.Random(5203)
    pa, pd = rgb("dcc898"), rgb("a88c5c")
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = mix(pa, pd, 0.55) if e == 0 else pa
            land = math.sin(i * 0.5) + math.cos(j * 0.6 + i * 0.2) > 0.3
            if land and e > 0:
                c = mix(c, rgb("8aa05a"), 0.3)
            p.put(i, j, p.jit(c, 5))
    for i in range(1, w - 1):
        j = int(h / 2 + 2 * math.sin(i * 0.7))
        p.put(i, j, rgb("4a6ab0"))
    for i in range(2, w - 2, 2):
        p.put(i, int(h * 0.3), rgb("6a4020"))
    p.put(int(w * 0.7), int(h * 0.65), rgb("c02020"))
    p.put(int(w * 0.7) + 1, int(h * 0.65) + 1, rgb("c02020"))
    p.put(int(w * 0.7) + 1, int(h * 0.65) - 1, rgb("c02020"))
    p.put(int(w * 0.7) - 1, int(h * 0.65) + 1, rgb("c02020"))
    p.put(int(w * 0.7) - 1, int(h * 0.65) - 1, rgb("c02020"))
    _ = g


def p_books(p):
    """Dos de livres alignes (grimoires) : couleurs variees, nervures dorees, hauteurs inegales (fond sombre)."""
    w, h = p.w, p.h
    g = random.Random(5307 + sum(map(ord, THEME)) % 5)
    cols = (rgb("6a1a1a"), rgb("1e3a6a"), rgb("2a5a2a"), rgb("5a2a6a"), rgb("6a4a1a"), rgb("2a2a2a"))
    for j in range(h):
        for i in range(w):
            p.put(i, j, rgb("1a120c"))
    i = 0
    while i < w:
        bw = g.randint(1, 3)
        top = g.randint(0, max(0, h // 4))
        c = g.choice(cols)
        for di in range(bw):
            for j in range(top, h):
                cc = mix(c, rgb("ffffff"), 0.12) if di == 0 else c
                if j in (top + 1, h - 3):
                    cc = TH["tr"][0]
                p.put(i + di, j, p.jit(cc, 4))
        i += bw


def p_page(p):
    """Pages d'un livre ouvert : papier ivoire, lignes d'ecriture, enluminure."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = rgb("f0e6c8")
            if i == w // 2:
                c = rgb("b8a078")
            elif j % 2 == 1 and 1 <= i < w - 1 and i != w // 2 and j < h - 1:
                c = rgb("6a5a48") if (i * 3 + j) % 5 else rgb("f0e6c8")
            p.put(i, j, p.jit(c, 3))
    p.put(1, 1, TH["tr"][0])
    p.put(w // 2 + 1, 1, rgb("a02020"))


def p_glow_orb(p):
    """Orbe de divination lumineux : volutes violettes et bleues, coeur clair."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.5
            r = math.hypot(x, y) * 2
            a = math.atan2(y, x)
            s = 0.5 + 0.5 * math.sin(a * 2 + r * 7)
            c = mix(rgb("b07aff"), rgb("7ad8ff"), s)
            c = mix(rgb("fbf0ff"), c, min(1, r * 1.4))
            p.put(i, j, c)


def p_tools(p):
    """Panneau a outils (ingenieur) : planches, silhouettes d'outils accroches (marteau, cle, scie, compas)."""
    w, h = p.w, p.h
    _boards(p, *TH["dwood"], horizontal=True, bh=(4, 4), knots=False)
    st, sd, wd = V["steel"], V["steel_d"], TH["wood"][1]

    def line(x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n):
            t = k / max(1, n - 1)
            p.put(int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t)), c)
    line(4, 6, 4, 19, wd)                                 # marteau
    line(2, 5, 7, 5, sd)
    line(2, 6, 7, 6, st)
    line(11, 5, 11, 18, st)                               # cle
    line(10, 4, 12, 4, sd)
    line(10, 18, 12, 18, sd)
    for j in range(6, 18):                                # scie
        line(16, j, 22, j - 2 if j > 7 else j, st if j % 2 else sd)
    line(16, 18, 16, 21, wd)
    line(26, 5, 24, 19, TH["tr"][0])                      # compas
    line(26, 5, 29, 19, TH["tr"][0])
    p.put(26, 4, TH["tr"][1])



def p_spoke(p):
    """Rayon de roue (image etiree le long du rayon, 1.45.0) : fil du bois en long, arete claire, chant fonce
    (biseau peint), quelques fibres."""
    w, h = p.w, p.h
    b, l, d = TH["wood"]
    for j in range(h):
        for i in range(w):
            c = (mix(b, l, 0.55), mix(b, l, 0.2), b, shade(mix(b, d, 0.55), 0.9))[min(3, j * 4 // h)]
            c = shade(c, 1.0 + 0.05 * math.sin(i * 0.7 + j * 1.9))
            if (i * 5 + j * 3) % 13 == 0:
                c = mix(c, d, 0.35)
            if THEME in ("royale", "arcanique") and j * 4 // h == 1:
                c = TH["tr"][0] if i % 6 else TH["tr"][1]        # 1.48.0 : filet dore le long du rayon
            elif THEME == "guerrier" and i in (1, 2):
                c = V["iron"]                                     # 1.48.0 : sabot de fer au pied du rayon
            p.put(i, j, p.jit(c, 3))


def p_hub_cap(p):
    """Chapeau de moyeu (face exterieure, 1.45.0) : collerette du metal du theme, six boulons de fer, bossage
    eclaire en haut a gauche, ecrou d'essieu au centre."""
    w, h = p.w, p.h
    b, l, d = TH["tr"]
    cx, cy = w / 2.0, h / 2.0
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - cx, j + 0.5 - cy) / (w / 2.0)
            lit = ((cx - i - 0.5) + (cy - j - 0.5)) / w
            if r > 0.92:
                c = shade(d, 0.85)
            elif r > 0.78:
                c = mix(b, d, 0.35)
            elif r > 0.42:
                c = mix(b, l, max(0.0, 0.25 + lit))
            else:
                c = mix(b, l, max(0.0, 0.55 + lit))
            p.put(i, j, p.jit(c, 3))
    for k in range(6):
        a = math.radians(30 + 60 * k)
        i, j = cx + 0.62 * (w / 2) * math.cos(a) - 0.5, cy + 0.62 * (h / 2) * math.sin(a) - 0.5
        p.put(i, j, mix(V["iron_l"], V["steel_l"], 0.4))
        p.put(i + 1, j, V["iron_l"])
        p.put(i, j + 1, V["iron_l"])
        p.put(i + 1, j + 1, V["iron"])
    for di in (-1, 0):
        for dj in (-1, 0):
            p.put(cx + di, cy + dj, V["iron_l"] if di + dj == -2 else V["iron_d"] if di + dj == 0 else V["iron"])


def p_glow_pane(p):
    """Vitre vue de l'interieur (glow, jour) : verre clair un peu teinte par le theme, plombs en losanges, reflet."""
    w, h = p.w, p.h
    gc = TH["win"][0]
    top, bot = mix(rgb("d8ecf2"), gc, 0.15), mix(rgb("eee2bc"), gc, 0.3)
    lead, lead_l = rgb("4a4640"), rgb("7a746a")
    for j in range(h):
        for i in range(w):
            c = mix(top, bot, j / max(1, h - 1))
            if (i + j) % 6 == 0 or (i - j) % 6 == 0:
                c = lead if (i + j) % 12 in (0, 6) and (i - j) % 6 == 0 else lead_l
            elif i in (0, w - 1) or j in (0, h - 1):
                c = lead
            elif (i + 2 * j) % 17 == 3 and j < h // 2:
                c = mix(c, rgb("ffffff"), 0.5)
            p.put(i, j, p.jit(c, 2))


# ---------------------------------------------------------------- 1.48.0 : finitions peintes
# Les tuiles (largeur >= 64) sont plaquees au monde : sur une face verticale, la ligne native j d'une tuile de 64
# lignes correspond a la hauteur y = 4 - (j + 0.5) / 16 (repere de construction, periode 4 blocs). Usure, boue et
# occlusion peintes a la bonne hauteur : bas des parois (plancher a 1.07), dessous de caisse, ombre de l'avant-toit.
def _row_y(j):
    return 4.0 - (j + 0.5) / 16.0


def _wear_v(p, k=1.0, eave=True):
    """Salissure selon la hauteur (tuile plaquee au monde) : poussiere qui monte du plancher (y < 1.45), boue
    franche sous la caisse (y < 1.07) avec eclaboussures, ombre portee de l'avant-toit (2.56 < y < 2.78)."""
    rng = random.Random(p.w * 131 + p.h * 17 + int(k * 100))
    dirt, mud = V["dirt"], V["dirt_d"]
    for j in range(p.h):
        y = _row_y(j)
        f = 0.0
        if y < 1.45:
            f = min(1.0, (1.45 - y) / 0.42) ** 1.6 * 0.42 * k
        if y < 1.07:
            f = min(0.62, 0.42 * k + (1.07 - y) * 0.5)
        if f > 0:
            for i in range(p.w):
                c = p.get(i, j)
                p.put(i, j, mix(c, dirt if y > 1.0 else mud, f * (0.85 + 0.3 * rng.random())))
        if eave and 2.56 < y < 2.78:
            a = 1.0 - 0.16 * (1.0 - abs(y - 2.70) / 0.14)
            for i in range(p.w):
                p.put(i, j, shade(p.get(i, j), a))
    # eclaboussures de boue (projetees par les roues) entre 1.07 et 1.40
    for _ in range(int(p.w * 0.9 * k)):
        i = rng.randrange(p.w)
        y = 1.07 + (rng.random() ** 2) * 0.36
        j = int((4.0 - y) * 16)
        if 0 <= j < p.h:
            p.put(i, j, mix(p.get(i, j), mud, 0.55))
            if rng.random() < 0.5 and j + 1 < p.h:
                p.put(i, j + 1, mix(p.get(i, j + 1), mud, 0.4))


def p_beam_bas(p):
    """Poutre horizontale basse (ceintures, lisses basses, 1.48.0) : bois de poutre sali de boue et de poussiere a
    la hauteur ou il est pose (faces verticales)."""
    b, l, d = TH["wood"]
    _grain(p, b, l, d, True)
    if TH["moss"]:
        _moss(p, 5)
    _wear_v(p, 1.1, eave=False)


def p_planks_bas(p):
    """Planches des caissons de bas de caisse (1.48.0) : lames horizontales cloutees, boue."""
    b, l, d = TH["dwood"]
    _boards(p, mix(b, TH["wood"][0], 0.35), mix(l, TH["wood"][1], 0.35), d, True, nails=True)
    if TH["moss"]:
        _moss(p, 6)
    _wear_v(p, 1.2, eave=False)


def p_rim(p):
    """Flanc d'une jante (image etiree sur chaque troncon, 1.48.0) : bois de jante du theme (filet peint pour la
    royale et l'arcanique), bandage de fer au bord exterieur (bas de l'image) avec deux clous a tete ronde, boue
    sur le bandage."""
    w, h = p.w, p.h
    b, l, d = TH["dwood"] if THEME in ("guerrier", "ingenieur") else TH["wood"]
    tr = TH["tr"]
    stripe = THEME in ("royale", "arcanique")
    paint = TH["paint"]
    for j in range(h):
        for i in range(w):
            if j >= h - 1:
                c = mix(V["iron"], V["dirt_d"], 0.35)          # bandage, boue
            elif j == h - 2:
                c = V["iron_l"] if i % 3 else V["iron"]
            elif j == 0:
                c = mix(b, l, 0.5)
            else:
                c = shade(b, 1.0 + 0.06 * math.sin(i * 0.8))
                if stripe:
                    c = tr[0] if j == 1 else shade(paint[0], 1.0 + 0.06 * math.sin(i * 0.8))
            p.put(i, j, p.jit(c, 3))
    for i in (w // 4, 3 * w // 4):
        p.put(i, h - 2, mix(V["steel_l"], V["iron_l"], 0.4))
        p.put(i + 1, h - 2, V["iron_d"])


def p_hub_u(p):
    """Flanc d'un moyeu, axe de l'essieu le long de u (1.48.0) : bois tourne, deux frettes de fer rivetees pres des
    bouts, une bague du metal du theme au milieu (cote des rayons)."""
    _hub(p, True)


def p_hub_v(p):
    _hub(p, False)


def _hub(p, along_u):
    w, h = p.w, p.h
    b, l, d = TH["dwood"]
    tr = TH["tr"]
    n = w if along_u else h
    for j in range(h):
        for i in range(w):
            t = i if along_u else j
            q = j if along_u else i
            m_ = q / max(1, (h if along_u else w) - 1)
            c = mix(b, l, 0.35 * (1 - abs(m_ - 0.35) * 2))
            if t in (1, 2, n - 3, n - 2):
                c = V["iron"] if t in (2, n - 3) else V["iron_l"]
                if q % 4 == 1:
                    c = mix(V["iron_l"], V["steel_l"], 0.4)
            elif t in (n // 2 - 1, n // 2):
                c = tr[0] if t == n // 2 - 1 else tr[2]
            elif t in (0, n - 1):
                c = d
            p.put(i, j, p.jit(c, 3))


def p_bark(p):
    """Ecorce de bois vivant (druide, 1.48.0) : rainures verticales sinueuses, crêtes claires, lichen et mousse."""
    w, h = p.w, p.h
    b, l, d = rgb("6a5236"), rgb("94784e"), rgb("34261a")
    rng = p.rng
    ph = [rng.uniform(0, 6.3) for _ in range(8)]
    for j in range(h):
        for i in range(w):
            x = i + 1.6 * math.sin(j * 0.21 + ph[(i // 8) % 8])
            s = (x % 6) / 6.0
            c = d if s < 0.17 else (mix(b, l, 0.5) if s < 0.34 else shade(b, 1.0 + 0.08 * math.sin(j * 0.5 + i)))
            p.put(i, j, p.jit(c, 5))
    _moss(p, 10)
    _specks(p, [rgb("a4b07a"), rgb("c8c89a")], 30)


def p_champignon(p):
    """Champignon (druide, 1.48.0) : chapeau roux tachete de creme, dessous clair (bas de l'image)."""
    w, h = p.w, p.h
    cap, cap_l, cap_d = rgb("b0502a"), rgb("d8764a"), rgb("6e2a14")
    for j in range(h):
        for i in range(w):
            if j >= h - 2:
                c = rgb("e8d8b4") if j == h - 2 else rgb("b8a07a")
            else:
                c = mix(cap, cap_l, 0.5 * (1 - j / max(1, h - 3))) if (i + j) % 5 else cap_d
                if (i * 3 + j * 5) % 7 == 0 and j < h - 3:
                    c = rgb("f2e6c8")
            p.put(i, j, p.jit(c, 5))


def p_flowers_r(p):
    """Bouquet de jardiniere (royale, 1.48.0, decoupe) : fleurs rouges, blanches et or sur feuillage sombre."""
    w, h = p.w, p.h
    p.clear_all(rgb("26401a"))
    g = random.Random(4811)
    leaf, leaf_d = rgb("4e7a26"), rgb("2a4a14")
    for i in range(w):
        top = int(h * 0.42 + g.uniform(-1, 2))
        for j in range(top, h):
            if g.random() < 0.9:
                p.put(i, j, p.jit(leaf if (i + j) % 3 else leaf_d, 8))
    cols = (rgb("c42a2a"), rgb("e04a3a"), rgb("f2ead6"), rgb("e8b840"))
    for _ in range(int(w * h / 13)):
        cx, cy = g.randrange(1, w - 1), g.randrange(1, int(h * 0.62))
        c = g.choice(cols)
        for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(cx + di, cy + dj, p.jit(c, 10))
        p.put(cx, cy, rgb("fff0a0") if c[0] < 200 or c[1] > 150 else rgb("6a1010"))
        for k in range(1, h - cy):
            if not p.alpha(cx, cy + k + 1):
                p.put(cx, cy + k + 1, leaf_d)


def p_coil(p):
    """Corde lovee pendue a une cheville (1.48.0, decoupe) : spires de chanvre, brin qui pend."""
    w, h = p.w, p.h
    p.clear_all(V["rope_d"])
    cx, cy = w / 2.0, h * 0.44
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5 - cx) / (w * 0.46), (j + 0.5 - cy) / (h * 0.40)
            r = math.hypot(x, y)
            if 0.38 < r < 1.0:
                s = (r * 4.2) % 1.0
                c = V["rope_l"] if s < 0.35 else (V["rope"] if s < 0.75 else V["rope_d"])
                if (i + j) % 3 == 0:
                    c = shade(c, 0.9)
                p.put(i, j, p.jit(c, 4))
    for j in range(int(cy + h * 0.38), h):
        for i in (int(cx) + 2, int(cx) + 3):
            p.put(i, j, V["rope"] if i == int(cx) + 2 else V["rope_d"])


def _sag(p, base_l, base_d, supports, z_front, z_rear):
    """Toile tendue sur ses arceaux (1.48.0) : la tuile de toile couvre toute la longueur de la travee (v = 0 a
    l'avant, v = h a l'arriere), donc chaque appui (sangle, corde) tombe sur une ligne connue ; la toile se creuse
    entre deux appuis (milieu plus sombre, bord eclaire juste derriere l'appui) et des plis de tension partent en
    biais de chaque appui."""
    w, h = p.w, p.h
    rows = sorted(((z_front - z) / (z_front - z_rear) * h, wt) for z, wt in supports)
    edges = [(0.0, 1.0)] + rows + [(float(h), 1.0)]
    for j in range(h):
        for e in range(len(edges) - 1):
            a, wa = edges[e]
            b_, wb = edges[e + 1]
            if a <= j + 0.5 < b_:
                t = (j + 0.5 - a) / max(1e-6, b_ - a)
                k = 1.0 - 0.13 * math.sin(math.pi * t) * min(1.0, (b_ - a) / 10.0)
                if t < 0.18:
                    k += 0.07 * (1 - t / 0.18) * wa
                break
        for i in range(w):
            p.put(i, j, shade(p.get(i, j), k))
    rng = random.Random(4877)
    for r, wt in rows:
        if wt < 0.9:
            continue
        for _ in range(w // 7):
            i0 = rng.randrange(w)
            sd = rng.choice((-1, 1))
            L = rng.randint(3, 6)
            for d in range(L):
                for side in (-1, 1):
                    jj = int(r + side * (d + 1))
                    ii = (i0 + sd * d * side) % w
                    if 0 <= jj < h:
                        p.put(ii, jj, mix(p.get(ii, jj), base_d, 0.28 * (1 - d / L)))
                        if 0 <= jj - side < h:
                            p.put((ii + 1) % w, jj, mix(p.get((ii + 1) % w, jj), base_l, 0.18 * (1 - d / L)))


def _stars(p, gold, light):
    """Etoiles et constellations brodees (arcanique, 1.48.0) sur la toile."""
    rng = random.Random(4909)
    w, h = p.w, p.h
    pts = []
    for _ in range(int(w * h / 90)):
        i, j = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        pts.append((i, j))
        if rng.random() < 0.35:
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p.put(i + di, j + dj, mix(p.get(i + di, j + dj), gold, 0.6))
            p.put(i, j, light)
        else:
            p.put(i, j, gold)
    # traits de constellations (pointilles entre etoiles proches)
    for k in range(0, len(pts) - 1, 3):
        (i0, j0), (i1, j1) = pts[k], pts[k + 1]
        if math.hypot(i1 - i0, j1 - j0) < 16:
            n = int(max(abs(i1 - i0), abs(j1 - j0)))
            for s in range(1, n, 2):
                ii, jj = i0 + (i1 - i0) * s / n, j0 + (j1 - j0) * s / n
                p.put(ii, jj, mix(p.get(int(ii), int(jj)), gold, 0.45))
    # croissant de lune
    cx, cy, R = w * 0.7, h * 0.3, 4.5
    for j in range(int(cy - R) - 1, int(cy + R) + 2):
        for i in range(int(cx - R) - 1, int(cx + R) + 2):
            if (math.hypot(i + 0.5 - cx, j + 0.5 - cy) <= R
                    and math.hypot(i + 0.5 - cx - 2.2, j + 0.5 - cy + 1.0) > R * 0.85):
                p.put(i, j, gold)


def _filigree(p, x0, y0, x1, y1, tr, k=1):
    """Rinceaux dores (royale, 1.48.0) : volutes aux quatre coins du champ et fleuron au centre des cotes."""
    w = x1 - x0
    h = y1 - y0
    R = max(2.0, min(w, h) / 4.5)
    for (cx, cy, sx, sy) in ((x0 + R, y0 + R, 1, 1), (x1 - R, y0 + R, -1, 1), (x0 + R, y1 - R, 1, -1),
                             (x1 - R, y1 - R, -1, -1)):
        for s in range(0, 40):
            a = s * 0.33
            r = R * (1 - s / 46.0)
            i = cx + sx * r * math.cos(a) - 0.5
            j = cy + sy * r * math.sin(a) - 0.5
            p.put(i, j, tr[1] if s % 4 else tr[0])
            p.put(i + sx, j, tr[2])


def _runes_panel(p, x0, y0, x1, y1, col, col_d):
    """Cercle de runes grave (druide, 1.48.0) : anneau, huit traits runiques, triskele au centre."""
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    R = min(x1 - x0, y1 - y0) / 2.0 - 1.0
    if R < 3:
        return
    for s in range(int(2 * math.pi * R * 1.6)):
        a = s / (R * 1.6)
        p.put(cx + R * math.cos(a) - 0.5, cy + R * math.sin(a) - 0.5, col_d)
    for k in range(8):
        a = k * math.pi / 4
        for d in range(2):
            p.put(cx + (R - 1.5 - d) * math.cos(a) - 0.5, cy + (R - 1.5 - d) * math.sin(a) - 0.5, col)
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        for s in range(10):
            a = a0 + s * 0.28
            r = (R * 0.55) * (s / 10.0)
            p.put(cx + r * math.cos(a) - 0.5, cy + r * math.sin(a) - 0.5, col)


def _plate(p, x0, y0, x1, y1, tr):
    """Plaque rivetee et engrenage grave (ingenieur, 1.48.0)."""
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    R = min(x1 - x0, y1 - y0) / 2.0 - 1.5
    if R < 3:
        return
    for j in range(int(cy - R - 1), int(cy + R + 2)):
        for i in range(int(cx - R - 1), int(cx + R + 2)):
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            tooth = R * (0.82 + 0.18 * (1 if math.cos(a * 8) > 0.2 else 0))
            if r <= tooth:
                c = tr[0] if r > R * 0.38 else tr[2]
                if r < R * 0.2:
                    c = tr[1]
                p.put(i, j, mix(p.get(i, j), c, 0.85))


def _iron_cross(p, x0, y0, x1, y1):
    """Ferrures en croix de Saint-Andre rivetees (guerrier, 1.48.0) sur le champ du panneau."""
    w, h = x1 - x0, y1 - y0
    n = int(max(w, h))
    for s in range(n + 1):
        t = s / float(n)
        for (i, j) in ((x0 + t * w, y0 + t * h), (x1 - t * w, y0 + t * h)):
            p.put(i - 0.5, j - 0.5, V["iron"])
            p.put(i + 0.5, j - 0.5, V["iron_d"])
            if s % 4 == 2:
                p.put(i - 0.5, j - 0.5, mix(V["iron_l"], V["steel_l"], 0.4))


MATERIALS = {
    # tuiles (largeur >= 64 : plaquees au monde a 16 px par bloc)
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "dplanks": (64, 64, p_dplanks),
    "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v), "dbeam_h": (64, 64, p_dbeam_h),
    "dbeam_v": (64, 64, p_dbeam_v), "paint_v": (64, 64, p_paint_v), "paint_h": (64, 64, p_paint_h),
    "iron": (64, 64, p_iron), "trim": (64, 64, p_trim), "copper": (64, 64, p_copper),
    "leather": (64, 64, p_leather), "cloth": (64, 64, p_cloth), "roll": (64, 64, p_roll),
    "chest": (64, 64, p_chest), "chest_paint": (64, 64, p_chest_paint),
    "canvas": (80, 64, p_canvas), "canvas_in": (80, 64, p_canvas_in),
    "canvas2": (80, 64, p_canvas2), "canvas2_in": (80, 64, p_canvas2_in),
    "metal": (80, 64, p_metal), "metal_in": (64, 64, p_metal_in),
    # images etirees
    "cushion": (16, 16, p_cushion), "end": (16, 16, p_end), "roll_end": (8, 8, p_roll_end),
    "rope_h": (16, 4, p_rope_h), "strap": (40, 6, p_strap), "gold": (16, 16, p_gold), "brass": (16, 16, p_brass),
    "door": (16, 28, p_door), "glow_window": (32, 32, p_glow_window), "glow_lantern": (10, 14, p_glow_lantern),
    "glow_crystal": (8, 16, p_glow_crystal), "glow_vial_r": (6, 8, p_glow_vial("e05aa0")),
    "glow_vial_v": (6, 8, p_glow_vial("b05aff")), "glow_vial_g": (6, 8, p_glow_vial("5ae08a")),
    "glow_vial_b": (6, 8, p_glow_vial("5ab0ff")), "glow_flame": (4, 6, p_glow_flame),
    "glass": (6, 6, p_glass), "cork": (4, 4, p_cork), "candle": (4, 8, p_candle), "steel": (3, 16, p_steel),
    "shadow": (8, 8, p_shadow), "medallion": (14, 14, p_medallion), "soot": (16, 16, p_soot),
    "panel_up": (24, 28, p_panel), "panel_low": (28, 12, p_panel),
    "moss": (16, 16, p_moss_tile), "glow_rune": (12, 12, p_glow_rune), "gauge": (12, 12, p_gauge),
    "cut_volute": (24, 16, p_volute),
    # decoupes (alpha 0 / 255 : cubes cut_*)
    "cut_hem": (80, 10, p_hem), "hem_metal": (40, 6, p_hem_metal), "cut_valance": (64, 14, p_valance),
    "cut_curtain": (14, 44, p_curtain), "cut_banner": (32, 56, p_banner), "cut_shield": (14, 18, p_shield),
    "cut_vine": (12, 48, p_vine), "cut_leaves": (16, 16, p_leaves), "cut_flowers": (16, 12, p_flowers),
    # interieur (1.43.0) : ajoutes a la fin (les regions et graines des materiaux precedents ne bougent pas)
    "lambris": (64, 64, p_lambris), "carpet": (20, 64, p_carpet), "bench_front": (40, 8, p_bench_front),
    "cut_herbs": (10, 20, p_herbs), "plan": (16, 12, p_plan), "carte": (16, 12, p_carte), "books": (16, 8, p_books),
    "page": (8, 6, p_page), "glow_orb": (8, 8, p_glow_orb), "tools": (32, 24, p_tools),
    "glow_pane": (12, 16, p_glow_pane),
    # 1.45.0 : rayons biseautes, chapeaux de moyeu boulonnes
    "spoke": (16, 4, p_spoke), "hub_cap": (12, 12, p_hub_cap),
    # 1.48.0 : bois bas salis, jantes et moyeux cercles, ecorce, champignon, fleurs de jardiniere, corde lovee
    "beam_bas": (64, 64, p_beam_bas), "planks_bas": (64, 64, p_planks_bas), "bark": (64, 64, p_bark),
    "rim": (16, 4, p_rim), "hub_u": (12, 8, p_hub_u), "hub_v": (8, 12, p_hub_v), "champignon": (8, 6, p_champignon),
    "cut_flowers_r": (16, 12, p_flowers_r), "cut_coil": (16, 16, p_coil),
}
CUT ={n for n in MATERIALS if n.startswith("cut_")}


PUNCH = {"canvas": (1.35, 1.0), "canvas_in": (1.2, 1.0), "canvas2": (1.3, 1.1), "trim": (1.4, 1.12),
         "gold": (1.4, 1.12), "brass": (1.4, 1.12), "metal": (1.3, 1.0), "iron": (1.3, 1.0)}


WOOD_H = ("planks", "dplanks", "beam_h", "dbeam_h", "chest", "chest_paint", "paint_h", "end", "bench_front", "spoke",
          "beam_bas", "planks_bas")
WOOD_V = ("planks_v", "beam_v", "dbeam_v", "paint_v", "door", "bark")
METALS = ("trim", "gold", "brass", "iron", "copper", "steel", "metal", "metal_in", "hem_metal", "medallion", "hub_cap")
WEAVE = ("canvas", "canvas_in", "canvas2", "canvas2_in", "cloth", "cushion", "roll", "roll_end", "cut_curtain",
         "cut_valance", "cut_hem", "cut_banner", "leather", "strap", "rope_h", "panel_up", "panel_low", "carpet")


def refine(name, nat, seed):
    """Agrandit x TK une region peinte (nat, h x w) et ajoute le detail que la resolution native ne porte pas :
    biseaux d'un pixel (arete haute / gauche eclairee, basse / droite assombrie) a chaque saut de ton, fil du bois,
    trame des tissus, eclats speculaires des metaux, points de broderie dorés (banniere), liseré sombre autour des
    decoupes. La transparence des decoupes est conservee telle quelle."""
    k = TK
    up = nat.repeat(k, 0).repeat(k, 1).astype(float)
    if name.startswith("glow"):
        return np.clip(up, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(seed)
    h, w = nat.shape[:2]
    rgbn = nat[..., :3].astype(float)
    L = rgbn @ np.array([0.3, 0.55, 0.15])
    op = nat[..., 3] > 0
    Lp = np.pad(L, 1, mode="edge")
    opp = np.pad(op, 1, mode="constant", constant_values=False)
    t = 16.0
    gain = np.ones((h * k, w * k))
    rows = lambda m, r: np.repeat(np.repeat(m, k, 0), k, 1) * (np.arange(h * k) % k == r)[:, None]  # noqa: E731
    cols = lambda m, c: np.repeat(np.repeat(m, k, 0), k, 1) * (np.arange(w * k) % k == c)[None, :]  # noqa: E731
    metal = name in METALS
    hi, lo = (0.16, 0.13) if metal else (0.10, 0.08)
    gain += hi * rows(Lp[:-2, 1:-1] < L - t, 0) + 0.6 * hi * cols(Lp[1:-1, :-2] < L - t, 0)
    gain -= lo * rows(Lp[2:, 1:-1] < L - t, k - 1) + 0.6 * lo * cols(Lp[1:-1, 2:] < L - t, k - 1)
    # liseré sombre au bord des decoupes (silhouettes nettes)
    edge = op & ~(opp[:-2, 1:-1] & opp[2:, 1:-1] & opp[1:-1, :-2] & opp[1:-1, 2:])
    if name.startswith("cut_"):
        gain -= 0.14 * np.repeat(np.repeat(edge, k, 0), k, 1)
    hh, ww = h * k, w * k
    if name in WOOD_H or name in WOOD_V:
        # fil du bois : traits sombres fins dans le sens des fibres
        n = hh * ww // 34
        vert = name in WOOD_V
        for _ in range(n):
            j, i = int(rng.integers(hh)), int(rng.integers(ww))
            ln = int(rng.integers(3, 10))
            d = float(rng.uniform(0.07, 0.15))
            if vert:
                gain[j:j + ln, i] -= d
            else:
                gain[j, i:i + ln] -= d
        gain *= 1.0 + rng.uniform(-0.03, 0.03, (hh, ww))
    elif metal:
        # eclats speculaires : sous-pixel haut-gauche des maxima locaux de luminance
        thr = 20 if name == "iron" else 12             # (1.45.0 : fer moins piquete, eclats sur les rivets)
        mx = (L >= Lp[:-2, 1:-1]) & (L >= Lp[2:, 1:-1]) & (L >= Lp[1:-1, :-2]) & (L >= Lp[1:-1, 2:]) & (L > L.mean() + thr)
        spec = np.zeros((hh, ww), bool)
        spec[::k, ::k] = mx
        up[spec, :3] = up[spec, :3] * 0.45 + np.array([255.0, 246.0, 214.0]) * 0.55
        gain *= 1.0 + rng.uniform(-0.02, 0.02, (hh, ww))
    elif name in WEAVE or name.startswith("cut_"):
        jj, ii = np.mgrid[0:hh, 0:ww]
        gain *= 1.0 + 0.012 * np.where((jj + 2 * ii) % 4 < 2, 1.0, -1.0) + rng.uniform(-0.025, 0.025, (hh, ww))
    else:
        gain *= 1.0 + rng.uniform(-0.025, 0.025, (hh, ww))
    if name == "cut_banner":
        # broderie : points en diagonale sur les fils dores (rouge > vert > bleu, clairs et satures)
        c = up[..., :3]
        gold = (c[..., 0] > 150) & (c[..., 0] > c[..., 2] + 60) & (c[..., 1] > c[..., 2] + 20) & (up[..., 3] > 0)
        jj, ii = np.mgrid[0:hh, 0:ww]
        st = ((jj + ii) % 3 == 0)
        gain = np.where(gold & st, gain * 1.14, np.where(gold, gain * 0.95, gain))
    up[..., :3] = up[..., :3] * gain[..., None]
    out = np.clip(up, 0, 255).astype(np.uint8)
    out[..., 3] = nat[..., 3].repeat(k, 0).repeat(k, 1)
    return out


def _punch(a, u0, v0, w, h, ks):
    """Contraste local (autour de la moyenne de la region) et saturation releves : rendu plus riche et plus chaud,
    sans toucher a la transparence des decoupes."""
    kc, ks_ = ks
    reg = a[v0:v0 + h, u0:u0 + w]
    op = reg[..., 3] > 0
    if not op.any():
        return
    c = reg[..., :3].astype(float)
    mean = c[op].mean(0)
    c = mean + (c - mean) * kc
    g = c.mean(-1, keepdims=True)
    c = g + (c - g) * ks_
    c[..., 0] *= 1.03                                 # chaleur
    c[..., 2] *= 0.97
    reg[..., :3] = np.where(op[..., None], np.clip(c, 0, 255), reg[..., :3]).astype(np.uint8)


class Atlas:
    """Atlas d'une caravane (TEX x TEX) peint avec la palette de son theme."""

    def __init__(self, tid):
        set_theme(tid)
        self.tid = tid
        self.regions = {}
        x = y = row = 0
        for name, (w, h, _pa) in MATERIALS.items():
            w, h = w * TK, h * TK
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > TEX:
            raise ValueError("atlas plein (%d)" % (y + row))
        self.used_h = y + row
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["dirt_d"]
        a[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
            u0, v0 = self.regions[name][:2]
            tmp = np.zeros((h, w, 4), np.uint8)
            tmp[..., :3] = V["dirt_d"]
            tmp[..., 3] = 255
            painter(Painter(tmp, 0, 0, w, h, 3900 + i * 41))
            a[v0:v0 + h * TK, u0:u0 + w * TK] = refine(name, tmp, 7100 + i * 13)
            if not name.startswith("glow"):
                _punch(a, u0, v0, w * TK, h * TK, PUNCH.get(name, (1.22, 1.14)))
        self.arr = a
        self.base = a.copy()

    def path(self):
        return os.path.join(ASSETS, "textures/entity/caravane_%s.png" % self.tid)

    def save(self, path=None):
        p = path or self.path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        Image.fromarray(self.arr, "RGBA").save(p)
        with open(p, "rb") as f:
            return f.read()


# ---------------------------------------------------------------- rotations et reperes
def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def rot(x=0.0, y=0.0, z=0.0):
    """Matrice de rotation : d'abord x, puis y, puis z (degres)."""
    return _rz(z) @ _ry(y) @ _rx(x)


def basis(u, v):
    """Matrice dont les colonnes sont u (normalise), v (orthogonalise) et u x v."""
    u = np.array(u, float)
    u /= np.linalg.norm(u)
    v = np.array(v, float)
    v = v - u * np.dot(u, v)
    v /= np.linalg.norm(v)
    return np.column_stack([u, v, np.cross(u, v)])


class Frame:
    """Repere tourne : p_monde = parent(R (p - pivot) + pivot)."""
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


class Bone(fd.Bone):
    pass


def _fkey(b):
    return 0 if b.frame is None else b.frame.id


def _wminy(b):
    if b.frame is None:
        return float(b.lo[1])
    return min(float(b.frame.apply([(b.lo, b.hi)[i][0], (b.lo, b.hi)[j][1], (b.lo, b.hi)[k][2]])[1])
               for i in (0, 1) for j in (0, 1) for k in (0, 1))


def _agroup(bone):
    """Os anime le plus proche (les faces ne se cachent qu'entre boites qui bougent ensemble)."""
    b = bone
    while b is not None:
        if is_anim(b.name):
            return b.name
        b = b.parent
    return ""


class Model(fd.Model):
    """Modele d'une caravane : boites alignees (dans le monde ou dans un repere tourne) + plans, atlas du theme."""

    scale = 1.0     # echelle appliquee a l'export (to_json) : geometrie, origines et pivots

    def __init__(self, tid):
        self.tid = tid
        self.name = "caravane_" + tid
        self.atlas = Atlas(tid)
        self.root = Bone(self.name)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self._names = {}
        self._prop = None
        self.info = {}
        self.in_interior = False        # pieces rapportees declarees pendant l'amenagement : "interior": true

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def uniq(self, name):
        n = self._names.get(name, 0)
        self._names[name] = n + 1
        return name if n == 0 else "%s_%d" % (name, n)

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, frame=None, rot=None, plane=None, flip=False, vflip=False,
            sub=None):
        """Boite (lo, hi) ; frame = repere tourne ; rot = matrice : boite tournee autour de son centre ; plane = axe
        (0, 1, 2) d'un PLAN d'epaisseur 0 (une seule face, celle de l'axe +). sub = sous-rectangle (fu0, fv0, fu1, fv1)
        d'une image ; flip / vflip = miroir."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):
            if k == plane:
                c = (hi[k] + lo[k]) / 2
                lo[k] = hi[k] = c
            elif hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if rot is not None:
            frame = Frame([(lo[k] + hi[k]) / 2 for k in range(3)], rot, frame)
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
        if cut and not name.startswith(("cut_", "glow_cut_")):
            name = ("glow_cut_" + name[4:].lstrip("_")) if name.startswith("glow") else "cut_" + name
        b = fd.Box(bone, name, lo, hi, faces)
        b.idx = len(self.boxes)
        b.frame = frame
        b.plane = plane
        b.flip, b.vflip, b.sub = flip, vflip, sub
        b.prop = self._prop
        b.cover = not cut and plane is None
        b.agroup = _agroup(bone)
        b.interior = in_interior(bone)
        b.hide = set()                  # 1.45.0 : faces declarees cachees (contact paroi / doublage), jamais exportees
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, **kw):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, **kw)

    def rbox(self, bone, name, c, s, mat, R, frame=None, **kw):
        """Boite de centre c et de tailles s (repere local) tournee par R autour de c."""
        fr = Frame(c, R, frame)
        return self.cbox(bone, name, c, s, mat, frame=fr, **kw)

    def fbox(self, bone, name, fr, c, s, mat, **kw):
        """Boite (centre c, tailles s, coordonnees AVANT rotation) dans le repere partage fr."""
        return self.cbox(bone, name, c, s, mat, frame=fr, **kw)

    def plane_xy(self, bone, name, x0, y0, x1, y1, z, mat, **kw):
        return self.box(bone, name, x0, y0, z, x1, y1, z, mat, plane=2, **kw)

    def plane_zy(self, bone, name, z0, y0, z1, y1, x, mat, **kw):
        return self.box(bone, name, x, y0, z0, x, y1, z1, mat, plane=0, **kw)

    def plane_xz(self, bone, name, x0, z0, x1, z1, y, mat, **kw):
        return self.box(bone, name, x0, y, z0, x1, y, z1, mat, plane=1, **kw)

    def sprite(self, bone, name, c, w, h, R, mat, frame=None, **kw):
        """Plan tourne : image w x h (u = colonne 0 de R, v vers le bas = -colonne 1), centre c, face = colonne 2."""
        fr = Frame(c, R, frame)
        return self.box(bone, name, c[0] - w / 2, c[1] - h / 2, c[2], c[0] + w / 2, c[1] + h / 2, c[2], mat,
                        frame=fr, plane=2, **kw)

    def beam(self, bone, name, x0, y0, z0, x1, y1, z1, frame=None, dark=False, end="end", **kw):
        """Poutre : fil du bois le long de son plus grand axe, bouts en bois de bout."""
        s = [abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]
        ax = int(np.argmax(s))
        h, v = ("dbeam_h", "dbeam_v") if dark else ("beam_h", "beam_v")
        if ax == 0:
            mat = {"+z": h, "-z": h, "+y": h, "-y": h, "+x": end, "-x": end}
        elif ax == 1:
            mat = {"+z": v, "-z": v, "+x": v, "-x": v, "+y": end, "-y": end}
        else:
            mat = {"+x": h, "-x": h, "+y": v, "-y": v, "+z": end, "-z": end}
        return self.box(bone, name, x0, y0, z0, x1, y1, z1, mat, frame=frame, **kw)

    def seg(self, bone, name, a, b, w, d, mat, up=(0, 1, 0), ext=0.0, frame=None):
        """Poutre tournee de a vers b (section : w le long de `up` orthogonalise, d en travers), prolongee de ext."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = b - a
        L = float(np.linalg.norm(u))
        u /= L
        upv = np.asarray(up, float)
        if abs(np.dot(upv, u) / np.linalg.norm(upv)) > 0.98:
            upv = np.array([1.0, 0, 0]) if abs(u[0]) < 0.9 else np.array([0, 0, 1.0])
        R = basis(u, upv)
        c = (a + b) / 2
        if isinstance(mat, str) and mat in ("beam", "dbeam"):
            k = "d" if mat == "dbeam" else ""
            mat = {"+x": "end", "-x": "end", "all": k + "beam_h"}
        return self.rbox(bone, name, c, (L + 2 * ext, w, d), mat, R, frame=frame)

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
        for jb, f in enumerate(fs_b):
            buckets.setdefault(self._bk(f), []).append((jb, f))
        out = []
        for ja, fa in enumerate(fs_a):
            fk, k, q = self._bk(fa)
            for d in (-1, 0, 1):
                for jb, fb in buckets.get((fk, k, q + d), ()):
                    if fb[7] is fa[7] or (same and jb <= ja):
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
        """Retire les faces cachees puis ecarte (de 1/64 a 1/16) les faces paralleles en conflit, repere par repere."""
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
                    if getattr(b, "fixed", False):
                        continue
                    k, s = f[0], f[1]
                    contact = b.plane is None and any(
                        c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                        and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                        for dd in (-1, 0, 1) for c in buckets.get((_fkey(b), k, int(math.floor(f[2] * 64)) + dd), ()))
                    if self._moves.get(id(b), 0) >= 6:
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
        """Paires de faces paralleles en conflit entre boites de reperes DIFFERENTS : on pousse vers l'exterieur la
        face de la plus petite boite (un plan se deplace en bloc) pour un ecart de 1/32."""
        fs = self._wfaces()
        prs = [(f, g, dd) for f, g, dd in DA.parallel_pairs(fs, gap=SAFE_GAP)]
        done = set()
        n = 0
        for f, g, dd in prs:
            if id(f["b"]) in done or id(g["b"]) in done:
                continue
            if np.dot(f["n"], g["n"]) < 0 and float(np.dot(f["n"], g["centre"] - f["centre"])) >= MIN_GAP * 1.05:
                continue                      # faces en vis-a-vis separees par assez de vide : pas un defaut
            cands = []
            for a, o in ((f, g), (g, f)):
                b = a["b"]
                vol = float(np.prod(np.maximum(b.hi - b.lo, 1e-3)))
                cands.append((getattr(b, "fixed", False), b.frame is None, vol, b.idx, a, o))
            cands.sort(key=lambda c: c[:4])
            for _f, _w, _v, _i, a, o in cands:
                b = a["b"]
                if getattr(b, "_xmoves", 0) >= 4:
                    continue
                k, s = fd._axis(a["key"])
                na = a["n"]
                gap = float(np.dot(na, a["centre"]) - np.dot(na, o["centre"]))
                old = (b.lo.copy(), b.hi.copy())
                if np.dot(na, o["n"]) < 0 and gap < 0:
                    # vis-a-vis trop proches : on recule la face (la boite retrecit, le plan recule)
                    g_ = 1.0 / 32 + gap
                    if b.plane is not None:
                        b.lo[k] -= s * g_
                        b.hi[k] -= s * g_
                    elif s > 0:
                        b.hi[k] -= g_
                    else:
                        b.lo[k] += g_
                    if b.plane is None and b.hi[k] - b.lo[k] < MIN_TH - 1e-9:
                        b.lo, b.hi = old
                        continue
                elif b.plane is not None:
                    delta = (1.0 / 32 - gap) if gap >= 0 else -(1.0 / 32 + gap)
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
                if _wminy(b) < -1e-6:
                    b.lo, b.hi = old
                    continue
                done.add(id(b))
                b._xmoves = getattr(b, "_xmoves", 0) + 1
                n += 1
                break
        if verbose and prs:
            print("  cross_resolve: %d paires, %d faces deplacees" % (len(prs), n))
        return n

    def resolve_all(self, verbose=False):
        for it in range(10):
            self.resolve(verbose=verbose)
            if not self.cross_resolve(verbose=verbose):
                return
        self.resolve(verbose=verbose)

    def _cull(self):
        """Retire les faces cachees : face contenue dans une autre boite pleine du meme repere ET du meme os anime, qui
        depasse du cote de la normale. Une boite du groupe interieur peut cacher une face exterieure (1.45.0) : elle
        n'est omise que camera dehors porte fermee, la coque est alors close (audit COQUE sans l'interieur)."""
        n = 0
        groups = {}
        for b in self.boxes:
            if b.cover:
                groups.setdefault((_fkey(b), b.agroup), []).append(b)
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
            b.culled = {key for key in b.hide if b.faces[key] is not None}
            grid = grids.get((_fkey(b), b.agroup), {})
            for key in KEYS:
                if b.faces[key] is None or key in b.culled:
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

    def cull_more(self):
        """Faces cachees, passe finale (1.45.0, apres le resolveur) : en plus de _cull, une face est retiree si
        (a) l'UNION de plusieurs boites pleines du meme repere et du meme os anime, collees ou traversant son plan et
        depassant du cote de la normale, la recouvre entierement (calcul exact par decoupage en cellules), ou
        (b) une seule boite pleine d'un AUTRE repere (tournee) du meme os anime contient la face et la tranche de
        0.002 devant elle (8 points : une boite est convexe). Renvoie le nombre de faces retirees en plus."""
        e = 1e-7
        covers = [c for c in self.boxes if c.cover]
        same = {}
        for c in covers:
            same.setdefault((_fkey(c), c.agroup), []).append(c)
        obbs = {}
        for c in covers:
            if c.frame is None:
                R, ctr = np.eye(3), (c.lo + c.hi) / 2
            else:
                R, ctr = c.frame.Rw(), c.frame.apply((c.lo + c.hi) / 2)
            obbs[id(c)] = (R, np.asarray(ctr, float), (c.hi - c.lo) / 2)
        by_group = {}
        for c in covers:
            by_group.setdefault(c.agroup, []).append(c)

        def union_covers(rect, rects):
            (a0, a1), (b0, b1) = rect
            for (x0, x1, y0, y1) in rects:
                if x0 <= a0 + e and x1 >= a1 - e and y0 <= b0 + e and y1 >= b1 - e:
                    return True
            xs = sorted({a0, a1} | {v for r in rects for v in r[:2] if a0 < v < a1})
            ys = sorted({b0, b1} | {v for r in rects for v in r[2:] if b0 < v < b1})
            for i in range(len(xs) - 1):
                xm = (xs[i] + xs[i + 1]) / 2
                if xs[i + 1] - xs[i] < 1e-6:
                    continue
                for j in range(len(ys) - 1):
                    if ys[j + 1] - ys[j] < 1e-6:
                        continue
                    ym = (ys[j] + ys[j + 1]) / 2
                    if not any(x0 <= xm <= x1 and y0 <= ym <= y1 for (x0, x1, y0, y1) in rects):
                        return False
            return True

        n = 0
        for b in self.boxes:
            for key in KEYS:
                if b.faces[key] is None or key in b.culled:
                    continue
                k, s = fd._axis(key)
                o = [j for j in range(3) if j != k]
                p = b.hi[k] if s > 0 else b.lo[k]
                rect = ((b.lo[o[0]], b.hi[o[0]]), (b.lo[o[1]], b.hi[o[1]]))
                rects = []
                for c in same.get((_fkey(b), b.agroup), ()):
                    if c is b:
                        continue
                    if not (c.lo[k] - e <= p <= c.hi[k] + e):
                        continue
                    if not ((c.hi[k] > p + 1e-4) if s > 0 else (c.lo[k] < p - 1e-4)):
                        continue
                    x0, x1 = max(c.lo[o[0]], rect[0][0]), min(c.hi[o[0]], rect[0][1])
                    y0, y1 = max(c.lo[o[1]], rect[1][0]), min(c.hi[o[1]], rect[1][1])
                    if x1 - x0 > 1e-6 and y1 - y0 > 1e-6:
                        rects.append((x0, x1, y0, y1))
                if rects and union_covers(rect, rects):
                    b.culled.add(key)
                    n += 1
                    continue
                # (b) une boite tournee (autre repere) qui contient la face
                pts = []
                for ua in (0, 1):
                    for va in (0, 1):
                        q = np.zeros(3)
                        q[k] = p
                        q[o[0]] = rect[0][ua]
                        q[o[1]] = rect[1][va]
                        pts.append(q)
                nl = np.zeros(3)
                nl[k] = s * 0.002
                pts += [q + nl for q in pts]
                if b.frame is not None:
                    pts = [b.frame.apply(q) for q in pts]
                P = np.array(pts)
                lo_w, hi_w = P.min(0), P.max(0)
                for c in by_group.get(b.agroup, ()):
                    if c is b or _fkey(c) == _fkey(b):
                        continue
                    R, ctr, half = obbs[id(c)]
                    rad = float(np.linalg.norm(half))
                    if np.any(lo_w > ctr + rad) or np.any(hi_w < ctr - rad):
                        continue
                    loc = (P - ctr) @ R
                    if np.all(np.abs(loc) <= half + 1e-6):
                        b.culled.add(key)
                        n += 1
                        break
        return n

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode != "stretch":
            U, Vv, rw, rh = self.atlas.regions[mat]
            ppb = PPB * TK
            out = []
            for (ax, sg), R0, RW in ((UVAX[key][0], U, rw), (UVAX[key][1], Vv, rh)):
                start = b.lo[ax] if sg > 0 else b.hi[ax]
                w = (b.hi[ax] - b.lo[ax]) * ppb
                off = (sg * start * ppb) % RW
                if w >= RW:
                    off, w = 0, RW
                elif off + w > RW:
                    off = RW - w
                out.append((R0 + off, R0 + off + w))
            return [round(out[0][0], 4), round(out[1][0], 4), round(out[0][1], 4), round(out[1][1], 4)]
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

    def to_json(self, png, lod=False):
        """Export .bbmodel. 1.45.0 (contrat de docs/CARAVANES.md, « Optimisation (1.45.0) ») : une face CACHEE
        (b.culled) n'est pas ecrite (cle absente : la face opposee reste simple face) ; une ouverture voulue (face
        None : plans, panneaux ouverts) garde "texture": null. Un element sans aucune face dessinee n'est pas ecrit.
        Les elements du groupe interieur (sauf glow* / cut_*) sont nommes lit_*. lod = modele de niveau de detail :
        nom caravane_<id>_lod, meme texture (meme nom, meme ordre), sans l'image embarquee (le moteur lit le .png)."""
        elements = []

        K = 16.0 * self.scale             # echelle d'export (les UV restent celles du modele a l'echelle 1)

        def bb(p):
            return [round(-p[0] * K, 4), round(p[1] * K, 4), round(-p[2] * K, 4)]

        def group(bone):
            children = []
            for b in bone.boxes:
                frm = [round(-b.hi[0] * K, 4), round(b.lo[1] * K, 4), round(-b.hi[2] * K, 4)]
                to = [round(-b.lo[0] * K, 4), round(b.hi[1] * K, 4), round(-b.lo[2] * K, 4)]
                c = (b.lo + b.hi) / 2
                euler = None
                if b.frame is not None:
                    cw = b.frame.apply(c)
                    ob = bb(cw)
                    half = (b.hi - b.lo) * K / 2
                    frm = [round(ob[0] - half[0], 4), round(ob[1] - half[1], 4), round(ob[2] - half[2], 4)]
                    to = [round(ob[0] + half[0], 4), round(ob[1] + half[1], 4), round(ob[2] + half[2], 4)]
                    euler = [round(float(x), 4) for x in GG.matrix_to_euler_zyx(GG.to_bb_rot(b.frame.Rw()))]
                    c = cw
                faces = {}
                for key in KEYS:
                    if b.faces[key] is None:
                        faces[FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    elif key not in b.culled:
                        faces[FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                if not any(f["texture"] is not None for f in faces.values()):
                    continue
                name = b.name
                if b.interior and not name.startswith(("glow", "cut_", "lit")):
                    name = "lit_" + name
                u = self._uuid()
                el = {"name": name, "box_uv": False, "rescale": False, "locked": False,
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
        tname = "%s.png" % self.name
        texture = {"path": "", "name": tname, "folder": "entity", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": not lod, "saved": True,
                   "uuid": self._uuid(),
                   "relative_path": "../src/main/resources/assets/medievalships/textures/entity/" + tname}
        if not lod:
            texture["source"] = "data:image/png;base64," + base64.b64encode(png).decode()
        name = self.name + ("_lod" if lod else "")
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": name,
                "model_identifier": name, "visible_box": [10, 6, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}


# ---------------------------------------------------------------- primitives
WHEEL_R0 = _ry(90.0)          # plan de roue local x-y -> plan monde z-y (axe local z -> axe monde +x)


# 1.48.0 : moyeu frette (bandes de fer pres des bouts, bague du theme au milieu) sur ses quatre flancs
HUB_MATS = {"all": "dbeam_h", "+z": "end", "-z": "end", "+x": "hub_u", "-x": "hub_u", "+y": "hub_v", "-y": "hub_v"}


def wheel_reach(r, rim, n_rim, phase):
    """Distance (verticale, vers le bas) du moyeu au point le plus bas de la jante polygonale."""
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    low = 0.0
    for i in range(n_rim):
        a = math.radians(phase + i * da)
        c = np.array([r * math.cos(a), r * math.sin(a)])
        t = np.array([-math.sin(a), math.cos(a)])
        n = np.array([math.cos(a), math.sin(a)])
        for st in (-1, 1):
            for sn in (-1, 1):
                q = c + t * st * seg / 2 + n * sn * rim / 2
                low = min(low, q[1])
    return -low


def wheel(m, parent, bname, hub, r, rim=0.11, th=0.19, n_rim=14, spokes=10, hub_r=0.2, hub_len=0.3,
          spoke_w=0.07, spoke_d=0.124, phase=0.0, outward=1, n_back=9):
    """Roue a RAYONS dans le plan z-y (axe x) : os bname (pivot = moyeu). Jante de n_rim troncons (n_rim pair,
    epaisseurs alternees th -+ 0.02, bandage de fer a l'exterieur), rayons en relief sur un fond sombre (n_back
    plaques sur trois niveaux : jamais de fentes sur ce qui est derriere la roue), moyeu octogonal (deux carres a 45
    deg), bague de fer et chapeau du theme cote exterieur (outward = signe de x de l'exterieur).
    Niveaux (demi-epaisseurs, de part et d'autre du plan median) : jante 0.085 / 0.105, rayons 0.062, fond entre
    -0.044 et +0.036 (6 faces distinctes de 0.016), moyeu H / H - 0.05, chapeau H - 0.03 / H + 0.05."""
    assert n_rim % 2 == 0 and n_back % 3 == 0
    hub = np.asarray(hub, float)
    if LOD:
        return wheel_lod(m, parent, bname, hub, r, rim, th, n_rim, spokes, hub_r, hub_len, spoke_w, spoke_d, phase,
                         outward)
    b = m.bone(bname, parent, pivot=tuple(hub))
    R0 = WHEEL_R0
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    for i in range(n_rim):
        a = phase + i * da
        cc = hub + R0 @ np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0])
        t = th + (0.02 if i % 2 else -0.02)
        m.rbox(b, "%s_jante%d" % (bname, i), cc, (seg, rim, t),
               {"all": "dbeam_h", "-y": "iron", "+x": "end", "-x": "end", "+z": "rim", "-z": "rim"}, R0 @ _rz(a + 90.0))
    hh = hub_r * 0.8
    r0 = max(hh - 0.03, spoke_w / 2 / math.tan(math.pi / spokes) + 0.004)
    L = r - r0
    sp = phase + 180.0 / spokes
    for i in range(spokes):
        ang = sp + i * 360.0 / spokes
        a = math.radians(ang)
        rm = (r0 + r) / 2
        cc = hub + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        m.rbox(b, "%s_rayon%d" % (bname, i), cc, (L, spoke_w, spoke_d), "spoke", R0 @ _rz(ang))
        # 1.48.0 : rayon effile, pied plus fort (0.04 de plus de chaque cote) sur le premier tiers depuis le moyeu
        Lf = 0.34 * L
        cf = hub + R0 @ np.array([(r0 + Lf / 2) * math.cos(a), (r0 + Lf / 2) * math.sin(a), 0])
        # vrille de 2.5 deg autour de son axe : les pieds voisins se chevauchent pres du moyeu, leurs faces avant /
        # arriere ne sont jamais paralleles (comme les barres du niveau de detail)
        m.rbox(b, "%s_rayon_pied%d" % (bname, i), cf, (Lf, spoke_w + 0.04, spoke_d + 0.04),
               {"all": "spoke", "+x": "end", "-x": "end"}, R0 @ _rz(ang) @ _rx(2.5))
    # fond sombre : plaques rectangulaires (une par secteur de 360/n_back), trois niveaux en alternance ; deux plaques
    # du meme niveau sont a 120 deg (jamais superposees) ; le moyeu couvre leurs bords interieurs
    ro = r - rim / 2 + 0.027
    hw = ro * math.tan(math.pi / n_back) + 0.004
    ri = hw / math.tan(math.radians(60.0)) + 0.012
    assert math.hypot(ro, hw) < r + rim / 2 - 0.01, "fond de roue trop grand"
    assert hh >= ri + 0.015, "moyeu trop petit pour le fond (%.3f < %.3f)" % (hh, ri + 0.015)
    levels = ((-0.0425, -0.0085), (-0.0255, 0.0255), (0.0085, 0.0425))
    beta = sp + 2.5
    for j in range(n_back):
        ang = beta + j * 360.0 / n_back
        a = math.radians(ang)
        z0, z1 = levels[j % 3]
        zc = (z0 + z1) / 2 * outward
        rc = (ri + ro) / 2
        cc = hub + R0 @ np.array([rc * math.cos(a), rc * math.sin(a), zc])
        m.rbox(b, "%s_fond%d" % (bname, j), cc, (ro - ri, 2 * hw, z1 - z0), "shadow", R0 @ _rz(ang))
    angs = [(sp + i * 360.0 / spokes) % 45.0 for i in range(spokes)] + \
           [(beta + j * 360.0 / n_back) % 45.0 for j in range(n_back)] + \
           [(phase + i * da + 90.0) % 45.0 for i in range(n_rim)]
    phi = max((k * 0.5 for k in range(90)), key=lambda f: min(min(abs(f - x), 45.0 - abs(f - x)) for x in angs))
    H = hub_len / 2
    m.rbox(b, "%s_moyeu" % bname, hub, (hub_r * 1.6, hub_r * 1.6, hub_len), HUB_MATS,
           R0 @ _rz(phi + 45.0))
    m.rbox(b, "%s_moyeu2" % bname, hub, (hub_r * 1.6, hub_r * 1.6, hub_len - 0.1), HUB_MATS,
           R0 @ _rz(phi))
    m.rbox(b, "%s_chapeau" % bname, hub + np.array([outward * (H + 0.01), 0, 0]), (hub_r * 1.1, hub_r * 1.1, 0.08),
           {"all": "trim", ("+z" if outward > 0 else "-z"): "hub_cap"}, R0 @ _rz(phi + 22.5))
    return b


def wheel_lod(m, parent, bname, hub, r, rim, th, n_rim, spokes, hub_r, hub_len, spoke_w, spoke_d, phase, outward):
    """Roue du niveau de detail (1.45.0) : memes os, pivot, epaisseurs et materiaux que wheel(), mais jante de 12
    troncons (un troncon a plat en bas, rayon ajuste : meme point bas, donc meme contact au sol), 8 rayons en 4
    barres diametrales, fond sombre en trois plaques diametrales, un seul cube de moyeu et le chapeau : 21 cubes au
    lieu de 34 a 38."""
    b = m.bone(bname, parent, pivot=tuple(hub))
    R0 = WHEEL_R0
    n = 12
    da = 360.0 / n
    ph = 270.0 % da
    rl = r + wheel_reach(r, rim, n_rim, phase) - wheel_reach(r, rim, n, ph)
    seg = 2 * rl * math.tan(math.radians(da / 2)) + rim * 0.9
    for i in range(n):
        a = ph + i * da
        cc = hub + R0 @ np.array([rl * math.cos(math.radians(a)), rl * math.sin(math.radians(a)), 0])
        t = th + (0.02 if i % 2 else -0.02)
        m.rbox(b, "%s_jante%d" % (bname, i), cc, (seg, rim, t),
               {"all": "dbeam_h", "-y": "iron", "+x": "end", "-x": "end", "+z": "rim", "-z": "rim"}, R0 @ _rz(a + 90.0))
    sp = phase + 180.0 / spokes
    ns = 8
    for i in range(ns // 2):
        # deux rayons opposes = une barre qui traverse le moyeu ; barres vrillees de -3 a +3 deg autour de leur axe :
        # leurs faces avant / arriere, qui se croisent dans le moyeu, ne sont jamais paralleles
        ang = sp + i * 360.0 / ns
        m.rbox(b, "%s_rayon%d" % (bname, i), hub, (2 * rl, spoke_w, spoke_d), "spoke",
               R0 @ _rz(ang) @ _rx(2.0 * i - 3.0))
    # fond : trois plaques diametrales a 60 deg, dans l'axe des troncons de la jante, sur les trois niveaux du fond
    # complet (six plans distincts de 0.017) ; leur reunion couvre ro / cos(a) a a deg de l'axe le plus proche, donc
    # le bord interieur de la jante (polygone de 12 cotes) ; leurs coins (1.155 ro) tombent au milieu des troncons,
    # dans la jante
    ri = (rl - rim / 2) / math.cos(math.radians(da / 2))
    ro = min(ri + 0.006, (rl + rim / 2 - 0.004) / (2 / math.sqrt(3)))
    assert ro / math.cos(math.radians(da / 2)) > ri and ro > rl - rim / 2, "fond de roue LOD trop petit"
    hw = ro * math.tan(math.radians(30.0))
    for j, (z0, z1) in enumerate(((-0.0425, -0.0085), (-0.0255, 0.0255), (0.0085, 0.0425))):
        zc = (z0 + z1) / 2 * outward
        m.rbox(b, "%s_fond%d" % (bname, j), hub + R0 @ np.array([0.0, 0.0, zc]), (2 * ro, 2 * hw, z1 - z0), "shadow",
               R0 @ _rz(ph + 60.0 * j))
    H = hub_len / 2
    m.rbox(b, "%s_moyeu" % bname, hub, (hub_r * 1.6, hub_r * 1.6, hub_len), HUB_MATS,
           R0 @ _rz(sp + 52.0))
    m.rbox(b, "%s_chapeau" % bname, hub + np.array([outward * (H + 0.01), 0, 0]), (hub_r * 1.1, hub_r * 1.1, 0.08),
           {"all": "trim", ("+z" if outward > 0 else "-z"): "hub_cap"}, R0 @ _rz(sp + 29.5))
    return b


def octo(m, bone, name, a, b, r, side, ends, inset=1.0 / 32, extra_rot=0.0, lod_full=False):
    """Prisme octogonal de a a b (rayon r) : deux boites a 45 deg l'une de l'autre, la seconde raccourcie de inset a
    chaque bout (faces des bouts jamais coplanaires). Niveau de detail : une seule boite, sauf lod_full."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = b - a
    L = float(np.linalg.norm(u))
    u /= L
    ref = np.array([0, 1.0, 0]) if abs(u[1]) < 0.9 else np.array([1.0, 0, 0])
    c = (a + b) / 2
    s = 2 * r * math.cos(math.pi / 8)
    out = []
    for k, ang in enumerate((extra_rot, extra_rot + 45.0)):
        if LOD and k == 1 and not lod_full:
            break                       # niveau de detail : prisme carre (un seul cube)
        v = ref - u * np.dot(ref, u)
        v /= np.linalg.norm(v)
        w = np.cross(u, v)
        A = math.radians(ang)
        v2 = v * math.cos(A) + w * math.sin(A)
        R = basis(u, v2)
        out.append(m.rbox(bone, "%s_%d" % (name, k), c, (L - 2 * inset * k, s, s),
                          {"all": side, "+x": ends, "-x": ends}, R))
    return out


def chest(m, bone, name, c, size, yaw=0.0, mat="chest", band="trim", lock=True, lid=True):
    """Coffre pose (c = centre du dessous) : caisse, couvercle debordant, dessus bombe, deux bandes de ferrure,
    serrure ; yaw en degres autour de y (0 : face avant vers +z). Ecarts entre faces paralleles >= 0.02 (audit).
    Renvoie le repere ; chest_tops(size) donne les hauteurs du couvercle et du bombe."""
    c = np.asarray(c, float)
    sx, sy, sz = size
    R = _ry(yaw)
    fr = Frame(c, R)
    hb = sy * (0.72 if lid else 1.0)
    m.fbox(bone, name, fr, c + np.array([0, hb / 2, 0]), (sx, hb, sz), {"all": mat, "+y": mat})
    top = hb
    if lid:
        lt, bt = chest_tops(size)
        m.fbox(bone, name + "_couvercle", fr, c + np.array([0, (hb + lt) / 2, 0]), (sx + 0.04, lt - hb, sz + 0.04), mat)
        hbb = 0.36 * (sy - hb)
        m.fbox(bone, name + "_bombe", fr, c + np.array([0, bt - hbb / 2, 0]), (sx - 0.04, hbb, sz - 0.08), mat)
        top = bt
    for k, fx in enumerate((-0.3, 0.3)):
        y0, y1 = 0.04, top + 0.025
        m.fbox(bone, "%s_bande%d" % (name, k), fr, c + np.array([fx * sx, (y0 + y1) / 2, 0]),
               (0.05, y1 - y0, sz + 0.09), band)
    if lock:
        m.fbox(bone, name + "_serrure", fr, c + np.array([0, hb, sz / 2 + 0.0125]), (0.08, 0.1, 0.065), band)
    return fr


def bale(m, bone, name, c, size, mat="canvas", rope="rope_h", sink=0.04, ropes=(-0.28, 0.28)):
    """Ballot de toile (1.44.0, remplace les malles et coffres) : c = (x, dessus du support, z), enfonce de sink ;
    corps, dessus bombe, renflement au milieu de la hauteur et cordes en travers (x, aux z c + f * size[2] pour f de
    ropes), qui partent a 0.05 au-dessus du support (au-dessus des bandes d'une caisse dessous). Ecarts entre faces
    paralleles >= 0.02 (audit) si size[1] >= sink + 0.17 et size[2] >= 0.36. Renvoie le y du dessus du bombe."""
    x, y, z = c
    sx, sy, sz = size
    y0 = y - sink
    yt = y0 + sy + 0.035
    m.box(bone, name, x - sx / 2, y0, z - sz / 2, x + sx / 2, y0 + sy, z + sz / 2, mat)
    m.box(bone, name + "_bombe", x - sx / 2 + 0.03, y0 + sy - 0.01, z - sz / 2 + 0.03, x + sx / 2 - 0.03, yt,
          z + sz / 2 - 0.03, mat)
    if not LOD:
        m.box(bone, name + "_renfle", x - sx / 2 - 0.02, y + 0.07, z - sz / 2 - 0.02, x + sx / 2 + 0.02,
              y0 + sy - 0.05, z + sz / 2 + 0.02, mat)
    for k, dz in enumerate(f * sz for f in ropes):
        m.box(bone, "%s_corde%d" % (name, k), x - sx / 2 - 0.04, y + 0.05, z + dz - 0.025, x + sx / 2 + 0.04, yt + 0.02,
              z + dz + 0.025, rope)
    return yt


def chest_tops(size):
    """(dessus du couvercle, dessus du bombe) d'un coffre de taille size, relatifs au dessous."""
    sx, sy, sz = size
    hb = 0.72 * sy
    return hb + 0.8 * (sy - hb), sy + 0.08 * (sy - hb)


def roll(m, bone, name, a, b, r, mat="roll", ends="roll_end", straps=(0.25, 0.75), strap="leather"):
    """Couverture roulee / rouleau (axe a -> b) avec sangles."""
    out = octo(m, bone, name, a, b, r, mat, ends)
    a, b = np.asarray(a, float), np.asarray(b, float)
    for k, t in enumerate(straps):
        p = a + (b - a) * t
        d = (b - a) / np.linalg.norm(b - a)
        octo(m, bone, "%s_sangle%d" % (name, k), p - d * 0.035, p + d * 0.035, r + 0.028, strap, strap)
    return out


def lantern(m, parent, bname, hook, drop=0.12, w=0.22, gh=0.27, metal="trim", glass="glow_lantern", stem=True):
    """Lanterne suspendue : os bname (pivot = crochet), tige, anneau, chapeau en deux gradins, montants, vitre
    lumineuse (glow), socle et pointe. Renvoie (os, centre lumineux)."""
    x, y, z = hook
    b = m.bone(bname, parent, pivot=(x, y, z))
    yt = y - drop
    if stem:
        m.box(b, bname + "_tige", x - 0.02, yt - 0.02, z - 0.02, x + 0.02, y + 0.02, z + 0.02, "iron")
    m.cbox(b, bname + "_anneau", (x, yt - 0.035, z), (0.13, 0.07, 0.13), "iron")
    yc = yt - 0.05
    m.cbox(b, bname + "_pointe", (x, yc - 0.03, z), (w * 0.3, 0.06, w * 0.3), metal)
    m.cbox(b, bname + "_chapeau", (x, yc - 0.085, z), (w * 0.8, 0.05, w * 0.8), metal)
    m.cbox(b, bname + "_toit", (x, yc - 0.135, z), (w + 0.05, 0.05, w + 0.05), metal)
    yg1 = yc - 0.16
    yg0 = yg1 - gh
    t = 0.04
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(b, "%s_montant_%d%d" % (bname, sx > 0, sz > 0), x + sx * w / 2 - (t if sx > 0 else 0), yg0,
                  z + sz * w / 2 - (t if sz > 0 else 0), x + sx * w / 2 + (0 if sx > 0 else t), yg1,
                  z + sz * w / 2 + (0 if sz > 0 else t), metal)
    m.box(b, "glow_" + bname + "_vitre", x - w / 2 + 0.02, yg0 - 0.02, z - w / 2 + 0.02, x + w / 2 - 0.02,
          yg1 + 0.02, z + w / 2 - 0.02, glass)
    m.cbox(b, bname + "_socle", (x, yg0 - 0.025, z), (w + 0.04, 0.05, w + 0.04), metal)
    m.cbox(b, bname + "_goutte", (x, yg0 - 0.08, z), (w * 0.35, 0.06, w * 0.35), metal)
    return b, (x, (yg0 + yg1) / 2, z)


def bracket(m, bone, name, a, b, w=0.08):
    """Potence de fer (barre de a a b)."""
    return m.seg(bone, name, a, b, w, w, "iron")


def potence(m, bone, name, root, axis, sgn, L, drop=0.26, up=False, mat="iron", top=0.05, pw=0.06):
    """Potence de fer forge a volutes dans le plan vertical de l'axe `axis` ('x' ou 'z') : sort du mur au point root
    (root[axe] = face du mur, root[1] = dessus du bras) dans le sens sgn, sur la longueur L. Platine (enfoncee de
    0.01 dans le mur), bras carre, pommeau en bout ; jambe de force et volutes peintes sur un plan decoupe
    (cut_volute) dans le triangle sous le bras (au-dessus si up) : aucune enclave de fond entre des pleins.
    Renvoie le point d'accroche (dessous du bras, a 0.10 du bout) ; l'anneau de la lanterne y mord dans le bras."""
    a = 0 if axis == "x" else 2
    o = 2 if a == 0 else 0
    r = np.asarray(root, float)
    y = float(r[1])

    def P(al, yy, pp):
        p = np.zeros(3)
        p[a] = r[a] + sgn * al
        p[1] = yy
        p[o] = r[o] + pp
        return p

    def B(nm, al0, al1, y0, y1, pp):
        p0, p1 = P(al0, y0, -pp), P(al1, y1, pp)
        m.box(bone, nm, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], mat)
    ylo, yhi = (y - 0.10, y + drop + 0.04) if up else (y - drop - 0.04, y + top)
    B(name + "_platine", -0.01, 0.035, ylo, yhi, pw)
    B(name + "_bras", 0.01, L, y - 0.05, y, 0.035)
    B(name + "_pommeau", L - 0.02, L + 0.06, y - 0.03, y + 0.025, 0.055)
    yv0, yv1 = (y - 0.01, y + drop) if up else (y - drop, y - 0.04)
    v0, v1 = P(0.03, yv0, 0), P(0.62 * L, yv1, 0)
    fl = (sgn > 0) if a == 0 else (sgn < 0)
    if a == 0:
        m.plane_xy(bone, name + "_volute", v0[0], yv0, v1[0], yv1, r[2], "cut_volute", flip=fl, vflip=up)
    else:
        m.plane_zy(bone, name + "_volute", v0[2], yv0, v1[2], yv1, r[0], "cut_volute", flip=fl, vflip=up)
    return tuple(float(v) for v in P(L - 0.11, y - 0.05, 0))


def attach(m, bone, item, pos, size, fallback=None, block=True, rot=(0.0, 0.0, 0.0), light=None, hang=False,
           state=None, hook=None, support=True):
    """Objet rapporte (vanilla / mod) : os, id, position du CENTRE DU DESSOUS du bloc (repere de construction),
    taille du bloc entier (arete, repere de construction), rotation (degres, repere de construction, matrice
    Rz . Ry . Rx comme le moteur) ; hook = crochet d'une piece pendue (debut de la chaine vanilla)."""
    a = dict(bone=bone, item=item, fallback=fallback, block=block, pos=tuple(float(v) for v in pos), size=float(size),
             rot=tuple(float(v) for v in rot), light=light, hang=hang, state=state, hook=hook, support=support,
             interior=bool(getattr(m, "in_interior", False)))
    m.info.setdefault("attachments", []).append(a)
    return a


def hang_lantern(m, parent, bname, hook, size=0.8, chain=0.04):
    """Lanterne pendue au crochet hook (os bname, pivot = crochet) selon m.info["lantern"] : lanterne vanilla
    rapportee (anneau de fer dans l'os, chaine vanilla dessinee en jeu jusqu'au crochet, halo) ou lanterne du
    modele (arcanique : armature doree, verre lumineux, flamme) avec un halo seul. Renvoie le centre lumineux."""
    cfg = m.info.get("lantern", {})
    x, y, z = hook
    if cfg.get("model"):
        # l'anneau de la lanterne mord de 0.01 dans le bras (pas de tige : aucune fente entre bras et lanterne)
        w = 0.28 * size / 0.8
        b, lp = lantern(m, parent, bname, (x, y + 0.01, z), drop=0.0, w=w, gh=w * 1.12, stem=False,
                        metal=cfg.get("metal", "gold"), glass=cfg.get("glass", "glow_lantern"))
        # halo seul (item null ici, "minecraft:air" dans le descripteur) ; la taille regle le rayon du halo
        attach(m, bname, None, lp, 1.3 * w, light=cfg.get("light", "violette"))
    else:
        b = m.bone(bname, parent, pivot=(x, y, z))
        m.box(b, bname + "_anneau", x - 0.055, y - 0.06, z - 0.055, x + 0.055, y + 0.01, z + 0.055, "iron")
        pos = (x, y - 0.06 - chain - size, z)
        attach(m, bname, cfg.get("item", "minecraft:lantern"), pos, size, fallback=cfg.get("fallback"),
               light=cfg.get("light", "chaude"), hang=True, state={"hanging": "true"}, hook=(x, y - 0.03, z))
        lp = (x, pos[1] + 4.5 / 16 * size, z)
    m.info.setdefault("lights", []).append(lp)
    return lp


# ---------------------------------------------------------------- rendu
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


def faces_of(model):
    return DA.faces_of(model)


def quads(model, faces=None):
    fs = faces if faces is not None else DA.faces_of(model)
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in fs]


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30), faces=None):
    return DL.render(quads(model, faces), np.asarray(tex).astype(float), W, H, eye, target, fov=fov,
                     ortho=ortho, bg=bg)


def cam(pts, yaw=-20.0, pitch=26.0, fov=26.0, zoom=0.86, cy=None, center=None):
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2 if center is None else np.asarray(center, float)
    if cy is not None:
        c[1] = cy
    r = np.linalg.norm(hi - lo) / 2
    d = r / math.tan(math.radians(fov / 2)) * zoom
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def label(im, text, xy=(10, 8), size=18, fill=(240, 230, 205)):
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        f = None
    d.text(xy, text, fill=fill, font=f)
    return im


def views_sheet(model, tex, path, title, extra=()):
    """Planche d'une caravane : 3/4 avant, profil (+x), arriere, dessus, 3/4 arriere."""
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    tex = np.asarray(tex)
    bg = (34, 38, 48)
    ims = []
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    big = 2.2 * float(np.max(hi - lo))
    specs = [
        ("3/4 avant", 900, 620, dict(**cam(pts, 52, 16, fov=24, zoom=0.78))),
        ("profil (flanc +x)", 900, 520, dict(eye=(c[0] + 60, c[1], c[2]), target=tuple(c), ortho=(hi[1] - lo[1] + 0.8) * 1.0)),
        ("arriere", 440, 520, dict(eye=(c[0], c[1], c[2] - 60), target=tuple(c), ortho=(hi[1] - lo[1] + 0.8))),
        ("avant", 440, 520, dict(eye=(c[0], c[1], c[2] + 60), target=tuple(c), ortho=(hi[1] - lo[1] + 0.8))),
        ("dessus", 440, 620, dict(eye=(c[0], c[1] + 60, c[2] + 0.01), target=tuple(c), ortho=(hi[2] - lo[2] + 0.6) * 0.62)),
        ("3/4 arriere", 900, 620, dict(**cam(pts, 220, 20, fov=24, zoom=0.78))),
    ]
    for t, W, H, kw in specs:
        im = DL.render(quads(model, fs) + list(extra), tex.astype(float), W, H, bg=bg, **kw)
        label(im, t)
        ims.append(im)
    sheet = Image.new("RGB", (900 + 440 + 440, 620 + 520 + 620), bg)
    sheet.paste(ims[0], (0, 0))
    sheet.paste(ims[4], (900, 0))
    sheet.paste(ims[3], (1340, 0))
    sheet.paste(ims[1], (0, 620))
    sheet.paste(ims[2], (900, 620))
    sheet.paste(ims[5], (0, 1140))
    label(sheet, title, (920, 1160), 26)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    return sheet


def compare_render(model, tex, W=610, H=410, yaw=58.0, pitch=14.0, zoom=0.6, horse=False, extra=()):
    """Rendu dans l'angle des images de reference (3/4 avant, flanc +x, avant a gauche) ; extra = quads approches des
    objets rapportes (tex doit alors etre l'atlas etendu rendu par standins)."""
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    if horse:
        pts = np.vstack([pts, [[0, 0, 5.9], [0, 2.8, 5.9]]])
    return DL.render(quads(model, fs) + list(extra), np.asarray(tex).astype(float), W, H, bg=(58, 66, 60),
                     **cam(pts, yaw, pitch, fov=26, zoom=zoom))

# ---------------------------------------------------------------- pieces rapportees : apercu approche
# Les objets vanilla et des mods du champ "attachments" des descripteurs sont rendus EN JEU depuis les registres (aucun
# fichier de mod ni texture vanilla copie). Pour juger la composition sur les planches, on dessine ici des silhouettes
# approchees (petits cubes de couleur unie) aux memes position, orientation et echelle.
ATT_COL = {
    "fer": ((52, 52, 60), False), "chaine": ((70, 70, 78), False), "cuivre": ((176, 104, 64), False),
    "vert_de_gris": ((92, 160, 130), False), "flamme": ((255, 196, 96), True), "flamme_cuivre": ((190, 240, 140), True),
    "flamme_ame": ((110, 230, 235), True), "bois": ((140, 100, 58), False), "bois_f": ((96, 66, 38), False),
    "osier": ((196, 160, 96), False), "osier_f": ((150, 118, 64), False), "toile_jute": ((214, 196, 150), False),
    "terre_cuite": ((176, 92, 58), False), "terre_cuite_f": ((130, 64, 40), False), "corde": ((190, 160, 110), False),
    "rouge": ((190, 40, 40), False), "jaune": ((236, 196, 60), False), "vert": ((70, 150, 60), False),
    "violet": ((150, 80, 200), True), "violet_c": ((210, 160, 255), True), "rose": ((236, 130, 190), False),
    "mauve": ((170, 110, 220), False), "bleu": ((90, 120, 220), False), "feuille": ((70, 120, 40), False),
    "baie": ((255, 170, 60), True), "chou": ((120, 180, 70), False), "carotte": ((236, 130, 40), False),
    "pomme_de_terre": ((200, 160, 90), False), "oignon": ((200, 120, 80), False), "tomate": ((210, 50, 40), False),
    "betterave": ((150, 30, 60), False), "paille": ((220, 190, 90), False), "livre_r": ((150, 40, 40), False),
    "livre_b": ((50, 70, 140), False), "inconnu": ((255, 0, 255), False),
    "pierre": ((130, 128, 124), False), "racine": ((120, 84, 52), False),
}


def _lantern_boxes(frame, glass):
    out = [((5, 1, 5), (11, 2, 11), frame), ((5.4, 2, 5.4), (10.6, 8, 10.6), glass), ((6, 8, 6), (10, 10, 10), frame),
           ((7.5, 10, 7.5), (8.5, 16, 8.5), frame)]
    for x in (5, 10):
        for z in (5, 10):
            out.append(((x, 2, z), (x + 1, 8, z + 1), frame))
    return out


def att_boxes(item, state=None):
    """Silhouette approchee (boites en pixels du bloc 0..16, couleur) d'un objet rapporte."""
    n = (item or "").split(":")[-1]
    veg = {"cabbage": "chou", "carrot": "carotte", "potato": "pomme_de_terre", "onion": "oignon", "tomato": "tomate",
           "beetroot": "betterave"}
    if n == "lantern":
        return _lantern_boxes("fer", "flamme")
    if n == "soul_lantern":
        return _lantern_boxes("fer", "flamme_ame")
    if n.endswith("copper_lantern"):
        return _lantern_boxes("vert_de_gris" if "oxidized" in n or "weathered" in n else "cuivre", "flamme_cuivre")
    if n.endswith("_crate") and n.split("_")[0] in veg:
        return [((0, 0, 0), (16, 16, 16), "bois"), ((1.5, 16, 1.5), (14.5, 16.4, 14.5), veg[n.split("_")[0]])]
    if n == "barrel":
        return [((0, 0, 0), (16, 16, 16), "bois"), ((-0.2, 2.5, -0.2), (16.2, 3.5, 16.2), "fer"),
                ((-0.2, 12.5, -0.2), (16.2, 13.5, 16.2), "fer"), ((1.5, 16, 1.5), (14.5, 16.3, 14.5), "bois_f")]
    if n in ("wooden_basket", "bamboo_basket"):
        return [((0, 0, 0), (16, 12, 16), "osier"), ((-0.3, 11, -0.3), (16.3, 12.5, 16.3), "osier_f"),
                ((7.4, 12, 1), (8.6, 16, 15), "osier_f")]
    if n in ("rice_bag", "rice_bale", "straw_bale", "hay_block"):
        return [((0, 0, 0), (16, 16, 16), "toile_jute" if n == "rice_bag" else "paille")]
    if n.endswith("amphora"):
        return [((3, 0, 3), (13, 1, 13), "terre_cuite_f"), ((2, 1, 2), (14, 13, 14), "terre_cuite"),
                ((5, 13, 5), (11, 15, 11), "terre_cuite"), ((4, 15, 4), (12, 16, 12), "terre_cuite_f"),
                ((0, 6, 7), (2, 10, 9), "terre_cuite_f"), ((14, 6, 7), (16, 10, 9), "terre_cuite_f")]
    if n == "decorated_pot":
        return [((1, 0, 1), (15, 13, 15), "terre_cuite"), ((4, 13, 4), (12, 16, 12), "terre_cuite_f")]
    if n.endswith("_bunting"):
        col = {"red": "rouge", "yellow": "jaune", "green": "vert"}.get(n.split("_")[0], "rouge")
        out = [((0, 11, 7.5), (16, 12, 8.5), "corde")]
        for k in range(4):
            x = 4 * k
            out += [((x + 0.6, 8.5, 7.9), (x + 3.4, 11, 8.1), col), ((x + 1.4, 7, 7.9), (x + 2.6, 8.5, 8.1), col)]
        return out
    if n == "lantern_bunting":
        return [((0, 11, 7.5), (16, 12, 8.5), "corde")] + _lantern_boxes("fer", "flamme")
    if n in ("amethyst_cluster", "large_amethyst_bud"):
        hgt = 7 if n == "amethyst_cluster" else 5
        return [((3, 0, 7), (13, hgt, 9), "violet"), ((7, 0, 3), (9, hgt, 13), "violet"),
                ((6.5, hgt, 7.4), (9.5, hgt + 1.5, 8.6), "violet_c")]
    if n in ("potted_azalea_bush", "potted_flowering_azalea_bush"):
        return [((5, 0, 5), (11, 6, 11), "terre_cuite"), ((3, 6, 3), (13, 15, 13), "feuille"),
                ((5, 15, 5), (11, 16, 11), "rose" if "flowering" in n else "feuille")]
    if n == "hanging_roots":
        return [((2, 0, 7.6), (14, 16, 8.4), "racine"), ((7.6, 0, 2), (8.4, 16, 14), "racine")]
    if n == "grindstone":
        return [((4, 4, 2), (12, 16, 14), "pierre"), ((0, 0, 6), (4, 12, 10), "bois"), ((12, 0, 6), (16, 12, 10), "bois")]
    if n == "anvil":
        return [((2, 0, 2), (14, 4, 14), "fer"), ((4, 4, 3), (12, 5, 13), "fer"), ((6, 5, 4), (10, 10, 12), "fer"),
                ((3, 10, 0), (13, 16, 16), "fer")]
    if n in ("cutting_board", "oak_pressure_plate", "spruce_pressure_plate"):
        return [((1, 0, 1), (15, 1, 15), "bois")]
    if n.startswith("potted_"):
        col = {"allium": "mauve", "pink_tulip": "rose", "blue_orchid": "bleu", "red_tulip": "rouge",
               "azure_bluet": "bleu", "oxeye_daisy": "jaune", "dandelion": "jaune", "fern": "feuille"}.get(n[7:], "rose")
        return [((5, 0, 5), (11, 6, 11), "terre_cuite"), ((7.5, 6, 7.5), (8.5, 11, 8.5), "feuille"),
                ((5.5, 9, 7.5), (10.5, 13, 8.5), col), ((7.5, 9, 5.5), (8.5, 13, 10.5), col)]
    if n == "spore_blossom":
        return [((1, 15, 1), (15, 16, 15), "rose"), ((3, 12, 7.5), (13, 15, 8.5), "rose"),
                ((7.5, 12, 3), (8.5, 15, 13), "rose")]
    if n in ("cave_vines", "cave_vines_plant"):
        return [((3, 0, 7.6), (13, 16, 8.4), "feuille"), ((7.6, 0, 3), (8.4, 16, 13), "feuille"),
                ((5, 3, 7), (7, 5, 9), "baie"), ((9, 9, 7), (11, 11, 9), "baie"), ((7, 13, 5), (9, 15, 7), "baie")]
    if n == "cooking_pot":
        return [((2, 0, 2), (14, 10, 14), "fer"), ((0, 6, 7), (2, 8, 9), "fer"), ((14, 6, 7), (16, 8, 9), "fer")]
    if n == "cauldron":
        return [((0, 0, 0), (16, 16, 16), "fer")]
    if n == "lightning_rod":
        return [((7, 0, 7), (9, 12, 9), "cuivre"), ((6, 12, 6), (10, 16, 10), "cuivre")]
    if n == "book_pile":
        return [((3, 0, 3), (13, 3, 13), "livre_r"), ((4, 3, 4), (12, 6, 12), "livre_b")]
    if n in ("rope",):
        return [((7, 0, 7), (9, 16, 9), "corde")]
    if n == "tomatoes_on_rope":
        return [((7.4, 0, 7.4), (8.6, 16, 8.6), "corde"), ((2, 2, 7.8), (14, 15, 8.2), "feuille"),
                ((7.8, 2, 2), (8.2, 15, 14), "feuille"), ((4, 5, 7), (6, 7, 9), "tomate"), ((10, 9, 7), (12, 11, 9), "tomate")]
    if n == "chest":
        return [((1, 0, 1), (15, 14, 15), "bois"), ((7, 7, 0.6), (9, 11, 1), "fer")]
    return [((2, 0, 2), (14, 12, 14), "inconnu")]


def att_rot(rot):
    """Rotation d'une piece rapportee, comme le moteur (equipe B) : matrice Rz . Ry . Rx (le point tourne d'abord
    autour de X, puis de Y, puis de Z), en degres dans le repere de construction."""
    rx, ry, rz = rot
    return _rz(rz) @ _ry(ry) @ _rx(rx)


def att_point(a, q):
    """Point q (pixels du bloc) d'un objet rapporte -> repere de construction."""
    q = (np.asarray(q, float) - np.array([8.0, 0.0, 8.0])) / 16.0 * a["size"]
    return np.asarray(a["pos"], float) + att_rot(a.get("rot", (0, 0, 0))) @ q


def _box_quads(P, cell, glow):
    """6 faces d'une boite (P = 8 coins, indices bits xyz) ; normales sortantes."""
    u0, v0 = cell
    uvs = [(u0 + 0.5, v0 + 0.5), (u0 + 3.5, v0 + 0.5), (u0 + 3.5, v0 + 3.5), (u0 + 0.5, v0 + 3.5)]
    out = []
    ctr = P.mean(0)
    for ax in range(3):
        for sd in (0, 1):
            idx = [i for i in range(8) if (i >> ax) & 1 == sd]
            o = [a for a in range(3) if a != ax]
            # ordre cyclique autour de la face
            cyc = [idx[k] for k in sorted(range(4), key=lambda k: math.atan2(
                ((idx[k] >> o[1]) & 1) - 0.5, ((idx[k] >> o[0]) & 1) - 0.5))]
            c = P[cyc]
            n = np.cross(c[1] - c[0], c[3] - c[0])
            if np.dot(n, c.mean(0) - ctr) < 0:
                c = c[::-1]
            out.append((c, uvs, glow, 0))
    return out


def standins(atts, S, tex):
    """Quads approches des objets rapportes (repere final) et atlas etendu d'une bande de couleurs unies."""
    tex = np.asarray(tex)
    names = list(ATT_COL)
    band = np.zeros((16, tex.shape[1], 4), np.uint8)
    cells = {}
    for k, nm in enumerate(names):
        u0 = (k % (tex.shape[1] // 4)) * 4
        v0 = (k // (tex.shape[1] // 4)) * 4
        band[v0:v0 + 4, u0:u0 + 4, :3] = ATT_COL[nm][0]
        band[v0:v0 + 4, u0:u0 + 4, 3] = 255
        cells[nm] = (u0, tex.shape[0] + v0)
    ext = np.concatenate([tex, band], 0)
    quads_ = []
    for a in atts or ():
        if not a.get("item"):
            continue
        for lo, hi, col in att_boxes(a["item"], a.get("state")):
            P = np.array([att_point(a, [(lo, hi)[(i >> k) & 1][k] for k in range(3)]) for i in range(8)]) * S
            quads_ += _box_quads(P, cells[col], ATT_COL[col][1])
        if a.get("hang") and a.get("hook") is not None:
            top = att_point(a, (8, 16, 8))
            hk = np.asarray(a["hook"], float)
            w = 0.012
            P = np.array([[(top, hk)[(i >> 1) & 1][0] + (w if i & 1 else -w), (top, hk)[(i >> 1) & 1][1],
                           (top, hk)[(i >> 1) & 1][2] + (w if i & 4 else -w)] for i in range(8)]) * S
            quads_ += _box_quads(P, cells["chaine"], False)
    return quads_, ext


def _inv(frame, p):
    if frame is None:
        return p
    p = _inv(frame.parent, p)
    return frame.R.T @ (p - frame.pivot) + frame.pivot


def _inside(m, p, skip=()):
    for b in m.boxes:
        if not b.cover or b.name.startswith(skip):
            continue
        q = _inv(b.frame, p)
        if np.all(q > b.lo + 1e-4) and np.all(q < b.hi - 1e-4):
            return b.name
    return None


def attachment_check(m, atts, sink=0.035, margin=0.02):
    """Controle des objets rapportes contre les cubes du modele (repere de construction) : un objet pose ne doit
    rien traverser (points interieurs de sa silhouette, a margin pres) et doit reposer sur un cube (points de sa
    base, sink plus bas) ; une lanterne pendue ne doit rien traverser. Renvoie la liste des problemes."""
    probs = []
    for a in atts:
        if not a.get("item"):
            continue
        boxes = att_boxes(a["item"], a.get("state"))
        pts = []
        for lo, hi, _c in boxes:
            lo, hi = np.asarray(lo, float), np.asarray(hi, float)
            for i in np.linspace(0.15, 0.85, 4):
                for j in np.linspace(0.15, 0.85, 4):
                    for k in np.linspace(0.15, 0.85, 4):
                        pts.append(lo + (hi - lo) * np.array([i, j, k]))
        hits = set()
        for q in pts:
            p = att_point(a, q)
            nm = _inside(m, p)
            if nm:
                hits.add(nm)
        if hits:
            probs.append("%s (%s) traverse %s" % (a["bone"], a["item"], ", ".join(sorted(hits)[:4])))
        if a.get("hang") or a.get("support") is False:
            continue
        y0 = min(lo[1] for lo, hi, _c in boxes)
        base = [b for b in boxes if b[0][1] <= y0 + 1e-6]
        ok = 0
        tot = 0
        for lo, hi, _c in base:
            for i in np.linspace(0.2, 0.8, 3):
                for k in np.linspace(0.2, 0.8, 3):
                    q = (lo[0] + (hi[0] - lo[0]) * i, y0, lo[2] + (hi[2] - lo[2]) * k)
                    p = att_point(a, q) - att_rot(a.get("rot", (0, 0, 0))) @ np.array([0, sink, 0])
                    tot += 1
                    ok += _inside(m, p) is not None
        if ok < max(2, tot // 3):
            probs.append("%s (%s) flotte (%d/%d points de la base portes)" % (a["bone"], a["item"], ok, tot))
    return probs



# ---------------------------------------------------------------- audit
VIEWS = {
    "face": (0.0, 0.0, -1.0), "dos": (0.0, 0.0, 1.0), "flanc_g": (-1.0, 0.0, 0.0), "flanc_d": (1.0, 0.0, 0.0),
    "dessus": (0.0, -1.0, 0.04), "3/4_av_g": (-0.62, -0.35, -0.70), "3/4_av_d": (0.62, -0.35, -0.70),
    "3/4_ar": (0.6, -0.3, 0.74),
}


def hole_spots(model, tex, views=VIEWS):
    """Trous parasites (enclaves de fond trop petites ou trop fines) : [(vue, aire, u, v)] ; faces pleines seulement."""
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"])]
    out = []
    ppb = FA.PPB
    k = max(1, int(round(ppb / 32)))
    for view, d in views.items():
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


def uv_defects(model):
    bad = []
    W, H = model["resolution"]["width"], model["resolution"]["height"]
    for e in model["elements"]:
        for fname, face in e["faces"].items():
            if face.get("texture") is None:
                continue
            u1, v1, u2, v2 = face["uv"]
            if min(u1, u2) < -1e-6 or max(u1, u2) > W + 1e-6 or min(v1, v2) < -1e-6 or max(v1, v2) > H + 1e-6:
                bad.append((e["name"], fname, face["uv"]))
            if abs(u2 - u1) < 1e-6 or abs(v2 - v1) < 1e-6:
                bad.append((e["name"], fname, "uv degenere"))
    return bad


def contract_problems(model, pivots, lod=False):
    """Os du contrat presents, pivots attendus (pivots = {os: (x, y, z) en blocs}), os animes non vides (sauf dans le
    modele de niveau de detail, qui garde tous les os du modele complet), groupe interieur enfant de caisse."""
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = []
    for g, parent in _bones(model):
        n = g["name"]
        names.append(n)
        rec = []

        def walk(gg):
            for ch in gg["children"]:
                if isinstance(ch, dict):
                    walk(ch)
                else:
                    rec.append(elements[ch])
        walk(g)
        if is_anim(n) and not rec and not lod:
            probs.append("os anime vide: " + n)
        if n == INTERIOR and (parent is None or parent["name"] != "caisse"):
            probs.append("groupe %s hors de caisse" % INTERIOR)
        if n.startswith("cristal_") and not any(e["name"].startswith("glow") for e in rec):
            probs.append("cristal sans element glow: " + n)
        if n in pivots:
            o = np.array(g["origin"], float)
            want = np.array([-pivots[n][0] * 16, pivots[n][1] * 16, -pivots[n][2] * 16])
            if np.max(np.abs(o - want)) > 0.01:
                probs.append("pivot de %s: %s au lieu de %s" % (n, o.tolist(), want.tolist()))
    for n in ANIM_EXACT[:7] + (INTERIOR,):
        if n not in names:
            probs.append("os requis absent: " + n)
    for pre in ("lanterne_", "rideau_", "tissu_", "bagage_"):
        if not any(x.startswith(pre) for x in names):
            probs.append("aucun os %s*" % pre)
    # 1.44.0 : plus de bannieres ni de fanions sur les caravanes 1 a 5
    probs += ["os de banniere interdit (1.44.0): " + x for x in names if x.startswith("banniere_")]
    for n in set(names):
        if names.count(n) > 1:
            probs.append("nom d'os en double: " + n)
    return probs, names


def audit(model, tex, pivots=None, verbose=True, max_cubes=1600, lod=False):
    tex = np.asarray(tex)
    rep = {}
    faces = DA.faces_of(model)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4))
                       for f, g, dd in DA.parallel_pairs(faces)]
    rep["alpha"] = DA.alpha_defects(model, tex)
    a = tex[..., 3]
    rep["alpha_texels"] = int(((a != 0) & (a != 255)).sum())
    rep["holes"] = hole_spots(model, tex)
    rep["thin"] = DA.thin_cubes(model)
    rep["planes"] = plane_defects(model)
    rep["uv"] = uv_defects(model)
    probs, names = contract_problems(model, pivots or {}, lod=lod)
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d" % len(model["elements"]))
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        low = min(faces, key=lambda f: f["corners"][:, 1].min())
        probs.append("sous le sol: y=%.4f (%s)" % (lo[1], low["el"]))
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["anim"] = sorted(n for n in names if is_anim(n))
    rep["defects"] = (len(rep["coplanar"]) + len(rep["alpha"]) + rep["alpha_texels"] + len(rep["holes"]) +
                      len(rep["thin"]) + len(rep["planes"]) + len(rep["uv"]) + len(probs))
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d plans_invalides=%d uv=%d" % (
            model["name"], len(rep["coplanar"]), len(rep["alpha"]), rep["alpha_texels"], len(rep["holes"]),
            len(rep["thin"]), len(rep["planes"]), len(rep["uv"])))
        for p in rep["coplanar"][:10]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for h in rep["holes"][:10]:
            print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        for p in rep["alpha"][:6]:
            print("     alpha %s" % (p,))
        for p in (rep["planes"] + rep["thin"] + rep["uv"])[:6]:
            print("     %s" % (p,))
        print("  AUDIT %s: cubes=%d bornes=%s contrat=%s" % (model["name"], rep["cubes"], rep["bounds"], probs))
        print("  AUDIT %s: os animes=%s" % (model["name"], rep["anim"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def hole_report(m, model=None):
    """Pour chaque trou parasite, les cubes pleins dont la projection touche le point."""
    model = model or m.to_json(b"")
    spots = hole_spots(model, m.atlas.base)
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"])]
    for view, area, u, vv in spots:
        d, r, up = FA.view_basis(VIEWS[view])
        near = set()
        for f in faces:
            c = f["corners"]
            X, Y = c @ r, c @ up
            if X.min() - 0.04 <= u <= X.max() + 0.04 and Y.min() - 0.04 <= vv <= Y.max() + 0.04:
                near.add(f["el"])
        print("  trou %s aire=%.4f (%.2f, %.2f): %s" % (view, area, u, vv, sorted(near)[:14]))
    return spots


# ---------------------------------------------------------------- icone d'objet et planche de comparaison
def icon_png(model, tex, path, yaw=56.0, pitch=22.0, S=32, zoom=0.74):
    """Icone d'objet S x S (rendu 3/4 avant sur-echantillonne x4, fond transparent, contraste releve, lisere
    sombre)."""
    k = 4
    key = (255, 0, 255)
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    im = np.asarray(DL.render(quads(model, fs), np.asarray(tex).astype(float), S * k, S * k, bg=key,
                              **cam(pts, yaw, pitch, fov=24, zoom=zoom))).astype(int)
    out = np.zeros((S, S, 4), np.uint8)
    for j in range(S):
        for i in range(S):
            blk = im[j * k:j * k + k, i * k:i * k + k].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= k * k * 0.4:
                c = blk[cov].mean(0)
                out[j, i, :3] = np.clip((c - 70) * 1.15 + 78, 0, 255).astype(np.uint8)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = np.zeros_like(a)
    edge[1:, :] |= a[:-1, :]
    edge[:-1, :] |= a[1:, :]
    edge[:, 1:] |= a[:, :-1]
    edge[:, :-1] |= a[:, 1:]
    out[edge & ~a] = (30, 22, 14, 255)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out


def compare_sheet(path=None):
    """Planche « reference vs rendu » des cinq caravanes (lit out142/caravane_<id>_rendu.png, ecrits par finish)."""
    rows = []
    H = 410
    for i, tid in enumerate(IDS):
        ref = Image.open(os.path.join(REF, "ref_%d_%s.png" % (i + 1, tid))).convert("RGB")
        ref = ref.resize((int(ref.width * H / ref.height), H))
        ren = Image.open(os.path.join(OUT, "caravane_%s_rendu.png" % tid)).convert("RGB")
        ren = ren.resize((int(ren.width * H / ren.height), H))
        row = Image.new("RGB", (ref.width + ren.width + 30, H + 34), (24, 26, 30))
        row.paste(ref, (0, 34))
        row.paste(ren, (ref.width + 30, 34))
        label(row, "%d. %s : reference" % (i + 1, tid), (8, 6))
        label(row, "rendu du modele (meme angle, sans cheval)", (ref.width + 38, 6))
        rows.append(row)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows)), (24, 26, 30))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    p = path or os.path.join(OUT, "caravanes_reference_vs_rendu.png")
    sheet.save(p)
    print("planche:", p)
    return p


if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    ids = IDS if "all" in which else [w for w in which if w in IDS]
    total = 0
    for tid in ids:
        mod = importlib.import_module("generate_caravane_%s" % tid)
        model, rep = mod.main()
        total += rep["defects"]
    if "all" in which:
        compare_sheet()
    print("DEFAUTS TOTAL = %d" % total)
