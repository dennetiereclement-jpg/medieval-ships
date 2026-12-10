#!/usr/bin/env python3
"""Patina of the caravans (1.49.0, team A): the one texture of the mud, the dust and the snow laid over a caravan, drawn
here (numpy + PIL).

Usage:  python3 tools/caravanes/patine_149.py [--preview out.png]

Writes src/main/resources/assets/medievalships/textures/misc/patine.png (256 x 256, RGBA, deterministic, seamless both
ways: the game repeats it over the faces at the model's own pixel size, one texel per model pixel).

  alpha  how thick the layer is at each texel, spread evenly from 0 to 1 (its histogram flattened): the game multiplies it
         by the vertex alpha and drops what falls under 0.1 (a cutout layer: what stays is opaque), so a low level shows
         only the thickest blotches and the freshest specks, a high level covers most (the game: 72 % at most for the
         mud, 45 % for the dust); a soft fractal of blotches (mud thrown by the wheels), a grain, scattered droplets;
  rgb    a light grey grain (0.78..1), darker where the layer is thick: the game tints it (dark brown mud, beige or ochre
         dust, white snow) by the vertex colour.

--preview writes a strip of the texture laid at five levels over a plain wall (to look at it without the game).
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships", "textures", "misc", "patine.png")
N = 256
SEED = 1490


def periodic_fractal(rng, n, beta, low, high):
    """Noise periodic both ways: white noise filtered in frequency (1/f^beta between low and high cycles per tile)."""
    white = rng.normal(size=(n, n))
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)
    r = np.sqrt(fx * fx + fy * fy)
    filt = np.where((r >= low) & (r <= high), 1.0 / np.maximum(r, 1.0) ** beta, 0.0)
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * filt))
    return out


def flatten(x):
    """Ranks of the values, 0..1: an even histogram (the game's levels then cover the texels evenly)."""
    order = np.argsort(x, axis=None)
    ranks = np.empty(x.size)
    ranks[order] = np.linspace(0, 1, x.size)
    return ranks.reshape(x.shape)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def droplets(rng, n, count):
    """Small round specks (1 to 2 texels), wrapped around the edges."""
    out = np.zeros((n, n))
    yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(count):
        cx, cy = rng.uniform(0, n, 2)
        rad = rng.uniform(0.6, 1.6)
        dx = np.minimum(np.abs(xx - cx), n - np.abs(xx - cx))
        dy = np.minimum(np.abs(yy - cy), n - np.abs(yy - cy))
        out = np.maximum(out, smooth(rad + 0.6, rad - 0.3, np.sqrt(dx * dx + dy * dy)) * rng.uniform(0.7, 1.0))
    return out


def texture():
    rng = np.random.default_rng(SEED)
    blotch = flatten(periodic_fractal(rng, N, 1.6, 7, 80))
    grain = flatten(periodic_fractal(rng, N, 0.3, 40, 180))
    drops = droplets(rng, N, 520)
    # the layer's thickness: blotches with a grain, the droplets on top, evenly spread from 0 to 1
    thick = flatten(0.78 * blotch + 0.22 * grain)
    alpha = np.clip(np.maximum(thick ** 1.15, drops * (0.55 + 0.45 * thick)), 0, 1)
    lum = 0.9 + 0.1 * (grain - 0.5) * 2 - 0.12 * smooth(0.65, 1.0, alpha)
    lum = np.clip(lum, 0.78, 1.0)
    img = np.zeros((N, N, 4), dtype=np.uint8)
    img[..., 0] = np.round(lum * 255)
    img[..., 1] = np.round(lum * 252)
    img[..., 2] = np.round(lum * 246)
    img[..., 3] = np.round(alpha * 255)
    return img


def preview(img, path):
    """The texture over a plain wall at five levels of mud (the game's cut under 0.1 included)."""
    a = img[..., 3] / 255.0
    rgb = img[..., :3] / 255.0
    mud = np.array([0.36, 0.27, 0.18])
    wall = np.array([0.62, 0.48, 0.33])
    tiles = []
    for level in (0.15, 0.3, 0.5, 0.75, 0.9):
        k = a * level
        k = np.where(k < 0.1, 0, k)[..., None]
        tiles.append(wall * (1 - k) + rgb * mud * k)
    strip = np.concatenate(tiles, axis=1)
    Image.fromarray(np.round(np.clip(strip, 0, 1) * 255).astype(np.uint8), "RGB").save(path)


def main():
    img = texture()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(img, "RGBA").save(OUT)
    print("wrote", OUT)
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(img, sys.argv[2])
        print("preview", sys.argv[2])


if __name__ == "__main__":
    main()
