"""Bibliotheque du GROUPE O des TENTES DE GUERRE FONCTIONNELLES (1.41.0) : ravitaillement et arsenal, 3 etats.

    bataille_tente_ravitaillement_<etat>, bataille_tente_arsenal_<etat>   (etat : intacte, endommagee, detruite)
    generateurs tools/bataille/generate_bataille_tente_ravitaillement.py et generate_bataille_tente_arsenal_141.py
    (le nom generate_bataille_tente_arsenal.py est deja celui de l'ancienne tente d'arsenal 1.40, qui ne change pas) ;
    tout le groupe : python3 tools/bataille/batlib_o.py all

Copie adaptee de tools/bataille/batlib_i.py (grandes tentes 1.40 : boites, plans, materiaux peints, resolveur,
lumiere cuite, audit, icones ; toits, lambrequins, parois rayees, rideaux, lanternes, lances, boucliers, caisses,
tonneaux) ; boulets (batlib_k.ball) et grandes fleches (batlib_k.bolt / batlib_g) refaits avec l'API de ce module.

ATLAS (1024 x 1024, une seule disposition pour les 8 fichiers) :
    textures/entity/bataille_o_<couleur>.png   6 couleurs fixes (rouge, bleu, vert, beige, noir, blanc)
    textures/entity/bataille_o_faction.png     tissus en NIVEAUX DE GRIS (tout le reste identique aux couleurs)
    textures/entity/bataille_o_masque.png      masque : rouge pur (255,0,0) = couleur PRINCIPALE, vert pur = couleur
                                               SECONDAIRE, bleu pur = GALON / or, jaune pur (255,255,0) = emplacement
                                               de BLASON ; ailleurs (0,0,0,0) = pixel garde tel quel.
    Teinte d'un pixel masque : couleur = gris / 200 x couleur de la faction (200 = ton de base du tissu ; les plis
    clairs montent jusqu'a ~245, les ombres descendent) ; champ "neutral": 200 du bloc "faction" des descripteurs.
    Blason : chaque rectangle jaune ("emblems" = [u0, v0, u1, v1] en pixels de l'atlas, bornes hautes exclues) recoit
    le blason 32 x 32 de la faction reduit a sa taille, pose sur le tissu de la couleur principale (alpha du blason).
    Le masque est calcule par DIFFERENCE : l'atlas gris est repeint avec la palette principale / secondaire / galon
    deplacee tour a tour (memes graines, memes decoupes) ; un texel qui change appartient a ce groupe.

DESCRIPTEURS (39 par type : 3 etats x 13 variantes rouge, bleu, vert, beige, noir, blanc, faction1 ... faction7) :
    bataille/bataille_tente_<type>_<etat>_<variante>.json : model, texture (faction : bataille_o_faction.png), decor,
    extent, colliders, light, group "o", variant, + "stocks" (section B du brief 141 : ammo, box, bones dans l'ordre
    de disparition), "items" (arsenal, intacte / endommagee : pos, rot, scale, category), "npc" (pos, yaw, role),
    "faction" (variantes faction seulement : slot, mask, emblems, neutral).
    items : pos = centre de l'objet (blocs) ; rot = [rx, ry, rz] degres, appliques dans l'ordre Y puis X puis Z a un
    objet dessine comme dans un cadre (a plat dans le plan x-y, face vers +z, rendu FIXED) ; rz tourne l'image dans
    son plan (sens trigonometrique vu de face) : une epee (lame en diagonale vers le haut a droite dans sa texture)
    pointe vers le haut avec rz = 45 ; scale = taille de l'image en blocs (1 = 1 bloc).

OS : wave_<n> (toiles, fanions), sway_<n> (lanternes suspendues) + flicker_<n> (vitres glow), fx_flame_<n>,
stock_boulet_<n> / stock_fleche_<n> (une munition par os, cachee par le jeu quand le stock baisse : leurs boites ne
masquent JAMAIS les faces voisines, cf. Model.box ; le stock vide reste sans trou).

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face.

AUDIT (zero defaut exige) : comme batlib_i (coplanaires, cubes < 1/64, plans a une face, alpha 0/255, faces pleines
sur texels transparents, trous parasites, contrat d'animation) sur les 6 couleurs ET l'atlas de faction ; le masque
est controle a part (meme taille, alpha 0/255, couleurs pures seulement) ; <= 900 cubes par modele.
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
REFDIR = os.path.join(SCRATCH, "ref140")
GROUP = "o"
ATLAS = "bataille_o"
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

# case de la planche siege.png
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


# atlas de faction : tissus en niveaux de gris (gris / 200 x couleur de la faction = tissu teint, cf. en-tete) ;
# PERT = groupe de cles deplace pour le calcul du masque par difference
FAB_KEYS = {"main": ("base", "light", "dark", "dd"), "sec": ("sec", "sec_l", "sec_d", "sec_dd"),
            "trim": ("e", "e_l", "e_d", "eh", "eh_d", "g", "g_l", "g_d")}
_GREY = dict(base=200, light=236, dark=128, dd=72, sec=214, sec_l=242, sec_d=160, sec_dd=104,
             e=220, e_l=248, e_d=150, eh=200, eh_d=120, g=200, g_l=240, g_d=120)
MODE = "couleur"          # "couleur" (6 atlas fixes) ou "faction" (atlas gris et repeints du masque)


def fabric_grey(pert=None):
    """Palette grise de l'atlas de faction ; pert = groupe de cles (main / sec / trim) dont le gris est remplace par
    une teinte reconnaissable (meme luminance a peu pres) : sert au calcul du masque par difference."""
    out = {}
    for k, g in _GREY.items():
        c = (g, g, g)
        if pert and k in FAB_KEYS[pert]:
            c = (min(255, g + 30), g, max(0, g - 40))
        out[k] = c
    return out


def fabric(v):
    """Palette de tissu de la couleur v : base / light / dark / dd = teinte de la faction ; sec* = toile des rayures
    (blanc sale ; BEIGE sur « blanc ») ; e* = embleme (or / creme, or fonce sur « beige » et « blanc ») ; g* = ourlet
    dore (or fonce sur « beige » et « blanc »)."""
    b, l, d, dd = (rgb(c) for c in _FAB[v])
    s = _FAB["beige" if v == "blanc" else "blanc"]
    e = _EMB_D if v in ("beige", "blanc") else _EMB
    gold = ("8a6418", "b08a2a", "5a3e0c") if v in ("beige", "blanc") else ("d8a83a", "f4d070", "8a5c18")
    return dict(base=b, light=l, dark=d, dd=dd, sec=rgb(s[0]), sec_l=rgb(s[1]), sec_d=rgb(s[2]), sec_dd=rgb(s[3]),
                e=rgb(e[0]), e_l=rgb(e[1]), e_d=rgb(e[2]), eh=rgb(e[3]), eh_d=rgb(e[4]),
                g=rgb(gold[0]), g_l=rgb(gold[1]), g_d=rgb(gold[2]))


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
    if MODE == "faction":            # atlas gris : assombrissement MULTIPLICATIF (la teinte de la faction suit)
        return tuple(int(v * lmax / 110.0) for v in c)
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
        return _inner(F["dark"], 40), _inner(F["base"], 50), _inner(F["dd"], 26)
    return _inner(F["sec_d"], 44), _inner(F["sec"], 54), _inner(F["sec_dd"], 30)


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


# (nom: largeur, hauteur, peintre) ; largeur 64 = tuile au monde, sinon image etiree ; cut_* = alpha 0 / 255
CONE_UP = (0.1, 0.07)            # toits coniques : (rapport haut / bas, marge de recouvrement) des fuseaux du haut
CONE_LO = (0.5, 0.05)            # ... et du bas (anneau 1 = moitie du rayon de l'avant-toit)
MATERIALS = {
    "planks": (64, 64, p_planks), "planks_v": (64, 64, p_planks_v), "crate": (64, 64, p_crate),
    "crate_v": (64, 64, p_crate_v), "beam_h": (64, 64, p_beam_h), "beam_v": (64, 64, p_beam_v),
    "bark": (64, 64, p_bark), "stone": (64, 64, p_stone),
    "dirt": (64, 64, p_dirt), "iron": (64, 64, p_iron), "rope_h": (64, 64, p_rope_h),
    "rope_v": (64, 64, p_rope_v), "fabric": (64, 64, p_fabric), "linen": (64, 64, p_linen),
    "gold": (64, 64, p_gold), "brass": (64, 64, p_brass),
    # toits coniques rayes (6 couleurs) : fuseaux du haut / du bas, faction / blanc sale, dessus / doublure
    "cut_cone_up_a": (12, 24, p_cut_cone("a", CONE_UP[0], CONE_UP[1], 8001)),
    "cut_cone_up_b": (12, 24, p_cut_cone("b", CONE_UP[0], CONE_UP[1], 8001)),
    "cut_cone_up_ia": (12, 24, p_cut_cone("ia", CONE_UP[0], CONE_UP[1], 8001)),
    "cut_cone_up_ib": (12, 24, p_cut_cone("ib", CONE_UP[0], CONE_UP[1], 8001)),
    "cut_cone_lo_a": (20, 20, p_cut_cone("a", CONE_LO[0], CONE_LO[1], 8002)),
    "cut_cone_lo_b": (20, 20, p_cut_cone("b", CONE_LO[0], CONE_LO[1], 8002)),
    "cut_cone_lo_ia": (20, 20, p_cut_cone("ia", CONE_LO[0], CONE_LO[1], 8002)),
    "cut_cone_lo_ib": (20, 20, p_cut_cone("ib", CONE_LO[0], CONE_LO[1], 8002)),
    # lambrequins festonnes (droits / affaisses / a ourlet dore), parois rayees, rideaux, toile de l'arsenal
    "cut_val_a": (20, 10, p_cut_val("a", seed=7001)), "cut_val_b": (20, 10, p_cut_val("b", seed=7001)),
    "cut_vals_a": (32, 14, p_cut_val("a", sag=4, seed=7002)), "cut_vals_b": (32, 14, p_cut_val("b", sag=4, seed=7002)),
    "cut_val_ga": (20, 11, p_cut_val("a", gold=True, seed=7003)),
    "cut_val_gb": (20, 11, p_cut_val("b", gold=True, seed=7003)),
    "cut_swall": (48, 32, p_cut_swall(False)), "cut_swall_in": (48, 32, p_cut_swall(True)),
    "cut_curtain": (16, 40, p_cut_curtain),
    "cut_wing": (64, 14, p_cut_wing(False)), "cut_wing_in": (64, 14, p_cut_wing(True)),
    "cut_canvas": (48, 28, p_cut_canvas("out")), "cut_canvas_in": (48, 28, p_cut_canvas("in")),
    "cut_wall": (40, 32, p_cut_wall), "cut_wall_out": (40, 32, p_cut_wall_out),
    "cut_banner": (20, 34, p_cut_banner), "cut_banner_off": (20, 30, p_cut_banner_off),
    "cut_pennant": (24, 10, p_cut_pennant), "cut_rug": (24, 16, p_cut_rug), "cut_gcross": (11, 15, p_cut_gcross),
    "cut_nappe": (16, 12, p_cut_nappe),
    # flammes (cut-out, cubes glow_cut_*)
    "cut_flame": (8, 14, p_cut_flame),
    # decoupes neutres
    "cut_patch_grass": (32, 32, p_cut_patch(V["moss"], V["moss_l"], V["moss_d"], [V["moss_h"], V["dirt"]])),
    "cut_patch_dirt": (32, 32, p_cut_patch(V["dirt"], V["dirt_l"], V["dirt_d"], [V["stone"], V["stone_d"]])),
    "cut_patch_stone": (32, 32, p_cut_patch(V["stone"], V["stone_l"], V["stone_d"], [V["mortar"], V["dirt"]])),
    "cut_grass": (16, 12, p_cut_grass),
    # images
    "end": (16, 16, p_end), "block": (16, 16, p_block), "map": (24, 16, p_map), "paper": (8, 10, p_paper),
    "steel": (3, 16, p_steel), "wax": (4, 8, p_wax), "glow_lantern": (10, 14, p_glow_lantern),
    "blade": (8, 16, p_blade), "helm_face": (16, 16, p_helm_face), "helm_side": (16, 16, p_helm_side),
    "shield_face": (16, 22, p_shield_face), "barrel_side": (16, 16, p_barrel_side),
    "barrel_top": (16, 16, p_barrel_top), "crate_side": (16, 16, p_crate_side), "crate_top": (16, 16, p_crate_top),
    "chest_front": (16, 10, p_chest_front), "chest_top": (16, 12, p_chest_top), "chain": (64, 64, p_chain),
    "leather": (16, 16, p_leather), "shaft": (4, 24, p_shaft),
    "steel_s": (8, 8, p_flat("steel", "steel_h", "steel_d")), "iron_s": (8, 8, p_flat("iron", "iron_l", "iron_d")),
}
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 512          # materiaux en y < 320 ; dessous, zones de lumiere cuite des decorations eclairees
# zones de lumiere cuite : (x, y, largeur, hauteur) -- une bande de 1024 x 84 par modele (6 modeles du groupe O)
MODELS = tuple("bataille_tente_%s_%s" % (t, e) for t in ("ravitaillement", "arsenal")
               for e in ("intacte", "endommagee", "detruite"))
ZONES = {n: (0, 512 + 84 * k, 1024, 84) for k, n in enumerate(MODELS)}
ATLASES = VARIANTS + ("faction",)
MASK_RGB = {"main": (255, 0, 0), "sec": (0, 255, 0), "trim": (0, 0, 255), "emblem": (255, 255, 0)}
# emplacements de blason : materiau -> (du, dv, largeur, hauteur) dans son image (rectangle jaune du masque)
EMBLEM_SLOTS = {}


class Atlas:
    """Atlas du groupe (1024 x 1024) : 6 couleurs + atlas gris de faction + masque, de MEME disposition (arr[cle],
    mask). Chaque materiau est peint avec la meme graine partout (seule la palette de tissu F change). save(owner)
    repeint les materiaux et la zone de lumiere cuite de owner et garde les zones des autres modeles telles qu'elles
    sont dans les fichiers ecrits."""

    def __init__(self):
        global F, MODE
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
            raise ValueError("materiaux trop nombreux pour BASE_ROWS")

        def paint_all(pal, mode):
            global F, MODE
            F, MODE = pal, mode
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = V["dirt_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 3900 + i * 41))
            return a
        self.arr = {}
        for v in VARIANTS:
            self.arr[v] = paint_all(fabric(v), "couleur")
        g = paint_all(fabric_grey(), "faction")
        self.arr["faction"] = g
        mask = np.zeros((TEX, TEX, 4), np.uint8)
        best = np.zeros((TEX, TEX), np.int32)
        for grp in ("main", "sec", "trim"):
            a = paint_all(fabric_grey(grp), "faction")
            d = np.abs(a[..., :3].astype(np.int32) - g[..., :3].astype(np.int32)).max(-1)
            sel = (d > 3) & (d > best) & (g[..., 3] > 0)
            mask[sel] = MASK_RGB[grp] + (255,)
            best = np.where(sel, d, best)
        for name, (du, dv, w, h) in EMBLEM_SLOTS.items():
            U, Vv = self.regions[name][:2]
            mask[Vv + dv:Vv + dv + h, U + du:U + du + w] = MASK_RGB["emblem"] + (255,)
        mask[g[..., 3] == 0] = 0
        self.mask = mask
        F, MODE = fabric(REF_VARIANT), "couleur"
        self.base = {v: a.copy() for v, a in self.arr.items()}
        self.mask_base = mask.copy()

    def emblem_rects(self):
        """Rectangles jaunes du masque [u0, v0, u1, v1] (pixels de l'atlas, bornes hautes exclues)."""
        out = []
        for name, (du, dv, w, h) in sorted(EMBLEM_SLOTS.items()):
            U, Vv = self.regions[name][:2]
            out.append([U + du, Vv + dv, U + du + w, Vv + dv + h])
        return out

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy, zw, zh = ZONES[owner]
            for v in ATLASES:
                self.arr[v][zy:zy + zh, zx:zx + zw] = self.base[v][zy:zy + zh, zx:zx + zw]
            self.mask[zy:zy + zh, zx:zx + zw] = self.mask_base[zy:zy + zh, zx:zx + zw]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))

    def save(self, owner=None):
        out = {}
        for v in ATLASES + ("masque",):
            arr = self.mask if v == "masque" else self.arr[v]
            p = self.path(v)
            if owner is not None and os.path.exists(p):
                old = np.array(Image.open(p).convert("RGBA"))
                if old.shape == arr.shape:
                    for other, (zx, zy, zw, zh) in ZONES.items():
                        if other != owner:
                            arr[zy:zy + zh, zx:zx + zw] = old[zy:zy + zh, zx:zx + zw]
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(arr, "RGBA").save(p)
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
            m.box(m.detail, "%s_croix_%s" % (name, nm), c[0] - Ld / 2, c[1] - t / 2, za, c[0] + Ld / 2, c[1] + t / 2, zb,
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
        sw = m.bone("sway_%d" % k, bone, pivot=(x, y, z))
        par = m.bone("detail", sw, pivot=(x, y, z))      # monture de fer : petit detail (la vitre reste visible au loin)
        with m.prop(name):
            m.box(par, "%s_tige" % name, x - P * 0.75, y - chain, z - P * 0.75, x + P * 0.75, y, z + P * 0.75, "iron")
        y = y - chain - (2 * P + 0.27 + 6 * P) * s
    else:
        sw = bone
        par = m.detail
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
    fl = m.bone("flicker_%d" % k, sw, pivot=(x, y1, z))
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
                m.box(m.detail, "%s_cercle_%d_%d" % (name, j, i), x - hx - o, yb + i * P / 4, z - hz - o, x + hx + o,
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


# ================================================================ GROUPE O (1.41.0) : materiaux des tentes fonctionnelles
V.update({k: rgb(c) for k, c in dict(ball="9c9896", ball_l="d2cecb", ball_d="625e5c", jute="b49a68", jute_l="d2bc8a",
                                       jute_d="7a6440", walnut="5a3418", walnut_l="80502a", walnut_d="301a0a",
                                       bone="e6dcc2", bone_l="f8f2e2", bone_d="a89c80").items()})


def p_ball(kind):
    """Faces d'un boulet de pierre (batlib_k.p_ball) : 0 dessous sombre, 1 flanc (degrade), 2 panse, 3 dessus a
    reflet, 4 bout (disque)."""
    def paint(p):
        w, h = p.w, p.h
        rng = p.rng
        b, l, d = V["ball"], V["ball_l"], V["ball_d"]
        for j in range(h):
            for i in range(w):
                t = j / max(1, h - 1)
                u = abs(i + 0.5 - w / 2) / (w / 2)
                rr = math.hypot(i + 0.5 - w * 0.42, j + 0.5 - h * 0.42) / (w / 2)
                if kind == 0:
                    c = mix(b, d, 0.55 + 0.3 * t)
                elif kind == 1:
                    c = mix(l, d, 0.08 + 0.72 * t)
                    c = mix(c, d, 0.4 * max(0.0, u - 0.6) / 0.4)
                elif kind == 2:
                    c = mix(l, d, 0.25 + 0.45 * t)
                    c = mix(c, d, 0.45 * max(0.0, u - 0.55) / 0.45)
                elif kind == 3:
                    c = mix(mix(l, (255, 255, 255), 0.15), b, min(1.0, 0.05 + 0.75 * rr))
                else:
                    c = mix(l, d, min(1.0, 0.1 + 0.5 * rr))
                p.put(i, j, p.jit(c, 5))
        for _ in range(max(2, w * h // 12)):
            i, j = rng.randrange(w), rng.randrange(h)
            p.put(i, j, mix(p.get(i, j), d, 0.5))
        if kind in (1, 3, 4):
            p.put(int(w * 0.3), int(h * 0.25), mix(l, (255, 255, 255), 0.35))
    return paint


def p_feather(p):
    """Empennage de grande fleche (batlib_k.p_feather, sprite decoupe, haut = vers la pointe) : deux barbes creme
    autour du tuyau, deux encoches."""
    p.clear_all(V["bone_d"])
    w, h = p.w, p.h
    mid = w // 2
    full = mid - 1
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
        for s_ in (-1, 1):
            for k in range(ht):
                i = mid + k if s_ > 0 else mid - 1 - k
                if k == 0:
                    c = mix(V["bone_d"], V["wood_d"], 0.4)
                else:
                    c = V["bone_l"] if s_ < 0 else V["bone"]
                    if (k + j) % 3 == 0:
                        c = mix(c, V["bone_d"], 0.35)
                    if k == ht - 1:
                        c = mix(c, V["bone_d"], 0.55)
                p.put(i, j, p.jit(c, 3))


def p_jute(p):
    """Toile de jute des sacs (etiree) : trame croisee, couture verticale, marque peinte."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = V["jute"] if (i + j) % 2 else mix(V["jute"], V["jute_d"], 0.25)
            if j % 3 == 0:
                c = mix(c, V["jute_l"], 0.3)
            if i == w // 2:
                c = mix(c, V["jute_d"], 0.5)
            if j >= h - 2:
                c = mix(c, V["dirt"], 0.35)
            p.put(i, j, p.jit(c, 5))
    for i, j in ((4, 6), (5, 6), (6, 6), (5, 5), (5, 7), (10, 9), (11, 9), (10, 10), (11, 10)):
        if i < w and j < h:
            p.put(i, j, mix(V["jute_d"], V["dirt_d"], 0.5))


def p_jute_top(p):
    """Haut fronce d'un sac (dessus) : plis rayonnants, lien de corde au centre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            a = math.atan2(j + 0.5 - h / 2, i + 0.5 - w / 2)
            c = mix(V["jute"], V["jute_d"], 0.5 + 0.5 * math.sin(a * 5))
            if abs(i + 0.5 - w / 2) < 1.6 and abs(j + 0.5 - h / 2) < 1.6:
                c = V["rope"]
            p.put(i, j, p.jit(c, 4))


def p_walnut(p):
    """Bois de noyer huile (crosses de fusil, arbaletes) : fil en long, reflets, sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            f = math.sin(i * 0.9 + math.sin(j * 0.3) * 1.5) * 0.5 + 0.5
            c = mix(V["walnut_d"], V["walnut_l"], 0.25 + 0.5 * f)
            if j == 1:
                c = mix(c, V["walnut_l"], 0.5)
            p.put(i, j, p.jit(c, 3))


def _tear_holes(p, rng, n, j0, j1, big=2, edge=None):
    """Trous et accrocs (alpha 0) a bords ourles de sombre, plus une ou deux longues dechirures en biais."""
    w, h = p.w, p.h
    edge = edge or V["dirt_d"]
    for _ in range(n):
        ci, cj = rng.randrange(3, w - 3), rng.randrange(j0, max(j0 + 1, j1))
        rx, ry = rng.randint(2, 3 + big), rng.randint(1, 2 + big)
        for j in range(cj - ry - 2, cj + ry + 3):
            for i in range(ci - rx - 2, ci + rx + 3):
                if not (0 <= i < w and 0 <= j < h):
                    continue
                d = ((i - ci) / (rx + 0.5)) ** 2 + ((j - cj) / (ry + 0.5)) ** 2
                d += 0.35 * math.sin(i * 1.7 + j * 2.3)
                if d <= 1.0:
                    p.clear(i, j, edge)
                elif d <= 1.8 and p.alpha(i, j):
                    p.put(i, j, mix(p.get(i, j), edge, 0.55))
    for _ in range(max(1, n // 3)):
        i, j = rng.randrange(4, w - 4), rng.randrange(j0, max(j0 + 1, j1))
        di = rng.choice((-1, 1))
        for t in range(rng.randint(6, 12)):
            for k in (0, 1):
                ii, jj = i + di * (t // 2) + k, j + t
                if 0 <= ii < w and 0 <= jj < h:
                    p.clear(ii, jj, edge)
            for k in (-1, 2):
                ii, jj = i + di * (t // 2) + k, j + t
                if 0 <= ii < w and 0 <= jj < h and p.alpha(ii, jj):
                    p.put(ii, jj, mix(p.get(ii, jj), edge, 0.5))


def p_toile(style, inner=False, torn=0, seed=9101, ragged=0, tri=False):
    """Toile de tente (groupe O), image etiree sur un pan : u = le long du faitage, v = la pente (haut = faitiere).
    style "creme" (ravitaillement) : toile blanc sale a les cousus tous les 16 px, sangle de renfort de la couleur au
    faitage, large bande de la couleur pres de l'ourlet, galon dore ; style "raye" (arsenal) : bandes alternees
    couleur / blanc sale de 8 px, ourlet dore. Plis doux, salissures en bas, pieces rapiecees. inner = vue de dessous
    (dans l'ombre, meme decoupe) ; torn = nombre de trous / dechirures (alpha 0) ; ragged = bas effiloche (px) ;
    tri = decoupe triangulaire (pignon, sommet en haut au milieu)."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        sa = _stripe("ia" if inner else "a")
        sb = _stripe("ib" if inner else "b")
        gold = (_inner(F["g"], 60), _inner(F["g_l"], 70), _inner(F["g_d"], 40)) if inner else (F["g"], F["g_l"], F["g_d"])
        p.clear_all(sa[2])
        bottoms = [h - (rng.randint(0, ragged) if ragged else 0) for _ in range(w)]
        patches = [(rng.randrange(4, w - 10), rng.randrange(4, max(5, h - 14)), rng.randint(5, 8), rng.randint(4, 6))
                   for _ in range(2)]
        for i in range(w):
            for j in range(h):
                if j >= bottoms[i]:
                    continue
                if tri is True:
                    v = (j + 0.5) / h
                    if abs(i + 0.5 - w / 2) > v * w / 2 + 0.6:
                        continue
                elif tri:                     # fuseau de toit en pavillon (_gore) : (rapport haut / bas, marge)
                    v = (j + 0.5) / h
                    ra, mg = tri
                    if abs(i + 0.5 - w / 2) > (ra + (1 - ra) * v) * (1 - 2 * mg) * w / 2 + mg * w + 0.01:
                        continue
                f = math.sin(i * 0.42 + 0.8 * math.sin(j * 0.21)) * 0.5 + 0.5
                if style == "raye":
                    base, light, dark = sa if (i // 8) % 2 == 0 else sb
                else:
                    base, light, dark = sb
                c = mix(base, light, 0.38 * f)
                if f < 0.14:
                    c = mix(base, dark, 0.32)
                if style == "raye" and i % 8 == 0:
                    c = mix(c, dark, 0.4)                       # couture entre bandes
                if style == "creme":
                    if i % 16 == 0:
                        c = mix(c, dark, 0.42)                  # couture des les
                    elif i % 16 == 1:
                        c = mix(c, light, 0.25)
                    if j < 3 and not tri:
                        c = mix(sa[0], sa[1], 0.3 * f) if j else sa[2]       # sangle de renfort du faitage
                    if h - 8 <= j < h - 4:
                        c = mix(sa[0], sa[1], 0.32 * f)       # bande de la couleur
                        if i % 16 == 0:
                            c = mix(c, sa[2], 0.4)
                    if j == h - 9:
                        c = gold[0] if (i % 4) else gold[1]   # galon dore
                if style == "raye" and j in (h - 4, h - 3):
                    c = gold[0] if (i + j) % 3 else gold[2]
                if j >= h - 2:
                    c = mix(c, dark, 0.45)                      # ourlet
                for (pi, pj, pw, ph) in patches:
                    if pi <= i < pi + pw and pj <= j < pj + ph:
                        c = mix(c, light if not inner else dark, 0.18)
                        if i in (pi, pi + pw - 1) or j in (pj, pj + ph - 1):
                            c = mix(c, dark, 0.4)               # piece rapiecee, point de couture
                if j > h * 0.75:
                    c = mix(c, V["dirt"], 0.12 + 0.25 * (j / h - 0.75))
                p.put(i, j, p.jit(c, 3))
        for _ in range(int(w * h / 70)):
            i, j = rng.randrange(w), rng.randrange(h)
            if p.alpha(i, j):
                p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.3), 4))
        if torn:
            _tear_holes(p, random.Random(seed + 17), torn, 3, h - 6, big=2, edge=sa[2])
    return paint


def p_etendard(p):
    """Etendard (banniere de tente) : champ de la couleur principale, bordures laterales blanc sale (secondaire),
    ourlet et galon dores en haut, bas en queue d'aronde ; EMPLACEMENT DE BLASON 16 x 16 (EMBLEM_SLOTS) : sur les
    6 couleurs, epees croisees generiques ; sur l'atlas de faction, tissu nu (le jeu y pose le blason)."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    for j in range(h):
        notch = max(0, j - (h - 8))
        for i in range(w):
            if j >= h - 8 and abs(i + 0.5 - w / 2) < notch * 1.4:
                continue
            f = math.sin(i * 0.7 + j * 0.05) * 0.5 + 0.5
            c = mix(F["base"], F["light"], 0.35 * f)
            if i < 2 or i >= w - 2:
                c = mix(F["sec"], F["sec_l"], 0.3 * f) if 0 < i < w - 1 else F["sec_d"]
            if j < 2:
                c = F["g_d"] if j == 0 else F["g"]
            elif j == 2:
                c = F["g_l"] if i % 2 else F["g"]
            if j >= h - 1 - (notch > 0):
                c = mix(c, F["dark"], 0.4)
            p.put(i, j, p.jit(c, 3))
    if MODE != "faction":
        sub = Painter(p.a, p.u0 + 2, p.v0 + 4, 20, 20, 9301)
        _swords_clean(sub, 4, 2)


def p_tableau(p):
    """Planche de l'intendant (tableau des stocks) : bois sombre, colonnes de traits a la craie."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["wood_d"], V["wood"], 0.4 + 0.2 * math.sin(j * 0.8))
            if i in (0, w - 1) or j in (0, h - 1):
                c = V["wood_dd"]
            p.put(i, j, p.jit(c, 3))
    rng = random.Random(9401)
    for col in range(2, w - 2, 4):
        for j in range(2, h - 2, 2):
            if rng.random() < 0.7:
                p.put(col, j, V["linen_l"])
                p.put(col + 1, j, V["linen"])


MATERIALS.update({
    "ball_0": (8, 8, p_ball(0)), "ball_1": (8, 10, p_ball(1)), "ball_2": (8, 6, p_ball(2)),
    "ball_3": (8, 8, p_ball(3)), "ball_4": (8, 8, p_ball(4)),
    "cut_plume": (14, 20, p_feather), "jute": (16, 16, p_jute), "jute_top": (8, 8, p_jute_top),
    "walnut": (16, 16, p_walnut), "tableau": (16, 12, p_tableau),
    # sol battu des tentes : terre opaque en tuile (decor au sol comme les plaques cut_patch_*, hors controle des jours)
    "cut_sol": (64, 64, p_dirt),
    # ravitaillement : toile creme (versants, parois, pignons), intacte / trouee, dessus / dessous
    "cut_rt_out": (96, 40, p_toile("creme", seed=9101)), "cut_rt_in": (96, 40, p_toile("creme", True, seed=9101)),
    "cut_rt_tout": (96, 40, p_toile("creme", torn=7, seed=9101)),
    "cut_rt_tin": (96, 40, p_toile("creme", True, torn=7, seed=9101)),
    "cut_rw_out": (64, 40, p_toile("creme", seed=9111, ragged=2)),
    "cut_rw_in": (64, 40, p_toile("creme", True, seed=9111, ragged=2)),
    "cut_rw_tout": (64, 40, p_toile("creme", torn=6, seed=9111, ragged=3)),
    "cut_rw_tin": (64, 40, p_toile("creme", True, torn=6, seed=9111, ragged=3)),
    "cut_rp_out": (64, 24, p_toile("creme", seed=9121, tri=True)),
    "cut_rp_in": (64, 24, p_toile("creme", True, seed=9121, tri=True)),
    "cut_rp_tout": (64, 24, p_toile("creme", torn=3, seed=9121, tri=True)),
    "cut_rp_tin": (64, 24, p_toile("creme", True, torn=3, seed=9121, tri=True)),
    # arsenal : toile rayee (toit en pavillon, parois, auvent)
    "cut_at_out": (64, 40, p_toile("raye", seed=9201)), "cut_at_in": (64, 40, p_toile("raye", True, seed=9201)),
    "cut_at_tout": (64, 40, p_toile("raye", torn=6, seed=9201)),
    "cut_at_tin": (64, 40, p_toile("raye", True, torn=6, seed=9201)),
    "cut_aw_out": (64, 40, p_toile("raye", seed=9211, ragged=2)),
    "cut_aw_in": (64, 40, p_toile("raye", True, seed=9211, ragged=2)),
    "cut_aw_tout": (64, 40, p_toile("raye", torn=6, seed=9211, ragged=3)),
    "cut_aw_tin": (64, 40, p_toile("raye", True, torn=6, seed=9211, ragged=3)),
    "cut_ap_out": (64, 40, p_toile("raye", seed=9221, tri=True)),
    "cut_ap_in": (64, 40, p_toile("raye", True, seed=9221, tri=True)),
    "cut_ap_tout": (64, 40, p_toile("raye", torn=4, seed=9221, tri=True)),
    "cut_ap_tin": (64, 40, p_toile("raye", True, torn=4, seed=9221, tri=True)),
    "cut_etendard": (24, 40, p_etendard),
    # arsenal : fuseaux du toit en pavillon (triangle du haut, trapeze du bas), cf. GORE_UP / GORE_LO
    "cut_ah_out": (64, 32, p_toile("raye", seed=9231, tri=(0.0, 0.04))),
    "cut_ah_in": (64, 32, p_toile("raye", True, seed=9231, tri=(0.0, 0.04))),
    "cut_ah_tout": (64, 32, p_toile("raye", torn=4, seed=9231, tri=(0.0, 0.04))),
    "cut_ah_tin": (64, 32, p_toile("raye", True, torn=4, seed=9231, tri=(0.0, 0.04))),
    "cut_al_out": (64, 32, p_toile("raye", seed=9241, tri=(0.5, 0.04))),
    "cut_al_in": (64, 32, p_toile("raye", True, seed=9241, tri=(0.5, 0.04))),
    "cut_al_tout": (64, 32, p_toile("raye", torn=5, seed=9241, tri=(0.5, 0.04))),
    "cut_al_tin": (64, 32, p_toile("raye", True, torn=5, seed=9241, tri=(0.5, 0.04))),
})
GORE_UP, GORE_LO = (0.0, 0.04), (0.5, 0.04)
CUT.update({n for n in MATERIALS if n.startswith("cut_")})
EMBLEM_SLOTS.update({"cut_etendard": (4, 6, 16, 16)})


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



BAKE_PLANES = ("cut_swall_in", "cut_cone_up_ia", "cut_cone_up_ib", "cut_cone_lo_ia", "cut_cone_lo_ib", "cut_canvas_in",
               "cut_wing_in", "cut_patch_dirt", "cut_patch_stone", "cut_nappe", "cut_rug", "cut_wall", "cut_gcross")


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


def _grey_where(col, mk):
    """Atlas de faction : les texels teints (masque non nul) restent GRIS apres la lumiere cuite (luminance)."""
    lum = col @ np.array([0.3, 0.59, 0.11])
    out = col.copy()
    sel = mk[:, 3] > 0
    out[sel] = lum[sel, None]
    return out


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
            mk = A.mask_base[sv, su]
            for v in ATLASES:
                base = A.base[v][sv, su].astype(float)
                col = base[:, :3] * (1 - 0.35 * f) + glowc * (0.7 * f)
                if v == "faction":
                    col = _grey_where(col, mk)
                A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
                A.arr[v][py:py + H, px:px + W, 3] = base[:, 3].reshape(H, W).astype(np.uint8)
            A.mask[py:py + H, px:px + W] = mk.reshape(H, W, 4)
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
        mk = A.mask_base[Vv + tv, U + tu]
        for v in ATLASES:
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 - 0.35 * f) + glowc * (0.7 * f)
            if v == "faction":
                col = _grey_where(col, mk)
            A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            A.arr[v][py:py + H, px:px + W, 3] = 255
        A.mask[py:py + H, px:px + W] = mk.reshape(H, W, 4)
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
    if np.any(hi - lo > 15.0):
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
        spots = hole_spots(model, A.base[REF_VARIANT])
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
    return Image.open(os.path.join(REFDIR, "siege_%02d.png" % REF_NUM[name.replace("_prev", "")])).convert("RGB")


def board(model, name, texs, main_variant=REF_VARIANT, yaw=-20.0, pitch=26.0, label="", zoom=0.62):
    """Case de reference a cote du rendu 3/4 (couleur main_variant), puis les 6 couleurs en 3/4, puis face / profil /
    dos / dessus. Ecrit <scratchpad>/out140/<name>_cmp.png."""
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
           verbose=False, label="", zoom=0.62, icon_zoom=0.62, max_cubes=400, main_variant=REF_VARIANT, jiggle=14):
    """resolve + trous + lumiere cuite + export (.bbmodel x2) + 6 descripteurs + 6 icones + audit des 6 atlas +
    planche."""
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




# ================================================================ GROUPE O : constructeurs des tentes fonctionnelles
BALL_BOXES = ((1.0, 0.64, 0.58), (0.58, 1.0, 0.64), (0.64, 0.58, 1.0), (0.73, 0.74, 0.75))


def ball(m, bone, name, c, r, yaw=0.0):
    """Boulet de pierre (batlib_k.ball) : trois dalles croisees et un noyau a coins abattus (disque en marches dans
    chaque vue), faces ombrees comme une sphere ; yaw = rotation propre autour de la verticale."""
    x, y, z = c
    out = []
    fr = Frame((x, y, z), rot(y=yaw)) if abs(yaw) > 1e-6 else None
    with m.prop(name):
        for k, (hx, hy, hz) in enumerate(BALL_BOXES):
            if k == 0:
                faces = {"+x": "ball_4", "-x": "ball_4", "+z": "ball_2", "-z": "ball_2"}
            elif k == 1:
                faces = {"+x": "ball_1", "-x": "ball_1", "+z": "ball_1", "-z": "ball_1"}
            elif k == 2:
                faces = {"+x": "ball_2", "-x": "ball_2", "+z": "ball_4", "-z": "ball_4"}
            else:
                faces = {"all": "ball_1"}
            faces.update({"+y": "ball_3", "-y": "ball_0"})
            s_ = (2 * hx * r, 2 * hy * r, 2 * hz * r)
            out.append(m.box(bone, "%s_%d" % (name, k), x - s_[0] / 2, y - s_[1] / 2, z - s_[2] / 2, x + s_[0] / 2,
                             y + s_[1] / 2, z + s_[2] / 2, faces, frame=fr, ground=False))
    return out


def bolt(m, bone, name, a, b, th=0.075, head=0.36, fl=0.36, fw=0.2, roll=0.0):
    """Grande fleche de baliste (batlib_k.bolt / batlib_g) du talon a a la pointe b : hampe de bois clair, ligature
    de cuir, douille d'acier en croix, fer acere en deux PLANS croises (cut_fer_feuille), empennage de deux plans
    croises a encoches (cut_plume) pres du talon. Repere propre (axe = colonne 0)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    u = d / L
    side = np.cross(u, [0, 1.0, 0])
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1.0, 0, 0])
    R = basis(u, np.cross(side, u)) @ _rx(roll)
    c = (a + b) / 2
    fr = Frame(c, R)
    x0 = c[0] - L / 2
    with m.prop(name):
        ys = L - head
        m.box(bone, name, x0 + 0.03, c[1] - th / 2, c[2] - th / 2, x0 + ys - 0.05, c[1] + th / 2, c[2] + th / 2,
              {"all": "shaft", "+x": "end", "-x": "end"}, frame=fr)
        m.box(bone, name + "_ligature", x0 + ys - 0.15, c[1] - th / 2 - 0.02, c[2] - th / 2 - 0.02, x0 + ys - 0.08,
              c[1] + th / 2 + 0.02, c[2] + th / 2 + 0.02, {"all": "ligature", "+x": "end", "-x": "end"}, frame=fr)
        for k, (hy, hz) in enumerate(((0.06, 0.042), (0.042, 0.06))):
            m.box(bone, "%s_douille_%d" % (name, k), x0 + ys - 0.08 + k / 64, c[1] - hy, c[2] - hz, x0 + ys + 0.03 - k / 64,
                  c[1] + hy, c[2] + hz, {"all": "douille", "+x": "steel_s", "-x": "steel_s"}, frame=fr)
        W = head * MATERIALS["cut_fer_feuille"][0] / MATERIALS["cut_fer_feuille"][1]
        cf = np.array([x0 + ys + head / 2, c[1], c[2]])
        for k, ang in enumerate((0.0, 90.0)):
            fk = Frame(cf, _rz(-90.0) @ _ry(22.0 + ang), fr)
            m.box(bone, "%s_fer_%d" % (name, k), cf[0] - W / 2, cf[1] - head / 2 - 0.02, cf[2], cf[0] + W / 2,
                  cf[1] + head / 2, cf[2], "cut_fer_feuille", frame=fk, plane=2)
        cp = np.array([x0 + 0.06 + fl / 2, c[1], c[2]])
        for k, ang in enumerate((45.0, 135.0)):
            fk = Frame(cp, _rz(-90.0) @ _ry(ang), fr)
            m.box(bone, "%s_plume_%d" % (name, k), cp[0] - fw / 2, cp[1] - fl / 2, cp[2], cp[0] + fw / 2, cp[1] + fl / 2,
                  cp[2], "cut_plume", frame=fk, plane=2)
    return fr, L


def sack(m, bone, name, c, w=0.42, h=0.5, d=0.34, yaw=0.0, lying=False):
    """Sac de jute plein : panse (deux boites croisees), epaules, haut fronce noue d'une corde ; lying = couche."""
    x, y, z = c
    R = rot(y=yaw) if not lying else rot(y=yaw) @ rot(z=88.0)
    lift = (w / 2 + 0.085) if lying else 0.0          # sac couche : sa largeur devient sa hauteur (jamais sous le sol)
    fr = Frame((x, y + lift, z), R)
    yy = y + lift
    with m.prop(name):
        m.box(bone, name, x - w / 2, yy if not lying else yy - h / 2, z - d / 2, x + w / 2, (yy + h * 0.72) if not lying
              else yy + h * 0.22, z + d / 2, {"all": "jute", "+y": "jute_top", "-y": "jute"}, frame=fr)
        y1 = yy + h * 0.72 if not lying else yy + h * 0.22
        m.box(bone, name + "_epaule", x - w * 0.36, y1, z - d * 0.36, x + w * 0.36, y1 + h * 0.14, z + d * 0.36,
              {"all": "jute", "+y": "jute_top"}, frame=fr)
        m.box(bone, name + "_col", x - w * 0.12, y1 + h * 0.14, z - w * 0.12, x + w * 0.12, y1 + h * 0.28, z + w * 0.12,
              {"all": "rope_v", "+y": "jute_top"}, frame=fr)
        m.box(bone, name + "_panse", x - w / 2 - P, yy + h * 0.1 if not lying else yy - h * 0.4, z - d / 2 + 0.05,
              x + w / 2 + P, yy + h * 0.55 if not lying else yy + h * 0.05, z + d / 2 - 0.05, "jute", frame=fr)


def rope_coil(m, bone, name, c, r=0.22, h=0.14, layers=2):
    """Rouleau de corde couche : anneaux carres decales (tours de corde), noyau sombre."""
    x, y, z = c
    with m.prop(name):
        for k in range(layers):
            rr = r * (1 - 0.18 * k)
            yy = y + k * h
            t = 0.07
            m.box(bone, "%s_%d_a" % (name, k), x - rr, yy, z - rr, x + rr, yy + h, z - rr + t, "rope_h")
            m.box(bone, "%s_%d_b" % (name, k), x - rr, yy, z + rr - t, x + rr, yy + h, z + rr, "rope_h")
            m.box(bone, "%s_%d_c" % (name, k), x - rr, yy + 0.004, z - rr + t, x - rr + t, yy + h - 0.004, z + rr - t, "rope_v")
            m.box(bone, "%s_%d_d" % (name, k), x + rr - t, yy + 0.004, z - rr + t, x + rr, yy + h - 0.004, z + rr - t, "rope_v")


def wheel(m, bone, name, c, R=0.55, th=0.12, frame_R=None, spokes=6):
    """Roue de rechange (pose de chant ou couchee via frame_R) : jante en segments, moyeu, rais."""
    x, y, z = c
    fr = Frame((x, y, z), frame_R if frame_R is not None else np.eye(3))
    with m.prop(name):
        n = 8
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            seg = 2 * R * math.sin(math.pi / n) + 0.04
            cx, cy = x + (R - 0.05) * math.cos(a), y + (R - 0.05) * math.sin(a)
            fk = Frame((cx, cy, z), _rz(math.degrees(a) + 90.0), fr)
            m.box(bone, "%s_jante_%d" % (name, k), cx - seg / 2, cy - 0.05, z - th / 2 + (k % 2) / 64, cx + seg / 2,
                  cy + 0.05, z + th / 2 - (k % 2) / 64, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fk)
        m.box(bone, name + "_moyeu", x - 0.09, y - 0.09, z - th / 2 - 0.05, x + 0.09, y + 0.09, z + th / 2 + 0.05,
              {"all": "iron_s", "+z": "end", "-z": "end"}, frame=fr)
        for k in range(spokes // 2):
            a = math.degrees(math.pi * k / (spokes // 2))
            fk = Frame((x, y, z), _rz(a), fr)
            m.box(bone, "%s_rai_%d" % (name, k), x - R + 0.1, y - 0.03, z - 0.03 + k / 96, x + R - 0.1, y + 0.03,
                  z + 0.03 - k / 96, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fk)


def shelf(m, bone, name, x0, x1, z0, z1, levels=(0.05, 0.75, 1.45), h=1.95):
    """Etagere de planches : quatre montants, planches a chaque niveau, croix de contreventement au dos."""
    t = 0.08
    for i, (xa, za) in enumerate(((x0, z0), (x1 - t, z0), (x0, z1 - t), (x1 - t, z1 - t))):
        m.beam(bone, "%s_montant_%d" % (name, i), xa, 0.0, za, xa + t, h, za + t)
    for k, yl in enumerate(levels):
        m.box(bone, "%s_planche_%d" % (name, k), x0 + t, yl + 0.06, z0 + 0.01, x1 - t, yl + 0.12, z1 - 0.01,
              {"all": "planks", "+x": "end", "-x": "end"})
    W, H = x1 - x0 - 2 * t, levels[-1] - levels[0]
    c = ((x0 + x1) / 2, (levels[0] + levels[-1]) / 2 + 0.1, z0 + 0.02)
    fr = Frame(c, _rz(math.degrees(math.atan2(H, W))))
    Ld = math.hypot(W, H) - 0.06
    m.box(m.detail, name + "_croix", c[0] - Ld / 2, c[1] - 0.03, z0 - 0.02, c[0] + Ld / 2, c[1] + 0.03, z0 + 0.03,
          {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)


def pole(m, bone, name, a, b, w=0.2, broken=False, rng=None):
    """Poteau equarri de a a b (incline ou couche) : rod() de batlib_i en bois dore ; broken = bout eclate
    (echardes) en b."""
    bx, fr, L = rod(m, bone, name, a, b, w=w, mat="beam_v")
    if broken:
        rng = rng or random.Random(zlib.crc32(name.encode()))
        c = fr.pivot
        for k, (sy, sz) in enumerate(((-1, -1), (1, 1), (-1, 1))):
            hl = rng.uniform(0.08, 0.2)
            m.box(bone, "%s_eclat_%d" % (name, k), c[0] + L / 2 - 0.01, c[1] + sy * w * 0.25 - 0.03, c[2] + sz * w * 0.25 - 0.03,
                  c[0] + L / 2 + hl, c[1] + sy * w * 0.25 + 0.03, c[2] + sz * w * 0.25 + 0.03,
                  {"all": "beam_h", "+x": "end"}, frame=fr)
    return bx, fr, L


# ================================================================ factions (section E du brief 141)
FACTIONS = {1: ("8b1a1a", "e8d9a8", "d4a017", "croix"), 2: ("1d3b6e", "c9ced6", "c0c0c0", "chevron"),
            3: ("2f5d2a", "e0d7b5", "b8860b", "etoile"), 4: ("4a2a5e", "d8c8e0", "d4a017", "tour"),
            5: ("6b4a1e", "e9d8a6", "8b0000", "soleil"), 6: ("0f4c5c", "e6e1cf", "d4a017", "vague"),
            7: ("2b2b2b", "b33a3a", "d4a017", "couronne")}
ALL_VARIANTS = VARIANTS + tuple("faction%d" % n for n in range(1, 8))
NEUTRAL = 200.0


def emblem_img(shape, col):
    """Blason generique provisoire 32 x 32 (forme simple de la couleur du galon, liseré sombre, fond transparent)."""
    S = 32
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    if shape == "croix":
        d.rectangle((13, 4, 18, 27), fill=255)
        d.rectangle((5, 11, 26, 16), fill=255)
    elif shape == "chevron":
        d.polygon([(4, 22), (16, 8), (28, 22), (28, 28), (16, 14), (4, 28)], fill=255)
    elif shape == "etoile":
        pts = []
        for k in range(10):
            r = 13 if k % 2 == 0 else 5.5
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((16 + r * math.cos(a), 16.5 + r * math.sin(a)))
        d.polygon(pts, fill=255)
    elif shape == "tour":
        d.rectangle((9, 11, 22, 28), fill=255)
        for x in (7, 13, 19):
            d.rectangle((x, 5, x + 5, 11), fill=255)
        d.rectangle((14, 20, 17, 28), fill=0)
    elif shape == "soleil":
        d.ellipse((10, 10, 22, 22), fill=255)
        for k in range(8):
            a = k * math.pi / 4
            d.line((16 + 8 * math.cos(a), 16 + 8 * math.sin(a), 16 + 14 * math.cos(a), 16 + 14 * math.sin(a)), fill=255,
                   width=3)
    elif shape == "vague":
        for row in (9, 17):
            for x in range(3, 29):
                y = row + 3.5 * math.sin((x - 3) / 26 * 2 * math.pi * 1.5)
                d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=255)
    elif shape == "couronne":
        d.polygon([(5, 24), (5, 10), (10, 17), (16, 7), (22, 17), (27, 10), (27, 24)], fill=255)
        d.rectangle((5, 24, 27, 28), fill=255)
    a = np.array(im) > 127
    c = np.array(rgb(col), float)
    out = np.zeros((S, S, 4), np.uint8)
    edge = np.zeros_like(a)
    edge[1:] |= a[:-1]
    edge[:-1] |= a[1:]
    edge[:, 1:] |= a[:, :-1]
    edge[:, :-1] |= a[:, 1:]
    edge &= ~a
    yy = np.arange(S)[:, None] / S
    shade_ = np.clip(1.15 - 0.4 * yy, 0, 1.2)
    out[a, :3] = np.clip(c * shade_.repeat(S, 1)[a][:, None], 0, 255).astype(np.uint8)
    out[a, 3] = 255
    out[edge, :3] = (c * 0.3).astype(np.uint8)
    out[edge, 3] = 255
    return out


def faction_texture(A, n, arr=None, mask=None):
    """Texture d'une faction (comme le client) : texels masques = gris / 200 x couleur ; blason reduit dans chaque
    rectangle jaune, pose sur le tissu de la couleur principale."""
    main, sec, trim, shape = FACTIONS[n]
    arr = A.arr["faction"] if arr is None else arr
    mask = A.mask if mask is None else mask
    out = arr.copy()
    grey = arr[..., :3].astype(float)
    for key, col in (("main", main), ("sec", sec), ("trim", trim), ("emblem", main)):
        sel = np.all(mask[..., :3] == MASK_RGB[key], axis=-1) & (mask[..., 3] > 0)
        out[sel, :3] = np.clip(grey[sel] * (np.array(rgb(col), float) / NEUTRAL), 0, 255).astype(np.uint8)
    em = emblem_img(shape, trim)
    for u0, v0, u1, v1 in A.emblem_rects():
        e = np.array(Image.fromarray(em, "RGBA").resize((u1 - u0, v1 - v0), Image.NEAREST))
        sel = e[..., 3] > 0
        sub = out[v0:v1, u0:u1]
        sub[sel, :3] = e[sel, :3]
    return out


def textures(A):
    """{variante: tableau RGBA} pour les 13 variantes (les 7 factions synthetisees comme le client)."""
    t = {v: A.arr[v] for v in VARIANTS}
    for n in range(1, 8):
        t["faction%d" % n] = faction_texture(A, n)
    return t


def check_mask(A):
    """Controle du masque : meme taille que l'atlas, alpha 0 / 255, couleurs pures seulement, rien hors du tissu."""
    m = A.mask
    probs = []
    if m.shape != A.arr["faction"].shape:
        probs.append("taille")
    a = m[..., 3]
    if ((a != 0) & (a != 255)).any():
        probs.append("alpha")
    ok = np.zeros(a.shape, bool) | (a == 0)
    for c in MASK_RGB.values():
        ok |= np.all(m[..., :3] == c, axis=-1) & (a == 255)
    if not ok.all():
        probs.append("couleurs impures: %d" % int((~ok).sum()))
    if ((a > 0) & (A.arr["faction"][..., 3] == 0)).any():
        probs.append("masque hors tissu")
    return probs


# ================================================================ rendu filtre (os caches), coupe, marqueurs
def faces_hide(model, hide=()):
    return [f for f in DA.faces_of(model) if not any(n.startswith(hide) for n in f["chain"])] if hide else \
        DA.faces_of(model)


def render_h(model, tex, W, H, hide=(), extra=(), **cm):
    qs = [(f["corners"], f["uvs"], f["glow"], 0) for f in faces_hide(model, tuple(hide))] + list(extra)
    return DL.render(qs, np.asarray(tex).astype(float), W, H, fov=cm.get("fov", 30), eye=cm["eye"],
                     target=cm["target"], ortho=cm.get("ortho"), bg=cm.get("bg", (26, 24, 30)))


def cam_box(lo, hi, yaw, pitch, fov=26.0, zoom=0.86):
    lo, hi = np.array(lo, float), np.array(hi, float)
    c = (lo + hi) / 2
    r = np.linalg.norm(hi - lo) / 2
    d = r / math.tan(math.radians(fov / 2)) * zoom
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def project(cm, W, H, p):
    eye, target = np.array(cm["eye"], float), np.array(cm["target"], float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1.0, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    d = np.array(p, float) - eye
    x, y, z = d @ right, d @ up, d @ fwd
    if cm.get("ortho"):
        s = H / cm["ortho"] / 1.5
        return W / 2 + x * s, H / 2 - y * s
    f = (H / 2) / math.tan(math.radians(cm["fov"]) / 2)
    return W / 2 + x * f / z, H / 2 - y * f / z


def box_quads(A, lo, hi, mat):
    """Quads d'une boite de marqueur (texture : region mat de l'atlas), pour render_h(extra=...)."""
    U, Vv, w, h = A.regions[mat]
    uv = [(U + 0.5, Vv + 0.5), (U + w - 0.5, Vv + 0.5), (U + w - 0.5, Vv + h - 0.5), (U + 0.5, Vv + h - 0.5)]
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    P_ = lambda a, b, c: np.array([a, b, c], float)  # noqa: E731
    fs = [[P_(x0, y1, z0), P_(x1, y1, z0), P_(x1, y1, z1), P_(x0, y1, z1)],
          [P_(x0, y0, z1), P_(x1, y0, z1), P_(x1, y1, z1), P_(x0, y1, z1)][::-1],
          [P_(x1, y0, z0), P_(x1, y0, z1), P_(x1, y1, z1), P_(x1, y1, z0)][::-1],
          [P_(x0, y0, z0), P_(x0, y1, z0), P_(x0, y1, z1), P_(x0, y0, z1)][::-1],
          [P_(x0, y0, z0), P_(x1, y0, z0), P_(x1, y1, z0), P_(x0, y1, z0)]]
    return [(np.array(f), uv, True, 0) for f in fs]


# ================================================================ marche simulee (joueur 0.6 x 1.8) et hauteur libre
def walk_test(desc, model, probes, name, step=0.125):
    """Grille de 1/8 bloc : solides = colliders du descripteur ; joueur 0.6 x 1.8 (5 x 5 x 15 cases), monte <= 0.5,
    descend librement ; depart = tout le bord de la grille (dehors). Rend (rapport, image) : cases atteignables,
    points sondes (allees, tour des tables, stocks, PNJ) atteints ou non, hauteur libre sous la toile (point le
    plus bas du modele au-dessus de chaque case atteignable sous le toit, lanternes suspendues sway_ exclues)."""
    cols = np.array(desc["colliders"], float).reshape(-1, 6)
    ext = np.array(desc["extent"], float)
    lo = np.floor(np.minimum(ext[:3], cols[:, :3].min(0) if len(cols) else ext[:3]) / step) - 10
    hi = np.ceil(np.maximum(ext[3:], cols[:, 3:].max(0) if len(cols) else ext[3:]) / step) + 10
    lo[1], hi[1] = 0, max(hi[1], 40)
    lo, hi = lo.astype(int), hi.astype(int)
    S = np.zeros(hi - lo, bool)
    for b in cols:
        a = np.maximum(np.floor(b[:3] / step + 1e-6).astype(int) - lo, 0)
        c = np.minimum(np.ceil(b[3:] / step - 1e-6).astype(int) - lo, S.shape)
        if (c > a).all():
            S[a[0]:c[0], a[1]:c[1], a[2]:c[2]] = True
    FT, HD, UP = 5, 15, 4
    X, Y, Z = S.shape
    occ = np.zeros((X - FT + 1, Y, Z - FT + 1), bool)
    for dx in range(FT):
        for dz in range(FT):
            occ |= S[dx:X - FT + 1 + dx, :, dz:Z - FT + 1 + dz]
    clear = np.ones_like(occ)
    for dy in range(HD):
        sh = np.zeros_like(occ)
        sh[:, :Y - dy] = occ[:, dy:]
        clear &= ~sh
    sup = np.zeros_like(occ)
    sup[:, 1:] = occ[:, :-1]
    sup[:, 0] = True
    stand = clear & sup
    from collections import deque
    Xs, Ys, Zs = stand.shape
    seen = np.zeros_like(stand)
    dq = deque()
    for x in range(Xs):
        for z in (0, Zs - 1):
            if stand[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    for z in range(Zs):
        for x in (0, Xs - 1):
            if stand[x, 0, z] and not seen[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    while dq:
        x, y, z = dq.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < Xs and 0 <= nz < Zs):
                continue
            for ny in range(min(Ys - 1, y + UP), -1, -1):
                if ny > y and not clear[x, ny, z]:
                    continue
                if stand[nx, ny, nz] and not seen[nx, ny, nz]:
                    if ny < y and not all(clear[nx, k, nz] for k in range(ny, y + 1)):
                        continue
                    seen[nx, ny, nz] = True
                    dq.append((nx, ny, nz))
                    break
    floor = seen[:, 0, :]                   # pieds au sol atteignables (coin bas-gauche du pied 5 x 5)
    # hauteur libre : points echantillonnes sur les faces du modele (hors lanternes suspendues)
    Hm = np.full((X, Z), np.inf)
    for f in DA.faces_of(model):
        if any(n.startswith(("sway_", "fx_")) for n in f["chain"]):
            continue
        if not (f["el"].startswith("cut_") and "toit" in f["chain"]):
            continue                    # hauteur libre SOUS LA TOILE : seuls les pans du toit (et lambrequins) comptent
        c = f["corners"]
        L1, L2 = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
        nu, nv = max(2, int(L1 / step * 1.5) + 1), max(2, int(L2 / step * 1.5) + 1)
        uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        pts = c[0] + uu.ravel()[:, None] * (c[1] - c[0]) + vv.ravel()[:, None] * (c[3] - c[0])
        pts = pts[pts[:, 1] > 1.9]
        if not len(pts):
            continue
        ix = np.floor(pts[:, 0] / step).astype(int) - lo[0]
        iz = np.floor(pts[:, 2] / step).astype(int) - lo[2]
        ok = (ix >= 0) & (ix < X) & (iz >= 0) & (iz < Z)
        np.minimum.at(Hm, (ix[ok], iz[ok]), pts[ok, 1])
    # case du pied atteignable -> centre du joueur ; hauteur libre = min sur l'empreinte du joueur
    reach = np.zeros((X, Z), bool)
    for dx in range(FT):
        for dz in range(FT):
            reach[dx:dx + Xs, dz:dz + Zs] |= floor
    covered = np.isfinite(Hm)
    inside = reach & covered
    hmin = float(Hm[inside].min()) if inside.any() else float("inf")
    low = inside & (Hm < 2.6)
    rep = {"reach_cells": int(reach.sum()), "inside_cells": int(inside.sum()), "headroom_min": round(hmin, 2),
           "headroom_ok_pct": round(100.0 * (1 - low.sum() / max(1, inside.sum())), 1), "probes": []}
    for nm, (px, pz) in probes:
        ix, iz = int(math.floor(px / step)) - lo[0] - 2, int(math.floor(pz / step)) - lo[2] - 2
        ok_ = bool(seen[max(0, ix - 1):ix + 2, 0:5, max(0, iz - 1):iz + 2].any())     # au sol ou sur un debris <= 0.5
        rep["probes"].append((nm, (px, pz), ok_))
    rep["all_probes"] = all(p[2] for p in rep["probes"])
    # image (dessus) : vert = atteignable, vert clair = sous la toile, orange = sous la toile mais < 2.6, rouge = solide
    sc = 6
    img = np.zeros((Z, X, 3), np.uint8)
    img[:] = (40, 38, 44)
    solid = S[:, 0:15, :].any(axis=1)
    img[reach.T] = (60, 120, 60)
    img[inside.T] = (110, 190, 110)
    img[low.T] = (230, 150, 40)
    img[solid.T] = (190, 50, 50)
    im = Image.fromarray(img).resize((X * sc, Z * sc), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    for k in range(int(lo[0] * step), int(hi[0] * step) + 1):
        xx = (k / step - lo[0]) * sc
        dr.line((xx, 0, xx, Z * sc), fill=(70, 70, 80))
    for k in range(int(lo[2] * step), int(hi[2] * step) + 1):
        zz = (k / step - lo[2]) * sc
        dr.line((0, zz, X * sc, zz), fill=(70, 70, 80))
    for nm, (px, pz), ok_ in rep["probes"]:
        xx, zz = (px / step - lo[0]) * sc, (pz / step - lo[2]) * sc
        dr.ellipse((xx - 5, zz - 5, xx + 5, zz + 5), outline=(255, 255, 255) if ok_ else (255, 0, 255), width=2)
        dr.text((xx + 6, zz - 6), nm, fill=(255, 255, 255) if ok_ else (255, 0, 255))
    hdr = Image.new("RGB", (im.width, 34), (20, 18, 24))
    ImageDraw.Draw(hdr).text((6, 4), "%s  marche : %d/%d points atteints ; hauteur libre min sous la toile %.2f ; "
                                     ">= 2.6 sur %.1f%% des cases couvertes" % (
                                         name, sum(p[2] for p in rep["probes"]), len(rep["probes"]), hmin,
                                         rep["headroom_ok_pct"]), fill=(240, 230, 210))
    ImageDraw.Draw(hdr).text((6, 18), "vert = atteignable a pied depuis dehors, vert clair = sous la toile, orange = sous "
                                      "la toile < 2.6, rouge = collision ; +z (avant) en bas", fill=(200, 200, 200))
    out = Image.new("RGB", (im.width, im.height + 34))
    out.paste(hdr, (0, 0))
    out.paste(im, (0, 34))
    return rep, out


# ================================================================ finition d'un etat (39 descripteurs par type)
def ground_clamp(m):
    """Apres le resolveur (boites grossies / poussees) : toute boite dont un coin passe sous le sol remonte (dans le
    monde) juste au ras du sol (translation dans son repere : R^T (0, dy, 0))."""
    n = 0
    for b in m.boxes:
        y = _wminy(b)
        if y < 0.0:
            dy = 0.001 - y
            d = np.array([0.0, dy, 0.0]) if b.frame is None else b.frame.Rw().T @ np.array([0.0, dy, 0.0])
            b.lo = b.lo + d
            b.hi = b.hi + d
            n += 1
    if n:
        print("  ground_clamp: %d boites remontees" % n)
    return n


def _strip_stock(model):
    """Copie du modele sans les os stock_* (stock vide)."""
    mo = json.loads(json.dumps(model))
    drop = set()

    def strip(g):
        keep = []
        for ch in g["children"]:
            if isinstance(ch, dict):
                if ch["name"].startswith("stock_"):
                    stack = [ch]
                    while stack:
                        q = stack.pop()
                        for cc in q["children"]:
                            if isinstance(cc, dict):
                                stack.append(cc)
                            else:
                                drop.add(cc)
                    continue
                strip(ch)
            keep.append(ch)
        g["children"] = keep
    for g in mo["outliner"]:
        strip(g)
    mo["elements"] = [e for e in mo["elements"] if e["uuid"] not in drop]
    return mo, bool(drop)


def detail_holes(m, passes=12, vmax=0.15, verbose=True):
    """Derniers jours parasites (poches minuscules entre objets ELOIGNES qui se recouvrent en vue orthographique) :
    le plus petit objet qui borde la poche (objet entier s'il est deplacable, sinon la boite ; jamais un os anime,
    une munition, un poteau ou une toile ; volume < vmax bloc^3) passe dans l'os "detail" (cache au-dela de la
    distance de detail, hors controle des jours, comme les petites pieces des autres groupes). Stock plein ET vide."""
    A = m.atlas
    moved = 0
    for it in range(passes):
        model = m.to_json(b"")
        spots = [(model, sp) for sp in hole_spots(model, A.base[REF_VARIANT])]
        mo, has = _strip_stock(model)
        if has:
            spots += [(mo, sp) for sp in hole_spots(mo, A.base[REF_VARIANT])]
        if not spots:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        chosen = set()
        for mod, (view, area, u, vv) in spots:
            d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            near = set()
            for f in DA.faces_of(mod):
                if DA.is_cut(f["el"]) or "detail" in f["chain"]:
                    continue
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.03 <= u <= X.max() + 0.03 and Y.min() - 0.03 <= vv <= Y.max() + 0.03:
                    near.add(f["el"])
            groups = {}
            for nm in near:
                for b in byname.get(nm, ()):
                    ch = [x.name for x in _chain(b.bone)]
                    if any(x.startswith(ANIM + ("stock_", "fx_", "detail")) for x in ch):
                        continue
                    key = b.prop or ("box", id(b))
                    groups.setdefault(key, []).append(b)
            best = None
            for key, bs in groups.items():
                allb = [b for b in m.boxes if b.prop == key] if isinstance(key, str) else bs
                if any(b.name.startswith(("poteau", "mat", "souche", "faitiere", "sabliere", "entrait")) for b in allb):
                    continue
                vol = sum(float(np.prod(np.maximum(b.hi - b.lo, 1e-3))) for b in allb)
                if vol < vmax and (best is None or vol < best[0]):
                    best = (vol, key, allb)
            if best is not None and best[1] not in chosen:
                chosen.add(best[1])
                for b in best[2]:
                    if b in b.bone.boxes:
                        b.bone.boxes.remove(b)
                    b.bone = m.detail
                    m.detail.boxes.append(b)
                    moved += 1
        if verbose:
            print("  detail_holes passe %d: %d jours, %d objets mis dans le detail" % (it + 1, len(spots), len(chosen)))
        if not chosen:
            break
    return moved


def drop_ground_bottoms(m, ymax=0.07):
    """Faces du DESSOUS (normale monde vers le bas) d'objets poses au sol, a moins de ymax : jamais vues (cachees par le
    sol et le sol battu) ; on ne les dessine pas (comme les boites posees au sol du repere monde) -- aucune paire
    coplanaire avec le plan du sol battu."""
    n = 0
    for b in m.boxes:
        if b.plane is not None:
            continue
        for key in KEYS:
            if b.faces[key] is None:
                continue
            k, s_ = fd._axis(key)
            nv = np.zeros(3)
            nv[k] = s_
            if b.frame is not None:
                nv = b.frame.Rw() @ nv
            if nv[1] > -0.9:
                continue
            pts = []
            for i in (0, 1):
                for j in (0, 1):
                    q = np.array(b.lo, float).copy()
                    o = [a for a in range(3) if a != k]
                    q[k] = b.hi[k] if s_ > 0 else b.lo[k]
                    q[o[0]] = (b.lo, b.hi)[i][o[0]]
                    q[o[1]] = (b.lo, b.hi)[j][o[1]]
                    pts.append(b.frame.apply(q) if b.frame is not None else q)
            if max(p_[1] for p_ in pts) <= ymax:
                b.faces[key] = None
                n += 1
    return n


def finish_state(m, typ, state, light=0, required=(), sources=(), stocks=(), items=(), npc=(), write=True,
                 icon_yaw=-25.0, icon_pitch=24.0, icon_zoom=0.62, max_cubes=900, jiggle=3, probes=()):
    """resolve + trous + lumiere cuite + export (.bbmodel x2) + 13 descripteurs + 13 icones + audit (6 couleurs +
    atlas de faction ; stock plein ET vide) + masque + marche simulee. Rend (modele, rapport)."""
    m.resolve_all(verbose=False)
    fix_holes(m, passes=6)
    jiggle_holes(m, passes=jiggle)
    m.resolve_all(verbose=False)
    ground_clamp(m)
    drop_ground_bottoms(m)
    detail_holes(m)
    A = m.atlas
    if sources:
        bake(m, list(sources))
    if m.name in ZONES:                 # zone de lumiere cuite gardee a part (generations en parallele : merge_zones)
        zx, zy, zw, zh = ZONES[m.name]
        os.makedirs(os.path.join(OUT, "zones"), exist_ok=True)
        np.savez(os.path.join(OUT, "zones", m.name + ".npz"), mask=A.mask[zy:zy + zh, zx:zx + zw],
                 **{v: A.arr[v][zy:zy + zh, zx:zx + zw] for v in ATLASES})
    pngs = A.save(m.name if write else None)
    model = m.to_json(pngs[REF_VARIANT])
    if write:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name), os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
    faces = [f for f in DA.faces_of(model) if not any(n.startswith("fx_") for n in f["chain"])]
    pts = np.vstack([f["corners"] for f in faces])
    lo, hi = pts.min(0), pts.max(0)
    pad = 0.05
    ext = [lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    texs = textures(A)
    R3 = lambda v: [round(float(x), 3) for x in v]  # noqa: E731
    base = {"model": "models/entity/%s.bbmodel" % m.name, "decor": None, "extent": R3(ext),
            "colliders": [R3(b) for b in m.colliders], "light": int(max(0, min(15, light))), "group": GROUP}
    extra = {}
    if stocks:
        extra["stocks"] = [{"ammo": s_["ammo"], "box": R3(s_["box"]), "bones": list(s_["bones"])} for s_ in stocks]
    if items:
        extra["items"] = [{"pos": R3(it["pos"]), "rot": R3(it["rot"]), "scale": round(float(it["scale"]), 3),
                           "category": it["category"]} for it in items]
    if npc:
        extra["npc"] = [{"pos": R3(n["pos"]), "yaw": round(float(n["yaw"]), 1), "role": n["role"]} for n in npc]
    if write:
        for v in ALL_VARIANTS:
            data = dict(base)
            fac = v.startswith("faction")
            data["texture"] = "textures/entity/%s_%s.png" % (ATLAS, "faction" if fac else v)
            data["variant"] = v
            data.update(extra)
            if fac:
                data["faction"] = {"slot": int(v[7:]), "mask": "textures/entity/%s_masque.png" % ATLAS,
                                   "emblems": A.emblem_rects(), "neutral": int(NEUTRAL)}
            p = os.path.join(ASSETS, "bataille/%s_%s.json" % (m.name, v))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, texs[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)), icon_yaw, icon_pitch,
                     zoom=icon_zoom)
    print("%s: %d cubes, etendue %s (%.2f x %.2f x %.2f), %d colliders, light %d" % (
        m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
        len(m.colliders), light))
    rep = {"name": m.name, "cubes": len(model["elements"]), "size": (ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2]),
           "ext": ext, "stocks": {s_["ammo"]: len(s_["bones"]) for s_ in stocks}, "items": len(items),
           "npc": len(npc), "per": {}}
    total = 0
    for v in ("rouge", "faction"):
        r = audit(model, A.arr[v], required, verbose=(v == "rouge"), max_cubes=max_cubes)
        rep["per"][v] = r["defects"]
        total += r["defects"]
        if v == "rouge":
            rep.update(anim=r["anim"], fx=r["fx"], contract=r["contract"])
    a0 = A.arr["rouge"][..., 3]
    diff = [v for v in ATLASES + tuple(texs) if not np.array_equal((texs.get(v) if v in texs else A.arr[v])[..., 3], a0)]
    for v in ATLASES + tuple(texs):
        t = texs.get(v) if v in texs else A.arr[v]
        if v not in ("rouge", "faction"):
            n_ = int(((t[..., 3] != 0) & (t[..., 3] != 255)).sum())
            rep["per"][v] = n_ + (1 if v in diff else 0)
            total += rep["per"][v]
    mp = check_mask(A)
    rep["mask"] = mp
    total += len(mp)
    # stock vide : sans les os stock_*, aucun trou parasite
    if stocks:
        mo = json.loads(json.dumps(model))
        drop = set()

        def strip(g):
            keep = []
            for ch in g["children"]:
                if isinstance(ch, dict):
                    if ch["name"].startswith("stock_"):
                        stack = [ch]
                        while stack:
                            q = stack.pop()
                            for cc in q["children"]:
                                if isinstance(cc, dict):
                                    stack.append(cc)
                                else:
                                    drop.add(cc)
                        continue
                    strip(ch)
                keep.append(ch)
            g["children"] = keep
        for g in mo["outliner"]:
            strip(g)
        mo["elements"] = [e for e in mo["elements"] if e["uuid"] not in drop]
        hs = hole_spots(mo, A.arr["rouge"])
        rep["holes_empty"] = len(hs)
        total += len(hs)
        if hs:
            print("  trous du stock VIDE:", hs[:6])
    rep["defects"] = total
    print("  AUDIT %s : rouge=%d faction=%d autres=%s masque=%s stock_vide=%s -> TOTAL %d" % (
        m.name, rep["per"]["rouge"], rep["per"]["faction"],
        {k: v for k, v in rep["per"].items() if k not in ("rouge", "faction") and v}, mp, rep.get("holes_empty"), total))
    # marche simulee
    desc = dict(base)
    wr, wim = walk_test(desc, model, probes, m.name)
    rep["walk"] = wr
    os.makedirs(OUT, exist_ok=True)
    wim.save(os.path.join(OUT, "%s_marche.png" % m.name))
    print("  MARCHE %s : %d/%d points ; hauteur libre min %.2f (>= 2.6 sur %.1f%%) ; echecs %s" % (
        m.name, sum(p[2] for p in wr["probes"]), len(wr["probes"]), wr["headroom_min"], wr["headroom_ok_pct"],
        [p[0] for p in wr["probes"] if not p[2]]))
    return model, rep


# ================================================================ planches du groupe O
ITEM_MAT = {"epee": "steel_s", "lance": "shaft", "arc": "leather", "arbalete": "walnut", "fusil": "brass",
            "bouclier": "gold", "armure_tete": "iron_s", "armure_torse": "linen", "armure_jambes": "jute",
            "armure_pieds": "leather"}


def _label(im, txt):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 14), fill=(18, 16, 20))
    d.text((4, 2), txt, fill=(240, 230, 210))
    return im


def board_type(typ, states, out=None):
    """Planche d'un type : states = [(etat, modele, rapport, stocks, items)] ; vues 3/4 des 3 etats, coupe interieure
    (toit cache), stocks plein / moitie / vide, marqueurs des emplacements items, 13 variantes, marche."""
    A = atlas()
    texs = textures(A)
    W, H = 560, 400
    rows = []
    lo = np.min([np.array(r["ext"][:3]) for _e, _m, r, _s, _i in states], axis=0)
    hi = np.max([np.array(r["ext"][3:]) for _e, _m, r, _s, _i in states], axis=0)
    cm = cam_box(lo, hi, -28, 24, zoom=0.62)
    cm_cut = cam_box(lo, hi, -18, 52, zoom=0.58)
    row = []
    for e, mo, r, st, it in states:
        row.append(_label(render_h(mo, texs["rouge"], W, H, **cm), "%s %s (rouge) : %d cubes, audit %d" % (
            typ, e, r["cubes"], r["defects"])))
    rows.append(row)
    row = []
    for e, mo, r, st, it in states:
        row.append(_label(render_h(mo, texs["faction3"], W, H, hide=("toit",), **cm_cut),
                          "%s %s : coupe (toit cache, faction3)" % (typ, e)))
    rows.append(row)
    # stocks plein / moitie / vide (etat intacte) ; marqueurs items
    e, mo, r, st, it = states[0]
    row = []
    if st:
        bones = [b for s_ in st for b in s_["bones"]]
        half = []
        for s_ in st:
            half += s_["bones"][:len(s_["bones"]) // 2]
        box = np.array([s_["box"] for s_ in st], float)
        slo, shi = box[:, :3].min(0) - 0.4, box[:, 3:].max(0) + 0.4
        cms = cam_box(slo, shi, -22, 30, zoom=0.75)
        for lab, hid in (("plein", ()), ("moitie", tuple(half)), ("vide", tuple(bones))):
            hide = tuple(h_ + "" for h_ in hid)
            fs = [f for f in DA.faces_of(mo) if not any(n in hid for n in f["chain"])]
            qs = [(f["corners"], f["uvs"], f["glow"], 0) for f in fs]
            # le toit cache pour voir les stocks
            qs = [q for q, f in zip(qs, fs) if not any(n.startswith("toit") for n in f["chain"])]
            im = DL.render(qs, np.asarray(texs["rouge"]).astype(float), W, H, eye=cms["eye"], target=cms["target"],
                           fov=cms["fov"], bg=(26, 24, 30))
            row.append(_label(im, "stocks %s : %s" % (lab, ", ".join("%s %d/%d" % (
                s_["ammo"], len([b for b in s_["bones"] if b not in hid]), len(s_["bones"])) for s_ in st))))
            del hide
    if it:
        ex = []
        for k in it:
            p_ = np.array(k["pos"], float)
            s_ = k["scale"] * 0.5
            ex += box_quads(A, p_ - [s_ * 0.5, s_, 0.04], p_ + [s_ * 0.5, s_, 0.04], ITEM_MAT[k["category"]])
        im = render_h(mo, texs["rouge"], W * 2, int(H * 1.5), hide=("toit",), extra=ex, **cm_cut)
        d = ImageDraw.Draw(im)
        for k in it:
            x, y = project(cm_cut, W * 2, int(H * 1.5), k["pos"])
            d.text((x - 10, y - 18), k["category"], fill=(255, 255, 120))
        rows.append([_label(im, "%s %s : %d emplacements items (marqueurs = objets du jeu, couleur par categorie)" % (
            typ, e, len(it)))])
    if row:
        rows.append(row)
    # variantes
    row = []
    Wv, Hv = 300, 220
    for v in ALL_VARIANTS:
        row.append(_label(render_h(mo, texs[v], Wv, Hv, **cm), v))
    rows.append(row[:7])
    rows.append(row[7:])
    Wt = max(sum(im.width + 6 for im in rw) for rw in rows) + 6
    Ht = sum(max(im.height for im in rw) + 6 for rw in rows) + 6
    sh = Image.new("RGB", (Wt, Ht), (14, 12, 16))
    y = 6
    for rw in rows:
        x = 6
        for im in rw:
            sh.paste(im, (x, y))
            x += im.width + 6
        y += max(im.height for im in rw) + 6
    out = out or os.path.join(OUT, "bataille_tente_%s_planche.png" % typ)
    sh.save(out)
    print("planche:", out)
    return out


def icons_sheet(typ):
    ims = []
    for e in ("intacte", "endommagee", "detruite"):
        for v in ALL_VARIANTS:
            p = os.path.join(ASSETS, "textures/item/bataille_tente_%s_%s_%s.png" % (typ, e, v))
            if os.path.exists(p):
                ims.append(Image.open(p).convert("RGBA").resize((64, 64), Image.NEAREST))
    sh = Image.new("RGBA", (13 * 68 + 4, 3 * 68 + 4), (40, 38, 44, 255))
    for k, im in enumerate(ims):
        sh.paste(im, (4 + (k % 13) * 68, 4 + (k // 13) * 68), im)
    out = os.path.join(OUT, "bataille_tente_%s_icones.png" % typ)
    sh.save(out)
    return out


GENERATORS = ("tente_ravitaillement", "tente_arsenal_141")


def merge_zones():
    """Recopie dans les 8 fichiers d'atlas la zone de lumiere cuite de chaque modele (gardee par finish_state)."""
    for v in ATLASES + ("masque",):
        p = os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))
        a = np.array(Image.open(p).convert("RGBA"))
        for n, (zx, zy, zw, zh) in ZONES.items():
            q = os.path.join(OUT, "zones", n + ".npz")
            if os.path.exists(q):
                z = np.load(q)
                a[zy:zy + zh, zx:zx + zw] = z["mask" if v == "masque" else v]
        Image.fromarray(a, "RGBA").save(p)


def reembed():
    """Les 6 modeles partagent l'atlas : chaque .bbmodel (et sa copie blockbench/) recoit l'atlas « rouge » final."""
    with open(os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, REF_VARIANT)), "rb") as f:
        src = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    for n in MODELS:
        for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % n), os.path.join(ROOT, "blockbench/%s.bbmodel" % n)):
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
        for st, rep in mod.main():
            total += rep["defects"]
            res.append((rep["name"], rep["cubes"], rep["defects"]))
    merge_zones()
    reembed()
    for n, c, d in res:
        print("  %-42s %3d cubes  %d defaut(s)" % (n, c, d))
    print("BATAILLE GROUPE O : DEFAUTS TOTAUX = %d" % total)
