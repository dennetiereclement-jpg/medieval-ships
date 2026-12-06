"""Caravane 4 -- ARCANIQUE (1.42.0, equipe C) : toile en trois travees (violet runique / beige / violet), panneaux
violets et or, banniere violette a la roue runique, lanternes a lumiere violette, grappe de cristaux lumineux sur la
malle de tete de la galerie, fioles lumineuses sur l'etal. Usage : python3 tools/caravanes/generate_caravane_arcanique.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import Z_ROOF0, Z_ROOF1  # noqa: E402

TID = "arcanique"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim",
            bays=((Z_ROOF0, -1.0, "canvas2", "canvas2_in"), (-1.0, 0.55, "canvas", "canvas_in"),
                  (0.55, Z_ROOF1, "canvas2", "canvas2_in")),
            straps=(1.45, 0.55, -1.0, -1.60))

S3 = (0.96, 0.38, 0.52)
Z3 = 0.40


def crystal_base():
    lt, bt = cl.chest_tops(S3)
    return (0.0, D.GAL_SEAT + bt, Z3)


def decor(m, cs, opts):
    D.galerie(m, cs)
    D.malle(m, cs, 0, -1.50, (1.14, 0.44, 0.64), mat="chest_paint")
    D.rouleaux(m, cs, 1, -1.06, -0.30, (-0.27, 0.27), 0.17)
    D.rouleau_x(m, cs, 2, -0.68, -0.52, 0.52, 0.12, 3.71)
    b3, _ = D.malle(m, cs, 3, Z3, S3)
    # grappe de cristaux sur la malle de tete (os cristal_0, enfant du bagage)
    D.cristaux(m, b3, 0, crystal_base(), (
        (0.0, 0.0, 0.58, 0.16, 4.0, -3.0), (0.13, 0.0, 0.36, 0.12, 0.0, -28.0), (-0.13, 0.0, 0.4, 0.12, 0.0, 26.0),
        (0.0, 0.12, 0.3, 0.1, 26.0, 0.0), (0.0, -0.12, 0.26, 0.1, -28.0, 0.0)))
    y, z0, z1, zc, ylid = D.etal(m, cs, opts, chest_mat="chest_paint")
    # fioles lumineuses sur la tablette, devant le coffre
    D.fioles(m, cs, y, ((1.20, 0.215, "v", 0.13), (1.31, 0.205, "r", 0.09), (1.42, 0.22, "b", 0.11)))
    # petite grappe plantee dans la toile, devant la galerie
    D.cristaux(m, cs, 1, (0.0, B.roof_y(0.0), 1.0), (
        (0.0, 0.0, 0.3, 0.1, 4.0, -3.0), (0.09, 0.0, 0.2, 0.08, 0.0, -28.0), (-0.09, 0.0, 0.22, 0.08, 0.0, 26.0)))


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    cb = crystal_base()
    parts = ({"pos": [0.0, round(cb[1] + 0.5, 3), Z3], "kind": "magie", "rate": 3},
             {"pos": [1.1, 1.6, 0.21], "kind": "magie", "rate": 1})
    anchors = {"crystals": [0.0, round(cb[1] + 0.3, 3), Z3]}
    return D.finish(make(), "caravane_magique", particles=parts, anchors=anchors, write=write)


if __name__ == "__main__":
    main()
