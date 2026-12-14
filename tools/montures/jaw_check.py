#!/usr/bin/env python3
"""Contrôle des mâchoires des montures (1.54, toutes équipes) : la charnière tient-elle, la bouche fermée est-elle pleine ?

    python3 tools/montures/jaw_check.py [id...] [--assets <dossier>] [--pas 5] [--max 25] [--seuil 0.2] [--images <dossier>]

Sans id : toutes les montures dont le modèle a un os « jaw ». Le modèle est lu comme le lit BbModel.java : os imbriqués
(pivot, rotation Rz·Ry·Rx), cubes absolus avec leur rotation propre autour de leur origine, en pixels Blockbench.
MontureRig ouvre la mâchoire par une rotation négative en x de l'os jaw (le bout descend) : jusqu'à 12° au repos et au
trot, jusqu'à 25° pendant les réactions.

Pour chaque angle d'ouverture (0, 5, ..., 25°), la tête (l'os head et ses os enfants, sans jaw) et la mâchoire (jaw et
ses os enfants) sont projetées en silhouettes orthogonales, de profil et de trois-quarts (30° vers l'avant et vers
l'arrière), au dixième de pixel. Dans chaque colonne, on part du haut de la mâchoire et on monte : le « jour » est la
hauteur de fond traversée avant de rencontrer la tête.

- **Charnière** : le jour le plus grand dans les colonnes de l'arrière de la mâchoire (les derniers 15 % de sa
  longueur, 1,5 px au moins). Échec au-delà du seuil (0,2 px).
- **Bouche fermée** (0°, de profil) : le jour le plus grand dans toutes les colonnes où la tête passe au-dessus de la
  mâchoire. Un jour au-delà du seuil veut dire qu'on voit le fond à travers la bouche.

Les colonnes où la tête ne passe pas au-dessus de la mâchoire (le bout d'un bec plus long que l'autre) ne comptent pas.
--images : une planche <id>_jaw.png par animal (silhouettes de profil à chaque angle : tête en gris, mâchoire en brun,
jour de la charnière en rouge, jour de la bouche fermée en orange). Code de sortie 1 si un contrôle échoue.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
RES = 0.1  # px par cellule
VUES = (("profil", 0.0), ("3/4 avant", 30.0), ("3/4 arrière", -30.0))


def rot(deg):
    a, b, c = (math.radians(float(v)) for v in deg)
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


class Modele:
    def __init__(self, path):
        with open(path) as f:
            self.d = json.load(f)
        self.els = {e["uuid"]: e for e in self.d["elements"]}
        self.groups, self.parent, self.order = {}, {}, []

        def walk(g, par):
            self.groups[g["name"]] = g
            self.parent[g["name"]] = par
            self.order.append(g["name"])
            for c in g.get("children", []):
                if isinstance(c, dict):
                    walk(c, g["name"])

        for g in self.d["outliner"]:
            if isinstance(g, dict):
                walk(g, None)

    def sous_arbre(self, racine, sauf=()):
        out = set()
        for n in self.order:
            b, dedans = n, False
            while b is not None:
                if b in sauf:
                    break
                if b == racine:
                    dedans = True
                    break
                b = self.parent[b]
            if dedans:
                out.add(n)
        return out

    def matrices(self, pose):
        M = {}
        for n in self.order:
            g = self.groups[n]
            o = np.array(g.get("origin", [0, 0, 0]), float)
            r = np.array(g.get("rotation", [0, 0, 0]), float) + np.array(pose.get(n, (0, 0, 0)), float)
            T = np.eye(4)
            T[:3, :3] = rot(r)
            T[:3, 3] = o - T[:3, :3] @ o
            p = self.parent[n]
            M[n] = (M[p] if p is not None else np.eye(4)) @ T
        return M

    def coins(self, bones, pose):
        """Les huit coins (px) de chaque cube des os donnés."""
        M = self.matrices(pose)
        out = []
        for n in bones:
            for c in self.groups[n].get("children", []):
                if isinstance(c, dict) or c not in self.els:
                    continue
                e = self.els[c]
                if not e.get("faces"):
                    continue
                f, t = np.array(e["from"], float), np.array(e["to"], float)
                o = np.array(e.get("origin", [0, 0, 0]), float)
                R = rot(e.get("rotation", [0, 0, 0]))
                P = np.array([[(t if i >> k & 1 else f)[k] for k in range(3)] for i in range(8)])
                P = (R @ (P - o).T).T + o
                P = (M[n][:3, :3] @ P.T).T + M[n][:3, 3]
                out.append(P)
        return out


def enveloppe(pts):
    pts = sorted(set(map(tuple, np.round(pts, 6))))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def silhouettes(cubes_t, cubes_j, az, eps=0.02):
    """Masques (lignes = y vers le haut, colonnes = axe horizontal de la vue) de la tête et de la mâchoire."""
    a = math.radians(az)
    u = np.array([-math.sin(a), 0.0, math.cos(a)])  # axe horizontal de l'écran ; az 0 : +z (vers l'arrière)
    proj = lambda P: np.stack([P @ u, P[:, 1]], axis=1)
    pt = [proj(P) for P in cubes_t]
    pj = [proj(P) for P in cubes_j]
    allp = np.concatenate(pt + pj)
    h0, v0 = allp.min(axis=0) - 1
    h1, v1 = allp.max(axis=0) + 1
    W, H = int((h1 - h0) / RES) + 1, int((v1 - v0) / RES) + 1
    hs = h0 + (np.arange(W) + 0.5) * RES
    vs = v0 + (np.arange(H) + 0.5) * RES

    def fill(polys):
        m = np.zeros((H, W), bool)
        for P in polys:
            hull = enveloppe(P)
            if len(hull) < 3:
                continue
            hull = np.array(hull)
            x0, y0 = hull.min(axis=0)
            x1, y1 = hull.max(axis=0)
            i0, i1 = max(0, int((x0 - h0) / RES) - 1), min(W, int((x1 - h0) / RES) + 2)
            j0, j1 = max(0, int((y0 - v0) / RES) - 1), min(H, int((y1 - v0) / RES) + 2)
            X, Y = np.meshgrid(hs[i0:i1], vs[j0:j1])
            ok = np.ones(X.shape, bool)
            for k in range(len(hull)):
                p, q = hull[k - 1], hull[k]
                e = q - p
                n = math.hypot(*e)
                if n < 1e-9:
                    continue
                ok &= (e[0] * (Y - p[1]) - e[1] * (X - p[0])) / n >= -eps
            m[j0:j1, i0:i1] |= ok
        return m

    return fill(pt), fill(pj), hs


def jours(T, J, hs, zone=None):
    """Jour au-dessus de la mâchoire, colonne par colonne (px) ; None si la tête ne passe pas au-dessus."""
    out = []
    any_t = T.any(axis=0)
    for c in range(J.shape[1]):
        if zone is not None and not zone[c]:
            continue
        col = J[:, c]
        if not col.any() or not any_t[c]:
            continue
        jt = np.nonzero(col)[0].max()
        above = T[jt + 1:, c]
        if not above.any():
            continue
        k = int(np.argmax(above))  # première cellule de tête au-dessus
        out.append((hs[c], k * RES))
    return out


def image(T, J, hs, g, b, seuil, titre):
    from PIL import Image, ImageDraw
    H, W = T.shape
    a = np.full((H, W, 3), (38, 41, 50), np.uint8)
    a[T] = (170, 170, 175)
    a[J] = (150, 100, 60)
    a[T & J] = (120, 120, 90)
    for liste, col in ((b, (255, 160, 0)), (g, (255, 40, 40))):
        for h, j in liste:
            if j > seuil:
                c = int(np.argmin(np.abs(hs - h)))
                jt = np.nonzero(J[:, c])[0].max()
                a[jt + 1:jt + 1 + int(round(j / RES)), c] = col
    im = Image.fromarray(a[::-1])
    k = max(1, int(220 / max(H, W) + 0.999))
    im = im.resize((W * k, H * k), Image.NEAREST)
    ImageDraw.Draw(im).text((3, 2), titre, fill=(255, 255, 255))
    return im


def controle(path, pas=5, amax=25, seuil=0.2, verbose=True, images=None):
    m = Modele(path)
    if "jaw" not in m.groups or "head" not in m.groups:
        return None
    jaw = m.sous_arbre("jaw")
    tete = m.sous_arbre("head", sauf=("jaw",))
    piv = m.groups["jaw"]["origin"]
    lignes, echec, ims = [], False, []
    for ang in range(0, amax + 1, pas):
        pose = {"jaw": (-ang, 0, 0)}
        ct, cj = m.coins(tete, pose), m.coins(jaw, pose)
        res = []
        for nom, az in VUES:
            T, J, hs = silhouettes(ct, cj, az)
            cols = np.nonzero(J.any(axis=0))[0]
            back = hs[cols].max()
            L = hs[cols].max() - hs[cols].min()
            zone = hs >= back - max(1.5, 0.15 * L)
            g = jours(T, J, hs, zone)
            jmax = max((x[1] for x in g), default=0.0)
            res.append((nom, jmax))
            if nom == "profil" and ang == 0:
                bouche = jours(T, J, hs)
                bmax = max((x[1] for x in bouche), default=0.0)
                nb = sum(1 for x in bouche if x[1] > seuil)
            if images and nom == "profil":
                ims.append(image(T, J, hs, g, bouche if ang == 0 else [], seuil, "%d°" % ang))
        ok = all(j <= seuil for _, j in res)
        echec |= not ok
        txt = "  %2d°  charnière %s  (%s)" % (ang, "ok" if ok else "ÉCHEC",
                                             ", ".join("%s %.2f px" % (n, j) for n, j in res))
        if ang == 0:
            okb = bmax <= seuil
            echec |= not okb
            txt += "\n       bouche fermée %s  (jour le plus grand %.2f px de profil, %d colonnes au-delà de %.1f px)" % (
                "ok" if okb else "ÉCHEC : on voit le fond", bmax, nb, seuil)
        lignes.append(txt)
    if images and ims:
        from PIL import Image
        os.makedirs(images, exist_ok=True)
        W = sum(i.width for i in ims) + 4 * len(ims)
        H = max(i.height for i in ims)
        sheet = Image.new("RGB", (W, H), (20, 20, 24))
        x = 0
        for i in ims:
            sheet.paste(i, (x, 0))
            x += i.width + 4
        sheet.save(os.path.join(images, os.path.basename(path)[:-8] + "_jaw.png"))
    if verbose:
        print("%s  (pivot de jaw %s)" % (os.path.basename(path)[:-8], ", ".join("%.2f" % v for v in piv)))
        print("\n".join(lignes))
    return not echec


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--assets", default=ASSETS)
    ap.add_argument("--pas", type=int, default=5)
    ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--seuil", type=float, default=0.2)
    ap.add_argument("--images")
    a = ap.parse_args()
    d = os.path.join(a.assets, "models/entity/montures")
    ids = a.ids or sorted(f[:-8] for f in os.listdir(d) if f.endswith(".bbmodel") and not f.endswith("_lod.bbmodel"))
    tout_ok, vus = True, 0
    for i in ids:
        r = controle(os.path.join(d, i + ".bbmodel"), a.pas, a.max, a.seuil, images=a.images)
        if r is None:
            if a.ids:
                print("%s : pas d'os jaw" % i)
            continue
        vus += 1
        tout_ok &= r
    print("%d mâchoire(s) : %s" % (vus, "toutes ok" if tout_ok else "ÉCHEC"))
    sys.exit(0 if tout_ok else 1)


if __name__ == "__main__":
    main()
