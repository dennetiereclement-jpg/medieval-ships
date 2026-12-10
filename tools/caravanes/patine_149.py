#!/usr/bin/env python3
"""Patina of the caravans (1.49.0, team A): the textures of the mud, the dust and the snow laid over a caravan, drawn here
(numpy + PIL).

Usage:  python3 tools/caravanes/patine_149.py [--preview out.png]

Writes src/main/resources/assets/medievalships/textures/misc/patine_1.png .. patine_8.png (256 x 256, RGBA,
deterministic, seamless both ways: the game repeats them over the faces at the model's own pixel size, one texel per model
pixel). One field of thickness (a soft fractal of blotches, the mud thrown by the wheels, a grain, scattered droplets) cut
at eight shares: patine_k shows its thickest 12 k % of texels (12 % to 96 %), each one inside the next (more mud, the same
blotches grown).

  alpha  0 or 255: the game's entity layers drop a texel under 0.1 of the texture's own alpha, before the vertex colour
         (1.21.11), so the share covered is the texture's; the game picks the texture by the level, and the vertex alpha
         then fades the blotches (translucent layer) at the top of the band and towards the wheels' hubs;
  rgb    a light grey grain (0.78..1), darker where the layer is thick (0 where nothing shows): the game tints it (dark
         brown mud, beige or ochre dust, white snow) by the vertex colour.

--preview writes the eight textures laid over a plain wall in mud (to look at them without the game).
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships", "textures", "misc")
N = 256
# the shares of texels shown by patine_1 .. patine_8 (the game's CaravanPatinaMask.COVER_STEP)
STEP = 0.12
LEVELS = 8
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


def thickness():
    """The layer's thickness at each texel, 0..1: blotches with a grain, the droplets on top."""
    rng = np.random.default_rng(SEED)
    blotch = flatten(periodic_fractal(rng, N, 1.6, 7, 80))
    grain = flatten(periodic_fractal(rng, N, 0.3, 40, 180))
    drops = droplets(rng, N, 520)
    thick = flatten(0.78 * blotch + 0.22 * grain)
    alpha = np.clip(np.maximum(thick ** 1.15, drops * (0.55 + 0.45 * thick)), 0, 1)
    return flatten(alpha), grain


def textures():
    """The eight textures: the thickest share of the texels shown, opaque, in a grey grain."""
    thick, grain = thickness()
    lum = 0.9 + 0.1 * (grain - 0.5) * 2 - 0.12 * smooth(0.65, 1.0, thick)
    # in steps of 0.02 (the grain's look kept, the files half as large)
    lum = np.round(np.clip(lum, 0.78, 1.0) * 50) / 50
    out = []
    for k in range(1, LEVELS + 1):
        shown = thick >= 1 - STEP * k
        img = np.zeros((N, N, 4), dtype=np.uint8)
        img[..., 0] = np.where(shown, np.round(lum * 255), 0)
        img[..., 1] = np.where(shown, np.round(lum * 252), 0)
        img[..., 2] = np.where(shown, np.round(lum * 246), 0)
        img[..., 3] = np.where(shown, 255, 0)
        out.append(img)
    return out


def preview(imgs, path):
    """The eight textures over a plain wall in mud (opaque where shown)."""
    mud = np.array([0.36, 0.27, 0.18])
    wall = np.array([0.62, 0.48, 0.33])
    tiles = []
    for img in imgs:
        k = (img[..., 3:4] / 255.0)
        tiles.append(wall * (1 - k) + img[..., :3] / 255.0 * mud * k)
    strip = np.concatenate(tiles, axis=1)
    Image.fromarray(np.round(np.clip(strip, 0, 1) * 255).astype(np.uint8), "RGB").save(path)


def main():
    imgs = textures()
    os.makedirs(OUT, exist_ok=True)
    for k, img in enumerate(imgs, 1):
        path = os.path.join(OUT, "patine_%d.png" % k)
        Image.fromarray(img, "RGBA").save(path, optimize=True)
        print("wrote", path)
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        preview(imgs, sys.argv[2])
        print("preview", sys.argv[2])


if __name__ == "__main__":
    main()
