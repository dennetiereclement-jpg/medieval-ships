"""Bibliotheque du GROUPE D des decorations « Champ de bataille » (1.39.0) : feux, tombes, armes, poutre.

    bataille_feu_camp, bataille_tombe_soldat, bataille_fosse_commune, bataille_epave_feu (decorations),
    bataille_poutre_carbonisee, bataille_bouclier (6 couleurs), bataille_epee_plantee, bataille_casque (elements)
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_d.py all)

Copie adaptee de tools/jungle/junglelib_a.py (meme chaine : boites alignees ou dans un repere tourne, plans a une
face, materiaux peints, resolveur, lumiere cuite, audit, planches, icones, finish), elle-meme issue de
tools/necro/necrolib_c.py. Differences :
  * ATLAS DU GROUPE EN 6 COULEURS : textures/entity/bataille_d_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512,
    MEME disposition ; seule la PEINTURE DU BOUCLIER change (materiau shield_paint) ; terre, bois, pierre, acier,
    laiton, cuir, braises et flammes sont identiques. Les objets sans variante utilisent bataille_d_rouge.png ;
  * os d'animation du contrat 1.39 : flip_<nom>_f<k> (flammes en images successives : deux images d'une meme famille
    ne sont jamais appariees par le resolveur ni par l'audit, et une boite d'un os anime ne cache jamais la face
    d'une boite d'un autre os), flicker_<n> (flammes : cubes glow*), pulse_<n> (braises : cubes glow*), sway_<n>
    (marmite suspendue, pivot = crochet) ; points de particules (os VIDES) fx_ember, fx_blacksmoke, fx_smoke,
    fx_steam, fx_flame ;
  * primitives du groupe : monticule de terre en colonnes de voxels arrondi et irregulier (mound), epee (sword),
    casque a nasal (helmet), bouclier peint (shield), poutre carbonisee aux bouts eclates (charred_beam), fleche
    plantee (arrow), croix de bois (wood_cross), flammes en images (flames), braises (embers), touffes d'herbe (grass).

    import batlib_d as bd
    m = bd.Model("bataille_tombe_soldat")        # os racine, os "detail", atlas du groupe (6 couleurs)
    m.box(m.root, "pierre", x0, y0, z0, x1, y1, z1, "block")      # boite alignee, coordonnees en BLOCS
    f = m.frame((x, y, z), bd.rot(z=12))         # repere tourne : les boites y restent alignees
    m.sprite(bone, "herbe", c, w, h, R, "cut_grass")               # PLAN tourne : cube d'epaisseur 0, UNE face
    m.fx("fx_ember_0", (x, y, z))                # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    bd.finish(m, light=13, variants=False)       # resolve + export + descripteur(s) + icone(s) + audit + planche

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Materiaux "tuile" (64 px) plaques a 16 px par bloc ; materiaux "image" etires
sur la face (option sub = sous-rectangle, flip = miroir).

AUDIT (zero defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux sens, plans compris,
dans chaque image des familles flip_*), cubes < 1/64 (sauf plans a une seule face), plans a plusieurs faces, texels
alpha hors {0, 255} et faces pleines (non cut_*) sur texels transparents DANS LES 6 ATLAS (canal alpha identique
dans les 6 : memes trous), trous parasites (methode de tools/forge/forge_audit.py), contrat d'animation (os fx_*
vides et de type connu, pulse_/flicker_ = cubes glow*, sway_/flip_ non vides, noms d'os uniques, <= 400 cubes par
decoration et <= 120 par element modulaire, bornes).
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
OUT = os.path.join(SCRATCH, "out139")
REFDIR = os.path.join(SCRATCH, "ref139")
GROUP = "d"
ATLAS = "bataille_d"
COLORS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
SAFE_GAP = MIN_GAP * 1.12      # marge du resolveur (arrondis des rotations a 1e-4 px)
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# case de la planche bataille.png montree a cote du rendu (les elements modulaires : la case qui les montre)
REF_NUM = {"bataille_feu_camp": 12, "bataille_tombe_soldat": 17, "bataille_fosse_commune": 18,
           "bataille_epave_feu": 19, "bataille_poutre_carbonisee": 19, "bataille_bouclier": 14,
           "bataille_epee_plantee": 17, "bataille_casque": 17}
MODULAR = ("bataille_poutre_carbonisee", "bataille_bouclier", "bataille_epee_plantee", "bataille_casque")
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")
FLIP_RE = re.compile(r"^flip_(.+)_f(\d{1,3})$")

# ---------------------------------------------------------------- palette naturelle (relevee sur bataille.png)
_PAL = dict(
    wood="8a5e30", wood_l="b47e42", wood_d="4e3418", wood_g="6e5034",
    pole="946a3c", pole_l="c08c50", pole_d="523a1e",
    bark="5e4630", bark_l="7e6244", bark_d="33251a",
    earth="704b32", earth_l="986c45", earth_d="422c1d", earth_dd="2a1b11", clay="ae7f50",
    moss="6f8a2a", moss_l="a0b840", moss_d="3f521a", moss_h="ccdc5c",
    grass="7e9e30", grass_l="b8d050", grass_d="46601c", grass_h="dce87a",
    stone="7e7e7a", stone_l="a8a8a2", stone_d="545452", mortar="383836",
    blade="a2a6ae", blade_l="d4d7dc", blade_d="6e7279", blade_e="eceef2",
    steel="55585f", steel_l="80848c", steel_d="34363c", steel_h="b4b8be",
    band="a4a8b0", band_l="d0d3d8", band_d="6c7078",
    gold="d6a436", gold_l="f4d470", gold_d="8a6216", gold_dd="5a3e0e",
    leather="6a3a22", leather_l="925434", leather_d="3c1e10",
    iron="3c3c40", iron_l="5e5e66", iron_d="1e1e22", rust="7a4626", rust_l="a05e30",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    char="2c2622", char_l="54473e", char_m="3e342e", char_h="66574a",
    burnt="7a4626", burnt_l="a8663a", burnt_d="4a2a16",
    ash="726c66", ash_l="a09a92", ash_d="403c38",
    bone="e2d8c0", bone_l="f4eee0", bone_d="a89878",
    fl_w="fff6cc", fl_y="ffd23e", fl_o="ff8c1c", fl_r="e2481a", fl_d="a8280e",
    em="ff6418", em_l="ffae3c", em_d="b42a0a",
)
V = {k: rgb(c) for k, c in _PAL.items()}

# teinte de base de la peinture du bouclier (brief, section B)
SHIELD = {"rouge": "7a1c1c", "bleu": "22345e", "vert": "4b5a2c", "beige": "b9a37b", "noir": "232020",
          "blanc": "d2c9b2"}


# ---------------------------------------------------------------- peintres
class Painter(fd.Painter):
    def clear(self, i, j, c=None):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            c = c or V["moss_d"]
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


def _moss_clumps(p, n, top=False):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        if top:
            j = rng.randrange(max(1, p.h // 4))
        r = rng.randint(1, 2)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.8:
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 8))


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


def p_wood_h(p):
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], True)


def p_wood_v(p):
    _grain(p, V["wood"], V["wood_l"], V["wood_d"], False)


def p_pole_h(p):
    _grain(p, V["pole"], V["pole_l"], V["pole_d"], True)
    _specks(p, [V["char_l"], V["pole_d"]], 10)


def p_pole_v(p):
    _grain(p, V["pole"], V["pole_l"], V["pole_d"], False)
    _specks(p, [V["char_l"], V["pole_d"]], 10)


def p_bark(p):
    """Ecorce de buche : fibres verticales sombres, plaques claires, mousse en taches."""
    rng = p.rng
    for i in range(p.w):
        ph = rng.uniform(0, 6.28)
        base = V["bark"] if (i // 3) % 2 else mix(V["bark"], V["bark_l"], 0.3)
        for j in range(p.h):
            c = shade(base, 1.0 + 0.1 * math.sin(j * 0.35 + ph))
            if i % 5 == 4 and (j + int(ph * 3)) % 9 < 6:
                c = V["bark_d"]
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w // 4):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 6)):
            p.put(i, j + d, V["bark_l"] if d == 0 else mix(V["bark"], V["bark_l"], 0.5))
    _moss_clumps(p, 4)


def p_end(p):
    """Bois de bout (image etiree) : cernes concentriques, ecorce au bord."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = mix(rgb("c89a5e"), V["wood"], min(1, r))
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
    _moss_clumps(p, 4)


def p_block(sooty=False, pale=False):
    """Pierre biseautee (image etiree) : pierres du foyer, blocs, cailloux ; sooty = suie au bas ; pale = pierre
    gris clair (eboulis devant l'epave)."""
    def paint(p):
        w, h = p.w, p.h
        st, sl, sd = (rgb("aaa9a4"), rgb("cfcec8"), rgb("7a7976")) if pale else (V["stone"], V["stone_l"], V["stone_d"])
        p.cells(st, sl, sd, 2, 2, 7, 0.1, 0.1)
        for i in range(w):
            p.put(i, 0, sl)
            p.put(i, h - 1, sd if pale else V["mortar"])
        for j in range(h):
            p.put(0, j, sl)
            p.put(w - 1, j, sd)
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 5)):
            p.put(i, j, V["mortar"])
            i += rng.choice((-1, 0, 1))
            j += 1
        if sooty:
            for j in range(h // 2, h):
                for i in range(w):
                    if rng.random() < (j - h / 2) / h * 1.6:
                        p.put(i, j, p.jit(mix(p.get(i, j), V["char"], 0.6), 4))
    return paint


def _clods(p, base, light, dark, n, rmin=1, rmax=3):
    """Mottes de terre : taches arrondies de 2 a 6 px, haut-gauche eclaire, bas-droit dans l'ombre."""
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.randint(rmin, rmax)
        tone = p.jit(rng.choice((base, light, mix(base, light, 0.5), mix(base, dark, 0.35))), 8)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r + 1:
                    c = tone
                    if di + dj <= -r:
                        c = mix(tone, light, 0.4)
                    elif di + dj >= r:
                        c = mix(tone, dark, 0.45)
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 4))


def p_earth_side(p):
    """Flanc de monticule : mottes de terre irregulieres, fentes sombres, racines, cailloux, mousse rare."""
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(V["earth"] if (i * 7 + j * 3) % 5 else V["earth_d"], 10))
    _clods(p, V["earth"], V["earth_l"], V["earth_dd"], 150, 1, 3)
    rng = p.rng
    for _ in range(26):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        c = rng.choice((V["clay"], V["earth_d"], V["stone_d"], V["earth_dd"]))
        p.put(i, j, p.jit(c, 6))
        if rng.random() < 0.6:
            p.put(i + 1, j, p.jit(c, 6))
    for _ in range(5):                         # radicelles
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(2, 5)):
            p.put(i + d // 2, j + d, V["bark_l"])
    _specks(p, [V["moss"], V["moss_d"]], 8)


def p_earth_top(p):
    """Dessus de monticule : terre retournee, mottes claires, brins d'herbe et mousse en taches."""
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(mix(V["earth"], V["earth_l"], 0.4), 12))
    _clods(p, mix(V["earth"], V["earth_l"], 0.3), V["clay"], V["earth_d"], 130, 1, 2)
    rng = p.rng
    _specks(p, [V["clay"], V["earth_l"], V["stone"]], 18)
    for _ in range(9):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.randint(1, 3)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.75:
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(c, 8))
    _specks(p, [V["grass_l"], V["grass"]], 14)


def p_moss(p):
    p.cells(V["moss"], V["moss_l"], V["moss_d"], 2, 2, 12, 0.4, 0.4, True)
    _specks(p, [V["moss_h"], V["grass_l"]], 14)


def p_iron(p):
    """Fer de marmite : plaques sombres martelees, rouille en taches et coulures, suie."""
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for _ in range(14):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 4)):
            p.put(i, j + d, p.jit(V["rust"] if d else V["rust_l"], 8))
    for i in range(0, p.w, 8):                 # douelles / plis martelles
        for j in range(p.h):
            if (j + i) % 7:
                p.put(i, j, p.jit(V["iron_d"], 4))


def p_iron_band(p):
    """Cercle de fer clair (bord de marmite, anneaux, maillons) : arete claire, rivets."""
    for j in range(p.h):
        for i in range(p.w):
            c = V["iron_l"] if j % 4 == 0 else (V["iron"] if j % 4 < 3 else V["iron_d"])
            p.put(i, j, p.jit(c, 4))
    for i in range(3, p.w, 6):
        for j in range(1, p.h, 4):
            p.put(i, j, V["steel_l"])


def p_cauldron(p):
    """Fonte de marmite (tuile) : fer noir martele en cellules arrondies (aucune raie), reflets froids rares,
    rouille et suie en taches."""
    p.cells(rgb("2e2e33"), rgb("4a4a52"), rgb("17171b"), 3, 3, 5, 0.35, 0.4)
    rng = p.rng
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, rgb("6a6c74"))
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
    """Fond de marmite noirci de suie, braises de reflet."""
    p.cells(V["char"], V["char_l"], V["iron_d"], 2, 2, 6, 0.2, 0.2)
    _specks(p, [V["rust"], V["em_d"]], 10)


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


def p_ash(p):
    p.cells(V["ash"], V["ash_l"], V["ash_d"], 2, 2, 10, 0.35, 0.3)
    _specks(p, [V["char"], V["char_l"], V["ash_l"], V["em_d"]], 40)


def p_char(p):
    """Bois carbonise (tuile, fil horizontal) : ecailles noires en damier allonge, craquelures, aretes de cendre."""
    rng = p.rng
    for j in range(p.h):
        off = (j // 3) * 5
        for i in range(p.w):
            cell = ((i + off) // 6 + j // 3) % 3
            c = (V["char"], V["char_m"], V["char_l"])[cell]
            if (i + off) % 6 == 0 or j % 3 == 2:
                c = mix(c, V["iron_d"], 0.6)
            if j % 3 == 0 and rng.random() < 0.25:
                c = mix(c, V["char_h"], 0.6)
            p.put(i, j, p.jit(c, 4))
    for _ in range(26):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["ash"])
        p.put(i + 1, j, V["ash_d"])
    for _ in range(6):                         # veines de bois brule encore brun
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(3, 8)):
            p.put(i + d, j, V["burnt_d"])


def p_char_v(p):
    """Bois carbonise, fil vertical (poteaux debout)."""
    tmp = np.zeros((p.w, p.h, 4), np.uint8)
    q = Painter(tmp, 0, 0, p.h, p.w, p.rng.randrange(10 ** 6))
    p_char(q)
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, tuple(int(x) for x in tmp[i, j, :3]))


def p_burnt_end(p):
    """Bout eclate d'une poutre brulee (image etiree) : bois brun-orange dedans, bord noir."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            r = max(abs(i + 0.5 - w / 2) / (w / 2), abs(j + 0.5 - h / 2) / (h / 2))
            c = mix(V["burnt_l"], V["burnt"], r) if r < 0.7 else mix(V["burnt_d"], V["char"], (r - 0.7) / 0.3)
            if rng.random() < 0.15:
                c = V["char_l"]
            p.put(i, j, p.jit(c, 6))


def p_blade(p):
    """Lame d'epee (image etiree, haut = garde) : deux pans (gauche clair, droit plus sombre) separes par
    l'arete, fil clair sur les bords, rayures et taches de rouille rares."""
    w, h = p.w, p.h
    rng = p.rng
    mid = w // 2
    for j in range(h):
        for i in range(w):
            if i == 0:
                c = V["blade_e"]
            elif i == w - 1:
                c = V["blade_d"]
            elif i < mid:
                c = mix(V["blade_l"], V["blade"], i / mid * 0.35)
            elif i == mid:
                c = V["blade_e"]
            else:
                c = mix(V["blade"], V["blade_d"], 0.25 + (i - mid) / (w - mid) * 0.5)
            if (j * 7 + i * 3) % 23 == 0:
                c = shade(c, 0.9)
            p.put(i, j, p.jit(c, 3))
    for _ in range(4):
        i, j = rng.randrange(1, w - 1), rng.randrange(h)
        p.put(i, j, V["blade_d"])
    for _ in range(2):
        i, j = rng.randrange(1, w - 1), rng.randrange(h // 2, h)
        p.put(i, j, V["rust"])


def p_blade_edge(p):
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(V["blade_l"] if (i + j) % 5 else V["blade_e"], 3))


def p_gold(p):
    """Laiton / dore (tuile) : cellules chaudes, arete claire, ombre brune."""
    p.cells(V["gold"], V["gold_l"], V["gold_d"], 2, 2, 8, 0.45, 0.4)
    _specks(p, [V["gold_dd"]], 10)


def p_pommel(p):
    """Pommeau (image) : disque dore a bord sombre, cabochon brun au centre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = V["gold_l"] if (i + j) < w * 0.7 else V["gold"]
            if r > 0.85:
                c = V["gold_d"]
            if r < 0.34:
                c = V["leather_d"] if r > 0.18 else V["leather_l"]
            p.put(i, j, p.jit(c, 4))


def p_grip(p):
    """Poignee de cuir (image, fil horizontal) : lanieres enroulees en biais."""
    for j in range(p.h):
        for i in range(p.w):
            t = (j * 2 + i) % 6
            c = V["leather_l"] if t == 0 else (V["leather_d"] if t >= 4 else V["leather"])
            p.put(i, j, p.jit(c, 4))


def p_steel(p):
    """Acier de casque (tuile) : calotte sombre martelee, reflets clairs en haut des cellules."""
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 7, 0.45, 0.4)
    _specks(p, [V["steel_h"]], 10)
    _specks(p, [V["rust"]], 4)


def p_steel_band(p):
    """Bande de renfort clair rivetee (casque, cerclage du bouclier)."""
    w, h = p.w, p.h
    p.cells(V["band"], V["band_l"], V["band_d"], 4, 4, 5, 0.4, 0.45)
    for i in range(2, w, 4):
        for j in range(2, h, 4):
            p.put(i, j, V["gold_d"])
            p.put(i - 1, j - 1, V["gold_l"])


def p_helmet_face(p):
    """Visiere du casque (image etiree 16 x 8, haut = bandeau) : deux fentes des yeux noires de part et d'autre du
    nasal, joues de laiton sous les yeux, bord bas sombre."""
    w, h = p.w, p.h
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 6, 0.4, 0.35)
    for j in range(h):
        for i in range(w):
            if 1 <= j <= 3 and (1 <= i <= w // 2 - 2 or w // 2 + 1 <= i <= w - 2):
                p.put(i, j, rgb("0e0c0c") if j > 1 else rgb("1c1816"))
            if j >= 4 and (2 <= i <= w // 2 - 2 or w // 2 + 1 <= i <= w - 3):
                c = V["gold"] if j < h - 1 else V["gold_d"]
                if j == 4:
                    c = V["gold_l"]
                p.put(i, j, p.jit(c, 5))
            if w // 2 - 1 <= i <= w // 2:
                p.put(i, j, V["steel_h"] if i == w // 2 - 1 else V["steel_l"])
    for i in range(w):
        p.put(i, h - 1, V["steel_d"])


def p_dark(p):
    """Interieur sombre (dessous du casque, fond)."""
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(rgb("1a1614") if (i + j) % 3 else rgb("2a221e"), 3))


def p_shield_paint(var):
    """Face peinte du bouclier (image etiree 16 x 18) : couleur de la variante ombree (pas d'aplat), coups et
    rayures laissant voir le bois, ecaillures, salissures vers le bas."""
    base = rgb(SHIELD[var])
    lum = sum(base) / 3

    def paint(p):
        w, h = p.w, p.h
        rng = random.Random(4711)        # meme dessin dans les 6 couleurs
        light = mix(base, rgb("ffffff"), 0.18 if lum > 140 else 0.26)
        dark = shade(base, 0.72 if lum > 140 else 0.62)
        for j in range(h):
            for i in range(w):
                f = 0.55 + 0.45 * math.sin(i * 0.5 + j * 0.15)
                c = mix(dark, base, f)
                if i <= 1 or j <= 1:
                    c = mix(c, light, 0.45)
                if i >= w - 2 or j >= h - 2:
                    c = mix(c, dark, 0.6)
                if (i * 3 + j * 5) % 11 == 0:
                    c = mix(c, light, 0.3)
                p.put(i, j, c)
        for _ in range(4):                       # rayures : bois a nu
            i, j = rng.randrange(1, w - 2), rng.randrange(1, h - 2)
            L = rng.randint(2, 3)
            d = rng.choice((-1, 1))
            for k in range(L):
                p.put(i + k, j + k * d // 2, mix(V["wood"], base, 0.35) if k == 0 else mix(V["wood_d"], base, 0.4))
        for _ in range(5):                       # ecaillures sombres
            i, j = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
            p.put(i, j, shade(base, 0.45))
        for j in range(h - 5, h):                # boue en bas
            for i in range(w):
                if rng.random() < (j - h + 6) / 7.0:
                    p.put(i, j, mix(p.get(i, j), V["earth"], 0.55))
    return paint


def p_shield_back(p):
    """Revers du bouclier : planches verticales, traverses sombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["wood"] if (i // 4) % 2 else mix(V["wood"], V["wood_d"], 0.25)
            if i % 4 == 3:
                c = V["wood_d"]
            p.put(i, j, p.jit(c, 5))
    for j in (h // 4, 3 * h // 4):
        for i in range(w):
            p.put(i, j, V["wood_d"])
            p.put(i, j + 1, mix(V["wood"], V["wood_l"], 0.5))


def p_bone(p):
    p.cells(V["bone"], V["bone_l"], V["bone_d"], 2, 2, 6, 0.4, 0.3)


def p_glow_flame(core, mid, tip):
    """Flamme pleine lumiere (image etiree, haut = pointe) : coeur clair en bas et au centre, pointe sombre."""
    def paint(p):
        w, h = p.w, p.h
        for j in range(h):
            t = j / max(1, h - 1)              # 0 = haut (pointe), 1 = base
            for i in range(w):
                e = abs(i + 0.5 - w / 2) / (w / 2)
                k = t * (1.0 - 0.45 * e)
                c = mix(tip, mid, min(1, k * 1.6)) if k < 0.62 else mix(mid, core, min(1, (k - 0.62) / 0.38))
                p.put(i, j, p.jit(c, 6))
    return paint


def p_glow_ember(p):
    """Braises pleine lumiere : orange vif, points jaunes, croute rouge sombre."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            r = rng.random()
            c = V["em_l"] if r < 0.25 else (V["em_d"] if r > 0.82 else V["em"])
            p.put(i, j, p.jit(c, 8))


def p_glow_coal(p):
    """Bois incandescent : noir craquele a fentes orange (cubes glow des poutres qui couvent)."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["char_m"] if (i // 2 + j // 2) % 3 else V["char"]
            if (i + 2 * j) % 5 == 0 or rng.random() < 0.18:
                c = V["em"] if rng.random() < 0.7 else V["em_l"]
            p.put(i, j, p.jit(c, 5))


# ---------------------------------------------------------------- materiaux decoupes (alpha 0 / 255)
def p_cut_grass(base, light, dark, hl, tall=False):
    """Touffe d'herbe (image) : brins de 1 px, hauteurs et inclinaisons variees ; tall = grandes herbes droites."""
    def paint(p):
        w, h = p.w, p.h
        p.clear_all(dark)
        rng = p.rng
        for i in range(0, w):
            if rng.random() < (0.35 if tall else 0.25):
                continue
            L = rng.randint(h // 2 if tall else h // 3, h)
            lean = rng.choice((-1, 0, 0, 1)) if not tall else rng.choice((0, 0, 0, 1, -1))
            x = i
            for d in range(L):
                j = h - 1 - d
                if d and d % (6 if tall else 4) == 0:
                    x += lean
                c = dark if d < 2 else (base if d < L * 0.6 else light)
                if d >= L - 2 and tall:
                    c = hl
                elif d == L - 1:
                    c = hl
                p.put(x, j, p.jit(c, 7))
    return paint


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


def p_cut_fletch(red=False):
    """Empennage de fleche (image 6 x 8, haut = encoche) : plume blanche (ou rouge) a bord ombre, bande de
    l'autre couleur, pointe sombre."""
    def paint(p):
        w, h = p.w, p.h
        p.clear_all(V["bone_d"])
        main, band = ((rgb("b42a22"), rgb("7e1812")), (V["bone_l"], V["bone"])) if red else \
            ((V["bone_l"], V["bone"]), (rgb("b42a22"), rgb("7e1812")))
        for j in range(h):
            for i in range(w):
                if i >= (h - 1 - j) * w // (2 * h) and j < h - 1:
                    c = main[0] if i < w - 2 else main[1]
                    if j in (h // 2, h // 2 + 1):
                        c = band[0] if i < w - 2 else band[1]
                    if j < 2:
                        c = V["bone_d"]
                    p.put(i, j, c)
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


# (nom: largeur, hauteur, peintre[, varie]) ; largeur 64 = tuile au monde, sinon image etiree ; cut_* = alpha 0/255
# varie = True : le peintre prend la couleur (seule la peinture du bouclier change d'un atlas a l'autre)
MATERIALS = {
    "wood_h": (64, 64, p_wood_h), "wood_v": (64, 64, p_wood_v), "pole_h": (64, 64, p_pole_h),
    "pole_v": (64, 64, p_pole_v), "bark": (64, 64, p_bark), "stone": (64, 64, p_stone),
    "earth_side": (64, 64, p_earth_side), "earth_top": (64, 64, p_earth_top), "moss": (64, 64, p_moss),
    "iron": (64, 64, p_iron), "ash": (64, 64, p_ash), "char": (64, 64, p_char), "char_v": (64, 64, p_char_v),
    "steel": (64, 64, p_steel), "gold": (64, 64, p_gold),
    "rope_h": (64, 64, p_rope_h), "rope_v": (64, 64, p_rope_v), "iron_band": (64, 64, p_iron_band),
    "steel_band": (64, 64, p_steel_band), "soot": (64, 64, p_soot), "bone": (64, 64, p_bone),
    # images
    "end": (16, 16, p_end), "block": (16, 16, p_block()), "block_sooty": (16, 16, p_block(True)),
    "burnt_end": (8, 8, p_burnt_end), "blade": (6, 32, p_blade), "blade_edge": (4, 16, p_blade_edge),
    "pommel": (8, 8, p_pommel), "grip": (4, 8, p_grip), "helmet_face": (16, 8, p_helmet_face), "dark": (8, 8, p_dark),
    "shield_paint": (16, 18, p_shield_paint, True), "shield_back": (16, 18, p_shield_back),
    "glow_flame": (8, 16, p_glow_flame(V["fl_w"], V["fl_y"], V["fl_o"])),
    "glow_flame_o": (8, 16, p_glow_flame(V["fl_y"], V["fl_o"], V["fl_r"])),
    "glow_flame_r": (8, 16, p_glow_flame(V["fl_o"], V["fl_r"], V["fl_d"])),
    "glow_ember": (16, 16, p_glow_ember), "glow_coal": (16, 16, p_glow_coal),
    "cut_grass": (16, 12, p_cut_grass(V["grass"], V["grass_l"], V["grass_d"], V["grass_h"])),
    "cut_grass_tall": (16, 16, p_cut_grass(V["moss"], V["grass_l"], V["moss_d"], V["grass_h"], tall=True)),
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["earth"]])),
    "cut_patch_earth": (32, 32, p_cut_patch(V["earth"], V["earth_l"], V["earth_d"], [V["stone"], V["moss"]])),
    "cut_patch_ash": (32, 32, p_cut_patch(V["ash"], V["ash_l"], V["ash_d"], [V["char"], V["em_d"]])),
    "cut_fletch": (6, 8, p_cut_fletch()), "cut_chain": (4, 16, p_cut_chain),
    "cut_fletch_r": (6, 8, p_cut_fletch(True)), "block_pale": (16, 16, p_block(pale=True)),
    "cauldron": (64, 64, p_cauldron), "cauldron_rim": (64, 64, p_cauldron_rim),
}
MATERIALS.update(PT.MATERIALS)       # pointes 1.40.1 (a la fin : disposition des materiaux existants inchangee)
CUT = {n for n in MATERIALS if n.startswith("cut_")}
VARYING = {n for n, spec in MATERIALS.items() if len(spec) > 3 and spec[3]}
BASE_ROWS = 448          # materiaux en y < 448 ; dessous, zones de lumiere cuite des deux feux
ZONES = {"bataille_feu_camp": (0, 448), "bataille_epave_feu": (256, 448)}
ZONE_W, ZONE_H = 256, 64


class Atlas:
    """Atlas du groupe en 6 couleurs (512 x 512, meme disposition). arr / base = atlas rouge (rendu, audit des
    trous) ; arrs[couleur] = les 6 atlas. save(owner) repeint les materiaux et la zone de lumiere cuite de owner, et
    garde les zones des autres decorations telles qu'elles sont dans les fichiers deja ecrits."""

    def __init__(self):
        self.regions = {}
        x = y = row = 0
        for name, spec in MATERIALS.items():
            w, h = spec[0], spec[1]
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS")
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["earth_d"]
        a[..., 3] = 255
        for i, (name, spec) in enumerate(MATERIALS.items()):
            u0, v0, w, h = self.regions[name]
            painter = spec[2](COLORS[0]) if name in VARYING else spec[2]
            painter(Painter(a, u0, v0, w, h, 2000 + i * 41))
        self.arrs = {COLORS[0]: a}
        for c in COLORS[1:]:
            b = a.copy()
            for i, (name, spec) in enumerate(MATERIALS.items()):
                if name in VARYING:
                    u0, v0, w, h = self.regions[name]
                    spec[2](c)(Painter(b, u0, v0, w, h, 2000 + i * 41))
            self.arrs[c] = b
        self.arr = a
        self.base = a.copy()
        self.bases = {c: v.copy() for c, v in self.arrs.items()}

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy = ZONES[owner]
            for c in COLORS:
                self.arrs[c][zy:zy + ZONE_H, zx:zx + ZONE_W] = self.bases[c][zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self, c=COLORS[0]):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, c))

    def save(self, owner=None):
        """Ecrit les 6 atlas ; rend les octets du PNG rouge (texture embarquee dans le .bbmodel)."""
        out = None
        for c in COLORS:
            p = self.path(c)
            arr = self.arrs[c]
            if owner is not None and os.path.exists(p):
                old = np.array(Image.open(p).convert("RGBA"))
                if old.shape == arr.shape:
                    for other, (zx, zy) in ZONES.items():
                        if other != owner:
                            arr[zy:zy + ZONE_H, zx:zx + ZONE_W] = old[zy:zy + ZONE_H, zx:zx + ZONE_W]
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(arr, "RGBA").save(p)
            if out is None:
                with open(p, "rb") as f:
                    out = f.read()
        return out


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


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


def _flip_of(bone):
    """(famille, numero) de l'image flip_<famille>_f<k> qui contient l'os, ou None."""
    while bone is not None:
        mm = FLIP_RE.match(bone.name)
        if mm:
            return (mm.group(1), int(mm.group(2)))
        bone = bone.parent
    return None


def _anim_of(bone):
    """Nom de l'os anime (flip_, flicker_, sway_, pulse_...) le plus interne qui contient l'os, ou None."""
    while bone is not None:
        if bone.name.startswith(ANIM):
            return bone.name
        bone = bone.parent
    return None


def _exclusive(a, b):
    """Deux boites de deux images differentes d'une meme famille flip_* : jamais visibles ensemble."""
    fa, fb = getattr(a, "fam", None), getattr(b, "fam", None)
    return fa is not None and fb is not None and fa[0] == fb[0] and fa[1] != fb[1]


def _fkey(b):
    return 0 if b.frame is None else b.frame.id


def _wminy_of(lohi, b):
    """Plus bas point (monde) de la boite b si elle avait les bornes lohi = (lo, hi)."""
    lo, hi = lohi
    return min(float(b.frame.apply([(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]])[1])
               for i in (0, 1) for j in (0, 1) for k in (0, 1))


def _wminy(b):
    """Plus bas point (monde) de la boite b."""
    if b.frame is None:
        return float(b.lo[1])
    return min(float(b.frame.apply([(b.lo, b.hi)[i][0], (b.lo, b.hi)[j][1], (b.lo, b.hi)[k][2]])[1])
               for i in (0, 1) for j in (0, 1) for k in (0, 1))


class Model(fd.Model):
    """Modele a boites alignees (dans le monde ou dans un repere tourne) + plans, atlas du groupe A."""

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
        b.frame = frame
        b.fam = _flip_of(bone)
        b.anim = _anim_of(bone)
        if own and frame is not None and frame.parent is None:
            cs = np.array([frame.apply([(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]])
                           for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            dy = 0.003 - cs[:, 1].min()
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
        for f in fs_b:
            buckets.setdefault(self._bk(f), []).append(f)
        out = []
        for fa in fs_a:
            fk, k, q = self._bk(fa)
            for d in (-1, 0, 1):
                for fb in buckets.get((fk, k, q + d), ()):
                    if fb[7] is fa[7] or (same and id(fb) <= id(fa)) or _exclusive(fa[7], fb[7]):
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
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= SAFE_GAP or _exclusive(fb[7], exclude):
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
                    if self._moves.get(id(b), 0) >= 6 or getattr(b, "_rm", 0) >= 10:   # jamais de derive cumulee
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
                        if b.frame is not None and _wminy(b) < -1e-9 and _wminy(b) < min(_wminy_of(old, b), 0.0) - 1e-9:
                            b.lo, b.hi = old
                            continue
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
                b._rm = getattr(b, "_rm", 0) + 1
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
        prs = [(f, g, dd) for f, g, dd in DA.parallel_pairs(fs, gap=SAFE_GAP) if not _exclusive(f["b"], g["b"])]
        done = set()
        n = 0
        for f, g, dd in prs:
            if id(f["b"]) in done or id(g["b"]) in done:
                continue
            cands = []
            for a, o in ((f, g), (g, f)):
                b = a["b"]
                vol = float(np.prod(np.maximum(b.hi - b.lo, 1e-3)))
                cands.append((b.frame is None, vol, id(b), a, o))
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
                    if c is b or c.anim != b.anim:      # un os anime ne cache rien d'un autre os (et reciproquement)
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
        tname = ATLAS + "_" + COLORS[0] + ".png"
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


# ---------------------------------------------------------------- primitives du groupe D
def snap(v, q=P):
    return round(v / q) * q


def grass(m, bone, name, c, h=0.4, w=0.5, rng=None, n=2, mat="cut_grass"):
    """Touffe d'herbe : n plans verticaux croises (lacets au hasard)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    a0 = rng.uniform(0, 180)
    for i in range(n):
        a = math.radians(a0 + i * 180.0 / n + rng.uniform(-12, 12))
        R = basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0))
        m.sprite(bone, "%s_%d" % (name, i), (c[0], c[1] + h / 2 + 0.005, c[2]), w, h, R, mat, flip=bool(i % 2))


def patch(m, bone, name, c, sx, sz, y=0.02, mat="cut_patch_grass", flip=False):
    """Plaque de sol irreguliere posee a plat (plan a une face, decoupe : jamais une plateforme carree)."""
    return m.plane_xz(bone, name, c[0] - sx / 2, c[1] - sz / 2, c[0] + sx / 2, c[1] + sz / 2, y, mat, flip=flip)


def rock(m, bone, name, c, s, rng=None, mat="block", yaw=None):
    """Caillou / bloc de pierre : une boite biseautee (tournee de yaw si donne) et un petit eclat accole."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    x, z = c
    with m.prop(name):
        R = rot(y=yaw if yaw is not None else rng.uniform(-35, 35))
        m.box(bone, name, x - s[0] / 2, 0, z - s[2] / 2, x + s[0] / 2, s[1], z + s[2] / 2, mat, rot=R)


def lash(m, bone, name, c, w, d, n=3, frame=None, mat="rope_h"):
    """Ligature : n tours de corde de 1 px jointifs, en saillie alternee autour d'une piece de section w x d (axe y
    du repere ; aucune fente entre deux tours)."""
    x, y, z = c
    out = []
    for i in range(n):
        yy = y + (i - (n - 1) / 2) * P
        g = P * (0.6 + 0.3 * (i % 2))
        out.append(m.box(bone, "%s_%d" % (name, i), x - w / 2 - g, yy - P / 2, z - d / 2 - g, x + w / 2 + g, yy + P / 2,
                         z + d / 2 + g, mat, frame=frame))
    return out


def stick(m, bone, name, a, b, w, d=None, roll=0.0, kind="pole", end="end", parent=None, mat=None):
    """Piece de bois (poteau, perche, poutre) de a a b, section w x d : boite alignee dans un repere tourne dont
    l'axe y suit a -> b (fil du bois vertical dans le repere, bouts en bois de bout). Rend (boite, repere)."""
    a, b = np.array(a, float), np.array(b, float)
    dv = b - a
    L = float(np.linalg.norm(dv))
    up = dv / L
    ref = np.array([0.0, 0.0, 1.0]) if abs(up[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    xv = np.cross(up, ref)
    xv /= np.linalg.norm(xv)
    zv = np.cross(xv, up)
    R = np.column_stack([xv, up, zv]) @ _ry(roll)
    fr = Frame(a, R, parent)
    d = d or w
    side = mat or {"pole": "pole_v", "wood": "wood_v", "char": "char_v", "bark": "bark"}[kind]
    b_ = m.box(bone, name, a[0] - w / 2, a[1], a[2] - d / 2, a[0] + w / 2, a[1] + L, a[2] + d / 2,
               {"all": side, "+y": end, "-y": end if a[1] > 0.05 else None}, frame=fr)
    if parent is None:
        lift([b_], fr, 0.003)
    return b_, fr


def mound(m, bone, name, blobs, seed, cell=0.25, step=2 * P, rough=0.05, moss=0.22, edge=0.12, clods=14, mosses=8,
          dips=(), side="earth_side", top_mat="earth_top", hmax=None, steep_front=None):
    """Monticule de terre ARRONDI et IRREGULIER en colonnes de voxels (cellules cell x cell, hauteurs par pas de
    step) : h(x, z) = max des bosses (cx, cz, rx, rz, h) en dome, bruit, contour dechiquete (jamais carre) ; flancs
    en mottes de terre, dessus de terre retournee ou de mousse ; mottes et plaques de mousse posees de biais sur le
    dessus. Les colonnes voisines de meme hauteur se cachent l'une l'autre (aucune face coplanaire). Rend top(x, z) :
    hauteur du dessus au point (x, z)."""
    rng = random.Random(seed)
    xs0 = min(b[0] - b[2] for b in blobs) - cell
    xs1 = max(b[0] + b[2] for b in blobs) + cell
    zs0 = min(b[1] - b[3] for b in blobs) - cell
    zs1 = max(b[1] + b[3] for b in blobs) + cell
    nx, nz = int(math.ceil((xs1 - xs0) / cell)), int(math.ceil((zs1 - zs0) / cell))
    ph = [rng.uniform(0, 6.3) for _ in range(6)]

    def hf(x, z):
        best = 0.0
        for (cx, cz, rx, rz, h) in blobs:
            a = math.atan2(z - cz, x - cx)
            jag = 1.0 + edge * (math.sin(3 * a + ph[0]) * 0.6 + math.sin(5 * a + ph[1]) * 0.4)
            d = math.hypot((x - cx) / (rx * jag), (z - cz) / (rz * jag))
            if d < 1.0:
                if steep_front and z > cz:          # face avant raide : plateau puis chute franche
                    k = min(1.0, (z - cz) / (rz * jag * 0.6))
                    pw = 2 + (steep_front - 2) * k
                    best = max(best, h * (1 - d ** pw) ** (0.75 - 0.35 * k))
                else:
                    best = max(best, h * (1 - d ** 2) ** 0.75)
        for (cx, cz, r, dh) in dips:
            d = math.hypot(x - cx, z - cz) / r
            if d < 1:
                best -= dh * (1 - d * d)
        return best
    H = {}
    for i in range(nx):
        for j in range(nz):
            x, z = xs0 + (i + 0.5) * cell, zs0 + (j + 0.5) * cell
            h = hf(x, z)
            if h <= 0:
                continue
            h += rng.uniform(-rough, rough) * (1.0 if h > step * 1.5 else 0.4)
            q = round(h / step) * step
            if hmax is not None:
                q = min(q, hmax)
            if q >= step - 1e-9:
                H[(i, j)] = q
    for (i, j), q in sorted(H.items()):
        x0, z0 = xs0 + i * cell, zs0 + j * cell
        topm = "moss" if rng.random() < moss else top_mat
        m.box(bone, "%s_%d_%d" % (name, i, j), x0, 0.0, z0, x0 + cell, q, z0 + cell, {"all": side, "+y": topm})

    def top(x, z):
        i, j = int(math.floor((x - xs0) / cell)), int(math.floor((z - zs0) / cell))
        return H.get((i, j), 0.0)
    keys = sorted(H)
    for k in range(clods + mosses):
        i, j = keys[rng.randrange(len(keys))]
        q = H[(i, j)]
        if q < step * 1.5:
            continue
        x0, z0 = xs0 + i * cell, zs0 + j * cell
        s = rng.uniform(0.08, 0.16) if k < clods else rng.uniform(0.12, 0.2)
        cx = x0 + rng.uniform(s / 2 + 0.01, cell - s / 2 - 0.01)
        cz = z0 + rng.uniform(s / 2 + 0.01, cell - s / 2 - 0.01)
        th = rng.choice((P, 1.5 * P)) if k < clods else P * 0.75
        mat = {"all": "earth_side", "+y": "earth_top", "-y": None} if k < clods else {"all": "moss", "-y": None}
        with m.prop("%s_motte_%d" % (name, k)):
            m.box(m.detail, "%s_motte_%d" % (name, k), cx - s / 2, q - P / 4, cz - s / 2, cx + s / 2, q + th, cz + s / 2,
                  mat, rot=rot(y=rng.uniform(-40, 40)), ground=False)
    return top


def sword(m, bone, name, base, yaw=0.0, tilt=(0.0, 0.0), blade=0.95, bury=0.1, heap=True):
    """Epee plantee : lame d'acier EFFILEE (arete centrale, demi-lames inclinees dont les fils convergent vers la
    pointe enfouie en base), garde de laiton a quillons evases et langue, fusee de cuir, pommeau dore a huit pans et
    cabochon. Repere tourne
    (tilt = (x, z) degres, puis yaw). Rend le repere et la hauteur du pommeau."""
    R = _ry(yaw) @ _rz(tilt[1]) @ _rx(tilt[0])
    bx, by, bz = base
    fr = Frame(base, R)
    y0 = by - bury
    L = by + blade
    W, Th = 0.16, 0.07

    def B(nm, x0, x1, y_0, y_1, z0, z1, mat, f=fr):
        return m.box(bone, "%s_%s" % (name, nm), bx + x0, y_0, bz + z0, bx + x1, y_1, bz + z1, mat, frame=f)
    # lame effilee (1.40.1) : arete centrale et deux demi-lames inclinees en V dont les fils convergent vers la
    # pointe enfouie (la lame se retrecit franchement jusqu'au sol)
    PT.tapered_blade(sys.modules[__name__], m, bone, name + "_lame", fr, base, y0, L + 0.04, W, Th, ground_ratio=0.62)
    B("langue", -0.05, 0.05, L - 0.07, L + 0.03, -0.06, 0.06, "gold")
    B("garde", -0.1, 0.1, L, L + 0.105, -0.065, 0.065, "gold")
    for s in (-1, 1):
        B("quillon_%d" % (s > 0), min(s * 0.1, s * 0.2), max(s * 0.1, s * 0.2), L, L + 0.105, -0.045, 0.045,
          "gold")
        B("quillon_bout_%d" % (s > 0), min(s * 0.185, s * 0.255), max(s * 0.185, s * 0.255), L - 0.02, L + 0.125,
          -0.065, 0.065, "gold")
    B("fusee", -0.042, 0.042, L + 0.1, L + 0.33, -0.042, 0.042, {"all": "grip", "+y": None, "-y": None})
    B("fusee_bague", -0.05, 0.05, L + 0.33, L + 0.375, -0.05, 0.05, "gold")
    pc = np.array([bx, L + 0.45, bz])
    B("pommeau", -0.075, 0.075, L + 0.375, L + 0.525, -0.056, 0.056,
      {"all": "gold", "+z": "pommel", "-z": "pommel"})
    f2 = Frame(pc, _rz(45.0), fr)
    m.box(bone, "%s_pommeau_pans" % name, bx - 0.068, pc[1] - 0.068, bz - 0.032, bx + 0.068, pc[1] + 0.068, bz + 0.032,
          "gold", frame=f2)
    if heap:                              # terre tassee au pied de la lame (aucune fente entre lame et sol)
        m.box(bone, "%s_motte" % name, bx - 0.21, by - 0.03, bz - 0.16, bx + 0.2, by + 0.07, bz + 0.17,
              {"all": "earth_side", "+y": "earth_top"}, ground=False)
        m.box(bone, "%s_motte_haut" % name, bx - 0.13, by + 0.06, bz - 0.1, bx + 0.12, by + 0.13, bz + 0.11,
              {"all": "earth_side", "+y": "earth_top", "-y": None}, ground=False)
    return fr, fr.apply(pc)


def lift(boxes, frame, floor=0.004):
    """Remonte un objet tourne (ses boites et le pivot de son repere) pour que son point le plus bas soit a floor."""
    low = min(_wminy(b) for b in boxes)
    d = floor - low
    if d > 0:
        for b in boxes:
            b.lo[1] += d
            b.hi[1] += d
        frame.pivot[1] += d
    return max(d, 0.0)


def helmet(m, bone, name, c, yaw=0.0, tilt=(0.0, 0.0), s=1.0, floor=0.004):
    """Casque a nasal (spangenhelm) : jupe d'acier sombre dont la face avant porte la visiere (fentes des yeux,
    joues de laiton), bandeau clair rivete, calotte en trois gradins, bandes de renfort croisees, nasal ; dessous
    sombre (interieur). c = centre du bord bas ; repere tourne (tilt (x, z), puis yaw)."""
    R = _ry(yaw) @ _rz(tilt[1]) @ _rx(tilt[0])
    fr = Frame(c, R)
    cx, cy, cz = c

    def B(nm, hx, y0, y1, hz, mat, ox=0.0, oz=0.0):
        return m.box(bone, "%s_%s" % (name, nm), cx + ox - hx * s, cy + y0 * s, cz + oz - hz * s, cx + ox + hx * s,
                     cy + y1 * s, cz + oz + hz * s, mat, frame=fr)
    B("jupe", 0.225, 0.0, 0.2, 0.225, {"all": "steel", "+z": "helmet_face", "-y": "dark"})
    B("bandeau", 0.25, 0.17, 0.255, 0.25, "steel_band")
    B("calotte_0", 0.228, 0.255, 0.335, 0.228, {"all": "steel", "-y": None})
    B("calotte_1", 0.205, 0.335, 0.405, 0.205, {"all": "steel", "-y": None})
    B("calotte_2", 0.165, 0.405, 0.465, 0.165, {"all": "steel", "-y": None})
    B("calotte_3", 0.105, 0.465, 0.51, 0.105, {"all": "steel", "-y": None})
    # bandes croisees : chaque dessus a >= 1/32 de tout autre dessus qu'il recouvre (aucune face a reculer)
    for i, (hz, y0, y1, y2) in enumerate(((0.248, 0.255, 0.36, 0.385), (0.225, 0.335, 0.425, 0.445),
                                          (0.185, 0.405, 0.49, None), (0.125, 0.465, 0.535, None))):
        B("bande_av_%d" % i, 0.04, y0, y1, hz, {"all": "steel_band", "-y": None})
        if y2 is not None:
            B("bande_ct_%d" % i, hz, y0, y2, 0.04, {"all": "steel_band", "-y": None})
    B("nasal", 0.03, 0.035, 0.255, 0.035, "steel_band", oz=0.245)
    lift([b for b in m.boxes if b.name.startswith(name + "_")], fr, floor)
    return fr


def shield(m, bone, name, base, yaw=0.0, lean=16.0, W=0.84, H=1.0):
    """Bouclier peint : ame de planches (face shield_paint = couleur de la variante, revers en planches), cerclage
    d'acier rivete aux coins abattus, bande et traverse de laiton, umbo central, poignee de cuir au revers. base =
    milieu du bord bas ; penche en arriere de lean degres (haut vers -z), puis tourne de yaw."""
    R = _ry(yaw) @ _rx(-lean)
    fr = Frame(base, R)
    bx, by, bz = base
    t = 0.06
    c = 0.1
    e = 0.025

    def B(nm, x0, x1, y0, y1, z0, z1, mat, f=fr):
        return m.box(bone, "%s_%s" % (name, nm), bx + x0, by + y0, bz + z0, bx + x1, by + y1, bz + z1, mat, frame=f)
    hw = W / 2
    core = B("ame", -hw + e, hw - e, e, H - e, -t / 2, t / 2,
             {"all": "wood_v", "+z": "shield_paint", "-z": "shield_back"})
    core.sub = (e / W, e / H, 1 - e / W, 1 - e / H)
    rz = t / 2 + 0.022
    B("cercle_haut", -hw, hw, H - 0.06, H, -rz, rz, "steel_band")
    B("cercle_bas", -hw, hw, 0.0, 0.06, -rz, rz, "steel_band")
    B("cercle_g", -hw, -hw + 0.06, 0.06, H - 0.06, -rz, rz, "steel_band")
    B("cercle_d", hw - 0.06, hw, 0.06, H - 0.06, -rz, rz, "steel_band")
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        xa, xb = sorted((sx * (hw - 0.1), sx * (hw + 0.025)))
        ya, yb = (H - 0.1, H + 0.025) if sy > 0 else (0.0, 0.1)
        B("coin_%d" % i, xa, xb, ya, yb, -rz - 0.025, rz + 0.025, "steel_band")
    zf = t / 2
    B("bande", -0.05, 0.05, 0.03, H - 0.03, zf - 0.01, zf + 0.04, "gold")
    ym = H * 0.56
    B("traverse", -0.2, 0.2, ym - 0.045, ym + 0.045, zf - 0.01, zf + 0.02, "gold")
    B("umbo", -0.085, 0.085, ym - 0.085, ym + 0.085, zf - 0.01, zf + 0.075, "gold")
    B("umbo_pointe", -0.035, 0.035, ym - 0.035, ym + 0.035, zf + 0.07, zf + 0.105, "steel_band")
    B("poignee", -0.24, 0.24, ym - 0.04, ym + 0.03, -zf - 0.045, -zf + 0.01, "grip")
    lift([b for b in m.boxes if b.name.startswith(name + "_")], fr, 0.004)
    return fr


def charred_beam(m, bone, name, a, b, w=0.26, h=0.24, roll=0.0, rng=None, glow_bone=None, embers=2, parent=None,
                 splinter=(True, True)):
    """Poutre carbonisee de a a b (axe), section w x h : corps de bois brule (ecailles noires), bouts ECLATES en
    quatre esquilles de longueurs inegales (bois brun-orange dedans), braises incandescentes (cubes glow dans
    glow_bone, os pulse_) posees sur le dessus. Rend (repere, longueur)."""
    rng = rng or random.Random(zlib.crc32((m.name + name).encode()))
    a, b = np.array(a, float), np.array(b, float)
    dv = b - a
    L = float(np.linalg.norm(dv))
    xv = dv / L
    ref = np.array([0.0, 1.0, 0.0]) if abs(xv[1]) < 0.9 else np.array([0.0, 0.0, 1.0])
    zv = np.cross(xv, ref)
    zv /= np.linalg.norm(zv)
    yv = np.cross(zv, xv)
    R = np.column_stack([xv, yv, zv]) @ _rx(roll)
    fr = Frame(a, R, parent)
    ax, ay, az = a
    k = 0.13

    def B(nm, x0, x1, y0, y1, z0, z1, mat, bn=None):
        return m.box(bn or bone, "%s_%s" % (name, nm), ax + x0, ay + y0, az + z0, ax + x1, ay + y1, az + z1, mat,
                     frame=fr)
    x0 = k if splinter[0] else 0.0
    x1 = L - k if splinter[1] else L
    B("corps", x0, x1, -h / 2, h / 2, -w / 2, w / 2, {"all": "char", "+x": "burnt_end", "-x": "burnt_end"})
    for end, on in ((0, splinter[0]), (1, splinter[1])):
        if not on:
            continue
        # quatre esquilles jointives (memes faces exterieures que le corps : aucune fente), separees en un point
        # decentre propre a chaque bout, de longueurs inegales
        srng = random.Random(zlib.crc32(("%s_%d" % (name, end)).encode()))
        ys, zs = srng.uniform(-0.2, 0.2) * h, srng.uniform(-0.2, 0.2) * w
        for q, (sy, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
            ext = rng.choice((0.02, 0.06, 0.1, 0.15, 0.2))
            rng.random()
            rng.random()
            ya, yb = (-h / 2, ys) if sy < 0 else (ys, h / 2)
            za, zb = (-w / 2, zs) if sz < 0 else (zs, w / 2)
            if end:
                xa, xb = L - k, L - k + ext + 0.02
            else:
                xa, xb = k - ext - 0.02, k
            B("esquille_%d_%d" % (end, q), xa, xb, ya, yb, za, zb,
              {"all": "char", "+x": "burnt_end", "-x": "burnt_end"})
    if glow_bone is not None:
        for i in range(embers):
            t0 = rng.uniform(0.2, max(0.25, L - 0.45))
            ln = rng.uniform(0.1, 0.2)
            zz = rng.uniform(-w / 2 + 0.03, w / 2 - 0.1)
            m.box(glow_bone, "glow_%s_braise_%d" % (name, i), ax + t0, ay + h / 2 - 0.03, az + zz, ax + t0 + ln,
                  ay + h / 2 + 0.025, az + zz + rng.uniform(0.06, 0.09), "glow_coal", frame=fr)
    if parent is None:
        lift([bx for bx in m.boxes if bx.frame is fr], fr, 0.004)
    return fr, L


def arrow(m, bone, name, base, yaw=0.0, lean=20.0, L=0.75, fletch="cut_fletch", fs=1.0):
    """Fleche plantee dans le sol (fer enfoui) : hampe de bois clair, empennage de deux PLANS croises decoupes
    (plumes en miroir a encoches, bande ; fletch = cut_fletch blanc / cut_fletch_r rouge), encoche de corne (nock)
    3D au bout. Repere tourne (lean autour de z, puis yaw)."""
    R = _ry(yaw) @ _rz(lean)
    fr = Frame(base, R)
    bx, by, bz = base
    s = 0.027
    me = sys.modules[__name__]
    hampe = m.box(bone, "%s_hampe" % name, bx - s, by + 0.004, bz - s, bx + s, by + L, bz + s,
                  {"all": "pole_v", "-y": None, "+y": "end"}, frame=fr)
    parts = PT.fletching(me, m, bone, name, fr, (bx, by, bz), "y", L, s, fs=fs, mat=fletch)
    PT.lift_rigid(me, [hampe] + parts, 0.004)
    return fr


def wood_cross(m, bone, name, base, H=1.05, arm=0.62, yaw=0.0, tilt=(0.0, 0.0), w=0.15, d=0.12, heap=False):
    """Croix de bois plantee : montant (fil vertical), deux bras (fil horizontal) accoles, clou au croisement."""
    R = _ry(yaw) @ _rz(tilt[1]) @ _rx(tilt[0])
    fr = Frame(base, R)
    bx, by, bz = base
    ya = by + H * 0.66
    m.box(bone, "%s_montant" % name, bx - w / 2, by - 0.1, bz - d / 2, bx + w / 2, by + H, bz + d / 2,
          {"all": "wood_v", "+y": "end", "-y": None}, frame=fr)
    for s in (-1, 1):
        x0, x1 = sorted((bx + s * w / 2, bx + s * arm / 2))
        m.box(bone, "%s_bras_%d" % (name, s > 0), x0, ya, bz - d / 2, x1, ya + w, bz + d / 2,
              {"all": "wood_h", "+x": "end", "-x": "end"}, frame=fr)
    m.box(bone, "%s_clou" % name, bx - 0.025, ya + w / 2 - 0.025, bz + d / 2, bx + 0.025, ya + w / 2 + 0.025,
          bz + d / 2 + 0.03, "gold", frame=fr)
    if heap:                              # terre tassee au pied du montant
        m.box(bone, "%s_motte" % name, bx - 0.2, by - 0.03, bz - 0.17, bx + 0.21, by + 0.07, bz + 0.16,
              {"all": "earth_side", "+y": "earth_top"}, ground=False)
        m.box(bone, "%s_motte_haut" % name, bx - 0.13, by + 0.06, bz - 0.11, bx + 0.12, by + 0.13, bz + 0.1,
              {"all": "earth_side", "+y": "earth_top", "-y": None}, ground=False)
    return fr


def flames(m, name, c, rng, frames=3, r=(0.3, 0.25), h=0.8, n=6, w=(0.13, 0.24), core=(0.42, 0.3), parent=None,
           ceil=None):
    """Flammes animees en images successives : os flip_<name>_f0..f<frames-1> (5 i/s). Chaque image : un coeur
    (bloc glow blanc-jaune sur toute la base) et n langues de flamme en gradins CENTRES (coeur jaune, corps orange,
    pointe rouge ; chaque gradin plus etroit que celui du dessous : aucun surplomb, donc aucune poche fermee entre
    deux langues), la plus haute au centre ; positions et hauteurs changent d'une image a l'autre. c = centre de la
    base."""
    cx, cy, cz = c
    out = []
    for k in range(frames):
        bn = m.bone("flip_%s_f%d" % (name, k), parent)
        out.append(bn)
        ch = max(rng.uniform(0.22, 0.27), 0.07 + 0.0215 * n)
        cw, cd = core[0] * rng.uniform(0.92, 1.05), core[1] * rng.uniform(0.92, 1.05)
        m.box(bn, "glow_%s_%d_coeur" % (name, k), cx - cw / 2, cy, cz - cd / 2, cx + cw / 2, cy + ch, cz + cd / 2,
              "glow_flame", ground=False)
        used = [cy, cy + ch]

        def free(v, step=0.011):
            while any(abs(v - u) < 0.021 for u in used):
                v += step
            used.append(v)
            return v
        tongues = []
        for i in range(n):
            a = rng.uniform(0, 6.283)
            rr = 0.0 if i == 0 else rng.uniform(0.35, 1.0)
            tongues.append((cx + r[0] * rr * math.cos(a), cz + r[1] * rr * math.sin(a), rr))
        for i, (x0, z0, rr) in enumerate(tongues):
            hh = h * (1.0 - 0.5 * rr) * rng.uniform(0.75, 1.1)
            if ceil is not None:
                hh = min(hh, ceil - cy)
            ww = rng.uniform(*w) * (1.0 - 0.25 * rr)
            # le pied de la langue reste sur le coeur (aucun surplomb, donc aucune poche dessous)
            mx, mz = max(0.0, cw / 2 - ww * 0.62), max(0.0, cd / 2 - ww * 0.62)
            x0 = min(max(x0, cx - mx), cx + mx)
            z0 = min(max(z0, cz - mz), cz + mz)
            y = cy + ch - 0.025 - 0.0215 * i            # pieds a des niveaux distincts, tous dans le coeur
            used.append(y)
            # chaque langue dans son repere (tournee sur y d'un angle propre) : ses gradins se cachent entre eux,
            # aucune face laterale parallele a celles des autres langues (le resolveur ne les deforme pas)
            fr = Frame((x0, y, z0), _ry(7.0 + 29.0 * i + 13.0 * k))
            segs = (("glow_flame", ww, 0.42), ("glow_flame_o", ww * 0.7, 0.34), ("glow_flame_r", ww * 0.4, 0.24))
            for j, (mat, sw, frac) in enumerate(segs):
                seg_h = max(0.05, (hh - ch) * frac)
                ext = 0.022 if j < 2 else 0.0
                top_ = y + seg_h + ext
                if ceil is not None and top_ > ceil:
                    top_ = free(min(top_, ceil), -0.011)
                else:
                    top_ = free(top_)
                seg_h = max(0.03, top_ - y - ext)
                m.box(bn, "glow_%s_%d_%d_%d" % (name, k, i, j), x0 - sw / 2, y, z0 - sw * 0.45, x0 + sw / 2,
                      y + seg_h + ext, z0 + sw * 0.45, mat, frame=fr, ground=False)
                y += seg_h
    return out


def flicker_flame(m, bone_name, c, h=0.3, w=0.12, rng=None):
    """Petite flamme qui vacille (os flicker_, pivot a la base) : deux cubes glow empiles."""
    rng = rng or random.Random(zlib.crc32((m.name + bone_name).encode()))
    bn = m.bone(bone_name, pivot=c)
    x, y, z = c
    m.box(bn, "glow_%s_0" % bone_name, x - w / 2, y, z - w * 0.4, x + w / 2, y + h * 0.55, z + w * 0.4, "glow_flame_o",
          ground=False)
    m.box(bn, "glow_%s_1" % bone_name, x - w * 0.3 + rng.uniform(-0.01, 0.01), y + h * 0.55 - 0.01, z - w * 0.25,
          x + w * 0.3, y + h, z + w * 0.25, "glow_flame_r", ground=False)
    return bn


def embers(m, bone, name, pts, rng, s=(0.05, 0.1)):
    """Braises (cubes glow_ember dans bone, os pulse_) aux points (x, y, z) ; une braise qui en chevaucherait une
    autre est omise (jamais de faces coplanaires entre braises)."""
    rects = []
    for i, (x, y, z) in enumerate(pts):
        a = rng.uniform(*s)
        b = rng.uniform(*s)
        if any(x - a / 2 < r_[1] + 0.01 and r_[0] - 0.01 < x + a / 2 and z - b / 2 < r_[3] + 0.01 and
               r_[2] - 0.01 < z + b / 2 for r_ in rects):
            continue
        rects.append((x - a / 2, x + a / 2, z - b / 2, z + b / 2))
        y = y + 0.022 * (i % 3)
        m.box(bone, "glow_%s_%d" % (name, i), x - a / 2, y, z - b / 2, x + a / 2, y + 0.05 + 0.023 * ((i + 1) % 3),
              z + b / 2, "glow_ember", ground=False)


# ---------------------------------------------------------------- lumiere cuite (reflet chaud des lanternes)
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
    """Faux eclairage cuit : chaque face pleine (repere monde, non lumineuse, hors detail, hors os anime) que le
    feu eclaire recoit sa propre pastille dans la zone de la decoration (dans les 6 atlas) = son materiau + reflet
    orange."""
    if m.name not in ZONES:
        return 0
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.plane is not None or b.name.startswith(("glow", "cut_")) or b.anim or \
                "detail" in [x.name for x in _chain(b.bone)]:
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
            if b.frame is not None:              # boite tournee : points et normale dans le monde
                pts = np.array([b.frame.apply(q) for q in pts])
                n = b.frame.Rw() @ n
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
    glowc = np.array(mix(V["fl_o"], V["fl_y"], 0.35), float)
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
        if b.frame is not None:
            n = b.frame.Rw() @ n
            f = _light(np.array([b.frame.apply(q) for q in pts]), n, sources)[:, None] ** 0.8
        else:
            f = _light(pts, n, sources)[:, None] ** 0.8
        for c in COLORS:                       # meme reflet dans les 6 atlas (sur la couleur de chacun)
            base = A.bases[c][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 + f * np.array([0.85, 0.5, 0.2])) + glowc * (0.22 * f)
            arr = A.arrs[c]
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


# ---------------------------------------------------------------- rendu (image k des familles flip_*)
def visible(chain, frames=None):
    """Une face (chaine d'os, du plus interne) est-elle dessinee pour cette selection d'images (frames = {famille: k}
    des os flip_<famille>_f<k> ; absente = image 0) ?"""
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


def hole_spots(model, tex, all_frames=True):
    """Trous parasites (methode de forge_audit.holes) : [(vue, aire, u, v)] ; faces pleines seulement (ni cut_*,
    ni detail) ; dans chaque image des familles flip_* (all_frames) ou l'image 0."""
    out = []
    sets = frame_sets(model) if all_frames else [None]
    for frames in sets:
        for spot in _hole_spots(model, tex, frames):
            if spot not in out:
                out.append(spot)
    return out


def _hole_spots(model, tex, frames=None):
    faces = [f for f in faces_shown(model, frames) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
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


def audit(model, texs, required=(), verbose=True, max_cubes=400):
    """texs = {couleur: tableau RGBA} (les 6 atlas) ou un seul tableau. Coplanarite dans chaque image des familles
    flip_* ; alpha et faces sur texels transparents dans chaque atlas ; trous (atlas rouge, image 0 ; le canal
    alpha des 6 atlas doit etre identique)."""
    if not isinstance(texs, dict):
        texs = {COLORS[0]: texs}
    tex = np.asarray(texs.get(COLORS[0], next(iter(texs.values()))))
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
    rep["alpha"] = []
    rep["alpha_texels"] = 0
    for c, t in texs.items():
        t = np.asarray(t)
        rep["alpha"] += [(c,) + tuple(d) if isinstance(d, (tuple, list)) else (c, d) for d in DA.alpha_defects(model, t)]
        a = t[..., 3]
        rep["alpha_texels"] += int(((a != 0) & (a != 255)).sum())
        if not np.array_equal(a, tex[..., 3]):
            rep["alpha"].append((c, "canal alpha different de l'atlas rouge"))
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
            probs.append("os only_ interdit (variantes par atlas seulement): " + n)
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
    if np.any(hi - lo > 8.0):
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
        spots = hole_spots(model, A.base)
        if not spots:
            if verbose and it:
                print("  fix_holes: %d passes, %d boites grossies" % (it, len(grown)))
            return it
        faces = [f for f in faces_shown(model) if "detail" not in f["chain"] and not DA.is_cut(f["el"])]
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
            common = sorted([bx for bx in boxes if bx.plane is None and bx.cover and grown.get(id(bx), 0) < 2
                             and bx.prop is None and bx.frame is None and not bx.anim
                             and float(np.min(bx.hi - bx.lo)) >= 2.5 * P],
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
    faces = [f for f in faces_shown(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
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
        spots = hole_spots(model, A.base)
        if not spots:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        progress = False
        tried = set()
        for view, area, u, vv in spots:
            model = m.to_json(b"")
            before = _view_holes(model, A.base, view, (u, vv))
            if before == 0:
                continue
            d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            near = set()
            for f in faces_shown(model):
                if DA.is_cut(f["el"]) or "detail" in f["chain"]:
                    continue
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.04 <= u <= X.max() + 0.04 and Y.min() - 0.04 <= vv <= Y.max() + 0.04:
                    near.add(f["el"])
            props = {}
            for nm in near:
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
                    after = _view_holes(m.to_json(b""), A.base, view, (u, vv))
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
def ref_image(name):
    return Image.open(os.path.join(REFDIR, "bataille_%02d.png" % REF_NUM[name])).convert("RGB")


def board(model, name, texs, yaw=-20.0, pitch=26.0, label="", zoom=0.62, variants=False):
    """Planche <scratchpad>/out139/<nom>_cmp.png : case de reference, rendu 3/4 (atlas rouge), une rangee de vues
    (face, profil, 3/4 dos, dessus, image suivante des flammes) et, pour un objet a variantes, les 6 couleurs."""
    big = 520
    tex = texs[COLORS[0]]
    ref = ref_image(name)
    rs = big / ref.height
    ref = ref.resize((int(ref.width * rs), big), Image.LANCZOS)
    cm = cam(model, yaw, pitch, zoom=zoom)
    main = render(model, tex, int(big * 1.4), big, **cm)
    pts = np.vstack([f["corners"] for f in faces_shown(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.62
    W, H = 330, 260
    row = [("face ortho", render(model, tex, W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
           ("profil droit", render(model, tex, W, H, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
           ("3/4 dos", render(model, tex, W, H, **cam(model, 150, 22, zoom=zoom))),
           ("dessus", render(model, tex, W, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span))]
    fs = frame_sets(model)
    if len(fs) > 1:
        cm2 = cam(model, yaw, pitch, zoom=zoom * 0.9)
        for k in range(1, len(fs)):
            row.append(("flammes image %d" % k, render(model, tex, W, H, frames=fs[k], **cm2)))
    rows = [row[i:i + 4] for i in range(0, len(row), 4)]
    vrow = []
    if variants:
        for col in COLORS:
            vrow.append((col, render(model, texs[col], 250, 220, **cam(model, yaw, pitch, zoom=zoom * 0.95))))
    Wt = max(ref.width + main.width + 24, 4 * (W + 8) + 8, 6 * 258 + 8)
    Ht = big + len(rows) * (H + 24) + 50 + (240 if vrow else 0)
    sh = Image.new("RGB", (Wt, Ht), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + big + 8
    for rr in rows:
        for k, (t, im) in enumerate(rr):
            sh.paste(im, (8 + k * (W + 8), y + 16))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 24
    for k, (t, im) in enumerate(vrow):
        sh.paste(im, (8 + k * 258, y + 16))
        dr.text((12 + k * 258, y + 2), t, fill=(235, 225, 200))
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(OUT, exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light=0, required=(), sources=(), yaw=-20.0, pitch=26.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", zoom=0.62, icon_zoom=0.62, variants=False):
    """resolve + trous + lumiere cuite + 6 atlas + .bbmodel (et copie blockbench/) + descripteur(s) + icone(s) +
    audit (6 atlas) + planche. variants = True : objet a 6 couleurs (un descripteur et une icone par couleur)."""
    m.resolve_all(verbose=verbose)
    fix_holes(m)
    jiggle_holes(m)
    m.resolve_all(verbose=verbose)
    A = m.atlas
    if sources:
        bake(m, list(sources))
    png = A.save(m.name if write else None)
    model = m.to_json(png)
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name), os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
    faces = faces_shown(model)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    cols = COLORS if variants else (COLORS[0],)
    if write:
        for col in cols:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s.png" % (ATLAS, col),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if variants:
                data["variant"] = col
            nm = "%s_%s" % (m.name, col) if variants else m.name
            p = os.path.join(ASSETS, "bataille/%s.json" % nm)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arrs[col], os.path.join(ASSETS, "textures/item/%s.png" % nm),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light))
    rep = audit(model, A.arrs, required, verbose=True, max_cubes=120 if m.name in MODULAR else 400)
    board(model, m.name, A.arrs, yaw=yaw, pitch=pitch, zoom=zoom, variants=variants,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    del faces
    return model, rep


GENERATORS = ("feu_camp", "tombe_soldat", "fosse_commune", "epave_feu", "poutre_carbonisee", "bouclier",
              "epee_plantee", "casque")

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
    print("BATAILLE GROUPE D : DEFAUTS TOTAUX = %d" % total)
