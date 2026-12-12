"""Loup à vapeur (loup_vapeur, 1.50.0, équipe A1) : planche de référence, case 3.

Loup gris et blanc à taches, yeux turquoise, grande collerette hérissée ; harnais de cuir bordé de laiton : jauge
turquoise dans une couronne dentée dorée au flanc avant, engrenage doré au flanc arrière ; selle, réservoir de bois
roulé ; à l'arrière de la selle, deux petites cheminées à tronçon orange lumineux et chapeau turquoise ; queue touffue,
pattes blanches.

Proportions relevées sur la case 3 (longueur du corps L = 30 px modèle) : pattes 0,4 L, corps 0,43 L de haut, tête
0,47 L de haut sans les oreilles, collerette dressée jusqu'à 1,1 L du sol, cheminées jusqu'à 1,4 L.
"""
import numpy as np

import montlib
from pieces import SIDES, arc_band, arc_plates, bedroll, quad_leg, saddle

ID = "loup_vapeur"

BELLY, BACK = 11.6, 25.4
HW = 6.6
Z0, Z1 = -14.0, 14.0
LEG_Z = 11.6
LEG_Y = 13.0
LEG_X = 4.0
KNEE = 6.4

FUR = {"pal": "loup", "patch": "loup_sombre", "patch_amt": 0.3, "patch_cell": 7, "cell": 3, "bias": -0.16}
FUR_CLAIR = {"pal": "loup", "patch": "loup_sombre", "patch_amt": 0.12, "patch_cell": 6, "cell": 3, "bias": -0.26}


def fur(m, bone, name, frm, to, clair=False, **kw):
    o = dict(FUR_CLAIR if clair else FUR)
    o.update(kw)
    return m.box(bone, name, frm, to, "fur", **o)


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 18.6, 0))
    # ------------------------------------------------------------------ corps, poitrail plus profond, ventre clair
    # corps en ellipse : arêtes abattues, poitrail et croupe en tranches plus petites
    m.rbox(body, "corps", (-HW, BELLY, Z0 + 0.6), (HW, BACK, Z1), "fur", c=2.0, axis="z", **FUR)
    m.rbox(body, "corps_poitrail", (-HW - 0.3, BELLY - 0.8, Z0), (HW + 0.3, BACK + 0.4, -6.0), "fur", c=1.8, axis="z", diag=False,
           **FUR_CLAIR)
    fur(m, body, "corps_ventre", (-HW + 0.8, BELLY - 0.5, -6.0), (HW - 0.8, BELLY + 0.2, 10.0), clair=True)
    # crête hérissée des épaules (suite de la collerette, portée par le corps)
    for i, (z, h) in enumerate(((-9.6, 7.0), (-7.4, 5.6), (-5.4, 3.8))):
        for x, kx in ((0.0, 1.0),):
            hh = h * kx
            m.cbox(body, "crete", (x, BACK - 0.6 + hh * 0.35, z), (1.8, hh, 2.4), "fur", rot=(-40, 0, 0),
                   origin=(x, BACK - 0.6, z), **FUR_CLAIR)
    # touffe de croupe (la queue s'y attache)
    m.rbox(body, "corps_croupe", (-HW + 1.2, BELLY + 2.0, Z1 - 0.2), (HW - 1.2, BACK - 0.6, Z1 + 1.2), "fur", c=1.4, axis="z",
           diag=False, **FUR)
    # ------------------------------------------------------------------ harnais : collier, plaques de flanc bordées
    m.box(body, "collier", (-HW - 0.8, BELLY + 1.0, Z0 - 0.3), (HW + 0.8, BACK + 0.9, Z0 + 1.6), "cuir")
    m.box(body, "collier_bord", (-HW - 1.0, BACK + 0.2, Z0 - 0.5), (HW + 1.0, BACK + 1.1, Z0 + 1.8), "laiton")
    m.box(body, "collier_bas", (-HW - 1.0, BELLY + 0.8, Z0 - 0.5), (HW + 1.0, BELLY + 1.7, Z0 + 1.8), "laiton")
    m.box(body, "plastron", (-3.4, BELLY + 2.4, Z0 - 0.8), (3.4, BELLY + 7.6, Z0 - 0.2), "laiton")
    m.box(body, "plastron_c", (-1.6, BELLY + 3.6, Z0 - 1.1), (1.6, BELLY + 6.4, Z0 - 0.7), "bronze")
    for s, k in SIDES:
        xin = s * HW
        PROF = ((5.8, 25.6), (7.6, 23.4), (7.6, 15.6), (6.6, 13.8))
        arc_plates(m, body, "plaque_av_" + k, s, PROF, -12.4, -0.6, 1.0, "cuir", wrap=(40, 0), end_len=2.2, stitch=True)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF, 1.4, Z1 - 0.8, 1.0, "cuir", wrap=(0, 40), end_len=2.2, stitch=True)
        for (pa, pb) in (((7.75, 16.4), (7.75, 15.6)), ((6.1, 25.7), (7.75, 23.5))):  # liserés dorés, bas et arête haute
            arc_band(m, body, "plaque_bord_" + k, s, pa, pb, -12.0, Z1 - 1.2, 0.4, "laiton")
        # coussin sombre derrière l'engrenage
        m.box(body, "coussin_" + k, (min(xin + s * 1.0, xin + s * 1.3), BELLY + 3.6, 3.0), (max(xin + s * 1.0, xin + s * 1.3), BACK - 1.6, 12.0),
              "cuir", pal="noir", stitch=False)
        # entre les plaques : sangle et boucles de laiton
        m.box(body, "sangle_" + k, (min(xin, xin + s * 1.1), BELLY - 0.6, -0.6), (max(xin, xin + s * 1.1), BACK + 0.6, 1.4),
              "cuir", stitch=False)
        for y in (BELLY + 3.4, BELLY + 8.0):
            m.cbox(body, "boucle_" + k, (xin + s * 1.25, y, 0.4), (0.4, 1.8, 2.4), "laiton")
            m.cbox(body, "boucle_c_" + k, (xin + s * 1.45, y, 0.4), (0.2, 0.8, 1.0), "fer")
        # jauge turquoise dans une couronne dentée dorée (flanc avant)
        c = np.array([xin + s * 1.0, 19.8, -6.4])
        g = m.bone("glow_%d" % (1 if s < 0 else 2), body, c)
        m.cbox(g, "glow_jauge_" + k, c + (s * 0.2, 0, 0), (0.4, 4.0, 4.0), "lueur_turq", bars=True)
        m.ring(body, "jauge_" + k, c + (s * 0.5, 0, 0), "x", 2.55, 1.1, 1.0, "laiton", n=8)
        for t in range(8):
            ang = 360.0 * (t + 0.5) / 8
            m.box(body, "jauge_dent_" + k, c + (s * 0.5 - 0.5, 3.0, -0.6), c + (s * 0.5 + 0.5, 4.0, 0.6), "laiton",
                  rot=(ang, 0, 0), origin=c)
        for dz in (-0.9, 0.9):
            m.cbox(body, "jauge_barreau_" + k, c + (s * 0.6, 0, dz), (0.5, 3.8, 0.5), "fer")
        # engrenage doré (flanc arrière)
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.3, 20.0, 7.4), "x", s, r=4.2, teeth=8, depth=0.9)
    # sangle de ventre
    m.box(body, "sangle_ventre", (-HW + 0.4, BELLY - 0.9, -0.6), (HW - 0.4, BELLY - 0.4, 1.4), "cuir", stitch=False)
    # ------------------------------------------------------------------ selle, réservoir de bois roulé
    m.rbox(body, "tapis", (-HW - 0.2, BACK - 0.2, -4.2), (HW + 0.2, BACK + 0.8, 8.0), "cuir", c=1.2, axis="y", diag=False,
           pal="cuir_rouge")
    sb, seat_y, seat_z = saddle(m, body, BACK + 0.8, -3.4, 5.2, 9.0, pommel_h=3.4, cantle_h=3.0)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW + 1.0), s * (HW + 1.7)), BACK - 4.8, -3.0), (max(s * (HW + 1.0), s * (HW + 1.7)), BACK + 0.9, 4.0),
               "cuir", c=1.2, axis="x", diag=False)
    # réservoir : deux rouleaux de bois cerclés de laiton
    bedroll(m, sb, (0, BACK + 3.4, 6.6), 12.0, 2.7, mat="bois", pal="bois_clair", straps="laiton")
    bedroll(m, sb, (0, BACK + 6.9, 7.0), 10.0, 2.1, mat="bois", pal="bois_clair", straps="laiton")
    bedroll(m, sb, (0, BACK + 2.4, 10.4), 10.4, 1.8, mat="cuir", straps="laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 18.0, Z0 - 1.6))
    # ------------------------------------------------------------------ deux cheminées à tronçon lumineux
    m.box(body, "cheminee_socle", (-4.4, BACK + 0.4, 10.6), (4.4, BACK + 4.4, 14.2), "fer", rust=0.2)
    m.box(body, "cheminee_socle_bord", (-4.6, BACK + 4.0, 10.4), (4.6, BACK + 4.6, 14.4), "bronze")
    for n, (x, z, base, sec, hh) in enumerate(((-1.8, 11.4, 3.7, 5.2, 1.5), (2.0, 13.2, 2.5, 4.2, 1.2))):
        y0 = BACK + 4.6
        m.octo(body, "cheminee_pied", (x, y0 + base / 2, z), "y", 1.05, base, "laiton")
        m.octo(body, "cheminee_bague", (x, y0 + base, z), "y", 1.3, 0.6, "laiton")
        g = m.bone("glow_%d" % (3 + n), body, (x, y0 + base + sec / 2, z))
        m.octo(g, "glow_cheminee", (x, y0 + base + 0.3 + sec / 2, z), "y", 0.95, sec, "lueur")
        for yy in (y0 + base + 0.3 + sec * 0.33, y0 + base + 0.3 + sec * 0.66):
            m.octo(body, "cheminee_barreau", (x, yy, z), "y", 1.05, 0.25, "bronze")
        top = y0 + base + 0.6 + sec
        m.octo(body, "cheminee_bague", (x, top, z), "y", 1.3, 0.6, "laiton")
        m.octo(g, "glow_chapeau", (x, top + 0.3 + hh / 2, z), "y", 0.7, hh, "lueur_turq")
        m.octo(body, "cheminee_chapeau", (x, top + 0.5 + hh, z), "y", 0.9, 0.4, "laiton")
        m.marker(body, "smoke_%d" % n, (x, top + 1.0 + hh, z))
    # ------------------------------------------------------------------ cou et grande collerette hérissée
    neck = m.bone("neck", body, (0, 19.6, -13.4))
    fur(m, neck, "cou", (-5.6, 16.8, -19.2), (5.6, 25.6, -11.8))
    fur(m, neck, "cou_gorge", (-4.8, 15.0, -19.4), (4.8, 17.0, -16.8), clair=True)
    for x in (-2.4, 0.0, 2.4):
        m.cbox(neck, "jabot", (x, 15.2, -19.8), (2.6, 3.4, 2.2), "fur", rot=(22, 0, 0), origin=(x, 16.6, -19.0), **FUR_CLAIR)
    # dessus : rangées de mèches pointues couchées vers l'arrière, juste derrière les oreilles
    rows = ((-15.6, 7.0, 2.2), (-13.6, 8.6, 2.6), (-11.4, 9.0, 2.6))
    for i, (z, h, d) in enumerate(rows):
        for x, kx in ((-3.6, 0.8), (0.0, 1.0), (3.6, 0.8)):
            hh = h * kx
            m.cbox(neck, "collerette", (x, 24.6 + hh * 0.35, z), (3.8, hh, d), "fur", rot=(-34, 0, 0), origin=(x, 24.6, z),
                   **FUR_CLAIR)
            m.cbox(neck, "collerette_pointe", (x, 24.6 + hh * 0.8, z + 0.3), (1.8, 1.8, d * 0.6), "fur",
                   rot=(-34, 0, 0), origin=(x, 24.6, z), **FUR)
    # côtés : mèches dressées vers l'extérieur et l'arrière
    for s, k in SIDES:
        for i, (y, z) in enumerate(((22.4, -16.6), (19.6, -16.4), (22.0, -13.2), (19.6, -12.6))):
            m.cbox(neck, "collerette_" + k, (s * 6.8, y, z), (3.6, 4.2, 2.8), "fur", rot=(-10 + 7 * i, s * (-16 - 6 * i), s * (-24 - 6 * i)),
                   origin=(s * 5.2, y, z), **FUR_CLAIR)
        # touffes des épaules, sous le niveau des jambes du cavalier
        for i, (y, z) in enumerate(((22.6, -10.4), (19.8, -10.8), (22.4, -7.6))):
            m.cbox(body, "touffe_epaule_" + k, (s * (HW + 1.0), y, z), (3.0, 3.6, 3.0), "fur", rot=(0, s * -20, s * -28),
                   origin=(s * HW, y, z), **FUR_CLAIR)
    # ------------------------------------------------------------------ tête carrée, museau fauve, yeux turquoise
    head = m.bone("head", neck, (0, 21.0, -16.8))
    m.rbox(head, "crane", (-6.0, 16.0, -26.4), (6.0, 26.2, -18.6), "fur", c=1.2, axis="z", diag=False, **FUR_CLAIR)
    fur(m, head, "front", (-5.2, 25.6, -25.6), (5.2, 27.0, -19.2))
    for s, k in SIDES:
        fur(m, head, "bajoue_" + k, (min(s * 5.6, s * 6.8), 15.6, -23.4), (max(s * 5.6, s * 6.8), 21.4, -18.0), clair=True,
            rot=(0, s * -8, 0))
    m.rbox(head, "museau", (-3.9, 13.6, -33.0), (3.9, 19.8, -25.8), "fur", c=1.0, axis="z", pal="loup", cell=2, bias=-0.3)
    m.box(head, "museau_dessus", (-3.4, 19.8, -31.6), (3.4, 21.0, -25.8), "fur", pal="loup_museau", bias=-0.1)
    m.box(head, "museau_chanfrein", (-2.6, 19.85, -33.1), (2.6, 20.3, -26.0), "fur", pal="loup_museau", bias=0.1)
    m.box(head, "truffe", (-2.4, 18.0, -33.5), (2.4, 20.2, -31.6), "noir")
    m.box(head, "truffe_dessus", (-2.0, 20.2, -33.0), (2.0, 20.8, -31.2), "noir")
    m.box(head, "bouche", (-3.95, 13.9, -33.05), (3.95, 14.3, -27.0), "noir")
    jaw = m.bone("jaw", head, (0, 14.2, -21.0))
    m.rbox(jaw, "machoire", (-3.6, 12.0, -31.6), (3.6, 13.9, -21.0), "fur", c=0.7, axis="z", diag=False, **FUR_CLAIR)
    m.box(jaw, "machoire_menton", (-3.2, 11.4, -30.8), (3.2, 12.1, -22.4), "fur", pal="loup_museau", bias=0.2)
    for x in (-2.6, 2.6):
        m.box(jaw, "croc", (x - 0.5, 13.9, -31.2), (x + 0.5, 15.0, -30.4), "ivoire")
    # yeux turquoise aux coins de la face, sourcils sombres
    for s, k in SIDES:
        g = m.bone("glow_eye_" + k, head, (s * 4.6, 22.2, -26.4))
        m.box(g, "glow_eye_" + k, (min(s * 3.4, s * 6.15), 21.2, -26.7), (max(s * 3.4, s * 6.15), 23.2, -24.6), "lueur_turq")
        m.box(head, "sourcil_" + k, (min(s * 2.8, s * 6.3), 23.2, -26.8), (max(s * 2.8, s * 6.3), 24.2, -24.2), "fur",
              pal="loup_sombre", bias=0.2)
        m.box(head, "oeil_cadre_" + k, (min(s * 2.9, s * 3.4), 21.0, -26.75), (max(s * 2.9, s * 3.4), 23.3, -26.3), "noir")
    # casque : plaque d'acier bordée de laiton entre les oreilles, frontal de cuir
    m.box(head, "casque", (-4.4, 26.6, -26.0), (4.4, 27.8, -20.0), "acier", rust=0.08, border=("laiton", 1))
    m.box(head, "casque_cimier", (-1.0, 27.8, -25.6), (1.0, 28.6, -20.4), "laiton")
    m.box(head, "frontal", (-6.1, 23.8, -24.0), (6.1, 25.2, -22.8), "cuir", stitch=False)
    for s, k in SIDES:
        m.cbox(head, "frontal_rivet_" + k, (s * 6.15, 24.5, -23.4), (0.3, 0.8, 0.8), "laiton")
        # oreilles dressées, pointues, intérieur sombre
        o = (s * 4.0, 26.4, -22.2)
        ear = m.bone("ear_" + k, head, o)
        m.box(ear, "oreille_" + k, (s * 2.4, 26.2, -23.2), (s * 5.8, 30.6, -21.2), "fur", rot=(0, 0, s * -10), origin=o,
              **FUR)
        m.box(ear, "oreille_pointe_" + k, (s * 3.1, 30.6, -22.9), (s * 5.2, 32.6, -21.4), "fur", rot=(0, 0, s * -10),
              origin=o, **FUR_CLAIR)
        m.box(ear, "oreille_creux_" + k, (s * 3.0, 26.8, -23.4), (s * 5.2, 30.0, -23.15), "noir", rot=(0, 0, s * -10),
              origin=o)
    for s_, k_ in SIDES:
        for (y, z) in ((19.6, -20.4), (16.8, -20.0)):
            m.cbox(head, "joue_touffe_" + k_, (s_ * 7.2, y, z), (2.6, 3.2, 2.6), "fur", rot=(0, s_ * -26, s_ * -24),
                   origin=(s_ * 6.4, y, z), **FUR_CLAIR)
    m.scale_bone(head, 1.14)
    # ------------------------------------------------------------------ pattes blanches, doigts
    mats = ("fur", "fur", "fur", "fur")
    for s, k in SIDES:
        for nm, z in (("leg_f" + k, -LEG_Z), ("leg_b" + k, LEG_Z)):
            b, lo = quad_leg(m, body, nm, (s * LEG_X, LEG_Y, z), (5.4, 5.6), (4.6, 4.8), (5.4, 6.2, 2.4), KNEE, mats,
                             claws=4, claw_mat="ivoire", slant=(0, 4) if z < 0 else (8, -8))
            for e in m.elements:
                if e.bone in (b, lo) and e.mat == "fur" and "pal" not in e.opts:
                    clair = e.name.startswith(nm + "_pied") or e.name.startswith(nm + "_bas")
                    e.opts.update(FUR_CLAIR if clair else FUR)
    # ------------------------------------------------------------------ queue touffue
    t1 = m.bone("tail", body, (0, 22.6, Z1 + 0.4))
    m.beam(t1, "queue_1", (0, 22.6, Z1 + 0.2), (0, 22.2, Z1 + 4.4), (4.0, 4.2), "fur", extra=0.4, **FUR)
    t2 = m.bone("tail_2", t1, (0, 22.2, Z1 + 4.2))
    m.beam(t2, "queue_2", (0, 22.2, Z1 + 4.0), (0, 21.2, Z1 + 9.0), (6.6, 6.8), "fur", extra=0.4, **FUR)
    t3 = m.bone("tail_3", t2, (0, 21.2, Z1 + 8.8))
    m.beam(t3, "queue_3", (0, 21.2, Z1 + 8.6), (0, 20.6, Z1 + 12.6), (5.4, 5.6), "fur", extra=0.2, **FUR_CLAIR)
    m.beam(t3, "queue_pointe", (0, 20.6, Z1 + 12.4), (0, 20.4, Z1 + 14.2), (2.8, 3.0), "fur", pal="loup", bias=-0.2)
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.4, 1.8],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.8, "course": 10.0, "acceleration": 3.6, "virage": 7.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.0, "hauteur": 2.4},
    "sons": {"pas": "minecraft:entity.wolf.step", "cri": "minecraft:entity.wolf.ambient",
             "souffle": "minecraft:entity.wolf.pant", "meca": "medievalships:vehicle.steam.hiss"},
    "fumee": "vapeur",
}
