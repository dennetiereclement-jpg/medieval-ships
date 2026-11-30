"""Bibliotheque du GROUPE B (ossements) des decorations necromantiques (1.36.0) : crane geant, crane de dragon,
cage thoracique, main squelettique, monticule d'ossements, colonne vertebrale. Utilisee par
tools/necro/generate_necro_b.py (un seul generateur pour les six decorations).

    import necrolib_b as nb
    m = nb.Model("necro_crane_geant")            # os racine = le nom, atlas du groupe B (4 variantes, meme disposition)
    b = m.bone("crane")                          # os (pivot en blocs)
    m.box(b, "voute", x0, y0, z0, x1, y1, z1, "bone")             # boite alignee, coordonnees en BLOCS
    m.box(b, "orbite", ..., {"all": "bone", "+z": None})           # faces par cle (+x -x +y -y +z -z), None = cachee
    m.rbox(b, "corne", center, size, rot=nb.dir_rot(d), pivot=p)   # boite tournee (angles Blockbench, repere modele)
    nb.crystal(m, pulse, "c0", base, h, w, tilt=(ax, az))           # cristal lumineux (cubes glow*)
    nb.bone_stick(m, b, "femur", p0, p1, d)                         # os long a deux tetes (cubes tournes)
    nb.rock_bed(m, b, seed, cx, cz, rx, rz, n)                      # lit de roches sombres
    m.collide(box); m.light = 9
    m.resolve()                                  # faces cachees retirees, aucune paire coplanaire / parallele < 1/64
    m.export()                                   # bbmodel (models/entity + blockbench), 4 atlas, 4 descripteurs, 4 icones

REPERE : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers le joueur), +x =
droite vue de face. Les boites alignees utilisent des tuiles de materiau de 64 px plaquees a 16 px par bloc, alignees
sur le monde (les boites voisines se raccordent) ; "stretch" etire une image entiere sur la face (face de petit
crane, lueur d'orbite).

OS ANIMES (contrat du rendu Java) : pulse_<n> (ses cubes glow* pulsent : orbites, cristaux), os VIDES fx_<type>_<n>
(soul : orbites, smoke / rise : pres des cristaux), detail (petits cailloux, masque au loin). Les cubes glow* sont
pleine lumiere.

RESOLUTION (zero defaut) : on reprend Model.resolve() de tools/forge/forgelib_deco.py (faces entierement cachees
retirees, faces paralleles a moins de 1/64 ecartees de 1/32) ; les boites TOURNEES n'y participent pas : elles ont
toujours une inclinaison sur deux axes (aucune face parallele aux faces alignees) et des sections qui different
d'au moins 1/32 dans un meme groupe.

AUDIT (audit()) : methode de tools/forge/forge_audit.py / tools/doors/door_audit_large.py sur le .bbmodel exporte et
chacun des 4 atlas : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux sens), cubes < 1/64, texels
alpha differents de 0 / 255 (atlas entier) et faces solides sur des texels transparents, trous parasites (vues
orthographiques face, dos, 3/4), boites hors limites, contrat des os (fx_* vides, pulse_* = cubes glow* seulement).
"""
import base64
import json
import math
import os
import random
import sys
import uuid as _uuid

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "forge"))
sys.path.insert(0, os.path.join(TOOLS, "doors"))
import forgelib_deco as fd  # noqa: E402
import forge_audit as FA  # noqa: E402
import door_audit_large as DA  # noqa: E402
import preview as pv  # noqa: E402

ROOT = os.path.abspath(os.path.join(TOOLS, ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "necro_out")
REF = os.path.join(SCRATCH, "necro_ref/necro.png")
TEX = 512
PPB = 16
MIN_TH = 1.0 / 32
VARIANTS = ("necrotique", "sang", "impie", "spectral")
GROUP = "b"
S = np.diag([-1.0, 1.0, -1.0])
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# ---------------------------------------------------------------- palettes (relevees sur necro.png)
# bone / rock : zones neutres teintees par variante ; moss : mousse / sang seche / bave toxique / givre ;
# magic : cristaux, orbites, veines (base, clair, sombre, coeur).
PALETTES = {
    "necrotique": dict(
        bone=(rgb("c9b596"), rgb("e4d6b8"), rgb("8a7658")), rock=(rgb("3c3842"), rgb("5c5664"), rgb("1f1c24")),
        moss=(rgb("5f7f26"), rgb("8aa83a"), rgb("34481a")), stain=None,
        magic=(rgb("8a34f0"), rgb("c88cff"), rgb("44108a"), rgb("f2e0ff")), socket=rgb("170c22")),
    "sang": dict(
        bone=(rgb("c2a688"), rgb("dcc4a6"), rgb("82644a")), rock=(rgb("3c3232"), rgb("5c4c4a"), rgb("201818")),
        moss=(rgb("5e1612"), rgb("8a241c"), rgb("320a08")), stain=(rgb("6a1a14"), 0.55),
        magic=(rgb("d81c22"), rgb("ff7864"), rgb("6c060a"), rgb("ffd8c8")), socket=rgb("1e0808")),
    "impie": dict(
        bone=(rgb("c4bc8e"), rgb("ded8aa"), rgb("7e7650")), rock=(rgb("343a32"), rgb("525a4c"), rgb("1a1e18")),
        moss=(rgb("86ae1c"), rgb("b4d83a"), rgb("4a640c")), stain=(rgb("7a8a2a"), 0.35),
        magic=(rgb("2ed04c"), rgb("9cff88"), rgb("0a6a1e"), rgb("e2ffd2")), socket=rgb("0c160a")),
    "spectral": dict(
        bone=(rgb("c4c8c6"), rgb("e2eaec"), rgb("7e8890")), rock=(rgb("323a44"), rgb("505c6a"), rgb("181e26")),
        moss=(rgb("a6d4e2"), rgb("e2f6fc"), rgb("6a98ac")), stain=(rgb("dff4ff"), 0.45),
        magic=(rgb("22c8e2"), rgb("a2f6ff"), rgb("0a5a7c"), rgb("e8ffff")), socket=rgb("08121c")),
}


# ---------------------------------------------------------------- peintres (p = fd.Painter)
def _blobs(p, n, rmin, rmax, col, k, bias_top=0.0):
    for _ in range(n):
        cx, cy = p.rng.uniform(0, p.w), p.rng.uniform(0, p.h) * (1 - bias_top)
        r = p.rng.uniform(rmin, rmax)
        for j in range(int(cy - r - 1), int(cy + r + 2)):
            for i in range(int(cx - r - 1), int(cx + r + 2)):
                ii, jj = i % p.w, j
                if 0 <= jj < p.h and math.hypot(i + 0.5 - cx, (j + 0.5 - cy) * 1.2) < r * (0.75 + 0.35 * p.rng.random()):
                    p.put(ii, jj, mix(p.get(ii, jj), col, k))


def _walk(p, n, length, col, core=None, k=1.0):
    for _ in range(n):
        x, y = p.rng.randrange(p.w), p.rng.randrange(p.h)
        dx = p.rng.choice((-1, 1))
        for s in range(length):
            p.put(x % p.w, y % p.h, mix(p.get(x % p.w, y % p.h), col, k))
            if core and s % 3 == 1:
                p.put(x % p.w, y % p.h, core)
            if p.rng.random() < 0.55:
                y += 1
            else:
                x += dx
            if p.rng.random() < 0.12:
                dx = -dx


def p_bone(pal, extra=None):
    """Os a blocs : cellules 4 x 4 decalees (briques d'os), arete haute eclairee, joints sombres, fissures."""
    b, bl, bd = pal["bone"]

    def paint(p):
        p.cells(b, bl, bd, 8, 6, 10, 0.3, 0.32, True)
        for _ in range(p.w * p.h // 24):     # grain de l'os
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            p.put(i, j, mix(p.get(i, j), bl if p.rng.random() < 0.5 else bd, 0.25))
        _walk(p, 5, 7, bd, k=0.5)
        if pal["stain"]:
            col, k = pal["stain"]
            _blobs(p, 9, 0.8, 2.6, col, k)
            if col[0] > 200:      # givre : points clairs
                for _ in range(40):
                    p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), mix(col, (255, 255, 255), 0.4))
        if extra:
            extra(p)
    return paint


def p_bone_moss(pal):
    m, ml, md = pal["moss"]

    def extra(p):
        _blobs(p, 14, 2.0, 5.5, m, 0.9)
        _walk(p, 6, 12, md, k=0.9)
        for _ in range(60):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            c = p.get(i, j)
            if abs(c[1] - m[1]) < 30 and abs(c[0] - m[0]) < 30:
                p.put(i, j, p.jit(ml if p.rng.random() < 0.5 else md, 6))
    return p_bone(pal, extra)


def p_bone_vein(pal):
    g, gl, gd, gc = pal["magic"]

    def extra(p):
        _walk(p, 4, 18, gd, core=g, k=1.0)
        _walk(p, 3, 10, g, core=gl, k=1.0)
    return p_bone(pal, extra)


def p_bone_dark(pal):
    b, bl, bd = pal["bone"]
    return lambda p: p.cells(shade(b, 0.6), shade(bl, 0.62), shade(bd, 0.52), 8, 6, 6, 0.25, 0.3, True)


def p_rock(pal, extra=None):
    r, rl, rd = pal["rock"]

    def paint(p):
        p.cells(r, rl, rd, 8, 8, 8, 0.35, 0.5, True)
        for _ in range(p.w * p.h // 30):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            p.put(i, j, mix(p.get(i, j), rl if p.rng.random() < 0.5 else rd, 0.5))
        if extra:
            extra(p)
    return paint


def p_rock_moss(pal):
    m, ml, md = pal["moss"]

    def extra(p):
        _blobs(p, 10, 1.5, 4.5, m, 0.85)
        for _ in range(50):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            if abs(p.get(i, j)[1] - m[1]) < 25:
                p.put(i, j, ml if p.rng.random() < 0.5 else md)
    return p_rock(pal, extra)


def p_rock_vein(pal):
    g, gl, gd, gc = pal["magic"]

    def extra(p):
        _walk(p, 5, 14, gd, core=g, k=1.0)
        _walk(p, 3, 8, g, core=gl, k=1.0)
    return p_rock(pal, extra)


def p_socket(pal):
    c = pal["socket"]
    return lambda p: p.rect(0, p.w, 0, p.h, c, 3)


def p_moss(pal):
    m, ml, md = pal["moss"]
    return lambda p: p.cells(m, ml, md, 2, 2, 10, 0.4, 0.4, True)


def p_glow_eye(pal):
    g, gl, gd, gc = pal["magic"]

    def paint(p):
        for j in range(p.h):
            for i in range(p.w):
                d = math.hypot((i + 0.5 - p.w / 2) / (p.w / 2), (j + 0.5 - p.h / 2) / (p.h / 2))
                c = gc if d < 0.3 else gl if d < 0.55 else g if d < 0.85 else gd
                p.put(i, j, p.jit(c, 4))
    return paint


def p_crystal(pal, light=0.0):
    g, gl, gd, gc = pal["magic"]
    base = mix(g, gl, light)

    def paint(p):
        for i in range(p.w):
            band = (i // 4) % 4
            k = (0.0, 0.35, -0.3, 0.15)[band]
            col = mix(base, gl, k) if k > 0 else mix(base, gd, -k)
            for j in range(p.h):
                c = col
                if i % 4 == 0:
                    c = mix(col, gc, 0.45)
                if (i * 7 + j * 3) % 23 == 0:
                    c = gc
                p.put(i, j, p.jit(c, 5))
    return paint


def p_core(pal):
    g, gl, gd, gc = pal["magic"]
    return lambda p: p.cells(mix(gl, gc, 0.5), gc, gl, 2, 2, 6, 0.4, 0.3)


def p_skull_face(pal):
    """Face de petit crane (16 x 16, etiree) : os, deux orbites, nez, rangee de dents."""
    b, bl, bd = pal["bone"]
    s = pal["socket"]

    def paint(p):
        p.cells(b, bl, bd, 4, 4, 6, 0.3, 0.3)
        for (i0, i1) in ((3, 7), (9, 13)):
            p.rect(i0, i1, 5, 9, s, 2)
            p.rect(i0, i1, 4, 5, shade(b, 0.8))
        p.rect(7, 9, 9, 11, s, 2)
        p.rect(3, 13, 12, 13, shade(bd, 0.9))
        for i in range(3, 13):
            p.put(i, 13, bl if i % 2 else s)
            p.put(i, 14, b if i % 2 else shade(bd, 0.8))
        for i in range(16):
            p.put(i, 15, shade(bd, 0.9))
    return paint


def materials(pal):
    """Liste ORDONNEE (nom, largeur, hauteur, peintre, mode) : meme disposition pour les 4 variantes."""
    return [
        ("bone", 64, 64, p_bone(pal), "tile"),
        ("bone_moss", 64, 64, p_bone_moss(pal), "tile"),
        ("bone_vein", 64, 64, p_bone_vein(pal), "tile"),
        ("rock", 64, 64, p_rock(pal), "tile"),
        ("rock_moss", 64, 64, p_rock_moss(pal), "tile"),
        ("rock_vein", 64, 64, p_rock_vein(pal), "tile"),
        ("bone_dark", 64, 64, p_bone_dark(pal), "tile"),
        ("moss", 64, 64, p_moss(pal), "tile"),
        ("glow_crystal", 32, 32, p_crystal(pal, 0.0), "tile"),
        ("glow_crystal_l", 32, 32, p_crystal(pal, 0.45), "tile"),
        ("glow_core", 32, 32, p_core(pal), "tile"),
        ("socket", 32, 32, p_socket(pal), "tile"),
        ("glow_eye", 16, 16, p_glow_eye(pal), "stretch"),
        ("skull_face", 16, 16, p_skull_face(pal), "stretch"),
    ]


MODES = {name: mode for name, w, h, pt, mode in materials(PALETTES["necrotique"])}


class Atlas:
    def __init__(self, variant):
        pal = PALETTES[variant]
        self.size = TEX
        self.arr = np.zeros((TEX, TEX, 4), np.uint8)
        self.regions = {}
        x = y = row = 0
        for i, (name, w, h, painter, mode) in enumerate(materials(pal)):
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            self.arr[y:y + h, x:x + w, 3] = 255
            painter(fd.Painter(self.arr, x, y, w, h, 101 + i * 37))
            x += w
            row = max(row, h)
        self.used_h = y + row

    def png(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(self.arr, "RGBA").save(path)
        with open(path, "rb") as f:
            return f.read()


# ---------------------------------------------------------------- rotations (angles Blockbench du .bbmodel)
def rot_zyx(rot):
    return pv.rot_zyx(rot)


def xf(p, pivot, rot):
    """Point p (repere modele, blocs) apres la rotation `rot` (angles bbmodel) autour de pivot."""
    p, o = np.array(p, float), np.array(pivot, float)
    if rot is None:
        return p
    return o + S @ rot_zyx(rot) @ S @ (p - o)


def _safe(c):
    for k in (0.0, 90.0, 180.0, -90.0, -180.0):
        if abs(c - k) < 2.5:
            return c + (3.0 if c >= k else -3.0)
    return c


def dir_rot(d, roll=6.0):
    """Angles bbmodel qui couchent l'axe x local d'une boite selon la direction d (repere modele) ; roll autour de
    cet axe (jamais nul : aucune face ne reste parallele aux faces alignees)."""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    b = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
    c = math.degrees(math.atan2(d[1], -d[0]))
    if abs(roll) < 2.5:
        roll = 6.0
    return (roll, b, _safe(c))


def tilt_rot(ax, az, ay=0.0):
    """Inclinaison d'un objet vertical : ax autour de x (vers +z si > 0), az autour de z (vers -x si > 0) en degres
    (repere modele), torsion ay autour de y ; au moins 3 degres sur x et z."""
    ax = ax if abs(ax) >= 3 else (3.0 if ax >= 0 else -3.0)
    az = az if abs(az) >= 3 else (3.0 if az >= 0 else -3.0)
    return (-ax, ay, -az)


# ---------------------------------------------------------------- modele
class Box(fd.Box):
    def __init__(self, bone, name, lo, hi, faces, rot=None, pivot=None):
        super().__init__(bone, name, lo, hi, faces)
        self.rot = None if rot is None else tuple(float(v) for v in rot)
        self.pivot = None if pivot is None else np.array(pivot, float)
        if self.rot is not None:
            self.cover = False


class Model(fd.Model):
    def __init__(self, name):
        self.name = name
        self.atlases = {v: Atlas(v) for v in VARIANTS}
        self.atlas = self.atlases["necrotique"]
        self.root = fd.Bone(name)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self.light = 0
        self.bounds = ((-4, 0, -3), (4, 5, 3))
        self.icon_view = None
        self._n = {}

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return fd.Bone(name, pivot, parent or self.root)

    def uniq(self, prefix):
        k = self._n.get(prefix, 0)
        self._n[prefix] = k + 1
        return "%s_%d" % (prefix, k)

    def _faces(self, mat):
        if isinstance(mat, str):
            mat = {"all": mat}
        faces = {}
        for k in fd.KEYS:
            mm = mat.get(k, mat.get("all"))
            faces[k] = None if mm is None else (mm, MODES[mm])
        return faces

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, pivot=None):
        lo = (min(x0, x1), min(y0, y1), min(z0, z1))
        hi = (max(x0, x1), max(y0, y1), max(z0, z1))
        if min(hi[k] - lo[k] for k in range(3)) < MIN_TH - 1e-9:
            raise ValueError("%s trop fin: %s %s" % (name, lo, hi))
        if rot is not None and pivot is None:
            pivot = tuple((lo[k] + hi[k]) / 2 for k in range(3))
        b = Box(bone, name, lo, hi, self._faces(mat), rot, pivot)
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, rot=None, pivot=None):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot=rot, pivot=pivot)

    def rbox(self, bone, name, c, s, mat, rot, pivot=None):
        return self.cbox(bone, name, c, s, mat, rot=rot, pivot=pivot if pivot is not None else c)

    def collide(self, box):
        x0, y0, z0, x1, y1, z1 = box
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    # ------------------------------------------------------------ resolution : seules les boites alignees
    def face_list(self, boxes=None, drawn_only=True):
        bs = [b for b in (self.boxes if boxes is None else boxes) if b.rot is None]
        return fd.Model.face_list(self, bs, drawn_only)

    def _cull(self):
        n = 0
        cov = [b for b in self.boxes if b.cover]
        e = 1e-7
        for b in self.boxes:
            b.culled = set()
            if b.rot is not None:
                continue
            for key in fd.KEYS:
                if b.faces[key] is None:
                    continue
                k, s = fd._axis(key)
                p = b.hi[k] if s > 0 else b.lo[k]
                lo, hi = b.lo.copy(), b.hi.copy()
                lo[k] = hi[k] = p
                for c in cov:
                    if c is b:
                        continue
                    if all(c.lo[j] - e <= lo[j] and hi[j] <= c.hi[j] + e for j in range(3)):
                        b.culled.add(key)
                        n += 1
                        break
        return n

    def resolve(self, passes=60, verbose=False):
        return fd.Model.resolve(self, fixed=(), passes=passes, verbose=verbose)

    # ------------------------------------------------------------ export
    def to_bbmodel(self, variant="necrotique"):
        png_rel = "textures/entity/necro_%s_%s.png" % (GROUP, variant)
        with open(os.path.join(ASSETS, png_rel), "rb") as f:
            png = f.read()
        elements = []
        self._uid = 0

        def bb(p):
            return [round(-p[0] * 16, 4), round(p[1] * 16, 4), round(-p[2] * 16, 4)]

        def group(bone):
            children = []
            for b in bone.boxes:
                frm = [round(-b.hi[0] * 16, 4), round(b.lo[1] * 16, 4), round(-b.hi[2] * 16, 4)]
                to = [round(-b.lo[0] * 16, 4), round(b.hi[1] * 16, 4), round(-b.lo[2] * 16, 4)]
                faces = {}
                for key in fd.KEYS:
                    if b.faces[key] is None or key in b.culled:
                        faces[fd.FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    else:
                        faces[fd.FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                u = self._uuid()
                c = (b.lo + b.hi) / 2 if b.rot is None else b.pivot
                el = {"name": b.name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
                      "allow_mirror_modeling": True, "from": frm, "to": to, "autouv": 0, "color": 0,
                      "origin": bb(c), "faces": faces, "type": "cube", "uuid": u}
                if b.rot is not None:
                    el["rotation"] = [round(v, 3) for v in b.rot]
                elements.append(el)
                children.append(u)
            for ch in bone.children:
                children.append(group(ch))
            return {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": self._uuid(), "export": True,
                    "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                    "children": children}

        outliner = [group(self.root)]
        tname = "necro_%s_%s.png" % (GROUP, variant)
        texture = {"path": "", "name": tname, "folder": "entity", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": self._uuid(),
                   "relative_path": "../src/main/resources/assets/medievalships/" + png_rel,
                   "source": "data:image/png;base64," + base64.b64encode(png).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.name,
                "model_identifier": self.name, "visible_box": [10, 8, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}

    def export(self, write=True):
        """Ecrit les 4 atlas du groupe, le .bbmodel (assets + blockbench), 4 descripteurs et 4 icones."""
        for v, a in self.atlases.items():
            a.png(os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v)))
        model = self.to_bbmodel()
        ext = model_extent(model)
        if write:
            for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % self.name),
                      os.path.join(ROOT, "blockbench/%s.bbmodel" % self.name)):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    if "resources" in p:
                        json.dump(model, f, separators=(",", ":"))
                    else:
                        json.dump(model, f, indent=1)
            for v in VARIANTS:
                data = {"model": "models/entity/%s.bbmodel" % self.name,
                        "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                        "decor": None,
                        "extent": [round(float(x), 3) for x in ext],
                        "colliders": [[round(float(x), 3) for x in c] for c in self.colliders],
                        "light": int(max(0, min(15, self.light))),
                        "variant": v, "group": GROUP}
                path = os.path.join(ASSETS, "necro/%s_%s.json" % (self.name, v))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    json.dump(data, f, indent=1)
                make_icon(model, self.atlases[v].arr, os.path.join(ASSETS, "textures/item/%s_%s.png" % (self.name, v)),
                          self.icon_view)
        print("%s: %d cubes, extent %s, %d colliders, light %d" % (self.name, len(model["elements"]),
                                                                   ["%.2f" % x for x in ext], len(self.colliders), self.light))
        return model


def model_extent(model, pad=0.05):
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    return (lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad)


# ---------------------------------------------------------------- briques de modelisation
def crystal(m, bone, name, base, h, w, tilt=(0.0, 0.0), twist=0.0, mats=("glow_crystal", "glow_crystal_l", "glow_core")):
    """Cristal lumineux pointu : fut w x w, epaulement 0.68 w, pointe 0.36 w ; incline (ax, az) autour de sa base.
    Le pied s'enfonce de 0.1 sous `base` (dans la roche). Renvoie la position (repere modele) de la pointe."""
    x, y, z = base
    rot = tilt_rot(tilt[0], tilt[1], twist)
    # le coin le plus bas du pied reste au-dessus du sol (y >= 0.01)
    low = min(xf((x + sx * w / 2, y - 0.06, z + sz * w / 2), (x, y, z), rot)[1] for sx in (-1, 1) for sz in (-1, 1))
    if low < 0.01:
        y += 0.01 - low
    piv = (x, y, z)
    t0 = y + h * 0.66
    m.box(bone, "glow_%s_fut" % name, x - w / 2, y - 0.06, z - w / 2, x + w / 2, t0, z + w / 2,
          {"all": mats[0], "-y": None}, rot=rot, pivot=piv)
    w2 = w * 0.68
    t1 = y + h * 0.86
    m.box(bone, "glow_%s_epaule" % name, x - w2 / 2, t0 - 0.06, z - w2 / 2, x + w2 / 2, t1, z + w2 / 2,
          {"all": mats[1], "-y": None}, rot=rot, pivot=piv)
    w3 = max(MIN_TH * 2, w * 0.36)
    m.box(bone, "glow_%s_pointe" % name, x - w3 / 2, t1 - 0.05, z - w3 / 2, x + w3 / 2, y + h, z + w3 / 2,
          {"all": mats[2], "-y": None}, rot=rot, pivot=piv)
    return xf((x, y + h, z), piv, rot)


def cluster(m, bone, prefix, cx, y, cz, specs):
    """Amas de cristaux : specs = [(dx, dz, h, w, ax, az), ...] relatifs a (cx, cz). Chaque cristal penche vers
    l'exterieur de l'amas (ax du signe de dz, az du signe oppose a dx) : les interstices s'ouvrent vers le haut ;
    deux pieds voisins se recouvrent (>= 0.06) ou s'ecartent (>= 0.16), sinon avertissement."""
    tips = []
    for k, (dx, dz, h, w, ax, az) in enumerate(specs):
        if abs(dz) > 1e-6:
            ax = abs(ax) * (1 if dz > 0 else -1)
        if abs(dx) > 1e-6:
            az = -abs(az) * (1 if dx > 0 else -1)
        tips.append(crystal(m, bone, "%s%d" % (prefix, k), (cx + dx, y, cz + dz), h, w, (ax, az), twist=17 * k + 5))
    for i in range(len(specs)):
        for j in range(i + 1, len(specs)):
            a, b = specs[i], specs[j]
            gap = max(abs(a[0] - b[0]), abs(a[1] - b[1])) - (a[3] + b[3]) / 2
            if -0.06 < gap < 0.16:
                print("   avertissement amas %s: pieds %d/%d ecart %.3f" % (prefix, i, j, gap))
    return tips


def bone_stick(m, bone, name, p0, p1, d=0.16, mat="bone", roll=8.0, knob=1.0):
    """Os long (femur) de p0 a p1 : fut de section d, deux tetes doubles a chaque bout (cubes tournes)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    c = (p0 + p1) / 2
    L = float(np.linalg.norm(p1 - p0))
    rot = dir_rot(p1 - p0, roll)
    m.box(m_bone(bone), name + "_fut", c[0] - L / 2 + 0.08, c[1] - d / 2, c[2] - d / 2, c[0] + L / 2 - 0.08,
          c[1] + d / 2, c[2] + d / 2, mat, rot=rot, pivot=c)
    k = knob
    for s in (-1, 1):
        e = c[0] + s * L / 2
        # deux tetes : sections et longueurs differentes (aucune face parallele a moins de 1/32)
        for j, (zc, ln, hy, wz) in enumerate(((0.07 * k, 0.26 * k, 0.12 * k, 0.17 * k), (-0.07 * k, 0.21 * k, 0.15 * k, 0.15 * k))):
            x0, x1 = (e - ln, e + 0.02) if s > 0 else (e - 0.02, e + ln)
            if j == 1:
                x0, x1 = (x0 + 0.04, x1 + 0.04) if s > 0 else (x0 - 0.04, x1 - 0.04)
            m.box(bone, "%s_tete%d%d" % (name, (s + 1) // 2, j), x0, c[1] - hy, c[2] + zc - wz / 2, x1, c[1] + hy,
                  c[2] + zc + wz / 2, mat, rot=rot, pivot=c)
    return c


def m_bone(b):
    return b


def rock_bed(m, bone, seed, cx, cz, rx, rz, n=26, hmin=0.12, hmax=0.42, smin=0.32, smax=0.7, slab=True,
             mats=("rock", "rock", "rock_moss", "rock_vein"), avoid=(), slab_h=0.1):
    """Lit de roches sombres : une dalle basse (ellipse en 3 bandes) et n blocs aleatoires (grille de 1/16) sur
    l'ellipse (cx, cz, rx, rz) ; `avoid` = boites (x0, z0, x1, z1) ou ne pas poser de bloc."""
    rng = random.Random(seed)
    q = 1.0 / 16

    def g(v):
        return round(v / q) * q
    if slab:
        # dalle basse en croix (empreinte ~ ellipse), hauteurs differentes (aucun dessus coplanaire)
        for k, (fx, fz) in enumerate(((1.0, 0.62), (0.78, 0.88), (0.46, 1.0))):
            m.box(bone, m.uniq("dalle"), g(cx - rx * fx), 0.0, g(cz - rz * fz), g(cx + rx * fx), slab_h + 0.03 * k,
                  g(cz + rz * fz), {"all": "rock", "-y": None})
    placed = 0
    tries = 0
    while placed < n and tries < n * 30:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.15, 1.0))
        x, z = cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)
        sx, sz = rng.uniform(smin, smax), rng.uniform(smin, smax)
        if any(ax0 - sx / 2 < x < ax1 + sx / 2 and az0 - sz / 2 < z < az1 + sz / 2 for ax0, az0, ax1, az1 in avoid):
            continue
        h = rng.uniform(hmin, hmax) * (1.25 - 0.6 * r)
        mat = mats[rng.randrange(len(mats))]
        m.box(bone, m.uniq("roche"), g(x - sx / 2), 0.0, g(z - sz / 2), g(x + sx / 2), max(slab_h + 0.12, g(h + 0.06)),
              g(z + sz / 2), {"all": mat, "-y": None})
        placed += 1


# ---------------------------------------------------------------- rendus
def quads_of(model, hide=()):
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in DA.faces_of(model) if not any(h in f["chain"] for h in hide)]


def render_rgba(quads, tex, W, H, eye, target, fov=None, ortho=None):
    """pv.render + masque de couverture (alpha) : pour les icones et les planches."""
    img = np.asarray(pv.render(quads, tex, W, H, eye, target, fov=fov, ortho=ortho, bg=(255, 0, 255))).copy()
    img2 = np.asarray(pv.render(quads, tex, W, H, eye, target, fov=fov, ortho=ortho, bg=(0, 255, 0)))
    mask = ~((img == (255, 0, 255)).all(-1) & (img2 == (0, 255, 0)).all(-1))
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = img
    out[..., 3] = mask * 255
    return out


def cam_for(model, view=None, dist=1.0):
    """Camera 3/4 avant gauche legerement plongeante (comme l'image de reference), cadree sur le modele."""
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    R = float(np.linalg.norm(hi - lo)) / 2
    d = np.array(view or (-0.42, 0.38, 0.82), float)
    d /= np.linalg.norm(d)
    return dict(eye=tuple(c + d * R * 3.1 * dist), target=tuple(c), fov=27.0)


def make_icon(model, tex, path, view=None):
    """Icone 16 x 16 : rendu 3/4 a 128 px reduit par moyenne des pixels couverts, alpha 0 / 255, liseré sombre."""
    cam = cam_for(model, view, 0.93)
    big = render_rgba(quads_of(model, hide=("detail",)), tex.astype(float), 128, 128, **cam)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = big[j * 8:(j + 1) * 8, i * 8:(i + 1) * 8]
            msk = blk[..., 3] > 0
            if msk.mean() >= 0.34:
                col = blk[..., :3][msk].astype(float)
                # pixels lumineux favorises (cristaux lisibles a 16 px)
                lum = col.sum(1)
                wts = 1.0 + (lum > np.percentile(lum, 70)) * 1.5
                out[j, i, :3] = np.clip((col * wts[:, None]).sum(0) / wts.sum() * 1.08, 0, 255)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = a & ~(np.pad(a, 1)[2:, 1:-1] & np.pad(a, 1)[:-2, 1:-1] & np.pad(a, 1)[1:-1, 2:] & np.pad(a, 1)[1:-1, :-2])
    out[edge, :3] = (out[edge, :3] * 0.6).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)


REF_CELLS = {"necro_crane_geant": (412, 215, 684, 382), "necro_crane_dragon": (684, 215, 1006, 382),
             "necro_cage_thoracique": (1006, 215, 1328, 382), "necro_main_squelettique": (1328, 215, 1672, 382),
             "necro_monticule_ossements": (0, 420, 316, 572), "necro_colonne_vertebrale": (316, 420, 620, 572)}


def planche(model, name, out, title=""):
    """Reference (case de necro.png) + les 4 variantes cote a cote (camera 3/4) + vues face / dos / dessus."""
    W, H = 420, 300
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    ref = ref.resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
    q = quads_of(model)
    cam = cam_for(model)
    tiles = [("reference", ref)]
    for v in VARIANTS:
        tex = np.array(Image.open(os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))).convert("RGBA")).astype(float)
        tiles.append((v, pv.render(q, tex, W, H, bg=(22, 20, 26), **cam)))
    tex = np.array(Image.open(os.path.join(ASSETS, "textures/entity/necro_%s_necrotique.png" % GROUP)).convert("RGBA")).astype(float)
    row2 = [("face", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.0, 0.18, 1.0)))),
            ("3/4 droite", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.7, 0.4, 0.6)))),
            ("dos", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.35, 0.35, -0.87)))),
            ("dessus", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.0, 1.0, 0.25))))]
    cw = max(ref.width, W)
    sheet = Image.new("RGB", (cw + 4 * (W + 6) + 6, 2 * (H + 22) + 30), (14, 13, 16))
    dr = ImageDraw.Draw(sheet)
    dr.text((8, 8), title or name, fill=(240, 230, 200))
    x = 0
    for k, (t, im) in enumerate(tiles):
        sheet.paste(im, (x, 30 + 20))
        dr.text((x + 6, 34), t, fill=(235, 225, 200))
        x += (cw if k == 0 else W) + 6
    x = cw + 6
    for t, im in row2:
        sheet.paste(im, (x, 30 + H + 42))
        dr.text((x + 6, 30 + H + 26), t + " (necrotique)", fill=(235, 225, 200))
        x += W + 6
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    return out


# ---------------------------------------------------------------- audit
def bones_of(model):
    return FA.bone_names(model)


def contract(model):
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    for g in bones_of(model):
        n = g["name"]
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or any(isinstance(c, dict) for c in g["children"]):
                probs.append("os fx non vide: " + n)
            if not any(n.startswith("fx_%s_" % t) for t in ("soul", "smoke", "rise", "drip", "spore")):
                probs.append("type fx inconnu: " + n)
        if n.startswith("pulse_"):
            if not cubes:
                probs.append("os pulse vide: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
    return probs


def audit(model, texs, bounds, verbose=True, dump=None, ppb=48):
    """texs = {variante: tableau RGBA}. Renvoie le rapport (cle 'defects' = total, doit valoir 0)."""
    rep = {}
    fs = DA.faces_of(model)
    prs = DA.parallel_pairs(fs)
    rep["coplanar"] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
    rep["thin"] = DA.thin_cubes(model)
    rep["alpha"] = {}
    rep["alpha_tex"] = {}
    for v, tex in texs.items():
        rep["alpha"][v] = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        rep["alpha_tex"][v] = int(((a != 0) & (a != 255)).sum())
    solid = [f for f in fs if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    h, ops = FA.holes(solid, texs["necrotique"], ppb, dump)
    rep["holes"], rep["openings"] = h, ops
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    rep["bounds_ok"] = bool(np.all(lo >= np.array(bounds[0]) - 1e-4) and np.all(hi <= np.array(bounds[1]) + 1e-4))
    rep["contract"] = contract(model)
    rep["cubes"] = len(model["elements"])
    rep["defects"] = (len(rep["coplanar"]) + len(rep["thin"]) + sum(len(v) for v in rep["alpha"].values()) +
                      sum(rep["alpha_tex"].values()) + sum(h.values()) + (0 if rep["bounds_ok"] else 1) +
                      len(rep["contract"]))
    if verbose:
        print("  AUDIT cubes=%d coplanaires=%d minces=%d alpha_faces=%s alpha_texels=%s trous=%s bornes=%s ok=%s contrat=%s"
              % (rep["cubes"], len(rep["coplanar"]), len(rep["thin"]), {k: len(v) for k, v in rep["alpha"].items()},
                 rep["alpha_tex"], h, rep["bounds"], rep["bounds_ok"], rep["contract"]))
        for p in rep["coplanar"][:12]:
            print("     coplanaire %s.%s ~ %s.%s d=%.4fpx" % p)
        for vname, o in ops.items():
            if o:
                print("     ouvertures %s: %s" % (vname, o[:6]))
        print("  AUDIT DEFAUTS = %d" % rep["defects"])
    return rep


def hole_culprits(model, tex, ppb=48, margin=0.08):
    """Pour chaque trou parasite (vues de l'audit) : les cubes dont la silhouette passe a moins de `margin` du trou
    (aide au reglage, imprime)."""
    fs = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    k = max(1, int(round(ppb / 32)))
    out = {}
    for view, d in FA.VIEW_DIRS.items():
        cov, frame = FA.coverage(fs, tex, d, ppb)
        enc = DA.enclosed(cov)
        thick = FA.erode(enc, k)
        _, r, u = FA.view_basis(d)
        for comp in FA.components(enc):
            area = len(comp) / ppb ** 2
            if not (area < FA.HOLE_AREA or not thick[comp[:, 0], comp[:, 1]].any()):
                continue
            j, i = comp.mean(0)
            U, V = frame[0] + i / ppb, frame[1] - j / ppb
            names = set()
            for f in fs:
                X, Y = f["corners"] @ r, f["corners"] @ u
                if X.min() - margin <= U <= X.max() + margin and Y.min() - margin <= V <= Y.max() + margin:
                    names.add(f["el"])
            out.setdefault(view, []).append((round(area, 4), round(U, 2), round(V, 2), sorted(names)))
    for v, lst in out.items():
        for a in lst:
            print("   TROU %s aire=%.4f (%.2f, %.2f): %s" % (v, a[0], a[1], a[2], a[3][:14]))
    return out
