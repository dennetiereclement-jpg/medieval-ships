"""Bibliotheque du GROUPE P des TENTES DE GUERRE FONCTIONNELLES (1.41.0) : forge et cuisine, 3 etats chacune.

    bataille_tente_forge_<etat>, bataille_tente_cuisine_<etat> (etat = intacte, endommagee, detruite)
    13 variantes par etat : rouge, bleu, vert, beige, noir, blanc, faction1 .. faction7
    (generateurs tools/bataille/generate_bataille_tente_<type>.py ; tout le groupe : python3 tools/bataille/batlib_p.py all)

Copie adaptee de tools/bataille/batlib_j.py (serie 2, groupe J : forge de campagne -- foyer de pierre, lueur
orange cuite, enclume, flammes en images flip_, etincelles fx_spark, bois dore, lanternes, resolveur, audit, planches,
icones), completee par :
  * les TOILES DE TENTE (plis, coutures doubles, bandes de renfort, ourlets a galon, salissures, suie, trous ourles,
    brulures, lambeaux) en un seul peintre parametre (_canvas) : versions dessus / dessous (dans l'ombre, meme
    decoupe) et versions ENDOMMAGEE (grands trous alpha 0, brulures) / DETRUITE (lambeaux) ;
  * le piquet a bout taille et les haubans de tools/bataille/batlib_i.py (vrais cordages tendus jusqu'aux piquets) ;
  * la marmite de fonte, la chaine et la suie de tools/bataille/batlib_d.py (cuisine) ;
  * des primitives propres au groupe : soufflet de forge, meule, mannequin d'armure (plastron, heaume), lames en
    reparation, chaudron suspendu (sway_), legumes, fromages, ustensiles (louche, couteaux), etageres.

FACTIONS (section D / E du brief 1.41) : en plus des 6 atlas de couleur (bataille_p_<couleur>.png, MEME disposition),
le groupe ecrit
  * textures/entity/bataille_p_faction.png : le meme atlas dont les TISSUS sont en NIVEAUX DE GRIS (le reste --
    bois, fer, pierre, flammes -- identique aux atlas de couleur) ;
  * textures/entity/bataille_p_masque.png (meme taille) : rouge pur (255,0,0) = couleur PRINCIPALE, vert pur = couleur
    SECONDAIRE, bleu pur = GALON / or, jaune pur (255,255,0) = emplacement de BLASON (carre de 32 x 32 texels,
    materiau "blason"), transparent (0,0,0,0) ailleurs (texel garde tel quel).
  Teinte attendue cote client : couleur = gris / 255 x couleur de la faction (multiplication, canal par canal) ; le
  blason (32 x 32) est copie tel quel dans le carre jaune. Les icones et les planches des variantes faction1..7 sont
  rendues avec les palettes generiques de la section E et un blason provisoire dessine ici (croix, chevron, etoile,
  tour, soleil, vague, couronne). Le masque est calcule (pas dessine a la main) : l'atlas de faction est repeint avec
  une palette d'essai ou SEULES les cles d'une classe changent (principale / secondaire / galon) ; les texels qui
  changent appartiennent a cette classe.

DESCRIPTEURS (39 par type : 3 etats x 13 variantes, bataille/bataille_tente_<type>_<etat>_<variante>.json) : comme la
serie 2 (model, texture, decor, extent, colliders, light, group, variant) + "npc" [{pos, yaw, role}] (pieds du PNJ,
yaw Minecraft : 0 = +z, 90 = -x, 180 = -z, 270 = +x), "anvil" [[x0, y0, z0, x1, y1, z1]] (forge intacte /
endommagee : zone de clic de la grande enclume), "faction" {"mask", "emblems": [[u0, v0, u1, v1]] (texels de l'atlas),
"slot": n} (variantes faction<n> seulement, texture textures/entity/bataille_p_faction.png). Les trois etats d'un type
ont la MEME emprise (extent) : la plus grande des trois.

ZONES DE LUMIERE CUITE (sous BASE_ROWS) : une zone (x, y, largeur, hauteur) par tente eclairee (intacte et
endommagee) ; les materiaux de tissu ne sont jamais cuits (le masque reste exact).

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur, l'entree), +x = droite vue de face.

AUDIT (zero defaut exige, sur les SEPT atlas rendus : 6 couleurs + faction) : celui de batlib_j (paires de faces
paralleles a moins de 1/64 dans chaque image des familles flip_*, cubes < 1/64 sauf plans a une face, texels alpha hors
{0, 255}, faces pleines sur texels transparents, trous parasites, contrat d'animation, <= 900 cubes, bornes <= 12
blocs) ; la geometrie est auditee une fois (identique pour les sept), les controles de texture sur chaque atlas ; les
sept atlas ont la meme couche alpha ; le masque ne contient que les 4 couleurs pures et du transparent.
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
import forgelib_deco as fd  # noqa: E402  (Painter, Bone, Box, Model)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)
import pointes_dja as PT  # noqa: E402  (pointes 1.40.1 : fers, empennages, lames effilees communs D / J / A)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out141")
GROUP = "p"
ATLAS = "bataille_p"
COLOURS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
VARIANTS = COLOURS                 # atlas de couleur fixes
FACTION = "faction"                # atlas aux tissus en niveaux de gris
ATLASES = COLOURS + (FACTION,)     # les sept atlas rendus (et audites)
FACTIONS = tuple("faction%d" % n for n in range(1, 8))
ALL_VARIANTS = COLOURS + FACTIONS  # les 13 variantes d'un etat
STATES = ("intacte", "endommagee", "detruite")
REF_VARIANT = "rouge"              # texture embarquee dans le .bbmodel (Blockbench)
TEX = 1024
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
SAFE_GAP = MIN_GAP * 1.12      # marge du resolveur (arrondis des rotations a 1e-4 px)
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke", "spark")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")
FLIP_RE = re.compile(r"^flip_(.+)_f(\d{1,3})$")

# ---------------------------------------------------------------- palette neutre (relevee sur bataille.png)
_PAL = dict(
    wood="7a5634", wood_l="a27a4a", wood_d="3e2a16", wood_g="7a6a52",
    crate="6a4828", crate_l="94693c", crate_d="352210",
    bark="8c6a40", bark_l="b48e58", bark_d="4a3420",
    moss="7e9c34", moss_l="aac24e", moss_d="465e1c", moss_h="d2dc6a",
    stone="7c7a76", stone_l="a6a39c", stone_d="4c4a46", mortar="34322e",
    dirt="5a4230", dirt_l="7a5c40", dirt_d="33251a",
    iron="5c5852", iron_l="8e8880", iron_d="302c28", rust="8a5226", rust_l="b06a30",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    linen="d8d2c2", linen_l="f0ece2", linen_d="a49c8a", blood="7e1812", blood_l="a8261c",
    wool="7a2a22", wool_l="9c3a2e", wool_d="481410",
    steel="aeb2b6", steel_l="e2e6e8", steel_d="62666a",
    ash="7a7670", ash_l="a8a49c", ash_d="3c3a36", char="2c2622", char_l="524840",
    gl="ffe08a", g="ffb43c", gd="d0741a", gw="fff6d0",
    paper="e2d4b0", paper_d="b09a70", ink="5a3e22", map_g="8a9a5a", map_b="6a7e8e",
    gold="d8a83a", gold_l="f4d070", gold_d="8a5c18", brass="b8782c", brass_l="dca050", brass_d="6e4416",
    flower="b8282c",
)
V = {k: rgb(c) for k, c in _PAL.items()}

# ---------------------------------------------------------------- les 6 couleurs de tissu (section B du brief 1.39)
_FAB = {
    #        base      light     dark      tres sombre
    "rouge": ("7a1c1c", "a8322a", "4c1010", "2c0808"),
    "bleu": ("22345e", "3c548a", "141f3a", "0a1122"),
    "vert": ("4b5a2c", "6c7e42", "2e3818", "1a200c"),
    "beige": ("b9a37b", "d8c69e", "86724e", "56462c"),
    "noir": ("232020", "443d3a", "141212", "0a0909"),
    "blanc": ("d2c9b2", "ede6d4", "a0957c", "6a6250"),
}
_RED_X = ("a8201c", "cc3a2c", "661010")         # croix rouge
_WHITE_X = ("e4ded0", "f6f2ea", "b0a898")       # croix blanche (sur « rouge »)
_EMB = ("e6dcc2", "f8f0dc", "a89c80", "d8a83a", "8a5c18")       # lames creme, garde or
_EMB_D = ("7a5a1a", "9a7428", "4a3410", "5a3e0c", "3a2606")     # or fonce (beige, blanc)
_TRIM = ("d8a83a", "f4d070", "8a5c18")                          # galon dore (6 couleurs)
# atlas de faction : tissus en niveaux de gris (teinte client = gris / 255 x couleur de la faction)
_GREY = {"main": (212, 246, 146, 84), "sec": (228, 252, 170, 112), "trim": (226, 255, 150)}
# palettes d'essai du masque : une seule classe change
_PROBE = {"main": ((250, 6, 6), (244, 12, 12), (236, 20, 20), (228, 28, 28)),
          "sec": ((6, 250, 6), (12, 244, 12), (20, 236, 20), (28, 228, 28)),
          "trim": ((6, 6, 250), (12, 12, 244), (20, 20, 236))}
# section E du brief 1.41 : principale / secondaire / galon ; blason provisoire
FACTION_PAL = {1: ("8b1a1a", "e8d9a8", "d4a017", "croix"), 2: ("1d3b6e", "c9ced6", "c0c0c0", "chevron"),
               3: ("2f5d2a", "e0d7b5", "b8860b", "etoile"), 4: ("4a2a5e", "d8c8e0", "d4a017", "tour"),
               5: ("6b4a1e", "e9d8a6", "8b0000", "soleil"), 6: ("0f4c5c", "e6e1cf", "d4a017", "vague"),
               7: ("2b2b2b", "b33a3a", "d4a017", "couronne")}
MASK_RGB = {"main": (255, 0, 0), "sec": (0, 255, 0), "trim": (0, 0, 255), "emblem": (255, 255, 0)}


def fabric(v, probe=None):
    """Palette de tissu de la variante v (une des 6 couleurs, ou FACTION = niveaux de gris) ; probe = classe dont les
    cles prennent une couleur d'essai (calcul du masque)."""
    if v == FACTION:
        b, l, d, dd = ((x, x, x) for x in _GREY["main"])
        s, sl, sd, sdd = ((x, x, x) for x in _GREY["sec"])
        t, tl, td = ((x, x, x) for x in _GREY["trim"])
        e = tuple(rgb(c) for c in _EMB)
        x = tuple(rgb(c) for c in _RED_X)
    else:
        b, l, d, dd = (rgb(c) for c in _FAB[v])
        sc = _FAB["beige" if v == "blanc" else "blanc"]
        s, sl, sd, sdd = (rgb(c) for c in sc)
        t, tl, td = (rgb(c) for c in _TRIM)
        e = tuple(rgb(c) for c in (_EMB_D if v in ("beige", "blanc") else _EMB))
        x = tuple(rgb(c) for c in (_WHITE_X if v == "rouge" else _RED_X))
    if probe == "main":
        b, l, d, dd = _PROBE["main"]
    elif probe == "sec":
        s, sl, sd, sdd = _PROBE["sec"]
    elif probe == "trim":
        t, tl, td = _PROBE["trim"]
    return dict(base=b, light=l, dark=d, dd=dd, sec=s, sec_l=sl, sec_d=sd, sec_dd=sdd, g=t, g_l=tl, g_d=td,
                x=x[0], x_l=x[1], x_d=x[2], e=e[0], e_l=e[1], e_d=e[2], eh=e[3], eh_d=e[4], variant=v)


F = fabric(REF_VARIANT)       # palette de tissu en cours (changee par Atlas pour chaque atlas)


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


def _mud(p, n, top=False):
    """Taches de boue sombre (bas des poteaux, caisses)."""
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top:
            j = rng.randrange(max(1, p.h // 4))
        r = rng.randint(1, 2)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.7:
                    c = mix(p.get((i + di) % p.w, (j + dj) % p.h), V["dirt_d"], 0.45)
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 5))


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
    _mud(p, 2)


def p_planks_v(p):
    _boards(p, V["wood"], V["wood_l"], V["wood_d"], False)
    _mud(p, 2)


def p_crate(p):
    _boards(p, V["crate"], V["crate_l"], V["crate_d"], True, (4, 4, 5), nails=True)
    _mud(p, 3)


def p_crate_v(p):
    _boards(p, V["crate"], V["crate_l"], V["crate_d"], False, (4, 4, 5))
    _mud(p, 3)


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


def p_beam_v(p):
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], False)


def p_bark(p):
    """Perche ecorcee claire (poteaux de tente) : fibres verticales, fentes sombres, plaques claires, nœuds."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        base = V["bark"] if (i // 3) % 2 else mix(V["bark"], V["bark_l"], 0.35)
        for j in range(p.h):
            c = shade(base, 1.0 + 0.1 * math.sin(j * 0.35 + ph))
            if i % 5 == 4 and (j + int(ph * 3)) % 9 < 6:
                c = V["bark_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 4):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 6)):
            p.put(i, j + d, V["bark_l"] if d == 0 else mix(V["bark"], V["bark_l"], 0.5))
    for _ in range(6):                      # noeuds
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["bark_d"])
        p.put(i + 1, j, mix(V["bark_d"], V["bark"], 0.5))
        p.put(i, j + 1, mix(V["bark_d"], V["bark"], 0.5))
    _mud(p, 2)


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
    _specks(p, [V["moss"], V["moss_d"]], 10)


def p_block(p):
    """Pierre biseautee (image etiree) : pierres du foyer, rochers."""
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
    _specks(p, [V["moss_h"], V["dirt"]], 12)


def p_iron(p):
    """Fer noirci : plaques sombres, rouille en taches et coulures, rivets clairs."""
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(14):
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


def p_fabric(p):
    """Tissu OPAQUE de la couleur (toile roulee, noeuds, rubans) : trame, plis, taches."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            f = math.sin(i * 0.45) * 0.5 + 0.5
            c = mix(F["base"], F["light"], 0.4 * f)
            if f < 0.15:
                c = mix(F["base"], F["dark"], 0.4)
            if (i + j) % 2 == 0:
                c = shade(c, 0.96)
            p.put(i, j, p.jit(c, 3))
    for _ in range(8):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for di in range(-2, 3):
            for dj in range(-1, 2):
                if rng.random() < 0.6:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(mix(F["dark"], V["dirt"], 0.3), 4))


def p_linen(p):
    """Lin blanc sale (draps, bandages, matelas) : trame fine, taches de sang seche."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["linen"] if (i + j) % 3 else mix(V["linen"], V["linen_d"], 0.3)
            if j % 4 == 0:
                c = mix(c, V["linen_l"], 0.4)
            p.put(i, j, p.jit(c, 4))
    for _ in range(5):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for di in range(-1, 2):
            for dj in range(-1, 2):
                if rng.random() < 0.55:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(V["blood"], 6))


def p_wool(p):
    """Couverture de laine (lit du camp de soins) : rayures, trame."""
    for j in range(p.h):
        for i in range(p.w):
            c = V["wool"] if (j // 3) % 4 else V["wool_l"]
            if (i + j) % 2:
                c = shade(c, 0.93)
            p.put(i, j, p.jit(c, 4))


def p_ash(p):
    p.cells(V["ash"], V["ash_l"], V["ash_d"], 2, 2, 10, 0.35, 0.3)
    _specks(p, [V["char"], V["char_l"], V["ash_l"]], 40)


def p_char(p):
    """Bois carbonise : craquelures, aretes de cendre, braises."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["char"] if (i // 3 + j // 2) % 3 else V["char_l"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(30):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["ash"])
        p.put(i + 1, j, V["ash_d"])
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["gd"])


def p_paper(p):
    """Parchemin : lignes d'encre, bords jaunis."""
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


def p_map(p):
    """Carte de campagne : parchemin, cotes, riviere, foret, fleches d'encre et croix rouge."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            c = mix(V["paper"], V["paper_d"], 0.25 * (abs(i - w / 2) / (w / 2) + abs(j - h / 2) / (h / 2)))
            p.put(i, j, p.jit(c, 4))
    y = h // 3
    for i in range(w):                          # riviere
        if i % 3 == 0:
            y = max(1, min(h - 2, y + rng.choice((-1, 0, 1))))
        p.put(i, y, V["map_b"])
    for _ in range(int(w * h / 22)):            # forets
        i, j = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        if p.get(i, j) != V["map_b"]:
            p.put(i, j, V["map_g"])
    for k in range(3):                          # fleches de manoeuvre
        i, j = rng.randrange(2, w - 6), rng.randrange(h // 2, h - 2)
        for d in range(5):
            p.put(i + d, j - d // 2, V["ink"])
        p.put(i + 4, j - 3, V["ink"])
        p.put(i + 3, j - 1, V["ink"])
    cx, cy = int(w * 0.68), int(h * 0.6)
    for d in (-1, 0, 1):
        p.put(cx + d, cy, V["blood_l"])
        p.put(cx, cy + d, V["blood_l"])
    for i in range(w):
        p.put(i, 0, V["paper_d"])
        p.put(i, h - 1, V["paper_d"])
    for j in range(h):
        p.put(0, j, V["paper_d"])
        p.put(w - 1, j, V["paper_d"])


def p_gold(p):
    p.cells(V["gold"], V["gold_l"], V["gold_d"], 2, 2, 10, 0.4, 0.3)


def p_brass(p):
    p.cells(V["brass"], V["brass_l"], V["brass_d"], 2, 2, 8, 0.4, 0.3)


def p_steel(p):
    """Lame : fil clair, gorge sombre au milieu, eclats de rouille."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["steel_l"] if i == 0 else (V["steel_d"] if i == w - 1 else V["steel"])
            if w > 2 and i == w // 2 and 1 < j < h - 2:
                c = mix(V["steel"], V["steel_d"], 0.5)
            p.put(i, j, p.jit(c, 4))
    for _ in range(max(1, h // 6)):
        p.put(p.rng.randrange(w), p.rng.randrange(h), V["rust"])


def p_wax(p):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(mix(rgb("efe2b8"), rgb("c8b07a"), j / p.h), 4))


def p_glow_lantern(p):
    """Vitre de lanterne allumee : verre ambre sombre sur les bords, langue de flamme peinte au milieu (bord orange
    fonce, orange, coeur jaune, pied blanc chaud), montants sombres en haut et en bas."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.6) / (h / 2))
            p.put(i, j, p.jit(mix(mix(V["g"], V["gd"], 0.35), mix(V["gd"], (90, 40, 12), 0.5), min(1, d)), 4))
    _flame(p, ((w / 2.0, w * 0.27, h * 0.72, 0.15),), bottom=h - 3, clear=False)
    for i in range(w):
        p.put(i, 0, mix(V["gd"], (60, 30, 10), 0.6))
        p.put(i, h - 1, mix(V["gd"], (60, 30, 10), 0.6))


def _flame(p, tongues, bottom=None, clear=True):
    """Langues de flamme effilees (cut-out) : tongues = [(cx, demi-largeur, hauteur, penchant)] en px, pied sur la
    rangee bottom. Couches : bord orange fonce, orange, coeur jaune, pied blanc chaud ; pointes plus sombres."""
    w, h = p.w, p.h
    bottom = h - 1 if bottom is None else bottom
    rim = mix(V["gd"], (150, 44, 12), 0.45)
    cols = (rim, V["gd"], V["g"], V["gl"], V["gw"])
    if clear:
        p.clear_all(rim)
    for j in range(h):
        for i in range(w):
            best = -1
            for k, (cx, bw, ht, lean) in enumerate(tongues):
                t = (bottom + 0.5 - (j + 0.5)) / ht
                if t < -0.05 or t > 1.0:
                    continue
                t = max(0.0, t)
                hw = bw * (1 - t) ** 0.85 * min(1.0, (t + 0.18) / 0.34) ** 0.55
                xc = cx + lean * bw * t ** 1.6 + 0.45 * math.sin(t * 5.0 + k * 1.7) * t
                dx = abs(i + 0.5 - xc)
                if dx > hw + 0.15:
                    continue
                q = 1 - dx / max(hw, 0.3)
                lev = 0 if q < 0.3 else (1 if q < 0.5 else (2 if q < 0.72 else 3))
                if lev == 3 and t < 0.32 and q > 0.82:
                    lev = 4
                if t > 0.62:
                    lev = max(0, lev - 1)
                if t > 0.85:
                    lev = 0
                best = max(best, lev)
            if best >= 0:
                p.put(i, j, p.jit(cols[best], 3))


def p_cut_flame(p):
    """Une langue de flamme (bougies, petites flammes du feu)."""
    _flame(p, ((p.w / 2.0, p.w * 0.42, p.h - 0.5, 0.25),))


def p_cut_flames(p):
    """Flamme du feu de camp : grande langue centrale et deux langues laterales plus basses, penchees."""
    w, h = p.w, p.h
    _flame(p, ((w * 0.5, w * 0.3, h - 0.5, 0.1), (w * 0.24, w * 0.19, h * 0.62, -0.7), (w * 0.77, w * 0.2, h * 0.7, 0.6)))


def p_glow_flame(p):
    w, h = p.w, p.h
    for j in range(h):
        t = j / max(1, h - 1)
        for i in range(w):
            c = mix(V["g"], V["gw"], t) if t > 0.3 else mix(V["gd"], V["g"], t / 0.3)
            if i in (0, w - 1):
                c = mix(c, V["gd"], 0.4)
            p.put(i, j, p.jit(c, 5))


def p_glow_ember(p):
    """Braises incandescentes (lit du feu) : rouge sombre, orange, points clairs."""
    for j in range(p.h):
        for i in range(p.w):
            c = V["gd"] if (i * 7 + j * 3) % 5 else V["g"]
            if (i + j * 2) % 7 == 0:
                c = V["gl"]
            p.put(i, j, p.jit(c, 8))


# ---------------------------------------------------------------- tissus decoupes (alpha 0 / 255)
def _inner(c, lmax=46.0, warm=(34, 25, 20), k=0.3):
    """Teinte d'une face INTERIEURE de toile (dans l'ombre) : la luminance est plafonnee a lmax (les tissus clairs
    -- beige, blanc -- s'assombrissent fortement, les sombres a peine), puis melangee a une ombre chaude."""
    lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    f = min(1.0, lmax / max(lum, 1.0))
    d = tuple(int(v * f) for v in c)
    return mix(d, warm, k)


def _ragged_cloth(p, base, light, dark, holes=3, teeth=(3, 9), strips=False, folds=0.45, seed_top=0, sag=0, seed=None,
                  big=0, top_teeth=0, stain=None, nstain=0):
    """Toile dechiree : haut droit (ou affaisse de sag), bas en dents irregulieres (ou longues lanieres), trous ourles
    de sombre, taches. seed : meme decoupe pour plusieurs materiaux (et pour les 6 couleurs). top_teeth : haut aussi
    dechire (toile arrachee). stain = couleur de grandes taches (sang, boue) ; nstain = nombre."""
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
    if top_teeth:
        top = [t + (rng.randint(0, top_teeth) if rng.random() < 0.4 else 0) for t in top]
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
    for _ in range(nstain):
        ci, cj = rng.randrange(w), rng.randrange(h)
        r = rng.uniform(1.5, 3.5)
        for j in range(int(cj - r - 2), int(cj + r * 2 + 2)):
            for i in range(int(ci - r - 1), int(ci + r + 2)):
                d = math.hypot(i - ci, (j - cj) * (0.7 if j > cj else 1.0))
                if d < r + rng.uniform(-0.6, 0.6) and p.alpha(i, j):
                    p.put(i, j, p.jit(mix(stain, p.get(i, j), 0.25), 4))
    for _ in range(int(w * h / 60)):        # taches de boue
        i, j = rng.randrange(w), rng.randrange(h)
        if p.alpha(i, j):
            p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.45), 4))
    return length, top


def _cross(p, cx, cy, arm, th, c, cl, cd, ragged=0.0, pattee=False):
    """Croix (soins / marques) : bras de largeur th, ombree, bords un peu rongés (ragged)."""
    rng = p.rng
    for j in range(cy - arm, cy + arm + 1):
        for i in range(cx - arm, cx + arm + 1):
            dx, dy = abs(i - cx), abs(j - cy)
            wth = th / 2.0 + (0.6 * max(dx, dy) / arm * th / 2.0 if pattee else 0)
            inside = (dx <= wth - 0.5 and dy <= arm) or (dy <= wth - 0.5 and dx <= arm)
            if not inside or not p.alpha(i, j):
                continue
            if ragged and (dx >= arm - 1 or dy >= arm - 1) and rng.random() < ragged:
                continue
            col = cl if (i < cx and j < cy) else (cd if (i > cx and j > cy) else c)
            p.put(i, j, p.jit(col, 4))


def _swords(p, cx, cy, s):
    """Embleme d'epees croisees, pointes en haut : lames de 3 px (fil clair, plat, ombre), garde perpendiculaire de 5 px
    sur 2 rangs, fusee, pommeau 2 x 2 ; contour de 1 px dans le sombre du tissu. s = demi-portee de la lame
    (px), centre du croisement (cx, cy). Ne peint que sur le tissu (les trous restent des trous)."""
    px = {}

    def put(i, j, c, z):
        if not p.alpha(i, j):
            return
        if (i, j) not in px or px[(i, j)][1] <= z:
            px[(i, j)] = (c, z)
    grip = mix(F["eh_d"], (40, 24, 12), 0.55)
    for n, sgn in enumerate((1, -1)):
        z = 2 * n                    # la seconde epee passe devant la premiere
        x0, y0 = cx - sgn * s, cy - s          # pointe (haut)
        for t in range(0, 2 * s + 1):
            i, j = x0 + sgn * t, y0 + t
            put(i, j, F["e_l"] if t < s else F["e"], z)
            if t:
                put(i - sgn, j, F["e"], z)
                put(i, j - 1, F["e_d"], z)
        gx, gy = x0 + sgn * (2 * s + 1), y0 + 2 * s + 1          # centre de la garde
        for d in range(-2, 3):
            put(gx - sgn * d, gy + d, F["eh"], z + 1)
            put(gx - sgn * d + sgn, gy + d, F["eh_d"], z + 1)
        put(gx + sgn, gy + 1, grip, z + 1)
        put(gx + 2 * sgn, gy + 1, mix(grip, (20, 12, 6), 0.4), z + 1)
        for di, dj in ((2, 2), (3, 2), (2, 3), (3, 3)):
            put(gx + sgn * di, gy + dj, F["eh"] if (di, dj) == (2, 2) else F["eh_d"], z + 1)
    edge = mix(F["dd"], (10, 6, 4), 0.4)
    for (i, j) in list(px):
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if q not in px and p.alpha(*q):
                p.put(q[0], q[1], edge)
    for (i, j), (c, _z) in px.items():
        p.put(i, j, p.jit(c, 3))


def p_cut_tent_out(p):
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=4, teeth=(2, 12), seed=4242)


def p_cut_tent_in(p):
    """Doublure (dessous) des toits : meme decoupe que cut_tent_out, dans l'ombre."""
    _ragged_cloth(p, _inner(F["dark"]), _inner(F["dark"], 58), _inner(F["dd"], 30), holes=4, teeth=(2, 12), seed=4242)


def _tent_back(p, base, light, dark):
    w, h = p.w, p.h
    _ragged_cloth(p, base, light, dark, holes=1, teeth=(0, 3), seed=4343)
    for j in range(h):
        half = (j + 1) / float(h) * (w / 2.0)
        for i in range(w):
            if abs(i + 0.5 - w / 2.0) > half:
                p.clear(i, j, dark)


def p_cut_tent_back(p):
    """Fond triangulaire d'une tente (interieur dans l'ombre) : toile sombre en triangle, bas effiloche."""
    _tent_back(p, _inner(F["dd"], 34), _inner(F["dark"], 40), _inner(F["dd"], 22))


def p_cut_tent_back_out(p):
    """Le meme fond triangulaire vu de DEHORS (meme decoupe) : toile de la couleur."""
    _tent_back(p, mix(F["base"], F["dark"], 0.3), F["base"], F["dd"])


def p_cut_wall(p):
    """Paroi pendante de la couleur, dans l'ombre (fond des tentes, vue de l'interieur) : lanieres, trous."""
    _ragged_cloth(p, _inner(F["dd"], 34), _inner(F["dark"], 42), _inner(F["dd"], 22), holes=3, teeth=(1, 10),
                  strips=True, seed=5151)


def p_cut_wall_out(p):
    """La meme paroi vue de DEHORS (meme decoupe, posee 0,03 bloc a l'exterieur) : toile de la couleur."""
    _ragged_cloth(p, mix(F["base"], F["dark"], 0.25), F["base"], F["dark"], holes=3, teeth=(1, 10), strips=True,
                  seed=5151)


def _peak(p, cross):
    """Pointe de toile percee par une perche (camp de soins) : triangle a sommet en haut, bas effiloche."""
    w, h = p.w, p.h
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=1, teeth=(1, 6), folds=0.9, seed=6464 if cross else 6565)
    if cross:
        _cross(p, w // 2, int(h * 0.62), 5, 3, F["x"], F["x_l"], F["x_d"], ragged=0.15)
    for j in range(h):
        half = 1.2 + (j + 0.5) / float(h) * (w / 2.0 - 1.2)
        for i in range(w):
            dx = abs(i + 0.5 - w / 2.0)
            if dx > half:
                p.clear(i, j, F["dark"])
            elif dx > half - 1.0 and p.alpha(i, j):
                p.put(i, j, p.jit(mix(p.get(i, j), F["dark"], 0.4), 3))


def p_cut_peak(p):
    _peak(p, False)


def p_cut_cross_peak(p):
    _peak(p, True)


def p_cut_swag(p):
    """Pan affaisse de la couleur (bord haut en arc), dents longues."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=1, teeth=(4, 13), sag=6, seed=6161)


def p_cut_strips(p):
    """Toile de la couleur qui pend en longues lanieres effilochees."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=2, teeth=(5, 18), strips=True, folds=0.7, seed=7171)


def p_cut_sec_swag(p):
    """Pan affaisse en toile secondaire (blanc sale ; beige sur « blanc ») : grandes dents claires."""
    _ragged_cloth(p, F["sec"], F["sec_l"], F["sec_d"], holes=1, teeth=(5, 14), sag=5, folds=0.6, seed=8181)


def p_cut_sec_wall(p):
    """Paroi en toile secondaire tachee de la couleur (fond droit du camp 03) : trous, lanieres."""
    _ragged_cloth(p, F["sec"], F["sec_l"], F["sec_d"], holes=4, teeth=(2, 12), strips=True, seed=9191, big=1,
                  stain=F["base"], nstain=5)


def p_cut_marks(p):
    """Toile de tente de la couleur marquee de croix (case 04) : croix rouges (blanches sur « rouge »)."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=3, teeth=(2, 12), seed=4747)
    for cx, cy, a in ((10, 9, 4), (31, 7, 5), (40, 17, 3)):
        _cross(p, cx, cy, a, 3, F["x"], F["x_l"], F["x_d"], ragged=0.3, pattee=True)


def p_cut_marks_in(p):
    _ragged_cloth(p, _inner(F["dark"]), _inner(F["dark"], 58), _inner(F["dd"], 30), holes=3, teeth=(2, 12), seed=4747)


def p_cut_banner_marks(p):
    """Bande pendante de la couleur avec une grande croix (case 04, a droite) : bas en lanieres."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=1, teeth=(3, 10), strips=True, folds=0.9, seed=5353)
    _cross(p, p.w // 2, int(p.h * 0.38), 4, 3, F["x"], F["x_l"], F["x_d"], ragged=0.25, pattee=True)


def p_cut_cross_roof(p):
    """Versant du camp de soins avec la grande croix (rouge ; blanche sur « rouge »)."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=2, teeth=(2, 9), seed=6363)
    _cross(p, int(p.w * 0.55), int(p.h * 0.4), 7, 4, F["x"], F["x_l"], F["x_d"], ragged=0.15)


def p_cut_banner_cross(p):
    """Banniere du camp de soins (croix pleine), bas dechire en pointes."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=0, teeth=(1, 6), strips=False, folds=1.0, seed=3737)
    _cross(p, p.w // 2, int(p.h * 0.4), 4, 3, F["x"], F["x_l"], F["x_d"])
    for i in range(p.w):
        p.put(i, 0, F["dark"])


def p_cut_canopy(p):
    """Auvent du poste de commandement : toile de la couleur rapiecee de toile secondaire, longues lanieres."""
    length, top = _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=2, teeth=(4, 16), strips=True, folds=0.55,
                                sag=4, seed=2929)
    rng = random.Random(2930)
    for _ in range(5):
        i0, j0 = rng.randrange(0, p.w - 5), rng.randrange(1, p.h // 2)
        pw, ph = rng.randint(3, 6), rng.randint(2, 4)
        for j in range(j0, j0 + ph):
            for i in range(i0, i0 + pw):
                if p.alpha(i, j):
                    c = F["sec_l"] if j == j0 else (F["sec_d"] if j == j0 + ph - 1 or i == i0 + pw - 1 else F["sec"])
                    p.put(i, j, p.jit(c, 4))


def p_cut_banner(p):
    """Banniere de bataille : haut a ourlet, embleme d'epees croisees, bas en lanieres de longueurs inegales."""
    w, h = p.w, p.h
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=0, teeth=(3, 14), strips=True, folds=0.8, seed=1616)
    for i, j in ((4, 22), (5, 22), (4, 23), (5, 23), (6, 23), (5, 24)):          # trou ourle, sous l'embleme
        p.clear(i, j, F["dark"])
    for i, j in ((3, 22), (4, 21), (5, 21), (6, 22), (7, 23), (6, 24), (4, 24), (5, 25), (3, 23)):
        if p.alpha(i, j):
            p.put(i, j, F["dark"])
    for i in range(w):
        p.put(i, 0, F["dark"])
        p.put(i, 1, mix(F["base"], F["light"], 0.5))
    for j in range(h):
        if p.alpha(0, j):
            p.put(0, j, F["dark"])
        if p.alpha(w - 1, j):
            p.put(w - 1, j, mix(F["base"], F["dark"], 0.6))
    _swords(p, w // 2, 10, 4)


def p_cut_nappe(p):
    """Nappe de la table de carte : parchemin creme FIXE (toutes les couleurs), bord avant qui pend en franges
    dechirees, traits d'encre et deux marques rouges."""
    pa, pl, pd = V["paper"], mix(V["paper"], V["linen_l"], 0.5), V["paper_d"]
    _ragged_cloth(p, pa, pl, pd, holes=0, teeth=(0, 3), folds=0.9, seed=1313)
    for i in range(0, p.w, 2):
        p.put(i, 0, pl)
    rng = random.Random(1314)
    for _ in range(3):
        j = rng.randrange(2, p.h - 4)
        for i in range(rng.randrange(0, 4), p.w - rng.randrange(0, 4)):
            if p.alpha(i, j) and rng.random() < 0.8:
                p.put(i, j, mix(V["ink"], pa, 0.35))
    for ci, cj in ((4, 3), (11, 6)):
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            if p.alpha(ci + di, cj + dj):
                p.put(ci + di, cj + dj, V["blood_l"] if (di + dj) % 2 else V["blood"])


def p_cut_toile(p):
    """Toile militaire de l'element modulaire (meme toile que les tentes) : trous, bas en lanieres."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=4, teeth=(3, 14), strips=True, seed=2626, big=1,
                  top_teeth=1)


def p_cut_grass(p):
    """Touffe d'herbe seche et verte : brins de 1 px, hauteurs et inclinaisons variees."""
    w, h = p.w, p.h
    p.clear_all(V["moss_d"])
    rng = p.rng
    for i in range(0, w):
        if rng.random() < 0.3:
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


def p_cut_flags(p):
    """Dalles et papiers epars (sol du poste de commandement) : plaques claires irregulieres, joints de terre."""
    w, h = p.w, p.h
    p.clear_all(V["dirt_d"])
    rng = p.rng
    for _ in range(16):
        i0, j0 = rng.randrange(0, w - 4), rng.randrange(0, h - 3)
        pw, ph = rng.randint(3, 7), rng.randint(2, 4)
        tone = rng.choice((V["stone_l"], V["paper"], mix(V["stone_l"], V["paper"], 0.5), V["stone"]))
        for j in range(j0, min(h, j0 + ph)):
            for i in range(i0, min(w, i0 + pw)):
                if (i == i0 or i == i0 + pw - 1) and (j == j0 or j == j0 + ph - 1) and rng.random() < 0.6:
                    continue
                c = mix(tone, (255, 255, 255), 0.15) if j == j0 else (shade(tone, 0.8) if j == j0 + ph - 1 else tone)
                p.put(i, j, p.jit(c, 6))


def p_cut_fletch(p):
    p.clear_all(V["linen_d"])
    for j in range(p.h):
        for i in range(p.w):
            if i >= (p.h - 1 - j) // 2:
                p.put(i, j, V["linen_l"] if j < p.h // 2 else V["linen"])


# ---------------------------------------------------------------- peintres propres au groupe J (forge, atelier, campement)
# bois DORE chaud de la reference (siege.png, cases 11, 12, 20) a la place du brun de la serie 1 ; acier gris lisible
_J = dict(wood="b27a38", wood_l="dca456", wood_d="6c4219", wood_g="9c7a4e", crate="a87034", crate_l="d09a50",
          crate_d="603a16", bark="ba843c", bark_l="e0b062", bark_d="6e4618",
          stone_h="d6d4cc", stone_w="bdb8ac", soot="1e1a17", soot_l="352f2a", steel_b="7c8088", steel_bl="b8bcc2",
          steel_bd="40434a", bread="b07a3a", bread_l="d6a058", bread_d="6e4418", meat="8e3a2a", meat_l="b85a40",
          meat_d="5a2016", sack="a88e62", sack_l="c8b080", sack_d="6e5a3a", lit="d27a2a", lit_l="f0a848", lit_d="7a3a14")
V.update({k: rgb(c) for k, c in _J.items()})


def _bevel(p, base, light, dark, hl, edge, crack=True, specks=()):
    """Pierre biseautee (image etiree sur une face) : voxels 2 x 2, arete haute / gauche claire, basse / droite
    sombre, joint de mortier en bas, fissure, eclat au coin."""
    w, h = p.w, p.h
    rng = p.rng
    p.cells(base, light, dark, 2, 2, 6, 0.12, 0.12)
    for i in range(w):
        p.put(i, 0, mix(light, hl, 0.5))
        p.put(i, h - 1, edge)
        p.put(i, h - 2, mix(p.get(i, h - 2), dark, 0.4))
    for j in range(h):
        p.put(0, j, mix(light, hl, 0.25))
        p.put(w - 1, j, mix(dark, edge, 0.4))
    if crack:
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(2, 5)):
            p.put(i, j, edge)
            i += rng.choice((-1, 0, 1))
            j += 1
    ci = rng.choice((1, w - 3))
    for (a, b) in ((0, 0), (1, 0), (0, 1)):
        p.put(ci + a, 1 + b, mix(hl, light, 0.3))
    for c in specks:
        p.put(rng.randrange(1, w - 1), rng.randrange(1, h - 1), c)


def p_block_l(p):
    """Pierre claire de la cheminee de forge (gris clair, aretes blanchies)."""
    _bevel(p, V["stone_w"], V["stone_h"], V["stone"], (240, 238, 230), V["stone_d"], specks=(V["stone_d"],))


def p_block_d(p):
    """Pierre sombre noircie de suie (contre-coeur, hotte, foyer)."""
    _bevel(p, mix(V["stone_d"], V["soot"], 0.35), mix(V["stone"], V["stone_d"], 0.4), V["soot"], V["stone"],
           V["soot"], specks=(V["soot_l"], V["soot"]))


def p_block_s(p):
    """Pierre noire de l'interieur du foyer (suie epaisse, quelques eclats gris)."""
    _bevel(p, V["soot_l"], mix(V["soot_l"], V["stone_d"], 0.5), V["soot"], V["stone_d"], (16, 13, 11), crack=False,
           specks=(V["stone_d"], V["char"]))


def p_brick_d(p):
    """Briques de pierre sombre du contre-coeur et de la hotte (tuile) : assises de 4-5 px, pierres de 6-11 px,
    joints de mortier noir, arete haute claire, suie en taches."""
    rng = p.rng
    j0 = 0
    r = 0
    while j0 < p.h:
        h = min(rng.choice((4, 5, 5)), p.h - j0)
        x = rng.randrange(6) + (3 if r % 2 else 0)
        while x < p.w + 11:
            L = rng.choice((6, 7, 8, 9, 10, 11))
            tone = p.jit(mix(V["soot_l"], V["stone_d"], rng.uniform(0.15, 0.75)), 7)
            for dj in range(h):
                for di in range(L):
                    i = (x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = V["soot"]
                    elif dj == 0:
                        c = mix(tone, V["stone_l"], 0.3)
                    elif di == 0:
                        c = mix(tone, V["stone_l"], 0.15)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 4))
            x += L
        j0 += h
        r += 1
    for _ in range(18):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 5)):
            p.put((i + d) % p.w, j, mix(p.get((i + d) % p.w, j), V["soot"], 0.55))


def p_glow_brick(p):
    """Briques incandescentes du fond de l'atre (cubes glow : pleine lumiere) : briques orange vif a coeur jaune,
    joints brun-rouge, aretes claires."""
    rng = p.rng
    j0, r = 0, 0
    while j0 < p.h:
        h = min(4, p.h - j0)
        x = (3 if r % 2 else 0) - rng.randrange(2)
        while x < p.w:
            L = rng.choice((6, 7, 8))
            hot = rng.uniform(0.0, 1.0)
            tone = mix(V["g"], V["gl"], hot * 0.7) if hot > 0.35 else mix(V["gd"], V["g"], hot * 2)
            for dj in range(h):
                for di in range(L):
                    i = x + di
                    c = mix(V["gd"], (110, 36, 10), 0.55) if (dj == h - 1 or di == L - 1) else tone
                    if dj == 0 and di < L - 1:
                        c = mix(c, V["gw"], 0.35)
                    p.put(i, j0 + dj, p.jit(c, 5))
            x += L
        j0 += h
        r += 1


def p_anvil(p):
    """Acier noirci de l'enclume : plaques sombres bleutees, points polis, rares piqures de rouille."""
    p.cells(V["steel_b"], V["steel_bl"], V["steel_bd"], 2, 2, 5, 0.25, 0.3)
    rng = p.rng
    for _ in range(10):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["rust"])
    for _ in range(20):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["steel_bl"])


def p_anvil_top(p):
    """Table polie de l'enclume (image etiree) : acier clair use au centre, bords sombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = V["steel_bl"] if e >= 2 else (V["steel_b"] if e == 1 else V["steel_bd"])
            if e >= 2 and (i * 5 + j * 3) % 11 == 0:
                c = mix(c, (230, 232, 236), 0.5)
            p.put(i, j, p.jit(c, 4))


def p_sack(p):
    """Toile de jute des sacs de vivres : trame croisee, coutures, taches."""
    for j in range(p.h):
        for i in range(p.w):
            c = V["sack"] if (i + j) % 2 else mix(V["sack"], V["sack_d"], 0.25)
            if j % 3 == 0 and i % 2 == 0:
                c = mix(c, V["sack_l"], 0.4)
            p.put(i, j, p.jit(c, 5))
    _mud(p, 3)


def p_bread(p):
    """Miche de pain (image etiree) : croute doree, entailles claires, base brune."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["bread_l"], V["bread_d"], j / max(1, h - 1))
            if j == 1 and i % 3 == 1:
                c = mix(V["bread_l"], (250, 230, 180), 0.5)
            p.put(i, j, p.jit(c, 5))


def p_meat(p):
    """Jambon / viande sechee (image etiree) : chair rouge, gras clair, couenne sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["meat"] if (i + j) % 3 else V["meat_l"]
            if j == 0 or i == 0:
                c = mix(V["meat_l"], (232, 210, 180), 0.45)
            if j == h - 1 or i == w - 1:
                c = V["meat_d"]
            p.put(i, j, p.jit(c, 5))


def p_glow_coal(p):
    """Charbon incandescent du foyer (cubes glow) : noir craquele a fentes orange vif et jaunes."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["char_l"] if (i // 2 + j // 2) % 3 else V["char"]
            if (i + 2 * j) % 5 == 0 or rng.random() < 0.3:
                c = V["g"] if rng.random() < 0.6 else (V["gl"] if rng.random() < 0.5 else V["gd"])
            p.put(i, j, p.jit(c, 5))


def p_glow_hot(p):
    """Fer chauffe au rouge (barre dans les tenailles, contre-coeur incandescent) : orange, coeur jaune."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = V["gl"] if e >= 2 else (V["g"] if e == 1 else V["gd"])
            p.put(i, j, p.jit(c, 6))


def p_cut_flames_b(p):
    """Flamme du foyer, image 2 : langue centrale penchee a gauche, langue droite haute."""
    w, h = p.w, p.h
    _flame(p, ((w * 0.45, w * 0.28, h * 0.92, -0.35), (w * 0.2, w * 0.16, h * 0.5, -0.5),
               (w * 0.74, w * 0.2, h * 0.82, 0.45)))


def p_cut_flames_c(p):
    """Flamme du foyer, image 3 : deux langues jumelles, petite langue a gauche."""
    w, h = p.w, p.h
    _flame(p, ((w * 0.38, w * 0.24, h * 0.86, 0.2), (w * 0.64, w * 0.25, h - 0.5, -0.15),
               (w * 0.15, w * 0.13, h * 0.45, -0.6)))


def p_cut_valance(p):
    """Lambrequin dechire de la couleur (bord avant des auvents, comme la reference) : haut a ourlet, bandes
    alternees claires / sombres, dents rectangulaires de longueurs inegales, lanieres, trous."""
    w, h = p.w, p.h
    length, top = _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=2, teeth=(2, 10), strips=True, folds=0.9,
                                seed=7373)
    for i in range(w):
        for j in range(h):
            if p.alpha(i, j) and (i // 3) % 2 == 0 and j > 2:
                p.put(i, j, p.jit(mix(p.get(i, j), F["light"], 0.22), 3))
        if p.alpha(i, 0):
            p.put(i, 0, F["dark"])
        if p.alpha(i, 1):
            p.put(i, 1, mix(F["base"], F["light"], 0.55))


def p_cut_valance_in(p):
    """Le meme lambrequin vu de dessous / de l'interieur (meme decoupe) : dans l'ombre."""
    _ragged_cloth(p, _inner(F["dark"]), _inner(F["dark"], 58), _inner(F["dd"], 30), holes=2, teeth=(2, 10),
                  strips=True, folds=0.9, seed=7373)


def p_cut_roof(p):
    """Dessus d'auvent de la couleur (vu d'en haut) : grands plis, rapieces sombres, trous et bord dechire."""
    _ragged_cloth(p, F["base"], F["light"], F["dark"], holes=3, teeth=(1, 6), folds=0.35, seed=4848, big=1)


def p_cut_roof_in(p):
    """Le meme auvent vu de dessous (meme decoupe), dans l'ombre."""
    _ragged_cloth(p, _inner(F["dark"]), _inner(F["dark"], 58), _inner(F["dd"], 30), holes=3, teeth=(1, 6), folds=0.35,
                  seed=4848, big=1)


def p_cut_bench_cloth(p):
    """Nappe de lin blanc sale de l'etabli, qui pend devant : bas effiloche, embleme d'epees croisees de la couleur
    au milieu (ecusson), taches."""
    w, h = p.w, p.h
    _ragged_cloth(p, V["linen"], V["linen_l"], V["linen_d"], holes=0, teeth=(0, 4), folds=1.1, seed=1919)
    cx, cy = w // 2, h // 2 - 1
    for j in range(cy - 3, cy + 4):
        for i in range(cx - 3, cx + 4):
            if p.alpha(i, j) and abs(i - cx) + max(0, j - cy) <= 3:
                p.put(i, j, F["base"] if (i + j) % 3 else F["light"])
    for d in range(-2, 3):
        for (i, j) in ((cx + d, cy + d), (cx + d, cy - d)):
            if p.alpha(i, j) and abs(i - cx) + max(0, j - cy) <= 3:
                p.put(i, j, F["e"])


def p_cut_canopy_in(p):
    """Doublure de l'auvent rapiece (meme decoupe que cut_canopy), dans l'ombre."""
    _ragged_cloth(p, _inner(F["dark"]), _inner(F["dark"], 58), _inner(F["dd"], 30), holes=2, teeth=(4, 16),
                  strips=True, folds=0.55, sag=4, seed=2929)


def p_shadow(p):
    """Bois dans l'ombre (fond des roues, entre les rayons) : brun tres sombre, veines a peine visibles."""
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(mix(V["wood_d"], (14, 10, 6), 0.55 if (i + j // 3) % 4 else 0.7), 3))


def p_cut_patch_lit(p):
    """Terre battue eclairee par le foyer (sol de la forge) : plaque irreguliere, reflets orange."""
    p_cut_patch(mix(V["dirt"], V["lit_d"], 0.35), mix(V["dirt_l"], V["lit"], 0.45), V["dirt_d"],
                [V["lit_l"], V["lit"], V["ash_d"]])(p)


# ---------------------------------------------------------------- peintres propres au groupe P (tentes forge / cuisine)
_P = dict(leather="7a4a26", leather_l="a06838", leather_d="42260f", water="2e4a58", water_l="5a8496", water_d="18262e",
          stew="6e4420", stew_l="9a6230", stew_d="3a220e", cabbage="5e8a2e", cabbage_l="8cb84a", cabbage_d="34501a",
          carrot="d8701e", carrot_l="f09a3a", carrot_d="8a3e0c", cheese="e0b440", cheese_l="f4d670",
          cheese_d="a87a1c", onion="c8a070", onion_l="e8cc9a", onion_d="8a6238", plate="9aa0a8", plate_l="d8dde2",
          plate_d="565c64")
V.update({k: rgb(c) for k, c in _P.items()})


def _canvas(p, seed, inner=False, stripes=0, seams=16, band_top=0, band_bot=0, hem=True, holes=0, big=0, burns=0,
            shape=None, ragged=0, rag=0, soot=None, mud=0.25, wear=1.0, flip_stripes=False):
    """Toile de tente epaisse (image etiree, decoupe alpha 0 / 255 tiree de la graine SEULE : meme decoupe pour le
    dessus et le dessous, et pour les sept atlas). u = largeur de l'image, v = de haut en bas.
      stripes : largeur (px) des bandes alternees couleur principale / secondaire (0 = toile unie de la couleur) ;
      seams : couture double tous les `seams` px (ligne sombre + reflet clair) ; band_top / band_bot : bandes de
      renfort (secondaire) en haut / en bas, bordees d'un galon ; hem : ourlet du bas a galon (or) ;
      holes : trous ourles de sombre (big = rayon en plus) ; burns : trous brules (bord noir de suie, roussi) ;
      shape : None (rectangle), "tri" (pignon triangulaire, pointe en haut), "trap" (trapeze) ;
      ragged : bas dechire en dents (px max) ; rag : lambeau dechire sur tout le tour (px max) ; soot = (u0, u1) zone
      noircie de fumee (pres de la cheminee) ; mud = salissure du bas ; inner = vu du dessous (dans l'ombre)."""
    w, h = p.w, p.h
    g = random.Random(seed)
    A = np.ones((h, w), bool)
    if shape == "tri":
        for j in range(h):
            half = (j + 1.0) / h * w / 2 + 0.6
            for i in range(w):
                if abs(i + 0.5 - w / 2) > half:
                    A[j, i] = False
    elif shape == "trap":
        for j in range(h):
            half = (0.35 + 0.65 * (j + 1.0) / h) * w / 2 + 0.6
            for i in range(w):
                if abs(i + 0.5 - w / 2) > half:
                    A[j, i] = False
    if ragged:
        i = 0
        while i < w:
            cw = g.randint(1, 3)
            L = g.randint(0, ragged)
            for d in range(cw):
                if i + d < w:
                    A[h - L:, i + d] = False if L else A[h - L:, i + d]
            i += cw
    if rag:
        for side in range(4):
            n = w if side < 2 else h
            i = 0
            while i < n:
                cw = g.randint(1, 4)
                L = g.randint(0, rag)
                for d in range(cw):
                    k = i + d
                    if k >= n or not L:
                        continue
                    if side == 0:
                        A[:L, k] = False
                    elif side == 1:
                        A[h - L:, k] = False
                    elif side == 2:
                        A[k, :L] = False
                    else:
                        A[k, w - L:] = False
                i += cw
    hole_list = []
    for kind, n in (("hole", holes), ("burn", burns)):
        for _ in range(n):
            ci, cj = g.uniform(3, w - 3), g.uniform(3, h - 4)
            rx, ry = g.uniform(1.2, 2.6 + big), g.uniform(1.0, 2.2 + big * 0.8)
            hole_list.append((kind, ci, cj, rx, ry, [g.uniform(-0.35, 0.35) for _ in range(6)]))
    for kind, ci, cj, rx, ry, jag in hole_list:
        for j in range(int(cj - ry - 2), int(cj + ry + 3)):
            for i in range(int(ci - rx - 2), int(ci + rx + 3)):
                if 0 <= i < w and 0 <= j < h:
                    a = math.atan2(j - cj, i - ci)
                    rr = 1.0 + jag[int((a + math.pi) / (2 * math.pi) * 6) % 6]
                    d = ((i + 0.5 - ci) / rx) ** 2 + ((j + 0.5 - cj) / ry) ** 2
                    if d <= rr:
                        A[j, i] = False
    # couleurs (graine de couleur distincte : la meme pour toutes les palettes) : TISSU, pas des planches --
    # trame fine (fils alternes, bruit), grands plis doux (champ lisse de bosses larges, jamais de bandes regulieres),
    # coutures verticales espacees a points de couture, coins renforces, ourlet replie, suie en taches
    cr = random.Random(seed * 7 + 1)
    jj, ii = np.mgrid[0:h, 0:w].astype(float)
    fold = 0.22 * np.sin(ii * 0.045 + jj * 0.03 + cr.uniform(0, 6.28))       # drape lent en biais
    for _ in range(5 + (w * h) // 1400):
        cu, cv = cr.uniform(-0.1 * w, 1.1 * w), cr.uniform(-0.1 * h, 1.1 * h)
        ru, rv = cr.uniform(0.12, 0.3) * w, cr.uniform(0.25, 0.6) * h
        fold += cr.uniform(-0.75, 0.75) * np.exp(-((ii - cu) / ru) ** 2 - ((jj - cv) / rv) ** 2)
    fold = np.clip(fold, -1.0, 1.0)
    weave = np.where(((ii.astype(int) + jj.astype(int)) % 2) == 0, 1.0, 0.955)
    weave *= np.where((jj.astype(int) % 4 == 0) & (ii.astype(int) % 3 == 1), 0.97, 1.0)
    sootf = np.zeros((h, w))
    if soot is not None:
        for _ in range(7):
            cu, cv = cr.uniform(soot[0], soot[1]), cr.uniform(0, h * 0.7)
            ru, rv = cr.uniform(3, 9), cr.uniform(3, 12)
            sootf += cr.uniform(0.35, 0.8) * np.exp(-((ii - cu) / ru) ** 2 - ((jj - cv) / rv) ** 2)
        sootf = np.clip(sootf, 0, 0.85)
    mudn = np.clip(0.6 + 0.5 * np.sin(ii * 0.37 + cr.uniform(0, 6)) * np.sin(ii * 0.11 + 1.3), 0.2, 1.0)
    seam_cols = set()
    if seams:
        k0 = cr.randrange(seams // 3, seams)
        seam_cols = set(range(k0, w - 2, seams))
    corner = max(5, min(w, h) // 7)
    out = np.zeros((h, w, 3))
    for j in range(h):
        for i in range(w):
            if stripes:
                k = (int(i // stripes) % 2) if not flip_stripes else (int(j // stripes) % 2)
                base, light, dark = (F["base"], F["light"], F["dark"]) if k == 0 else (F["sec"], F["sec_l"], F["sec_d"])
            else:
                base, light, dark = F["base"], F["light"], F["dark"]
            fv = fold[j, i]
            c = mix(base, light, 0.42 * fv) if fv > 0 else mix(base, dark, -0.5 * fv)
            if i in seam_cols:
                c = mix(c, dark, 0.45)                       # couture (rabat)
            elif (i - 1) in seam_cols:
                c = mix(c, light, 0.12)
                if j % 3 == 1:
                    c = mix(c, F["sec_l"], 0.35)             # points de couture
            elif (i + 1) in seam_cols and j % 3 == 2:
                c = mix(c, F["sec_l"], 0.25)
            if stripes and i % stripes == 0:
                c = mix(c, dark, 0.25)
            # coins renforces (pieces triangulaires cousues ou passent les cordes)
            for (ci, cj) in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                dd = abs(i - ci) + abs(j - cj)
                if dd < corner:
                    c = mix(F["sec"], F["sec_d"], 0.25)
                    if dd == corner - 1 or (dd == corner - 3 and (i + j) % 2 == 0):
                        c = mix(F["sec_d"], F["dd"], 0.3)
            if band_top and j < band_top:
                c = mix(F["sec"], F["sec_l"], 0.25 + 0.2 * fv)
                if j == band_top - 1:
                    c = mix(F["sec_d"], F["dd"], 0.25) if i % 3 else F["g"]
            if band_bot and h - band_bot - 3 <= j < h - 3:
                c = mix(F["sec"], F["sec_l"], 0.25 + 0.2 * fv)
                if j == h - band_bot - 3:
                    c = mix(F["sec_d"], F["dd"], 0.25) if i % 3 else F["g"]
            if hem and j >= h - 3:
                c = mix(base, dark, 0.35) if j == h - 3 else ((F["g"] if i % 4 else F["g_l"]) if j == h - 2 else F["g_d"])
            if j > h * (1 - mud):
                c = mix(c, V["dirt"], 0.38 * mudn[j, i] * (j - h * (1 - mud)) / max(1.0, h * mud))
            if sootf[j, i] > 0.02:
                c = mix(c, V["soot"], float(sootf[j, i]))
            c = tuple(int(v * weave[j, i]) for v in c)
            out[j, i] = c
    # taches, pieces de renfort (rapieces), salissures
    for _ in range(int(w * h / 70 * wear)):
        i, j = cr.randrange(w), cr.randrange(h)
        out[j, i] = mix(out[j, i], V["dirt"], 0.35)
    for _ in range(max(1, int(w * h / 2600 * wear))):
        pi, pj, pw, ph = cr.randrange(2, max(3, w - 9)), cr.randrange(2, max(3, h - 9)), cr.randint(5, 8), cr.randint(4, 7)
        for j in range(pj, min(h, pj + ph)):
            for i in range(pi, min(w, pi + pw)):
                edge = j in (pj, pj + ph - 1) or i in (pi, pi + pw - 1)
                out[j, i] = mix(out[j, i], F["dark"], 0.18) if not edge else mix(out[j, i], F["dd"], 0.5)
    # bords des trous : ourles sombres / brules
    for kind, ci, cj, rx, ry, jag in hole_list:
        for j in range(int(cj - ry - 3), int(cj + ry + 4)):
            for i in range(int(ci - rx - 3), int(ci + rx + 4)):
                if 0 <= i < w and 0 <= j < h and A[j, i]:
                    d = ((i + 0.5 - ci) / rx) ** 2 + ((j + 0.5 - cj) / ry) ** 2
                    if kind == "burn" and d <= 2.6:
                        out[j, i] = mix(V["char"], (70, 38, 18), 0.25) if d <= 1.7 else mix(out[j, i], (60, 36, 18), 0.55)
                    elif d <= 1.9:
                        out[j, i] = mix(out[j, i], F["dd"], 0.55)
    # bords de decoupe (lambeaux) plus sombres
    for j in range(h):
        for i in range(w):
            if A[j, i] and (rag or ragged) and any(not (0 <= i + di < w and 0 <= j + dj < h) or not A[j + dj, i + di]
                                                   for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[j, i] = mix(out[j, i], F["dd"], 0.4)
    clear = F["dd"]
    for j in range(h):
        for i in range(w):
            c = tuple(int(v) for v in out[j, i])
            if inner:
                c = _inner(c, 62, k=0.25)
            if A[j, i]:
                p.put(i, j, p.jit(c, 3))
            else:
                p.clear(i, j, clear)


def p_canvas(seed, **kw):
    def paint(p):
        _canvas(p, seed, **kw)
    return paint


def _scallops(p, seed, inner=False, stripes=0, tongue=(5, 7), band=4, dmg=0):
    """Lambrequin festonne (bord pendant d'un toit) : bandeau haut a galon dore, languettes arrondies, rayures
    alternees (stripes px) ; dmg = languettes arrachees et entailles (version endommagee)."""
    w, h = p.w, p.h
    g = random.Random(seed)
    A = np.zeros((h, w), bool)
    i = 0
    tongues = []
    while i < w:
        tw = g.randint(*tongue)
        L = h - g.choice((0, 0, 1, 1, 2))
        if dmg and g.random() < 0.3 * dmg:
            L = band + g.randint(0, 3)
        tongues.append((i, min(w, i + tw), L))
        i += tw
    for (i0, i1, L) in tongues:
        cx, r = (i0 + i1) / 2.0, (i1 - i0) / 2.0
        for i in range(i0, i1):
            dx = abs(i + 0.5 - cx) / r
            bottom = L - int(round(r * (1 - math.sqrt(max(0.0, 1 - dx * dx))) * 0.9))
            A[:max(band + 1, bottom), i] = True
    if dmg:
        for _ in range(dmg * 3):
            ci = g.randrange(w)
            A[g.randrange(band, h):, ci:ci + g.randint(1, 2)] = False
    cr = random.Random(seed * 3 + 5)
    for j in range(h):
        for i in range(w):
            if not A[j, i]:
                p.clear(i, j, F["dd"])
                continue
            k = (i // stripes) % 2 if stripes else 0
            base, light, dark = (F["base"], F["light"], F["dark"]) if k == 0 else (F["sec"], F["sec_l"], F["sec_d"])
            f = math.sin(i * 0.7 + 0.4) * 0.5 + 0.5
            c = mix(base, light, 0.35 * f)
            if j < band:
                c = (F["g_l"], F["g"], F["g"], F["g_d"])[min(3, j)] if j else mix(base, dark, 0.5)
                if j == 2 and i % 6 == 3:
                    c = F["g_l"]
            elif j + 1 < h and not A[j + 1, i]:
                c = mix(c, dark, 0.5)
            if stripes and i % stripes == 0 and j >= band:
                c = mix(c, dark, 0.3)
            if inner:
                c = _inner(c, 62, k=0.25)
            p.put(i, j, p.jit(c, 3))
    for _ in range(w * h // 60):
        i, j = cr.randrange(w), cr.randrange(h)
        if p.alpha(i, j):
            p.put(i, j, mix(p.get(i, j), V["dirt"], 0.3))


def p_scallops(seed, **kw):
    def paint(p):
        _scallops(p, seed, **kw)
    return paint


def p_cut_curtain(p):
    """Rideau d'entree retrousse (couleur principale, doublure secondaire au bord) : bord gauche droit (cote du
    poteau), bord droit qui se resserre jusqu'a l'embrasse doree (58 % de la hauteur) puis s'evase ; plis qui
    convergent vers l'embrasse ; ourlet du bas a galon."""
    w, h = p.w, p.h
    rng = random.Random(7201)
    tie = int(h * 0.58)
    for j in range(h):
        if j < tie:
            right = w - (w - w * 0.3) * ((j / tie) ** 1.4)
        else:
            right = w * 0.3 + w * 0.34 * ((j - tie) / max(1, h - tie)) ** 0.8
        cut = j >= h - 1 and rng.random() < 0.4
        for i in range(w):
            if i + 0.5 > right or cut:
                p.clear(i, j, F["dd"])
                continue
            xs = i * (1.0 if j >= tie else (w / max(right, 1.0)))
            f = math.sin(xs * 1.25 + j * 0.05) * 0.5 + 0.5
            c = mix(F["base"], F["light"], 0.4 * f)
            if f < 0.15:
                c = mix(F["base"], F["dark"], 0.4)
            if right - i < 1.6:
                c = mix(F["sec"], F["sec_d"], 0.3)             # doublure secondaire au bord retrousse
            if abs(j - tie) <= 1:
                c = F["g"] if j == tie else F["g_d"]
            if j >= h - 3:
                c = (F["g_l"], F["g"], F["g_d"])[j - (h - 3)]
            p.put(i, j, p.jit(c, 4))


def p_cut_pbanner(p):
    """Banniere de tente (couleur principale) : galon dore sur le pourtour, bande secondaire en haut (fourreau de la
    hampe), bas en queue d'aronde ; le BLASON est un plan a part (materiau "blason") pose devant."""
    w, h = p.w, p.h
    notch = int(h * 0.18)
    for j in range(h):
        for i in range(w):
            depth = notch * (1 - abs(i + 0.5 - w / 2) / (w / 2))
            if j >= h - depth:
                p.clear(i, j, F["dd"])
                continue
            f = math.sin(i * 0.6) * 0.5 + 0.5
            c = mix(F["base"], F["light"], 0.35 * f)
            edge = i in (1, w - 2) or j == 1 or (j >= h - depth - 2)
            if j < 4:
                c = mix(F["sec"], F["sec_l"], 0.3 * f) if j < 3 else F["g_d"]
            elif edge:
                c = F["g"] if (i + j) % 5 else F["g_l"]
            elif i in (0, w - 1):
                c = F["dark"]
            p.put(i, j, p.jit(c, 3))


def _emblem_px(kind, S=32):
    """Blason provisoire (section E) : grille S x S de 0 (fond) / 1 (figure) / 2 (ombre de la figure)."""
    g = np.zeros((S, S), int)
    c = (S - 1) / 2.0
    for j in range(S):
        for i in range(S):
            x, y = (i - c) / (S / 2), (j - c) / (S / 2)
            on = False
            if kind == "croix":
                on = (abs(x) < 0.2 and abs(y) < 0.75) or (abs(y + 0.15) < 0.2 and abs(x) < 0.6)
            elif kind == "chevron":
                on = abs((0.25 - y) - (0.6 - abs(x) * 0.95)) < 0.2 and abs(x) < 0.78
            elif kind == "etoile":
                a = math.atan2(y, x) + math.pi / 2
                r = math.hypot(x, y)
                k = abs(((a / (2 * math.pi / 5)) % 1.0) - 0.5) * 2
                on = r < 0.3 + 0.48 * k ** 2.2
            elif kind == "tour":
                on = (abs(x) < 0.38 and -0.45 < y < 0.75) or (abs(x) < 0.5 and -0.75 < y < -0.4 and
                                                               int((x + 0.5) / 0.2) % 2 == 0)
                on = on and not (abs(x) < 0.12 and 0.35 < y < 0.75)
            elif kind == "soleil":
                r = math.hypot(x, y)
                a = math.atan2(y, x)
                on = r < 0.36 or (r < 0.8 and abs(math.sin(a * 6)) > 0.8 and r > 0.45)
            elif kind == "vague":
                for k in (-0.35, 0.05, 0.45):
                    if abs(y - k - 0.14 * math.sin(x * 5.0)) < 0.1 and abs(x) < 0.8:
                        on = True
            elif kind == "couronne":
                band = 0.15 < y < 0.5 and abs(x) < 0.66
                spikes = -0.55 < y <= 0.15 and abs(x) < 0.66 and (abs(((x + 0.66) / 0.44) % 1.0 - 0.5) <
                                                                 0.5 * (y + 0.55) / 0.7 + 0.08)
                on = band or spikes
            elif kind == "epees":
                for sg in (1, -1):
                    if abs(y - sg * x * 1.0) < 0.1 and abs(x) < 0.72:
                        on = True
                    if abs(y - 0.55) < 0.07 and abs(x - sg * 0.55) < 0.22:
                        on = True
            if on:
                g[j, i] = 1
    sh = np.zeros_like(g)
    sh[1:, 1:] = (g[:-1, :-1] == 1) & (g[1:, 1:] == 0)
    g[sh.astype(bool)] = 2
    return g


def p_blason(p):
    """Emplacement de BLASON (32 x 32, plein) : sur les 6 couleurs, blason generique (epees croisees dorees sur la
    couleur principale, bordure doree) ; sur l'atlas de faction, gris clair uni (le client y copie le blason de la
    faction : jaune pur dans le masque)."""
    w, h = p.w, p.h
    if F.get("variant") == FACTION:
        for j in range(h):
            for i in range(w):
                p.put(i, j, (200, 200, 200))
        return
    em = _emblem_px("epees", w)
    for j in range(h):
        for i in range(w):
            edge = min(i, j, w - 1 - i, h - 1 - j)
            c = mix(F["base"], F["light"], 0.2 * (math.sin(i * 0.5) * 0.5 + 0.5))
            if em[j, i] == 1:
                c = F["g_l"] if (i + j) % 4 else F["g"]
            elif em[j, i] == 2:
                c = F["dd"]
            if edge == 0:
                c = F["g_d"]
            elif edge == 1:
                c = F["g"]
            p.put(i, j, p.jit(c, 2))


def p_leather(p):
    """Cuir du soufflet (tuile) : plis horizontaux sombres, cuir graisse, coutures."""
    for j in range(p.h):
        for i in range(p.w):
            k = j % 8
            c = V["leather"] if 2 <= k <= 5 else (V["leather_l"] if k == 1 else V["leather_d"])
            if (i * 3 + j) % 11 == 0:
                c = mix(c, V["leather_d"], 0.4)
            p.put(i, j, p.jit(c, 5))
    _mud(p, 2)


def p_cauldron(p):
    """Fonte de marmite (tuile) : fer noir martele en cellules arrondies, reflets froids rares, rouille."""
    p.cells(rgb("2e2e33"), rgb("4a4a52"), rgb("17171b"), 3, 3, 5, 0.35, 0.4)
    rng = p.rng
    for _ in range(10):
        p.put(rng.randrange(p.w), rng.randrange(p.h), rgb("6a6c74"))
    for _ in range(8):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 3)):
            p.put(i + d, j, p.jit(V["rust"], 8))


def p_cauldron_rim(p):
    """Levre de la marmite (tuile) : fer plus clair, arete haute brillante, ombre dessous."""
    for j in range(p.h):
        for i in range(p.w):
            c = rgb("6c6e76") if j % 4 == 0 else (rgb("4c4d55") if j % 4 < 3 else rgb("26262c"))
            p.put(i, j, p.jit(c, 4))


def p_soot(p):
    """Fond de marmite noirci de suie (tuile)."""
    p.cells(V["char"], V["char_l"], V["iron_d"], 2, 2, 6, 0.2, 0.2)
    _specks(p, [V["rust"], V["gd"]], 10)


def p_stew(p):
    """Ragout qui mijote (surface dans la marmite) : brun, morceaux de legumes, bulles claires."""
    rng = p.rng
    p.cells(V["stew"], V["stew_l"], V["stew_d"], 2, 2, 6, 0.3, 0.3)
    for _ in range(8):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["carrot"])
    for _ in range(6):
        p.put(rng.randrange(p.w), rng.randrange(p.h), V["cabbage_l"])
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["stew_l"], (240, 220, 180), 0.5))


def p_water(p):
    """Eau du bac de trempe : bleu-gris sombre, reflets."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["water"] if (i + 2 * j) % 7 else V["water_l"]
            p.put(i, j, p.jit(c, 4))
    for _ in range(6):
        i, j = rng.randrange(p.w - 2), rng.randrange(p.h)
        for d in range(3):
            p.put(i + d, j, mix(V["water_l"], (220, 230, 236), 0.4))


def p_plate(p):
    """Plaque d'armure polie (plastron, heaume) : acier clair, reflet en bande, rivets, bord sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            t = (i + j * 0.4) / (w + h * 0.4)
            c = mix(V["plate"], V["plate_l"], max(0.0, 1 - abs(t - 0.4) * 4))
            e = min(i, j, w - 1 - i, h - 1 - j)
            if e == 0:
                c = V["plate_d"]
            elif e == 1 and (i + j) % 4 == 0:
                c = V["brass_l"]
            p.put(i, j, p.jit(c, 3))


def p_veg(key):
    def paint(p):
        """Legume / fromage (image etiree) : teinte de base, reflets, ombre en bas."""
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = mix(V[key + "_l"], V[key + "_d"], j / max(1, h - 1))
                if key == "cabbage" and (i + j) % 3 == 0:
                    c = mix(c, V["cabbage_d"], 0.4)
                if key == "cheese" and (i * 5 + j * 3) % 7 == 0:
                    c = mix(c, V["cheese_d"], 0.6)
                p.put(i, j, p.jit(c, 4))
    return paint


def p_cut_chain(p):
    """Chaine (image 4 x 16) : maillons ovales alternes, jour transparent au centre."""
    w, h = p.w, p.h
    p.clear_all(V["iron_d"])
    for j in range(h):
        for i in range(w):
            k = j % 6
            ring = (i in (0, w - 1) and 0 < k < 5) or (k in (0, 5) and 0 < i < w - 1)
            if ring:
                p.put(i, j, V["iron_l"] if i == 0 or k == 0 else V["iron"])


def p_taille(p):
    """Bois de pieu fraichement taille (facettes du bout du piquet) : clair et chaud, fil qui converge vers la pointe
    (en bas), coups de hache plus sombres, extremite durcie au feu."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            t = j / max(1, h - 1)
            c = mix(rgb("e2bc7e"), rgb("c89a5c"), abs(i - (w - 1) / 2) / (w / 2))
            if (i + (j // 3)) % 4 == 0:
                c = mix(c, rgb("a87a44"), 0.45)
            if t > 0.8:
                c = mix(c, rgb("5a3c1e"), (t - 0.8) * 3.0)
            p.put(i, j, p.jit(c, 4))
    for _ in range(3):
        j = rng.randrange(1, h - 3)
        for i in range(w):
            p.put(i, j, mix(p.get(i, j), rgb("8a6034"), 0.5))


def p_grind(p):
    """Meule de gres (face) : disque gris-beige a grain, moyeu de fer, usure claire au bord."""
    w, h = p.w, p.h
    c0 = (w - 1) / 2.0
    for j in range(h):
        for i in range(w):
            r = math.hypot(i - c0, j - c0) / (w / 2)
            c = mix(rgb("b0a690"), rgb("8a806a"), r)
            if r < 0.22:
                c = V["iron"] if r > 0.1 else V["iron_d"]
            elif r > 0.86:
                c = rgb("cfc6ae")
            p.put(i, j, p.jit(c, 6))


def _cv(seed, **kw):
    return p_canvas(seed, **kw)


# (nom: largeur, hauteur, peintre) ; largeur 64 = tuile au monde, sinon image etiree ; cut_* = alpha 0 / 255
# Les tissus de la forge (f) : toile unie de la couleur, renforts secondaires, galon ; ceux de la cuisine (k) : rayures
# alternees principale / secondaire. dessus / dessous (_in) : meme graine, meme decoupe ; _dmg : trous et brulures.
_FROOF = dict(seams=32, band_top=5, hem=True, mud=0.08)
_FWALL = dict(seams=32, band_bot=5, hem=True, mud=0.3)
_FTRI = dict(seams=28, shape="tri", hem=False, mud=0.0, band_bot=4)
_KROOF = dict(stripes=8, seams=0, band_top=4, hem=True, mud=0.06)
_KWALL = dict(stripes=8, seams=0, hem=True, mud=0.3, ragged=3)
MATERIALS = {
    # toiles de tente (grandes images)
    "cut_f_roof": (96, 72, _cv(5101, soot=(4, 30), **_FROOF)),
    "cut_f_roof_in": (96, 72, _cv(5101, inner=True, soot=(4, 30), **_FROOF)),
    "cut_f_roof_dmg": (96, 72, _cv(5111, holes=4, big=3, burns=3, ragged=6, soot=(4, 34), **_FROOF)),
    "cut_f_roof_dmg_in": (96, 72, _cv(5111, inner=True, holes=4, big=3, burns=3, ragged=6, soot=(4, 34), **_FROOF)),
    "cut_k_roof": (96, 64, _cv(6101, **_KROOF)),
    "cut_k_roof_in": (96, 64, _cv(6101, inner=True, **_KROOF)),
    "cut_k_roof_dmg": (96, 64, _cv(6111, holes=4, big=3, burns=2, ragged=5, **_KROOF)),
    "cut_k_roof_dmg_in": (96, 64, _cv(6111, inner=True, holes=4, big=3, burns=2, ragged=5, **_KROOF)),
    "cut_f_rag": (96, 64, _cv(5121, holes=3, big=2, burns=4, rag=7, soot=(30, 60), seams=32, hem=False, mud=0.4,
                              wear=2.0)),
    "cut_f_rag_in": (96, 64, _cv(5121, inner=True, holes=3, big=2, burns=4, rag=7, soot=(30, 60), seams=32, hem=False,
                                 mud=0.4, wear=2.0)),
    "cut_k_rag": (96, 64, _cv(6121, stripes=8, seams=0, holes=3, big=2, burns=3, rag=7, hem=False, mud=0.4, wear=2.0)),
    "cut_k_rag_in": (96, 64, _cv(6121, inner=True, stripes=8, seams=0, holes=3, big=2, burns=3, rag=7, hem=False,
                                 mud=0.4, wear=2.0)),
    "cut_f_wall": (96, 40, _cv(5201, **_FWALL)),
    "cut_f_wall_in": (96, 40, _cv(5201, inner=True, **_FWALL)),
    "cut_f_wall_dmg": (96, 40, _cv(5211, holes=3, big=2, burns=2, ragged=7, **_FWALL)),
    "cut_f_wall_dmg_in": (96, 40, _cv(5211, inner=True, holes=3, big=2, burns=2, ragged=7, **_FWALL)),
    "cut_f_tri": (112, 40, _cv(5301, **_FTRI)),
    "cut_f_tri_in": (112, 40, _cv(5301, inner=True, **_FTRI)),
    "cut_f_tri_dmg": (112, 40, _cv(5311, holes=3, big=2, burns=2, **_FTRI)),
    "cut_f_tri_dmg_in": (112, 40, _cv(5311, inner=True, holes=3, big=2, burns=2, **_FTRI)),
    "cut_k_wall": (112, 36, _cv(6201, **_KWALL)),
    "cut_k_wall_in": (112, 36, _cv(6201, inner=True, **_KWALL)),
    "cut_k_vent": (64, 24, _cv(6301, stripes=8, seams=0, band_top=0, hem=True, mud=0.0, soot=(0, 64))),
    "cut_k_vent_in": (64, 24, _cv(6301, inner=True, stripes=8, seams=0, band_top=0, hem=True, mud=0.0, soot=(0, 64))),
    "cut_curtain": (24, 48, p_cut_curtain),
    "cut_pbanner": (24, 40, p_cut_pbanner),
    "blason": (32, 32, p_blason),
    "cut_f_val": (96, 10, p_scallops(5401)),
    "cut_f_val_in": (96, 10, p_scallops(5401, inner=True)),
    "cut_f_val_dmg": (96, 10, p_scallops(5411, dmg=2)),
    "cut_k_val": (96, 12, p_scallops(6401, stripes=8)),
    "cut_k_val_in": (96, 12, p_scallops(6401, stripes=8, inner=True)),
    "cut_k_val_dmg": (96, 12, p_scallops(6411, stripes=8, dmg=2)),
    # tuiles 64 x 64
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "bark": (64, 64, p_bark), "stone": (64, 64, p_stone),
    "dirt": (64, 64, p_dirt), "moss": (64, 64, p_moss), "iron": (64, 64, p_iron), "rope_h": (64, 64, p_rope_h),
    "rope_v": (64, 64, p_rope_v), "linen": (64, 64, p_linen), "ash": (64, 64, p_ash),
    "char": (64, 64, p_char), "brass": (64, 64, p_brass), "anvil": (64, 64, p_anvil), "sack": (64, 64, p_sack),
    "brick_d": (64, 64, p_brick_d), "leather": (64, 64, p_leather), "fabric": (64, 64, p_fabric), "wool": (64, 64, p_wool), "cauldron": (64, 64, p_cauldron),
    "cauldron_rim": (64, 64, p_cauldron_rim), "soot": (64, 64, p_soot),
    # flammes (cut-out, cubes glow_cut_*) : une image par image d'animation
    "cut_flame": (8, 14, p_cut_flame), "cut_flames": (20, 24, p_cut_flames), "cut_flames_b": (20, 24, p_cut_flames_b),
    "cut_flames_c": (20, 24, p_cut_flames_c),
    # decoupes neutres
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["dirt"]])),
    "cut_patch_dirt": (32, 32, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["ash_d"]])),
    "cut_patch_ash": (32, 32, p_cut_patch(V["ash"], V["ash_l"], V["ash_d"], [V["char"], V["char_l"]])),
    "cut_patch_lit": (32, 32, p_cut_patch_lit),
    "cut_grass": (16, 12, p_cut_grass), "cut_fletch": (4, 6, p_cut_fletch), "cut_chain": (4, 16, p_cut_chain),
    # images
    "end": (16, 16, p_end), "block": (16, 16, p_block), "block_l": (16, 16, p_block_l), "block_d": (16, 16, p_block_d),
    "block_s": (16, 16, p_block_s), "anvil_top": (16, 16, p_anvil_top), "glow_coal": (16, 16, p_glow_coal),
    "paper": (8, 10, p_paper), "steel": (3, 16, p_steel), "bread": (8, 6, p_bread), "meat": (8, 8, p_meat),
    "glow_lantern": (10, 14, p_glow_lantern), "glow_flame": (4, 8, p_glow_flame), "glow_ember": (8, 8, p_glow_ember),
    "glow_hot": (8, 8, p_glow_hot), "shadow": (8, 8, p_shadow), "glow_brick": (32, 16, p_glow_brick),
    "stew": (16, 16, p_stew), "water": (16, 16, p_water), "plate": (16, 16, p_plate), "grind": (16, 16, p_grind),
    "taille": (8, 12, p_taille), "cabbage": (8, 8, p_veg("cabbage")), "carrot": (8, 4, p_veg("carrot")),
    "cheese": (8, 8, p_veg("cheese")), "onion": (6, 6, p_veg("onion")),
}
MATERIALS.update(PT.MATERIALS)       # pointes 1.40.1 (lances, fleches, lames effilees)
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 512          # materiaux en y < 512 ; dessous, zones de lumiere cuite des tentes eclairees
# couleur et force du reflet cuit (orange du foyer) : col = base * (1 - k0 f) + BAKE_GLOW * k1 f
BAKE_GLOW = mix(V["g"], V["gd"], 0.5)
BAKE_K = (0.6, 0.95)
# zones (x, y, largeur, hauteur) de lumiere cuite
ZONES = {"bataille_tente_forge_intacte": (0, 512, 512, 256), "bataille_tente_forge_endommagee": (512, 512, 512, 256),
         "bataille_tente_cuisine_intacte": (0, 768, 512, 256),
         "bataille_tente_cuisine_endommagee": (512, 768, 512, 256)}


class Atlas:
    """Atlas du groupe (1024 x 1024) en SEPT versions de MEME disposition : arr[couleur] (6 couleurs) et arr["faction"]
    (tissus en niveaux de gris), + le masque des classes de tissu (mask). Chaque materiau est peint avec la meme graine
    pour toutes les palettes. save(owner) repeint les materiaux et la zone de lumiere cuite de owner, et garde les zones
    des autres tentes telles qu'elles sont dans les fichiers ecrits."""

    def __init__(self):
        global F
        self.regions = {}
        x = y = row = 0
        for name, (w, h, _pa) in MATERIALS.items():
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS (%d)" % (y + row))
        self.arr = {v: self._paint(fabric(v)) for v in ATLASES}
        # masque : classes de tissu par palettes d'essai (seules les cles d'une classe changent)
        ref = self.arr[FACTION]
        cand = set()
        for name in MATERIALS:
            U, Vv, w, h = self.regions[name]
            if not np.array_equal(ref[Vv:Vv + h, U:U + w], self.arr[REF_VARIANT][Vv:Vv + h, U:U + w]):
                cand.add(name)
        cls = np.zeros((TEX, TEX), np.uint8)       # 0 rien, 1 principale, 2 secondaire, 3 galon, 4 blason
        for k, probe in ((1, "main"), (2, "sec"), (3, "trim")):
            a = self._paint(fabric(FACTION, probe), cand)
            a[~self._region_mask(cand)] = ref[~self._region_mask(cand)]
            diff = np.any(a[..., :3] != ref[..., :3], axis=2)
            cls[diff] = k
        U, Vv, w, h = self.regions["blason"]
        cls[Vv:Vv + h, U:U + w] = 4
        self.cls = cls
        self.fabric_mats = set()
        for name in MATERIALS:
            U, Vv, w, h = self.regions[name]
            if (cls[Vv:Vv + h, U:U + w] > 0).any():
                self.fabric_mats.add(name)
        # atlas de faction : tissus ramenes en niveaux de gris purs (luminance)
        fa = self.arr[FACTION]
        sel = (cls > 0) & (cls < 4)
        lum = (0.299 * fa[..., 0] + 0.587 * fa[..., 1] + 0.114 * fa[..., 2]).round().clip(0, 255).astype(np.uint8)
        for c in range(3):
            fa[..., c] = np.where(sel, lum, fa[..., c])
        F = fabric(REF_VARIANT)
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def _paint(self, pal, only=None):
        """Peint tous les materiaux (ou seulement `only`) avec la palette de tissu pal, chacun avec sa graine."""
        global F
        F = pal
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["dirt_d"]
        a[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
            if only is not None and name not in only:
                continue
            u0, v0 = self.regions[name][:2]
            painter(Painter(a, u0, v0, w, h, 3900 + i * 41))
        return a

    def _region_mask(self, names):
        mk = np.zeros((TEX, TEX), bool)
        for name in names:
            U, Vv, w, h = self.regions[name]
            mk[Vv:Vv + h, U:U + w] = True
        return mk

    def mask(self):
        """Masque RGBA : rouge pur / vert pur / bleu pur / jaune pur sur les texels opaques des classes, transparent
        ailleurs."""
        out = np.zeros((TEX, TEX, 4), np.uint8)
        alpha = self.arr[FACTION][..., 3] > 0
        for k, key in ((1, "main"), (2, "sec"), (3, "trim"), (4, "emblem")):
            sel = (self.cls == k) & alpha
            out[sel, :3] = MASK_RGB[key]
            out[sel, 3] = 255
        return out

    def emblem_rects(self):
        U, Vv, w, h = self.regions["blason"]
        return [[U, Vv, U + w, Vv + h]]

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy, zw, zh = ZONES[owner]
            for v in ATLASES:
                self.arr[v][zy:zy + zh, zx:zx + zw] = self.base[v][zy:zy + zh, zx:zx + zw]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))

    def save(self, owner=None):
        import fcntl
        lockp = os.path.join(SCRATCH, ".%s.lock" % ATLAS)
        with open(lockp, "w") as lk:          # deux generateurs du groupe en parallele : lecture-ecriture atomique
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                return self._save(owner)
            finally:
                fcntl.flock(lk, fcntl.LOCK_UN)

    def _save(self, owner=None):
        out = {}
        for v in ATLASES:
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
        Image.fromarray(self.mask(), "RGBA").save(self.path("masque"))
        return out


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


def faction_tex(n, arr=None):
    """Atlas de la faction n tel que le client le fabrique (palette generique de la section E, blason provisoire) :
    gris / 255 x couleur sur les texels du masque, blason (32 x 32) copie dans le carre jaune."""
    A = atlas()
    src = (A.arr[FACTION] if arr is None else arr).astype(float)
    main, sec, trim, emb = FACTION_PAL[n]
    out = src.copy()
    for k, col in ((1, main), (2, sec), (3, trim)):
        sel = A.cls == k
        c = np.array(rgb(col), float)
        out[sel, :3] = src[sel, :3] / 255.0 * c
    U, Vv, w, h = A.regions["blason"]
    em = _emblem_px(emb, w)
    blk = np.zeros((h, w, 3))
    mc, tc = np.array(rgb(main), float), np.array(rgb(trim), float)
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = mc * (0.92 + 0.08 * math.sin(i * 0.5))
            if em[j, i] == 1:
                c = tc
            elif em[j, i] == 2:
                c = mc * 0.45
            if e <= 1:
                c = tc * (0.7 if e == 0 else 1.0)
            blk[j, i] = c
    out[Vv:Vv + h, U:U + w, :3] = blk
    return np.clip(out, 0, 255).astype(np.uint8)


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
    """Modele a boites alignees (dans le monde ou dans un repere tourne) + plans, atlas du groupe A (6 couleurs)."""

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
        b.idx = len(self.boxes)
        b.frame = frame
        if own and frame is not None and frame.parent is None:
            cs = np.array([frame.apply([(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]])
                           for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            dy = getattr(self, "lift", 0.003) - cs[:, 1].min()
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
                cands.append((b.frame is None, vol, b.idx, a, o))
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
        tname = "%s_%s.png" % (ATLAS, REF_VARIANT)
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


# ---------------------------------------------------------------- primitives du groupe J (forge, atelier, campement)
def rbox(m, bone, name, c, s, mat, R, **kw):
    """Boite de taille s centree en c, tournee de R autour de son centre (repere propre)."""
    c = np.asarray(c, float)
    return m.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2, c[0] + s[0] / 2, c[1] + s[1] / 2,
                 c[2] + s[2] / 2, mat, rot=np.asarray(R, float), **kw)


def courses(m, bone, name, x0, x1, y0, y1, z0, z1, rng, heights=(0.28, 0.32, 0.3), lengths=(0.36, 0.44, 0.5),
            jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), mat="block_l", alt=None, alt_p=0.0, front=True):
    """Mur / pilier d'assises de pierres biseautees traversantes (toute l'epaisseur z0..z1), joints decales d'une
    assise a l'autre, pierres en saillie de 0-2 px devant (jz) et derriere (jzb), bouts qui debordent de 0-1 px (jx)
    (meme methode que batlib_c.courses). alt = materiau d'une pierre sur alt_p (pierres plus sombres). Boites dans le
    repere monde : la lumiere cuite du foyer s'y peint. Renvoie les boites."""
    hs, y = [], y0
    while y < y1 - 0.06:
        h = min(rng.choice(heights), y1 - y)
        if y1 - (y + h) < 0.12:
            h = y1 - y
        hs.append((y, h))
        y += h
    boxes = []
    for r, (ya, h) in enumerate(hs):
        xs = [x0]
        x = x0 + rng.choice(lengths) * (0.5 if r % 2 else 1.0)
        while x < x1 - 0.16:
            xs.append(x)
            x += rng.choice(lengths)
        xs.append(x1)
        for i in range(len(xs) - 1):
            a, bx = xs[i], xs[i + 1]
            ja = rng.choice(jx) * P if i == 0 else 0
            jb = rng.choice(jx) * P if i == len(xs) - 2 else 0
            zf = z1 + (rng.choice(jz) * P if front else 0)
            zb = z0 - rng.choice(jzb) * P
            mm = alt if (alt and rng.random() < alt_p) else mat
            boxes.append(m.box(bone, m.uniq("%s_%d_%d" % (name, r, i)), a - ja, ya, zb, bx + jb, ya + h, zf, mm))
    return boxes


def pillar(m, bone, name, x0, x1, y0, y1, z0, z1, rng, heights=(0.28, 0.32, 0.3), mat="block_l", alt=None, alt_p=0.0):
    """Pilier carre (cheminee) : assises de deux pierres, joints croises d'une assise a l'autre (en x puis en z),
    pierres en saillie de 0-1 px sur les quatre faces."""
    hs, y = [], y0
    while y < y1 - 0.06:
        h = min(rng.choice(heights), y1 - y)
        if y1 - (y + h) < 0.12:
            h = y1 - y
        hs.append((y, h))
        y += h
    boxes = []
    for r, (ya, h) in enumerate(hs):
        f = rng.uniform(0.38, 0.62)
        j = [rng.choice((0, 1, 1, 2)) * P * 0.5 for _ in range(6)]
        mm = [alt if (alt and rng.random() < alt_p) else mat for _ in range(2)]
        if r % 2 == 0:
            xm = x0 + (x1 - x0) * f
            boxes.append(m.box(bone, m.uniq("%s_%d_g" % (name, r)), x0 - j[0], ya, z0 - j[1], xm, ya + h, z1 + j[2], mm[0]))
            boxes.append(m.box(bone, m.uniq("%s_%d_d" % (name, r)), xm, ya, z0 - j[3], x1 + j[4], ya + h, z1 + j[5], mm[1]))
        else:
            zm = z0 + (z1 - z0) * f
            boxes.append(m.box(bone, m.uniq("%s_%d_ar" % (name, r)), x0 - j[0], ya, z0 - j[1], x1 + j[2], ya + h, zm, mm[0]))
            boxes.append(m.box(bone, m.uniq("%s_%d_av" % (name, r)), x0 - j[3], ya, zm, x1 + j[4], ya + h, z1 + j[5], mm[1]))
    # ame sombre en retrait de 1/2 px : un joint qui baillerait laisse voir de la pierre, jamais le fond
    boxes.append(m.box(bone, name + "_ame", x0 + P / 2, y0, z0 + P / 2, x1 - P / 2, y1, z1 - P / 2, "block_s"))
    return boxes


def anvil(m, bone, name, c, s=1.0):
    """Enclume de forgeron dans le repere monde (lumiere cuite), bigorne vers -x : pied large a deux degres, taille
    etroite, epaulement, table polie (anvil_top), bigorne conique en trois troncons qui s'effilent (sous le niveau
    de la table), talon plus mince vers +x. c = centre du pied au sol (ou sur un billot)."""
    x, y, z = c
    S = s
    parts = (
        ("pied", -0.27, 0.27, 0.0, 0.07, 0.18, "anvil"),
        ("pied_haut", -0.21, 0.21, 0.07, 0.13, 0.14, "anvil"),
        ("taille", -0.13, 0.13, 0.13, 0.27, 0.095, "anvil"),
        ("epaule", -0.19, 0.22, 0.27, 0.33, 0.125, "anvil"),
    )
    out = []
    for nm, xa, xb, ya, yb, hz, mat in parts:
        out.append(m.box(bone, "%s_%s" % (name, nm), x + xa * S, y + ya * S, z - hz * S, x + xb * S, y + yb * S,
                         z + hz * S, {"all": mat, "-y": None if ya == 0 else mat}, ground=False))
    out.append(m.box(bone, "%s_table" % name, x - 0.23 * S, y + 0.33 * S, z - 0.145 * S, x + 0.25 * S, y + 0.45 * S,
                     z + 0.145 * S, {"all": "anvil", "+y": "anvil_top"}, ground=False))
    out.append(m.box(bone, "%s_talon" % name, x + 0.25 * S, y + 0.37 * S, z - 0.11 * S, x + 0.36 * S, y + 0.445 * S,
                     z + 0.11 * S, {"all": "anvil", "+y": "anvil_top"}, ground=False))
    for i, (xa, xb, ya, yb, hz) in enumerate(((-0.35, -0.23, 0.345, 0.435, 0.105), (-0.45, -0.35, 0.36, 0.425, 0.075),
                                              (-0.53, -0.45, 0.375, 0.415, 0.045))):
        out.append(m.box(bone, "%s_bigorne_%d" % (name, i), x + xa * S, y + ya * S, z - hz * S, x + xb * S, y + yb * S,
                         z + hz * S, "anvil", ground=False))
    return out


def hammer(m, bone, name, c, yaw=0.0, tilt=0.0, L=0.42, s=1.0):
    """Marteau de forge couche : manche de bois (fil le long), tete de fer a panne ; c = centre du manche, au
    dessus du support (y = dessous du manche). yaw autour de y, tilt autour de l'axe du manche."""
    x, y, z = c
    R = rot(x=tilt) @ np.eye(3)
    R = _ry(yaw) @ R
    fr = Frame((x, y, z), R)
    hw = 0.035 * s
    with m.prop(name):
        m.box(bone, name + "_manche", x - L / 2, y, z - hw / 2, x + L / 2, y + hw, z + hw / 2,
              {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        hx = x + L / 2 - 0.035 * s
        m.box(bone, name + "_tete", hx - 0.045 * s, y - 0.01, z - 0.11 * s, hx + 0.045 * s, y + 0.075 * s,
              z + 0.075 * s, "iron", frame=fr)
        m.box(bone, name + "_panne", hx - 0.03 * s, y + 0.005, z + 0.075 * s, hx + 0.03 * s, y + 0.06 * s,
              z + 0.11 * s, "iron", frame=fr)
    return fr


def tongs(m, bone, name, c, yaw=0.0, L=0.55, hot=True, open_=4.0):
    """Tenailles de forgeron couchees : deux branches de fer (de la poignee aux mors) qui se croisent au rivet,
    l'une 1/64 au-dessus de l'autre, rivet incline (aucune face parallele aux branches) ; hot = une barre de fer
    chauffee au rouge serree dans les mors (cube glow). c = point du rivet, y = dessous des branches."""
    x, y, z = c
    out = []
    with m.prop(name):
        for k, sgn in enumerate((1, -1)):
            fr = Frame((x, y, z), _ry(yaw + sgn * open_))
            ya = y + k * (0.026 + 0.018)
            out.append(m.box(bone, "%s_branche_%d" % (name, k), x - L * 0.72, ya, z - 0.014, x + L * 0.28, ya + 0.026,
                             z + 0.014, "iron", frame=fr))
        out.append(rbox(m, bone, name + "_rivet", (x, y + 0.035, z), (0.05, 0.05, 0.05), "iron",
                        _ry(yaw) @ _rx(45.0)))
    if hot:
        fr0 = Frame((x, y, z), _ry(yaw))
        m.box(bone, "glow_%s_fer" % name, x + L * 0.2, y + 0.006, z - 0.022, x + L * 0.2 + 0.24, y + 0.052,
              z + 0.022, "glow_hot", frame=fr0)
    return out


def ladder(m, bone, name, a, b, w=0.48, rungs=7, rail=0.075, d=0.06):
    """Echelle de bois appuyee : deux montants de a (pied, milieu) a b (haut, milieu), barreaux ronds en retrait
    (fil le long), une ligature de corde au sommet ; le repere est souleve juste ce qu'il faut pour que le coin le
    plus bas reste au ras du sol."""
    a, b = np.array(a, float), np.array(b, float)
    u = b - a
    L = float(np.linalg.norm(u))
    side = np.cross(u, [0, 1, 0])
    side /= np.linalg.norm(side)
    R = basis(side, u)
    lowest = min((R @ np.array([sx * (w / 2 + rail / 2), 0, sz * d / 2]))[1] for sx in (-1, 1) for sz in (-1, 1))
    a = a + np.array([0, max(0.0, 0.004 - (a[1] + lowest)), 0])
    fr = Frame(a, R)
    x, y, z = a
    out = []
    for k, sx in enumerate((-1, 1)):
        xc = x + sx * w / 2
        out.append(m.box(bone, "%s_montant_%d" % (name, k), xc - rail / 2, y, z - d / 2, xc + rail / 2, y + L,
                         z + d / 2, {"all": "beam_v", "+y": "end", "-y": None if a[1] < 0.05 else "end"}, frame=fr))
    for i in range(rungs):
        yy = y + L * (i + 0.7) / (rungs + 0.4)
        out.append(m.box(bone, "%s_barreau_%d" % (name, i), x - w / 2 + rail / 2, yy, z - 0.022, x + w / 2 - rail / 2,
                         yy + 0.05, z + 0.022, {"all": "beam_h", "+x": None, "-x": None}, frame=fr))
    return fr, L


def wheel(m, bone, name, c, r, R=None, th=3 * P, rim=3.5 * P, hub=0.19, spokes=8, n_rim=12, spoke_w=1.75 * P,
          spoke_d=1.25 * P, backing=True):
    """Roue a RAYONS (methode de batlib_b.wheel) dans le plan x-y (face +z) puis tournee par R autour de c : jante
    de n_rim troncons (epaisseurs alternees) a bandage de fer, rayons qui partent du moyeu sans se toucher (os
    detail_<name>), moyeu octogonal (deux carres a 45 deg) et chapeau d'essieu de fer. Toute la roue est UN objet
    deplacable (jiggle_holes la deplace d'un bloc, jamais piece par piece)."""
    with m.prop(name):
        return _wheel(m, bone, name, c, r, R, th, rim, hub, spokes, n_rim, spoke_w, spoke_d, backing)


def _wheel(m, bone, name, c, r, R, th, rim, hub, spokes, n_rim, spoke_w, spoke_d, backing):
    c = np.asarray(c, float)
    R0 = np.eye(3) if R is None else np.asarray(R, float)
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    out = []
    for i in range(n_rim):
        a = math.radians(i * da)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + (0.5, -0.25, -1.0)[i % 3] * P
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, rim, t),
                        {"all": "beam_h", "-y": "iron", "+x": "end", "-x": "end"}, R0 @ _rz(i * da + 90.0)))
    sb = m.bone("detail_%s" % name, bone)
    hh = hub * 0.8
    r0 = max(hh - 0.022, spoke_w / 2 / math.tan(math.pi / spokes) + 0.002)
    L = r - r0
    for i in range(spokes):
        ang = i * 360.0 / spokes + 360.0 / spokes / 2
        a = math.radians(ang)
        rm = (r0 + r) / 2
        cc = c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        out.append(rbox(m, sb, "%s_rayon%d" % (name, i), cc, (L, spoke_w, spoke_d), "beam_h", R0 @ _rz(ang)))
    sa = [((i + 0.5) * 360.0 / spokes) % 45.0 for i in range(spokes)]
    phi = max((k * 2.5 for k in range(18)), key=lambda f: min(min(abs(f - a), 45.0 - abs(f - a)) for a in sa))
    out.append(rbox(m, bone, "%s_moyeu" % name, c, (hub * 1.6, hub * 1.6, th + 1.5 * P), "planks", R0 @ _rz(phi + 45.0)))
    out.append(rbox(m, bone, "%s_moyeu2" % name, c, (hub * 1.6, hub * 1.6, th), "planks", R0 @ _rz(phi)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.0625 * P]),
                    (hub * 0.7, hub * 0.7, 1.375 * P), "iron", R0 @ _rz(phi)))
    if backing:
        # fond sombre dans le plan median (carre dont les cotes et les coins restent dans la jante) : les jours entre
        # les rayons restent sombres (bois dans l'ombre derriere la roue), jamais des fentes sur ce qui est derriere
        hb = (r - rim / 2) / math.cos(math.radians(180.0 / n_rim)) + 0.01
        assert hb * math.sqrt(2) < r + rim / 2 - 0.01, "fond de roue trop grand"
        out.append(rbox(m, bone, "%s_fond" % name, c + R0 @ np.array([0, 0, -0.025 * P]), (2 * hb, 2 * hb, 0.55 * P),
                        "shadow", R0 @ _rz(phi + 11.25)))
    return out


def fire_flip(m, bone, name, c, h, w, frames=3, tongues=2, yaw0=45.0):
    """Flammes animees en images successives (os flip_<name>_f<k>, ~5 i/s) : dans chaque image, une flamme
    principale en deux plans croises (cut_flames / cut_flames_b / cut_flames_c a tour de role) et `tongues` petites
    langues isolees (cut_flame), cubes glow_cut_*. Les lacets different TOUS (modulo 180 deg) d'une image et d'une
    langue a l'autre : jamais deux plans paralleles qui se recouvrent. c = centre du pied."""
    x, y, z = c
    imgs = ("cut_flames", "cut_flames_b", "cut_flames_c")
    rng = random.Random(zlib.crc32((m.name + name).encode()))
    out = []
    for k in range(frames):
        fb = m.bone("flip_%s_f%d" % (name, k), bone, pivot=(x, y, z))
        out.append(fb)
        hk = h * (1.0, 0.9, 1.08)[k % 3]
        for i in range(2):
            a = math.radians(yaw0 + 30.0 * k + 90.0 * i)
            m.sprite(fb, "glow_flamme_%s_%d_%d" % (name, k, i), (x, y + hk / 2, z), w * (1.0 - 0.08 * i), hk,
                     basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0)), imgs[(k + i) % 3], flip=bool(i))
        for t in range(tongues):
            a = math.radians(yaw0 - 45.0 + 60.0 * k + 30.0 * t)
            ang = rng.uniform(0, 6.283)
            dx, dz = w * 0.32 * math.cos(ang), w * 0.25 * math.sin(ang)
            ht = h * rng.uniform(0.38, 0.55)
            m.sprite(fb, "glow_langue_%s_%d_%d" % (name, k, t), (x + dx, y + ht / 2, z + dz), w * 0.32, ht,
                     basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0)), "cut_flame", flip=bool(t))
    return out


def embers_bed(m, bone, name, lo, hi, y, rng, n=6, s=(0.06, 0.11), mat="glow_coal"):
    """Lit de braises (cubes glow dans bone, os pulse_) : petits morceaux de charbon incandescent sans chevauchement
    (jamais de faces coplanaires)."""
    rects = []
    out = []
    tries = 0
    while len(out) < n and tries < 200:
        tries += 1
        a, b = rng.uniform(*s), rng.uniform(*s)
        x = rng.uniform(lo[0] + a / 2, hi[0] - a / 2)
        z = rng.uniform(lo[1] + b / 2, hi[1] - b / 2)
        if any(x - a / 2 < r_[1] + 0.012 and r_[0] - 0.012 < x + a / 2 and z - b / 2 < r_[3] + 0.012 and
               r_[2] - 0.012 < z + b / 2 for r_ in rects):
            continue
        rects.append((x - a / 2, x + a / 2, z - b / 2, z + b / 2))
        k = len(out)
        yy = y + 0.021 * (k % 3)
        out.append(m.box(bone, "glow_%s_%d" % (name, k), x - a / 2, y, z - b / 2, x + a / 2,
                         yy + 0.045 + 0.023 * ((k + 1) % 3), z + b / 2, mat, ground=False))
    return out


def bench(m, bone, name, lo, hi, h=0.45, top_th=0.08, leg=0.09):
    """Banc de campagne : assise de planches, quatre pieds, deux traverses."""
    x0, z0 = lo
    x1, z1 = hi
    m.box(bone, name + "_assise", x0, h - top_th, z0, x1, h, z1, {"all": "planks", "+x": "end", "-x": "end"})
    e = 0.06
    for i, xa in enumerate((x0 + e, x1 - e - leg)):
        for j, za in enumerate((z0 + 0.04, z1 - 0.04 - leg)):
            m.beam(bone, "%s_pied_%d%d" % (name, i, j), xa, 0.0, za, xa + leg, h - top_th, za + leg)
        m.beam(bone, "%s_trav_%d" % (name, i), xa + leg * 0.2, 0.12, z0 + 0.04 + leg, xa + leg * 0.8, 0.19,
               z1 - 0.04 - leg)


def saw(m, bone, name, c, yaw=0.0, L=0.5):
    """Scie de charpentier couchee : lame d'acier, poignee de bois. c = centre de la lame (y = dessous)."""
    x, y, z = c
    fr = Frame((x, y, z), _ry(yaw))
    with m.prop(name):
        m.box(bone, name + "_lame", x - L / 2, y, z - 0.07, x + L / 2, y + 0.022, z + 0.06,
              {"all": "steel", "+y": "anvil_top"}, frame=fr)
        m.box(bone, name + "_poignee", x + L / 2 - 0.01, y, z - 0.06, x + L / 2 + 0.14, y + 0.045, z + 0.07,
              {"all": "beam_h", "+x": "end"}, frame=fr)
    return fr


def spear(m, bone, name, a, b, w=0.06, tip=0.3):
    """Lance : hampe de bois de a (pied) a b (haut de la hampe) ; fer en feuille de laurier ACERE (deux plans croises
    decoupes : nervure claire, fils, liseré sombre) sur une douille OCTOGONALE de fer, collet de laiton (grandes
    lances), ligature de corde sous la douille. Renvoie (repere de la hampe, longueur)."""
    with m.prop(m._prop or name):        # objet deplacable d'un bloc (sauf s'il fait deja partie d'un objet)
        bx, fr, L = rod(m, bone, name + "_hampe", a, b, w=w, mat="beam_v")
        me = sys.modules[__name__]
        PT.spearhead(me, m, bone, name, fr, fr.pivot, "x", L / 2, w, tip, collar=w >= 0.1 and "brass")
        lash(m, m.detail, name + "_ligature", fr, L, (L - 0.2 - 0.6 * w) / L, w=w, n=3 if w >= 0.1 else 2,
             cross=w >= 0.1)
    return fr, L


def arrow_up(m, bone, name, a, b, w=0.045, head=0.2):
    """Fleche dressee, fer en haut (caisse de fleches) : hampe de a (pied, dans la caisse) a b (haut de la hampe),
    douille de fer 3D et fer de fleche en deux plans croises decoupes (feuille effilee, nervure, liseré sombre)."""
    bx, fr, L = rod(m, bone, name + "_hampe", a, b, w=w, mat="beam_v")
    PT.arrowhead(sys.modules[__name__], m, bone, name, fr, fr.pivot, "x", L / 2, w / 2, head=head, shaft=bx)
    return fr, L


def sack(m, bone, name, c, w=0.32, h=0.42, d=0.28, yaw=0.0):
    """Sac de vivres en jute : panse, col noue (lien de corde), oreilles."""
    x, y, z = c
    R = _ry(yaw)
    with m.prop(name):
        rbox(m, bone, name + "_panse", (x, y + h * 0.4, z), (w, h * 0.8, d), {"all": "sack", "-y": None}, R)
        rbox(m, bone, name + "_haut", (x, y + h * 0.86, z), (w * 0.62, h * 0.14, d * 0.62), "sack", R)
        rbox(m, bone, name + "_lien", (x, y + h * 0.95, z), (w * 0.4, h * 0.06, d * 0.4), "rope_h", R)


def plank_stack(m, bone, name, x0, x1, y0, z0, z1, n, rng, th=0.09, mat="planks"):
    """Pile de planches de charpente : n planches de longueurs et de decalages differents (fil le long de x)."""
    out = []
    y = y0
    for i in range(n):
        dx0, dx1 = rng.uniform(0, 0.12), rng.uniform(0, 0.12)
        dz = rng.uniform(-0.04, 0.04)
        out.append(m.box(bone, "%s_%d" % (name, i), x0 + dx0, y, z0 + dz, x1 - dx1, y + th, z1 + dz,
                         {"all": mat, "+x": "end", "-x": "end"}))
        y += th
    return out


def log(m, bone, name, c, L, r, yaw=0.0):
    """Buche / rondin couche : ecorce, bouts en bois de bout."""
    x, y, z = c
    return rbox(m, bone, name, (x, y + r, z), (L, 2 * r, 2 * r * 0.92), {"all": "bark", "+x": "end", "-x": "end"},
                _ry(yaw))


def roof_panel(m, bone, name, ridge, eave, z0, z1, top="cut_roof", under="cut_roof_in", off=0.022, flip=False):
    """Pan d'auvent tendu (PLANS) : bord haut sur la ligne ridge (x, y), bord bas sur eave (x, y), de z0 a z1 ;
    dessus de la couleur (top) et doublure dans l'ombre (under, meme decoupe) decalee de 2 x off sous le dessus."""
    rx_, ry_ = ridge
    ex, ey = eave
    up = np.array([rx_ - ex, ry_ - ey, 0.0])
    Ls = float(np.linalg.norm(up))
    R = basis((0, 0, 1.0), up)
    if R[1, 2] < 0:                       # normale vers le haut (le dessus est vu du ciel)
        R = basis((0, 0, -1.0), up)
    n = R[:, 2]
    c = np.array([(rx_ + ex) / 2, (ry_ + ey) / 2, (z0 + z1) / 2])
    W = abs(z1 - z0)
    out = [m.sprite(bone, name, tuple(c + n * off), W, Ls, R, top, flip=flip)]
    if under:
        out.append(m.sprite(bone, name + "_dessous", tuple(c - n * off), W, Ls, R, under, flip=flip))
    return out


def roof_sag(m, bone, name, ridge, eave, z0, z1, sag=0.1, n=3, top="cut_roof", under="cut_roof_in", off=0.022,
             ext=0.05):
    """Pan d'auvent AFFAISSE entre la faitiere (ridge = (x, y)) et le bord bas (eave) : n troncons de plans, chacun
    pendu a son angle propre (jamais paralleles entre eux), avec sa tranche de l'image (continue de la faitiere au
    bord dechire du bas), dessus de la couleur et doublure dans l'ombre (meme decoupe) ; troncons allonges de ext
    (pas de jour aux coudes). Renvoie les points (x, y) de la ligne affaissee (pour les lambrequins)."""
    pts = sag_points((ridge[0], ridge[1], 0.0), (eave[0], eave[1], 0.0), sag, n)
    segl = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(n)]
    tot, acc = sum(segl), 0.0
    W = abs(z1 - z0)
    zc = (z0 + z1) / 2
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        up = a - b
        R = basis((0, 0, 1.0), up)
        sgn = 1.0
        if R[1, 2] < 0:
            R = basis((0, 0, -1.0), up)
            sgn = -1.0
        nn = R[:, 2]
        c = (a + b) / 2
        c = np.array([c[0], c[1], zc])
        v0, v1 = acc / tot, (acc + segl[i]) / tot
        acc += segl[i]
        sub = (0.0, v0, 1.0, v1) if sgn > 0 else (1.0, v0, 0.0, v1)
        m.sprite(bone, "%s_%d" % (name, i), tuple(c + nn * off), W, segl[i] + ext, R, top, sub=sub)
        if under:
            m.sprite(bone, "%s_%d_dessous" % (name, i), tuple(c - nn * off), W, segl[i] + ext, R, under, sub=sub)
    return [(float(p[0]), float(p[1])) for p in pts]


def roof_sag_z(m, bone, name, back, front, x0, x1, sag=0.08, n=2, top="cut_roof", under="cut_roof_in", off=0.022,
               ext=0.05, flip=False):
    """Pan d'auvent affaisse en pente vers l'AVANT : bord haut a l'arriere (back = (z, y)), bord bas dechire devant
    (front = (z, y)), de x0 a x1 ; n troncons a angles propres, image continue, dessus de la couleur et doublure
    dans l'ombre (meme decoupe)."""
    pts = sag_points((0.0, back[1], back[0]), (0.0, front[1], front[0]), sag, n)
    segl = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(n)]
    tot, acc = sum(segl), 0.0
    W = abs(x1 - x0)
    xc = (x0 + x1) / 2
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        up = a - b
        R = basis((1.0, 0, 0), up)
        if R[1, 2] < 0:
            R = basis((-1.0, 0, 0), up)
        nn = R[:, 2]
        c = (a + b) / 2
        c = np.array([xc, c[1], c[2]])
        v0, v1 = acc / tot, (acc + segl[i]) / tot
        acc += segl[i]
        sub = (0.0, v0, 1.0, v1)
        m.sprite(bone, "%s_%d" % (name, i), tuple(c + nn * off), W, segl[i] + ext, R, top, sub=sub, flip=flip)
        if under:
            m.sprite(bone, "%s_%d_dessous" % (name, i), tuple(c - nn * off), W, segl[i] + ext, R, under, sub=sub,
                     flip=flip)
    return [(float(p[2]), float(p[1])) for p in pts]


def banner(m, bone, name, x0, x1, ytop, length, z, k, mat="cut_banner"):
    """Banniere pendue a une traverse (plan x-y) dans l'os wave_<k> (pivot au milieu du bord haut)."""
    wb = m.bone("wave_%d" % k, bone, pivot=((x0 + x1) / 2, ytop, z))
    m.plane_xy(wb, name, x0, max(0.03, ytop - length), x1, ytop, z, mat)
    return wb


def swag_roof(m, bone, name, fa, fb, ba, bb, sag_f, sag_b, n, top="cut_roof", under="cut_roof_in"):
    """Toit de toile en UN SEUL FESTON : bord avant fa -> fb affaisse de sag_f (courbe continue), bord arriere
    ba -> bb affaisse de sag_b ; n troncons (plans) a angles propres, image continue en u ; dessus de la couleur
    toujours AU-DESSUS, doublure dans l'ombre (meme decoupe) dessous. Renvoie la ligne avant [(x, y)]."""
    F = sag_points(fa, fb, sag_f, n)
    B = sag_points(ba, bb, sag_b, n)
    for i in range(n):
        a, b = F[i], F[i + 1]
        down = (B[i] + B[i + 1]) / 2 - (a + b) / 2
        L = float(np.linalg.norm(down)) + 0.08
        sub = (i / n, 0.0, (i + 1) / n, 1.0)
        un = (b - a) / np.linalg.norm(b - a)
        dp = down - un * np.dot(down, un)
        up = 1.0 if np.cross(un, -dp)[1] > 0 else -1.0
        hang_cloth(m, bone, "%s_%d" % (name, i), a, b, L, top, down=tuple(down), off=0.022 * up, sub=sub, wext=0.1)
        if under:
            hang_cloth(m, bone, "%s_%d_dessous" % (name, i), a, b, L, under, down=tuple(down), off=-0.022 * up,
                       sub=sub, wext=0.1)
    return [(float(p[0]), float(p[1])) for p in F]


def sag_y(fa, fb, sag, x):
    """Hauteur de la ligne affaissee fa -> fb (parabole de sag) a l'abscisse x."""
    t = (x - fa[0]) / (fb[0] - fa[0])
    return fa[1] + (fb[1] - fa[1]) * t - sag * 4 * t * (1 - t)


def valance_run(m, name, pts, z, length, mat, k0, per=2, zoff=0.026, overlap=0.035, rng=None, var=(0.8, 1.12),
                mirror=False, parent=None):
    """Lambrequin dechire qui pend VERTICALEMENT sous une ligne brisee pts = [(x, y), ...] (bord avant d'un auvent
    affaisse) : un os wave_<k> par troncon (pivot au milieu de son bord haut), `per` plans par troncon (plan x-y),
    decales en z de 0 / zoff a tour de role (jamais coplanaires), longueurs inegales (var), image continue le long
    de la ligne (mirror = miroir). Renvoie le prochain numero d'os wave_ libre."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    segs = [(np.array(pts[i], float), np.array(pts[i + 1], float)) for i in range(len(pts) - 1)]
    tot = sum(abs(b[0] - a[0]) for a, b in segs)
    xs0 = min(p[0] for p in pts)
    k = k0
    cnt = 0
    for si, (a, b) in enumerate(segs):
        mid = (a + b) / 2
        wb = m.bone("wave_%d" % k, parent, pivot=(float(mid[0]), float(max(a[1], b[1])), z))
        k += 1
        for j in range(per):
            t0, t1 = j / per, (j + 1) / per
            p0, p1 = a + (b - a) * t0, a + (b - a) * t1
            ytop = (p0[1] + p1[1]) / 2 + abs(p1[1] - p0[1]) / 2 * 0.7
            L = length * rng.uniform(*var)
            x0, x1 = min(p0[0], p1[0]) - overlap, max(p0[0], p1[0]) + overlap
            u0, u1 = (x0 - xs0) / tot, (x1 - xs0) / tot
            u0, u1 = max(0.0, min(1.0, u0)), max(0.0, min(1.0, u1))
            if mirror:
                u0, u1 = 1 - u0, 1 - u1
            f = max(0.0, 1.0 - min(1.0, L / (length * var[1])))
            zz = z + (zoff if cnt % 2 else 0.0)
            cnt += 1
            m.plane_xy(wb, "%s_%d_%d" % (name, si, j), x0, max(0.03, ytop - L), x1, ytop, zz, mat, sub=(u0, f, u1, 1.0))
    return k


def side_valance(m, name, x, y, z0, z1, length, mat, k, sub=(0.0, 0.0, 1.0, 1.0), parent=None):
    """Lambrequin pendant sur un cote (plan z-y sous le bord haut a la hauteur y, en x) dans l'os wavez_<k>."""
    wb = m.bone("wavez_%d" % k, parent, pivot=(x, y, (z0 + z1) / 2))
    m.plane_zy(wb, name, z0, max(0.03, y - length), z1, y, x, mat, sub=sub)
    return wb


# ---------------------------------------------------------------- lumiere cuite (reflet chaud des lanternes)


# ---------------------------------------------------------------- primitives du champ de bataille
def rod(m, bone, name, a, b, w=0.17, mat="bark", end="end", d=None):
    """Perche / poteau droit de a a b (section w x w, ou w x d), boite unique dans un repere tourne. Un pied pose au
    sol est raccourci juste ce qu'il faut pour que le coin le plus bas reste au ras du sol (jamais dessous).
    Renvoie (boite, repere, longueur)."""
    a, b = np.array(a, float), np.array(b, float)
    u = b - a
    L = float(np.linalg.norm(u))
    un = u / L
    side = np.cross(u, [0, 0, 1.0])
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1.0, 0, 0])
    R = basis(u, np.cross(side, u))          # colonne 0 = axe de la perche
    c = (a + b) / 2
    fr = Frame(c, R)
    d = d or w
    x0 = -L / 2
    if a[1] < 0.05 and un[1] > 0.2:
        ylow = a[1] - abs(R[1, 1]) * w / 2 - abs(R[1, 2]) * d / 2
        x0 += max(0.0, 0.004 - ylow) / un[1]
    bx = m.box(bone, name, c[0] + x0, c[1] - w / 2, c[2] - d / 2, c[0] + L / 2, c[1] + w / 2, c[2] + d / 2,
               {"all": mat, "+x": end, "-x": None if a[1] < 0.05 else end}, frame=fr)
    return bx, fr, L


def pole_point(fr, L, t):
    """Point de l'axe d'une perche (repere fr, longueur L) a la fraction t (0 = pied, 1 = sommet)."""
    return fr.apply(fr.pivot + np.array([-L / 2 + t * L, 0, 0]))


def lash(m, bone, name, fr, L, t, w=0.17, n=3, mat="rope_v", cross=True):
    """Ligature de corde autour d'une perche (repere fr, longueur L) a la fraction t : n tours en saillie de 1/2 a
    1 px, et un tour en biais (corde croisee) par-dessus."""
    c = fr.pivot
    x = -L / 2 + t * L
    out = []
    for i in range(n):
        g = w / 2 + P * (0.6 + 0.35 * (i % 2))
        xx = c[0] + x - 0.09 + i * 0.065
        out.append(m.box(bone, "%s_%d" % (name, i), xx, c[1] - g, c[2] - g, xx + P * 1.1, c[1] + g, c[2] + g, mat,
                         frame=fr))
    if cross:
        g = w / 2 + P * 1.5
        cc = (c[0] + x, c[1], c[2])
        fx = Frame(cc, _rz(35), fr)
        out.append(m.box(bone, "%s_x" % name, cc[0] - P * 0.6, cc[1] - g, cc[2] - g, cc[0] + P * 0.6, cc[1] + g,
                         cc[2] + g, mat, frame=fx))
    return out


def hang_cloth(m, bone, name, a, b, length, mat, down=(0, -1, 0), off=0.0, sub=None, flip=False, wext=0.0):
    """Toile pendante (PLAN) dont le bord haut va de a a b et qui descend de length selon down (projete pour etre
    perpendiculaire au bord) ; off = decalage selon la normale (doublure). Renvoie le plan."""
    a, b = np.array(a, float), np.array(b, float)
    u = b - a
    W = float(np.linalg.norm(u)) + wext
    un = u / np.linalg.norm(u)
    d = np.array(down, float)
    d = d - un * np.dot(d, un)
    d /= np.linalg.norm(d)
    R = basis(un, -d)
    c = (a + b) / 2 + d * length / 2 + R[:, 2] * off
    return m.sprite(bone, name, tuple(c), W, length, R, mat, sub=sub, flip=flip)


def sag_points(a, b, sag, n):
    """n + 1 points de a a b sur une parabole qui pend de sag (blocs) sous la corde au milieu (toile affaissee)."""
    a, b = np.array(a, float), np.array(b, float)
    return [a + (b - a) * t - np.array([0.0, sag * 4 * t * (1 - t), 0.0]) for t in np.linspace(0.0, 1.0, n + 1)]


def swag(m, bone, name, pts, length, mat, zstep=0.024, wext=0.08, lens=None, mirror=False, vsub=(0.0, 1.0)):
    """Bord de toile qui pend en courbe entre deux perches : un pan par troncon de la ligne brisee pts (de gauche a
    droite, cf. sag_points), chacun pendu perpendiculairement a SON troncon (angles differents), avec sa tranche de
    l'image (continue d'un pan a l'autre ; mirror = image en miroir), decales en z de zstep un pan sur deux (jamais
    coplanaires) et elargis de wext (pas de jour aux coudes)."""
    segl = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    tot, acc, out = sum(segl), 0.0, []
    for i in range(len(pts) - 1):
        u0, u1 = acc / tot, (acc + segl[i]) / tot
        acc += segl[i]
        if mirror:
            u0, u1 = 1 - u0, 1 - u1
        dz = np.array([0.0, 0.0, zstep * (i % 2)])
        out.append(hang_cloth(m, bone, "%s_%d" % (name, i), pts[i] + dz, pts[i + 1] + dz, lens[i] if lens else length,
                              mat, sub=(u0, vsub[0], u1, vsub[1]), wext=wext))
    return out


def valance(m, bone, name, a, b, n, length, mat, zoff=0.03, flip=False, lens=None, overlap=0.03):
    """Bord de toile qui pend VERTICALEMENT sous une ligne inclinee a -> b (pan avant d'un toit en pente) : n plans
    verticaux (plan x-y) dont le haut suit la ligne, decales en z de +-zoff a tour de role (jamais coplanaires), chacun
    avec sa tranche de l'image mat (sous-rectangle). lens = longueurs propres (lanieres plus ou moins longues)."""
    a, b = np.array(a, float), np.array(b, float)
    out = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0, p1 = a + (b - a) * t0, a + (b - a) * t1
        ytop = (p0[1] + p1[1]) / 2 + abs(p1[1] - p0[1]) / 2 * 0.6
        L = (lens[i] if lens else length)
        x0, x1 = min(p0[0], p1[0]) - overlap, max(p0[0], p1[0]) + overlap
        z = (p0[2] + p1[2]) / 2 + (zoff if i % 2 else 0.0)
        f = 1.0 - min(1.0, L / length)
        sub = (t0, f, t1, 1.0) if not flip else (t1, f, t0, 1.0)
        out.append(m.plane_xy(bone, "%s_%d" % (name, i), x0, max(0.03, ytop - L), x1, ytop, z, mat, sub=sub))
    return out


def lantern(m, bone, name, pos, k, scale=1.0, hang=False, chain=0.0):
    """Lanterne de fer (socle, 4 montants, vitre lumineuse glow_ dans flicker_k, toit, chapeau, anneau) posee en pos
    (dessous) ; hang=True : suspendue au crochet pos par une tige de longueur chain, dans un os sway_k (pivot au
    crochet). fx_flame_k au-dessus. Renvoie le centre lumineux."""
    x, y, z = pos
    s = scale
    w = 0.24 * s
    if hang:
        par = m.bone("sway_%d" % k, bone, pivot=(x, y, z))
        m.box(par, "%s_tige" % name, x - P / 2, y - chain, z - P / 2, x + P / 2, y, z + P / 2, "iron")
        y = y - chain - (2 * P + 0.27 + 6 * P) * s
    else:
        par = bone
    with m.prop(name):
        m.box(par, "%s_socle" % name, x - w / 2 - P, y, z - w / 2 - P, x + w / 2 + P, y + 2 * P * s, z + w / 2 + P, "iron")
        y1 = y + 2 * P * s
        hgl = 0.27 * s
        t = 1.4 * P
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box(par, "%s_montant_%d%d" % (name, sx > 0, sz > 0), x + sx * w / 2 - (t if sx > 0 else 0), y1,
                      z + sz * w / 2 - (t if sz > 0 else 0), x + sx * w / 2 + (0 if sx > 0 else t), y1 + hgl,
                      z + sz * w / 2 + (0 if sz > 0 else t), "iron")
        y2 = y1 + hgl
        m.box(par, "%s_toit" % name, x - w / 2 - P, y2, z - w / 2 - P, x + w / 2 + P, y2 + 2 * P * s, z + w / 2 + P, "iron")
        m.box(par, "%s_chapeau" % name, x - w / 4, y2 + 2 * P * s, z - w / 4, x + w / 4, y2 + 4 * P * s, z + w / 4, "iron")
        m.box(par, "%s_anneau" % name, x - 1.5 * P, y2 + 4 * P * s, z - P / 2, x + 1.5 * P, y2 + 6 * P * s, z + P / 2,
              "iron")
    fl = m.bone("flicker_%d" % k, par, pivot=(x, y1, z))
    with m.prop(name):                   # la vitre suit la lanterne si jiggle_holes la deplace
        m.box(fl, "glow_vitre_%s" % name, x - w / 2 + P * 0.5, y1 - P * 0.5, z - w / 2 + P * 0.5,
              x + w / 2 - P * 0.5, y2 + P * 0.5, z + w / 2 - P * 0.5, "glow_lantern")
    m.fx("fx_flame_%d" % k, (x, y2 + 6 * P * s + 0.05, z))
    return (x, (y1 + y2) / 2, z)


def table(m, bone, name, lo, hi, h=0.62, top_th=0.1, leg=0.12, stretcher=True, apron=True):
    """Table de campagne : plateau de planches, 4 pieds, traverses basses, ceinture avant."""
    x0, z0 = lo
    x1, z1 = hi
    m.box(bone, name + "_plateau", x0, h - top_th, z0, x1, h, z1, {"all": "planks", "+x": "end", "-x": "end"})
    e = 0.07
    for i, (xa, za) in enumerate(((x0 + e, z0 + e), (x1 - e - leg, z0 + e), (x0 + e, z1 - e - leg),
                                  (x1 - e - leg, z1 - e - leg))):
        m.beam(bone, "%s_pied_%d" % (name, i), xa, 0.0, za, xa + leg, h - top_th, za + leg)
    if stretcher:
        m.beam(bone, name + "_trav_g", x0 + e + leg * 0.25, 0.14, z0 + e + leg, x0 + e + leg * 0.75, 0.22, z1 - e - leg)
        m.beam(bone, name + "_trav_d", x1 - e - leg * 0.75, 0.14, z0 + e + leg, x1 - e - leg * 0.25, 0.22, z1 - e - leg)
    if apron:
        m.beam(bone, name + "_ceinture", x0 + e + leg, h - top_th - 0.09, z1 - e - leg + P, x1 - e - leg, h - top_th,
               z1 - e - P)


def barrel(m, bone, name, c, r=0.3, h=0.8):
    """Tonneau : prisme octogonal (trois boites croisees), deux cercles de fer, fond en bois de bout."""
    x, y, z = c
    with m.prop(name):
        m.box(bone, name + "_ame", x - r * 0.72, y, z - r * 0.72, x + r * 0.72, y + h, z + r * 0.72,
              {"all": "planks_v", "+y": "end", "-y": "end"})
        m.box(bone, name + "_douelles_x", x - r, y + 0.05, z - r * 0.42, x + r, y + h - 0.05, z + r * 0.42,
              {"all": "planks_v", "+y": "end", "-y": "end"})
        m.box(bone, name + "_douelles_z", x - r * 0.42, y + 0.08, z - r, x + r * 0.42, y + h - 0.08, z + r,
              {"all": "planks_v", "+y": "end", "-y": "end"})
        for i, yy in enumerate((y + h * 0.2, y + h * 0.7)):
            m.box(bone, "%s_cercle_x_%d" % (name, i), x - r - P * 0.6, yy, z - r * 0.42 - P * 0.6, x + r + P * 0.6,
                  yy + 0.06, z + r * 0.42 + P * 0.6, "iron")
            m.box(bone, "%s_cercle_z_%d" % (name, i), x - r * 0.42 - P * 0.6, yy + 0.01, z - r - P * 0.6,
                  x + r * 0.42 + P * 0.6, yy + 0.07, z + r + P * 0.6, "iron")


def bed(m, bone, name, lo, hi, h=0.42):
    """Lit de camp : pieds, longerons, fond, matelas de lin, couverture de laine, oreiller, tete de lit."""
    x0, z0 = lo
    x1, z1 = hi
    for i, (xa, za) in enumerate(((x0, z0), (x1 - 0.1, z0), (x0, z1 - 0.1), (x1 - 0.1, z1 - 0.1))):
        m.beam(bone, "%s_pied_%d" % (name, i), xa, 0.0, za, xa + 0.1, h - 0.2, za + 0.1)
    m.beam(bone, name + "_long_av", x0, h - 0.2, z1 - 0.1, x1, h - 0.06, z1)
    m.beam(bone, name + "_long_ar", x0, h - 0.2, z0, x1, h - 0.06, z0 + 0.1)
    m.box(bone, name + "_fond", x0 + 0.1, h - 0.16, z0 + 0.1, x1 - 0.1, h - 0.08, z1 - 0.1, "planks")
    m.box(bone, name + "_matelas", x0 + 0.04, h - 0.06, z0 + 0.03, x1 - 0.04, h + 0.08, z1 - 0.03, "linen")
    m.box(bone, name + "_couverture", x0 + (x1 - x0) * 0.42, h + 0.02, z0 + 0.01, x1 - 0.02, h + 0.12, z1 + 0.02,
          "wool")
    m.box(bone, name + "_oreiller", x0 + 0.1, h + 0.08, z0 + 0.1, x0 + 0.4, h + 0.19, z1 - 0.1, "linen")
    m.beam(bone, name + "_tete", x0 - 0.04, 0.0, z0 + 0.02, x0 + 0.06, h + 0.32, z1 - 0.02)


def bandages(m, bone, name, c, n=3, rng=None):
    """Rouleaux de bandages (lin) : petits rouleaux couches, une bande deroulee."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    x, y, z = c
    for i in range(n):
        dx, dz = (i - (n - 1) / 2) * 0.14, rng.uniform(-0.03, 0.03)
        r = 0.05 + 0.012 * (i % 2)
        m.box(bone, "%s_%d" % (name, i), x + dx - r, y, z + dz - 0.08, x + dx + r, y + 2 * r, z + dz + 0.08, "linen",
              rot=rot(y=rng.uniform(-25, 25)))


def flame(m, bone, name, base, k, h, w, mat="cut_flame", yaw=45.0):
    """Flamme : deux plans croises (cubes glow_cut_*, image de langue effilee : bord orange fonce, coeur jaune) dans
    l'os flicker_k, pivot au pied (la flamme s'etire depuis sa base). Renvoie l'os."""
    x, y, z = base
    fl = m.bone("flicker_%d" % k, bone, pivot=(x, y, z))
    for i, a in enumerate((yaw, yaw + 90.0)):
        ar = math.radians(a)
        m.sprite(fl, "glow_flamme_%s_%d" % (name, i), (x, y + h / 2, z), w, h,
                 basis((math.cos(ar), 0, -math.sin(ar)), (0, 1, 0)), mat, flip=bool(i))
    return fl


def candle(m, bone, name, pos, k, h=0.16, w=0.07):
    """Bougie allumee : cire, meche, flamme effilee en plans croises dans flicker_k."""
    x, y, z = pos
    with m.prop(name):
        m.box(bone, name, x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2, "wax")
        flame(m, bone, name, (x, y + h + 0.005, z), k, h=0.2, w=0.11, yaw=30.0 + 25.0 * (k % 3))


def sword(m, bone, name, base, yaw=0.0, lean=(0.0, 0.0), L=1.05, s=1.0):
    """Epee plantee : lame d'acier EFFILEE (arete, demi-lames inclinees, pointe dans le sol), garde, fusee, pommeau ;
    repere tourne autour du point d'entree dans le sol."""
    x, y, z = base
    fr = Frame((x, y, z), rot(x=lean[1], z=lean[0]) @ rot(y=yaw))
    bl = 0.62 * L
    with m.prop(name):
        # lame effilee (1.40.1) : arete centrale, demi-lames inclinees dont les fils convergent vers la pointe enfouie
        PT.tapered_blade(sys.modules[__name__], m, bone, name + "_lame", fr, (x, y, z), y - 0.06, y + bl, 0.11 * s,
                         0.05 * s, ground_ratio=0.62)
        m.box(bone, name + "_garde", x - 0.19 * s, y + bl, z - 0.035 * s, x + 0.19 * s, y + bl + 0.06 * s,
              z + 0.035 * s, "brass", frame=fr)
        m.box(bone, name + "_fusee", x - 0.03 * s, y + bl + 0.06 * s, z - 0.03 * s, x + 0.03 * s, y + bl + 0.24 * s,
              z + 0.03 * s, "wool", frame=fr)
        m.box(bone, name + "_pommeau", x - 0.05 * s, y + bl + 0.24 * s, z - 0.045 * s, x + 0.05 * s,
              y + bl + 0.31 * s, z + 0.045 * s, "brass", frame=fr)
    return fr


def arrow(m, bone, name, base, lean=(0.0, 0.0), L=0.55, fletch="cut_feather"):
    """Fleche plantee (fer enfoui, empennage en haut) : hampe, empennage de deux PLANS croises decoupes (plumes en
    miroir a encoches, bande), encoche de corne (nock) 3D au bout."""
    x, y, z = base
    fr = Frame((x, y, z), rot(x=lean[1], z=lean[0]))
    s = 0.017
    with m.prop(name):
        m.box(bone, name, x - s, y + 0.02, z - s, x + s, y + L, z + s,
              {"all": "beam_v", "-y": None, "+y": "end"}, frame=fr)
        PT.fletching(sys.modules[__name__], m, bone, name, fr, (x, y, z), "y", L, s, fs=0.8, mat=fletch)
    return fr


def campfire(m, bone, name, c, k_flick, k_pulse, rng, r=0.55, extra=(1, 2)):
    """Feu de camp ALLUME : cercle de pierres, buches croisees carbonisees, lit de braises (pulse_), flamme principale
    a trois langues (plans croises glow_cut_ dans flicker_k_flick) et deux langues isolees de hauteurs differentes
    (flicker_<extra> : chacune son rythme), points fx_ember / fx_smoke. Renvoie le centre lumineux."""
    cx, cz = c
    for i in range(10):
        a = i * 36.0 + rng.uniform(-5, 5)
        ar = math.radians(a)
        x, z = cx + r * math.cos(ar), cz - r * 0.82 * math.sin(ar)
        w, h, d = rng.uniform(0.2, 0.26), rng.uniform(0.11, 0.17), rng.uniform(0.15, 0.2)
        m.box(bone, "%s_pierre_%d" % (name, i), x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2,
              {"all": "block", "-y": None}, rot=rot(y=a + 90 + rng.uniform(-6, 6)))
    with m.prop(name + "_cendres"):
        m.box(bone, name + "_cendres", cx - r * 0.72, 0.0, cz - r * 0.56, cx + r * 0.72, 0.035, cz + r * 0.56, "ash")
    for i, (a, tilt) in enumerate(((15, 13), (80, -12), (140, 13), (-40, -12))):
        L = r * 1.1
        m.box(bone, "%s_buche_%d" % (name, i), cx - L / 2, 0.06 + 0.03 * i, cz - 0.045, cx + L / 2,
              0.15 + 0.03 * i, cz + 0.045, {"all": "char", "+x": "end", "-x": "end"}, rot=rot(y=a, z=tilt))
    pu = m.bone("pulse_%d" % k_pulse, bone, pivot=(cx, 0.05, cz))
    m.box(pu, "glow_braises_%s" % name, cx - r * 0.42, 0.035, cz - r * 0.3, cx + r * 0.42, 0.07, cz + r * 0.3,
          "glow_ember")
    sc = r / 0.55
    flame(m, bone, name, (cx, 0.07, cz), k_flick, h=0.8 * sc, w=0.66 * sc, mat="cut_flames", yaw=45.0)
    for (dx, dz, hh, ww, yaw), k in zip(((-0.15, 0.08, 0.52, 0.2, 20.0), (0.15, -0.07, 0.4, 0.18, 70.0)), extra):
        flame(m, bone, "%s_langue_%d" % (name, k), (cx + dx * sc, 0.07, cz + dz * sc), k, h=hh * sc, w=ww * sc,
              yaw=yaw)
    m.fx("fx_ember_%d" % k_flick, (cx, 0.75, cz))
    m.fx("fx_smoke_%d" % k_flick, (cx, 0.95, cz))
    return (cx, 0.35, cz)


def stone_pile(m, bone, name, c, n=6, s=0.3, rng=None, spread=0.9):
    """Tas de pierres (rochers biseautes de tailles variees, tournes)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    x, z = c
    out = []
    for i in range(n):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0, s * spread)
        px, pz = x + rr * math.cos(a), z + rr * math.sin(a) * 0.8
        w, h, d = s * rng.uniform(0.6, 1.0), s * rng.uniform(0.35, 0.65), s * rng.uniform(0.5, 0.85)
        out.append(m.box(bone, "%s_%d" % (name, i), px - w / 2, 0.0, pz - d / 2, px + w / 2, h, pz + d / 2,
                         {"all": "block", "-y": None}, rot=rot(y=rng.uniform(0, 90), z=rng.uniform(-8, 8))))
    return out


def scatter_grass(m, bone, name, pts, rng, h=(0.25, 0.42), w=0.42):
    for i, (x, z) in enumerate(pts):
        grass(m, bone, "%s_%d" % (name, i), (x, 0, z), h=rng.uniform(*h), w=w, rng=rng)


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
    """Faux eclairage cuit : chaque face pleine (repere monde, non lumineuse, hors detail) que la lanterne / le feu
    eclaire recoit sa propre pastille dans la zone de la decoration = son materiau + reflet orange, peinte dans les
    SIX atlas (meme emplacement, chacun depuis son materiau de base)."""
    if m.name not in ZONES:
        return 0
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy, ZONE_W, ZONE_H = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.frame is not None or b.plane is not None or b.name.startswith(("glow", "cut_")) or \
                any(isinstance(sp, tuple) and sp[0] in A.fabric_mats for sp in b.faces.values() if sp) or \
                any(x.name.startswith(ANIM) for x in _chain(b.bone)):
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
    glowc = np.array(BAKE_GLOW, float)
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
        k, s = fd._axis(key)
        n = np.zeros(3)
        n[k] = s
        f = _light(pts, n, sources)[:, None] ** 0.8
        for v in ATLASES:
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 - BAKE_K[0] * f) + glowc * (BAKE_K[1] * f)
            A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            A.arr[v][py:py + H, px:px + W, 3] = 255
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

def visible(chain, frames=None):
    """Une face (chaine d'os) est-elle dessinee pour cette selection d'images (frames = {famille: k} des os
    flip_<famille>_f<k> ; absente = image 0) ?"""
    for nm in chain:
        mm = FLIP_RE.match(nm)
        if mm and int(mm.group(2)) != (frames or {}).get(mm.group(1), 0):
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
    """Les selections d'images a auditer : l'image k de chaque famille (k modulo sa longueur)."""
    fam = families(model)
    n = max([len(v) for v in fam.values()] + [1])
    return [{f: v[k % len(v)] for f, v in fam.items()} for k in range(n)]


def faces_shown(model, frames=None):
    return [f for f in DA.faces_of(model) if visible(f["chain"], frames)]


def quads(model, hide_detail=False, frames=None):
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in faces_shown(model, frames)
            if not (hide_detail and "detail" in f["chain"])]


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30), frames=None):
    return DL.render(quads(model, frames=frames), np.asarray(tex).astype(float), W, H, eye, target, fov=fov,
                     ortho=ortho, bg=bg)


def cam(model, yaw=-20.0, pitch=26.0, dist=None, fov=26.0, cy=None, zoom=0.86):
    pts = np.vstack([f["corners"] for f in faces_shown(model)])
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


def audit(model, tex, required=(), verbose=True, max_cubes=900):
    tex = np.asarray(tex)
    rep = {}
    faces = DA.faces_of(model)
    seen = set()
    rep["coplanar"] = []
    for frames in frame_sets(model):
        for f, g, dd in DA.parallel_pairs(faces_shown(model, frames)):
            key = tuple(sorted(((f["uuid"], f["fname"]), (g["uuid"], g["fname"]))))
            if key not in seen:
                seen.add(key)
                rep["coplanar"].append((f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)))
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
        if n.startswith(("sway_", "wave_", "wavez_", "bob_", "float_", "spin_", "flip_")) and not rec:
            probs.append("os anime vide: " + n)
        if n.startswith("flip_") and not FLIP_RE.match(n):
            probs.append("nom d'image flip_ invalide: " + n)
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
    for fam, ks in families(model).items():
        if ks != list(range(len(ks))) or len(ks) < 2:
            probs.append("famille flip_%s incomplete: %s" % (fam, ks))
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        low = min(faces, key=lambda f: f["corners"][:, 1].min())
        probs.append("sous le sol: y=%.3f (%s)" % (lo[1], low["el"]))
    if np.any(hi - lo > 12.0):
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



def hole_report(m):
    """Diagnostic : pour chaque trou parasite, les cubes pleins dont la projection touche le point."""
    model = m.to_json(b"")
    spots = hole_spots(model, m.atlas.base[REF_VARIANT])
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    for view, area, u, vv in spots:
        d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
        near = set()
        for f in faces:
            c = f["corners"]
            X, Y = c @ r, c @ up
            if X.min() - 0.05 <= u <= X.max() + 0.05 and Y.min() - 0.05 <= vv <= Y.max() + 0.05:
                near.add(f["el"])
        print("  trou %s aire=%.4f (%.2f, %.2f): %s" % (view, area, u, vv, sorted(near)))
    return spots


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
        spots = hole_spots(model, A.base[REF_VARIANT])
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
        spots = hole_spots(model, A.base[REF_VARIANT])
        if not spots:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        progress = False
        tried = set()
        for view, area, u, vv in spots:
            model = m.to_json(b"")
            before = _view_holes(model, A.base[REF_VARIANT], view, (u, vv))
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
            for nm in sorted(near):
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
                    after = _view_holes(m.to_json(b""), A.base[REF_VARIANT], view, (u, vv))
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



def audit_all(model, texs, required=(), verbose=True, max_cubes=900):
    """Audit complet sur les SEPT atlas rendus (6 couleurs + faction) : la geometrie (coplanaires par image flip_,
    cubes fins, plans, trous, contrat d'animation, bornes) est auditee une fois avec l'atlas de reference -- elle est la
    meme pour les sept, et les sept ont la MEME couche alpha (controle) -- ; les controles de texture (faces pleines sur
    texels transparents, texels alpha hors {0, 255}) sur chaque atlas ; le masque ne contient que les quatre couleurs
    pures et du transparent, et seulement sur des texels opaques. rep["defects"] = total."""
    rep = {"per": {}}
    r0 = audit(model, texs[REF_VARIANT], required, verbose=False, max_cubes=max_cubes)
    rep["per"][REF_VARIANT] = r0["defects"]
    total = r0["defects"]
    if verbose and r0["defects"]:
        audit(model, texs[REF_VARIANT], required, verbose=True, max_cubes=max_cubes)
    for v in ATLASES:
        if v == REF_VARIANT:
            continue
        tex = np.asarray(texs[v])
        al = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        nt = int(((a != 0) & (a != 255)).sum())
        rep["per"][v] = len(al) + nt
        total += len(al) + nt
        if verbose and (al or nt):
            print("  AUDIT [%s]: alpha=%s texels=%d" % (v, al[:4], nt))
    a0 = np.asarray(texs[ATLASES[0]])[..., 3]
    diff_alpha = [v for v in ATLASES[1:] if not np.array_equal(np.asarray(texs[v])[..., 3], a0)]
    if diff_alpha:
        print("  AUDIT: couche alpha differente pour %s" % diff_alpha)
    total += len(diff_alpha)
    mk = atlas().mask()
    pure = {(0, 0, 0, 0)} | {tuple(c) + (255,) for c in MASK_RGB.values()}
    vals = {tuple(int(x) for x in c) for c in np.unique(mk.reshape(-1, 4), axis=0)}
    bad_mask = len(vals - pure) + int(((mk[..., 3] > 0) & (a0 == 0)).sum())
    if bad_mask:
        print("  AUDIT: masque invalide (%d)" % bad_mask)
    total += bad_mask
    rep.update(cubes=r0["cubes"], anim=r0["anim"], fx=r0["fx"], bounds=r0["bounds"], contract=r0["contract"],
               defects=total, geometry=r0)
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d plans_invalides=%d contrat=%s" % (
            model["name"], len(r0["coplanar"]), len(r0["alpha"]), r0["alpha_texels"], len(r0["holes"]),
            len(r0["thin"]), len(r0["planes"]), r0["contract"]))
        print("  AUDIT %s: cubes=%d anim=%s fx=%s" % (model["name"], rep["cubes"], rep["anim"], rep["fx"]))
        print("  AUDIT %s (7 atlas + masque) DEFAUTS = %d" % (model["name"], total))
    return rep


# ---------------------------------------------------------------- planches
CANVAS_WORDS = ("toit", "toile", "paroi", "pignon", "lambrequin", "rideau", "auvent", "event", "banniere", "blason")


def render_faces(faces, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30)):
    q = [(f["corners"], f["uvs"], f["glow"], 0) for f in faces]
    return DL.render(q, np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cutaway(model, tex, W, H, yaw=-28.0, pitch=48.0, zoom=0.62):
    """Vue en ecorche : toutes les toiles retirees (toit, parois, pignons, lambrequins, rideaux), on voit
    l'interieur de haut en 3/4."""
    fs = [f for f in faces_shown(model) if not any(w in f["el"] for w in CANVAS_WORDS)]
    cm = cam(model, yaw, pitch, zoom=zoom)
    return render_faces(fs, tex, W, H, **cm)


def variant_texs():
    """Les 13 textures rendues : 6 couleurs + faction1..7 (palettes generiques)."""
    A = atlas()
    out = {v: A.arr[v] for v in COLOURS}
    for n in range(1, 8):
        out["faction%d" % n] = faction_tex(n)
    return out


def board(model, name, texs, label="", yaw=-24.0, pitch=22.0, zoom=0.62):
    """Planche : grand rendu 3/4 (rouge) + ecorche de l'interieur, les 13 variantes en 3/4, puis face / profil /
    dos / dessus / nuit. Ecrit <scratchpad>/out141/<name>_cmp.png."""
    big = 520
    cm = cam(model, yaw, pitch, zoom=zoom)
    main = render(model, texs[REF_VARIANT], int(big * 1.3), big, **cm)
    cut = cutaway(model, texs[REF_VARIANT], int(big * 1.3), big)
    Ws, Hs = 250, 200
    cols = [(v, render(model, texs[v], Ws, Hs, **cm)) for v in ALL_VARIANTS]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.62
    tv = texs[REF_VARIANT]
    row = [("face ortho", render(model, tv, Ws, Hs, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
           ("profil droit", render(model, tv, Ws, Hs, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
           ("3/4 gauche", render(model, tv, Ws, Hs, **cam(model, 35, 22, zoom=zoom))),
           ("3/4 dos", render(model, tv, Ws, Hs, **cam(model, 160, 22, zoom=zoom))),
           ("dessus", render(model, tv, Ws, Hs, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span)),
           ("nuit", Image.fromarray((np.asarray(render(model, tv, Ws, Hs, **cm)).astype(float) * 0.42)
                                     .astype(np.uint8))),
           ("entree (vue du joueur)", render(model, tv, Ws, Hs, eye=(0.0, 1.62, hi[2] + 2.2), target=(0.0, 1.3, 0.0),
                                              fov=70))]
    ncol = 7
    Wt = max(main.width + cut.width + 24, ncol * (Ws + 6) + 8)
    nrows = 2 + (len(cols) + ncol - 1) // ncol
    sh = Image.new("RGB", (Wt, big + nrows * (Hs + 24) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(main, (8, 24))
    sh.paste(cut, (16 + main.width, 24))
    dr.text((20 + main.width, 28), "ecorche (toiles retirees)", fill=(240, 230, 210))
    y = 24 + big + 6
    for k, (t, im) in enumerate(cols):
        if k and k % ncol == 0:
            y += Hs + 22
        x = 8 + (k % ncol) * (Ws + 6)
        sh.paste(im, (x, y + 14))
        dr.text((x + 4, y + 1), t, fill=(235, 225, 200))
    y += Hs + 22
    for k, (t, im) in enumerate(row):
        sh.paste(im, (8 + k * (Ws + 6), y + 14))
        dr.text((12 + k * (Ws + 6), y + 1), t, fill=(235, 225, 200))
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(OUT, exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def descriptor(m, v, ext, light, npc=(), anvil=None):
    fac = v.startswith("faction")
    data = {"model": "models/entity/%s.bbmodel" % m.name,
            "texture": "textures/entity/%s_%s.png" % (ATLAS, FACTION if fac else v),
            "decor": None,
            "extent": [round(float(x), 3) for x in ext],
            "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
            "light": int(max(0, min(15, light))),
            "group": GROUP,
            "variant": v,
            "npc": [{"pos": [round(float(x), 3) for x in n["pos"]], "yaw": float(n["yaw"]), "role": n["role"]}
                    for n in npc]}
    if anvil is not None:
        data["anvil"] = [[round(float(x), 3) for x in anvil]]
    if fac:
        data["faction"] = {"mask": "textures/entity/%s_masque.png" % ATLAS, "emblems": atlas().emblem_rects(),
                           "slot": int(v[len("faction"):])}
    return data


def write_descriptors(m, ext, light, npc=(), anvil=None):
    for v in ALL_VARIANTS:
        p = os.path.join(ASSETS, "bataille/%s_%s.json" % (m.name, v))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(descriptor(m, v, ext, light, npc, anvil), f, indent=1)


def finish(m, light=0, required=(), sources=(), yaw=-24.0, pitch=22.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", zoom=0.62, icon_zoom=0.66, max_cubes=900, npc=(), anvil=None):
    """resolve + trous + lumiere cuite + export (.bbmodel x2) + 13 descripteurs + 13 icones + audit des 7 atlas (et
    du masque) + planche. Renvoie (modele, rapport) ; rep["extent"] = l'etendue calculee."""
    m.resolve_all(verbose=verbose)
    fix_holes(m)
    jiggle_holes(m)
    m.resolve_all(verbose=verbose)
    A = m.atlas
    if sources:
        bake(m, list(sources))
    else:
        A.reset_zone(m.name)
    pngs = A.save(m.name if write else None)
    model = m.to_json(pngs[REF_VARIANT])
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name),
                  os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
    faces = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    for c in m.colliders:            # les boites restent dans l'etendue (aucun mur invisible)
        ext = [min(ext[0], c[0]), ext[1], min(ext[2], c[2]), max(ext[3], c[3]), max(ext[4], c[4]), max(ext[5], c[5])]
    texs = variant_texs()
    if write:
        write_descriptors(m, ext, light, npc, anvil)
        for v in ALL_VARIANTS:
            icon_png(model, texs[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light))
    rep = audit_all(model, A.arr, required, verbose=True, max_cubes=max_cubes)
    rep["extent"] = ext
    board(model, m.name, texs, yaw=yaw, pitch=pitch, zoom=zoom,
          label=label or ("audit (7 atlas + masque) : %d defaut(s), %d cubes, light %d" % (
              rep["defects"], rep["cubes"], light)))
    return model, rep


def unify_extents(type_key, exts, states=STATES):
    """Les trois etats d'un type ont la MEME emprise : l'etendue commune (la plus grande) est reecrite dans les 39
    descripteurs."""
    ext = [min(e[0] for e in exts), 0.0, min(e[2] for e in exts), max(e[3] for e in exts), max(e[4] for e in exts),
           max(e[5] for e in exts)]
    ext = [round(float(x), 3) for x in ext]
    for st in states:
        for v in ALL_VARIANTS:
            p = os.path.join(ASSETS, "bataille/bataille_tente_%s_%s_%s.json" % (type_key, st, v))
            if not os.path.exists(p):
                continue
            with open(p) as f:
                d = json.load(f)
            d["extent"] = ext
            with open(p, "w") as f:
                json.dump(d, f, indent=1)
    print("emprise commune %s : %s (%.2f x %.2f x %.2f)" % (type_key, ext, ext[3] - ext[0], ext[4] - ext[1],
                                                          ext[5] - ext[2]))
    return ext



# ---------------------------------------------------------------- primitives des tentes (groupe P)
def stake(m, bone, name, x, z, yaw=0.0, pulled=False):
    """Piquet d'ancrage au bout d'un hauban (batlib_i) : fut equarri, tete frettee de fer, bout TAILLE en pointe a 4
    facettes enfoncee dans le sol ; pulled = arrache, couche au sol."""
    if pulled:
        with m.prop(name):
            rbox(m, bone, name, (x, 0.05, z), (0.3, 0.09, 0.09), {"all": "beam_h", "+x": "taille", "-x": "end"},
                 rot(y=yaw))
        return (x, 0.06, z)
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name, x - 0.05, 0.09, z - 0.05, x + 0.05, 0.24, z + 0.05, {"all": "beam_v", "+y": "end", "-y": "end"},
              frame=fr)
        m.box(bone, name + "_frette", x - 0.065, 0.19, z - 0.065, x + 0.065, 0.225, z + 0.065, "iron", frame=fr)
        m.box(bone, name + "_ame", x - 0.022, 0.004, z - 0.022, x + 0.022, 0.1, z + 0.022, "end", frame=fr)
        t, wt, r0, r1, y0, y1 = 1.0 / 32, 0.08, 0.05, 0.035, 0.004, 0.096
        ang = math.degrees(math.atan2(r0 - r1, y1 - y0))
        Ls = math.hypot(r0 - r1, y1 - y0)
        for k in range(4):
            a = math.radians(90.0 * k)
            n = np.array([math.sin(a), 0.0, math.cos(a)])
            rm = (r0 + r1) / 2
            c = np.array([x, (y0 + y1) / 2, z]) + n * rm - n * (t / 2) * math.cos(math.radians(ang))
            c[1] += (t / 2) * math.sin(math.radians(ang))
            Rk = rot(y=90.0 * k) @ rot(x=ang)
            m.box(bone, "%s_facette_%d" % (name, k), c[0] - wt / 2, c[1] - Ls / 2, c[2] - t / 2, c[0] + wt / 2,
                  c[1] + Ls / 2, c[2] + t / 2, {"all": "taille", "+y": None}, frame=fr, rot=Rk)
    return (x, 0.2, z)


def guy(m, bone, name, top, foot, sag=0.03, slack=False, pulled=False):
    """Hauban : corde tendue du point d'attache `top` au piquet planté en `foot` (x, z) ; slack = corde detendue qui
    trame au sol (tente effondree)."""
    x, z = foot
    yaw = math.degrees(math.atan2(top[0] - x, top[2] - z))
    st = stake(m, m.detail if slack else bone, name + "_piquet", x, z, yaw=yaw, pulled=pulled)
    if slack:
        # corde detendue qui serpente au sol : deux troncons de directions bien differentes (jamais colineaires)
        dx, dz = x - top[0], z - top[2]
        L = math.hypot(dx, dz) or 1.0
        mid = ((top[0] + x) / 2 - dz / L * 0.3, 0.07, (top[2] + z) / 2 + dx / L * 0.3)
        rope_line(m, m.detail, name + "_corde_a", (top[0], max(0.07, top[1]), top[2]), mid, sag=0.0, n=1)
        rope_line(m, m.detail, name + "_corde_b", mid, (x, 0.08, z), sag=0.0, n=1)
    else:
        rope_line(m, m.detail, name + "_corde", top, st, sag=sag, th=1.15 * P)
    return st


def panel_x(m, bone, name, x0, x1, y0, y1, z, mat, out_mat=None, in_mat=None, facing=1, off=0.022, sub=None):
    """Toile verticale dans le plan x-y a z : face exterieure (out_mat, vers +z si facing > 0) et doublure dans l'ombre
    (in_mat, vers l'interieur), decalees de 2 x off."""
    out_mat, in_mat = out_mat or mat, ((mat + "_in") if in_mat is None else in_mat)
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    W, H = abs(x1 - x0), abs(y1 - y0)
    Ro = basis((facing, 0, 0), (0, 1, 0))
    Ri = basis((-facing, 0, 0), (0, 1, 0))
    m.sprite(bone, name, (xc, yc, z + facing * off), W, H, Ro, out_mat, sub=sub)
    if in_mat:
        sub_i = None if sub is None else (sub[2], sub[1], sub[0], sub[3])
        m.sprite(bone, name + "_dedans", (xc, yc, z - facing * off), W, H, Ri, in_mat, sub=sub_i)


def panel_z(m, bone, name, z0, z1, y0, y1, x, mat, out_mat=None, in_mat=None, facing=1, off=0.022, sub=None):
    """Toile verticale dans le plan z-y a x : face exterieure vers +x si facing > 0, doublure vers l'interieur."""
    out_mat, in_mat = out_mat or mat, ((mat + "_in") if in_mat is None else in_mat)
    zc, yc = (z0 + z1) / 2, (y0 + y1) / 2
    W, H = abs(z1 - z0), abs(y1 - y0)
    Ro = basis((0, 0, -facing), (0, 1, 0))
    Ri = basis((0, 0, facing), (0, 1, 0))
    m.sprite(bone, name, (x + facing * off, yc, zc), W, H, Ro, out_mat, sub=sub)
    if in_mat:
        sub_i = None if sub is None else (sub[2], sub[1], sub[0], sub[3])
        m.sprite(bone, name + "_dedans", (x - facing * off, yc, zc), W, H, Ri, in_mat, sub=sub_i)


def slope(m, bone, name, a, b, w0, w1, top, under, axis="z", off=0.022, sub=None, ext=0.0):
    """Pan de toit plan : bord haut le long de la ligne passant par a, bord bas par b (points (u, y) dans le plan
    perpendiculaire a `axis`), etendu de w0 a w1 le long de `axis` ; dessus (top) toujours vu du ciel, doublure dans
    l'ombre dessous ; image : haut = faitiere."""
    if axis == "z":
        A = np.array([a[0], a[1], 0.0])
        B = np.array([b[0], b[1], 0.0])
        ax = np.array([0.0, 0.0, 1.0])
    else:
        A = np.array([0.0, a[1], a[0]])
        B = np.array([0.0, b[1], b[0]])
        ax = np.array([1.0, 0.0, 0.0])
    up = A - B
    Ls = float(np.linalg.norm(up)) + ext
    R = basis(ax, up)
    flip = False
    if R[1, 2] < 0:
        R = basis(-ax, up)
        flip = True
    n = R[:, 2]
    c = (A + B) / 2 + ax * (w0 + w1) / 2
    W = abs(w1 - w0)
    s = sub
    if flip:
        s = (1.0, 0.0, 0.0, 1.0) if sub is None else (sub[2], sub[1], sub[0], sub[3])
    out = [m.sprite(bone, name, tuple(c + n * off), W, Ls, R, top, sub=s)]
    if under:
        out.append(m.sprite(bone, name + "_dessous", tuple(c - n * off), W, Ls, R, under, sub=s))
    return out


def tilted_sheet(m, bone, name, c, w, h, R, top, under, off=0.022, sub=None):
    """Toile effondree / drapee : plan quelconque (repere R : colonne 0 = largeur, colonne 1 = hauteur de l'image),
    dessus et doublure (meme decoupe) de part et d'autre."""
    c = np.asarray(c, float)
    n = np.asarray(R, float)[:, 2]
    m.sprite(bone, name, tuple(c + n * off), w, h, R, top, sub=sub)
    if under:
        m.sprite(bone, name + "_dessous", tuple(c - n * off), w, h, R, under, sub=sub)


def broken_pole(m, bone, name, base, h, w=0.2, lean=(0.0, 0.0), mat="beam"):
    """Poteau casse : troncon debout (bout eclate en gradins), et renvoie le point du haut."""
    x, z = base
    R = rot(x=lean[1], z=lean[0])
    y0 = (abs(R[1, 0]) + abs(R[1, 2])) * w / 2 + (0.003 if lean != (0.0, 0.0) else 0.0)
    fr = Frame((x, y0, z), R)
    m.box(bone, name, x - w / 2, y0, z - w / 2, x + w / 2, y0 + h, z + w / 2, {"all": "beam_v", "+y": "end", "-y": None},
          frame=fr)
    m.box(bone, name + "_eclat_0", x - w / 2, y0 + h, z - w / 2, x, y0 + h + 0.12, z, {"all": "beam_v", "+y": "end"},
          frame=fr)
    m.box(bone, name + "_eclat_1", x, y0 + h, z, x + w / 2, y0 + h + 0.07, z + w / 2,
          {"all": "beam_v", "+y": "end"}, frame=fr)
    return fr.apply((x, y0 + h, z))


def lying_beam(m, bone, name, a, b, w=0.18, mat="beam_h"):
    """Poutre / poteau couche au sol de a a b (points (x, z)), bouts eclates."""
    k = getattr(m, "_lying", 0)
    m._lying = k + 1
    y = w / 2 + 0.075 + 0.026 * (k % 4)
    A = np.array([a[0], y, a[1]])
    B = np.array([b[0], y, b[1]])
    return rod(m, bone, name, A, B, w=w, mat=mat)


def sword_flat(m, bone, name, c, yaw=0.0, L=0.95, broken=False, y=None):
    """Epee couchee (sur une table, au sol) : lame d'acier (cassee : moitie), garde de laiton, fusee de cuir, pommeau."""
    x, yy, z = c
    fr = Frame((x, yy, z), rot(y=yaw))
    bl = L * (0.32 if broken else 0.62)
    with m.prop(name):
        m.box(bone, name + "_lame", x, yy, z - 0.045, x + bl, yy + 0.022, z + 0.045, {"all": "steel", "+y": "plate"},
              frame=fr)
        m.box(bone, name + "_arete", x + 0.02, yy + 0.022, z - 0.012, x + bl - 0.04, yy + 0.034, z + 0.012, "plate",
              frame=fr)
        m.box(bone, name + "_garde", x - 0.05, yy, z - 0.17, x, yy + 0.05, z + 0.17, "brass", frame=fr)
        m.box(bone, name + "_fusee", x - 0.22, yy + 0.005, z - 0.028, x - 0.05, yy + 0.045, z + 0.028, "leather",
              frame=fr)
        m.box(bone, name + "_pommeau", x - 0.29, yy, z - 0.045, x - 0.22, yy + 0.06, z + 0.045, "brass", frame=fr)
    return fr


def breastplate(m, bone, name, c, s=1.0, yaw=0.0, frame=None):
    """Plastron d'armure (centre c) : torse en gradins arrondis, arete centrale, epaulieres, faude."""
    x, y, z = c
    fr = Frame((x, y, z), rot(y=yaw), frame)
    with m.prop(name):
        for i, (w, d, y0, y1) in enumerate(((0.44, 0.24, -0.22, -0.02), (0.5, 0.28, -0.02, 0.2), (0.46, 0.26, 0.2, 0.3))):
            m.box(bone, "%s_torse_%d" % (name, i), x - w * s / 2, y + y0 * s, z - d * s / 2, x + w * s / 2, y + y1 * s,
                  z + d * s / 2, "plate", frame=fr)
        m.box(bone, name + "_arete", x - 0.03 * s, y - 0.18 * s, z + 0.13 * s, x + 0.03 * s, y + 0.24 * s, z + 0.15 * s,
              "plate", frame=fr)
        for sg in (-1, 1):
            a, b = sorted((x + sg * 0.2 * s, x + sg * 0.36 * s))
            m.box(bone, "%s_epauliere_%d" % (name, sg > 0), a, y + 0.16 * s, z - 0.15 * s, b, y + 0.3 * s,
                  z + 0.15 * s, "plate", frame=fr)
        m.box(bone, name + "_faude", x - 0.25 * s, y - 0.34 * s, z - 0.13 * s, x + 0.25 * s, y - 0.22 * s,
              z + 0.13 * s, {"all": "plate", "-y": "leather"}, frame=fr)
    return fr


def helm(m, bone, name, c, s=1.0, yaw=0.0, frame=None, R=None):
    """Heaume (c = centre du bas) : timbre en gradins, visiere a fente sombre, cimier."""
    x, y, z = c
    fr = Frame((x, y, z), (R if R is not None else rot(y=yaw)), frame)
    with m.prop(name):
        for i, (w, y0, y1) in enumerate(((0.26, 0.0, 0.2), (0.22, 0.2, 0.28), (0.14, 0.28, 0.32))):
            m.box(bone, "%s_timbre_%d" % (name, i), x - w * s / 2, y + y0 * s, z - w * s / 2, x + w * s / 2, y + y1 * s,
                  z + w * s / 2, "plate", frame=fr)
        m.box(bone, name + "_fente", x - 0.09 * s, y + 0.12 * s, z + 0.13 * s, x + 0.09 * s, y + 0.15 * s,
              z + 0.135 * s, "shadow", frame=fr)
        m.box(bone, name + "_cimier", x - 0.015 * s, y + 0.28 * s, z - 0.1 * s, x + 0.015 * s, y + 0.38 * s,
              z + 0.1 * s, "brass", frame=fr)
    return fr


def bellows(m, bone, name, c, L=1.2, W=0.62, yaw=0.0, torn=False, lever=True):
    """Grand soufflet de forge sur treteaux : deux planches en poire (gradins), soufflet de cuir plisse entre elles,
    buse de fer vers -x (vers le foyer apres rotation yaw), levier de bois et chaine. c = centre au sol."""
    x, y, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    top = 0.62
    with m.prop(name):
        for i, (xa, za) in enumerate(((-0.45, -0.24), (0.38, -0.24), (-0.45, 0.17), (0.38, 0.17))):
            m.beam(bone, "%s_pied_%d" % (name, i), x + xa, 0.0, z + za, x + xa + 0.08, top, z + za + 0.08, frame=fr)
        m.beam(bone, name + "_traverse_0", x - 0.48, top - 0.08, z - 0.28, x + 0.5, top, z - 0.18, frame=fr)
        m.beam(bone, name + "_traverse_1", x - 0.48, top - 0.08, z + 0.17, x + 0.5, top, z + 0.27, frame=fr)
        # planche du bas et du haut : poire en gradins (large a l'arriere +x, etroite vers la buse -x)
        for k, yb in enumerate((top, top + 0.3)):
            for j, (xa, xb, hw) in enumerate(((-0.45, -0.15, 0.17), (-0.15, 0.2, 0.25), (0.2, 0.55, W / 2))):
                m.box(bone, "%s_planche_%d_%d" % (name, k, j), x + xa, yb, z - hw, x + xb, yb + 0.06, z + hw,
                      {"all": "planks", "+y": "planks"}, frame=fr)
        # cuir plisse : trois plis en gradins entre les planches
        for j, (xa, xb, hw, ya, yb) in enumerate(((-0.42, -0.12, 0.15, 0.06, 0.3), (-0.12, 0.22, 0.23, 0.06, 0.3),
                                                  (0.22, 0.52, W / 2 - 0.03, 0.06, 0.3))):
            m.box(bone, "%s_cuir_%d" % (name, j), x + xa, top + ya, z - hw, x + xb, top + yb, z + hw,
                  {"all": "leather", "+y": None, "-y": None}, frame=fr)
        m.box(bone, name + "_pli", x - 0.38, top + 0.15, z - 0.29, x + 0.5, top + 0.21, z + 0.29, "leather", frame=fr)
        # buse
        m.box(bone, name + "_buse_0", x - 0.62, top + 0.12, z - 0.06, x - 0.45, top + 0.24, z + 0.06, "iron", frame=fr)
        m.box(bone, name + "_buse_1", x - 0.86, top + 0.15, z - 0.035, x - 0.62, top + 0.21, z + 0.035, "iron",
              frame=fr)
        if lever:
            m.box(bone, name + "_poignee", x + 0.55, top + 0.34, z - 0.05, x + 0.75, top + 0.42, z + 0.05,
                  {"all": "beam_h", "+x": "end"}, frame=fr)
            rbox(m, bone, name + "_levier", fr.apply((x + 0.62, top + 0.85, z)), (0.07, 0.95, 0.07),
                 {"all": "beam_v", "+y": "end", "-y": "end"}, fr.Rw() @ rot(z=-14.0))
    return fr


def grindstone(m, bone, name, c, yaw=0.0, r=0.36):
    """Meule a aiguiser sur son bati : disque de gres (deux carres croises tournes), axe de fer, manivelle, bac
    d'eau dessous, bati de bois a quatre pieds."""
    x, y, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    hub = 0.6
    with m.prop(name):
        for i, (xa, za) in enumerate(((-0.42, -0.2), (0.34, -0.2), (-0.42, 0.12), (0.34, 0.12))):
            m.beam(bone, "%s_pied_%d" % (name, i), x + xa, 0.0, z + za, x + xa + 0.08, hub, z + za + 0.08, frame=fr)
        m.beam(bone, name + "_long_0", x - 0.44, hub - 0.1, z - 0.22, x + 0.44, hub, z - 0.12, frame=fr)
        m.beam(bone, name + "_long_1", x - 0.44, hub - 0.1, z + 0.12, x + 0.44, hub, z + 0.22, frame=fr)
        m.box(bone, name + "_bac", x - 0.3, 0.12, z - 0.11, x + 0.3, 0.3, z + 0.11, {"all": "planks", "+y": "water"},
              frame=fr)
        for k, a in enumerate((0.0, 45.0)):
            m.box(bone, "%s_disque_%d" % (name, k), x - r * 0.75, hub + 0.08 - r * 0.75, z - 0.05 - 0.008 * k,
                  x + r * 0.75, hub + 0.08 + r * 0.75, z + 0.05 + 0.008 * k, {"all": "block_l", "+z": "grind", "-z": "grind"},
                  frame=Frame((x, hub + 0.08, z), rot(z=a + 22.5), fr))
        m.box(bone, name + "_axe", x - 0.03, hub + 0.05, z - 0.3, x + 0.03, hub + 0.11, z + 0.3, "iron", frame=fr)
        m.box(bone, name + "_manivelle", x - 0.03, hub + 0.05, z + 0.3, x + 0.03, hub - 0.18, z + 0.34, "iron", frame=fr)
        m.box(bone, name + "_poignee", x - 0.03, hub - 0.22, z + 0.34, x + 0.03, hub - 0.16, z + 0.46,
              {"all": "beam_h"}, frame=fr)
    return fr


def cauldron(m, bone, name, c, s=1.0, frame=None, rim=True, soup=True):
    """Marmite de fonte ronde en gradins (feu de camp de batlib_d) : pied, bas de panse, panse, epaule, levre, chaque
    gradin en croix (silhouette octogonale), ragout au fond, oreilles. c = centre du dessous."""
    x, y0, z = c
    lv = (("pied", 0.15, 0.1, 0.0, 0.07, "cauldron"), ("bas", 0.25, 0.17, 0.05, 0.17, "cauldron"),
          ("panse", 0.31, 0.215, 0.15, 0.35, "cauldron"), ("epaule", 0.265, 0.185, 0.33, 0.43, "cauldron"),
          ("levre", 0.3, 0.21, 0.415, 0.5, "cauldron_rim"))
    out = []
    for nm, hx, hz, a, b, mat in lv:
        for k, (ex, ez, dy) in enumerate(((hx, hz, 0.0), (hz, hx, 0.025))):
            out.append(m.box(bone, "%s_%s_%d" % (name, nm, k), x - ex * s, y0 + (a + dy) * s, z - ez * s, x + ex * s,
                             y0 + (b + dy) * s, z + ez * s,
                             {"all": mat, "+y": "stew" if (soup and nm == "levre") else "soot",
                              "-y": "soot" if nm == "pied" else "cauldron"}, ground=False, frame=frame))
    for sg in (-1, 1):
        xa, xb = sorted((sg * 0.29 * s, sg * 0.38 * s))
        out.append(m.box(bone, "%s_oreille_%d" % (name, sg > 0), x + xa, y0 + 0.38 * s, z - 0.04 * s, x + xb,
                         y0 + 0.44 * s, z + 0.04 * s, "cauldron_rim", ground=False, frame=frame))
    return out


def hanging_cauldron(m, parent, k, hook, y0, s=1.0, name="marmite"):
    """Marmite suspendue dans l'os sway_k (pivot = crochet) : chaines en V du crochet aux oreilles (deux plans
    croises chacune), crochet. y0 = dessous de la marmite."""
    sw = m.bone("sway_%d" % k, parent, pivot=hook)
    x, hy, z = hook
    cauldron(m, sw, name, (x, y0, z), s=s)
    top = np.array([x, hy - 0.02, z])
    for sg in (-1, 1):
        lug = np.array([x + sg * 0.345 * s, y0 + 0.42 * s, z])
        d = top - lug
        Lc = float(np.linalg.norm(d))
        d /= Lc
        c = (top + lug) / 2
        for j, u in enumerate((np.cross(d, [0.0, 0.0, 1.0]), np.array([0.0, 0.0, 1.0]))):
            m.sprite(sw, "%s_chaine_%d_%d" % (name, sg > 0, j), tuple(c), 0.07, Lc + 0.03, basis(u, d), "cut_chain",
                     flip=bool(j))
    m.box(sw, name + "_crochet", x - 0.03, hy - 0.04, z - 0.03, x + 0.03, hy + 0.05, z + 0.03, "iron", ground=False)
    return sw


def shelf(m, bone, name, x0, x1, z0, z1, levels=(0.45, 0.95, 1.45), h=1.7):
    """Etagere de bois a montants : planches aux niveaux donnes."""
    for i, (xa, za) in enumerate(((x0, z0), (x1 - 0.08, z0), (x0, z1 - 0.08), (x1 - 0.08, z1 - 0.08))):
        m.beam(bone, "%s_montant_%d" % (name, i), xa, 0.0, za, xa + 0.08, h, za + 0.08)
    for j, y in enumerate(levels):
        m.box(bone, "%s_planche_%d" % (name, j), x0 + 0.08, y, z0 + 0.01, x1 - 0.08, y + 0.05, z1 - 0.01,
              {"all": "planks", "+x": "end", "-x": "end"})


def jar(m, bone, name, c, r=0.09, h=0.22, mat="block_l"):
    """Pot / cruche de gres : panse, col, bouchon."""
    x, y, z = c
    with m.prop(name):
        m.box(bone, name, x - r, y, z - r, x + r, y + h * 0.75, z + r, mat)
        m.box(bone, name + "_col", x - r * 0.55, y + h * 0.75, z - r * 0.55, x + r * 0.55, y + h, z + r * 0.55, mat)


def cabbage(m, bone, name, c, s=0.16, mat="cabbage"):
    x, y, z = c
    with m.prop(name):
        m.box(bone, name, x - s / 2, y, z - s / 2, x + s / 2, y + s * 0.8, z + s / 2, mat, rot=rot(y=zlib.crc32(name.encode()) % 40))


def lantern_hang(m, bone, name, hook, k, chain=0.35, scale=1.0):
    return lantern(m, bone, name, hook, k, scale=scale, hang=True, chain=chain)



def anvil_fr(m, bone, name, c, s=1.0, R=None):
    """Enclume (comme anvil) dans un repere tourne R autour du centre du pied c : enclume renversee, couchee."""
    x, y, z = c
    fr = Frame((x, y, z), np.eye(3) if R is None else R)
    S = s
    with m.prop(name):
        for nm, xa, xb, ya, yb, hz in (("pied", -0.27, 0.27, 0.0, 0.07, 0.18), ("pied_haut", -0.21, 0.21, 0.07, 0.13, 0.14),
                                       ("taille", -0.13, 0.13, 0.13, 0.27, 0.095),
                                       ("epaule", -0.19, 0.22, 0.27, 0.33, 0.125)):
            m.box(bone, "%s_%s" % (name, nm), x + xa * S, y + ya * S, z - hz * S, x + xb * S, y + yb * S, z + hz * S,
                  "anvil", frame=fr)
        m.box(bone, name + "_table", x - 0.23 * S, y + 0.33 * S, z - 0.145 * S, x + 0.25 * S, y + 0.45 * S,
              z + 0.145 * S, {"all": "anvil", "+y": "anvil_top"}, frame=fr)
        m.box(bone, name + "_talon", x + 0.25 * S, y + 0.37 * S, z - 0.11 * S, x + 0.36 * S, y + 0.445 * S,
              z + 0.11 * S, {"all": "anvil", "+y": "anvil_top"}, frame=fr)
        for i, (xa, xb, ya, yb, hz) in enumerate(((-0.35, -0.23, 0.345, 0.435, 0.105), (-0.45, -0.35, 0.36, 0.425, 0.075),
                                                  (-0.53, -0.45, 0.375, 0.415, 0.045))):
            m.box(bone, "%s_bigorne_%d" % (name, i), x + xa * S, y + ya * S, z - hz * S, x + xb * S, y + yb * S,
                  z + hz * S, "anvil", frame=fr)
    return fr


def table_over(m, bone, name, c, L=2.0, W=0.7, h=0.85, yaw=0.0):
    """Table RENVERSEE sur le flanc : plateau vertical (dessous vers l'avant), pieds a l'horizontale ; c = centre au
    sol, yaw autour de y."""
    x, y, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name + "_plateau", x - L / 2, 0.0, z - 0.05, x + L / 2, W, z + 0.05,
              {"all": "planks", "+x": "end", "-x": "end", "-y": None}, frame=fr)
        for i, (xa, ya) in enumerate(((-L / 2 + 0.08, 0.06), (L / 2 - 0.2, 0.06), (-L / 2 + 0.08, W - 0.18),
                                      (L / 2 - 0.2, W - 0.18))):
            if i == 3:
                m.box(bone, "%s_pied_%d" % (name, i), x + xa, ya, z + 0.05, x + xa + 0.12, ya + 0.12, z + 0.35,
                      {"all": "beam_h", "+z": "end"}, frame=fr)        # pied casse
                continue
            m.box(bone, "%s_pied_%d" % (name, i), x + xa, ya, z + 0.05, x + xa + 0.12, ya + 0.12, z + h - 0.05,
                  {"all": "beam_h", "+z": "end"}, frame=fr)
    return fr


def barrel_side(m, bone, name, c, r=0.3, L=0.8, yaw=0.0, burst=False):
    """Tonneau couche sur le flanc (renverse) : douelles en croix, deux cercles de fer ; burst = defonce (douelles
    eparses a cote)."""
    x, y, z = c
    R = rot(y=yaw)
    with m.prop(name):
        fr = Frame((x, r, z), R)
        m.box(bone, name + "_ame", x - L / 2, r - r * 0.72, z - r * 0.72, x + L / 2, r + r * 0.72, z + r * 0.72,
              {"all": "planks", "+x": "end", "-x": "end"}, frame=fr)
        m.box(bone, name + "_douelles_y", x - L / 2 + 0.05, r - r, z - r * 0.42, x + L / 2 - 0.05, r + r, z + r * 0.42,
              {"all": "planks", "+x": "end", "-x": "end", "-y": None}, frame=fr)
        m.box(bone, name + "_douelles_z", x - L / 2 + 0.08, r - r * 0.42, z - r, x + L / 2 - 0.08, r + r * 0.42, z + r,
              {"all": "planks", "+x": "end", "-x": "end"}, frame=fr)
        for i, xx in enumerate((x - L * 0.3, x + L * 0.2)):
            m.box(bone, "%s_cercle_%d" % (name, i), xx, 0.0, z - r * 0.42 - P * 0.6, xx + 0.06,
                  r + r + P * 0.6, z + r * 0.42 + P * 0.6, {"all": "iron", "-y": None}, frame=fr)
    if burst:
        rng = random.Random(zlib.crc32(name.encode()))
        for i in range(3):
            with m.prop("%s_douelle_%d" % (name, i)):
                rbox(m, bone, "%s_douelle_%d" % (name, i), (x + rng.uniform(-0.6, 0.6), 0.03, z + 0.5 + 0.18 * i),
                     (0.7, 0.05, 0.12), {"all": "planks", "+x": "end", "-x": "end"}, rot(y=rng.uniform(0, 180)))


def rolled(m, bone, name, a, b, r=0.11, mat="fabric"):
    """Toile roulee (paroi relevee) : rouleau de section octogonale (deux boites croisees) de a a b, liens de corde."""
    a, b = np.array(a, float), np.array(b, float)
    bx, fr, L = rod(m, bone, name, a, b, w=r * 2, mat=mat, end=mat)
    c = fr.pivot
    m.box(bone, name + "_x", c[0] - L / 2 + 0.03, c[1] - r * 0.7, c[2] - r * 1.15, c[0] + L / 2 - 0.03, c[1] + r * 0.7,
          c[2] + r * 1.15, mat, frame=Frame(c, rot(x=45.0), fr))
    for i, t in enumerate((0.18, 0.82)):
        xx = c[0] - L / 2 + t * L
        m.box(bone, "%s_lien_%d" % (name, i), xx, c[1] - r - P, c[2] - r - P, xx + 0.05, c[1] + r + P, c[2] + r + P,
              "rope_v", frame=fr)
    return fr



def collapsed_sheet(m, bone, name, c, w, h, yaw, ax, az, top, under, sub=None, floor=0.03):
    """Lambeau de toile effondree : plan couche (normale vers le haut) tourne de yaw (autour de y), incline de ax
    (autour de x) et az (autour de z) ; releve pour que son coin le plus bas reste au-dessus du sol. Dessus de la
    couleur, dessous dans l'ombre (meme decoupe)."""
    R = rot(y=yaw) @ rot(x=ax) @ rot(z=az) @ basis((1.0, 0.0, 0.0), (0.0, 0.0, -1.0))
    c = np.array(c, float)
    low = c[1] - abs(R[1, 0]) * w / 2 - abs(R[1, 1]) * h / 2
    if low < floor:
        c[1] += floor - low
    tilted_sheet(m, bone, name, c, w, h, R, top, under, sub=sub)
    return c



def extent_from_files(name, pad=0.05):
    """Etendue d'un etat recalculee depuis ses fichiers (comme finish : faces du .bbmodel + boites du descripteur)."""
    with open(os.path.join(ASSETS, "models/entity/%s.bbmodel" % name)) as f:
        model = json.load(f)
    pts = np.vstack([fc["corners"] for fc in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    with open(os.path.join(ASSETS, "bataille/%s_rouge.json" % name)) as f:
        cols = json.load(f)["colliders"]
    for c in cols:
        ext = [min(ext[0], c[0]), ext[1], min(ext[2], c[2]), max(ext[3], c[3]), max(ext[4], c[4]), max(ext[5], c[5])]
    return ext


def unify_files(type_key):
    """Meme emprise pour les trois etats d'un type, recalculee depuis les fichiers ecrits (generation partielle)."""
    names = ["bataille_tente_%s_%s" % (type_key, st) for st in STATES]
    if not all(os.path.exists(os.path.join(ASSETS, "models/entity/%s.bbmodel" % n)) for n in names):
        return None
    return unify_extents(type_key, [extent_from_files(n) for n in names])


GENERATORS = ("tente_forge", "tente_cuisine")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    res = []
    for w in which:
        mod = importlib.import_module("generate_bataille_" + w)
        for st, (_model, rep) in mod.main().items():
            total += rep["defects"]
            res.append(("%s_%s" % (w, st), rep["cubes"], rep["defects"]))
    for w, c, d in res:
        print("  %-32s %3d cubes  %d defaut(s)" % (w, c, d))
    print("BATAILLE GROUPE P : DEFAUTS TOTAUX = %d" % total)
