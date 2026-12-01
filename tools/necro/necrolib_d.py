"""Bibliotheque du GROUPE D des decorations necromantiques (1.37.0) : bois, tissus, objets.

    necro_charrette_brisee, necro_camp_abandonne, necro_panneau_funeraire, necro_caisses_eventrees,
    necro_groupement_bougies, necro_potence, necro_table_necromantique
    (generateurs tools/necro/generate_necro_<cle>.py ; tout le groupe : python3 tools/necro/necrolib_d.py all)

    import necrolib_d as nd
    m = nd.Model("necro_potence")                # os racine, os "detail", atlas du groupe (4 variantes)
    m.box(m.root, "poteau", x0, y0, z0, x1, y1, z1, "wood_v")     # boite alignee, coordonnees en BLOCS
    m.plane(w, "tissu", "+z", x0, y0, z, x1, y1, z, "cloth_a")    # PLAN : epaisseur 0, une seule face (cut_*)
    b = m.bone("caisse", pivot=(x, y, z), rot=nd.rz(12))          # os tourne (statique) : boites a plat dedans
    w = m.bone("wave_0", pivot=(x, y_haut, z))                    # os anime (contrat D du brief)
    m.fx("fx_flame_0", (x, y, z))                                 # os VIDE = point de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    nd.finish(m, light=10, sources=...)          # resolve + lumiere cuite + export + descripteurs + icones + audit

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Pixel art Minecraft, 16 px/bloc. Materiaux "tile" plaques a 16 px par bloc sur les
coordonnees du monde (les boites voisines se raccordent) ; "stretch" = image etiree sur la face ; "cut" = image a
DECOUPES (alpha 0 / 255) reservee aux PLANS (tissus dechires, herbes, mousse pendante).

ATLAS DU GROUPE : textures/entity/necro_d_<necrotique|sang|impie|spectral>.png, 512 x 512, MEME disposition ; chaque
peintre recoit la palette de la variante. NE CHANGENT PAS selon la variante : bois, pierre violacee, fer, os, corde,
cire blanche, livres, parchemin, mousse et herbe. CHANGENT : tissus (violet/noir, rouge/noir, vert pourri, turquoise
pale), toile du camp (teinte + taches), cire des bougies colorees, flammes, potions, lueurs, traces (os only_<v>_*).

QUALITE (audit() ci-dessous, ZERO defaut exige, 4 variantes) : paires de faces paralleles qui se recouvrent a moins de
1/64 (deux sens, os only_<v> de la variante visibles), cubes < 1/64 (sauf PLANS : epaisseur 0 et une seule face, nom
cut_*), texels alpha hors {0, 255}, faces pleines sur texels transparents (seuls les plans cut_* sur des materiaux
"cut" peuvent montrer des decoupes), trous parasites (rendus de couverture de tools/forge/forge_audit.py, plans et os
detail exclus), contrat (os fx_* vides et de type connu, os animes a la racine avec leurs cubes, pivots, os flicker_ /
pulse_ = cubes glow*, <= 400 cubes, bornes). resolve() retire les faces cachees et ecarte les faces en conflit, repere
par repere (os tournes) ; les plans sont translates d'un bloc.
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
import forgelib_deco as fd  # noqa: E402  (Painter, Box, conventions UV)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out137")
REF_DIR = os.path.join(SCRATCH, "ref137")
VARIANTS = ("necrotique", "sang", "impie", "spectral")
GROUP = "d"
TEX = 512
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
ANIM = ("float_", "spin_", "sway_", "wave_", "wavez_", "flicker_", "bob_")     # os dont les cubes BOUGENT
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (scratchpad/ref137/necro2_<n>.png, etiquette retiree en bas)
REF_CASES = {"necro_charrette_brisee": ("necro2_01.png", 212), "necro_camp_abandonne": ("necro2_02.png", 212),
             "necro_panneau_funeraire": ("necro2_06.png", 200), "necro_caisses_eventrees": ("necro2_07.png", 200),
             "necro_groupement_bougies": ("necro2_11.png", 192), "necro_potence": ("necro2_12.png", 192),
             "necro_table_necromantique": ("necro2_14.png", 192)}

# ---------------------------------------------------------------- palettes (relevees sur necro2.png)
# couleurs NATURELLES, identiques pour les 4 variantes : (base, clair, sombre)
_NAT = dict(
    wood=("76503a", "9e6e4c", "3c2418"), wood_l=("8c5c3a", "b47e52", "4a2c18"), wood_d=("3a2820", "523a2e", "1c120c"),
    wood_p=("7c6274", "a48c9e", "46364a"), wood_s=("8c5e4e", "b28474", "50322a"),
    stone=("7a6a7e", "a496aa", "483a4e"), soil=("4a3438", "684a4c", "281a1e"),
    moss=("7c8e18", "bccc36", "3c4a0c"), grass=("8c9e1e", "cad83e", "44540e"), bone=("dccaa8", "f6e8ca", "9a8464"),
    iron=("3c3a44", "6c6a76", "1c1a22"), rope=("aa8650", "d2ae72", "624822"), wax=("eee0d8", "fff8f4", "b8a29e"),
    canvas=("d4b48c", "eed8b0", "8e6e4c"), inner=("3c2a24", "543c32", "1c120e"), parch=("dabc8c", "f2dfb4", "9a7a4c"),
    blue=("4a62b0", "7c94e2", "26366e"), red=("8c3626", "b44c36", "4a1810"), brown=("6e4a2c", "926642", "3a2412"),
    jar=("8c541e", "ba7a30", "4a2a0e"), cork=("8c5a32", "b27c4c", "583418"), glass=("b4c8ce", "eef8fa", "748c94"),
    ash=("2e282a", "4c4448", "141012"), char=("221a18", "3e302a", "0c0908"),
)
NAT = {k: tuple(rgb(c) for c in v) for k, v in _NAT.items()}
MORTAR = rgb("2a2030")
SOCKET = rgb("2a1c1a")

# couleurs qui CHANGENT selon la variante
_VAR = {
    "necrotique": dict(g="a63cff", gl="dc9cff", gd="5a1c9a", gw="f6e0ff", cloth=("6a2a88", "9448b6", "381450"),
                       clk="1a1020", waxv=("8e2ad0", "c272f6", "4a1680"), tr=("7a3cb0", "aa68e2", "3c1660")),
    "sang": dict(g="e8201c", gl="ff7864", gd="7a0a0a", gw="ffd4c4", cloth=("a41c26", "cc383e", "5a0c12"),
                 clk="1e0a0a", waxv=("b41e1e", "e2563e", "5e0a0a"), tr=("8a1010", "c42020", "4a0606")),
    "impie": dict(g="46e02a", gl="b0ff74", gd="1c7a12", gw="e8ffd0", cloth=("5c6a1e", "86962e", "2e380e"),
                  clk="2c2612", waxv=("4aa424", "90da52", "22580e"), tr=("4e8c14", "8cd22a", "26480a")),
    "spectral": dict(g="2cd2ea", gl="a4f4ff", gd="0e6688", gw="e4fdff", cloth=("7ec2c8", "c0eeee", "3c8090"),
                     clk="2a4a54", waxv=("38b8d4", "94eaf6", "146a84"), tr=("cfeef6", "ffffff", "8ec6d8")),
}


def _pal(v):
    d = dict(NAT)
    for k, c in _VAR[v].items():
        d[k] = tuple(rgb(x) for x in c) if isinstance(c, tuple) else rgb(c)
    # toile du camp : beige teinte par la variante
    cb, cl, cd = NAT["canvas"]
    t = d["cloth"]
    k = 0.2 if v != "spectral" else 0.32
    d["canvas_v"] = (mix(cb, t[0], k), mix(cl, t[1], k * 0.8), mix(cd, t[2], k))
    return d


PAL = {v: _pal(v) for v in VARIANTS}


# ---------------------------------------------------------------- peintre (avec texels transparents)
class Painter(fd.Painter):
    def clear(self, i, j, c=(0, 0, 0)):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            self.a[self.v0 + j, self.u0 + i] = (c[0], c[1], c[2], 0)

    def opaque(self, i, j):
        return 0 <= i < self.w and 0 <= j < self.h and self.a[self.v0 + j, self.u0 + i, 3] == 255


def _blob(p, i, j, r, col, k=0.7, prob=0.8):
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            if di * di + dj * dj <= r * r + 1 and p.rng.random() < prob:
                ii, jj = i + di, j + dj
                if p.opaque(ii, jj):
                    p.put(ii, jj, mix(p.get(ii, jj), col, k))


# ---------------------------------------------------------------- peintres naturels
def p_planks(key, vertical=False, ph=4, wear=1.0):
    """Planches vieillies : lattes de ph px (horizontales, ou verticales si vertical), ton propre par latte, joints
    sombres, aboutements, clous, fentes, usure claire sur l'arete."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        W, H = (p.w, p.h) if not vertical else (p.h, p.w)

        def put(i, j, c):           # i le long des lattes, j en travers
            if vertical:
                p.put(j, i, c)
            else:
                p.put(i, j, c)
        for j0 in range(0, H, ph):
            tone = p.jit(b, 10)
            phs = rng.uniform(0, 6.3)
            joints = sorted(rng.sample(range(W), 2))
            for dj in range(ph):
                for i in range(W):
                    if dj == ph - 1:
                        c = d
                    elif dj == 0:
                        c = mix(tone, l, 0.32 * wear)
                    else:
                        g = math.sin(i * 0.37 + phs + dj * 1.7) + 0.6 * math.sin(i * 0.11 + phs * 2)
                        c = shade(tone, 1.0 + 0.05 * g)
                        if abs(g) > 1.25:
                            c = mix(c, d, 0.35)
                    if i in joints:
                        c = d if dj < ph - 1 else c
                    put(i, j0 + dj, p.jit(c, 3))
            for jt in joints:            # clous pres des aboutements
                if rng.random() < 0.7 and ph >= 3:
                    put((jt + 2) % W, j0 + 1, mix(V["iron"][1], d, 0.3))
            if rng.random() < 0.5:       # fente
                i0 = rng.randrange(W)
                for k in range(rng.randint(3, 9)):
                    put((i0 + k) % W, j0 + 1 + (k // 4) % max(1, ph - 2), shade(d, 0.9))
        for _ in range(int(W * H / 140 * wear)):    # eclats clairs / taches sombres
            i, j = rng.randrange(W), rng.randrange(H)
            put(i, j, mix(l, b, 0.3) if rng.random() < 0.5 else mix(d, b, 0.4))
    return paint


def p_wood_p(p, V, var):
    """Bois peint gris violace delave (cornieres de la charrette, cadres des caisses) : cellules, peinture ecaillee
    qui laisse voir le bois brun."""
    b, l, d = V["wood_p"]
    p.cells(b, l, d, 3, 2, 9, 0.3, 0.35, True)
    rng = p.rng
    wb = V["wood"][0]
    for _ in range(p.w * p.h // 70):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for k in range(rng.randint(1, 4)):
            p.put(i + k, j, mix(wb, d, 0.2))
    for _ in range(p.w // 3):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(l, (255, 255, 255), 0.15))


def p_stone(p, V, var):
    """Pierre violacee en moellons : cellules 2 x 2, fissures sombres, eclats clairs."""
    b, l, d = V["stone"]
    p.cells(b, l, d, 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, MORTAR)
            i += rng.choice((-1, 0, 1))
            j += 1


def p_block(moss=False, k=1.0):
    """Pierre taillee biseautee violacee (image etiree sur chaque face) ; moss = mousse verte sur le haut."""
    def paint(p, V, var):
        b, l, d = V["stone"]
        b, l = shade(b, k), shade(l, k)
        w, h = p.w, p.h
        p.cells(b, l, d, 2, 2, 7, 0.08, 0.08)
        for i in range(w):
            p.put(i, 0, mix(l, (255, 255, 255), 0.12))
            p.put(i, h - 1, MORTAR)
            p.put(i, h - 2, mix(p.get(i, h - 2), d, 0.5))
        for j in range(h):
            p.put(0, j, l)
            p.put(w - 1, j, d)
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 6)):
            p.put(i, j, MORTAR)
            i += rng.choice((-1, 0, 1))
            j += 1
        if moss:
            mb, ml, md = V["moss"]
            for i in range(w):
                dd = 2 + int(2.2 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 3)
                for j in range(max(1, dd)):
                    c = ml if j == 0 else (md if j == dd - 1 else mb)
                    p.put(i, j, p.jit(c, 8))
    return paint


def p_cells(key, cw=2, ch=2, noise=10, hi=0.35, lo=0.3, off=True):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(b, l, d, cw, ch, noise, hi, lo, off)
    return paint


def p_soil(p, V, var):
    b, l, d = V["soil"]
    p.cells(b, l, d, 2, 2, 8, 0.25, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 24):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["stone"][0], d, rng.uniform(0.1, 0.5)))


def p_bone(p, V, var):
    b, l, d = V["bone"]
    p.cells(b, l, d, 4, 3, 8, 0.3, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 30):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(p.get(i, j), d if rng.random() < 0.6 else l, 0.3))
    for _ in range(3):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for k in range(rng.randint(2, 5)):
            p.put(i + k // 2, j + k, shade(d, 0.9))


def p_skull(face):
    """Crane (image 16 x 16 etiree) : face avant (orbites, nez, dents) ou cote / dessus (os fissure)."""
    def paint(p, V, var):
        b, l, d = V["bone"]
        p.cells(b, l, d, 4, 4, 6, 0.3, 0.3)
        if face == "front":
            for (i0, i1) in ((2, 7), (9, 14)):
                p.rect(i0, i1, 4, 9, SOCKET, 2)
                p.rect(i0 + 1, i1 - 1, 5, 8, shade(SOCKET, 0.6), 1)
                p.rect(i0, i1, 3, 4, shade(b, 0.8))
            p.rect(7, 9, 9, 12, SOCKET, 2)
            for i in range(3, 13):
                p.put(i, 13, l if i % 2 else SOCKET)
                p.put(i, 14, b if i % 2 else shade(d, 0.7))
            for i in range(16):
                p.put(i, 15, shade(d, 0.9))
        elif face == "jaw":
            for i in range(16):
                for j in range(0, 6):
                    p.put(i, j, l if (i % 3) else SOCKET)
            p.rect(0, 16, 6, 7, d)
        else:
            rng = p.rng
            i, j = rng.randrange(4, 12), 0
            for _k in range(7):
                p.put(i, j, shade(d, 0.8))
                i += rng.choice((-1, 0, 1))
                j += 1
            if face == "side":
                p.rect(5, 10, 6, 10, shade(d, 0.85), 3)      # tempe
    return paint


def p_iron(p, V, var):
    b, l, d = V["iron"]
    p.cells(b, l, d, 2, 2, 6, 0.3, 0.3)
    for i in range(3, p.w, 8):
        for j in range(3, p.h, 8):
            p.put(i, j, mix(l, (255, 255, 255), 0.2))
            p.put(i + 1, j + 1, d)


def p_rope(vertical=True):
    """Corde tressee : brins en diagonale, ombre entre les torons."""
    def paint(p, V, var):
        b, l, d = V["rope"]
        for j in range(p.h):
            for i in range(p.w):
                t = ((j if vertical else i) + (i if vertical else j)) % 4
                c = l if t == 0 else (b if t < 3 else d)
                p.put(i, j, p.jit(c, 5))
    return paint


def p_wax(key):
    """Cire : lisse, coulures verticales plus claires, ombre en bas."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        for j in range(p.h):
            for i in range(p.w):
                p.put(i, j, p.jit(mix(b, l, 0.15 if (i // 3) % 2 else 0.0), 4))
        for _ in range(p.w // 2):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for k in range(rng.randint(3, 9)):
                p.put(i, j + k, mix(l, b, 0.3) if k < 6 else b)
        for _ in range(p.w // 4):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            p.put(i, j, d)
    return paint


def p_cloth_solid(p, V, var):
    """Tissu plein de la variante (bandes nouees, plis) : plis verticaux, taches de l'accent sombre."""
    b, l, d = V["cloth"]
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 6)
        base = mix(b, l, 0.4 * f) if f > 0 else mix(b, d, -0.45 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 5))
    for _ in range(p.w * p.h // 60):
        _blob(p, p.rng.randrange(p.w), p.rng.randrange(p.h), 1, V["clk"], 0.5)


def p_ash(p, V, var):
    b, l, d = V["ash"]
    p.cells(b, l, d, 2, 2, 8, 0.3, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 20):
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(l, (150, 140, 140), rng.uniform(0, 0.5)))


def p_char(p, V, var):
    """Bois carbonise : fibres noires, craquelures claires (cendre)."""
    b, l, d = V["char"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = b if (i + (j // 3)) % 4 else d
            p.put(i, j, p.jit(c, 4))
    for _ in range(p.w * p.h // 16):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["ash"][1], (120, 110, 110), 0.3))


def p_parch(p, V, var):
    b, l, d = V["parch"]
    p.cells(b, l, d, 3, 2, 6, 0.2, 0.2)
    for j in range(3, p.h - 2, 3):
        for i in range(2, p.w - 2):
            if p.rng.random() < 0.55:
                p.put(i, j, mix(rgb("3a2a1e"), b, 0.35))
    for i in range(p.w):
        p.put(i, 0, d)
        p.put(i, p.h - 1, d)


def p_book(key, part):
    """Livre : couverture (part = 'cover'), dos a nervures ('spine') ou tranche des pages ('pages')."""
    def paint(p, V, var):
        b, l, d = V[key]
        w, h = p.w, p.h
        if part == "cover":
            p.cells(b, l, d, 2, 2, 5, 0.2, 0.25)
            for i in range(w):
                p.put(i, 0, d)
                p.put(i, h - 1, d)
            for j in range(h):
                p.put(0, j, d)
                p.put(w - 1, j, d)
            p.rect(2, w - 2, 2, 3, mix(b, rgb("d8b860"), 0.5))
            p.rect(2, w - 2, h - 3, h - 2, mix(b, rgb("d8b860"), 0.5))
        elif part == "spine":
            p.rect(0, w, 0, h, b, 5)
            for i in range(2, w, 5):
                for j in range(h):
                    p.put(i, j, mix(b, rgb("d8b860"), 0.55))
            for i in range(w):
                p.put(i, 0, d)
                p.put(i, h - 1, d)
        else:
            cream, line = rgb("eadcbc"), rgb("b8a888")
            for j in range(h):
                for i in range(w):
                    if j < 2 or j >= h - 2:
                        c = b if j in (0, h - 1) else d
                    else:
                        c = line if j % 2 else cream
                    p.put(i, j, p.jit(c, 3))
    return paint


def p_flat(key, k=1.0, noise=6):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(shade(b, k), l, d, 2, 2, noise, 0.25, 0.25)
    return paint


def p_glass(p, V, var):
    b, l, d = V["glass"]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(b, d, 0.25)
            if i in (1, 2):
                c = l
            if i in (0, w - 1):
                c = d
            p.put(i, j, p.jit(c, 4))


# ---------------------------------------------------------------- peintres magiques (couleur de la variante)
def p_glow(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            p.put(i, j, p.jit(mix(V["gl"], V["g"], min(1, dd)), 6))
    p.put(w // 2, h // 2, V["gw"])
    p.put(w // 2 - 1, h // 2 - 1, V["gw"])


def p_flame_k(k):
    """Langue de flamme : 0 = coeur blanc (bas), 1 = corps clair, 2 = pointe saturee."""
    def paint(p, V, var):
        w, h = p.w, p.h
        a, b = ((V["gw"], mix(V["gw"], V["gl"], 0.5)), (V["gl"], V["g"]), (V["g"], mix(V["g"], V["gd"], 0.5)))[k]
        for j in range(h):
            t = j / max(1, h - 1)
            for i in range(w):
                c = mix(b, a, t)
                if i in (0, w - 1):
                    c = mix(c, V["g"], 0.3)
                p.put(i, j, p.jit(c, 5))
    return paint


def p_rune(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dd = max(abs(i + 0.5 - w / 2), abs(j + 0.5 - h / 2)) / (w / 2)
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, dd * 1.4)), 4))


def p_potion(p, V, var):
    """Potion lumineuse (corps de fiole) : liquide de la variante, reflet blanc, niveau plus clair en haut."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["g"], V["gd"], 0.25 + 0.5 * (j / h))
            if j < 3:
                c = mix(V["gl"], V["g"], j / 3)
            if i in (2, 3) and 3 < j < h - 4:
                c = V["gw"]
            if i in (0, w - 1) or j == h - 1:
                c = mix(c, V["gd"], 0.6)
            p.put(i, j, p.jit(c, 5))
    p.put(w - 4, h // 2, V["gw"])
    p.put(w - 5, h // 2 + 3, V["gl"])


def p_potion_d(p, V, var):
    """Fiole sombre (liquide non lumineux, teinte de la variante assombrie) avec reflet de verre."""
    g = mix(V["g"], rgb("202018"), 0.45)
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(g, V["gd"], 0.4 * j / h)
            if j < 3:
                c = mix(V["glass"][0], g, j / 3)
            if i in (1, 2) and 2 < j < h - 3:
                c = mix(V["glass"][1], g, 0.3)
            if i in (0, w - 1):
                c = mix(c, rgb("101010"), 0.4)
            p.put(i, j, p.jit(c, 5))


def p_potion_nat(key):
    """Fiole de couleur naturelle (verte, brune) : liquide opaque, reflet de verre, niveau clair en haut."""
    cols = {"green": (rgb("4e9a3a"), rgb("8ad26a"), rgb("23501a")), "brown": (rgb("8a5a24"), rgb("c08a44"), rgb("4a2c10"))}

    def paint(p, V, var):
        b, l, d = cols[key]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = mix(b, d, 0.45 * j / h)
                if j < 3:
                    c = mix(V["glass"][0], l, j / 3)
                if i in (2, 3) and 3 < j < h - 3:
                    c = mix(V["glass"][1], l, 0.35)
                if i in (0, w - 1):
                    c = mix(c, rgb("101010"), 0.35)
                p.put(i, j, p.jit(c, 5))
    return paint


def p_trace(kind):
    """Traces de variante (os only_<v>_*) : sang frais, poison verdatre, givre."""
    def paint(p, V, var):
        if kind == "blood":
            p.cells(rgb("8a1010"), rgb("c42020"), rgb("4a0606"), 2, 2, 10, 0.25, 0.3)
            for _ in range(4):
                p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("e85050"))
        elif kind == "poison":
            p.cells(rgb("5a8a1a"), rgb("a6d636"), rgb("2c4a0a"), 2, 2, 10, 0.3, 0.3)
            for _ in range(5):
                p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("d8ff7a"))
        else:
            p.cells(rgb("cfeef6"), rgb("ffffff"), rgb("8ec6d8"), 2, 2, 8, 0.4, 0.3)
    return paint


def p_void(p, V, var):
    p.rect(0, p.w, 0, p.h, rgb("120c10"), 3)


# ---------------------------------------------------------------- images a decoupes (plans)
def _torn_mask(rng, w, h, top, lmin, lmax, holes, sw, hole_r=(0.8, 2.2)):
    lens = [h] * w
    i = 0
    while i < w:
        s = rng.randint(*sw)
        L = int(round(h * rng.uniform(lmin, lmax)))
        for di in range(s):
            if i + di < w:
                lens[i + di] = max(top + 1, min(h, L + rng.choice((-1, 0, 0, 0, 1))))
        i += s
    mask = np.zeros((h, w), bool)
    for i in range(w):
        mask[:lens[i], i] = True
    for _ in range(holes):
        cx, cy = rng.uniform(1.5, w - 1.5), rng.uniform(top + 1.5, max(top + 2, min(lens) * 0.85 + 2))
        rx, ry = rng.uniform(*hole_r), rng.uniform(hole_r[0] + 0.2, hole_r[1] + 0.6)
        for j in range(h):
            for i in range(w):
                if ((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1:
                    mask[j, i] = False
    return mask, lens


def _paint_torn(p, mask, lens, b, l, d, k, top=2, folds=5.0, stains=1.0):
    rng = p.rng
    ph = rng.uniform(0, 6.3)
    for j in range(p.h):
        for i in range(p.w):
            if not mask[j, i]:
                p.clear(i, j, d)
                continue
            f = math.sin(i * 2 * math.pi / folds + ph)
            c = mix(b, l, 0.42 * f) if f > 0 else mix(b, d, -0.42 * f)
            if j < top:
                c = mix(c, d, 0.25)
            if j >= lens[i] - 2:
                c = mix(c, d, 0.45)
            # bord d'un trou : plus sombre
            if any(0 <= j + dj < p.h and 0 <= i + di < p.w and not mask[j + dj, i + di] and j + dj < lens[i + di]
                   for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = mix(c, d, 0.35)
            p.put(i, j, p.jit(c, 5))
    for _ in range(int(p.w * p.h / 55 * stains)):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1, 2)), k, 0.55, 0.7)


def p_cloth_cut(seed, top=2, lmin=0.5, lmax=1.0, holes=2, sw=(2, 4), key="cloth", folds=5.0, slope=0.0):
    """Tissu dechire qui pend (PLAN) : bord haut plein, lanieres de longueurs inegales, trous (alpha 0), plis,
    taches de l'accent sombre. key = 'cloth' (couleur de la variante) ou 'canvas_v' (toile du camp) ; slope = le
    bord haut descend de slope px de gauche a droite (tissu pose sur une arete inclinee)."""
    def paint(p, V, var):
        rng = random.Random(seed)
        mask, lens = _torn_mask(rng, p.w, p.h, top, lmin, lmax, holes, sw)
        if slope:
            for i in range(p.w):
                cut = int(round(slope * (i + 0.5) / p.w)) if slope > 0 else int(round(-slope * (p.w - i - 0.5) / p.w))
                mask[:cut, i] = False
        b, l, d = V[key]
        k = V["clk"] if key == "cloth" else mix(V["cloth"][2], V["canvas"][2], 0.4)
        _paint_torn(p, mask, lens, b, l, d, k, top, folds, 1.0 if key == "cloth" else 0.45)
    return paint


def p_cloth_top(seed, key="cloth"):
    """Partie posee du tissu (PLAN horizontal) : pleine, deux petits trous, plis."""
    def paint(p, V, var):
        rng = random.Random(seed)
        mask = np.ones((p.h, p.w), bool)
        for _ in range(2):
            ci, cj = rng.randrange(1, p.w - 1), rng.randrange(1, p.h - 1)
            mask[cj, ci] = False
            if rng.random() < 0.5 and ci + 1 < p.w:
                mask[cj, ci + 1] = False
        b, l, d = V[key]
        k = V["clk"] if key == "cloth" else V["cloth"][2]
        _paint_torn(p, mask, [p.h] * p.w, b, l, d, k, 0, 6.0, 1.0)
    return paint


def p_grass_cut(seed):
    """Touffe d'herbe (PLAN) : brins de 1 px de hauteurs variees, pointes jaunes."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["grass"]
        for j in range(p.h):
            for i in range(p.w):
                p.clear(i, j, d)
        i = rng.randint(0, 1)
        while i < p.w:
            H = rng.randint(p.h // 3, p.h)
            lean = rng.choice((-1, 0, 0, 1))
            x = i
            for t in range(H):
                j = p.h - 1 - t
                if t and t % 4 == 0:
                    x += lean
                c = d if t < 2 else (l if t > H - 3 else b)
                p.put(x, j, p.jit(c, 8))
            i += rng.randint(1, 3)
    return paint


def p_moss_cut(seed, lmin=0.3):
    """Mousse pendante (PLAN) : bourrelet au bord haut, puis meches fines (1-2 px) de longueurs variees separees
    par des vides, petites feuilles qui debordent d'un pixel, bout plus sombre."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["moss"]
        w, h = p.w, p.h
        mask = np.zeros((h, w), bool)
        lens = [0] * w
        mask[:2, :] = True
        i = 0
        while i < w:
            if rng.random() < 0.85:
                sw = rng.choice((1, 2, 2))
                L = int(round(h * rng.uniform(lmin, 1.0)))
                x = i
                for j in range(2, L):
                    if j > 3 and rng.random() < 0.12:
                        x = min(w - 1, max(0, x + rng.choice((-1, 1))))
                    for dx in range(sw):
                        if x + dx < w:
                            mask[j, x + dx] = True
                            lens[x + dx] = max(lens[x + dx], j + 1)
                    if rng.random() < 0.18:
                        xx = x + rng.choice((-1, sw))
                        if 0 <= xx < w:
                            mask[j, xx] = True
                            lens[xx] = max(lens[xx], j + 1)
                i += sw + rng.choice((0, 1, 1))
            else:
                i += 1
        for j in range(h):
            for i in range(w):
                if not mask[j, i]:
                    p.clear(i, j, d)
                    continue
                c = l if j == 0 else (d if j >= lens[i] - 1 and j > 1 else b)
                if rng.random() < 0.2:
                    c = mix(c, l, 0.5)
                p.put(i, j, p.jit(c, 9))
    return paint


# ---------------------------------------------------------------- toile du camp (formes de la planche, case 2)
TENT = dict(zf=0.4375, zb=-1.1875, A=(0.125, 2.9375), L=(-1.375, 2.125), S1=(-0.875, 1.8125), S2=(0.8125, 1.875),
            R=(1.3125, 2.1875), X0=-1.4375, X1=1.4375, GY0=1.625, GY1=3.0,
            # pans qui pendent derriere la bande haute : (x0, x1, haut)
            flaps=((-1.3125, -0.3125, 1.75), (-0.3125, 0.5625, 2.1875), (0.5625, 1.3125, 1.8125)))


def tent_flap_top(x):
    for x0, x1, top in TENT["flaps"]:
        if x0 - 1e-9 <= x <= x1 + 1e-9:
            return top
    return None


def tent_top(x):
    """Bord haut de la toile (front et fond) : L -> S1 -> A -> S2 -> R."""
    pts = [TENT["L"], TENT["S1"], TENT["A"], TENT["S2"], TENT["R"]]
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def p_canvas_gable(p, V, var):
    """Bande haute de la toile, face avant (PLAN fixe) : suit le bord L-S1-A-S2-R, bas en lanieres, petits trous."""
    rng = random.Random(77)
    X0, Y1 = TENT["X0"], TENT["GY1"]
    mask = np.zeros((p.h, p.w), bool)
    lens = [0] * p.w
    band = 3
    for i in range(p.w):
        x = X0 + (i + 0.5) / 16
        if x < TENT["L"][0] - 0.02 or x > TENT["R"][0] + 0.02:
            continue
        top = tent_top(x)
        ft = tent_flap_top(x)
        if i % 2 == 0:
            band = rng.randint(2, 4)
        low = (ft - band / 16) if ft is not None else (top - 3 / 16)
        low = min(low, top - 2.5 / 16)
        for j in range(p.h):
            y = Y1 - (j + 0.5) / 16
            if y <= top + 0.02 and y >= low:
                mask[j, i] = True
                lens[i] = j + 1
    for _ in range(3):
        i = rng.randrange(4, p.w - 4)
        js = np.nonzero(mask[:, i])[0]
        if len(js) > 3:
            mask[js[len(js) // 2], i] = False
    b, l, d = V["canvas_v"]
    _paint_torn(p, mask, lens, b, l, d, mix(V["cloth"][2], d, 0.4), 0, 7.0, 0.45)


def p_tent_back(inner):
    """Fond de la tente (PLAN) : triangle sous le bord L-S1-A-S2-R jusqu'au sol ; inner = face interieure sombre."""
    def paint(p, V, var):
        X0, Y1 = TENT["X0"], TENT["GY1"]
        mask = np.zeros((p.h, p.w), bool)
        for i in range(p.w):
            x = X0 + (i + 0.5) / 16
            if x < TENT["L"][0] - 0.02 or x > TENT["R"][0] + 0.02:
                continue
            top = tent_top(x)
            for j in range(p.h):
                y = Y1 - (j + 0.5) / 16
                if y <= top + 0.02:
                    mask[j, i] = True
        lens = [p.h] * p.w
        if inner:
            b, l, d = V["inner"]
            _paint_torn(p, mask, lens, b, l, d, shade(d, 0.7), 0, 9.0, 1.0)
        else:
            b, l, d = V["canvas_v"]
            _paint_torn(p, mask, lens, b, l, d, mix(V["cloth"][2], d, 0.4), 0, 8.0, 0.45)
    return paint


def p_canvas_roof(seed):
    """Toit de toile (PLAN incline) : coutures, taches, deux trous."""
    def paint(p, V, var):
        rng = random.Random(seed)
        mask = np.ones((p.h, p.w), bool)
        for _ in range(2):
            cx, cy, r = rng.uniform(4, p.w - 4), rng.uniform(4, p.h - 4), rng.uniform(1.0, 1.8)
            for j in range(p.h):
                for i in range(p.w):
                    if math.hypot(i + 0.5 - cx, j + 0.5 - cy) <= r:
                        mask[j, i] = False
        b, l, d = V["canvas_v"]
        _paint_torn(p, mask, [p.h] * p.w, b, l, d, mix(V["cloth"][2], d, 0.4), 0, 9.0, 0.45)
        for j in range(0, p.h, 7):
            for i in range(p.w):
                if p.opaque(i, j):
                    p.put(i, j, mix(p.get(i, j), d, 0.35))
    return paint


# ---------------------------------------------------------------- panneaux du panneau funeraire
def p_sign(kind):
    """Planche peinte (image etiree, 1 texel = 1 px) : 'skull' = crane peint ; 'text' = runes 'Bɛn' + crane ;
    'plain' = nue."""
    def paint(p, V, var):
        b, l, d = V["wood_s"]
        w, h = p.w, p.h
        rng = p.rng
        seam = h // 2
        for j in range(h):
            for i in range(w):
                c = b
                if j == 0:
                    c = mix(b, l, 0.45)
                if j == seam:
                    c = mix(b, d, 0.6)
                if j == seam + 1:
                    c = mix(b, l, 0.2)
                if j == h - 1:
                    c = d
                c = shade(c, 1 + 0.06 * math.sin(i * 0.45 + j * 1.3))
                p.put(i, j, p.jit(c, 4))
        for _ in range(w // 3):
            p.put(rng.randrange(w), rng.randrange(h), mix(d, b, 0.4))
        for jt in rng.sample(range(2, w - 2), 2):
            p.put(jt, 1, V["iron"][1])
        paint_c = rgb("ece2d2")
        shadow = rgb("3a2420")

        def skull(cx):
            rows = [".#####.", "#######", "#..#..#", "#..#..#", "###.###", ".#####.", ".#.#.#."]
            y0 = max(0, (h - 8) // 2)
            for jj, row in enumerate(rows):
                for ii, ch in enumerate(row):
                    if y0 + jj >= h - 1:
                        continue
                    if ch == "#":
                        p.put(cx + ii, y0 + jj, paint_c)
                    elif 2 <= jj <= 4 or jj == 6:
                        p.put(cx + ii, y0 + jj, shadow)
        if kind == "skull":
            skull(int(w * 0.36))
        elif kind == "text":
            glyphs = (["##.", "#.#", "##.", "#.#", "##."], [".##", "#..", ".#.", "#..", ".##"],
                      ["...", "##.", "#.#", "#.#", "#.#"])
            x = 6
            for g in glyphs:
                for jj, row in enumerate(g):
                    for ii, ch in enumerate(row):
                        if ch == "#":
                            p.put(x + ii, 1 + jj, paint_c)
                x += 4
            skull(w - 10)
    return paint


# ---------------------------------------------------------------- materiaux : nom -> (mode, largeur, hauteur, peintre)
MATERIALS = {
    # tuiles 64 (planches, pierre)
    "wood": ("tile", 64, 64, p_planks("wood")),
    "wood_v": ("tile", 64, 64, p_planks("wood", True)),
    "wood_l": ("tile", 64, 64, p_planks("wood_l")),
    "wood_lv": ("tile", 64, 64, p_planks("wood_l", True, 4, 0.8)),
    "wood_d": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6)),
    "wood_p": ("tile", 64, 64, p_wood_p),
    "wood_s": ("tile", 64, 64, p_planks("wood_s")),
    "stone": ("tile", 64, 64, p_stone),
    "soil": ("tile", 64, 64, p_soil),
    # images a decoupes (plans) et grandes images
    "tent_back_in": ("cut", 46, 48, p_tent_back(True)),
    "tent_back_out": ("cut", 46, 48, p_tent_back(False)),
    "canvas_flap_l": ("cut", 16, 26, p_cloth_cut(201, 3, 0.72, 1.0, 2, (2, 4), "canvas_v", 6.0)),
    "canvas_flap_c": ("cut", 14, 18, p_cloth_cut(202, 4, 0.4, 0.95, 1, (1, 3), "canvas_v", 5.0)),
    "canvas_flap_r": ("cut", 12, 16, p_cloth_cut(203, 4, 0.45, 1.0, 1, (1, 3), "canvas_v", 5.0)),
    "canvas_side": ("cut", 26, 22, p_cloth_cut(204, 3, 0.55, 1.0, 2, (2, 4), "canvas_v", 7.0)),
    "canvas_roof": ("cut", 28, 20, p_canvas_roof(205)),
    "canvas_gable": ("cut", 46, 22, p_canvas_gable),
    "cloth_long": ("cut", 12, 32, p_cloth_cut(301, 2, 0.55, 1.0, 2, (2, 3))),
    "cloth_wide": ("cut", 16, 22, p_cloth_cut(302, 2, 0.45, 1.0, 2, (2, 4))),
    "cloth_crate": ("cut", 15, 20, p_cloth_cut(303, 2, 0.62, 1.0, 1, (1, 3))),
    "cloth_table": ("cut", 11, 19, p_cloth_cut(304, 2, 0.84, 1.0, 2, (1, 3))),
    "cloth_gallows": ("cut", 11, 20, p_cloth_cut(305, 3, 0.5, 1.0, 1, (1, 3))),
    "ribbon": ("cut", 4, 20, p_cloth_cut(306, 2, 0.55, 1.0, 0, (1, 2))),
    "ribbon_b": ("cut", 5, 14, p_cloth_cut(307, 2, 0.5, 1.0, 0, (1, 2))),
    "cloth_top": ("cut", 16, 16, p_cloth_top(308)),
    "cloth_cart": ("cut", 17, 24, p_cloth_cut(309, 3, 0.45, 1.0, 2, (1, 3), slope=3.0)),
    "cloth_rag": ("cut", 8, 12, p_cloth_cut(310, 2, 0.45, 1.0, 1, (1, 3))),
    "moss_drip": ("cut", 8, 16, p_moss_cut(401)),
    "moss_drip_b": ("cut", 6, 12, p_moss_cut(402, 0.4)),
    "moss_drip_c": ("cut", 10, 8, p_moss_cut(403, 0.35)),
    "moss_drip_l": ("cut", 8, 24, p_moss_cut(404, 0.35)),
    "grass_a": ("cut", 8, 8, p_grass_cut(501)),
    "grass_b": ("cut", 8, 6, p_grass_cut(502)),
    "grass_c": ("cut", 6, 5, p_grass_cut(503)),
    "sign_skull": ("stretch", 37, 8, p_sign("skull")),
    "sign_text": ("stretch", 28, 8, p_sign("text")),
    "sign_plain": ("stretch", 25, 6, p_sign("plain")),
    # tuiles 32
    "moss": ("tile", 32, 32, p_cells("moss", 2, 2, 12, 0.4, 0.4)),
    "bone": ("tile", 32, 32, p_bone),
    "iron": ("tile", 32, 32, p_iron),
    "rope": ("tile", 32, 32, p_rope(True)),
    "rope_h": ("tile", 32, 32, p_rope(False)),
    "wax": ("tile", 32, 32, p_wax("wax")),
    "wax_v": ("tile", 32, 32, p_wax("waxv")),
    "cloth_s": ("tile", 32, 32, p_cloth_solid),
    "ash": ("tile", 32, 32, p_ash),
    "char": ("tile", 32, 32, p_char),
    "parch": ("tile", 32, 32, p_parch),
    "jar": ("tile", 32, 32, p_flat("jar")),
    "cork": ("tile", 32, 32, p_flat("cork")),
    "blood": ("tile", 32, 32, p_trace("blood")),
    "poison": ("tile", 32, 32, p_trace("poison")),
    "frost": ("tile", 32, 32, p_trace("frost")),
    # images 16
    "block": ("stretch", 16, 16, p_block(False)),
    "block_moss": ("stretch", 16, 16, p_block(True)),
    "block_d": ("stretch", 16, 16, p_block(False, 0.82)),
    "skull_f": ("stretch", 16, 16, p_skull("front")),
    "skull_s": ("stretch", 16, 16, p_skull("side")),
    "skull_t": ("stretch", 16, 16, p_skull("top")),
    "skull_j": ("stretch", 16, 8, p_skull("jaw")),
    "glow": ("stretch", 16, 16, p_glow),
    "glow_fl_0": ("stretch", 8, 8, p_flame_k(0)),
    "glow_fl_1": ("stretch", 8, 8, p_flame_k(1)),
    "glow_fl_2": ("stretch", 8, 8, p_flame_k(2)),
    "glow_rune": ("stretch", 8, 8, p_rune),
    "glow_potion": ("stretch", 16, 16, p_potion),
    "potion_d": ("stretch", 16, 16, p_potion_d),
    "potion_verte": ("stretch", 16, 16, p_potion_nat("green")),
    "potion_brune": ("stretch", 16, 16, p_potion_nat("brown")),
    "glass": ("stretch", 8, 8, p_glass),
    "void": ("stretch", 8, 8, p_void),
    "book_blue": ("stretch", 16, 16, p_book("blue", "cover")),
    "book_blue_s": ("stretch", 16, 4, p_book("blue", "spine")),
    "book_blue_p": ("stretch", 16, 4, p_book("blue", "pages")),
    "book_red": ("stretch", 16, 16, p_book("red", "cover")),
    "book_red_s": ("stretch", 16, 4, p_book("red", "spine")),
    "book_red_p": ("stretch", 16, 4, p_book("red", "pages")),
    "book_brown": ("stretch", 16, 16, p_book("brown", "cover")),
    "book_brown_s": ("stretch", 16, 4, p_book("brown", "spine")),
    "book_brown_p": ("stretch", 16, 4, p_book("brown", "pages")),
}
CUT = {n for n, (mode, _w, _h, _p) in MATERIALS.items() if mode == "cut"}

# zones de lumiere cuite (sous les materiaux) : decoration -> (x, y, largeur, hauteur)
ZONES = {"necro_groupement_bougies": (0, 320, 512, 112), "necro_table_necromantique": (0, 432, 512, 80)}


class Atlas:
    """Meme disposition pour les 4 variantes ; arr[variant] = tableau RGBA. Les materiaux sont ranges par etageres
    (hauteurs decroissantes) au-dessus des zones de lumiere cuite ; save(owner) repeint les materiaux et la zone de
    owner, et garde les zones des autres decorations telles qu'elles sont dans les fichiers deja ecrits."""

    def __init__(self):
        self.regions = {}
        order = sorted(MATERIALS, key=lambda n: (-MATERIALS[n][2], list(MATERIALS).index(n)))
        x = y = row = 0
        for name in order:
            _mode, w, h, _pa = MATERIALS[name]
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        self.base_rows = y + row
        if self.base_rows > min(z[1] for z in ZONES.values()):
            raise ValueError("materiaux trop nombreux (%d lignes)" % self.base_rows)
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = NAT["stone"][2]
            a[..., 3] = 255
            for i, name in enumerate(MATERIALS):
                _mode, w, h, painter = MATERIALS[name]
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            self.arr[v] = a
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def reset_zone(self, owner):
        zx, zy, zw, zh = ZONES[owner]
        for v in VARIANTS:
            self.arr[v][zy:zy + zh, zx:zx + zw] = self.base[v][zy:zy + zh, zx:zx + zw]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))

    def save(self, owner=None):
        out = {}
        for v in VARIANTS:
            p = self.path(v)
            if owner is not None and os.path.exists(p):
                old = np.array(Image.open(p).convert("RGBA"))
                if old.shape == self.arr[v].shape:
                    for other, (zx, zy, zw, zh) in ZONES.items():
                        if other != owner:
                            self.arr[v][zy:zy + zh, zx:zx + zw] = old[zy:zy + zh, zx:zx + zw]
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


# ---------------------------------------------------------------- rotations (repere des blocs)
def rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def euler_bb(R):
    return [round(float(x), 4) for x in GG.matrix_to_euler_zyx(GG.to_bb_rot(np.asarray(R, float)))]


# ---------------------------------------------------------------- modele (boites alignees, plans, os tournes)
class Bone(fd.Bone):
    def __init__(self, name, pivot=(0, 0, 0), parent=None, rot=None):
        fd.Bone.__init__(self, name, pivot, parent)
        self.rot = None if rot is None else np.array(rot, float)


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


def only_of(bone):
    for b in _chain(bone):
        if b.name.startswith("only_"):
            return b.name.split("_")[1]
    return None


def anim_of(bone):
    for b in _chain(bone):
        if b.name.startswith(ANIM):
            return b
    return None


class Model(fd.Model):
    """Modele a boites alignees + plans, os eventuellement tournes, atlas du groupe D."""
    grow_only = True

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None):
        return Bone(name, pivot, parent or self.root, rot)

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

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
                faces[k] = (mm, MATERIALS[mm][0])
        return faces

    def _finish_box(self, bone, b, rot):
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        b.anim = anim_of(bone)
        b.frame = tuple(id(x) for x in _chain(bone) if x.rot is not None)
        b.detail = any(x.name.startswith("detail") for x in _chain(bone))
        b.plane = getattr(b, "plane", None)
        b.cover = not (b.rot is not None or b.only or b.anim is not None or b.detail or b.plane is not None)
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, ground=True):
        """Boite alignee (lo, hi) en blocs ; rot = matrice 3x3 : boite tournee autour de son centre (hors resolveur).
        Une boite posee au sol (y = 0) n'a pas de face du dessous (jamais vue : le terrain)."""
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
        if ground and lo[1] <= 1e-6 and (rot is None or abs(np.asarray(rot)[1, 1] - 1) < 1e-9):
            faces["-y"] = None
        b = fd.Box(bone, name, lo, hi, faces)
        return self._finish_box(bone, b, rot)

    def cbox(self, bone, name, c, s, mat, rot=None, ground=True):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot, ground)

    def plane(self, bone, name, key, x0, y0, z0, x1, y1, z1, mat, rot=None):
        """PLAN : boite d'epaisseur 0 sur l'axe de key, une seule face (key) ; le chargeur la dessine des deux cotes.
        Nom prefixe cut_ (decoupes permises). rot = rotation autour de son centre."""
        k, s = fd._axis(key)
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        if abs(hi[k] - lo[k]) > 1e-9:
            raise ValueError("plan %s : epaisseur non nulle sur %s" % (name, key))
        faces = {kk: None for kk in KEYS}
        faces[key] = (mat, MATERIALS[mat][0])
        nm = name if name.startswith("cut_") else "cut_" + name
        b = fd.Box(bone, nm, lo, hi, faces)
        b.plane = k
        return self._finish_box(bone, b, rot)

    # ------------------------------------------------------------ faces et resolveur (par repere)
    def face_list(self, boxes=None, drawn_only=True):
        out = []
        for b in (self.boxes if boxes is None else boxes):
            if b.rot is not None:
                continue
            for key in KEYS:
                if drawn_only and (b.faces[key] is None or key in b.culled):
                    continue
                k, s = fd._axis(key)
                o = [j for j in range(3) if j != k]
                p = b.hi[k] if s > 0 else b.lo[k]
                out.append((k, s, p, b.lo[o[0]], b.hi[o[0]], b.lo[o[1]], b.hi[o[1]], b, key, b.frame))
        return out

    def _rot_faces(self):
        """Faces DESSINEES des boites tournees qui restent alignees sur un axe de leur repere (obstacles fixes)."""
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
                        for sl in (1, -1):
                            key = ("+" if sl > 0 else "-") + "xyz"[j]
                            if b.faces[key] is None:
                                continue
                            sw = sl * (1 if b.rot[k, j] > 0 else -1)
                            out.append((k, sw, float(c[k] + sw * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name, b.frame))
        return out

    @staticmethod
    def _world(bone, p):
        p = np.asarray(p, float)
        for x in _chain(bone):
            if x.rot is not None:
                p = np.asarray(x.pivot) + x.rot @ (p - np.asarray(x.pivot))
        return p

    @staticmethod
    def _local(bone, p):
        p = np.asarray(p, float)
        for x in reversed(_chain(bone)):
            if x.rot is not None:
                p = np.asarray(x.pivot) + x.rot.T @ (p - np.asarray(x.pivot))
        return p

    def _cross_z_faces(self):
        """Faces z d'un repere tourne autour de z (elles restent paralleles d'un repere a l'autre), ramenees dans
        chaque AUTRE repere comme obstacles fixes (rectangle englobant)."""
        reps = {}
        for b in self.boxes:
            reps.setdefault(b.frame, b.bone)
        if len(reps) < 2:
            return []
        ok = {}
        for f, bone in reps.items():
            ok[f] = all(abs(x.rot[2, 2] - 1) < 1e-9 for x in _chain(bone) if x.rot is not None)
        out = []
        for b in self.boxes:
            if b.rot is not None or not ok[b.frame]:
                continue
            for key in ("+z", "-z"):
                if b.faces[key] is None or key in b.culled:
                    continue
                s = 1 if key == "+z" else -1
                z = b.hi[2] if s > 0 else b.lo[2]
                world = [self._world(b.bone, (x, y, z)) for x in (b.lo[0], b.hi[0]) for y in (b.lo[1], b.hi[1])]
                for g, gb in reps.items():
                    if g == b.frame or not ok[g]:
                        continue
                    loc = np.array([self._local(gb, w) for w in world])
                    out.append((2, s, float(loc[0, 2]), loc[:, 0].min(), loc[:, 0].max(), loc[:, 1].min(), loc[:, 1].max(),
                                None, b.name, g))
        return out

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Paires de faces paralleles < 1/64 qui se recouvrent ; same : fs_a == fs_b, chaque paire une fois, dans un
        ordre DETERMINISTE (indices, jamais les adresses memoire)."""
        buckets = {}
        for j, f in enumerate(fs_b):
            buckets.setdefault((f[0], int(math.floor(f[2] * 64)), f[9]), []).append((j, f))
        out = []
        for i, fa in enumerate(fs_a):
            for d in (-1, 0, 1):
                for j, fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d, fa[9]), ()):
                    if fb[7] is fa[7] or (same and j <= i):
                        continue
                    if abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    @staticmethod
    def _count(fs, buckets, exclude):
        n = 0
        for fa in fs:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d, fa[9]), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    def resolve(self, fixed=(), passes=60, verbose=True):
        """Retire les faces cachees puis ecarte les paires de faces paralleles a moins de 1/64 qui se recouvrent (dans
        un meme repere) : une face avance de 1/64 a 1/16 (jamais une face en contact ne recule), un PLAN est translate."""
        fixed0 = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        H = 1.0 / 64
        for it in range(passes):
            self._cull()
            fixed = fixed0 + self._cross_z_faces()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed)
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine + fixed:
                buckets.setdefault((f[0], int(math.floor(f[2] * 64)), f[9]), []).append(f)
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
                        for dd in (-1, 0, 1) for c in buckets.get((k, int(math.floor(f[2] * 64)) + dd, f[9]), ()))
                    for d in (1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        recede = 1 if (self.grow_only and b.plane is None and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane is not None:
                            lo[k] = hi[k] = target
                        elif s > 0:
                            hi[k] = target
                        else:
                            lo[k] = target
                        if b.plane is None and (hi[k] - lo[k] < MIN_TH - 1e-9 or lo[1] < -1e-9):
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
        """Retire les faces cachees : face contenue dans une autre boite (statique, ou du meme os anime) du meme
        repere QUI DEPASSE du cote de la normale."""
        n = 0
        cov = [b for b in self.boxes if b.rot is None and b.plane is None and not b.only and not b.detail]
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
                    if c is b or c.frame != b.frame:
                        continue
                    if not (c.anim is None or c.anim is b.anim):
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
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        U, V, rw, rh = self.atlas.regions[mat]
        if mode in ("stretch", "cut"):
            return [U, V, U + rw, V + rh]
        uvax = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
                "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}[key]
        out = []
        for (ax, sg), R0, RW in ((uvax[0], U, rw), (uvax[1], V, rh)):
            start = b.lo[ax] if sg > 0 else b.hi[ax]
            w = (b.hi[ax] - b.lo[ax]) * PPB
            off = (sg * start * PPB) % RW
            if w >= RW:
                off, w = 0, RW
            elif off + w > RW:
                off = RW - w
            out.append((R0 + off, R0 + off + w))
        return [round(out[0][0], 4), round(out[1][0], 4), round(out[0][1], 4), round(out[1][1], 4)]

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
                    euler = euler_bb(b.rot)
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
            g = {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": self._uuid(), "export": True,
                 "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                 "children": children}
            if getattr(bone, "rot", None) is not None:
                g["rotation"] = euler_bb(bone.rot)
            return g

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


def placed(R, c0, p):
    """Point p tourne de R autour de c0."""
    return np.asarray(c0, float) + np.asarray(R, float) @ (np.asarray(p, float) - np.asarray(c0, float))


def rbox(m, bone, name, c, s, mat, R, c0=None, ground=False):
    """Boite de centre c et tailles s, tournee de R (autour de c0, par defaut son centre)."""
    c = np.asarray(c, float) if c0 is None else placed(R, c0, c)
    return m.box(bone, name, *(c - np.asarray(s) / 2), *(c + np.asarray(s) / 2), mat,
                 rot=None if np.allclose(R, np.eye(3)) else R, ground=ground)


def wheel(m, bone, name, c, r, th=3 * P, rim=2.5 * P, hub=0.19, spokes=8, skip_rim=(), skip_spoke=(), R=None,
          mat="wood", hub_mat="wood_d", cap_mat="iron", phase=0.0, n_rim=12, spoke_w=1.5 * P):
    """Roue de charrette a RAYONS dans le plan x-y (face +z), centre c, rayon r (milieu de la jante) : jante ronde de
    n_rim segments droits (epaisseurs alternees 3 / 2 px), spokes rayons de spoke_w de large et 1 px d'epaisseur qui
    partent du moyeu sans se toucher, moyeu octogonal (deux carres) et chapeau d'essieu. R = inclinaison de toute la
    roue (autour de c). skip_* = pieces cassees."""
    c = np.asarray(c, float)
    R0 = (np.eye(3) if R is None else np.asarray(R, float)) @ rz(phase)
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    out = []
    for i in range(n_rim):
        if i in skip_rim:
            continue
        a = math.radians(i * da)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + (0.5, -0.25, -1.0)[i % 3] * P if n_rim % 3 == 0 else (th if i % 2 == 0 else th - 1 * P)
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, rim, t), mat, R0 @ rz(i * da + 90.0)))
    hub = max(hub, 0.19)
    hh = hub * 0.8
    r0 = max(hh - 0.022, spoke_w / (2 * math.sin(math.pi / spokes)) + 0.004)
    r1 = r
    L = r1 - r0
    for i in range(spokes):
        if i in skip_spoke:
            continue
        a = math.radians(i * 360.0 / spokes)
        rm = (r0 + r1) / 2
        cc = c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        out.append(rbox(m, bone, "%s_rayon%d" % (name, i), cc, (L, spoke_w, 1.0 * P), mat, R0 @ rz(i * 360.0 / spokes)))
    out.append(rbox(m, bone, "%s_moyeu" % name, c, (hub * 1.6, hub * 1.6, th + 2 * P), hub_mat, R0 @ rz(22.5)))
    out.append(rbox(m, bone, "%s_moyeu2" % name, c, (hub * 1.6, hub * 1.6, th + 0.5 * P), hub_mat, R0))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.3125 * P]),
                    (hub * 0.7, hub * 0.7, 1.375 * P), cap_mat, R0))
    return out


def plank_wheel(m, bone, name, c, r, th=3 * P, R=None, missing=(), mat="wood_d", rim_mat="wood", cap_mat="iron"):
    """Roue pleine en planches (plan x-y, face +z) : disque = trois planches verticales (carre) + un carre tourne de
    45 deg derriere (etoile qui remplit la jante), jante octogonale plus epaisse (3 px de large), moyeu et chapeau ;
    missing = segments de jante (0-7) et planches ('p0', 'p1', 'p2') absents (roue brisee). R = inclinaison de toute
    la roue autour de c."""
    c = np.asarray(c, float)
    R0 = np.eye(3) if R is None else np.asarray(R, float)
    out = []
    sq = r - 0.75 * P
    for k, (x0, x1) in enumerate(((-sq, -sq / 3 + 0.5 * P), (-sq / 3 - 0.5 * P, sq / 3 + 0.5 * P), (sq / 3 - 0.5 * P, sq))):
        if ("p%d" % k) in missing:
            continue
        out.append(rbox(m, bone, "%s_planche%d" % (name, k), c + R0 @ np.array([(x0 + x1) / 2, 0, 0]),
                        (x1 - x0, 2 * sq + (k % 2) * P, th - (k % 2) * P), mat, R0))
    out.append(rbox(m, bone, "%s_croix" % name, c, (2 * sq, 2 * sq, th - 2 * P), mat, R0 @ rz(45.0)))
    seg = 2 * r * math.tan(math.radians(22.5)) + 2.5 * P
    for i in range(8):
        if i in missing:
            continue
        a = math.radians(i * 45.0)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + 1.0 * P if i % 2 == 0 else th + 2.0 * P
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, 3 * P, t), rim_mat, R0 @ rz(i * 45.0 + 90.0)))
    out.append(rbox(m, bone, "%s_moyeu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.75 * P]), (0.2, 0.2, 2.5 * P), rim_mat,
                    R0 @ rz(22.5)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 3.25 * P]), (0.09, 0.09, 1.5 * P), cap_mat,
                    R0))
    return out


def skull(m, bone, name, c, s, yaw=0.0, pitch=0.0, jaw=True):
    """Crane pose : boite de s (largeur) avec face avant peinte (orbites, nez, dents) et machoire en retrait ;
    tourne de yaw autour de y. c = centre du dessous (pose au sol)."""
    R = ry(yaw) @ rx(pitch)
    c = np.asarray(c, float)
    h = s * 0.82
    d = s * 1.05
    lift = 0.16 * s if jaw else 0.0
    ctr = c + np.array([0, h / 2 + lift, 0])
    mats = {"+z": "skull_f", "-z": "skull_t", "+y": "skull_t", "-y": "skull_t", "+x": "skull_s", "-x": "skull_s"}
    out = [rbox(m, bone, name + "_crane", ctr, (s, h, d), mats, R, c0=c)]
    if jaw:
        jd = 0.4 * d
        jc = c + np.array([0, 0.13 * s, d / 2 - 0.75 * P - jd / 2])
        out.append(rbox(m, bone, name + "_machoire", jc, (s * 0.72, 0.26 * s, jd), {"all": "bone", "+z": "skull_j"}, R, c0=c,
                        ground=True))
    return out


def long_bone(m, bone, name, c, L, d=0.09, yaw=0.0, mat="bone", roll=0.0):
    """Os long (femur) couche au sol : fut de section d souleve de 1/2 px ; a chaque bout deux condyles (os epais,
    hauteurs, longueurs et retraits differents, separes de 1 px) ou un seul noeud (os fin) ; tourne de yaw autour
    de y. c = centre au sol."""
    R = ry(yaw) @ rz(roll)
    c = np.asarray(c, float)
    b0 = 0.5 * P
    out = [rbox(m, bone, name + "_fut", c + np.array([0, b0 + d / 2, 0]), (L - 2 * P, d, d), mat, R, c0=c)]
    hA = b0 + d + max(P, 0.5 * d)
    hB = hA - 0.5 * P
    if d >= 0.085:
        g = d / 2 - 0.5 * P
        lnA = max(1.5 * P, min(1.5 * d + P, L * 0.32))
        lnB = max(2.0 * P, lnA - 0.75 * P)
        knobs = ((hA, lnA, 0.0, g, d / 2 + P), (hB, lnB, 0.5 * P, -d / 2 - 0.75 * P, -g))
    else:
        ln = max(1.5 * P, min(1.4 * d + P, L * 0.3))
        knobs = ((hA, ln, 0.0, -d / 2 - 0.5 * P, d / 2 + 0.5 * P),)
    for sgn in (-1, 1):
        for j, (hh, ln, back, z0, z1) in enumerate(knobs):
            xe = sgn * (L / 2 - back)
            xc = xe - sgn * ln / 2
            kc = c + np.array([xc, hh / 2, (z0 + z1) / 2])
            out.append(rbox(m, bone, "%s_tete%d%d" % (name, (sgn + 1) // 2, j), kc, (ln, hh, z1 - z0), mat, R, c0=c,
                            ground=c[1] <= 1e-6 and roll == 0))
    return out


def ribcage(m, bone, name, c, yaw=0.0, n=3, w=0.46, h=0.22, step=0.12):
    """Cage thoracique effondree : vertebres alignees et n cotes en arceaux (jambes de 1.5 px, traverse de 0.75 px)."""
    R = ry(yaw)
    c = np.asarray(c, float)
    out = []
    for i in range(n + 1):
        out.append(rbox(m, bone, "%s_vertebre%d" % (name, i), c + np.array([0.0, 0.035, -step * n / 2 + i * step]),
                        (0.09, 0.07, 0.08), "bone", R, c0=c, ground=True))
    for i in range(n):
        zz = -step * (n - 1) / 2 + i * step
        wi = w * (0.9 + 0.1 * math.sin(i * 2.1))
        hi_ = h * (0.85 + 0.15 * math.cos(i * 1.7))
        for sgn in (-1, 1):
            sd = "gd"[(sgn + 1) // 2]
            out.append(rbox(m, bone, "%s_cote%d%s_jambe" % (name, i, sd), c + np.array([sgn * wi / 2, (hi_ - 0.5 * P) / 2, zz]),
                            (1.5 * P, hi_ - 0.5 * P, 1.5 * P), "bone", R, c0=c, ground=True))
            out.append(rbox(m, bone, "%s_cote%d%s_haut" % (name, i, sd),
                            c + np.array([sgn * (wi / 4 + 0.25 * P), hi_ - 0.375 * P, zz]),
                            (wi / 2 - 0.5 * P, 1.25 * P, 0.75 * P), "bone", R, c0=c))
    return out


def candle(m, name, n, base, w, h, mat="wax", drips=3, pool=True, flame=1.0, seed=0, bone=None):
    """Bougie posee en base (x, y, z) : fut de cire (w x h), rebord de cire debordant, coulures, flaque de cire au
    pied, meche ; flamme dans l'os flicker_<n> (pivot = base de la flamme, cubes glow_* : coeur blanc, corps,
    pointe) et point fx_flame_<n> au-dessus. Renvoie (fut, sommet de la flamme)."""
    bone = bone or m.root
    rng = random.Random(seed or zlib.crc32(name.encode()))
    x, y, z = base
    body = m.box(bone, name, x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2, mat)
    m.box(bone, name + "_rebord", x - w / 2 - 0.5 * P, y + h - 1.5 * P, z - w / 2 - 0.5 * P, x + w / 2 + 0.5 * P, y + h - 0.25 * P,
          z + w / 2 + 0.5 * P, mat)
    for i in range(drips):
        key = ("+z", "+x", "-x", "-z")[i % 4]
        k, sg = fd._axis(key)
        along = 0 if k == 2 else 2
        pos = (x, y, z)[along] + rng.uniform(-0.3, 0.3) * w
        L = rng.uniform(0.25, 0.7) * h
        lo, hi = [0, 0, 0], [0, 0, 0]
        plane = (x, y, z)[k] + sg * w / 2
        lo[k], hi[k] = sorted((plane - sg * 0.5 * P, plane + sg * 1.0 * P))
        lo[along], hi[along] = pos - 0.75 * P, pos + 0.75 * P
        lo[1], hi[1] = y + h - 1.5 * P - L, y + h - 0.875 * P
        m.box(bone, "%s_coulure%d" % (name, i), *lo, *hi, mat)
    if pool:
        m.box(bone, name + "_flaque", x - w / 2 - 1.5 * P, y, z - w / 2 - 1.0 * P, x + w / 2 + 1.0 * P, y + 0.75 * P,
              z + w / 2 + 1.5 * P, mat)
    yw = y + h - 0.25 * P
    m.box(bone, name + "_meche", x - 0.5 * P, yw - 0.5 * P, z - 0.5 * P, x + 0.5 * P, yw + 1.75 * P, z + 0.5 * P, "char")
    f = m.bone("flicker_%d" % n, pivot=(x, yw + 1.25 * P, z))
    k = flame
    y0 = yw + 1.25 * P
    # goutte : base large et claire, corps, pointe fine (tailles decroissantes)
    m.box(f, "glow_%s_coeur" % name, x - 1.75 * P * k, y0, z - 1.75 * P * k, x + 1.75 * P * k, y0 + 2.5 * P * k,
          z + 1.75 * P * k, "glow_fl_0")
    m.box(f, "glow_%s_corps" % name, x - 1.125 * P * k, y0 + 2.5 * P * k, z - 1.125 * P * k, x + 1.125 * P * k,
          y0 + 5.0 * P * k, z + 1.125 * P * k, "glow_fl_1")
    m.box(f, "glow_%s_pointe" % name, x - 0.5 * P * k, y0 + 5.0 * P * k, z - 0.5 * P * k, x + 0.5 * P * k, y0 + 7.5 * P * k,
          z + 0.5 * P * k, "glow_fl_2")
    top = y0 + 7.5 * P * k
    m.fx("fx_flame_%d" % n, (x, top + 0.04, z))
    return body, (x, y0 + 3 * P * k, z)


def grass(m, name, c, s=0.32, h=None, yaw=0.0, kind="grass_a", bone=None):
    """Touffe d'herbe : deux PLANS croises (cut) de largeur s ; os detail."""
    bone = bone or m.detail
    h = h or s * MATERIALS[kind][2] / MATERIALS[kind][1]
    x, y, z = c
    R = ry(yaw + 20.0)
    a = m.plane(bone, name + "_a", "+z", x - s / 2, y, z, x + s / 2, y + h, z, kind, rot=R)
    R2 = ry(yaw + 20.0 + 90.0)
    b2 = m.plane(bone, name + "_b", "+z", x - s / 2, y, z, x + s / 2, y + h, z, kind, rot=R2)
    return a, b2


def moss_drip(m, name, key, x0, y_top, pos, length, width, kind="moss_drip", bone=None):
    """Rideau de mousse pendante (PLAN) colle devant une face : key = '+z' (plan x-y a z = pos), '+x' ou '-x' (plan
    z-y a x = pos), de x0 (ou z0) sur width, du haut y_top vers le bas sur length."""
    bone = bone or m.detail
    if key in ("+z", "-z"):
        return m.plane(bone, name, "+z", x0, y_top - length, pos, x0 + width, y_top, pos, kind)
    return m.plane(bone, name, "+x", pos, y_top - length, x0, pos, y_top, x0 + width, kind)


def moss_cap(m, name, b, cover=0.75, th=1.5 * P, rng=None, bone=None):
    """Coussin de mousse pose sur le dessus de la boite b (deborde de 1/2 px)."""
    bone = bone or m.detail
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2,
                 b.hi[1] + th, cz + sz / 2 + P / 2, "moss")


def streak(m, bone, name, b, key, frac, length, w=2 * P, mat="blood", drop=0.0, top=None):
    """Trainee verticale (sang, poison, givre) plaquee sur la face laterale `key` de la boite b (depasse de 1 px), du
    haut de la face (ou de top) vers le bas sur length ; drop = goutte qui pend sous la trainee."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    pos = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    plane = b.hi[k] if s > 0 else b.lo[k]
    y1 = b.hi[1] if top is None else top
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k], hi[k] = sorted((plane - s * 0.5 * P, plane + s * P))
    lo[along], hi[along] = pos - w / 2, pos + w / 2
    lo[1], hi[1] = y1 - length, y1 + P / 2
    out = [m.box(bone, name, *lo, *hi, mat)]
    if drop > 0:
        lo2, hi2 = list(lo), list(hi)
        lo2[along], hi2[along] = pos - P / 2, pos + P / 2
        lo2[k], hi2[k] = sorted((plane + s * P / 2, plane + s * 1.5 * P))
        lo2[1], hi2[1] = y1 - length - drop, y1 - length + P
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
    R = rz(45.0) if k == 2 else rx(45.0)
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


def crust(m, bone, name, b, mat="frost", th=P, cover=1.0, rng=None):
    """Croute (givre) posee sur le dessus de la boite b, debordant de 1/2 px."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2, b.hi[1] + th,
                 cz + sz / 2 + P / 2, mat)


def icicle(m, bone, name, top, length, mat="frost"):
    x, y, z = top
    m.box(bone, name + "_a", x - P, y - length * 0.5, z - P, x + P, y + P / 2, z + P, mat)
    m.box(bone, name + "_b", x - P / 2, y - length, z - P / 2, x + P / 2, y - length * 0.4, z + P / 2, mat)


def puddle(m, bone, name, c, rx_, rz_, mat="blood", h=P * 0.75, seed=0):
    """Flaque irreguliere au sol : 3 dalles fines de hauteurs distinctes."""
    rng = random.Random(seed or zlib.crc32(name.encode()))
    x, z = c
    out = []
    for i, k in enumerate((1.0, 0.7, 0.45)):
        dx, dz = rng.uniform(-0.3, 0.3) * rx_, rng.uniform(-0.3, 0.3) * rz_
        out.append(m.box(bone, "%s_%d" % (name, i), x + dx - rx_ * k, 0, z + dz - rz_ * (1.2 - k * 0.5),
                         x + dx + rx_ * k, h + i * P * 0.5, z + dz + rz_ * (1.2 - k * 0.5), mat))
    return out


def debris(m, name, cx, cz, rx_, rz_, n=7, seed=1, mats=("soil", "soil", "stone"), bone=None, hmax=2.5):
    """Petits debris au sol (jamais une plateforme) : n dalles basses irregulieres (1 a hmax px), de terre et de
    pierre plate, semees dans l'ellipse (cx, cz, rx, rz) sur une grille de 1/16."""
    bone = bone or m.detail
    rng = random.Random(seed)
    out = []
    heights = [0.75 + 0.5 * i for i in range(int((hmax - 0.75) / 0.5) + 1)]
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0, 1))
        x, z = cx + r * rx_ * math.cos(a), cz + r * rz_ * math.sin(a)
        sx, sz = rng.choice((3, 4, 5, 6, 7)) * P, rng.choice((3, 4, 5, 6)) * P
        h = heights[i % len(heights)] * P
        mat = mats[i % len(mats)]
        out.append(m.box(bone, "%s_%d" % (name, i), snap(x - sx / 2), 0, snap(z - sz / 2), snap(x + sx / 2), h,
                         snap(z + sz / 2), mat))
    return out


# ---------------------------------------------------------------- lumiere cuite (reflets colores)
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
    """Faux eclairage cuit : chaque face opaque (statique, non tournee, hors detail / only_* / plans / lueurs) que
    les sources eclairent recoit sa pastille dans la zone de la decoration, peinte pour chaque variante = son
    materiau + le reflet de la couleur magique de la variante."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy, ZW, ZH = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if (b.rot is not None or b.frame or b.plane is not None or b.name.startswith("glow") or b.only or b.detail
                or b.anim is not None):
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] not in ("tile", "stretch"):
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
        if area + c[3] * c[4] <= 0.85 * ZW * ZH:
            keep.append(c)
            area += c[3] * c[4]
    placed_ = []
    x = y = rowh = 0
    for fm, b, key, W, H, wu, hv in sorted(keep, key=lambda c: (-c[4], -c[3])):
        if x + W > ZW:
            x, y, rowh = 0, y + rowh, 0
        if y + H > ZH:
            continue
        placed_.append((b, key, W, H, wu, hv, zx + x, zy + y))
        x += W
        rowh = max(rowh, H)
    for v in VARIANTS:
        arr = A.arr[v]
        V = PAL[v]
        glowc = np.array(mix(V["g"], V["gl"], 0.3), float)
        for b, key, W, H, wu, hv, px, py in placed_:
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
            f = _light(pts, n, sources)[:, None] ** 0.8
            col = base * (1 - 0.5 * f) + glowc * (0.95 * f)
            arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed_:
        b.faces[key] = ((px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed_), len(cands)))
    return len(placed_)


# ---------------------------------------------------------------- rendu
def visible(chain, variant):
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


def cam(model, yaw=-24.0, pitch=24.0, dist=None, fov=26.0, cy=None):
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


def icon_png(model, tex, path, yaw=-24.0, pitch=24.0, variant=None):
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
                c = np.clip((c - 70) * 1.25 + 84, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = np.zeros_like(a)
    edge[1:, :] |= a[:-1, :]
    edge[:-1, :] |= a[1:, :]
    edge[:, 1:] |= a[:, :-1]
    edge[:, :-1] |= a[:, 1:]
    edge &= ~a
    out[edge] = (24, 18, 28, 255)          # contour sombre : lisible sur tous les fonds d'inventaire
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out


# ---------------------------------------------------------------- audit (portes / forge + plans), par variante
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


def is_cut(name):
    return DA.is_cut(name)


def hole_spots(model, tex, variant=None):
    """Trous parasites (methode de forge_audit.holes) avec leur position : [(vue, aire, u, v)] ; plans cut_* et os
    detail exclus de la couverture."""
    faces = [f for f in faces_variant(model, variant) if not is_cut(f["el"]) and "detail" not in f["chain"]]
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


def _cut_regions(A):
    return [A.regions[n] for n in CUT]


def plane_defects(model, A):
    """Plans : un element d'epaisseur < 1/64 doit avoir UNE seule face, perpendiculaire a son axe fin, et s'appeler
    cut_* ; un element cut_* doit etre un plan dont la face prend un materiau 'cut' declare."""
    bad = []
    regs = _cut_regions(A)
    axes = {"west": 0, "east": 0, "up": 1, "down": 1, "north": 2, "south": 2}
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float)) / 16
        drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
        thin = [k for k in range(3) if s[k] < MIN_GAP - 1e-6]
        if thin:
            if len(thin) > 1 or len(drawn) != 1 or axes[drawn[0]] != thin[0] or not is_cut(e["name"]):
                bad.append(("plan invalide", e["name"]))
        if is_cut(e["name"]):
            if not thin or len(drawn) != 1:
                bad.append(("cut_ hors plan", e["name"]))
                continue
            u1, v1, u2, v2 = e["faces"][drawn[0]]["uv"]
            ok = any(U - 1e-6 <= min(u1, u2) and max(u1, u2) <= U + w + 1e-6 and V - 1e-6 <= min(v1, v2)
                     and max(v1, v2) <= V + h + 1e-6 for U, V, w, h in regs)
            if not ok:
                bad.append(("cut_ hors materiau decoupe", e["name"]))
    return bad


def audit(model, texs, required=(), verbose=True, max_cubes=400):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et ceux des
    autres caches). Renvoie le rapport ; rep["defects"] doit valoir 0."""
    A = atlas()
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
    rep["planes"] = plane_defects(model, A)
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = set()
    numbered = {}
    for g, parent in _bones(model):
        n = g["name"]
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        subs = [c for c in g["children"] if isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or subs:
                probs.append("os fx non vide: " + n)
            if len(n.split("_")) < 3 or n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
            if parent is None or parent is not model["outliner"][0]:
                probs.append("os fx hors racine: " + n)
        if n.startswith(ANIM) or n.startswith("pulse_"):
            if parent is not model["outliner"][0]:
                probs.append("os anime hors racine: " + n)
            if "rotation" in g and any(abs(x) > 1e-6 for x in g["rotation"]):
                probs.append("os anime tourne au repos: " + n)
            if not cubes:
                probs.append("os anime sans cube: " + n)
            if n in numbered:
                probs.append("os anime en double: " + n)
            numbered[n] = 1
            if cubes:
                pts = []
                for e in cubes:
                    pts.append(np.array(e["from"], float))
                    pts.append(np.array(e["to"], float))
                ys = np.array(pts)[:, 1] / 16
                py = g["origin"][1] / 16
                if n.startswith(("sway_", "wave_", "wavez_")) and py < ys.max() - P - 1e-6:
                    probs.append("pivot de %s sous le haut de ses cubes (%.3f < %.3f)" % (n, py, ys.max()))
                if n.startswith("flicker_") and py > ys.min() + P + 1e-6:
                    probs.append("pivot de %s au-dessus de la base de la flamme" % n)
        if n.startswith(("pulse_", "flicker_")):
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("only_"):
            if n.split("_")[1] not in VARIANTS or len(n.split("_")) < 3:
                probs.append("os only mal nomme: " + n)
            if not cubes and not subs:
                probs.append("os only sans cube: " + n)
            if any(isinstance(c, dict) and (c["name"].startswith(ANIM) or c["name"].startswith(("fx_", "pulse_")))
                   for c in g["children"]):
                probs.append("os anime / fx dans un os only: " + n)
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
    rep["planes_n"] = sum(1 for e in model["elements"] if is_cut(e["name"]))
    rep["only"] = sorted(n for n in names if n.startswith("only_"))
    rep["anim"] = sorted(n for n in names if n.startswith(ANIM) or n.startswith("pulse_"))
    rep["fx"] = sorted(n for n in names if n.startswith("fx_"))
    rep["defects"] = total + len(rep["thin"]) + len(rep["planes"]) + len(probs)
    if verbose:
        for v in VARIANTS:
            pv_ = rep["per"][v]
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d" % (
                model["name"], v, len(pv_["coplanar"]), len(pv_["alpha"]), pv_["alpha_texels"], len(pv_["holes"])))
            for p in pv_["coplanar"][:8]:
                print("     %s.%s ~ %s.%s d=%.4fpx" % p)
            for p in pv_["alpha"][:6]:
                print("     alpha %s.%s n=%d" % p)
            for h in pv_["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d) fins=%d plans_invalides=%s contrat=%s" % (
            model["name"], rep["cubes"], rep["planes_n"], len(rep["thin"]), rep["planes"][:6], probs))
        print("  AUDIT %s: anim=%s fx=%s only=%s" % (model["name"], rep["anim"], rep["fx"], rep["only"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def _rot_ok(m, bx):
    """La boite tournee bx (apres modification) n'a-t-elle aucune paire de faces paralleles < 1/64, ni ne passe sous
    le sol ?"""
    model = m.to_json(b"")
    faces = DA.faces_of(model)
    mine = [f for f in faces if f["el"] == bx.name]
    if not mine or min(f["corners"][:, 1].min() for f in mine) < -1e-6:
        return False
    for f, g, dd in DA.parallel_pairs(faces):
        if f["el"] == bx.name or g["el"] == bx.name:
            if visible(f["chain"], bx.only) or visible(g["chain"], bx.only):
                return False
    return True


def _edge_boxes(m, model, v, spot, byname, tol=2.5 / 64):
    """Boites dont un bord projete passe a moins de tol du trou (vue, aire, u, v)."""
    view, area, u, vv = spot
    d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
    p = np.array([u, vv])
    out = []
    for f in faces_variant(model, v):
        if "detail" in f["chain"] or is_cut(f["el"]):
            continue
        c = f["corners"]
        X = np.stack([c @ r, c @ up], 1)
        best = 9.0
        for i in range(4):
            a, b = X[i], X[(i + 1) % 4]
            t = np.clip(np.dot(p - a, b - a) / max(1e-12, np.dot(b - a, b - a)), 0, 1)
            best = min(best, float(np.linalg.norm(a + t * (b - a) - p)))
        if best < tol:
            out.extend(byname.get(f["el"], ()))
    return out


class _PairSet(frozenset):
    def __le__(self, other):
        return self.issubset(other)


def _count_defects(m):
    """(nombre de trous, ensemble des paires coplanaires, modele) sur les 4 variantes."""
    model = m.to_json(b"")
    A = m.atlas
    holes = sum(len(hole_spots(model, A.base[v], v)) for v in VARIANTS)
    cop = _PairSet((v, f["el"], f["fname"], g["el"], g["fname"]) for v in VARIANTS
                   for f, g, dd in DA.parallel_pairs(faces_variant(model, v)))
    return holes, cop, model


def fix_holes(m, passes=10, verbose=True):
    """Ferme les trous parasites (fentes de rasterisation, piqures entre pieces) : pour chaque trou, les boites dont
    un BORD projete touche le trou sont candidates ; un detail only_<v> en cause est retire, sinon la plus petite
    boite candidate grossit de 1/64 par cote (boite alignee, puis resolveur) ou s'allonge de 1/64 par bout (boite
    tournee). Une passe n'est gardee que si elle diminue les trous sans creer de paire coplanaire."""
    tried = set()
    holes0, cop0, model = _count_defects(m)
    kept = []
    for it in range(passes):
        if not holes0:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        A = m.atlas
        acts = {}
        for v in VARIANTS:
            for spot in hole_spots(model, A.base[v], v):
                boxes = _edge_boxes(m, model, v, spot, byname)
                own = [bx for bx in boxes if bx.only == v]
                if own:
                    bx = min(own, key=lambda q: float(np.prod(q.hi - q.lo)))
                    acts[id(bx)] = ("drop", bx)
                    continue
                cands = sorted([bx for bx in boxes if not bx.only and bx.plane is None and id(bx) not in tried
                                and float((bx.hi - bx.lo).max()) < 2.0],
                               key=lambda q: float(np.prod(q.hi - q.lo)))
                if cands:
                    acts.setdefault(id(cands[0]), ("grow", cands[0]))
        if not acts:
            break
        snap = [(bx, bx.lo.copy(), bx.hi.copy()) for bx in m.boxes]
        removed = []
        for kind, bx in acts.values():
            tried.add(id(bx))
            if kind == "drop":
                m.boxes.remove(bx)
                bx.bone.boxes.remove(bx)
                removed.append(bx)
            elif bx.rot is None:
                bx.lo = bx.lo - P / 4
                bx.hi = bx.hi + P / 4
                if bx.lo[1] < 0:
                    bx.lo[1] = 0.0
            else:
                k = int(np.argmax(bx.hi - bx.lo))
                bx.lo[k] -= P / 4
                bx.hi[k] += P / 4
        m.resolve(verbose=False)
        holes1, cop1, model1 = _count_defects(m)
        if not (holes1 < holes0 and cop1 <= cop0) and len(acts) > 1:
            # la passe groupee echoue : on essaie chaque action seule
            for bx in removed:
                m.boxes.append(bx)
                bx.bone.boxes.append(bx)
            for bx, lo, hi in snap:
                bx.lo, bx.hi = lo, hi
            removed = []
            for kind, bx in list(acts.values()):
                snap1 = [(q, q.lo.copy(), q.hi.copy()) for q in m.boxes]
                if kind == "drop":
                    m.boxes.remove(bx)
                    bx.bone.boxes.remove(bx)
                elif bx.rot is None:
                    bx.lo = bx.lo - P / 4
                    bx.hi = bx.hi + P / 4
                    if bx.lo[1] < 0:
                        bx.lo[1] = 0.0
                else:
                    k = int(np.argmax(bx.hi - bx.lo))
                    bx.lo[k] -= P / 4
                    bx.hi[k] += P / 4
                m.resolve(verbose=False)
                h2, c2, mod2 = _count_defects(m)
                if h2 < holes0 and c2 <= cop0:
                    kept.append(bx.name)
                    if verbose:
                        print("  fix_holes passe %d: trous %d -> %d (%s seul)" % (it + 1, holes0, h2, bx.name))
                    holes0, cop0, model = h2, c2, mod2
                else:
                    if kind == "drop":
                        m.boxes.append(bx)
                        bx.bone.boxes.append(bx)
                    for q, lo, hi in snap1:
                        q.lo, q.hi = lo, hi
            m.resolve(verbose=False)
            model = m.to_json(b"")
            continue
        if holes1 < holes0 and cop1 <= cop0:
            kept.extend(bx.name for _k, bx in acts.values())
            if verbose:
                print("  fix_holes passe %d: trous %d -> %d (%s)" % (it + 1, holes0, holes1,
                                                                 ", ".join(sorted({bx.name for _k, bx in acts.values()}))[:160]))
            holes0, cop0, model = holes1, cop1, model1
        else:
            for bx in removed:
                m.boxes.append(bx)
                bx.bone.boxes.append(bx)
            for bx, lo, hi in snap:
                bx.lo, bx.hi = lo, hi
            m.resolve(verbose=False)
            model = m.to_json(b"")
            if verbose:
                print("  fix_holes passe %d: annulee (trous %d -> %d, coplanaires %d -> %d)" % (it + 1, holes0, holes1,
                                                                                            len(cop0), len(cop1)))
    return kept


# ---------------------------------------------------------------- planche de comparaison (case + 4 variantes)
def board(model, name, yaw=-24.0, pitch=24.0, label="", suffix=""):
    A = atlas()
    W, H = 420, 340
    fn, cut = REF_CASES[name]
    ref = Image.open(os.path.join(REF_DIR, fn)).convert("RGB")
    ref = ref.crop((0, 0, ref.width, cut))
    rs = min(2.0, 400 / ref.height)
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    cm = cam(model, yaw, pitch)
    main = render(model, A.arr["necrotique"], 2 * W - ref.width + W, ref.height, variant="necrotique", **cam(model, yaw, pitch, fov=24))
    rows = [[("necrotique", render(model, A.arr["necrotique"], W, H, variant="necrotique", **cm)),
             ("sang", render(model, A.arr["sang"], W, H, variant="sang", **cm)),
             ("impie", render(model, A.arr["impie"], W, H, variant="impie", **cm)),
             ("spectral", render(model, A.arr["spectral"], W, H, variant="spectral", **cm))]]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    rows.append([("face ortho (sang)", render(model, A.arr["sang"], W, H, eye=(c[0], c[1], 40), target=tuple(c),
                                             ortho=span, variant="sang")),
                 ("3/4 droite (impie)", render(model, A.arr["impie"], W, H, variant="impie", **cam(model, 40, 22))),
                 ("3/4 dos (spectral)", render(model, A.arr["spectral"], W, H, variant="spectral", **cam(model, 150, 22))),
                 ("dessus (necrotique)", render(model, A.arr["necrotique"], W, H, eye=(c[0], c[1] + 40, c[2] + 0.01),
                                                target=tuple(c), ortho=span, variant="necrotique"))])
    sh = Image.new("RGB", (4 * (W + 8) + 8, ref.height + len(rows) * (H + 26) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + ref.height + 6
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (W + 8), y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 26
    out = os.path.join(OUT, "d_%s%s.png" % (name.replace("necro_", ""), suffix))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, lumiere, export, descripteurs, icones, audit
def finish(m, light, required=(), sources=(), yaw=-24.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", suffix=""):
    """light = entier, ou {variante: entier}."""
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
    lights = light if isinstance(light, dict) else {v: light for v in VARIANTS}
    if write:
        for v in VARIANTS:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, lights[v]))),
                    "variant": v,
                    "group": GROUP}
            p = os.path.join(ASSETS, "necro/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, variant=v)
    print("%s: %d cubes, etendue %s, %d colliders, light %s" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), lights))
    rep = audit(model, A.arr, required, verbose=True)
    rep["extent"] = ext
    board(model, m.name, yaw=yaw, pitch=pitch, suffix=suffix,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


GENERATORS = ("charrette_brisee", "camp_abandonne", "panneau_funeraire", "caisses_eventrees", "groupement_bougies",
              "potence", "table_necromantique")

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
    print("GROUPE D : DEFAUTS TOTAUX = %d" % total)
