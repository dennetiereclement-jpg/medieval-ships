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
            vines_side=((1.85, 0.8), (1.4, 0.55), (0.95, 0.65), (0.5, 0.75), (0.05, 0.6), (-0.2, 0.85),
                        (-1.70, 0.7)))


def decor(m, cs, opts):
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    tops = D.pile(m, cs, chest_top="chest", band="trim", sack="cloth")
    D.etal(m, cs, opts, roll_mat="roll")
    D.lianes(m, cs, opts)
    # touffes de feuillage le long des deux rives du toit
    xe = 0.95
    pts = [(s * xe, roof_y(xe) - 0.04, z) for s in (1, -1) for z in (2.0, 1.55, 1.1, 0.65, 0.2, -0.3, -1.8)]
    D.touffes(m, cs, pts, size=0.34)
    # touffes fleuries (roses / violettes) sur les dessus des bagages (attachees a l'os du bagage)
    for i, key in enumerate(("arriere", "avant")):
        b, yt, z, size = tops[key]
        xs = (-0.3, 0.0, 0.28) if size[0] > 0.8 else (-0.22, 0.2)
        D.touffes(m, b, [(x, yt - 0.03, z + 0.04 * (k % 2)) for k, x in enumerate(xs)],
                  mat="cut_flowers", size=0.26, prefix="fleurs_%d" % i)
    b, yt, z, xs = tops["tonneaux"]
    D.touffes(m, b, [(x, yt - 0.03, z) for x in xs], mat="cut_flowers", size=0.24, prefix="fleurs_t")
    # feuillage sur la hampe des bannieres
    D.touffes(m, cs, [(s * 1.2325, B.ROOF_EY + 0.05, zz) for s in (1, -1) for zz in (-1.45, -0.47)],
              size=0.24, prefix="feuilles_hampe")


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=({"pos": [0.0, 3.3, -0.3], "kind": "lucioles", "rate": 2},
                                                           {"pos": [1.2, 2.2, 1.6], "kind": "lucioles", "rate": 1}), write=write)


if __name__ == "__main__":
    main()
