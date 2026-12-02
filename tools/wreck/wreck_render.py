"""Rasteriseur logiciel des epaves (1.38.0) : apercus, planches, icones.

Quads en blocs (repere du rendu Java), plusieurs textures (indice par quad), alpha decoupe (texels alpha < 128 ignores, comme
la couche cutout du jeu), ombrage Minecraft des entites (dessus 1.0, cotes z 0.8, cotes x 0.6, dessous 0.5), faces glow en
pleine lumiere, faces "dos" ignorees quand leur cube a la face opposee (le meme tri que MeshEmitter). Les quads de moins de
deux pixels sont poses en un point (rapide pour les navires de 20 000 cubes).

    import wreck_render as WR
    img = WR.render(Q, textures, 640, 400, eye=(x, y, z), target=(x, y, z), fov=40)   # Q : dict de tableaux (voir quads())
"""
import math

import numpy as np
from PIL import Image


def look(eye, target):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up = np.array([0, 1, 0.0]) if abs(fwd[1]) < 0.995 else np.array([0, 0, 1.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return eye, fwd, right, up


def render(Q, textures, W, H, eye, target, fov=40.0, ortho=None, bg=(26, 28, 34), light=1.0, night=False, glow_boost=1.0):
    """Q = {"P": (n, 4, 3) coins, "UV": (n, 4, 2) uv normalises, "T": (n,) texture, "G": (n,) glow, "S": (n,) deux faces,
    "N": (n, 3) normale}. textures = liste de tableaux H x W x 4. Rend une image PIL RGB."""
    P, UV, T, G, S, N = Q["P"], Q["UV"], Q["T"], Q["G"], Q["S"], Q["N"]
    eye, fwd, right, up = look(eye, target)
    img = np.zeros((H, W, 3), float)
    img[:] = bg
    zbuf = np.full((H, W), np.inf)
    if len(P) == 0:
        return Image.fromarray(img.astype(np.uint8))
    d = P - eye
    x, y, z = d @ right, d @ up, d @ fwd
    if ortho:
        s = W / ortho
        sx, sy = W / 2 + x * s, H / 2 - y * s
        sz = z
    else:
        f = (H / 2) / math.tan(math.radians(fov) / 2)
        zz = np.where(z > 0.05, z, 0.05)
        sx, sy = W / 2 + x * f / zz, H / 2 - y * f / zz
        sz = z
    # back faces (towards +normal away from the eye) skipped when the cube has the opposite face
    ctr = P.mean(1)
    view = (ctr - eye) if not ortho else np.broadcast_to(fwd, ctr.shape)
    behind = np.einsum("ij,ij->i", N, view) > 0
    keep = ~(behind & ~S)
    keep &= (sz.min(1) > 0.05)
    xmin, xmax = sx.min(1), sx.max(1)
    ymin, ymax = sy.min(1), sy.max(1)
    keep &= (xmax >= 0) & (xmin < W) & (ymax >= 0) & (ymin < H)
    idx = np.nonzero(keep)[0]
    # shading
    shade = np.where(G, 1.0, (0.6 * N[:, 0] ** 2 + 0.8 * N[:, 2] ** 2 + np.where(N[:, 1] > 0, 1.0, 0.5) * N[:, 1] ** 2) * light)
    if night:
        shade = np.where(G, 1.0 * glow_boost, shade)
    texs = [np.asarray(t) for t in textures]
    small = idx[((xmax[idx] - xmin[idx]) < 1.5) & ((ymax[idx] - ymin[idx]) < 1.5)]
    big = np.setdiff1d(idx, small)
    # small quads: one point (centre), nearest first is handled by the z test
    if len(small):
        cx = np.clip(sx[small].mean(1).astype(int), 0, W - 1)
        cy = np.clip(sy[small].mean(1).astype(int), 0, H - 1)
        cz = sz[small].mean(1)
        cu = UV[small].mean(1)
        order = np.argsort(-cz)
        for k in order:
            i = small[k]
            px, py = cx[k], cy[k]
            if cz[k] >= zbuf[py, px]:
                continue
            tex = texs[T[i] if T[i] < len(texs) else 0]
            th, tw = tex.shape[:2]
            tx = min(tw - 1, max(0, int(cu[k, 0] * tw)))
            ty = min(th - 1, max(0, int(cu[k, 1] * th)))
            c = tex[ty, tx]
            if c[3] < 128:
                continue
            zbuf[py, px] = cz[k]
            img[py, px] = c[:3] * shade[i]
    for i in big:
        tex = texs[T[i] if T[i] < len(texs) else 0]
        th, tw = tex.shape[:2]
        A = np.stack([sx[i], sy[i], sz[i]], 1)
        uv = UV[i]
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = A[tri[0]], A[tri[1]], A[tri[2]]
            x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if x0 > x1 or y0 > y1:
                continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / det
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any():
                continue
            ua, ub, uc = uv[tri[0]], uv[tri[1]], uv[tri[2]]
            if ortho:
                zv = w0 * a[2] + w1 * b[2] + w2 * c[2]
                uu = w0 * ua[0] + w1 * ub[0] + w2 * uc[0]
                vv = w0 * ua[1] + w1 * ub[1] + w2 * uc[1]
            else:
                iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
                zv = 1 / iz
                uu = (w0 * ua[0] / a[2] + w1 * ub[0] / b[2] + w2 * uc[0] / c[2]) * zv
                vv = (w0 * ua[1] / a[2] + w1 * ub[1] / b[2] + w2 * uc[1] / c[2]) * zv
            tx = np.clip((uu * tw).astype(int), 0, tw - 1)
            ty = np.clip((vv * th).astype(int), 0, th - 1)
            col = tex[ty, tx]
            m &= col[..., 3] >= 128
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            m &= zv < sub - 1e-6
            if not m.any():
                continue
            sub[m] = zv[m]
            reg = img[y0:y1 + 1, x0:x1 + 1]
            reg[m] = col[..., :3][m] * shade[i]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def frame(Q, yaw=-35.0, pitch=22.0, fov=34.0, margin=0.9, center=None):
    """Camera 3/4 cadrant les quads : eye, target, fov (yaw en degres autour de y, 0 = depuis +z)."""
    pts = Q["P"].reshape(-1, 3)
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2 if center is None else np.asarray(center, float)
    r = np.linalg.norm(hi - lo) / 2
    dist = r / math.tan(math.radians(fov / 2)) * margin
    a, e = math.radians(yaw), math.radians(pitch)
    eye = c + dist * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(c), fov=fov)


def icon(Q, textures, yaw=-35.0, pitch=24.0, key=(255, 0, 255)):
    """Icone 16 x 16 (rendu 64 x 64 reduit par moyenne des pixels couverts, fond transparent, contraste releve)."""
    S = 64
    cm = frame(Q, yaw, pitch, fov=26, margin=0.82)
    im = np.asarray(render(Q, textures, S, S, bg=key, **cm)).astype(int)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = im[j * 4:j * 4 + 4, i * 4:i * 4 + 4].reshape(-1, 3)
            cov = ~np.all(blk == key, axis=1)
            if cov.sum() >= 5:
                c = blk[cov].mean(0)
                c = np.clip((c - 70) * 1.2 + 80, 0, 255)
                out[j, i, :3] = c.astype(np.uint8)
                out[j, i, 3] = 255
    return out
