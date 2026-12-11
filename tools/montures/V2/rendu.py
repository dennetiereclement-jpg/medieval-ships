"""Rendus hors jeu des véhicules V2 (1.50.0) : comparaisons avec les cases de référence, vues, icônes 32 x 32.

Lit le .bbmodel comme BbModel (mêmes transformations, rotations Z·Y·X, faces cachées absentes, faces « texture: null »
qui rendent l'autre côté visible) et dessine en logiciel : ciel, herbe, ombre portée, lumière du soleil, verres et
foyers en pleine lumière avec un halo. Une pose ({os: (rx, ry, rz)}) imite ce que le socle animera (voile au vent,
roues braquées).

    python3 tools/montures/V2/rendu.py <id> [--out <dossier>] [--ref <png>]
"""
import argparse
import base64
import io
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")

FACEDEF = {  # normale, sens u, sens v (repère Blockbench)
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
OPP = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}


def rotm(deg):
    a, b, c = [math.radians(d) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def load(mid):
    with open(os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % mid), encoding="utf-8") as f:
        model = json.load(f)
    p = os.path.join(ASSETS, "textures/entity/montures/%s.png" % mid)
    if os.path.exists(p):
        tex = np.array(Image.open(p).convert("RGBA")).astype(float)
    else:
        src = model["textures"][0]["source"].split(",", 1)[1]
        tex = np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA")).astype(float)
    return model, tex


def mesh(model, pose=None, offsets=None, hide=()):
    """Quads [(4 coins en blocs (x=-bbX/16, y, z=-bbZ/16), 4 uv, normale sortante, pleine lumière, double face)]."""
    pose = pose or {}
    offsets = offsets or {}
    elements = {e["uuid"]: e for e in model["elements"]}
    quads = []

    def walk(g, chain):
        if g["name"] in hide:
            return
        chain = [g] + chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
            else:
                emit(elements[ch], chain)

    def xf_point(p, chain):
        for g in chain:
            o = np.array(g["origin"], float)
            r = np.array(g.get("rotation", [0, 0, 0]), float) + np.array(pose.get(g["name"], (0, 0, 0)), float)
            p = (p - o) @ rotm(r).T + o + np.array(offsets.get(g["name"], (0, 0, 0)), float)
        return p

    def xf_dir(n, chain):
        for g in chain:
            r = np.array(g.get("rotation", [0, 0, 0]), float) + np.array(pose.get(g["name"], (0, 0, 0)), float)
            n = rotm(r) @ n
        return n

    def emit(e, chain):
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        o = np.array(e.get("origin", [0, 0, 0]), float)
        R = rotm(e.get("rotation", [0, 0, 0]))
        glow = e["name"].startswith("glow")
        faces = e["faces"]
        for fname, face in faces.items():
            if face.get("texture") is None:
                continue
            n, ud, vd = [np.array(x, float) for x in FACEDEF[fname]]
            opp = faces.get(OPP[fname])
            two = opp is not None and opp.get("texture") is None
            u1, v1, u2, v2 = face["uv"]
            pts = np.empty((4, 3))
            uvs = []
            for k, (cu, cv) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                p = np.empty(3)
                for ax in range(3):
                    if n[ax] != 0:
                        p[ax] = t[ax] if n[ax] > 0 else f[ax]
                    elif ud[ax] != 0:
                        lo, hi = (f[ax], t[ax]) if ud[ax] > 0 else (t[ax], f[ax])
                        p[ax] = lo + (hi - lo) * cu
                    else:
                        lo, hi = (f[ax], t[ax]) if vd[ax] > 0 else (t[ax], f[ax])
                        p[ax] = lo + (hi - lo) * cv
                pts[k] = R @ (p - o) + o
                uvs.append((u1 + (u2 - u1) * cu, v1 + (v2 - v1) * cv))
            pts = xf_point(pts, chain)
            nn = xf_dir(R @ n, chain)
            corners = pts * np.array([-1 / 16, 1 / 16, -1 / 16])
            normal = nn * np.array([-1, 1, -1])
            quads.append((corners, np.array(uvs), normal, glow, two))

    for g in model["outliner"]:
        walk(g, [])
    return quads


def _grass(xw, zw):
    """Herbe pixel art : un texel par 1/16 de bloc, tons tirés d'un hachage."""
    ix = np.floor(xw * 16).astype(np.int64)
    iz = np.floor(zw * 16).astype(np.int64)
    h = (ix * 73856093) ^ (iz * 19349663)
    h = (h ^ (h >> 13)) * 1274126177
    v = ((h >> 8) & 255) / 255.0
    base = np.array([88, 118, 46], float)
    dark = np.array([66, 94, 34], float)
    light = np.array([104, 136, 56], float)
    col = np.where((v < 0.33)[..., None], dark, np.where((v > 0.75)[..., None], light, base))
    return col


def _blur(a, r):
    if r <= 0:
        return a
    out = a.copy()
    for _ in range(3):
        c = np.cumsum(np.pad(out, ((r + 1, r), (0, 0), (0, 0)), mode="edge"), axis=0)
        out = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
        c = np.cumsum(np.pad(out, ((0, 0), (r + 1, r), (0, 0)), mode="edge"), axis=1)
        out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


def render(quads, tex, W, H, eye, target, fov=35.0, ortho=None, scene=True, ss=2, light=(0.55, 0.95, 0.4),
           bg=(34, 38, 50), bloom=0.55, night=False):
    """Image RGBA. scene : ciel, herbe et ombre ; sinon fond uni (bg) ou transparent (bg=None)."""
    W2, H2 = W * ss, H * ss
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up0 = np.array([0, 1.0, 0]) if abs(fwd[1]) < 0.99 else np.array([0, 0, 1.0])
    right = np.cross(fwd, up0)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    img = np.zeros((H2, W2, 3), float)
    alpha = np.zeros((H2, W2), float)
    zbuf = np.full((H2, W2), np.inf)
    glowbuf = np.zeros((H2, W2, 3), float)
    f = (H2 / 2) / math.tan(math.radians(fov) / 2) if not ortho else None
    s_o = W2 / ortho if ortho else None

    def project(P):
        d = P - eye
        x, y, z = d @ right, d @ up, d @ fwd
        if ortho:
            return np.stack([W2 / 2 + x * s_o, H2 / 2 - y * s_o, z], -1)
        return np.stack([W2 / 2 + x * f / z, H2 / 2 - y * f / z, z], -1)

    ground = np.zeros((H2, W2), bool)
    if scene:
        ys, xs = np.mgrid[0:H2, 0:W2]
        if ortho:
            origins = eye + ((xs - W2 / 2) / s_o)[..., None] * right - ((ys - H2 / 2) / s_o)[..., None] * up
            dirs = np.broadcast_to(fwd, origins.shape)
        else:
            dirs = fwd + ((xs - W2 / 2) / f)[..., None] * right - ((ys - H2 / 2) / f)[..., None] * up
            origins = np.broadcast_to(eye, dirs.shape)
        dy = dirs[..., 1]
        hit = dy < -1e-6
        tt = np.where(hit, -origins[..., 1] / np.where(hit, dy, -1), np.inf)
        hp = origins + dirs * tt[..., None]
        if night:
            sky_top, sky_hor = np.array([10, 14, 34.0]), np.array([28, 36, 66.0])
        else:
            sky_top, sky_hor = np.array([140, 182, 246.0]), np.array([186, 212, 252.0])
        k = np.clip(ys / H2 * 1.6, 0, 1)[..., None]
        img[:] = sky_top * (1 - k) + sky_hor * k
        hp = np.where(hit[..., None], hp, 0.0)
        g = _grass(hp[..., 0], hp[..., 2])
        fog = np.clip((tt - 6) / 40.0, 0, 0.55)[..., None]
        gcol = g * (1 - fog) + sky_hor * fog
        if night:
            gcol = gcol * 0.22
        img[hit] = gcol[hit]
        depth = tt if ortho else tt  # dirs·fwd = 1 : t est la profondeur de vue
        zbuf[hit] = depth[hit] * (1.0 if not ortho else 1.0)
        ground = hit.copy()
        alpha[:] = 1

    tw, th = tex.shape[1], tex.shape[0]

    def raster(P, uvs, cb):
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = P[tri[0]], P[tri[1]], P[tri[2]]
            if min(a[2], b[2], c[2]) <= 0.05:
                continue
            xmin = int(max(0, math.floor(min(a[0], b[0], c[0]))))
            xmax = int(min(W2 - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin = int(max(0, math.floor(min(a[1], b[1], c[1]))))
            ymax = int(min(H2 - 1, math.ceil(max(a[1], b[1], c[1]))))
            if xmin > xmax or ymin > ymax:
                continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            xs_, ys_ = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            w0 = ((b[1] - c[1]) * (xs_ - c[0]) + (c[0] - b[0]) * (ys_ - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs_ - c[0]) + (a[0] - c[0]) * (ys_ - c[1])) / det
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
            if not m.any():
                continue
            if ortho:
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                wa, wb, wc = w0, w1, w2
            else:
                iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
                z = 1 / iz
                wa, wb, wc = w0 / a[2] * z, w1 / b[2] * z, w2 / c[2] * z
            if uvs is None:
                cb(ymin, ymax, xmin, xmax, m, z, None, None)
            else:
                ua, ub, uc = uvs[tri[0]], uvs[tri[1]], uvs[tri[2]]
                uu = wa * ua[0] + wb * ub[0] + wc * uc[0]
                vv = wa * ua[1] + wb * ub[1] + wc * uc[1]
                cb(ymin, ymax, xmin, xmax, m, z, uu, vv)

    # ombre portée
    if scene and not night:
        shadow = np.zeros((H2, W2), bool)

        def cb_sh(y0, y1, x0, x1, m, z, uu, vv):
            shadow[y0:y1 + 1, x0:x1 + 1] |= m

        for corners, uvs, nrm, glow, two in quads:
            gp = corners - L[None, :] * (corners[:, 1:2] / L[1])
            gp[:, 1] = 0.0
            raster(project(gp), None, cb_sh)
        sm = shadow & ground
        smf = _blur(sm[..., None].astype(float), max(1, ss))[..., 0]
        img *= (1 - 0.42 * smf * ground)[..., None]

    for corners, uvs, nrm, glow, two in quads:
        P = project(corners)
        ctr = corners.mean(axis=0)
        view = (ctr - eye) if not ortho else fwd
        facing = float(nrm @ view) < 0
        if not facing and not two:
            continue
        n = nrm if facing else -nrm
        if glow:
            shade = 1.0
        else:
            dl = max(0.0, float(n @ L))
            shade = 0.48 + 0.52 * dl + (0.06 if n[1] > 0.5 else 0.0)
            if n[1] < -0.5:
                shade = 0.42
            if night:
                shade *= 0.28

        def cb(y0, y1, x0, x1, m, z, uu, vv, shade=shade, glow=glow):
            tx = np.clip(np.floor(uu).astype(int), 0, tw - 1)
            ty = np.clip(np.floor(vv).astype(int), 0, th - 1)
            col = tex[ty, tx]
            mm = m & (col[..., 3] > 127)
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            mm &= z < sub - 1e-6
            if not mm.any():
                return
            sub[mm] = z[mm]
            region = img[y0:y1 + 1, x0:x1 + 1]
            region[mm] = col[..., :3][mm] * shade
            alpha[y0:y1 + 1, x0:x1 + 1][mm] = 1
            gb = glowbuf[y0:y1 + 1, x0:x1 + 1]
            if glow:
                gb[mm] = col[..., :3][mm]
            else:
                gb[mm] = 0

        raster(P, uvs, cb)

    if bloom and glowbuf.any():
        r = max(2, int(min(W2, H2) * 0.018))
        halo = _blur(glowbuf, r) * bloom
        halo2 = _blur(glowbuf, r * 3) * bloom * (0.9 if night else 0.45)
        img = img + halo * np.array([1.0, 0.82, 0.55]) + halo2 * np.array([1.0, 0.7, 0.35])
        if bg is None and not scene:
            alpha = np.maximum(alpha, np.clip((halo.max(-1)) / 255.0 * 0.0, 0, 1))
    if not scene and bg is not None:
        bgc = np.array(bg, float)
        img = img * alpha[..., None] + bgc * (1 - alpha[..., None])
        alpha[:] = 1
    out = np.zeros((H2, W2, 4), float)
    out[..., :3] = np.clip(img, 0, 255)
    out[..., 3] = alpha * 255
    im = Image.fromarray(out.astype(np.uint8), "RGBA")
    if ss > 1:
        im = im.resize((W, H), Image.BOX)
    return im


def cam2(az, dist, eye_h, center=(0, 0, 0)):
    """Œil à la hauteur eye_h (blocs), à dist blocs à l'horizontale du centre ; az = 0 : flanc gauche, az > 0 : vers l'avant."""
    a = math.radians(az)
    return (center[0] + dist * math.cos(a), eye_h, center[2] + dist * math.sin(a))


def cam(az, el, dist, target, fov=None):
    """Caméra en orbite : az = 0 voit le flanc gauche (-X Blockbench = +x local), az > 0 tourne vers l'avant."""
    a, e = math.radians(az), math.radians(el)
    tx, ty, tz = target
    eye = (tx + dist * math.cos(e) * math.cos(a), ty + dist * math.sin(e), tz + dist * math.cos(e) * math.sin(a))
    return eye


_FONT = []


def font(size=14):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def label(im, text, xy=(10, 8), col=(250, 240, 210), size=16):
    d = ImageDraw.Draw(im)
    x, y = xy
    fnt = font(size)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((x + dx, y + dy), text, fill=(0, 0, 0), font=fnt)
    d.text(xy, text, fill=col, font=fnt)
    return im


def icon(quads, tex, view, size=32, ss=8):
    """Icône : rendu transparent sur-échantillonné, recadré, réduit, contour sombre d'un texel."""
    eye, target, fov = view
    big = render(quads, tex, 360, 360, eye, target, fov=fov, scene=False, bg=None, ss=1, bloom=0)
    a = np.array(big)
    ys, xs = np.nonzero(a[..., 3] > 0)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    pad = int(side * 0.04)
    box = (cx - side // 2 - pad, cy - side // 2 - pad, cx + side // 2 + pad, cy + side // 2 + pad)
    crop = big.crop(box)
    inner = size - 2
    sm = crop.resize((inner, inner), Image.LANCZOS)
    arr = np.array(sm).astype(float)
    al = arr[..., 3]
    # alpha net (pas de demi-transparence) ; contraste un peu relevé
    solid = al > 90
    rgb = arr[..., :3]
    rgb = np.clip((rgb - 128) * 1.12 + 128 + 6, 0, 255)
    out = np.zeros((size, size, 4), np.uint8)
    out[1:-1, 1:-1, :3] = rgb.astype(np.uint8)
    out[1:-1, 1:-1, 3] = np.where(solid, 255, 0)
    m = out[..., 3] > 0
    edge = np.zeros_like(m)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        edge |= np.roll(np.roll(m, dy, 0), dx, 1)
    edge &= ~m
    out[edge] = (24, 18, 12, 255)
    return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    mdl, tx = load(a.id)
    q = mesh(mdl)
    im = render(q, tx, 520, 654, cam(35, 18, 9, (0, 1.2, 0)), (0, 1.2, 0))
    im.save(os.path.join(a.out, "rendu_%s.png" % a.id))
