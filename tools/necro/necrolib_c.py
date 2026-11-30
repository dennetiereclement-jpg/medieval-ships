"""Bibliotheque du GROUPE C des decorations necromantiques (1.36.0) : nature corrompue & ruines.

    necro_racines, necro_arbre_mort, necro_statue, necro_sarcophage, necro_puits, necro_arche
    (generateurs tools/necro/generate_necro_<nom>.py ; tout le groupe : python3 tools/necro/necrolib_c.py all)

    import necrolib_c as nc
    m = nc.Model("necro_statue")                 # os racine, os "detail", atlas du groupe (4 variantes)
    pul = m.bone("pulse_0")                      # ses cubes glow* pulsent (rendu Java)
    m.box(m.root, "socle", x0, y0, z0, x1, y1, z1, "block")       # boite alignee, coordonnees en BLOCS
    m.fx("fx_soul_0", (0, 2.1, 0.25))            # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    nc.finish(m, light=3, icon_cam=...)          # resolve + export + descripteurs + icones + audit (4 variantes)

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Toutes les boites sont alignees sur les axes (pixel art Minecraft, 16 px/bloc).
Materiaux "tuile" (64 px) plaques a 16 px par bloc sur les coordonnees du monde (les boites voisines se raccordent) ;
materiaux "image" (< 64 px) etires sur chaque face (pierres taillees biseautees, lueurs, cristaux, flammes).

ATLAS DU GROUPE : textures/entity/necro_c_<necrotique|sang|impie|spectral>.png, 512 x 512, MEME disposition ; chaque
peintre recoit la palette de la variante (pierre et ecorce teintees : mousse / sang / lierre toxique / givre ; zones
magiques recolorees). Tous les texels sont opaques (alpha 255) : aucune decoupe.

QUALITE (audit() ci-dessous, ZERO defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64
(deux sens), cubes < 1/64, texels alpha hors {0, 255} et faces pleines sur texels non opaques, trous parasites
(rendus de couverture, methode de tools/forge/forge_audit.py), contrat (os fx_* vides, os pulse_* = cubes glow*,
os requis, <= 400 cubes, bornes). resolve() (repris de tools/forge/forgelib_deco.py) retire les faces cachees et
ecarte les faces en conflit de 1/64 a 1/16 bloc.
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
OUT = os.path.join(SCRATCH, "necro_out")
REF = os.path.join(SCRATCH, "necro_ref/necro.png")
VARIANTS = ("necrotique", "sang", "impie", "spectral")
NAMES_FR = {"necrotique": "necrotique", "sang": "sang", "impie": "impie", "spectral": "spectral"}
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (x0, y0, x1, y1) : 6, 13, 17, 18, 19, 20
REF_CELLS = {"necro_racines": (0, 215, 410, 380), "necro_arbre_mort": (620, 420, 955, 572),
             "necro_statue": (325, 610, 595, 762), "necro_sarcophage": (595, 610, 940, 762),
             "necro_puits": (940, 610, 1295, 762), "necro_arche": (1295, 610, 1672, 762)}

# ---------------------------------------------------------------- palettes des variantes (relevees sur necro.png)
_PAL = {
    "necrotique": dict(g="a63cff", gl="dc9cff", gd="5a1c9a", gw="f6e0ff", eye="ffc832",
                       stone="827c88", stone_l="aaa2b0", stone_d="504a56", mortar="2e2a33",
                       moss="5a7a2c", moss_l="84a63e", moss_d="33461a",
                       bark="74606e", bark_l="9c8696", bark_d="3c2f3a",
                       wood="5c4434", wood_l="7c5c44", wood_d="2e2018", stain="7a3cb0", stain_l="a866e0"),
    "sang": dict(g="e8201c", gl="ff7864", gd="7a0a0a", gw="ffd4c4", eye="ff8a1e",
                 stone="867a7a", stone_l="ac9e9e", stone_d="504646", mortar="302626",
                 moss="56602a", moss_l="7a8634", moss_d="2e3616",
                 bark="6c483c", bark_l="926252", bark_d="2c1814",
                 wood="5a3a2c", wood_l="7a5240", wood_d="2a1810", stain="8c1414", stain_l="c02420"),
    "impie": dict(g="46e02a", gl="b0ff74", gd="1c7a12", gw="e8ffd0", eye="e2ff3a",
                  stone="7e8076", stone_l="a4a69a", stone_d="4c4e46", mortar="2c2e26",
                  moss="7e9e1e", moss_l="b0d038", moss_d="465e10",
                  bark="5e5c4a", bark_l="82826c", bark_d="2e2c22",
                  wood="54483a", wood_l="726450", wood_d="2a2418", stain="5e7e14", stain_l="9ac828"),
    "spectral": dict(g="2cd2ea", gl="a4f4ff", gd="0e6688", gw="e4fdff", eye="eaffff",
                     stone="7a848e", stone_l="a2aeb8", stone_d="48525c", mortar="28303a",
                     moss="5a96a2", moss_l="b0e2ea", moss_d="2c5664",
                     bark="58646e", bark_l="82909e", bark_d="2a3240",
                     wood="4c4e56", wood_l="6a6e78", wood_d="24262c", stain="8ad0e2", stain_l="d8f6ff"),
}
PAL = {v: {k: rgb(c) for k, c in d.items()} for v, d in _PAL.items()}


# ---------------------------------------------------------------- peintres (p = fd.Painter, V = palette)
def _overlay(p, V, var, amount=1.0, top_bias=False):
    """Teinte de variante sur une pierre / ecorce : mousse (necrotique), sang (sang), lierre toxique (impie),
    givre (spectral). Taches en amas, coulures verticales pour le sang."""
    rng = p.rng
    n = int(p.w * p.h / 90 * amount)
    if var == "sang":
        for _ in range(max(1, n // 2)):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            L = rng.randint(3, 12)
            for d in range(L):
                c = V["stain"] if d < L - 2 else V["stain_l"]
                p.put(i, j + d, p.jit(mix(p.get(i, (j + d) % p.h) if 0 <= j + d < p.h else c, c, 0.75), 6))
        for _ in range(n // 2):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for di in range(-1, 2):
                for dj in range(-1, 2):
                    if rng.random() < 0.6 and 0 <= i + di < p.w and 0 <= j + dj < p.h:
                        p.put(i + di, j + dj, p.jit(mix(p.get(i + di, j + dj), V["stain"], 0.6), 5))
        return
    col, coll, cold = V["moss"], V["moss_l"], V["moss_d"]
    if var == "spectral":
        col, coll, cold = V["moss_l"], V["gw"], V["moss"]
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top_bias and rng.random() < 0.6:
            j = rng.randrange(max(1, p.h // 3))
        r = rng.randint(1, 3)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r + 1 and rng.random() < 0.75:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    c = coll if dj < 0 else (cold if dj == r else col)
                    p.put(ii, jj, p.jit(c, 7))
    if var == "necrotique":   # quelques eclats violets dans la pierre
        for _ in range(max(1, n // 4)):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            p.put(i, j, V["stain_l"])
            p.put(i + 1, j, V["stain"])


def p_stone(p, V, var):
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):            # fissures
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
    _overlay(p, V, var, 0.8)


def p_dark(p, V, var):
    p.cells(shade(V["stone_d"], 1.1), V["stone"], V["mortar"], 2, 2, 8, 0.3, 0.35)
    _overlay(p, V, var, 0.5)


def p_bricks(p, V, var):
    """Briques de pierre : rangees de 5-6 px, longueurs variees (periode 64 px), joints sombres."""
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
            if p.w - tot - L < 6 and p.w - tot - L > 0:
                L = p.w - tot
            lens.append(L)
            tot += L
        off = rng.randrange(p.w)
        x = 0
        for L in lens:
            tone = p.jit(shade(V["stone"], 0.84), 12)
            for dj in range(h):
                for di in range(L):
                    i = (off + x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = V["mortar"]
                    elif dj == 0 or di == 0:
                        c = mix(tone, shade(V["stone_l"], 0.86), 0.4)
                    elif dj == h - 2:
                        c = mix(tone, V["stone_d"], 0.3)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 4))
            if rng.random() < 0.3:           # pierre fendue / ebrechee
                ci = (off + x + rng.randrange(1, max(2, L - 1))) % p.w
                p.put(ci, j0 + 1, V["stone_d"])
                p.put(ci, j0 + 2, V["mortar"])
            x += L
    _overlay(p, V, var, 0.7)


def p_block(moss=False, dark=False, k=1.0):
    """Pierre taillee biseautee (image etiree sur chaque face) ; moss = mousse / sang / givre sur le haut."""
    def paint(p, V, var):
        w, h = p.w, p.h
        base = shade(V["stone"], k) if not dark else mix(mix(V["stone"], V["stone_d"], 0.45), V["stain"], 0.16)
        p.cells(base, shade(V["stone_l"], k), V["stone_d"], 2, 2, 7, 0.08, 0.08)
        for i in range(w):
            p.put(i, 0, mix(V["stone_l"], (255, 255, 255), 0.1))
            p.put(i, h - 1, V["mortar"])
            p.put(i, h - 2, mix(p.get(i, h - 2), V["stone_d"], 0.5))
        for j in range(h):
            p.put(0, j, V["stone_l"])
            p.put(w - 1, j, V["stone_d"])
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 6)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
        if moss:
            if var == "sang":
                col, coll, cold = V["stain"], V["stain_l"], V["moss_d"]
            elif var == "spectral":
                col, coll, cold = V["moss_l"], V["gw"], V["moss"]
            else:
                col, coll, cold = V["moss"], V["moss_l"], V["moss_d"]
            for i in range(w):
                d = 3 + int(2.5 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 3)
                for j in range(d):
                    c = coll if j == 0 else (cold if j == d - 1 else col)
                    p.put(i, j, p.jit(c, 8))
        else:
            _overlay(p, V, var, 0.35, top_bias=True)
    return paint


def p_bark(p, V, var):
    """Ecorce noueuse : fibres verticales sombres, plaques claires, fentes."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        base = V["bark"] if (i // 3) % 2 else mix(V["bark"], V["bark_l"], 0.25)
        for j in range(p.h):
            k = 1.0 + 0.1 * math.sin(j * 0.35 + ph)
            c = shade(base, k)
            if i % 5 == 4 and (j + int(ph * 3)) % 9 < 6:
                c = V["bark_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 4):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 6)):
            p.put(i, j + d, V["bark_l"] if d == 0 else mix(V["bark"], V["bark_l"], 0.5))
    if var == "impie":
        _overlay(p, V, var, 1.3)
    elif var == "spectral":
        _overlay(p, V, var, 0.5)
    elif var == "sang":
        for _ in range(p.w // 3):     # nervures rouge sombre
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for d in range(rng.randint(3, 9)):
                p.put(i, j + d, V["stain"])
                if rng.random() < 0.3:
                    i += rng.choice((-1, 1))
    else:
        _overlay(p, V, var, 0.15)


def p_wood(p, V, var):
    p.planks(V["wood"], V["wood_d"], V["wood_l"], ph=4, noise=8)
    _overlay(p, V, var, 0.3)


def p_robe(p, V, var):
    """Robe de pierre de la statue : plis verticaux ; contamination de la variante en trainees verticales
    (mousse necrotique, grandes coulees de sang, lierre toxique, givre)."""
    rng = p.rng
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 8.0)
        base = mix(V["stone"], V["stone_l"], 0.4 * f) if f > 0 else mix(V["stone"], V["stone_d"], -0.35 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 6))
    for _ in range(p.w // 5):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 5)):
            p.put(i, (j + d) % p.h, V["stone_d"])
    if var == "sang":
        cov, cols = 0.42, (V["stain"], V["stain_l"], shade(V["stain"], 0.55))
    elif var == "impie":
        cov, cols = 0.34, (V["moss"], V["moss_l"], V["moss_d"])
    elif var == "spectral":
        cov, cols = 0.2, (V["moss_l"], V["gw"], V["moss"])
    else:
        cov, cols = 0.22, (V["moss"], V["moss_l"], V["moss_d"])
    i = 0
    while i < p.w:
        wdt = rng.randint(2, 5)
        if rng.random() < cov * 1.6:
            j0, L = rng.randrange(p.h), rng.randint(14, 44)
            for di in range(wdt):
                l2 = L - rng.randint(0, 8)
                for d in range(l2):
                    c = cols[0] if d < l2 - 3 else cols[2]
                    if rng.random() < 0.18:
                        c = cols[1]
                    p.put(i + di, (j0 + d) % p.h, p.jit(c, 7))
        i += wdt + rng.randint(1, 4)
    if var == "necrotique":
        for _ in range(3):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for d in range(rng.randint(5, 12)):
                p.put(i, (j + d) % p.h, V["stain"])


def p_moss(p, V, var):
    if var == "spectral":
        base, light, dark = V["moss"], V["moss_l"], V["moss_d"]
    else:
        base, light, dark = V["moss"], V["moss_l"], V["moss_d"]
    p.cells(base, light, dark, 2, 2, 12, 0.4, 0.4, True)


def p_glow(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(V["gl"], V["g"], min(1, d))
            p.put(i, j, p.jit(c, 6))
    p.put(w // 2, h // 2, V["gw"])
    p.put(w // 2 - 1, h // 2 - 1, V["gw"])


def p_glow_dark(p, V, var):
    """Lueur sombre (chaine, veines profondes) : couleur pleine assombrie, coeur clair."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            edge = i in (0, w - 1) or j in (0, h - 1)
            p.put(i, j, p.jit(V["gd"] if edge else V["g"], 5))
    p.rect(w // 2 - 1, w // 2 + 1, 2, h - 2, V["gl"])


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


def p_flame(p, V, var):
    """Flamme (image etiree) : bas blanc-chaud, milieu clair, pointe saturee / sombre."""
    w, h = p.w, p.h
    for j in range(h):
        t = j / (h - 1)       # 0 = haut
        for i in range(w):
            if t > 0.75:
                c = mix(V["gl"], V["gw"], (t - 0.75) * 4)
            elif t > 0.35:
                c = mix(V["g"], V["gl"], (t - 0.35) / 0.4)
            else:
                c = mix(V["gd"], V["g"], t / 0.35)
            if i in (0, w - 1):
                c = mix(c, V["gd"], 0.35)
            p.put(i, j, p.jit(c, 6))


def p_eye(p, V, var):
    w, h = p.w, p.h
    p.rect(0, w, 0, h, V["eye"], 6)
    p.rect(w // 4, 3 * w // 4, h // 4, 3 * h // 4, mix(V["eye"], (255, 255, 255), 0.55), 4)


def p_iron(p, V, var):
    p.cells(rgb("3a383e"), rgb("5e5a62"), rgb("1c1a1e"), 2, 2, 6, 0.3, 0.3)
    for i in range(4, p.w, 8):
        for j in range(4, p.h, 8):
            p.put(i, j, rgb("7a767e"))


def p_void(p, V, var):
    p.rect(0, p.w, 0, p.h, shade(V["stone_d"], 0.32), 3)
    p.rect(p.w // 2 - 2, p.w // 2 + 2, p.h // 2 - 2, p.h // 2 + 2, shade(V["gd"], 0.35), 2)


def p_bark_brun(p, V, var):
    """Ecorce brune de l'arbre mort (teintee par variante : mauve, rouge sombre, olive, gris bleute)."""
    tint = {"necrotique": rgb("7c6250"), "sang": rgb("6e4434"), "impie": rgb("6a5e40"), "spectral": rgb("5e6268")}[var]
    W = dict(V)
    W["bark"], W["bark_l"], W["bark_d"] = tint, mix(tint, (230, 210, 190), 0.25), shade(tint, 0.45)
    p_bark(p, W, var)


def p_flame_k(k):
    """Langue de flamme : 0 = coeur clair (bas), 1 = corps, 2 = pointe saturee / sombre."""
    def paint(p, V, var):
        w, h = p.w, p.h
        a, b = ((V["gw"], V["gl"]), (V["gl"], V["g"]), (V["g"], V["gd"]))[k]
        for j in range(h):
            t = j / max(1, h - 1)
            for i in range(w):
                c = mix(b, a, t)
                if i in (0, w - 1):
                    c = mix(c, V["gd"], 0.3)
                p.put(i, j, p.jit(c, 6))
    return paint


def p_blood(p, V, var):
    """Sang frais (os only_sang_*) : rouge sombre luisant, quelques reflets clairs."""
    p.cells(rgb("8a1010"), rgb("c42020"), rgb("4a0606"), 2, 2, 10, 0.25, 0.3)
    rng = p.rng
    for _ in range(4):
        p.put(rng.randrange(p.w), rng.randrange(p.h), rgb("e85050"))


def p_frost(p, V, var):
    """Givre / glace (os only_spectral_*) : blanc bleute cristallin."""
    p.cells(rgb("cfeef6"), rgb("ffffff"), rgb("8ec6d8"), 2, 2, 8, 0.4, 0.3)


def p_rune(p, V, var):
    """Rune lumineuse (os only_necrotique_*) : couleur magique, coeur clair."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = max(abs(i + 0.5 - w / 2), abs(j + 0.5 - h / 2)) / (w / 2)
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, d * 1.4)), 4))

# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree
MATERIALS = {
    "stone": (64, 64, p_stone), "dark": (64, 64, p_dark), "bricks": (64, 64, p_bricks), "bark": (64, 64, p_bark),
    "wood": (64, 64, p_wood), "robe": (64, 64, p_robe), "moss": (64, 64, p_moss), "glow_liquid": (64, 64, p_liquid),
    "iron": (64, 64, p_iron), "bark_brun": (64, 64, p_bark_brun), "blood": (64, 64, p_blood), "frost": (64, 64, p_frost),
    "block": (16, 16, p_block(False)), "block_moss": (16, 16, p_block(True)), "block_dark": (16, 16, p_block(False, True)),
    "block_sombre": (16, 16, p_block(False, False, 0.84)), "block_sombre_moss": (16, 16, p_block(True, False, 0.84)),
    "glow": (16, 16, p_glow), "glow_dark": (16, 16, p_glow_dark), "glow_crystal": (16, 32, p_crystal),
    "glow_flame": (16, 32, p_flame), "glow_fl_0": (16, 16, p_flame_k(0)), "glow_fl_1": (16, 16, p_flame_k(1)),
    "glow_fl_2": (16, 16, p_flame_k(2)), "glow_eye": (16, 16, p_eye), "void": (16, 16, p_void),
    "glow_rune": (16, 16, p_rune),
}
BASE_ROWS = 192          # les materiaux occupent y < 192 ; dessous, 6 zones de lumiere cuite (une par decoration)
ZONES = {"necro_racines": (0, 192), "necro_arbre_mort": (256, 192), "necro_statue": (0, 298),
         "necro_sarcophage": (256, 298), "necro_puits": (0, 404), "necro_arche": (256, 404)}
ZONE_W, ZONE_H = 256, 106


class Atlas:
    """Meme disposition pour les 4 variantes ; arr[variant] = tableau RGBA. Les materiaux occupent y < BASE_ROWS ;
    dessous, chaque decoration a sa zone de lumiere cuite (ZONES) : save(owner) repeint les materiaux et la zone de
    owner, et garde les zones des autres decorations telles qu'elles sont dans les fichiers deja ecrits."""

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
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = PAL[v]["stone_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(fd.Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            self.arr[v] = a
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def reset_zone(self, owner):
        zx, zy = ZONES[owner]
        for v in VARIANTS:
            self.arr[v][zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[v][zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/necro_c_%s.png" % v)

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


# ---------------------------------------------------------------- modele (boites alignees + resolveur)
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


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe C."""
    grow_only = True      # le resolveur n'enfonce jamais une face (aucune fente ne s'ouvre entre deux boites)

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, **kw):
        """Boite alignee (lo, hi) ; rot = matrice 3x3 : boite tournee autour de son centre (cristaux facettes),
        hors du resolveur et du masquage (l'audit la verifie sur la geometrie reelle)."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):            # epaisseur minimale 1/32
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if lo[1] < 0 and rot is None:   # jamais sous le sol
            hi[1] -= lo[1]
            lo[1] = 0.0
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
        b = fd.Box(bone, name, lo, hi, faces)
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        if b.rot is not None or b.only:
            b.cover = False          # une boite tournee ou propre a une variante ne cache jamais rien
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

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
                        for s in (1, -1):
                            out.append((k, s, float(c[k] + s * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name))
        return out

    def face_list(self, boxes=None, drawn_only=True):
        return fd.Model.face_list(self, [b for b in (self.boxes if boxes is None else boxes) if b.rot is None], drawn_only)

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode == "@":               # lumiere cuite : pastille propre a la face dans la zone de la decoration
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        return fd.Model.face_uv(self, b, key)

    def cbox(self, bone, name, c, s, mat):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat)

    def resolve(self, fixed=(), passes=60, verbose=True):
        """fixed: faces de la structure (k, s, p, a0, a1, b0, b1, None, nom) qu'on ne deplace jamais ; les faces
        alignees des boites tournees (runes : losange tourne dans le plan d'une face) s'y ajoutent."""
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
                    # une face en contact avec une autre boite ne recule jamais (pas de fente ouverte)
                    contact = any(c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                                  and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                                  for dd in (-1, 0, 1) for c in buckets.get((k, int(math.floor(f[2] * 64)) + dd), ()))
                    for d in (1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        recede = 1 if (self.grow_only and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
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
                        vol = float(np.prod(b.size()))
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
        tname = "necro_c_necrotique.png"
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


def limb(m, bone, name, pts, t0, t1, mat="bark", step=1.3):
    """Branche / racine en escalier de boites alignees le long d'une polyligne pts (points en blocs), epaisseur
    t0 -> t1 (carree). Chaque troncon court s'allonge sur son axe dominant (aspect voxel de la reference).
    Renvoie la liste des boites (pour y poser veines et coulures)."""
    pts = [np.array(p, float) for p in pts]
    L = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
    tot = sum(L)
    samples = [pts[0]]
    s_acc = [0.0]
    s = 0.0
    while s < tot - 1e-6:
        t = t0 + (t1 - t0) * s / tot
        s = min(tot, s + max(P * 2, t * step * 0.5))
        acc, k = 0.0, 0
        while k < len(L) - 1 and acc + L[k] < s:
            acc += L[k]
            k += 1
        f = (s - acc) / L[k] if L[k] > 0 else 0
        samples.append(pts[k] + (pts[k + 1] - pts[k]) * f)
        s_acc.append(s)
    out = []
    for i in range(len(samples) - 1):
        a, b = samples[i], samples[i + 1]
        t = t0 + (t1 - t0) * (s_acc[i] + s_acc[i + 1]) / 2 / tot
        t = max(2 * P, snap(t))
        if i % 2 and t > 3 * P:
            t -= P
        d = b - a
        k = int(np.argmax(np.abs(d)))
        c = (a + b) / 2
        size = [t, t, t]
        size[k] = abs(d[k]) + t
        c = [snap(c[j], P / 2) for j in range(3)]
        out.append(m.cbox(bone, "%s_%d" % (name, i), c, size, mat))
    return out


def surf(b, key, frac=0.5, along=1):
    """Point sur la face `key` d'une boite (au milieu, a la fraction frac le long de l'axe `along`)."""
    k, s = fd._axis(key)
    c = (b.lo + b.hi) / 2
    c[k] = b.hi[k] if s > 0 else b.lo[k]
    if along != k:
        c[along] = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    return c


def vein(m, bone, name, b, key, frac=0.5, w=2 * P, h=4 * P, mat="glow"):
    """Veine lumineuse : petite boite glow qui depasse de 1 px de la face `key` de la boite b."""
    k, s = fd._axis(key)
    c = surf(b, key, frac, 1 if k != 1 else 0)
    size = [w, h, w]
    size[k] = 2 * P
    if k == 1:
        size = [w, 2 * P, h]
    c[k] += s * 0.0
    return m.cbox(bone, name, c, size, mat)


def drip(m, bone, name, top, length, w=2 * P, mat="glow"):
    """Coulure lumineuse qui pend sous un point : un trait large en haut, un filet fin plus long, une goutte."""
    x, y, z = top
    y = y + P
    m.box(bone, name + "_a", x - w / 2, y - length * 0.55, z - w / 2, x + w / 2, y, z + w / 2, mat)
    m.box(bone, name + "_b", x - P / 2, y - length, z - P / 2, x + P / 2, y - length * 0.4, z + P / 2, mat)
    return (x, y - length, z)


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
    """Cristal FACETTE : section en losange (cubes tournes de 45 deg autour de son axe), gradins concentriques qui
    s'amincissent jusqu'a une vraie pointe ; l'axe penche vers lean = deplacement (x, z) de la pointe. Chaque
    cristal a sa propre inclinaison (jamais parallele au reste du modele) et ne descend jamais sous le sol."""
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
    low = min(min((R @ (np.array([sx, sy, sz]) * (b.hi - b.lo) / 2) + (b.lo + b.hi) / 2)[1]
                  for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)) for b in out)
    if low < 0.002:
        for b in out:
            b.lo[1] += 0.002 - low
            b.hi[1] += 0.002 - low
    return out


def vine(m, name, top, length, axis="z", sgn=1, leaves=True, mat="moss", bone=None):
    """Liane / lierre qui pend : brin qui ondule (troncons de 1-2 px decales), feuilles irregulieres (2-3 px,
    epaisseur 1-2 px) semees au hasard des deux cotes. Os detail par defaut."""
    rng = random.Random(zlib.crc32((m.name + name).encode()))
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
    n = max(1, int(length / 0.11))
    for k in range(n):
        t = (k + rng.uniform(0.2, 0.8)) / n
        ly = y - t * length
        seg = min(segs - 1, int(t * segs))
        o = pts[seg][2] + rng.choice((-1, 1)) * rng.choice((1.5, 2.0, 2.5)) * P
        sw, sh = rng.choice(((2, 2), (3, 2), (2, 3), (3, 3), (2, 2))), None
        d = rng.choice((1, 2)) * P
        if axis == "z":
            m.cbox(bone, "%s_f%d" % (name, k), (x + o, ly, z + sgn * d / 2), (sw[0] * P, sw[1] * P, d + P), mat)
        else:
            m.cbox(bone, "%s_f%d" % (name, k), (x + sgn * d / 2, ly, z + o), (d + P, sw[1] * P, sw[0] * P), mat)


def rubble(m, bone, name, c, s, mat="block"):
    return m.box(bone, name, c[0] - s[0] / 2, 0.0 if c[1] is None else c[1], c[2] - s[2] / 2,
                 c[0] + s[0] / 2, (0.0 if c[1] is None else c[1]) + s[1], c[2] + s[2] / 2, mat)


def streak(m, bone, name, b, key, frac, length, w=2 * P, mat="blood", drop=0.0):
    """Trainee verticale (sang, givre, rune) plaquee sur la face laterale `key` de la boite b, depassant de 1 px,
    du haut de la face vers le bas sur `length` ; drop = goutte qui pend sous la boite."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    c = (b.lo + b.hi) / 2
    pos = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    plane = b.hi[k] if s > 0 else b.lo[k]
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k], hi[k] = sorted((plane - s * P, plane + s * P))
    lo[along], hi[along] = pos - w / 2, pos + w / 2
    lo[1], hi[1] = b.hi[1] - length, b.hi[1] + P / 2
    out = [m.box(bone, name, *lo, *hi, mat)]
    if drop > 0:
        lo2, hi2 = list(lo), list(hi)
        lo2[along], hi2[along] = pos - P / 2, pos + P / 2
        lo2[k], hi2[k] = sorted((plane + s * P / 2, plane + s * 1.5 * P))
        lo2[1], hi2[1] = b.hi[1] - length - drop, b.hi[1] - length + P
        out.append(m.box(bone, name + "_g", *lo2, *hi2, mat))
    return out


def rune(m, bone, name, b, key, frac=0.5, y=None, s=0.13):
    """Rune lumineuse sur la face laterale `key` de la boite b : losange (carre tourne de 45 deg dans le plan de la
    face) et deux traits, depassant de 1 px."""
    k, sg = fd._axis(key)
    along = 0 if k == 2 else 2
    plane = b.hi[k] if sg > 0 else b.lo[k]
    c = np.zeros(3)
    c[k] = plane
    c[along] = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    c[1] = (b.lo[1] + b.hi[1]) / 2 if y is None else y
    R = _rz(45.0) if k == 2 else _rx(45.0)
    sz = np.array([s, s, s])
    sz[k] = 2 * P
    m.box(bone, "glow_%s_l" % name, *(c - sz / 2), *(c + sz / 2), "glow_rune", rot=R)
    for t, dy in (("h", 1), ("b", -1)):
        lo, hi = c.copy(), c.copy()
        lo[k], hi[k] = sorted((plane - sg * P / 2, plane + sg * 1.5 * P))
        lo[along], hi[along] = c[along] - P / 2, c[along] + P / 2
        y0 = c[1] + dy * (s * 0.62)
        lo[1], hi[1] = sorted((y0, y0 + dy * s * 0.7))
        m.box(bone, "glow_%s_%s" % (name, t), *lo, *hi, "glow_rune")


def crust(m, bone, name, b, mat="frost", th=P, inset=P, cover=1.0, rng=None):
    """Croute (givre, mousse) posee sur le dessus de la boite b, debordant de 1/2 px."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2, b.hi[1] + th,
                 cz + sz / 2 + P / 2, mat)


def icicle(m, bone, name, top, length, mat="frost"):
    """Stalactite de glace (2 gradins) qui pend sous un point."""
    x, y, z = top
    m.box(bone, name + "_a", x - P, y - length * 0.5, z - P, x + P, y + P / 2, z + P, mat)
    m.box(bone, name + "_b", x - P / 2, y - length, z - P / 2, x + P / 2, y - length * 0.4, z + P / 2, mat)


# ---------------------------------------------------------------- lumiere cuite (reflets colores sur la pierre / l'ecorce)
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
        face = np.where(cos > -0.15, 0.15 + 0.85 * np.clip(cos, 0, 1), 0.0)   # face tournee vers la source
        f += src.get("k", 1.0) * np.clip(1 - d / src["r"], 0, 1) ** 1.5 * face
    return np.clip(f, 0, 1)


def bake(m, sources, threshold=0.05, verbose=True):
    """Faux eclairage cuit : chaque face (non lumineuse, non tournee, hors detail / only_*) que les sources
    eclairent recoit sa propre pastille dans la zone de la decoration, peinte pour chaque variante = son materiau
    + le reflet de la couleur magique de la variante (degrade selon la distance et l'orientation)."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.rot is not None or b.name.startswith("glow") or b.only or "detail" in [x.name for x in _chain(b.bone)]:
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] == "@":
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
    for c in cands:                      # les faces les plus eclairees d'abord, dans 85 % de la zone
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
            col = base * (1 - 0.5 * f) + glowc * (0.95 * f)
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


# ---------------------------------------------------------------- rendu
def visible(chain, variant):
    """Une face (chaine d'os, du plus interne) est-elle dessinee pour cette variante ? (os only_<v>_*)"""
    if variant is None:
        return True
    for nm in chain:
        if nm.startswith("only_") and nm.split("_")[1] != variant:
            return False
    return True


def faces_variant(model, variant):
    return [f for f in DA.faces_of(model) if visible(f["chain"], variant)]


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
    """Camera 3/4 de la reference (de face, un peu de gauche, plongeante) cadrant le modele."""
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


def icon_png(model, tex, path, yaw=-32.0, pitch=24.0, variant=None):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (64 px), fond transparent, reduit par moyenne des pixels couverts."""
    S = 64
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24)
    im = np.asarray(render(model, tex, S, S, bg=key, variant=variant, **cm)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 5:
                c = blk[cov].mean(0)
                c = np.clip((c - 70) * 1.18 + 78, 0, 255)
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


def hole_spots(model, tex, variant=None):
    """Trous parasites (methode de forge_audit.holes) avec leur position : [(vue, aire, u, v)]."""
    faces = [f for f in faces_variant(model, variant) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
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


def audit(model, texs, required=(), verbose=True, max_cubes=400):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et ceux des
    autres caches). Renvoie le rapport ; rep["defects"] doit valoir 0."""
    rep = {"per": {}}
    total = 0
    for v in VARIANTS:
        tex = np.asarray(texs[v])
        faces = faces_variant(model, v)
        prs = DA.parallel_pairs(faces)
        cop = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
        alpha = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        atex = int(((a != 0) & (a != 255)).sum())
        holes = hole_spots(model, tex, v)
        rep["per"][v] = dict(coplanar=cop, alpha=alpha, alpha_texels=atex, holes=holes)
        total += len(cop) + len(alpha) + atex + len(holes)
    rep["thin"] = DA.thin_cubes(model)
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = set()
    for g, parent in _bones(model):
        n = g["name"]
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or any(isinstance(c, dict) for c in g["children"]):
                probs.append("os fx non vide: " + n)
            if n.split("_")[1] not in ("rise", "smoke", "drip", "spore", "soul"):
                probs.append("type fx inconnu: " + n)
        if n.startswith("pulse_"):
            if not cubes:
                probs.append("os pulse sans cube: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("only_"):
            if n.split("_")[1] not in VARIANTS or len(n.split("_")) < 3:
                probs.append("os only mal nomme: " + n)
            if not cubes:
                probs.append("os only sans cube: " + n)
    for r in required:
        if r not in names:
            probs.append("os requis absent: " + r)
    for v in VARIANTS:
        if not any(n.startswith("only_%s_" % v) for n in names):
            probs.append("aucun os only_%s_*" % v)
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
    rep["only"] = sorted(n for n in names if n.startswith("only_"))
    rep["defects"] = total + len(rep["thin"]) + len(probs)
    if verbose:
        for v in VARIANTS:
            pv_ = rep["per"][v]
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d" % (
                model["name"], v, len(pv_["coplanar"]), len(pv_["alpha"]), pv_["alpha_texels"], len(pv_["holes"])))
            for p in pv_["coplanar"][:8]:
                print("     %s.%s ~ %s.%s d=%.4fpx" % p)
            for h in pv_["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d fins=%d contrat=%s only=%s" % (model["name"], rep["cubes"], len(rep["thin"]), probs,
                                                                  rep["only"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites, variante par variante (os only_* compris). Un trou qui n'existe qu'avec les os
    only_<v> vient de ces details : on retire le plus petit detail only_<v> qui le borde. Sinon on grossit de 1/32
    (au plus deux fois chacune) les plus petites boites communes qui le bordent, puis le resolveur repasse."""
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
            spots = hole_spots(model, A.base[v], v)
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
                    common = sorted([bx for bx in boxes if bx.rot is None and not bx.only and grown.get(id(bx), 0) < 2],
                                    key=lambda bx: float(np.prod(bx.hi - bx.lo)))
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


# ---------------------------------------------------------------- planches de comparaison (avant / apres)
SNAP = os.path.join(OUT, "c1_snapshot")


def board(model, name, yaw=-32.0, pitch=24.0, label=""):
    A = atlas()
    W, H = 420, 340
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    rs = min((W * 4 + 24) / ref.width, 400 / ref.height)
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    rows = []
    snap = os.path.join(SNAP, name + ".bbmodel")
    if os.path.exists(snap):
        with open(snap) as f:
            old = json.load(f)
        oc = cam(old, yaw, pitch)
        olds = []
        for v in VARIANTS:
            tex = np.array(Image.open(os.path.join(SNAP, "necro_c_%s.png" % v)).convert("RGBA"))
            olds.append(("AVANT " + v, render(old, tex, W, H, **oc)))
        rows.append(olds)
    cm = cam(model, yaw, pitch)
    rows.append([("APRES " + v, render(model, A.arr[v], W, H, variant=v, **cm)) for v in VARIANTS])
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    rows.append([("face ortho (sang)", render(model, A.arr["sang"], W, H, eye=(c[0], c[1], 40), target=tuple(c),
                                             ortho=span, variant="sang")),
                 ("profil droit (impie)", render(model, A.arr["impie"], W, H, eye=(40, c[1], c[2]), target=tuple(c),
                                                 ortho=span, variant="impie")),
                 ("3/4 dos (spectral)", render(model, A.arr["spectral"], W, H, variant="spectral", **cam(model, 150, 22))),
                 ("dessus (necrotique)", render(model, A.arr["necrotique"], W, H, eye=(c[0], c[1] + 40, c[2] + 0.01),
                                                target=tuple(c), ortho=span, variant="necrotique"))])
    sh = Image.new("RGB", (4 * (W + 8) + 8, ref.height + len(rows) * (H + 26) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    y = 24 + ref.height + 6
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (W + 8), y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 26
    out = os.path.join(OUT, "c2_%s.png" % name.replace("necro_", ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, lumiere, export, descripteurs, icones, audit
def finish(m, light, required=(), sources=(), yaw=-32.0, pitch=24.0, icon_yaw=None, write=True, verbose=False, label=""):
    m.resolve(verbose=verbose)
    fix_holes(m)
    A = m.atlas
    if sources:
        bake(m, list(sources))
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
                    "texture": "textures/entity/necro_c_%s.png" % v,
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "variant": v,
                    "group": "c"}
            p = os.path.join(ASSETS, "necro/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch, variant=v)
    print("%s: %d cubes, etendue %s, %d colliders, light %d" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True)
    board(model, m.name, yaw=yaw, pitch=pitch, label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


GENERATORS = ("racines", "arbre_mort", "statue", "sarcophage", "puits", "arche")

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
    print("GROUPE C : DEFAUTS TOTAUX = %d" % total)
