"""#8 triceratops_mecanique : tricératops mécanique de trait, deux places (équipe A2, 1.50.0).

D'après la case 08 de la planche : grande bête massive (plus grande qu'un cheval) ; tête gris-brun au petit bec sombre, bride de
cuir doré à boucles de laiton, oeil orange lumineux dans une orbite sombre ; trois cornes ivoire (une courte sur le
nez, deux longues au-dessus des yeux) ; grande collerette gris-brun, plus large que haute (1.52), renversée en arrière,
bordée de pointes ivoire, portant un engrenage doré (gear_z_1) ; deux chaudières lumineuses de chaque flanc (une sur la plaque d'épaule, une dans un caisson à cadre de
laiton) ; pile de bagages à l'arrière (rouleaux de cuir rouge, sac, caisse claire) et rabat de cuir sur la croupe ;
grosses pattes brunes en piliers, ongles ivoire ; queue courte. Il tire le fourgon blindé : hitch_0 au poitrail.
Deux places (seat_0, seat_1) espacées pour que les jambes du second cavalier n'entrent pas dans le premier.
"""
import math

import numpy as np

import montlib
from roues import roue

ID = "triceratops_mecanique"

# (1.51) peau, collerette et pattes peintes à la main (peintre « peint » de montlib) : palettes de 5 tons d'après la
# photo, du plus clair au plus sombre ; traits d'écailles, liseré clair en haut, plus sombre vers le bas et l'arrière
# (1.52) peau gris chaud, un peu brun comme sur la photo (même luminance que le gris bleuté de la 1.51)
P_PEAU = ["a39b8f", "868075", "6c665d", "534e47", "3b3733"]
P_COLLERETTE = ["ae9a7c", "947e62", "78644a", "5e4e3a", "463a2c"]
P_PATTE = ["aa8460", "8c6c4c", "6e523a", "543e2c", "3c2c1e"]
P_BEC = ["d6ccb6", "bcb098", "a29680", "868070", "6a6458"]


def _peint(pal, tone, tache=0.5, cellule=7, **kw):
    d = dict(pal=pal, tone=tone, tache=tache, cellule=cellule, grain=0.4, traits=1 / 28.0, grad=0.8, arriere=0.5)
    d.update(kw)
    return ("peint", d)


MATS = {
    "skin_hide": _peint(P_PEAU, 1.6),
    "skin_hide_dark": _peint(P_PEAU, 2.4),
    "skin_back": ("shell", dict(base="625d56", spots=[("56514b", 0.16, 2, 3)], joints=(3, 3), joint_k=0.7, relief=True)),
    "skin_head": _peint(P_PEAU, 1.3),
    "skin_beak": _peint(P_BEC, 1.2, tache=0.3, traits=0),
    "skin_beak_dark": _peint(P_BEC, 2.4, tache=0.3, traits=0),
    "skin_frill": _peint(P_COLLERETTE, 1.6, tache=0.6),
    "skin_frill_rim": _peint(P_COLLERETTE, 1.2),
    "skin_frill_dark": _peint(P_COLLERETTE, 2.5),
    "skin_leg": _peint(P_PATTE, 1.3, traits=1 / 20.0, arriere=0.6),
    "skin_leg_dark": _peint(P_PATTE, 2.6, traits=1 / 20.0),
    "nail": ("plain", dict(base="e8dcbc", spots=[("d8caa6", 0.12, 2, 3)])),
    "brass": ("gold", dict(base="a87a2c", light="d2a850", reflet="f4dc98")),
    "gold": ("gold", dict(base="c08a2e", light="e6b454", reflet="fae6a8")),
    "bronze": ("gold", dict(base="84552a", light="ac7840", reflet="d8a868")),
    # (1.53) or de la roue de la collerette : aplat orangé comme la photo (l'ombrage par lignes du peintre « gold » tournait
    # avec chaque segment et rayait l'octogone de bandes claires et sombres)
    "gold_roue": ("plain", dict(base="eaa844", spots=[("d49838", 0.10, 2, 3)], flat=True)),
    # (passe 4e) cornes en aplat (pas d'ombrage par face ni de bord sombre : pas d'anneaux entre les segments), ivoire
    # éclairci vers la pointe par le gain des segments
    "horn": ("plain", dict(base="d8c8a2", spots=[("cdbd96", 0.10, 2, 3)], flat=True, flat_up=0.62, flat_down=1.15)),
    "horn_tip": ("plain", dict(base="efe6cc", spots=[("e4d9bc", 0.08, 2, 3)], flat=True, flat_up=0.62, flat_down=1.15)),
    "spike": ("plain", dict(base="d6c6a0", spots=[("c2b08a", 0.16, 2, 3)])),
    "socket": ("plain", dict(base="2e2622", noise=3)),
    # 1.54 (mâchoires) : intérieur de la bouche (« flesh » : de la chair pour --verif, palais et gueule plient à la charnière)
    "flesh_mouth": ("plain", dict(base="4a1c18", noise=2)),
    "flesh_tongue": ("plain", dict(base="8a3c34", noise=3)),
    "bridle": ("leather", dict(base="9a7434", stitch=False)),
    "saddle": ("leather", dict(base="6e3e22", stitch_col="b88450")),
    "pack": ("leather", dict(base="7a3e24", stitch_col="c08a58")),
    "crate": ("wood", dict(base="94703e")),
    "flap": ("leather", dict(base="5a4a3a", stitch_col="8a7660")),
    # acier plus sombre et patiné que la base commune (les plaques de la référence sont gris foncé, un peu rouillées)
    "steel": ("metal", dict(base="6c645a", net=True)),
    "steel_dark": ("metal", dict(base="4a443e", rivets=False, net=True)),
}

XB = 9.5  # demi-largeur du tronc
# (1.52) proportions de la photo : corps plus court (tout l'arrière avance de DZ px) ; face (crâne, museau, bec, cornes,
# mâchoire) agrandie de SH autour du bas de la nuque, collerette agrandie de SR autour de sa base
DZ, SH, SR = 3.0, 1.15, 1.1
# taille de la queue (autour de son pivot) et décalage de ses cubes vers l'arrière ((1.54, A2i) 0,75 et 3,7 avant : la queue
# plus courte se rapproche de la croupe, ses cubes reculent de 0,6 px pour ne pas y entrer queue tournée de 30°)
TS, TO = 0.55, 4.3
SN, FT = 2.0, 4.0  # museau et bec allongés de SN px ((1.53, A2c) 2 au lieu de 1) ; collerette renversée de FT degrés
# (1.54, A2i) revue V2i : collerette face à l'avant (FT 4° au lieu de 16°), son dos épaissi de FDOS px pour garder du volume
# de profil ; corps plus haut : ventre descendu de VENTRE px, dos monté de DOS px (plaques du dos, caissons, évents et
# selle avec ses places montent d'autant ; hitch_0, cou, tête et pattes ne bougent pas) ; queue plus courte (TS).
# La revue demande aussi le ventre 2 px plus bas : les genoux, pattes à ±35° et genoux pliés, y entrent de 1 à 2,3 px
# (VENTRE reste à 0) ; poitrail et garrot ne montent pas (DOS_AV) : la collerette, plus droite et plus épaisse, y entre
# tête basse ou tournée
FDOS = 2.0
VENTRE, DOS = 0.0, 2.0
DOS_AV = 0.0  # le poitrail et le garrot, sous la collerette, montent de DOS_AV seulement
GY = 1.0  # roue dentée de la collerette remontée de GY px (collerette moins renversée : la nuque est dessous)
HY = 4.0  # hauteur des cubes de la tête au-dessus de son pivot
FX = 1.35  # (1.52) la collerette s'élargit de FX en plus (x seulement ; la roue dentée reste ronde)
RB = 25.8  # (1.52) bas du rabat de cuir sur la croupe ((1.54, A2i) 24,4 avant : la queue plus courte, relevée, passe dessous)
# longueur et direction des cornes du front ((1.53) plus droites et moins écartées comme la photo : 11,5 et
# (0,22, 0,78, -0,58) en 1.52)
HL, HD = 10.8, (0.16, 0.86, -0.46)
# (1.53) corne du nez : longueur, direction, rayon à la base, base (sur le haut du bec, au bout du museau, comme la photo ;
# en 1.52 elle partait du haut du museau, à hauteur du front, et se cachait derrière la corne lointaine en 3/4) ; oeil
# lumineux : demi-hauteur et demi-longueur (petit point comme la photo ; 0,85 et 1,1 en 1.52) ; roue dentée de la
# collerette : rayon, largeur de la jante, taille des dents
NHL, NHD, NHR, NHB = 6.6, (0, 0.66, -0.75), 2.6, (0, 16.8, -35.4)
EYH, EYL = 0.6, 0.7
GRR, GRW, GDT = 4.6, 2.3, (1.6, 1.3)
# (1.53, A2c) tête de la photo, en coin : le bout du museau descend de WG px (dessus en pente du front au bec, museau
# aussi haut que le crâne avant) ; l'oeil, son orbite et l'arcade descendent de EYD et avancent de EZF, le haut des joues
# descend avec eux ; arêtes verticales du crâne coupées de CC (2,6 avant : crâne plus carré) ; bec large de 2 x BW (5 avant)
WG, EYD, EZF, CC, BW = 4.0, 2.0, 2.4, 1.0, 3.2
# 1.54 (mâchoires) : pivot de jaw à la charnière, bajoues sur la charnière, intérieur de bouche (False : comme en 1.53)
MACHOIRES = True


def horn_end(p, d, length, segs, curve):
    """Bout d'une corne de montlib.Model.horn (même pas à pas), pour y poser la pointe."""
    p, d, curve = np.asarray(p, float), np.asarray(d, float), np.asarray(curve, float)
    d = d / np.linalg.norm(d)
    for i in range(segs):
        dd = d + curve * (i + 0.5) / segs
        p = p + dd / np.linalg.norm(dd) * length / segs
    return p


def rot_x(p, deg, o=(0, 0, 0)):
    """Tourne le point (ou la direction, o = 0) p de deg degrés autour de l'axe X passant par o, comme une rotation de
    cube Blockbench (+ : le haut part vers l'arrière, +Z)."""
    a = math.radians(deg)
    y, z = p[1] - o[1], p[2] - o[2]
    return (p[0], o[1] + y * math.cos(a) - z * math.sin(a), o[2] + y * math.sin(a) + z * math.cos(a))


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : corps S 2,14, tête S 2,31, selle L 1,43, métal L 1,35
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : tête S 1,30 ; selle L 1,198, pas au-delà du seuil de 20 % ; corps instable ;
# gains précédents multipliés par : tête S × 1,151
GAINS_JEU = {"corps": (1.0, 1.57), "tete": (1.0, 1.905), "selle": (1.215, 1.0), "metal": (1.175, 1.0)}

def build():
    m = montlib.Model(ID, MATS, tex_size=512, tone=0.76)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 18, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ tronc massif
    # arêtes du dos, du poitrail et de la croupe coupées à 45° : le tronc se lit rond
    # tronc en ellipse : dos et ventre coupés ; poitrail et croupe plus étroits, en dôme
    bk = dict(mat_top="skin_back")
    # (passe 4e) tronc plus compact : ventre descendu (1,2 px au poitrail et à la croupe, 0,4 px au milieu, où passent
    # les genoux) ; (passe 4f) croupe de nouveau rallongée de 1,5 px (0,5 px plus courte qu'en 4d), pour revenir vers le
    # rapport hauteur / longueur de la case (les places ne bougent pas)
    # (1.51) ventre remonté de 1,4 px : corps moins profond, pattes plus longues à voir (proportions de la photo)
    V, D = VENTRE, DOS
    m.rbox(B, "poitrail", (-8, 11.2 - V, -17), (8, 23 + DOS_AV, -12), "skin_hide", c=2.0, cb=1.6, corners="all", **bk)
    m.rbox(B, "tronc", (-XB, 12.0 - V, -12), (XB, 26 + D, 15.5 - DZ), "skin_hide", c=2.0, cb=2.2, corners="all", **bk)
    rear = m.offset((0, 0, -DZ))
    rear.__enter__()
    m.rbox(B, "croupe", (-9, 11.8 - V, 15.5), (9, 24 + D, 20.5), "skin_hide", c=2.2, cb=1.6, corners="all", **bk)
    m.rbox(B, "croupe_bout", (-7.6, 12.6 - V, 20.5), (7.6, 22.6 + D, 23.5), "skin_hide", c=2.2, cb=1.6, corners="all", **bk)
    m.rbox(B, "croupe_dome", (-5.4, 13.4 - V, 23.5), (5.4, 21.0 + D, 24.5), "skin_hide", c=1.8, cb=1.4, corners="all")
    rear.__exit__()
    m.box(B, "ventre", (-2.2, 11.4 - V, -10), (2.2, 12.0 - V, 13.5 - DZ), "skin_hide_dark")
    m.rbox(B, "garrot", (-5.8, 23 + DOS_AV, -16.4), (5.8, 24.4 + DOS_AV, -12), "skin_hide_dark", c=1.0, corners="top")
    m.bone("hitch_0", (0, 15, -17.4), B)
    # ------------------------------------------------------------------ plaques d'épaule et chaudières avant
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * XB, sx * 10.3
        lo, hi = min(xi, xo), max(xi, xo)
        # épaulière courbée : plaque de flanc, plaque d'arrondi à 30° et plaque couchée à 60° sur le biseau du dos
        m.box(B, "epauliere_" + s, (lo, 12, -12.4), (hi, 21.6 + D, -2.6), "steel")
        c1 = np.array([sx * 9.62, 22.55 + D, -7.5])
        m.cbox(B, "epauliere_arc_" + s, c1, (0.8, 2.2, 9.8), "steel", rot=(0, 0, sx * 30), origin=c1)
        c2 = np.array([sx * 8.62, 24.3 + D, -7.5])
        m.cbox(B, "epauliere_haut_" + s, c2, (0.8, 2.2, 9.4), "steel", rot=(0, 0, sx * 60), origin=c2)
        m.box(B, "epauliere_bord_b_" + s, (min(xi, sx * 10.7), 11.4, -12.8), (max(xi, sx * 10.7), 12.2, -2.2), "bronze")
        for i, z in enumerate((-11.6, -3.4)):
            m.box(B, "epauliere_rivet_%s%d" % (s, i), (min(xo, sx * 10.6), 20.2 + D, z - 0.4), (max(xo, sx * 10.6), 21.0 + D, z + 0.4),
                  "rivet")
        n = "1" if s == "l" else "3"
        m.bone("glow_" + n, (sx * 10.4, 17, -7), B)
        m.boiler(B, "glow_" + n, "chaudiere_av_" + s, sx * 10.3, sx, 13.6, 20.8, -10.6, -4.2)
    # ------------------------------------------------------------------ caissons arrière à cadre de laiton + chaudières
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * XB, sx * 10.8
        lo, hi = min(xi, xo), max(xi, xo)
        mid = m.offset((0, 0, -DZ / 2))
        mid.__enter__()
        # le haut du caisson arrive au début du biseau du dos (y 24) : rien ne dépasse au-dessus de l'arête coupée
        m.box(B, "caisson_" + s, (lo, 15.4, 1.0), (hi, 24.0 + D, 10.4), "steel_dark")
        for nm, a, b_ in (("h", (23.2 + D, 1.0), (24.2 + D, 10.4)), ("b", (15.0, 1.0), (16.0, 10.4))):
            m.box(B, "caisson_cadre_%s_%s" % (nm, s), (min(xi, sx * 11.3), a[0], a[1]), (max(xi, sx * 11.3), b_[0], b_[1]), "gold")
        # dessus du caisson courbé vers le dos (plaque à 35° posée sur l'arête)
        c3 = np.array([sx * 9.85, 24.75 + D, 5.7])
        m.cbox(B, "caisson_dessus_" + s, c3, (0.7, 2.2, 9.2), "steel_dark", rot=(0, 0, sx * 35), origin=c3)
        m.box(B, "caisson_cadre_av_" + s, (min(xi, sx * 11.3), 16.0, 0.6), (max(xi, sx * 11.3), 23.2 + D, 1.8), "gold")
        m.box(B, "caisson_cadre_ar_" + s, (min(xi, sx * 11.3), 16.0, 9.6), (max(xi, sx * 11.3), 23.2 + D, 10.8), "gold")
        n = "2" if s == "l" else "4"
        m.bone("glow_" + n, (sx * 11.0, 20.2, 5.7), B)
        m.boiler(B, "glow_" + n, "chaudiere_ar_" + s, sx * 10.8, sx, 17.2, 23.4, 2.6, 8.8, frame_mat="brass")
        # évent de vapeur sur le caisson (repère smoke_n)
        ex = sx * 10.2
        m.box(B, "event_" + s, (ex - 0.7, 24.2 + D, 4.4), (ex + 0.7, 28.0 + D, 5.8), "brass")
        m.box(B, "event_bague_" + s, (ex - 0.9, 27.6 + D, 4.2), (ex + 0.9, 28.2 + D, 6.0), "bronze")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (ex, 28.4 + D, 5.1), B)
        mid.__exit__()
        # plaque de croupe
        # cuissard courbé : plaque de flanc et plaque d'arrondi à 35° vers la croupe
        # (1.52) plus court : entre le caisson avancé et le bout de la croupe
        z0c, z1c = 10.8 - DZ / 2 + 0.6, 18.1 - DZ
        m.box(B, "cuissard_" + s, (min(sx * 9.4, sx * 10.2), 12.6, z0c), (max(sx * 9.4, sx * 10.2), 21.0 + D, z1c), "steel")
        c4 = np.array([sx * 9.45, 22.35 + D, (z0c + z1c) / 2])
        m.cbox(B, "cuissard_arc_" + s, c4, (0.8, 2.6, z1c - z0c), "steel", rot=(0, 0, sx * 35), origin=c4)
        m.box(B, "cuissard_bord_" + s, (min(sx * 10.2, sx * 10.6), 12.6, z0c), (max(sx * 10.2, sx * 10.6), 13.4, z1c + 0.2), "bronze")
    # ------------------------------------------------------------------ selle double et bagages
    haut = m.offset((0, DOS, 0))  # (1.54, A2i) la selle, ses places et les bagages montent avec le dos
    haut.__enter__()
    m.bone("saddle", (0, 26, 2), B)
    S = "saddle"
    # (1.52) l'arrière de la selle et la pile de bagages se resserrent vers la place arrière (bz) : les places ne bougent
    # pas, la pile finit au bout de la croupe raccourcie
    zend = 24.5 - DZ + 0.4

    def bz(z):
        return z if z <= 13.8 else 13.8 + (z - 13.8) * (zend - 13.8) / (22.3 - 13.8)
    m.box(S, "tapis", (-8.6, 25.6, -10.4), (8.6, 26.4, bz(20.4)), "saddle")
    m.box(S, "tapis_bord_av", (-8.8, 25.4, -10.8), (8.8, 26.6, -10.2), "bronze")
    # bords du tapis pliés sur le biseau du dos ; sur la croupe (plus basse), le tapis repose sur un rembourrage
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pli_" + s, (min(sx * 7.4, sx * 8.6), 24.2, -10.2), (max(sx * 7.4, sx * 8.6), 25.9, 16.0 - DZ), "saddle")
    m.box(S, "tapis_rembourrage", (-8.6, 22.0, 16.0 - DZ), (8.6, 25.9, bz(20.4)), "saddle")
    m.rbox(S, "siege0", (-4.8, 26.4, -8.6), (4.8, 28.0, -2.4), "saddle", c=0.6, corners="top")
    m.box(S, "siege0_creux", (-3.8, 28.0, -7.6), (3.8, 28.15, -3.0), "leather_dark")
    # pommeau : colonne ronde et tête de laiton
    m.rbox(S, "pommeau0", (-1.0, 28.0, -9.4), (1.0, 30.4, -8.0), "leather_dark", c=0.4, axis="y")
    m.rbox(S, "pommeau0_cap", (-1.3, 30.2, -9.6), (1.3, 30.8, -7.8), "brass", c=0.5, axis="y")
    m.box(S, "coussin_milieu", (-3.4, 26.4, -2.4), (3.4, 27.0, 5.0), "saddle")
    m.rbox(S, "siege1", (-4.8, 26.4, 5.0), (4.8, 28.0, 12.6), "saddle", c=0.6, corners="top")
    m.box(S, "siege1_creux", (-3.8, 28.0, 6.2), (3.8, 28.15, 11.8), "leather_dark")
    m.rbox(S, "troussequin1", (-4.8, 28.0, 12.6), (4.8, 30.0, 13.8), "leather_dark", c=1.3, corners="top")
    m.bone("seat_0", (0, 28.2, -3.8), S)
    m.bone("seat_1", (0, 28.2, 9.6), S)
    # pile de bagages : rouleau de cuir rouge, gros sac à sangles, rouleau brun, caisse claire au sommet
    m.roll(S, "rouleau_rouge", (0, 28.4, bz(15.6)), 15.0, 2.0, axis="x", mat="roll_red")
    m.box(S, "sac", (-7.2, 26.4, bz(17.4)), (7.2, 31.6, bz(21.6)), "pack")
    m.strap(S, "sac_sangle_a", -7.2, 7.2, 26.4, 31.6, bz(18.0), bz(18.0) + 0.9)
    m.strap(S, "sac_sangle_b", -7.2, 7.2, 26.4, 31.6, bz(20.2), bz(20.2) + 0.9)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "sac_boucle_" + s, (min(sx * 7.6, sx * 8.0), 28.0, bz(17.8)), (max(sx * 7.6, sx * 8.0), 29.4, bz(17.8) + 1.3), "brass")
    m.roll(S, "rouleau_brun", (0, 32.0, bz(16.6)), 13.6, 1.8, axis="x", mat="roll_brown", straps=2)
    m.roll(S, "rouleau_haut", (-1.0, 33.6, bz(19.6)), 11.0, 1.6, axis="x", mat="roll_red", straps=1)
    m.box(S, "caisse", (-3.6, 35.2, bz(15.4)), (3.6, 38.4, bz(20.8)), "crate")
    m.rbox(S, "caisse_couvercle", (-3.8, 38.4, bz(15.2)), (3.8, 39.3, bz(21.0)), "wood_dark", c=0.5, axis="x", corners="top")
    m.box(S, "caisse_ferrure", (-3.7, 36.2, bz(15.3)), (3.7, 36.8, bz(20.9)), "iron")
    # rabat de cuir tombant du sac sur l'arrière de la croupe
    # (1.52) au bout des bagages, mais plus court (bas à RB px) : la queue levée passe dessous
    m.box(S, "rabat", (-6.4, RB + 0.4, bz(21.6)), (6.4, 30.6, bz(21.6) + 0.6), "flap")
    m.box(S, "rabat_bord", (-6.6, RB, bz(21.6) - 0.1), (6.6, RB + 0.6, bz(21.6) + 0.7), "leather_dark")
    haut.__exit__()
    # ------------------------------------------------------------------ cou court sous la collerette
    m.bone("neck", (0, 17, -16), B)
    N = "neck"
    # (1.51, 2e passe) dessous du cou remonté de 0,8 px (la gorge descend toujours) : le haut des pattes avant passe dessous
    m.rbox(N, "cou", (-6.2, 15.0, -24.0), (6.2, 22, -15.6), "skin_hide", c=1.8, corners="top", mat_top="skin_back")
    m.box(N, "cou_gorge", (-5.4, 10.4, -24.0), (5.4, 15.0, -20.4), "skin_hide")
    m.box(N, "cou_gorge_bas", (-4.6, 9.8, -23.6), (4.6, 10.4, -20.8), "skin_hide_dark")
    for i, z in enumerate((-22.4, -19.6)):
        m.rbox(N, "cou_pli%d" % i, (-6.5, 15.2, z), (6.5, 22.3, z + 1.0), "skin_hide_dark", c=2.0, corners="top")
    # ------------------------------------------------------------------ tête : bec pâle, trois cornes, collerette
    fwd = m.offset((0, 0, -4.0))
    fwd.__enter__()
    m.bone("head", (0, 18, -19.4), N)
    H = "head"
    HO, RO = np.array([0, 11.0, -19.4]), np.array([0, 15.6, -20.2])

    def sp(p, o=HO, k=None):
        """pivot d'un os de la tête, agrandi avec ses cubes (face : autour de HO ; collerette : autour de RO)"""
        return tuple(o + (SH if k is None else k) * (np.asarray(p, float) - o))
    hup = m.offset((0, HY, 0), pivots=False)
    hup.__enter__()
    hs = m.scaled(SH, HO)
    hs.__enter__()
    # crâne en trapèze, arcades et joues biseautées, museau et bec aux arêtes coupées
    # crâne bombé : section en trapèze, dôme arrondi d'avant en arrière entre les cornes ; nuque plus basse sous la roue
    # dentée de la collerette
    # (passe 4e) crâne arrondi : arêtes verticales coupées (octogone vu de dessus), le dôme arrondit le dessus
    m.rbox(H, "crane", (-7.2, 11.0, -30), (7.2, 22.8, -21.6), "skin_head", c=CC, axis="y")
    m.rbox(H, "crane_dome", (-4.8, 22.6, -29.4), (4.8, 24.2, -22.8), "skin_head", c=1.1, axis="x", corners="top")
    m.rbox(H, "crane_nuque", (-6.8, 11.0, -21.6), (6.8, 20.8, -19.4), "skin_head", c=2.4, corners="top")
    ey, ez = 19.55 - EYD, -25.3 - EZF  # centre de l'oeil
    for s, sx in (("l", -1), ("r", 1)):
        m.rbox(H, "arcade_" + s, (min(sx * 5.0, sx * 7.7), 19.8 - EYD, max(-27.8 - EZF, -29.6)), (max(sx * 5.0, sx * 7.7), 22.0 - EYD, -22.2 - EZF),
               "skin_head", c=1.0, corners=[(sx, 1)])
        m.rbox(H, "joue_" + s, (min(sx * 7.2, sx * 8.2), 11.2, -27.4), (max(sx * 7.2, sx * 8.2), 17.8 - EYD, -19.8), "skin_head",
               c=0.6, corners=[(sx, 1), (sx, -1)])
        m.box(H, "orbite_" + s, (min(sx * 7.2, sx * 7.55), ey - 1.35, max(ez - 1.7, -29.1)), (max(sx * 7.2, sx * 7.55), ey + 1.45, ez + 1.7), "socket")
        m.bone("glow_eye_" + s, sp((sx * 7.6, 19.5, -25.3)), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 7.4, sx * 7.75), ey - EYH, ez - EYL), (max(sx * 7.4, sx * 7.75), ey + EYH, ez + EYL),
              "glow_eye")
    # museau court et haut ; bec crochu ivoire-gris : profil arrondi devant en haut, crochet qui descend devant la mâchoire
    # (passe 4e) museau qui s'affine vers l'avant (arêtes verticales avant coupées) ; bec effilé et crochu : mandibule
    # étroite au profil arrondi, crochet sombre qui plonge devant la mâchoire
    mtb, mtf = 22.4, 22.4 - WG  # haut du museau contre le crâne et au bout
    m.rbox(H, "museau", (-5.6, 12, -34.6 - SN), (5.6, mtf, -30), "skin_head", c=2.8, axis="y", corners="front")
    if WG > 0:
        # (1.53, A2c) museau en coin : dessus en pente du front au bec
        lm = math.hypot(4.6 + SN, WG)
        m.rbox(H, "museau_pente", (-5.6, mtb - WG - 1.0, -30 - lm), (5.6, mtb, -30), "skin_head", c=2.8, axis="y", corners="front",
               rot=(-math.degrees(math.atan2(WG, 4.6 + SN)), 0, 0), origin=(0, mtb, -30))
    sn = m.offset((0, 0, -SN), pivots=False)
    sn.__enter__()
    m.rbox(H, "bec", (-BW, 11.2, -37.0), (BW, 17.6, -34.2), "skin_beak", c=2.3, axis="x", corners=[(-1, 1)])
    m.rbox(H, "bec_crochet", (-1.6, 9.0, -38.0), (1.6, 12.8, -36.4), "skin_beak_dark", c=0.9, axis="x", corners=[(-1, -1), (1, -1)])
    m.box(H, "bec_cote", (-4.9, 12.0, -34.0), (4.9, 13.2, -31.4), "skin_beak_dark")
    # corne du nez courte et épaisse, pointe claire ; (1.53) plantée sur le bec, penchée vers l'avant
    m.horn(H, "corne_nez", NHB, NHD, NHL, NHR, 0.6, mat="horn", segs=3, curve=(0, 0.3, 0.1),
           round=0.42, gain_tip=1.12)
    m.horn(H, "corne_nez_pointe", tuple(horn_end(NHB, NHD, NHL, 3, (0, 0.3, 0.1))), (0, 0.86, -0.5),
           1.2, 0.45, 0.12, mat="horn_tip", segs=1)
    sn.__exit__()
    for s, sx in (("l", -1), ("r", 1)):
        # (passe 4e) cornes du front longues (environ la longueur de la tête), fines et pointues, courbées vers l'avant :
        # trois longs segments lisses qui suivent la courbe, ivoire éclairci vers la pointe, sans joint sombre ; base au-dessus
        # de l'oeil, un peu en avant, pour que la roue dentée se voie derrière elles en 3/4
        # (passe 4f) base 1 px plus en avant et corne un peu plus penchée vers l'avant : la roue dentée se voit en entier
        # derrière la corne proche en 3/4 ; sept segments qui se chevauchent de moitié (gradins de 0,3 px), et le
        # gradin entre deux segments est peint plus sombre que le flanc pour ne pas briller sous l'éclairage du dessus
        b0, d0, cv = (sx * 5.0, 22.0, -29.0), (sx * HD[0], HD[1], HD[2]), (0, -0.04, -0.20)
        m.horn(H, "corne_" + s, b0, d0, HL, 2.55, 0.45, mat="horn", segs=7, curve=cv, round=0.42, gain_tip=1.16, overlap=0.75)
        dt = np.asarray(d0) / np.linalg.norm(d0) + np.asarray(cv) * 1.1
        m.horn(H, "corne_pointe_" + s, tuple(horn_end(b0, d0, HL, 7, cv)), tuple(dt), 1.6, 0.4, 0.12, mat="horn_tip", segs=1)
    if MACHOIRES:
        # 1.54 (mâchoires) : pivot à la charnière, à l'arrière de la mâchoire, 1,4 px au-dessus du bas du crâne (le pivot
        # 1.53 était 2,4 px derrière la mâchoire et sous le crâne : l'arrière se décollait en s'ouvrant) ; bajoue de chaque
        # côté sur la charnière (le coin arrière du bas de la mâchoire recule en s'ouvrant et reste dessous jusqu'à 25°) ;
        # bouche rouge sombre dedans (palais sous le crâne et le museau, gueule et langue sur la mâchoire), cachée fermée
        m.bone("jaw", m.pivot_cubes((0, 12.4, -23.0)), H)
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "bajoue_" + s, (min(sx * 4.0, sx * 5.2), 9.6, -25.0), (max(sx * 4.0, sx * 5.2), 11.4, -20.8), "skin_head")
        m.box(H, "palais", (-3.8, 10.85, -36.0), (3.8, 13.5, -23.4), "flesh_mouth")
    else:
        m.bone("jaw", sp((0, 12, -20.6)), H)
    m.rbox("jaw", "machoire", (-4.6, 9.8, -34.4 - SN), (4.6, 13.0, -23.0), "skin_head", c=1.2, corners="bottom")
    m.rbox("jaw", "machoire_bec", (-2.2, 9.2, -36.2 - SN), (2.2, 11.4, -33.0 - SN), "skin_beak", c=0.9, axis="x", corners=[(-1, -1)])
    if MACHOIRES:
        m.box("jaw", "gueule", (-3.6, 12.8, -35.6), (3.6, 13.1, -23.6), "flesh_mouth")
        m.box("jaw", "langue", (-2.2, 13.1, -34.0), (2.2, 13.4, -25.0), "flesh_tongue")
    # bride : muserolle à boucle, montant le long de la joue, grande boucle carrée de laiton
    m.rbox(H, "muserolle", (-5.9, 13.6, -32.4), (5.9, 21.9 - WG * 0.4, -30.8), "bridle", c=2.2, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "muserolle_boucle_" + s, (min(sx * 5.9, sx * 6.4), 14.0, -32.2), (max(sx * 5.9, sx * 6.4), 16.6, -31.0), "brass")
        m.box(H, "montant_" + s, (min(sx * 7.6, sx * 8.0), 13.2, -30.8), (max(sx * 7.6, sx * 8.0), 14.6, -27.4), "bridle")
        m.box(H, "montant_joue_" + s, (min(sx * 8.2, sx * 8.6), 13.2, -27.4), (max(sx * 8.2, sx * 8.6), 14.6, -19.6), "bridle")
        m.box(H, "boucle_joue_" + s, (min(sx * 8.2, sx * 8.9), 11.4, -24.4), (max(sx * 8.2, sx * 8.9), 16.4, -20.4), "brass")
        m.box(H, "boucle_joue_creux_" + s, (min(sx * 8.9, sx * 9.0), 12.4, -23.4), (max(sx * 8.9, sx * 9.0), 15.4, -21.4), "bronze")
        m.box(H, "montant_frontal_" + s, (min(sx * 6.0, sx * 7.1), 15.4, -31.2), (max(sx * 6.0, sx * 7.1), 16.6, -29.8), "bridle")
    m.rbox(H, "frontal", (-7.4, 20.8, -28.2), (7.4, 24.4, -26.8), "bridle", c=3.0, corners="top")
    hs.__exit__()
    hup.__exit__()
    rs = m.scaled(SR, RO)
    rs.__enter__()
    m.sc = np.array([SR * FX, SR, SR])  # collerette plus large que haute (ses cubes ne tournent qu'autour de x)
    # collerette : grand éventail gris-brun bordé de pointes ivoire, renversé de 10° vers l'arrière autour de sa base ;
    # l'engrenage reste vertical (son os n'a pas de rotation de repos), monté sur un moyeu devant la face inclinée
    F = (-21.0, -19.4)
    TILT = FT
    FO = (0, 15.6, (F[0] + F[1]) / 2)
    fr = dict(rot=(TILT, 0, 0), origin=FO)
    FC, RF = 28.8, 10.8  # centre et rayon du disque : grand disque ouvert ((passe 4f) un peu plus petit qu'en 4e)
    for nm, y0, y1, w in (("a", 15.6, 20.0, 6.4), ("b", 20.0, 22.4, 9.6)):
        m.box(H, "collerette_" + nm, (-w, y0, F[0]), (w, y1, F[1]), "skin_frill", **fr)
    # disque entier : octogone régulier centré sur la roue dentée, bordé de courtes pointes (passe 4e) ; (passe 4f) sans
    # les joints sombres en éventail, qui le faisaient lire comme une pierre fendue
    m.rbox(H, "collerette_disque", (-RF, FC - RF, F[0]), (RF, FC + RF, F[1]), "skin_frill", c=(2 - math.sqrt(2)) * RF,
           corners="all", **fr)
    Rt = montlib.rot_bb((TILT, 0, 0))
    FOa = np.asarray(FO, float)

    m.box(H, "collerette_bas", (-6.8, 15.0, F[0] - 0.4), (6.8, 16.2, F[1] + 0.2), "skin_frill_rim", **fr)
    m.box(H, "collerette_dos", (-8.0, 22.0, F[1]), (8.0, FC + RF - 3.4, F[1] + 0.6 + FDOS), "skin_frill", **fr)
    # (passe 4d) pointes ivoire en pentagone (plaque pointue dans le plan de la collerette, deux biseaux qui se rejoignent) :
    # plus de cubes carrés sur le bord ; sept pointes posées un peu en dedans du bord octogonal du disque
    # (passe 4e) onze courtes pointes tout autour du disque, aux sommets et au milieu des côtés de l'octogone
    def rim(ang):
        d = abs((ang + 22.5) % 45.0 - 22.5)
        return RF / math.cos(math.radians(d))
    m.sc = SR  # pointes : seul leur centre suit l'élargissement (FX), leur forme reste
    for i, ang in enumerate((90, 67.5, 112.5, 45, 135, 22.5, 157.5, 0, 180, -22.5, 202.5)):
        a = math.radians(ang)
        r = rim(ang) + 0.5
        ctr = FOa + Rt @ (np.array([r * math.cos(a) * FX, FC + r * math.sin(a), FO[2]]) - FOa)
        h = np.array([1.1, 1.25, 0.6])
        m.rbox(H, "pointe%d" % i, ctr - h, ctr + h, "spike", c=1.05, axis="z", corners="top",
               rot=montlib.euler_bb(Rt @ montlib.rot_bb((0, 0, ang - 90))), origin=tuple(ctr))

    def face_z(y):
        """z de la face avant inclinée de la collerette à la hauteur y."""
        p0 = rot_x((0, 15.6, F[0]), TILT, FO)
        return p0[2] + (y - p0[1]) * math.tan(math.radians(TILT))

    gy = FC + 1.6 + GY  # roue dentée au centre du disque, sur sa face ((passe 4f) 1,6 px plus haut, au-dessus de la corne proche)
    gback = face_z(gy - 6.4) - 0.1  # le bas de la roue dentée affleure la face, le haut s'en écarte un peu
    gz = gback - 0.45
    m.box(H, "engrenage_moyeu", (-2.4, gy - 2.4, gback), (2.4, gy + 2.4, face_z(gy) + 0.4), "bronze")
    m.bone("gear_z_1", sp((0, gy, gz), RO, SR), H)
    # (1.53) roue de la photo : jante pleine et large (octogone de huit segments tangents), huit dents carrées au milieu
    # des segments (une en haut), petit jour sombre et moyeu doré sans croix ; en 1.52, 16 segments étroits et 8 dents entre
    # eux, ombrés un à un, faisaient un soleil de rayons
    roue(m, "gear_z_1", "engrenage", (0, gy, gz), GRR, ring=GRW, thick=0.9, dent=GDT, mat="gold_roue", croix="gold_roue", n=8,
         moyeu=2.0, spokes=False, retrait=0.15, fond="steel_dark", axis="z")
    rs.__exit__()
    fwd.__exit__()
    # ------------------------------------------------------------------ queue courte et épaisse
    rear = m.offset((0, 0, -DZ))
    rear.__enter__()
    m.bone("tail", (0, 18.4, 20.6), B)
    tl = m.offset((0, 0, TO), pivots=False)
    tl.__enter__()
    ts = m.scaled(TS, (0, 18.4, 20.6))
    ts.__enter__()
    # queue en tronçons octogonaux qui s'affinent et tombent de plus en plus
    # (passe 4e) queue arrondie dessus seulement (le dessous ne se voit pas) : des cubes pour des cornes plus lisses
    m.rbox("tail", "queue1", (-3.6, 15.2, 20.2), (3.6, 21.0, 26.4), "skin_hide", c=1.4, corners="top", rot=(-8, 0, 0),
           origin=(0, 18.4, 20.6))
    m.bone("tail_2", (0, 18.4 + TS * (17.6 - 18.4), 20.6 + TS * (26.0 - 20.6)), "tail")
    m.rbox("tail_2", "queue2", (-2.8, 15.0, 25.6), (2.8, 19.8, 31.0), "skin_hide", c=1.1, corners="top", rot=(-14, 0, 0), origin=(0, 17.6, 26.0))
    m.bone("tail_3", (0, 18.4 + TS * (16.4 - 18.4), 20.6 + TS * (30.6 - 20.6)), "tail_2")
    m.rbox("tail_3", "queue3", (-1.8, 14.6, 30.2), (1.8, 17.8, 34.6), "skin_hide_dark", c=0.8, corners="top", rot=(-20, 0, 0), origin=(0, 16.4, 30.6))
    ts.__exit__()
    tl.__exit__()
    rear.__exit__()
    # ------------------------------------------------------------------ pattes (1.51), dans root : pieds à plat au sol
    # refaites d'après la photo : pattes-colonnes brunes et trapues. Haut de patte en colonne, genou qui renfle (bourrelet
    # plus clair au bas du haut de patte), bas plus étroit, pied rond et large aux trois gros ongles ivoire. Pivots au
    # centre des articulations : leg_* à l'épaule ou à la hanche, leg_*_low au genou (l'équipe des allures y plie la patte).
    # (1.51, 2e passe) pas de fente au genou : un tambour octogonal régulier centré sur le pivot du genou (os du bas) remonte
    # dans le haut de patte et garde la même forme genou plié à 45° ; le haut de patte descend sous le pivot.
    KY, A = 8.4, 3.7
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z, xc in (("f", -11.3, 5.4), ("b", 15.5 - DZ, 5.4)):
            x = sx * xc
            L, Lo = "leg_%s%s" % (fb, s), "leg_%s%s_low" % (fb, s)
            m.bone(L, (x, 17.0, z), "root")
            # haut de patte : une colonne (cachée sous le corps) puis le bloc du genou, plus large, au bas arrondi, qui renfle
            # au-dessus du bas plus étroit ; il cache le haut du tambour du genou
            m.box(L, "cuisse_%s%s" % (fb, s), (x - 3.5, 10.0, z - 3.6), (x + 3.5, 18.0, z + 3.9), "skin_leg")
            m.rbox(L, "genou_%s%s" % (fb, s), (x - 3.7, 5.8, z - 4.3), (x + 3.7, 11.4, z + 4.3), {"up": "skin_leg_dark", "all": "skin_leg"},
                   c=1.4, axis="x", corners="bottom")
            m.bone(Lo, (x, KY, z), L)
            m.rbox(Lo, "rotule_%s%s" % (fb, s), (x - 3.0, KY - A, z - A), (x + 3.0, KY + A, z + A), "skin_leg",
                   c=A * (2 - math.sqrt(2)), axis="x")
            # bas du genou (os du bas) : aussi large que le bloc du genou, il remplit le pli quand la patte se plie
            m.rbox(Lo, "genou_bas_%s%s" % (fb, s), (x - 3.6, KY - 3.6, z - 4.0), (x + 3.6, KY - 0.3, z + 3.9), "skin_leg", c=1.0,
                   axis="x", corners="bottom")
            m.rbox(Lo, "jambe_%s%s" % (fb, s), (x - 3.1, 2.0, z - 3.3), (x + 3.1, KY - 1.0, z + 3.3), "skin_leg", c=1.1, axis="y",
                   corners="front")
            m.rbox(Lo, "pied_%s%s" % (fb, s), (x - 4.0, 0, z - 4.4), (x + 4.0, 3.4, z + 3.9), {"up": "skin_leg_dark", "all": "skin_leg"},
                   c=1.8, axis="y")
            for i, dx in enumerate((-2.3, 0.0, 2.3)):
                dz = 0.6 if dx else 0.0
                tx = x + dx
                # gros ongle ivoire, plus haut que large, au bas du bout du pied, séparé de ses voisins
                m.box(Lo, "ongle%d_%s%s" % (i, fb, s), (tx - 0.7, 0, z - 5.1 + dz), (tx + 0.7, 2.4, z - 3.8 + dz), "nail")
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ("muserolle", "frontal", "montant")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=45, el=11, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.2, 2.4],
    "echelle": 1.0,
    "allure": "lourd",
    "vitesse": {"pas": 2.8, "course": 6.0, "acceleration": 1.8, "virage": 4.0, "recul": 1.4},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 9.0, "hauteur": 3.2},
    "sons": {"pas": "minecraft:entity.ravager.step", "cri": "minecraft:entity.ravager.roar",
             "souffle": "minecraft:entity.ravager.ambient", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
