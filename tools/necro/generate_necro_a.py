#!/usr/bin/env python3
"""Generator of the eight necromantic decorations of GROUP A (crystals & magic), 1.36.0 — see necrolib_a.py.

    python3 tools/necro/generate_necro_a.py                 # the 4 atlases, the 8 models, 32 descriptors, 32 icons
    python3 tools/necro/generate_necro_a.py obelisque fissure    # only these (atlases rewritten too)
    ... --audit        # audit every model with the 4 variant textures (must print DEFECTS = 0)
    ... --sheet        # comparison sheets in the scratchpad (necro_out/a_<name>.png)

Each build_<name>() follows the reference picture (necro.png, cells 1-5, 14-16), left (violet) variant shape.
"""
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import necrolib_a as na  # noqa: E402

v3, norm = na.v3, na.norm
tilt = na.tilt_dir


def floor_slab(m, name, rx, rz, cx=0.0, cz=0.0, top=0.0625):
    """A dark ground slab (an octagon of two crossed boxes, tops 1/32 apart) hidden under rubble: gaps between
    blocks show ground, never the sky."""
    m.box(m.root, name + "_a", (cx - rx, 0, cz - rz * 0.72), (cx + rx, top, cz + rz * 0.72), "floor")
    m.box(m.root, name + "_b", (cx - rx * 0.72, 0, cz - rz), (cx + rx * 0.72, top + 1.0 / 32, cz + rz), "floor")


def collide_axis(m, base, axis, length, w, segs=3):
    """Collision boxes of a leaning prism: segs boxes along it."""
    a = norm(v3(*axis))
    base = v3(*base)
    for k in range(segs):
        p0, p1 = base + a * length * k / segs, base + a * length * (k + 1) / segs
        lo, hi = np.minimum(p0, p1) - w / 2, np.maximum(p0, p1) + w / 2
        lo[1], hi[1] = min(p0[1], p1[1]), max(p0[1], p1[1])
        m.collide(lo, hi)


# ================================================================ 1. giant crystal
def build_cristal_geant():
    m = na.NecroA("necro_cristal_geant")
    floor_slab(m, "ground", 0.95, 0.7)
    m.rock(m.root, "socle", 0.0, 0.0, 0.95, 0.36, 0.8, yaw=8)
    m.rock(m.root, "socle_l", -0.62, 0.12, 0.5, 0.42, 0.48, yaw=-10, side="rock_b")
    m.rock(m.root, "socle_f", -0.12, 0.5, 0.46, 0.3, 0.42, yaw=14)
    m.rock(m.root, "socle_r", 0.62, -0.05, 0.48, 0.34, 0.5, yaw=20, side="rock_c")
    m.rock(m.root, "socle_b", 0.12, -0.52, 0.5, 0.3, 0.42, yaw=-6)
    m.rubble(m.root, "rubble", 0.0, 0.0, 1.05, 0.78, 12, hmin=0.18, hmax=0.4, smin=0.28, smax=0.46, seed=11,
             keep=lambda x, z: (x * x / 1.1 + z * z / 0.6) > 0.35)
    p = m.bone("pulse_0")
    ax = tilt(19, -8)
    m.crystal(p, "main", (-0.12, 0.3, -0.02), ax, 2.2, 1.0, 0.8, tip=0.95, spin=24, sink=0.25)
    m.crystal(p, "side_l", (-0.48, 0.28, 0.12), tilt(40, 172), 0.72, 0.34, tip=0.38, spin=40, sink=0.15)
    m.crystal(p, "side_r", (0.5, 0.28, 0.08), tilt(36, -12), 0.5, 0.3, tip=0.32, spin=50, sink=0.15)
    m.crystal(p, "side_b", (0.22, 0.28, -0.42), tilt(28, -105), 0.42, 0.26, tip=0.28, spin=35, sink=0.12)
    m.crystal(p, "side_f", (-0.3, 0.26, 0.45), tilt(30, 120), 0.3, 0.22, tip=0.24, spin=20, sink=0.1)
    m.fx("fx_rise_0", (0.1, 0.55, 0.45))
    m.fx("fx_soul_0", (0.5, 2.6, 0.2))
    m.collide((-1.0, 0, -0.75), (1.0, 0.42, 0.75))
    collide_axis(m, (-0.12, 0.42, -0.02), ax, 2.9, 0.7, segs=3)
    m.finish(box=(-1.35, 0, -1.15, 1.7, 4.1, 1.15), light=8)
    return m


# ================================================================ 2. crystal cluster
def build_amas_cristaux():
    m = na.NecroA("necro_amas_cristaux")
    floor_slab(m, "ground", 0.9, 0.66)
    m.rock(m.root, "socle", 0.0, -0.02, 1.06, 0.34, 0.86, yaw=-6)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.98, 0.72, 14, hmin=0.24, hmax=0.46, smin=0.32, smax=0.5, seed=23,
             keep=lambda x, z: (x * x / 0.9 + z * z / 0.5) > 0.22)
    m.rock(m.root, "fill", -0.5, -0.45, 0.4, 0.44, 0.38, yaw=12, side="rock_b")
    p = m.bone("pulse_0")
    m.crystal(p, "big", (0.02, 0.28, -0.06), tilt(5, 200), 1.12, 0.56, 0.5, tip=0.42, spin=22, sink=0.2)
    m.crystal(p, "left", (-0.42, 0.28, 0.02), tilt(30, 178), 0.66, 0.42, tip=0.34, spin=38, sink=0.15)
    m.crystal(p, "left_f", (-0.16, 0.28, 0.36), tilt(14, 115), 0.42, 0.38, tip=0.3, spin=12, sink=0.15)
    m.crystal(p, "right", (0.44, 0.28, 0.04), tilt(31, 4), 0.58, 0.4, tip=0.34, spin=52, sink=0.15)
    m.crystal(p, "back", (0.12, 0.28, -0.42), tilt(26, -78), 0.5, 0.3, tip=0.26, spin=30, sink=0.12)
    m.crystal(p, "tiny", (0.58, 0.26, 0.4), tilt(36, 35), 0.22, 0.2, tip=0.18, spin=15, sink=0.1)
    m.fx("fx_soul_0", (0.0, 1.95, 0.0))
    m.collide((-0.95, 0, -0.7), (0.95, 0.45, 0.7))
    m.collide((-0.3, 0.45, -0.3), (0.3, 1.5, 0.25))
    m.finish(box=(-1.2, 0, -1.0, 1.2, 2.2, 1.0), light=6)
    return m


# ================================================================ 3. floating crystals
def build_cristaux_flottants():
    m = na.NecroA("necro_cristaux_flottants")
    floor_slab(m, "ground", 0.62, 0.52)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.7, 0.56, 10, hmin=0.26, hmax=0.38, smin=0.34, smax=0.46, seed=5)
    m.rock(m.root, "tier_c", 0.0, 0.0, 0.62, 0.62, 0.56, yaw=6, side="rock_b")
    m.rock(m.root, "tier_l", -0.3, 0.12, 0.36, 0.3, 0.34, y0=0.3, yaw=-12)
    m.rock(m.root, "tier_r", 0.32, -0.08, 0.34, 0.26, 0.32, y0=0.32, yaw=18, side="rock_c")
    p = m.bone("pulse_0")
    m.crystal(p, "stub", (0.0, 0.6, 0.02), tilt(6, 60), 0.18, 0.36, tip=0.3, spin=45, sink=0.1)
    specs = [("float_0", (0.0, 2.42, 0.0), 0.7, 0.5, 0.55), ("float_1", (-0.88, 1.92, 0.12), 0.3, 0.22, 0.24),
             ("float_2", (0.78, 1.66, -0.06), 0.22, 0.17, 0.17)]
    for bn, c, L, w, tp in specs:
        b = m.bone(bn, origin=c)
        m.crystal(b, "glow_" + bn, (c[0], c[1] - L / 2, c[2]), (0, 1, 0), L, w, tip=tp, bottom=tp, spin=45)
    m.fx("fx_soul_0", (0.0, 1.2, 0.0))
    m.fx("fx_rise_0", (0.0, 0.9, 0.3))
    m.collide((-0.7, 0, -0.58), (0.7, 0.62, 0.58))
    m.finish(box=(-1.3, 0, -0.9, 1.3, 3.8, 0.9), light=6, float_margin=0.2)
    return m


# ================================================================ 4. obelisk
def build_obelisque():
    m = na.NecroA("necro_obelisque")
    rng = random.Random(4)
    # stepped base: three tiers of beveled blocks
    tiers = [(0.585, 0.0, 0.4, 0.6), (0.47, 0.36, 0.38, 0.49), (0.38, 0.7, 0.32, 0.4)]
    for t, (cell, y0, h, s) in enumerate(tiers):
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                if i == 0 and k == 0 and t < 2:
                    continue
                hh = h + rng.uniform(-0.03, 0.04) + (0.06 if t == 2 and i != 0 and k != 0 else 0.0)
                m.rock(m.root, "tier%d_%d_%d" % (t, i, k), i * cell + rng.uniform(-0.02, 0.02), k * cell + rng.uniform(-0.02, 0.02),
                       s + rng.uniform(-0.02, 0.02), hh, s + rng.uniform(-0.02, 0.02), y0=y0, yaw=rng.uniform(-3, 3))
    m.box(m.root, "core", (-0.45, 0.0, -0.45), (0.45, 0.72, 0.45), "bricks")
    # shaft: two tapering segments of variant-tinted bricks
    m.box(m.root, "shaft_lo", (-0.475, 0.9, -0.475), (0.475, 2.16, 0.475), "shaft")
    m.box(m.root, "shaft_hi", (-0.415, 2.1, -0.415), (0.415, 3.36, 0.415), "shaft")
    # crenellated cap ring and the stepped pyramid
    m.box(m.root, "cap", (-0.54, 3.3, -0.54), (0.54, 3.58, 0.54), ("pic", "cap_stone"),
          faces={"+y": ("pic", "rock_top")})
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        m.box(m.root, "merlon_%d" % i, (x * 0.54 - (0.0 if x < 0 else 0.26), 3.55, z * 0.54 - (0.0 if z < 0 else 0.26)),
              (x * 0.54 + (0.26 if x < 0 else 0.0), 3.72, z * 0.54 + (0.26 if z < 0 else 0.0)), ("pic", "rock_a"))
    for k, (s, y0, y1) in enumerate(((0.84, 3.54, 3.74), (0.68, 3.7, 3.9), (0.52, 3.86, 4.06), (0.36, 4.02, 4.22), (0.18, 4.18, 4.4))):
        m.box(m.root, "pyr_%d" % k, (-s / 2, y0, -s / 2), (s / 2, y1, s / 2), ("pic", "cap_stone"))
    # runes (front and back): a vertical line, two diamonds, a small bow between them
    p = m.bone("pulse_0")
    for side in (1, -1):
        for seg, (face, ya, yb) in enumerate(((0.475, 1.08, 2.14), (0.415, 2.12, 3.28))):
            z0 = side * face
            dz = lambda off, depth=0.07: (z0 - side * 0.035 + side * off, z0 + side * (off + 0.035 + depth - 0.07))
            za, zb = sorted(dz(0.0))
            m.box(p, "glow_rune_line_%d_%d" % (seg, side), (-0.045, ya, za), (0.045, yb, zb), "rune")
        for d, yc in enumerate((1.62, 2.74)):
            face = 0.475 if yc < 2.12 else 0.415
            z0 = side * face
            for q in range(4):
                # diamond = four bars round the centre, turned 45 degrees, alternate depths
                zc = z0 + side * (0.0205 + 0.02 * (q % 2))
                px = (0.11 if q in (0, 3) else -0.11)
                py = (0.11 if q in (0, 1) else -0.11)
                Rq = na.gg.rz(math.radians(-45 if q in (0, 2) else 45))
                m.obox(p, "glow_rune_dia_%d_%d_%d" % (d, q, side), (px, yc + py, zc), Rq, (0.3, 0.075, 0.075 + 0.02 * (q % 2)), "rune")
        z0 = side * 0.415
        m.box(p, "glow_rune_bow_%d" % side, (-0.12, 2.2, min(z0 - side * 0.03, z0 + side * 0.09)),
              (0.12, 2.27, max(z0 - side * 0.03, z0 + side * 0.09)), "rune")
    m.fx("fx_rise_0", (0.0, 2.2, 0.6))
    m.fx("fx_rise_1", (0.0, 4.3, 0.0))
    m.collide((-0.92, 0, -0.92), (0.92, 1.0, 0.92))
    m.collide((-0.48, 1.0, -0.48), (0.48, 3.6, 0.48))
    m.collide((-0.4, 3.6, -0.4), (0.4, 4.2, 0.4))
    m.finish(box=(-1.0, 0, -1.0, 1.0, 4.6, 1.0), light=5)
    return m


# ================================================================ 5. glowing fissure
CRACK = [(1.75, -1.6), (1.15, -1.0), (0.72, -1.02), (0.3, -0.38), (-0.18, -0.16), (-0.34, 0.42), (-0.82, 0.82),
         (-1.02, 1.28), (-1.4, 1.62)]


def _dist_seg(p, a, b):
    p, a, b = np.array(p), np.array(a), np.array(b)
    t = np.clip(np.dot(p - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1)
    return float(np.linalg.norm(p - (a + (b - a) * t)))


def crack_dist(x, z):
    return min(_dist_seg((x, z), CRACK[i], CRACK[i + 1]) for i in range(len(CRACK) - 1))


def build_fissure():
    m = na.NecroA("necro_fissure")
    rng = random.Random(55)
    m.box(m.root, "ground_a", (-2.0, 0, -1.45), (2.0, 0.04, 1.45), "floor")
    cell = 0.5
    n = 0
    for i in range(8):
        for k in range(6):
            cx, cz = -1.75 + i * cell, -1.25 + k * cell
            edge = i in (0, 7) or k in (0, 5)
            corner = (i in (0, 7)) and (k in (0, 5))
            if corner or (edge and rng.random() < 0.3) or rng.random() < 0.04:
                continue
            dd = crack_dist(cx, cz)
            if dd < 0.4:
                continue
            split = rng.random() < 0.3 and dd > 0.4
            parts = [(cx - 0.125, 0.24), (cx + 0.125, 0.24)] if split else [(cx, 0.5)]
            for (px, w) in parts:
                x = px + rng.uniform(-0.03, 0.03)
                z = cz + rng.uniform(-0.03, 0.03)
                h = rng.uniform(0.26, 0.42) * (0.85 if dd < 0.6 else 1.0)
                tl_ = (rng.uniform(-6, 6), rng.uniform(-6, 6)) if rng.random() < 0.35 else (0.0, 0.0)
                m.rock(m.root, "slab_%d" % n, x, z, w * rng.uniform(0.92, 1.04), h, 0.5 * rng.uniform(0.9, 1.04),
                       y0=-0.03 if tl_ != (0.0, 0.0) else 0.0, yaw=rng.uniform(-7, 7), tilt=tl_)
                n += 1
    # the glowing crack: segments along the polyline, alternate heights (tops never coplanar)
    p = m.bone("pulse_0")
    for s in range(len(CRACK) - 1):
        a, b = np.array(CRACK[s]), np.array(CRACK[s + 1])
        d = b - a
        L = float(np.linalg.norm(d))
        yaw = math.atan2(-d[1], d[0])
        top = 0.07 + 0.025 * (s % 2)
        c = (a + b) / 2
        m.obox(p, "glow_crack_%d" % s, (c[0], top / 2, c[1]), na.gg.ry(yaw), (L + 0.26, top, 0.5 - 0.04 * (s % 2)), "energy")
    for j, (s, t, ang, L) in enumerate(((1, 0.5, 60, 0.45), (3, 0.4, -50, 0.5), (5, 0.6, 40, 0.4), (6, 0.3, -70, 0.35))):
        a, b = np.array(CRACK[s]), np.array(CRACK[s + 1])
        q = a + (b - a) * t
        d = b - a
        base_yaw = math.atan2(-d[1], d[0]) + math.radians(ang)
        dirv = np.array([math.cos(base_yaw), -math.sin(base_yaw)])
        c = q + dirv * L / 2
        top = 0.12 + 0.02 * (j % 2)
        m.obox(p, "glow_vein_%d" % j, (c[0], top / 2, c[1]), na.gg.ry(base_yaw), (L, top, 0.14), "energy")
    for k, (x, z) in enumerate(((1.0, -0.98), (-0.2, -0.05), (-0.95, 1.05))):
        m.fx("fx_smoke_%d" % k, (x, 0.15, z))
    m.collide((-2.0, 0, -1.5), (2.0, 0.1875, 1.5))
    m.finish(box=(-2.2, 0, -2.0, 2.2, 0.6, 2.0), light=6)
    return m


# ================================================================ 14. mushrooms
def mushroom(m, p, name, x, z, stem_w, stem_h, cap_w, cap_h, layers=2):
    """A small mushroom: stem, domed cap (layers shrinking upwards, tops 1/25 apart)."""
    m.box(m.root, name + "_stem", (x - stem_w / 2, 0, z - stem_w / 2), (x + stem_w / 2, stem_h, z + stem_w / 2), "stem")
    faces = {"+y": "cap_top", "-y": "cap_under"}
    y0 = stem_h - cap_h * 0.45
    w = cap_w
    for k in range(layers):
        h = cap_h if k == 0 else cap_h * 0.6
        m.box(p, "glow_%s_cap%d" % (name, k), (x - w / 2, y0, z - w / 2), (x + w / 2, y0 + h, z + w / 2), "cap_side", faces=faces)
        y0 += h - 0.04
        w *= 0.66 if k == 0 else 0.6
    m.box(p, "glow_%s_rim" % name, (x - cap_w * 0.44, stem_h - cap_h * 0.45 - 0.06, z - cap_w * 0.44),
          (x + cap_w * 0.44, stem_h - cap_h * 0.45 + 0.02, z + cap_w * 0.44), "cap_under")


def build_champignons():
    m = na.NecroA("necro_champignons")
    floor_slab(m, "ground", 1.2, 0.85)
    m.rubble(m.root, "rubble", 0.0, 0.05, 1.3, 0.92, 15, hmin=0.12, hmax=0.3, smin=0.28, smax=0.46, seed=14,
             keep=lambda x, z: math.hypot(x + 0.25, z + 0.1) > 0.4)
    p = m.bone("pulse_0")
    cx, cz = -0.25, -0.1
    m.box(m.root, "stem_lo", (cx - 0.27, 0, cz - 0.27), (cx + 0.27, 1.02, cz + 0.27), "stem")
    m.box(m.root, "stem_hi", (cx - 0.235, 0.96, cz - 0.235), (cx + 0.235, 1.96, cz + 0.235), "stem")
    m.box(m.root, "stem_foot", (cx - 0.33, 0, cz - 0.33), (cx + 0.33, 0.22, cz + 0.33), "stem")
    faces = {"+y": "cap_top", "-y": "cap_under"}
    # the cap: crossed boxes per layer (rounded corners), the rim hanging a little
    layers = [(2.1, 1.5, 1.86, 2.22), (1.66, 1.18, 2.18, 2.48), (1.12, 0.78, 2.44, 2.66), (0.58, 0.58, 2.62, 2.74)]
    for k, (a, b, y0, y1) in enumerate(layers):
        m.box(p, "glow_cap%d_a" % k, (cx - a / 2, y0, cz - b / 2), (cx + a / 2, y1, cz + b / 2), "cap_side", faces=faces)
        if a != b:
            m.box(p, "glow_cap%d_b" % k, (cx - b / 2, y0 + 0.02, cz - a / 2), (cx + b / 2, y1 + 0.02, cz + a / 2), "cap_side", faces=faces)
    for k, (dx, dz, sx, sz) in enumerate(((0, 1, 1.42, 0.16), (0, -1, 1.42, 0.16), (1, 0, 0.16, 1.42), (-1, 0, 0.16, 1.42))):
        ox, oz = cx + dx * (1.05 - 0.08), cz + dz * (1.05 - 0.08)
        m.box(p, "glow_rim_%d" % k, (ox - sx / 2, 1.74 + 0.02 * k, oz - sz / 2), (ox + sx / 2, 1.9, oz + sz / 2), "cap_side",
              faces={"-y": "cap_under", "+y": "cap_top"})
    m.box(p, "glow_gills", (cx - 0.8, 1.8, cz - 0.8), (cx + 0.8, 1.88, cz + 0.8), "cap_under")
    mushroom(m, p, "m_left", -1.05, 0.48, 0.2, 0.56, 0.62, 0.22, layers=3)
    mushroom(m, p, "m_right", 0.78, 0.36, 0.21, 0.66, 0.68, 0.24, layers=3)
    mushroom(m, p, "m_tiny", 0.36, 0.8, 0.12, 0.28, 0.34, 0.14)
    mushroom(m, p, "m_back", -0.92, -0.62, 0.12, 0.34, 0.36, 0.15)
    m.fx("fx_spore_0", (cx, 1.7, cz))
    m.fx("fx_spore_1", (0.78, 0.6, 0.36))
    m.collide((cx - 0.3, 0, cz - 0.3), (cx + 0.3, 1.86, cz + 0.3))
    m.collide((cx - 1.05, 1.86, cz - 1.05), (cx + 1.05, 2.74, cz + 1.05))
    m.finish(box=(-1.55, 0, -1.3, 1.45, 3.0, 1.3), light=6)
    return m


# ================================================================ 15. corrupted plant
def leaf(m, bone, name, pts, w0, w1, th=0.1, normal=None, region="leaf"):
    """A claw leaf: boxes along the polyline pts, width w0 -> w1, thickness alternating (no coplanar joints)."""
    pts = [v3(*q) for q in pts]
    n = len(pts) - 1
    for k in range(n):
        a, b = pts[k], pts[k + 1]
        d = b - a
        L = float(np.linalg.norm(d))
        u = d / L
        nn = v3(*normal) if normal is not None else np.cross(u, v3(0, 1, 0))
        if np.linalg.norm(nn) < 1e-6:
            nn = v3(0, 0, 1)
        nn = norm(nn - u * np.dot(nn, u))
        vv = np.cross(nn, u)
        R = np.column_stack([u, vv, nn])
        w = w0 + (w1 - w0) * k / max(1, n - 1)
        m.obox(bone, "%s_%d" % (name, k), (a + b) / 2, R, (L + 0.06, w, th + 0.035 * (k % 2)),
               region, faces={"+y": "leaf", "-y": "leaf_d"})
        if k < n - 1:   # knuckle at the joint: fills the wedge between two segments
            m.obox(bone, "%s_j%d" % (name, k), b, R, (w * 0.95, w * 0.95, th + 0.075), "leaf_d")
    return pts[-1]


PLANT_SEED = 5


def build_plante(seed=None, write=True):
    """seed: jitter of the leaves (+-0.04 block) — the pinhole-free seed found by search_plante() is PLANT_SEED."""
    seed = PLANT_SEED if seed is None else seed
    jr = random.Random(1000 + seed)

    def J(pts):
        return [(x + jr.uniform(-0.04, 0.04), y + jr.uniform(-0.04, 0.04), z + jr.uniform(-0.03, 0.03)) for (x, y, z) in pts] if seed else pts
    m = na.NecroA("necro_plante")
    floor_slab(m, "ground", 0.8, 0.62)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.88, 0.66, 10, hmin=0.24, hmax=0.42, smin=0.34, smax=0.5, seed=15)
    m.rock(m.root, "rock_c", 0.0, 0.0, 0.66, 0.5, 0.58, yaw=10, side="rock_b")
    m.rock(m.root, "rock_t", 0.06, -0.04, 0.42, 0.32, 0.4, y0=0.46, yaw=-8)
    m.rock(m.root, "rock_l", -0.42, 0.18, 0.4, 0.42, 0.4, yaw=-16, side="rock_c")
    # stalk
    m.box(m.root, "stalk_lo", (-0.14, 0.6, -0.14), (0.14, 1.12, 0.14), "stalk")
    m.obox(m.root, "stalk_hi", (0.03, 1.4, 0.0), na.gg.rz(math.radians(-6)), (0.22, 0.62, 0.22), "stalk")
    # heart, its backing plate and the calyx round it
    p = m.bone("pulse_0")
    hc = v3(0.05, 1.84, 0.02)
    m.obox(p, "glow_heart", hc, na.gg.rz(math.radians(45)), (0.42, 0.42, 0.4), ("pic", "core"))
    m.box(m.root, "heart_back", hc - v3(0.31, 0.31, 0.11), hc + v3(0.31, 0.31, 0.11), "leaf_d")
    for k, (dx, dy, sx, sy) in enumerate(((-0.33, 0, 0.14, 0.5), (0.33, 0, 0.14, 0.5), (0, 0.33, 0.5, 0.14), (0, -0.33, 0.5, 0.14))):
        m.box(m.root, "calyx_%d" % k, (hc[0] + dx - sx / 2, hc[1] + dy - sy / 2, hc[2] - 0.15 - 0.02 * k),
              (hc[0] + dx + sx / 2, hc[1] + dy + sy / 2, hc[2] + 0.15 + 0.02 * k), "leaf_d")
    m.box(m.root, "stalk_collar", (-0.27, 0.42, -0.25), (0.27, 0.74, 0.25), "stalk")
    for k, sx in enumerate((-1, 1)):   # leaf bases between the lateral and the upper leaves
        m.obox(m.root, "leaf_base_%d" % k, (hc[0] + sx * 0.46, 2.02, 0.02), na.gg.rz(math.radians(45)), (0.3, 0.3, 0.16), "leaf_d")
    det = m.bone("detail")
    hz = 0.02
    # upper V leaves (broad claws), lateral rosette of four, low leaves
    tipl = leaf(m, m.root, "leaf_ul", J([(-0.12, 2.0, hz), (-0.42, 2.36, hz), (-0.62, 2.78, hz), (-0.5, 2.96, hz)]), 0.44, 0.16, th=0.12)
    tipr = leaf(m, m.root, "leaf_ur", J([(0.22, 2.0, hz), (0.52, 2.34, hz), (0.9, 2.64, hz), (1.1, 2.5, hz), (1.14, 2.26, hz)]), 0.44, 0.16, th=0.12)
    lat = []
    for k, ang in enumerate((186, 6, 112, 292)):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        r = [0.26, 0.66, 0.98, 1.06] if k < 2 else [0.22, 0.5, 0.7]
        ys = [1.76, 1.86, 1.6, 1.3] if k < 2 else [1.62, 1.64, 1.42]
        pts = [(0.05 + c * r[i], ys[i], hz + s * r[i] * 0.9) for i in range(len(r))]
        lat.append(leaf(m, m.root, "leaf_lat%d" % k, J(pts), 0.42, 0.16, th=0.12))
    leaf(m, m.root, "leaf_ll", J([(-0.3, 0.52, 0.14), (-0.74, 0.78, 0.28), (-0.98, 0.6, 0.34)]), 0.32, 0.14)
    leaf(m, m.root, "leaf_lr", J([(0.32, 0.5, -0.1), (0.74, 0.74, -0.22), (0.96, 0.56, -0.3)]), 0.32, 0.14)
    for k, t in enumerate([tipl, tipr] + lat):
        L = 0.18 + 0.06 * (k % 3)
        m.box(det, "glow_drip_%d" % k, (t[0] - 0.035, t[1] - 0.05 - L, t[2] - 0.035), (t[0] + 0.035, t[1] - 0.04, t[2] + 0.035), "drip")
    m.fx("fx_soul_0", (0.05, 1.84, 0.32))
    m.collide((-0.75, 0, -0.62), (0.75, 0.62, 0.62))
    m.collide((-0.15, 0.62, -0.15), (0.15, 1.6, 0.15))
    m.finish(box=(-1.4, 0, -1.4, 1.4, 3.2, 1.4), light=5, write=write)
    return m


def search_plante(n=40):
    """Prints the first leaf-jitter seeds whose model has no parasitic pinhole (then set PLANT_SEED)."""
    for sd in range(n):
        m = build_plante(sd, write=False)
        h = na.holes_only(m.model_json)
        print("seed %d: holes %d" % (sd, h), flush=True)
        if h == 0:
            return sd
    return None


# ================================================================ 16. eggs of corruption
def egg(m, p, name, cx, cz, yb, prof):
    """A faceted egg: per layer an aligned box and a 45-degree turned one (octagonal section); horizontal planes
    spaced so that no two tops / bottoms are closer than 1/50 block."""
    ry45 = na.gg.ry(math.radians(45))
    fa = {"+y": "egg_top", "-y": "egg_b", "+x": "egg_b", "-x": "egg_b"}
    fb = {"+y": "egg_top", "-y": "egg_b", "+z": "egg_a", "-z": "egg_a"}
    for k, (y0, y1, r) in enumerate(prof):
        m.box(p, "glow_%s_%d" % (name, k), (cx - r, yb + y0, cz - r), (cx + r, yb + y1, cz + r), "egg_a", faces=fa)
        h = (y1 - 0.05) - (y0 + 0.03)
        m.obox(p, "glow_%s_r%d" % (name, k), (cx, yb + (y0 + 0.03 + y1 - 0.05) / 2, cz), ry45, (2 * r * 0.84, h, 2 * r * 0.84),
               "egg_b", faces=fb)


def profile(H, R, n):
    """Egg layers [(y0, y1, r)]: an egg of height H, max radius R (at 40 % of the height), n layers overlapping 0.1."""
    out = []
    step = (H + 0.1 * (n - 1)) / n
    for k in range(n):
        y0 = k * (step - 0.1)
        y1 = y0 + step
        t = (y0 + y1) / 2 / H
        e = (t - 0.4) / (0.6 if t > 0.4 else 0.4)
        r = R * math.sqrt(max(0.0, 1 - e * e))
        out.append((y0, y1, max(0.06, r)))
    return out


def build_oeufs():
    m = na.NecroA("necro_oeufs")
    rng = random.Random(16)
    floor_slab(m, "ground", 0.92, 0.84)
    m.box(m.root, "nest_core", (-0.6, 0, -0.58), (0.46, 0.3, 0.48), "root")
    # nest: two rings of roots (the inner one higher) and twigs
    for ring, (n, r0, hmin, hmax, ln) in enumerate(((14, 0.74, 0.26, 0.4, 0.52), (10, 0.6, 0.38, 0.52, 0.42))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * ring) / n + rng.uniform(-0.1, 0.1)
            r = r0 + rng.uniform(-0.04, 0.05)
            x, z = -0.07 + math.cos(a) * r, -0.05 + math.sin(a) * r
            h = rng.uniform(hmin, hmax)
            yaw = math.degrees(-a) + 90 + rng.uniform(-18, 18)
            R = na.gg.ry(math.radians(yaw)) @ na.gg.rx(math.radians(rng.uniform(-10, 10)))
            low = abs(R[1, 1]) * h / 2 + abs(R[1, 2]) * 0.11
            m.obox(m.root, "nest%d_%d" % (ring, k), (x, max(h / 2 - 0.02, low + 0.002), z), R,
                   (ln + rng.uniform(-0.06, 0.08), h, 0.22 + rng.uniform(-0.03, 0.03)), "root")
    det = m.bone("detail")
    for k in range(7):
        a = 2 * math.pi * (k + 0.5) / 7 + rng.uniform(-0.2, 0.2)
        r0 = 0.82
        x, z = -0.07 + math.cos(a) * r0, -0.05 + math.sin(a) * r0
        d = v3(math.cos(a), math.tan(math.radians(28)), math.sin(a))
        R = na.frame_axis(d, rng.uniform(0, 90))
        m.obox(det, "twig_%d" % k, v3(x, 0.36, z) + norm(d) * 0.15, R, (0.07, 0.4, 0.07), "root")
    for k, (x, z, w, h) in enumerate(((-0.8, 0.56, 0.44, 0.3), (0.6, 0.66, 0.42, 0.28), (0.98, -0.2, 0.36, 0.26),
                                       (-1.02, -0.18, 0.38, 0.3), (0.12, 0.98, 0.32, 0.22))):
        m.rock(m.root, "stone_%d" % k, x, z, w, h, w * 0.95, yaw=rng.uniform(-15, 15))
    p = m.bone("pulse_0")
    egg(m, p, "egg", -0.07, -0.05, 0.2, profile(1.5, 0.54, 10))
    egg(m, p, "egg_s1", -0.8, 0.56, 0.27, profile(0.44, 0.17, 4))
    egg(m, p, "egg_s2", 0.6, 0.66, 0.25, profile(0.38, 0.15, 4))
    m.fx("fx_soul_0", (-0.07, 1.85, -0.05))
    m.collide((-0.95, 0, -0.9), (0.85, 0.4, 0.8))
    m.collide((-0.6, 0.4, -0.58), (0.46, 1.7, 0.48))
    m.finish(box=(-1.4, 0, -1.3, 1.3, 2.2, 1.3), light=6)
    return m


BUILDERS = {
    "cristal_geant": build_cristal_geant, "amas_cristaux": build_amas_cristaux,
    "cristaux_flottants": build_cristaux_flottants, "obelisque": build_obelisque, "fissure": build_fissure,
    "champignons": build_champignons, "plante": build_plante, "oeufs": build_oeufs,
}


def main(argv):
    names = [a for a in argv if not a.startswith("--")] or list(BUILDERS)
    na.write_atlases()
    if "--search" in argv:
        print("pinhole-free plant seed:", search_plante())
        return 0
    total = 0
    for nm in names:
        m = BUILDERS[nm]()
        if "--audit" in argv:
            d, _ = na.audit(m.model_json, m.box, dump=os.path.join(na.OUT, "audit_a_" + nm) if "--dump" in argv else None)
            total += d
        if "--sheet" in argv:
            print("  sheet:", na.sheet(m.model_json, m.name, os.path.join(na.OUT, "a_%s.png" % nm), title=m.name))
    if "--audit" in argv:
        print("GROUP A TOTAL DEFECTS = %d" % total)
    return total


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) else 0)
