"""Caravane 5 -- INGENIEUR (1.42.0, equipe C) : toit de tole rivetee (bandes de fer, larmiers), bois sombre et
laiton, medaillons de flanc a l'engrenage, grande cheminee de cuivre a bagues de laiton et chapeau (os cheminee, pivot
au sommet) et event secondaire, chaudiere de cuivre, caisses et ballots sur la galerie, deux engrenages sur le flanc
(engrenage_x_0 / _1), manometre, conduites de cuivre et de laiton, piston a vapeur (piston_0) pres du porche,
lambrequins courts au-dessus du porche, ballot sur l'etal ; lanternes de cuivre vanilla rapportees (repli : lanterne),
caisse, tonnelet et paratonnerre rapportes. Usage : python3 tools/caravanes/generate_caravane_ingenieur.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravane_mobilier as M  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import Z_ROOF0, Z_ROOF1, roof_y  # noqa: E402

TID = "ingenieur"
OPTS = dict(panel="paint_v", strap="iron", arch="dbeam_h", arch_face="trim", metal=True,
            bays=((Z_ROOF0, Z_ROOF1, "metal", "metal_in"),),
            valance_x=1.14, valance_z=(1.45, 2.14),
            lantern=dict(item="minecraft:copper_lantern", fallback="minecraft:lantern", light="cuivre"))

RY = roof_y(0.32)                   # toile au pied de la cheminee
CHIMNEY = (-0.32, round(RY + 0.86, 4), -1.55)   # sommet de la cheminee (pivot de l'os cheminee)
EVENT = (0.22, -2.0)                     # event secondaire (x, z)
Z2, Z_BAR = 0.62, 1.14                    # caisse + ballot ; tonneaux de tete
GEAR = (1.14, 2.22, -0.21)
PISTON = (1.13, 1.70, 1.18)         # haut du cylindre (pivot de l'os piston_0)


def chimney(m, cs):
    """Cheminee de cuivre sur embase de fer, chapeau ; event secondaire plus petit (fixe)."""
    x, ytop, z = CHIMNEY
    b = m.bone("cheminee", cs, pivot=CHIMNEY)
    m.box(b, "cheminee_embase", x - 0.22, roof_y(abs(x) + 0.22) - 0.03, z - 0.22, x + 0.22, RY + 0.11, z + 0.22, "iron")
    D.octo_tube(m, b, "cheminee_fut", (x, RY + 0.02, z), (x, ytop - 0.05, z), 0.15, mat="copper", ends="soot")
    for k, yb in enumerate((RY + 0.32, RY + 0.60)):
        m.box(b, "cheminee_bague%d" % k, x - 0.215, yb, z - 0.215, x + 0.215, yb + 0.07, z + 0.215, "brass")
    m.box(b, "cheminee_collet", x - 0.21, ytop - 0.20, z - 0.21, x + 0.21, ytop - 0.12, z + 0.21, "brass")
    m.box(b, "cheminee_chapeau", x - 0.25, ytop - 0.12, z - 0.25, x + 0.25, ytop, z + 0.25,
          {"all": "iron", "+y": "soot"})
    m.box(b, "cheminee_pointe", x - 0.10, ytop - 0.02, z - 0.10, x + 0.10, ytop + 0.05, z + 0.10, "brass")
    # event secondaire
    xe, ze = EVENT
    ye = roof_y(xe)
    m.box(cs, "event_embase", xe - 0.1, roof_y(xe + 0.1) - 0.03, ze - 0.1, xe + 0.1, ye + 0.08, ze + 0.1, "iron")
    D.octo_tube(m, cs, "event_fut", (xe, ye + 0.01, ze), (xe, ye + 0.50, ze), 0.07, mat="copper", ends="soot",
                lod_full=True)          # (niveau de detail : octogone entier, pas de jour sous le chapeau)
    cw = 0.105 if cl.LOD else 0.095      # (niveau de detail : chapeau un peu plus large, pas de fissure d'un pixel)
    m.box(cs, "event_chapeau", xe - cw, ye + 0.44, ze - cw, xe + cw, ye + 0.53, ze + cw,
          {"all": "iron", "+y": "soot"})


def mechanism(m, cs):
    """Engrenage de laiton sur le flanc +x (axe dans la paroi) et piston a vapeur vertical pres du porche."""
    gx, gy, gz = GEAR
    m.box(cs, "engrenage_axe", 0.96, gy - 0.02, gz - 0.02, 1.14, gy + 0.02, gz + 0.02, "iron")
    D.engrenage(m, cs, "engrenage_x_0", GEAR, "x", 0.16, 0.12, teeth=8)
    px, py, pz = PISTON
    D.octo_tube(m, cs, "piston_cylindre", (px, 1.30, pz), (px, py, pz), 0.075, mat="copper", ends="copper")
    m.box(cs, "piston_culot", px - 0.09, 1.26, pz - 0.09, px + 0.09, 1.355, pz + 0.09, "brass")
    m.box(cs, "piston_chapeau", px - 0.09, 1.645, pz - 0.09, px + 0.09, 1.725, pz + 0.09, "brass")
    m.box(cs, "piston_support", 0.96, 1.40, pz - 0.03, px - 0.04, 1.46, pz + 0.03, "iron")
    b = m.bone("piston_0", cs, pivot=PISTON)
    m.box(b, "piston_tige", px - 0.05, 1.62, pz - 0.05, px + 0.05, 2.30, pz + 0.05, "steel")
    m.box(b, "piston_tete", px - 0.075, 2.30, pz - 0.075, px + 0.075, 2.38, pz + 0.075, "brass")
    m.box(b, "piston_bielle", 0.96, 2.32, pz - 0.02, px - 0.02, 2.36, pz + 0.02, "iron")
    # conduite de vapeur en cuivre le long du flanc, sous la corniche, sur deux colliers
    D.octo_tube(m, cs, "tuyau_vapeur", (1.14, 2.30, 0.0), (1.14, 2.30, 1.05), 0.04, mat="copper", ends="brass")
    for k, z in enumerate((0.08, 0.98)):
        m.box(cs, "collier_tuyau_%d" % k, 0.96, 2.284, z - 0.02, 1.13, 2.316, z + 0.02, "iron")
    # second engrenage, plus petit, monte en avant du premier sur le poteau (plan exterieur : pas de faces communes)
    g1 = (1.32, 2.02, 0.02)
    m.box(cs, "engrenage_axe1", 0.96, g1[1] - 0.02, g1[2] - 0.02, g1[0], g1[1] + 0.02, g1[2] + 0.02, "iron")
    D.engrenage(m, cs, "engrenage_x_1", g1, "x", 0.13, 0.12, teeth=6, phase=7.5)
    # manometre sur le poteau, entre la fenetre et le piston
    m.box(cs, "manometre_lunette", 0.96, 1.85, 0.93, 1.09, 2.07, 1.13, "brass")
    m.box(cs, "manometre_cadran", 1.07, 1.87, 0.95, 1.11, 2.05, 1.11, {"all": "brass", "+x": "gauge"})
    # conduite de laiton basse sur deux colliers, entre deux poteaux
    D.octo_tube(m, cs, "tuyau_laiton", (1.10, 1.45, -1.30), (1.10, 1.45, -0.62), 0.035, mat="brass", ends="copper")
    for k, z in enumerate((-1.2, -0.72)):
        m.box(cs, "collier_laiton_%d" % k, 0.96, 1.395, z - 0.02, 1.09, 1.505, z + 0.02, "iron")


def decor(m, cs, opts):
    B.amenagement(m, M.ingenieur, opts)  # amenagement du theme, dans le groupe interieur (1.45.0)
    D.galerie(m, cs, z0=-1.05, z1=1.62, floor_margin=0.03)
    # chaudiere de cuivre couchee ; caisses a outils sous des ballots de toile arrimes ; tonneaux en tete
    D.rouleaux(m, cs, 0, -0.92, 0.05, (-0.30,), 0.20, mat="copper", strap="iron")
    b1 = D.bag(m, cs, 1, (0.425, D.GAL_SEAT, -0.48))
    cl.chest(m, b1, "caisse_1", (0.425, D.GAL_SEAT, -0.48), (0.49, 0.30, 0.80), mat="planks", band="dbeam_v",
             lid=False, lock=False)
    cl.bale(m, b1, "ballot_1", (0.425, D.GAL_SEAT + 0.30, -0.48), (0.40, 0.22, 0.56), mat="canvas")
    b2 = D.bag(m, cs, 2, (0.0, D.GAL_SEAT, Z2))
    cl.chest(m, b2, "caisse_2", (0.0, D.GAL_SEAT, Z2), (1.20, 0.30, 0.52), mat="planks", band="iron",
             lid=False, lock=False)
    cl.bale(m, b2, "ballot_2", (0.0, D.GAL_SEAT + 0.30, Z2), (0.86, 0.22, 0.38), mat="canvas")
    b3 = D.bag(m, cs, 3, (0.0, D.GAL_SEAT, Z_BAR))
    for e, x in enumerate((-0.38, 0.38)):
        D.tonneau(m, b3, "tonneau_%d" % e, x, Z_BAR, 0.18, 0.50, mat="dplanks")
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)
    # pieces rapportees : caisse de pommes de terre et tonnelet sur le porche, paratonnerre de cuivre sur la lisse
    # avant gauche de la galerie
    D.plancher_porche(m, cs, 1, "farmersdelight:potato_crate", "minecraft:barrel", 0.30)
    D.plancher_porche(m, cs, -1, "minecraft:barrel", None, 0.30)
    cl.attach(m, "caisse", "minecraft:lightning_rod", (-D.GAL_HW, D.GAL_Y + 0.06 - 0.005, 1.50), 0.42)
    chimney(m, cs)
    mechanism(m, cs)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    x, y, z = CHIMNEY
    parts = ({"pos": [x, round(y + 0.08, 3), z], "kind": "fumee", "rate": 3},
             {"pos": [PISTON[0], 2.42, PISTON[2]], "kind": "vapeur", "rate": 1})
    anchors = {"chimney": [x, round(y, 3), z], "engine": [GEAR[0], GEAR[1], GEAR[2]]}
    return D.finish(make(), "caravane_vapeur", particles=parts, anchors=anchors, write=write, lod=make)


if __name__ == "__main__":
    main()
