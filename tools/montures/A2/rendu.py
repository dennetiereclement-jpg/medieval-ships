#!/usr/bin/env python3
"""Rendus hors jeu et vérification des poses extrêmes des montures de l'équipe A2 (1.50.0).

    python3 tools/montures/A2/rendu.py <id>... --out <dossier> [--ref <dossier des cases>] [--verif]

Même lecture que BbModel.java : os imbriqués (pivot, rotation Rz.Ry.Rx ajoutée par la pose), cubes absolus avec leur
rotation propre, uv de chaque face ; sortie en blocs (x = -bbX/16, y = bbY/16, z = -bbZ/16 : l'avant -Z devient +z).
Les éléments « glow* » sont dessinés en pleine lumière.

Planches : comparaison_<id>.png (la case de référence à côté du rendu sous le même angle, puis profil, face, dos,
dessus, trois-quarts arrière), poses_<id>.png (poses extrêmes jouées par le socle), cavalier_<id>.png (un joueur assis
à seat_0 en pose de monte vanilla). --verif : intersections nouvelles entre pièces aux poses extrêmes (test SAT des
boîtes orientées), et jambes du cavalier contre le modèle.
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montlib  # noqa: E402

ASSETS = montlib.ASSETS
BG = (38, 41, 50)

# ======================================================================== modèle posable


class Posed:
    def __init__(self, mid):
        self.id = mid
        with open(os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % mid)) as f:
            self.json = json.load(f)
        self.tex = np.array(Image.open(os.path.join(ASSETS, "textures/entity/montures/%s.png" % mid)).convert("RGBA")).astype(float)
        self.els = {e["uuid"]: e for e in self.json["elements"]}
        self.groups = {}
        self.parent = {}
        self.order = []

        def walk(g, par):
            self.groups[g["name"]] = g
            self.parent[g["name"]] = par
            self.order.append(g["name"])
            for c in g["children"]:
                if isinstance(c, dict):
                    walk(c, g["name"])

        for g in self.json["outliner"]:
            walk(g, None)
        self.cubes = []  # (bone, element)
        for name in self.order:
            for c in self.groups[name]["children"]:
                if not isinstance(c, dict):
                    self.cubes.append((name, self.els[c]))

    def chain(self, b):
        out = []
        while b is not None:
            out.append(b)
            b = self.parent[b]
        return out

    def pivot(self, b):
        return np.array(self.groups[b]["origin"], float)

    def matrices(self, pose=None):
        pose = pose or {}
        M = {}
        for name in self.order:
            g = self.groups[name]
            o = np.array(g["origin"], float)
            r = np.array(g.get("rotation", [0, 0, 0]), float)
            add = pose.get(name)
            pos = np.zeros(3)
            if add is not None:
                if len(add) == 2:
                    add, pos = add
                r = r + np.asarray(add, float)
            R = montlib.rot_bb(r)
            L = np.eye(4)
            L[:3, :3] = R
            L[:3, 3] = o - R @ o + np.asarray(pos, float)
            par = self.parent[name]
            M[name] = M[par] @ L if par is not None else L
        return M

    def quads(self, pose=None, skip=()):
        M = self.matrices(pose)
        out = []
        for bone, e in self.cubes:
            if any(b in skip for b in self.chain(bone)):
                continue
            Mb = M[bone]
            f, t = np.array(e["from"], float), np.array(e["to"], float)
            o = np.array(e.get("origin", [0, 0, 0]), float)
            R = montlib.rot_bb(e.get("rotation", [0, 0, 0]))
            glow = e["name"].startswith("glow")
            for fname, face in e["faces"].items():
                if face.get("texture") is None:
                    continue
                n, ud, vd = [np.array(x, float) for x in FACES[fname]]
                corners, uvs = [], []
                u1, v1, u2, v2 = face["uv"]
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
                    p = Mb[:3, :3] @ p + Mb[:3, 3]
                    corners.append(np.array([-p[0] / 16, p[1] / 16, -p[2] / 16]))
                    uvs.append((u1 + (u2 - u1) * cu, v1 + (v2 - v1) * cv))
                out.append((corners, uvs, glow, 0))
        return out

    def obbs(self, pose=None):
        """Boîtes orientées (px) : liste (bone, nom, centre, axes 3x3 en colonnes, demi-tailles)."""
        M = self.matrices(pose)
        out = []
        for bone, e in self.cubes:
            f, t = np.array(e["from"], float), np.array(e["to"], float)
            o = np.array(e.get("origin", [0, 0, 0]), float)
            R = montlib.rot_bb(e.get("rotation", [0, 0, 0]))
            c = R @ ((f + t) / 2 - o) + o
            Mb = M[bone]
            out.append((bone, e["name"], Mb[:3, :3] @ c + Mb[:3, 3], Mb[:3, :3] @ R, (t - f) / 2))
        return out


FACES = {
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}

# ======================================================================== cavalier (pose de monte vanilla)


def rider_quads(seat_px, color=True):
    """Un joueur assis : hanches à seat + 2,4 px (pieds à seat - 0,6 bloc, hanches à 12 px des pieds), cuisses à -81°,
    écartées de 18°, bras à -36°. Boîtes en px (repère Blockbench), puis en blocs. Renvoie (quads, obbs des jambes)."""
    sx, sy, sz = seat_px
    hip = np.array([sx, sy + 2.4, sz])
    boxes = []
    # tronc 8 x 12 x 4, tête 8 x 8 x 8
    boxes.append(("tronc", hip + [0, 6, 0], np.eye(3), np.array([4, 6, 2.0]), (60, 110, 170)))
    boxes.append(("tete", hip + [0, 16, 0], np.eye(3), np.array([4, 4, 4.0]), (190, 150, 120)))
    for s in (-1, 1):
        # jambe : de la hanche, vers l'avant (-Z) et un peu vers le bas, écartée vers l'extérieur
        yaw, pitch = math.radians(18), math.radians(9)
        d = np.array([s * math.sin(yaw) * math.cos(pitch), -math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
        ax_y = d
        ax_x = np.array([1.0, 0, 0]) - d * d[0]
        ax_x /= np.linalg.norm(ax_x)
        ax_z = np.cross(ax_x, ax_y)
        A = np.stack([ax_x, ax_y, ax_z], axis=1)
        piv = hip + [s * 1.9, 0, 0]
        boxes.append(("jambe_%d" % s, piv + d * 6, A, np.array([2, 6, 2.0]), (50, 60, 140)))
        # bras : épaule, vers l'avant et le bas (-36° depuis la verticale)
        a = math.radians(36)
        d2 = np.array([0, -math.cos(a), -math.sin(a)])
        ax_y = d2
        ax_x = np.array([1.0, 0, 0])
        ax_z = np.cross(ax_x, ax_y)
        A2 = np.stack([ax_x, ax_y, ax_z], axis=1)
        sh = hip + [s * 6, 10, 0]
        boxes.append(("bras_%d" % s, sh + d2 * 5, A2, np.array([2, 6, 2.0]), (60, 110, 170)))
    quads = []
    for name, c, A, h, col in boxes:
        corners = []
        for fx, fy, fz in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            p = c + A @ (np.array([fx, fy, fz]) * h)
            corners.append(np.array([-p[0] / 16, p[1] / 16, -p[2] / 16]))
        for idx in [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]:
            quads.append(([corners[i] for i in idx], [(0, 0)] * 4, False, -1, col))
    legs = [(n, c, A, h) for n, c, A, h, _ in boxes if n.startswith("jambe")]
    return quads, legs


# ======================================================================== rendu logiciel


def render(quads, tex, W, H, eye, target, fov=None, ortho=None, bg=BG, alpha=False, ssaa=1):
    W0, H0 = W, H
    W, H = W * ssaa, H * ssaa
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up = np.array([0, 1, 0.0]) if abs(fwd[1]) < 0.99 else np.array([0, 0, 1.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    img = np.zeros((H, W, 3), float)
    img[:] = bg
    cov = np.zeros((H, W), bool)
    zbuf = np.full((H, W), np.inf)
    key = np.array([0.55, 0.75, 0.45])
    key /= np.linalg.norm(key)
    fill = np.array([-0.6, 0.3, -0.4])
    fill /= np.linalg.norm(fill)

    def project(p):
        d = p - eye
        x, y, z = d @ right, d @ up, d @ fwd
        if ortho:
            s = W / ortho
            return np.array([W / 2 + x * s, H / 2 - y * s, z])
        f = (H / 2) / math.tan(math.radians(fov) / 2)
        return np.array([W / 2 + x * f / z, H / 2 - y * f / z, z])

    for q in quads:
        corners, uvs, glow, ti = q[:4]
        flat = q[4] if len(q) > 4 else None
        P = [project(c) for c in corners]
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n /= nn
        # le repère des blocs est un miroir du repère Blockbench : la normale sortante est -n ; on éclaire des deux côtés
        # en prenant celle qui regarde la caméra
        if n @ (eye - corners[0]) < 0 and not ortho:
            n = -n
        elif ortho and n @ (-fwd) < 0:
            n = -n
        shade = 1.0 if glow else min(1.15, 0.42 + 0.62 * max(0.0, float(n @ key)) + 0.18 * max(0.0, float(n @ fill)) + 0.1 * max(0.0, n[1]))
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = (P[i] for i in tri)
            if min(a[2], b[2], c[2]) <= 0.05:
                continue
            ua, ub, uc = (np.array(uvs[i], float) for i in tri)
            xmin, xmax = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin, ymax = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if xmin > xmax or ymin > ymax:
                continue
            xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / det
            w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / det
            w2 = 1 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not mask.any():
                continue
            if ortho:
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                uu = w0 * ua[0] + w1 * ub[0] + w2 * uc[0]
                vv = w0 * ua[1] + w1 * ub[1] + w2 * uc[1]
            else:
                iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
                z = 1 / iz
                uu = (w0 * ua[0] / a[2] + w1 * ub[0] / b[2] + w2 * uc[0] / c[2]) * z
                vv = (w0 * ua[1] / a[2] + w1 * ub[1] / b[2] + w2 * uc[1] / c[2]) * z
            if flat is not None:
                col = np.empty(xs.shape + (4,))
                col[...] = (*flat, 255)
            else:
                tw, th = tex.shape[1], tex.shape[0]
                tx = np.clip(np.floor(uu).astype(int), 0, tw - 1)
                ty = np.clip(np.floor(vv).astype(int), 0, th - 1)
                col = tex[ty, tx]
                mask &= col[..., 3] > 127
            sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
            mask &= z < sub
            if not mask.any():
                continue
            sub[mask] = z[mask]
            region = img[ymin:ymax + 1, xmin:xmax + 1]
            region[mask] = col[..., :3][mask] * shade
            cov[ymin:ymax + 1, xmin:xmax + 1][mask] = True
    img = np.clip(img, 0, 255)
    if ssaa > 1:
        img = img.reshape(H0, ssaa, W0, ssaa, 3).mean(axis=(1, 3))
        covf = cov.reshape(H0, ssaa, W0, ssaa).mean(axis=(1, 3))
    else:
        covf = cov.astype(float)
    if alpha:
        out = np.concatenate([img, (covf[..., None] * 255)], axis=2)
        return Image.fromarray(out.astype(np.uint8), "RGBA")
    return Image.fromarray(img.astype(np.uint8))


def bounds(quads):
    pts = np.array([c for q in quads for c in q[0]])
    return pts.min(axis=0), pts.max(axis=0)


def view_3q(quads, W, H, az=35.0, el=14.0, fov=30.0, margin=1.12, back=False, fill=0.92, cy=0.5):
    """Trois-quarts avant gauche comme les cases de référence (la tête à gauche de l'image) : az depuis le flanc gauche
    (+x des blocs) vers l'avant (+z), el au-dessus de l'horizon ; la distance est ajustée pour que la silhouette occupe
    fill de la largeur (ou de la hauteur)."""
    pts = np.array([c for q in quads for c in q[0]])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    c = (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)])
    if back:
        d = np.array([-d[0], d[1], -d[2]])
    dist = np.linalg.norm(hi - lo) * 2.0
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    target = c.copy()
    for _ in range(6):
        eye = target + d * dist
        fwd = (target - eye) / np.linalg.norm(target - eye)
        right = np.cross(fwd, [0, 1, 0])
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        rel = pts - eye
        z = rel @ fwd
        x = (rel @ right) * f / z
        y = (rel @ up) * f / z
        wspan, hspan = x.max() - x.min(), y.max() - y.min()
        k = max(wspan / (W * fill), hspan / (H * fill))
        # recentrer la silhouette (décalage de la cible dans le plan de l'image)
        mx, my = (x.max() + x.min()) / 2, (y.max() + y.min()) / 2
        zc = np.linalg.norm(target - eye)
        target = target + right * (mx * zc / f) + up * (my * zc / f) - up * ((cy - 0.5) * H * zc / f)
        dist *= k
    return dict(eye=target + d * dist, target=target, fov=fov)


def view_ortho(quads, W, H, direction, margin=1.1):
    lo, hi = bounds(quads)
    c = (lo + hi) / 2
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    ext = hi - lo
    # largeur et hauteur visibles
    if abs(d[1]) > 0.9:
        w, h = ext[0], ext[2]
    elif abs(d[0]) > 0.9:
        w, h = ext[2], ext[1]
    else:
        w, h = ext[0], ext[1]
    ortho = max(w, h * W / H) * margin
    return dict(eye=c + d * 40, target=c, ortho=ortho)


_FONT = []


def font(size=14):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def label(im, text, xy=(10, 8), size=15, col=(240, 228, 200)):
    ImageDraw.Draw(im).text(xy, text, fill=col, font=font(size))
    return im


# ======================================================================== planches

REF_FILES = {"smilodon_vapeur": "06_smilodon_vapeur.png", "coureur_vapeur": "07_coureur_vapeur.png",
             "triceratops_mecanique": "08_triceratops_mecanique.png", "chameau_vapeur": "09_chameau_vapeur.png",
             "tortue_mecanique": "10_tortue_mecanique.png"}


def comparison(m, ref_dir, out, cam=None):
    cam = cam or {}
    q = m.quads()
    W, H = 520, 654
    ref = Image.open(os.path.join(ref_dir, REF_FILES[m.id])).convert("RGB").resize((W, H), Image.LANCZOS)
    v = view_3q(q, W, H, **cam)
    mine = render(q, m.tex, W, H, ssaa=2, **v)
    label(ref, "Référence")
    label(mine, "Rendu hors jeu (même angle)")
    vw, vh = 520, 360
    views = [
        ("Profil gauche", view_ortho(q, vw, vh, (1, 0, 0))),
        ("Profil droit", view_ortho(q, vw, vh, (-1, 0, 0))),
        ("Face", view_ortho(q, vw, vh, (0, 0, 1))),
        ("Dos", view_ortho(q, vw, vh, (0, 0, -1))),
        ("Dessus", view_ortho(q, vw, vh, (0, 1, 0.001))),
        ("Trois-quarts arrière", view_3q(q, vw, vh, az=40, el=18, back=True)),
    ]
    imgs = [label(render(q, m.tex, vw, vh, ssaa=2, **kw), t) for t, kw in views]
    sheet = Image.new("RGB", (W * 2 + vw, max(H, vh * 2) + vh * 2), BG)
    sheet.paste(ref, (0, 0))
    sheet.paste(mine, (W, 0))
    sheet.paste(imgs[0], (2 * W, 0))
    sheet.paste(imgs[2], (2 * W, vh))
    sheet.paste(imgs[1], (0, H))
    sheet.paste(imgs[3], (vw, H))
    sheet.paste(imgs[4], (2 * vw, H))
    sheet.paste(imgs[5], (0, H + vh))
    # case de référence et rendu, réduits et côte à côte (lecture rapide)
    small = Image.new("RGB", (vw * 2, vh), BG)
    r2 = ref.resize((int(W * vh / H), vh))
    m2 = mine.resize((int(W * vh / H), vh))
    small.paste(r2, (vw - r2.width, 0))
    small.paste(m2, (vw, 0))
    sheet.paste(small, (vw, H + vh))
    label(sheet, "%s : %d cubes" % (m.id, len(m.cubes)), (vw + 10, H + vh + vh - 24))
    sheet.save(out)
    return out


def leg_names(m):
    return [b for b in m.order if b.startswith("leg_") and not b.endswith("_low")]


AMP = {"lourd": 0.75, "rampant": 0.6}


def allure_of(mid):
    try:
        return __import__(mid).FICHE.get("allure", "quadrupede")
    except Exception:
        return "quadrupede"


def extreme_poses(m):
    """Les poses que le socle jouera (brief §3) : pattes ±35°, genou plié, tête et cou ±25°, queue ±30° par segment,
    mâchoire, oreilles, ailes, lanternes, engrenages, roulis du corps. Pattes croisées (avant et arrière d'un même côté
    qui se rapprochent ou s'écartent, comme au galop) : ±35° fois l'échelle d'allure du socle (lourd 0,75, rampant 0,6)."""
    P = []
    legs = leg_names(m)
    allure = allure_of(m.id)
    amp = 35 * AMP.get(allure, 1.0)
    order = ["leg_fl", "leg_fr", "leg_bl", "leg_br"]
    for s in (-1, 1):
        P.append(("pattes %+d°" % (35 * s), {b: (35 * s, 0, 0) for b in legs}))
        if all(b in legs for b in order):
            # avant et arrière d'un même côté en sens contraires (les deux côtés à l'opposé l'un de l'autre)
            sg = {"leg_fl": 1, "leg_br": 1, "leg_fr": -1, "leg_bl": -1}
            P.append(("pattes croisées %+.0f°" % (amp * s), {b: (amp * s * sg[b], 0, 0) for b in order}))
        else:
            P.append(("pattes alternées %+d°" % (35 * s), {b: ((35 if (i % 2 == 0) else -35) * s, 0, 0) for i, b in enumerate(legs)}))
        if allure == "rampant":
            # la tortue rame : lacet ±20°, soulèvement ±6° (MontureRig, allure rampante)
            P.append(("rame lacet %+d°" % (20 * s), {b: (0, 20 * s * (1 if i % 2 == 0 else -1), 0) for i, b in enumerate(order) if b in legs}))
            P.append(("rame soulevée %+d°" % (6 * s), {b: (0, 0, 6 * s * (-1 if i % 2 == 0 else 1)) for i, b in enumerate(order) if b in legs}))
        # genou (bornes du socle, MontureRig : de -45° à +5°). Le socle plie le genou au plus fort quand la patte passe
        # sous le corps (genou = -k.max(0, cos a), patte = A.sin a) : au pire 0,707 x 35° avec 0,707 x 45°
        low = {}
        for b in legs:
            low[b] = (25 * s, 0, 0)
            if b + "_low" in m.groups:
                low[b + "_low"] = (-32, 0, 0)
        P.append(("foulée %+d° genou -32°" % (25 * s), low))
        if s < 0:
            # pattes écartées vers l'extérieur (gauche -X : rotation -Z ; droite +X : +Z)
            P.append(("pattes écartées 6° vers l'extérieur", {b: (0, 0, -6 if b.endswith(("l", "fl", "bl")) else 6) for b in legs}))
    lows = {b + "_low": (-45, 0, 0) for b in legs if b + "_low" in m.groups}
    if lows:
        P.append(("genoux -45°", lows))
        # saut (MontureRig, en l'air) : bipède 15° / -10°, genoux -35° ; quadrupède avant 22°, arrière -18°, genoux -38°
        jump = {}
        for i, b in enumerate(legs):
            if b in ("leg_l", "leg_r"):
                jump[b] = (15 if b == "leg_l" else -10, 0, 0)
                k = -35
            else:
                jump[b] = (22 if b in ("leg_fl", "leg_fr") else -18, 0, 0)
                k = -38
            if b + "_low" in m.groups:
                jump[b + "_low"] = (k, 0, 0)
        P.append(("saut", jump))
    # tête ±25° : la tête seule, le cou seul, ou les deux pour 25° au total
    for s in (-1, 1):
        for ax, nm in ((0, "tangage"), (1, "lacet")):
            r = [0, 0, 0]
            r[ax] = 25 * s
            h = [0, 0, 0]
            h[ax] = 12.5 * s
            if "neck" in m.groups:
                P.append(("cou %s %+d°" % (nm, 25 * s), {"neck": tuple(r)}))
            P.append(("tête %s %+d°" % (nm, 25 * s), {"head": tuple(r)}))
            if "neck" in m.groups:
                P.append(("cou + tête %s %+d° au total" % (nm, 25 * s), {"neck": tuple(h), "head": tuple(h)}))
        diag = (17.7, 17.7 * s, 0)
        diag_h = (-17.7, 17.7 * s, 0)
        P.append(("tête diagonale basse %+d°" % (25 * s), {"head": diag}))
        P.append(("tête diagonale haute %+d°" % (25 * s), {"head": diag_h}))
        if "neck" in m.groups:
            P.append(("cou diagonale basse %+d°" % (25 * s), {"neck": diag}))
            P.append(("cou diagonale haute %+d°" % (25 * s), {"neck": diag_h}))
    # (1.52) réactions Z (MontureRig.poseCues) qui baissent la tête : « mange » (cou -22°, tête -14°, mâchoire -8°),
    # « flaire le sol » (cou -20°, tête -12°, mâchoire -5°), « mange » en regardant de côté (la tête tourne de 0,3 x
    # l'angle du regard, jusqu'à la borne de 25° ; le cou ne tourne pas, la monture est à l'arrêt), et la tête au plus bas
    # (« mange » et « flaire » ensemble : cou et tête à la borne de -25°, mâchoire -8° - 5° = -13°) : sabres, cornes et
    # mâchoire ne traversent ni les pattes avant ni le poitrail
    if "neck" in m.groups:
        has_jaw = "jaw" in m.groups

        def zpose(nx, hx, jx, ny=0.0, hy=0.0):
            p = {"neck": (nx, ny, 0), "head": (hx, hy, 0)}
            if has_jaw:
                p["jaw"] = (jx, 0, 0)
            return p
        P.append(("mange (Z) cou -22° tête -14°", zpose(-22, -14, -8)))
        P.append(("flaire (Z) cou -20° tête -12°", zpose(-20, -12, -5)))
        for s in (-1, 1):
            P.append(("mange (Z) tête tournée %+d°" % (25 * s), zpose(-22, -14, -8, 0, 25 * s)))
        P.append(("tête au plus bas (Z) -25° / -25°", zpose(-25, -25, -13)))
    tails = [b for b in ("tail", "tail_2", "tail_3") if b in m.groups]
    if tails:
        for s in (-1, 1):
            # lacet : ±30° à chaque segment (cumulé) ; tangage : ±30° à la base, 0,3 x aux segments suivants (MontureRig)
            P.append(("queue lacet %+d°" % (30 * s), {b: (0, 30 * s, 0) for b in tails}))
            P.append(("queue tangage %+d°" % (30 * s), {b: ((30 if b == "tail" else 9) * s, 0, 0) for b in tails}))
    if "jaw" in m.groups:
        P.append(("mâchoire ouverte 25° (-X)", {"jaw": (-25, 0, 0)}))
    for e in ("ear_l", "ear_r"):
        if e in m.groups:
            P.append(("oreilles ±20°", {"ear_l": (20, 0, -20), "ear_r": (20, 0, 20)}))
            break
    if "wing_l" in m.groups:
        # ailes repliées : le socle ne les ouvre que vers l'extérieur, de 0 à 25° (gauche -Z, droite +Z)
        for a in (12, 25):
            P.append(("ailes ouvertes %d°" % a, {"wing_l": (0, 0, -a), "wing_r": (0, 0, a)}))
    # lanternes et chaînes en pendule (MontureRig) : avant/arrière jusqu'à SWING_MAX = 25°, de côté jusqu'à 15 + 3,3 = 18°
    # (virage), les deux à la fois, et avec la tête tournée
    lanterns = [b for b in m.order if b.startswith(("lantern_", "chain_"))]
    if lanterns:
        for s in (-1, 1):
            P.append(("lanternes avant/arrière %+d°" % (25 * s), {b: (25 * s, 0, 0) for b in lanterns}))
            P.append(("lanternes côté %+d°" % (18 * s), {b: (0, 0, 18 * s) for b in lanterns}))
            for s2 in (-1, 1):
                P.append(("lanternes %+d° / %+d°" % (25 * s, 18 * s2), {b: (25 * s, 0, 18 * s2) for b in lanterns}))
            # en virage le socle tourne cou et tête (lacet) et pousse la lanterne de côté ; hochement de galop ±6°
            for s2 in (-1, 1):
                P.append(("lanternes + tête %+d° / %+d°" % (25 * s, 25 * s2),
                          dict({b: (25 * s, 0, 18 * s2) for b in lanterns},
                               **{"head": (6 * s, 12.5 * s2, 0), "neck": (6 * s, 12.5 * s2, 0)})))
    gears = [b for b in m.order if b.startswith("gear_")]
    for ang in (11, 22, 33):
        pose = {}
        for b in gears:
            ax = {"gear_x": 0, "gear_y": 1, "gear_z": 2}[b[:6]]
            r = [0, 0, 0]
            r[ax] = ang
            pose[b] = tuple(r)
        if gears:
            P.append(("engrenages %d°" % ang, pose))
    for s in (-1, 1):
        P.append(("roulis du corps %+d°" % (6 * s), {"body": (0, 0, 6 * s)}))
    return P


def sat_depth(c1, A1, h1, c2, A2, h2):
    """Profondeur de pénétration minimale de deux boîtes orientées (px), <= 0 si séparées."""
    axes = [A1[:, i] for i in range(3)] + [A2[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            cr = np.cross(A1[:, i], A2[:, j])
            n = np.linalg.norm(cr)
            if n > 1e-6:
                axes.append(cr / n)
    d = c2 - c1
    best = 1e9
    for L in axes:
        ra = np.sum(h1 * np.abs(A1.T @ L))
        rb = np.sum(h2 * np.abs(A2.T @ L))
        dist = abs(d @ L)
        pen = ra + rb - dist
        if pen <= 0:
            return pen
        best = min(best, pen)
    return best


def moving_bones(m, pose):
    """Les os bougés par la pose et tous leurs descendants."""
    moved = set()
    for b in m.order:
        if any(x in pose for x in m.chain(b)):
            moved.add(b)
    return moved


FLESH = ("fur", "paw", "skin", "feather", "plume", "sand", "shell_skin", "flesh")


def flesh_names(mid):
    """Noms des cubes de chair (fourrure, peau, plumes : tous leurs matériaux commencent par un préfixe de FLESH), lus
    dans le générateur ; les autres sont des pièces rigides (armure, selle, bagages, engrenages, cornes...)."""
    try:
        mod = __import__(mid)
    except ImportError:
        return set()
    mdl = mod.build()
    extra = tuple(getattr(mod, "FLESH", ()))
    skin = tuple(getattr(mod, "SKIN", ()))
    out = set()
    for c in mdl.cubes:
        mats = [x for x in c["mats"].values() if x is not None]
        if mats and all(x.startswith(FLESH + extra) for x in mats):
            out.add(c["name"])
        # pièces portées serrées sur la peau (collier, bandeau du casque, sangle) : elles plient avec la jointure
        elif skin and c["name"].startswith(skin):
            out.add(c["name"])
    return out


def _inside(p, c, A, h, margin=0.0):
    d = (np.atleast_2d(p) - c) @ A
    return np.all(np.abs(d) <= h - margin, axis=-1)


def buried(ob, i, j, flesh, pose_moved, n=5):
    """Vrai si la partie du cube i qui entre dans le cube j est entièrement enfouie dans d'autres cubes de chair (ni i
    ni j), donc invisible (le haut d'une patte qui passe sous le cou à l'intérieur du poitrail)."""
    _, ni, ci, Ai, hi = ob[i]
    _, nj, cj, Aj, hj = ob[j]
    g = np.linspace(-1, 1, n)
    pts = np.array([[a, b, c] for a in g for b in g for c in g]) * hi
    pts = ci + pts @ Ai.T
    pts = pts[_inside(pts, cj, Aj, hj)]
    if len(pts) == 0:
        return True
    hidden = np.zeros(len(pts), bool)
    for k, (bk, nk, ck, Ak, hk) in enumerate(ob):
        if k in (i, j) or nk not in flesh:
            continue
        hidden |= _inside(pts, ck, Ak, hk, margin=0.15)
        if hidden.all():
            return True
    return hidden.mean() > 0.97


def adjacent(m, a, b):
    """Deux os qui se touchent à une articulation : parent et enfant, le haut d'une patte (dans root) et le corps, ou deux
    segments de la queue (une même chair continue : les plumes de l'éventail naissent toutes dans le croupion)."""
    if m.parent.get(a) == b or m.parent.get(b) == a:
        return True
    tails = ("tail", "tail_2", "tail_3")
    if a in tails and b in tails:
        return True
    legs = {x for x in m.order if x.startswith(("leg_", "wing_")) and not x.endswith("_low")}
    return (a in legs and b == "body") or (b in legs and a == "body")


def intersections(m, pose, rest_pairs=None, tol=0.4, flesh=None, tol_flesh=0.8):
    """Intersections nouvelles (absentes au repos) entre un os bougé par la pose et un autre os. Chair contre chair à
    une articulation (os adjacents) : permis, c'est le pli de la jointure. Sinon (une pièce rigide en jeu, ou deux
    chairs d'os non adjacents) : traversée visible, signalée au-delà de tol (pièces) ou tol_flesh (chair)."""
    flesh = flesh or set()
    ob = m.obbs(pose)
    moved = moving_bones(m, pose)
    # rayon englobant pour le pré-filtre
    rad = [np.linalg.norm(h) for _, _, _, _, h in ob]
    out = []
    for i, (bi, ni, ci, Ai, hi) in enumerate(ob):
        if bi not in moved:
            continue
        for j, (bj, nj, cj, Aj, hj) in enumerate(ob):
            if j == i or (bj in moved and j < i):
                continue
            # même partie rigide : deux os bougés ensemble par la même rotation ne bougent pas l'un par rapport à l'autre
            if bj in moved and rigid_together(m, bi, bj, pose):
                continue
            if np.linalg.norm(ci - cj) > rad[i] + rad[j]:
                continue
            both_flesh = ni in flesh and nj in flesh
            if both_flesh and adjacent(m, bi, bj):
                continue
            dep = sat_depth(ci, Ai, hi, cj, Aj, hj)
            lim = tol_flesh if both_flesh else tol
            if both_flesh and dep > lim and buried(ob, i, j, flesh, moved):
                continue
            key = (min(i, j), max(i, j))
            base = rest_pairs.get(key, 0.0) if rest_pairs is not None else 0.0
            # déjà en contact au repos : signalé seulement si la pose l'enfonce nettement plus
            if dep > lim + base:
                out.append((dep - base, bi, ni, bj, nj))
    return out


def rigid_together(m, a, b, pose):
    """Vrai si aucun os entre a, b et leur ancêtre commun n'est bougé par la pose (ils bougent d'un bloc)."""
    ca, cb = m.chain(a), m.chain(b)
    common = next(x for x in ca if x in cb)
    path = ca[:ca.index(common)] + cb[:cb.index(common)]
    return not any(x in pose for x in path)


def rest_pairs(m, tol=0.25):
    ob = m.obbs()
    rad = [np.linalg.norm(h) for _, _, _, _, h in ob]
    pairs = {}
    for i in range(len(ob)):
        for j in range(i + 1, len(ob)):
            if np.linalg.norm(ob[i][2] - ob[j][2]) > rad[i] + rad[j]:
                continue
            d = sat_depth(ob[i][2], ob[i][3], ob[i][4], ob[j][2], ob[j][3], ob[j][4])
            if d > 0:
                pairs[(i, j)] = d
    return pairs


def seat_points(m):
    M = m.matrices()
    out = {}
    for b in m.order:
        if b.startswith(("seat_", "hitch_", "smoke_")):
            p = M[b][:3, :3] @ m.pivot(b) + M[b][:3, 3]
            out[b] = p
    return out


def rider_check(m):
    """Les jambes et le tronc du cavalier assis à chaque seat_n ne doivent pas entrer dans le modèle (pose de repos)."""
    ob = m.obbs()
    res = []
    for name, p in seat_points(m).items():
        if not name.startswith("seat_"):
            continue
        _, legs = rider_quads(p)
        for ln, c, A, h in legs:
            worst = None
            for b, n, c2, A2, h2 in ob:
                d = sat_depth(c, A, h, c2, A2, h2)
                if d > 0.3 and (worst is None or d > worst[0]):
                    worst = (d, b, n)
            if worst:
                res.append((name, ln, worst))
    return res


def poses_sheet(m, out, cam=None):
    P = extreme_poses(m)
    keep = [p for p in P if not p[0].startswith("engrenages")][:24]
    cols = 6
    w, h = 300, 240
    rows = (len(keep) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), BG)
    q0 = m.quads()
    v = view_3q(q0, w, h, **(cam or {}))
    for k, (nm, pose) in enumerate(keep):
        im = render(m.quads(pose), m.tex, w, h, **v)
        label(im, nm, size=13)
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    sheet.save(out)
    return out


def rider_sheet(m, out):
    pts = seat_points(m)
    q = m.quads()
    extra = []
    for name, p in pts.items():
        if name.startswith("seat_"):
            rq, _ = rider_quads(p)
            extra += rq
    allq = q + extra
    W, H = 520, 420
    a = render(allq, m.tex, W, H, ssaa=2, **view_3q(allq, W, H))
    b = render(allq, m.tex, W, H, ssaa=2, **view_ortho(allq, W, H, (1, 0, 0)))
    c = render(allq, m.tex, W, H, ssaa=2, **view_ortho(allq, W, H, (0, 0, 1)))
    sheet = Image.new("RGB", (W * 3, H), BG)
    for i, (im, t) in enumerate(((a, "Cavalier à seat_n (pose de monte vanilla)"), (b, "Profil"), (c, "Face"))):
        sheet.paste(label(im, t), (i * W, 0))
    sheet.save(out)
    return out


def _leg_quads(m, bones, pose):
    saved = m.cubes
    m.cubes = [(b, e) for b, e in saved if b in bones]
    try:
        return m.quads(pose)
    finally:
        m.cubes = saved


def fentes(m, poses=None, k_px=3.0, r_px=6.0, seuil=2):
    """(1.51) Fente visible entre le haut (leg_*) et le bas (leg_*_low et ses os) d'une patte. La patte seule est rendue
    en orthographique, de profil et de face, au repos, genou plié seul (±45°) et aux poses extrêmes du socle qui plient
    patte et genou (foulée, saut). Autour de l'articulation (colonnes à moins de r_px du pivot du genou, lignes à moins
    de k_px, en px Blockbench), dans chaque colonne où le haut et le bas ont des pixels, le fond ne doit pas apparaître
    entre le bas du haut et le haut du bas (seuil : nombre de pixels de fond). Une encoche du pli compte aussi.
    Retourne [(patte, pose, vue, taille en px Blockbench)]."""
    out = []
    W = H = 220
    for L in leg_names(m):
        Lo = L + "_low"
        if Lo not in m.groups:
            continue
        low_set = {b for b in m.order if Lo in m.chain(b)}
        up_set = {L}
        # repos, genou plié seul à ±45°, et les poses extrêmes du socle qui plient patte et genou ensemble (foulée ±25°
        # genou -32°, saut) : le socle plie le genou au plus fort quand la patte passe sous le corps (voir extreme_poses)
        ps = poses or ([("repos", {}), ("genou -45°", {Lo: (-45, 0, 0)}), ("genou +45°", {Lo: (45, 0, 0)})]
                       + [(n, {b: r for b, r in p.items() if b in (L, Lo)}) for n, p in extreme_poses(m)
                          if Lo in p and L in p])
        q0 = _leg_quads(m, up_set | low_set, None)
        for vname, d in (("profil", (1, 0, 0)), ("face", (0, 0, 1))):
            v = view_ortho(q0, W, H, d, margin=1.9)
            eye, tgt = np.array(v["eye"], float), np.array(v["target"], float)
            fwd = (tgt - eye) / np.linalg.norm(tgt - eye)
            right = np.cross(fwd, [0, 1, 0.0])
            right /= np.linalg.norm(right)
            up = np.cross(right, fwd)
            sc = W / v["ortho"]
            for pn, pose in ps:
                masks = []
                for st in (up_set, low_set):
                    im = np.asarray(render(_leg_quads(m, st, pose), m.tex, W, H, **v)).astype(int)
                    masks.append(np.abs(im - np.array(BG)).sum(-1) > 6)
                U, Lw = masks
                M = m.matrices(pose)
                pv = M[Lo][:3, :3] @ m.pivot(Lo) + M[Lo][:3, 3]
                pq = np.array([-pv[0] / 16, pv[1] / 16, -pv[2] / 16])
                pr = H / 2 - ((pq - eye) @ up) * sc
                pc = W / 2 + ((pq - eye) @ right) * sc
                k = k_px / 16 * sc
                r0, r1 = int(max(0, pr - k)), int(min(H, pr + k + 1))
                kr = r_px / 16 * sc
                worst = 0
                for c in range(int(max(0, pc - kr)), int(min(W, pc + kr + 1))):
                    ur = np.nonzero(U[r0:r1, c])[0]
                    lr = np.nonzero(Lw[r0:r1, c])[0]
                    if not len(ur) or not len(lr):
                        continue
                    ub, lt = ur.max() + r0, lr.min() + r0
                    if lt > ub + 1:
                        gap = (~(U[ub + 1:lt, c] | Lw[ub + 1:lt, c])).sum()
                        worst = max(worst, int(gap))
                if worst >= seuil:
                    out.append((L, pn, vname, worst / sc * 16))
    return out


def verify(m, verbose=True):
    rp = rest_pairs(m)
    fl = flesh_names(m.id)
    report = []
    for nm, pose in extreme_poses(m):
        hits = intersections(m, pose, rp, flesh=fl)
        hits.sort(reverse=True)
        report.append((nm, hits))
    rc = rider_check(m)
    if verbose:
        bad = [(nm, h) for nm, h in report if h]
        print("%s : %d poses vérifiées, %d avec intersection nouvelle" % (m.id, len(report), len(bad)))
        for nm, h in bad:
            print("  %-34s %s" % (nm, "; ".join("%s/%s x %s/%s %.2f px" % (b1, n1, b2, n2, d) for d, b1, n1, b2, n2 in h[:4])))
        fe = fentes(m)
        print("  fentes des pattes (haut / bas autour du genou, profil et face ; repos, genou ±45°, foulée, saut) : %s" % (
            "aucune" if not fe else "; ".join("%s %s %s %.2f px" % f for f in fe)))
        print("  cavalier : %s" % ("aucune traversée" if not rc else "; ".join("%s %s -> %s/%s %.2f px" % (s, l, w[1], w[2], w[0]) for s, l, w in rc)))
    return report, rc


def icon(m, out, cam=None, size=32):
    q = m.quads()
    S = 256
    v = view_3q(q, S, S, margin=1.0, **(cam or {}))
    im = render(q, m.tex, S, S, alpha=True, ssaa=2, **v)
    a = np.array(im).astype(float)
    # recadrage sur la silhouette, carré, puis réduction par moyenne des pixels couverts
    ys, xs = np.nonzero(a[..., 3] > 20)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    pad = int(side * 0.04)
    side += 2 * pad
    big = np.zeros((side, side, 4))
    sx0, sy0 = cx - side // 2, cy - side // 2
    for yy in range(side):
        sy = sy0 + yy
        if 0 <= sy < S:
            lo, hi = max(0, sx0), min(S, sx0 + side)
            big[yy, lo - sx0:hi - sx0] = a[sy, lo:hi]
    small = np.array(Image.fromarray(big.astype(np.uint8), "RGBA").resize((size - 2, size - 2), Image.BOX)).astype(float)
    res = np.zeros((size, size, 4))
    res[1:-1, 1:-1] = small
    alpha = res[..., 3] > 110
    rgb = res[..., :3]
    # contraste un peu relevé, alpha franc, contour sombre d'un pixel
    rgb = np.clip((rgb - 128) * 1.12 + 132, 0, 255)
    outl = np.zeros_like(alpha)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        outl |= np.roll(np.roll(alpha, dy, 0), dx, 1)
    outl &= ~alpha
    final = np.zeros((size, size, 4))
    final[alpha, :3] = rgb[alpha]
    final[alpha, 3] = 255
    final[outl, :3] = (28, 22, 18)
    final[outl, 3] = 255
    Image.fromarray(final.astype(np.uint8), "RGBA").save(out, optimize=True)
    return out


CAMS = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--verif", action="store_true")
    ap.add_argument("--poses", action="store_true")
    ap.add_argument("--icone", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for mid in a.ids:
        m = Posed(mid)
        try:
            cam = dict(getattr(__import__(mid), "CAM", {}))
        except ImportError:
            cam = {}
        if a.ref:
            print(comparison(m, a.ref, os.path.join(a.out, "comparaison_%s.png" % mid), cam))
        if a.poses:
            print(poses_sheet(m, os.path.join(a.out, "poses_%s.png" % mid), cam))
            print(rider_sheet(m, os.path.join(a.out, "cavalier_%s.png" % mid)))
        if a.verif:
            verify(m)
        if a.icone:
            print(icon(m, os.path.join(ASSETS, "textures/item/montures/%s.png" % mid), cam))


if __name__ == "__main__":
    main()
