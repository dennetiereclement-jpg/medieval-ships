"""Bibliotheque du GROUPE A des decorations « Champ de bataille » (1.39.0) : tentes, toiles, banniere.

    bataille_camp_abandonne, bataille_tente_dechiree, bataille_camp_soins, bataille_poste_commandement,
    bataille_banniere_bataille, bataille_toile_dechiree (element modulaire)
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_a.py all)

Copie adaptee de tools/jungle/junglelib_a.py (boites, plans, materiaux peints, resolveur, lumiere cuite, audit,
planches, icones, finish) avec les 6 COULEURS DE TISSU de tools/necro/necrolib_c.py (meme disposition d'atlas pour
toutes les variantes) :

    import batlib_a as ba
    m = ba.Model("bataille_camp_soins")          # os racine, os "detail", atlas du groupe (6 couleurs)
    m.box(m.root, "poteau", x0, y0, z0, x1, y1, z1, "bark")       # boite alignee, coordonnees en BLOCS
    f = m.frame((x, y, z), ba.rot(z=12))         # repere tourne (perche inclinee) : boites alignees dans ce repere
    m.plane_xy(bone, "toile", x0, y0, x1, y1, z, "cut_tent_out")  # PLAN : cube d'epaisseur 0, UNE face
    m.sprite(bone, "pan", c, w, h, R, "cut_swag")                 # plan tourne (pans de toile inclines)
    m.fx("fx_ember_0", (x, y, z))                # os VIDE = point d'emission de particules
    m.collide((x0, y0, z0, x1, y1, z1))
    ba.finish(m, light=11)                       # resolve + export + 6 descripteurs + 6 icones + audit x6 + planche

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Materiaux "tuile" (64 px) plaques a 16 px par bloc ; materiaux "image" etires
sur la face (option sub = sous-rectangle, flip = miroir).

COULEURS (section B du brief) : rouge, bleu, vert, beige, noir, blanc. L'atlas textures/entity/bataille_a_<couleur>.png
a la MEME disposition pour les six ; seuls les materiaux de TISSU (toiles, banniere, rubans) changent (la nappe de la
table de carte est un parchemin creme fixe ; les faces INTERIEURES des toiles -- doublures, parois et fonds vus du
dedans, _inner -- sont plafonnees en luminance, si bien que l'interieur des tentes claires reste dans l'ombre ; les
parois et fonds ont une jumelle *_out de la couleur posee 0,03 bloc a l'exterieur, meme decoupe) :
chaque peintre de tissu lit la palette F de la couleur en cours (F["base"/"light"/"dark"/"dd"] = teinte de la
couleur, F["sec*"] = toile secondaire blanc sale (beige sur « blanc »), F["x*"] = croix du camp de soins (rouge, blanche
sur « rouge »), F["e*"] = embleme d'epees croisees (or / creme, or fonce sur « beige » et « blanc »)). Les decoupes
(alpha 0) sont tirees avec la MEME graine pour les six couleurs : memes trous partout.

FLAMMES : plans croises glow_cut_* (images cut_flame / cut_flames : langues effilees, bord orange fonce, coeur jaune)
dans des os flicker_<n> pivotes au pied ; un feu a une flamme principale et deux langues isolees de hauteurs
differentes, chacune son os (chaque os flicker_<n> a sa propre phase). Les vitres de lanterne portent une langue peinte.

DECOUPES : les materiaux cut_* (toiles dechirees, banniere, herbes, plaques de sol irregulieres) ont des texels alpha
0 ; tout cube qui en porte s'appelle cut_* (prefixe automatique, regle de DA.is_cut). Les PLANS (epaisseur 0, une
seule face : le chargeur BbModel la dessine des deux cotes) portent les tissus et les herbes ; jamais deux faces
coplanaires opposees.

AUDIT (zero defaut exige, sur les SIX atlas) : paires de faces paralleles qui se recouvrent a moins de 1/64, cubes
< 1/64 (sauf plans a une face), plans a plusieurs faces, texels alpha hors {0, 255}, faces pleines (non cut_*) sur
texels transparents, trous parasites (methode de tools/forge/forge_audit.py), contrat d'animation (os fx_* vides et de
type connu, pulse_/flicker_ = cubes glow*, sway_/wave_/wavez_ non vides, noms d'os uniques), <= 400 cubes (120 pour
un element modulaire), bornes.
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
GROUP = "a"
ATLAS = "bataille_a"
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
REF_VARIANT = "rouge"            # texture embarquee dans le .bbmodel (Blockbench)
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

# case de la planche bataille.png (l'element modulaire 26 n'a pas de case : on montre celle du camp 03)
REF_NUM = {"bataille_camp_abandonne": 3, "bataille_tente_dechiree": 4, "bataille_camp_soins": 5,
           "bataille_poste_commandement": 13, "bataille_banniere_bataille": 16, "bataille_toile_dechiree": 3}
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")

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

# ---------------------------------------------------------------- les 6 couleurs de tissu (section B du brief)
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


def fabric(v):
    b, l, d, dd = (rgb(c) for c in _FAB[v])
    s = _FAB["beige" if v == "blanc" else "blanc"]
    x = _WHITE_X if v == "rouge" else _RED_X
    e = _EMB_D if v in ("beige", "blanc") else _EMB
    return dict(base=b, light=l, dark=d, dd=dd, sec=rgb(s[0]), sec_l=rgb(s[1]), sec_d=rgb(s[2]), sec_dd=rgb(s[3]),
                x=rgb(x[0]), x_l=rgb(x[1]), x_d=rgb(x[2]), e=rgb(e[0]), e_l=rgb(e[1]), e_d=rgb(e[2]), eh=rgb(e[3]),
                eh_d=rgb(e[4]))


F = fabric(REF_VARIANT)       # palette de tissu en cours (changee par Atlas pour chaque couleur)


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


# (nom: largeur, hauteur, peintre) ; largeur 64 = tuile au monde, sinon image etiree ; cut_* = alpha 0 / 255
MATERIALS = {
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "bark": (64, 64, p_bark), "stone": (64, 64, p_stone),
    "dirt": (64, 64, p_dirt), "moss": (64, 64, p_moss), "iron": (64, 64, p_iron), "rope_h": (64, 64, p_rope_h),
    "rope_v": (64, 64, p_rope_v), "fabric": (64, 64, p_fabric), "linen": (64, 64, p_linen), "ash": (64, 64, p_ash),
    "char": (64, 64, p_char), "wool": (64, 64, p_wool), "gold": (64, 64, p_gold), "brass": (64, 64, p_brass),
    # tissus decoupes (6 couleurs)
    "cut_tent_out": (48, 32, p_cut_tent_out), "cut_tent_in": (48, 32, p_cut_tent_in),
    "cut_marks": (48, 32, p_cut_marks), "cut_marks_in": (48, 32, p_cut_marks_in),
    "cut_cross_roof": (48, 32, p_cut_cross_roof), "cut_canopy": (48, 28, p_cut_canopy),
    "cut_wall": (40, 32, p_cut_wall), "cut_sec_wall": (40, 32, p_cut_sec_wall), "cut_strips": (40, 32, p_cut_strips),
    "cut_toile": (40, 34, p_cut_toile),
    "cut_swag": (48, 24, p_cut_swag), "cut_sec_swag": (48, 24, p_cut_sec_swag), "cut_tent_back": (32, 24, p_cut_tent_back),
    "cut_banner": (20, 34, p_cut_banner), "cut_banner_marks": (14, 30, p_cut_banner_marks),
    "cut_banner_cross": (12, 20, p_cut_banner_cross), "cut_nappe": (16, 12, p_cut_nappe),
    "cut_wall_out": (40, 32, p_cut_wall_out), "cut_tent_back_out": (32, 24, p_cut_tent_back_out),
    "cut_peak": (32, 26, p_cut_peak), "cut_cross_peak": (32, 26, p_cut_cross_peak),
    # flammes (cut-out, cubes glow_cut_*)
    "cut_flame": (8, 14, p_cut_flame), "cut_flames": (20, 24, p_cut_flames),
    # decoupes neutres
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["dirt"]])),
    "cut_patch_dirt": (32, 32, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["ash_d"]])),
    "cut_patch_ash": (32, 32, p_cut_patch(V["ash"], V["ash_l"], V["ash_d"], [V["char"], V["char_l"]])),
    "cut_flags": (32, 32, p_cut_flags),
    "cut_grass": (16, 12, p_cut_grass), "cut_fletch": (4, 6, p_cut_fletch),
    # images
    "end": (16, 16, p_end), "block": (16, 16, p_block), "map": (24, 16, p_map), "paper": (8, 10, p_paper),
    "steel": (3, 16, p_steel), "wax": (4, 8, p_wax),
    "glow_lantern": (10, 14, p_glow_lantern), "glow_flame": (4, 8, p_glow_flame), "glow_ember": (8, 8, p_glow_ember),
}
MATERIALS.update(PT.MATERIALS)       # pointes 1.40.1 (a la fin : disposition des materiaux existants inchangee)
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 384          # materiaux en y < 384 ; dessous, zones de lumiere cuite des decorations eclairees
ZONES = {"bataille_camp_abandonne": (0, 384), "bataille_camp_soins": (256, 384),
         "bataille_poste_commandement": (0, 448), "bataille_tente_dechiree": (256, 448)}
ZONE_W, ZONE_H = 256, 64


class Atlas:
    """Atlas du groupe (512 x 512) en 6 couleurs de MEME disposition : arr[couleur]. Chaque materiau est peint avec
    la meme graine pour les six (seule la palette de tissu F change). save(owner) repeint les materiaux et la zone de
    lumiere cuite de owner, et garde les zones des autres decorations telles qu'elles sont dans les fichiers ecrits."""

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
            raise ValueError("materiaux trop nombreux pour BASE_ROWS")
        self.arr = {}
        for v in VARIANTS:
            F = fabric(v)
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = V["dirt_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 3900 + i * 41))
            self.arr[v] = a
        F = fabric(REF_VARIANT)
        self.base = {v: a.copy() for v, a in self.arr.items()}

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy = ZONES[owner]
            for v in VARIANTS:
                self.arr[v][zy:zy + ZONE_H, zx:zx + ZONE_W] = self.base[v][zy:zy + ZONE_H, zx:zx + ZONE_W]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))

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
    m.box(fl, "glow_vitre_%s" % name, x - w / 2 + P * 0.5, y1 - P * 0.5, z - w / 2 + P * 0.5, x + w / 2 - P * 0.5,
          y2 + P * 0.5, z + w / 2 - P * 0.5, "glow_lantern")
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
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.frame is not None or b.plane is not None or b.name.startswith(("glow", "cut_")) or \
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
    glowc = np.array(mix(V["g"], V["gl"], 0.35), float)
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
        for v in VARIANTS:
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 - 0.35 * f) + glowc * (0.7 * f)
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

def quads(model, hide_detail=False):
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in DA.faces_of(model)
            if not (hide_detail and "detail" in f["chain"])]


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30)):
    return DL.render(quads(model), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-20.0, pitch=26.0, dist=None, fov=26.0, cy=None, zoom=0.86):
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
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


def audit(model, tex, required=(), verbose=True, max_cubes=400):
    tex = np.asarray(tex)
    rep = {}
    faces = DA.faces_of(model)
    prs = DA.parallel_pairs(faces)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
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
        if n.startswith(("sway_", "wave_", "wavez_", "bob_", "float_", "spin_")) and not rec:
            probs.append("os anime vide: " + n)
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


def audit_all(model, texs, required=(), verbose=True, max_cubes=400):
    """Audit complet sur CHACUN des 6 atlas (texs = {couleur: tableau RGBA}) + controle que les six atlas ont la
    meme couche alpha (memes decoupes) et ne different que par les tissus. rep["defects"] = somme des six."""
    rep = {"per": {}}
    total = 0
    for v in VARIANTS:
        r = audit(model, texs[v], required, verbose=False, max_cubes=max_cubes)
        rep["per"][v] = r
        total += r["defects"]
        if verbose:
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d plans_invalides=%d "
                  "contrat=%d -> %d" % (model["name"], v, len(r["coplanar"]), len(r["alpha"]), r["alpha_texels"],
                                        len(r["holes"]), len(r["thin"]), len(r["planes"]), len(r["contract"]),
                                        r["defects"]))
            if r["defects"]:
                audit(model, texs[v], required, verbose=True, max_cubes=max_cubes)
    a0 = texs[VARIANTS[0]][..., 3]
    diff_alpha = [v for v in VARIANTS[1:] if not np.array_equal(texs[v][..., 3], a0)]
    if diff_alpha:
        print("  AUDIT: couche alpha differente pour %s" % diff_alpha)
    total += len(diff_alpha)
    r0 = rep["per"][VARIANTS[0]]
    rep.update(cubes=r0["cubes"], anim=r0["anim"], fx=r0["fx"], bounds=r0["bounds"], contract=r0["contract"],
               defects=total)
    if verbose:
        print("  AUDIT %s: cubes=%d anim=%s fx=%s" % (model["name"], rep["cubes"], rep["anim"], rep["fx"]))
        print("  AUDIT %s (6 atlas) DEFAUTS = %d" % (model["name"], total))
    return rep


# ---------------------------------------------------------------- planche de comparaison (6 couleurs)
def ref_image(name):
    return Image.open(os.path.join(REFDIR, "bataille_%02d.png" % REF_NUM[name])).convert("RGB")


def board(model, name, texs, main_variant=REF_VARIANT, yaw=-20.0, pitch=26.0, label="", zoom=0.62):
    """Case de reference a cote du rendu 3/4 (couleur main_variant), puis les 6 couleurs en 3/4, puis face / profil /
    dos / dessus. Ecrit <scratchpad>/out139/<name>_cmp.png."""
    big = 470
    ref = ref_image(name)
    rs = big / ref.height
    ref = ref.resize((int(ref.width * rs), big), Image.LANCZOS)
    cm = cam(model, yaw, pitch, zoom=zoom)
    main = render(model, texs[main_variant], int(big * 1.45), big, **cm)
    Ws, Hs = 300, 230
    cols = [(v, render(model, texs[v], Ws, Hs, **cm)) for v in VARIANTS]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.62
    tv = texs[main_variant]
    row = [("face ortho", render(model, tv, Ws, Hs, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
           ("profil droit", render(model, tv, Ws, Hs, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
           ("3/4 gauche", render(model, tv, Ws, Hs, **cam(model, 35, 22, zoom=zoom))),
           ("3/4 dos", render(model, tv, Ws, Hs, **cam(model, 160, 22, zoom=zoom))),
           ("dessus", render(model, tv, Ws, Hs, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span)),
           ("nuit (rouge)", Image.fromarray((np.asarray(render(model, texs[REF_VARIANT], Ws, Hs, **cm)).astype(float)
                                              * 0.45).astype(np.uint8)))]
    Wt = max(ref.width + main.width + 24, 6 * (Ws + 6) + 8)
    sh = Image.new("RGB", (Wt, big + 2 * (Hs + 24) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s  (rendu : %s)" % (name, label, main_variant), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + big + 6
    for k, (t, im) in enumerate(cols):
        sh.paste(im, (8 + k * (Ws + 6), y + 14))
        dr.text((12 + k * (Ws + 6), y + 1), t, fill=(235, 225, 200))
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
def finish(m, light=0, required=(), sources=(), yaw=-20.0, pitch=26.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", zoom=0.62, icon_zoom=0.62, max_cubes=400, main_variant=REF_VARIANT):
    """resolve + trous + lumiere cuite + export (.bbmodel x2) + 6 descripteurs + 6 icones + audit des 6 atlas +
    planche."""
    m.resolve_all(verbose=verbose)
    fix_holes(m)
    jiggle_holes(m)
    m.resolve_all(verbose=verbose)
    A = m.atlas
    if sources:
        bake(m, list(sources))
    pngs = A.save(m.name if write else None)
    model = m.to_json(pngs[REF_VARIANT])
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
    if write:
        for v in VARIANTS:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s.png" % (ATLAS, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP,
                    "variant": v}
            p = os.path.join(ASSETS, "bataille/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light))
    rep = audit_all(model, A.arr, required, verbose=True, max_cubes=max_cubes)
    board(model, m.name, A.arr, main_variant=main_variant, yaw=yaw, pitch=pitch, zoom=zoom,
          label=label or ("audit (6 atlas) : %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


GENERATORS = ("camp_abandonne", "tente_dechiree", "camp_soins", "poste_commandement", "banniere_bataille",
              "toile_dechiree")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    res = []
    for w in which:
        mod = importlib.import_module("generate_bataille_" + w)
        _model, rep = mod.main()
        total += rep["defects"]
        res.append((w, rep["cubes"], rep["defects"]))
    for w, c, d in res:
        print("  %-20s %3d cubes  %d defaut(s)" % (w, c, d))
    print("BATAILLE GROUPE A : DEFAUTS TOTAUX = %d" % total)
