"""Traîneau mécanique (#19, équipe V2, 1.50.0) : grands patins d'acier, attelé à deux loups à vapeur.

    python3 tools/montures/V2/traineau_mecanique.py

Image de référence : case 19 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Deux longs patins d'acier gris (skid_l, skid_r) à crosse avant relevée en spatule, liserés d'or ; montants de bois ;
châssis de fer riveté avec pare-chocs avant ; grosse lanterne posée sur le pare-chocs (lantern_0) ; caisson du
mécanisme à engrenages d'or (gear_x_*) portant la chaudière avant couchée (fer sombre cerclé de laiton, fond d'or,
dôme et anse de laiton) ; banquette des deux places (seat_0, seat_1) à joues de fer et or ; caisses à dessus plat
(bois doré à coins de fer et motif d'or), la dernière couverte d'une housse rouge plate à galon d'or et
les flancs de la caisse du bas de bâches rouges à fleuron d'or (cloth_*, des bâches de chargement ajustées aux
caisses, pas des bannières). Attelage (1.53, V2c) : timon court sous le pare-chocs prolongé par une flèche de fer qui
file entre les deux loups jusqu'à la ligne de leur poitrail, palonnier et chaînes de trait en bride (chain_*), le tout
dans l'os shaft ; les deux loups ont leurs places en hitch_0 et hitch_1.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "traineau_mecanique"
# 1.54 (V2j) : gains de teinte par zone {zone: (luma, saturation)}, la moitié de l'écart mesuré entre la photo et le
# jeu par tools/montures/teinte_jeu.py (cap moyen) quand il dépasse 20 %. Mesuré : saturation du corps 1,24 ; patins
# et métal mal calés, laissés.
# 1.54 (V2k) : vérifié sur les captures en jeu 1.54.2 et 1.54.7 (teinte_jeu.py --capture) : saturation du corps 1,30
# en 1.54.2, 1,153 en 1.54.7 (1,16 prévu). Il reste un peu plus de 15 % : la moitié du reste en plus,
# 1,12 × 1,077 = 1,206.
GAINS_JEU = {"corps": (1.0, 1.206)}
# 1.54 (V2l) : revue V1j, par pièce (avant les décors : galons, coins de fer et motifs d'or restent) :
# - housse rouge presque noire en jeu (luma 31,6, sat 0,71 contre 75 et 0,66 sur la photo) : luma ×2,0, sat ×0,93
#   (×2,3 proposé : au-delà de ×1,8 le rouge des tons moyens touche 255, la moyenne ne monte presque plus et la toile
#   devient un aplat ; prévu en jeu 53–65 au lieu de 34–37) ;
# - caisses gris-brun (luma 67–87, sat 0,35–0,37 contre 92 et 0,52) : bois doré luma ×1,15, sat ×1,45 ;
# - verre de la lanterne terne (texels à 122 en moyenne, 160–170 sur les autres véhicules) : carreaux éclaircis dans
#   le décor de la vitre (v2lib, « window_sombre ») ; ses petits bois de fer restent sombres.
TEINTES = [(("housse",), ("cloth", "cloth_flat"), (2.0, 0.93)),
           (("caisse_",), ("wood_l", "wood_lh"), (1.15, 1.45))]


def d_ornement(t, pal="gold"):
    """1.54 (V2n) : ornement d'or de la housse, comme la bannière rouge de la photo (contre-revue A2k : housse à 59 de
    luma en jeu contre 75 ; le rouge, déjà à ×2,0, touche 255). Sur les rabats : frise de dents à degrés posée sur la
    bordure du bas, fleuron au-dessus de la frise ; sur le dessus : semis de losanges en quinconce ; sur un rabat trop
    bas pour la frise (moins de 8 texels) : rangée de petits losanges. L'or couvre 21 % de la housse à l'aire de ses
    faces ornées (rabats des flancs 27 %, rabat arrière 28 %, dessus 17 %, rabat avant 10 %)."""
    w, h = t.w, t.h
    yy, xx = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool)
    if t.face == "up":
        px, py = 10.0, 7.0
        for j in range(int(h // py) + 2):
            for i in range(int(w // px) + 2):
                cx, cy = 3.0 + i * px + (px / 2 if j % 2 else 0), 3.0 + j * py
                m |= (abs(xx - cx) + abs(yy - cy)) <= 2.2
        m[0, :] = m[-1, :] = m[:, 0] = m[:, -1] = False
    elif h >= 8:
        n = max(2, int(round((w - 2) / 8.0)))
        per = (w - 2) / n
        hd = max(3, int(round(h * 0.3)))
        yb = h - 2
        ht = yb - yy
        for k in range(n):
            cx = 1 + per * (k + 0.5) - 0.5
            hw = np.floor((per / 2 - 0.5) * (1 - ht / (hd + 1)) + 0.5)
            m |= (ht >= 0) & (ht <= hd) & (abs(xx - cx) <= hw)
        cy = yb - hd - 3.5  # un texel de rouge entre la pointe de la dent et le fleuron, un sous la bordure
        if cy >= 3:
            m |= (abs(xx - (w - 1) / 2) + abs(yy - cy)) <= 2.1
    else:
        per = 6.5
        n = int((w - 2) // per)
        off = (w - n * per) / 2
        for k in range(n):
            m |= (abs(xx - (off + per * (k + 0.5) - 0.5)) + abs(yy - (h - 1) / 2)) <= 1.2
    t.mask_paint(m, pal, base=0.76)


V.DECALS["ornement"] = d_ornement  # 1.54 (V2n) : après la matière (et son gain de teinte), avant la bordure
# les deux loups à vapeur (A1) côte à côte devant le traîneau : places au sol, au milieu de chaque bête
# 1.52.2 (V2) : places écartées de ±10 à ±15,2 px : à ±10, les deux loups se recouvraient (collerettes, engrenages des
# hanches) ; ±15,2 px laisse 0,6 px entre eux au repos, au pas, au trot, à la pointe, en virage et à l'arrêt
HITCH = [(-15.2, 0.0, -60.0), (15.2, 0.0, -60.0)]
SX = 12.0  # demi-écartement des patins
# 1.50.1 (équipe V2) : arrière du traîneau ramené de z = 34 à 28 px (plus court, comme sur la case) ; le chargement
# monte plus haut à la place (malles empilées, bâche bombée)
ZR = 28.0
# 1.53 (V2) : les loups de 1.52 (pattes plus fortes, queue plus longue) touchent l'avant du traîneau quand ils marchent :
# l'avant recule de AV px (pare-chocs) et de AV_L px (lanterne et caisson du mécanisme) ; les patins commencent en
# PATIN_AV et leur crosse se relève plus raide (CROSSE : segments (longueur, angle)), hors du volume que balaient
# pattes arrière et queues
AV = 2.5
AV_L = 3.5
PATIN_AV = -30.2
CROSSE = ((2.6, 22.0), (2.6, 44.0), (2.6, 66.0), (0.6, 83.6))
# 1.53 (V2d) : crosse un peu plus mince (3,2 -> 3,0 px), dessus au ras du patin (axe à 1,7 px au lieu de 1,6) : son
# dessous recule de 0,2 px ; aux pattes tendues de -35°, le coussinet des pattes arrière des loups venait à 0,51 px du
# troisième segment (marge de 0,6 px). Dernier segment raccourci (1,6 -> 1,5 px) et redressé (84 -> 83,6°) : le bout
# de la crosse et son chapeau restent où ils étaient (reculer la crosse l'enfonçait plus loin dans le pare-chocs quand
# le patin se cabre)
CROSSE_Y, CROSSE_TH = 1.7, 3.0
CROSSE_OR = ((2.0, 22.0), (2.0, 44.0), (2.0, 66.0))
COIN_XI = 14.1
MONTANTS_Z = (-21.0, -2.0, 16.0)
CHAPEAU = (0.6, 1.4, 1.4, 0.8, 0.3, 0.3)  # avant, arrière, dessous, dessus (autour du bout), débord intérieur, extérieur
# 1.53 (V2e) : patin cabré, le chapeau de crosse entrait dans le pare-chocs (1,6 px à +8°) et le pied d'or dans le
# montant arrière (patin piqué). Mesuré sur tout -12°..+12° autour du contact resté au sol (patins.py, mode
# « contact ») : plus rien. Dernier segment de crosse ramené à 0,6 px et sa doublure d'or (4e segment) retirée : le bout
# reste à la même hauteur et le chapeau descend (dessus 9,95 -> 8,25 px) ; chapeau moins long vers l'arrière
# (2,4 -> 1,4 px) pour rester devant le pare-chocs quand la caisse pique. Coin de pare-chocs 0,3 px plus étroit
# (13,8 -> 14,1) et montants avant/arrière rentrés de 1 et 2 px (-22 -> -21, 18 -> 16) : hors de la course du chapeau et
# du talon. La silhouette (volute, chapeau doré, trois montants) ne change pas
# attelage devant le pare-chocs (voir build)
TIMON_Y, TIMON_Z = 9.0, -38.0
PAL_X, PAL_Y, PAL_Z = 6.0, 8.0, -36.6
# 1.53 (V2c) : flèche du timon prolongée entre les deux loups jusqu'à la ligne de leur poitrail (z = -75,6 px) : tige
# de fer fine (demi-largeur FL_HW, épaisseur FL_TH), basse (FL_Y) sous les ventres jusqu'à FL_ZA, puis qui remonte
# jusqu'à son bout FL_TIP (y, z), entre les avant-bras ; chaînes de trait (bride) de l'œil avant du palonnier jusqu'à un
# anneau de la flèche en BRIDE_Z. Basse parce qu'en virage serré les engrenages de flanc des loups viennent presque au
# milieu (ils tournent à l'opposé du timon, qui ne suit qu'à moitié), et plus encore quand les loups sont plus bas que le
# traîneau ; l'anneau en BRIDE_Z garde les chaînes loin des pattes arrière
FL_HW, FL_TH, FL_Y, FL_ZA = 0.7, 1.2, 7.9, -58.0
FL_TIP = (13.9, -75.2)
BRIDE_Z, BRIDE_SAG, BRIDE_N = -41.0, 1.0, 7


def skid(root, side):
    sx = -1 if side == "l" else 1
    x = sx * SX
    g = root.group("skid_" + side, (x, 2.0, 0.0))
    x0, x1 = x - 1.7, x + 1.7
    face = "west" if sx < 0 else "east"
    # 1.51 (V2, passe 2) : patins à crosse comme la photo : barre d'acier plate, pointe avant relevée en spatule
    # (quatre segments de 12 à 64°) coiffée d'un chapeau plat qui revient vers l'arrière (la crosse), liseré d'or
    # qui suit la courbe ; talon arrière relevé en deux segments
    g.box("patin", (x0, 0.0, PATIN_AV - 0.4), (x1, 3.2, ZR - 3.0), {"*": "steel", face: "steel_plain+border"})
    g.box("patin_or", (x0 - 0.2, 3.2, PATIN_AV - 0.2), (x1 + 0.2, 4.4, ZR - 5.0), "gold")
    # 1.53 (V2e) : un segment sur deux (le premier compris) 0,06 px plus étroit : ses flancs étaient ceux du patin et
    # des segments voisins (scintillement sur le côté de la crosse)
    end = V.chain_segments(g, "crosse", (x, CROSSE_Y, PATIN_AV), CROSSE, 3.4, CROSSE_TH, "steel", stagger=0.06)
    V.chain_segments(g, "crosse_or", (x, 3.7, PATIN_AV - 0.2), CROSSE_OR, 3.8, 1.0, "gold", stagger=0.06)
    ey, ez = end[1], end[2]
    ca, cr, cb, ch, ci, ce = CHAPEAU
    xi, xe = (x1 + ci, x0 - ce) if sx < 0 else (x0 - ci, x1 + ce)
    g.box("crosse_chapeau", (min(xi, xe), ey - cb, ez - ca), (max(xi, xe), ey + ch, ez + cr),
          {"*": "steel_plain", "north": "gold", "up": "steel_plain"})
    # talon arrière relevé
    # 1.53 (V2e) : talon 0,06 px plus étroit que le patin et que son bout (flancs confondus)
    g.box("talon", (x0 + 0.03, 0.0, ZR - 3.0), (x1 - 0.03, 3.2, ZR + 1.0), "steel", rot=(-25, 0, 0), origin=(x, 1.6, ZR - 3.0))
    g.box("talon_bout", (x0, 1.0, ZR + 0.4), (x1, 4.2, ZR + 3.0), "steel", rot=(-50, 0, 0), origin=(x, 2.6, ZR + 0.6))
    g.box("talon_or", (x0 - 0.2, 3.0, ZR - 0.6), (x1 + 0.2, 4.6, ZR + 1.6), "gold")
    return g


def build():
    m = V.Model(ID, tex=512, density=2.0)
    m.gains_jeu = GAINS_JEU  # 1.54 (V2j)
    m.teintes = TEINTES  # 1.54 (V2l)
    root = m.root
    body = root.group("body", (0, 10, 0))

    # ------------------------------------------------------------ patins
    skid(root, "l")
    skid(root, "r")

    # ------------------------------------------------------------ montants et traverses
    for z in MONTANTS_Z:
        for sx in (-1, 1):
            x = sx * SX
            body.box("montant", (x - 1.4, 4.6, z - 1.4), (x + 1.4, 12.0, z + 1.4), "beam")
            body.box("montant_or", (x - 1.6, 7.0, z - 1.6), (x + 1.6, 8.2, z + 1.6), "gold")
            body.box("montant_pied", (x - 1.9, 4.65, z - 1.9), (x + 1.9, 5.4, z + 1.9), "iron_plain")
        body.box("traverse", (-10.6, 9.0, z - 1.0), (10.6, 11.0, z + 1.0), "iron")

    # ------------------------------------------------------------ châssis et pare-chocs
    # 1.50.3 : châssis et pare-chocs aux arêtes longues arrondies
    V.rounded_bar(body, "chassis", (-14.5, 12.0, -26.0), (14.5, 17.0, ZR), 1.2,
                  {"*": "iron_d", "west": "iron_dr", "east": "iron_dr"}, edge="iron_dr", axis="z")
    # arrière du châssis relevé en biseau (la caisse du bas n'est plus un bloc droit)
    body.box("chassis_queue", (-14.0, 12.0, ZR - 2.0), (14.0, 16.0, ZR + 5.0), {"*": "iron_d", "up": "wood_dv"},
             rot=(-30, 0, 0), origin=(0, 14.0, ZR - 1.0))
    for sx in (-1, 1):
        xa, xb = (-14.9, -14.5) if sx < 0 else (14.5, 14.9)
        body.box("chassis_or", (xa, 14.4, -25.6), (xb, 15.4, ZR - 0.4), "gold")
        for k in range(7):
            z = -22.0 + k * 7.6
            body.box("chassis_clou_%d" % k, (xa - 0.3 if sx < 0 else xa, 13.2, z), (xb if sx < 0 else xb + 0.3, 14.4, z + 1.2), "brass")
    V.rounded_bar(body, "pare_chocs", (-15.0, 10.5, -36.0 + AV), (15.0, 16.0, -26.0), 1.4,
                  {"*": "iron_d", "north": "wood_d+bands", "west": "wood_d+bands", "east": "wood_d+bands"}, edge="wood_d",
                  axis="x")
    # 1.53 (V2d) : planche du dessus en trois morceaux : au milieu jusqu'au bord avant ; aux deux bouts (|x| > 13,9), elle
    # ne commence qu'en z = -31,4 (un peu plus basse, pas de faces coplanaires) : la queue relevée de 30° des loups
    # passe au-dessus des coins avant du pare-chocs, à 0,6 px au moins de la planche
    body.box("pare_chocs_dessus", (-13.9, 16.0, -36.4 + AV), (13.9, 17.0, -26.0), "wood_dv")
    for sx in (-1, 1):
        xa, xb = (-15.4, -13.9) if sx < 0 else (13.9, 15.4)
        body.box("pare_chocs_dessus_bout", (xa, 16.0, -31.4), (xb, 16.9, -26.0), "wood_dv")
    for sx in (-1, 1):
        body.box("pare_chocs_coin", (COIN_XI if sx > 0 else -16.2, 10.2, -37.0 + AV),
                 (16.2 if sx > 0 else -COIN_XI, 16.4, -34.6 + AV), "iron_plain")

    # ------------------------------------------------------------ lanterne posée sur le pare-chocs
    # 1.53 (V2) : lanterne plus à gauche, au bout d'une potence plus longue (le chapeau ne touche plus la chaudière, la
    # lanterne se balance de côté sans heurter la potence) ; socle plus mince (jour sous la lanterne)
    LX = -11.4
    body.box("lanterne_socle", (-15.6, 17.0, -35.0 + AV_L), (-4.0, 17.8, -26.0 + AV_L), "brass")
    body.box("lanterne_potence", (-2.2, 17.0, -31.2 + AV_L), (-1.0, 34.4, -30.0 + AV_L), "iron")
    body.box("lanterne_potence_pied", (-3.0, 17.0, -32.0 + AV_L), (-0.2, 18.2, -29.2 + AV_L), "brass")
    body.box("lanterne_bras", (LX - 0.6, 33.4, -31.2 + AV_L), (-2.2, 34.4, -30.0 + AV_L), "iron")
    # 1.53 (V2b) : chapeau, socle et petits bois de fer sombre (la lanterne de la photo n'a pas de laiton)
    # 1.53 (V2d) : socle de la lanterne sans débord vers l'avant (0,2 px en retrait des montants) : la queue relevée
    # du loup de gauche passe sous le coin avant gauche de la lanterne
    # 1.54 (V2f) : et en retrait de 0,35 px vers l'arrière (il couvre encore le bas du verre) : il entrait de 0,2 px
    # dans l'arête avant gauche du caisson du mécanisme, il en reste à 0,55 px. La lanterne reste un os lantern_ (pas
    # de pendule swing_) : elle pend entre le caisson, la potence et la plaque, et au bout du cône de 25° elle
    # entrerait de 5,4 px dans le caisson
    V.lantern(body, "0", (LX, 33.4, -30.6 + AV_L), size=8.6, height=13.2, frame="iron_d", cap="iron", hang=1.4, glow="0",
             win="window_sombre", socle_av=-0.2, socle_ar=-0.35)

    # ------------------------------------------------------------ caisson du mécanisme et chaudière avant
    # 1.51 (V2, passe 2) : caisson abaissé (dessus à 30,5 px) et chaudière couchée le long de Z posée dessus, comme
    # sur la photo : fût de fer sombre cerclé de laiton, fond d'or à l'avant, dôme de vapeur et anse de laiton
    V.crate(body, "mecanisme", (-12.0, 17.0, -26.0 + AV_L), (12.0, 30.5, -13.0),
            {"*": "iron_d", "west": "wood_d+crate_iron", "east": "wood_d+crate_iron", "north": "wood_d+crate_iron",
             "up": "wood_lh"}, b=1.2, top=True, edge="iron_plain")
    body.box("mecanisme_bord", (-12.4, 28.6, -25.5 + AV_L), (12.4, 29.6, -12.6), "gold")
    CX, CY, CR = -2.0, 36.0, 4.6
    V.octo_z(body, "chaudiere", -25.0, -10.4, CX, CY, CR, "iron_d", n=8)
    V.octo_z(body, "chaudiere_fond", -25.5, -24.6, CX, CY, CR - 0.9, "gold", n=4)
    body.box("chaudiere_bouchon", (CX - 1.2, CY - 1.2, -26.3), (CX + 1.2, CY + 1.2, -25.4), "brass")
    for k, z in enumerate((-23.4, -18.2, -13.0)):
        V.octo_z(body, "chaudiere_cercle_%d" % k, z, z + 1.5, CX, CY, CR + 0.35, "brass", n=4)
    for k, z in enumerate((-23.6 + AV_L - 0.5, -14.6)):
        body.box("chaudiere_berceau_%d" % k, (CX - 4.2, 30.5, z - 1.0), (CX + 4.2, 32.6, z + 1.0), "iron")
    V.octo4_y(body, "dome", 40.2, 43.2, CX, -17.4, 2.5, "brass")
    body.box("dome_chapeau", (CX - 1.8, 43.2, -19.2), (CX + 1.8, 44.2, -15.6), "gold")
    for k, dx in enumerate((-2.4, 2.4)):
        body.box("anse_pied_%d" % k, (CX + dx - 0.7, 40.2, -24.2), (CX + dx + 0.7, 45.0, -22.8), "brass")
    body.box("anse", (CX - 3.1, 45.0, -24.2), (CX + 3.1, 46.6, -22.8), "brass")
    V.gear_x(body, "0", (-12.9, 24.5, -19.5 + AV_L / 2), 4.6, 1.6, mat="gold", teeth=8)
    V.gear_x(body, "1", (12.9, 24.5, -19.5 + AV_L / 2), 4.6, 1.6, mat="gold", teeth=8)
    # petit piston de régulateur sur la boîte à vapeur, à droite de la chaudière
    body.box("boite_vapeur", (3.8, 30.5, -21.6), (8.2, 36.0, -17.4), {"*": "iron", "up": "iron_plain"})
    body.box("tuyau_vapeur", (2.4, 37.0, -20.1), (4.2, 38.4, -18.9), "brass")
    pst = body.group("piston_0", (6.0, 36.0, -19.5))
    pst.box("tige", (5.4, 36.0, -20.1), (6.6, 40.0, -18.9), "steel_plain")
    pst.box("tete", (4.6, 40.0, -20.9), (7.4, 41.4, -18.1), "brass")
    body.box("cylindre", (4.2, 36.0, -21.3), (7.8, 37.6, -17.7), "copper")
    # tuyau de laiton le long du flanc gauche
    body.box("tuyau", (-13.2, 29.2, -13.0), (-12.0, 30.4, 6.0), "brass")
    body.box("tuyau_coude", (-13.4, 26.0, -13.6), (-12.1, 30.6, -12.0), "brass")

    # ------------------------------------------------------------ banquette des deux places
    body.box("plancher", (-12.0, 17.0, -13.0), (12.0, 17.6, 6.0), "wood_h")
    V.crate(body, "banquette", (-11.0, 17.6, -7.0), (11.0, 23.0, 3.0), {"*": "wood_d", "up": "leather", "north": "wood_d+border"},
            b=1.0, edge="gold")
    body.box("dossier", (-11.0, 23.0, 3.0), (11.0, 31.0, 5.6), {"*": "wood_d", "north": "leather"})
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-14.0, -12.0) if sx < 0 else (12.0, 14.0)
        # 1.51 (V2, passe 2) : panneaux rouges et or
        # 1.53 (V2b) : fer et or comme sur la photo en gros plan (le rouge n'y est que sur la housse et les bâches)
        body.box("joue", (x0, 17.0, -13.0), (x1, 28.0, 6.0), {"*": "iron_d", face: "iron_plain+border+gear_s"})
        body.box("joue_bord", (x0 - 0.2, 28.0, -13.2), (x1 + 0.2, 29.2, 6.2), "gold")

    # ------------------------------------------------------------ chargement : caisses dorées à coins de fer
    # 1.50.1 : trois caisses de hauteurs et de largeurs différentes en bas (silhouette moins rectangulaire), malle à
    # couvercle bombé devant, pile haute sous une bâche bombée derrière
    # 1.50.2 : caisses biseautées (arêtes abattues à 45° en fer ou en or), bas de caisse étagé devant et derrière
    V.crate(body, "caisse_bas_0", (-12.6, 17.0, 6.0), (12.6, 28.6, 14.0),
            {"*": "wood_l", "west": "iron_plain+crate+motif", "east": "iron_plain+crate+motif", "north": "wood_l+crate_iron"},
            b=1.0, top=True, plinth="wood_dv", edge="iron_plain")
    V.crate(body, "caisse_bas_1", (-13.4, 17.0, 14.0), (13.4, 30.6, 21.6),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "up": "wood_lh"}, b=1.0, edge="iron_plain")
    V.crate(body, "caisse_bas_2", (-12.8, 17.0, 21.6), (12.8, 29.6, ZR),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "south": "wood_l+crate_iron+motif"},
            b=1.0, top=True, plinth="wood_dv", edge="iron_plain")
    body.box("caisse_bas_biseau", (-12.4, 26.0, ZR - 3.2), (12.4, 29.4, ZR + 0.6), {"*": "wood_l", "up": "gold"},
             rot=(-45, 0, 0), origin=(0, 29.6, ZR))
    # 1.51 (V2, passe 2) : plus de malle à couvercle bombé ni de bâche en voûte : deux caisses à dessus plat (panneaux
    # rouges à liseré et motif d'or devant, caisse dorée à coins de fer derrière) et, sur la dernière, une housse rouge
    # plate à galon d'or dont les rabats pendent sur les flancs (cloth_0, pivot du contrat)
    # 1.53 (V2b) : la caisse haute avant passe du rouge au bois doré à coins de fer et motif d'or (photo en gros plan)
    V.crate(body, "caisse_haut_0", (-12.0, 28.6, 6.6), (12.0, 40.4, 15.8),
            {"*": "wood_l", "west": "wood_l+crate_iron+motif", "east": "wood_l+crate_iron+motif",
             "north": "wood_l+crate_iron+motif", "up": "wood_lh"}, b=1.0, top=True, edge="iron_plain")
    V.crate(body, "caisse_haut_1", (-13.0, 30.6, 15.8), (13.0, 42.0, ZR),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "north": "wood_l+crate_iron",
             "south": "wood_l+crate_iron+motif"}, b=1.0, top=False, edge="gold")
    V.crate(body, "caisse_sommet", (-8.6, 40.4, 7.6), (8.6, 44.6, 14.8),
            {"*": "wood_l", "west": "wood_l+bands_gold", "east": "wood_l+bands_gold", "north": "wood_l+bands_gold",
             "up": "wood_lh"}, b=0.8, top=True, edge="iron_plain")

    top = body.group("cloth_0", (0, 41.6, 26.0))
    BZ0, BZ1 = 15.2, ZR + 0.6
    top.box("housse", (-13.4, 42.0, BZ0), (13.4, 43.8, BZ1), {"*": "cloth", "up": "cloth_flat", "down": "cloth_flat"})
    # 1.54 (V2n) : ornement d'or (d_ornement) sur le dessus et sur la face vue de chaque rabat, sous la bordure
    top.box("housse_dessus", (-12.2, 43.8, BZ0 + 1.0), (12.2, 44.6, BZ1 - 1.0),
            {"*": "cloth_flat", "up": "cloth_flat+ornement"})
    glands = []
    for sx in (-1, 1):
        x0, x1 = (-14.0, -13.4) if sx < 0 else (13.4, 14.0)
        fc = "west" if sx < 0 else "east"
        top.box("housse_rabat", (x0, 36.6, BZ0 + 0.2), (x1, 43.8, BZ1 - 0.2),
                {"*": "cloth", fc: "cloth+ornement+border"})
        top.box("housse_galon", (x0 - 0.15 if sx < 0 else x0 + 0.1, 36.0, BZ0), (x1 - 0.1 if sx < 0 else x1 + 0.15, 36.8, BZ1),
                "gold")
        # 1.54 (V2f) : chaque gland pend dans un pendule swing_<n>, accroché au milieu du dessous du galon. Côté
        # caisse, il s'arrête 0,3 px avant le bord du rabat (il débordait de 0,2 px, à 0,2 px de la caisse), et il
        # descend de 1,2 px au lieu de 1,4 : au bout du cône de 25°, son coin frôle la caisse au lieu d'y entrer de 0,3 px
        ga, gb = (x0 - 0.2, x1 - 0.3) if sx < 0 else (x0 + 0.3, x1 + 0.2)
        for nm, za, zb in (("housse_gland", BZ0 + 0.6, BZ0 + 1.8), ("housse_gland_ar", BZ1 - 1.8, BZ1 - 0.6)):
            sw = top.group("swing_%d" % len(glands), ((x0 + x1) / 2, 36.0, (za + zb) / 2))
            glands.append(sw)
            sw.box(nm, (ga, 34.8, za), (gb, 36.0, zb), "gold")
    top.box("housse_rabat_ar", (-13.0, 38.4, BZ1), (13.0, 43.8, BZ1 + 0.6),
            {"*": "cloth", "south": "cloth+ornement+border"})
    top.box("housse_rabat_av", (-13.0, 41.0, BZ0 - 0.6), (13.0, 43.8, BZ0),
            {"*": "cloth", "north": "cloth+ornement+border"})
    top.box("housse_galon_haut", (-13.6, 43.6, BZ0 - 0.2), (13.6, 44.0, BZ1 + 0.2), "gold")
    for sx, nm in ((-1, "cloth_1"), (1, "cloth_2")):
        x0, x1 = (-14.0, -13.4) if sx < 0 else (13.4, 14.0)
        face = "west" if sx < 0 else "east"
        side = body.group(nm, (x0 + 0.3, 30.0, 26.5))
        side.box("bache_flanc", (x0, 18.0, 14.6), (x1, 30.0, 21.0), {"*": "cloth", face: "cloth_flat+tarp"})
        side.box("bache_galon", (x0 - 0.1 if sx < 0 else x0 + 0.05, 29.0, 14.2), (x1 - 0.05 if sx < 0 else x1 + 0.1, 30.4, 21.4), "gold")
        xe0, xe1 = (x0 - 0.25, x0 + 0.05) if sx < 0 else (x1 - 0.05, x1 + 0.25)
        for z0 in (14.2, 20.4):
            side.box("bache_montant", (xe0, 17.8, z0), (xe1, 29.0, z0 + 1.0), "gold")
        side.box("bache_medaillon", (xe0 - 0.2 if sx < 0 else xe0, 22.4, 15.9), (xe1 if sx < 0 else xe1 + 0.2, 26.8, 19.7),
                 {"*": "gold", face: "gold+gear_s"})
        for k in range(4):
            z = 15.0 + k * 1.5
            side.box("frange_%d" % k, (x0, 16.4 + 0.5 * (k % 2), z), (x1, 18.0, z + 0.9), "gold")

    # ------------------------------------------------------------ frein arrière
    body.box("frein_axe", (6.0, 12.2, ZR + 2.6), (8.0, 14.0, ZR + 4.6), "iron")
    body.box("frein_levier", (6.4, 14.0, ZR + 2.6), (7.6, 22.0, ZR + 3.8), "iron_plain", rot=(-15, 0, 0),
             origin=(7.0, 14.0, ZR + 3.2))
    body.box("frein_poignee", (5.8, 21.0, ZR + 4.0), (8.2, 23.0, ZR + 6.0), "brass")

    # ------------------------------------------------------------ timon, palonnier, joug et chaînes jusqu'aux loups
    # 1.53 (V2) : plus de timon ni de joug entre les loups : les deux loups (pattes et queues plus fortes) se touchent
    # presque et tournent chacun sur place en virage, le timon ne suivrait qu'à moitié ; il n'y a de place libre que
    # juste devant le pare-chocs. Palonnier court sous le pare-chocs, crochets et chaînes de trait repliées
    # 1.53 (V2c) : le timon s'arrêtait 2,3 blocs avant le poitrail des loups. Sa flèche, une tige de fer fine tenue par
    # la bague du timon, file maintenant entre eux, sous leurs ventres puis entre leurs avant-bras, jusqu'à la ligne du
    # poitrail ; les chaînes de trait vont du bout du palonnier à l'anneau de la flèche. Tout reste dans l'os shaft,
    # celui que le jeu fait pivoter vers le poitrail moyen des bêtes (pivot inchangé)
    sh = body.group("shaft", (0, 11.0, -36.0 + AV))
    h2 = FL_TH / 2
    sh.box("timon", (-1.2, TIMON_Y, TIMON_Z), (1.2, TIMON_Y + 2.2, -30.0), "beam_d")
    sh.box("timon_bague", (-1.6, FL_Y - h2 - 0.3, TIMON_Z - 1.2), (1.6, TIMON_Y + 2.6, TIMON_Z + 0.2), "brass")
    sh.box("fleche", (-FL_HW, FL_Y - h2, FL_ZA - 0.6), (FL_HW, FL_Y + h2, TIMON_Z + 0.6), "iron")
    ty, tz = FL_TIP
    L = math.hypot(ty - FL_Y, tz - FL_ZA)
    ang = math.degrees(math.atan2(ty - FL_Y, FL_ZA - tz))
    # 1.53 (V2e) : 0,06 px plus étroite que la flèche (flancs confondus là où elles se chevauchent)
    sh.box("fleche_avant", (-FL_HW + 0.03, FL_Y - h2, FL_ZA - L), (FL_HW - 0.03, FL_Y + h2, FL_ZA + 0.4), "iron",
           rot=(ang, 0, 0), origin=(0, FL_Y, FL_ZA))
    sh.box("fleche_bout", (-FL_HW - 0.2, FL_Y - h2 - 0.3, FL_ZA - L - 0.8), (FL_HW + 0.2, FL_Y + h2 + 0.3, FL_ZA - L + 1.0),
           "brass", rot=(ang, 0, 0), origin=(0, FL_Y, FL_ZA))
    sh.box("fleche_anneau", (-FL_HW - 0.3, FL_Y - h2 - 0.3, BRIDE_Z - 0.6), (FL_HW + 0.3, FL_Y + h2 + 0.3, BRIDE_Z + 0.6), "brass")
    sh.box("palonnier", (-PAL_X, PAL_Y, PAL_Z), (PAL_X, PAL_Y + 1.6, PAL_Z + 2.0), "iron")
    for sx in (-1, 1):
        sh.box("palonnier_bout", (sx * PAL_X - 1.0 if sx > 0 else -PAL_X - 1.0, PAL_Y - 0.4, PAL_Z - 0.4),
               (PAL_X + 1.0 if sx > 0 else -PAL_X + 1.0, PAL_Y + 2.0, PAL_Z + 2.4), "brass")
    # chaînes de trait : de l'œil avant du bout du palonnier à l'anneau de la flèche, en bride
    for k, sx in enumerate((-1, 1)):
        V.garland(sh, str(k), (sx * (PAL_X - 0.4), PAL_Y + 0.4, PAL_Z - 0.9), (sx * (FL_HW + 0.9), FL_Y, BRIDE_Z + 0.2),
                  BRIDE_SAG, n=BRIDE_N, mat="iron_plain", size=1.2, bead="steel")
    for i, h in enumerate(HITCH):
        root.marker("hitch_%d" % i, h)

    # ------------------------------------------------------------ places
    body.marker("seat_0", (-5.0, 23.0, -2.0))
    body.marker("seat_1", (5.0, 23.0, -2.0))
    return m


FICHE = {
    "id": ID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.0, 2.8],
    "echelle": 1.0,
    "allure": "patins",
    "vitesse": {"pas": 4.0, "course": 9.0, "acceleration": 2.5, "virage": 4.5, "recul": 1.5},
    "pas_hauteur": 0.6,
    "places": 2,
    "camera": {"distance": 8.0, "hauteur": 3.0},
    "sons": {
        "pas": "minecraft:block.snow.step",
        "cri": "medievalships:vehicle.caravan.grelots",
        "souffle": "medievalships:vehicle.steam.hiss",
        "meca": "medievalships:vehicle.steam.gears_loop",
    },
    "attelage": {"animal": "loup_vapeur", "nombre": 2,
                 "positions": [[round(h[0] / 16, 4), round(h[1] / 16, 4), round(h[2] / 16, 4)] for h in HITCH]},
    "terrain": {"neige": 1.0, "glace": 1.0, "ailleurs": 0.4},
}

VUE = dict(az=34, dist=12.0, eye_h=2.5, look_h=1.3, fov=32, mid_h=1.4, center=(0, 0, 0.0))
POSE = {}
POSES_EXTREMES = [
    # 1.53 (V2) : timon braqué de la moitié de l'articulation des loups (15° au plus), comme dans le jeu
    ("timon braqué (7,5°), patins en tangage sur une bosse", {"shaft": (0, 7.5, 0), "skid_l": (8, 0, 0),
                                                              "skid_r": (-6, 0, 0)}),
    # 1.53 (V2c) : le jeu relève ou abaisse le timon vers le poitrail moyen des loups (6,5° pour 0,3 bloc de dénivelé
    # avec la flèche longue), en plus du braquage
    ("timon relevé (6,5°) et braqué (7,5°)", {"shaft": (6.5, 7.5, 0)}),
    ("timon abaissé (-6,5°) et braqué (-7,5°)", {"shaft": (-6.5, -7.5, 0)}),
    # 1.53 (V2) : bornes du jeu (MontureRig) : lanterne 18° de côté au plus (virage 15° + balancement), 25° d'avant en
    # arrière ; chaînes 11° au plus
    ("lanterne vers la chaudière (18°) et chaînes (11°)", {"lantern_0": (0, 0, 18), "chain_0": (11, 0, 11),
                                                          "chain_1": (11, 0, -11)}),
    ("lanterne vers le dehors (-18°) et chaînes (-11°)", {"lantern_0": (0, 0, -18), "chain_0": (-11, 0, -11),
                                                         "chain_1": (-11, 0, 11)}),
    ("lanterne rejetée vers l'avant (25°)", {"lantern_0": (25, 0, 0)}),
    ("lanterne rejetée vers l'arrière (-25°)", {"lantern_0": (-25, 0, 0)}),
    ("bâche soulevée, piston sorti", {"cloth_0": (8, 0, 0), "cloth_1": (0, 0, -14), "cloth_2": (0, 0, 14)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
