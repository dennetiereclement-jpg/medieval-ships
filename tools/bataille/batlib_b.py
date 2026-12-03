"""Bibliotheque du GROUPE B des decorations « Champ de bataille » (1.39.0) : charrettes, engin de siege, roue, caisses.

    bataille_charrette_detruite (V : 6 couleurs de toile), bataille_charrette_renversee, bataille_engin_siege,
    bataille_roue_cassee (element modulaire), bataille_caisses_detruites (element modulaire)
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_b.py all)

Copie adaptee de tools/necro/necrolib_d.py (meme chaine : boites, plans, os tournes, materiaux peints, resolveur,
audit, rebouchage des trous, planche, icones, finish) pour les 6 couleurs de tissu du contrat 1.39.0 :

    import batlib_b as bb
    m = bb.Model("bataille_roue_cassee")         # os racine, os "detail", atlas du groupe (6 couleurs)
    m.box(m.root, "poteau", x0, y0, z0, x1, y1, z1, "beam_v")    # boite alignee, coordonnees en BLOCS
    m.plane(w, "toile", "+z", x0, y0, z, x1, y1, z, "canvas_a")  # PLAN : epaisseur 0, une seule face (decoupes)
    b = m.bone("caisse", pivot=(x, y, z), rot=bb.rz(12))         # os tourne (statique) : boites a plat dedans
    bb.beam(m, b, "poutre", a, c, 0.19, split_b=True)            # poutre orientee, bout ECLATE (echardes)
    bb.wheel(m, b, "roue", c, r, skip_rim=(3, 4), broken={2: 0.4})   # roue a rayons cerclee de fer, cassee
    bb.spear_head(m, b, "lance", x, y, z, 0.4)                   # fer ACERE en plans croises, douille, collet (1.40.1)
    bb.iron_point(m, r, "pointe", a, R, L, 0.26)                 # pointe de fer a 4 facettes triangulaires (1.40.1)
    w = m.bone("wave_0", pivot=(x, y_haut, z))                   # os anime : lambeau de toile qui ondule
    m.fx("fx_cartsmoke_0", (x, y, z))                            # os VIDE = point de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    bb.finish(m, light=0, variants=bb.VARIANTS)  # resolve + trous + export + descripteurs + icones + audit + planche

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Pixel art Minecraft, 16 px/bloc. Materiaux "tile" plaques a 16 px par bloc sur
les coordonnees du monde (les boites voisines se raccordent) ; "stretch" = image etiree sur la face ; "cut" = image
a DECOUPES (alpha 0 / 255) reservee aux PLANS (toile dechiree en lanieres, herbes, mousse pendante).

ATLAS DU GROUPE : textures/entity/bataille_b_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seuls les TISSUS changent (toile de la charrette detruite, chiffons) : teinte de base du contrat, ombres, taches,
dechirures. Bois dore, fer, pierre, corde, mousse, marchandises : identiques. Les objets sans variante utilisent
bataille_b_rouge.png.

QUALITE (audit() ci-dessous, ZERO defaut exige ; objet V : les 6 atlas) : paires de faces paralleles qui se
recouvrent a moins de 1/64 (deux sens), cubes < 1/64 (sauf PLANS : epaisseur 0, une seule face, nom cut_*), texels
alpha hors {0, 255}, faces pleines sur texels transparents (seuls les plans cut_* sur des materiaux "cut"), trous
parasites (rendus de couverture de tools/forge/forge_audit.py, plans et os detail exclus), contrat (os fx_* vides et
de type connu, os animes a la racine avec leurs cubes, pivots, os flicker_ / pulse_ = cubes glow*, <= 400 cubes par
decoration et <= 120 par element modulaire, bornes, pas sous le sol).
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
OUT = os.path.join(SCRATCH, "out139")
REF_DIR = os.path.join(SCRATCH, "ref139")
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
PLAIN = ("rouge",)              # objets sans variante : atlas rouge seulement
FAMILY = "bataille"
GROUP = "b"
TEX = 512
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
ANIM = ("float_", "spin_", "sway_", "wave_", "wavez_", "flicker_", "bob_")     # os dont les cubes BOUGENT
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (scratchpad/ref139/bataille_<n>.png) : fichier, rectangle (x0, y0, x1, y1) sans
# l'etiquette ; les elements modulaires montrent le morceau de la case qui les contient
REF_CASES = {"bataille_charrette_detruite": ("bataille_01.png", (0, 0, 299, 200)),
             "bataille_charrette_renversee": ("bataille_02.png", (0, 0, 307, 200)),
             "bataille_engin_siege": ("bataille_20.png", (0, 0, 308, 196)),
             "bataille_roue_cassee": ("bataille_01.png", (118, 100, 212, 200)),
             "bataille_caisses_detruites": ("bataille_02.png", (150, 105, 290, 195))}

# ---------------------------------------------------------------- palettes (relevees sur bataille.png)
# couleurs NATURELLES, identiques pour les 6 couleurs : (base, clair, sombre)
_NAT = dict(
    wood=("6a4925", "a07644", "3a2410"), wood_l=("8a6232", "c08e50", "4e3416"), wood_d=("4a3018", "6c4a28", "22140a"),
    wood_g=("6e5848", "94806c", "3e3026"), crate=("94682e", "c89a52", "54360f"), end=("b08a58", "d8b47e", "6e5030"),
    char=("2a201a", "4a382a", "120c08"), ash=("3a3430", "5e5650", "1c1816"), iron=("4e4846", "7c7470", "262020"),
    rope=("a48a5c", "ccb27e", "62502e"), stone=("85705e", "ae9a84", "4e4034"), stone_g=("7c7a74", "a8a49c", "48443e"),
    soil=("4c3826", "6a523a", "281c10"), moss=("6c8a24", "a4be44", "3a4c10"), grass=("7c9a26", "b8d046", "3e5410"),
    sack=("c2a87c", "e0c89c", "86704c"), apple=("a8281e", "da5a3e", "5c1210"), cabbage=("6c9a30", "a0cc54", "38581a"),
    cheese=("d0a43c", "f0d070", "8e6a1c"), carrot=("cc6a1e", "f0943c", "7c3c0c"), flour=("d6cbb2", "f2ead6", "a0947a"),
    ember=("e8701c", "ffcc5a", "9a2c0a"), red=("8a2a22", "b84a3a", "4a1210"), void=("1e1610", "2c2018", "0e0a08"),
    bone=("dccaa8", "f6e8ca", "9a8464"),
)
NAT = {k: tuple(rgb(c) for c in v) for k, v in _NAT.items()}

# couleurs qui CHANGENT : tissu (base du contrat, clair, sombre) et taches
_VAR = {
    "rouge": dict(cloth=("7a1c1c", "a8382a", "3e0c0c"), clk="2a1410"),
    "bleu": dict(cloth=("22345e", "3e5688", "101a32"), clk="16161a"),
    "vert": dict(cloth=("4b5a2c", "6e8044", "262e14"), clk="221e0e"),
    "beige": dict(cloth=("b9a37b", "d8c6a0", "7a6748"), clk="5a4630"),
    "noir": dict(cloth=("232020", "423c38", "0e0c0c"), clk="5c5046"),
    "blanc": dict(cloth=("d2c9b2", "eee8d6", "988e76"), clk="6e5c46"),
}


def _pal(v):
    d = dict(NAT)
    for k, c in _VAR[v].items():
        d[k] = tuple(rgb(x) for x in c) if isinstance(c, tuple) else rgb(c)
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
def p_planks(key, vertical=False, ph=4, wear=1.0, soot=0.0, moss=0.0):
    """Planches vieillies : lattes de ph px (horizontales, ou verticales si vertical), ton propre par latte, joints
    sombres, aboutements, clous, fentes, usure claire sur l'arete ; soot = taches de suie, moss = mousse."""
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
            tone = p.jit(b, 12)
            phs = rng.uniform(0, 6.3)
            joints = sorted(rng.sample(range(W), 2))
            for dj in range(ph):
                for i in range(W):
                    if dj == ph - 1:
                        c = d
                    elif dj == 0:
                        c = mix(tone, l, 0.36 * wear)
                    else:
                        g = math.sin(i * 0.37 + phs + dj * 1.7) + 0.6 * math.sin(i * 0.11 + phs * 2)
                        c = shade(tone, 1.0 + 0.06 * g)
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
        for _ in range(int(W * H / 90 * soot)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 2, 2, 3)), V["char"][0], 0.6, 0.75)
        for _ in range(int(W * H / 200 * moss)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 1, 2)), V["moss"][0], 0.75, 0.7)
    return paint


def p_grain(key, vertical=False, soot=0.0):
    """Bois de poutre (tuile) : fibres continues le long de la piece, nervures sombres, noeuds, fentes."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        W, H = (p.w, p.h) if not vertical else (p.h, p.w)

        def put(i, j, c):
            if vertical:
                p.put(j, i, c)
            else:
                p.put(i, j, c)
        tones = [p.jit(b, 8) for _ in range(H)]
        for j in range(H):
            if j % 4 == 0:
                tones[j] = mix(tones[j], l, 0.22)
            elif j % 4 == 3:
                tones[j] = mix(tones[j], d, 0.22)
        for j in range(H):
            ph = rng.uniform(0, 6.3)
            for i in range(W):
                g = math.sin(i * 0.21 + ph) * 0.5 + math.sin(i * 0.05 + j * 0.7) * 0.5
                put(i, j, p.jit(shade(tones[j], 1.0 + 0.06 * g), 3))
        for _ in range(W * H // 36):         # nervures
            i0, j = rng.randrange(W), rng.randrange(H)
            for k in range(rng.randint(4, 14)):
                put((i0 + k) % W, j, mix(d, b, 0.25))
        for _ in range(max(1, W * H // 900)):     # noeuds
            ci, cj = rng.randrange(W), rng.randrange(H)
            for di in range(-2, 3):
                for dj in range(-1, 2):
                    if abs(di) + abs(dj) <= 2:
                        put((ci + di) % W, (cj + dj) % H, d if abs(di) + abs(dj) == 2 else mix(d, b, 0.5))
        for _ in range(W * H // 160):
            put(rng.randrange(W), rng.randrange(H), mix(l, b, 0.2))
        for _ in range(int(W * H / 90 * soot)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 2, 2, 3)), V["char"][0], 0.6, 0.75)
    return paint


def p_end(p, V, var):
    """Bois de bout (image) : cernes concentriques clairs, ecorce sombre au bord (bout casse ou scie)."""
    b, l, d = V["end"]
    w, h = p.w, p.h
    cx, cy = w * 0.45 + p.rng.uniform(-0.5, 0.5), h * 0.55
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - cx, (j + 0.5 - cy) * w / h)
            c = l if int(r * 1.4) % 2 == 0 else b
            if i in (0, w - 1) or j in (0, h - 1):
                c = mix(V["wood"][2], d, 0.5)
            p.put(i, j, p.jit(c, 5))
    for k in range(3):
        p.put(int(cx) + k, int(cy) - k, d)


def p_rim(p, V, var):
    """Jante de roue (image etiree sur un troncon) : haut = bois (interieur), bas = bandage de fer (exterieur) avec
    rivets ; v vers le bas = -y local = vers l'exterieur de la roue."""
    wb, wl, wd = V["wood"]
    ib, il, idk = V["iron"]
    w, h = p.w, p.h
    hw = h - 2                      # rangees de bois, puis 2 rangees de fer
    for i in range(w):
        for j in range(h):
            if j < hw:
                c = mix(wb, wl, 0.35) if j == 0 else (mix(wb, wd, 0.5) if j == hw - 1 else wb)
                if p.rng.random() < 0.15:
                    c = mix(c, wd, 0.4)
            else:
                c = mix(ib, il, 0.35) if j == hw else idk
            p.put(i, j, p.jit(c, 4))
    for i in range(2, w, 6):
        p.put(i, hw, mix(il, (255, 255, 255), 0.1))


def p_stone(p, V, var):
    b, l, d = V["stone"]
    p.cells(b, l, d, 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, shade(d, 0.7))
            i += rng.choice((-1, 0, 1))
            j += 1


def p_block(key="stone", moss=False, k=1.0):
    """Pierre biseautee (image etiree sur chaque face) ; moss = mousse verte sur le haut."""
    def paint(p, V, var):
        b, l, d = V[key]
        b, l = shade(b, k), shade(l, k)
        w, h = p.w, p.h
        p.cells(b, l, d, 2, 2, 7, 0.1, 0.1)
        for i in range(w):
            p.put(i, 0, mix(l, (255, 255, 255), 0.12))
            p.put(i, h - 1, shade(d, 0.8))
            p.put(i, h - 2, mix(p.get(i, h - 2), d, 0.5))
        for j in range(h):
            p.put(0, j, l)
            p.put(w - 1, j, d)
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 6)):
            p.put(i, j, shade(d, 0.75))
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


def p_iron(p, V, var):
    b, l, d = V["iron"]
    p.cells(b, l, d, 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for i in range(3, p.w, 8):
        for j in range(3, p.h, 8):
            p.put(i, j, mix(l, (255, 255, 255), 0.2))
            p.put(i + 1, j + 1, d)
    for _ in range(p.w * p.h // 40):            # rouille
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(b, rgb("7a4626"), 0.5))


def p_link(p, V, var):
    """Maillon de chaine (image) : anneau de fer clair autour d'une fente sombre."""
    b, l, d = V["iron"]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = l if j == 0 else (d if j == h - 1 else b)
            if 2 <= i < w - 2 and 1 <= j < h - 1 and h >= 4:
                c = rgb("141010")
            p.put(i, j, p.jit(c, 4))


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


def p_sack(p, V, var):
    """Toile de jute : trame en damier fin, coutures, salissures."""
    b, l, d = V["sack"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = b if (i + j) % 2 else mix(b, l, 0.25)
            if j % 8 == 7:
                c = mix(c, d, 0.35)
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w * p.h // 70):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1)), V["soil"][0], 0.35, 0.7)


def p_cloth_solid(p, V, var):
    """Tissu plein de la couleur (rouleau, chiffon noue) : plis verticaux, taches."""
    b, l, d = V["cloth"]
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 6)
        base = mix(b, l, 0.4 * f) if f > 0 else mix(b, d, -0.45 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 5))
    for _ in range(p.w * p.h // 60):
        _blob(p, p.rng.randrange(p.w), p.rng.randrange(p.h), 1, V["clk"], 0.5)


def p_char(p, V, var):
    """Bois carbonise : fibres noires, craquelures de cendre."""
    b, l, d = V["char"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = b if (i + (j // 3)) % 4 else d
            p.put(i, j, p.jit(c, 4))
    for _ in range(p.w * p.h // 16):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["ash"][1], (120, 110, 110), 0.3))


def p_ash(p, V, var):
    b, l, d = V["ash"]
    p.cells(b, l, d, 2, 2, 8, 0.3, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 20):
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(l, (150, 140, 140), rng.uniform(0, 0.5)))


def p_flat(key, k=1.0, noise=6):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(shade(b, k), l, d, 2, 2, noise, 0.25, 0.25)
    return paint


def p_fruit(key):
    """Fruit / legume (image etiree) : reflet clair en haut a gauche, ombre en bas, tache sombre."""
    def paint(p, V, var):
        b, l, d = V[key]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                t = (i + j) / max(1, w + h - 2)
                c = mix(l, b, min(1, t * 1.8)) if t < 0.5 else mix(b, d, (t - 0.5) * 1.4)
                p.put(i, j, p.jit(c, 5))
        p.put(1, 1, mix(l, (255, 255, 255), 0.4))
    return paint


def p_void(p, V, var):
    p.rect(0, p.w, 0, p.h, NAT["void"][0], 3)


def p_ember(p, V, var):
    """Braise (cube glow, pleine lumiere) : orange vif, coeur jaune, craquelures sombres."""
    b, l, d = V["ember"]
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(l, b, min(1, dd))
            if rng.random() < 0.18:
                c = mix(c, d, 0.6)
            p.put(i, j, p.jit(c, 6))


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


def _paint_torn(p, mask, lens, b, l, d, k, top=2, folds=5.0, stains=1.0, scorch=None):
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
            # bord d'un trou : plus sombre (roussi)
            if any(0 <= j + dj < p.h and 0 <= i + di < p.w and not mask[j + dj, i + di] and j + dj < lens[i + di]
                   for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = mix(c, scorch if scorch is not None else d, 0.45)
            p.put(i, j, p.jit(c, 5))
    for _ in range(int(p.w * p.h / 55 * stains)):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1, 2)), k, 0.5, 0.7)


def p_cloth_cut(seed, top=2, lmin=0.5, lmax=1.0, holes=2, sw=(2, 4), folds=5.0, slope=0.0):
    """Toile dechiree qui pend (PLAN) : bord haut plein, LANIERES de longueurs inegales, trous (alpha 0) aux bords
    roussis, plis, taches ; couleur de la variante. slope = le bord haut descend de slope px de gauche a droite."""
    def paint(p, V, var):
        rng = random.Random(seed)
        mask, lens = _torn_mask(rng, p.w, p.h, top, lmin, lmax, holes, sw)
        if slope:
            for i in range(p.w):
                cut = int(round(slope * (i + 0.5) / p.w)) if slope > 0 else int(round(-slope * (p.w - i - 0.5) / p.w))
                mask[:cut, i] = False
        b, l, d = V["cloth"]
        _paint_torn(p, mask, lens, b, l, d, V["clk"], top, folds, 1.0, scorch=mix(d, V["char"][0], 0.5))
    return paint


def p_cloth_sheet(seed, holes=4, edge=2):
    """Pan de toile pose sur l'armature (PLAN incline) : plein, trous dechires (alpha 0), bords effiloches."""
    def paint(p, V, var):
        rng = random.Random(seed)
        w, h = p.w, p.h
        mask = np.ones((h, w), bool)
        for _ in range(holes):
            cx, cy = rng.uniform(2, w - 2), rng.uniform(2, h - 2)
            rx, ry = rng.uniform(1.0, 2.6), rng.uniform(0.8, 2.0)
            for j in range(h):
                for i in range(w):
                    if ((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1:
                        mask[j, i] = False
        for i in range(w):                  # bords effiloches (haut et bas)
            for j in range(rng.randint(0, edge)):
                mask[j, i] = False
            for j in range(rng.randint(0, edge)):
                mask[h - 1 - j, i] = False
        b, l, d = V["cloth"]
        _paint_torn(p, mask, [h] * w, b, l, d, V["clk"], 0, 7.0, 1.0, scorch=mix(d, V["char"][0], 0.5))
    return paint


def p_grass_cut(seed, dry=0.0):
    """Touffe d'herbe (PLAN) : brins de 1 px de hauteurs variees, pointes claires (dry = brins seches)."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["grass"]
        if dry:
            b, l = mix(b, V["cheese"][0], dry), mix(l, V["cheese"][1], dry)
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
    """Mousse pendante (PLAN) : bourrelet au bord haut, meches fines de longueurs variees."""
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
                i += sw + rng.choice((0, 1, 1))
            else:
                i += 1
        for j in range(h):
            for i in range(w):
                if not mask[j, i]:
                    p.clear(i, j, d)
                    continue
                c = l if j == 0 else (d if j >= lens[i] - 1 and j > 1 else b)
                p.put(i, j, p.jit(c, 9))
    return paint


def p_stick_cut(seed):
    """Brindilles / foin (PLAN) : tiges seches inclinees."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["cheese"]
        for j in range(p.h):
            for i in range(p.w):
                p.clear(i, j, d)
        for _ in range(p.w // 2 + 2):
            x = rng.uniform(0, p.w - 1)
            H = rng.randint(p.h // 2, p.h)
            s = rng.uniform(-0.4, 0.4)
            for t in range(H):
                p.put(int(x + s * t), p.h - 1 - t, p.jit(mix(b, d if t < 2 else l, 0.3), 10))
    return paint


# ---------------------------------------------------------------- fers aceres (1.40.1) : dessin du fer en plans croises
# tons du fer : nervure, tranchant avive, facette eclairee, acier moyen, facette d'ombre, liseré sombre (acier clair et
# brillant a reflets argentes, comme la reference ; "or" = fleurons dores des mats)
BLADE_PAL = {"acier": ("fafcff", "dfe5ee", "bfc7d3", "969fae", "666e7e", "2a2d36"),
             "or": ("fff4b8", "f8d878", "e2b048", "b8862c", "7e5618", "3e2808")}
# formes : (ts, pe, pb, tn, hn) = fin de la montee des tranchants (fraction du fer), courbure des tranchants (1 = droits,
# < 1 = ventre de feuille), courbure de la base (> 1 = epaules marquees), debut du collet (fraction de l'image),
# demi-largeur du collet (fraction de la demi-largeur)
BLADE_SHAPES = {"losange": (0.72, 1.0, 4.0, 0.85, 0.22),
                "feuille": (0.56, 0.78, 1.9, 0.86, 0.24),
                "fleuron": (0.62, 1.0, 2.2, 0.8, 0.3)}


def blade_codes(W, H, shape):
    """Texels du fer (W impair, pointe en haut, collet en bas qui entre dans la douille) : -1 transparent, 0 nervure
    centrale claire, 1 tranchant avive (cote eclaire), 2 facette eclairee, 3 acier moyen, 4 ombre (a droite de la
    nervure), 5 liseré sombre."""
    ts, pe, pb, tn, hn = BLADE_SHAPES[shape]
    half, c = W / 2.0, W // 2
    hw = []
    for j in range(H):
        t = (j + 0.5) / H
        if t >= tn:
            w = hn
        else:
            tt = t / tn
            w = (tt / ts) ** pe if tt <= ts else hn + (1 - hn) * (1 - ((tt - ts) / (1 - ts)) ** pb)
        hw.append(w * half)
    ins = [[abs(i - c) <= hw[j] + 0.05 for i in range(W)] for j in range(H)]

    def inside(i, j):
        if j >= H:
            return 0 <= i < W and ins[H - 1][i]      # le collet continue dans la douille
        return 0 <= i < W and 0 <= j and ins[j][i]
    edge = [[ins[j][i] and not all(inside(a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)))
             for i in range(W)] for j in range(H)]
    out = [[-1] * W for _ in range(H)]
    for j in range(H):
        blade = (j + 0.5) / H < tn
        for i in range(W):
            if not ins[j][i]:
                continue
            dx = i - c
            if edge[j][i]:
                k = 5
            elif not blade:
                k = 2 if dx < 0 else (3 if dx == 0 else 4)
            elif dx == 0:
                k = 0
            else:
                s = 1 if dx > 0 else -1
                bevel = any((not inside(a, b)) or (b < H and edge[b][a])
                            for a, b in ((i + s, j), (i + s, j - 1), (i, j - 1), (i + s, j + 1))
                            if abs(a - c) >= abs(dx))
                if dx < 0:
                    k = 1 if bevel else 2
                else:
                    k = 4 if dx == 1 else (2 if bevel else 3)
            out[j][i] = k
    return out


def p_fer(shape, pal="acier"):
    """Fer a DECOUPE (pose sur deux PLANS croises) : silhouette en feuille / losange effile, nervure centrale claire,
    facette eclairee, facette d'ombre, tranchants avives, liseré sombre (blade_codes)."""
    def paint(p, V, var):
        cols = [rgb(x) for x in BLADE_PAL[pal]]
        codes = blade_codes(p.w, p.h, shape)
        for j in range(p.h):
            for i in range(p.w):
                k = codes[j][i]
                if k >= 0:
                    p.put(i, j, cols[k])
                else:
                    p.clear(i, j, cols[5])
    return paint


def p_facette(p, V, var):
    """Facette TRIANGULAIRE de la pointe de fer du bras (PLAN a decoupe, base a gauche, pointe a droite) : fer forge
    clair (tons d'acier) qui s'eclaircit vers la pointe, arete a peine avivee, pied plus sombre, deux rivets."""
    cols = [rgb(x) for x in BLADE_PAL["acier"]]
    W, H = p.w, p.h
    for i in range(W):
        half = (1.0 - (i + 0.5) / W) * H / 2.0 + 0.45
        for j in range(H):
            y = abs(j + 0.5 - H / 2.0)
            if y > half:
                p.clear(i, j, cols[5])
                continue
            c = mix(cols[4], cols[2], min(1.0, 0.15 + i / W))
            if y > half - 1.0:
                c = mix(c, cols[1], 0.35)                  # arete
            if i == 0:
                c = mix(cols[5], cols[4], 0.5)
            p.put(i, j, p.jit(c, 3))
    for j in (H // 2 - H // 4, H // 2 + H // 4 - 1):
        p.put(2, j, cols[1])
        p.put(3, j, cols[5])


def p_douille(p, V, var):
    """Douille d'acier (etiree sur chaque face de l'octogone en croix) : reflet vertical argente, flanc d'ombre, levre
    claire en haut, ourlet sombre en bas."""
    cols = [rgb(x) for x in BLADE_PAL["acier"]]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = cols[1] if i == 1 else (cols[2] if i in (0, 2) else (cols[4] if i >= w - 2 else cols[3]))
            if j == 0:
                c = mix(c, cols[0], 0.5)
            elif j == h - 1:
                c = mix(c, cols[5], 0.55)
            p.put(i, j, c)


def p_collet(p, V, var):
    """Collet de laiton (liseré) au pied de la douille : reflet vertical, flanc d'ombre, arete haute claire."""
    l, b, d, dd = rgb("f4cc66"), rgb("c8923a"), rgb("86581e"), rgb("54360e")
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = l if i == 1 else (d if i >= w - 2 else b)
            if j == 0:
                c = mix(c, rgb("fff0b0"), 0.5)
            elif j == h - 1:
                c = mix(c, dd, 0.6)
            p.put(i, j, c)


# ---------------------------------------------------------------- materiaux : nom -> (mode, largeur, hauteur, peintre)
MATERIALS = {
    # tuiles 64 (planches, poutres, pierre)
    "wood": ("tile", 64, 64, p_planks("wood")),
    "wood_v": ("tile", 64, 64, p_planks("wood", True)),
    "wood_l": ("tile", 64, 64, p_planks("wood_l")),
    "wood_lv": ("tile", 64, 64, p_planks("wood_l", True, 4, 0.8)),
    "wood_d": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6)),
    "wood_dv": ("tile", 64, 64, p_planks("wood_d", True, 4, 0.6)),
    "wood_burnt": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6, soot=1.6)),
    "crate": ("tile", 64, 64, p_planks("crate", False, 4)),
    "crate_v": ("tile", 64, 64, p_planks("crate", True, 4)),
    "red_wood": ("tile", 64, 64, p_planks("red", False, 4, 0.8)),
    "beam": ("tile", 64, 64, p_grain("wood")),
    "beam_v": ("tile", 64, 64, p_grain("wood", True)),
    "beam_g": ("tile", 64, 64, p_grain("wood_g")),
    "beam_gv": ("tile", 64, 64, p_grain("wood_g", True)),
    "beam_l": ("tile", 64, 64, p_grain("wood_l")),
    "beam_burnt": ("tile", 64, 64, p_grain("wood_d", soot=1.4)),
    "stone": ("tile", 64, 64, p_stone),
    "soil": ("tile", 64, 64, p_soil),
    # images a decoupes (plans)
    "canvas_a": ("cut", 11, 16, p_cloth_cut(201, 2, 0.5, 1.0, 1, (1, 3), 4.0)),
    "canvas_b": ("cut", 10, 12, p_cloth_cut(202, 2, 0.45, 1.0, 1, (1, 2), 4.0)),
    "canvas_c": ("cut", 10, 15, p_cloth_cut(203, 2, 0.55, 1.0, 2, (1, 3), 5.0)),
    "canvas_d": ("cut", 9, 10, p_cloth_cut(204, 2, 0.4, 1.0, 1, (1, 3), 4.0)),
    "canvas_e": ("cut", 10, 14, p_cloth_cut(207, 2, 0.4, 1.0, 1, (1, 2), 5.0)),
    "canvas_side": ("cut", 15, 13, p_cloth_cut(205, 2, 0.4, 1.0, 2, (1, 3), 5.0)),
    "canvas_back": ("cut", 13, 10, p_cloth_cut(206, 2, 0.45, 1.0, 1, (1, 3), 5.0)),
    "canvas_top": ("cut", 42, 25, p_cloth_sheet(208, 6)),
    "canvas_f": ("cut", 8, 15, p_cloth_cut(209, 2, 0.55, 1.0, 1, (1, 2), 4.0)),
    "canvas_g": ("cut", 7, 12, p_cloth_cut(210, 2, 0.5, 1.0, 1, (1, 2), 4.0)),
    "sheet_a": ("cut", 42, 8, p_cloth_sheet(211, 2, 1)),
    "sheet_b": ("cut", 42, 7, p_cloth_sheet(212, 3, 0)),
    "sheet_c": ("cut", 42, 7, p_cloth_sheet(213, 2, 0)),
    "sheet_d": ("cut", 42, 7, p_cloth_sheet(214, 2, 1)),
    "sheet_droop": ("cut", 42, 6, p_cloth_cut(215, 2, 0.5, 1.0, 1, (2, 4), 5.0)),
    "cloth_rag": ("cut", 8, 12, p_cloth_cut(310, 2, 0.45, 1.0, 1, (1, 3))),
    "moss_drip": ("cut", 8, 16, p_moss_cut(401)),
    "moss_drip_b": ("cut", 10, 8, p_moss_cut(402, 0.35)),
    "grass_a": ("cut", 8, 8, p_grass_cut(501)),
    "grass_b": ("cut", 8, 6, p_grass_cut(502)),
    "grass_c": ("cut", 6, 5, p_grass_cut(503)),
    "grass_dry": ("cut", 8, 9, p_grass_cut(504, 0.55)),
    "straw": ("cut", 10, 8, p_stick_cut(505)),
    # tuiles 32
    "moss": ("tile", 32, 32, p_cells("moss", 2, 2, 12, 0.4, 0.4)),
    "iron": ("tile", 32, 32, p_iron),
    "rope": ("tile", 32, 32, p_rope(True)),
    "rope_h": ("tile", 32, 32, p_rope(False)),
    "sack": ("tile", 32, 32, p_sack),
    "cloth_s": ("tile", 32, 32, p_cloth_solid),
    "char": ("tile", 32, 32, p_char),
    "ash": ("tile", 32, 32, p_ash),
    "flour": ("tile", 32, 32, p_flat("flour")),
    "bone": ("tile", 32, 32, p_flat("bone")),
    # images 16 et moins (etirees)
    "block": ("stretch", 16, 16, p_block("stone")),
    "block_g": ("stretch", 16, 16, p_block("stone_g")),
    "block_d": ("stretch", 16, 16, p_block("stone", False, 0.82)),
    "block_moss": ("stretch", 16, 16, p_block("stone", True)),
    "rim": ("stretch", 16, 6, p_rim),
    "end": ("stretch", 8, 8, p_end),
    "link": ("stretch", 8, 4, p_link),
    "void": ("stretch", 8, 8, p_void),
    "glow_ember": ("stretch", 8, 8, p_ember),
    "apple": ("stretch", 4, 4, p_fruit("apple")),
    "cabbage": ("stretch", 6, 6, p_fruit("cabbage")),
    "carrot": ("stretch", 4, 4, p_fruit("carrot")),
    "cheese": ("stretch", 6, 6, p_fruit("cheese")),
    # fers aceres (1.40.1) : fer de lance en plans croises, facettes de la pointe du bras, douille, collet
    "fer_feuille": ("cut", 9, 21, p_fer("feuille")), "facette": ("cut", 32, 24, p_facette),
    "douille": ("stretch", 8, 8, p_douille), "collet": ("stretch", 8, 4, p_collet),
}
CUT = {n for n, (mode, _w, _h, _p) in MATERIALS.items() if mode == "cut"}


class Atlas:
    """Meme disposition pour les 6 couleurs ; arr[variant] = tableau RGBA. Les materiaux sont ranges par etageres
    (hauteurs decroissantes) ; save() ecrit les 6 atlas (deterministes : tous les generateurs du groupe ecrivent les
    memes images)."""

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
        if self.base_rows > TEX:
            raise ValueError("materiaux trop nombreux (%d lignes)" % self.base_rows)
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = NAT["wood"][2]
            a[..., 3] = 255
            for i, name in enumerate(MATERIALS):
                _mode, w, h, painter = MATERIALS[name]
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            self.arr[v] = a
        self.base = self.arr

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s_%s.png" % (FAMILY, GROUP, v))

    def save(self):
        out = {}
        for v in VARIANTS:
            p = self.path(v)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(self.arr[v], "RGBA").save(p, optimize=True)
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
    """Modele a boites alignees + plans, os eventuellement tournes, atlas du groupe B."""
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
        if lo[1] < 0 and rot is None and all(x.rot is None for x in _chain(bone)):
            hi[1] -= lo[1]
            lo[1] = 0.0
        faces = self._faces(mat)
        Rc = np.eye(3)
        for x in _chain(bone):
            if x.rot is not None:
                Rc = x.rot @ Rc
        if rot is not None:
            Rc = Rc @ np.asarray(rot)
        if ground and abs(Rc[1, 1] - 1) < 1e-9 and self._world(bone, lo)[1] <= 1e-6:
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
        """Le .bbmodel (texture embarquee : atlas rouge)."""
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
        tname = "%s_%s_rouge.png" % (FAMILY, GROUP)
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


def frame_of(d, roll=0.0):
    """Matrice dont l'axe x local suit la direction d (y local au plus pres de la verticale), puis roulis roll."""
    x = np.asarray(d, float)
    x = x / np.linalg.norm(x)
    up = np.array([0.0, 1.0, 0.0]) if abs(x[1]) < 0.95 else np.array([1.0, 0.0, 0.0])
    z = np.cross(x, up)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    return np.column_stack([x, y, z]) @ rx(roll)


def wheel(m, bone, name, c, r, th=3 * P, rim=3.5 * P, hub=0.2, spokes=8, skip_rim=(), skip_spoke=(), broken=None,
          R=None, mat="beam", hub_mat="wood_d", cap_mat="iron", phase=0.0, n_rim=12, spoke_w=1.75 * P, spoke_d=1.25 * P,
          backing=False):
    """Roue de charrette a RAYONS dans le plan x-y (face +z), centre c, rayon r (milieu de la jante) : jante ronde de
    n_rim troncons droits (epaisseurs alternees), bois a l'interieur et BANDAGE DE FER a l'exterieur (image 'rim',
    face exterieure en fer, bouts des troncons en bois casse), spokes rayons de spoke_w qui partent du moyeu sans se
    toucher (os detail_<name>), moyeu octogonal (deux carres) et chapeau d'essieu. R = inclinaison de toute la roue (autour de c).
    skip_rim / skip_spoke = pieces absentes ; broken = {rayon: fraction} = rayon CASSE (moignon et echarde).
    backing = fond sombre dans le plan median (carre dont les cotes et les coins restent dans la jante) : les jours entre les
    rayons restent sombres et ne laissent jamais voir le chassis en fentes (roues collees a une structure)."""
    c = np.asarray(c, float)
    broken = broken or {}
    R0 = (np.eye(3) if R is None else np.asarray(R, float)) @ rz(phase)
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    out = []
    rim_mats = {"all": "rim", "-y": "iron", "+y": "wood_d", "+x": "end", "-x": "end"}
    for i in range(n_rim):
        if i in skip_rim:
            continue
        a = math.radians(i * da)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + (0.5, -0.25, -1.0)[i % 3] * P if n_rim % 3 == 0 else (th if i % 2 == 0 else th - 1 * P)
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, rim, t), rim_mats, R0 @ rz(i * da + 90.0)))
    sb = m.bone("detail_%s" % name, parent=bone)      # rayons : os detail (les jours restent de vraies ouvertures)
    hub = max(hub, 0.19)
    hh = hub * 0.8
    r0 = max(hh - 0.022, spoke_w / 2 / math.tan(math.pi / spokes) + 0.002)     # dans le moyeu, sans se croiser
    r1 = r
    L = r1 - r0
    e = 1.1 / 64
    for i in range(spokes):
        if i in skip_spoke:
            continue
        ang = i * 360.0 / spokes + 360.0 / spokes / 2
        a = math.radians(ang)
        Ri = R0 @ rz(ang)
        if i in broken:
            Lb = L * broken[i]
            rm = r0 + Lb / 2
            out.append(rbox(m, sb, "%s_rayon%d" % (name, i), c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0]),
                            (Lb, spoke_w, spoke_d), {"all": mat, "+x": "end"}, Ri))
            ls = min(0.09, L * 0.25)
            g = 0.6 / 64
            xs = r0 + Lb - 0.03 + ls / 2
            loc = np.array([xs, (spoke_w / 2 - e - 0.01) / 2, 0.0])
            out.append(rbox(m, sb, "%s_echarde%d" % (name, i), c + Ri @ loc,
                            (ls + 0.03, spoke_w / 2 - e + 0.01, spoke_d - 2 * e), {"all": "beam_l", "+x": "end"}, Ri))
            continue
        rm = (r0 + r1) / 2
        cc = c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        out.append(rbox(m, sb, "%s_rayon%d" % (name, i), cc, (L, spoke_w, spoke_d), mat, Ri))
    # moyeu octogonal (deux carres a 45 deg) tourne pour qu'aucune face ne soit parallele au bout d'un rayon
    sa = [((i + 0.5) * 360.0 / spokes) % 45.0 for i in range(spokes)]
    phi = max((k * 2.5 for k in range(18)),
              key=lambda f: min(min(abs(f - a), 45.0 - abs(f - a)) for a in sa))
    out.append(rbox(m, bone, "%s_moyeu" % name, c, (hub * 1.6, hub * 1.6, th + 1.5 * P), hub_mat, R0 @ rz(phi + 45.0)))
    out.append(rbox(m, bone, "%s_moyeu2" % name, c, (hub * 1.6, hub * 1.6, th), hub_mat, R0 @ rz(phi)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.0625 * P]),
                    (hub * 0.7, hub * 0.7, 1.375 * P), cap_mat, R0 @ rz(phi)))
    if backing:
        # z de -0.3 a +0.25 px : loin des faces des rayons (+-spoke_d/2) et de la jante (>= th/2 - 1 px)
        hb = (r - rim / 2) / math.cos(math.radians(180.0 / n_rim)) + 0.01      # cotes noyes dans la jante
        assert hb * math.sqrt(2) < r + rim / 2 - 0.01, "fond de roue trop grand"   # coins caches dans la jante
        out.append(rbox(m, bone, "%s_fond" % name, c + R0 @ np.array([0, 0, -0.025 * P]), (2 * hb, 2 * hb, 0.55 * P),
                        "void", R0 @ rz(phi + 11.25)))
    return out


def wheel_low(c, r, **kw):
    """Plus bas point (y monde) d'une roue batie a l'essai (modele jetable, os racine) : pour la poser au sol."""
    t = Model("essai")
    return min_y(t, wheel(t, t.root, "essai", c, r, **kw))


def plank_wheel(m, bone, name, c, r, th=3 * P, R=None, missing=(), mat="wood_d", rim_mat="beam", cap_mat="iron"):
    """Roue pleine en planches (plan x-y, face +z) : trois planches + carre tourne de 45 deg, jante octogonale,
    moyeu et chapeau ; missing = segments de jante (0-7) et planches ('p0', 'p1', 'p2') absents."""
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
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, 3 * P, t), {"all": "rim", "-y": "iron", "+y": rim_mat},
                        R0 @ rz(i * 45.0 + 90.0)))
    out.append(rbox(m, bone, "%s_moyeu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.75 * P]), (0.2, 0.2, 2.5 * P), rim_mat,
                    R0 @ rz(22.5)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 3.25 * P]), (0.09, 0.09, 1.5 * P), cap_mat,
                    R0))
    return out


def beam(m, bone, name, a, b, w, h=None, mat="beam", roll=0.0, split_a=False, split_b=False, tip=None, seed=None,
         end_mat="end", splinter_mat="beam_l", ground=False, overlap=False):
    """Poutre de section w x h (largeur sur y local, epaisseur sur z local) de a a b (points du repere de l'os),
    tournee de roll autour de son axe. split_a / split_b = bout ECLATE : la poutre s'arrete tip avant le bout et des
    echardes (2 ou 3 quarts de section, en diagonale, longueurs inegales, bois clair) depassent jusqu'au point ;
    overlap = deux echardes diagonales qui se recouvrent au centre (pas de fente quand la piece passe devant une autre).
    Bouts en bois de bout (cernes). Renvoie {'corps': boite, 'R': matrice, 'L': longueur}."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    h = w if h is None else h
    d = b - a
    L = float(np.linalg.norm(d))
    R = frame_of(d, roll)
    rng = random.Random(seed if seed is not None else zlib.crc32(name.encode()))
    tip = tip if tip is not None else min(0.24, max(0.1, 1.3 * w))
    sa = tip if split_a else 0.0
    sb = tip if split_b else 0.0
    body = rbox(m, bone, name, a + R @ np.array([(sa + L - sb) / 2, 0, 0]), (L - sa - sb, w, h),
                {"all": mat, "+x": end_mat, "-x": end_mat}, R, ground=ground)
    out = {"corps": body, "R": R, "L": L}
    e, g = 1.1 / 64, 0.6 / 64
    if overlap:                 # deux echardes diagonales qui se recouvrent au centre (aucune fente vue de cote)
        quads = [(2, 2), (-2, -2)]
    elif min(w, h) >= 0.17:
        quads = [(1, 1), (-1, -1), (1, -1)]
    elif min(w, h) >= 0.12:
        quads = [(1, 1), (-1, -1)]
    elif w >= 0.115:            # piece plate : deux demi-sections (sur y), pleine epaisseur
        quads = [(1, 0), (-1, 0)]
    else:                       # piece fine : une seule pointe centree, plus mince
        quads = [(0, 0)]
    for side, s in (("a", sa), ("b", sb)):
        if not s:
            continue
        fr = [1.0, rng.uniform(0.45, 0.7), rng.uniform(0.2, 0.38)]
        rng.shuffle(fr)
        for k, (sy, sz) in enumerate(quads):
            li = max(0.04, s * fr[k])
            if abs(sy) == 2:
                g2 = 1.0 / 32
                y0, y1 = sorted((-sy / 2 * g2, sy / 2 * (w / 2 - e)))
                z0, z1 = sorted((-sz / 2 * g2, sz / 2 * (h / 2 - e)))
            else:
                y0, y1 = sorted((sy * g, sy * (w / 2 - e))) if sy else (-(w / 2 - e), w / 2 - e)
                z0, z1 = sorted((sz * g, sz * (h / 2 - e))) if sz else (-(h / 2 - e), h / 2 - e)
            back = 0.04 + 0.03 * k          # bouts noyes dans la poutre : decales d'une echarde a l'autre
            if side == "b":
                xa, xb = L - s - back, L - s + li
            else:
                xa, xb = s - li, s + back
            loc = np.array([(xa + xb) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
            mats = {"all": splinter_mat, "+x": end_mat, "-x": end_mat}
            out["echarde_%s%d" % (side, k)] = rbox(m, bone, "%s_echarde_%s%d" % (name, side, k), a + R @ loc,
                                                    (xb - xa, y1 - y0, z1 - z0), mats, R)
    return out


FER_SHAPE = {"fer_feuille": "feuille"}


def up_frame(d):
    """Matrice qui envoie +y sur la direction d (x et z locaux perpendiculaires) : piece construite debout puis
    couchee le long de d (os tourne)."""
    F = frame_of(d)
    return np.column_stack([-F[:, 1], F[:, 0], F[:, 2]])


def spear_head(m, bone, name, x, y, z, head, mat="fer_feuille", sock=(1.2, 0.85), coll=(1.6, 1.3), sock_h=0.13,
               coll_h=0.07, bague=0.65):
    """Tete de lance posee en (x, y, z) (pied du collet), pointe vers +y de l'os : COLLET de laiton (liseré) et
    DOUILLE d'acier OCTOGONAUX en croix (deux boites croisees, hauteurs decalees de 1/32 : aucune face confondue),
    bague a la bouche, FER ACERE = deux PLANS croises a 90 degres (decoupe alpha 0/255 : nervure claire, tons d'acier,
    liseré sombre) dont le collet entre dans la douille. Renvoie le y de la pointe."""
    W, H = MATERIALS[mat][1], MATERIALS[mat][2]
    tn = BLADE_SHAPES[FER_SHAPE[mat]][3]
    wf = head * W / H
    e = 1.0 / 32
    yd0 = y + coll_h
    yd1 = yd0 + sock_h
    ys1 = yd1 + 0.035
    yt = ys1 + P / 2 + head * tn
    yp0 = yt - head
    for k, (a, b) in enumerate((coll, coll[::-1])):
        m.box(bone, "%s_collet_%d" % (name, k), x - a * P, y + k * 0.6 * e, z - b * P, x + a * P, yd0 - k * 0.6 * e,
              z + b * P, "collet", ground=False)
    for k, (a, b) in enumerate((sock, sock[::-1])):
        m.box(bone, "%s_douille_%d" % (name, k), x - a * P, yd0 + k * e, z - b * P, x + a * P, yd1 - k * e, z + b * P,
              "douille", ground=False)
    m.box(bone, name + "_bague", x - bague * P, yd1, z - bague * P, x + bague * P, ys1, z + bague * P, "douille",
          ground=False)
    m.plane(bone, "cut_%s_fer" % name, "+z", x - wf / 2, yp0, z, x + wf / 2, yt, z, mat)
    m.plane(bone, "cut_%s_fer_x" % name, "+x", x, yp0, z - wf / 2, x, yt, z + wf / 2, mat)
    return yt


def iron_point(m, bone, name, a, R, L, w, length=0.46, sleeve=0.18):
    """Pointe de fer au bout d'une poutre (a, repere R, longueur L, section w) : FRETTE de fer qui enveloppe le bout,
    puis pyramide ACEREE a 4 FACETTES = quatre PLANS triangulaires (decoupe alpha) inclines vers l'axe, qui se
    rejoignent exactement sur leurs aretes et a la pointe (silhouette a bords droits, sans marches)."""
    g = 1.6 / 32
    rbox(m, bone, name + "_frette", np.asarray(a, float) + R @ np.array([L - sleeve / 2 + 0.02, 0, 0]),
         (sleeve, w + g, w + g), "iron", R)
    p0 = np.asarray(a, float) + R @ np.array([L + 0.02, 0, 0])
    pb = m.bone(name, bone, pivot=tuple(p0), rot=R)
    h = (w + g) / 2 - 0.012
    S = math.hypot(length, h)
    th = math.degrees(math.atan2(h, length))
    for k in range(4):
        Rk = rx(90.0 * k) @ ry(th)
        c = p0 + rx(90.0 * k) @ np.array([length / 2 - 0.005, 0.0, h / 2])
        m.plane(pb, "cut_%s_facette_%d" % (name, k), "+z", c[0] - S / 2, c[1] - h, c[2], c[0] + S / 2, c[1] + h, c[2],
                "facette", rot=Rk)
    return pb


def crate(m, bone, name, x0, x1, y0, y1, z0, z1, plank="crate", frame="beam_l", fw=2.0 * P, broken=None, open_top=False,
          rivets=True, ground=True):
    """Caisse (reprise de necro_caisses_eventrees) : corps en planches, poteaux d'angle (debordent de fw/2), traverses
    hautes et basses, rivets ; broken = (x0, x1, y0, y1) : planches arrachees sur la face avant (interieur sombre en
    retrait, bords dechiquetes) ; open_top : caisse ouverte (rebord de 1.5 px, interieur sombre). Renvoie un dict."""
    out = {}
    kw = dict(ground=ground)
    if open_top:
        t = 1.5 * P
        out["fond"] = m.box(bone, name + "_rempli", x0 + t, y0, z0 + t, x1 - t, y1 - 0.12, z1 - t, {"all": plank, "+y": "void"}, **kw)
        out["av"] = m.box(bone, name + "_paroi_av", x0, y0, z1 - t, x1, y1, z1, {"all": plank, "-z": "wood_d", "+y": frame}, **kw)
        out["ar"] = m.box(bone, name + "_paroi_ar", x0, y0, z0, x1, y1, z0 + t, {"all": plank, "+z": "wood_d", "+y": frame}, **kw)
        out["g"] = m.box(bone, name + "_paroi_g", x0, y0, z0 + t, x0 + t, y1, z1 - t, {"all": plank, "+x": "wood_d", "+y": frame}, **kw)
        out["d"] = m.box(bone, name + "_paroi_d", x1 - t, y0, z0 + t, x1, y1, z1 - t, {"all": plank, "-x": "wood_d", "+y": frame}, **kw)
    elif broken:
        bx0, bx1, by0, by1 = broken
        ins = 1.5 * P
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1 - ins, {"all": plank, "+z": "void"}, **kw)
        ys = []
        y = y0
        k = 0
        while y < y1 - 1e-6:
            hh = min(0.2 + 0.03 * (k % 2), y1 - y)
            if y1 - (y + hh) < 0.05:
                hh = y1 - y
            ys.append((y, y + hh))
            y += hh
            k += 1
        for i, (a, b) in enumerate(ys):
            dz = 0.25 * P * (i % 2)
            if b <= by0 or a >= by1:
                out["planche%d" % i] = m.box(bone, "%s_planche%d" % (name, i), x0, a, z1 - ins, x1, b, z1 - dz, plank, **kw)
            else:
                jag = (i % 3) * 0.05
                if bx0 - jag > x0 + 0.05:
                    m.box(bone, "%s_planche%dg" % (name, i), x0, a, z1 - ins, bx0 - jag, b, z1 - dz,
                          {"all": plank, "+x": "end"}, **kw)
                if bx1 + jag < x1 - 0.05:
                    m.box(bone, "%s_planche%dd" % (name, i), bx1 + jag, a, z1 - ins, x1, b, z1 - dz,
                          {"all": plank, "-x": "end"}, **kw)
    else:
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1, plank, **kw)
    h = fw / 2
    for i, (cx, cz) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
        out["poteau%d" % i] = m.box(bone, "%s_poteau%d" % (name, i), cx - h, y0, cz - h, cx + h, y1 + P, cz + h,
                                    {"all": frame, "+y": "end"}, **kw)
    hr = h - 0.5 * P
    for nm, ya, yb in (("haut", y1 - fw, y1 + 0.5 * P), ("bas", y0, y0 + fw)):
        out["rail_av_" + nm] = m.box(bone, "%s_rail_av_%s" % (name, nm), x0 + h, ya, z1 - hr, x1 - h, yb, z1 + hr, frame, **kw)
        m.box(bone, "%s_rail_ar_%s" % (name, nm), x0 + h, ya, z0 - hr, x1 - h, yb, z0 + hr, frame, **kw)
        m.box(bone, "%s_rail_g_%s" % (name, nm), x0 - hr, ya, z0 + h, x0 + hr, yb, z1 - h, frame, **kw)
        m.box(bone, "%s_rail_d_%s" % (name, nm), x1 - hr, ya, z0 + h, x1 + hr, yb, z1 - h, frame, **kw)
    if rivets:
        for i, (cx, yy) in enumerate(((x0, y1 - fw / 2), (x1, y1 - fw / 2))):
            m.box(bone, "%s_rivet%d" % (name, i), cx - 0.5 * P, yy - 0.5 * P, z1 + h - 0.25 * P, cx + 0.5 * P, yy + 0.5 * P,
                  z1 + h + 0.5 * P, "iron", **kw)
    return out


def barrel(m, bone, name, c, r, h, mat="crate_v", top="wood_l", hoops=(0.18, 0.82), ground=True, open_top=False):
    """Tonneau octogonal debout : deux prismes carres (le second tourne de 45 deg, 1 px plus bas), cercles de fer
    (carre + carre tourne, decales de 1/3 px), couvercle en planches (ou ouvert : interieur sombre)."""
    x, y, z = c
    s = r * 0.93
    out = [m.box(bone, name + "_a", x - s, y, z - s, x + s, y + h, z + s, {"all": mat, "+y": "void" if open_top else top},
                 ground=ground)]
    out.append(rbox(m, bone, name + "_b", (x, y + (h - P) / 2, z), (2 * s, h - P, 2 * s), {"all": mat, "+y": "wood_d"},
                    ry(45.0), ground=ground))
    for i, f in enumerate(hoops):
        yy = y + h * f
        g = s + 0.5 * P
        out.append(m.box(bone, "%s_cercle%d" % (name, i), x - g, yy - 0.75 * P, z - g, x + g, yy + 0.75 * P, z + g, "iron",
                         ground=ground))
        out.append(rbox(m, bone, "%s_cercle%db" % (name, i), (x, yy, z), (2 * g, 2.1 * P, 2 * g), "iron", ry(45.0),
                        ground=ground))
    return out


def sack(m, bone, name, c, w, h, d, mat="sack", tie=True, ground=True):
    """Sac de toile debout : panse, epaules, col noue (corde) et bouchon froisse."""
    x, y, z = c
    out = [m.box(bone, name, x - w / 2, y, z - d / 2, x + w / 2, y + h * 0.7, z + d / 2, mat, ground=ground)]
    out.append(m.box(bone, name + "_epaule", x - w * 0.42, y + h * 0.7, z - d * 0.4, x + w * 0.42, y + h * 0.84, z + d * 0.4,
                     mat, ground=ground))
    out.append(m.box(bone, name + "_col", x - w * 0.16, y + h * 0.84, z - d * 0.15, x + w * 0.16, y + h, z + d * 0.15, mat,
                     ground=ground))
    if tie:
        out.append(m.box(bone, name + "_lien", x - w * 0.16 - 0.5 * P, y + h * 0.86, z - d * 0.15 - 0.5 * P,
                         x + w * 0.16 + 0.5 * P, y + h * 0.86 + P, z + d * 0.15 + 0.5 * P, "rope_h", ground=ground))
    return out


def sag_points(a, b, sag, n):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a + (b - a) * t
        p[1] -= sag * 4 * t * (1 - t)
        pts.append(p)
    return pts


def chain(m, bone, name, pts, link=0.16, w=0.09, t=0.04, step=None):
    """Chaine : maillons (boites a fente sombre peinte) le long de la polyligne pts, tournes de 90 deg un sur deux."""
    step = step or link * 0.8
    seg = [(np.asarray(pts[i], float), np.asarray(pts[i + 1], float)) for i in range(len(pts) - 1)]
    total = sum(float(np.linalg.norm(q - p)) for p, q in seg)
    out = []
    s = link / 2
    i = 0
    while s <= total - link / 2 + 1e-9:
        acc = 0.0
        for p, q in seg:
            ln = float(np.linalg.norm(q - p))
            if s <= acc + ln + 1e-9:
                c = p + (q - p) * ((s - acc) / ln)
                d = q - p
                break
            acc += ln
        R = frame_of(d, 90.0 * (i % 2))
        out.append(rbox(m, bone, "%s_%d" % (name, i), c, (link, w, t), {"all": "iron", "+z": "link", "-z": "link"}, R))
        s += step
        i += 1
    return out


def rope_line(m, bone, name, a, b, th=1.5 * P, mat="rope_h", sag=0.0, n=None):
    """Corde tendue (ou affaissee de sag) entre a et b : troncons tournes de section th (epaisseurs alternees)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = n or max(1, int(np.linalg.norm(b - a) / 0.25))
    pts = sag_points(a, b, sag, n)
    out = []
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        L = np.linalg.norm(q - p) + (th * 0.6 if n > 1 else 0.0)
        sz = th * (1.0 + 0.3 * (i % 2))
        out.append(rbox(m, bone, "%s_%d" % (name, i), (p + q) / 2, (L, sz, sz), mat, frame_of(q - p)))
    return out


def rock(m, bone, name, c, s, yaw=0.0, mat="block", y=0.0, tilt=0.0):
    """Pierre (boite biseautee) posee en (x, z), tailles s, tournee de yaw (et legerement penchee de tilt)."""
    x, z = c
    R = ry(yaw) @ rz(tilt)
    lift = 0.0
    if tilt:
        lift = abs(math.sin(math.radians(tilt))) * s[0] / 2
    return rbox(m, bone, name, (x, y + s[1] / 2 + lift, z), s, mat, R, ground=True)


def goods(m, bone, name, c, n, rx_, rz_, seed=1, kinds=("apple", "cabbage", "carrot", "cheese", "apple", "flour")):
    """Marchandises renversees : petits fruits, legumes, fromages, sacs de farine eparpilles dans l'ellipse."""
    rng = random.Random(seed)
    x0, z0 = c
    out = []
    sizes = {"apple": 0.11, "cabbage": 0.17, "carrot": 0.09, "cheese": 0.16, "flour": 0.14}
    placed_ = []
    for i in range(n):
        k = kinds[i % len(kinds)]
        s = sizes[k] * rng.uniform(0.85, 1.15)
        rad = s * (1.35 if k == "carrot" else 0.75)
        for _try in range(60):          # jamais deux pieces qui se touchent
            a = rng.uniform(0, 2 * math.pi)
            r = math.sqrt(rng.uniform(0.05, 1))
            x, z = x0 + r * rx_ * math.cos(a), z0 + r * rz_ * math.sin(a)
            if all(math.hypot(x - px, z - pz) > rad + pr + 0.01 for px, pz, pr in placed_):
                break
        else:
            continue
        placed_.append((x, z, rad))
        if k == "carrot":
            dims = (s * 2.4, s * 0.8, s * 0.8)
        elif k == "cheese":
            dims = (s, s * 0.55, s)
        else:
            dims = (s, s * 0.9, s)
        out.append(rbox(m, bone, "%s_%d" % (name, i), (x, dims[1] / 2, z), dims, k, ry(rng.uniform(0, 90)), ground=True))
    return out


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
    """Rideau de mousse pendante (PLAN) colle devant une face."""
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


def debris(m, name, cx, cz, rx_, rz_, n=7, seed=1, mats=("soil", "soil", "stone"), bone=None, hmax=2.5):
    """Petits debris au sol (jamais une plateforme) : n dalles basses irregulieres (1 a hmax px) semees dans
    l'ellipse (cx, cz, rx, rz) sur une grille de 1/16."""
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


def strip(m, n, x0, x1, y_top, length, z, mat, axis="z"):
    """Lambeau de toile qui pend et ONDULE : os wave_<n> (plan x-y a z, rotation autour de X) ou wavez_<n> (axis
    'x' : plan z-y a x = z, de x0 a x1 en z), pivot au bord HAUT ; le bas reste au-dessus du sol."""
    length = min(length, y_top - 0.02)
    if axis == "z":
        bn = m.bone("wave_%d" % n, pivot=((x0 + x1) / 2, y_top, z))
        return m.plane(bn, "toile_%d" % n, "+z", x0, y_top - length, z, x1, y_top, z, mat)
    bn = m.bone("wavez_%d" % n, pivot=(z, y_top, (x0 + x1) / 2))
    return m.plane(bn, "toile_%d" % n, "+x", z, y_top - length, x0, z, y_top, x1, mat)



# ---------------------------------------------------------------- rendu
def visible(chain, variant):
    if variant is None:
        return True
    for nm in chain:
        if nm.startswith("only_") and nm.split("_")[1] != variant:
            return False
    return True


def is_detail(chain):
    """Os detail* (masques au loin par le rendu Java) : exclus de la couverture des trous."""
    return any(n.startswith("detail") for n in chain)


def faces_variant(model, variant):
    return [f for f in DA.faces_of(model) if visible(f["chain"], variant)]


def quads(model, variant=None, hide_detail=False):
    out = []
    for f in faces_variant(model, variant):
        if hide_detail and is_detail(f["chain"]):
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
    faces = [f for f in faces_variant(model, variant) if not is_cut(f["el"]) and not is_detail(f["chain"])]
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


FAST = ("rouge",)


def audit(model, texs, required=(), verbose=True, max_cubes=400, variants=VARIANTS):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et ceux des
    autres caches). Renvoie le rapport ; rep["defects"] doit valoir 0."""
    A = atlas()
    rep = {"per": {}}
    total = 0
    for v in variants:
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
        for v in variants:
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
        if is_detail(f["chain"]) or is_cut(f["el"]):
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
    """(nombre de trous, ensemble des paires coplanaires, modele) ; seuls les tissus changent d'une couleur a l'autre
    (plans exclus de la couverture) : la variante rouge suffit pour reboucher (l'audit final passe les 6 atlas)."""
    model = m.to_json(b"")
    A = m.atlas
    holes = sum(len(hole_spots(model, A.base[v], v)) for v in FAST)
    cop = _PairSet((v, f["el"], f["fname"], g["el"], g["fname"]) for v in FAST
                   for f, g, dd in DA.parallel_pairs(faces_variant(model, v)))
    return holes, cop, model


def _low(m, bx):
    """Plus bas point (monde) d'une boite (tournee ou non, dans son os)."""
    c, half = (bx.lo + bx.hi) / 2, (bx.hi - bx.lo) / 2
    R = np.eye(3) if bx.rot is None else bx.rot
    return min(m._world(bx.bone, c + R @ (half * np.array([sx, sy, sz])))[1]
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))


def _grow_rot(m, bx):
    """Allonge de 1/64 par bout une boite tournee (sauf si elle passerait sous le sol)."""
    k = int(np.argmax(bx.hi - bx.lo))
    lo, hi = bx.lo.copy(), bx.hi.copy()
    bx.lo[k] -= P / 4
    bx.hi[k] += P / 4
    if _low(m, bx) < -1e-6:
        bx.lo, bx.hi = lo, hi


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
        for v in FAST:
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
                _grow_rot(m, bx)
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
                    _grow_rot(m, bx)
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




# ---------------------------------------------------------------- planche de comparaison (case + rendu 3/4 + couleurs)
def ref_image(name, height=420):
    fn, crop = REF_CASES[name]
    ref = Image.open(os.path.join(REF_DIR, fn)).convert("RGB").crop(crop)
    rs = min(4.0, height / ref.height)
    return ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)


def board(model, name, variants=PLAIN, yaw=-24.0, pitch=24.0, label=""):
    """<scratchpad>/out139/<name>_cmp.png : la case de reference a cote du rendu 3/4 du modele ; objet V : les 6
    couleurs ; dessous, vues de controle (face, 3/4 droite, dos, dessus)."""
    A = atlas()
    ref = ref_image(name)
    v0 = variants[0]
    main = render(model, A.arr[v0], max(560, ref.width), ref.height, variant=v0, **cam(model, yaw, pitch, fov=24))
    W, H = 400, 300
    rows = []
    if len(variants) > 1:
        cm = cam(model, yaw, pitch)
        vs = [(v, render(model, A.arr[v], W, H, variant=v, **cm)) for v in variants]
        rows += [vs[:3], vs[3:]]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    W2, H2 = 300, 240
    rows.append([("face ortho", render(model, A.arr[v0], W2, H2, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
                 ("3/4 droite", render(model, A.arr[v0], W2, H2, **cam(model, 40, 22))),
                 ("3/4 dos", render(model, A.arr[v0], W2, H2, **cam(model, 160, 22))),
                 ("dessus", render(model, A.arr[v0], W2, H2, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c),
                                   ortho=span))])
    width = max(ref.width + main.width + 24, 3 * (W + 8) + 8, 4 * (W2 + 8) + 8)
    height = ref.height + 40 + sum(row[0][1].height + 26 for row in rows)
    sh = Image.new("RGB", (width, height), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + ref.height + 6
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (im.width + 8), y + 18))
            dr.text((12 + k * (im.width + 8), y + 2), t, fill=(235, 225, 200))
        y += row[0][1].height + 26
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, export, descripteurs, icones, audit
def finish(m, light=0, required=(), variants=PLAIN, yaw=-24.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", max_cubes=400):
    """variants = VARIANTS (objet V : 6 descripteurs, 6 icones, audit des 6 atlas) ou PLAIN (objet sans variante :
    un descripteur, une icone, atlas rouge)."""
    m.resolve(verbose=verbose)
    fix_holes(m)
    A = m.atlas
    pngs = A.save() if write else {"rouge": b""}
    model = m.to_json(pngs["rouge"])
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name), os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
    faces = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    plain = len(variants) == 1
    if write:
        for v in variants:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s_%s.png" % (FAMILY, GROUP, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if not plain:
                data["variant"] = v
            stem = m.name if plain else "%s_%s" % (m.name, v)
            p = os.path.join(ASSETS, "%s/%s.json" % (FAMILY, stem))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s.png" % stem),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, variant=v)
    print("%s: %d cubes, etendue %s, %d colliders, light %s" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes, variants=variants)
    rep["extent"] = ext
    board(model, m.name, variants, yaw=yaw, pitch=pitch,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


def min_y(m, boxes=None):
    """Plus bas point (blocs) des faces des boites donnees (toutes par defaut) : controle avant finish."""
    model = m.to_json(b"")
    names = None if boxes is None else {b.name for b in boxes}
    ys = [f["corners"][:, 1].min() for f in DA.faces_of(model) if names is None or f["el"] in names]
    return float(min(ys))


GENERATORS = ("charrette_detruite", "charrette_renversee", "engin_siege", "roue_cassee", "caisses_detruites")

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
    print("GROUPE B : DEFAUTS TOTAUX = %d" % total)

