#!/usr/bin/env python3
"""Animated pixel-art textures of the three necromantic liquids (1.36.0) and the icons of their buckets.

Usage:  python3 tools/fluids/generate_fluid_textures.py [--check] [--preview=DIR]

Writes (deterministic: fixed seeds, same files on every run):

  textures/block/<id>_still.png + .mcmeta   16 x 16 frames, stacked vertically (the surface, seen from above)
  textures/block/<id>_flow.png  + .mcmeta   32 x 32 frames (the flowing / falling liquid: the pattern scrolls down by one
                                            pixel per frame, the game samples a 16 x 16 window of it, like water_flow)
  textures/item/seau_<id>.png               16 x 16 icon of the filled bucket

for <id> in sang, corruption_impie, essence_necrotique, under src/main/resources/assets/medievalships/. Nothing is
taken from the vanilla textures: no water tint, every texel is painted here from the liquid's own palette.

Every animation loops seamlessly (each moving layer travels a whole number of periods over the loop) and tiles in both
directions (periodic noise), so a basin, a river or a cascade shows no seam:

  sang                dark red to bordeaux, thick and rather opaque (alpha 236-246), organic swirls with darker clots,
                      dark glossy highlights, a few slow bubbles; flow: heavy vertical runs ("coulures"); slow
                      (3 ticks per frame, interpolated).
  corruption_impie    toxic green, murky (alpha 208-236), drifting dark specks, bright greenish glints, many small
                      bubbles swelling and bursting; flow: streaks carrying bubbles down (2 ticks per frame).
  essence_necrotique  deep violet with magenta and near-black, two families of energy filaments crossing and circulating,
                      a slight pulse of brightness (two per loop); flow: filaments running down (2 ticks per frame).

--check    verifies the written files (sizes, frame counts, alpha range, loop and tiling continuity) and exits 1 on a defect.
--preview  writes a contact sheet (frames enlarged, a 3 x 3 tiling of a still frame, the icons) into DIR.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships", "textures")

STILL_FRAMES = 32
FLOW_FRAMES = 32
IDS = ("sang", "corruption_impie", "essence_necrotique")
# ticks per frame: blood is the slowest, viscous
FRAMETIME = {"sang": (3, 3), "corruption_impie": (2, 2), "essence_necrotique": (2, 2)}  # (still, flow)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


# ---------------------------------------------------------------- periodic noise
class TileNoise:
    """Value noise on a torus: periodic with `period` pixels along both axes (cells x cells random values)."""

    def __init__(self, rng, period, cells_x, cells_y=None):
        self.cx = cells_x
        self.cy = cells_y or cells_x
        self.period = float(period)
        self.g = rng.random((self.cy, self.cx))

    def __call__(self, x, y):
        u = np.mod(x / self.period * self.cx, self.cx)
        v = np.mod(y / self.period * self.cy, self.cy)
        i0 = np.floor(u).astype(int) % self.cx
        j0 = np.floor(v).astype(int) % self.cy
        fu = u - np.floor(u)
        fv = v - np.floor(v)
        fu = fu * fu * (3 - 2 * fu)
        fv = fv * fv * (3 - 2 * fv)
        i1 = (i0 + 1) % self.cx
        j1 = (j0 + 1) % self.cy
        a = self.g[j0, i0] * (1 - fu) + self.g[j0, i1] * fu
        b = self.g[j1, i0] * (1 - fu) + self.g[j1, i1] * fu
        return a * (1 - fv) + b * fv


class Fbm:
    """A few octaves of TileNoise, normalised to about 0..1."""

    def __init__(self, rng, period, cells, octaves=3, aniso=1):
        self.layers = [TileNoise(rng, period, cells * (2 ** o), max(1, cells * (2 ** o) // aniso)) for o in range(octaves)]
        self.weights = [0.5 ** o for o in range(octaves)]

    def __call__(self, x, y):
        s = sum(w * n(x, y) for w, n in zip(self.weights, self.layers))
        return s / sum(self.weights)


def stretch(v, lo, hi):
    return np.clip((v - lo) / (hi - lo), 0.0, 1.0)


def quantize(v, palette, curve=1.0):
    """Indices of a value field 0..1 into a palette (pixel art: no blending between tones)."""
    n = len(palette)
    idx = np.clip(np.floor(np.power(np.clip(v, 0, 1), curve) * n), 0, n - 1).astype(int)
    return idx


def paint(idx, palette):
    pal = np.array([rgb(c) for c in palette])
    return pal[idx]


# ---------------------------------------------------------------- bubbles
def bubble_events(rng, count, size, frames, life_range):
    """Bubbles: (x, y, start frame, lifetime), wrapping around the loop."""
    ev = []
    for _ in range(count):
        ev.append((int(rng.integers(1, size - 1)), int(rng.integers(1, size - 1)), int(rng.integers(0, frames)),
                   int(rng.integers(life_range[0], life_range[1] + 1))))
    return ev


def draw_bubbles(img, alpha, events, frame, frames, light, ring, dark, size, rise=0.0, bubble_alpha=240):
    """Swell (one bright texel), open (a ring with a glint), burst (a dark dot), then nothing."""
    for (bx, by, start, life) in events:
        age = (frame - start) % frames
        if age >= life:
            continue
        y = int(round(by - rise * age)) % size
        x = bx % size
        p = age / max(1, life - 1)
        if p < 0.35:
            img[y, x] = light
            alpha[y, x] = bubble_alpha
        elif p < 0.85:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                img[(y + dy) % size, (x + dx) % size] = ring
                alpha[(y + dy) % size, (x + dx) % size] = bubble_alpha
            img[y, x] = light
        else:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                img[(y + dy) % size, (x + dx) % size] = dark
            img[y, x] = ring


# ---------------------------------------------------------------- the three liquids
SANG = ["240205", "330409", "45070c", "570a10", "6a0f15", "7e161c"]
SANG_GLOSS, SANG_SPEC, SANG_CLOT = rgb("8e242a"), rgb("ad3c42"), rgb("1a0103")

CORR = ["13290a", "1b3a0c", "254f10", "316614", "3f7e18", "4f971d"]
CORR_GLINT, CORR_BRIGHT, CORR_SPECK = rgb("98dc38"), rgb("c4f560"), rgb("122406")
CORR_BUBBLE_L, CORR_BUBBLE_R, CORR_BUBBLE_D = rgb("d6ff7a"), rgb("8fd23a"), rgb("1c3a0a")

ESS = ["0c0314", "1a0629", "290b3e", "3a1156", "4c1870", "60208a"]
ESS_MAG, ESS_MAG_HI, ESS_LINE, ESS_BLACK = rgb("a22ac4"), rgb("d050f0"), rgb("f0a0ff"), rgb("06010b")


def still_sang(frames):
    rng = np.random.default_rng(1361)
    a = Fbm(rng, 16, 2, 3)
    b = Fbm(rng, 16, 2, 3)
    clots = Fbm(rng, 16, 2, 2)
    events = bubble_events(rng, 3, 16, frames, (9, 13))
    y, x = np.mgrid[0:16, 0:16].astype(np.float64)
    out = []
    for f in range(frames):
        t = f / frames
        # slow viscous swirl: two layers drifting one period per loop in different directions, warped by each other
        wa = a(x - 16 * t, y + 16 * t)
        warp = 2.2 * np.sin(2 * math.pi * (wa + t))
        v = 0.55 * wa + 0.45 * b(x + warp + 16 * t, y - 0.5 * warp)
        v = stretch(v, 0.28, 0.74)
        idx = quantize(v, SANG, 1.05)
        img = paint(idx, SANG)
        alpha = np.full((16, 16), 238, dtype=np.int64)
        c = clots(x + 16 * t, y + 16 * t)
        img[c > 0.66] = SANG_CLOT * 0.5 + img[c > 0.66] * 0.5
        img[c > 0.72] = SANG_CLOT
        # dark glossy highlights, a few brighter speculars
        img[v > 0.86] = SANG_GLOSS
        alpha[v > 0.86] = 244
        img[v > 0.95] = SANG_SPEC
        alpha[v > 0.95] = 246
        draw_bubbles(img, alpha, events, f, frames, rgb("b44a50"), rgb("8a1c22"), rgb("1a0103"), 16, bubble_alpha=246)
        out.append((img, alpha))
    return out


def flow_sang(frames):
    rng = np.random.default_rng(1362)
    runs = Fbm(rng, 32, 4, 3, aniso=4)  # vertical runs: four times more cells across than along
    fine = Fbm(rng, 32, 8, 2, aniso=4)
    y, x = np.mgrid[0:32, 0:32].astype(np.float64)
    out = []
    for f in range(frames):
        v = 0.7 * runs(x, y - f) + 0.3 * fine(x, y - 2 * f)
        v = stretch(v, 0.3, 0.72)
        idx = quantize(v, SANG, 1.0)
        img = paint(idx, SANG)
        alpha = np.full((32, 32), 240, dtype=np.int64)
        img[v > 0.88] = SANG_GLOSS
        img[v > 0.96] = SANG_SPEC
        alpha[v > 0.88] = 246
        img[v < 0.08] = SANG_CLOT
        out.append((img, alpha))
    return out


def still_corruption(frames):
    rng = np.random.default_rng(2361)
    a = Fbm(rng, 16, 3, 3)
    b = Fbm(rng, 16, 4, 2)
    specks = rng.random((16, 16)) < 0.07  # murky specks: single texels drifting through
    events = bubble_events(rng, 7, 16, frames, (6, 10))
    y, x = np.mgrid[0:16, 0:16].astype(np.float64)
    out = []
    for f in range(frames):
        t = f / frames
        v = 0.6 * a(x + 16 * t, y) + 0.4 * b(x - 16 * t, y + 16 * t)
        v = stretch(v, 0.3, 0.72)
        idx = quantize(v, CORR, 0.95)
        img = paint(idx, CORR)
        alpha = np.full((16, 16), 212, dtype=np.int64)
        alpha[idx >= 4] = 218
        m = np.roll(np.roll(specks, int(round(16 * t)), axis=1), int(round(-16 * t)), axis=0)
        img[m] = CORR_SPECK
        alpha[m] = 226
        # luminous greenish glints
        img[v > 0.92] = CORR_GLINT
        img[v > 0.975] = CORR_BRIGHT
        alpha[v > 0.92] = 232
        draw_bubbles(img, alpha, events, f, frames, CORR_BUBBLE_L, CORR_BUBBLE_R, CORR_BUBBLE_D, 16, rise=0.25, bubble_alpha=236)
        out.append((img, alpha))
    return out


def flow_corruption(frames):
    rng = np.random.default_rng(2362)
    streaks = Fbm(rng, 32, 4, 3, aniso=4)
    fine = Fbm(rng, 32, 8, 2, aniso=2)
    events = bubble_events(rng, 8, 32, frames, (frames, frames))
    y, x = np.mgrid[0:32, 0:32].astype(np.float64)
    out = []
    for f in range(frames):
        v = 0.65 * streaks(x, y - f) + 0.35 * fine(x, y - 2 * f)
        v = stretch(v, 0.3, 0.72)
        idx = quantize(v, CORR, 0.95)
        img = paint(idx, CORR)
        alpha = np.full((32, 32), 214, dtype=np.int64)
        img[v > 0.9] = CORR_GLINT
        alpha[v > 0.9] = 230
        # bubbles carried down with the flow (one pixel per frame: they loop with it)
        for (bx, by, start, life) in events:
            yy = (by + f) % 32
            img[yy, bx] = CORR_BUBBLE_R
            img[(yy + 1) % 32, bx] = CORR_BUBBLE_L
            alpha[yy, bx] = 234
            alpha[(yy + 1) % 32, bx] = 234
        out.append((img, alpha))
    return out


def energy(x, y, t, warp, period):
    """Two families of diagonal filaments drifting across the tile, one each way, weakly warped: |sin| small on them."""
    p = 2 * math.pi / period
    e1 = np.abs(np.sin(p * (x + y) / 2 + 2 * math.pi * t + 0.9 * warp))
    e2 = np.abs(np.sin(p * (x - y) / 2 - 2 * math.pi * t + 0.7 * warp + 1.3))
    return e1, e2


def still_essence(frames):
    rng = np.random.default_rng(3361)
    a = Fbm(rng, 16, 2, 3)
    b = Fbm(rng, 16, 2, 2)
    y, x = np.mgrid[0:16, 0:16].astype(np.float64)
    out = []
    for f in range(frames):
        t = f / frames
        pulse = 0.08 * math.sin(2 * math.pi * 2 * t)  # two slight pulses per loop
        wa = a(x + 16 * t, y - 16 * t)
        v = 0.6 * wa + 0.4 * b(x - 16 * t, y)
        v = 0.15 + 0.6 * stretch(v, 0.3, 0.72) + pulse
        idx = quantize(v, ESS, 1.0)
        img = paint(idx, ESS)
        alpha = np.full((16, 16), 224, dtype=np.int64)
        img[v < 0.2] = ESS_BLACK
        warp = 2 * math.pi * b(x, y + 16 * t)
        e1, e2 = energy(x, y, t, warp, 16)
        glow = 1.0 + 0.25 * math.sin(2 * math.pi * 2 * t)
        halo = (e1 < 0.32 * glow) | (e2 < 0.22 * glow)
        core = (e1 < 0.14 * glow) | (e2 < 0.08 * glow)
        img[halo] = ESS_MAG
        img[core] = ESS_MAG_HI
        img[(e1 < 0.05 * glow)] = ESS_LINE
        alpha[halo] = 236
        alpha[core] = 246
        out.append((img, alpha))
    return out


def flow_essence(frames):
    rng = np.random.default_rng(3362)
    a = Fbm(rng, 32, 4, 3, aniso=4)
    b = Fbm(rng, 32, 2, 2)
    y, x = np.mgrid[0:32, 0:32].astype(np.float64)
    out = []
    for f in range(frames):
        t = f / frames
        pulse = 0.06 * math.sin(2 * math.pi * 2 * t)
        v = stretch(0.7 * a(x, y - f) + 0.3 * b(x, y - 2 * f), 0.3, 0.72) + pulse
        idx = quantize(v, ESS, 1.0)
        img = paint(idx, ESS)
        alpha = np.full((32, 32), 226, dtype=np.int64)
        img[v < 0.1] = ESS_BLACK
        # filaments running down with the flow: periodic in y over the 32 frames
        p = 2 * math.pi / 32
        w = b(x, y - f)
        e = np.abs(np.sin(p * 2 * x + 1.6 * np.sin(p * (y - f)) + 2.0 * w))
        img[e < 0.3] = ESS_MAG
        img[e < 0.14] = ESS_MAG_HI
        img[e < 0.05] = ESS_LINE
        alpha[e < 0.3] = 238
        alpha[e < 0.14] = 246
        out.append((img, alpha))
    return out


GENERATORS = {
    "sang": (still_sang, flow_sang),
    "corruption_impie": (still_corruption, flow_corruption),
    "essence_necrotique": (still_essence, flow_essence),
}


# ---------------------------------------------------------------- buckets
BUCKET = [
    "................",
    ".....kkkkkk.....",
    "...kk......kk...",
    "...OOOOOOOOOO...",
    "..OrLlLLLLLLrO..",
    "..OrLLLLLLDLrO..",
    "..OOrrrrrrDrOO..",
    "...OhmmmmmDdO...",
    "...OhmmmmmmdO...",
    "...OhmmmmmmdO...",
    "....OhmmmmdO....",
    "....OhmmmmdO....",
    "....OhmmmmdO....",
    ".....OOOOOO.....",
    "................",
    "................",
]
METAL = {"O": "232329", "r": "b8b8c2", "h": "d4d4dc", "m": "8c8c96", "d": "5a5a64", "k": "6a6a74"}
LIQUID = {
    "sang": {"L": "6a0f15", "l": "ad3c42", "D": "3a0408"},
    "corruption_impie": {"L": "4c9a1e", "l": "c4f560", "D": "264a0e"},
    "essence_necrotique": {"L": "5a1a85", "l": "e070ff", "D": "1a0629"},
}


def bucket_icon(fid):
    img = np.zeros((16, 16, 4), dtype=np.uint8)
    colors = dict(METAL)
    colors.update(LIQUID[fid])
    for yy, row in enumerate(BUCKET):
        for xx, ch in enumerate(row):
            if ch in colors:
                img[yy, xx, :3] = rgb(colors[ch]).astype(np.uint8)
                img[yy, xx, 3] = 255
    return Image.fromarray(img, "RGBA")


# ---------------------------------------------------------------- output
def stack(frames, size):
    sheet = np.zeros((size * len(frames), size, 4), dtype=np.uint8)
    for i, (img, alpha) in enumerate(frames):
        sheet[i * size:(i + 1) * size, :, :3] = np.clip(np.round(img), 0, 255).astype(np.uint8)
        sheet[i * size:(i + 1) * size, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(sheet, "RGBA")


def write_mcmeta(path, frametime):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"animation": {"frametime": frametime, "interpolate": True}}, f, indent=2)
        f.write("\n")


def generate():
    os.makedirs(os.path.join(ASSETS, "block"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "item"), exist_ok=True)
    for fid in IDS:
        still, flow = GENERATORS[fid]
        st, ft = FRAMETIME[fid]
        p = os.path.join(ASSETS, "block", fid + "_still.png")
        stack(still(STILL_FRAMES), 16).save(p, optimize=True)
        write_mcmeta(p + ".mcmeta", st)
        p = os.path.join(ASSETS, "block", fid + "_flow.png")
        stack(flow(FLOW_FRAMES), 32).save(p, optimize=True)
        write_mcmeta(p + ".mcmeta", ft)
        bucket_icon(fid).save(os.path.join(ASSETS, "item", "seau_" + fid + ".png"), optimize=True)
        print("written", fid)


def check():
    bad = []
    for fid in IDS:
        for kind, size, n in (("still", 16, STILL_FRAMES), ("flow", 32, FLOW_FRAMES)):
            p = os.path.join(ASSETS, "block", "%s_%s.png" % (fid, kind))
            im = np.array(Image.open(p).convert("RGBA")).astype(int)
            if im.shape != (size * n, size, 4):
                bad.append("%s: size %s, expected %dx%d" % (p, im.shape, size, size * n))
                continue
            a = im[:, :, 3]
            if a.min() < 180 or a.max() > 255:
                bad.append("%s: alpha %d..%d out of 180..255" % (p, a.min(), a.max()))
            meta = json.load(open(p + ".mcmeta", encoding="utf-8"))
            if meta.get("animation", {}).get("frametime", 0) < 1:
                bad.append(p + ".mcmeta: no animation")
            frames = [im[i * size:(i + 1) * size] for i in range(n)]
            # every frame differs from the next (animated), the last flows back into the first (loop)
            diffs = [np.abs(frames[i] - frames[(i + 1) % n])[:, :, :3].mean() for i in range(n)]
            if min(diffs) <= 0.0:
                bad.append("%s: two identical consecutive frames" % p)
            if diffs[-1] > 3 * (sum(diffs[:-1]) / (n - 1)) + 4:
                bad.append("%s: the loop jumps (%.1f vs %.1f)" % (p, diffs[-1], sum(diffs[:-1]) / (n - 1)))
            # tiling: the edge columns / rows are no more different than neighbouring columns inside
            f0 = frames[0][:, :, :3]
            inner = np.abs(f0[:, 1:] - f0[:, :-1]).mean()
            edge = np.abs(f0[:, 0] - f0[:, -1]).mean()
            if edge > 2.5 * inner + 6:
                bad.append("%s: visible seam left/right (%.1f vs %.1f)" % (p, edge, inner))
            inner = np.abs(f0[1:] - f0[:-1]).mean()
            edge = np.abs(f0[0] - f0[-1]).mean()
            if edge > 2.5 * inner + 6:
                bad.append("%s: visible seam top/bottom (%.1f vs %.1f)" % (p, edge, inner))
            # dominant hue of the liquid (not water blue): red for blood, green for corruption, violet for essence
            m = f0.reshape(-1, 3).mean(axis=0)
            hue_ok = {"sang": m[0] > m[1] + 20 and m[0] > m[2] + 15,
                      "corruption_impie": m[1] > m[0] + 15 and m[1] > m[2] + 20,
                      "essence_necrotique": m[2] > m[1] + 15 and m[0] > m[1] + 5}[fid]
            if not hue_ok:
                bad.append("%s: mean colour %s is not the liquid's" % (p, m.round()))
        p = os.path.join(ASSETS, "item", "seau_%s.png" % fid)
        im = np.array(Image.open(p).convert("RGBA"))
        if im.shape != (16, 16, 4) or not set(np.unique(im[:, :, 3])) <= {0, 255}:
            bad.append(p + ": icon must be 16x16 with alpha 0/255")
    for b in bad:
        print("DEFECT", b)
    print("check: %d defect(s)" % len(bad))
    return not bad


def preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    scale = 8
    tiles = []
    for fid in IDS:
        st = np.array(Image.open(os.path.join(ASSETS, "block", fid + "_still.png")).convert("RGBA"))
        fl = np.array(Image.open(os.path.join(ASSETS, "block", fid + "_flow.png")).convert("RGBA"))
        row = []
        for i in (0, 8, 16, 24):
            row.append(np.kron(st[i * 16:(i + 1) * 16], np.ones((scale * 2, scale * 2, 1), dtype=np.uint8)))
        tile = np.tile(st[0:16], (3, 3, 1))
        row.append(np.kron(tile, np.ones((scale * 2 // 3 + 1, scale * 2 // 3 + 1, 1), dtype=np.uint8))[:256, :256])
        for i in (0, 16):
            row.append(np.kron(fl[i * 32:(i + 1) * 32], np.ones((scale, scale, 1), dtype=np.uint8)))
        icon = np.array(Image.open(os.path.join(ASSETS, "item", "seau_" + fid + ".png")).convert("RGBA"))
        row.append(np.kron(icon, np.ones((16, 16, 1), dtype=np.uint8)))
        h = max(r.shape[0] for r in row)
        padded = [np.pad(r, ((0, h - r.shape[0]), (0, 8), (0, 0))) for r in row]
        tiles.append(np.concatenate(padded, axis=1))
    w = max(t.shape[1] for t in tiles)
    sheet = np.concatenate([np.pad(t, ((0, 8), (0, w - t.shape[1]), (0, 0))) for t in tiles], axis=0)
    bg = np.zeros_like(sheet)
    bg[:, :, :3] = 200
    bg[:, :, 3] = 255
    a = sheet[:, :, 3:4].astype(np.float64) / 255
    comp = (sheet[:, :, :3] * a + bg[:, :, :3] * (1 - a)).astype(np.uint8)
    Image.fromarray(comp, "RGB").save(os.path.join(out_dir, "liquides_planche.png"))
    print("preview:", os.path.join(out_dir, "liquides_planche.png"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--check"]:
        # only verify what is on disk
        sys.exit(0 if check() else 1)
    generate()
    ok = check()
    for a in args:
        if a.startswith("--preview="):
            preview(a.split("=", 1)[1])
    sys.exit(0 if ok else 1)
