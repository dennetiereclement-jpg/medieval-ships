"""Bibliotheque du GROUPE C des decorations « Champ de bataille » (1.39.0) : pierre, ruines, ravitaillement, armes.

    bataille_ruine_batiment, bataille_entree_ruine (V), bataille_mur_effondre, bataille_stock_ravitaillement (V),
    bataille_ratelier_armes (V), bataille_tas_gravats (element modulaire)
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_c.py all)

Copie adaptee de tools/jungle/junglelib_b.py (meme resolveur, memes pierres biseautees, meme audit), avec le
fix_rot de tools/jungle/junglelib_c.py (boites tournees) et les 6 COULEURS DE TISSU du brief 1.39 :

    import batlib_c as bc
    m = bc.Model("bataille_mur_effondre")        # os racine, os "detail" (masque au loin), atlas du groupe
    m.box(m.root, "bloc", x0, y0, z0, x1, y1, z1, "rock")          # boite alignee, coordonnees en BLOCS
    m.plane(bone, "cut_lierre", lo, hi, "+z", ("ivy_0", "crop"))    # PLAN : epaisseur 0, UNE face, decoupe alpha
    m.set_group("lance_0") ; ... ; m.group_rot["lance_0"] = [(R, pivot)]   # piece construite droite puis tournee
    wb = m.bone("wave_0", pivot=(x, y_haut, z)) ; bc.banner(m, wb, ...)    # banniere qui ondule (bas dechire)
    m.collide((x0, y0, z0, x1, y1, z1))
    bc.finish(m, light=0, variants=True)        # resolve + fix_rot + fix_holes + export + descripteurs + icones
                                                # + audit des 6 atlas + planche <scratchpad>/out139/bataille_<cle>_cmp.png

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face.

ATLAS DU GROUPE : textures/entity/bataille_c_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seules les zones de TISSU (bannieres, peinture du bouclier) different d'un atlas a l'autre (verifie par l'audit).
Les decorations sans variante utilisent bataille_c_rouge.png.
  - tuiles 64 px plaquees a 16 px par bloc sur les coordonnees du monde (bois, mousse, toile de sac, fer...) ;
  - "rock" / "rock_moss" / "rock_top" / "rock_dark" : pierre taillee grise biseautee, image CHOISIE A L'EXPORT selon la
    taille de la face (rectangulaires, 3 tirages par forme) ;
  - images etirees (douelles de tonneau cerclees, planches de caisse, visiere du heaume, ecu peint, douille d'acier,
    collet de laiton, ligature de cuir) ;
  - FER DE LANCE ACERE (1.40.1, spear()) : dessin pixel art du fer (losange effile, nervure centrale claire, facette
    eclairee, facette d'ombre, tranchants avives, liseré sombre ; blade_codes) decoupe en alpha sur DEUX PLANS croises
    a 90 degres, au-dessus d'une douille octogonale en croix, d'un collet de laiton et d'une ligature de cuir ;
  - sprites a decoupe alpha 0 / 255 (lierre, franges de mousse, herbes, plantes seches, bannieres dechirees) poses
    sur des PLANS (cube d'epaisseur 0, UNE face, nom cut_* : le chargeur BbModel la dessine des deux cotes).

QUALITE (audit() ci-dessous, ZERO defaut exige, pour CHACUN des 6 atlas) : paires de faces paralleles qui se
recouvrent a moins de 1/64 (deux sens, plans et boites tournees compris), cubes < 1/64 (sauf PLANS a une face),
texels alpha hors {0, 255}, faces pleines sur texels non opaques (sauf plans cut_*), trous parasites (rendus de
couverture, methode de tools/forge/forge_audit.py), contrat (os fx_* vides et de type connu, os wave_* / wavez_* /
sway_* au pivot en haut, plans = une seule face, os requis, <= 400 cubes (120 pour un element modulaire), bornes,
rien sous le sol), atlas identiques hors tissu.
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
OUT = os.path.join(SCRATCH, "out139")
REF_DIR = os.path.join(SCRATCH, "ref139")
GROUP = "c"
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
VAR = "rouge"                      # atlas des decorations sans variante (et atlas embarque dans le .bbmodel)
ATLAS_NAME = "bataille_c"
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
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint", "ember",
            "blacksmoke", "steam", "cartsmoke")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")

# numero de case de la planche (ref139/bataille_<NN>.png) ; les elements modulaires montrent la case d'ou ils viennent
CELLS = {"bataille_ruine_batiment": 8, "bataille_entree_ruine": 9, "bataille_mur_effondre": 10,
         "bataille_stock_ravitaillement": 11, "bataille_ratelier_armes": 15, "bataille_tas_gravats": 10}

# ---------------------------------------------------------------- palette (relevee sur ref139/bataille.png)
_PAL = dict(
    stone="a8a6a3", stone_l="c0beba", stone_h="d8d6d0", stone_d="7a7874", mortar="504e4a", stone_y="9a9c3a",
    moss="74902a", moss_l="98b236", moss_h="bccc52", moss_d="4a6418", moss_dd="2c4010",
    leaf="68922a", leaf_l="8eb634", leaf_h="b8cc4c", leaf_d="3c6016", leaf_dd="22400a",
    dry="b8722a", dry_l="dc9a40", dry_h="f0c860", dry_d="73401a", dry_y="d4b83c",
    wood="ad7430", wood_l="cc9042", wood_h="e8b45e", wood_d="6e461c", wood_dd="45290e",
    log="8c6236", log_l="b2844e", log_h="d0a46c", log_d="54361a",
    iron="5c6066", iron_l="8a8e94", iron_h="b6bac0", iron_d="33353a",
    steel="9ea2a8", steel_l="cdd1d6", steel_h="eef0f2", steel_d="62666c", steel_dd="3a3c40",
    gold="d6a636", gold_l="f4d470", gold_d="8c6418",
    burl="c4aa7c", burl_l="dcc79c", burl_h="ecdcb8", burl_d="8c7450", burl_dd="5e4c32",
    rope="cdb88e", rope_l="e4d4b0", rope_d="8a7450",
    dirt="5c4832", dirt_l="7a6244", dirt_d="3a2c1c",
    bone="ddd4bc", bone_d="a89c80",
)
V = {k: rgb(c) for k, c in _PAL.items()}

# tissus des 6 couleurs (brief B) : teinte de base, clair, sombre, tres sombre ; embleme (lames, gardes)
_CLOTH_BASE = {"rouge": "7a1c1c", "bleu": "22345e", "vert": "4b5a2c", "beige": "b9a37b", "noir": "232020",
               "blanc": "d2c9b2"}
NAMES_FR = {"rouge": "rouge sombre", "bleu": "bleu sombre", "vert": "vert militaire", "beige": "beige",
            "noir": "noir", "blanc": "blanc sale"}


def _cloth_pal(v):
    b = rgb(_CLOTH_BASE[v])
    if v == "rouge":
        b = rgb("8e2020")                         # la planche montre un rouge un peu plus vif que la teinte de base
    light = mix(b, (255, 255, 255), 0.22) if v not in ("blanc", "beige") else mix(b, (255, 250, 236), 0.35)
    if v == "noir":
        light = mix(b, (120, 112, 104), 0.45)
    dark = shade(b, 0.66)
    ddark = shade(b, 0.45)
    if v in ("beige", "blanc"):
        emb, emb_l, emb_g, emb_gd = rgb("8a6416"), rgb("a8801e"), rgb("6c4a10"), rgb("4a3008")
    else:
        emb, emb_l, emb_g, emb_gd = rgb("e6d8b4"), rgb("f8f0dc"), rgb("d6a636"), rgb("8c6418")
    return dict(cloth=b, cloth_l=light, cloth_d=dark, cloth_dd=ddark, emb=emb, emb_l=emb_l, emb_g=emb_g, emb_gd=emb_gd)


CLOTH = {v: _cloth_pal(v) for v in VARIANTS}
CLOTH_KEYS = tuple(CLOTH[VAR])
V.update(CLOTH[VAR])


# ---------------------------------------------------------------- peintres
class Spr(fd.Painter):
    """Painter d'un sprite a decoupe : clear() rend tout transparent (alpha 0, couleur de fond sombre)."""

    def clear(self, c=(30, 34, 22)):
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w, :3] = c
        self.a[self.v0:self.v0 + self.h, self.u0:self.u0 + self.w, 3] = 0

    def hole(self, i, j):
        if 0 <= i < self.w and 0 <= j < self.h:
            self.a[self.v0 + j, self.u0 + i, 3] = 0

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


def p_stone_tile(p):
    """Pierre appareillee grise (grandes faces) : assises de 8 px, pierres de 8-14 px biseautees, mousse en taches."""
    rng = p.rng
    j0 = 0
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
            x += L
        j0 += h
    _moss_spots(p, 0.4)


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


def p_dirt_tile(p):
    """Terre battue : mottes de 2 px, cailloux clairs, brins d'herbe."""
    p.cells(V["dirt"], V["dirt_l"], V["dirt_d"], 2, 2, 10, 0.3, 0.3, True)
    _specks(p, 50, (V["stone_d"], V["stone"], V["moss_d"]))


def _grain(p, vertical, base, light, dark, ph=4, knots=True):
    """Bois a fibres : planches de ph px (fibres le long de u, ou de v si vertical), veines sinueuses, noeuds."""
    rng = p.rng
    W, H = (p.h, p.w) if vertical else (p.w, p.h)
    for j0 in range(0, H, ph):
        tone = p.jit(base, 9)
        ph_ = [rng.uniform(0, 6.3) for _ in range(2)]
        for dj in range(ph):
            for i in range(W):
                if dj == ph - 1:
                    c = dark
                elif dj == 0:
                    c = mix(tone, light, 0.35)
                else:
                    k = 1.0 + 0.07 * math.sin(i * 0.37 + ph_[0])
                    if abs(dj - 1.5 - 0.8 * math.sin(i * 0.21 + ph_[1])) < 0.45:
                        k -= 0.12
                    c = shade(tone, k)
                if vertical:
                    p.put(j0 + dj, i, p.jit(c, 3))
                else:
                    p.put(i, j0 + dj, p.jit(c, 3))
        if knots and rng.random() < 0.5:
            i = rng.randrange(W)
            for (a, b) in ((0, 1), (1, 1), (1, 2), (0, 2)):
                if vertical:
                    p.put(j0 + b % ph, (i + a) % W, shade(dark, 0.9))
                else:
                    p.put((i + a) % W, j0 + b % ph, shade(dark, 0.9))
        if rng.random() < 0.35:                    # fente
            i = rng.randrange(W)
            for d in range(rng.randint(3, 7)):
                if vertical:
                    p.put(j0 + 1, (i + d) % W, dark)
                else:
                    p.put((i + d) % W, j0 + 1, dark)


def p_wood(vertical):
    return lambda p: _grain(p, vertical, V["wood"], V["wood_h"], V["wood_d"])


def p_log(vertical):
    """Poutre vieillie (mur effondre) : bois gris-brun, fibres profondes, fentes longues, taches de mousse."""
    def paint(p):
        _grain(p, vertical, V["log"], V["log_h"], V["log_d"], ph=3)
        rng = p.rng
        for _ in range(int(p.w * p.h / 160)):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for d in range(rng.randint(1, 3)):
                p.put(i + (0 if vertical else d), j + (d if vertical else 0), p.jit(rng.choice((V["moss"], V["moss_l"], V["moss_d"])), 6))
    return paint


def p_burlap(p):
    """Toile de sac : trame croisee 1 px, fils plus sombres tous les 3-4 px, taches de terre."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["burl"]
            if (i + j) % 2 == 0:
                c = mix(c, V["burl_l"], 0.4)
            if i % 4 == 0 or j % 3 == 0:
                c = mix(c, V["burl_d"], 0.35)
            p.put(i, j, p.jit(c, 6))
    for _ in range(24):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 5)):
            p.put(i + d, j, p.jit(V["burl_d"], 6))
    _specks(p, 30, (V["dirt_l"], V["burl_dd"]))


def p_cloth_tile(p):
    """Tissu de la couleur (tuile) : plis verticaux, taches, usure."""
    rng = p.rng
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 7.0)
        base = mix(V["cloth"], V["cloth_l"], 0.4 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.5 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 6))
    for _ in range(40):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["cloth_dd"])


def p_iron_tile(p):
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 8, 0.35, 0.35)
    _specks(p, 30, (rgb("6e4a2c"), V["iron_d"]))     # rouille


def p_steel_tile(p):
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 8, 0.35, 0.3)
    _specks(p, 20, (V["steel_dd"], rgb("7a5a3a")))


def p_rope_tile(p):
    """Corde : torons en diagonale."""
    for j in range(p.h):
        for i in range(p.w):
            k = (i + j) % 4
            c = (V["rope_l"], V["rope"], V["rope"], V["rope_d"])[k]
            p.put(i, j, p.jit(c, 5))


def p_wood_end(p):
    """Bois de bout : cernes concentriques, ecorce, fente."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5 - w / 2, j + 0.5 - h / 2
            r = math.hypot(x, y) / (min(w, h) / 2)
            c = V["wood_l"] if int(r * 4) % 2 == 0 else V["wood"]
            if r > 0.86:
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 5))
    p.put(w // 2, h // 2, V["wood_d"])


def p_log_end(p):
    """Bout de poutre arrache : fibres eclatees (pointes claires et creux sombres)."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["log_l"] if (i * 7 + j * 3) % 5 else V["log_d"]
            if rng.random() < 0.25:
                c = V["log_h"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["log_d"]
            p.put(i, j, p.jit(c, 7))


def p_flat(key, key_l=None, key_d=None, noise=6):
    def paint(p):
        p.cells(V[key], V[key_l or key], V[key_d or key], 2, 2, noise, 0.35, 0.35)
    return paint


def p_barrel_side(p):
    """Flanc de tonneau (etire sur chaque face) : douelles verticales de 3-4 px, ton propre, joint sombre fin, reflet
    au milieu ; les cercles de fer sont des boites en relief (barrel())."""
    rng = p.rng
    w, h = p.w, p.h
    x = 0
    while x < w:
        sw = rng.choice((3, 4, 4))
        tone = p.jit(mix(V["wood"], V["wood_l"], 0.45), 12)
        for di in range(sw):
            for j in range(h):
                c = tone
                if di == sw - 1:
                    c = V["wood_d"]
                elif di == 0:
                    c = mix(tone, V["wood_h"], 0.35)
                if abs(j - h / 2 + 0.5) < 3 and di == 1:
                    c = mix(c, V["wood_h"], 0.25)
                p.put(x + di, j, p.jit(c, 4))
        x += sw
    for i in range(w):
        p.put(i, 0, V["wood_d"])
        p.put(i, h - 1, V["wood_d"])


def p_barrel_top(p):
    """Fond de tonneau : planches claires, jable sombre fin au bord."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["wood_h"] if (j // 4) % 2 else V["wood_l"]
            if j % 4 == 3:
                c = V["wood"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 5))


def p_crate_side(p):
    """Flanc de caisse : cadre de 2 px (montants plus clairs, clous), planches horizontales, jours sombres."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        tone = mix(V["wood"], V["wood_l"], 0.25) if (j // 4) % 2 else mix(V["wood"], V["wood_l"], 0.6)
        for i in range(w):
            c = tone
            if j % 4 == 3:
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 6))
    for i in range(w):
        for j in (0, 1, h - 2, h - 1):
            p.put(i, j, p.jit(V["wood_l"] if j in (0, h - 2) else V["wood_d"], 4))
    for j in range(h):
        for i in (0, 1, w - 2, w - 1):
            p.put(i, j, p.jit(V["wood_h"] if i in (0, w - 2) else V["wood_d"], 4))
    for (i, j) in ((0, 0), (w - 2, 0), (0, h - 2), (w - 2, h - 2)):
        p.put(i, j, V["iron_l"])
    for _ in range(3):
        i, j = rng.randrange(3, w - 3), rng.randrange(3, h - 3)
        p.put(i, j, V["wood_dd"])


def p_crate_top(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["wood_h"] if (i // 4) % 2 else V["wood_l"]
            if i % 4 == 3:
                c = V["wood_d"]
            if j in (0, h - 1):
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 6))


def p_helm_face(p):
    """Face du heaume (16 x 16) : acier, fente des yeux noire en travers, renfort vertical, trous d'aeration a
    droite, rivets, rayures et rouille."""
    w, h = p.w, p.h
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 7, 0.3, 0.25)
    blk = rgb("141416")
    for i in list(range(2, w // 2 - 1)) + list(range(w // 2 + 1, w - 2)):
        for jj in (6, 7):
            p.put(i, jj, blk)
        p.put(i, 5, V["steel_h"])
        p.put(i, 8, V["steel_dd"])
    for j in range(8, h - 1):
        p.put(w // 2 - 1, j, V["steel_l"])
        p.put(w // 2, j, V["steel_d"])
    for (i, j) in ((10, 10), (12, 10), (11, 12), (13, 12), (2, 10), (4, 10), (3, 12), (5, 12)):
        p.put(i, j, blk)
    for (i, j) in ((1, 2), (w - 2, 2), (1, h - 3), (w - 2, h - 3)):
        p.put(i, j, V["steel_h"])
    for i in range(w):
        p.put(i, h - 1, V["steel_dd"])
    _specks(p, 6, (rgb("7a5a3a"), V["steel_dd"]))


def p_helm_side(p):
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 7, 0.3, 0.25)
    for i in range(p.w):
        p.put(i, p.h - 1, V["steel_dd"])
        p.put(i, 0, V["steel_h"])
    _specks(p, 8, (rgb("7a5a3a"), V["steel_dd"], V["steel_h"]))


def p_blade(p):
    """Fer de lance (etire) : arete centrale claire, tranchants sombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["steel"]
            if i == w // 2 or i == (w - 1) // 2:
                c = V["steel_h"]
            elif i in (0, w - 1):
                c = V["steel_d"]
            p.put(i, j, p.jit(c, 4))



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
    """Fer de lance a DECOUPE (pose sur deux PLANS croises) : silhouette en losange / feuille effilee, nervure centrale
    claire, facette eclairee, facette d'ombre, tranchants avives, liseré sombre (blade_codes)."""
    def paint(p):
        p.clear()
        cols = [rgb(x) for x in BLADE_PAL[pal]]
        for j, row in enumerate(blade_codes(p.w, p.h, shape)):
            for i, k in enumerate(row):
                if k >= 0:
                    p.put(i, j, cols[k])
    return paint


def p_douille(p):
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


def p_collet(p):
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


def p_ligature(p):
    """Ligature de cuir enroulee sur la hampe : spires en biais (arete claire, cuir, joint sombre)."""
    l, b, d = rgb("a06a3c"), rgb("74462a"), rgb("3c2212")
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, (l, b, d)[(j + i // 3) % 3])


def p_shield_face(p):
    """Ecu peint (16 x 20, etire sur la face avant du bouclier) : planches verticales peintes de la couleur du tissu,
    peinture usee (bois visible), croix doree a umbo, bordure de fer rivetee."""
    rng = p.rng
    w, h = p.w, p.h
    for i in range(w):
        plank = i // 4
        tone = p.jit(V["cloth"], 6)
        for j in range(h):
            c = tone
            if i % 4 == 3:
                c = V["cloth_dd"]
            elif i % 4 == 0:
                c = mix(tone, V["cloth_l"], 0.3)
            if rng.random() < 0.13 or (plank % 2 and abs(j - 14 - plank) < 2 and rng.random() < 0.6):
                c = mix(V["wood"], V["wood_l"], rng.random() * 0.5)          # peinture ecaillee
            p.put(i, j, p.jit(c, 4))
    cx, cy = w // 2, h // 2 - 1
    for j in range(2, h - 2):
        p.put(cx - 1, j, V["gold"])
        p.put(cx, j, V["gold_d"])
    for i in range(2, w - 2):
        p.put(i, cy, V["gold_l"])
        p.put(i, cy + 1, V["gold_d"])
    for (i, j) in ((cx - 2, cy - 1), (cx + 1, cy - 1), (cx - 2, cy + 2), (cx + 1, cy + 2)):
        p.put(i, j, V["gold"])
    for (i, j) in ((cx - 1, cy), (cx, cy)):
        p.put(i, j, V["gold_l"])
    for i in range(w):
        for j in (0, h - 1):
            p.put(i, j, V["iron_d"] if j else V["iron_l"])
        p.put(i, 1 if i % 2 else 0, V["iron"])
    for j in range(h):
        p.put(0, j, V["iron_l"])
        p.put(w - 1, j, V["iron_d"])
    for j in range(2, h - 1, 4):
        p.put(1, j, V["iron_h"])
        p.put(w - 2, j, V["iron_h"])


def p_sack_tie(p):
    """Col du sac : toile froncee (plis verticaux serres) et lien de corde."""
    w, h = p.w, p.h
    for i in range(w):
        f = math.sin(i * 2 * math.pi / 3.0)
        base = mix(V["burl"], V["burl_l"], 0.4 * f) if f > 0 else mix(V["burl"], V["burl_d"], -0.6 * f)
        for j in range(h):
            p.put(i, j, p.jit(base, 5))
    for i in range(w):
        p.put(i, h // 2, V["rope_d"])
        p.put(i, h // 2 - 1, V["rope_l"])


# ---- pierre taillee biseautee (images choisies selon la taille de la face)
BEVEL_SHAPES = ((8, 8), (12, 12), (16, 16), (24, 24), (16, 8), (8, 16), (24, 12), (12, 24), (24, 8), (8, 24), (32, 16),
                (16, 32), (32, 8), (8, 4), (16, 4), (24, 6), (16, 6), (4, 8), (4, 16), (6, 24), (6, 16), (12, 6), (6, 12),
                (12, 8), (8, 12), (16, 12), (12, 16), (8, 6), (6, 8), (20, 8), (8, 20), (32, 12), (12, 32))
BEVEL_KINDS = ("rock", "rock_moss", "rock_top", "rock_dark")
BEVEL_N = 3


def p_bevel(kind):
    def paint(p):
        w, h = p.w, p.h
        rng = p.rng
        if kind == "rock_dark":
            base, light, dark = mix(V["stone_d"], V["mortar"], 0.45), mix(V["stone_d"], V["mortar"], 0.15), V["mortar"]
        else:
            k = rng.uniform(0.95, 1.05)
            base, light, dark = shade(V["stone"], k), shade(V["stone_l"], k), V["stone_d"]
        p.cells(base, light, dark, 2, 2, 3, 0.05, 0.05)
        for i in range(w):
            p.put(i, 0, mix(light, V["stone_h"], 0.55) if kind != "rock_dark" else light)
            p.put(i, h - 1, V["mortar"])
            if h > 6:
                p.put(i, h - 2, mix(p.get(i, h - 2), dark, 0.25))
        for j in range(h):
            p.put(0, j, mix(light, V["stone_h"], 0.3))
            p.put(w - 1, j, dark if kind != "rock_dark" else V["mortar"])
        if min(w, h) >= 12 and rng.random() < 0.25:    # fissure
            i, j = rng.randrange(2, w - 2), 1
            for _k in range(rng.randint(2, max(3, h // 2))):
                p.put(i, j, V["mortar"])
                i += rng.choice((-1, 0, 1))
                j += 1
        if w >= 8 and h >= 6 and rng.random() < 0.4:   # eclat au coin
            ci = rng.choice((1, w - 3))
            for (a, b) in ((0, 0), (1, 0), (0, 1)):
                p.put(ci + a, 1 + b, mix(V["stone_h"], light, 0.3))
        if kind == "rock_dark":
            _specks(p, max(1, w * h // 40), (V["moss_dd"], V["moss_d"]))
            return
        for _ in range(w * h // 120):                 # quelques points de lichen
            i, j = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
            p.put(i, j, p.jit(rng.choice((V["stone_y"], V["moss_l"], V["moss"])), 6))
        if kind == "rock_moss":
            for i in range(w):
                d = 1 + int(0.25 * h * (0.5 + 0.5 * math.sin(i * 1.1 + rng.random() * 3))) + rng.randint(0, 2)
                if rng.random() < 0.2:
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
def p_ivy(p):
    """Lierre pendant (8 x 64, accroche en haut) : tige qui ondule, grappes de feuilles jaune-vert de 2-3 px."""
    p.clear(V["leaf_dd"])
    rng = p.rng
    w, h = p.w, p.h
    ph = rng.uniform(0, 6.28)
    for j in range(h):
        x = 3.5 + 1.1 * math.sin(j * 0.19 + ph)
        p.put(round(x), j, p.jit(V["leaf_d"], 6))
    j = rng.randint(0, 2)
    while j < h - 2:
        x = 3.5 + 1.1 * math.sin(j * 0.19 + ph)
        for _ in range(2):
            ci = round(x) + rng.choice((-2, -1, 1, 2))
            cols = (V["moss_h"], V["leaf_l"], V["moss_l"], V["leaf"])
            for (a, b) in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 1), (0, 2)):
                if rng.random() < 0.85:
                    c = cols[min(3, b + (1 if a < 0 else 0))]
                    p.put(ci + a, j + b, p.jit(c, 9))
        j += rng.choice((2, 3, 3, 4))


def p_ivy_patch(p):
    """Nappe de lierre (32 x 32) : feuilles serrees en haut, coulures irregulieres vers le bas, bords decoupes."""
    p.clear(V["leaf_dd"])
    rng = p.rng
    w, h = p.w, p.h
    L = [int(h * (0.35 + 0.25 * math.sin(i * 0.4 + 1.3))) + rng.randint(-2, 3) for i in range(w)]
    for _ in range(6):
        i = rng.randrange(w)
        n = rng.randint(h * 2 // 3, h)
        for di in range(rng.choice((1, 2, 3))):
            L[(i + di) % w] = max(L[(i + di) % w], n - 2 * di)
    for i in range(w):
        for j in range(min(h, L[i])):
            if j > 2 and rng.random() < 0.12:
                continue
            c = rng.choice((V["leaf"], V["leaf_l"], V["moss_l"], V["leaf_d"], V["moss"]))
            if (i + 2 * j) % 7 == 0:
                c = V["moss_h"]
            if j == L[i] - 1:
                c = V["leaf_d"]
            p.put(i, j, p.jit(c, 8))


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


def p_grass(kind):
    """Herbe (16 x 16) : brins verts (green), jaune-vert hauts (tall), plante seche orange (dry)."""
    def paint(p):
        p.clear(V["leaf_dd"])
        rng = p.rng
        w, h = p.w, p.h
        nb = {"green": 9, "tall": 6, "dry": 7}[kind]
        for b in range(nb):
            x = rng.uniform(1, w - 2)
            hh = rng.randint(h // 2, h - 1) if kind != "tall" else rng.randint(h * 2 // 3, h - 1)
            lean = rng.uniform(-0.35, 0.35)
            if kind == "green":
                c0 = rng.choice((V["leaf_l"], V["leaf"], V["leaf_h"], V["moss_l"]))
                cb = V["leaf_d"]
            elif kind == "tall":
                c0 = rng.choice((V["moss_h"], V["leaf_h"], V["dry_y"], V["moss_l"]))
                cb = V["leaf_d"]
            else:
                c0 = rng.choice((V["dry_l"], V["dry"], V["dry_h"], V["dry_y"]))
                cb = V["dry_d"]
            for d in range(hh):
                xx = x + lean * d + 0.02 * d * d * (1 if lean > 0 else -1)
                c = mix(cb, c0, min(1, d / (hh * 0.5)))
                p.put(round(xx), h - 1 - d, p.jit(c, 6))
                if d < hh * 0.4 or (kind == "dry" and d % 3 == 1):
                    p.put(round(xx) + (1 if kind != "dry" else rng.choice((-1, 1))), h - 1 - d, p.jit(mix(c, cb, 0.3), 6))
            if kind == "tall" and hh > 8:                   # epi
                for d in range(3):
                    p.put(round(x + lean * (hh - d)), h - hh + d, p.jit(V["dry_y"], 6))
    return paint


def _emblem(p, cx, cy, s, gold_only=False):
    """Epees croisees (embleme du brief) centrees en (cx, cy), demi-envergure s px : pointes en haut, lames creme
    (ou or), gardes, poignees et pommeaux or en bas."""
    blade, blade_l = (V["emb_g"], V["gold_l"]) if gold_only else (V["emb"], V["emb_l"])
    if gold_only and V["emb"][0] < 160:                 # beige / blanc : embleme or fonce lisible
        blade, blade_l = V["emb"], V["emb_l"]
    hilt, hilt_d = V["emb_g"], V["emb_gd"]
    for sd in (-1, 1):
        # lame : de la pointe (haut, cote -sd) vers la poignee (bas, cote +sd)
        for k in range(-s, s + 1):
            x, y = cx + sd * k, cy + k
            grip = k >= s - 2
            p.put(x, y, hilt_d if grip else blade)
            if not grip:
                p.put(x + sd, y, blade_l)
        gx, gy = cx + sd * (s - 3), cy + (s - 3)          # garde perpendiculaire a la lame
        for dd in (-2, -1, 0, 1, 2):
            p.put(gx - sd * dd, gy + dd, hilt)
        p.put(cx + sd * (s + 1), cy + s + 1, hilt)         # pommeau


def p_banner(kind):
    """Banniere dechiree (decoupe alpha) dans la couleur du tissu : ourlet du haut (fourreau de la perche), plis
    verticaux ombres, bord sombre, embleme aux epees croisees, bas DECHIRE en lanieres de longueurs variees (alpha 0),
    trous et franges laterales. kind : 'gate' (entree en ruine, longues lanieres), 'stock', 'rack' (bandes dorees)."""
    def paint(p):
        p.clear(V["cloth_dd"])
        rng = p.rng
        w, h = p.w, p.h
        trim = kind == "rack"
        body = {"gate": 0.66, "stock": 0.64, "rack": 0.66}[kind]
        bottom = []
        i = 0
        while i < w:
            sw = rng.choice((2, 2, 3, 3, 4))
            L = int(h * body) + rng.randint(-2, 3)
            r = rng.random()
            if r < 0.45:
                L += rng.randint(int(h * 0.12), int(h * (1 - body)) - 1)
            elif r < 0.7:
                L += rng.randint(2, int(h * 0.15))
            if i == 0 or i + sw >= w:
                L = min(L, int(h * (body + 0.12)))
            for d in range(sw):
                if i + d < w:
                    bottom.append(min(h - 1, L - (1 if d == sw - 1 and rng.random() < 0.5 else 0)))
            i += sw
        for i in range(w):
            f = math.sin((i + 0.5) * 2 * math.pi / 6.0)
            base = mix(V["cloth"], V["cloth_l"], 0.42 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.55 * f)
            for j in range(bottom[i] + 1):
                c = base
                if j < 3:
                    c = mix(V["cloth_d"], V["cloth"], 0.3) if j != 1 else V["cloth_dd"]
                if j >= bottom[i] - 1 and j > int(h * 0.3):
                    c = V["cloth_dd"]
                if i in (0, w - 1):
                    c = mix(c, V["cloth_dd"], 0.6)
                if rng.random() < 0.04:
                    c = V["cloth_dd"]                        # taches
                p.put(i, j, p.jit(c, 5))
        if trim:
            for j in range(3, h):
                for i in (1, w - 2):
                    if j <= bottom[i]:
                        p.put(i, j, V["gold"] if j % 5 else V["gold_d"])
            for i in range(w):
                if bottom[i] >= 4:
                    p.put(i, 3, V["gold"])
                    p.put(i, 4, V["gold_d"])
            for i in range(w):                               # lanieres a bout dore
                if bottom[i] > int(h * (body + 0.1)) and i % 3 == 0:
                    for j in range(bottom[i] - 3, bottom[i] + 1):
                        p.put(i, j, V["gold"])
        cx = w // 2 - 1 + (w % 2)
        cy = int(h * {"gate": 0.28, "stock": 0.36, "rack": 0.36}[kind])
        s = max(3, int(w * {"gate": 0.34, "stock": 0.3, "rack": 0.3}[kind]))
        _emblem(p, cx, cy, s, gold_only=trim)
        for i in range(w):                                    # franges laterales et trous
            if i in (0, w - 1):
                for j in range(5, bottom[i]):
                    if rng.random() < 0.12:
                        p.hole(i, j)
        for k in range(2 if kind != "stock" else 1):
            i, j = rng.randrange(2, w - 3), rng.randrange(int(h * body) - 6, int(h * body) - 1)
            if j > cy + s + 2:
                for (a, b) in ((0, 0), (1, 0), (0, 1)):
                    p.hole(i + a, j + b)
    return paint


def p_rag(p):
    """Chiffon dechire (16 x 16, decoupe) de la couleur du tissu : bord du haut droit (accroche), plis verticaux,
    bas et cotes dechires en pointes, deux trous."""
    p.clear(V["cloth_dd"])
    rng = p.rng
    w, h = p.w, p.h
    for i in range(w):
        L = h - 1 - rng.choice((0, 1, 2, 3, 4, 6))
        if i in (0, w - 1):
            L -= 3
        f = math.sin((i + 0.5) * 2 * math.pi / 5.0)
        base = mix(V["cloth"], V["cloth_l"], 0.4 * f) if f > 0 else mix(V["cloth"], V["cloth_d"], -0.5 * f)
        for j in range(L + 1):
            c = base if j < L else V["cloth_dd"]
            if j == 0:
                c = V["cloth_d"]
            p.put(i, j, p.jit(c, 5))
    for (i, j) in ((4, 9), (5, 9), (11, 6)):
        p.hole(i, j)


def p_straw(p):
    """Paille eparse (16 x 16, decoupe) : brins de 3-7 px, jaunes et dores, presque couches."""
    p.clear(V["dry_d"])
    rng = p.rng
    for _ in range(16):
        x, y = rng.uniform(1, 14), rng.uniform(1, 14)
        a = rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.5 else 0.0)
        L = rng.randint(3, 7)
        c = rng.choice((V["dry_y"], V["dry_h"], V["dry_l"], V["dry_y"]))
        for k in range(L):
            p.put(round(x + k * math.cos(a)), round(y + k * math.sin(a)), p.jit(c if k < L - 1 else V["dry"], 6))


# (nom: largeur, hauteur, peintre)  ; les entrees "sub" designent une partie d'un sprite peint
MATERIALS = {
    # tuiles 64 (mode tile par defaut)
    "stone": (64, 64, p_stone_tile), "moss": (64, 64, p_moss_tile), "moss_dark": (64, 64, p_moss_dark_tile),
    "wood_h": (64, 64, p_wood(False)), "wood_v": (64, 64, p_wood(True)), "log_h": (64, 64, p_log(False)),
    "log_v": (64, 64, p_log(True)), "burlap": (64, 64, p_burlap), "cloth": (64, 64, p_cloth_tile),
    "iron": (64, 64, p_iron_tile), "steel": (64, 64, p_steel_tile), "dirt": (64, 64, p_dirt_tile),
    "rope": (64, 64, p_rope_tile),
    # images (etirees)
    "wood_end": (8, 8, p_wood_end), "log_end": (8, 8, p_log_end), "barrel_side": (16, 16, p_barrel_side),
    "barrel_top": (16, 16, p_barrel_top), "crate_side": (16, 16, p_crate_side), "crate_top": (16, 16, p_crate_top),
    "helm_face": (16, 16, p_helm_face), "helm_side": (16, 16, p_helm_side), "blade": (8, 16, p_blade),
    "shield_face": (16, 20, p_shield_face), "sack_tie": (16, 8, p_sack_tie),
    "gold": (8, 8, p_flat("gold", "gold_l", "gold_d")), "cord": (8, 8, p_flat("dry", "dry_l", "dry_d")), "brass": (8, 8, p_flat("gold_d", "gold", "wood_dd")),
    "iron_s": (8, 8, p_flat("iron", "iron_l", "iron_d")), "steel_s": (8, 8, p_flat("steel", "steel_h", "steel_d")),
    # sprites a decoupe (mode stretch / crop / htile)
    "ivy_0": (8, 64, p_ivy), "ivy_1": (8, 64, p_ivy), "ivy_2": (8, 64, p_ivy), "ivy_3": (8, 64, p_ivy),
    "ivy_patch_0": (32, 32, p_ivy_patch), "ivy_patch_1": (32, 32, p_ivy_patch),
    "fringe_0": (64, 12, p_fringe), "fringe_1": (64, 12, p_fringe),
    "grass_0": (16, 16, p_grass("green")), "grass_1": (16, 16, p_grass("green")), "grass_2": (16, 16, p_grass("green")),
    "tall_0": (16, 16, p_grass("tall")), "tall_1": (16, 16, p_grass("tall")),
    "dry_0": (16, 16, p_grass("dry")), "dry_1": (16, 16, p_grass("dry")),
    "banner_gate": (24, 48, p_banner("gate")), "banner_stock": (16, 30, p_banner("stock")),
    "banner_rack": (16, 32, p_banner("rack")),
    "rag": (16, 16, p_rag), "straw_0": (16, 16, p_straw), "straw_1": (16, 16, p_straw),
}
for _k in BEVEL_KINDS:
    for _w, _h in BEVEL_SHAPES:
        for _n in range(BEVEL_N):
            MATERIALS["%s_%dx%d_%d" % (_k, _w, _h, _n)] = (_w, _h, p_bevel(_k))
# fers aceres (1.40.1), ajoutes APRES tous les autres materiaux (graines de peinture des anciens inchangees)
MATERIALS.update({"fer_losange": (11, 24, p_fer("losange")), "douille": (8, 8, p_douille), "collet": (8, 4, p_collet),
                  "ligature": (8, 9, p_ligature)})
# bannieres decoupees en lanes verticales (plis) : sous-regions des sprites peints entiers
SUBS = {}
for _b, (_w, _h, _p) in [(k, MATERIALS[k]) for k in ("banner_gate", "banner_stock", "banner_rack")]:
    for _n in (2, 3, 4):
        if _w % _n == 0:
            for _i in range(_n):
                SUBS["%s_%dof%d" % (_b, _i, _n)] = (_b, _i * _w // _n, 0, _w // _n, _h)
TILES = {k for k, (w, h, _p) in MATERIALS.items() if w == 64 and h == 64}
CUT_MATS = {k for k in MATERIALS if k.startswith(("ivy", "fringe", "grass", "tall", "dry", "banner", "rag",
                                                  "straw"))} | set(SUBS)
CLOTH_MATS = {"cloth", "shield_face", "banner_gate", "banner_stock", "banner_rack", "rag"}


class Atlas:
    """Atlas du groupe en 6 versions de MEME disposition (arr[couleur]) : materiaux ranges par hauteur decroissante.
    Chaque version est peinte avec les memes graines ; seule la palette des tissus change (V mis a jour)."""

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
        if y + row > TEX:
            raise ValueError("materiaux trop nombreux pour l'atlas (%d)" % (y + row))
        self.used_h = y + row
        for s, (parent, dx, dy, w, h) in SUBS.items():
            U, Vv, _w, _h = self.regions[parent]
            self.regions[s] = (U + dx, Vv + dy, w, h)
        self.arr = {}
        for v in VARIANTS:
            V.update(CLOTH[v])
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = V["stone_d"]
            a[..., 3] = 255
            for i, name in enumerate(MATERIALS):
                w, h, painter = MATERIALS[name]
                u0, v0, _w, _h = self.regions[name]
                painter(Spr(a, u0, v0, w, h, 1000 + i * 37))
            self.arr[v] = a
        V.update(CLOTH[VAR])
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def cloth_mask(self):
        """Texels des materiaux de tissu (les seuls qui peuvent differer d'une couleur a l'autre)."""
        m = np.zeros((TEX, TEX), bool)
        for name in CLOTH_MATS:
            u, v, w, h = self.regions[name]
            m[v:v + h, u:u + w] = True
        return m

    def path(self, v=VAR):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS_NAME, v))

    def save(self, owner=None):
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
    """Modele a boites alignees (resolveur de forgelib_deco), boites tournees, plans a une face, atlas du groupe C."""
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
        self._el_box = {}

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
        tname = "%s_%s.png" % (ATLAS_NAME, VAR)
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


def tuft(m, bone, name, base, h, rng, mat=None, w=None, n=3):
    """Touffe d'herbe : n plans verticaux croises (lacet aleatoire), hauteurs et largeurs variees."""
    y0 = rng.uniform(0, 180)
    x, y, z = base
    for i in range(n):
        hh = h * rng.uniform(0.75, 1.15)
        ww = w or hh * rng.uniform(1.0, 1.4)
        mm = mat if isinstance(mat, str) else rng.choice(mat or ("grass_0", "grass_1", "grass_2"))
        R = _ry(y0 + 180.0 * i / n + rng.uniform(-12, 12))
        m.rplane(bone, m.uniq("cut_%s" % name), (x + rng.uniform(-0.04, 0.04), y + hh / 2 + 0.003, z + rng.uniform(-0.04, 0.04)),
                 R, ww, hh, mm)


def vine_plane(m, bone, name, top, L, key="+z", w=0.5, mat=None, rng=None):
    """Lierre pendant en PLAN (largeur w, longueur L) accrochee en `top` (x, y, z) ; key = face dessinee
    ('+z' : plan x-y vu de face ; '+x' / '-x' : plan z-y sur un flanc)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    mat = mat or "ivy_%d" % rng.randrange(4)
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



def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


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


def audit(model, texs, required=(), verbose=True, max_cubes=400, variants=VARIANTS):
    """Rapport d'audit ; texs = {couleur: tableau RGBA}. La geometrie (paires coplanaires, cubes fins, contrat) est
    auditee une fois ; les texels (alpha, faces pleines sur texels transparents, trous de couverture) le sont pour
    CHAQUE atlas de `variants`. rep["defects"] doit valoir 0."""
    rep = {"per": {}}
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    tex_def = 0
    for v in variants:
        tex = np.asarray(texs[v])
        a = tex[..., 3]
        pv = dict(alpha=DA.alpha_defects(model, tex), alpha_texels=int(((a != 0) & (a != 255)).sum()),
                  holes=hole_spots(model, tex))
        rep["per"][v] = pv
        tex_def += len(pv["alpha"]) + pv["alpha_texels"] + len(pv["holes"])
    rep["thin"] = DA.thin_cubes(model)
    probs = []
    # les 6 atlas ne different que sur les tissus
    A = atlas()
    keep = ~A.cloth_mask()
    for v in VARIANTS:
        if v != VAR and not np.array_equal(np.asarray(texs[v])[keep], np.asarray(texs[VAR])[keep]):
            probs.append("atlas %s different de %s hors tissu" % (v, VAR))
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
            probs.append("os only_* interdit (les couleurs sont des atlas): " + n)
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
    if np.any(hi - lo > 8.0):
        probs.append("trop grand")
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["planes"] = nplanes
    rep["defects"] = len(rep["coplanar"]) + tex_def + len(rep["thin"]) + len(probs)
    if verbose:
        print("  AUDIT %s: coplanaires=%d fins=%d" % (model["name"], len(rep["coplanar"]), len(rep["thin"])))
        for p in rep["coplanar"][:10]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for v in variants:
            pv = rep["per"][v]
            print("  AUDIT %s [%s]: alpha=%d texels_alpha=%d trous=%d" % (model["name"], v, len(pv["alpha"]),
                                                                       pv["alpha_texels"], len(pv["holes"])))
            for x in pv["alpha"][:4]:
                print("     alpha", x)
            for h in pv["holes"][:4]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (dont %d plans) contrat=%s" % (model["name"], rep["cubes"], nplanes, probs))
        print("  AUDIT %s DEFAUTS = %d (atlas audites : %s)" % (model["name"], rep["defects"], ", ".join(variants)))
    return rep


def fix_holes(m, passes=12, verbose=True, nogrow=()):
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
            # boites tournees : seulement les gros blocs (jamais une hampe, une lame, une planche)
            common = sorted([bx for bx in boxes if bx.plane is None and grown.get(id(bx), 0) < 2 and
                             not bx.name.startswith(tuple(nogrow)) and
                             (bx.rot is None or float(np.min(bx.hi - bx.lo)) >= 0.2)],
                            key=lambda bx: (bx.rot is not None, float(np.prod(bx.hi - bx.lo))))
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
                if bx.lo[1] < 0 and bx.rot is None:
                    bx.lo[1] = 0.0
                if bx.rot is not None:              # boite tournee : jamais sous le sol
                    half = (bx.hi - bx.lo) / 2
                    c = (bx.lo + bx.hi) / 2
                    low = c[1] + min((bx.rot @ (half * np.array([a, b_, e])))[1]
                                     for a in (-1, 1) for b_ in (-1, 1) for e in (-1, 1))
                    if low < 0.001:
                        bx.lo[1] += 0.001 - low
                        bx.hi[1] += 0.001 - low
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        m.resolve(verbose=False)
        fix_rot(m, verbose=False)
    return passes


# ---------------------------------------------------------------- boites tournees (repris de junglelib_c.fix_rot)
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
    if b.rot is not None:                    # boite / plan tourne : aucun coin sous le sol
        hz = (b.hi - b.lo) / 2
        cc = (b.lo + b.hi) / 2
        low = cc[1] + min((b.rot @ (hz * np.array([x, y, z])))[1] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1))
        if low < -1e-6:
            return False
    return True


def _box_faces(b):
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
    resolveur aligne ne traite pas) : on deplace la face de la boite tournee / du plan de +-1/32, +-1/16, +-3/32 et on
    garde le deplacement qui laisse le moins de paires (puis le plus petit)."""
    for it in range(passes):
        m._cull()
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


# ---------------------------------------------------------------- primitives du champ de bataille
def snap(v, q=P):
    return round(v / q) * q


def beam(m, bone, name, x0, y0, z0, x1, y1, z1, wood="wood", end=True):
    """Piece de bois alignee dont les fibres suivent l'axe long ; bouts en bois de bout (wood_end / log_end)."""
    lo = np.array([min(x0, x1), min(y0, y1), min(z0, z1)])
    hi = np.array([max(x0, x1), max(y0, y1), max(z0, z1)])
    k = int(np.argmax(hi - lo))
    v, h = ("%s_v" % wood, "%s_h" % wood)
    e = ("log_end" if wood == "log" else "wood_end") if end else None
    if k == 0:
        mat = {"+z": h, "-z": h, "+y": h, "-y": h, "+x": e or h, "-x": e or h}
    elif k == 1:
        mat = {"+z": v, "-z": v, "+x": v, "-x": v, "+y": e or v, "-y": e or v}
    else:
        mat = {"+x": h, "-x": h, "+y": v, "-y": v, "+z": e or v, "-z": e or v}
    return m.box(bone, m.uniq(name), *lo, *hi, mat)


def wall(m, bone, name, x0, x1, y0, y1, z0, z1, rng, top=None, heights=(0.36, 0.42, 0.46), lengths=(0.42, 0.5, 0.6),
         moss_rows=1, moss_p=0.5, jz=(0, 1, 2), jzb=(0, 1, 2), jx=(0, 1, 2), dark_p=0.0):
    """Mur ruine d'assises de pierres irregulieres (courses() de junglelib_b) : pierres en saillie de 0-2 px devant et
    derriere, bouts debordants, dessus casse selon top(x) ; quelques pierres plus sombres (dark_p)."""
    boxes, tops = courses(m, bone, name, x0, x1, y0, y1, z0, z1, rng, heights=heights, lengths=lengths, jz=jz, jzb=jzb,
                          jx=jx, top=top, moss_rows=moss_rows, moss_p=moss_p)
    for b in boxes:
        if dark_p and rng.random() < dark_p and b.faces["+z"][0] == "rock":
            for k in ("+z", "-z"):
                b.faces[k] = ("rock_dark", "auto")
    return boxes, tops


def pier(m, bone, name, x0, x1, y0, y1, z0, z1, rng, heights=(0.36, 0.42, 0.46), split=0.5, jit=2, moss_p=0.25,
         top_moss=True):
    """Pilier de pierres en deux colonnes decalees d'une assise a l'autre (joint vertical qui alterne), pierres en
    saillie de 0-jit px sur les quatre faces."""
    out = []
    y = y0
    k = 0
    while y < y1 - 1e-6:
        h = min(rng.choice(heights), y1 - y)
        if y1 - (y + h) < 0.14:
            h = y1 - y
        cut = x0 + (x1 - x0) * (split + (0.14 if k % 2 else -0.14))
        cols = ((x0, cut), (cut, x1)) if x1 - x0 > 0.62 else ((x0, x1),)
        for j, (a, b) in enumerate(cols):
            ja = rng.choice(range(jit + 1)) * P if j == 0 else 0
            jb_ = rng.choice(range(jit + 1)) * P if j == len(cols) - 1 else 0
            last = y + h >= y1 - 1e-6
            mat = "rock_moss" if (rng.random() < moss_p or (last and top_moss)) else "rock"
            out.append(m.box(bone, m.uniq("%s_%d_%d" % (name, k, j)), a - ja, y, z0 - rng.choice(range(jit + 1)) * P,
                             b + jb_, y + h, z1 + rng.choice(range(jit + 1)) * P, mat))
        y += h
        k += 1
    return out


def lintel(m, bone, name, x0, x1, y0, y1, z0, z1, rng, pieces=(0.7, 0.85, 1.0), mat="rock", jz=(0, 1, 2)):
    """Assise de gros blocs (linteau) entre x0 et x1."""
    out = []
    x = x0
    while x < x1 - 1e-6:
        L = min(rng.choice(pieces), x1 - x)
        if x1 - (x + L) < 0.3:
            L = x1 - x
        out.append(m.box(bone, m.uniq(name), x, y0 - (rng.choice((0, 1)) * P if out else 0), z0 - rng.choice(jz) * P,
                         x + L, y1 + rng.choice((0, 0, 1)) * P, z1 + rng.choice(jz) * P, mat))
        x += L
    return out


def paving(m, bone, name, x0, x1, z0, z1, rng, n, size=(0.26, 0.5), th=(1, 1, 2), avoid=(), mat="rock", tries=400):
    """Dalles posees au sol (chemin) : n pierres plates irregulieres qui ne se chevauchent pas (ni les zones avoid)."""
    rects = list(avoid)
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        sx, sz = rng.uniform(*size), rng.uniform(*size) * rng.uniform(0.7, 1.0)
        cx, cz = rng.uniform(x0 + sx / 2, x1 - sx / 2), rng.uniform(z0 + sz / 2, z1 - sz / 2)
        r = (cx - sx / 2, cz - sz / 2, cx + sx / 2, cz + sz / 2)
        if any(r[0] < q[2] + 0.04 and q[0] < r[2] + 0.04 and r[1] < q[3] + 0.04 and q[1] < r[3] + 0.04 for q in rects):
            continue
        rects.append(r)
        out.append(m.box(bone, m.uniq(name), snap(r[0], P / 2), 0.0, snap(r[1], P / 2), snap(r[2], P / 2),
                         rng.choice(th) * P, snap(r[3], P / 2), mat))
    return out


def debris(m, bone, name, pts, rng, mat=("rock", "rock", "rock_moss"), size=(0.14, 0.3), hmul=(0.4, 0.8)):
    """Eclats de pierre au pied : petits blocs (x, z) ou (x, z, s), hauteur = s x hmul."""
    out = []
    for p_ in pts:
        x, z = p_[0], p_[1]
        s = p_[2] if len(p_) > 2 else rng.uniform(*size)
        sz = s * rng.uniform(0.7, 1.1)
        h = max(2 * P, s * rng.uniform(*hmul))
        mm = rng.choice(mat) if isinstance(mat, tuple) else mat
        out.append(m.box(bone, m.uniq(name), snap(x - s / 2, P / 2), 0.0, snap(z - sz / 2, P / 2), snap(x + s / 2, P / 2),
                         snap(h, P / 2), snap(z + sz / 2, P / 2), mm))
    return out


def fallen_block(m, name, c, s, yaw=0.0, tilt=0.0, mat="rock", bone=None):
    """Bloc tombe pose de travers : boite (s) dont le dessous touche le sol, tournee de yaw (autour de y) puis
    inclinee de tilt (autour de x) ; groupe rigide a lui seul."""
    bone = bone or m.root
    g = m.uniq("grp_" + name)
    x, y, z = c
    R = _ry(yaw) @ _rx(tilt)
    half = np.array(s, float) / 2
    low = min((R @ (half * np.array([a, bb, cc])))[1] for a in (-1, 1) for bb in (-1, 1) for cc in (-1, 1))
    yc = y + 0.002 - low
    m.set_group(g)
    b = m.box(bone, m.uniq(name), x - half[0], yc - half[1], z - half[2], x + half[0], yc + half[1], z + half[2], mat)
    m.set_group(None)
    m.group_rot[g] = [(R, (x, yc, z))]
    return b


def rotate_group(m, g, R, pivot, ground=0.002):
    """Tourne le groupe rigide g (R autour de pivot) a la finition ; si ground n'est pas None, souleve d'abord tout
    le groupe pour que son coin le plus bas, une fois tourne, soit a y = ground (rien sous le sol)."""
    R = np.array(R, float)
    pv = np.array(pivot, float)
    if ground is not None:
        low = None
        for b in m.boxes:
            if b.group != g:
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        y = (pv + R @ (c + half * np.array([sx, sy, sz]) - pv))[1]
                        low = y if low is None else min(low, y)
        if low is not None:
            lift = ground - low
            for b in m.boxes:
                if b.group == g:
                    b.lo[1] += lift
                    b.hi[1] += lift
            pv = pv + np.array([0.0, lift, 0.0])
    m.group_rot[g] = [(R, tuple(pv))]


def ivy(m, bone, name, top, L, key="+z", w=0.46, rng=None, mat=None):
    """Lierre pendant (PLAN) accroche en top."""
    return vine_plane(m, bone, m.uniq(name), top, L, key, w=w, mat=mat, rng=rng)


def ivy_patch(m, bone, name, b, key, a0, a1, ytop, h, off=P, mat=None):
    """Nappe de lierre (PLAN) devant la face laterale `key` de la boite b, de a0 a a1 (le long de la face), du haut
    ytop sur h."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    p_ = (b.hi[k] if s > 0 else b.lo[k]) + s * off
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k] = hi[k] = p_
    lo[along], hi[along] = a0, a1
    lo[1], hi[1] = ytop - h, ytop
    mat = mat or ("ivy_patch_%d" % (zlib.crc32(name.encode()) % 2))
    return m.plane(bone, m.uniq(name), lo, hi, key, mat)


def grass(m, bone, name, pts, rng, mats=("grass_0", "grass_1", "grass_2"), h=(0.22, 0.34)):
    for i, p_ in enumerate(pts):
        hh = p_[2] if len(p_) > 2 else rng.uniform(*h)
        tuft(m, bone, "%s_%d" % (name, i), (p_[0], 0.0, p_[1]), hh, rng, mat=mats, n=2 if hh < 0.25 else 3)


def barrel(m, bone, name, c, h, R, lid=True, top_y=None):
    """Tonneau debout (base au centre c = (x, y, z)) : prisme octogonal de 3 boites (douelles cerclees etirees sur
    chaque face), fond en planches cercle ; cerclages de fer en relief (2 anneaux de 3 boites)."""
    x, y, z = c
    out = []
    side = "barrel_side"
    top = "barrel_top" if lid else "wood_end"
    for i, (hx, hz, dy) in enumerate(((R, R * 0.5, -P / 2), (R * 0.5, R, -P), (R * 0.84, R * 0.84, 0.0))):
        out.append(m.box(bone, m.uniq("%s_%d" % (name, i)), x - hx, y, z - hz, x + hx, y + h + dy, z + hz,
                         {"all": side, "+y": top if i == 2 else "wood_end", "-y": "wood_end"}))
    for yb in (y + h * 0.17, y + h * 0.7):          # (le cercle du haut reste loin du fond : pas de dessus confondus)
        for i, (hx, hz) in enumerate(((R, R * 0.5), (R * 0.5, R), (R * 0.84, R * 0.84))):
            o = P / 2
            out.append(m.box(bone, m.uniq("%s_cercle_%d" % (name, i)), x - hx - o, yb + i * P / 4, z - hz - o,
                             x + hx + o, yb + 2 * P + i * P / 4, z + hz + o, "iron_s"))
    return out


def crate(m, bone, name, x0, y0, z0, x1, y1, z1, lid=True):
    """Caisse de planches : flancs encadres, dessus en planches (ou ouvert : fond sombre)."""
    return m.box(bone, m.uniq(name), x0, y0, z0, x1, y1, z1,
                 {"all": "crate_side", "+y": "crate_top" if lid else "rock_dark", "-y": "crate_top"})


def sack(m, bone, name, c, w, h, d, lean=0.05):
    """Sac de toile rond et affaisse : 8 gradins (fond, panse large qui deborde vers l'avant, epaules qui se
    resserrent et penchent de `lean` vers +x), coins abattus (croix de boites) sur les gradins larges, col fronce
    (sack_tie), lien de corde en relief avec un bout qui pend devant, collerette evasee et dechiree au sommet."""
    x, y, z = c
    out = []
    # (bas, haut, largeur, profondeur, decalage x, decalage z) en fractions de w, h, d
    prof = ((0.0, 0.06, 0.88, 0.86, 0.0, 0.03), (0.06, 0.16, 0.97, 0.96, 0.0, 0.04), (0.16, 0.5, 1.0, 1.0, 0.01, 0.04),
            (0.5, 0.6, 0.95, 0.94, 0.02, 0.03), (0.6, 0.67, 0.83, 0.81, 0.04, 0.02), (0.67, 0.72, 0.62, 0.6, 0.06, 0.01),
            (0.72, 0.77, 0.42, 0.41, 0.08, 0.0))
    for i, (a, b, fw, fd_, ox, oz) in enumerate(prof):
        cx, cz = x + w * ox * lean / 0.05 * 0.5, z + d * oz
        cut = 0.78 if fw >= 0.83 else 1.0
        out.append(m.box(bone, m.uniq("%s_%d" % (name, i)), cx - w * fw / 2, y + h * a, cz - d * fd_ * cut / 2,
                         cx + w * fw / 2, y + h * b, cz + d * fd_ * cut / 2, "burlap"))
        if cut < 1.0:                                   # coins abattus : boite en croix un peu plus basse
            out.append(m.box(bone, m.uniq("%s_%dc" % (name, i)), cx - w * fw * cut / 2, y + h * a + (P / 2 if i else 0),
                             cz - d * fd_ / 2, cx + w * fw * cut / 2, y + h * b - P / 2, cz + d * fd_ / 2, "burlap"))
    nx = x + w * 0.1 * lean / 0.05 * 0.5
    out.append(m.box(bone, m.uniq("%s_col" % name), nx - w * 0.14, y + h * 0.77, z - d * 0.14, nx + w * 0.14, y + h * 0.88,
                     z + d * 0.14, {"all": "sack_tie", "+y": "burlap"}))
    out.append(m.box(bone, m.uniq("%s_lien" % name), nx - w * 0.17, y + h * 0.79, z - d * 0.17, nx + w * 0.17,
                     y + h * 0.84, z + d * 0.17, "cord"))
    out.append(m.box(bone, m.uniq("%s_lien_bout" % name), nx + w * 0.05, y + h * 0.66, z + d * 0.17,
                     nx + w * 0.05 + 1.5 * P, y + h * 0.82, z + d * 0.17 + 1.5 * P, "cord"))
    out.append(m.box(bone, m.uniq("%s_collerette" % name), nx - w * 0.24, y + h * 0.88, z - d * 0.21, nx + w * 0.21,
                     y + h * 0.96, z + d * 0.24, "burlap"))
    out.append(m.box(bone, m.uniq("%s_pointe" % name), nx - w * 0.12, y + h * 0.97, z - d * 0.1, nx + w * 0.08, y + h,
                     z + d * 0.12, "burlap"))
    return out


def helmet(m, bone, name, c, R, h):
    """Heaume pose, visiere vers +z : corps octogonal (visiere a fentes des yeux et trous d'aeration sur la face
    avant), bandeau de fer rivete a la base du dome, dome arrondi en 4 gradins (croix de boites, coins abattus),
    arete sommitale, renfort vertical et rivets en relief."""
    x, y, z = c
    out = []
    for i, (hx, hz, dy) in enumerate(((R, R * 0.64, -P / 2), (R * 0.64, R, 0.0), (R * 0.88, R * 0.88, -P))):
        out.append(m.box(bone, m.uniq("%s_%d" % (name, i)), x - hx, y, z - hz, x + hx, y + h + dy, z + hz,
                         {"all": "helm_side", "+z": "helm_face" if i == 1 else "helm_side", "+y": "steel"}))
    yb = y + h - 0.08
    o = P / 2
    for i, (hx, hz) in enumerate(((R, R * 0.64), (R * 0.64, R), (R * 0.88, R * 0.88))):
        out.append(m.box(bone, m.uniq("%s_bandeau_%d" % (name, i)), x - hx - o, yb + i * P / 2, z - hz - o, x + hx + o,
                         yb + 0.07 + i * P / 2, z + hz + o, "steel_s"))
    yt = y + h - P
    tiers = ((0.94, 0.62, 0.15), (0.8, 0.52, 0.27), (0.62, 0.4, 0.36), (0.36, 0.36, 0.42))
    for k, (a, b, top) in enumerate(tiers):
        pairs = ((a, b), (b, a)) if a != b else ((a, a),)
        for q, (hx, hz) in enumerate(pairs):
            out.append(m.box(bone, m.uniq("%s_dome_%d" % (name, k)), x - R * hx, yt, z - R * hz, x + R * hx,
                             y + h + h * top - q * P / 2, z + R * hz, {"all": "helm_side", "+y": "steel"}))
    out.append(m.box(bone, m.uniq("%s_arete" % name), x - P, y + h * 1.3, z - R * 0.55, x + P, y + h * 1.46,
                     z + R * 0.55, "steel_s"))
    out.append(m.box(bone, m.uniq("%s_renfort" % name), x - 1.5 * P, y + h * 0.06, z + R, x + 1.5 * P, y + h * 0.5,
                     z + R + P, "steel_s"))
    zr = z + R + o
    for k, (rx, ry) in enumerate(((-0.4, yb + 0.02), (0.4, yb + 0.02), (-0.42, y + h * 0.08), (0.42, y + h * 0.08))):
        z0 = zr if ry > y + h * 0.5 else z + R
        out.append(m.box(bone, m.uniq("%s_rivet" % name), x + R * rx - 0.75 * P, ry, z0, x + R * rx + 0.75 * P,
                         ry + 1.5 * P, z0 + P / 2 + P / 4, "steel_s"))
    return out


FER_SHAPE = {"fer_losange": "losange"}


def spear(m, bone, name, base, L, shaft="wood_v", head=0.62, mat="fer_losange"):
    """Lance debout (a tourner en groupe), pointe en (x, y + L, z) :
    - talon de fer, hampe 2 px, LIGATURE de cuir enroulee sous le collet ;
    - COLLET de laiton (liseré) et DOUILLE d'acier OCTOGONAUX en croix (deux boites croisees, hauteurs decalees de
      1/32 : aucune face confondue), bague etroite a la bouche de la douille ;
    - FER ACERE en losange / feuille : deux PLANS croises a 90 degres (cut_*, decoupe alpha 0/255, acier clair a
      nervure centrale, liseré sombre) ; leur collet entre dans la douille. head = hauteur des plans du fer.
    Renvoie les boites."""
    x, y, z = base
    W, H = MATERIALS[mat][0], MATERIALS[mat][1]
    tn = BLADE_SHAPES[FER_SHAPE[mat]][3]
    wf = head * W / H
    yt = y + L
    yp0 = yt - head                      # bas des plans (collet noye dans la douille)
    yb0 = yt - head * tn                 # base de la lame
    ys1 = yb0 - P / 2                    # bouche de la douille
    yd1 = ys1 - 0.035                    # haut du corps de la douille (bague au-dessus)
    yd0 = yd1 - 0.17
    yc0 = yd0 - 0.07                     # collet (liseré) : yc0 .. yd0
    yl1 = yc0                            # ligature (contre le collet)
    yl0 = yl1 - 0.16
    e = 1.0 / 32
    out = [m.box(bone, m.uniq("%s_talon" % name), x - 1.25 * P, y, z - 1.25 * P, x + 1.25 * P, y + 0.06, z + 1.25 * P,
                 "iron_s"),
           m.box(bone, m.uniq("%s_hampe" % name), x - P, y + 0.06, z - P, x + P, yc0 + 0.03, z + P,
                 {"all": shaft, "+y": "wood_end", "-y": "wood_end"}),
           m.box(bone, m.uniq("%s_ligature" % name), x - 1.35 * P, yl0, z - 1.35 * P, x + 1.35 * P, yl1, z + 1.35 * P,
                 {"all": "ligature", "+y": "wood_end", "-y": "wood_end"})]
    for k, (a, b) in enumerate(((1.85, 1.55), (1.55, 1.85))):
        out.append(m.box(bone, m.uniq("%s_collet" % name), x - a * P, yc0 + k * 0.6 * e, z - b * P, x + a * P,
                         yd0 - k * 0.6 * e, z + b * P, {"all": "collet", "+y": "brass", "-y": "brass"}))
    for k, (a, b) in enumerate(((1.4, 1.0), (1.0, 1.4))):
        out.append(m.box(bone, m.uniq("%s_douille" % name), x - a * P, yd0 + k * e, z - b * P, x + a * P, yd1 - k * e,
                         z + b * P, {"all": "douille", "+y": "steel_s", "-y": "steel_s"}))
    out.append(m.box(bone, m.uniq("%s_bague" % name), x - 0.75 * P, yd1, z - 0.75 * P, x + 0.75 * P, ys1, z + 0.75 * P,
                     {"all": "douille", "+y": "steel_s"}))
    out.append(m.plane(bone, m.uniq("cut_%s_fer" % name), (x - wf / 2, yp0, z), (x + wf / 2, yt, z), "+z", mat))
    out.append(m.plane(bone, m.uniq("cut_%s_fer_x" % name), (x, yp0, z - wf / 2), (x, yt, z + wf / 2), "+x", mat))
    return out


def shield(m, bone, name, c, w, h, th=0.09):
    """Bouclier rectangulaire peint (couleur du tissu) : planche avant a ecu peint, bords recourbes en arriere,
    umbo de fer, ceinture de cuir derriere ; centre c = milieu du bas, face vers +z."""
    x, y, z = c
    out = [m.box(bone, m.uniq("%s_ecu" % name), x - w / 2 + 0.06, y, z - th / 2, x + w / 2 - 0.06, y + h, z + th / 2,
                 {"all": "iron_s", "+z": "shield_face", "-z": "wood_v"})]
    for sd in (-1, 1):
        x0, x1 = sorted((x + sd * (w / 2 - 0.06), x + sd * w / 2))
        out.append(m.box(bone, m.uniq("%s_bord" % name), x0, y + 0.04, z - th / 2 - 0.05, x1, y + h - 0.04, z + th / 2 - 0.03,
                         {"all": "iron_s", "-z": "wood_v"}))
    out.append(m.box(bone, m.uniq("%s_umbo" % name), x - 0.07, y + h * 0.46, z + th / 2, x + 0.07, y + h * 0.46 + 0.14,
                     z + th / 2 + 0.05, "gold"))
    out.append(m.box(bone, m.uniq("%s_sangle" % name), x - w * 0.32, y + h * 0.4, z - th / 2 - 0.04, x + w * 0.32,
                     y + h * 0.4 + 0.08, z - th / 2, "log_v"))
    return out


def pole_h(m, bone, name, x0, x1, y, z, th=0.13, caps=True, ropes=()):
    """Perche horizontale (le long de x) a embouts de laiton et liens de corde aux points `ropes` (x)."""
    out = [beam(m, bone, name, x0, y - th / 2, z - th / 2, x1, y + th / 2, z + th / 2)]
    if caps:
        for xa, xb in ((x0 - P / 2, x0 + 0.08), (x1 - 0.08, x1 + P / 2)):
            out.append(m.box(bone, m.uniq(name + "_embout"), xa, y - th / 2 - P / 2, z - th / 2 - P / 2, xb,
                             y + th / 2 + P / 2, z + th / 2 + P / 2, "brass"))
    for xr in ropes:
        out.append(m.box(bone, m.uniq(name + "_lien"), xr - 0.045, y - th / 2 - P / 2, z - th / 2 - P / 2, xr + 0.045,
                         y + th / 2 + P / 2, z + th / 2 + P / 2, "rope"))
    return out


def banner(m, bone, name, x0, x1, ytop, z, length, mat, lanes=3, yaw=9.0):
    """Banniere en lanes verticales (PLANS decoupes, plis en zigzag de +-yaw degres) pendue sous ytop, dans le plan
    x-y a la profondeur z ; mat = sprite de banniere (bas dechire en alpha 0). A mettre dans un os wave_<n> au pivot
    (centre, ytop, z)."""
    W = (x1 - x0) / lanes
    out = []
    for i in range(lanes):
        a = yaw if i % 2 == 0 else -yaw
        wl = W / math.cos(math.radians(abs(a)))
        cx = x0 + W * (i + 0.5)
        sub = "%s_%dof%d" % (mat, i, lanes) if lanes > 1 else mat
        out.append(m.rplane(bone, m.uniq("cut_%s" % name), (cx, ytop - length / 2, z), _ry(a), wl, length, sub))
    return out


# ---------------------------------------------------------------- planche de comparaison
def board(model, name, yaw=-18.0, pitch=16.0, label="", variants=False):
    A = atlas()
    tex = A.arr[VAR]
    ref = Image.open(os.path.join(REF_DIR, "bataille_%02d.png" % CELLS[name])).convert("RGB")
    H = 440
    rs = H / ref.height
    ref = ref.resize((int(ref.width * rs), H), Image.LANCZOS)
    W = 640
    cm = cam(model, yaw, pitch, fov=17.0)
    main = render(model, tex, W, H, **cm)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    w2, h2 = 310, 250
    rows = [[("face ortho", render(model, tex, w2, h2, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
             ("profil droit", render(model, tex, w2, h2, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
             ("3/4 dos", render(model, tex, w2, h2, **cam(model, 150, 22))),
             ("dessus", render(model, tex, w2, h2, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]]
    if variants:
        w3, h3 = 206, 170
        cm3 = cam(model, yaw, pitch, fov=17.0)
        rows.append([(v, render(model, A.arr[v], w3, h3, **cm3)) for v in VARIANTS])
    Wt = max(ref.width + W + 24, 4 * (w2 + 8) + 8)
    Ht = 24 + H + 8 + sum(max(im.size[1] for _t, im in row) + 24 for row in rows) + 8
    sh = Image.new("RGB", (Wt, Ht), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + H + 8
    for row in rows:
        ww = row[0][1].size[0]
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (ww + 8), y + 16))
            dr.text((12 + k * (ww + 8), y + 2), t, fill=(235, 225, 200))
        y += max(im.size[1] for _t, im in row) + 24
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light=0, required=(), variants=False, yaw=-18.0, pitch=16.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", max_cubes=400, hole_passes=12, nogrow=()):
    """resolve (+ groupes tournes) + fix_rot + fix_holes, export du .bbmodel (et copie blockbench/), descripteurs
    (6 couleurs si variants), icones, audit des 6 atlas, planche de comparaison."""
    for b in m.boxes:                     # dessous poses au sol : jamais vus (pas de face, pas de conflit au sol)
        if b.rot is None and b.plane is None and b.group not in m.group_rot and b.lo[1] < 1e-6:
            b.faces["-y"] = None
    m.resolve(verbose=verbose)
    if m.group_rot:
        m._cull()
        m.apply_groups()
        m.resolve(verbose=verbose)
    fix_rot(m)
    if hole_passes:
        fix_holes(m, passes=hole_passes, nogrow=nogrow)
        fix_rot(m, verbose=False)
    m._cull()
    for b in list(m.boxes):              # boites entierement cachees : retirees
        if all(b.faces[k] is None or k in b.culled for k in KEYS):
            m.remove(b)
    A = m.atlas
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
    spts = np.vstack([f["corners"] for f in faces if not DA.is_cut(f["el"])])
    slo, shi = spts.min(0), spts.max(0)
    lo = np.maximum(lo, slo - 0.5)
    hi = np.minimum(hi, shi + 0.5)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    vlist = VARIANTS if variants else (VAR,)
    if write:
        for v in vlist:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s.png" % (ATLAS_NAME, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if variants:
                data["variant"] = v
            stem = "%s_%s" % (m.name, v) if variants else m.name
            p = os.path.join(ASSETS, "bataille/%s.json" % stem)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s.png" % stem),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch)
    print("%s: %d cubes, etendue %s, %d colliders, light %d" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes)
    rep["extent"] = ext
    board(model, m.name, yaw=yaw, pitch=pitch, variants=variants,
          label=label or ("audit (6 atlas): %d defaut(s), %d cubes (%d plans)" % (rep["defects"], rep["cubes"], rep["planes"])))
    return model, rep


GENERATORS = ("ruine_batiment", "entree_ruine", "mur_effondre", "stock_ravitaillement", "ratelier_armes", "tas_gravats")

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
    print("GROUPE C (bataille) : DEFAUTS TOTAUX = %d" % total)
