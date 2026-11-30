"""necro_arche (1.36.0, groupe C) : arche de pierre en ruine moussue, cristaux au pied (case 20 de necro.png).

Deux piliers d'assises de pierres taillees (appareil decale, pierres en saillie ou ebrechees), arc en gradins
fermee par une clef, eboulis au pied, mousse et lianes pendantes, amas de cristaux lumineux au pied du pilier
gauche. ~3.7 x 4.45 x 1.15 blocs. Os : pulse_0 (cristaux).
    python3 tools/necro/generate_necro_arche.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_arche"
REQUIRED = ("pulse_0",)


def build():
    m = nc.Model(NAME)
    r = m.root
    crys = m.bone("pulse_0")
    rng = random.Random(20)
    # dalles au sol
    m.box(r, "sol_g", -1.92, 0.0, -0.62, -0.58, 0.12, 0.62, "dark")
    m.box(r, "sol_d", 0.58, 0.0, -0.6, 1.92, 0.1, 0.64, "dark")
    m.box(r, "sol_m", -0.62, 0.0, -0.4, 0.62, 0.06, 0.5, "dark")
    # piliers : assises en appareil decale
    heights = (0.46, 0.44, 0.46, 0.42, 0.46, 0.4)
    for sx, nm in ((-1, "g"), (1, "d")):
        y = 0.12 if sx < 0 else 0.1
        for c, h in enumerate(heights):
            split = -1.25 * sx * -1 if False else sx * (1.25 + (0.16 if c % 2 else -0.08))
            xs = sorted((sx * 0.75, sx * 1.75))
            parts = [(xs[0], split), (split, xs[1])] if sx < 0 else [(xs[0], split), (split, xs[1])]
            for k, (x0, x1) in enumerate(parts):
                jx0 = rng.choice((0, P, -P))
                jx1 = rng.choice((0, P, -P))
                jz0 = rng.choice((0, P, 2 * P))
                jz1 = rng.choice((0, P, 2 * P))
                mat = "block_moss" if (c >= 4 and rng.random() < 0.6) or rng.random() < 0.2 else "block"
                hh = h - (0.08 if (sx > 0 and c == 5 and k == 1) else 0)
                m.box(r, "pilier_%s_%d_%d" % (nm, c, k), x0 + (jx0 if k == 0 else 0), y, -0.5 - jz0 + P,
                      x1 + (jx1 if k == 1 else 0), y + hh, 0.5 + jz1 - P, mat)
            y += h
    # arc en gradins et clef
    arc = (("sommier_g", -1.78, -0.72, 2.74, 3.24), ("voussoir_g1", -1.6, -0.64, 3.16, 3.66), ("voussoir_g2", -1.3, -0.36, 3.58, 4.06),
           ("clef", -0.42, 0.42, 3.84, 4.44), ("voussoir_d2", 0.34, 1.24, 3.56, 4.0), ("voussoir_d1", 0.62, 1.6, 3.14, 3.64),
           ("sommier_d", 0.72, 1.78, 2.72, 3.2))
    for i, (nm, x0, x1, y0, y1) in enumerate(arc):
        dz = (P, 0, 2 * P, -P, P, 0, 2 * P)[i]
        m.box(r, nm, x0, y0, -0.52 - dz * 0.5, x1, y1, 0.52 + dz, "block_moss" if i in (2, 3, 4) else "block")
    # eboulis
    for i, (x, z, s) in enumerate(((-2.02, 0.5, 0.3), (-1.0, 0.84, 0.26), (1.1, 0.86, 0.34), (2.0, -0.3, 0.28),
                                   (0.28, 0.74, 0.2), (-0.62, -0.7, 0.24), (1.46, -0.84, 0.22), (-1.6, -0.86, 0.2))):
        nc.rubble(m, r, "eboulis_%d" % i, (x, None, z), (s, s * 0.8, s * 0.9), "block_moss" if i % 3 == 0 else "block")
    # mousse sur l'arc et lianes pendantes (os detail)
    m.box(m.detail, "mousse_clef", -0.38, 4.44, -0.4, 0.3, 4.5, 0.36, "moss")
    m.box(m.detail, "mousse_g2", -1.24, 4.06, -0.3, -0.5, 4.12, 0.4, "moss")
    for i, (x, y, L) in enumerate(((-0.62, 3.58, 1.6), (-0.48, 3.84, 1.1), (0.52, 3.56, 1.3), (0.9, 3.14, 0.9),
                                   (-1.0, 3.16, 1.2), (0.2, 3.84, 0.62))):
        nc.vine(m, "liane_%d" % i, (x, y, 0.56 + (P if i % 2 else 0)), L, "z", 1)
    for i, (x, y, L) in enumerate(((-1.79, 2.6, 1.0), (1.8, 2.9, 1.3))):
        nc.vine(m, "liane_flanc_%d" % i, (x - (P if x < 0 else -P) * 0.5, y, 0.2), L, "x", -1 if x < 0 else 1)
    # cristaux au pied du pilier gauche
    for i, (x, z, h, w, lean) in enumerate(((-0.46, 0.18, 0.8, 0.34, (-0.04, 0.03)), (-0.16, 0.34, 0.42, 0.22, (0.06, 0.03)),
                                            (-0.68, 0.44, 0.32, 0.18, (-0.05, 0.04)), (0.5, 0.3, 0.3, 0.18, (0.04, 0.02)))):
        nc.crystal(m, crys, "cristal_%d" % i, (x, 0.06, z), h, w, lean)
    m.collide((-1.8, 0.0, -0.55, -0.72, 3.2, 0.55))
    m.collide((0.72, 0.0, -0.55, 1.8, 3.2, 0.55))
    m.collide((-1.8, 3.2, -0.55, 1.8, 4.45, 0.55))
    return m


def main():
    return nc.finish(build(), light=7, required=REQUIRED, yaw=-16, pitch=14)


if __name__ == "__main__":
    main()
