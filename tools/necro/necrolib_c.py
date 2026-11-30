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
                 moss="6e1a16", moss_l="a02a20", moss_d="3a0c0a",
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
                        p.put(i + di, j + dj, p.jit(mix(p.get(i + di, j + dj), V["moss"], 0.7), 5))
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
            tone = p.jit(V["stone"], 12)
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
            if rng.random() < 0.3:           # pierre fendue / ebrechee
                ci = (off + x + rng.randrange(1, max(2, L - 1))) % p.w
                p.put(ci, j0 + 1, V["stone_d"])
                p.put(ci, j0 + 2, V["mortar"])
            x += L
    _overlay(p, V, var, 0.7)


def p_block(moss=False, dark=False):
    """Pierre taillee biseautee (image etiree sur chaque face) ; moss = mousse / sang / givre sur le haut."""
    def paint(p, V, var):
        w, h = p.w, p.h
        base = V["stone"] if not dark else mix(V["stone"], V["stone_d"], 0.45)
        p.cells(base, V["stone_l"], V["stone_d"], 2, 2, 7, 0.08, 0.08)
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
        cov, cols = 0.42, (V["stain"], V["stain_l"], V["moss_d"])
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
    if var == "sang":
        base, light, dark = V["stain"], V["stain_l"], V["moss_d"]
    elif var == "spectral":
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


# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree
MATERIALS = {
    "stone": (64, 64, p_stone), "dark": (64, 64, p_dark), "bricks": (64, 64, p_bricks), "bark": (64, 64, p_bark),
    "wood": (64, 64, p_wood), "robe": (64, 64, p_robe), "moss": (64, 64, p_moss), "glow_liquid": (64, 64, p_liquid),
    "iron": (64, 64, p_iron),
    "block": (16, 16, p_block(False)), "block_moss": (16, 16, p_block(True)), "block_dark": (16, 16, p_block(False, True)), "glow": (16, 16, p_glow),
    "glow_dark": (16, 16, p_glow_dark), "glow_crystal": (16, 32, p_crystal), "glow_flame": (16, 32, p_flame),
    "glow_eye": (16, 16, p_eye), "void": (16, 16, p_void),
}


class Atlas:
    """Meme disposition pour les 4 variantes ; arr[variant] = tableau RGBA."""

    def __init__(self):
        self.regions = {}
        x = y = row = 0
        for name, (w, h, _pa) in MATERIALS.items():
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = PAL[v]["stone_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(fd.Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            self.arr[v] = a

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/necro_c_%s.png" % v)

    def save(self):
        out = {}
        for v in VARIANTS:
            p = self.path(v)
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

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, **kw):
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        if lo[1] < 0:                 # jamais sous le sol
            hi[1] -= lo[1]
            lo[1] = 0.0
        for k in range(3):            # epaisseur minimale 1/32
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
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
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat)

    def resolve(self, fixed=(), passes=60, verbose=True):
        """fixed: faces de la structure (k, s, p, a0, a1, b0, b1, None, nom) qu'on ne deplace jamais."""
        fixed = list(fixed)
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
        raise RuntimeError("resolve: conflits restants apres %d passes" % passes)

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
                faces = {}
                for key in KEYS:
                    if b.faces[key] is None or key in b.culled:
                        faces[FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    else:
                        faces[FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                u = self._uuid()
                c = (b.lo + b.hi) / 2
                elements.append({"name": b.name, "box_uv": False, "rescale": False, "locked": False,
                                 "render_order": "default", "allow_mirror_modeling": True, "from": frm, "to": to,
                                 "autouv": 0, "color": 0, "origin": bb(c), "faces": faces, "type": "cube", "uuid": u})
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


def crystal(m, bone, name, base, h, w, lean=(0.0, 0.0), mat="glow_crystal"):
    """Cristal en gradins pointu : corps, epaulements, pointe ; lean = deplacement (x, z) de la pointe."""
    x, y, z = base
    tiers = []
    for f0, f1, ww in ((0.0, 0.56, w), (0.46, 0.78, w - 2 * P), (0.7, 0.92, w - 4 * P), (0.86, 1.0, w - 6 * P)):
        ww = max(P * 2, ww)
        if tiers and abs(tiers[-1][2] - ww) < 1e-6:
            tiers[-1] = (tiers[-1][0], f1, ww)
        else:
            tiers.append((f0, f1, ww))
    for i, (f0, f1, ww) in enumerate(tiers):
        cx, cz = x + lean[0] * (f0 + f1) / 2, z + lean[1] * (f0 + f1) / 2
        m.box(bone, "glow_%s_%d" % (name, i), cx - ww / 2, y + h * f0 - (P if i == 0 else 0), cz - ww / 2,
              cx + ww / 2, y + h * f1, cz + ww / 2, mat)


def vine(m, name, top, length, axis="z", sgn=1, leaves=True, mat="moss"):
    """Liane / lierre qui pend (os detail) : brin de 2 x 1 px et feuilles 2 x 2 px alternees."""
    x, y, z = top
    bone = m.detail
    if axis == "z":
        m.box(bone, name, x - P, y - length, z - P / 2, x + P, y, z + P / 2, mat)
    else:
        m.box(bone, name, x - P / 2, y - length, z - P, x + P / 2, y, z + P, mat)
    if leaves:
        n = int(length / (5 * P))
        for i in range(n):
            yy = y - (i + 0.6) * 5 * P
            dx = (1.5 * P if i % 2 else -1.5 * P)
            if axis == "z":
                m.cbox(bone, "%s_l%d" % (name, i), (x + dx, yy, z + sgn * 0.5 * P), (2 * P, 2 * P, 2 * P), mat)
            else:
                m.cbox(bone, "%s_l%d" % (name, i), (x + sgn * 0.5 * P, yy, z + dx), (2 * P, 2 * P, 2 * P), mat)


def rubble(m, bone, name, c, s, mat="block"):
    return m.box(bone, name, c[0] - s[0] / 2, 0.0 if c[1] is None else c[1], c[2] - s[2] / 2,
                 c[0] + s[0] / 2, (0.0 if c[1] is None else c[1]) + s[1], c[2] + s[2] / 2, mat)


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


def icon_png(model, tex, path, yaw=-32.0, pitch=24.0):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (64 px), fond transparent, reduit par moyenne des pixels couverts."""
    S = 64
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24)
    im = np.asarray(render(model, tex, S, S, bg=key, **cm)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 5:
                c = blk[cov].mean(0)
                # un peu plus de contraste pour la lisibilite en inventaire
                c = np.clip((c - 70) * 1.18 + 78, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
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


def audit(model, texs, required=(), verbose=True, dump=None, max_cubes=400):
    """texs = {variante: tableau RGBA}. Renvoie le rapport ; rep["defects"] doit valoir 0."""
    rep = {}
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    rep["thin"] = DA.thin_cubes(model)
    rep["alpha"] = {}
    rep["alpha_texels"] = {}
    for v, tex in texs.items():
        tex = np.asarray(tex)
        rep["alpha"][v] = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        rep["alpha_texels"][v] = int(((a != 0) & (a != 255)).sum())
    tex0 = np.asarray(texs[VARIANTS[0]])
    fs = [f for f in faces if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    h, ops = FA.holes(fs, tex0, FA.PPB, dump)
    rep["holes"], rep["openings"] = h, ops
    # contrat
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
    rep["defects"] = (len(rep["coplanar"]) + len(rep["thin"]) + sum(len(v) for v in rep["alpha"].values()) +
                      sum(rep["alpha_texels"].values()) + sum(h.values()) + len(probs))
    if verbose:
        print("  AUDIT %s: cubes=%d coplanaires=%d fins=%d alpha=%s texels_alpha=%s trous=%s contrat=%s" % (
            model["name"], rep["cubes"], len(rep["coplanar"]), len(rep["thin"]),
            {v: len(x) for v, x in rep["alpha"].items()}, rep["alpha_texels"], h, probs))
        for p in rep["coplanar"][:12]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for v, o in ops.items():
            if o:
                print("     ouvertures %s: %s" % (v, o[:6]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def hole_spots(model, tex):
    """Trous parasites (methode de forge_audit.holes) avec leur position : [(vue, aire, u, v)]."""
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


def fix_holes(m, passes=8, verbose=True):
    """Ferme les fentes parasites : les boites (hors detail) dont la projection borde un trou grossissent de 1/32
    de chaque cote, puis le resolveur repasse ; jusqu'a ce qu'il n'y ait plus de trou."""
    A = atlas()
    byname = {}
    for b in m.boxes:
        byname.setdefault(b.name, []).append(b)
    for it in range(passes):
        model = m.to_json(b"")
        spots = hole_spots(model, A.arr[VARIANTS[0]])
        if not spots:
            return it
        faces = [f for f in DA.faces_of(model) if "detail" not in f["chain"]]
        grow = set()
        for view, area, u, v in spots:
            d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            for f in faces:
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.03 <= u <= X.max() + 0.03 and Y.min() - 0.03 <= v <= Y.max() + 0.03:
                    grow.add(f["el"])
        if verbose:
            print("  fix_holes passe %d: %d trous, %d boites grossies" % (it + 1, len(spots), len(grow)))
        for nm in grow:
            for b in byname.get(nm, ()):
                b.lo = b.lo - P / 2
                b.hi = b.hi + P / 2
                if b.lo[1] < 0:
                    b.lo[1] = 0.0
        m.resolve(verbose=False)
    return passes


# ---------------------------------------------------------------- planche de comparaison
def board(model, name, out=None, yaw=-32.0, pitch=24.0, label=""):
    A = atlas()
    W, H = 420, 360
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    rs = min((W * 4 + 24) / ref.width, 420 / ref.height)
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    cm = cam(model, yaw, pitch)
    views = [(v, render(model, A.arr[v], W, H, **cm)) for v in VARIANTS]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    tex = A.arr["necrotique"]
    extra = [("face (ortho)", render(model, tex, W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=span * 1.0)),
             ("profil droit (ortho)", render(model, tex, W, H, eye=(40, c[1], c[2]), target=tuple(c), ortho=span * 1.0)),
             ("3/4 dos", render(model, tex, W, H, **cam(model, 150, 22))),
             ("dessus", render(model, tex, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]
    sh = Image.new("RGB", (4 * (W + 8) + 8, ref.height + 2 * (H + 26) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    y = 24 + ref.height + 6
    for k, (t, im) in enumerate(views):
        sh.paste(im, (8 + k * (W + 8), y + 18))
        dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
    y += H + 26
    for k, (t, im) in enumerate(extra):
        sh.paste(im, (8 + k * (W + 8), y + 18))
        dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
    out = out or os.path.join(OUT, "c_%s.png" % name.replace("necro_", ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, export, descripteurs, icones, audit
def finish(m, light, required=(), yaw=-32.0, pitch=24.0, icon_yaw=None, write=True, verbose=False, label=""):
    m.resolve(verbose=verbose)
    fix_holes(m)
    A = atlas()
    pngs = A.save()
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
                     yaw if icon_yaw is None else icon_yaw, pitch)
    print("%s: %d cubes, etendue %s, %d colliders, light %d" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True,
                dump=os.path.join(OUT, "audit_" + m.name) if os.environ.get("NECRO_DUMP") else None)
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
