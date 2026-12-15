"""Raptor mécanique (raptor_mecanique, 1.50.0, équipe A1) : planche de référence, case 5.

Bipède haut et mince : corps horizontal gris et rouille, long cou en S, grosse tête carrée grise à mâchoire brune et
dents blanches, grand œil mécanique turquoise dans une bague dorée, plaque dorée sur le museau ; petits bras griffus ;
engrenage doré au flanc, selle de cuir et rouleaux, poignée en arceau devant la selle ; longue queue droite à crête
dorsale ; cuisses blindées, jambes brunes, pieds à longues griffes d'ivoire.

Proportions relevées sur la case 5 (ventre à 18 px du sol) : corps 12 px de haut, sommet du crâne à 2,4 fois la hauteur
du ventre, tête 19 px de long, queue de 30 px (raccourcie à 22 px pour l'allure trapue de la case).

1.52 (photo) : debout plutôt qu'accroupi : jambes plus longues et plus verticales, tête plus grosse, dents plus longues,
cou plus haut, queue plus longue, bras plus gros ; chevilles en tambour sans fente. 1.52b : corps rehaussé de 7 px et
dos d'1 px (seat_0 de 35,2 à 43,2), genou et cheville hauts (cuisse et tibia courts, long métatarse), poitrail plus
profond et plus en arrière, cou un peu dressé, mâchoire ouverte à 10°.

1.53 (gros plans de la photo, équipe A2) : par les cubes seuls (os, pivots, seat_0 et pieds inchangés) : bouche presque
fermée à petites dents carrées, mâchoire plus profonde, museau en boîte, lunette plus grande ; bras pendants ; queue plus
longue et plus épaisse en bas, crête plus basse ; cuir de la selle et bas des jambes plus clairs.
"""
import os
import sys

import numpy as np

import montlib
import teinte
from membres import bloc, cone, seg, tambour
from pieces import SIDES, arc_plates, bedroll, saddle

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "V1"))
import scintillement  # noqa: E402  (1.54, V1e : faces confondues, outil partagé de l'équipe V1)

ID = "raptor_mecanique"

BELLY, BACK = 17.4, 33.0  # 1.52b : ventre et dos (le dos monte d'1 px : seat_0 aussi)
HW = 7.0
Z0, Z1 = -7.5, 11.5    # 1.52b : poitrail reculé, croupe allongée (silhouette de la photo)
HIP = (6.2, 20.8, 4.0)
KNEE_Y = 18.4         # genou (fixe dans l'os leg_*) ; 1.52b : haut, sous le ventre
ANKLE_Y = 12.5        # jarret : centre de l'os leg_*_low ; 1.52b : haut, long métatarse dessous (photo)
DY = 7.0              # rehausse du corps (1.52b : jambes plus longues ; seat_0 monte d'autant, plus 1 px du dos)
HEAD_S, HEAD_DY, HEAD_DZ = 1.2, -2.8, -4.7  # échelle et décalage de la tête (silhouette de la photo)
TOE_L, LEG_D = 1.5, 3.5  # longueur des doigts (facteur), épaisseur ajoutée au bas de la jambe (z)
# 1.52 (photo : raptor dressé) : jambes plus droites ; 1.52b : genou haut sous le ventre et cheville haute, donc long
# métatarse presque vertical ; cheville en tambour sans fente (marge du tambour, profondeur du haut du métatarse,
# retrait et recul du tambour du haut)
KZ, AZ = 2.1, 0.5
JM, MET_K, ROT_D, ROT_DZ = 0.45, 0.9, 0.12, 0.3
TEETH_K = 0.8          # longueur des dents (facteur ; 1.53 : petites dents carrées de la photo, 1,75 en 1.52b)
# ouverture de la mâchoire (degrés ; 1.53 : bouche presque fermée de la photo, 10° en 1.52b : la mâchoire n'a pas d'os
# enfant, seuls ses cubes tournent), amincissement du dessous de la mâchoire
JAW_OPEN, JAW_T = 4.0, 1.5
NECK_UP = 2.4          # haut du cou relevé (cou un peu dressé) ; la tête monte d'autant, puis de HEAD_DY
TAIL_K = 1.09          # longueur de la queue (facteur)
ARM_S, ARM_DZ, ARM_DX, CHEST_DY = 1.5, 2.6, 0.5, 3.5  # bras : échelle, avancée, écart ; bas du poitrail abaissé
# 1.53 (A2e, gros plans de la photo) : par les cubes seuls, os et pivots inchangés
JAW_D = 1.6     # mâchoire plus profonde (px vers le bas, avant l'agrandissement de la tête) : bloc de bronze de la photo
MUSEAU_H = 1.0  # museau en boîte (photo) : dessus du bout du museau relevé (px), la plaque de laiton suit
OEIL_K = 1.3    # lunette plus grande (photo) : verre et bague agrandis autour du centre de l'œil
# bras pendants (photo) : cubes du bras tournés vers le bas autour du pivot de l'épaule, puis avant-bras et main encore
# pliés vers le bas autour du coude (degrés ; le bras plus bas toucherait le flanc du cou tourné de 25°)
ARM_ROT, COUDE_ROT = -10.0, -30.0
# 1.54 (A2h, revue V2i : bras de 17,6 px qui pendent à mi-jambe ; photo : petits bras repliés sous le poitrail) :
# avant-bras raccourci (facteur de longueur, vers le coude) et replié de AVANT_BRAS_PLI degrés de plus vers le haut
# autour du coude (1 et 0 : comme en 1.53). V2 proposait 0,66 (8,3 → 5,5 px) et 45° : les griffes entraient alors de
# 1,24 px dans la mâchoire à la pose « mange, tête tournée de 25° » ; à 0,6 (5 px) et 35°, elles l'effleurent sans y entrer
AVANT_BRAS_K, AVANT_BRAS_PLI = 0.6, 35.0
SELLE_GAIN = 0.75  # cuir de la selle et des rouleaux plus clair (gain fixe, hors calage par bandes ; None : comme avant)
# queue plus épaisse vers le bas (px, par tronçon : sa moitié avant, sa moitié arrière ; le dessus ne bouge pas) ; rien à
# la racine, qui entrerait dans la croupe quand la queue se lève
TAIL_BAS = ((0.0, 1.0), (0.6, 0.4))
TAIL_K3 = 1.5   # bout de queue (os tail_3) allongé autour de son pivot (photo : longue queue qui sort du cadre)
CRETE_K = 0.6   # crête de bronze de la queue plus basse (photo)
MACHOIRE_GAIN = 0.75  # mâchoire brun orangé clair de la photo (gain fixe ; None : calage par bandes)
LEVRE_GRISE = True    # lèvre du haut grise comme le museau (photo : les dents du haut sortent du gris)
# 1.54 (mâchoires) : gencive et palais rouge sombre, branche montante et joues sur la charnière, pivot de jaw à la
# charnière (False : comme en 1.53)
MACHOIRES = True
JOUE_Y = 29.8        # bas de la joue (sous le coin arrière de la mâchoire, qui recule en s'ouvrant)
PALAIS_Y = 33.35     # bas du palais (1.54.1 : 33.6, jour de 0,2 px au bout du museau bouche fermée ; 0,1 px au plus)
BRAS_GAIN = (0.65, 0.6)  # bras ; avant-bras et mains gris-brun de la photo au lieu de presque noirs (gains fixes ; None : comme avant)
POITRAIL_GRIS = 0.65  # poitrail gris (photo) au lieu d'une dalle brun sombre devant les cuisses (gain fixe ; None : comme avant)
COU_GAIN = 0.58       # cou d'un gris plus sombre que la tête (photo ; gain fixe, None : celui du corps)
VENTRE_GAIN = 0.75    # dessous du ventre brun orangé plus clair (gain fixe ; None : calage par bandes)
# 1.54 (A2h, photo) : jambes fines et lisibles par les cubes seuls (os, pivots, pieds et empreinte au sol inchangés) :
# cuisse grise musclée qui sort sous le ventre, genou de bronze plus bas et plus en avant, tibia fin en biais vers
# l'arrière, cheville en tambour qui dépasse, métatarse fin, doigts plus minces et séparés (False : comme en 1.53)
PATTES_FINES = True
GENOU_YZ = (22.2, 0.0)        # genou (dans l'os leg_*, pas un os) : 22,6 / 1,9 avant
GENOU_A = 2.4                 # rotule de bronze : demi-hauteur du tambour
CUISSE_WD = ((7.8, 9.6), (5.6, 6.2))  # cuisse : section en haut, au genou (x, z) ; (7,8, 9,6) / (6,4, 7,0) avant
CUISSE_DX = 0.9               # cuisse un peu en dehors : elle bombe sous les plaques du flanc (photo)
TIBIA_WD = ((5.2, 5.6), (4.4, 4.8))   # tibia : section au genou, au-dessus de la cheville (9,9 de profondeur avant)
META_WD = ((4.4, 4.6), (4.0, 4.2))    # métatarse : en haut, en bas (8,5 de profondeur avant)
META_DZ = -1.6                # bas du métatarse avancé sur la base des doigts (photo : métatarse en biais vers l'avant)
CHEVILLE_JM, CHEVILLE_X = 0.65, 2.7  # cheville : marge du tambour sur le tibia, demi-largeur en x (3,05 avant)
TIBIA_FUT, TIBIA_FUT_DZ = 2.0, 0.8    # fût vertical du bas du tibia : hauteur au-dessus du tambour, avance du raccord
# laiton de la photo, disparu en jeu (revue V2i : cuisse à luma 47 contre 96) : plaque de laiton sur le dehors de la cuisse,
# de t0 à t1 le long de la cuisse (de la hanche au genou), plaque de hanche en laiton (None : acier comme avant)
CUISSE_LAITON = (0.1, 0.95)
DOIGT_W = 1.9                 # largeur des doigts (2,5 avant) ; longueur, éventail et griffes inchangés
# 1.54 (A2l, revue V2m) : pattes moins grêles (de profil, la bête ressemblait à un héron ; sur la photo, la cuisse fait
# environ le quart de la hauteur) : sections des cuisses × CUISSE_K, des tibias et des métatarses × JAMBE_K ; les tambours
# du genou et de la cheville suivent les tibias (× JAMBE_K) pour rester plus larges qu'eux. Os, pivots, genou, longueurs
# et pieds (doigts, griffes, ergot) inchangés. 1, 1 : comme en 1.54.14
CUISSE_K, JAMBE_K = 1.5, 1.3
CUISSE_WD = tuple(tuple(v * CUISSE_K for v in wd) for wd in CUISSE_WD)
TIBIA_WD = tuple(tuple(v * JAMBE_K for v in wd) for wd in TIBIA_WD)
META_WD = tuple(tuple(v * JAMBE_K for v in wd) for wd in META_WD)
GENOU_A, GENOU_X = GENOU_A * JAMBE_K, 2.9 * JAMBE_K
CHEVILLE_X = CHEVILLE_X * JAMBE_K
# départ de la cuisse au-dessus de la hanche, dans le corps (1,6 en 1.54.14) : plus épais, le haut caché de la cuisse
# entrait de 0,83 px dans une dent de l'engrenage du flanc, pattes à ±35° (verif.py)
CUISSE_Y0 = 0.0

GRIS = {"pal": "raptor_gris", "cell": 3}


def obeam(m, bone, name, a, b, wd, mat, c, **kw):
    """Poutre à section octogonale (deux poutres croisées, arêtes abattues de c) : membres et queue arrondis."""
    w, d = wd
    m.beam(bone, name, a, b, (w - 2 * c, d), mat, **kw)
    m.beam(bone, name + "_l", a, b, (w, d - 2 * c), mat, **kw)
BRUN = {"pal": "raptor_brun", "cell": 3}


# teinte (1.50.3) : gains de luminance par hauteur (px, gain), calés par bandes sur la photo ; palettes propres à l'animal
GAINS = ((7.2, 0.499), (21.5, 0.282), (35.8, 0.458))
# teintes de la photo (1.51) : (teinte en degrés, saturation) mesurées par zones sur la photo, appliquées aux palettes
PHOTO = {
    "a1_raptor_tete": (29, 0.18), "a1_raptor_gris": (27, 0.18), "a1_acier": (28, 0.18), "a1_acier_sombre": (28, 0.18),
    "a1_fer": (28, 0.15), "a1_laiton": (34, 0.75), "a1_bronze": (31, 0.66), "a1_raptor_brun": (28, 0.46),
    "a1_raptor_doigt": (31, 0.25), "a1_ivoire": (34, 0.27), "a1_raptor_ventre": (27, 0.58), "a1_cuir": (26, 0.62),
    "a1_raptor_bras": (28, 0.3), "a1_bois": (27, 0.45),
}
TEINTES = {}
LEG_GAIN = 0.95  # 1.54 (A2h, revue V2i : +40 % en jeu) ; gain du brun des jambes (tibia, métatarse ; doigts un peu plus sombres ; 1.53 : 0,62 avant, plus clair)
GRIS_GAIN = 0.82  # gain commun du gris (corps, cuisses, cou, queue, tête)

def sous_cubes(b):
    out = []
    for ch in b.children:
        out += sous_cubes(ch) if isinstance(ch, montlib.Bone) else [ch]
    return out


def etirer(m, bone, ax, k, ref):
    """Étire (k > 1) ou raccourcit tout ce que porte un os le long de l'axe ax autour de ref : centres et pivots, et taille
    des cubes qui ne tournent pas autour d'un autre axe."""
    others = [i for i in range(3) if i != ax]

    def walk(b):
        for ch in b.children:
            if isinstance(ch, montlib.Bone):
                ch.pivot[ax] = ref + (ch.pivot[ax] - ref) * k
                walk(ch)
            else:
                c = (ch.frm[ax] + ch.to[ax]) / 2
                free = all(abs(ch.rot[i]) < 1e-6 for i in others)
                hl = (ch.to[ax] - ch.frm[ax]) / 2 * (k if free else 1.0)
                d = (ref + (c - ref) * k) - c
                ch.frm[ax], ch.to[ax] = c + d - hl, c + d + hl
                ch.origin[ax] += d
    walk(bone)


def widen_sauf(m, bone, kx, sauf):
    """Élargit en x (autour de x = 0) ce que porte un os, sauf les os nommés : centres et pivots écartés, largeur des cubes
    sans rotation autour de y ou de z multipliée."""
    for ch in bone.children:
        if isinstance(ch, montlib.Bone):
            if ch.name in sauf:
                continue
            ch.pivot[0] *= kx
            widen_sauf(m, ch, kx, ())
        else:
            cx = (ch.frm[0] + ch.to[0]) / 2
            hw = (ch.to[0] - ch.frm[0]) / 2 * (kx if abs(ch.rot[1]) < 1e-6 and abs(ch.rot[2]) < 1e-6 else 1.0)
            d = cx * (kx - 1)
            ch.frm[0], ch.to[0] = cx + d - hw, cx + d + hw
            ch.origin[0] += d


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : tête S 1,88, pattes L 0,69 (cuisses claires) ; corps S 2,29 instable, pas appliqué
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : tête S 1,32, selle S 1,32, métal S 1,21 ;
# gains précédents multipliés par : tête S × 1,162, selle S × 1,159, métal S × 1,104
GAINS_JEU = {"tete": (1.0, 1.673), "pattes": (0.845, 1.0), "selle": (1.0, 1.159), "metal": (1.0, 1.104)}

def build():
    m = teinte.Modele(ID, gains=GAINS, remap=TEINTES, peint=True, photo=PHOTO)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    body = m.bone("body", m.root, (0, 24.0, 0))
    # ------------------------------------------------------------------ corps en goutte : gros au thorax, fin vers la queue
    m.rbox(body, "corps", (-HW, BELLY, Z0), (HW, BACK, 6.0), "fur", c=1.8, axis="z", diag=False, **GRIS)
    m.rbox(body, "corps_arriere", (-HW + 0.6, BELLY + 1.0, 5.0), (HW - 0.6, BACK - 0.4, Z1 + 0.4), "fur", c=1.6, axis="z", diag=False,
           **GRIS)
    m.rbox(body, "corps_croupe", (-HW + 1.8, BELLY + 2.6, Z1), (HW - 1.8, BACK - 1.0, Z1 + 2.2), "fur", c=1.4, axis="z", diag=False,
           **GRIS)
    m.rbox(body, "corps_poitrail", (-HW + 0.6, BELLY - 2.2 - CHEST_DY, Z0 - 2.0), (HW - 0.6, BACK - 1.2, Z0 + 4.0), "fur", c=1.8, axis="y",
           diag=False, **GRIS)
    m.cbox(body, "corps_poitrail_coin", (0, BACK - 1.6, Z0 - 0.6), (HW * 2 - 2.6, 2.4, 2.4), "fur", rot=(45, 0, 0), **GRIS)
    m.box(body, "corps_ventre", (-HW + 1.4, BELLY - 0.6, -7.0), (HW - 1.4, BELLY + 0.2, 8.0), "fur", **BRUN)
    # ------------------------------------------------------------------ plaques courbées grises rouillées, engrenage doré
    PROFIL = ((6.2, 31.8), (7.8, 29.8), (7.8, 22.2), (6.6, 19.8))
    for s, k in SIDES:
        xin = s * HW
        arc_plates(m, body, "plaque_av_" + k, s, PROFIL, Z0 - 0.4, -0.6, 1.0, "acier_riv", wrap=(40, 0), end_len=2.2,
                   border=("acier_sombre", 1), rust=0.5, rivet_step=4)
        arc_plates(m, body, "plaque_ar_" + k, s, PROFIL, 1.2, Z1 + 0.4, 1.0, "acier_riv", wrap=(0, 40), end_len=2.2,
                   border=("acier_sombre", 1), rust=0.5, rivet_step=4)
        # bande dorée entre les plaques, qui suit la courbe
        arc_plates(m, body, "bande_" + k, s, ((6.5, 32.0), (8.2, 30.0), (8.2, 22.0), (6.9, 19.4)), -0.8, 1.4, 1.4, "laiton")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * 1.0, 28.2, 6.8), "x", s, r=3.5, teeth=8, depth=1.0)
    # ------------------------------------------------------------------ selle, rouleaux, bidon, poignée en arceau
    sb, seat_y, seat_z = saddle(m, body, BACK + 0.4, -4.4, 5.6, 10.0, pommel_h=2.8, cantle_h=3.0)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW + 1.0), s * (HW + 1.7)), BACK - 4.6, -3.6), (max(s * (HW + 1.0), s * (HW + 1.7)), BACK + 0.8, 4.6),
               "cuir", c=1.2, axis="x", diag=False)
    bedroll(m, sb, (0, BACK + 2.2, 6.6), 10.0, 1.9, mat="cuir", straps="laiton")
    m.octo(sb, "bidon", (-(HW + 1.7), 26.4, -5.0), "y", 1.3, 3.6, "acier", rust=0.3)
    m.octo(sb, "bidon_bouchon", (-(HW + 1.7), 28.6, -5.0), "y", 0.7, 0.8, "fer")
    m.box(sb, "bidon_sangle", (-(HW + 1.0), 25.8, -5.5), (-(HW + 0.6), BACK + 0.6, -4.5), "cuir", stitch=False)
    # poignée : deux montants et une barre, en cuir sur armature de bois
    PH = BACK + 6.0  # poignée plus basse et plus étroite (silhouette de la photo, jambes du cavalier dégagées)
    m.beam(sb, "poignee_montant", (0, BACK + 0.6, -3.4), (0, PH, -3.8), (1.2, 1.2), "bois")
    m.beam(sb, "poignee_barre", (-1.7, PH, -3.8), (1.7, PH, -3.8), (1.0, 1.0), "cuir", stitch=False)
    for x in (-1.7, 1.7):
        m.cbox(sb, "poignee_bout", (x, PH, -3.8), (0.6, 1.3, 1.3), "laiton")
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    # ------------------------------------------------------------------ petits bras griffus, bien visibles devant le poitrail
    for s, k in SIDES:
        o = (s * 6.2, 24.4, -10.4)
        arm = m.bone("arm_" + k, body, o)
        # bras courts mais épais, coude en bas, avant-bras plié vers l'avant, main à trois griffes claires
        obeam(m, arm, "bras_" + k, (s * 6.2, 24.8, -10.4), (s * 6.6, 21.8, -12.8), (3.4, 3.8), "fur", 0.8, extra=0.8, **GRIS)
        # 1.54 (A2h) : avant-bras raccourci vers le coude (AVANT_BRAS_K) ; bracelet, main et griffes suivent
        e0 = np.array((s * 6.6, 21.8, -12.8))
        e1 = e0 + (np.array((s * 6.6, 21.0, -16.6)) - e0) * AVANT_BRAS_K
        dm = e1 - np.array((s * 6.6, 21.0, -16.6))
        obeam(m, arm, "avant_bras_" + k, e0, e1, (3.0, 3.2), "fur", 0.7, extra=0.6, pal="a1_raptor_bras", cell=3)
        m.cbox(arm, "bracelet_" + k, e0 + (np.array((s * 6.6, 21.5, -14.2)) - e0) * AVANT_BRAS_K, (3.7, 3.5, 1.0), "laiton",
               rot=(-12, 0, 0))
        m.rbox(arm, "main_" + k, np.array((s * 6.6 - 1.5, 19.9, -18.0)) + dm, np.array((s * 6.6 + 1.5, 22.0, -16.2)) + dm, "fur",
               c=0.5, axis="z", diag=False, pal="a1_raptor_bras", cell=3)
        for dx in (-1.0, 0.0, 1.0):
            m.beam(arm, "griffe_main_" + k, np.array((s * 6.6 + dx, 20.4, -17.9)) + dm,
                   np.array((s * 6.6 + dx * 1.1, 19.0, -19.2)) + dm, (0.8, 0.9), "ivoire_blanc")
            m.beam(arm, "griffe_main_" + k, np.array((s * 6.6 + dx * 1.1, 19.2, -19.1)) + dm,
                   np.array((s * 6.6 + dx * 1.1, 18.0, -18.9)) + dm, (0.6, 0.7), "ivoire_blanc")
        if ARM_S != 1.0:
            m.scale_bone(arm, ARM_S)
        if ARM_DZ or ARM_DX:
            m.translate_bone(arm, (s * ARM_DX, 0, -ARM_DZ))
        if ARM_ROT:
            m.rotate_elems(sous_cubes(arm), (ARM_ROT, 0, 0), arm.pivot)
        if COUDE_ROT:
            # coude : bout du bras (dessiné en (6,6 ; 21,8 ; −12,8)), suivi dans l'agrandissement, l'avancée et ARM_ROT
            o_ = np.asarray(o, float)
            cd = o_ + (np.array((s * 6.6, 21.8, -12.8)) - o_) * ARM_S + (s * ARM_DX, 0, -ARM_DZ)
            cd = montlib.rot_bb((ARM_ROT, 0, 0)) @ (cd - np.asarray(arm.pivot)) + np.asarray(arm.pivot)
            bas = [e for e in sous_cubes(arm) if e.name.startswith(("avant_bras_", "bracelet_", "main_", "griffe_main_"))]
            m.rotate_elems(bas, (COUDE_ROT + AVANT_BRAS_PLI, 0, 0), cd)
    # ------------------------------------------------------------------ cou en S, de plus en plus fin
    neck = m.bone("neck", body, (0, 26.4, -9.6))
    P = [np.array(p) for p in ((0, 24.6, -9.8), (0, 28.6, -13.6), (0, 32.6, -13.0), (0, 36.6, -14.4))]
    TH = ((7.0, 9.2), (7.0, 8.0), (6.2, 7.0))  # cou épais (photo)
    for n_ in range(3):
        a, b = P[n_], P[n_ + 1]
        w, d = TH[n_]
        m.beam(neck, "cou", a, b, (w - 1.6, d), "fur", extra=1.4, **GRIS)
        m.beam(neck, "cou_flanc", a, b, (w, d - 1.6), "fur", extra=1.0, **GRIS)
    m.beam(neck, "cou_gorge", (0, 24.4, -13.4), (0, 31.2, -17.2), (5.2, 1.8), "fur", **BRUN)
    # ------------------------------------------------------------------ tête allongée : crâne qui s'affine vers le museau
    head = m.bone("head", neck, (0, 36.4, -13.6))
    m.rbox(head, "crane", (-3.8, 35.0, -20.2), (3.8, 41.8, -12.6), "fur", c=1.2, axis="z", diag=False, **GRIS)
    m.box(head, "front", (-3.0, 41.4, -22.6), (3.0, 42.6, -13.4), "fur", **GRIS)
    m.rbox(head, "museau", (-3.2, 35.2, -26.2), (3.2, 40.6 + 0.5 * MUSEAU_H, -19.8), "fur", c=1.0, axis="z", diag=False, **GRIS)
    m.rbox(head, "museau_bout", (-2.6, 35.3, -31.0), (2.6, 39.0 + MUSEAU_H, -25.8), "fur", c=0.9, axis="z", diag=False, **GRIS)
    m.box(head, "levre_haut", (-3.25, 34.5, -26.0), (3.25, 35.5, -15.6), "fur", pal="raptor_brun", bias=0.1)
    m.box(head, "levre_haut_bout", (-2.65, 34.6, -30.8), (2.65, 35.5, -25.8), "fur", pal="raptor_brun", bias=0.1)
    for x in (-1.6, 1.6):
        m.box(head, "narine", (x - 0.5, 37.6, -31.25), (x + 0.5, 38.4, -30.9), "noir")
    # plaque dorée sur le museau, le long du profil, bandeau doré du casque
    m.beam(head, "plaque_museau", (0, 41.1, -20.4), (0, 39.3 + MUSEAU_H, -29.6), (3.4, 0.5), "laiton")
    m.box(head, "casque_bandeau", (-4.1, 41.6, -18.6), (4.1, 42.4, -16.6), "laiton")
    m.box(head, "casque_calotte", (-2.8, 42.5, -16.6), (2.8, 43.1, -13.2), "bronze")
    # dents du haut : une rangée sur chaque bord
    for i in range(7):
        z = -30.2 + i * 2.0
        hw = 2.3 if z < -25.8 else 2.9
        for s, k in SIDES:
            m.box(head, "dent", (s * hw - 0.45, 34.6 - 1.3 * TEETH_K, z), (s * hw + 0.45, 34.6, z + 0.9), "ivoire_blanc")
    # œil 2 × 2 dans un anneau fin, sous une arcade
    for s, k in SIDES:
        c = np.array([s * 3.85, 39.0, -17.6])
        g = m.bone("glow_eye_" + k, head, c)
        # lunette : grand verre turquoise dans une bague de laiton épaisse, en saillie sur le côté du crâne
        m.cbox(g, "glow_eye_" + k, c + (s * 0.25, 0, 0), (0.3, 2.5 * OEIL_K, 2.5 * OEIL_K), "lueur_turq")
        m.ring(head, "oeil_bague_" + k, c + (s * 0.35, 0, 0), "x", 1.65 * OEIL_K, 0.75 * OEIL_K, 0.7, "laiton", n=8)
        m.box(head, "arcade_" + k, (min(s * 3.0, s * 4.0), 41.2, -19.8), (max(s * 3.0, s * 4.0), 41.9, -15.4), "fur", **GRIS)
    # mâchoire légèrement ouverte, rangée de dents
    jaw = m.bone("jaw", head, (0, 33.8, -14.4))
    m.rbox(jaw, "machoire", (-3.0, 30.8 + JAW_T * 0.5 - JAW_D, -23.0), (3.0, 33.6, -14.4), "fur", c=0.8, axis="z", diag=False, **BRUN)
    m.rbox(jaw, "machoire_avant", (-2.4, 31.2 + JAW_T - JAW_D, -29.4), (2.4, 33.6, -22.6), "fur", c=0.7, axis="z", diag=False, **BRUN)
    for i in range(6):
        z = -28.8 + i * 2.1
        hw = 1.9 if z < -22.6 else 2.5
        for s, k in SIDES:
            m.box(jaw, "dent_bas", (s * hw - 0.45, 33.5, z + 0.5), (s * hw + 0.45, 33.5 + 1.1 * TEETH_K, z + 1.3), "ivoire_blanc")
    m.box(jaw, "langue", (-1.5, 32.9, -25.6), (1.5, 33.65, -15.2), "flat", pal="a1_langue", tone=1)  # langue rouge sombre
    if MACHOIRES:
        # 1.54 (mâchoires) : bouche pleine et charnière tenue. Gencive rouge sombre entre les dents du bas, jusqu'à leur
        # pointe (bouche fermée : on ne voit plus le fond entre les dents) ; branche montante à l'arrière, qui rentre
        # sous la joue : son arête basse arrière est la charnière (pivot de jaw, posé après les retouches de la tête)
        m.box(jaw, "langue_gencive", (-1.6, 32.9, -28.8), (1.6, 34.4, -14.8), "flat", pal="a1_langue", tone=2)
        m.box(jaw, "machoire_branche", (-2.7, 33.6, -15.8), (2.7, 35.4, -14.4), "fur", **BRUN)
        # palais rouge sombre sous la lèvre (bouche ouverte : on voit l'intérieur) ; joue grise de chaque côté, sur la
        # charnière, assez basse pour couvrir le joint jusqu'à 25° d'ouverture
        m.box(head, "palais", (-1.8, PALAIS_Y, -30.3), (1.8, 34.9, -15.0), "flat", pal="a1_langue", tone=3)
        for s, k in SIDES:
            m.box(head, "joue_" + k, (min(s * 2.75, s * 3.45), JOUE_Y + 1.8, -17.6), (max(s * 2.75, s * 3.45), 35.4, -12.4),
                  "fur", **GRIS)
            m.box(head, "joue_bas_" + k, (min(s * 2.75, s * 3.4), JOUE_Y, -16.4), (max(s * 2.75, s * 3.4), JOUE_Y + 1.8, -12.0),
                  "fur", **GRIS)
    m.rotate_bone(jaw, (-JAW_OPEN, 0, 0))
    # la tête est portée plus haut et plus en avant que son pivot : le cou en S se voit entre elle et le poitrail
    m.shift_cubes(head, (0, 2.6, -2.8))
    m.scale_bone(head, HEAD_S)  # tête qui domine (photo)
    m.translate_bone(neck, (0, 1.2, 0))
    # tête plus basse que la première version (silhouette de la photo) : le haut du cou en S la rejoint
    m.translate_bone(head, (0, -4.6 + HEAD_DY + NECK_UP, HEAD_DZ))
    # tête plus haute et moins longue (photo) : raccourcie en z, étirée en y autour du pivot ; bloc gris clair
    etirer(m, head, 2, 0.86, head.pivot[2])
    etirer(m, head, 1, 1.06, max(e.to[1] for e in sous_cubes(head)))  # le haut du crâne reste en place
    for e in sous_cubes(head):
        if e.opts.get("pal") == "raptor_gris":
            e.opts["pal"] = "a1_raptor_tete"
    if MACHOIRES:
        # pivot de jaw à la charnière : l'arête basse arrière de la branche montante, là où elle est après les retouches
        br = next(e for e in sous_cubes(jaw) if e.name == "machoire_branche")
        o = np.asarray(br.origin, float)
        h = np.array(((br.frm[0] + br.to[0]) / 2, br.frm[1], br.to[2]))
        jaw.pivot = [round(float(v), 4) for v in montlib.rot_bb(br.rot) @ (h - o) + o]
    m.beam(neck, "cou_haut", (0, 34.2, -14.2), (0, 37.2 + NECK_UP, -17.0), (5.8, 6.6), "fur", extra=1.2, **GRIS)
    m.beam(neck, "cou_haut_gorge", (0, 32.2, -16.2), (0, 34.8 + NECK_UP, -18.3), (4.4, 1.6), "fur", **BRUN)
    # ------------------------------------------------------------------ queue en tronçons qui s'affinent, crête dorsale
    # queue longue et horizontale, qui s'effile (photo)
    T = TAIL_K
    segs = (("tail", (0, 25.6, Z1 + 0.6), (0, 26.2, Z1 + 8.0 * T), ((7.8, 8.4), (6.6, 7.0))),
            ("tail_2", (0, 26.2, Z1 + 7.8 * T), (0, 26.6, Z1 + 14.4 * T), ((5.4, 5.8), (4.2, 4.6))),
            ("tail_3", (0, 26.6, Z1 + 14.2 * T), (0, 26.6, Z1 + 20.2 * T), ((3.2, 3.6), (2.0, 2.4))))
    par = body
    for i, (nm, p0, p1, ths) in enumerate(segs):
        b = m.bone(nm, par, p0)
        p0a, p1a = np.array(p0), np.array(p1)
        mid = (p0a + p1a) / 2
        # 1.53 : la base de la queue descend de TAIL_BAS (le dessus ne bouge pas : section plus haute, centre plus bas)
        b0, b1 = TAIL_BAS[i] if i < len(TAIL_BAS) else (0.0, 0.0)
        d0, d1 = np.array((0, -b0 / 2, 0)), np.array((0, -b1 / 2, 0))
        th0, th1 = (ths[0][0], ths[0][1] + b0), (ths[1][0], ths[1][1] + b1)
        obeam(m, b, "queue_%d" % (i + 1), p0a + d0, mid + d0, th0, "fur", (1.4, 1.1, 0.8)[i], extra=0.4, **GRIS)
        obeam(m, b, "queue_%d_fin" % (i + 1), mid + d1, p1a + d1, th1, "fur", (1.2, 0.9, 0.5)[i], extra=0.4, **GRIS)
        for j in range(3):
            t = (j + 0.5) / 3
            c = p0a + (p1a - p0a) * t
            th = ths[0] if t < 0.5 else ths[1]
            h = (1.6 - 0.35 * i) * CRETE_K
            m.cbox(b, "crete", c + (0, th[1] / 2 + h / 2 - 0.2, 0), (1.4, h, 1.8), "bronze", rot=(-20, 0, 0))
        par = b
    m.beam(par, "queue_pointe", (0, 26.6, Z1 + 20.2 * T - 0.2), (0, 26.5, Z1 + 20.2 * T + 1.4), (1.2, 1.4), "fur", **GRIS)
    # corps rehaussé de DY (jambes plus longues, comme sur la photo) ; seat_0 monte d'autant (1.52b : 35,2 + 8 au plus)
    if DY:
        m.translate_bone(body, (0, DY, 0))
    # ------------------------------------------------------------------ jambes d'oiseau digitigrades (1.51, d'après la photo)
    # hanche (os leg_*) -> cuisse ronde vers l'avant -> genou de bronze -> tibia brun vers l'arrière, piston de laiton
    # derrière -> jarret d'acier (os leg_*_low, centre de l'articulation) -> métatarse brun vers l'avant -> trois doigts
    # sombres en éventail à griffes d'ivoire crochues, ergot en arrière ; doigts à plat au sol
    for s, k in SIDES:
        hx = s * HIP[0]
        H = np.array((hx, HIP[1] + DY, HIP[2]))
        K = np.array((hx + s * 0.2, KNEE_Y + 0.6 * DY, HIP[2] - KZ))
        A = np.array((hx, ANKLE_Y + 0.25 * DY, HIP[2] + AZ))
        F = np.array((hx, 1.6, HIP[2] - 0.8))
        if PATTES_FINES:
            _patte_fine(m, body, s, k, H, A, F)
            continue
        leg = m.bone("leg_" + k, body, tuple(H))
        cone(m, leg, "cuisse_" + k, H + (0, 1.6, 0.4), K + (0, 0.6, 0.2), (7.8, 9.6), (6.4, 7.0), 2.2, "fur", n=2, **GRIS)
        # plaque de hanche grise, rivet doré
        m.octo(leg, "hanche_" + k, (hx + s * 3.55, H[1] - 1.2, HIP[2] - 0.6), "x", 2.6, 0.9, "acier", rust=0.0)
        m.cbox(leg, "hanche_rivet_" + k, (hx + s * 4.1, H[1] - 1.2, HIP[2] - 0.6), (0.3, 1.0, 1.0), "laiton")
        bloc(m, leg, "genou_" + k, tuple(K), (6.8, 3.2, 4.2), 1.3, "bronze")
        # (1.52) cheville sans fente : le tibia s'arrête au-dessus de la fenêtre de l'articulation ; un fût droit, pas plus
        # profond que le tambour, descend sous le pivot ; bague de laiton sur le raccord
        td1 = 5.4 + LEG_D
        md = 5.0 + LEG_D
        Aj = max(td1, md) / 2 + JM
        u = (A - K) / np.linalg.norm(A - K)
        Pt = A - u * (Aj + 1.2)
        cone(m, leg, "tibia_" + k, K, Pt, (6.0, 6.4 + LEG_D), (5.2, td1 + 0.3), 1.4, "fur", n=2, **BRUN)
        seg(m, leg, "tibia_bas_" + k, A + (0, Aj + 1.5, 0), A - (0, 0.35 * Aj, 0), 5.0, td1, 1.3, "fur", **BRUN)
        bloc(m, leg, "bague_tibia_" + k, tuple(A + (0, Aj + 1.3, 0)), (5.9, 0.9, td1 + 0.8), 1.4, "laiton")
        # piston le long de l'arrière du tibia : cylindre de laiton, tige d'acier
        nrm = np.array((0.0, u[2], -u[1]))  # normale vers l'arrière du tibia
        if nrm[2] < 0:
            nrm = -nrm
        p0 = K + nrm * 3.2 + u * 0.6
        p1 = A + nrm * 2.9 - u * 1.2
        pm = p0 + (p1 - p0) * 0.55
        seg(m, leg, "piston_" + k, p0, pm, 1.6, 1.6, 0.4, "laiton")
        m.beam(leg, "piston_tige_" + k, pm - u * 0.3, p1, (0.8, 0.8), "acier", rust=0.0)
        m.cbox(leg, "piston_attache_" + k, tuple(p0), (1.8, 1.0, 1.0), "acier", rust=0.0)
        # tambour du haut, à peine plus petit et un peu en arrière : à la foulée, le bas du tibia reste rond au pli
        tambour(m, leg, "cheville_rotule_" + k, tuple(A + (0, 0, ROT_DZ)), Aj - ROT_D, 2.6, "fur", dens=0.5, **BRUN)
        lo = m.bone("leg_%s_low" % k, leg, tuple(A))
        # cheville : tambour brun centré sur le pivot (rien ne dépasse de ses bouts : vue de face, le tibia est plus
        # large que lui à la foulée) ; le métatarse naît dedans, plus étroit
        tambour(m, lo, "jarret_" + k, tuple(A), Aj, 3.05, "fur", **BRUN)
        cone(m, lo, "metatarse_" + k, A, F + (0, 0.4, 0), (4.8, md * MET_K), (4.8, md), 1.1, "fur", n=2, **BRUN)
        bloc(m, lo, "pied_" + k, tuple(F + (0, -0.4, 0.4)), (6.0, 2.4, 4.2), 1.0, "fur", pal="a1_raptor_doigt", cell=3)
        for dx in (-1, 0, 1):  # trois doigts sombres en éventail, chacun terminé par une griffe d'ivoire épaisse et crochue
            ang = np.radians(24 * dx)
            ud = np.array([np.sin(ang), 0.0, -np.cos(ang)])
            r0 = np.array([hx + dx * 1.7, 1.2, F[2] - 0.6])
            r1 = r0 + ud * (4.8 if dx == 0 else 4.0) * TOE_L
            seg(m, lo, "doigt_" + k, r0, r1, 2.5, 2.4, 0.6, "fur", pal="a1_raptor_doigt", cell=3)
            # griffe en coin (photo) : talon haut au bout du doigt, pointe qui descend vers l'avant jusqu'au sol
            m.beam(lo, "griffe_" + k, r1 - ud * 0.4 + (0, 1.3, 0), r1 + ud * 0.9 + (0, 1.2, 0), (2.0, 2.4), "ivoire_blanc")
            m.beam(lo, "griffe_pointe_" + k, r1 + ud * 0.7 + (0, 1.6, 0), r1 + ud * 2.3 + (0, 0.62, 0), (1.4, 1.2), "ivoire_blanc")
        # ergot : petit doigt tourné vers l'arrière, au bas du métatarse, côté intérieur
        m.beam(lo, "ergot_" + k, (hx - s * 1.2, 3.2, F[2] + 2.2), (hx - s * 1.5, 1.4, F[2] + 3.8), (1.0, 1.1), "ivoire_blanc")
    # 1.53 : bout de queue allongé autour du pivot de tail_3 (pivot inchangé)
    if TAIL_K3 != 1.0:
        etirer(m, m.bones["tail_3"], 2, TAIL_K3, m.bones["tail_3"].pivot[2])
    # corps plus massif : élargi en x (selle, plaques et bras suivent ; jambes, cou et queue gardent leur place)
    for b in [m.bones["body"]]:
        widen_sauf(m, b, 1.1, {"leg_l", "leg_r", "neck", "tail"})
    # ventre, poitrail, dessous de la gorge, lèvres et mâchoire beige orangé
    for e in m.elements:
        if e.name.startswith(("corps_ventre", "corps_poitrail", "cou_gorge", "cou_haut_gorge", "machoire", "levre")):
            e.opts["pal"] = "a1_raptor_ventre"
        if LEVRE_GRISE and e.name.startswith("levre"):
            e.opts["pal"] = "a1_raptor_tete"
        if POITRAIL_GRIS is not None and e.name.startswith("corps_poitrail"):
            e.opts["pal"] = "a1_raptor_tete"
    for e in m.elements:  # couleurs franches, hors calage par bandes
        if e.name.startswith(("griffe", "dent", "ergot", "langue", "palais", "plaque_cuisse", "hanche_")):
            e.opts["gain_fixe"] = 1.0
        # bas des jambes : brun moyen de la photo (hors calage par bandes, que le gris du corps tire vers le bas)
        if e.name.startswith(("tibia_", "metatarse_", "jarret_", "cheville_rotule_")):
            e.opts["gain_fixe"] = LEG_GAIN
        if e.name.startswith(("pied_", "doigt_")):
            e.opts["gain_fixe"] = LEG_GAIN * 0.85
        # corps, cuisses, cou, queue et tête : un même gris moyen, hors calage (photo)
        if e.opts.get("pal") in ("raptor_gris", "a1_raptor_tete") or e.name.startswith(("cuisse_haut", "cuisse_")):
            e.opts["pal"] = "a1_raptor_tete"
            e.opts["gain_fixe"] = GRIS_GAIN
    for e in m.elements:  # 1.53 : mâchoire et bas des bras plus clairs (photo)
        if MACHOIRE_GAIN is not None and e.name.startswith("machoire"):
            e.opts["gain_fixe"] = MACHOIRE_GAIN
        if BRAS_GAIN is not None and e.name.startswith("bras_"):
            e.opts["gain_fixe"] = BRAS_GAIN[0]
        if BRAS_GAIN is not None and e.name.startswith(("avant_bras_", "main_")):
            e.opts["gain_fixe"] = BRAS_GAIN[1]
        if VENTRE_GAIN is not None and e.name.startswith("corps_ventre"):
            e.opts["gain_fixe"] = VENTRE_GAIN
        if POITRAIL_GRIS is not None and e.name.startswith("corps_poitrail"):
            e.opts["gain_fixe"] = POITRAIL_GRIS
        if COU_GAIN is not None and e.name.startswith(("cou_", "cou")) and not e.name.startswith(("cou_gorge", "cou_haut_gorge")):
            e.opts["gain_fixe"] = COU_GAIN
    if SELLE_GAIN is not None:  # 1.53 : cuir de la selle et des rouleaux plus clair (photo)
        for e in sous_cubes(m.bones["saddle"]):
            if e.mat in ("cuir", "cuir_rouge"):
                e.opts["gain_fixe"] = SELLE_GAIN
    # 1.54 (V1e) : faces confondues reculées par crans de 0,06 px, comme l'ours et le loup ; huit passes, après la
    # peinture (l'atlas ne change pas) ; net : une face déjà devant, même de 0,02 px, le reste (membres.tambour). La
    # mâchoire (os jaw), le palais et les joues ne bougent pas (jaw_check) : c'est l'autre face de la paire qui recule
    scintillement.corriger_montlib_apres_peinture(m, figer=_tient_la_machoire, passes=8, net=0.005)
    return m


def _patte_fine(m, body, s, k, H, A, F):
    """1.54 (A2h) : jambe d'oiseau fine, d'après la photo. Os leg_* à la hanche H, os leg_*_low à la cheville A (pivots
    de la 1.53) ; le genou n'est pas un os : il descend et avance (cuisse visible sous le ventre, tibia en biais vers
    l'arrière). Le bas du pied (doigts, griffes, ergot, sous 1,5 px) garde son empreinte : l'allure lit les mêmes
    valeurs."""
    hx = H[0]
    K = np.array((hx + s * 0.3, GENOU_YZ[0], GENOU_YZ[1]))
    leg = m.bone("leg_" + k, body, tuple(H))
    # cuisse grise musclée : de la hanche (dans le corps) au genou, en trois tronçons qui s'effilent
    v = (K - H) / np.linalg.norm(K - H)
    dx = np.array((s * CUISSE_DX, 0, 0))
    cone(m, leg, "cuisse_" + k, H + (0, CUISSE_Y0, 0.6) + dx, K - v * 0.5 + dx * 0.5, CUISSE_WD[0], CUISSE_WD[1], 2.0, "fur", n=3,
         **GRIS)
    # plaque de hanche grise, rivet doré
    xo = CUISSE_DX + (CUISSE_WD[0][0] + (CUISSE_WD[1][0] - CUISSE_WD[0][0]) / 6) / 2  # flanc du haut de la cuisse
    if CUISSE_LAITON:
        # plaque de laiton à reflet sur le dehors du haut de la cuisse, sous les plaques du flanc (photo), qui suit la
        # cuisse en s'effilant ; la plaque de hanche passe en laiton
        p0, p1 = H + (0, CUISSE_Y0, 0.6) + dx, K - v * 0.5 + dx * 0.5
        t0, t1 = CUISSE_LAITON
        w0, w1 = (CUISSE_WD[0][0] + (CUISSE_WD[1][0] - CUISSE_WD[0][0]) * tt for tt in (t0, t1))
        d_ = CUISSE_WD[0][1] + (CUISSE_WD[1][1] - CUISSE_WD[0][1]) * (t0 + t1) / 2
        a_ = p0 + (p1 - p0) * t0
        b_ = p0 + (p1 - p0) * t1
        a_[0] = b_[0] = hx + s * (CUISSE_DX + (w0 + w1) / 4 + 0.2)  # plaque droite (section non tournée), sur le flanc
        seg(m, leg, "plaque_cuisse_" + k, a_, b_, 0.6, d_ * 0.7, 0.25, "laiton", hl=1.25)
    m.octo(leg, "hanche_" + k, (hx + s * (xo + 0.3), H[1] - 1.2, HIP[2] - 0.6), "x", 2.6, 0.9,
           "laiton" if CUISSE_LAITON else "acier", rust=0.0)
    m.cbox(leg, "hanche_rivet_" + k, (hx + s * (xo + 0.85), H[1] - 1.2, HIP[2] - 0.6), (0.3, 1.0, 1.0), "laiton")
    # genou : rotule de bronze ronde (axe x), plus large que la cuisse et le tibia qui y entrent
    tambour(m, leg, "genou_" + k, tuple(K), GENOU_A, GENOU_X, "bronze")
    # tibia fin en biais vers l'arrière, du genou au-dessus de la cheville ; dessous, comme en 1.52 (cheville sans fente),
    # un fût droit et vertical, pas plus profond que le tambour, descend sous le pivot : vu de profil, rien du haut ne
    # dépasse en avant du tambour autour du pivot, le pli reste fermé ; bague de laiton sur le raccord
    td1, md = TIBIA_WD[1][1], META_WD[0][1]
    Aj = max(td1, md) / 2 + CHEVILLE_JM
    Pt = A + (0, Aj + TIBIA_FUT, -TIBIA_FUT_DZ)
    u = (Pt - K) / np.linalg.norm(Pt - K)
    cone(m, leg, "tibia_" + k, K + u * 0.8, Pt, TIBIA_WD[0], TIBIA_WD[1], 1.1, "fur", n=2, **BRUN)
    uf = (Pt - A) / np.linalg.norm(Pt - A)  # axe du fût, du pivot vers le raccord
    seg(m, leg, "tibia_bas_" + k, Pt + uf * 0.3, A - uf * (0.35 * Aj), TIBIA_WD[1][0] - 0.2, td1, 1.0, "fur", **BRUN)
    seg(m, leg, "bague_tibia_" + k, Pt - uf * 0.7, Pt + uf * 0.3, TIBIA_WD[1][0] + 0.6, td1 + 0.7, 1.1, "laiton")
    # piston le long de l'arrière du tibia : cylindre de laiton, tige d'acier, au ras du tibia
    nrm = np.array((0.0, u[2], -u[1]))
    if nrm[2] < 0:
        nrm = -nrm
    p0 = K + nrm * (TIBIA_WD[0][1] / 2 + 0.5) + u * 1.2
    p1 = Pt + nrm * (td1 / 2 + 0.45) - u * 0.6
    pm = p0 + (p1 - p0) * 0.55
    seg(m, leg, "piston_" + k, p0, pm, 1.3, 1.3, 0.3, "laiton")
    m.beam(leg, "piston_tige_" + k, pm - u * 0.3, p1, (0.7, 0.7), "acier", rust=0.0)
    m.cbox(leg, "piston_attache_" + k, tuple(p1), (1.6, 0.9, 0.9), "acier", rust=0.0)
    # tambour du haut, à peine plus petit et un peu en arrière : à la foulée, le bas du tibia reste rond au pli
    tambour(m, leg, "cheville_rotule_" + k, tuple(A + (0, 0, ROT_DZ)), Aj - ROT_D, CHEVILLE_X - 0.45, "fur", dens=0.5,
            **BRUN)
    lo = m.bone("leg_%s_low" % k, leg, tuple(A))
    # cheville : tambour brun centré sur le pivot, qui dépasse du tibia et du métatarse (articulation visible)
    tambour(m, lo, "jarret_" + k, tuple(A), Aj, CHEVILLE_X, "fur", **BRUN)
    cone(m, lo, "metatarse_" + k, A, F + (0, 0.5, META_DZ), META_WD[0], META_WD[1], 0.9, "fur", n=2, **BRUN)
    # boule du pied, sous le bas du métatarse, d'où partent les doigts
    bloc(m, lo, "pied_" + k, tuple(F + (0, -0.4, META_DZ + 0.3)), (4.6, 2.4, 4.0), 1.0, "fur", pal="a1_raptor_doigt", cell=3)
    for dx in (-1, 0, 1):  # trois doigts minces en éventail (base, longueur et griffes de la 1.53)
        ang = np.radians(24 * dx)
        ud = np.array([np.sin(ang), 0.0, -np.cos(ang)])
        r0 = np.array([hx + dx * 1.7, 1.2, F[2] - 0.6])
        r1 = r0 + ud * (4.8 if dx == 0 else 4.0) * TOE_L
        seg(m, lo, "doigt_" + k, r0, r1, DOIGT_W, 2.4, 0.5, "fur", pal="a1_raptor_doigt", cell=3)
        m.beam(lo, "griffe_" + k, r1 - ud * 0.4 + (0, 1.3, 0), r1 + ud * 0.9 + (0, 1.2, 0), (2.0, 2.4), "ivoire_blanc")
        m.beam(lo, "griffe_pointe_" + k, r1 + ud * 0.7 + (0, 1.6, 0), r1 + ud * 2.3 + (0, 0.62, 0), (1.4, 1.2), "ivoire_blanc")
    # ergot de la 1.53 (il borne le talon de l'empreinte), tenu au bas du métatarse par un petit doigt sombre
    seg(m, lo, "doigt_ergot_" + k, (hx - s * 0.9, 4.0, F[2] + 0.2), (hx - s * 1.2, 3.1, F[2] + 2.5), 1.4, 1.4, 0.3, "fur",
        pal="a1_raptor_doigt", cell=3)
    m.beam(lo, "ergot_" + k, (hx - s * 1.2, 3.2, F[2] + 2.2), (hx - s * 1.5, 1.4, F[2] + 3.8), (1.0, 1.1), "ivoire_blanc")


def _tient_la_machoire(e):
    """1.54 (V1e) : la mâchoire (os jaw et ses enfants), le palais et les joues, que la passe des faces confondues ne
    touche pas."""
    b = e.bone
    while b is not None:
        if b.name == "jaw":
            return True
        b = b.parent
    return e.name.startswith(("palais", "joue"))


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
