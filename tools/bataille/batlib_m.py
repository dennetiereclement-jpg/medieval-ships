"""Bibliotheque du GROUPE M des TENTES DE GUERRE FONCTIONNELLES (1.41.0) : commandement et officier, 3 etats.

    bataille_tente_commandement_<etat>  (generateur tools/bataille/generate_bataille_tente_commandement.py)
    bataille_tente_officier_<etat>      (generateur tools/bataille/generate_bataille_tente_officier_141.py : le nom
                                         generate_bataille_tente_officier.py est deja pris par la tente decorative 1.40)
    etat = intacte | endommagee | detruite ; tout le groupe : python3 tools/bataille/batlib_m.py all

Copie adaptee de tools/bataille/batlib_i.py (grandes tentes 1.40 : boites, plans, materiaux peints, resolveur, toits
coniques, lambrequins festonnes, parois rayees, lumiere cuite, audit, icones). Ce qui change :

ATLAS 1024 x 1024 (materiaux en haut, BASE_ROWS = 512 ; zones de lumiere cuite des 6 modeles en bas) en HUIT
versions de MEME disposition (memes decoupes alpha) :
  - bataille_m_<couleur>.png (rouge, bleu, vert, beige, noir, blanc) : tissus de la couleur, embleme GENERIQUE (epees
    croisees or / creme) dans les emplacements de blason ;
  - bataille_m_faction.png : les memes tissus en NIVEAUX DE GRIS (gris de reference 215 = la couleur exacte ; clair
    jusqu'a 250, ombres 140, plis profonds 80 ; bois, fer, cordes, papier gardent leurs couleurs) ;
  - bataille_m_masque.png (meme taille) : ROUGE pur = couleur principale, VERT pur = secondaire, BLEU pur = galon /
    or, JAUNE pur = emplacement de blason (bannieres, nappe de la table de strategie), NOIR = texel non teinte.
Formule de teinte (celle des apercus et des icones de faction, a reproduire cote client) :
    texel = clamp(couleur * gris / 215) pour rouge / vert / bleu ; jaune : le blason 32x32 de la faction est etire
    dans le rectangle de l'emplacement (descripteur "faction"."emblems" = [u0, v0, u1, v1] en pixels d'atlas), ses
    pixels opaques (multiplies par gris / 215) remplacent le texel, ses pixels transparents laissent voir la couleur
    principale (couleur * gris / 215).
Le masque est DEDUIT par perturbation : l'atlas est repeint avec la palette grise dont seules les cles de la couleur
principale (puis secondaire, puis galon) sont teintees ; tout texel qui change en depend. Les zones de lumiere cuite
heritent du masque de leur texel source.

DESCRIPTEURS (39 par type : 3 etats x 13 variantes rouge, bleu, vert, beige, noir, blanc, faction1..faction7) :
champs habituels (model, texture, decor, extent -- la MEME emprise pour les 3 etats d'un type --, colliders, light,
group "m", variant) + "seats" [{pos, yaw}] (pos = centre du dessus de l'assise, yaw Minecraft : 0 = +z, 90 = -x,
180 = -z, 270 = +x = direction du regard), "beds" [{pos, yaw}] (pos = centre du dessus du matelas, yaw = direction
pied -> tete), "npc" [{pos, yaw, role}] (pos au sol, yaw = regard), et pour les variantes faction
"faction": {"mask": "textures/entity/bataille_m_masque.png", "emblems": [[u0, v0, u1, v1], ...]}.

REPERE (contrat) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (entree), +x =
droite vue de face.

AUDIT (zero defaut exige, sur les SEPT atlas teintables : 6 couleurs + faction) : comme batlib_i ; + masque a couleurs
pures, memes couches alpha ; <= 900 cubes pour l'etat intacte. MARCHE : walk_check() voxelise les colliders (1/8 de
bloc, joueur 0,6 x 1,8), part de l'exterieur et verifie qu'on atteint chaque siege, lit, point PNJ et le tour de la
table ; headroom() mesure la hauteur libre sous la toile au-dessus des cases atteignables de l'interieur.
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
GROUP = "m"
ATLAS = "bataille_m"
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


def fabric(v):
    """Palette de tissu de la couleur v : base / light / dark / dd = couleur principale ; sec* = secondaire (blanc
    sale ; BEIGE sur « blanc ») ; e* = embleme generique (or / creme, or fonce sur « beige » et « blanc ») ; g* = galon
    dore (or fonce sur « beige » et « blanc »). v = "faction" : tout en NIVEAUX DE GRIS (gris de reference GREY_REF =
    la couleur exacte), drapeau faction (pas d'embleme peint : l'emplacement reste du tissu principal). v = "_pm" /
    "_ps" / "_pg" : la palette grise dont seules les cles principale / secondaire / galon sont teintees (deduction du
    masque)."""
    if v == "faction" or v.startswith("_p"):
        g4 = tuple((x, x, x) for x in GREY_KEYS)

        def tinted(t):
            return tuple((c[0], int(c[1] * 0.82), int(c[2] * 0.64)) for c in t)
        m4 = tinted(g4) if v == "_pm" else g4
        s4 = tinted(g4) if v == "_ps" else g4
        o4 = tinted(g4) if v == "_pg" else g4
        return dict(base=m4[0], light=m4[1], dark=m4[2], dd=m4[3], sec=s4[0], sec_l=s4[1], sec_d=s4[2], sec_dd=s4[3],
                    e=m4[0], e_l=m4[1], e_d=m4[2], eh=m4[0], eh_d=m4[2], g=o4[0], g_l=o4[1], g_d=o4[2], faction=True)
    b, l, d, dd = (rgb(c) for c in _FAB[v])
    s = _FAB["beige" if v == "blanc" else "blanc"]
    e = _EMB_D if v in ("beige", "blanc") else _EMB
    gold = ("8a6418", "b08a2a", "5a3e0c") if v in ("beige", "blanc") else ("d8a83a", "f4d070", "8a5c18")
    return dict(base=b, light=l, dark=d, dd=dd, sec=rgb(s[0]), sec_l=rgb(s[1]), sec_d=rgb(s[2]), sec_dd=rgb(s[3]),
                e=rgb(e[0]), e_l=rgb(e[1]), e_d=rgb(e[2]), eh=rgb(e[3]), eh_d=rgb(e[4]),
                g=rgb(gold[0]), g_l=rgb(gold[1]), g_d=rgb(gold[2]), faction=False)


# niveaux de gris de l'atlas faction : base (= couleur exacte), clair, sombre, tres sombre
GREY_REF = 215
GREY_KEYS = (215, 250, 140, 80)
FACTIONS = tuple("faction%d" % k for k in range(1, 8))
ALL_VARIANTS = VARIANTS + FACTIONS
# section E du brief 141 : principale / secondaire / galon ; blason generique (apercus et icones seulement : les vrais
# blasons textures/faction/faction<n>.png sont fournis par le mod / le pack de ressources de l'utilisateur)
FACTION_PAL = {
    "faction1": ("8b1a1a", "e8d9a8", "d4a017", "croix"), "faction2": ("1d3b6e", "c9ced6", "c0c0c0", "chevron"),
    "faction3": ("2f5d2a", "e0d7b5", "b8860b", "etoile"), "faction4": ("4a2a5e", "d8c8e0", "d4a017", "tour"),
    "faction5": ("6b4a1e", "e9d8a6", "8b0000", "soleil"), "faction6": ("0f4c5c", "e6e1cf", "d4a017", "vague"),
    "faction7": ("2b2b2b", "b33a3a", "d4a017", "couronne"),
}
PAINT = VARIANTS + ("faction", "_pm", "_ps", "_pg")      # atlas peints (les 3 derniers : deduction du masque)
TINTED = VARIANTS + ("faction",)                          # atlas ecrits et audites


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


# ---------------------------------------------------------------- GROUPE M : geometrie partagee (peintres + generateurs)
# Tente de commandement : marquise rectangulaire a NEF SURELEVEE (faitiere haute) et BAS-COTES (appentis plus bas devant
# et derriere) ; pignons verticaux au profil de basilique (x = +-XW).
CMD = dict(XW=5.0, ZD=4.25, ZN=2.0, YE=3.05, YB=3.78, YN=4.12, YR=5.3)


def gable_profile():
    """Profil du pignon de la tente de commandement : [(z, y)] de l'avant-toit gauche a l'avant-toit droit."""
    c = CMD
    return [(-c["ZD"], c["YE"]), (-c["ZN"], c["YB"]), (-c["ZN"], c["YN"]), (0.0, c["YR"]), (c["ZN"], c["YN"]),
            (c["ZN"], c["YB"]), (c["ZD"], c["YE"])]


# ---------------------------------------------------------------- GROUPE M : peintres
def _holes(p, rng, n, rmin=1, rmax=3, char=True, avoid=None, y0=0):
    """Trous de toile (alpha 0) aux bords carbonises / effiloches ; avoid = (u0, v0, u1, v1) a epargner."""
    w, h = p.w, p.h
    for _ in range(n):
        for _try in range(12):
            ci, cj = rng.randrange(2, max(3, w - 2)), rng.randrange(max(2, y0), max(3, h - 3))
            rx, ry = rng.uniform(rmin, rmax), rng.uniform(rmin, rmax) * rng.uniform(0.6, 1.1)
            if avoid is None or not (avoid[0] - rx - 2 <= ci <= avoid[2] + rx + 2 and avoid[1] - ry - 2 <= cj <= avoid[3] + ry + 2):
                break
        for j in range(int(cj - ry - 3), int(cj + ry + 4)):
            for i in range(int(ci - rx - 3), int(ci + rx + 4)):
                d = ((i - ci) / (rx + 0.3)) ** 2 + ((j - cj) / (ry + 0.3)) ** 2
                d += rng.uniform(-0.25, 0.25)
                if d <= 1.0:
                    p.clear(i, j)
                elif d <= 2.2 and p.alpha(i, j):
                    c = (34, 22, 14) if char and d <= 1.6 else mix(p.get(i, j), (40, 26, 16), 0.5)
                    p.put(i, j, p.jit(c, 4))


def _tears(p, rng, n, depth=(4, 9), avoid=None):
    """Dechirures en V depuis le bas (alpha 0), bords sombres."""
    w, h = p.w, p.h
    for _ in range(n):
        ci = rng.randrange(3, w - 3)
        if avoid is not None and avoid[0] - 3 <= ci <= avoid[2] + 3:
            continue
        dpt, half = rng.randint(*depth), rng.uniform(1.0, 2.5)
        for j in range(h - dpt, h):
            t = (j - (h - dpt)) / max(1, dpt)
            for i in range(int(ci - half * t - 2), int(ci + half * t + 3)):
                if abs(i - ci) <= half * t + rng.uniform(-0.4, 0.4):
                    p.clear(i, j)
                elif abs(i - ci) <= half * t + 1.5 and p.alpha(i, j):
                    p.put(i, j, mix(p.get(i, j), (30, 20, 12), 0.45))


def _emblem(p, x0, y0):
    """Emplacement de blason EMBLEM x EMBLEM (enregistre dans EMBLEM_SLOTS, en pixels d'atlas) : sur les 6 couleurs, le
    blason GENERIQUE (epees croisees or / creme, contour sombre) ; sur l'atlas faction, le tissu principal reste (le
    client y dessine le blason de la faction)."""
    EMBLEM_SLOTS.append((p.u0 + x0, p.v0 + y0, p.u0 + x0 + EMBLEM, p.v0 + y0 + EMBLEM))
    if F.get("faction"):
        return
    edge = mix(F["dd"], (8, 5, 3), 0.55)
    grip = mix(F["eh_d"], (40, 24, 12), 0.6)
    S = EMBLEM

    def sword(mirror):
        px = {}

        def put(i, j, c):
            if mirror:
                i = S - 1 - i
            px[(x0 + i, y0 + j)] = c
        for t in range(10):
            c, j = 2 + t, 1 + t
            if t == 0:
                put(c, j, F["e_l"])
                continue
            put(c - 1, j, F["e_l"])
            put(c, j, F["e"])
            put(c + 1, j, F["e_d"])
        gc, gj = 12, 11
        for k in range(-1, 2):
            put(gc + k, gj - k, F["eh"])
            put(gc + k + 1, gj - k, F["eh_d"])
        put(13, 12, grip)
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            put(13 + di, 13 + dj, F["eh"] if (di, dj) == (0, 0) else F["eh_d"])
        return px
    for mirror in (False, True):
        px = sword(mirror)
        for (i, j) in list(px):
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (i + di, j + dj)
                if q not in px and p.alpha(*q) and x0 <= q[0] < x0 + S and y0 <= q[1] < y0 + S:
                    p.put(q[0], q[1], edge)
        for (i, j), c in px.items():
            if p.alpha(i, j):
                p.put(i, j, p.jit(c, 3))


def p_cut_roof(kind, dmg=False, seed=9101, bw=8):
    """Pan de toit de la marquise (v = la pente : haut = faitiere, bas = avant-toit) : larges bandes alternees
    principale / secondaire le long de la pente, coutures sombres, bandes de renfort, ourlet dore pres du bas, plis
    d'affaissement, salissures ; kind "out" / "in" (dessous dans l'ombre, meme decoupe) ; dmg = trous carbonises et
    dechirures (alpha 0)."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        for i in range(w):
            band = (i // bw) % 2
            k = ("a" if band == 0 else "b") if kind == "out" else ("ia" if band == 0 else "ib")
            base, light, dark = _stripe(k)
            for j in range(h):
                f = math.sin(j * 0.55 + 0.3 * math.sin(i * 0.4)) * 0.5 + 0.5
                c = mix(base, light, 0.35 * f)
                if i % bw == 0:
                    c = mix(c, dark, 0.5)                   # couture entre les bandes
                elif i % bw == bw // 2 and j % 3 == 0:
                    c = mix(c, dark, 0.15)                  # point de piqure
                if j in (0, 1):
                    c = mix(c, dark, 0.3)                   # renfort de faitiere
                if kind == "out" and h - 5 <= j < h - 2:
                    gk = ("g_l", "g", "g_d")[j - (h - 5)]
                    c = F[gk]                                # ourlet dore
                elif kind == "in" and h - 5 <= j < h - 2:
                    c = mix(c, dark, 0.35)
                if j >= h - 2:
                    c = mix(base, dark, 0.5)
                if j > h * 0.7 and kind == "out":
                    c = mix(c, V["dirt"], 0.12 * (j - h * 0.7) / (h * 0.3))
                p.put(i, j, p.jit(c, 3))
        for _ in range(int(w * h / 55)):
            i, j = rng.randrange(w), rng.randrange(h - 5)
            p.put(i, j, p.jit(mix(p.get(i, j), V["dirt"], 0.25), 4))
        if dmg:
            _holes(p, rng, 5, 1.5, 4.0, y0=3)
            _tears(p, rng, 3, (5, 12))
    return paint


def p_cut_swall_m(inner, dmg=False, seed=9151, bw=8):
    """Paroi verticale rayee (bandes principale / secondaire) a ourlet bas renforce ; inner = vue du dedans ; dmg =
    trous et dechirures en plus."""
    base_paint = p_cut_swall(inner, seed=seed, bw=bw)

    def paint(p):
        base_paint(p)
        if dmg:
            rng = random.Random(seed + 7)
            _holes(p, rng, 5, 1.5, 4.5, y0=2)
            _tears(p, rng, 3, (6, 16))
    return paint


def p_cut_gable(kind, dmg=False, seed=9201, bw=8):
    """Pignon de la tente de commandement (profil de basilique : bas-cotes, claire-voie, triangle de la nef) : image
    dont l'alpha est EXACTEMENT ce profil (x = z de -ZD a +ZD, y de YE en bas a YR en haut) ; bandes verticales
    principale / secondaire, coutures, ourlet dore le long des rives (dehors) ; dmg = trous."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        prof = gable_profile()
        z0, z1 = prof[0][0], prof[-1][0]
        y0, y1 = CMD["YE"], CMD["YR"]
        p.clear_all()

        def top(z):
            for (za, ya), (zb, yb) in zip(prof, prof[1:]):
                if za <= z <= zb and zb > za:
                    return ya + (yb - ya) * (z - za) / (zb - za)
            return max(y for _z, y in prof if abs(_z - z) < 1e-6) if any(abs(_z - z) < 1e-6 for _z, _y in prof) else y0
        for i in range(w):
            z = z0 + (i + 0.5) / w * (z1 - z0)
            yt = max(top(z - 0.02), top(z + 0.02)) if abs(abs(z) - CMD["ZN"]) < 0.05 else top(z)
            jt = (y1 - yt) / (y1 - y0) * h
            band = (i // bw) % 2
            k = ("a" if band == 0 else "b") if kind == "out" else ("ia" if band == 0 else "ib")
            base, light, dark = _stripe(k)
            for j in range(h):
                if j + 0.5 < jt - 0.6:
                    continue
                f = math.sin(j * 0.6 + i * 0.07) * 0.5 + 0.5
                c = mix(base, light, 0.3 * f)
                if i % bw == 0:
                    c = mix(c, dark, 0.45)
                if j + 0.5 < jt + 2.0:
                    c = F["g"] if kind == "out" else mix(c, dark, 0.4)    # rive doree
                p.put(i, j, p.jit(c, 3))
        if dmg:
            _holes(p, rng, 4, 1.5, 3.5, y0=h // 3)
    return paint


def p_cut_crown(kind, dmg=False, seed=9251):
    """Lambrequin a COURONNE (pavillon de l'officier) : bandeau haut a galon dore orne de cabochons (rubis / saphir,
    couleurs fixes), puis fleurons en pointes de couronne (triangles a boule doree) alternant avec de petits festons ;
    kind a / b = principale / secondaire ; dmg = pointes arrachees, trous."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        base, light, dark = _stripe(kind)
        p.clear_all(dark)
        band = 5
        for i in range(w):
            ph = i % 8
            tip = abs(ph + 0.5 - 4) / 4.0                 # 0 au sommet de la pointe
            bottom = band + int(round((h - band - 1) * (1 - tip))) if ph not in (0, 7) else band + 2
            for j in range(0, min(h, bottom + 1)):
                f = math.sin(i * 0.8) * 0.5 + 0.5
                c = mix(base, light, 0.35 * f)
                if j >= bottom - 1:
                    c = mix(c, dark, 0.5)
                if j in (1, 2, 3):
                    c = F[("g_l", "g", "g_d")[j - 1]]
                if j == 0 or j == 4:
                    c = mix(base, dark, 0.5)
                p.put(i, j, p.jit(c, 3))
            if ph == 3 and h - 2 >= 0:
                for dj in (0, 1):
                    p.put(i, min(h - 1, band + int(round((h - band - 1) * 0.94)) + dj - 1), F["g_l"] if dj == 0 else F["g"])
                    p.put(i + 1, min(h - 1, band + int(round((h - band - 1) * 0.94)) + dj - 1), F["g"] if dj == 0 else F["g_d"])
        for i in range(2, w, 8):
            gem = rgb("b01828") if (i // 8) % 2 == 0 else rgb("2840a8")
            p.put(i, 2, gem)
            p.put(i + 1, 2, mix(gem, (255, 255, 255), 0.35))
        if dmg:
            for _ in range(3):
                i0 = rng.randrange(0, w // 8) * 8
                for i in range(i0, i0 + 8):
                    for j in range(band + 1 + rng.randint(0, 2), h):
                        p.clear(i, j)
            _holes(p, rng, 2, 1, 1.6, char=False, y0=band)
    return paint


def p_cut_banner_m(dmg=False, seed=9301):
    """Grande banniere de faction (24 x 40) : champ principal plisse, bordure doree de 2 px, ourlet a passants en haut,
    EMPLACEMENT DE BLASON 16 x 16 (_emblem), bas en queue d'aronde a pointes dorees ; dmg = lisiere dechiree, trous
    (hors blason), bas en lambeaux."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        p.clear_all(F["dd"])
        j0 = int(h * 0.74)
        for j in range(h):
            for i in range(w):
                if j >= j0:
                    t = (j - j0 + 0.5) / (h - j0)
                    if abs(i + 0.5 - w / 2) < (w / 2) * t * 0.95:        # entaille de la queue d'aronde
                        continue
                f = math.sin(i * 0.55 + 0.4) * 0.5 + 0.5
                p.put(i, j, p.jit(mix(F["base"], F["light"], 0.32 * f) if f > 0.15 else mix(F["base"], F["dark"], 0.3), 3))
        for j in range(h):
            for i in range(w):
                if not p.alpha(i, j):
                    continue
                edge = not all(p.alpha(i + di, j + dj) for di in (-2, -1, 0, 1, 2) for dj in (-2, -1, 0, 1, 2)
                               if abs(di) + abs(dj) <= 2)
                if edge or j < 3:
                    c = F["g_l"] if (i + j) % 3 == 0 else F["g"]
                    if not all(p.alpha(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        c = F["g_d"]
                    p.put(i, j, p.jit(c, 3))
        for i in range(1, w - 1, 4):                         # passants de l'ourlet
            p.put(i, 0, F["dd"])
            p.clear(i + 1, 0)
        if dmg:
            _holes(p, rng, 3, 1.0, 2.2, avoid=(4, 7, 20, 23), y0=24)
            for i in range(w):
                if rng.random() < 0.45:
                    for j in range(h - rng.randint(2, 9), h):
                        p.clear(i, j)
        _emblem(p, 4, 7)
    return paint


def p_cut_runner(p):
    """Pan de nappe qui pend devant la table de strategie (24 x 20) : champ principal, galon dore sur les cotes, franges
    dorees en bas (alpha 0 entre les brins), EMPLACEMENT DE BLASON 16 x 16 au milieu."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    for j in range(h):
        for i in range(w):
            if j >= h - 2 and i % 2:
                continue
            f = math.sin(i * 0.5) * 0.5 + 0.5
            c = mix(F["base"], F["light"], 0.3 * f)
            if i in (0, w - 1) or j == 0:
                c = F["g_d"]
            elif i in (1, w - 2) or j == 1:
                c = F["g"]
            if j >= h - 3:
                c = F["g"] if j < h - 1 else F["g_d"]
            p.put(i, j, p.jit(c, 3))
    _emblem(p, 4, 1)


def p_runner_top(p):
    """Chemin de table (dessus, sous la carte) : champ principal, double galon dore."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(F["base"], F["dark"], 0.15 if (i + j) % 2 else 0.0)
            if j in (1, h - 2) or i in (1, w - 2):
                c = F["g"]
            elif j in (0, h - 1) or i in (0, w - 1):
                c = F["dark"]
            p.put(i, j, p.jit(c, 3))


def p_cut_curtain_free(dmg=False, seed=9351):
    """Rideau qui pend droit (porte laterale, lit) : bandes verticales principale / secondaire de 5 px, plis, ourlet
    dore en bas ; dmg = trous, bas dechire."""
    def paint(p):
        rng = random.Random(seed)
        w, h = p.w, p.h
        p.clear_all(F["dd"])
        for i in range(w):
            k = "a" if (i // 5) % 2 == 0 else "b"
            base, light, dark = _stripe(k)
            L = h - (1 if rng.random() < 0.3 else 0)
            for j in range(L):
                f = math.sin(i * 1.3) * 0.5 + 0.5
                c = mix(base, light, 0.4 * f) if f > 0.2 else mix(base, dark, 0.35)
                if j < 2:
                    c = mix(base, dark, 0.4)
                if h - 4 <= j < h - 1:
                    c = F[("g_l", "g", "g_d")[j - (h - 4)]]
                p.put(i, j, p.jit(c, 3))
        if dmg:
            _holes(p, rng, 2, 1, 2, y0=4)
            _tears(p, rng, 2, (5, 12))
    return paint


def p_cut_rug_big(p):
    """Grand tapis (48 x 32) : bordure doree a motif de dents, champ principal a medaillon central, coins secondaires,
    franges claires aux deux bouts (alpha 0 entre les brins)."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    for j in range(h):
        for i in range(w):
            if (i < 2 or i >= w - 2) and j % 2:
                continue
            c = mix(F["base"], F["dark"], 0.2 if (i * 3 + j) % 7 == 0 else 0.0)
            bi_, bj = min(i - 2, w - 3 - i), min(j, h - 1 - j)
            b = min(bi_, bj)
            if i < 2 or i >= w - 2:
                c = F["sec_l"]
            elif b in (1, 5):
                c = F["g"]
            elif b in (2, 3, 4):
                c = F["dark"] if (i + j) % 4 < 2 else F["sec"]
            elif b == 0:
                c = F["g_d"]
            dx, dy = abs(i + 0.5 - w / 2) / (w * 0.22), abs(j + 0.5 - h / 2) / (h * 0.28)
            if b > 6 and dx + dy < 1.0:
                c = F["g_d"] if dx + dy > 0.85 else (F["sec"] if dx + dy > 0.55 else (F["g"] if dx + dy > 0.3 else F["light"]))
            if b > 6 and ((i - 9) ** 2 + (j - 9) ** 2 < 5 or (w - 10 - i) ** 2 + (j - 9) ** 2 < 5 or
                          (i - 9) ** 2 + (h - 10 - j) ** 2 < 5 or (w - 10 - i) ** 2 + (h - 10 - j) ** 2 < 5):
                c = F["sec"]
            p.put(i, j, p.jit(c, 3))


def p_cut_rug_round(p):
    """Tapis rond (40 x 40) : cercle a franges, anneaux dores et secondaires, rosace centrale."""
    w, h = p.w, p.h
    p.clear_all(F["dd"])
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            a = math.atan2(j + 0.5 - h / 2, i + 0.5 - w / 2)
            if r > 1.0:
                continue
            if r > 0.93:
                if (int(a * 40) % 2) == 0:
                    p.put(i, j, p.jit(F["sec_l"], 3))
                continue
            c = mix(F["base"], F["dark"], 0.15 if int(r * 30) % 3 == 0 else 0.0)
            if 0.84 < r <= 0.9 or 0.5 < r <= 0.54:
                c = F["g"]
            elif 0.9 < r <= 0.93:
                c = F["g_d"]
            elif 0.6 < r <= 0.8 and int((a + 3.2) * 16 / math.pi) % 2 == 0:
                c = F["sec"]
            elif r <= 0.22:
                c = F["g"] if r > 0.12 else F["light"]
            p.put(i, j, p.jit(c, 3))


def p_cut_cover(p):
    """Couverture du lit (36 x 24, la TETE a gauche) : drap de lin rabattu a gauche, champ principal a galon dore,
    medaillon secondaire."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            if i < 7:
                c = V["linen"] if (i + j) % 3 else V["linen_l"]
                if i == 6:
                    c = V["linen_d"]
            else:
                f = math.sin(j * 0.6 + i * 0.1) * 0.5 + 0.5
                c = mix(F["base"], F["light"], 0.3 * f)
                if j in (1, h - 2) or i in (8, w - 2):
                    c = F["g"]
                elif j in (0, h - 1) or i in (7, w - 1):
                    c = F["g_d"]
                elif (j - h // 2) ** 2 + (i - w * 0.58) ** 2 < 9:
                    c = F["sec"]
            p.put(i, j, p.jit(c, 3))


def p_planks_dk(p):
    """Bois sombre poli (meubles de l'officier, table de strategie)."""
    _boards(p, rgb("5a3a1e"), rgb("7a5230"), rgb("2e1c0c"), True, (5, 6), knots=False)


def p_planks_dk_v(p):
    _boards(p, rgb("5a3a1e"), rgb("7a5230"), rgb("2e1c0c"), False, (5, 6), knots=False)


def p_books(p):
    """Rayon de livres (32 x 16) : dos de couleurs variees, nervures dorees, quelques livres penches, ombre en haut."""
    rng = random.Random(9401)
    w, h = p.w, p.h
    cols = ("6a1c14", "1c3058", "2e4a20", "5a3a1a", "7a5a2a", "3a2a4a", "8a6a3a", "4a1818")
    p.rect(0, w, 0, h, rgb("1e140a"))
    i = 0
    while i < w:
        bw = rng.choice((2, 2, 3, 3, 4))
        top = rng.randint(1, 4)
        c = rgb(rng.choice(cols))
        for di in range(bw):
            for j in range(top, h):
                cc = mix(c, (255, 230, 180), 0.12) if di == 0 else (mix(c, (0, 0, 0), 0.25) if di == bw - 1 else c)
                if j in (top + 2, h - 3):
                    cc = V["gold"]
                p.put(i + di, j, p.jit(cc, 4))
        i += bw + (1 if rng.random() < 0.15 else 0)


def p_map_big(p):
    """Grande carte de campagne (64 x 40) : parchemin, cote et mer, rivieres, forets, montagnes, chateaux, routes,
    ligne de front en pointilles, fleches de manoeuvre, rose des vents."""
    w, h = p.w, p.h
    rng = random.Random(9451)
    for j in range(h):
        for i in range(w):
            c = mix(V["paper"], V["paper_d"], 0.3 * (abs(i - w / 2) / (w / 2)) ** 2 + 0.3 * (abs(j - h / 2) / (h / 2)) ** 2)
            p.put(i, j, p.jit(c, 4))
    sea = rgb("7d98a4")
    for j in range(h):                                   # mer a gauche, cote dentelee
        coast = int(9 + 3 * math.sin(j * 0.35) + 2 * math.sin(j * 0.9))
        for i in range(coast):
            p.put(i, j, p.jit(sea, 3))
        p.put(coast, j, V["ink"])
    y = h // 2
    for i in range(10, w):                               # riviere
        if i % 3 == 0:
            y = max(2, min(h - 3, y + rng.choice((-1, 0, 1))))
        p.put(i, y, V["map_b"])
        p.put(i, y + 1, mix(V["map_b"], V["paper"], 0.5))
    for _ in range(9):                                   # forets
        ci, cj = rng.randrange(14, w - 4), rng.randrange(3, h - 3)
        for _k in range(9):
            i, j = ci + rng.randint(-3, 3), cj + rng.randint(-2, 2)
            if 0 < i < w - 1 and 0 < j < h - 1 and p.get(i, j) != V["map_b"]:
                p.put(i, j, V["map_g"])
                p.put(i, j - 1, mix(V["map_g"], (30, 50, 20), 0.4))
    for k in range(5):                                   # montagnes
        ci, cj = rng.randrange(40, w - 4), rng.randrange(3, h // 2)
        for d in range(3):
            p.put(ci - d, cj + d, V["ink"])
            p.put(ci + d, cj + d, mix(V["ink"], V["paper"], 0.4))
    for (ci, cj) in ((24, 10), (50, 30), (34, 28)):     # chateaux
        for di in range(-2, 3):
            p.put(ci + di, cj, V["ink"])
            p.put(ci + di, cj + 1, V["ink"])
        for di in (-2, 0, 2):
            p.put(ci + di, cj - 1, V["ink"])
    for i in range(14, w - 3):                           # route
        j = int(h * 0.75 - (i - 14) * 0.35)
        if 0 < j < h and i % 2 == 0:
            p.put(i, j, rgb("8a6a44"))
    for j in range(3, h - 3):                            # ligne de front
        i = int(w * 0.62 + 3 * math.sin(j * 0.4))
        if j % 3 != 2:
            p.put(i, j, V["blood_l"])
    for k in range(4):                                   # fleches
        i, j = rng.randrange(16, 34), rng.randrange(6, h - 6)
        col = V["blood"] if k % 2 else rgb("24407a")
        for d in range(7):
            p.put(i + d, j - d // 3, col)
        p.put(i + 6, j - 3, col)
        p.put(i + 5, j - 1, col)
    cx, cy = w - 7, h - 7                               # rose des vents
    for d in range(-3, 4):
        p.put(cx + d, cy, V["ink"])
        p.put(cx, cy + d, V["ink"])
    p.put(cx, cy - 4, V["blood_l"])
    for i in range(w):
        p.put(i, 0, V["paper_d"])
        p.put(i, h - 1, V["paper_d"])
    for j in range(h):
        p.put(0, j, V["paper_d"])
        p.put(w - 1, j, V["paper_d"])


def p_fig(col):
    """Figurine de troupe peinte (couleur fixe : plusieurs camps sur la carte)."""
    def paint(p):
        c = rgb(col)
        p.cells(c, mix(c, (255, 255, 255), 0.3), mix(c, (0, 0, 0), 0.4), 2, 2, 6, 0.35, 0.3)
    return paint


def p_cut_papers(p):
    """Feuillets et parchemins epars au sol (32 x 32, vue de dessus) : rectangles tournes, lignes d'encre."""
    rng = random.Random(9501)
    w, h = p.w, p.h
    p.clear_all(V["paper_d"])
    for _ in range(9):
        cx, cy = rng.uniform(4, w - 4), rng.uniform(4, h - 4)
        a = rng.uniform(0, math.pi)
        hw, hh = rng.uniform(2.0, 3.5), rng.uniform(2.5, 4.5)
        ca, sa = math.cos(a), math.sin(a)
        for j in range(h):
            for i in range(w):
                dx, dy = i + 0.5 - cx, j + 0.5 - cy
                u, v = dx * ca + dy * sa, -dx * sa + dy * ca
                if abs(u) <= hw and abs(v) <= hh:
                    c = V["paper"] if int(v + hh) % 2 else mix(V["paper"], V["ink"], 0.35)
                    if abs(u) > hw - 0.8 or abs(v) > hh - 0.8:
                        c = V["paper_d"]
                    p.put(i, j, p.jit(c, 4))


def p_cut_scorch(p):
    """Tache de toile et de sol brulee (32 x 32) : contour dechiquete, suie, braises eteintes."""
    w, h = p.w, p.h
    rng = random.Random(9551)
    p.clear_all(rgb("1a1410"))
    ph = [rng.uniform(0, 6.3) for _ in range(3)]
    for j in range(h):
        for i in range(w):
            dx, dy = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
            a, r = math.atan2(dy, dx), math.hypot(dx, dy)
            lim = 0.8 + 0.12 * math.sin(3 * a + ph[0]) + 0.08 * math.sin(7 * a + ph[1])
            if r < lim:
                c = mix(rgb("1c1612"), rgb("4a3a2c"), min(1.0, r / lim) ** 2)
                if rng.random() < 0.05:
                    c = rgb("6a5a48")
                p.put(i, j, p.jit(c, 5))


def p_gem(col):
    def paint(p):
        c = rgb(col)
        p.cells(c, mix(c, (255, 255, 255), 0.45), mix(c, (0, 0, 0), 0.4), 1, 1, 8, 0.4, 0.3)
    return paint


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
def p_cut_cone_d(kind, seed=8002):
    """Fuseau du bas endommage : la decoupe de cut_cone_lo_* + trous carbonises et dechirure du bas."""
    base_paint = p_cut_cone(kind, CONE_LO[0], CONE_LO[1], seed)

    def paint(p):
        base_paint(p)
        rng = random.Random(seed + 31)
        _holes(p, rng, 2, 1.2, 2.6, y0=3)
        _tears(p, rng, 1, (4, 8))
    return paint


def p_cut_val_d(kind, seed=7003):
    """Lambrequin a ourlet dore endommage : languettes arrachees, trou."""
    base_paint = p_cut_val(kind, gold=True, seed=seed)

    def paint(p):
        base_paint(p)
        rng = random.Random(seed + 41)
        for _ in range(2):
            i0 = rng.randrange(0, p.w - 5)
            for i in range(i0, i0 + 5):
                for j in range(5 + rng.randint(0, 2), p.h):
                    p.clear(i, j)
    return paint


# ---------------------------------------------------------------- GROUPE M : materiaux
MATERIALS.update({
    # marquise de commandement : pans de toit, pignons, parois (intactes / endommagees : memes images + trous)
    "cut_roof": (48, 32, p_cut_roof("out")), "cut_roof_in": (48, 32, p_cut_roof("in")),
    "cut_roof_d": (48, 32, p_cut_roof("out", True)), "cut_roof_in_d": (48, 32, p_cut_roof("in", True)),
    "cut_gable": (96, 28, p_cut_gable("out")), "cut_gable_in": (96, 28, p_cut_gable("in")),
    "cut_gable_d": (96, 28, p_cut_gable("out", True)), "cut_gable_in_d": (96, 28, p_cut_gable("in", True)),
    "cut_swall_d": (48, 32, p_cut_swall_m(False, True)), "cut_swall_in_d": (48, 32, p_cut_swall_m(True, True)),
    "cut_wing_d": (64, 14, p_cut_wing(False, seed=7161)), "cut_wing_in_d": (64, 14, p_cut_wing(True, seed=7161)),
    # pavillon de l'officier : fuseaux du bas endommages, lambrequin a couronne
    "cut_cone_lo_da": (20, 20, p_cut_cone_d("a")), "cut_cone_lo_db": (20, 20, p_cut_cone_d("b")),
    "cut_cone_lo_dia": (20, 20, p_cut_cone_d("ia")), "cut_cone_lo_dib": (20, 20, p_cut_cone_d("ib")),
    "cut_crown_a": (32, 12, p_cut_crown("a")), "cut_crown_b": (32, 12, p_cut_crown("b")),
    "cut_crown_da": (32, 12, p_cut_crown("a", True)), "cut_crown_db": (32, 12, p_cut_crown("b", True)),
    # bannieres, nappe, rideaux, tapis, couverture
    "cut_banner_m": (24, 40, p_cut_banner_m()), "cut_banner_md": (24, 40, p_cut_banner_m(True)),
    "cut_runner": (24, 20, p_cut_runner), "runner_top": (32, 16, p_runner_top),
    "cut_curtain_free": (16, 40, p_cut_curtain_free()), "cut_curtain_free_d": (16, 40, p_cut_curtain_free(True)),
    "cut_rug_big": (48, 32, p_cut_rug_big), "cut_rug_round": (40, 40, p_cut_rug_round), "cut_cover": (36, 24, p_cut_cover),
    "cut_val_gda": (20, 11, p_cut_val_d("a")), "cut_val_gdb": (20, 11, p_cut_val_d("b")),
    # neutres
    "planks_dk": (64, 64, p_planks_dk), "planks_dk_v": (64, 64, p_planks_dk_v), "books": (32, 16, p_books),
    "map_big": (64, 40, p_map_big), "fig_r": (8, 8, p_fig("a82a20")), "fig_b": (8, 8, p_fig("2a4aa0")),
    "fig_v": (8, 8, p_fig("3a7a2a")), "fig_w": (8, 8, p_fig("e8e0cc")), "fig_k": (8, 8, p_fig("2a2622")),
    "cut_papers": (32, 32, p_cut_papers), "cut_scorch": (32, 32, p_cut_scorch),
    "gem_r": (4, 4, p_gem("b01828")), "gem_b": (4, 4, p_gem("2840a8")),
})
CUT = {n for n in MATERIALS if n.startswith("cut_")}
BASE_ROWS = 256          # materiaux en y < 256 ; dessous, zones de lumiere cuite des 6 modeles
# zones de lumiere cuite : (x, y, largeur, hauteur)
ZONES = {"bataille_tente_commandement_intacte": (0, 256, 512, 256),
         "bataille_tente_commandement_endommagee": (512, 256, 512, 256),
         "bataille_tente_officier_intacte": (0, 512, 512, 256),
         "bataille_tente_officier_endommagee": (512, 512, 512, 256),
         "bataille_tente_commandement_detruite": (0, 768, 512, 256),
         "bataille_tente_officier_detruite": (512, 768, 512, 256)}
EMBLEM = 16              # cote (px d'atlas) d'un emplacement de blason
EMBLEM_SLOTS = []        # [(u0, v0, u1, v1)] en pixels d'atlas, remplis par les peintres (_emblem)
MASK_COLORS = {"main": (255, 0, 0), "sec": (0, 255, 0), "trim": (0, 0, 255), "emblem": (255, 255, 0)}


class Atlas:
    """Atlas du groupe (1024 x 1024) peint en PAINT (6 couleurs, faction en gris, 3 perturbations du gris) de MEME
    disposition : arr[v]. Chaque materiau est peint avec la meme graine partout (seule la palette de tissu F change).
    save(owner) repeint les materiaux et la zone de lumiere cuite de owner, garde les zones des autres modeles telles
    qu'elles sont dans les fichiers ecrits, deduit le masque et passe les tissus de l'atlas faction en gris pur."""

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
            raise ValueError("materiaux trop nombreux pour BASE_ROWS")
        self.arr = {}
        for v in PAINT:
            F = fabric(v)
            del EMBLEM_SLOTS[:]
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = V["dirt_d"]
            a[..., 3] = 255
            for i, (name, (w, h, painter)) in enumerate(MATERIALS.items()):
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 3900 + i * 41))
            self.arr[v] = a
        self.slots = sorted(set(EMBLEM_SLOTS))
        F = fabric(REF_VARIANT)
        self.base = {v: a.copy() for v, a in self.arr.items()}
        self.mask = None

    def reset_zone(self, owner):
        if owner in ZONES:
            zx, zy, zw, zh = ZONES[owner]
            for v in PAINT:
                self.arr[v][zy:zy + zh, zx:zx + zw] = self.base[v][zy:zy + zh, zx:zx + zw]

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s.png" % (ATLAS, v))

    def mask_path(self):
        return os.path.join(ASSETS, "textures/entity/%s_masque.png" % ATLAS)

    def derive(self):
        """Masque (rouge / vert / bleu / jaune purs, noir ailleurs) deduit des perturbations, puis atlas faction en
        gris pur sur tous les texels masques."""
        f = self.arr["faction"].astype(int)
        dep = {k: np.abs(self.arr[p].astype(int)[..., :3] - f[..., :3]).max(-1) > 0
               for k, p in (("main", "_pm"), ("sec", "_ps"), ("trim", "_pg"))}
        mask = np.zeros((TEX, TEX, 4), np.uint8)
        mask[..., 3] = 255
        for k in ("sec", "main", "trim"):
            mask[dep[k], :3] = MASK_COLORS[k]
        em = np.zeros((TEX, TEX), bool)
        for (u0, v0, u1, v1) in self.slots:
            em[v0:v1, u0:u1] = True
        em &= f[..., 3] > 0
        mask[em, :3] = MASK_COLORS["emblem"]
        mask[f[..., 3] == 0, :3] = 0
        tinted = mask[..., :3].max(-1) > 0
        g = np.clip(np.round(0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]), 0, 255).astype(np.uint8)
        fa = self.arr["faction"]
        for c in range(3):
            fa[..., c] = np.where(tinted, g, fa[..., c])
        self.mask = mask

    def save(self, owner=None):
        import fcntl
        os.makedirs(os.path.dirname(self.path(REF_VARIANT)), exist_ok=True)
        import tempfile
        with open(os.path.join(tempfile.gettempdir(), "medievalships_bataille_m_atlas.lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                return self._save(owner)
            finally:
                fcntl.flock(lk, fcntl.LOCK_UN)

    def _save(self, owner=None):
        out = {}
        self.derive()
        files = [(v, self.path(v), self.arr[v]) for v in TINTED] + [("masque", self.mask_path(), self.mask)]
        for v, p, arr in files:
            if owner is not None and os.path.exists(p):
                old = np.array(Image.open(p).convert("RGBA"))
                if old.shape == arr.shape:
                    for other, (zx, zy, zw, zh) in ZONES.items():
                        if other != owner:
                            arr[zy:zy + zh, zx:zx + zw] = old[zy:zy + zh, zx:zx + zw]
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(arr, "RGBA").save(p, optimize=True)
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
            if not self.cross_resolve(verbose=verbose):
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
    with m.prop(name):
        return _post(m, bone, name, x, z, h, w, cap_y, cap_h, finial, foot, collars)


def _post(m, bone, name, x, z, h, w, cap_y, cap_h, finial, foot, collars):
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
            for v in PAINT:
                base = A.base[v][sv, su].astype(float)
                col = base[:, :3] * (1 - 0.35 * f) + glowc * (0.7 * f)
                A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
                A.arr[v][py:py + H, px:px + W, 3] = base[:, 3].reshape(H, W).astype(np.uint8)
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
        for v in PAINT:
            base = A.base[v][Vv + tv, U + tu, :3].astype(float)
            col = base * (1 - 0.35 * f) + glowc * (0.7 * f)
            A.arr[v][py:py + H, px:px + W, :3] = np.clip(col, 0, 255).reshape(H, W, 3).astype(np.uint8)
            A.arr[v][py:py + H, px:px + W, 3] = 255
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
    if np.any(hi - lo > 14.0):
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


def _count_window(faces, tex, view, u, v, R=0.7, allc=None):
    """Enclaves parasites d'une vue dans la fenetre (u +- R, v +- R), sur une liste de faces donnee (voir _view_holes).
    Le raster ne couvre que les faces de la fenetre, cale sur la grille de pixels de la vue complete (deux points
    d'ancrage degeneres arrondis a cette grille) : memes pixels, bien plus rapide."""
    d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
    sel = []
    for f in faces:
        c = f["corners"]
        X, Y = c @ r, c @ up
        if X.max() >= u - R and X.min() <= u + R and Y.max() >= v - R and Y.min() <= v + R:
            sel.append(f)
    if not sel:
        return 0
    ppb = FA.PPB
    pad = 0.25
    gX, gY = allc @ r, allc @ up
    gx0, gtop = gX.min() - pad, gY.max() + pad
    sc = np.vstack([f["corners"] for f in sel])
    xmin = min(float((sc @ r).min()), u - R)
    ymax = max(float((sc @ up).max()), v + R)
    xa = gx0 + pad + math.floor((xmin - gx0 - pad) * ppb) / ppb
    yb = gtop - pad - math.floor((gtop - pad - ymax) * ppb) / ppb
    q = xa * r + yb * up
    sel.append({"corners": np.array([q, q, q, q]), "uvs": [(0, 0)] * 4})
    cov, frame = FA.coverage(sel, tex, FA.VIEW_DIRS[view], ppb)
    x0, ytop = frame[0], frame[1]
    i0, i1 = int(round((u - R - x0) * ppb)), int(round((u + R - x0) * ppb))
    j0, j1 = int(round((ytop - (v + R)) * ppb)), int(round((ytop - (v - R)) * ppb))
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


def _snapshot(m):
    frames = {}
    for b in m.boxes:
        f = b.frame
        while f is not None:
            frames[id(f)] = (f, f.pivot.copy())
            f = f.parent
    return [(b, b.lo.copy(), b.hi.copy()) for b in m.boxes], list(frames.values())


def _restore(m, snap):
    boxes, frames = snap
    for b, lo, hi in boxes:
        b.lo, b.hi = lo.copy(), hi.copy()
    for f, pv in frames:
        f.pivot = pv.copy()


def jiggle_fast(m, passes=6, verbose=True):
    """jiggle_holes accelere : les faces du modele sont calculees une fois par passe ; un essai de deplacement d'un
    objet (translation rigide) ne fait que decaler les coins de SES faces. Deplace d'1/16 a 3/16 de bloc le plus petit
    objet deplacable qui borde une enclave, si cela fait baisser le nombre d'enclaves de la vue SANS en ajouter dans
    les autres vues autour de l'objet ; garde le meilleur etat rencontre."""
    A = m.atlas
    tex = A.base[REF_VARIANT]
    moved = 0
    moves = ((P, 0, 0), (-P, 0, 0), (0, 0, P), (0, 0, -P), (2 * P, 0, 0), (-2 * P, 0, 0), (0, 0, 2 * P),
             (0, 0, -2 * P), (P, 0, P), (-P, 0, -P), (P, 0, -P), (-P, 0, P), (3 * P, 0, 0), (-3 * P, 0, 0), (0, 0, 3 * P),
             (0, 0, -3 * P))
    total = {}                     # deplacement cumule par objet (jamais plus de 3/16 de bloc)
    best = None
    stall = 0
    for it in range(passes + 1):
        model = m.to_json(b"")
        faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
        allc = np.vstack([f["corners"] for f in faces])      # grille de pixels de hole_spots (faces pleines)
        spots = hole_spots(model, tex)
        if verbose:
            print("  jiggle_fast passe %d : %d enclaves" % (it + 1, len(spots)), flush=True)
        if best is None or len(spots) < best[0]:
            best = (len(spots), _snapshot(m))
            stall = 0
        else:
            stall += 1
            if stall >= 2:
                # les deplacements « stricts » tournent en rond : on repart du meilleur etat et on ne garde plus que
                # des deplacements valides par le compte global (seconde chance)
                _restore(m, best[1])
                m.resolve_all(verbose=False)
                model = m.to_json(b"")
                faces = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
                allc = np.vstack([f["corners"] for f in faces])
                spots = hole_spots(model, tex)
        strict = stall < 2
        if not spots or it == passes:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        prop_of = {}
        for nm, bs in byname.items():
            for b in bs:
                if b.prop is not None:
                    prop_of[nm] = b.prop
        faces_by_prop = {}
        for k, f in enumerate(faces):
            pr = prop_of.get(f["el"])
            if pr is not None:
                faces_by_prop.setdefault(pr, []).append(k)
        progress = False
        done_props = set()
        fallback = {}
        for view, area, u, vv in spots:
            before = _count_window(faces, tex, view, u, vv, allc=allc)
            if before == 0:
                continue
            d_, r, up = FA.view_basis(FA.VIEW_DIRS[view])
            props = {}
            for k, f in enumerate(faces):
                c = f["corners"]
                X, Y = c @ r, c @ up
                if X.min() - 0.04 <= u <= X.max() + 0.04 and Y.min() - 0.04 <= vv <= Y.max() + 0.04:
                    pr = prop_of.get(f["el"])
                    if pr is not None and pr not in done_props:
                        props[pr] = props.get(pr, 0) + sum(float(np.prod(np.maximum(b.hi - b.lo, 1e-3)))
                                                           for b in byname.get(f["el"], ()))
            ok = False
            for pr in sorted(props, key=lambda q: props[q])[:6]:
                idx = faces_by_prop.get(pr, [])
                if not idx:
                    continue
                saved = [faces[k] for k in idx]
                cen = np.vstack([faces[k]["corners"] for k in idx]).mean(0)
                others = []
                for ov in FA.VIEW_DIRS:
                    if ov == view:
                        continue
                    _d, r2, up2 = FA.view_basis(FA.VIEW_DIRS[ov])
                    uo, vo = float(cen @ r2), float(cen @ up2)
                    others.append((ov, uo, vo, _count_window(faces, tex, ov, uo, vo, R=0.9, allc=allc)))
                for dv in moves:
                    dvec = np.array(dv, float)
                    if np.linalg.norm(total.get(pr, np.zeros(3)) + dvec) > 3.2 * P:
                        continue
                    for k in idx:
                        f = faces[k]
                        faces[k] = dict(f, corners=f["corners"] + dvec)
                    after = _count_window(faces, tex, view, u, vv, allc=allc)
                    if after < before:
                        lst = fallback.setdefault((view, round(u, 2), round(vv, 2)), [])
                        if len(lst) < 10:
                            lst.append((pr, dv))
                    if after < before and strict and all(_count_window(faces, tex, ov, uo, vo, R=0.9, allc=allc) <= n0
                                                         for ov, uo, vo, n0 in others):
                        shift_prop(m, pr, dv)
                        total[pr] = total.get(pr, np.zeros(3)) + dvec
                        done_props.add(pr)
                        moved += 1
                        ok = True
                        break
                    for k, f in zip(idx, saved):
                        faces[k] = f
                if ok:
                    progress = True
                    break
        if not progress:
            # seconde chance : les deplacements qui ameliorent leur vue mais pas toutes les autres, valides un par un
            # par le compte GLOBAL des enclaves
            cur = len(spots)
            checks = 0
            for key, lst in fallback.items():
                for (pr, dv) in lst:
                    if checks >= 40:
                        break
                    dvec = np.array(dv, float)
                    if np.linalg.norm(total.get(pr, np.zeros(3)) + dvec) > 4.2 * P:
                        continue
                    shift_prop(m, pr, dv)
                    checks += 1
                    n_ = len(hole_spots(m.to_json(b""), tex))
                    if n_ < cur:
                        cur = n_
                        total[pr] = total.get(pr, np.zeros(3)) + dvec
                        moved += 1
                        progress = True
                        if verbose:
                            print("    seconde chance : %s %s -> %d enclaves" % (pr, dv, n_), flush=True)
                        break
                    shift_prop(m, pr, [-q for q in dv])
            if not progress:
                break
        m.resolve_all(verbose=False)
    if best is not None:
        _restore(m, best[1])
        m.resolve_all(verbose=False)
    if verbose:
        print("  jiggle_fast : %d objets deplaces, meilleur etat %d enclaves" % (moved, best[0] if best else -1), flush=True)
    return moved


# ---------------------------------------------------------------- planche de comparaison


def audit_all(model, texs, required=(), verbose=True, max_cubes=400):
    """Audit complet sur CHACUN des 6 atlas (texs = {couleur: tableau RGBA}) + controle que les six atlas ont la
    meme couche alpha (memes decoupes) et ne different que par les tissus. rep["defects"] = somme des six."""
    rep = {"per": {}}
    total = 0
    keys = list(texs)
    r_full = None
    for v in keys:
        # la geometrie et la couche alpha sont communes (controlee plus bas) : l'audit complet une fois, puis seuls
        # les texels semi-transparents dependent de l'atlas
        if r_full is None:
            r = r_full = audit(model, texs[v], required, verbose=False, max_cubes=max_cubes)
        else:
            a_ = np.asarray(texs[v])[..., 3]
            r = dict(r_full, alpha_texels=int(((a_ != 0) & (a_ != 255)).sum()))
            r["defects"] = r_full["defects"] - r_full["alpha_texels"] + r["alpha_texels"]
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
               defects=total)
    if verbose:
        print("  AUDIT %s: cubes=%d anim=%s fx=%s" % (model["name"], rep["cubes"], rep["anim"], rep["fx"]))
        print("  AUDIT %s (%d atlas) DEFAUTS = %d" % (model["name"], len(keys), total))
    return rep


# ---------------------------------------------------------------- GROUPE M : primitives (toiles, meubles, debris)
def ground_prop(m, prop, eps=0.002):
    """Remonte (ou descend) un objet deplacable pour que son point le plus bas soit juste au ras du sol."""
    ys = [_wminy(b) for b in m.boxes if b.prop == prop]
    if ys:
        shift_prop(m, prop, (0.0, eps - min(ys), 0.0))


def clamp_props(m):
    """Remonte au ras du sol tout objet deplacable que le resolveur aurait fait passer sous y = 0."""
    props = {}
    for b in m.boxes:
        if b.prop is not None:
            props.setdefault(b.prop, []).append(_wminy(b))
    for pr, ys in props.items():
        if min(ys) < 0.0:
            shift_prop(m, pr, (0.0, 0.002 - min(ys), 0.0))


def tilt_prop(m, prop, pivot, R):
    """Renverse un objet deplacable (chaise, armoire...) : tous ses reperes deviennent enfants d'un repere tourne R
    autour de pivot (les boites d'un meme repere restent ensemble), puis il est repose au ras du sol."""
    top = Frame(pivot, R)
    roots = {}
    for b in m.boxes:
        if b.prop != prop or b.frame is None:
            continue
        f = b.frame
        while f.parent is not None:
            f = f.parent
        roots[id(f)] = f
    for b in m.boxes:
        if b.prop == prop and b.frame is None:
            b.frame = top
    for f in roots.values():
        f.parent = top
    ground_prop(m, prop)


def valance_x(m, bone, name, x0, x1, y, z, h, mats, n, out=1, zoff=0.028, overlap=0.03):
    """Lambrequin droit le long de x (plan x-y) : n pans de mats alternes, un sur deux decale de zoff vers
    l'exterieur (out = +1 / -1 selon z : jamais coplanaires), chacun un peu plus large (aucun jour)."""
    W = (x1 - x0) / n
    for i in range(n):
        xa = x0 + W * i
        m.plane_xy(bone, "%s_%d" % (name, i), xa - overlap, y - h, xa + W + overlap, y, z + out * zoff * (i % 2),
                   mats[i % len(mats)])


def slope_roof(m, bone, name, x0, x1, top, bot, mat, inner, n, off=0.03, subs=None):
    """Pan de toit rectangulaire en pente de la ligne haute top = (z, y) a la ligne basse bot = (z, y), de x0 a x1 :
    n pans juxtaposes (image entiere chacun : coutures et bandes), doublure inner posee off sous le dessus."""
    zt, yt = top
    zb, yb = bot
    up = np.array([0.0, yt - yb, zt - zb])
    L = float(np.linalg.norm(up))
    u = np.array([1.0, 0, 0]) if zt < zb else np.array([-1.0, 0, 0])
    R = basis(u, up)
    N = R[:, 2] if R[1, 2] > 0 else -R[:, 2]
    W = (x1 - x0) / n
    out = []
    for i in range(n):
        xc = x0 + W * (i + 0.5)
        c = np.array([xc, (yt + yb) / 2, (zt + zb) / 2])
        sub = subs[i] if subs else None
        out.append(m.sprite(bone, "%s_%d" % (name, i), tuple(c), W, L, R, mat, sub=sub))
        if inner:
            m.sprite(bone, "%s_%d_dessous" % (name, i), tuple(c - N * off), W, L, R, inner, sub=sub)
    return out


def wall_x(m, bone, name, x0, x1, z, y0, y1, mat, inner, n, inward, off=0.03):
    """Paroi verticale (plan x-y) de x0 a x1 a la profondeur z : n panneaux, doublure inner off vers l'interieur
    (inward = +1 / -1 selon z)."""
    W = (x1 - x0) / n
    for i in range(n):
        xa = x0 + W * i
        m.plane_xy(bone, "%s_%d" % (name, i), xa, y0, xa + W, y1, z, mat)
        if inner:
            m.plane_xy(bone, "%s_%d_dedans" % (name, i), xa, y0, xa + W, y1, z + inward * off, inner)


def wall_z(m, bone, name, z0, z1, x, y0, y1, mat, inner, n, inward, off=0.03):
    """Paroi verticale (plan z-y) de z0 a z1 a l'abscisse x (doublure vers l'interieur : inward = +1 / -1 selon x)."""
    W = (z1 - z0) / n
    for i in range(n):
        za = z0 + W * i
        m.plane_zy(bone, "%s_%d" % (name, i), za, y0, za + W, y1, x, mat)
        if inner:
            m.plane_zy(bone, "%s_%d_dedans" % (name, i), za, y0, za + W, y1, x + inward * off, inner)


def guy(m, name, a, sx, sz, yaw=0.0, sag=0.03, n=2, chain=False):
    """Hauban tendu de a (haut d'un poteau / bord de toile) a un piquet au sol en (sx, sz)."""
    end = (sx, 0.17, sz)
    if chain:
        chain_line(m, m.detail, name, a, end, sag=sag)
    else:
        rope_line(m, m.detail, name, a, end, th=1.5 * P, sag=sag, n=n)
    stake(m, m.root, "piquet_" + name, sx, sz, yaw=yaw)


def big_table(m, bone, name, lo, hi, h=0.92, frame=None, legs=(True, True, True, True), top_mat="planks_dk"):
    with m.prop(name):
        return _big_table(m, bone, name, lo, hi, h, frame, legs, top_mat)


def _big_table(m, bone, name, lo, hi, h=0.92, frame=None, legs=(True, True, True, True), top_mat="planks_dk"):
    """Grande table (de strategie, bureau) : plateau epais de bois sombre a chant, pieds tournes (fut + bague + pied),
    entretoise en H, ceinture ; frame = repere (table renversee / effondree) ; legs = pieds presents."""
    x0, z0 = lo
    x1, z1 = hi
    th = 0.09
    m.box(bone, name + "_plateau", x0, h - th, z0, x1, h, z1, {"all": top_mat, "+x": "end", "-x": "end"}, frame=frame)
    m.box(bone, name + "_chant", x0 + 0.04, h - th - 0.05, z0 + 0.04, x1 - 0.04, h - th, z1 - 0.04,
          {"all": top_mat + "_v" if top_mat == "planks_dk" else top_mat, "+y": None}, frame=frame)
    e, lg = 0.1, 0.11
    corners = ((x0 + e, z0 + e), (x1 - e - lg, z0 + e), (x0 + e, z1 - e - lg), (x1 - e - lg, z1 - e - lg))
    for i, (xa, za) in enumerate(corners):
        if not legs[i]:
            continue
        m.box(bone, "%s_pied_%d" % (name, i), xa, 0.0, za, xa + lg, h - th - 0.05, za + lg,
              {"all": "planks_dk_v", "-y": None if frame is None else "end"}, frame=frame)
        m.box(bone, "%s_bague_%d" % (name, i), xa - 0.025, 0.42, za - 0.025, xa + lg + 0.025, 0.5, za + lg + 0.025,
              "brass", frame=frame)
        m.box(bone, "%s_patin_%d" % (name, i), xa - 0.02, 0.0, za - 0.02, xa + lg + 0.02, 0.07, za + lg + 0.02,
              {"all": "planks_dk", "-y": None if frame is None else "planks_dk"}, frame=frame)
    if all(legs):
        zm = (z0 + z1) / 2
        m.box(bone, name + "_entretoise", x0 + e + lg, 0.2, zm - 0.04, x1 - e - lg, 0.28, zm + 0.04,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=frame)
        for k, xa in enumerate((x0 + e, x1 - e - lg)):
            m.box(bone, "%s_traverse_%d" % (name, k), xa + 0.015, 0.21, z0 + e + lg, xa + lg - 0.015, 0.27, z1 - e - lg,
                  {"all": "planks_dk", "+z": "end", "-z": "end"}, frame=frame)


def armchair(m, bone, name, c, yaw=0.0, cushion=True, back=0.72):
    """Fauteuil de commandement : chaise a accoudoirs (dossier haut) + coussin et dossier rembourres (tissu principal)."""
    fr = chair(m, bone, name, c, yaw=yaw, seat=0.48, w=0.52, d=0.48, back=back, arms=True)
    x, z = c
    if cushion:
        with m.prop(name):
            m.box(bone, name + "_coussin", x - 0.2, 0.48, z - 0.17, x + 0.2, 0.54, z + 0.2, {"all": "fabric"}, frame=fr)
            m.box(bone, name + "_dossier_tissu", x - 0.17, 0.6, z - 0.24 + 0.075, x + 0.17, 0.48 + back - 0.08,
                  z - 0.24 + 0.1, {"all": "fabric"}, frame=fr)
    return fr


def figurine(m, bone, name, x, z, y, mat, kind="pion", yaw=0.0):
    """Figurine de troupe sur la carte : socle de laiton + corps peint (pion) ; cavalier : corps allonge + tete ;
    drapeau : hampe + fanion."""
    with m.prop(name):
        m.box(bone, name + "_socle", x - 0.035, y, z - 0.035, x + 0.035, y + 0.02, z + 0.035, "brass")
        if kind == "pion":
            m.box(bone, name, x - 0.022, y + 0.02, z - 0.022, x + 0.022, y + 0.1, z + 0.022, mat)
        elif kind == "cavalier":
            m.box(bone, name, x - 0.03, y + 0.02, z - 0.016, x + 0.03, y + 0.075, z + 0.016, mat, rot=rot(y=yaw))
            m.box(bone, name + "_tete", x + 0.012, y + 0.075, z - 0.014, x + 0.04, y + 0.12, z + 0.014, mat, rot=rot(y=yaw))
        else:
            m.box(bone, name, x - 0.008, y + 0.02, z - 0.008, x + 0.008, y + 0.16, z + 0.008, "iron_s")
            m.box(bone, name + "_fanion", x + 0.008, y + 0.11, z - 0.004, x + 0.07, y + 0.155, z + 0.004, mat)


def scroll(m, bone, name, c, L=0.3, yaw=0.0, r=0.035, ribbon=True):
    """Parchemin roule (pose a plat) : rouleau de papier, bouts plus clairs, ruban de tissu principal."""
    x, y, z = c
    m.box(bone, name, x - L / 2, y, z - r, x + L / 2, y + 2 * r, z + r, {"all": "paper", "+x": "end", "-x": "end"},
          rot=rot(y=yaw))
    if ribbon:
        m.box(bone, name + "_ruban", x - 0.03, y - 0.004, z - r - 0.006, x + 0.03, y + 2 * r + 0.006, z + r + 0.006,
              "fabric", rot=rot(y=yaw))


def book(m, bone, name, c, w=0.22, d=0.3, h=0.06, yaw=0.0, mat="leather"):
    x, y, z = c
    m.box(bone, name, x - w / 2, y, z - d / 2, x + w / 2, y + h, z + d / 2, {"all": "paper", "+y": mat, "-y": mat,
          "-x": mat}, rot=rot(y=yaw, x=(3.0 if y < 0.05 else 0.0)))


def banner_stand(m, bone, name, c, k, h=2.75, w=0.86, bh=1.45, mat="cut_banner_m", face=1, z_axis=False):
    with m.prop(name):
        return _banner_stand(m, bone, name, c, k, h, w, bh, mat, face, z_axis)


def _banner_stand(m, bone, name, c, k, h=2.75, w=0.86, bh=1.45, mat="cut_banner_m", face=1, z_axis=False):
    """Hampe de banniere sur pied croise : mat de bois, traverse, fleuron dore, grande banniere de faction (os wave_k
    pour une banniere face +-z, wavez_k face +-x)."""
    x, z = c
    m.box(bone, name, x - 0.06, 0.0, z - 0.06, x + 0.06, h, z + 0.06, {"all": "planks_dk_v", "+y": "end", "-y": None})
    m.box(bone, name + "_socle", x - 0.24, 0.0, z - 0.24, x + 0.24, 0.07, z + 0.24, {"all": "planks_dk", "-y": None})
    m.box(bone, name + "_socle_haut", x - 0.13, 0.07, z - 0.13, x + 0.13, 0.13, z + 0.13, {"all": "planks_dk", "-y": None})
    fleuron(m, bone, name + "_fleuron", x, h, z, 0.12)
    yb = h - 0.18
    off = 0.09 * face
    if not z_axis:
        m.box(bone, name + "_traverse", x - w / 2 - 0.05, yb - 0.04, z + off - 0.035, x + w / 2 + 0.05, yb + 0.04,
              z + off + 0.035, {"all": "gold", "+x": "end", "-x": "end"})
        wb = m.bone("wave_%d" % k, bone, pivot=(x, yb - 0.04, z + off + 0.05 * face))
        m.plane_xy(wb, name + "_banniere", x - w / 2, yb - 0.04 - bh, x + w / 2, yb - 0.04, z + off + 0.05 * face, mat)
    else:
        m.box(bone, name + "_traverse", x + off - 0.035, yb - 0.04, z - w / 2 - 0.05, x + off + 0.035, yb + 0.04,
              z + w / 2 + 0.05, {"all": "gold", "+z": "end", "-z": "end"})
        wb = m.bone("wavez_%d" % k, bone, pivot=(x + off + 0.05 * face, yb - 0.04, z))
        m.plane_zy(wb, name + "_banniere", z - w / 2, yb - 0.04 - bh, z + w / 2, yb - 0.04, x + off + 0.05 * face, mat)
    return (x, z)


def bookcase(m, bone, name, c, yaw=0.0, w=1.4, h=2.1, d=0.42, shelves=4, frame=None):
    with m.prop(name):
        return _bookcase(m, bone, name, c, yaw, w, h, d, shelves, frame)


def _bookcase(m, bone, name, c, yaw=0.0, w=1.4, h=2.1, d=0.42, shelves=4, frame=None):
    if frame is not None:
        # renversee : caisson plein (dos, flancs) dont la face avant montre les rayons de livres, corniche
        x, z = c
        m.box(bone, name + "_caisson", x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2,
              {"all": "planks_dk_v", "+z": "books", "+y": "planks_dk", "-y": "planks_dk"}, frame=frame)
        m.box(bone, name + "_corniche", x - w / 2 - 0.04, h, z - d / 2 - 0.02, x + w / 2 + 0.04, h + 0.08, z + d / 2 + 0.04,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=frame)
        return frame
    """Bibliotheque de bois sombre : montants, dessus a corniche, fond, rayons, rangees de livres (dos peints), un
    parchemin couche ; tournee de yaw (face avant vers +z avant rotation) ; frame = repere (renversee)."""
    x, z = c
    fr = frame or Frame((x, 0.0, z), rot(y=yaw))
    t = 0.06
    m.box(bone, name + "_fond", x - w / 2 + t, 0.0, z - d / 2, x + w / 2 - t, h, z - d / 2 + 0.03,
          {"all": "planks_dk_v", "-y": None if frame is None else "planks_dk_v"}, frame=fr)
    for i, sx in enumerate((-1, 1)):
        m.box(bone, "%s_montant_%d" % (name, i), x + sx * w / 2 - (t if sx > 0 else 0), 0.0, z - d / 2,
              x + sx * w / 2 + (0 if sx > 0 else t), h, z + d / 2, {"all": "planks_dk_v", "-y": None if frame is None else "end"},
              frame=fr)
    m.box(bone, name + "_corniche", x - w / 2 - 0.04, h, z - d / 2 - 0.02, x + w / 2 + 0.04, h + 0.08, z + d / 2 + 0.04,
          {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=fr)
    gap = (h - 0.12) / shelves
    for k in range(shelves + 1):
        y = 0.04 + k * gap
        m.box(bone, "%s_rayon_%d" % (name, k), x - w / 2 + t, y, z - d / 2 + 0.03, x + w / 2 - t, y + 0.05, z + d / 2,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=fr)
        if k < shelves:
            hb = gap * (0.78 if k % 2 else 0.7)
            x1 = x + w / 2 - t - (0.18 if k == 1 else 0.02)
            m.box(bone, "%s_livres_%d" % (name, k), x - w / 2 + t + 0.02, y + 0.05, z - d / 2 + 0.06, x1, y + 0.05 + hb,
                  z + d / 2 - 0.05, {"all": "leather", "+z": "books", "-z": "books", "+y": "paper"}, frame=fr)
    return fr


def easel(m, bone, name, c, yaw=0.0, h=1.75, w=1.1, back=(-29.0, 0.1)):
    """Chevalet de cartes : trois pieds, tablette, grand panneau portant une carte epinglee."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        for i, sx in enumerate((-1, 1)):
            m.box(bone, "%s_pied_%d" % (name, i), x + sx * 0.42 - 0.035, 0.0, z - 0.035, x + sx * 0.42 + 0.035, h,
                  z + 0.035, {"all": "planks_dk_v", "-y": None}, frame=Frame((x + sx * 0.42, 0.0, z), rot(z=-sx * 6), fr))
        m.box(bone, name + "_pied_ar", x - 0.035, 0.0, z - 0.035, x + 0.035, h - back[1], z + 0.035,
              {"all": "planks_dk_v", "-y": None}, frame=Frame((x, 0.0, z), rot(x=back[0]), fr))
        m.box(bone, name + "_tablette", x - w / 2 - 0.02, 0.6, z + 0.03, x + w / 2 + 0.02, 0.66, z + 0.15,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=fr)
        m.box(bone, name + "_panneau", x - w / 2, 0.625, z + 0.04, x + w / 2, 0.66 + w * 0.68, z + 0.08,
              {"all": "planks_dk", "+z": "map_big"}, frame=fr)
        for i, (px, py) in enumerate(((-0.45, 1.33), (0.45, 1.33), (-0.45, 0.72), (0.45, 0.72))):
            m.box(bone, "%s_punaise_%d" % (name, i), x + px - 0.02, py - 0.02, z + 0.08, x + px + 0.02, py + 0.02, z + 0.1,
                  "brass", frame=fr)
    ground_prop(m, name)
    return fr


def chandelier(m, bone, name, c, y, r, k0, n=4, chain=0.5, phase=45.0, skip=(), mast_w=0.2):
    """Lustre de fer autour du mat : anneau (n traverses), collier de fer sur le mat, n chainettes (os detail) de
    l'anneau au collier, n lanternes suspendues aux angles de l'anneau (os sway_k0.. sway_k0+n-1). Renvoie les
    centres lumineux (None pour une lanterne absente)."""
    x, z = c
    pts = []
    yc = y + 0.75
    m.box(bone, name + "_collier", x - mast_w / 2 - 0.035, yc - 0.05, z - mast_w / 2 - 0.035, x + mast_w / 2 + 0.035,
          yc + 0.05, z + mast_w / 2 + 0.035, "iron_s")
    for i in range(n):
        a0 = math.radians(phase + 360.0 * i / n)
        a1 = math.radians(phase + 360.0 * (i + 1) / n)
        p0 = np.array([x + r * math.cos(a0), y, z + r * math.sin(a0)])
        p1 = np.array([x + r * math.cos(a1), y, z + r * math.sin(a1)])
        rod(m, bone, "%s_anneau_%d" % (name, i), p0, p1, w=0.07, mat="iron_s", end="iron_s")
        top = np.array([x + (mast_w / 2 + 0.03) * math.cos(a0), yc - 0.03, z + (mast_w / 2 + 0.03) * math.sin(a0)])
        chain_line(m, m.detail, "%s_chainette_%d" % (name, i), tuple(p0 + np.array([0, 0.035, 0])), tuple(top), sag=0.0)
        if i in skip:
            m.box(bone, "%s_tige_%d" % (name, i), p0[0] - P / 2, y - chain, p0[2] - P / 2, p0[0] + P / 2, y,
                  p0[2] + P / 2, "iron")
            pts.append(None)
            continue
        pts.append(lantern(m, bone, "%s_lanterne_%d" % (name, i), tuple(p0), k0 + i, scale=1.05, hang=True,
                           chain=chain))
    return pts


def armour_stand(m, bone, name, c, yaw=0.0):
    """Mannequin d'armure : poteau sur croix, epaules, cuirasse d'acier, heaume."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name, x - 0.04, 0.0, z - 0.04, x + 0.04, 1.35, z + 0.04, {"all": "planks_dk_v", "-y": None}, frame=fr)
        m.box(bone, name + "_croix", x - 0.25, 0.0, z - 0.06, x + 0.25, 0.07, z + 0.06, {"all": "planks_dk", "-y": None},
              frame=fr)
        m.box(bone, name + "_epaules", x - 0.3, 1.18, z - 0.05, x + 0.3, 1.26, z + 0.05, "planks_dk", frame=fr)
        m.box(bone, name + "_cuirasse", x - 0.2, 0.72, z - 0.12, x + 0.2, 1.22, z + 0.12,
              {"all": "steel_s", "+z": "helm_side"}, frame=fr)
        m.box(bone, name + "_spalliere_g", x - 0.33, 1.08, z - 0.13, x - 0.17, 1.27, z + 0.13, "steel_s", frame=fr)
        m.box(bone, name + "_spalliere_d", x + 0.17, 1.08, z - 0.13, x + 0.33, 1.27, z + 0.13, "steel_s", frame=fr)
        m.box(bone, name + "_ceinture", x - 0.21, 0.72, z - 0.13, x + 0.21, 0.79, z + 0.13, "leather", frame=fr)
    helmet(m, bone, name + "_heaume", (x, 1.36, z), 0.15, 0.24, frame=fr)
    return fr


def lying_sword(m, bone, name, c, yaw=0.0):
    """Epee abandonnee couchee au sol (legerement de biais) : lame d'acier, garde de laiton, fusee de cuir, pommeau."""
    x, z = c
    fr = Frame((x, 0.0, z), rot(y=yaw) @ rot(x=3.0))
    with m.prop(name):
        m.box(bone, name + "_lame", x - 0.45, 0.02, z - 0.035, x + 0.32, 0.045, z + 0.035,
              {"all": "steel_s", "+y": "blade", "-y": "blade"}, frame=fr)
        m.box(bone, name + "_garde", x + 0.32, 0.01, z - 0.13, x + 0.36, 0.06, z + 0.13, "brass", frame=fr)
        m.box(bone, name + "_fusee", x + 0.36, 0.018, z - 0.025, x + 0.52, 0.05, z + 0.025, "leather", frame=fr)
        m.box(bone, name + "_pommeau", x + 0.52, 0.01, z - 0.04, x + 0.58, 0.06, z + 0.04, "brass", frame=fr)
    ground_prop(m, name)


def plank_debris(m, bone, name, c, L, yaw, tilt=0.0, w=0.12, th=0.05, mat="planks_dk"):
    """Planche / poutre brisee posee au sol (ou appuyee : tilt), bouts eclates."""
    x, y, z = c
    m.box(bone, name, x - L / 2, y, z - w / 2, x + L / 2, y + th, z + w / 2, {"all": mat, "+x": "end", "-x": "end"},
          rot=rot(y=yaw, z=tilt + 3.0, x=2.0))


def mc_yaw(dx, dz):
    """Lacet Minecraft (0 = +z, 90 = -x, 180 = -z, 270 = +x) de la direction (dx, dz)."""
    return round(math.degrees(math.atan2(-dx, dz)) % 360.0, 1)


def face_centre_yaw(a_deg):
    """Lacet propre (rot y) d'un meuble pose contre la paroi d'un pavillon a l'angle a (x = cos a, z = sin a) : son
    +z local (face avant) regarde le centre, son +x local suit la tangente."""
    return -(a_deg + 90.0)


def polar(r, a_deg, c=(0.0, 0.0)):
    a = math.radians(a_deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def canopy_bed(m, bone, name, c, yaw=0.0, L=2.1, W=1.3, Hp=2.3, head=1, canopy=True, dmg=False, frame=None):
    """Lit a baldaquin de l'officier (axe long = x local, tete du cote head = +1 / -1) : cadre et colonnes de bois
    sombre a pommeaux dores, tete de lit haute, pied bas, matelas et oreillers de lin, couverture de la faction a galon
    dore (et drap rabattu), pans lateraux, ciel de lit en tissu principal a lambrequins dores, rideaux retrousses a la
    tete ; dmg = colonne du pied brisee, lambrequins dechires, rideau dechire. Renvoie (centre du dessus du matelas,
    lacet Minecraft pied -> tete)."""
    x, z = c
    fr = frame or Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name + "_cadre", x - L / 2, 0.14, z - W / 2, x + L / 2, 0.36, z + W / 2,
              {"all": "planks_dk", "+x": "planks_dk_v", "-x": "planks_dk_v"}, frame=fr)
        t = 0.1
        for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            at_head = sx == head
            hp = (Hp if canopy else 1.2) if at_head else 0.95
            if dmg and not at_head and sz > 0:
                hp = 0.62
            px, pz = x + sx * (L / 2 - t / 2), z + sz * (W / 2 - t / 2)
            m.box(bone, "%s_colonne_%d" % (name, i), px - t / 2, 0.0, pz - t / 2, px + t / 2, hp, pz + t / 2,
                  {"all": "planks_dk_v", "-y": None if frame is None else "end"}, frame=fr)
            if not (dmg and not at_head and sz > 0):
                m.box(bone, "%s_pommeau_%d" % (name, i), px - 0.065, hp, pz - 0.065, px + 0.065, hp + 0.09, pz + 0.065,
                      "gold", frame=fr)
            else:
                m.box(bone, "%s_eclat_%d" % (name, i), px - 0.04, hp, pz - 0.03, px + 0.02, hp + 0.12, pz + 0.04, "end",
                      frame=fr)
        hx = x + head * (L / 2 - t - 0.03)
        htop = Hp if canopy else 1.12
        m.box(bone, name + "_tete", hx - 0.03, 0.36, z - W / 2 + t, hx + 0.03, htop, z + W / 2 - t,
              {"all": "planks_dk", "+y": "end"}, frame=fr)
        if canopy:
            m.box(bone, name + "_tete_tissu", hx - head * 0.06, 1.1, z - W / 2 + t + 0.06, hx - head * 0.03, htop - 0.2,
                  z + W / 2 - t - 0.06, "fabric", frame=fr)
        m.box(bone, name + "_tete_galon", hx - 0.045, 0.95, z - W / 2 + t + 0.02, hx + 0.045, 1.02, z + W / 2 - t - 0.02,
              "gold", frame=fr)
        fx = x - head * (L / 2 - t - 0.03)
        m.box(bone, name + "_pied", fx - 0.03, 0.36, z - W / 2 + t, fx + 0.03, 0.66, z + W / 2 - t,
              {"all": "planks_dk", "+y": "end"}, frame=fr)
        m.box(bone, name + "_matelas", x - L / 2 + t + 0.06, 0.36, z - W / 2 + 0.07, x + L / 2 - t - 0.06, 0.55,
              z + W / 2 - 0.07, "linen", frame=fr)
        m.box(bone, name + "_couverture", x - L / 2 + t + 0.07, 0.553, z - W / 2 + 0.05, x + L / 2 - t - 0.07, 0.553,
              z + W / 2 - 0.05, "cut_cover", plane=1, frame=fr, flip=head < 0)
        for sz in (-1, 1):
            m.box(bone, "%s_pan_%d" % (name, sz > 0), x - L / 2 + t + 0.07, 0.3, z + sz * (W / 2 - 0.045),
                  x + L / 2 - t - 0.07, 0.552, z + sz * (W / 2 - 0.045), "fabric", plane=2, frame=fr)
        for k, sz in enumerate((-1, 1)):
            px = x + head * (L / 2 - t - 0.3)
            m.box(bone, "%s_oreiller_%d" % (name, k), px - 0.17, 0.555, z + sz * 0.27 - 0.22, px + 0.17, 0.66,
                  z + sz * 0.27 + 0.22, "linen", frame=fr)
        if canopy:
            # ciel de lit (a la duchesse : moitie tete) : toile rayee tendue et sa doublure sombre, lambrequins dores
            xh, xm = x + head * L / 2, x
            xa, xb = min(xh, xm), max(xh, xm)
            m.box(bone, name + "_ciel", xa + 0.01, Hp - 0.015, z - W / 2 + 0.01, xb - 0.01, Hp - 0.015,
                  z + W / 2 - 0.01, "cut_roof", plane=1, frame=fr)
            m.box(bone, name + "_ciel_dessous", xa + 0.01, Hp - 0.05, z - W / 2 + 0.01, xb - 0.01,
                  Hp - 0.05, z + W / 2 - 0.01, "cut_roof_in", plane=1, frame=fr)
            va, vb = ("cut_val_gda", "cut_val_gdb") if dmg else ("cut_val_ga", "cut_val_gb")
            for sz in (-1, 1):
                m.box(bone, "%s_lambrequin_%d" % (name, sz > 0), xa - 0.02, Hp - 0.3, z + sz * (W / 2 + 0.02),
                      xb + 0.02, Hp - 0.01, z + sz * (W / 2 + 0.02), va if sz > 0 else vb, plane=2, frame=fr)
            m.box(bone, name + "_lambrequin_pied", xm - head * 0.02, Hp - 0.3, z - W / 2 - 0.02,
                  xm - head * 0.02, Hp - 0.01, z + W / 2 + 0.02, vb, plane=0, frame=fr)
            for k, sz in enumerate((-1, 1)):
                x0 = x + head * (L / 2 - 0.02)
                x1 = x0 - head * 0.5
                cur = "cut_curtain_free_d" if (dmg and k == 0) else "cut_curtain"
                m.box(bone, "%s_rideau_%d" % (name, k), min(x0, x1), 0.42, z + sz * (W / 2 + 0.04), max(x0, x1), Hp - 0.28,
                      z + sz * (W / 2 + 0.04), cur, plane=2, frame=fr, flip=(head > 0) != (sz > 0))
    top = fr.apply((x, 0.56, z))
    hd = fr.Rw() @ np.array([head, 0.0, 0.0])
    return tuple(top), mc_yaw(hd[0], hd[2])


def writing_desk(m, bone, name, c, yaw=0.0, w=1.4, d=0.72, h=0.8, items=True, frame=None):
    """Bureau de l'officier : plateau de bois sombre a chant dore, deux caissons a tiroirs, panneau de fond ; dessus :
    carte, livre ouvert, encrier et plume, parchemin, bougie (renvoie le repere et la position de la bougie)."""
    x, z = c
    fr = frame or Frame((x, 0.0, z), rot(y=yaw))
    with m.prop(name):
        m.box(bone, name + "_plateau", x - w / 2, h - 0.07, z - d / 2, x + w / 2, h, z + d / 2,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=fr)
        m.box(bone, name + "_galon", x - w / 2 + 0.03, h - 0.1, z + d / 2 - 0.045, x + w / 2 - 0.03, h - 0.07,
              z + d / 2 - 0.015, "gold", frame=fr)
        for k, sx in enumerate((-1, 1)):
            cx = x + sx * (w / 2 - 0.22)
            m.box(bone, "%s_caisson_%d" % (name, k), cx - 0.19, 0.0, z - d / 2 + 0.05, cx + 0.19, h - 0.07, z + d / 2 - 0.06,
                  {"all": "planks_dk_v", "+z": "chest_front", "-z": "chest_front", "-y": None if frame is None else "end"},
                  frame=fr)
        m.box(bone, name + "_fond", x - w / 2 + 0.42, 0.25, z - d / 2 + 0.06, x + w / 2 - 0.42, h - 0.07, z - d / 2 + 0.1,
              "planks_dk_v", frame=fr)
    cpos = None
    if items:
        yt = h + 0.002
        with m.prop(name + "_carte"):
            m.box(bone, name + "_carte", x - 0.42, yt, z - 0.25, x + 0.18, yt + 0.01, z + 0.18,
                  {"all": "paper", "+y": "map", "-y": None}, frame=Frame((x, yt, z), rot(y=6), fr))
        with m.prop(name + "_livre"):
            m.box(bone, name + "_livre", x + 0.25, yt, z - 0.12, x + 0.55, yt + 0.035, z + 0.12,
                  {"all": "paper", "-y": "leather", "+x": "leather"}, frame=Frame((x, yt, z), rot(y=-10), fr))
        with m.prop(name + "_encrier"):
            m.box(bone, name + "_encrier", x + 0.36, yt, z + 0.2, x + 0.44, yt + 0.07, z + 0.28, {"all": "iron", "+y": "end"},
                  frame=fr)
        cpos = tuple(fr.apply((x - 0.55, yt, z - 0.2)))
    return fr, cpos


def pedestal_table(m, bone, name, c, r=0.32, h=0.72):
    """Gueridon : plateau octogonal (deux boites croisees), fut, pied en croix."""
    x, z = c
    with m.prop(name):
        m.box(bone, name + "_plateau", x - r, h - 0.05, z - r * 0.6, x + r, h, z + r * 0.6, {"all": "planks_dk", "+x": "end",
              "-x": "end"})
        m.box(bone, name + "_plateau_x", x - r * 0.6, h - 0.045, z - r, x + r * 0.6, h - 0.005, z + r, {"all": "planks_dk",
              "+z": "end", "-z": "end"})
        m.box(bone, name + "_fut", x - 0.05, 0.06, z - 0.05, x + 0.05, h - 0.05, z + 0.05, "planks_dk_v")
        m.box(bone, name + "_pied_x", x - r * 0.8, 0.0, z - 0.05, x + r * 0.8, 0.06, z + 0.05, {"all": "planks_dk", "-y": None})
        m.box(bone, name + "_pied_z", x - 0.05, 0.0, z - r * 0.8, x + 0.05, 0.06, z + r * 0.8, {"all": "planks_dk", "-y": None})


# ---------------------------------------------------------------- teinte des variantes de faction (apercus, icones)
def _emblem_img(shape, col, edge=(30, 20, 12)):
    """Blason GENERIQUE provisoire 32 x 32 (section E : croix, chevron, etoile, tour, soleil, vague, couronne) dans la
    couleur du galon, contour sombre ; fond transparent. Sert aux apercus et aux icones seulement."""
    S = 32
    a = np.zeros((S, S), bool)
    yy, xx = np.mgrid[0:S, 0:S] + 0.5
    cx = cy = S / 2
    if shape == "croix":
        a = ((abs(xx - cx) < 3.5) & (abs(yy - cy) < 12)) | ((abs(yy - cy + 2) < 3.5) & (abs(xx - cx) < 10))
    elif shape == "chevron":
        d = yy - (8 + abs(xx - cx) * 0.9)
        a = (d > 0) & (d < 7) & (abs(xx - cx) < 13)
    elif shape == "etoile":
        ang = np.arctan2(yy - cy, xx - cx) + np.pi / 2
        r = np.hypot(xx - cx, yy - cy)
        lim = 5.5 + 7.5 * np.abs(np.cos(ang * 5 / 2)) ** 3
        a = r < lim
    elif shape == "tour":
        a = (abs(xx - cx) < 6) & (yy > 10) & (yy < 27)
        a |= (abs(xx - cx) < 8) & (yy > 6) & (yy < 12) & (((xx - cx + 8) // 4) % 2 == 0)
        a |= (abs(xx - cx) < 9) & (yy >= 25) & (yy < 28)
        a &= ~((abs(xx - cx) < 2) & (yy > 20) & (yy < 27))
    elif shape == "soleil":
        r = np.hypot(xx - cx, yy - cy)
        ang = np.arctan2(yy - cy, xx - cx)
        a = (r < 6.5) | ((r < 13) & (np.cos(ang * 8) > 0.55))
    elif shape == "vague":
        for k in range(3):
            y0 = 9 + k * 7
            a |= (abs(yy - (y0 + 2.5 * np.sin((xx - 2) * 0.55))) < 1.8) & (xx > 3) & (xx < 29)
    elif shape == "couronne":
        a = (abs(xx - cx) < 11) & (yy > 18) & (yy < 25)
        for px in (cx - 9, cx, cx + 9):
            a |= (yy <= 18) & (yy > 8 + 0.0) & (abs(xx - px) < (18 - yy) * 0.45 + 0.8)
    out = np.zeros((S, S, 4), np.uint8)
    edge_m = np.zeros_like(a)
    edge_m[1:, :] |= a[:-1, :]
    edge_m[:-1, :] |= a[1:, :]
    edge_m[:, 1:] |= a[:, :-1]
    edge_m[:, :-1] |= a[:, 1:]
    edge_m &= ~a
    c = np.array(rgb(col), float)
    shade_ = np.clip(1.15 - (yy / S) * 0.35, 0.7, 1.15)[..., None]
    out[a, :3] = np.clip(c * shade_, 0, 255)[a].astype(np.uint8)
    out[a, 3] = 255
    out[edge_m, :3] = edge
    out[edge_m, 3] = 255
    return out


def tint(A, fac):
    """Atlas d'apercu d'une variante de faction : formule du client (cf. en-tete) appliquee a l'atlas gris et au
    masque, blason generique de la section E dans les emplacements."""
    main, sec, trim, shape = FACTION_PAL[fac]
    g = A.arr["faction"].astype(float)
    m = A.mask
    out = g.copy()
    cols = {MASK_COLORS["main"]: main, MASK_COLORS["sec"]: sec, MASK_COLORS["trim"]: trim, MASK_COLORS["emblem"]: main}
    for mc, col in cols.items():
        sel = np.all(m[..., :3] == mc, axis=-1)
        out[sel, :3] = np.clip(np.array(rgb(col), float) * g[sel, :3] / GREY_REF, 0, 255)
    em = _emblem_img(shape, trim)
    for (u0, v0, u1, v1) in A.slots:
        w, h = u1 - u0, v1 - v0
        e = np.asarray(Image.fromarray(em).resize((w, h), Image.NEAREST)).astype(float)
        sub = out[v0:v1, u0:u1]
        sel = (e[..., 3] > 0) & np.all(m[v0:v1, u0:u1, :3] == MASK_COLORS["emblem"], axis=-1)
        sub[sel, :3] = np.clip(e[sel, :3] * g[v0:v1, u0:u1][sel, :3] / GREY_REF, 0, 255)
    return out.astype(np.uint8)


def all_texs(A):
    t = {v: A.arr[v] for v in VARIANTS}
    for fac in FACTIONS:
        t[fac] = tint(A, fac)
    return t


# ---------------------------------------------------------------- simulation de marche et hauteur libre
WQ = 8                    # voxels par bloc
W_FOOT = 5                # 0,625 bloc
W_HEAD = 15               # 1,875 bloc
W_STEP = 4                # marche montee de 0,5 bloc


def _vox(colliders, ext, margin=1.5):
    lo = np.array([ext[0] - margin, 0.0, ext[2] - margin])
    hi = np.array([ext[3] + margin, max(ext[4], 3.0) + 1.0, ext[5] + margin])
    sh = np.ceil((hi - lo) * WQ).astype(int)
    S = np.zeros(sh, bool)
    for b in colliders:
        a = np.floor((np.array(b[:3]) - lo) * WQ + 1e-6).astype(int)
        c = np.ceil((np.array(b[3:]) - lo) * WQ - 1e-6).astype(int)
        a, c = np.maximum(a, 0), np.minimum(c, sh)
        if (c > a).all():
            S[a[0]:c[0], a[1]:c[1], a[2]:c[2]] = True
    return S, lo


def _stand(S):
    X, Y, Z = S.shape
    occ = np.zeros((X - W_FOOT + 1, Y, Z - W_FOOT + 1), bool)
    for dx in range(W_FOOT):
        for dz in range(W_FOOT):
            occ |= S[dx:X - W_FOOT + 1 + dx, :, dz:Z - W_FOOT + 1 + dz]
    clear = np.ones_like(occ)
    for dy in range(W_HEAD):
        sh = np.zeros_like(occ)
        sh[:, :Y - dy, :] = occ[:, dy:, :]
        clear &= ~sh
    sup = np.zeros_like(occ)
    sup[:, 1:, :] = occ[:, :-1, :]
    sup[:, 0, :] = True
    return clear & sup, clear


def _bfs(stand, clear):
    from collections import deque
    X, Y, Z = stand.shape
    seen = np.zeros_like(stand)
    dq = deque()
    for x in range(X):
        for z in (0, Z - 1):
            if stand[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    for z in range(Z):
        for x in (0, X - 1):
            if stand[x, 0, z] and not seen[x, 0, z]:
                seen[x, 0, z] = True
                dq.append((x, 0, z))
    while dq:
        x, y, z = dq.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < X and 0 <= nz < Z):
                continue
            for ny in range(min(Y - 1, y + W_STEP), -1, -1):
                if ny > y and not clear[x, ny, z]:
                    continue
                if stand[nx, ny, nz] and not seen[nx, ny, nz]:
                    if ny < y and not all(clear[nx, k, nz] for k in range(ny, y + 1)):
                        continue
                    seen[nx, ny, nz] = True
                    dq.append((nx, ny, nz))
    return seen


def _cell(lo, p):
    """Indice (x, z) de la case dont le joueur est centre en p (coin bas du pied)."""
    return (int(math.floor((p[0] - lo[0]) * WQ)) - W_FOOT // 2, int(math.floor((p[2] - lo[2]) * WQ)) - W_FOOT // 2)


def _pip(poly, pts):
    """Points (N x 2) dans le polygone poly [(x, z)] (lancer de rayon, sans dependance)."""
    poly = np.asarray(poly, float)
    x, z = pts[:, 0], pts[:, 1]
    inside = np.zeros(len(pts), bool)
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        cond = (z0 > z) != (z1 > z)
        xi = x0 + (z - z0) * (x1 - x0) / np.where(z1 - z0 == 0, 1e-12, z1 - z0)
        inside ^= cond & (x < xi)
    return inside


def _edt(free):
    """Distance euclidienne (en cases) de chaque case libre a la case non libre la plus proche."""
    obs = np.argwhere(~free)
    out = np.zeros(free.shape)
    cells = np.argwhere(free)
    if not len(obs):
        out[free] = 1e9
        return out
    for k in range(0, len(cells), 2048):
        c = cells[k:k + 2048]
        d = np.sqrt(((c[:, None, :] - obs[None, :, :]) ** 2).sum(-1)).min(1)
        out[c[:, 0], c[:, 1]] = d
    return out


def _labels(mask):
    """Composantes connexes (4-voisinage) d'un masque 2D : tableau d'etiquettes (0 = hors masque)."""
    from collections import deque
    lab = np.zeros(mask.shape, int)
    n = 0
    X, Z = mask.shape
    for x0, z0 in np.argwhere(mask):
        if lab[x0, z0]:
            continue
        n += 1
        lab[x0, z0] = n
        dq = deque([(x0, z0)])
        while dq:
            x, z = dq.popleft()
            for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if 0 <= nx < X and 0 <= nz < Z and mask[nx, nz] and not lab[nx, nz]:
                    lab[nx, nz] = n
                    dq.append((nx, nz))
    return lab


def _ring_width(free2d, inside, centre_mask, step=1):
    """Plus grande largeur 2t d'un couloir FERME autour de centre_mask (table, mat) : t max tel que les cases libres a
    distance >= t de tout obstacle separent centre_mask de l'exterieur de inside."""
    dist = _edt(free2d & inside) / WQ
    best = 0.0
    for t in np.arange(0.3, 2.01, 0.05):
        corridor = dist >= t
        lab = _labels(~corridor)
        ids = set(np.unique(lab[centre_mask])) - {0}
        outside = set(np.unique(lab[~inside])) - {0}
        if ids and not (ids & outside):
            best = t
        else:
            break
    return 2 * best


def walk_check(colliders, ext, inside_poly, targets, centre_box=None, name="", img_path=None):
    """Simulation de marche (joueur 0,6 x 1,8, marche 0,5, depart : tout le pourtour exterieur) sur les colliders :
    targets = [(label, (x, y, z), kind)] avec kind "stand" (le point lui-meme doit etre atteignable debout : PNJ,
    tour de la table) ou "near" (une case atteignable a moins de 1,1 bloc : siege, lit). inside_poly = polygone (x, z)
    de l'interieur (parois) : largeur du couloir ferme autour de centre_box (table / mat) et part atteignable du sol
    interieur. Renvoie un rapport (et ecrit une image vue de dessus)."""
    S, lo = _vox(colliders, ext)
    stand, clear = _stand(S)
    seen = _bfs(stand, clear)
    X, Y, Z = stand.shape
    ground = seen[:, 0, :]
    xs = lo[0] + (np.arange(X) + W_FOOT / 2) / WQ
    zs = lo[2] + (np.arange(Z) + W_FOOT / 2) / WQ
    XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
    inside = _pip(inside_poly, np.c_[XX.ravel(), ZZ.ravel()]).reshape(XX.shape)
    floor_ok = stand[:, 0, :] & inside
    rep = {"name": name, "inside_cells": int(inside.sum()), "inside_reach": int((ground & inside).sum()),
           "inside_stand": int(floor_ok.sum()), "targets": []}
    for label, p, kind in targets:
        i, k = _cell(lo, p)
        if kind == "stand":
            ok = 0 <= i < X and 0 <= k < Z and bool(seen[i, :, k].any())
        else:
            r = int(1.1 * WQ)
            sub = seen[max(0, i - r):i + r + 1, :, max(0, k - r):k + r + 1].any(axis=1)
            ok = bool(sub.any())
        rep["targets"].append((label, kind, ok))
    # couloir ferme autour de la table / du mat (obstacles : colliders sous 1,8 bloc + exterieur des parois)
    occ2 = S[:, :W_HEAD, :].any(axis=1)
    # largeur des allees : obstacles = cases dont le CENTRE est dans un collider qui monte au-dessus de 0,2 bloc et
    # commence sous 1,8 (les boites ne sont pas elargies a la grille : mesure exacte a 1/8 de bloc pres)
    occc = np.zeros_like(inside)
    for b in colliders:
        if b[1] < 1.8 and b[4] > 0.2:
            occc |= (XX >= b[0]) & (XX <= b[3]) & (ZZ >= b[2]) & (ZZ <= b[5])
    free2d = ~occc
    if centre_box is not None:
        cm = (XX >= centre_box[0]) & (XX <= centre_box[2]) & (ZZ >= centre_box[1]) & (ZZ <= centre_box[3])
        rep["ring"] = _ring_width(free2d, inside, cm)
    else:
        rep["ring"] = None
    n_ok = sum(1 for t in rep["targets"] if t[2])
    rep["ok"] = n_ok == len(rep["targets"])
    print("  MARCHE %s : interieur atteignable %d / %d cases debout (%.0f %%), cibles %d / %d%s" % (
        name, int((ground & inside).sum()), int(floor_ok.sum()), 100.0 * (ground & inside).sum() / max(1, floor_ok.sum()),
        n_ok, len(rep["targets"]), "" if rep["ring"] is None else ", couloir ferme autour du centre %.2f bloc" % rep["ring"]))
    for label, kind, ok in rep["targets"]:
        if not ok:
            print("     INACCESSIBLE : %s (%s)" % (label, kind))
    if img_path:
        sc = 6
        im = np.zeros((Z, X, 3), np.uint8) + 24
        im[inside.T] = (44, 40, 36)
        occ_img = occ2[W_FOOT // 2:W_FOOT // 2 + X, W_FOOT // 2:W_FOOT // 2 + Z].T
        im[(stand[:, 0, :] & ~ground).T] = (150, 40, 40)
        im[ground.T & ~inside.T] = (40, 90, 40)
        im[(ground & inside).T] = (70, 170, 70)
        im[occ_img] = (150, 140, 120)
        img = Image.fromarray(im).resize((X * sc, Z * sc), Image.NEAREST)
        dr = ImageDraw.Draw(img)
        colk = {"seat": (60, 140, 255), "bed": (200, 80, 220), "npc": (255, 220, 40), "table": (40, 230, 230)}
        for label, p, kind in targets:
            px, pz = (p[0] - lo[0]) * WQ * sc, (p[2] - lo[2]) * WQ * sc
            c = colk.get(label.split(":")[0], (255, 255, 255))
            dr.ellipse((px - 5, pz - 5, px + 5, pz + 5), outline=c, width=2)
        pts = [((x - lo[0]) * WQ * sc, (z - lo[2]) * WQ * sc) for x, z in inside_poly]
        dr.line(pts + [pts[0]], fill=(230, 200, 120), width=1)
        dr.text((6, 4), "%s  cibles %d/%d  couloir %s  (vert = atteignable, rouge = debout mais isole, beige = colliders)"
                % (name, n_ok, len(rep["targets"]), "-" if rep["ring"] is None else "%.2f" % rep["ring"]),
                fill=(255, 255, 255))
        img.save(img_path)
        rep["img"] = img_path
    return rep


def headroom(model, inside_poly, colliders, ext, ymin=1.0, skip_xz=()):
    """Hauteur libre au-dessus des cases de sol interieures atteignables (la face la plus basse au-dessus de ymin a
    l'aplomb du centre de la case), hors cases sous un collider (meubles). skip_xz = rectangles (x0, z0, x1, z1)
    exclus (dessus de table : lanternes au-dessus du mobilier). Renvoie (min, 5e centile, carte)."""
    S, lo = _vox(colliders, ext)
    stand, clear = _stand(S)
    seen = _bfs(stand, clear)
    g = 0.25
    xs = np.arange(min(p[0] for p in inside_poly) + g / 2, max(p[0] for p in inside_poly), g)
    zs = np.arange(min(p[1] for p in inside_poly) + g / 2, max(p[1] for p in inside_poly), g)
    XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
    pts = np.c_[XX.ravel(), ZZ.ravel()]
    ins = _pip(inside_poly, pts)
    ok = []
    for (x, z), i_ in zip(pts, ins):
        if not i_ or any(r[0] <= x <= r[2] and r[1] <= z <= r[3] for r in skip_xz):
            ok.append(False)
            continue
        i, k = _cell(lo, (x, 0, z))
        ok.append(bool(0 <= i < seen.shape[0] and 0 <= k < seen.shape[2] and seen[i, 0, k]))
    ok = np.array(ok)
    P_ = pts[ok]
    H = np.full(len(P_), 99.0)
    for f in DA.faces_of(model):
        c = np.asarray(f["corners"], float)
        if c[:, 1].max() < ymin:
            continue
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, cc = c[list(tri)]
            x0, x1 = min(a[0], b[0], cc[0]), max(a[0], b[0], cc[0])
            z0, z1 = min(a[2], b[2], cc[2]), max(a[2], b[2], cc[2])
            sel = np.nonzero((P_[:, 0] >= x0) & (P_[:, 0] <= x1) & (P_[:, 1] >= z0) & (P_[:, 1] <= z1))[0]
            if not len(sel):
                continue
            v0, v1 = np.array([b[0] - a[0], b[2] - a[2]]), np.array([cc[0] - a[0], cc[2] - a[2]])
            den = v0[0] * v1[1] - v0[1] * v1[0]
            if abs(den) < 1e-9:
                continue
            q = P_[sel] - np.array([a[0], a[2]])
            u = (q[:, 0] * v1[1] - q[:, 1] * v1[0]) / den
            w = (v0[0] * q[:, 1] - v0[1] * q[:, 0]) / den
            inn = (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
            y = a[1] + u * (b[1] - a[1]) + w * (cc[1] - a[1])
            yy = np.where(inn & (y >= ymin), y, 99.0)
            H[sel] = np.minimum(H[sel], yy)
    if not len(H):
        return None, None, None
    k = int(np.argmin(H))
    print("  hauteur libre minimale %.2f en (%.2f, %.2f)" % (H[k], P_[k, 0], P_[k, 1]))
    return float(H.min()), float(np.percentile(H, 5)), (P_, H)


# ---------------------------------------------------------------- rendus (planches)
def filtered(model, keep):
    """Copie du modele sans les cubes pour lesquels keep(element) est faux (coupes, vues interieures)."""
    import copy
    md = copy.deepcopy(model)
    drop = {e["uuid"] for e in md["elements"] if not keep(e)}
    md["elements"] = [e for e in md["elements"] if e["uuid"] not in drop]

    def walk(g):
        g["children"] = [walk(c) if isinstance(c, dict) else c for c in g["children"] if isinstance(c, dict) or c not in drop]
        return g
    md["outliner"] = [walk(g) for g in md["outliner"]]
    return md


def _label(im, text):
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, im.width, 14), fill=(18, 16, 20))
    dr.text((4, 2), text, fill=(240, 230, 210))
    return im


def board_states(models, name, texs, yaw=-25.0, pitch=24.0, zoom=0.62, cut=None, labels=()):
    """Planche d'un type : 3/4 de chaque etat (rouge) en grand, coupe interieure de chaque etat (toit et paroi avant
    otes : cut(element) = garder), vue de dessus de la coupe, vue de nuit."""
    W, H = 620, 440
    rows = []
    for st, model in models.items():
        cm = cam(model, yaw, pitch, zoom=zoom)
        a = _label(render(model, texs[REF_VARIANT], W, H, **cm), "%s %s : 3/4 avant" % (name, st))
        md = filtered(model, cut) if cut else model
        cm2 = cam(md, yaw + 8, 38, zoom=zoom * 0.95)
        b = _label(render(md, texs[REF_VARIANT], W, H, **cm2), "%s : coupe (toit et paroi avant otes)" % st)
        pts = np.vstack([f["corners"] for f in DA.faces_of(md)])
        lo, hi = pts.min(0), pts.max(0)
        c = (lo + hi) / 2
        span = max(hi[0] - lo[0], hi[2] - lo[2]) * 0.56
        d = _label(render(md, texs[REF_VARIANT], 440, H, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c), ortho=span),
                   "dessus (coupe)")
        rows.append((a, b, d))
    sh = Image.new("RGB", (W * 2 + 440 + 24, len(rows) * (H + 8) + 30), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 8), "%s  %s" % (name, " | ".join(labels)), fill=(240, 230, 210))
    for k, (a, b, d) in enumerate(rows):
        y = 26 + k * (H + 8)
        sh.paste(a, (8, y))
        sh.paste(b, (16 + W, y))
        sh.paste(d, (24 + 2 * W, y))
    out = os.path.join(OUT, "%s_etats.png" % name)
    os.makedirs(OUT, exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


def board_variants(model, name, texs, yaw=-25.0, pitch=22.0, zoom=0.62):
    """Les 13 variantes (6 couleurs + 7 factions teintees avec les palettes generiques de la section E) en 3/4."""
    Ws, Hs = 360, 270
    cm = cam(model, yaw, pitch, zoom=zoom)
    sh = Image.new("RGB", (5 * (Ws + 6) + 8, 3 * (Hs + 6) + 30), (18, 16, 20))
    ImageDraw.Draw(sh).text((8, 8), "%s : 13 variantes" % name, fill=(240, 230, 210))
    for k, v in enumerate(ALL_VARIANTS):
        im = _label(render(model, texs[v], Ws, Hs, **cm), v)
        sh.paste(im, (8 + (k % 5) * (Ws + 6), 26 + (k // 5) * (Hs + 6)))
    out = os.path.join(OUT, "%s_variantes.png" % name)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition d'un type (3 etats)
STATES = ("intacte", "endommagee", "detruite")


def _rnd(v, n=3):
    return [round(float(x), n) for x in v]


def common_extent(models):
    """Emprise commune (union des geometries, marge 0,05) de modeles Model (avant resolution : les ecarts du
    resolveur restent sous la marge)."""
    bounds = []
    for m in models:
        pts = np.vstack([f["corners"] for f in DA.faces_of(m.to_json(b""))])
        bounds.append((pts.min(0), pts.max(0)))
    lo = np.min([b[0] for b in bounds], axis=0)
    hi = np.max([b[1] for b in bounds], axis=0)
    pad = 0.06
    return [lo[0] - pad, 0.0, lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]


def finish_type(kind, builds, max_cubes=(900, 900, 900), yaw=-25.0, pitch=24.0, zoom=0.62, icon_zoom=0.66,
                cut=None, write=True, walk=True, jiggle=10, ext=None, boards=True):
    """builds = {etat: (modele, meta)} ; meta = {light, sources, required, seats, beds, npc, inside, centre}.
    Pour chaque etat : resolve + trous + lumiere cuite + .bbmodel (x2) ; puis l'EMPRISE COMMUNE (union des trois) ;
    39 descripteurs, 39 icones, audit des 7 atlas + masque, simulations de marche, planches."""
    A = atlas()
    names = {st: "bataille_tente_%s_%s" % (kind, st) for st in builds}
    models, reports = {}, {}
    bounds = []
    for st, (m, meta) in builds.items():
        m.resolve_all(verbose=False)
        clamp_props(m)
        fix_holes(m, verbose=False)
        clamp_props(m)
        jiggle_fast(m, passes=jiggle, verbose=True)
        clamp_props(m)
        jiggle_fast(m, passes=4, verbose=True)        # les enclaves que le resolveur / la remise au sol ont rouvertes
        clamp_props(m)
        if meta.get("sources"):
            bake(m, list(meta["sources"]), verbose=True)
        pngs = A.save(m.name if write else None)
        model = m.to_json(pngs[REF_VARIANT])
        models[st] = model
        pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
        bounds.append((pts.min(0), pts.max(0)))
    if ext is None:
        lo = np.min([b[0] for b in bounds], axis=0)
        hi = np.max([b[1] for b in bounds], axis=0)
        pad = 0.05
        ext = [lo[0] - pad, 0.0, lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad]
    texs = all_texs(A)
    for st, (m, meta) in builds.items():
        model = models[st]
        # le .bbmodel embarque l'atlas rouge FINAL (zones de lumiere cuite des autres etats a jour)
        if write:
            with open(A.path(REF_VARIANT), "rb") as f:
                model["textures"][0]["source"] = "data:image/png;base64," + base64.b64encode(f.read()).decode()
            for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % m.name), os.path.join(ROOT, "blockbench/%s.bbmodel" % m.name)):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    json.dump(model, f, separators=(",", ":"))
        extra = {"seats": [{"pos": _rnd(s[0]), "yaw": float(s[1])} for s in meta.get("seats", ())],
                 "beds": [{"pos": _rnd(b[0]), "yaw": float(b[1])} for b in meta.get("beds", ())],
                 "npc": [{"pos": _rnd(n[0]), "yaw": float(n[1]), "role": n[2]} for n in meta.get("npc", ())]}
        if write:
            for v in ALL_VARIANTS:
                fac = v in FACTIONS
                data = {"model": "models/entity/%s.bbmodel" % m.name,
                        "texture": "textures/entity/%s_%s.png" % (ATLAS, "faction" if fac else v),
                        "decor": None,
                        "extent": _rnd(ext),
                        "colliders": [_rnd(b) for b in m.colliders],
                        "light": int(max(0, min(15, meta.get("light", 0)))),
                        "group": GROUP,
                        "variant": v}
                data.update(extra)
                if fac:
                    data["faction"] = {"mask": "textures/entity/%s_masque.png" % ATLAS,
                                       "emblems": [list(s_) for s_ in A.slots]}
                p = os.path.join(ASSETS, "bataille/%s_%s.json" % (m.name, v))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    json.dump(data, f, indent=1)
                icon_png(model, texs[v], os.path.join(ASSETS, "textures/item/%s_%s.png" % (m.name, v)), yaw, pitch,
                         zoom=icon_zoom)
        print("%s: %d cubes, emprise commune %s (%.2f x %.2f x %.2f), %d colliders, light %d, sieges %d, lits %d, PNJ %d" % (
            m.name, len(model["elements"]), ["%.2f" % x for x in ext], ext[3] - ext[0], ext[4] - ext[1], ext[5] - ext[2],
            len(m.colliders), meta.get("light", 0), len(extra["seats"]), len(extra["beds"]), len(extra["npc"])))
        mc = max_cubes[STATES.index(st)] if st in STATES else 900
        rep = audit_all(model, {v: A.arr[v] for v in TINTED}, meta.get("required", ()), verbose=True, max_cubes=mc)
        rep["mask"] = mask_check(A)
        rep["defects"] += rep["mask"]
        rep["ext"] = ext
        rep["counts"] = (len(extra["seats"]), len(extra["beds"]), len(extra["npc"]))
        if walk and meta.get("inside"):
            tg = [("seat:%d" % i, s[0], "near") for i, s in enumerate(meta.get("seats", ()))]
            tg += [("bed:%d" % i, b[0], "near") for i, b in enumerate(meta.get("beds", ()))]
            tg += [("npc:%s" % n[2], n[0], "stand") for n in meta.get("npc", ())]
            tg += [("table:%d" % i, p, "stand") for i, p in enumerate(meta.get("ring_pts", ()))]
            rep["walk"] = walk_check(m.colliders, ext, meta["inside"], tg, meta.get("centre"), m.name,
                                     os.path.join(OUT, "%s_marche.png" % m.name))
            hm = headroom(model, meta["inside"], m.colliders, ext, skip_xz=meta.get("skip_head", ()))
            rep["headroom"] = hm[:2]
            if hm[0] is not None:
                print("  HAUTEUR LIBRE %s : min %.2f, 5e centile %.2f bloc" % (m.name, hm[0], hm[1]))
        reports[st] = rep
    if boards:
        board_states(models, "bataille_tente_%s" % kind, texs, yaw, pitch, zoom, cut,
                     labels=["%s %d cubes %d defauts" % (st, reports[st]["cubes"], reports[st]["defects"]) for st in models])
        if "intacte" in models:
            board_variants(models["intacte"], "bataille_tente_%s" % kind, texs, yaw, pitch - 2, zoom)
    return models, reports


def boards_from_disk(kind, cut=None, yaw=-25.0, pitch=24.0, zoom=0.62, labels=()):
    """Planches d'un type depuis les fichiers ecrits (les 3 etats, les 13 variantes) + reembarque l'atlas rouge final
    dans les .bbmodel du type."""
    A = atlas()
    for v in TINTED:
        A.arr[v] = np.array(Image.open(A.path(v)).convert("RGBA"))
    A.mask = np.array(Image.open(A.mask_path()).convert("RGBA"))
    texs = {v: A.arr[v] for v in VARIANTS}
    for fac in FACTIONS:
        texs[fac] = tint(A, fac)
    with open(A.path(REF_VARIANT), "rb") as f:
        src = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    models = {}
    for st in STATES:
        name = "bataille_tente_%s_%s" % (kind, st)
        p = os.path.join(ASSETS, "models/entity/%s.bbmodel" % name)
        with open(p) as f:
            models[st] = json.load(f)
        models[st]["textures"][0]["source"] = src
        for q in (p, os.path.join(ROOT, "blockbench/%s.bbmodel" % name)):
            with open(q, "w") as f:
                json.dump(models[st], f, separators=(",", ":"))
    board_states(models, "bataille_tente_%s" % kind, texs, yaw, pitch, zoom, cut, labels=labels)
    board_variants(models["intacte"], "bataille_tente_%s" % kind, texs, yaw, pitch - 2, zoom)
    return models


def mask_check(A):
    """Masque : couleurs pures seulement (rouge, vert, bleu, jaune, noir), opaque, meme taille que l'atlas ; atlas
    faction gris pur sur les texels masques. Renvoie le nombre de defauts."""
    m, f = A.mask, A.arr["faction"]          # tels qu'ecrits par save() (zones des autres modeles fusionnees)
    ok = np.zeros(m.shape[:2], bool)
    for c in list(MASK_COLORS.values()) + [(0, 0, 0)]:
        ok |= np.all(m[..., :3] == c, axis=-1)
    bad = int((~ok).sum()) + int((m[..., 3] != 255).sum())
    tinted = m[..., :3].max(-1) > 0
    grey_bad = int((tinted & ((f[..., 0] != f[..., 1]) | (f[..., 1] != f[..., 2]))).sum())
    if m.shape[:2] != f.shape[:2]:
        bad += 1
    print("  MASQUE : %d texels impurs, %d texels teintables non gris, %d emplacements de blason" % (bad, grey_bad, len(A.slots)))
    return bad + grey_bad


GENERATORS = ("tente_commandement", "tente_officier_141")


if __name__ == "__main__":
    import importlib
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = list(GENERATORS)
    total = 0
    for w in which:
        mod = importlib.import_module("generate_bataille_" + w)
        _models, reps = mod.main()
        for st, rep in reps.items():
            total += rep["defects"]
            print("  %-22s %-11s %3d cubes  %d defaut(s)" % (w, st, rep["cubes"], rep["defects"]))
    print("BATAILLE GROUPE M : DEFAUTS TOTAUX = %d" % total)
