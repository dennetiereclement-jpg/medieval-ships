"""Caravane 4 -- ARCANIQUE (1.42.0, equipe C) : toile en trois travees (violet runique / beige / violet), panneaux
violets et or, runes lumineuses incrustees (panneaux et galon de l'arc), medaillons de flanc a la roue runique,
lanternes du modele a armature doree et verre violet lumineux (halo violet en jeu), grande grappe de cristaux lumineux sur le
ballot avant de la galerie, fioles lumineuses sur l'etal ; grappes d'amethyste vanilla rapportees sur les pentes.
Usage : python3 tools/caravanes/generate_caravane_arcanique.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravane_mobilier as M  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import Z_ROOF0, Z_ROOF1  # noqa: E402

TID = "arcanique"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="glow_rune", runes=True, ropes=(1.12, -0.6),
            bays=((Z_ROOF0, -1.0, "canvas2", "canvas2_in"), (-1.0, 0.55, "canvas", "canvas_in"),
                  (0.55, Z_ROOF1, "canvas2", "canvas2_in")),
            straps=(1.70, 0.55, -1.0, -1.68), lantern=dict(model=True, light="violette", metal="gold"),
            door_lantern=False)


def decor(m, cs, opts):
    B.amenagement(m, M.arcanique, opts)  # amenagement du theme, dans le groupe interieur (1.45.0)
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    tops = D.pile(m, cs, sack="cloth")
    # grande grappe de cristaux sur le ballot avant (os cristal_0, enfant du bagage), petite a l'arriere (niveau de
    # detail : second cristal decale de 0.01, pas de fissure d'un pixel contre le rouleau sans sangle)
    b3, yt, z3, _ = tops["avant"]
    D.cristaux(m, b3, 0, (0.0, yt, z3), (
        (0.0, 0.0, 0.98, 0.26, 4.0, -3.0), (0.16 if cl.LOD else 0.15, 0.0, 0.6, 0.19, 0.0, -28.0),
        (-0.15, 0.0, 0.67, 0.19, 0.0, 26.0)))
    m.info["crystal_base"] = (0.0, yt, z3)
    m.info.setdefault("lights", []).append((0.0, yt + 0.45, z3))
    b0, yt0, z0, _ = tops["arriere"]
    D.cristaux(m, b0, 1, (0.0, yt0 - 0.02, z0), (
        (0.0, 0.0, 0.42, 0.13, 4.0, -3.0), (0.12, 0.0, 0.28, 0.1, 0.0, -28.0), (-0.12, 0.0, 0.3, 0.1, 0.0, 26.0)))
    y, z0, z1, zc, ylid = D.etal(m, cs, opts, bale_mat="cloth")
    # fioles lumineuses sur la tablette, devant le ballot
    D.fioles(m, cs, y, ((1.20, 0.215, "v", 0.13), (1.31, 0.205, "r", 0.09), (1.42, 0.22, "b", 0.11)))
    D.lambrequins(m, cs, opts)
    # pieces rapportees : vraies grappes d'amethyste couchees sur les pentes de la toile, bourgeons a l'avant
    for s in (1, -1):
        for z in (0.20, 0.90):
            D.sur_pente(m, cs, "minecraft:amethyst_cluster", None, s * 0.92, z, 0.36)
        D.sur_pente(m, cs, "minecraft:large_amethyst_bud", None, s * 0.95, 1.42, 0.30)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    m = make()
    cb = m.info["crystal_base"]
    parts = ({"pos": [0.0, round(cb[1] + 0.6, 3), cb[2]], "kind": "magie", "rate": 3},
             {"pos": [1.1, 1.6, 0.21], "kind": "magie", "rate": 1})
    anchors = {"crystals": [0.0, round(cb[1] + 0.35, 3), cb[2]]}
    return D.finish(m, "caravane_magique", particles=parts, anchors=anchors, write=write, lod=make)


if __name__ == "__main__":
    main()
