"""Ours mécanique (ours_mecanique, 1.50.0, équipe A1) : planche de référence, case 4.

Ours brun massif, plus grand que le cheval ; grosse tête carrée, museau fauve à truffe noire, oreilles rondes, yeux
sombres à reflet blanc (ils ne luisent pas sur la planche), sangle de cuir et boucle de laiton sur le crâne ; plaque
avant en trapèze à chaudière (trois fentes orange) et plaque basse à cartouche doré ; plaque arrière à grand engrenage
doré ; planches et rouleaux empilés sur le dos, selle au milieu ; pattes épaisses et courtes, griffes.

Proportions relevées sur la case 4 (pattes = 16 px modèle) : corps 1,2 fois les pattes, dessus des plaques à 2,25 fois
les pattes, pile de bagages jusqu'à 2,7 fois, tête aussi haute que le corps, museau saillant.
"""
import numpy as np

import montlib
from pieces import SIDES, arc_plates, bedroll, quad_leg, saddle

ID = "ours_mecanique"

BELLY, BACK = 15.6, 34.0   # avant abaissement (DY)
HW = 10.0
Z0, Z1 = -19.0, 19.0
LEG_Z = 14.6
LEG_Y = 13.0
LEG_X = 6.0
KNEE = 6.4
DY = -3.6   # le corps est dessiné 3,6 px plus haut puis abaissé


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 24.0, 0))
    # ------------------------------------------------------------------ corps
    # corps en ellipse : arêtes longues abattues en octogone, bouts arrondis par des tranches plus petites ; dos plus sombre
    m.rbox(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", c=2.8, axis="z", pal="ours", bias=-0.24, cell=2, dens=0.6,
           face_opts={"up": {"pal": "ours_dos"}})
    m.rbox(body, "corps_croupe", (-HW + 2.2, BELLY + 2.6, Z1 - 0.4), (HW - 2.2, BACK - 1.6, Z1 + 1.6), "fur", c=2.0, axis="z",
           diag=False, pal="ours", bias=-0.24, cell=3, face_opts={"up": {"pal": "ours_dos"}})
    m.rbox(body, "corps_epaules", (-HW + 1.0, BACK - 0.4, -17.0), (HW - 1.0, BACK + 1.0, -6.0), "fur", c=1.4, axis="z", diag=False,
           pal="ours_dos", bias=-0.2, cell=3)
    m.box(body, "corps_ventre", (-HW + 1.0, BELLY - 0.8, -12.0), (HW - 1.0, BELLY + 0.2, 12.0), "fur", pal="ours", bias=0.2)
    # bosse de garrot : épaules hautes devant le chemin des jambes du cavalier
    m.rbox(body, "corps_garrot", (-HW + 1.0, BACK - 0.4, -19.0), (HW - 1.0, BACK + 2.8, -13.6), "fur", c=1.8, axis="z", diag=False,
           pal="ours_dos", bias=-0.2, cell=3)
    m.rbox(body, "corps_garrot_haut", (-HW + 3.0, BACK + 2.8, -18.4), (HW - 3.0, BACK + 3.8, -14.6), "fur", c=0.8, axis="z", diag=False,
           pal="ours_dos", bias=-0.2, cell=3)
    # volumes ronds : poitrail bombé, épaules qui débordent du tapis
    m.rbox(body, "corps_poitrail", (-HW + 1.2, BELLY + 2.4, Z0 - 1.4), (HW - 1.2, BACK - 1.6, Z0 + 0.2), "fur", c=2.2, axis="z",
           diag=False, pal="ours", bias=-0.2, cell=3)
    for s, k in SIDES:
        m.rbox(body, "corps_epaule_" + k, (min(s * (HW - 2.2), s * (HW + 0.8)), BACK + 1.6, -12.4), (max(s * (HW - 2.2), s * (HW + 0.8)), BACK + 3.4, -6.6),
               "fur", c=0.8, axis="z", diag=False, pal="ours_dos", bias=-0.2, cell=3)
        m.box(body, "corps_epaule_haut_" + k, (min(s * (HW - 1.6), s * HW), BACK + 3.4, -11.6), (max(s * (HW - 1.6), s * HW), BACK + 4.2, -7.4),
              "fur", pal="ours", bias=-0.3, cell=3)
    # ------------------------------------------------------------------ armure de flanc
    for s, k in SIDES:
        xin = s * HW
        # plaque avant en trapèze (coins hauts coupés), chaudière à trois fentes
        arc_plates(m, body, "plaque_av_" + k, s, ((9.6, 36.2), (11.4, 33.8), (11.4, 22.6)), Z0 - 0.6, -1.4, 1.4, "acier_riv",
                   wrap=(40, 0), end_len=2.6, border=("bronze", 1), rust=0.45, tone=2, rivet_step=5)
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * 1.4, 28.8, -10.2), s, w=7.6, h=9.6, depth=1.6,
                 bars=2, frame="bronze")
        # plaque basse à cartouche doré, devant l'épaule
        arc_plates(m, body, "plaque_basse_" + k, s, ((11.3, 22.8), (11.3, 18.6), (10.2, 16.4)), Z0 - 0.4, -5.0, 1.3, "acier_riv",
                   wrap=(40, 0), end_len=2.4, rust=0.45, tone=2, border=("acier_sombre", 1), rivet_step=4)
        m.box(body, "cartouche_" + k, (min(xin + s * 1.3, xin + s * 1.7), 18.4, -14.6), (max(xin + s * 1.3, xin + s * 1.7), 20.8, -9.0),
              "laiton")
        m.box(body, "cartouche_c_" + k, (min(xin + s * 1.7, xin + s * 1.9), 19.1, -13.4), (max(xin + s * 1.7, xin + s * 1.9), 20.1, -10.2),
              "bronze")
        # plaque arrière, grand engrenage doré
        arc_plates(m, body, "plaque_ar_" + k, s, ((9.6, 35.0), (11.4, 32.6), (11.4, 21.4), (10.2, 19.4)), 3.0, Z1 + 0.6, 1.4,
                   "acier_riv", wrap=(0, 40), end_len=2.6, border=("bronze", 1), rust=0.45, tone=2, rivet_step=5)
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.4, 26.8, 11.4), "x", s, r=5.6, teeth=8, depth=1.2)
        # entre les plaques : cuir, deux sangles à boucles
        m.box(body, "flanc_cuir_" + k, (min(xin, xin + s * 0.9), 20.0, -1.6), (max(xin, xin + s * 0.9), BACK + 0.4, 3.2), "cuir")
        for zz in (-0.8, 1.6):
            m.box(body, "sangle_" + k, (min(xin + s * 0.9, xin + s * 1.2), BELLY - 0.4, zz), (max(xin + s * 0.9, xin + s * 1.2), BACK + 1.0, zz + 0.9),
                  "cuir", stitch=False)
            m.cbox(body, "boucle_" + k, (xin + s * 1.35, 24.0, zz + 0.45), (0.3, 1.8, 1.6), "laiton")
    m.box(body, "sangle_ventre", (-HW + 0.6, BELLY - 1.0, -0.8), (HW - 0.6, BELLY - 0.4, 2.5), "cuir", stitch=False)
    # ------------------------------------------------------------------ dos : tapis, selle, planches et rouleaux empilés
    m.rbox(body, "tapis", (-HW - 0.4, BACK + 0.6, -17.4), (HW + 0.4, BACK + 1.8, 17.4), "cuir", c=1.6, axis="y", diag=False)
    sb, seat_y, seat_z = saddle(m, body, BACK + 1.8, -5.6, 5.4, 12.0, pommel_h=3.8, cantle_h=3.4)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW + 0.4), s * (HW + 1.2)), BACK - 4.4, -4.6), (max(s * (HW + 0.4), s * (HW + 1.2)), BACK + 1.9, 4.4),
               "cuir_rouge", c=1.3, axis="x", diag=False)
    # pile avant : deux planches, un rouleau
    m.box(sb, "planche", (-10.4, BACK + 3.8, -18.2), (10.4, BACK + 5.6, -12.8), "bois", pal="bois_clair", dir="h")
    m.box(sb, "planche", (-9.4, BACK + 5.6, -17.6), (9.4, BACK + 7.4, -13.4), "bois", dir="h")
    for x in (-6.0, 6.0):
        m.box(sb, "planche_sangle", (x - 0.7, BACK + 3.6, -17.8), (x + 0.7, BACK + 7.5, -13.2), "cuir", stitch=False)
    bedroll(m, sb, (0, BACK + 9.3, -15.6), 15.0, 2.0, mat="cuir", straps="laiton")
    # pile arrière : rouleaux, bidon d'acier
    bedroll(m, sb, (0, BACK + 6.1, 10.0), 17.0, 2.6, mat="cuir", straps="laiton")
    m.box(sb, "planche", (-10.4, BACK + 1.8, 6.4), (10.4, BACK + 3.6, 17.4), "bois", pal="bois_clair", dir="h")
    bedroll(m, sb, (0, BACK + 5.6, 14.6), 14.0, 2.0, mat="bois", pal="bois_clair", straps="laiton")
    m.box(sb, "bidon", (5.6, BACK + 3.6, 14.0), (9.4, BACK + 7.6, 17.2), "acier", rust=0.3)
    m.box(sb, "bidon_bouchon", (6.9, BACK + 7.6, 15.0), (8.1, BACK + 8.4, 16.2), "laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 24.0, Z0 - 2.0))
    # ------------------------------------------------------------------ cou court
    neck = m.bone("neck", body, (0, 24.0, -18.6))
    m.box(neck, "cou", (-7.6, 19.8, -25.0), (7.6, 32.0, -17.0), "fur", pal="ours", bias=-0.24, cell=3)
    m.box(neck, "cou_bosse", (-6.2, 31.8, -23.0), (6.2, 35.8, -19.2), "fur", pal="ours", bias=-0.28, cell=3)
    # ------------------------------------------------------------------ tête carrée, museau fauve, truffe noire
    head = m.bone("head", neck, (0, 25.0, -23.4))
    m.rbox(head, "crane", (-8.4, 18.2, -36.0), (8.4, 33.0, -23.4), "fur", c=2.8, axis="z", pal="ours", bias=-0.24, cell=3,
           face_opts={"up": {"pal": "ours_dos"}})
    m.box(head, "front", (-7.6, 32.6, -34.6), (7.6, 33.8, -24.4), "fur", pal="ours", bias=-0.3, cell=3)
    for s, k in SIDES:
        m.rbox(head, "bajoue_" + k, (min(s * 7.8, s * 10.0), 18.6, -33.4), (max(s * 7.8, s * 10.0), 27.4, -24.4), "fur", c=1.2,
               axis="z", diag=False, pal="ours", bias=0.1)
    m.rbox(head, "museau", (-4.8, 17.0, -43.0), (4.8, 25.4, -35.6), "fur", c=1.2, axis="z", pal="ours_museau", cell=2)
    m.box(head, "truffe", (-3.2, 22.8, -43.4), (3.2, 25.8, -40.4), "noir")
    m.box(head, "truffe_dessus", (-2.6, 25.4, -42.8), (2.6, 26.0, -40.0), "noir")
    m.box(head, "bouche", (-4.85, 19.6, -43.05), (4.85, 20.0, -37.0), "noir")
    m.rbox(head, "machoire", (-4.4, 15.6, -41.4), (4.4, 19.7, -30.0), "fur", c=1.0, axis="z", diag=False, pal="ours_museau", bias=0.25)
    # yeux sombres à reflet blanc (ne luisent pas), sourcils
    for s, k in SIDES:
        m.box(head, "oeil_" + k, (min(s * 4.6, s * 7.4), 26.4, -36.25), (max(s * 4.6, s * 7.4), 28.6, -35.9), "oeil_sombre")
        m.box(head, "oeil_reflet_" + k, (min(s * 5.2, s * 6.0), 27.6, -36.4), (max(s * 5.2, s * 6.0), 28.4, -36.2), "ivoire")
        m.box(head, "sourcil_" + k, (min(s * 4.0, s * 8.0), 28.6, -36.6), (max(s * 4.0, s * 8.0), 29.8, -34.6), "fur",
              pal="ours", bias=0.25)
    # sangle de cuir sur le crâne, boucle de laiton
    m.box(head, "sangle_tete", (-8.7, 32.4, -30.2), (8.7, 34.2, -27.8), "cuir", stitch=False)
    m.box(head, "boucle_tete", (-2.2, 34.0, -30.6), (2.2, 34.8, -27.4), "laiton")
    m.box(head, "boucle_tete_c", (-1.0, 34.6, -29.6), (1.0, 35.0, -28.4), "fer")
    for s, k in SIDES:
        m.box(head, "sangle_joue_" + k, (min(s * 8.4, s * 8.8), 21.0, -30.2), (max(s * 8.4, s * 8.8), 32.6, -27.8), "cuir",
              stitch=False)
        m.cbox(head, "sangle_rivet_" + k, (s * 8.95, 25.0, -29.0), (0.3, 1.0, 1.0), "laiton")
        # oreilles rondes, intérieur sombre
        o = (s * 6.4, 33.0, -25.6)
        ear = m.bone("ear_" + k, head, o)
        m.octo(ear, "oreille_" + k, (s * 6.4, 34.4, -25.6), "z", 1.9, 2.0, "fur", pal="ours_dos", bias=-0.2, cell=3)
        m.octo(ear, "oreille_creux_" + k, (s * 6.4, 34.3, -26.7), "z", 1.1, 0.3, "fur", pal="noir")
    m.translate_bone(head, (0, 0, -1.2))
    m.scale_bone(head, 1.2)
    # ------------------------------------------------------------------ petite queue
    t1 = m.bone("tail", body, (0, 31.0, Z1))
    m.box(t1, "queue", (-2.4, 28.0, Z1 - 0.4), (2.4, 32.4, Z1 + 2.8), "fur", pal="ours", rot=(18, 0, 0),
          origin=(0, 31.0, Z1))
    # ------------------------------------------------------------------ tout le haut descend de DY (pattes plus courtes)
    for e in m.elements:
        e.frm[1] += DY
        e.to[1] += DY
        e.origin[1] += DY
    for bn in m.bones.values():
        if bn.parent is not None:
            bn.pivot[1] += DY
    # ------------------------------------------------------------------ pattes épaisses, griffes
    mats = ("fur", "fur", "fur", "fur")
    for s, k in SIDES:
        for nm, z in (("leg_f" + k, -LEG_Z), ("leg_b" + k, LEG_Z)):
            b, lo = quad_leg(m, body, nm, (s * LEG_X, LEG_Y, z), (9.8, 10.2), (9.0, 9.4), (10.6, 10.8, 3.4), KNEE, mats,
                             claws=4, claw_mat="ivoire", slant=(0, 4) if z < 0 else (8, -8))
            for e in m.elements:
                if e.bone in (b, lo) and e.mat == "fur" and "pal" not in e.opts:
                    e.opts.update(pal="ours", bias=-0.08, cell=3)
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.0, 2.6],
    "echelle": 1.0,
    "allure": "lourd",
    "vitesse": {"pas": 2.8, "course": 6.5, "acceleration": 2.2, "virage": 4.5, "recul": 1.4},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 8.0, "hauteur": 3.2},
    "sons": {"pas": "minecraft:entity.polar_bear.step", "cri": "minecraft:entity.polar_bear.ambient",
             "souffle": "minecraft:entity.polar_bear.warning", "meca": "medievalships:vehicle.metal.pressure_groan"},
}
