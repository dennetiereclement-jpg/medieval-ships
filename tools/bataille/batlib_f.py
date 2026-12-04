"""Bibliotheque du GROUPE F des decorations « Champ de bataille & siege » (1.40.0, serie 2) : les trebuchets.

    bataille_trebuchet (V : 6 couleurs de banniere, ANIME : tir / retour), bataille_trebuchet_endommage,
    bataille_trebuchet_construction, et les elements modulaires bataille_grand_boulet, bataille_bobine_corde,
    bataille_contrepoids
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_f.py all)

Copie adaptee de tools/bataille/batlib_b.py (meme chaine : boites, plans, os tournes, materiaux peints, resolveur,
audit, rebouchage des trous, planche, icones, finish ; memes roues a rayons, poutres, chaines, cordes, caisses) avec
en plus les ANIMATIONS DECLENCHEES de la serie 2 (brief 1.40.0, section C) :

    import batlib_f as bf
    m = bf.Model("bataille_trebuchet")
    bras = m.bone("bras", pivot=axe, moving=True)          # os MOBILE (anime par une animation Blockbench)
    a = m.anim("tir", "hold", 3.5, events=[[0.0, "creak"], [0.35, "release"], [3.3, "impact", "fx_impact_0"]])
    a.key("bras", "rotation", t, bf.kf_rot(rx=-40.0))      # angles du MONDE (degres) -> convention Blockbench
    a.key("projectile", "position", t, bf.kf_pos((0, 2.0, 5.0)))   # decalage du MONDE (blocs) -> pixels Blockbench
    m.fx("fx_impact_0", (0, 0, 14))                         # point d'impact (os vide, hors etendue et audit)

Les os MOBILES (moving=True) sont traites comme des os animes par le resolveur (aucune face cachee par une boite
fixe : quand ils bougent rien ne se troue) ; ils peuvent etre imbriques (contrepoids dans le bras...). Les os
wave_ / sway_ (NecroRig) restent a la racine et fixes. Le .bbmodel recoit "animations" (format Blockbench lu par
BbModel : loop / length / animators par uuid d'os / keyframes lineaires) ; le descripteur recoit "anims"
({nom: {length, events}}). La planche montre en plus des IMAGES des animations (echantillonnees par
tools/preview.py bone_pose / build_mesh, la semantique de reference de BbModel) et un controle automatique :
rien sous le sol, aucune piece mobile qui traverse une piece fixe (hors articulations declarees).

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Pixel art Minecraft, 16 px/bloc. Materiaux "tile" plaques a 16 px par bloc sur
les coordonnees du monde (les boites voisines se raccordent) ; "stretch" = image etiree sur la face ; "cut" = image
a DECOUPES (alpha 0 / 255) reservee aux PLANS (banniere dechiree, herbes, mousse pendante).

ATLAS DU GROUPE : textures/entity/bataille_f_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seuls les TISSUS changent (banniere du trebuchet, chiffons) : teinte de base du contrat, ombres, taches, dechirures ;
embleme d'epees croisees or / creme (or fonce sur beige et blanc). Bois dore, fer, pierre, corde, mousse : identiques.
Les objets sans variante utilisent bataille_f_rouge.png.

QUALITE (audit() ci-dessous, ZERO defaut exige ; objet V : les 6 atlas) : paires de faces paralleles qui se
recouvrent a moins de 1/64 (deux sens), cubes < 1/64 (sauf PLANS : epaisseur 0, une seule face, nom cut_*), texels
alpha hors {0, 255}, faces pleines sur texels transparents (seuls les plans cut_* sur des materiaux "cut"), trous
parasites (rendus de couverture de tools/forge/forge_audit.py, plans et os detail exclus), contrat (os fx_* vides et
de type connu, os animes a la racine avec leurs cubes, pivots, os flicker_ / pulse_ = cubes glow*, <= 600 cubes pour
le trebuchet, <= 400 les autres decorations, <= 120 un element modulaire, bornes, pas sous le sol ; animations : os
existants, os mobiles jamais prefixes wave_/sway_..., point d'impact declare, evenements de types connus).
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
import forgelib_deco as fd  # noqa: E402  (Painter, Box, conventions UV)
import door_audit_large as DA  # noqa: E402
import doorlib_large as DL  # noqa: E402  (rasteriseur avec ombrage Minecraft)
import forge_audit as FA  # noqa: E402  (couverture / trous)
import generate_galley as GG  # noqa: E402  (conversions de rotation Blockbench)
import preview as PV  # noqa: E402  (semantique de reference des animations : sample_channel / bone_pose / build_mesh)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.environ.get("BATAILLE_OUT") or os.path.join(SCRATCH, "out140")
REF_DIR = os.path.join(SCRATCH, "ref140")
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
PLAIN = ("rouge",)              # objets sans variante : atlas rouge seulement
FAMILY = "bataille"
GROUP = "f"
TEX = 512
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
ANIM = ("float_", "spin_", "sway_", "wave_", "wavez_", "flicker_", "bob_")     # os dont les cubes BOUGENT
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke", "spark", "impact")
EVENT_TYPES = ("creak", "release", "twang", "whoosh", "impact", "dust", "wheel", "chain")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (scratchpad/ref140/siege_<n>.png) : fichier, rectangle (x0, y0, x1, y1) sans
# l'etiquette ; les elements modulaires montrent le morceau de la case qui les contient
REF_CASES = {"bataille_trebuchet": ("siege_01.png", (0, 0, 295, 212)),
             "bataille_trebuchet_endommage": ("siege_02.png", (0, 0, 307, 178)),
             "bataille_trebuchet_construction": ("siege_03.png", (0, 0, 307, 178)),
             "bataille_grand_boulet": ("siege_02.png", (205, 110, 280, 172)),
             "bataille_bobine_corde": ("siege_03.png", (0, 0, 307, 178)),
             "bataille_contrepoids": ("siege_01.png", (60, 55, 160, 125)),
             "bataille_munition_boulet": ("siege_02.png", (205, 110, 280, 172))}     # 1.41.0 : boulet porte / au sol

# ---------------------------------------------------------------- palettes (relevees sur bataille.png)
# couleurs NATURELLES, identiques pour les 6 couleurs : (base, clair, sombre)
_NAT = dict(
    # bois DORE du trebuchet de la case 01 (releve : 15 / 50 / 85 % = 86490c / b26a23 / e09450), plus vif que le groupe B
    wood=("a8662a", "dc9450", "623810"), wood_l=("bc7a30", "eaa65a", "70420e"), wood_d=("7e4c1e", "a06a34", "40260a"),
    wood_g=("7a6450", "a08a72", "463628"), crate=("b4742c", "e2a254", "663c0e"), end=("d8a262", "f4c888", "8a5a28"),
    char=("2a201a", "4a382a", "120c08"), ash=("3a3430", "5e5650", "1c1816"), iron=("66625e", "989490", "34302c"),
    rope=("a48a5c", "ccb27e", "62502e"), stone=("85705e", "ae9a84", "4e4034"), stone_g=("7c7a74", "a8a49c", "48443e"),
    soil=("4c3826", "6a523a", "281c10"), moss=("6c8a24", "a4be44", "3a4c10"), grass=("7c9a26", "b8d046", "3e5410"),
    sack=("c2a87c", "e0c89c", "86704c"), apple=("a8281e", "da5a3e", "5c1210"), cabbage=("6c9a30", "a0cc54", "38581a"),
    cheese=("d0a43c", "f0d070", "8e6a1c"), carrot=("cc6a1e", "f0943c", "7c3c0c"), flour=("d6cbb2", "f2ead6", "a0947a"),
    ember=("e8701c", "ffcc5a", "9a2c0a"), red=("8a2a22", "b84a3a", "4a1210"), void=("1e1610", "2c2018", "0e0a08"),
    bone=("dccaa8", "f6e8ca", "9a8464"),
    gold=("c8962e", "eac25a", "7a5414"), hay=("c8a43c", "e8cc6a", "86661c"), linen=("d8cfb8", "f0eadb", "a29880"),
    ball=("8c8a84", "b4b0a6", "54524c"),
)
NAT = {k: tuple(rgb(c) for c in v) for k, v in _NAT.items()}

# couleurs qui CHANGENT : tissu (base du contrat, clair, sombre) et taches
_VAR = {
    "rouge": dict(cloth=("7a1c1c", "a8382a", "3e0c0c"), clk="2a1410", emb=("e6dcc2", "f8f0dc", "a89c80"),
                  embh=("d8a83a", "8a5c18", "f0c860")),
    "bleu": dict(cloth=("22345e", "3e5688", "101a32"), clk="16161a", emb=("e6dcc2", "f8f0dc", "a89c80"),
                 embh=("d8a83a", "8a5c18", "f0c860")),
    "vert": dict(cloth=("4b5a2c", "6e8044", "262e14"), clk="221e0e", emb=("e6dcc2", "f8f0dc", "a89c80"),
                 embh=("d8a83a", "8a5c18", "f0c860")),
    "beige": dict(cloth=("b9a37b", "d8c6a0", "7a6748"), clk="5a4630", emb=("7a5a1a", "9a7428", "4a3410"),
                  embh=("5a3e0c", "3a2606", "7a5a1a")),
    "noir": dict(cloth=("232020", "423c38", "0e0c0c"), clk="5c5046", emb=("e6dcc2", "f8f0dc", "a89c80"),
                 embh=("d8a83a", "8a5c18", "f0c860")),
    "blanc": dict(cloth=("d2c9b2", "eee8d6", "988e76"), clk="6e5c46", emb=("7a5a1a", "9a7428", "4a3410"),
                  embh=("5a3e0c", "3a2606", "7a5a1a")),
}


def _pal(v):
    d = dict(NAT)
    for k, c in _VAR[v].items():
        d[k] = tuple(rgb(x) for x in c) if isinstance(c, tuple) else rgb(c)
    return d


PAL = {v: _pal(v) for v in VARIANTS}


# ---------------------------------------------------------------- peintre (avec texels transparents)
class Painter(fd.Painter):
    def clear(self, i, j, c=(0, 0, 0)):
        i, j = int(i), int(j)
        if 0 <= i < self.w and 0 <= j < self.h:
            self.a[self.v0 + j, self.u0 + i] = (c[0], c[1], c[2], 0)

    def opaque(self, i, j):
        return 0 <= i < self.w and 0 <= j < self.h and self.a[self.v0 + j, self.u0 + i, 3] == 255


def _blob(p, i, j, r, col, k=0.7, prob=0.8):
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            if di * di + dj * dj <= r * r + 1 and p.rng.random() < prob:
                ii, jj = i + di, j + dj
                if p.opaque(ii, jj):
                    p.put(ii, jj, mix(p.get(ii, jj), col, k))


# ---------------------------------------------------------------- peintres naturels
def p_planks(key, vertical=False, ph=4, wear=1.0, soot=0.0, moss=0.0):
    """Planches vieillies : lattes de ph px (horizontales, ou verticales si vertical), ton propre par latte, joints
    sombres, aboutements, clous, fentes, usure claire sur l'arete ; soot = taches de suie, moss = mousse."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        W, H = (p.w, p.h) if not vertical else (p.h, p.w)

        def put(i, j, c):           # i le long des lattes, j en travers
            if vertical:
                p.put(j, i, c)
            else:
                p.put(i, j, c)
        for j0 in range(0, H, ph):
            tone = p.jit(b, 12)
            phs = rng.uniform(0, 6.3)
            joints = sorted(rng.sample(range(W), 2))
            for dj in range(ph):
                for i in range(W):
                    if dj == ph - 1:
                        c = d
                    elif dj == 0:
                        c = mix(tone, l, 0.36 * wear)
                    else:
                        g = math.sin(i * 0.37 + phs + dj * 1.7) + 0.6 * math.sin(i * 0.11 + phs * 2)
                        c = shade(tone, 1.0 + 0.06 * g)
                        if abs(g) > 1.25:
                            c = mix(c, d, 0.35)
                    if i in joints:
                        c = d if dj < ph - 1 else c
                    put(i, j0 + dj, p.jit(c, 3))
            for jt in joints:            # clous pres des aboutements
                if rng.random() < 0.7 and ph >= 3:
                    put((jt + 2) % W, j0 + 1, mix(V["iron"][1], d, 0.3))
            if rng.random() < 0.5:       # fente
                i0 = rng.randrange(W)
                for k in range(rng.randint(3, 9)):
                    put((i0 + k) % W, j0 + 1 + (k // 4) % max(1, ph - 2), shade(d, 0.9))
        for _ in range(int(W * H / 140 * wear)):    # eclats clairs / taches sombres
            i, j = rng.randrange(W), rng.randrange(H)
            put(i, j, mix(l, b, 0.3) if rng.random() < 0.5 else mix(d, b, 0.4))
        for _ in range(int(W * H / 90 * soot)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 2, 2, 3)), V["char"][0], 0.6, 0.75)
        for _ in range(int(W * H / 200 * moss)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 1, 2)), V["moss"][0], 0.75, 0.7)
    return paint


def p_grain(key, vertical=False, soot=0.0):
    """Bois de poutre (tuile) : fibres continues le long de la piece, nervures sombres, noeuds, fentes."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        W, H = (p.w, p.h) if not vertical else (p.h, p.w)

        def put(i, j, c):
            if vertical:
                p.put(j, i, c)
            else:
                p.put(i, j, c)
        tones = [p.jit(b, 8) for _ in range(H)]
        for j in range(H):
            if j % 4 == 0:
                tones[j] = mix(tones[j], l, 0.22)
            elif j % 4 == 3:
                tones[j] = mix(tones[j], d, 0.22)
        for j in range(H):
            ph = rng.uniform(0, 6.3)
            for i in range(W):
                g = math.sin(i * 0.21 + ph) * 0.5 + math.sin(i * 0.05 + j * 0.7) * 0.5
                put(i, j, p.jit(shade(tones[j], 1.0 + 0.06 * g), 3))
        for _ in range(W * H // 36):         # nervures
            i0, j = rng.randrange(W), rng.randrange(H)
            for k in range(rng.randint(4, 14)):
                put((i0 + k) % W, j, mix(d, b, 0.25))
        for _ in range(max(1, W * H // 900)):     # noeuds
            ci, cj = rng.randrange(W), rng.randrange(H)
            for di in range(-2, 3):
                for dj in range(-1, 2):
                    if abs(di) + abs(dj) <= 2:
                        put((ci + di) % W, (cj + dj) % H, d if abs(di) + abs(dj) == 2 else mix(d, b, 0.5))
        for _ in range(W * H // 160):
            put(rng.randrange(W), rng.randrange(H), mix(l, b, 0.2))
        for _ in range(int(W * H / 90 * soot)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((1, 2, 2, 3)), V["char"][0], 0.6, 0.75)
    return paint


def p_end(p, V, var):
    """Bois de bout (image) : cernes concentriques clairs, ecorce sombre au bord (bout casse ou scie)."""
    b, l, d = V["end"]
    w, h = p.w, p.h
    cx, cy = w * 0.45 + p.rng.uniform(-0.5, 0.5), h * 0.55
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - cx, (j + 0.5 - cy) * w / h)
            c = l if int(r * 1.4) % 2 == 0 else b
            if i in (0, w - 1) or j in (0, h - 1):
                c = mix(V["wood"][2], d, 0.5)
            p.put(i, j, p.jit(c, 5))
    for k in range(3):
        p.put(int(cx) + k, int(cy) - k, d)


def p_rim(p, V, var):
    """Jante de roue (image etiree sur un troncon) : haut = bois (interieur), bas = bandage de fer (exterieur) avec
    rivets ; v vers le bas = -y local = vers l'exterieur de la roue."""
    wb, wl, wd = V["wood"]
    ib, il, idk = V["iron"]
    w, h = p.w, p.h
    hw = h - 2                      # rangees de bois, puis 2 rangees de fer
    for i in range(w):
        for j in range(h):
            if j < hw:
                c = mix(wb, wl, 0.35) if j == 0 else (mix(wb, wd, 0.5) if j == hw - 1 else wb)
                if p.rng.random() < 0.15:
                    c = mix(c, wd, 0.4)
            else:
                c = mix(ib, il, 0.35) if j == hw else idk
            p.put(i, j, p.jit(c, 4))
    for i in range(2, w, 6):
        p.put(i, hw, mix(il, (255, 255, 255), 0.1))


def p_stone(p, V, var):
    b, l, d = V["stone"]
    p.cells(b, l, d, 2, 2, 9, 0.3, 0.3)
    rng = p.rng
    for _ in range(p.w // 6):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for _k in range(rng.randint(3, 8)):
            p.put(i, j, shade(d, 0.7))
            i += rng.choice((-1, 0, 1))
            j += 1


def p_block(key="stone", moss=False, k=1.0):
    """Pierre biseautee (image etiree sur chaque face) ; moss = mousse verte sur le haut."""
    def paint(p, V, var):
        b, l, d = V[key]
        b, l = shade(b, k), shade(l, k)
        w, h = p.w, p.h
        p.cells(b, l, d, 2, 2, 7, 0.1, 0.1)
        for i in range(w):
            p.put(i, 0, mix(l, (255, 255, 255), 0.12))
            p.put(i, h - 1, shade(d, 0.8))
            p.put(i, h - 2, mix(p.get(i, h - 2), d, 0.5))
        for j in range(h):
            p.put(0, j, l)
            p.put(w - 1, j, d)
        rng = p.rng
        i, j = rng.randrange(3, w - 3), 1
        for _k in range(rng.randint(3, 6)):
            p.put(i, j, shade(d, 0.75))
            i += rng.choice((-1, 0, 1))
            j += 1
        if moss:
            mb, ml, md = V["moss"]
            for i in range(w):
                dd = 2 + int(2.2 * math.sin(i * 1.3 + rng.random())) + rng.randint(0, 3)
                for j in range(max(1, dd)):
                    c = ml if j == 0 else (md if j == dd - 1 else mb)
                    p.put(i, j, p.jit(c, 8))
    return paint


def p_cells(key, cw=2, ch=2, noise=10, hi=0.35, lo=0.3, off=True):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(b, l, d, cw, ch, noise, hi, lo, off)
    return paint


def p_soil(p, V, var):
    b, l, d = V["soil"]
    p.cells(b, l, d, 2, 2, 8, 0.25, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 24):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["stone"][0], d, rng.uniform(0.1, 0.5)))


def p_iron(p, V, var):
    b, l, d = V["iron"]
    p.cells(b, l, d, 2, 2, 6, 0.3, 0.3)
    rng = p.rng
    for i in range(3, p.w, 8):
        for j in range(3, p.h, 8):
            p.put(i, j, mix(l, (255, 255, 255), 0.2))
            p.put(i + 1, j + 1, d)
    for _ in range(p.w * p.h // 40):            # rouille
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(b, rgb("7a4626"), 0.5))


def p_link(p, V, var):
    """Maillon de chaine (image) : anneau de fer clair autour d'une fente sombre."""
    b, l, d = V["iron"]
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = l if j == 0 else (d if j == h - 1 else b)
            if 2 <= i < w - 2 and 1 <= j < h - 1 and h >= 4:
                c = rgb("141010")
            p.put(i, j, p.jit(c, 4))


def p_rope(vertical=True):
    """Corde tressee : brins en diagonale, ombre entre les torons."""
    def paint(p, V, var):
        b, l, d = V["rope"]
        for j in range(p.h):
            for i in range(p.w):
                t = ((j if vertical else i) + (i if vertical else j)) % 4
                c = l if t == 0 else (b if t < 3 else d)
                p.put(i, j, p.jit(c, 5))
    return paint


def p_sack(p, V, var):
    """Toile de jute : trame en damier fin, coutures, salissures."""
    b, l, d = V["sack"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = b if (i + j) % 2 else mix(b, l, 0.25)
            if j % 8 == 7:
                c = mix(c, d, 0.35)
            p.put(i, j, p.jit(c, 5))
    for _ in range(p.w * p.h // 70):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1)), V["soil"][0], 0.35, 0.7)


def p_cloth_solid(p, V, var):
    """Tissu plein de la couleur (rouleau, chiffon noue) : plis verticaux, taches."""
    b, l, d = V["cloth"]
    for i in range(p.w):
        f = math.sin(i * 2 * math.pi / 6)
        base = mix(b, l, 0.4 * f) if f > 0 else mix(b, d, -0.45 * f)
        for j in range(p.h):
            p.put(i, j, p.jit(base, 5))
    for _ in range(p.w * p.h // 60):
        _blob(p, p.rng.randrange(p.w), p.rng.randrange(p.h), 1, V["clk"], 0.5)


def p_char(p, V, var):
    """Bois carbonise : fibres noires, craquelures de cendre."""
    b, l, d = V["char"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            c = b if (i + (j // 3)) % 4 else d
            p.put(i, j, p.jit(c, 4))
    for _ in range(p.w * p.h // 16):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        p.put(i, j, mix(V["ash"][1], (120, 110, 110), 0.3))


def p_ash(p, V, var):
    b, l, d = V["ash"]
    p.cells(b, l, d, 2, 2, 8, 0.3, 0.3, True)
    rng = p.rng
    for _ in range(p.w * p.h // 20):
        p.put(rng.randrange(p.w), rng.randrange(p.h), mix(l, (150, 140, 140), rng.uniform(0, 0.5)))


def p_flat(key, k=1.0, noise=6):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(shade(b, k), l, d, 2, 2, noise, 0.25, 0.25)
    return paint


def p_fruit(key):
    """Fruit / legume (image etiree) : reflet clair en haut a gauche, ombre en bas, tache sombre."""
    def paint(p, V, var):
        b, l, d = V[key]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                t = (i + j) / max(1, w + h - 2)
                c = mix(l, b, min(1, t * 1.8)) if t < 0.5 else mix(b, d, (t - 0.5) * 1.4)
                p.put(i, j, p.jit(c, 5))
        p.put(1, 1, mix(l, (255, 255, 255), 0.4))
    return paint


def p_void(p, V, var):
    p.rect(0, p.w, 0, p.h, NAT["void"][0], 3)


def p_ember(p, V, var):
    """Braise (cube glow, pleine lumiere) : orange vif, coeur jaune, craquelures sombres."""
    b, l, d = V["ember"]
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            dd = math.hypot((i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2))
            c = mix(l, b, min(1, dd))
            if rng.random() < 0.18:
                c = mix(c, d, 0.6)
            p.put(i, j, p.jit(c, 6))


# ---------------------------------------------------------------- images a decoupes (plans)
def _torn_mask(rng, w, h, top, lmin, lmax, holes, sw, hole_r=(0.8, 2.2)):
    lens = [h] * w
    i = 0
    while i < w:
        s = rng.randint(*sw)
        L = int(round(h * rng.uniform(lmin, lmax)))
        for di in range(s):
            if i + di < w:
                lens[i + di] = max(top + 1, min(h, L + rng.choice((-1, 0, 0, 0, 1))))
        i += s
    mask = np.zeros((h, w), bool)
    for i in range(w):
        mask[:lens[i], i] = True
    for _ in range(holes):
        cx, cy = rng.uniform(1.5, w - 1.5), rng.uniform(top + 1.5, max(top + 2, min(lens) * 0.85 + 2))
        rx, ry = rng.uniform(*hole_r), rng.uniform(hole_r[0] + 0.2, hole_r[1] + 0.6)
        for j in range(h):
            for i in range(w):
                if ((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1:
                    mask[j, i] = False
    return mask, lens


def _paint_torn(p, mask, lens, b, l, d, k, top=2, folds=5.0, stains=1.0, scorch=None):
    rng = p.rng
    ph = rng.uniform(0, 6.3)
    for j in range(p.h):
        for i in range(p.w):
            if not mask[j, i]:
                p.clear(i, j, d)
                continue
            f = math.sin(i * 2 * math.pi / folds + ph)
            c = mix(b, l, 0.42 * f) if f > 0 else mix(b, d, -0.42 * f)
            if j < top:
                c = mix(c, d, 0.25)
            if j >= lens[i] - 2:
                c = mix(c, d, 0.45)
            # bord d'un trou : plus sombre (roussi)
            if any(0 <= j + dj < p.h and 0 <= i + di < p.w and not mask[j + dj, i + di] and j + dj < lens[i + di]
                   for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = mix(c, scorch if scorch is not None else d, 0.45)
            p.put(i, j, p.jit(c, 5))
    for _ in range(int(p.w * p.h / 55 * stains)):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1, 2)), k, 0.5, 0.7)


def p_cloth_cut(seed, top=2, lmin=0.5, lmax=1.0, holes=2, sw=(2, 4), folds=5.0, slope=0.0):
    """Toile dechiree qui pend (PLAN) : bord haut plein, LANIERES de longueurs inegales, trous (alpha 0) aux bords
    roussis, plis, taches ; couleur de la variante. slope = le bord haut descend de slope px de gauche a droite."""
    def paint(p, V, var):
        rng = random.Random(seed)
        mask, lens = _torn_mask(rng, p.w, p.h, top, lmin, lmax, holes, sw)
        if slope:
            for i in range(p.w):
                cut = int(round(slope * (i + 0.5) / p.w)) if slope > 0 else int(round(-slope * (p.w - i - 0.5) / p.w))
                mask[:cut, i] = False
        b, l, d = V["cloth"]
        _paint_torn(p, mask, lens, b, l, d, V["clk"], top, folds, 1.0, scorch=mix(d, V["char"][0], 0.5))
    return paint


def p_cloth_sheet(seed, holes=4, edge=2):
    """Pan de toile pose sur l'armature (PLAN incline) : plein, trous dechires (alpha 0), bords effiloches."""
    def paint(p, V, var):
        rng = random.Random(seed)
        w, h = p.w, p.h
        mask = np.ones((h, w), bool)
        for _ in range(holes):
            cx, cy = rng.uniform(2, w - 2), rng.uniform(2, h - 2)
            rx, ry = rng.uniform(1.0, 2.6), rng.uniform(0.8, 2.0)
            for j in range(h):
                for i in range(w):
                    if ((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1:
                        mask[j, i] = False
        for i in range(w):                  # bords effiloches (haut et bas)
            for j in range(rng.randint(0, edge)):
                mask[j, i] = False
            for j in range(rng.randint(0, edge)):
                mask[h - 1 - j, i] = False
        b, l, d = V["cloth"]
        _paint_torn(p, mask, [h] * w, b, l, d, V["clk"], 0, 7.0, 1.0, scorch=mix(d, V["char"][0], 0.5))
    return paint


def p_grass_cut(seed, dry=0.0):
    """Touffe d'herbe (PLAN) : brins de 1 px de hauteurs variees, pointes claires (dry = brins seches)."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["grass"]
        if dry:
            b, l = mix(b, V["cheese"][0], dry), mix(l, V["cheese"][1], dry)
        for j in range(p.h):
            for i in range(p.w):
                p.clear(i, j, d)
        i = rng.randint(0, 1)
        while i < p.w:
            H = rng.randint(p.h // 3, p.h)
            lean = rng.choice((-1, 0, 0, 1))
            x = i
            for t in range(H):
                j = p.h - 1 - t
                if t and t % 4 == 0:
                    x += lean
                c = d if t < 2 else (l if t > H - 3 else b)
                p.put(x, j, p.jit(c, 8))
            i += rng.randint(1, 3)
    return paint


def p_moss_cut(seed, lmin=0.3):
    """Mousse pendante (PLAN) : bourrelet au bord haut, meches fines de longueurs variees."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["moss"]
        w, h = p.w, p.h
        mask = np.zeros((h, w), bool)
        lens = [0] * w
        mask[:2, :] = True
        i = 0
        while i < w:
            if rng.random() < 0.85:
                sw = rng.choice((1, 2, 2))
                L = int(round(h * rng.uniform(lmin, 1.0)))
                x = i
                for j in range(2, L):
                    if j > 3 and rng.random() < 0.12:
                        x = min(w - 1, max(0, x + rng.choice((-1, 1))))
                    for dx in range(sw):
                        if x + dx < w:
                            mask[j, x + dx] = True
                            lens[x + dx] = max(lens[x + dx], j + 1)
                i += sw + rng.choice((0, 1, 1))
            else:
                i += 1
        for j in range(h):
            for i in range(w):
                if not mask[j, i]:
                    p.clear(i, j, d)
                    continue
                c = l if j == 0 else (d if j >= lens[i] - 1 and j > 1 else b)
                p.put(i, j, p.jit(c, 9))
    return paint


def p_stick_cut(seed):
    """Brindilles / foin (PLAN) : tiges seches inclinees."""
    def paint(p, V, var):
        rng = random.Random(seed)
        b, l, d = V["cheese"]
        for j in range(p.h):
            for i in range(p.w):
                p.clear(i, j, d)
        for _ in range(p.w // 2 + 2):
            x = rng.uniform(0, p.w - 1)
            H = rng.randint(p.h // 2, p.h)
            s = rng.uniform(-0.4, 0.4)
            for t in range(H):
                p.put(int(x + s * t), p.h - 1 - t, p.jit(mix(b, d if t < 2 else l, 0.3), 10))
    return paint


# ---------------------------------------------------------------- peintres du groupe F (banniere, ferrures, boulet)
def _swords_f(p, V, cx, cy, s):
    """Embleme d'epees croisees, pointes en haut (repris de batlib_a._swords) : lames de 3 px (fil clair, plat, ombre),
    garde perpendiculaire sur 2 rangs, fusee, pommeau ; contour de 1 px dans le sombre du tissu ; creme / or (or fonce
    sur beige et blanc). Ne peint que sur le tissu (les trous restent des trous)."""
    e, e_l, e_d = V["emb"]
    eh, eh_d, _eh_l = V["embh"]
    px = {}

    def put(i, j, c, z):
        if not p.opaque(i, j):
            return
        if (i, j) not in px or px[(i, j)][1] <= z:
            px[(i, j)] = (c, z)
    grip = mix(eh_d, (40, 24, 12), 0.55)
    for n, sgn in enumerate((1, -1)):
        z = 2 * n
        x0, y0 = cx - sgn * s, cy - s
        for t in range(0, 2 * s + 1):
            i, j = x0 + sgn * t, y0 + t
            put(i, j, e_l if t < s else e, z)
            if t:
                put(i - sgn, j, e, z)
                put(i, j - 1, e_d, z)
        gx, gy = x0 + sgn * (2 * s + 1), y0 + 2 * s + 1
        for d in range(-2, 3):
            put(gx - sgn * d, gy + d, eh, z + 1)
            put(gx - sgn * d + sgn, gy + d, eh_d, z + 1)
        put(gx + sgn, gy + 1, grip, z + 1)
        put(gx + 2 * sgn, gy + 1, mix(grip, (20, 12, 6), 0.4), z + 1)
        for di, dj in ((2, 2), (3, 2), (2, 3), (3, 3)):
            put(gx + sgn * di, gy + dj, eh if (di, dj) == (2, 2) else eh_d, z + 1)
    edge = mix(V["cloth"][2], (10, 6, 4), 0.4)
    for (i, j) in list(px):
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if q not in px and p.opaque(*q):
                p.put(q[0], q[1], edge)
    for (i, j), (c, _z) in px.items():
        p.put(i, j, p.jit(c, 3))


def p_banner_f(seed=1401):
    """Banniere du trebuchet (PLAN, case 01) : ourlet haut sombre et galon or, bords lateraux galonnes d'or, champ de la
    couleur aux plis verticaux, embleme d'epees croisees au centre, bas DECHIRE en langues inegales (alpha 0), un
    petit trou roussi, taches."""
    def paint(p, V, var):
        rng = random.Random(seed)
        w, h = p.w, p.h
        b, l, d = V["cloth"]
        gb, gd, gl = V["embh"]
        lens = []
        tongues = (h, h - 5, h - 1, h - 6, h - 2)          # langues du bas (longueurs en px par bande)
        bw = max(1, -(-w // len(tongues)))
        for i in range(w):
            k = min(len(tongues) - 1, i // bw)
            lens.append(max(h // 2, tongues[k] - rng.choice((0, 0, 1, 2))))
        mask = np.zeros((h, w), bool)
        for i in range(w):
            mask[:lens[i], i] = True
        for (i, j) in ((w - 4, h - 9), (w - 3, h - 9), (w - 4, h - 8)):    # trou roussi
            mask[j, i] = False
        for j in range(h):
            for i in range(w):
                if not mask[j, i]:
                    p.clear(i, j, d)
                    continue
                f = math.sin(i * 2 * math.pi / 5 + 0.6)
                c = mix(b, l, 0.4 * f) if f > 0 else mix(b, d, -0.42 * f)
                if j >= lens[i] - 2:
                    c = mix(c, d, 0.5)
                if j == 0:
                    c = d
                elif j in (1, 2):
                    c = gl if j == 1 else gb
                elif i == 0 or i == w - 1:
                    c = gb if (j // 3) % 2 == 0 else gd
                p.put(i, j, p.jit(c, 4))
        for (i, j) in ((w - 5, h - 9), (w - 2, h - 9), (w - 4, h - 10), (w - 3, h - 8), (w - 4, h - 7)):
            if p.opaque(i, j):
                p.put(i, j, mix(d, V["char"][0], 0.5))
        for _ in range(w * h // 70):
            i, j = rng.randrange(1, w - 1), rng.randrange(4, h)
            if p.opaque(i, j):
                p.put(i, j, mix(p.get(i, j), V["clk"], 0.45))
        _swords_f(p, V, w // 2 - 1, 9, 3)
    return paint


def p_plate(cross=True):
    """Ferrure de fer (image etiree) : plaque grise biseautee, quatre boulons, croix en X couleur laiton (cross)."""
    def paint(p, V, var):
        b, l, d = V["iron"]
        gb, gl, gd = V["gold"]
        w, h = p.w, p.h
        for j in range(h):
            for i in range(w):
                c = b
                if i == 0 or j == 0:
                    c = mix(b, l, 0.6)
                elif i == w - 1 or j == h - 1:
                    c = d
                p.put(i, j, p.jit(c, 4))
        if cross:
            for t in range(1, w - 1):
                for (i, j) in ((t, t), (t, h - 1 - t)):
                    if 1 <= j < h - 1:
                        p.put(i, j, p.jit(gb if t < w // 2 else gd, 4))
            p.put(w // 2, h // 2, gl)
        for (i, j) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            if cross and i == j or cross and i + j == w - 1:
                continue
            p.put(i, j, mix(l, (255, 255, 255), 0.25))
    return paint


def p_ball_tile(moss=0.0, k=1.0):
    """Pierre du boulet en TUILE (16 px par bloc, raccord d'un etage a l'autre) : cellules grises, fissures fines,
    mousse jaune-vert (moss = part), teinte assombrie de k (etages du bas)."""
    def paint(p, V, var):
        b, l, d = (shade(x, k) for x in V["ball"])
        rng = p.rng
        p.cells(b, l, d, 3, 2, 8, 0.25, 0.25, True)
        for _ in range(p.w // 8):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            for _k in range(rng.randint(2, 5)):
                p.put(i, j, shade(d, 0.75))
                i += rng.choice((-1, 1))
                j += rng.choice((0, 0, 1))
        mb, ml, md = V["moss"]
        for _ in range(int(p.w * p.h / 18 * moss)):
            _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1)), rng.choice((ml, mb)), 0.85, 0.7)
    return paint


def p_ball(moss=0.0, k=1.0):
    """Boulet de pierre (image etiree sur chaque face) : pierre grise en cellules, arete claire en haut a gauche,
    ombre en bas a droite, fissures, mousse jaune-vert (moss = part)."""
    def paint(p, V, var):
        b, l, d = (shade(x, k) for x in V["ball"])
        rng = p.rng
        w, h = p.w, p.h
        p.cells(b, l, d, 3, 3, 8, 0.25, 0.25, True)
        for i in range(w):
            p.put(i, 0, mix(l, (255, 255, 255), 0.15))
            p.put(i, h - 1, shade(d, 0.85))
        for j in range(h):
            p.put(0, j, mix(p.get(0, j), l, 0.5))
            p.put(w - 1, j, mix(p.get(w - 1, j), d, 0.6))
        for _ in range(2):
            i, j = rng.randrange(2, w - 2), rng.randrange(1, 4)
            for _k in range(rng.randint(3, 6)):
                p.put(i, j, shade(d, 0.7))
                i += rng.choice((-1, 0, 1))
                j += 1
        mb, ml, md = V["moss"]
        for _ in range(int(w * h / 18 * moss)):
            _blob(p, rng.randrange(w), rng.randrange(h), rng.choice((0, 1, 1)), rng.choice((ml, mb)), 0.85, 0.7)
    return paint


def p_hay(p, V, var):
    """Paille / foin (tuile) : brins horizontaux clairs et sombres, quelques brins de travers."""
    b, l, d = V["hay"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            g = math.sin(i * 0.9 + j * 2.1) + 0.5 * math.sin(i * 0.23 + j)
            c = l if g > 1.0 else (d if g < -1.0 else b)
            p.put(i, j, p.jit(c, 8))
    for _ in range(p.w * p.h // 30):
        i, j = rng.randrange(p.w), rng.randrange(p.h)
        for k in range(3):
            p.put(i + k, j - k // 2, mix(l, (255, 240, 180), 0.2))


def p_linen(p, V, var):
    """Toile de lin blanc casse (tuile, FIXE pour toutes les couleurs) : trame fine, plis, salissures de chantier."""
    b, l, d = V["linen"]
    rng = p.rng
    for j in range(p.h):
        for i in range(p.w):
            f = math.sin(i * 2 * math.pi / 9)
            c = mix(b, l, 0.45 * f) if f > 0 else mix(b, d, -0.4 * f)
            if (i + j) % 2:
                c = shade(c, 0.97)
            p.put(i, j, p.jit(c, 4))
    for _ in range(p.w * p.h // 60):
        _blob(p, rng.randrange(p.w), rng.randrange(p.h), rng.choice((0, 1, 1)), V["soil"][0], 0.3, 0.7)


# ---------------------------------------------------------------- materiaux : nom -> (mode, largeur, hauteur, peintre)
MATERIALS = {
    # tuiles 64 (planches, poutres, pierre)
    "wood": ("tile", 64, 64, p_planks("wood")),
    "wood_v": ("tile", 64, 64, p_planks("wood", True)),
    "wood_l": ("tile", 64, 64, p_planks("wood_l")),
    "wood_lv": ("tile", 64, 64, p_planks("wood_l", True, 4, 0.8)),
    "wood_d": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6)),
    "wood_dv": ("tile", 64, 64, p_planks("wood_d", True, 4, 0.6)),
    "wood_burnt": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6, soot=1.6)),
    "crate": ("tile", 64, 64, p_planks("crate", False, 4)),
    "crate_v": ("tile", 64, 64, p_planks("crate", True, 4)),
    "red_wood": ("tile", 64, 64, p_planks("red", False, 4, 0.8)),
    "beam": ("tile", 64, 64, p_grain("wood")),
    "beam_v": ("tile", 64, 64, p_grain("wood", True)),
    "beam_g": ("tile", 64, 64, p_grain("wood_g")),
    "beam_gv": ("tile", 64, 64, p_grain("wood_g", True)),
    "beam_l": ("tile", 64, 64, p_grain("wood_l")),
    "beam_burnt": ("tile", 64, 64, p_grain("wood_d", soot=1.4)),
    "stone": ("tile", 64, 64, p_stone),
    "soil": ("tile", 64, 64, p_soil),
    # images a decoupes (plans)
    "canvas_a": ("cut", 11, 16, p_cloth_cut(201, 2, 0.5, 1.0, 1, (1, 3), 4.0)),
    "canvas_b": ("cut", 10, 12, p_cloth_cut(202, 2, 0.45, 1.0, 1, (1, 2), 4.0)),
    "canvas_c": ("cut", 10, 15, p_cloth_cut(203, 2, 0.55, 1.0, 2, (1, 3), 5.0)),
    "canvas_d": ("cut", 9, 10, p_cloth_cut(204, 2, 0.4, 1.0, 1, (1, 3), 4.0)),
    "canvas_e": ("cut", 10, 14, p_cloth_cut(207, 2, 0.4, 1.0, 1, (1, 2), 5.0)),
    "canvas_side": ("cut", 15, 13, p_cloth_cut(205, 2, 0.4, 1.0, 2, (1, 3), 5.0)),
    "canvas_back": ("cut", 13, 10, p_cloth_cut(206, 2, 0.45, 1.0, 1, (1, 3), 5.0)),
    "canvas_top": ("cut", 42, 25, p_cloth_sheet(208, 6)),
    "canvas_f": ("cut", 8, 15, p_cloth_cut(209, 2, 0.55, 1.0, 1, (1, 2), 4.0)),
    "canvas_g": ("cut", 7, 12, p_cloth_cut(210, 2, 0.5, 1.0, 1, (1, 2), 4.0)),
    "sheet_a": ("cut", 42, 8, p_cloth_sheet(211, 2, 1)),
    "sheet_b": ("cut", 42, 7, p_cloth_sheet(212, 3, 0)),
    "sheet_c": ("cut", 42, 7, p_cloth_sheet(213, 2, 0)),
    "sheet_d": ("cut", 42, 7, p_cloth_sheet(214, 2, 1)),
    "sheet_droop": ("cut", 42, 6, p_cloth_cut(215, 2, 0.5, 1.0, 1, (2, 4), 5.0)),
    "cloth_rag": ("cut", 8, 12, p_cloth_cut(310, 2, 0.45, 1.0, 1, (1, 3))),
    "moss_drip": ("cut", 8, 16, p_moss_cut(401)),
    "moss_drip_b": ("cut", 10, 8, p_moss_cut(402, 0.35)),
    "grass_a": ("cut", 8, 8, p_grass_cut(501)),
    "grass_b": ("cut", 8, 6, p_grass_cut(502)),
    "grass_c": ("cut", 6, 5, p_grass_cut(503)),
    "grass_dry": ("cut", 8, 9, p_grass_cut(504, 0.55)),
    "straw": ("cut", 10, 8, p_stick_cut(505)),
    "banner_f": ("cut", 14, 26, p_banner_f()),
    # tuiles 32
    "moss": ("tile", 32, 32, p_cells("moss", 2, 2, 12, 0.4, 0.4)),
    "iron": ("tile", 32, 32, p_iron),
    "rope": ("tile", 32, 32, p_rope(True)),
    "rope_h": ("tile", 32, 32, p_rope(False)),
    "sack": ("tile", 32, 32, p_sack),
    "cloth_s": ("tile", 32, 32, p_cloth_solid),
    "char": ("tile", 32, 32, p_char),
    "ash": ("tile", 32, 32, p_ash),
    "flour": ("tile", 32, 32, p_flat("flour")),
    "bone": ("tile", 32, 32, p_flat("bone")),
    "hay": ("tile", 32, 32, p_hay),
    "linen": ("tile", 32, 32, p_linen),
    # images 16 et moins (etirees)
    "block": ("stretch", 16, 16, p_block("stone")),
    "block_g": ("stretch", 16, 16, p_block("stone_g")),
    "block_d": ("stretch", 16, 16, p_block("stone", False, 0.82)),
    "block_moss": ("stretch", 16, 16, p_block("stone", True)),
    "rim": ("stretch", 16, 6, p_rim),
    "end": ("stretch", 8, 8, p_end),
    "link": ("stretch", 8, 4, p_link),
    "void": ("stretch", 8, 8, p_void),
    "glow_ember": ("stretch", 8, 8, p_ember),
    "apple": ("stretch", 4, 4, p_fruit("apple")),
    "cabbage": ("stretch", 6, 6, p_fruit("cabbage")),
    "carrot": ("stretch", 4, 4, p_fruit("carrot")),
    "cheese": ("stretch", 6, 6, p_fruit("cheese")),
    "plate_x": ("stretch", 8, 8, p_plate(True)),
    "plate": ("stretch", 8, 8, p_plate(False)),
    "ball": ("stretch", 16, 16, p_ball(0.0)),
    "ball_moss": ("stretch", 16, 16, p_ball(0.9)),
    "ball_d": ("stretch", 16, 16, p_ball(0.35)),
    "ball_dk": ("tile", 32, 32, p_ball_tile(0.05, 0.8)),
    "ball_dk2": ("tile", 32, 32, p_ball_tile(0.0, 0.64)),
    "ball_t": ("tile", 32, 32, p_ball_tile(0.1)),
    "ball_tm": ("tile", 32, 32, p_ball_tile(0.9, 1.06)),
    # 1.41.0 : corde de treuil du trebuchet (image ETIREE le long de x : la corde s'allonge par echelle pendant le
    # rechargement sans que ses torons s'etalent) ; hauteur 2 = rangee placee apres toutes les autres regions
    "rope_long": ("stretch", 64, 2, p_rope(False)),
}
CUT = {n for n, (mode, _w, _h, _p) in MATERIALS.items() if mode == "cut"}


class Atlas:
    """Meme disposition pour les 6 couleurs ; arr[variant] = tableau RGBA. Les materiaux sont ranges par etageres
    (hauteurs decroissantes) ; save() ecrit les 6 atlas (deterministes : tous les generateurs du groupe ecrivent les
    memes images)."""

    def __init__(self):
        self.regions = {}
        order = sorted(MATERIALS, key=lambda n: (-MATERIALS[n][2], list(MATERIALS).index(n)))
        x = y = row = 0
        for name in order:
            _mode, w, h, _pa = MATERIALS[name]
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        self.base_rows = y + row
        if self.base_rows > TEX:
            raise ValueError("materiaux trop nombreux (%d lignes)" % self.base_rows)
        self.arr = {}
        for v in VARIANTS:
            a = np.zeros((TEX, TEX, 4), np.uint8)
            a[..., :3] = NAT["wood"][2]
            a[..., 3] = 255
            for i, name in enumerate(MATERIALS):
                _mode, w, h, painter = MATERIALS[name]
                u0, v0, _w, _h = self.regions[name]
                painter(Painter(a, u0, v0, w, h, 1000 + i * 37), PAL[v], v)
            self.arr[v] = a
        self.base = self.arr

    def path(self, v):
        return os.path.join(ASSETS, "textures/entity/%s_%s_%s.png" % (FAMILY, GROUP, v))

    def save(self):
        out = {}
        for v in VARIANTS:
            p = self.path(v)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            Image.fromarray(self.arr[v], "RGBA").save(p, optimize=True)
            with open(p, "rb") as f:
                out[v] = f.read()
        return out


_ATLAS = []


def atlas():
    if not _ATLAS:
        _ATLAS.append(Atlas())
    return _ATLAS[0]


# ---------------------------------------------------------------- rotations (repere des blocs)
def rx(a):
    a = math.radians(a)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def ry(a):
    a = math.radians(a)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def euler_bb(R):
    return [round(float(x), 4) for x in GG.matrix_to_euler_zyx(GG.to_bb_rot(np.asarray(R, float)))]


# ---------------------------------------------------------------- modele (boites alignees, plans, os tournes)
class Bone(fd.Bone):
    def __init__(self, name, pivot=(0, 0, 0), parent=None, rot=None, moving=False):
        fd.Bone.__init__(self, name, pivot, parent)
        self.rot = None if rot is None else np.array(rot, float)
        self.moving = moving            # anime par une animation declenchee (keyframes Blockbench)


def _chain(bone):
    out = []
    while bone is not None:
        out.append(bone)
        bone = bone.parent
    return out


def only_of(bone):
    for b in _chain(bone):
        if b.name.startswith("only_"):
            return b.name.split("_")[1]
    return None


def anim_of(bone):
    for b in _chain(bone):
        if b.name.startswith(ANIM) or getattr(b, "moving", False):
            return b
    return None


# ---------------------------------------------------------------- animations declenchees (brief 1.40.0, section C)
def kf_rot(rx_=0.0, ry_=0.0, rz_=0.0):
    """Rotation ajoutee, en angles du MONDE (degres, autour des axes du repere des blocs) -> angles Blockbench (le
    repere Blockbench a x et z inverses : x -> -x, y -> y, z -> -z ; verifie par euler_bb(rx(30)) = [-30, 0, 0])."""
    return (-float(rx_), float(ry_), -float(rz_))


def kf_pos(d):
    """Decalage du MONDE (blocs) -> decalage Blockbench (pixels, x et z inverses)."""
    return (-16.0 * float(d[0]), 16.0 * float(d[1]), -16.0 * float(d[2]))


class Anim:
    """Une animation declenchee : nom EXACT, boucle (once / hold / loop), duree (s), evenements du descripteur
    ([t, type] ou [t, type, point]) et pistes {os: {canal: [(t, (x, y, z))]}} en convention Blockbench."""

    def __init__(self, name, loop, length, events=()):
        self.name, self.loop, self.length = name, loop, float(length)
        self.events = [list(e) for e in events]
        self.tracks = {}

    def key(self, bone, channel, t, xyz):
        assert channel in ("rotation", "position", "scale"), channel
        tr = self.tracks.setdefault(bone, {}).setdefault(channel, [])
        t = round(float(t), 4)
        tr[:] = [k for k in tr if abs(k[0] - t) > 1e-6]
        tr.append((t, tuple(round(float(v), 4) for v in xyz)))
        tr.sort()

    def descriptor(self):
        return {"length": self.length, "events": [[round(float(e[0]), 3)] + list(e[1:]) for e in self.events]}


class Model(fd.Model):
    """Modele a boites alignees + plans, os eventuellement tournes, atlas du groupe B."""
    grow_only = True

    def __init__(self, name):
        self.name = name
        self.atlas = atlas()
        self.root = Bone(name)
        self.detail = Bone("detail", (0, 0, 0), self.root)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self.anims = []
        self.joints = []            # articulations : paires (os mobile, element fixe ou prefixe) qui peuvent se toucher
        self.pairs = []             # paires d'os mobiles controlees entre elles : (os A, os B, prefixes de B exclus)

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None, moving=False):
        return Bone(name, pivot, parent or self.root, rot, moving)

    def anim(self, name, loop, length, events=()):
        a = Anim(name, loop, length, events)
        self.anims.append(a)
        return a

    def fx(self, name, pos):
        return Bone(name, pos, self.root)

    def collide(self, b):
        x0, y0, z0, x1, y1, z1 = b
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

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
                faces[k] = (mm, MATERIALS[mm][0])
        return faces

    def _finish_box(self, bone, b, rot):
        b.rot = None if rot is None else np.array(rot, float)
        b.only = only_of(bone)
        b.anim = anim_of(bone)
        b.frame = tuple(id(x) for x in _chain(bone) if x.rot is not None)
        b.detail = any(x.name.startswith("detail") for x in _chain(bone))
        b.plane = getattr(b, "plane", None)
        b.cover = not (b.rot is not None or b.only or b.anim is not None or b.detail or b.plane is not None)
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, ground=True):
        """Boite alignee (lo, hi) en blocs ; rot = matrice 3x3 : boite tournee autour de son centre (hors resolveur).
        Une boite posee au sol (y = 0) n'a pas de face du dessous (jamais vue : le terrain)."""
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        for k in range(3):
            if hi[k] - lo[k] < MIN_TH:
                c = (hi[k] + lo[k]) / 2
                lo[k], hi[k] = c - MIN_TH / 2, c + MIN_TH / 2
        if lo[1] < 0 and rot is None and all(x.rot is None for x in _chain(bone)):
            hi[1] -= lo[1]
            lo[1] = 0.0
        faces = self._faces(mat)
        Rc = np.eye(3)
        for x in _chain(bone):
            if x.rot is not None:
                Rc = x.rot @ Rc
        if rot is not None:
            Rc = Rc @ np.asarray(rot)
        if ground and abs(Rc[1, 1] - 1) < 1e-9 and self._world(bone, lo)[1] <= 1e-6:
            faces["-y"] = None
        b = fd.Box(bone, name, lo, hi, faces)
        return self._finish_box(bone, b, rot)

    def cbox(self, bone, name, c, s, mat, rot=None, ground=True):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot, ground)

    def plane(self, bone, name, key, x0, y0, z0, x1, y1, z1, mat, rot=None):
        """PLAN : boite d'epaisseur 0 sur l'axe de key, une seule face (key) ; le chargeur la dessine des deux cotes.
        Nom prefixe cut_ (decoupes permises). rot = rotation autour de son centre."""
        k, s = fd._axis(key)
        lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
        hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
        if abs(hi[k] - lo[k]) > 1e-9:
            raise ValueError("plan %s : epaisseur non nulle sur %s" % (name, key))
        faces = {kk: None for kk in KEYS}
        faces[key] = (mat, MATERIALS[mat][0])
        nm = name if name.startswith("cut_") else "cut_" + name
        b = fd.Box(bone, nm, lo, hi, faces)
        b.plane = k
        return self._finish_box(bone, b, rot)

    # ------------------------------------------------------------ faces et resolveur (par repere)
    def face_list(self, boxes=None, drawn_only=True):
        out = []
        for b in (self.boxes if boxes is None else boxes):
            if b.rot is not None:
                continue
            for key in KEYS:
                if drawn_only and (b.faces[key] is None or key in b.culled):
                    continue
                k, s = fd._axis(key)
                o = [j for j in range(3) if j != k]
                p = b.hi[k] if s > 0 else b.lo[k]
                out.append((k, s, p, b.lo[o[0]], b.hi[o[0]], b.lo[o[1]], b.hi[o[1]], b, key, b.frame))
        return out

    def _rot_faces(self):
        """Faces DESSINEES des boites tournees qui restent alignees sur un axe de leur repere (obstacles fixes)."""
        out = []
        for b in self.boxes:
            if b.rot is None:
                continue
            c, half = (b.lo + b.hi) / 2, (b.hi - b.lo) / 2
            corners = np.array([c + b.rot @ (half * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
            for k in range(3):
                for j in range(3):
                    if abs(b.rot[k, j]) > 0.9999:
                        o = [q for q in range(3) if q != k]
                        for sl in (1, -1):
                            key = ("+" if sl > 0 else "-") + "xyz"[j]
                            if b.faces[key] is None:
                                continue
                            sw = sl * (1 if b.rot[k, j] > 0 else -1)
                            out.append((k, sw, float(c[k] + sw * half[j]), corners[:, o[0]].min(), corners[:, o[0]].max(),
                                        corners[:, o[1]].min(), corners[:, o[1]].max(), None, b.name, b.frame))
        return out

    @staticmethod
    def _world(bone, p):
        p = np.asarray(p, float)
        for x in _chain(bone):
            if x.rot is not None:
                p = np.asarray(x.pivot) + x.rot @ (p - np.asarray(x.pivot))
        return p

    @staticmethod
    def _local(bone, p):
        p = np.asarray(p, float)
        for x in reversed(_chain(bone)):
            if x.rot is not None:
                p = np.asarray(x.pivot) + x.rot.T @ (p - np.asarray(x.pivot))
        return p

    def _cross_z_faces(self):
        """Faces z d'un repere tourne autour de z (elles restent paralleles d'un repere a l'autre), ramenees dans
        chaque AUTRE repere comme obstacles fixes (rectangle englobant)."""
        reps = {}
        for b in self.boxes:
            reps.setdefault(b.frame, b.bone)
        if len(reps) < 2:
            return []
        ok = {}
        for f, bone in reps.items():
            ok[f] = all(abs(x.rot[2, 2] - 1) < 1e-9 for x in _chain(bone) if x.rot is not None)
        out = []
        for b in self.boxes:
            if b.rot is not None or not ok[b.frame]:
                continue
            for key in ("+z", "-z"):
                if b.faces[key] is None or key in b.culled:
                    continue
                s = 1 if key == "+z" else -1
                z = b.hi[2] if s > 0 else b.lo[2]
                world = [self._world(b.bone, (x, y, z)) for x in (b.lo[0], b.hi[0]) for y in (b.lo[1], b.hi[1])]
                for g, gb in reps.items():
                    if g == b.frame or not ok[g]:
                        continue
                    loc = np.array([self._local(gb, w) for w in world])
                    out.append((2, s, float(loc[0, 2]), loc[:, 0].min(), loc[:, 0].max(), loc[:, 1].min(), loc[:, 1].max(),
                                None, b.name, g))
        return out

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Paires de faces paralleles < 1/64 qui se recouvrent ; same : fs_a == fs_b, chaque paire une fois, dans un
        ordre DETERMINISTE (indices, jamais les adresses memoire)."""
        buckets = {}
        for j, f in enumerate(fs_b):
            buckets.setdefault((f[0], int(math.floor(f[2] * 64)), f[9]), []).append((j, f))
        out = []
        for i, fa in enumerate(fs_a):
            for d in (-1, 0, 1):
                for j, fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d, fa[9]), ()):
                    if fb[7] is fa[7] or (same and j <= i):
                        continue
                    if abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    @staticmethod
    def _count(fs, buckets, exclude):
        n = 0
        for fa in fs:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d, fa[9]), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    def resolve(self, fixed=(), passes=60, verbose=True):
        """Retire les faces cachees puis ecarte les paires de faces paralleles a moins de 1/64 qui se recouvrent (dans
        un meme repere) : une face avance de 1/64 a 1/16 (jamais une face en contact ne recule), un PLAN est translate."""
        fixed0 = list(fixed) + self._rot_faces()
        moved = 0
        self._moves = {}
        H = 1.0 / 64
        for it in range(passes):
            self._cull()
            fixed = fixed0 + self._cross_z_faces()
            mine = self.face_list()
            pairs = self._conflicts(mine, mine, same=True) + self._conflicts(mine, fixed)
            if verbose:
                print("  resolve passe %d: %d paires" % (it + 1, len(pairs)), flush=True)
            if not pairs:
                return moved
            touched = set()
            buckets = {}
            for f in mine + fixed:
                buckets.setdefault((f[0], int(math.floor(f[2] * 64)), f[9]), []).append(f)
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
                        for dd in (-1, 0, 1) for c in buckets.get((k, int(math.floor(f[2] * 64)) + dd, f[9]), ()))
                    for d in (1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4):
                        target = g[2] + d * H
                        if abs(target - f[2]) > 5 * H:
                            continue
                        if contact and (target - f[2]) * s < 0:
                            continue
                        recede = 1 if (self.grow_only and b.plane is None and (target - f[2]) * s < 0) else 0
                        lo, hi = b.lo.copy(), b.hi.copy()
                        if b.plane is not None:
                            lo[k] = hi[k] = target
                        elif s > 0:
                            hi[k] = target
                        else:
                            lo[k] = target
                        if b.plane is None and (hi[k] - lo[k] < MIN_TH - 1e-9 or lo[1] < -1e-9):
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
        left = self._conflicts(mine, mine, same=True)
        print("  resolve: %d conflits restants apres %d passes: %s" % (
            len(left), passes, sorted({(a[7].name, a[8], b[7].name, b[8]) for a, b in left})[:8]))
        return moved

    def _cull(self):
        """Retire les faces cachees : face contenue dans une autre boite (statique, ou du meme os anime) du meme
        repere QUI DEPASSE du cote de la normale."""
        n = 0
        cov = [b for b in self.boxes if b.rot is None and b.plane is None and not b.only and not b.detail]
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
                    if c is b or c.frame != b.frame:
                        continue
                    if not (c.anim is None or c.anim is b.anim):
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
            U, V, w, h = mat
            return [round(U, 4), round(V, 4), round(U + w, 4), round(V + h, 4)]
        U, V, rw, rh = self.atlas.regions[mat]
        if mode in ("stretch", "cut"):
            return [U, V, U + rw, V + rh]
        uvax = {"+z": ((0, 1), (1, -1)), "-z": ((0, -1), (1, -1)), "+x": ((2, -1), (1, -1)), "-x": ((2, 1), (1, -1)),
                "+y": ((0, -1), (2, -1)), "-y": ((0, -1), (2, 1))}[key]
        out = []
        for (ax, sg), R0, RW in ((uvax[0], U, rw), (uvax[1], V, rh)):
            start = b.lo[ax] if sg > 0 else b.hi[ax]
            w = (b.hi[ax] - b.lo[ax]) * PPB
            off = (sg * start * PPB) % RW
            if w >= RW:
                off, w = 0, RW
            elif off + w > RW:
                off = RW - w
            out.append((R0 + off, R0 + off + w))
        return [round(out[0][0], 4), round(out[1][0], 4), round(out[0][1], 4), round(out[1][1], 4)]

    def to_json(self, png):
        """Le .bbmodel (texture embarquee : atlas rouge)."""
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
                    euler = euler_bb(b.rot)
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
            g = {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": self._uuid(), "export": True,
                 "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                 "children": children}
            bone_uuid[bone.name] = g["uuid"]
            if getattr(bone, "rot", None) is not None:
                g["rotation"] = euler_bb(bone.rot)
            return g

        bone_uuid = {}
        outliner = [group(self.root)]
        animations = []
        for a in self.anims:
            animators = {}
            for bname, chans in a.tracks.items():
                kfs = []
                for ch, keys in chans.items():
                    for t, v in keys:
                        kfs.append({"channel": ch, "data_points": [{"x": "%g" % v[0], "y": "%g" % v[1], "z": "%g" % v[2]}],
                                    "uuid": self._uuid(), "time": t, "color": -1, "interpolation": "linear"})
                animators[bone_uuid[bname]] = {"name": bname, "type": "bone", "keyframes": kfs}
            animations.append({"uuid": self._uuid(), "name": a.name, "loop": a.loop, "override": False,
                               "length": a.length, "snapping": 20, "selected": False, "saved": True, "path": "",
                               "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "",
                               "animators": animators})
        tname = "%s_%s_rouge.png" % (FAMILY, GROUP)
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
                "textures": [texture], "animations": animations}




# ---------------------------------------------------------------- primitives de forme
def snap(v, q=P):
    return round(v / q) * q


def placed(R, c0, p):
    """Point p tourne de R autour de c0."""
    return np.asarray(c0, float) + np.asarray(R, float) @ (np.asarray(p, float) - np.asarray(c0, float))


def rbox(m, bone, name, c, s, mat, R, c0=None, ground=False):
    """Boite de centre c et tailles s, tournee de R (autour de c0, par defaut son centre)."""
    c = np.asarray(c, float) if c0 is None else placed(R, c0, c)
    return m.box(bone, name, *(c - np.asarray(s) / 2), *(c + np.asarray(s) / 2), mat,
                 rot=None if np.allclose(R, np.eye(3)) else R, ground=ground)


def frame_of(d, roll=0.0):
    """Matrice dont l'axe x local suit la direction d (y local au plus pres de la verticale), puis roulis roll."""
    x = np.asarray(d, float)
    x = x / np.linalg.norm(x)
    up = np.array([0.0, 1.0, 0.0]) if abs(x[1]) < 0.95 else np.array([1.0, 0.0, 0.0])
    z = np.cross(x, up)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    return np.column_stack([x, y, z]) @ rx(roll)


def wheel(m, bone, name, c, r, th=3 * P, rim=3.5 * P, hub=0.2, spokes=8, skip_rim=(), skip_spoke=(), broken=None,
          R=None, mat="beam", hub_mat="wood_d", cap_mat="iron", phase=0.0, n_rim=12, spoke_w=1.75 * P, spoke_d=1.25 * P,
          backing=False):
    """Roue de charrette a RAYONS dans le plan x-y (face +z), centre c, rayon r (milieu de la jante) : jante ronde de
    n_rim troncons droits (epaisseurs alternees), bois a l'interieur et BANDAGE DE FER a l'exterieur (image 'rim',
    face exterieure en fer, bouts des troncons en bois casse), spokes rayons de spoke_w qui partent du moyeu sans se
    toucher (os detail_<name>), moyeu octogonal (deux carres) et chapeau d'essieu. R = inclinaison de toute la roue (autour de c).
    skip_rim / skip_spoke = pieces absentes ; broken = {rayon: fraction} = rayon CASSE (moignon et echarde).
    backing = fond sombre dans le plan median (carre dont les cotes et les coins restent dans la jante) : les jours entre les
    rayons restent sombres et ne laissent jamais voir le chassis en fentes (roues collees a une structure)."""
    c = np.asarray(c, float)
    broken = broken or {}
    R0 = (np.eye(3) if R is None else np.asarray(R, float)) @ rz(phase)
    da = 360.0 / n_rim
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    out = []
    rim_mats = {"all": "rim", "-y": "iron", "+y": "wood_d", "+x": "end", "-x": "end"}
    for i in range(n_rim):
        if i in skip_rim:
            continue
        a = math.radians(i * da)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + (0.5, -0.25, -1.0)[i % 3] * P if n_rim % 3 == 0 else (th if i % 2 == 0 else th - 1 * P)
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, rim, t), rim_mats, R0 @ rz(i * da + 90.0)))
    sb = m.bone("detail_%s" % name, parent=bone)      # rayons : os detail (les jours restent de vraies ouvertures)
    hub = max(hub, 0.19)
    hh = hub * 0.8
    r0 = max(hh - 0.022, spoke_w / 2 / math.tan(math.pi / spokes) + 0.002)     # dans le moyeu, sans se croiser
    r1 = r
    L = r1 - r0
    e = 1.1 / 64
    for i in range(spokes):
        if i in skip_spoke:
            continue
        ang = i * 360.0 / spokes + 360.0 / spokes / 2
        a = math.radians(ang)
        Ri = R0 @ rz(ang)
        if i in broken:
            Lb = L * broken[i]
            rm = r0 + Lb / 2
            out.append(rbox(m, sb, "%s_rayon%d" % (name, i), c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0]),
                            (Lb, spoke_w, spoke_d), {"all": mat, "+x": "end"}, Ri))
            ls = min(0.09, L * 0.25)
            g = 0.6 / 64
            xs = r0 + Lb - 0.03 + ls / 2
            loc = np.array([xs, (spoke_w / 2 - e - 0.01) / 2, 0.0])
            out.append(rbox(m, sb, "%s_echarde%d" % (name, i), c + Ri @ loc,
                            (ls + 0.03, spoke_w / 2 - e + 0.01, spoke_d - 2 * e), {"all": "beam_l", "+x": "end"}, Ri))
            continue
        rm = (r0 + r1) / 2
        cc = c + R0 @ np.array([rm * math.cos(a), rm * math.sin(a), 0])
        out.append(rbox(m, sb, "%s_rayon%d" % (name, i), cc, (L, spoke_w, spoke_d), mat, Ri))
    # moyeu octogonal (deux carres a 45 deg) tourne pour qu'aucune face ne soit parallele au bout d'un rayon
    sa = [((i + 0.5) * 360.0 / spokes) % 45.0 for i in range(spokes)]
    phi = max((k * 2.5 for k in range(18)),
              key=lambda f: min(min(abs(f - a), 45.0 - abs(f - a)) for a in sa))
    out.append(rbox(m, bone, "%s_moyeu" % name, c, (hub * 1.6, hub * 1.6, th + 1.5 * P), hub_mat, R0 @ rz(phi + 45.0)))
    out.append(rbox(m, bone, "%s_moyeu2" % name, c, (hub * 1.6, hub * 1.6, th), hub_mat, R0 @ rz(phi)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.0625 * P]),
                    (hub * 0.7, hub * 0.7, 1.375 * P), cap_mat, R0 @ rz(phi)))
    if backing:
        # z de -0.3 a +0.25 px : loin des faces des rayons (+-spoke_d/2) et de la jante (>= th/2 - 1 px)
        hb = (r - rim / 2) / math.cos(math.radians(180.0 / n_rim)) + 0.01      # cotes noyes dans la jante
        assert hb * math.sqrt(2) < r + rim / 2 - 0.01, "fond de roue trop grand"   # coins caches dans la jante
        out.append(rbox(m, bone, "%s_fond" % name, c + R0 @ np.array([0, 0, -0.025 * P]), (2 * hb, 2 * hb, 0.55 * P),
                        "void", R0 @ rz(phi + 11.25)))
    return out


def wheel_low(c, r, **kw):
    """Plus bas point (y monde) d'une roue batie a l'essai (modele jetable, os racine) : pour la poser au sol."""
    t = Model("essai")
    return min_y(t, wheel(t, t.root, "essai", c, r, **kw))


def plank_wheel(m, bone, name, c, r, th=3 * P, R=None, missing=(), mat="wood_d", rim_mat="beam", cap_mat="iron"):
    """Roue pleine en planches (plan x-y, face +z) : trois planches + carre tourne de 45 deg, jante octogonale,
    moyeu et chapeau ; missing = segments de jante (0-7) et planches ('p0', 'p1', 'p2') absents."""
    c = np.asarray(c, float)
    R0 = np.eye(3) if R is None else np.asarray(R, float)
    out = []
    sq = r - 0.75 * P
    for k, (x0, x1) in enumerate(((-sq, -sq / 3 + 0.5 * P), (-sq / 3 - 0.5 * P, sq / 3 + 0.5 * P), (sq / 3 - 0.5 * P, sq))):
        if ("p%d" % k) in missing:
            continue
        out.append(rbox(m, bone, "%s_planche%d" % (name, k), c + R0 @ np.array([(x0 + x1) / 2, 0, 0]),
                        (x1 - x0, 2 * sq + (k % 2) * P, th - (k % 2) * P), mat, R0))
    out.append(rbox(m, bone, "%s_croix" % name, c, (2 * sq, 2 * sq, th - 2 * P), mat, R0 @ rz(45.0)))
    seg = 2 * r * math.tan(math.radians(22.5)) + 2.5 * P
    for i in range(8):
        if i in missing:
            continue
        a = math.radians(i * 45.0)
        cc = c + R0 @ np.array([r * math.cos(a), r * math.sin(a), 0])
        t = th + 1.0 * P if i % 2 == 0 else th + 2.0 * P
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, 3 * P, t), {"all": "rim", "-y": "iron", "+y": rim_mat},
                        R0 @ rz(i * 45.0 + 90.0)))
    out.append(rbox(m, bone, "%s_moyeu" % name, c + R0 @ np.array([0, 0, th / 2 + 1.75 * P]), (0.2, 0.2, 2.5 * P), rim_mat,
                    R0 @ rz(22.5)))
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 3.25 * P]), (0.09, 0.09, 1.5 * P), cap_mat,
                    R0))
    return out


def beam(m, bone, name, a, b, w, h=None, mat="beam", roll=0.0, split_a=False, split_b=False, tip=None, seed=None,
         end_mat="end", splinter_mat="beam_l", ground=False, overlap=False):
    """Poutre de section w x h (largeur sur y local, epaisseur sur z local) de a a b (points du repere de l'os),
    tournee de roll autour de son axe. split_a / split_b = bout ECLATE : la poutre s'arrete tip avant le bout et des
    echardes (2 ou 3 quarts de section, en diagonale, longueurs inegales, bois clair) depassent jusqu'au point ;
    overlap = deux echardes diagonales qui se recouvrent au centre (pas de fente quand la piece passe devant une autre).
    Bouts en bois de bout (cernes). Renvoie {'corps': boite, 'R': matrice, 'L': longueur}."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    h = w if h is None else h
    d = b - a
    L = float(np.linalg.norm(d))
    R = frame_of(d, roll)
    rng = random.Random(seed if seed is not None else zlib.crc32(name.encode()))
    tip = tip if tip is not None else min(0.24, max(0.1, 1.3 * w))
    sa = tip if split_a else 0.0
    sb = tip if split_b else 0.0
    body = rbox(m, bone, name, a + R @ np.array([(sa + L - sb) / 2, 0, 0]), (L - sa - sb, w, h),
                {"all": mat, "+x": end_mat, "-x": end_mat}, R, ground=ground)
    out = {"corps": body, "R": R, "L": L, "a": a, "b": b}
    e, g = 1.1 / 64, 0.6 / 64
    if overlap:                 # deux echardes diagonales qui se recouvrent au centre (aucune fente vue de cote)
        quads = [(2, 2), (-2, -2)]
    elif min(w, h) >= 0.17:
        quads = [(1, 1), (-1, -1), (1, -1)]
    elif min(w, h) >= 0.12:
        quads = [(1, 1), (-1, -1)]
    elif w >= 0.115:            # piece plate : deux demi-sections (sur y), pleine epaisseur
        quads = [(1, 0), (-1, 0)]
    else:                       # piece fine : une seule pointe centree, plus mince
        quads = [(0, 0)]
    for side, s in (("a", sa), ("b", sb)):
        if not s:
            continue
        fr = [1.0, rng.uniform(0.45, 0.7), rng.uniform(0.2, 0.38)]
        rng.shuffle(fr)
        for k, (sy, sz) in enumerate(quads):
            li = max(0.04, s * fr[k])
            if abs(sy) == 2:
                g2 = 1.0 / 32
                y0, y1 = sorted((-sy / 2 * g2, sy / 2 * (w / 2 - e)))
                z0, z1 = sorted((-sz / 2 * g2, sz / 2 * (h / 2 - e)))
            else:
                y0, y1 = sorted((sy * g, sy * (w / 2 - e))) if sy else (-(w / 2 - e), w / 2 - e)
                z0, z1 = sorted((sz * g, sz * (h / 2 - e))) if sz else (-(h / 2 - e), h / 2 - e)
            back = 0.04 + 0.03 * k          # bouts noyes dans la poutre : decales d'une echarde a l'autre
            if side == "b":
                xa, xb = L - s - back, L - s + li
            else:
                xa, xb = s - li, s + back
            loc = np.array([(xa + xb) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
            mats = {"all": splinter_mat, "+x": end_mat, "-x": end_mat}
            out["echarde_%s%d" % (side, k)] = rbox(m, bone, "%s_echarde_%s%d" % (name, side, k), a + R @ loc,
                                                    (xb - xa, y1 - y0, z1 - z0), mats, R)
    return out


def crate(m, bone, name, x0, x1, y0, y1, z0, z1, plank="crate", frame="beam_l", fw=2.0 * P, broken=None, open_top=False,
          rivets=True, ground=True):
    """Caisse (reprise de necro_caisses_eventrees) : corps en planches, poteaux d'angle (debordent de fw/2), traverses
    hautes et basses, rivets ; broken = (x0, x1, y0, y1) : planches arrachees sur la face avant (interieur sombre en
    retrait, bords dechiquetes) ; open_top : caisse ouverte (rebord de 1.5 px, interieur sombre). Renvoie un dict."""
    out = {}
    kw = dict(ground=ground)
    if open_top:
        t = 1.5 * P
        out["fond"] = m.box(bone, name + "_rempli", x0 + t, y0, z0 + t, x1 - t, y1 - 0.12, z1 - t, {"all": plank, "+y": "void"}, **kw)
        out["av"] = m.box(bone, name + "_paroi_av", x0, y0, z1 - t, x1, y1, z1, {"all": plank, "-z": "wood_d", "+y": frame}, **kw)
        out["ar"] = m.box(bone, name + "_paroi_ar", x0, y0, z0, x1, y1, z0 + t, {"all": plank, "+z": "wood_d", "+y": frame}, **kw)
        out["g"] = m.box(bone, name + "_paroi_g", x0, y0, z0 + t, x0 + t, y1, z1 - t, {"all": plank, "+x": "wood_d", "+y": frame}, **kw)
        out["d"] = m.box(bone, name + "_paroi_d", x1 - t, y0, z0 + t, x1, y1, z1 - t, {"all": plank, "-x": "wood_d", "+y": frame}, **kw)
    elif broken:
        bx0, bx1, by0, by1 = broken
        ins = 1.5 * P
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1 - ins, {"all": plank, "+z": "void"}, **kw)
        ys = []
        y = y0
        k = 0
        while y < y1 - 1e-6:
            hh = min(0.2 + 0.03 * (k % 2), y1 - y)
            if y1 - (y + hh) < 0.05:
                hh = y1 - y
            ys.append((y, y + hh))
            y += hh
            k += 1
        for i, (a, b) in enumerate(ys):
            dz = 0.25 * P * (i % 2)
            if b <= by0 or a >= by1:
                out["planche%d" % i] = m.box(bone, "%s_planche%d" % (name, i), x0, a, z1 - ins, x1, b, z1 - dz, plank, **kw)
            else:
                jag = (i % 3) * 0.05
                if bx0 - jag > x0 + 0.05:
                    m.box(bone, "%s_planche%dg" % (name, i), x0, a, z1 - ins, bx0 - jag, b, z1 - dz,
                          {"all": plank, "+x": "end"}, **kw)
                if bx1 + jag < x1 - 0.05:
                    m.box(bone, "%s_planche%dd" % (name, i), bx1 + jag, a, z1 - ins, x1, b, z1 - dz,
                          {"all": plank, "-x": "end"}, **kw)
    else:
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1, plank, **kw)
    h = fw / 2
    for i, (cx, cz) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
        out["poteau%d" % i] = m.box(bone, "%s_poteau%d" % (name, i), cx - h, y0, cz - h, cx + h, y1 + P, cz + h,
                                    {"all": frame, "+y": "end"}, **kw)
    hr = h - 0.5 * P
    for nm, ya, yb in (("haut", y1 - fw, y1 + 0.5 * P), ("bas", y0, y0 + fw)):
        out["rail_av_" + nm] = m.box(bone, "%s_rail_av_%s" % (name, nm), x0 + h, ya, z1 - hr, x1 - h, yb, z1 + hr, frame, **kw)
        m.box(bone, "%s_rail_ar_%s" % (name, nm), x0 + h, ya, z0 - hr, x1 - h, yb, z0 + hr, frame, **kw)
        m.box(bone, "%s_rail_g_%s" % (name, nm), x0 - hr, ya, z0 + h, x0 + hr, yb, z1 - h, frame, **kw)
        m.box(bone, "%s_rail_d_%s" % (name, nm), x1 - hr, ya, z0 + h, x1 + hr, yb, z1 - h, frame, **kw)
    if rivets:
        for i, (cx, yy) in enumerate(((x0, y1 - fw / 2), (x1, y1 - fw / 2))):
            m.box(bone, "%s_rivet%d" % (name, i), cx - 0.5 * P, yy - 0.5 * P, z1 + h - 0.25 * P, cx + 0.5 * P, yy + 0.5 * P,
                  z1 + h + 0.5 * P, "iron", **kw)
    return out


def barrel(m, bone, name, c, r, h, mat="crate_v", top="wood_l", hoops=(0.18, 0.82), ground=True, open_top=False):
    """Tonneau octogonal debout : deux prismes carres (le second tourne de 45 deg, 1 px plus bas), cercles de fer
    (carre + carre tourne, decales de 1/3 px), couvercle en planches (ou ouvert : interieur sombre)."""
    x, y, z = c
    s = r * 0.93
    out = [m.box(bone, name + "_a", x - s, y, z - s, x + s, y + h, z + s, {"all": mat, "+y": "void" if open_top else top},
                 ground=ground)]
    out.append(rbox(m, bone, name + "_b", (x, y + (h - P) / 2, z), (2 * s, h - P, 2 * s), {"all": mat, "+y": "wood_d"},
                    ry(45.0), ground=ground))
    for i, f in enumerate(hoops):
        yy = y + h * f
        g = s + 0.5 * P
        out.append(m.box(bone, "%s_cercle%d" % (name, i), x - g, yy - 0.75 * P, z - g, x + g, yy + 0.75 * P, z + g, "iron",
                         ground=ground))
        out.append(rbox(m, bone, "%s_cercle%db" % (name, i), (x, yy, z), (2 * g, 2.1 * P, 2 * g), "iron", ry(45.0),
                        ground=ground))
    return out


def sack(m, bone, name, c, w, h, d, mat="sack", tie=True, ground=True):
    """Sac de toile debout : panse, epaules, col noue (corde) et bouchon froisse."""
    x, y, z = c
    out = [m.box(bone, name, x - w / 2, y, z - d / 2, x + w / 2, y + h * 0.7, z + d / 2, mat, ground=ground)]
    out.append(m.box(bone, name + "_epaule", x - w * 0.42, y + h * 0.7, z - d * 0.4, x + w * 0.42, y + h * 0.84, z + d * 0.4,
                     mat, ground=ground))
    out.append(m.box(bone, name + "_col", x - w * 0.16, y + h * 0.84, z - d * 0.15, x + w * 0.16, y + h, z + d * 0.15, mat,
                     ground=ground))
    if tie:
        out.append(m.box(bone, name + "_lien", x - w * 0.16 - 0.5 * P, y + h * 0.86, z - d * 0.15 - 0.5 * P,
                         x + w * 0.16 + 0.5 * P, y + h * 0.86 + P, z + d * 0.15 + 0.5 * P, "rope_h", ground=ground))
    return out


def sag_points(a, b, sag, n):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a + (b - a) * t
        p[1] -= sag * 4 * t * (1 - t)
        pts.append(p)
    return pts


def chain(m, bone, name, pts, link=0.16, w=0.09, t=0.04, step=None):
    """Chaine : maillons (boites a fente sombre peinte) le long de la polyligne pts, tournes de 90 deg un sur deux."""
    step = step or link * 0.8
    seg = [(np.asarray(pts[i], float), np.asarray(pts[i + 1], float)) for i in range(len(pts) - 1)]
    total = sum(float(np.linalg.norm(q - p)) for p, q in seg)
    out = []
    s = link / 2
    i = 0
    while s <= total - link / 2 + 1e-9:
        acc = 0.0
        for p, q in seg:
            ln = float(np.linalg.norm(q - p))
            if s <= acc + ln + 1e-9:
                c = p + (q - p) * ((s - acc) / ln)
                d = q - p
                break
            acc += ln
        R = frame_of(d, 90.0 * (i % 2))
        out.append(rbox(m, bone, "%s_%d" % (name, i), c, (link, w, t), {"all": "iron", "+z": "link", "-z": "link"}, R))
        s += step
        i += 1
    return out


def rope_line(m, bone, name, a, b, th=1.5 * P, mat="rope_h", sag=0.0, n=None):
    """Corde tendue (ou affaissee de sag) entre a et b : troncons tournes de section th (epaisseurs alternees)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = n or max(1, int(np.linalg.norm(b - a) / 0.25))
    pts = sag_points(a, b, sag, n)
    out = []
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        L = np.linalg.norm(q - p) + (th * 0.6 if n > 1 else 0.0)
        sz = th * (1.0 + 0.3 * (i % 2))
        out.append(rbox(m, bone, "%s_%d" % (name, i), (p + q) / 2, (L, sz, sz), mat, frame_of(q - p)))
    return out


def rock(m, bone, name, c, s, yaw=0.0, mat="block", y=0.0, tilt=0.0):
    """Pierre (boite biseautee) posee en (x, z), tailles s, tournee de yaw (et legerement penchee de tilt)."""
    x, z = c
    R = ry(yaw) @ rz(tilt)
    lift = 0.0
    if tilt:
        lift = abs(math.sin(math.radians(tilt))) * s[0] / 2
    return rbox(m, bone, name, (x, y + s[1] / 2 + lift, z), s, mat, R, ground=True)


def goods(m, bone, name, c, n, rx_, rz_, seed=1, kinds=("apple", "cabbage", "carrot", "cheese", "apple", "flour")):
    """Marchandises renversees : petits fruits, legumes, fromages, sacs de farine eparpilles dans l'ellipse."""
    rng = random.Random(seed)
    x0, z0 = c
    out = []
    sizes = {"apple": 0.11, "cabbage": 0.17, "carrot": 0.09, "cheese": 0.16, "flour": 0.14}
    placed_ = []
    for i in range(n):
        k = kinds[i % len(kinds)]
        s = sizes[k] * rng.uniform(0.85, 1.15)
        rad = s * (1.35 if k == "carrot" else 0.75)
        for _try in range(60):          # jamais deux pieces qui se touchent
            a = rng.uniform(0, 2 * math.pi)
            r = math.sqrt(rng.uniform(0.05, 1))
            x, z = x0 + r * rx_ * math.cos(a), z0 + r * rz_ * math.sin(a)
            if all(math.hypot(x - px, z - pz) > rad + pr + 0.01 for px, pz, pr in placed_):
                break
        else:
            continue
        placed_.append((x, z, rad))
        if k == "carrot":
            dims = (s * 2.4, s * 0.8, s * 0.8)
        elif k == "cheese":
            dims = (s, s * 0.55, s)
        else:
            dims = (s, s * 0.9, s)
        out.append(rbox(m, bone, "%s_%d" % (name, i), (x, dims[1] / 2, z), dims, k, ry(rng.uniform(0, 90)), ground=True))
    return out


def grass(m, name, c, s=0.32, h=None, yaw=0.0, kind="grass_a", bone=None):
    """Touffe d'herbe : deux PLANS croises (cut) de largeur s ; os detail."""
    bone = bone or m.detail
    h = h or s * MATERIALS[kind][2] / MATERIALS[kind][1]
    x, y, z = c
    R = ry(yaw + 20.0)
    a = m.plane(bone, name + "_a", "+z", x - s / 2, y, z, x + s / 2, y + h, z, kind, rot=R)
    R2 = ry(yaw + 20.0 + 90.0)
    b2 = m.plane(bone, name + "_b", "+z", x - s / 2, y, z, x + s / 2, y + h, z, kind, rot=R2)
    return a, b2


def moss_drip(m, name, key, x0, y_top, pos, length, width, kind="moss_drip", bone=None):
    """Rideau de mousse pendante (PLAN) colle devant une face."""
    bone = bone or m.detail
    if key in ("+z", "-z"):
        return m.plane(bone, name, "+z", x0, y_top - length, pos, x0 + width, y_top, pos, kind)
    return m.plane(bone, name, "+x", pos, y_top - length, x0, pos, y_top, x0 + width, kind)


def moss_cap(m, name, b, cover=0.75, th=1.5 * P, rng=None, bone=None):
    """Coussin de mousse pose sur le dessus de la boite b (deborde de 1/2 px)."""
    bone = bone or m.detail
    sx, sz = (b.hi[0] - b.lo[0]) * cover, (b.hi[2] - b.lo[2]) * cover
    cx, cz = (b.lo[0] + b.hi[0]) / 2, (b.lo[2] + b.hi[2]) / 2
    if rng is not None and cover < 1:
        cx += rng.uniform(-1, 1) * ((b.hi[0] - b.lo[0]) - sx) / 2
        cz += rng.uniform(-1, 1) * ((b.hi[2] - b.lo[2]) - sz) / 2
    return m.box(bone, name, cx - sx / 2 - P / 2, b.hi[1] - P / 2, cz - sz / 2 - P / 2, cx + sx / 2 + P / 2,
                 b.hi[1] + th, cz + sz / 2 + P / 2, "moss")


def debris(m, name, cx, cz, rx_, rz_, n=7, seed=1, mats=("soil", "soil", "stone"), bone=None, hmax=2.5):
    """Petits debris au sol (jamais une plateforme) : n dalles basses irregulieres (1 a hmax px) semees dans
    l'ellipse (cx, cz, rx, rz) sur une grille de 1/16."""
    bone = bone or m.detail
    rng = random.Random(seed)
    out = []
    heights = [0.75 + 0.5 * i for i in range(int((hmax - 0.75) / 0.5) + 1)]
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0, 1))
        x, z = cx + r * rx_ * math.cos(a), cz + r * rz_ * math.sin(a)
        sx, sz = rng.choice((3, 4, 5, 6, 7)) * P, rng.choice((3, 4, 5, 6)) * P
        h = heights[i % len(heights)] * P
        mat = mats[i % len(mats)]
        out.append(m.box(bone, "%s_%d" % (name, i), snap(x - sx / 2), 0, snap(z - sz / 2), snap(x + sx / 2), h,
                         snap(z + sz / 2), mat))
    return out


def strip(m, n, x0, x1, y_top, length, z, mat, axis="z"):
    """Lambeau de toile qui pend et ONDULE : os wave_<n> (plan x-y a z, rotation autour de X) ou wavez_<n> (axis
    'x' : plan z-y a x = z, de x0 a x1 en z), pivot au bord HAUT ; le bas reste au-dessus du sol."""
    length = min(length, y_top - 0.02)
    if axis == "z":
        bn = m.bone("wave_%d" % n, pivot=((x0 + x1) / 2, y_top, z))
        return m.plane(bn, "toile_%d" % n, "+z", x0, y_top - length, z, x1, y_top, z, mat)
    bn = m.bone("wavez_%d" % n, pivot=(z, y_top, (x0 + x1) / 2))
    return m.plane(bn, "toile_%d" % n, "+x", z, y_top - length, x0, z, y_top, x1, mat)



# ---------------------------------------------------------------- pieces du groupe F (trebuchets et elements)
def band(m, bone, name, bm, s, width=0.09, pad=0.5 * P, mat="iron", w=None, h=None):
    """Bague autour de la poutre bm (resultat de beam) a la distance s de son point de depart : boite tournee comme
    la poutre, de largeur `width` le long de la poutre, debordant de `pad` sur les quatre faces (fer ou corde)."""
    R = bm["R"]
    body = bm["corps"]
    ww = (body.hi[1] - body.lo[1]) if w is None else w
    hh = (body.hi[2] - body.lo[2]) if h is None else h
    a = bm["a"]
    return rbox(m, bone, name, a + R @ np.array([s, 0.0, 0.0]), (width, ww + 2 * pad, hh + 2 * pad), mat, R)


def plate(m, bone, name, c, key, size=(0.36, 0.36), th=0.05, cross=True, R=None):
    """Ferrure plate (plaque de fer boulonnee, croix en X laiton) posee sur une face de normale `key` ; c = centre de
    la plaque ; size = (largeur, hauteur) dans le plan de la face."""
    k, sgn = fd._axis(key)
    dims = [0, 0, 0]
    o = [j for j in range(3) if j != k]
    dims[k] = th
    if k == 1:
        dims[o[0]], dims[o[1]] = size
    else:
        dims[1] = size[1]
        dims[o[0] if o[0] != 1 else o[1]] = size[0]
    img = "plate_x" if cross else "plate"
    mats = {"all": "iron", key: img}
    if R is None:
        return m.cbox(bone, name, c, dims, mats)
    return rbox(m, bone, name, c, dims, mats, R)


def stone_ball(m, bone, name, c, d, mats=None, R=None, ground=False, tiers=7):
    """Boulet de pierre en VOXELS (sphere a etages) de diametre d, centre c : `tiers` etages empiles dont la largeur
    suit le profil d'une sphere ; chaque etage = croix de deux paves (empreinte octogonale), demi-largeurs alternees
    d'un etage a l'autre et bords horizontaux decales (-0.02 / 0 / +0.02 / +0.04 : aucune face coplanaire) ;
    pierre plus SOMBRE vers le bas, moussue en haut. R = rotation (os tourne autour du centre)."""
    c = np.asarray(c, float)
    if R is not None and not np.allclose(R, np.eye(3)):
        bone = m.bone(name + "_rot", parent=bone, pivot=tuple(c), rot=R)
    mats = mats or ("ball_dk2", "ball_dk", "ball_t", "ball_t", "ball_t", "ball_tm", "ball_tm")
    r, h = d / 2, d / tiers
    out = []
    for k in range(tiers):
        yk = c[1] - r + k * h
        yc = yk + h / 2 - c[1]
        w = 2 * math.sqrt(max(r * r - yc * yc, (0.3 * r) ** 2))
        s = w * (0.58 if k % 2 == 0 else 0.68)
        mat = mats[min(len(mats) - 1, k * len(mats) // tiers)]
        out.append(m.box(bone, "%s_e%da" % (name, k), c[0] - w / 2, yk - 0.02, c[2] - s / 2, c[0] + w / 2, yk + h + 0.02,
                         c[2] + s / 2, mat, ground=ground))
        out.append(m.box(bone, "%s_e%db" % (name, k), c[0] - s / 2, yk, c[2] - w / 2, c[0] + s / 2, yk + h + 0.04,
                         c[2] + w / 2, mat, ground=ground))
    return out


def counterweight(m, bone, name, top, wtop=1.3, h=0.95, stones=True, rng=None, corners=False):
    """Caisse de contrepoids (case 01) : evasee (large en haut, etroite en bas) en trois etages de planches
    verticales, bandage de fer en haut et en bas, ferrures d'angle boulonnees, rivets ; pierres qui depassent du
    haut. top = (x, y, z) du centre du DESSUS. Renvoie les coins hauts (points d'attache des chaines)."""
    x, y, z = top
    rng = rng or random.Random(27)
    layers = ((wtop, 0.34), (wtop - 0.12, 0.3), (wtop - 0.26, h - 0.64))
    yy = y
    for i, (w, hh) in enumerate(layers):
        m.box(bone, "%s_etage%d" % (name, i), x - w / 2, yy - hh, z - w / 2, x + w / 2, yy, z + w / 2,
              {"all": "crate_v", "+y": "wood_d" if i == 0 else "crate_v", "-y": "wood_d"}, ground=False)
        yy -= hh
    # bandages de fer : haut (deborde), bas (autour de l'etage inferieur)
    g = wtop / 2 + 0.03
    m.box(bone, name + "_bandage_haut", x - g, y - 0.1, z - g, x + g, y + 0.02, z + g, {"all": "iron", "+y": "iron"},
          ground=False)
    w2 = layers[2][0] / 2 + 0.03
    m.box(bone, name + "_bandage_bas", x - w2, yy + 0.02, z - w2, x + w2, yy + 0.12, z + w2, "iron", ground=False)
    w1 = layers[1][0] / 2 + 0.025
    ym = y - layers[0][1]
    m.box(bone, name + "_bandage_mil", x - w1, ym - 0.08, z - w1, x + w1, ym, z + w1, "iron", ground=False)
    # ferrures (plaques boulonnees sur les faces avant / arriere, sous le bandage haut) ; corners : cornieres de fer
    # verticales aux quatre angles de l'etage haut (les plaques se rapprochent alors du milieu)
    px = wtop / 2 - (0.34 if corners else 0.12)
    for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        key = "+z" if sz > 0 else "-z"
        plate(m, bone, "%s_ferrure%d" % (name, i), (x + sx * px, y - 0.22, z + sz * (wtop / 2 + 0.025)),
              key, (0.2, 0.2), 0.04, cross=False)
        if corners:
            cx, cz = x + sx * (wtop / 2 - 0.005), z + sz * (wtop / 2 - 0.005)
            m.box(bone, "%s_corniere%d" % (name, i), cx - 0.055, y - 0.32, cz - 0.055, cx + 0.055, y - 0.08, cz + 0.055,
                  "iron", ground=False)
    if stones:
        for i, (dx, dz, s, yaw) in enumerate(((-0.28, -0.22, 0.34, 12), (0.22, 0.18, 0.3, -20), (0.3, -0.3, 0.24, 33),
                                              (-0.2, 0.3, 0.26, 50))):
            rbox(m, bone, "%s_pierre%d" % (name, i), (x + dx, y + 0.02 + 0.05 * (i % 2), z + dz), (s, 0.16, s * 0.9),
                 "block_g" if i % 2 else "block", ry(yaw))
    return [(x + sx * (wtop / 2 - 0.08), y + 0.02, z + sz * (wtop / 2 - 0.08)) for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1))]


def spool(m, bone, name, c, r=0.4, length=0.72, axis="x", turns=True):
    """Bobine de corde (case 01 / 03) d'axe x : deux flasques octogonales (deux carres a 45 deg, planches), tambour
    garni de corde enroulee (spires octogonales alternees), axe de fer qui depasse. c = centre."""
    c = np.asarray(c, float)
    Ra = np.eye(3) if axis == "x" else ry(90.0)
    out = []
    fl = 0.09
    for k, sx in enumerate((-1, 1)):
        cc = c + Ra @ np.array([sx * (length / 2 - fl / 2), 0, 0])
        out.append(rbox(m, bone, "%s_flasque%d" % (name, k), cc, (fl, 2 * r * 0.92, 2 * r * 0.92),
                        {"all": "wood_l", "+x": "wood_lv", "-x": "wood_lv"}, Ra))
        out.append(rbox(m, bone, "%s_flasque%db" % (name, k), cc, (fl - 0.04, 2 * r * 0.92, 2 * r * 0.92),
                        {"all": "wood_l", "+x": "wood_lv", "-x": "wood_lv"}, Ra @ rx(45.0)))
    rr = r * 0.72
    inner = length - 2 * fl
    # tambour : deux prismes de corde croises a 45 deg (bouts noyes dans les flasques), deux spires en relief
    out.append(rbox(m, bone, name + "_corde", c, (inner + 0.09, 2 * rr, 2 * rr), "rope", Ra @ rx(22.5)))
    out.append(rbox(m, bone, name + "_corde_b", c, (inner - 0.04, 2 * rr, 2 * rr), "rope_h", Ra @ rx(67.5)))
    for i, (x0, ln, ang) in enumerate(((-inner * 0.22, 0.1, 10.0), (inner * 0.2, 0.14, 55.0))):
        out.append(rbox(m, bone, "%s_spire%d" % (name, i), c + Ra @ np.array([x0, 0, 0]), (ln, 2 * rr + 0.05, 2 * rr + 0.05),
                        "rope_h", Ra @ rx(ang)))
    out.append(rbox(m, bone, name + "_axe", c, (length + 0.16, 0.09, 0.09), "iron", Ra))
    return out


def lumber(m, bone, name, c, n=3, L=1.2, s=0.22, yaw=0.0, seed=1, mat="beam"):
    """Pile de poutres de reserve (case 01) : n poutres equarries couchees, decalees, bouts en bois de bout, une
    planche de travers dessus."""
    rng = random.Random(seed)
    x, z = c
    out = []
    Ry = ry(yaw)
    for i in range(n):
        dz = (i - (n - 1) / 2) * (s + 0.02)
        dx = rng.uniform(-0.12, 0.12)
        p = np.array([x, s / 2, z]) + Ry @ np.array([dx, 0, dz])
        p[1] -= 0.025 * (i % 2)
        out.append(rbox(m, bone, "%s_%d" % (name, i), p, (L - 0.1 * (i % 2), s - 0.05 * (i % 2), s),
                        {"all": mat, "+x": "end", "-x": "end"}, Ry @ ry(rng.uniform(-4, 4)), ground=True))
    for i in range(max(1, n - 2)):
        p = np.array([x, s - 0.025 + s * 0.45, z]) + Ry @ np.array([rng.uniform(-0.2, 0.2), 0, (i - (n - 3) / 2) * (s + 0.02)])
        out.append(rbox(m, bone, "%s_dessus%d" % (name, i), p, (L * 0.7, s * 0.9, s * 0.95),
                        {"all": mat, "+x": "end", "-x": "end"}, Ry @ ry(rng.uniform(8, 14))))
    return out


# ---------------------------------------------------------------- rendu
def visible(chain, variant):
    if variant is None:
        return True
    for nm in chain:
        if nm.startswith("only_") and nm.split("_")[1] != variant:
            return False
    return True


def is_detail(chain):
    """Os detail* (masques au loin par le rendu Java) : exclus de la couverture des trous."""
    return any(n.startswith("detail") for n in chain)


def faces_variant(model, variant):
    return [f for f in DA.faces_of(model) if visible(f["chain"], variant)]


def quads(model, variant=None, hide_detail=False):
    out = []
    for f in faces_variant(model, variant):
        if hide_detail and is_detail(f["chain"]):
            continue
        out.append((f["corners"], f["uvs"], f["glow"], 0))
    return out


def render(model, tex, W, H, eye, target, fov=30, ortho=None, bg=(26, 24, 30), variant=None):
    return DL.render(quads(model, variant), np.asarray(tex).astype(float), W, H, eye, target, fov=fov, ortho=ortho, bg=bg)


def cam(model, yaw=-24.0, pitch=24.0, dist=None, fov=26.0, cy=None):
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


def icon_png(model, tex, path, yaw=-24.0, pitch=24.0, variant=None):
    """Icone 16x16 : rendu 3/4 sur-echantillonne (64 px), fond transparent, reduit par moyenne des pixels couverts."""
    S = 64
    key = (255, 0, 255)
    cm = cam(model, yaw, pitch, fov=24)
    im = np.asarray(render(model, tex, S, S, bg=key, variant=variant, **cm)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 5:
                c = blk[cov].mean(0)
                c = np.clip((c - 70) * 1.25 + 84, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = np.zeros_like(a)
    edge[1:, :] |= a[:-1, :]
    edge[:-1, :] |= a[1:, :]
    edge[:, 1:] |= a[:, :-1]
    edge[:, :-1] |= a[:, 1:]
    edge &= ~a
    out[edge] = (24, 18, 28, 255)          # contour sombre : lisible sur tous les fonds d'inventaire
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)
    return out


# ---------------------------------------------------------------- audit (portes / forge + plans), par variante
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


def is_cut(name):
    return DA.is_cut(name)


def hole_spots(model, tex, variant=None):
    """Trous parasites (methode de forge_audit.holes) avec leur position : [(vue, aire, u, v)] ; plans cut_* et os
    detail exclus de la couverture."""
    faces = [f for f in faces_variant(model, variant) if not is_cut(f["el"]) and not is_detail(f["chain"])]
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


def _cut_regions(A):
    return [A.regions[n] for n in CUT]


def plane_defects(model, A):
    """Plans : un element d'epaisseur < 1/64 doit avoir UNE seule face, perpendiculaire a son axe fin, et s'appeler
    cut_* ; un element cut_* doit etre un plan dont la face prend un materiau 'cut' declare."""
    bad = []
    regs = _cut_regions(A)
    axes = {"west": 0, "east": 0, "up": 1, "down": 1, "north": 2, "south": 2}
    for e in model["elements"]:
        s = np.abs(np.array(e["to"], float) - np.array(e["from"], float)) / 16
        drawn = [k for k, v in e["faces"].items() if v.get("texture") is not None]
        thin = [k for k in range(3) if s[k] < MIN_GAP - 1e-6]
        if thin:
            if len(thin) > 1 or len(drawn) != 1 or axes[drawn[0]] != thin[0] or not is_cut(e["name"]):
                bad.append(("plan invalide", e["name"]))
        if is_cut(e["name"]):
            if not thin or len(drawn) != 1:
                bad.append(("cut_ hors plan", e["name"]))
                continue
            u1, v1, u2, v2 = e["faces"][drawn[0]]["uv"]
            ok = any(U - 1e-6 <= min(u1, u2) and max(u1, u2) <= U + w + 1e-6 and V - 1e-6 <= min(v1, v2)
                     and max(v1, v2) <= V + h + 1e-6 for U, V, w, h in regs)
            if not ok:
                bad.append(("cut_ hors materiau decoupe", e["name"]))
    return bad


FAST = ("rouge",)


def audit(model, texs, required=(), verbose=True, max_cubes=400, variants=VARIANTS):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et ceux des
    autres caches). Renvoie le rapport ; rep["defects"] doit valoir 0."""
    A = atlas()
    rep = {"per": {}}
    total = 0
    for v in variants:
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
    rep["planes"] = plane_defects(model, A)
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    names = set()
    numbered = {}
    for g, parent in _bones(model):
        n = g["name"]
        names.add(n)
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        subs = [c for c in g["children"] if isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or subs:
                probs.append("os fx non vide: " + n)
            if len(n.split("_")) < 3 or n.split("_")[1] not in FX_TYPES:
                probs.append("type fx inconnu: " + n)
            if parent is None or parent is not model["outliner"][0]:
                probs.append("os fx hors racine: " + n)
        if n.startswith(ANIM) or n.startswith("pulse_"):
            if parent is not model["outliner"][0]:
                probs.append("os anime hors racine: " + n)
            if "rotation" in g and any(abs(x) > 1e-6 for x in g["rotation"]):
                probs.append("os anime tourne au repos: " + n)
            if not cubes:
                probs.append("os anime sans cube: " + n)
            if n in numbered:
                probs.append("os anime en double: " + n)
            numbered[n] = 1
            if cubes:
                pts = []
                for e in cubes:
                    pts.append(np.array(e["from"], float))
                    pts.append(np.array(e["to"], float))
                ys = np.array(pts)[:, 1] / 16
                py = g["origin"][1] / 16
                if n.startswith(("sway_", "wave_", "wavez_")) and py < ys.max() - P - 1e-6:
                    probs.append("pivot de %s sous le haut de ses cubes (%.3f < %.3f)" % (n, py, ys.max()))
                if n.startswith("flicker_") and py > ys.min() + P + 1e-6:
                    probs.append("pivot de %s au-dessus de la base de la flamme" % n)
        if n.startswith(("pulse_", "flicker_")):
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
        if n.startswith("only_"):
            if n.split("_")[1] not in VARIANTS or len(n.split("_")) < 3:
                probs.append("os only mal nomme: " + n)
            if not cubes and not subs:
                probs.append("os only sans cube: " + n)
            if any(isinstance(c, dict) and (c["name"].startswith(ANIM) or c["name"].startswith(("fx_", "pulse_")))
                   for c in g["children"]):
                probs.append("os anime / fx dans un os only: " + n)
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
    rep["planes_n"] = sum(1 for e in model["elements"] if is_cut(e["name"]))
    rep["only"] = sorted(n for n in names if n.startswith("only_"))
    rep["anim"] = sorted(n for n in names if n.startswith(ANIM) or n.startswith("pulse_"))
    rep["fx"] = sorted(n for n in names if n.startswith("fx_"))
    rep["defects"] = total + len(rep["thin"]) + len(rep["planes"]) + len(probs)
    if verbose:
        for v in variants:
            pv_ = rep["per"][v]
            print("  AUDIT %s [%s]: coplanaires=%d alpha=%d texels_alpha=%d trous=%d" % (
                model["name"], v, len(pv_["coplanar"]), len(pv_["alpha"]), pv_["alpha_texels"], len(pv_["holes"])))
            for p in pv_["coplanar"][:8]:
                print("     %s.%s ~ %s.%s d=%.4fpx" % p)
            for p in pv_["alpha"][:6]:
                print("     alpha %s.%s n=%d" % p)
            for h in pv_["holes"][:6]:
                print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
        print("  AUDIT %s: cubes=%d (plans %d) fins=%d plans_invalides=%s contrat=%s" % (
            model["name"], rep["cubes"], rep["planes_n"], len(rep["thin"]), rep["planes"][:6], probs))
        print("  AUDIT %s: anim=%s fx=%s only=%s" % (model["name"], rep["anim"], rep["fx"], rep["only"]))
        print("  AUDIT %s DEFAUTS = %d" % (model["name"], rep["defects"]))
    return rep


def _rot_ok(m, bx):
    """La boite tournee bx (apres modification) n'a-t-elle aucune paire de faces paralleles < 1/64, ni ne passe sous
    le sol ?"""
    model = m.to_json(b"")
    faces = DA.faces_of(model)
    mine = [f for f in faces if f["el"] == bx.name]
    if not mine or min(f["corners"][:, 1].min() for f in mine) < -1e-6:
        return False
    for f, g, dd in DA.parallel_pairs(faces):
        if f["el"] == bx.name or g["el"] == bx.name:
            if visible(f["chain"], bx.only) or visible(g["chain"], bx.only):
                return False
    return True


def _edge_boxes(m, model, v, spot, byname, tol=2.5 / 64):
    """Boites dont un bord projete passe a moins de tol du trou (vue, aire, u, v)."""
    view, area, u, vv = spot
    d, r, up = FA.view_basis(FA.VIEW_DIRS[view])
    p = np.array([u, vv])
    out = []
    for f in faces_variant(model, v):
        if is_detail(f["chain"]) or is_cut(f["el"]):
            continue
        c = f["corners"]
        X = np.stack([c @ r, c @ up], 1)
        best = 9.0
        for i in range(4):
            a, b = X[i], X[(i + 1) % 4]
            t = np.clip(np.dot(p - a, b - a) / max(1e-12, np.dot(b - a, b - a)), 0, 1)
            best = min(best, float(np.linalg.norm(a + t * (b - a) - p)))
        if best < tol:
            out.extend(byname.get(f["el"], ()))
    return out


class _PairSet(frozenset):
    def __le__(self, other):
        return self.issubset(other)


def _count_defects(m):
    """(nombre de trous, ensemble des paires coplanaires, modele) ; seuls les tissus changent d'une couleur a l'autre
    (plans exclus de la couverture) : la variante rouge suffit pour reboucher (l'audit final passe les 6 atlas)."""
    model = m.to_json(b"")
    A = m.atlas
    holes = sum(len(hole_spots(model, A.base[v], v)) for v in FAST)
    cop = _PairSet((v, f["el"], f["fname"], g["el"], g["fname"]) for v in FAST
                   for f, g, dd in DA.parallel_pairs(faces_variant(model, v)))
    return holes, cop, model


def _low(m, bx):
    """Plus bas point (monde) d'une boite (tournee ou non, dans son os)."""
    c, half = (bx.lo + bx.hi) / 2, (bx.hi - bx.lo) / 2
    R = np.eye(3) if bx.rot is None else bx.rot
    return min(m._world(bx.bone, c + R @ (half * np.array([sx, sy, sz])))[1]
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))


def _grow_rot(m, bx):
    """Allonge de 1/64 par bout une boite tournee (sauf si elle passerait sous le sol)."""
    k = int(np.argmax(bx.hi - bx.lo))
    lo, hi = bx.lo.copy(), bx.hi.copy()
    bx.lo[k] -= P / 4
    bx.hi[k] += P / 4
    if _low(m, bx) < -1e-6:
        bx.lo, bx.hi = lo, hi


def fix_holes(m, passes=10, verbose=True):
    """Ferme les trous parasites (fentes de rasterisation, piqures entre pieces) : pour chaque trou, les boites dont
    un BORD projete touche le trou sont candidates ; un detail only_<v> en cause est retire, sinon la plus petite
    boite candidate grossit de 1/64 par cote (boite alignee, puis resolveur) ou s'allonge de 1/64 par bout (boite
    tournee). Une passe n'est gardee que si elle diminue les trous sans creer de paire coplanaire."""
    tried = set()
    holes0, cop0, model = _count_defects(m)
    kept = []
    for it in range(passes):
        if not holes0:
            break
        byname = {}
        for b in m.boxes:
            byname.setdefault(b.name, []).append(b)
        A = m.atlas
        acts = {}
        for v in FAST:
            for spot in hole_spots(model, A.base[v], v):
                boxes = _edge_boxes(m, model, v, spot, byname)
                own = [bx for bx in boxes if bx.only == v]
                if own:
                    bx = min(own, key=lambda q: float(np.prod(q.hi - q.lo)))
                    acts[id(bx)] = ("drop", bx)
                    continue
                cands = sorted([bx for bx in boxes if not bx.only and bx.plane is None and id(bx) not in tried
                                and float((bx.hi - bx.lo).max()) < 6.0],
                               key=lambda q: float(np.prod(q.hi - q.lo)))
                if cands:
                    acts.setdefault(id(cands[0]), ("grow", cands[0]))
        if not acts:
            break
        snap = [(bx, bx.lo.copy(), bx.hi.copy()) for bx in m.boxes]
        removed = []
        for kind, bx in acts.values():
            tried.add(id(bx))
            if kind == "drop":
                m.boxes.remove(bx)
                bx.bone.boxes.remove(bx)
                removed.append(bx)
            elif bx.rot is None:
                bx.lo = bx.lo - P / 4
                bx.hi = bx.hi + P / 4
                if bx.lo[1] < 0:
                    bx.lo[1] = 0.0
            else:
                _grow_rot(m, bx)
        m.resolve(verbose=False)
        holes1, cop1, model1 = _count_defects(m)
        if not (holes1 < holes0 and cop1 <= cop0) and len(acts) > 1:
            # la passe groupee echoue : on essaie chaque action seule
            for bx in removed:
                m.boxes.append(bx)
                bx.bone.boxes.append(bx)
            for bx, lo, hi in snap:
                bx.lo, bx.hi = lo, hi
            removed = []
            for kind, bx in list(acts.values()):
                snap1 = [(q, q.lo.copy(), q.hi.copy()) for q in m.boxes]
                if kind == "drop":
                    m.boxes.remove(bx)
                    bx.bone.boxes.remove(bx)
                elif bx.rot is None:
                    bx.lo = bx.lo - P / 4
                    bx.hi = bx.hi + P / 4
                    if bx.lo[1] < 0:
                        bx.lo[1] = 0.0
                else:
                    _grow_rot(m, bx)
                m.resolve(verbose=False)
                h2, c2, mod2 = _count_defects(m)
                if h2 < holes0 and c2 <= cop0:
                    kept.append(bx.name)
                    if verbose:
                        print("  fix_holes passe %d: trous %d -> %d (%s seul)" % (it + 1, holes0, h2, bx.name))
                    holes0, cop0, model = h2, c2, mod2
                else:
                    if kind == "drop":
                        m.boxes.append(bx)
                        bx.bone.boxes.append(bx)
                    for q, lo, hi in snap1:
                        q.lo, q.hi = lo, hi
            m.resolve(verbose=False)
            model = m.to_json(b"")
            continue
        if holes1 < holes0 and cop1 <= cop0:
            kept.extend(bx.name for _k, bx in acts.values())
            if verbose:
                print("  fix_holes passe %d: trous %d -> %d (%s)" % (it + 1, holes0, holes1,
                                                                 ", ".join(sorted({bx.name for _k, bx in acts.values()}))[:160]))
            holes0, cop0, model = holes1, cop1, model1
        else:
            for bx in removed:
                m.boxes.append(bx)
                bx.bone.boxes.append(bx)
            for bx, lo, hi in snap:
                bx.lo, bx.hi = lo, hi
            m.resolve(verbose=False)
            model = m.to_json(b"")
            if verbose:
                print("  fix_holes passe %d: annulee (trous %d -> %d, coplanaires %d -> %d)" % (it + 1, holes0, holes1,
                                                                                            len(cop0), len(cop1)))
    return kept






# ---------------------------------------------------------------- controle des animations (echantillonnage preview.py)
def _posed_elements(model, times):
    """Chaque element du modele dans la pose (animation -> instant) : [(element, noms des os (interieur d'abord),
    coins 2 x 2 x 2 x 3 en blocs du monde)] ; meme transformation que tools/preview.py build_mesh (reference de
    BbModel : rotation + echelle autour de l'origine de l'os, puis decalage)."""
    pose = PV.bone_pose(model, times)
    elements = {e["uuid"]: e for e in model["elements"]}
    out = []

    def tf(p, chain):
        for g in chain:
            o = np.array(g["origin"], float)
            rot = np.array(g.get("rotation", [0, 0, 0]), float)
            r_add, p_add, sc = pose.get(g["name"], (np.zeros(3), np.zeros(3), np.ones(3)))
            p = PV.rot_zyx(rot + r_add) @ ((p - o) * sc) + o + p_add
        return p

    def walk(g, chain):
        chain = [g] + chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
            else:
                e = elements[ch]
                f, t = np.array(e["from"], float), np.array(e["to"], float)
                o = np.array(e.get("origin", [0, 0, 0]), float)
                R = PV.rot_zyx(e.get("rotation", [0, 0, 0]))
                C = np.zeros((2, 2, 2, 3))
                for i in range(2):
                    for j in range(2):
                        for k in range(2):
                            q = np.array([(f, t)[i][0], (f, t)[j][1], (f, t)[k][2]])
                            q = tf(R @ (q - o) + o, chain)
                            C[i, j, k] = (-q[0] / 16, q[1] / 16, -q[2] / 16)
                out.append((e, [x["name"] for x in chain], C))
    for g in model["outliner"]:
        walk(g, [])
    return out


def bone_world(model, times, bone):
    """Position (blocs du monde) du pivot de l'os `bone` dans la pose."""
    pose = PV.bone_pose(model, times)

    def find(g, chain):
        chain = [g] + chain
        if g["name"] == bone:
            return chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                r = find(ch, chain)
                if r:
                    return r
        return None
    chain = None
    for g in model["outliner"]:
        chain = chain or find(g, [])
    p = np.array(chain[0]["origin"], float)
    for g in chain:
        o = np.array(g["origin"], float)
        rot = np.array(g.get("rotation", [0, 0, 0]), float)
        r_add, p_add, sc = pose.get(g["name"], (np.zeros(3), np.zeros(3), np.ones(3)))
        p = PV.rot_zyx(rot + r_add) @ ((p - o) * sc) + o + p_add
    return np.array([-p[0] / 16, p[1] / 16, -p[2] / 16])


def _moving_names(m):
    out = set()

    def walk(b, inside):
        inside = inside or getattr(b, "moving", False)
        if inside:
            out.add(b.name)
        for c in b.children:
            walk(c, inside)
    walk(m.root, False)
    return out


def _sample_points(C):
    """Coins, centre, milieux des aretes et des faces d'un element pose (21 + 6 points)."""
    pts = [C[i, j, k] for i in range(2) for j in range(2) for k in range(2)]
    c = C.mean(axis=(0, 1, 2))
    pts.append(c)
    for a in range(3):
        for u in range(2):
            for v in range(2):
                idx = [slice(None)] * 3
                o = [ax for ax in range(3) if ax != a]
                idx[o[0]], idx[o[1]] = u, v
                pts.append(C[tuple(idx)].mean(axis=0))
        for u in range(2):
            idx = [slice(None)] * 3
            idx[a] = u
            pts.append(C[tuple(idx)].reshape(-1, 3).mean(axis=0))
    return np.array(pts)


def _obb_arrays(obbs):
    if not obbs:
        return None
    names = [o[0] for o in obbs]
    O = np.array([o[1] for o in obbs])
    AX = np.array([o[2] for o in obbs])          # (S, 3 axes, 3)
    L = np.array([o[3] for o in obbs])           # (S, 3)
    return names, O, AX, L


def _inside_obbs(pts, ob, margin):
    """Noms des boites orientees ob dont un point de pts est a plus de margin a l'interieur."""
    if ob is None:
        return []
    names, O, AX, L = ob
    d = pts[None, :, :] - O[:, None, :]                       # (S, N, 3)
    pr = np.einsum("snk,sak->sna", d, AX)                     # (S, N, 3)
    inside = np.all((pr > margin) & (pr < L[:, None, :] - margin), axis=2).any(axis=1)
    return [names[i] for i in np.nonzero(inside)[0]]


def anim_audit(m, model, step=0.05, margin=0.035, verbose=True):
    """Controle automatique des animations du modele m : (1) pistes sur des os existants, os mobiles jamais
    prefixes wave_ / sway_ ..., evenements de types connus, points nommes declares, instants dans la duree ;
    (2) a chaque pas de temps : aucune piece mobile sous le sol (y < -0.02) ; aucune piece mobile qui TRAVERSE une
    piece fixe (points d'echantillonnage d'un element mobile a plus de `margin` a l'interieur d'un element fixe,
    hors articulations m.joints) ; (3) pose finale « hold » / derniere image coherente (os presents). Renvoie un
    rapport {defects, clips, ground, contract}."""
    probs = []
    names = {g["name"] for g, _p in _bones(model)}
    moving = _moving_names(m)
    for a in m.anims:
        if a.loop not in ("once", "hold", "loop"):
            probs.append("boucle inconnue: %s" % a.loop)
        for bname, chans in a.tracks.items():
            if bname not in names:
                probs.append("%s: os absent %s" % (a.name, bname))
            if bname.startswith(ANIM) or bname.startswith(("pulse_", "fx_", "detail")):
                probs.append("%s: os %s anime par NecroRig ou special" % (a.name, bname))
            for ch, keys in chans.items():
                for t, _v in keys:
                    if t < -1e-6 or t > a.length + 1e-6:
                        probs.append("%s: instant %.3f hors duree" % (a.name, t))
        for e in a.events:
            if e[1] not in EVENT_TYPES:
                probs.append("%s: evenement inconnu %s" % (a.name, e[1]))
            if len(e) > 2 and e[2] not in names:
                probs.append("%s: point %s absent" % (a.name, e[2]))
            if e[0] < 0 or e[0] > a.length + 1e-6:
                probs.append("%s: evenement hors duree %s" % (a.name, e))
    # pieces fixes (pose de repos), boites orientees
    static = []
    for e, chain, C in _posed_elements(model, {}):
        if any(n in moving for n in chain) or is_cut(e["name"]) or any(n.startswith("detail") for n in chain):
            continue
        o = C[0, 0, 0]
        ax = [C[1, 0, 0] - o, C[0, 1, 0] - o, C[0, 0, 1] - o]
        L = [float(np.linalg.norm(v)) for v in ax]
        if min(L) < 2 * margin + 1e-3:
            continue
        static.append((e["name"], o, [v / l for v, l in zip(ax, L)], L))
    clips, ground = {}, {}
    joints = list(m.joints)
    sob = _obb_arrays(static)
    pairs = list(getattr(m, "pairs", ()))
    for a in m.anims:
        n = int(round(a.length / step))
        for i in range(n + 1):
            t = min(a.length, i * step)
            posed = _posed_elements(model, {a.name: t})
            # pieces mobiles entre elles (paires declarees m.pairs : (os A, os B, prefixes B exclus))
            for ba, bb_, excl in pairs:
                obbs = []
                for e, chain, C in posed:
                    if chain[0] != bb_ or is_cut(e["name"]) or any(e["name"].startswith(x) for x in excl):
                        continue
                    o = C[0, 0, 0]
                    ax = [C[1, 0, 0] - o, C[0, 1, 0] - o, C[0, 0, 1] - o]
                    L = [float(np.linalg.norm(v)) for v in ax]
                    if min(L) < 2 * margin + 1e-3:
                        continue
                    obbs.append((e["name"], o, [v / l for v, l in zip(ax, L)], L))
                ob = _obb_arrays(obbs)
                for e, chain, C in posed:
                    if chain[0] != ba or is_cut(e["name"]) or np.linalg.norm(C[1, 1, 1] - C[0, 0, 0]) < 1e-4:
                        continue
                    for sn in _inside_obbs(_sample_points(C), ob, margin):
                        clips.setdefault((a.name, e["name"], sn), []).append(round(t, 2))
            for e, chain, C in posed:
                if not any(c in moving for c in chain) or is_cut(e["name"]):
                    continue
                size = np.linalg.norm(C[1, 1, 1] - C[0, 0, 0])
                if size < 1e-4:
                    continue          # element replie a zero (scale 0)
                pts = _sample_points(C)
                if pts[:, 1].min() < -0.02:
                    ground.setdefault((a.name, e["name"]), []).append(round(t, 2))
                for sn in _inside_obbs(pts, sob, margin):
                    if any(jb in chain and sn.startswith(js) for jb, js in joints):
                        continue
                    clips.setdefault((a.name, e["name"], sn), []).append(round(t, 2))
    rep = {"contract": probs, "clips": clips, "ground": ground,
           "defects": len(probs) + len(clips) + len(ground)}
    if verbose:
        print("  ANIM %s: %s" % (m.name, ", ".join("%s (%s, %.2f s, %d os)" % (a.name, a.loop, a.length, len(a.tracks))
                                                   for a in m.anims)))
        for k, v in sorted(clips.items())[:12]:
            print("     TRAVERSE %s: %s dans %s a t=%s" % (k[0], k[1], k[2], v[:6]))
        for k, v in sorted(ground.items())[:8]:
            print("     SOUS LE SOL %s: %s a t=%s" % (k[0], k[1], v[:6]))
        print("  ANIM %s: contrat=%s traversees=%d sous_sol=%d DEFAUTS=%d" % (m.name, probs, len(clips), len(ground),
                                                                              rep["defects"]))
    return rep


def anim_quads(model, name, t):
    return [(np.array(c), uv, g, 0) for c, uv, g, _ti in PV.build_mesh(model, {name: t})]


def _ortho_px(p, eye, target, W, H, ortho):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    fwd = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(fwd, np.array([0, 1.0, 0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    sc = H / ortho / 1.5
    d = np.asarray(p, float) - eye
    return (W / 2 + float(d @ right) * sc, H / 2 - float(d @ up) * sc)


def anim_board_rows(m, model, tex, frames):
    """Rangees de la planche : pour chaque animation, des images echantillonnees (vue de cote orthographique, depuis
    +x : l'avant +z a gauche) ; en plus, pour une animation a projectile, une vue large de la trajectoire (positions
    du pivot de `projectile` tous les 0.1 s, point d'impact fx_impact_*). frames = {anim: [instants]}."""
    rows = []
    tex = np.asarray(tex).astype(float)
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    W, H = 260, 300
    for a in m.anims:
        times = frames.get(a.name) or [a.length * k / 5 for k in range(6)]
        cz, cy = (lo[2] + hi[2]) / 2, 5.4
        row = []
        for t in times:
            q = anim_quads(model, a.name, t)
            im = DL.render(q, tex, W, H, eye=(40.0, cy, cz), target=(0.0, cy, cz), ortho=8.4, bg=(30, 28, 36))
            row.append(("%s t=%.2fs" % (a.name, t), im))
        rows.append(row)
        if "projectile" in a.tracks:
            Wl, Hl = 1040, 300
            span = 13.0
            eye, tgt = (-60.0, 7.0, 5.5), (0.0, 7.0, 5.5)
            tq = [t for t in times if 0.9 < t < a.length]
            tmid = tq[len(tq) // 2] if tq else a.length / 2
            im = DL.render(anim_quads(model, a.name, tmid), tex, Wl, Hl, eye=eye, target=tgt, ortho=span, bg=(30, 28, 36))
            dr = ImageDraw.Draw(im)
            prev = None
            n = int(a.length / 0.1)
            for k in range(n + 1):
                t = k * 0.1
                pose = PV.bone_pose(model, {a.name: t})
                scl = pose.get("projectile", (None, None, np.ones(3)))[2]
                if float(np.min(scl)) < 0.05:
                    continue
                pw = bone_world(model, {a.name: t}, "projectile")
                x, y = _ortho_px(pw, eye, tgt, Wl, Hl, span)
                if prev is not None:
                    dr.line([prev, (x, y)], fill=(230, 200, 120), width=1)
                dr.ellipse([x - 2, y - 2, x + 2, y + 2], outline=(255, 230, 150))
                prev = (x, y)
            for g, _par in _bones(model):
                if g["name"].startswith("fx_impact"):
                    o = np.array(g["origin"], float)
                    x, y = _ortho_px((-o[0] / 16, o[1] / 16, -o[2] / 16), eye, tgt, Wl, Hl, span)
                    dr.line([(x - 6, y - 6), (x + 6, y + 6)], fill=(255, 90, 60), width=2)
                    dr.line([(x - 6, y + 6), (x + 6, y - 6)], fill=(255, 90, 60), width=2)
                    dr.text((x - 30, y - 22), g["name"], fill=(255, 140, 110))
            dr.text((8, Hl - 16), "trajectoire du projectile (tous les 0.1 s), %s ; avant (+z) a droite" % a.name,
                    fill=(235, 225, 200))
            rows.append([("%s : vol du boulet (vue de cote depuis -x)" % a.name, im)])
    return rows


# ---------------------------------------------------------------- planche de comparaison (case + rendu 3/4 + couleurs)
def ref_image(name, height=420):
    fn, crop = REF_CASES[name]
    ref = Image.open(os.path.join(REF_DIR, fn)).convert("RGB").crop(crop)
    rs = min(4.0, height / ref.height)
    return ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)


def board(model, name, variants=PLAIN, yaw=-24.0, pitch=24.0, label="", anim_rows=None):
    """<scratchpad>/out139/<name>_cmp.png : la case de reference a cote du rendu 3/4 du modele ; objet V : les 6
    couleurs ; dessous, vues de controle (face, 3/4 droite, dos, dessus)."""
    A = atlas()
    ref = ref_image(name)
    v0 = variants[0]
    main = render(model, A.arr[v0], max(560, ref.width), ref.height, variant=v0, **cam(model, yaw, pitch, fov=24))
    W, H = 400, 300
    rows = []
    if len(variants) > 1:
        cm = cam(model, yaw, pitch)
        vs = [(v, render(model, A.arr[v], W, H, variant=v, **cm)) for v in variants]
        rows += [vs[:3], vs[3:]]
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    span = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 1.15
    W2, H2 = 300, 240
    rows.append([("face ortho", render(model, A.arr[v0], W2, H2, eye=(c[0], c[1], 40), target=tuple(c), ortho=span)),
                 ("3/4 droite", render(model, A.arr[v0], W2, H2, **cam(model, 40, 22))),
                 ("3/4 dos", render(model, A.arr[v0], W2, H2, **cam(model, 160, 22))),
                 ("dessus", render(model, A.arr[v0], W2, H2, eye=(c[0], c[1] + 40, c[2] + 0.01), target=tuple(c),
                                   ortho=span))])
    if anim_rows:
        rows += anim_rows
    width = max(ref.width + main.width + 24, 3 * (W + 8) + 8, 4 * (W2 + 8) + 8,
                max(len(row) * (row[0][1].width + 8) + 8 for row in rows))
    height = ref.height + 40 + sum(row[0][1].height + 26 for row in rows)
    sh = Image.new("RGB", (width, height), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + ref.height + 6
    for row in rows:
        for k, (t, im) in enumerate(row):
            sh.paste(im, (8 + k * (im.width + 8), y + 18))
            dr.text((12 + k * (im.width + 8), y + 2), t, fill=(235, 225, 200))
        y += row[0][1].height + 26
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, export, descripteurs, icones, audit
def finish(m, light=0, required=(), variants=PLAIN, yaw=-24.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", max_cubes=400, anim_frames=None, main_yaw=None):
    """variants = VARIANTS (objet V : 6 descripteurs, 6 icones, audit des 6 atlas) ou PLAIN (objet sans variante :
    un descripteur, une icone, atlas rouge)."""
    m.resolve(verbose=verbose)
    fix_holes(m)
    A = m.atlas
    pngs = A.save() if write else {"rouge": b""}
    model = m.to_json(pngs["rouge"])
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
    plain = len(variants) == 1
    if write:
        for v in variants:
            data = {"model": "models/entity/%s.bbmodel" % m.name,
                    "texture": "textures/entity/%s_%s_%s.png" % (FAMILY, GROUP, v),
                    "decor": None,
                    "extent": [round(float(x), 3) for x in ext],
                    "colliders": [[round(float(x), 3) for x in b] for b in m.colliders],
                    "light": int(max(0, min(15, light))),
                    "group": GROUP}
            if not plain:
                data["variant"] = v
            if m.anims:
                data["anims"] = {a.name: a.descriptor() for a in m.anims}
            if getattr(m, "engine", None):
                data["engine"] = dict(m.engine)         # 1.41.0 : engin de siege utilisable (lu par le Java)
            stem = m.name if plain else "%s_%s" % (m.name, v)
            p = os.path.join(ASSETS, "%s/%s.json" % (FAMILY, stem))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(data, f, indent=1)
            icon_png(model, A.arr[v], os.path.join(ASSETS, "textures/item/%s.png" % stem),
                     yaw if icon_yaw is None else icon_yaw, pitch if icon_pitch is None else icon_pitch, variant=v)
    print("%s: %d cubes, etendue %s, %d colliders, light %s" % (m.name, len(model["elements"]),
                                                               ["%.2f" % x for x in ext], len(m.colliders), light))
    av = variants[:1] if os.environ.get("BF_FAST") else variants
    if av != variants:
        print("  (BF_FAST : audit de la seule couleur %s)" % av[0])
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes, variants=av)
    rep["extent"] = ext
    rows = None
    if m.anims:
        arep = anim_audit(m, model, verbose=True)
        rep["anim"] = arep
        rep["defects"] += arep["defects"]
        print("  AUDIT %s DEFAUTS (avec animations) = %d" % (m.name, rep["defects"]))
        rows = anim_board_rows(m, model, A.arr[variants[0]], anim_frames or {})
    board(model, m.name, av, yaw=yaw if main_yaw is None else main_yaw, pitch=pitch,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])), anim_rows=rows)
    return model, rep


def min_y(m, boxes=None):
    """Plus bas point (blocs) des faces des boites donnees (toutes par defaut) : controle avant finish."""
    model = m.to_json(b"")
    names = None if boxes is None else {b.name for b in boxes}
    ys = [f["corners"][:, 1].min() for f in DA.faces_of(model) if names is None or f["el"] in names]
    return float(min(ys))


GENERATORS = ("trebuchet", "trebuchet_endommage", "trebuchet_construction", "grand_boulet", "bobine_corde",
              "contrepoids", "munition_boulet")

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
    print("GROUPE F : DEFAUTS TOTAUX = %d" % total)

