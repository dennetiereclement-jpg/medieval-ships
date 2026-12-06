"""Caravane 3 -- DRUIDE (1.42.0, equipe C) : bois clair moussu, panneaux verts, banniere verte a l'arbre blanc,
lianes pendantes sur le fronton et les rives, touffes de feuillage le long du toit, fleurs sur les malles de la
galerie, rouleau blanc sur le coffre de l'etal. Usage : python3 tools/caravanes/generate_caravane_druide.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import roof_y  # noqa: E402

TID = "druide"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim",
            vines_side=((1.85, 0.75), (0.95, 0.55), (-0.2, 0.7), (-1.70, 0.6)))


def decor(m, cs, opts):
    D.galerie(m, cs)
    s0 = (1.14, 0.44, 0.64)
    b0, _ = D.malle(m, cs, 0, -1.50, s0)
    D.rouleaux(m, cs, 1, -1.06, -0.30, (-0.27, 0.27), 0.17)
    s2 = (0.96, 0.38, 0.52)
    b2, _ = D.malle(m, cs, 2, 0.40, s2)
    D.etal(m, cs, opts, roll_mat="roll")
    D.lianes(m, cs, opts)
    # touffes de feuillage le long des deux rives du toit
    xe = 0.95
    pts = [(s * xe, roof_y(xe) - 0.04, z) for s in (1, -1) for z in (2.0, 1.1, 0.2, -1.8)]
    D.touffes(m, cs, pts, size=0.32)
    # fleurs sur les couvercles des malles (attachees a l'os du bagage)
    for i, (b, z, size, xs) in enumerate(((b0, -1.50, s0, (-0.36, 0.0, 0.34)), (b2, 0.40, s2, (-0.24, 0.22)))):
        lt, bt = cl.chest_tops(size)
        D.touffes(m, b, [(x, D.GAL_SEAT + bt - 0.03, z + 0.03 * (k % 2)) for k, x in enumerate(xs)],
                  mat="cut_flowers", size=0.2, prefix="fleurs_%d" % i)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=({"pos": [0.0, 3.3, -0.3], "kind": "lucioles", "rate": 2},
                                                           {"pos": [1.2, 2.2, 1.6], "kind": "lucioles", "rate": 1}), write=write)


if __name__ == "__main__":
    main()
