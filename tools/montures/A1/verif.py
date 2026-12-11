#!/usr/bin/env python3
"""Vérification des poses extrêmes (1.50.0, équipe A1) : pattes ±35°, genoux ±35°, tête et cou ±25°, queue ±30°.

Chaque cube est une boîte orientée (os posés comme BbModel) ; pour chaque pose, les cubes des os qui bougent sont
confrontés aux autres (test des axes séparateurs). Une pièce qui s'enfonce dans une autre plus qu'au repos (au-delà de
TOL pixels) est signalée. Les traversées du cœur du corps par le haut d'une jambe (son pivot est dans le corps) sont
invisibles et ne comptent pas : seules les pièces extérieures (armure, selle, sacoches, engrenages, chaudières, autres
jambes, tête, queue) sont confrontées.

    python3 tools/montures/A1/verif.py <id>
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montlib  # noqa: E402
import rendu  # noqa: E402

TOL = 0.35


def bone_mats(d, pose):
    piv, chain_of = rendu.groups(d)
    loc = {}
    for name, (o, parent) in piv.items():
        p = pose.get(name)
        if p is None:
            R, t = np.eye(3), np.zeros(3)
        else:
            r, tr = (p, (0, 0, 0)) if not isinstance(p[0], (tuple, list)) else p
            Rr = montlib.rot_bb(r)
            R, t = Rr, o - Rr @ o + np.array(tr, float)
        loc[name] = (R, t, parent)
    world = {}

    def get(n):
        if n in world:
            return world[n]
        R, t, parent = loc[n]
        if parent is None:
            world[n] = (R, t)
        else:
            PR, Pt = get(parent)
            world[n] = (PR @ R, PR @ t + Pt)
        return world[n]

    for n in loc:
        get(n)
    return world, chain_of


def obbs(d, pose):
    world, chain_of = bone_mats(d, pose)
    out = []
    for e in d["elements"]:
        ch = chain_of[e["uuid"]]
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        o = np.array(e.get("origin", [0, 0, 0]), float)
        Re = montlib.rot_bb(e.get("rotation", [0, 0, 0]))
        c = Re @ ((f + t) / 2 - o) + o
        R, tr = world[ch[0]]
        out.append((e["name"], ch, R @ c + tr, R @ Re, (t - f) / 2))
    return out


def depth(a, b):
    ca, Ra, ea = a[2], a[3], a[4]
    cb, Rb, eb = b[2], b[3], b[4]
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            v = np.cross(Ra[:, i], Rb[:, j])
            n = np.linalg.norm(v)
            if n > 1e-6:
                axes.append(v / n)
    d = cb - ca
    best = np.inf
    for L in axes:
        ra = np.sum(ea * np.abs(Ra.T @ L))
        rb = np.sum(eb * np.abs(Rb.T @ L))
        p = ra + rb - abs(d @ L)
        if p <= 0:
            return 0.0
        best = min(best, p)
    return best


def subtree(d, bone):
    piv, _ = rendu.groups(d)
    out = {bone}
    changed = True
    while changed:
        changed = False
        for n, (_, parent) in piv.items():
            if parent in out and n not in out:
                out.add(n)
                changed = True
    return out


def poses_pour(d):
    piv, _ = rendu.groups(d)
    has = set(piv)
    P = []
    quad = all(b in has for b in ("leg_fl", "leg_fr", "leg_bl", "leg_br"))
    if quad:
        P.append(("pattes A (+35/−35)", {"leg_fl": (35, 0, 0), "leg_br": (35, 0, 0), "leg_fr": (-35, 0, 0), "leg_bl": (-35, 0, 0)}))
        P.append(("pattes B (−35/+35)", {"leg_fl": (-35, 0, 0), "leg_br": (-35, 0, 0), "leg_fr": (35, 0, 0), "leg_bl": (35, 0, 0)}))
        P.append(("galop, genoux pliés", {"leg_fl": (-35, 0, 0), "leg_fr": (-25, 0, 0), "leg_bl": (35, 0, 0), "leg_br": (25, 0, 0),
                                          "leg_fl_low": (35, 0, 0), "leg_fr_low": (30, 0, 0), "leg_bl_low": (-35, 0, 0),
                                          "leg_br_low": (-30, 0, 0)}))
    else:
        P.append(("pattes A (+35/−35)", {"leg_l": (35, 0, 0), "leg_r": (-35, 0, 0), "leg_l_low": (-35, 0, 0), "arm_l": (35, 0, 0),
                                         "arm_r": (-35, 0, 0)}))
        P.append(("pattes B (−35/+35)", {"leg_l": (-35, 0, 0), "leg_r": (35, 0, 0), "leg_r_low": (-35, 0, 0), "arm_l": (-35, 0, 0),
                                         "arm_r": (35, 0, 0)}))
        P.append(("genoux +35", {"leg_l_low": (35, 0, 0), "leg_r_low": (35, 0, 0), "leg_l": (-20, 0, 0), "leg_r": (20, 0, 0)}))
    P.append(("tête haute +25", {"head": (25, 0, 0), "jaw": (-20, 0, 0)}))
    P.append(("tête basse −25", {"head": (-25, 0, 0)}))
    P.append(("tête à gauche +25", {"head": (0, 25, 0), "ear_l": (0, 0, 25), "ear_r": (0, 0, -25)}))
    P.append(("tête à droite −25", {"head": (0, -25, 0)}))
    P.append(("cou levé +25", {"neck": (25, 0, 0)}))
    P.append(("cou baissé −25", {"neck": (-25, 0, 0)}))
    P.append(("cou tourné ±25", {"neck": (0, 25, 0)}))
    P.append(("cou et tête +15/+15", {"neck": (15, 0, 0), "head": (15, 0, 0)}))
    P.append(("cou et tête −15/−15", {"neck": (-15, 0, 0), "head": (-15, 0, 0)}))
    if "tail" in has:
        P.append(("queue à gauche (+30)", {"tail": (0, 30, 0), "tail_2": (0, 30, 0), "tail_3": (0, 30, 0)}))
        P.append(("queue à droite (−30)", {"tail": (0, -30, 0), "tail_2": (0, -30, 0), "tail_3": (0, -30, 0)}))
        P.append(("queue rentrée (+30)", {"tail": (30, 0, 0), "tail_2": (30, 0, 0), "tail_3": (30, 0, 0)}))
        P.append(("queue relevée (−30)", {"tail": (-30, 0, 0), "tail_2": (-30, 0, 0), "tail_3": (-30, 0, 0)}))
    P.append(("3q dos, roulis 8°", {"body": (0, 0, 8)}))
    return [(n, {k: v for k, v in p.items() if k in has}) for n, p in P]


def check(d, pose, core=()):
    rest = obbs(d, {})
    posed = obbs(d, pose)
    moved = set()
    for b in pose:
        moved |= subtree(d, b)
    if "body" in pose:  # le roulis du corps emporte tout : rien ne bouge relativement
        return []
    bad = []
    for i, a in enumerate(posed):
        if a[1][0] not in moved:
            continue
        for j, b in enumerate(posed):
            if _same_group(a[1], b[1], pose) or b[0] in core or a[0] in core:
                continue
            if min(np.min(b[4]), np.min(a[4])) < 0.05:
                continue
            dp = depth(a, b)
            if dp > TOL:
                dr = depth(rest[i], rest[j])
                if dp > dr + TOL:
                    bad.append((round(dp - dr, 2), a[0], b[0]))
    bad.sort(reverse=True)
    out, seen = [], set()
    for x in bad:
        k = (x[1], x[2]) if x[1] < x[2] else (x[2], x[1])
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def _same_group(ca, cb, pose):
    """Deux cubes bougent ensemble s'ils ont le même os posé le plus proche ; un os posé et son parent direct se
    recouvrent à l'articulation (genou, nuque, attache de la queue), ce qui est voulu."""
    def top(ch):
        for n in ch:
            if n in pose:
                return n
        return None
    ta, tb = top(ca), top(cb)
    if ta == tb:
        return True
    for t, ch, other in ((ta, ca, cb), (tb, cb, ca)):
        if t is not None:
            i = ch.index(t)
            if i + 1 < len(ch) and ch[i + 1] == other[0]:
                return True
    return False


def rapport(d, m=None, core=None):
    if core is None:
        core = set()
        if m is not None:
            core = {e.name for e in m.elements if "coeur" in e.tags}
        core |= {e["name"] for e in d["elements"] if e["name"].startswith("corps")}
    tot = 0
    for name, pose in poses_pour(d):
        bad = check(d, pose, core)
        tot += len(bad)
        print("  %-26s %s" % (name, "ok" if not bad else "%d : %s" % (len(bad), bad[:6])))
    return tot


if __name__ == "__main__":
    ident = sys.argv[1]
    d, _ = rendu.load(os.path.join(montlib.ASSETS, "models/entity/montures/%s.bbmodel" % ident))
    rapport(d)


# ---------------------------------------------------------------------------------------------------------- cavalier
def _obb_dir(center, direction, half):
    z = np.asarray(direction, float)
    z = z / np.linalg.norm(z)
    up = np.array([0.0, 1.0, 0.0])
    x = np.cross(up, z)
    x = x / np.linalg.norm(x)
    y = np.cross(z, x)
    return ("cavalier", (), np.asarray(center, float), np.stack([x, y, z], 1), np.asarray(half, float))


def cavalier(d, hip_dy=1.0, tol=0.5):
    """Le joueur assis à seat_0 dans la pose de monte de Minecraft (jambes presque à l'horizontale vers l'avant, écartées
    de 18°, bras et tête ignorés) : rend les cubes du modèle qu'il traverse de plus de tol pixels, hors siège et tapis de
    selle (on s'assoit dessus)."""
    piv, _ = rendu.groups(d)
    seat = np.array(piv["seat_0"][0], float)
    hip = seat + (0, hip_dy, 0)
    parts = [("torse", ("cavalier", (), hip + (0, 6.0, 0), np.eye(3), np.array([4.0, 6.0, 2.0])))]
    a9, a18 = np.radians(9), np.radians(18)
    for s, k in ((-1, "g"), (1, "d")):
        dr = np.array([s * np.sin(a18) * np.cos(a9), -np.sin(a9), -np.cos(a18) * np.cos(a9)])
        parts.append(("jambe_" + k, _obb_dir(hip + (s * 1.9, 0, 0) + dr * 6.0, dr, (2.0, 2.0, 6.0))))
    out = []
    for e in obbs(d, {}):
        if e[0].startswith(("siege", "tapis")):
            continue
        for nm, p in parts:
            dd = depth(p, e)
            if dd > tol:
                out.append((round(float(dd), 2), nm, e[0]))
    return sorted(out, reverse=True)
