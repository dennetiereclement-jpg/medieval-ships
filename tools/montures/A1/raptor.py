"""Raptor mécanique (raptor_mecanique, 1.50.0, équipe A1) : planche de référence, case 5.

Bipède haut et mince : corps horizontal gris et rouille, long cou en S, grosse tête carrée grise à mâchoire brune et
dents blanches, grand œil mécanique turquoise dans une bague dorée, plaque dorée sur le museau ; petits bras griffus ;
engrenage doré au flanc, selle de cuir et rouleaux, poignée en arceau devant la selle ; longue queue droite à crête
dorsale ; cuisses blindées, jambes brunes, pieds à longues griffes d'ivoire.

Proportions relevées sur la case 5 (ventre à 18 px du sol) : corps 12 px de haut, sommet du crâne à 2,4 fois la hauteur
du ventre, tête 19 px de long, queue de 30 px (raccourcie à 22 px pour l'allure trapue de la case).
"""
import numpy as np

import montlib
from pieces import SIDES, bedroll, saddle

ID = "raptor_mecanique"

BELLY, BACK = 18.4, 32.0
HW = 6.8
Z0, Z1 = -11.0, 10.0
HIP = (5.4, 20.8, 3.0)
KNEE_Y = 12.6

GRIS = {"pal": "raptor_gris", "cell": 3}
BRUN = {"pal": "raptor_brun", "cell": 3}


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 24.0, 0))
    # ------------------------------------------------------------------ corps horizontal, poitrail, ventre brun
    m.box(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", **GRIS)
    m.box(body, "corps_poitrail", (-HW + 0.4, BELLY - 1.0, Z0 - 1.4), (HW - 0.4, BACK - 1.0, Z0 + 4.0), "fur", **GRIS)
    m.box(body, "corps_ventre", (-HW + 0.6, BELLY - 0.6, -7.0), (HW - 0.6, BELLY + 0.2, 8.0), "fur", **BRUN)
    m.box(body, "corps_croupe", (-HW + 0.4, BELLY + 1.0, Z1 - 0.2), (HW - 0.4, BACK - 0.2, Z1 + 1.4), "fur", **GRIS)
    # ------------------------------------------------------------------ plaques grises rouillées, engrenage doré
    for s, k in SIDES:
        xin = s * HW
        m.plate(body, "plaque_av_" + k, s, xin, 1.0, Z0 - 0.4, -0.6, BELLY + 1.4, BACK - 0.4, mat="acier_riv",
                chamfer={"av_h": 2.4}, trim=["b"], trim_w=0.6, border=("acier_sombre", 1), rust=0.5, rivet_step=4)
        m.plate(body, "plaque_ar_" + k, s, xin, 1.0, 1.2, Z1 + 0.4, BELLY + 2.0, BACK - 0.8, mat="acier_riv",
                trim=["b"], trim_w=0.6, border=("acier_sombre", 1), rust=0.5, rivet_step=4)
        # bande dorée verticale entre les plaques, deux rivets
        m.box(body, "bande_" + k, (min(xin, xin + s * 1.4), BELLY + 0.6, -0.8), (max(xin, xin + s * 1.4), BACK + 0.4, 1.4), "laiton")
        for y in (BELLY + 3.0, BACK - 3.0):
            m.cbox(body, "bande_rivet_" + k, (xin + s * 1.5, y, 0.3), (0.3, 0.8, 0.8), "fer")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.0, 28.2, 6.8), "x", s, r=3.5, teeth=8, depth=1.0)
        # petits blocs de piston sous la plaque avant
        m.box(body, "piston_bloc_" + k, (min(xin, xin + s * 1.6), BELLY - 1.0, -8.6), (max(xin, xin + s * 1.6), BELLY + 1.8, -4.4),
              "acier", rust=0.4)
        m.cbox(body, "piston_rivet_" + k, (xin + s * 1.7, BELLY + 0.4, -7.4), (0.3, 0.8, 0.8), "laiton")
        m.cbox(body, "piston_rivet_" + k, (xin + s * 1.7, BELLY + 0.4, -5.6), (0.3, 0.8, 0.8), "laiton")
    # ------------------------------------------------------------------ selle, rouleaux, bidon, poignée en arceau
    sb, seat_y, seat_z = saddle(m, body, BACK + 0.4, -4.4, 5.6, 10.0, pommel_h=2.8, cantle_h=3.0)
    for s, k in SIDES:
        m.box(sb, "quartier_" + k, (min(s * (HW - 0.2), s * (HW + 0.7)), BACK - 4.6, -3.6), (max(s * (HW - 0.2), s * (HW + 0.7)), BACK + 0.8, 4.6),
              "cuir")
        m.box(sb, "sangle_" + k, (min(s * (HW + 0.7), s * (HW + 1.0)), BELLY + 0.4, 0.0), (max(s * (HW + 0.7), s * (HW + 1.0)), BACK + 0.6, 1.0),
              "cuir", stitch=False)
    bedroll(m, sb, (0, BACK + 2.2, 6.6), 10.0, 1.9, mat="cuir", straps="laiton")
    bedroll(m, sb, (0, BACK + 4.6, 6.8), 8.0, 1.5, mat="cuir_rouge", straps="laiton")
    m.octo(sb, "bidon", (-(HW + 1.7), 26.4, -5.0), "y", 1.3, 3.6, "acier", rust=0.3)
    m.octo(sb, "bidon_bouchon", (-(HW + 1.7), 28.6, -5.0), "y", 0.7, 0.8, "fer")
    m.box(sb, "bidon_sangle", (-(HW + 1.0), 25.8, -5.5), (-(HW + 0.6), BACK + 0.6, -4.5), "cuir", stitch=False)
    # poignée : deux montants et une barre, en cuir sur armature de bois
    m.beam(sb, "poignee_montant", (0, BACK + 0.6, -3.4), (0, BACK + 7.6, -3.8), (1.2, 1.2), "bois")
    m.beam(sb, "poignee_barre", (-2.8, BACK + 7.6, -3.8), (2.8, BACK + 7.6, -3.8), (1.0, 1.0), "cuir", stitch=False)
    for x in (-2.8, 2.8):
        m.cbox(sb, "poignee_bout", (x, BACK + 7.6, -3.8), (0.6, 1.3, 1.3), "laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    # ------------------------------------------------------------------ petits bras griffus
    for s, k in SIDES:
        o = (s * 5.8, 24.4, -10.4)
        arm = m.bone("arm_" + k, body, o)
        m.beam(arm, "bras_" + k, (s * 5.8, 24.8, -10.2), (s * 6.1, 21.0, -13.2), (2.6, 2.8), "fur", extra=0.6, **GRIS)
        m.beam(arm, "avant_bras_" + k, (s * 6.1, 21.2, -13.2), (s * 6.0, 18.0, -14.6), (2.3, 2.3), "fur", extra=0.4, **BRUN)
        m.box(arm, "bracelet_" + k, (s * 6.0 - 1.5, 19.8, -14.6), (s * 6.0 + 1.5, 21.0, -12.8), "laiton")
        for dx in (-0.8, 0.0, 0.8):
            m.beam(arm, "griffe_main_" + k, (s * 6.0 + dx, 18.2, -14.8), (s * 6.0 + dx, 16.2, -15.9), (0.6, 0.7), "ivoire_blanc")
    # ------------------------------------------------------------------ cou en S
    neck = m.bone("neck", body, (0, 26.4, -9.6))
    m.beam(neck, "cou_bas", (0, 25.0, -10.2), (0, 31.4, -12.8), (6.0, 7.4), "fur", extra=1.2, **GRIS)
    m.beam(neck, "cou_haut", (0, 30.8, -12.4), (0, 36.6, -13.8), (5.8, 6.8), "fur", extra=1.0, **GRIS)
    m.beam(neck, "cou_gorge", (0, 25.6, -12.6), (0, 32.4, -14.8), (5.2, 2.6), "fur", **BRUN)
    # ------------------------------------------------------------------ tête carrée, mâchoire, dents, œil mécanique
    head = m.bone("head", neck, (0, 36.4, -13.6))
    m.rbox(head, "crane", (-4.6, 34.6, -24.0), (4.6, 42.4, -12.4), "fur", c=1.2, axis="z", diag=False, **GRIS)
    m.rbox(head, "museau", (-4.2, 34.6, -29.6), (4.2, 40.6, -23.6), "fur", c=1.0, axis="z", **GRIS)
    m.box(head, "levre_haut", (-4.25, 34.2, -29.4), (4.25, 35.2, -16.0), "fur", pal="raptor_brun", bias=0.1)
    for x in (-2.4, 2.4):
        m.box(head, "narine", (x - 0.6, 38.6, -29.85), (x + 0.6, 39.6, -29.5), "noir")
    # plaque dorée du museau, rivets
    m.box(head, "plaque_museau", (-3.2, 40.4, -28.8), (3.2, 41.0, -23.0), "laiton")
    m.box(head, "plaque_front", (-3.8, 42.2, -23.6), (3.8, 42.8, -19.0), "laiton")
    for x in (-2.4, 2.4):
        m.cbox(head, "plaque_rivet", (x, 41.1, -27.6), (0.7, 0.3, 0.7), "fer")
    # dents du haut
    for i in range(6):
        z = -28.8 + i * 2.1
        for s, k in SIDES:
            m.box(head, "dent", (s * 3.5 - 0.55, 32.6, z), (s * 3.5 + 0.55, 34.3, z + 1.0), "ivoire_blanc")
    for x in (-1.6, 0.0, 1.6):
        m.box(head, "dent", (x - 0.55, 32.6, -29.3), (x + 0.55, 34.3, -28.3), "ivoire_blanc")
    # mâchoire articulée
    jaw = m.bone("jaw", head, (0, 33.8, -14.4))
    m.rbox(jaw, "machoire", (-3.9, 30.2, -28.6), (3.9, 33.2, -14.4), "fur", c=0.8, axis="z", diag=False, **BRUN)
    m.box(jaw, "machoire_menton", (-3.4, 29.6, -28.0), (3.4, 30.3, -18.0), "fur", pal="raptor_brun", bias=0.25)
    for i in range(5):
        z = -27.8 + i * 2.2
        for s, k in SIDES:
            m.box(jaw, "dent_bas", (s * 3.1 - 0.5, 33.2, z + 0.9), (s * 3.1 + 0.5, 34.4, z + 1.8), "ivoire_blanc")
    # grand œil mécanique : bague dorée, verre turquoise
    for s, k in SIDES:
        c = np.array([s * 4.6, 38.6, -17.6])
        g = m.bone("glow_eye_" + k, head, c)
        m.cbox(g, "glow_eye_" + k, c + (s * 0.2, 0, 0), (0.4, 2.8, 2.8), "lueur_turq")
        m.ring(head, "oeil_bague_" + k, c + (s * 0.4, 0, 0), "x", 2.1, 1.1, 0.9, "laiton", n=8)
        m.box(head, "arcade_" + k, (min(s * 3.6, s * 5.3), 41.0, -20.6), (max(s * 3.6, s * 5.3), 41.9, -15.0), "fur", **GRIS)
        m.box(head, "oeil_tube_" + k, (min(s * 4.6, s * 5.2), 36.2, -16.4), (max(s * 4.6, s * 5.2), 37.2, -12.6), "laiton")
        m.box(head, "casque_montant_" + k, (min(s * 4.55, s * 5.0), 40.4, -18.6), (max(s * 4.55, s * 5.0), 42.9, -16.6), "laiton")
    m.box(head, "casque_bandeau", (-5.0, 42.3, -18.8), (5.0, 43.1, -16.4), "laiton")
    m.box(head, "casque_calotte", (-3.4, 42.4, -16.4), (3.4, 43.0, -12.8), "bronze")
    for x in (-3.4, 0.0, 3.4):
        m.cbox(head, "casque_rivet", (x, 43.2, -17.6), (0.7, 0.3, 0.7), "fer")
    m.scale_bone(head, 1.38)
    m.translate_bone(neck, (0, 1.2, 0))
    # ------------------------------------------------------------------ jambes : cuisse blindée, jambe brune, griffes
    for s, k in SIDES:
        hx, hy, hz = s * HIP[0], HIP[1], HIP[2]
        leg = m.bone("leg_" + k, body, (hx, hy, hz))
        m.beam(leg, "cuisse_" + k, (hx, hy + 0.8, hz + 0.6), (hx, KNEE_Y, hz - 2.6), (5.9, 8.6), "fur", extra=0.8, **BRUN)
        # plaque de hanche grise, rivets dorés
        m.box(leg, "hanche_" + k, (min(hx + s * 2.9, hx + s * 3.8), hy - 5.6, hz - 3.8), (max(hx + s * 2.9, hx + s * 3.8), hy + 0.2, hz + 2.8),
              "acier_riv", rust=0.45, border=("acier_sombre", 1), rivet_step=3)
        m.cbox(leg, "hanche_rivet_" + k, (hx + s * 3.9, hy - 2.6, hz - 0.5), (0.3, 1.0, 1.0), "laiton")
        lo = m.bone("leg_%s_low" % k, leg, (hx, KNEE_Y, hz - 2.6))
        m.beam(lo, "genou_" + k, (hx, KNEE_Y + 0.8, hz - 2.6), (hx, KNEE_Y - 0.8, hz - 2.6), (5.6, 5.6), "laiton")
        m.beam(lo, "jambe_" + k, (hx, KNEE_Y, hz - 2.6), (hx, 3.0, hz + 1.2), (4.8, 5.2), "fur", extra=0.6, **BRUN)
        m.box(lo, "cheville_" + k, (hx - 2.8, 1.8, hz - 1.0), (hx + 2.8, 4.4, hz + 3.0), "acier", rust=0.3)
        m.box(lo, "pied_" + k, (hx - 3.7, 0.0, hz - 5.6), (hx + 3.7, 2.4, hz + 2.8), "fur", **BRUN)
        for dx in (-2.4, 0.0, 2.4):
            m.beam(lo, "griffe_" + k, (hx + dx, 2.0, hz - 5.0), (hx + dx * 1.1, 0.3, hz - 8.8), (1.8, 2.0), "ivoire_blanc")
        m.beam(lo, "ergot_" + k, (hx, 1.6, hz + 2.4), (hx, 0.4, hz + 4.2), (1.0, 1.1), "ivoire_blanc")
    # ------------------------------------------------------------------ longue queue droite, crête dorsale
    segs = (("tail", body, (0, 25.4, Z1 + 0.6), (0, 26.6, Z1 + 8.6), (8.6, 9.0)),
            ("tail_2", None, (0, 26.6, Z1 + 8.4), (0, 27.8, Z1 + 15.8), (6.4, 6.6)),
            ("tail_3", None, (0, 27.8, Z1 + 15.6), (0, 28.6, Z1 + 22.4), (4.2, 4.4)))
    par = body
    for i, (nm, _, p0, p1, th) in enumerate(segs):
        b = m.bone(nm, par, p0)
        m.beam(b, "queue_%d" % (i + 1), p0, p1, th, "fur", extra=0.3, **GRIS)
        p0a, p1a = np.array(p0), np.array(p1)
        # anneaux bruns et crête de plaques
        for t in (0.3, 0.75):
            c = p0a + (p1a - p0a) * t
            m.beam(b, "queue_anneau", c - (0, 0, 0.6), c + (0, 0, 0.6), (th[0] + 0.3, th[1] + 0.3), "fur", pal="raptor_gris", bias=0.3)
        n = 4
        for j in range(n):
            t = (j + 0.5) / n
            c = p0a + (p1a - p0a) * t
            h = 1.6 - 0.35 * i
            m.cbox(b, "crete", c + (0, th[1] / 2 + h / 2 - 0.2, 0), (1.4, h, 1.8), "bronze", rot=(-20, 0, 0))
        par = b
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.2, 2.6],
    "echelle": 1.0,
    "allure": "bipede",
    "vitesse": {"pas": 4.0, "course": 11.0, "acceleration": 4.0, "virage": 8.0, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 7.0, "hauteur": 3.0},
    "sons": {"pas": "minecraft:entity.sniffer.step", "cri": "minecraft:entity.ravager.ambient",
             "souffle": "minecraft:entity.sniffer.sniffing", "meca": "medievalships:vehicle.metal.creak"},
}
