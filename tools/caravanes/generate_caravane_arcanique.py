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
            straps=(1.70, 0.55, -1.0, -1.68))

S3 = (0.96, 0.38, 0.52)
Z3 = 0.30


def crystal_base():
    """Pied de la grande grappe (dessus du coffre de tete de la pile, cf. caravane_decor.pile)."""
    lt, bt = cl.chest_tops((0.70, 0.34, 0.46))
    return (0.0, D.GAL_SEAT + 0.44 - 0.06 + bt, 0.30)


def decor(m, cs, opts):
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    tops = D.pile(m, cs, chest="chest", chest_top="chest_paint", band="trim", sack="cloth")
    # grande grappe de cristaux sur le coffre de tete (os cristal_0, enfant du bagage), petite a l'arriere
    b3, yt, z3, _ = tops["avant"]
    D.cristaux(m, b3, 0, (0.0, yt, z3), (
        (0.0, 0.0, 0.82, 0.22, 4.0, -3.0), (0.14, 0.0, 0.5, 0.16, 0.0, -28.0), (-0.14, 0.0, 0.56, 0.16, 0.0, 26.0)))
    b0, yt0, z0, _ = tops["arriere"]
    D.cristaux(m, b0, 1, (0.0, yt0, z0), (
        (0.0, 0.0, 0.42, 0.13, 4.0, -3.0), (0.12, 0.0, 0.28, 0.1, 0.0, -28.0), (-0.12, 0.0, 0.3, 0.1, 0.0, 26.0)))
    y, z0, z1, zc, ylid = D.etal(m, cs, opts, chest_mat="chest_paint")
    # fioles lumineuses sur la tablette, devant le coffre
    D.fioles(m, cs, y, ((1.20, 0.215, "v", 0.13), (1.31, 0.205, "r", 0.09), (1.42, 0.22, "b", 0.11)))
    D.lambrequins(m, cs, opts)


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
