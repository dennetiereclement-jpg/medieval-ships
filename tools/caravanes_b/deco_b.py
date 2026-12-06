"""Petits objets de decor partages par les caravanes 7 a 10 (1.42.0, equipe D) : eclats et grappes de cristal
(os cristal_*), chaines pendantes, cranes, livres, os et cornes. Toutes les pieces collees a une autre y sont
engagees d'au moins 0.02 (jamais posees pile sur une face : pas de faces coplanaires)."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402

P = cl.P


def shard(m, bone, name, base, h, w, ax=0.0, az=0.0, mat="glow_crystal", sink=0.06, d=None):
    """Eclat de cristal : prisme carre de section w x d, hauteur h, pied en base (enfonce de sink), incline de ax
    degres autour de X puis az autour de Z. Le nom doit commencer par glow (plein eclairage)."""
    R = cl.rot(x=ax, z=az)
    up = R @ np.array([0.0, 1.0, 0.0])
    c = np.array(base, float) + up * (h / 2 - sink)
    d = d or w
    return m.box(bone, name, c[0] - w / 2, c[1] - h / 2, c[2] - d / 2, c[0] + w / 2, c[1] + h / 2, c[2] + d / 2, mat,
                 rot=R)


def crystal_cluster(m, parent, k, base, s=1.0, rock="block", n=4, seed=0, mat="glow_crystal"):
    """Grappe de cristaux dans l'os cristal_k (pivot au pied) : socle de roche, n eclats lumineux. Renvoie le centre
    lumineux (emetteur de particules)."""
    rng = np.random.RandomState(seed + 17 * k)
    bx, by, bz = base
    b = m.bone("cristal_%d" % k, parent, pivot=(bx, by, bz))
    r = 0.2 * s
    m.box(b, "cristal_%d_roche" % k, bx - r, by - 0.07, bz - r * 0.85, bx + r, by + 0.1 * s, bz + r * 0.85, rock)
    m.box(b, "cristal_%d_roche_b" % k, bx - r * 0.7, by - 0.05, bz - r * 1.05, bx + r * 0.7, by + 0.14 * s,
          bz + r * 1.05, rock)
    top = by + 0.1 * s
    tips = []
    specs = [(0.0, 0.0, 0.62, 0.15)] + [(rng.uniform(-28, 28), rng.uniform(-30, 30), rng.uniform(0.3, 0.45),
                                          rng.uniform(0.09, 0.12)) for _ in range(n - 1)]
    for i, (ax, az, h, w) in enumerate(specs):
        off = np.array([0.0 if i == 0 else rng.uniform(-0.6, 0.6) * r, 0.0,
                        0.0 if i == 0 else rng.uniform(-0.6, 0.6) * r])
        p = np.array([bx, top, bz]) + off
        shard(m, b, "glow_cristal_%d_%d" % (k, i), p, h * s, w * s, ax, az, mat=mat, sink=0.08 * s)
        tips.append(p + np.array([0.0, h * s * 0.6, 0.0]))
    return b, (bx, top + 0.3 * s, bz)


def chain(m, bone, name, a, b, sag=0.12, n=None, mat="chain"):
    """Chaine pendante (corde a maillons) de a a b, fleche sag."""
    return cl.rope_line(m, bone, name, a, b, th=1.5 * P, mat=mat, sag=sag, n=n)


def horn(m, bone, name, base, direction, L, w0, segs=3, curl=(0.0, 0.25, 0.0), mat="bone_s"):
    """Corne / defense : segments de plus en plus fins, chacun engage dans le precedent, courbe par curl."""
    p = np.array(base, float)
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    cu = np.array(curl, float)
    out = []
    for i in range(segs):
        w = w0 * (1.0 - 0.28 * i)
        q = p + d * (L / segs)
        out.append(cl.rod(m, bone, "%s_%d" % (name, i), p - d * (0.03 if i else 0.0), q, w=w, mat=mat, end=mat))
        p = q
        d = d + cu
        d /= np.linalg.norm(d)
    return p
