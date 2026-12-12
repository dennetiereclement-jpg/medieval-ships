"""Ours mécanique (ours_mecanique, 1.50.0, équipe A1 ; forme reprise en 1.50.3 par l'équipe V1) : planche de référence, case 4.

Ours brun massif, plus grand que le cheval ; grosse tête ronde aux joues larges, museau fauve à truffe noire, petites
oreilles rondes, yeux sombres à reflet blanc (ils ne luisent pas sur la planche), sangle de cuir et boucle de laiton sur
le crâne ; plaque avant à chaudière (trois fentes orange) et plaque basse à cartouche doré ; plaque arrière à grand
engrenage doré ; planches et caisses empilées sur le dos, selle au milieu ; pattes épaisses et courtes, griffes claires ;
fourrure à deux tons, dos plus sombre.

1.50.3 (V1) : silhouette calée sur la photo (rond_v1.py, IoU des masques sous l'angle des planches) : tête plus courte,
plus haute et plus grosse, juste au-dessus des pattes avant ; corps en masses elliptiques (tranches étagées, bouts en
dôme), bosse aux épaules, cuisses rondes ; pattes en tronçons coniques. Poses propres : pivot du cou au cœur de la nuque
et pivot de la tête plus haut (levées, elles ne reculent plus dans la pile avant), bosse et pile avant arrêtées devant les
jambes du cavalier, pattes avant en ellipse qui ne se croisent plus. Passe 2 : tête plus grosse et plus ronde (plus large
et plus haute), grosses oreilles rondes, museau beige proéminent ; fourrure brun chaud à deux tons nets peu bruitée (dos,
flancs et tête brun moyen, ventre et pattes sombres) ; griffes courtes ivoire sous la patte ; plaques d'acier gris clair.
Passe 3 : tête bien plus grosse et plus large (bloc arrondi brun caramel clair, crâne franc à faces larges), portée bas
et en avant, dessus du crâne au niveau du garrot ; petites oreilles rondes aux coins du haut, petits yeux noirs, museau
beige avancé à truffe noire au bout ; plus de capuche sombre (cou et poitrail clairs, sangle de tête réduite au dessus,
chanfreins hauts des masses texturés comme des dessus : rond_v1.prisme) ; garrot relevé (bosse, plaque avant, chaudière
et pile avant) plus haut que la croupe ; corps plus large, ventre et flancs descendus (plaques basses prolongées) ;
pattes très épaisses (avant en ellipse longue, plus écartées), larges pattes plus claires, griffes ivoire ; caisses de
cuir sanglées et caisse de bois sur le dos à la place des rouleaux. La demi-largeur maximale (chaudière) reste celle de la
passe 2 pour l'attelage double de la diligence.
Repères : hitch_0 inchangé, seat_0 inchangé.
"""
import numpy as np

import montlib
from pieces import SIDES, arc_plates, saddle
from rond_v1 import masse, prisme, troncon

ID = "ours_mecanique"

TOP = 31.0           # dessus du dos sous la selle (tapis de 31,0 à 32,2, siège à 35,0 comme avant)
BELLY = 10.8         # ventre et flancs descendus : pattes plus courtes à l'œil
HW = 10.8            # corps plus large que haut
Z0, Z1 = -19.2, 19.8
LEG_X, LEG_XB = 7.6, 7.0     # pattes avant plus écartées ; arrière sous la boîte à roue dentée
KH, DYH, DZH = (1.5, 1.14, 1.08), 1.2, -0.6   # tête : agrandie (x, y, z) autour de HEAD_ABOUT puis montée
HEAD_ABOUT = (0, 23.0, -24.6)
LEG_ZF, LEG_ZB = -16.8, 12.4
LEG_Y, KNEE = 13.0, 6.4
NECK = (0, 26.0, -21.0)        # pivot du cou au cœur de la nuque (la tête levée ne recule plus dans la pile avant)
MUZ = 0.0                      # avancée du museau (z)
FELL = 1.35                    # patte avant : rayon en z / rayon en x
PILE_AV, PILE_AR = 7.0, 2.0            # hauteur de la caisse de cuir avant, de la caisse de bois arrière
BOSSE = 2.4                    # garrot relevé (bosse, plaque avant et pile avant) : plus haut que la croupe

# fourrure à deux tons nets et peu bruitée (paliers serrés) : dos, flancs et tête brun chaud moyen ; ventre et pattes plus
# sombres ; museau beige clair
montlib.PAL.update({
    "ours_v1": ["#bc8a52", "#b4834d", "#ab7c47", "#a27542", "#986e3c"],
    "ours_v1_sombre": ["#7c5939", "#755435", "#6d4e31", "#66492d", "#5e4329"],
    "ours_v1_museau": ["#e6ca9d", "#dfc395", "#d8bb8d", "#d0b385", "#c8ab7d"],
})
CLAIR = dict(pal="ours_v1", bias=-0.06, cell=3, grad=0.5)
SOMBRE = dict(pal="ours_v1_sombre", bias=-0.04, cell=3, grad=0.5)
FUR, DOS, PATTE = CLAIR, CLAIR, SOMBRE
TETE = dict(CLAIR, bias=-0.16)   # tête brun caramel clair


def fourrure(elems, y_dos, dens=None, bas=SOMBRE, haut=CLAIR):
    """Deux tons : les cubes dont le centre est au-dessus de y_dos prennent haut (brun moyen), les autres bas (sombre)."""
    for e in elems:
        cy = (e.frm[1] + e.to[1]) / 2
        e.opts.update(haut if cy > y_dos else bas)
        e.opts["face_opts"] = {"up": dict(haut if cy > y_dos else bas, bias=0.08)}
        if dens:
            e.opts["dens"] = dens
    return elems


def patte(m, body, nm, s, z, front):
    """Patte épaisse : os nm (épaule ou hanche) et nm_low (genou) aux pivots de toujours. Haut en tronçon conique (épaule
    ronde devant, cuisse en ellipse derrière), bas conique incliné, patte large aux coins abattus, quatre griffes claires."""
    x = s * (LEG_X if front else LEG_XB)
    b = m.bone(nm, body, (x, LEG_Y, z))
    if front:
        fourrure(troncon(m, b, nm + "_haut", (x, 15.4, z + 0.4), (x, 6.6, z - 0.2), 6.6, 6.2, "fur", n=2, sec=8, ell=FELL), 99, dens=0.7,
                 bas=PATTE)
        kz, az = z - 0.2, z - 0.6
    else:
        fourrure(masse(m, b, nm + "_cuisse", (x + s * 0.2, 14.4, z - 1.8), (5.9, 7.0, 8.4), "fur", sec=8, bouts=(0.35, 0.35),
                       sec_bout=(2,), echelons=((1.0, 0.72),)), 99, dens=0.6, bas=PATTE)
        fourrure(troncon(m, b, nm + "_jambe", (x, 11.5, z + 0.8), (x, 6.6, z + 0.6), 6.4, 6.1, "fur", n=1, sec=8, ell=1.1), 99, dens=0.7, bas=PATTE)
        kz, az = z + 0.6, z - 0.2
    lo = m.bone(nm + "_low", b, (x, KNEE, z))
    fourrure(troncon(m, lo, nm + "_bas", (x, 7.4, kz), (x, 2.6, az), 6.4, 6.1, "fur", n=2, sec=8, ell=FELL if front else 1.1), 99, dens=0.7,
             bas=PATTE)
    # patte : coins abattus vus de dessus et de face, plus sombre
    pz = az - 0.9
    for e in m.rbox(lo, nm + "_pied", (x - 6.0, 0.0, pz - 7.0), (x + 6.0, 4.0, pz + 6.2), "fur", c=1.5, axis="y", diag=False):
        e.opts.update(pal="ours_v1", bias=0.16, cell=3, grad=0.5, dens=0.8)   # larges pattes plus claires que la jambe
    m.rbox(lo, nm + "_pied_dessus", (x - 5.2, 3.8, pz - 6.2), (x + 5.2, 4.8, pz + 5.4), "fur", c=1.4, axis="y", diag=False,
           pal="ours_v1", bias=0.06, cell=3, grad=0.5)
    for k in range(4):
        cx = x - 4.2 + 2.8 * k
        m.box(lo, nm + "_griffe", (cx - 0.6, 0.0, pz - 7.7), (cx + 0.6, 1.0, pz - 6.4), "ivoire_blanc")   # courtes, claires
    return b, lo


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 20.4, 0))
    # ------------------------------------------------------------------ corps : masses en ellipse
    cy = (BELLY + TOP) / 2
    fourrure(masse(m, body, "corps", (0, cy, (Z0 + Z1) / 2), (HW, (TOP - BELLY) / 2, (Z1 - Z0) / 2), "fur", sec=12,
                   bouts=(0.16, 0.26)), BELLY + 4.5, dens=0.4)
    # bosse des épaules, devant la selle ; poitrail bombé ; croupe ronde
    fourrure(masse(m, body, "corps_bosse", (0, 29.4 + BOSSE, -16.2), (9.4, 5.6, 4.8), "fur", sec=12, bouts=(0.35, 0.5)), 0, dens=0.6)
    fourrure(masse(m, body, "corps_poitrail", (0, 20.6, Z0 + 1.4), (8.8, 8.0, 2.6), "fur", sec=8, bouts=(0.5, 0.0),
                   sec_bout=(2,), echelons=((1.0, 0.75),)), 16.0, dens=0.6)
    m.box(body, "corps_ventre", (-HW + 2.4, BELLY - 0.8, -12.0), (HW - 2.4, BELLY + 0.4, 12.0), "fur", **SOMBRE)
    # ------------------------------------------------------------------ armure de flanc (plaques courbées)
    for s, k in SIDES:
        xin = s * (HW + 1.6)   # plaques un peu moins décollées : paire de la diligence comme avant
        arc_plates(m, body, "plaque_av_" + k, s, ((10.8, 35.4 + BOSSE), (12.4, 33.0 + BOSSE), (12.4, 21.2)), Z0 - 0.6, -2.2, 1.4, "acier_riv",
                   wrap=(40, 0), end_len=2.6, border=("bronze", 1), pal="acier_clair", rust=0.18, tone=2, rivet_step=5)
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin, 27.8 + BOSSE / 2, -11.0), s, w=7.6, h=9.6, depth=1.2, bars=2, frame="bronze")
        arc_plates(m, body, "plaque_basse_" + k, s, ((12.3, 21.4), (12.3, 15.0), (11.2, 12.4)), Z0 - 0.4, -5.4, 1.3, "acier_riv",
                   wrap=(40, 0), end_len=2.4, pal="acier_clair", rust=0.18, tone=2, border=("acier_sombre", 1), rivet_step=4)
        m.box(body, "cartouche_" + k, (min(xin - s * 0.1, xin + s * 0.3), 17.6, -15.0), (max(xin - s * 0.1, xin + s * 0.3), 20.0, -9.4),
              "laiton")
        m.box(body, "cartouche_c_" + k, (min(xin + s * 0.3, xin + s * 0.5), 18.3, -13.8), (max(xin + s * 0.3, xin + s * 0.5), 19.3, -10.6),
              "bronze")
        # plaque arrière en gradins : le bas déborde plus loin vers l'arrière que le haut (bord arrière penché)
        for prof, z1 in ((((10.6, 33.4), (12.4, 31.0)), Z1 - 1.0), (((12.4, 31.0), (12.4, 19.6)), Z1 - 0.2),
                         (((12.4, 19.6), (12.4, 15.6), (11.2, 13.2)), Z1 + 0.8)):
            arc_plates(m, body, "plaque_ar_" + k, s, prof, 3.6, z1, 1.4, "acier_riv", wrap=(0, 40), end_len=2.6, border=("bronze", 1),
                       pal="acier_clair", rust=0.18, tone=2, rivet_step=5)
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin, 24.8, 11.4), "x", s, r=5.3, teeth=8, depth=0.9)
        # entre les plaques : cuir, deux sangles à boucles
        m.box(body, "flanc_cuir_" + k, (min(s * (HW + 0.6), s * (HW + 1.4)), 14.6, -2.6), (max(s * (HW + 0.6), s * (HW + 1.4)), 30.2, 4.0),
              "cuir")
        for zz in (-1.6, 1.8):
            m.box(body, "sangle_" + k, (min(s * (HW + 1.4), s * (HW + 1.7)), BELLY + 0.4, zz), (max(s * (HW + 1.4), s * (HW + 1.7)), TOP + 0.4,
                                                                                             zz + 0.9), "cuir", stitch=False)
            m.cbox(body, "boucle_" + k, (s * (HW + 1.85), 23.6, zz + 0.45), (0.3, 1.8, 1.6), "laiton")
    m.box(body, "sangle_ventre", (-HW + 2.6, BELLY - 1.2, -1.6), (HW - 2.6, BELLY - 0.5, 2.7), "cuir", stitch=False)
    # ------------------------------------------------------------------ dos : tapis, selle commune, planches et caisses
    m.rbox(body, "tapis", (-HW + 0.4, TOP - 0.2, -17.0), (HW - 0.4, TOP + 1.2, 17.6), "cuir", c=1.6, axis="y", diag=False, dens=0.5)
    sb, seat_y, seat_z = saddle(m, body, TOP + 1.2, -5.6, 5.4, 12.0, pommel_h=3.8, cantle_h=3.4)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW - 0.2), s * (HW + 0.6)), TOP - 4.6, -4.6), (max(s * (HW - 0.2), s * (HW + 0.6)), TOP + 1.3, 4.4),
               "cuir_rouge", c=1.3, axis="x", diag=False)
    # pile avant, sur la bosse : deux planches, une caisse de cuir sanglée, une planche
    yb = 35.0 + BOSSE
    m.rbox(sb, "planche", (-10.4, yb, -18.6), (10.4, yb + 1.8, -12.4), "bois", c=0.5, axis="x", diag=False, pal="bois_clair", dir="h",
           dens=0.7)
    m.rbox(sb, "planche", (-9.6, yb + 1.8, -17.8), (9.6, yb + 3.6, -12.8), "bois", c=0.5, axis="x", diag=False, dir="h", dens=0.7)
    for x in (-4.6, 4.6):
        m.box(sb, "planche_sangle", (x - 0.7, yb - 0.2, -18.6), (x + 0.7, yb + 3.7, -13.0), "cuir", stitch=False)
    m.rbox(sb, "caisse", (-8.2, yb + 3.6, -17.2), (8.2, yb + PILE_AV, -9.6), "cuir", c=0.6, axis="x", diag=False, dens=0.6)
    for x in (-4.4, 4.4):
        m.box(sb, "caisse_sangle", (x - 0.45, yb + 3.5, -17.4), (x + 0.45, yb + PILE_AV + 0.15, -9.45), "laiton")
    # pile arrière : planche, caisse de cuir sanglée, caisse de bois, bidon d'acier
    m.rbox(sb, "planche", (-10.4, TOP + 1.2, 6.0), (10.4, TOP + 3.0, 16.6), "bois", c=0.5, axis="x", diag=False, pal="bois_clair",
           dir="h", dens=0.7)
    m.rbox(sb, "caisse", (-8.6, TOP + 3.0, 6.6), (8.6, TOP + 7.2, 15.8), "cuir", c=0.7, axis="x", diag=False, dens=0.6)
    for x in (-4.6, 4.6):
        m.box(sb, "caisse_sangle", (x - 0.45, TOP + 2.9, 6.45), (x + 0.45, TOP + 7.35, 15.95), "laiton")
    m.rbox(sb, "caisse_bois", (-6.8, TOP + 7.2, 7.6), (4.4, TOP + 7.2 + PILE_AR, 13.6), "bois", c=0.5, axis="x", diag=False,
           pal="bois_clair", dir="h", dens=0.7)
    m.box(sb, "caisse_bois_cercle", (-6.95, TOP + 7.1, 10.2), (4.55, TOP + 7.35 + PILE_AR, 11.0), "fer")
    m.octo(sb, "bidon", (6.8, TOP + 8.8, 11.2), "y", 1.6, 3.2, "acier", rust=0.3)
    m.octo(sb, "bidon_bouchon", (6.8, TOP + 10.8, 11.2), "y", 0.7, 0.8, "laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 20.4, -21.0))
    # ------------------------------------------------------------------ cou court et massif
    neck = m.bone("neck", body, NECK)
    fourrure(masse(m, neck, "cou", (0, 24.0, -21.6), (8.0, 7.0, 3.8), "fur", sec=12, bouts=(0.0, 0.0)), 0, dens=0.6)
    # ------------------------------------------------------------------ tête ronde, joues larges, museau fauve
    head = m.bone("head", neck, (0, 26.0, -24.6))   # pivot haut : levée, la tête recule peu
    HC = np.array([0.0, 27.0, -29.2])     # centre du crâne
    HA = (8.6, 7.8, 6.2)                  # demi-dimensions du crâne
    for e in fourrure(masse(m, head, "crane", HC, HA, "fur", sec=8, bouts=(0.12, 0.28)), 0, dens=0.7, haut=TETE):   # bloc franc
        e.opts["face_opts"]["up"]["bias"] = -0.16   # dessus du crâne aussi clair que les joues
    zf = HC[2] - HA[2] * (1 - 0.12) - HA[2] * 0.12 * 0.55   # face avant de la première tranche du dôme
    for s, k in SIDES:
        fourrure(masse(m, head, "bajoue_" + k, (s * 5.0, 22.6, -30.0), (3.4, 4.6, 4.8), "fur", sec=8, bouts=(0.3, 0.3),
                       sec_bout=(2,), echelons=((1.0, 0.7),)), 0, haut=TETE)
    # front bombé au-dessus des yeux
    fourrure(prisme(m, head, "front", (0, 31.4, zf + 0.6), 6.4, 2.6, 1.6, "fur", sec=8), 0, haut=TETE)
    # museau : bloc en ellipse plus clair, chanfrein, truffe noire, bouche, mâchoire
    MC = np.array([0.0, 20.2, -36.2 - MUZ / 2])
    for e in masse(m, head, "museau", MC, (5.0, 4.4, 4.2 + MUZ / 2), "fur", sec=8, bouts=(0.3, 0.0), sec_bout=(2,), echelons=((1.0, 0.72),)):
        e.opts.update(pal="ours_v1_museau", cell=3, bias=-0.1, grad=0.4)
    for e in prisme(m, head, "museau_chanfrein", (0, 24.8, -34.4 - MUZ / 2), 3.4, 1.0, 4.6 + MUZ, "fur", sec=2):
        e.opts.update(pal="ours_v1_museau", bias=0.0, grad=0.4)
    m.rbox(head, "truffe", (-3.0, 21.6, -40.9 - MUZ), (3.0, 24.8, -38.7 - MUZ), "noir", c=0.7, axis="z", diag=False)   # au bout
    m.box(head, "bouche", (-3.8, 17.8, -40.0 - MUZ), (3.8, 18.2, -36.0 - MUZ), "noir")
    for e in masse(m, head, "machoire", (0, 16.8, -34.8 - MUZ / 2), (4.3, 1.7, 4.6 + MUZ / 2), "fur", sec=2, bouts=(0.3, 0.0), sec_bout=(2,),
                   echelons=((1.0, 0.7),)):
        e.opts.update(pal="ours_v1_museau", bias=0.2, grad=0.4)
    # yeux sombres à reflet blanc (ne luisent pas), sourcils
    for s, k in SIDES:
        m.box(head, "oeil_" + k, (min(s * 3.2, s * 5.2), 26.6, zf - 0.3), (max(s * 3.2, s * 5.2), 28.6, zf + 0.2), "oeil_sombre")
        m.box(head, "oeil_reflet_" + k, (min(s * 3.6, s * 4.4), 27.6, zf - 0.45), (max(s * 3.6, s * 4.4), 28.4, zf - 0.25), "ivoire")
        m.box(head, "sourcil_" + k, (min(s * 2.4, s * 6.2), 28.6, zf - 0.6), (max(s * 2.4, s * 6.2), 29.6, zf + 1.4), "fur",
              **dict(CLAIR, bias=0.22))
    # courte sangle de cuir sur le dessus du crâne (plus de bandes sombres sur les joues), boucle de laiton
    for s, k in SIDES:
        arc_plates(m, head, "sangle_tete_" + k, s, ((0.1, 35.05), (4.4, 34.2), (7.0, 32.0)), -29.4, -27.0,
                   0.4, "cuir", stitch=False)
    m.box(head, "boucle_tete", (-2.0, 34.8, -29.8), (2.0, 35.6, -26.6), "laiton")
    m.box(head, "boucle_tete_c", (-0.9, 35.4, -28.8), (0.9, 35.8, -27.6), "fer")
    # petites oreilles rondes aux coins du haut du crâne, intérieur sombre
    for s, k in SIDES:
        o = (s * 6.6, 33.0, -25.4)
        ear = m.bone("ear_" + k, head, o)
        m.rbox(ear, "oreille_" + k, (s * 6.6 - 2.1, 32.4, -26.2), (s * 6.6 + 2.1, 36.4, -24.6), "fur", c=0.9, axis="z",
               diag=False, **TETE)
        m.box(ear, "oreille_creux_" + k, (s * 6.6 - 1.1, 33.3, -26.4), (s * 6.6 + 1.1, 35.6, -26.2), "fur", **SOMBRE)
    m.scale_bone(head, np.array(KH), about=HEAD_ABOUT)
    m.translate_bone(head, (0, DYH, DZH))
    for e in neck.children:  # cubes du cou seuls (la tête a déjà monté)
        if not isinstance(e, montlib.Bone):
            for a_ in ("frm", "to", "origin"):
                v = getattr(e, a_)
                v[1] += DYH * 0.6
    # ------------------------------------------------------------------ petite queue ronde
    t1 = m.bone("tail", body, (0, 24.0, Z1 - 0.6))
    fourrure(masse(m, t1, "queue", (0, 23.4, Z1 + 0.4), (2.0, 1.9, 1.6), "fur", sec=8, bouts=(0.0, 0.4), sec_bout=(2,),
                   echelons=((1.0, 0.65),), rot=(-20, 0, 0)), 0)
    # ------------------------------------------------------------------ pattes épaisses, griffes claires
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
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
