"""Membres des montures de l'équipe A1 (1.51) : segments aux arêtes abattues, membres effilés, bagues et sabots.

Section « en croix » : deux poutres croisées (w − 2c) × d et w × (d − 2c), qui donnent un bloc aux arêtes longues
abattues de c, net comme les pattes des photos, sans les pointes des prismes à 45°. Pixels Blockbench, avant vers −Z.
"""
import numpy as np

from montlib import rot_bb


def seg(m, bone, name, p0, p1, w, d, c, mat, extra=0.0, **kw):
    """Segment de p0 à p1, section w (x local, proche de x) × d (proche de z), arêtes longues abattues de c."""
    c = min(c, w / 2 - 0.05, d / 2 - 0.05)
    return [m.beam(bone, name, p0, p1, (w - 2 * c, d), mat, extra=extra, **kw),
            m.beam(bone, name + "_l", p0, p1, (w, d - 2 * c), mat, extra=extra - 0.04, **kw)]


def cone(m, bone, name, p0, p1, wd0, wd1, c, mat, n=2, recouvre=0.3, **kw):
    """Membre effilé de p0 (section wd0) à p1 (section wd1) en n segments qui se recouvrent de recouvre."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    out = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        tm = (t0 + t1) / 2
        w = wd0[0] + (wd1[0] - wd0[0]) * tm
        d = wd0[1] + (wd1[1] - wd0[1]) * tm
        a = p0 + (p1 - p0) * t0 - (u * recouvre / 2 if i > 0 else 0)
        b = p0 + (p1 - p0) * t1 + (u * recouvre / 2 if i < n - 1 else 0)
        out += seg(m, bone, name, a, b, w, d, c * (1 - 0.15 * i), mat, **kw)
    return out


def bloc(m, bone, name, center, size, c, mat, rot=(0, 0, 0), **kw):
    """Bloc centré, arêtes verticales (y) abattues de c : bagues, articulations, sabots."""
    cx, cy, cz = center
    w, h, d = size
    c = min(c, w / 2 - 0.05, d / 2 - 0.05)
    return [m.cbox(bone, name, (cx, cy, cz), (w - 2 * c, h, d), mat, rot=rot, **kw),
            m.cbox(bone, name + "_l", (cx, cy, cz), (w, h - 0.02, d - 2 * c), mat, rot=rot, **kw)]


def sabot(m, bone, name, x, z, w, d, mat="bois", couronne="cuir", fer="fer", h=3.2, evase=1.2, **kw):
    """Sabot évasé de cheval : couronne plus sombre en haut, corne qui s'élargit vers le bas, fer d'acier dessous.
    w × d : section au sol (sans le fer) ; evase : retrait du haut de la corne, de chaque côté."""
    out = []
    out += bloc(m, bone, name + "_couronne", (x, h - 0.35, z + 0.15), (w - 2 * evase - 0.4, 0.7, d - 2 * evase - 0.2), 0.9,
                couronne, stitch=False)
    hh = h - 0.7 - 0.4
    out += bloc(m, bone, name + "_haut", (x, 0.4 + hh * 0.75, z + 0.1), (w - evase, hh * 0.5, d - evase), 1.1, mat)
    out += bloc(m, bone, name, (x, 0.4 + hh * 0.25, z), (w, hh * 0.5 + 0.02, d), 1.3, mat)
    out += bloc(m, bone, name + "_fer", (x, 0.2, z), (w + 0.2, 0.4, d + 0.2), 1.35, fer, rust=0.0)
    return out


def tambour(m, bone, name, center, a, hx, mat, **kw):
    """(1.52) Articulation sans fente, d'après le contrôle rendu.fentes de l'équipe A2 : tambour à section octogonale
    régulière (axe x, chanfrein a.(2 − √2)) centré sur le pivot de l'os du bas. Tourné autour de x, il garde sa forme : le
    haut de la patte, plus étroit que lui et arrêté sous le pivot, et le bas, né dedans, restent jointifs à toutes les
    poses. a : demi-hauteur (apothème) ; hx : demi-longueur en x. Six cubes ; les faces cachées les unes par les autres
    ne sont pas peintes (atlas) : le noyau garde dessus, dessous et bouts, la tranche l'avant, l'arrière et les bouts,
    chaque coin à 45° sa seule face extérieure et ses bouts."""
    x, y, z = center
    c = a * (2 - 2 ** 0.5)
    out = [m.box(bone, name, (x - hx, y - a, z - a + c), (x + hx, y + a, z + a - c), mat, faces=("up", "down", "west", "east"),
                 **kw),
           m.box(bone, name + "_l", (x - hx, y - a + c, z - a), (x + hx, y + a - c, z + a), mat,
                 faces=("north", "south", "west", "east"), **kw)]
    R = rot_bb((45, 0, 0))
    normals = {"north": (0, 0, -1), "south": (0, 0, 1), "up": (0, 1, 0), "down": (0, -1, 0)}
    d = c * 2 ** 0.5
    for sy in (-1, 1):
        for sz in (-1, 1):
            out_dir = np.array((0.0, sy, sz))
            best = max(normals, key=lambda f: float((R @ np.array(normals[f], float)) @ out_dir))
            kh = dict(kw)
            kh.setdefault("hl", 1.12)
            out.append(m.cbox(bone, name + "_ch", (x, y + sy * (a - c), z + sz * (a - c)), (2 * hx - 0.04, d, d), mat,
                              rot=(45, 0, 0), faces=(best, "west", "east"), **kh))
    return out
