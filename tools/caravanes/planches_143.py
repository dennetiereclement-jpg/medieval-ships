"""Planches et controles 1.43.0 / 1.44.0 (equipe M1, caravanes 1 a 5 : royale, guerrier, druide, arcanique,
ingenieur).

Lit ce que le jeu dessine (les .bbmodel et descripteurs ecrits par les generateurs) et produit, dans le dossier de
travail (caravlib.OUT) :
  * caravane_<id>_<VER>.png : exterieur 3/4 avant et 3/4 arriere-haut (vue de la camera de pilotage), porte fermee et
    ouverte (vue de l'arriere et de dessus), interieur vu par la porte ouverte, depuis les places assises (yeux au
    niveau du siege + 1,02 bloc : regard vers l'allee, vers l'avant, vers l'arriere) et coupe de dessus ;
  * les controles (affiches, et renvoyes par check()) :
      - porte : le battant (os porte*, angle du descripteur "doors") balaye de 0 a l'angle sans traverser aucun cube
        de la caisse ni aucune piece rapportee (boites orientees, 21 positions) ;
      - places assises : aucun cube ni piece rapportee dans le volume d'un joueur assis (torse et bras, tete, jambes
        tendues vers l'allee) sur les quatre places interieures ;
      - nombre d'elements.
Le rendu decoupe les polygones au plan proche (camera dans la caisse) et, pour la coupe, au plan horizontal.
Usage : python3 tools/caravanes/planches_143.py [ids...]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravlib as cl  # noqa: E402

DA = cl.DA
ASSETS = cl.ASSETS
VER, VER_AVANT = "1.44.0", "1.43.0"      # version des planches et de la version precedente (--avant)


# ---------------------------------------------------------------- chargement
SRC = None      # dossier d'une autre version (caravane_<id>.bbmodel / .png / .json cote a cote) : planches "avant"


def load(tid):
    n = "caravane_%s" % tid
    if SRC:
        paths = [os.path.join(SRC, n + e) for e in (".bbmodel", ".json", ".png")]
    else:
        paths = [os.path.join(ASSETS, "models/entity/%s.bbmodel" % n), os.path.join(ASSETS, "caravanes/%s.json" % n),
                 os.path.join(ASSETS, "textures/entity/%s.png" % n)]
    with open(paths[0]) as f:
        model = json.load(f)
    with open(paths[1]) as f:
        desc = json.load(f)
    tex = np.asarray(Image.open(paths[2]).convert("RGBA"))
    return model, desc, tex


def door_rots(desc, t=1.0):
    """Rotations des os porte* a l'ouverture t (0..1), au format de DA.with_rot."""
    out = {}
    for d in desc.get("doors", []):
        r = [0.0, 0.0, 0.0]
        r["xyz".index(d.get("axis", "y"))] = float(d["angle"]) * t
        out[d["bone"]] = r
    return out


def atts_build(desc):
    """Pieces rapportees du descripteur -> dicts de caravlib (repere de construction, comme attach())."""
    S = 1.25
    out = []
    for a in desc.get("attachments", []):
        x, y, z = a["pos"]
        p = np.array([-x / 16.0, y / 16.0, -z / 16.0]) / S
        rx, ry, rz = a.get("rot", [0, 0, 0])
        size = a.get("scale", 1.0) / S
        d = dict(bone=a.get("bone"), item=a.get("item"), fallback=a.get("fallback"), size=size, rot=(-rx, ry, -rz),
                 hang=a.get("hang", False), state=a.get("state"))
        if a.get("item") in (None, "minecraft:air"):
            d["item"] = None
        if d["hang"]:
            chain = a.get("chain", 4.0) / 16.0 / S
            d["hook"] = tuple(p)
            d["pos"] = tuple(p - np.array([0, chain + size, 0]))
        else:
            d["pos"] = tuple(p)
        out.append(d)
    return out


# ---------------------------------------------------------------- boites orientees (repere final, blocs)
def _chain_tf(chain):
    def tf(p):
        for g in chain:
            o = np.array(g["origin"], float)
            Rg = DA.pv.rot_zyx(np.array(g.get("rotation", [0, 0, 0]), float))
            p = Rg @ (p - o) + o
        return p

    def rot(M):
        for g in chain:
            M = DA.pv.rot_zyx(np.array(g.get("rotation", [0, 0, 0]), float)) @ M
        return M
    return tf, rot


def obbs(model, rots=None):
    """[(nom, os (du plus proche au plus lointain), centre, axes (colonnes), demi-tailles)] en blocs du repere final."""
    m = DA.with_rot(model, rots) if rots else model
    els = {e["uuid"]: e for e in m["elements"]}
    D = np.diag([-1.0, 1.0, -1.0])
    out = []

    def walk(g, chain):
        chain = [g] + chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
                continue
            e = els[ch]
            f, t = np.array(e["from"], float), np.array(e["to"], float)
            o = np.array(e.get("origin", [0, 0, 0]), float)
            Re = DA.pv.rot_zyx(e.get("rotation", [0, 0, 0]))
            tf, rot = _chain_tf(chain)
            c = tf(Re @ ((f + t) / 2 - o) + o)
            A = rot(Re)
            out.append((e["name"], [x["name"] for x in chain], D @ c / 16.0, D @ A, np.abs(t - f) / 32.0))
    for g in m["outliner"]:
        walk(g, [])
    return out


def att_obbs(atts, S=1.25):
    """Boites orientees approchees des pieces rapportees (silhouettes de caravlib.att_boxes), repere final."""
    out = []
    for a in atts:
        if not a.get("item"):
            continue
        R = cl.att_rot(a.get("rot", (0, 0, 0)))
        for lo, hi, _c in cl.att_boxes(a["item"], a.get("state")):
            lo, hi = np.asarray(lo, float), np.asarray(hi, float)
            c = cl.att_point(a, (lo + hi) / 2) * S
            out.append(("piece:" + a["item"], [a.get("bone") or ""], c, R, (hi - lo) / 32.0 * a["size"] * S))
    return out


def sat(a, b, eps=0.004):
    """Deux boites orientees se penetrent-elles de plus de eps (theoreme de l'axe separateur) ?"""
    ca, Ra, ha = a[2], a[3], a[4]
    cb, Rb, hb = b[2], b[3], b[4]
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            c = np.cross(Ra[:, i], Rb[:, j])
            n = np.linalg.norm(c)
            if n > 1e-6:
                axes.append(c / n)
    d = cb - ca
    for ax in axes:
        ra = sum(ha[k] * abs(np.dot(Ra[:, k], ax)) for k in range(3))
        rb = sum(hb[k] * abs(np.dot(Rb[:, k], ax)) for k in range(3))
        if abs(np.dot(d, ax)) >= ra + rb - eps:
            return False
    return True


def door_check(model, desc, atts, steps=21):
    """Balayage des battants (os porte*) de 0 a leur angle : cubes ou pieces traverses."""
    probs = []
    doors = [d["bone"] for d in desc.get("doors", [])]
    if not doors:
        return ["aucune porte dans le descripteur"]
    rest = obbs(model)
    fixed = [b for b in rest if not any(x in doors for x in b[1])] + att_obbs(atts)
    seen = set()
    for t in np.linspace(0.0, 1.0, steps):
        moving = [b for b in obbs(model, door_rots(desc, t)) if any(x in doors for x in b[1])]
        for mb in moving:
            lo = mb[2] - np.abs(mb[3]) @ mb[4]
            hi = mb[2] + np.abs(mb[3]) @ mb[4]
            for fb in fixed:
                flo = fb[2] - np.abs(fb[3]) @ fb[4]
                fhi = fb[2] + np.abs(fb[3]) @ fb[4]
                if np.any(flo > hi) or np.any(fhi < lo):
                    continue
                if sat(mb, fb) and (mb[0], fb[0]) not in seen:
                    seen.add((mb[0], fb[0]))
                    probs.append("porte a %d%% : %s traverse %s" % (round(t * 100), mb[0], fb[0]))
    return probs


def seat_volumes(desc):
    """Volumes d'un joueur assis sur chaque place interieure (repere final, blocs) : boites alignees (lo, hi).
    Joueur : pieds a y du siege - 0,6 ; bassin a y + 0,03 ; torse et bras (largeur 0,94 avec les bras) jusqu'a
    y + 0,75 ; tete de y + 0,75 a y + 1,2 ; jambes tendues vers l'allee (0,70) a y + 0,03 .. y + 0,27."""
    vols = []
    for k, s in enumerate(desc["seats"][1:], 1):
        x, y, z = s["pos"]
        yaw = s.get("yaw", 0)
        # regard (lacet du moteur : 90 = vers -x, -90 = vers +x ; places laterales seulement)
        fx = -1.0 if yaw > 0 else 1.0
        def bx(a0, a1, y0, y1, w):
            xa, xb = sorted((x + fx * a0, x + fx * a1))
            return (np.array([xa, y + y0, z - w]), np.array([xb, y + y1, z + w]))
        vols.append((k, "torse", bx(-0.13, 0.13, 0.04, 0.75, 0.44)))
        vols.append((k, "tete", bx(-0.22, 0.22, 0.75, 1.2, 0.23)))
        vols.append((k, "jambes", bx(0.0, 0.70, 0.04, 0.27, 0.24)))
    return vols


def seat_check(model, desc, atts):
    probs = []
    allb = obbs(model) + att_obbs(atts)
    for k, part, (lo, hi) in seat_volumes(desc):
        box = ("place", [], (lo + hi) / 2, np.eye(3), (hi - lo) / 2)
        for b in allb:
            if sat(box, b, eps=0.01):
                probs.append("place %d (%s) : %s" % (k, part, b[0]))
    return probs


# ---------------------------------------------------------------- rendu avec decoupe
def _clip(P, UV, n, d):
    """Polygone (P, UV) garde du cote n.p >= d (Sutherland-Hodgman)."""
    outP, outU = [], []
    m = len(P)
    for i in range(m):
        a, b = P[i], P[(i + 1) % m]
        ua, ub = UV[i], UV[(i + 1) % m]
        da, db = np.dot(n, a) - d, np.dot(n, b) - d
        if da >= 0:
            outP.append(a)
            outU.append(ua)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            outP.append(a + (b - a) * t)
            outU.append(ua + (ub - ua) * t)
    return outP, outU


def render(quads, tex, W, H, eye, target, fov=60.0, ortho=None, bg=(34, 38, 48), cuts=(), near=0.02, ambient=1.0):
    """Rasteriseur (ombrage des faces de Minecraft, glow* en pleine lumiere) avec decoupe au plan proche et aux plans
    cuts [(n, d)] (on garde n.p >= d)."""
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up = np.array([0, 1, 0.0])
    if abs(np.dot(up, fwd)) > 0.999:
        up = np.array([0, 0, 1.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    img = np.zeros((H, W, 3), float)
    img[:] = bg
    zbuf = np.full((H, W), np.inf)
    tex = np.asarray(tex)
    tw, th = tex.shape[1], tex.shape[0]
    f = (H / 2) / math.tan(math.radians(fov) / 2) if not ortho else None
    s_o = H / ortho / 1.5 if ortho else None
    for corners, uvs, glow, _ti in quads:
        corners = np.asarray(corners, float)
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n /= nn
        sh = 1.0 if glow else ambient * (0.6 * n[0] ** 2 + 0.8 * n[2] ** 2 + (1.0 if n[1] > 0 else 0.5) * n[1] ** 2)
        P = [c for c in corners]
        U = [np.array(u, float) for u in uvs]
        for cn, cd in cuts:
            P, U = _clip(P, U, np.asarray(cn, float), cd)
            if len(P) < 3:
                break
        if len(P) < 3:
            continue
        C = [np.array([(p - eye) @ right, (p - eye) @ up, (p - eye) @ fwd]) for p in P]
        if not ortho:
            C, U = _clip(C, U, np.array([0, 0, 1.0]), near)
            if len(C) < 3:
                continue
            S2 = [np.array([W / 2 + c[0] * f / c[2], H / 2 - c[1] * f / c[2], c[2]]) for c in C]
        else:
            S2 = [np.array([W / 2 + c[0] * s_o, H / 2 - c[1] * s_o, c[2]]) for c in C]
        for k in range(1, len(S2) - 1):
            a, b, c = S2[0], S2[k], S2[k + 1]
            ua, ub, uc = U[0], U[k], U[k + 1]
            xmin = int(max(0, math.floor(min(a[0], b[0], c[0]))))
            xmax = int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin = int(max(0, math.floor(min(a[1], b[1], c[1]))))
            ymax = int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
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
            col = tex[ty, tx]
            mask &= col[..., 3] > 127
            sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
            mask &= z < sub - 1e-5
            if not mask.any():
                continue
            sub[mask] = z[mask]
            region = img[ymin:ymax + 1, xmin:xmax + 1]
            region[mask] = col[..., :3][mask] * sh
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def scene(model, desc, tex, t_door=0.0):
    """Quads du modele (porte ouverte a t_door) + silhouettes des pieces rapportees, et l'atlas etendu."""
    rots = door_rots(desc, t_door) if t_door > 0 else None
    fs = DA.faces_of(model, rots=rots)
    atts = atts_build(desc)
    extra, ext = cl.standins(atts, 1.25, tex)
    return cl.quads(model, fs) + list(extra), ext


# ---------------------------------------------------------------- planche
def sheet(tid, path=None, title=None):
    model, desc, tex = load(tid)
    q0, ext = scene(model, desc, tex, 0.0)
    q1, _ = scene(model, desc, tex, 1.0)
    pts = np.vstack([np.asarray(c) for c, *_ in q0])
    bg = (34, 38, 48)
    seats = [s["pos"] for s in desc["seats"][1:]]
    s1 = np.array(seats[0])                         # +x, arriere
    s4 = np.array(seats[3])                         # -x, avant
    eye1 = s1 + np.array([0, 1.02, 0])
    eye4 = s4 + np.array([0, 1.02, 0])
    zr = -2.05 * 1.25
    views = [
        ("3/4 avant", 640, 440, dict(**cl.cam(pts, 52, 16, fov=24, zoom=0.78)), q0, ()),
        ("camera de pilotage (arriere-haut)", 640, 440, dict(eye=(1.2, 8.0, -12.5), target=(0.0, 2.6, 1.0), fov=40), q0, ()),
        ("3/4 arriere-haut", 640, 440, dict(**cl.cam(pts, 215, 30, fov=24, zoom=0.78)), q0, ()),
        ("arriere, porte fermee", 420, 440, dict(eye=(0, 2.2, -40), target=(0, 2.2, 0), ortho=4.2), q0, ()),
        ("arriere, porte ouverte", 420, 440, dict(eye=(0, 2.2, -40), target=(0, 2.2, 0), ortho=4.2), q1, ()),
        ("porte ouverte (3/4 arriere)", 640, 440, dict(eye=(-2.6, 3.0, -6.4), target=(0.1, 2.0, -1.6), fov=40), q1, ()),
        ("par la porte ouverte", 640, 440, dict(eye=(0.0, 2.35, zr - 1.6), target=(0.0, 2.45, 0.5), fov=62), q1, ()),
        ("dessus, porte ouverte (toit coupe a 2,9)", 420, 440,
         dict(eye=(0.0, 30.0, -1.0), target=(0.0, 0.0, -1.0 + 1e-3), ortho=4.6), q1, [((0, -1, 0), -2.9)]),
        ("place 1 : vers l'allee", 640, 440, dict(eye=tuple(eye1), target=tuple(eye1 + [-1.0, -0.25, 0.15]), fov=80), q0, ()),
        ("place 1 : vers l'avant", 640, 440, dict(eye=tuple(eye1), target=tuple(eye1 + [-0.35, -0.2, 1.0]), fov=80), q0, ()),
        ("place 4 : vers l'arriere (porte)", 640, 440, dict(eye=tuple(eye4), target=tuple(eye4 + [0.35, -0.2, -1.0]), fov=80), q1, ()),
        ("coupe de dessus (y < 3,0)", 420, 440,
         dict(eye=(0.0, 30.0, -0.5), target=(0.0, 0.0, -0.5 + 1e-3), ortho=3.6), q0, [((0, -1, 0), -3.0)]),
    ]
    ims = []
    for name, W, H, kw, q, cuts in views:
        im = render(q, ext, W, H, bg=bg, cuts=cuts, **kw)
        cl.label(im, name, size=16)
        ims.append(im)
    # mise en page : 3 rangees de 4
    rows = [ims[0:4], ims[4:8], ims[8:12]]
    Wt = max(sum(i.width for i in r) for r in rows)
    Ht = sum(max(i.height for i in r) for r in rows) + 40
    out = Image.new("RGB", (Wt, Ht), bg)
    y = 40
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width
        y += max(i.height for i in r)
    cl.label(out, title or "caravane_%s (%s) : %d elements" % (tid, VER, len(model["elements"])), (10, 8), 22)
    p = path or os.path.join(cl.OUT, "caravane_%s_%s.png" % (tid, VER.replace(".", "")[:3]))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out.save(p)
    return p


def check(tid, verbose=True):
    model, desc, tex = load(tid)
    atts = atts_build(desc)
    rep = {"elements": len(model["elements"]), "doors": desc.get("doors", []),
           "porte": door_check(model, desc, atts), "places": seat_check(model, desc, atts)}
    if verbose:
        print("  CONTROLE %s : %d elements, portes %s" % (tid, rep["elements"], rep["doors"]))
        for p in rep["porte"][:20]:
            print("     PORTE :", p)
        for p in rep["places"][:20]:
            print("     PLACE :", p)
        print("  CONTROLE %s : porte %d probleme(s), places %d probleme(s)" % (tid, len(rep["porte"]), len(rep["places"])))
    return rep


if __name__ == "__main__":
    # --avant DOSSIER : planches de la version precedente (sans controle), ecrites en <OUT>/avant/
    args = sys.argv[1:]
    if "--avant" in args:
        SRC = args[args.index("--avant") + 1]
    ids = [a for a in args if a in cl.IDS] or list(cl.IDS)
    for tid in ids:
        if SRC:
            os.makedirs(os.path.join(cl.OUT, "avant"), exist_ok=True)
            print("planche :", sheet(tid, os.path.join(cl.OUT, "avant", "caravane_%s_%s.png"
                                                    % (tid, VER_AVANT.replace(".", "")[:3])),
                                     "caravane_%s (%s, avant)" % (tid, VER_AVANT)))
        else:
            check(tid)
            print("planche :", sheet(tid))
