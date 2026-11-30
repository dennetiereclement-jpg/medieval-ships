#!/usr/bin/env python3
"""Generator of the eight necromantic decorations of GROUP A (crystals & magic), 1.36.0 — see necrolib_a.py.

    python3 tools/necro/generate_necro_a.py                 # the 4 atlases, the 8 models, 32 descriptors, 32 icons
    python3 tools/necro/generate_necro_a.py obelisque fissure    # only these (atlases rewritten too)
    ... --audit        # audit every model with each variant texture and its only_<variant>_* bones (DEFECTS = 0)
    ... --sheet        # comparison sheets in the scratchpad (necro_out/a_<name>.png)
    ... --sheet2       # before / after sheets of the second pass (necro_out/a2_<name>.png)
    ... --search       # seeds of the plant's leaf jitter without parasitic pinholes (sets PLANT_SEED by hand)

Each build_<name>() follows the reference picture (necro.png, cells 1-5, 14-16). Second pass: faceted crystals
(eight-edged prisms, pyramidal tips of tilted facet slabs), baked coloured light on the rocks near the magic,
variant-only details (bones only_impie_mousse, only_sang_coulures, only_spectral_givre, only_necrotique_runes),
leaf teeth, raised mushroom spots, egg shell plates, notched capital and runes on the four faces of the obelisk,
larger broken slabs along the fissure.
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


def glow_pool(m, bone, name, x, y, z, s, yaw=0.0):
    """The bright heart at the foot of a crystal: a flat glowing plate (core picture) between the rocks."""
    R = na.gg.ry(math.radians(yaw))
    m.obox(bone, "glow_" + name, (x, y, z), R, (s, 0.08, s * 0.9), None, faces={k: ("pic", "core") for k in na.SEM}, glow=True)


# ================================================================ 1. giant crystal
def build_cristal_geant():
    m = na.NecroA("necro_cristal_geant")
    m.lights_near([(-0.1, 0.35, 0.0), (-0.5, 0.3, 0.12), (0.5, 0.3, 0.08)], r1=0.62, r2=1.1)
    floor_slab(m, "ground", 0.95, 0.7)
    m.rock(m.root, "socle", 0.0, 0.0, 0.95, 0.36, 0.8, yaw=8)
    m.rock(m.root, "socle_l", -0.62, 0.12, 0.5, 0.42, 0.48, yaw=-10)
    m.rock(m.root, "socle_f", -0.12, 0.5, 0.46, 0.3, 0.42, yaw=14)
    m.rock(m.root, "socle_r", 0.62, -0.05, 0.48, 0.34, 0.5, yaw=20)
    m.rock(m.root, "socle_b", 0.12, -0.52, 0.5, 0.3, 0.42, yaw=-6)
    m.rubble(m.root, "rubble", 0.0, 0.0, 1.08, 0.8, 13, hmin=0.24, hmax=0.48, smin=0.32, smax=0.5, seed=11,
             keep=lambda x, z: (x * x / 1.1 + z * z / 0.6) > 0.35)
    p = m.bone("pulse_0")
    ax = tilt(19, -8)
    m.crystal(p, "main", (-0.12, 0.3, -0.02), ax, 2.2, 1.0, 0.8, tip=1.0, spin=24, sink=0.25)
    m.crystal(p, "side_l", (-0.48, 0.28, 0.12), tilt(40, 172), 0.72, 0.36, tip=0.4, spin=40, sink=0.15)
    m.crystal(p, "side_r", (0.5, 0.28, 0.08), tilt(36, -12), 0.5, 0.33, tip=0.34, spin=50, sink=0.15)
    m.crystal(p, "side_b", (0.22, 0.28, -0.42), tilt(28, -105), 0.42, 0.26, tip=0.28, spin=35, sink=0.12)
    m.crystal(p, "side_f", (-0.3, 0.26, 0.45), tilt(30, 120), 0.3, 0.22, tip=0.24, spin=20, sink=0.1)
    glow_pool(m, p, "pool", -0.06, 0.37, 0.28, 0.5, yaw=8)
    m.variant_details(seed=102, shard_spots=[(-0.8, 0.42, 0.42), (0.85, 0.36, 0.3)])
    m.fx("fx_rise_0", (0.1, 0.55, 0.45))
    m.fx("fx_soul_0", (0.5, 2.6, 0.2))
    m.collide((-1.0, 0, -0.75), (1.0, 0.42, 0.75))
    collide_axis(m, (-0.12, 0.42, -0.02), ax, 2.9, 0.7, segs=3)
    m.finish(box=(-1.35, 0, -1.15, 1.7, 4.1, 1.15), light=8)
    return m


# ================================================================ 2. crystal cluster
def build_amas_cristaux():
    m = na.NecroA("necro_amas_cristaux")
    m.lights_near([(0.0, 0.35, 0.0), (-0.42, 0.3, 0.05), (0.44, 0.3, 0.05)], r1=0.6, r2=1.05)
    floor_slab(m, "ground", 0.9, 0.66)
    m.rock(m.root, "socle", 0.0, -0.02, 1.06, 0.34, 0.86, yaw=-6)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.98, 0.72, 14, hmin=0.24, hmax=0.46, smin=0.32, smax=0.5, seed=23,
             keep=lambda x, z: (x * x / 0.9 + z * z / 0.5) > 0.22)
    m.rock(m.root, "fill", -0.5, -0.45, 0.4, 0.44, 0.38, yaw=12)
    p = m.bone("pulse_0")
    m.crystal(p, "big", (0.02, 0.28, -0.06), tilt(5, 200), 1.12, 0.56, 0.5, tip=0.5, spin=22, sink=0.2)
    m.crystal(p, "left", (-0.42, 0.28, 0.02), tilt(30, 178), 0.66, 0.42, tip=0.38, spin=38, sink=0.15)
    m.crystal(p, "left_f", (-0.16, 0.28, 0.36), tilt(14, 115), 0.42, 0.38, tip=0.32, spin=12, sink=0.15)
    m.crystal(p, "right", (0.44, 0.28, 0.04), tilt(31, 4), 0.58, 0.4, tip=0.36, spin=52, sink=0.15)
    m.crystal(p, "back", (0.12, 0.28, -0.42), tilt(26, -78), 0.5, 0.3, tip=0.26, spin=30, sink=0.12)
    m.crystal(p, "tiny", (0.58, 0.26, 0.4), tilt(36, 35), 0.22, 0.2, tip=0.18, spin=15, sink=0.1)
    glow_pool(m, p, "pool", 0.05, 0.35, 0.3, 0.46, yaw=-6)
    m.variant_details(seed=203, shard_spots=[(-0.75, 0.46, 0.4), (0.8, 0.44, -0.2)])
    m.fx("fx_soul_0", (0.0, 1.95, 0.0))
    m.collide((-0.95, 0, -0.7), (0.95, 0.45, 0.7))
    m.collide((-0.3, 0.45, -0.3), (0.3, 1.5, 0.25))
    m.finish(box=(-1.3, 0, -1.05, 1.3, 2.2, 1.05), light=6)
    return m


# ================================================================ 3. floating crystals
def build_cristaux_flottants():
    m = na.NecroA("necro_cristaux_flottants")
    m.lights_near([(0.0, 0.7, 0.0)], r1=0.45, r2=0.9)
    floor_slab(m, "ground", 0.62, 0.52)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.7, 0.56, 10, hmin=0.26, hmax=0.38, smin=0.34, smax=0.46, seed=5)
    m.rock(m.root, "tier_c", 0.0, 0.0, 0.62, 0.62, 0.56, yaw=6)
    m.rock(m.root, "tier_l", -0.3, 0.12, 0.36, 0.3, 0.34, y0=0.3, yaw=-12)
    m.rock(m.root, "tier_r", 0.32, -0.08, 0.34, 0.26, 0.32, y0=0.32, yaw=18)
    p = m.bone("pulse_0")
    m.crystal(p, "stub", (0.0, 0.6, 0.02), tilt(6, 60), 0.2, 0.38, tip=0.34, spin=45, sink=0.1)
    specs = [("float_0", (0.0, 2.42, 0.0), 0.62, 0.5, 0.62), ("float_1", (-0.88, 1.92, 0.12), 0.26, 0.22, 0.26),
             ("float_2", (0.78, 1.66, -0.06), 0.2, 0.17, 0.2)]
    for bn, c, L, w, tp in specs:
        b = m.bone(bn, origin=c)
        m.crystal(b, "glow_" + bn, (c[0], c[1] - L / 2, c[2]), (0, 1, 0), L, w, tip=tp, bottom=tp, spin=45, faces=na.CRY_FLOAT)
    m.variant_details(seed=303, shard_spots=[(-0.55, 0.36, 0.35), (0.5, 0.36, 0.35)])
    m.fx("fx_soul_0", (0.0, 1.2, 0.0))
    m.fx("fx_rise_0", (0.0, 0.9, 0.3))
    m.collide((-0.7, 0, -0.58), (0.7, 0.62, 0.58))
    m.finish(box=(-1.3, 0, -0.9, 1.3, 3.8, 0.9), light=6, float_margin=0.2)
    return m


# ================================================================ 4. obelisk
def build_obelisque():
    m = na.NecroA("necro_obelisque")
    rng = random.Random(4)
    # stepped base: three tiers of beveled blocks, the top tier bathed by the runes' light
    tiers = [(0.585, 0.0, 0.4, 0.6), (0.47, 0.36, 0.38, 0.49), (0.38, 0.7, 0.32, 0.4)]
    for t, (cell, y0, h, s) in enumerate(tiers):
        m.light_fn = (lambda x, y, z, t=t: 2 if t == 2 else 1 if t == 1 else 0)
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                if i == 0 and k == 0 and t < 2:
                    continue
                hh = h + rng.uniform(-0.03, 0.04) + (0.06 if t == 2 and i != 0 and k != 0 else 0.0)
                m.rock(m.root, "tier%d_%d_%d" % (t, i, k), i * cell + rng.uniform(-0.02, 0.02), k * cell + rng.uniform(-0.02, 0.02),
                       s + rng.uniform(-0.02, 0.02), hh, s + rng.uniform(-0.02, 0.02), y0=y0, yaw=rng.uniform(-3, 3))
    m.light_fn = None
    m.box(m.root, "core", (-0.45, 0.0, -0.45), (0.45, 0.72, 0.45), "bricks")
    # shaft: two tapering segments, the four faces lit by their runes
    lit = {k: ("pic", "shaft_lit") for k in ("+x", "-x", "+z", "-z")}
    m.box(m.root, "shaft_lo", (-0.475, 0.9, -0.475), (0.475, 2.16, 0.475), "shaft", faces=lit)
    m.box(m.root, "shaft_hi", (-0.415, 2.1, -0.415), (0.415, 3.36, 0.415), "shaft", faces=lit)
    # notched capital: a full lower course, an upper course split by the notches where the runes rise
    cap = ("pic", "cap_stone")
    m.box(m.root, "cap_lo", (-0.54, 3.3, -0.54), (0.54, 3.46, 0.54), cap)
    m.box(m.root, "cap_hi_l", (-0.56, 3.44, -0.56), (-0.075, 3.62, 0.56), cap, faces={"+y": ("pic", "rock_top")})
    m.box(m.root, "cap_hi_r", (0.075, 3.44, -0.56), (0.56, 3.62, 0.56), cap, faces={"+y": ("pic", "rock_top")})
    m.box(m.root, "cap_hi_c", (-0.095, 3.44, -0.4), (0.095, 3.6, 0.4), cap, faces={"+y": ("pic", "rock_top")})
    m.box(m.root, "cap_hi_m", (-0.4, 3.44, -0.095), (0.4, 3.58, 0.095), cap, faces={"+y": ("pic", "rock_top")})
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x0, x1 = sorted((x * 0.56, x * 0.3))
        z0, z1 = sorted((z * 0.56, z * 0.3))
        m.box(m.root, "merlon_%d" % i, (x0, 3.6, z0), (x1, 3.74, z1), ("pic", "rock_a"))
    # faceted pyramidion
    m.box(m.root, "pyr_base", (-0.36, 3.56, -0.36), (0.36, 3.7, 0.36), ("pic", "pyr_lit"))
    m.pyramid(m.root, "pyr", (0.0, 3.7, 0.0), 0.36, 0.78, mat="tri_stone", core="pyr_lit")
    # runes on the four faces
    p = m.bone("pulse_0")
    for axis in (2, 0):
        for side in (1, -1):
            m_runes(m, p, axis, side)   # lower segment: line + diamond; upper: line, diamond, bow
    m.variant_details(rocks=[r for r in m.rocks if r[2][1] > 0.6], seed=404, moss=0.6, blood=0.0, frost=0.6, runes=0.0)
    # blood running down the shaft (sang) and small runes on the base stones (necrotique)
    bb = m.bones["only_sang_coulures"]
    shaft_lo = (None, np.eye(3), v3(0, 1.53, 0), v3(0.95, 1.26, 0.95))
    shaft_hi = (None, np.eye(3), v3(0, 2.73, 0), v3(0.83, 1.26, 0.83))
    for k, (rk, sd, al, dn, h) in enumerate(((shaft_hi, (0, 1), 0.3, 0.0, 0.5), (shaft_hi, (0, -1), -0.28, 0.1, 0.36),
                                             (shaft_lo, (2, -1), 0.3, 0.0, 0.62), (shaft_lo, (0, 1), -0.32, 0.2, 0.4))):
        m.on_face(bb, "shaft_drip_%d" % k, rk, sd, al, dn, 0.07, h, "blood")
    br = m.bones["only_necrotique_runes"]
    for k, rk in enumerate([r for r in m.rocks if abs(r[2][1] - 0.18) < 0.1][:8:2]):
        sd = (2, 1) if rk[2][2] > 0.2 else (2, -1) if rk[2][2] < -0.2 else (0, 1) if rk[2][0] > 0 else (0, -1)
        m.on_face(br, "glow_base_rune_%d_v" % k, rk, sd, 0.0, 0.08, 0.05, 0.2, "rune", th=0.05, glow=True)
        m.on_face(br, "glow_base_rune_%d_h" % k, rk, sd, 0.0, 0.13, 0.16, 0.045, "rune", th=0.08, glow=True)
    m.fx("fx_rise_0", (0.0, 2.2, 0.6))
    m.fx("fx_rise_1", (0.0, 4.5, 0.0))
    m.collide((-0.92, 0, -0.92), (0.92, 1.0, 0.92))
    m.collide((-0.48, 1.0, -0.48), (0.48, 3.6, 0.48))
    m.collide((-0.4, 3.6, -0.4), (0.4, 4.3, 0.4))
    m.finish(box=(-1.0, 0, -1.0, 1.0, 4.7, 1.0), light=5)
    return m


def m_runes(m, p, axis, side):
    """Runes of one face on the two shaft segments (faces at 0.475 and 0.415)."""
    def seg(face, ya, yb, dias, bow, tag):
        def box_at(name, u0, u1, y0, y1, off, depth):
            n0, n1 = sorted((side * (face - 0.035 + off), side * (face - 0.035 + off + depth)))
            if axis == 2:
                m.box(p, name, (u0, y0, n0), (u1, y1, n1), "rune")
            else:
                m.box(p, name, (n0, y0, u0), (n1, y1, u1), "rune")
        t = "%s%s%s" % ("xz"[axis // 2], "p" if side > 0 else "n", tag)
        box_at("glow_rune_line_" + t, -0.045, 0.045, ya, yb, 0.0, 0.07)
        for d, yc in enumerate(dias):
            for q in range(4):
                pu = 0.11 if q in (0, 3) else -0.11
                py = 0.11 if q in (0, 1) else -0.11
                nrm = side * (face + 0.0205 + 0.02 * (q % 2))
                if axis == 2:
                    c, R = (pu, yc + py, nrm), na.gg.rz(math.radians(-45 if q in (0, 2) else 45))
                    size = (0.3, 0.075, 0.075 + 0.02 * (q % 2))
                else:
                    c, R = (nrm, yc + py, pu), na.gg.rx(math.radians(45 if q in (0, 2) else -45))
                    size = (0.075 + 0.02 * (q % 2), 0.075, 0.3)
                m.obox(p, "glow_rune_dia_%d_%d_%s" % (d, q, t), c, R, size, "rune")
        if bow is not None:
            box_at("glow_rune_bow_" + t, -0.12, 0.12, bow, bow + 0.07, 0.0, 0.12)
    seg(0.475, 1.08, 2.14, (1.62,), None, "lo")
    seg(0.415, 2.12, 3.32, (2.74,), 2.2, "hi")


# ================================================================ 5. glowing fissure
CRACK = [(1.75, -1.6), (1.15, -1.0), (0.72, -1.02), (0.3, -0.38), (-0.18, -0.16), (-0.34, 0.42), (-0.82, 0.82),
         (-1.02, 1.28), (-1.4, 1.62)]


def _dist_seg(p, a, b):
    p, a, b = np.array(p), np.array(a), np.array(b)
    t = np.clip(np.dot(p - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1)
    return float(np.linalg.norm(p - (a + (b - a) * t)))


def crack_dist(x, z):
    return min(_dist_seg((x, z), CRACK[i], CRACK[i + 1]) for i in range(len(CRACK) - 1))


FISSURE_SEED = 56


def build_fissure(seed=None, write=True):
    """seed: layout of the broken slabs — FISSURE_SEED is a seed without parasitic pinhole (search_seed)."""
    m = na.NecroA("necro_fissure")
    rng = random.Random(FISSURE_SEED if seed is None else seed)
    m.light_fn = lambda x, y, z: "low" if crack_dist(x, z) < 0.78 else 0
    m.box(m.root, "ground_a", (-2.0, 0, -1.5), (2.0, 0.04, 1.5), "floor")
    cell = 0.66
    n = 0
    for i in range(6):
        for k in range(5):
            cx, cz = -1.65 + i * cell + (0.33 if k % 2 else 0.0), -1.32 + k * cell   # staggered rows: no see-through line
            edge = i in (0, 5) or k in (0, 4)
            corner = (i in (0, 5)) and (k in (0, 4))
            if corner or (edge and rng.random() < 0.22) or (k % 2 and i == 5):
                continue
            dd = crack_dist(cx, cz)
            if dd < 0.44:
                continue
            r = rng.random()
            toward = np.array(CRACK[min(range(len(CRACK)), key=lambda q: math.hypot(CRACK[q][0] - cx, CRACK[q][1] - cz))]) - (cx, cz)
            if r < 0.4:      # broken in two along x or z, the half nearest the crack tilted into it
                along_x = rng.random() < 0.5
                parts = []
                for sgn in (-1, 1):
                    ox, oz = (sgn * 0.175, 0.0) if along_x else (0.0, sgn * 0.175)
                    w, d = (0.27, 0.62) if along_x else (0.62, 0.27)
                    parts.append((cx + ox, cz + oz, w, d))
            elif r < 0.55:   # broken in three (a half and two quarters)
                parts = [(cx - 0.175, cz, 0.27, 0.62), (cx + 0.175, cz - 0.175, 0.27, 0.27), (cx + 0.175, cz + 0.175, 0.27, 0.27)]
            else:
                parts = [(cx, cz, 0.62, 0.62)]
            for (x, z, w, d) in parts:
                x += rng.uniform(-0.025, 0.025)
                z += rng.uniform(-0.025, 0.025)
                h = rng.uniform(0.32, 0.48) * (0.85 if crack_dist(x, z) < 0.55 else 1.0)
                tl_ = (0.0, 0.0)
                if crack_dist(x, z) < 0.6 and rng.random() < 0.6:   # sinking into the crack
                    tl_ = (float(np.clip(toward[1] * 14, -6, 6)), float(np.clip(-toward[0] * 14, -6, 6)))
                elif rng.random() < 0.25:
                    tl_ = (rng.uniform(-5, 5), rng.uniform(-5, 5))
                m.rock(m.root, "slab_%d" % n, x, z, w * rng.uniform(0.96, 1.0), h, d * rng.uniform(0.96, 1.0),
                       yaw=rng.uniform(-6, 6), tilt=tl_)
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
        m.obox(p, "glow_crack_%d" % s, (c[0], top / 2, c[1]), na.gg.ry(yaw), (L + 0.3, top, 0.62 - 0.04 * (s % 2)), "energy")
    for j, (s, t, ang, L) in enumerate(((1, 0.5, 60, 0.45), (3, 0.4, -50, 0.5), (5, 0.6, 40, 0.4), (6, 0.3, -70, 0.35))):
        a, b = np.array(CRACK[s]), np.array(CRACK[s + 1])
        q = a + (b - a) * t
        d = b - a
        base_yaw = math.atan2(-d[1], d[0]) + math.radians(ang)
        dirv = np.array([math.cos(base_yaw), -math.sin(base_yaw)])
        c = q + dirv * L / 2
        top = 0.12 + 0.02 * (j % 2)
        m.obox(p, "glow_vein_%d" % j, (c[0], top / 2, c[1]), na.gg.ry(base_yaw), (L, top, 0.14), "energy")
    # chips fallen into the crack (detail)
    det = m.bone("detail")
    for k, (s, t) in enumerate(((0, 0.5), (2, 0.4), (4, 0.6), (6, 0.5), (7, 0.3))):
        a, b = np.array(CRACK[s]), np.array(CRACK[s + 1])
        q = a + (b - a) * t
        m.obox(det, "chip_%d" % k, (q[0] + 0.08, 0.1, q[1]), na.gg.ry(math.radians(25 * k)) @ na.gg.rx(math.radians(12)),
               (0.13, 0.11, 0.12), None, faces={kk: ("pic", "rock_low") for kk in na.SEM})
    m.light_fn = None
    m.variant_details(seed=505, moss=0.35, blood=0.3, frost=0.35, runes=0.12,
                      shard_spots=[(1.3, 0.05, -1.3), (-1.2, 0.05, 1.25)])
    for k, (x, z) in enumerate(((1.0, -0.98), (-0.2, -0.05), (-0.95, 1.05))):
        m.fx("fx_smoke_%d" % k, (x, 0.15, z))
    m.collide((-2.0, 0, -1.5), (2.0, 0.1875, 1.5))
    m.finish(box=(-2.25, 0, -2.0, 2.25, 0.7, 2.0), light=6, write=write)
    return m


# ================================================================ 14. mushrooms
def spots_on_box(m, p, name, lo, hi, rng, n_side=2, n_top=2, s=(0.13, 0.19), skip_top=None):
    """Raised glowing spots on the four sides and the top of an aligned cap box (outer face 1/24 out)."""
    lo, hi = v3(*lo), v3(*hi)
    k = 0
    faces = {kk: ("pic", "spot") for kk in na.SEM}
    for ax, sg in ((0, 1), (0, -1), (2, 1), (2, -1)):
        other = 2 if ax == 0 else 0
        span = hi[other] - lo[other]
        slots = [-0.28, 0.22] if n_side >= 2 else [rng.uniform(-0.2, 0.2)]
        for u in slots[:n_side]:
            sz = rng.uniform(*s)
            hh = min(sz, (hi[1] - lo[1]) * 0.7)
            c = (lo + hi) / 2
            c[ax] = (hi[ax] if sg > 0 else lo[ax]) + sg * 0.012
            c[other] += (u + rng.uniform(-0.05, 0.05)) * span
            c[1] = (lo[1] + hi[1]) / 2 + rng.uniform(-0.02, 0.02)
            size = [0, hh, 0]
            size[ax] = 0.06
            size[other] = sz
            m.obox(p, "glow_%s_spot%d" % (name, k), c, np.eye(3), size, None, faces=faces)
            k += 1
    for t in range(n_top):
        sz = rng.uniform(*s)
        for _ in range(20):
            x = rng.uniform(lo[0] + sz, hi[0] - sz)
            z = rng.uniform(lo[2] + sz, hi[2] - sz)
            if skip_top is None or not skip_top(x, z):
                break
        m.obox(p, "glow_%s_tspot%d" % (name, k), (x, hi[1] + 0.012, z), np.eye(3), (sz, 0.06, sz), None, faces=faces)
        k += 1


def mushroom(m, p, name, x, z, stem_w, stem_h, cap_w, cap_h, layers=2, rng=None):
    """A small mushroom: stem, domed cap (layers shrinking upwards, tops 1/25 apart), spots on the lowest layer."""
    m.box(m.root, name + "_stem", (x - stem_w / 2, 0, z - stem_w / 2), (x + stem_w / 2, stem_h, z + stem_w / 2), "stem")
    faces = {"+y": "cap_top", "-y": "cap_under"}
    y0 = stem_h - cap_h * 0.45
    w = cap_w
    for k in range(layers):
        h = cap_h if k == 0 else cap_h * 0.6
        lo, hi = (x - w / 2, y0, z - w / 2), (x + w / 2, y0 + h, z + w / 2)
        m.box(p, "glow_%s_cap%d" % (name, k), lo, hi, "cap_side", faces=faces)
        if k == 0 and rng is not None and cap_w > 0.5:
            spots_on_box(m, p, name + "_c0", lo, hi, rng, n_side=1, n_top=0, s=(0.09, 0.12))
        y0 += h - 0.04
        w *= 0.66 if k == 0 else 0.6
    m.box(p, "glow_%s_rim" % name, (x - cap_w * 0.44, stem_h - cap_h * 0.45 - 0.06, z - cap_w * 0.44),
          (x + cap_w * 0.44, stem_h - cap_h * 0.45 + 0.02, z + cap_w * 0.44), "cap_under")


def build_champignons():
    m = na.NecroA("necro_champignons")
    rng = random.Random(14)
    cx, cz = -0.25, -0.1
    m.light_fn = lambda x, y, z: 2 if math.hypot(x - cx, z - cz) < 0.75 else 1 if math.hypot(x - cx, z - cz) < 1.25 else 0
    floor_slab(m, "ground", 1.2, 0.85)
    m.rubble(m.root, "rubble", 0.0, 0.05, 1.3, 0.92, 15, hmin=0.12, hmax=0.3, smin=0.28, smax=0.46, seed=14,
             keep=lambda x, z: math.hypot(x + 0.25, z + 0.1) > 0.4)
    m.light_fn = None
    p = m.bone("pulse_0")
    m.box(m.root, "stem_lo", (cx - 0.27, 0, cz - 0.27), (cx + 0.27, 1.02, cz + 0.27), "stem")
    m.box(m.root, "stem_hi", (cx - 0.235, 0.96, cz - 0.235), (cx + 0.235, 1.96, cz + 0.235), "stem")
    m.box(m.root, "stem_foot", (cx - 0.33, 0, cz - 0.33), (cx + 0.33, 0.22, cz + 0.33), "stem")
    faces = {"+y": "cap_top", "-y": "cap_under"}
    # the cap: crossed boxes per layer (rounded corners), the rim hanging a little, raised glowing spots
    layers = [(2.1, 1.5, 1.86, 2.22), (1.66, 1.18, 2.18, 2.48), (1.12, 0.78, 2.44, 2.66), (0.58, 0.58, 2.62, 2.74)]
    for k, (a, b, y0, y1) in enumerate(layers):
        lo, hi = (cx - a / 2, y0, cz - b / 2), (cx + a / 2, y1, cz + b / 2)
        m.box(p, "glow_cap%d_a" % k, lo, hi, "cap_side", faces=faces)
        if a != b:
            lo2, hi2 = (cx - b / 2, y0 + 0.02, cz - a / 2), (cx + b / 2, y1 + 0.02, cz + a / 2)
            m.box(p, "glow_cap%d_b" % k, lo2, hi2, "cap_side", faces=faces)
        if k < 2:
            spots_on_box(m, p, "cap%d" % k, lo, hi, rng, n_side=2 if k == 0 else 1, n_top=0,
                         s=(0.2, 0.26) if k == 0 else (0.15, 0.2))
    for k, (dx, dz, sx, sz) in enumerate(((0, 1, 1.42, 0.16), (0, -1, 1.42, 0.16), (1, 0, 0.16, 1.42), (-1, 0, 0.16, 1.42))):
        ox, oz = cx + dx * (1.05 - 0.08), cz + dz * (1.05 - 0.08)
        m.box(p, "glow_rim_%d" % k, (ox - sx / 2, 1.74 + 0.02 * k, oz - sz / 2), (ox + sx / 2, 1.9, oz + sz / 2), "cap_side",
              faces={"-y": "cap_under", "+y": "cap_top"})
    # spots on the top of the cap: on the exposed rings of the two lower layers
    tops = [(cx - 0.62, 2.48, cz + 0.05), (cx + 0.6, 2.48, cz - 0.1), (cx + 0.05, 2.48, cz + 0.62), (cx - 0.1, 2.48, cz - 0.6),
            (cx - 0.38, 2.66, cz - 0.12), (cx + 0.36, 2.66, cz + 0.2), (cx + 0.02, 2.74, cz - 0.02)]
    for k, (x, y, z) in enumerate(tops):
        y_top = {2.48: 2.5, 2.66: 2.68, 2.74: 2.74}[y]
        sz = 0.16 if k < 4 else 0.13
        m.obox(p, "glow_cap_tspot%d" % k, (x, y_top + 0.012, z), np.eye(3), (sz, 0.06, sz), None,
               faces={kk: ("pic", "spot") for kk in na.SEM})
    mushroom(m, p, "m_left", -1.05, 0.48, 0.2, 0.56, 0.62, 0.22, layers=3, rng=rng)
    mushroom(m, p, "m_right", 0.78, 0.36, 0.21, 0.66, 0.68, 0.24, layers=3, rng=rng)
    mushroom(m, p, "m_tiny", 0.36, 0.8, 0.12, 0.28, 0.34, 0.14)
    mushroom(m, p, "m_back", -0.92, -0.62, 0.12, 0.34, 0.36, 0.15)
    m.variant_details(seed=1414, moss=0.5, blood=0.35, frost=0.45, runes=0.25,
                      shard_spots=[(0.15, 0.12, -0.75), (-1.2, 0.1, 0.0)])
    m.fx("fx_spore_0", (cx, 1.7, cz))
    m.fx("fx_spore_1", (0.78, 0.6, 0.36))
    m.collide((cx - 0.3, 0, cz - 0.3), (cx + 0.3, 1.86, cz + 0.3))
    m.collide((cx - 1.05, 1.86, cz - 1.05), (cx + 1.05, 2.74, cz + 1.05))
    m.finish(box=(-1.55, 0, -1.3, 1.45, 3.0, 1.3), light=6)
    return m


# ================================================================ 15. corrupted plant
def leaf(m, bone, name, pts, w0, w1, th=0.1, normal=None, region="leaf", teeth=None):
    """A claw leaf: boxes along the polyline pts, width w0 -> w1, thickness alternating (no coplanar joints),
    knuckles at the joints; teeth (a bone) = small tilted spikes along the upper edge."""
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
        tk = th + 0.035 * (k % 2)
        m.obox(bone, "%s_%d" % (name, k), (a + b) / 2, R, (L + 0.06, w, tk),
               region, faces={"+y": "leaf", "-y": "leaf_d"})
        if k < n - 1:   # knuckle at the joint: fills the wedge between two segments
            m.obox(bone, "%s_j%d" % (name, k), b, R, (w * 0.95, w * 0.95, th + 0.075), "leaf_d")
        if teeth is not None:
            up = vv if vv[1] >= 0 else -vv
            for t_, f in enumerate((0.25, 0.7) if L > 0.3 else (0.5,)):
                c = a + d * f + up * (w / 2 + 0.035)
                Rt = R @ na.gg.rz(math.radians(40 if np.dot(up, vv) > 0 else -40))
                m.obox(teeth, "%s_tooth_%d_%d" % (name, k, t_), c, Rt, (0.07, 0.15, tk - 0.045), "leaf",
                       faces={"+y": "leaf", "-y": "leaf_d"})
    return pts[-1]


PLANT_SEED = 5


def build_plante(seed=None, write=True):
    """seed: jitter of the leaves (+-0.04 block) — the pinhole-free seed found by search_plante() is PLANT_SEED."""
    seed = PLANT_SEED if seed is None else seed
    jr = random.Random(1000 + seed)

    def J(pts):
        return [(x + jr.uniform(-0.04, 0.04), y + jr.uniform(-0.04, 0.04), z + jr.uniform(-0.03, 0.03)) for (x, y, z) in pts] if seed else pts
    m = na.NecroA("necro_plante")
    m.lights_near([(0.05, 1.5, 0.02)], r1=1.25, r2=1.7)
    floor_slab(m, "ground", 0.8, 0.62)
    m.rubble(m.root, "rubble", 0.0, 0.0, 0.88, 0.66, 10, hmin=0.24, hmax=0.42, smin=0.34, smax=0.5, seed=15)
    m.rock(m.root, "rock_c", 0.0, 0.0, 0.66, 0.5, 0.58, yaw=10)
    m.rock(m.root, "rock_t", 0.06, -0.04, 0.42, 0.32, 0.4, y0=0.46, yaw=-8)
    m.rock(m.root, "rock_l", -0.42, 0.18, 0.4, 0.42, 0.4, yaw=-16)
    m.light_fn = None
    # stalk
    m.box(m.root, "stalk_lo", (-0.14, 0.6, -0.14), (0.14, 1.12, 0.14), "stalk")
    m.obox(m.root, "stalk_hi", (0.03, 1.4, 0.0), na.gg.rz(math.radians(-6)), (0.22, 0.62, 0.22), "stalk")
    # heart, its backing plate and the calyx round it
    p = m.bone("pulse_0")
    hc = v3(0.05, 1.84, 0.02)
    m.obox(p, "glow_heart", hc, na.gg.rz(math.radians(45)), (0.46, 0.46, 0.42), ("pic", "core"))
    m.box(m.root, "heart_back", hc - v3(0.31, 0.31, 0.11), hc + v3(0.31, 0.31, 0.11), "leaf_d")
    for k, (dx, dy, sx, sy) in enumerate(((-0.33, 0, 0.14, 0.5), (0.33, 0, 0.14, 0.5), (0, 0.33, 0.5, 0.14), (0, -0.33, 0.5, 0.14))):
        m.box(m.root, "calyx_%d" % k, (hc[0] + dx - sx / 2, hc[1] + dy - sy / 2, hc[2] - 0.15 - 0.02 * k),
              (hc[0] + dx + sx / 2, hc[1] + dy + sy / 2, hc[2] + 0.15 + 0.02 * k), "leaf_d")
    m.box(m.root, "stalk_collar", (-0.27, 0.42, -0.25), (0.27, 0.74, 0.25), "stalk")
    for k, sx in enumerate((-1, 1)):   # leaf bases between the lateral and the upper leaves
        m.obox(m.root, "leaf_base_%d" % k, (hc[0] + sx * 0.46, 2.02, 0.02), na.gg.rz(math.radians(45)), (0.3, 0.3, 0.16), "leaf_d")
    det = m.bone("detail")
    hz = 0.02
    # upper V leaves (broad claws, toothed), lateral leaves, low leaves
    tipl = leaf(m, m.root, "leaf_ul", J([(-0.12, 2.0, hz), (-0.42, 2.36, hz), (-0.62, 2.78, hz), (-0.5, 2.96, hz)]), 0.44, 0.16,
                th=0.12, teeth=det)
    tipr = leaf(m, m.root, "leaf_ur", J([(0.22, 2.0, hz), (0.52, 2.34, hz), (0.9, 2.64, hz), (1.1, 2.5, hz), (1.14, 2.26, hz)]),
                0.44, 0.16, th=0.12, teeth=det)
    lat = []
    for k, ang in enumerate((186, 6, 112, 292)):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        r = [0.26, 0.66, 0.98, 1.06] if k < 2 else [0.22, 0.5, 0.7]
        ys = [1.76, 1.86, 1.6, 1.3] if k < 2 else [1.62, 1.64, 1.42]
        pts = [(0.05 + c * r[i], ys[i], hz + s * r[i] * 0.9) for i in range(len(r))]
        lat.append(leaf(m, m.root, "leaf_lat%d" % k, J(pts), 0.42, 0.16, th=0.12, teeth=det if k < 2 else None))
    leaf(m, m.root, "leaf_ll", J([(-0.3, 0.52, 0.14), (-0.74, 0.78, 0.28), (-0.98, 0.6, 0.34)]), 0.32, 0.14, teeth=det)
    leaf(m, m.root, "leaf_lr", J([(0.32, 0.5, -0.1), (0.74, 0.74, -0.22), (0.96, 0.56, -0.3)]), 0.32, 0.14, teeth=det)
    for k, t in enumerate([tipl, tipr] + lat):
        L = 0.18 + 0.06 * (k % 3)
        m.box(det, "glow_drip_%d" % k, (t[0] - 0.035, t[1] - 0.05 - L, t[2] - 0.035), (t[0] + 0.035, t[1] - 0.04, t[2] + 0.035), "drip")
    m.variant_details(seed=1515, moss=0.6, blood=0.45, frost=0.5, runes=0.3,
                      shard_spots=[(-0.7, 0.3, 0.35), (0.65, 0.3, 0.3)])
    m.fx("fx_soul_0", (0.05, 1.84, 0.34))
    m.collide((-0.75, 0, -0.62), (0.75, 0.62, 0.62))
    m.collide((-0.15, 0.62, -0.15), (0.15, 1.6, 0.15))
    m.finish(box=(-1.4, 0, -1.4, 1.4, 3.2, 1.4), light=5, write=write)
    return m


def search_seed(builder, seeds):
    """First seed of `builder` whose model has no parasitic pinhole in any variant."""
    for sd in seeds:
        m = builder(sd, write=False)
        h = sum(na.holes_only(na.model_for(m.model_json, v)) for v in na.VARIANTS)
        print("seed %d: holes %d" % (sd, h), flush=True)
        if h == 0:
            return sd
    return None


def search_plante(n=40):
    """Prints the first leaf-jitter seeds whose model has no parasitic pinhole in any variant (then set
    PLANT_SEED)."""
    for sd in range(n):
        m = build_plante(sd, write=False)
        h = sum(na.holes_only(na.model_for(m.model_json, v)) for v in na.VARIANTS)
        print("seed %d: holes %d" % (sd, h), flush=True)
        if h == 0:
            return sd
    return None


# ================================================================ 16. eggs of corruption
def egg(m, p, name, cx, cz, yb, prof, plates=0, rng=None, turned=True):
    """A faceted egg: per layer an aligned box and a 45-degree turned one (eight-edged section); horizontal planes
    spaced so that no two tops / bottoms are closer than 1/50 block; plates = raised shell plates on the aligned
    faces, off the ridges of the turned boxes."""
    ry45 = na.gg.ry(math.radians(45))
    fa = {"+y": "egg_top", "-y": "egg_b", "+x": "egg_b", "-x": "egg_b"}
    fb = {"+y": "egg_top", "-y": "egg_b", "+z": "egg_a", "-z": "egg_a"}
    for k, (y0, y1, r) in enumerate(prof):
        m.box(p, "glow_%s_%d" % (name, k), (cx - r, yb + y0, cz - r), (cx + r, yb + y1, cz + r), "egg_a", faces=fa)
        h = (y1 - 0.035) - (y0 + 0.03)
        if turned or k == 1:
            m.obox(p, "glow_%s_r%d" % (name, k), (cx, yb + (y0 + 0.03 + y1 - 0.035) / 2, cz), ry45, (2 * r * 0.84, h, 2 * r * 0.84),
                   "egg_b", faces=fb)
        if plates and 0 < k < len(prof) - 2 and rng is not None:
            for q, (ax, sg) in enumerate(((0, 1), (0, -1), (2, 1), (2, -1))):
                if (k + q) % 2:
                    continue
                other = 2 if ax == 0 else 0
                u = (0.56 if (k + q) % 4 == 0 else -0.56) * r
                hh = (y1 - y0) * 0.62
                c = v3(cx, yb + (y0 + y1) / 2 + rng.uniform(-0.02, 0.02), cz)
                c[ax] += sg * (r + 0.012)
                c[other] += u
                size = [0, hh, 0]
                size[ax] = 0.06
                size[other] = 0.28 * r
                mat = "egg_top" if (k + q) % 3 else "egg_b"
                m.obox(p, "glow_%s_plate_%d_%d" % (name, k, q), c, np.eye(3), size, None, faces={kk: mat for kk in na.SEM})


def profile(H, R, n, ov=0.1):
    """Egg layers [(y0, y1, r)]: an egg of height H, max radius R (at 40 % of the height), n layers overlapping ov."""
    out = []
    step = (H + ov * (n - 1)) / n
    for k in range(n):
        y0 = k * (step - ov)
        y1 = y0 + step
        t = (y0 + y1) / 2 / H
        e = (t - 0.4) / (0.6 if t > 0.4 else 0.4)
        r = R * math.sqrt(max(0.0, 1 - e * e))
        out.append((y0, y1, max(0.06, r)))
    return out


def build_oeufs():
    m = na.NecroA("necro_oeufs")
    rng = random.Random(16)
    m.lights_near([(-0.07, 0.4, -0.05), (-0.8, 0.4, 0.56), (0.6, 0.4, 0.66)], r1=0.5, r2=1.0)
    floor_slab(m, "ground", 0.92, 0.84)
    m.box(m.root, "nest_core", (-0.6, 0, -0.58), (0.46, 0.3, 0.48), "root")
    # nest: two rings of roots (the inner one higher, lit by the egg) and twigs
    for ring, (n, r0, hmin, hmax, ln) in enumerate(((14, 0.74, 0.26, 0.4, 0.52), (10, 0.6, 0.38, 0.52, 0.42))):
        mat = "root_p" if ring == 0 else "root_lit"
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * ring) / n + rng.uniform(-0.1, 0.1)
            r = r0 + rng.uniform(-0.04, 0.05)
            x, z = -0.07 + math.cos(a) * r, -0.05 + math.sin(a) * r
            h = rng.uniform(hmin, hmax)
            yaw = math.degrees(-a) + 90 + rng.uniform(-18, 18)
            R = na.gg.ry(math.radians(yaw)) @ na.gg.rx(math.radians(rng.uniform(-10, 10)))
            low = abs(R[1, 1]) * h / 2 + abs(R[1, 2]) * 0.11
            m.obox(m.root, "nest%d_%d" % (ring, k), (x, max(h / 2 - 0.02, low + 0.002), z), R,
                   (ln + rng.uniform(-0.06, 0.08), h, 0.22 + rng.uniform(-0.03, 0.03)), None,
                   faces={kk: ("pic", mat) for kk in na.SEM})
    det = m.bone("detail")
    for k in range(7):
        a = 2 * math.pi * (k + 0.5) / 7 + rng.uniform(-0.2, 0.2)
        r0 = 0.82
        x, z = -0.07 + math.cos(a) * r0, -0.05 + math.sin(a) * r0
        d = v3(math.cos(a), math.tan(math.radians(28)), math.sin(a))
        R = na.frame_axis(d, rng.uniform(0, 90))
        m.obox(det, "twig_%d" % k, v3(x, 0.36, z) + norm(d) * 0.15, R, (0.07, 0.4, 0.07), None,
               faces={kk: ("pic", "root_p") for kk in na.SEM})
    for k, (x, z, w, h) in enumerate(((-0.8, 0.56, 0.44, 0.3), (0.6, 0.66, 0.42, 0.28), (0.98, -0.2, 0.36, 0.26),
                                       (-1.02, -0.18, 0.38, 0.3), (0.12, 0.98, 0.32, 0.22))):
        m.rock(m.root, "stone_%d" % k, x, z, w, h, w * 0.95, yaw=rng.uniform(-15, 15))
    m.light_fn = None
    p = m.bone("pulse_0")
    egg(m, p, "egg", -0.07, -0.05, 0.2, profile(1.5, 0.54, 10), plates=1, rng=rng)
    egg(m, p, "egg_s1", -0.8, 0.56, 0.27, profile(0.44, 0.17, 3, ov=0.05), turned=False)
    egg(m, p, "egg_s2", 0.6, 0.66, 0.25, profile(0.38, 0.15, 3, ov=0.05), turned=False)
    m.variant_details(rocks=[r for r in m.rocks], seed=1616, moss=0.7, blood=0.6, frost=0.6, runes=0.4,
                      shard_spots=[(1.05, 0.03, 0.52), (-0.42, 0.03, 1.0)])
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
    na._ATLAS_DONE.append(1)
    if "--search" in argv:
        if "fissure" in names:
            print("pinhole-free fissure seed:", search_seed(build_fissure, range(56, 96)))
        else:
            print("pinhole-free plant seed:", search_plante())
        return 0
    total = 0
    for nm in names:
        m = BUILDERS[nm]()
        print("  only_* bones:", na.only_bones(m.model_json))
        if "--audit" in argv:
            d, _ = na.audit(m.model_json, m.box, dump=os.path.join(na.OUT, "audit_a_" + nm) if "--dump" in argv else None)
            total += d
        if "--sheet" in argv:
            print("  sheet:", na.sheet(m.model_json, m.name, os.path.join(na.OUT, "a_%s.png" % nm), title=m.name))
        if "--sheet2" in argv:
            print("  sheet2:", na.sheet2(m.model_json, m.name, os.path.join(na.OUT, "a2_%s.png" % nm), title=m.name))
    if "--audit" in argv:
        print("GROUP A TOTAL DEFECTS = %d" % total)
    return total


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) else 0)
