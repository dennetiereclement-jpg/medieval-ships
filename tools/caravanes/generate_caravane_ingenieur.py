"""Caravane 5 -- INGENIEUR (1.42.0, equipe C) : toit de tole rivetee (bandes de fer, larmiers), bois sombre et
laiton, banniere rouille a l'engrenage, cheminee de cuivre fumante a l'arriere du toit (os cheminee, pivot au
sommet) et event secondaire, chaudiere de cuivre, caisse et coffre sur la galerie, engrenage sur le flanc
(engrenage_x_0) et piston a vapeur (piston_0) pres du porche, lambrequins courts au-dessus du porche, coffre
sur l'etal. Usage : python3 tools/caravanes/generate_caravane_ingenieur.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import Z_ROOF0, Z_ROOF1, roof_y  # noqa: E402

TID = "ingenieur"
OPTS = dict(panel="paint_v", strap="iron", arch="dbeam_h", arch_face="trim", metal=True,
            bays=((Z_ROOF0, Z_ROOF1, "metal", "metal_in"),),
            valance_x=1.14, valance_z=(1.45, 2.14))

CHIMNEY = (-0.32, 4.01, -1.55)      # sommet de la cheminee (pivot de l'os cheminee)
GEAR = (1.14, 2.22, -0.21)
PISTON = (1.11, 1.70, 1.18)         # haut du cylindre (pivot de l'os piston_0)


def chimney(m, cs):
    """Cheminee de cuivre sur embase de fer, chapeau ; event secondaire plus petit (fixe)."""
    x, ytop, z = CHIMNEY
    b = m.bone("cheminee", cs, pivot=CHIMNEY)
    m.box(b, "cheminee_embase", x - 0.14, roof_y(abs(x) + 0.14) - 0.03, z - 0.14, x + 0.14, 3.42, z + 0.14, "iron")
    D.octo_tube(m, b, "cheminee_fut", (x, 3.37, z), (x, 3.98, z), 0.08, mat="copper", ends="soot")
    m.box(b, "cheminee_bague", x - 0.105, 3.62, z - 0.105, x + 0.105, 3.68, z + 0.105, "brass")
    m.box(b, "cheminee_chapeau", x - 0.12, 3.92, z - 0.12, x + 0.12, ytop, z + 0.12, {"all": "iron", "+y": "soot"})
    # event secondaire
    xe, ze = 0.32, -1.80
    m.box(cs, "event_embase", xe - 0.1, roof_y(xe + 0.1) - 0.03, ze - 0.1, xe + 0.1, 3.40, ze + 0.1, "iron")
    D.octo_tube(m, cs, "event_fut", (xe, 3.34, ze), (xe, 3.70, ze), 0.055, mat="copper", ends="soot")
    m.box(cs, "event_chapeau", xe - 0.085, 3.64, ze - 0.085, xe + 0.085, 3.73, ze + 0.085, {"all": "iron", "+y": "soot"})


def mechanism(m, cs):
    """Engrenage de laiton sur le flanc +x (axe dans la paroi) et piston a vapeur vertical pres du porche."""
    gx, gy, gz = GEAR
    m.box(cs, "engrenage_axe", 0.98, gy - 0.02, gz - 0.02, 1.14, gy + 0.02, gz + 0.02, "iron")
    D.engrenage(m, cs, "engrenage_x_0", GEAR, "x", 0.16, 0.12, teeth=8)
    px, py, pz = PISTON
    D.octo_tube(m, cs, "piston_cylindre", (px, 1.30, pz), (px, py, pz), 0.065, mat="copper", ends="copper")
    m.box(cs, "piston_culot", px - 0.08, 1.26, pz - 0.08, px + 0.08, 1.355, pz + 0.08, "brass")
    m.box(cs, "piston_chapeau", px - 0.08, 1.645, pz - 0.08, px + 0.08, 1.725, pz + 0.08, "brass")
    m.box(cs, "piston_support", 0.98, 1.40, pz - 0.03, px - 0.04, 1.46, pz + 0.03, "iron")
    b = m.bone("piston_0", cs, pivot=PISTON)
    m.box(b, "piston_tige", px - 0.035, 1.62, pz - 0.035, px + 0.035, 2.30, pz + 0.035, "steel")
    m.box(b, "piston_tete", px - 0.06, 2.30, pz - 0.06, px + 0.06, 2.38, pz + 0.06, "brass")
    m.box(b, "piston_bielle", 0.98, 2.32, pz - 0.02, px - 0.02, 2.36, pz + 0.02, "iron")


def decor(m, cs, opts):
    D.galerie(m, cs, z0=-1.05, z1=0.95)
    # chaudiere de cuivre couchee, caisse a outils, coffre
    D.rouleaux(m, cs, 0, -0.92, -0.08, (-0.24,), 0.19, mat="copper", strap="iron")
    D.malle(m, cs, 1, -0.5, (0.46, 0.34, 0.72), x=0.34, band="iron")
    D.malle(m, cs, 2, 0.5, (0.94, 0.38, 0.52), band="iron")
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)
    chimney(m, cs)
    mechanism(m, cs)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    x, y, z = CHIMNEY
    parts = ({"pos": [x, round(y + 0.08, 3), z], "kind": "fumee", "rate": 3},
             {"pos": [PISTON[0], 2.42, PISTON[2]], "kind": "vapeur", "rate": 1})
    anchors = {"chimney": [x, round(y, 3), z], "engine": [GEAR[0], GEAR[1], GEAR[2]]}
    return D.finish(make(), "caravane_vapeur", particles=parts, anchors=anchors, write=write)


if __name__ == "__main__":
    main()
