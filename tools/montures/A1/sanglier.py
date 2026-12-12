"""Sanglier mécanique (sanglier_mecanique, 1.50.0, équipe A1) : planche de référence, case 2.

Corps massif et bas, cuir gris-brun ; grosse tête en coin coiffée d'un casque d'acier à lucarne orange, yeux orange
sous le bord du casque, groin fauve à trois narines, grandes défenses d'ivoire en L, oreilles fauves ; collier à clous
dorés ; flanc avant à chaudière (trois fentes orange), flanc arrière à engrenage doré ; selle sur tapis empilés,
rouleaux, sangles à boucles ; pattes épaisses et courtes, sabots fendus.

Proportions relevées sur la case 2 (hauteur des plaques P = 13,6 px) : pattes 0,9 P, selle 0,65 P au-dessus des
plaques, tête 1,5 P de haut, groin presque au sol.
"""
import numpy as np

import montlib
from pieces import SIDES, band, bedroll, eye, quad_leg, saddle

ID = "sanglier_mecanique"

BELLY, BACK = 13.4, 25.0
HW = 9.0
Z0, Z1 = -14.0, 14.5
PB, PT = 12.2, 25.8
LEG_Z = 11.6
LEG_Y = 14.0
LEG_X = 5.3
KNEE = 6.6


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 19.0, 0))
    # ------------------------------------------------------------------ corps, bosse des épaules, soies
    m.box(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", pal="sanglier")
    m.box(body, "corps_bosse", (-HW + 1.0, BACK - 0.4, -11.0), (HW - 1.0, BACK + 2.4, -3.6), "fur", pal="sanglier")
    m.box(body, "corps_garrot", (-HW + 0.6, BACK - 0.4, -14.6), (HW - 0.6, BACK + 3.4, -11.6), "fur", pal="sanglier")
    m.box(body, "corps_garrot_haut", (-HW + 2.0, BACK + 3.4, -14.4), (HW - 2.0, BACK + 4.8, -12.2), "fur", pal="sanglier")
    m.box(body, "corps_bosse_arete", (-1.9, BACK + 2.4, -11.6), (1.9, BACK + 4.4, -7.4), "fur", pal="sanglier")
    m.box(body, "corps_croupe", (-HW + 0.6, BACK - 0.4, 9.0), (HW - 0.6, BACK + 1.6, Z1), "fur", pal="sanglier")
    for i in range(6):
        z = -10.6 + i * 1.3
        h = 1.4 + 0.5 * (1 - abs(i - 2) / 3)
        y0 = BACK + 4.2 if z + 1.0 <= -7.4 else BACK + 2.2
        m.box(body, "soies", (-1.1, y0, z), (1.1, y0 + h, z + 1.0), "fur", pal="noir", rot=(-14, 0, 0))
    # ------------------------------------------------------------------ armure de flanc
    for s, k in SIDES:
        xin = s * HW
        m.plate(body, "plaque_av_" + k, s, xin, 1.3, Z0 - 0.6, -0.8, PB, PT, mat="acier_riv",
                chamfer={"av_h": 3.6}, trim=["b", "ch"], trim_w=0.7, border=("bronze", 1), rivet_step=5, rust=0.25)
        m.plate(body, "plaque_ar_" + k, s, xin, 1.3, 4.2, Z1 + 0.6, PB + 1.0, PT - 0.6, mat="acier_riv",
                chamfer={"ar_h": 2.8}, trim=["b"], trim_w=0.7, border=("bronze", 1), rivet_step=5, rust=0.25)
        # entre les plaques : cuir et deux sangles bouclées
        m.box(body, "flanc_cuir_" + k, (min(xin, xin + s * 0.9), PB + 1.0, -1.0), (max(xin, xin + s * 0.9), PT, 4.4), "cuir")
        for zz in (0.2, 3.0):
            m.box(body, "sangle_" + k, (min(xin + s * 0.9, xin + s * 1.2), PB + 0.4, zz), (max(xin + s * 0.9, xin + s * 1.2), PT + 0.4, zz + 1.1),
                  "cuir", stitch=False)
            m.cbox(body, "sangle_boucle_" + k, (xin + s * 1.3, PB + 4.6, zz + 0.55), (0.3, 1.5, 1.6), "laiton")
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * 1.3, 19.4, -7.6), s, w=6.8, h=8.8, depth=1.5,
                 bars=2, frame="bronze")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.3, 19.2, 9.6), "x", s, r=4.4, teeth=8, depth=1.0)
        # petit évent de chaudière (vapeur)
        m.octo(body, "event_" + k, (s * (HW - 0.4), PT + 1.4, -9.0), "y", 0.9, 2.6, "bronze")
        m.marker(body, "smoke_%d" % (0 if s < 0 else 1), (s * (HW - 0.4), PT + 2.8, -9.0))
    # arrière : plaque de croupe
    for s, k in SIDES:
        m.box(body, "croupe_plaque_" + k, (min(s * 1.5, s * (HW - 0.4)), BELLY + 3.0, Z1 - 0.1), (max(s * 1.5, s * (HW - 0.4)), BACK + 0.4, Z1 + 0.9),
              "acier_riv", rust=0.25, border=("bronze", 1))
    # ------------------------------------------------------------------ selle sur tapis empilés, rouleaux
    m.box(body, "tapis_1", (-HW + 0.2, BACK + 0.4, -6.0), (HW - 0.2, BACK + 1.8, 10.0), "cuir")
    m.box(body, "tapis_2", (-HW + 1.2, BACK + 1.8, -5.2), (HW - 1.2, BACK + 3.0, 9.0), "cuir_rouge")
    sb, seat_y, seat_z = saddle(m, body, BACK + 3.0, -4.6, 6.2, 11.0, pommel_h=4.4, cantle_h=3.6)
    bedroll(m, sb, (0, BACK + 5.6, 8.6), 13.0, 2.2, mat="cuir_rouge", straps="cuir")
    bedroll(m, sb, (0, BACK + 3.8, 11.8), 12.0, 1.8, mat="toile", straps="cuir")
    m.box(sb, "bidon", (-2.0, BACK + 0.9, 12.6), (2.0, BACK + 5.0, 14.4), "acier", rust=0.3)
    m.box(sb, "bidon_bouchon", (-0.8, BACK + 5.0, 13.0), (0.8, BACK + 5.8, 14.0), "laiton")
    for s, k in SIDES:
        m.box(sb, "tapis_pan_" + k, (min(s * (HW - 0.2), s * (HW + 0.9)), BACK - 3.0, -5.4), (max(s * (HW - 0.2), s * (HW + 0.9)), BACK + 1.8, -1.0),
              "cuir_rouge")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 17.0, Z0 - 1.6))
    # ------------------------------------------------------------------ cou (court, caché par la tête) et collier à clous
    neck = m.bone("neck", body, (0, 18.5, -13.0))
    m.box(neck, "cou", (-6.8, 16.6, -19.5), (6.8, 29.4, -13.0), "fur", pal="sanglier")
    m.box(neck, "collier", (-7.2, 16.8, -19.0), (7.2, 27.4, -17.4), "cuir")
    for i in range(5):
        y = 18.2 + i * 2.0
        for s, k in SIDES:
            m.cbox(neck, "clou_" + k, (s * 6.2, y, -19.15), (0.8, 0.8, 0.4), "laiton")
    # ------------------------------------------------------------------ tête massive : crâne, joues, chanfrein, groin
    head = m.bone("head", neck, (0, 24.0, -17.5))
    m.rbox(head, "crane", (-7.0, 17.0, -29.0), (7.0, 28.6, -18.4), "fur", c=1.4, axis="z", diag=False, pal="sanglier")
    m.box(head, "nuque", (-6.6, 26.0, -20.2), (6.6, 28.0, -18.4), "fur", pal="sanglier")
    m.rbox(head, "joue", (-7.6, 15.5, -28.4), (7.6, 22.4, -19.0), "fur", c=1.0, axis="y", diag=False, pal="sanglier")
    m.rbox(head, "chanfrein", (-5.4, 13.4, -36.6), (5.4, 19.4, -28.4), "fur", c=1.2, axis="z", diag=False, pal="sanglier")
    m.rbox(head, "machoire", (-6.0, 9.6, -36.0), (6.0, 15.6, -23.0), "fur", c=1.2, axis="z", diag=False, pal="sanglier", bias=0.2)
    m.box(head, "levre", (-6.2, 11.4, -36.1), (6.2, 11.8, -23.4), "noir")
    m.rbox(head, "groin", (-5.2, 7.8, -41.4), (5.2, 15.4, -36.0), "fur", c=1.4, axis="z", pal="sanglier_groin", cell=2)  # disque octogonal
    for x in (-2.8, 0.0, 2.8):
        m.box(head, "narine", (x - 0.7, 10.4, -41.65), (x + 0.7, 12.6, -41.3), "noir")
    # visière du casque, presque droite, posée devant le crâne
    m.box(head, "casque_visiere", (-7.5, 18.4, -34.2), (7.5, 27.0, -32.0), "acier_riv", rust=0.18,
          border=("acier_sombre", 1), rivet_step=4)
    m.box(head, "glow_visiere", (-5.8, 23.0, -34.5), (5.8, 24.8, -34.1), "lueur_grille")
    m.box(head, "visiere_fente_cadre", (-6.4, 24.8, -34.6), (6.4, 25.4, -34.0), "laiton")
    m.box(head, "visiere_fente_cadre", (-6.4, 22.4, -34.6), (6.4, 23.0, -34.0), "laiton")
    for s, k in SIDES:  # arêtes verticales de la visière biseautées (baguettes à 45°)
        m.cbox(head, "visiere_biseau_" + k, (s * 7.3, 22.7, -34.0), (0.8, 8.6, 0.8), "acier", rot=(0, 45, 0), hl=1.15, rust=0.15)
        # arcade au-dessus de l'œil
        m.box(head, "arcade_" + k, (min(s * 6.9, s * 8.3), 20.6, -28.2), (max(s * 6.9, s * 8.3), 21.7, -24.6), "fur", pal="sanglier",
              bias=0.15)
    # ------------------------------------------------------------------ plaque du casque (construite à plat puis basculée)
    TOP, ZR, LONG = 31.4, -18.2, 16.46
    n0 = len(m.elements)
    m.box(head, "casque", (-7.8, TOP - 2.2, ZR - LONG), (7.8, TOP, ZR + 0.6), "acier_riv", rust=0.18,
          border=("acier_sombre", 1), rivet_step=6)
    m.box(head, "casque_dessous", (-7.0, TOP - 6.4, ZR - 14.8), (7.0, TOP - 2.2, ZR - 2.8), "fur", pal="sanglier")
    m.box(head, "casque_arriere", (-7.9, TOP, ZR - 1.8), (7.9, TOP + 0.7, ZR + 0.6), "acier_sombre", rust=0.3)
    for s, k in SIDES:
        m.box(head, "casque_jupe_" + k, (min(s * 7.1, s * 7.9), TOP - 5.8, ZR - 14.8), (max(s * 7.1, s * 7.9), TOP - 2.0, ZR - 4.8),
              "acier", rust=0.25, border=("acier_sombre", 1))
    # lucarne de la chaudière de tête (glow_0), cadre de laiton
    zc = ZR - 9.6
    g0 = m.bone("glow_0", head, (0, TOP + 0.2, zc))
    m.box(g0, "glow_front", (-2.4, TOP - 0.05, zc - 3.2), (2.4, TOP + 0.4, zc + 3.2), "lueur")
    for (a, b) in (((-3.5, TOP - 0.2, zc - 4.3), (3.5, TOP + 0.7, zc - 3.2)), ((-3.5, TOP - 0.2, zc + 3.2), (3.5, TOP + 0.7, zc + 4.3)),
                   ((-3.5, TOP - 0.2, zc - 3.2), (-2.4, TOP + 0.7, zc + 3.2)), ((2.4, TOP - 0.2, zc - 3.2), (3.5, TOP + 0.7, zc + 3.2))):
        m.box(head, "lucarne_cadre", a, b, "laiton")
    m.box(head, "lucarne_barre", (-0.35, TOP + 0.2, zc - 3.2), (0.35, TOP + 0.6, zc + 3.2), "fer")
    tilt, about = (-13.0, 0, 0), (0, TOP, ZR)
    m.rotate_elems(m.elements[n0:], tilt, about)
    g0.pivot = list(montlib.rot_bb(tilt) @ (np.asarray(g0.pivot) - about) + about)
    # ------------------------------------------------------------------ défenses en L, yeux sous le casque, oreilles
    for s, k in SIDES:
        m.beam(head, "defense_" + k, (s * 4.6, 10.4, -37.6), (s * 8.8, 10.0, -38.6), (3.2, 3.2), "ivoire_blanc")
        m.beam(head, "defense_" + k, (s * 9.0, 8.8, -38.6), (s * 10.0, 17.0, -40.8), (3.1, 3.1), "ivoire_blanc")
        m.beam(head, "defense_" + k, (s * 10.0, 16.6, -40.8), (s * 9.8, 22.0, -40.2), (2.5, 2.5), "ivoire_blanc")
        m.beam(head, "defense_pointe_" + k, (s * 9.8, 21.8, -40.2), (s * 9.2, 25.4, -38.4), (1.7, 1.7), "ivoire_blanc")
        eye(m, head, "glow_eye_" + k, (s * 7.6, 19.3, -26.6), s, size=(2.6, 1.6), frame="fer")
        o = (s * 7.2, 29.0, -21.0)
        ear = m.bone("ear_" + k, head, o)
        m.box(ear, "oreille_" + k, (s * 6.4, 27.8, -22.2), (s * 12.4, 34.0, -19.8), "fur", pal="peau_oreille",
              rot=(0, -s * 20, s * 28), origin=o)
        m.box(ear, "oreille_creux_" + k, (s * 7.6, 28.8, -22.4), (s * 11.4, 32.8, -22.1), "fur", pal="sanglier",
              rot=(0, -s * 20, s * 28), origin=o, bias=0.3)
        # rangée de clous dorés de la joue
        for i in range(4):
            m.cbox(head, "joue_clou_" + k, (s * 7.75, 18.6 - i * 0.9, -23.6 + i * 1.2), (0.4, 0.8, 0.8), "laiton")
    m.translate_bone(head, (0, 2.0, 0))
    m.scale_bone(head, 1.2)
    # ------------------------------------------------------------------ pattes épaisses, sabots fendus
    mats = ("fur", "cuir", "fur", "fer")
    for s, k in SIDES:
        for nm, z in (("leg_f" + k, -LEG_Z), ("leg_b" + k, LEG_Z)):
            b, lo = quad_leg(m, body, nm, (s * LEG_X, LEG_Y, z), (6.2, 6.2), (5.6, 5.6), (6.4, 6.2, 2.4), KNEE, mats)
            for e in m.elements:
                if e.bone in (b, lo) and e.mat == "fur":
                    e.opts.setdefault("pal", "sanglier_patte")
            # fente du sabot, ergots
            for dx in (-1.1, 1.1):
                m.box(lo, nm + "_fente", (s * LEG_X + dx - 0.25, 0.0, z - 3.62), (s * LEG_X + dx + 0.25, 1.9, z - 3.32), "noir")
            m.box(lo, nm + "_ergot", (s * LEG_X - 2.2, 1.0, z + 2.6), (s * LEG_X + 2.2, 2.0, z + 3.1), "noir")
            # genouillère d'acier
            m.box(lo, nm + "_genouillere", (s * LEG_X - 2.9, KNEE - 1.6, z - 3.5), (s * LEG_X + 2.9, KNEE + 1.8, z - 2.8),
                  "acier", rust=0.3)
    # ------------------------------------------------------------------ queue en tire-bouchon
    t1 = m.bone("tail", body, (0, 22.0, Z1 + 0.9))
    m.beam(t1, "queue_1", (0, 22.0, Z1 + 0.7), (0, 19.6, Z1 + 2.4), (1.4, 1.4), "fur", pal="sanglier", extra=0.4)
    t2 = m.bone("tail_2", t1, (0, 19.8, Z1 + 2.3))
    m.beam(t2, "queue_2", (0, 19.8, Z1 + 2.3), (0, 17.0, Z1 + 2.8), (1.3, 1.3), "fur", pal="sanglier", extra=0.4)
    t3 = m.bone("tail_3", t2, (0, 17.2, Z1 + 2.8))
    m.beam(t3, "queue_3", (0, 17.2, Z1 + 2.8), (0, 14.8, Z1 + 2.6), (1.8, 1.6), "fur", pal="noir")
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.7, 1.9],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.2, "course": 8.0, "acceleration": 2.8, "virage": 6.0, "recul": 1.6},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.4, "hauteur": 2.4},
    "sons": {"pas": "minecraft:entity.hoglin.step", "cri": "minecraft:entity.hoglin.ambient",
             "souffle": "minecraft:entity.hoglin.angry", "meca": "medievalships:vehicle.steam.exhaust"},
    "fumee": "vapeur",
}
