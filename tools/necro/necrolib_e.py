"""Bibliotheque du GROUPE E des decorations necromantiques (1.37.0) : tombes et steles.

    necro_ensemble_tombes, necro_stele_necromancienne, necro_groupement_tombes, necro_tombe_effondree,
    necro_ensemble_steles, necro_tombes_niche, necro_tombe_monumentale
    (generateurs tools/necro/generate_necro_<cle>.py ; tout le groupe : python3 tools/necro/necrolib_e.py all)

Copie adaptee de tools/necro/necrolib_c.py (groupe C, 1.36.0) : meme repere, meme resolveur, meme audit, plus
    - les PLANS : cube d'epaisseur 0 a UNE seule face (le chargeur BbModel la dessine des deux cotes, twoSided),
      nommes cut_* (ou glow_cut_* pleine lumiere), texture decoupee (alpha 0 / 255) : touffes d'herbe, pousses,
      fleurs lumineuses ; jamais deux faces coplanaires opposees (fix_planes les ecarte de 1/32) ;
    - les primitives du groupe : pierre tombale a arc et cadre (tombstone), croix (cross), bougie (candle, os
      flicker_ + point fx_flame), crane 3D (skull), os epars (bone_piece), terre retournee irreguliere (ground),
      touffes (tuft) ;
    - le contrat d'animation 1.37 : os pulse_ / flicker_ (cubes glow*), points fx_ (rise smoke drip spore soul mist
      bubble flame leaf insect glint) ;
    - les petits objets TOURNES (os epars, cranes, cotes, cercueil incline : attribut grp) sont deplaces d'un bloc
      par fix_planes (pas de 1/32) quand une de leurs faces frole une face parallele ; la lumiere cuite garde la
      resolution des images etirees (faces gravees, cranes).

    import necrolib_e as ne
    m = ne.Model("necro_tombe_monumentale")
    m.box(m.root, "socle", x0, y0, z0, x1, y1, z1, "stone")     # boite alignee, coordonnees en BLOCS
    ne.candle(m, "bougie_g", x, z, h)                           # cire, meche, flamme flicker_<n>, point fx_flame_<n>
    m.plane(m.detail, "cut_herbe", "z", (x, y, z), (sx, sy), "cut_grass", yaw=33)   # plan decoupe
    ne.finish(m, light=9, ...)            # resolve + plans + trous + lumiere cuite + export + descripteurs + icones + audit

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face.

ATLAS DU GROUPE : textures/entity/necro_e_<necrotique|sang|impie|spectral>.png, 512 x 512, MEME disposition. La
pierre, les os, la terre, la cire et la mousse gardent leurs couleurs naturelles dans les 4 variantes (legere teinte :
lichen violet, sang seche, lichen vert, givre) ; changent : runes, symboles et energie des steles, flammes des niches
et des bougies, lueurs, lumiere cuite, traces des os only_<variante>_*. Texels opaques sauf les images decoupees
(cut_*) : alpha 0 hors du dessin.

QUALITE (audit(), ZERO defaut exige) : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux sens, plans
compris), cubes < 1/64 (sauf plans a une face), texels alpha hors {0, 255}, faces pleines sur texels non opaques
(sauf cut_*), trous parasites (methode de tools/forge/forge_audit.py, sans les plans ni les os detail), contrat
(os fx_* vides et de type connu, os pulse_ / flicker_ = cubes glow*, os requis, <= 400 cubes, bornes).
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
OUT = os.path.join(SCRATCH, "out137")
REFDIR = os.path.join(SCRATCH, "ref137")
GROUP = "e"
VARIANTS = ("necrotique", "sang", "impie", "spectral")
TEX = 512
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# decorations du groupe (ordre = zones de lumiere cuite) et case de la planche de reference
DECOS = ("necro_ensemble_tombes", "necro_stele_necromancienne", "necro_groupement_tombes", "necro_tombe_effondree",
         "necro_ensemble_steles", "necro_tombes_niche", "necro_tombe_monumentale")
REF_CELLS = {"necro_ensemble_tombes": "necro2_05.png", "necro_stele_necromancienne": "necro2_09.png",
             "necro_groupement_tombes": "necro2_10.png", "necro_tombe_effondree": "necro2_17.png",
             "necro_ensemble_steles": "necro2_18.png", "necro_tombes_niche": "necro2_19.png",
             "necro_tombe_monumentale": "necro2_20.png"}

# ---------------------------------------------------------------- palettes (relevees sur necro2.png)
# couleurs NATURELLES communes aux 4 variantes : pierre tombale grise-violacee, terre retournee, mousse, os, cire
_NAT = dict(stone="908290", stone_l="b8a8b4", stone_d="5e5066", mortar="3c3044",
            earth="5a4034", earth_l="785846", earth_d="31221c", pebble="7a6a78",
            moss="82962a", moss_l="b8c63e", moss_d="465418",
            bone="dccbaa", bone_l="f4e8cc", bone_d="a08a6a", socket="24181f",
            wax="ecdcb4", wax_l="fff6dc", wax_d="c0a47a", wick="2a2026",
            iron="3a3640", iron_l="5e5866", iron_d="1c1a20")
# par variante : lueur magique (g gl gd gw), flammes des bougies (fl0 coeur, fl1 corps, fl2 pointe), teinte legere
# de la pierre (tint, quantite) et de la mousse
_VAR = {
    "necrotique": dict(g="a62ee0", gl="e08cff", gd="561078", gw="fbe4ff",
                       fl0="fff6d2", fl1="ffb446", fl2="c64ee6", tint="8e5aa6", tint_k=0.5,
                       moss_k=("82962a", "b8c63e", "465418")),
    "sang": dict(g="e8201c", gl="ff7864", gd="7a0a0a", gw="ffd4c4",
                 fl0="fff0c2", fl1="ff7a2a", fl2="c01818", tint="6e1c18", tint_k=0.7,
                 moss_k=("74822a", "a4b03a", "3e4616")),
    "impie": dict(g="46e02a", gl="b0ff74", gd="1c7a12", gw="e8ffd0",
                  fl0="f4ffd2", fl1="8ee838", fl2="2a9a18", tint="7ea42a", tint_k=0.7,
                  moss_k=("8aa626", "c2dc3c", "4a5e14")),
    "spectral": dict(g="2cd2ea", gl="a4f4ff", gd="0e6688", gw="e4fdff",
                     fl0="f0ffff", fl1="76e6f4", fl2="1a86b0", tint="cdeef6", tint_k=0.6,
                     moss_k=("7a9a5a", "acd0a4", "40583a")),
}
PAL = {}
for _v in VARIANTS:
    d = {k: rgb(c) for k, c in _NAT.items()}
    for k, c in _VAR[_v].items():
        if k == "tint_k":
            d[k] = c
        elif k == "moss_k":
            d["moss"], d["moss_l"], d["moss_d"] = (rgb(x) for x in c)
        else:
            d[k] = rgb(c)
    PAL[_v] = d


# ---------------------------------------------------------------- peintres (p = fd.Painter, V = palette)
def _tint(p, V, var, amount=1.0):
    """Teinte LEGERE de variante sur la pierre : lichen violet (necrotique), sang seche en coulures (sang), lichen
    vert acide (impie), givre (spectral). Petites taches eparses : la pierre reste grise-violacee."""
    rng = p.rng
    n = int(p.w * p.h / 260 * amount * V["tint_k"])
    col = V["tint"]
    if var == "sang":
        for _ in range(max(1, n // 2)):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            L = rng.randint(2, 7)
            for dd in range(L):
                if 0 <= j + dd < p.h:
                    p.put(i, j + dd, p.jit(mix(p.get(i, j + dd), col, 0.55 if dd < L - 1 else 0.35), 4))
        return
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.choice((0, 1, 1, 2))
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r and rng.random() < 0.7:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    p.put(ii, jj, p.jit(mix(p.get(ii, jj), col, 0.55), 5))


def _cracks(p, V, n, length=(3, 8)):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(*length)):
            p.put(i % p.w, j % p.h, V["mortar"])
            if rng.random() < 0.4:
                p.put((i + 1) % p.w, j % p.h, mix(V["stone_l"], V["stone"], 0.4))
            i += rng.choice((-1, 0, 1))
            j += 1


def _moss_blobs(p, V, n, rmin=1, rmax=4):
    rng = p.rng
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.randint(rmin, rmax)
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj <= r * r + 1 and rng.random() < 0.8:
                    ii, jj = (i + di) % p.w, (j + dj) % p.h
                    c = V["moss_l"] if dj < 0 else (V["moss_d"] if dj == r else V["moss"])
                    p.put(ii, jj, p.jit(c, 7))


def _speckle(p, base, light, dark, pl=0.25, pd=0.25, cell=(2, 2), noise=5, mix_k=0.6):
    """Remplissage en amas irreguliers (pas de rayures) : cellules de taille aleatoire (1 a cell px), ton choisi
    parmi base / clair / sombre, legerement melange au voisin."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(base, noise))
    n = int(p.w * p.h / max(1, cell[0] * cell[1]) * 0.9)
    for _ in range(n):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        r = rng.random()
        c = light if r < pl else (dark if r < pl + pd else base)
        cw, ch = rng.randint(1, cell[0]), rng.randint(1, cell[1])
        for dj in range(ch):
            for di in range(cw):
                ii, jj = (i + di) % p.w, (j + dj) % p.h
                p.put(ii, jj, p.jit(mix(p.get(ii, jj), c, mix_k), noise))


def p_stone(p, V, var, moss=0.0, small=False):
    """Pierre tombale en blocs : rangees de 5-7 px, blocs de 6 a 12 px a ton propre, biseau (haut / gauche clairs,
    bas / droite sombres), joints fins, points sombres, eclats, fissures ; teinte legere de la variante."""
    rng = p.rng
    j = 0
    rows = []
    while j < p.h:
        h = min(rng.choice((3, 4, 4, 5) if small else (5, 6, 6, 7)), p.h - j)
        if p.h - j - h < (3 if small else 4):
            h = p.h - j
        rows.append((j, h))
        j += h
    joint = mix(V["mortar"], V["stone_d"], 0.35)
    for j0, h in rows:
        lens, tot = [], 0
        while tot < p.w:
            L = min(rng.choice((4, 5, 6, 7, 8) if small else (6, 7, 8, 9, 10, 12)), p.w - tot)
            if 0 < p.w - tot - L < (3 if small else 5):
                L = p.w - tot
            lens.append(L)
            tot += L
        off = rng.randrange(p.w)
        x = 0
        for L in lens:
            tone = p.jit(V["stone"], 11)
            if rng.random() < 0.2:
                tone = mix(tone, V["stone_d"], 0.22)
            elif rng.random() < 0.2:
                tone = mix(tone, V["stone_l"], 0.2)
            for dj in range(h):
                for di in range(L):
                    i = (off + x + di) % p.w
                    if dj == h - 1 or di == L - 1:
                        c = joint
                    elif dj == 0:
                        c = mix(tone, V["stone_l"], 0.5)
                    elif di == 0:
                        c = mix(tone, V["stone_l"], 0.25)
                    elif dj == h - 2 or di == L - 2:
                        c = mix(tone, V["stone_d"], 0.3)
                    else:
                        c = tone
                    p.put(i, j0 + dj, p.jit(c, 3))
            for _k in range(rng.randint(0, 2)):        # points sombres
                ci = (off + x + rng.randrange(1, max(2, L - 2))) % p.w
                p.put(ci, j0 + rng.randrange(1, max(2, h - 2)), mix(tone, V["stone_d"], 0.6))
            if rng.random() < 0.3:                     # eclat dans le bloc
                ci = (off + x + rng.randrange(1, max(2, L - 1))) % p.w
                p.put(ci, j0 + 1, V["stone_d"])
                p.put(ci, j0 + 2, joint)
            x += L
    _cracks(p, V, p.w // 16)
    if moss:
        _moss_blobs(p, V, int(p.w * p.h / 110 * moss))
    _tint(p, V, var)


def p_slab(p, V, var):
    """Pierre lisse usee (panneau en retrait des tombes, couvercle) : grain fin, taches, fissures."""
    _speckle(p, mix(V["stone"], V["stone_d"], 0.18), V["stone"], V["stone_d"], 0.3, 0.25, (3, 2), 5, 0.45)
    rng = p.rng
    for _ in range(p.w * p.h // 30):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(p.get(i, j), V["stone_d"] if rng.random() < 0.6 else V["stone_l"], 0.4))
    _cracks(p, V, p.w // 9, (4, 10))
    _tint(p, V, var)


def p_dark(p, V, var):
    """Pierre dans l'ombre (fond de fosse, interieur) : tons sombres."""
    _speckle(p, shade(V["stone_d"], 0.82), V["stone_d"], V["mortar"], 0.3, 0.3, (2, 2), 4)


def p_earth(p, V, var):
    """Terre retournee sombre : mottes 2 x 2, creux, petits cailloux mauves, radicelles, brins de mousse."""
    _speckle(p, V["earth"], V["earth_l"], V["earth_d"], 0.28, 0.3, (3, 2), 7, 0.7)
    rng = p.rng
    for _ in range(p.w * p.h // 45):            # mottes : dessus clair, dessous sombre
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        w = rng.randint(2, 4)
        for di in range(w):
            p.put((i + di) % p.w, j, mix(V["earth_l"], V["earth"], 0.3))
            p.put((i + di) % p.w, (j + 1) % p.h, V["earth"])
            p.put((i + di) % p.w, (j + 2) % p.h, V["earth_d"])
    for _ in range(p.w * p.h // 22):            # creux sombres
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["earth_d"])
    for _ in range(p.w * p.h // 70):            # cailloux mauves (2 px, arete claire)
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        c = p.jit(V["pebble"], 10)
        p.put(i, j, mix(c, V["stone_l"], 0.4))
        p.put(i + 1, j, c)
        p.put(i, j + 1, shade(c, 0.75))
        if rng.random() < 0.5:
            p.put(i + 1, j + 1, shade(c, 0.6))
    for _ in range(p.w // 10):                  # radicelles
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 7)):
            p.put(i % p.w, j % p.h, mix(V["earth_l"], V["bone_d"], 0.4))
            i += rng.choice((-1, 1))
            j += rng.choice((0, 1))
    for _ in range(p.w * p.h // 160):           # brins de mousse
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, V["moss"])
        p.put(i, j - 1, V["moss_l"])


def p_moss(p, V, var):
    _speckle(p, V["moss"], V["moss_l"], V["moss_d"], 0.3, 0.3, (2, 2), 8, 0.7)
    rng = p.rng
    for _ in range(p.w * p.h // 40):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["moss_l"], (255, 240, 120), 0.25))


def p_bone(p, V, var):
    """Os : cellules decalees, grain, fissures fines."""
    _speckle(p, V["bone"], V["bone_l"], V["bone_d"], 0.3, 0.15, (3, 2), 5, 0.45)
    rng = p.rng
    for _ in range(p.w * p.h // 26):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(p.get(i, j), V["bone_d"] if rng.random() < 0.5 else V["bone_l"], 0.35))
    for _ in range(p.w // 10):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(2, 5)):
            p.put(i % p.w, j % p.h, V["bone_d"])
            i += 1
            j += rng.choice((0, 1))


def p_iron(p, V, var):
    _speckle(p, V["iron"], V["iron_l"], V["iron_d"], 0.25, 0.25, (2, 2), 4)


def p_blood(p, V, var):
    """Sang (os only_sang_*) : rouge sombre luisant, reflets."""
    _speckle(p, rgb("7e0e0e"), rgb("c42424"), rgb("420606"), 0.25, 0.3, (2, 2), 8)
    for _ in range(p.w * p.h // 30):
        p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("e85050"))


def p_frost(p, V, var):
    """Givre (os only_spectral_*) : blanc bleute cristallin."""
    _speckle(p, rgb("cfeef6"), rgb("ffffff"), rgb("8ec6d8"), 0.35, 0.2, (2, 2), 6)
    for _ in range(p.w * p.h // 20):
        p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("a6e2f4"))


def p_slime(p, V, var):
    """Mousse toxique / bave (os only_impie_*) : vert acide, bulles claires."""
    _speckle(p, rgb("6c9e16"), rgb("b8e83c"), rgb("365a0a"), 0.3, 0.3, (2, 2), 9)
    for _ in range(p.w * p.h // 24):
        p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("dcff7a"))


def p_block(moss=False, k=1.0):
    """Pierre taillee biseautee (image etiree sur chaque face) ; moss = mousse sur le haut."""
    def paint(p, V, var):
        w, h = p.w, p.h
        base = shade(V["stone"], k)
        _speckle(p, base, shade(V["stone_l"], k), V["stone_d"], 0.25, 0.2, (2, 2), 4, 0.35)
        for i in range(w):
            p.put(i, 0, mix(V["stone_l"], (255, 255, 255), 0.08))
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
            for i in range(w):
                dd = 2 + int(2.0 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 3)
                for j in range(max(0, dd)):
                    c = V["moss_l"] if j == 0 else (V["moss_d"] if j == dd - 1 else V["moss"])
                    p.put(i, j, p.jit(c, 8))
        _tint(p, V, var, 0.6)
    return paint


# glyphes (16 colonnes) : '.' fond, 'o' relief clair, 's' ombre / contour, 'x' creux profond
G_SKULL = ["................",
           "................",
           ".....ssssss.....",
           "...ssoooooos....",
           "..sooooooooos...",
           "..soooooooooos..",
           "..soxxxooxxxos..",
           "..soxxxooxxxos..",
           "..soxxsooxxsos..",
           "..sooooxxoooos..",
           "...sooxxxxoos...",
           "....soooooos....",
           "....sxoxoxos....",
           "....soxoxoxs....",
           ".....ssssss.....",
           "................"]
G_CROSS = ["................",
           "................",
           "......xxxx......",
           "......xooxs.....",
           "......xooxs.....",
           "..xxxxxooxxxxx..",
           "..xoooooooooox..",
           "..xoooooooooox..",
           "..xxxxxooxxxxxs.",
           "...sssxooxsssss.",
           "......xooxs.....",
           "......xooxs.....",
           "......xooxs.....",
           "......xooxs.....",
           "......xxxxs.....",
           ".......ssss....."]
G_FLEUR = ["................",
           ".......xx.......",
           "......xxxx......",
           ".......xx.......",
           "..x....xx....x..",
           "..xx...xx...xx..",
           "...xxxxxxxxxx...",
           "....xxxxxxxx....",
           ".......xx.......",
           "......xxxx......",
           ".....xx..xx.....",
           ".......xx.......",
           ".......xx.......",
           "......xxxx......",
           ".......xx.......",
           "................"]


def _glyph(p, V, glyph, x0, y0, sx=1, sy=1, deep=None, relief=None, edge=None):
    """Dessine un glyphe : 'x' creux (deep), 'o' relief (relief), 's' contour (edge)."""
    for j, row in enumerate(glyph):
        for i, ch in enumerate(row):
            c = {"x": deep, "o": relief, "s": edge}.get(ch)
            if c is None:
                continue
            for dj in range(sy):
                for di in range(sx):
                    p.put(x0 + i * sx + di, y0 + j * sy + dj, p.jit(c, 3))


def p_carved(glyph, mode="skull"):
    """Pierre gravee (image etiree, 16 x 16 ou 16 x 32) : un glyphe en creux sombre / relief clair."""
    def paint(p, V, var):
        _speckle(p, mix(V["stone"], V["stone_d"], 0.12), V["stone"], V["stone_d"], 0.3, 0.2, (2, 2), 4, 0.35)
        _cracks(p, V, 1, (3, 5))
        sy = max(1, p.h // 16)
        if mode == "skull":
            _glyph(p, V, glyph, 0, (p.h - 16) // 2, deep=V["socket"], relief=mix(V["stone_l"], V["stone"], 0.35),
                   edge=shade(V["stone_d"], 0.85))
        else:          # symbole etire sur toute la hauteur du panneau
            _glyph(p, V, glyph, 0, 0, sy=sy, deep=shade(V["mortar"], 0.8), relief=V["stone_d"],
                   edge=mix(V["stone_l"], V["stone"], 0.3))
        _tint(p, V, var, 0.6)
    return paint


def p_skull_face(p, V, var):
    """Face de crane 3D (os, 16 x 16 etiree) : deux orbites, nez, rangee de dents."""
    _speckle(p, V["bone"], V["bone_l"], V["bone_d"], 0.3, 0.15, (2, 2), 4, 0.4)
    s = V["socket"]
    for (i0, i1) in ((2, 7), (9, 14)):
        p.rect(i0, i1, 5, 10, s, 2)
        p.rect(i0, i1, 4, 5, shade(V["bone"], 0.82))
    p.rect(7, 9, 10, 12, s, 2)
    for i in range(3, 13):
        p.put(i, 13, V["bone_l"] if i % 2 else s)
        p.put(i, 14, V["bone"] if i % 2 else shade(V["bone_d"], 0.8))
    for i in range(16):
        p.put(i, 15, shade(V["bone_d"], 0.9))


def p_skull_relief(p, V, var):
    """Face d'un crane SCULPTE dans la pierre claire (stele) : orbites et nez sombres, la lueur de la variante au
    fond des orbites."""
    _speckle(p, mix(V["stone_l"], V["stone"], 0.3), V["stone_l"], V["stone"], 0.3, 0.2, (2, 2), 4, 0.4)
    s = V["socket"]
    for (i0, i1) in ((2, 7), (9, 14)):
        p.rect(i0, i1, 6, 11, s, 2)
        p.rect(i0, i1, 5, 6, V["stone"])            # arcade (ombre)
        p.put(i0 + 2, 9, mix(V["gd"], V["g"], 0.5))  # lueur au fond des orbites
        p.put(i0 + 3, 9, mix(V["gd"], V["g"], 0.3))
    for i in range(2, 7):                           # orbites en amande (coin interieur releve)
        p.put(i, 6, V["stone"])
    p.rect(7, 9, 11, 14, s, 2)
    for i in range(16):
        p.put(i, 15, V["stone_d"])


def p_teeth(p, V, var):
    """Machoire sculptee : dents claires, interstices sombres."""
    p.rect(0, p.w, 0, p.h, mix(V["stone_l"], V["stone"], 0.25), 4)
    for i in range(p.w):
        if i % 3 == 2:
            for j in range(1, p.h):
                p.put(i, j, V["socket"])
    for i in range(p.w):
        p.put(i, p.h - 1, V["stone_d"])


def p_glow(p, V, var):
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, dd * 1.1)), 5))


def p_glow_soft(p, V, var):
    """Lueur douce (orbes, gouttes) : coeur clair, bord de la couleur saturee."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            edge = i in (0, w - 1) or j in (0, h - 1)
            p.put(i, j, p.jit(V["g"] if edge else V["gl"], 5))
    p.put(w // 2, h // 2, V["gw"])


def p_energy(sym=None, rising=True, tile=False):
    """Panneau d'energie (16 x 32 etire) : volutes de la couleur de la variante, sombres en haut, claires en bas
    (l'energie monte), paillettes ; sym = glyphe sombre cerne d'un halo clair (croix, fleur)."""
    def paint(p, V, var):
        w, h = p.w, p.h
        rng = p.rng
        for j in range(h):
            t = j / (h - 1)
            if tile:      # tuile au monde : v = -16 y (mod 64) ; sombre au-dessus de y ~ 2, clair vers y ~ 0.4
                t = min(1.0, max(0.0, (j - 28) / 30.0))
            if not rising:
                t = 0.6
            for i in range(w):
                s = (math.sin(i * 0.9 + 3.0 * math.sin(j * 0.23)) + math.sin(j * 0.41 + 1.5 * math.sin(i * 0.5))
                     + 0.6 * math.sin((i + j) * 0.7))
                base = mix(shade(V["gd"], 0.55), V["g"], 0.15 + 0.75 * t)
                if s > 0.9:
                    c = mix(base, V["gl"], 0.25 + 0.45 * t)
                elif s > 0.2:
                    c = mix(base, V["g"], 0.35 * t + 0.1)
                elif s < -1.1:
                    c = shade(base, 0.62)
                else:
                    c = base
                p.put(i, j, p.jit(c, 5))
        for _ in range(w * h // 55):
            i, j = rng.randrange(w), rng.randrange(h)
            tt = j / (h - 1) if not tile else min(1.0, max(0.0, (j - 28) / 30.0))
            if rng.random() < 0.3 + 0.6 * tt:
                p.put(i, j, mix(V["gl"], V["gw"], rng.random()))
        if sym is not None:
            y0 = (h - 16) // 2 + (2 if h > 16 else 0)
            mask = [[ch != "." for ch in row] for row in sym]
            for j, row in enumerate(sym):           # halo
                for i, ch in enumerate(row):
                    if ch == ".":
                        near = any(0 <= j + dj < 16 and 0 <= i + di < 16 and mask[j + dj][i + di]
                                   for dj in (-1, 0, 1) for di in (-1, 0, 1))
                        if near:
                            p.put(i, y0 + j, mix(V["gl"], V["gw"], 0.4))
            _glyph(p, V, sym, 0, y0, deep=shade(V["gd"], 0.32), relief=shade(V["gd"], 0.5), edge=shade(V["gd"], 0.45))
    return paint


def p_socket_glow(p, V, var):
    """Fond d'orbite (cubes glow* : yeux qui pulsent) : noir violace au bord, lueur de la variante au centre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = V["gw"] if dd < 0.25 else (V["gl"] if dd < 0.45 else (V["g"] if dd < 0.7 else shade(V["gd"], 0.45)))
            p.put(i, j, p.jit(c, 4))


def p_rune(p, V, var):
    """Rune lumineuse (os only_necrotique_* et marques des croix) : couleur magique, coeur clair."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dd = max(abs(i + 0.5 - w / 2), abs(j + 0.5 - h / 2)) / (w / 2)
            p.put(i, j, p.jit(mix(V["gw"], V["g"], min(1, dd * 1.4)), 4))


def p_flame_k(k, magic=False):
    """Bande de flamme (image etiree, bas -> haut) : 0 = coeur clair, 1 = corps, 2 = pointe. Bougies : palette fl
    (naturelle teintee de la variante) ; magic : palette de la lueur (niches, feux follets)."""
    def paint(p, V, var):
        if magic:
            cols = (V["gw"], mix(V["gw"], V["gl"], 0.5), V["gl"], V["g"], V["gd"])
        else:
            cols = (V["fl0"], mix(V["fl0"], V["fl1"], 0.5), V["fl1"], mix(V["fl1"], V["fl2"], 0.5), V["fl2"])
        a, b = ((cols[0], cols[1]), (cols[1], cols[3]), (cols[3], cols[4]))[k]
        w, h = p.w, p.h
        for j in range(h):
            t = j / max(1, h - 1)          # 0 = haut de l'image
            for i in range(w):
                c = mix(a, b, 1 - t)
                if i in (0, w - 1):
                    c = mix(c, cols[min(4, k + 2)], 0.35)
                p.put(i, j, p.jit(c, 4))
    return paint


def p_wax(p, V, var):
    """Cire de bougie (8 x 16 etiree) : coulures verticales, haut eclaire par la flamme, bas plus sombre."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        t = j / (h - 1)
        for i in range(w):
            c = mix(mix(V["wax_l"], V["fl1"], 0.12), V["wax_d"], 0.15 + 0.55 * t)
            if i == 0:
                c = mix(c, V["wax_l"], 0.3)
            if i == w - 1:
                c = mix(c, V["wax_d"], 0.4)
            p.put(i, j, p.jit(c, 3))
    for _ in range(3):
        i = rng.randrange(1, w - 1)
        for j in range(rng.randint(3, h // 2)):
            p.put(i, j, mix(V["wax_l"], (255, 255, 255), 0.2))


def p_wax_top(p, V, var):
    """Dessus de bougie : cuvette de cire fondue, bord clair."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            edge = i in (0, w - 1) or j in (0, h - 1)
            p.put(i, j, p.jit(V["wax_l"] if edge else mix(V["wax"], V["fl1"], 0.2), 3))


def p_void(p, V, var):
    p.rect(0, p.w, 0, p.h, shade(V["stone_d"], 0.3), 3)
    p.rect(p.w // 2 - 2, p.w // 2 + 2, p.h // 2 - 2, p.h // 2 + 2, shade(V["gd"], 0.4), 2)


def p_ornament(p, V, var):
    """Haut de niche gothique (16 x 16 etiree) : pierre claire percee d'un trilobe a redents, l'energie de la
    variante visible au travers (sombre en haut, claire en bas)."""
    w, h = p.w, p.h
    glyph = ["oooooooooooooooo",
             "oooooooooooooooo",
             "oooooo....oooooo",
             "ooooo......ooooo",
             "ooooo......ooooo",
             "oo...oo..oo...oo",
             "o.....o..o.....o",
             "o..............o",
             "o..............o",
             "oo............oo",
             "ooo..........ooo",
             "oo............oo",
             "o..............o",
             "o..............o",
             "................",
             "................"]
    rng = p.rng
    for j in range(h):
        t = j / (h - 1)
        for i in range(w):
            if glyph[j][i] == "o":
                c = mix(V["bone"], V["stone_l"], 0.45)
                if j + 1 < h and glyph[j + 1][i] == ".":
                    c = shade(c, 0.72)          # dessous de la pierre (ombre)
                elif i + 1 < w and glyph[j][i + 1] == ".":
                    c = shade(c, 0.85)
                p.put(i, j, p.jit(c, 6))
            else:
                c = mix(shade(V["gd"], 0.6), V["g"], 0.2 + 0.7 * t)
                if rng.random() < 0.12:
                    c = mix(c, V["gl"], 0.5)
                p.put(i, j, p.jit(c, 5))


def p_cut_tracery(p, V, var):
    """Remplage gothique (cut_*) : pierre claire percee d'un trilobe a redents (alpha 0 dans les jours), le bas
    ouvert sur la niche."""
    glyph = ["################",
             "################",
             "#######..#######",
             "######....######",
             "######....######",
             "###..##..##..###",
             "##....#..#....##",
             "##............##",
             "###..........###",
             "####........####",
             "#####......#####",
             "######....######",
             "#.....#..#.....#",
             "#..............#",
             "................",
             "................"]
    _clear(p)
    base = mix(V["bone"], V["stone_l"], 0.45)
    for j, row in enumerate(glyph):
        for i, ch in enumerate(row):
            if ch == "#":
                c = base
                if j + 1 < 16 and glyph[j + 1][i] == ".":
                    c = shade(base, 0.7)
                elif i + 1 < 16 and row[i + 1] == ".":
                    c = shade(base, 0.84)
                elif j > 0 and glyph[j - 1][i] == ".":
                    c = mix(base, (255, 250, 235), 0.25)
                p.put(i, j, p.jit(c, 6))


# ---- images decoupees (alpha 0 hors du dessin) : plans cut_* / glow_cut_*
def _clear(p):
    p.a[p.v0:p.v0 + p.h, p.u0:p.u0 + p.w] = (0, 0, 0, 0)


def p_cut_grass(kind="grass"):
    """Touffe (16 x 16) : brins de 1 px qui montent du bas en se penchant, fonce en bas, clair en haut ;
    kind = "weed" : pousses a bourgeons jaunes (planche), "dry" : herbe seche."""
    def paint(p, V, var):
        _clear(p)
        rng = p.rng
        n = {"grass": 9, "weed": 6, "dry": 7}[kind]
        for b in range(n):
            x = 1 + (b * 14) // n + rng.randint(0, 1)
            hgt = rng.randint(7, 15)
            lean = rng.choice((-1, 1)) * rng.uniform(0.1, 0.45)
            fx = float(x)
            for j in range(hgt):
                y = 15 - j
                t = j / max(1, hgt - 1)
                if kind == "dry":
                    c = mix(rgb("6a5a2c"), rgb("b8a45a"), t)
                else:
                    c = mix(V["moss_d"], V["moss_l"], t)
                p.put(int(round(fx)), y, p.jit(c, 6))
                if j < 3 and kind != "dry":
                    p.put(int(round(fx)) + 1, y, p.jit(V["moss_d"], 5))
                fx += lean * (0.3 + t)
            if kind == "weed":
                tx = int(round(fx))
                ty = 15 - hgt
                for (di, dj) in ((0, 0), (1, 0), (0, 1), (-1, 1)):
                    p.put(tx + di, ty + dj, p.jit(rgb("d8d050"), 8))
                p.put(tx, ty - 1, rgb("f2ec8a"))
    return paint


def p_cut_vine(p, V, var):
    """Lierre / mousse pendante (16 x 32, plans decoupes) : trois brins qui ondulent, feuilles de 2 px."""
    _clear(p)
    rng = p.rng
    for x0, L in ((3, 30), (8, 22), (12, 27)):
        x = float(x0)
        for y in range(L):
            xi = int(round(x))
            p.put(xi, y, p.jit(mix(V["moss_d"], V["moss"], 0.4), 6))
            if y % 3 == rng.randrange(3):
                side = rng.choice((-1, 1))
                p.put(xi + side, y, p.jit(V["moss"], 8))
                p.put(xi + 2 * side, y, p.jit(V["moss_l"], 8))
                if rng.random() < 0.5:
                    p.put(xi + side, y + 1, p.jit(V["moss_d"], 6))
            x += rng.choice((-0.4, 0, 0.4))
            x = min(14.0, max(1.0, x))


def p_cut_flower(p, V, var):
    """Fleurs lumineuses (glow_cut_*) : petites corolles de la couleur de la variante sur tiges sombres."""
    _clear(p)
    rng = p.rng
    for (x, top) in ((3, 4), (8, 7), (12, 3)):
        for y in range(top + 2, 16):
            p.put(x, y, mix(V["moss_d"], (20, 30, 10), 0.3))
        if top + 5 < 15:
            p.put(x + 1, top + 5, V["moss_d"])
        for (di, dj) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            p.put(x + di, top + dj, p.jit(V["g"], 6))
        p.put(x, top, V["gw"])
        for (di, dj) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if rng.random() < 0.5:
                p.put(x + di, top + dj, V["gd"])


def p_cut_spark(p, V, var):
    """Etincelle / feu follet (glow_cut_*) : etoile a 4 branches de la couleur de la variante."""
    _clear(p)
    c = 7
    for d in range(1, 8):
        col = V["gw"] if d < 2 else (V["gl"] if d < 4 else V["g"])
        for (di, dj) in ((d, 0), (-d, 0), (0, d), (0, -d)):
            if d < 7 or (di == 0):
                p.put(c + di, c + dj, col)
    for (di, dj) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        p.put(c + di, c + dj, V["gl"])
    p.put(c, c, V["gw"])


# (nom: largeur, hauteur, peintre) - largeur 64 = tuile au monde, sinon image etiree ; cut* = image decoupee
MATERIALS = {
    "stone": (64, 64, p_stone), "stone_moss": (64, 64, lambda p, V, v: p_stone(p, V, v, moss=1.0)),
    "slab": (64, 64, p_slab), "earth": (64, 64, p_earth), "moss": (64, 64, p_moss), "bone": (64, 64, p_bone),
    "dark": (64, 64, p_dark), "iron": (64, 64, p_iron),
    "blood": (64, 64, p_blood), "frost": (64, 64, p_frost), "slime": (64, 64, p_slime),
    "block": (16, 16, p_block(False)), "block_moss": (16, 16, p_block(True)), "block_sombre": (16, 16, p_block(False, 0.82)),
    "carved_skull": (16, 16, p_carved(G_SKULL, "skull")), "carved_cross": (16, 32, p_carved(G_CROSS, "sym")),
    "carved_fleur": (16, 32, p_carved(G_FLEUR, "sym")),
    "skull_face": (16, 16, p_skull_face), "skull_relief": (16, 16, p_skull_relief), "teeth": (16, 8, p_teeth),
    "glow": (16, 16, p_glow), "glow_soft": (8, 8, p_glow_soft), "glow_energy": (16, 32, p_energy(None)),
    "glow_sym_cross": (16, 32, p_energy(G_CROSS)), "glow_sym_fleur": (16, 32, p_energy(G_FLEUR)),
    "glow_energy_t": (64, 64, p_energy(None, tile=True)),
    "stone_clair": (64, 64, lambda p, V, v: p_stone(p, dict(V, stone=mix(V["stone"], V["stone_l"], 0.5),
                                                              stone_l=mix(V["stone_l"], (255, 248, 240), 0.25),
                                                              stone_d=mix(V["stone_d"], V["stone"], 0.45),
                                                              mortar=mix(V["mortar"], V["stone_d"], 0.6)), v)),
    "glow_rune": (16, 16, p_rune), "glow_socket": (8, 8, p_socket_glow),
    "glow_fl_0": (8, 8, p_flame_k(0)), "glow_fl_1": (8, 8, p_flame_k(1)), "glow_fl_2": (8, 8, p_flame_k(2)),
    "glow_mfl_0": (8, 8, p_flame_k(0, True)), "glow_mfl_1": (8, 8, p_flame_k(1, True)),
    "glow_mfl_2": (8, 8, p_flame_k(2, True)),
    "wax": (8, 16, p_wax), "wax_top": (8, 8, p_wax_top), "void": (16, 16, p_void),
    "glow_ornament": (16, 16, p_ornament),
    "cut_grass": (16, 16, p_cut_grass("grass")), "cut_weed": (16, 16, p_cut_grass("weed")),
    "cut_dry": (16, 16, p_cut_grass("dry")), "cut_flower": (16, 16, p_cut_flower), "cut_spark": (16, 16, p_cut_spark),
    "cut_vine": (16, 32, p_cut_vine), "cut_tracery": (16, 16, p_cut_tracery),
    "stone_blanc": (64, 64, lambda p, V, v: p_slab(p, dict(V, stone=mix(V["stone_l"], (250, 240, 250), 0.3),
                                                             stone_d=mix(V["stone"], V["stone_l"], 0.3)), v)),
    "stone_brun": (64, 64, lambda p, V, v: p_stone(p, dict(V, stone=mix(V["stone"], V["earth_l"], 0.42),
                                                             stone_l=mix(V["stone_l"], V["earth_l"], 0.3),
                                                             stone_d=mix(V["stone_d"], V["earth_d"], 0.4)), v,
                                                   small=True)),
    "stone_sombre": (64, 64, lambda p, V, v: p_stone(p, dict(V, stone=mix(shade(V["stone"], 0.78), (70, 74, 110), 0.18),
                                                               stone_l=mix(shade(V["stone_l"], 0.82), (90, 96, 140), 0.15),
                                                               stone_d=shade(V["stone_d"], 0.8)), v)),
    "pebble": (16, 16, lambda p, V, v: p_block(False)(p, dict(V, stone=mix(V["pebble"], V["earth"], 0.25),
                                                              stone_l=mix(V["pebble"], V["stone_l"], 0.4),
                                                              stone_d=mix(V["earth_d"], V["stone_d"], 0.5)), v)),
}
CUT_MATS = ("cut_grass", "cut_weed", "cut_dry", "cut_flower", "cut_spark", "cut_vine")
BASE_ROWS = 192          # les materiaux occupent y < 192 ; dessous, 7 zones de lumiere cuite (une par decoration)
ZONE_W, ZONE_H = 256, 80
ZONES = {name: ((i % 2) * ZONE_W, BASE_ROWS + (i // 2) * ZONE_H) for i, name in enumerate(DECOS)}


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
        return os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))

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


# ---------------------------------------------------------------- modele (boites alignees + plans + resolveur)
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


def _rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def _ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def _rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


class Model(fd.Model):
    """Modele a boites alignees (resolveur de forgelib_deco) avec l'atlas du groupe E ; plans a une face."""
    grow_only = True      # le resolveur n'enfonce jamais une face (aucune fente ne s'ouvre entre deux boites)

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self._names = {}
        self.colliders = []
        self._yaw_k = 0

    def uniq(self, prefix):
        n = self._names.get(prefix, 0)
        self._names[prefix] = n + 1
        return prefix if n == 0 else "%s_%d" % (prefix, n)

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return Bone(name, pivot, parent or self.root)

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def next_yaw(self):
        """Angle de lacet propre a chaque plan tourne / os epars (jamais deux egaux modulo 90, jamais aligne)."""
        self._yaw_k += 1
        return 8.0 + (self._yaw_k * 23.7) % 74.0

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, keep_bottom=False, **kw):
        """Boite alignee (lo, hi) ; rot = matrice 3x3 : boite tournee autour de son centre, hors du resolveur et du
        masquage (l'audit la verifie sur la geometrie reelle). Une boite posee au sol (y0 = 0) n'a pas de face
        dessous (jamais vue)."""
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
        if lo[1] <= 1e-9 and rot is None and not keep_bottom:
            faces["-y"] = None
        b = fd.Box(bone, name, lo, hi, faces)
        b.seq = len(self.boxes)
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        b.plane = False
        if b.rot is not None or b.only:
            b.cover = False          # une boite tournee ou propre a une variante ne cache jamais rien
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def plane(self, bone, name, axis, c, size, mat, yaw=None):
        """PLAN : cube d'epaisseur 0 a une seule face (dessinee des deux cotes par le chargeur), perpendiculaire a
        axis ('x', 'y' ou 'z') ; size = tailles le long des deux autres axes (ordre x, y, z) ; yaw = rotation autour
        de y (plans d'herbe en croix). Nom cut_* / glow_cut_* (texture decoupee)."""
        assert name.startswith(("cut_", "glow_cut_")), name
        k = "xyz".index(axis)
        o = [j for j in range(3) if j != k]
        lo, hi = list(c), list(c)
        for j, s in zip(o, size):
            lo[j], hi[j] = c[j] - s / 2, c[j] + s / 2
        faces = {key: None for key in KEYS}
        faces["+" + axis] = (mat, "stretch")
        b = fd.Box(bone, name, lo, hi, faces)
        b.seq = len(self.boxes)
        b.rot = None if yaw is None else _ry(yaw)
        b.only = only_of(bone)
        b.plane = True
        b.cover = False
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def _rot_faces(self):
        """Faces d'une boite tournee qui restent alignees sur un axe du monde (obstacles fixes du resolveur)."""
        out = []
        for b in self.boxes:
            if b.rot is None or b.plane or getattr(b, "grp", None):   # objets tournes : fix_planes les deplace
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            corners = np.array([c + b.rot @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
            for k in range(3):
                for j in range(3):
                    if abs(b.rot[k, j]) > 0.9999:
                        o = [q for q in range(3) if q != k]
                        for s in (1, -1):
                            out.append((k, s, float(c[k] + s * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name, b))
        return out

    def face_list(self, boxes=None, drawn_only=True):
        return fd.Model.face_list(self, [b for b in (self.boxes if boxes is None else boxes)
                                         if b.rot is None and not b.plane], drawn_only)

    def face_uv(self, b, key):
        mat, mode = b.faces[key]
        if mode == "@":               # lumiere cuite : pastille propre a la face dans la zone de la decoration
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        return fd.Model.face_uv(self, b, key)

    def cbox(self, bone, name, c, s, mat, **kw):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, **kw)

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Paires (fa, fb) de faces paralleles (meme axe) a moins de 1/64 qui se recouvrent ; ordre deterministe
        (numero de creation des boites, pas l'adresse memoire)."""
        buckets = {}
        for f in fs_b:
            buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
        out = []

        def key(f):
            return (f[7].seq if f[7] is not None else -1, f[8] if isinstance(f[8], str) else "")
        for fa in fs_a:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is fa[7] or (same and key(fb) <= key(fa)):
                        continue
                    if abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    def resolve(self, fixed=(), passes=60, verbose=True):
        """Ecarte les faces paralleles a moins de 1/64 (methode de necrolib_c : grow_only, contact) ; les plans et
        les boites tournees n'y participent pas (fix_planes s'occupe des plans)."""
        fixed = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        for it in range(passes):
            self._cull()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed)
            pairs = [(a, b) for a, b in pairs if not _exclusive(_owner(a), _owner(b))]
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine + fixed:
                buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
            allf = {}          # toutes les faces existantes (meme cachees) : une face en contact ne recule jamais
            for f in self.face_list(drawn_only=False) + fixed:     # geometrie des boites (faces absentes comprises)
                allf.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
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
                    contact = any(c[7] is not b and c[1] == -s and abs(c[2] - f[2]) < 1e-6
                                  and min(f[4], c[4]) - max(f[3], c[3]) > 1e-6 and min(f[6], c[6]) - max(f[5], c[5]) > 1e-6
                                  for dd in (-1, 0, 1) for c in allf.get((k, int(math.floor(f[2] * 64)) + dd), ()))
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
        left = [(a, b) for a, b in self._conflicts(mine, mine, same=True) if not _exclusive(a[7], b[7])]
        print("  resolve: %d conflits restants apres %d passes: %s" % (
            len(left), passes, sorted({(a[7].name, a[8], b[7].name, b[8]) for a, b in left})[:8]))
        # dernier recours (1) : deux faces de meme sens a moins de 1/64 -> la premiere avance de 1/32 (grossit)
        if left and getattr(self, "_push_depth", 0) < 2:
            pushed = False
            for a, b in left:
                if a[1] == b[1] and a[7] is not None and b[7] is not None and a[7].rot is None:
                    bx = a[7]
                    k, s = a[0], a[1]
                    if s > 0:
                        bx.hi[k] = max(a[2], b[2]) + MIN_TH
                    else:
                        bx.lo[k] = max(0.0, min(a[2], b[2]) - MIN_TH)
                    pushed = True
            if pushed:
                self._push_depth = getattr(self, "_push_depth", 0) + 1
                moved += self.resolve(fixed, passes, verbose)
                self._push_depth -= 1
                mine = self.face_list()
                left = [(a, b) for a, b in self._conflicts(mine, mine, same=True) if not _exclusive(a[7], b[7])]
        # dernier recours (2) : un petit detail (os detail) en conflit insoluble est retire
        drop = []
        for a, b in left:
            for bx in (a[7], b[7]):
                if bx is not None and "detail" in [x.name for x in _chain(bx.bone)] and bx not in drop:
                    drop.append(bx)
                    break
        if drop and getattr(self, "_drop_depth", 0) < 3:
            for bx in drop:
                if bx in self.boxes:
                    self.boxes.remove(bx)
                    bx.bone.boxes.remove(bx)
            print("  resolve: details retires %s" % [bx.name for bx in drop])
            self._drop_depth = getattr(self, "_drop_depth", 0) + 1
            moved += self.resolve(fixed, passes, verbose)
            self._drop_depth -= 1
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
                    if b.plane:
                        beyond = c.lo[k] < p - 1e-4 and c.hi[k] > p + 1e-4   # plan noye dans la boite
                    else:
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

        self._uid = 0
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


def _exclusive(a, b):
    """Deux boites de variantes differentes (os only_) ne sont jamais dessinees ensemble."""
    return a is not None and b is not None and a.only and b.only and a.only != b.only


def _owner(f):
    return f[9] if len(f) > 9 else f[7]


# ---------------------------------------------------------------- primitives de forme
def snap(v, q=P):
    return round(v / q) * q


def surf(b, key, frac=0.5, along=1):
    k, s = fd._axis(key)
    c = (b.lo + b.hi) / 2
    c[k] = b.hi[k] if s > 0 else b.lo[k]
    if along != k:
        c[along] = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    return c


def streak(m, bone, name, b, key, frac, length, w=2 * P, mat="blood", drop=0.0, top=None):
    """Trainee verticale (sang, bave, givre) plaquee sur la face laterale `key` de la boite b, depassant de 1 px, de
    `top` (defaut : le haut de la face) vers le bas sur `length` ; drop = goutte qui pend dessous."""
    k, s = fd._axis(key)
    along = 0 if k == 2 else 2
    pos = b.lo[along] + (b.hi[along] - b.lo[along]) * frac
    plane = b.hi[k] if s > 0 else b.lo[k]
    yt = b.hi[1] if top is None else top
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[k], hi[k] = sorted((plane - s * P, plane + s * P))
    lo[along], hi[along] = pos - w / 2, pos + w / 2
    lo[1], hi[1] = max(b.lo[1], yt - length), yt + (P / 2 if top is None else 0)
    out = [m.box(bone, m.uniq(name), *lo, *hi, mat)]
    if drop > 0:
        lo2, hi2 = list(lo), list(hi)
        lo2[along], hi2[along] = pos - P / 2, pos + P / 2
        lo2[k], hi2[k] = sorted((plane + s * P / 2, plane + s * 1.5 * P))
        lo2[1], hi2[1] = max(0.0, yt - length - drop), yt - length + P
        out.append(m.box(bone, m.uniq(name + "_g"), *lo2, *hi2, mat))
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
    m.box(bone, m.uniq("glow_%s_l" % name), *(c - sz / 2), *(c + sz / 2), "glow_rune", rot=R)
    for t, dy in (("h", 1), ("b", -1)):
        lo, hi = c.copy(), c.copy()
        lo[k], hi[k] = sorted((plane - sg * P / 2, plane + sg * 1.5 * P))
        lo[along], hi[along] = c[along] - P / 2, c[along] + P / 2
        y0 = c[1] + dy * (s * 0.62)
        lo[1], hi[1] = sorted((y0, y0 + dy * s * 0.7))
        m.box(bone, m.uniq("glow_%s_%s" % (name, t)), *lo, *hi, "glow_rune")


def crust(m, bone, name, b, mat="frost", th=P, cover=1.0, rng=None):
    """Croute (givre, mousse) posee sur le dessus de la boite b, debordant de 1/2 px."""
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, m.uniq(name), cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2,
                 b.hi[1] + th, cz + sz / 2 + P / 2, mat)


def icicle(m, bone, name, top, length, mat="frost"):
    """Stalactite de glace (2 gradins) qui pend sous un point."""
    x, y, z = top
    m.box(bone, m.uniq(name + "_a"), x - P, y - length * 0.5, z - P, x + P, y + P / 2, z + P, mat)
    m.box(bone, m.uniq(name + "_b"), x - P / 2, y - length, z - P / 2, x + P / 2, y - length * 0.4, z + P / 2, mat)


def tuft(m, name, x, z, h=0.32, w=0.36, mat="cut_grass", y0=0.0, bone=None, glow=False):
    """Touffe : deux plans decoupes en croix (lacet propre), du sol (y0) a y0 + h."""
    bone = bone or m.detail
    yaw = m.next_yaw()
    pre = "glow_cut_" if glow else "cut_"
    out = []
    for k, dy in enumerate((0.0, 90.0)):
        out.append(m.plane(bone, m.uniq(pre + name), "z", (x, y0 + h / 2, z), (w, h), mat, yaw=yaw + dy))
    return out


def vine_plane(m, name, x, ytop, z, length, width=0.22, axis="z", bone=None):
    """Lierre pendant : plan decoupe (cut_vine) vertical, perpendiculaire a axis ('z' : plaque devant une face avant,
    'x' : devant une face laterale), du haut ytop vers le bas sur length."""
    bone = bone or m.detail
    c = (x, ytop - length / 2, z)
    if axis == "x":         # tailles le long de (y, z)
        return m.plane(bone, m.uniq("cut_" + name), "x", c, (length, width), "cut_vine")
    return m.plane(bone, m.uniq("cut_" + name), "z", c, (width, length), "cut_vine")


def tufts(m, name, pts, rng, mats=("cut_grass", "cut_grass", "cut_weed"), hr=(0.22, 0.42), bone=None):
    for i, pt in enumerate(pts):
        x, z = pt[0], pt[1]
        y0 = pt[2] if len(pt) > 2 else 0.0
        h = rng.uniform(*hr)
        tuft(m, "%s%d" % (name, i), x, z, h, h * rng.uniform(0.9, 1.25), mats[rng.randrange(len(mats))], y0, bone)


def ground(m, seed, blobs, bone=None, h=(P, 2 * P), clods=10, pebbles=8, moss=5, mat="earth"):
    """Terre retournee BASSE et IRREGULIERE (jamais une plateforme carree) : chaque blob (cx, cz, rx, rz) = une
    croix de trois dalles de 1 a 2 px ; mottes, cailloux mauves et plaques de mousse semes dessus."""
    rng = random.Random(seed)
    bone = bone or m.root
    tops = []
    q = P / 2
    levels = [h[0] + k * MIN_TH for k in range(8)]
    for bi, (cx, cz, rx, rz) in enumerate(blobs):
        for k, (fx, fz) in enumerate(((1.0, 0.55), (0.72, 0.85), (0.42, 1.0))):
            x0, x1 = snap(cx - rx * fx * rng.uniform(0.85, 1.0), q), snap(cx + rx * fx * rng.uniform(0.85, 1.0), q)
            z0, z1 = snap(cz - rz * fz * rng.uniform(0.85, 1.0), q), snap(cz + rz * fz * rng.uniform(0.85, 1.0), q)
            # hauteur : le plus bas des niveaux (pas de 1/32) qui differe de toutes les dalles qu'elle recouvre
            near = [t[4] for t in tops if min(x1, t[2]) > max(x0, t[0]) and min(z1, t[3]) > max(z0, t[1])]
            start = (bi + k) % 3
            hh = next((lv for lv in levels[start:] + levels[:start] if all(abs(lv - t) > 1e-6 for t in near)),
                      levels[-1])
            m.box(bone, m.uniq("terre"), x0, 0.0, z0, x1, hh, z1, mat)
            tops.append((x0, z0, x1, z1, hh))
    det = m.detail

    def top_at(x, z):
        return max([t[4] for t in tops if t[0] <= x <= t[2] and t[1] <= z <= t[3]] or [0.0])
    for i in range(clods):
        cx, cz, rx, rz = blobs[rng.randrange(len(blobs))]
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.1, 0.9))
        x, z = cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)
        s = rng.choice((2, 3, 3, 4)) * P
        y = top_at(x, z)
        m.box(det, m.uniq("motte"), snap(x - s / 2, q), y - P / 2, snap(z - s / 2, q), snap(x + s / 2, q),
              y + rng.choice((1, 1.5, 2)) * P, snap(z + s / 2, q), {"all": mat, "-y": None})
    for i in range(pebbles):
        cx, cz, rx, rz = blobs[rng.randrange(len(blobs))]
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.2, 1.05))
        x, z = cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)
        sx, sz = rng.choice((3, 4, 5)) * P, rng.choice((2, 3, 4)) * P
        y = top_at(x, z)
        m.box(det, m.uniq("caillou"), snap(x - sx / 2, q), y - P / 2, snap(z - sz / 2, q), snap(x + sx / 2, q),
              y + rng.choice((1, 1.5, 2)) * P, snap(z + sz / 2, q), {"all": "pebble" if i % 3 else "block_sombre", "-y": None})
    for i in range(moss):
        cx, cz, rx, rz = blobs[rng.randrange(len(blobs))]
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.3, 1.0))
        x, z = cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)
        sx, sz = rng.uniform(0.15, 0.4), rng.uniform(0.12, 0.3)
        y = top_at(x, z)
        m.box(det, m.uniq("mousse_sol"), snap(x - sx / 2, q), y - P / 2, snap(z - sz / 2, q), snap(x + sx / 2, q),
              y + P, snap(z + sz / 2, q), {"all": "moss", "-y": None})
    return top_at


def arch_levels(w, ah, n):
    """Arc en escalier (pixel art) : n niveaux, demi-largeurs decroissantes (multiples de 1/2 px) pour une voute
    de demi-largeur w/2 et de fleche ah. Renvoie [(y0, y1, demi_largeur)] relatifs au bas de l'arc."""
    r = w / 2
    out = []
    for k in range(n):
        y0, y1 = ah * k / n, ah * (k + 1) / n
        t = (y0 + y1) / 2 / ah
        hw = r * math.sqrt(max(0.0, 1 - t ** 2))
        hw = max(P, snap(hw, P / 2))
        out.append((y0, y1, hw))
    for k in range(1, n):          # strictement decroissantes (au moins 1 px)
        if out[k][2] > out[k - 1][2] - P:
            out[k] = (out[k][0], out[k][1], out[k - 1][2] - P)
    return out


def tombstone(m, bone, name, cx, cz, w, h, d=0.3, base=0.16, rim=2 * P, recess=P, panel=None, levels=3,
              archh=None, mat="stone", rimmat="stone", basemat="stone_moss", broken=None, panel_bone=None,
              plaque=None, base_pad=(0.1, 0.12), capmat="stone_moss"):
    """Pierre tombale a arc, en blocs : socle bas, panneau central EN RETRAIT (recess) borde d'un cadre (montants
    de largeur rim, voute en escalier), plaque gravee / panneau lumineux dans le retrait.
    panel = None | "carved_skull" | "carved_cross" | "carved_fleur" (gravure dans la pierre) | "glow_sym_cross" /
    "glow_sym_fleur" / "glow_energy" (panneau lumineux, os panel_bone : un pulse_) ; broken = "g" / "d" : un coin de
    la voute manque (eclat). Renvoie dict des boites (cles socle, corps, mont_g, mont_d, arc_k, plaque)."""
    out = {}
    x0, x1 = cx - w / 2, cx + w / 2
    z0, z1 = cz - d / 2, cz + d / 2
    yb = 0.0
    if base:
        px, pz = base_pad
        # socle en deux blocs de hauteurs differentes
        xm = snap(cx + w * 0.12, P)
        out["socle_g"] = m.box(bone, m.uniq(name + "_socle_g"), x0 - px, 0.0, z0 - pz * 0.8, xm, base, z1 + pz, basemat)
        out["socle_d"] = m.box(bone, m.uniq(name + "_socle_d"), xm, 0.0, z0 - pz * 0.7, x1 + px, base + P, z1 + pz * 0.9, basemat)
        yb = base
    ah = archh if archh is not None else w * 0.3
    ya = h - ah                       # haut des montants / bas de la voute
    # panneau central en retrait
    xi0, xi1 = x0 + rim, x1 - rim
    nob = (lambda mm: {"all": mm, "-y": None}) if base else (lambda mm: mm)
    out["corps"] = m.box(bone, m.uniq(name + "_corps"), xi0, yb, z0, xi1, ya, z1 - recess, nob(mat))
    out["mont_g"] = m.box(bone, m.uniq(name + "_mont_g"), x0, yb, z0, xi0, ya, z1, nob(rimmat))
    out["mont_d"] = m.box(bone, m.uniq(name + "_mont_d"), xi1, yb, z0, x1, ya, z1, nob(rimmat))
    am = {"all": rimmat, "-y": None}
    lv = arch_levels(w, ah, levels)
    for k, (a0, a1, hw) in enumerate(lv):
        if broken and k == len(lv) - 1:
            continue
        lx0, lx1 = cx - hw, cx + hw
        if broken == "g" and k >= len(lv) - 2:
            lx0 = cx - hw * 0.35
        if broken == "d" and k >= len(lv) - 2:
            lx1 = cx + hw * 0.35
        if hw - rim - P > 2.5 * P and k < len(lv) - 1:
            # niveau a cadre : montants de voute a gauche et a droite, voute du panneau en retrait au milieu
            g0, g1 = lx0, max(lx0 + 2 * P, cx - hw + rim + P)
            d0, d1 = min(lx1 - 2 * P, cx + hw - rim - P), lx1
            out["arc_%dg" % k] = m.box(bone, m.uniq(name + "_arc_%dg" % k), g0, ya + a0, z0, g1, ya + a1, z1, am)
            out["arc_%dd" % k] = m.box(bone, m.uniq(name + "_arc_%dd" % k), d0, ya + a0, z0, d1, ya + a1, z1, am)
            out["arc_%dm" % k] = m.box(bone, m.uniq(name + "_arc_%dm" % k), g1, ya + a0, z0, d0, ya + a1, z1 - recess,
                                       {"all": mat, "-y": None})
            out["arc_%d" % k] = out["arc_%dm" % k]
        else:
            cm = {"all": capmat, "-y": None} if k == len(lv) - 1 else am
            out["arc_%d" % k] = m.box(bone, m.uniq(name + "_arc_%d" % k), lx0, ya + a0, z0, lx1, ya + a1, z1, cm)
    if panel:
        pw = (xi1 - xi0) - 2 * P
        ph0, ph1 = yb + 3 * P, ya + (lv[0][1] if lv and lv[0][2] - rim - P > 2.5 * P else 0) - 2 * P
        if plaque is not None:
            ph0, ph1 = plaque
        zf = z1 - recess
        if panel.startswith("glow"):
            pb = panel_bone or bone
            out["plaque"] = m.box(pb, m.uniq("glow_" + name + "_panneau"), cx - pw / 2, ph0, zf - P / 4, cx + pw / 2, ph1,
                                  zf + P / 2, {"all": panel, "-z": None})
        else:
            out["plaque"] = m.box(bone, m.uniq(name + "_gravure"), cx - pw / 2, ph0, zf - P / 4, cx + pw / 2, ph1,
                                  zf + P / 2, {"all": mat, "+z": panel, "-z": None})
    return out


def cross(m, bone, name, cx, cz, h, post=0.3, arm=1.0, armh=0.3, arm_y=None, d=None, mat="stone", base=None,
          basemat="stone_moss", moss_h=0.0, y0=0.0):
    """Croix de pierre : fut (post x d), bras (arm x armh) a arm_y (defaut : 72 % de la hauteur) ; base = liste de
    gradins [(demi_largeur, demi_profondeur, hauteur)] du bas vers le haut. Renvoie dict des boites."""
    d = d or post
    out = {}
    y = y0
    for k, (hx, hz, hh) in enumerate(base or ()):
        out["base_%d" % k] = m.box(bone, m.uniq("%s_base_%d" % (name, k)), cx - hx, y, cz - hz, cx + hx, y + hh, cz + hz,
                                   basemat if k == 0 else ("stone_moss" if k == 1 else "stone"))
        y += hh
    ay = arm_y if arm_y is not None else y + (h - y) * 0.72
    if moss_h > 0:          # bas du fut couvert de mousse
        out["fut_bas"] = m.box(bone, m.uniq(name + "_fut_bas"), cx - post / 2, y, cz - d / 2, cx + post / 2, y + moss_h,
                               cz + d / 2, "stone_moss")
        y += moss_h
    out["fut"] = m.box(bone, m.uniq(name + "_fut"), cx - post / 2, y, cz - d / 2, cx + post / 2, h, cz + d / 2, mat)
    out["bras"] = m.box(bone, m.uniq(name + "_bras"), cx - arm / 2, ay - armh / 2, cz - d / 2 + MIN_TH,
                        cx + arm / 2, ay + armh / 2, cz + d / 2 - MIN_TH, mat)
    return out


def skull_relief(m, bone, eyes_bone, name, cx, cy, z0, s, d=None, mat="stone_clair", sockets="glow"):
    """Crane SCULPTE en leger relief 3D sur une face avant (plan z0) : front, voute, tempes, arete du nez,
    pommettes, rangee de dents, machoire ; orbites CREUSES dont le fond est une lueur (os eyes_bone, cubes glow* :
    yeux qui pulsent), cavite nasale sombre. cy = bas de la machoire, s = largeur. Renvoie les boites."""
    d = d or max(2 * P, s * 0.16)
    out = []

    def B(nm, x0, x1, y0, y1, dz, mt=None, bn=None):
        faces = mt if isinstance(mt, dict) else {"all": mt or mat, "-z": None}
        out.append(m.box(bn or bone, m.uniq(name + "_" + nm), cx + x0 * s, cy + y0 * s, z0 - P / 4, cx + x1 * s,
                         cy + y1 * s, z0 + dz, faces))
    B("front", -0.5, 0.5, 0.62, 0.92, d)
    B("voute", -0.4, 0.4, 0.92, 1.04, d * 0.8)
    B("tempe_g", -0.5, -0.4, 0.3, 0.62, d)
    B("tempe_d", 0.4, 0.5, 0.3, 0.62, d)
    B("arete", -0.07, 0.07, 0.4, 0.62, d * 0.88)
    B("pommette_g", -0.4, -0.07, 0.26, 0.42, d * 0.94)
    B("pommette_d", 0.07, 0.4, 0.26, 0.42, d * 0.94)
    B("dents", -0.3, 0.3, 0.1, 0.26, d * 0.72, {"all": mat, "+z": "teeth", "-z": None})
    B("machoire", -0.26, 0.26, 0.0, 0.1, d * 0.58)
    for sg, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((sg * 0.07, sg * 0.4))
        if sockets == "glow":       # orbites lumineuses (os pulse_)
            m.box(eyes_bone, m.uniq("glow_%s_orbite_%s" % (name, nm)), cx + x0 * s, cy + 0.42 * s, z0 - P / 4,
                  cx + x1 * s, cy + 0.62 * s, z0 + P / 4, {"all": "glow_socket", "-z": None})
        else:                       # orbites sombres, arcade soucilleuse froncee
            m.box(bone, m.uniq("%s_orbite_%s" % (name, nm)), cx + x0 * s, cy + 0.42 * s, z0 - P / 4, cx + x1 * s,
                  cy + 0.62 * s, z0 + P / 4, {"all": "void", "-z": None})
            xa, xb = sorted((sg * 0.07, sg * 0.24))
            m.box(bone, m.uniq("%s_sourcil_%s" % (name, nm)), cx + xa * s, cy + 0.56 * s, z0 - P / 4, cx + xb * s,
                  cy + 0.62 * s, z0 + d * 0.8, {"all": mat, "-z": None})
    m.box(bone, m.uniq(name + "_nez"), cx - 0.07 * s, cy + 0.26 * s, z0 - P / 4, cx + 0.07 * s, cy + 0.4 * s, z0 + P / 4,
          {"all": "void", "-z": None})
    return out


def candle(m, name, x, z, h, w=0.22, y0=0.0, k=0, bone=None, drips=3, puddle=True, magic=False, fx=True):
    """Bougie : cire (cote etire, dessus en cuvette), coulures, flaque de cire, meche, flamme dans l'os flicker_<k>
    (pivot = base de la flamme ; cubes glow* : coeur, corps, pointe), point fx_flame_<k> au-dessus. magic = flamme
    de la couleur de la lueur (feu follet, niche). Renvoie (sommet de la flamme, centre de la flamme)."""
    bone = bone or m.root
    rng = random.Random(zlib.crc32((m.name + name).encode()))
    top = y0 + h
    m.box(bone, m.uniq(name + "_cire"), x - w / 2, y0, z - w / 2, x + w / 2, top, z + w / 2,
          {"all": "wax", "+y": "wax_top"})
    if puddle:
        pw = w * 1.7
        m.box(m.detail, m.uniq(name + "_flaque"), x - pw / 2, y0, z - pw / 2 + P / 2, x + pw / 2 - P, y0 + 1.5 * P,
              z + pw / 2, {"all": "wax", "+y": "wax_top", "-y": None})
    faces = ("+z", "-x", "+x", "-z")
    for i in range(drips):
        key = faces[i % 4]
        kk, sg = fd._axis(key)
        along = 0 if kk == 2 else 2
        L = rng.uniform(0.3, 0.75) * h
        pos = rng.uniform(-w / 2 + P, w / 2 - P)
        lo, hi = [x, top - L, z], [x, top + P / 2, z]
        c = [x, 0, z]
        plane = c[kk] + sg * w / 2
        lo[kk], hi[kk] = sorted((plane - sg * P / 2, plane + sg * P))
        lo[along], hi[along] = c[along] + pos - P / 2, c[along] + pos + P / 2 + (P / 2 if i % 2 else 0)
        m.box(m.detail, m.uniq(name + "_coulure"), *lo, *hi, "wax")
    m.box(bone, m.uniq(name + "_meche"), x - P / 2, top, z - P / 2, x + P / 2, top + 2 * P, z + P / 2, "iron")
    fl = m.bone("flicker_%d" % k, bone, (x, top + P, z))
    pre = "glow_mfl_" if magic else "glow_fl_"
    s = 1.0 if w >= 0.18 else 0.75
    m.box(fl, m.uniq("glow_%s_flamme_0" % name), x - 1.5 * P * s, top + P, z - 1.5 * P * s, x + 1.5 * P * s,
          top + 3.5 * P, z + 1.5 * P * s, pre + "0")
    m.box(fl, m.uniq("glow_%s_flamme_1" % name), x - P * s, top + 3.5 * P, z - P * s, x + P * s, top + 5.5 * P,
          z + P * s, pre + "1")
    m.box(fl, m.uniq("glow_%s_flamme_2" % name), x - P / 2, top + 5.5 * P, z - P / 2, x + P / 2, top + 7 * P,
          z + P / 2, pre + "2")
    if fx:
        m.fx("fx_flame_%d" % k, (x, top + 7.5 * P, z))
    return (x, top + 7 * P, z), (x, top + 3 * P, z)


def wisp(m, name, x, y, z, k, size=1.0):
    """Petite flamme magique flottante (feu follet) : flicker_<k> (glow_mfl), point fx_flame_<k>."""
    fl = m.bone("flicker_%d" % k, None, (x, y, z))
    s = size
    m.box(fl, m.uniq("glow_%s_0" % name), x - 1.5 * P * s, y, z - 1.5 * P * s, x + 1.5 * P * s, y + 3 * P * s,
          z + 1.5 * P * s, "glow_mfl_0")
    m.box(fl, m.uniq("glow_%s_1" % name), x - P * s, y + 3 * P * s, z - P * s, x + P * s, y + 6 * P * s, z + P * s,
          "glow_mfl_1")
    m.box(fl, m.uniq("glow_%s_2" % name), x - P / 2, y + 6 * P * s, z - P / 2, x + P / 2, y + 8.5 * P * s, z + P / 2,
          "glow_mfl_2")
    m.fx("fx_flame_%d" % k, (x, y + 9 * P * s, z))


def skull(m, bone, name, c, s=0.4, yaw=0.0, tilt=0.0, mat="bone", face="skull_face"):
    """Crane 3D pose : voute (s x 0.8 s x 0.95 s), face (image etiree) a l'avant, machoire en retrait, pommettes.
    yaw / tilt : rotation autour de y / de x (degres) ; c = centre du bas de la voute."""
    R = _ry(yaw) @ _rx(tilt)
    cx, cy, cz = c
    out = []

    def rb(nm, lo, hi, faces):
        lo, hi = np.array(lo, float), np.array(hi, float)
        ctr = (lo + hi) / 2
        rel = ctr - np.array([cx, cy, cz])
        wc = np.array([cx, cy, cz]) + R @ rel
        half = (hi - lo) / 2
        if abs(yaw) < 1e-6 and abs(tilt) < 1e-6:
            out.append(m.box(bone, m.uniq(nm), *(wc - half), *(wc + half), faces))
        else:
            bx = m.box(bone, m.uniq(nm), *(wc - half), *(wc + half), faces, rot=R)
            bx.grp = name
            out.append(bx)
    hs = s / 2
    rb(name + "_voute", (cx - hs, cy + 0.12 * s, cz - 0.5 * s), (cx + hs, cy + 0.88 * s, cz + 0.45 * s),
       {"all": mat, "+z": face, "-y": None})
    rb(name + "_machoire", (cx - 0.34 * s, cy, cz - 0.05 * s), (cx + 0.34 * s, cy + 0.2 * s, cz + 0.32 * s),
       {"all": mat, "+z": "teeth", "-y": None})
    rb(name + "_occiput", (cx - 0.4 * s, cy + 0.22 * s, cz - 0.6 * s), (cx + 0.4 * s, cy + 0.76 * s, cz - 0.4 * s),
       {"all": mat, "-y": None})
    return out


def bone_piece(m, bone, name, c, L=0.5, d=0.08, yaw=None, y=0.0, mat="bone"):
    """Os epars au sol : fut et deux tetes doubles (faces paralleles ecartees d'au moins 0.25 d), tourne d'un lacet
    propre (aucune face parallele a un autre os), pose a la hauteur y (enfonce de 1/2 px). d >= 0.07."""
    yaw = m.next_yaw() * (1 if (zlib.crc32(name.encode()) % 2) else -1) if yaw is None else yaw
    R = _ry(yaw)
    cx, cz = c
    y0 = y - P / 2
    if not hasattr(m, "_bonefp"):
        m._bonefp = []
    for (bx, bz, br, btop) in m._bonefp:       # un os pose sur un autre s'y appuie (faces du dessus ecartees)
        if math.hypot(bx - cx, bz - cz) < br + L / 2:
            y0 = max(y0, btop - P / 4)
    m._bonefp.append((cx, cz, L / 2, y0 + 1.5 * d))
    out = []

    def rb(nm, xa, xb, ya, yb, za, zb):
        lo, hi = np.array([xa, ya, za]), np.array([xb, yb, zb])
        wc = np.array([cx, y0, cz]) + R @ ((lo + hi) / 2)
        half = (hi - lo) / 2
        bx = m.box(bone, m.uniq(nm), *(wc - half), *(wc + half), {"all": mat, "-y": None}, rot=R)
        bx.grp = name
        out.append(bx)
    e = L / 2
    rb(name + "_fut", -(e - 0.6 * d), e - 0.6 * d, 0, d, -0.5 * d, 0.5 * d)
    for sgn in (-1, 1):
        a = sorted((sgn * (e - 1.3 * d), sgn * e))
        b = sorted((sgn * (e - 1.0 * d), sgn * (e + 0.3 * d)))
        rb(name + "_tete%d" % (sgn > 0), a[0], a[1], 0, 1.5 * d, -0.2 * d, 0.8 * d)
        rb(name + "_tetb%d" % (sgn > 0), b[0], b[1], 0, 1.25 * d, -0.8 * d, 0.15 * d)
    return out


def ribs(m, bone, name, c, n=3, w=0.3, yaw=0.0, y=0.0):
    """Petite cage thoracique effondree (cotes basses) : colonne et n paires de cotes terminees par un arceau."""
    R = _ry(yaw)
    cx, cz = c
    y0 = y - P / 2
    out = []

    def rb(nm, xa, xb, ya, yb, za, zb):
        lo, hi = np.array([xa, ya, za]), np.array([xb, yb, zb])
        wc = np.array([cx, y0, cz]) + R @ ((lo + hi) / 2)
        half = (hi - lo) / 2
        bx = m.box(bone, m.uniq(nm), *(wc - half), *(wc + half), {"all": "bone", "-y": None}, rot=R)
        bx.grp = name
        out.append(bx)
    L = 0.12 * n + 0.08
    rb(name + "_colonne", -0.035, 0.035, 0, 0.07, -L / 2, L / 2)
    for i in range(n):
        dz = (i - (n - 1) / 2) * 0.12
        ln = w / 2 - 0.02 * i
        rb(name + "_cote%d" % i, -(0.03 + ln), 0.03 + ln, 0, 0.04, dz - 0.0225, dz + 0.0225)
        for sgn in (-1, 1):
            ce = sgn * (0.03 + ln)
            rb(name + "_arc%d%d" % (i, sgn > 0), ce - 0.025, ce + 0.025, 0, 0.1 + 0.03 * i, dz - 0.04, dz + 0.04)
    return out


# ---------------------------------------------------------------- variantes : petits details only_<variante>_*
def variant_marks(m, fronts, tops, seed, runes=4, streaks=5, crusts=4, slime=4, frost=4, ice=True):
    """Details legers propres a chaque variante : runes lumineuses sur les faces avant `fronts`
    (only_necrotique_runes), coulures de sang (only_sang_coulures), croutes de lichen toxique et bave
    (only_impie_lichen), givre et stalactites sur les dessus `tops` (only_spectral_givre)."""
    rng = random.Random(seed)
    on = m.bone("only_necrotique_runes")
    os_ = m.bone("only_sang_coulures")
    oi = m.bone("only_impie_lichen")
    og = m.bone("only_spectral_givre")
    for i in range(runes):
        b = fronts[i % len(fronts)]
        rune(m, on, "rune_%d" % i, b, "+z", rng.uniform(0.35, 0.65), y=rng.uniform(b.lo[1] + 0.12, b.hi[1] - 0.12), s=0.08)
    for i in range(streaks):
        b = fronts[(i * 3 + 1) % len(fronts)]
        streak(m, os_, "sang_%d" % i, b, "+z", rng.uniform(0.25, 0.75), rng.uniform(0.25, 0.6) * (b.hi[1] - b.lo[1]),
               w=P * rng.choice((1.5, 2)), mat="blood", drop=0.05 if i % 2 else 0)
    for i in range(crusts):
        crust(m, oi, "lichen_%d" % i, tops[i % len(tops)], "slime", th=P, cover=rng.uniform(0.5, 0.8), rng=rng)
    for i in range(slime):
        b = fronts[(i * 5 + 2) % len(fronts)]
        streak(m, oi, "bave_%d" % i, b, "+z", rng.uniform(0.2, 0.8), rng.uniform(0.15, 0.4) * (b.hi[1] - b.lo[1]),
               w=P * 1.5, mat="slime", drop=0.04)
    for i in range(frost):
        b = tops[i % len(tops)]
        crust(m, og, "givre_%d" % i, b, "frost", th=P, cover=rng.uniform(0.8, 0.95), rng=rng)
        if ice:
            icicle(m, og, "stalactite_%d" % i, (rng.uniform(b.lo[0] + 0.06, b.hi[0] - 0.06), b.hi[1], b.hi[2] + P),
                   rng.uniform(0.08, 0.16))
    return on, os_, oi, og


# ---------------------------------------------------------------- lumiere cuite (reflets colores sur la pierre)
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


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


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
    """Faux eclairage cuit : chaque face (non lumineuse, non tournee, hors plans / detail / only_*) que les sources
    eclairent recoit sa propre pastille dans la zone de la decoration, peinte pour chaque variante = son materiau
    + le reflet de la couleur magique de la variante."""
    A = m.atlas
    A.reset_zone(m.name)
    zx, zy = ZONES[m.name]
    cands = []
    for b in m.boxes:
        if (b.rot is not None or b.plane or b.name.startswith(("glow", "cut")) or b.only
                or "detail" in [x.name for x in _chain(b.bone)]):
            continue
        for key in KEYS:
            spec = b.faces[key]
            if spec is None or key in b.culled or spec[1] == "@":
                continue
            (ua, us), (va, vs) = UVAX[key]
            wu, hv = (b.hi[ua] - b.lo[ua]) * 16, (b.hi[va] - b.lo[va]) * 16
            W, H = int(math.ceil(wu - 1e-6)), int(math.ceil(hv - 1e-6))
            if spec[1] == "stretch":       # image etiree : la pastille garde la resolution de l'image
                W, H = MATERIALS[spec[0]][0], MATERIALS[spec[0]][1]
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
    for c in cands:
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
            if mode == "stretch":          # texels de l'image -> points de la face
                pts = _face_points(b, key, (ii * (wu / W)).ravel(), (jj * (hv / H)).ravel())
            else:
                pts = _face_points(b, key, ii.ravel(), jj.ravel())
            (ua, us), (va, vs) = UVAX[key]
            if mode == "tile":
                tu = np.floor((us * pts[:, ua] * 16) % RW).astype(int) % RW
                tv = np.floor((vs * pts[:, va] * 16) % RH).astype(int) % RH
            else:
                tu = np.clip(np.floor(ii.ravel()), 0, RW - 1).astype(int)
                tv = np.clip(np.floor(jj.ravel()), 0, RH - 1).astype(int)
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            k, s = fd._axis(key)
            n = np.zeros(3)
            n[k] = s
            f = _light(pts, n, sources)[:, None] ** 0.8
            col = base * (1 - 0.45 * f) + glowc * (0.85 * f)
            arr[py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            arr[py:py + H, px:px + W, 3] = 255
    for b, key, W, H, wu, hv, px, py in placed:
        b.faces[key] = ((px, py, W if b.faces[key][1] == "stretch" else wu, H if b.faces[key][1] == "stretch" else hv), "@")
    if verbose:
        print("  lumiere cuite: %d faces eclairees (%d candidates)" % (len(placed), len(cands)))
    return len(placed)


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


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30), variant=None, hide_detail=False):
    return DL.render(quads(model, variant, hide_detail), np.asarray(tex).astype(float), W, H, eye, target, fov=fov,
                     ortho=ortho, bg=bg)


def cam(model, yaw=-28.0, pitch=22.0, dist=None, fov=26.0, cy=None, zoom=0.86):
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


def icon_png(model, tex, path, yaw=-28.0, pitch=22.0, variant=None, focus=None):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (128 px, sans les os detail), fond transparent, moyenne des pixels
    couverts (les pixels lumineux favorises), couleurs plus franches, liseré sombre."""
    S = 128
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24, zoom=0.74)
    if focus is not None:          # (centre, rayon) : cadrage serre sur l'element principal
        c, rad = np.array(focus[0], float), focus[1]
        d = rad / math.tan(math.radians(12))
        a, e = math.radians(yaw), math.radians(pitch)
        cm = dict(eye=tuple(c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])),
                  target=tuple(c), fov=24)
    im = np.asarray(render(model, tex, S, S, bg=key, variant=variant, hide_detail=True, **cm)).astype(float)
    # masque des faces lumineuses (glow*, hors plans decoupes) : elles l'emportent dans l'icone (couleur de la variante)
    mq = []
    for f in faces_variant(model, variant):
        if "detail" in f["chain"]:
            continue
        cut = DA.is_cut(f["el"])
        t = 2.5 if cut else (1.5 if f["glow"] else 0.5)
        mq.append((f["corners"], [(t, 0.5)] * 4, True, 0))
    mtex = np.array([[[0, 0, 0, 255], [255, 255, 255, 255], [0, 0, 0, 0]]], float)
    gm = np.asarray(DL.render(mq, mtex, S, S, cm["eye"], cm["target"], fov=cm["fov"], bg=(0, 0, 0)))[..., 0] > 127
    cov = ~np.all(im == key, axis=2)
    ys, xs = np.where(cov)
    out = np.zeros((16, 16, 4), np.uint8)
    if len(xs) and focus is not None:
        xs, ys = np.array([0, S - 1]), np.array([0, S - 1])
    if len(xs):
        # recadrage carre sur la silhouette
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        side = max(x1 - x0, y1 - y0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        s0x, s0y = int(round(cx - side / 2)), int(round(cy - side / 2))
        blk = side / 16.0
        for j in range(16):
            for i in range(16):
                a0, a1 = int(s0x + i * blk), int(s0x + (i + 1) * blk)
                b0, b1 = int(s0y + j * blk), int(s0y + (j + 1) * blk)
                a0, b0 = max(0, a0), max(0, b0)
                sub = im[b0:max(b0 + 1, b1), a0:max(a0 + 1, a1)].reshape(-1, 3)
                gsub = gm[b0:max(b0 + 1, b1), a0:max(a0 + 1, a1)].reshape(-1)
                cv = ~np.all(sub == key, axis=1)
                if cv.size and gsub.mean() >= 0.12:          # flamme, symbole ou rune lumineux : sa couleur
                    c = sub[gsub].mean(0)
                    out[j, i, :3] = np.clip((c - c.mean()) * 1.35 + c.mean() * 1.12 + 10, 0, 255).astype(np.uint8)
                    out[j, i, 3] = 255
                    continue
                if cv.size and cv.mean() >= 0.4:
                    col = sub[cv]
                    lum = col.sum(1)
                    wts = 1.0 + (lum > np.percentile(lum, 75)) * 1.2
                    c = (col * wts[:, None]).sum(0) / wts.sum()
                    c = (c - c.mean()) * 1.3 + c.mean()
                    out[j, i, :3] = np.clip(c * 1.1 + 6, 0, 255).astype(np.uint8)
                    out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = a & ~(np.pad(a, 1)[2:, 1:-1] & np.pad(a, 1)[:-2, 1:-1] & np.pad(a, 1)[1:-1, 2:] & np.pad(a, 1)[1:-1, :-2])
    sat = out[..., :3].max(2).astype(int) - out[..., :3].min(2).astype(int)
    edge &= sat < 90
    out[edge, :3] = (out[edge, :3] * 0.62).astype(np.uint8)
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
    """Trous parasites (methode de forge_audit.holes), sans plans (cut_*) ni os detail : [(vue, aire, u, v)]."""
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


def _is_plane(e):
    s = np.abs(np.array(e["to"], float) - np.array(e["from"], float))
    drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
    return s.min() < 1e-6 and len(drawn) <= 1


def audit(model, texs, required=(), verbose=True, max_cubes=400):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et ceux des
    autres caches). Plans (cube d'epaisseur 0 a une seule face) admis s'ils sont nommes cut_* / glow_cut_*.
    Renvoie le rapport ; rep["defects"] doit valoir 0."""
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
    for e in model["elements"]:
        drawn = [k for k, f in e["faces"].items() if f.get("texture") is not None]
        if not drawn:
            probs.append("cube sans face: " + e["name"])
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float))
        if s.min() < 1e-6:
            if len(drawn) > 1:
                probs.append("plan a plusieurs faces: " + e["name"])
            if not DA.is_cut(e["name"]):
                probs.append("plan non nomme cut_: " + e["name"])
        elif s.min() < 16 * MIN_GAP - 1e-6 and len(drawn) > 1:
            probs.append("cube < 1/64: " + e["name"])
    names = set()
    nb = {}
    for g, parent in _bones(model):
        n = g["name"]
        nb[n] = nb.get(n, 0) + 1
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or any(isinstance(c, dict) for c in g["children"]):
                probs.append("os fx non vide: " + n)
            if len(n.split("_")) < 3 or n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
        if n.startswith(("pulse_", "flicker_")):
            if not cubes:
                probs.append("os anime sans cube: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("only_"):
            if n.split("_")[1] not in VARIANTS or len(n.split("_")) < 3:
                probs.append("os only mal nomme: " + n)
            if not cubes:
                probs.append("os only sans cube: " + n)
    for n, c in nb.items():
        if c > 1 and n != "detail":
            probs.append("os en double: %s x%d" % (n, c))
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
    rep["planes"] = sum(1 for e in model["elements"] if _is_plane(e))
    rep["only"] = sorted(n for n in names if n.startswith("only_"))
    rep["anim"] = sorted(n for n in names if n.startswith(("pulse_", "flicker_", "float_", "spin_", "sway_", "wave", "bob_", "flip_")))
    rep["fx"] = sorted(n for n in names if n.startswith("fx_"))
    rep["defects"] = total + len(rep["thin"]) + len(probs)
    if verbose:
        for v in VARIANTS:
            pv_ = rep["per"][v]
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d" % (
                model["name"], v, len(pv_["coplanar"]), len(pv_["alpha"]), pv_["alpha_texels"], len(pv_["holes"])))
            for p in pv_["coplanar"][:8]:
                print("     %s.%s ~ %s.%s d=%.4fpx" % p)
            for p in pv_["alpha"][:4]:
                print("     alpha %s" % (p,))
            for h in pv_["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d) fins=%d contrat=%s only=%s" % (
            model["name"], rep["cubes"], rep["planes"], len(rep["thin"]), probs, rep["only"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def prune(m, verbose=True):
    """Retire les boites entierement cachees (aucune face dessinee apres masquage) : mottes noyees dans un socle..."""
    m._cull()
    gone = []
    for b in list(m.boxes):
        if all(b.faces[k] is None or k in b.culled for k in KEYS):
            m.boxes.remove(b)
            b.bone.boxes.remove(b)
            gone.append(b.name)
    if verbose and gone:
        print("  prune: %d boites invisibles retirees %s" % (len(gone), gone[:6]))
    return gone


def fix_planes(m, passes=12, verbose=True):
    """Ecarte les PLANS (cut_*) et les petits objets TOURNES (os epars, cranes : groupe grp) de toute face parallele
    a moins de 1/64 qui les recouvre : translation (du plan, ou du groupe entier) le long de la normale du conflit par
    pas de 1/32 (alternes +/-), variante par variante. Ni le resolveur ni le masquage ne les deplacent."""
    units = {}
    for b in m.boxes:
        if b.plane:
            units[b.name] = [b]
        elif b.rot is not None and getattr(b, "grp", None):
            units.setdefault("grp:" + b.grp, []).append(b)
    owner = {}
    for key, bs in units.items():
        for b in bs:
            owner[b.name] = key
    if not units:
        return 0
    moved = {}
    for it in range(passes):
        model = m.to_json(b"")
        bad = {}
        for v in VARIANTS:
            for f, g, dd in DA.parallel_pairs(faces_variant(model, v)):
                for a in (f, g):
                    if a["el"] in owner:
                        n = np.array(a["n"], float)
                        if abs(n[1]) > 0.9:
                            n = np.array([0.0, 1.0, 0.0])
                        bad.setdefault(owner[a["el"]], n)
                        break
        if not bad:
            if verbose and moved:
                print("  fix_planes: %d plans / objets deplaces en %d passes" % (len(moved), it))
            return len(moved)
        for key, n in bad.items():
            k = moved.get(key, 0) + 1
            moved[key] = k
            step = (1 if k % 2 else -1) * MIN_TH * ((k + 1) // 2)
            for b in units[key]:
                b.lo = b.lo + n * step
                b.hi = b.hi + n * step
    print("  fix_planes: conflits restants apres %d passes" % passes)
    return len(moved)


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites (methode necrolib_c) : retire le plus petit detail only_<v> qui borde un trou
    propre a la variante v, sinon grossit de 1/32 les plus petites boites communes qui le bordent."""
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
            faces = [f for f in faces_variant(model, v) if "detail" not in f["chain"] and not DA.is_cut(f["el"])]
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
                    common = sorted([bx for bx in boxes if bx.rot is None and not bx.only and not bx.plane
                                     and grown.get(id(bx), 0) < 2],
                                    key=lambda bx: (bx.name.startswith(("terre", "monticule")), float(np.prod(bx.hi - bx.lo))))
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
                g = np.array([P / 2, 0.0 if bx.name.startswith(("terre", "monticule")) else P / 2, P / 2])
                bx.lo = bx.lo - g      # la terre ne grossit qu'a l'horizontale (hauteurs distinctes conservees)
                bx.hi = bx.hi + g
                if bx.lo[1] < 0:
                    bx.lo[1] = 0.0
                grown[id(bx)] = grown.get(id(bx), 0) + 1
        m.resolve(verbose=False)
    return passes


# ---------------------------------------------------------------- planches de comparaison
def board(model, name, yaw=-28.0, pitch=22.0, label="", suffix=""):
    """Planche : la case de reference, le rendu 3/4 (necrotique) a la meme echelle, les 4 variantes cote a cote,
    puis face / profil / dos / dessus."""
    A = atlas()
    W, H = 420, 330
    ref = Image.open(os.path.join(REFDIR, REF_CELLS[name])).convert("RGB")
    rs = 2 * H / ref.height
    ref = ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)
    cm = cam(model, yaw, pitch)
    big = render(model, A.arr["necrotique"], ref.width, ref.height, variant="necrotique", bg=(16, 14, 18),
                 **cam(model, yaw, pitch, zoom=0.66))
    row = [(v, render(model, A.arr[v], W, H, variant=v, **cm)) for v in VARIANTS]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.1
    row2 = [("face ortho (sang)", render(model, A.arr["sang"], W, H, eye=(c[0], c[1], 40), target=tuple(c), ortho=span,
                                         variant="sang")),
            ("profil gauche (impie)", render(model, A.arr["impie"], W, H, eye=(-40, c[1], c[2]), target=tuple(c),
                                             ortho=span, variant="impie")),
            ("3/4 dos (spectral)", render(model, A.arr["spectral"], W, H, variant="spectral", **cam(model, 150, 22))),
            ("dessus (necrotique)", render(model, A.arr["necrotique"], W, H, eye=(c[0], c[1] + 40, c[2] + 0.01),
                                           target=tuple(c), ortho=span, variant="necrotique"))]
    sw = max(2 * ref.width + 24, 4 * (W + 8) + 8)
    sh = Image.new("RGB", (sw, ref.height + 2 * (H + 26) + 40), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(big, (16 + ref.width, 24))
    dr.text((20 + ref.width, 26), "modele (necrotique), meme cadrage 3/4", fill=(235, 225, 200))
    y = 24 + ref.height + 6
    for rw in (row, row2):
        for k, (t, im) in enumerate(rw):
            sh.paste(im, (8 + k * (W + 8), y + 18))
            dr.text((12 + k * (W + 8), y + 2), t, fill=(235, 225, 200))
        y += H + 26
    out = os.path.join(OUT, "e_%s%s.png" % (name.replace("necro_", ""), suffix))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition
def finish(m, light, required=(), sources=(), yaw=-28.0, pitch=22.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", suffix="", icon_focus=None):
    """resolve + plans + trous + lumiere cuite + export (.bbmodel x 2) + 4 descripteurs + 4 icones + audit + planche."""
    prune(m)
    m.resolve(verbose=verbose)
    fix_planes(m)
    fix_holes(m)
    prune(m)
    fix_planes(m)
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
                    "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "variant": v,
                    "group": GROUP}
            p = os.path.join(ASSETS, "necro/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, variant=v,
                     focus=icon_focus)
    print("%s: %d cubes, taille %.2f x %.2f x %.2f, etendue %s, %d colliders, light %d" % (
        m.name, len(model["elements"]), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], ["%.2f" % x for x in ext],
        len(m.colliders), light))
    rep = audit(model, A.arr, required, verbose=True)
    rep["size"] = (float(hi[0] - lo[0]), float(hi[1] - lo[1]), float(hi[2] - lo[2]))
    rep["colliders"] = len(m.colliders)
    board(model, m.name, yaw=yaw, pitch=pitch, suffix=suffix,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])))
    return model, rep


def icons_sheet():
    """Planche des 28 icones (x8) : out137/e_icones.png."""
    S = 8
    sh = Image.new("RGBA", (len(VARIANTS) * (16 * S + 10) + 10, len(DECOS) * (16 * S + 22) + 10), (40, 38, 44, 255))
    dr = ImageDraw.Draw(sh)
    for j, name in enumerate(DECOS):
        for i, v in enumerate(VARIANTS):
            p = os.path.join(ASSETS, "textures/item/%s_%s.png" % (name, v))
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert("RGBA").resize((16 * S, 16 * S), Image.NEAREST)
            x, y = 10 + i * (16 * S + 10), 10 + j * (16 * S + 22)
            sh.alpha_composite(im, (x, y + 12))
            dr.text((x, y), "%s %s" % (name.replace("necro_", ""), v), fill=(230, 220, 200, 255))
    out = os.path.join(OUT, "e_icones.png")
    sh.save(out)
    print("planche:", out)
    return out


GENERATORS = ("ensemble_tombes", "stele_necromancienne", "groupement_tombes", "tombe_effondree", "ensemble_steles",
              "tombes_niche", "tombe_monumentale")

if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    reps = {}
    for w in which:
        mod = importlib.import_module("generate_necro_" + w)
        _model, rep = mod.main()
        reps[w] = rep
        total += rep["defects"]
    icons_sheet()
    for w, rep in reps.items():
        print("%-22s %3d cubes (plans %2d) %4.2f x %4.2f x %4.2f  colliders %d  anim %s  fx %s  defauts %d" % (
            w, rep["cubes"], rep["planes"], rep["size"][0], rep["size"][1], rep["size"][2], rep["colliders"],
            rep["anim"], rep["fx"], rep["defects"]))
    print("GROUPE E : DEFAUTS TOTAUX = %d" % total)
