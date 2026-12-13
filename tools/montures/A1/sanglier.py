"""Sanglier mécanique (sanglier_mecanique, équipe A1) : planche de référence, case 2.

Corps massif, large et bas, fourrure brun moyen ; bosse au garrot, dos qui descend vers la croupe. Grosse tête en coin
portée bas et en avant : large et plate au front, elle s'affine vers le groin. Tout le dessus est couvert d'acier gris
clair (plaque de chanfrein, front incliné à rectangle central doré où brille la lucarne, calotte jusqu'aux oreilles).
Yeux orange sous le bord du casque, grand groin plat beige rosé à deux narines, défenses d'ivoire qui montent en
s'écartant depuis la mâchoire, grandes oreilles pointues couchées vers l'extérieur, collier à clous dorés. Plaques
d'épaule d'acier gris à chaudière (trois fentes orange), flanc arrière à engrenage doré ; selle sur tapis empilés,
rouleaux, sangles à boucles ; pattes très épaisses, sabots sombres fendus.

Passe 5 (refonte d'après la photo) : tête environ 1,4 fois plus volumineuse et plus basse (dessus du crâne sous le
garrot), corps 1,3 fois plus large, ventre abaissé de 3 px, pattes épaissies d'un quart.
"""
import numpy as np

import montlib
import teinte
from membres import bloc, cone
from pieces import SIDES, arc_band, arc_plates, bedroll, eye, saddle

ID = "sanglier_mecanique"

BELLY, BACK = 10.2, 27.0  # ventre bas (les pattes paraissent courtes) ; dos inchangé : la selle reste à sa place
HW = 11.7  # demi-largeur du corps (1,3 fois celle de la passe 4)
DX = HW - 9.0  # décalage des profils de plaques dessinés pour l'ancienne largeur
Z0, Z1 = -14.0, 13.6
PB, PT = 11.2, 27.8
LEG_ZF, LEG_ZB = 11.6, 10.8  # 22,4 px entre pattes avant et arrière : ±35° sans contact des sabots
LEG_Y = 13.0
LEG_X = 7.0
KNEE = 6.6            # centre du genou (avant)
HOCK = 7.2            # centre du jarret (arrière)
DY = 1.9              # rehausse du corps (pattes plus longues, photo) ; seat_0 monte d'autant (≤ 2 px)
HITCH = (0.0, 17.0, -15.6)  # point d'attelage : fixe d'une passe à l'autre
HEAD = (0.0, 20.0, -19.0)  # pivot de la tête, à l'arrière de la mâchoire (le bas de la tête recule peu tête baissée)
NECK = (0.0, 16.0, -13.5)

# palettes : fourrure brun moyen (corps, cou), brun gris (tête), pattes brunes, sabots sombres
FOURRURE, TETE, PATTE = "a1_sanglier_brun", "sanglier", "sanglier_patte"
ACIER_CLAIR = dict(pal="acier_clair", rust=0.05, tone=1)


def patte(m, body, nm, s, z, front):
    """Patte de sanglier (1.51, d'après la photo) : os nm au centre de l'épaule ou de la hanche, os nm_low au centre du
    genou (avant) ou du jarret (arrière). Haut gros et rond (avant-bras ; derrière, jambon puis gaskin), articulation
    marquée par un bourrelet et une plaque d'acier rivetée, canon plus fin, pied à deux onglons sombres séparés par une
    fente, talon et deux ergots en arrière, à plat au sol."""
    x = s * LEG_X
    y0 = LEG_Y + DY
    b = m.bone(nm, body, (x, y0, z))
    F = dict(pal=PATTE)
    if front:
        J, jz = KNEE, z - 0.6
        cone(m, b, nm + "_haut", (x, y0 + 0.6, z + 0.3), (x, J + 0.9, jz), (9.2, 9.6), (7.8, 8.2), 2.2, "fur", n=2, dens=0.7, **F)
    else:
        J, jz = HOCK, z + 1.4
        cone(m, b, nm + "_cuisse", (x, y0 + 1.8, z - 0.8), (x, y0 - 4.4, z + 0.6), (9.4, 10.6), (8.6, 9.4), 2.6, "fur", n=2,
             dens=0.7, **F)
        cone(m, b, nm + "_jambe", (x, y0 - 4.0, z + 0.7), (x, J + 0.8, jz), (7.8, 8.2), (7.0, 7.4), 1.8, "fur", n=1, **F)
    lo = m.bone(nm + "_low", b, (x, J, jz))
    bloc(m, lo, nm + ("_genou" if front else "_jarret"), (x, J, jz), (8.2, 2.2, 8.6) if front else (7.6, 2.0, 8.0), 1.8, "fur",
         bias=0.15, **F)
    if front:  # genouillère d'acier rivetée devant le genou
        m.cbox(lo, nm + "_genouillere", (x, J + 0.2, jz - 4.55), (5.2, 3.8, 0.7), "acier_riv", rust=0.0, border=("bronze", 1))
    else:      # pointe du jarret, plaque d'acier sur le côté
        m.cbox(lo, nm + "_jarret_pointe", (x, J + 0.4, jz + 4.1), (3.8, 2.2, 1.8), "fur", rot=(30, 0, 0), bias=0.15, **F)
        m.cbox(lo, nm + "_plaque", (x + s * 3.95, J + 0.3, jz), (0.7, 3.4, 4.6), "acier_riv", rust=0.0, border=("bronze", 1))
    fz = z - 0.2 if front else z + 0.4
    cone(m, lo, nm + "_bas", (x, J - 0.6, jz), (x, 2.4, fz), (7.2, 7.6), (6.6, 7.0), 1.6, "fur", n=1, **F)
    # pied : talon, deux onglons séparés par une fente, deux ergots derrière
    bloc(m, lo, nm + "_pied", (x, 1.2, fz + 1.1), (6.4, 2.4, 3.6), 1.2, "fer")
    for dx in (-1.75, 1.75):
        bloc(m, lo, nm + "_pied_onglon", (x + dx, 1.15, fz - 1.7), (2.8, 2.3, 4.4), 0.8, "fer")
        m.cbox(lo, nm + "_pied_ergot", (x + dx * 0.95, 1.9, fz + 3.15), (1.2, 1.2, 1.4), "fer", rot=(-30, 0, 0))


def plaque_inclinee(m, bone, name, center, size, angle, mat, **kw):
    """Plaque construite à plat (taille x, épaisseur y, longueur z) puis basculée de angle autour de x : angle < 0 relève
    l'arrière (pente qui monte vers le cou)."""
    e = m.cbox(bone, name, center, size, mat, **kw)
    m.rotate_elems([e], (angle, 0, 0), center)
    return e


def agrandir(m, bone, kx, k, about):
    """Agrandit ce que porte un os autour d'about : largeur (x) multipliée par kx, hauteur et longueur par k. Exact pour les
    cubes qui ne tournent qu'autour de x ; les autres (défenses, oreilles) gardent leur forme à l'échelle moyenne."""
    K = np.array((kx, k, k))
    km = (kx * k * k) ** (1.0 / 3.0)
    a = np.asarray(about, float)

    def walk(b):
        for ch in b.children:
            if isinstance(ch, montlib.Bone):
                ch.pivot = list(a + (np.asarray(ch.pivot, float) - a) * K)
                walk(ch)
            else:
                o = np.asarray(ch.origin, float)
                o2 = a + (o - a) * K
                ks = K if abs(ch.rot[1]) < 1e-6 and abs(ch.rot[2]) < 1e-6 else np.full(3, km)
                ch.frm = list(o2 + (np.asarray(ch.frm, float) - o) * ks)
                ch.to = list(o2 + (np.asarray(ch.to, float) - o) * ks)
                ch.origin = list(o2)
    walk(bone)


# teinte : gains de luminance par hauteur (px, gain) ; la fourrure, l'acier et le groin ont un gain fixe (couleur franche)
GAINS = ((6.5, 0.38), (19.5, 0.37), (32.5, 1.0))
# teintes de la photo (1.51) : (teinte en degrés, saturation) mesurées par zones sur la photo, appliquées aux palettes
PHOTO = {
    "a1_sanglier_brun": (26, 0.53), "a1_sanglier_patte": (27, 0.48), "a1_sanglier": (26, 0.42),
    "a1_acier": (28, 0.18), "a1_acier_clair": (30, 0.15), "a1_acier_sombre": (28, 0.18), "a1_fer": (28, 0.14),
    "a1_laiton": (33, 0.62), "a1_bronze": (30, 0.6), "a1_groin": (24, 0.52), "a1_groin_rose": (19, 0.45),
    "a1_oreille_rose": (22, 0.5), "a1_ivoire": (34, 0.30), "a1_sabot": (29, 0.12), "a1_cuir": (23, 0.66),
    "a1_cuir_rouge": (22, 0.69), "a1_toile": (34, 0.3),
}
TEINTES = {"cuir_rouge": "a1_cuir", "peau_oreille": "a1_oreille_rose"}  # selle de cuir brun, oreilles beige rosé
GAIN_FIXE = (
    (("groin", "oreille"), 1.0),
    (("narine", "defense", "lucarne"), 0.92),
    (("casque", "visiere"), 0.5),
    (("plaque_av", "plaque_ar", "croupe_plaque"), 0.36),
    (("corps", "cou"), 0.6),
    (("leg_",), 0.48),
    (("crane", "joue", "museau", "machoire", "casque_fond"), 0.58),
)


def build():
    m = teinte.Modele(ID, gains=GAINS, remap=TEINTES, peint=True, photo=PHOTO)
    body = m.bone("body", m.root, (0, 19.0, 0))
    # ------------------------------------------------------------------ corps large, bosse du garrot, soies
    m.rbox(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", c=2.6, axis="z", pal=FOURRURE, dens=0.6)
    # épaules hautes en gradins arrondis : la bosse du garrot domine, le dos descend ensuite vers la selle et la croupe
    m.rbox(body, "corps_epaules", (-HW + 0.6, BACK - 0.6, -14.4), (HW - 0.6, BACK + 2.4, -5.6), "fur", c=2.0, axis="z", diag=False,
           pal=FOURRURE)
    # (la bosse reste sous les jambes du cavalier, tendues vers l'avant ; seul le garrot, devant elles, monte plus haut)
    m.rbox(body, "corps_bosse", (-HW + 1.8, BACK + 2.0, -13.8), (HW - 1.8, BACK + 3.4, -6.4), "fur", c=1.2, axis="z", diag=False,
           pal=FOURRURE)
    m.rbox(body, "corps_garrot", (-HW + 2.8, BACK + 3.0, -14.0), (HW - 2.8, BACK + 5.6, -10.8), "fur", c=1.4, axis="z", diag=False,
           pal=FOURRURE)
    m.rbox(body, "corps_bosse_pente", (-HW + 2.2, BACK + 0.6, -7.2), (HW - 2.2, BACK + 2.6, -4.6), "fur", c=1.0, axis="z", diag=False,
           pal=FOURRURE, rot=(-24, 0, 0), origin=(0, BACK + 1.6, -5.9))
    m.rbox(body, "corps_croupe", (-HW + 1.0, BACK - 0.8, 8.6), (HW - 1.0, BACK + 0.8, Z1), "fur", c=1.4, axis="z", diag=False,
           pal=FOURRURE)
    # crête de soies sombres sur la bosse, plus hautes au sommet
    for i in range(8):
        z = -12.0 + i * 1.05
        h = 1.6 + 0.8 * (1 - abs(i - 2) / 5)
        y0 = BACK + 5.4 if z + 0.5 <= -10.8 else BACK + 3.2 - 0.25 * (z + 10.8)
        m.box(body, "soies", (-0.9, y0, z), (0.9, y0 + h, z + 1.0), "fur", pal="noir", rot=(-18, 0, 0))
    # ------------------------------------------------------------------ armure de flanc : plaques d'épaule d'acier gris
    for s, k in SIDES:
        xin = s * HW
        # plaque d'épaule, plus haute que la plaque arrière ; les deux descendent sous la ligne du ventre
        PROF_AV = ((8.4 + DX, 29.6), (10.3 + DX, 27.0), (10.3 + DX, 13.2), (9.0 + DX, PB))
        PROF_AR = ((8.6 + DX, 27.6), (10.3 + DX, 25.4), (10.3 + DX, 13.2), (9.0 + DX, PB))
        arc_plates(m, body, "plaque_av_" + k, s, PROF_AV, Z0 + 1.0, -0.8, 1.3, "acier_riv", wrap=(40, 0), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.1)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF_AR, 4.2, Z1 + 0.6, 1.3, "acier_riv", wrap=(0, 40), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.1)
        arc_band(m, body, "plaque_bord_" + k, s, (10.45 + DX, 14.0), (10.45 + DX, 13.2), Z0 + 2.0, Z1 - 2.0, 0.4, "laiton")
        # entre les plaques : cuir et deux sangles bouclées
        arc_plates(m, body, "flanc_cuir_" + k, s, ((9.6 + DX, 26.8), (9.6 + DX, 13.4), (8.6 + DX, 11.6)), -1.0, 4.4, 0.9, "cuir")
        for zz in (0.2, 3.0):
            m.box(body, "sangle_" + k, (min(xin + s * 0.9, xin + s * 1.2), PB + 0.4, zz), (max(xin + s * 0.9, xin + s * 1.2), PT + 0.4, zz + 1.1),
                  "cuir", stitch=False)
            m.cbox(body, "sangle_boucle_" + k, (xin + s * 1.3, PB + 4.6, zz + 0.55), (0.3, 1.5, 1.6), "laiton")
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * 1.3, 19.8, -7.6), s, w=6.8, h=9.6, depth=1.5,
                 bars=2, frame="bronze")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.3, 19.4, 9.0), "x", s, r=4.6, teeth=8, depth=1.0)
        # petit évent de chaudière (vapeur), posé sur le haut de la plaque d'épaule
        m.octo(body, "event_" + k, (s * (HW - 1.4), 31.6, -6.4), "y", 0.9, 2.6, "bronze")
        m.marker(body, "smoke_%d" % (0 if s < 0 else 1), (s * (HW - 1.4), 33.0, -6.4))
    # arrière : plaque de croupe
    for s, k in SIDES:
        m.box(body, "croupe_plaque_" + k, (min(s * 1.5, s * (HW - 1.2)), BELLY + 3.0, Z1 - 0.1), (max(s * 1.5, s * (HW - 1.2)), BACK + 0.4, Z1 + 0.9),
              "acier_riv", rust=0.1, border=("bronze", 1))
    # ------------------------------------------------------------------ selle sur tapis empilés, rouleaux
    m.rbox(body, "tapis_1", (-HW + 1.4, BACK + 0.4, -6.0), (HW - 1.4, BACK + 1.8, 10.0), "cuir", c=1.4, axis="y", diag=False)
    m.rbox(body, "tapis_2", (-HW + 2.6, BACK + 1.8, -5.2), (HW - 2.6, BACK + 3.0, 9.0), "cuir_rouge", c=1.2, axis="y", diag=False)
    sb, seat_y, seat_z = saddle(m, body, BACK + 3.0, -4.6, 6.2, 11.0, pommel_h=4.4, cantle_h=3.6)
    bedroll(m, sb, (0, BACK + 4.9, 8.4), 13.0, 1.9, mat="cuir_rouge", straps="cuir")
    bedroll(m, sb, (0, BACK + 3.4, 11.0), 12.0, 1.6, mat="toile", straps="cuir")
    m.box(sb, "bidon", (-2.0, BACK + 0.9, 11.8), (2.0, BACK + 4.4, 13.4), "acier", rust=0.1)
    m.box(sb, "bidon_bouchon", (-0.8, BACK + 4.4, 12.2), (0.8, BACK + 5.2, 13.0), "laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", HITCH)
    # ------------------------------------------------------------------ cou (court, caché par la tête) et collier à clous
    neck = m.bone("neck", body, NECK)
    m.rbox(neck, "cou", (-7.4, 16.8, -20.4), (7.4, 29.0, -12.6), "fur", c=2.0, axis="z", diag=False, pal=FOURRURE, dens=0.5)
    m.box(neck, "collier", (-7.8, 17.0, -19.4), (7.8, 27.6, -17.8), "cuir")
    for i in range(6):
        for s, k in SIDES:
            m.cbox(neck, "clou_" + k, (s * 7.85, 17.8 + i * 1.8, -18.6), (0.4, 0.8, 0.8), "laiton")
    # ------------------------------------------------------------------ tête en coin, portée bas et en avant
    head = m.bone("head", neck, HEAD)
    # crâne et bajoues larges (le bas de l'arrière reste au-dessus des pattes avant, tête baissée)
    m.rbox(head, "crane", (-8.0, 17.4, -26.6), (8.0, 29.2, -15.6), "fur", c=2.4, axis="z", pal=TETE)
    m.rbox(head, "joue", (-9.4, 11.0, -28.4), (9.4, 21.2, -22.0), "fur", c=1.8, axis="z", pal=TETE)
    # museau qui s'allonge et s'affine sous la plaque de chanfrein (bloc incliné comme elle), mâchoire, babines
    plaque_inclinee(m, head, "museau", (0, 16.5, -27.4), (12.2, 7.6, 8.8), -38, "fur", pal=TETE)
    m.rbox(head, "museau_avant", (-6.0, 9.0, -32.6), (6.0, 16.4, -27.6), "fur", c=1.3, axis="z", diag=False, pal=TETE)
    m.rbox(head, "machoire", (-6.8, 7.4, -32.4), (6.8, 11.8, -23.6), "fur", c=1.3, axis="z", diag=False, pal=TETE, bias=0.2)
    m.box(head, "levre", (-7.0, 11.3, -32.5), (7.0, 11.7, -23.6), "noir")
    # groin : grand disque plat beige rosé tourné vers l'avant et un peu vers le bas, deux narines
    n0 = len(m.elements)
    m.rbox(head, "groin", (-6.0, 7.4, -35.6), (6.0, 15.0, -32.0), "fur", c=1.4, axis="z", pal="sanglier_groin", cell=2)
    m.rbox(head, "groin_disque", (-5.4, 8.0, -36.1), (5.4, 14.4, -35.5), "fur", c=1.3, axis="z", pal="groin_rose", cell=2)
    for x in (-2.3, 2.3):
        m.box(head, "narine", (x - 1.0, 9.8, -36.25), (x + 1.0, 12.8, -36.0), "noir")
    m.rotate_elems(m.elements[n0:], (-8, 0, 0), (0, 11.2, -32.0))
    # plaque d'acier gris clair sur tout le dessus : chanfrein, front incliné à rectangle doré, calotte jusqu'aux oreilles
    plaque_inclinee(m, head, "casque_nez", (0, 19.8, -30.0), (11.6, 1.4, 8.6), -38, "acier_riv", border=("laiton", 1),
                    rivet_step=4, hl=1.1, **ACIER_CLAIR)
    C, ANG = np.array((0.0, 26.2, -26.0)), -55.7  # front : 17,6 px de large, 10,6 de long, pente de 56°
    n0 = len(m.elements)
    m.cbox(head, "casque_fond", tuple(C + (0, -3.0, 0)), (16.8, 4.4, 10.0), "fur", pal=TETE, dens=0.6)  # comble le creux sous la pente
    m.cbox(head, "casque_front", tuple(C), (17.6, 2.0, 10.6), "acier_riv", border=("laiton", 1), rivet_step=4, hl=1.1,
           **ACIER_CLAIR)
    yt = C[1] + 1.0  # dessus de la plaque, avant bascule
    for (a, b) in (((-3.4, yt, C[2] - 3.6), (3.4, yt + 0.6, C[2] - 2.7)), ((-3.4, yt, C[2] + 2.7), (3.4, yt + 0.6, C[2] + 3.6)),
                   ((-3.4, yt, C[2] - 2.7), (-2.5, yt + 0.6, C[2] + 2.7)), ((2.5, yt, C[2] - 2.7), (3.4, yt + 0.6, C[2] + 2.7))):
        m.box(head, "lucarne_cadre", a, b, "laiton")  # cadre doré du rectangle central
    g0 = m.bone("glow_0", head, (0, yt + 0.2, C[2]))
    m.box(g0, "glow_front", (-2.5, yt - 0.1, C[2] - 2.7), (2.5, yt + 0.3, C[2] + 2.7), "lueur")
    m.box(head, "lucarne_barre", (-0.3, yt + 0.1, C[2] - 2.7), (0.3, yt + 0.5, C[2] + 2.7), "laiton")
    m.rotate_elems(m.elements[n0:], (ANG, 0, 0), tuple(C))
    g0.pivot = list(montlib.rot_bb((ANG, 0, 0)) @ (np.asarray(g0.pivot) - C) + C)
    # lèvre basse du casque au-dessus du chanfrein, calotte et bord doré à l'arrière
    m.box(head, "casque_visiere", (-8.9, 20.8, -30.2), (8.9, 22.2, -28.6), "acier", hl=1.1, border=("laiton", 1), **ACIER_CLAIR)
    m.box(head, "casque_calotte", (-7.2, 29.4, -24.6), (7.2, 31.2, -16.8), "acier_riv", border=("laiton", 1), rivet_step=5,
          **ACIER_CLAIR)
    m.box(head, "casque_arriere", (-6.4, 29.2, -17.6), (6.4, 31.4, -16.4), "laiton")
    for s, k in SIDES:
        # jupes latérales du casque : le bord bas fait l'arcade au-dessus de l'œil
        m.box(head, "casque_jupe_" + k, (min(s * 8.4, s * 9.3), 21.2, -25.6), (max(s * 8.4, s * 9.3), 29.6, -18.4), "acier_riv",
              border=("laiton", 1), rivet_step=4, pal="acier_clair", rust=0.05, tone=2)
    # ------------------------------------------------------------------ défenses, yeux sous le casque, oreilles
    for s, k in SIDES:
        # défenses : partent du côté de la mâchoire derrière le groin, montent en s'écartant, pointe à hauteur de l'œil
        T = [(s * 5.8, 9.6, -31.6), (s * 8.6, 11.4, -32.8), (s * 10.0, 14.6, -33.4), (s * 10.5, 17.8, -33.2), (s * 10.2, 20.0, -32.5)]
        for n_, th in enumerate((3.2, 2.8, 2.2, 1.5)):  # épaisse à la base, effilée
            m.beam(head, "defense_" + k, T[n_], T[n_ + 1], th, "ivoire_blanc", extra=0.5)
        m.box(head, "orbite_" + k, (min(s * 9.3, s * 9.5), 17.4, -27.8), (max(s * 9.3, s * 9.5), 20.6, -24.6), "noir")
        eye(m, head, "glow_eye_" + k, (s * 9.45, 19.0, -26.2), s, size=(2.6, 2.4), frame=None)
        for i in range(4):  # rangée de clous dorés le long de la mâchoire
            m.cbox(head, "joue_clou_" + k, (s * 9.5, 13.6, -27.2 + i * 1.4), (0.4, 0.8, 0.8), "laiton")
        # grandes oreilles pointues plantées en haut et à l'arrière, couchées vers l'extérieur ; intérieur rose
        o = (s * 7.8, 29.0, -20.8)
        ear = m.bone("ear_" + k, head, o)
        r = (25, -s * 30, -s * 40)
        ox, oz = o[0], o[2]
        m.box(ear, "oreille_" + k, (ox - 2.8, 28.8, oz - 0.7), (ox + 2.8, 33.2, oz + 0.7), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_mi_" + k, (ox - 2.0, 33.0, oz - 0.6), (ox + 2.0, 35.4, oz + 0.6), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_pointe_" + k, (ox - 1.0, 35.2, oz - 0.5), (ox + 1.0, 37.2, oz + 0.5), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_creux_" + k, (ox - 2.0, 29.6, oz - 0.95), (ox + 2.0, 34.6, oz - 0.65), "fur", pal="groin_rose", rot=r, origin=o,
              bias=0.2)
    # tête agrandie autour du haut de la nuque : plus large (front), plus haute vers le bas et plus longue vers l'avant ; le
    # dessus du crâne reste sous le garrot
    agrandir(m, head, 1.30, 1.08, (0, 31.4, -15.6))
    # ------------------------------------------------------------------ queue en tire-bouchon
    t1 = m.bone("tail", body, (0, 23.6, Z1 + 0.9))
    m.beam(t1, "queue_1", (0, 23.6, Z1 + 0.7), (0, 21.2, Z1 + 2.4), (1.4, 1.4), "fur", pal=FOURRURE, extra=0.4)
    t2 = m.bone("tail_2", t1, (0, 21.4, Z1 + 2.3))
    m.beam(t2, "queue_2", (0, 21.4, Z1 + 2.3), (0, 18.6, Z1 + 2.8), (1.3, 1.3), "fur", pal=FOURRURE, extra=0.4)
    t3 = m.bone("tail_3", t2, (0, 18.8, Z1 + 2.8))
    m.beam(t3, "queue_3", (0, 18.8, Z1 + 2.8), (0, 16.4, Z1 + 2.6), (1.8, 1.6), "fur", pal="noir")
    # corps rehaussé de DY (pattes plus longues, comme sur la photo) ; le point d'attelage ne bouge pas
    if DY:
        m.translate_bone(body, (0, DY, 0))
        m.bones["hitch_0"].pivot[1] -= DY
    # ------------------------------------------------------------------ pattes très épaisses, sabots fendus
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, -LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
    for e in m.elements:  # couleurs franches, hors calage par bandes
        for noms, g in GAIN_FIXE:
            if e.name.startswith(noms):
                e.opts["gain_fixe"] = g
                break
        if "_pied" in e.name:  # sabots sombres
            e.opts["pal"] = "a1_sabot"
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
