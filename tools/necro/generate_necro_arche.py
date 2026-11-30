"""necro_arche (1.36.0, groupe C) : arche de pierre en ruine moussue, cristaux au pied (case 20 de necro.png).

Deux piliers d'assises de pierres taillees (appareil decale, pierres en saillie ou ebrechees), arc en gradins
fermee par une clef, eboulis au pied, mousse et lianes pendantes, amas de cristaux lumineux au pied du pilier
gauche. ~3.7 x 4.5 x 1.15 blocs. Os : pulse_0 (cristaux facettes) ; only_necrotique_runes (runes sur les faces
interieures des piliers), only_sang_coulures (sang sur la clef et les piliers), only_impie_lierre (lianes et mousse),
only_spectral_givre (givre et stalactites). Arc en assises fines (contour arrondi). Lumiere cuite : les cristaux
baignent les piliers de leur couleur.
    python3 tools/necro/generate_necro_arche.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_arche"
REQUIRED = ("pulse_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_lierre", "only_spectral_givre")
SOURCES = ({"box": ((-0.72, 0.06, 0.0), (-0.1, 0.9, 0.62)), "r": 2.5, "k": 1.5},
           {"box": ((0.38, 0.06, 0.18), (0.62, 0.38, 0.42)), "r": 1.5, "k": 0.9})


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
    # arc : assises fines (0.25) dont les bords suivent deux ellipses (exterieure, intrados)
    cy, Ro, Roy, Ri, Riy = 2.74, 1.78, 1.78, 0.75, 1.08
    y, c = cy, 0
    arc = []
    while y < cy + Roy - 0.06:
        h = min(0.25, cy + Roy - y)
        ym = min(y + h / 2 - cy, Roy * 0.999)
        xo = Ro * math.sqrt(max(0.0, 1 - (ym / Roy) ** 2))
        xi = Ri * math.sqrt(max(0.0, 1 - ((y - cy) / Riy) ** 2)) if y - cy < Riy else 0.0
        spans = [(-xo, -xi), (xi, xo)] if xi > 0.22 else [(-xo, xo)]
        for si, (x0, x1) in enumerate(spans):
            n = max(1, int(round((x1 - x0) / 0.62)))
            cuts = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
            for k in range(n):
                jz0 = rng.choice((0, P, 2 * P))
                jz1 = rng.choice((0, P, 2 * P))
                top = y + h + (P if (k + c) % 3 == 0 else 0)
                mat = "block_moss" if (c >= 4 and rng.random() < 0.5) else "block"
                arc.append(m.box(r, "arc_%d_%d_%d" % (c, si, k), cuts[k], y, -0.5 - jz0 + P / 2, cuts[k + 1], top,
                                 0.5 + jz1 - P / 2, mat))
        y += h
        c += 1
    # eboulis
    for i, (x, z, s) in enumerate(((-2.02, 0.5, 0.3), (-1.0, 0.84, 0.26), (1.1, 0.86, 0.34), (2.0, -0.3, 0.28),
                                   (0.28, 0.74, 0.2), (-0.62, -0.7, 0.24), (1.46, -0.84, 0.22), (-1.6, -0.86, 0.2))):
        nc.rubble(m, r, "eboulis_%d" % i, (x, None, z), (s, s * 0.8, s * 0.9), "block_moss" if i % 3 == 0 else "block")
    # mousse sur l'arc et lianes pendantes (os detail)
    for i, (x, L) in enumerate(((-0.62, 1.5), (-0.36, 1.0), (0.5, 1.2), (0.12, 0.6))):
        yb = min(b.lo[1] for b in arc if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02)
        nc.vine(m, "liane_%d" % i, (x, yb + P, 0.56 + (P if i % 2 else 0)), L, "z", 1)
    for i, (x, y, L) in enumerate(((-1.79, 2.6, 1.0), (1.8, 2.9, 1.3))):
        nc.vine(m, "liane_flanc_%d" % i, (x - (P if x < 0 else -P) * 0.5, y, 0.2), L, "x", -1 if x < 0 else 1)
    # cristaux au pied du pilier gauche
    for i, (x, z, h, w, lean) in enumerate(((-0.46, 0.18, 0.8, 0.34, (-0.04, 0.03)), (-0.16, 0.34, 0.42, 0.22, (0.06, 0.03)),
                                            (-0.68, 0.44, 0.32, 0.18, (-0.05, 0.04)), (0.5, 0.3, 0.3, 0.18, (0.04, 0.02)))):
        nc.crystal(m, crys, "cristal_%d" % i, (x, 0.06, z), h, w, lean)
    # details propres a chaque variante
    piers = [b for b in m.boxes if b.name.startswith("pilier_")]
    on = m.bone("only_necrotique_runes")
    for nm, key in (("pilier_g_1_1", "+x"), ("pilier_g_3_1", "+x"), ("pilier_d_1_0", "-x"), ("pilier_d_3_0", "-x"),
                    ("pilier_g_2_0", "+z"), ("pilier_d_2_1", "+z")):
        b = next(b for b in piers if b.name == nm)
        nc.rune(m, on, "rune_" + nm, b, key, 0.5, s=0.12)
    os_ = m.bone("only_sang_coulures")
    tops = sorted(arc, key=lambda b: -b.hi[1])
    for i, b in enumerate(tops[:4]):
        nc.streak(m, os_, "sang_arc_%d" % i, b, "+z", 0.3 + 0.4 * rng.random(), 0.2 + 0.1 * i, w=2 * P, drop=0.08)
    for i, nm in enumerate(("pilier_g_5_1", "pilier_d_5_0", "pilier_g_3_0", "pilier_d_2_1")):
        b = next(b for b in piers if b.name == nm)
        nc.streak(m, os_, "sang_pilier_%d" % i, b, "+z", 0.5, 0.34, w=2 * P, drop=0.06 if i % 2 else 0)
    oi = m.bone("only_impie_lierre")
    for i, (x, L) in enumerate(((-0.86, 1.3), (0.8, 1.6), (-0.2, 0.7), (0.32, 0.9))):
        yb = min(b.lo[1] for b in arc if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02)
        nc.vine(m, "lierre_%d" % i, (x, yb + P, 0.57 + 0.5 * P), L, "z", 1, bone=oi)
    for i, b in enumerate(tops[:6]):
        nc.crust(m, oi, "mousse_arc_%d" % i, b, "moss", th=P, cover=0.8, rng=rng)
    og = m.bone("only_spectral_givre")
    for i, b in enumerate(tops[:8]):
        nc.crust(m, og, "givre_arc_%d" % i, b, "frost", th=P, cover=0.92, rng=rng)
    for i, x in enumerate((-0.6, -0.3, 0.28, 0.58)):
        yb = min(b.lo[1] for b in arc if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02)
        nc.icicle(m, og, "stalactite_%d" % i, (x, yb, 0.3), 0.14 + 0.08 * (i % 2))
    m.collide((-1.8, 0.0, -0.55, -0.72, 3.2, 0.55))
    m.collide((0.72, 0.0, -0.55, 1.8, 3.2, 0.55))
    m.collide((-1.8, 3.2, -0.55, 1.8, 4.45, 0.55))
    return m


def main():
    return nc.finish(build(), light=7, required=REQUIRED, sources=SOURCES, yaw=-16, pitch=14)


if __name__ == "__main__":
    main()
