"""Bibliotheque du GROUPE N des tentes de guerre FONCTIONNELLES (1.41.0) : tente MEDICALE et tente des SOLDATS.

    bataille_tente_medicale_<etat>, bataille_tente_soldats_<etat> (etat : intacte, endommagee, detruite)
    (generateurs tools/bataille/generate_bataille_tente_medicale.py et generate_bataille_tente_soldats.py ;
    tout le groupe : python3 tools/bataille/batlib_n.py all)

Copie adaptee de tools/bataille/batlib_i.py (grandes tentes de la serie 2 : boites, plans, materiaux peints,
resolveur, lumiere cuite, audit, planches, icones, toits coniques a fuseaux, lambrequins, rideaux, lanternes, lances
a fers aceres, boucliers, coffres, tonneaux...). Ce qui change :

ATLAS 1024 x 1024 en 13 VARIANTES : les 6 couleurs fixes (rouge, bleu, vert, beige, noir, blanc ; atlas
textures/entity/bataille_n_<couleur>.png) et les 7 emplacements de faction, qui partagent l'atlas en NIVEAUX DE GRIS
textures/entity/bataille_n_faction.png + le MASQUE textures/entity/bataille_n_masque.png (meme taille) :
    rouge pur (255,0,0)   = couleur PRINCIPALE de la faction   (teinte = couleur x gris / 255)
    vert pur (0,255,0)    = couleur SECONDAIRE                 (idem)
    bleu pur (0,0,255)    = GALON / or                         (idem)
    jaune pur (255,255,0) = EMPLACEMENT DE BLASON : rectangles listes dans le descripteur (faction.emblems, px
                            d'atlas [u0, v0, u1, v1]) ; le blason 32 x 32 y est etire ; sous ses pixels transparents :
                            le champ (gris x couleur principale)
    magenta (255,0,255)   = CROIX MEDICALE posee sur un champ de la couleur principale : rouge (texel de l'atlas)
                            par defaut, BLANCHE si la couleur principale de la faction est rouge (sinon rouge sur
                            rouge) ; un client qui ne connait pas le magenta la laisse telle quelle (rouge, liseree
                            de blanc : toujours lisible)
    noir                  = texel tel quel (bois, fer, cordes, lin blanc de la tente medicale, croix rouges posees
                            sur le lin blanc : elles restent rouges partout)
Le masque est calcule, pas dessine : chaque materiau est repeint trois fois avec la palette grise legerement
perturbee sur une seule famille de couleurs (principale / secondaire / galon) ; les texels qui bougent prennent
l'etiquette de la famille qui les influence le plus ; blason et croix sont marques par leurs peintres. Dans l'atlas
gris, les texels teintes sont ramenes a leur luminance (gris pur). Gris de reference du tissu : 212 (clair 250,
sombre 138, tres sombre 78). Les planches et les icones des factions utilisent les palettes et blasons GENERIQUES de
la section E du brief (compose_faction, meme recette que celle decrite ci-dessus).

CROIX MEDICALE : rouge sur toute toile de LIN BLANC (toit, pignons, caisses : toutes les variantes) ; sur les champs
de la couleur principale (brassards, bannieres a croix) : rouge, BLANCHE sur « rouge » (atlas fixe) et sur toute
faction dont la couleur principale est rouge (masque magenta, voir plus haut).

DESCRIPTEURS (13 par etat, 39 par type) : champs habituels + "seats" [{pos, yaw}] (centre du dessus de l'assise),
"beds" [{pos, yaw}] (centre du dessus du matelas ; yaw = direction PIEDS -> TETE, convention Minecraft : 0 = +z,
90 = -x, 180 = -z, 270 = +x), "npc" [{pos, yaw, role}] (pieds du PNJ au sol, regard), "faction" {mask, emblems,
tint, cross}. Les variantes faction1..7 pointent sur textures/entity/bataille_n_faction.png avec "variant".

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face.

AUDIT (zero defaut exige, sur les SEPT atlas : 6 couleurs + gris de faction) : coplanaires, cubes < 1/64, plans a une
face, alpha 0/255, faces pleines sur texels transparents, trous parasites, contrat d'animation ; <= 900 cubes.
VERIFICATION DE CIRCULATION (walk_report) : simulation de marche sur les boites de collision (joueur 0.6 x 1.8,
marche, marches de 0.5) depuis l'exterieur + hauteur libre sous la toile (rayons verticaux sur les faces du modele) :
allees, entree, abords de chaque lit / siege / point PNJ ; planche <scratchpad>/out141/<nom>_marche.png.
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

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "out141")
GROUP = "n"
ATLAS = "bataille_n"
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
REF_VARIANT = "rouge"            # texture embarquee dans le .bbmodel (Blockbench)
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

# factions (section E du brief 141) : principale / secondaire / galon, blason provisoire
GREY = "faction"
FACTIONS = {
    "faction1": ("8b1a1a", "e8d9a8", "d4a017", "croix"),
    "faction2": ("1d3b6e", "c9ced6", "c0c0c0", "chevron"),
    "faction3": ("2f5d2a", "e0d7b5", "b8860b", "etoile"),
    "faction4": ("4a2a5e", "d8c8e0", "d4a017", "tour"),
    "faction5": ("6b4a1e", "e9d8a6", "8b0000", "soleil"),
    "faction6": ("0f4c5c", "e6e1cf", "d4a017", "vague"),
    "faction7": ("2b2b2b", "b33a3a", "d4a017", "couronne"),
}
FACTION_KEYS = tuple(FACTIONS)
ALL_VARIANTS = VARIANTS + FACTION_KEYS
LBL_NONE, LBL_MAIN, LBL_SEC, LBL_TRIM, LBL_EMB, LBL_CROSS = range(6)
MASK_RGB = {LBL_NONE: (0, 0, 0), LBL_MAIN: (255, 0, 0), LBL_SEC: (0, 255, 0), LBL_TRIM: (0, 0, 255),
            LBL_EMB: (255, 255, 0), LBL_CROSS: (255, 0, 255)}
MASK_PATH = "textures/entity/%s_masque.png" % ATLAS
MAX_SIZE = 14.0                # etendue maximale (blocs) controlee par l'audit
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke", "spark")
ANIM = ("float_", "spin_", "pulse_", "sway_", "wave_", "wavez_", "flicker_", "bob_", "flip_")

# ---------------------------------------------------------------- palette neutre (relevee sur siege.png : bois dore)
_PAL = dict(
    wood="96683a", wood_l="c08a50", wood_d="54381c", wood_g="7a6a52", wood_h="dcac6a", wood_dd="3a2410",
    crate="8a5e30", crate_l="b4824a", crate_d="4a3016",
    bark="b07c42", bark_l="d8a862", bark_d="6a4420",
    moss="7e9c34", moss_l="aac24e", moss_d="465e1c", moss_h="d2dc6a",
    stone="7c7a76", stone_l="a6a39c", stone_d="4c4a46", mortar="34322e",
    dirt="5a4230", dirt_l="7a5c40", dirt_d="33251a",
    iron="5c5852", iron_l="8e8880", iron_d="302c28", iron_h="b4aea4", rust="8a5226", rust_l="b06a30",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    linen="d8d2c2", linen_l="f0ece2", linen_d="a49c8a", blood="7e1812", blood_l="a8261c",
    steel="aeb2b6", steel_l="e2e6e8", steel_d="62666a", steel_h="f2f4f4", steel_dd="3a3c40",
    gl="ffe08a", g="ffb43c", gd="d0741a", gw="fff6d0",
    paper="e2d4b0", paper_d="b09a70", ink="5a3e22", map_g="8a9a5a", map_b="6a7e8e",
    gold="d8a83a", gold_l="f4d070", gold_d="8a5c18", brass="b8782c", brass_l="dca050", brass_d="6e4416",
    leather="6a3e22", leather_l="8e5a34", leather_d="3a200e",
    canvas="d6ccb2", canvas_l="ece4cc", canvas_d="a69a7c", canvas_dd="6e6450",
    mx="b0241c", mx_l="d4432e", mx_d="6e130e", mx_w="f2ede0",
    glass="c8dcd8", glass_l="eef8f4", glass_d="7e9a96", potion="c0283a", potion_l="f05a64", potion_d="76101e",
    herb="6e8a3a", herb_l="98b04e", herb_d="3e521c", straw="c8a450", straw_l="e6c66e", straw_d="8a6c2c",
    wool="8a8478", wool_l="aaa496", wool_d="5a554c",
)
V = {k: rgb(c) for k, c in _PAL.items()}

# ---------------------------------------------------------------- les 6 couleurs de tissu (section B du brief 139)
_FAB = {
    #        base      light     dark      tres sombre
    "rouge": ("7a1c1c", "a8322a", "4c1010", "2c0808"),
    "bleu": ("22345e", "3c548a", "141f3a", "0a1122"),
    "vert": ("4b5a2c", "6c7e42", "2e3818", "1a200c"),
    "beige": ("b9a37b", "d8c69e", "86724e", "56462c"),
    "noir": ("232020", "443d3a", "141212", "0a0909"),
    "blanc": ("d2c9b2", "ede6d4", "a0957c", "6a6250"),
}
_EMB = ("e6dcc2", "f8f0dc", "a89c80", "d8a83a", "8a5c18")       # lames creme, garde or
_EMB_D = ("7a5a1a", "9a7428", "4a3410", "5a3e0c", "3a2606")     # or fonce (beige, blanc)


_GREY_FAB = ("d4d4d4", "fafafa", "8a8a8a", "4e4e4e")       # tissu de reference de l'atlas de faction (gris)
_BUMP = {"main": ("base", "light", "dark", "dd"), "sec": ("sec", "sec_l", "sec_d", "sec_dd"),
         "trim": ("g", "g_l", "g_d", "e", "e_l", "e_d", "eh", "eh_d")}
_BUMP_CH = {"main": 0, "sec": 1, "trim": 2}


def fabric(v, bump=None):
    """Palette de tissu de la couleur v : base / light / dark / dd = couleur principale ; sec* = secondaire (blanc
    sale ; BEIGE sur « blanc ») ; e* = embleme (or / creme, or fonce sur « beige » et « blanc ») ; g* = galon dore
    (or fonce sur « beige » et « blanc ») ; x* = croix medicale posee sur un champ de la couleur principale (rouge ;
    BLANCHE sur « rouge »). v = GREY : palette en niveaux de gris de l'atlas de faction (grey=True) ; bump = famille
    (main / sec / trim) assombrie sur un canal (passes de calcul du masque)."""
    if v == GREY:
        b, l, d, dd = (rgb(c) for c in _GREY_FAB)
        f = dict(base=b, light=l, dark=d, dd=dd, sec=b, sec_l=l, sec_d=rgb("969696"), sec_dd=rgb("5e5e5e"),
                 e=b, e_l=l, e_d=d, eh=b, eh_d=d, g=b, g_l=l, g_d=d, grey=True)
    else:
        b, l, d, dd = (rgb(c) for c in _FAB[v])
        s = _FAB["beige" if v == "blanc" else "blanc"]
        e = _EMB_D if v in ("beige", "blanc") else _EMB
        gold = ("8a6418", "b08a2a", "5a3e0c") if v in ("beige", "blanc") else ("d8a83a", "f4d070", "8a5c18")
        f = dict(base=b, light=l, dark=d, dd=dd, sec=rgb(s[0]), sec_l=rgb(s[1]), sec_d=rgb(s[2]), sec_dd=rgb(s[3]),
                 e=rgb(e[0]), e_l=rgb(e[1]), e_d=rgb(e[2]), eh=rgb(e[3]), eh_d=rgb(e[4]),
                 g=rgb(gold[0]), g_l=rgb(gold[1]), g_d=rgb(gold[2]), grey=False)
    if v == "rouge":
        f.update(x=V["mx_w"], x_l=rgb("fffcf2"), x_d=V["canvas_d"], xf=V["mx_d"])
    else:
        f.update(x=V["mx"], x_l=V["mx_l"], x_d=V["mx_d"], xf=V["mx_w"])
    if bump:
        ch = _BUMP_CH[bump]
        for k in _BUMP[bump]:
            c = list(f[k])
            c[ch] = max(0, c[ch] - 48)
            f[k] = tuple(c)
    return f


# marques forcees du masque (passe grise seulement) et emplacements de blason
_MARK = {"lab": None}
EMBLEMS = []


def mark(p, i, j, lab):
    """Etiquette forcee du masque pour le texel (i, j) du peintre p (passe grise seulement)."""
    i, j = int(i), int(j)
    if _MARK["lab"] is not None and 0 <= i < p.w and 0 <= j < p.h:
        _MARK["lab"][p.v0 + j, p.u0 + i] = lab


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






def p_cut_wall(p):
    """Paroi pendante de la couleur, dans l'ombre (fond des tentes, vue de l'interieur) : lanieres, trous."""
    _ragged_cloth(p, _inner(F["dd"], 34), _inner(F["dark"], 42), _inner(F["dd"], 22), holes=3, teeth=(1, 10),
                  strips=True, seed=5151)


def p_cut_wall_out(p):
    """La meme paroi vue de DEHORS (meme decoupe, posee 0,03 bloc a l'exterieur) : toile de la couleur."""
    _ragged_cloth(p, mix(F["base"], F["dark"], 0.25), F["base"], F["dark"], holes=3, teeth=(1, 10), strips=True,
                  seed=5151)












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
    _swords_clean(p, 3, 3)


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






# ---------------------------------------------------------------- toiles rayees du groupe I (6 couleurs)
def _stripe(kind):
    """(base, clair, sombre) d'une bande : a = couleur de la faction, b = blanc sale (beige sur « blanc ») ; ia / ib =
    les memes vues de l'INTERIEUR (dans l'ombre)."""
    if kind == "a":
        return F["base"], F["light"], F["dark"]
    if kind == "b":
        return F["sec"], F["sec_l"], F["sec_d"]
    if kind == "ia":
        return _inner_t(F["dark"], 40), _inner_t(F["base"], 50), _inner_t(F["dd"], 26)
    return _inner_t(F["sec_d"], 44), _inner_t(F["sec"], 54), _inner_t(F["sec_dd"], 30)


def p_cut_cone(kind, ratio, margin, seed):
    """Fuseau de toit conique (trapeze isocele, triangle si ratio ~ 0) : decoupe trapezoidale avec une marge de
    recouvrement de margin (fraction de la largeur) de chaque cote ; couture sombre au bord geometrique, pli clair au
    milieu, plis rayonnants, salissures en bas. Meme decoupe pour a / b / ia / ib (meme ratio)."""
    def paint(p):
        base, light, dark = _stripe(kind)
        rng = random.Random(seed)
        w, h = p.w, p.h
        p.clear_all(dark)
        creases = [rng.uniform(-0.35, 0.35) for _ in range(2)]
        for j in range(h):
            v = (j + 0.5) / h
            wg = (ratio + (1 - ratio) * v) * (1 - 2 * margin) * w
            lim = wg / 2 + margin * w
            for i in range(w):
                x = i + 0.5 - w / 2
                if abs(x) > lim + 0.01:
                    continue
                q = abs(x) / max(wg / 2, 0.5)
                c = mix(light, base, min(1.0, q * 1.1))
                if q > 0.8:
                    c = mix(c, dark, 0.35)
                for cr in creases:
                    if abs(x - cr * wg) < 0.6 and v > 0.25:
                        c = mix(c, dark, 0.22)
                if abs(abs(x) - wg / 2) < 0.75:
                    c = mix(dark, base, 0.25)          # couture
                if v > 0.86:
                    c = mix(c, V["dirt"], 0.18 + 0.4 * (v - 0.86))
                p.put(i, j, p.jit(c, 3))
        for _ in range(int(w * h / 45)):
            i, j = rng.randrange(w), rng.randrange(h)
            if p.alpha(i, j):
                p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.3), 4))
    return paint


def p_cut_val(kind, gold=False, sag=0, seed=7001):
    """Lambrequin festonne et dechire (bord pendant d'un toit) : bandeau haut (ourlet dore si gold), languettes
    arrondies de 4-6 px aux bouts effiloches, quelques lambeaux plus longs et entailles (alpha 0) ; sag = haut en arc
    (feston affaisse entre deux poteaux)."""
    def paint(p):
        base, light, dark = _stripe(kind)
        rng = random.Random(seed)
        w, h = p.w, p.h
        p.clear_all(dark)
        band = max(3, h // 3)
        tongues = []
        i = 0
        while i < w:
            tw = rng.choice((4, 5, 5, 6))
            L = h - rng.choice((0, 1, 2, 2, 3))
            if rng.random() < 0.18:
                L = band + rng.randint(1, 3)
            tongues.append((i, min(w, i + tw), L))
            i += tw
        top = [int(round(sag * (1 - (2.0 * (i + 0.5) / w - 1) ** 2))) for i in range(w)]
        for (i0, i1, L) in tongues:
            cx = (i0 + i1) / 2.0
            r = (i1 - i0) / 2.0
            for i in range(i0, i1):
                dx = abs(i + 0.5 - cx) / r
                bottom = L - int(round(r * (1 - math.sqrt(max(0.0, 1 - dx * dx))) * 0.9))
                if rng.random() < 0.12:
                    bottom -= rng.randint(1, 2)
                for j in range(top[i], max(top[i] + 1, bottom)):
                    f = math.sin(i * 0.7 + 0.4) * 0.5 + 0.5
                    c = mix(base, light, 0.4 * f)
                    if j >= bottom - 1:
                        c = mix(c, dark, 0.5)
                    elif i == i0 and j > band:
                        c = mix(c, dark, 0.3)
                    p.put(i, j, p.jit(c, 4))
        for i in range(w):
            if p.alpha(i, top[i]):
                p.put(i, top[i], mix(base, dark, 0.45))
            if gold:
                for j, c in ((top[i] + 1, F["g_l"]), (top[i] + 2, F["g"]), (top[i] + 3, F["g_d"])):
                    if p.alpha(i, j):
                        p.put(i, j, p.jit(c, 3))
                if i % 6 == 3 and p.alpha(i, top[i] + 2):
                    p.put(i, top[i] + 2, F["g_l"])
            elif p.alpha(i, band):
                p.put(i, band, mix(base, dark, 0.35))          # couture du bandeau
        for _ in range(int(w * h / 50)):
            i, j = rng.randrange(w), rng.randrange(h)
            if p.alpha(i, j):
                p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.3), 4))
    return paint


def p_cut_swall(inner, seed=7101, bw=8):
    """Paroi de tente a bandes verticales alternees (faction / blanc sale) : bas effiloche, deux trous ourles ;
    inner = vue de l'interieur (dans l'ombre), meme decoupe."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        p.clear_all(V["dirt_d"])
        length = []
        i = 0
        while i < w:
            cw = rng.randint(1, 3)
            L = h - rng.randint(0, 4)
            for _d in range(cw):
                length.append(L)
            i += cw
        for i in range(w):
            kind = ("ia" if inner else "a") if (i // bw) % 2 == 0 else ("ib" if inner else "b")
            base, light, dark = _stripe(kind)
            f = math.sin(i * 0.8) * 0.5 + 0.5
            for j in range(length[i]):
                c = mix(base, light, 0.35 * f)
                if i % bw == 0:
                    c = mix(c, dark, 0.45)                   # couture entre bandes
                if j >= length[i] - 2:
                    c = mix(c, dark, 0.45)
                if j > h * 0.8:
                    c = mix(c, V["dirt"], 0.25)
                p.put(i, j, p.jit(c, 4))
        for ci, cj in ((int(w * 0.3), int(h * 0.62)), (int(w * 0.78), int(h * 0.35))):
            for j in range(cj - 2, cj + 3):
                for i in range(ci - 2, ci + 3):
                    d = ((i - ci) / 1.6) ** 2 + ((j - cj) / 1.3) ** 2
                    if d <= 1.0:
                        p.clear(i, j)
                    elif d <= 2.0 and p.alpha(i, j):
                        p.put(i, j, mix(p.get(i, j), (20, 14, 10), 0.5))
    return paint


def p_cut_wing(inner, seed=7151, bw=10):
    """Pan de toit plat (aile du grand camp) : bandes alternees faction / blanc sale le long de u (perpendiculaires a
    la pente), coutures sombres, plis, deux petits trous ; inner = dessous dans l'ombre, meme decoupe."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        for i in range(w):
            kind = ("ia" if inner else "a") if (i // bw) % 2 == 0 else ("ib" if inner else "b")
            base, light, dark = _stripe(kind)
            for j in range(h):
                f = math.sin(j * 0.9 + i * 0.05) * 0.5 + 0.5
                c = mix(base, light, 0.3 * f)
                if i % bw == 0:
                    c = mix(c, dark, 0.45)
                if j in (0, h - 1):
                    c = mix(c, dark, 0.3)
                p.put(i, j, p.jit(c, 4))
        for _ in range(int(w * h / 40)):
            i, j = rng.randrange(w), rng.randrange(h)
            p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.3), 4))
        for ci, cj in ((int(w * 0.27), h // 2), (int(w * 0.71), h // 3)):
            for j in range(cj - 2, cj + 3):
                for i in range(ci - 2, ci + 3):
                    d = ((i - ci) / 1.4) ** 2 + ((j - cj) / 1.1) ** 2
                    if d <= 1.0:
                        p.clear(i, j)
                    elif d <= 2.0 and p.alpha(i, j):
                        p.put(i, j, mix(p.get(i, j), (20, 14, 10), 0.5))
    return paint


def p_cut_curtain(p):
    """Rideau d'entree retrousse (bandes alternees faction / blanc sale) : bord gauche droit (cote du poteau), bord
    droit qui se resserre jusqu'a l'embrasse doree (60 % de la hauteur) puis s'evase ; plis qui convergent vers
    l'embrasse ; bas effiloche."""
    w, h = p.w, p.h
    rng = random.Random(7201)
    p.clear_all(F["dd"])
    tie = int(h * 0.6)
    for j in range(h):
        if j < tie:
            t = j / tie
            right = w - (w - w * 0.32) * (t ** 1.4)
        else:
            t = (j - tie) / max(1, h - tie)
            right = w * 0.32 + w * 0.3 * t ** 0.8
        bottom_cut = j >= h - 1 - (rng.random() < 0.4)
        for i in range(w):
            if i + 0.5 > right or bottom_cut:
                continue
            xs = i * (1.0 if j >= tie else (w / max(right, 1.0)))
            kind = "a" if (int(xs) // 5) % 2 == 0 else "b"
            base, light, dark = _stripe(kind)
            f = math.sin(xs * 1.3 + j * 0.05) * 0.5 + 0.5
            c = mix(base, light, 0.35 * f)
            if right - i < 1.5:
                c = mix(c, dark, 0.45)
            if abs(j - tie) <= 1:
                c = F["g"] if j == tie else F["g_d"]
            p.put(i, j, p.jit(c, 4))


def p_cut_canvas(kind, seed=7301):
    """Toile de l'arsenal (blanc sale, beige sur « blanc ») pour les versants : v = la pente (haut = faitiere, bas =
    avant-toit), coutures et rayures etroites de la couleur de la faction le long de la pente, plis, bande de la couleur
    pres de l'ourlet du bas, deux petits trous ; kind = "out" / "in" (dessous dans l'ombre, meme decoupe)."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        if kind == "out":
            b, l, d = F["sec"], F["sec_l"], F["sec_d"]
            fb, fl, fd_ = F["base"], F["light"], F["dark"]
        else:
            b, l, d = _stripe("ib")
            fb, fl, fd_ = _stripe("ia")
        for j in range(h):
            for i in range(w):
                f = math.sin(i * 0.45 + 0.6 * math.sin(j * 0.3)) * 0.5 + 0.5
                c = mix(b, l, 0.4 * f)
                if f < 0.15:
                    c = mix(b, d, 0.3)
                if i % 16 == 0:
                    c = mix(c, d, 0.35)
                if 6 <= i % 16 <= 10:
                    c = mix(fb, fl, 0.3 * f) if i % 16 not in (6, 10) else mix(fb, fd_, 0.35)
                if h - 6 <= j < h - 3:
                    c = mix(fb, fl, 0.3 * f)
                if j in (h - 7, h - 3):
                    c = mix(c, d, 0.35)
                if j >= h - 2:
                    c = mix(b, d, 0.3)
                p.put(i, j, p.jit(c, 3))
        for _ in range(int(w * h / 50)):
            i, j = rng.randrange(w), rng.randrange(h - 7)
            p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.25), 4))
        for ci, cj in ((int(w * 0.3), int(h * 0.3)), (int(w * 0.74), int(h * 0.62))):
            for j in range(cj - 2, cj + 3):
                for i in range(ci - 2, ci + 3):
                    dd = ((i - ci) / 1.4) ** 2 + ((j - cj) / 1.1) ** 2
                    if dd <= 1.0:
                        p.clear(i, j)
                    elif dd <= 2.0 and p.alpha(i, j):
                        p.put(i, j, mix(p.get(i, j), (20, 14, 10), 0.5))
    return paint


def p_cut_pennant(p):
    """Fanion de mat (couleur de la faction) : guindant renforce a gauche, pastille doree, battant fendu en queue
    d'aronde a bords dechiquetes, ondulation peinte (bandes claires / sombres)."""
    w, h = p.w, p.h
    rng = random.Random(7401)
    p.clear_all(F["dd"])
    for i in range(w):
        t = i / (w - 1)
        notch = max(0.0, (t - 0.62) / 0.38) * h * 0.42
        y0 = int(round(0.5 * math.sin(t * 5.5) + t * 0.8))
        y1 = h - int(round(t * 1.6)) + int(round(0.5 * math.sin(t * 5.5)))
        for j in range(max(0, y0), min(h, y1)):
            if abs(j + 0.5 - h / 2) < notch / 2:
                continue
            if t > 0.55 and rng.random() < 0.08:
                continue
            f = math.sin(t * 9.0) * 0.5 + 0.5
            c = mix(F["dark"], F["light"], 0.25 + 0.55 * f)
            if i < 2:
                c = mix(F["base"], F["dark"], 0.5)
            p.put(i, j, p.jit(c, 3))
    for i, j in ((4, 4), (5, 4), (4, 5), (5, 5)):
        if p.alpha(i, j):
            p.put(i, j, F["g_l"] if (i + j) % 2 else F["g"])


def p_cut_banner_off(p):
    """Banniere de l'officier : champ de la couleur, bordure doree de 2 px, embleme d'epees croisees, bas taille en
    pointe a gradins, ourlet dore en haut."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    j0 = int(h * 0.7)
    for j in range(h):
        for i in range(w):
            dx = abs(i + 0.5 - w / 2)
            if j >= j0:
                half = round((w / 2) * (1 - (j - j0 + 0.5) / (h - j0)))
                if dx > max(1, half):
                    continue
            f = math.sin(i * 0.6) * 0.5 + 0.5
            p.put(i, j, p.jit(mix(F["base"], F["light"], 0.3 * f), 3))
    for j in range(h):
        for i in range(w):
            if not p.alpha(i, j):
                continue
            edge = not all(p.alpha(i + di, j + dj) for di in (-2, -1, 0, 1, 2) for dj in (-2, -1, 0, 1, 2)
                           if abs(di) + abs(dj) <= 2)
            if edge or j < 2:
                c = F["g_l"] if (i + j) % 3 == 0 else F["g"]
                if not all(p.alpha(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    c = F["g_d"]
                p.put(i, j, p.jit(c, 3))
    _swords_clean(p, 3, 3)


def p_cut_gcross(p):
    """Croix doree a bouts trefles (embleme du fond du grand camp), ombree, contour sombre."""
    w, h = p.w, p.h
    p.clear_all(V["gold_d"])
    cx, cy = w // 2, int(h * 0.36)
    px = set()
    for j in range(1, h - 1):
        for i in range(cx - 1, cx + 1):
            px.add((i, j))
    for i in range(1, w - 1):
        for j in range(cy - 1, cy + 1):
            px.add((i, j))
    for (ex, ey) in ((cx - 0.5, 1.5), (cx - 0.5, h - 2.5), (1.5, cy - 0.5), (w - 2.5, cy - 0.5)):
        for di in (-1, 0, 1, 2):
            for dj in (-1, 0, 1, 2):
                if (di - 0.5) ** 2 + (dj - 0.5) ** 2 <= 2.6:
                    px.add((int(ex - 0.5 + di), int(ey - 0.5 + dj)))
    for (i, j) in px:
        if 0 <= i < w and 0 <= j < h:
            c = V["gold_l"] if (i < cx and j < cy + 1) else (V["gold"] if (i + j) % 3 else V["gold_d"])
            p.put(i, j, p.jit(c, 4))
    for (i, j) in list(px):
        for di, dj in ((1, 0), (0, 1)):
            q = (i + di, j + dj)
            if q not in px and 0 <= q[0] < w and 0 <= q[1] < h:
                p.put(q[0], q[1], V["brass_d"])


def p_cut_rug(p):
    """Tapis de l'officier (couleur de la faction) : bordure doree a motif, champ a losange central, franges claires
    aux deux bouts (alpha 0 entre les brins)."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    for j in range(h):
        for i in range(w):
            if (j == 0 or j == h - 1) and i % 2:
                continue
            c = mix(F["base"], F["dark"], 0.25)
            if i in (2, w - 3) or j in (3, h - 4):
                c = F["g"]
            elif i < 2 or i > w - 3 or j < 3 or j > h - 4:
                c = F["dark"] if (i + j) % 2 else F["base"]
            if j in (0, 1, h - 2, h - 1):
                c = F["sec"]
            dx, dy = abs(i + 0.5 - w / 2) / (w * 0.3), abs(j + 0.5 - h / 2) / (h * 0.3)
            if dx + dy < 1.0 and 3 < j < h - 4:
                c = F["g_d"] if dx + dy > 0.8 else (F["light"] if dx + dy > 0.45 else F["g"])
            p.put(i, j, p.jit(c, 3))


# ---------------------------------------------------------------- objets (repris de batlib_c, repeints ici)
def p_flat(key, key_l=None, key_d=None, noise=6):
    def paint(p):
        p.cells(V[key], V[key_l or key], V[key_d or key], 2, 2, noise, 0.35, 0.35)
    return paint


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


def p_helm_face(p):
    """Face du heaume : acier, fente des yeux, renfort vertical, trous d'aeration, rivets, rouille."""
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
    for i in range(w):
        p.put(i, h - 1, V["steel_dd"])


def p_helm_side(p):
    p.cells(V["steel"], V["steel_l"], V["steel_d"], 2, 2, 7, 0.3, 0.25)
    for i in range(p.w):
        p.put(i, p.h - 1, V["steel_dd"])
        p.put(i, 0, V["steel_h"])


def p_shield_face(p):
    """Ecu peint (etire sur la face avant du bouclier) : planches peintes de la couleur de la faction, peinture usee,
    croix doree a umbo, large bordure d'acier clair rivetee (case 10)."""
    rng = random.Random(7501)
    w, h = p.w, p.h
    for i in range(w):
        tone = p.jit(F["base"], 6)
        for j in range(h):
            c = tone
            if i % 4 == 3:
                c = F["dd"]
            elif i % 4 == 0:
                c = mix(tone, F["light"], 0.3)
            if rng.random() < 0.08:
                c = mix(V["wood"], V["wood_l"], rng.random() * 0.5)
            p.put(i, j, p.jit(c, 4))
    cx, cy = w // 2, h // 2 - 1
    for j in range(3, h - 3):
        p.put(cx - 1, j, V["gold_l"])
        p.put(cx, j, V["gold_d"])
    for i in range(3, w - 3):
        p.put(i, cy, V["gold_l"])
        p.put(i, cy + 1, V["gold_d"])
    for j in range(h):
        for i in range(w):
            if i < 2 or i > w - 3 or j < 2 or j > h - 3:
                c = V["steel_l"] if (i < 1 or j < 1) else (V["steel_d"] if (i > w - 2 or j > h - 2) else V["steel"])
                p.put(i, j, p.jit(c, 4))
    for j in range(3, h - 2, 4):
        p.put(1, j, V["steel_h"])
        p.put(w - 2, j, V["steel_h"])


def p_barrel_side(p):
    """Flanc de tonneau : douelles verticales de 3-4 px, joint sombre, reflet au milieu."""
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
                p.put(x + di, j, p.jit(c, 4))
        x += sw
    for i in range(w):
        p.put(i, 0, V["wood_d"])
        p.put(i, h - 1, V["wood_d"])


def p_barrel_top(p):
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
    """Flanc de caisse : cadre de 2 px, planches horizontales, jours sombres, clous."""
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


def p_chest_front(p):
    """Face de coffre : planches, deux ferrures verticales, moraillon et serrure doree, coins de fer."""
    w, h = p.w, p.h
    for j in range(h):
        tone = mix(V["wood"], V["wood_l"], 0.3) if (j // 4) % 2 else mix(V["wood"], V["wood_l"], 0.55)
        for i in range(w):
            c = tone if j % 4 != 3 else V["wood_d"]
            p.put(i, j, p.jit(c, 5))
    for x in (2, w - 4):
        for j in range(h):
            for d in (0, 1):
                p.put(x + d, j, V["iron_l"] if d == 0 else V["iron_d"])
            if j % 4 == 1:
                p.put(x, j, V["iron_h"])
    for j in range(h // 2 - 2, h // 2 + 2):
        for i in range(w // 2 - 1, w // 2 + 2):
            p.put(i, j, V["gold"] if (i + j) % 2 else V["gold_l"])
    p.put(w // 2, h // 2 + 1, V["wood_dd"])
    for i in range(w):
        p.put(i, 0, V["iron_d"])
        p.put(i, h - 1, V["iron_d"])


def p_chest_top(p):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["wood_l"] if (j // 4) % 2 else V["wood_h"]
            if j % 4 == 3:
                c = V["wood_d"]
            if i in (2, 3, w - 4, w - 3):
                c = V["iron_l"] if i in (2, w - 4) else V["iron_d"]
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["iron_d"]
            p.put(i, j, p.jit(c, 5))


def p_chain(p):
    """Chaine de laiton (tuile le long de u) : maillons de 3 px (ouvert, de chant) separes d'un jour sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = i % 4
            c = (V["brass_l"], V["brass"], V["brass_d"], mix(V["brass_d"], (30, 20, 10), 0.6))[k]
            if j % 2 and k == 1:
                c = mix(V["brass_d"], (40, 26, 10), 0.4)
            p.put(i, j, p.jit(c, 5))


def p_shaft(p):
    """Hampe de lance (etiree) : frene clair, fil sombre, ligatures sombres tous les 5 px."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(rgb("d6c8a8"), rgb("a8987a"), i / max(1, w - 1))
            if j % 6 == 0:
                c = V["leather_d"]
            p.put(i, j, p.jit(c, 4))


def p_leather(p):
    p.cells(V["leather"], V["leather_l"], V["leather_d"], 2, 2, 7, 0.3, 0.3)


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
    """Fer a DECOUPE (pose sur deux PLANS croises) : silhouette en losange / feuille effilee / fleuron, nervure centrale
    claire, facette eclairee, facette d'ombre, tranchants avives, liseré sombre (blade_codes)."""
    def paint(p):
        p.clear_all()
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




# ---------------------------------------------------------------- tissus et objets du groupe N (1.41.0)
def _inner_t(c, lmax=46.0):
    """Face interieure d'un tissu TEINTE (couleur de faction) : comme _inner dans les atlas fixes ; dans l'atlas gris,
    assombrissement proportionnel (la teinte multiplicative garde le rapport des luminances)."""
    if F.get("grey"):
        return shade(c, 0.42)
    return _inner(c, lmax)


def _cv(inner):
    """Toile de LIN BLANC de la tente medicale (base, clair, sombre, tres sombre), dans l'ombre si inner (jamais
    teinte : identique dans les 13 variantes)."""
    cs = (V["canvas"], V["canvas_l"], V["canvas_d"], V["canvas_dd"])
    if not inner:
        return cs
    return tuple(_inner(c, lm, k=0.22) for c, lm in zip(cs, (64, 76, 44, 28)))


def _mainc(inner):
    cs = (F["base"], F["light"], F["dark"], F["dd"])
    if not inner:
        return cs
    return tuple(_inner_t(c, lm) for c, lm in zip(cs, (46, 56, 32, 20)))


def _goldc(inner):
    cs = (F["g_l"], F["g"], F["g_d"])
    return cs if not inner else tuple(_inner_t(c, lm) for c, lm in zip(cs, (60, 50, 34)))


def _holes(p, rng, n, rmin=1.0, rmax=4.0, burn=False, area=None):
    """Trous (alpha 0) aux contours irreguliers, bord assombri (brule si burn). Meme graine = meme decoupe."""
    w, h = p.w, p.h
    x0, y0, x1, y1 = area or (2, 2, w - 2, h - 2)
    for _ in range(n):
        ci, cj = rng.uniform(x0, x1), rng.uniform(y0, y1)
        rx = rng.uniform(rmin, rmax)
        ry = rx * rng.uniform(0.6, 1.0)
        ph = rng.uniform(0, 6.3)
        for j in range(int(cj - ry - 4), int(cj + ry + 5)):
            for i in range(int(ci - rx - 4), int(ci + rx + 5)):
                a = math.atan2(j + 0.5 - cj, i + 0.5 - ci)
                k = 1 + 0.25 * math.sin(3 * a + ph) + 0.12 * math.sin(7 * a + 2 * ph)
                d = ((i + 0.5 - ci) / (rx * k)) ** 2 + ((j + 0.5 - cj) / (ry * k)) ** 2
                if d <= 1.0:
                    p.clear(i, j)
                elif d <= 2.1 and p.alpha(i, j):
                    c = (34, 20, 10) if burn else (52, 42, 30)
                    p.put(i, j, mix(p.get(i, j), c, 0.6 if d < 1.5 else 0.3))


def _tear(p, rng, n, length=(8, 16)):
    """Dechirures en fente (alpha 0) en zigzag, levres assombries."""
    for _ in range(n):
        i, j = rng.uniform(5, p.w - 5), rng.uniform(5, p.h - 5)
        a = rng.uniform(0, math.pi)
        L = rng.randint(*length)
        for t in range(L):
            a += rng.uniform(-0.4, 0.4)
            i += math.cos(a)
            j += math.sin(a)
            wd = 1 if t in (0, L - 1) else 2
            nx, ny = -math.sin(a), math.cos(a)
            for d in range(wd):
                p.clear(i + d * nx, j + d * ny)
            for d in (-1, wd):
                q = (int(i + d * nx), int(j + d * ny))
                if p.alpha(*q):
                    p.put(q[0], q[1], mix(p.get(*q), (40, 30, 20), 0.45))


def _ragged_edges(p, rng, bottom=(1, 6), sides=3, top=0):
    """Bords arraches (toile effondree) : dents irregulieres en bas, morsures sur les cotes."""
    w, h = p.w, p.h
    i = 0
    while i < w:
        cw = rng.randint(1, 4)
        L = rng.randint(*bottom)
        for d in range(cw):
            for j in range(h - L, h):
                p.clear(i + d, j)
            if top:
                for j in range(0, rng.randint(0, top)):
                    p.clear(i + d, j)
        i += cw
    for _ in range(sides):
        for x in (0, w - 1):
            cj, r = rng.randrange(h), rng.randint(2, 5)
            for j in range(cj - r, cj + r):
                for d in range(max(1, r - abs(j - cj))):
                    p.clear(x + (d if x == 0 else -d), j)


def _mcross(p, cx, cy, arm, th, c, cl, cd, edge=None, lab=None, wear=0.0, rng=None):
    """Croix medicale grecque (bras egaux de largeur th) ombree (arete claire en haut / a gauche, sombre en bas / a
    droite) ; edge = liseré de 1 px autour ; lab = etiquette forcee du masque pour les texels de la croix."""
    rng = rng or p.rng
    pts = set()
    hw = th // 2
    for j in range(cy - arm, cy + arm + 1):
        for i in range(cx - arm, cx + arm + 1):
            dx, dy = abs(i - cx), abs(j - cy)
            if (dx <= hw and dy <= arm) or (dy <= hw and dx <= arm):
                pts.add((i, j))
    if edge is not None:
        for (i, j) in list(pts):
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    q = (i + di, j + dj)
                    if q not in pts and p.alpha(*q):
                        p.put(q[0], q[1], p.jit(edge, 3))
    for (i, j) in pts:
        if not p.alpha(i, j):
            continue
        col = c
        if (i - 1, j) not in pts or (i, j - 1) not in pts:
            col = cl
        elif (i + 1, j) not in pts or (i, j + 1) not in pts:
            col = cd
        if wear and rng.random() < wear:
            col = mix(col, p.get(i, j), 0.45)
        p.put(i, j, p.jit(col, 3))
        if lab is not None:
            mark(p, i, j, lab)
    return pts


def _swords_any(p, i0, j0, w, h):
    """Embleme generique des atlas fixes dans un emplacement de blason : deux epees croisees pointes en haut (lames
    creme, gardes et pommeaux or, contour sombre), a toute taille."""
    px = {}
    s = min(w, h)
    for n, sgn in enumerate((1, -1)):
        z = 2 * n
        for t in range(s):
            u = t / max(1, s - 1)
            i = i0 + (u * (w - 1) if sgn > 0 else (1 - u) * (w - 1))
            j = j0 + u * (h - 1)
            ii, jj = int(round(i)), int(round(j))
            if u < 0.68:
                for d in (0, 1):
                    q = (ii + d * sgn, jj)
                    if q not in px or px[q][1] <= z:
                        px[q] = (F["e_l"] if d == 0 else F["e_d"], z)
            elif u < 0.78:
                for d in range(-2, 3):
                    q = (ii - d * sgn, jj + d)
                    if q not in px or px[q][1] <= z + 1:
                        px[q] = (F["eh"] if d < 1 else F["eh_d"], z + 1)
            else:
                q = (ii, jj)
                px[q] = (F["eh_d"] if u < 0.95 else F["eh"], z + 1)
    edge = mix(F["dd"], (8, 5, 3), 0.5)
    for (i, j) in list(px):
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if q not in px and p.alpha(*q) and i0 <= q[0] < i0 + w and j0 <= q[1] < j0 + h:
                p.put(q[0], q[1], edge)
    for (i, j), (c, _z) in px.items():
        if p.alpha(i, j):
            p.put(i, j, p.jit(c, 3))


def emblem_slot(p, i0, j0, w, h):
    """Emplacement de blason (w x h px, deja peint du champ) : rectangle enregistre (descripteur faction.emblems) ;
    atlas gris : texels marques JAUNE au masque ; atlas fixes : epees croisees generiques."""
    r = [p.u0 + i0, p.v0 + j0, p.u0 + i0 + w, p.v0 + j0 + h]
    if r not in EMBLEMS:
        EMBLEMS.append(r)
    if F.get("grey"):
        for j in range(j0, j0 + h):
            for i in range(i0, i0 + w):
                if p.alpha(i, j):
                    mark(p, i, j, LBL_EMB)
    else:
        _swords_any(p, i0 + 1, j0 + 1, w - 2, h - 2)


def _stains(p, rng, n, j0=0, j1=None, col=None, ring=True):
    """Taches d'eau (cernes) et de boue sur une toile."""
    w, h = p.w, p.h
    j1 = j1 or h
    for _ in range(n):
        ci, cj = rng.uniform(0, w), rng.uniform(j0, j1)
        r = rng.uniform(1.5, 4.5)
        for jj in range(int(cj - r) - 1, int(cj + r) + 2):
            for ii in range(int(ci - r) - 1, int(ci + r) + 2):
                d = math.hypot(ii + 0.5 - ci, jj + 0.5 - cj)
                if 0 <= ii < w and 0 <= jj < h and p.alpha(ii, jj):
                    if ring and r - 1.1 < d < r:
                        p.put(ii, jj, mix(p.get(ii, jj), col or V["dirt_l"], 0.22))
                    elif not ring and d < r:
                        p.put(ii, jj, mix(p.get(ii, jj), col or V["dirt"], 0.3))


def _blood(p, rng, n, area=None):
    w, h = p.w, p.h
    x0, y0, x1, y1 = area or (0, 0, w, h)
    for _ in range(n):
        ci, cj = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = rng.uniform(1.0, 2.6)
        for jj in range(int(cj - r) - 1, int(cj + r * 1.8) + 2):
            for ii in range(int(ci - r) - 1, int(ci + r) + 2):
                d = math.hypot(ii + 0.5 - ci, (jj + 0.5 - cj) * (0.6 if jj > cj else 1.0))
                if d < r + rng.uniform(-0.5, 0.4) and 0 <= ii < w and 0 <= jj < h and p.alpha(ii, jj):
                    p.put(ii, jj, p.jit(mix(V["blood"], p.get(ii, jj), 0.3), 4))


def _dmg(p, state, seed, burn=True):
    """Degats d'une toile selon l'etat : e = trous et fentes ; x = grands trous brules, fentes, bords arraches."""
    if state == "e":
        _holes(p, random.Random(seed + 7), max(2, p.w * p.h // 1500), 1.5, 4.0, burn=burn)
        _tear(p, random.Random(seed + 8), max(1, p.w * p.h // 3500))
    elif state == "x":
        _holes(p, random.Random(seed + 17), max(3, p.w * p.h // 700), 2.0, 6.5, burn=burn)
        _tear(p, random.Random(seed + 18), max(2, p.w * p.h // 2000), (10, 22))
        _ragged_edges(p, random.Random(seed + 19), (1, 7), 3, 3)


def p_cut_mroof(state="i", inner=False, seed=9101):
    """Versant de la tente medicale (u = longueur de la tente, v = pente : haut = faitiere, bas = avant-toit) : lin
    blanc a laizes cousues (coutures doubles piquees), renfort de faitiere, plis, cernes d'eau, salissures vers le
    bas, bande de la couleur PRINCIPALE pres de l'ourlet a passepoil dore, oeillets ; GRANDE CROIX ROUGE au milieu
    (sur le lin : rouge dans toutes les variantes ; vue par transparence dessous) ; etats e / x : trous, fentes,
    bords arraches (meme decoupe dessus / dessous)."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d, dd = _cv(inner)
        fb, fl, fdk, _fdd = _mainc(inner)
        gl, gg, gd = _goldc(inner)
        hem0 = h - 11
        for j in range(h):
            for i in range(w):
                f = 0.5 + 0.5 * math.sin(i * 0.19 + 0.9 * math.sin(j * 0.11 + i * 0.02))
                c = mix(b, l, 0.42 * f)
                if f < 0.1:
                    c = mix(b, d, 0.3)
                if (i + j) % 2 == 0:
                    c = shade(c, 0.975)
                u = i % 16
                if u == 0:
                    c = mix(c, d, 0.55)
                elif u == 1:
                    c = mix(c, l, 0.25)
                elif u == 3 and j % 3 == 1:
                    c = mix(c, d, 0.3)
                if j < 4:
                    c = mix(c, d, 0.24)
                elif j == 4 and i % 2 == 0:
                    c = mix(c, dd, 0.35)
                if h * 0.55 < j < hem0:
                    c = mix(c, V["dirt"], 0.14 * (j - h * 0.55) / (hem0 - h * 0.55))
                if hem0 <= j < h - 3:
                    c = mix(fb, fl, 0.3 * f)
                    if j == hem0:
                        c = gl if i % 3 else gg
                    elif j == hem0 + 1:
                        c = gd
                    elif j == h - 4:
                        c = mix(fb, fdk, 0.5)
                elif j >= h - 3:
                    c = mix(b, d, 0.35 if j < h - 1 else 0.6)
                p.put(i, j, p.jit(c, 3))
        for i in range(6, w - 4, 12):
            p.put(i, h - 2, V["iron_d"])
            p.put(i + 1, h - 2, V["iron_l"])
        _stains(p, rng, int(w * h / 300), 6, hem0)
        cx, cy = w // 2, int(h * 0.4)
        arm = int(h * 0.26)
        th = max(5, int(arm * 0.62)) | 1
        if inner:
            _mcross(p, cx, cy, arm, th, mix(b, V["mx_d"], 0.45), mix(b, V["mx_d"], 0.35), mix(b, V["mx_d"], 0.55))
        else:
            _mcross(p, cx, cy, arm, th, V["mx"], V["mx_l"], V["mx_d"], wear=0.07, rng=random.Random(seed + 3))
        _dmg(p, state, seed)
    return paint


def p_cut_mwall(state="i", inner=False, seed=9201):
    """Paroi laterale de la tente medicale (une travee) : lin blanc, laize cousue au milieu, bande de la couleur
    principale en haut a passepoil dore, renfort pique a mi-hauteur, bas de paroi (bande de terre) boueux, chevilles
    de fermeture le long des bords ; etats e / x : trous, fentes, bords arraches."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d, dd = _cv(inner)
        fb, fl, fdk, _fdd = _mainc(inner)
        gl, gg, gd = _goldc(inner)
        for j in range(h):
            for i in range(w):
                f = 0.5 + 0.5 * math.sin(i * 0.5 + 0.4 * math.sin(j * 0.2))
                c = mix(b, l, 0.38 * f)
                if (i + j) % 2 == 0:
                    c = shade(c, 0.975)
                if i == w // 2:
                    c = mix(c, d, 0.5)
                elif i == w // 2 + 2 and j % 3 == 0:
                    c = mix(c, d, 0.3)
                if j < 4:
                    c = mix(fb, fl, 0.3 * f) if j < 3 else (gl if i % 3 else gg)
                if j == int(h * 0.45) or (j == int(h * 0.45) + 1 and i % 2):
                    c = mix(c, d, 0.32)
                if j >= h - 6:
                    c = mix(mix(b, d, 0.45), V["dirt"], 0.35 + 0.08 * (j - h + 6))
                elif j > h * 0.62:
                    c = mix(c, V["dirt"], 0.12 * (j - h * 0.62) / (h * 0.32))
                p.put(i, j, p.jit(c, 3))
        for j in range(7, h - 6, 7):
            for x in (1, w - 2):
                p.put(x, j, V["wood_d"])
                p.put(x, j + 1, V["wood_l"])
        _stains(p, rng, int(w * h / 260), 4, h - 6)
        if state != "i":
            _blood(p, rng, 2, (2, h * 0.5, w - 2, h - 6))
        _dmg(p, state, seed)
    return paint


def p_cut_mgable(kind="av", state="i", inner=False, seed=9301, Wb=6.9, Hb=4.62, eave=2.22, ridge=4.35, door=(2.5, 3.05)):
    """Pignon de la tente medicale (face entiere, du sol a la faitiere ; decoupe en pentagone) : lin blanc a laizes
    verticales, bande de la couleur principale a passepoil dore a hauteur d'avant-toit, bas boueux ; AVANT (av) :
    porte decoupee (alpha 0) bordee d'un biais de la couleur principale et d'un galon, croix rouge au-dessus ;
    FOND (ar) : porte fermee lacee (corde en zigzag), grande croix rouge dans le triangle ; etats e / x."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d, dd = _cv(inner)
        fb, fl, fdk, _fdd = _mainc(inner)
        gl, gg, gd = _goldc(inner)
        p.clear_all(d)

        def yx(i, j):
            return (i + 0.5) / w * Wb - Wb / 2, (h - j - 0.5) / h * Hb
        jw = int(round(h - eave / Hb * h))
        for j in range(h):
            for i in range(w):
                x, y = yx(i, j)
                half = Wb / 2 if y <= eave else Wb / 2 * (ridge + 0.12 - y) / (ridge + 0.12 - eave)
                if abs(x) > half:
                    continue
                if kind == "av" and abs(x) < door[0] / 2 and y < door[1] - (0.12 if abs(x) > door[0] / 2 - 0.12 else 0):
                    continue
                f = 0.5 + 0.5 * math.sin(i * 0.33 + 0.5 * math.sin(j * 0.15))
                c = mix(b, l, 0.4 * f)
                if (i + j) % 2 == 0:
                    c = shade(c, 0.975)
                if i % 16 == 0:
                    c = mix(c, d, 0.5)
                elif i % 16 == 2 and j % 3 == 1:
                    c = mix(c, d, 0.28)
                if jw - 2 <= j <= jw + 1:
                    c = mix(fb, fl, 0.3 * f) if j < jw + 1 else gd
                    if j == jw - 2:
                        c = gl if i % 3 else gg
                if j >= h - 6:
                    c = mix(mix(b, d, 0.45), V["dirt"], 0.35 + 0.07 * (j - h + 6))
                elif y < 1.3:
                    c = mix(c, V["dirt"], 0.12 * (1.3 - y))
                p.put(i, j, p.jit(c, 3))
        if kind == "av":
            for j in range(h):
                for i in range(w):
                    if not p.alpha(i, j):
                        continue
                    x, y = yx(i, j)
                    dx = abs(x) - door[0] / 2
                    dy = y - door[1]
                    if (0 <= dx < 0.13 and y < door[1] + 0.13) or (0 <= dy < 0.13 and abs(x) < door[0] / 2 + 0.13):
                        p.put(i, j, p.jit(mix(fb, fl, 0.25), 3))
                    elif (0.13 <= dx < 0.2 and y < door[1] + 0.2) or (0.13 <= dy < 0.2 and abs(x) < door[0] / 2 + 0.2):
                        p.put(i, j, p.jit(gg, 3))
            cy = int(round(h - (door[1] + ridge) / 2 / Hb * h)) + 1
            arm = max(4, int((ridge - door[1]) / Hb * h * 0.3))
        else:
            cx = w // 2
            for j in range(int(h - 2.95 / Hb * h), h - 3):
                p.put(cx, j, mix(b, dd, 0.6))
                if (j // 3) % 2 == 0:
                    p.put(cx - 1 + (j % 3), j, V["rope"] if not inner else _inner(V["rope"], 50))
            for j in range(int(h - 2.95 / Hb * h), h - 3):
                for x in (cx - 9, cx + 9):
                    p.put(x, j, p.jit(mix(fb, fl, 0.2), 3))
            cy = int(round(h - (eave + ridge) / 2 / Hb * h)) + 2
            arm = max(5, int((ridge - eave) / Hb * h * 0.28))
        th = max(3, int(arm * 0.62)) | 1
        if inner:
            _mcross(p, w // 2, cy, arm, th, mix(b, V["mx_d"], 0.45), mix(b, V["mx_d"], 0.35), mix(b, V["mx_d"], 0.55))
        else:
            _mcross(p, w // 2, cy, arm, th, V["mx"], V["mx_l"], V["mx_d"], wear=0.06, rng=random.Random(seed + 3))
        _stains(p, rng, int(w * h / 320), 0, h - 6)
        _dmg(p, state, seed)
    return paint


def p_cut_mflap(inner=False, seed=9401):
    """Pan lateral releve en auvent (tente medicale) : lin blanc, laize, bord libre festonne (languettes de la couleur
    principale a passepoil dore, alpha entre les languettes), cordons d'attache aux coins."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d, dd = _cv(inner)
        fb, fl, fdk, _fdd = _mainc(inner)
        gl, gg, gd = _goldc(inner)
        p.clear_all(d)
        band = h - 7
        for j in range(h):
            for i in range(w):
                f = 0.5 + 0.5 * math.sin(i * 0.42 + j * 0.05)
                if j < band:
                    c = mix(b, l, 0.38 * f)
                    if i == w // 2:
                        c = mix(c, d, 0.5)
                    if j < 2:
                        c = mix(c, d, 0.3)
                elif j == band:
                    c = gl if i % 3 else gg
                else:
                    t = (i % 6 + 0.5) / 6.0
                    bottom = h - 1 - int(round(2.6 * (1 - math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)))))
                    if j > bottom:
                        continue
                    c = mix(fb, fl, 0.3 * f) if j < bottom else mix(fb, fdk, 0.5)
                p.put(i, j, p.jit(c, 3))
        _stains(p, rng, 3, 2, band)
    return paint


def p_cut_mcurtain(state="i", seed=9501):
    """Rideau de separation entre les lits (lin tres clair) : anneaux de fer sur la tringle, bande de la couleur
    principale en haut et pres de l'ourlet, plis verticaux marques, bas un peu effiloche ; etat e : trous, fentes,
    taches de sang."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d = mix(V["canvas_l"], V["linen_l"], 0.5), V["linen_l"], V["canvas_d"]
        p.clear_all(d)
        for i in range(w):
            L = h - (rng.randint(0, 2) if rng.random() < 0.5 else 0)
            for j in range(L):
                f = 0.5 + 0.5 * math.sin(i * 1.05)
                c = mix(d, l, 0.3 + 0.6 * f)
                if 2 <= j < 5 or h - 6 <= j < h - 4:
                    c = mix(F["base"], F["light"], 0.35 * f)
                if j >= L - 1:
                    c = mix(c, d, 0.4)
                p.put(i, j, p.jit(c, 3))
        for i in range(1, w, 4):
            p.put(i, 0, V["iron_l"])
            p.put(i, 1, V["iron_d"])
        _stains(p, rng, 2, 6, h - 6)
        if state != "i":
            _blood(p, rng, 3, (2, h * 0.3, w - 2, h - 4))
            _dmg(p, "e", seed, burn=False)
    return paint


def p_cut_dcurtain(kind="raye", seed=7201):
    """Rideau d'entree retrousse (batlib_i.p_cut_curtain) : bord gauche droit (cote du montant), bord droit qui se
    resserre jusqu'a l'embrasse doree puis s'evase ; kind raye = bandes principale / secondaire ; lin = lin blanc a
    large bordure de la couleur principale sur le bord libre."""
    def paint(p):
        w, h = p.w, p.h
        rng = random.Random(seed)
        p.clear_all(F["dd"])
        tie = int(h * 0.6)
        for j in range(h):
            if j < tie:
                t = j / tie
                right = w - (w - w * 0.32) * (t ** 1.4)
            else:
                t = (j - tie) / max(1, h - tie)
                right = w * 0.32 + w * 0.3 * t ** 0.8
            bottom_cut = j >= h - 1 - (rng.random() < 0.4)
            for i in range(w):
                if i + 0.5 > right or bottom_cut:
                    continue
                xs = i * (1.0 if j >= tie else (w / max(right, 1.0)))
                f = math.sin(xs * 1.3 + j * 0.05) * 0.5 + 0.5
                if kind == "raye":
                    base, light, dark = _stripe("a" if (int(xs) // 5) % 2 == 0 else "b")
                else:
                    if right - i < 3.2:
                        base, light, dark = F["base"], F["light"], F["dark"]
                    else:
                        base, light, dark = V["canvas"], V["canvas_l"], V["canvas_d"]
                c = mix(base, light, 0.35 * f)
                if right - i < 1.5:
                    c = mix(c, dark, 0.45)
                if abs(j - tie) <= 1:
                    c = F["g"] if j == tie else F["g_d"]
                p.put(i, j, p.jit(c, 4))
    return paint


def p_cut_xbanner(p):
    """Banniere a CROIX de soins : champ de la couleur principale, fourreau de hampe en haut, croix grecque rouge
    lisérée de blanc (BLANCHE lisérée de rouge fonce sur « rouge » ; marquee MAGENTA au masque : blanche pour une
    faction de couleur principale rouge), bas a queue d'aronde a franges dorees."""
    w, h = p.w, p.h
    rng = random.Random(9601)
    p.clear_all(F["dd"])
    notch0 = h - 7
    for j in range(h):
        for i in range(w):
            t = abs(i + 0.5 - w / 2) / (w / 2)
            if j > notch0 and (h - j) < 7 * (1 - t) + 0.5:
                continue
            f = 0.5 + 0.5 * math.sin(i * 0.7 + j * 0.06)
            c = mix(F["base"], F["light"], 0.3 * f)
            if j < 3:
                c = mix(F["base"], F["dark"], 0.45 if j == 2 else 0.25)
            if i in (0, w - 1):
                c = mix(c, F["dark"], 0.4)
            p.put(i, j, p.jit(c, 3))
    for i in range(w):
        for j in range(h - 1, notch0 - 2, -1):
            if p.alpha(i, j):
                p.put(i, j, F["g_d"] if (i + j) % 2 else F["g"])
                if p.alpha(i, j - 1):
                    p.put(i, j - 1, F["g_l"])
                break
    _mcross(p, w // 2, int(h * 0.44), 6, 5, F["x"], F["x_l"], F["x_d"], edge=F["xf"], lab=LBL_CROSS)
    for _ in range(4):
        i, j = rng.randrange(w), rng.randrange(3, h - 8)
        if p.alpha(i, j):
            p.put(i, j, mix(p.get(i, j), V["dirt"], 0.3))


def p_cut_fbanner(p):
    """Banniere de faction : fourreau en haut, champ de la couleur principale entre deux bandes de la secondaire,
    galon dore, EMPLACEMENT DE BLASON 14 x 14 (jaune au masque ; epees croisees dans les atlas fixes), bas en pointe
    a frange doree."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    j0 = h - 9
    for j in range(h):
        for i in range(w):
            if j >= j0:
                half = (w / 2) * (1 - (j - j0 + 0.5) / (h - j0))
                if abs(i + 0.5 - w / 2) > max(1, half):
                    continue
            f = 0.5 + 0.5 * math.sin(i * 0.65 + 0.4)
            c = mix(F["base"], F["light"], 0.3 * f)
            if i in (2, 3) or i in (w - 4, w - 3):
                c = mix(F["sec"], F["sec_l"], 0.3 * f)
            if i in (1, w - 2):
                c = F["g"]
            if i in (0, w - 1):
                c = F["g_d"]
            if j < 3:
                c = mix(F["base"], F["dark"], 0.45 if j == 2 else 0.25)
            p.put(i, j, p.jit(c, 3))
    for j in range(h):
        for i in range(w):
            if p.alpha(i, j) and j >= j0 and not (p.alpha(i, j + 1) and p.alpha(i - 1, j) and p.alpha(i + 1, j)):
                p.put(i, j, F["g"] if (i + j) % 2 else F["g_l"])
    emblem_slot(p, (w - 14) // 2, 6, 14, 14)


def p_crate_med(p):
    """Caisse medicale : flanc de caisse, carre de lin blanc peint et croix rouge (rouge partout)."""
    p_crate_side(p)
    w, h = p.w, p.h
    for j in range(3, h - 3):
        for i in range(3, w - 3):
            c = V["mx_w"] if (i + j) % 5 else V["canvas_l"]
            if i in (3, w - 4) or j in (3, h - 4):
                c = V["canvas_d"]
            p.put(i, j, p.jit(c, 3))
    _mcross(p, w // 2, h // 2, 3, 3, V["mx"], V["mx_l"], V["mx_d"])


def p_vial(liq, liq_l, liq_d):
    """Fiole (image etiree sur une petite boite) : bouchon de liege, col, panse de verre a reflet, liquide."""
    def paint(p):
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                if j < 2:
                    c = V["wood_l"] if i % 2 else V["wood"]
                elif j < 3:
                    c = V["glass_d"]
                else:
                    c = V["glass"]
                    if j > h * 0.42:
                        c = mix(liq, liq_l, 0.4) if i < w // 2 else liq
                        if j == h - 1:
                            c = liq_d
                    if i == 1 and j > 3:
                        c = V["glass_l"]
                    if i == w - 1:
                        c = mix(c, V["glass_d"], 0.5)
                p.put(i, j, p.jit(c, 2))
    return paint


def p_blanket(p):
    """Couverture de laine (etiree sur le dessus d'un lit) : laine de la couleur principale a trame visible, deux
    bandes de la secondaire pres de chaque bout, franges."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            f = 0.5 + 0.5 * math.sin(j * 0.9 + i * 0.07)
            c = mix(F["base"], F["light"], 0.28 * f)
            if (i + 2 * j) % 3 == 0:
                c = mix(c, F["dark"], 0.18)
            if i in (3, 4, w - 5, w - 4) or i in (6, w - 7):
                c = mix(F["sec"], F["sec_l"], 0.3 * f) if i not in (6, w - 7) else mix(F["sec"], F["sec_d"], 0.3)
            if i in (0, w - 1):
                c = mix(F["sec_d"], F["dark"], 0.3) if j % 2 else F["sec"]
            p.put(i, j, p.jit(c, 4))


def p_wool(p):
    """Laine de la couleur principale (couvertures roulees, paquetages), tuile."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            f = 0.5 + 0.5 * math.sin(i * 0.6 + j * 0.15)
            c = mix(F["base"], F["light"], 0.25 * f)
            if (i + j) % 3 == 0:
                c = mix(c, F["dark"], 0.2)
            if j % 16 in (5, 6):
                c = mix(F["sec"], F["sec_d"], 0.25)
            p.put(i, j, p.jit(c, 4))
    for _ in range(10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(p.get(i, j), V["dirt"], 0.35))


def p_roll(p):
    """Toile de lin roulee (parois relevees) : spires horizontales ombrees, couture."""
    for j in range(p.h):
        for i in range(p.w):
            t = (j % 6) / 5.0
            c = mix(V["canvas_l"], V["canvas_d"], 0.15 + 0.6 * t)
            if j % 6 == 5:
                c = V["canvas_dd"]
            if i % 16 == 0:
                c = mix(c, V["canvas_d"], 0.4)
            p.put(i, j, p.jit(c, 3))


def p_cut_herb(p):
    """Bouquet d'herbes sechees pendu tete en bas : ficelle en haut, tiges qui s'evasent, feuilles vertes et seches."""
    w, h = p.w, p.h
    rng = random.Random(9701)
    p.clear_all(V["herb_d"])
    for k in range(9):
        a = (k - 4) * 0.11 + rng.uniform(-0.05, 0.05)
        L = rng.randint(h - 6, h - 1)
        for j in range(2, L):
            i = int(round(w / 2 - 0.5 + math.sin(a) * (j - 2) * 1.1))
            c = V["herb"] if j < L * 0.5 else (V["herb_l"] if rng.random() < 0.6 else V["straw"])
            p.put(i, j, p.jit(c, 6))
            if j > 5 and j % 3 == 0 and rng.random() < 0.7:
                p.put(i + (1 if a > 0 else -1), j, p.jit(V["herb_l"], 6))
    for i in range(w // 2 - 2, w // 2 + 2):
        p.put(i, 1, V["rope_d"])
        p.put(i, 2, V["rope"])


def p_cut_cone_n(kind, ratio, margin, seed, state="i", var=0):
    """Fuseau du toit en cloche (batlib_i.p_cut_cone) + degats de l'etat (meme decoupe pour a / b / ia / ib ; var =
    autre tirage des trous, pour que les fuseaux voisins ne soient pas perces au meme endroit)."""
    base = p_cut_cone(kind, ratio, margin, seed)

    def paint(p):
        base(p)
        if state == "i":
            return
        rng = random.Random(seed + (31 if state == "e" else 57) + 1000 * var)
        n = 1 if state == "e" else 3
        _holes(p, rng, n, 1.5, 3.5 if state == "e" else 5.0, burn=True, area=(p.w * 0.3, 4, p.w * 0.7, p.h - 6))
        if state == "x":
            _tear(p, random.Random(seed + 58 + 1000 * var), 1, (8, 14))
    return paint


def p_cut_bwall(kind, state="i", seed=9801):
    """Pan de paroi de la tente des soldats (un cote du polygone) : bande pleine de la principale (a) ou de la
    secondaire (b), couture et sangle de renfort sur les bords, oeillets d'aeration, bas boueux, chevilles ; dedans
    dans l'ombre (ia / ib) ; etats e / x : trous, fentes (meme decoupe)."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        base, light, dark = _stripe(kind)
        inner = kind.startswith("i")
        for j in range(h):
            for i in range(w):
                f = 0.5 + 0.5 * math.sin(i * 0.38 + 0.5 * math.sin(j * 0.17))
                c = mix(base, light, 0.35 * f)
                if (i + j) % 2 == 0:
                    c = shade(c, 0.97)
                if i in (0, w - 1):
                    c = mix(c, dark, 0.5)
                elif i in (1, w - 2):
                    c = mix(c, dark, 0.22)
                if j < 3:
                    c = mix(c, dark, 0.3)
                if j >= h - 6:
                    c = mix(mix(base, dark, 0.5), V["dirt"], 0.35 + 0.08 * (j - h + 6))
                elif j > h * 0.6:
                    c = mix(c, V["dirt"], 0.14 * (j - h * 0.6) / (h * 0.35))
                p.put(i, j, p.jit(c, 3))
        if not inner:
            for (ci, cj) in ((w // 2, 6),):
                for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    p.put(ci + di, cj + dj, V["iron_l"] if di + dj < 0 else V["iron_d"])
                p.put(ci, cj, (24, 18, 12))
            for j in range(9, h - 6, 8):
                p.put(1, j, V["wood_d"])
                p.put(w - 2, j, V["wood_d"])
        _stains(p, rng, 3, 4, h - 6)
        _dmg(p, state, seed)
    return paint


def p_cut_porch(inner=False, state="i", seed=9901):
    """Toile de l'auvent d'entree de la tente des soldats : bandes alternees principale / secondaire le long de u
    (perpendiculaires a la pente), coutures, ourlet dore au bord avant (bas de l'image), dedans dans l'ombre."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        for i in range(w):
            kind = ("ia" if inner else "a") if (i // 8) % 2 == 0 else ("ib" if inner else "b")
            base, light, dark = _stripe(kind)
            gl, gg, gd = _goldc(inner)
            for j in range(h):
                f = 0.5 + 0.5 * math.sin(j * 0.6 + i * 0.05)
                c = mix(base, light, 0.3 * f)
                if i % 8 == 0:
                    c = mix(c, dark, 0.45)
                if j < 2:
                    c = mix(c, dark, 0.3)
                if j >= h - 3:
                    c = gg if j == h - 3 else (gd if j == h - 1 else gl)
                p.put(i, j, p.jit(c, 3))
        _stains(p, rng, 4, 2, h - 3)
        _dmg(p, state, seed)
    return paint


def p_shield_face_n(p):
    """Ecu peint (face avant des boucliers) : planches de la couleur principale, peinture usee, bordure d'acier
    rivetee, EMPLACEMENT DE BLASON 10 x 10 au centre (jaune au masque ; epees croisees dans les atlas fixes)."""
    rng = random.Random(7501)
    w, h = p.w, p.h
    for i in range(w):
        tone = p.jit(F["base"], 6)
        for j in range(h):
            c = tone
            if i % 4 == 3:
                c = F["dd"]
            elif i % 4 == 0:
                c = mix(tone, F["light"], 0.3)
            if rng.random() < 0.06:
                c = mix(V["wood"], V["wood_l"], rng.random() * 0.5)
            p.put(i, j, p.jit(c, 4))
    for j in range(h):
        for i in range(w):
            if i < 2 or i > w - 3 or j < 2 or j > h - 3:
                c = V["steel_l"] if (i < 1 or j < 1) else (V["steel_d"] if (i > w - 2 or j > h - 2) else V["steel"])
                p.put(i, j, p.jit(c, 4))
    for j in range(3, h - 2, 4):
        p.put(1, j, V["steel_h"])
        p.put(w - 2, j, V["steel_h"])
    for j in range(5, 15):
        for i in range(3, 13):
            p.put(i, j, p.jit(mix(F["base"], F["light"], 0.2), 3))
    emblem_slot(p, 3, 5, 10, 10)


# (nom: largeur, hauteur, peintre) ; 64 x 64 (hors cut_*) = tuile au monde, sinon image etiree ; cut_* = alpha 0 / 255
CONE_UP = (0.1, 0.07)            # toit en cloche : (rapport haut / bas, marge de recouvrement) des fuseaux du haut
CONE_LO = (0.5, 0.05)            # ... et du bas (anneau 1 = moitie du rayon de l'avant-toit)
MATERIALS = {
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "bark": (64, 64, p_bark), "stone": (64, 64, p_stone),
    "dirt": (64, 64, p_dirt), "iron": (64, 64, p_iron), "rope_h": (64, 64, p_rope_h),
    "rope_v": (64, 64, p_rope_v), "fabric": (64, 64, p_fabric), "linen": (64, 64, p_linen),
    "gold": (64, 64, p_gold), "brass": (64, 64, p_brass), "wool": (64, 64, p_wool), "roll": (64, 64, p_roll),
    # tente medicale : versants, parois, pignons (3 etats ; dessus / dessous), auvents, rideaux, bannieres
    "cut_mroof_i": (150, 64, p_cut_mroof("i", False)), "cut_mroof_i_in": (150, 64, p_cut_mroof("i", True)),
    "cut_mroof_e": (150, 64, p_cut_mroof("e", False)), "cut_mroof_e_in": (150, 64, p_cut_mroof("e", True)),
    "cut_mroof_x": (150, 64, p_cut_mroof("x", False)), "cut_mroof_x_in": (150, 64, p_cut_mroof("x", True)),
    "cut_mwall_i": (36, 38, p_cut_mwall("i", False)), "cut_mwall_i_in": (36, 38, p_cut_mwall("i", True)),
    "cut_mwall_e": (36, 38, p_cut_mwall("e", False)), "cut_mwall_e_in": (36, 38, p_cut_mwall("e", True)),
    "cut_mwall_x": (36, 38, p_cut_mwall("x", False)), "cut_mwall_x_in": (36, 38, p_cut_mwall("x", True)),
    "cut_mgable_av_i": (110, 74, p_cut_mgable("av", "i", False)),
    "cut_mgable_av_i_in": (110, 74, p_cut_mgable("av", "i", True)),
    "cut_mgable_av_e": (110, 74, p_cut_mgable("av", "e", False)),
    "cut_mgable_av_e_in": (110, 74, p_cut_mgable("av", "e", True)),
    "cut_mgable_ar_i": (110, 74, p_cut_mgable("ar", "i", False, seed=9351)),
    "cut_mgable_ar_i_in": (110, 74, p_cut_mgable("ar", "i", True, seed=9351)),
    "cut_mgable_ar_e": (110, 74, p_cut_mgable("ar", "e", False, seed=9351)),
    "cut_mgable_ar_e_in": (110, 74, p_cut_mgable("ar", "e", True, seed=9351)),
    "cut_mflap": (36, 22, p_cut_mflap(False)), "cut_mflap_in": (36, 22, p_cut_mflap(True)),
    "cut_mcurtain_i": (32, 30, p_cut_mcurtain("i")), "cut_mcurtain_e": (32, 30, p_cut_mcurtain("e")),
    "cut_dcurtain_lin": (16, 40, p_cut_dcurtain("lin")), "cut_dcurtain_raye": (16, 40, p_cut_dcurtain("raye")),
    "cut_xbanner": (20, 32, p_cut_xbanner), "cut_fbanner": (24, 38, p_cut_fbanner),
    "cut_pennant": (24, 10, p_cut_pennant), "cut_herb": (12, 18, p_cut_herb),
    # tente des soldats : fuseaux du toit en cloche (3 etats), parois, lambrequins, auvent d'entree
    **{"cut_cone_up_%s_%s" % (k, st): (16, 40, p_cut_cone_n(k, CONE_UP[0], CONE_UP[1], 8001, st[0],
                                                                                int(st[1:] or 1) - 1))
       for st in ("i", "e", "x", "e2", "x2", "x3") for k in ("a", "b", "ia", "ib")},
    **{"cut_cone_lo_%s_%s" % (k, st): (30, 42, p_cut_cone_n(k, CONE_LO[0], CONE_LO[1], 8002, st[0],
                                                            int(st[1:] or 1) - 1))
       for st in ("i", "e", "x", "e2", "x2", "x3") for k in ("a", "b", "ia", "ib")},
    **{"cut_bwall_%s_%s" % (k, st): (28, 42, p_cut_bwall(k, st)) for st in "ie" for k in ("a", "b", "ia", "ib")},
    "cut_val_a": (28, 10, p_cut_val("a", seed=7001)), "cut_val_b": (28, 10, p_cut_val("b", seed=7001)),
    "cut_val_ga": (28, 11, p_cut_val("a", gold=True, seed=7003)),
    "cut_porch_i": (54, 24, p_cut_porch(False, "i")), "cut_porch_i_in": (54, 24, p_cut_porch(True, "i")),
    "cut_porch_e": (54, 24, p_cut_porch(False, "e")), "cut_porch_e_in": (54, 24, p_cut_porch(True, "e")),
    # flammes (cut-out, cubes glow_cut_*)
    "cut_flame": (8, 14, p_cut_flame),
    # decoupes neutres
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["dirt"]])),
    "cut_patch_dirt": (32, 32, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["stone_d"]])),
    "cut_patch_floor": (128, 128, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["straw_d"], V["dirt_d"]])),
    "cut_patch_straw": (32, 32, p_cut_patch(V["straw"], V["straw_l"], V["straw_d"], [V["dirt"], V["straw_l"]])),
    "cut_grass": (16, 12, p_cut_grass),
    # images
    "end": (16, 16, p_end), "block": (16, 16, p_block), "paper": (8, 10, p_paper),
    "steel": (3, 16, p_steel), "wax": (4, 8, p_wax), "glow_lantern": (10, 14, p_glow_lantern),
    "blade": (8, 16, p_blade), "helm_face": (16, 16, p_helm_face), "helm_side": (16, 16, p_helm_side),
    "shield_face": (16, 22, p_shield_face_n), "barrel_side": (16, 16, p_barrel_side),
    "barrel_top": (16, 16, p_barrel_top), "crate_side": (16, 16, p_crate_side), "crate_top": (16, 16, p_crate_top),
    "crate_med": (16, 16, p_crate_med), "chest_front": (16, 10, p_chest_front), "chest_top": (16, 12, p_chest_top),
    "chain": (64, 64, p_chain), "leather": (16, 16, p_leather), "shaft": (4, 24, p_shaft),
    "blanket": (32, 16, p_blanket),
    "vial_r": (5, 9, p_vial(V["potion"], V["potion_l"], V["potion_d"])),
    "vial_g": (5, 9, p_vial(V["herb"], V["herb_l"], V["herb_d"])),
    "vial_b": (5, 9, p_vial(V["map_b"], rgb("9ab4c4"), rgb("3a4e5e"))),
    "steel_s": (8, 8, p_flat("steel", "steel_h", "steel_d")), "iron_s": (8, 8, p_flat("iron", "iron_l", "iron_d")),
}
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 640          # materiaux en y < 640 ; dessous, zones de lumiere cuite des six modeles
# zones de lumiere cuite : (x, y, largeur, hauteur)
ZONES = {"bataille_tente_medicale_intacte": (0, 640, 512, 128), "bataille_tente_medicale_endommagee": (512, 640, 512, 128),
         "bataille_tente_medicale_detruite": (0, 768, 512, 128), "bataille_tente_soldats_intacte": (512, 768, 512, 128),
         "bataille_tente_soldats_endommagee": (0, 896, 512, 128), "bataille_tente_soldats_detruite": (512, 896, 512, 128)}
TINTED = (LBL_MAIN, LBL_SEC, LBL_TRIM, LBL_EMB)


def _lum(a):
    return 0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]


def _grey_tinted(col, labs):
    """Atlas gris : les texels teintes (etiquettes TINTED) sont ramenes a leur luminance (gris pur)."""
    col = np.array(col, float)
    t = np.isin(labs, TINTED)
    if t.any():
        col[t, :3] = _lum(col[t])[:, None]
    return col


def labels_from_mask(arr):
    lab = np.zeros(arr.shape[:2], np.uint8)
    for k, c in MASK_RGB.items():
        if k:
            lab[np.all(arr[..., :3] == np.array(c), axis=-1)] = k
    return lab


class Atlas:
    """Atlas du groupe (1024 x 1024) en 7 tableaux de MEME disposition : arr[couleur] (6 couleurs fixes) et
    arr[GREY] (tissus en niveaux de gris des factions), + label (etiquettes du masque, voir l'en-tete). Chaque
    materiau est peint avec la meme graine pour tous (seule la palette de tissu F change). save(owner) repeint les
    materiaux et la zone de lumiere cuite de owner, et garde les zones des autres modeles telles qu'elles sont dans
    les fichiers ecrits."""

    def __init__(self):
        global F
        self.regions = {}
        x = y = row = 0
        order = sorted(MATERIALS, key=lambda n: (-MATERIALS[n][1], -MATERIALS[n][0], list(MATERIALS).index(n)))
        for name in order:
            w, h, _pa = MATERIALS[name]
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > BASE_ROWS:
            raise ValueError("materiaux trop nombreux pour BASE_ROWS (%d > %d)" % (y + row, BASE_ROWS))
        self.arr = {}
        for v in VARIANTS:
            F = fabric(v)
            self.arr[v] = self._paint()
        # atlas de faction : passe grise (marques forcees : blasons, croix) + 3 passes perturbees -> etiquettes
        lab = np.zeros((TEX, TEX), np.uint8)
        F = fabric(GREY)
        _MARK["lab"] = lab
        g = self._paint()
        _MARK["lab"] = None
        diffs = []
        for fam in ("main", "sec", "trim"):
            F = fabric(GREY, bump=fam)
            a = self._paint()
            diffs.append(np.abs(a[..., :3].astype(int) - g[..., :3].astype(int)).sum(-1))
        D = np.stack(diffs)
        auto = np.where(D.max(0) >= 3, D.argmax(0) + 1, 0).astype(np.uint8)
        lab = np.where(lab > 0, lab, auto).astype(np.uint8)
        lab[g[..., 3] == 0] = 0
        g = _grey_tinted(g.astype(float), lab)
        self.arr[GREY] = np.clip(np.round(g), 0, 255).astype(np.uint8)
        self.label = lab
        F = fabric(REF_VARIANT)
        self.base = {v: a.copy() for v, a in self.arr.items()}
        self.base_label = self.label.copy()

    def _paint(self):
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["dirt_d"]
        a[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
            u0, v0, _w, _h = self.regions[name]
            painter(Painter(a, u0, v0, w, h, 3900 + i * 41))
        return a

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy, zw, zh = ZONES[owner]
            for v in self.arr:
                self.arr[v][zy:zy + zh, zx:zx + zw] = self.base[v][zy:zy + zh, zx:zx + zw]
            self.label[zy:zy + zh, zx:zx + zw] = self.base_label[zy:zy + zh, zx:zx + zw]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))

    def mask_rgba(self):
        m = np.zeros((TEX, TEX, 4), np.uint8)
        m[..., 3] = 255
        for k, c in MASK_RGB.items():
            m[self.label == k, :3] = c
        return m

    def save(self, owner=None):
        out = {}
        for v in VARIANTS + (GREY,):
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
        pm = os.path.join(ASSETS, MASK_PATH)
        if owner is not None and os.path.exists(pm):
            old = labels_from_mask(np.array(Image.open(pm).convert("RGBA")))
            if old.shape == self.label.shape:
                for other, (zx, zy, zw, zh) in ZONES.items():
                    if other != owner:
                        self.label[zy:zy + zh, zx:zx + zw] = old[zy:zy + zh, zx:zx + zw]
        Image.fromarray(self.mask_rgba(), "RGBA").save(pm)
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
        self.seats = []
        self.beds = []
        self.npcs = []

    def seat(self, pos, yaw):
        """Siege UTILISABLE (descripteur "seats") : centre du dessus de l'assise, regard (0 = +z, 90 = -x...)."""
        self.seats.append({"pos": [round(float(c), 3) for c in pos], "yaw": round(float(yaw) % 360.0, 1)})

    def bed(self, pos, yaw):
        """Lit UTILISABLE (descripteur "beds") : centre du dessus du matelas, yaw = direction pieds -> tete."""
        self.beds.append({"pos": [round(float(c), 3) for c in pos], "yaw": round(float(yaw) % 360.0, 1)})

    def npc(self, pos, yaw, role):
        """Place d'un PNJ (descripteur "npc") : pieds au sol, regard, role."""
        self.npcs.append({"pos": [round(float(c), 3) for c in pos], "yaw": round(float(yaw) % 360.0, 1), "role": role})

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
                faces[k] = (mm, "tile" if (MATERIALS[mm][0] == T and MATERIALS[mm][1] == T and mm not in CUT)
                            else "stretch")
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
                        if b.frame is not None and b.plane is None:       # jamais sous le sol (boite tournee)
                            old_ = (b.lo, b.hi)
                            w0 = _wminy(b)
                            b.lo, b.hi = lo, hi
                            w1 = _wminy(b)
                            b.lo, b.hi = old_
                            if w1 < -1e-6 and w1 < w0 - 1e-9:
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
    """Epee plantee : lame d'acier (pointe dans le sol), garde, fusee, pommeau ; repere tourne autour du point
    d'entree dans le sol."""
    x, y, z = base
    fr = Frame((x, y, z), rot(x=lean[1], z=lean[0]) @ rot(y=yaw))
    bl = 0.62 * L
    with m.prop(name):
        m.box(bone, name + "_lame", x - 0.055 * s, y - 0.06, z - 0.018 * s, x + 0.055 * s, y + bl, z + 0.018 * s,
              {"all": "steel", "+y": None, "-y": None}, frame=fr)
        m.box(bone, name + "_garde", x - 0.19 * s, y + bl, z - 0.035 * s, x + 0.19 * s, y + bl + 0.06 * s,
              z + 0.035 * s, "brass", frame=fr)
        m.box(bone, name + "_fusee", x - 0.03 * s, y + bl + 0.06 * s, z - 0.03 * s, x + 0.03 * s, y + bl + 0.24 * s,
              z + 0.03 * s, "leather", frame=fr)
        m.box(bone, name + "_pommeau", x - 0.05 * s, y + bl + 0.24 * s, z - 0.045 * s, x + 0.05 * s,
              y + bl + 0.31 * s, z + 0.045 * s, "brass", frame=fr)
    return fr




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



# ---------------------------------------------------------------- grandes tentes (groupe I)
def _gore(m, bone, name, t0, t1, b0, b1, mat, margin, inner_mat=None, off=0.03, axis=None):
    """Fuseau plan (triangle si t0 == t1, sinon trapeze isocele) : sprite dont le bas couvre la corde b0-b1 (largeur
    elargie de la marge de recouvrement), le haut au milieu de t0-t1 ; doublure inner_mat posee off plus pres de
    l'axe (cote interieur). Renvoie (dessus, doublure)."""
    t0, t1, b0, b1 = (np.array(x, float) for x in (t0, t1, b0, b1))
    L = float(np.linalg.norm(b1 - b0))
    W = L / (1 - 2 * margin)
    u = (b1 - b0) / L
    T, B = (t0 + t1) / 2, (b0 + b1) / 2
    vup = T - B
    H = float(np.linalg.norm(vup))
    R = basis(u, vup)
    c = (T + B) / 2
    out = [m.sprite(bone, name, tuple(c), W, H, R, mat)]
    if inner_mat:
        N = R[:, 2]
        ax = np.array(axis if axis is not None else (c[0], 0, c[2]), float)
        ref = np.array([B[0] - ax[0], 0.0, B[2] - ax[2]])
        if np.linalg.norm(ref) < 1e-6:
            ref = np.array([0, 1.0, 0])
        if np.dot(N, ref) < 0:
            N = -N
        out.append(m.sprite(bone, name + "_dessous", tuple(c - N * off), W, H, R, inner_mat))
    return out


def ring_point(c, r, y, a):
    return np.array([c[0] + r * math.cos(a), y, c[1] + r * math.sin(a)])


def cone_roof(m, bone, name, c, apex_y, r1, y1, r2, y2, n=12, phase=0.0, inner=True, kinds=("a", "b"), skip=()):
    """Toit conique de pavillon (profil concave) : n fuseaux triangulaires du sommet (c, apex_y) a l'anneau 1 (r1, y1)
    et n trapezes de l'anneau 1 a l'avant-toit (r2, y2), couleurs alternees (faction / blanc sale), doublure sombre.
    r1 / r2 doit valoir CONE_LO[0] (decoupe des trapezes). Renvoie les points de l'avant-toit."""
    if abs(r1 / r2 - CONE_LO[0]) > 0.03:
        raise ValueError("cone_roof : r1 / r2 = %.3f (attendu %.2f)" % (r1 / r2, CONE_LO[0]))
    A = np.array([c[0], apex_y, c[1]])
    eave = []
    for k in range(n):
        a0, a1 = phase + 2 * math.pi * k / n, phase + 2 * math.pi * (k + 1) / n
        kind = kinds[k % len(kinds)]
        p0, p1 = ring_point(c, r1, y1, a0), ring_point(c, r1, y1, a1)
        q0, q1 = ring_point(c, r2, y2, a0), ring_point(c, r2, y2, a1)
        eave.append(q0)
        if k in skip:
            continue
        ax = (c[0], 0, c[1])
        _gore(m, bone, "%s_haut_%d" % (name, k), A, A, p0, p1, "cut_cone_up_" + kind, CONE_UP[1],
              "cut_cone_up_i" + kind if inner else None, axis=ax)
        _gore(m, bone, "%s_bas_%d" % (name, k), p0, p1, q0, q1, "cut_cone_lo_" + kind, CONE_LO[1],
              "cut_cone_lo_i" + kind if inner else None, axis=ax)
    return eave


def poly_valance(m, bone, name, pts, h, mats, closed=True, overlap=0.04, top_up=0.05, edges=None, zig=0.0):
    """Lambrequin pendu sous une ligne brisee pts (points de l'avant-toit) : un plan vertical par cote, mats alternes
    (ex. faction / blanc sale), un peu plus large que le cote (aucun jour aux angles)."""
    out = []
    n = len(pts)
    rng = range(n if closed else n - 1)
    for k in rng:
        if edges is not None and k not in edges:
            continue
        a, b = np.array(pts[k], float), np.array(pts[(k + 1) % n], float)
        d = b - a
        d[1] = 0.0
        L = float(np.linalg.norm(d))
        u = d / L
        R = basis(u, (0, 1, 0))
        top = max(a[1], b[1]) + top_up
        cc = (a + b) / 2
        cc[1] = top - h / 2
        out.append(m.sprite(bone, "%s_%d" % (name, k), tuple(cc), L + 2 * overlap, h, R, mats[k % len(mats)]))
    return out


def poly_walls(m, bone, name, pts, y0, y1, edges, mat_out="cut_swall", mat_in="cut_swall_in", off=0.03, c=None):
    """Parois verticales sous les cotes choisis d'un polygone : toile rayee dehors, la meme dans l'ombre dedans
    (posee off plus pres du centre c)."""
    n = len(pts)
    cen = np.array(c if c is not None else np.mean(np.array(pts, float), axis=0), float)
    for k in edges:
        a, b = np.array(pts[k], float), np.array(pts[(k + 1) % n], float)
        d = b - a
        d[1] = 0.0
        L = float(np.linalg.norm(d))
        u = d / L
        R = basis(u, (0, 1, 0))
        N = R[:, 2]
        mid = (a + b) / 2
        if np.dot(N, np.array([mid[0] - cen[0], 0, mid[2] - cen[2]])) < 0:
            N = -N
        cc = np.array([mid[0], (y0 + y1) / 2, mid[2]])
        m.sprite(bone, "%s_%d" % (name, k), tuple(cc), L + 0.06, y1 - y0, R, mat_out)
        m.sprite(bone, "%s_%d_dedans" % (name, k), tuple(cc - N * off), L + 0.06, y1 - y0, R, mat_in)


def pennant(m, name, attach, k, length=1.05, h=0.42, parent=None, yaws=(14.0, -12.0)):
    """Fanion a queue d'aronde fixe au mat en attach (haut du guindant) et qui flotte vers +x : deux pans (moities de
    l'image), chacun dans son os wave_ (le second enfant du premier : ils ondulent en chaine), legerement en zigzag."""
    x, y, z = attach
    b1 = m.bone("wave_%d" % k, parent or m.root, pivot=(x, y, z))
    L1 = length * 0.5
    a = math.radians(yaws[0])
    u1 = np.array([math.cos(a), 0.0, -math.sin(a)])
    c1 = np.array([x, y - h / 2, z]) + u1 * L1 / 2
    m.sprite(b1, "%s_0" % name, tuple(c1), L1 + 0.02, h, basis(u1, (0, 1, 0)), "cut_pennant", sub=(0.0, 0.0, 0.5, 1.0))
    e1 = np.array([x, y, z]) + u1 * L1
    b2 = m.bone("wave_%d" % (k + 1), b1, pivot=tuple(e1))
    a2 = math.radians(yaws[1])
    u2 = np.array([math.cos(a2), 0.0, -math.sin(a2)])
    c2 = np.array([e1[0], y - h / 2, e1[2]]) + u2 * (length - L1) / 2
    m.sprite(b2, "%s_1" % name, tuple(c2), length - L1 + 0.02, h, basis(u2, (0, 1, 0)), "cut_pennant",
             sub=(0.5, 0.0, 1.0, 1.0))
    return b1


def post(m, bone, name, x, z, h, w=0.22, cap_y=None, cap_h=0.26, finial="knob", foot=True, collars=()):
    """Poteau equarri de tente (case 08 / 09 / 10) : fut de bois dore, socle de fer, chapiteau a croisillon de fer
    (cap_x) a cap_y, bagues de laiton, fleuron : boule doree (knob), fleuron dore pointu de porte-fanion (fleuron,
    voir fleuron()), fer de lance acere (spear : collet, douille octogonale, fer en losange en plans croises) ou rien."""
    m.beam(bone, name, x - w / 2, 0.0, z - w / 2, x + w / 2, h, z + w / 2)
    if foot:
        m.box(bone, name + "_socle", x - w / 2 - 0.04, 0.0, z - w / 2 - 0.04, x + w / 2 + 0.04, 0.16, z + w / 2 + 0.04,
              {"all": "iron", "-y": None})
    if cap_y is not None:
        e = 0.045
        m.box(bone, name + "_chapiteau", x - w / 2 - e, cap_y, z - w / 2 - e, x + w / 2 + e, cap_y + cap_h,
              z + w / 2 + e, {"all": "cap_x", "+y": "end", "-y": "end"})
    for i, yc in enumerate(collars):
        m.box(bone, "%s_bague_%d" % (name, i), x - w / 2 - P, yc, z - w / 2 - P, x + w / 2 + P, yc + 0.07,
              z + w / 2 + P, "brass")
    if finial == "knob":
        m.box(bone, name + "_fleuron", x - w / 2 + P, h, z - w / 2 + P, x + w / 2 - P, h + 0.12, z + w / 2 - P, "gold")
        m.box(bone, name + "_fleuron_pointe", x - 0.05, h + 0.12, z - 0.05, x + 0.05, h + 0.22, z + 0.05, "gold")
    elif finial == "fleuron":
        fleuron(m, bone, name + "_fleuron", x, h, z, 0.16)
    elif finial == "spear":
        spear_head(m, bone, name, x, h, z, 0.56, "cut_fer_losange", sock=(1.4, 1.0), coll=(1.75, 1.45))
    return (x, h, z)


def mast(m, bone, name, x, z, h, w=0.16, top="knob"):
    """Mat rond (perche ecorcee) d'un pavillon : fut et fleuron dore POINTU (porte-fanion, voir fleuron())."""
    m.box(bone, name, x - w / 2, 0.0, z - w / 2, x + w / 2, h, z + w / 2, {"all": "bark", "+y": "end", "-y": None})
    fleuron(m, bone, name + "_fleuron", x, h, z, w)


def chain_line(m, bone, name, a, b, sag=0.08, th=1.5 * P):
    """Chaine de laiton tendue en biais (haubans des poteaux, case 08 / 09 / 10)."""
    return rope_line(m, bone, name, a, b, th=th, mat="chain", sag=sag)


def stake(m, bone, name, x, z, yaw=0.0):
    """Piquet d'ancrage enfonce au bout d'un hauban : fut equarri, tete frettee de fer, bout TAILLE en pointe a 4
    FACETTES (minces boites inclinees vers l'axe, bois frais clair, extremite durcie au feu) qui entre dans le sol,
    ame sombre au centre (aucun jour entre les facettes)."""
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name, x - 0.05, 0.09, z - 0.05, x + 0.05, 0.22, z + 0.05, {"all": "beam_v", "+y": "end", "-y": "end"},
              frame=fr)
        m.box(bone, name + "_frette", x - 0.06, 0.18, z - 0.06, x + 0.06, 0.215, z + 0.06, "iron_s", frame=fr)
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


def chair(m, bone, name, c, yaw=0.0, seat=0.46, w=0.44, d=0.42, back=0.5, arms=False):
    """Chaise a dossier (case 08 / 09) : assise de planches, quatre pieds, dossier a deux montants et deux traverses ;
    tournee de yaw autour de son centre (dossier vers -z avant rotation)."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    t = 0.07
    with m.prop(name):
        m.box(bone, name + "_assise", x - w / 2, seat - 0.06, z - d / 2, x + w / 2, seat, z + d / 2,
              {"all": "planks", "+x": "end", "-x": "end"}, frame=fr)
        for i, (xa, za) in enumerate(((x - w / 2 + 0.02, z - d / 2 + 0.02), (x + w / 2 - 0.02 - t, z - d / 2 + 0.02),
                                      (x - w / 2 + 0.02, z + d / 2 - 0.02 - t), (x + w / 2 - 0.02 - t, z + d / 2 - 0.02 - t))):
            top = seat - 0.06 if i >= 2 else seat + back
            m.box(bone, "%s_pied_%d" % (name, i), xa, 0.0, za, xa + t, top, za + t,
                  {"all": "beam_v", "+y": "end", "-y": None}, frame=fr)
        m.box(bone, name + "_dossier", x - w / 2 + 0.06, seat - 0.02, z - d / 2 + 0.03, x + w / 2 - 0.06,
              seat + back - 0.02, z - d / 2 + 0.07, {"all": "planks_v", "+y": "end"}, frame=fr)
        m.box(bone, name + "_dossier_haut", x - w / 2 + 0.01, seat + back - 0.05, z - d / 2 + 0.01, x + w / 2 - 0.01,
              seat + back + 0.04, z - d / 2 + 0.1, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        if arms:
            for sx in (-1, 1):
                m.box(bone, "%s_accoudoir_%d" % (name, sx > 0), x + sx * (w / 2 - 0.02) - 0.035, seat + 0.2,
                      z - d / 2 + 0.05, x + sx * (w / 2 - 0.02) + 0.035, seat + 0.26, z + d / 2 - 0.02,
                      {"all": "beam_h", "+z": "end", "-z": "end"}, frame=fr)
    return fr


def stool(m, bone, name, c, h=0.38, r=0.17, yaw=0.0):
    """Tabouret : assise ronde (deux boites croisees) et trois pieds."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name + "_assise", x - r, h - 0.06, z - r * 0.62, x + r, h, z + r * 0.62, {"all": "planks_v",
              "+y": "end"}, frame=fr)
        m.box(bone, name + "_assise_x", x - r * 0.62, h - 0.055, z - r, x + r * 0.62, h - 0.005, z + r,
              {"all": "planks_v", "+y": "end"}, frame=fr)
        for i, a in enumerate((90, 210, 330)):
            ar = math.radians(a)
            px, pz = x + r * 0.55 * math.cos(ar), z + r * 0.55 * math.sin(ar)
            m.box(bone, "%s_pied_%d" % (name, i), px - 0.03, 0.0, pz - 0.03, px + 0.03, h - 0.06, pz + 0.03,
                  {"all": "beam_v", "-y": None, "+y": None}, frame=fr)


def chest(m, bone, name, c, w=0.7, h=0.42, d=0.42, yaw=0.0, lid_open=False):
    """Coffre ferre (case 08 / 09) : caisse a ferrures et serrure doree sur la face avant (+z), couvercle debordant."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2,
              {"all": "crate_side", "+z": "chest_front", "-z": "chest_front", "+y": "chest_top", "-y": None}, frame=fr)
        m.box(bone, name + "_couvercle", x - w / 2 - P / 2, h, z - d / 2 - P / 2, x + w / 2 + P / 2, h + 0.1,
              z + d / 2 + P / 2, {"all": "iron_s", "+y": "chest_top", "+z": "crate_side", "-z": "crate_side"},
              frame=fr)


def box_crate(m, bone, name, lo, hi, yaw=0.0, lid=True):
    """Caisse de planches en UNE boite (flancs encadres peints, dessus de planches) ; yaw = rotation propre."""
    mat = {"all": "crate_side", "+y": "crate_top" if lid else "crate", "-y": "crate_top"}
    if yaw:
        return m.box(bone, name, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], mat, rot=rot(y=yaw))
    with m.prop(name):
        return m.box(bone, name, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], mat)


def tonneau(m, bone, name, c, r=0.3, h=0.8, lid=True):
    """Tonneau a douelles (batlib_c.barrel) : prisme octogonal de 3 boites, fond de planches, deux cercles de fer."""
    x, y, z = c
    with m.prop(name):
        for i, (hx, hz, dy) in enumerate(((r, r * 0.5, -P / 2), (r * 0.5, r, -P), (r * 0.84, r * 0.84, 0.0))):
            m.box(bone, "%s_%d" % (name, i), x - hx, y, z - hz, x + hx, y + h + dy, z + hz,
                  {"all": "barrel_side", "+y": "barrel_top" if (i == 2 and lid) else "end", "-y": "end"})
        for j, yb in enumerate((y + h * 0.17, y + h * 0.7)):
            for i, (hx, hz) in enumerate(((r, r * 0.5), (r * 0.5, r), (r * 0.84, r * 0.84))):
                o = P / 2
                m.box(bone, "%s_cercle_%d_%d" % (name, j, i), x - hx - o, yb + i * P / 4, z - hz - o, x + hx + o,
                      yb + 1.5 * P + i * P / 4, z + hz + o, "iron_s")


FER_SHAPE = {"cut_fer_feuille": "feuille", "cut_fer_losange": "losange", "cut_fleuron": "fleuron"}


def spear_head(m, bone, name, x, y, z, head, mat="cut_fer_feuille", frame=None, sock=(1.2, 0.85), coll=(1.6, 1.3),
               sock_h=0.15, coll_h=0.07, bague=0.65):
    """Tete de lance posee en (x, y, z) (pied du collet), pointe vers +y (dans frame) : COLLET de laiton (liseré) et
    DOUILLE d'acier OCTOGONAUX en croix (deux boites croisees, hauteurs decalees de 1/32 : aucune face confondue),
    bague a la bouche, FER ACERE = deux PLANS croises a 90 degres (decoupe alpha 0/255 : nervure claire, tons d'acier,
    liseré sombre) dont le collet entre dans la douille. sock / coll = demi-cotes des croix (px). Renvoie le y de la
    pointe."""
    W, H = MATERIALS[mat][0], MATERIALS[mat][1]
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
              z + b * P, {"all": "collet", "+y": "brass", "-y": "brass"}, frame=frame)
    for k, (a, b) in enumerate((sock, sock[::-1])):
        m.box(bone, "%s_douille_%d" % (name, k), x - a * P, yd0 + k * e, z - b * P, x + a * P, yd1 - k * e, z + b * P,
              {"all": "douille", "+y": "steel_s", "-y": "steel_s"}, frame=frame)
    m.box(bone, name + "_bague", x - bague * P, yd1, z - bague * P, x + bague * P, ys1, z + bague * P,
          {"all": "douille", "+y": "steel_s"}, frame=frame)
    m.box(bone, name + "_fer", x - wf / 2, yp0, z, x + wf / 2, yt, z, mat, plane=2, frame=frame)
    m.box(bone, name + "_fer_x", x, yp0, z - wf / 2, x, yt, z + wf / 2, mat, plane=0, frame=frame)
    return yt


def spear(m, bone, name, base, L, frame=None, head=0.5, mat="cut_fer_feuille"):
    """Lance debout, pointe en (x, y + L, z) dans frame : hampe de frene 1.5 px, LIGATURE de cuir enroulee sous le
    collet, puis la tete (spear_head : collet de laiton, douille d'acier octogonale, fer acere en plans croises)."""
    x, y, z = base
    th = 1.5 * P
    tn = BLADE_SHAPES[FER_SHAPE[mat]][3]
    yc0 = y + L - (head * tn + P / 2 + 0.035 + 0.15 + 0.07)
    m.box(bone, name + "_hampe", x - th / 2, y, z - th / 2, x + th / 2, yc0 + 0.025, z + th / 2,
          {"all": "shaft", "+y": "end", "-y": "end"}, frame=frame)
    m.box(bone, name + "_ligature", x - 1.1 * P, yc0 - 0.13, z - 1.1 * P, x + 1.1 * P, yc0, z + 1.1 * P,
          {"all": "ligature", "+y": "end", "-y": "end"}, frame=frame)
    spear_head(m, bone, name, x, yc0, z, head, mat, frame=frame)


def fleuron(m, bone, name, x, y, z, w, head=0.34):
    """Fleuron dore POINTU au sommet d'un mat ou d'un poteau porte-fanion : bague doree, bouton octogonal en croix,
    pointe en losange doree en deux PLANS croises a 90 degres (decoupe alpha, nervure claire, liseré sombre)."""
    e = 1.0 / 32
    r = w / 2 + P / 2
    m.box(bone, name + "_bague", x - r, y, z - r, x + r, y + 0.05, z + r, "gold")
    for k, (a, b) in enumerate(((0.075, 0.05), (0.05, 0.075))):
        m.box(bone, "%s_bouton_%d" % (name, k), x - a, y + 0.05 + k * e, z - b, x + a, y + 0.15 - k * e, z + b, "gold")
    W, H = MATERIALS["cut_fleuron"][0], MATERIALS["cut_fleuron"][1]
    wf = head * W / H
    y0 = y + 0.11
    m.box(bone, name + "_fer", x - wf / 2, y0, z, x + wf / 2, y0 + head, z, "cut_fleuron", plane=2)
    m.box(bone, name + "_fer_x", x, y0, z - wf / 2, x, y0 + head, z + wf / 2, "cut_fleuron", plane=0)


def shield(m, bone, name, c, w, h, th=0.09, frame=None):
    """Bouclier peint (batlib_c.shield) : ecu (couleur de la faction, croix doree, bordure d'acier), bords recourbes,
    umbo dore, sangle de cuir ; c = milieu du bas, face vers +z (dans frame)."""
    x, y, z = c
    m.box(bone, name + "_ecu", x - w / 2 + 0.06, y, z - th / 2, x + w / 2 - 0.06, y + h, z + th / 2,
          {"all": "iron_s", "+z": "shield_face", "-z": "planks_v"}, frame=frame)
    for sd in (-1, 1):
        x0, x1 = sorted((x + sd * (w / 2 - 0.06), x + sd * w / 2))
        m.box(bone, "%s_bord_%d" % (name, sd > 0), x0, y + 0.04, z - th / 2 - 0.05, x1, y + h - 0.04, z + th / 2 - 0.03,
              {"all": "steel_s", "-z": "planks_v"}, frame=frame)
    m.box(bone, name + "_umbo", x - 0.07, y + h * 0.46, z + th / 2, x + 0.07, y + h * 0.46 + 0.14, z + th / 2 + 0.05,
          "gold", frame=frame)
    m.box(bone, name + "_sangle", x - w * 0.32, y + h * 0.4, z - th / 2 - 0.04, x + w * 0.32, y + h * 0.4 + 0.08,
          z - th / 2, "leather", frame=frame)


def helmet(m, bone, name, c, R, h, frame=None):
    """Heaume (batlib_c.helmet, allege) : corps octogonal a visiere (fentes), bandeau, dome a deux gradins, arete."""
    x, y, z = c
    for i, (hx, hz, dy) in enumerate(((R, R * 0.64, -P / 2), (R * 0.64, R, 0.0), (R * 0.88, R * 0.88, -P))):
        m.box(bone, "%s_%d" % (name, i), x - hx, y, z - hz, x + hx, y + h + dy, z + hz,
              {"all": "helm_side", "+z": "helm_face" if i == 1 else "helm_side", "+y": "steel_s"}, frame=frame)
    yb = y + h - 0.08
    m.box(bone, name + "_bandeau", x - R * 0.88 - P / 2, yb, z - R * 0.88 - P / 2, x + R * 0.88 + P / 2, yb + 0.07,
          z + R * 0.88 + P / 2, "steel_s", frame=frame)
    for k, (a, top) in enumerate(((0.78, 0.22), (0.46, 0.36))):
        m.box(bone, "%s_dome_%d" % (name, k), x - R * a, y + h - P, z - R * a, x + R * a, y + h + h * top, z + R * a,
              {"all": "helm_side", "+y": "steel_s"}, frame=frame)
    m.box(bone, name + "_arete", x - P, y + h * 1.2, z - R * 0.5, x + P, y + h * 1.42, z + R * 0.5, "steel_s",
          frame=frame)


def rack(m, bone, name, x0, x1, z, h=1.25, bars=(1.12,)):
    """Ratelier d'armes : deux montants sur patins, traverses (les lances s'y appuient)."""
    for i, x in enumerate((x0, x1)):
        m.beam(bone, "%s_montant_%d" % (name, i), x - 0.06, 0.0, z - 0.06, x + 0.06, h, z + 0.06)
        m.beam(bone, "%s_patin_%d" % (name, i), x - 0.08, 0.0, z - 0.32, x + 0.08, 0.1, z + 0.3)
    for j, y in enumerate(bars):
        m.beam(bone, "%s_traverse_%d" % (name, j), x0 + 0.06, y, z - 0.05, x1 - 0.06, y + 0.09, z + 0.05)


def p_cap_x(p):
    """Chapiteau de poteau (case 08 / 09 / 10) : bois dore encadre de fer, croisillon de fer en X, rivets."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["wood"], V["wood_l"], 0.5 if (j // 4) % 2 else 0.25)
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["iron_d"]
            elif i in (1, w - 2) or j in (1, h - 2):
                c = V["iron_l"] if (i + j) % 5 else V["iron_h"]
            p.put(i, j, p.jit(c, 4))
    for t in range(2, w - 2):
        for (i, j) in ((t, int(round(2 + (t - 2) * (h - 5) / (w - 5)))), (t, int(round(h - 3 - (t - 2) * (h - 5) / (w - 5))))):
            p.put(i, j, V["iron_l"])
            p.put(i, j + 1, V["iron_d"])
    for (i, j) in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
        p.put(i, j, V["iron_h"])


MATERIALS["cap_x"] = (16, 16, p_cap_x)
# fers aceres (1.40.1), ajoutes APRES tous les autres materiaux (graines de peinture des anciens inchangees)
MATERIALS.update({"cut_fer_feuille": (9, 21, p_fer("feuille")), "cut_fer_losange": (11, 24, p_fer("losange")),
                  "cut_fleuron": (9, 16, p_fer("fleuron", "or")), "douille": (8, 8, p_douille),
                  "collet": (8, 4, p_collet), "ligature": (8, 9, p_ligature), "taille": (8, 8, p_taille)})
CUT.update({"cut_fer_feuille", "cut_fer_losange", "cut_fleuron"})



# ---------------------------------------------------------------- mobilier du groupe N (lits de camp, bancs, brancards...)
def mc_yaw(dx, dz):
    """Lacet Minecraft (0 = +z, 90 = -x, 180 = -z, 270 = +x) de la direction (dx, dz)."""
    return math.degrees(math.atan2(-dx, dz)) % 360.0


def frame_yaw(c, ang, tilt=None, y=0.0):
    """Repere tourne autour de y d'un objet pose au sol en c : l'axe local +x part dans la direction ang (degres,
    dans le plan x-z : 0 = +x, 90 = +z) ; tilt = matrice appliquee d'abord (objet renverse)."""
    R = rot(y=-ang)
    if tilt is not None:
        R = R @ tilt
    return Frame((c[0], y, c[1]), R)


def collide_rot(m, c, ang, L, W, h, n=None, y0=0.0, x0=None):
    """Collisions d'un objet allonge tourne (longueur L selon ang, largeur W, hauteur h) : n boites alignees sur les
    axes, une par troncon (jamais la grande boite englobante d'un objet en biais)."""
    a = math.radians(ang)
    u = np.array([math.cos(a), math.sin(a)])
    v = np.array([-math.sin(a), math.cos(a)])
    n = n or max(1, int(round(L / max(0.45, W))))
    x0 = -L / 2 if x0 is None else x0
    for k in range(n):
        t0, t1 = x0 + L * k / n, x0 + L * (k + 1) / n
        cs = [np.array(c) + u * t + v * s for t in (t0, t1) for s in (-W / 2, W / 2)]
        xs, zs = [p[0] for p in cs], [p[1] for p in cs]
        shrink = 0.25 * (max(xs) - min(xs) - (t1 - t0) * abs(u[0]) - W * abs(v[0]))
        shz = 0.25 * (max(zs) - min(zs) - (t1 - t0) * abs(u[1]) - W * abs(v[1]))
        m.collide((min(xs) + shrink, y0, min(zs) + shz, max(xs) - shrink, y0 + h, max(zs) - shz))


def cot(m, bone, name, c, ang, L=1.9, W=0.84, h=0.46, overturned=False, blanket=True, bloody=False, side=1):
    """Lit de camp (pieds, longerons, traverses, sangles, matelas de lin, oreiller, couverture de laine pliee, tete
    de lit) pose en c (centre au sol), la TETE dans la direction ang (degres, plan x-z). overturned : renverse sur le
    flanc (side = +1 / -1). Renvoie (repere, point du dessus du matelas)."""
    x, z = c
    tilt = rot(x=90.0 * side) if overturned else None
    fr = frame_yaw(c, ang, tilt, y=(W / 2 + 0.09) if overturned else 0.0)
    X0, X1 = x - L / 2, x + L / 2
    Z0, Z1 = z - W / 2, z + W / 2
    t = 0.075
    with m.prop(name):
        for i, (xa, za) in enumerate(((X0, Z0), (X1 - t, Z0), (X0, Z1 - t), (X1 - t, Z1 - t))):
            m.box(bone, "%s_pied_%d" % (name, i), xa, 0.0, za, xa + t, h - 0.14, za + t,
                  {"all": "beam_v", "+y": "end", "-y": None if not overturned else "end"}, frame=fr)
        for k, (za, zb) in enumerate(((Z0 - 0.01, Z0 + t + 0.01), (Z1 - t - 0.01, Z1 + 0.01))):
            m.box(bone, "%s_longeron_%d" % (name, k), X0, h - 0.2, za, X1, h - 0.1, zb,
                  {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        for k, xa in enumerate((X0 + t, X1 - 2 * t)):
            m.box(bone, "%s_traverse_%d" % (name, k), xa, h - 0.19, Z0 + t, xa + t, h - 0.11, Z1 - t,
                  {"all": "beam_h", "+z": "end", "-z": "end"}, frame=fr)
        m.box(bone, name + "_matelas", X0 + 0.03, h - 0.14, Z0 + 0.04, X1 - (0.005 if overturned else 0.03), h + 0.04,
              Z1 - 0.04, "linen", frame=fr)
        m.box(bone, name + "_oreiller", X1 - 0.42, h + 0.04, Z0 + 0.12, X1 - 0.1, h + 0.13, Z1 - 0.12, "linen",
              frame=fr)
        if blanket:
            m.box(bone, name + "_couverture", X0 + 0.02, h + 0.04, Z0 + 0.03, X0 + L * 0.58, h + 0.085, Z1 - 0.03,
                  {"all": "blanket", "-y": None}, frame=fr)
            m.box(bone, name + "_couverture_pli", X0 + L * 0.5, h + 0.085, Z0 + 0.05, X0 + L * 0.6, h + 0.13,
                  Z1 - 0.05, "blanket", frame=fr)
        m.box(bone, name + "_tete", X1 - 0.02, 0.0, Z0 + 0.04, X1 + 0.07, h + 0.3, Z1 - 0.04,
              {"all": "planks_v", "-y": None if not overturned else "end"}, frame=fr)
    top = fr.apply(np.array([x, h + 0.05, z]))
    return fr, top


def bench(m, bone, name, c, ang, L=1.25, W=0.32, h=0.46, overturned=False):
    """Banc de camp (assise de planche epaisse, deux pieds en A, entretoise) pose en c, long selon ang ; renvoie les
    centres (monde) de ses deux places."""
    x, z = c
    fr = frame_yaw(c, ang, rot(x=90.0) if overturned else None, y=(W / 2 + 0.09) if overturned else 0.0)
    with m.prop(name):
        m.box(bone, name + "_assise", x - L / 2, h - 0.07, z - W / 2, x + L / 2, h, z + W / 2,
              {"all": "planks", "+x": "end", "-x": "end"}, frame=fr)
        for k, xa in enumerate((x - L / 2 + 0.12, x + L / 2 - 0.2)):
            m.box(bone, "%s_pied_%d" % (name, k), xa, 0.0, z - W / 2 + 0.04, xa + 0.08, h - 0.07, z + W / 2 - 0.04,
                  {"all": "planks_v", "-y": None if not overturned else "end", "+y": None}, frame=fr)
    return [fr.apply(np.array([x + s * L / 4, h, z])) for s in (-1, 1)]


def stretcher(m, bone, name, c, ang, y=0.0, L=2.05, W=0.62, frame=None, bloody=True):
    """Brancard : deux hampes a poignees, toile de lin tendue (taches), deux barres d'ecartement, pose a la hauteur y
    (sol ou treteaux) ; long selon ang."""
    x, z = c
    fr = frame or frame_yaw(c, ang, y=0.0)
    with m.prop(name):
        for s in (-1, 1):
            m.box(bone, "%s_hampe_%d" % (name, s > 0), x - L / 2, y + 0.06, z + s * W / 2 - 0.035, x + L / 2,
                  y + 0.13, z + s * W / 2 + 0.035, {"all": "shaft", "+x": "end", "-x": "end"}, frame=fr)
        m.box(bone, name + "_toile", x - L / 2 + 0.3, y + 0.1, z - W / 2 - 0.02, x + L / 2 - 0.3, y + 0.15,
              z + W / 2 + 0.02, "linen", frame=fr)
        for k, xa in enumerate((x - L / 2 + 0.24, x + L / 2 - 0.3)):
            m.box(bone, "%s_barre_%d" % (name, k), xa, y + 0.035, z - W / 2 + 0.04, xa + 0.06, y + 0.12,
                  z + W / 2 - 0.04, {"all": "iron_s"}, frame=fr)
            if y < 0.05:
                for s in (-1, 1):
                    m.box(bone, "%s_patin_%d_%d" % (name, k, s > 0), xa - 0.02, 0.0, z + s * W / 2 - 0.03, xa + 0.08,
                          y + 0.075, z + s * W / 2 + 0.03, "iron_s", frame=fr)
    return fr


def trestle(m, bone, name, c, ang, h, W=0.7):
    """Treteau (poutre et deux paires de pieds ecartes)."""
    x, z = c
    fr = frame_yaw(c, ang)
    with m.prop(name):
        m.box(bone, name + "_poutre", x - 0.06, h - 0.1, z - W / 2, x + 0.06, h, z + W / 2,
              {"all": "beam_h", "+z": "end", "-z": "end"}, frame=fr)
        for s in (-1, 1):
            m.box(bone, "%s_pied_%d" % (name, s > 0), x - 0.04, 0.0, z + s * (W / 2 - 0.1) - 0.04, x + 0.04,
                  h - 0.1, z + s * (W / 2 - 0.1) + 0.04, {"all": "beam_v", "-y": None, "+y": "end"}, frame=fr)
    return fr


def vial(m, bone, name, pos, kind="r", h=0.15, w=0.07, frame=None, lying=False):
    """Fiole de verre bouchee (liquide rouge de soin, vert, bleu) ; couchee si lying."""
    x, y, z = pos
    mat = {"all": "vial_" + kind, "+y": "end", "-y": None if not lying else "end"}
    if lying:                                    # couchee au sol (sans rotation : rien de parallele au sol pres de lui)
        with m.prop(name):
            return m.box(bone, name, x - h / 2, 0.0, z - w / 2, x + h / 2, w, z + w / 2, {"all": "vial_" + kind})
    with m.prop(name):
        return m.box(bone, name, x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2, mat, frame=frame)


def bandage_roll(m, bone, name, pos, r=0.06, L=0.15, yaw=0.0):
    """Rouleau de bandage couche (lin)."""
    x, y, z = pos
    return m.box(bone, name, x - L / 2, y, z - r, x + L / 2, y + 2 * r, z + r, "linen", rot=rot(y=yaw))


def herbs(m, bone, k, hook, L=0.42):
    """Bouquet d'herbes sechees pendu (deux plans croises dans un os sway_k, pivot au crochet)."""
    x, y, z = hook
    b = m.bone("sway_%d" % k, bone, pivot=(x, y, z))
    for i, a in enumerate((25.0, 115.0)):
        ar = math.radians(a)
        m.sprite(b, "herbes_%d_%d" % (k, i), (x, y - L / 2, z), L * 0.62, L, basis((math.cos(ar), 0, -math.sin(ar)),
                                                                                   (0, 1, 0)), "cut_herb", flip=bool(i))
    return b



def guy(m, name, a, b, stake_yaw=0.0, sag=0.03, n=4):
    """Hauban de corde de a (point d'attache) au piquet b (au sol)."""
    rope_line(m, m.detail, name, a, (b[0], 0.13, b[2]), th=1.5 * P, sag=sag, n=n)
    stake(m, m.detail, "piquet_" + name, b[0], b[2], yaw=stake_yaw)


def broken_pole(m, bone, name, x, z, h, w=0.16, lean=(0.0, 0.0), top_to=None, mat="beam"):
    """Poteau casse : moignon debout jusqu'a h (bout eclate), partie haute couchee jusqu'a top_to (ou rien)."""
    m.beam(bone, name, x - w / 2, 0.0, z - w / 2, x + w / 2, h, z + w / 2)
    for k, (dx, dz, dh) in enumerate(((-0.3, -0.25, 0.09), (0.25, 0.2, 0.05), (0.1, -0.3, 0.12))):
        m.box(m.detail, "%s_eclat_%d" % (name, k), x + dx * w - 0.025, h - 0.01, z + dz * w - 0.025, x + dx * w + 0.025,
              h + dh, z + dz * w + 0.025, {"all": "beam_v", "+y": "end"})
    if top_to is not None:
        lift = 0.72 * w * 0.95 + 0.012                  # partie couchee : jamais sous le sol, quelle que soit sa pente
        a, b = ((p[0], max(p[1], lift), p[2]) for p in top_to)
        rod(m, bone, name + "_haut", a, b, w=w * 0.95, mat="beam_h")


def lantern_down(m, bone, name, pos, ang=30.0):
    """Lanterne renversee au sol, eteinte (fer, vitre sombre)."""
    x, y, z = pos
    with m.prop(name):
        R = rot(z=88.0, y=ang)
        m.box(bone, name + "_corps", x - 0.13, 0.0, z - 0.13, x + 0.13, 0.36, z + 0.13,
              {"all": "iron_s", "+x": "glow_lantern", "-x": "glow_lantern"}, rot=R)
        m.box(bone, name + "_toit", x + 0.18, 0.0, z - 0.16, x + 0.3, 0.32, z + 0.16, "iron", rot=R)


def prop_collide(m, prop, shrink=0.04, hmax=None):
    """Collision = boite englobante (monde) des boites de l'objet prop, retrecie de shrink (objet renverse)."""
    cs = []
    for b in m.boxes:
        if b.prop == prop:
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1):
                        q = np.array([(b.lo, b.hi)[i][0], (b.lo, b.hi)[j][1], (b.lo, b.hi)[k][2]])
                        cs.append(b.frame.apply(q) if b.frame is not None else q)
    cs = np.array(cs)
    lo, hi = cs.min(0), cs.max(0)
    m.collide((lo[0] + shrink, 0.0, lo[2] + shrink, hi[0] - shrink, min(hi[1], hmax or 9), hi[2] - shrink))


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



BAKE_PLANES = tuple(n for n in MATERIALS if (n.endswith("_in") or n.startswith(("cut_cone_up_i", "cut_cone_lo_i",
                                                                                    "cut_bwall_i", "cut_mcurtain")))) + (
    "cut_patch_dirt", "cut_patch_straw", "cut_patch_floor")


def _wpoints(b, key, ii, jj):
    """Points (monde) d'une face aux coordonnees texel (ii, jj) a 16 px / bloc, et sa normale monde."""
    pts = _face_points(b, key, ii, jj)
    k, s = fd._axis(key)
    n = np.zeros(3)
    n[k] = s
    if b.frame is not None:
        pts = np.array([b.frame.apply(q) for q in pts])
        n = b.frame.Rw() @ n
    return pts, n


def bake(m, sources, threshold=0.06, verbose=True):
    """Faux eclairage cuit (degrade orange chaud autour des lanternes) peint dans la zone de la decoration, dans les
    SIX atlas (meme emplacement, chacun depuis son materiau de base) :
    - faces pleines des boites du repere monde (tables, caisses, poteaux...) : pastille a 16 px / bloc ;
    - PLANS des tissus et sols vus du dedans (BAKE_PLANES : parois et doublures sombres, sol de terre et dallage,
      nappes, tapis, croix du fond), reperes tournes compris : pastille a la resolution de leur image (sous-rectangle,
      miroir resolu), ALPHA RECOPIE tel quel (memes decoupes dans les six atlas), eclairee des deux cotes.
    Hors detail et cubes glow."""
    if m.name not in ZONES:
        return 0
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy, ZONE_W, ZONE_H = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if b.name.startswith("glow") or "detail" in [x.name for x in _chain(b.bone)]:
            continue
        if b.plane is not None:
            key = "+" + "xyz"[b.plane]
            spec = b.faces[key]
            if spec is None or spec[1] != "stretch" or spec[0] not in BAKE_PLANES:
                continue
            U, Vv, RW, RH = A.regions[spec[0]]
            fu0, fv0, fu1, fv1 = b.sub or (0, 0, 1, 1)
            u0, v0, u1, v1 = U + fu0 * RW, Vv + fv0 * RH, U + fu1 * RW, Vv + fv1 * RH
            if b.flip:
                u0, u1 = u1, u0
            if b.vflip:
                v0, v1 = v1, v0
            W, H = max(1, int(round(abs(u1 - u0)))), max(1, int(round(abs(v1 - v0))))
            if W > 64 or H > min(48, ZONE_H):
                continue
            (ua, us), (va, vs) = UVAX[key]
            wu, hv = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            pts, n = _wpoints(b, key, np.linspace(0.5, wu - 0.5, 6), np.linspace(0.5, hv - 0.5, 6))
            fm = float(np.maximum(_light(pts, n, sources), _light(pts, -n, sources)).max())
            if fm >= threshold:
                cands.append((fm, b, key, W, H, wu, hv, (u0, v0, u1, v1)))
            continue
        if b.frame is not None or b.name.startswith("cut_"):
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] not in ("tile", "stretch"):
                continue
            (ua, us), (va, vs) = UVAX[key]
            wu, hv = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            W, H = int(math.ceil(wu - 1e-6)), int(math.ceil(hv - 1e-6))
            if W < 1 or H < 1 or W > 64 or H > min(40, ZONE_H):
                continue
            pts = _face_points(b, key, np.linspace(0.5, W - 0.5, min(W, 5)), np.linspace(0.5, H - 0.5, min(H, 5)))
            k, s = fd._axis(key)
            n = np.zeros(3)
            n[k] = s
            fm = float(_light(pts, n, sources).max())
            if fm >= threshold:
                cands.append((fm, b, key, W, H, wu, hv, None))
    cands.sort(key=lambda c: (-c[0], -c[4]))
    keep, area = [], 0
    for c in cands:
        if area + c[3] * c[4] <= 0.85 * ZONE_W * ZONE_H:
            keep.append(c)
            area += c[3] * c[4]
    placed = []
    x = y = rowh = 0
    for fm, b, key, W, H, wu, hv, src in sorted(keep, key=lambda c: (-c[4], -c[3])):
        if x + W > ZONE_W:
            x, y, rowh = 0, y + rowh, 0
        if y + H > ZONE_H:
            continue
        placed.append((b, key, W, H, wu, hv, src, zx + x, zy + y))
        x += W
        rowh = max(rowh, H)
    glowc = np.array(mix(V["g"], V["gl"], 0.35), float)
    for b, key, W, H, wu, hv, src, px, py in placed:
        mat, mode = b.faces[key]
        ii, jj = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
        if src is not None:                      # plan : pastille a la resolution de l'image, alpha recopie
            u0, v0, u1, v1 = src
            fu, fv = ii.ravel() / W, jj.ravel() / H
            pts, n = _wpoints(b, key, fu * wu, fv * hv)
            f = np.maximum(_light(pts, n, sources), _light(pts, -n, sources))[:, None] ** 0.8
            su = np.clip(np.floor(u0 + fu * (u1 - u0)), min(u0, u1), max(u0, u1) - 1).astype(int)
            sv = np.clip(np.floor(v0 + fv * (v1 - v0)), min(v0, v1), max(v0, v1) - 1).astype(int)
            labs = A.base_label[sv, su]
            for v in VARIANTS + (GREY,):
                base = A.base[v][sv, su].astype(float)
                col = base[:, :3] * (1 - 0.35 * f) + glowc * (0.7 * f)
                if v == GREY:
                    col = _grey_tinted(col, labs)
                A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
                A.arr[v][py:py + H, px:px + W, 3] = base[:, 3].reshape(H, W).astype(np.uint8)
            A.label[py:py + H, px:px + W] = labs.reshape(H, W)
            continue
        U, Vv, RW, RH = A.regions[mat]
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
        labs = A.base_label[Vv + tv, U + tu]
        for v in VARIANTS + (GREY,):
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 - 0.35 * f) + glowc * (0.7 * f)
            if v == GREY:
                col = _grey_tinted(col, labs)
            A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            A.arr[v][py:py + H, px:px + W, 3] = 255
        A.label[py:py + H, px:px + W] = labs.reshape(H, W)
    for b, key, W, H, wu, hv, src, px, py in placed:
        b.faces[key] = ((px, py, W, H) if src is not None else (px, py, wu, hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees dont %d plans (%d candidates)" % (
            len(placed), sum(1 for p_ in placed if p_[6] is not None), len(cands)))
    return len(placed)


def _swords_clean(p, cx0, y0):
    """Embleme d'epees croisees net (pointes en haut) pour une image de 20 px de large : lames de 3 px sur 10 rangs (fil
    clair, plat, ombre ; pointe d'un px), garde perpendiculaire de 3 px sur 2 rangs, fusee de cuir, pommeau 2 x 2, contour
    sombre de 1 px ; la seconde epee (miroir) passe devant la premiere, son contour la detache. cx0 = colonne de la
    pointe de l'epee de gauche, y0 = rangee des pointes."""
    w = p.w
    edge = mix(F["dd"], (8, 5, 3), 0.55)
    grip = mix(F["eh_d"], (40, 24, 12), 0.6)

    def sword(mirror):
        px = {}

        def put(i, j, c):
            if mirror:
                i = w - 1 - i
            px[(i, j)] = c
        for t in range(10):                                  # lame
            c, j = cx0 + t, y0 + t
            if t == 0:
                put(c, j, F["e_l"])
                continue
            put(c - 1, j, F["e_l"])
            put(c, j, F["e"])
            put(c + 1, j, F["e_d"])
        gc, gj = cx0 + 10, y0 + 10                          # garde : 3 px en travers, 2 rangs
        for k in range(-1, 2):
            put(gc + k, gj - k, F["eh"])
            put(gc + k + 1, gj - k, F["eh_d"])
        put(cx0 + 11, y0 + 11, grip)                         # fusee
        pc, pj = cx0 + 12, y0 + 12                           # pommeau
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            put(pc + di, pj + dj, F["eh"] if (di, dj) == (0, 0) else F["eh_d"])
        return px
    for mirror in (False, True):
        px = sword(mirror)
        for (i, j) in list(px):
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (i + di, j + dj)
                if q not in px and p.alpha(*q):
                    p.put(q[0], q[1], edge)
        for (i, j), c in px.items():
            if p.alpha(i, j):
                p.put(i, j, p.jit(c, 3))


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


def audit(model, tex, required=(), verbose=True, max_cubes=900):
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
    if np.any(hi - lo > MAX_SIZE):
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
    """Audit complet sur CHACUN des 7 atlas (6 couleurs + gris de faction ; texs = {variante: tableau RGBA}) +
    controle que tous ont la meme couche alpha (memes decoupes). rep["defects"] = somme."""
    rep = {"per": {}}
    total = 0
    keys = [k for k in VARIANTS + (GREY,) if k in texs]
    for v in keys:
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
    a0 = texs[keys[0]][..., 3]
    diff_alpha = [v for v in keys[1:] if not np.array_equal(texs[v][..., 3], a0)]
    if diff_alpha:
        print("  AUDIT: couche alpha differente pour %s" % diff_alpha)
    total += len(diff_alpha)
    r0 = rep["per"][keys[0]]
    rep.update(cubes=r0["cubes"], anim=r0["anim"], fx=r0["fx"], bounds=r0["bounds"], contract=r0["contract"],
               defects=total, atlases=len(keys))
    if verbose:
        print("  AUDIT %s: cubes=%d anim=%s fx=%s" % (model["name"], rep["cubes"], rep["anim"], rep["fx"]))
        print("  AUDIT %s (%d atlas) DEFAUTS = %d" % (model["name"], len(keys), total))
    return rep


# ---------------------------------------------------------------- factions : composition (palettes generiques)
def _emblem_shape(kind, n=32):
    """Blason GENERIQUE provisoire (section E du brief) : forme simple n x n (masque booleen)."""
    im = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(im)
    c = n / 2
    if kind == "croix":
        dr.rectangle([c - 3, 4, c + 2, n - 5], fill=255)
        dr.rectangle([5, c - 5, n - 6, c], fill=255)
    elif kind == "chevron":
        dr.polygon([(3, n - 7), (c, 7), (n - 3, n - 7), (n - 10, n - 7), (c, 17), (10, n - 7)], fill=255)
    elif kind == "etoile":
        dr.polygon([(c + (13 if k % 2 == 0 else 5.5) * math.cos(-math.pi / 2 + k * math.pi / 5),
                     c + 1 + (13 if k % 2 == 0 else 5.5) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)],
                   fill=255)
    elif kind == "tour":
        dr.rectangle([9, 11, n - 10, n - 4], fill=255)
        for x in (7, 14, 21):
            dr.rectangle([x, 4, x + 3, 11], fill=255)
        dr.rectangle([c - 2, n - 11, c + 1, n - 4], fill=0)
    elif kind == "soleil":
        dr.ellipse([c - 7, c - 7, c + 6, c + 6], fill=255)
        for k in range(8):
            a = k * math.pi / 4
            dr.line([(c + 9 * math.cos(a), c + 9 * math.sin(a)), (c + 14 * math.cos(a), c + 14 * math.sin(a))],
                    fill=255, width=3)
    elif kind == "vague":
        for row in (10, 19):
            dr.line([(x, row + 3 * math.sin(x * 0.45)) for x in range(3, n - 3)], fill=255, width=4)
    elif kind == "couronne":
        dr.polygon([(5, n - 9), (5, 10), (11, 17), (c, 6), (n - 11, 17), (n - 5, 10), (n - 5, n - 9)], fill=255)
        dr.rectangle([5, n - 9, n - 5, n - 5], fill=255)
    return np.array(im) > 127


def _reddish(c):
    r, g, b = (x / 255.0 for x in c)
    mx, mn = max(r, g, b), min(r, g, b)
    if mx < 0.2 or mx - mn < 0.35 * mx or mx != r:
        return False
    return -25.0 <= ((g - b) / (mx - mn)) * 60.0 <= 25.0


def compose_faction(A, key):
    """Texture d'une faction a partir de l'atlas gris et du masque (recette de l'en-tete) avec la palette et le
    blason GENERIQUES de la section E : teinte multiplicative, croix magenta blanche si la principale est rouge,
    blason dans chaque emplacement jaune (couleur du galon, contour sombre)."""
    main, sec, trim, emb = FACTIONS[key]
    g = A.arr[GREY].astype(float)
    lab = A.label
    out = g.copy()
    for lbl, col in ((LBL_MAIN, main), (LBL_SEC, sec), (LBL_TRIM, trim), (LBL_EMB, main)):
        msk = lab == lbl
        out[msk, :3] = g[msk, :3] * np.array(rgb(col), float) / 255.0
    if _reddish(rgb(main)):
        msk = lab == LBL_CROSS
        t = np.clip((_lum(g[msk]) - 40.0) / 110.0, 0, 1)[:, None]
        out[msk, :3] = np.array(V["canvas_d"], float) * (1 - t) + np.array(V["mx_w"], float) * t
    shape = _emblem_shape(emb)
    tc = np.array(rgb(trim), float)
    tl = np.array(mix(rgb(trim), (255, 250, 230), 0.35), float)
    edge = np.array(mix(rgb(trim), (10, 8, 6), 0.75), float)
    for u0, v0, u1, v1 in EMBLEMS:
        w, h = u1 - u0, v1 - v0
        s = shape[np.ix_(np.arange(h) * 32 // h, np.arange(w) * 32 // w)]
        e = np.zeros_like(s)
        e[1:, :] |= s[:-1, :]
        e[:-1, :] |= s[1:, :]
        e[:, 1:] |= s[:, :-1]
        e[:, :-1] |= s[:, 1:]
        e &= ~s
        ok = (A.arr[GREY][v0:v1, u0:u1, 3] > 0) & (lab[v0:v1, u0:u1] == LBL_EMB)
        reg = out[v0:v1, u0:u1]
        top = np.zeros_like(s)
        top[1:, :] = s[1:, :] & ~s[:-1, :]
        reg[s & ok, :3] = tc
        reg[top & ok, :3] = tl
        reg[e & ok, :3] = edge
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def all_textures(A):
    """Les 13 textures (6 atlas fixes + 7 factions composees) et l'atlas gris brut."""
    t = {v: A.arr[v] for v in VARIANTS}
    for k in FACTION_KEYS:
        t[k] = compose_faction(A, k)
    t[GREY] = A.arr[GREY]
    return t


# ---------------------------------------------------------------- rendus : planche, coupe, marche
def render_faces(faces, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30)):
    qs = [(f["corners"], f["uvs"], f["glow"], 0) for f in faces]
    return DL.render(qs, np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cut_faces(model, ycut=2.45, drop=(), keep=("sway_", "flicker_")):
    """Faces d'une vue en COUPE : sans les faces au-dessus de ycut (toit), sauf les os keep (lanternes), et sans les
    elements dont le nom commence par un prefixe de drop (parois du cote de la camera)."""
    out = []
    for f in DA.faces_of(model):
        if any(f["el"].startswith(d) or f["el"].startswith("cut_" + d) for d in drop):
            continue
        if f["corners"][:, 1].mean() > ycut and not any(c.startswith(keep) for c in f["chain"]):
            continue
        out.append(f)
    return out


def board(model, name, texs, main_variant=REF_VARIANT, yaw=-20.0, pitch=26.0, label="", zoom=0.62, cut=None):
    """Rendu 3/4 (main_variant) + coupe de l'interieur (cut = (ycut, prefixes)), les 13 variantes en 3/4 (6 couleurs,
    atlas gris brut, 7 factions generiques), puis face / profil / dos / dessus / nuit. <scratchpad>/out141/<name>_cmp.png"""
    BW, BH = 760, 500
    cm = cam(model, yaw, pitch, zoom=zoom)
    main = render(model, texs[main_variant], BW, BH, **cm)
    if cut:
        fs = cut_faces(model, cut[0], cut[1])
        cc = cam(model, yaw + 10, 48, zoom=zoom * 0.95)
        inner = render_faces(fs, texs[main_variant], BW, BH, **cc)
    else:
        inner = Image.new("RGB", (BW, BH), (26, 24, 30))
    Ws, Hs = 214, 160
    row1 = [(v, render(model, texs[v], Ws, Hs, **cm)) for v in VARIANTS + (GREY,)]
    row2 = [(v, render(model, texs[v], Ws, Hs, **cm)) for v in FACTION_KEYS]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.6
    tv = texs[main_variant]
    row3 = [("face ortho", render(model, tv, Ws, Hs, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
            ("profil droit", render(model, tv, Ws, Hs, eye=(40, c[1], c[2]), target=tuple(c), ortho=span)),
            ("3/4 gauche", render(model, tv, Ws, Hs, **cam(model, 35, 22, zoom=zoom))),
            ("3/4 dos", render(model, tv, Ws, Hs, **cam(model, 160, 22, zoom=zoom))),
            ("dessus", render(model, tv, Ws, Hs, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span)),
            ("nuit", Image.fromarray((np.asarray(render(model, texs[REF_VARIANT], Ws, Hs, **cm)).astype(float)
                                      * 0.45).astype(np.uint8))),
            ("faction1 dos", render(model, texs["faction1"], Ws, Hs, **cam(model, 160, 22, zoom=zoom)))]
    Wt = 7 * (Ws + 6) + 10
    sh = Image.new("RGB", (max(Wt, 2 * BW + 24), 24 + BH + 3 * (Hs + 22) + 10), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s  (rendu : %s ; a droite : coupe de l'interieur)" % (name, label, main_variant),
            fill=(240, 230, 210))
    sh.paste(main, (8, 24))
    sh.paste(inner, (16 + BW, 24))
    y = 24 + BH + 4
    for row in (row1, row2, row3):
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (Ws + 6), y + 14))
            dr.text((12 + k * (Ws + 6), y + 1), t, fill=(235, 225, 200))
        y += Hs + 22
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(OUT, exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


def _headroom(model, xs, zs, ymin=1.95, skip=("sway_", "flicker_", "fx_", "wave_")):
    """Hauteur libre : pour chaque point (x, z) de la grille, le y le plus bas (> ymin) d'une face du modele au-dessus
    (rayon vertical) ; inf s'il n'y a rien. Lanternes, flammes et fanions ignores."""
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    best = np.full(X.shape, np.inf)
    for f in DA.faces_of(model):
        if any(c.startswith(skip) for c in f["chain"]):
            continue
        c = f["corners"]
        n = np.cross(c[1] - c[0], c[3] - c[0])
        if abs(n[1]) < 1e-6 * max(1e-9, np.linalg.norm(n)) or c[:, 1].max() <= ymin:
            continue
        x0, x1, z0, z1 = c[:, 0].min(), c[:, 0].max(), c[:, 2].min(), c[:, 2].max()
        sel = (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
        if not sel.any():
            continue
        px, pz = X[sel], Z[sel]
        crs = np.array([(c[(k + 1) % 4][0] - c[k][0]) * (pz - c[k][2]) - (c[(k + 1) % 4][2] - c[k][2]) * (px - c[k][0])
                        for k in range(4)])
        inside = np.all(crs >= -1e-9, 0) | np.all(crs <= 1e-9, 0)
        y = c[0][1] - (n[0] * (px - c[0][0]) + n[2] * (pz - c[0][2])) / n[1]
        y = np.where(inside & (y > ymin), y, np.inf)
        cur = best[sel]
        best[sel] = np.minimum(cur, y)
    return best


def walk_report(model, colliders, name, inside, points=(), aisle=None, door=None, Q=8):
    """Simulation de marche sur les boites de collision (grille de 1/Q bloc ; joueur 0.6 x 1.8 = FOOT x HEAD voxels ;
    marche : monte <= 0.5 bloc, descend librement) depuis le sol dehors (bord de la grille), et hauteur libre sous la
    toile. inside(x, z) -> bool : interieur de la tente ; points = [(etiquette, x, z)] a atteindre (cote des lits,
    devant les sieges, places des PNJ) ; aisle(x, z) -> bool : allees (hauteur libre >= 2.6 exigee) ; door = (x0, z0,
    x1, z1) : passage de l'entree. Ecrit <scratchpad>/out141/<name>_marche.png ; renvoie le rapport."""
    FOOT, HEAD, UP = int(math.ceil(0.6 * Q)), int(math.ceil(1.8 * Q)), int(0.6 * Q)
    cols = np.array(colliders, float).reshape(-1, 6) if len(colliders) else np.zeros((0, 6))
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo = np.floor(np.minimum(pts.min(0), cols[:, :3].min(0) if len(cols) else pts.min(0))) - 2
    hi = np.ceil(np.maximum(pts.max(0), cols[:, 3:].max(0) if len(cols) else pts.max(0))) + 2
    lo[1], hi[1] = 0, 4
    sh = ((hi - lo) * Q).astype(int)
    S = np.zeros(sh, bool)
    for b in cols:
        a = np.floor((b[:3] - lo) * Q + 1e-6).astype(int)
        c = np.ceil((b[3:] - lo) * Q - 1e-6).astype(int)
        a = np.maximum(a, 0)
        c = np.minimum(c, sh)
        if (c > a).all():
            S[a[0]:c[0], a[1]:c[1], a[2]:c[2]] = True
    X, Y, Z = S.shape
    occ = np.zeros((X - FOOT + 1, Y, Z - FOOT + 1), bool)
    for dx in range(FOOT):
        for dz in range(FOOT):
            occ |= S[dx:X - FOOT + 1 + dx, :, dz:Z - FOOT + 1 + dz]
    clear = np.ones_like(occ)
    for dy in range(HEAD):
        s2 = np.zeros_like(occ)
        s2[:, :Y - dy, :] = occ[:, dy:, :]
        clear &= ~s2
    sup = np.zeros_like(occ)
    sup[:, 1:, :] = occ[:, :-1, :]
    sup[:, 0, :] = True
    stand = clear & sup
    from collections import deque
    XX, YY, ZZ = stand.shape
    seen = np.zeros_like(stand)
    dq = deque()
    for x in range(XX):
        for z in (0, ZZ - 1):
            if stand[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    for z in range(ZZ):
        for x in (0, XX - 1):
            if stand[x, 0, z] and not seen[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    while dq:
        x, y, z = dq.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < XX and 0 <= nz < ZZ):
                continue
            for ny in range(min(YY - 1, y + UP), -1, -1):
                if ny > y and not clear[x, ny, z]:
                    continue
                if stand[nx, ny, nz] and not seen[nx, ny, nz]:
                    if ny < y and not all(clear[nx, k, nz] for k in range(ny, y + 1)):
                        continue
                    seen[nx, ny, nz] = True
                    dq.append((nx, ny, nz))
    walk = seen[:, 0, :]                   # (x, z) de coin du pied -> atteignable au sol
    standxz = stand[:, 0, :]               # libre au sol (le dessus des meubles ne compte pas)
    cx = lo[0] + (np.arange(XX) + FOOT / 2) / Q   # centre du joueur
    cz = lo[2] + (np.arange(ZZ) + FOOT / 2) / Q
    CX, CZ = np.meshgrid(cx, cz, indexing="ij")
    ins = np.vectorize(inside)(CX, CZ)
    free_in = ins & standxz
    reach_in = ins & walk
    head = _headroom(model, cx, cz)
    rep = {"interior_free": int(free_in.sum()), "interior_reach": int(reach_in.sum())}
    rep["reach_pct"] = 100.0 * rep["interior_reach"] / max(1, rep["interior_free"])
    if aisle is not None:
        ais = np.vectorize(aisle)(CX, CZ) & reach_in
        hr = head[ais]
        rep["aisle_cells"] = int(ais.sum())
        rep["aisle_head_min"] = float(hr.min()) if hr.size else float("nan")
        rep["aisle_low"] = int((hr < 2.6).sum())
    if door is not None:
        x0, z0, x1, z1 = door
        dsel = (CX >= x0) & (CX <= x1) & (CZ >= z0) & (CZ <= z1)
        rep["door_reach"] = int((dsel & walk).sum())
        rep["door_cells"] = int(dsel.sum())
        rep["door_head_min"] = float(head[dsel & walk].min()) if (dsel & walk).any() else float("nan")
        cols_ok = [(dsel[:, k] & walk[:, k]).sum() for k in range(ZZ) if dsel[:, k].any()]
        rep["door_width"] = (min(cols_ok) + FOOT - 1) / Q if cols_ok else 0.0
    res = []
    for lab_, x, z in points:
        ix, iz = int(round((x - lo[0]) * Q - FOOT / 2)), int(round((z - lo[2]) * Q - FOOT / 2))
        ok = False
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if 0 <= ix + dx < XX and 0 <= iz + dz < ZZ and walk[ix + dx, iz + dz]:
                    ok = True
        res.append((lab_, round(x, 2), round(z, 2), ok))
    rep["points"] = res
    rep["points_ok"] = sum(1 for r in res if r[3])
    # image : vue de dessus
    sc = 6
    img = np.zeros((ZZ * sc // 1, XX * sc // 1, 3), np.uint8)
    base = np.zeros((XX, ZZ, 3), np.uint8)
    base[...] = (40, 40, 44)
    base[ins] = (70, 60, 50)
    base[reach_in] = (60, 150, 70)
    if aisle is not None:
        base[ais] = (90, 190, 100)
        base[ais & (head < 2.6)] = (230, 140, 40)
    base[ins & standxz & ~walk] = (200, 50, 50)
    base[~ins & walk] = (52, 90, 56)
    h2 = FOOT // 2
    occ2 = S[h2:h2 + XX, :HEAD, h2:h2 + ZZ].any(1)
    base[occ2] = (150, 150, 160)
    img = np.repeat(np.repeat(base.transpose(1, 0, 2), sc, 0), sc, 1)
    im = Image.fromarray(img[::-1, :, :] if False else img)
    dr = ImageDraw.Draw(im)
    for lab_, x, z, ok in res:
        px, pz = (x - lo[0]) * Q * sc, (z - lo[2]) * Q * sc
        dr.ellipse([px - 6, pz - 6, px + 6, pz + 6], outline=(255, 255, 255) if ok else (255, 0, 0), width=2)
        dr.text((px + 7, pz - 6), lab_, fill=(255, 255, 255))
    txt = ("%s : interieur libre atteint a pied %.0f%% ; points %d/%d ; allee : hauteur libre min %.2f (%d cases < 2.6) ;"
           " entree : largeur %.2f, hauteur %.2f" % (name, rep["reach_pct"], rep["points_ok"], len(res),
                                                    rep.get("aisle_head_min", float("nan")), rep.get("aisle_low", -1),
                                                    rep.get("door_width", 0.0), rep.get("door_head_min", float("nan"))))
    W2 = max(im.width, 900)
    out = Image.new("RGB", (W2, im.height + 40), (18, 16, 20))
    out.paste(im, (0, 40))
    d2 = ImageDraw.Draw(out)
    d2.text((6, 4), txt, fill=(240, 230, 210))
    d2.text((6, 20), "vert = atteint a pied, vert clair = allee, orange = allee sous 2.6, rouge = libre mais inatteignable, "
                     "gris = collisions ; +z (avant) en bas", fill=(200, 200, 200))
    p = os.path.join(OUT, "%s_marche.png" % name)
    out.save(p)
    print("  MARCHE", txt)
    print("  marche:", p)
    rep["text"] = txt
    rep["image"] = p
    return rep


# ---------------------------------------------------------------- finition
def finish(m, light=0, required=(), sources=(), yaw=-20.0, pitch=26.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", zoom=0.62, icon_zoom=0.62, max_cubes=900, main_variant=REF_VARIANT, jiggle=14,
           cut=None, walk=None):
    """resolve + trous + lumiere cuite + export (.bbmodel x2) + 13 descripteurs + 13 icones + audit des 7 atlas +
    planche (+ coupe) + simulation de marche (walk = dict d'arguments de walk_report)."""
    m.resolve_all(verbose=verbose)
    fix_holes(m)
    jiggle_holes(m, passes=jiggle)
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
    texs = all_textures(A)
    if write:
        for v in ALL_VARIANTS:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s.png" % (ATLAS, v if v in VARIANTS else GREY),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP,
                    "variant": v,
                    "seats": m.seats,
                    "beds": m.beds,
                    "npc": m.npcs}
            if v in FACTION_KEYS:
                data["faction"] = {"mask": MASK_PATH, "emblems": sorted(EMBLEMS), "tint": "multiply",
                                   "cross": "magenta"}
            p = os.path.join(ASSETS, "bataille/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, texs[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d, %d sieges, %d lits, %d PNJ" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light, len(m.seats), len(m.beds), len(m.npcs)))
    rep = audit_all(model, texs, required, verbose=True, max_cubes=max_cubes)
    rep["size"] = (ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2])
    rep["counts"] = (len(m.seats), len(m.beds), len(m.npcs))
    board(model, m.name, texs, main_variant=main_variant, yaw=yaw, pitch=pitch, zoom=zoom, cut=cut,
          label=label or ("audit (7 atlas) : %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    if walk is not None:
        rep["walk"] = walk_report(model, m.colliders, m.name, **walk)
    return model, rep


GENERATORS = ("tente_medicale", "tente_soldats")
STATES = ("intacte", "endommagee", "detruite")


def reembed():
    """Les six modeles partagent l'atlas : chaque .bbmodel (et sa copie blockbench/) embarque l'atlas « rouge » tel
    qu'il etait a SA generation (zones de lumiere cuite des autres alors anciennes). Apres une generation du groupe,
    on y remet l'atlas final (seul le champ textures[0].source change ; geometrie et UV intactes)."""
    with open(os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, REF_VARIANT)), "rb") as f:
        src = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    for k in GENERATORS:
        for st in STATES:
            for p in (os.path.join(ASSETS, "models/entity/bataille_%s_%s.bbmodel" % (k, st)),
                      os.path.join(ROOT, "blockbench/bataille_%s_%s.bbmodel" % (k, st))):
                if not os.path.exists(p):
                    continue
                with open(p) as f:
                    model = json.load(f)
                model["textures"][0]["source"] = src
                with open(p, "w") as f:
                    json.dump(model, f, separators=(",", ":"))


if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    res = []
    for w in which:
        mod = importlib.import_module("generate_bataille_" + w)
        for st, (_model, rep) in mod.main():
            total += rep["defects"]
            res.append(("%s_%s" % (w, st), rep))
    reembed()
    for w, rep in res:
        wk = rep.get("walk", {})
        print("  %-28s %3d cubes  %d defaut(s)  %.1f x %.1f x %.1f  sieges/lits/pnj %s  marche %s" % (
            w, rep["cubes"], rep["defects"], rep["size"][0], rep["size"][1], rep["size"][2], rep["counts"],
            wk.get("text", "-").split(" : ", 1)[-1]))
    print("BATAILLE GROUPE N : DEFAUTS TOTAUX = %d" % total)
