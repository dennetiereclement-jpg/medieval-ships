"""Bibliotheque du GROUPE H des decorations « Champ de bataille & siege » (1.40.0, serie 2) : tours de siege, echelle.

    bataille_tour_roulante (V), bataille_tour_mobile (V), bataille_echelle_militaire (element modulaire)
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_h.py all)

Copie adaptee de tools/bataille/batlib_e.py (1.39, la tour de guet : Painter a alpha 0/255, boites tournees, PLANS a
une face, reperes penches, resolveur, fix_rot, fix_holes, search, rendu, icone, audit par atlas), avec la roue a rayons
a fond sombre de batlib_b.py (charrettes) et la banniere a epees croisees de batlib_a.py. Palette relevee sur
scratchpad/ref140/siege.png (cases 5, 6 ; l'echelle : cases 3, 5, 16).

NOUVEAU (1.40) : ANIMATIONS DECLENCHEES au format Blockbench (m.anim(...) -> "animations" du .bbmodel, lu par
BbModel ; semantique de reference tools/preview.py sample_channel / bone_pose : les angles des images cles s'ajoutent
aux angles de l'os, qui pivote sur son origine) et leurs EVENEMENTS (sons, poussiere) dans le descripteur, champ
"anims". Les os animes (roues, passerelle, chaines) ne cachent jamais rien (pas de masquage par eux, aucune de leurs
faces masquee). anim_check() echantillonne les images cles avec preview.bone_pose / build_mesh : moyeux immobiles,
chaines continues, rien sous le sol, pose finale ; board() rend des images de chaque animation dans la planche.

ATLAS DU GROUPE : textures/entity/bataille_h_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seule la banniere (cut_banner_*) change d'une couleur a l'autre (meme graine, meme decoupe ; teinte de la couleur,
embleme d'epees croisees creme, or fonce sur beige et blanc). L'echelle (sans variante) utilise bataille_h_rouge.png.

    import batlib_h as bh
    m = bh.Model("bataille_tour_roulante")          # os racine, os "detail" (masque au loin)
    bh.plank_wall(m, os, "mur", "+x", y0, y1, h0, h1, n)    # bardage de planches qui suit le fruit de la tour
    bh.wheel(m, m.moving("roue_0", pivot=moyeu), "roue_0", moyeu, r, R=bh._ry(90), backing=True)   # roue a rayons
    bh.ladder(m, os, "echelle", pied, sommet, largeur)       # echelle de siege (montants, barreaux, ligatures)
    m.plane(bone, "banniere", centre, (w, h), "cut_banner_a", R)   # PLAN : cube d'epaisseur 0, UNE seule face
    m.anim("roues", "loop", 2.0, {"roue_0": {"rotation": [(t, (x, y, z)), ...]}}, events=[(0.0, "wheel")])
    m.collide((x0, y0, z0, x1, y1, z1)) ; m.ladder((...))
    bh.finish(m, light=0, variant=True)              # resolve + fix_rot + fix_holes + export + descripteur(s) +
                                                     # icone(s) + audit des atlas + verification des animations +
                                                     # planche out140/<nom>_cmp.png

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Les tours roulent vers l'avant (+z) : roues sur les flancs (essieux selon x), la
passerelle de la grande tour s'abat vers l'avant. Materiaux "tuile" (64 px) plaques a 16 px par bloc ; materiaux
"image" (< 64 px) etires sur chaque face ; SPRITES DECOUPES (nom cut_*) a texels alpha 0 / 255 etires sur un PLAN.
Angles des images cles : convention Blockbench (x et z changent de signe par rapport au repere ci-dessus : une
rotation de +a degres autour de +x du repere s'ecrit x = -a ; autour de y, meme signe).

QUALITE (audit() ci-dessous, ZERO defaut exige, sur les 6 atlas pour un objet a variantes) : paires de faces
paralleles qui se recouvrent a moins de 1/64, cubes < 1/64 (sauf plans a une face), texels alpha hors {0, 255}, faces
pleines (nom non cut_) sur texels non opaques, trous parasites (methode tools/forge/forge_audit.py), contrat (os fx_*
vides et de type connu, os animes non vides, <= 600 cubes par tour / 120 par element modulaire, bornes, plans,
animations : os existants, images cles, longueur, evenements de type connu et points fx_ existants).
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
GROUP = "h"
COLORS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
ATLAS_NAME = "bataille_h_rouge.png"          # texture embarquee dans le .bbmodel (et des objets sans variante)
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

# case de la planche de reference de chaque objet (les elements modulaires : la case ou on les a tailles)
REF_CELL = {"bataille_tour_roulante": 5, "bataille_tour_mobile": 6, "bataille_echelle_militaire": 5}

# types de points de particules du contrat (1.36 + 1.37 + 1.39 + 1.40 : impact / dust = points des evenements
# d'animation, spark = etincelles de forge)
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint", "ember",
            "blacksmoke", "steam", "cartsmoke", "spark", "impact", "dust")
# evenements d'animation du contrat 1.40 (champ "anims" du descripteur) ; impact / dust nomment un point fx_
EVENTS = ("creak", "release", "twang", "whoosh", "impact", "dust", "wheel", "chain")
# os animes du contrat : (prefixe, exige des cubes glow*)
ANIM = {"float_": False, "spin_": False, "pulse_": True, "sway_": False, "wave_": False, "wavez_": False,
        "flicker_": True, "bob_": False}

# ---------------------------------------------------------------- palette (relevee sur siege.png, cases 5, 6)
_B = dict(
    wood="9a6232", wood_l="c08248", wood_d="4e3018",           # echelle, poutres secondaires
    gwood="7e6a58", gwood_l="a08a74", gwood_d="463a30",        # planches grises delavees (rapiecages)
    twood="b46e2e", twood_l="e0964c", twood_d="5e3414",        # charpente des tours (orangee, comme la planche)
    lwood="cc8e48", lwood_l="f0b46e", lwood_d="7c4c20",        # echelles (bois clair, comme les cases 5 et 6)
    plank="a8662c", plank_l="d08c48", plank_d="4e2a10",        # bardage de planches
    dplank="5a3a20", dplank_l="74502e", dplank_d="2e1c0e",     # planches dans l'ombre (interieur, planchers)
    void="221812", void_l="2e2018", void_d="140e0a",           # fond sombre des roues, embrasures
    tip="cc9e66", tip_l="ecc890", tip_d="94693c",               # bois taille a vif (pointes)
    tipg="d8ccbc", tipg_l="f4ece0", tipg_d="9c8e7c",           # pointes blanchies (obstacle)
    split="e2c08a", split_l="f6e2b4", split_d="9a7244",        # bois eclate (cassures)
    rope="c89c4a", rope_l="ecc874", rope_d="7c5a22",
    iron="626060", iron_l="9a9894", iron_d="363434",
    steel="a8a49c", steel_l="d4d0c8", steel_d="5e5a54",        # cerclage du bouclier
    stone="8c8884", stone_l="b6b2ac", stone_d="5a5652", mortar="363230",
    moss="5e7a26", moss_l="86a034", moss_d="34481a",
    dwood="463224", dwood_l="5e4632", dwood_d="261a12",          # planches de fond (jours dans l'ombre)
    grass="a4ae2e", grass_l="d4da56", grass_d="56661a",
    soil="5c4026", soil_l="7c5836", soil_d="342214",
    shield="9c2218", shield_l="c43a28", shield_d="5c120c",
    gold="d0a23e", gold_l="f2d06c", gold_d="8a6220",
    bone="e8e0d0", bone_l="fff8ec", bone_d="a89e8c",
    mush="e6dac2", mush_l="fcf4e2", mush_d="a8987c",
)
BASE = {k: rgb(c) for k, c in _B.items()}

# tissus : (teinte de base, embleme) par couleur ; embleme creme, or fonce sur beige et blanc
_CLOTH = {"rouge": ("7a1c1c", "e6d8b4"), "bleu": ("22345e", "e6d8b4"), "vert": ("4b5a2c", "e6d8b4"),
          "beige": ("b9a37b", "7c5a1a"), "noir": ("232020", "e6d8b4"), "blanc": ("d2c9b2", "7c5a1a")}


def palette(color):
    V = dict(BASE)
    c, e = (rgb(x) for x in _CLOTH[color])
    if color == "noir":
        V.update(cloth=c, cloth_l=mix(c, (120, 112, 104), 0.35), cloth_d=shade(c, 0.55))
    elif color in ("beige", "blanc"):
        V.update(cloth=c, cloth_l=mix(c, (255, 250, 236), 0.4), cloth_d=shade(c, 0.66))
    else:
        V.update(cloth=c, cloth_l=mix(c, (255, 236, 210), 0.22), cloth_d=shade(c, 0.58))
    light = color not in ("beige", "blanc")
    V.update(emb=e, emb_l=mix(e, (255, 255, 240), 0.4) if light else mix(e, (220, 170, 60), 0.35),
             emb_d=shade(e, 0.72))
    return V


PAL = {c: palette(c) for c in COLORS}


# ---------------------------------------------------------------- peintre a alpha (0 / 255 seulement)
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
        base = b if (a // 3) % 2 else mix(b, l, 0.2)
        if rng.random() < 0.15:
            base = mix(b, d, 0.22)
        for t in range(L):
            k = 1.0 + 0.08 * math.sin(t * 0.27 + ph)
            c = shade(base, k)
            if a % 5 == 4 and (t + int(ph * 3)) % 13 < 9:
                c = mix(c, d, 0.7)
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
            p.put(ii, jj, mix(l, b, 0.3))
    if mud:
        _spots(p, (V["soil"], V["soil_d"]), int(p.w * p.h / 300 * mud), (1, 2), bottom=True)
    if moss:
        _spots(p, (V["moss"], V["moss_l"], V["moss_d"]), int(p.w * p.h / 400 * moss), (1, 2))


def p_wood(key, vertical, mud=0.6, moss=0.3):
    def paint(p, V):
        _grain(p, V, key, vertical, mud=mud, moss=moss)
    return paint


def p_plank(vertical):
    """Planche de la tour : fibres en long, joints sombres tous les 8 px, clous, fentes."""
    def paint(p, V):
        _grain(p, V, "plank", vertical, knots=2, mud=0.2, moss=0.2)
        rng = p.rng
        for a in range(0, p.w if vertical else p.h, 8):
            for t in range(p.h if vertical else p.w):
                i, j = (a, t) if vertical else (t, a)
                p.put(i, j, V["plank_d"])
        for _ in range(6):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            p.put(i, j, V["iron_d"])
    return paint


def p_tip(key, dark=0.0):
    """Bois taille a vif (bout du fut sous la pointe, image etiree) : clair, fibres en long, arete claire en haut, coups de
    lame plus sombres."""
    def paint(p, V):
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = mix(l, b, 0.35 + 0.5 * j / max(1, h - 1))
                if dark:
                    c = mix(b, d, dark)
                if i % 3 == 2:
                    c = mix(c, d, 0.22)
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
    """Bois eclate (echardes, cassure) : fibres claires en long, fentes sombres, bord superieur dechiquete."""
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
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            c = V["wood_l"] if int(r * 1.3) % 2 else mix(V["wood"], V["wood_l"], 0.5)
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


def p_steel(p, V):
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 6, 0.35, 0.3)
    _spots(p, (V["steel_d"], mix(V["steel"], V["soil"], 0.5)), p.w * p.h // 200, (1, 1))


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


def p_stone(p, V):
    p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
    _spots(p, (V["moss"], V["moss_l"]), p.w * p.h // 400, (1, 2))


def p_block(moss=0):
    """Pierre taillee biseautee (image etiree) : arete claire en haut / a gauche, sombre en bas / a droite, fissures,
    mousse au sommet (moss=1)."""
    def paint(p, V):
        w, h = p.w, p.h
        p.cells(V["stone"], V["stone_l"], V["stone_d"], 2, 2, 8, 0.1, 0.1)
        rng = p.rng
        for i in range(w):
            p.put(i, 0, mix(V["stone_l"], (255, 255, 255), 0.12))
            p.put(i, h - 1, V["mortar"])
            p.put(i, h - 2, mix(p.get(i, h - 2), V["stone_d"], 0.5))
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
        c = V["bone"] if k % 2 else V["mush_l"]
        for di, dj in ((0, -1), (-1, 0), (1, 0), (0, 0)):
            p.put(x + di, top + dj, c if (di, dj) != (0, 0) else V["gold_l"])


def p_patch(kind):
    """Plaque de sol irreguliere (vue de dessus, posee a plat) : contour dechiquete, jamais carre ; kind 0 mousse,
    1 terre et cailloux, 2 boue rougeatre."""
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
            cols = (mix(V["soil"], V["shield_d"], 0.25), V["soil_d"], V["soil"], V["moss_d"])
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


def _swords(p, V, cx, cy, s):
    """Embleme : deux epees croisees, pointes en haut (lames de 2 px, gardes, poignees, pommeaux)."""
    def dot(i, j, c):
        if 0 <= i < p.w and 0 <= j < p.h and p.alpha(i, j):
            p.put(i, j, c)
    for sg in (-1, 1):
        x0, y0 = cx - sg * s, cy - s              # pointe
        x1, y1 = cx + sg * s * 0.62, cy + s * 0.62  # garde
        n = int(2.2 * s) + 2
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            dot(int(round(x)), int(round(y)), V["emb_l"] if t < 0.5 else V["emb"])
            dot(int(round(x)) + sg, int(round(y)), V["emb"])
            dot(int(round(x)), int(round(y)) + 1, V["emb_d"])
        gx, gy = int(round(x1)), int(round(y1))
        for d in range(-2, 3):                     # garde perpendiculaire
            dot(gx + d, gy - sg * d, V["emb"])
        for d in range(1, 3):                      # poignee + pommeau
            dot(gx + sg * d, gy + d, V["emb_d"])
        dot(gx + sg * 3, gy + 3, V["emb_l"])
        dot(gx + sg * 3 + sg, gy + 3, V["emb"])


def _ragged(p, V, rng, teeth=(4, 11), keep=0.5, top=0):
    """Toile de la couleur : plis verticaux ombres, ourlet sombre en haut, bas dechire en dents (alpha 0)."""
    w, h = p.w, p.h
    bottom = []
    i = 0
    while i < w:
        cw = rng.randint(1, 3)
        L = h - 1 - (rng.randint(0, 2) if rng.random() < keep else rng.randint(*teeth))
        for d in range(cw):
            bottom.append(L - (1 if d == cw - 1 and rng.random() < 0.5 else 0))
        i += cw
    for i in range(w):
        for j in range(top, bottom[i] + 1):
            f = 0.5 + 0.5 * math.sin(i * 0.62 + 0.8)
            c = mix(V["cloth_d"], V["cloth_l"], 0.2 + 0.55 * f)
            if f < 0.15:
                c = mix(V["cloth"], V["cloth_d"], 0.5)
            if j <= top + 1:
                c = mix(V["cloth"], V["cloth_d"], 0.6)
            if i in (0, w - 1):
                c = mix(c, V["cloth_d"], 0.45)
            if j >= bottom[i] - 1:
                c = mix(c, V["cloth_d"], 0.5)
            if j > h * 0.62:
                c = mix(c, V["soil_d"], 0.18 * (j - h * 0.62) / (h * 0.38))
            p.put(i, j, p.jit(c, 4))
    return bottom


def _holes(p, V, rng, n, j0, j1, big=1):
    w = p.w
    for _ in range(n):
        ci, cj = rng.randrange(2, w - 2), rng.randrange(j0, max(j0 + 1, j1))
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


def p_banner(kind):
    """Banniere de la couleur (case 6) : ourlet sombre, plis, embleme d'epees croisees, bas dechire, accrocs."""
    def paint(p, V):
        p.clear_all()
        rng = random.Random(31 + kind)
        _ragged(p, V, rng, teeth=(4, 12), keep=0.4)
        _swords(p, V, (p.w - 1) / 2, int(p.h * 0.36), 0.3 * p.w)
        _holes(p, V, rng, 2, int(p.h * 0.6), p.h - 8)
    return paint


def p_banner_gold(kind):
    """Banniere de la grande tour (case 6) : comme p_banner, plus un galon d'or sous l'embleme (bande festonnee)."""
    def paint(p, V):
        p.clear_all()
        rng = random.Random(41 + kind)
        _ragged(p, V, rng, teeth=(5, 14), keep=0.35)
        _swords(p, V, (p.w - 1) / 2, int(p.h * 0.3), 0.3 * p.w)
        j0 = int(p.h * 0.6)
        for i in range(p.w):
            for dj in range(3):
                j = j0 + dj + (1 if (i // 3) % 2 and dj == 2 else 0)
                if p.alpha(i, j):
                    p.put(i, j, V["gold_l"] if dj == 0 else (V["gold"] if dj == 1 else V["gold_d"]))
        _holes(p, V, rng, 1, int(p.h * 0.7), p.h - 9, big=0)
    return paint


def p_cladding(key, vertical, nails=True, wear=0.25):
    """Bardage de planches (cases 5, 6) : planches de 5-6 px (largeurs qui se repetent tous les 64 px), fibres en
    long, joint sombre d'un cote et arete claire de l'autre, teinte propre a chaque planche, noeuds, CLOUS (tete
    sombre + reflet) tous les 32 px, quelques fentes et taches grises de bois delave."""
    widths = (5, 6, 5, 5, 6, 5, 6, 5, 5, 6, 5, 5)
    def paint(p, V):
        rng = p.rng
        b, l, d = V[key], V[key + "_l"], V[key + "_d"]
        n_lines = p.w if vertical else p.h
        L = p.h if vertical else p.w
        a = 0
        k = 0
        while a < n_lines:
            w = widths[k % len(widths)]
            tone = rng.uniform(-0.12, 0.1)
            base = shade(b, 1.0 + tone) if tone > -0.1 else mix(b, V["gwood"], 0.45)
            ph = rng.uniform(0, 6.28)
            for q in range(w):
                for t in range(L):
                    c = shade(base, 1.0 + 0.06 * math.sin(t * 0.31 + ph + q))
                    if (q + int(ph * 5) + t // 7) % 4 == 0 and rng.random() < 0.5:
                        c = mix(c, d, 0.25)
                    if q == 0:
                        c = mix(c, l, 0.35)
                    if q == w - 1:
                        c = mix(d, (10, 6, 2), 0.25)
                    elif q == w - 2:
                        c = mix(c, d, 0.25)
                    i, j = (a + q, t) if vertical else (t, a + q)
                    p.put(i, j, p.jit(c, 4))
            if nails:
                for t0 in (4, 36):
                    t = (t0 + (k % 2)) % L
                    ii = a + w // 2 - 1
                    i, j = (ii, t) if vertical else (t, ii)
                    p.put(i, j, V["iron_d"])
                    i2, j2 = (ii + 1, t) if vertical else (t, ii + 1)
                    p.put(i2, j2, V["iron"])
                    i3, j3 = (ii, t - 1) if vertical else (t - 1, ii)
                    p.put(i3, j3, V["iron_l"])
            if rng.random() < 0.35:                      # noeud
                t = rng.randrange(6, L - 6)
                ii = a + w // 2
                for dt in (-1, 0, 1):
                    i, j = (ii, t + dt) if vertical else (t + dt, ii)
                    p.put(i, j, d)
            if rng.random() < 0.3:                       # fente
                t = rng.randrange(0, L - 10)
                ii = a + rng.randrange(1, max(2, w - 2))
                for dt in range(rng.randint(4, 9)):
                    i, j = (ii, t + dt) if vertical else (t + dt, ii)
                    p.put(i, j, mix(d, (0, 0, 0), 0.3))
            a += w
            k += 1
        if wear:
            _spots(p, (V["soil"], V["soil_d"], V["gwood"]), int(p.w * p.h / 500 * wear), (1, 2))
    return paint


def p_bracket(p, V):
    """Equerre / platine de fer (image etiree) : biseau clair en haut a gauche, sombre en bas a droite, quatre rivets."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["iron"]
            if i == 0 or j == 0:
                c = V["iron_l"]
            if i == w - 1 or j == h - 1:
                c = V["iron_d"]
            p.put(i, j, p.jit(c, 6))
    for (i, j) in ((1, 1), (w - 3, 1), (1, h - 3), (w - 3, h - 3)):
        p.put(i, j, mix(V["iron_l"], (255, 255, 255), 0.35))
        p.put(i + 1, j + 1, V["iron_d"])
        p.put(i + 1, j, V["iron_l"])


def p_rim(p, V):
    """Jante de roue (image etiree sur un troncon) : haut = bois (interieur), bas = bandage de fer (exterieur) avec
    rivets ; v vers le bas = -y local = vers l'exterieur de la roue (comme batlib_b)."""
    wb, wl, wd = V["twood"], V["twood_l"], V["twood_d"]
    ib, il, idk = V["iron"], V["iron_l"], V["iron_d"]
    w, h = p.w, p.h
    hw = h - 2
    for i in range(w):
        for j in range(h):
            if j < hw:
                c = mix(wb, wl, 0.35) if j == 0 else (mix(wb, wd, 0.5) if j == hw - 1 else wb)
                if p.rng.random() < 0.15:
                    c = mix(c, wd, 0.4)
            else:
                c = mix(ib, il, 0.35) if j == hw else idk
            p.put(i, j, p.jit(c, 4))
    for i in range(1, w, 4):
        p.put(i, hw, mix(il, (255, 255, 255), 0.25))


def p_void(p, V):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(V["void"], 3))


def p_link(p, V):
    """Maillon de chaine (image etiree) : fer clair sur le pourtour, jour sombre au centre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["iron_l"] if (i == 0 or j == 0) else V["iron"]
            if 0 < i < w - 1 and 0 < j < h - 1:
                c = V["iron_d"]
            if i == w - 1 or j == h - 1:
                c = mix(V["iron_d"], V["iron"], 0.4)
            p.put(i, j, c)


def p_crate(p, V):
    """Face de caisse (image etiree) : cadre de bois clair, trois planches, clous aux coins."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["plank"] if (j // 5) % 2 == 0 else mix(V["plank"], V["plank_l"], 0.3)
            if j % 5 == 4:
                c = V["plank_d"]
            if i < 2 or i >= w - 2 or j < 2 or j >= h - 2:
                c = V["twood"] if (i + j) % 7 else V["twood_l"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["twood_d"]
            p.put(i, j, p.jit(c, 5))
    for (i, j) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
        p.put(i, j, V["iron_d"])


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
    "twood_v": (64, 64, p_wood("twood", True, mud=0.15, moss=0.05)),
    "twood_h": (64, 64, p_wood("twood", False, mud=0.15, moss=0.05)),
    "wood_v": (64, 64, p_wood("wood", True, mud=0.4, moss=0.1)), "wood_h": (64, 64, p_wood("wood", False, 0.4, 0.1)),
    "lwood_v": (64, 64, p_wood("lwood", True, mud=0.2, moss=0.0)),
    "lwood_h": (64, 64, p_wood("lwood", False, mud=0.2, moss=0.0)),
    "plank_v": (64, 64, p_cladding("plank", True)), "plank_h": (64, 64, p_cladding("plank", False)),
    "gplank_v": (64, 64, p_cladding("gwood", True, wear=0.6)),
    "dplank_v": (64, 64, p_cladding("dplank", True, nails=False, wear=0.1)),
    "dplank_h": (64, 64, p_cladding("dplank", False, nails=False, wear=0.1)),
    "rope": (64, 64, p_rope), "iron": (64, 64, p_iron), "soil": (64, 64, p_soil), "moss": (64, 64, p_moss),
    "tip": (8, 8, p_tip("tip")), "tip_ring": (8, 8, p_tip("tip", 0.55)), "split": (8, 16, p_split),
    "split_top": (8, 8, p_split_top), "wood_end": (8, 8, p_wood_end), "bracket": (8, 8, p_bracket),
    "rim": (8, 6, p_rim), "void": (4, 4, p_void), "link": (4, 4, p_link), "gold": (8, 8, p_gold),
    "cobble": (8, 8, p_cobble), "block": (16, 16, p_block(0)), "block_moss": (16, 16, p_block(1)),
    "crate": (16, 16, p_crate),
    "cut_grass": (16, 16, p_grass(False)), "cut_grass_tall": (16, 24, p_grass(True)),
    "cut_flowers": (12, 10, p_flowers), "cut_patch_moss": (32, 32, p_patch(0)), "cut_patch_dirt": (32, 32, p_patch(1)),
    "cut_banner_a": (24, 52, p_banner(0)), "cut_banner_b": (24, 56, p_banner_gold(1)),
}

# POINTES (1.40.1) : sprites ajoutes HORS de la disposition d'origine (bande du bas de l'atlas, EXTRA_Y) : les
# regions et les graines des materiaux existants ne bougent pas.
EXTRA_Y = 448
EXTRA = {
    "cut_tip4": (34, 64, p_facet("tip")), "cut_tip8": (18, 64, p_facet("tip", strokes=2)),
    "cut_tipg4": (34, 64, p_facet("tipg", bark=("gwood_d", "gwood"), fire=0.45)),
    "cut_tipg8": (18, 64, p_facet("tipg", bark=("gwood_d", "gwood"), fire=0.45, strokes=2)),
    "cut_head": (13, 28, p_head), "cut_feather": (14, 20, p_feather()),
    "socket": (8, 8, p_socket), "nock": (6, 6, p_nock), "lash": (8, 8, p_lash("rope")),
}
MATERIALS.update(EXTRA)
CUT = {k for k in MATERIALS if k.startswith("cut_")}
CLOTH = {"cut_banner_a", "cut_banner_b"}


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
        return os.path.join(ASSETS, "textures/entity/bataille_h_%s.png" % c)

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
    moving = False          # os mu par une animation declenchee (roue, passerelle, chaine) : voir Model.moving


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
        if getattr(b, "moving", False):
            return "anim"
        b = b.parent
    return None


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe H ; boites tournees, plans,
    os mus par des animations declenchees et leurs evenements."""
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
        self.anims = []             # [(nom, boucle, longueur, {os: {canal: [(t, (x, y, z), interp)]}}, evenements)]
        self._bone_uuid = {}

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def moving(self, name, parent=None, pivot=(0, 0, 0)):
        """Os mu par une animation declenchee, qui pivote sur `pivot` (moyeu d'une roue, charniere de la passerelle,
        attache d'une chaine) : ses boites ne masquent rien et ne sont jamais masquees (elles bougent)."""
        b = Bone(name, pivot, parent or self.root)
        b.moving = True
        return b

    def anim(self, name, loop, length, tracks, events=()):
        """Animation declenchee au format Blockbench : tracks = {os: {"rotation"|"position"|"scale": [(t, (x, y, z))
        ou (t, (x, y, z), interpolation)]}} (angles et positions en convention Blockbench : degres, pixels) ;
        events = [(t, type) ou (t, type, point_fx)] (champ "anims" du descripteur)."""
        assert loop in ("once", "hold", "loop")
        self.anims.append((name, loop, float(length), tracks, [tuple(e) for e in events]))

    def bones_by_name(self):
        out = {}

        def walk(b):
            out[b.name] = b
            for c in b.children:
                walk(c)
        walk(self.root)
        return out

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
            if b.rot is not None or b.anim:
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
            u = self._uuid()
            self._bone_uuid[bone.name] = u
            return {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": u, "export": True,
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
                "textures": [texture], "animations": self._animations_json()}

    def _animations_json(self):
        """Animations au format Blockbench (comme models/entity/galley.bbmodel) ; uuid de chaque animateur = celui de
        son os dans l'outliner (to_json vient de les attribuer)."""
        out = []
        for name, loop, length, tracks, _ev in self.anims:
            animators = {}
            for bone, chans in tracks.items():
                kfs = []
                for chan, keys in chans.items():
                    for k in keys:
                        t, v = k[0], k[1]
                        interp = k[2] if len(k) > 2 else "linear"
                        kfs.append({"channel": chan, "data_points": [{"x": _num(v[0]), "y": _num(v[1]), "z": _num(v[2])}],
                                    "uuid": self._uuid(), "time": round(float(t), 4), "color": -1,
                                    "interpolation": interp})
                animators[self._bone_uuid[bone]] = {"name": bone, "type": "bone", "keyframes": kfs}
            out.append({"uuid": self._uuid(), "name": name, "loop": loop, "override": False, "length": length,
                        "snapping": 20, "selected": False, "saved": True, "path": "", "anim_time_update": "",
                        "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators})
        return out


def _num(v):
    """Valeur d'image cle comme Blockbench l'ecrit (chaine, sans zeros inutiles)."""
    v = round(float(v), 4)
    if abs(v) < 1e-9:
        v = 0.0
    return ("%d" % v) if v == int(v) else ("%.4f" % v).rstrip("0")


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



NOGROW = ("rope", "iron", "steel", "gold", "tip", "tipg", "split")


def _nogrow(b):
    """Cordes, ferrures, pointes, echardes : jamais grossis par fix_holes (ils perdraient leur finesse)."""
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
    if os.environ.get("BH_QUICK"):          # mise au point : premiere variante seulement
        variants = variants[:1]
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


# ---------------------------------------------------------------- reperes, pieux, sol (repris du groupe E)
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


# ---------------------------------------------------------------- primitives du groupe H (tours de siege, echelle)
PLANK_W = (5, 6, 5, 5, 6, 5, 6, 5, 5, 6, 5, 5)        # largeurs des planches peintes de p_cladding (px, total 64)
PLANK_U = [sum(PLANK_W[:k]) for k in range(len(PLANK_W) + 1)]


def plank_face(k, L, mat="plank_v", v0=0):
    """Face explicite (mode "@") d'UNE planche : la k-ieme planche peinte de la tuile `mat` (joints aux bords, clous),
    sur la longueur L (blocs, 16 px par bloc, au plus 64 px)."""
    U, V, _w, _h = atlas().regions[mat]
    k %= len(PLANK_W)
    h = min(64 - v0, max(4, int(round(L * PPB))))
    return ((U + PLANK_U[k], V + v0, PLANK_W[k], h), "@")


def plank_wall(m, bone, name, face, y0, y1, h0, h1, n, th=0.085, mat="plank_v", inner="dplank_v", skip=(), seed=0,
               lat0=None, lat1=None, out_off=0.0):
    """Bardage d'une face de la tour : n planches jointives qui suivent le FRUIT de la tour (face a la distance h0
    du centre en y0, h1 en y1 ; les planches s'evasent en eventail pour couvrir la face trapezoidale). Une planche
    sur deux est decalee de 1/32 vers l'exterieur (relief, et jamais de faces coplanaires). Chaque planche montre une
    planche peinte entiere de la tuile (joints aux bords, clous). face : "+x", "-x", "+z", "-z". lat0 / lat1 :
    etendue laterale (fraction de la demi-largeur, -1..1) si la face n'est pas couverte en entier ; skip = planches
    absentes (embrasure, trappe). Rend la liste des boites."""
    out_v = {"+x": (1.0, 0, 0), "-x": (-1.0, 0, 0), "+z": (0, 0, 1.0), "-z": (0, 0, -1.0)}[face]
    out_v = np.array(out_v)
    up = np.array([0, 1.0, 0])
    lat = np.cross(up, out_v)
    k = (h1 - h0) / (y1 - y0)
    Nw = out_v - k * up
    Nw /= np.linalg.norm(Nw)
    a0, a1 = (-1.0 if lat0 is None else lat0), (1.0 if lat1 is None else lat1)
    rng = random.Random(zlib.crc32((m.name + name).encode()) + seed)
    boxes = []
    for i in range(n):
        if i in skip:
            continue
        sa = a0 + (a1 - a0) * (i + 0.5) / n
        A = out_v * (h0 + out_off) + up * y0 + lat * sa * h0
        B = out_v * (h1 + out_off) + up * y1 + lat * sa * h1
        d = B - A
        L = float(np.linalg.norm(d))
        yl = d / L
        zl = Nw - float(np.dot(Nw, yl)) * yl
        zl /= np.linalg.norm(zl)
        xl = np.cross(yl, zl)
        R = np.column_stack([xl, yl, zl])
        off = (P / 2) * (i % 2)
        w = (a1 - a0) * h0 / n + 0.025
        c = (A + B) / 2 + zl * (th / 2 + off)
        kk = rng.randrange(len(PLANK_W))
        faces = {"+z": plank_face(kk, L, mat, rng.randrange(0, max(1, 64 - int(L * PPB)))) if L * PPB < 64 else (mat, "tile"),
                 "-z": inner, "+x": mat, "-x": mat, "+y": "wood_end", "-y": "wood_end"}
        boxes.append(m.rbox(bone, "%s_%d" % (name, i), c, (w, L, th), faces, R))
    return boxes


def wall_point(face, y, h, s, off=0.0):
    """Point de la face `face` a la hauteur y, demi-largeur h (distance au centre), position laterale s (blocs, sur
    l'axe lateral de plank_wall), decale de off vers l'exterieur."""
    out_v = np.array({"+x": (1.0, 0, 0), "-x": (-1.0, 0, 0), "+z": (0, 0, 1.0), "-z": (0, 0, -1.0)}[face])
    up = np.array([0, 1.0, 0])
    lat = np.cross(up, out_v)
    return out_v * (h + off) + up * y + lat * s


def bracket(m, bone, name, c, s, R=None):
    """Platine / equerre de fer a rivets (image etiree sur toutes les faces)."""
    if R is None:
        return m.cbox(bone, name, c, s, "bracket")
    return m.rbox(bone, name, c, s, "bracket", R)


def wheel(m, bone, name, c, r, th=3.5 * P, rim=3.0 * P, hub=0.21, spokes=8, R=None, mat="twood_v", cap_mat="iron",
          phase=0.0, n_rim=12, spoke_w=1.75 * P, spoke_d=None, backing=True, hub_in=0.0):
    """Roue d'engin a RAYONS (copie de batlib_b.wheel) dans le plan x-y local (face +z), centre c, rayon r (milieu de
    la jante) : jante de n_rim troncons (epaisseurs alternees), bois a l'interieur et BANDAGE DE FER a l'exterieur,
    rayons qui partent du moyeu sans se toucher (os detail_<nom>), moyeu octogonal (deux carres) et chapeau d'essieu
    en fer ; backing = fond sombre dans le plan median (les jours entre les rayons restent sombres et ne laissent pas
    voir le bati en fentes). R = orientation de toute la roue (ry(90) : roue du flanc droit, chapeau vers +x).
    `bone` doit pivoter sur le moyeu (Model.moving(..., pivot=c)) pour que l'animation fasse tourner la roue."""
    c = np.asarray(c, float)
    if spoke_d is None:         # rayons plus epais que la jante : vue de chant, aucun jour entre jante et moyeu
        spoke_d = th + 1.25 * P
    R0 = (np.eye(3) if R is None else np.asarray(R, float)) @ _rz(phase)
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    out = []
    rim_mats = {"all": "rim", "-y": "iron", "+y": "twood_h", "+x": "wood_end", "-x": "wood_end"}
    for i in range(n_rim):
        a = math.radians(i * da)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + (0.5, -0.25, -1.0)[i % 3] * P if n_rim % 3 == 0 else (th if i % 2 == 0 else th - 1 * P)
        out.append(m.rbox(bone, "%s_jante%d" % (name, i), cc, (seg, rim, t), rim_mats, R0 @ _rz(i * da + 90.0)))
    sb = Bone("detail_%s" % name, tuple(c), bone)
    hub = max(hub, 0.19)
    hh = hub * 0.8
    r0 = max(hh - 0.022, spoke_w / 2 / math.tan(math.pi / spokes) + 0.002)
    r1 = r
    L = r1 - r0
    for i in range(spokes):
        ang = i * 360.0 / spokes + 360.0 / spokes / 2
        a = math.radians(ang)
        rm = (r0 + r1) / 2
        cc = c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        out.append(m.rbox(sb, "%s_rayon%d" % (name, i), cc, (L, spoke_w, spoke_d), {"all": mat, "+x": "wood_end",
                                                                                     "-x": "wood_end"}, R0 @ _rz(ang)))
    sa = [((i + 0.5) * 360.0 / spokes) % 45.0 for i in range(spokes)]
    phi = max((k * 2.5 for k in range(18)), key=lambda f: min(min(abs(f - a), 45.0 - abs(f - a)) for a in sa))
    hm = {"all": "twood_v", "+z": "wood_end", "-z": "wood_end"}
    out.append(m.rbox(bone, "%s_moyeu" % name, c, (hub * 1.6, hub * 1.6, th + 2.25 * P), hm, R0 @ _rz(phi + 45.0)))
    out.append(m.rbox(bone, "%s_moyeu2" % name, c, (hub * 1.6, hub * 1.6, th), hm, R0 @ _rz(phi)))
    if hub_in:          # fusee du moyeu qui rentre dans le bati (aucun jour entre la roue et le longeron)
        out.append(m.rbox(bone, "%s_fusee" % name, c - R0 @ np.array([0, 0, th / 2 + hub_in / 2 - 0.02]),
                          (hub * 1.6 - 0.04, hub * 1.6 - 0.04, hub_in + 0.04), hm, R0 @ _rz(phi + 45.0)))
    out.append(m.rbox(bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.0625 * P]),
                      (hub * 0.75, hub * 0.75, 1.375 * P), cap_mat, R0 @ _rz(phi)))
    if backing:
        hb = (r - rim / 2) / math.cos(math.radians(180.0 / n_rim)) + 0.01
        assert hb * math.sqrt(2) < r + rim / 2 - 0.01, "fond de roue trop grand"
        out.append(m.rbox(bone, "%s_fond" % name, c + R0 @ np.array([0, 0, -0.025 * P]), (2 * hb, 2 * hb, 0.55 * P),
                          "void", R0 @ _rz(phi + 11.25)))
    return out


def ladder(m, bone, name, foot, top, lat, width=0.62, rail=0.11, rail_d=0.09, rung=0.065, step=0.34, first=0.3,
           wood="twood", lash_every=0, hooks=False, feet=False, missing=(), extra=0.0, lash_from=0):
    """Echelle de siege du point `foot` (milieu du pied) au point `top` (milieu du sommet) ; lat = direction des
    barreaux (horizontale). Montants de section rail x rail_d, barreaux ronds-carres encastres dans les montants (aucune
    face commune), ligature de corde tous les lash_every barreaux, crochets de fer au sommet (hooks) et sabots ferres
    au pied (feet) pour l'echelle militaire. Rend (repere R, longueur L, liste des boites)."""
    foot, top = np.array(foot, float), np.array(top, float)
    d = top - foot
    L = float(np.linalg.norm(d))
    yl = d / L
    xl = np.array(lat, float)
    xl = xl - float(np.dot(xl, yl)) * yl
    xl /= np.linalg.norm(xl)
    zl = np.cross(xl, yl)
    R = np.column_stack([xl, yl, zl])
    out = []
    rv = {"all": wood + "_v", "+y": "wood_end", "-y": "wood_end"}
    for k, sx in enumerate((-1, 1)):
        c = foot + yl * (L + extra) / 2 + xl * sx * width / 2
        out.append(m.rbox(bone, "%s_montant%d" % (name, k), c, (rail, L + extra, rail_d), rv, R))
    rh = {"all": wood + "_h", "+x": "wood_end", "-x": "wood_end"}
    n = int((L - first - 0.15) / step) + 1
    for j in range(n):
        if j in missing:
            continue
        t = first + j * step
        c = foot + yl * t
        out.append(m.rbox(bone, "%s_barreau%d" % (name, j), c, (width - rail + 0.05, rung, rung), rh, R))
        if lash_every and j >= lash_from and (j - lash_from) % lash_every == 0:
            for k, sx in enumerate((-1, 1)):
                cc = foot + yl * t + xl * sx * width / 2
                out.append(m.rbox(bone, "%s_ligature%d_%d" % (name, j, k), cc, (rail + 0.04, 0.1, rail_d + 0.04),
                                  "rope", R))
    if hooks:
        for k, sx in enumerate((-1, 1)):
            base = foot + yl * (L + extra) + xl * sx * width / 2
            # crochet en trois pieces qui se chevauchent largement (gueule ouverte de 0.2 vers le mur)
            out.append(m.rbox(bone, "%s_crochet%d_a" % (name, k), base + yl * 0.09, (0.08, 0.22, 0.06), "iron", R))
            out.append(m.rbox(bone, "%s_crochet%d_b" % (name, k), base + yl * 0.2 - zl * 0.13,
                              (0.045, 0.06, 0.32), "iron", R))
            out.append(m.rbox(bone, "%s_crochet%d_c" % (name, k), base + yl * 0.11 - zl * 0.26,
                              (0.08, 0.2, 0.06), "iron", R))
            out.append(m.rbox(bone, "%s_frette%d" % (name, k), base - yl * 0.12, (rail + 0.04, 0.08, rail_d + 0.04),
                              "iron", R))
    if feet:
        for k, sx in enumerate((-1, 1)):
            base = foot + xl * sx * width / 2
            out.append(m.rbox(bone, "%s_sabot%d" % (name, k), base + yl * 0.09, (rail + 0.04, 0.12, rail_d + 0.04),
                              "iron", R))
    return R, L, out


def chain(m, bone, name, a, b, link=0.13, w=0.075, t=0.035, roll=0.0):
    """Chaine droite de a a b : maillons alternes (tournes de 90 degres autour de l'axe), chevauchement de 1/4 ; les
    bouts de maillons voisins restent a plus de 1/64 l'un de l'autre."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    pitch = link * 0.75
    n = max(1, int(round((L - link) / pitch)) + 1)
    pitch = (L - link) / max(1, n - 1) if n > 1 else 0.0
    R0 = axis_frame(d, roll=roll)
    out = []
    for k in range(n):
        c = a + d / L * (link / 2 + k * pitch)
        R = R0 @ (_ry(90.0) if k % 2 else np.eye(3))
        out.append(m.rbox(bone, "%s_%d" % (name, k), c, (w, link, t), "link", R))
    return out


def tuft_ring(m, bone, name, pts, rng, h=(0.22, 0.42)):
    for k, (x, z) in enumerate(pts):
        tuft(m, bone, "%s_%d" % (name, k), (x, 0.0, z), rng.uniform(*h), 0.42, rng, tall=rng.random() < 0.6)


# ---------------------------------------------------------------- animations : echantillonnage (tools/preview.py)
import preview as PV  # noqa: E402  (semantique de reference des animations : sample_channel, bone_pose, build_mesh)


def rx_bb(a_model):
    """Angle Blockbench (canal rotation x) d'une rotation de a degres autour de +x du repere de la decoration."""
    return -float(a_model)


def pose_point(model, times, bone, p):
    """Point p (repere de la decoration, pose de repos) porte par l'os `bone`, dans la pose des animations `times`
    ({nom: t}) : meme transformation que preview.build_mesh (os de l'interieur vers la racine)."""
    pose = PV.bone_pose(model, times)
    chain_ = []

    def find(g, ch):
        ch = [g] + ch
        if g["name"] == bone:
            chain_.extend(ch)
            return True
        return any(find(c, ch) for c in g["children"] if isinstance(c, dict))
    for g in model["outliner"]:
        if find(g, []):
            break
    q = np.array([-p[0] * 16, p[1] * 16, -p[2] * 16], float)
    for g in chain_:
        o = np.array(g["origin"], float)
        r_add, p_add, sc = pose.get(g["name"], (np.zeros(3), np.zeros(3), np.ones(3)))
        Rm = PV.rot_zyx(np.array(g.get("rotation", [0, 0, 0]), float) + r_add)
        q = Rm @ ((q - o) * sc) + o + p_add
    return np.array([-q[0] / 16, q[1] / 16, -q[2] / 16])


def bone_pivot(model, bone):
    """Pivot (origine) de l'os `bone` du .bbmodel, dans le repere de la decoration."""
    def find(g):
        if g["name"] == bone:
            return g
        for c in g["children"]:
            if isinstance(c, dict):
                r_ = find(c)
                if r_ is not None:
                    return r_
        return None
    for g in model["outliner"]:
        f = find(g)
        if f is not None:
            o = f["origin"]
            return np.array([-o[0] / 16, o[1] / 16, -o[2] / 16])
    raise KeyError(bone)


def check_pivots(prefix, n, loop_len=None, radius=0.5):
    """Verification d'animation : les os <prefix>0..n-1 (roues) tournent sur leur pivot (point fixe) et, pour une
    boucle de longueur loop_len, la pose finale egale la pose de depart (un point a `radius` du pivot)."""
    def fn(model, name, t):
        for k in range(n):
            b = "%s%d" % (prefix, k)
            c = bone_pivot(model, b)
            q = pose_point(model, {name: t}, b, c)
            if np.linalg.norm(q - c) > 1e-3:
                return "pivot de %s deplace de %.3f" % (b, np.linalg.norm(q - c))
            if loop_len and abs(t) < 1e-9:
                pt = c + np.array([0, radius, 0])
                a = pose_point(model, {name: 0.0}, b, pt)
                e = pose_point(model, {name: loop_len}, b, pt)
                if np.linalg.norm(a - e) > 1e-3:
                    return "boucle discontinue (%s)" % b
        return None
    return fn


def posed_quads(model, times, hide_detail=False):
    """Quads du rasteriseur dans la pose des animations `times` (preview.build_mesh), normales des PLANS remises dans
    le sens de quads() (appariement sur la pose de repos)."""
    rest = PV.build_mesh(model, {})
    posed = PV.build_mesh(model, times)
    want = {}
    for c, _uv, _g, _t in quads(model):
        n = np.cross(c[1] - c[0], c[3] - c[0])
        want[tuple(np.round(np.mean(c, 0), 3))] = n
    out = []
    for (cr, _u, _g, _t), (cp, uv, glow, ti) in zip(rest, posed):
        cr, cp = np.array(cr), np.array(cp)
        key = tuple(np.round(cr.mean(0), 3))
        w = want.get(key)
        if w is not None and float(np.dot(np.cross(cr[1] - cr[0], cr[3] - cr[0]), w)) < 0:
            cp = cp[[0, 3, 2, 1]]
            uv = [uv[0], uv[3], uv[2], uv[1]]
        out.append((cp, uv, glow, ti))
    return out


def anim_samples(model, name, step=0.05):
    for a in model["animations"]:
        if a["name"] == name:
            n = int(round(a["length"] / step))
            return [round(k * a["length"] / n, 4) for k in range(n + 1)]
    raise KeyError(name)


def anim_contract(model, m, events_fx=True):
    """Contrat des animations : noms d'os existants et mus (Model.moving), au moins deux images cles par canal,
    temps dans [0, longueur], evenements de type connu, dans [0, longueur], points fx_ des impact / dust existants."""
    probs = []
    bones = m.bones_by_name()
    names = {b for b in bones}
    for name, loop, length, tracks, events in m.anims:
        for bone, chans in tracks.items():
            if bone not in names:
                probs.append("anim %s : os absent %s" % (name, bone))
                continue
            if not getattr(bones[bone], "moving", False):
                probs.append("anim %s : os %s non declare mobile" % (name, bone))
            for chan, keys in chans.items():
                if chan not in ("rotation", "position", "scale") or len(keys) < 2:
                    probs.append("anim %s : canal %s/%s invalide" % (name, bone, chan))
                if any(k[0] < -1e-9 or k[0] > length + 1e-9 for k in keys):
                    probs.append("anim %s : image cle hors de [0, %.2f] (%s)" % (name, length, bone))
        for e in events:
            if e[1] not in EVENTS or not (0 <= e[0] <= length + 1e-9):
                probs.append("anim %s : evenement invalide %s" % (name, e))
            if e[1] in ("impact", "dust"):
                if len(e) < 3 or e[2] not in names or not e[2].startswith("fx_"):
                    probs.append("anim %s : point d'evenement absent %s" % (name, e))
    return probs


def anim_check(model, m, checks=(), step=0.05, verbose=True):
    """Verification des animations par echantillonnage des images cles (preview.bone_pose / build_mesh, toutes les
    `step` s) : rien ne passe sous le sol (y >= -1/64), contrat (anim_contract), puis les verifications propres a la
    decoration : checks = [fonction(model, nom, t) -> message ou None] appelees a chaque instant de chaque animation.
    Rend la liste des problemes (chacun compte comme un defaut de l'audit)."""
    probs = anim_contract(model, m)
    for a in model["animations"]:
        name = a["name"]
        worst = 1e9
        for t in anim_samples(model, name, step):
            q = PV.build_mesh(model, {name: t})
            y = min(min(c[1] for c in cs) for cs, _u, _g, _t in q)
            worst = min(worst, y)
            for fn in checks:
                msg = fn(model, name, t)
                if msg:
                    probs.append("%s t=%.2f : %s" % (name, t, msg))
        if worst < -MIN_GAP:
            probs.append("%s : passe sous le sol (y=%.3f)" % (name, worst))
        if verbose:
            print("  ANIM %s : %s, %.2f s, %d images cles, y min %.3f" % (
                name, a["loop"], a["length"], sum(len(x["keyframes"]) for x in a["animators"].values()), worst))
    if verbose:
        print("  ANIM verification : %d probleme(s)%s" % (len(probs), (" : " + "; ".join(probs[:6])) if probs else ""))
    return probs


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


def _cam_at(target, yaw, pitch, dist, fov=30.0):
    a, e = math.radians(yaw), math.radians(pitch)
    t = np.array(target, float)
    eye = t + dist * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(t), fov=fov)


def board(model, name, variant, yaw=-28.0, pitch=24.0, label="", zoom=0.8, frames=()):
    """<scratchpad>/out140/<nom>_cmp.png : la case de reference a cote du rendu 3/4 (cadrage de la case) ; pour un
    objet a variantes, les 6 couleurs ; sinon d'autres vues. frames = [(animation, [t...], camera dict ou None)] :
    une rangee d'images par animation (pose echantillonnee par preview.build_mesh)."""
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
    sside = max((hi[2] - lo[2]) * H / W, hi[1] - lo[1]) / 1.5 * 1.08
    stop = max((hi[0] - lo[0]) * H / W, hi[2] - lo[2]) / 1.5 * 1.08
    R = A.arr["rouge"]
    row1 = [("reference (case %d)" % REF_CELL[name], ref), ("rendu 3/4 (rouge)", render(model, R, W, H, **cm)),
            ("profil droit ortho (+x)", render(model, R, W, H, eye=(c[0] + 40, c[1], c[2]), target=tuple(c), ortho=sside))]
    if variant:
        row2 = [(col, render(model, A.arr[col], W, H, **cm)) for col in ("bleu", "vert", "beige")]
        row3 = [(col, render(model, A.arr[col], W, H, **cm)) for col in ("noir", "blanc")]
        row3.append(("face avant ortho (+z, rouge)", render(model, R, W, H, eye=(c[0], c[1], c[2] + 40), target=tuple(c),
                                                       ortho=sfront)))
        rows = [row1, row2, row3]
        rows.append([("3/4 avant gauche", render(model, R, W, H, **zcam(model, -35, 20, zoom))),
                     ("3/4 dos", render(model, R, W, H, **zcam(model, 150, 22, zoom))),
                     ("dessus", render(model, R, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=stop))])
    else:
        row2 = [("3/4 avant", render(model, R, W, H, **zcam(model, -30, 22, zoom))),
                ("3/4 dos", render(model, R, W, H, **zcam(model, 150, 22, zoom))),
                ("face avant ortho", render(model, R, W, H, eye=(c[0], c[1], c[2] + 40), target=tuple(c), ortho=sfront))]
        rows = [row1, row2]
    for anim, times, fcam in frames:
        row = []
        for t in times:
            q = posed_quads(model, {anim: t})
            camd = fcam or cm
            im = DL.render(q, np.asarray(R).astype(float), W, H, **camd, bg=(26, 24, 22))
            row.append(("%s  t = %.2f s" % (anim, t), im))
        for k in range(0, len(row), 3):
            rows.append(row[k:k + 3])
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
           verbose=False, label="", max_cubes=400, zoom=0.8, checks=(), frames=()):
    """resolve + fix_rot + fix_holes, export (.bbmodel + copie blockbench/), atlas (6 couleurs), descripteur(s) (avec
    "anims" : longueur et evenements de chaque animation), icone(s), audit, verification des animations, planche.
    variant : 6 descripteurs / icones bataille_<cle>_<couleur>, sinon un seul."""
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
    anims = {}
    for name, loop, length, _tracks, events in m.anims:
        anims[name] = {"length": round(length, 3),
                       "events": [[round(float(e[0]), 3)] + [str(x) for x in e[1:]] for e in sorted(events, key=lambda e: e[0])]}
    if write:
        for col in (COLORS if variant else ("rouge",)):
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/bataille_h_%s.png" % col,
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if variant:
                data["variant"] = col
            if m.ladders:
                data["ladders"] = [[round(float(x), 3) for x in b] for b in m.ladders]
            if anims:
                data["anims"] = anims
            key = "%s_%s" % (m.name, col) if variant else m.name
            p = os.path.join(ASSETS, "bataille/%s.json" % key)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[col], os.path.join(ASSETS, "textures/item/%s.png" % key), iy, ip)
    print("%s: %d cubes, etendue %s, %d colliders, %d echelles, light %d, animations %s" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], len(m.colliders), len(m.ladders), light,
        {k: v["length"] for k, v in anims.items()}))
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes, colors=COLORS if variant else ("rouge",))
    aprobs = anim_check(model, m, checks) if m.anims else []
    rep["anim"] = aprobs
    rep["defects"] += len(aprobs)
    print("  TOTAL %s : %d defaut(s) (audit + animations)" % (m.name, rep["defects"]))
    board(model, m.name, variant, yaw=yaw, pitch=pitch, zoom=zoom, frames=frames,
          label=label or ("audit: %d defaut(s), %d cubes (max %d), animations: %s" % (
              rep["defects"], rep["cubes"], max_cubes, ", ".join("%s %.1fs" % (k, v["length"]) for k, v in anims.items()) or "-")))
    return model, rep


GENERATORS = ("tour_roulante", "tour_mobile", "echelle_militaire")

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
    print("GROUPE H (bataille, serie 2) : DEFAUTS TOTAUX = %d" % total)
