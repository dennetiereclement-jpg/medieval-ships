"""Loup à vapeur (loup_vapeur, 1.50.0, équipe A1 ; forme reprise en 1.50.3 par l'équipe V1) : planche de référence, case 3.

Loup gris et blanc à taches, yeux turquoise lumineux, grosse collerette de fourrure grise autour du cou et des épaules ;
harnais de cuir bordé de laiton : jauge turquoise dans une bague dentée dorée au flanc avant, engrenage doré au flanc
arrière ; selle, réservoir de bois roulé ; à l'arrière de la selle, deux petites cheminées à tronçon orange lumineux et
chapeau turquoise ; museau long et pointu ; queue touffue tombante, pattes blanches.

1.50.3 (V1) : silhouette calée sur la photo (rond_v1.py, IoU des masques sous l'angle des planches) : tête plus haute et
plus grosse sous une collerette en mèches qui monte au-dessus d'elle, corps en masses elliptiques plus fin vers l'arrière,
queue qui tombe au lieu de filer à l'horizontale, pattes en tronçons coniques. Poses propres : la collerette s'arrête
devant les jambes du cavalier, crête étroite entre ses jambes, queue qui se rentre sans traverser les cuisses (pivots de
tail_2, tail_3 et des hanches déplacés). Passe 2 : collerette lisse en trois rangs réguliers de touffes arrondies qui se
recouvrent (touffe_ronde), pelage gris doux peu bruité à dos plus sombre, poitrail et bas blancs, museau crème à truffe
noire, oreilles pointues dressées. Repères : seat_0 et hitch_0 inchangés.
"""
import math

import numpy as np

import montlib
from pieces import SIDES, arc_band, arc_plates, bedroll, saddle
from rond_v1 import masse, prisme, touffe_ronde, troncon, tuft

ID = "loup_vapeur"

BACK = 25.4          # dessus du dos sous la selle (siège à 29,0 comme avant)
CY = 19.0            # axe du corps
HW, HH = 6.6, 6.6    # demi-largeur, demi-hauteur du corps
Z0, Z1 = -14.0, 14.4
LEG_ZF, LEG_ZB = -12.0, 9.8
KH, PH, DH = 1.2, -5.0, (0.0, -1.0, 2.2)   # tête : agrandie, nez baissé, reculée
LEG_Y, LEG_X, KNEE = 13.0, 4.0, 6.4
CC = (0, 24.6)         # axe de la collerette (y)
BETA = 26.0            # inclinaison des touffes vers l'extérieur (degrés)
# rangs de la collerette, de l'avant vers l'arrière : (z, demi-largeur, demi-hauteur, longueur, angles depuis le dessus)
COLLERETTE = ((-19.6, 8.0, 6.2, 5.0, (-100, -66, -33, 0, 33, 66, 100)),
              (-17.2, 8.6, 7.2, 5.0, (-84, -50, -16, 16, 50, 84)),
              (-14.8, 8.8, 7.4, 3.8, (-96, -64, -32, 0, 32, 64, 96)))
TB = (2.4, 2.2)        # demi-section du bout de la queue
ML = 6.0               # le museau dépasse du front de ML
FELL = 1.5             # ellipse des pattes avant (profondeur / largeur)
CRETE = ((-7.0, 5.6), (-5.4, 4.2))   # crête du dos : (z de la base, longueur)
TAIL = ((0, 23.6, Z1 + 0.2), (0, 23.0, Z1 + 4.6), (0, 18.8, Z1 + 6.6), (0, 15.0, Z1 + 6.8))   # pivots tail, tail_2, tail_3, bout

# pelage gris doux et peu bruité (paliers serrés, sans taches) : gris moyen, dos plus sombre, poitrail, ventre et bas des
# pattes blancs, museau crème
montlib.PAL.update({
    "loup_v1": ["#cfcdc7", "#c7c5bf", "#bfbdb7", "#b7b5af", "#afada7"],
    "loup_v1_dos": ["#93908a", "#8b8882", "#83807a", "#7b7873", "#73706b"],
    "loup_v1_blanc": ["#f3f2ed", "#edece6", "#e6e5df", "#dfddd7", "#d8d6cf"],
    "loup_v1_creme": ["#f2ebdb", "#ebe3d1", "#e3dac6", "#dbd1bb", "#d2c8b0"],
})
FUR = {"pal": "loup_v1", "cell": 3, "bias": -0.04, "grad": 0.5}
FUR_CLAIR = {"pal": "loup_v1_blanc", "cell": 3, "bias": -0.04, "grad": 0.4}
FUR_SOMBRE = {"pal": "loup_v1_dos", "cell": 3, "bias": -0.04, "grad": 0.5}


def fur(m, bone, name, frm, to, clair=False, **kw):
    o = dict(FUR_CLAIR if clair else FUR)
    o.update(kw)
    return m.box(bone, name, frm, to, "fur", **o)


def poil(elems, y_dos=None, dens=None, base=FUR, dos=FUR_SOMBRE):
    """Fourrure des masses : gris taché, dos plus sombre au-dessus de y_dos, ventre et dessous clairs."""
    for e in elems:
        cy = (e.frm[1] + e.to[1]) / 2
        e.opts.update(dos if (y_dos is not None and cy > y_dos) else base)
        if dens:
            e.opts["dens"] = dens
    return elems


def ell(a, b, cy, t):
    """Point de l'ellipse (a, b) centrée en cy, à l'angle t (degrés), côté droit."""
    return (a * math.cos(math.radians(t)), cy + b * math.sin(math.radians(t)))


def patte(m, body, nm, s, z, front):
    """Patte longue : os nm (épaule ou hanche) et nm_low (genou). Haut conique incliné (épaule ou cuisse ronde), bas fin et
    blanc, pied aux coins abattus, quatre griffes claires."""
    x = s * LEG_X
    b = m.bone(nm, body, (x, LEG_Y, z))
    if front:
        poil(troncon(m, b, nm + "_haut", (x, 15.4, z + 0.8), (x, 6.8, z), 3.5, 2.9, "fur", n=2, sec=8, ell=FELL), dens=0.8)
        kz, az = z - 0.2, z - 0.8
    else:
        poil(masse(m, b, nm + "_cuisse", (x + s * 0.2, 15.0, z - 1.0), (3.4, 4.6, 5.6), "fur", sec=8, bouts=(0.35, 0.4),
                   sec_bout=(2,), echelons=((1.0, 0.7),)), dens=0.8)
        poil(troncon(m, b, nm + "_jambe", (x, 11.6, z + 0.8), (x, 6.8, z + 1.0), 3.0, 2.8, "fur", n=1), dens=0.8)
        kz, az = z + 1.2, z + 0.2
    lo = m.bone(nm + "_low", b, (x, KNEE, z))
    poil(troncon(m, lo, nm + "_bas", (x, 7.4, kz), (x, 1.8, az), 2.7, 2.4, "fur", n=2), base=FUR_CLAIR, dens=0.8)
    pz = az - 0.7
    for e in m.rbox(lo, nm + "_pied", (x - 3.1, 0.0, pz - 3.8), (x + 3.1, 2.4, pz + 3.4), "fur", c=0.9, axis="y", diag=False):
        e.opts.update(FUR_CLAIR)
    for k in range(4):
        cx = x - 2.25 + 1.5 * k
        m.box(lo, nm + "_griffe", (cx - 0.3, 0.0, pz - 4.6), (cx + 0.3, 0.8, pz - 3.7), "ivoire")
        if k in (1, 2):
            m.box(lo, nm + "_doigt", (cx + (0.75 if k == 1 else -0.75) - 0.15, 0.0, pz - 3.85), (cx + (0.75 if k == 1 else -0.75) + 0.15,
                                                                                              2.0, pz - 3.78), "noir")
    return b, lo


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 18.6, 0))
    # ------------------------------------------------------------------ corps en ellipse : poitrail profond, plus fin derrière
    poil(masse(m, body, "corps", (0, CY, (Z0 + Z1) / 2), (HW, HH, (Z1 - Z0) / 2), "fur", sec=12, bouts=(0.2, 0.36),
               echelons=((0.55, 0.82), (0.45, 0.55))), y_dos=CY + 3.5, dens=0.5)
    poil(masse(m, body, "corps_poitrail", (0, CY - 0.4, -8.4), (HW + 0.8, HH + 1.2, 6.4), "fur", sec=12, bouts=(0.4, 0.4)),
         y_dos=CY + 4.5, base=FUR_CLAIR, dens=0.6)
    poil(masse(m, body, "corps_ventre", (0, CY - 4.6, -1.0), (HW - 1.4, 2.6, 9.0), "fur", sec=8, bouts=(0.3, 0.3), sec_bout=(2,),
               echelons=((1.0, 0.7),)), base=FUR_CLAIR, dens=0.6)
    # ------------------------------------------------------------------ harnais : plastron, plaques de flanc courbées
    m.box(body, "plastron", (-3.2, CY - 4.6, -15.6), (3.2, CY + 0.6, -15.0), "laiton")
    m.box(body, "plastron_c", (-1.5, CY - 4.0, -15.9), (1.5, CY - 1.8, -15.5), "bronze")
    a, b_ = HW + 1.1, HH + 1.1
    PROF = [ell(a, b_, CY, t) for t in (68, 40, 12, -18, -40)]
    for s, k in SIDES:
        xin = s * (HW + 0.9)
        arc_plates(m, body, "plaque_av_" + k, s, PROF, -11.6, -0.6, 1.0, "cuir", wrap=(40, 0), end_len=2.2, stitch=True)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF, 1.4, 11.8, 1.0, "cuir", wrap=(0, 40), end_len=2.2, stitch=True)
        for (pa, pb) in ((ell(a + 0.15, b_ + 0.15, CY, -38), ell(a + 0.15, b_ + 0.15, CY, -42)),
                         (ell(a + 0.15, b_ + 0.15, CY, 70), ell(a + 0.15, b_ + 0.15, CY, 52))):  # liserés dorés
            arc_band(m, body, "plaque_bord_" + k, s, pa, pb, -11.2, 11.4, 0.4, "laiton")
        # coussin sombre derrière l'engrenage
        m.box(body, "coussin_" + k, (min(xin + s * 0.9, xin + s * 1.2), CY - 3.4, 3.0), (max(xin + s * 0.9, xin + s * 1.2), CY + 3.8, 11.0),
              "cuir", pal="noir", stitch=False)
        # entre les plaques : sangle et boucles de laiton
        m.box(body, "sangle_" + k, (min(xin, xin + s * 1.1), CY - 5.2, -0.6), (max(xin, xin + s * 1.1), CY + 5.4, 1.4), "cuir",
              stitch=False)
        for y in (CY - 2.8, CY + 2.2):
            m.cbox(body, "boucle_" + k, (xin + s * 1.25, y, 0.4), (0.4, 1.8, 2.4), "laiton")
            m.cbox(body, "boucle_c_" + k, (xin + s * 1.45, y, 0.4), (0.2, 0.8, 1.0), "fer")
        # jauge turquoise dans une bague dentée dorée (flanc avant)
        c = np.array([xin + s * 1.0, CY + 0.6, -6.2])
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
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.3, CY + 0.4, 7.0), "x", s, r=4.2, teeth=8, depth=0.9)
    m.box(body, "sangle_ventre", (-HW + 2.0, CY - HH - 1.6, -0.6), (HW - 2.0, CY - HH - 1.0, 1.4), "cuir", stitch=False)
    # ------------------------------------------------------------------ selle, réservoir de bois roulé
    m.rbox(body, "tapis", (-HW + 0.6, BACK - 0.2, -4.2), (HW - 0.6, BACK + 0.8, 8.0), "cuir", c=1.2, axis="y", diag=False,
           pal="cuir_rouge", dens=0.7)
    sb, seat_y, seat_z = saddle(m, body, BACK + 0.8, -3.4, 5.2, 9.0, pommel_h=5.4, cantle_h=3.4)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW + 0.2), s * (HW + 0.9)), BACK - 4.8, -3.0), (max(s * (HW + 0.2), s * (HW + 0.9)), BACK + 0.9, 4.0),
               "cuir", c=1.2, axis="x", diag=False)
    bedroll(m, sb, (0, BACK + 3.2, 6.0), 12.0, 2.5, mat="bois", pal="bois_clair", straps="laiton")
    bedroll(m, sb, (0, BACK + 6.9, 6.4), 10.0, 2.1, mat="bois", pal="bois_clair", straps="laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 18.0, -15.6))
    # ------------------------------------------------------------------ deux cheminées à tronçon lumineux
    m.rbox(body, "cheminee_socle", (-4.4, BACK + 0.4, 7.2), (4.4, BACK + 4.4, 16.0), "fer", c=0.8, axis="x", diag=False, rust=0.2)
    m.box(body, "cheminee_socle_bord", (-4.6, BACK + 4.0, 7.0), (4.6, BACK + 4.6, 16.2), "bronze")
    for n, (x, z, base, sec, hh) in enumerate(((-1.0, 8.6, 6.6, 6.2, 1.6), (0.8, 14.2, 4.0, 5.0, 1.3))):
        y0 = BACK + 4.6
        m.octo(body, "cheminee_pied", (x, y0 + base / 2, z), "y", 1.05, base, "laiton")
        m.octo(body, "cheminee_bague", (x, y0 + base, z), "y", 1.7, 0.6, "laiton")
        g = m.bone("glow_%d" % (3 + n), body, (x, y0 + base + sec / 2, z))
        m.octo(g, "glow_cheminee", (x, y0 + base + 0.3 + sec / 2, z), "y", 1.35, sec, "lueur")
        for yy in (y0 + base + 0.3 + sec * 0.33, y0 + base + 0.3 + sec * 0.66):
            m.octo(body, "cheminee_barreau", (x, yy, z), "y", 1.45, 0.25, "bronze")
        top = y0 + base + 0.6 + sec
        m.octo(body, "cheminee_bague", (x, top, z), "y", 1.7, 0.6, "laiton")
        m.octo(g, "glow_chapeau", (x, top + 0.3 + hh / 2, z), "y", 0.7, hh, "lueur_turq")
        m.octo(body, "cheminee_chapeau", (x, top + 0.5 + hh, z), "y", 0.9, 0.4, "laiton")
        m.marker(body, "smoke_%d" % n, (x, top + 1.0 + hh, z))
    # ------------------------------------------------------------------ cou et grosse collerette grise
    neck = m.bone("neck", body, (0, 19.6, -13.4))
    poil(masse(m, neck, "cou", (0, 23.6, -15.4), (6.4, 5.8, 4.2), "fur", sec=8, bouts=(0.0, 0.0)), y_dos=24.0, dens=0.6,
         base=FUR_CLAIR)
    poil(masse(m, neck, "collerette", (0, 25.0, -15.6), (8.6, 7.2, 4.6), "fur", sec=12, bouts=(0.4, 0.45)), y_dos=25.0,
         dens=0.6)
    # trois rangs réguliers de touffes arrondies qui se recouvrent, couchées vers l'arrière et un peu vers l'extérieur
    for r, (z, a, b, L, angs) in enumerate(COLLERETTE):
        for t in angs:
            n = np.array([math.sin(math.radians(t)), math.cos(math.radians(t)), 0.0])
            base = np.array([a * n[0], CC[1] + b * n[1], z])
            d = np.array([0.0, 0.0, 1.0]) * math.cos(math.radians(BETA)) + n * math.sin(math.radians(BETA))
            o = dict(FUR_SOMBRE if abs(t) < 40 and r == 2 else FUR_CLAIR if abs(t) > 90 else FUR)
            o["bias"] = o["bias"] + (0.12 if abs(t) < 40 else 0.0) - 0.06 * r
            touffe_ronde(m, neck, "collerette_touffe", base, d, n, L * (0.8 if abs(t) > 90 else 1.0), 4.4, 1.8, "fur", **o)
    for s, k in SIDES:
        # touffes des épaules, sous le niveau des jambes du cavalier
        for i, (y, z) in enumerate(((23.0, -9.2), (19.6, -9.8), (16.4, -10.4))):
            tuft(m, body, "touffe_epaule_" + k, (s * (HW + 0.2), y, z), (s * 0.62, 0.12, 0.78), 4.2, (2.6, 2.0), "fur", **FUR_CLAIR)
    # crête étroite au milieu du dos, entre les jambes du cavalier, derrière le balayage de la collerette
    for z, L in CRETE:
        tuft(m, body, "crete", (0, 25.0, z), (0, 0.82, 0.57), L, (2.2, 1.8), "fur", **FUR_SOMBRE)
    # touffe de croupe au-dessus de la queue, mèches couchées vers l'arrière
    for x, L in ((-2.4, 4.4), (0.0, 5.2), (2.4, 4.4)):
        tuft(m, body, "croupe_meche", (x, 24.4, Z1 - 3.0), (x * 0.08, 0.5, 0.86), L, (2.6, 2.0), "fur", **FUR)
    # ------------------------------------------------------------------ tête : crâne rond, museau long et pointu, yeux turquoise
    head = m.bone("head", neck, (0, 23.0, -17.2))
    HC = np.array([0.0, 25.2, -22.6])
    HA = (5.9, 5.5, 4.6)
    poil(masse(m, head, "crane", HC, HA, "fur", sec=12, bouts=(0.25, 0.3)), y_dos=HC[1] + 2.6, base=FUR_CLAIR, dos=FUR, dens=0.8)
    zf = HC[2] - HA[2] * (1 - 0.25) - HA[2] * 0.25 * 0.55
    for s, k in SIDES:
        poil(masse(m, head, "bajoue_" + k, (s * 4.6, 21.6, -23.0), (2.4, 3.2, 3.8), "fur", sec=8, bouts=(0.3, 0.3), sec_bout=(2,),
                   echelons=((1.0, 0.7),)), base=FUR_CLAIR)
        for (y, z) in ((22.6, -20.4),):
            tuft(m, head, "joue_touffe_" + k, (s * 6.0, y, z), (s * 0.7, -0.2, 0.68), 3.4, (2.4, 2.0), "fur", **FUR_CLAIR)
    # museau : tranches de plus en plus étroites vers la truffe, dessus fauve, bouche, crocs
    zc0 = HC[2] - HA[2] * 0.8
    zn = zc0 - ML
    mh = (zc0 + 1.2 - zn) / 2
    for e in masse(m, head, "museau", (0, 21.2, zn + mh), (3.3, 2.9, mh), "fur", sec=8, bouts=(0.5, 0.0), sec_bout=(8, 2),
                   echelons=((0.55, 0.84), (0.45, 0.6))):
        e.opts.update(pal="loup_v1_creme", cell=3, bias=-0.1, grad=0.4)
    for e in prisme(m, head, "museau_dessus", (0, 23.9, zn + mh + 0.6), 2.6, 0.7, 2 * mh - 1.4, "fur", sec=2):
        e.opts.update(pal="loup_v1_creme", bias=0.05, grad=0.4)
    m.rbox(head, "truffe", (-2.0, 21.5, zn - 0.7), (2.0, 23.8, zn + 1.3), "noir", c=0.5, axis="z", diag=False)
    m.box(head, "bouche", (-3.1, 18.6, zn + 0.9), (3.1, 19.0, zc0 + 0.6), "noir")
    jaw = m.bone("jaw", head, (0, 18.8, -22.0))
    for e in masse(m, jaw, "machoire", (0, 17.6, (zn + 1.0 + zc0 + 2.0) / 2), (2.9, 1.2, (zc0 + 2.0 - zn - 1.0) / 2), "fur", sec=2,
                   bouts=(0.35, 0.0), sec_bout=(2,), echelons=((1.0, 0.7),)):
        e.opts.update(FUR_CLAIR)
    for x in (-2.0, 2.0):
        m.box(jaw, "croc", (x - 0.4, 18.5, zn + 2.2), (x + 0.4, 19.5, zn + 2.9), "ivoire")
    # yeux turquoise lumineux aux coins de la face, sourcils sombres
    for s, k in SIDES:
        g = m.bone("glow_eye_" + k, head, (s * 3.6, 25.4, zf))
        m.box(g, "glow_eye_" + k, (min(s * 2.2, s * 4.8), 24.4, zf - 0.35), (max(s * 2.2, s * 4.8), 26.2, zf + 0.6), "lueur_turq")
        m.box(head, "sourcil_" + k, (min(s * 1.8, s * 5.0), 26.2, zf - 0.5), (max(s * 1.8, s * 5.0), 27.0, zf + 1.4), "fur",
              **FUR_SOMBRE)
        m.box(head, "oeil_cadre_" + k, (min(s * 1.7, s * 2.2), 24.2, zf - 0.45), (max(s * 1.7, s * 2.2), 26.3, zf + 0.2), "noir")
    # casque : plaque d'acier bordée de laiton entre les oreilles, frontal de cuir
    m.box(head, "casque", (-3.6, HC[1] + HA[1] - 0.3, -25.4), (3.6, HC[1] + HA[1] + 0.8, -20.4), "acier", rust=0.08, border=("laiton", 1))
    m.box(head, "casque_cimier", (-0.8, HC[1] + HA[1] + 0.8, -25.0), (0.8, HC[1] + HA[1] + 1.5, -20.8), "laiton")
    arc_band(m, head, "frontal_l", -1, (0.1, HC[1] + HA[1] + 0.25), (HA[0] * 0.8 + 0.3, HC[1] + HA[1] * 0.6 + 0.25), -23.6, -22.4, 0.4,
             "cuir", stitch=False)
    arc_band(m, head, "frontal_r", 1, (0.1, HC[1] + HA[1] + 0.25), (HA[0] * 0.8 + 0.3, HC[1] + HA[1] * 0.6 + 0.25), -23.6, -22.4, 0.4,
             "cuir", stitch=False)
    for s, k in SIDES:
        m.cbox(head, "frontal_rivet_" + k, (s * (HA[0] * 0.8 + 0.4), HC[1] + HA[1] * 0.6 + 0.2, -23.0), (0.3, 0.8, 0.8), "laiton")
        # oreilles pointues bien dressées (trois étages de plus en plus étroits), intérieur sombre
        o = (s * 3.8, HC[1] + HA[1] - 2.0, -24.6)
        ear = m.bone("ear_" + k, head, o)
        er = dict(rot=(-6, 0, s * -7), origin=o)
        m.box(ear, "oreille_" + k, (s * 2.1, o[1] - 0.2, -25.0), (s * 5.5, o[1] + 3.4, -23.0), "fur", **er, **FUR)
        m.box(ear, "oreille_" + k, (s * 2.6, o[1] + 3.4, -24.8), (s * 5.0, o[1] + 5.6, -23.2), "fur", **er, **FUR)
        m.box(ear, "oreille_pointe_" + k, (s * 3.2, o[1] + 5.6, -24.6), (s * 4.4, o[1] + 7.2, -23.4), "fur", **er, **FUR_SOMBRE)
        m.box(ear, "oreille_creux_" + k, (s * 3.0, o[1] + 0.8, -25.2), (s * 4.6, o[1] + 4.0, -25.0), "noir", **er)
    m.scale_bone(head, KH)
    m.rotate_bone(head, (PH, 0, 0))
    m.translate_bone(head, DH)
    # ------------------------------------------------------------------ pattes longues, bas blancs
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
    # ------------------------------------------------------------------ queue touffue qui tombe
    P = [np.array(p, float) for p in TAIL]
    t1 = m.bone("tail", body, P[0])
    poil(troncon(m, t1, "queue_1", P[0], P[1], 2.0, 2.5, "fur", n=1, extra=0.6))
    t2 = m.bone("tail_2", t1, P[1])
    poil(masse(m, t2, "queue_2", (P[1] + P[2]) / 2, (3.8, 3.6, float(np.linalg.norm(P[2] - P[1])) / 2 + 0.8), "fur",
               rot=_aim(P[2] - P[1]), sec=8, bouts=(0.3, 0.3), sec_bout=(2,), echelons=((1.0, 0.75),)))
    t3 = m.bone("tail_3", t2, P[2])
    poil(masse(m, t3, "queue_3", (P[2] + P[3]) / 2, (TB[0], TB[1], float(np.linalg.norm(P[3] - P[2])) / 2 + 0.6), "fur",
               rot=_aim(P[3] - P[2]), sec=8, bouts=(0.2, 0.45), sec_bout=(2,), echelons=((1.0, 0.6),)), base=FUR_CLAIR)
    return m


def _aim(d):
    """Rotation (degrés, Rz·Ry·Rx) qui tourne z local vers d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    return (-math.degrees(math.asin(max(-1.0, min(1.0, d[1])))), math.degrees(math.atan2(d[0], d[2])), 0.0)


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
