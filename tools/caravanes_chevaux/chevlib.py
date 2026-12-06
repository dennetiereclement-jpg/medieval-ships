"""Outils communs des chevaux de caravane (1.42.0) : écriture des .bbmodel (repère brut du cheval, voir rig.py et
docs/CARAVANES_CHEVAUX.md), atlas de textures peintes (pixel-art procédural) et pièces paramétriques (plaques, sangles,
bossettes, franges, pointes...).

Aucune donnée du cheval externe ici : seulement nos formes, nos couleurs et nos motifs.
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
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")


def v3(*a):
    if len(a) == 1:
        return np.array(a[0], float)
    return np.array(a, float)


def norm(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def euler_zyx(R):
    """(rx, ry, rz) en degrés tels que R = Rz.Ry.Rx (convention Blockbench)."""
    sy = -R[2, 0]
    sy = max(-1.0, min(1.0, sy))
    ry = math.asin(sy)
    if abs(sy) < 0.99999:
        rx = math.atan2(R[2, 1], R[2, 2])
        rz = math.atan2(R[1, 0], R[0, 0])
    else:
        rx = math.atan2(-R[1, 2], R[1, 1])
        rz = 0.0
    return [round(math.degrees(rx), 4), round(math.degrees(ry), 4), round(math.degrees(rz), 4)]


def rot_bb(r):
    rx, ry, rz = (math.radians(x) for x in r)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def rz_axes(deg):
    """Repère (colonnes u, v, n) tourné de deg autour de Z (convention directe, repère brut)."""
    return rot_bb([0, 0, deg])


# ====================================================================== atlas


def _rng(*keys):
    h = hashlib.sha1("/".join(str(k) for k in keys).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)], float)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


class Atlas:
    """Une texture RGBA peinte par régions. Chaque région = (x, y, w, h, densité texels/pixel, mode)."""

    def __init__(self, w, h, density=2):
        self.w, self.h = w, h
        self.img = np.zeros((h, w, 4), float)
        self.regions = {}
        self.density = density
        self._cx, self._cy, self._rowh = 0, 0, 0

    def alloc(self, name, w, h, mode="tile", density=None):
        """Range une région w x h (texels) dans l'atlas (rangées) ; mode "tile" (portion selon la taille de la face)
        ou "full" (la face entière reçoit toute la région)."""
        if self._cx + w > self.w:
            self._cx = 0
            self._cy += self._rowh
            self._rowh = 0
        if self._cy + h > self.h:
            raise ValueError("atlas plein : %s" % name)
        self.regions[name] = (self._cx, self._cy, w, h, density or self.density, mode)
        x, y = self._cx, self._cy
        self._cx += w
        self._rowh = max(self._rowh, h)
        return x, y

    def paint(self, name, arr):
        x, y, w, h = self.regions[name][:4]
        a = np.asarray(arr, float)
        if a.shape[2] == 3:
            a = np.concatenate([a, np.full(a.shape[:2] + (1,), 255.0)], axis=2)
        self.img[y:y + h, x:x + w] = a[:h, :w]

    def region_uv(self, name, fw, fh, key):
        """UV (u1, v1, u2, v2) d'une face de fw x fh pixels sur la région name."""
        x, y, w, h, d, mode = self.regions[name]
        if mode == "full":
            return (x, y, x + w, y + h)
        tw, th = min(w, max(1.0, fw * d)), min(h, max(1.0, fh * d))
        r = _rng("uv", name, key)
        ox = x + (int(r.integers(0, int(w - tw) + 1)) if w - tw >= 1 else 0)
        oy = y + (int(r.integers(0, int(h - th) + 1)) if h - th >= 1 else 0)
        return (ox, oy, ox + tw, oy + th)

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8), "RGBA").save(path)

    def png_bytes(self):
        b = io.BytesIO()
        Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8), "RGBA").save(b, "PNG")
        return b.getvalue()


# ---------------------------------------------------------------- peintres (renvoient un tableau h x w x 4)


def _base(w, h, col, rng, noise=10.0):
    a = np.zeros((h, w, 4))
    a[..., :3] = col
    a[..., :3] += rng.normal(0, noise, (h, w, 1))
    a[..., 3] = 255
    return a


def stamp(a, mask, x0, y0, col, outline=None):
    """Pose un motif (liste de chaînes, '#' = couleur, '+' = clair, '-' = sombre) en (x0, y0)."""
    h, w = a.shape[:2]
    col = np.asarray(col, float)
    for j, row in enumerate(mask):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            if ch == " " or ch == "." or not (0 <= x < w and 0 <= y < h):
                continue
            if ch == "#":
                c = col
            elif ch == "+":
                c = mix(col, [255, 250, 220], 0.45)
            elif ch == "-":
                c = col * 0.6
            elif ch == "o" and outline is not None:
                c = np.asarray(outline, float)
            else:
                continue
            a[y, x, :3] = c
            a[y, x, 3] = 255
    if outline is not None:
        for j, row in enumerate(mask):
            for i, ch in enumerate(row):
                if ch in "#+-":
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ii, jj = i + dx, j + dy
                        inside = 0 <= jj < len(mask) and 0 <= ii < len(mask[jj]) and mask[jj][ii] in "#+-"
                        x, y = x0 + ii, y0 + jj
                        if not inside and 0 <= x < w and 0 <= y < h:
                            a[y, x, :3] = mix(a[y, x, :3], outline, 0.7)
    return a


def scale_mask(mask, k):
    out = []
    for row in mask:
        r = "".join(ch * k for ch in row)
        out.extend([r] * k)
    return out


def cloth(w, h, col, key, motif=None, motif_col=None, step=(12, 12), shade=True, weave=True):
    r = _rng("cloth", key)
    a = _base(w, h, col, r, 7)
    if weave:
        yy, xx = np.mgrid[0:h, 0:w]
        a[..., :3] *= (1 + 0.05 * (((xx + yy) % 2) - 0.5))[..., None]
    if shade:
        a[..., :3] *= np.linspace(1.08, 0.86, h)[:, None, None]
    for _ in range(w * h // 60):            # usure : taches et fils
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        a[y, x, :3] *= r.uniform(0.82, 1.1)
    if motif:
        sx, sy = step
        mh, mw = len(motif), max(len(m) for m in motif)
        for j, y in enumerate(range(2, h - mh + 1, sy)):
            for x in range(2 + (sx // 2 if j % 2 else 0), w - mw + 1, sx):
                stamp(a, motif, x, y, motif_col, outline=np.asarray(col) * 0.55)
    return a


def braid(w, h, col, key, dark=None):
    """Galon tressé (or, cuivre...)."""
    r = _rng("braid", key)
    col = np.asarray(col, float)
    dark = col * 0.55 if dark is None else np.asarray(dark, float)
    a = _base(w, h, col, r, 6)
    yy, xx = np.mgrid[0:h, 0:w]
    pat = ((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0)
    a[pat, :3] = mix(col, [255, 248, 210], 0.35)
    a[(xx + 2 * yy) % 6 == 3, :3] = dark
    a[0, :, :3] = dark
    a[-1, :, :3] = dark
    a[1, :, :3] = mix(col, [255, 250, 225], 0.5)
    return a


def leather(w, h, col, key, stitch=None):
    r = _rng("leather", key)
    col = np.asarray(col, float)
    a = _base(w, h, col, r, 6)
    a[..., :3] *= np.linspace(1.12, 0.85, h)[:, None, None]
    stitch = mix(col, [230, 210, 170], 0.55) if stitch is None else np.asarray(stitch, float)
    for x in range(1, w, 3):
        if h > 4:
            a[1, x, :3] = stitch
            a[h - 2, x, :3] = stitch
    for _ in range(w * h // 25):
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        a[y, x, :3] *= r.uniform(0.75, 1.15)
    return a


def metal(w, h, col, key, rivet=None, rivet_step=8, edge=True, scratches=True):
    r = _rng("metal", key)
    col = np.asarray(col, float)
    a = _base(w, h, col, r, 5)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., :3] *= (1.12 - 0.25 * (yy / max(1, h - 1)) - 0.06 * (xx / max(1, w - 1)))[..., None]
    if edge:
        a[0, :, :3] = mix(col, [255, 255, 255], 0.35)
        a[:, 0, :3] = mix(col, [255, 255, 255], 0.25)
        a[-1, :, :3] = col * 0.5
        a[:, -1, :3] = col * 0.6
    if scratches:
        for _ in range(max(1, w * h // 120)):
            x, y = int(r.integers(1, w - 3)), int(r.integers(1, h - 2))
            for k in range(int(r.integers(2, 5))):
                if x + k < w:
                    a[y, x + k, :3] = mix(a[y, x + k, :3], [255, 255, 255], 0.25)
    if rivet is not None:
        rv = np.asarray(rivet, float)
        for x in range(3, w - 2, rivet_step):
            for y in (2, h - 3):
                if 0 <= y < h:
                    a[y, x, :3] = mix(rv, [255, 255, 240], 0.5)
                    a[y + 1, x, :3] = rv * 0.6
    return a


def gold(w, h, col, key):
    r = _rng("gold", key)
    col = np.asarray(col, float)
    a = _base(w, h, col, r, 8)
    yy, xx = np.mgrid[0:h, 0:w]
    hl = np.clip(1.25 - ((xx - w * 0.35) ** 2 + (yy - h * 0.3) ** 2) / (0.5 * (w * w + h * h)), 0.75, 1.25)
    a[..., :3] *= hl[..., None]
    a[0, :, :3] = mix(col, [255, 252, 225], 0.55)
    a[-1, :, :3] = col * 0.5
    a[:, -1, :3] = col * 0.6
    return a


def flat(w, h, col, key, noise=4.0):
    return _base(w, h, np.asarray(col, float), _rng("flat", key), noise)


def glow(w, h, col, key):
    r = _rng("glow", key)
    col = np.asarray(col, float)
    a = _base(w, h, col, r, 6)
    yy, xx = np.mgrid[0:h, 0:w]
    c = 1.0 - np.hypot((xx - (w - 1) / 2) / max(1, w / 2), (yy - (h - 1) / 2) / max(1, h / 2)) * 0.35
    a[..., :3] = mix(a[..., :3] * c[..., None], [255, 255, 255], 0.25 * np.clip(c, 0, 1)[..., None] ** 4)
    return a


def fringe(w, h, col, trim, key, period=6):
    """Bord festonné (dents arrondies) à canal alpha : le haut est plein, le bas découpé."""
    r = _rng("fringe", key)
    col, trim = np.asarray(col, float), np.asarray(trim, float)
    a = _base(w, h, col, r, 6)
    a[..., :3] *= np.linspace(1.0, 0.8, h)[:, None, None]
    for x in range(w):
        ph = (x % period) / (period - 1) if period > 1 else 0
        depth = int(round((h - 1) * (0.55 + 0.45 * math.sin(math.pi * ph))))
        a[depth + 1:, x, 3] = 0
        if depth >= 0:
            a[max(0, depth - 1):depth + 1, x, :3] = trim
    a[0:2, :, :3] = trim
    a[1, :, :3] = mix(trim, [255, 250, 220], 0.4)
    return a


def scales(w, h, col, key, edge=None):
    r = _rng("scales", key)
    col = np.asarray(col, float)
    edge = col * 0.5 if edge is None else np.asarray(edge, float)
    a = _base(w, h, col, r, 6)
    for j, y in enumerate(range(0, h, 3)):
        for x in range(-2 + (2 if j % 2 else 0), w, 4):
            for dx in range(4):
                xx = x + dx
                if 0 <= xx < w:
                    yy2 = y + (2 if dx in (0, 3) else 3)
                    if yy2 < h:
                        a[yy2, xx, :3] = edge
                    if y < h and dx in (1, 2):
                        a[y, xx, :3] = mix(col, [255, 230, 200], 0.3)
    return a


def bone_tex(w, h, key):
    r = _rng("bone", key)
    col = hexc("e8dcc0")
    a = _base(w, h, col, r, 8)
    a[..., :3] *= np.linspace(1.05, 0.82, h)[:, None, None]
    for _ in range(max(2, w * h // 90)):
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        for k in range(int(r.integers(2, 6))):
            xx, yy = x + k, y + int(r.integers(-1, 2))
            if 0 <= xx < w and 0 <= yy < h:
                a[yy, xx, :3] = hexc("8a7a5c")
    return a


def leaves(w, h, key, base="4f7a2a", light="7fae3e", flowers=("b06ad8", "e88ab8")):
    r = _rng("leaves", key)
    a = np.zeros((h, w, 4))
    b, l = hexc(base), hexc(light)
    for _ in range(w * h // 5):
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        c = mix(b, l, r.uniform(0, 1)) * r.uniform(0.85, 1.1)
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            if x + dx < w and y + dy < h:
                a[y + dy, x + dx, :3] = c
                a[y + dy, x + dx, 3] = 255
    for _ in range(max(1, w * h // 70)):
        x, y = int(r.integers(1, w - 1)), int(r.integers(1, h - 1))
        c = hexc(flowers[int(r.integers(0, len(flowers)))])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            a[y + dy, x + dx, :3] = c if (dx or dy) else hexc("f4e070")
            a[y + dy, x + dx, 3] = 255
    return a


def lens(w, h, key, col="bfe8f0", rim="b88a3c"):
    r = _rng("lens", key)
    a = _base(w, h, hexc(col), r, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., :3] = mix(a[..., :3], [255, 255, 255], np.clip(0.6 - np.hypot(xx - w * 0.3, yy - h * 0.3) / (0.5 * w), 0, 0.6)[..., None])
    a[0, :, :3] = a[-1, :, :3] = hexc(rim)
    a[:, 0, :3] = a[:, -1, :3] = hexc(rim)
    return a


def runes(w, h, col, key, density=0.5):
    """Glyphes runiques (canal alpha) dessinés au trait, lumineux."""
    r = _rng("runes", key)
    a = np.zeros((h, w, 4))
    col = np.asarray(col, float)
    glyphs = [
        ["#.#", "###", "#.#", "..#"], ["##.", ".#.", ".##", "#.."], ["#..", "##.", "#.#", "#.."],
        [".#.", "#.#", ".#.", "#.#"], ["###", "#..", "##.", "..#"], ["#.#", ".#.", "#.#", ".#."],
        [".##", "#..", "#.#", ".#."], ["#..", "#.#", "###", "..#"],
    ]
    x = 1
    while x < w - 3:
        y = 1 + int(r.integers(0, max(1, h - 5)))
        g = glyphs[int(r.integers(0, len(glyphs)))]
        if r.uniform() < density + 0.5:
            stamp(a, g, x, y, col)
        x += 4 + int(r.integers(0, 2))
    a[a[..., 3] > 0, :3] = mix(a[a[..., 3] > 0, :3], [255, 255, 255], 0.2)
    return a


def emblem(w, h, symbol, bg, ring, sym_col, key, round_=True):
    """Médaillon : fond, anneau, symbole (masque) centré."""
    r = _rng("emblem", key)
    bg, ring, sym_col = (np.asarray(x, float) for x in (bg, ring, sym_col))
    a = _base(w, h, bg, r, 5)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    d = np.hypot(xx - cx, yy - cy) if round_ else np.maximum(abs(xx - cx), abs(yy - cy))
    R = min(w, h) / 2
    a[(d > R - 2.6) & (d <= R - 0.4), :3] = ring
    a[(d > R - 1.6) & (d <= R - 1.0), :3] = mix(ring, [255, 250, 225], 0.45)
    if round_:
        a[d > R - 0.4, 3] = 0
    if symbol:
        mh, mw = len(symbol), max(len(s) for s in symbol)
        stamp(a, symbol, int(round(cx - mw / 2 + 0.5)), int(round(cy - mh / 2 + 0.5)), sym_col, outline=bg * 0.5)
    return a


def panel(w, h, cl, trim, symbol, sym_col, key, motif=None, motif_col=None, border=3):
    """Panneau de caparaçon : drap + galon intérieur + symbole central."""
    a = cloth(w, h, cl, key, motif, motif_col, step=(14, 12))
    trim = np.asarray(trim, float)
    b = border
    a[b:b + 2, b:w - b, :3] = trim
    a[h - b - 2:h - b, b:w - b, :3] = trim
    a[b:h - b, b:b + 2, :3] = trim
    a[b:h - b, w - b - 2:w - b, :3] = trim
    a[b, b:w - b, :3] = mix(trim, [255, 250, 225], 0.4)
    if symbol:
        mh, mw = len(symbol), max(len(s) for s in symbol)
        ccx, ccy = w // 2 - mw // 2, h // 2 - mh // 2
        a[ccy - 1:ccy + mh + 1, ccx - 1:ccx + mw + 1, :3] = np.asarray(cl, float) * 0.9
        stamp(a, symbol, ccx, ccy, sym_col, outline=np.asarray(cl, float) * 0.45)
    return a


# ====================================================================== .bbmodel


class Model:
    """Un .bbmodel du repère brut : groupes de premier niveau = os du cheval (nom exact), éléments absolus."""

    def __init__(self, name, atlas, texture_name, texture_rel):
        self.name = name
        self.atlas = atlas
        self.texture_name = texture_name
        self.texture_rel = texture_rel
        self.groups = {}             # nom -> dict(origin, children[list], rotation, sub-groups)
        self.order = []
        self.elements = []
        self.animations = []
        self._n = 0
        # os tournés au repos : matrice 4x4 (repère brut) de leur chaîne de repos. Les formes sont dessinées dans la pose
        # de repos (monde) puis ramenées dans le repère non tourné de l'os, comme les cubes du geo.
        self.rest = {}

    def uid(self, *k):
        self._n += 1
        return str(_uuid.uuid5(_uuid.NAMESPACE_URL, "medievalships/%s/%d/%s" % (self.name, self._n, "/".join(map(str, k)))))

    def group(self, bone, origin=(0, 0, 0), parent=None, rotation=(0, 0, 0)):
        if bone not in self.groups:
            g = dict(name=bone, origin=[round(float(x), 4) for x in origin], rotation=[float(x) for x in rotation],
                     children=[], uuid=self.uid("g", bone), parent=parent)
            self.groups[bone] = g
            if parent is None:
                self.order.append(bone)
            else:
                self.groups[parent]["children"].append(g)
        return self.groups[bone]

    def cube(self, bone, name, frm, to, mats, rotation=(0, 0, 0), origin=None, inflate=0.0, full=None):
        """Cube donné dans la pose de repos (monde, repère brut). mats : région pour toutes les faces, ou dict face ->
        région / None (face non dessinée)."""
        frm, to = np.minimum(frm, to), np.maximum(frm, to)
        if bone in self.rest:
            R = rot_bb(rotation)
            o = (frm + to) / 2 if origin is None else np.asarray(origin, float)
            c = R @ ((frm + to) / 2 - o) + o
            M = self.rest[bone]
            Mi = np.linalg.inv(M)
            c_u = Mi[:3, :3] @ c + Mi[:3, 3]
            R_u = Mi[:3, :3] @ R
            rot = euler_zyx(R_u)
            size = to - frm
            return self._raw_cube(bone, name, c_u - size / 2, c_u + size / 2, mats, rot, c_u, inflate)
        return self._raw_cube(bone, name, frm, to, mats, rotation, origin, inflate)

    def _raw_cube(self, bone, name, frm, to, mats, rotation=(0, 0, 0), origin=None, inflate=0.0):
        frm, to = np.minimum(frm, to), np.maximum(frm, to)
        size = to - frm
        if origin is None:
            origin = (frm + to) / 2
        if isinstance(mats, str) or mats is None:
            mats = {f: mats for f in ("north", "south", "east", "west", "up", "down")}
        else:
            base = mats.get("all")
            mats = {f: mats.get(f, base) for f in ("north", "south", "east", "west", "up", "down")}
        dims = {"north": (size[0], size[1]), "south": (size[0], size[1]), "east": (size[2], size[1]),
                "west": (size[2], size[1]), "up": (size[0], size[2]), "down": (size[0], size[2])}
        faces = {}
        for f in ("north", "east", "south", "west", "up", "down"):
            m = mats[f]
            if m is None:
                faces[f] = {"uv": [0, 0, 0, 0], "texture": None}
                continue
            fw, fh = dims[f]
            uv = self.atlas.region_uv(m, fw, fh, "%s/%s/%s" % (self.name, name, f))
            faces[f] = {"uv": [round(float(x), 4) for x in uv], "texture": 0}
        el = {
            "name": name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
            "allow_mirror_modeling": True,
            "from": [round(float(x), 4) for x in frm], "to": [round(float(x), 4) for x in to],
            "autouv": 0, "color": len(self.elements) % 8,
            "origin": [round(float(x), 4) for x in origin],
            "faces": faces, "type": "cube", "uuid": self.uid("e", name),
        }
        if any(abs(float(x)) > 1e-6 for x in rotation):
            el["rotation"] = [round(float(x), 4) for x in rotation]
        if inflate:
            el["inflate"] = inflate
        self.elements.append(el)
        self.groups[bone]["children"].append(el["uuid"])
        return el

    def oriented(self, bone, name, center, axes, size, mats):
        """Cube de taille size (le long des colonnes de axes) centré en center, axes = matrice de rotation directe."""
        center, size = np.asarray(center, float), np.asarray(size, float)
        R = np.asarray(axes, float)
        rot = euler_zyx(R)
        R2 = rot_bb(rot)
        if np.abs(R2 - R).max() > 1e-3:
            raise ValueError("axes non orthonormés pour %s" % name)
        return self.cube(bone, name, center - size / 2, center + size / 2, mats, rotation=rot, origin=center)


    def count(self):
        return len(self.elements)

    def to_json(self, embed=True):
        def out_group(g):
            return {"name": g["name"], "origin": g["origin"], "rotation": g["rotation"], "color": 0, "uuid": g["uuid"],
                    "export": True, "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True,
                    "autouv": 0, "children": [out_group(c) if isinstance(c, dict) else c for c in g["children"]]}

        tex = {
            "path": "", "name": self.texture_name, "folder": "entity", "namespace": "medievalships", "id": "0",
            "group": "", "width": self.atlas.w, "height": self.atlas.h, "uv_width": self.atlas.w,
            "uv_height": self.atlas.h, "particle": False, "use_as_default": True, "layers_enabled": False,
            "sync_to_project": "", "render_mode": "default", "render_sides": "auto", "frame_time": 1,
            "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False, "visible": True,
            "internal": True, "saved": True, "uuid": self.uid("tex"), "relative_path": self.texture_rel,
            "source": "data:image/png;base64," + base64.b64encode(self.atlas.png_bytes()).decode() if embed else "",
        }
        return {
            "meta": {"format_version": "4.10", "model_format": "free", "box_uv": False},
            "name": self.name, "model_identifier": self.name, "visible_box": [4, 3, 0],
            "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [],
            "unhandled_root_fields": {}, "resolution": {"width": self.atlas.w, "height": self.atlas.h},
            "elements": self.elements, "outliner": [out_group(self.groups[n]) for n in self.order],
            "textures": [tex], "animations": self.animations,
        }

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.to_json(), f, separators=(",", ":"))

    def add_animation(self, name, length, tracks, loop=True):
        """tracks : os -> {"rotation"|"position": [(t, (x, y, z)), ...]} (interpolation catmullrom)."""
        animators = {}
        for bone, chans in tracks.items():
            g = self.groups[bone]
            kfs = []
            for ch, keys in chans.items():
                for t, val in keys:
                    kfs.append({"channel": ch, "data_points": [{"x": "%g" % round(val[0], 4), "y": "%g" % round(val[1], 4),
                                                                 "z": "%g" % round(val[2], 4)}],
                                "uuid": self.uid("k", name, bone, ch, t), "time": round(float(t), 4), "color": -1,
                                "interpolation": "catmullrom"})
            animators[g["uuid"]] = {"name": bone, "type": "bone", "keyframes": kfs}
        self.animations.append({
            "uuid": self.uid("a", name), "name": name, "loop": "loop" if loop else "once", "override": False,
            "length": round(float(length), 4), "snapping": 24, "selected": False, "saved": True, "path": "",
            "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators,
        })


def rest_matrix(chain):
    """Matrice de repos (repère brut, sémantique Blockbench) d'une chaîne [(pivot, rotation), ...] du parent à l'os."""
    M = np.eye(4)
    for piv, r in chain:
        piv = np.asarray(piv, float)
        T1, T2, Rm = np.eye(4), np.eye(4), np.eye(4)
        T1[:3, 3] = piv
        T2[:3, 3] = -piv
        Rm[:3, :3] = rot_bb(r)
        M = M @ T1 @ Rm @ T2
    return M


# ---------------------------------------------------------------- parures 1.42.0 (caparaçon plein, collier, chanfrein)


def _tones(f, k=0.07):
    """Quantifie un relief en 3 tons (pixel-art) : -1, 0, +1."""
    return np.clip(np.round(f / k), -1, 1)


def _sat(col, k):
    """Sature une couleur (k > 1 : plus vive) autour de sa luminance."""
    col = np.asarray(col, float)
    lum = col.mean(axis=-1, keepdims=True) if col.ndim > 1 else col.mean()
    return np.clip(lum + (col - lum) * k, 0, 255)


def gold_band(a, y0, y1, x0, x1, trim):
    """Galon d'or brodé : liseré sombre, reflet spéculaire, tresse en chevrons, clous ; sur les lignes y0..y1."""
    trim = np.asarray(trim, float)
    hi, lo, mid = mix(trim, [255, 252, 225], 0.55), trim * 0.42, trim
    h = y1 - y0
    if h <= 0:
        return a
    for y in range(y0, y1):
        a[y, x0:x1, :3] = mid
    a[y0, x0:x1, :3] = lo
    a[y1 - 1, x0:x1, :3] = lo
    if h >= 3:
        a[y0 + 1, x0:x1, :3] = hi
    if h >= 5:
        for x in range(x0, x1):
            for y in range(y0 + 2, y1 - 1):
                t = (x + (y - y0)) % 4
                if t == 0:
                    a[y, x, :3] = mix(mid, hi, 0.5)
                elif t == 2:
                    a[y, x, :3] = trim * 0.7
        a[y1 - 2, x0:x1, :3] = trim * 0.78
    if h >= 7:
        yc = (y0 + y1) // 2
        for x in range(x0 + 2, x1 - 1, 5):
            a[yc, x, :3] = [255, 250, 232]
            a[yc + 1, x, :3] = trim * 0.5
            a[yc, x + 1, :3] = trim * 0.6
    return a


def gold_vband(a, x0, x1, y0, y1, trim):
    """Galon d'or vertical (bords du drap)."""
    t = np.transpose(a, (1, 0, 2)).copy()
    gold_band(t, x0, x1, y0, y1, trim)
    a[:] = np.transpose(t, (1, 0, 2))
    return a


def embroider(a, mask, x0, y0, col, bg):
    """Motif brodé : fil d'or ombré (reflet en haut à gauche, ombre en bas à droite) cerné de sombre."""
    col, bg = np.asarray(col, float), np.asarray(bg, float)
    h, w = a.shape[:2]
    pts = {(i, j) for j, row in enumerate(mask) for i, ch in enumerate(row) if ch in "#+-"}
    for (i, j) in pts:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            q = (i + dx, j + dy)
            x, y = x0 + q[0], y0 + q[1]
            if q not in pts and 0 <= x < w and 0 <= y < h:
                a[y, x, :3] = mix(a[y, x, :3], bg * 0.45, 0.75)
    for (i, j) in pts:
        x, y = x0 + i, y0 + j
        if not (0 <= x < w and 0 <= y < h):
            continue
        c = col
        if (i - 1, j) not in pts or (i, j - 1) not in pts:
            c = mix(col, [255, 250, 225], 0.42)
        if (i + 1, j) not in pts and (i, j + 1) not in pts:
            c = col * 0.7
        a[y, x, :3] = c
    return a


def drape(w, h, col, trim, key, motif=None, motif_col=None, emblem=None, emblem_bg=None, step=(12, 11),
          border=(4, 1, 3, 3), medal=None, folds=9.0, dark=None):
    """Grand drap de caparaçon : tissu saturé, plis verticaux en 3 tons (reflet sur l'arête, ombre dans le creux, plis
    plus marqués vers le bas), ombre sous le bord haut, motifs brodés répétés, large galon d'or en bas (border = bas,
    haut, gauche, droite en texels) et grand médaillon (medal = (cx, cy, rayon) en texels)."""
    r = _rng("drape", key)
    col, trim = _sat(col, 1.18), np.asarray(trim, float)
    dark = col * 0.55 if dark is None else np.asarray(dark, float)
    a = _base(w, h, col, r, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., :3] *= (1 + 0.035 * (((xx + yy) % 2) - 0.5))[..., None]          # trame
    ph = r.uniform(0, 6.28)
    f = 0.09 * np.sin(2 * math.pi * xx / (folds * 2.3) + ph) + 0.035 * np.sin(2 * math.pi * xx / (folds * 0.95) + 2 * ph)
    f = f * (0.35 + 0.85 * yy / max(1, h - 1))
    t = _tones(f, 0.045)
    a[..., :3] *= (1 + 0.13 * t)[..., None]
    # arête du pli : un texel clair là où le relief passe au ton haut
    ridge = (t > 0) & (np.roll(t, 1, axis=1) <= 0)
    a[ridge, :3] = mix(a[ridge, :3], [255, 255, 240], 0.18)
    a[..., :3] *= np.linspace(1.07, 0.74, h)[:, None, None]
    deep = (t < 0) & (yy > h * 0.5)
    a[deep, :3] = mix(a[deep, :3], dark, 0.4)
    bb, bt, bl, br = border
    mx0, mx1, my0, my1 = bl + 2, w - br - 2, bt + 3, h - bb - 3
    if bt:
        a[bt:bt + 2, :, :3] *= 0.72                                          # ombre sous le bord haut
    if motif:
        sx, sy = step
        mh, mw = len(motif), max(len(m) for m in motif)
        for j, y in enumerate(range(my0, my1 - mh + 1, sy)):
            for x in range(mx0 + (sx // 2 if j % 2 else 0), mx1 - mw + 1, sx):
                if medal is not None:
                    cx, cy, R = medal
                    if (x + mw / 2 - cx) ** 2 + (y + mh / 2 - cy) ** 2 < (R + 3 + max(mw, mh) / 2) ** 2:
                        continue
                embroider(a, motif, x, y, motif_col if motif_col is not None else trim, col)
    if bb:
        gold_band(a, h - bb, h, 0, w, trim)
        a[h - bb - 2, bl:w - br, :3] = trim * 0.85                              # filet d'or au-dessus du galon
        a[h - bb - 1, bl:w - br, :3] *= 0.7
    if bt:
        gold_band(a, 0, bt, 0, w, trim)
    if bl:
        gold_vband(a, 0, bl, 0, h - bb if bb else h, trim)
    if br:
        gold_vband(a, w - br, w, 0, h - bb if bb else h, trim)
    if medal is not None:
        cx, cy, R = medal
        d = np.hypot(xx - cx, yy - cy)
        bg = col * 0.8 if emblem_bg is None else np.asarray(emblem_bg, float)
        a[d <= R, :3] = bg
        a[(d > R - 2.2) & (d <= R), :3] = trim
        a[(d > R - 1.4) & (d <= R - 0.8), :3] = mix(trim, [255, 250, 225], 0.45)
        a[(d > R) & (d <= R + 0.9), :3] = trim * 0.45
        if emblem:
            mh, mw = len(emblem), max(len(s) for s in emblem)
            embroider(a, emblem, int(round(cx - mw / 2)), int(round(cy - mh / 2)), trim, bg)
    return a


def dags(w, h, col, trim, key, period=6, shape="round", dark=None):
    """Lambrequins : bande festonnée à canal alpha. Galon d'or en haut, puis languettes (rondes, pointues, feuilles
    ou carrées) ombrées sur les côtés, cernées d'un liseré d'or à reflet et d'un trait sombre."""
    r = _rng("dags", key)
    col, trim = _sat(col, 1.18), np.asarray(trim, float)
    dark = col * 0.55 if dark is None else np.asarray(dark, float)
    a = _base(w, h, col, r, 4)
    a[..., :3] *= np.linspace(1.0, 0.78, h)[:, None, None]
    top = max(2, h // 4)
    span = h - top
    depth = np.zeros(w, int)
    for x in range(w):
        p = (x % period + 0.5) / period
        if shape == "point":
            d = 1 - abs(p - 0.5) * 2
        elif shape == "leaf":
            d = math.sin(math.pi * p) ** 0.6
        elif shape == "square":
            d = 1.0 if 0.12 < p < 0.88 else 0.0
        else:
            d = math.sqrt(max(0.0, 1 - ((p - 0.5) / 0.5) ** 2)) ** 0.7
        depth[x] = top + int(round(span * d))
    yy, xx = np.mgrid[0:h, 0:w]
    mask = yy < depth[None, :]
    # ombre sur les flancs de chaque languette, reflet au centre
    p = ((xx % period) + 0.5) / period
    side = np.abs(p - 0.5) * 2
    a[..., :3] *= (1.08 - 0.3 * side ** 2)[..., None]
    inner = mask.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1)):
        sh = np.zeros_like(mask)
        if dx == 1:
            sh[:, :-1] = mask[:, 1:]
        elif dx == -1:
            sh[:, 1:] = mask[:, :-1]
        else:
            sh[:-1, :] = mask[1:, :]
        inner &= sh
    edge = mask & ~inner & (yy >= top)
    a[edge, :3] = trim
    # second anneau : reflet clair en bas, trait sombre vers l'intérieur
    inner2 = inner.copy()
    for dx in (1, -1):
        sh = np.zeros_like(inner)
        if dx == 1:
            sh[:, :-1] = inner[:, 1:]
        else:
            sh[:, 1:] = inner[:, :-1]
        inner2 &= sh
    sh = np.zeros_like(inner)
    sh[:-1, :] = inner[1:, :]
    inner2 &= sh
    ring2 = inner & ~inner2 & (yy >= top)
    a[ring2, :3] = trim * 0.45
    low = edge & (yy == depth[None, :] - 1) & (side < 0.5)
    a[low, :3] = mix(trim, [255, 250, 228], 0.5)
    a[~mask, 3] = 0
    gold_band(a, 0, top, 0, w, trim)
    return a


def pad(w, h, col, trim, key, stud=None, stud_step=6, edge=2):
    """Bande matelassée (collier) : drap bombé capitonné (piqûres et bosses), bords d'or, clous dorés."""
    r = _rng("pad", key)
    col, trim = _sat(col, 1.15), np.asarray(trim, float)
    a = _base(w, h, col, r, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    c = (h - 1) / 2
    a[..., :3] *= (1.2 - 0.42 * np.abs(yy - c) / max(1, c))[..., None]
    q = (xx % stud_step)
    a[(q == 0), :3] *= 0.7                                    # piqûres du capitonnage
    a[(q == 1), :3] = mix(a[(q == 1), :3], [255, 255, 240], 0.1)
    gold_band(a, 0, edge, 0, w, trim)
    gold_band(a, h - edge, h, 0, w, trim)
    if stud is not None:
        st = np.asarray(stud, float)
        for x in range(stud_step // 2, w - 1, stud_step):
            y = int(c)
            a[y, x, :3] = [255, 250, 230]
            a[y + 1, x, :3] = st * 0.6
            a[y, x + 1, :3] = st * 0.85
            a[y + 1, x + 1, :3] = st * 0.45
    return a


def gem(w, h, col, key):
    """Gemme taillée : couleur saturée, facettes claires / sombres, reflet blanc net."""
    r = _rng("gem", key)
    col = _sat(col, 1.35)
    a = _base(w, h, col, r, 3)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., :3] *= (1.3 - 0.6 * (xx + yy) / max(1, w + h - 2))[..., None]
    a[(xx + yy) < max(w, h) * 0.45, :3] = mix(col, [255, 255, 255], 0.35)
    a[1:max(2, h // 3), 1:max(2, w // 3), :3] = [255, 255, 255]
    a[0, :, :3] = col * 0.35
    a[:, 0, :3] = col * 0.45
    a[-1, :, :3] = col * 0.3
    a[:, -1, :3] = col * 0.35
    return a


def hexboss(w, col, gemcol, key, dark=None):
    """Bossette hexagonale vue de face (canal alpha hors de l'hexagone) : or, filet sombre, gemme au centre."""
    r = _rng("hex", key)
    col, gemcol = np.asarray(col, float), np.asarray(gemcol, float)
    dark = col * 0.45 if dark is None else np.asarray(dark, float)
    a = _base(w, w, col, r, 6)
    yy, xx = np.mgrid[0:w, 0:w]
    c = (w - 1) / 2
    X, Y = (xx - c) / c, (yy - c) / c
    hexd = np.maximum(np.abs(X) * 0.866 + np.abs(Y) * 0.5, np.abs(Y))
    a[hexd > 1.0, 3] = 0
    a[..., :3] *= (1.18 - 0.35 * (X + Y + 2) / 4)[..., None]
    a[(hexd > 0.82) & (hexd <= 1.0), :3] = mix(col, [255, 250, 225], 0.3)
    a[(hexd > 0.62) & (hexd <= 0.74), :3] = dark
    g = hexd <= 0.42
    a[g, :3] = gemcol
    a[g & ((X + Y) < -0.25), :3] = mix(gemcol, [255, 255, 255], 0.5)
    a[g & ((X + Y) > 0.35), :3] = gemcol * 0.55
    return a
