"""Locomobile à vapeur (#16, équipe V2, 1.50.0) : chaudière, cheminée, pistons, engrenages, cabine à filigrane d'or.

    python3 tools/montures/V2/locomobile.py

Image de référence : case 16 de la planche des véhicules. Avant vers -Z, gauche vers -X (repère des caravanes).
De l'avant vers l'arrière : chasse-pierres à gros barreaux de fer, caisson avant (fenêtre allumée à meneaux,
engrenage d'or au flanc, petit phare carré au coin), cheminée carrée à étages (1.51, passe 2), chaudière en fer noirci à quatre cerclages de
laiton, dôme et conduites de laiton, foyer à fenêtre ardente, cabine de bois rouge à filigrane d'or, toit bombé rouge à
nervures d'or, sifflet en anse, pistons verticaux au pied de la cabine.
Petites roues directrices à l'avant (steer_fl / steer_fr), grandes roues motrices à l'arrière.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "locomobile"
# 1.54 (V2j) : gains de teinte par zone {zone: (luma, saturation)}, la moitié de l'écart mesuré entre la photo et le
# jeu par tools/montures/teinte_jeu.py (cap moyen) quand il dépasse 20 %. Mesuré : saturation du métal 1,53 (0,38 sur
# la photo, 0,25 en jeu).
# 1.54 (V2k) : vérifié sur les captures en jeu 1.54.2 et 1.54.7 (teinte_jeu.py --capture) : saturation du métal 1,76 en
# 1.54.2, 1,33 en 1.54.7 (1,39 prévu). Il reste plus de 15 % : la moitié du reste en plus, 1,265 × 1,166 = 1,475.
# 1.54 (V2l) : saturation du corps ×1,09, la zone laissée par V2k (moitié du reste, 1,17 mesuré sur les captures 1.54.7).
GAINS_JEU = {"metal": (1.0, 1.475), "corps": (1.0, 1.09)}
# 1.54 (V2l) : revue V1j : flancs rouges presque noirs en jeu (luma 30–35 contre 63–80 sur la photo) : luma ×2,0 sur le
# bois rouge de la caisse du foyer et de la cabine, avant ses dorures (filigrane, bordure) ; pas sur les pignons du toit.
TEINTES = [(("foyer", "cab_avant", "panneau", "montant_ar", "linteau"), ("wood_r",), (2.0, 1.0))]


def build():
    m = V.Model(ID, tex=512, density=2.0)
    m.gains_jeu = GAINS_JEU  # 1.54 (V2j)
    m.teintes = TEINTES  # 1.54 (V2l)
    root = m.root
    body = root.group("body", (0, 14, 0))

    # ------------------------------------------------------------ châssis
    for sx in (-1, 1):
        x0, x1 = (-12.0, -9.5) if sx < 0 else (9.5, 12.0)
        body.box("longeron", (x0, 13, -28.5), (x1, 17, 31.5), "beam_d")
        body.box("longeron_fer", (x0 - 0.3, 12.4, -10), (x1 + 0.3, 13.0, 31.5), "iron_plain")
    body.box("traverse_av", (-13.5, 12.5, -31), (13.5, 16.5, -28.5), "iron")
    # 1.53 (V2e) : arrière à 33,95 (un crampon des grandes roues au repos a sa face en 34)
    body.box("traverse_ar", (-13.5, 12.5, 31.5), (13.5, 16.5, 33.95), "iron")
    body.box("plancher", (-9.5, 15.5, -28.5), (9.5, 17, 31.5), "wood_d")
    body.box("ventre", (-8, 10.5, -14), (8, 15.5, 12), "iron_d")
    for sx in (-1, 1):
        body.box("tampon", (sx * 9.5 - 1.6, 13.2, -33), (sx * 9.5 + 1.6, 16.0, -31), "brass")
    # 1.51 (V2, passe 2) : poutres de fer le long des flancs, entre les roues, sur deux consoles d'or (la caisse paraît
    # plus massive, comme sur la case)
    for sx in (-1, 1):
        x0, x1 = (-14.4, -12.0) if sx < 0 else (12.0, 14.4)
        body.box("poutre_flanc", (x0, 13.0, 0.2), (x1, 16.6, 9.6), {"*": "iron", "up": "iron_d"})
        for zc in (1.4, 7.0):
            body.box("poutre_console", (x0 - 0.2 if sx < 0 else x0, 12.6, zc), (x1 if sx < 0 else x1 + 0.2, 17.2, zc + 1.2), "gold")

    # ------------------------------------------------------------ chasse-pierres (barreaux inclinés)
    cc = body.group("chasse_pierres", (0, 13, -31))
    # 1.53 (V2b) : chasse-pierres de la photo en gros plan : cinq barreaux d'acier gris bien espacés, raides (-46°) et courts, du
    # bas du caisson jusqu'au sol, sous une lisse et sur une traverse basse de fer sombre (plus de bouts d'or)
    cc.box("lisse", (-12.4, 11.0, -32.6), (12.4, 13.4, -30.6), {"*": "iron", "up": "iron_d"})
    for i, x in enumerate((-9.6, -4.8, 0.0, 4.8, 9.6)):
        cc.box("barreau_%d" % i, (x - 0.7, 11.3, -42.5), (x + 0.7, 13.1, -31.5), "steel_plain",
               rot=(-46, -0.6 * x, 0), origin=(x, 12.2, -31.5), seed=i % 2)
    cc.box("pied", (-11.8, 3.6, -40.2), (11.8, 5.2, -38.4), "iron_d")
    for sx in (-1, 1):
        cc.box("joue", (sx * 12.0 - 0.6, 11.0, -42.5), (sx * 12.0 + 0.6, 13.4, -31.5), "iron",
               rot=(-46, 0, 0), origin=(sx * 12.0, 12.2, -31.5))

    # ------------------------------------------------------------ caisson avant
    # 1.50.3 : caisson aux quatre arêtes abattues (biseaux d'or), corniche biseautée
    V.crate(body, "caisson", (-10, 17, -28), (10, 30.5, -15.5), {"*": "iron", "up": "iron_d"}, b=1.2, top=False, edge="gold")
    body.box("caisson_socle", (-11, 16.5, -28.6), (11, 18.5, -14.9), "iron_plain")
    V.crate(body, "caisson_corniche", (-11.2, 30.5, -28.6), (11.2, 32.0, -14.9), "iron_plain", b=0.6, edge="iron")
    # fenêtre allumée de face, à deux carreaux, cadre d'or
    g0 = body.group("glow_0", (0, 24, -28.6))
    g0.box("fenetre_av", (-6, 19.6, -29.0), (6, 28.6, -28.1), "glow+window", glow=True, faces=("north",))
    body.box("fenetre_av_cadre_h", (-7.2, 28.6, -29.6), (7.2, 29.9, -27.9), "gold")
    body.box("fenetre_av_cadre_b", (-7.2, 18.3, -29.6), (7.2, 19.6, -27.9), "gold")
    for sx in (-1, 1):
        body.box("fenetre_av_cadre_v", (sx * 6.6 - 0.7, 19.6, -29.6), (sx * 6.6 + 0.7, 28.6, -27.9), "gold")
    # 1.53 (V2b) : meneaux de fer devant la vitre (la photo montre deux fentes allumées, pas une vitre pleine)
    body.box("fenetre_av_meneau", (-1.4, 19.4, -29.45), (1.4, 28.8, -28.85), "iron")
    for sx in (-1, 1):
        body.box("fenetre_av_jambage", (sx * 5.25 - 0.85, 19.4, -29.45), (sx * 5.25 + 0.85, 28.8, -28.85), "iron")
    # engrenages d'or aux flancs du caisson (tournent avec la vitesse)
    V.gear_x(body, "0", (-10.9, 24.2, -21.9), 4.6, 1.6, "gold", teeth=8)
    V.gear_x(body, "1", (10.9, 24.2, -21.9), 4.6, 1.6, "gold", teeth=8)
    # phare au coin avant gauche
    # 1.53 (V2b) : petit phare carré de fer posé sur la corniche, comme sur la photo (plus de corps rond à collerette
    # de laiton) ; le verre reste dans glow_1 (pivot inchangé)
    body.box("phare_pied", (-9.0, 32, -25.5), (-6.4, 33.8, -23), "iron_plain")
    body.box("phare_corps", (-10.2, 33.6, -27.4), (-5.2, 39.6, -22.0), {"*": "iron", "up": "iron_d"})
    body.box("phare_chapeau", (-10.8, 39.6, -28.0), (-4.6, 40.8, -21.4), "iron_d")
    body.box("phare_chapeau_haut", (-8.9, 40.8, -26.1), (-6.5, 42.0, -23.3), "iron_plain")
    g1 = body.group("glow_1", (-6.75, 36.7, -27.5))
    g1.box("phare_verre", (-9.4, 34.5, -27.8), (-6.0, 38.7, -27.2), "glow", glow=True, faces=("north",))

    # ------------------------------------------------------------ cheminée (1.50.2 : prismes à 8 pans, couronne en
    # tronc de cône de huit plaques inclinées)
    ch = body.group("cheminee", (0, 32, -21.8))
    CZ = -21.8
    # 1.51 (V2, passe 2) : cheminée carrée étagée comme sur la case (plus de couronne évasée) : socle large, fût
    # carré à deux bagues, chapeau en deux gradins, bouche noire
    def carre(nm, y0, y1, r, mat):
        return ch.box(nm, (-r, y0, CZ - r), (r, y1, CZ + r), mat)
    carre("pied", 32.0, 35.6, 4.8, "iron_dr")
    carre("pied_haut", 35.6, 37.0, 4.0, "iron")
    carre("fut", 37.0, 56.0, 3.1, {"*": "iron_d", "up": "black"})
    carre("bague", 44.4, 45.8, 3.6, "iron_plain")
    carre("bague_haut", 52.4, 53.6, 3.6, "brass")
    carre("chapeau", 56.0, 58.0, 4.4, "iron")
    ch.box("chapeau_haut_n", (-4.9, 58.0, CZ - 4.9), (4.9, 61.0, CZ - 3.7), "iron_d")
    ch.box("chapeau_haut_s", (-4.9, 58.0, CZ + 3.7), (4.9, 61.0, CZ + 4.9), "iron_d")
    ch.box("chapeau_haut_o", (-4.9, 58.04, CZ - 3.7), (-3.7, 60.96, CZ + 3.7), "iron_d")
    ch.box("chapeau_haut_e", (3.7, 58.04, CZ - 3.7), (4.9, 60.96, CZ + 3.7), "iron_d")
    ch.box("bouche", (-3.7, 57.9, CZ - 3.7), (3.7, 58.5, CZ + 3.7), {"*": "black", "up": "black"})
    body.marker("smoke_0", (0, 61.5, -21.8))

    # ------------------------------------------------------------ chaudière et foyer
    # 1.51 (V2) : chaudière de fer lisse, sans rivets aux coins de chaque plaque (seize plaques étroites faisaient un
    # semis de points clairs ; la case la montre lisse)
    V.octo_z(body, "chaudiere", -15.5, 13, 0, 37, 6.8, "iron_d", n=8)
    V.octo_z(body, "porte", -16.4, -15.4, 0, 37, 5.2, "iron_d", n=4)
    body.box("porte_poignee", (-0.7, 36.3, -17.2), (0.7, 37.7, -16.3), "brass")
    # 1.51 (V2, passe 2) : quatre cerclages de laiton épais et bien en saillie, dôme de vapeur rond en trois étages
    # avec sa soupape, tuyauteries de laiton : le long des flancs, coudées vers le foyer, et du dôme à la cabine
    for i, z in enumerate((-13.0, -4.8, 3.4, 10.6)):
        V.octo_z(body, "cercle_%d" % i, z, z + 1.7, 0, 37, 7.55, "brass", n=8)
    V.octo_y(body, "dome_vapeur", 43.0, 45.4, 0, -4.6, 3.3, "brass")
    V.octo_y(body, "dome_vapeur_milieu", 45.4, 47.0, 0, -4.6, 2.6, "brass")
    V.octo_y(body, "dome_vapeur_chapeau", 47.0, 48.0, 0, -4.6, 1.8, {"*": "brass", "up": "gold"})
    body.box("soupape", (-0.6, 48.0, -5.2), (0.6, 50.4, -4.0), "brass")
    body.box("soupape_chapeau", (-1.0, 50.4, -5.6), (1.0, 51.2, -3.6), "gold")
    body.box("tuyau_dome", (-0.8, 43.6, -1.6), (0.8, 45.2, 8.4), "brass")
    body.box("tuyau_dome_bague", (-1.1, 43.3, 2.0), (1.1, 45.5, 3.0), "gold")
    for sx in (-1, 1):
        x = sx * 7.9
        body.box("conduite", (x - 0.9, 30.6, -14.6), (x + 0.9, 32.4, 12.2), "brass")
        body.box("conduite_coude", (x - 0.8, 26.6, 10.6), (x + 0.8, 30.8, 12.0), "brass")
        body.box("conduite_coude_av", (x - 0.8, 28.0, -14.4), (x + 0.8, 30.8, -13.0), "brass")
        for zc in (-9.0, 0.0, 7.6):
            body.box("conduite_bride", (x - 1.15, 30.3, zc), (x + 1.15, 32.7, zc + 0.9), "gold")
    # foyer : caisson sous la chaudière, fenêtres ardentes de part et d'autre
    V.crate(body, "foyer", (-10.5, 17, -15.5), (10.5, 30, 12.5), {"*": "wood_r", "up": "iron_d", "down": "iron_d"},
            b=1.0, top=False, edge="gold")
    body.box("foyer_bandeau", (-11, 29.5, -15.9), (11, 31, 12.9), "brass")
    body.box("foyer_socle", (-11.3, 16.6, -15.9), (11.3, 18.2, 12.9), "brass")
    for i, sx in enumerate((-1, 1)):
        x = sx * 10.5
        face = "west" if sx < 0 else "east"
        gl = body.group("glow_%d" % (2 + i), (x, 24, -2))
        gl.box("feu", (x - 0.45 if sx < 0 else x - 0.05, 20.0, -7.5), (x + 0.05 if sx < 0 else x + 0.45, 27.5, 3.5),
               "fire+window_foyer", glow=True, faces=(face,))  # 1.54 (V2n) : cœur crème par carreau (v2lib)
        xa, xb = (x - 1.0, x) if sx < 0 else (x, x + 1.0)
        body.box("feu_cadre_h", (xa, 27.5, -8.7), (xb, 28.8, 4.7), "gold")
        body.box("feu_cadre_b", (xa, 18.7, -8.7), (xb, 20.0, 4.7), "gold")
        for z0 in (-8.7, 3.5):
            body.box("feu_cadre_v", (xa, 20.0, z0), (xb, 27.5, z0 + 1.2), "gold")
        body.box("feu_mont", (xa + (0.2 if sx < 0 else -0.2), 20.0, -2.6), (xb + (0.2 if sx < 0 else -0.2), 27.5, -1.4),
                 "gold")
        xc, xd = (x - 1.6, x) if sx < 0 else (x, x + 1.6)
        body.box("feu_loquet", (xc, 22.6, 5.4), (xd, 24.6, 7.0), "brass")

    # ------------------------------------------------------------ pistons verticaux au pied de la cabine
    for i, sx in enumerate((-1, 1)):
        x = sx * 4.0
        body.box("cylindre_%d" % i, (x - 1.8, 43.0, 8.0), (x + 1.8, 46.0, 11.6), "brass")
        body.box("cylindre_%d_tete" % i, (x - 2.2, 46.0, 7.6), (x + 2.2, 47.0, 12.0), "iron_plain")
        p = body.group("piston_%d" % i, (x, 47.0, 9.8))
        p.box("tige", (x - 0.6, 47.0, 9.2), (x + 0.6, 49.2, 10.4), "steel_plain")
        # 1.53 (V2e) : devant à 8,95 et non 8,9 (face confondue avec celle de la rive du toit)
        p.box("crosse", (x - 1.4, 49.2, 8.95), (x + 1.4, 50.2, 10.7), "brass")
    body.box("pistons_socle", (-6.4, 42.6, 7.6), (6.4, 43.6, 12.2), "iron")

    # ------------------------------------------------------------ cabine
    # 1.50.1 (équipe V2) : cabine resserrée à la largeur du foyer comme sur la case (demi-largeur CW = 12,5 px au lieu
    # de 15) ; les deux places restent côte à côte (repères seat inchangés)
    CW = 12.5
    cab = body.group("cabine", (0, 17, 22))
    cab.box("cab_avant", (-CW, 17, 11.5), (CW, 42, 13.5), {"*": "wood_r", "north": "wood_r+border"})
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-CW, -CW + 2) if sx < 0 else (CW - 2, CW)
        cab.box("panneau", (x0, 17, 13.5), (x1, 42, 24), {"*": "wood_r", face: "wood_r+filigree"})
        cab.box("panneau_ar", (x0, 17, 24), (x1, 32, 31), {"*": "wood_r", face: "wood_r+filigree"})
        cab.box("montant_ar", (x0, 32, 29.5), (x1, 39, 31), "wood_r")
        cab.box("linteau", (x0, 39, 24), (x1, 42, 31), "wood_r")
        xo0, xo1 = (x0 - 0.7, x0) if sx < 0 else (x1, x1 + 0.7)
        # dorures : baguettes des angles, cadre de la fenêtre
        # 1.50.3 : coins de cabine arrondis (montants dorés tournés à 45° sur les arêtes), moulures en losange
        for zc in (12.5, 31.0):
            # 1.53 (V2e) : dessous à 17,05 (confondu avec celui des panneaux)
            cab.box("coin", (sx * CW - 1.3, 17.05, zc - 1.3), (sx * CW + 1.3, 42, zc + 1.3), "gold", rot=(0, 45, 0),
                    origin=(sx * CW, 29.5, zc))
        cab.box("appui", (xo0, 31.4, 23.5), (xo1, 32.4, 30.4), "gold")
        cab.box("fen_cadre", (xo0, 32.4, 23.5), (xo1, 39.0, 24.5), "gold")
        xm = sx * (CW + 0.15)
        for nm, yc in (("cordon_haut", 39.5), ("cordon_bas", 17.9)):
            cab.box(nm, (xm - 0.55, yc - 0.55, 14.2), (xm + 0.55, yc + 0.55, 29.6), "gold", rot=(0, 0, 45),
                    origin=(xm, yc, 21.9))
    cab.box("cab_sol", (-CW + 2, 17, 13.5), (CW - 2, 18, 31), "wood_d")
    # 1.50.0 (passe de fidélité) : le grand engrenage d'or du flanc de la cabine (gear_x_2 à gauche, gear_x_3 à droite)
    # 1.54 (V2l) : 8 dents comme sur la photo (10 jusqu'en 1.54.10), engrenage en plaques de v2lib
    for i, sx in enumerate((-1, 1)):
        V.gear_x(body, str(2 + i), (sx * (CW + 0.95), 31.6, 18.8), 5.6, 1.5, mat="gold", teeth=8)
    # banquette (deux places) et dossier
    cab.box("banquette", (-CW + 2, 18, 21.5), (CW - 2, 23, 28), {"*": "wood", "up": "leather"})
    # (dossier assez haut pour cacher les manomètres vus de derrière : de dos, ils se lisaient comme deux yeux)
    cab.box("dossier", (-CW + 2, 23, 28), (CW - 2, 35.5, 30), {"*": "wood", "north": "leather"})
    # tableau de bord : manomètres et levier
    cab.box("manometre_g", (-7, 30, 14.5), (-3, 34, 15.3), {"*": "brass", "south": "brass+dial"})
    cab.box("manometre_d", (3, 30, 14.5), (7, 34, 15.3), {"*": "brass", "south": "brass+dial"})
    cab.box("levier_socle", (-1.5, 18, 15.5), (1.5, 21, 18.5), "iron")
    cab.box("levier", (-0.5, 21, 16.5), (0.5, 29, 17.5), "steel_plain", rot=(-15, 0, 0), origin=(0, 21, 17))
    cab.box("levier_pommeau", (-1, 28.5, 16.0), (1, 30, 18.0), "brass", rot=(-15, 0, 0), origin=(0, 21, 17))
    # toit bombé : plaques inclinées sur un arc surbaissé (rayon 24 px, centre à y = 27 : même faîte qu'avant, moins
    # large), débord et rives d'or, nervures de laiton
    roof = cab.group("toit", (0, 42, 22))
    RC, RR = 27.0, 24.0
    V.arc_z(roof, "toit", 0, RC, RR, 1.6, -36, 36, 12, 9.5, 33.5, {"*": "roof", "down": "wood_d", "north": "roof_s",
                                                                    "south": "roof_s"})
    V.arc_z(roof, "rive_av", 0, RC, RR + 0.4, 2.4, -36, 36, 12, 8.9, 9.7, "gold")
    V.arc_z(roof, "rive_ar", 0, RC, RR + 0.4, 2.4, -36, 36, 12, 33.3, 34.1, "gold")
    V.arc_z(roof, "nervure", 0, RC, RR + 0.9, 1.4, -36, 36, 12, 21.0, 22.2, "gold")
    # 1.51 (V2, passe 2) : toit rouge à quatre nervures d'or (case 16)
    for k, zc in enumerate((14.8, 27.6)):
        V.arc_z(roof, "nervure_%d" % k, 0, RC, RR + 0.9, 1.4, -36, 36, 12, zc, zc + 1.2, "gold")
    for sx in (-1, 1):
        roof.box("debord", (-0.9, RC + RR - 2.2, 9.2), (0.9, RC + RR + 0.3, 33.8), "gold", rot=(0, 0, -sx * 42.5),
                 origin=(0, RC, 21.5))
    # pignons sous la voûte (avant et arrière), en retrait ; 1.53 (V2e) : devant à 10,55 (le dernier cerclage de la
    # chaudière a ses faces avant de 10,6 à 10,81)
    gm = {"*": "wood_d", "north": "wood_r+border", "south": "wood_r"}
    roof.box("pignon_0", (-CW, 42.0, 10.55), (CW, 44.6, 32.4), gm)
    roof.box("pignon_1", (-10.0, 44.6, 10.55), (10.0, 46.4, 32.4), gm)
    roof.box("pignon_2", (-6.5, 46.4, 10.55), (6.5, 47.9, 32.4), gm)
    roof.box("pignon_3", (-3.2, 47.9, 10.55), (3.2, 48.9, 32.4), gm)
    # sifflet en anse sur l'arrière du toit
    roof.box("sifflet_pied_av", (-1.2, 50.6, 23.5), (1.2, 54.5, 25.5), "brass")
    roof.box("sifflet_pied_ar", (-1.2, 50.6, 28.5), (1.2, 54.5, 30.5), "brass")
    roof.box("sifflet_anse", (-1.4, 54.5, 23.0), (1.4, 57, 31.0), "brass")
    roof.box("sifflet_cloche", (-1.9, 51.0, 26.0), (1.9, 53.8, 28.0), "copper")
    # 1.54 (V2l) : plus de repère smoke_1 au sifflet (revue V1j) : toute la vapeur sort de la cheminée (smoke_0)

    # ------------------------------------------------------------ roues
    # avant : directrices (steer_fl / steer_fr, pivot au moyeu)
    for sx, nm in ((-1, "fl"), (1, "fr")):
        cx = sx * 15.0
        st = root.group("steer_" + nm, (cx, 9.05, -9.5))
        # 1.53 (V2d) : roue de la photo : jante de fer épaisse à huit crampons, croix d'or à quatre bras épais, gros
        # moyeu d'or en étoile sous une platine carrée de fer, chapeau et boulon (span = 9 - 0,6 x 2 : le rayon lu par
        # le jeu ne change pas)
        V.wheel_lug(st, nm, (cx, 9.05, -9.5), 9.0, 3.8, 7.8, lugs=8, rim_th=2.8, recess=0.7, n_spokes=4,
                    spoke_w=3.0, spoke_t=1.6, hub_r=2.7, hub_x=0.2, plate="iron", plate_s=3.8, plate_x=0.5, cap="iron",
                    cap_s=2.4, cap_x=0.9, bolt="steel", bolt_s=1.2, bolt_x=1.3)
        st.box("fusee", (sx * 12.6 - 0.9, 8.1, -10.4), (sx * 12.6 + 0.9, 9.9, -8.6), "iron_plain")
        # 1.51 (V2, passe 2) : garde-boue de fer fixe au-dessus de la roue avant (au-dessus de y = 19,2 : la roue,
        # même braquée, n'y monte jamais), deux bouts inclinés, patte d'or
        body.box("garde_boue_av", (cx - 2.5, 19.3, -14.2), (cx + 2.5, 20.7, -4.8), "iron")
        # (une rotation X négative abaisse le bout -Z, une positive le bout +Z : les deux bouts retombent)
        for zz, a in ((-14.2, -24.0), (-4.8, 24.0)):
            z0, z1 = (zz - 4.2, zz + 0.2) if a < 0 else (zz - 0.2, zz + 4.2)
            body.box("garde_boue_av_bout", (cx - 2.45, 19.35, z0), (cx + 2.45, 20.65, z1), "iron_plain", rot=(a, 0, 0),
                     origin=(cx, 20.0, zz))
        body.box("garde_boue_av_patte", (sx * 11.2 - (1.4 if sx < 0 else 0), 18.6, -10.2),
                 (sx * 11.2 + (1.4 if sx > 0 else 0), 21.0, -8.8), "gold")
    root.box("essieu_av", (-11.7, 8.2, -10.4), (11.7, 9.8, -8.6), "iron")
    root.box("ressort_av", (-7, 9.8, -12.5), (7, 11.0, -6.5), "iron_plain")
    # arrière : motrices
    RX = CW + 3.0   # 1.50.1 : voie arrière resserrée avec la cabine (18 px auparavant)
    for sx, nm in ((-1, "bl"), (1, "br")):
        # 1.53 (V2d) : jante de fer épaisse à huit crampons, gros rayons d'or, moyeu d'or sous une platine carrée de
        # fer à boulon (span = 12 - 0,6 x 2,6 : rayon lu par le jeu inchangé)
        V.wheel_lug(root, nm, (sx * RX, 12.05, 22), 12, 5.0, 10.44, lugs=8, rim_th=3.4, recess=0.8, spoke_w=2.0,
                    spoke_t=1.2, hub_r=2.6, plate="iron", plate_s=5.4, plate_x=0.4, cap="iron", cap_s=3.0, cap_x=0.9,
                    bolt="steel", bolt_s=1.3, bolt_x=1.4)
    # 1.53 (V2e) : dessus à 12,95 et non 13 (celui des longerons de fer : il scintillait au repos)
    root.box("essieu_ar", (-RX + 2.5, 11.0, 21), (RX - 2.5, 12.95, 23), "iron")
    # garde-boue des grandes roues
    for sx in (-1, 1):
        x0, x1 = sx * RX - 2.9, sx * RX + 2.9
        for k, a in enumerate((-50, -25, 0, 25, 50)):
            # 1.53 (V2e) : un tronçon sur deux un peu plus large (0,03 px) : les flancs de deux tronçons voisins se
            # chevauchaient dans le même plan
            d = 0.03 * (k % 2)
            body.box("garde_boue_%d" % k, (x0 - d, 25.2, 22 - 3.4), (x1 + d, 26.8, 22 + 3.4), "iron_plain" if k % 2 else "iron",
                     rot=(a, 0, 0), origin=(sx * RX, 12, 22))
        body.box("garde_boue_patte", (CW if sx > 0 else -CW - 1.0, 21, 21.2), (CW + 1.0 if sx > 0 else -CW, 25.6, 22.8), "gold")

    # ------------------------------------------------------------ repères
    body.marker("seat_0", (-4.8, 23, 24.5))
    body.marker("seat_1", (4.8, 23, 24.5))
    return m


FICHE = {
    "id": ID,
    "sorte": "autonome",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.6, 3.4],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 3.5, "course": 8.0, "acceleration": 1.2, "virage": 3.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 8.0, "hauteur": 3.2},
    "sons": {
        "pas": "medievalships:vehicle.wood.wheel_creak",
        "cri": "medievalships:vehicle.steam.whistle",
        "souffle": "medievalships:vehicle.steam.hiss",
        "meca": "medievalships:vehicle.steam.engine_loop",
    },
    "propulsion": "vapeur",
    "fumee": "vapeur",  # 1.54 (V2l) : des panaches clairs (nuage) au lieu de points noirs (revue V1j)
}

# vue de la case de référence (œil à eye_h blocs, à dist blocs du centre, visant look_h) et pose de repos
VUE = dict(az=40, dist=12.0, eye_h=2.9, look_h=1.85, fov=34, mid_h=1.6)
POSE = {}
POSES_EXTREMES = [
    ("roues braquées à gauche (30°)", {"steer_fl": (0, 30, 0), "steer_fr": (0, 30, 0)}),
    ("roues braquées à droite (30°)", {"steer_fl": (0, -30, 0), "steer_fr": (0, -30, 0)}),
    ("roulis 6° et tangage 4°", {"body": (4, 0, 6)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
