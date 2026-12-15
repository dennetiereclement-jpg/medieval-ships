"""Sanglier mécanique (sanglier_mecanique, équipe A1) : planche de référence, case 2.

Corps massif, large et bas, fourrure brun moyen ; bosse au garrot, dos qui descend vers la croupe. Grosse tête en coin
portée bas et en avant : large et plate au front, elle s'affine vers le groin. Tout le dessus est couvert d'acier gris
clair (plaque de chanfrein, front incliné à rectangle central doré où brille la lucarne, calotte jusqu'aux oreilles).
Yeux orange sous le bord du casque, grand groin plat beige rosé à deux narines, défenses d'ivoire qui montent en
s'écartant depuis la mâchoire, grandes oreilles pointues grises couchées vers l'extérieur, collier à clous dorés. Plaques
d'épaule d'acier gris à chaudière (trois fentes orange), flanc arrière à engrenage doré ; selle sur tapis empilés,
rouleaux, sangles à boucles ; pattes très épaisses, sabots sombres fendus.

Passe 5 (refonte d'après la photo) : tête environ 1,4 fois plus volumineuse et plus basse (dessus du crâne sous le
garrot), corps 1,3 fois plus large, ventre abaissé de 3 px, pattes épaissies d'un quart.

1.52 (photo) : tête encore plus grosse et un peu plus haute, défenses ivoire plus longues recourbées vers le haut,
oreilles grises, garrot plus haut et plus massif (la crête de soies recule derrière lui), genoux et jarrets plus
hauts, en tambour sans fente.

1.53 (gros plans de la photo, équipe A2) : défenses courtes, épaisses et carrées, en L ; groin brun orangé à petites
narines ; oreilles brun clair, plus petites et plus droites. Os et pivots inchangés.
"""
import os
import sys

import numpy as np

import montlib
import teinte
from membres import bloc, cone, tambour
from pieces import SIDES, arc_band, arc_plates, bedroll, eye, saddle

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "V1"))
import scintillement  # noqa: E402  (1.54, V1e : faces confondues, outil partagé de l'équipe V1)
from rond_v1 import gains_jeu  # noqa: E402  (1.54.8, V1h : teinte en jeu par zone)

ID = "sanglier_mecanique"

BELLY, BACK = 10.2, 27.0  # ventre bas (les pattes paraissent courtes) ; dos inchangé : la selle reste à sa place
HW = 11.7  # demi-largeur du corps (1,3 fois celle de la passe 4)
DX = HW - 9.0  # décalage des profils de plaques dessinés pour l'ancienne largeur
Z0, Z1 = -14.0, 13.6
PB, PT = 11.2, 27.8
LEG_ZF, LEG_ZB = 11.6, 10.8  # 22,4 px entre pattes avant et arrière : ±35° sans contact des sabots
LEG_Y = 13.0
LEG_X = 7.0
KNEE = 7.2            # centre du genou (avant ; 1.52 : 6,6 -> 7,2, le pied reste hors du pli)
HOCK = 7.6            # centre du jarret (arrière ; 1.52 : 7,2 -> 7,6)
DY = 1.9              # rehausse du corps (pattes plus longues, photo) ; seat_0 monte d'autant (≤ 2 px)
HITCH = (0.0, 17.0, -15.6)  # point d'attelage : fixe d'une passe à l'autre
HEAD = (0.0, 20.0, -19.0)  # pivot de la tête, à l'arrière de la mâchoire (le bas de la tête recule peu tête baissée)
NECK = (0.0, 16.0, -13.5)
# 1.52 (photo) : tête plus grosse (agrandissement en largeur, en hauteur et longueur), défenses plus longues, garrot plus
# haut ; genoux et jarrets en tambour sans fente (marge du tambour, profondeur du haut du canon, retrait et recul du
# tambour du haut)
HEAD_KX, HEAD_K, HEAD_AY, HEAD_DY, HEAD_DZ = 1.34, 1.14, 20.0, 2.0, 0.0  # agrandissement (x ; y et z) autour de (0, HEAD_AY, -15.6), rehausse, recul
# 1.53 (A2d, gros plans de la photo) : défenses courtes, épaisses et carrées, en L (racine qui sort du flanc du museau,
# fût droit qui monte à côté de lui) ; groin brun orangé à petites narines ; oreilles brun clair, plus petites et plus
# droites. DEFENSES = (haut du fût, épaisseur du fût) ; OREILLE_R = rotation des oreilles (x, lacet, roulis vers
# l'extérieur ; celle de la 1.52 si None)
DEFENSES = (19.6, 3.2)
# 1.54.6 (V1g, revue en jeu) : oreilles couchées vers l'extérieur et l'arrière, sous la ligne du dos (leur pointe était le
# point le plus haut de la bête) ; défenses effilées (fût en trois tronçons d'épaisseur DEF_EP, de longueur DEF_L, penchés
# vers l'extérieur de DEF_A degrés : la pointe s'écarte) ; groin brun-tan plus petit (GROIN_K autour de son centre) et
# moins clair (gain GROIN_GAIN, saturation 0,45 : c'était la pièce la plus claire du sanglier, saumon)
OREILLE_R = (5, 30, 65)
OREILLE_K = 0.65     # taille des oreilles (1.52 : 1 ; 1.53 : 0,8)
DEF_EP, DEF_L, DEF_A = (3.2, 2.2, 1.2), (4.6, 3.6, 3.2), (6.0, 12.0, 27.0)
GROIN_K, GROIN_GAIN = 0.85, 0.72
# 1.54 (A2l, revue V2m) : de profil, la défense pâle montait seule devant une tête sombre (un « pouce levé ») : groin
# moins foncé (GROIN_GAIN 0,95 : luma 60 en jeu contre 82 sur la photo) et défense avancée de DEF_AV px (racine et
# tronçons), pour qu'elle sorte du flanc du groin comme sur la photo (sa racine était derrière lui). La revue demandait
# 1,5 px : le coin avant, bas et extérieur de la racine devenait alors le point bas « candidat » de la butée de la tête
# (MontureRig.Butee) à la place du groin, qui passait sous le sol (MontureRouesTest, réaction EPERON). D'où 1 px, et la
# défense montée de DEF_HAUT px (racine et départ du fût), son premier tronçon raccourci d'autant : le haut ne bouge pas
GROIN_GAIN = 0.95
DEF_AV = 1.0
DEF_HAUT = 1.5
# 1.54.8 (V1h, revue V2i) : ivoire des défenses éclairci de 15 % (sa teinte gardée), à la place du gain de la tête
DEF_ECLAIR = 1.15
# 1.54.8 (V1h) : gains par zone (luma, saturation) ; mesurés : corps L 1,37, tête L 0,70 et S 1,60, pattes L 1,33,
# métal S 2,05 (selle : 4,5 % de la bête, trop peu)
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : corps L 1,37, tête S 1,38, métal S 1,44 ;
# gains précédents multipliés par : corps L × 1,184, tête S × 1,192, métal S × 1,22
GAINS_JEU = {"corps": (1.403, 1.0), "tete": (0.851, 1.552), "pattes": (1.164, 1.0), "metal": (1.0, 1.858)}
# 1.54 (A2n, captures du jeu 1.54.16) : le métal restait à S 1,37 (variante dédiée : 1,34). Coupé en deux d'après la
# texture, il mêle deux écarts opposés : l'acier des plaques à S 2,80 (photo 0,54, jeu 0,19) et le laiton, le bronze
# et l'engrenage à S 0,80 (déjà plus saturés que la photo). Sur la photo, les plaques d'épaule et de flanc arrière sont
# du fer rouillé : arêtes grises, faces brun rouille (médiane 89, 52, 22 ; teinte 27°) ; les nôtres étaient d'acier gris
# propre. Le jeu n'y est pour rien (capture 0,194, rendu 0,190 aux mêmes pixels). Monter encore le gain du métal aurait
# surtout poussé le laiton. Les plaques de flanc et de croupe passent donc en fer rouillé (FER_ROUILLE : même luma par
# ton que l'acier d'avant, arête haute grise, faces brun rouille), sans changer de gain ; le laiton, le bronze,
# l'engrenage et la chaudière ne bougent pas. Prévu : métal S 1,04 (acier seul 1,28, laiton 0,80). None : acier gris de
# la 1.54.16 (a1_acier reteinté à 28°, saturation 0,18)
FER_ROUILLE = "sanglier_fer_rouille"
montlib.PAL["sanglier_fer_rouille"] = ["#c6b9ae", "#be9c81", "#ad825f", "#926a49", "#73533a"]
FER = dict(pal=FER_ROUILLE) if FER_ROUILLE else {}
NARINE = (1.6, 1.9)   # narines : largeur, hauteur (1.52 : 2 x 3)
GARROT_UP = 4.5
SOIES_DZ, SOIES_H = 5.0, 1.0  # recul de la crête de soies, hauteur des soies (facteur)
CRANE = (7.0, -17.0)  # crâne : demi-largeur, arrière (1.52 : la tête agrandie, levée, ne touche pas les épaulières)
GZ1_K = 0.4           # l'arrière du garrot avance de GZ1_K x GARROT_UP (jambes du cavalier)
JM, CANON_K, ROT_D, ROT_DZ = 0.45, 0.9, 0.12, 0.3

# palettes : fourrure brun moyen (corps, cou), brun gris (tête), pattes brunes, sabots sombres
FOURRURE, TETE, PATTE = "a1_sanglier_brun", "sanglier", "sanglier_patte"
ACIER_CLAIR = dict(pal="acier_clair", rust=0.05, tone=1)


def patte(m, body, nm, s, z, front):
    """Patte de sanglier (1.51, d'après la photo ; 1.52 : articulation sans fente) : os nm au centre de l'épaule ou de la
    hanche, os nm_low au centre du genou (avant) ou du jarret (arrière). Haut gros et rond (avant-bras ; derrière, jambon)
    qui s'arrête au-dessus de l'articulation, fût droit qui descend sous le pivot ; articulation en tambour octogonal porté
    par le bas (un second, à peine plus petit, par le haut), genouillère d'acier rivetée devant ; canon né dans le tambour,
    plus étroit que lui ; pied à deux onglons sombres séparés par une fente, talon et deux ergots en arrière, à plat au
    sol."""
    x = s * LEG_X
    y0 = LEG_Y + DY
    b = m.bone(nm, body, (x, y0, z))
    F = dict(pal=PATTE)
    if front:
        J, jz = KNEE, z - 0.6
        wu, du = 7.8, 7.4
    else:
        J, jz = HOCK, z + 1.4
        wu, du = 7.0, 7.0
    wc, dc = 7.2, 7.6 * CANON_K                  # haut du canon
    A = max(du, dc) / 2 + JM
    ybas = J - 0.35 * A
    if front:
        cone(m, b, nm + "_haut", (x, y0 + 0.6, z + 0.3), (x, J + A + 1.3, jz), (9.2, 9.6), (wu + 0.6, du + 0.6), 2.2, "fur",
             n=2, dens=0.7, **F)
        cone(m, b, nm + "_avant_bras", (x, J + A + 1.6, jz), (x, ybas, jz), (wu, du), (wu, du), 1.8, "fur", n=1, **F)
    else:
        cone(m, b, nm + "_cuisse", (x, y0 + 1.8, z - 0.8), (x, J + A + 1.3, z + 0.6), (9.4, 10.6), (8.6, 9.4), 2.6, "fur", n=2,
             dens=0.7, **F)
        cone(m, b, nm + "_jambe", (x, J + A + 1.6, jz), (x, ybas, jz), (wu, du), (wu, du), 1.8, "fur", n=1, **F)
    # bourrelet de fer sur le raccord (au-dessus de la fenêtre du contrôle des fentes)
    bloc(m, b, nm + "_bourrelet", (x, J + A + 1.45, jz), (wu + 0.9, 0.8, du + 0.8), 1.5, "fer")
    hx = max(wu, wc) / 2
    tambour(m, b, nm + "_rotule", (x, J, jz + ROT_DZ), A - ROT_D, hx + 0.1, "fur", dens=0.5, **F)
    lo = m.bone(nm + "_low", b, (x, J, jz))
    tambour(m, lo, nm + ("_genou" if front else "_jarret"), (x, J, jz), A, hx + 0.22, "fur", bias=0.15, **F)
    if front:  # genouillère d'acier rivetée devant le genou
        m.cbox(lo, nm + "_genouillere", (x, J + 0.2, jz - A - 0.3), (5.2, 3.8, 0.7), "acier_riv", rust=0.0, border=("bronze", 1))
    else:      # plaque d'acier sur le côté du jarret
        m.cbox(lo, nm + "_plaque", (x + s * (hx + 0.5), J + 0.3, jz), (0.7, 3.4, 4.6), "acier_riv", rust=0.0, border=("bronze", 1))
    fz = jz if front else z + 0.4
    # (canon qui s'affine vers le bas : au pli, son dos reste dans l'ombre du tambour)
    cone(m, lo, nm + "_bas", (x, J, jz), (x, 2.4, fz), (wc, dc), (6.6, 6.2), 1.6, "fur", n=2, **F)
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
    "a1_laiton": (33, 0.62), "a1_bronze": (30, 0.6), "a1_groin": (28, 0.45), "a1_groin_rose": (19, 0.45),
    "a1_oreille_rose": (22, 0.5), "a1_oreille_grise": (28, 0.10), "a1_oreille": (29, 0.52), "a1_ivoire": (34, 0.30), "a1_sabot": (29, 0.12), "a1_cuir": (23, 0.66),
    "a1_cuir_rouge": (22, 0.69), "a1_toile": (34, 0.3),
}
TEINTES = {"cuir_rouge": "a1_cuir"}  # selle de cuir brun ; oreilles brun clair (1.53, photo ; grises en 1.52)
GAIN_FIXE = (
    (("groin",), GROIN_GAIN),
    (("oreille",), 1.35),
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
    # (1.52) garrot plus haut et plus massif (photo), devant les jambes du cavalier
    GZ1 = -10.8 - GZ1_K * GARROT_UP
    m.rbox(body, "corps_garrot", (-HW + 2.8 - 0.4 * GARROT_UP, BACK + 3.0, -14.0 - 0.5 * GARROT_UP),
           (HW - 2.8 + 0.4 * GARROT_UP, BACK + 5.6 + GARROT_UP, GZ1), "fur", c=1.4, axis="z", diag=False, pal=FOURRURE)
    m.rbox(body, "corps_bosse_pente", (-HW + 2.2, BACK + 0.6, -7.2), (HW - 2.2, BACK + 2.6, -4.6), "fur", c=1.0, axis="z", diag=False,
           pal=FOURRURE, rot=(-24, 0, 0), origin=(0, BACK + 1.6, -5.9))
    m.rbox(body, "corps_croupe", (-HW + 1.0, BACK - 0.8, 8.6), (HW - 1.0, BACK + 0.8, Z1), "fur", c=1.4, axis="z", diag=False,
           pal=FOURRURE)
    # crête de soies sombres sur la bosse, plus hautes au sommet ; (1.52) derrière le garrot rehaussé, hors du passage de
    # la tête levée
    for i in range(8):
        z = -12.0 - 0.5 * GARROT_UP + SOIES_DZ + i * 1.05
        h = (1.6 + 0.8 * (1 - abs(i - 2) / 5)) * SOIES_H
        y0 = BACK + 5.4 + GARROT_UP if z + 0.5 <= GZ1 else BACK + 3.2 - 0.25 * (z + 10.8)
        m.box(body, "soies", (-0.9, y0, z), (0.9, y0 + h, z + 1.0), "fur", pal="noir", rot=(-18, 0, 0))
    # ------------------------------------------------------------------ armure de flanc : plaques d'épaule d'acier gris
    for s, k in SIDES:
        xin = s * HW
        # plaque d'épaule, plus haute que la plaque arrière ; les deux descendent sous la ligne du ventre
        PROF_AV = ((8.4 + DX, 29.6), (10.3 + DX, 27.0), (10.3 + DX, 13.2), (9.0 + DX, PB))
        PROF_AR = ((8.6 + DX, 27.6), (10.3 + DX, 25.4), (10.3 + DX, 13.2), (9.0 + DX, PB))
        arc_plates(m, body, "plaque_av_" + k, s, PROF_AV, Z0 + 1.0, -0.8, 1.3, "acier_riv", wrap=(40, 0), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.1, **FER)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF_AR, 4.2, Z1 + 0.6, 1.3, "acier_riv", wrap=(0, 40), end_len=2.6,
                   border=("bronze", 1), rivet_step=5, rust=0.1, **FER)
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
              "acier_riv", rust=0.1, border=("bronze", 1), **FER)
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
    m.rbox(head, "crane", (-CRANE[0], 17.4, -26.6), (CRANE[0], 29.2, CRANE[1]), "fur", c=2.4, axis="z", pal=TETE)
    m.rbox(head, "joue", (-9.4, 11.0, -28.4), (9.4, 21.2, -22.0), "fur", c=1.8, axis="z", pal=TETE)
    # museau qui s'allonge et s'affine sous la plaque de chanfrein (bloc incliné comme elle), mâchoire, babines
    plaque_inclinee(m, head, "museau", (0, 16.5, -27.4), (12.2, 7.6, 8.8), -38, "fur", pal=TETE)
    m.rbox(head, "museau_avant", (-6.0, 9.0, -32.6), (6.0, 16.4, -27.6), "fur", c=1.3, axis="z", diag=False, pal=TETE)
    m.rbox(head, "machoire", (-6.8, 7.4, -32.4), (6.8, 11.8, -23.6), "fur", c=1.3, axis="z", diag=False, pal=TETE, bias=0.2)
    m.box(head, "levre", (-7.0, 11.3, -32.5), (7.0, 11.7, -23.6), "noir")
    # groin : grand disque plat brun orangé (1.53 ; beige rosé avant) tourné vers l'avant et un peu vers le bas, deux narines
    n0 = len(m.elements)
    gk, gy = GROIN_K, 11.2                                   # (1.54.6 : × GROIN_K en largeur et en hauteur autour du centre)
    m.rbox(head, "groin", (-6.0 * gk, gy - 3.8 * gk, -35.6), (6.0 * gk, gy + 3.8 * gk, -32.0), "fur", c=1.4 * gk, axis="z",
           pal="sanglier_groin", cell=2)
    m.rbox(head, "groin_disque", (-5.4 * gk, gy - 3.2 * gk, -36.1), (5.4 * gk, gy + 3.2 * gk, -35.5), "fur", c=1.3 * gk, axis="z",
           pal="sanglier_groin", cell=2)
    nw, nh = NARINE
    for x in (-2.3 * gk, 2.3 * gk):
        m.box(head, "narine", (x - nw / 2, 11.3 - nh / 2, -36.25), (x + nw / 2, 11.3 + nh / 2, -36.0), "noir")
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
        # défenses (1.52 : cinq tronçons effilés recourbés vers le haut, jusqu'au-dessus de l'œil)
        # (1.53) en L comme sur la photo : racine carrée qui sort du flanc du museau juste derrière le groin, fût épais
        # qui monte droit à côté du museau, un peu vers l'extérieur, et s'arrête sous la visière, bout plus étroit
        yt, th = DEFENSES
        m.cbox(head, "defense_" + k, (s * 7.2, 9.9 + DEF_HAUT, -31.5 - DEF_AV), (4.8, 2.8, th + 0.4), "ivoire_blanc")
        # (1.54.6) fût effilé : trois tronçons de plus en plus minces, chacun posé au bout du précédent et plus penché
        p = np.array([s * 8.7, 8.9 + DEF_HAUT])
        for i_, (ep, ln, an) in enumerate(zip(DEF_EP, DEF_L, DEF_A)):
            ln = ln - DEF_HAUT if i_ == 0 else ln
            u = np.array([s * np.sin(np.radians(an)), np.cos(np.radians(an))])
            c = p + u * ln / 2
            m.cbox(head, "defense_" + k, (c[0], c[1], -31.1 - DEF_AV), (ep, ln, ep - 0.2), "ivoire_blanc", rot=(0, 0, -s * an))
            p = p + u * (ln - 0.3)
        m.box(head, "orbite_" + k, (min(s * 9.3, s * 9.5), 17.4, -27.8), (max(s * 9.3, s * 9.5), 20.6, -24.6), "noir")
        eye(m, head, "glow_eye_" + k, (s * 9.45, 19.0, -26.2), s, size=(2.6, 2.4), frame=None)
        for i in range(4):  # rangée de clous dorés le long de la mâchoire
            m.cbox(head, "joue_clou_" + k, (s * 9.5, 13.6, -27.2 + i * 1.4), (0.4, 0.8, 0.8), "laiton")
        # oreilles pointues plantées en haut et à l'arrière, tournées vers l'extérieur ; brun clair (1.53, photo ; grises en 1.52)
        o = (s * 7.8, 29.0, -20.8)
        ear = m.bone("ear_" + k, head, o)
        r = (25, -s * 30, -s * 40) if OREILLE_R is None else (OREILLE_R[0], -s * OREILLE_R[1], -s * OREILLE_R[2])
        ox, oz = o[0], o[2]
        m.box(ear, "oreille_" + k, (ox - 2.8, 28.8, oz - 0.7), (ox + 2.8, 33.2, oz + 0.7), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_mi_" + k, (ox - 2.0, 33.0, oz - 0.6), (ox + 2.0, 35.4, oz + 0.6), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_pointe_" + k, (ox - 1.0, 35.2, oz - 0.5), (ox + 1.0, 37.2, oz + 0.5), "fur", pal="peau_oreille", rot=r, origin=o)
        m.box(ear, "oreille_creux_" + k, (ox - 2.0, 29.6, oz - 0.95), (ox + 2.0, 34.6, oz - 0.65), "fur", pal="peau_oreille", rot=r,
              origin=o, bias=0.25)
        if OREILLE_K != 1.0:  # (1.53) oreilles plus petites, autour de leur pivot (qui ne bouge pas)
            for e in ear.children:
                e.frm, e.to = (list(np.asarray(o) + (np.asarray(p_) - np.asarray(o)) * OREILLE_K) for p_ in (e.frm, e.to))
    # tête agrandie autour du haut de la nuque : plus large (front), plus haute vers le bas et plus longue vers l'avant ; le
    # dessus du crâne reste sous le garrot
    agrandir(m, head, HEAD_KX, HEAD_K, (0, HEAD_AY, -15.6))
    if HEAD_DY or HEAD_DZ:
        m.translate_bone(head, (0, HEAD_DY, HEAD_DZ))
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
    # 1.54 (V1e) : faces confondues (pattes, plaques, défenses, harnais) reculées par crans de 0,06 px, comme l'ours et
    # le loup ; huit passes, après la peinture (l'atlas ne change pas). net : une face déjà devant, même de 0,02 px, le
    # reste (les coins des tambours d'articulation derrière le noyau et la tranche : membres.tambour)
    # 1.54.6 (V1g) : quatre grilles de tampons (une fente fine vue ou non selon la boîte englobante du modèle)
    # 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, éclairage d'entité du jeu, cap moyen) :
    # la moitié de l'écart à la photo, seulement au-delà de 20 %, zones stables d'au moins 5 % (règle de la V2j)
    gains_jeu(m, GAINS_JEU, pieces={"defense": (DEF_ECLAIR, 1.0)})
    scintillement.corriger_montlib_apres_peinture(m, passes=8, net=0.005, grilles=4)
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
