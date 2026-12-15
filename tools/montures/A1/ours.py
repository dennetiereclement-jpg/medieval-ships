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
Tête, passe 4 (après la 1.50.7) : refaite en blocs nets comme sur la photo, à la place du dôme à facettes. Bloc principal
à faces planes de 21,6 × 16,8 × 14,6 px (les 16 × 13 × 12 de la photo à l'échelle de l'animal, un peu moins profond pour
les poses), arêtes verticales abattues de 1 px ; arcade débordante sur toute la largeur, yeux dans son ombre ; museau
beige clair en boîte au bas-milieu de la face, dessus à mi-hauteur ; truffe noire à cheval sur l'arête haut-avant ;
mâchoire en retrait sous une fente sombre ; yeux sombres à reflet blanc de part et d'autre du haut du museau ; oreilles
trapues aux coins haut-arrière (coin extérieur coupé, rebord en « C » autour d'un creux sombre tourné vers l'avant,
ouvertes de 20° vers l'extérieur pour se lire de 3/4) ;
sangle de laiton en travers du dessus avec sa boucle ; cou brun foncé derrière la tête. Pivot de tête inchangé.
Texture de la tête (1.50.9, géométrie inchangée) : peinte comme sur la planche (peintre « peint » de rond_v1) à la place
des aplats. Brun chaud mesuré sur la photo (teinte 27°, saturation 0,64) au lieu du caramel rosé ; par face, un ton de
base (dessus clair, avant moyen, côtés plus foncés, arrière et dessous sombres) en demi-tons nets, grandes taches douces,
quelques traits de poil, liseré clair sur les arêtes hautes et sombre en bas ; côtés et dessus plus sombres vers la nuque ;
ombre autour des yeux ; museau fauve plus clair dessus, poil ras ; truffe brun-noir à reflet clair sur le dessus ; creux
des oreilles plus sombre en bas ; sangle et boucle en laiton propre (sans taches) à reflet sur l'arête haute.
Repères : hitch_0 inchangé, seat_0 inchangé.
1.51 (V1, « montures parfaites ») : pattes refaites en gros blocs nets (presque aussi larges que la tête, comme la
photo), arêtes à peine abattues, contour lisse de trois pièces par patte, anatomie lisible de 3/4 : avant, bras massif
arrondi devant et derrière, coude marqué derrière, avant-bras à peine plus étroit, large patte plantigrade plate à
quatre doigts écartés (ceux des bords en retrait) et griffes ivoire, dessus de patte bombé ; arrière, grosse cuisse
ronde, jambe inclinée vers l'arrière jusqu'au jarret, pointe du jarret marquée, canon court et même patte. Pivots au
centre des articulations : leg_* à l'épaule et à la hanche (y 17,6), leg_*_low au coude (y 10,8) et au jarret (y 6,2) ;
pattes avant à z −20, arrière à z 13 ; plaque basse avant en jupe décollée (x 13,5, 0,5 px d'épaisseur) et bas de la
plaque arrière vertical, pour que les grosses pattes restent propres en poses extrêmes. Corps entier peint comme la tête
(peintre « peint ») : ton de chaque face selon sa normale réelle, plus sombre en bas et vers l'arrière, taches douces et
traits de poil ; pattes brun foncé mesuré sur la photo. Métal propre (peintre « metal_net ») : acier chaud mesuré sur
les plaques, reflet sur l'arête haute, rivets à reflet, sans mouchetis de rouille ; cuir uni. Tête, repères, os et fiche inchangés.
1.53 (V1b, gros plans photo / modèle au même angle) : pattes avant moins « en blocs » : avant-bras qui s'affine jusqu'à un
poignet plus étroit, arêtes bien abattues, muscle bombé devant, touffe derrière le poignet, pied plus large que le poignet
qui avance nettement devant, doigts plus hauts séparés par des rainures ; griffes petites en corne gris clair au lieu de la
rangée d'ivoire blanc (pattes arrière de même forme : elles passent près des brancards de la grue). Tête : museau plus long
et plus haut, truffe plus large, crâne reculé de 1,2 px (bout du museau au même endroit), yeux au ras du museau sous une
arcade plus marquée, sangle de laiton sur le dessus seulement, oreilles rondes à rebord clair, arêtes du bas des côtés
abattues (de face, la tête n'est plus un carré). Flanc : cadre de chaudière en laiton clair, moins de rivets, clous et
équerres de laiton aux coins des plaques (demi-largeur maximale inchangée). Os, pivots, repères et fiche inchangés.
"""
import os
import sys

import numpy as np

import montlib
from pieces import SIDES, arc_plates, saddle
from rond_v1 import boule, gains_jeu, masse, metal_propre, peindre, pied, troncon

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "V1"))
import scintillement  # noqa: E402  (1.53.5 : faces confondues, outil partagé de l'équipe V1)

ID = "ours_mecanique"

TOP = 31.0           # dessus du dos sous la selle (tapis de 31,0 à 32,2, siège à 35,0 comme avant)
BELLY = 10.8         # ventre et flancs descendus : pattes plus courtes à l'œil
HW = 10.8            # corps plus large que haut
Z0, Z1 = -19.2, 19.8
LEG_X, LEG_XB = 7.0, 7.0     # pattes avant plus écartées ; arrière sous la boîte à roue dentée
DYH, DZH = 1.2, -0.6           # décalage du pivot de tête (cou montré de DYH × 0,6)
HEAD_W, HEAD_H, HEAD_D = 21.6, 16.8, 13.4   # bloc de la tête : 16 × 13 × 12 de la photo, × 1,35 (moins profond : poses)
HEAD_Y0, HEAD_ZF = 18.2, -36.0             # bas du bloc, face avant (1.53 : 1,2 px plus en arrière, le museau est plus long)
ARC, ARC_Y = 1.4, 0.71                     # arcade : débord, bas (fraction de la hauteur) ; 1.53 : yeux au ras du museau
MUZ_W, MUZ_H, MUZ_D, MUZ_TOP = 11.2, 7.0, 4.8, 0.54   # museau : largeur, hauteur, avancée, dessus (fraction) ; 1.54.6 (V1g) :
MUZ_BIS = 1.0                                          # 3 px plus court, arêtes avant biseautées (de 3/4, la tête ne fait
#                                                        plus « chien » : tête ronde, museau court comme la photo)
NEZ, MAC, OEIL = (8.8, 3.9, 2.6), (9.8, 1.9), 2.8      # truffe (l, h, p ; 1.54.6 : moins profonde, museau court), mâchoire (l, h), yeux
EAR, EAR_D, EAR_IN, EAR_Z = 7.4, 3.4, 2.4, -28.8       # oreilles : côté, épaisseur, enfoncement, avant (pivot des os)
OREILLE = (7.8, 8.0, 2.0, 2.0)                         # 1.53 : oreille ronde (largeur, hauteur, enfoncement, haut arrondi)
MENTON = 1.6                                           # 1.53 : arêtes du bas des côtés abattues (de face, la tête n'est plus un carré)
# 1.54.8 (V1h) : gains par zone (luma, saturation) ; mesurés : corps S 0,70, pattes S 0,65, métal L 0,77 et S 1,49
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : métal S 1,35 ;
# gains précédents multipliés par : métal S × 1,173
GAINS_JEU = {"corps": (1.0, 0.848), "pattes": (1.0, 0.826), "metal": (0.885, 1.462)}
# 1.54 (A2n, captures du jeu 1.54.16) : le métal restait à S 1,25 (variante dédiée : 1,25). Coupé en deux d'après la
# texture, l'acier des plaques est à S 1,46 (photo 0,47, jeu 0,32) et le laiton (engrenages, cadre de la chaudière,
# clous) à S 0,96, déjà un peu plus saturé que la photo. Sur la photo, les plaques sont du fer rouillé : arêtes grises,
# faces couvertes de rouille ocre (médiane 93, 63, 29 sur la plaque avant ; teinte 32°) ; les nôtres étaient d'un gris
# chaud patiné sans rouille (1.51). Le jeu n'y est pour rien (capture et rendu égaux aux mêmes pixels). Monter encore le
# gain du métal aurait poussé le laiton avec. Les trois plaques de flanc (avant, basse, arrière) passent donc en fer
# rouillé (FER_ROUILLE : même luma par ton qu'acier_ours, arête haute grise, faces ocre rouille), sans changer de gain ;
# le laiton, le bronze (bords compris), les engrenages, la chaudière et le bidon ne bougent pas. Prévu : métal S 1,07
# (acier seul 1,12). None : acier_ours, comme en 1.54.16
FER_ROUILLE = "fer_rouille_ours"
PLAQUES_ROUILLE = ("plaque_av_", "plaque_basse_", "plaque_ar_")
EAR_YAW = 20.0                                         # oreilles ouvertes vers l'extérieur
SANGLE_Z = -34.0                                       # sangle de tête (avant) ; 1.54.8 : 1,4 px plus en avant, avec les oreilles
# 1.54.8 (V1h, revue V2i) : tête moins « boîte » : arêtes verticales avant (joues) abattues en deux marches sur JOUE_BIS px,
# arête haut-avant de l'arcade (front) abattue de FRONT_BIS px, cubes des oreilles avancés de EAR_AV px (pivots inchangés)
JOUE_BIS, FRONT_BIS, EAR_AV = 1.8, 1.2, 2.0
# 1.54 (A2l, revue V2m) : de profil, la tête n'avait pas d'œil (yeux et ombres sur la seule face avant). OEIL_COTE : ombre
# de l'œil peinte aussi sur les faces de côté des trois blocs du crâne (crane_l, crane_j, crane), à l'arête avant, au même
# niveau que les yeux de face ; et un œil sombre à reflet blanc, comme ceux de face, posé à 0,15 px sur le côté du crâne
# juste derrière l'arête avant (le côté de crane_l est caché derrière les deux autres blocs, sauf une bande de 0,9 px).
# False : comme en 1.54.8
OEIL_COTE = True
LEG_ZF, LEG_ZB = -20.0, 13.0    # 1.51 : pattes plus écartées (les pattes à ±35° ne se touchent plus)
SH_Y, ELB_Y = 17.6, 10.8      # épaule, coude (1.51)
PIED_RECUL = 3.8              # 1.54.6 (V1g) : recul des doigts et des griffes avant
POIGNET = 4.4                 # 1.53 : demi-largeur du poignet (la patte avant s'affine du bras au poignet, le pied est plus large)
HIP_Y, HOCK_Y = 17.6, 6.2     # hanche, jarret (1.51)
NECK = (0, 26.0, -21.0)        # pivot du cou au cœur de la nuque (la tête levée ne recule plus dans la pile avant)
FELL = 1.35                    # patte avant : rayon en z / rayon en x
PILE_AV, PILE_AR = 7.0, 2.6            # hauteur de la caisse de cuir avant, de la caisse de bois arrière
BOSSE = 2.4                    # garrot relevé (bosse, plaque avant et pile avant) : plus haut que la croupe

# fourrure à deux tons nets et peu bruitée (paliers serrés) : dos, flancs et tête brun chaud moyen ; ventre et pattes plus
# sombres ; museau beige clair
montlib.PAL.update({
    "ours_v1": ["#bc8a52", "#b4834d", "#ab7c47", "#a27542", "#986e3c"],
    "ours_v1_sombre": ["#7c5939", "#755435", "#6d4e31", "#66492d", "#5e4329"],
    # tête (1.50.9) : brun chaud mesuré sur la planche (teinte 27°, saturation 0,64), plus foncé et plus franc
    "ours_tete": ["#d6925a", "#b87844", "#996132", "#7d4d25", "#613b1b"],
    "ours_museau": ["#ebbd84", "#d4a26c", "#ba8955", "#9e7142", "#825a31"],    # fauve clair (teinte 31°)
    "ours_creux": ["#6b472b", "#593921", "#4a2e19", "#3b2413", "#2e1c0e"],     # creux des oreilles
    "ours_truffe": ["#6b5345", "#4f3a2e", "#38281e", "#291d14", "#1c140d"],    # truffe brun-noir à reflet
    # pattes (1.51) : brun plus sombre et moins saturé que la tête (photo : teinte 27°, saturation 0,3) ; 1.54.6 (V1g) :
    # brun chocolat, 40 % plus sombre (photo : pattes de luma 33 à 46 sous une tête de luma 81)
    "ours_patte": ["#5c4631", "#4a3625", "#3b2a1c", "#2e2015", "#21170f"],
    # griffes (1.53) : corne gris clair comme les griffes arrière de la photo (devant, elles se voient à peine)
    "griffe_ours": ["#c9c1b0", "#ada492", "#90887a", "#746c60", "#585148"],
    # acier des plaques (1.51) : gris chaud patiné comme sur la photo, sans rouille
    "acier_ours": ["#d0bea0", "#ae9a7c", "#8e7b60", "#706048", "#544735"],
    # fer rouillé des plaques de flanc (1.54, A2n) : même luma par ton qu'acier_ours, plus ocre (teinte 32°)
    "fer_rouille_ours": ["#d2bca4", "#b89772", "#967957", "#775e40", "#59462f"],
})
CLAIR = dict(pal="ours_v1", bias=-0.06, cell=3, grad=0.5)
SOMBRE = dict(pal="ours_v1_sombre", bias=-0.04, cell=3, grad=0.5)
FUR, DOS, PATTE = CLAIR, CLAIR, SOMBRE
# tête peinte (peintre « peint » de rond_v1, 1.50.9) : ton de base par face (dessus clair, avant moyen, côtés plus
# foncés, arrière et dessous sombres), taches douces, traits de poil, liseré clair sur les arêtes hautes
TONS_TETE = {"up": 0.7, "north": 1.3, "west": 1.7, "east": 1.7, "south": 2.4, "down": 3.0}
TONS_MUSEAU = {"up": 0.5, "north": 1.2, "west": 1.7, "east": 1.7, "south": 1.7, "down": 2.6}
TONS_TRUFFE = {"up": 1.0, "north": 2.2, "west": 2.6, "east": 2.6, "south": 2.6, "down": 3.5}
TONS_LAITON = {"up": 1.6, "north": 1.9, "west": 2.1, "east": 2.1, "south": 2.3, "down": 2.9}
POIL_TETE = dict(arriere=1.4)                                    # côtés et dessus plus sombres vers la nuque
POIL_MUSEAU = dict(cellule=5, tache=0.3, poils=1 / 40.0)        # poil ras : taches plus petites, moins de traits
LAITON_NET = dict(tache=0.25, grain=0.4, poils=0)               # laiton propre, reflet sur l'arête haute
POIL_PATTE = dict(tache=0.4, cellule=7, poils=1 / 30.0, grad=0.35, biseau=0.0)    # pattes : poil marqué, blocs fondus
POIL_CORPS = dict(tache=0.45, cellule=9, poils=1 / 34.0, grad=0.5, biseau=0.6)     # corps : comme la tête, plus doux


def ombre_oeil_cote(frm, to, z1, y0, y1, dlt=0.6):
    """(1.54, A2l) Marques d'ombre de l'œil sur les deux faces de côté d'un bloc de tête, de l'arête avant à z1, entre y0 et
    y1 (mêmes marges que l'ombre de la face avant). u : vers l'arrière sur la face west, vers l'avant sur la face east."""
    d, h = to[2] - frm[2], to[1] - frm[1]
    u1, v0, v1 = (z1 - frm[2]) / d, (to[1] - y1) / h, (to[1] - y0) / h
    w = (0.0, v0 - 0.02, u1 + 0.03, v1 + 0.04, dlt)
    return {"west": {"marques": [w]}, "east": {"marques": [(1.0 - w[2], w[1], 1.0, w[3], dlt)]}}


def bloc(m, bone, name, frm, to, pal, tons, faces=None, **opts):
    """Cube peint (peintre « peint » de rond_v1) : ton de base de la palette pal par face (tons : {face: ton réel}) ;
    opts valent pour toutes les faces, faces : {face: options} en plus (marques, reflets)."""
    t = dict(tons)
    fo = {f: {"tone": v} for f, v in t.items()}
    for f, x in (faces or {}).items():
        fo.setdefault(f, {}).update(x)
    return m.box(bone, name, frm, to, "peint", pal=pal, tone=t.get("north", 2), face_opts=fo, **opts)


def pelage(elems, ton=2.2, dens=None, **kw):
    """Fourrure du corps peinte comme la tête (1.51, peintre « peint » de rond_v1) : palette de la tête mesurée sur la
    photo, ton de chaque face selon sa normale réelle, plus sombre vers le bas et vers l'arrière, poil marqué."""
    o = dict(POIL_CORPS)
    o.update(kw)
    peindre(elems, "ours_tete", ton=ton, y=(BELLY, TOP + 4.0, 0.45), z=(Z0, Z1, 0.5), **o)
    if dens:
        for e in elems:
            e.opts["dens"] = dens
    return elems


def patte(m, body, nm, s, z, front):
    """Patte d'ours (1.51) : gros blocs nets comme la photo (presque aussi larges que la tête), arêtes à peine abattues,
    contour lisse de trois pièces, articulations lisibles, pivots au centre des articulations.
    Avant : os nm à l'épaule ; bras massif arrondi devant et derrière ; os nm_low au coude, bosse du coude derrière ;
    avant-bras à peine plus étroit ; large patte plantigrade posée à plat, quatre doigts arrondis, griffes ivoire.
    Arrière : os nm à la hanche ; grosse cuisse ronde de profil, genou devant ; jambe qui recule jusqu'au jarret ; os
    nm_low au jarret, pointe du jarret derrière ; canon court ; longue patte plantigrade à doigts et griffes."""
    fur = []
    if front:
        x = s * LEG_X
        b = m.bone(nm, body, (x, SH_Y, z + 0.4))                      # épaule
        fur += m.rbox(b, nm + "_bras", (x - 5.6, 9.4, z - 5.4), (x + 5.6, 15.2, z + 8.4), "fur", c=1.6, axis="x", diag=False)
        lo = m.bone(nm + "_low", b, (x, ELB_Y, z + 1.2))             # coude
        fur += m.rbox(lo, nm + "_coude", (x - 4.6, 8.4, z + 7.0), (x + 4.6, 11.2, z + 9.2), "fur", c=0.8, axis="x", diag=False)
        # 1.53 : l'avant-bras s'affine jusqu'au poignet (arêtes verticales bien abattues : section presque ronde), une touffe
        # de poil derrière le poignet, et le pied, plus large que le poignet, avance nettement devant (comme la photo)
        fur += m.rbox(lo, nm + "_avbras", (x - 5.2, 7.2, z - 5.8), (x + 5.2, 11.4, z + 8.0), "fur", c=1.8, axis="y", diag=False)
        fur += m.rbox(lo, nm + "_bombe", (x - 4.2, 7.6, z - 6.6), (x + 4.2, 11.2, z - 4.6), "fur", c=1.0, axis="x", diag=False)  # muscle devant
        fur += m.rbox(lo, nm + "_poignet", (x - POIGNET, 3.6, z - 4.6), (x + POIGNET, 7.4, z + 6.0), "fur", c=1.5, axis="y", diag=False)
        fur += m.rbox(lo, nm + "_touffe", (x - POIGNET + 0.8, 3.4, z + 5.6), (x + POIGNET - 0.8, 7.8, z + 7.4), "fur", c=0.7, axis="x",
                      diag=False)
        # 1.54.6 (V1g) : pied compact sous le poignet, comme les piliers de la photo (il courait sur 16,8 px devant une patte
        # de 15,2 px de haut) : doigts et griffes reculés de PIED_RECUL, sans dessus bombé (une marche de moins de profil)
        f, g = pied(m, lo, nm + "_pied", x, z + 6.9, z - 6.4 + PIED_RECUL, 12.6, 3.5, dessus=None, doigts=4, doigt=(3.1, 3.9, 3.0),
                    griffe=(1.0, 1.1, 0.8), griffe_mat="ivoire", recul=1.0, ecart=0.9)
    else:
        x = s * LEG_XB
        b = m.bone(nm, body, (x, HIP_Y, z - 0.4))                     # hanche
        fur += m.rbox(b, nm + "_cuisse", (x - 5.1, 8.4, z - 10.0), (x + 5.1, 19.4, z + 5.4), "fur", c=1.6, axis="x", diag=False)
        kc = np.array([x, (10.4 + HOCK_Y + 0.6) / 2, (z - 3.8 + z + 1.4) / 2])
        fur += m.rbox(b, nm + "_jambe", kc - (4.8, 3.8, 5.2), kc + (4.8, 3.8, 5.2), "fur", c=1.0, axis="y", diag=False,
                      rot=(-22, 0, 0), origin=kc)
        lo = m.bone(nm + "_low", b, (x, HOCK_Y, z + 1.4))           # jarret
        fur += m.rbox(lo, nm + "_jarret", (x - 3.6, HOCK_Y - 2.0, z + 3.4), (x + 3.6, HOCK_Y + 1.8, z + 5.8), "fur", c=0.8, axis="x",
                      diag=False)
        fur += m.rbox(lo, nm + "_canon", (x - 4.8, 2.6, z - 5.2), (x + 4.8, HOCK_Y + 1.6, z + 4.6), "fur", c=1.0, axis="y", diag=False)
        f, g = pied(m, lo, nm + "_pied", x, z + 3.8, z - 6.2, 12.4, 2.6, dessus=(1.4, 1.2), doigts=4, doigt=(3.0, 2.9, 2.4),
                    griffe=(1.2, 1.3, 1.4), griffe_mat="ivoire", recul=0.8, ecart=0.4)
    peindre(fur, "ours_patte", ton=1.45, y=(0.0, 20.0, 0.45), z=(-20.0, 20.0, 0.3), **POIL_PATTE)
    peindre(f, "ours_patte", ton=1.7, dessus=-1.0, y=(0.0, 20.0, 0.25), z=(-20.0, 20.0, 0.3), **dict(POIL_PATTE, biseau=0.5))   # patte plus claire dessus
    for e in g:                                                  # 1.53 : griffes de corne gris clair, plus l'ivoire blanc
        e.opts["pal"] = "griffe_ours"
    return b, lo


def build():
    m = montlib.Model(ID)
    body = m.bone("body", m.root, (0, 20.4, 0))
    # ------------------------------------------------------------------ corps : masses en ellipse
    cy = (BELLY + TOP) / 2
    pelage(masse(m, body, "corps", (0, cy, (Z0 + Z1) / 2), (HW, (TOP - BELLY) / 2, (Z1 - Z0) / 2), "fur", sec=12,
                 bouts=(0.16, 0.26)), ton=2.3, dens=0.4)
    # bosse des épaules, devant la selle ; poitrail bombé ; croupe ronde
    pelage(masse(m, body, "corps_bosse", (0, 29.4 + BOSSE, -16.2), (9.4, 5.6, 4.8), "fur", sec=12, bouts=(0.35, 0.5)), ton=2.0, dens=0.6)
    pelage(masse(m, body, "corps_poitrail", (0, 20.6, Z0 + 1.4), (8.8, 8.0, 2.6), "fur", sec=8, bouts=(0.5, 0.0),
                 sec_bout=(2,), echelons=((1.0, 0.75),)), ton=2.6, dens=0.6)
    pelage([m.box(body, "corps_ventre", (-HW + 2.4, BELLY - 0.8, -12.0), (HW - 2.4, BELLY + 0.4, 12.0), "fur")], ton=2.8)
    # ------------------------------------------------------------------ armure de flanc (plaques courbées)
    for s, k in SIDES:
        xin = s * (HW + 1.6)   # plaques un peu moins décollées : paire de la diligence comme avant
        arc_plates(m, body, "plaque_av_" + k, s, ((10.8, 35.4 + BOSSE), (12.4, 33.0 + BOSSE), (12.4, 21.2)), Z0 - 0.6, -2.2, 1.4, "acier_riv",
                   wrap=(40, 0), end_len=2.6, border=("bronze", 1), pal="acier_clair", rust=0.18, tone=2, rivet_step=8)
        # 1.53 : cadre de la chaudière en laiton clair (doré sur la photo), moins de rivets d'acier, clous dorés aux coins
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin, 27.8 + BOSSE / 2, -11.0), s, w=7.6, h=9.6, depth=1.2, bars=2, frame="laiton")
        arc_plates(m, body, "plaque_basse_" + k, s, ((13.5, 21.4), (13.5, 12.4)), Z0 - 0.4, -5.4, 0.5, "acier_riv",
                   wrap=(0, 0), end_len=2.4, pal="acier_clair", rust=0.18, tone=2, border=("acier_sombre", 1), rivet_step=7)
        xb = s * 13.5   # plaque basse en jupe, décollée pour les grosses pattes
        m.box(body, "cartouche_" + k, (min(xb - s * 0.1, xb + s * 0.3), 17.6, -15.0), (max(xb - s * 0.1, xb + s * 0.3), 20.0, -9.4),
              "laiton")
        m.box(body, "cartouche_c_" + k, (min(xb + s * 0.3, xb + s * 0.5), 18.3, -13.8), (max(xb + s * 0.3, xb + s * 0.5), 19.3, -10.6),
              "bronze")
        # plaque arrière en gradins : le bas déborde plus loin vers l'arrière que le haut (bord arrière penché)
        for prof, z1 in ((((10.6, 33.4), (12.4, 31.0)), Z1 - 1.0), (((12.4, 31.0), (12.4, 19.6)), Z1 - 0.2),
                         (((12.4, 19.6), (12.4, 13.2)), Z1 + 0.8)):
            arc_plates(m, body, "plaque_ar_" + k, s, prof, 3.6, z1, 1.4, "acier_riv", wrap=(0, 40), end_len=2.6, border=("bronze", 1),
                       pal="acier_clair", rust=0.18, tone=2, rivet_step=8)
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin, 24.8, 11.4), "x", s, r=5.3, teeth=8, depth=0.9)
        # 1.53 : clous et équerres de laiton aux coins des plaques, comme sur la photo (la demi-largeur maximale ne change pas)
        for xa, ep, pts, c in ((12.4, 0.25, ((22.0, -16.4), (22.0, -3.0), (33.6, -16.4), (33.6, -3.0)), 1.2),   # plaque avant
                               (12.4, 0.25, ((14.0, 4.4), (14.0, 17.2), (30.0, 4.4), (30.0, 16.2)), 1.2),     # plaque à engrenage
                               (13.5, 0.22, ((13.3, -18.6), (13.3, -6.4), (20.5, -18.6), (20.5, -6.4)), 1.6)):   # plaque basse
            for yy, zz in pts:
                m.box(body, "clou_plaque_" + k, (min(s * xa, s * (xa + ep)), yy - c / 2, zz - c / 2),
                      (max(s * xa, s * (xa + ep)), yy + c / 2, zz + c / 2), "laiton")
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
    pelage(masse(m, neck, "cou", (0, 24.0, -21.6), (8.0, 7.0, 3.8), "fur", sec=12, bouts=(0.0, 0.0)), ton=2.7, dens=0.6)  # brun foncé
    # ------------------------------------------------------------------ tête : bloc net à faces planes, pièces séparées
    head = m.bone("head", neck, (0, 26.0 + DYH, -24.6 + DZH))   # pivot inchangé (0 ; 27,2 ; −25,2)
    hw, hy0, hy1 = HEAD_W / 2, HEAD_Y0, HEAD_Y0 + HEAD_H         # demi-largeur, bas, haut du bloc
    zf, zb = HEAD_ZF, HEAD_ZF + HEAD_D                           # face avant, face arrière
    X = lambda a, b: (min(a, b), max(a, b))
    # bloc principal : arêtes verticales abattues de 1 px (deux cubes en croix), dessus clair, côtés plus foncés ; 1.53 :
    # arêtes du bas des côtés abattues aussi (1 × 1,6 px)
    # 1.54.8 (V1h) : arêtes verticales avant abattues en deux marches (crane, crane_j, crane_l : 3 cubes en croix)
    ya = hy0 + HEAD_H * ARC_Y                                    # bas de l'arcade, haut des yeux
    yo0, yo1, zo1 = ya - OEIL - 0.1, ya - 0.1, zf + JOUE_BIS + OEIL  # œil de côté (1.54, A2l) : bas, haut, arrière

    def cote(frm, to):
        return ombre_oeil_cote(frm, to, zo1, yo0, yo1) if OEIL_COTE else None
    f0, t0 = (-hw, hy0 + MENTON, zf + JOUE_BIS), (hw, hy1, zb - 1.0)
    bloc(m, head, "crane", f0, t0, "ours_tete", TONS_TETE, faces=cote(f0, t0), **POIL_TETE)
    f0, t0 = (-hw + 1.0, hy0 + 0.02, zf + JOUE_BIS / 2), (hw - 1.0, hy1 - 0.02, zb)
    bloc(m, head, "crane_j", f0, t0, "ours_tete", TONS_TETE, faces=cote(f0, t0), **POIL_TETE)
    # ombre autour des yeux sur la face avant (fractions de la face : u de gauche à droite, v du haut)
    fw = HEAD_W - 2 * JOUE_BIS
    yeux = []
    for xa_, xb_ in ((MUZ_W / 2 + 0.3, MUZ_W / 2 + 0.3 + OEIL), (-MUZ_W / 2 - 0.3 - OEIL, -MUZ_W / 2 - 0.3)):
        u0, u1 = (xa_ - (-fw / 2)) / fw, (xb_ - (-fw / 2)) / fw
        v0, v1 = (HEAD_H - HEAD_H * ARC_Y + 0.1) / HEAD_H, (HEAD_H - HEAD_H * ARC_Y + OEIL + 0.1) / HEAD_H
        yeux.append((u0 - 0.03, v0 - 0.02, u1 + 0.03, v1 + 0.04, 0.6))
    f0, t0 = (-hw + JOUE_BIS, hy0 + 0.04, zf), (hw - JOUE_BIS, hy1 - 0.04, zb - 0.5)
    fl = dict(cote(f0, t0) or {}, north={"marques": yeux})
    bloc(m, head, "crane_l", f0, t0, "ours_tete", TONS_TETE, faces=fl, **POIL_TETE)
    # arcade : le haut de la face avant déborde au-dessus des yeux (dessous sombre : les yeux sont dans l'ombre) ; 1.54.8 :
    # un peu moins large (les joues sont abattues), arête haut-avant abattue (arcade_haut : le front fuit vers le dessus)
    xa_ = hw - JOUE_BIS + 0.5
    bloc(m, head, "arcade", (-xa_, ya, zf - ARC), (xa_, hy1 - FRONT_BIS, zf + 0.6), "ours_tete", TONS_TETE)
    bloc(m, head, "arcade_haut", (-xa_ + 0.02, hy1 - FRONT_BIS - 0.02, zf - ARC + FRONT_BIS), (xa_ - 0.02, hy1 - 0.08, zf + 0.6),
         "ours_tete", TONS_TETE)
    bloc(m, head, "arcade_ombre", (-hw + JOUE_BIS, ya - 1.2, zf - 0.06), (hw - JOUE_BIS, ya, zf + 0.2), "ours_tete", {"north": 3.4},
         tache=0.1, biseau=0)
    # museau : boîte qui sort du bas-milieu de la face avant, dessus à 45 % de la hauteur, beige clair uni ; 1.54.6 (V1g) :
    # plus court, arêtes avant verticales et arêtes hautes des côtés abattues (deux cubes en croix)
    ym1 = hy0 + HEAD_H * MUZ_TOP
    ym0 = ym1 - MUZ_H
    zm = zf - MUZ_D                                               # bout du museau
    bloc(m, head, "museau", (-MUZ_W / 2, ym0, zm + MUZ_BIS), (MUZ_W / 2, ym1 - MUZ_BIS * 0.8, zf + 0.5), "ours_museau", TONS_MUSEAU,
         **POIL_MUSEAU)
    bloc(m, head, "museau_l", (-MUZ_W / 2 + MUZ_BIS, ym0 + 0.02, zm), (MUZ_W / 2 - MUZ_BIS, ym1, zf + 0.5), "ours_museau",
         TONS_MUSEAU, **POIL_MUSEAU)
    # truffe noire à cheval sur l'arête haut-avant du museau (noire dessus et devant), qui déborde un peu
    bloc(m, head, "truffe", (-NEZ[0] / 2, ym1 - NEZ[1] * 0.62, zm - 0.6), (NEZ[0] / 2, ym1 + NEZ[1] * 0.38, zm + NEZ[2] - 0.6), "ours_truffe",
         TONS_TRUFFE, faces={"up": {"reflets": [(0.18, 0.05, 0.42, 0.45)]}}, tache=0.2, poils=0, grain=0.4)
    # bouche : fente sombre entre museau et mâchoire ; mâchoire en retrait de 0,6 px
    m.box(head, "bouche", (-MUZ_W / 2 + 0.6, ym0 - 0.4, zm + 0.3), (MUZ_W / 2 - 0.6, ym0, zf + 0.2), "oeil_sombre")
    bloc(m, head, "machoire", (-MAC[0] / 2, ym0 - 0.4 - MAC[1], zm + 0.6), (MAC[0] / 2, ym0 - 0.4, zf + 0.2), "ours_museau",
         dict(TONS_MUSEAU, north=1.9, west=2.3, east=2.3), **POIL_MUSEAU)
    # yeux sombres à reflet blanc, de part et d'autre du haut du museau, sous l'arcade
    for s, k in SIDES:
        xa, xb = X(s * (MUZ_W / 2 + 0.3), s * (MUZ_W / 2 + 0.3 + OEIL))
        m.box(head, "oeil_" + k, (xa, ya - OEIL - 0.1, zf - 0.15), (xb, ya - 0.1, zf + 0.1), "oeil_sombre")
        xa, xb = X(s * (MUZ_W / 2 + 0.3 + OEIL * 0.5), s * (MUZ_W / 2 + 0.3 + OEIL))
        m.box(head, "oeil_reflet_" + k, (xa, ya - OEIL * 0.5 - 0.1, zf - 0.25), (xb, ya - 0.1, zf - 0.1), "ivoire_blanc")
        if OEIL_COTE:  # (1.54, A2l) œil de profil, juste derrière l'arête avant du côté du crâne
            # (débuts décalés de 0,05 px : pas de face confondue avec l'avant du crâne ni avec l'œil)
            xa, xb = X(s * (hw - 0.05), s * (hw + 0.15))
            m.box(head, "oeil_cote_" + k, (xa, yo0, zf + JOUE_BIS + 0.05), (xb, yo1, zo1), "oeil_sombre")
            xa, xb = X(s * (hw - 0.05), s * (hw + 0.25))
            m.box(head, "oeil_cote_reflet_" + k, (xa, ya - OEIL * 0.5 - 0.1, zf + JOUE_BIS + 0.1), (xb, yo1 - 0.05,
                  zf + JOUE_BIS + OEIL * 0.5), "ivoire_blanc")
    # sangle de laiton en travers du dessus, boucle relevée sur le côté gauche ; 1.53 : elle ne fait que passer l'arête
    # des côtés (sur la photo, le côté de la tête n'a pas de bande de laiton)
    zs0, zs1 = SANGLE_Z, SANGLE_Z + 2.0
    bloc(m, head, "sangle_tete", (-hw - 0.25, hy1, zs0), (hw + 0.25, hy1 + 0.6, zs1), "laiton", TONS_LAITON, **LAITON_NET)
    for s, k in SIDES:
        xa, xb = X(s * hw, s * (hw + 0.25))
        bloc(m, head, "sangle_tete_" + k, (xa, hy1 - 1.6, zs0), (xb, hy1, zs1), "laiton", TONS_LAITON, **LAITON_NET)
    bloc(m, head, "boucle_tete", (-6.0, hy1 + 0.4, zs0 - 0.6), (-2.6, hy1 + 1.3, zs1 + 0.6), "laiton", TONS_LAITON, **LAITON_NET)
    m.box(head, "boucle_tete_c", (-5.2, hy1 + 1.25, zs0 + 0.1), (-3.4, hy1 + 1.45, zs1 - 0.1), "fer")
    # oreilles aux coins haut-arrière (1.53 : rondes comme sur la photo, coins du haut abattus) : devant, rebord en « C »
    # (dessus, côté extérieur épais, côté intérieur mince) autour d'un creux sombre tourné vers l'avant ; pivots inchangés
    ew, eh, ein, ec = OREILLE
    TONS_OREILLE = dict(TONS_TETE, north=1.0, west=1.3, east=1.3)          # rebord plus clair que les côtés de la tête
    for s, k in SIDES:
        xo, xi = s * (hw - 0.3), s * (hw - 0.3 - ew)
        ey0, ey1 = hy1 - ein, hy1 - ein + eh
        ez0, ez1 = EAR_Z, EAR_Z + EAR_D
        r = EAR_D * 0.4                                           # épaisseur du rebord devant le fond
        ear = m.bone("ear_" + k, head, (s * (hw - EAR / 2), hy1 - 0.5, (ez0 + ez1) / 2))
        xa, xb = X(xi, xo)
        bloc(m, ear, "oreille_" + k, (xa, ey0, ez0 + r), (xb, ey1 - ec, ez1), "ours_tete", TONS_OREILLE)
        # haut arrondi en deux marches (de face : une oreille ronde, plus un carré)
        x0, x1 = X(xi + s * 0.7, xo - s * 0.7)
        bloc(m, ear, "oreille_haut_" + k, (x0, ey1 - ec - 0.02, ez0), (x1, ey1 - ec * 0.45, ez1 - 0.02), "ours_tete", TONS_OREILLE)
        x0, x1 = X(xi + s * 1.9, xo - s * 1.9)
        bloc(m, ear, "oreille_sommet_" + k, (x0, ey1 - ec * 0.45 - 0.02, ez0 + 0.2), (x1, ey1, ez1 - 0.2), "ours_tete", TONS_OREILLE)
        x0, x1 = X(xo - s * 1.9, xo)
        bloc(m, ear, "oreille_bord_" + k, (x0, ey0, ez0), (x1, ey1 - ec, ez0 + r), "ours_tete", TONS_OREILLE)
        x0, x1 = X(xi, xi + s * 1.1)
        bloc(m, ear, "oreille_int_" + k, (x0, ey0, ez0), (x1, ey1 - ec, ez0 + r), "ours_tete", TONS_OREILLE)
        c0, c1 = X(xi + s * 1.1, xo - s * 1.9)
        bloc(m, ear, "oreille_creux_" + k, (c0, ey0, ez0 + r - 0.12), (c1, ey1 - ec, ez0 + r), "ours_creux", {"north": 1.4}, grad=1.8,
             biseau=0, tache=0.2, poils=0)
        m.rotate_bone(ear, (0, -s * EAR_YAW, 0), about=(s * hw, hy1 - EAR_IN, ez0))   # creux tourné vers l'extérieur (visible de 3/4)
        m.shift_cubes(ear, (0, 0, -EAR_AV))                       # 1.54.8 : sur le dessus de la tête, pivot inchangé
    for e in neck.children:  # cubes du cou seuls (la tête a déjà monté)
        if not isinstance(e, montlib.Bone):
            for a_ in ("frm", "to", "origin"):
                v = getattr(e, a_)
                v[1] += DYH * 0.6
    # ------------------------------------------------------------------ petite queue ronde
    t1 = m.bone("tail", body, (0, 24.0, Z1 - 0.6))
    pelage(masse(m, t1, "queue", (0, 23.4, Z1 + 0.4), (2.0, 1.9, 1.6), "fur", sec=8, bouts=(0.0, 0.4), sec_bout=(2,),
                 echelons=((1.0, 0.65),), rot=(-20, 0, 0)), ton=2.2)
    # ------------------------------------------------------------------ pattes épaisses, griffes claires
    for s, k in SIDES:
        patte(m, body, "leg_f" + k, s, LEG_ZF, True)
        patte(m, body, "leg_b" + k, s, LEG_ZB, False)
    # métal propre (1.51) : acier gris chaud et laiton à reflet, sans mouchetis de rouille ; cuir uni sans pointillés
    metal_propre(m, pals={"acier": ("acier_ours", 1.8), "acier_riv": ("acier_ours", 1.8)}, cuir=dict(tache=0.3, poils=0, grain=0.3,
                                                                                                  cellule=6, grad=0.6))
    if FER_ROUILLE:  # (1.54, A2n) plaques de flanc en fer rouillé ; bords de bronze et rivets inchangés
        for e in m.elements:
            if e.name.startswith(PLAQUES_ROUILLE) and e.opts.get("pal") == "acier_ours":
                e.opts["pal"] = FER_ROUILLE
    # 1.53.5 (revue en jeu) : faces confondues reculées de 0,06 px (pattes, planches, caisse, engrenages).
    # 1.54.4 (V1f) : après la peinture (l'atlas ne dépend plus de la passe), huit passes ; net : une face déjà devant,
    # même de 0,02 px, le reste (la passe par défaut de la 1.53.5 inversait 71 de ces écarts voulus).
    # 1.54.6 (V1g) : quatre grilles de tampons (une fente fine vue ou non selon la boîte englobante du modèle)
    # 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, éclairage d'entité du jeu, cap moyen) :
    # la moitié de l'écart à la photo, seulement au-delà de 20 %, zones stables d'au moins 5 % (règle de la V2j)
    gains_jeu(m, GAINS_JEU)
    scintillement.corriger_montlib_apres_peinture(m, passes=8, net=0.005, grilles=4)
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
