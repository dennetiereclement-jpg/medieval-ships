"""Library of the necromantic decorations, GROUP A (crystals & magic), 1.36.0.

tools/necro/generate_necro_a.py builds the eight models of the group with it:
    necro_cristal_geant, necro_amas_cristaux, necro_cristaux_flottants, necro_obelisque, necro_fissure,
    necro_champignons, necro_plante, necro_oeufs

    import necrolib_a as na
    m = na.NecroA("necro_x")                      # own Forge-like builder on the shared group atlas
    p = m.bone("pulse_0")                         # glow* cubes of a pulse_* bone pulse in brightness
    m.crystal(p, "main", base, axis, length, w)   # faceted crystal (prism turned about its axis + stepped tip)
    m.rock(m.root, "rock", x, z, w, h, d)         # beveled rubble block
    m.fx("fx_soul_0", (x, y, z))                  # empty bone = particle emitter (colour of the variant)
    m.collide(lo, hi)
    m.finish(box=..., light=6)                    # cull + resolve, .bbmodel x2, 4 descriptors, 4 icons

THE ATLAS (256 x 256, four versions of the SAME layout, one per variant):
    textures/entity/necro_a_<necrotique|sang|impie|spectral>.png
Neutral zones (rock, bricks, roots, stems) are tinted per variant (violet dust, blood, green moss, frost); magic
zones (crystals, energy, runes, caps, eggs, hearts, drips) change colour. Every texel is opaque (alpha 255).

COORDINATES (as the tents): blocks, origin = centre of the anchor block, y = 0 = top of the ground, +z = the
front (towards the player), +x = right seen from the front. 16 px per block for tiled materials; crystals, rocks
and eggs use whole pictures ("pic") so their beveled / glowing edges sit on the cube edges.

ANIMATED BONES (contract with the Java renderer): float_<n> (levitation: bobs and turns about y round the bone
origin), spin_<n> (slow turn about y), pulse_<n> (its glow* cubes pulse), empty fx_<type>_<n> (particles at the
bone origin: fx_rise, fx_smoke, fx_spore, fx_soul), detail (hidden far away). Cubes named glow* are full bright.

QUALITY: audit() = tools/forge/forge_audit.py (coplanar / near parallel faces < 1/64 in both directions, thin
cubes, alpha, parasitic holes, bounds, fx bones empty) + float_/spin_ bones turned by 45 degrees + pulse bones
holding glow cubes + every atlas texel alpha 0 / 255. Must print DEFECTS = 0 for each model and each variant.
"""
import json
import math
import os
import random
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
for p in (os.path.join(TOOLS, "forge"), os.path.join(TOOLS, "doors"), os.path.join(TOOLS, "tents"), TOOLS):
    if p not in sys.path:
        sys.path.insert(0, p)
import forgelib_structure as fl  # noqa: E402
import doorlib_large as dl  # noqa: E402
import door_audit_large as DA  # noqa: E402
import forge_audit as FA  # noqa: E402
import tentlib as tl  # noqa: E402

gg, gn = tl.gg, tl.gn
v3, norm = tl.v3, tl.norm
ASSETS, ROOT = tl.ASSETS, tl.ROOT
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "necro_out")
REF = os.path.join(SCRATCH, "necro_ref/necro.png")
GROUP = "a"
SIZE = 256
VARIANTS = ("necrotique", "sang", "impie", "spectral")
MIN_GAP = fl.MIN_GAP
SEM = fl.SEM
X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
rgb, mix, shade = dl.rgb, dl.mix, dl.shade

# reference cells (necro.png) of the group: (x0, y0, x1, y1)
REF_CELLS = {
    "necro_cristal_geant": (0, 0, 365, 172), "necro_amas_cristaux": (365, 0, 705, 172),
    "necro_cristaux_flottants": (705, 0, 975, 172), "necro_obelisque": (975, 0, 1262, 172),
    "necro_fissure": (1262, 0, 1672, 172), "necro_champignons": (955, 425, 1325, 572),
    "necro_plante": (1325, 425, 1672, 572), "necro_oeufs": (0, 610, 325, 752),
}

# ---------------------------------------------------------------- palettes (sampled on the reference picture)
PAL = {
    "necrotique": dict(glow=rgb("f6dcff"), light=rgb("cc84ff"), mid=rgb("9640ec"), dark=rgb("5c1eac"), deep=rgb("300c66"),
                       stone=rgb("67616e"), stone_l=rgb("8e8698"), stone_d=rgb("3c3742"), moss=rgb("6a3a96"), moss_p=0.05,
                       shaft=rgb("46305e"), stem=rgb("b49ac8"), leaf=rgb("6c5a7c"), leaf_d=rgb("443852"), stalk=rgb("4a4250"),
                       root=rgb("5a4034"), floor=rgb("231f28")),
    "sang": dict(glow=rgb("ffd8cc"), light=rgb("ff6450"), mid=rgb("dc2222"), dark=rgb("8c0c12"), deep=rgb("460408"),
                 stone=rgb("6a5f5e"), stone_l=rgb("90827e"), stone_d=rgb("3e3434"), moss=rgb("7e1616"), moss_p=0.07,
                 shaft=rgb("543030"), stem=rgb("c8a490"), leaf=rgb("6e4a40"), leaf_d=rgb("462a26"), stalk=rgb("54403a"),
                 root=rgb("4a2a22"), floor=rgb("261e1e")),
    "impie": dict(glow=rgb("e4ffd2"), light=rgb("7cff64"), mid=rgb("2ccc48"), dark=rgb("16842a"), deep=rgb("0a4616"),
                  stone=rgb("666862"), stone_l=rgb("8a8c84"), stone_d=rgb("3a3c36"), moss=rgb("4e6e26"), moss_p=0.14,
                  shaft=rgb("2e4632"), stem=rgb("98bc94"), leaf=rgb("5cba3a"), leaf_d=rgb("307a24"), stalk=rgb("484c40"),
                  root=rgb("50402c"), floor=rgb("20241e")),
    "spectral": dict(glow=rgb("e2ffff"), light=rgb("7cf0ff"), mid=rgb("22bee0"), dark=rgb("106e96"), deep=rgb("083a52"),
                     stone=rgb("626672"), stone_l=rgb("868c9c"), stone_d=rgb("383c46"), moss=rgb("7e9cb2"), moss_p=0.06,
                     shaft=rgb("2e3c52"), stem=rgb("b4c8d8"), leaf=rgb("5a788c"), leaf_d=rgb("3a4c5c"), stalk=rgb("444a56"),
                     root=rgb("4a4648"), floor=rgb("1e2228")),
}
LABEL = {"necrotique": "necrotique (violet)", "sang": "sang (rouge)", "impie": "impie (vert)", "spectral": "spectral (bleu)"}


# ---------------------------------------------------------------- painters: f(P) -> paint(px)
def _bevel(px, light=1.22, dark=0.62):
    for i in range(px.w):
        px.put(i, 0, shade(px.get(i, 0), light))
        px.put(i, px.h - 1, shade(px.get(i, px.h - 1), dark))
    for j in range(px.h):
        px.put(0, j, shade(px.get(0, j), light * 0.95))
        px.put(px.w - 1, j, shade(px.get(px.w - 1, j), dark * 1.1))


def _specks(px, c, p, size=(1, 2)):
    n = int(px.w * px.h * p / 2)
    for _ in range(n):
        i, j = px.rng.randrange(px.w), px.rng.randrange(px.h)
        w = px.rng.choice(size)
        for di in range(w):
            px.put(i + di, j, px.jit(c, 8))


def p_rock(P, key="stone", top=False, moss_k=1.0):
    """A beveled rubble block (whole picture on a face): noise, two cracks, variant specks."""
    def paint(px):
        base = P[key]
        for j in range(px.h):
            for i in range(px.w):
                c = shade(base, 1.0 + 0.06 * math.sin(i * 1.7 + j * 0.9) + px.rng.uniform(-0.05, 0.05))
                px.put(i, j, c)
        for _ in range(2):
            i, j = px.rng.randrange(2, px.w - 3), px.rng.randrange(2, px.h - 3)
            for k in range(px.rng.randint(2, 4)):
                px.put(i, j, shade(base, 0.55))
                i += px.rng.choice((0, 1))
                j += 1
        _specks(px, P["moss"], P["moss_p"] * (1.4 if top else 0.35) * moss_k, size=(2, 3) if top else (1, 2))
        _bevel(px)
        for i in range(1, px.w - 1):   # a second, softer highlight under the lit edge
            px.put(i, 1, shade(px.get(i, 1), 1.08))
    return paint


def p_bricks(P, key="shaft", cw=16, ch=8, moss_k=1.0):
    """Courses of beveled bricks (world-anchored tile)."""
    def paint(px):
        base = P[key]
        for row in range(px.h // ch):
            off = (row % 2) * (cw // 2)
            for b in range(-1, px.w // cw + 1):
                k = px.rng.uniform(0.86, 1.12)
                i0 = b * cw + off
                for j in range(row * ch, row * ch + ch):
                    for i in range(i0, i0 + cw):
                        if not (0 <= i < px.w):
                            continue
                        c = shade(base, k + px.rng.uniform(-0.05, 0.05))
                        if j == row * ch:
                            c = shade(c, 1.2)
                        if j == row * ch + ch - 1 or i == i0 + cw - 1:
                            c = shade(base, 0.5)
                        px.put(i, j, c)
        _specks(px, P["moss"], P["moss_p"] * moss_k)
    return paint


def p_crystal(P, tone=0.0, top=False):
    """A crystal face (whole picture): blotchy facets, glowing 1 px edge, brighter corners."""
    def paint(px):
        base = mix(P["mid"], P["light"], 0.35) if top else mix(P["mid"], P["dark"], tone)
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, px.jit(base, 5))
        for _ in range(int(px.w * px.h / 40)):
            i0, j0 = px.rng.randrange(1, px.w - 1), px.rng.randrange(1, px.h - 1)
            w, h = px.rng.randint(2, 5), px.rng.randint(2, 6)
            c = mix(base, P["dark"] if px.rng.random() < 0.55 else P["light"], px.rng.uniform(0.25, 0.5))
            px.rect(i0, min(px.w - 1, i0 + w), j0, min(px.h - 1, j0 + h), c, noise=3)
        # an inner facet line
        for j in range(1, px.h - 1):
            px.put(px.w // 2 + (1 if j > px.h // 2 else 0), j, mix(px.get(px.w // 2, j), P["light"], 0.35))
        for i in range(px.w):
            px.put(i, 0, P["light"])
            px.put(i, px.h - 1, P["light"])
        for j in range(px.h):
            px.put(0, j, P["light"])
            px.put(px.w - 1, j, P["light"])
        for (i, j) in ((0, 0), (px.w - 1, 0), (0, px.h - 1), (px.w - 1, px.h - 1)):
            px.put(i, j, P["glow"])
    return paint


def p_core(P):
    """A glowing heart (whole picture): white centre, light ring, mid edge."""
    def paint(px):
        cx, cy = px.w / 2, px.h / 2
        for j in range(px.h):
            for i in range(px.w):
                d = max(abs(i + 0.5 - cx), abs(j + 0.5 - cy)) / (px.w / 2)
                c = P["glow"] if d < 0.3 else P["light"] if d < 0.62 else P["mid"] if d < 0.88 else P["dark"]
                px.put(i, j, px.jit(c, 4))
        px.put(int(cx), int(cy) - 1, (255, 255, 255))
        px.put(int(cx) - 1, int(cy), (255, 255, 255))
    return paint


def p_energy(P):
    """Flowing magic (world-anchored tile): light base, glowing streaks, mid blobs."""
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                t = 0.5 + 0.5 * math.sin(i * 0.45 + math.sin(j * 0.31) * 2.2)
                c = mix(P["mid"], P["light"], t)
                if t > 0.9:
                    c = mix(P["light"], P["glow"], 0.6)
                px.put(i, j, px.jit(c, 6))
        for _ in range(6):
            i, j = px.rng.randrange(px.w), px.rng.randrange(px.h)
            px.rect(i, i + 2, j, j + 2, P["glow"])
    return paint


def p_rune(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                d = abs(i + 0.5 - px.w / 2) / (px.w / 2)
                px.put(i, j, px.jit(P["glow"] if d < 0.3 else P["light"], 3))
    return paint


def p_cap(P, face):
    """Mushroom cap (world-anchored tile): variant colour, glowing square spots."""
    def paint(px):
        base = {"top": mix(P["mid"], P["light"], 0.12), "side": mix(P["mid"], P["dark"], 0.32),
                "under": mix(P["dark"], P["deep"], 0.45)}[face]
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, shade(base, 1.0 + px.rng.uniform(-0.06, 0.06) + (0.05 if (i // 4 + j // 4) % 2 else -0.03)))
        if face == "under":
            for i in range(0, px.w, 3):
                for j in range(px.h):
                    px.put(i, j, shade(base, 0.7))
            return
        spots = [(3, 3), (13, 6), (24, 2), (8, 14), (20, 13), (28, 19), (4, 24), (15, 25), (25, 28)]
        for (i, j) in spots:
            s = 4 if face == "top" else 3
            px.rect(i, i + s, j, j + s, mix(P["light"], P["glow"], 0.45))
            px.rect(i, i + s - 1, j, j + 1, P["glow"])
            px.rect(i + s - 1, i + s, j + 1, j + s, mix(P["light"], P["mid"], 0.4))
    return paint


def p_stem(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                c = shade(P["stem"], 1.0 + 0.08 * math.sin(i * 1.3) + px.rng.uniform(-0.05, 0.05))
                if i % 5 == 0:
                    c = shade(c, 0.86)
                px.put(i, j, c)
        _specks(px, mix(P["stem"], P["light"], 0.6), 0.05)
    return paint


def p_leaf(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                c = shade(P["leaf"], 1.0 + px.rng.uniform(-0.07, 0.07))
                if (i + j) % 7 == 0:
                    c = P["leaf_d"]
                px.put(i, j, c)
        _specks(px, P["moss"], P["moss_p"] * 0.6)
        _bevel(px, 1.15, 0.7)
    return paint


def p_flat(P, key, k=1.0, noise=0.06, moss_k=0.0, bark=False):
    def paint(px):
        base = shade(P[key], k)
        for j in range(px.h):
            for i in range(px.w):
                c = shade(base, 1.0 + px.rng.uniform(-noise, noise))
                if bark and (j + (i // 6)) % 4 == 0:
                    c = shade(base, 0.7)
                px.put(i, j, c)
        if moss_k:
            _specks(px, P["moss"], P["moss_p"] * moss_k)
    return paint


def p_egg(P, tone=0.0):
    """Egg shell (world-anchored tile): glowing facet grid, darker cells."""
    def paint(px):
        base = mix(P["mid"], P["dark"], tone)
        for cj in range(0, px.h, 8):
            for ci in range(0, px.w, 8):
                k = px.rng.choice((0.0, 0.0, 0.35, 0.6, -0.3))
                c = mix(base, P["deep"], k) if k > 0 else mix(base, P["light"], -k)
                for j in range(cj, cj + 8):
                    for i in range(ci, ci + 8):
                        px.put(i, j, px.jit(c, 4))
                for i in range(ci, ci + 8):
                    px.put(i, cj, mix(base, P["light"], 0.75))
                px_off = px.rng.randrange(0, 8)
                for j in range(cj, cj + 8):
                    px.put(ci + px_off, j, mix(base, P["light"], 0.6))
    return paint


def p_drip(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, px.jit(mix(P["light"], P["mid"], j / max(1, px.h - 1)), 4))
    return paint


# (name, w, h, painter factory) — the order is the atlas layout (never reorder: four textures share it)
MATERIALS = [
    ("rock_a", 16, 16, lambda P: p_rock(P)), ("rock_b", 16, 16, lambda P: p_rock(P, "stone_d")),
    ("rock_c", 16, 16, lambda P: p_rock(P, moss_k=1.3)), ("rock_top", 16, 16, lambda P: p_rock(P, "stone_l", top=True)),
    ("rock_top2", 16, 16, lambda P: p_rock(P, top=True, moss_k=1.6)),
    ("cry_a", 16, 32, lambda P: p_crystal(P, 0.0)), ("cry_b", 16, 32, lambda P: p_crystal(P, 0.38)),
    ("cry_top", 16, 16, lambda P: p_crystal(P, top=True)), ("cry_s", 16, 16, lambda P: p_crystal(P, 0.2)),
    ("core", 16, 16, p_core), ("rune", 16, 16, p_rune), ("drip", 16, 16, p_drip),
    ("energy", 32, 32, p_energy), ("bricks", 32, 32, lambda P: p_bricks(P, "stone", moss_k=1.5)),
    ("shaft", 32, 32, lambda P: p_bricks(P, "shaft")), ("cap_top", 32, 32, lambda P: p_cap(P, "top")),
    ("cap_side", 32, 32, lambda P: p_cap(P, "side")), ("cap_under", 32, 32, lambda P: p_cap(P, "under")),
    ("stem", 32, 32, p_stem), ("leaf", 32, 32, p_leaf), ("stalk", 32, 32, lambda P: p_flat(P, "stalk", bark=True)),
    ("root", 32, 32, lambda P: p_flat(P, "root", bark=True, moss_k=1.0)), ("floor", 32, 32, lambda P: p_flat(P, "floor", moss_k=0.5)),
    ("egg_a", 32, 32, lambda P: p_egg(P, 0.0)), ("egg_b", 32, 32, lambda P: p_egg(P, 0.3)),
    ("egg_top", 32, 32, lambda P: p_egg(P, -0.25)),
    ("leaf_d", 32, 32, lambda P: p_flat(P, "leaf_d", noise=0.08)),
    ("cap_stone", 16, 16, lambda P: p_rock(P, "stone_l")),
]


def atlas_image(variant):
    """The group atlas painted with one variant's palette (same layout for the four)."""
    at = dl.Atlas(SIZE)
    P = PAL[variant]
    for name, w, h, fac in MATERIALS:
        r = at.alloc(name, w, h)
        fac(P)(dl.Px(at.arr, r[0], r[1], w, h, zlib.crc32(name.encode())))
    a = np.clip(at.arr, 0, 255).astype(np.uint8)
    a[..., 3] = 255
    return Image.fromarray(a, "RGBA")


def write_atlases():
    out = {}
    for v in VARIANTS:
        p = os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        im = atlas_image(v)
        im.save(p, optimize=True)
        out[v] = p
    return out


def frame_axis(axis, spin_deg=45.0):
    """Rotation whose local y is `axis`, turned by spin_deg about it (columns = local x, y, z, right-handed)."""
    a = norm(v3(*axis))
    ref = X if abs(a[0]) < 0.9 else Z
    u = norm(ref - a * np.dot(ref, a))
    w = np.cross(u, a)
    s = math.radians(spin_deg)
    u2 = u * math.cos(s) + w * math.sin(s)
    w2 = np.cross(u2, a)
    return np.column_stack([u2, a, w2])


def tilt_dir(lean_deg, toward_deg):
    """Unit axis leaning lean_deg from vertical towards the horizontal direction toward_deg (0 = +x, 90 = +z)."""
    l, t = math.radians(lean_deg), math.radians(toward_deg)
    return v3(math.sin(l) * math.cos(t), math.cos(l), math.sin(l) * math.sin(t))


CRY = {"+x": ("pic", "cry_a"), "-x": ("pic", "cry_a"), "+z": ("pic", "cry_b"), "-z": ("pic", "cry_b"),
       "+y": ("pic", "cry_top"), "-y": ("pic", "cry_s")}
CRY_SMALL = {"+x": ("pic", "cry_s"), "-x": ("pic", "cry_s"), "+z": ("pic", "cry_b"), "-z": ("pic", "cry_b"),
             "+y": ("pic", "cry_top"), "-y": ("pic", "cry_s")}


class NecroA(fl.Forge):
    """The Forge builder (cull + resolve + uv) on the group atlas, with arbitrary rotations and the animated
    bones of the decorations (float_ / spin_ turn about y round their origin)."""

    def __init__(self, name):
        self.name, self.size = name, SIZE
        tl.setup(name)
        self.atlas = dl.Atlas(SIZE)
        self.regions = {}
        self.root = gg.Bone(name)
        self.bones = {}
        self.counts = {}
        self.colliders = []
        P = PAL["necrotique"]
        for mname, w, h, fac in MATERIALS:
            r = self.atlas.alloc(mname, w, h)
            fac(P)(dl.Px(self.atlas.arr, r[0], r[1], w, h, zlib.crc32(mname.encode())))
            self.regions[mname] = r
        self.rng = random.Random(zlib.crc32(name.encode()))

    # ------------------------------------------------ groups: float_ / spin_ are rigid sets turning about y
    @staticmethod
    def group_of(bone):
        b = bone
        while b is not None:
            if b.name.startswith(("float_", "spin_")):
                return ("gear", b.name)
            b = b.parent
        return ("static",)

    def _pose_RC(self, c, ang, center=None):
        R = np.asarray(c.axes, float)
        C = np.asarray(c.center if center is None else center, float)
        if ang and c.group[0] == "gear":
            b = c.bone
            while not b.name.startswith(("float_", "spin_")):
                b = b.parent
            a = math.radians(ang)
            Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
            piv = np.asarray(b.origin, float)
            C = Ry @ (C - piv) + piv
            R = Ry @ R
        return R, C

    def resolve(self, passes=30, verbose=False):
        for c in self.cubes():
            c.group = self.group_of(c.bone)
            c.gbone = c.bone
        return fl.Forge.resolve(self, passes=passes, verbose=verbose)

    # ------------------------------------------------ cubes
    def obox(self, bone, name, centre, R, size, mat, faces=None, glow=False):
        nm = self._unique(("glow_" if glow and not name.startswith("glow") else "") + name)
        specs = {}
        for sem in SEM:
            specs[SEM[sem]] = faces[sem] if faces and sem in faces else mat
        c = gg.Cube(bone, nm, np.array(centre, float), np.array(R, float),
                    np.maximum(np.array(size, float), MIN_GAP * 2), specs)
        c.orig = dict(specs)
        return c

    def fx(self, name, pos):
        return self.bone(name, origin=tuple(float(v) for v in pos))

    def crystal(self, bone, name, base, axis, length, w, d=None, tip=None, spin=45.0, glow=True, faces=None,
                steps=3, bottom=0.0, sink=0.0):
        """A faceted crystal: prism (w x length x d) from `base` along `axis` (turned by spin about it), a stepped
        tip of `tip` length, optionally a stepped bottom tip of `bottom` length (bipyramids). sink pushes the
        base below `base` (into the rock)."""
        d = w if d is None else d
        tip = w * 1.0 if tip is None else tip
        R = frame_axis(axis, spin)
        a = R[:, 1]
        base = v3(*base)
        if sink > 0:   # never below the ground: the lowest corner of the prism stays at y >= 0.01
            reach = abs(R[1, 0]) * w / 2 + abs(R[1, 2]) * d / 2
            if a[1] > 1e-3:
                sink = max(0.0, min(sink, (base[1] - 0.01 - reach) / a[1]))
        base = base - a * sink
        L = length + sink
        fc = faces or (CRY if w >= 0.3 else CRY_SMALL)
        self.obox(bone, name, base + a * L / 2, R, (w, L, d), None, faces=fc, glow=glow)
        ks = (0.8, 0.56, 0.3)[:steps] if steps <= 3 else [1 - (k + 1) / (steps + 1) for k in range(steps)]
        for sgn, tl_, y_end in ((1, tip, L), (-1, bottom, 0.0)):
            if tl_ <= 0:
                continue
            h = tl_ / len(ks)
            for k, f in enumerate(ks):
                y0 = k * h - 0.04
                y1 = (k + 1) * h
                mid = y_end + sgn * (y0 + y1) / 2
                self.obox(bone, "%s_%s%d" % (name, "tip" if sgn > 0 else "bot", k), base + a * mid, R,
                          (max(0.04, w * f), y1 - y0, max(0.04, d * f)), None, faces=fc, glow=glow)
        return base + a * (L + tip)

    def rock(self, bone, name, x, z, w, h, d, y0=0.0, yaw=0.0, tilt=(0.0, 0.0), top=None, side=None):
        """A beveled rubble block, foot at y0 (yaw / tilt in degrees)."""
        R = gg.ry(math.radians(yaw)) @ gg.rx(math.radians(tilt[0])) @ gg.rz(math.radians(tilt[1]))
        k = zlib.crc32(name.encode()) % 3
        side = side or ("rock_a", "rock_b", "rock_c")[k]
        top = top or ("rock_top", "rock_top2")[k % 2]
        faces = {s: ("pic", side) for s in SEM}
        faces["+y"] = ("pic", top)
        low = abs(R[1, 0]) * w / 2 + abs(R[1, 1]) * h / 2 + abs(R[1, 2]) * d / 2   # never below the ground
        cy = max(y0 + h / 2, low + 0.0)
        return self.obox(bone, name, (x, cy, z), R, (w, h, d), None, faces=faces)

    def rubble(self, bone, name, cx, cz, rx_, rz_, n, hmin=0.25, hmax=0.5, smin=0.32, smax=0.52, seed=0, keep=None):
        """n rubble blocks scattered in an ellipse (rx_, rz_) round (cx, cz)."""
        rng = random.Random(seed or zlib.crc32(name.encode()))
        out = []
        for k in range(n):
            for _ in range(40):
                a = rng.uniform(0, 2 * math.pi)
                r = math.sqrt(rng.uniform(0.0, 1.0))
                x, z = cx + math.cos(a) * rx_ * r, cz + math.sin(a) * rz_ * r
                if keep is None or keep(x, z):
                    break
            s = rng.uniform(smin, smax)
            h = rng.uniform(hmin, hmax)
            out.append(self.rock(bone, "%s_%d" % (name, k), x, z, s, h, s * rng.uniform(0.85, 1.15), yaw=rng.uniform(-14, 14)))
        return out

    # ------------------------------------------------ export
    def model(self):
        png_path = os.path.join(ASSETS, "textures/entity/necro_%s_necrotique.png" % GROUP)
        if not os.path.exists(png_path):
            write_atlases()
        with open(png_path, "rb") as f:
            png = f.read()
        m = self.to_model("necro_%s_necrotique.png" % GROUP, png)
        m["visible_box"] = [8, 6, 0]
        return m

    def finish(self, box, light, float_margin=0.0, icon_cam=None, write=True):
        """cull + resolve, writes the .bbmodel (assets + blockbench), the 4 descriptors and the 4 icons; returns
        (model, extent)."""
        st = self.resolve(verbose=False)
        model = self.model()
        ext = list(tl.extent(self.root))
        if float_margin:
            ext = [ext[0] - float_margin, ext[1], ext[2] - float_margin, ext[3] + float_margin,
                   ext[4] + float_margin, ext[5] + float_margin]
        self.ext = [round(float(v), 3) for v in ext]
        self.box = box
        self.light = light
        if write:
            for p, compact in ((os.path.join(ROOT, "blockbench/%s.bbmodel" % self.name), False),
                               (os.path.join(ASSETS, "models/entity/%s.bbmodel" % self.name), True)):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    gn.json_dump(model, f, compact)
            for v in VARIANTS:
                data = {"model": "models/entity/%s.bbmodel" % self.name,
                        "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                        "decor": None,
                        "extent": self.ext,
                        "colliders": [[round(float(x), 3) for x in c] for c in self.colliders],
                        "light": int(max(0, min(15, light))),
                        "variant": v, "group": GROUP}
                p = os.path.join(ASSETS, "necro/%s_%s.json" % (self.name, v))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    json.dump(data, f, indent=1)
                make_icon(model, tex_of(v), os.path.join(ASSETS, "textures/item/%s_%s.png" % (self.name, v)), cam=icon_cam)
        print("%s: %d cubes, extent %s, %d colliders, light %d, resolve %s" % (
            self.name, len(model["elements"]), self.ext, len(self.colliders), light, st))
        self.model_json = model
        return model


# ---------------------------------------------------------------- textures, renders, icons
_TEX = {}


def tex_of(variant):
    if variant not in _TEX:
        p = os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, variant))
        _TEX[variant] = np.array(Image.open(p).convert("RGBA"))
    return _TEX[variant]


def quads(model, hide=()):
    out = []
    for f in DA.faces_of(model):
        if any(h in f["chain"] for h in hide):
            continue
        out.append((f["corners"], f["uvs"], f["glow"], 0))
    return out


def bounds(model):
    pts = np.vstack([f["corners"] for f in DA.faces_of(model)])
    return pts.min(0), pts.max(0)


def camera(model, yaw=-18.0, pitch=24.0, dist=2.45, fov=30.0):
    lo, hi = bounds(model)
    c = (lo + hi) / 2
    s = float(np.max(hi - lo))
    y, p = math.radians(yaw), math.radians(pitch)
    d = s * dist
    eye = c + np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)]) * d
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def render(model, tex, W, H, cam, bg=(28, 26, 32)):
    return dl.render(quads(model), np.asarray(tex).astype(float), W, H, cam["eye"], cam["target"], fov=cam["fov"], bg=bg)


def make_icon(model, tex, path, cam=None):
    """16x16 inventory icon: the model rendered at the reference camera, cropped, box-averaged, opaque texels."""
    cam = cam or camera(model, yaw=-24, pitch=26, dist=3.4, fov=26)
    W = 192
    img = np.array(render(model, tex, W, W, cam, bg=(255, 0, 255))).astype(float)
    mask = ~((img[..., 0] == 255) & (img[..., 1] == 0) & (img[..., 2] == 255))
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        raise RuntimeError("empty icon render")
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    s = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X0, Y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
    pad = np.zeros((s, s, 3))
    pm = np.zeros((s, s))
    for j in range(s):
        for i in range(s):
            yy, xx = Y0 + j, X0 + i
            if 0 <= yy < W and 0 <= xx < W and mask[yy, xx]:
                pad[j, i] = img[yy, xx, :3]
                pm[j, i] = 1
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for j in range(16):
        for i in range(16):
            a0, a1 = int(i * s / 16), max(int(i * s / 16) + 1, int((i + 1) * s / 16))
            b0, b1 = int(j * s / 16), max(int(j * s / 16) + 1, int((j + 1) * s / 16))
            m = pm[b0:b1, a0:a1]
            if m.mean() >= 0.38:
                c = (pad[b0:b1, a0:a1] * m[..., None]).sum((0, 1)) / m.sum()
                c = np.clip((c - 128) * 1.12 + 128 + 8, 0, 255)
                out.putpixel((i, j), tuple(int(v) for v in c) + (255,))
    # a dark 1 px outline round the silhouette (readability on the slot background)
    arr = np.array(out)
    alpha = arr[..., 3] > 0
    for j in range(16):
        for i in range(16):
            if alpha[j, i]:
                continue
            nb = [(j + dj, i + di) for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= j + dj < 16 and 0 <= i + di < 16]
            if any(alpha[a, b] for a, b in nb) and (j + 1 < 16 and alpha[min(15, j + 1), i] or i > 0 and alpha[j, i - 1]):
                arr[j, i] = (18, 14, 22, 255)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(arr, "RGBA").save(path)


# ---------------------------------------------------------------- audit
def audit(model, box, verbose=True, dump=None):
    """forge_audit on the static model with the variant textures + float/spin bones turned by 45 degrees + group
    contract. Returns (total defects, per-variant report)."""
    FA.BOX_LO, FA.BOX_HI = np.array(box[:3], float), np.array(box[3:], float)
    total = 0
    reps = {}
    names = [g["name"] for g in FA.bone_names(model)]
    rots = {n: [0, 45, 0] for n in names if n.startswith(("float_", "spin_"))}
    pose_pairs = []
    if rots:
        fs = DA.faces_of(DA.with_rot(model, rots))
        pose_pairs = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in DA.parallel_pairs(fs)]
    extra = []
    elements = {e["uuid"]: e for e in model["elements"]}
    for g in FA.bone_names(model):
        if g["name"].startswith("pulse_"):
            cubes = [elements[c]["name"] for c in g["children"] if not isinstance(c, dict)]
            if not any(n.startswith("glow") for n in cubes):
                extra.append("pulse bone without glow cube: " + g["name"])
        if g["name"].startswith("fx_") and g["children"]:
            extra.append("fx bone not empty: " + g["name"])
    for v in VARIANTS:
        tex = tex_of(v)
        a = tex[..., 3]
        bad_alpha = int(((a != 0) & (a != 255)).sum())
        rep = FA.audit(model, tex, structure=False, verbose=False, dump=dump if v == "necrotique" else None)
        rep["pose45"] = pose_pairs
        rep["atlas_alpha"] = bad_alpha
        rep["group_contract"] = extra
        rep["defects"] += len(pose_pairs) + bad_alpha + len(extra)
        reps[v] = rep
        total += rep["defects"]
        if verbose:
            print("  audit %-11s coplanar=%d thin=%d alpha=%d holes=%d bounds_ok=%s contract=%d pose45=%d atlas_alpha=%d "
                  "group=%d -> DEFECTS=%d" % (v, rep["coplanar_total"], len(rep["thin"]), len(rep["alpha"]), rep["holes_total"],
                                               rep["bounds_ok"], len(rep["contract"]), len(pose_pairs), bad_alpha, len(extra),
                                               rep["defects"]))
            if rep["defects"] and v == "necrotique":
                FA.print_report(rep)
                for p in pose_pairs[:10]:
                    print("     pose45: %s.%s ~ %s.%s d=%.4fpx" % p)
                for e in extra:
                    print("     ", e)
    return total, reps


def holes_only(model):
    """Parasitic holes of the static model (forge_audit coverage views, detail bones excluded): quick check used to
    pick a jitter seed for the plant-like models."""
    fs = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        h, _ = FA.holes(fs, tex_of("necrotique"))
    return sum(h.values())


# ---------------------------------------------------------------- comparison sheet
def sheet(model, name, out, cam=None, cam2=None, title=""):
    """Reference cell (enlarged) over the four variants side by side (reference camera), a 3/4 back view of each,
    and the four icons."""
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    W = 330
    rw = W * 4 + 24
    ref = ref.resize((rw, int(ref.height * rw / ref.width)), Image.LANCZOS)
    cam = cam or camera(model)
    cam2 = cam2 or camera(model, yaw=150, pitch=28)
    H2 = 220
    icons = []
    for v in VARIANTS:
        p = os.path.join(ASSETS, "textures/item/%s_%s.png" % (name, v))
        icons.append(Image.open(p).convert("RGBA") if os.path.exists(p) else None)
    sh = Image.new("RGB", (rw + 16, 30 + ref.height + 26 + W + 26 + H2 + 26 + 100), (20, 19, 24))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 8), title or name, fill=(240, 230, 200))
    y = 30
    sh.paste(ref, (8, y))
    y += ref.height + 4
    dr.text((8, y + 4), "reference (necro.png) / modele (camera ref)", fill=(200, 190, 170))
    y += 22
    for k, v in enumerate(VARIANTS):
        im = render(model, tex_of(v), W, W, cam)
        sh.paste(im, (8 + k * (W + 8), y))
        dr.text((12 + k * (W + 8), y + 4), LABEL[v], fill=(235, 225, 200))
    y += W + 6
    dr.text((8, y + 2), "3/4 arriere", fill=(200, 190, 170))
    y += 20
    for k, v in enumerate(VARIANTS):
        im = render(model, tex_of(v), W, H2, cam2)
        sh.paste(im, (8 + k * (W + 8), y))
    y += H2 + 6
    dr.text((8, y + 2), "icones 16x16 (x5)", fill=(200, 190, 170))
    y += 20
    for k, ic in enumerate(icons):
        if ic is None:
            continue
        big = ic.resize((80, 80), Image.NEAREST)
        bg = Image.new("RGB", (80, 80), (139, 139, 139))
        bg.paste(big, (0, 0), big)
        sh.paste(bg, (8 + k * (W + 8), y))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    return out
