#!/usr/bin/env python3
"""Ruts of the caravans (1.46.0): the decal texture of the wheels' tracks and the hoof prints, drawn here (numpy + PIL).

Usage:  python3 tools/caravanes/ornieres_146.py

Writes src/main/resources/assets/medievalships/textures/misc/ornieres.png (64 x 32, RGBA, deterministic):

  left half  (u 0..0.5)   a wheel's rut, across the width in u, along the track in v, seamless along v (each segment of
                          about a block shows one tile): a trough pressed in the middle, two low ridges of pushed-up
                          earth at its edges, a grain of small clods;
  right half (u 0.5..1)   a hoof print, the heel at v = 0 and the toe at v = 1: the horseshoe's ring pressed deep, open at
                          the heel, the sole and the frog shallower inside.

Grey levels and alpha only: the game tints them with the ground's own colour (its map colour, darkened) and fades them out.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships", "textures", "misc", "ornieres.png")
W, H = 32, 32


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def periodic_noise(rng, h, w, cycles):
    """Low-frequency noise periodic along v (rows): sums of sines with whole cycles over the tile's height."""
    v = np.arange(h)[:, None] / h
    u = np.arange(w)[None, :] / w
    out = np.zeros((h, w))
    for k in cycles:
        out += rng.uniform(0.5, 1.0) / k * np.sin(2 * np.pi * (k * v + rng.uniform(0, 1)) + 2 * np.pi * rng.uniform(0.5, 2.0) * u)
    m = np.max(np.abs(out))
    return out / m if m > 0 else out


def rut(rng):
    u = (np.arange(W)[None, :] + 0.5) / W
    v = np.zeros((H, 1))
    lum = np.ones((H, W))
    alpha = np.zeros((H, W)) + v
    # the trough: deepest in the middle, its edges soft
    trough = smooth(0.12, 0.3, u) * (1 - smooth(0.7, 0.88, u))
    # the ridges of earth pushed up at each edge
    ridge = np.exp(-((u - 0.1) / 0.06) ** 2) + np.exp(-((u - 0.9) / 0.06) ** 2)
    wobble = periodic_noise(rng, H, W, (1, 2, 3))
    alpha = np.clip(0.82 * trough + 0.32 * ridge + 0.08 * wobble * trough, 0, 1)
    lum = np.clip(0.78 - 0.1 * trough + 0.22 * ridge + 0.06 * wobble, 0, 1)
    # a grain of small clods (random per pixel: no structure, so no seam along v)
    grain = rng.uniform(-1, 1, (H, W))
    lum = np.clip(lum + 0.09 * grain, 0, 1)
    alpha = np.clip(alpha * (1 + 0.12 * grain), 0, 1)
    clods = rng.random((H, W)) < 0.035
    lum[clods] = np.clip(lum[clods] + 0.18, 0, 1)
    alpha[clods] = np.maximum(alpha[clods], 0.5)
    return lum, alpha


def hoof(rng):
    yy, xx = np.mgrid[0:H, 0:W]
    x = (xx + 0.5) / W * 2 - 1          # -1..1 across
    y = (yy + 0.5) / H * 2 - 1          # -1 (heel) .. 1 (toe)
    # the hoof's outline: a rounded shape, wider at the toe
    rx = 0.78 + 0.1 * (y + 1) / 2
    r = np.sqrt((x / rx) ** 2 + ((y - 0.05) / 0.9) ** 2)
    outline = 1 - smooth(0.92, 1.0, r)
    # the shoe: a ring near the outline, open at the heel (the two branches stop short of it)
    ring = smooth(0.62, 0.72, r) * (1 - smooth(0.9, 0.98, r))
    ring *= 1 - (1 - smooth(-0.6, -0.3, y)) * (1 - smooth(0.3, 0.55, np.abs(x)))
    # the frog: a V pointing to the toe, from the heel
    frog = (np.abs(x) < 0.32 * (0.55 - y)) * smooth(-0.9, -0.6, y) * (1 - smooth(0.25, 0.45, y))
    alpha = np.clip(0.38 * outline + 0.5 * ring - 0.12 * frog, 0, 1)
    lum = np.clip(0.86 - 0.22 * ring + 0.1 * frog, 0, 1)
    # the nail holes of the shoe, a few darker dots along the ring
    for side in (-1, 1):
        for t in (-0.25, 0.1, 0.42):
            ang = np.arcsin(np.clip(t, -1, 1))
            cx, cy = side * 0.67 * rx_at(t) * np.cos(ang * 0.4), t
            d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            dot = d < 0.07
            lum[dot] = np.clip(lum[dot] - 0.18, 0, 1)
            alpha[dot] = np.maximum(alpha[dot], 0.8)
    grain = rng.uniform(-1, 1, (H, W))
    lum = np.clip(lum + 0.06 * grain, 0, 1)
    alpha = np.clip(alpha * (1 + 0.1 * grain) * outline, 0, 1)
    return lum, alpha


def rx_at(y):
    return 0.78 + 0.1 * (y + 1) / 2


def main():
    rng = np.random.default_rng(1460)
    lum1, a1 = rut(rng)
    lum2, a2 = hoof(rng)
    lum = np.concatenate([lum1, lum2], axis=1)
    alpha = np.concatenate([a1, a2], axis=1)
    rgba = np.zeros((H, 2 * W, 4), dtype=np.uint8)
    g = np.round(lum * 255).astype(np.uint8)
    rgba[..., 0] = g
    rgba[..., 1] = g
    rgba[..., 2] = g
    rgba[..., 3] = np.round(alpha * 255).astype(np.uint8)
    rgba[rgba[..., 3] < 6] = 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(OUT, optimize=True)
    print("wrote", os.path.relpath(OUT, ROOT), rgba.shape[1], "x", rgba.shape[0])


if __name__ == "__main__":
    main()
