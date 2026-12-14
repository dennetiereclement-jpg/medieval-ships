"""Outils communs des montures animales de l'équipe A2 (1.50.0) : construction des .bbmodel (os imbriqués, pivots aux
articulations), texture pixel-art peinte face par face, atlas, fiche et icône.

Repère (celui des caravanes, docs/MONTURES.md et brief §1.2) : Blockbench, 16 px = 1 bloc, origine au sol au centre de
l'animal, l'avant vers -Z (nord), la gauche de l'animal vers -X, le haut vers +Y. Les cubes sont écrits en coordonnées
absolues, au repos ; aucun os n'a de rotation de repos (le socle ajoute ses angles autour des pivots).

Rien ici ne vient d'un autre mod : formes, couleurs et motifs sont les nôtres, peints par ce script.
"""
import base64
import hashlib
import io
import json
import math
import os
import sys
import uuid as _uuid

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "V1"))
import scintillement  # noqa: E402  (1.54, A2f : faces confondues, outil partagé de l'équipe V1)

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
DATA = os.path.join(ROOT, "src/main/resources/data/medievalships")

FACES = ("north", "east", "south", "west", "up", "down")
# face -> (axe de la normale, signe) ; u et v suivent les règles de Blockbench (BbModel.FACE_AXES)
NORMAL = {"north": (2, -1), "south": (2, 1), "west": (0, -1), "east": (0, 1), "up": (1, 1), "down": (1, -1)}
SIDE = ("north", "east", "south", "west")
# (1.54, A2f) faces confondues séparées à l'export par l'outil partagé de l'équipe V1 (Model._scintillement ; False :
# comme en 1.53)
SCINTILLEMENT = True
# (1.54, A2g) une face déjà devant sa voisine, même de 0,01 px, garde sa place (net de l'outil V1, commit V1e) : sans
# lui, la passe inversait aussi des écarts voulus de moins de 0,05 px (89 paires sur la tortue). None : comme en A2f
SCINTILLEMENT_NET = 0.005
# (1.54, A2i) la mâchoire (os jaw et ses enfants) ne bouge pas dans cette passe, comme pour les animaux de l'équipe A1 :
# c'est l'autre face de la paire qui recule (charnière et bouche fermée de jaw_check inchangées). False : comme en A2h
FIGER_MACHOIRE = True


def face_dims(size, f):
    sx, sy, sz = size
    if f in ("north", "south"):
        return sx, sy
    if f in ("east", "west"):
        return sz, sy
    return sx, sz


def rng_of(*keys):
    h = hashlib.sha256("/".join(map(str, keys)).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def rot_bb(r):
    """Rotation Blockbench (degrés) : Rz . Ry . Rx."""
    rx, ry, rz = (math.radians(float(a)) for a in r)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


# ======================================================================== peinture (pixel-art)

def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)


def _c(x):
    return hexc(x) if isinstance(x, str) else np.asarray(x, float)


def blotches(w, h, rng, density, smin=1, smax=3):
    """Masque de taches carrées (pixel-art), environ density de la surface."""
    m = np.zeros((h, w), bool)
    n = int(density * w * h / max(1.0, ((smin + smax) / 2.0) ** 2)) + (1 if density > 0 and rng.random() < density * w * h else 0)
    for _ in range(n):
        sw, sh = int(rng.integers(smin, smax + 1)), int(rng.integers(smin, smax + 1))
        x, y = int(rng.integers(-sw + 1, w)), int(rng.integers(-sh + 1, h))
        m[max(0, y):max(0, y + sh), max(0, x):max(0, x + sw)] = True
    return m


# Palette des cases : aplats propres, deux ou trois tons proches par matière, ombrage doux de haut en bas. Les taches
# des matériaux sont rapprochées de la couleur de base (SPOT_MIX), moins denses (SPOT_DENSITY) et d'au moins 2 px.
SPOT_MIX = 0.55
SPOT_DENSITY = 0.6


def base(w, h, col, rng, noise=2.0):
    a = np.empty((h, w, 3))
    a[:] = _c(col)
    a += rng.normal(0, noise, (h, w, 1))
    return a


def spots(a, c, rng, mix=SPOT_MIX):
    """Taches douces : la couleur de la tache mêlée à la base, en paquets de 2 px au moins (pas de neige de pixels)."""
    h, w = a.shape[:2]
    b = _c(c["base"])
    mix = c.get("mix", mix)  # contraste des taches : par défaut 0.55, plus franc si la matière le demande
    for col, d, smin, smax in c.get("spots", []):
        lo = 2 if min(w, h) >= 4 else 1
        m = blotches(w, h, rng, d * SPOT_DENSITY, max(lo, smin), max(lo, smax, smin))
        a[m] = b * (1 - mix) + _c(col) * mix
    return a


def zone(a, face, top=1.07, bottom=0.82, up=1.06, down=0.74):
    """Ombrage doux par zones : les faces de côté s'assombrissent de haut en bas, le dessus est éclairé, le dessous sombre."""
    h = a.shape[0]
    if face in SIDE:
        if h >= 2:
            k = np.linspace(top, bottom, h)[:, None, None]
            a *= k
    elif face == "up":
        a *= up
    else:
        a *= down
    return a


def bevel(a, face, top=1.08, bottom=0.88, sides=0.95, width=1):
    """Arêtes : le haut d'une face de côté éclairé, le bas assombri (effet de volume des cubes de la référence)."""
    h, w = a.shape[:2]
    if h >= 3 and w >= 3:
        if face in SIDE:
            a[:width] *= top
            a[h - width:] *= bottom
            a[:, :width] *= sides
            a[:, w - width:] *= sides
        else:
            a[:width] *= sides
            a[h - width:] *= sides
            a[:, :width] *= sides
            a[:, w - width:] *= sides
    return a


def stripes(a, face, c, rng):
    """Rayures de félin si c["stripes"] = (couleur, pas, mélange) : bandes de 2 px qui descendent des deux tiers des faces
    de côté (le bas reste clair), en travers du dessus. Sans cette clé, rien n'est tiré au hasard."""
    st = c.get("stripes")
    h, w = a.shape[:2]
    if not st or w < 4 or h < 3:
        return a
    col, gap, mix = st
    cc = _c(col)
    off = int(rng.integers(0, gap))
    if face in SIDE:
        for x0 in range(off, w, gap):
            L = max(2, int(h * 0.66 * rng.uniform(0.55, 1.0)))
            for y in range(L):
                x = x0 + ((y // 3) % 2)
                a[y, x:x + 2] = a[y, x:x + 2] * (1 - mix) + cc * mix
    elif face == "up":
        for y0 in range(off, h, gap):
            for x in range(w):
                y = y0 + ((x // 3) % 2)
                if y < h:
                    a[y:y + 2, x] = a[y:y + 2, x] * (1 - mix) + cc * mix
    return a


def paint_fur(w, h, face, rng, c):
    # pelage peu bruité ; ombre plus marquée en bas des flancs et sous le ventre (ombre de contact)
    a = stripes(spots(base(w, h, c["base"], rng, c.get("noise", 1.6)), c, rng), face, c, rng)
    return bevel(zone(a, face, 1.07, 0.76, 1.06, 0.64), face, 1.05, 0.9, 0.96)


def paint_plain(w, h, face, rng, c):
    a = spots(base(w, h, c["base"], rng, c.get("noise", 1.6)), c, rng)
    if c.get("flat"):
        # aplat sans ombrage de face ni bord sombre : des segments qui se chevauchent (cornes) ne marquent pas de joint ;
        # flat_up / flat_down compensent l'éclairage du dessus et du dessous (le gradin entre deux segments ne brille pas)
        if face == "up":
            a *= c.get("flat_up", 1.0)
        elif face == "down":
            a *= c.get("flat_down", 1.0)
        return a
    return bevel(zone(a, face, 1.05, 0.8, 1.06, 0.66), face, c.get("top", 1.06), c.get("bottom", 0.88), 0.95)


def paint_metal(w, h, face, rng, c):
    """Plaque d'acier bruni : aplat, quelques rayures douces, bord sombre, haut éclairé, rivets aux coins."""
    a = base(w, h, c["base"], rng, c.get("noise", 1.5))
    if not c.get("net"):  # (1.51) net : métal propre, sans rayures
        for _ in range(max(1, (w * h) // 120)):
            y = int(rng.integers(0, h))
            x0 = int(rng.integers(0, w))
            L = int(rng.integers(2, max(3, w // 2 + 2)))
            a[y, x0:x0 + L] *= rng.choice([0.95, 1.04])
    a = spots(a, c, rng)
    a = bevel(zone(a, face, 1.08, 0.8), face, 1.12, 0.82, 0.92)
    if c.get("rivets", True) and w >= 6 and h >= 5:
        riv = _c(c.get("rivet", "c8a868"))
        for x, y in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            a[y, x] = riv
            if y + 1 < h and x + 1 < w:
                a[y + 1, x + 1] *= 0.75
        if w >= 14:
            for x in range(4, w - 3, 5):
                a[1, x] = riv
                a[h - 2, x] = riv
    return a


def paint_gold(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, 2)
    if face in SIDE and h >= 2:
        a = zone(a, face, 1.04, 0.8)
        a[0] = _c(c.get("light", c["base"]))
        a[-1] *= 0.8
    elif face == "up":
        a *= 1.1
    else:
        a *= 0.78
    if c.get("reflet"):
        # (1.51) laiton poli : reflet clair sur la deuxième ligne des flancs et au milieu du dessus, éclat de 2 texels
        hi = _c(c["reflet"])
        if face in SIDE and h >= 3:
            a[1] = a[1] * 0.4 + hi * 0.6
            x = int(rng.integers(0, max(1, w - 1)))
            a[1, x:x + 2] = hi
        elif face == "up" and h >= 3:
            a[h // 2] = a[h // 2] * 0.5 + hi * 0.5
    return a


def paint_leather(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, c.get("noise", 2))
    lo = 2 if min(w, h) >= 4 else 1
    a[blotches(w, h, rng, 0.05, lo, max(lo, 3))] *= 0.92
    a = bevel(zone(a, face, 1.07, 0.8), face, 1.1, 0.84, 0.92)
    if c.get("stitch", True) and w >= 7 and h >= 7:
        st = _c(c.get("stitch_col", "b08a5a"))
        for x in range(2, w - 2, 2):
            a[2, x] = st
            a[h - 3, x] = st
        for y in range(2, h - 2, 2):
            a[y, 2] = st
            a[y, w - 3] = st
    return a


def paint_wood(w, h, face, rng, c):
    """Planches : lignes horizontales (le long de u), veinage léger."""
    a = base(w, h, c["base"], rng, 2)
    step = c.get("plank", 4)
    off = int(rng.integers(0, step))
    for y in range(h):
        if (y + off) % step == step - 1:
            a[y] *= 0.74
        else:
            a[y] *= 1.0 + 0.04 * math.sin((y + off) * 1.7)
    return bevel(zone(a, face, 1.05, 0.86), face, 1.08, 0.84, 0.92)


def paint_roll(w, h, face, rng, c):
    """Couverture roulée / ballot de toile : plis le long de la longueur."""
    a = base(w, h, c["base"], rng, 2)
    horiz = face in ("up", "down") or w >= h
    n = h if horiz else w
    for i in range(n):
        k = 1.0 + 0.07 * math.sin(i * 2.1)
        if horiz:
            a[i] *= k
        else:
            a[:, i] *= k
    return bevel(zone(a, face, 1.05, 0.84), face, 1.08, 0.84, 0.93)


def paint_glow(w, h, face, rng, c):
    """Lueur de chaudière : coeur jaune, bords orange."""
    a = np.empty((h, w, 3))
    hot, warm = _c(c.get("hot", "ffd866")), _c(c.get("warm", "ee7c16"))
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    d = np.maximum(np.abs(xx - cx) / max(1.0, w / 2.0), np.abs(yy - cy) / max(1.0, h / 2.0))
    t = np.clip(d, 0, 1)[..., None]
    a[:] = hot * (1 - t) + warm * t
    a += rng.normal(0, 2, (h, w, 1))
    return a


def paint_eye(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, 1.5)
    if c.get("highlight") and face in SIDE:
        hl = _c(c["highlight"])
        if w >= 2 and h >= 2:
            a[0, 0 if face in ("west", "north") else w - 1] = hl
            a[0, 1 if face in ("west", "north") else w - 2] = hl * 0.85
        else:
            a[0, 0] = hl
    return a


def paint_feather(w, h, face, rng, c):
    """Plumes : stries douces le long de la plume (u), ombrage de haut en bas."""
    a = base(w, h, c["base"], rng, 2)
    for y in range(0, h, 2):
        a[y] *= 0.96
    a = spots(a, c, rng)
    return bevel(zone(a, face, 1.06, 0.84), face, 1.06, 0.88, 0.95)


def paint_shell(w, h, face, rng, c):
    """Carapace ou peau : aplat, taches douces ; joints sombres en appareil de plaques si c["joints"] = (pas u, pas v)."""
    a = spots(base(w, h, c["base"], rng, c.get("noise", 2.5)), c, rng)
    j = c.get("joints")
    if j and w >= 4 and h >= 3:
        gu, gv = j
        dark = c.get("joint_k", 0.68)
        off = int(rng.integers(0, gu))
        for y in range(h):
            if y % gv == gv - 1:
                a[y] *= dark
        for y in range(h):
            row = y // gv
            for x in range(w):
                if (x + off + (gu // 2) * (row % 2)) % gu == gu - 1 and y % gv != gv - 1:
                    a[y, x] *= dark
        if c.get("relief"):
            # écailles en relief : la première ligne de chaque rang éclairée, la dernière avant le joint ombrée
            for y in range(h):
                if y % gv == 0:
                    a[y] *= 1.12
                elif y % gv == gv - 2:
                    a[y] *= 0.88
    return bevel(zone(a, face, 1.07, 0.82), face, 1.08, 0.84, 0.94)


def _lisse(rng, w, h, cell):
    """Bruit doux (grille de cell texels, interpolation en S) : grandes taches sans contour franc."""
    lw, lh = max(2, -(-w // cell) + 1), max(2, -(-h // cell) + 1)
    n = rng.random((lh, lw))
    xs = np.linspace(0, lw - 1, w) if w > 1 else np.zeros(1)
    ys = np.linspace(0, lh - 1, h) if h > 1 else np.zeros(1)
    x0 = np.clip(np.floor(xs).astype(int), 0, lw - 2)
    y0 = np.clip(np.floor(ys).astype(int), 0, lh - 2)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = n[y0][:, x0], n[y0][:, x0 + 1]
    c, d = n[y0 + 1][:, x0], n[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy[:, None]) + (c * (1 - fx) + d * fx) * fy[:, None]


def paint_peint(w, h, face, rng, c):
    """Pixel art peint à la main (1.51, d'après le peintre « peint » de la tête de l'ours, équipe A1) : la palette de 5
    tons mesurés sur la photo (c["pal"], du plus clair au plus sombre) est affinée en 9 demi-tons ; chaque texel prend le
    demi-ton le plus proche d'une valeur faite de :
      - tone (ton de base, réel de 0 à 4), taches douces (tache, cellule) et grain fin (grain) ;
      - dégradé (grad) : haut des flancs plus clair, bas plus sombre ; dessus plus clair, dessous plus sombre ;
      - arriere : plus sombre vers l'arrière (côtés et dessus) ;
      - biseau : liseré clair sur l'arête haute (et l'arête avant du dessus), liseré sombre en bas et sur les côtés ;
      - traits (poils ou écailles) : petits traits de 2 à 3 texels, verticaux, un demi-ton de part et d'autre ;
      - marques [(u0, v0, u1, v1, delta)] en fractions de la face, bord adouci ; reflets : zones au ton le plus clair.
    Rien n'est tiré au hasard ailleurs : les autres peintres ne changent pas."""
    P = [_c(x) for x in c["pal"]]
    F = []
    for i in range(len(P)):
        F.append(P[i])
        if i + 1 < len(P):
            F.append((P[i] + P[i + 1]) / 2)
    F = np.array(F)
    cote = face in SIDE
    v = np.full((h, w), 2.0 * c.get("tone", 2.0))
    v += 2.0 * c.get("tache", 0.5) * (_lisse(rng, w, h, c.get("cellule", 11)) - 0.5) * 2
    v += (rng.random((h, w)) - 0.5) * c.get("grain", 0.3)
    g = c.get("grad", 1.0)
    if cote and h > 1:
        v += g * np.linspace(-1.4, 1.8, h)[:, None]
    elif face == "up":
        v -= 0.4 * g
    elif face == "down":
        v += 0.8 * g
    ar = c.get("arriere", 0.0)
    if ar and w > 1 and face in ("west", "east"):
        r = np.linspace(0.0, 1.0, w)
        v += ar * (r if face == "west" else r[::-1])[None, :]
    elif ar and h > 1 and face == "up":
        v += ar * np.linspace(0.0, 1.0, h)[:, None]
    b = c.get("biseau", 1.0)
    if b and w >= 4 and h >= 4:
        if cote:
            v[0, :] -= 1.8 * b
            v[1, :] -= 0.6 * b
            v[-1, :] += 1.0 * b
            v[:, 0] += 0.5 * b
            v[:, -1] += 0.5 * b
        elif face == "up":
            v[0, :] -= 1.4 * b
            v[:, 0] -= 0.7 * b
            v[:, -1] -= 0.7 * b
            v[-1, :] += 0.5 * b
        else:
            v[0, :] += 0.6 * b
            v[-1, :] += 0.6 * b
    elif b and h >= 2 and cote:
        v[0, :] -= 1.0 * b
    for _ in range(int(w * h * c.get("traits", 1 / 45.0))):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, max(1, h - 1)))
        L = int(rng.integers(2, 4))
        v[y:y + L, x] += 1.0 if rng.random() < 0.6 else -1.0
    for u0, v0, u1, v1, dlt in c.get("marques", ()):
        c0, c1 = int(round(u0 * w)), max(int(round(u0 * w)) + 1, int(round(u1 * w)))
        r0, r1 = int(round(v0 * h)), max(int(round(v0 * h)) + 1, int(round(v1 * h)))
        v[max(0, r0 - 1):r1 + 1, max(0, c0 - 1):c1 + 1] += dlt
        v[r0:r1, c0:c1] += dlt
    idx = np.clip(np.rint(v), 0, len(F) - 1).astype(int)
    for u0, v0, u1, v1 in c.get("reflets", ()):
        c0, c1 = int(round(u0 * w)), max(int(round(u0 * w)) + 1, int(round(u1 * w)))
        r0, r1 = int(round(v0 * h)), max(int(round(v0 * h)) + 1, int(round(v1 * h)))
        idx[r0:r1, c0:c1] = 0
    return F[idx].astype(float)


def paint_grille(w, h, face, rng, c):
    """Fond d'une grille (creux sombre)."""
    a = base(w, h, c["base"], rng, 1.5)
    return a


PAINTERS = {
    "fur": paint_fur, "plain": paint_plain, "metal": paint_metal, "gold": paint_gold, "leather": paint_leather,
    "wood": paint_wood, "roll": paint_roll, "glow": paint_glow, "eye": paint_eye, "feather": paint_feather,
    "shell": paint_shell, "grille": paint_grille, "peint": paint_peint,
}

# matériaux communs (chaque modèle peut en ajouter ou en remplacer)
COMMON = {
    "steel": ("metal", dict(base="77716a", spots=[("68625c", 0.10, 2, 3)])),
    "steel_dark": ("metal", dict(base="4e4a45", rivets=False)),
    "steel_plain": ("metal", dict(base="77716a", rivets=False)),
    "gold": ("gold", dict(base="c08a2e", light="e2ac4a")),
    "brass": ("gold", dict(base="a87a2c", light="caa046")),
    "bronze": ("gold", dict(base="84552a", light="a8703a")),
    "copper": ("gold", dict(base="9a5a32", light="c07a4c")),
    "iron": ("plain", dict(base="3e3a37", noise=1.5)),
    "rivet": ("plain", dict(base="c8b48a", noise=1.5, top=1.0, bottom=1.0)),
    "leather": ("leather", dict(base="6a3e22")),
    "leather_dark": ("leather", dict(base="4a2c1a", stitch_col="94704a")),
    "leather_red": ("leather", dict(base="7a3420", stitch_col="b8845a")),
    "leather_plain": ("leather", dict(base="6a3e22", stitch=False)),
    "strap": ("leather", dict(base="4e301c", stitch=False)),
    "wood": ("wood", dict(base="7a4e2c")),
    "wood_dark": ("wood", dict(base="54361e")),
    "roll_red": ("roll", dict(base="7e3e24")),
    "roll_brown": ("roll", dict(base="6a482c")),
    "roll_tan": ("roll", dict(base="9e7a4c")),
    "canvas": ("roll", dict(base="a48e6a")),
    "glow": ("glow", dict()),
    "glow_eye": ("glow", dict(hot="ffd860", warm="ff8a10")),
    "recess": ("grille", dict(base="261a12")),
    "eye_dark": ("eye", dict(base="1c1a1a", highlight="f4f0e6")),
    "glass": ("eye", dict(base="2a2622", highlight="e8e4d8")),
    "ivory": ("plain", dict(base="e6d8b8", spots=[("cdb994", 0.10, 2, 3)], noise=1.5)),
    "claw": ("plain", dict(base="7c7670", noise=1.5)),
    "claw_light": ("plain", dict(base="cdbc98", noise=1.5)),
}


class Model:
    """Un modèle d'animal : os imbriqués (pivot = articulation), cubes absolus au repos, faces peintes une à une."""

    def __init__(self, mid, materials, tex_size=512, tone=1.0):
        """tone : facteur de luminosité de toute la peinture (hors lueurs), pour caler la luminance sur la case."""
        self.id = mid
        self.tone = float(tone)
        self.mats = dict(COMMON)
        self.mats.update(materials)
        self.tex_size = tex_size
        self.groups = {}
        self.roots = []
        self.cubes = []
        self._n = 0
        self.off = np.zeros(3)
        self.poff = np.zeros(3)
        self.sc, self.sco = 1.0, np.zeros(3)
        # (1.54, A2i) gains de teinte par grande zone (tools/montures/teinte_jeu.py, même règle et même calcul que
        # tools/montures/V2/v2lib.py) : {zone: (gain luma, gain saturation)}, appliqués aux faces de la zone, lueurs
        # exceptées ; vide : texture inchangée
        self.gains_jeu = {}

    # ------------------------------------------------------------------ os et cubes

    def scaled(self, s, about):
        """Contexte : agrandit de s (autour du point about) les cubes écrits dedans ; les pivots des os ne bougent pas."""
        model = self

        class _Ctx:
            def __enter__(self):
                self.prev = model.sc, model.sco.copy()
                model.sc, model.sco = float(s), np.asarray(about, float)

            def __exit__(self, *a):
                model.sc, model.sco = self.prev

        return _Ctx()

    def _tp(self, p):
        return self.sco + self.sc * (np.asarray(p, float) - self.sco) + self.off

    def offset(self, d, pivots=True):
        """Contexte : décale les cubes et pivots écrits dedans de d (px), pour déplacer une partie entière.
        pivots=False : seuls les cubes bougent, les pivots des os restent où ils sont (contrat des os inchangé)."""
        model = self

        class _Ctx:
            def __enter__(self):
                self.prev = model.off.copy(), model.poff.copy()
                model.off = model.off + np.asarray(d, float)
                if pivots:
                    model.poff = model.poff + np.asarray(d, float)

            def __exit__(self, *a):
                model.off, model.poff = self.prev

        return _Ctx()

    def tourne(self, rot, about, garde=()):
        """(1.54, A2i) Contexte : tourne de rot (degrés, Rz.Ry.Rx) autour du point about (écrit comme un pivot d'os) les
        cubes écrits dedans, et les pivots des os créés dedans, sauf ceux de garde (contrat des os inchangé) ; sert à
        relever un cou et la tête qu'il porte sans bouger les pivots du cou et de la tête."""
        model = self

        class _Ctx:
            def __enter__(self):
                self.n, self.os = len(model.cubes), set(model.groups)
                self.P = np.asarray(about, float) + model.poff

            def __exit__(self, *a):
                R, P = rot_bb(rot), self.P
                for c in model.cubes[self.n:]:
                    R0 = np.eye(3) if c["rot"] is None else rot_bb(c["rot"])
                    o = np.asarray(c["origin"], float)
                    o2 = R @ (o - P) + P
                    c["frm"], c["to"], c["origin"] = c["frm"] + (o2 - o), c["to"] + (o2 - o), o2
                    c["rot"] = [float(v) for v in euler_bb(R @ R0)]
                for name, g in model.groups.items():
                    if name not in self.os and name not in garde:
                        g["origin"] = [round(float(v), 4) for v in R @ (np.asarray(g["origin"], float) - P) + P]

        return _Ctx()

    def uid(self, *k):
        self._n += 1
        return str(_uuid.uuid5(_uuid.NAMESPACE_URL, "medievalships/montures/%s/%d/%s" % (self.id, self._n, "/".join(map(str, k)))))

    def pivot_cubes(self, p, rot=None, origin=None):
        """Pivot à passer à bone() pour qu'il tombe pile sur le point p écrit comme un coin de cube dans les contextes en
        cours (offset sans pivots, scaled), éventuellement tourné comme un cube (rot autour de origin) : sert à poser le
        pivot d'une mâchoire sur sa charnière (1.54)."""
        p = self._tp(p)
        if rot is not None:  # comme box() : rotation autour de l'origine, après agrandissement et décalage
            o = self._tp(origin)
            p = rot_bb(rot) @ (p - o) + o
        return p - self.poff

    def bone(self, name, pivot, parent=None):
        if name in self.groups:
            raise ValueError("os en double : " + name)
        pivot = np.asarray(pivot, float) + self.poff
        g = dict(name=name, origin=[round(float(x), 4) for x in pivot], children=[], uuid=self.uid("g", name), parent=parent)
        self.groups[name] = g
        if parent is None:
            self.roots.append(g)
        else:
            self.groups[parent]["children"].append(g)
        return name

    def box(self, bone, name, frm, to, mat, rot=None, origin=None, skip=(), dens=1.0, gain=1.0):
        """Cube de frm à to (px). mat : matériau de toutes les faces, ou dict face/side/top/bottom/all -> matériau ;
        skip : faces non dessinées (cachées par construction). rot : rotation (degrés, Rz.Ry.Rx) autour de origin.
        gain : facteur de luminosité de la peinture (reflet d'un biseau, ombre d'un dessous)."""
        frm, to = self._tp(frm), self._tp(to)
        frm, to = np.minimum(frm, to), np.maximum(frm, to)
        if origin is not None:
            origin = self._tp(origin)
        if isinstance(mat, str):
            mats = {f: mat for f in FACES}
        else:
            mats = {}
            for f in FACES:
                m = mat.get(f)
                if m is None and f in SIDE:
                    m = mat.get("side")
                if m is None and f == "up":
                    m = mat.get("top")
                if m is None and f == "down":
                    m = mat.get("bottom")
                if m is None:
                    m = mat.get("all")
                mats[f] = m
        for f in skip:
            mats[f] = None
        glow = any(m is not None and self.mats[m][0] == "glow" for m in mats.values())
        if glow and not name.startswith("glow"):
            name = "glow_" + name
        for m in mats.values():
            if m is not None and m not in self.mats:
                raise KeyError("matériau inconnu : %s (%s)" % (m, name))
        c = dict(bone=bone, name=name, frm=frm, to=to, mats=mats, rot=None if rot is None or not any(abs(x) > 1e-6 for x in rot)
                 else [float(x) for x in rot], origin=(frm + to) / 2 if origin is None else np.asarray(origin, float), dens=dens,
                 gain=float(gain))
        self.cubes.append(c)
        return c

    def cbox(self, bone, name, center, size, mat, **kw):
        center, size = np.asarray(center, float), np.asarray(size, float)
        return self.box(bone, name, center - size / 2, center + size / 2, mat, **kw)

    def rbox(self, bone, name, frm, to, mat, c=1.0, axis="z", corners="all", ends=True, hl=1.1, sh=0.86, rot=None,
             origin=None, skip=(), cb=None, mat_top=None, **kw):
        """Volume arrondi : boîte dont les arêtes parallèles à axis sont coupées à 45° (largeur c). corners : 'all' (section
        octogonale), 'top' / 'bottom' (deux arêtes du haut / du bas ; pour axis='y' : 'front' / 'back'), ou liste de
        (su, sv) dans le plan de la section (u, v) = (x, y) pour axis z, (z, y) pour x, (x, z) pour y.
        Le cœur est une bande pleine et des bandes plus étroites de c (sans faces superposées) ; chaque biseau est une barre
        carrée de côté c.sqrt(2) tournée de 45° autour de axis, centrée sur le coin intérieur : une seule de ses faces sort,
        pile sur la diagonale du coin coupé (reflet hl pour un biseau du haut, ombre sh pour un biseau du bas). rot/origin
        tournent tout l'ensemble comme un cube ordinaire. cb : largeur des biseaux du dessous (coins v-) si elle diffère de c.
        mat_top : matière de la bande et des biseaux du haut (un dos plus foncé, des écailles), sinon mat.
        Le volume reste dans la boîte d'origine."""
        frm, to = np.minimum(np.asarray(frm, float), np.asarray(to, float)), np.maximum(np.asarray(frm, float), np.asarray(to, float))
        gk = kw.pop("gain", 1.0)  # gain de toute la pièce (1 par défaut), multiplié par le reflet / l'ombre des biseaux
        A = "xyz".index(axis)
        U, V = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[A]
        if corners == "all":
            cs = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        elif corners in ("top", "back"):
            cs = [(-1, 1), (1, 1)]
        elif corners in ("bottom", "front"):
            cs = [(-1, -1), (1, -1)]
        else:
            cs = list(corners)
        c = min(c, (to[U] - frm[U]) / 2 - 0.05, (to[V] - frm[V]) / 2 - 0.05)
        cl = c if cb is None else min(cb, (to[U] - frm[U]) / 2 - 0.05, (to[V] - frm[V]) / 2 - 0.05)
        vlo, vhi = any(sv < 0 for _, sv in cs), any(sv > 0 for _, sv in cs)
        out = []
        one_side = len({su for su, _ in cs}) == 1 and len(cs) > 1
        if one_side:
            cl = c

        def cs_(sv):
            return c if sv > 0 else cl
        if one_side:
            # coins d'un seul côté u : cœur rétréci de c de ce côté, toute la hauteur v, et une bande de côté rétrécie en v
            su0 = cs[0][0]
            a, b = frm.copy(), to.copy()
            if su0 > 0:
                b[U] -= c
            else:
                a[U] += c
            out.append(self.box(bone, name, a, b, mat, rot=rot, origin=origin, skip=skip, gain=gk, **kw))
            a, b = frm.copy(), to.copy()
            if su0 > 0:
                a[U] = to[U] - c
            else:
                b[U] = frm[U] + c
            a[V] += c if vlo else 0
            b[V] -= c if vhi else 0
            out.append(self.box(bone, name + "_c", a, b, mat, rot=rot, origin=origin, skip=skip, gain=gk, **kw))
            vlo = vhi = None
        # bande pleine (toute la largeur u), puis bandes du haut / du bas plus étroites là où il y a des coins coupés
        a, b = frm.copy(), to.copy()
        a[V] += cl if vlo else 0
        b[V] -= c if vhi else 0
        if vlo is not None:
            out.append(self.box(bone, name, a, b, mat, rot=rot, origin=origin, skip=skip, gain=gk, **kw))
        for sv, on in ((1, vhi), (-1, vlo)):
            if not on:
                continue
            a, b = frm.copy(), to.copy()
            if sv > 0:
                a[V] = to[V] - c
            else:
                b[V] = frm[V] + cl
            a[U] += cs_(sv) if (-1, sv) in cs else 0
            b[U] -= cs_(sv) if (1, sv) in cs else 0
            mt = mat_top if (sv > 0 and mat_top is not None) else mat
            out.append(self.box(bone, name + ("_h" if sv > 0 else "_b"), a, b, mt, rot=rot, origin=origin, skip=skip, gain=gk, **kw))
        # barres de biseau : la face qui sort selon le coin (voir la docstring)
        face = {2: {(1, 1): "east", (-1, 1): "up", (-1, -1): "west", (1, -1): "down"},
                0: {(1, 1): "up", (1, -1): "south", (-1, -1): "down", (-1, 1): "north"},
                1: {(1, 1): "south", (1, -1): "east", (-1, 1): "west", (-1, -1): "north"}}[A]
        end_faces = {2: ("north", "south"), 0: ("east", "west"), 1: ("up", "down")}[A]
        R45 = rot_bb([45 if A == 0 else 0, 45 if A == 1 else 0, 45 if A == 2 else 0])
        Re = rot_bb(rot) if rot is not None else np.eye(3)
        o = np.asarray(origin, float) if origin is not None else (frm + to) / 2
        e = 0.06 if ends else 0.0
        for su, sv in cs:
            k = cs_(sv)
            d = k * math.sqrt(2)
            p = (frm + to) / 2
            p[U] = (to[U] - k) if su > 0 else (frm[U] + k)
            p[V] = (to[V] - k) if sv > 0 else (frm[V] + k)
            size = np.empty(3)
            size[A] = to[A] - frm[A] - 2 * e
            size[U] = size[V] = d
            pw = o + Re @ (p - o) if rot is not None else p
            keep = {face[(su, sv)]} | (set(end_faces) if ends else set())
            g = hl if (A != 1 and sv > 0) else (sh if (A != 1 and sv < 0) else 1.0)
            mt = mat_top if (sv > 0 and mat_top is not None) else mat
            self.cbox(bone, "%s_biseau%d%d" % (name, su + 1, sv + 1), pw, size, mt, rot=euler_bb(Re @ R45), origin=pw,
                      skip=tuple(f for f in FACES if f not in keep) + tuple(skip), gain=g * gk, **kw)
        return out

    def pair(self, fn, *a, **kw):
        """Appelle fn(side, sx) pour la gauche (sx = -1, côté -X) puis la droite (sx = +1)."""
        for side, sx in (("l", -1), ("r", 1)):
            fn(side, sx, *a, **kw)

    # ------------------------------------------------------------------ pièces paramétriques

    def gear(self, bone, name, center, axis, radius, thick, mat="gold", teeth=10, hub_mat="bronze", spokes=True,
             tooth=None, hole_mat=None, segs=None, ring=None, hub=True):
        """Engrenage en volume : jante en anneau de cubes, dents, moyeu et rayons en croix. axis : 'x', 'y' ou 'z'.
        segs : nombre de segments de la jante (par défaut un par dent) ; ring : largeur de la jante ; hub=False : jante et
        dents seules (une roue dentée évidée qui encadre un hublot)."""
        cx, cy, cz = center
        ring_w = ring or max(1.0, radius * 0.28)
        tooth = tooth or (max(1.0, radius * 0.3), max(1.0, radius * 0.32))
        n = segs or max(8, teeth)
        nt = n if segs is None else teeth

        def place(u, v, su, sv, sn, nm, m, ang):
            # u, v dans le plan du disque ; ang : rotation dans ce plan (degrés)
            if axis == "x":
                c = (cx, cy + v, cz + u)
                s = (sn, sv, su)
                rot = (ang, 0, 0)
            elif axis == "z":
                c = (cx + u, cy + v, cz)
                s = (su, sv, sn)
                rot = (0, 0, ang)
            else:
                c = (cx + u, cy, cz + v)
                s = (su, sn, sv)
                rot = (0, -ang, 0)
            self.cbox(bone, nm, c, s, m, rot=rot if abs(ang) > 1e-6 else None, origin=c)

        # jante : n segments tangents
        seg = 2 * math.pi * (radius - ring_w / 2) / n * 1.08
        for i in range(n):
            a = 2 * math.pi * i / n
            r = radius - ring_w / 2
            u, v = r * math.cos(a), r * math.sin(a)
            place(u, v, ring_w, seg, thick, "%s_jante%d" % (name, i), mat, math.degrees(a))
        for i in range(nt):
            # dent
            a2 = 2 * math.pi * i / nt + math.pi / nt
            rt = radius + tooth[1] / 2 - 0.15
            place(rt * math.cos(a2), rt * math.sin(a2), tooth[1], tooth[0], thick * 0.9, "%s_dent%d" % (name, i), mat,
                  math.degrees(a2))
        if not hub:
            return
        # moyeu et rayons
        hub = max(1.0, radius * 0.34)
        place(0, 0, hub, hub, thick * 1.25, name + "_moyeu", hub_mat, 0)
        if spokes:
            L = 2 * (radius - ring_w) + 0.2
            sw = max(0.8, radius * 0.16)
            place(0, 0, L, sw, thick * 0.8, name + "_rayon_a", hub_mat, 0)
            place(0, 0, sw, L, thick * 0.8, name + "_rayon_b", hub_mat, 0)
        if hole_mat:
            place(0, 0, 2 * (radius - ring_w) + 0.1, 2 * (radius - ring_w) + 0.1, thick * 0.4, name + "_fond", hole_mat, 0)

    def boiler(self, frame_bone, glow_bone, name, x_face, sx, y0, y1, z0, z1, slots=3, frame_w=0.7, depth=0.8,
               frame_mat="bronze", sep_mat="iron", cap="brass", glow_mat="glow"):
        """Chaudière vue de côté, sur la face x = x_face d'une plaque (sx : sens vers l'extérieur) : un fond lumineux
        (dans glow_bone, pleine lumière) derrière un cadre en relief et slots - 1 barreaux sombres minces (dans
        frame_bone) : slots fentes lumineuses comme sur les cases de référence."""
        xo = x_face + sx * depth
        lo, hi = min(x_face, xo), max(x_face, xo)
        self.box(glow_bone, name + "_feu", (min(x_face - sx * 0.2, x_face + sx * 0.25), y0 + frame_w, z0 + frame_w),
                 (max(x_face - sx * 0.2, x_face + sx * 0.25), y1 - frame_w, z1 - frame_w), glow_mat)
        self.box(frame_bone, name + "_cadre_h", (lo, y1 - frame_w, z0), (hi, y1, z1), frame_mat)
        self.box(frame_bone, name + "_cadre_b", (lo, y0, z0), (hi, y0 + frame_w, z1), frame_mat)
        self.box(frame_bone, name + "_cadre_av", (lo, y0 + frame_w, z0), (hi, y1 - frame_w, z0 + frame_w), frame_mat)
        self.box(frame_bone, name + "_cadre_ar", (lo, y0 + frame_w, z1 - frame_w), (hi, y1 - frame_w, z1), frame_mat)
        span = (z1 - z0) - 2 * frame_w
        bw = min(0.5, span / (slots * 3.0))
        for i in range(1, slots):
            z = z0 + frame_w + span * i / slots
            self.box(frame_bone, "%s_barreau%d" % (name, i), (min(x_face, x_face + sx * depth * 0.7), y0 + frame_w, z - bw / 2),
                     (max(x_face, x_face + sx * depth * 0.7), y1 - frame_w, z + bw / 2), sep_mat)
        if cap:
            self.box(frame_bone, name + "_fronton", (min(xo, xo - sx * 0.5), y1, z0 + (z1 - z0) * 0.25),
                     (max(xo, xo - sx * 0.5), y1 + 0.7, z1 - (z1 - z0) * 0.25), cap)
            self.box(frame_bone, name + "_socle", (min(xo, xo - sx * 0.5), y0 - 0.6, z0 + (z1 - z0) * 0.15),
                     (max(xo, xo - sx * 0.5), y0, z1 - (z1 - z0) * 0.15), frame_mat)

    def strap(self, bone, name, x0, x1, y0, y1, z0, z1, mat="strap", t=0.4):
        """Sangle qui ceinture une boîte (x0..x1, y0..y1) à z0..z1 : dessus et deux côtés (pas de dessous)."""
        self.box(bone, name + "_dessus", (x0 - t, y1, z0), (x1 + t, y1 + t, z1), mat)
        self.box(bone, name + "_g", (x0 - t, y0, z0), (x0, y1, z1), mat)
        self.box(bone, name + "_d", (x1, y0, z0), (x1 + t, y1, z1), mat)

    def roll(self, bone, name, center, length, radius, axis="x", mat="roll_red", straps=2, strap_mat="strap"):
        """Rouleau (couverture) : cylindre en 3 cubes croisés, sangles."""
        cx, cy, cz = center
        r = radius
        if axis == "x":
            self.cbox(bone, name, center, (length, 2 * r * 0.72, 2 * r), mat)
            self.cbox(bone, name + "_b", center, (length - 0.2, 2 * r, 2 * r * 0.72), mat)
            for i in range(straps):
                x = cx - length / 2 + length * (i + 1) / (straps + 1)
                self.cbox(bone, "%s_sangle%d" % (name, i), (x, cy, cz), (0.8, 2 * r * 0.72 + 0.3, 2 * r + 0.3), strap_mat)
        else:
            self.cbox(bone, name, center, (2 * r, 2 * r * 0.72, length), mat)
            self.cbox(bone, name + "_b", center, (2 * r * 0.72, 2 * r, length - 0.2), mat)
            for i in range(straps):
                z = cz - length / 2 + length * (i + 1) / (straps + 1)
                self.cbox(bone, "%s_sangle%d" % (name, i), (cx, cy, z), (2 * r + 0.3, 2 * r * 0.72 + 0.3, 0.8), strap_mat)

    def horn(self, bone, name, base_c, direction, length, r0, r1, mat="ivory", segs=4, curve=(0, 0, 0), round=0.0,
             gain_tip=None, overlap=0.56, **kw):
        """Corne ou croc conique : segments de section décroissante le long de direction (courbée par curve).
        round > 0 : section octogonale (arêtes coupées de round x rayon), sinon carrée.
        gain_tip : gain du dernier segment (dégradé de la base, gain 1 ou kw["gain"], vers une pointe plus claire) ;
        overlap : demi-longueur d'un segment en pas (0,56 : chevauchement de 12 % ; 0,75 : chaque segment couvre la moitié
        de ses voisins). kw passe aux cubes (gain...). Par défaut rien ne change."""
        p = np.asarray(base_c, float)
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        curve = np.asarray(curve, float)
        step = length / segs
        g0 = kw.pop("gain", 1.0)
        for i in range(segs):
            t = (i + 0.5) / segs
            r = r0 + (r1 - r0) * t
            dd = d + curve * t
            dd /= np.linalg.norm(dd)
            c = p + dd * step / 2
            # orientation : axe local Y le long de dd
            rot = dir_to_rot(dd)
            k = dict(kw)
            if gain_tip is not None:
                k["gain"] = g0 + (gain_tip - g0) * (i / max(1, segs - 1))
            elif g0 != 1.0:
                k["gain"] = g0
            if round > 0 and r > 0.45:
                h = np.array([r, step * overlap, r])
                self.rbox(bone, "%s_%d" % (name, i), c - h, c + h, mat, c=round * r, axis="y", corners="all", rot=rot,
                          origin=c, **k)
            else:
                self.cbox(bone, "%s_%d" % (name, i), c, (2 * r, step * 2 * overlap, 2 * r), mat, rot=rot, origin=c, **k)
            p = p + dd * step

    def chain(self, bone, name, p0, p1, links=6, mat="gold", size=0.9):
        """Chaîne : maillons alternés le long du segment p0 -> p1."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        for i in range(links):
            t = (i + 0.5) / links
            c = p0 + (p1 - p0) * t
            s = (size, size * 1.4, size * 0.5) if i % 2 == 0 else (size * 0.5, size * 1.4, size)
            d = p1 - p0
            rot = dir_to_rot(d / np.linalg.norm(d))
            self.cbox(bone, "%s_%d" % (name, i), c, s, mat, rot=rot, origin=c)

    # ------------------------------------------------------------------ construction

    def _hidden(self):
        """Faces entièrement couvertes par un autre cube non tourné du même os (collées ou enfouies) : retirées, comme
        le font les générateurs des caravanes (BbModel : une face absente du fichier est une face cachée)."""
        by_bone = {}
        for c in self.cubes:
            if c["rot"] is None:
                by_bone.setdefault(c["bone"], []).append(c)
        removed = 0
        for cubes in by_bone.values():
            arr = np.array([[*c["frm"], *c["to"]] for c in cubes])
            for i, c in enumerate(cubes):
                for f in FACES:
                    if c["mats"][f] is None:
                        continue
                    ax, sg = NORMAL[f]
                    plane = c["to"][ax] if sg > 0 else c["frm"][ax]
                    o = [a for a in range(3) if a != ax]
                    eps = 1e-4
                    # l'autre cube doit dépasser du plan vers l'extérieur et couvrir tout le rectangle de la face
                    if sg > 0:
                        cond = (arr[:, ax] <= plane + eps) & (arr[:, 3 + ax] >= plane + 0.05)
                    else:
                        cond = (arr[:, 3 + ax] >= plane - eps) & (arr[:, ax] <= plane - 0.05)
                    for a in o:
                        cond &= (arr[:, a] <= c["frm"][a] + eps) & (arr[:, 3 + a] >= c["to"][a] - eps)
                    cond[i] = False
                    # un cube lumineux ne cache pas une face (on la voit par les fentes) ; un cube sans faces non plus
                    if cond.any():
                        for j in np.nonzero(cond)[0]:
                            if not cubes[j]["name"].startswith("glow"):
                                c["mats"][f] = None
                                removed += 1
                                break
        return removed

    def _scintillement(self):
        """(1.54, A2f) Faces confondues : deux faces de même sens dans le même plan qui se recouvrent scintillent en jeu
        (z-fighting). La revue en jeu de la 1.53.3 en a trouvé sur les cinq animaux (nuque et collier du smilodon,
        plaques du dôme et pattes de la tortue, genoux et bosse du chameau...). On les sépare avec l'outil partagé de
        l'équipe V1 (tools/montures/V1/scintillement.py, comme le loup, l'ours et les véhicules) : l'une des deux faces
        recule dans sa propre boîte, rien d'autre ne bouge (ni os, ni pivot, ni repère) ; une face au sol ne bouge pas.
        Appelé après la peinture : les faces gardent leur taille dans l'atlas. Rend le nombre de faces reculées."""
        boxes, cubes = [], []

        def dans_jaw(bone):
            while bone is not None:
                if bone == "jaw":
                    return True
                bone = self.groups[bone]["parent"]
            return False

        for c in self.cubes:
            faces = [f for f in FACES if c["mats"][f] is not None]
            if faces:
                # aucun os n'a de rotation de repos : la chaîne des os ne change rien ; coordonnées arrondies comme dans
                # le .bbmodel (un écart pile au seuil ou un coin pile sur une arête basculent à 1e-4 px près)
                boxes.append({"frm": np.round(np.array(c["frm"], float), 4), "to": np.round(np.array(c["to"], float), 4),
                              "origin": np.round(np.array(c["origin"], float), 4),
                              "rot": None if c["rot"] is None else [round(float(v), 4) for v in c["rot"]],
                              "faces": faces, "chain": [], "fige": FIGER_MACHOIRE and dans_jaw(c["bone"])})
                cubes.append(c)
        # passes jusqu'à ce que plus rien ne bouge (les plaques du dôme de la tortue en demandent cinq), puis contrôle
        # après arrondi
        n = 0
        for _ in range(3):
            n += sum(scintillement.corriger(boxes, passes=8, net=SCINTILLEMENT_NET))
            for b in boxes:
                b["frm"], b["to"] = np.round(b["frm"], 4), np.round(b["to"], 4)
            # restent seules les paires de dessous posés au sol (sabots et griffes à y = 0), qui ne bougent jamais
            if all(scintillement._au_sol(a) and scintillement._au_sol(b) for a, b, _ in scintillement.paires(boxes)):
                break
        for c, b in zip(cubes, boxes):
            c["frm"], c["to"] = b["frm"], b["to"]
        return n

    def build(self):
        if getattr(self, "_built", False):
            return self
        self.removed = self._hidden()
        S = self.tex_size
        # faces visibles -> taille en texels
        items = []
        shared = {}
        zones = [None] * len(self.cubes)
        if self.gains_jeu:  # (1.54, A2i)
            sys.path.insert(0, os.path.join(HERE, ".."))
            from teinte_jeu import zone_de

            def chaine(b):
                out = []
                while b is not None:
                    out.append(b)
                    b = self.groups[b]["parent"]
                return out
            zones = [zone_de(c["name"], chaine(c["bone"])) for c in self.cubes]
        for ci, c in enumerate(self.cubes):
            size = c["to"] - c["frm"]
            for f in FACES:
                m = c["mats"][f]
                if m is None:
                    continue
                fw, fh = face_dims(size, f)
                tw, th = max(1, int(round(fw * c["dens"]))), max(1, int(round(fh * c["dens"])))
                key = None
                if tw * th <= 12 or self.mats[m][0] in ("glow", "grille"):
                    key = (m, tw, th, f in SIDE, c["gain"])
                    if self.mats[m][1].get("flat") and f not in SIDE:
                        key = key + (f,)  # aplat : dessus et dessous peints différemment (flat_up / flat_down)
                    if zones[ci] in self.gains_jeu and self.mats[m][0] != "glow":
                        key = key + ("zone", zones[ci])  # (1.54, A2i) texels à part pour la zone corrigée
                items.append(dict(ci=ci, f=f, m=m, tw=tw, th=th, key=key))
        # rangement en étagères (plus hautes d'abord) ; les petites faces identiques partagent leurs texels
        order = sorted(range(len(items)), key=lambda i: (-items[i]["th"], -items[i]["tw"]))
        x = y = rowh = 0
        place = {}
        for i in order:
            it = items[i]
            if it["key"] is not None and it["key"] in shared:
                place[i] = shared[it["key"]]
                continue
            if x + it["tw"] > S:
                x, y, rowh = 0, y + rowh, 0
            if y + it["th"] > S:
                raise ValueError("%s : atlas %dx%d plein" % (self.id, S, S))
            place[i] = (x, y)
            if it["key"] is not None:
                shared[it["key"]] = (x, y)
            x += it["tw"]
            rowh = max(rowh, it["th"])
        self.atlas_used = y + rowh
        img = np.zeros((S, S, 4))
        painted = set()
        for i, it in enumerate(items):
            px, py = place[i]
            c = self.cubes[it["ci"]]
            if (px, py) not in painted:
                kind, params = self.mats[it["m"]]
                rng = rng_of(self.id, c["name"], it["f"], it["m"])
                a = PAINTERS[kind](it["tw"], it["th"], it["f"], rng, params)
                g = c["gain"] * (1.0 if kind == "glow" else self.tone)
                if g != 1.0:
                    a = a * g
                if zones[it["ci"]] in self.gains_jeu and kind != "glow":
                    # (1.54, A2i) gain de la zone : saturation (écart au gris) puis luminance, comme v2lib
                    gl, gs = self.gains_jeu[zones[it["ci"]]]
                    yl = (np.clip(a, 0, 255) @ np.array([0.299, 0.587, 0.114]))[..., None]
                    a = (yl + (np.clip(a, 0, 255) - yl) * gs) * gl
                img[py:py + it["th"], px:px + it["tw"], :3] = a
                img[py:py + it["th"], px:px + it["tw"], 3] = 255
                painted.add((px, py))
            c.setdefault("uv", {})[it["f"]] = [px, py, px + it["tw"], py + it["th"]]
        self.image = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
        self.zfight = self._scintillement() if SCINTILLEMENT else 0
        self._built = True
        return self

    def png_bytes(self):
        b = io.BytesIO()
        self.image.save(b, "PNG", optimize=True)
        return b.getvalue()

    def to_json(self):
        S = self.tex_size
        elements = []
        uuids = {}
        for ci, c in enumerate(self.cubes):
            faces = {}
            for f in FACES:
                if c["mats"][f] is None:
                    continue
                faces[f] = {"uv": [round(float(v), 4) for v in c["uv"][f]], "texture": 0}
            if not faces:
                continue
            u = self.uid("e", c["name"])
            uuids[ci] = u
            el = {"name": c["name"], "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
                  "allow_mirror_modeling": True,
                  "from": [round(float(v), 4) for v in c["frm"]], "to": [round(float(v), 4) for v in c["to"]],
                  "autouv": 0, "color": len(elements) % 8, "origin": [round(float(v), 4) for v in c["origin"]],
                  "faces": faces, "type": "cube", "uuid": u}
            if c["rot"] is not None:
                el["rotation"] = [round(v, 4) for v in c["rot"]]
            elements.append(el)
        by_bone = {}
        for ci, c in enumerate(self.cubes):
            if ci in uuids:
                by_bone.setdefault(c["bone"], []).append(uuids[ci])

        def out_group(g):
            return {"name": g["name"], "origin": g["origin"], "rotation": [0.0, 0.0, 0.0], "color": 0, "uuid": g["uuid"],
                    "export": True, "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True,
                    "autouv": 0, "children": by_bone.get(g["name"], []) + [out_group(ch) for ch in g["children"]]}

        tex = {"path": "", "name": self.id + ".png", "folder": "entity/montures", "namespace": "medievalships", "id": "0",
               "group": "", "width": S, "height": S, "uv_width": S, "uv_height": S, "particle": False,
               "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
               "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
               "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": self.uid("tex"),
               "relative_path": "../../../textures/entity/montures/%s.png" % self.id,
               "source": "data:image/png;base64," + base64.b64encode(self.png_bytes()).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False},
                "name": self.id, "model_identifier": self.id, "visible_box": [4, 3, 0],
                "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [],
                "unhandled_root_fields": {}, "resolution": {"width": S, "height": S},
                "elements": elements, "outliner": [out_group(g) for g in self.roots], "textures": [tex], "animations": []}

    def save(self):
        self.build()
        mp = os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % self.id)
        tp = os.path.join(ASSETS, "textures/entity/montures/%s.png" % self.id)
        os.makedirs(os.path.dirname(mp), exist_ok=True)
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        self.image.save(tp, "PNG", optimize=True)
        with open(mp, "w") as f:
            json.dump(self.to_json(), f, separators=(",", ":"))
        n = sum(1 for c in self.cubes if any(m is not None for m in c["mats"].values()))
        print("%s : %d cubes, %d os, %d faces cachées retirées, %d faces reculées (scintillement), atlas %d/%d lignes" % (
            self.id, n, len(self.groups), self.removed, self.zfight, self.atlas_used, self.tex_size))
        return mp, tp


def dir_to_rot(d):
    """Angles Blockbench (Rz.Ry.Rx) qui amènent l'axe local +Y sur la direction d (sans roulis autour de d)."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    # +Y -> d : d'abord Rx (bascule vers +Z / -Z), puis Rz... on cherche R = Rz(c) Ry(0) Rx(a) avec R.(0,1,0) = d
    # Rx(a).(0,1,0) = (0, cos a, sin a) ; Rz(c).(0, ca, sa) = (-sin c * ca, cos c * ca, sa)
    a = math.asin(max(-1.0, min(1.0, d[2])))
    ca = math.cos(a)
    if ca < 1e-9:
        return [math.degrees(a), 0.0, 0.0]
    c = math.atan2(-d[0], d[1])
    return [math.degrees(a), 0.0, math.degrees(c)]


def euler_bb(R):
    """Angles Blockbench (Rz.Ry.Rx, degrés) d'une matrice de rotation."""
    y = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    if abs(math.cos(y)) < 1e-9:
        x, z = math.atan2(-R[1, 2], R[1, 1]), 0.0
    else:
        x, z = math.atan2(R[2, 1], R[2, 2]), math.atan2(R[1, 0], R[0, 0])
    return [round(math.degrees(v), 4) for v in (x, y, z)]


def save_fiche(mid, fiche):
    p = os.path.join(DATA, "montures/%s.json" % mid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p
