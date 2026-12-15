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
Passe 3 : loup plus bas et plus long (ventre descendu, seat_0 descendu de 0,6 px, hitch_0 inchangé) ; pattes plus
épaisses, les avant en ellipse longue et plus écartées, les arrière sous les roues dentées ; tête plus grosse, museau
beige-blanc bouche fermée et truffe noire au bout (mâchoire ouverte noire et blanche supprimée) ; collerette en masse grise
épaisse et douce, sans pointes isolées ; ligne du dos continue (bloc gris surélevé de l'arrière-train supprimé) ; oreilles
un peu plus basses et plus avancées ; queue plus tombante.
1.51 (V1, « montures parfaites ») : pattes digitigrades refaites en blocs nets aux arêtes abattues : avant, bras épais,
coude marqué derrière, avant-bras qui s'effile jusqu'au poignet, paturon penché vers l'avant, patte ronde sur quatre
doigts (ceux du milieu devant), griffes sombres, coussinet noir sous le talon ; arrière, cuisse ronde et musclée qui
avance jusqu'au genou, jambe qui recule jusqu'au jarret, pointe du jarret, canon presque droit, même patte. Pivots au
centre des articulations : leg_* à l'épaule (y 15) et à la hanche (y 14,8), leg_*_low au coude (y 9,2) et au jarret
(y 5,2) ; pattes épaisses et profondes, avant avancées sous le poitrail (z −13), arrière reculées (z 10,4), demi-largeur
des pattes sous 10,15 px pour le traîneau. Corps plus profond (ventre à 9,6), plaques de flanc arrêtées au-dessus des
pattes, sangle de ventre étroite. Tête refaite en blocs nets (crâne clair aux arêtes abattues, calotte grise débordant
en arcade, joues blanches, museau crème à arête grise et truffe noire, mâchoire, yeux turquoise cernés, plaque de laiton
et frontal de cuir), plus grosse et plus basse ; grandes oreilles en trois paliers à creux sombre. Collerette plus
volumineuse, en touffes plus longues et plus écartées, plus haute devant ; jabot de fourrure blanche sous le cou,
plastron de laiton posé dessus. Tout le pelage peint comme la tête de l'ours (peintre « peint ») : gris chaud mesuré sur
la photo, blanc au poitrail, au ventre et en bas des pattes, taches grises douces. Laiton et fer propres (peintre
« metal_net »), cuir uni. Repères seat_0 et hitch_0, noms et hiérarchie des os inchangés.
1.53 (V1) : avant-bras plus profonds vers l'arrière (fourrure épaisse de la photo), ventre 0,8 px plus bas et sangle de
ventre dessous : IoU de la silhouette 0,806 -> 0,821, pattes toujours épaisses. Repères, os et pivots inchangés.
1.53 (V1b, gros plans photo / modèle au même angle) : oreilles de la photo, claires à fente sombre étroite, pointe en deux
paliers gris, un peu plus en avant (pivots inchangés) ; calotte plus claire ; haut des pattes plus gris et pieds plus
blancs ; griffes grises au lieu de noires ; pieds avant un peu plus grands, plus avancés. La queue et la forme des pattes
arrière, qui passent près du traîneau, ne changent pas. IoU 0,821 -> 0,823.
"""
import math
import os
import sys

import numpy as np

import montlib
from pieces import SIDES, arc_band, arc_plates, bedroll, saddle
from rond_v1 import bloc, gains_jeu, masse, metal_propre, peindre, pied, touffe_pointue, troncon

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "V1"))
import scintillement  # noqa: E402  (1.53.5 : faces confondues, outil partagé de l'équipe V1)

ID = "loup_vapeur"

BACK = 24.8          # dessus du dos sous la selle (siège à 28,4 : loup plus bas)
CY = 17.4            # axe du corps (1.51 : poitrail plus profond, ventre descendu)
HW, HH = 7.0, 7.8    # demi-largeur, demi-hauteur du corps (ventre à 9,6)
Z0, Z1 = -14.6, 14.6
LEG_ZF, LEG_ZB = -13.0, 10.4
LEG_X = 6.4
SH_Y, ELB_Y = 15.0, 9.2       # épaule, coude (1.51)
HIP_Y, HOCK_Y = 14.8, 5.2     # hanche, jarret (1.51)
LEG_XB = 4.6           # pattes arrière sous les roues dentées (les cuisses ne les touchent pas)
NECK_D = (0.0, -0.2, -0.4)   # cou, collerette et tête descendus avec le corps
CC = (0, 25.4)         # axe de la collerette (y)
BETA = 32.0            # inclinaison des touffes vers l'extérieur (degrés)
# rangs de la collerette, de l'avant vers l'arrière : (z, demi-largeur, demi-hauteur, longueur, angles depuis le dessus)
COLLERETTE = ((-19.2, 8.8, 8.0, 5.4, (-100, -66, -33, 0, 33, 66, 100)),
              (-17.2, 9.6, 8.4, 5.4, (-84, -50, -16, 16, 50, 84)),
              (-14.8, 9.8, 8.6, 4.2, (-96, -64, -32, 0, 32, 64, 96)))
# 1.54.6 (V1g) : la collerette faisait un dôme plus large que tout le loup (28,6 px) : demi-largeurs × COLL_KX, centre
# abaissé de COLL_DY et demi-hauteurs réduites de COLL_DB (le sommet descend d'environ 5 px), touffes du dessus moins longues
# inclinaison des touffes vers l'extérieur COLL_BETA ; rang arrière avancé de COLL_Z3 et long de COLL_L3 (plus bas, il
# toucherait sinon les jambes du cavalier) ; longueur des autres touffes × COLL_KL (1,2 avant)
COLL_KX, COLL_DY, COLL_DB, COLL_BETA, COLL_Z3, COLL_L3, COLL_KL = 0.7, 2.0, 2.6, 24.0, -1.0, 3.4, 1.05
# tête en blocs nets (1.51) : coordonnées finales
HEAD_PIV = (0, 21.8, -18.4)                 # pivot à la base du crâne
HEAD_W, HEAD_H, HEAD_D = 13.2, 10.0, 10.6   # crâne : largeur, hauteur, profondeur
HEAD_Y0, HEAD_ZF = 17.2, -29.2              # bas du crâne, face avant
JAW_ZB = -24.0                              # 1.53.5 : arrière de la mâchoire, sous le crâne ; charnière à son haut
MUZ_W, MUZ_D, MUZ_TOP = 7.0, 5.0, 4.6       # museau : largeur, avancée, dessus (au-dessus du bas du crâne) ; 1.54.8 (V1h,
#                                             revue V2i) : 2 px plus court (7 avant)
NEZ = (5.4, 2.4, 2.4)                       # truffe : largeur, hauteur, profondeur
OEIL = (2.4, 1.8)                           # yeux : largeur, hauteur
EAR_W, EAR_H, EAR_T, EAR_Z, EAR_ROLL = 4.8, 6.0, 2.4, -26.2, 8.0   # oreilles (pivots des os)
OREILLE = (5.0, 6.8, 2.4, 1.4)              # 1.53 (V1b) : oreilles de la photo (largeur, hauteur, épaisseur, avancée)
JOUE = 2.0                                  # 1.54.6 (V1g) : élargissement des joues, de chaque côté
# 1.54.8 (V1h) : gains par zone (luma, saturation) ; mesurés : tête S 3,41, selle S 0,78, métal L 0,66 (corps et pattes :
# mesure instable, à l'œil seulement)
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : tête S 1,97 (tête et oreilles repeintes en gris, TETE_GRISE : 2,04 prévu) ; gain précédent multiplié par :
# tête S × 1,486
# (1.54, A2n) captures du jeu 1.54.16, même règle, cap moyen ; mesuré : tête S 1,44 (variante dédiée : 1,35 ; 1,40 prévu
# en A2l), moyenne des deux 1,395 ; gain précédent multiplié par : tête S × 1,198 (3,277 avant)
GAINS_JEU = {"tete": (1.0, 3.924), "selle": (1.0, 0.892), "metal": (0.832, 1.0)}
TB = (2.4, 2.2)        # demi-section du bout de la queue
TAIL = ((0, 22.6, Z1 + 0.2), (0, 21.6, Z1 + 4.4), (0, 17.0, Z1 + 6.4), (0, 12.6, Z1 + 6.4))   # pivots tail, tail_2, tail_3, bout

# pelage gris doux et peu bruité (paliers serrés, sans taches) : gris moyen, dos plus sombre, poitrail, ventre et bas des
# pattes blancs, museau crème
montlib.PAL.update({
    "loup_v1": ["#cfcdc7", "#c7c5bf", "#bfbdb7", "#b7b5af", "#afada7"],
    "loup_v1_dos": ["#93908a", "#8b8882", "#83807a", "#7b7873", "#73706b"],
    "loup_v1_blanc": ["#f3f2ed", "#edece6", "#e6e5df", "#dfddd7", "#d8d6cf"],
    "loup_v1_creme": ["#f2ebdb", "#ebe3d1", "#e3dac6", "#dbd1bb", "#d2c8b0"],
    # 1.51 : pelage peint (peintre « peint ») : gris chaud mesuré sur la photo (teinte 28°, saturation 0,05 à 0,13)
    # 1.54.6 (V1g) : la fourrure était blanc neige en jeu (luma 130 à 138 contre 73 à 85 sur la photo) : blanc et gris
    # 35 % plus sombres ; joues, mâchoire, museau et pieds restent clairs (−12 %) ; selle gris foncé sur le front, le
    # dessus du museau, la nuque et le dos (loup_selle)
    "loup_blanc": ["#9f9d99", "#939089", "#837f78", "#6e6b63", "#5a5650"],
    "loup_gris": ["#898680", "#75716b", "#615d56", "#4e4b45", "#3c3a35"],
    "loup_selle": ["#6a6762", "#5a5752", "#4a4842", "#3c3a35", "#2e2c29"],
    "loup_joue": ["#d8d5cf", "#c7c2ba", "#b1aca2", "#969087", "#79756c"],
    "loup_creme": ["#d7d1c2", "#c7bdab", "#b0a58f", "#948874", "#776c5a"],
    "loup_truffe": ["#6b625c", "#4c4440", "#35302d", "#26221f", "#1a1715"],
    "loup_creux": ["#5a524c", "#463f3a", "#36302c", "#29241f", "#1d1916"],
    # 1.53.5 : intérieur de la gueule, rouge sombre (vu seulement bouche ouverte)
    "loup_gueule": ["#8a3a36", "#70302c", "#5a2622", "#461d1a", "#341512"],
    # 1.53 (V1b) : griffes de corne grise (sur la photo, pas de griffes noires au bout des doigts)
    "griffe_loup": ["#b9b3a8", "#9d978c", "#827c72", "#68635a", "#4f4b44"],
})
FUR = {"pal": "loup_v1", "cell": 3, "bias": -0.04, "grad": 0.5}
FUR_CLAIR = {"pal": "loup_v1_blanc", "cell": 3, "bias": -0.04, "grad": 0.4}
FUR_SOMBRE = {"pal": "loup_v1_dos", "cell": 3, "bias": -0.04, "grad": 0.5}
POIL_PATTE = dict(tache=1.0, cellule=6, poils=1 / 28.0, grad=0.3, biseau=0.0)   # pattes blanches tachées de gris
POIL_TETE = dict(tache=0.6, cellule=6, poils=1 / 32.0)
POIL_CORPS = dict(tache=0.7, cellule=8, poils=1 / 30.0, grad=0.5, biseau=0.5)
POIL_MUSEAU = dict(cellule=5, tache=0.35, poils=1 / 40.0)
LAITON_NET = dict(tache=0.25, grain=0.4, poils=0)
TONS_TETE = {"up": 0.6, "north": 0.9, "west": 1.4, "east": 1.4, "south": 2.2, "down": 2.6}
TONS_CALOTTE = {"up": 0.8, "north": 1.25, "west": 1.55, "east": 1.55, "south": 2.2, "down": 2.8}   # 1.53 (V1b) : plus clair
# 1.54 (A2l, revue V2m) : dessus de la tête (calotte, arcade, arête du museau) et oreilles en gris clair (loup_gris, ton
# 0,4 de face) au lieu du gris foncé de la selle (loup_selle) : en jeu, un casque anthracite sur une tête blanche (luma 40
# à 60 contre 105 sur la photo) ; le dos et le bas de la nuque gardent la selle sombre. False : comme en 1.54.8
TETE_GRISE = True
TONS_CALOTTE_GRIS = {"up": 0.0, "north": 0.4, "west": 0.4, "east": 0.4, "south": 1.0, "down": 2.0}
TONS_JOUE = {"up": 0.5, "north": 0.7, "west": 1.0, "east": 1.0, "south": 1.6, "down": 2.2}
TONS_MUSEAU = {"up": 0.6, "north": 1.0, "west": 1.4, "east": 1.4, "south": 1.6, "down": 2.4}
TONS_TRUFFE = {"up": 1.0, "north": 2.2, "west": 2.6, "east": 2.6, "south": 2.6, "down": 3.5}
TONS_LAITON = {"up": 1.4, "north": 1.8, "west": 2.0, "east": 2.0, "south": 2.3, "down": 2.9}
TONS_CUIR = {"up": 1.4, "north": 1.8, "west": 2.0, "east": 2.0, "south": 2.3, "down": 2.9}
YEUX_OMBRE = [(0.05, 0.22, 0.27, 0.48, 0.7), (0.73, 0.22, 0.95, 0.48, 0.7)]   # cernes sombres autour des yeux (face avant)


def fur(m, bone, name, frm, to, clair=False, **kw):
    o = dict(FUR_CLAIR if clair else FUR)
    o.update(kw)
    return m.box(bone, name, frm, to, "fur", **o)


def poil(elems, y_dos=None, dens=None, base=FUR, dos=FUR_SOMBRE, dt=0.0):
    """Fourrure peinte comme la tête de l'ours (1.51, peintre « peint ») : blanc pour les parties claires (base =
    FUR_CLAIR), gris chaud ailleurs, gris plus soutenu au-dessus de y_dos ; ton de chaque face selon sa normale réelle,
    plus sombre vers le bas et vers l'arrière, grandes taches douces et traits de poil."""
    for e in elems:
        cy = (e.frm[1] + e.to[1]) / 2
        if y_dos is not None and cy > y_dos:
            pal, ton = "loup_selle", 1.2
        elif base is FUR_CLAIR:
            pal, ton = "loup_blanc", 1.5
        else:
            pal, ton = "loup_gris", 1.0
        peindre([e], pal, ton=ton + dt, y=(8.0, 32.0, 0.35), z=(Z0, Z1 + 6.0, 0.45), **POIL_CORPS)
        if dens:
            e.opts["dens"] = dens
    return elems


def ell(a, b, cy, t):
    """Point de l'ellipse (a, b) centrée en cy, à l'angle t (degrés), côté droit."""
    return (a * math.cos(math.radians(t)), cy + b * math.sin(math.radians(t)))


def patte(m, body, nm, s, z, front):
    """Patte de loup (1.51) : blocs nets aux arêtes abattues comme la photo, digitigrade, pivots au centre des
    articulations. Avant : os nm à l'épaule ; bras rond de profil ; os nm_low au coude, bosse du coude derrière ;
    avant-bras long qui s'effile jusqu'au poignet ; paturon penché vers l'avant ; patte ronde sur les doigts : quatre
    doigts (ceux du milieu devant), griffes sombres, coussinet noir sous le talon.
    Arrière : os nm à la hanche ; cuisse ronde et musclée qui avance jusqu'au genou ; jambe qui recule jusqu'au jarret ;
    os nm_low au jarret, pointe du jarret derrière ; canon presque droit ; même patte."""
    fur = []
    if front:
        x = s * LEG_X
        b = m.bone(nm, body, (x, SH_Y, z + 0.4))                      # épaule
        fur += m.rbox(b, nm + "_bras", (x - 3.6, 9.2, z - 4.6), (x + 3.6, 14.4, z + 5.0), "fur", c=1.6, axis="x", diag=False)
        lo = m.bone(nm + "_low", b, (x, ELB_Y, z + 1.0))             # coude
        fur += m.rbox(lo, nm + "_coude", (x - 2.4, ELB_Y - 3.0, z + 2.4), (x + 2.4, ELB_Y - 1.0, z + 4.0), "fur", c=0.8, axis="x", diag=False)
        # 1.53 : avant-bras plus profond vers l'arrière (fourrure épaisse de la photo ; IoU 0,806 -> 0,82)
        fur += m.rbox(lo, nm + "_avbras", (x - 3.4, 4.2, z - 3.6), (x + 3.4, ELB_Y + 0.6, z + 8.0), "fur", c=1.6, axis="x", diag=False)
        pc = np.array([x, 3.0, z - 0.6])
        fur += m.rbox(lo, nm + "_paturon", pc - (3.1, 1.9, 3.0), pc + (3.1, 1.9, 3.0), "fur", c=0.9, axis="y", diag=False,
                      rot=(18, 0, 0), origin=pc)
        # 1.53 (V1b) : pied plus grand, qui avance plus devant la patte, doigts séparés, petites griffes grises (photo)
        f, g = pied(m, lo, nm + "_pied", x, z + 2.6, z - 4.2, 7.8, 2.4, dessus=(0.9, 0.9), doigts=4, doigt=(1.9, 2.5, 2.6),
                    griffe=(0.6, 0.6, 0.5), griffe_mat="noir", recul=1.2, ecart=0.5, coussinet=("noir", 1.8), chanfrein=0.9)
    else:
        x = s * LEG_XB
        b = m.bone(nm, body, (x, HIP_Y, z - 0.4))                     # hanche
        fur += m.rbox(b, nm + "_cuisse", (x - 3.4, 8.0, z - 6.0), (x + 3.4, 16.6, z + 2.8), "fur", c=2.4, axis="x", diag=False)
        kc = np.array([x, (9.8 + HOCK_Y + 0.4) / 2, z])
        fur += m.rbox(b, nm + "_jambe", kc - (3.2, 3.0, 3.2), kc + (3.2, 3.0, 3.2), "fur", c=1.0, axis="y", diag=False,
                      rot=(-34, 0, 0), origin=kc)
        lo = m.bone(nm + "_low", b, (x, HOCK_Y, z + 2.2))           # jarret
        fur += m.rbox(lo, nm + "_jarret", (x - 1.9, HOCK_Y - 1.4, z + 2.6), (x + 1.9, HOCK_Y + 1.4, z + 4.2), "fur", c=0.7, axis="x",
                      diag=False)
        fur += m.rbox(lo, nm + "_canon", (x - 3.0, 1.4, z - 1.0), (x + 3.0, HOCK_Y + 1.2, z + 4.2), "fur", c=0.9, axis="y", diag=False)
        f, g = pied(m, lo, nm + "_pied", x, z + 4.4, z - 1.6, 7.2, 2.1, dessus=(0.9, 0.8), doigts=4, doigt=(1.7, 2.1, 2.2),
                    griffe=(0.6, 0.7, 0.7), griffe_mat="noir", recul=1.1, ecart=0.3, coussinet=("noir", 1.8), chanfrein=0.9)
    # 1.53 (V1b) : haut des pattes plus gris, pieds plus blancs (comme la photo)
    peindre(fur, "loup_blanc", ton=1.95, y=(0.0, 16.0, -1.0), z=(-14.0, 14.0, 0.2), **POIL_PATTE)     # 1.54.6 : 1,75 avant
    peindre(f, "loup_joue", ton=0.85, dessus=-0.8, **dict(POIL_PATTE, biseau=0.5, tache=0.6))      # 1.54.6 : pieds clairs
    for e in g:                       # 1.53 (V1b) : griffes grises (couleur seulement ; coussinets noirs inchangés)
        if "_griffe" in e.name:
            e.mat, e.opts = "ivoire", dict(e.opts, pal="griffe_loup")
    return b, lo


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 18.6, 0))
    # ------------------------------------------------------------------ corps en ellipse : poitrail profond, plus fin derrière
    poil(masse(m, body, "corps", (0, CY, (Z0 + Z1) / 2), (HW, HH, (Z1 - Z0) / 2), "fur", sec=12, bouts=(0.2, 0.36),
               echelons=((0.55, 0.82), (0.45, 0.55))), y_dos=CY + 3.5, dens=0.5)
    poil(masse(m, body, "corps_poitrail", (0, CY - 0.4, -8.4), (HW + 0.8, HH + 1.2, 6.4), "fur", sec=12, bouts=(0.4, 0.4)),
         y_dos=CY + 4.5, base=FUR_CLAIR, dens=0.6)
    # 1.53 : ventre 0,8 px plus bas (silhouette de la photo)
    poil(masse(m, body, "corps_ventre", (0, CY - 5.6, -1.0), (HW - 1.4, 3.0, 9.0), "fur", sec=8, bouts=(0.3, 0.3), sec_bout=(2,),
               echelons=((1.0, 0.7),)), base=FUR_CLAIR, dens=0.6)
    # ------------------------------------------------------------------ harnais : plastron, plaques de flanc courbées
    # jabot (1.51) : fourrure épaisse du poitrail sous la collerette, plastron de laiton posé dessus
    poil(masse(m, body, "corps_jabot", (0, 15.0, -15.0), (6.6, 5.8, 3.4), "fur", sec=12, bouts=(0.45, 0.2)), base=FUR_CLAIR, dens=0.6)
    m.box(body, "plastron", (-3.0, 10.2, -18.3), (3.0, 14.2, -17.7), "laiton")
    m.box(body, "plastron_c", (-1.4, 10.9, -18.6), (1.4, 13.1, -18.2), "bronze")
    a, b_ = HW + 1.1, HH + 1.1
    PROF = [ell(a, b_, CY, t) for t in (68, 40, 14, -8, -27)]
    for s, k in SIDES:
        xin = s * (HW + 0.9)
        arc_plates(m, body, "plaque_av_" + k, s, PROF, -11.6, -0.6, 1.0, "cuir", wrap=(40, 0), end_len=2.2, stitch=True)
        arc_plates(m, body, "plaque_ar_" + k, s, PROF, 1.4, 11.8, 1.0, "cuir", wrap=(0, 40), end_len=2.2, stitch=True)
        for (pa, pb) in ((ell(a + 0.15, b_ + 0.15, CY, -24), ell(a + 0.15, b_ + 0.15, CY, -28)),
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
    m.box(body, "sangle_ventre", (-2.4, CY - HH - 1.1, -0.6), (2.4, CY - HH - 0.2, 1.4), "cuir", stitch=False)   # 1.53 : sous le ventre descendu
    # ------------------------------------------------------------------ selle, réservoir de bois roulé
    m.rbox(body, "tapis", (-HW + 0.6, BACK - 0.2, -4.2), (HW - 0.6, BACK + 0.8, 8.0), "cuir", c=1.2, axis="y", diag=False,
           pal="cuir_rouge", dens=0.7)
    sb, seat_y, seat_z = saddle(m, body, BACK + 0.8, -3.4, 5.2, 9.0, pommel_h=5.4, cantle_h=3.4)
    for s, k in SIDES:
        m.rbox(sb, "quartier_" + k, (min(s * (HW + 0.2), s * (HW + 0.9)), BACK - 4.8, -3.0), (max(s * (HW + 0.2), s * (HW + 0.9)), BACK + 0.9, 4.0),
               "cuir", c=1.2, axis="x", diag=False)
    bedroll(m, sb, (0, BACK + 3.2, 6.0), 12.0, 2.5, mat="bois", pal="bois_clair", straps="laiton")
    bedroll(m, sb, (0, BACK + 7.4, 6.4), 10.0, 2.2, mat="bois", pal="bois_clair", straps="laiton")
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
    poil(masse(m, neck, "collerette", (0, 25.0 - COLL_DY, -15.6), (9.8 * COLL_KX, 8.2 - COLL_DY, 4.8), "fur", sec=12, bouts=(0.4, 0.45)),
         y_dos=25.0, dt=-0.5, dens=0.6)
    # trois rangs réguliers de touffes arrondies qui se recouvrent, couchées vers l'arrière et un peu vers l'extérieur ;
    # 1.54.8 (V1h, revue V2i) : mèches pointues (touffe_pointue) au lieu du bout en dôme, collerette hérissée
    for r, (z, a, b, L, angs) in enumerate(COLLERETTE):
        a, b = a * COLL_KX, b - COLL_DB
        if r == 2:
            z, L = z + COLL_Z3, COLL_L3
        for t in angs:
            n = np.array([math.sin(math.radians(t)), math.cos(math.radians(t)), 0.0])
            base = np.array([a * n[0], CC[1] - COLL_DY + b * n[1], z])
            d = np.array([0.0, 0.0, 1.0]) * math.cos(math.radians(COLL_BETA)) + n * math.sin(math.radians(COLL_BETA))
            o = dict(FUR)
            o["bias"] = o["bias"] + (0.1 if abs(t) < 40 else 0.0)
            peindre(touffe_pointue(m, neck, "collerette_touffe", base, d, n, L * (0.9 if abs(t) > 90 else COLL_KL), 4.6, 2.4, "fur"),
                    "loup_gris", ton=0.6 + 0.3 * r - (0.3 if abs(t) < 40 else 0.0), dessous=0.7, **POIL_CORPS)
    # ------------------------------------------------------------------ tête (1.51) : blocs nets comme la photo
    # crâne en bloc clair à arêtes verticales abattues, calotte grise, arcade au-dessus des yeux turquoise, long museau
    # crème à truffe noire, mâchoire blanche, joues blanches, plaque de laiton et frontal de cuir, oreilles dressées à
    # creux sombre. Coordonnées finales (après le recul de NECK_D appliqué au cou).
    head = m.bone("head", neck, HEAD_PIV)
    hw = HEAD_W / 2
    y0, y1 = HEAD_Y0, HEAD_Y0 + HEAD_H
    zf, zb = HEAD_ZF, HEAD_ZF + HEAD_D
    X = lambda a, b: (min(a, b), max(a, b))
    bloc(m, head, "crane", (-hw, y0, zf + 0.9), (hw, y1, zb), "loup_blanc", TONS_TETE, **POIL_TETE)
    bloc(m, head, "crane_l", (-hw + 0.9, y0 + 0.02, zf), (hw - 0.9, y1 - 0.02, zb - 0.02), "loup_blanc", TONS_TETE,
         faces={"north": {"marques": YEUX_OMBRE}}, **POIL_TETE)
    # calotte grise (dessus et haut des côtés) qui déborde en arcade au-dessus des yeux
    # (1.54.6 : gris foncé de la selle, comme le front de la photo)
    # (1.54, A2l : gris clair, TETE_GRISE)
    pal_c, tons_c = ("loup_gris", TONS_CALOTTE_GRIS) if TETE_GRISE else ("loup_selle", TONS_CALOTTE)
    bloc(m, head, "calotte", (-hw - 0.1, y1 - 2.4, zf + 0.6), (hw + 0.1, y1 + 0.5, zb + 0.1), pal_c, tons_c, **POIL_TETE)
    bloc(m, head, "arcade", (-hw + 0.6, y1 - 3.0, zf - 0.9), (hw - 0.6, y1 + 0.3, zf + 0.8), pal_c, tons_c, **POIL_TETE)
    # joues blanches en saillie sous les yeux
    # (1.53.5 : 0,4 px plus bas, elles couvrent de profil la charnière de la mâchoire ; 1.54.6 (V1g) : JOUE px plus larges
    # de chaque côté, la tête large aux joues blanches de la photo)
    for s, k in SIDES:
        xa, xb = X(s * (hw - 2.6), s * (hw + 0.6 + JOUE))
        bloc(m, head, "joue_" + k, (xa, y0 - 1.0, zf + 0.4), (xb, y0 + 4.2, zb - 2.2), "loup_joue", TONS_JOUE, **POIL_TETE)
    # museau crème : dessus à la moitié de la tête, truffe noire à cheval sur l'arête haut-avant
    ym1 = y0 + MUZ_TOP
    zm = zf - MUZ_D
    bloc(m, head, "museau", (-MUZ_W / 2, y0 + 0.4, zm), (MUZ_W / 2, ym1, zf + 0.6), "loup_creme", TONS_MUSEAU, **POIL_MUSEAU)
    bloc(m, head, "museau_arete", (-MUZ_W / 2 + 1.0, ym1 - 0.1, zm + 1.6), (MUZ_W / 2 - 1.0, ym1 + 0.6, zf + 0.4), pal_c,
         dict(tons_c, up=0.2 if TETE_GRISE else 1.0), **POIL_MUSEAU)
    bloc(m, head, "truffe", (-NEZ[0] / 2, ym1 - NEZ[1] * 0.7, zm - 0.6), (NEZ[0] / 2, ym1 + NEZ[1] * 0.3, zm + NEZ[2] - 0.6), "loup_truffe",
         TONS_TRUFFE, faces={"up": {"reflets": [(0.15, 0.1, 0.4, 0.5)]}}, tache=0.15, poils=0, grain=0.3)
    m.box(head, "bouche", (-MUZ_W / 2 + 0.4, y0, zm + 0.5), (MUZ_W / 2 - 0.4, y0 + 0.4, zf + 0.4), "oeil_sombre")
    # 1.53.5 : mâchoire articulée à sa vraie charnière, au haut de son arrière sous le crâne, entre les joues (l'os
    # « jaw » s'ouvre en tournant de 0 à −25° en x). Elle court du bout du museau jusque sous le crâne, et une branche
    # montante de chaque côté remonte dans la joue et dépasse la charnière vers l'arrière : en s'ouvrant, le bas de
    # l'arrière recule sous la joue sans laisser de jour, et de profil le joint reste caché derrière la joue. L'intérieur est
    # une gueule rouge sombre portée par la mâchoire, rentrée dans le museau bouche fermée, qui comble le jour entre la
    # mâchoire et le museau quand elle s'ouvre ; le palais sombre, sous la bouche, est caché dans la mâchoire fermée.
    m.box(head, "palais", (-2.8, y0 - 1.2, zm + 0.7), (2.8, y0 + 0.2, zf + 0.2), "oeil_sombre", pal="loup_gueule",
          tone=4)
    jaw = m.bone("jaw", head, (0, y0, JAW_ZB))
    bloc(m, jaw, "machoire", (-MUZ_W / 2 + 0.5, y0 - 1.8, zm + 0.5), (MUZ_W / 2 - 0.5, y0, JAW_ZB), "loup_joue",
         dict(TONS_JOUE, north=1.4), **POIL_MUSEAU)
    for s, k in SIDES:
        xa, xb = X(s * (MUZ_W / 2 - 0.5), s * (MUZ_W / 2 + 0.3))
        bloc(m, jaw, "machoire_branche_" + k, (xa, y0 - 1.0, JAW_ZB - 2.4), (xb, y0 + 1.4, JAW_ZB + 1.2), "loup_joue",
             TONS_JOUE, **POIL_MUSEAU)
    m.box(jaw, "gueule", (-2.6, y0 - 0.3, zm + 0.8), (2.6, y0 + 4.3, JAW_ZB - 0.4), "oeil_sombre", pal="loup_gueule",
          tone=2)
    # yeux turquoise lumineux de part et d'autre du haut du museau, sous l'arcade, cernés de sombre
    ye1 = y1 - 3.0
    for s, k in SIDES:
        xa, xb = X(s * (MUZ_W / 2 + 0.2), s * (MUZ_W / 2 + 0.2 + OEIL[0]))
        g = m.bone("glow_eye_" + k, head, ((xa + xb) / 2, ye1 - OEIL[1] / 2, zf))
        m.box(g, "glow_eye_" + k, (xa, ye1 - OEIL[1], zf - 0.3), (xb, ye1, zf + 0.2), "lueur_turq")
        xa2, xb2 = X(s * (MUZ_W / 2 + 0.2 + OEIL[0]), s * (MUZ_W / 2 + 0.2 + OEIL[0] + 0.7))
        m.box(head, "oeil_cadre_" + k, (xa2, ye1 - OEIL[1] - 0.4, zf - 0.25), (xb2, ye1, zf + 0.2), "oeil_sombre")
    # plaque de laiton sur le front, frontal de cuir en travers, rivets
    bloc(m, head, "casque", (-2.8, y1 + 0.4, zf + 1.4), (2.8, y1 + 1.2, zf + 6.0), "laiton", TONS_LAITON, **LAITON_NET)
    bloc(m, head, "casque_cimier", (-0.7, y1 + 1.1, zf + 1.8), (0.7, y1 + 1.8, zf + 5.6), "laiton", TONS_LAITON, **LAITON_NET)
    zs = zf + 6.4
    bloc(m, head, "frontal", (-hw - 0.3, y1 + 0.4, zs), (hw + 0.3, y1 + 0.9, zs + 1.4), "cuir", TONS_CUIR, tache=0.25, poils=0, grain=0.3)
    for s, k in SIDES:
        xa, xb = X(s * (hw + 0.1), s * (hw + 0.35))
        bloc(m, head, "frontal_" + k, (xa, y1 - 4.2, zs), (xb, y1 + 0.9, zs + 1.4), "cuir", TONS_CUIR, tache=0.25, poils=0, grain=0.3)
        xa, xb = X(s * (hw + 0.3), s * (hw + 0.6))
        bloc(m, head, "frontal_rivet_" + k, (xa, y1 - 2.2, zs + 0.3), (xb, y1 - 1.2, zs + 1.1), "laiton", TONS_LAITON, **LAITON_NET)
    # oreilles dressées aux coins haut-arrière (1.53, V1b : grandes comme sur la photo, rebord clair autour d'une fente
    # sombre étroite tournée vers l'avant, pointe en deux paliers plus gris) ; pivots des os inchangés
    ew, eh, et, ea = OREILLE
    TONS_OREILLE = dict(TONS_TETE, north=1.0, west=1.5, east=1.5, up=0.8)
    for s, k in SIDES:
        xo, xi = s * (hw - 0.1), s * (hw - 0.1 - ew)
        ez0, ez1 = EAR_Z - ea, EAR_Z - ea + et
        ear = m.bone("ear_" + k, head, (s * (hw - 0.2 - EAR_W / 2), y1, (EAR_Z + EAR_Z + EAR_T) / 2))
        xa, xb = X(xi, xo)
        bloc(m, ear, "oreille_" + k, (xa, y1 - 0.4, ez0), (xb, y1 + eh * 0.55, ez1), "loup_blanc", TONS_OREILLE, **POIL_TETE)
        xa, xb = X(xi + s * 0.9, xo - s * 0.6)
        # (1.54, A2l) haut de l'oreille et pointe en gris clair (ton 0,4 et 0,7 de face au lieu de 1,2 et 1,8)
        if TETE_GRISE:
            t_mi, t_pt = TONS_CALOTTE_GRIS, dict(TONS_CALOTTE_GRIS, north=0.7, west=0.7, east=0.7, up=0.3)
        else:
            t_mi, t_pt = dict(TONS_CALOTTE, north=1.2, west=1.6, east=1.6, up=0.9), dict(TONS_CALOTTE, north=1.8, west=2.1, east=2.1, up=1.4)
        bloc(m, ear, "oreille_mi_" + k, (xa, y1 + eh * 0.55 - 0.02, ez0 + 0.15), (xb, y1 + eh * 0.82, ez1 - 0.15), "loup_gris",
             t_mi, **POIL_TETE)
        xa, xb = X(xi + s * 2.0, xo - s * 1.3)
        bloc(m, ear, "oreille_pointe_" + k, (xa, y1 + eh * 0.82 - 0.02, ez0 + 0.35), (xb, y1 + eh, ez1 - 0.35), "loup_gris",
             t_pt, **POIL_TETE)
        xa, xb = X(xi + s * 1.9, xo - s * 1.7)
        bloc(m, ear, "oreille_creux_" + k, (xa, y1 + 0.3, ez0 - 0.15), (xb, y1 + eh * 0.74, ez0), "loup_creux", {"north": 2.0}, grad=1.6,
             biseau=0, tache=0.2, poils=0)
        m.rotate_bone(ear, (0, 0, -s * EAR_ROLL), about=(xo, y1, ez0))   # écartées vers l'extérieur
    m.translate_bone(head, (-NECK_D[0], -NECK_D[1], -NECK_D[2]))      # le cou recule ensuite de NECK_D
    m.translate_bone(neck, NECK_D)
    # ------------------------------------------------------------------ pattes longues, bas blancs
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
    # métal propre (1.51) : laiton à reflet, fer net, sans mouchetis ; cuir uni sans pointillés
    metal_propre(m, cuir=dict(tache=0.3, poils=0, grain=0.3, cellule=6, grad=0.6))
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
    # 1.53.5 (revue en jeu) : faces confondues reculées de 0,06 px (pattes, revers des engrenages, collerette,
    # cheminées). 1.54.4 (V1f) : après la peinture (l'atlas ne dépend plus de la passe), huit passes ; net : une face
    # déjà devant, même de 0,02 px, le reste (la passe par défaut de la 1.53.5 inversait 134 de ces écarts voulus). La
    # mâchoire n'en bouge pas.
    # 1.54.6 (V1g) : quatre grilles de tampons (une fente fine vue ou non selon la boîte englobante du modèle)
    # 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, éclairage d'entité du jeu, cap moyen) :
    # la moitié de l'écart à la photo, seulement au-delà de 20 %, zones stables d'au moins 5 % (règle de la V2j)
    gains_jeu(m, GAINS_JEU)
    scintillement.corriger_montlib_apres_peinture(m, passes=8, net=0.005, grilles=4)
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
