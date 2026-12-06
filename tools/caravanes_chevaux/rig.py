"""Squelettes, poses et maillages des chevaux de caravane (1.42.0), dans le REPERE BRUT du fichier geo du cheval
externe (pixels = 1/16 de bloc, y vers le haut, le cheval regarde -X, sa gauche ("...Left") est en -Z).

Ce module ne contient AUCUNE donnee du cheval externe : il sait lire un fichier geo Bedrock/GeckoLib et un fichier
d'animations dont on lui donne le chemin (rendus locaux seulement, voir rendu.py), et nos propres .bbmodel.

Conventions (celles du contrat ecrit dans docs/CARAVANES_CHEVAUX.md) :

* os du geo (semantique "bedrock") : rotation R = Rz(-rz) . Ry(ry) . Rx(-rx) dans le repere brut (c'est la conversion de
  GeckoLib / Blockbench - miroir x -> -x, rotations (-rx, -ry, rz), Rz.Ry.Rx - ramenee dans le repere brut) ;
* nos .bbmodel (cheval de secours, armures ; semantique "bb") : R = Rz(rz) . Ry(ry) . Rx(rx) appliquee telle quelle
  aux coordonnees brutes (formule de Blockbench / BbModel.java) ;
* un os : v -> parent( T(pos) . T(pivot) . R(repos + anim) . S(echelle) . T(-pivot) . v ) ; les coordonnees des cubes
  sont absolues (repere brut au repos), comme dans le geo.

Le repere brut est un repere indirect (miroir du monde) : pour l'affichage on applique x -> -x (repere Blockbench /
GeckoLib, direct), puis la convention de tools/preview.py (blocs : x = -bbX/16, y = bbY/16, z = -bbZ/16).
"""
import base64
import io
import json
import math

import numpy as np

# ---------------------------------------------------------------- rotations


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def rot_bb(r):
    """Rotation Blockbench (degres) : Rz.Ry.Rx, angles directs."""
    rx, ry, rz = (math.radians(float(x)) for x in r)
    return _rz(rz) @ _ry(ry) @ _rx(rx)


def rot_bedrock(r):
    """Rotation d'un os Bedrock (degres) exprimee dans le repere brut du geo."""
    rx, ry, rz = (math.radians(float(x)) for x in r)
    return _rz(-rz) @ _ry(ry) @ _rx(-rx)


def rot(r, sem):
    return rot_bedrock(r) if sem == "bedrock" else rot_bb(r)


def affine(R, t):
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = t
    return M


def apply(M, p):
    return M[:3, :3] @ p + M[:3, 3]


# ---------------------------------------------------------------- squelette


class Rig:
    """Os : nom -> (parent, pivot, rotation de repos, semantique). Ordre : parents d'abord."""

    def __init__(self):
        self.bones = {}
        self.order = []

    def add(self, name, parent, pivot, rotation, sem):
        self.bones[name] = dict(parent=parent, pivot=np.array(pivot, float), rot=np.array(rotation or [0, 0, 0], float),
                                sem=sem)
        self.order.append(name)

    def chain(self, name):
        out = []
        while name is not None:
            out.append(name)
            name = self.bones[name]["parent"]
        return out

    def matrices(self, channels=None):
        """Matrices monde (repere brut) de tous les os ; channels : os -> (rot_add, pos_add, scale)."""
        channels = channels or {}
        mats = {}
        for name in self.order:
            b = self.bones[name]
            ra, pa, sc = channels.get(name, (np.zeros(3), np.zeros(3), np.ones(3)))
            p = b["pivot"]
            R = rot(b["rot"] + ra, b["sem"])
            local = affine(np.eye(3), pa) @ affine(np.eye(3), p) @ affine(R, np.zeros(3)) @ affine(np.diag(sc), np.zeros(3)) \
                @ affine(np.eye(3), -p)
            par = b["parent"]
            mats[name] = (mats[par] @ local) if par is not None else local
        return mats


# ---------------------------------------------------------------- cubes

# face -> (normale, sens de u, sens de v) dans l'espace du fichier (regles de Blockbench / preview.py)
FACES = {
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}


class Cube:
    """Un cube posé sur un os. space = "bb" : from/to/faces dans l'espace du fichier = repère brut (nos .bbmodel) ;
    space = "geo" : from/to dans l'espace Blockbench (miroir du brut), comme Blockbench l'importe."""

    def __init__(self, bone, frm, to, faces, name="", rotation=(0, 0, 0), origin=(0, 0, 0), inflate=0.0, space="bb",
                 tex=0, glow=None):
        self.bone = bone
        self.frm = np.array(frm, float)
        self.to = np.array(to, float)
        self.faces = faces          # face -> (u1, v1, u2, v2) ou None
        self.name = name
        self.rotation = np.array(rotation, float)
        self.origin = np.array(origin, float)
        self.inflate = float(inflate)
        self.space = space
        self.tex = tex
        self.glow = name.startswith("glow") if glow is None else glow

    def _lo_hi(self):
        lo = np.minimum(self.frm, self.to) - self.inflate
        hi = np.maximum(self.frm, self.to) + self.inflate
        return lo, hi

    def to_raw(self, p):
        """Point de l'espace du cube (après sa propre rotation) -> repère brut."""
        if self.space == "geo":
            return np.array([-p[0], p[1], p[2]])
        return p

    def local_rot(self):
        return rot_bb(self.rotation)

    def corners_raw(self):
        """Les 8 coins au repos dans le repère brut."""
        lo, hi = self._lo_hi()
        R = self.local_rot()
        out = []
        for i in range(8):
            p = np.array([hi[0] if i & 1 else lo[0], hi[1] if i & 2 else lo[1], hi[2] if i & 4 else lo[2]])
            out.append(self.to_raw(R @ (p - self.origin) + self.origin))
        return np.array(out)

    def face_quads(self):
        """[(face, 4 coins bruts au repos, 4 uv)] pour les faces texturées."""
        lo, hi = self._lo_hi()
        R = self.local_rot()
        res = []
        for fname, uv in self.faces.items():
            if uv is None:
                continue
            n, ud, vd = (np.array(x, float) for x in FACES[fname])
            u1, v1, u2, v2 = uv
            pts, uvs = [], []
            for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.empty(3)
                for ax in range(3):
                    if n[ax] != 0:
                        p[ax] = hi[ax] if n[ax] > 0 else lo[ax]
                    elif ud[ax] != 0:
                        a, b = (lo[ax], hi[ax]) if ud[ax] > 0 else (hi[ax], lo[ax])
                        p[ax] = a + (b - a) * cu
                    else:
                        a, b = (lo[ax], hi[ax]) if vd[ax] > 0 else (hi[ax], lo[ax])
                        p[ax] = a + (b - a) * cv
                pts.append(self.to_raw(R @ (p - self.origin) + self.origin))
                uvs.append((u1 + (u2 - u1) * cu, v1 + (v2 - v1) * cv))
            res.append((fname, pts, uvs))
        return res


def raw_to_view(p):
    """Repère brut (pixels) -> blocs de tools/preview.py (passage par l'espace Blockbench x -> -x)."""
    return np.array([p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])


def mesh(cubes, mats, tex_offset=0, view=None, hidden=()):
    """Quads pour preview.render : (4 coins, 4 uv, glow, index de texture)."""
    view = view or raw_to_view
    out = []
    for c in cubes:
        if c.bone in hidden:
            continue
        M = mats[c.bone]
        for _f, pts, uvs in c.face_quads():
            out.append(([view(apply(M, p)) for p in pts], uvs, c.glow, c.tex + tex_offset))
    return out


# ---------------------------------------------------------------- géométrie Bedrock (lue depuis un chemin)


def box_uv(u, v, size, mirror=False):
    """UV « box » de Blockbench (espace Blockbench) pour un cube de taille size et d'origine UV (u, v)."""
    sx, sy, sz = size
    f = {
        "east": (u, v + sz, u + sz, v + sz + sy),
        "west": (u + sz + sx, v + sz, u + 2 * sz + sx, v + sz + sy),
        "up": (u + sz + sx, v + sz, u + sz, v),
        "down": (u + sz + 2 * sx, v, u + sz + sx, v + sz),
        "south": (u + 2 * sz + sx, v + sz, u + 2 * sz + 2 * sx, v + sz + sy),
        "north": (u + sz, v + sz, u + sz + sx, v + sz + sy),
    }
    if mirror:
        e, w = f["east"], f["west"]
        f["east"] = (w[2], w[1], w[0], w[3])
        f["west"] = (e[2], e[1], e[0], e[3])
        for k in ("north", "south", "up", "down"):
            a = f[k]
            f[k] = (a[2], a[1], a[0], a[3])
    return f


def load_geo(path):
    """(Rig, [Cube]) d'un fichier geo Bedrock (format 1.12+). Les cubes sont exprimés dans l'espace Blockbench (miroir)."""
    with open(path) as fh:
        g = json.load(fh)
    geo = g["minecraft:geometry"][0]
    rig = Rig()
    cubes = []
    for b in geo["bones"]:
        rig.add(b["name"], b.get("parent"), b.get("pivot", [0, 0, 0]), b.get("rotation"), "bedrock")
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            frm = [-(o[0] + s[0]), o[1], o[2]]
            to = [-o[0], o[1] + s[1], o[2] + s[2]]
            r = c.get("rotation", [0, 0, 0])
            piv = c.get("pivot", [0, 0, 0])
            uv = c.get("uv", [0, 0])
            if isinstance(uv, dict):
                faces = {}
                for fn, fd in uv.items():
                    u0, v0 = fd["uv"]
                    us, vs = fd.get("uv_size", [0, 0])
                    faces[fn] = (u0, v0, u0 + us, v0 + vs)
            else:
                faces = box_uv(uv[0], uv[1], s, c.get("mirror", b.get("mirror", False)))
            cube = Cube(b["name"], frm, to, faces, name=b["name"], rotation=[-r[0], -r[1], r[2]],
                        origin=[-piv[0], piv[1], piv[2]], inflate=c.get("inflate", 0.0), space="geo")
            cubes.append(cube)
    return rig, cubes, geo.get("description", {})


# ---------------------------------------------------------------- animations


def _num(a):
    try:
        return float(a)
    except (TypeError, ValueError):
        return 0.0          # expression molang : hors du sous-ensemble lu ici (aucune dans les allures utilisées)


def _vec(x):
    if isinstance(x, dict):
        x = x.get("vector", x.get("post", x.get("pre", [0, 0, 0])))
    if isinstance(x, (int, float, str)):
        v = _num(x)
        return np.array([v, v, v], float)
    return np.array([_num(a) for a in x], float)


def _ease(name, f):
    if not name or name == "linear":
        return f
    if name == "easeInSine":
        return 1 - math.cos(f * math.pi / 2)
    if name == "easeOutSine":
        return math.sin(f * math.pi / 2)
    if name == "easeInOutSine":
        return -(math.cos(math.pi * f) - 1) / 2
    if name == "easeInQuad":
        return f * f
    if name == "easeOutQuad":
        return 1 - (1 - f) * (1 - f)
    if name == "easeInOutQuad":
        return 2 * f * f if f < 0.5 else 1 - (-2 * f + 2) ** 2 / 2
    if name == "step":
        return 0.0
    return f


class Channel:
    """Clés (temps, pre, post, lerp, easing) ; interpolation linéaire / catmullrom / easing GeckoLib."""

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    @staticmethod
    def from_bedrock(v):
        if not isinstance(v, dict) or "vector" in v or "pre" in v or "post" in v:
            if isinstance(v, dict):
                val = _vec(v.get("vector", v.get("post", v.get("pre"))))
            else:
                val = _vec(v)
            return Channel([(0.0, val, val, "linear", None)])
        keys = []
        for t, kv in v.items():
            if isinstance(kv, dict):
                post = _vec(kv["vector"]) if "vector" in kv else _vec(kv.get("post", kv.get("pre")))
                pre = _vec(kv["pre"]) if "pre" in kv else post
                keys.append((float(t), pre, post, kv.get("lerp_mode", "linear"), kv.get("easing")))
            else:
                val = _vec(kv)
                keys.append((float(t), val, val, "linear", None))
        return Channel(keys)

    def sample(self, t):
        k = self.keys
        if t <= k[0][0]:
            return k[0][1] if t < k[0][0] else k[0][2]
        for i in range(len(k) - 1):
            t0, t1 = k[i][0], k[i + 1][0]
            if t0 <= t <= t1:
                f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                a, b = k[i][2], k[i + 1][1]
                if k[i][3] == "catmullrom" or k[i + 1][3] == "catmullrom":
                    p0 = k[i - 1][2] if i > 0 else a
                    p3 = k[i + 2][1] if i + 2 < len(k) else b
                    f2, f3 = f * f, f * f * f
                    return 0.5 * ((2 * a) + (-p0 + b) * f + (2 * p0 - 5 * a + 4 * b - p3) * f2 + (-p0 + 3 * a - 3 * b + p3) * f3)
                f = _ease(k[i + 1][4], f)
                return a + (b - a) * f
        return k[-1][2]


class Animation:
    def __init__(self, name, length, loop, bones):
        self.name = name
        self.length = float(length or 0)
        self.loop = loop
        self.bones = bones          # os -> {"rotation"|"position"|"scale": Channel}

    def channels(self, t):
        if self.length > 0:
            if self.loop is True or self.loop == "loop":
                t = t % self.length
            else:
                t = min(t, self.length)
        out = {}
        for b, chs in self.bones.items():
            r = chs["rotation"].sample(t) if "rotation" in chs else np.zeros(3)
            p = chs["position"].sample(t) if "position" in chs else np.zeros(3)
            s = chs["scale"].sample(t) if "scale" in chs else np.ones(3)
            out[b] = (r, p, s)
        return out

    def key_times(self):
        ts = set()
        for chs in self.bones.values():
            for ch in chs.values():
                for k in ch.keys:
                    ts.add(round(k[0], 4))
        return sorted(t for t in ts if t <= self.length + 1e-6)


def load_bedrock_animations(path):
    with open(path) as fh:
        a = json.load(fh)
    out = {}
    for name, an in a["animations"].items():
        bones = {}
        for b, d in an.get("bones", {}).items():
            bones[b] = {ch: Channel.from_bedrock(v) for ch, v in d.items() if ch in ("rotation", "position", "scale")}
        out[name] = Animation(name, an.get("animation_length", 0), an.get("loop"), bones)
    return out


# ---------------------------------------------------------------- nos .bbmodel (repère brut, sémantique Blockbench)


def load_bbmodel(path_or_dict):
    """(Rig, [Cube], {nom: Animation}, [textures RGBA float], groupes de premier niveau) d'un .bbmodel du repère brut."""
    m = path_or_dict
    if isinstance(m, str):
        with open(m) as fh:
            m = json.load(fh)
    rig = Rig()
    elements = {e["uuid"]: e for e in m["elements"]}
    cubes = []
    tops = []
    uuid_to_name = {}

    def walk(g, parent):
        rig.add(g["name"], parent, g.get("origin", [0, 0, 0]), g.get("rotation", [0, 0, 0]), "bb")
        uuid_to_name[g["uuid"]] = g["name"]
        for ch in g.get("children", []):
            if isinstance(ch, dict):
                walk(ch, g["name"])
            else:
                e = elements[ch]
                faces = {}
                for fn, fd in e["faces"].items():
                    faces[fn] = tuple(fd["uv"]) if fd.get("texture") is not None else None
                tex = next((fd["texture"] for fd in e["faces"].values() if fd.get("texture") is not None), 0)
                cubes.append(Cube(g["name"], e["from"], e["to"], faces, name=e["name"], rotation=e.get("rotation", [0, 0, 0]),
                                  origin=e.get("origin", [0, 0, 0]), inflate=e.get("inflate", 0.0), space="bb", tex=tex))

    for g in m["outliner"]:
        if isinstance(g, dict):
            tops.append(g["name"])
            walk(g, None)
    anims = {}
    for a in m.get("animations", []):
        bones = {}
        for key, an in a.get("animators", {}).items():
            bname = uuid_to_name.get(key, an.get("name"))
            chs = {}
            by = {}
            for k in an["keyframes"]:
                by.setdefault(k["channel"], []).append(k)
            for ch, ks in by.items():
                keys = []
                for k in ks:
                    dp = k["data_points"][0]
                    val = np.array([float(dp[x]) for x in "xyz"])
                    keys.append((float(k["time"]), val, val, "catmullrom" if k.get("interpolation") == "catmullrom" else "linear", None))
                chs[ch] = Channel(keys)
            bones[bname] = chs
        anims[a["name"]] = Animation(a["name"], a.get("length", 0), a.get("loop", "loop") == "loop", bones)
    texs = []
    from PIL import Image
    for t in m.get("textures", []):
        src = t["source"].split(",", 1)[1]
        texs.append(np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA")).astype(float))
    return rig, cubes, anims, texs, tops


# ---------------------------------------------------------------- boîtes orientées (non-traversée)


def obb(corners):
    """Centre, axes (3x3, colonnes), demi-tailles d'un parallélépipède donné par ses 8 coins (ordre de Cube.corners_raw)."""
    c = corners.mean(axis=0)
    ex = corners[1] - corners[0]
    ey = corners[2] - corners[0]
    ez = corners[4] - corners[0]
    axes, half = [], []
    for e in (ex, ey, ez):
        L = np.linalg.norm(e)
        axes.append(e / L if L > 1e-9 else np.array([1.0, 0, 0]))
        half.append(L / 2)
    return c, np.column_stack(axes), np.array(half)


def obb_depth(a, b):
    """Profondeur de pénétration (pixels) de deux boîtes orientées par le théorème des axes séparateurs ; <= 0 : disjointes."""
    ca, Aa, ha = a
    cb, Ab, hb = b
    d = cb - ca
    axes = [Aa[:, i] for i in range(3)] + [Ab[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            x = np.cross(Aa[:, i], Ab[:, j])
            n = np.linalg.norm(x)
            if n > 1e-6:
                axes.append(x / n)
    best = 1e9
    for ax in axes:
        ra = sum(ha[i] * abs(ax @ Aa[:, i]) for i in range(3))
        rb = sum(hb[i] * abs(ax @ Ab[:, i]) for i in range(3))
        ov = ra + rb - abs(d @ ax)
        if ov <= 0:
            return ov
        best = min(best, ov)
    return best


def posed_obb(cube, mats):
    M = mats[cube.bone]
    pts = np.array([apply(M, p) for p in cube.corners_raw()])
    return obb(pts)
