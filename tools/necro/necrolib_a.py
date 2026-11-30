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
import copy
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


def p_crystal(P, tone=0.0, top=False, foot=0.0, ridge=True):
    """A crystal face (whole picture): blotchy facets, glowing 1 px edge, brighter corners; foot > 0 brightens the
    lower rows (the glowing heart at the foot of the crystals)."""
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
        if ridge:
            for j in range(1, px.h - 1):
                px.put(px.w // 2 + (1 if j > px.h // 2 else 0), j, mix(px.get(px.w // 2, j), P["light"], 0.35))
        if foot > 0:
            for j in range(px.h):
                t = (j / (px.h - 1) - 0.55) / 0.45
                if t > 0:
                    for i in range(px.w):
                        px.put(i, j, mix(px.get(i, j), P["glow"] if t > 0.75 else P["light"], min(0.9, foot * t)))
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


def _glow_mix(px, P, fn, c="light"):
    for j in range(px.h):
        for i in range(px.w):
            k = fn(i, j)
            if k > 0:
                px.put(i, j, mix(px.get(i, j), P[c], min(0.85, k)))


def p_tri(P, kind="a"):
    """A pyramid facet (whole picture, CUT-OUT): an isosceles triangle, apex on the top row, glowing edges;
    transparent (alpha 0) outside. Mapped on the outer face of a thin tilted slab (cubes cut_* / glow_cut_*)."""
    def paint(px):
        if kind in ("a", "b"):
            base = mix(P["mid"], P["light"], 0.3) if kind == "a" else mix(P["mid"], P["dark"], 0.3)
            edge = P["light"] if kind == "a" else mix(P["light"], P["mid"], 0.3)
        elif kind == "frost":
            base, edge = mix(P["glow"], P["light"], 0.4), (255, 255, 255)
        else:
            base, edge = P["stone_l"], shade(P["stone_l"], 1.25)
        for j in range(px.h):
            half = (j + 1) / px.h * (px.w / 2)
            for i in range(px.w):
                d = abs(i + 0.5 - px.w / 2)
                if d > half + 1e-6:
                    px.put(i, j, (0, 0, 0), 0)
                    continue
                c = px.jit(base, 5)
                if kind in ("a", "b") and (i * 7 + j * 3) % 11 == 0:
                    c = mix(c, P["dark"], 0.35)
                if kind == "stone":
                    c = shade(c, 1.0 + px.rng.uniform(-0.06, 0.06))
                    c = mix(c, P["light"], 0.22 * (1 - j / px.h))
                if d > half - 1.0 or j == px.h - 1:
                    c = edge
                px.put(i, j, c)
        if kind in ("a", "b"):
            for j in range(2, px.h - 1):
                px.put(px.w // 2, j, mix(px.get(px.w // 2, j), P["light"], 0.3))
    return paint


def p_rock_lit(P, key="stone", top=False, strength=0.5, frm="top"):
    """Baked coloured light on rock: the magic colour bathes the side nearest the source (top edge: crystals above;
    bottom edge: the glowing fissure below; top face: a soft pool)."""
    base_paint = p_rock(P, key, top=top)

    def paint(px):
        base_paint(px)
        if top:
            fn = lambda i, j: strength * (0.35 + 0.65 * (1 - max(abs(i + 0.5 - px.w / 2), abs(j + 0.5 - px.h / 2)) / (px.w / 2)))
        elif frm == "top":
            fn = lambda i, j: strength * (1 - j / (px.h - 1)) ** 1.5
        else:
            fn = lambda i, j: strength * (j / (px.h - 1)) ** 1.3
        _glow_mix(px, P, fn)
    return paint


def p_shaft_lit(P):
    """Obelisk shaft face (whole picture): variant bricks, the runes' light as a halo down the middle."""
    bricks = p_bricks(P, "shaft", cw=8, ch=6)

    def paint(px):
        bricks(px)
        _glow_mix(px, P, lambda i, j: 0.55 * max(0.0, 1 - abs(i + 0.5 - px.w / 2) / (px.w * 0.42)) ** 1.6)
    return paint


def p_moss(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                c = shade(P["moss"], 1.0 + 0.12 * math.sin(i * 1.9 + j * 1.3) + px.rng.uniform(-0.1, 0.1))
                px.put(i, j, c)
        _specks(px, mix(P["moss"], (230, 230, 120), 0.35), 0.12)
        _specks(px, shade(P["moss"], 0.6), 0.12)
    return paint


def p_blood(P):
    def paint(px):
        base = mix(P["mid"], P["dark"], 0.55)
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, px.jit(shade(base, 0.9 + 0.2 * (1 - j / px.h)), 5))
        _specks(px, shade(P["deep"], 0.8), 0.1)
        for j in range(px.h):
            px.put(1, j, mix(base, P["light"], 0.4))
    return paint


def p_frost(P):
    def paint(px):
        base = mix(P["glow"], P["light"], 0.35)
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, px.jit(mix(base, P["mid"], 0.25 * ((i * 3 + j * 5) % 7) / 6), 5))
        _specks(px, (255, 255, 255), 0.08)
        _bevel(px, 1.1, 0.8)
    return paint


def p_spot(P):
    def paint(px):
        for j in range(px.h):
            for i in range(px.w):
                px.put(i, j, px.jit(mix(P["light"], P["glow"], 0.5), 4))
        for i in range(px.w):
            px.put(i, 0, P["glow"])
            px.put(i, px.h - 1, mix(P["light"], P["mid"], 0.4))
        for j in range(px.h):
            px.put(0, j, P["glow"])
            px.put(px.w - 1, j, mix(P["light"], P["mid"], 0.4))
    return paint


def p_root_pic(P, lit=0.0):
    def paint(px):
        base = P["root"]
        for j in range(px.h):
            for i in range(px.w):
                c = shade(base, 1.0 + px.rng.uniform(-0.07, 0.07))
                if (i + (j // 5)) % 4 == 0:
                    c = shade(base, 0.68)
                px.put(i, j, c)
        _specks(px, P["moss"], P["moss_p"] * 0.6)
        _bevel(px, 1.15, 0.65)
        if lit:
            _glow_mix(px, P, lambda i, j: lit * (1 - j / (px.h - 1)) ** 1.4)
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
    # 1.36.0 second pass: baked coloured light, facets, variant details
    ("rock_l1", 16, 16, lambda P: p_rock_lit(P, strength=0.42)), ("rock_l2", 16, 16, lambda P: p_rock_lit(P, strength=0.7)),
    ("rock_tl1", 16, 16, lambda P: p_rock_lit(P, "stone_l", top=True, strength=0.3)),
    ("rock_tl2", 16, 16, lambda P: p_rock_lit(P, "stone_l", top=True, strength=0.55)),
    ("rock_low", 16, 16, lambda P: p_rock_lit(P, strength=0.6, frm="bottom")),
    ("cry_fa", 16, 16, lambda P: p_crystal(P, 0.1, ridge=False)), ("cry_fb", 16, 16, lambda P: p_crystal(P, 0.42, ridge=False)),
    ("cry_foot_a", 16, 32, lambda P: p_crystal(P, 0.0, foot=0.95)), ("cry_foot_b", 16, 32, lambda P: p_crystal(P, 0.38, foot=0.95)),
    ("moss", 16, 16, p_moss), ("blood", 16, 16, p_blood), ("frost", 16, 16, p_frost), ("spot", 16, 16, p_spot),
    ("shaft_lit", 16, 24, p_shaft_lit), ("root_p", 16, 16, lambda P: p_root_pic(P)),
    ("root_lit", 16, 16, lambda P: p_root_pic(P, 0.5)),
    ("tri_a", 16, 16, lambda P: p_tri(P, "a")), ("tri_b", 16, 16, lambda P: p_tri(P, "b")),
    ("tri_frost", 16, 16, lambda P: p_tri(P, "frost")), ("tri_stone", 16, 16, lambda P: p_tri(P, "stone")), ("pyr_lit", 16, 16, lambda P: p_rock_lit(P, "stone_l", strength=0.28)),
]


def atlas_image(variant):
    """The group atlas painted with one variant's palette (same layout for the four)."""
    at = dl.Atlas(SIZE)
    P = PAL[variant]
    for name, w, h, fac in MATERIALS:
        r = at.alloc(name, w, h)
        fac(P)(dl.Px(at.arr, r[0], r[1], w, h, zlib.crc32(name.encode())))
    a = np.clip(at.arr, 0, 255).astype(np.uint8)
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    return Image.fromarray(a, "RGBA")


_ATLAS_DONE = []


def write_atlases():
    _TEX.clear()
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


CRY = {"+x": ("pic", "cry_foot_a"), "-x": ("pic", "cry_foot_a"), "+z": ("pic", "cry_foot_b"), "-z": ("pic", "cry_foot_b"),
       "+y": ("pic", "cry_top"), "-y": ("pic", "cry_s")}
CRY_FLOAT = {"+x": ("pic", "cry_a"), "-x": ("pic", "cry_a"), "+z": ("pic", "cry_b"), "-z": ("pic", "cry_b"),
             "+y": ("pic", "cry_top"), "-y": ("pic", "cry_s")}
FROST = {s: ("pic", "frost") for s in ("+x", "-x", "+y", "-y", "+z", "-z")}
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
        self.rocks = []          # every rock(): (cube, R, centre, size) — for the variant details
        self.light_fn = None     # (x, y, z) -> 0 / 1 / 2 / "low": baked coloured light on the rocks

    # ------------------------------------------------ groups: float_ / spin_ are rigid sets turning about y
    @staticmethod
    def group_of(bone):
        b = bone
        while b is not None:
            if b.name.startswith(("float_", "spin_")):
                return ("gear", b.name)
            if b.name.startswith("only_"):
                return ("only", b.name.split("_")[1])
            b = b.parent
        return ("static",)

    @staticmethod
    def compatible(g1, g2):
        """Cubes of two different variants' only_* bones are never drawn together."""
        return not (g1[0] == "only" and g2[0] == "only" and g1[1] != g2[1])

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
        st = fl.Forge.resolve(self, passes=passes, verbose=verbose)
        st["fallback"] = self._fallback()
        return st

    def _lowest(self, c, center, size):
        R = np.asarray(c.axes, float)
        return float(center[1] - (np.abs(R[1, :]) @ (np.asarray(size, float) / 2)))

    def _fallback(self, iters=60):
        """Pairs the Forge resolve left: move one face of one of the two cubes by 1.5 to 4 steps of 1/32 (never
        below the ground), one pair at a time."""
        angs = (0.0, 45.0) if any(c.group[0] == "gear" for c in self.cubes()) else (0.0,)
        moved = 0
        for _ in range(iters):
            self.cull()
            prs = []
            for a in angs:
                prs += self.pairs(a)
            if not prs:
                break
            index = {}
            for a in angs:
                idx = {}
                for f in self._all_faces(a):
                    idx.setdefault(f["key"], []).append(f)
                index[a] = idx
            f, g = prs[0]
            done = False
            for w in sorted((f, g), key=lambda x: (x["cube"].group[0] == "static", x["area"])):
                c, k = w["cube"], w["k"]
                ax = np.asarray(c.axes, float)[:, k]
                for m_ in (1.5, -1.5, 2.0, -2.0, 3.0, -3.0, 4.0, -4.0):
                    m_ *= fl.STEP
                    size = np.asarray(c.size, float).copy()
                    if size[k] + m_ < 2 * MIN_GAP:
                        continue
                    size[k] += m_
                    center = np.asarray(c.center, float) + ax * w["s"] * m_ / 2
                    if self._lowest(c, center, size) < -1e-4 and self._lowest(c, c.center, c.size) >= -1e-4:
                        continue
                    if self._conflicts(c, center, size, index) == 0:
                        c.center, c.size = center, size
                        moved += 1
                        done = True
                        break
                if done:
                    break
            if not done:
                break
        return moved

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
                bottom=0.0, sink=0.0, ridge=1.25, steps=None, facet=("tri_a", "tri_b")):
        """A faceted crystal: prism A (w x length x d) from `base` along `axis` (turned by spin about it) plus prism B
        turned 45 degrees about the axis (its edges = ridges on A's faces: an eight-edged section); a pyramidal tip of
        `tip` length made of tilted facet slabs (A's four facets + B's four) round an inscribed core; a bottom tip
        of `bottom` length for the bipyramids. sink pushes the foot into the rock (never below the ground)."""
        d = w if d is None else d
        tip = w * 1.0 if tip is None else tip
        R = frame_axis(axis, spin)
        a = R[:, 1]
        base = v3(*base)
        if sink > 0:
            reach = abs(R[1, 0]) * w / 2 + abs(R[1, 2]) * d / 2
            if min(w, d) >= 0.32:   # prism B (turned 45 degrees) reaches lower
                RB_ = R @ gg.ry(math.radians(45))
                bs_ = ridge * min(w, d) / 2 * math.sqrt(2)
                reach = max(reach, (abs(RB_[1, 0]) + abs(RB_[1, 2])) * bs_ / 2)
            if a[1] > 1e-3:
                sink = max(0.0, min(sink, (base[1] - 0.01 - reach) / a[1]))
        if a[1] > 1e-3 and sink == 0.0:   # a crystal standing on the ground: lift it so no corner goes below y = 0
            reach = abs(R[1, 0]) * w / 2 + abs(R[1, 2]) * d / 2
            if base[1] - reach < 0.004:
                base = base + v3(0, 0.004 + reach - base[1], 0)
        base = base - a * sink
        L = length + sink
        small = min(w, d) < 0.32
        fc = faces or (CRY if not small else CRY_SMALL)
        self.obox(bone, name, base + a * L / 2, R, (w, L, d), None, faces=fc, glow=glow)
        bs = 0.0
        if not small:
            bs = ridge * min(w, d) / 2 * math.sqrt(2)
            RB = R @ gg.ry(math.radians(45))
            self.obox(bone, name + "_b", base + a * L / 2, RB, (bs, L - 0.06, bs), None, faces=fc, glow=glow)
        for sgn, t, yb in ((1, tip, L), (-1, bottom, 0.0)):
            if t <= 0:
                continue
            tag = "%s_%s" % (name, "tip" if sgn > 0 else "bot")
            self._facets(bone, tag, base, R, yb, w / 2, d / 2, t, sgn, facet[0], glow)
            if not small:
                yB = yb - sgn * 0.03
                self._facets(bone, tag + "b", base, R @ gg.ry(math.radians(45)), yB, bs / 2, bs / 2, t + 0.03, sgn,
                             facet[1], glow)
        return base + a * (L + tip)

    def _facets(self, bone, name, base, R, yb, hx, hz, t, sgn, mat, glow, th=0.02):
        """The four facets of a pyramid on a box of half-widths hx (local x) / hz (local z) whose end is at local
        y = yb, apex at yb + sgn * t: thin tilted slabs whose outer face lies on the pyramid face and maps a
        cut-out triangle (only that face is drawn): the four triangles meet on the hips and at the apex."""
        Yl = v3(0, 1, 0)
        for q in range(4):
            ang = math.radians(90 * q)
            o = v3(math.cos(ang), 0, math.sin(ang))
            a_, wid = (hx, 2 * hz) if q % 2 == 0 else (hz, 2 * hx)
            sv = -o * a_ + Yl * sgn * t
            Ls = float(np.linalg.norm(sv))
            sv = sv / Ls
            n = norm(o * t + Yl * sgn * a_)
            e1 = np.cross(sv, n)
            Rl = np.column_stack([e1, sv, n])
            P = o * a_ * 0.5 + Yl * (yb + sgn * t * 0.5)
            c = P - n * (th / 2)
            faces = {s_: None for s_ in SEM}
            faces["+z"] = ("pic", mat)
            nm = ("glow_cut_" if glow else "cut_") + "%s_f%d" % (name, q)
            self.obox(bone, nm, base + R @ c, R @ Rl, (wid, Ls, th), None, faces=faces, glow=False)

    def _core(self, bone, name, base, R, yb, hx, hz, t, sgn, n, glow, fc):
        """Inscribed stepped core of a pyramid (fills the hips between the facet slabs)."""
        fr = [(0.0, 0.5), (0.45, 0.8)][:n] if n > 1 else [(0.0, 0.6)]
        for i, (f0, f1) in enumerate(fr):
            y0 = yb - sgn * (0.07 if i == 0 else 0.0) + sgn * t * f0
            y1 = yb + sgn * t * f1
            k = max(0.12, 1 - f1) * 0.92
            c = v3(0, (y0 + y1) / 2, 0)
            self.obox(bone, "%s_%d" % (name, i), base + R @ c, R, (max(0.035, 2 * hx * k), abs(y1 - y0), max(0.035, 2 * hz * k)),
                      None, faces=fc, glow=glow)

    def pyramid(self, bone, name, centre, half, height, mat="cap_stone", core="cap_stone"):
        """A faceted stone pyramid (obelisk pyramidion) on a square of half-width `half` at centre (x, y, z)."""
        R = np.eye(3)
        base = v3(*centre)
        self._facets(bone, name, base, R, 0.0, half, half, height, 1, mat, False)
        fc = {s_: ("pic", core) for s_ in SEM}
        self._core(bone, name + "_core", base, R, 0.0, half * 0.9, half * 0.9, height * 0.8, 1, 2, False, fc)

    def rock(self, bone, name, x, z, w, h, d, y0=0.0, yaw=0.0, tilt=(0.0, 0.0), top=None, side=None):
        """A beveled rubble block, foot at y0 (yaw / tilt in degrees)."""
        R = gg.ry(math.radians(yaw)) @ gg.rx(math.radians(tilt[0])) @ gg.rz(math.radians(tilt[1]))
        k = zlib.crc32(name.encode()) % 3
        lit = self.light_fn(x, y0 + h / 2, z) if self.light_fn else 0
        if lit == "low":
            side, top = "rock_low", "rock_tl1"
        elif lit:
            side, top = ("rock_l1", "rock_l2")[lit - 1], ("rock_tl1", "rock_tl2")[lit - 1]
        side = side or ("rock_a", "rock_b", "rock_c")[k]
        top = top or ("rock_top", "rock_top2")[k % 2]
        faces = {s: ("pic", side) for s in SEM}
        faces["+y"] = ("pic", top)
        low = abs(R[1, 0]) * w / 2 + abs(R[1, 1]) * h / 2 + abs(R[1, 2]) * d / 2   # never below the ground
        cy = max(y0 + h / 2, low)
        c = self.obox(bone, name, (x, cy, z), R, (w, h, d), None, faces=faces)
        self.rocks.append((c, R, v3(x, cy, z), v3(w, h, d)))
        return c

    def lights_near(self, sources, r1=0.75, r2=1.35):
        """Baked light from point sources [(x, y, z)]: level 2 within r1, 1 within r2."""
        src = [v3(*p) for p in sources]

        def fn(x, y, z):
            dd = min(float(np.linalg.norm(v3(x, y, z) - p_)) for p_ in src)
            return 2 if dd < r1 else 1 if dd < r2 else 0
        self.light_fn = fn

    # ------------------------------------------------ variant details (only_<variant>_<name> bones)
    def on_face(self, bone, name, rock, side, along, down, wd, h, mat, th=0.06, glow=False):
        """A thin plate on a rock face: side = local axis index (0 x, 2 z) and sign (+1/-1), at `along` (-0.5..0.5 of
        the face width) and `down` (from the top edge); plate h tall, wd wide, thickness th (1/55 inside the face)."""
        c, R, C, S = rock
        ax, sg = side
        other = 2 if ax == 0 else 0
        n = R[:, ax] * sg
        ctr = C + n * (S[ax] / 2 + th / 2 - 0.018) + R[:, other] * (along * S[other]) + R[:, 1] * (S[1] / 2 - down - h / 2)
        size = [0, h, 0]
        size[ax] = th
        size[other] = wd
        return self.obox(bone, name, ctr, R, size, None, faces={s_: ("pic", mat) for s_ in SEM}, glow=glow)

    def on_top(self, bone, name, rock, fx, fz, ox, oz, mat, th=0.06, glow=False):
        """A thin slab on a rock's top (fx, fz = fraction of the top, ox, oz = offset fraction)."""
        c, R, C, S = rock
        ctr = C + R[:, 1] * (S[1] / 2 + th / 2 - 0.018) + R[:, 0] * (ox * S[0]) + R[:, 2] * (oz * S[2])
        return self.obox(bone, name, ctr, R, (S[0] * fx, th, S[2] * fz), None, faces={s_: ("pic", mat) for s_ in SEM}, glow=glow)

    def variant_details(self, rocks=None, seed=1, moss=0.55, blood=0.4, frost=0.5, runes=0.3, shards=2, shard_spots=None):
        """The four variants' own details on the rocks: only_impie_mousse (moss slabs and hanging moss),
        only_sang_coulures (blood running down the faces, pools on the tops), only_spectral_givre (frost caps and
        ice shards), only_necrotique_runes (glowing runes on faces and violet shards)."""
        rocks = self.rocks if rocks is None else rocks
        rng = random.Random(seed)
        bm, bb, bf, br = (self.bone("only_impie_mousse"), self.bone("only_sang_coulures"), self.bone("only_spectral_givre"),
                          self.bone("only_necrotique_runes"))
        sides = [(0, 1), (0, -1), (2, 1), (2, -1)]
        for i, rk in enumerate(rocks):
            S = rk[3]
            r = rng.random()
            if r < moss:
                self.on_top(bm, "moss_%d" % i, rk, rng.uniform(0.55, 0.85), rng.uniform(0.55, 0.85), rng.uniform(-0.1, 0.1),
                            rng.uniform(-0.1, 0.1), "moss")
                if S[1] > 0.22 and rng.random() < 0.6:
                    sd = rng.choice(sides)
                    self.on_face(bm, "moss_hang_%d" % i, rk, sd, rng.uniform(-0.25, 0.25), -0.02, rng.uniform(0.12, 0.22),
                                 min(S[1] * 0.6, rng.uniform(0.12, 0.24)), "moss")
            r = rng.random()
            if r < blood and S[1] > 0.18:
                sd = rng.choice(sides)
                self.on_face(bb, "drip_%d" % i, rk, sd, rng.uniform(-0.3, 0.3), -0.02, rng.uniform(0.06, 0.1),
                             min(S[1] * 0.8, rng.uniform(0.12, 0.3)), "blood")
                if rng.random() < 0.6:
                    self.on_top(bb, "pool_%d" % i, rk, rng.uniform(0.3, 0.5), rng.uniform(0.3, 0.5), rng.uniform(-0.2, 0.2),
                                rng.uniform(-0.2, 0.2), "blood")
            r = rng.random()
            if r < frost:
                self.on_top(bf, "frost_%d" % i, rk, rng.uniform(0.7, 0.92), rng.uniform(0.7, 0.92), 0.0, 0.0, "frost")
            r = rng.random()
            if r < runes and S[1] > 0.2:
                sd = rng.choice(sides)
                along = rng.uniform(-0.15, 0.15)
                self.on_face(br, "glow_rune_%d_v" % i, rk, sd, along, 0.05, 0.05, min(0.2, S[1] * 0.6), "rune", th=0.05, glow=True)
                self.on_face(br, "glow_rune_%d_h" % i, rk, sd, along, 0.09, 0.16, 0.045, "rune", th=0.08, glow=True)
        spots = shard_spots or []
        for k, (x, y, z) in enumerate(spots[:shards]):
            self.crystal(bf, "ice_%d" % k, (x, y, z), tilt_dir(rng.uniform(10, 30), rng.uniform(0, 360)), rng.uniform(0.12, 0.2),
                         rng.uniform(0.1, 0.14), tip=0.1, faces=FROST, facet=("tri_frost", "tri_frost"), sink=0.05)
            self.crystal(br, "shard_%d" % k, (x, y, z), tilt_dir(rng.uniform(10, 30), rng.uniform(0, 360)), rng.uniform(0.14, 0.22),
                         rng.uniform(0.11, 0.15), tip=0.12, sink=0.05)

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
        if not os.path.exists(png_path) or not _ATLAS_DONE:
            write_atlases()
            _ATLAS_DONE.append(1)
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
        st["pruned"] = prune_details(model)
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
                make_icon(model_for(model, v), tex_of(v), os.path.join(ASSETS, "textures/item/%s_%s.png" % (self.name, v)),
                          cam=icon_cam)
        print("%s: %d cubes, extent %s, %d colliders, light %d, resolve %s" % (
            self.name, len(model["elements"]), self.ext, len(self.colliders), light, st))
        self.model_json = model
        return model


# ---------------------------------------------------------------- textures, renders, icons
_TEX = {}


def model_for(model, variant):
    """The model as drawn for one variant: other variants' only_* bones (and their cubes) removed."""
    m = copy.deepcopy(model)
    drop = set()

    def collect(g):
        for c in g["children"]:
            if isinstance(c, dict):
                collect(c)
            else:
                drop.add(c)

    def walk(g):
        keep = []
        for c in g["children"]:
            if isinstance(c, dict):
                if c["name"].startswith("only_") and c["name"].split("_")[1] != variant:
                    collect(c)
                    continue
                walk(c)
            keep.append(c)
        g["children"] = keep
    for g in m["outliner"]:
        walk(g)
    m["elements"] = [e for e in m["elements"] if e["uuid"] not in drop]
    return m


def only_bones(model):
    out = []

    def walk(g):
        if g["name"].startswith("only_"):
            out.append(g["name"])
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c)
    for g in model["outliner"]:
        walk(g)
    return out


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
    extra = []
    for n in names:
        if n.startswith("only_") and n.split("_")[1] not in VARIANTS:
            extra.append("only_ bone of an unknown variant: " + n)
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
        mv = model_for(model, v)
        pose_pairs = []
        if rots:
            fs = DA.faces_of(DA.with_rot(mv, rots))
            pose_pairs = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in DA.parallel_pairs(fs)]
        rep = FA.audit(mv, tex, structure=False, verbose=False, dump=os.path.join(dump, v) if dump else None)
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
            if rep["defects"]:
                FA.print_report(rep)
                for p in pose_pairs[:10]:
                    print("     pose45: %s.%s ~ %s.%s d=%.4fpx" % p)
                for e in extra:
                    print("     ", e)
    return total, reps


def _delete_elements(model, uuids):
    uuids = set(uuids)
    model["elements"] = [e for e in model["elements"] if e["uuid"] not in uuids]

    def walk(g):
        g["children"] = [c for c in g["children"] if isinstance(c, dict) or c not in uuids]
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c)
    for g in model["outliner"]:
        walk(g)


def _hole_rays(model, tex, ppb=FA.PPB):
    """World rays (origin, direction) through the parasitic holes of the static model (forge_audit rules)."""
    fs = [f for f in DA.faces_of(model) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    rays = []
    k = max(1, int(round(ppb / 32)))
    for view, d in FA.VIEW_DIRS.items():
        cov, frame = FA.coverage(fs, tex, d, ppb)
        enc = DA.enclosed(cov)
        thick = FA.erode(enc, k)
        dd, r, u = FA.view_basis(d)
        for comp in FA.components(enc):
            area = len(comp) / ppb ** 2
            if area < FA.HOLE_AREA or not thick[comp[:, 0], comp[:, 1]].any():
                j, i = comp.mean(0)
                U, V = frame[0] + (i + 0.5) / ppb, frame[1] - (j + 0.5) / ppb
                rays.append((r * U + u * V, dd))
    return rays


def prune_details(model, verbose=False):
    """Variant details (only_* cubes) that make a defect in their variant are removed: a cube of a coplanar /
    near pair, or the detail cube nearest to the line of sight of a parasitic hole. Returns the number removed."""
    removed = 0
    for _ in range(40):
        bad = None
        for v in VARIANTS:
            mv = model_for(model, v)
            only = {}
            for f in DA.faces_of(mv):
                if any(n.startswith("only_") for n in f["chain"]):
                    only.setdefault(f["uuid"], []).append(f["centre"])
            if not only:
                continue
            for f, g, dd in DA.parallel_pairs(DA.faces_of(mv)):
                if f["uuid"] in only or g["uuid"] in only:
                    bad = f["uuid"] if f["uuid"] in only else g["uuid"]
                    break
            if bad:
                break
            for O, d in _hole_rays(mv, tex_of(v)):
                best = None
                for uid, cs in only.items():
                    X = np.mean(cs, axis=0)
                    w = X - O
                    dist = float(np.linalg.norm(w - np.dot(w, d) * d))
                    if dist < 0.6 and (best is None or dist < best[0]):
                        best = (dist, uid)
                if best:
                    bad = best[1]
                    break
            if bad:
                break
        if not bad:
            break
        _delete_elements(model, [bad])
        removed += 1
    return removed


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
        im = render(model_for(model, v), tex_of(v), W, W, cam)
        sh.paste(im, (8 + k * (W + 8), y))
        dr.text((12 + k * (W + 8), y + 4), LABEL[v], fill=(235, 225, 200))
    y += W + 6
    dr.text((8, y + 2), "3/4 arriere", fill=(200, 190, 170))
    y += 20
    for k, v in enumerate(VARIANTS):
        im = render(model_for(model, v), tex_of(v), W, H2, cam2)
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


AVANT = os.path.join(OUT, "a1_avant")


def sheet2(model, name, out, title=""):
    """Before / after: reference cell, the first pass (a1_avant: model + atlases saved before the second pass),
    the second pass (4 variants with their only_* details), a 3/4 back view and the icons."""
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    W, Wb, H2 = 330, 330, 230
    rw = W * 4 + 24
    ref = ref.resize((rw, int(ref.height * rw / ref.width)), Image.LANCZOS)
    cam = camera(model)
    cam2 = camera(model, yaw=150, pitch=28)
    old = None
    p_old = os.path.join(AVANT, "%s.bbmodel" % name)
    if os.path.exists(p_old):
        with open(p_old) as f:
            old = json.load(f)
    sh = Image.new("RGB", (rw + 16, 30 + ref.height + 3 * 24 + Wb + W + H2 + 120), (20, 19, 24))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 8), (title or name) + " - passe 2 (avant / apres)", fill=(240, 230, 200))
    y = 30
    sh.paste(ref, (8, y))
    y += ref.height + 4
    dr.text((8, y + 4), "AVANT (passe 1)", fill=(200, 160, 160))
    y += 22
    if old is not None:
        for k, v in enumerate(VARIANTS):
            tex = np.array(Image.open(os.path.join(AVANT, "necro_a_%s.png" % v)).convert("RGBA"))
            sh.paste(render(old, tex, Wb, Wb, camera(old)), (8 + k * (W + 8), y))
    y += Wb + 4
    dr.text((8, y + 4), "APRES (passe 2, details only_<variante> visibles)", fill=(160, 220, 160))
    y += 22
    for k, v in enumerate(VARIANTS):
        sh.paste(render(model_for(model, v), tex_of(v), W, W, cam), (8 + k * (W + 8), y))
        dr.text((12 + k * (W + 8), y + 4), LABEL[v], fill=(235, 225, 200))
    y += W + 4
    for k, v in enumerate(VARIANTS):
        sh.paste(render(model_for(model, v), tex_of(v), W, H2, cam2), (8 + k * (W + 8), y))
    y += H2 + 6
    for k, v in enumerate(VARIANTS):
        p = os.path.join(ASSETS, "textures/item/%s_%s.png" % (name, v))
        if os.path.exists(p):
            ic = Image.open(p).convert("RGBA").resize((80, 80), Image.NEAREST)
            bg = Image.new("RGB", (80, 80), (139, 139, 139))
            bg.paste(ic, (0, 0), ic)
            sh.paste(bg, (8 + k * (W + 8), y))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out)
    return out
