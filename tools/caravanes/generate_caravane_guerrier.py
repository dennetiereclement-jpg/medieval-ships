"""Caravane 2 -- GUERRIER (1.42.0, equipe C) : rouge et or, banniere rouge aux deux epees croisees, bois renforce
(caissons encadres, ferrures de fer), lambrequins rouges sous les rives, rideaux rouges, boucliers sur le porche, malles et
rouleaux sur la galerie du toit, etal garni. Usage : python3 tools/caravanes/generate_caravane_guerrier.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402

TID = "guerrier"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim")


def decor(m, cs, opts):
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    D.pile(m, cs, chest_top="chest", band="iron")
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)
    for s, sd in ((1, "g"), (-1, "d")):
        m.plane_zy(cs, "bouclier_%s" % sd, 1.62, 1.0, 1.98, 1.46, s * 0.94, "cut_shield", flip=(s < 0))


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=(), write=write)


if __name__ == "__main__":
    main()
