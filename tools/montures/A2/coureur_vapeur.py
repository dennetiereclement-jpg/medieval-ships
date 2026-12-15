"""#7 coureur_vapeur : grand coureur à vapeur, oiseau coureur qui ne vole jamais (équipe A2, 1.50.0).

D'après la case 07 de la planche : grand oiseau bipède, corps et ailes brun-beige, cou et poitrail plus clairs, corps en oeuf, frange de
plumes en dents de scie sous le ventre ; long cou épais ; tête carrée, gros bec jaune-orangé crochu, lunettes d'aviateur de cuir sombre
(verre noir à reflet blanc), rivet de bronze à la tempe, huppe basse rabattue vers l'arrière ; collier de cuir à
boucle de laiton prolongé par une sangle jusqu'à la selle ; ailes repliées sur les flancs (wing_l / wing_r, elles ne
s'ouvrent que pour l'équilibre) ; selle de cuir à pommeau sombre, sac rouge, ballot ocre et boîte d'étain ; grandes
sacoches de cuir portant chacune un engrenage doré (gear_x_1 / gear_x_2) ; queue en éventail de longues plumes
claires ; pattes brun-orangé, cuisses fines, tarses épais à trois doigts et ergot, griffes grises. Aucune lueur sur l'image : aucune ici.

1.53, d'après la photo : jabot crème gonflé et ébouriffé sous le collier ; bec orange plus haut et plus large, crochet
orange à pointe sombre ; lunettes à plaque et rebord de laiton ; ailes en éventail (épaulement arrondi et quatre rémiges
qui rayonnent vers le bas et l'arrière) ; culotte de plumes claires volumineuse au-dessus du tarse brun écailleux ;
sacoches presque carrées, engrenage octogonal à huit dents et croix de bronze au centre de la face.
"""
import numpy as np

import montlib
from roues import roue

ID = "coureur_vapeur"

# (1.51) plumage et pattes peints à la main (peintre « peint » de montlib) : palettes de 5 tons d'après la photo, du plus
# clair au plus sombre ; traits de plume ou d'écaille, liseré clair en haut, plus sombre vers le bas et l'arrière
P_CREME = ["f2e0bc", "e0c494", "c4a26e", "9c784c", "6c4c30"]
P_PLUME = ["d0a878", "b08654", "8e663c", "6c4a2a", "4a301a"]
P_PATTE = ["a8845c", "8a6844", "6e5034", "543c26", "3a2a1a"]
P_BEC = ["f4c060", "e0a038", "c4822a", "9a6020", "6a4016"]
# (1.54, A2l) revue V2m : bec plus clair, vers l'orange de la photo (luma 52 en jeu contre 93, même teinte) : tons de
# P_BEC plus clairs (MATS) et gain de luminance BEC_GAIN sur les pièces orange du bec. Une palette plus claire ne suffit
# pas : à 31°, un orange saturé ne dépasse pas une luma de 175 environ, et le ton du modèle (0,76) l'assombrit ensuite.
# Rendu au jour du jeu, vue 8_tete : luma 55 → 90, saturation 0,63 → 0,60, teinte 35° → 37° (photo : 93, 0,56, 31°)
BEC_GAIN = 1.5

# (1.53) réglages : bec (échelle, demi-largeur, haut avant échelle) ; jabot (demi-largeur, bas, haut, avant) ; sacoche (bas, avant, arrière) ; engrenage
# (rayon, centre y / z sur la face) ; culotte de plumes (demi-largeur, bas)
BK, BW, BT = 0.88, 3.1, 39.4
# 1.54 (A2i, revue V2i des captures 1.54.2) : bec en brique (5,5 x 5,3 x 3,7 px, aplat orange), cou en pilier, queue en
# baguettes. Bec plus étroit (BW_FIN, avant échelle : 4 px une fois à BK), qui s'effile en trois paliers (hauts BEC_H,
# avant échelle : 5,3 -> 4,0 -> 3,2 px), crochet abaissé (CROCHET_DY, px une fois à BK) et arête claire sur le dessus ;
# BEC_FIN = False : comme avant
BEC_FIN = True
BW_FIN = 2.27
BEC_H = (39.4, 37.9, 36.4)
CROCHET_DY = -1.5
# cou plus fin (photo : environ 0,6 fois la largeur de la tête) : demi-largeurs des quatre tronçons, de la base à la
# tête (5,4 / 4,4 / 4,5 / 4,2 avant), collier et mèches suivent ; tronçon du haut avancé de COU_S px pour dessiner le S
# (la revue demande 1,5 px ; au-delà de 0,9 le bas du bec touche ce tronçon tête tournée de 25°) ; None et 0 : comme avant
COU_HW = (3.5, 3.0, 3.1, 3.4)
COU_S = 0.9
# queue : QUEUE_PLUMES larges plumes plates dans le plan de l'éventail (base (y, z), relevée de alpha degrés, longueur,
# largeur dans l'éventail, épaisseur, os), qui se recouvrent d'environ un tiers au bout, pointes crème arrondies en
# deux gradins ; la plus haute plus courte et reculée pour ne pas entrer dans la croupe queue relevée de 30° ;
# None : les sept tiges de 3 px d'avant
QUEUE_PLUMES = (((18.0, 12.0), 6, 12.6, 5.0, 1.6, "tail_2"), ((19.0, 12.2), 19, 13.6, 5.0, 1.2, "tail_2"),
                ((20.0, 12.4), 32, 13.6, 5.0, 1.6, "tail_3"), ((22.0, 14.0), 42, 10.4, 4.6, 1.2, "tail_3"))
# 1.54 (mâchoires) : pivot de jaw à la charnière, commissure sur la charnière, intérieur du bec (False : comme en 1.53)
MACHOIRES = True
# (1.54, A2f) reflet lumineux des verres, engrenage des sacoches en aplat doré (False : comme en 1.53)
REFLETS = True
# (1.54, A2g) le bout de lanière qui pend sous chaque sacoche, avec sa boucle, se balance : os swing_1 (gauche) et swing_2
# (droite), pivot au bas de la sacoche, au milieu du haut de la lanière (False : fixe, comme en 1.54)
BALANCE = True
JW, JY0, JY1, JZ0 = 5.6, 16.6, 22.6, -17.3
SY0, SZ0, SZ1 = 11.6, 1.0, 10.8
GR = 2.45
CW, CY0 = 2.8, 7.2
E0Y, E1Y = 15.4, 13.2
WSP = 16


def _peint(pal, tone, tache=0.5, cellule=6, **kw):
    d = dict(pal=pal, tone=tone, tache=tache, cellule=cellule, grain=0.4, traits=1 / 22.0, grad=0.8, arriere=0.5)
    d.update(kw)
    return ("peint", d)


MATS = {
    "feather": _peint(P_PLUME, 1.6),
    "feather_light": _peint(P_PLUME, 0.9),
    "feather_shade": _peint(P_PLUME, 2.3),
    "feather_head": _peint(P_CREME, 1.3),
    "feather_leg": _peint(P_PLUME, 2.0),
    "plume": _peint(P_PLUME, 1.2),
    "plume_blanche": _peint(P_CREME, 0.6, tache=0.4),
    "plume_creme": _peint(P_CREME, 1.2),
    "plume_dark": _peint(P_PLUME, 2.8, tache=0.3),
    # (1.54, A2l) bec plus clair, vers l'orange de la photo (revue V2m : luma 52 en jeu contre 93) : tons plus clairs de 0,4
    # (1,4 / 2,3 / 1,9 / 3,0 en A2i) et BEC_GAIN ; plus clairs encore, les tons du haut de P_BEC tirent vers le jaune
    "beak": _peint(P_BEC, 1.0, tache=0.3, traits=0, grad=0.6),
    "beak_tip": _peint(P_BEC, 1.9, tache=0.2, traits=0, grad=0.6),
    "beak_low": _peint(P_BEC, 1.5, tache=0.3, traits=0, grad=0.6),
    "beak_dark": _peint(P_BEC, 2.6, tache=0.2, traits=0),
    # (1.54, A2i) arête claire sur le dessus du bec
    "beak_ridge": _peint(P_BEC, 0.4, tache=0.2, traits=0, grad=0.3),
    "skin_leg": _peint(P_PATTE, 1.8, tache=0.4, traits=1 / 10.0, arriere=0.6),
    "skin_leg_dark": _peint(P_PATTE, 2.6, tache=0.3, traits=1 / 18.0),
    "brass": ("gold", dict(base="a87a2c", light="d2a850", reflet="f4dc98")),
    "gold": ("gold", dict(base="c08a2e", light="e6b454", reflet="fae6a8")),
    "bronze": ("gold", dict(base="84552a", light="ac7840", reflet="d8a868")),
    "nostril": ("plain", dict(base="3a2414", noise=2)),
    # 1.54 (mâchoires) : intérieur du bec (« flesh » : de la chair pour --verif, palais et gueule plient à la charnière)
    "flesh_mouth": ("plain", dict(base="4a1c18", noise=2)),
    "flesh_tongue": ("plain", dict(base="8a3c34", noise=3)),
    # (1.54, A2f) reflet des verres lumineux ; or de l'engrenage des sacoches en aplat (en jeu, le peintre « gold »
    # rayait chaque petit segment de clair et de sombre : l'engrenage se lisait comme un fouillis)
    "glow_shine": ("glow", dict(hot="f6f0e2", warm="dcd4c4")),
    "gold_roue": ("plain", dict(base="d29a3c", spots=[("be8a32", 0.10, 2, 3)], flat=True)),
    "goggle": ("leather", dict(base="3e281a", stitch=False)),
    "goggle_strap": ("leather", dict(base="6a4426", stitch_col="a07850")),
    "saddle": ("leather", dict(base="7a4626", stitch_col="c08a50")),
    "bag": ("leather", dict(base="6a4428", stitch_col="a8804e")),
    "bag_dark": ("leather", dict(base="4a2e1a", stitch=False)),
    "pack_red": ("leather", dict(base="8a4428", stitch_col="c89060")),
    "pack_ochre": ("leather", dict(base="c89434", stitch_col="e8c070")),
}


def feather(m, bone, name, base, alpha, length, x0, x1, t=2.0, mat="plume", tip="plume_dark"):
    """Longue plume plate : lame de base (y, z) orientée vers l'arrière (+Z) et relevée de alpha degrés, bout en gradin
    plus sombre (les mèches contrastées de la case)."""
    by, bz = base
    o = (0, by, bz)
    m.box(bone, name, (x0, by - t / 2, bz), (x1, by + t / 2, bz + length), mat, rot=(-alpha, 0, 0), origin=o)
    m.box(bone, name + "_bout", (x0 + 0.3, by - t / 2 + 0.5, bz + length), (x1 - 0.3, by + t / 2, bz + length + 1.8), tip,
          rot=(-alpha, 0, 0), origin=o)


def plume_large(m, bone, name, base, alpha, length, w, t, mat, tip="plume_creme", yaw=0.0):
    """(1.54, A2i) Large plume plate : lame de base (y, z) vers l'arrière (+Z), relevée de alpha degrés, large de w
    dans le plan de l'éventail (y avant rotation) et épaisse de t (x) ; bout arrondi en deux gradins crème."""
    by, bz = base
    o = (0, by, bz)
    r = dict(rot=(-alpha, yaw, 0), origin=o)
    m.box(bone, name, (-t / 2, by - w / 2, bz), (t / 2, by + w / 2, bz + length), mat, **r)
    m.box(bone, name + "_bout", (-t / 2 + 0.1, by - w / 2 + 0.6, bz + length), (t / 2 - 0.1, by + w / 2 - 0.6, bz + length + 1.3), tip, **r)
    m.box(bone, name + "_pointe", (-t / 2 + 0.2, by - w / 2 + 1.4, bz + length + 1.3), (t / 2 - 0.2, by + w / 2 - 1.4, bz + length + 2.1),
          tip, **r)


def blade_up(m, bone, name, base, tilt, length, x0, x1, t=1.4, mat="plume"):
    """Plume dressée (huppe) : de base vers le haut, couchée vers l'arrière de tilt degrés."""
    by, bz = base
    m.box(bone, name, (x0, by, bz - t / 2), (x1, by + length, bz + t / 2), mat, rot=(tilt, 0, 0), origin=(0, by, bz))


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : corps S 1,25, selle L 1,99 ; métal (3 %) pas compté
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : selle L 1,26 ;
# gains précédents multipliés par : selle L × 1,132
GAINS_JEU = {"corps": (1.0, 1.125), "selle": (1.692, 1.0)}

def build():
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.76)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    m.bone("root", (0, 0, 0))
    up = m.offset((0, 2, 0))
    up.__enter__()
    m.bone("body", (0, 17, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ corps en oeuf, poitrail bombé
    # arêtes du dos coupées à 45° (le ventre carré reste caché par la frange) ; poitrail arrondi vu de dessus
    # corps dodu en goutte : section octogonale (ventre arrondi sous la frange), gros poitrail bombé
    # corps en oeuf : sept tranches à section octogonale ; le poitrail blanc bombe le plus haut (sous le cou) et rentre
    # vers le bas, la croupe se resserre en dôme sous l'éventail
    # (passe 4f) poitrail crème plus gros et plus bas, qui bombe devant le cou et s'élargit plus que lui : corps dodu
    egg = ((-16.4, -14.0, E0Y, 21.0, 4.8, 2.0, 2.6, "plume_blanche"), (-14.0, -11.2, E1Y, 22.2, 5.9, 2.4, 2.8, "plume_blanche"),
           (-11.2, -8.0, 11.0, 22.6, 5.95, 2.2, 2.4, "feather_light"), (-8.0, 5.0, 11.2, 23.8, 5.5, 2.2, 1.6, "feather"),
           (5.0, 8.4, 11.6, 23.6, 5.4, 2.2, 1.6, "feather"), (8.4, 10.8, 12.4, 22.6, 4.8, 2.0, 1.4, "feather"),
           (10.8, 12.6, 13.6, 21.2, 3.8, 1.5, 1.2, "feather_shade"))
    for i, (z0, z1, y0, y1, hw, c, cb, mt) in enumerate(egg):
        mat = {"bottom": "feather_shade", "all": mt} if i > 2 else mt
        m.rbox(B, "tronc%d" % i, (-hw, y0, z0), (hw, y1, z1), mat, c=c, cb=cb, corners="all", ends=i in (0, 1, 5, 6))
    m.box(B, "ventre", (-4.6, 10.0, -9), (4.6, 11.2, 8), "feather_shade")
    # (1.53) jabot : le poitrail crème bombe devant la base du cou, sous le collier (le plus gonflé en haut, comme sur la
    # photo, le bas rentre vers le ventre)
    m.rbox(B, "poitrail_jabot", (-JW, JY0, JZ0), (JW, JY1, -12.6), "plume_blanche", c=2.0, cb=2.4, corners="all")
    # plumes ébouriffées sur le jabot : chaque plume soulevée vers l'avant, inclinée de travers, tailles et teintes
    # alternées ; celles du bord, plus en arrière, s'écartent vers l'extérieur
    for r, (yt, ang, xs) in enumerate(((JY1 - 0.3, 30, (-2.4, 0.0, 2.4)), (JY1 - 2.5, 38, (-3.6, -1.2, 1.2, 3.6)),
                                       (JY1 - 4.7, 44, (-2.4, 0.0, 2.4)))):
        for k, xc in enumerate(xs):
            roll = (-12, 9, -6, 12)[(k + r) % 4] + (10 * np.sign(xc) if abs(xc) > 3 else 0)
            h = 2.6 if (r + k) % 2 else 2.2
            zf = JZ0 + (0.25 if abs(xc) < 3 else 1.0)
            m.box(B, "ebouriffe%d_%d" % (r, k), (xc - 1.15, yt - h, zf - 0.5), (xc + 1.15, yt, zf),
                  "plume_blanche" if (r + k) % 2 == 0 else "plume_creme", rot=(ang, 0, roll), origin=(xc, yt, zf))
    # frange du ventre en mèches inclinées vers l'arrière et un peu vers l'extérieur, longueurs alternées
    mats = ("plume", "plume_creme", "plume_dark")
    for s, sx in (("l", -1), ("r", 1)):
        for i, z in enumerate((-10.0, -7.4, -4.8, -2.2, 0.4, 3.0, 5.6, 8.0)):
            ln = 3.4 if i % 2 == 0 else (2.2 if i == 5 else 2.7)
            o = (sx * 5.3, 11.8, z + 1.2)
            m.box(B, "frange_%s%d" % (s, i), (min(sx * 4.9, sx * 5.7), 11.8 - ln, z), (max(sx * 4.9, sx * 5.7), 11.8, z + 2.4),
                  mats[i % 3], rot=(-24, 0, sx * 10), origin=o)
    for i, c in enumerate((-3.1, -1.05, 1.05, 3.1)):
        m.box(B, "frange_av%d" % i, (c - 1.0, 13.0 - (3.4 if i % 2 == 0 else 2.6), -10.4), (c + 1.0, 13.0, -9.0), "plume_creme",
              rot=(-18, 0, 0), origin=(c, 13.0, -9.7))
        m.box(B, "frange_ar%d" % i, (c - 1.0, 12.4 - (2.8 if i % 2 == 0 else 2.2), 10.4), (c + 1.0, 12.4, 11.8),
              "plume_dark" if i % 2 == 0 else "plume", rot=(-34, 0, 0), origin=(c, 12.4, 11.1))
    # sangle du collier jusqu'à la selle, au-dessus de l'aile
    for s, sx in (("l", -1), ("r", 1)):
        # la sangle du flanc est couchée sur les biseaux (tournée de 45°) : un tronçon sur le tronc, un sur le poitrail
        nrm = np.array([sx * 0.7071, 0.7071, 0.0])
        ctr = np.array([sx * (5.5 - 1.1), 21.6 + 1.1, -4.5]) + nrm * 0.24
        m.cbox(B, "sangle_flanc_" + s, ctr, (0.45, 1.4, 7.0), "goggle_strap", rot=(0, 0, 45 * sx), origin=ctr)
        ctr2 = np.array([sx * (5.65 - 1.1), 20.4 + 1.1, -9.45]) + nrm * 0.24
        m.cbox(B, "sangle_raccord_" + s, ctr2, (0.45, 1.4, 2.9), "goggle_strap", rot=(0, 0, 45 * sx), origin=ctr2)
        cr = ctr + nrm * 0.37 + np.array([0, 0, -1.4])
        m.cbox(B, "sangle_rivet_" + s, cr, (0.3, 1.0, 1.0), "brass", rot=(0, 0, 45 * sx), origin=cr)
    # ------------------------------------------------------------------ ailes repliées en éventail
    # (1.53) d'après la photo : un épaulement de plumes claires au bas arrondi, puis quatre grandes rémiges plates qui
    # rayonnent de l'épaule vers le bas et l'arrière ; chacune passe sous la précédente, teintes alternées, bout en gradin
    # plus sombre. Elles s'arrêtent avant la sacoche (ailes entrouvertes comprises) et au-dessus des cuisses.
    for s, sx in (("l", -1), ("r", 1)):
        w = "wing_" + s
        m.bone(w, (sx * 5.7, 20.6, -7.4), B)
        m.rbox(w, "aile_epaule_" + s, (min(sx * 6.1, sx * 7.9), 15.8, -9.0), (max(sx * 6.1, sx * 7.9), 21.0, -3.2), "plume_creme",
               c=1.8, axis="x", corners="bottom")
        oy, oz = 18.8, -6.8
        for k, (ang, ln, wd, xa, xb, mt, tip) in enumerate(((10, 6.2, 3.0, 6.4, 7.6, "plume_blanche", "plume"),
                                                            (32, 6.4, 3.0, 6.2, 7.4, "feather_light", "plume_dark"),
                                                            (54, 6.0, 2.8, 6.0, 7.2, "plume_blanche", "plume"),
                                                            (78, 4.2, 2.6, 5.9, 7.0, "feather_light", "plume_dark"))):
            x0, x1 = min(sx * xa, sx * xb), max(sx * xa, sx * xb)
            r_, o_ = (-ang, 0, sx * WSP), (sx * 6.2, oy, oz)
            m.box(w, "aile_remige%d_%s" % (k, s), (x0, oy - ln, oz - wd / 2), (x1, oy, oz + wd / 2), mt, rot=r_, origin=o_)
            m.box(w, "aile_remige%d_bout_%s" % (k, s), (x0 + 0.2, oy - ln - 1.4, oz - wd / 2 + 0.45), (x1 - 0.2, oy - ln, oz + wd / 2 - 0.45),
                  tip, rot=r_, origin=o_)
    # ------------------------------------------------------------------ selle, bagages, sacoches à engrenage
    m.bone("saddle", (0, 24.4, 1), B)
    S = "saddle"
    m.box(S, "tapis", (-5.2, 23.4, -4.6), (5.2, 24.4, 9.4), "saddle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pan_" + s, (min(sx * 5.5, sx * 5.9), 19.8, -1.4), (max(sx * 5.5, sx * 5.9), 24.4, 9.2), "saddle")
        # bord du tapis plié sur le biseau du dos, jusqu'au début du biseau
        m.box(S, "tapis_pli_" + s, (min(sx * 3.3, sx * 5.5), 21.6, -4.6), (max(sx * 3.3, sx * 5.5), 23.7, 9.0), "saddle")
    m.rbox(S, "siege", (-4.4, 24.4, -3.4), (4.4, 25.8, 3.6), "saddle", c=0.55, corners="top")
    m.box(S, "siege_creux", (-3.4, 25.8, -2.6), (3.4, 25.95, 2.8), "leather_dark")
    m.box(S, "pommeau_pied", (-1.6, 24.4, -4.6), (1.6, 25.8, -3.4), "leather_dark")
    m.rbox(S, "pommeau", (-1.0, 25.8, -5.2), (1.0, 28.6, -3.8), "steel_dark", c=0.4, axis="y")
    m.rbox(S, "pommeau_cap", (-1.3, 28.4, -5.4), (1.3, 29.0, -3.6), "brass", c=0.5, axis="y")
    # troussequin en arc : les deux coins du haut coupés, vu de dos
    m.rbox(S, "troussequin", (-4.6, 25.8, 3.4), (4.6, 27.6, 4.6), "leather_dark", c=1.1, corners="top")
    m.rbox(S, "sac_rouge", (-4.4, 24.4, 4.6), (4.4, 27.6, 8.4), "pack_red", c=0.6, axis="x", corners="top")
    m.strap(S, "sac_sangle", -4.4, 4.4, 24.4, 27.6, 6.0, 6.8)
    # ballot roulé (section octogonale) et boîte d'étain à couvercle bombé
    m.rbox(S, "ballot_ocre", (-4.2, 27.6, 5.0), (1.6, 29.8, 8.0), "pack_ochre", c=0.8, axis="x")
    m.box(S, "ballot_ocre_pli", (-1.9, 27.5, 4.9), (-1.3, 29.5, 8.1), "strap")
    m.box(S, "boite", (1.8, 27.6, 5.8), (4.2, 29.2, 8.2), "steel_dark")
    m.rbox(S, "boite_couvercle", (1.7, 29.2, 5.7), (4.3, 29.9, 8.3), "steel", c=0.35, axis="x", corners="top")
    m.box(S, "gourde", (2.2, 27.6, 4.7), (3.8, 28.8, 5.7), "brass")
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 5.9, sx * 8.5
        lo, hi = min(xi, xo), max(xi, xo)
        # sacoches bombées : arêtes verticales extérieures coupées, rabat et fond assortis
        rc = [(sx, -1), (sx, 1)]
        # (1.53) sacoche presque carrée comme sur la photo (plus haute et plus large, reculée derrière l'aile), bande
        # sombre au bord avant, engrenage plus petit au centre de la face : jante octogonale, huit dents, croix de bronze
        m.rbox(S, "sacoche_" + s, (lo, SY0, SZ0), (hi, 22.6, SZ1), "bag", c=0.9, axis="y", corners=rc)
        m.rbox(S, "sacoche_couvercle_" + s, (min(xi, sx * 8.75), 22.4, SZ0 - 0.2), (max(xi, sx * 8.75), 23.4, SZ1), "bag_dark",
               c=1.0, axis="y", corners=rc)
        m.box(S, "sacoche_bande_" + s, (min(xo, sx * 8.8), SY0, SZ0 + 0.95), (max(xo, sx * 8.8), 22.4, SZ0 + 2.25), "bag_dark")
        m.rbox(S, "sacoche_bas_" + s, (min(xi, sx * 8.65), SY0 - 0.4, SZ0 + 0.2), (max(xi, sx * 8.65), SY0 + 0.2, SZ1 - 0.2), "bag_dark",
               c=0.8, axis="y", corners=rc)
        pend = S
        if BALANCE:
            pend = "swing_" + ("1" if s == "l" else "2")
            m.bone(pend, (sx * 8.25, SY0 - 0.4, SZ1 - 1.1), S)
        m.box(pend, "sacoche_laniere_" + s, (min(sx * 8.0, sx * 8.5), SY0 - 3.2, SZ1 - 1.6), (max(sx * 8.0, sx * 8.5), SY0 - 0.4, SZ1 - 0.6), "strap")
        m.box(pend, "sacoche_boucle_" + s, (min(sx * 8.5, sx * 8.75), SY0 - 2.6, SZ1 - 1.7), (max(sx * 8.5, sx * 8.75), SY0 - 1.4, SZ1 - 0.5), "brass")
        g = "gear_x_" + ("1" if s == "l" else "2")
        gx = sx * 9.0
        gy, gz = (SY0 + 22.4) / 2, (SZ0 + 2.25 + SZ1 - 0.9) / 2
        m.bone(g, (gx, gy, gz), S)
        roue(m, g, "engrenage_" + s, (gx, gy, gz), GR, mat="gold_roue" if REFLETS else "gold")
        m.box(g, "engrenage_centre_" + s, (min(gx, gx + sx * 0.75), gy - 0.6, gz - 0.6), (max(gx, gx + sx * 0.75), gy + 0.6, gz + 0.6), "brass")
    m.bone("seat_0", (0, 26.0, 1.2), S)
    # ------------------------------------------------------------------ cou épais et collier
    fwd = m.offset((0, 0, -1.2))
    fwd.__enter__()
    m.bone("neck", (0, 20.5, -8.5), B)
    N = "neck"
    # cou épais et plumeux d'un seul tenant avec le poitrail : quatre tronçons octogonaux en S, larges à la base et plus
    # fins sous la tête, crème à stries brunes ; plumes en écailles devant et qui débordent sur les côtés
    # (passe 4f) base du cou plus épaisse, qui descend dans le poitrail : un seul volume continu jusqu'au ventre
    neck = ((15.4, 23.2, -15.8, -5.0, 5.4, 2.1, 0, (0, 19.0, -10.0)),
            (22.6, 27.4, -16.0, -8.4, 4.4, 1.9, -9, (0, 22.8, -12.2)),
            (26.8, 30.8, -16.2, -8.6, 4.5, 1.8, -2, (0, 26.8, -12.4)),
            (30.2, 33.8, -16.4, -9.0, 4.2, 1.7, 8, (0, 30.2, -12.7)))
    if COU_HW:  # (1.54, A2i) cou plus fin, haut avancé
        neck = tuple((y0, y1, z0 - (COU_S if i == 3 else 0), z1 - (COU_S if i == 3 else 0), COU_HW[i], min(cc, COU_HW[i] * 0.55), ang,
                      (o[0], o[1], o[2] - (COU_S if i == 3 else 0)))
                     for i, (y0, y1, z0, z1, hw, cc, ang, o) in enumerate(neck))
    for i, (y0, y1, z0, z1, hw, cc, ang, o) in enumerate(neck):
        mat = {"north": "plume_blanche", "all": "plume_blanche" if i < 2 else "feather_head"}
        m.rbox(N, "cou%d" % i, (-hw, y0, z0), (hw, y1, z1), mat, c=cc, axis="y", rot=(ang, 0, 0) if ang else None,
               origin=o if ang else None)
    for r, (yt, zf, xs, ang) in enumerate(((22.0, -15.8, (-2.4, 0.0, 2.4), 0), (26.4, -16.4, (-1.4, 1.4), -9))):
        for k, xc in enumerate(xs):
            m.box(N, "cou_ecaille%d_%d" % (r, k), (xc - 1.2, yt - 2.2, zf - 0.4), (xc + 1.2, yt, zf),
                  "plume_creme" if (r + k) % 2 else "plume_blanche", rot=(24 + ang, 0, 0), origin=(xc, yt, zf))
    for s, sx in (("l", -1), ("r", 1)):
        # mèches sur les côtés du cou, le bas soulevé vers l'extérieur
        mhw = (5.4, 4.3) if not COU_HW else (COU_HW[0], COU_HW[1] - 0.1)
        for k, (yt, hw, z0, z1) in enumerate(((20.8, mhw[0], -14.0, -11.4), (25.6, mhw[1], -14.2, -11.2))):
            m.box(N, "cou_meche_%s%d" % (s, k), (min(sx * hw, sx * (hw + 0.4)), yt - 2.4, z0), (max(sx * hw, sx * (hw + 0.4)), yt, z1),
                  "plume_creme" if k % 2 else "plume_blanche", rot=(0, 0, sx * 22), origin=(sx * hw, yt, (z0 + z1) / 2))
    cw = 5.8 if not COU_HW else COU_HW[0] + 0.4
    m.rbox(N, "collier", (-cw, 21.4, -16.2), (cw, 23.0, -4.6), "goggle_strap", c=min(2.2, cw * 0.5), axis="y")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_boucle_" + s, (min(sx * cw, sx * (cw + 0.5)), 20.9, -12.6), (max(sx * cw, sx * (cw + 0.5)), 23.5, -10.4), "brass")
        m.box(N, "collier_rivet_" + s, (min(sx * (cw + 0.5), sx * (cw + 0.8)), 21.6, -12.0), (max(sx * (cw + 0.5), sx * (cw + 0.8)), 22.8, -11.0),
              "rivet")
    # ------------------------------------------------------------------ grosse tête : bec crochu, lunettes, huppe
    m.bone("head", (0, 32, -12.0), N)
    H = "head"
    hd = m.offset((0, 0, -0.6), pivots=False)
    hd.__enter__()
    # crâne en trapèze (arêtes du haut coupées), bec arrondi, crochet au bout biseauté
    # crâne aux arêtes coupées dessus et dessous (joues biseautées), nuque arrondie qui descend dans le cou
    m.rbox(H, "crane", (-4.2, 31, -16.8), (4.2, 40.7, -8.4), "feather_head", c=2.2, cb=1.4, corners="all")
    m.rbox(H, "nuque", (-3.6, 31.0, -8.4), (3.6, 39.2, -7.0), "feather_head", c=1.3, axis="x", corners="back")
    m.box(H, "gorge", (-3.2, 30.0, -16.0), (3.2, 31, -10), "feather_shade")
    bw = BW_FIN if BEC_FIN else BW
    kx = bw / BW  # largeurs des pièces du bec qui suivent
    bb = 3.2 if not BEC_FIN else bw * BK + 0.6
    m.box(H, "bec_base", (-bb, 33.0, -17.6), (bb, 38.4, -16.4), "beak_dark")
    bk = m.scaled(BK, (0, 35.0, -17.6))
    bk.__enter__()
    # (passe 4d) bec crochu : arête qui s'arrondit vers l'avant puis crochet qui plonge devant le bec inférieur ; (1.53)
    # bec plus gros (échelle BK), plus haut, crochet orange comme le bec et seule sa pointe plus sombre
    if BEC_FIN:
        # (1.54, A2i) bec qui s'effile : deux paliers de plus en plus bas, puis la courbe et le crochet abaissé ; arête
        # claire au milieu du dessus de chaque palier
        cdy = CROCHET_DY / BK
        h0, h1, h2 = BEC_H
        m.rbox(H, "bec", (-bw, 33.4, -19.7), (bw, h0, -17.6), "beak", c=1.7, corners="top", gain=BEC_GAIN)
        m.rbox(H, "bec_mi", (-bw + 0.2, 33.4, -21.8), (bw - 0.2, h1, -19.7), "beak", c=1.5, corners="top", gain=BEC_GAIN)
        m.rbox(H, "bec_courbe", (-bw + 0.4, 32.6, -23.6), (bw - 0.4, h2, -21.8), "beak", c=1.6, axis="x", corners=[(-1, 1)],
               gain=BEC_GAIN)
        m.rbox(H, "bec_crochet", (-1.9 * kx, 30.6 + cdy, -24.6), (1.9 * kx, 34.0 + cdy * 0.5, -22.4), "beak_tip", c=1.0, axis="x",
               corners="bottom", gain=BEC_GAIN)
        m.box(H, "bec_pointe", (-1.2 * kx, 30.0 + cdy, -24.0), (1.2 * kx, 30.7 + cdy, -22.9), "beak_dark")
        for i, (z0, z1, y) in enumerate(((-19.6, -17.7, h0), (-21.7, -19.6, h1))):
            m.box(H, "bec_arete_%d" % i, (-0.45, y, z0), (0.45, y + 0.3, z1), "beak_ridge", gain=BEC_GAIN)
        m.box(H, "bec_arete_2", (-0.4, h2, -23.0), (0.4, h2 + 0.3, -21.7), "beak_ridge", gain=BEC_GAIN)
    else:
        m.rbox(H, "bec", (-BW, 33.4, -21.8), (BW, BT, -17.6), "beak", c=1.7, corners="top")
        m.rbox(H, "bec_courbe", (-BW + 0.4, 32.6, -23.6), (BW - 0.4, BT - 0.4, -21.8), "beak", c=2.3, axis="x", corners=[(-1, 1)])
        m.rbox(H, "bec_crochet", (-1.9, 30.6, -24.6), (1.9, 34.0, -22.4), "beak_tip", c=1.0, axis="x", corners="bottom")
        m.box(H, "bec_pointe", (-1.2, 30.0, -24.0), (1.2, 30.7, -22.9), "beak_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "narine_" + s, (min(sx * (bw - 0.3), sx * (bw - 0.1)), 35.8, -21.0), (max(sx * (bw - 0.3), sx * (bw - 0.1)), 36.6, -19.8),
              "nostril")
    if MACHOIRES:
        # 1.54 (mâchoires) : pivot à la charnière, en haut à l'arrière du bec inférieur (en 1.53, 0,8 px plus bas et en
        # dehors des cubes agrandis du bec : l'arrière se décollait en s'ouvrant) ; commissure sombre de chaque côté sur la
        # charnière, qui couvre le joint jusqu'à 25° ; intérieur du bec rouge sombre (palais, gueule, langue), caché fermé
        m.bone("jaw", m.pivot_cubes((0, 33.0, -17.0)), H)
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "commissure_" + s, (min(sx * (bw - 1.1), sx * (bw + 0.2)), 31.8, -20.4), (max(sx * (bw - 1.1), sx * (bw + 0.2)), 33.6, -16.6),
                  "beak_dark")
        m.box(H, "palais", (-2.2 * kx, 33.15, -22.6), (2.2 * kx, 33.9, -17.8), "flesh_mouth")
    else:
        m.bone("jaw", (0, 32.2, -17.0), H)
    m.box("jaw", "bec_bas", (-bw + 0.4, 31.4, -21.8), (bw - 0.4, 33.4, -17.6), "beak_low", gain=BEC_GAIN)
    m.box("jaw", "bec_bas_base", (-2.8 * kx, 31.2, -18.0), (2.8 * kx, 33.0, -17.0), "beak_dark")
    if MACHOIRES:
        m.box("jaw", "gueule", (-2.0 * kx, 33.2, -21.4), (2.0 * kx, 33.55, -18.0), "flesh_mouth")
        m.box("jaw", "langue", (-0.8 * kx, 33.55, -21.0), (0.8 * kx, 33.8, -18.4), "flesh_tongue")
    bk.__exit__()
    # lunettes : bande de cuir autour de la tête, cadres sombres, verres noirs à reflet, rivets de bronze aux tempes
    m.box(H, "sangle_lunettes", (-4.4, 34.4, -16.0), (4.4, 36.6, -8.2), "goggle_strap")
    m.rbox(H, "sangle_crane", (-4.4, 36.6, -12.8), (4.4, 40.9, -11.4), "goggle_strap", c=2.3, corners="top")
    m.box(H, "sangle_front", (-1.2, 37.8, -17.0), (1.2, 40.9, -16.4), "goggle_strap")
    m.box(H, "sangle_front_dessus", (-1.2, 40.7, -16.4), (1.2, 40.9, -12.8), "goggle_strap")
    for s, sx in (("l", -1), ("r", 1)):
        # (1.53) lunette de laiton bien visible : plaque octogonale plus grande et plus épaisse, et un rebord saillant
        # (quatre barrettes) autour du verre sombre en retrait, comme une coupelle d'aviateur
        def xs_(a, b):
            return min(sx * a, sx * b), max(sx * a, sx * b)
        m.rbox(H, "lunette_" + s, (xs_(4.3, 5.1)[0], 33.6, -16.0), (xs_(4.3, 5.1)[1], 37.6, -12.0), "brass",
               c=1.15, axis="x", corners="all")
        m.box(H, "verre_" + s, (xs_(5.1, 5.25)[0], 34.4, -15.2), (xs_(5.1, 5.25)[1], 36.8, -12.8), "glass")
        if REFLETS:
            # (1.54, A2f) reflet lumineux en haut à l'avant du verre : la nuit, en jeu, le coureur n'avait aucune lueur
            m.box(H, "reflet_verre_" + s, (xs_(5.25, 5.31)[0], 36.0, -15.2), (xs_(5.25, 5.31)[1], 36.8, -14.4), "glow_shine")
        for nm, (y0, y1, z0, z1) in (("haut", (36.8, 37.3, -15.0, -13.0)), ("bas", (33.9, 34.4, -15.0, -13.0)),
                                     ("avant", (34.6, 36.6, -15.7, -15.2)), ("arriere", (34.6, 36.6, -12.8, -12.3))):
            m.box(H, "lunette_bord_%s_%s" % (nm, s), (xs_(5.1, 5.65)[0], y0, z0), (xs_(5.1, 5.65)[1], y1, z1), "brass")
        m.box(H, "tempe_rivet_" + s, (xs_(4.4, 4.9)[0], 34.2, -11.9), (xs_(4.4, 4.9)[1], 36.8, -9.6), "brass")
        m.box(H, "tempe_rivet_coeur_" + s, (xs_(4.9, 5.2)[0], 34.9, -11.3), (xs_(4.9, 5.2)[1], 36.1, -10.2), "iron")
    for s, sx in (("l", -1), ("r", 1)):
        # (passe 4d) joue emplumée blanche sous la lunette, bord extérieur arrondi
        m.rbox(H, "joue_" + s, (min(sx * 3.4, sx * 4.7), 30.6, -16.4), (max(sx * 3.4, sx * 4.7), 33.6, -10.6), "plume_blanche",
               c=0.8, corners=[(sx, 1), (sx, -1)])
    # crête de plumes ébouriffées sur le dessus et l'arrière du crâne : dressées, couchées vers l'arrière, écartées ;
    # (1.51, 2e passe) les trois du dessus plus courtes et plus couchées (elles dépassaient la photo)
    # (passe 4d) plumes plates (lames fines), plus de section carrée
    for nm, (y, z, x, tilt, roll, ln, mt) in (("huppe_c", (40.2, -13.2, 0.0, 58, 0, 3.0, "plume_dark")),
                                              ("huppe_l", (40.0, -11.6, -1.6, 66, -16, 2.8, "feather_head")),
                                              ("huppe_r", (40.0, -11.4, 1.6, 68, 18, 2.8, "plume_dark")),
                                              ("huppe_nuque_l", (38.6, -9.0, -1.2, 76, -12, 3.0, "plume_dark")),
                                              ("huppe_nuque_r", (38.4, -8.8, 1.2, 80, 14, 2.8, "feather_head"))):
        m.box(H, nm, (x - 0.4, y, z - 1.0), (x + 0.4, y + ln, z + 1.0), mt, rot=(tilt, 0, roll), origin=(x, y, z))
        m.box(H, nm + "_bout", (x - 0.3, y + ln, z - 0.7), (x + 0.3, y + ln + 1.2, z + 0.5), "plume_creme",
              rot=(tilt, 0, roll), origin=(x, y, z))
    hd.__exit__()
    fwd.__exit__()
    # ------------------------------------------------------------------ queue en éventail de larges plumes
    back = m.offset((0, 0, 1.0))
    back.__enter__()
    m.bone("tail", (0, 18.6, 10.8), B)
    m.box("tail", "croupion_plumes", (-3.8, 15.6, 10.2), (3.8, 22.2, 13.2), "feather")
    m.box("tail", "sous_caudales", (-3.2, 14.0, 10.6), (3.2, 15.8, 12.8), "feather_shade")
    m.bone("tail_2", (0, 19.2, 12.4), "tail")
    # éventail blanc relevé : sept longues plumes, les deux du bord tournées vers l'extérieur ; (1.51, 2e passe) les deux
    # plus hautes un peu moins dressées (35° et 45°), comme sur la photo
    if not QUEUE_PLUMES:
        feather(m, "tail_2", "plume_q1", (17.8, 12.0), 4, 12.0, -1.5, 1.5, t=2.2, mat="plume_creme", tip="plume")
        feather(m, "tail_2", "plume_q2", (18.8, 12.2), 15, 13.6, -1.8, 1.2, t=2.2, mat="plume_blanche", tip="plume_creme")
        feather(m, "tail_2", "plume_q3", (19.8, 12.4), 27, 14.2, -1.2, 1.8, t=2.2, mat="plume_blanche", tip="plume_creme")
    for s, sx in (("l", -1), ("r", 1)) if not QUEUE_PLUMES else ():
        o = (sx * 1.6, 19.4, 12.4)
        m.box("tail_2", "plume_cote_" + s, (sx * 1.6 - 1.2, 18.3, 12.4), (sx * 1.6 + 1.2, 20.5, 23.6), "plume_blanche",
              rot=(-34, sx * 30, 0), origin=o)
        m.box("tail_2", "plume_cote_bout_" + s, (sx * 1.6 - 0.9, 18.8, 23.6), (sx * 1.6 + 0.9, 20.5, 25.2), "plume_creme",
              rot=(-34, sx * 30, 0), origin=o)
    m.bone("tail_3", (0, 20.4, 12.6), "tail_2")
    if QUEUE_PLUMES:
        for i, (base, alpha, ln, w, th, os_) in enumerate(QUEUE_PLUMES):
            plume_large(m, os_, "plume_q%d" % (i + 1), base, alpha, ln, w, th, "plume_blanche" if i % 2 else "plume_creme",
                        yaw=(-4.0, 4.0)[i % 2])
    else:
        feather(m, "tail_3", "plume_q4", (20.6, 12.4), 35, 13.6, -1.7, 1.3, t=2.2, mat="plume_blanche", tip="plume_creme")
        feather(m, "tail_3", "plume_q5", (21.2, 12.4), 45, 11.0, -1.3, 1.7, t=2.2, mat="plume_creme", tip="plume")
    back.__exit__()
    up.__exit__()
    # ------------------------------------------------------------------ pattes (1.51), dans root : pieds à plat au sol
    # refaites d'après la photo : patte d'oiseau digitigrade. Cuisse emplumée (culotte de plumes) ; jarret marqué juste
    # sous les plumes ; tarse épais penché vers l'avant ; trois longs doigts griffus et un petit doigt arrière.
    # Pivots au centre des articulations : leg_* à la hanche, leg_*_low au jarret (l'équipe des allures y plie la patte).
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 3.8
        L, Lo = "leg_" + s, "leg_" + s + "_low"
        hip, hock = (x, 15.4, -0.7), (x, 8.8, 0.9)
        m.bone(L, hip, "root")
        m.rbox(L, "cuisse_" + s, (x - 2.2, 9.6, -3.0), (x + 2.2, 15.6, 1.9), "feather_leg", c=1.5, axis="y")
        # (1.53) culotte plus volumineuse : un gros bouffant de plumes claires (section octogonale) qui descend jusque
        # sur le jarret, bord du bas en mèches ébouriffées (devant, dehors, derrière) au-dessus du tarse brun écailleux ;
        # son haut reste sous la sacoche et ses flancs sous l'aile quand la patte balance (±35°)
        m.rbox(L, "culotte_" + s, (x - CW, CY0, -3.7), (x + CW, 10.8, 3.7), "feather_light", c=1.8, axis="y")
        for k, (dx, dz, w_, mt, rx, rz) in enumerate(((-sx * 0.9, -3.4, 1.8, "plume_creme", 16, 0),
                                                      (sx * 0.9, -3.2, 1.8, "feather", 14, 0),
                                                      (sx * 2.4, -1.0, 0.0, "plume_creme", 0, 18),
                                                      (sx * 2.4, 1.6, 0.0, "feather", 0, 14),
                                                      (0.0, 3.3, 2.0, "plume", -16, 0))):
            if w_:
                a, b = (x + dx - w_ / 2, CY0 - 1.7, dz - 0.3), (x + dx + w_ / 2, CY0 + 0.6, dz + 0.3)
            else:
                a, b = (x + dx - 0.3, CY0 - 1.7, dz - 0.9), (x + dx + 0.3, CY0 + 0.6, dz + 0.9)
            m.box(L, "culotte_meche%d_%s" % (k, s), a, b, mt, rot=(rx, 0, sx * rz), origin=(x + dx, CY0 + 0.6, dz))
        m.bone(Lo, hock, L)
        # jarret : noeud sombre arrondi juste sous les plumes ; (1.51, 2e passe) plus haut et plus profond, il remplit le
        # pli sous la culotte : pas de fente entre la cuisse et le tarse, au repos comme jarret plié (±45°) ; (1.53) un
        # peu plus profond derrière (3,2), sous le bouffant de la culotte (saut : patte en avant, jarret replié)
        m.rbox(Lo, "jarret_" + s, (x - 2.25, 6.6, -2.3), (x + 2.25, 10.0, 3.2), "skin_leg_dark", c=1.2, axis="x",
               corners="all")
        # tarse épais, penché vers l'avant du jarret jusqu'au pied
        m.rbox(Lo, "tarse_" + s, (x - 2.0, 1.0, -0.9), (x + 2.0, 9.2, 2.9), "skin_leg", c=1.0, axis="y", rot=(11, 0, 0), origin=hock)
        m.rbox(Lo, "cheville_" + s, (x - 2.5, 0.0, -3.0), (x + 2.5, 2.2, 0.8), "skin_leg", c=1.0, axis="y")
        # trois longs doigts (les côtés écartés), bout arrondi dessus, griffe grise crochue au bout
        for i, (dx, yaw) in enumerate(((-1.5, 18 if sx < 0 else 12), (0.0, 0), (1.5, -12 if sx < 0 else -18))):
            tx = x + dx
            o = (tx, 0.7, -1.6)
            m.rbox(Lo, "doigt%d_%s" % (i, s), (tx - 1.1, 0, -6.4), (tx + 1.1, 2.1, -1.6), "skin_leg", c=0.7, corners="top",
                   rot=(0, yaw, 0), origin=o)
            m.rbox(Lo, "griffe%d_%s" % (i, s), (tx - 0.75, 0, -8.0), (tx + 0.75, 1.6, -6.4), "claw", c=1.0, axis="x", corners=[(-1, 1)],
                   rot=(0, yaw, 0), origin=o)
        m.box(Lo, "ergot_" + s, (x - 0.5, 0, 0.6), (x + 0.5, 1.0, 2.4), "skin_leg_dark")
        m.box(Lo, "ergot_griffe_" + s, (x - 0.4, 0, 2.4), (x + 0.4, 0.7, 3.2), "claw")
    return m


# pièces portées serrées sur la peau : elles plient avec la jointure comme le plumage (rendu.flesh_names)
SKIN = ("collier", "sangle_")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=30, el=8, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.0, 2.6],
    "echelle": 1.0,
    "allure": "bipede",
    "vitesse": {"pas": 4.5, "course": 10.5, "acceleration": 4.0, "virage": 8.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.5, "hauteur": 2.8},
    "sons": {"pas": "minecraft:entity.chicken.step", "cri": "minecraft:entity.parrot.ambient",
             "souffle": "minecraft:entity.chicken.ambient", "meca": "minecraft:block.piston.contract"},
}
