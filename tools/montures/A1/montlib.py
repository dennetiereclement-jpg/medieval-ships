"""Bibliothèque de modelage des montures animales (1.50.0, équipe A1).

Écrit des .bbmodel Blockbench (format « free », 16 px = 1 bloc) lus par notre BbModel, avec une texture pixel art peinte
ici, face par face : chaque face d'un cube reçoit sa propre case de l'atlas (2 texels par pixel), peinte selon sa
matière (fourrure, acier, laiton, cuir, bois, lueur...). Aucune donnée d'un autre mod : nos formes, nos couleurs.

Repère (celui des caravanes) : pixels Blockbench, origine au sol au centre de la monture, l'AVANT vers −Z (nord), la
GAUCHE de l'animal vers −X, le haut vers +Y. Les os (groupes) sont tous sans rotation au repos : le socle les anime par
leur nom (docs/montures/A1.md), autour de leur pivot placé à l'articulation.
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
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
DATA = os.path.join(ROOT, "src/main/resources/data/medievalships")

FACES = ("north", "south", "west", "east", "up", "down")


# ====================================================================== couleurs


def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)], float)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def mul(c, f):
    return np.clip(np.asarray(c, float) * f, 0, 255)


def _rng(*keys):
    h = hashlib.sha1("/".join(str(k) for k in keys).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


# Palettes (du clair au sombre), relevées sur la planche de référence.
PAL = {
    "acier": ["#a39a8b", "#887e70", "#70675b", "#5b5349", "#463f37"],
    "acier_sombre": ["#6e655a", "#585047", "#47403a", "#37322d", "#292521"],
    "acier_clair": ["#cbc3b4", "#b1a898", "#978e7f", "#7d7568", "#625b50"],
    "laiton": ["#ffdc72", "#efb944", "#d4962b", "#a66e1d", "#704813"],
    "bronze": ["#b9813d", "#9a6530", "#7d5027", "#603c1d", "#462a14"],
    "cuir": ["#9a5c34", "#80492a", "#6a3b22", "#56301b", "#3f2214"],
    "cuir_rouge": ["#a5512f", "#8a4126", "#72351f", "#5c2a19", "#432012"],
    "bois": ["#9a6a40", "#835734", "#6d472a", "#583821", "#422a18"],
    "fer": ["#57514a", "#47423c", "#393430", "#2d2926", "#211e1c"],
    "bois_clair": ["#c99c60", "#b2864f", "#997142", "#7e5b35", "#614628"],
    "ivoire": ["#f4ecd6", "#e6dbbe", "#d4c6a2", "#bba985", "#9a8a68"],
    "ivoire_blanc": ["#fdfbf3", "#f3eddc", "#e6dcc2", "#d0c3a3", "#b1a283"],
    "noir": ["#4a423c", "#3a332e", "#2c2622", "#201b18", "#161210"],
    "toile": ["#d8c39a", "#c4ad84", "#ad966e", "#93805c", "#776849"],
    # fourrures
    "cheval_cou": ["#5e4430", "#4f3826", "#42301f", "#352619", "#291d13"],
    "cheval_gorge": ["#7e5c3f", "#6c4e35", "#5b412c", "#4b3524", "#3b291c"],
    "cheval_encolure": ["#6e5038", "#5d432e", "#4e3826", "#3f2d1e", "#312317"],
    "crin_gris": ["#9a9287", "#7f786e", "#6a645b", "#56514a", "#433f3a"],
    "museau_bois": ["#a87a4c", "#8f6640", "#7a5535", "#64452b", "#4d3420"],
    "sanglier": ["#8a7a68", "#746555", "#615446", "#4e4339", "#3c332b"],
    "sanglier_patte": ["#806548", "#6c553c", "#5a4631", "#483827", "#372a1e"],
    "sanglier_groin": ["#c8996a", "#b48558", "#9e7249", "#855e3c", "#6a4a2f"],
    "groin_rose": ["#e2a596", "#cf8f81", "#b8796d", "#9d655a", "#7f5148"],
    "loup": ["#ecebe6", "#d3d1ca", "#b5b2aa", "#96938b", "#76736c"],
    "loup_sombre": ["#a8a59d", "#8f8c84", "#78756e", "#615e58", "#4b4844"],
    "loup_museau": ["#e6d4ae", "#d2bb92", "#b9a17a", "#9d8763", "#7d6b4d"],
    "ours": ["#b08352", "#9a7046", "#845e3a", "#6e4d2f", "#573c24"],
    "ours_dos": ["#8e6640", "#7a5636", "#66472c", "#533a24", "#3f2c1b"],
    "ours_museau": ["#cfab7c", "#ba966a", "#a3815a", "#8a6b4a", "#6d5439"],
    "raptor_gris": ["#8d8579", "#756e63", "#625b51", "#4f4942", "#3d3833"],
    "raptor_brun": ["#8a6640", "#755434", "#62452a", "#503721", "#3d2a19"],
    "peau_oreille": ["#d0a07a", "#bb8a66", "#a37455", "#8a5f45", "#6d4a36"],
}
GLOW = {
    "orange": ("#fff3b0", "#ffc845", "#ff9420", "#e06a10"),
    "turquoise": ("#e8fffc", "#7ff5ea", "#2fd6cf", "#139a9e"),
    "ambre": ("#fff0c0", "#ffd060", "#f0a030", "#b86a18"),
}


def pal(name):
    return [hexc(c) for c in PAL[name]]


# ====================================================================== peintres
# Chaque peintre reçoit (w, h, face, rng, opts) et rend un tableau (h, w, 4) de texels. La rangée 0 est le HAUT de la face
# vue de l'extérieur (faces de côté) ; pour « up », v croît vers +Z (l'arrière), pour « down » vers −Z.


def _quant(n, k):
    return np.clip((n * k).astype(int), 0, k - 1)


def _lowres(rng, w, h, cell):
    lw, lh = max(1, -(-w // cell)), max(1, -(-h // cell))
    n = rng.random((lh, lw))
    return np.kron(n, np.ones((cell, cell)))[:h, :w]


def _rgba(rgb):
    h, w = rgb.shape[:2]
    return np.concatenate([np.clip(rgb, 0, 255), np.full((h, w, 1), 255.0)], axis=2)


def p_fur(w, h, face, rng, o):
    """Fourrure en plaques de pixels (2 × 2), plus claire en haut des faces de côté, mèches verticales."""
    P = pal(o.get("pal", "loup"))
    cell = o.get("cell", 2)
    n = 0.45 * _lowres(rng, w, h, cell * 2) + 0.4 * _lowres(rng, w, h, cell) + 0.15 * rng.random((h, w))
    if face in ("north", "south", "west", "east") and h > 1:
        grad = np.linspace(-0.18, 0.22, h)[:, None] * o.get("grad", 1.0)
        n = n + grad
    elif face == "up":
        n = n - 0.15
    else:
        n = n + 0.3
    n = n + o.get("bias", 0.0)
    idx = _quant(np.clip(n, 0, 0.999), len(P))
    img = np.array(P)[idx]
    # mèches : traits verticaux un ton plus sombres
    if face in ("north", "south", "west", "east") and w >= 3 and h >= 4:
        for _ in range(max(1, (w * h) // 22)):
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h - 2))
            L = int(rng.integers(2, 4))
            img[y:y + L, x] = mul(img[y:y + L, x], 0.86)
    if o.get("patch") is not None:  # taches d'une seconde fourrure (loup gris et blanc)
        Q = pal(o["patch"])
        m = _lowres(rng, w, h, o.get("patch_cell", 3)) > (1.0 - o.get("patch_amt", 0.35))
        j = _quant(np.clip(rng.random((h, w)) * 0.9 + 0.05, 0, 0.999), len(Q))
        img[m] = np.array(Q)[j][m]
    return _rgba(img)


def _edges(img, hi, lo, w, h):
    if w >= 3 and h >= 3:
        img[0, :] = mix(img[0, :], hi, 0.6)
        img[:, 0] = mix(img[:, 0], hi, 0.45)
        img[-1, :] = mix(img[-1, :], lo, 0.6)
        img[:, -1] = mix(img[:, -1], lo, 0.45)


def _rivet(img, x, y, dark, light):
    h, w = img.shape[:2]
    if 0 <= x < w - 1 and 0 <= y < h - 1:
        img[y, x] = light
        img[y, x + 1] = mix(light, dark, 0.5)
        img[y + 1, x] = mix(light, dark, 0.5)
        img[y + 1, x + 1] = dark


def p_metal(w, h, face, rng, o):
    """Acier peint : bruit, chanfrein clair en haut à gauche et sombre en bas à droite, rayures, rouille, rivets, bord."""
    P = pal(o.get("pal", "acier"))
    base = P[o.get("tone", 2)]
    n = 0.45 * _lowres(rng, w, h, 4) + 0.4 * _lowres(rng, w, h, 2) + 0.15 * rng.random((h, w))
    img = base[None, None, :] * (0.92 + 0.16 * n[..., None])
    if face == "up":
        img = mul(img, 1.06)
    if w >= 4 and h >= 4:
        for _ in range((w * h) // 40):
            x, y = int(rng.integers(0, w - 2)), int(rng.integers(0, h))
            img[y, x:x + int(rng.integers(2, 4))] = mix(img[y, x:x + 3][:1], P[0], 0.6)
    bd = o.get("border")
    if bd and w >= 5 and h >= 5:
        bc = pal(bd[0])
        k = bd[1]
        img[:k, :] = bc[1]
        img[-k:, :] = bc[3]
        img[:, :k] = bc[1]
        img[:, -k:] = bc[3]
        img[:1, :] = bc[0]
    rust = o.get("rust", 0.1)
    if rust > 0 and w * h >= 6:
        # patine de rouille, plus dense dans les creux : près des arêtes et en bas des faces de côté
        yy, xx = np.mgrid[0:h, 0:w]
        de = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        score = _lowres(rng, w, h, 2) + 0.3 * np.clip(1.0 - de / 2.5, 0, 1)
        if face in ("north", "south", "west", "east"):
            score = score + 0.25 * yy / max(h - 1, 1)
        m = (score > 1.2 - rust) & (rng.random((h, w)) > 0.25)
        dark = rng.random((h, w)) > 0.5
        img[m & dark] = mix(img[m & dark], hexc("#6a3a1c"), 0.6)
        img[m & ~dark] = mix(img[m & ~dark], hexc("#94552a"), 0.55)
    _edges(img, P[0], P[4], w, h)
    if o.get("rivets", False) and w >= 7 and h >= 7:
        k = (bd[1] if bd else 0) + 1
        dark, light = P[4], P[0]
        step = o.get("rivet_step", 0)
        pts = [(k, k), (w - k - 2, k), (k, h - k - 2), (w - k - 2, h - k - 2)]
        if step:
            for x in range(k + step, w - k - 2, step):
                pts += [(x, k), (x, h - k - 2)]
            for y in range(k + step, h - k - 2, step):
                pts += [(k, y), (w - k - 2, y)]
        for x, y in pts:
            _rivet(img, x, y, dark, light)
    return _rgba(img)


def p_brass(w, h, face, rng, o):
    """Laiton ou bronze : reflets francs, bord haut brillant."""
    P = pal(o.get("pal", "laiton"))
    n = 0.6 * _lowres(rng, w, h, 2) + 0.4 * rng.random((h, w))
    idx = _quant(np.clip(0.25 + 0.5 * n + (0.0 if face != "down" else 0.25), 0, 0.999), len(P))
    img = np.array(P)[idx]
    if h >= 2:
        img[0, :] = P[0]
    if h >= 3:
        img[-1, :] = P[3]
    if w >= 3:
        img[:, -1] = mix(img[:, -1], P[4], 0.4)
    return _rgba(img)


def p_leather(w, h, face, rng, o):
    """Cuir : grain, bords plus sombres, couture claire en pointillés à un texel du bord."""
    P = pal(o.get("pal", "cuir"))
    n = 0.5 * _lowres(rng, w, h, 2) + 0.5 * rng.random((h, w))
    idx = _quant(np.clip(0.2 + 0.55 * n + (0.12 if face == "down" else 0), 0, 0.999), len(P))
    img = np.array(P)[idx]
    if w >= 3 and h >= 3:
        img[0, :] = mix(img[0, :], P[0], 0.5)
        img[-1, :] = mix(img[-1, :], P[4], 0.6)
        img[:, -1] = mix(img[:, -1], P[4], 0.4)
    if o.get("stitch", True) and w >= 6 and h >= 6:
        sc = hexc("#c9a46e")
        for x in range(1, w - 1, 2):
            img[1, x] = sc
            img[h - 2, x] = sc
    return _rgba(img)


def p_wood(w, h, face, rng, o):
    """Bois en lattes le long du plus grand côté, joints sombres, veinure."""
    P = pal(o.get("pal", "bois"))
    horiz = w >= h if o.get("dir") is None else o["dir"] == "h"
    n = rng.random((h, w))
    img = np.array(P)[_quant(np.clip(0.3 + 0.35 * n, 0, 0.999), len(P))]
    plank = o.get("plank", 6)
    if horiz:
        for y in range(plank, h, plank):
            img[y, :] = P[4]
        for y in range(h):
            if rng.random() < 0.5:
                x = int(rng.integers(0, w))
                img[y, x:x + int(rng.integers(2, 6))] = P[3]
    else:
        for x in range(plank, w, plank):
            img[:, x] = P[4]
        for x in range(w):
            if rng.random() < 0.5:
                y = int(rng.integers(0, h))
                img[y:y + int(rng.integers(2, 6)), x] = P[3]
    _edges(img, P[0], P[4], w, h)
    return _rgba(img)


def p_glow(w, h, face, rng, o):
    """Lueur : cœur presque blanc, bord orange (ou turquoise)."""
    C = [hexc(c) for c in GLOW[o.get("glow", "orange")]]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    d = np.maximum(np.abs(xx - cx) / max(cx, 0.5), np.abs(yy - cy) / max(cy, 0.5))
    if o.get("bars"):  # barreaux verticaux de grille
        d = np.minimum(1, d * 0.5 + 0.5 * (np.abs(((xx + 0.5) % 4) - 2) / 2))
    d = np.clip(d + (rng.random((h, w)) - 0.5) * 0.15, 0, 0.999)
    idx = _quant(d, len(C))
    img = np.array(C)[idx]
    return _rgba(img)


def p_flat(w, h, face, rng, o):
    """Une teinte d'une palette, à peine bruitée (nez, intérieur d'oreille, yeux sombres, dents)."""
    P = pal(o.get("pal", "noir"))
    t = o.get("tone", 2)
    n = rng.random((h, w))
    img = P[t][None, None, :] * (0.94 + 0.12 * n[..., None])
    if o.get("hi") and h >= 2:
        img[0, :] = P[max(0, t - 2)]
    return _rgba(img)


def p_ivory(w, h, face, rng, o):
    """Ivoire (défenses, griffes, dents) : plus sombre vers la base."""
    P = pal(o.get("pal", "ivoire"))
    n = rng.random((h, w))
    grad = np.linspace(0.05, 0.6, h)[:, None] if o.get("base", "bas") == "bas" else np.linspace(0.6, 0.05, h)[:, None]
    idx = _quant(np.clip(grad + 0.25 * n, 0, 0.999), len(P))
    return _rgba(np.array(P)[idx])


def p_cloth(w, h, face, rng, o):
    """Toile roulée (paquetage) : bandes et plis."""
    P = pal(o.get("pal", "toile"))
    n = rng.random((h, w))
    img = np.array(P)[_quant(np.clip(0.25 + 0.4 * n, 0, 0.999), len(P))]
    for x in range(0, w, 5):
        img[:, x] = mix(img[:, x], P[4], 0.5)
    return _rgba(img)


PAINTERS = {"fur": p_fur, "metal": p_metal, "brass": p_brass, "leather": p_leather, "wood": p_wood, "glow": p_glow,
            "flat": p_flat, "ivory": p_ivory, "cloth": p_cloth}

# Matières nommées : (peintre, options). Les options d'un cube s'ajoutent par-dessus.
MATS = {
    "acier": ("metal", {"pal": "acier", "rust": 0.22}),
    "acier_riv": ("metal", {"pal": "acier", "rust": 0.22, "rivets": True}),
    "acier_sombre": ("metal", {"pal": "acier_sombre", "rust": 0.25}),
    "fer": ("metal", {"pal": "fer", "rust": 0.05}),
    "laiton": ("brass", {"pal": "laiton"}),
    "bronze": ("brass", {"pal": "bronze"}),
    "cuir": ("leather", {"pal": "cuir"}),
    "cuir_rouge": ("leather", {"pal": "cuir_rouge"}),
    "bois": ("wood", {"pal": "bois"}),
    "toile": ("cloth", {"pal": "toile"}),
    "lueur": ("glow", {"glow": "orange"}),
    "lueur_grille": ("glow", {"glow": "orange", "bars": True}),
    "lueur_turq": ("glow", {"glow": "turquoise"}),
    "ivoire": ("ivory", {}),
    "ivoire_blanc": ("ivory", {"pal": "ivoire_blanc"}),
    "noir": ("flat", {"pal": "noir", "tone": 3, "hi": True}),
    "oeil_sombre": ("flat", {"pal": "noir", "tone": 4}),
}


# ====================================================================== rotations


def rot_bb(r):
    rx, ry, rz = (math.radians(x) for x in r)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def euler_zyx(R):
    sy = max(-1.0, min(1.0, -R[2, 0]))
    ry = math.asin(sy)
    if abs(sy) < 0.99999:
        rx = math.atan2(R[2, 1], R[2, 2])
        rz = math.atan2(R[1, 0], R[0, 0])
    else:
        rx = math.atan2(-R[1, 2], R[1, 1])
        rz = 0.0
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]


def _r(x):
    v = round(float(x), 4)
    return 0.0 if v == 0 else v


# ====================================================================== modèle


class Bone:
    def __init__(self, name, parent, pivot):
        self.name, self.parent, self.pivot = name, parent, [float(v) for v in pivot]
        self.children = []  # Bone ou Element, dans l'ordre
        self.uuid = None


class Element:
    def __init__(self, name, frm, to, origin, rot, mat, opts, faces, tags):
        self.name, self.frm, self.to = name, [float(v) for v in frm], [float(v) for v in to]
        self.origin = [float(v) for v in origin]
        self.rot = [float(v) for v in rot]
        self.mat, self.opts, self.faces, self.tags = mat, opts, faces, tags
        self.uv = {}
        self.bone = None
        self.uuid = None

    def size(self):
        return [abs(self.to[i] - self.frm[i]) for i in range(3)]


class Model:
    def __init__(self, ident, tex=512, density=2):
        self.id = ident
        self.tex = tex
        self.density = density
        self.bones = {}
        self.elements = []
        self.root = self.bone("root", None, (0, 0, 0))
        self._names = {}
        # (1.54, A2i) gains de teinte par grande zone (tools/montures/teinte_jeu.py, même règle et même calcul que
        # tools/montures/V2/v2lib.py) : {zone: (gain luma, gain saturation)}, appliqués aux faces de la zone, lueurs
        # exceptées ; vide : texture inchangée
        self.gains_jeu = {}

    # ---------------------------------------------------------------- os et cubes
    def bone(self, name, parent, pivot):
        if name in self.bones:
            raise ValueError("os en double : " + name)
        p = self.bones[parent] if isinstance(parent, str) else parent
        b = Bone(name, p, pivot)
        if p is not None:
            p.children.append(b)
        self.bones[name] = b
        return b

    def _uname(self, name):
        k = self._names.get(name, 0)
        self._names[name] = k + 1
        return name if k == 0 else "%s_%d" % (name, k)

    def box(self, bone, name, frm, to, mat, rot=(0, 0, 0), origin=None, faces=None, tags=(), **opts):
        """Un cube de frm à to (pixels), tourné de rot (degrés, Rz·Ry·Rx) autour d'origin (par défaut son centre)."""
        b = self.bones[bone] if isinstance(bone, str) else bone
        frm, to = np.minimum(frm, to), np.maximum(frm, to)
        if origin is None:
            origin = (frm + to) / 2
        e = Element(self._uname(name), frm, to, origin, rot, mat, opts, faces, set(tags))
        e.bone = b
        b.children.append(e)
        self.elements.append(e)
        return e

    def cbox(self, bone, name, center, size, mat, rot=(0, 0, 0), origin=None, **kw):
        c, s = np.asarray(center, float), np.asarray(size, float) / 2
        return self.box(bone, name, c - s, c + s, mat, rot=rot, origin=c if origin is None else origin, **kw)

    def beam(self, bone, name, p0, p1, thick, mat, extra=0.0, **kw):
        """Une poutre de section thick (scalaire ou (sx, sy)) de p0 à p1 (axe local Z aligné sur p1 − p0)."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        d = d / L
        a = -math.degrees(math.asin(max(-1, min(1, d[1]))))
        b = math.degrees(math.atan2(d[0], d[2]))
        sx, sy = (thick, thick) if np.isscalar(thick) else thick
        c = (p0 + p1) / 2
        return self.cbox(bone, name, c, (sx, sy, L + extra), mat, rot=(a, b, 0), **kw)

    def octo(self, bone, name, center, axis, radius, length, mat, **kw):
        """Prisme octogonal (deux cubes, l'un tourné de 45°) : cylindres, rouleaux, tuyaux, réservoirs."""
        s = 2 * radius * math.cos(math.radians(22.5)) * 1.0
        size = {"x": (length, s, s), "y": (s, length, s), "z": (s, s, length)}[axis]
        rot = {"x": (45, 0, 0), "y": (0, 45, 0), "z": (0, 0, 45)}[axis]
        size2 = {"x": (length - 0.02, s - 0.02, s - 0.02), "y": (s - 0.02, length - 0.02, s - 0.02),
                 "z": (s - 0.02, s - 0.02, length - 0.02)}[axis]
        a = self.cbox(bone, name, center, size, mat, **kw)
        b = self.cbox(bone, name + "_o", center, size2, mat, rot=rot, **kw)
        return a, b

    def rbox(self, bone, name, frm, to, mat, c=1.0, axis="z", diag=True, **kw):
        """Cube aux arêtes parallèles à axis abattues de c : un noyau, une tranche plus courte et (diag) quatre coins
        tournés de 45° qui comblent le chanfrein au ras des faces. Section octogonale, sinon en croix."""
        frm, to = np.minimum(frm, to).astype(float), np.maximum(frm, to).astype(float)
        k = {"x": 0, "y": 1, "z": 2}[axis]
        i, j = [n for n in range(3) if n != k]
        a0, a1, b0, b1 = frm.copy(), to.copy(), frm.copy(), to.copy()
        a0[i] += c
        a1[i] -= c
        b0[j] += c
        b1[j] -= c
        out = [self.box(bone, name, a0, a1, mat, **kw), self.box(bone, name + "_l", b0, b1, mat, **kw)]
        if diag:
            d = c * math.sqrt(2)
            size = np.zeros(3)
            size[i] = size[j] = d
            size[k] = to[k] - frm[k] - 0.04
            rot = [0, 0, 0]
            rot[k] = 45
            for u in (frm[i] + c, to[i] - c):
                for v in (frm[j] + c, to[j] - c):
                    cc = (frm + to) / 2
                    cc[i], cc[j] = u, v
                    kh = dict(kw)
                    kh.setdefault("hl", 1.12)
                    out.append(self.cbox(bone, name + "_ch", cc, size, mat, rot=tuple(rot), **kh))
        return out

    def ring(self, bone, name, center, axis, radius, width, depth, mat, n=8, phase=0.0, **kw):
        """Anneau de n segments (rayon au milieu du segment), dans le plan normal à axis."""
        c = np.asarray(center, float)
        L = 2 * (radius + width / 2) * math.tan(math.pi / n) + 0.05
        out = []
        for k in range(n):
            ang = phase + 360.0 * k / n
            if axis == "x":
                frm, to = c + (-depth / 2, radius - width / 2, -L / 2), c + (depth / 2, radius + width / 2, L / 2)
                rot = (ang, 0, 0)
            elif axis == "z":
                frm, to = c + (-L / 2, radius - width / 2, -depth / 2), c + (L / 2, radius + width / 2, depth / 2)
                rot = (0, 0, ang)
            else:
                frm, to = c + (-L / 2, -depth / 2, radius - width / 2), c + (L / 2, depth / 2, radius + width / 2)
                rot = (0, ang, 0)
            out.append(self.box(bone, name, frm, to, mat, rot=rot, origin=c, **kw))
        return out

    # ---------------------------------------------------------------- pièces mécaniques
    def gear(self, parent, bone_name, center, axis, side, r=4.0, teeth=8, depth=0.8, mat="laiton", hub=True,
             back="noir"):
        """Engrenage en volume dans son os gear_<axe>_<n> (pivot au centre) : jante, dents, croix, moyeu, fond sombre.
        side : sens de la normale extérieure le long de l'axe (+1 ou −1)."""
        b = self.bone(bone_name, parent, center)
        c = np.asarray(center, float)
        ax = "xyz".index(axis)
        off = np.zeros(3)
        off[ax] = side * depth / 2
        w = max(1.0, r * 0.32)
        self.ring(b, bone_name + "_jante", c + off, axis, r - w / 2, w, depth, mat, n=teeth)
        # dents
        tl, tw = r * 0.32, r * 0.5
        for k in range(teeth):
            ang = 360.0 * (k + 0.5) / teeth
            if axis == "x":
                frm, to = c + off + (-depth / 2, r - 0.1, -tw / 2), c + off + (depth / 2, r + tl, tw / 2)
                rot = (ang, 0, 0)
            elif axis == "z":
                frm, to = c + off + (-tw / 2, r - 0.1, -depth / 2), c + off + (tw / 2, r + tl, depth / 2)
                rot = (0, 0, ang)
            else:
                frm, to = c + off + (-tw / 2, -depth / 2, r - 0.1), c + off + (tw / 2, depth / 2, r + tl)
                rot = (0, ang, 0)
            self.box(b, bone_name + "_dent", frm, to, mat, rot=rot, origin=c)
        # fond sombre (octogone) en retrait, croix et moyeu en relief
        if back:
            s = 2 * (r - w) * 0.98
            th = 0.3
            bo = np.zeros(3)
            bo[ax] = side * th / 2
            sz = [s, s, s]
            sz[ax] = th
            self.cbox(b, bone_name + "_fond", c + bo, sz, back)
            sz2 = [s * 0.98, s * 0.98, s * 0.98]
            sz2[ax] = th - 0.02
            rr = [0, 0, 0]
            rr[ax] = 45
            self.cbox(b, bone_name + "_fond", c + bo, sz2, back, rot=tuple(rr))
        if hub:
            bar = max(0.9, r * 0.28)
            L = 2 * (r - w) + 0.1
            for k in range(2):
                sz = [bar, bar, bar]
                sz[ax] = depth * 0.9
                sz[(ax + 1 + k) % 3] = L
                self.cbox(b, bone_name + "_croix", c + off * 0.9, sz, mat)
            sz = [r * 0.62] * 3
            sz[ax] = depth * 1.5
            hc = c.copy()
            hc[ax] += side * depth * 0.75
            self.cbox(b, bone_name + "_moyeu", hc, sz, mat)
            sz = [r * 0.3] * 3
            sz[ax] = depth * 1.7
            self.cbox(b, bone_name + "_axe", hc, sz, "fer")
        return b

    def boiler(self, parent, glow_name, center, side, w=6.0, h=7.0, depth=1.4, bars=2, frame="bronze",
               glow="lueur", tone="orange", rivets=True):
        """Chaudière de flanc : cadre en relief, fond lumineux (os glow_<n>), barreaux sombres devant.
        center : centre du fond, sur la surface ; side : −1 à gauche (−X), +1 à droite."""
        par = self.bones[parent] if isinstance(parent, str) else parent
        c = np.asarray(center, float)
        s = side
        x0 = c[0]
        fw = max(0.9, w * 0.16)
        # cadre (4 barres)
        for (zc, yc, zs, ys) in ((c[2], c[1] + h / 2 - fw / 2, w, fw), (c[2], c[1] - h / 2 + fw / 2, w, fw),
                                 (c[2] - w / 2 + fw / 2, c[1], fw, h - 2 * fw), (c[2] + w / 2 - fw / 2, c[1], fw, h - 2 * fw)):
            self.cbox(par, "chaudiere_cadre", (x0 + s * depth / 2, yc, zc), (depth, ys, zs), frame)
        # fond lumineux en retrait
        g = self.bone(glow_name, par, (x0, c[1], c[2]))
        self.cbox(g, "glow_" + glow_name, (x0 + s * 0.25, c[1], c[2]), (0.5, h - 2 * fw + 0.02, w - 2 * fw + 0.02), glow,
                  glow=tone)
        # barreaux
        inner = w - 2 * fw
        for k in range(bars):
            zc = c[2] - inner / 2 + inner * (k + 1) / (bars + 1)
            self.cbox(par, "chaudiere_barreau", (x0 + s * depth * 0.55, c[1], zc), (depth * 0.9, h - 2 * fw, 0.7), "fer")
        # rivets du cadre
        for zz in ((c[2] - w / 2 + fw / 2, c[2] + w / 2 - fw / 2) if rivets else ()):
            for yy in (c[1] - h / 2 + fw / 2, c[1] + h / 2 - fw / 2):
                self.cbox(par, "chaudiere_rivet", (x0 + s * (depth + 0.15), yy, zz), (0.3, 0.6, 0.6), "laiton")
        return g

    def plate(self, parent, name, side, x_in, thick, z0, z1, y0, y1, mat="acier_riv", chamfer=None, trim=None,
              trim_w=0.8, bead=True, **opts):
        """Plaque de flanc (normale ±X) de z0 à z1, y0 à y1, coins chanfreinés (chamfer : {"av_h": c, "ar_h": c, ...}),
        bord doré en relief (trim : liste de bords "h", "b", "av", "ar", "ch")."""
        par = self.bones[parent] if isinstance(parent, str) else parent
        s = side
        xa, xb = x_in, x_in + s * thick
        xc = (xa + xb) / 2
        chamfer = chamfer or {}
        ca, cr = chamfer.get("av_h", 0), chamfer.get("ar_h", 0)
        # coeur
        cut = max(ca, cr)
        self.box(par, name, (min(xa, xb), y0, z0 + ca), (max(xa, xb), y1, z1 - cr), mat, **opts)
        if ca:
            self.box(par, name + "_c", (min(xa, xb), y0, z0), (max(xa, xb), y1 - ca, z0 + ca), mat, **opts)
            d = ca * math.sqrt(2)
            self.cbox(par, name + "_ch", (xc, y1 - ca, z0 + ca), (thick - 0.04, d, d), mat, rot=(45, 0, 0), **opts)
        if cr:
            self.box(par, name + "_c", (min(xa, xb), y0, z1 - cr), (max(xa, xb), y1 - cr, z1), mat, **opts)
            d = cr * math.sqrt(2)
            self.cbox(par, name + "_ch", (xc, y1 - cr, z1 - cr), (thick - 0.04, d, d), mat, rot=(45, 0, 0), **opts)
        if bead:  # arête haute biseautée : baguette tournée à 45°
            self.cbox(par, name + "_biseau", (xb - s * 0.2, y1 - 0.2, (z0 + ca + z1 - cr) / 2), (0.8, 0.8, z1 - cr - z0 - ca - 0.1),
                      "acier", rot=(0, 0, 45), hl=1.15, rust=0.1)
        if trim:
            tx = xb + s * 0.2
            tt = 0.5
            xt0, xt1 = min(xb - s * 0.1, tx), max(xb - s * 0.1, tx)
            if "h" in trim:
                self.box(par, name + "_bord", (xt0, y1 - trim_w, z0 + ca), (xt1, y1, z1 - cr), "laiton")
            if "b" in trim:
                self.box(par, name + "_bord", (xt0, y0, z0), (xt1, y0 + trim_w, z1), "laiton")
            if "av" in trim:
                self.box(par, name + "_bord", (xt0, y0, z0), (xt1, y1 - ca, z0 + trim_w), "laiton")
            if "ar" in trim:
                self.box(par, name + "_bord", (xt0, y0, z1 - trim_w), (xt1, y1 - cr, z1), "laiton")
            if "ch" in trim and ca:
                L = ca * math.sqrt(2)
                self.cbox(par, name + "_bord", ((xt0 + xt1) / 2, y1 - ca / 2 - trim_w * 0.35, z0 + ca / 2 + trim_w * 0.35),
                          (tt, trim_w, L), "laiton", rot=(45, 0, 0))
            if "ch" in trim and cr:
                L = cr * math.sqrt(2)
                self.cbox(par, name + "_bord", ((xt0 + xt1) / 2, y1 - cr / 2 - trim_w * 0.35, z1 - cr / 2 - trim_w * 0.35),
                          (tt, trim_w, L), "laiton", rot=(-45, 0, 0))

    def scale_bone(self, bone, k, about=None):
        """Agrandit uniformément un os et tout ce qu'il porte autour de son pivot (ou d'about)."""
        b = self.bones[bone] if isinstance(bone, str) else bone
        c = np.asarray(about if about is not None else b.pivot, float)

        def sc(p):
            return list(c + (np.asarray(p, float) - c) * k)

        def walk(x):
            for ch in x.children:
                if isinstance(ch, Bone):
                    ch.pivot = sc(ch.pivot)
                    walk(ch)
                else:
                    ch.frm, ch.to, ch.origin = sc(ch.frm), sc(ch.to), sc(ch.origin)
        walk(b)

    def rotate_bone(self, bone, rot, about=None):
        """Tourne au repos tout ce qu'un os porte (cubes et pivots des os enfants) autour de son pivot : les os restent
        sans rotation propre, les cubes prennent la rotation composée (Rz·Ry·Rx, comme Blockbench)."""
        b = self.bones[bone] if isinstance(bone, str) else bone
        c = np.asarray(about if about is not None else b.pivot, float)
        Rh = rot_bb(rot)

        def walk(x):
            for ch in x.children:
                if isinstance(ch, Bone):
                    ch.pivot = list(Rh @ (np.asarray(ch.pivot) - c) + c)
                    walk(ch)
                else:
                    o = np.asarray(ch.origin, float)
                    o2 = Rh @ (o - c) + c
                    ch.frm = list(np.asarray(ch.frm) - o + o2)
                    ch.to = list(np.asarray(ch.to) - o + o2)
                    ch.origin = list(o2)
                    ch.rot = euler_zyx(Rh @ rot_bb(ch.rot))
        walk(b)

    def translate_bone(self, bone, d):
        """Déplace un os, ses cubes et ses os enfants de d (pixels)."""
        b = self.bones[bone] if isinstance(bone, str) else bone
        d = np.asarray(d, float)

        def walk(x):
            x.pivot = list(np.asarray(x.pivot) + d)
            for ch in x.children:
                if isinstance(ch, Bone):
                    walk(ch)
                else:
                    ch.frm = list(np.asarray(ch.frm) + d)
                    ch.to = list(np.asarray(ch.to) + d)
                    ch.origin = list(np.asarray(ch.origin) + d)
        walk(b)

    def shift_cubes(self, bone, d):
        """Déplace tous les cubes portés par un os (et ses os enfants) sans toucher aux pivots."""
        d = np.asarray(d, float)

        def walk(x):
            for ch in x.children:
                if isinstance(ch, Bone):
                    walk(ch)
                else:
                    ch.frm = list(np.asarray(ch.frm) + d)
                    ch.to = list(np.asarray(ch.to) + d)
                    ch.origin = list(np.asarray(ch.origin) + d)
        walk(self.bones[bone] if isinstance(bone, str) else bone)

    def rotate_elems(self, elems, rot, about):
        """Tourne au repos une liste de cubes (une sous-partie d'un os) autour du point about."""
        c = np.asarray(about, float)
        Rh = rot_bb(rot)
        for ch in elems:
            o = np.asarray(ch.origin, float)
            o2 = Rh @ (o - c) + c
            ch.frm = list(np.asarray(ch.frm) - o + o2)
            ch.to = list(np.asarray(ch.to) - o + o2)
            ch.origin = list(o2)
            ch.rot = euler_zyx(Rh @ rot_bb(ch.rot))

    def marker(self, parent, name, pos):
        """Repère : groupe vide dont seul le pivot compte (seat_*, smoke_*, hitch_*)."""
        return self.bone(name, parent, pos)

    # ---------------------------------------------------------------- export
    def _faces_for(self, e):
        keep = e.faces if e.faces is not None else FACES
        return [f for f in FACES if f in keep]

    def _face_px(self, e, f):
        sx, sy, sz = e.size()
        d = self.density * float(e.opts.get("dens", 1.0))  # dens < 1 : moins de texels (gros volumes cachés)
        dims = {"north": (sx, sy), "south": (sx, sy), "west": (sz, sy), "east": (sz, sy), "up": (sx, sz), "down": (sx, sz)}[f]
        return max(1, int(round(dims[0] * d))), max(1, int(round(dims[1] * d)))

    def build_texture(self):
        """Range chaque face dans l'atlas (étagères, marge d'un texel recopiée) et la peint."""
        faces = []
        for e in self.elements:
            for f in self._faces_for(e):
                w, h = self._face_px(e, f)
                faces.append((h, w, e, f))
        faces.sort(key=lambda t: (-t[0], -t[1]))
        zone_de = None
        if self.gains_jeu:  # (1.54, A2i)
            sys.path.insert(0, os.path.join(HERE, ".."))
            from teinte_jeu import zone_de

            def chaine(b):
                out = []
                while b is not None:
                    out.append(b.name)
                    b = b.parent
                return out
        T = self.tex
        img = np.zeros((T, T, 4), float)
        x = y = rowh = 0
        for h, w, e, f in faces:
            W, H = w + 2, h + 2
            if x + W > T:
                x, y, rowh = 0, y + rowh, 0
            if y + H > T:
                raise ValueError("atlas plein (%s)" % self.id)
            painter, base = MATS.get(e.mat, (e.mat, {}))
            o = dict(base)
            o.update(e.opts)
            fo = o.pop("face_opts", {}) or {}
            if f in fo:
                o.update(fo[f])
            pname = o.pop("painter", painter)
            hl = o.pop("hl", 1.0)
            o.pop("dens", None)
            arr = PAINTERS[pname](w, h, f, _rng(self.id, e.name, f), o)
            if pname != "glow":  # ombre vers le bas des flancs, dessous sombre, éclat sur les biseaux
                k = np.full((h, 1), hl)
                if f in ("north", "south", "east", "west"):
                    k = k * np.linspace(1.05, 0.85, h)[:, None] if h > 1 else k * 0.95
                elif f == "down":
                    k = k * 0.82
                arr = arr.copy()
                arr[..., :3] = arr[..., :3] * k[..., None]
                z = zone_de(e.name, chaine(e.bone)) if zone_de else None
                if z in self.gains_jeu:
                    # (1.54, A2i) gain de la zone : saturation (écart au gris) puis luminance, comme v2lib
                    gl, gs = self.gains_jeu[z]
                    c = np.clip(arr[..., :3], 0, 255)
                    yl = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
                    arr[..., :3] = (yl + (c - yl) * gs) * gl
            # marge recopiée
            pad = np.pad(arr, ((1, 1), (1, 1), (0, 0)), mode="edge")
            img[y:y + H, x:x + W] = pad
            e.uv[f] = [x + 1, y + 1, x + 1 + w, y + 1 + h]
            x += W
            rowh = max(rowh, H)
        self.atlas_used = (y + rowh) / T
        self.image = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
        return self.image

    def to_json(self):
        def uid(*k):
            return str(_uuid.UUID(bytes=hashlib.md5(("/".join(map(str, k))).encode()).digest()[:16], version=4))

        els = []
        for i, e in enumerate(self.elements):
            e.uuid = uid(self.id, "el", i, e.name)
            o = {"name": e.name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
                 "allow_mirror_modeling": True, "from": [_r(v) for v in e.frm], "to": [_r(v) for v in e.to],
                 "autouv": 0, "color": i % 8, "origin": [_r(v) for v in e.origin]}
            if any(abs(v) > 1e-9 for v in e.rot):
                o["rotation"] = [_r(v) for v in e.rot]
            o["faces"] = {f: {"uv": [float(v) for v in e.uv[f]], "texture": 0} for f in self._faces_for(e)}
            o["type"] = "cube"
            o["uuid"] = e.uuid
            els.append(o)

        def group(b):
            b.uuid = uid(self.id, "bone", b.name)
            g = {"name": b.name, "origin": [_r(v) for v in b.pivot], "color": 0, "uuid": b.uuid, "export": True,
                 "mirror_uv": False, "isOpen": b.parent is None, "locked": False, "visibility": True, "autouv": 0,
                 "children": []}
            for c in b.children:
                g["children"].append(group(c) if isinstance(c, Bone) else c.uuid)
            return g

        buf = io.BytesIO()
        self.image.save(buf, "PNG")
        src = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        tex = {"path": "", "name": "montures/%s.png" % self.id, "folder": "entity/montures", "namespace": "medievalships",
               "id": "0", "group": "", "width": self.tex, "height": self.tex, "uv_width": self.tex, "uv_height": self.tex,
               "particle": False, "use_as_default": True, "layers_enabled": False, "sync_to_project": "",
               "render_mode": "default", "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop",
               "frame_order": "", "frame_interpolate": False, "visible": True, "internal": True, "saved": True,
               "uuid": uid(self.id, "texture"), "relative_path": "../../../textures/entity/montures/%s.png" % self.id,
               "source": src}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.id,
                "model_identifier": self.id, "visible_box": [3, 3, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": self.tex, "height": self.tex}, "elements": els, "outliner": [group(self.root)],
                "textures": [tex], "animations": []}

    def write(self):
        self.build_texture()
        j = self.to_json()
        mp = os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % self.id)
        tp = os.path.join(ASSETS, "textures/entity/montures/%s.png" % self.id)
        os.makedirs(os.path.dirname(mp), exist_ok=True)
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(j, f, ensure_ascii=False, separators=(",", ":"))
        self.image.save(tp, "PNG")
        _opt(tp)
        return mp, tp

    # ---------------------------------------------------------------- mesures
    def stats(self):
        return {"cubes": len(self.elements), "os": len(self.bones), "atlas": round(self.atlas_used, 3)}


def _opt(path):
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pngopt  # noqa: E402
        pngopt.optimize_file(path)
    except Exception as ex:  # l'optimisation est un plus, jamais bloquante
        print("pngopt :", ex)
