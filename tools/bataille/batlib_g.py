"""Bibliotheque du GROUPE G des decorations « Champ de bataille & siege » (1.40.0, serie 2) : baliste, belier et pieces.

    bataille_baliste (animee : tension, tir, rechargement), bataille_belier (V : 6 couleurs de toile du toit ; animee :
    frappe), elements modulaires bataille_roue_engin, bataille_fleche_baliste, bataille_poutre_renforcee
    (generateurs tools/bataille/generate_bataille_<cle>.py ; tout le groupe : python3 tools/bataille/batlib_g.py all)

Copie adaptee de tools/bataille/batlib_b.py (serie 1 : boites, plans, os tournes, materiaux peints, resolveur, audit,
rebouchage des trous, planche, icones, finish ; roues a rayons a fond sombre, poutres aux bouts eclates, chaines,
cordes, lanieres de toile 6 couleurs) + ANIMATIONS DECLENCHEES (contrat 1.40.0, section C) :

    import batlib_g as bg
    m = bg.Model("bataille_baliste")             # os racine, os "detail", atlas du groupe (6 couleurs)
    m.box(m.root, "poteau", x0, y0, z0, x1, y1, z1, "beam_ov")   # boite alignee, coordonnees en BLOCS
    bras = m.bone("bras_d", pivot=(x, y, z), trig=True)          # os ANIME par une animation Blockbench
    a = m.anim("tension", 1.5, "hold")                           # animation (loop | once | hold), longueur en s
    a.rot(bras, 0.0, (0, 0, 0)); a.rot(bras, 1.5, (0, 18, 0))    # degres autour des axes x, y, z des BLOCS
    a.pos(carreau, 0.6, (0, 0, 16)); a.scale(carreau, 0.62, (0, 0, 0))   # blocs ; facteurs
    a.event(0.35, "release"); a.event(0.6, "impact", "fx_impact_0")      # champ "anims" du descripteur
    m.fx("fx_impact_0", (0, 0.2, 16.5))                         # os VIDE (point d'impact, peut etre loin devant)
    m.link("corde_griffe", "corde_d", p, "griffe", q)            # controle : deux points qui doivent rester joints
    bg.finish(m, light=0, variants=bg.PLAIN)     # resolve + trous + export + descripteurs + icones + audit + planche

Conversion vers Blockbench (to_json) : le .bbmodel a x et z retournes (x_bb = -16 x, z_bb = -16 z) ; une rotation
(a, b, c) autour des axes x, y, z des blocs devient (-a, b, -c) en Blockbench, une translation (dx, dy, dz) blocs
devient (-16 dx, 16 dy, -16 dz) px ; l'echelle est inchangee. Les os animes pivotent sur leur origine, n'ont pas de
rotation de repos et peuvent etre imbriques (corde enfant du bras). Interpolation lineaire partout (meme semantique
que tools/preview.py sample_channel, que le controle reutilise : bone_pose / build_mesh aux instants des animations).
Le controle d'animation (anim_check) echantillonne chaque animation tous les 1/50 s : liens (points qui doivent rester
joints), pas de piece animee sous le sol, evenements valides, et met quelques images de chaque animation dans la
planche.

REPERE (contrat du brief) : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers
le joueur), +x = droite vue de face. Pixel art Minecraft, 16 px/bloc. Materiaux "tile" plaques a 16 px par bloc sur
les coordonnees du monde (les boites voisines se raccordent) ; "stretch" = image etiree sur la face ; "cut" = image
a DECOUPES (alpha 0 / 255) reservee aux PLANS (toile dechiree en lanieres, empennage, herbes).

ATLAS DU GROUPE : textures/entity/bataille_g_<rouge|bleu|vert|beige|noir|blanc>.png, 512 x 512, MEME disposition ;
seuls les TISSUS changent (toile du toit du belier et ses lanieres) : teinte de base du contrat, ombres, taches,
dechirures, embleme (epees croisees creme / or, or fonce sur beige et blanc). Bois dore, fer, corde, empennage rouge :
identiques. Les objets sans variante utilisent bataille_g_rouge.png.

QUALITE (audit() ci-dessous, ZERO defaut exige ; objet V : les 6 atlas) : paires de faces paralleles qui se
recouvrent a moins de 1/64 (deux sens), cubes < 1/64 (sauf PLANS : epaisseur 0, une seule face, nom cut_*), texels
alpha hors {0, 255}, faces pleines sur texels transparents (seuls les plans cut_* sur des materiaux "cut"), trous
parasites (rendus de couverture de tools/forge/forge_audit.py, plans et os detail exclus), contrat (os fx_* vides et
de type connu, os animes a la racine avec leurs cubes, pivots, <= 400 cubes par decoration et <= 120 par element
modulaire, bornes, pas sous le sol) + controle des animations (liens, sol, evenements).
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
import preview as PV  # noqa: E402  (semantique de reference des animations : bone_pose / build_mesh)

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.environ.get("BATAILLE_OUT") or os.path.join(SCRATCH, "out140")
REF_DIR = os.path.join(SCRATCH, "ref140")
VARIANTS = ("rouge", "bleu", "vert", "beige", "noir", "blanc")
PLAIN = ("rouge",)              # objets sans variante : atlas rouge seulement
FAMILY = "bataille"
GROUP = "g"
TEX = 512
PPB = 16
P = 1.0 / 16
MIN_GAP = 1.0 / 64
MIN_TH = 1.0 / 32
FACE_BB = {"+z": "north", "-z": "south", "+x": "west", "-x": "east", "+y": "up", "-y": "down"}
KEYS = ("+x", "-x", "+y", "-y", "+z", "-z")
ANIM = ("float_", "spin_", "sway_", "wave_", "wavez_", "flicker_", "bob_")     # os dont les cubes BOUGENT (NecroRig)
FX_TYPES = ("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint",
            "ember", "blacksmoke", "steam", "cartsmoke", "spark", "impact")
EVENT_TYPES = ("creak", "release", "twang", "whoosh", "impact", "dust", "wheel", "chain")
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# cases de la planche de reference (scratchpad/ref140/siege_<n>.png) : fichier, rectangle (x0, y0, x1, y1) sans
# l'etiquette ; les elements modulaires montrent le morceau de la case qui les contient
REF_CASES = {"bataille_baliste": ("siege_04.png", (0, 20, 307, 178)),
             "bataille_belier": ("siege_07.png", (0, 20, 307, 198)),
             "bataille_roue_engin": ("siege_05.png", (196, 136, 296, 214)),
             "bataille_fleche_baliste": ("siege_04.png", (60, 40, 300, 110)),
             "bataille_poutre_renforcee": ("siege_07.png", (15, 110, 200, 175)),
             # 1.41.0 : etats de la baliste et munition portee (pas de case propre : la baliste de la case 04)
             "bataille_baliste_endommagee": ("siege_04.png", (0, 20, 307, 178)),
             "bataille_baliste_construction": ("siege_04.png", (0, 20, 307, 178)),
             "bataille_munition_fleche": ("siege_04.png", (60, 40, 300, 110))}

# ---------------------------------------------------------------- palettes (relevees sur siege.png)
# couleurs NATURELLES, identiques pour les 6 couleurs : (base, clair, sombre)
_NAT = dict(
    wood=("6a4925", "a07644", "3a2410"), wood_l=("8a6232", "c08e50", "4e3416"), wood_d=("4a3018", "6c4a28", "22140a"),
    wood_g=("6e5848", "94806c", "3e3026"), crate=("94682e", "c89a52", "54360f"), end=("b08a58", "d8b47e", "6e5030"),
    oak=("b4702e", "e8a456", "643a10"), oak_l=("c4823a", "f2b468", "74441a"), oak_d=("85521f", "b07438", "46280c"),
    end_o=("c8955a", "ecbe84", "7a5028"), shaft=("b08048", "dcb070", "6a4824"),
    char=("2a201a", "4a382a", "120c08"), iron=("4e4846", "7c7470", "262020"), iron_l=("8a7e7a", "bcb0aa", "4a4240"),
    rope=("a48a5c", "ccb27e", "62502e"), stone=("85705e", "ae9a84", "4e4034"), stone_g=("7c7a74", "a8a49c", "48443e"),
    soil=("4c3826", "6a523a", "281c10"), moss=("6c8a24", "a4be44", "3a4c10"), grass=("7c9a26", "b8d046", "3e5410"),
    sack=("c2a87c", "e0c89c", "86704c"), cheese=("d0a43c", "f0d070", "8e6a1c"),
    red=("8a2a22", "b84a3a", "4a1210"), feather=("9a2a20", "d4644a", "4a100c"), void=("1e1610", "2c2018", "0e0a08"),
    gold=("c89a3c", "f0d27a", "7a5418"), cream=("e6d6b0", "fff4d8", "a8946c"),
    # 1.40.1 : acier CLAIR et brillant des fers de carreau (reflets argentes de la case 04), liseres sombres
    steel=("aab0b9", "e6eaf0", "4e525a"), steel_d=("767b84", "aeb3bb", "33363d"),
)
NAT = {k: tuple(rgb(c) for c in v) for k, v in _NAT.items()}

# couleurs qui CHANGENT : tissu (base du contrat, clair, sombre), taches, embleme (lame, garde)
_VAR = {
    "rouge": dict(cloth=("7a1c1c", "a8382a", "3e0c0c"), clk="2a1410", emb=("e6d6b0", "d0a43c")),
    "bleu": dict(cloth=("22345e", "3e5688", "101a32"), clk="16161a", emb=("e6d6b0", "d0a43c")),
    "vert": dict(cloth=("4b5a2c", "6e8044", "262e14"), clk="221e0e", emb=("e6d6b0", "d0a43c")),
    "beige": dict(cloth=("b9a37b", "d8c6a0", "7a6748"), clk="5a4630", emb=("7a5418", "5c3c0c")),
    "noir": dict(cloth=("232020", "423c38", "0e0c0c"), clk="5c5046", emb=("e6d6b0", "d0a43c")),
    "blanc": dict(cloth=("d2c9b2", "eee8d6", "988e76"), clk="6e5c46", emb=("8a6018", "5c3c0c")),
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


def p_end_k(key="end", bark="wood"):
    """Bois de bout (image) : cernes concentriques clairs, ecorce sombre au bord (bout casse ou scie)."""
    def paint(p, V, var):
        b, l, d = V[key]
        w, h = p.w, p.h
        cx, cy = w * 0.45 + p.rng.uniform(-0.5, 0.5), h * 0.55
        for j in range(h):
            for i in range(w):
                r = math.hypot(i + 0.5 - cx, (j + 0.5 - cy) * w / h)
                c = l if int(r * 1.4) % 2 == 0 else b
                if i in (0, w - 1) or j in (0, h - 1):
                    c = mix(V[bark][2], d, 0.5)
                p.put(i, j, p.jit(c, 5))
        for k in range(3):
            p.put(int(cx) + k, int(cy) - k, d)
    return paint


p_end = p_end_k("end", "wood")


def p_rim_k(wood="wood", iron="iron"):
    """Jante de roue (image etiree sur un troncon) : haut = bois (interieur), bas = bandage de fer (exterieur) avec
    rivets ; v vers le bas = -y local = vers l'exterieur de la roue."""
    def paint(p, V, var):
        wb, wl, wd = V[wood]
        ib, il, idk = V[iron]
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
            p.put(i, hw, mix(il, (255, 255, 255), 0.2))
    return paint


p_rim = p_rim_k("wood", "iron")


def p_shingle(key):
    """Bardeaux du toit (tuile) : rangees de 4 px de planchettes courtes aux joints decales, bord bas ombre (le
    recouvrement), bord haut clair, clous, fentes, usure."""
    def paint(p, V, var):
        b, l, d = V[key]
        rng = p.rng
        for j0 in range(0, p.h, 4):
            x = rng.randint(0, 5)
            joints = []
            while x < p.w:
                joints.append(x)
                x += rng.randint(5, 8)
            tones = {}
            for i in range(p.w):
                k = sum(1 for jt in joints if jt <= i)
                if k not in tones:
                    tones[k] = p.jit(b, 14)
                tone = tones[k]
                for dj in range(4):
                    if dj == 3:
                        c = mix(d, tone, 0.2)
                    elif dj == 0:
                        c = mix(tone, l, 0.4)
                    else:
                        c = shade(tone, 1.0 + 0.05 * math.sin(i * 0.9 + j0))
                    if i in joints:
                        c = mix(d, tone, 0.35)
                    p.put(i, j0 + dj, p.jit(c, 4))
            for jt in joints:
                if rng.random() < 0.5:
                    p.put((jt + 2) % p.w, j0 + 1, mix(V["iron"][1], d, 0.2))
        for _ in range(p.w * p.h // 120):
            i, j = rng.randrange(p.w), rng.randrange(p.h)
            p.put(i, j, mix(l, b, 0.3) if rng.random() < 0.5 else mix(d, b, 0.4))
    return paint


def p_iron_k(key="iron"):
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(b, l, d, 2, 2, 6, 0.3, 0.3)
        rng = p.rng
        for i in range(3, p.w, 8):
            for j in range(3, p.h, 8):
                p.put(i, j, mix(l, (255, 255, 255), 0.3))
                p.put(i + 1, j + 1, d)
        for _ in range(p.w * p.h // 50):            # rouille
            p.put(rng.randrange(p.w), rng.randrange(p.h), mix(b, rgb("7a4626"), 0.45))
    return paint


def p_cap(p, V, var):
    """Tete de fer du belier, face avant (image) : plaque octogonale, bossage central clair, rivets, bord sombre."""
    b, l, d = V["iron_l"]
    w, h = p.w, p.h
    cx, cy = (w - 1) / 2, (h - 1) / 2
    for j in range(h):
        for i in range(w):
            dx, dy = abs(i - cx), abs(j - cy)
            r = max(dx, dy, (dx + dy) / 1.38)
            if r > w / 2 - 1.2:
                c = d
            elif r > w / 2 - 2.2:
                c = mix(b, l, 0.4)
            elif r < 2.6:
                c = mix(l, (255, 255, 255), 0.15) if (i + j) % 3 else l
            elif r < 3.6:
                c = mix(b, d, 0.5)
            else:
                c = b
            p.put(i, j, p.jit(c, 5))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        i, j = int(round(cx + 5.2 * math.cos(a))), int(round(cy + 5.2 * math.sin(a)))
        p.put(i, j, mix(l, (255, 255, 255), 0.35))
        p.put(i + 1, j + 1, d)


def p_vane(seed, cream=False):
    """Plume d'empennage de carreau (PLAN a decoupes, 1.40.1) : a gauche = arriere (encoche), en bas = tuyau colle au
    fut. Silhouette de plume taillee : talon arriere coupe en biais, dos plein puis bord qui descend en courbe jusqu'au
    fut vers l'avant ; deux ENCOCHES en V dans le bord ; barbes en diagonale (claires / sombres), liseré sombre sur le
    bord, tuyau creme ; bande creme pres de l'arriere (plume rouge) ou bande rouge (plume creme, plume coq)."""
    def paint(p, V, var):
        rng = random.Random(seed)
        w, h = p.w, p.h
        if cream:
            b, l, d = V["cream"]
            bb, bl, bd = V["feather"]
        else:
            b, l, d = V["feather"]
            bb, bl, bd = V["cream"]
        for j in range(h):
            for i in range(w):
                p.clear(i, j, d)
        hs = []
        for i in range(w):
            f = (i + 0.5) / w
            if f < 0.22:
                r = 0.5 + 0.5 * f / 0.22                         # talon coupe en biais
            elif f < 0.52:
                r = 1.0
            else:
                r = math.cos((f - 0.52) / 0.48 * math.pi / 2) ** 0.7  # bord courbe jusqu'au fut
            hs.append(max(1, int(round(r * h))))
        for nc in (int(w * 0.4), int(w * 0.66)):                 # encoches en V (2 px au fond, 1 px a cote)
            if hs[nc] >= 4:
                hs[nc] -= 2
                if hs[nc + 1] >= 4:
                    hs[nc + 1] -= 1
        band = (2, 3)
        for i in range(w):
            hh = hs[i]
            for t in range(hh):
                j = h - 1 - t
                if t == 0:
                    c = mix(V["cream"][1], V["cream"][0], 0.4)    # tuyau
                elif t == hh - 1:
                    c = mix(d if i not in band else bd, b, 0.35)  # liseré du bord
                else:
                    on = (i - t) % 3 == 0                         # barbes en diagonale
                    if i in band:
                        c = bl if on else bb
                    else:
                        c = l if on else (b if (i + t) % 2 else mix(b, d, 0.18))
                p.put(i, j, p.jit(c, 3))
        _ = rng
    return paint


def p_blade(narrow=False):
    """Fer de carreau en FEUILLE DE LAURIER / losange effile (PLAN a decoupes, 1.40.1) : a gauche = douille, a droite
    = POINTE (1 px). Silhouette ogivale (la plus large au tiers, puis bords en ogive jusqu'a la pointe),
    liseré sombre, fil de tranchant tres clair, plat en deux tons d'acier (moitie haute claire, basse plus sombre),
    NERVURE centrale blanche avec son ombre ; narrow = plan etroit (vue de profil d'un fer a section en losange),
    peint plus clair : il est le plus souvent vertical, donc ombre comme une face de cote (0.6 a 0.8)."""
    def paint(p, V, var):
        w, h = p.w, p.h
        b, l, d = V["steel"]
        if narrow:
            b, l, d = l, mix(l, (255, 255, 255), 0.5), mix(d, b, 0.3)
        lo = mix(b, d, 0.42)
        hi = mix(l, (255, 255, 255), 0.55)
        edge = mix(l, (255, 255, 255), 0.25)
        dark = mix(d, (20, 22, 28), 0.35)
        cy = (h - 1) / 2.0
        mask = np.zeros((h, w), bool)
        for i in range(w):
            f = (i + 0.5) / w
            if f < 0.3:
                r = 0.45 + 0.55 * math.sin(math.pi / 2 * f / 0.3)
            else:
                u = (f - 0.3) / 0.7
                r = (1.0 - u) ** 0.66
            hw = r * (h / 2.0)
            for j in range(h):
                if abs(j - cy) <= hw - 0.15 or j == int(round(cy)):
                    mask[j, i] = True

        def inside(i, j):
            return 0 <= i < w and 0 <= j < h and mask[j, i]
        mid = int(round(cy))
        for j in range(h):
            for i in range(w):
                if not mask[j, i]:
                    p.clear(i, j, dark)
                    continue
                border = any(not inside(i + di, j + dj) for di, dj in ((0, 1), (0, -1), (1, 0)))
                near = any(not inside(i + di, j + dj) for di, dj in ((0, 2), (0, -2), (1, 1), (1, -1), (2, 0)))
                if j == mid:
                    c = hi if i > 1 else l                       # nervure, jusqu'a l'extreme pointe
                elif border:
                    c = dark                                     # liseré
                elif near:
                    c = edge if not narrow else mix(edge, b, 0.3)   # fil du tranchant
                elif j == mid + 1:
                    c = lo                                       # ombre de la nervure
                elif j < mid:
                    c = mix(b, l, 0.45) if not narrow else mix(b, l, 0.3)
                else:
                    c = b if not narrow else mix(b, lo, 0.4)
                if i <= 1 and j != mid:
                    c = mix(c, d, 0.35)                          # sortie de la douille, plus sombre
                p.put(i, j, c)
    return paint


def p_steel(key="steel"):
    """Acier clair des douilles / collets / encoches (tuile) : cellules nettes, reflets blancs, aucune rouille."""
    def paint(p, V, var):
        b, l, d = V[key]
        p.cells(b, l, d, 2, 2, 4, 0.3, 0.2)
        for i in range(1, p.w, 5):
            for j in range((i * 3) % 4, p.h, 6):
                p.put(i, j, mix(l, (255, 255, 255), 0.45))
    return paint


def _swords(p, mask, cx, cy, s, blade, guard, hilt):
    """Embleme : deux epees croisees (lame claire, garde doree, poignee sombre), centre (cx, cy), demi-taille s."""
    for sg in (1, -1):
        for t in range(-s, s + 1):
            i, j = int(round(cx + sg * t)), int(round(cy + t))
            if 0 <= i < p.w and 0 <= j < p.h and mask[j, i]:
                if t > s - 2:
                    c = hilt                          # poignee en bas
                elif t == s - 3:
                    c = guard
                else:
                    c = blade
                p.put(i, j, c)
                if t < s - 3 and 0 <= i + sg < p.w and mask[j, i + sg]:
                    p.put(i + sg, j, mix(c, (0, 0, 0), 0.25))     # lame de 2 px (lisible)
                if t == s - 3:                        # garde : perpendiculaire a la lame
                    for k in (-1, 1):
                        ii, jj = i + k, j - sg * k
                        if 0 <= ii < p.w and 0 <= jj < p.h and mask[jj, ii]:
                            p.put(ii, jj, guard)
        i, j = int(round(cx + sg * (s + 1))), int(round(cy + s + 1))
        if 0 <= i < p.w and 0 <= j < p.h and mask[j, i]:
            p.put(i, j, guard)                        # pommeau


def p_cloth_emblem(seed, holes=3, emblem=True, edge=2, torn=0.0):
    """Pan de toile pose sur le toit (PLAN) : plein, trous dechires (alpha 0) aux bords roussis, bords effiloches,
    plis, taches ; embleme (epees croisees creme / or ; or fonce sur beige et blanc) ; torn = bas dechire en
    lanieres (fraction de la hauteur)."""
    def paint(p, V, var):
        rng = random.Random(seed)
        w, h = p.w, p.h
        mask = np.ones((h, w), bool)
        lens = [h] * w
        if torn:
            i = 0
            while i < w:
                sw = rng.randint(1, 3)
                L = h - int(round(h * torn * rng.uniform(0.0, 1.0)))
                for di in range(sw):
                    if i + di < w:
                        lens[i + di] = L
                        mask[L:, i + di] = False
                i += sw
        for _ in range(holes):
            cx, cy = rng.uniform(2, w - 2), rng.uniform(2, h * 0.8)
            if emblem and abs(cx - w / 2) < 5 and abs(cy - h * 0.42) < 6:
                cy = cy + 8 if cy < h * 0.6 else cy - 9
            rx, ry = rng.uniform(0.9, 2.0), rng.uniform(0.8, 1.8)
            for j in range(h):
                for i in range(w):
                    if ((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1:
                        mask[j, i] = False
        for i in range(w):                  # bords effiloches (cotes)
            pass
        for j in range(h):
            for i in range(rng.randint(0, edge) if rng.random() < 0.4 else 0):
                mask[j, i] = False
            for i in range(rng.randint(0, edge) if rng.random() < 0.4 else 0):
                mask[j, w - 1 - i] = False
        b, l, d = V["cloth"]
        _paint_torn(p, mask, lens, b, l, d, V["clk"], 0, 6.0, 0.8, scorch=mix(d, V["char"][0], 0.5))
        if emblem:
            bl, gd = V["emb"]
            _swords(p, mask, w / 2 - 0.5, h * 0.42, 6, bl, gd, mix(d, V["char"][0], 0.3))
    return paint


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


# ---------------------------------------------------------------- materiaux : nom -> (mode, largeur, hauteur, peintre)
MATERIALS = {
    # tuiles 64 (planches, poutres, bardeaux, pierre)
    "wood": ("tile", 64, 64, p_planks("wood")),
    "wood_d": ("tile", 64, 64, p_planks("wood_d", False, 4, 0.6)),
    "crate": ("tile", 64, 64, p_planks("crate", False, 4)),
    "crate_v": ("tile", 64, 64, p_planks("crate", True, 4)),
    "oak": ("tile", 64, 64, p_planks("oak")),
    "oak_v": ("tile", 64, 64, p_planks("oak", True)),
    "oak_d": ("tile", 64, 64, p_planks("oak_d", False, 4, 0.6)),
    "beam": ("tile", 64, 64, p_grain("wood")),
    "beam_g": ("tile", 64, 64, p_grain("wood_g")),
    "beam_l": ("tile", 64, 64, p_grain("wood_l")),
    "beam_o": ("tile", 64, 64, p_grain("oak")),
    "beam_ov": ("tile", 64, 64, p_grain("oak", True)),
    "beam_ol": ("tile", 64, 64, p_grain("oak_l")),
    "beam_olv": ("tile", 64, 64, p_grain("oak_l", True)),
    "beam_od": ("tile", 64, 64, p_grain("oak_d")),
    "shaft": ("tile", 64, 64, p_grain("shaft")),
    "shingle": ("tile", 64, 64, p_shingle("oak_l")),
    "stone": ("tile", 64, 64, p_stone),
    "soil": ("tile", 64, 64, p_soil),
    # images a decoupes (plans) : toile du toit du belier (couleur de la variante), lanieres, empennage, herbes
    "roof_cloth": ("cut", 22, 30, p_cloth_emblem(601, 3, True, 1)),
    "roof_cloth_b": ("cut", 22, 26, p_cloth_emblem(602, 4, False, 1)),
    "strip_a": ("cut", 9, 16, p_cloth_cut(611, 2, 0.45, 1.0, 1, (1, 3), 4.0)),
    "strip_b": ("cut", 8, 13, p_cloth_cut(612, 2, 0.4, 1.0, 1, (1, 2), 4.0)),
    "strip_c": ("cut", 9, 18, p_cloth_cut(613, 2, 0.5, 1.0, 1, (1, 3), 5.0)),
    "strip_d": ("cut", 7, 11, p_cloth_cut(614, 2, 0.4, 1.0, 0, (1, 2), 4.0)),
    "rag_a": ("cut", 6, 10, p_cloth_cut(615, 2, 0.45, 1.0, 0, (1, 2), 3.0)),
    "rag_b": ("cut", 5, 8, p_cloth_cut(616, 2, 0.4, 1.0, 0, (1, 2), 3.0)),
    "cloth_cap": ("cut", 22, 6, p_cloth_sheet(617, 1, 0)),
    "vane": ("cut", 16, 7, p_vane(621)),
    "grass_a": ("cut", 8, 8, p_grass_cut(501)),
    "grass_b": ("cut", 8, 6, p_grass_cut(502)),
    "grass_c": ("cut", 6, 5, p_grass_cut(503)),
    "grass_dry": ("cut", 8, 9, p_grass_cut(504, 0.55)),
    "straw": ("cut", 10, 8, p_stick_cut(505)),
    # tuiles 32
    "moss": ("tile", 32, 32, p_cells("moss", 2, 2, 12, 0.4, 0.4)),
    "iron": ("tile", 32, 32, p_iron),
    "iron_l": ("tile", 32, 32, p_iron_k("iron_l")),
    "rope": ("tile", 32, 32, p_rope(True)),
    "rope_h": ("tile", 32, 32, p_rope(False)),
    "sack": ("tile", 32, 32, p_sack),
    "cloth_s": ("tile", 32, 32, p_cloth_solid),
    "feather_s": ("tile", 32, 32, p_flat("feather", 1.0, 8)),
    # images 16 et moins (etirees)
    "block": ("stretch", 16, 16, p_block("stone")),
    "block_g": ("stretch", 16, 16, p_block("stone_g")),
    "block_moss": ("stretch", 16, 16, p_block("stone", True)),
    "cap": ("stretch", 16, 16, p_cap),
    "rim": ("stretch", 16, 6, p_rim),
    "rim_o": ("stretch", 16, 6, p_rim_k("oak", "iron_l")),
    "end": ("stretch", 8, 8, p_end),
    "end_o": ("stretch", 8, 8, p_end_k("end_o", "oak")),
    "link": ("stretch", 8, 4, p_link),
    "void": ("stretch", 8, 8, p_void),
    # 1.40.1 : fers de carreau (plans croises a decoupes), plume coq creme, acier clair des douilles et collets
    "blade": ("cut", 18, 11, p_blade(False)),
    "blade_n": ("cut", 18, 7, p_blade(True)),
    "vane_c": ("cut", 16, 7, p_vane(622, cream=True)),
    "steel": ("tile", 32, 32, p_steel("steel")),
    "steel_d": ("tile", 32, 32, p_steel("steel_d")),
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
    def __init__(self, name, pivot=(0, 0, 0), parent=None, rot=None, trig=False):
        fd.Bone.__init__(self, name, pivot, parent)
        self.rot = None if rot is None else np.array(rot, float)
        self.trig = bool(trig)           # os anime par une animation declenchee (keyframes Blockbench)
        if trig and rot is not None:
            raise ValueError("os anime %s : pas de rotation de repos" % name)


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
    """Os anime le plus proche (lui-meme ou un parent) : NecroRig (wave_, sway_...) ou animation declenchee."""
    for b in _chain(bone):
        if b.name.startswith(ANIM) or getattr(b, "trig", False):
            return b
    return None


def _bbv(channel, v):
    """Valeur d'une cle (repere des blocs) -> Blockbench : rotation (a, b, c) -> (-a, b, -c) ; position en blocs ->
    (-16 x, 16 y, -16 z) px ; echelle inchangee."""
    x, y, z = (float(c) for c in v)
    if channel == "rotation":
        return (-x, y, -z)
    if channel == "position":
        return (-16 * x, 16 * y, -16 * z)
    return (x, y, z)


class Anim:
    """Animation declenchee (contrat 1.40.0 C) : pistes par os (rotation en degres autour des axes des BLOCS, position
    en blocs, echelle), interpolation lineaire, evenements du descripteur [(t, type, point)]."""

    def __init__(self, name, length, loop="hold"):
        if loop not in ("loop", "once", "hold"):
            raise ValueError(loop)
        self.name, self.length, self.loop = name, float(length), loop
        self.tracks = {}
        self.events = []

    def key(self, bone, channel, t, v, interp="linear"):
        nm = bone if isinstance(bone, str) else bone.name
        if t < -1e-9 or t > self.length + 1e-9:
            raise ValueError("cle hors de l'animation %s : %s %.3f" % (self.name, nm, t))
        lst = self.tracks.setdefault(nm, {}).setdefault(channel, [])
        lst[:] = [k for k in lst if abs(k[0] - t) > 1e-6]
        lst.append((round(float(t), 4), tuple(float(c) for c in v), interp))
        lst.sort(key=lambda k: k[0])
        return self

    def rot(self, bone, t, v, interp="linear"):
        return self.key(bone, "rotation", t, v, interp)

    def pos(self, bone, t, v, interp="linear"):
        return self.key(bone, "position", t, v, interp)

    def scale(self, bone, t, v, interp="linear"):
        return self.key(bone, "scale", t, v, interp)

    def curve(self, bone, channel, t0, t1, f, n=8, ease=None):
        """Cles echantillonnees de f(u) (u de 0 a 1, vecteur du repere des blocs) entre t0 et t1 (n intervalles) ;
        ease(u) = loi horaire (par defaut lineaire)."""
        for i in range(n + 1):
            u = i / n
            self.key(bone, channel, t0 + (t1 - t0) * u, f(ease(u) if ease else u))
        return self

    def event(self, t, kind, point=None):
        if kind not in EVENT_TYPES:
            raise ValueError("evenement inconnu: " + kind)
        self.events.append((round(float(t), 3), kind) + ((point,) if point else ()))
        self.events.sort(key=lambda e: e[0])
        return self

    def descriptor(self):
        return {"length": self.length, "events": [list(e) for e in self.events]}


def ease_in(u):
    return u * u


def ease_out(u):
    return 1 - (1 - u) * (1 - u)


def ease_io(u):
    return 0.5 - 0.5 * math.cos(math.pi * u)


class Model(fd.Model):
    """Modele a boites alignees + plans, os eventuellement tournes ou animes, atlas du groupe G."""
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
        self.links = []
        self.ground_ok = set()          # os animes qui peuvent passer sous le sol (projectile qui s'y plante)

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None, trig=False):
        return Bone(name, pivot, parent or self.root, rot, trig)

    def anim(self, name, length, loop="hold"):
        a = Anim(name, length, loop)
        self.anims.append(a)
        return a

    def link(self, label, bone_a, pa, bone_b, pb, tol=1.5 / 16, anims=None):
        """Controle : le point pa (repere des blocs, au repos) de l'os bone_a et le point pb de l'os bone_b doivent
        rester a moins de tol l'un de l'autre pendant les animations anims (toutes par defaut) : rien ne se detache."""
        na = bone_a if isinstance(bone_a, str) else bone_a.name
        nb = bone_b if isinstance(bone_b, str) else bone_b.name
        self.links.append((label, na, tuple(map(float, pa)), nb, tuple(map(float, pb)), float(tol),
                           None if anims is None else tuple(anims)))

    def slide(self, label, bone_a, pa, bone_b, pb, axis=0, lo=-1.0, hi=1.0, tol=1.5 / 16):
        """Controle d'une GLISSIERE : le point pb de bone_b (axe de la poutre) peut coulisser le long de l'axe axis
        par rapport au point pa de bone_a (etrier) entre lo et hi, mais l'ecart hors de cet axe reste < tol."""
        if not hasattr(self, "slides"):
            self.slides = []
        na = bone_a if isinstance(bone_a, str) else bone_a.name
        nb = bone_b if isinstance(bone_b, str) else bone_b.name
        self.slides.append((label, na, tuple(map(float, pa)), nb, tuple(map(float, pb)), int(axis), float(lo), float(hi),
                            float(tol)))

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
                    if b.anim is not None and b.anim.trig and c.anim is not b.anim:
                        continue        # une piece animee s'en va : jamais cachee par une piece d'un autre os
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
        """Le .bbmodel (texture embarquee : atlas rouge) avec ses animations declenchees."""
        elements = []
        self._uid = 0
        guid = {}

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
            guid[bone.name] = self._uuid()
            g = {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": guid[bone.name], "export": True,
                 "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                 "children": children}
            if getattr(bone, "rot", None) is not None:
                g["rotation"] = euler_bb(bone.rot)
            return g

        outliner = [group(self.root)]
        anims = []
        for a in self.anims:
            animators = {}
            for bn, chans in a.tracks.items():
                if bn not in guid:
                    raise ValueError("animation %s : os inconnu %s" % (a.name, bn))
                kfs = []
                for ch in ("rotation", "position", "scale"):
                    for t, v, ip in chans.get(ch, ()):
                        x, y, z = _bbv(ch, v)
                        kfs.append({"channel": ch, "data_points": [{"x": "%g" % round(x, 4), "y": "%g" % round(y, 4),
                                                                     "z": "%g" % round(z, 4)}],
                                    "uuid": self._uuid(), "time": t, "color": -1, "interpolation": ip})
                animators[guid[bn]] = {"name": bn, "type": "bone", "keyframes": kfs}
            anims.append({"uuid": self._uuid(), "name": a.name, "loop": a.loop, "override": False, "length": a.length,
                          "snapping": 20, "selected": False, "saved": True, "path": "", "anim_time_update": "",
                          "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators})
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
                "textures": [texture], "animations": anims}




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
          backing=False, rim_mat="rim", band_mat="iron", in_mat="wood_d", end_mat="end", cap_len=1.375 * P):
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
    rim_mats = {"all": rim_mat, "-y": band_mat, "+y": in_mat, "+x": end_mat, "-x": end_mat}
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
                            (Lb, spoke_w, spoke_d), {"all": mat, "+x": end_mat}, Ri))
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
    out.append(rbox(m, bone, "%s_essieu" % name, c + R0 @ np.array([0, 0, th / 2 + 0.375 * P + cap_len / 2]),
                    (hub * 0.7, hub * 0.7, cap_len), cap_mat, R0 @ rz(phi)))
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


def plank_wheel(m, bone, name, c, r, th=3 * P, R=None, missing=(), mat="wood_d", rim_mat="beam", cap_mat="iron",
                rim_img="rim", band_mat="iron"):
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
        out.append(rbox(m, bone, "%s_jante%d" % (name, i), cc, (seg, 3 * P, t), {"all": rim_img, "-y": band_mat, "+y": rim_mat},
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
    out = {"corps": body, "R": R, "L": L}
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



# ---------------------------------------------------------------- pieces du groupe G (partagees grandes decorations / elements)
SIEGE_WHEEL = dict(th=4 * P, rim=4 * P, hub=0.21, spokes=8, spoke_w=2.5 * P, spoke_d=1.5 * P, n_rim=12, backing=True,
                   mat="beam_o", hub_mat="oak_d", cap_mat="iron_l", rim_mat="rim_o", band_mat="iron_l", in_mat="oak_d",
                   end_mat="end_o", cap_len=2.5 * P)


def siege_wheel(m, bone, name, c, r, R=None, phase=0.0, ground=True, **kw):
    """Roue d'engin de siege (baliste, belier, element roue_engin) : batlib_b.wheel en bois DORE, 8 gros rayons,
    jante de 12 troncons au bandage de fer clair, fond sombre entre les rayons, moyeu octogonal, chapeau d'essieu
    long. c = centre voulu ; ground : la roue est descendue pour toucher le sol (son point le plus bas a y = 0.004).
    Renvoie (pieces, centre reel)."""
    args = dict(SIEGE_WHEEL, R=R, phase=phase)
    args.update(kw)
    # moyeu (carres de demi-cote 0.8 hub, tournes) toujours a l'interieur de la jante
    args["hub"] = min(args["hub"], (r - args["rim"] / 2 - 0.016) / (0.8 * math.sqrt(2)))
    c = np.array(c, float)
    if ground:
        c[1] -= wheel_low(tuple(c), r, **args) - 0.004
    return wheel(m, bone, name, tuple(c), r, **args), c


def bolt(m, bone, name, tail, head, shaft=0.09, head_len=0.36, head_w=None, vanes=True, vane_len=0.3, vane_h=0.095,
         roll=45.0, blade_roll=0.0, nock=True, binding=True, cock=0):
    """Grand carreau de baliste de tail (encoche) a head (POINTE), 1.40.1 : fut de bois clair carre, encoche FOURCHUE
    (frette et deux dents d'acier), EMPENNAGE de 4 plumes (plans a decoupes 'vane' rouges ; la plume coq cock en
    'vane_c' creme), ligature de tissu rouge, DOUILLE octogonale d'acier clair (deux boites croisees a 45 deg) avec
    son COLLET plus large et plus sombre, et FER en feuille de laurier ACERE de head_len de long : deux PLANS CROISES a
    decoupes ('blade' large et a plat, 'blade_n' plus etroit : section en losange) et NERVURE 3D (baguette fine en
    losange dans l'axe). head_w = demi-largeur du fer (1.45 x le fut par defaut). roll = roulis du fut et
    de l'empennage, blade_roll = roulis du fer (0 : lame a plat). Positions le long de l'axe et demi-sections choisies
    pour l'audit : toutes les faces paralleles qui se recouvrent sont ecartees d'au moins 1/64.
    Renvoie {'R': matrice, 'L': longueur, 'tip': pointe}."""
    a, b = np.asarray(tail, float), np.asarray(head, float)
    d = b - a
    L = float(np.linalg.norm(d))
    R = frame_of(d)
    out = {"R": R, "L": L, "tip": b}
    s = shaft
    hw = head_w if head_w is not None else 1.45 * s
    assert s >= 0.089, "carreau trop fin : faces paralleles a moins de 1/64"
    Rr = R @ rx(roll)
    R45 = R @ rx(roll + 45.0)
    Ls = 0.16                                   # longueur de la douille ; xs0 = son bout arriere (au collet)
    xb0 = L - head_len                          # depart du fer (noye dans la douille)
    xs0 = xb0 - 0.11
    sa = s / 2 + 0.022                          # demi-section de la douille (0.022 au-dessus du fut)

    def at(x):
        return a + R @ np.array([x, 0.0, 0.0])
    # fut : de la frette de l'encoche au milieu de la douille
    xe = xs0 + 0.09
    xf = 0.025 if nock else 0.0
    rbox(m, bone, name + "_fut", at((xf + xe) / 2), (xe - xf, s, s), {"all": "shaft", "+x": "end_o", "-x": "end_o"}, Rr)
    # douille octogonale (la boite a 45 deg plus courte : aucune face de bout coplanaire) et collet plus large
    rbox(m, bone, name + "_douille", at(xs0 + Ls / 2), (Ls, 2 * sa, 2 * sa), "steel", Rr)
    rbox(m, bone, name + "_douille_o", at(xs0 + (0.055 + Ls + 0.02) / 2), (Ls - 0.035, 2 * sa, 2 * sa), "steel", R45)
    sc = sa + 0.02
    rbox(m, bone, name + "_collet", at(xs0), (0.07, 2 * sc, 2 * sc), "steel_d", Rr)
    rbox(m, bone, name + "_collet_o", at(xs0), (0.036, 2 * sc, 2 * sc), "steel_d", R45)
    if binding:
        rbox(m, bone, name + "_ligature", at(xs0 - 0.105), (0.1, 2 * sa, 2 * sa), "cloth_s", Rr)
    # fer : nervure 3D (baguette fine en losange dans l'axe, jusqu'aux 3/5 du fer) puis deux plans croises
    Rc = R @ rx(blade_roll + 45.0)
    c1 = max(1.0 / 64 + 1e-3, 0.3 * s)
    x1, x2 = xs0 + 0.11, xb0 + 0.6 * head_len
    rbox(m, bone, name + "_nervure", at((x1 + x2) / 2), (x2 - x1, 2 * c1, 2 * c1), "steel", Rc)
    for k, (mat, ww, rr) in enumerate((("blade", hw, 90.0), ("blade_n", 0.74 * hw, 0.0))):
        Rk = R @ rx(blade_roll + rr)
        cc = at((xb0 + L) / 2)
        m.plane(bone, "%s_fer%d" % (name, k), "+z", cc[0] - head_len / 2, cc[1] - ww, cc[2],
                cc[0] + head_len / 2, cc[1] + ww, cc[2], mat, rot=Rk)
    if nock:
        se = s / 2 + 0.0175
        rbox(m, bone, name + "_encoche", at(0.025), (0.07, 2 * se, 2 * se), "steel_d", Rr)
        y0, y1 = 0.135 * s, max(0.135 * s + 1.0 / 32 + 1e-3, s / 2)
        for k, sg in enumerate((1, -1)):            # deux dents : la fente de l'encoche entre elles
            rbox(m, bone, "%s_encoche_dent%d" % (name, k), a + Rr @ np.array([-0.02025, sg * (y0 + y1) / 2, 0.0]),
                 (0.0565, y1 - y0, 0.66 * s), "steel_d", Rr)
    if vanes:
        x0 = 0.07
        for k in range(4):
            Rk = R @ rx(roll + 90.0 * k)
            cc = a + Rk @ np.array([x0 + vane_len / 2, s / 2 + vane_h / 2 - 0.01, 0])
            m.plane(bone, "%s_plume%d" % (name, k), "+z", cc[0] - vane_len / 2, cc[1] - vane_h / 2, cc[2],
                    cc[0] + vane_len / 2, cc[1] + vane_h / 2, cc[2], "vane_c" if k == cock else "vane", rot=Rk)
    return out


def octo(m, bone, name, x0, x1, c, r, mat, end=None, inset=1.5 / 64, R=None, ground=False, k=0.62, tiers=2):
    """Prisme OCTOGONAL (en escalier) le long de x, de x0 a x1, axe en c = (y, z), demi-largeur r : deux boites en
    croix (2 r x 2 k r et 2 k r x 2 r), la seconde plus courte de inset a chaque bout (aucune face de bout coplanaire) ;
    les coins rentrants donnent un octogone pixelise (comme la tete du belier de la case 07). R = rotation de toute la
    piece autour du milieu de l'axe. Renvoie les deux boites."""
    y, z = c
    xm = (x0 + x1) / 2
    Rr = np.eye(3) if R is None else np.asarray(R, float)
    mats = {"all": mat, "+x": end or mat, "-x": end or mat}
    a = rbox(m, bone, name, (xm, y, z), (x1 - x0, 2 * r, 2 * k * r), mats, Rr, ground=ground)
    b = rbox(m, bone, name + "_o", (xm, y, z), (x1 - x0 - 2 * inset, 2 * k * r, 2 * r), mats, Rr, ground=ground)
    if tiers >= 3:              # troisieme etage : carre de demi-cote 0.8 r qui arrondit les coins rentrants
        c3 = rbox(m, bone, name + "_c", (xm, y, z), (x1 - x0 - 4 * inset, 1.6 * r, 1.6 * r), mats, Rr, ground=ground)
        return a, b, c3
    return a, b


def ram_beam(m, bone, name, x0, x1, c, r, bands=(), head=True, rings=(), seed=1, tiers=2):
    """Poutre de belier RENFORCEE le long de x : tronc octogonal en bois dore (bout arriere en bois de bout), bandes
    de fer (octogones plus larges), anneaux de suspension sur le dessus (rings = x), et, si head, TETE DE FER au bout
    x0 : manchon octogonal riveté plus large (face avant en plaque 'cap'), collier, et bout de bois qui depasse au
    centre (comme la case 07). Partagee par le belier et l'element poutre_renforcee."""
    y, z = c
    out = {}
    hx = x0 + (0.62 if head else 0.0)
    out["tronc"] = octo(m, bone, name, hx - 0.12, x1, (y, z), r, "beam_o", "end_o", tiers=tiers)
    for i, bx in enumerate(bands):
        octo(m, bone, "%s_bande%d" % (name, i), bx - 0.07, bx + 0.07, (y, z), r + 0.03, "iron_l", inset=1.0 / 32)
    for i, rx_ in enumerate(rings):
        m.box(bone, "%s_anneau%d" % (name, i), rx_ - 0.05, y + r - 0.02, z - 0.07, rx_ + 0.05, y + r + 0.1, z + 0.07, "iron")
        octo(m, bone, "%s_collier%d" % (name, i), rx_ - 0.075, rx_ + 0.075, (y, z), r + 0.035, "iron", inset=1.0 / 32)
    if head:
        rh = r * 1.28
        octo(m, bone, name + "_tete", x0 + 0.1, hx, (y, z), rh, "iron_l", inset=1.0 / 32, tiers=tiers)
        m.box(bone, name + "_tete_face", x0 + 0.02, y - rh * 0.72, z - rh * 0.72, x0 + 0.12, y + rh * 0.72, z + rh * 0.72,
              {"all": "iron_l", "-x": "cap"})
        octo(m, bone, name + "_tete_col", hx - 0.1, hx + 0.03, (y, z), rh + 0.035, "iron", inset=1.0 / 32)
        hn = max(0.09, 0.25 * r)
        m.box(bone, name + "_nez", x0 - 0.16, y - hn, z - hn, x0 + 0.06, y + hn, z + hn,
              {"all": "beam_ol", "-x": "end_o"})
    return out


def chest(m, bone, name, c, w, h, d, yaw=0.0):
    """Petit coffre ferre : caisse en planches dorees, couvercle bombe (deux etages), coins et pentures de fer,
    moraillon ; pose en c = (x, z), tourne de yaw."""
    x, z = c
    b = m.bone("%s_os" % name, parent=bone, pivot=(x, 0, z), rot=ry(yaw))
    m.box(b, name, x - w / 2, 0, z - d / 2, x + w / 2, h * 0.68, z + d / 2, {"all": "oak", "+y": "oak_d"})
    m.box(b, name + "_couvercle", x - w / 2 - 0.02, h * 0.68, z - d / 2 - 0.02, x + w / 2 + 0.02, h * 0.86, z + d / 2 + 0.02,
          {"all": "oak", "+x": "oak_d", "-x": "oak_d"})
    m.box(b, name + "_bombe", x - w / 2 + 0.01, h * 0.86, z - d / 2 + 0.05, x + w / 2 - 0.01, h, z + d / 2 - 0.05, "oak")
    for i, xx in enumerate((x - w * 0.3, x + w * 0.3)):
        m.box(b, "%s_penture%d" % (name, i), xx - 0.035, 0.03, z - d / 2 - 0.035, xx + 0.035, h + 0.02, z + d / 2 + 0.035,
              "iron_l")
    m.box(b, name + "_moraillon", x - 0.04, h * 0.5, z + d / 2 + 0.03, x + 0.04, h * 0.8, z + d / 2 + 0.06, "iron")
    return b


def strip(m, n, x0, x1, y_top, length, z, mat, axis="z"):
    """Lambeau de toile qui pend et ONDULE : os wave_<n> (plan x-y a z, rotation autour de X) ou wavez_<n> (axis
    'x' : plan z-y a x = z, de x0 a x1 en z), pivot au bord HAUT ; le bas reste au-dessus du sol."""
    length = min(length, y_top - 0.02)
    if axis == "z":
        bn = m.bone("wave_%d" % n, pivot=((x0 + x1) / 2, y_top, z))
        return m.plane(bn, "toile_%d" % n, "+z", x0, y_top - length, z, x1, y_top, z, mat)
    bn = m.bone("wavez_%d" % n, pivot=(z, y_top, (x0 + x1) / 2))
    return m.plane(bn, "toile_%d" % n, "+x", z, y_top - length, x0, z, y_top, x1, mat)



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
        spots_of = {}
        for v in FAST:
            for spot in hole_spots(model, A.base[v], v):
                boxes = _edge_boxes(m, model, v, spot, byname)
                own = [bx for bx in boxes if bx.only == v]
                if own:
                    bx = min(own, key=lambda q: float(np.prod(q.hi - q.lo)))
                    acts[id(bx)] = ("drop", bx)
                    continue
                cands = sorted([bx for bx in boxes if not bx.only and bx.plane is None and id(bx) not in tried
                                and float((bx.hi - bx.lo).max()) < 2.0],
                               key=lambda q: float(np.prod(q.hi - q.lo)))
                if cands:
                    acts.setdefault(id(cands[0]), ("grow", cands[0]))
                    spots_of.setdefault(id(cands[0]), []).append((v, spot))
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
        if holes1 < holes0 and cop1 <= cop0 and getattr(m, "hole_prune", False) and len(acts) > 1 and it > 0:
            # (option du modele, 1.40.1) passe groupee reussie, apres la premiere : une boite grossie dont le trou (ou
            # les trous) est TOUJOURS la est remise a sa taille si rien n'empire (les pieces voisines d'une piece
            # retouchee ne grossissent pas sans necessite)
            before = {id(bx): (lo, hi) for bx, lo, hi in snap}
            left = [(v, sp) for v in FAST for sp in hole_spots(model1, A.base[v], v)]

            def still(v, sp):
                return any(v2 == v and sp2[0] == sp[0] and abs(sp2[2] - sp[2]) + abs(sp2[3] - sp[3]) < 1.5 / 16
                           for v2, sp2 in left)
            for key in list(acts):
                kind, bx = acts[key]
                if kind != "grow" or not all(still(v, sp) for v, sp in spots_of.get(key, ())):
                    continue
                cur = (bx.lo.copy(), bx.hi.copy())
                bx.lo, bx.hi = before[id(bx)][0].copy(), before[id(bx)][1].copy()
                m.resolve(verbose=False)
                h3, c3, mod3 = _count_defects(m)
                if h3 <= holes1 and c3 <= cop1:
                    del acts[key]
                    holes1, cop1, model1 = h3, c3, mod3
                else:
                    bx.lo, bx.hi = cur
                    m.resolve(verbose=False)
                    holes1, cop1, model1 = _count_defects(m)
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




# ---------------------------------------------------------------- planche de comparaison (case + rendu 3/4 + couleurs)
def ref_image(name, height=420):
    fn, crop = REF_CASES[name]
    ref = Image.open(os.path.join(REF_DIR, fn)).convert("RGB").crop(crop)
    rs = min(4.0, height / ref.height)
    return ref.resize((int(ref.width * rs), int(ref.height * rs)), Image.LANCZOS)


# ---------------------------------------------------------------- controle des animations (semantique de preview.py)
def _groups(model):
    groups, par = {}, {}

    def walk(g, parent):
        groups[g["name"]] = g
        par[g["name"]] = parent
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c, g["name"])
    for g in model["outliner"]:
        walk(g, None)
    return groups, par


def posed_point(model, pose, bone, p, gp=None):
    """Point p (repere des blocs, au repos) de l'os bone dans la pose (preview.bone_pose) : meme composition que
    preview.build_mesh (os du plus interne au plus externe, echelle puis rotation autour de l'origine, puis position)."""
    groups, par = gp or _groups(model)
    q = np.array([-p[0] * 16, p[1] * 16, -p[2] * 16], float)
    n = bone
    while n is not None:
        g = groups[n]
        o = np.array(g["origin"], float)
        rot = np.array(g.get("rotation", [0, 0, 0]), float)
        r_add, p_add, sc = pose.get(n, (np.zeros(3), np.zeros(3), np.ones(3)))
        q = PV.rot_zyx(rot + r_add) @ ((q - o) * sc) + o + p_add
        n = par[n]
    return np.array([-q[0] / 16, q[1] / 16, -q[2] / 16])


def _pose_at(model, name, t):
    return PV.bone_pose(model, {name: t})


def _pose_diff(pa, pb):
    worst = 0.0
    for n in set(pa) | set(pb):
        ra, xa, sa = pa.get(n, (np.zeros(3), np.zeros(3), np.ones(3)))
        rb, xb, sb = pb.get(n, (np.zeros(3), np.zeros(3), np.ones(3)))
        worst = max(worst, float(np.abs(ra - rb).max()) / 10.0, float(np.abs(xa - xb).max()) / 16.0 * 4,
                    float(np.abs(sa - sb).max()))
    return worst


def _link_on(only, name, t):
    """Lien actif pour l'animation `name` a l'instant t : only = None (toutes), ou noms d'animations, ou (1.41.0)
    triplets (nom, t0, t1) = seulement dans cette fenetre de temps."""
    if only is None:
        return True
    for o in only:
        if o == name:
            return True
        if isinstance(o, tuple) and o[0] == name and o[1] - 1e-9 <= t <= o[2] + 1e-9:
            return True
    return False


def anim_check(model, m, verbose=True):
    """Echantillonne chaque animation tous les 1/50 s (preview.bone_pose) : liens m.links (ecart max), aucune piece
    sous le sol (preview.build_mesh, tous les 1/10 s), evenements (types, instants, points fx_ existants), enchainements
    m.chain (fin de A = debut de B) et retours au repos (m.rest_start / m.rest_end). Renvoie (defauts, rapport)."""
    gp = _groups(model)
    probs = []
    lines = []
    names = {a["name"]: a for a in model.get("animations", [])}
    for a in m.anims:
        L = a.length
        worst = {}
        for t in list(np.arange(0.0, L, 0.02)) + [L]:
            pose = _pose_at(model, a.name, float(t))
            for label, na, pa, nb, pb, tol, only in m.links:
                if not _link_on(only, a.name, float(t)):
                    continue
                d = float(np.linalg.norm(posed_point(model, pose, na, pa, gp) - posed_point(model, pose, nb, pb, gp)))
                if d > worst.get(label, (0, 0))[0]:
                    worst[label] = (d, float(t))
        for label, na, pa, nb, pb, tol, only in m.links:
            d, t = worst.get(label, (0.0, 0.0))
            if d > tol:
                probs.append("%s : lien %s detache (%.3f bloc a t=%.2f s)" % (a.name, label, d, t))
        for label, na, pa, nb, pb, ax, lo, hi, tol in getattr(m, "slides", ()):
            off, rng_ = 0.0, [9.0, -9.0]
            for t in list(np.arange(0.0, L, 0.02)) + [L]:
                pose = _pose_at(model, a.name, float(t))
                dv = posed_point(model, pose, nb, pb, gp) - posed_point(model, pose, na, pa, gp)
                off = max(off, float(np.linalg.norm(np.delete(dv, ax))))
                rng_ = [min(rng_[0], float(dv[ax])), max(rng_[1], float(dv[ax]))]
            worst[label] = (off, 0.0)
            if off > tol or rng_[0] < lo - 1e-6 or rng_[1] > hi + 1e-6:
                probs.append("%s : glissiere %s hors limites (ecart %.3f, course %.2f..%.2f)" % (a.name, label, off, *rng_))
        low = (9.0, 0.0)
        for t in list(np.arange(0.0, L, 0.1)) + [L]:
            qs = PV.build_mesh(model, {a.name: float(t)})
            y = min(float(min(c[1] for c in q[0])) for q in qs)
            if y < low[0]:
                low = (y, float(t))
        if low[0] < -0.02:
            probs.append("%s : piece sous le sol (y=%.3f a t=%.2f s)" % (a.name, low[0], low[1]))
        for e in a.events:
            if not (0.0 <= e[0] <= L + 1e-6):
                probs.append("%s : evenement hors de l'animation %s" % (a.name, e))
            if e[1] in ("impact", "dust"):
                if len(e) < 3 or e[2] not in gp[0] or not e[2].startswith("fx_"):
                    probs.append("%s : point d'evenement absent %s" % (a.name, e))
        if a.name not in names:
            probs.append("animation absente du modele: " + a.name)
        lines.append("%s (%s, %.2f s) : liens %s ; sol min %.3f ; evenements %s" % (
            a.name, a.loop, L, ", ".join("%s %.3f" % (k, v[0]) for k, v in sorted(worst.items())), low[0],
            [list(e) for e in a.events]))
    for an, bn in getattr(m, "chain", ()):
        la = next(x.length for x in m.anims if x.name == an)
        d = _pose_diff(_pose_at(model, an, la), _pose_at(model, bn, 0.0))
        if d > 0.02:
            probs.append("enchainement %s -> %s discontinu (%.3f)" % (an, bn, d))
    for an in getattr(m, "rest_start", ()):
        if _pose_diff(_pose_at(model, an, 0.0), {}) > 0.02:
            probs.append("%s ne part pas du repos" % an)
    for an in getattr(m, "rest_end", ()):
        la = next(x.length for x in m.anims if x.name == an)
        if _pose_diff(_pose_at(model, an, la), {}) > 0.02:
            probs.append("%s ne revient pas au repos" % an)
    if verbose:
        for ln in lines:
            print("  ANIM " + ln)
        print("  ANIM %s: defauts=%d %s" % (model["name"], len(probs), probs[:6]))
    return probs, lines


def _marker(p, mat="feather_s", s=0.25):
    """Deux petits quads croises (repere visuel d'un point fx_) pour les images de controle."""
    U, V, w, h = atlas().regions[mat]
    uv = [(U + 1, V + 1), (U + w - 1, V + 1), (U + w - 1, V + h - 1), (U + 1, V + h - 1)]
    p = np.asarray(p, float)
    out = []
    for d in (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])):
        c = [p + d * s - np.array([0, s, 0]) * 0, p - d * s, p - d * s + np.array([0, 2 * s, 0]), p + d * s + np.array([0, 2 * s, 0])]
        out.append((c, uv, True, 0))
    return out


def anim_frame(model, tex, name, t, W, H, cm, extra=()):
    qs = PV.build_mesh(model, {name: t}) if name else PV.build_mesh(model, {})
    return DL.render(list(qs) + list(extra), np.asarray(tex).astype(float), W, H, cm["eye"], cm["target"],
                     fov=cm.get("fov"), ortho=cm.get("ortho"), bg=(26, 24, 30))


def trail_frame(model, tex, name, times, W, H, eye, target, fov=30, marks=()):
    """Plusieurs instants d'une animation superposes (trajectoire du projectile) + reperes des points fx_."""
    qs = []
    for t in times:
        qs += PV.build_mesh(model, {name: t})
    for p in marks:
        qs += _marker(p)
    return DL.render(qs, np.asarray(tex).astype(float), W, H, eye, target, fov=fov, bg=(26, 24, 30))


# ---------------------------------------------------------------- planche de comparaison (case + rendu 3/4 + couleurs)
def board(model, name, variants=PLAIN, yaw=-24.0, pitch=24.0, label="", frames=None, extra=None, notes=()):
    """<scratchpad>/out140/<name>_cmp.png : la case de reference a cote du rendu 3/4 du modele ; objet V : les 6
    couleurs ; dessous, vues de controle (face, 3/4 droite, dos, dessus) ; puis, par animation, quelques images
    echantillonnees (preview.build_mesh aux instants donnes) et les images supplementaires (trajectoire)."""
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
    if frames:
        cmf = cam(model, yaw, pitch, fov=26)
        for an, times in frames.items():
            rows.append([("%s t=%.2f s" % (an, t), anim_frame(model, A.arr[v0], an, t, W2, H2, cmf)) for t in times])
    if extra:
        rows.append(extra)
    width = max(ref.width + main.width + 24, 3 * (W + 8) + 8, max(sum(im.width + 8 for _t, im in row) + 8 for row in rows))
    height = ref.height + 40 + sum(max(im.height for _t, im in row) + 26 for row in rows) + 14 * len(notes)
    sh = Image.new("RGB", (width, height), (18, 16, 20))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "%s  %s" % (name, label), fill=(240, 230, 210))
    sh.paste(ref, (8, 24))
    sh.paste(main, (16 + ref.width, 24))
    y = 24 + ref.height + 6
    for row in rows:
        x = 8
        for t, im in row:
            sh.paste(im, (x, y + 18))
            dr.text((x + 4, y + 2), t, fill=(235, 225, 200))
            x += im.width + 8
        y += max(im.height for _t, im in row) + 26
    for n in notes:
        dr.text((8, y), n, fill=(200, 200, 170))
        y += 14
    out = os.path.join(OUT, "%s_cmp.png" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    print("planche:", out)
    return out


# ---------------------------------------------------------------- finition : resolve, export, descripteurs, icones, audit
def finish(m, light=0, required=(), variants=PLAIN, yaw=-24.0, pitch=24.0, icon_yaw=None, icon_pitch=None, write=True,
           verbose=False, label="", max_cubes=400, frames=None, extra=None):
    """variants = VARIANTS (objet V : 6 descripteurs, 6 icones, audit des 6 atlas) ou PLAIN (objet sans variante :
    un descripteur, une icone, atlas rouge). Animations : champ "anims" des descripteurs, controle anim_check (ses
    defauts comptent dans l'audit), images des animations dans la planche (frames = {nom: [instants]}, extra =
    fonction (model) -> [(titre, image)])."""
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
    rep = audit(model, A.arr, required, verbose=True, max_cubes=max_cubes, variants=variants)
    notes = []
    if m.anims:
        probs, lines = anim_check(model, m)
        rep["anim"] = probs
        rep["anim_lines"] = lines
        rep["defects"] += len(probs)
        notes = ["controle animations : %d defaut(s) %s" % (len(probs), probs[:3])] + lines
    rep["extent"] = ext
    board(model, m.name, variants, yaw=yaw, pitch=pitch,
          label=label or ("audit: %d defaut(s), %d cubes" % (rep["defects"], rep["cubes"])), frames=frames,
          extra=extra(model) if extra else None, notes=notes)
    return model, rep


def min_y(m, boxes=None):
    """Plus bas point (blocs) des faces des boites donnees (toutes par defaut) : controle avant finish."""
    model = m.to_json(b"")
    names = None if boxes is None else {b.name for b in boxes}
    ys = [f["corners"][:, 1].min() for f in DA.faces_of(model) if names is None or f["el"] in names]
    return float(min(ys))


GENERATORS = ("baliste", "belier", "roue_engin", "fleche_baliste", "poutre_renforcee", "baliste_endommagee",
              "baliste_construction", "munition_fleche")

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
    print("GROUPE G : DEFAUTS TOTAUX = %d" % total)

