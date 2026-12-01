"""Bibliotheque du GROUPE F des decorations necromantiques (1.37.0) : monuments de pierre.

    necro_statue_gardien, necro_autel_sacrificiel, necro_petit_mausolee, necro_sarcophage_entrouvert,
    necro_trone_ruine, necro_cercle_rituel
    (generateurs tools/necro/generate_necro_<cle>.py ; tout le groupe : python3 tools/necro/necrolib_f.py all)

    import necrolib_f as nf
    m = nf.Model("necro_trone_ruine")            # os racine, os "detail", atlas du groupe (4 variantes)
    m.box(m.root, "assise", x0, y0, z0, x1, y1, z1, "block")       # boite alignee, coordonnees en BLOCS
    m.plane(m.detail, "cut_herbe", (x, y, z), (w, h), "cut_grass", axis="z", rot=nf._ry(45))  # PLAN a une face
    sub = nf.Model("lid", sub=True); ...; m.attach(sub, bone, R, pivot)   # assemblage tourne (resolu a plat)
    m.fx("fx_flame_0", (x, y, z))                # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    nf.finish(m, light=8, sources=...)           # resolve + export + descripteurs + icones + audit (4 variantes)

Copie adaptee de necrolib_c (1.36) : memes repere, resolveur, lumiere cuite, audit, planches. Differences :
  * atlas textures/entity/necro_f_<necrotique|sang|impie|spectral>.png (512 x 512, MEME disposition) ;
  * la PIERRE (violacee, taillee, briques), le FER, les OS, la MOUSSE et la terre gardent leurs couleurs naturelles
    dans les 4 variantes ; seuls changent l'energie (glow*), les flammes, la cire des bougies, les TISSUS
    (rouge/noir sang, violet/noir necrotique, vert pourri impie, turquoise pale spectral), les COULEES (sang rouge,
    poison vert, energie violette, givre-ames turquoise) et les runes du cercle ;
  * PLANS : cube d'epaisseur 0 a UNE seule face (le chargeur BbModel la dessine des deux cotes, twoSided), pour les
    touffes d'herbe et les runes lumineuses du cercle ; materiaux DECOUPES declares (prefixe cut_ / glow_cut_,
    texels alpha 0 ou 255 seulement) ; une boite qui les utilise porte un nom cut_* / glow_cut_* ;
  * contrat d'animation 1.37 : float_, spin_, pulse_, flicker_ (cubes glow*), wave_/wavez_, sway_, bob_,
    flip_<nom>_f<k> (une image a la fois : jamais appariees entre elles par l'audit), fx_<rise|smoke|drip|spore|soul|
    mist|bubble|flame|leaf|insect|glint>_<n> ;
  * aucun os only_<variante>_* n'est exige (permis).

QUALITE (audit(), ZERO defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux sens, dans
chaque variante et chaque image des flip_*), cubes < 1/64 (sauf les plans a une face), texels alpha hors {0, 255},
faces pleines sur texels non opaques (hors cut_*), trous parasites (methode de tools/forge/forge_audit.py), contrat.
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
REFDIR = os.path.join(SCRATCH, "ref137")
VARIANTS = ("necrotique", "sang", "impie", "spectral")
GROUP = "f"
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
FLIP_RE = re.compile(r"^flip_(.+)_f(\d+)$")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (scratchpad/ref137/necro2_<n>.png) et variante la plus proche de la case
REF_CELLS = {"necro_statue_gardien": (3, "necrotique"), "necro_autel_sacrificiel": (4, "sang"),
             "necro_petit_mausolee": (8, "sang"), "necro_sarcophage_entrouvert": (13, "necrotique"),
             "necro_trone_ruine": (15, "sang"), "necro_cercle_rituel": (16, "sang")}

# ---------------------------------------------------------------- palettes
# communes (naturelles, relevees sur necro2.png) : pierre violacee, mousse, fer, os, terre, cuir
_NAT = dict(stone="85738c", stone_l="b09cb4", stone_d="52445c", mortar="2c2234",
            violet="866898", violet_l="ad8dc0", violet_d="54406a",
            moss="6e8a24", moss_l="9cbc34", moss_d="3e5214", grass="8cb432", grass_l="c0dc48", grass_d="4e6a1a",
            iron="4a4450", iron_l="78707e", iron_d="24202a", rust="7a4a34",
            bone="e2d6bc", bone_l="fbf3de", bone_d="a2967c", bone_dd="5c5244",
            dirt="4a3628", dirt_l="6a5038", dirt_d="2a1e16",
            leather="9a6a40", leather_l="c09060", leather_d="5a3a20", page="e4d4ac", page_d="a8946c", ink="4a3020")
# par variante : energie (g, gl, gd, gw), flamme (fc coeur, fm, ft pointe, fd), tissu (cl, cl_l, cl_d), coulee
# (fl, fl_l, fl_d), cire (wx, wx_l, wx_d)
_VAR = {
    "necrotique": dict(g="a63cff", gl="dc9cff", gd="5a1c9a", gw="f6e0ff",
                       fc="faeaff", fm="dc9cff", ft="a63cff", fd="5a1c9a",
                       cl="4e2470", cl_l="76409e", cl_d="1e0e2c", fl="7a2cc8", fl_l="b468ff", fl_d="3e1270",
                       wx="7a3aa6", wx_l="a466d0", wx_d="44205e"),
    "sang": dict(g="e8201c", gl="ff7864", gd="7a0a0a", gw="ffd4c4",
                 fc="fff4c0", fm="ffb43c", ft="f0481c", fd="9a1a0a",
                 cl="a8141e", cl_l="d43a40", cl_d="4a060c", fl="b2121c", fl_l="e8303a", fl_d="5c060c",
                 wx="c41c22", wx_l="e8484a", wx_d="6c0c10"),
    "impie": dict(g="46e02a", gl="b0ff74", gd="1c7a12", gw="e8ffd0",
                  fc="f2ffd8", fm="b0ff74", ft="46e02a", fd="1c7a12",
                  cl="55662a", cl_l="7c903c", cl_d="262e10", fl="4e9a18", fl_l="8ee03a", fl_d="245008",
                  wx="9ca266", wx_l="c4c88e", wx_d="5c6036"),
    "spectral": dict(g="2cd2ea", gl="a4f4ff", gd="0e6688", gw="e4fdff",
                     fc="f2ffff", fm="a4f4ff", ft="2cd2ea", fd="0e6688",
                     cl="74b2bc", cl_l="ace0e8", cl_d="34606e", fl="8adcec", fl_l="dcfaff", fl_d="3c98b4",
                     wx="c4dce4", wx_l="eefaff", wx_d="7896a2"),
}
PAL = {}
for _v, _d in _VAR.items():
    PAL[_v] = {k: rgb(c) for k, c in list(_NAT.items()) + list(_d.items())}


def _clear(p):
    p.a[p.v0:p.v0 + p.h, p.u0:p.u0 + p.w] = 0


# ---------------------------------------------------------------- peintres (p = fd.Painter, V = palette)
def _moss_specks(p, V, amount=1.0, top_bias=False):
    """Mousse naturelle (verte dans les 4 variantes) en petits amas."""
    rng = p.rng
    n = int(p.w * p.h / 110 * amount)
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top_bias and rng.random() < 0.7:
            j = rng.randrange(max(1, p.h // 3))
        r = rng.randint(1, 2)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.75:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put(ii, jj, p.jit(c, 7))


def _cracks(p, V, n):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i % p.w, j % p.h, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1


def p_stone(p, V, var):
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 9, 0.3, 0.3)
    _cracks(p, V, p.w // 6)
    _moss_specks(p, V, 0.5)


def p_dark(p, V, var):
    """Dalle sombre (sol du cercle, fond des cuves) : pierre violacee assombrie, joints de dalles."""
    p.cells(shade(V["stone_d"], 0.95), mix(V["stone_d"], V["stone"], 0.5), V["mortar"], 2, 2, 7, 0.25, 0.35)
    for j in range(p.h):
        for i in range(p.w):
            if i % 16 == 15 or (j + (8 if (i // 16) % 2 else 0)) % 16 == 15:
                p.put(i, j, p.jit(V["mortar"], 3))
    _cracks(p, V, p.w // 8)


def p_bricks(p, V, var):
    """Briques de pierre : rangees de 5-6 px, longueurs variees (periode 64 px), joints sombres, mousse."""
    rng = p.rng
    j = 0
    heights = []
    while j < p.h:
        h = 6 if len(heights) % 3 == 1 else 5
        h = min(h, p.h - j)
        heights.append((j, h))
        j += h
    for j0, h in heights:
        lens, tot = [], 0
        while tot < p.w:
            L = rng.choice((8, 10, 12, 9, 11))
            L = min(L, p.w - tot)
            if 0 < p.w - tot - L < 6:
                L = p.w - tot
            lens.append(L)
            tot += L
        off = rng.randrange(p.w)
        x = 0
        for L in lens:
            base = V["stone"] if rng.random() < 0.75 else V["violet"]
            tone = p.jit(shade(base, rng.choice((0.8, 0.86, 0.92, 1.0))), 8)
            for dj in range(h):
                for di in range(L):
                    i = (off + x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = V["mortar"]
                    elif dj == 0 or di == 0:
                        c = mix(tone, V["stone_l"], 0.4)
                    elif dj == h - 2:
                        c = mix(tone, V["stone_d"], 0.3)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 4))
            if rng.random() < 0.3:
                ci = (off + x + rng.randrange(1, max(2, L - 1))) % p.w
                p.put(ci, j0 + 1, V["stone_d"])
                p.put(ci, j0 + 2, V["mortar"])
            x += L
    _moss_specks(p, V, 0.45)


def p_slabs(p, V, var):
    """Grandes dalles de pierre (toit du mausolee) : rangees de 8 px, dalles de 10 a 20 px, aretes eclairees,
    joints sombres, mousse."""
    rng = p.rng
    for j0 in range(0, p.h, 8):
        x = rng.randrange(16)
        while x < p.w + 16:
            L = rng.choice((10, 12, 14, 16, 20))
            base = V["stone"] if rng.random() < 0.7 else V["violet"]
            tone = p.jit(shade(base, rng.choice((0.86, 0.94, 1.0, 1.06))), 8)
            for dj in range(8):
                for di in range(L):
                    i = (x + di) % p.w
                    if dj == 7 or di == L - 1:
                        c = V["mortar"]
                    elif dj == 0:
                        c = mix(tone, V["stone_l"], 0.5)
                    elif di == 0:
                        c = mix(tone, V["stone_l"], 0.25)
                    elif dj == 6:
                        c = mix(tone, V["stone_d"], 0.35)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 4))
            x += L
    _cracks(p, V, p.w // 10)
    _moss_specks(p, V, 0.8)


def p_block(kind="", k=1.0):
    """Pierre taillee biseautee (image etiree sur chaque face). kind : "" gris violace, "moss" mousse sur le haut,
    "violet" pierre amethyste (les blocs plus mauves de la planche), "light" claire, "dark" sombre."""
    def paint(p, V, var):
        w, h = p.w, p.h
        if "violet" in kind:
            base, lt, dk = V["violet"], V["violet_l"], V["violet_d"]
        elif kind == "light":
            base, lt, dk = mix(V["stone"], V["stone_l"], 0.45), V["stone_l"], V["stone"]
        elif kind == "dark":
            base, lt, dk = mix(V["stone"], V["stone_d"], 0.5), V["stone"], V["mortar"]
        else:
            base, lt, dk = V["stone"], V["stone_l"], V["stone_d"]
        base = shade(base, k)
        p.cells(base, lt, dk, 2, 2, 11, 0.2, 0.22)
        for j in range(h):                       # degrade : arete haute-gauche claire, bas-droite dans l'ombre
            for i in range(w):
                p.put(i, j, shade(p.get(i, j), 1.1 - 0.22 * (i + j) / (w + h - 2)))
        for i in range(w):
            p.put(i, 0, mix(lt, (255, 255, 255), 0.14))
            p.put(i, 1, mix(p.get(i, 1), lt, 0.45))
            p.put(i, h - 1, V["mortar"])
            p.put(i, h - 2, mix(p.get(i, h - 2), dk, 0.6))
        for j in range(h):
            p.put(0, j, mix(lt, (255, 255, 255), 0.06))
            p.put(w - 2, j, mix(p.get(w - 2, j), dk, 0.4))
            p.put(w - 1, j, dk)
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 6)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
        if rng.random() < 0.6:          # eclat
            ci, cj = rng.randrange(2, w - 3), rng.randrange(2, h - 3)
            p.put(ci, cj, dk)
            p.put(ci + 1, cj, mix(dk, V["mortar"], 0.5))
        if "moss" in kind:
            for i in range(w):
                d = 2 + int(2.0 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 3)
                for j in range(max(1, d)):
                    c = V["moss_l"] if j == 0 else (V["moss_d"] if j == d - 1 else V["moss"])
                    p.put(i, j, p.jit(c, 8))
        else:
            _moss_specks(p, V, 0.25, top_bias=True)
    return paint


def p_robe(p, V, var):
    """Robe / cape de pierre de la statue : plis verticaux, coulures claires de calcaire, mousse naturelle."""
    rng = p.rng
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 8.0)
        base = mix(V["stone"], V["stone_l"], 0.35 * f) if f > 0 else mix(V["stone"], V["stone_d"], -0.4 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 6))
    for _ in range(p.w // 4):        # coulures claires (calcaire)
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(4, 12)):
            p.put(i, (j + d) % p.h, mix(V["stone_l"], (255, 255, 255), 0.12))
    for _ in range(p.w // 5):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 5)):
            p.put(i, (j + d) % p.h, V["stone_d"])
    _moss_specks(p, V, 0.35)


def p_robe_dark(p, V, var):
    """Robe de pierre dans l'ombre des plis (centre de la statue) : plis profonds plus sombres."""
    W = dict(V)
    W["stone"], W["stone_l"], W["stone_d"] = mix(V["stone"], V["stone_d"], 0.55), V["stone"], V["mortar"]
    p_robe(p, W, var)


def p_robe_light(p, V, var):
    """Cape de pierre claire (pans de la cape, capuche) : plis, coulures claires."""
    W = dict(V)
    W["stone"], W["stone_l"], W["stone_d"] = mix(V["stone"], V["stone_l"], 0.4), mix(V["stone_l"], (255, 255, 255), 0.12), V["stone"]
    p_robe(p, W, var)


def p_moss(p, V, var):
    p.cells(V["moss"], V["moss_l"], V["moss_d"], 2, 2, 12, 0.4, 0.4, True)


def p_dirt(p, V, var):
    p.cells(V["dirt"], V["dirt_l"], V["dirt_d"], 2, 2, 10, 0.25, 0.35, True)
    rng = p.rng
    for _ in range(p.w * p.h // 60):
        p.put(rng.randrange(p.w), rng.randrange(p.h), p.jit(V["stone_d"], 8))


def p_iron(p, V, var):
    """Fer forge : barres sombres, aretes plus claires, rouille."""
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w * p.h // 50):
        p.put(rng.randrange(p.w), rng.randrange(p.h), p.jit(V["rust"], 10))


def p_bone(p, V, var):
    """Os (image etiree) : ivoire, bord clair, fissures sombres."""
    w, h = p.w, p.h
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 2, 2, 6, 0.3, 0.25)
    for i in range(w):
        p.put(i, 0, V["bone_l"])
        p.put(i, h - 1, V["bone_d"])
    rng = p.rng
    for _ in range(3):
        i, j = rng.randrange(w), rng.randrange(h)
        p.put(i, j, V["bone_d"])


def p_skull(p, V, var):
    """Face avant du crane (image etiree 16 x 16) : orbites, nez, dents."""
    p_bone(p, V, var)
    dd, d2 = V["bone_dd"], shade(V["bone_dd"], 0.55)
    for (i0, i1, j0, j1) in ((2, 7, 5, 10), (9, 14, 5, 10)):        # orbites
        for j in range(j0, j1):
            for i in range(i0, i1):
                corner = (i in (i0, i1 - 1)) and (j in (j0, j1 - 1))
                if not corner:
                    p.put(i, j, d2 if (i0 < i < i1 - 1 and j0 < j < j1 - 1) else dd)
    for (i, j) in ((7, 11), (8, 11), (7, 12), (8, 12)):              # nez
        p.put(i, j, dd)
    for i in range(3, 13):                                           # machoire
        p.put(i, 13, V["bone_d"])
        if i % 2:
            p.put(i, 14, dd)
    for i in range(0, 16):
        p.put(i, 15, V["bone_d"])


def p_book(p, V, var):
    """Couverture de cuir du grimoire."""
    p.cells(V["leather"], V["leather_l"], V["leather_d"], 2, 2, 6, 0.3, 0.3)
    for i in range(p.w):
        p.put(i, 0, V["leather_l"])
        p.put(i, p.h - 1, V["leather_d"])


def p_pages(p, V, var):
    """Pages ouvertes du grimoire (dessus) : deux pages, lignes d'encre, pliure, rune de la variante."""
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["page"], 6)
    for j in range(h):
        p.put(w // 2 - 1, j, V["page_d"])
        p.put(w // 2, j, shade(V["page_d"], 0.8))
        p.put(0, j, V["leather_d"])
        p.put(w - 1, j, V["leather_d"])
    for j in range(3, h - 2, 2):
        for i in list(range(2, w // 2 - 2)) + list(range(w // 2 + 2, w - 2)):
            if p.rng.random() < 0.75:
                p.put(i, j, V["ink"])
    for (i, j) in ((4, 6), (5, 5), (6, 6), (5, 7), (11, 9), (12, 8), (10, 8)):
        p.put(i, j, V["g"])


def p_cloth(p, V, var):
    """Tissu (couleur de la variante) : trame, plis verticaux, usure plus claire, taches sombres."""
    rng = p.rng
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 10.0 + 0.7)
        base = mix(V["cl"], V["cl_l"], 0.4 * f) if f > 0 else mix(V["cl"], V["cl_d"], -0.45 * f)
        for j in range(p.h):
            c = base
            if (i + j) % 4 == 0:
                c = shade(c, 0.93)
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 3):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(3, 10)):
            p.put(i, (j + d) % p.h, V["cl_d"])
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["cl_l"])
        p.put(i + 1, j, V["cl_l"])


def p_flow(p, V, var):
    """Coulee de la variante (sang, energie violette, poison, givre-ames) : filets verticaux luisants."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        for j in range(p.h):
            s = math.sin(j * 0.4 + ph) + 0.6 * math.sin(i * 1.7 + ph)
            c = V["fl"] if s < 0.7 else V["fl_l"]
            if s < -1.0:
                c = V["fl_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 2):
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(V["fl_l"], (255, 255, 255), 0.35))


def p_glow_flow(p, V, var):
    """Coulee LUMINEUSE (sang, energie, poison, givre qui luit) : filets verticaux clairs."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        for j in range(p.h):
            s_ = math.sin(j * 0.4 + ph) + 0.6 * math.sin(i * 1.7 + ph)
            c = V["g"] if s_ < 0.5 else V["gl"]
            if s_ < -1.0:
                c = mix(V["g"], V["gd"], 0.5)
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 2):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["gw"])


def p_wax(p, V, var):
    """Cire de bougie (image etiree) : corps, coulures plus claires depuis le haut, bas assombri."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            c = V["wx"]
            if i == 0:
                c = V["wx_l"]
            elif i == w - 1:
                c = V["wx_d"]
            if j > h * 0.75:
                c = mix(c, V["wx_d"], 0.35)
            p.put(i, j, p.jit(c, 5))
    for i in range(w):
        L = rng.randint(1, 6) if rng.random() < 0.55 else 1
        for j in range(L):
            p.put(i, j, mix(V["wx_l"], (255, 255, 255), 0.15))


def p_wick(p, V, var):
    p.rect(0, p.w, 0, p.h, rgb("2a1c14"), 4)


def p_glow(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(V["gl"], V["g"], min(1, d))
            p.put(i, j, p.jit(c, 6))
    p.put(w // 2, h // 2, V["gw"])
    p.put(w // 2 - 1, h // 2 - 1, V["gw"])


def p_glow_core(p, V, var):
    """Coeur d'energie (orbe) : blanc lumineux au centre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(V["gw"], V["gl"], min(1, d * 1.3))
            p.put(i, j, p.jit(c, 4))


def p_crystal(p, V, var):
    """Cristal a facettes : moitie gauche claire, droite saturee, aretes sombres, reflet blanc."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["gl"] if i < w // 2 else V["g"]
            if i in (0, w - 1):
                c = V["gd"]
            elif abs(i - (w // 2)) < 1:
                c = mix(V["gl"], V["gw"], 0.5)
            if j < 2:
                c = mix(c, V["gw"], 0.5)
            p.put(i, j, p.jit(c, 5))
    for j in range(3, h - 3):
        p.put(3, j, V["gw"] if j % 5 else V["gl"])


def p_liquid(p, V, var):
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            s = math.sin(i * 0.31 + 2.0 * math.sin(j * 0.21)) + math.sin(j * 0.27 + 1.7 * math.sin(i * 0.17))
            c = V["g"] if s < 0.4 else (V["gl"] if s < 1.3 else V["gw"])
            if s < -1.1:
                c = mix(V["g"], V["gd"], 0.6)
            p.put(i, j, p.jit(c, 5))
    for _ in range(40):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["gw"])


def p_flame_k(k):
    """Langue de flamme (couleurs de flamme de la variante) : 0 = coeur clair (bas), 1 = corps, 2 = pointe."""
    def paint(p, V, var):
        w, h = p.w, p.h
        a, b = ((V["fc"], V["fm"]), (V["fm"], V["ft"]), (V["ft"], V["fd"]))[k]
        for j in range(h):
            t = j / max(1, h - 1)
            for i in range(w):
                c = mix(b, a, t)
                if i in (0, w - 1):
                    c = mix(c, V["fd"], 0.25)
                p.put(i, j, p.jit(c, 5))
    return paint


def p_rune(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = max(abs(i + 0.5 - w / 2), abs(j + 0.5 - h / 2)) / (w / 2)
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, d * 1.4)), 4))


def p_void(p, V, var):
    """Ombre profonde (visage sous la capuche, interieur du mausolee)."""
    p.rect(0, p.w, 0, p.h, rgb("120e16"), 3)
    p.rect(p.w // 2 - 3, p.w // 2 + 3, p.h // 2 - 3, p.h // 2 + 3, rgb("1c1622"), 2)


def p_frost(p, V, var):
    p.cells(rgb("cfeef6"), rgb("ffffff"), rgb("8ec6d8"), 2, 2, 8, 0.4, 0.3)


def p_cut_grass(seed_shift=0, tall=False):
    """Touffe d'herbe / mousse (PLAN decoupe, alpha 0 ou 255) : brins jaune-vert de 1 px, pointes claires."""
    def paint(p, V, var):
        _clear(p)
        rng = random.Random(77 + seed_shift)
        w, h = p.w, p.h
        n = 9 if not tall else 7
        for k in range(n):
            x = int((k + rng.uniform(0.1, 0.9)) * w / n)
            L = rng.randint(h // 3, h - 2) if not tall else rng.randint(h // 2, h - 1)
            lean = rng.choice((-1, 0, 0, 1))
            for d in range(L):
                xx = x + (lean * d) // 5
                c = V["grass_l"] if d > L - 3 else (V["grass"] if d > 2 else V["grass_d"])
                p.put(xx, h - 1 - d, p.jit(c, 8))
                if d < 3 and 0 <= xx + 1 < w:
                    p.put(xx + 1, h - 1 - d, p.jit(V["grass_d"], 5))
    return paint


def _ivy(p, V, seed, density, top_band):
    _clear(p)
    rng = random.Random(seed)
    w, h = p.w, p.h
    for j in range(top_band):                       # bourrelet de mousse en haut
        for i in range(w):
            if j < top_band - 1 or rng.random() < 0.6:
                p.put(i, j, p.jit(V["moss_l"] if j == 0 else V["moss"], 8))
    n = max(2, int(w * density))
    for k in range(n):                               # brins qui ondulent, feuilles en grappes
        x = (k + rng.uniform(0.1, 0.9)) * w / n
        L = rng.randint(h // 3, h - 1)
        ph = rng.uniform(0, 6.3)
        for j in range(top_band, L):
            xx = int(x + 1.2 * math.sin(j * 0.45 + ph))
            p.put(xx, j, p.jit(V["moss"] if j % 3 else V["moss_d"], 6))
            if rng.random() < 0.55:
                p.put(xx + 1, j, p.jit(V["moss_l"] if j % 2 else V["moss"], 6))
            if rng.random() < 0.5:
                side = rng.choice((-1, 1))
                c = V["grass_l"] if rng.random() < 0.3 else V["moss_l"]
                p.put(xx + side, j, p.jit(c, 8))
                if rng.random() < 0.5:
                    p.put(xx + side, j + 1, p.jit(V["moss"], 6))
        p.put(int(x + 1.2 * math.sin(L * 0.45 + ph)), L, p.jit(V["moss_l"], 6))


def p_cut_moss_hang(p, V, var):
    """Mousse / lierre qui pend (PLAN decoupe) : bourrelet de mousse, brins ondulants garnis de feuilles."""
    _ivy(p, V, 91, 0.6, 3)


def p_cut_ivy(p, V, var):
    """Longs brins de lierre (PLAN decoupe, 16 x 64) : coulees de mousse sur les flancs."""
    _ivy(p, V, 57, 0.55, 2)


# --------------- runes du cercle rituel (PLANS decoupes, peints a 16 px par bloc)
CERCLE_R = 2.0           # rayon du plan de runes fixe (blocs) ; 64 x 64 px
ANNEAU_R = 1.0           # rayon du plan de runes tournant ; 32 x 32 px


BRECHE = (108.0, 172.0)   # secteur (degres, depuis +x vers +z : avant gauche) ou le rebord du cercle est tombe


def cercle_floor(x, z):
    """Le sol du cercle existe-t-il en (x, z) ? (disque de rayon 1.95 entame a l'avant gauche : cercle BRISE).
    Utilise par le generateur (dalles) ET par le peintre des runes (decoupe du plan) : memes bords."""
    r = math.hypot(x, z)
    if r > 1.95:
        return False
    # breche avant gauche : bord casse en escalier par cellules de 1/4 de bloc
    cx, cz = math.floor(x * 4) / 4 + 0.125, math.floor(z * 4) / 4 + 0.125
    a = math.degrees(math.atan2(cz, cx))
    rc = math.hypot(cx, cz)
    if BRECHE[0] < a < BRECHE[1] and rc > 1.26 + 0.2 * math.sin(a * 0.19 + rc * 5.0) + 0.12 * math.sin(a * 0.07):
        return False
    return True


def _glyph(p, ci, cj, k, col):
    """Petite rune de 3 x 3 px (motif k) centree en (ci, cj)."""
    pats = ((1, 0, 1, 0, 1, 0, 1, 0, 1), (0, 1, 0, 1, 1, 1, 0, 1, 0), (1, 1, 1, 0, 1, 0, 0, 1, 0), (1, 0, 0, 1, 1, 0, 1, 1, 1),
            (0, 1, 1, 0, 1, 0, 1, 1, 0), (1, 1, 0, 0, 1, 0, 0, 1, 1), (1, 0, 1, 1, 1, 1, 0, 0, 0), (0, 1, 0, 1, 0, 1, 0, 1, 0))
    pat = pats[k % len(pats)]
    for t in range(9):
        if pat[t]:
            p.put(ci - 1 + t % 3, cj - 1 + t // 3, col)


def p_cercle(p, V, var):
    """Runes FIXES du cercle (plan de 4 x 4 blocs, 64 px) : cercles concentriques et huit RAYONS continus du centre a
    l'anneau exterieur, runes et points dans la bande exterieure ; decoupe a la breche du sol (cercle_floor)."""
    _clear(p)
    w = p.w
    R = CERCLE_R
    hot, mid, dim = mix(V["gl"], V["gw"], 0.45), V["gl"], V["g"]

    def px(x, z):
        return int((R - x) * w / (2 * R)), int((R - z) * w / (2 * R))
    for j in range(w):
        for i in range(w):
            x = R - (i + 0.5) * (2 * R) / w
            z = R - (j + 0.5) * (2 * R) / w
            if not cercle_floor(x, z):
                continue
            r = math.hypot(x, z)
            a = math.atan2(z, x)
            c = None
            if abs(r - 1.68) < 0.065:
                c = mid if abs(r - 1.68) < 0.035 else dim
            elif abs(r - 1.2) < 0.045 or abs(r - 0.92) < 0.035 or abs(r - 0.56) < 0.035:
                c = mid
            elif abs(r - 0.25) < 0.035 or r < 0.07:
                c = hot
            elif 0.07 < r < 1.68:
                for s_ in range(8):
                    da = (a - s_ * math.pi / 4 + math.pi) % (2 * math.pi) - math.pi
                    if abs(da * r) < 0.045:
                        c = mid if r > 0.3 else hot
            if c is not None:
                p.put(i, j, p.jit(c, 6))
    for s_ in range(8):                     # runes au milieu des secteurs de la bande exterieure
        a = (s_ + 0.5) * 2 * math.pi / 8
        x, z = 1.44 * math.cos(a), 1.44 * math.sin(a)
        if cercle_floor(x, z):
            _glyph(p, *px(x, z), s_, hot)
    for s_ in range(16):                    # points de part et d'autre des runes, et sur le cercle interieur
        a = (s_ + 0.5) * 2 * math.pi / 16 + (0.18 if s_ % 2 else -0.18)
        for rr in (1.44, 0.4):
            x, z = rr * math.cos(a), rr * math.sin(a)
            if cercle_floor(x, z) and (rr > 1 or s_ % 2):
                p.put(*px(x, z), hot)


def p_anneau(p, V, var):
    """Anneau de runes TOURNANT (plan de 2 x 2 blocs, 32 px) : seulement des runes et des points dans la bande
    0.6 - 0.9 (les cercles et les rayons restent fixes, sur le plan p_cercle)."""
    _clear(p)
    w = p.w
    R = ANNEAU_R
    hot, mid = mix(V["gl"], V["gw"], 0.5), V["gl"]

    def px(x, z):
        return int((R - x) * w / (2 * R)), int((R - z) * w / (2 * R))
    for s_ in range(10):
        a = (s_ + 0.5) * 2 * math.pi / 10
        _glyph(p, *px(0.74 * math.cos(a), 0.74 * math.sin(a)), s_ + 2, hot if s_ % 2 else mid)
        a2 = (s_ + 1.0) * 2 * math.pi / 10
        p.put(*px(0.74 * math.cos(a2), 0.74 * math.sin(a2)), hot)


# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree (STRETCH : etirees meme a 64)
MATERIALS = {
    "stone": (64, 64, p_stone), "dark": (64, 64, p_dark), "bricks": (64, 64, p_bricks), "slabs": (64, 64, p_slabs), "robe": (64, 64, p_robe), "robe_dark": (64, 64, p_robe_dark), "robe_light": (64, 64, p_robe_light),
    "moss": (64, 64, p_moss), "dirt": (64, 64, p_dirt), "iron": (64, 64, p_iron), "cloth": (64, 64, p_cloth),
    "flow": (64, 64, p_flow), "glow_liquid": (64, 64, p_liquid), "frost": (64, 64, p_frost),
    "glow_cut_cercle": (64, 64, p_cercle), "glow_cut_anneau": (32, 32, p_anneau),
    "cut_moss_hang": (16, 32, p_cut_moss_hang), "cut_ivy": (16, 64, p_cut_ivy), "glow_flow": (32, 32, p_glow_flow), "cut_grass": (16, 16, p_cut_grass(0)),
    "cut_grass_b": (16, 16, p_cut_grass(5, True)),
    "block": (16, 16, p_block("")), "block_moss": (16, 16, p_block("moss")), "block_violet": (16, 16, p_block("violet")),
    "block_light": (16, 16, p_block("light")), "block_dark": (16, 16, p_block("dark")),
    "block_b": (16, 16, p_block("", 0.92)), "block_violet_moss": (16, 16, p_block("violet+moss")),
    "glow": (16, 16, p_glow), "glow_core": (16, 16, p_glow_core), "glow_crystal": (16, 32, p_crystal),
    "glow_fl_0": (16, 16, p_flame_k(0)), "glow_fl_1": (16, 16, p_flame_k(1)), "glow_fl_2": (16, 16, p_flame_k(2)),
    "glow_rune": (16, 16, p_rune), "void": (16, 16, p_void), "bone": (16, 16, p_bone), "skull": (16, 16, p_skull),
    "book": (16, 16, p_book), "pages": (16, 16, p_pages), "wax": (16, 16, p_wax), "wick": (8, 8, p_wick),
}
STRETCH = {"glow_cut_cercle"}
CUT = {n for n in MATERIALS if n.startswith(("cut_", "glow_cut_"))}
BASE_ROWS = 224          # les materiaux occupent y < 224 ; dessous, 6 zones de lumiere cuite (une par decoration)
ZONES = {"necro_statue_gardien": (0, 224), "necro_autel_sacrificiel": (256, 224), "necro_petit_mausolee": (0, 320),
         "necro_sarcophage_entrouvert": (256, 320), "necro_trone_ruine": (0, 416), "necro_cercle_rituel": (256, 416)}
ZONE_W, ZONE_H = 256, 96


class Atlas:
    """Meme disposition pour les 4 variantes ; arr[variant] = tableau RGBA. Les materiaux occupent y < BASE_ROWS ;
    dessous, chaque decoration a sa zone de lumiere cuite (ZONES) : save(owner) repeint les materiaux et la zone de
    owner, et garde les zones des autres decorations telles qu'elles sont dans les fichiers deja ecrits."""

    def __init__(self):
        self.regions = {}
        # rangees : d'abord les grands materiaux (64), puis les petits, empiles par hauteur
        x = y = row = 0
        order = sorted(MATERIALS.items(), key=lambda kv: (-kv[1][1], -kv[1][0]))
        for name, (w, h, _pa) in order:
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS (%d)" % (y + row))
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = PAL[v]["stone_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(fd.Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            al = a[..., 3]
            al[al < 128] = 0
            al[al >= 128] = 255
            self.arr[v] = a
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def reset_zone(self, owner):
        zx, zy = ZONES[owner]
        for v in VARIANTS:
            self.arr[v][zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[v][zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))

    def save(self, owner=None):
        out = {}
        for v in VARIANTS:
            p = self.path(v)
            if owner is not None and os.path.exists(p):
                old = np.array(Image.open(p).convert("RGBA"))
                if old.shape == self.arr[v].shape:
                    for other, (zx, zy) in ZONES.items():
                        if other != owner:
                            self.arr[v][zy:zy + ZONE_H, zx:zx + ZONE_W] = old[zy:zy + ZONE_H, zx:zx + ZONE_W]
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(self.arr[v], "RGBA").save(p)
            with open(p, "rb") as f:
                out[v] = f.read()
        return out


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


# ---------------------------------------------------------------- modele (boites alignees + plans + resolveur)
class Bone(fd.Bone):
    pass


def only_of(bone):
    """Variante d'un os only_<variante>_<nom> (ou d'un de ses parents), sinon None."""
    b = bone
    while b is not None:
        if b.name.startswith("only_"):
            return b.name.split("_")[1]
        b = b.parent
    return None


def _flip_of(bone):
    b = bone
    while b is not None:
        if FLIP_RE.match(b.name):
            return b.name
        b = b.parent
    return None


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe F ; sub=True : assemblage a
    resoudre a plat puis a poser tourne dans un autre modele (attach)."""
    grow_only = True      # le resolveur n'enfonce jamais une face (aucune fente ne s'ouvre entre deux boites)

    def __init__(self, name, sub=False):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self.sub = sub

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def fx(self, name, pos, parent=None):
        return Bone(name, pos, parent or self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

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
                faces[k] = (mm, "tile" if (MATERIALS[mm][0] >= T and mm not in STRETCH) else "stretch")
        return faces

    @staticmethod
    def _check_cut(name, faces):
        cut = any(f is not None and f[1] != "@" and f[0] in CUT for f in faces.values())
        if cut and not DA.is_cut(name):
            raise ValueError("%s: materiau decoupe sur une boite qui n'est pas nommee cut_* / glow_cut_*" % name)

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, **kw):
        """Boite alignee (lo, hi) ; rot = matrice 3x3 : boite tournee autour de son centre, hors du resolveur."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):            # epaisseur minimale 1/32
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if lo[1] < 0 and rot is None and not self.sub:   # jamais sous le sol
            hi[1] -= lo[1]
            lo[1] = 0.0
        faces = self._faces(mat)
        self._check_cut(name, faces)
        if lo[1] <= 1e-9 and rot is None and not self.sub:
            faces["-y"] = None           # pose sur le sol : le dessous ne se voit jamais
        b = fd.Box(bone, name, lo, hi, faces)
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        b.flip = _flip_of(bone)
        b.plane = False
        b.keep_culled = False
        if b.rot is not None or b.only or b.flip:
            b.cover = False          # une boite tournee, propre a une variante ou a une image ne cache jamais rien
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def plane(self, bone, name, c, size, mat, axis="z", face=None, rot=None):
        """PLAN : cube d'epaisseur 0 (perpendiculaire a `axis`) a UNE seule face (dessinee des deux cotes par le jeu),
        centre c, taille (a, b) dans les deux autres axes (ordre x, y, z), materiau decoupe (nom cut_*)."""
        k = "xyz".index(axis)
        o = [j for j in range(3) if j != k]
        lo, hi = list(map(float, c)), list(map(float, c))
        for j, s in zip(o, size):
            lo[j], hi[j] = c[j] - s / 2, c[j] + s / 2
        face = face or ("+" + axis)
        faces = {kk: None for kk in KEYS}
        faces[face] = self._faces(mat)["+x"]
        self._check_cut(name, faces)
        b = fd.Box(bone, name, lo, hi, faces)
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        b.flip = _flip_of(bone)
        b.plane = True
        b.keep_culled = False
        b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def attach(self, sub, bone, R, pivot=(0.0, 0.0, 0.0), prefix="", offset=(0.0, 0.0, 0.0)):
        """Pose les boites (deja resolues a plat) de l'assemblage sub dans ce modele, tournees de R autour de pivot :
        chaque boite tourne autour de son propre centre deplace (meme rotation rigide), faces cachees conservees.
        Les os de sub (sauf sa racine et son detail) sont recrees sous `bone` ; offset : translation finale."""
        R = np.array(R, float)
        pivot = np.array(pivot, float)
        offset = np.array(offset, float)
        bones = {id(sub.root): bone, id(sub.detail): self.detail}
        out = []

        def mapped(b):
            if id(b) in bones:
                return bones[id(b)]
            parent = mapped(b.parent)
            piv = offset + pivot + R @ (np.array(b.pivot) - pivot)
            nb = Bone(b.name, tuple(piv), parent)
            bones[id(b)] = nb
            return nb
        for b in sub.boxes:
            c = (b.lo + b.hi) / 2
            half = (b.hi - b.lo) / 2
            c2 = offset + pivot + R @ (c - pivot)
            tb = mapped(b.bone)
            nb = fd.Box(tb, prefix + b.name, c2 - half, c2 + half, dict(b.faces))
            nb.rot = R.copy() if b.rot is None else R @ b.rot
            nb.only = only_of(tb)
            nb.flip = _flip_of(tb)
            nb.plane = b.plane
            nb.cover = False
            nb.culled = set(b.culled)
            nb.keep_culled = True
            tb.boxes.append(nb)
            self.boxes.append(nb)
            out.append(nb)
        return out

    def _rot_faces(self):
        """Faces d'une boite tournee qui restent alignees sur un axe du monde (obstacles fixes du resolveur)."""
        out = []
        for b in self.boxes:
            if b.rot is None:
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            corners = np.array([c + b.rot @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
            for k in range(3):
                for j in range(3):
                    if abs(b.rot[k, j]) > 0.9999:
                        o = [q for q in range(3) if q != k]
                        for ls in (1, -1):
                            key = ("+" if ls > 0 else "-") + "xyz"[j]
                            if b.faces.get(key) is None or key in b.culled:
                                continue
                            out.append((k, int(np.sign(b.rot[k, j]) * ls), float(c[k] + b.rot[k, j] * ls * half[j]),
                                        corners[:, o[0]].min(), corners[:, o[0]].max(), corners[:, o[1]].min(),
                                        corners[:, o[1]].max(), None, b.name))
        return out

    def face_list(self, boxes=None, drawn_only=True):
        return fd.Model.face_list(self, [b for b in (self.boxes if boxes is None else boxes) if b.rot is None], drawn_only)

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode == "@":               # lumiere cuite : pastille propre a la face dans la zone de la decoration
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        return fd.Model.face_uv(self, b, key)

    def cbox(self, bone, name, c, s, mat, rot=None):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot=rot)

    def resolve(self, fixed=(), passes=60, verbose=True):
        """fixed: faces fixes (k, s, p, a0, a1, b0, b1, None, nom) ; les faces alignees des boites tournees s'y
        ajoutent. Un PLAN se deplace en bloc (il garde son epaisseur nulle). Les boites de deux images d'une meme
        famille flip_* ne sont jamais appariees."""
        fixed = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        for it in range(passes):
            self._cull()
            mine = self.face_list()
            pairs = [pr for pr in self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed) if not self._exclusive(pr)]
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
                    contact = (not b.plane) and any(
                        c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                        and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                        for dd in (-1, 0, 1) for c in buckets.get((k, int(math.floor(f[2] * 64)) + dd), ()))
                    for d in ((1.5, -1.5, 2, -2, 3, -3, 4, -4) if self.sub else (1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4)):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        if b.plane and abs(f[2] - g[2]) > 1e-6 and (target - g[2]) * (f[2] - g[2]) < 0:
                            continue           # un plan ne traverse jamais la face qui le gene
                        recede = 1 if (self.grow_only and not b.plane and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane:
                            lo[k] = hi[k] = target
                        elif s > 0:
                            hi[k] = target
                        else:
                            lo[k] = target
                        if not b.plane and (hi[k] - lo[k] < MIN_TH - 1e-9):
                            continue
                        if lo[1] < -1e-9 and not self.sub:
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
        left = [pr for pr in self._conflicts(mine, mine, same=True) if not self._exclusive(pr)]
        print("  resolve: %d conflits restants apres %d passes: %s" % (
            len(left), passes, sorted({(a[7].name, a[8], b[7].name, b[8]) for a, b in left})[:8]))
        return moved

    def _gap(self):
        return MIN_GAP + (0.004 if self.sub else 0.0)

    def _conflicts(self, fs_a, fs_b, same=False):
        """Paires (fa, fb) de faces paralleles (meme axe) a moins de l'ecart minimal qui se recouvrent."""
        gap = self._gap()
        buckets = {}
        for f in fs_b:
            buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
        out = []
        for fa in fs_a:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is fa[7] or (same and id(fb) <= id(fa)):
                        continue
                    if abs(fa[2] - fb[2]) >= gap - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    def _count(self, fs, buckets, exclude):
        gap = self._gap()
        n = 0
        for fa in fs:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= gap - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    @staticmethod
    def _exclusive(pr):
        """Deux faces jamais dessinees ensemble (deux images d'une famille flip, deux variantes only_*)."""
        a, b = pr[0][7], pr[1][7]
        if a is None or b is None:
            return False
        if a.flip and b.flip and a.flip != b.flip and FLIP_RE.match(a.flip).group(1) == FLIP_RE.match(b.flip).group(1):
            return True
        if a.only and b.only and a.only != b.only:
            return True
        return False

    def _cull(self):
        """Retire les faces cachees : face contenue dans une autre boite statique QUI DEPASSE du cote de la normale
        (deux faces affleurantes ne se cachent jamais l'une l'autre : le resolveur les ecarte)."""
        n = 0
        cov = [b for b in self.boxes if b.cover]
        grid = {}
        for b in cov:
            for gx in range(int(math.floor(b.lo[0] * 2)), int(math.floor(b.hi[0] * 2)) + 1):
                for gy in range(int(math.floor(b.lo[1] * 2)), int(math.floor(b.hi[1] * 2)) + 1):
                    grid.setdefault((gx, gy), []).append(b)
        e = 1e-7
        for b in self.boxes:
            if b.keep_culled:
                continue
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
                    if b.plane:
                        beyond = c.lo[k] < p - 1e-4 and c.hi[k] > p + 1e-4      # un plan cache dans un volume
                    else:
                        beyond = (c.hi[k] > p + 1e-4) if s > 0 else (c.lo[k] < p - 1e-4)
                    if beyond:
                        b.culled.add(key)
                        n += 1
                        break
        return n

    def to_json(self, png):
        """Le .bbmodel (texture embarquee : variante necrotique)."""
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
        tname = "necro_%s_necrotique.png" % GROUP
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


# ---------------------------------------------------------------- primitives de forme
def snap(v, q=P):
    return round(v / q) * q


def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def crystal(m, bone, name, base, h, w, lean=(0.0, 0.0), mat="glow_crystal"):
    """Cristal FACETTE (section en losange, gradins jusqu'a une pointe), penche vers lean (repris de necrolib_c)."""
    lx, lz = lean
    rxa = math.degrees(math.atan2(lz, h))
    rza = -math.degrees(math.atan2(lx, h))
    if abs(rxa) < 4 and abs(rza) < 4:
        rza = 6.0 if (zlib.crc32(name.encode()) % 2) else -6.0
    Rt = _rz(rza) @ _rx(rxa)
    axis = Rt @ np.array([0.0, 1.0, 0.0])
    R = Rt @ _ry(45.0 + (zlib.crc32(name.encode()) % 7))
    step = max(0.045, w * 0.27)
    ws = [w - k * step for k in range(4)]
    ws = [x for x in ws if x > 0.035]
    fr = {1: [(0.0, 1.0)], 2: [(0.0, 0.7), (0.58, 1.0)], 3: [(0.0, 0.6), (0.5, 0.86), (0.76, 1.0)],
          4: [(0.0, 0.56), (0.44, 0.8), (0.7, 0.93), (0.86, 1.0)]}[len(ws)]
    base = np.array(base, float) - axis * P
    hh = h + P
    out = []
    for i, (ww, (f0, f1)) in enumerate(zip(ws, fr)):
        c = base + axis * (hh * (f0 + f1) / 2)
        sz = np.array([ww, hh * (f1 - f0), ww])
        out.append(m.box(bone, "glow_%s_%d" % (name, i), *(c - sz / 2), *(c + sz / 2), mat, rot=R))
    return out


def vine(m, name, top, length, axis="z", sgn=1, leaves=True, mat="moss", bone=None, seed=None):
    """Liane / lierre qui pend : brin qui ondule, petites feuilles des deux cotes (repris de necrolib_c)."""
    rng = random.Random(zlib.crc32((m.name + name + str(seed)).encode()))
    bone = bone or m.detail
    x, y, z = top
    segs = max(1, int(round(length / 0.3)))
    L = length / segs
    off = 0.0
    yy = y
    pts = []
    for i in range(segs):
        wdt = P * (2 if i == 0 else rng.choice((1, 2, 2)))
        y0 = yy - L - (P if i < segs - 1 else 0)
        if axis == "z":
            m.box(bone, "%s_%d" % (name, i), x + off - wdt / 2, y0, z - P / 2, x + off + wdt / 2, yy, z + P / 2, mat)
        else:
            m.box(bone, "%s_%d" % (name, i), x - P / 2, y0, z + off - wdt / 2, x + P / 2, yy, z + off + wdt / 2, mat)
        pts.append((yy, y0, off))
        off += rng.choice((-P, 0, P))
        yy -= L
    if not leaves:
        return
    n = max(1, int(length / 0.2 * leaves))
    for k in range(n):
        t = (k + rng.uniform(0.2, 0.8)) / n
        ly = y - t * length
        seg = min(segs - 1, int(t * segs))
        o = pts[seg][2] + rng.choice((-1, 1)) * rng.choice((1.5, 2.0, 2.5)) * P
        sw = rng.choice(((2, 2), (3, 2), (2, 3), (3, 3), (2, 2)))
        d = rng.choice((1, 2)) * P
        if axis == "z":
            m.cbox(bone, "%s_f%d" % (name, k), (x + o, ly, z + sgn * d / 2), (sw[0] * P, sw[1] * P, d + P), mat)
        else:
            m.cbox(bone, "%s_f%d" % (name, k), (x + sgn * d / 2, ly, z + o), (d + P, sw[1] * P, sw[0] * P), mat)


def tuft(m, name, x, z, h=0.28, w=0.34, mat="cut_grass", y=0.0, yaw=None, bone=None):
    """Touffe d'herbe : deux PLANS decoupes croises (45 deg), os detail."""
    bone = bone or m.detail
    a = (zlib.crc32((m.name + name).encode()) % 90) if yaw is None else yaw
    out = []
    for i, ang in enumerate((a, a + 90)):
        out.append(m.plane(bone, "cut_%s_%d" % (name, i), (x, y + h / 2, z), (w, h), mat, axis="z", rot=_ry(ang)))
    return out


def moss_hang(m, name, x, y, z, w, h, axis="z", sgn=1, bone=None):
    """Mousse qui pend le long d'une face (PLAN decoupe vertical, decolle de 1/32 de la face)."""
    bone = bone or m.detail
    if axis == "z":
        return m.plane(bone, "cut_" + name, (x, y - h / 2, z + sgn * MIN_TH), (w, h), "cut_moss_hang", axis="z")
    return m.plane(bone, "cut_" + name, (x + sgn * MIN_TH, y - h / 2, z), (h, w), "cut_moss_hang", axis="x")


def ivy(m, name, x, y, z, w, h, axis="z", sgn=1, bone=None, off=MIN_TH, mat="cut_ivy"):
    """Coulee de lierre / mousse (PLAN decoupe vertical) qui pend depuis (x, y, z) sur une face, decollee de `off`."""
    bone = bone or m.detail
    if axis == "z":
        return m.plane(bone, "cut_" + name, (x, y - h / 2, z + sgn * off), (w, h), mat, axis="z")
    return m.plane(bone, "cut_" + name, (x + sgn * off, y - h / 2, z), (h, w), mat, axis="x")


def crust(m, bone, name, b, mat="moss", th=P, cover=1.0, rng=None):
    """Croute (mousse, givre) posee sur le dessus de la boite b, debordant de 1/2 px."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2, b.hi[1] + th,
                 cz + sz / 2 + P / 2, mat)


def streak(m, bone, name, b, key, frac, length, w=2 * P, mat="flow", drop=0.0, top=None):
    """Coulee verticale plaquee sur la face laterale `key` de la boite b (depasse de 1 px), du haut de la face (ou de
    `top`) vers le bas sur `length` ; drop = goutte qui pend en dessous."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    pos = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    plane = b.hi[k] if s > 0 else b.lo[k]
    y1 = b.hi[1] if top is None else top
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k], hi[k] = sorted((plane - s * P, plane + s * P))
    lo[along], hi[along] = pos - w / 2, pos + w / 2
    lo[1], hi[1] = max(0.0, y1 - length), y1 + P / 2
    out = [m.box(bone, name, *lo, *hi, mat)]
    if drop > 0:
        lo2, hi2 = list(lo), list(hi)
        lo2[along], hi2[along] = pos - P / 2, pos + P / 2
        lo2[k], hi2[k] = sorted((plane + s * P / 2, plane + s * 1.5 * P))
        lo2[1], hi2[1] = max(0.0, y1 - length - drop), y1 - length + P
        out.append(m.box(bone, name + "_g", *lo2, *hi2, mat))
    return out


def candle(m, name, x, y, z, w=0.22, h=0.4, n=0, flame=0.22, drips=True):
    """Bougie : cire (couleur de la variante), coulures, meche, flamme animee (os flicker_<n>, pivot a la base de la
    flamme, cubes glow*) et point fx_flame_<n> au-dessus. Renvoie (boite de cire, sommet de la flamme)."""
    wax = m.box(m.root, "%s_cire" % name, x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2, "wax")
    if drips:
        rng = random.Random(zlib.crc32((m.name + name).encode()))
        for i, (dx, dz) in enumerate(((-1, 0), (1, 0), (0, 1), (0, -1))):
            if rng.random() < 0.7:
                L = h * rng.uniform(0.3, 0.75)
                ox = (x + dx * (w / 2 + P / 2)) if dx else x + rng.uniform(-w / 3, w / 3)
                oz = (z + dz * (w / 2 + P / 2)) if dz else z + rng.uniform(-w / 3, w / 3)
                sx = P if dx else 2 * P
                sz = P if dz else 2 * P
                m.box(m.root, "%s_coulure_%d" % (name, i), ox - sx / 2, y + h - L, oz - sz / 2, ox + sx / 2, y + h + P / 2,
                      oz + sz / 2, "wax")
        # bourrelet de cire au pied
        m.box(m.root, "%s_pied" % name, x - w / 2 - 1.5 * P, y, z - w / 2 - 1.5 * P, x + w / 2 + 1.5 * P, y + 1.5 * P,
              z + w / 2 + 1.5 * P, "wax")
    m.box(m.root, "%s_meche" % name, x - P / 2, y + h, z - P / 2, x + P / 2, y + h + 1.5 * P, z + P / 2, "wick")
    fb = m.bone("flicker_%d" % n, pivot=(x, y + h + P, z))
    fw = 4 * P if w >= 0.3 else (3 * P if w >= 0.2 else 2.5 * P)
    y0 = y + h + P
    m.box(fb, "glow_%s_flamme_0" % name, x - fw / 2, y0, z - fw / 2, x + fw / 2, y0 + flame * 0.34, z + fw / 2, "glow_fl_0")
    m.box(fb, "glow_%s_flamme_1" % name, x - fw / 2 + P / 2, y0 + flame * 0.2, z - fw / 2 + P / 2, x + fw / 2 - P / 2,
          y0 + flame * 0.78, z + fw / 2 - P / 2, "glow_fl_1")
    lean = P / 4 if fw >= 3.5 * P else 0.0
    m.box(fb, "glow_%s_flamme_2" % name, x - P / 2 + lean, y0 + flame * 0.64, z - P / 2, x + P / 2 + lean, y0 + flame,
          z + P / 2, "glow_fl_2")
    top = (x, y + h + P + flame + 0.06, z)
    m.fx("fx_flame_%d" % n, top)
    return wax, top


def bone_piece(sub, name, L, t=P, knob=0.1):
    """Os long a plat le long de x, centre a l'origine (pour un assemblage tourne pose au sol : pas de dessous)."""
    mat = {"all": "bone", "-y": None}
    sub.box(sub.root, name + "_fut", -L / 2 + knob * 0.5, 0, -t / 2, L / 2 - knob * 0.5, t, t / 2, mat)
    for s in (-1, 1):
        cx = s * (L / 2 - knob / 2)
        sd = "g" if s < 0 else "d"
        sub.box(sub.root, "%s_noeud_%s_a" % (name, sd), cx - knob / 2, 0, -knob * 0.85, cx + knob / 2, knob, 0.05, mat)
        sub.box(sub.root, "%s_noeud_%s_b" % (name, sd), cx - knob / 2 + P / 2, 0, -0.05, cx + knob / 2 - P / 2, knob * 0.82,
                knob * 0.8, mat)


# ---------------------------------------------------------------- lumiere cuite (reflets colores sur la pierre)
UVAX = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
        "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}


def _light(P_, n, sources):
    """Intensite (0..1) du reflet aux points P_ (N x 3) d'une face de normale n."""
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


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


def _face_points(b, key, ii, jj):
    """Points du monde au centre des texels (ii, jj) (en px depuis l'origine u / v de la face)."""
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


def bake(m, sources, threshold=0.05, verbose=True, flame_tint=False, tint=None, ao=0.0):
    """Faux eclairage cuit : chaque face (non lumineuse, non tournee, hors detail / only_* / plans / decoupes) que les
    sources eclairent recoit sa propre pastille dans la zone de la decoration, peinte pour chaque variante = son
    materiau + le reflet de la couleur magique de la variante (flame_tint / tint="flame" : couleur des flammes,
    tint="cloth" : couleur du tissu) ; ao > 0 : les faces peintes s'assombrissent vers le sol (pierre moins plate)."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.rot is not None or b.name.startswith("glow") or b.only or b.flip or b.plane or \
                "detail" in [x.name for x in _chain(b.bone)]:
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] == "@" or spec[0] in CUT or spec[0] == "void":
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
    for v in VARIANTS:
        arr = A.arr[v]
        V = PAL[v]
        if flame_tint or tint == "flame":
            glowc = np.array(mix(V["fm"], V["ft"], 0.4), float)
        elif tint == "cloth":
            glowc = np.array(mix(V["cl"], V["cl_l"], 0.5), float)
        else:
            glowc = np.array(mix(V["g"], V["gl"], 0.3), float)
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
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            k, s = fd._axis(key)
            n = np.zeros(3)
            n[k] = s
            f = _light(pts, n, sources)[:, None]
            f = f ** 0.8
            col = base * (1 - 0.45 * f) + glowc * (0.85 * f)
            if ao:
                col = col * (1 - ao * np.clip(1 - pts[:, 1:2] / 1.4, 0, 1))
            arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed:
        b.faces[key] = ((px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed), len(cands)))
    return len(placed)


# ---------------------------------------------------------------- rendu
def visible(chain, variant, frames=None):
    """Une face (chaine d'os, du plus interne) est-elle dessinee pour cette variante (os only_<v>_*) et cette
    selection d'images (frames = {famille: k} des os flip_<famille>_f<k>) ?"""
    for nm in chain:
        if variant is not None and nm.startswith("only_") and nm.split("_")[1] != variant:
            return False
        mm = FLIP_RE.match(nm)
        if mm:
            k = (frames or {}).get(mm.group(1), 0)
            if int(mm.group(2)) != k:
                return False
    return True


def families(model):
    fam = {}
    for g, _p in _bones(model):
        mm = FLIP_RE.match(g["name"])
        if mm:
            fam.setdefault(mm.group(1), set()).add(int(mm.group(2)))
    return {k: sorted(v) for k, v in fam.items()}


def frame_sets(model):
    fam = families(model)
    n = max([len(v) for v in fam.values()] + [1])
    return [{f: v[k % len(v)] for f, v in fam.items()} for k in range(n)]


def faces_variant(model, variant, frames=None):
    return [f for f in DA.faces_of(model) if visible(f["chain"], variant, frames)]


def quads(model, variant=None, hide_detail=False):
    out = []
    for f in faces_variant(model, variant):
        if hide_detail and "detail" in f["chain"]:
            continue
        out.append((f["corners"], f["uvs"], f["glow"], 0))
    return out


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30), variant=None):
    return DL.render(quads(model, variant), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-32.0, pitch=24.0, dist=None, fov=26.0, cy=None):
    """Camera 3/4 de la reference (de face, un peu de gauche, plongeante) cadrant le modele (hors os detail :
    herbes, mousse)."""
    fs = [f for f in DA.faces_of(model) if "detail" not in f["chain"]] or DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    if cy is not None:
        c[1] = cy
    r = np.linalg.norm(hi - lo) / 2
    d = dist or r / math.tan(math.radians(fov / 2)) * 0.86
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def icon_png(model, tex, path, yaw=-32.0, pitch=24.0, variant=None):
    """Icone 16x16 : rendu 3/4 (256 px) recadre sur la silhouette (hors herbes et details : leur cadre seulement),
    fond transparent, reduite par moyenne des pixels couverts (alpha 0 ou 255), contraste releve."""
    S = 256
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24)
    tx = np.asarray(tex).astype(float)
    core = np.asarray(DL.render(quads(model, variant, hide_detail=True), tx, S, S, bg=key, **cm)).astype(int)
    im = np.asarray(render(model, tex, S, S, bg=key, variant=variant, **cm)).astype(int)
    cov0 = ~np.all(core == key, axis=2)
    ys, xs = np.nonzero(cov0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    side = max(y1 - y0, x1 - x0) * 1.04
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    out = np.zeros((16, 16, 4), np.uint8)
    cov = ~np.all(im == key, axis=2)
    for j in range(16):
        for i in range(16):
            ya, yb = int(round(cy - side / 2 + j * side / 16)), int(round(cy - side / 2 + (j + 1) * side / 16))
            xa, xb = int(round(cx - side / 2 + i * side / 16)), int(round(cx - side / 2 + (i + 1) * side / 16))
            ya, xa = max(0, ya), max(0, xa)
            yb, xb = min(S, max(yb, ya + 1)), min(S, max(xb, xa + 1))
            blk, cb = im[ya:yb, xa:xb].reshape(-1, 3), cov[ya:yb, xa:xb].ravel()
            if blk.size and cb.mean() >= 0.4:
                c = blk[cb].mean(0)
                c = np.clip((c - 70) * 1.22 + 80, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out


# ---------------------------------------------------------------- audit (methode portes / forge), par variante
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


def hole_spots(model, tex, variant=None, frames=None):
    """Trous parasites (methode de forge_audit.holes) avec leur position : [(vue, aire, u, v)]."""
    faces = [f for f in faces_variant(model, variant, frames) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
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


def _subtree_cubes(g):
    n = 0
    for c in g["children"]:
        n += _subtree_cubes(c) if isinstance(c, dict) else 1
    return n


def _is_plane(e):
    s = np.abs(np.array(e["to"], float) - np.array(e["from"], float))
    drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
    return s.min() < 1e-6 and len(drawn) == 1


def audit(model, texs, required=(), verbose=True, max_cubes=400):
    """texs = {variante: tableau RGBA}. Chaque variante (et chaque image des familles flip_*) est auditee avec SES os
    only_* visibles. Renvoie le rapport ; rep["defects"] doit valoir 0."""
    rep = {"per": {}}
    total = 0
    fsets = frame_sets(model)
    for v in VARIANTS:
        tex = np.asarray(texs[v])
        cop, holes = [], []
        seen = set()
        for frames in fsets:
            faces = faces_variant(model, v, frames)
            for f, g, dd in DA.parallel_pairs(faces):
                key = tuple(sorted(((f["uuid"], f["fname"]), (g["uuid"], g["fname"]))))
                if key not in seen:
                    seen.add(key)
                    cop.append((f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)))
            holes += [h for h in hole_spots(model, tex, v, frames) if h not in holes]
        alpha = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        atex = int(((a != 0) & (a != 255)).sum())
        rep["per"][v] = dict(coplanar=cop, alpha=alpha, alpha_texels=atex, holes=holes)
        total += len(cop) + len(alpha) + atex + len(holes)
    rep["thin"] = DA.thin_cubes(model)
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    planes = [e for e in model["elements"] if _is_plane(e)]
    for e in model["elements"]:            # cube d'epaisseur nulle qui n'est pas un plan a une face
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float)) / 16
        if s.min() < MIN_GAP - 1e-6 and not _is_plane(e):
            drawn = [k for k, vv in e["faces"].items() if vv.get("texture") is not None]
            if drawn:
                probs.append("cube trop fin (pas un plan a une face): %s" % e["name"])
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
            if not cubes and not _subtree_cubes(g):
                probs.append("os anime sans cube: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith(("float_", "spin_", "wave_", "wavez_", "sway_", "bob_")):
            if not cubes and not any(isinstance(c, dict) for c in g["children"]):
                probs.append("os anime vide: " + n)
        if n.startswith("only_"):
            if n.split("_")[1] not in VARIANTS or len(n.split("_")) < 3:
                probs.append("os only mal nomme: " + n)
            if not cubes and not any(isinstance(c, dict) for c in g["children"]):
                probs.append("os only sans cube: " + n)
    for r in required:
        if r not in names:
            probs.append("os requis absent: " + r)
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d" % len(model["elements"]))
    faces = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        probs.append("sous le sol: y=%.3f" % lo[1])
    if np.any(hi - lo > 8.0):
        probs.append("trop grand")
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["planes"] = len(planes)
    rep["only"] = sorted(n for n in names if n.startswith("only_"))
    rep["anim"] = sorted(n for n in names if n.startswith(("float_", "spin_", "pulse_", "flicker_", "wave", "sway_",
                                                          "bob_", "flip_")))
    rep["fx"] = sorted(n for n in names if n.startswith("fx_"))
    rep["defects"] = total + len(rep["thin"]) + len(probs)
    if verbose:
        for v in VARIANTS:
            pv_ = rep["per"][v]
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d" % (
                model["name"], v, len(pv_["coplanar"]), len(pv_["alpha"]), pv_["alpha_texels"], len(pv_["holes"])))
            for p in pv_["coplanar"][:8]:
                print("     %s.%s ~ %s.%s d=%.4fpx" % p)
            for a in pv_["alpha"][:4]:
                print("     alpha %s" % (a,))
            for h in pv_["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d) fins=%d contrat=%s only=%s" % (
            model["name"], rep["cubes"], rep["planes"], len(rep["thin"]), probs, rep["only"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites, variante par variante (os only_* compris). Un trou qui n'existe qu'avec les os
    only_<v> vient de ces details : on retire le plus petit detail only_<v> qui le borde. Sinon on grossit de 1/32
    (au plus deux fois chacune) les plus petites boites communes qui le bordent (jamais un plan), puis le resolveur
    repasse."""
    A = m.atlas
    grown = {}
    removed = 0
    for it in range(passes):
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        model = m.to_json(b"")
        grow, drop = set(), set()
        nsp = 0
        for v in VARIANTS:
            spots = []
            for frames in frame_sets(model):
                spots += hole_spots(model, A.base[v], v, frames)
            nsp += len(spots)
            if not spots:
                continue
            faces = [f for f in faces_variant(model, v) if "detail" not in f["chain"]]
            for view, area, u, vv in spots:
                d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
                near = set()
                for f in faces:
                    c = f["corners"]
                    X, Y = c @ r, c @ up
                    if X.min() - 0.03 <= u <= X.max() + 0.03 and Y.min() - 0.03 <= vv <= Y.max() + 0.03:
                        near.add(f["el"])
                boxes = [bx for nm in near for bx in byname.get(nm, ())]
                own = [bx for bx in boxes if bx.only == v]
                if own:
                    drop.add(id(min(own, key=lambda bx: float(np.prod(bx.hi - bx.lo)))))
                else:
                    common = sorted([bx for bx in boxes if bx.rot is None and not bx.only and not bx.plane
                                     and grown.get(id(bx), 0) < 2], key=lambda bx: float(np.prod(bx.hi - bx.lo)))
                    for bx in common[:3]:
                        grow.add(id(bx))
        if not nsp:
            if verbose and (it or removed):
                print("  fix_holes: %d passes, %d details retires, %d boites grossies" % (it, removed, len(grown)))
            return it
        if verbose:
            print("  fix_holes passe %d: %d trous, %d details retires, %d boites grossies" % (it + 1, nsp, len(drop), len(grow)))
        if not drop and not grow:
            break
        for bx in list(m.boxes):
            if id(bx) in drop:
                m.boxes.remove(bx)
                bx.bone.boxes.remove(bx)
                removed += 1
            elif id(bx) in grow:
                bx.lo = bx.lo - P / 2
                bx.hi = bx.hi + P / 2
                if bx.lo[1] < 0:
                    bx.lo[1] = 0.0
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        m.resolve(verbose=False)
    return passes


# ---------------------------------------------------------------- planches de comparaison
def ref_image(name):
    n, _v = REF_CELLS[name]
    im = Image.open(os.path.join(REFDIR, "necro2_%02d.png" % n)).convert("RGB")
    return im.crop((0, 0, im.width, im.height - 44))      # sans l'etiquette


def board(model, name, yaw=-32.0, pitch=24.0, label="", tag=""):
    """Planche : case de reference a cote du rendu 3/4 (variante la plus proche de la case), puis les 4 variantes
    cote a cote, puis vues orthogonales (face, profil, dos, dessus)."""
    A = atlas()
    W, H = 420, 330
    ref = ref_image(name)
    rs = 2 * H / ref.height
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    cm = cam(model, yaw, pitch)
    vref = REF_CELLS[name][1]
    big = render(model, A.arr[vref], ref.width, ref.height, variant=vref, **cm)
    rows = [[("%s 3/4" % v, render(model, A.arr[v], W, H, variant=v, **cm)) for v in VARIANTS]]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    rows.append([("face ortho (%s)" % vref, render(model, A.arr[vref], W, H, eye=(c[0], c[1], 40), target=tuple(c),
                                                    ortho=span, variant=vref)),
                 ("profil droit (impie)", render(model, A.arr["impie"], W, H, eye=(40, c[1], c[2]), target=tuple(c),
                                                 ortho=span, variant="impie")),
                 ("3/4 dos (spectral)", render(model, A.arr["spectral"], W, H, variant="spectral", **cam(model, 150, 22))),
                 ("dessus (necrotique)", render(model, A.arr["necrotique"], W, H, eye=(c[0], c[1] + 40, c[2] + 0.01),
                                                target=tuple(c), ortho=span, variant="necrotique"))])
    sw = max(4 * (W + 8) + 8, ref.width * 2 + 24)
    sh = Image.new("RGB", (sw, ref.height + len(rows) * (H + 26) + 44), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(big, (16 + ref.width, 24))
    dr.text((20 + ref.width, 26), "modele (%s)" % vref, fill=(235, 225, 200))
    y = 24 + ref.height + 6
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (W + 8), y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 26
    out = os.path.join(OUT, "f_%s%s.png" % (name.replace("necro_", ""), tag))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, lumiere, export, descripteurs, icones, audit
def finish(m, light, required=(), sources=(), yaw=-32.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", flame_tint=False, tag="", tint=None, ao=0.0):
    m.resolve(verbose=verbose)
    fix_holes(m)
    A = m.atlas
    if sources:
        bake(m, list(sources), flame_tint=flame_tint, tint=tint, ao=ao)
    pngs = A.save(m.name if write else None)
    model = m.to_json(pngs["necrotique"])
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
        for v in VARIANTS:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "variant": v,
                    "group": GROUP}
            p = os.path.join(ASSETS, "necro/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, variant=v)
    print("%s: %d cubes, etendue %s, %d colliders, light %d" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True)
    rep["extent"] = ext
    board(model, m.name, yaw=yaw, pitch=pitch, tag=tag,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


GENERATORS = ("statue_gardien", "autel_sacrificiel", "petit_mausolee", "sarcophage_entrouvert", "trone_ruine",
              "cercle_rituel")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    for w in which:
        mod = importlib.import_module("generate_necro_" + w)
        _model, rep = mod.main()
        total += rep["defects"]
    print("GROUPE F : DEFAUTS TOTAUX = %d" % total)
