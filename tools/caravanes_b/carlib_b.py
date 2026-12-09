"""Bibliotheque des CARAVANES DE VOYAGE 6 a 10 (1.42.0, equipe D) : industrielle, ruines, corsaire, archimage,
chasseur_dragons. Une caravane par generateur :

    python3 tools/caravanes_b/generate_caravane_<id>.py        (ou : python3 tools/caravanes_b/carlib_b.py all)

Copie adaptee de tools/bataille/batlib_o.py (boites et plans, reperes tournes, materiaux peints, resolveur des faces
coplanaires, trous parasites, rendu, icone, audit) ; les caravanes 1 a 5 (equipe C) sont dans tools/caravanes/.

FICHIERS (par caravane <id>) :
    src/main/resources/assets/medievalships/models/entity/caravane_<id>.bbmodel  (+ copie blockbench/caravane_<id>.bbmodel)
    textures/entity/caravane_<id>.png      atlas propre a la caravane (1024 x 1024, 32 px / bloc sur les faces
                                           plaquees, embarque dans le .bbmodel)
    textures/item/caravane_<id>.png        icone 16 x 16 (rendu 3/4 reduit, lisere sombre, comme les decorations)
    caravanes/caravane_<id>.json           descripteur (section 6 du brief 1.42 : seats, hitch, shaft_length,
                                           horse_offset, reins, wheels, boxes, dimensions, camera_focus,
                                           sound_anchors, lights, particles, sound_profile, theme)

REPERE (celui de fr.medievalships.vehicle.PilotedVehicle) : blocs, +Z = AVANT (Blockbench nord), +Y haut, +X = GAUCHE
de la caravane (cote du conducteur assis : sa main gauche), origine au sol sous le centre de la caisse ; 16 px = 1 bloc.
Les os ont la meme origine que dans le .bbmodel (Blockbench : x et z inverses, x 16). Les lacets (yaw) des places
sont en degres Minecraft locaux (0 = +Z, 90 = -X, 270 = +X), la position = centre du dessus de l'assise.

OS ANIMES (noms exacts, section 6) :
    roue_av_g, roue_av_d, roue_ar_g, roue_ar_d   pivot = moyeu, rotation sur X (g = gauche = +X)
    train_avant      pivot = cheville ouvriere (x = 0, z = essieu avant) : roues avant + essieu + sellette
    brancards        pivot = point d'attelage = MEME AXE VERTICAL que train_avant (x = 0, z = essieu avant) : les
                     deux os tournent du meme lacet (cheval - caravane) autour de cet axe, rien ne se decroche
    caisse           tout ce qui est suspendu (chassis, caisse, toit, decor) ; essieu arriere et ressorts = os racine
    lanterne_<n>     pivot = crochet ; vitres glow_*            banniere_<n>, tissu_<n>, rideau_<n> : pivot = bord fixe
    bagage_<n>       pivot = base du bagage                     cristal_<n> : cubes glow_* (pulsation)
    engrenage_<axe>_<n> (axe x / y / z dans le nom), piston_<n> (va-et-vient sur Y), cheminee (pivot = sommet,
    emetteur de fumee). Tous ces os sont sous caisse.

AUDIT (zero defaut exige) : faces coplanaires qui se recouvrent, cubes < 1/64 (hors plans a une face), texels alpha
autres que 0 / 255, faces pleines sur texels transparents, trous parasites (fentes, trous d'epingle), rien sous le sol,
contrat des os ci-dessus, <= 900 cubes.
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
import forgelib_deco as fd  # noqa: E402  (Painter, Bone, Box, Model)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
# planches et diagnostics : dossier hors depot (variable CARAVANES_B_OUT), build/caravanes_b par defaut
OUT = os.environ.get("CARAVANES_B_OUT", os.path.join(ROOT, "build", "caravanes_b"))
TEX = 1024
TS = 2              # densite de texture : chaque materiau est peint au double de sa taille nominale (32 px / bloc)
T = 64
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
SAFE_GAP = MIN_GAP * 1.12      # marge du resolveur (arrondis des rotations a 1e-4 px)
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade
MAX_CUBES = 1600

# ---------------------------------------------------------------- palette (V = palette de la caravane en cours)
BASE_PAL = dict(
    wood="7a5230", wood_l="a2733f", wood_d="4a2e16", wood_g="6a5a46", wood_h="c08e52", wood_dd="2e1c0c",
    crate="8a5e30", crate_l="b4824a", crate_d="4a3016",
    bark="9a6c3a", bark_l="c49456", bark_d="5a3a1c",
    moss="5e7c2a", moss_l="88a83e", moss_d="34481a", moss_h="b4c858",
    stone="7c7a76", stone_l="a6a39c", stone_d="4c4a46", mortar="34322e",
    dirt="5a4230", dirt_l="7a5c40", dirt_d="33251a",
    iron="4a4744", iron_l="7a7670", iron_d="262422", iron_h="a8a298", rust="8a5226", rust_l="b06a30",
    rope="b8955a", rope_l="dcc08a", rope_d="7a5c32",
    linen="d8d2c2", linen_l="f0ece2", linen_d="a49c8a", blood="7e1812", blood_l="a8261c",
    jute="9e8658", jute_l="c0a674", jute_d="6a5634",
    steel="aeb2b6", steel_l="e2e6e8", steel_d="62666a", steel_h="f2f4f4", steel_dd="3a3c40",
    gl="ffe08a", g="ffb43c", gd="d0741a", gw="fff6d0",
    paper="e2d4b0", paper_d="b09a70", ink="5a3e22",
    gold="d8a83a", gold_l="f4d070", gold_d="8a5c18", brass="b8782c", brass_l="dca050", brass_d="6e4416",
    leather="6a3e22", leather_l="8e5a34", leather_d="3a200e",
    # peinture des panneaux, toile du toit, tissu (rideaux, coussins), banniere, embleme, garniture metallique
    pan="3a4a6a", pan_l="566a92", pan_d="222c42", pan_dd="141a28",
    can="d6c8a4", can_l="ece0c0", can_d="a89a78", can_dd="6e644c",
    cur="8a2a24", cur_l="b0443a", cur_d="561814",
    ban="2a3a6a", ban_l="42568e", ban_d="18223e", ban_dd="0c1222",
    emb="e2b448", emb_l="fadc80", emb_d="8a6418",
    trim="d0a040", trim_l="f2d47a", trim_d="7e5414", trim_h="fff0b0",
    win="ffc861", win_l="fff0b8", win_d="d0782a",
    copper="b86a3a", copper_l="e09a62", copper_d="6e3618",
    crys="b070ff", crys_l="e2c4ff", crys_d="6a2aa8", crys_h="ffffff",
    bone="d8ceb0", bone_l="f2ead2", bone_d="9a8e70", bone_dd="5e5440",
)
V = {k: rgb(c) for k, c in BASE_PAL.items()}


def set_palette(over):
    """Palette de la caravane : BASE_PAL completee / remplacee par over (hex)."""
    V.clear()
    for k, c in BASE_PAL.items():
        V[k] = rgb(c)
    for k, c in over.items():
        V[k] = rgb(c) if isinstance(c, str) else tuple(c)


# ---------------------------------------------------------------- peintres propres aux caravanes
def _plate_rivets(p, step=8, col=None, colh=None, off=4):
    col = col or V["trim_d"]
    colh = colh or V["trim_l"]
    for j in range(off, p.h, step):
        for i in range(off, p.w, step):
            p.put(i, j, colh)
            p.put(i + 1, j + 1, col)


def _painted_boards(p, horizontal=True, bh=(5, 6), chip=0.05, grime=True):
    """Planches peintes (couleur pan) : joints sombres, arete claire, ecailles de peinture laissant voir le bois,
    salissure en bas."""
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
        tone = p.jit(V["pan"], 6)
        for dj in range(h):
            for i in range(W):
                if dj == h - 1:
                    c = V["pan_dd"]
                elif dj == 0:
                    c = mix(tone, V["pan_l"], 0.45)
                else:
                    c = shade(tone, 1.0 + 0.05 * math.sin(i * 0.3 + j * 1.3 + dj))
                put(i, j + dj, p.jit(c, 3))
        j += h
    for _ in range(int(W * H * chip / 6)):          # ecailles : bois apparent
        i0, j0 = rng.randrange(W), rng.randrange(H)
        for _k in range(rng.randint(2, 6)):
            put(i0 % W, j0 % H, p.jit(mix(V["wood"], V["wood_d"], rng.random() * 0.4), 5))
            i0 += rng.choice((0, 1, 1))
            j0 += rng.choice((0, 0, 1))
    if grime:
        for i in range(W):
            for dj in range(3):
                jj = H - 1 - dj if horizontal else H - 1 - dj
                if rng.random() < 0.5 - dj * 0.15:
                    put(i, jj, mix(V["pan_d"], V["dirt_d"], 0.4))


def p_trim(p):
    """Garniture metallique de la caravane (or, laiton, cuivre ou fer selon la palette) : bandes brossees, reflets."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = (i + j * 3) % 9
            c = V["trim"]
            if k == 0:
                c = mix(V["trim"], V["trim_l"], 0.6)
            elif k in (5, 6):
                c = mix(V["trim"], V["trim_d"], 0.35)
            if (i * 7 + j * 13) % 41 == 0:
                c = V["trim_h"]
            p.put(i, j, p.jit(c, 4))
    _plate_rivets(p, 16, V["trim_d"], V["trim_h"], 3)


def p_cut_curtain(p):
    """Rideau (couleur cur) : plis verticaux ombres, ourlet de garniture en bas, embrasse au tiers, bas un peu
    effiloche ; alpha 0 sur les cotes du bas (rideau retrousse)."""
    w, h = p.w, p.h
    p.clear_all(V["cur_d"])
    for j in range(h):
        t = j / max(1, h - 1)
        pinch = 0.0
        if 0.45 < t < 0.62:
            pinch = 0.3                                   # resserre par l'embrasse
        elif t >= 0.62:
            pinch = 0.3 * (1 - (t - 0.62) / 0.38)
        half = (w / 2) * (1 - pinch)
        for i in range(w):
            if abs(i + 0.5 - w / 2) > half:
                continue
            f = math.sin((i + 0.5) / w * math.pi * 4 + 0.4) * 0.5 + 0.5
            c = mix(V["cur_d"], V["cur_l"], f * 0.8)
            if j >= h - 2:
                c = V["trim"] if j == h - 2 else V["trim_d"]
            p.put(i, j, p.jit(c, 3))
    j0 = int(h * 0.52)
    for i in range(w):
        for dj in range(2):
            if p.alpha(i, j0 + dj):
                p.put(i, j0 + dj, V["trim_l"] if dj == 0 else V["trim_d"])


def p_glow_window(p):
    """Fenetre eclairee de l'interieur (1.45) : lumiere chaude plus vive en haut (lanterne pendue au plafond), plus
    sourde en bas (banquette en ombre), rideaux tires sur les cotes, bandeau de vitrail en losanges en haut, croisillons
    sombres avec ombre portee sur le verre, reflet en biais dans chaque carreau."""
    w, h = p.w, p.h
    cx, cy = w / 2, h * 0.36
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - cx) / (w / 2), (j + 0.5 - cy) / (h * 0.62))
            c = mix(V["win_l"], V["win"], min(1.0, d * 1.15))
            c = mix(c, V["win_d"], max(0.0, min(1.0, d - 0.65)))
            if j >= h * 0.72:                                   # banquette et bas de la piece, dans l'ombre
                c = mix(c, V["win_d"], 0.35 + 0.1 * ((i + j) % 2))
            p.put(i, j, p.jit(c, 3))
    for i in (1, w - 2):                                          # rideaux tires, eclaires par transparence
        for j in range(4, h - 1):
            f = 0.5 + 0.5 * math.sin(j * 1.3 + i)
            p.put(i, j, p.jit(mix(V["win_d"], V["cur_l"], 0.35 + 0.25 * f), 3))
    tints = [V["cur_l"], V["emb_l"], V["ban_l"], V["emb_l"]]
    for j in range(1, 4):                                         # vitrail en losanges (bandeau haut)
        for i in range(1, w - 1):
            k = ((i + (j % 2) * 2) // 2) % len(tints)
            c = mix(V["win_l"], tints[k], 0.55)
            if (i + j) % 4 == 0:
                c = mix(V["wood_dd"], V["win_d"], 0.3)            # plomb du vitrail
            p.put(i, j, p.jit(c, 3))
    dark = mix(V["wood_dd"], V["win_d"], 0.2)
    for i in range(w):
        p.put(i, 0, dark)
        p.put(i, h - 1, dark)
        p.put(i, 4, dark)
        p.put(i, h // 2 + 2, dark)
        if 0 < i < w - 1:
            p.put(i, h // 2 + 3, mix(p.get(i, h // 2 + 3), V["win_d"], 0.45))     # ombre portee du croisillon
            p.put(i, 5, mix(p.get(i, 5), V["win_d"], 0.4))
    for j in range(h):
        p.put(0, j, dark)
        p.put(w - 1, j, dark)
        if j > 4:
            p.put(w // 2, j, dark)
            if 0 < j < h - 1:
                p.put(w // 2 + 1, j, mix(p.get(w // 2 + 1, j), V["win_d"], 0.35))
    for (i0, j0) in ((2, 6), (w // 2 + 2, 6), (2, h // 2 + 4), (w // 2 + 2, h // 2 + 4)):   # reflets en biais
        for t in range(2):
            if 0 < i0 + t < w - 1 and 0 < j0 + 1 - t < h - 1:
                p.put(i0 + t, j0 + 1 - t, mix(p.get(i0 + t, j0 + 1 - t), (255, 250, 235), 0.4))


def p_glow_lamp(p):
    """Vitre de lanterne allumee, teinte de la caravane (g / gl / gd / gw), 1.45 : flamme en goutte (coeur blanc,
    corps jaune, pointe orangee) sur sa meche et son bec sombres, halo chaud, suie en haut du verre, montants du cadre
    en ombre sur les bords, reflet en biais."""
    w, h = p.w, p.h
    cx, jb, jt = w / 2, h * 0.8, h * 0.28                         # base et pointe de la flamme
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - cx) / (w / 2), (j + 0.5 - h * 0.58) / (h / 2))
            c = mix(V["gl"], V["g"], min(1.0, d * 1.3))
            c = mix(c, V["gd"], max(0.0, min(1.0, d * 1.2 - 0.55)))
            if j < 3:                                             # suie sous le chapeau
                c = mix(c, V["gd"], 0.5 - 0.15 * j)
            if i in (0, w - 1):
                c = mix(c, V["gd"], 0.55)
            p.put(i, j, p.jit(c, 3))
    for j in range(h):                                            # flamme
        t = (jb - (j + 0.5)) / (jb - jt)
        if not 0.0 <= t <= 1.0:
            continue
        r = 0.2 * w * (1.0 - t) ** 0.75 * min(1.0, 0.45 + 2.2 * t)
        for i in range(w):
            dx = abs(i + 0.5 - cx)
            if dx < r * 0.5 and t < 0.75:
                p.put(i, j, V["gw"])
            elif dx < r:
                p.put(i, j, mix(V["gl"], V["g"], 0.6) if t > 0.7 else V["gl"])
            elif dx < r + 1.0:
                p.put(i, j, mix(p.get(i, j), V["gl"], 0.5))
    jw = int(jb)
    for i in range(w):                                            # meche et bec du bruleur
        if abs(i + 0.5 - cx) < 1.0:
            p.put(i, jw, mix(V["gd"], (40, 24, 12), 0.5))
        if abs(i + 0.5 - cx) < w * 0.3:
            for jj in range(jw + 1, min(h - 1, jw + 3)):
                p.put(i, jj, mix(V["gd"], (40, 24, 12), 0.35 + 0.15 * (jj - jw)))
    hi = mix(V["gw"], (255, 255, 255), 0.5)
    for t in range(3):                                            # reflet du verre
        p.put(1 + t, 5 - t, hi)
    for i in range(w):
        p.put(i, 0, V["gd"])
        p.put(i, h - 1, V["gd"])


def p_door(p):
    """Porte laterale : planches verticales peintes, cadre, pentures de fer, anneau et serrure (garniture)."""
    w, h = p.w, p.h
    rng = p.rng
    x = 0
    while x < w:
        sw = rng.choice((3, 4))
        tone = p.jit(mix(V["pan"], V["wood"], 0.15), 6)
        for di in range(sw):
            for j in range(h):
                c = tone if di < sw - 1 else V["pan_dd"]
                if di == 0:
                    c = mix(tone, V["pan_l"], 0.35)
                p.put(x + di, j, p.jit(c, 3))
        x += sw
    for jj in (3, h - 5):
        for i in range(1, w - 1):
            p.put(i, jj, V["iron_l"])
            p.put(i, jj + 1, V["iron_d"])
        p.put(1, jj, V["iron_h"])
    ci, cj = w - 4, h // 2
    for (di, dj) in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        p.put(ci + di, cj + dj, V["trim"])
    p.put(ci, cj, V["trim_d"])
    for i in range(w):
        p.put(i, 0, V["wood_dd"])
    for j in range(h):
        p.put(0, j, V["wood_dd"])
        p.put(w - 1, j, V["wood_dd"])


def p_hubcap(p):
    """Chapeau de moyeu : disque de garniture bombe (clair en haut a gauche, sombre en bas a droite), liseré sombre,
    quatre rivets, reflet (1.45)."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            t = ((i + 0.5 - w / 2) + (j + 0.5 - h / 2)) / w            # bombe : lumiere en haut a gauche
            c = mix(V["trim"], V["trim_l"] if t < 0 else V["trim_d"], min(1.0, abs(t) * 1.2))
            if r >= 0.75:
                c = V["trim_d"]
            elif r < 0.3:
                c = V["trim_l"]
            p.put(i, j, p.jit(c, 3))
    for (i, j) in ((1, h // 2), (w - 2, h // 2), (w // 2, 1), (w // 2, h - 2)):
        p.put(i, j, mix(V["trim_d"], (30, 20, 10), 0.3))
    p.put(2, 2, V["trim_h"])


def p_rai_f(key="wood"):
    """1.45 : rai de roue biseaute (image etiree ; la hauteur suit le rai : haut = jante, bas = moyeu) : arete claire
    qui prend la lumiere, face mediane, flanc ombre, fil du bois en long, ombre de la jante en haut et du moyeu en bas."""
    def paint(p):
        dd, d, b, lt, hl = _tone5(key)
        w, h = p.w, p.h
        cols = [mix(dd, d, 0.5), hl, lt, mix(b, lt, 0.35), b, mix(d, dd, 0.5)]
        rng = p.rng
        fib = [rng.randrange(1, w - 1) for _ in range(2)]
        for j in range(h):
            occ = 0.0
            if j < 2:
                occ = 0.5 - 0.22 * j
            elif j >= h - 3:
                occ = 0.2 + 0.18 * (j - (h - 3))
            for i in range(w):
                c = cols[min(len(cols) - 1, i * len(cols) // w)]
                if i in fib and rng.random() < 0.6:
                    c = mix(c, d, 0.45)
                if i == 1 and rng.random() < 0.12:
                    c = hl
                p.put(i, j, p.jit(mix(c, dd, occ), 3))
    return paint


def p_jante_f(key="wood"):
    """1.45 : flanc de jante (image etiree ; largeur = le long de la jante, haut = sous le bandage) : ombre du bandage,
    bois a fil tangent, arete interieure claire, joints sombres aux bouts du segment, cheville de fer."""
    def paint(p):
        dd, d, b, lt, hl = _tone5(key)
        w, h = p.w, p.h
        rng = p.rng
        for j in range(h):
            for i in range(w):
                if j == 0:
                    c = mix(dd, d, 0.3)
                elif j == h - 1:
                    c = lt
                else:
                    c = mix(b, d, 0.35) if j == 1 else b
                    if rng.random() < 0.18:
                        c = mix(c, d, 0.5)
                if i in (0, w - 1):
                    c = mix(c, dd, 0.6)
                p.put(i, j, p.jit(c, 3))
        p.put(w // 2, 1, V["iron_l"])
        p.put(w // 2, 2, V["iron_d"])
    return paint


def p_jante_lod_f(key="wood"):
    """1.45 : flanc de jante du LOD, qui porte aussi le bandage : bande de fer en haut (arete polie, ombre dessous),
    puis le bois de la jante."""
    jante = p_jante_f(key)

    def paint(p):
        jante(p)
        dd, d = _tone5(key)[:2]
        w = p.w
        for i in range(w):
            p.put(i, 0, mix(V["iron_l"], V["iron_h"], 0.4))
            p.put(i, 1, V["iron_d"] if i in (0, w - 1) else V["iron"])
            p.put(i, 2, p.jit(mix(dd, d, 0.3), 3))                # ombre du bandage sur la jante
        p.put(w // 2, 1, V["iron_h"])
    return paint


def p_bandage(p):
    """1.45 : flanc du bandage de fer : arete haute polie, fer sombre, ombre sous l'arete basse, boulon central
    (tete claire, ombre), points de rouille."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["iron_l"], V["iron_h"], 0.5) if j == 0 else (V["iron_d"] if j == h - 1 else V["iron"])
            if j == 0 and (i * 5) % 7 == 0:
                c = V["iron_l"]
            p.put(i, j, p.jit(c, 3))
    for i in (w // 2,):
        p.put(i, 1, V["iron_h"])
        p.put(i + 1, 1, V["iron_d"])
    for i in range(1, w, 5):
        if p.rng.random() < 0.6:
            p.put(i, h - 1, p.jit(V["rust"], 6))


def p_bande_roul(p):
    """1.45 : bande de roulement du bandage (largeur = le long de l'essieu) : milieu poli par la route, bords sombres,
    boue dans les angles."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            e = abs(i + 0.5 - w / 2) / (w / 2)
            c = mix(mix(V["iron_l"], V["iron_h"], 0.4), V["iron"], min(1.0, e * 1.1)) if e < 0.7 else V["iron_d"]
            if e > 0.6 and rng.random() < 0.2:
                c = mix(V["dirt_d"], V["iron_d"], 0.4)
            p.put(i, j, p.jit(c, 3))


def p_moyeu_f(key="wood"):
    """1.45 : flanc du moyeu (image etiree ; largeur = le long de l'essieu) : deux cercles de fer peints (arete claire,
    ombre portee), bois au fil en long entre eux, ombre aux deux bouts."""
    def paint(p):
        dd, d, b, lt, hl = _tone5(key)
        w, h = p.w, p.h
        rng = p.rng
        bands = (2, 3, w - 4, w - 3)
        for j in range(h):
            for i in range(w):
                c = b if (i + j) % 5 else mix(b, lt, 0.4)
                if rng.random() < 0.15:
                    c = mix(c, d, 0.5)
                if i in (0, w - 1):
                    c = dd
                elif i in (1, w - 2):
                    c = mix(c, dd, 0.4)
                if i in bands:
                    c = V["iron_l"] if i in (2, w - 4) else V["iron_d"]
                    if j % 4 == 1:
                        c = V["iron_h"] if i in (2, w - 4) else V["iron"]
                elif i in (4, w - 5):
                    c = mix(c, dd, 0.35)
                if j == 0:
                    c = mix(c, lt, 0.3)
                elif j == h - 1:
                    c = mix(c, dd, 0.35)
                p.put(i, j, p.jit(c, 3))
    return paint


def p_cut_medallion(p):
    """Medaillon rond du fronton : disque de garniture, anneau sombre, embleme simplifie (EMBLEM) au centre."""
    w, h = p.w, p.h
    p.clear_all(V["trim_d"])
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            if r > 1.0:
                continue
            c = V["trim"] if r > 0.78 else (V["trim_d"] if r > 0.66 else V["ban"])
            if r > 0.78 and (i + j) % 3 == 0:
                c = V["trim_l"]
            p.put(i, j, p.jit(c, 3))
    EMBLEM[0](p, w / 2, h / 2, w * 0.3, small=True)


def p_cushion(p):
    """Coussin / couverture (couleur cur) : capitons, coutures."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            u, v = (i % 8) - 3.5, (j % 8) - 3.5
            r = math.hypot(u, v) / 5
            c = mix(V["cur_l"], V["cur_d"], min(1.0, r))
            if i % 8 == 0 and j % 8 == 0:
                c = V["trim_d"]
            p.put(i, j, p.jit(c, 3))


def p_bedroll_side(p):
    """Couverture roulee (flanc) : rayures de laine, sangle de cuir peinte separement."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            band = (j // 3) % 3
            c = (V["cur"], V["linen_d"], V["cur_d"])[band]
            if i % 5 == 0:
                c = shade(c, 0.9)
            p.put(i, j, p.jit(c, 4))


def p_bedroll_end(p):
    """Couverture roulee (bout) : spirale."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            dx, dy = i + 0.5 - w / 2, j + 0.5 - h / 2
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            s = (r - a / (2 * math.pi) * 2.2) % 2.2
            c = V["cur_l"] if s < 1.1 else V["cur_d"]
            if r > w / 2 - 0.8:
                c = V["cur_d"]
            p.put(i, j, p.jit(c, 3))


def p_copper(p):
    """Cuivre des tuyaux : bandes de reflet le long de u, patine verte dans les creux, colliers sombres."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = j % 8
            c = (V["copper_l"], V["copper"], V["copper"], V["copper"], mix(V["copper"], V["copper_d"], 0.4),
                 V["copper_d"], V["copper"], mix(V["copper"], V["copper_l"], 0.4))[k]
            if i % 32 in (30, 31):
                c = V["copper_d"]
            if (i * 5 + j * 11) % 37 == 0:
                c = mix(c, rgb("4a8a6a"), 0.6)
            p.put(i, j, p.jit(c, 4))


def p_glow_core(p):
    """Lueur pleine (braises, cristal, foyer) : coeur clair, bords de la teinte g / gd."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(V["gw"], V["gl"], min(1, d * 1.5))
            c = mix(c, V["g"], max(0.0, min(1.0, d * 1.4 - 0.5)))
            p.put(i, j, p.jit(c, 5))


def p_crystal(p):
    """Cristal lumineux : facettes (bandes diagonales claires et sombres), arete blanche."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = (i + j // 2) % 6
            c = (V["crys_l"], V["crys"], V["crys"], mix(V["crys"], V["crys_d"], 0.5), V["crys_d"], V["crys"])[k]
            if i == 0 or j == 0:
                c = mix(c, V["crys_h"], 0.5)
            p.put(i, j, p.jit(c, 4))


# ---------------------------------------------------------------- emblemes (bannieres, medaillons)
def _disc(p, cx, cy, r, c, cut=False):
    for j in range(int(cy - r - 1), int(cy + r + 2)):
        for i in range(int(cx - r - 1), int(cx + r + 2)):
            if math.hypot(i + 0.5 - cx, j + 0.5 - cy) <= r and (cut or p.alpha(i, j)):
                p.put(i, j, c)


def _ring(p, cx, cy, r0, r1, c):
    for j in range(int(cy - r1 - 1), int(cy + r1 + 2)):
        for i in range(int(cx - r1 - 1), int(cx + r1 + 2)):
            d = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
            if r0 <= d <= r1 and p.alpha(i, j):
                p.put(i, j, c)


def emblem_default(p, cx, cy, s, small=False):
    _ring(p, cx, cy, s * 0.5, s, V["emb"])


EMBLEM = [emblem_default]        # embleme de la caravane en cours (remplace par set_emblem)


def set_emblem(fn):
    EMBLEM[0] = fn


# 1.48 : ornement peint au centre des panneaux encadres (panneau, panneau_l) : f(p, cx, cy, r) a la place du losange
# commun (cx, cy = centre, r = demi-taille de l'ornement en texels ; p.s = densite). None : le losange.
PANEL_ORNAMENT = [None]


def set_panel_ornament(fn):
    PANEL_ORNAMENT[0] = fn


def p_cut_flag(p):
    """Petit fanion (sommet du toit) : champ ban, embleme reduit, bout fourchu."""
    w, h = p.w, p.h
    p.clear_all(V["ban_dd"])
    for j in range(h):
        for i in range(w):
            if i > w * 0.72 and abs(j + 0.5 - h / 2) < (i - w * 0.72) * 0.9:
                continue
            f = math.sin(i * 0.5) * 0.5 + 0.5
            c = mix(V["ban_d"], V["ban_l"], 0.3 + 0.4 * f)
            if j == 0 or j == h - 1:
                c = V["trim"]
            p.put(i, j, p.jit(c, 3))
    EMBLEM[0](p, w * 0.38, h / 2, h * 0.36, small=True)


# ================================================================ reprise de batlib_o (peintres, modele, rendu, trous)
# ====== [copie de batlib_o.py 166-181 : PAINTER]

class Painter(fd.Painter):
    s = 1               # echelle du peintre (TS pour un peintre haute definition, voir Atlas)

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


# ====== [copie de batlib_o.py 182-343 : BOARDS]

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


# ====== [copie de batlib_o.py 345-459 : STONE..LINEN]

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
    """Fer noirci : plaques sombres, joints de plaques (ombre et levre claire), rouille en taches et coulures, rivets
    bombes (reflet en haut a gauche, ombre portee en bas a droite), 1.45."""
    p.cells(V["iron"], V["iron_l"], V["iron_d"], 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for j in range(p.h):                                          # joints de plaques
        for i in range(p.w):
            if j % 32 == 31 or i % 32 == 31:
                p.put(i, j, mix(V["iron_d"], (10, 8, 6), 0.35))
            elif j % 32 == 0 or i % 32 == 0:
                p.put(i, j, mix(p.get(i, j), V["iron_l"], 0.35))
    for _ in range(14):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(rng.randint(1, 4)):
            p.put(i, j + d, p.jit(V["rust"] if d else V["rust_l"], 8))
    for i in range(4, p.w, 8):
        for j in range(4, p.h, 8):
            p.put(i, j, V["iron_h"])
            p.put(i + 1, j, V["iron_l"])
            p.put(i, j + 1, V["iron_l"])
            p.put(i + 1, j + 1, V["iron_d"])
            p.put(i + 2, j + 1, mix(p.get(i + 2, j + 1), V["iron_d"], 0.5))
            p.put(i + 1, j + 2, mix(p.get(i + 1, j + 2), V["iron_d"], 0.5))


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
            c = mix(V["cur"], V["cur_l"], 0.4 * f)
            if f < 0.15:
                c = mix(V["cur"], V["cur_d"], 0.4)
            if (i + j) % 2 == 0:
                c = shade(c, 0.96)
            p.put(i, j, p.jit(c, 3))
    for _ in range(8):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for di in range(-2, 3):
            for dj in range(-1, 2):
                if rng.random() < 0.6:
                    p.put((i + di) % p.w, (j + dj) % p.h, p.jit(mix(V["cur_d"], V["dirt"], 0.3), 4))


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


def p_toile_ballot(p):
    """Toile de jute des ballots (1.44) : trame grossiere, couture claire, quelques fibres sombres (ni taches ni motif)."""
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = V["jute"] if (i + j) % 2 else mix(V["jute"], V["jute_d"], 0.3)
            if j % 5 == 2:
                c = mix(c, V["jute_l"], 0.3)
            p.put(i, j, p.jit(c, 5))
    for i in range(p.w):
        p.put(i, 11, p.jit(V["jute_d"], 3) if i % 3 else p.jit(V["jute_l"], 3))
    for _ in range(6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for d in range(3):
            p.put((i + d) % p.w, j, p.jit(mix(V["jute_d"], V["dirt_d"], 0.4), 4))


# ====== [copie de batlib_o.py 461-475 : PAPER]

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


# ====== [copie de batlib_o.py 512-594 : GOLD..FLAME]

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


# ====== [copie de batlib_o.py 598-668 : RAGGED]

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

# ====== [copie de batlib_o.py 1194-1198 : FLAT]

def p_flat(key, key_l=None, key_d=None, noise=6):
    def paint(p):
        p.cells(V[key], V[key_l or key], V[key_d or key], 2, 2, noise, 0.35, 0.35)
    return paint


# ====== [copie de batlib_o.py 1272-1405 : OBJETS]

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


# ====== [copie de batlib_o.py 1700-2239 : MODEL]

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
        self.detail = None             # pas d'os detail : tout ce qui est suspendu va sous caisse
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
        if any(x.name.startswith("stock_") for x in _chain(bone)):
            b.cover = False           # munition d'un stock : cachee par le jeu, ne masque jamais une face voisine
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
        if mode == "tile":
            # plaque sur le monde a PPB * TS px par bloc ; motif de 4 blocs (au-dela : etire sur la tuile)
            U, Vv, rw, rh = self.atlas.regions[mat]
            uvax = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)),
                    "-x": ((2, 1), (1, -1)), "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}[key]
            ppb = PPB * TS
            out = []
            for (ax, sg), R0, RW in ((uvax[0], U, rw), (uvax[1], Vv, rh)):
                start = b.lo[ax] if sg > 0 else b.hi[ax]
                w = (b.hi[ax] - b.lo[ax]) * ppb
                off = (sg * start * ppb) % RW
                if w >= RW:
                    off, w = 0, RW
                elif off + w > RW:
                    off = RW - w
                out.append((R0 + off, R0 + off + w))
            return [round(out[0][0], 4), round(out[1][0], 4), round(out[0][1], 4), round(out[1][1], 4)]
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
                    if b.faces[key] is None:
                        faces[FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}     # ouverture voulue
                    elif key in b.culled:
                        continue        # 1.45 : face cachee (collee ou enfouie) : cle absente (face opposee simple)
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
        tname = "%s.png" % self.name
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


# ====== [copie de batlib_o.py 2242-2247 : SNAP]

def snap(v, q=P):
    return round(v / q) * q


# ====== [copie de batlib_o.py 2317-2343 : ROPE]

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


# ====== [copie de batlib_o.py 2359-2382 : ROD]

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


# ====== [copie de batlib_o.py 2408-2463 : CLOTH]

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

# ====== [copie de batlib_o.py 2521-2551 : BARREL..FLAME]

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

# ====== [copie de batlib_o.py 2752-2755 : CHAINLINE]

def chain_line(m, bone, name, a, b, sag=0.08, th=1.5 * P):
    """Chaine de laiton tendue en biais (haubans des poteaux, case 08 / 09 / 10)."""
    return rope_line(m, bone, name, a, b, th=th, mat="chain", sag=sag)


# ====== [copie de batlib_o.py 3525-3531 : CHAIN]

def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


# ====== [copie de batlib_o.py 3535-3915 : RENDER..HOLES]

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


# Claire-voie voulue : disques interieurs des roues a rayons (centre, rayon ; axe X), remplis par wheel(). Pour la
# recherche des jours, l'interieur d'une roue compte comme plein : ce que l'on voit entre les rais (limons, train
# avant, autre roue) est une ouverture voulue, pas une fente entre deux pieces.
OPENWORK = []


def cover_openwork(cov, frame, ppb):
    """Marque comme couverts les pixels de la vue (cov, frame de forge_audit.coverage) qui tombent dans le disque
    interieur d'une roue (ellipse projetee ; roue vue par la tranche : rien)."""
    x0, ytop, r, u = frame
    H, W = cov.shape
    for c, rr in OPENWORK:
        a = rr * np.array([r[1], u[1]])          # projection de l'axe Y de la roue
        b = rr * np.array([r[2], u[2]])          # projection de l'axe Z de la roue
        det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-4 * rr * rr:
            continue
        uc, vc = float(c @ r), float(c @ u)
        hu, hv = abs(a[0]) + abs(b[0]), abs(a[1]) + abs(b[1])
        i0, i1 = max(0, int((uc - hu - x0) * ppb)), min(W, int((uc + hu - x0) * ppb) + 2)
        j0, j1 = max(0, int((ytop - vc - hv) * ppb)), min(H, int((ytop - vc + hv) * ppb) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        ii, jj = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1))
        du = x0 + (ii + 0.5) / ppb - uc
        dv = ytop - (jj + 0.5) / ppb - vc
        al = (du * b[1] - dv * b[0]) / det
        be = (a[0] * dv - a[1] * du) / det
        cov[j0:j1, i0:i1] |= (al * al + be * be) <= 1.0
    return cov


def hole_spots(model, tex):
    """Trous parasites (methode de forge_audit.holes) : [(vue, aire, u, v)] ; faces pleines seulement (ni cut_*,
    ni detail) ; l'interieur des roues compte comme plein (OPENWORK)."""
    faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    out = []
    ppb = FA.PPB
    k = max(1, int(round(ppb / 32)))
    for view, d in FA.VIEW_DIRS.items():
        cov, frame = FA.coverage(faces, tex, d, ppb)
        cov = cover_openwork(cov, frame, ppb)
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


def hole_report(m):
    """Diagnostic : pour chaque trou parasite, les cubes pleins dont la projection touche le point."""
    model = m.to_json(b"")
    spots = hole_spots(model, m.atlas.arr)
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


GROW_MAX = 4


def fix_holes(m, passes=12, verbose=True):
    """Ferme les fentes parasites : grossit de 1/64 de bloc par face (au plus GROW_MAX fois chacune) les plus petites
    boites pleines qui bordent le trou (alignees d'abord, puis tournees), puis le resolveur repasse."""
    A = m.atlas
    grown = {}
    for it in range(passes):
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        model = m.to_json(b"")
        spots = hole_spots(model, A.arr)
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
            common = sorted([bx for bx in boxes if bx.plane is None and bx.cover and grown.get(id(bx), 0) < GROW_MAX
                             and bx.prop is None and float(np.min(bx.hi - bx.lo)) >= 2.5 * P],
                            key=lambda bx: (bx.frame is not None, float(np.prod(bx.hi - bx.lo))))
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
    cov = cover_openwork(cov, frame, ppb)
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


def jiggle_holes(m, passes=14, verbose=True, budget=150.0):
    """Les petites enclaves de fond entre objets poses (cailloux, batons, bougies, lances...) comptent comme trous
    parasites : on deplace d'un bloc (1/16 a 1/8 de bloc en x / z, ou 1/16 vers le haut) le plus petit objet
    deplacable qui borde l'enclave, tant que cela fait baisser le nombre d'enclaves de la vue."""
    import time as _time
    A = m.atlas
    moved = 0
    t0 = _time.time()
    for it in range(passes):
        if _time.time() - t0 > budget:
            break
        model = m.to_json(b"")
        spots = hole_spots(model, A.arr)
        if not spots:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        progress = False
        tried = set()
        for view, area, u, vv in spots:
            if _time.time() - t0 > budget:
                break
            model = m.to_json(b"")
            before = _view_holes(model, A.arr, view, (u, vv))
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
                    after = _view_holes(m.to_json(b""), A.arr, view, (u, vv))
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


# ================================================================ materiaux et atlas de la caravane

# ================================================================ peintres de la refonte 1.42 : ombrage fort
def _tone5(key):
    """Cinq tons d'une famille de couleurs (tres sombre, sombre, base, clair, reflet)."""
    b = V[key]
    d = V.get(key + "_d", shade(b, 0.7))
    dd = V.get(key + "_dd", shade(d, 0.62))
    lt = V.get(key + "_l", shade(b, 1.25))
    h = V.get(key + "_h", mix(lt, (255, 238, 205), 0.35))
    return dd, d, b, lt, h


def _heavy_grain(p, key="wood", horizontal=True):
    """Bois de poutre a cinq tons : fibres continues qui ondulent, veines sombres longues, reflets clairs, fentes
    (trait tres sombre et levre claire) et noeuds cernes."""
    dd, d, b, lt, h = _tone5(key)
    rng = p.rng
    s = p.s
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)

    def put(i, j, c):
        if horizontal:
            p.put(i % W, j % H, c)
        else:
            p.put(j % H, i % W, c)
    for j in range(H):
        ph, amp = rng.uniform(0, 6.28), rng.uniform(0.03, 0.08)
        base = rng.choice((b, b, b, mix(b, d, 0.35), mix(b, lt, 0.3)))
        for i in range(W):
            k = 1.0 + amp * math.sin(i * 0.17 / s + ph) + 0.03 * math.sin(i * 0.61 / s + j)
            put(i, j, p.jit(shade(base, k), 3))
    for _ in range(W * H // (45 * s)):
        i0, j0, L = rng.randrange(W), rng.randrange(H), rng.randint(6, 22) * s
        c = d if rng.random() < 0.75 else dd
        for t in range(L):
            put(i0 + t, j0, mix(c, b, 0.2 * rng.random()))
    for _ in range(W * H // (90 * s)):
        i0, j0, L = rng.randrange(W), rng.randrange(H), rng.randint(4, 12) * s
        for t in range(L):
            put(i0 + t, j0, mix(lt, h, 0.4 * rng.random()))
    for _ in range(W * H // (600 * s * s)):
        i0, j0, L = rng.randrange(W), rng.randrange(H), rng.randint(5, 12) * s
        for t in range(L):
            put(i0 + t, j0, dd)
            put(i0 + t, j0 + 1, mix(b, lt, 0.45))
    for _ in range(max(1, W * H // (1100 * s * s))):
        i0, j0 = rng.randrange(W), rng.randrange(H)
        for di in range(-2 * s, 2 * s + 1):
            for dj in range(-s, s + 1):
                r = (di / (2.2 * s)) ** 2 + (dj / s) ** 2
                if r <= 1.0:
                    put(i0 + di, j0 + dj, dd if r < 0.35 else (d if r < 0.75 else mix(d, b, 0.5)))
        put(i0 - 3 * s, j0, d)
        put(i0 + 3 * s, j0, d)


def _plank_boards(p, key="wood", horizontal=True, bw=4, nails=True, chips=0.0, chip_key="wood"):
    """Planches a cinq tons : lames de bw px, joint tres sombre (ombre portee), arete claire, abouts cloues,
    veines ; chips = ecailles de peinture (bois chip_key apparent)."""
    dd, d, b, lt, h = _tone5(key)
    rng = p.rng
    s = p.s
    bw = bw * s
    W, H = (p.w, p.h) if horizontal else (p.h, p.w)

    def put(i, j, c):
        if horizontal:
            p.put(i % W, j % H, c)
        else:
            p.put(j % H, i % W, c)
    j = 0
    while j < H:
        bh = min(bw, H - j)
        tone = rng.choice((b, b, mix(b, d, 0.3), mix(b, lt, 0.22)))
        ph = rng.uniform(0, 6.3)
        for dj in range(bh):
            for i in range(W):
                if dj == bh - 1:
                    c = dd
                elif dj == 0:
                    c = mix(tone, h, 0.5)
                elif s > 1 and dj == bh - 2:
                    c = mix(dd, d, 0.5)
                elif dj == bh - 1 - s:
                    c = mix(tone, d, 0.38)
                elif s > 1 and dj == 1:
                    c = mix(tone, lt, 0.18)
                else:
                    c = shade(tone, 1.0 + 0.06 * math.sin(i * 0.23 / s + ph + dj / s))
                put(i, j + dj, p.jit(c, 3))
        # 1.48 : veinage plus marque (veines sombres plus nombreuses, filets clairs)
        for _ in range(rng.randint(4, 7) * s):
            i0, L, dj = rng.randrange(W), rng.randint(5, 16) * s, rng.randint(s, max(s, bh - 3 * s))
            for t in range(L):
                put(i0 + t, j + dj, mix(tone, dd, 0.5))
        for _ in range(rng.randint(1, 3) * s):
            i0, L, dj = rng.randrange(W), rng.randint(4, 10) * s, rng.randint(s, max(s, bh - 3 * s))
            for t in range(L):
                put(i0 + t, j + dj, mix(tone, lt, 0.5))
        for e in rng.sample(range(W), 1 if W < 40 * s else 2):
            for dj in range(bh - 1):
                put(e, j + dj, dd)
                if s > 1:
                    put(e - 1, j + dj, mix(tone, d, 0.4))
            put(e + 1, j + 1, mix(tone, lt, 0.5))
            if nails and bh >= 3 * s:
                for (ni, nj) in ((e - 2 * s - 1, j + s), (e + 3 * s, j + s)):
                    for a in range(s):
                        for c_ in range(s):
                            put(ni + a, nj + c_, V["iron_d"])
                    put(ni, nj, V["iron_l"])
        j += bh
    if chips:
        cdd, cd, cb, cl_, ch = _tone5(chip_key)
        for _ in range(int(W * H * chips / (5 * s * s))):
            i0, j0 = rng.randrange(W), rng.randrange(H)
            for _k in range(rng.randint(2, 5) * s):
                put(i0, j0, p.jit(mix(cb, cd, rng.random() * 0.5), 5))
                put(i0, j0 + 1, mix(cb, cdd, 0.35))
                i0 += rng.choice((0, 1, 1))
                j0 += rng.choice((0, 0, 1))


def p_beam_h(p):
    _heavy_grain(p, "wood", True)


def p_beam_v(p):
    _heavy_grain(p, "wood", False)


def p_planks(p):
    _plank_boards(p, "wood", True)
    _mud(p, 3)


def p_planks_v(p):
    _plank_boards(p, "wood", False)
    _mud(p, 2)


def p_panel(p):
    _plank_boards(p, "pan", False, 4, nails=False, chips=0.05)


def p_panel_v(p):
    _plank_boards(p, "pan", True, 4, nails=False, chips=0.05)


def _panneau(p, ornament=True):
    """Panneau peint en retrait dans son cadre (image etiree sur la face) : lames verticales a rainures, ombre portee
    du cadre en haut et a gauche, lumiere en bas a droite, plus sombre vers le bas, filet de garniture, losange."""
    w, h = p.w, p.h
    s = p.s
    dd, d, b, lt, hh = _tone5("pan")
    rng = p.rng
    gw = 4 * s
    for j in range(h):
        t = j / max(1, h - 1)
        for i in range(w):
            c = mix(mix(b, lt, 0.18), d, 0.1 + 0.45 * t)
            q = i % gw
            if q == gw - 1:
                c = mix(c, dd, 0.55)
            elif s > 1 and q == gw - 2:
                c = mix(c, d, 0.3)
            elif q == 0:
                c = mix(c, lt, 0.22)
            c = shade(c, 1.0 + 0.035 * math.sin(j * 0.5 / s + i * 1.7))
            p.put(i, j, p.jit(c, 3))
    for i in range(w):
        for k in range(s):
            p.put(i, k, dd)
        p.put(i, s, mix(p.get(i, s), dd, 0.55))
        p.put(i, h - 1, mix(b, lt, 0.55))
    for j in range(h):
        for k in range(s):
            p.put(k, j, dd)
        p.put(s, j, mix(p.get(s, j), dd, 0.4))
        p.put(w - 1, j, mix(b, lt, 0.4))
    # usure : eclats de peinture (bois apparent) et salissure en bas
    for _ in range(3 * s):
        i0, j0 = rng.randrange(2 * s, w - 2 * s), rng.randrange(2 * s, h - 2 * s)
        for _k in range(rng.randint(2, 4) * s):
            p.put(i0, j0, p.jit(V["wood"], 6))
            i0 += rng.choice((0, 1))
            j0 += rng.choice((0, 1, 1))
    if not ornament:
        return
    m = (3 if min(w, h) >= 14 * s else 2) * s
    for i in range(m, w - m):
        p.put(i, m, V["trim"])
        p.put(i, h - 1 - m, V["trim_d"])
        if s > 1:
            p.put(i, m + 1, mix(V["trim_d"], dd, 0.4))
            p.put(i, h - 2 - m, V["trim_l"])
    for j in range(m, h - m):
        p.put(m, j, V["trim"])
        p.put(w - 1 - m, j, V["trim_d"])
        if s > 1:
            p.put(m + 1, j, mix(V["trim_d"], dd, 0.4))
            p.put(w - 2 - m, j, V["trim_l"])
    for (i, j) in ((m, m), (w - 1 - m, m), (m, h - 1 - m), (w - 1 - m, h - 1 - m)):
        p.put(i, j, V["trim_l"])
    cx, cy = w / 2 - 0.5, h / 2 - 0.5
    r = min(w, h) * 0.24
    if PANEL_ORNAMENT[0] is not None:
        PANEL_ORNAMENT[0](p, cx + 0.5, cy + 0.5, min(w, h) * 0.3)
        return
    for j in range(h):
        for i in range(w):
            q = abs(i - cx) / r + abs(j - cy) / (r * 1.3)
            if q <= 1.0:
                c = V["emb"] if q < 0.4 else (V["emb_d"] if q < 0.62 else V["trim"])
                if q >= 0.62 and i < cx and j < cy:
                    c = V["trim_l"]
                if q > 0.86:
                    c = V["trim_d"]
                p.put(i, j, c)
    if s > 1:
        # reflet sur l'arete haute gauche du losange, ombre sous l'arete basse droite
        for j in range(h):
            for i in range(w):
                q = abs(i - cx) / r + abs(j - cy) / (r * 1.3)
                if 0.4 <= q < 0.47:
                    p.put(i, j, V["emb_l"] if V.get("emb_l") and (i < cx or j < cy) else mix(V["emb"], V["trim_l"], 0.35))


def p_panneau(p):
    _panneau(p, True)


p_panneau.hires = True          # 1.48 : peint a 32 px / bloc (ornement du theme plus fin)


def p_panneau_nu(p):
    _panneau(p, False)


def p_metal_s(key, kl, kd, kh=None):
    """Petite piece de metal (image etiree) : degrade du reflet au sombre, contour sombre, point speculaire."""
    def paint(p):
        w, h = p.w, p.h
        hi = V.get(kh or key + "_h", mix(V[kl], (255, 255, 255), 0.5))
        s = p.s
        for j in range(h):
            for i in range(w):
                t = (i + j) / max(1, w + h - 2)
                c = mix(V[kl], V[key], min(1.0, t * 1.7))
                c = mix(c, V[kd], max(0.0, t - 0.55) * 1.3)
                if i in (0, w - 1) or j in (0, h - 1):
                    c = mix(V[kd], (20, 14, 10), 0.35)
                elif s > 1 and (i == w - 2 or j == h - 2):
                    c = mix(c, V[kd], 0.45)
                p.put(i, j, p.jit(c, 3))
        for a in range(s):
            for b_ in range(s):
                p.put(s + a, s + b_, hi)
        p.put(2 * s, s, V[kl])
        p.put(s, 2 * s, V[kl])
        if s > 1:
            p.put(2 * s + 1, s, mix(V[kl], V[key], 0.5))
            p.put(s, 2 * s + 1, mix(V[kl], V[key], 0.5))
    paint.hires = True
    return paint


def p_canvas(p, inner=False):
    """Toile du toit : plis profonds en travers (ombres et cretes), trame, coutures, coulures de pluie, pieces."""
    rng = p.rng
    s = p.s
    base, light, dark, dd = V["can"], V["can_l"], V["can_d"], V["can_dd"]
    if inner:
        base, light, dark, dd = mix(V["can_d"], V["can_dd"], 0.45), V["can_d"], V["can_dd"], shade(V["can_dd"], 0.7)
    for j in range(p.h):
        f = math.sin(j * 2 * math.pi / (10.67 * s)) + 0.45 * math.sin(j * 2 * math.pi / (4.57 * s) + 1.0)
        for i in range(p.w):
            k = f + 0.3 * math.sin(i * 0.37 / s + j * 0.21 / s)
            c = base
            if k > 0.95:
                c = mix(base, light, 0.6)
            elif k > 0.35:
                c = mix(base, light, 0.22)
            elif k < -1.0:
                c = mix(base, dd, 0.55)
            elif k < -0.35:
                c = mix(base, dark, 0.38)
            if (i + j) % 2:
                c = shade(c, 0.965)
            q = j % (21 * s)
            if q == 21 * s - 1:
                c = mix(base, dd, 0.62)
            elif s > 1 and q == 21 * s - 2:
                c = mix(base, light, 0.45)
            elif q == 21 * s - 1 - s and i % (3 * s) < s:
                c = mix(base, dd, 0.45)
            p.put(i, j, p.jit(c, 3))
    if inner:
        return
    for _ in range(9 * s):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for t in range(rng.randint(4, 12) * s):
            if rng.random() < 0.85:
                ii = (i + t) % p.w
                p.put(ii, j % p.h, p.jit(mix(p.get(ii, j % p.h), dd, 0.3), 3))
                j += rng.choice((0, 0, 1, -1))
    for _ in range(2):
        i0, j0, pw, ph = rng.randrange(p.w), rng.randrange(p.h), rng.randint(6, 9) * s, rng.randint(5, 8) * s
        tone = mix(base, dark, 0.25)
        for dj in range(ph):
            for di in range(pw):
                c = tone if 0 < di < pw - 1 and 0 < dj < ph - 1 else mix(tone, dd, 0.55)
                if (di + dj) % 3 == 0 and (di in (0, pw - 1) or dj in (0, ph - 1)):
                    c = light
                p.put((i0 + di) % p.w, (j0 + dj) % p.h, p.jit(c, 3))


def p_canvas_in(p):
    p_canvas(p, inner=True)


def p_glow_interieur(p):
    """Interieur eclaire vu par la porte avant : lueur chaude au centre, etageres et fioles en silhouette, tapis."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h * 0.45) / (h * 0.55))
            c = mix(V["win_l"], V["win"], min(1.0, d * 1.1))
            c = mix(c, V["win_d"], max(0.0, min(1.0, d - 0.55)))
            p.put(i, j, p.jit(c, 3))
    sil = mix(V["wood_dd"], V["win_d"], 0.35)
    for jj in (int(h * 0.28), int(h * 0.5)):
        for i in range(w):
            if i < w * 0.3 or i > w * 0.7:
                p.put(i, jj, sil)
                if (i * 7 + jj) % 5 < 2:
                    p.put(i, jj - 1, sil)
                    p.put(i, jj - 2, mix(sil, V["win"], 0.3))
    for j in range(int(h * 0.82), h):
        for i in range(w):
            p.put(i, j, mix(V["cur_d"], V["win_d"], 0.3 if (i + j) % 3 else 0.55))
    for j in range(int(h * 0.12), int(h * 0.2)):
        p.put(w // 2, j, V["gw"])
        p.put(w // 2 - 1, j, V["gl"])


# ---------------------------------------------------------------- 1.48 : plantes et vie (decoupes)
def p_cut_fougere_f(key="moss"):
    """Touffe de fougere (decoupe) : frondes arquees qui partent du pied, folioles alternees, pointes claires."""
    def paint(p):
        import random
        rng = random.Random(1480 + len(key))
        w, h = p.w, p.h
        p.clear_all(V[key + "_d"])
        cx = w / 2
        for f in range(7):
            a = -1.25 + f * (2.5 / 6) + rng.uniform(-0.12, 0.12)
            L = h * rng.uniform(0.7, 0.98)
            for t in range(int(L)):
                q = t / L
                x = cx + math.sin(a) * t * (0.55 + 0.45 * q) + math.sin(a) * q * q * 3
                y = h - 1 - math.cos(a) * t * (1.0 - 0.35 * q * q)
                c = V[key + "_d"] if t % 2 else V[key]
                p.put(int(x), int(y), c)
                if t % 2 == 0 and t > 1:
                    ln = max(1, int(3 * (1 - q)))
                    for d in range(1, ln + 1):
                        p.put(int(x + d), int(y - d * 0.4), V[key] if d < ln else V[key + "_l"])
                        p.put(int(x - d), int(y - d * 0.4), V[key + "_d"] if d < ln else V[key])
            p.put(int(cx + math.sin(a) * L), int(h - 1 - math.cos(a) * L * 0.7), V.get(key + "_h", V[key + "_l"]))
    return paint


def p_cut_herbes_f(key="moss", flower="crys_l", flower2=None):
    """Bouquet d'herbes (decoupe) : tiges fines de hauteurs inegales, feuilles en V, petites fleurs ou baies."""
    def paint(p):
        import random
        rng = random.Random(1481 + len(key) + len(flower))
        w, h = p.w, p.h
        p.clear_all(V[key + "_d"])
        for i in range(1, w - 1, 2):
            L = rng.randint(h // 2, h - 1)
            x = float(i)
            lean = rng.uniform(-0.25, 0.25)
            for t in range(L):
                y = h - 1 - t
                p.put(int(x), y, V[key] if t % 3 else V[key + "_d"])
                if t % 4 == 2:
                    p.put(int(x) + (1 if t % 8 == 2 else -1), y - 1, V[key + "_l"])
                x += lean
            top = (int(x), h - L)
            fc = V[flower] if (flower2 is None or rng.random() < 0.5) else V[flower2]
            p.put(top[0], top[1], fc)
            p.put(top[0], top[1] + 1, mix(fc, V[key], 0.4))
            if rng.random() < 0.5:
                p.put(top[0] + 1, top[1] + 1, fc)
    return paint


def p_cut_lierre_f(key="moss"):
    """Lierre qui pend (decoupe) : tiges de longueurs inegales depuis le haut, feuilles en coeur alternees."""
    def paint(p):
        import random
        rng = random.Random(1482 + len(key))
        w, h = p.w, p.h
        p.clear_all(V[key + "_d"])
        for i in range(0, w):
            p.put(i, 0, V[key + "_d"])
        for i in range(1, w, 4):
            L = rng.randint(h // 3, h - 1)
            x = i + rng.uniform(-0.5, 0.5)
            for j in range(1, L):
                x += 0.35 * math.sin(j * 0.5 + i)
                xi = int(min(w - 1, max(0, x)))
                p.put(xi, j, V["wood_d"] if j % 5 else V[key + "_d"])
                if j % 3 == 1:
                    sd = 1 if (j // 3) % 2 else -1
                    for dx, dy, c in ((sd, 0, V[key]), (2 * sd, 0, V[key + "_l"]), (sd, 1, V[key + "_d"]),
                                      (2 * sd, -1, V[key]), (sd, -1, V[key + "_l"])):
                        p.put(xi + dx, j + dy, c)
    return paint


def p_cut_drape(p):
    """Rideau drape d'une fenetre (cote gauche de l'image ; miroir pour l'autre) : chute plissee retenue par une
    embrasse au milieu, bas en eventail ; alpha 0 ailleurs."""
    w, h = p.w, p.h
    p.clear_all(V["cur_d"])
    for j in range(h):
        t = j / max(1, h - 1)
        if t < 0.5:
            half = w * (0.95 - 0.55 * t / 0.5)
        else:
            half = w * (0.4 + 0.5 * (t - 0.5) / 0.5)
        for i in range(int(round(half))):
            f = math.sin((i + 0.5) * 1.3 + t * 2.0) * 0.5 + 0.5
            c = mix(V["cur_d"], V["cur_l"], 0.15 + 0.7 * f)
            if i == int(round(half)) - 1:
                c = V["cur_d"]
            if j == 0:
                c = V["trim_d"]
            p.put(i, j, p.jit(c, 3))
    j0 = h // 2
    for i in range(int(w * 0.75)):
        p.put(i, j0, V["trim_l"])
        p.put(i, j0 + 1, V["trim_d"])


def p_cut_valance(p):
    """Lambrequin festonne du toit : galon de garniture en haut, toile ombree de plis, bas en dents arrondies
    alternees avec des pointes, liseré de garniture au bord, glands."""
    w, h = p.w, p.h
    s = p.s
    p.clear_all(V["can_d"])
    per = 8 * s
    for i in range(w):
        ph = (i % per) + 0.5
        sc = 3.2 * s * (1 - math.sin(math.pi * ph / per))
        L = int(round(h - 1 - sc))
        L = max(5 * s, min(h, L))
        for j in range(L):
            f = math.sin(i * 0.8 / s) * 0.5 + 0.5
            c = mix(V["can_d"], V["can_l"], 0.25 + 0.55 * f)
            if j < 2 * s:
                c = V["trim_l"] if (j < s and i % (4 * s) < s) else (V["trim"] if j < s else V["trim_d"])
            elif j < 3 * s:
                c = mix(V["can_d"], V["can_dd"], 0.45)
            elif j >= L - 2 * s:
                c = V["trim"] if j < L - s else V["trim_d"]
            p.put(i, j, p.jit(c, 3))
        if (i % per) // s == 4 and L + 2 * s - 1 < h:
            for t in range(2 * s):
                p.put(i, L + t, V["trim_l"] if t < s else V["trim_d"])


def p_cut_banner(p):
    """Grande banniere : champ (ban) aux plis ombres, bordure de garniture, coutures, embleme net au centre, bas en
    pointes avec franges et glands dores, fourreau du haut ; salissure en bas."""
    w, h = p.w, p.h
    s = p.s
    p.clear_all(V["ban_dd"])
    tip = int(h * 0.82)
    for j in range(h):
        for i in range(w):
            x = abs(i + 0.5 - w / 2) / (w / 2)
            bottom = tip + (h - 3 - tip) * abs(math.cos(x * math.pi * 1.5))
            if j > bottom:
                continue
            f = math.sin((i + 0.5) / w * math.pi * 4 + 0.3) * 0.5 + 0.5
            c = mix(V["ban_d"], V["ban_l"], 0.18 + f * 0.55)
            if j > h * 0.7:
                c = mix(c, V["ban_dd"], (j - h * 0.7) / (h * 0.3) * 0.35)
            if i < 2 * s or i >= w - 2 * s or j > bottom - 2 * s:
                c = V["trim"] if (i // s + j // s) % 3 else V["trim_l"]
                if i < s or i >= w - s or j > bottom - s:
                    c = V["trim_d"]
            elif (3 * s <= i < 4 * s or w - 4 * s <= i < w - 3 * s) and j > 4 * s:
                c = mix(c, V["ban_dd"], 0.45)
            if j < 4 * s:
                c = V["ban_dd"] if j < 2 * s else (V["trim_d"] if j >= 3 * s else V["trim"])
            p.put(i, j, p.jit(c, 3))
    for i in range(s, w - s, 2 * s):
        x = abs(i + 0.5 - w / 2) / (w / 2)
        bt = int(tip + (h - 3 * s - tip) * abs(math.cos(x * math.pi * 1.5)))
        for dd in range(1, 3 * s + 1):
            if bt + dd < h:
                for a in range(s):
                    p.put(i + a, bt + dd, V["trim"] if dd < 2 * s else V["trim_d"])
    EMBLEM[0](p, w / 2, h * 0.44, w * 0.36)


# ---------------------------------------------------------------- 1.43 : interieur (doublage, tapis, banquettes, porte)
def lambris_y(j, s=2):
    """Hauteur (blocs) de la rangee j d'un materiau plaque de 64 px (atlas x2) sur une face verticale : la tuile
    couvre 4 blocs, la rangee 0 est a y = 0 (mod 4), y decroit vers le bas de l'image."""
    return (4.0 - j / (16.0 * s)) % 4.0


def p_lambris_f(low="wood", up="cur", rail="trim", up_kind="damas", yf=1.42, rail_y=2.0):
    """Doublage interieur plaque sur les faces interieures des parois (motif cale sur la hauteur reelle) : plinthe,
    lambris d'appui a panneaux moulures (low) jusqu'a la cimaise (rail, vers rail_y), au-dessus une tenture
    (up_kind = 'damas' : tissu up a motif de fleurons ; 'planches' : planches verticales up ; 'pierre' : moellons
    up), bandeau sombre sous la corniche. Periode horizontale 0.5 bloc (panneaux)."""
    def paint(p):
        s = p.s
        w, h = p.w, p.h
        ldd, ld, lb, ll, lh = _tone5(low)
        udd, ud, ub, ul, uh = _tone5(up)
        rdd, rd, rb, rl, rh = _tone5(rail)
        ppb = 16 * s
        pw = 8 * s                      # largeur d'un panneau (0.5 bloc)
        rng = p.rng
        for j in range(h):
            y = lambris_y(j, s)
            for i in range(w):
                q = i % pw
                if y < yf + 0.1 or y > 3.06:                     # plinthe / bandeau
                    c = mix(ld, ldd, 0.35) if (j % (2 * s) == 0) else ld
                    if abs(y - (yf + 0.1)) < 0.5 / ppb * 2 or abs(y - 3.06) < 0.5 / ppb * 2:
                        c = rd
                elif y < rail_y - 0.04:                          # lambris d'appui
                    t = (y - (yf + 0.1)) / (rail_y - 0.04 - yf - 0.1)
                    c = mix(lb, ld, 0.25 + 0.2 * (1 - t))
                    edge_l, edge_r = q < s, q >= pw - s
                    bot, top = (y - (yf + 0.1)) < 1.5 / 16, (rail_y - 0.04 - y) < 1.5 / 16
                    inner = 2 * s <= q < pw - 2 * s and 2.5 / 16 < (y - yf - 0.1) and (rail_y - 0.04 - y) > 2.5 / 16
                    if edge_l or bot:
                        c = ll
                    elif edge_r or top:
                        c = ldd
                    elif inner:
                        c = mix(lb, ll, 0.12)
                        if q == 2 * s or abs((y - yf - 0.1) - 2.5 / 16) < 1.0 / ppb:
                            c = ld
                        elif q == pw - 2 * s - 1:
                            c = mix(ll, lh, 0.3)
                elif y < rail_y + 0.04:                          # cimaise
                    k = (y - (rail_y - 0.04)) / 0.08
                    c = rl if k > 0.66 else (rb if k > 0.33 else rd)
                    if (i // s) % 6 == 0 and k > 0.33:
                        c = rh
                else:                                            # tenture
                    if up_kind == "planches":
                        bwp = 5 * s
                        c = ub if (i % bwp) else udd
                        if i % bwp == 1:
                            c = ul
                        c = shade(c, 1.0 + 0.05 * math.sin(j * 0.21 / s + (i // bwp) * 1.3))
                    elif up_kind == "pierre":
                        row = int((y - rail_y) / 0.19)
                        off = (6 * s) if row % 2 else 0
                        c = mix(ub, ul, 0.25 * ((i // (12 * s) + row) % 3) / 2)
                        if ((y - rail_y) / 0.19) % 1 < 0.12 or (i + off) % (12 * s) < s:
                            c = udd
                    elif up_kind == "toles":
                        # plaques de tole de 0.5 x 0.33 rivetees (rivets du rail) a joints sombres, reflet brosse
                        fy = ((y - rail_y) / 0.333) % 1.0
                        q2 = i % pw
                        c = mix(ub, ul, 0.18 + 0.22 * (math.sin((i + j * 0.5) * 0.11 / s) * 0.5 + 0.5))
                        if q2 < s or fy < 0.06:
                            c = udd
                        elif q2 < 2 * s or fy < 0.1:
                            c = ul
                        elif (q2 == 3 * s or q2 == pw - 2 * s) and int(fy * 12) % 3 == 1:
                            c = rl
                    elif up_kind == "ecailles":
                        # ecailles imbriquees (rangees decalees de demi-ecaille), bord clair, coeur sombre
                        sw2 = 4 * s
                        row = int((y - rail_y) / 0.14)
                        fy = ((y - rail_y) / 0.14) % 1.0
                        u2 = ((i + (sw2 // 2 if row % 2 else 0)) % sw2) / sw2 - 0.5
                        dd2 = u2 * u2 * 4 + (1 - fy) ** 2
                        c = mix(ub, ud, min(1.0, dd2 * 0.8))
                        if 0.8 < dd2 < 1.0:
                            c = ul
                        elif dd2 >= 1.0:
                            c = udd
                    else:
                        # damas : petits fleurons en quinconce (0.25 bloc), filet clair
                        pd = 4 * s
                        row = int((y - rail_y) * 4.0)
                        u = ((i + (pd // 2 if row % 2 else 0)) % pd) / pd - 0.5
                        v = ((y - rail_y) * 4.0) % 1.0 - 0.5
                        c = mix(ub, ud, 0.3 + 0.2 * math.sin(i * 0.7 / s) ** 2)
                        if abs(u) + abs(v) < 0.2:
                            c = mix(ul, rb, 0.3)
                        elif abs(abs(u) + abs(v) - 0.3) < 0.05:
                            c = mix(ub, rd, 0.45)
                p.put(i, j, p.jit(c, 3))
        for _ in range(4 * s):          # usure
            i0, j0 = rng.randrange(w), rng.randrange(h)
            p.put(i0, j0, mix(p.get(i0, j0), ldd, 0.3))
    paint.hires = True
    return paint


def p_tapis_f(field="cur", border="trim", motif="emb", fringe="linen"):
    """Tapis de l'allee (image etiree, largeur = x, longueur = z) : franges aux bouts, bordure a frise, champ a
    losanges, medaillons."""
    def paint(p):
        w, h = p.w, p.h
        fdd, fd, fb, fl, fh = _tone5(field)
        bdd, bd, bb, bl, bh = _tone5(border)
        mdd, md, mb, ml, mh = _tone5(motif)
        for j in range(h):
            for i in range(w):
                if j < 2 or j >= h - 2:
                    c = V.get(fringe, fl) if i % 2 == 0 else mix(V.get(fringe, fl), fd, 0.4)
                    if j in (0, h - 1) and i % 2:
                        c = fdd
                    p.put(i, j, p.jit(c, 3))
                    continue
                e = min(i, w - 1 - i, j - 2, h - 3 - j)
                if e == 0:
                    c = bdd
                elif e == 1:
                    c = bb if (i + j) % 3 else bl
                elif e == 2:
                    c = fdd if (i + j) % 2 else bd
                else:
                    u = (i + 0.5) / w - 0.5
                    v = ((j - 2) % 10) / 10.0 - 0.5
                    q = abs(u) * 2.2 + abs(v) * 1.6
                    c = mix(fb, fd, 0.25 + 0.2 * math.sin(j * 0.8))
                    if q < 0.35:
                        c = mb if q < 0.2 else md
                        if q < 0.08:
                            c = ml
                    elif abs(q - 0.55) < 0.07:
                        c = fl
                p.put(i, j, p.jit(c, 3))
    return paint


def p_banc_f(wood="wood", trim="trim"):
    """Devant de banquette (image etiree) : deux panneaux moulures, bouton de tiroir dore au milieu de chacun."""
    def paint(p):
        w, h = p.w, p.h
        dd, d, b, lt, hh = _tone5(wood)
        tdd, td, tb, tl, th_ = _tone5(trim)
        for j in range(h):
            for i in range(w):
                c = shade(b, 1.0 + 0.05 * math.sin(i * 0.7 + j))
                half = w // 2
                q = i % half
                if j == 0 or j == h - 1:
                    c = dd if j == h - 1 else lt
                elif q in (0, half - 1):
                    c = d if q else lt
                elif q in (1, half - 2) or j in (1, h - 2):
                    c = mix(b, d, 0.35)
                p.put(i, j, p.jit(c, 3))
        for k in range(2):
            ci = k * (w // 2) + w // 4
            p.put(ci, h // 2, tl)
            p.put(ci - 1, h // 2, tb)
            if h > 5:
                p.put(ci, h // 2 + 1, td)
    return paint


def p_porte_ar_f(plank="pan", brace="wood", frame="wood"):
    """Battant de la porte arriere (image etiree) : planches verticales a joints sombres, traverses haute et basse,
    echarpe en diagonale (porte a barres et echarpe), cadre sombre ; les pentures sont des pieces du modele."""
    def paint(p):
        w, h = p.w, p.h
        pdd, pd_, pb, pl, ph = _tone5(plank)
        bdd, bd, bb, bl, bh = _tone5(brace)
        rng = p.rng
        x = 0
        while x < w:
            sw = 3
            tone = p.jit(pb, 7)
            for di in range(sw):
                for j in range(h):
                    c = tone if di < sw - 1 else pdd
                    if di == 0:
                        c = mix(tone, pl, 0.3)
                    c = shade(c, 1.0 + 0.04 * math.sin(j * 0.4 + x))
                    p.put(x + di, j, p.jit(c, 3))
            x += sw
        for (j0, j1) in ((2, 4), (h - 5, h - 3)):
            for j in range(j0, j1):
                for i in range(1, w - 1):
                    p.put(i, j, p.jit(bl if j == j0 else (bb if j < j1 - 1 else bdd), 3))
        for j in range(5, h - 5):
            t = (j - 5) / max(1, h - 11)
            ic = int(round(1 + (w - 4) * t))
            for di in range(3):
                p.put(ic + di, j, p.jit(bl if di == 0 else (bb if di == 1 else bdd), 3))
        for i in range(w):
            p.put(i, 0, V[frame + "_dd"] if frame + "_dd" in V else bdd)
            p.put(i, h - 1, bdd)
        for j in range(h):
            p.put(0, j, bdd)
            p.put(w - 1, j, bdd)
        for _ in range(3):
            i0, j0 = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
            p.put(i0, j0, mix(p.get(i0, j0), V["wood"], 0.5))
    return paint


for _f in (p_beam_h, p_beam_v, p_planks, p_planks_v, p_panel, p_panel_v, p_panneau, p_panneau_nu, p_canvas,
           p_canvas_in, p_cut_valance, p_cut_banner):
    _f.hires = True


BASE_MATERIALS = {
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "panel": (64, 64, p_panel), "panel_v": (64, 64, p_panel_v), "iron": (64, 64, p_iron), "trim": (64, 64, p_trim),
    "canvas": (64, 64, p_canvas), "canvas_in": (64, 64, p_canvas_in), "rope_h": (64, 64, p_rope_h),
    "rope_v": (64, 64, p_rope_v), "chain": (64, 64, p_chain), "fabric": (64, 64, p_fabric),
    "copper": (64, 64, p_copper), "cushion": (64, 64, p_cushion),
    # images (etirees sur la face)
    "end": (16, 16, p_end), "leather": (16, 16, p_leather), "iron_s": (8, 8, p_metal_s("iron", "iron_l", "iron_d")),
    "trim_s": (8, 8, p_metal_s("trim", "trim_l", "trim_d")), "glow_lamp": (10, 14, p_glow_lamp),
    "glow_window": (12, 16, p_glow_window), "door": (12, 24, p_door), "hubcap": (8, 8, p_hubcap),
    "cut_medallion": (16, 16, p_cut_medallion), "chest_front": (16, 10, p_chest_front),
    "chest_top": (16, 12, p_chest_top), "barrel_side": (16, 16, p_barrel_side), "barrel_top": (16, 16, p_barrel_top),
    "crate_side": (16, 16, p_crate_side), "crate_top": (16, 16, p_crate_top),
    "bedroll_side": (16, 8, p_bedroll_side), "bedroll_end": (8, 8, p_bedroll_end),
    "cut_valance": (32, 12, p_cut_valance), "cut_curtain": (12, 32, p_cut_curtain),
    "cut_banner": (32, 52, p_cut_banner), "cut_flag": (16, 10, p_cut_flag), "paper": (8, 10, p_paper),
    "glow_core": (8, 8, p_glow_core), "steel_s": (8, 8, p_metal_s("steel", "steel_l", "steel_d")),
    "glow_crystal": (8, 16, p_crystal), "linen": (64, 64, p_linen),
    "toile_ballot": (16, 16, p_toile_ballot),
    "panneau": (16, 24, p_panneau), "panneau_l": (24, 16, p_panneau), "panneau_nu": (16, 16, p_panneau_nu),
    "glow_interieur": (16, 24, p_glow_interieur), "cut_drape": (10, 26, p_cut_drape),
    # 1.43 : interieur et porte arriere (les themes les remplacent dans leurs materiaux EXTRA)
    "lambris": (64, 64, p_lambris_f()), "tapis": (16, 64, p_tapis_f()), "banc": (32, 6, p_banc_f()),
    "porte_ar": (12, 20, p_porte_ar_f()),
    # 1.45 : roues (rais biseautes, flancs de jante, bandage boulonne, moyeu cercle)
    "rai": (6, 20, p_rai_f("wood")), "rai_fer": (6, 20, p_rai_f("iron")), "jante": (10, 4, p_jante_f("wood")),
    "bandage": (12, 3, p_bandage), "jante_lod": (10, 6, p_jante_lod_f("wood")), "bande_roul": (4, 12, p_bande_roul), "moyeu": (16, 8, p_moyeu_f("wood")),
}
MATERIALS = dict(BASE_MATERIALS)
CUT = {n for n in MATERIALS if n.startswith("cut_")}


class Atlas:
    """Atlas d'une caravane (TEX x TEX) : chaque materiau dans son rectangle (rangees triees par hauteur)."""

    def __init__(self, name):
        self.name = name
        self.regions = {}
        x = y = row = 0
        order = sorted(MATERIALS, key=lambda n: (-MATERIALS[n][1], -MATERIALS[n][0], list(MATERIALS).index(n)))
        for nm in order:
            w, h, _pa = MATERIALS[nm]
            w, h = w * TS, h * TS
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[nm] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > TEX:
            raise ValueError("atlas trop petit pour %d materiaux" % len(MATERIALS))
        a = np.zeros((TEX, TEX, 4), np.uint8)
        a[..., :3] = V["wood_dd"]
        a[..., 3] = 255
        for i, (nm, (w, h, painter)) in enumerate(MATERIALS.items()):
            u0, v0, _w, _h = self.regions[nm]
            seed = 4200 + zlib.crc32(nm.encode()) % 997
            if getattr(painter, "hires", False):
                p = Painter(a, u0, v0, w * TS, h * TS, seed)
                p.s = TS
                painter(p)
            else:
                # peintre a la taille nominale, agrandi par Scale2x (aretes nettes), micro-grain par texel
                tmp = np.zeros((h, w, 4), np.uint8)
                tmp[..., :3] = V["wood_dd"]
                tmp[..., 3] = 255
                painter(Painter(tmp, 0, 0, w, h, seed))
                a[v0:v0 + h * TS, u0:u0 + w * TS] = _scale2x(tmp, seed)
        self.arr = a

    def path(self):
        return os.path.join(ASSETS, "textures/entity/%s.png" % self.name)

    def save(self, write=True):
        buf = __import__("io").BytesIO()
        Image.fromarray(self.arr, "RGBA").save(buf, format="PNG")
        data = buf.getvalue()
        if write:
            os.makedirs(os.path.dirname(self.path()), exist_ok=True)
            with open(self.path(), "wb") as f:
                f.write(data)
        return data


_ATLAS = []


def _scale2x(src, seed=0):
    """Agrandissement x2 Scale2x (EPX) d'une image RGBA : les diagonales restent nettes ; puis un micro-grain de
    +-2 par texel (les grands aplats ne sont plus des blocs de 2 x 2 identiques)."""
    s = src.astype(int)
    P_ = s
    A = np.vstack([s[:1], s[:-1]])            # dessus
    D = np.vstack([s[1:], s[-1:]])            # dessous
    C = np.hstack([s[:, :1], s[:, :-1]])      # gauche
    B = np.hstack([s[:, 1:], s[:, -1:]])      # droite

    def eq(a, b):
        return (np.abs(a[..., :3] - b[..., :3]).max(-1) <= 10) & (a[..., 3] == b[..., 3])
    h, w = s.shape[:2]
    out = np.zeros((h * 2, w * 2, 4), int)
    sel = [(eq(C, A) & ~eq(C, D) & ~eq(A, B), A), (eq(A, B) & ~eq(A, C) & ~eq(B, D), B),
           (eq(D, C) & ~eq(D, B) & ~eq(C, A), C), (eq(B, D) & ~eq(B, A) & ~eq(D, C), D)]
    for (dy, dx), (m_, n_) in zip(((0, 0), (0, 1), (1, 0), (1, 1)), sel):
        out[dy::2, dx::2] = np.where(m_[..., None], n_, P_)
    rng = np.random.default_rng(seed)
    out[..., :3] += rng.integers(-2, 3, size=out.shape[:2] + (1,))
    return np.clip(out, 0, 255).astype(np.uint8)


def atlas():
    return _ATLAS[0]


def begin(name, palette, extra_materials=None, emblem=None, panel_ornament=None):
    """Prepare la caravane name : palette, materiaux propres au theme, embleme, atlas peint ; renvoie le modele."""
    set_palette(palette)
    MATERIALS.clear()
    MATERIALS.update(BASE_MATERIALS)
    MATERIALS.update(extra_materials or {})
    CUT.clear()
    CUT.update(n for n in MATERIALS if n.startswith("cut_"))
    set_emblem(emblem or emblem_default)
    set_panel_ornament(panel_ornament)
    OPENWORK.clear()
    _ATLAS[:] = [Atlas(name)]
    Frame._n = 0
    return Model(name)


# ================================================================ primitives des caravanes
def yaw_basis(n):
    """Repere d'un PLAN vertical dont la face visible regarde vers n (horizontal) : u = haut x n (image droite vue
    de face), v = haut."""
    n = np.array(n, float)
    n /= np.linalg.norm(n)
    up = np.array([0.0, 1.0, 0.0])
    return basis(np.cross(up, n), up)


def hang(m, bone, name, top_c, width, length, n, mat, off=0.0, sub=None, flip=False):
    """Plan pendu (banniere, rideau, lambrequin) : bord haut centre en top_c, face visible vers n."""
    R = yaw_basis(n)
    c = np.array(top_c, float) + np.array([0.0, -length / 2, 0.0]) + R[:, 2] * off
    return m.sprite(bone, name, tuple(c), width, length, R, mat, sub=sub, flip=flip)


def ring_seg(m, bone, name, c, radius, ang, L, w, th, mat, axis="x", off=0.0):
    """Segment d'un anneau (jante, cercle, arceau) : boite de longueur L (tangente), epaisseur radiale th (de
    radius - th a radius), largeur w le long de l'axe, a l'angle ang (degres, depuis +Y vers +Z pour l'axe x, vers
    -X pour l'axe z) ; off = decalage le long de l'axe (alternance anti-coplanaires)."""
    cx, cy, cz = c
    if axis == "x":
        fr = Frame(c, _rx(ang))
        return m.box(bone, name, cx - w / 2 + off, cy + radius - th, cz - L / 2, cx + w / 2 + off, cy + radius,
                     cz + L / 2, mat, frame=fr)
    fr = Frame(c, _rz(ang))
    return m.box(bone, name, cx - L / 2, cy + radius - th, cz - w / 2 + off, cx + L / 2, cy + radius,
                 cz + w / 2 + off, mat, frame=fr)


def wheel_hub_y(R, n):
    """Hauteur du moyeu pour qu'une jante de n segments (un segment centre en bas) touche le sol sans le traverser."""
    L = 2 * R * math.tan(math.pi / n) + 0.004
    lo = R
    for k in range(n):
        a = math.radians(180 + k * 360.0 / n)
        for t in (-L / 2, L / 2):
            y = R * math.cos(a) - t * math.sin(a)
            lo = min(lo, y)
    return -lo + 0.003


def wheel(m, bone, name, c, R, side, n_rim=14, n_spokes=10, w=0.15, felloe=0.11, sw=0.06, sd=0.075, hub=0.12,
          hub_len=0.34, rim_mat=None, spoke_mat="beam_h", hub_mat=None, tyre="iron", cap="hubcap", cap_r=0.075):
    """Roue a rayons tournant sur X au moyeu c (rayon exterieur R) : jante de n_rim segments cerclee de fer
    (segments alternes de 1.5/64 le long de l'axe : jamais de faces coplanaires), n_spokes rais (alternes aussi),
    moyeu octogonal (deux boites, la seconde tournee de 45 degres) et chapeau de moyeu cote exterieur (side = +1 :
    roue gauche, exterieur vers +X ; -1 : droite)."""
    cx, cy, cz = c
    rim_mat = rim_mat or {"all": "beam_h", "+y": tyre, "+z": "end", "-z": "end"}
    L = 2 * R * math.tan(math.pi / n_rim) + 0.004
    d = 1.5 / 64
    for k in range(n_rim):
        # alternance symetrique (+-d/2) : les faces interieures de la jante restent a plus de SAFE_GAP de celles des
        # rais (+-sw/2 +-d/2), meme pour une jante etroite
        ring_seg(m, bone, "%s_jante_%d" % (name, k), c, R, 180 + k * 360.0 / n_rim, L, w, felloe, rim_mat,
                 off=d * (k % 2) - d / 2)
    OPENWORK.append((np.array(c, float), R - felloe + 0.005))
    for j in range(n_spokes):
        a = 180 + (j + 0.5) * 360.0 / n_spokes
        fr = Frame(c, _rx(a))
        o = d * (j % 2) - d / 2
        m.box(bone, "%s_rai_%d" % (name, j), cx - sw / 2 + o, cy + 0.10, cz - sd / 2, cx + sw / 2 + o,
              cy + R - felloe + 0.03, cz + sd / 2, {"all": spoke_mat, "+y": "end", "-y": "end"}, frame=fr)
    hub_mat = hub_mat or {"all": "beam_h", "+x": "end", "-x": "end"}
    m.box(bone, name + "_moyeu", cx - hub_len / 2, cy - hub, cz - hub, cx + hub_len / 2, cy + hub, cz + hub, hub_mat)
    m.box(bone, name + "_moyeu_b", cx - hub_len / 2 + 0.03, cy - hub, cz - hub, cx + hub_len / 2 - 0.03, cy + hub,
          cz + hub, {"all": "iron_s"}, frame=Frame(c, _rx(45)))
    xo = cx + side * hub_len / 2
    m.box(bone, name + "_chapeau", min(xo, xo + side * 0.05), cy - cap_r, cz - cap_r, max(xo, xo + side * 0.05),
          cy + cap_r, cz + cap_r, {"all": "trim_s", ("+x" if side > 0 else "-x"): cap})


def lantern(m, parent, k, hook, w=0.3, hg=0.36, chain=0.16, metal="trim_s", glass="glow_lamp", cap=True,
            arm=None):
    """Lanterne suspendue dans l'os lanterne_k (pivot = crochet hook) : chaine, anneau, chapeau a deux etages, toit,
    quatre montants, vitre lumineuse (glow_), socle, pointe. Renvoie le centre de la vitre."""
    x, y, z = hook
    b = m.bone("lanterne_%d" % k, parent, pivot=hook)
    t = 1.5 * P
    m.box(b, "lanterne_%d_chaine" % k, x - 0.6 * P, y - chain, z - 0.6 * P, x + 0.6 * P, y, z + 0.6 * P, "chain")
    y1 = y - chain
    m.box(b, "lanterne_%d_anneau" % k, x - 1.5 * P, y1 - 2 * P - 0.02, z - 0.25 * P, x + 1.5 * P, y1 + 0.5 * P,
          z + 0.25 * P,
          metal)
    y2 = y1 - 2 * P
    if cap:
        m.box(b, "lanterne_%d_chapeau" % k, x - w * 0.22, y2 - 1.5 * P, z - w * 0.22, x + w * 0.22, y2, z + w * 0.22,
              metal)
        y2 -= 1.5 * P
        m.box(b, "lanterne_%d_chapeau_b" % k, x - w * 0.38, y2 - 1.5 * P, z - w * 0.38, x + w * 0.38, y2,
              z + w * 0.38, metal)
        y2 -= 1.5 * P
    m.box(b, "lanterne_%d_toit" % k, x - w / 2 - P, y2 - 1.5 * P, z - w / 2 - P, x + w / 2 + P, y2, z + w / 2 + P,
          metal)
    y3 = y2 - 1.5 * P
    y4 = y3 - hg
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(b, "lanterne_%d_montant_%d%d" % (k, sx > 0, sz > 0), x + sx * w / 2 - (t if sx > 0 else 0), y4,
                  z + sz * w / 2 - (t if sz > 0 else 0), x + sx * w / 2 + (0 if sx > 0 else t), y3,
                  z + sz * w / 2 + (0 if sz > 0 else t), metal)
    # vitre encastree dans le toit et le socle : aucun jour entre elle et eux
    m.box(b, "glow_lanterne_%d_vitre" % k, x - w / 2 + 0.75 * P, y4 - 0.5 * P, z - w / 2 + 0.75 * P,
          x + w / 2 - 0.75 * P, y3 + 0.5 * P, z + w / 2 - 0.75 * P, glass)
    m.box(b, "lanterne_%d_socle" % k, x - w / 2 - P, y4 - 1.5 * P, z - w / 2 - P, x + w / 2 + P, y4, z + w / 2 + P,
          metal)
    # 1.45 : cage devant le verre : deux barreaux par face (a un quart de la largeur, la flamme reste au milieu) et
    # une ceinture autour des montants au tiers bas
    gb, tb = w / 2 - 0.03, 0.3 * P
    for s_ in (-1, 1):
        m.box(b, "lanterne_%d_barreau_x%d" % (k, s_ > 0), x + s_ * w / 4 - tb, y4 - 0.02, z - gb, x + s_ * w / 4 + tb,
              y3 + 0.02, z + gb, metal)
        m.box(b, "lanterne_%d_barreau_z%d" % (k, s_ > 0), x - gb, y4 - 0.02, z + s_ * w / 4 - tb, x + gb, y3 + 0.02,
              z + s_ * w / 4 + tb, metal)
    yc_ = y4 + hg * 0.3
    m.box(b, "lanterne_%d_ceinture" % k, x - w / 2 - 0.017, yc_, z - w / 2 - 0.017, x + w / 2 + 0.017, yc_ + 0.6 * P,
          z + w / 2 + 0.017, metal)
    m.box(b, "lanterne_%d_pointe" % k, x - w * 0.18, y4 - 3.5 * P, z - w * 0.18, x + w * 0.18, y4 - 1.5 * P,
          z + w * 0.18, metal)
    return (x, (y3 + y4) / 2, z)


def bracket(m, bone, name, wall, hook, mat="iron_s", th=1.5 * P, hook_box=True, gusset=0.45):
    """Potence de lanterne : bras horizontal du mur (wall, point engage dans le poteau) au crochet (hook), gousset plein
    sous la moitie du bras (pas de triangle a jour), crochet."""
    wall, hook = np.array(wall, float), np.array(hook, float)
    top = np.array([hook[0], wall[1], hook[2]])
    u = (top - wall) / max(1e-6, np.linalg.norm(top - wall))
    rod(m, bone, name + "_bras", wall, top + u * 0.03, w=th, mat=mat, end=mat)
    # gousset : plaque verticale mince (th / 3, haute de 0.13) engagee dans le bras jusqu'a 0.2 th sous son axe
    # (faces a >= 0.0175 de celles du bras)
    dn = np.array([0.0, -(0.065 + 0.2 * th), 0.0])
    rod(m, bone, name + "_gousset", wall - u * 0.02 + dn, wall + (top - wall) * gusset + dn, w=th / 3, d=0.13,
        mat=mat, end=mat)
    if hook_box:
        m.box(bone, name + "_crochet", hook[0] - 0.9 * P, hook[1] - 0.0, hook[2] - 0.9 * P, hook[0] + 0.9 * P,
              hook[1] + 0.075, hook[2] + 0.9 * P, mat)


def arc_params(x_half, y_eave, y_crown):
    """Cercle du toit arrondi passant par (+-x_half, y_eave) et (0, y_crown) : (yc, R, demi-angle en degres)."""
    yc = (y_crown ** 2 - y_eave ** 2 - x_half ** 2) / (2 * (y_crown - y_eave))
    Rr = y_crown - yc
    return yc, Rr, math.degrees(math.asin(x_half / Rr))


def arc_y(yc, Rr, x):
    return yc + math.sqrt(max(0.0, Rr * Rr - x * x))


def arc_strips(m, bone, name, yc, Rr, amax, z0, z1, n, th, mat, outer=0.0, overlap=0.012, alt=1.5 / 64,
               skip=(), widths=None):
    """Toit (ou arceau) arrondi : 2n bandes planes tournees autour de Z (de -amax a +amax), surface exterieure au
    rayon Rr + outer, epaisseur th ; les bouts des bandes voisines alternent de alt (jamais coplanaires).
    Renvoie [(angle, boite)]."""
    out = []
    step = 2.0 * amax / (2 * n)
    for i in range(2 * n):
        if i in skip:
            continue
        am = -amax + (i + 0.5) * step
        chord = 2 * (Rr + outer) * math.sin(math.radians(step / 2)) + overlap
        if widths:
            chord = widths
        e = alt * (i % 2)
        fr = Frame((0.0, yc, 0.0), _rz(-am))
        b = m.box(bone, "%s_%d" % (name, i), -chord / 2, yc + Rr + outer - th, z0 + e, chord / 2, yc + Rr + outer,
                  z1 - e, mat, frame=fr)
        out.append((am, b))
    return out


def arch_rib(m, bone, name, yc, Rr, amax, zc, n, th, depth, mat, outer=0.0, alt=1.5 / 64, ext=0.03):
    """Arceau arrondi (bord du toit, sangle, renfort) : n segments par cote autour de Z, a z = zc ; segments
    alternes de alt en z ; ext = recouvrement des segments voisins (assez different de celui des bandes du toit pour
    que les bouts des segments du bas ne soient pas coplanaires avec ceux des bandes)."""
    out = []
    step = 2.0 * amax / (2 * n)
    for i in range(2 * n):
        am = -amax + (i + 0.5) * step
        chord = 2 * (Rr + outer) * math.sin(math.radians(step / 2)) + ext
        e = alt * (i % 2)
        fr = Frame((0.0, yc, 0.0), _rz(-am))
        out.append(m.box(bone, "%s_%d" % (name, i), -chord / 2, yc + Rr + outer - th, zc - depth / 2 + e, chord / 2,
                         yc + Rr + outer, zc + depth / 2 + e, mat, frame=fr))
    return out


def gable(m, bone, name, yc, Rr, y0, z0, z1, mat, margin=0.0, dy=0.075, xmax=None):
    """Fronton (avant / arriere) sous le toit arrondi : tranches horizontales de plus en plus etroites de y0 a la
    voute (cercle yc, Rr - margin)."""
    out = []
    y = y0
    i = 0
    top = yc + Rr - margin
    while y < top - 0.03:
        y1 = min(top, y + dy)
        hw = math.sqrt(max(0.0, (Rr - margin) ** 2 - (y1 - yc) ** 2))
        if xmax is not None:
            hw = min(hw, xmax)
        if hw < 0.06:
            break
        out.append(m.box(bone, "%s_%d" % (name, i), -hw, y, z0, hw, y1, z1, mat))
        y = y1
        i += 1
    return out


def stud_row(m, bone, name, pts, s=1.5 * P, mat="trim_s", normal=(1, 0, 0), d=0.02):
    """Clous / rivets decoratifs : petites boites carrees en saillie de d le long de normal."""
    n = np.array(normal, float)
    out = []
    for i, p in enumerate(pts):
        p = np.array(p, float)
        lo = p - s / 2
        hi = p + s / 2
        k = int(np.argmax(np.abs(n)))
        if n[k] > 0:
            lo[k], hi[k] = p[k], p[k] + d
        else:
            lo[k], hi[k] = p[k] - d, p[k]
        out.append(m.box(bone, "%s_%d" % (name, i), lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], mat))
    return out


def _cyl_inset(L):
    """Retrait des bouts de la seconde boite d'un prisme octogonal : au moins 0.018 (jamais coplanaire avec les bouts
    de la premiere) ; 0 = prisme trop court, une seule boite."""
    # >= 0.02 : au-dela de l'ecart du resolveur entre reperes (SAFE_GAP) ; la seconde boite garde au moins MIN_TH
    # (sinon box() l'epaissirait et ses bouts se rapprocheraient de ceux de la premiere)
    e = min(0.025, max(0.02, (L - MIN_TH) / 2 - 0.001))
    return e if L - 2 * e >= MIN_TH + 1e-6 else 0.0


def cylinder_x(m, bone, name, c, r, L, mat, end="end", n=2):
    """Prisme (octogone : deux boites, la seconde tournee de 45 degres) couche le long de X."""
    x, y, z = c
    m.box(bone, name, x - L / 2, y - r * 0.92, z - r * 0.92, x + L / 2, y + r * 0.92, z + r * 0.92,
          {"all": mat, "+x": end, "-x": end})
    e = _cyl_inset(L)
    if n > 1 and e:
        m.box(bone, name + "_b", x - L / 2 + e, y - r * 0.92, z - r * 0.92, x + L / 2 - e, y + r * 0.92,
              z + r * 0.92, {"all": mat, "+x": end, "-x": end}, frame=Frame(c, _rx(45)))


def cylinder_z(m, bone, name, c, r, L, mat, end="end", n=2):
    x, y, z = c
    m.box(bone, name, x - r * 0.92, y - r * 0.92, z - L / 2, x + r * 0.92, y + r * 0.92, z + L / 2,
          {"all": mat, "+z": end, "-z": end})
    e = _cyl_inset(L)
    if n > 1 and e:
        m.box(bone, name + "_b", x - r * 0.92, y - r * 0.92, z - L / 2 + e, x + r * 0.92, y + r * 0.92,
              z + L / 2 - e, {"all": mat, "+z": end, "-z": end}, frame=Frame(c, _rz(45)))


def cylinder_y(m, bone, name, c, r, h, mat, end="end", n=2):
    x, y, z = c
    m.box(bone, name, x - r * 0.92, y, z - r * 0.92, x + r * 0.92, y + h, z + r * 0.92,
          {"all": mat, "+y": end, "-y": end})
    e = _cyl_inset(h)
    if n > 1 and e:
        m.box(bone, name + "_b", x - r * 0.92, y + e, z - r * 0.92, x + r * 0.92, y + h - e, z + r * 0.92,
              {"all": mat, "+y": end, "-y": end}, frame=Frame((x, y + h / 2, z), _ry(45)))


def chest(m, bone, name, c, w, h, d, yaw=0.0, lid=0.32, front="chest_front", top="chest_top", body="crate",
          band="iron_s"):
    """Coffre de voyage : caisse, couvercle debordant (1 px), deux ferrures sur le couvercle ; yaw autour de Y."""
    x, y, z = c
    fr = Frame((x, y + h / 2, z), _ry(yaw)) if abs(yaw) > 1e-6 else None
    hb = h * (1 - lid)
    m.box(bone, name + "_caisse", x - w / 2, y, z - d / 2, x + w / 2, y + hb, z + d / 2,
          {"all": body, "+z": front, "-z": front}, frame=fr)
    m.box(bone, name + "_couvercle", x - w / 2 - P * 0.5, y + hb, z - d / 2 - P * 0.5, x + w / 2 + P * 0.5, y + h,
          z + d / 2 + P * 0.5, {"all": body, "+y": top}, frame=fr)
    for i, xx in enumerate((x - w * 0.3, x + w * 0.3)):
        m.box(bone, "%s_ferrure_%d" % (name, i), xx - P, y + hb - P * 2, z - d / 2 - P * 1.2, xx + P,
              y + h + P * 0.8, z + d / 2 + P * 1.2, band, frame=fr)


def bedroll(m, bone, name, c, r, L, strap="leather", axis="x"):
    """Couverture roulee couchee (octogone), deux sangles de cuir."""
    if axis == "x":
        cylinder_x(m, bone, name, c, r, L, "bedroll_side", end="bedroll_end")
        for i, dx in enumerate((-L * 0.28, L * 0.28)):
            m.box(bone, "%s_sangle_%d" % (name, i), c[0] + dx - P, c[1] - r - P * 0.5, c[2] - r - P * 0.5,
                  c[0] + dx + P, c[1] + r + P * 0.5, c[2] + r + P * 0.5, strap)
    else:
        cylinder_z(m, bone, name, c, r, L, "bedroll_side", end="bedroll_end")
        for i, dz in enumerate((-L * 0.28, L * 0.28)):
            m.box(bone, "%s_sangle_%d" % (name, i), c[0] - r - P * 0.5, c[1] - r - P * 0.5, c[2] + dz - P,
                  c[0] + r + P * 0.5, c[1] + r + P * 0.5, c[2] + dz + P, strap)


def lying_barrel(m, bone, name, c, r, L, axis="x"):
    """Tonneau couche : douelles (octogone) + deux cercles de fer."""
    if axis == "x":
        cylinder_x(m, bone, name, c, r, L, "barrel_side", end="barrel_top")
        for i, dx in enumerate((-L * 0.3, L * 0.3)):
            m.box(bone, "%s_cercle_%d" % (name, i), c[0] + dx - P * 0.8, c[1] - r - P * 0.4, c[2] - r - P * 0.4,
                  c[0] + dx + P * 0.8, c[1] + r + P * 0.4, c[2] + r + P * 0.4, "iron_s")
    else:
        cylinder_z(m, bone, name, c, r, L, "barrel_side", end="barrel_top")
        for i, dz in enumerate((-L * 0.3, L * 0.3)):
            m.box(bone, "%s_cercle_%d" % (name, i), c[0] - r - P * 0.4, c[1] - r - P * 0.4, c[2] + dz - P * 0.8,
                  c[0] + r + P * 0.4, c[1] + r + P * 0.4, c[2] + dz + P * 0.8, "iron_s")


def axis_frame(c, axis):
    """Repere dont l'axe local X est l'axe demande (x, y ou z), pivot c."""
    return Frame(c, {"x": np.eye(3), "y": _rz(90), "z": _ry(90)}[axis])


def gear(m, bone, name, c, r, th, teeth=10, axis="x", mat="trim_s", face="trim_s", hub_mat="iron_s"):
    """Engrenage d'axe x / y / z : disque octogonal (deux carres, le second tourne de 45 degres et plus mince de
    0.04), dents radiales plus epaisses que le disque (faces a 0.02 au-dela : jamais coplanaires), moyeu."""
    base = axis_frame(c, axis)
    x, y, z = c
    th = max(th, 0.072)          # le disque tourne (plus mince de 0.04) garde au moins 0.032
    s = r * 0.62
    fm = {"all": mat, "+x": face, "-x": face}
    m.box(bone, name + "_disque", x - th / 2, y - s, z - s, x + th / 2, y + s, z + s, fm, frame=Frame(c, _rx(0), base))
    m.box(bone, name + "_disque_b", x - th / 2 + 0.02, y - s, z - s, x + th / 2 - 0.02, y + s, z + s, fm,
          frame=Frame(c, _rx(45), base))
    tw = min(2 * math.pi * r / teeth * 0.5, 0.16)
    for k in range(teeth):
        a = (k + 0.5) * 360.0 / teeth
        m.box(bone, "%s_dent_%d" % (name, k), x - th / 2 - 0.02, y + min(s * 0.92, s - 0.02), z - tw / 2, x + th / 2 + 0.02, y + r,
              z + tw / 2, mat, frame=Frame(c, _rx(a), base))
    m.box(bone, name + "_moyeu", x - th / 2 - 0.05, y - r * 0.2, z - r * 0.2, x + th / 2 + 0.05, y + r * 0.2,
          z + r * 0.2, hub_mat, frame=Frame(c, _rx(0), base))


# ================================================================ audit (contrat des caravanes)
BONE_WHEELS = ("roue_av_g", "roue_av_d", "roue_ar_g", "roue_ar_d")
REQUIRED = BONE_WHEELS + ("train_avant", "caisse", "brancards")
ANIM_PREFIX = ("lanterne_", "banniere_", "tissu_", "rideau_", "bagage_", "engrenage_", "piston_", "cristal_",
               "aube_", "porte")
UNDER_CAISSE = ANIM_PREFIX + ("cheminee",)


LIST = int(os.environ.get("CAR_LIST", "12"))      # lignes de detail de l'audit


def audit(model, tex, required=(), verbose=True, max_cubes=MAX_CUBES, pivots=None):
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
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = []
    chains = {}
    for g, parent in _bones(model):
        n = g["name"]
        names.append(n)
        chains[n] = chains.get(parent["name"], []) + [parent["name"]] if parent is not None else []
        rec = _cubes_rec(g, elements)
        if n.startswith(ANIM_PREFIX) or n in REQUIRED or n == "cheminee":
            if not rec:
                probs.append("os anime vide: " + n)
        if n.startswith("cristal_") and not any(e["name"].startswith("glow") for e in rec):
            probs.append("cristal sans cube glow: " + n)
        if n.startswith("engrenage_") and n.split("_")[1] not in ("x", "y", "z"):
            probs.append("engrenage sans axe dans le nom: " + n)
        if n.startswith("fx_"):
            probs.append("os fx_ inutile (les particules sont dans le descripteur): " + n)
    for n in set(names):
        if names.count(n) > 1 and (n.startswith(ANIM_PREFIX) or n in REQUIRED or n == "cheminee"):
            probs.append("nom d'os en double: " + n)
    for r in tuple(REQUIRED) + tuple(required):
        if r not in names:
            probs.append("os requis absent: " + r)
    for n in names:
        if n.startswith(UNDER_CAISSE) and "caisse" not in chains.get(n, []):
            probs.append("os hors de la caisse: " + n)
    for n in ("roue_av_g", "roue_av_d"):
        if n in chains and "train_avant" not in chains[n]:
            probs.append("roue avant hors du train_avant: " + n)
    for pref in ("lanterne_", "bagage_"):        # 1.44 : plus de bannieres (os banniere_* facultatifs)
        if not any(n.startswith(pref) for n in names):
            probs.append("aucun os " + pref + "*")
    if pivots:
        bones = {g["name"]: g for g, _p in _bones(model)}
        for n, p in pivots.items():
            o = np.array(bones[n]["origin"], float) if n in bones else None
            want = np.array([-p[0] * 16, p[1] * 16, -p[2] * 16])
            if o is None or np.abs(o - want).max() > 1e-3:
                probs.append("pivot de %s: %s au lieu de %s" % (n, None if o is None else o.tolist(), want.tolist()))
    if len(model["elements"]) > max_cubes:
        probs.append("trop de cubes: %d" % len(model["elements"]))
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    if lo[1] < -1e-6:
        low = min(faces, key=lambda f: f["corners"][:, 1].min())
        probs.append("sous le sol: y=%.3f (%s)" % (lo[1], low["el"]))
    for n in BONE_WHEELS:
        wf = [f for f in faces if n in f["chain"]]
        if wf:
            ymin = min(f["corners"][:, 1].min() for f in wf)
            if ymin > 0.02:
                probs.append("%s ne touche pas le sol (y min %.3f)" % (n, ymin))
    rep["contract"] = probs
    rep["cubes"] = len(model["elements"])
    rep["anim"] = sorted(n for n in names if n.startswith(ANIM_PREFIX) or n in REQUIRED or n == "cheminee")
    rep["defects"] = (len(rep["coplanar"]) + len(rep["alpha"]) + rep["alpha_texels"] + len(rep["holes"]) +
                      len(rep["thin"]) + len(rep["planes"]) + len(probs))
    if verbose:
        print("  AUDIT %s: coplanaires=%d alpha=%d texels_alpha=%d trous=%d fins=%d plans_invalides=%d" % (
            model["name"], len(rep["coplanar"]), len(rep["alpha"]), rep["alpha_texels"], len(rep["holes"]),
            len(rep["thin"]), len(rep["planes"])))
        for p in rep["coplanar"][:LIST]:
            print("     %s.%s ~ %s.%s d=%.4fpx" % p)
        for h in rep["holes"][:LIST]:
            print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        for p in rep["alpha"][:6]:
            print("     alpha %s" % (p,))
        for p in rep["planes"][:6]:
            print("     plan %s" % (p,))
        print("  AUDIT %s: cubes=%d contrat=%s" % (model["name"], rep["cubes"], probs))
        print("  AUDIT %s: os animes=%s" % (model["name"], rep["anim"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


# ================================================================ planches
def _label(im, txt, xy=(8, 6), col=(240, 230, 210)):
    ImageDraw.Draw(im).text(xy, txt, fill=col)
    return im


def ortho_for(W, H, span_w, span_h):
    """Parametre ortho du rasteriseur (hauteur visible = 1.5 x ortho) pour cadrer span_w x span_h (blocs)."""
    return max(span_w * H / W, span_h) / 1.5


# ---------------------------------------------------------------- apercu des pieces rapportees (planches seulement)
# formes approchees des blocs (pixels du bloc 0..16) : (x0, y0, z0, x1, y1, z1, materiau)
_LANT = [(5, 1, 5, 11, 2, 11, "@f"), (5, 7, 5, 11, 8, 11, "@f"), (5.5, 2, 5.5, 10.5, 7, 10.5, "@g"),
         (5, 2, 5, 5.8, 7, 5.8, "@f"), (10.2, 2, 5, 11, 7, 5.8, "@f"), (5, 2, 10.2, 5.8, 7, 11, "@f"),
         (10.2, 2, 10.2, 11, 7, 11, "@f"), (6, 8, 6, 10, 10, 10, "@f"), (7.4, 10, 7.6, 8.6, 15, 8.4, "chain")]
STAND_INS = [
    ("bunting", [(0, 11, 7.5, 16, 12, 8.5, "rope_h"), (5.5, 1, 5.5, 10.5, 7, 10.5, "@g"), (5, 7, 5, 11, 8, 11, "@f"),
                 (6, 8, 6, 10, 9.5, 10, "@f"), (7.5, 9.5, 7.6, 8.5, 11, 8.4, "chain")]),
    ("lantern", _LANT),
    ("_crate", [(0, 0, 0, 16, 16, 16, {"all": "crate_side", "+y": "crate_top"})]),
    ("basket", [(0, 0, 0, 16, 14, 16, {"all": "crate_v", "+y": "linen"})]),
    ("barrel", [(1, 0, 1, 15, 16, 15, {"all": "barrel_side", "+y": "barrel_top", "-y": "barrel_top"})]),
    ("chest", [(1, 0, 1, 15, 10, 15, {"all": "crate", "-z": "chest_front"}),
               (1, 10, 1, 15, 14, 15, {"all": "crate", "+y": "chest_top"}), (7, 7, 0.5, 9, 11, 1, "trim_s")]),
    ("cooking_pot", [(2, 0, 2, 14, 9, 14, "iron"), (1, 9, 1, 15, 10, 15, "iron_s"), (5, 10, 5, 11, 11, 11, "iron_s"),
                     (0, 6, 7, 2, 8, 9, "iron_s"), (14, 6, 7, 16, 8, 9, "iron_s")]),
    ("cauldron", [(0, 0, 0, 16, 16, 16, "iron")]),
    ("amethyst", [(4, 0, 7, 12, 8, 9, "glow_crystal"), (7, 0, 4, 9, 11, 12, "glow_crystal")]),
    ("candle", [(5, 0, 5, 7, 5, 7, "paper"), (9, 0, 6, 11, 4, 8, "paper"), (6.5, 0, 9, 8.5, 6, 11, "paper"),
                (5.6, 5, 5.6, 6.4, 6.4, 6.4, "glow_core"), (9.6, 4, 6.6, 10.4, 5.4, 7.4, "glow_core"),
                (7.1, 6, 9.6, 7.9, 7.4, 10.4, "glow_core")]),
    ("book_pile", [(4.2, 0.2, 3.6, 12.5, 2.2, 12.7, "leather"), (4.6, 2.2, 4.4, 12, 4.2, 12, "paper"),
                   (5, 4.2, 5, 11.6, 6.3, 11.4, "leather")]),
    ("bookshelf", [(0, 0, 0, 16, 16, 16, {"all": "crate_v", "-z": "planks", "+z": "planks"})]),
    ("amphora", [(3, 0, 3, 13, 11, 13, "leather"), (5, 11, 5, 11, 15, 11, "leather"), (4.5, 15, 4.5, 11.5, 16, 11.5,
                                                                                     "leather")]),
    ("decorated_pot", [(1, 0, 1, 15, 13, 15, "leather"), (4, 13, 4, 12, 16, 12, "leather")]),
    ("lightning_rod", [(7, 0, 7, 9, 12, 9, "copper"), (6, 12, 6, 10, 16, 10, "copper")]),
    ("iron_chain", [(6.5, 0, 7.5, 9.5, 16, 8.5, "chain"), (7.5, 0, 6.5, 8.5, 16, 9.5, "chain")]),
    ("cave_vines", [(7.5, 0, 3, 8.5, 16, 13, "fabric"), (5, 2, 7.5, 7, 4, 8.5, "glow_core"),
                    (9, 9, 7.5, 11, 11, 8.5, "glow_core")]),
    ("bone_block", [(0, 0, 0, 16, 16, 16, "paper")]),
    ("bale", [(0, 0, 0, 16, 16, 16, {"all": "rope_h", "+y": "rope_v"})]),
    ("rice_bag", [(1, 0, 1, 15, 12, 15, "linen"), (5, 12, 5, 11, 15, 11, "linen")]),
    ("bell", [(5, 2, 5, 11, 9, 11, "trim_s"), (4, 2, 4, 12, 3, 12, "trim_s"), (7, 9, 7, 9, 12, 9, "iron_s")]),
    ("skull", [(4, 0, 4, 12, 8, 12, "paper")]),
    # 1.43 (interieurs) ; la toile n'existe que dans l'atlas de la caravane des ruines
    ("cobweb", [(1, 1, 7.9, 15, 15, 8.1, "cut_toile"), (7.9, 1, 1, 8.1, 15, 15, "cut_toile")]),
    # tete de dragon : tete (12 px) et museau vers -z (rot y 0), deux cornes
    ("dragon_head", [(2, 0, 0.5, 14, 12, 12.5, "paper"), (3.5, 1, -5.5, 12.5, 5, 0.5, "paper"),
                     (3, 12, 6, 5, 15, 10, "paper"), (11, 12, 6, 13, 15, 10, "paper")]),
]


def _stand_in_shape(item):
    it = item.split(":")[-1]
    for key, shape in STAND_INS:
        if key == "_crate" and it.endswith("_crate"):
            return shape
        if key in it:
            return shape
    return [(2, 0, 2, 14, 12, 14, "crate")]


def _find_bone(b, name):
    if b.name == name:
        return b
    for ch in b.children:
        r = _find_bone(ch, name)
        if r is not None:
            return r
    return None


LIGHT_GLASS = {"chaude": "glow_lamp", "ame": "glow_crystal", "violette": "glow_crystal", "cuivre": "glow_core",
               "aucune": "glow_lamp"}


def stand_ins(m, atts, frame_mat=None):
    """Ajoute au modele (pour les planches seulement, jamais exporte) une forme approchee de chaque piece
    rapportee, au centre pos, a l'echelle et dans l'orientation donnees, avec la chaine jusqu'au crochet (hang)."""
    ap = m.bone("apercu_pieces", m.root)
    for i, a in enumerate(atts):
        if not (a.get("item") or a.get("fallback")):
            continue
        p = a["pos"]
        c = np.array([-p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])
        sc = a.get("scale", 1.0)
        rx, ry, rz = a.get("rot", (0, 0, 0))
        R = _rz(-rz) @ _ry(ry) @ _rx(-rx)
        # pos (convention de docs/CARAVANES.md) -> centre de l'espace du bloc
        if a.get("hang") and "chain" in a:
            c = c - np.array([0.0, a["chain"] / 16.0 + 0.5 * sc, 0.0])
        elif a.get("block", True):
            c = c + R @ np.array([0.0, 0.5 * sc, 0.0])
        fr = Frame(tuple(c), R)
        item = a.get("item") or a.get("fallback")
        fmat = frame_mat or ("copper" if "copper" in item else "iron_s")
        gmat = LIGHT_GLASS.get(a.get("light", "chaude"), "glow_lamp")
        for j, (x0, y0, z0, x1, y1, z1, mat) in enumerate(_stand_in_shape(item)):
            mat = {"@f": fmat, "@g": gmat}.get(mat, mat) if isinstance(mat, str) else mat
            q0 = c + np.array([-(x1 - 8), y0 - 8, -(z1 - 8)]) / 16.0 * sc
            q1 = c + np.array([-(x0 - 8), y1 - 8, -(z0 - 8)]) / 16.0 * sc
            m.box(ap, "apercu_%d_%d" % (i, j), q0[0], q0[1], q0[2], q1[0], q1[1], q1[2], mat, frame=fr)
        if a.get("hang"):
            b = _find_bone(m.root, a["bone"])
            if b is not None:
                top = c[1] + (15.0 / 16 - 0.5) * sc
                hy = float(b.pivot[1])
                if hy > top + 0.01:
                    m.box(ap, "apercu_%d_chaine" % i, c[0] - 0.02, top - 0.01, c[2] - 0.006, c[0] + 0.02, hy,
                          c[2] + 0.006, "chain")
                    m.box(ap, "apercu_%d_chaine_b" % i, c[0] - 0.006, top - 0.01, c[2] - 0.02, c[0] + 0.006, hy,
                          c[2] + 0.02, "chain")


def big_views(model, tex):
    """Vues des grandes planches : 3/4 avant gauche, face, profil gauche, 3/4 arriere droit, profil droit,
    arriere."""
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    L, Wd, Hh = hi[2] - lo[2], hi[0] - lo[0], hi[1] - lo[1]
    out = [("3/4 avant gauche", render(model, tex, 1320, 860, **cam(model, 38.0, 16.0, fov=26, zoom=0.7))),
           ("face avant", render(model, tex, 664, 860, eye=(c[0], c[1], c[2] + 60), target=tuple(c),
                                 ortho=ortho_for(664, 860, Wd * 1.1, Hh * 1.1))),
           ("profil gauche", render(model, tex, 1320, 640, eye=(c[0] + 60, c[1], c[2]), target=tuple(c),
                                    ortho=ortho_for(1320, 640, L * 1.05, Hh * 1.1))),
           ("3/4 arriere droit", render(model, tex, 664, 640, **cam(model, -140.0, 20.0, fov=26, zoom=0.74))),
           ("profil droit", render(model, tex, 1320, 640, eye=(c[0] - 60, c[1], c[2]), target=tuple(c),
                                   ortho=ortho_for(1320, 640, L * 1.05, Hh * 1.1))),
           ("3/4 avant droit", render(model, tex, 664, 640, **cam(model, -40.0, 18.0, fov=26, zoom=0.74)))]
    return out


def big_board(model, tex, name, label=""):
    """Grande planche <OUT>/<name>_planche.png (2000 px de large)."""
    vs = big_views(model, tex)
    sh = Image.new("RGB", (8 + 1320 + 8 + 664 + 8, 26 + 860 + 8 + 640 + 8 + 640 + 8), (18, 16, 22))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    y1, y2, y3 = 26, 26 + 868, 26 + 868 + 648
    pos = [(8, y1), (1336, y1), (8, y2), (1336, y2), (8, y3), (1336, y3)]
    for (t, im), (x, y) in zip(vs, pos):
        sh.paste(im, (x, y))
        dr.text((x + 6, y + 4), t, fill=(235, 225, 200))
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "%s_planche.png" % name)
    sh.save(out)
    print("planche:", out)
    return out


def icon(model, tex, path, yaw=38.0, pitch=22.0, zoom=0.62):
    return icon_png(model, tex, path, yaw, pitch, zoom)


# ================================================================ 1.43 : porte animee, interieur (vues et controles)
def render_in(model, tex, W, H, eye, target, fov=70.0, rots=None, keep=None, flats=(), bg=(26, 24, 30), near=0.02,
              ortho=None):
    """Rendu qui peut se faire DE L'INTERIEUR de la caisse : chaque face est decoupee contre le plan proche (le
    rasteriseur commun jette une face des qu'un sommet passe derriere l'oeil). rots = rotations d'os a la Blockbench
    ({"porte": [0, -100, 0]}) ; keep = filtre des faces (f -> bool) ; flats = [(coins 4 x 3, rgb)] dessines en
    aplat ombre (mannequins des passagers, gabarits). Meme ombrage que le jeu (dessus 1, z 0.8, x 0.6, dessous 0.5),
    glow* en pleine lumiere."""
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up = np.array([0, 1, 0.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    img = np.zeros((H, W, 3), float)
    img[:] = bg
    zbuf = np.full((H, W), np.inf)
    tex = np.asarray(tex).astype(float)
    tw, th = tex.shape[1], tex.shape[0]
    f_ = (H / 2) / math.tan(math.radians(fov) / 2)

    def cam_pt(p):
        d = p - eye
        return np.array([d @ right, d @ up, d @ fwd])

    def proj(q):
        if ortho:
            s = H / ortho / 1.5
            return np.array([W / 2 + q[0] * s, H / 2 - q[1] * s, q[2]])
        return np.array([W / 2 + q[0] * f_ / q[2], H / 2 - q[1] * f_ / q[2], q[2]])

    def clip(poly):
        """Sutherland-Hodgman contre z = near ; poly = [(q camera, uv)]."""
        if ortho:
            return poly
        out = []
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            ina, inb = a[0][2] > near, b[0][2] > near
            if ina:
                out.append(a)
            if ina != inb:
                t = (near - a[0][2]) / (b[0][2] - a[0][2])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out

    def raster(poly, sh, col=None):
        pts = [(proj(q), uv, q[2]) for q, uv in poly]
        for i in range(1, len(pts) - 1):
            (a, ua, za), (b, ub, zb), (c, uc, zc) = pts[0], pts[i], pts[i + 1]
            xmin, xmax = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin, ymax = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if xmin > xmax or ymin > ymax:
                continue
            xs_, ys_ = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            w0 = ((b[1] - c[1]) * (xs_ - c[0]) + (c[0] - b[0]) * (ys_ - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs_ - c[0]) + (a[0] - c[0]) * (ys_ - c[1])) / det
            w2 = 1 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not mask.any():
                continue
            if ortho:
                z = w0 * za + w1 * zb + w2 * zc
                uu = w0 * ua[0] + w1 * ub[0] + w2 * uc[0]
                vv = w0 * ua[1] + w1 * ub[1] + w2 * uc[1]
            else:
                iz = w0 / za + w1 / zb + w2 / zc
                z = 1 / iz
                uu = (w0 * ua[0] / za + w1 * ub[0] / zb + w2 * uc[0] / zc) * z
                vv = (w0 * ua[1] / za + w1 * ub[1] / zb + w2 * uc[1] / zc) * z
            if col is None:
                tx = np.clip(np.floor(uu).astype(int), 0, tw - 1)
                ty = np.clip(np.floor(vv).astype(int), 0, th - 1)
                cc = tex[ty, tx]
                mask &= cc[..., 3] > 127
                rgbv = cc[..., :3]
            else:
                rgbv = np.broadcast_to(np.array(col, float), mask.shape + (3,))
            sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
            mask &= z < sub - 1e-5
            if not mask.any():
                continue
            sub[mask] = z[mask]
            img[ymin:ymax + 1, xmin:xmax + 1][mask] = rgbv[mask] * sh

    def shade_of(corners, glow):
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            return None
        n /= nn
        return 1.0 if glow else (0.6 * n[0] ** 2 + 0.8 * n[2] ** 2 + (1.0 if n[1] > 0 else 0.5) * n[1] ** 2)

    for f in DA.faces_of(model, rots):
        if keep is not None and not keep(f):
            continue
        sh = shade_of(f["corners"], f["glow"])
        if sh is None:
            continue
        poly = clip([(cam_pt(c), np.array(uv, float)) for c, uv in zip(f["corners"], f["uvs"])])
        if len(poly) >= 3:
            raster(poly, sh)
    for corners, col in flats:
        corners = np.array(corners, float)
        sh = shade_of(corners, False)
        if sh is None:
            continue
        poly = clip([(cam_pt(c), np.zeros(2)) for c in corners])
        if len(poly) >= 3:
            raster(poly, sh, col)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def box_quads(lo, hi, col, R=None, c=None):
    """Les six faces (aplats) d'une boite lo..hi (repere du vehicule), tournee de R autour de c si donnes."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    out = []
    for k in range(3):
        o = [j for j in range(3) if j != k]
        for s in (0, 1):
            cs = []
            for ua, va in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = np.zeros(3)
                q[k] = (lo, hi)[s][k]
                q[o[0]] = (lo, hi)[ua][o[0]]
                q[o[1]] = (lo, hi)[va][o[1]]
                cs.append(q if R is None else np.array(c) + R @ (q - np.array(c)))
            out.append((np.array(cs), col))
    return out


def seat_zones(seat, pad=0.0):
    """Volume d'un joueur assis a une place interieure (descripteur : pos = dessus de l'assise, lacet 90 = regard
    vers -x, 270 = vers +x) : [(nom, lo, hi)] en blocs. Pieds a pos.y - 0.6 (point d'attache du joueur) : jambes
    horizontales a la hanche vers l'allee (0.8 bloc), buste et bras (largeur 1 le long de z), tete (0.5)."""
    (sx, sy, sz), yaw = seat["pos"], seat["yaw"]
    s = -1.0 if abs(yaw - 90.0) < 1 else 1.0         # direction du regard le long de x
    p = pad

    def bx(nm, xa, xb, ya, yb, za, zb):
        return (nm, (min(xa, xb) - p, ya - p, za - p), (max(xa, xb) + p, yb + p, zb + p))
    return [bx("jambes", sx, sx + s * 0.8, sy + 0.02, sy + 0.3, sz - 0.27, sz + 0.27),
            bx("buste", sx - s * 0.13, sx + s * 0.42, sy + 0.15, sy + 0.9, sz - 0.5, sz + 0.5),
            bx("tete", sx - s * 0.25, sx + s * 0.25, sy + 0.9, sy + 1.4, sz - 0.25, sz + 0.25)]


def mannequin_quads(seat, col=(150, 170, 205)):
    """Aplats d'un joueur assis (gabarit des vues interieures)."""
    (sx, sy, sz), yaw = seat["pos"], seat["yaw"]
    s = -1.0 if abs(yaw - 90.0) < 1 else 1.0
    out = []
    for dz in (-0.125, 0.125):
        out += box_quads((min(sx, sx + s * 0.75), sy + 0.03, sz + dz - 0.12),
                         (max(sx, sx + s * 0.75), sy + 0.27, sz + dz + 0.12), col)
    out += box_quads((sx - 0.125, sy + 0.15, sz - 0.25), (sx + 0.125, sy + 0.9, sz + 0.25), col)
    for dz in (-0.375, 0.375):
        out += box_quads((min(sx - 0.1, sx + s * 0.3), sy + 0.45, sz + dz - 0.12),
                         (max(sx - 0.1, sx + s * 0.3), sy + 0.75, sz + dz + 0.12), tuple(int(c * 0.9) for c in col))
    out += box_quads((sx - 0.25, sy + 0.9, sz - 0.25), (sx + 0.25, sy + 1.4, sz + 0.25), (215, 185, 160))
    return out


def elem_obbs(model, rots=None):
    """Boite orientee de chaque element : [(nom, chaine d'os (du plus proche au plus lointain), centre, axes
    (colonnes), demi-cotes)], en blocs dans le repere du vehicule (rotations d'os rots a la Blockbench)."""
    m = DA.with_rot(model, rots) if rots else model
    elements = {e["uuid"]: e for e in m["elements"]}
    FL = np.diag([-1.0, 1.0, -1.0])
    out = []

    def walk(g, chain):
        chain = [g] + chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
                continue
            e = elements[ch]
            f, t = np.array(e["from"], float), np.array(e["to"], float)
            A = GG_ROT(e.get("rotation", [0, 0, 0]))
            o = np.array(e.get("origin", [0, 0, 0]), float)
            b = o - A @ o
            for gg in chain:
                Rg = GG_ROT(gg.get("rotation", [0, 0, 0]))
                og = np.array(gg["origin"], float)
                A, b = Rg @ A, Rg @ b + og - Rg @ og
            c = A @ ((f + t) / 2) + b
            out.append((e["name"], [x["name"] for x in chain], FL @ c / 16.0, FL @ A, np.abs(t - f) / 32.0))
    for g in m["outliner"]:
        walk(g, [])
    return out


def GG_ROT(deg):
    a, b, c = [math.radians(float(d)) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def obb_overlap(c1, A1, h1, c2, A2, h2, eps=0.0):
    """Les deux boites orientees se recouvrent-elles de plus de eps (theoreme de l'axe separateur) ?"""
    d = np.array(c2, float) - np.array(c1, float)
    axes = [A1[:, i] for i in range(3)] + [A2[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            v = np.cross(A1[:, i], A2[:, j])
            if np.linalg.norm(v) > 1e-6:
                axes.append(v / np.linalg.norm(v))
    for ax in axes:
        r1 = sum(h1[k] * abs(A1[:, k] @ ax) for k in range(3))
        r2 = sum(h2[k] * abs(A2[:, k] @ ax) for k in range(3))
        if abs(d @ ax) >= r1 + r2 - eps:
            return False
    return True


def att_obbs(atts, model=None):
    """Boites approchees des pieces rapportees (forme d'apercu, echelle, rotation), repere du vehicule : [(nom,
    os, centre, axes, demi-cotes)]."""
    out = []
    for i, a in enumerate(atts):
        if not (a.get("item") or a.get("fallback")):
            continue
        p = a["pos"]
        c = np.array([-p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])
        sc = a.get("scale", 1.0)
        rx, ry, rz = a.get("rot", (0, 0, 0))
        R = _rz(-rz) @ _ry(ry) @ _rx(-rx)
        if a.get("hang") and "chain" in a:
            c = c - np.array([0.0, a["chain"] / 16.0 + 0.5 * sc, 0.0])
        elif a.get("block", True):
            c = c + R @ np.array([0.0, 0.5 * sc, 0.0])
        sh = np.array(_stand_in_shape(a.get("item") or a.get("fallback")), dtype=object)
        lo = np.array([min(float(s[0]) for s in sh), min(float(s[1]) for s in sh), min(float(s[2]) for s in sh)])
        hi = np.array([max(float(s[3]) for s in sh), max(float(s[4]) for s in sh), max(float(s[5]) for s in sh)])
        if not a.get("block", True):
            lo, hi = np.array([4.0, 4.0, 7.5]), np.array([12.0, 12.0, 8.5])     # objet plat de 0.5 bloc
        q0 = np.array([-(hi[0] - 8), lo[1] - 8, -(hi[2] - 8)]) / 16.0 * sc
        q1 = np.array([-(lo[0] - 8), hi[1] - 8, -(lo[2] - 8)]) / 16.0 * sc
        cc = c + R @ ((q0 + q1) / 2)
        out.append(("piece_%d_%s" % (i, (a.get("item") or "").split(":")[-1]), [a.get("bone", "")], cc, R,
                    np.abs(q1 - q0) / 2))
    return out


# ================================================================ finition : export, descripteur, icone, audit
# ================================================================ 1.45 : niveau de detail (LOD)
LOD_SHARE = 0.35                    # au plus 35 % des elements du modele complet
LOD_DROP = ("interieur",)           # groupes sans elements dans le LOD (leurs os restent, vides : memes noms d'os)
LOD_KEEP = ("_jante_", "_rai_", "_moyeu", "_chapeau",     # roues (elles tournent : toujours la meme silhouette)
            "_rideau_")                                       # rideaux devant les vitres (sinon la vitre nue brille)
LOD_SKIP = ("_bandage_",)           # le bandage est porte par la jante du LOD (LOD_RIM)
LOD_RIM = 0.015                     # la jante du LOD s'epaissit vers l'exterieur (2 cm sous le bord du bandage : jamais
                                    # sous le sol) et porte le bandage peint (jante_lod, bande_roul)


def _chain_names(b):
    out = []
    x = b.bone
    while x is not None:
        out.append(x.name)
        x = x.parent
    return out


def _face_area_px(b):
    d = sorted(((b.hi - b.lo) * 16).tolist(), reverse=True)
    return d[0] * d[1]


def _id_buffer(quads, alpha, W, H, eye, target, fov):
    """Tampon d'identifiants (meme rasteriseur que doorlib_large.render, alpha de l'atlas respecte) : pour chaque
    pixel, l'indice du quad visible le plus proche (-1 : fond)."""
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0, 1, 0.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    ids = np.full((H, W), -1, np.int32)
    zbuf = np.full((H, W), np.inf)
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    th, tw = alpha.shape
    for qi, (corners, uvs) in enumerate(quads):
        d = np.asarray(corners) - eye
        z = d @ fwd
        if z.min() <= 0.05:
            continue
        P = np.stack([W / 2 + (d @ right) * f / z, H / 2 - (d @ up) * f / z, z], 1)
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = P[list(tri)]
            ua, ub, uc = (np.asarray(uvs[i], float) for i in tri)
            x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if x0 > x1 or y0 > y1:
                continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            xs_, ys_ = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((b[1] - c[1]) * (xs_ - c[0]) + (c[0] - b[0]) * (ys_ - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs_ - c[0]) + (a[0] - c[0]) * (ys_ - c[1])) / det
            w2 = 1 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not mask.any():
                continue
            iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
            zz = 1 / iz
            uu = (w0 * ua[0] / a[2] + w1 * ub[0] / b[2] + w2 * uc[0] / c[2]) * zz
            vv = (w0 * ua[1] / a[2] + w1 * ub[1] / b[2] + w2 * uc[1] / c[2]) * zz
            tx = np.clip(np.floor(uu).astype(int), 0, tw - 1)
            ty = np.clip(np.floor(vv).astype(int), 0, th - 1)
            mask &= alpha[ty, tx] > 127
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            mask &= zz < sub - 1e-5
            if not mask.any():
                continue
            sub[mask] = zz[mask]
            ids[y0:y1 + 1, x0:x1 + 1][mask] = qi
    return ids


LOD_VIEWS = [(yaw, pitch) for pitch in (10.0, 32.0) for yaw in range(0, 360, 45)]
LOD_DIST = 25.0                     # blocs (le moteur bascule a 28) ; densite de pixels d'un ecran 1080p a 70 degres


def visible_pixels(model, tex):
    """Ce que chaque element (par nom) pese vu de loin : pixels ou il est vu de LOD_VIEWS a LOD_DIST blocs, comme a
    l'ecran (1080p, champ vertical de 70 degres), chaque pixel compte d'autant plus que sa couleur (texture moyenne de
    la face) s'ecarte de la luminance moyenne de la caravane (garnitures dorees sur bois sombre, bandes claires...)."""
    fs = DA.faces_of(model)
    quads = [(f["corners"], f["uvs"]) for f in fs]
    names = [f["el"] for f in fs]
    pts = np.vstack([f["corners"] for f in fs])
    c = (pts.min(0) + pts.max(0)) / 2
    W, H = 360, 240
    fov = 2 * math.degrees(math.atan(H * math.tan(math.radians(35)) / 1080))
    arr = np.asarray(tex)
    alpha = arr[..., 3]
    cnt = np.zeros(len(quads))
    for yaw, pitch in LOD_VIEWS:
        a, e = math.radians(yaw), math.radians(pitch)
        eye = c + LOD_DIST * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        ids = _id_buffer(quads, alpha, W, H, eye, c, fov)
        u, n = np.unique(ids[ids >= 0], return_counts=True)
        cnt[u] += n
    lum = np.zeros(len(quads))
    th, tw = alpha.shape
    for qi in np.nonzero(cnt)[0]:
        uv = np.asarray(quads[qi][1], float)
        u0, v0 = np.clip(np.floor(uv.min(0)).astype(int), 0, [tw - 1, th - 1])
        u1, v1 = np.clip(np.ceil(uv.max(0)).astype(int), [u0 + 1, v0 + 1], [tw, th])
        reg = arr[v0:v1, u0:u1, :3].reshape(-1, 3).astype(float)
        lum[qi] = float((reg @ np.array([0.299, 0.587, 0.114])).mean())
    ref = float((lum * cnt).sum() / max(1.0, cnt.sum()))
    wgt = 1.0 + np.maximum(0.0, np.abs(lum - ref) - 15.0) / 30.0
    px = {}
    for qi in np.nonzero(cnt)[0]:
        px[names[qi]] = px.get(names[qi], 0.0) + float(cnt[qi] * wgt[qi])
    return px


def lod_select(m, share=LOD_SHARE, px=None):
    """Boites du LOD : ni l'interieur ni les elements de moins de 2 px de cote ; toutes les vitres et lumieres
    (glow) vues ; puis les elements les plus vus de loin (px : pixels vus par nom d'element, voir visible_pixels),
    jusqu'a share du nombre d'elements du modele complet. Sans px : roues (jante, rais, moyeu), plus grand element de
    chaque os, puis les plus grandes faces."""
    n_max = int(share * len(m.boxes))
    cand = [b for b in m.boxes if not set(_chain_names(b)) & set(LOD_DROP)]
    big = [b for b in cand if float(((b.hi - b.lo) * 16).max()) >= 2.0]
    if px is not None:
        same = {}
        for b in m.boxes:
            same[b.name] = same.get(b.name, 0) + 1
        score = {id(b): px.get(b.name, 0) / same[b.name] for b in cand}
        must = [b for b in cand if (b.name.startswith("glow") and score[id(b)] > 0) or any(k in b.name for k in LOD_KEEP)]
        ids = {id(b) for b in must}
        rest = sorted((b for b in big if id(b) not in ids and score[id(b)] > 0 and not any(k in b.name for k in LOD_SKIP)),
                      key=lambda b: -score[id(b)])
        return must + rest[:max(0, n_max - len(must))]
    must = {id(b): b for b in cand if b.name.startswith("glow") or any(k in b.name for k in LOD_KEEP)}
    by_bone = {}
    for b in big:
        by_bone.setdefault(id(b.bone), []).append(b)
    for bs in by_bone.values():
        if not any(id(x) in must for x in bs):
            bb = max(bs, key=_face_area_px)
            must[id(bb)] = bb
    rest = sorted((b for b in big if id(b) not in must), key=_face_area_px, reverse=True)
    return list(must.values()) + rest[:max(0, n_max - len(must))]


def lod_json(m, png, share=LOD_SHARE, full=None):
    """Modele LOD (meme repere, memes os, memes textures dans le meme ordre) : les boites de lod_select (classees aux
    pixels vus du modele complet exporte full), faces cachees recalculees sur ce seul ensemble (une face que masquait
    un detail retire redevient visible)."""
    px = visible_pixels(full, m.atlas.arr) if full is not None else None
    kept = lod_select(m, share, px)
    ids = {id(b) for b in kept}
    saved_boxes, saved = m.boxes, {}
    saved_culled = {id(b): b.culled for b in saved_boxes}

    def walk(bone):
        saved[id(bone)] = bone.boxes
        bone.boxes = [b for b in bone.boxes if id(b) in ids]
        for ch in bone.children:
            walk(ch)

    def back(bone):
        bone.boxes = saved[id(bone)]
        for ch in bone.children:
            back(ch)
    walk(m.root)
    m.boxes = [b for b in saved_boxes if id(b) in ids]
    rims = []
    for b in m.boxes:
        if "_jante_" in b.name and b.frame is not None and px is not None:
            rims.append((b, b.hi.copy(), dict(b.faces)))
            b.hi = b.hi.copy()
            b.hi[1] += LOD_RIM
            for k in ("+x", "-x"):
                if b.faces[k] is not None:
                    b.faces[k] = ("jante_lod", "stretch")
            if b.faces["+y"] is not None:
                b.faces["+y"] = ("bande_roul", "stretch")
    try:
        m._cull()
        model = m.to_json(png)
    finally:
        for b, hi, fc in rims:
            b.hi, b.faces = hi, fc
        m.boxes = saved_boxes
        back(m.root)
        for b in saved_boxes:
            b.culled = saved_culled[id(b)]
    model["name"] = m.name + "_lod"
    return model


def hidden_faces(model):
    """Faces cachees retirees d'un modele exporte (cles absentes de faces)."""
    return sum(6 - len(e["faces"]) for e in model["elements"])


def finish(m, desc, pivots=None, required=(), write=True, label="", verbose=False, fix=True, preview=True):
    """resolve + trous + export (.bbmodel x2, atlas, icone) + descripteur desc + audit + grande planche (avec un
    apercu des pieces rapportees du descripteur, jamais exporte ; modele d'apercu sauve dans OUT pour la planche
    d'ensemble). desc peut etre une fonction du modele exporte (les cotes du descripteur sont alors celles du
    modele final)."""
    m.resolve_all(verbose=verbose)
    if fix:
        fix_holes(m)
        jiggle_holes(m, passes=10)
        m.resolve_all(verbose=verbose)
    A = m.atlas
    png = A.save(write)
    model = m.to_json(png)
    lod = lod_json(m, png, full=model)
    print("  LOD %s: %d elements sur %d (%.1f %%) ; faces cachees retirees : complet %d, LOD %d" % (
        m.name, len(lod["elements"]), len(model["elements"]), 100.0 * len(lod["elements"]) / len(model["elements"]),
        hidden_faces(model), hidden_faces(lod)))
    if callable(desc):
        desc = desc(model)
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name),
                  os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
        with open(os.path.join(ASSETS, "models/entity/%s_lod.bbmodel" % m.name), "w") as f:
            json.dump(lod, f, separators=(",", ":"))
        p = os.path.join(ASSETS, "caravanes/%s.json" % m.name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(desc_json(desc))
        icon(model, A.arr, os.path.join(ASSETS, "textures/item/%s.png" % m.name))
    rep = audit(model, A.arr, required=required, verbose=True, pivots=pivots)
    view = model
    atts = desc.get("attachments") or []
    if preview and atts:
        stand_ins(m, atts)
        view = m.to_json(png)
    lab = label or ("audit : %d defaut(s), %d cubes ; %d pieces rapportees (apercu)" % (rep["defects"], rep["cubes"],
                                                                                          len(atts)))
    big_board(view, A.arr, m.name, label=lab)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "%s_apercu.bbmodel" % m.name), "w") as f:
        json.dump(view, f, separators=(",", ":"))
    with open(os.path.join(OUT, "%s_lod.bbmodel" % m.name), "w") as f:
        json.dump(lod, f, separators=(",", ":"))
    return model, rep


def _r(v, k=3):
    if isinstance(v, (list, tuple)):
        return [_r(x, k) for x in v]
    if isinstance(v, dict):
        return {a: _r(b, k) for a, b in v.items()}
    if isinstance(v, float):
        return round(v, k)
    return v


def desc_json(desc):
    """Descripteur lisible : une cle par ligne, listes courtes sur une ligne."""
    d = _r(desc)
    lines = ["{"]
    keys = list(d)
    for i, k in enumerate(keys):
        v = d[k]
        end = "," if i < len(keys) - 1 else ""
        if isinstance(v, list) and v and isinstance(v[0], (dict, list)):
            lines.append('  "%s": [' % k)
            for j, it in enumerate(v):
                lines.append("    %s%s" % (json.dumps(it, ensure_ascii=False), "," if j < len(v) - 1 else ""))
            lines.append("  ]%s" % end)
        elif isinstance(v, dict):
            lines.append('  "%s": {' % k)
            ks = list(v)
            for j, kk in enumerate(ks):
                lines.append('    "%s": %s%s' % (kk, json.dumps(v[kk], ensure_ascii=False), "," if j < len(ks) - 1 else ""))
            lines.append("  }%s" % end)
        else:
            lines.append('  "%s": %s%s' % (k, json.dumps(v, ensure_ascii=False), end))
    lines.append("}")
    return "\n".join(lines) + "\n"


def model_bounds(model):
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    return pts.min(0), pts.max(0)


# ================================================================ tout regenerer
CARAVANES = ("industrielle", "ruines", "corsaire", "archimage", "chasseur_dragons")

if __name__ == "__main__":
    import subprocess
    which = sys.argv[1:] or ["all"]
    ids = CARAVANES if which == ["all"] else which
    for cid in ids:
        subprocess.check_call([sys.executable, os.path.join(HERE, "generate_caravane_%s.py" % cid)])
