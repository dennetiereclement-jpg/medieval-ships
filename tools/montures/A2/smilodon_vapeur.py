"""#6 smilodon_vapeur : tigre à dents de sabre à vapeur (équipe A2, 1.50.0).

D'après la case 06 de la planche : félin bas et compact, épaules hautes et dos qui descend en courbe (tranches fines
chanfreinées) vers la croupe ; pelage sable taché de brun en taches irrégulières sur le dos et les flancs, dessous
plus clair ; grosse tête de félin modelée (crâne arrondi, front, arcades, museau en deux paliers, joues, oreilles
rondes, nez sombre) ; (1.52) gueule fermée, arcades marquées au-dessus des yeux lumineux, deux sabres plats ivoire
qui sortent sous la babine et finissent un peu sous le menton en se courbant vers l'arrière (1.54, A2m : plus courts) ;
yeux orange lumineux, bandeau de cuir ; armure brune et rouille
bordée d'or : plaque sur le garrot, épaulières portant une chaudière à trois fentes lumineuses, plaque arrière avec
un engrenage de bronze ; sangles et boucles dorées ; selle de cuir, couverture roulée, ballot, coffre et coffret à
lucarne lumineuse, sacoches ; longue queue tombante ; pattes avant puissantes, coude plié.
"""
import math

import numpy as np

import montlib
from roues import roue

ID = "smilodon_vapeur"

# (1.51) pelage peint à la main (peintre « peint » de montlib) : palettes de 5 tons d'après la photo, du plus clair au plus
# sombre ; taches douces brun-roux sur crème, traits de poil, liseré clair en haut, plus sombre vers le bas et l'arrière
P_FUR = ["f4e2c0", "dcbc8c", "b8804c", "84502a", "52301a"]
P_LIGHT = ["f6e8cc", "e6d0a8", "c8aa80", "9c7c58", "6a5038"]
P_CAP = ["c48a50", "a0662f", "7c4a20", "5a3216", "3a1e0e"]


def _peint(pal, tone, tache=0.6, cellule=6, **kw):
    d = dict(pal=pal, tone=tone, tache=tache, cellule=cellule, grain=0.4, traits=1 / 30.0, grad=0.8, arriere=0.5)
    d.update(kw)
    return ("peint", d)


# (1.54, A2l) ivoire des sabres : lame, taches, pointe
SABRE_IVOIRE = ("e6c486", "d8b070", "f0d49a")
# gain de luminance des tronçons du sabre, de la racine à la pointe (A2i : 1,12 à 1,24)
SABRE_GAIN = (1.6, 0.1)

MATS = {
    "fur": _peint(P_FUR, 0.95, tache=1.35, cellule=4),
    "fur_back": _peint(P_FUR, 1.7, tache=1.2, cellule=4),
    "fur_shade": _peint(P_FUR, 1.8, tache=0.8, cellule=5),
    "fur_dark": _peint(P_CAP, 3.0, tache=0.4),
    "fur_light": _peint(P_LIGHT, 0.9, tache=0.7, cellule=5),
    "fur_light_shade": _peint(P_LIGHT, 1.5, tache=0.5),
    "fur_white": _peint(P_LIGHT, 0.45, tache=0.3, arriere=0.3),
    "fur_cap": _peint(P_CAP, 1.6, tache=0.6, cellule=5),
    # (1.51, 2e passe) tache ocre devant le poignet des pattes avant (photo)
    "fur_wrist": _peint(P_CAP, 0.9, tache=0.9, cellule=4),
    "paw": _peint(P_LIGHT, 1.0, tache=0.35, arriere=0.2),
    # laiton, or et bronze polis : reflet clair ; acier propre (sans rayures)
    "brass": ("gold", dict(base="a87a2c", light="d2a850", reflet="f4dc98")),
    "gold": ("gold", dict(base="c08a2e", light="e6b454", reflet="fae6a8")),
    "bronze": ("gold", dict(base="84552a", light="ac7840", reflet="d8a868")),
    "nose": ("plain", dict(base="2a1c16", noise=2)),
    "mouth": ("plain", dict(base="5a1a16", noise=2)),
    "claw": ("plain", dict(base="e2d6ba", spots=[("cdbf9e", 0.16, 2, 3)])),
    "fang": ("plain", dict(base="f0d8a0", spots=[("dcc084", 0.14, 2, 3)])),
    # (1.52) ivoire chaud et doré des sabres de la photo, qui tranche sur la fourrure claire
    # (1.54, A2i) ivoire plus clair (revue V2i)
    # (1.54, A2l) ivoire doré saturé (revue V2m) : l'ivoire presque blanc devenait en jeu un beige gris de la couleur des
    # pattes (luma 92, saturation 0,13 contre 122 et 0,33 sur la photo)
    "sabre": ("plain", dict(base=SABRE_IVOIRE[0], spots=[(SABRE_IVOIRE[1], 0.14, 2, 3)])),
    "sabre_tip": ("plain", dict(base=SABRE_IVOIRE[2])),
    "fang_tip": ("plain", dict(base="f4ead0")),
    "helmet": ("leather", dict(base="6e4022", stitch_col="b88450")),
    "chest_box": ("wood", dict(base="6a4226")),
    "saddle": ("leather", dict(base="70391e", stitch_col="c08a50")),
    "pack": ("leather", dict(base="5e3820", stitch_col="b08050")),
    # armure d'acier gris clair, bien détachée du cuir brun, bordée d'or
    "steel": ("metal", dict(base="a6a59f", net=True)),
    "steel_dark": ("metal", dict(base="5e5c58", rivets=False, net=True)),
    "rust": ("metal", dict(base="8a4a26", spots=[("783e20", 0.16, 2, 3), ("9a5a30", 0.08, 2, 3)])),
}

X = 7.6  # demi-largeur du tronc
# (1.52) proportions de la photo : corps plus ramassé (l'arrière avance de CZ px, la place ne bouge pas), tête plus
# grosse (agrandie de SHS autour de son pivot, 1,1 en 1.51) et plus large (WX en plus, en x seulement), sabres longs
# (SAB px avant agrandissement)
CZ, SHS, SAB = 2.5, 1.12, 8.4
WX = 1.15
# 1.54 (mâchoires) : pivot de jaw à la charnière, bajoues sur la charnière, museau prolongé (False : comme en 1.53)
MACHOIRES = True
JA = 1.0  # (1.52) ouverture de la mâchoire au repos (degrés, dans les cubes ; 15 en 1.51) : gueule fermée derrière les sabres
SCV = (0.0, 0.22)  # (1.52) courbure des sabres vers l'arrière (pente z/y à la racine, puis gain jusqu'à la pointe)
HLOW = (0.0, -0.5, -0.6)  # décalage des cubes de la tête (le pivot ne bouge pas)
NKZ = -0.3  # décalage des cubes du cou vers l'avant
# (1.53) arrière du crâne relevé : sous CRY et derrière CRZ (coordonnées de la tête avant agrandissement), le bas de
# l'arrière du crâne est ôté, pour qu'il ne rentre pas dans le haut de l'épaule tête basse et tournée ; MAR : coins
# arrière de la mâchoire coupés
CRY, CRZ, MAR = 17.0, -24.6, 1.2
# (1.54, A2i) revue V2i :
# - tête plus grosse (TETE_K en plus de SHS, autour du même pivot) et portée plus haut : les cubes du cou et de la tête
#   tournent de COU_LEVE degrés (museau vers le haut) autour du pivot du cou ; les pivots de neck et head ne bougent pas,
#   ceux des oreilles, des yeux et de la mâchoire suivent leurs cubes (1 et 0 : comme avant)
# - sabres de SABRE_L px de long une fois la tête agrandie, larges de SABRE_W px à la racine (de face comme de profil),
#   droits dans la tête : la tête relevée les penche de COU_LEVE degrés vers l'avant
# - masque brun réduit au front (chanfrein, nuque et joues claires), collier en deux lanières de COLLIER_H px, avant du
#   tapis de selle reculé de TAPIS_AR px pour dégager les épaules, sauf sous le siège et le pommeau, qui ne bougent pas
#   (seat_0 non plus : un pommeau plus près du cavalier entre dans ses jambes)
TETE_K = 1.2
COU_LEVE = 10.0
# (1.54, A2l) revue V2m : sabres plus larges (2,6 px en A2i ; en jeu, ils finissaient à 1 px et passaient pour des
# pattes), lame pleine jusqu'au dernier tronçon, qui seul s'affine (SABRE_POINTE de la largeur) ; longueur inchangée
SABRE_L, SABRE_W = 13.0, 3.0
# (1.54, A2m) revue en jeu de la 1.54.15 : sabres raccourcis à 7,5 px (13 en A2i et A2l : de trois-quarts, vus d'en
# haut, ils descendaient presque au sol, épais comme des pattes avant, et se lisaient comme deux pattes de plus) ; au
# repos, la pointe finit à y 11,7 (6,2 avant) : 1,5 px sous le menton, à mi-hauteur des épaules, au-dessus du coude
# (pivot à y 10) et loin au-dessus du bas de l'épaule (y 7,4). Lame un peu courbe vers l'arrière (droite en A2i et A2l) :
# pente z/y dans la tête SABRE_COURBE[0] à la racine, plus SABRE_COURBE[1] jusqu'à la pointe ; avec la tête relevée de
# COU_LEVE degrés, le premier tronçon penche de 4° vers l'avant (10° en A2l), le dernier de 14° vers l'arrière. Mêmes
# tronçons (pas de cube en plus), même couleur, même largeur.
# Racine avancée à SABRE_Z (-34,4) et avant du menton reculé à MENTON_Z (-34,8) : tête relevée, le coin bas du menton
# avançait de 0,06 px devant le bas des babines, et de profil on voyait le fond entre le menton et la babine
# (`jaw_check`, bouche fermée) ; les longs sabres penchés vers l'avant le cachaient, les courts doivent passer devant
SABRE_L = 7.5
SABRE_COURBE = (0.05, 0.45)
SABRE_Z = -34.6
MENTON_Z = -34.4
# (1.54, A2m) bout de la queue allongé de QUEUE_BOUT_AR px vers l'arrière (0 avant) : les sabres plus courts reculaient
# l'avant du modèle de 1,157 px (le bout d'un sabre en était le point le plus en avant). Le socle tire de la longueur du
# modèle sa cadence la plus rapide (MontureAllure.cadenceMax) : plus court, le smilodon arrêté gardait une patte arrière
# à 6,5° (MontureAllureTest, l'arrêt revient au repos : 6° permis). Longueur gardée à 79,135 px
QUEUE_BOUT_AR = 1.287
SABRE_POINTE = 0.6
# (1.54, A2l) bord avant des lames gardé à sa place de la 1.54.14 (largeur SABRE_W_AV et effilement d'alors) : elles
# s'élargissent vers l'arrière. Plus larges vers l'avant, elles allongeaient le modèle de 0,36 px (le bout du sabre est
# son point le plus en avant), et la cadence que le socle tire de cette longueur (MontureMarcheTest, escalier)
SABRE_W_AV = 2.6
# (1.54, A2l) bajoues prolongées de BAJOUE_AR px vers l'arrière : mâchoire ouverte à 25°, son coin arrière (haut)
# sortait de 0,53 px de profil derrière le coin bas arrière de la bajoue, penché par la tête relevée (déjà là en
# 1.54.14 ; jaw_check, qui lit au dixième de px, le voit depuis que les sabres plus larges décalent sa grille)
BAJOUE_AR = 0.6
# (1.54, A2l) dessus de la tête : hauteur de la calotte plate (None : crâne haut, dôme et bandeau arrondis de l'A2i)
CALOTTE = 25.2
MASQUE_FRONT = True
COLLIER_H = 1.0
TAPIS_AR = 3.0


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : corps S 1,57, tête S 1,38, pattes S 1,39, selle L 2,10, métal L 1,39 (5,0 %)
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : corps S 1,21, tête S 1,34, pattes S 1,36, selle L 1,36 ;
# gains précédents multipliés par : corps S × 1,103, tête S × 1,171, pattes S × 1,178, selle L × 1,179
GAINS_JEU = {"corps": (1.0, 1.417), "tete": (1.0, 1.393), "pattes": (1.0, 1.408), "selle": (1.827, 1.0),
             "metal": (1.195, 1.0)}

def build():
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.63)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    m.bone("root", (0, 0, 0))
    # (1.51) corps porté 1,5 px plus haut sur des pattes plus longues (proportions de la photo) ; seat_0 suit (+1,5)
    lift = m.offset((0, 1.5, 0))
    lift.__enter__()
    m.bone("body", (0, 19, 0), "root")
    B = "body"
    belly = {"bottom": "fur_light", "all": "fur"}
    # ------------------------------------------------------------------ tronc : épaules hautes, dos qui descend vers la croupe
    # dos en courbe : quatorze tranches fines, chacune chanfreinée (un chapeau plus étroit de 0,9 px sur les arêtes du dos)
    # tronc en ellipse : huit tranches à section octogonale (dos coupé de 2,2 px, ventre de 1,4 px), plus étroites aux
    # deux bouts (poitrail et croupe en dôme de deux étages)
    # fauve trapu : épaules hautes et larges, poitrail bas, dos qui descend nettement vers la croupe
    # (passe 4f) avant-train plus bas (garrot 1,8 px plus bas), épaules plus larges et plus rondes ; reins et croupe
    # relevés de 0,6 px : le dos descend vers les épaules
    tr = ((-17.4, -16.2, 11.8, 25.0, 6.6), (-16.2, -14.6, 11.0, 27.0, 8.0), (-14.6, -9.6, 11.0, 26.6, 8.6),
          (-9.6, -6.0, 11.8, 26.8, 8.2), (-6.0, 1.0, 12.2, 27.4, 7.4), (1.0, 8.0, 11.6, 26.8, 7.1), (8.0, 13.4, 12.4, 26.6, 7.0),
          (13.4, 18.2, 13.2, 25.6, 6.8), (18.2, 19.9, 14.0, 24.6, 5.6))
    tr = tuple((z0 - CZ, z1 - CZ, y0, y1, hw) if z0 >= 7.9 else ((z0, z1 - CZ, y0, y1, hw) if z1 > 7.9 else (z0, z1, y0, y1, hw))
               for z0, z1, y0, y1, hw in tr)
    for i, (z0, z1, y0, y1, hw) in enumerate(tr):
        mat = {"north": "fur_light", "bottom": "fur_light", "all": "fur"} if i < 2 else belly
        m.rbox(B, "tronc%d" % i, (-hw, y0, z0), (hw, y1, z1), mat, c=2.8 if i in (1, 2, 3) else 2.2, cb=1.4, corners="all",
               ends=i in (0, 1, 7, 8),
               mat_top="fur_back" if i > 1 else None)
    m.box(B, "fesses", (-5.6, 15.0, 19.9 - CZ), (5.6, 24.0, 20.9 - CZ), "fur_shade")
    m.box(B, "fesses_bas", (-4.4, 16.2, 19.4 - CZ), (4.4, 22.0, 19.9 - CZ), "fur_shade")
    # ventre et poitrail beige chaud
    m.box(B, "ventre_bas", (-5.4, 11.0, -3.0), (5.4, 11.8, 6.0), "fur_light")
    for i, (z, y) in enumerate(((-17.9, 13.0), (-18.1, 17.2), (-17.8, 21.4))):
        m.box(B, "touffe_poitrail%d" % i, (-4.0 + (i % 2), y - 1.8, z - 0.6), (4.0 - (i % 2), y + 1.8, z + 0.6), "fur_light")
    for s, sx in (("l", -1), ("r", 1)):
        # fourrure claire du bas des flancs, en dents de scie
        for i, z in enumerate((-3.6, 0.6, 4.8 - CZ / 2, 9.0 - CZ, 13.2 - CZ)):
            x0 = sx * (7.3 if z < 6 else 7.0)
            m.box(B, "frange_%s%d" % (s, i), (min(x0, x0 + sx * 0.6), 11.4 + (i % 2) * 0.6 + (0.8 if z > 6 else 0), z),
                  (max(x0, x0 + sx * 0.6), 13.6 + (0.8 if z > 6 else 0), z + 3.2), "fur_light_shade")
        m.box(B, "flanc_touffe_" + s, (min(sx * X, sx * 8.0), 11.6, -15.0), (max(sx * X, sx * 8.0), 16.4, -6.4), "fur_light_shade")
    # ------------------------------------------------------------------ garrot : bosse des épaules sous une plaque rouille bordée d'or
    # plaque du garrot en arc : une plaque sur le dessus des épaules, deux plaques inclinées de 30° qui descendent sur
    # leurs flancs ; arête dorée au milieu
    m.rbox(B, "plaque_garrot", (-3.8, 26.6, -15.0), (3.8, 27.5, -11.2), "steel", c=0.4, axis="x", corners="top")
    m.box(B, "plaque_garrot_arete", (-0.8, 27.5, -14.8), (0.8, 27.9, -11.4), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        cg = np.array([sx * 5.75, 25.75, -13.1])
        m.cbox(B, "plaque_garrot_" + s, cg, (3.8, 0.9, 3.8), "steel", rot=(0, 0, -30 * sx), origin=cg)
        cr = cg + np.array([sx * 0.25, 0.43, 0.0]) * 1.2
        m.cbox(B, "plaque_garrot_rivet_" + s, cr, (0.9, 0.4, 0.9), "brass", rot=(0, 0, -30 * sx), origin=cr)
    # ------------------------------------------------------------------ épaulières d'armure brune à bord d'or + chaudières
    for s, sx in (("l", -1), ("r", 1)):
        xo = sx * 8.9
        m.box(B, "epauliere_" + s, (min(sx * 8.0, xo), 17.2, -15.5), (max(sx * 8.0, xo), 25.8, -4.7), "steel")
        m.box(B, "epauliere_dessus_" + s, (min(sx * 6.4, xo), 25.8, -15.1), (max(sx * 6.4, xo), 26.5, -8.6), "steel")
        # plaque en arc : une troisième plaque tournée de 45° arrondit le coin entre le flanc et le dessus de l'épaulière
        ca = np.array([sx * 8.75, 25.8, -11.85])
        m.cbox(B, "epauliere_arrondi_" + s, ca, (0.9, 2.0, 6.5), "steel", rot=(0, 0, 45 * sx), origin=ca)
        m.box(B, "epauliere_bord_av_" + s, (min(xo, sx * 9.3), 17.2, -15.8), (max(xo, sx * 9.3), 24.0, -14.8), "gold")
        m.box(B, "epauliere_bord_ar_" + s, (min(xo, sx * 9.3), 17.2, -5.4), (max(xo, sx * 9.3), 24.0, -4.4), "gold")
        m.box(B, "epauliere_bas_" + s, (min(sx * 7.9, sx * 9.3), 16.6, -15.8), (max(sx * 7.9, sx * 9.3), 17.3, -4.4), "bronze")
        n = "1" if s == "l" else "2"
        m.bone("glow_" + n, (sx * 9.2, 20.6, -10.1), B)
        m.boiler(B, "glow_" + n, "chaudiere_" + s, sx * 8.9, sx, 17.9, 23.6, -12.9, -7.3)
        # évent de vapeur à l'arrière de l'épaulière (repère smoke_n), hors des jambes du cavalier
        ex = sx * 8.3
        m.box(B, "event_" + s, (ex - 0.7, 26.4, -6.9), (ex + 0.7, 30.4, -5.5), "brass")
        m.box(B, "event_bague_" + s, (ex - 0.9, 29.9, -7.1), (ex + 0.9, 30.5, -5.3), "bronze")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (ex, 30.6, -6.2), B)
    # ------------------------------------------------------------------ plaques arrière avec engrenage
    rz = m.offset((0, 0, -CZ))
    rz.__enter__()
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 7.2, sx * 8.4
        m.box(B, "cuissard_" + s, (min(xi, xo), 15.0, 8.6), (max(xi, xo), 24.6, 17.4), "steel")
        m.box(B, "cuissard_bord_" + s, (min(xo, sx * 8.8), 23.8, 8.4), (max(xo, sx * 8.8), 24.8, 17.6), "gold")
        m.box(B, "cuissard_bas_" + s, (min(xo, sx * 8.8), 14.6, 8.4), (max(xo, sx * 8.8), 15.4, 17.6), "bronze")
        m.box(B, "cuissard_disque_" + s, (min(xo, sx * 8.8), 16.8, 9.8), (max(xo, sx * 8.8), 23.6, 16.2), "steel_dark")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, (sx * 9.3, 20.2, 13.0), B)
        # (1.53) roues.roue : jante aux segments tangents (montlib.gear d'axe x les tournait en rayons), mêmes réglages
        roue(m, g, "engrenage_" + s, (sx * 9.3, 20.2, 13.0), 3.2, ring=1.0, thick=0.9, dent=(1.0, 1.024), mat="bronze",
             croix="iron", entre=True, moyeu=1.088, retrait=0.15)
    rz.__exit__()
    # ------------------------------------------------------------------ sangles et boucles du milieu
    for i, z in enumerate((-3.4, 4.2)):
        for s, sx in (("l", -1), ("r", 1)):
            m.box(B, "sangle_%s%d" % (s, i), (min(sx * 7.3, sx * 7.8), 11.8, z), (max(sx * 7.3, sx * 7.8), 26.8, z + 1.4), "strap")
            m.box(B, "boucle_%s%d" % (s, i), (min(sx * 7.8, sx * 8.3), 12.6, z - 0.3), (max(sx * 7.8, sx * 8.3), 14.2, z + 1.7), "gold")
    # ------------------------------------------------------------------ selle, bagages empilés, sacoches (le tapis suit la pente du dos)
    m.bone("saddle", (0, 28, 2), B)
    S = "saddle"
    ta = TAPIS_AR  # (1.54, A2i) avant du tapis reculé
    m.box(S, "tapis", (-7.9, 26.6, -5.0 + ta), (7.9, 27.6, 6.4), "saddle")
    if ta:  # sous le siège et le pommeau, qui ne bougent pas (jambes du cavalier), le tapis garde son avant
        m.box(S, "tapis_avant", (-4.8, 26.6, -5.0), (4.8, 27.6, -5.0 + ta), "saddle")
    m.box(S, "tapis_reins", (-7.7, 25.8, 6.4), (7.7, 26.8, 12.4 - CZ), "saddle")
    m.box(S, "tapis_croupe", (-7.5, 24.8, 12.4 - CZ), (7.5, 25.8, 17.6 - CZ), "saddle")
    # bords du tapis pliés sur le biseau du dos : ils tombent jusqu'au début du biseau (pas de vide sous le tapis)
    for k, (z0, z1, yb) in enumerate(((-5.0 + ta, 6.4, 26.6), (6.4, 12.4 - CZ, 25.8), (12.4 - CZ, 17.6 - CZ, 24.8))):
        sl = [t for t in tr if t[0] < z1 and t[1] > z0]
        hw, ylo = min(t[4] for t in sl), min(t[3] for t in sl) - 2.2
        for s, sx in (("l", -1), ("r", 1)):
            m.box(S, "tapis_pli_%s%d" % (s, k), (min(sx * (hw - 2.2), sx * hw), ylo, z0), (max(sx * (hw - 2.2), sx * hw), yb + 0.3, z1),
                  "saddle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pan_" + s, (min(sx * 7.4, sx * 8.0), 22.4, -4.6 + ta), (max(sx * 7.4, sx * 8.0), 26.6, 12.0 - CZ), "saddle")
        m.box(S, "tapis_frange_" + s, (min(sx * 7.4, sx * 8.1), 21.9, -4.8 + ta), (max(sx * 7.4, sx * 8.1), 22.5, 12.2 - CZ), "gold")
    m.box(S, "siege", (-4.8, 27.6, -3.0), (4.8, 29.3, 4.4), "saddle")
    m.box(S, "siege_creux", (-3.8, 29.3, -2.0), (3.8, 29.6, 3.6), "leather_dark")
    m.rbox(S, "pommeau", (-1.0, 29.3, -4.8), (1.0, 31.9, -3.2), "leather_dark", c=0.45, axis="y")
    m.box(S, "pommeau_cap", (-1.3, 31.7, -5.0), (1.3, 32.3, -3.0), "gold")
    m.rbox(S, "troussequin", (-5.0, 29.3, 4.2), (5.0, 31.1, 5.6), "leather_dark", c=0.6, axis="x", corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "troussequin_corne_" + s, (sx * 4.2 - 0.8, 31.1, 4.2), (sx * 4.2 + 0.8, 32.9, 5.6), "leather_dark")
    # rouleau en travers, ballot de cuir, coffre d'acier et rouleau dessus, coffret à lucarne au bout
    m.roll(S, "couverture", (0, 28.8, 7.4 - 0.4 * CZ), 15.4, 1.9, axis="x", mat="roll_red")
    rzs = m.offset((0, 0, -CZ))
    rzs.__enter__()
    m.box(S, "ballot", (-6.2, 26.6, 8.6), (6.2, 29.8, 16.4), "pack")
    m.strap(S, "ballot_sangle_a", -6.2, 6.2, 26.6, 29.8, 9.8, 10.8)
    m.strap(S, "ballot_sangle_b", -6.2, 6.2, 26.6, 29.8, 14.2, 15.2)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "ballot_boucle_" + s, (min(sx * 6.6, sx * 7.0), 27.6, 9.6), (max(sx * 6.6, sx * 7.0), 28.8, 11.0), "gold")
    m.box(S, "coffre", (-6.0, 30.2, 8.8), (-0.6, 32.6, 13.0), "steel")
    m.rbox(S, "coffre_couvercle", (-6.2, 32.6, 8.6), (-0.4, 33.8, 13.2), "steel_dark", c=0.9, axis="x", corners="top")
    m.roll(S, "rouleau_haut", (3.3, 31.2, 10.6), 6.4, 1.4, axis="z", mat="roll_brown", straps=1)
    m.box(S, "coffret", (-3.2, 29.8, 13.6), (3.2, 32.4, 16.6), "chest_box")
    m.box(S, "coffret_bord", (-3.4, 32.0, 13.4), (3.4, 32.8, 16.8), "bronze")
    m.bone("glow_3", (-3.3, 31.0, 15.1), S)
    m.box("glow_3", "lucarne", (-3.5, 30.3, 14.2), (-3.2, 31.8, 16.0), "glow")
    m.box(S, "lucarne_cadre_h", (-3.6, 31.8, 14.0), (-3.2, 32.1, 16.2), "brass")
    m.box(S, "lucarne_cadre_b", (-3.6, 30.0, 14.0), (-3.2, 30.3, 16.2), "brass")
    m.box(S, "coffret_poignee", (-1.0, 32.8, 14.6), (1.0, 33.4, 15.6), "iron")
    m.roll(S, "couverture_bas", (0, 26.6, 18.2), 11.0, 1.4, axis="x", mat="roll_brown")
    rzs.__exit__()
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 8.0, sx * 10.0
        lo, hi = min(xi, xo), max(xi, xo)
        m.rbox(S, "sacoche_" + s, (lo, 15.2, -2.2), (hi, 23.0, 5.6), "leather", c=0.6, corners=[(sx, 1), (sx, -1)])
        m.box(S, "sacoche_rabat_" + s, (min(xo, xo + sx * 0.4), 19.4, -2.4), (max(xo, xo + sx * 0.4), 23.2, 5.8), "leather_dark")
        m.box(S, "sacoche_boucle_" + s, (min(xo + sx * 0.4, xo + sx * 0.8), 18.6, 0.9), (max(xo + sx * 0.4, xo + sx * 0.8), 20.2, 2.5), "gold")
        m.box(S, "sacoche_laniere_" + s, (lo, 23.0, 0.5), (hi, 26.6, 2.9), "strap")
    m.bone("seat_0", (0, 29.6, 0.8), S)
    # ------------------------------------------------------------------ cou court et épais, collier
    m.bone("neck", (0, 20.2, -16.0), B)
    N = "neck"
    leve = m.tourne((COU_LEVE, 0, 0), (0, 20.2, -16.0), garde=("head",))  # (1.54, A2i) cou et tête relevés
    leve.__enter__()
    # (passe 4f) cou avancé avec la tête (cubes seuls, le pivot ne bouge pas), dessus plus bas sous la plaque du garrot
    nk = m.offset((0, 0, NKZ), pivots=False)
    nk.__enter__()
    m.box(N, "cou", (-6.2, 17.6, -21.6), (6.2, 22.6, -16.2), {"bottom": "fur_light", "north": "fur_light", "all": "fur"})
    # (1.54, A2i) cou relevé : son dessus monte d'autant, il est abaissé d'un px pour rester sous la plaque du garrot
    # quand le cou plonge
    m.rbox(N, "cou_haut", (-6.2, 22.6, -20.0), (6.2, 26.0 - COU_LEVE * 0.1, -16.2), "fur", c=1.8, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collerette_" + s, (min(sx * 6.2, sx * 6.9), 17.8, -20.4), (max(sx * 6.2, sx * 6.9), 23.8, -17.0), "fur_shade")
    if COLLIER_H:  # (1.54, A2i) deux lanières fines au lieu d'un collier de 6,4 px
        ch = COLLIER_H
        m.box(N, "collier", (-6.7, 19.6, -20.0), (6.7, 19.6 + ch, -18.2), "leather_dark")
        m.box(N, "collier_haut", (-6.5, 23.0, -20.0), (6.5, 23.0 + ch, -18.2), "leather_dark")
        ry = (19.6 - 0.2, 19.6 + ch + 0.2, 19.6 + 0.1, 19.6 + ch - 0.1)
    else:
        m.box(N, "collier", (-6.7, 17.6, -20.0), (6.7, 24.0, -18.2), "leather_dark")
        m.box(N, "collier_haut", (-5.4, 24.0, -20.0), (5.4, 25.6, -18.2), "leather_dark")
        ry = (18.0, 20.2, 18.6, 19.6)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * 6.7, sx * 7.3), ry[0], -19.8), (max(sx * 6.7, sx * 7.3), ry[1], -18.4), "gold")
        m.box(N, "collier_rivet_coeur_" + s, (min(sx * 7.3, sx * 7.6), ry[2], -19.4), (max(sx * 7.3, sx * 7.6), ry[3], -18.8), "iron")
    nk.__exit__()
    # ------------------------------------------------------------------ grosse tête de félin, modelée : front, arcades, museau en deux paliers
    m.bone("head", (0, 19.0, -22.0), N)
    H = "head"
    # (passe 4e) tête portée plus bas que la ligne du dos (posture de prédateur) : 1,5 px plus bas qu'en 4d
    # (passe 4f) et portée en avant : 0,9 px plus bas et 1,2 px plus en avant qu'en 4e
    # (1.52) tête plus grosse et plus large (agrandie de SHS, et de WX en plus en largeur) ; les pivots des os de la tête
    # (yeux, oreilles, mâchoire) suivent (hp)
    low = m.offset(HLOW, pivots=False)
    low.__enter__()
    HP = np.array([0, 19.0, -22.0])
    SH = SHS * TETE_K
    big = m.scaled(SH, HP)
    big.__enter__()
    HS = np.array([SH * WX, SH, SH])
    m.sc = HS  # plus large que longue : agrandissement par axe (les cubes de la tête tournent autour de x)

    def hp(p):
        return tuple(HP + HS * (np.asarray(p, float) - HP) + np.array(HLOW))
    # crâne arrondi par coins coupés : trois étages de plus en plus étroits, front en deux paliers
    # (passe 4e) crâne rond : bas octogonal vu de dessus (arêtes verticales coupées), calotte brune aux arêtes du haut
    # coupées par-dessus ; joues et museau blancs, front et tour des yeux bruns
    m.rbox(H, "crane", (-6.4, CRY, -29.0), (6.4, 22.4, -22.0), {"up": "fur_cap", "all": "fur_white"}, c=2.4, axis="y")
    m.rbox(H, "crane_bas", (-6.4, 15.0, -29.0), (6.4, CRY, CRZ), "fur_white", c=2.4, axis="y")
    if CALOTTE:
        # (1.54, A2l) revue V2m : une seule calotte brune plate, du front à la nuque, à la place du crâne haut, du dôme du
        # front et du haut du front arrondis (en jeu, un tas de bûches au-dessus des yeux) ; le front s'arrête dessous
        m.rbox(H, "crane_haut", (-5.8, 22.4, -30.6), (5.8, CALOTTE, -22.4), "fur_cap", c=0.6, corners="top")
        m.box(H, "front", (-5.4, 19.6, -30.6), (5.4, 22.4, -29.0), "fur_cap")
    else:
        m.rbox(H, "crane_haut", (-5.8, 22.4, -28.6), (5.8, 25.0, -22.4), "fur_cap", c=2.2, corners="top")
        m.rbox(H, "front", (-5.4, 19.6, -30.6), (5.4, 24.0, -29.0), "fur_cap", c=1.6, corners="top")
        # front bombé : dôme arrondi d'avant en arrière au-dessus des yeux
        m.rbox(H, "front_dome", (-4.4, 24.4, -30.2), (4.4, 25.8, -23.4), "fur_cap", c=1.0, axis="x", corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        # arcade au-dessus de l'oeil, joue ronde et touffe de bajoue claire
        # (1.52) arcade marquée : bourrelet brun qui avance au-dessus de l'oeil lumineux
        # (1.54, A2l) arcade plus plate, dans le prolongement de la calotte : elle avance de 0,8 px devant le front (1,4 en
        # A2i, où elle se lisait comme une bûche de plus), juste assez pour couvrir l'oeil
        az0, ay1, ac = (-31.4, 23.2, 0.5) if CALOTTE else (-32.0, 23.6, 0.7)
        m.rbox(H, "arcade_" + s, (min(sx * 0.8, sx * 6.4), 21.8, az0), (max(sx * 0.8, sx * 6.4), ay1, -29.8), "fur_cap", c=ac,
               axis="x", corners="top")
        # (passe 4f) joue ronde en deux étages : arêtes verticales coupées (octogone vu de dessus), puis un dessus plus
        # étroit à l'arête extérieure coupée
        m.rbox(H, "joue_" + s, (min(sx * 6.2, sx * 8.6), 14.4, -29.8), (max(sx * 6.2, sx * 8.6), 18.6, -23.2), "fur_white", c=1.2,
               axis="y", gain=1.15)
        m.rbox(H, "joue_haut_" + s, (min(sx * 6.2, sx * 8.2), 18.6, -29.4), (max(sx * 6.2, sx * 8.2), 19.8, -23.6), "fur_white", c=0.9,
               corners=[(sx, 1)], gain=1.15)
        m.box(H, "joue_haut_" + s, (min(sx * 6.4, sx * 7.0), 19.4, -28.6), (max(sx * 6.4, sx * 7.0), 21.2, -24.2),
              "fur_white" if MASQUE_FRONT else "fur_cap")
        m.box(H, "joue_touffe_bas_" + s, (min(sx * 6.0, sx * 7.2), 14.0, -28.4), (max(sx * 6.0, sx * 7.2), 14.6, -24.8), "fur_light_shade")
    # museau : un palier large, puis un palier étroit qui avance, nez sombre au bout
    # (passe 4f) museau arrondi en étages : chaque palier a ses arêtes verticales coupées, et un chapeau plus étroit aux
    # arêtes du haut coupées ; babines qui retombent sur les côtés ; truffe sombre au bout
    # (1.54) museau et babines prolongés sous le crâne jusqu'à la joue : de profil, plus de fente entre le museau et la joue
    # (on voyait le fond au-dessus de la mâchoire)
    MZ = -29.4 if MACHOIRES else -30.6
    m.rbox(H, "museau", (-4.8, 15.2, -33.2), (4.8, 19.4, MZ), "fur_white", c=1.7, axis="y", gain=1.18)
    m.rbox(H, "museau_haut", (-4.0, 19.4, -33.0), (4.0, 20.6, -30.6), "fur_white", c=1.0, corners="top", gain=1.18)
    m.rbox(H, "museau_avant", (-3.4, 15.4, -35.4), (3.4, 18.6, -33.2), "fur_white", c=1.4, axis="y", gain=1.18)
    m.rbox(H, "museau_avant_haut", (-2.7, 18.6, -35.1), (2.7, 19.6, -33.2), "fur_white", c=0.8, corners="top", gain=1.18)
    cap = "fur_white" if MASQUE_FRONT else "fur_cap"  # (1.54, A2i) brun réduit au front
    m.box(H, "chanfrein", (-2.4, 20.6, -33.4), (2.4, 21.2, -30.6), cap)
    m.box(H, "chanfrein_avant", (-1.6, 19.6, -35.0), (1.6, 20.0, -33.2), cap)
    m.rbox(H, "truffe", (-1.8, 17.8, -36.1), (1.8, 19.8, -35.3), "nose", c=0.6, corners="top")
    m.box(H, "truffe_haut", (-1.0, 19.6, -35.6), (1.0, 20.1, -34.8), "nose")
    for s, sx in (("l", -1), ("r", 1)):
        # babine qui retombe sur le côté : bord extérieur du bas arrondi ; la canine sort dessous
        m.rbox(H, "babine_" + s, (min(sx * 0.6, sx * 4.7), 13.9, -35.2), (max(sx * 0.6, sx * 4.7), 15.8, MZ), "fur_light_shade",
               c=0.8, corners=[(sx, -1)])
    m.box(H, "levre", (-0.5, 15.6, -35.6), (0.5, 18.2, -35.4), "fur_light_shade")
    m.box(H, "palais", (-2.2, 14.0, -34.8), (2.2, 14.4, -29.6), "mouth")
    m.box(H, "dents", (-1.6, 13.4, -35.0), (1.6, 14.4, -34.2), "fang")
    m.box(H, "nuque", (-6.0, CRY, -24.0), (6.0, 24.2, -22.0), {"bottom": "fur_white", "all": "fur" if MASQUE_FRONT else "fur_cap"})
    # bandeau de cuir sur le front, entre les arcades et les oreilles, rivets dorés
    if CALOTTE:
        # (1.54, A2l) bandeau plat d'un pixel de large posé sur la calotte (cuir arrondi de 2,4 px de haut en A2i), en T
        # avec la lanière du front ; rivets posés dessus
        ct = CALOTTE + 0.4
        m.box(H, "casque_bord", (-5.9, 22.4, -28.0), (5.9, ct, -27.0), "helmet")
        m.box(H, "masque_front", (-1.0, 21.2, -31.0), (1.0, ct, -30.6), "helmet")
        m.box(H, "masque_dessus", (-1.0, CALOTTE, -30.6), (1.0, ct, -28.0), "helmet")
        m.box(H, "casque_rivet", (-0.7, ct, -27.9), (0.7, ct + 0.4, -27.1), "gold")
        bz = (-28.0, -27.0)
    else:
        m.rbox(H, "casque_bord", (-5.6, 23.8, -28.2), (5.6, 26.2, -26.6), "helmet", c=1.4, corners="top")
        m.box(H, "masque_front", (-1.0, 21.2, -31.0), (1.0, 25.6, -30.6), "helmet")
        m.box(H, "masque_dessus", (-1.0, 25.4, -30.4), (1.0, 25.95, -28.2), "helmet")
        m.box(H, "casque_rivet", (-0.7, 26.2, -27.8), (0.7, 26.6, -27.0), "gold")
        bz = (-28.2, -26.6)
    if not MASQUE_FRONT:
        m.box(H, "masque_chanfrein", (-0.9, 21.2, -34.8), (0.9, 21.5, -30.6), "helmet")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "casque_joue_" + s, (min(sx * 6.4, sx * 7.0), 21.6, bz[0]), (max(sx * 6.4, sx * 7.0), 24.6, bz[1]), "helmet")
        m.box(H, "casque_rivet_" + s, (min(sx * 7.0, sx * 7.3), 22.4, bz[0] + 0.1), (max(sx * 7.0, sx * 7.3), 23.6, bz[1] - 0.1), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.bone("glow_eye_" + s, hp((sx * 4.4, 20.9, -30.6)), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 2.6, sx * 5.8), 20.0, -31.0), (max(sx * 2.6, sx * 5.8), 21.8, -30.4), "glow_eye")
    # (1.52) sabres longs comme sur la photo : deux larges lames ivoire qui sortent de la babine, à l'extérieur de la mâchoire
    # inférieure, et descendent loin sous le menton en se courbant un peu vers l'arrière ; lame plate (plus profonde
    # d'avant en arrière que d'un côté à l'autre), qui s'affine vers la pointe claire. (1.54, A2m) plus courts : la
    # pointe finit 1,5 px sous le menton (SABRE_L, SABRE_COURBE, SABRE_Z)
    for s, sx in (("l", -1), ("r", 1)):
        if SABRE_L:  # (1.54, A2i) longueur et largeur données une fois la tête agrandie
            sabre(m, H, "sabre_" + s, (sx * 3.35, 15.6, SABRE_Z), SABRE_L / SH, larg=(SABRE_W / (SH * WX), SABRE_W / SH), scv=SABRE_COURBE)
        else:
            sabre(m, H, "sabre_" + s, (sx * 3.15, 15.6, -34.4), SAB)
    for s, sx in (("l", -1), ("r", 1)):
        e = "ear_" + s
        m.bone(e, hp((sx * 4.4, 24.2, -25.0)), H)
        # oreilles rondes : base large, sommet plus étroit
        # oreille ronde posée sur le côté du crâne : coins du haut largement coupés, creux clair devant
        ex = sx * 5.6
        # (1.54, A2l) oreilles du brun de la calotte (fur_dark, presque noir, en A2i)
        m.rbox(e, "oreille_" + s, (ex - 1.9, 22.8, -25.8), (ex + 1.9, 27.0, -24.2), "fur_cap" if CALOTTE else "fur_dark", c=1.3,
               corners="top")
        m.rbox(e, "oreille_creux_" + s, (ex - 1.1, 23.6, -26.0), (ex + 1.1, 26.2, -25.8), "fur_light", c=0.6, corners="top")
    # mâchoire entrouverte (ouverte de 15° au repos, dans les cubes : l'os n'a pas de rotation de repos), étroite
    # à l'avant pour passer entre les canines
    jo = (0, 14.4, -24.4)
    if MACHOIRES:
        # 1.54 (mâchoires) : pivot à la charnière, en haut à l'arrière de la mâchoire (1,2 px derrière en 1.53 : l'arrière
        # se décollait en s'ouvrant) ; bajoue claire de chaque côté sur la charnière, sous la joue (le coin arrière du bas
        # de la mâchoire recule en s'ouvrant et reste dessous jusqu'à 25°)
        m.bone("jaw", m.pivot_cubes((0, 13.8, -25.6), rot=(-JA, 0, 0), origin=jo), H)
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "bajoue_" + s, (min(sx * 2.7, sx * 3.75), 12.6, -28.0), (max(sx * 2.7, sx * 3.75), 15.2, -25.0 + BAJOUE_AR),
                  "fur_light")
    else:
        m.bone("jaw", hp(jo), H)
    m.box("jaw", "machoire", (-2.2, 11.8, -33.0), (2.2, 13.8, -29.0), "fur_light", rot=(-JA, 0, 0), origin=jo)
    m.rbox("jaw", "machoire_arriere", (-3.6, 12.4, -29.0), (3.6, 13.8, -25.6), "fur_light", c=MAR, axis="y", corners="back",
           rot=(-JA, 0, 0), origin=jo)
    # (1.54, A2m) avant du menton à MENTON_Z (-34,8 avant) : voir SABRE_Z
    m.box("jaw", "menton", (-1.8, 11.2, MENTON_Z), (1.8, 13.8, -33.0), "fur_light_shade", rot=(-JA, 0, 0), origin=jo)
    # (1.54, A2i) gueule avancée jusqu'aux dents du bas : la tête agrandie et relevée laissait voir le fond entre les deux
    m.box("jaw", "gueule", (-2.0, 13.8, -33.4 if TETE_K != 1 else -32.8), (2.0, 14.3, -25.8), "mouth", rot=(-JA, 0, 0), origin=jo)
    m.box("jaw", "langue", (-1.2, 14.3, -31.6), (1.2, 14.6, -26.6), "mouth", rot=(-JA - 4, 0, 0), origin=jo, gain=1.25)
    for s, sx in (("l", -1), ("r", 1)):
        # bords de la mâchoire : la gueule rouge reste dedans, vue de face et de trois quarts avant
        m.box("jaw", "levre_bas_" + s, (min(sx * 1.9, sx * 2.25), 13.8, -32.8), (max(sx * 1.9, sx * 2.25), 14.7, -27.4), "fur_light_shade",
              rot=(-JA, 0, 0), origin=jo)
    m.box("jaw", "dents_bas", (-1.2, 13.8, -34.4), (1.2, 14.4, -33.4), "fang", rot=(-JA, 0, 0), origin=jo)
    big.__exit__()
    low.__exit__()
    leve.__exit__()
    # ------------------------------------------------------------------ queue en trois segments, tombante
    rzt = m.offset((0, 0, -CZ))
    rzt.__enter__()
    m.bone("tail", (0, 22.4, 18.6), B)
    tl = m.offset((0, 0, 1.5), pivots=False)
    tl.__enter__()
    m.rbox("tail", "queue1", (-2.3, 20.2, 18.4), (2.3, 24.4, 24.8), "fur", c=1.3, corners="top", rot=(4, 0, 0), origin=(0, 22.4, 18.6))
    m.bone("tail_2", (0, 21.4, 24.6), "tail")
    m.rbox("tail_2", "queue2", (-1.9, 19.2, 24.4), (1.9, 23.0, 30.8), "fur", c=1.1, corners="top", rot=(14, 0, 0), origin=(0, 21.4, 24.6))
    m.bone("tail_3", (0, 19.6, 30.4), "tail_2")
    m.rbox("tail_3", "queue3", (-1.6, 17.5, 30.2), (1.6, 20.7, 35.6), "fur", c=0.9, corners="top", rot=(26, 0, 0), origin=(0, 19.6, 30.4))
    m.box("tail_3", "queue_bout", (-1.3, 16.7, 35.2), (1.3, 19.5, 38.0 + QUEUE_BOUT_AR), "fur_dark", rot=(26, 0, 0), origin=(0, 19.6, 30.4))
    tl.__exit__()
    rzt.__exit__()
    lift.__exit__()
    # ------------------------------------------------------------------ pattes (1.51), dans root : pieds à plat au sol
    # refaites d'après la photo : pattes avant épaisses et claires, avant-bras large qui s'évase vers une grosse patte ronde,
    # cuisse massive et jarret marqué à l'arrière, quatre doigts bien séparés (pas de griffe visible sur la photo).
    # Pivots au centre des articulations : leg_f* à l'épaule, leg_f*_low au coude ; leg_b* à la hanche, leg_b*_low au
    # jarret (l'équipe des allures plie les pattes à ces pivots).
    for s, sx in (("l", -1), ("r", 1)):
        patte_avant(m, s, sx)
        with m.offset((0, 0, -CZ)):
            patte_arriere(m, s, sx)
    return m


def horn_end(p, d, length, segs, curve):
    """Bout d'une corne de montlib.Model.horn (même pas à pas), pour y poser la pointe."""
    p, d, curve = np.asarray(p, float), np.asarray(d, float), np.asarray(curve, float)
    d = d / np.linalg.norm(d)
    for i in range(segs):
        dd = d + curve * (i + 0.5) / segs
        p = p + dd / np.linalg.norm(dd) * length / segs
    return p


def sabre(m, bone, name, base, length, segs=4, larg=None, scv=None):
    """(1.52) Sabre : lame plate en segments le long d'une courbe qui descend puis recule un peu ; profondeur (z) de
    2,5 à 0,9 px, épaisseur (x) de 1,3 à 0,7 px ; arête avant arrondie, pointe claire (un simple cube).
    (1.54, A2i) larg : largeurs à la racine, de face (x) et de profil (z), qui s'affinent jusqu'à 40 % à la pointe.
    (1.54, A2l) avec SABRE_POINTE : largeur pleine sur tous les tronçons sauf le dernier (SABRE_POINTE de la largeur), le
    bord avant à sa place de la 1.54.14 (SABRE_W_AV) : la lame s'élargit vers l'arrière."""
    p = np.asarray(base, float)
    step = length / segs
    scv = SCV if scv is None else scv
    for i in range(segs):
        t = (i + 0.5) / segs
        d = np.array([0.0, -1.0, scv[0] + scv[1] * t])
        d /= np.linalg.norm(d)
        c = p + d * step / 2
        hz, hx = 1.25 - 0.8 * t, 0.65 - 0.3 * t
        if larg:
            k_av = (1.0 - 0.6 * (t - 0.5 / segs) / (1 - 0.5 / segs)) / 2
            if SABRE_POINTE:  # (1.54, A2l) lame pleine, seul le dernier tronçon s'affine ; bord avant de la 1.54.14
                k = (SABRE_POINTE if i == segs - 1 else 1.0) / 2
                hz_av = larg[1] * SABRE_W_AV / SABRE_W * k_av if SABRE_W_AV else larg[1] * k
                c = c + (0.0, 0.0, larg[1] * k - hz_av)
            else:
                k = k_av
            hx, hz = larg[0] * k, larg[1] * k
        h = np.array([hx, step * 0.62, hz])
        kw = dict(rot=montlib.dir_to_rot(d), origin=tuple(c), gain=SABRE_GAIN[0] + SABRE_GAIN[1] * t)
        if i < segs - 1:
            m.rbox(bone, "%s_%d" % (name, i), c - h, c + h, "sabre", c=hx * 0.9, axis="y", corners="front", **kw)
        else:
            m.box(bone, "%s_%d" % (name, i), c - h, c + h, "sabre_tip", **kw)
        p = p + d * step


def tambour(m, bone, name, c, a, hx, mat):
    """(1.51, 2e passe) Articulation sans fente : tambour à section octogonale régulière (axe x) centré sur le pivot de l'os
    du bas. Tourné de 45° il garde la même forme ; sa moitié haute est dans le haut de patte, qui descend sous le pivot."""
    x, y, z = c
    m.rbox(bone, name, (x - hx, y - a, z - a), (x + hx, y + a, z + a), mat, c=a * (2 - math.sqrt(2)), axis="x")


def patte_avant(m, s, sx):
    """Patte avant d'après la photo : bras massif sous l'épaule, coude en arrière, avant-bras large et clair, penché vers
    l'avant, qui s'évase au poignet (tache brune devant) vers une grosse patte ronde aux quatre doigts bien séparés.
    Le bras s'arrondit en bas jusqu'à la largeur du tambour du coude, l'avant-bras naît dans le tambour : pas d'encoche
    au coude plié."""
    x = sx * 4.6
    fl, lo = "leg_f" + s, "leg_f" + s + "_low"
    sh, el = (x, 20.0, -16.0), (x, 10.0, -14.2)
    m.bone(fl, sh, "root")
    # bras : grosse masse du poitrail au coude, bas arrondi ; le haut est dans le poitrail
    m.rbox(fl, "epaule_" + s, (x - 3.6, 7.4, -18.9), (x + 3.6, 15.4, -9.5), {"south": "fur", "all": "fur_light"}, c=1.0, axis="x",
           corners="bottom")
    m.bone(lo, el, fl)
    tambour(m, lo, "coude_" + s, el, 4.0, 3.0, "fur_light")
    # avant-bras large, penché vers l'avant (la patte est devant le coude)
    m.rbox(lo, "avant_bras_" + s, (x - 3.3, 3.4, -17.9), (x + 3.3, 10.6, -10.5), "fur_light", c=1.8, axis="y",
           rot=(7, 0, 0), origin=el)
    # poignet qui s'évase vers la patte, tache brune devant (photo)
    m.rbox(lo, "poignet_" + s, (x - 3.7, 2.0, -21.0), (x + 3.7, 5.4, -12.6), {"north": "fur_wrist", "all": "fur_light"}, c=2.0,
           axis="y")
    paw(m, lo, "patte_av_" + s, x, -22.2, 4.2, 9.4)


def patte_arriere(m, s, sx):
    """Patte arrière d'après la photo : cuisse massive et ronde, jambe presque droite jusqu'au jarret bien marqué (talon
    qui dépasse derrière), métatarse droit et large, grosse patte ronde aux quatre doigts séparés."""
    x = sx * 4.4
    bl, lo = "leg_b" + s, "leg_b" + s + "_low"
    hip, hock = (x, 19.0, 17.6), (x, 6.6, 20.0)
    m.bone(bl, hip, "root")
    m.rbox(bl, "cuisse_" + s, (x - 2.7, 11.0, 12.4), (x + 2.7, 20.0, 22.6), {"south": "fur", "all": "fur_back"}, c=3.0, axis="x",
           corners="bottom")
    # jambe : de la cuisse au jarret, bas arrondi à la largeur du tambour du jarret
    m.rbox(bl, "jambe_" + s, (x - 2.9, 4.6, 17.0), (x + 2.9, 12.0, 22.8), {"south": "fur", "all": "fur_light"}, c=1.6, axis="x", corners="bottom")
    m.bone(lo, hock, bl)
    # jarret marqué : le tambour, plus gros que la jambe, dépasse derrière (talon)
    tambour(m, lo, "jarret_rond_" + s, hock, 3.3, 2.6, "fur_light")
    # métatarse droit et large
    m.rbox(lo, "jarret_" + s, (x - 3.1, 2.0, 16.9), (x + 3.1, 7.2, 22.7), "fur_light", c=1.4, axis="y")
    paw(m, lo, "patte_ar_" + s, x, 15.0, 3.9, 8.4)


def paw(m, bone, name, x, z, hx, dz):
    """Grosse patte de félin : semelle ronde (octogone vu de dessus) et quatre doigts devant, bien séparés (rainures), les
    doigts extérieurs un peu en retrait. z : avant de la semelle ; hx : demi-largeur ; dz : longueur de la semelle."""
    m.rbox(bone, name, (x - hx, 0, z), (x + hx, 3.0, z + dz), "paw", c=2.2, axis="y")
    w, g = (2 * hx - 0.6 - 3 * 0.55) / 4, 0.55
    for i in range(4):
        tx = x - hx + 0.3 + w / 2 + i * (w + g)
        o = i in (0, 3)
        m.box(bone, "%s_doigt%d" % (name, i), (tx - w / 2, 0, z - 1.7 + (0.6 if o else 0)), (tx + w / 2, 2.0 if o else 2.3, z + 1.2), "paw")


# pièces portées serrées sur la peau : elles plient avec la jointure comme la fourrure (rendu.flesh_names)
SKIN = ("collier", "casque_bord", "nuque", "sangle_")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=40, el=8, fov=50, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.3, 1.9],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 4.0, "course": 10.0, "acceleration": 3.4, "virage": 7.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.0, "hauteur": 2.2},
    "sons": {"pas": "minecraft:entity.wolf.step", "cri": "minecraft:entity.ocelot.ambient",
             "souffle": "minecraft:entity.cat.purr", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
