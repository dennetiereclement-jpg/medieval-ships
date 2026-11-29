"""Helpers for the ghost ship textures (1.35.0): UV usage maps read from the .bbmodel files, value noise,
colour ramps, masks (cracks, drips, tears) and the zone painters.

Everything works on numpy float arrays (H, W, 4) in 0..255. An `Atlas` holds the original texture
(read only), the new base texture `out` and the emissive mask `glow` (alpha 0 everywhere except the
texels that glow; RGB = straight glow colour, alpha = intensity).
"""
import json
import math
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")

# ---------------------------------------------------------------- colours


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def ramp(stops, t):
    t = np.clip(t, 0.0, 1.0)
    pos = np.array([p for p, _ in stops], float)
    cols = np.array([rgb(c) for _, c in stops])
    out = np.empty(t.shape + (3,))
    for ch in range(3):
        out[..., ch] = np.interp(t, pos, cols[:, ch])
    return out


def mix(a, b, f):
    f = np.asarray(f, float)
    if f.ndim >= 1 and f.shape[-1] != 1:
        f = f[..., None]  # one factor per texel
    return a + (np.asarray(b, float) - a) * f


# Palettes (dark aged wood, spectral paint, verdigris, blackened iron, spectral scales, ghost cloth)
WOOD_BLACK = [(0, "070b0e"), (0.35, "141e23"), (0.7, "24333a"), (1, "3d5054")]
WOOD_DARK = [(0, "0b1115"), (0.35, "1a262c"), (0.7, "2f4046"), (1, "4f6464")]
WOOD_MID = [(0, "10181b"), (0.4, "263538"), (0.75, "445652"), (1, "687c76")]
WOOD_GREY = [(0, "161f21"), (0.4, "34423f"), (0.75, "56665e"), (1, "7f8f84")]
SPECTRAL_TEAL = [(0, "082630"), (0.35, "11505c"), (0.7, "1c8790"), (1, "48c8c0")]
SPECTRAL_BLUE = [(0, "0a1f38"), (0.35, "12466e"), (0.7, "1d7ea2"), (1, "50c4d6")]
NAVY = [(0, "070f1c"), (0.5, "13263e"), (1, "24466a")]
VERDIGRIS = [(0, "11211c"), (0.3, "214e44"), (0.6, "3a836e"), (0.85, "6cba9e"), (1, "b0e6cc")]
IRON = [(0, "0b0f11"), (0.4, "1c2528"), (0.75, "344246"), (1, "566868")]
SCALES = [(0, "05141a"), (0.3, "0d3842"), (0.6, "1c727a"), (0.85, "41b6b0"), (1, "9eeedf")]
SCALES_DARK = [(0, "030b10"), (0.35, "0a2830"), (0.7, "15535c"), (1, "3a9a98")]
BONE = [(0, "4a6a6c"), (0.5, "9fc4c0"), (1, "e4f8f2")]
CLOTH = [(0, "6f8c8e"), (0.45, "a9c5c3"), (0.8, "d2e6e1"), (1, "eef8f4")]

GLOW_CYAN = rgb("6af4ff")
GLOW_TURQ = rgb("3ff0c6")
GLOW_ECTO = rgb("a6ff9e")
GLOW_PALE = rgb("dcfff6")
ECTO = rgb("7fe8b8")

# ---------------------------------------------------------------- noise and masks


def value_noise(h, w, cell, rng):
    cell = max(1, int(cell))
    g = rng.random((h // cell + 2, w // cell + 2))
    ys, xs = np.arange(h) / cell, np.arange(w) / cell
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = g[y0][:, x0], g[y0][:, x0 + 1]
    c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(h, w, rng, cell=8, octaves=3):
    tot, amp, s = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        tot += amp * value_noise(h, w, cell / (2 ** o), rng)
        s += amp
        amp *= 0.5
    return tot / s


def shift(m, dy, dx, fill=False):
    out = np.full_like(m, fill)
    h, w = m.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = m[ys, xs]
    return out


def dilate(m, r=1):
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            o |= shift(out, dy, dx)
        out = o
    return out


def dist_to(m, rmax=6):
    """Manhattan distance (capped at rmax+1) of every texel to the nearest texel of mask m."""
    d = np.full(m.shape, rmax + 1, int)
    cur = m.copy()
    d[cur] = 0
    for r in range(1, rmax + 1):
        cur = dilate(cur, 1)
        d[(d > r) & cur] = r
    return d


def crack_mask(h, w, rng, n, length=(6, 18), vertical=False, branch=0.12):
    """Cracks along the grain: random walks that keep close to the grain direction, a few branches.
    Returns an intensity map (1 = crack core, 0.5 = its thinner tail)."""
    m = np.zeros((h, w))
    base = math.pi / 2 if vertical else 0.0
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        ang = base + rng.normal(0, 0.25) + (math.pi if rng.random() < 0.5 else 0)
        L = int(rng.integers(*length))
        stack = [(x, y, ang, L)]
        while stack:
            x, y, ang, L = stack.pop()
            for i in range(L):
                xi, yi = int(x) % w, int(y) % h
                m[yi, xi] = max(m[yi, xi], 1.0 if i < L * 0.7 else 0.55)
                ref = base if math.cos(ang - base) > 0 else base + math.pi
                ang += rng.normal(0, 0.35) + 0.25 * math.sin(ref - ang)
                x += math.cos(ang)
                y += math.sin(ang)
                if rng.random() < branch / 6 and L > 6:
                    stack.append((x, y, ang + rng.choice([-0.9, 0.9]), int(L * 0.4)))
    return m


def drip_mask(h, w, rng, n, maxlen, down=1):
    """Ectoplasm drips from one edge of the region (v=0 when down=1): a thin streak, wider at the
    top, ending in a drop. Intensity 1 at the top fading to 0.45 at the tip."""
    m = np.zeros((h, w))
    for _ in range(n):
        x = int(rng.integers(0, w))
        L = int(rng.integers(max(2, maxlen // 3), maxlen + 1))
        for y in range(min(L, h)):
            yy = y if down > 0 else h - 1 - y
            val = 1.0 - 0.55 * y / max(1, L)
            m[yy, x] = max(m[yy, x], val)
            if y < L * 0.5 and x + 1 < w:
                m[yy, x + 1] = max(m[yy, x + 1], val * 0.8)
        ty = min(L, h - 1) if down > 0 else max(0, h - 1 - L)
        for dx in (-1, 0, 1):
            if 0 <= x + dx < w:
                m[ty, x + dx] = max(m[ty, x + dx], 0.6)
    return m


# ---------------------------------------------------------------- UV usage from the model


def model_faces(path):
    """List of textured faces: chain of bone names (root first), cube name, face name, UV rect."""
    m = json.load(open(path))
    els = {e["uuid"]: e for e in m["elements"]}
    out = []

    def emit(e, chain):
        for fn, f in e["faces"].items():
            if f.get("texture") is None:
                continue
            u1, v1, u2, v2 = f["uv"]
            out.append(dict(chain=chain, cube=e["name"], face=fn,
                            rect=(min(u1, u2), min(v1, v2), max(u1, u2), max(v1, v2))))

    def walk(g, chain):
        if isinstance(g, str):
            emit(els[g], chain)
            return
        chain = chain + [g["name"]]
        for c in g["children"]:
            walk(c, chain)

    for g in m["outliner"]:
        walk(g, [])
    return m, out


def rect_slices(rect, W, H):
    x0, y0, x1, y1 = rect
    a = int(math.floor(x0 + 1e-4))
    b = max(a + 1, int(math.ceil(x1 - 1e-4)))
    c = int(math.floor(y0 + 1e-4))
    d = max(c + 1, int(math.ceil(y1 - 1e-4)))
    return slice(max(0, c), min(H, d)), slice(max(0, a), min(W, b))


def usage_maps(faces, W, H, classify):
    """category -> bool (H, W): texels sampled by at least one face of that category."""
    maps = {}
    for f in faces:
        cat = classify(f)
        m = maps.setdefault(cat, np.zeros((H, W), bool))
        ys, xs = rect_slices(f["rect"], W, H)
        m[ys, xs] = True
    return maps


def only(maps, cats):
    """Texels used by the categories `cats` and by no other category."""
    cats = set(cats)
    first = next(iter(maps.values()))
    yes = np.zeros_like(first)
    no = np.zeros_like(first)
    for k, m in maps.items():
        if k in cats:
            yes |= m
        else:
            no |= m
    return yes & ~no


# ---------------------------------------------------------------- atlas and painters


class Atlas:
    def __init__(self, orig, maps, seed):
        self.orig = orig.astype(float)
        self.H, self.W = orig.shape[:2]
        self.out = np.zeros_like(self.orig)
        self.glow = np.zeros_like(self.orig)
        self.maps = maps
        self.rng = np.random.default_rng(seed)
        self.painted = np.zeros((self.H, self.W), bool)

    def sl(self, reg):
        u, v, w, h = reg
        return slice(v, v + h), slice(u, u + w)

    def lum(self, reg):
        o = self.orig[self.sl(reg)]
        L = 0.299 * o[..., 0] + 0.587 * o[..., 1] + 0.114 * o[..., 2]
        vis = o[..., 3] > 0
        if not vis.any():
            return np.zeros(L.shape)
        lo, hi = np.percentile(L[vis], 2), np.percentile(L[vis], 98)
        return np.clip((L - lo) / max(1.0, hi - lo), 0, 1)

    def put(self, reg, col, alpha=None):
        ys, xs = self.sl(reg)
        a0 = self.orig[ys, xs, 3]
        a = a0 if alpha is None else alpha
        jit = self.rng.normal(0, 2.2, col.shape)
        self.out[ys, xs, :3] = np.where((a > 0)[..., None], np.clip(col + jit, 0, 255), 0)
        self.out[ys, xs, 3] = a
        self.painted[ys, xs] = True

    def put_glow(self, reg, mask, col, inten):
        ys, xs = self.sl(reg)
        g = self.glow[ys, xs]
        a = np.clip(np.broadcast_to(np.asarray(inten, float), mask.shape) * 255, 0, 255)
        base_a = self.out[ys, xs, 3] if self.painted[ys, xs].all() else self.orig[ys, xs, 3]
        mask = mask & (base_a > 0) & (a > g[..., 3])
        c = np.broadcast_to(np.asarray(col, float), mask.shape + (3,))
        g[..., :3][mask] = c[mask]
        g[..., 3][mask] = a[mask]

    def noise(self, h, w, cell=8, octaves=3):
        return fbm(h, w, self.rng, cell, octaves)


def joints_of(L, thr=0.22):
    """Dark lines of the original (plank seams, joints): they keep the planks lined up on the model."""
    return L < thr


def paint_wood(at, reg, stops, cracks=6, crack_glow=0.35, glow_col=GLOW_TURQ, joint_glow=0.0, drips=0,
               drip_len=10, barnacles=0.0, vertical=False, worn=0.0, contrast=0.6):
    """Dark aged wood: grain and planks from the original, re-lit through `stops`, split along the
    grain (some splits leak a spectral light), worn patches, ectoplasm drips, barnacles at the waterline."""
    ys, xs = at.sl(reg)
    h, w = reg[3], reg[2]
    rng = at.rng
    L = at.lum(reg)
    n = at.noise(h, w, 8)
    grain = at.noise(h, w, 2, 2)
    if vertical:
        streak = np.sin(np.arange(w)[None, :] * 1.7 + 3 * at.noise(h, w, 6, 1)) * 0.5 + 0.5
    else:
        streak = np.sin(np.arange(h)[:, None] * 1.7 + 3 * at.noise(h, w, 6, 1)) * 0.5 + 0.5
    t = 0.12 + contrast * L + 0.18 * (n - 0.5) + 0.12 * (grain - 0.5) + 0.07 * (streak - 0.5)
    if worn:
        t += worn * np.clip(at.noise(h, w, 12, 2) - 0.55, 0, 1) * 1.2
    col = ramp(stops, t)
    J = joints_of(L)
    col[J] = col[J] * 0.55
    cm = crack_mask(h, w, rng, cracks, length=(5, max(7, (h if vertical else w) // 2)), vertical=vertical)
    core = cm >= 0.99
    col[cm > 0] = col[cm > 0] * 0.35
    # the lit lip above each crack (fendu: the split wood catches the light)
    lip = shift(cm > 0, 1, 0) & (cm == 0)
    col[lip] = np.minimum(255, col[lip] * 1.25 + 6)
    glow = np.zeros((h, w), bool)
    inten = np.zeros((h, w))
    if crack_glow > 0 and cracks:
        sel = core & (at.noise(h, w, 10, 1) < crack_glow + 0.18)
        glow |= sel
        inten = np.maximum(inten, np.where(sel, 0.55 + 0.4 * at.noise(h, w, 3, 1), 0))
        col[sel] = mix(col[sel], glow_col, 0.55)
    if joint_glow > 0:
        segs = J & (at.noise(h, w, 9, 1) > 1 - joint_glow)
        glow |= segs
        inten = np.maximum(inten, np.where(segs, 0.45, 0))
        col[segs] = mix(col[segs], glow_col, 0.35)
    if barnacles:
        bott = (np.arange(h)[:, None] / h) > 0.55
        spots = bott & (at.noise(h, w, 2, 1) > 1 - barnacles)
        col[spots] = mix(col[spots], rgb("8aa49a"), 0.6)
        moss = bott & (at.noise(h, w, 5, 2) > 0.62)
        col[moss] = mix(col[moss], rgb("1f4a3c"), 0.45)
    if drips:
        dm = drip_mask(h, w, rng, drips, drip_len)
        d = dm > 0
        col[d] = mix(col[d], ECTO, (0.6 + 0.35 * dm[d]))
        glow |= d
        inten = np.maximum(inten, np.where(d, 0.3 + 0.35 * dm, 0))
    at.put(reg, col)
    gc = np.where((inten > 0)[..., None], glow_col, 0)
    at.put_glow(reg, glow & (inten > 0), gc, inten)
    return col


def paint_peeling(at, reg, paint, wood, peel=0.32, cracks=6, drips=6, drip_len=14, joint_glow=0.12,
                  glow_col=GLOW_TURQ, gloss_rows=None):
    """Spectral paint over dark planks: the paint keeps the plank shading of the original but has
    peeled off in patches (dark wood showing, a pale chipped rim), split planks, ectoplasm runs."""
    h, w = reg[3], reg[2]
    rng = at.rng
    L = at.lum(reg)
    n = at.noise(h, w, 8)
    t = 0.18 + 0.62 * L + 0.2 * (n - 0.5)
    col = ramp(paint, t)
    if gloss_rows is not None:
        g = np.isin(np.arange(h) % gloss_rows[0], gloss_rows[1])[:, None] & np.ones((1, w), bool)
        col[g] = mix(col[g], rgb("8fe8e0"), 0.18)
    pn = at.noise(h, w, 7, 3)
    peeled = pn > 1 - peel
    rim = dilate(peeled, 1) & ~peeled
    woodc = ramp(wood, 0.2 + 0.5 * L + 0.2 * (at.noise(h, w, 2, 2) - 0.5))
    col[peeled] = woodc[peeled]
    col[rim] = mix(col[rim], rgb("bfeee6"), 0.35)
    J = joints_of(L)
    col[J] = col[J] * 0.5
    cm = crack_mask(h, w, rng, cracks, length=(5, max(7, w // 2)))
    col[cm > 0] = col[cm > 0] * 0.3
    glow = np.zeros((h, w), bool)
    inten = np.zeros((h, w))
    segs = J & (at.noise(h, w, 9, 1) > 1 - joint_glow)
    sel = (cm >= 0.99) & (at.noise(h, w, 10, 1) < 0.5)
    glow |= segs | sel
    inten = np.maximum(inten, np.where(segs, 0.45, 0))
    inten = np.maximum(inten, np.where(sel, 0.7, 0))
    col[segs | sel] = mix(col[segs | sel], glow_col, 0.45)
    if drips:
        dm = drip_mask(h, w, rng, drips, drip_len)
        d = dm > 0
        col[d] = mix(col[d], ECTO, 0.6 + 0.35 * dm[d])
        glow |= d
        inten = np.maximum(inten, np.where(d, 0.3 + 0.4 * dm, 0))
    at.put(reg, col)
    at.put_glow(reg, glow, np.where((inten > 0)[..., None], glow_col, 0), inten)


def paint_metal(at, reg, stops, pits=0.08, patina=0.35, glow_frac=0.0):
    """Tarnished metal: the original relief re-lit through `stops`, blotches of pale patina, dark pits."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    t = 0.1 + 0.7 * L + 0.2 * (at.noise(h, w, 4) - 0.5)
    col = ramp(stops, t)
    pat = at.noise(h, w, 4, 2) > 1 - patina
    col[pat] = mix(col[pat], rgb("7cc8a8"), 0.45)
    pit = at.noise(h, w, 1, 1) > 1 - pits
    col[pit] = col[pit] * 0.45
    at.put(reg, col)
    if glow_frac:
        g = (L > 0.85) & (at.noise(h, w, 3, 1) > 1 - glow_frac)
        at.put_glow(reg, g, GLOW_CYAN, 0.5)


def paint_scales(at, reg, stops, rim_glow=0.12, crest=False):
    """Spectral dragon skin: the scale relief of the original through a teal ramp, a pale sheen on the
    lit scale roots, and a few scale rims that glow (more of them on the crest)."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    t = 0.05 + 0.85 * L + 0.12 * (at.noise(h, w, 6) - 0.5)
    col = ramp(stops, t)
    rims = L < 0.25
    sheen = L > 0.82
    col[sheen] = mix(col[sheen], GLOW_PALE, 0.25)
    sel = rims & (at.noise(h, w, 5, 1) > 1 - rim_glow)
    col[sel] = mix(col[sel], GLOW_CYAN, 0.5)
    at.put(reg, col)
    at.put_glow(reg, sel, GLOW_CYAN, 0.42 if not crest else 0.55)


def paint_rope(at, reg, stops=None, glow_every=7):
    """Ghost rope: pale grey-teal strands from the twist of the original, a luminous filament
    running along every few strands."""
    h, w = reg[3], reg[2]
    stops = stops or [(0, "1c2a2c"), (0.45, "5c7c7a"), (0.8, "9fbfb8"), (1, "cfe6df")]
    L = at.lum(reg)
    col = ramp(stops, 0.08 + 0.85 * L + 0.1 * (at.noise(h, w, 3) - 0.5))
    lit = (L > 0.78)
    yy, xx = np.mgrid[0:h, 0:w]
    sel = lit & (((xx + yy) % glow_every) == 0)
    col[sel] = mix(col[sel], GLOW_PALE, 0.5)
    at.put(reg, col)
    at.put_glow(reg, sel, GLOW_CYAN, 0.5)


def paint_glass(at, reg, frame=IRON, glass="7af7e6", core="e8fffa", glow=True):
    """Lantern glass: the frame (dark texels of the original) in blackened iron, the panes a spectral
    green-cyan that brightens towards the flame, all panes glowing."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.abs(xx - w / 2 + 0.5) / (w / 2) + np.abs(yy - h / 2 + 0.5) / (h / 2)
    pane = L > 0.35
    col = ramp(frame, 0.2 + 0.6 * L)
    gcol = mix(rgb(glass), rgb(core), np.clip(1.1 - d, 0, 1))
    col[pane] = gcol[pane]
    at.put(reg, col)
    if glow:
        at.put_glow(reg, pane, gcol, np.where(pane, 0.6 + 0.4 * np.clip(1 - d, 0, 1), 0))


def paint_flame(at, reg):
    """The spare `glow` cell of the atlas: a cold spectral flame (no face samples it on the galley)."""
    h, w = reg[3], reg[2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.abs(xx - w / 2 + 0.5) + np.abs(yy - h / 2 + 0.5)
    col = np.where((d < 5)[..., None], rgb("e6fffa"), rgb("62f0e0"))
    at.put(reg, col)
    at.put_glow(reg, np.ones((h, w), bool), col, 0.9)


def paint_cloth_roll(at, reg, stripes=False):
    """Furled ghost canvas on its spar: opaque (it is drawn with the spar), pale, faded stripes, the
    lashings in dark rope."""
    h, w = reg[3], reg[2]
    o = at.orig[at.sl(reg)]
    L = at.lum(reg)
    col = ramp(CLOTH, 0.25 + 0.6 * L + 0.15 * (at.noise(h, w, 4) - 0.5))
    if stripes:
        red = (o[..., 0] - o[..., 2]) > 50
        col[red] = mix(col[red], rgb("5f8790"), 0.45)
    lash = L < 0.2
    col[lash] = ramp(WOOD_DARK, 0.4 + 0.3 * at.noise(h, w, 2))[lash]
    mild = at.noise(h, w, 5, 2) > 0.7
    col[mild] = mix(col[mild], rgb("4f6d5e"), 0.3)
    at.put(reg, col)


def paint_ghost_sail(at, reg, allowed, rng, tears, foot_rag=6.0, leech_rag=0.0, keep_head=4, keep_luff=0,
                     stripes=False, rag_zone=None, emblem=None):
    """Pale torn sail for the translucent pass.

    allowed: bool mask (region) of the texels only sampled by sail faces: alpha < 255 and holes only there.
    tears: list of (cx, cy, rx, ry, angle) in region fractions: ragged holes.
    The foot (and the leech when leech_rag) is eaten away with a ragged edge; threads hang into every
    hole (frayed edges); the cloth alpha runs 140-200, thinner (100-130) where it is worn and along the
    tears; the bolt rope stays at 200. The rims of the tears glow."""
    ys, xs = at.sl(reg)
    h, w = reg[3], reg[2]
    o = at.orig[ys, xs]
    shape = o[..., 3] > 0
    L = at.lum(reg)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    fine = fbm(h, w, rng, 5, 3)
    jag = fbm(h, w, rng, 3, 3)
    holes = np.zeros((h, w), bool)
    for cx, cy, rx, ry, ang in tears:
        dx, dy = xx + 0.5 - cx * w, yy + 0.5 - cy * h
        ca, sa = math.cos(ang), math.sin(ang)
        a_ = (dx * ca + dy * sa) / (rx * w)
        b_ = (-dx * sa + dy * ca) / (ry * h)
        holes |= (a_ * a_ + b_ * b_ + 0.8 * (fine - 0.5) + 1.3 * (jag - 0.5)) < 1.0
    # ragged foot: the bottom of the cloth (of each column) eaten away
    col_noise = fbm(1, w, rng, 6, 3)[0]
    bottom = np.full(w, -1)
    for x in range(w):
        idx = np.nonzero(shape[:, x])[0]
        if len(idx):
            bottom[x] = idx.max()
    depth = foot_rag * (0.2 + 1.4 * col_noise) * (0.6 + 0.8 * (xx[0] % 7 < 3.5))
    eaten = (bottom[None, :] - yy) < depth[None, :]
    if rag_zone is not None:
        eaten &= rag_zone(xx / w, yy / h)
    holes |= eaten & shape
    if leech_rag:
        right = np.full(h, -1)
        for y in range(h):
            idx = np.nonzero(shape[y, :])[0]
            if len(idx):
                right[y] = idx.max()
        row_noise = fbm(h, 1, rng, 6, 3)[:, 0]
        ld = leech_rag * (0.2 + 1.4 * row_noise)
        holes |= ((right[:, None] - xx) < ld[:, None]) & shape
    holes &= shape & allowed
    holes[:keep_head, :] = False
    if keep_luff:
        holes[:, :keep_luff] = False
    # frayed threads hanging into the holes: every 3rd column from the cloth above, every 4th row from the side
    d_cloth = dist_to(~holes & shape, 5)
    hang = holes & (d_cloth <= 4) & (xx % 3 == 0) & shift(~holes | (d_cloth <= 3), 1, 0)
    side = holes & (d_cloth <= 2) & (yy % 4 == 1)
    threads = (hang | side) & (fine > 0.35)
    holes &= ~threads
    cloth = shape & ~holes
    d_hole = dist_to(holes, 4)
    # colour: pale grey-cyan, old stripes as a faint darker tone, mildew blotches, a few ectoplasm stains
    t = 0.45 + 0.4 * L + 0.15 * (fine - 0.5)
    col = ramp(CLOTH, t)
    if stripes:
        red = (o[..., 0] - o[..., 2]) > 40
        col[red] = mix(col[red], rgb("6f98a2"), 0.5)
    blot = fbm(h, w, rng, 14, 2)
    col[blot > 0.7] = mix(col[blot > 0.7], rgb("587a70"), 0.18)
    stain = fbm(h, w, rng, 6, 2) > 0.74
    col[stain] = mix(col[stain], ECTO, 0.35)
    bolt = L < 0.12
    col[bolt] = rgb("41585a")
    col[threads] = rgb("b7d0cc")
    if emblem is not None:
        em = emblem & cloth & allowed
        col[em] = mix(col[em], GLOW_CYAN, 0.55)
    else:
        em = np.zeros((h, w), bool)
    # alpha
    thin = fbm(h, w, rng, 10, 2)
    alpha = 150 + 50 * np.clip((thin - 0.3) / 0.5, 0, 1)
    alpha = np.where(thin < 0.33, 105 + 25 * thin / 0.33, alpha)
    alpha = np.where(d_hole <= 2, 100 + 10 * d_hole, alpha)
    alpha = np.where(bolt, 200, alpha)
    alpha = np.where(threads, 92 + 10 * (fine > 0.6), alpha)
    alpha = np.clip(alpha, 90, 200)
    alpha = np.where(holes | ~shape, 0, alpha)
    # outside `allowed` (shared texels, if any) the sail stays as opaque as the original
    alpha = np.where(allowed, alpha, o[..., 3])
    alpha = np.round(alpha)
    at.put(reg, col, alpha)
    rim = cloth & (d_hole == 1) & (fine > 0.3)
    gl = rim | em
    at.put_glow(reg, gl, GLOW_CYAN, np.where(rim, 0.5 + 0.35 * fine, 0.55))
    return holes, threads


def paint_ghost_flag(at, reg, allowed, rng, fly_side="right"):
    """Ghost pennant: pale faded cloth, its old cross a little darker, the fly end in tatters
    (alpha 0 between ragged tongues: cut-out, no partial alpha)."""
    ys, xs = at.sl(reg)
    h, w = reg[3], reg[2]
    o = at.orig[ys, xs]
    L = at.lum(reg)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    col = ramp(CLOTH, 0.35 + 0.45 * L + 0.2 * (at.noise(h, w, 4) - 0.5))
    cross = (o[..., 0] > 200) & (o[..., 2] > 180)
    col[~cross] = mix(col[~cross], rgb("4f7880"), 0.55)
    f = xx / w if fly_side == "right" else 1 - xx / w
    tongue = (np.sin(yy * 1.3 + 2 * fbm(h, w, rng, 3, 2)) * 0.5 + 0.5)
    cut = (f > 0.62 + 0.28 * tongue) | ((f > 0.45) & (fbm(h, w, rng, 2, 2) > 0.78))
    alpha = np.where(cut & allowed, 0, o[..., 3])
    at.put(reg, col, alpha)
    edge = (alpha > 0) & dilate(alpha == 0, 1) & (f > 0.4)
    at.put_glow(reg, edge & (fbm(h, w, rng, 2, 1) > 0.5), GLOW_CYAN, 0.45)


def rune_mask(h, w, cx, cy, size, glyph):
    """Very small runes drawn with 1 px strokes: glyph = list of segments in unit coords (-1..1)."""
    m = np.zeros((h, w), bool)
    for (x0, y0), (x1, y1) in glyph:
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * size * 2) + 2
        for i in range(n + 1):
            t = i / n
            x = cx + (x0 + (x1 - x0) * t) * size
            y = cy + (y0 + (y1 - y0) * t) * size
            xi, yi = int(round(x - 0.5)), int(round(y - 0.5))
            if 0 <= xi < w and 0 <= yi < h:
                m[yi, xi] = True
    return m


# A few Elder Futhark shapes (fehu, ansuz, thurisaz, algiz, tiwaz, othala)
RUNES = {
    "fehu": [((-0.5, -1), (-0.5, 1)), ((-0.5, -0.2), (0.5, -0.8)), ((-0.5, 0.3), (0.5, -0.3))],
    "ansuz": [((-0.4, -1), (-0.4, 1)), ((-0.4, -0.9), (0.5, -0.3)), ((-0.4, -0.3), (0.5, 0.3))],
    "thurisaz": [((-0.4, -1), (-0.4, 1)), ((-0.4, -0.5), (0.5, 0)), ((0.5, 0), (-0.4, 0.5))],
    "algiz": [((0, -1), (0, 1)), ((0, -0.1), (-0.7, -0.9)), ((0, -0.1), (0.7, -0.9))],
    "tiwaz": [((0, -1), (0, 1)), ((0, -1), (-0.7, -0.3)), ((0, -1), (0.7, -0.3))],
    "othala": [((0, -1), (0.6, -0.3)), ((0.6, -0.3), (0, 0.4)), ((0, 0.4), (-0.6, -0.3)), ((-0.6, -0.3), (0, -1)),
               ((0, 0.4), (0.7, 1)), ((0, 0.4), (-0.7, 1))],
}


def load_rgba(path):
    return np.array(Image.open(path).convert("RGBA")).astype(float)


def save_rgba(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGBA").save(path)
