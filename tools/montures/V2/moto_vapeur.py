"""Moto à vapeur (#17, équipe V2, 1.50.0) : deux roues, phare, échappements de cuivre, selle de cuir rouge à dossier.

    python3 tools/montures/V2/moto_vapeur.py

Image de référence : case 17 de la planche des véhicules. Avant vers -Z, gauche vers -X.
De l'avant vers l'arrière : grosse roue avant à bandage noir, jante et rayons dorés, fourche (fork, qui porte la
roue, le phare et le garde-boue), guidon de laiton (handlebar), cadre en tubes de laiton (1.51, passe 2), réservoir à
engrenage d'or, bloc moteur à pistons, chaudière basse, échappement de laiton le long du flanc, selle rouge et haut dossier, malle arrière cerclée
d'or, échappement vertical de cuivre en équerre, roue arrière et son garde-boue.

Tout est dans body (la moto s'incline d'un bloc). fork et handlebar sont frères : chacun braque autour d'un axe
vertical ; celui de la fourche passe par le moyeu avant, la roue tourne donc sur place.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "moto_vapeur"
# 1.54 (V2j) : gains de teinte par zone {zone: (luma, saturation)}, la moitié de l'écart mesuré entre la photo et le
# jeu par tools/montures/teinte_jeu.py (cap moyen) quand il dépasse 20 %. Mesuré : saturation : corps 1,42, selle
# 0,78, métal 1,77.
# 1.54 (V2k) : vérifié sur les captures en jeu 1.54.2 et 1.54.7 (teinte_jeu.py --capture), saturation : corps 1,33 ->
# 1,05, selle 0,83 -> 0,92, métal 1,89 -> 1,30. Le métal garde plus de 15 % : la moitié du reste en plus,
# 1,385 × 1,148 = 1,59. Corps et selle restent sous 15 % : inchangés.
GAINS_JEU = {"corps": (1.0, 1.21), "selle": (1.0, 0.89), "metal": (1.0, 1.59)}


def build():
    m = V.Model(ID, tex=256, density=2.0)
    m.gains_jeu = GAINS_JEU  # 1.54 (V2j)
    root = m.root
    body = root.group("body", (0, 8, 0))

    # ------------------------------------------------------------ fourche, roue avant, phare
    FZ = -19.0   # moyeu avant (1.50.1 : empattement allongé, la moto fine et longue de la case)
    FY = 8.55
    fork = body.group("fork", (0, 20, FZ))
    # 1.51 (V2) : bandages plus épais, cercle de laiton sous le bandage et moyeu plus gros (case 17) ; pas de boulons
    # autour du moyeu, qui passeraient dans les fourreaux de la fourche en tournant
    # 1.51 (V2, passe 2) : jante d'or large sous le bandage noir, rayons d'or plus gros
    # 1.53 (V2b) : jantes de fer sombre sous le bandage (la photo en gros plan montre des roues sombres, rayons et
    # moyeu d'or) ; même chose à l'arrière
    # 1.53 (V2d) : roues de la photo : jante de fer très épaisse à huit gros crampons, rayons d'or épais, platine
    # d'or dentée en engrenage, chapeau de fer et boulon. Devant, la platine reste entre les faces de la roue : les
    # fourreaux de la fourche descendent jusqu'au moyeu (span = 8,5 - 0,6 x 2,8 : rayon lu par le jeu inchangé)
    V.wheel_lug(fork, "front", (0, FY, FZ), 8.5, 3.4, 6.82, lugs=8, rim_th=3.3, recess=0.7, spoke_w=1.6, spoke_t=1.0,
                hub_r=1.6, hub_x=0.3, plate="gold", plate_s=6.0, plate_x=-0.1, teeth=8, cap="iron", cap_s=2.2,
                cap_x=0.6, bolt="steel", bolt_s=1.0, bolt_x=1.4)
    # fourche fine et longue : deux tubes dorés inclinés du moyeu jusqu'au té, sous la colonne de direction
    for sx in (-1, 1):
        # 1.51 (V2, passe 2) : fourche de gros tubes de laiton (case 17)
        x = sx * 2.9
        # 1.50.3 : tubes à section octogonale (un carré et le même roulé de 45° autour de l'axe du tube)
        V.octo_seg(fork, "tube", (x, FY - 1.0, FZ), 20.2, 0.9, (14, 0, 0), "gold")
        fork.box("fourreau", (x - 1.1, FY - 1.2, FZ - 1.1), (x + 1.1, FY + 4.4, FZ + 1.1), "brass",
                 rot=(14, 0, 0), origin=(x, FY, FZ))
        # 1.53 (V2e) : collier de 1,2 px (1,15 : son dos à 0,008 px de celui du tube, scintillement)
        fork.box("collier", (x - 1.2, FY + 11.0, FZ - 1.2), (x + 1.2, FY + 12.2, FZ + 1.2), "brass",
                 rot=(14, 0, 0), origin=(x, FY, FZ))
    fork.box("te_bas", (-4.1, FY + 16.0, FZ + 2.8), (4.1, FY + 17.2, FZ + 5.6), "gold")
    fork.box("te_haut", (-3.86, FY + 18.0, FZ + 3.2), (3.86, FY + 19.2, FZ + 6.0), "gold")  # 1.53 (V2e) : 3,86 (tubes en 3,8)
    fork.box("colonne", (-1.0, FY + 17.2, FZ + 3.6), (1.0, FY + 20.6, FZ + 5.4), "iron_plain")
    # garde-boue avant (arc de fer au-dessus de la roue)
    # 1.50.2 : garde-boue en sept tronçons de 14° (arc plus rond)
    for k, a in enumerate(range(-56, 29, 14)):
        e = 0.2 * (k % 2)
        fork.box("garde_boue_%d" % k, (-2.9 + e, FY + 9.6, FZ - 1.45), (2.9 - e, FY + 10.8, FZ + 1.45),
                 "iron" if k % 2 else "iron_plain", rot=(a, 0, 0), origin=(0, FY, FZ))
    # 1.53 (V2b) : sur l'avant de la roue, le gros bloc de fer sombre de la photo (du moyeu jusque sous le phare) :
    # quatre tronçons épais par-dessus le garde-boue, plus larges que le bandage
    for k, a in enumerate((-98, -84, -70, -56)):
        e = 0.15 * (k % 2)
        fork.box("garde_boue_bloc_%d" % k, (-3.6 + e, FY + 9.5, FZ - 1.6), (3.6 - e, FY + 12.4, FZ + 1.6),
                 "iron_d" if k % 2 else "iron", rot=(a, 0, 0), origin=(0, FY, FZ))
    # phare-lanterne porté en avant de la fourche par une potence : verre allumé de face et sur les flancs
    PZ = FZ - 1.0
    FY2 = FY - 2.0  # (le pivot de glow_0 reste celui du contrat)
    LZ0, LZ1 = FZ - 10.4, FZ - 3.8
    fork.box("phare_potence", (-0.6, FY + 13.6, LZ1 - 0.2), (0.6, FY + 14.8, FZ + 3.0), "iron")
    fork.box("phare_attache", (-1.4, FY + 12.8, LZ1 - 0.5), (1.4, FY + 15.6, LZ1 + 0.4), "brass")
    fork.box("phare_socle", (-3.8, 17.6, LZ0 - 0.4), (3.8, 18.8, LZ1 + 0.4), "iron_plain")
    fork.box("phare_fond", (-3.4, 18.8, LZ1 - 0.6), (3.4, 25.2, LZ1), "iron")
    for sx in (-1, 1):
        for zz in (LZ0, LZ1 - 1.4):
            fork.box("phare_montant", (sx * 3.4 - 0.7 if sx > 0 else -3.4, 18.8, zz), (3.4 if sx > 0 else -2.7, 25.2, zz + 0.8),
                     "brass")
    # 1.54 (V2l) : revue V1j : chapeau trop large (8,4 x 8,2 px sur une lanterne de 6,8, bande noire de 37 % de sa
    # hauteur) ; la photo montre un chapeau de 0,65 fois la largeur de la lanterne. Couvercle mince à la taille de la
    # lanterne, chapeau de 5,6 x 5,4 px, chapeau haut de 3,6 x 3,4 px (anneau inchangé)
    LZM = (LZ0 + LZ1) / 2
    fork.box("phare_couvercle", (-3.6, 25.2, LZ0 - 0.2), (3.6, 25.8, LZ1 + 0.2), "iron_plain")
    fork.box("phare_chapeau", (-2.8, 25.8, LZM - 2.7), (2.8, 26.8, LZM + 2.7), "iron_plain")
    fork.box("phare_chapeau_haut", (-1.8, 26.8, LZM - 1.7), (1.8, 27.6, LZM + 1.7), "iron")
    fork.box("phare_anneau", (-0.6, 27.6, (LZ0 + LZ1) / 2 - 0.6), (0.6, 29.0, (LZ0 + LZ1) / 2 + 0.6), "brass")
    g0 = fork.group("glow_0", (0, FY2 + 13.7, PZ - 6.0))
    # 1.54 (V2n) : contre-revue A2k : verre éclairci, un cœur crème par carreau (v2lib, « window_phare ») : aucun
    # pixel du phare ne passait 230 en jeu, contre 19 à 23 % sur la photo
    g0.box("phare_verre", (-2.9, 19.0, LZ0 + 0.3), (2.9, 25.0, LZ1 - 0.7), "glow+window_phare", glow=True)
    # ------------------------------------------------------------ guidon (handlebar), frère de la fourche
    hb = body.group("handlebar", (0, 27, FZ))  # même axe de lacet que la fourche
    HY = FY + 18.8
    hb.box("potence", (-1.0, FY + 20.6, FZ + 3.2), (1.0, HY + 1.6, FZ + 5.2), "iron")
    hb.box("noix", (-2.2, HY - 0.4, FZ + 2.6), (2.2, HY + 2.2, FZ + 5.8), "brass")
    hb.box("cintre", (-6.4, HY + 0.2, FZ + 3.4), (6.4, HY + 1.8, FZ + 5.0), "brass")
    for sx in (-1, 1):
        x0, x1 = (-6.6, -5.0) if sx < 0 else (5.0, 6.6)
        # bras du guidon tirés vers l'arrière, poignées de cuir, embouts de laiton
        hb.box("bras", (x0, HY + 0.2, FZ + 5.0), (x1, HY + 1.8, FZ + 13.5), "brass")
        hb.box("poignee", (x0 - 0.3, HY - 0.1, FZ + 13.5), (x1 + 0.3, HY + 2.1, FZ + 17.5), "leather")
        hb.box("embout", (x0 - 0.5, HY - 0.3, FZ + 17.5), (x1 + 0.5, HY + 2.3, FZ + 18.5), "brass")
        hb.box("coude", (x0 - 0.4, HY - 0.2, FZ + 3.0), (x1 + 0.4, HY + 2.2, FZ + 5.4), "iron_plain")
        hb.box("levier", (x0 + (0.2 if sx < 0 else 0.6), HY - 1.2, FZ + 12.0), (x1 - (0.6 if sx < 0 else 0.2), HY + 0.2, FZ + 15.5),
               "steel_plain")

    # ------------------------------------------------------------ cadre, réservoir, engrenages
    RZ, RY = 19.5, 8.05
    body.box("tete", (-2.4, 16, FZ + 3.2), (2.4, 25.5, FZ + 6.4), "iron")
    body.box("tete_bague", (-2.8, 23.5, FZ + 2.8), (2.8, 24.5, FZ + 6.8), "brass")
    # 1.54 (V2l) : plus de poutre ni de collier du cadre au-dessus du bec de la selle (revue V1j : selle enfouie), ni
    # de tube du haut, caché dans le réservoir sauf son bout, au-dessus de la selle
    # 1.51 (V2, passe 2) : cadre en tubes de laiton (case 17) : tube du haut de la tête à la selle, tube avant de la
    # tête au moteur, haubans de la selle à l'axe arrière, colliers d'or aux raccords
    def tube(nm, p0, p1, h=0.8, mat="brass", x=0.0):
        dy, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dy, dz)
        V.octo_seg(body, nm, (x, p0[0], p0[1]), L, h, (math.degrees(math.atan2(dz, dy)), 0, 0), mat)

    tube("cadre_avant", (17.0, FZ + 5.0), (10.6, -5.6), h=0.95)
    for sx in (-1, 1):
        tube("hauban", (14.4, 6.6), (RY + 0.6, 19.2), h=0.6, x=sx * 3.9)
    body.box("cadre_collier_av", (-1.5, 10.0, -6.8), (1.5, 12.0, -4.8), "gold")
    # 1.50.2 : réservoir en vrai cylindre couché à 16 pans, deux cerclages de laiton
    # 1.51 (V2) : réservoir de fer sombre cerclé de laiton (case 17), plus de tonneau doré
    V.octo_z(body, "reservoir", FZ + 6.2, -0.6, 0, 17.3, 4.2, "iron", n=8)
    for k, zc in enumerate((FZ + 8.4, -2.8)):
        V.octo_z(body, "reservoir_cercle_%d" % k, zc - 0.5, zc + 0.5, 0, 17.3, 4.5, "brass", n=8)
    body.box("reservoir_bouchon", (-1.0, 21.4, -8.0), (1.0, 22.6, -6.0), "brass")
    body.box("reservoir_bouchon_haut", (-1.4, 22.6, -8.4), (1.4, 23.2, -5.6), "iron_plain")
    V.gear_x(body, "0", (-5.2, 16.8, -5.4), 3.8, 1.4, "gold", teeth=8)
    V.gear_x(body, "1", (5.2, 16.8, -5.4), 3.8, 1.4, "gold", teeth=8)

    # ------------------------------------------------------------ bloc moteur, pistons, chaudière basse
    # 1.50.1 : bloc moteur un peu plus étroit (silhouette plus fine vue de derrière)
    # 1.50.2 : biseauté ; 1.51 (V2, passe 2) : fer sombre à arêtes de laiton (case 17)
    V.crate(body, "moteur", (-4.4, 5.5, -6.0), (4.4, 14.0, 7.0), "iron_d", b=1.0, top=False, edge="brass")
    body.box("moteur_carter", (-3.8, 3.6, -4.0), (3.8, 5.5, 5.0), "iron_d")
    for sx in (-1, 1):
        x0, x1 = (-5.2, -4.4) if sx < 0 else (4.4, 5.2)
        body.box("moteur_plaque", (x0, 7.3, -4.6), (x1, 12.6, 5.6), "iron+bands")
    # 1.54 (V2l) : cylindres et pistons sortis sur les flancs du bloc moteur, plus bas (têtes à y 15,6 au repos, sous
    # le dessus de la selle) : ils dépassaient de 2 px au-dessus du bec de la selle (revue V1j : selle enfouie). Les
    # pivots des os piston_* restent (x ±3, y 16, z 1,1) : le jeu ne fait que les translater en Y
    for i, sx in enumerate((-1, 1)):
        x = sx * 3.0
        xc = sx * 6.0
        body.box("cylindre_%d" % i, (xc - 1.6, 11.4, -0.9), (xc + 1.6, 13.4, 2.1), "brass")
        p = body.group("piston_%d" % i, (x, 16.0, 1.1))
        p.box("tige", (xc - 0.5, 13.4, 0.1), (xc + 0.5, 14.8, 1.1), "steel_plain")
        p.box("tete", (xc - 1.1, 14.8, -0.3), (xc + 1.1, 15.6, 1.5), "brass")
    V.round_z(body, "chaudiere", -7.0, 12.0, -3.0, 6.4, 3.4, "iron", steps=3, inset=0.3)
    body.box("chaudiere_cercle", (-6.7, 2.7, 2.0), (0.7, 10.1, 3.2), "iron_plain")
    # échappement le long du flanc gauche (1.51 : laiton, comme sur la case)
    V.round_z(body, "echappement", -4.0, 17.0, 6.3, 4.4, 1.2, "brass", steps=2, inset=0.25)
    body.box("echappement_coude", (5.3, 3.4, -5.4), (7.3, 6.8, -3.4), "brass")
    body.box("echappement_bout", (4.6, 2.6, 16.6), (8.0, 6.2, 19.6), "brass")
    body.box("echappement_bout_noir", (5.4, 3.4, 19.6), (7.2, 5.4, 19.8), "black", faces=("south",))
    body.marker("smoke_1", (6.3, 4.4, 20.5))
    # repose-pieds
    for sx in (-1, 1):
        body.box("repose_pied", (sx * 6.0 - 1.3, 6.0, -1.0), (sx * 6.0 + 1.3, 7.0, 2.0), "iron_plain")

    # ------------------------------------------------------------ selle, dossier, malle
    body.box("selle_socle", (-4.0, 13.0, -1.0), (4.0, 14.2, 8.0), "iron_plain")
    # 1.50.3 : selle galbée en trois coussins (bec relevé devant, creux au milieu, troussequin relevé derrière)
    # 1.54 (V2l) : coussins plus épais (dessous à 13,6 au lieu de 14,2, sur le socle), un peu plus larges et plus hauts
    # de 0,6 à 0,8 px : le creux finit à 16,5, à 0,1 px au-dessus de seat_0 (16,4, inchangé) ; le pilote assis a le
    # dessous des cuisses vers 16,8
    sm = {"*": "cloth_flat", "up": "cloth"}
    body.box("selle", (-4.3, 13.6, -0.6), (4.3, 17.0, 2.4), sm, rot=(-12, 0, 0), origin=(0, 14.2, 2.4))
    body.box("selle_creux", (-4.7, 13.6, 2.2), (4.7, 16.5, 5.4), sm)
    body.box("selle_troussequin", (-4.6, 13.6, 5.2), (4.6, 17.6, 7.6), sm, rot=(10, 0, 0), origin=(0, 14.2, 5.2))
    for sx in (-1, 1):
        body.box("selle_galbe", (sx * 4.7 - 0.5, 14.6, 2.4), (sx * 4.7 + 0.5, 16.0, 5.2), "cloth_flat", rot=(0, 0, -sx * 30),
                 origin=(sx * 4.7, 15.3, 3.8))
    body.box("selle_bord", (-4.8, 13.6, 6.6), (4.8, 15.0, 8.4), "gold")
    # 1.50.3 : dossier au haut arrondi (trois étages qui se resserrent), liseré d'or
    dm = {"*": "cloth_flat", "north": "cloth", "south": "wood_d"}
    body.box("dossier", (-4.2, 15.5, 7.4), (4.2, 22.4, 9.8), dm, rot=(-14, 0, 0), origin=(0, 15.5, 8.6))
    body.box("dossier_haut", (-3.4, 22.4, 7.45), (3.4, 24.2, 9.75), dm, rot=(-14, 0, 0), origin=(0, 15.5, 8.6))
    body.box("dossier_sommet", (-2.0, 24.2, 7.5), (2.0, 25.2, 9.7), dm, rot=(-14, 0, 0), origin=(0, 15.5, 8.6))
    for sx in (-1, 1):
        body.box("dossier_epaule", (sx * 3.8 - 0.9, 21.5, 7.42), (sx * 3.8 + 0.9, 23.3, 9.78), "gold",
                 rot=(-14, 0, sx * 45), origin=(sx * 3.8, 22.4, 8.6))
    for sx in (-1, 1):
        body.box("dossier_montant", (sx * 4.6 - 0.6, 14.0, 7.6), (sx * 4.6 + 0.6, 21.8, 9.2), "gold",
                 rot=(-14, 0, 0), origin=(0, 15.5, 8.6))
    # 1.50.1 : malle plus étroite, décalée à gauche ; le pot monte à sa droite (silhouette plus fine vue de derrière)
    V.crate(body, "malle", (-4.2, 13.0, 10.4), (1.0, 20.5, 17.5), {"*": "wood_d", "up": "wood_d", "west": "wood_d+crate",
                                                             "east": "wood_d+crate", "south": "wood_d+crate"},
            b=0.8, top=False, edge="brass")
    V.crate(body, "malle_couvercle", (-4.6, 20.5, 10.0), (1.4, 22.0, 17.9), "iron_plain", b=0.6, edge="iron")
    body.box("malle_anse_pied_av", (-2.4, 22.0, 12.0), (-0.8, 24.0, 13.4), "brass")
    body.box("malle_anse_pied_ar", (-2.4, 22.0, 15.0), (-0.8, 24.0, 16.4), "brass")
    body.box("malle_anse", (-2.6, 24.0, 11.6), (-0.6, 25.2, 16.8), "brass")
    body.box("support_malle", (-3.6, 11.0, 9.0), (3.6, 12.95, 18.2), "iron")
    # feu arrière
    g1 = body.group("glow_1", (0, 17, 18))
    g1.box("feu_ar", (-2.8, 16.0, 17.5), (0.2, 18.4, 18.3), "fire", glow=True, faces=("south",))
    # échappement vertical de cuivre derrière le dossier, à droite de la malle, recourbé en col de cygne (1.50.1) :
    # quatre segments inclinés de 15° à 125° qui passent par-dessus puis redescendent, bouche tournée vers l'arrière
    # sur le repère smoke_0 (inchangé) ; 1.54 (V2l) : le tuyau reste, le repère smoke_0 est retiré (revue V1j : vapeur à
    # hauteur de la tête du pilote) : la vapeur ne sort plus que de l'échappement bas (smoke_1)
    COL = ((2.6, 15.0), (2.6, 50.0), (2.6, 90.0), (2.2, 125.0))
    SMOKE0 = (3.0, 31.0, 21.2)
    da = math.radians(COL[-1][1])
    my, mz = SMOKE0[1] - 1.4 * math.cos(da), SMOKE0[2] - 1.4 * math.sin(da)
    ty = my - sum(L * math.cos(math.radians(a)) for L, a in COL)
    tz = mz - sum(L * math.sin(math.radians(a)) for L, a in COL)
    # 1.50.3 : tuyaux à section octogonale
    V.octo_seg(body, "pot_horiz", (3.0, 19.0, 9.0), tz + 1.2 - 9.0, 1.2, (0, 0, 0), "brass", axis="z")
    body.box("pot_coude", (1.6, 17.6, tz - 1.6), (4.4, 21.4, tz + 1.6), "brass")
    V.octo_seg(body, "pot_vertical", (3.0, 21.4, tz), ty + 0.2 - 21.4, 1.2, (0, 0, 0), "brass")
    body.box("pot_bague", (1.5, 24.6, tz - 1.5), (4.5, 25.6, tz + 1.5), "brass")
    y, z = ty, tz
    for k, (L, ang) in enumerate(COL):
        e = 0.04 * (k + 1)  # 1.53 (V2e) : le premier tronçon aussi un peu plus fin que le pot vertical
        V.octo_seg(body, "pot_col_%d" % k, (3.0, y, z), L + 0.3, 1.2 - e, (ang, 0, 0), "brass")
        if k == 1:
            body.box("pot_col_bague", (1.5, y + 0.6, z - 1.5), (4.5, y + 1.6, z + 1.5), "brass", rot=(ang, 0, 0),
                     origin=(3.0, y, z))
        y, z = y + L * math.cos(math.radians(ang)), z + L * math.sin(math.radians(ang))
    body.box("pot_chapeau", (1.4, y, z - 1.6), (4.6, y + 1.4, z + 1.6), {"*": "brass", "up": "black"},
             rot=(COL[-1][1], 0, 0), origin=(3.0, y, z))

    # ------------------------------------------------------------ arrière : bras, garde-boue, roue
    for sx in (-1, 1):
        body.box("bras", (sx * 4.3 - 0.7, RY - 1.0, 4.0), (sx * 4.3 + 0.7, RY + 1.0, RZ + 1.0), "brass")
        body.box("bras_haut", (sx * 4.4 - 0.7, RY + 1.0, RZ - 1.0), (sx * 4.4 + 0.7, 13.0, RZ + 1.0), "brass")
    for k in range(11):
        a = -40.0 + 12.5 * k
        e = 0.2 * (k % 2)
        body.box("garde_boue_ar_%d" % k, (-3.0 + e, RY + 9.2, RZ - 1.25), (3.0 - e, RY + 10.6, RZ + 1.25),
                 "iron" if k % 2 else "iron_plain", rot=(a, 0, 0), origin=(0, RY, RZ))
    # 1.53 (V2d) : même roue à l'arrière, platine dentée hors des faces (les bras arrivent à x = ±3,6)
    # (span = 8 - 0,6 x 2,8 : rayon lu par le jeu inchangé)
    V.wheel_lug(body, "back", (0, RY, RZ), 8.0, 5.0, 6.32, lugs=8, rim_th=3.2, recess=0.7, lug_x=0.25, spoke_w=1.8,
                spoke_t=1.2, hub_r=2.0, hub_x=0.3, plate="gold", plate_s=5.0, plate_x=0.2, teeth=8, cap="iron",
                cap_s=2.6, cap_x=0.8, bolt="steel", bolt_s=1.1, bolt_x=1.4)
    body.box("essieu_ar", (-5.4, RY - 0.8, RZ - 0.8), (5.4, RY + 0.8, RZ + 0.8), "iron")

    # ------------------------------------------------------------ repère
    body.marker("seat_0", (0, 16.4, 3.4))
    return m


FICHE = {
    "id": ID,
    "sorte": "autonome",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.2, 1.9],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 5.0, "course": 12.0, "acceleration": 4.5, "virage": 6.5, "recul": 1.5},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 5.0, "hauteur": 2.0},
    "sons": {
        "pas": "medievalships:vehicle.caravan.gravel",
        "cri": "medievalships:vehicle.steam.whistle",
        "souffle": "medievalships:vehicle.steam.exhaust",
        "meca": "medievalships:vehicle.steam.piston_loop",
    },
    "propulsion": "moteur",
    "fumee": "vapeur",
}

VUE = dict(az=28, dist=9.2, eye_h=1.75, look_h=0.9, fov=30, mid_h=0.9)
POSE = {}
POSES_EXTREMES = [
    ("guidon et fourche braqués (25°)", {"handlebar": (0, 25, 0), "fork": (0, 25, 0)}),
    ("inclinée en virage (20°)", {"body": (0, 0, -20), "handlebar": (0, -12, 0), "fork": (0, -12, 0)}),
    ("braqués à droite (25°)", {"handlebar": (0, -25, 0), "fork": (0, -25, 0)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
