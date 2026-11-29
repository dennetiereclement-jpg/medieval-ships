#!/usr/bin/env python3
"""Control renders of the ghost ships: original and ghost side by side, by day (base texture) and by night
(base darkened + emissive mask added at full strength), 3/4 view and side view.

Same mesh as tools/preview.py (build_mesh: same transforms, UVs and animation rules as the mod's loader),
with two passes like the mod's ghost renderer: cut-out (alpha 255; alpha 0 discarded) then translucent
(0 < alpha < 255, sorted far to near, blended), the glow mask added over the visible surface.

Usage: python3 tools/ghost/ghost_preview.py OUT_DIR   (or generate_ghost_textures.py --preview --out=DIR)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import preview  # noqa: E402  (tools/preview.py)
import ghostlib as gl  # noqa: E402

DAY_BG = (150, 178, 204)
NIGHT_BG = (8, 11, 22)
NIGHT_DARK = 0.2


def _camera(eye, target):
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up = np.array([0, 1, 0.0]) if abs(fwd[1]) < 0.99 else np.array([0, 0, 1.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return eye, fwd, right, up


def render(quads, base, glow, W, H, eye, target, fov=None, ortho=None):
    """Returns (day, night) PIL images."""
    eye, fwd, right, up = _camera(eye, target)
    day = np.zeros((H, W, 3))
    day[:] = DAY_BG
    night = np.zeros((H, W, 3))
    night[:] = NIGHT_BG
    zbuf = np.full((H, W), np.inf)
    light = np.array([0.4, 0.8, -0.45])
    light /= np.linalg.norm(light)
    th, tw = base.shape[:2]

    def project(p):
        d = p - eye
        x, y, z = d @ right, d @ up, d @ fwd
        if ortho:
            s = W / ortho
            return np.array([W / 2 + x * s, H / 2 - y * s, z])
        f = (H / 2) / math.tan(math.radians(fov) / 2)
        return np.array([W / 2 + x * f / z, H / 2 - y * f / z, z])

    tris = []
    for corners, uvs, gflag, _ in quads:
        P = [project(c) for c in corners]
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n /= nn
        shade = 1.0 if gflag else 0.55 + 0.45 * abs(float(n @ light))
        for tri in ((0, 1, 2), (0, 2, 3)):
            tris.append(([P[i] for i in tri], [np.array(uvs[i]) for i in tri], shade))

    def raster(tri):
        (a, b, c), (ua, ub, uc), shade = tri
        if min(a[2], b[2], c[2]) <= 0.05:
            return None
        xmin, xmax = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
        ymin, ymax = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
        if xmin > xmax or ymin > ymax:
            return None
        xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9:
            return None
        w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / det
        w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / det
        w2 = 1 - w0 - w1
        mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not mask.any():
            return None
        if ortho:
            z = w0 * a[2] + w1 * b[2] + w2 * c[2]
            uu = w0 * ua[0] + w1 * ub[0] + w2 * uc[0]
            vv = w0 * ua[1] + w1 * ub[1] + w2 * uc[1]
        else:
            iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
            z = 1 / iz
            uu = (w0 * ua[0] / a[2] + w1 * ub[0] / b[2] + w2 * uc[0] / c[2]) * z
            vv = (w0 * ua[1] / a[2] + w1 * ub[1] / b[2] + w2 * uc[1] / c[2]) * z
        tx = np.clip(np.floor(uu).astype(int), 0, tw - 1)
        ty = np.clip(np.floor(vv).astype(int), 0, th - 1)
        return (slice(ymin, ymax + 1), slice(xmin, xmax + 1)), mask, z, base[ty, tx], glow[ty, tx], shade

    trans = []
    for i, tri in enumerate(tris):
        r = raster(tri)
        if r is None:
            continue
        sl, mask, z, col, gcol, shade = r
        a = col[..., 3]
        if ((a > 0) & (a < 250) & mask).any():
            trans.append((-float(np.mean([p[2] for p in tri[0]])), i))
        m = mask & (a >= 250) & (z < zbuf[sl])
        if not m.any():
            continue
        zbuf[sl][m] = z[m]
        rgb = col[..., :3] * shade
        g = gcol[..., :3] * (gcol[..., 3:] / 255.0)
        day[sl][m] = rgb[m]
        night[sl][m] = np.clip(rgb[m] * NIGHT_DARK + g[m], 0, 255)
    trans.sort()
    for _, i in trans:
        r = raster(tris[i])
        sl, mask, z, col, gcol, shade = r
        a = col[..., 3]
        m = mask & (a > 0) & (a < 250) & (z < zbuf[sl])
        if not m.any():
            continue
        al = (a / 255.0)[..., None]
        rgb = col[..., :3] * shade
        g = gcol[..., :3] * (gcol[..., 3:] / 255.0)
        dsub, nsub = day[sl], night[sl]
        dsub[m] = (dsub * (1 - al) + rgb * al)[m]
        nsub[m] = np.clip((nsub * (1 - al) + rgb * NIGHT_DARK * al) + g, 0, 255)[m]
    return (Image.fromarray(np.clip(day, 0, 255).astype(np.uint8)),
            Image.fromarray(np.clip(night, 0, 255).astype(np.uint8)))


def views_for(quads):
    pts = np.array([c for q in quads for c in q[0]])
    lo, hi = pts.min(0), pts.max(0)
    ctr = (lo + hi) / 2
    ext = hi - lo
    L = float(max(ext))
    d34 = np.array([-0.9, 0.5, 0.75])
    d34 /= np.linalg.norm(d34)
    return [
        ("3/4", dict(W=760, H=480, eye=tuple(ctr + d34 * L * 1.25), target=tuple(ctr - [0, ext[1] * 0.05, 0]), fov=45)),
        ("cote", dict(W=760, H=360, eye=tuple(ctr + np.array([-L * 3, 0, 0])), target=tuple(ctr),
                      ortho=float(max(ext[2], ext[1] * 2.1)) * 1.08)),
    ]


def label(im, text, night=False):
    ImageDraw.Draw(im).text((10, 8), text, fill=(235, 240, 230) if night else (20, 24, 30))
    return im


def make_sheets(ships, out_dir=None, anim=None):
    out_dir = out_dir or os.path.join(gl.ROOT, "build/ghost_preview")
    os.makedirs(out_dir, exist_ok=True)
    anim = anim or {"sail_furl": 0.0, "steer": 1.0, "row": 0.3, "flag_wave": 0.2, "sail_wind": 0.3}
    paths = []
    for s in ships:
        quads = preview.build_mesh(s["model"], anim)
        at = s["at"]
        empty = np.zeros_like(at.orig)
        rows = []
        for vname, kw in views_for(quads):
            od, on = render(quads, at.orig, empty, **kw)
            gd, gn = render(quads, at.out, at.glow, **kw)
            row = [label(od, "%s - original - jour - %s" % (s["orig_name"], vname)),
                   label(gd, "%s - fantome - jour - %s" % (s["name"], vname)),
                   label(on, "original - nuit", True),
                   label(gn, "fantome - nuit (base x%.1f + emissif)" % NIGHT_DARK, True)]
            rows.append(row)
        Wt = sum(im.width for im in rows[0][:2])
        Ht = sum(r[0].height for r in rows) * 2
        sheet = Image.new("RGB", (Wt, Ht), (20, 20, 26))
        y = 0
        for r in rows:  # day pair on one line, night pair below
            sheet.paste(r[0], (0, y))
            sheet.paste(r[1], (r[0].width, y))
            sheet.paste(r[2], (0, y + r[0].height))
            sheet.paste(r[3], (r[0].width, y + r[0].height))
            y += 2 * r[0].height
        p = os.path.join(out_dir, "%s_renders.png" % s["name"])
        sheet.save(p)
        paths.append(p)
        # atlas sheet: original | ghost (on a checker) | glow on black | alpha (red = partial, black = hole)
        H, W = at.orig.shape[:2]
        k = max(1, 512 // W)
        def over(arr):
            chk = ((np.indices(arr.shape[:2]).sum(0) // 4) % 2)[..., None] * 40 + 90.0
            a = arr[..., 3:] / 255.0
            return arr[..., :3] * a + chk * (1 - a)
        am = np.zeros((H, W, 3))
        a1 = at.out[..., 3]
        am[a1 == 255] = (230, 230, 230)
        am[(a1 > 0) & (a1 < 255)] = np.stack([a1, a1 * 0.3, a1 * 0.3], -1)[(a1 > 0) & (a1 < 255)]
        am[(at.orig[..., 3] > 0) & (a1 == 0)] = (0, 0, 0)
        am[(at.orig[..., 3] == 0)] = (40, 60, 90)
        g = at.glow[..., :3] * at.glow[..., 3:] / 255.0
        tiles = [over(at.orig), over(at.out), g, am]
        atlas = np.concatenate([np.kron(t, np.ones((k, k, 1))) for t in tiles], axis=1)
        p = os.path.join(out_dir, "%s_atlas.png" % s["name"])
        Image.fromarray(np.clip(atlas, 0, 255).astype(np.uint8)).save(p)
        paths.append(p)
        # icons, x8
        ic = np.concatenate([np.kron(over(gl.load_rgba(os.path.join(gl.ASSETS, "textures/item/%s.png" % s["orig_name"]))),
                                     np.ones((8, 8, 1))),
                             np.kron(over(s["icon"]), np.ones((8, 8, 1)))], axis=1)
        p = os.path.join(out_dir, "%s_icon.png" % s["name"])
        Image.fromarray(np.clip(ic, 0, 255).astype(np.uint8)).save(p)
        paths.append(p)
    for p in paths:
        print("planche:", p)
    return paths


if __name__ == "__main__":
    import generate_ghost_textures as gg
    make_sheets([gg.build_viking(), gg.build_sloop()], sys.argv[1] if len(sys.argv) > 1 else None)
