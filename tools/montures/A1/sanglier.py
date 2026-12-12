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
import teinte
from pieces import SIDES, arc_band, arc_plates, band, bedroll, eye, saddle

ID = "sanglier_mecanique"

BELLY, BACK = 13.4, 27.0  # dos rehaussé de 2 px (corps plus profond, comme la photo)
FR = 3.2  # encolure et tête rehaussées de 3,2 px (tête haute, comme la photo)
HW = 9.0
Z0, Z1 = -14.0, 13.6
PB, PT = 12.2, 27.8
LEG_ZF, LEG_ZB = 11.6, 10.4  # 22 px entre pattes avant et arrière : ±35° sans contact des sabots
LEG_Y = 14.0
LEG_X = 5.3
KNEE = 6.6


def squash_z(m, bone, k, z_ref):
    """Raccourcit en z (autour de z_ref) tout ce que porte un os : centres et pivots rapprochés, longueur des cubes
    sans rotation autour de y ou de z multipliée par k (tête plus ronde, groin moins long)."""
    def walk(b):
        for ch in b.children:
            if isinstance(ch, montlib.Bone):
                ch.pivot[2] = z_ref + (ch.pivot[2] - z_ref) * k
                walk(ch)
            else:
                cz = (ch.frm[2] + ch.to[2]) / 2
                hl = (ch.to[2] - ch.frm[2]) / 2 * (k if abs(ch.rot[1]) < 1e-6 and abs(ch.rot[2]) < 1e-6 else 1.0)
                d = (z_ref + (cz - z_ref) * k) - cz
                ch.frm[2], ch.to[2] = cz + d - hl, cz + d + hl
                ch.origin[2] += d
    walk(bone)


def patte(m, body, nm, s, z, front):
    """Patte courte et épaisse en fûts octogonaux qui s'amincissent vers le bas : le haut penche un peu (genou en avant
    devant, jarret en arrière derrière), le canon revient sous l'épaule ; genouillère d'acier, sabot fendu à plat au sol.
    Os <nm> à l'épaule ou à la hanche, os <nm>_low au genou (pivot déplacé avec le genou)."""
    x = s * LEG_X
    top = np.array((x, LEG_Y, z), float)
    tilt = 6.0 if front else -6.0
    b = m.bone(nm, body, tuple(top))
    up = m.rbox(b, nm + "_haut", (x - 3.3, 10.2, z - 3.3), (x + 3.3, 14.8, z + 3.3), "fur", c=1.1, axis="y", pal="sanglier_patte")
    up += m.rbox(b, nm + "_haut_fin", (x - 2.9, 6.4, z - 2.9), (x + 2.9, 10.4, z + 2.9), "fur", c=1.0, axis="y", pal="sanglier_patte")
    m.rotate_elems(up, (tilt, 0, 0), top)
    knee = top + montlib.rot_bb((tilt, 0, 0)) @ np.array((0.0, KNEE - LEG_Y, 0.0))
    kx, ky, kz = knee
    lo = m.bone(nm + "_low", b, tuple(knee))
    low = m.rbox(lo, nm + "_genou", (kx - 3.2, ky - 1.0, kz - 3.2), (kx + 3.2, ky + 1.0, kz + 3.2), "cuir", c=1.0, axis="y")
    low += m.rbox(lo, nm + "_bas", (kx - 2.7, 2.2, kz - 2.7), (kx + 2.7, ky - 0.9, kz + 2.7), "fur", c=0.9, axis="y", pal="sanglier_patte")
    low.append(m.box(lo, nm + "_genouillere", (kx - 2.4, ky - 1.5, kz - 3.7), (kx + 2.4, ky + 1.7, kz - 3.1), "acier", rust=0.3))
    m.rotate_elems(low, (-tilt, 0, 0), knee)
    az = kz + (ky - 2.4) * np.sin(np.radians(tilt))  # cheville revenue presque sous l'épaule
    m.rbox(lo, nm + "_pied", (x - 3.2, 0.0, az - 3.5), (x + 3.2, 2.6, az + 2.7), "fer", c=0.9, axis="y", diag=False)
    for dx in (-1.1, 1.1):  # fente du sabot, ergots
        m.box(lo, nm + "_fente", (x + dx - 0.25, 0.0, az - 3.62), (x + dx + 0.25, 1.9, az - 3.32), "noir")
    m.box(lo, nm + "_ergot", (x - 2.2, 1.0, az + 2.6), (x + 2.2, 2.0, az + 3.1), "noir")


# teinte (1.50.3) : gains de luminance par hauteur (px, gain), calés par bandes sur la photo ; palettes propres à l'animal
GAINS = ((6.5, 0.470), (19.5, 0.569), (32.5, 0.979))
TEINTES = {}

def build():
    m = teinte.Modele(ID, gains=GAINS, remap=TEINTES)
    body = m.bone("body", m.root, (0, 19.0, 0))
    # ------------------------------------------------------------------ corps, bosse des épaules, soies
    m.rbox(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", c=2.0, axis="z", diag=False, pal="sanglier")
    # épaules hautes en gradins arrondis : la bosse du garrot domine, le dos descend ensuite vers la selle et la croupe
    m.rbox(body, "corps_epaules", (-HW + 0.3, BACK - 0.6, -14.4), (HW - 0.3, BACK + 2.4, -5.6), "fur", c=1.6, axis="z", diag=False,
           pal="sanglier")
    # (la bosse reste sous les jambes du cavalier, tendues vers l'avant ; seul le garrot, devant elles, monte plus haut)
    m.rbox(body, "corps_bosse", (-HW + 1.2, BACK + 2.0, -13.8), (HW - 1.2, BACK + 3.4, -6.4), "fur", c=1.0, axis="z", diag=False,
           pal="sanglier")
    m.rbox(body, "corps_garrot", (-HW + 2.0, BACK + 3.0, -14.0), (HW - 2.0, BACK + 5.0, -10.8), "fur", c=1.2, axis="z", diag=False,
           pal="sanglier")
    m.rbox(body, "corps_bosse_pente", (-HW + 1.6, BACK + 0.6, -7.2), (HW - 1.6, BACK + 2.6, -4.6), "fur", c=0.9, axis="z", diag=False,
           pal="sanglier", rot=(-24, 0, 0), origin=(0, BACK + 1.6, -5.9))
    m.rbox(body, "corps_croupe", (-HW + 0.6, BACK - 0.8, 8.6), (HW - 0.6, BACK + 0.8, Z1), "fur", c=1.0, axis="z", diag=False,
           pal="sanglier")
    # crête de soies noires sur la bosse, plus hautes au sommet
    for i in range(8):
        z = -12.0 + i * 1.05
        h = 1.6 + 0.8 * (1 - abs(i - 2) / 5)
        y0 = BACK + 4.8 if z + 0.5 <= -10.8 else BACK + 3.2 - 0.25 * (z + 10.8)
        m.box(body, "soies", (-0.9, y0, z), (0.9, y0 + h, z + 1.0), "fur", pal="noir", rot=(-18, 0, 0))
    # ------------------------------------------------------------------ armure de flanc
    for s, k in SIDES:
        xin = s * HW
        PROF_AV = ((8.4, 29.6), (10.3, 27.0), (10.3, 14.6), (9.0, 12.4))  # plaque avant plus haute (épaule)
        PROF_AR = ((8.6, 27.6), (10.3, 25.4), (10.3, 14.6), (9.0, 12.4))
        arc_plates(m, body, "plaque_av_" + k, s, PROF_AV, Z0 + 1.0, -0.8, 1.3, "acier_riv", wrap=(40, 0), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.25)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF_AR, 4.2, Z1 + 0.6, 1.3, "acier_riv", wrap=(0, 40), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.25)
        arc_band(m, body, "plaque_bord_" + k, s, (10.45, 15.4), (10.45, 14.6), Z0 + 2.0, Z1 - 2.0, 0.4, "laiton")
        # entre les plaques : cuir et deux sangles bouclées
        arc_plates(m, body, "flanc_cuir_" + k, s, ((9.6, 26.8), (9.6, 15.0), (8.6, 13.2)), -1.0, 4.4, 0.9, "cuir")
        for zz in (0.2, 3.0):
            m.box(body, "sangle_" + k, (min(xin + s * 0.9, xin + s * 1.2), PB + 0.4, zz), (max(xin + s * 0.9, xin + s * 1.2), PT + 0.4, zz + 1.1),
                  "cuir", stitch=False)
            m.cbox(body, "sangle_boucle_" + k, (xin + s * 1.3, PB + 4.6, zz + 0.55), (0.3, 1.5, 1.6), "laiton")
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * 1.3, 20.6, -7.6), s, w=6.8, h=9.6, depth=1.5,
                 bars=2, frame="bronze")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.3, 20.0, 9.0), "x", s, r=4.6, teeth=8, depth=1.0)
        # petit évent de chaudière (vapeur), posé sur le haut de la plaque d'épaule
        m.octo(body, "event_" + k, (s * (HW - 0.6), 30.9, -6.6), "y", 0.9, 2.6, "bronze")
        m.marker(body, "smoke_%d" % (0 if s < 0 else 1), (s * (HW - 0.6), 32.3, -6.6))
    # arrière : plaque de croupe
    for s, k in SIDES:
        m.box(body, "croupe_plaque_" + k, (min(s * 1.5, s * (HW - 0.4)), BELLY + 3.0, Z1 - 0.1), (max(s * 1.5, s * (HW - 0.4)), BACK + 0.4, Z1 + 0.9),
              "acier_riv", rust=0.25, border=("bronze", 1))
    # ------------------------------------------------------------------ selle sur tapis empilés, rouleaux
    m.rbox(body, "tapis_1", (-HW + 0.2, BACK + 0.4, -6.0), (HW - 0.2, BACK + 1.8, 10.0), "cuir", c=1.4, axis="y", diag=False)
    m.rbox(body, "tapis_2", (-HW + 1.2, BACK + 1.8, -5.2), (HW - 1.2, BACK + 3.0, 9.0), "cuir_rouge", c=1.2, axis="y", diag=False)
    sb, seat_y, seat_z = saddle(m, body, BACK + 3.0, -4.6, 6.2, 11.0, pommel_h=4.4, cantle_h=3.6)
    bedroll(m, sb, (0, BACK + 4.9, 8.4), 13.0, 1.9, mat="cuir_rouge", straps="cuir")
    bedroll(m, sb, (0, BACK + 3.4, 11.0), 12.0, 1.6, mat="toile", straps="cuir")
    m.box(sb, "bidon", (-2.0, BACK + 0.9, 11.8), (2.0, BACK + 4.4, 13.4), "acier", rust=0.3)
    m.box(sb, "bidon_bouchon", (-0.8, BACK + 4.4, 12.2), (0.8, BACK + 5.2, 13.0), "laiton")
    for s, k in SIDES:
        m.box(sb, "tapis_pan_" + k, (min(s * (HW - 0.2), s * (HW + 0.9)), BACK - 3.0, -5.4), (max(s * (HW - 0.2), s * (HW + 0.9)), BACK + 1.8, -1.0),
              "cuir_rouge")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 17.0, Z0 - 1.6))
    # ------------------------------------------------------------------ cou (court, caché par la tête) et collier à clous
    # (construit à l'ancienne hauteur puis rehaussé de FR avec la tête : le bas du cou et du collier descend d'autant)
    neck = m.bone("neck", body, (0, 18.5, -13.0))
    m.rbox(neck, "cou", (-6.8, 16.6 - FR, -19.5), (6.8, 29.4, -13.0), "fur", c=1.4, axis="z", diag=False, pal="sanglier")
    m.box(neck, "collier", (-7.2, 16.8 - FR, -19.0), (7.2, 27.4, -17.4), "cuir")
    for i in range(7):
        y = 18.2 - FR + 0.4 + i * 2.0
        for s, k in SIDES:
            m.cbox(neck, "clou_" + k, (s * 6.2, y, -19.15), (0.8, 0.8, 0.4), "laiton")
    # ------------------------------------------------------------------ tête massive : crâne, joues, chanfrein, groin
    head = m.bone("head", neck, (0, 24.0, -17.5))
    m.rbox(head, "crane", (-7.0, 17.0, -29.0), (7.0, 28.6, -18.4), "fur", c=2.4, axis="z", pal="sanglier")  # tête ronde
    m.box(head, "nuque", (-6.6, 26.0, -20.2), (6.6, 28.0, -18.4), "fur", pal="sanglier")
    m.rbox(head, "joue", (-7.8, 14.8, -28.4), (7.8, 22.4, -19.0), "fur", c=1.8, axis="z", pal="sanglier")
    m.rbox(head, "chanfrein", (-5.4, 13.4, -36.6), (5.4, 19.4, -28.4), "fur", c=1.2, axis="z", diag=False, pal="sanglier")
    m.rbox(head, "machoire", (-6.0, 9.6, -36.0), (6.0, 15.6, -24.6), "fur", c=1.2, axis="z", diag=False, pal="sanglier", bias=0.2)
    m.box(head, "levre", (-6.2, 11.4, -36.1), (6.2, 11.8, -23.4), "noir")
    m.rbox(head, "groin", (-5.2, 7.8, -41.4), (5.2, 15.4, -36.0), "fur", c=1.4, axis="z", pal="sanglier_groin", cell=2)
    m.rbox(head, "groin_disque", (-4.4, 8.6, -41.9), (4.4, 14.6, -41.2), "fur", c=1.2, axis="z", pal="groin_rose", cell=2)  # disque rose
    for x in (-1.9, 1.9):  # deux narines
        m.box(head, "narine", (x - 0.9, 10.0, -42.05), (x + 0.9, 12.8, -41.8), "noir")
    # visière du casque, presque droite, posée devant le crâne
    m.box(head, "casque_visiere", (-3.4, 19.6, -34.0), (3.4, 26.4, -32.0), "acier_riv", rust=0.18, pal="acier_clair",
          border=("laiton", 1), rivet_step=4)
    m.cbox(head, "casque_visiere_haut", (0, 26.6, -32.6), (6.6, 1.6, 2.0), "acier", rot=(-35, 0, 0), rust=0.15, hl=1.1)
    m.box(head, "glow_visiere", (-2.4, 23.0, -34.3), (2.4, 24.2, -33.9), "lueur_grille")
    m.box(head, "visiere_fente_cadre", (-2.9, 24.2, -34.4), (2.9, 24.7, -33.8), "laiton")
    m.box(head, "visiere_fente_cadre", (-2.9, 22.5, -34.4), (2.9, 23.0, -33.8), "laiton")
    for s, k in SIDES:  # pans de la visière qui tournent vers l'arrière (plaque bombée)
        m.cbox(head, "casque_visiere_pan_" + k, (s * 4.9, 23.0, -32.6), (3.2, 6.6, 2.0), "acier_riv", rot=(0, s * 35, 0), rust=0.18,
               border=("acier_sombre", 1), rivet_step=4)
        # arcade au-dessus de l'œil
        m.box(head, "arcade_" + k, (min(s * 6.9, s * 8.3), 20.6, -28.2), (max(s * 6.9, s * 8.3), 21.7, -24.6), "fur", pal="sanglier",
              bias=0.15)
    # ------------------------------------------------------------------ plaque du casque (construite à plat puis basculée)
    TOP, ZR, LONG = 31.4, -18.2, 16.46
    n0 = len(m.elements)
    m.box(head, "casque", (-4.2, TOP - 2.2, ZR - LONG), (4.2, TOP, ZR + 0.6), "acier_riv", rust=0.18, pal="acier_clair",
          border=("laiton", 1), rivet_step=6)  # plaque frontale gris clair à cadre doré
    for s, k in SIDES:
        arc_band(m, head, "casque_pan_" + k, s, (4.1, TOP), (7.9, TOP - 2.0), ZR - LONG + 0.6, ZR + 0.6, 2.0, "acier_riv", rust=0.18,
                 border=("acier_sombre", 1), rivet_step=6)
    m.box(head, "casque_dessous", (-7.0, TOP - 6.4, ZR - 14.8), (7.0, TOP - 2.2, ZR - 2.8), "fur", pal="sanglier")
    m.box(head, "casque_arriere", (-7.9, TOP, ZR - 1.8), (7.9, TOP + 0.7, ZR + 0.6), "acier_sombre", rust=0.3)
    for s, k in SIDES:
        m.box(head, "casque_jupe_" + k, (min(s * 7.1, s * 7.9), TOP - 5.8, ZR - 14.8), (max(s * 7.1, s * 7.9), TOP - 2.0, ZR - 4.8),
              "acier", rust=0.25, border=("acier_sombre", 1))
    # lucarne de la chaudière de tête (glow_0), cadre de laiton
    zc = ZR - 9.6
    g0 = m.bone("glow_0", head, (0, TOP + 0.2, zc))
    m.box(g0, "glow_front", (-1.6, TOP - 0.05, zc - 2.2), (1.6, TOP + 0.4, zc + 2.2), "lueur")
    for (a, b) in (((-2.4, TOP - 0.2, zc - 3.0), (2.4, TOP + 0.7, zc - 2.2)), ((-2.4, TOP - 0.2, zc + 2.2), (2.4, TOP + 0.7, zc + 3.0)),
                   ((-2.4, TOP - 0.2, zc - 2.2), (-1.6, TOP + 0.7, zc + 2.2)), ((1.6, TOP - 0.2, zc - 2.2), (2.4, TOP + 0.7, zc + 2.2))):
        m.box(head, "lucarne_cadre", a, b, "laiton")
    m.box(head, "lucarne_barre", (-0.3, TOP + 0.2, zc - 2.2), (0.3, TOP + 0.6, zc + 2.2), "fer")
    tilt, about = (-13.0, 0, 0), (0, TOP, ZR)
    m.rotate_elems(m.elements[n0:], tilt, about)
    g0.pivot = list(montlib.rot_bb(tilt) @ (np.asarray(g0.pivot) - about) + about)
    # ------------------------------------------------------------------ défenses en L, yeux sous le casque, oreilles
    for s, k in SIDES:
        T = [(s * 4.8, 10.6, -37.4), (s * 7.6, 9.6, -38.8), (s * 9.8, 11.4, -40.2), (s * 10.4, 15.2, -40.6),
             (s * 9.6, 19.0, -39.6)]  # arc qui remonte
        for n_ in range(4):  # défense courbe en quatre tronçons tournés, de plus en plus fins (plus courte : photo)
            m.beam(head, "defense_" + k, T[n_], T[n_ + 1], 3.1 - 0.38 * n_, "ivoire_blanc", extra=0.5)
        eye(m, head, "glow_eye_" + k, (s * 7.7, 19.4, -26.4), s, size=(2.4, 2.4), frame=None)
        # oreilles plus basses, couchées vers l'extérieur sous le bord du casque (photo)
        o = (s * 7.2, 27.0, -21.0)
        ear = m.bone("ear_" + k, head, o)
        r = (-10, -s * 22, s * 40)
        # grandes oreilles pointues : base large, deux étages qui s'affinent
        m.box(ear, "oreille_" + k, (s * 5.8, 25.6, -22.4), (s * 11.0, 31.6, -19.8), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_mi_" + k, (s * 6.6, 31.4, -22.0), (s * 10.2, 33.6, -20.2), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_pointe_" + k, (s * 7.4, 33.4, -21.6), (s * 9.4, 35.4, -20.6), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_creux_" + k, (s * 6.8, 26.4, -22.6), (s * 10.0, 33.0, -22.3), "fur", pal="groin_rose", rot=r, origin=o,
              bias=0.2)
        # rangée de clous dorés de la joue
        for i in range(4):
            m.cbox(head, "joue_clou_" + k, (s * 7.75, 18.6 - i * 0.9, -23.6 + i * 1.2), (0.4, 0.8, 0.8), "laiton")
    # tête plus ronde et plus courte (silhouette de la photo) : raccourcie en z autour de la nuque, groin plus près du corps
    squash_z(m, head, 0.66, -18.4)
    m.translate_bone(head, (0, 2.0, 0))
    m.scale_bone(head, 1.17)  # tête plus grosse (photo)
    m.translate_bone(head, (0, -0.8, 0.5))
    m.translate_bone(neck, (0, FR, 0))
    # ------------------------------------------------------------------ pattes épaisses, sabots fendus
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, -LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
    # ------------------------------------------------------------------ queue en tire-bouchon
    t1 = m.bone("tail", body, (0, 23.6, Z1 + 0.9))
    m.beam(t1, "queue_1", (0, 23.6, Z1 + 0.7), (0, 21.2, Z1 + 2.4), (1.4, 1.4), "fur", pal="sanglier", extra=0.4)
    t2 = m.bone("tail_2", t1, (0, 21.4, Z1 + 2.3))
    m.beam(t2, "queue_2", (0, 21.4, Z1 + 2.3), (0, 18.6, Z1 + 2.8), (1.3, 1.3), "fur", pal="sanglier", extra=0.4)
    t3 = m.bone("tail_3", t2, (0, 18.8, Z1 + 2.8))
    m.beam(t3, "queue_3", (0, 18.8, Z1 + 2.8), (0, 16.4, Z1 + 2.6), (1.8, 1.6), "fur", pal="noir")
    for e in m.elements:  # couleurs franches, hors calage par bandes
        if e.name.startswith(("groin", "narine", "defense")):
            e.opts["gain_fixe"] = 1.0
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
