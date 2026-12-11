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
import uuid as _uuid

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
DATA = os.path.join(ROOT, "src/main/resources/data/medievalships")

FACES = ("north", "east", "south", "west", "up", "down")
# face -> (axe de la normale, signe) ; u et v suivent les règles de Blockbench (BbModel.FACE_AXES)
NORMAL = {"north": (2, -1), "south": (2, 1), "west": (0, -1), "east": (0, 1), "up": (1, 1), "down": (1, -1)}
SIDE = ("north", "east", "south", "west")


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


def base(w, h, col, rng, noise=7.0):
    a = np.empty((h, w, 3))
    a[:] = _c(col)
    a += rng.normal(0, noise, (h, w, 1))
    return a


def bevel(a, face, top=1.12, bottom=0.82, sides=0.92, width=1):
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


def paint_fur(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, c.get("noise", 7))
    for col, d, smin, smax in c.get("spots", []):
        a[blotches(w, h, rng, d, smin, smax)] = _c(col) + rng.normal(0, 5, 3)
    if face == "down":
        a *= 0.86
    return bevel(a, face, 1.08, 0.86, 0.95)


def paint_plain(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, c.get("noise", 6))
    for col, d, smin, smax in c.get("spots", []):
        a[blotches(w, h, rng, d, smin, smax)] = _c(col) + rng.normal(0, 4, 3)
    return bevel(a, face, c.get("top", 1.1), c.get("bottom", 0.84), 0.94)


def paint_metal(w, h, face, rng, c):
    """Plaque d'acier : bruit fin, rayures, bord sombre, haut éclairé, rivets aux coins des grandes faces."""
    a = base(w, h, c["base"], rng, c.get("noise", 5))
    # rayures horizontales douces
    for _ in range(max(1, (w * h) // 40)):
        y = int(rng.integers(0, h))
        x0 = int(rng.integers(0, w))
        L = int(rng.integers(2, max(3, w // 2 + 2)))
        a[y, x0:x0 + L] *= rng.choice([0.92, 1.07])
    for col, d, smin, smax in c.get("spots", []):
        a[blotches(w, h, rng, d, smin, smax)] = _c(col) + rng.normal(0, 4, 3)
    a = bevel(a, face, 1.16, 0.78, 0.9)
    if c.get("rivets", True) and w >= 6 and h >= 5:
        riv = _c(c.get("rivet", "c9c4b8"))
        for x, y in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            a[y, x] = riv
            if y + 1 < h and x + 1 < w:
                a[y + 1, x + 1] *= 0.7
        if w >= 14:
            for x in range(4, w - 3, 5):
                a[1, x] = riv
                a[h - 2, x] = riv
    return a


def paint_gold(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, 6)
    if face in SIDE and h >= 2:
        a[0] = _c(c.get("light", c["base"])) + rng.normal(0, 4, (w, 1))
        a[-1] *= 0.72
    elif face == "up":
        a *= 1.12
    else:
        a *= 0.8
    a[blotches(w, h, rng, 0.08, 1, 1)] *= 0.82
    return a


def paint_leather(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, c.get("noise", 6))
    a[blotches(w, h, rng, 0.12, 1, 2)] *= 0.88
    a[blotches(w, h, rng, 0.05, 1, 2)] *= 1.12
    a = bevel(a, face, 1.12, 0.8, 0.9)
    if c.get("stitch", True) and w >= 7 and h >= 7:
        st = _c(c.get("stitch_col", "c8a070"))
        for x in range(2, w - 2, 2):
            a[2, x] = st
            a[h - 3, x] = st
        for y in range(2, h - 2, 2):
            a[y, 2] = st
            a[y, w - 3] = st
    return a


def paint_wood(w, h, face, rng, c):
    """Planches : lignes horizontales (le long de u), veinage, clous."""
    a = base(w, h, c["base"], rng, 5)
    step = c.get("plank", 4)
    off = int(rng.integers(0, step))
    for y in range(h):
        if (y + off) % step == step - 1:
            a[y] *= 0.68
        else:
            a[y] *= 1.0 + 0.06 * math.sin((y + off) * 1.7)
    for _ in range(max(1, w * h // 18)):
        y, x = int(rng.integers(0, h)), int(rng.integers(0, w))
        a[y, x:x + int(rng.integers(1, 4))] *= 0.86
    return bevel(a, face, 1.1, 0.8, 0.9)


def paint_roll(w, h, face, rng, c):
    """Couverture roulée / ballot de toile : plis le long de la longueur."""
    a = base(w, h, c["base"], rng, 6)
    horiz = face in ("up", "down") or w >= h
    n = h if horiz else w
    for i in range(n):
        k = 1.0 + 0.09 * math.sin(i * 2.1 + rng.random())
        if horiz:
            a[i] *= k
        else:
            a[:, i] *= k
    a[blotches(w, h, rng, 0.06, 1, 2)] *= 0.86
    return bevel(a, face, 1.1, 0.82, 0.92)


def paint_glow(w, h, face, rng, c):
    """Lueur de chaudière : coeur jaune, bords orange, quelques braises."""
    a = np.empty((h, w, 3))
    hot, warm = _c(c.get("hot", "ffe27a")), _c(c.get("warm", "f28a1c"))
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    d = np.maximum(np.abs(xx - cx) / max(1.0, w / 2.0), np.abs(yy - cy) / max(1.0, h / 2.0))
    t = np.clip(d, 0, 1)[..., None]
    a[:] = hot * (1 - t) + warm * t
    a += rng.normal(0, 6, (h, w, 1))
    return a


def paint_eye(w, h, face, rng, c):
    a = base(w, h, c["base"], rng, 3)
    if c.get("highlight") and face in SIDE:
        hl = _c(c["highlight"])
        if w >= 2 and h >= 2:
            a[0, 0 if face in ("west", "north") else w - 1] = hl
            a[0, 1 if face in ("west", "north") else w - 2] = hl * 0.85
        else:
            a[0, 0] = hl
    return a


def paint_feather(w, h, face, rng, c):
    """Plumes : stries le long de la plume (u), extrémités plus claires."""
    a = base(w, h, c["base"], rng, 5)
    for y in range(0, h, 2):
        a[y] *= 0.94
    for col, d, smin, smax in c.get("spots", []):
        a[blotches(w, h, rng, d, smin, smax)] = _c(col) + rng.normal(0, 4, 3)
    return bevel(a, face, 1.1, 0.84, 0.94)


def paint_shell(w, h, face, rng, c):
    """Carapace moussue : vert olive, mousse jaune, ombres brunes en taches de 1 à 3 px."""
    a = base(w, h, c["base"], rng, 7)
    for col, d, smin, smax in c.get("spots", []):
        a[blotches(w, h, rng, d, smin, smax)] = _c(col) + rng.normal(0, 5, 3)
    return bevel(a, face, 1.12, 0.8, 0.92)


def paint_grille(w, h, face, rng, c):
    """Fond d'une grille (creux sombre)."""
    a = base(w, h, c["base"], rng, 3)
    return a


PAINTERS = {
    "fur": paint_fur, "plain": paint_plain, "metal": paint_metal, "gold": paint_gold, "leather": paint_leather,
    "wood": paint_wood, "roll": paint_roll, "glow": paint_glow, "eye": paint_eye, "feather": paint_feather,
    "shell": paint_shell, "grille": paint_grille,
}

# matériaux communs (chaque modèle peut en ajouter ou en remplacer)
COMMON = {
    "steel": ("metal", dict(base="8a8f96", spots=[("767b82", 0.10, 1, 3)])),
    "steel_dark": ("metal", dict(base="62666d", rivets=False)),
    "steel_plain": ("metal", dict(base="8a8f96", rivets=False)),
    "gold": ("gold", dict(base="d39a35", light="f2c55a")),
    "brass": ("gold", dict(base="c08a32", light="e2b04e")),
    "bronze": ("gold", dict(base="9a6430", light="c08440")),
    "copper": ("gold", dict(base="b0683a", light="d88a56")),
    "iron": ("plain", dict(base="4a4a4f", noise=4)),
    "rivet": ("plain", dict(base="cdc6b4", noise=3, top=1.0, bottom=1.0)),
    "leather": ("leather", dict(base="7a4a2a")),
    "leather_dark": ("leather", dict(base="56331e", stitch_col="a07850")),
    "leather_red": ("leather", dict(base="8a3f26", stitch_col="c89060")),
    "leather_plain": ("leather", dict(base="7a4a2a", stitch=False)),
    "strap": ("leather", dict(base="5c3820", stitch=False)),
    "wood": ("wood", dict(base="8a5a32")),
    "wood_dark": ("wood", dict(base="5e3c22")),
    "roll_red": ("roll", dict(base="8e4a2c")),
    "roll_brown": ("roll", dict(base="7a5434")),
    "roll_tan": ("roll", dict(base="b08a58")),
    "canvas": ("roll", dict(base="b8a07a")),
    "glow": ("glow", dict()),
    "glow_eye": ("glow", dict(hot="ffd860", warm="ff8a10")),
    "recess": ("grille", dict(base="2a1e16")),
    "eye_dark": ("eye", dict(base="1c1a1a", highlight="f4f0e6")),
    "glass": ("eye", dict(base="2a2622", highlight="e8e4d8")),
    "ivory": ("plain", dict(base="e2d2ac", spots=[("c8b48a", 0.12, 1, 2)], noise=5)),
    "claw": ("plain", dict(base="8c8a86", noise=4)),
    "claw_light": ("plain", dict(base="d8ccb0", noise=4)),
}


class Model:
    """Un modèle d'animal : os imbriqués (pivot = articulation), cubes absolus au repos, faces peintes une à une."""

    def __init__(self, mid, materials, tex_size=512):
        self.id = mid
        self.mats = dict(COMMON)
        self.mats.update(materials)
        self.tex_size = tex_size
        self.groups = {}
        self.roots = []
        self.cubes = []
        self._n = 0
        self.off = np.zeros(3)

    # ------------------------------------------------------------------ os et cubes

    def offset(self, d):
        """Contexte : décale les cubes et pivots écrits dedans de d (px), pour déplacer une partie entière."""
        model = self

        class _Ctx:
            def __enter__(self):
                self.prev = model.off.copy()
                model.off = model.off + np.asarray(d, float)

            def __exit__(self, *a):
                model.off = self.prev

        return _Ctx()

    def uid(self, *k):
        self._n += 1
        return str(_uuid.uuid5(_uuid.NAMESPACE_URL, "medievalships/montures/%s/%d/%s" % (self.id, self._n, "/".join(map(str, k)))))

    def bone(self, name, pivot, parent=None):
        if name in self.groups:
            raise ValueError("os en double : " + name)
        pivot = np.asarray(pivot, float) + self.off
        g = dict(name=name, origin=[round(float(x), 4) for x in pivot], children=[], uuid=self.uid("g", name), parent=parent)
        self.groups[name] = g
        if parent is None:
            self.roots.append(g)
        else:
            self.groups[parent]["children"].append(g)
        return name

    def box(self, bone, name, frm, to, mat, rot=None, origin=None, skip=(), dens=1.0):
        """Cube de frm à to (px). mat : matériau de toutes les faces, ou dict face/side/top/bottom/all -> matériau ;
        skip : faces non dessinées (cachées par construction). rot : rotation (degrés, Rz.Ry.Rx) autour de origin."""
        frm, to = np.asarray(frm, float) + self.off, np.asarray(to, float) + self.off
        frm, to = np.minimum(frm, to), np.maximum(frm, to)
        if origin is not None:
            origin = np.asarray(origin, float) + self.off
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
                 else [float(x) for x in rot], origin=(frm + to) / 2 if origin is None else np.asarray(origin, float), dens=dens)
        self.cubes.append(c)
        return c

    def cbox(self, bone, name, center, size, mat, **kw):
        center, size = np.asarray(center, float), np.asarray(size, float)
        return self.box(bone, name, center - size / 2, center + size / 2, mat, **kw)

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

    def horn(self, bone, name, base_c, direction, length, r0, r1, mat="ivory", segs=4, curve=(0, 0, 0)):
        """Corne ou croc conique : segments de section décroissante le long de direction (courbée par curve)."""
        p = np.asarray(base_c, float)
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        curve = np.asarray(curve, float)
        step = length / segs
        for i in range(segs):
            t = (i + 0.5) / segs
            r = r0 + (r1 - r0) * t
            dd = d + curve * t
            dd /= np.linalg.norm(dd)
            c = p + dd * step / 2
            # orientation : axe local Y le long de dd
            rot = dir_to_rot(dd)
            self.cbox(bone, "%s_%d" % (name, i), c, (2 * r, step * 1.12, 2 * r), mat, rot=rot, origin=c)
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

    def build(self):
        self.removed = self._hidden()
        S = self.tex_size
        # faces visibles -> taille en texels
        items = []
        shared = {}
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
                    key = (m, tw, th, f in SIDE)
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
                img[py:py + it["th"], px:px + it["tw"], :3] = a
                img[py:py + it["th"], px:px + it["tw"], 3] = 255
                painted.add((px, py))
            c.setdefault("uv", {})[it["f"]] = [px, py, px + it["tw"], py + it["th"]]
        self.image = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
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
        print("%s : %d cubes, %d os, %d faces cachées retirées, atlas %d/%d lignes" % (
            self.id, n, len(self.groups), self.removed, self.atlas_used, self.tex_size))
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


def save_fiche(mid, fiche):
    p = os.path.join(DATA, "montures/%s.json" % mid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p
