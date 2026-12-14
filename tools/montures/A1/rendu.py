#!/usr/bin/env python3
"""Rendu hors jeu des montures (1.50.0, équipe A1) : même lecture que BbModel (cubes, rotations Rz·Ry·Rx autour de
l'origine, os emboîtés autour de leur pivot, faces Blockbench), poses par os (degrés ajoutés à l'os, comme
BbModel.rotate), éclairage doux, lueurs en pleine lumière avec halo. Sert aux planches de comparaison avec la
référence et aux poses extrêmes.

    python3 tools/montures/A1/rendu.py <id|chemin.bbmodel> [--out dossier] [--ref image.png]
"""
import argparse
import base64
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montlib  # noqa: E402

FACES = {  # normale, sens de u, sens de v (Blockbench)
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
BG_TOP, BG_BOT = np.array([52, 56, 64], float), np.array([34, 37, 43], float)


def load(path_or_json):
    d = path_or_json
    if isinstance(d, str):
        with open(d, encoding="utf-8") as f:
            d = json.load(f)
    src = d["textures"][0]["source"].split(",", 1)[1]
    tex = np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA")).astype(float)
    return d, tex


def groups(d):
    """os -> (pivot, parent) ; élément uuid -> chaîne des os (du plus proche à la racine)."""
    piv, chain_of = {}, {}

    def walk(g, chain):
        chain = [g["name"]] + chain
        piv[g["name"]] = (np.array(g["origin"], float), chain[1] if len(chain) > 1 else None)
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c, chain)
            else:
                chain_of[c] = chain

    for g in d["outliner"]:
        walk(g, [])
    return piv, chain_of


def mesh(d, pose=None, skip=()):
    """Quads (4 coins en pixels, 4 uv en texels, lueur, nom de l'élément, os) du modèle posé.
    pose : {os: (rx, ry, rz)} degrés ajoutés à la rotation de l'os (ou {os: ((r), (dx, dy, dz))})."""
    pose = pose or {}
    piv, chain_of = groups(d)
    R_of = {}
    for name, (o, _) in piv.items():
        p = pose.get(name)
        if p is None:
            R_of[name] = None
        else:
            r, t = (p, (0, 0, 0)) if not isinstance(p[0], (tuple, list)) else p
            R_of[name] = (montlib.rot_bb(r), np.array(t, float))
    quads = []
    for e in d["elements"]:
        chain = chain_of.get(e["uuid"])
        if chain is None or any(c in skip for c in chain):
            continue
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        o = np.array(e.get("origin", [0, 0, 0]), float)
        R = montlib.rot_bb(e.get("rotation", [0, 0, 0]))
        glow = e["name"].startswith("glow")
        for fname, face in e["faces"].items():
            if face.get("texture") is None:
                continue
            n, ud, vd = [np.array(x, float) for x in FACES[fname]]
            u1, v1, u2, v2 = face["uv"]
            corners, uvs = [], []
            for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)):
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
                p = R @ (p - o) + o
                for g in chain:
                    rt = R_of[g]
                    if rt is not None:
                        go = piv[g][0]
                        p = rt[0] @ (p - go) + go + rt[1]
                corners.append(p)
                uvs.append((u1 + (u2 - u1) * cu, v1 + (v2 - v1) * cv))
            quads.append((np.array(corners), np.array(uvs), glow, e["name"], chain[0]))
    return quads


class Cam:
    def __init__(self, az, el, fov=28.0, target=(0, 16, 0), dist=120.0, ortho=None):
        self.az, self.el, self.fov, self.target, self.dist, self.ortho = az, el, fov, np.array(target, float), dist, ortho

    def basis(self):
        a, e = math.radians(self.az), math.radians(self.el)
        # az = 0 : de la gauche de l'animal (−X) ; az = 90 : de face (−Z) ; az = −90 : de dos
        dirv = np.array([-math.cos(e) * math.cos(a), math.sin(e), -math.cos(e) * math.sin(a)])
        eye = self.target + dirv * self.dist
        fwd = -dirv
        up = np.array([0, 1.0, 0]) if abs(fwd[1]) < 0.99 else np.array([0, 0, 1.0])
        right = np.cross(fwd, up)
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        return eye, fwd, right, up


def project(pts, cam, W, H, scale):
    eye, fwd, right, up = cam.basis()
    d = pts - eye
    x, y, z = d @ right, d @ up, d @ fwd
    if cam.ortho:
        return np.stack([W / 2 + x * scale, H / 2 - y * scale, z], -1)
    f = scale * cam.dist
    return np.stack([W / 2 + x * f / z, H / 2 - y * f / z, z], -1)


def fit(quads, cam, W, H, margin=0.12):
    """Recentre la cible et règle l'échelle pour que le modèle remplisse l'image (marges)."""
    pts = np.concatenate([q[0] for q in quads])
    lo, hi = pts.min(0), pts.max(0)
    cam.target = (lo + hi) / 2
    cam.dist = float(np.linalg.norm(hi - lo)) * 2.6
    for _ in range(3):
        P = project(pts, cam, W, H, 1.0)
        w, h = P[:, 0].max() - P[:, 0].min(), P[:, 1].max() - P[:, 1].min()
        s = min(W * (1 - 2 * margin) / w, H * (1 - 2 * margin) / h)
        cx, cy = (P[:, 0].max() + P[:, 0].min()) / 2, (P[:, 1].max() + P[:, 1].min()) / 2
        eye, fwd, right, up = cam.basis()
        cam.target = cam.target + right * (cx - W / 2) - up * (cy - H / 2)
    return s


# 1.54 (V2j) : éclairage des entités de Minecraft (deux lumières fixes du monde, ambiant 0.4), vérifié sur les captures
# 1.54.2 (ours, raptor, locomobile) : flancs 0.50, avant/arrière 0.74, dessus ~0.92-1.0, à 2 % près sauf le dessus.
MC_L0 = np.array([0.2, 1.0, -0.7]) / np.linalg.norm([0.2, 1.0, -0.7])
MC_L1 = np.array([-0.2, 1.0, 0.7]) / np.linalg.norm([-0.2, 1.0, 0.7])


def mc_shade(no, yaw=0.0):
    """Facteur d'ombrage d'une face de normale sortante `no` (repère du modèle, avant -Z) pour une monture de cap `yaw`
    (degrés, 0 = cap des captures du gametest). yaw=None : moyenne sur tous les caps (teinte « typique » en jeu)."""
    if yaw is None:
        return float(np.mean([mc_shade(no, a) for a in range(0, 360, 15)]))
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    nw = np.array([-c * no[0] + s * no[2], no[1], -s * no[0] - c * no[2]])  # le modèle est tourné de 180° au cap 0
    return min(1.0, 0.4 + 0.6 * (max(0.0, float(nw @ MC_L0)) + max(0.0, float(nw @ MC_L1))))


def render(quads, tex, W, H, cam, scale=None, ss=2, light=(0.45, 0.8, -0.4), bloom=True, shadow=True, bg=True,
           mc_light=False, ret_glow=False, ret_buf=False, mc_yaw=0.0):
    """Image RGB du modèle : z-buffer, texels au plus proche, alpha découpé, lueurs pleines + halo.

    1.54 (V2j) : mc_light=True applique l'éclairage des entités du jeu (mc_shade, cap mc_yaw ; None = moyenne des caps).
    L'ancien mc_light donnait 0.6 aux flancs (jeu : 0.50) et éclairait le dessous plutôt que le dessus, car les normales
    calculées ici pointent vers l'intérieur (-n est la normale sortante). L'éclairage par défaut garde ce comportement.

    1.54 (V2j) : ret_buf=True rend aussi {"quad": indice du quad par pixel (-1 : fond), "albedo": couleur du texel sans
    ombrage} à la taille de sortie (au plus proche), pour mesurer les teintes par zone (tools/montures/teinte_jeu.py)."""
    if scale is None:
        scale = fit(quads, cam, W, H)
    Ws, Hs = W * ss, H * ss
    img = np.zeros((Hs, Ws, 3), float)
    if bg:
        t = np.linspace(0, 1, Hs)[:, None, None]
        img[:] = BG_TOP * (1 - t) + BG_BOT * t
    zbuf = np.full((Hs, Ws), np.inf)
    gmask = np.zeros((Hs, Ws, 3), float)
    qbuf = np.full((Hs, Ws), -1, int) if ret_buf else None
    abuf = np.zeros((Hs, Ws, 3), float) if ret_buf else None
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    L2 = np.array([-0.6, 0.3, 0.5])
    L2 /= np.linalg.norm(L2)
    th, tw = tex.shape[:2]
    pts_all = np.concatenate([q[0] for q in quads])
    ground = pts_all[:, 1].min()
    if shadow and bg:  # ombre douce au sol
        sh = Image.new("L", (Ws, Hs), 0)
        g = pts_all.copy()
        g[:, 1] = ground
        P = project(g, cam, Ws, Hs, scale * ss)
        dr = ImageDraw.Draw(sh)
        x0, x1 = np.percentile(P[:, 0], 2), np.percentile(P[:, 0], 98)
        y0, y1 = np.percentile(P[:, 1], 2), np.percentile(P[:, 1], 98)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2 * 1.05, max((y1 - y0) / 2 * 1.2, 6 * ss)
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=150)
        sh = np.array(sh.filter(ImageFilter.GaussianBlur(14 * ss)), float)[..., None] / 255.0
        img *= 1 - 0.55 * sh
    for qi, (corners, uvs, glow, name, bone) in enumerate(quads):
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n /= nn
        if glow:
            shade = 1.0
        elif mc_light:
            shade = mc_shade(-n, mc_yaw)  # 1.54 (V2j)
        else:
            shade = 0.42 + 0.58 * max(0.0, float(n @ L)) + 0.16 * max(0.0, float(n @ L2))
        P = project(corners, cam, Ws, Hs, scale * ss)
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = P[tri[0]], P[tri[1]], P[tri[2]]
            if min(a[2], b[2], c[2]) <= 0.05:
                continue
            ua, ub, uc = uvs[tri[0]], uvs[tri[1]], uvs[tri[2]]
            xmin = int(max(0, math.floor(min(a[0], b[0], c[0]))))
            xmax = int(min(Ws - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin = int(max(0, math.floor(min(a[1], b[1], c[1]))))
            ymax = int(min(Hs - 1, math.ceil(max(a[1], b[1], c[1]))))
            if xmin > xmax or ymin > ymax:
                continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / det
            w2 = 1 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not mask.any():
                continue
            if cam.ortho:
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
            col = tex[ty, tx]
            mask &= col[..., 3] > 127
            sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
            mask &= z < sub - 1e-4
            if not mask.any():
                continue
            sub[mask] = z[mask]
            region = img[ymin:ymax + 1, xmin:xmax + 1]
            region[mask] = col[..., :3][mask] * shade
            greg = gmask[ymin:ymax + 1, xmin:xmax + 1]
            greg[mask] = col[..., :3][mask] if glow else 0
            if ret_buf:
                qbuf[ymin:ymax + 1, xmin:xmax + 1][mask] = qi
                abuf[ymin:ymax + 1, xmin:xmax + 1][mask] = col[..., :3][mask]
    out = img
    if bloom and gmask.any():
        gi = Image.fromarray(np.clip(gmask, 0, 255).astype(np.uint8))
        b1 = np.array(gi.filter(ImageFilter.GaussianBlur(5 * ss)), float)
        b2 = np.array(gi.filter(ImageFilter.GaussianBlur(16 * ss)), float)
        k = 1.0 if bloom is True else float(bloom)
        out = out + k * (0.9 * b1 + 0.6 * b2)
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if ss > 1:
        im = im.resize((W, H), Image.LANCZOS)
    if ret_glow:
        g = Image.fromarray(np.clip(gmask, 0, 255).astype(np.uint8))
        return im, (g.resize((W, H), Image.NEAREST) if ss > 1 else g)
    if ret_buf:
        k = ss // 2
        return im, {"quad": qbuf[k::ss, k::ss][:H, :W], "albedo": abuf[k::ss, k::ss][:H, :W]}
    return im


def render_alpha(quads, tex, size, cam, ss=4):
    """Rendu RGBA sur fond transparent (icône)."""
    scale = fit(quads, cam, size, size, margin=0.04)
    Ws = size * ss
    rgb = render(quads, tex, size, size, cam, scale=scale, ss=ss, bloom=False, shadow=False, bg=False)
    # masque : rendu d'un modèle blanc sur noir
    white = np.full_like(tex, 255.0)
    white[..., 3] = tex[..., 3]
    m = render(quads, white, size, size, cam, scale=scale, ss=ss, bloom=False, shadow=False, bg=False,
               light=(0, 1, 0))
    a = (np.array(m.convert("L"), float) > 8).astype(np.uint8) * 255
    out = np.array(rgb.convert("RGBA"))
    out[..., 3] = a
    return Image.fromarray(out)


# ====================================================================== planches

VUES = {
    "ref": dict(az=22, el=12, fov=26),
    "profil": dict(az=0, el=0, ortho=True),
    "profil_d": dict(az=180, el=0, ortho=True),
    "face": dict(az=90, el=4, ortho=True),
    "dos": dict(az=-90, el=8, ortho=True),
    "dessus": dict(az=0.01, el=89, ortho=True),
    "3q_ar": dict(az=-35, el=18, fov=26),
}


def cam_for(v):
    p = dict(VUES[v])
    return Cam(p.get("az", 0), p.get("el", 0), p.get("fov", 28), ortho=p.get("ortho"))


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def label(im, text, size=18):
    d = ImageDraw.Draw(im)
    d.text((10, 8), text, fill=(240, 228, 200), font=font(size))
    return im


def comparaison(d, tex, ref_path, out, titre, pose=None):
    q = mesh(d, pose)
    ref = Image.open(ref_path).convert("RGB")
    H = 640
    rw = int(ref.width * H / ref.height)
    ref = ref.resize((rw, H), Image.LANCZOS)
    main = render(q, tex, rw, H, cam_for("ref"))
    small = []
    for v, t in (("profil", "Profil gauche"), ("face", "Face"), ("dos", "Dos"), ("profil_d", "Profil droit")):
        small.append(label(render(q, tex, 400, 300, cam_for(v)), t, 15))
    W = rw * 2 + 10
    sheet = Image.new("RGB", (max(W, 1610), H + 310 + 40), (24, 26, 30))
    sheet.paste(label(ref, "Référence"), (0, 40))
    sheet.paste(label(main, "Modèle (rendu hors jeu, même angle)"), (rw + 10, 40))
    for i, s in enumerate(small):
        sheet.paste(s, (i * 403, H + 50))
    ImageDraw.Draw(sheet).text((10, 8), titre, fill=(250, 235, 190), font=font(22))
    sheet.save(out)
    return out


def poses_extremes(d, tex, out, titre, poses):
    ims = []
    for name, pose in poses:
        q = mesh(d, pose)
        ims.append(label(render(q, tex, 400, 330, cam_for("ref" if "3q" not in name else "3q_ar")), name, 14))
    cols = 4
    rows = -(-len(ims) // cols)
    sheet = Image.new("RGB", (cols * 403, rows * 333 + 40), (24, 26, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * 403, 40 + (i // cols) * 333))
    ImageDraw.Draw(sheet).text((10, 8), titre, fill=(250, 235, 190), font=font(22))
    sheet.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--out", default=".")
    ap.add_argument("--ref")
    ap.add_argument("--vue", default="ref")
    a = ap.parse_args()
    path = a.model if a.model.endswith(".bbmodel") else os.path.join(montlib.ASSETS, "models/entity/montures/%s.bbmodel" % a.model)
    d, tex = load(path)
    os.makedirs(a.out, exist_ok=True)
    if a.ref:
        print(comparaison(d, tex, a.ref, os.path.join(a.out, "comparaison_%s.png" % d["name"]), d["name"]))
    else:
        q = mesh(d)
        im = render(q, tex, 800, 640, cam_for(a.vue))
        p = os.path.join(a.out, "%s_%s.png" % (d["name"], a.vue))
        im.save(p)
        print(p)


if __name__ == "__main__":
    main()
