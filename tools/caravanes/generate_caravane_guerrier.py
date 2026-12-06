"""Caravane 2 -- GUERRIER (1.42.0, equipe C) : rouge et or, banniere rouge aux deux epees croisees, bois renforce
(bandes de fer sur les panneaux), lambrequins rouges sous les rives, rideaux rouges, boucliers sur le porche, malles et
rouleaux sur la galerie du toit, etal garni. Usage : python3 tools/caravanes/generate_caravane_guerrier.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
from caravane_base import HW, Z_FRONT, Z_REAR  # noqa: E402

TID = "guerrier"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim")


def renforts(m, cs):
    """Bandes de fer horizontales sur les panneaux lateraux (sous les fenetres et sous la corniche)."""
    for s, sd in ((1, "g"), (-1, "d")):
        xa, xb = (HW - 0.02, HW + 0.02) if s > 0 else (-HW - 0.02, -HW + 0.02)
        for k, (y0, y1) in enumerate(((1.40, 1.44), (2.47, 2.51))):
            m.box(cs, "renfort_%s%d" % (sd, k), xa, y0, Z_REAR + 0.2, xb, y1, Z_FRONT - 0.2, "iron")


def decor(m, cs, opts):
    D.galerie(m, cs)
    D.malle(m, cs, 0, -1.50, (1.14, 0.44, 0.64))
    D.rouleaux(m, cs, 1, -1.06, -0.30, (-0.27, 0.27), 0.17)
    D.rouleau_x(m, cs, 2, -0.68, -0.52, 0.52, 0.12, 3.71)
    D.malle(m, cs, 3, 0.40, (0.96, 0.38, 0.52), band="iron")
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)
    renforts(m, cs)
    for s, sd in ((1, "g"), (-1, "d")):
        m.plane_zy(cs, "bouclier_%s" % sd, 1.62, 1.0, 1.98, 1.46, s * 0.94, "cut_shield", flip=(s < 0))


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=(), write=write)


if __name__ == "__main__":
    main()
