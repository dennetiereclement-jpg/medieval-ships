"""Chariot marchand (#18, équipe V2, 1.50.0) : toit de toile rouge, étagères, fioles, lanternes, attelé à un sanglier.

    python3 tools/montures/V2/chariot_marchand.py

Image de référence : case 18 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Plateau de bois à tiroirs et ornements d'or, banquette du marchand à l'avant (deux places), sacs de toile, ballots
d'étoffe, tablette et rangée de quatre grosses fioles rondes, étagère et caisses, armoire arrière à plaque peinte au lion (pas de
bannière pendante : l'emblème est peint sur le panneau). Quatre gros poteaux portent une charpente de poutres sombres ;
une toile rouge plate couvre l'arrière du toit et retombe en lambeaux (cloth_*, 1.53, passe 3), guirlandes d'or
(chain_*) à l'avant, deux lanternes suspendues (lantern_*). Brancards (shaft) jusqu'au sanglier, dont la place est
le repère hitch_0.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "chariot_marchand"
# 1.54 (V2j) : gains de teinte par zone {zone: (luma, saturation)}, la moitié de l'écart mesuré entre la photo et le
# jeu par tools/montures/teinte_jeu.py (cap moyen) quand il dépasse 20 %. Mesuré : luma : corps 1,26, métal 0,79.
# 1.54 (V2k) : vérifié sur les captures en jeu 1.54.2 et 1.54.7 (teinte_jeu.py --capture), luma ramenée au cap moyen :
# corps 1,23 -> 1,11, sous 15 % : inchangé. Le métal, assombri d'après le rendu, sort en jeu plus loin de la photo
# (1,00 -> 1,04 au cap moyen, 1,16 -> 1,22 au cap des captures) : facteur retiré.
# 1.54 (V2l) : luma de la selle ×0,92, la zone laissée par V2k (moitié du reste mesuré sur les captures 1.54.7).
GAINS_JEU = {"corps": (1.13, 1.0), "selle": (0.92, 1.0)}
# 1.54 (V2l) : revue V1j : charpente noire en jeu (luma 31 contre 57–77 sur la photo) : luma ×2,2 sur le bois des
# poteaux, chapiteaux, longrines, traverses et consoles (pas sur leurs bagues d'or ni leurs pieds de laiton).
TEINTES = [(("poteau", "chapiteau", "longrine", "traverse", "console"), ("beam_d", "wood_d"), (2.2, 1.0))]
# le sanglier mécanique (A1) : environ 1,4 bloc de large et 2,3 de long ; sa place, au sol, au milieu de la bête
HITCH = (0.0, 0.0, -50.0)
# 1.53 (V2) : brancards (demi-écart, bas, bout avant), voir build()
# 1.53 (V2c) : bout avant de -52 à -63,6 px : les brancards s'arrêtaient 0,7 bloc avant le poitrail du sanglier
# (z = -65,6 px) ; ils vont maintenant jusqu'à sa ligne, le long de ses flancs, toujours bas et écartés
BR_X, BR_Y, BR_Z = 19.2, 6.8, -63.6
# 1.54 (V2f) : la lanterne avant pend dans un pendule swing_0 qui balaie un cône de 25° (MontureBalancier) ; les
# guirlandes qui partaient de son crochet commencent plus loin : bout avant des guirlandes de flanc de -28 à -23 px,
# guirlande de l'avant de ±9 à ±4,6 px (jeu de 0,6 px partout dans le cône). Les maillons gardent à peu près leur
# pas : nombre de maillons des guirlandes de flanc (9 avant), de celle de l'avant (13) et de ses festons (4)
G_Y, G_AV_Z, G_SAG = 51.2, -23.0, 8.0
G3_X = 4.6
# 1.54 (V2l) : le nombre de maillons des guirlandes suit de leur longueur (jointives) ; reste celui des festons
FEST_N = 2
# 1.54 (V2f) : recul du bout du nez (px) et ce que son bord d'or gagne en profondeur
NEZ_DZ, NEZ_BORD = 2.2, 0.9
# 1.54 (V2g) : crochet de la lanterne avant (z, px) et longueur de son anneau (4,0 et -30,5 avant)
L0_Z, L0_HANG = -29.6, 3.0


def build():
    m = V.Model(ID, tex=512, density=2.0)
    m.gains_jeu = GAINS_JEU  # 1.54 (V2j)
    m.teintes = TEINTES  # 1.54 (V2l)
    root = m.root
    body = root.group("body", (0, 12, 0))

    # ------------------------------------------------------------ plateau et caisse à tiroirs
    # 1.50.3 (équipe V2) : plateau à l'arête arrière abattue (les côtés et l'avant sont couverts par les bords d'or)
    body.box("plateau", (-13, 16, -25), (13, 18.5, 22.2), {"*": "wood_h", "up": "wood_v"})
    body.box("plateau_ar", (-13, 16.08, 22.2), (13, 17.7, 23.0), "wood_h")
    body.box("plateau_biseau", (-12.95, 17.7 - 0.566, 22.2 - 0.566), (12.95, 17.7 + 0.566, 22.2 + 0.566), "wood",
             rot=(45, 0, 0), origin=(0, 17.7, 22.2))
    # 1.50.2 : caisse à tiroirs, armoire, coffret et caisses biseautés ; bas de caisse étagé
    V.crate(body, "caisse_bas", (-12, 9, -22), (12, 16, 20), "wood_d", b=1.0, top=False, plinth="wood_dv", edge="brass")
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-12.6, -12.0) if sx < 0 else (12.0, 12.6)
        body.box("tiroir_av", (x0, 10, -21), (x1, 15.4, -10), {"*": "wood", face: "wood+drawer"})
        body.box("tiroir_mil", (x0, 10, -9), (x1, 15.4, 2), {"*": "wood", face: "wood+drawer"})
        body.box("tiroir_ar", (x0, 10, 3), (x1, 15.4, 19), {"*": "wood", face: "wood+motif"})
        xa, xb = (-13.6, -13.0) if sx < 0 else (13.0, 13.6)
        body.box("bord_or", (xa, 16.4, -25), (xb, 18.1, 23), "gold")
        for z in (-25.0, -1.0, 22.2):
            body.box("ferrure", (xa - 0.3 * (sx < 0) + 0.1 * (sx > 0), 15.5, z), (xb + 0.3 * (sx > 0) - 0.1 * (sx < 0), 18.6, z + 0.6),
                     "brass")
    body.box("bord_or_av", (-13.6, 16.4, -25.6), (13.6, 18.1, -25.0), "gold")
    body.box("tiroir_face", (-11, 10, -22.6), (11, 15.4, -22.0), {"*": "wood", "north": "wood+drawer"})
    # nez du plateau : marchepied avant et gadgets d'or
    # 1.54 (V2f) : nez raccourci de NEZ_DZ vers l'arrière, son bord, la boule et le gadget avec lui (bord d'or plus
    # profond pour les porter) : sur une pente de +4,8 px, dans un virage serré à gauche, le genou arrière gauche du
    # sanglier entrait de 1,55 px dans le bout du nez
    d = NEZ_DZ
    body.box("nez", (-11, 14.5, -29 + d), (11, 16.4, -25), "wood_h")
    body.box("nez_bord", (-11.5, 16.5, -29.4 + d), (11.5, 17.4, -28.4 + d + NEZ_BORD), "gold")
    body.box("boule_pied", (-9.0, 17.4, -28.5 + d), (-7.6, 19.4, -27.1 + d), "brass")
    body.box("boule", (-9.8, 19.4, -29.3 + d), (-6.8, 22.4, -26.3 + d), "gold")
    body.box("gadget_socle", (7.0, 17.4, -28.6 + d), (10.0, 18.6, -26.4 + d), "brass")
    body.box("gadget", (7.6, 18.6, -28.0 + d), (9.4, 21.6, -27.0 + d), "copper")
    body.box("gadget_roue", (6.8, 20.4, -28.4 + d), (10.2, 21.0, -26.6 + d), "gold")

    # ------------------------------------------------------------ banquette du marchand (deux places)
    # 1.50.3 (équipe V2) : banquette biseautée, dossier descendu jusqu'au plateau et arrondi en trois gradins
    # 1.53 (V2b) : banquette de bois sombre à assise de cuir : en bois clair, ses gradins se lisaient comme des marches
    # dorées à l'avant du plateau, que la photo montre sombre
    V.crate(body, "banquette", (-11, 18.5, -22), (11, 22, -15.5), {"*": "wood_d", "up": "leather", "north": "wood_d+border"},
            b=0.8, edge="gold")
    body.box("banquette_dossier_bas", (-10.9, 18.5, -15.4), (10.9, 22, -14.3), "wood_d")
    body.box("banquette_dossier", (-11, 22, -15.5), (11, 25.2, -14.2), {"*": "wood_d", "north": "leather"})
    body.box("banquette_dossier_haut", (-9.2, 25.2, -15.4), (9.2, 26.5, -14.3), "wood_d")
    body.box("banquette_dossier_sommet", (-5.6, 26.5, -15.3), (5.6, 27.4, -14.4), "wood_d")
    for sx in (-1, 1):
        body.box("accoudoir", (11.0 if sx > 0 else -11.9, 22, -22), (11.9 if sx > 0 else -11.0, 24.5, -14.6), "gold")

    # ------------------------------------------------------------ marchandises
    # sacs de toile
    # 1.50.3 (équipe V2) : sacs ronds, en gradins (fond rentré, panse, épaule), le col pincé par un lien de corde et
    # la toile qui rebique au-dessus ; cruche à huit pans vrais
    def sac(nm, x0, x1, y0, y1, z0, z1, houppe=True):
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        h = y1 - y0
        body.box(nm + "_bas", (x0 + 0.5, y0, z0 + 0.5), (x1 - 0.5, y0 + 0.14 * h, z1 - 0.5), "sack")
        body.box(nm, (x0, y0 + 0.14 * h, z0), (x1, y0 + 0.72 * h, z1), "sack")
        body.box(nm + "_epaule", (x0 + 0.65, y0 + 0.72 * h, z0 + 0.65), (x1 - 0.65, y1, z1 - 0.65), "sack")
        body.box(nm + "_col", (cx - 0.9, y1, cz - 0.9), (cx + 0.9, y1 + 1.0, cz + 0.9), "rope")
        if houppe:
            body.box(nm + "_houppe", (cx - 1.5, y1 + 1.0, cz - 1.5), (cx + 1.5, y1 + 2.3, cz + 1.5), "sack")

    # 1.51 (V2, passe 2) : les sacs passent au milieu, derrière la banquette ; la rangée de fioles rondes est seule au
    # bord gauche du plateau, bien en vue comme sur la case 18
    sac("sac_0", -5.0, 2.0, 18.5, 25.6, -13.5, -7.0)
    sac("sac_1", 2.5, 9.0, 18.5, 23.8, -12.5, -6.5)
    sac("sac_2", -4.0, 1.0, 25.6, 30.2, -12.5, -8.0, houppe=False)
    V.octo4_y(body, "cruche", 18.5, 23.6, -2.6, -1.0, 2.1, "copper")
    V.octo_y(body, "cruche_col", 23.6, 26.4, -2.6, -1.0, 0.95, "copper")
    body.box("cruche_anse", (-0.5, 20.2, -1.5), (0.3, 24.4, -0.5), "copper")
    # tablette de gauche, bord d'or, et fioles rondes (fond, panse, épaule, col de verre, bouchon)
    body.box("tablette", (-12.8, 18.5, -6.6), (-6.2, 20.0, 13.9), {"*": "wood", "west": "wood+border"})
    body.box("tablette_bord", (-13.4, 19.2, -6.8), (-12.8, 21.0, 13.9), "gold")

    def fiole(nm, x, z, r, h, liq):
        y = 20.0
        body.box(nm + "_fond", (x - r * 0.7, y, z - r * 0.7), (x + r * 0.7, y + 0.7, z + r * 0.7), liq)
        V.round_y(body, nm + "_panse", y + 0.7, y + h * 0.52, x, z, r, liq, steps=3, inset=0.2)
        body.box(nm + "_epaule", (x - r * 0.62, y + h * 0.52, z - r * 0.62), (x + r * 0.62, y + h * 0.64, z + r * 0.62), liq)
        body.box(nm + "_col", (x - r * 0.3, y + h * 0.64, z - r * 0.3), (x + r * 0.3, y + h * 0.88, z + r * 0.3), "glass")
        body.box(nm + "_bouchon", (x - r * 0.4, y + h * 0.88, z - r * 0.4), (x + r * 0.4, y + h, z + r * 0.4), "wood_l")

    # 1.51 (V2, passe 2) : quatre grosses fioles rondes (panse en trois étages) plutôt que cinq petites : elles se lisent
    # mieux derrière le poteau du milieu, comme sur la case
    for i, (z, liq, h) in enumerate(((-2.8, "p_violet", 11.0), (2.0, "p_rose", 12.6), (6.8, "p_magenta", 11.8),
                                     (11.6, "p_rouge", 12.2))):
        fiole("fiole_%d" % i, -9.8, z, 2.3, h, liq)
    # étagère centrale : deux rayons de bocaux et de caisses
    body.box("etagere_fond", (-5.0, 18.5, 11.0), (11.5, 36.0, 12.6), "wood_d")
    for sx in (-1, 1):
        body.box("etagere_joue", (-5.6 if sx < 0 else 11.0, 18.5, 4.0), (-5.0 if sx < 0 else 11.6, 36.0, 12.4), "wood")
    body.box("etagere_rayon", (-5.0, 26.5, 4.0), (11.0, 27.5, 11.0), "wood")
    body.box("etagere_toit", (-5.6, 36.0, 3.6), (11.6, 37.2, 13.0), "wood_h")
    V.crate(body, "caisse_0", (-4.5, 18.5, 4.5), (3.5, 26.5, 11.0), {"*": "wood", "west": "wood+crate", "north": "wood+crate"},
            b=0.6, top=False, edge="gold")
    V.crate(body, "caisse_1", (4.0, 18.5, 5.0), (10.5, 24.5, 11.0), {"*": "wood_l", "north": "wood_l+crate"}, b=0.6, edge="gold")
    for i, (x, liq) in enumerate(((-3.2, "p_ambre"), (0.0, "p_violet"), (3.2, "p_rouge"), (6.4, "p_rose"), (9.4, "p_ambre"))):
        V.potion(body, "bocal_%d" % i, x, 27.5, 7.5, 2.6, 5.2, liq)
    # 1.51 (V2, passe 2) : devant l'étagère, trois ballots d'étoffe roulée liés d'or (à la place du coffret à
    # couvercle, qui se lisait comme un coffre)
    for k, (cx, cy, r, mat) in enumerate(((2.8, 20.8, 2.3, "cloth"), (7.4, 20.8, 2.3, "canvas"), (5.1, 24.7, 2.1, "cloth"))):
        V.round_z(body, "ballot_%d" % k, -5.0 + 0.3 * k, 2.2 - 0.3 * k, cx, cy, r, mat, steps=2, inset=0.2)
        V.round_z(body, "ballot_lien_%d" % k, -1.9 + 1.0 * k, -1.1 + 1.0 * k, cx, cy, r + 0.15, "gold", steps=2, inset=0.1)

    # ------------------------------------------------------------ armoire arrière, plaque peinte au lion
    V.crate(body, "armoire", (-12, 18.5, 14.0), (12, 38, 22.5), {"*": "wood", "north": "wood+border", "south": "wood+bands_gold"},
            b=1.0, top=False, edge="gold")
    body.box("armoire_corniche", (-12.6, 38, 13.4), (12.6, 39.6, 23.1), "gold")
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-12.7, -12.0) if sx < 0 else (12.0, 12.7)
        body.box("armoire_porte", (x0, 20, 14.6), (x1, 36.5, 18.0), {"*": "wood", face: "wood+crate"})
        # plaque peinte (rouge, lion d'or) sur le poteau arrière : l'emblème, sans bannière
        xa, xb = (-13.9, -13.0) if sx < 0 else (13.0, 13.9)
        body.box("plaque_lion", (xa, 26.0, 18.6), (xb, 40.0, 23.4), {"*": "gold", face: "cloth_flat+lion_plate"})

    # ------------------------------------------------------------ poteaux et charpente du toit
    for sx in (-1, 1):
        for z in (-8.0, 20.0):
            # 1.50.3 (équipe V2) : poteaux et chapiteaux à huit pans vrais, bague d'or à huit pans
            # 1.51 (V2, passe 2) : poteaux plus gros et plus sombres, comme sur la case
            # 1.53 (V2, passe 3) : poteaux encore plus gros (4,6 px), chapiteaux et pieds à l'avenant
            V.octo4_y(body, "poteau", 20.5, 49.5, sx * 11.5, z, 2.3, "beam_d")
            V.octo4_y(body, "chapiteau", 49.5, 52, sx * 11.5, z, 2.8, "beam_d")
            V.octo4_y(body, "chapiteau_or", 47.8, 49.9, sx * 11.5, z, 2.6, "gold")
            body.box("poteau_pied", (sx * 11.5 - 2.7, 18.5, z - 2.7), (sx * 11.5 + 2.7, 20.5, z + 2.7), "brass")
    # 1.53 (V2, passe 3) : charpente de grosses poutres sombres (case 18) : longrines plus fortes, bouts avant en gros
    # blocs cerclés d'or, d'où pend la lanterne avant ; l'avant du toit reste à jour (la toile ne couvre que l'arrière)
    for sx in (-1, 1):
        body.box("longrine", (sx * 11.5 - 2.4, 51.6, -29.0), (sx * 11.5 + 2.4, 56.0, 24.0), "beam_d")
        # 1.54 (V2l) : revue V1j : bouts en gros blocs (6,2 x 6,2 px) cerclés d'or, deux canons à gueule dorée de
        # trois-quarts : ramenés à peu près à la section de la longrine (5,0 x 5,2 px, 0,1 px de plus qu'elle de chaque
        # côté pour que leurs faces ne se confondent pas), sans bague d'or ; le dessous reste au crochet de la lanterne
        body.box("longrine_bout", (sx * 11.5 - 2.5, 51.4, -33.0), (sx * 11.5 + 2.5, 56.6, -28.9),
                 {"*": "wood_d", "north": "wood_d+crate"})
        body.box("longrine_ar", (sx * 11.5 - 2.8, 51.2, 24.0), (sx * 11.5 + 2.8, 55.9, 25.6), "wood_d")
    for z in (-27.5, -8.0, 20.0):
        body.box("traverse", (-9.1, 52.2, z - 1.7), (9.1, 55.4, z + 1.7), "beam_d")
    for sx in (-1, 1):
        body.box("console", (sx * 11.5 - 1.0, 47.0, -11.5), (sx * 11.5 + 1.0, 52, -9.5), "beam_d",
                 rot=(-35, 0, 0), origin=(sx * 11.5, 52, -9.5))

    # ------------------------------------------------------------ auvent rouge plat et franges festonnées
    # 1.51 (V2, passe 2) : comme sur la case 18, un auvent de toile rouge PLAT posé sur la charpente des quatre
    # poteaux (plus de capote arrondie), bordé d'un galon d'or ; tout autour pend une frange festonnée : une bande de
    # toile, puis des festons arrondis (un pan large et court, un pan étroit et plus long au milieu). L'avant est dans
    # cloth_0 (le dessus), les côtés dans cloth_1 et cloth_2, l'arrière, plus profond, dans cloth_3 (pivots inchangés).
    # 1.53 (V2, passe 3) : la toile ne couvre plus que l'arrière du toit, depuis la traverse des poteaux du milieu
    # (case 18 : poutres nues à l'avant, toile rouge drapée derrière), et ses pans tombent plus bas en lambeaux inégaux
    AX, AZ0, AZ1, AY = 15.4, -11.2, 27.2, 56.0
    DRAPE_Z = 13.0  # 1.54 (V2l) : début du drapé profond des flancs

    def frange(g, nm, axis, c0, c1, lo, hi, y_top, band, pitch=5.0, mat="cloth", drop=3.2, lambeaux=None,
               galon_ext=(0.05, 0.05)):
        n = max(1, int(round((hi - lo) / pitch)))
        pw = (hi - lo) / n

        def boite(nom, u0, u1, ya, yb, e=0.0, m=mat):
            if axis == "z":
                return g.box(nom, (c0 + e, ya, u0), (c1 + e, yb, u1), m, seed=0)
            return g.box(nom, (u0, ya, c0 + e), (u1, yb, c1 + e), m, seed=0)

        yb = y_top - band
        boite(nm, lo, hi, yb, y_top, m={"*": mat, "down": "cloth_flat"})
        d = 0.5 * (c1 - c0) + 0.12
        boite(nm + "_galon", lo - galon_ext[0], hi + galon_ext[1], y_top - 1.3, y_top - 0.3, e=-d if c0 < 0 else d,
              m="gold")
        for k in range(n):
            u0 = lo + k * pw
            # lambeaux : (bas du pan large, bas du pan étroit) sous la bande, par pan ; sinon festons réguliers
            f, d = lambeaux(k, u0, u0 + pw) if lambeaux else (1.6, drop)
            boite("%s_feston_%d" % (nm, k), u0 + 0.15, u0 + pw - 0.15, yb - f, yb + 0.05, e=0.08 * (1 if k % 2 else -1))
            boite("%s_pointe_%d" % (nm, k), u0 + pw * 0.27, u0 + pw * 0.73, yb - d, yb - f + 0.05, e=0.08 * (-1 if k % 2 else 1))

    top = body.group("cloth_0", (0, 57.4, 6.0))
    top.box("auvent", (-AX, AY, AZ0), (AX, AY + 1.0, AZ1), {"*": "cloth", "down": "cloth_flat"})
    for k, (za, zb) in enumerate(((AZ0 - 0.3, AZ0 + 0.5), (AZ1 - 0.5, AZ1 + 0.3))):
        top.box("auvent_galon_%d" % k, (-AX - 0.3, AY + 0.6, za), (AX + 0.3, AY + 1.4, zb), "gold")
    for sx in (-1, 1):
        top.box("auvent_galon_flanc", (sx * AX - 0.5 if sx > 0 else -AX - 0.3, AY + 0.6, AZ0 + 0.5),
                (AX + 0.3 if sx > 0 else -AX + 0.5, AY + 1.4, AZ1 - 0.5), "gold")
    # lambeaux inégaux (bas du pan large, bas du pan étroit, en px sous la bande), plus courts au-dessus de la
    # lanterne du flanc gauche (z de 0 à 10) pour qu'elle se balance sans les toucher
    LAMB = ((2.6, 5.4), (1.8, 3.6), (3.4, 6.6), (2.2, 4.4), (1.6, 5.8), (3.0, 4.2), (2.4, 6.2))

    def lamb_flanc(lant):
        def f(k, u0, u1):
            if lant and u1 > -0.6 and u0 < 10.6:
                return (1.6, 2.4)
            return LAMB[k % len(LAMB)]
        return f

    # bord avant de la toile, entre les longrines, au-dessus de la traverse des poteaux du milieu
    frange(top, "frange_av", "x", AZ0 - 0.6, AZ0, -8.2, 8.2, AY, 3.6, pitch=4.1, lambeaux=lambda k, a, b: LAMB[(k + 3) % 7])
    for sx, nm in ((-1, "cloth_1"), (1, "cloth_2")):
        x0 = -AX if sx < 0 else AX - 0.6
        side = body.group(nm, (-13.7 if sx < 0 else 13.7, 57.0, 10.0))
        # 1.54 (V2l) : revue V1j : drapé trop court (21 % de la hauteur à l'écran contre 38 % sur la photo) : sur
        # l'arrière du flanc (z de 13 à 26,8), la bande tombe de 14 px au lieu de 5, festons gardés en dessous. Elle
        # commence à z = 13 : la toile soulevée de 10° passe encore à 0,8 px de la lanterne du flanc (z de 1,5 à 8,5)
        frange(side, "frange", "z", x0, x0 + 0.6, AZ0 + 0.4, DRAPE_Z, AY, 5.0, pitch=5.3, lambeaux=lamb_flanc(sx < 0))
        frange(side, "drape", "z", x0, x0 + 0.6, DRAPE_Z, AZ1 - 0.4, AY, 14.0, pitch=5.3, lambeaux=lamb_flanc(False),
               galon_ext=(-0.05, 0.05))
    rear = body.group("cloth_3", (0, 57.0, 27.0))

    def lamb_ar(k, u0, u1):
        # au droit des poteaux arrière, des pans courts : la toile soulevée par le vent passe devant eux sans les toucher
        if u0 < -9.0 or u1 > 9.0:
            pw = u1 - u0
            return (1.6, 2.8) if (u0 + 0.27 * pw < -9.0 or u0 + 0.73 * pw > 9.0) else (min(3.4, LAMB[(k + 1) % 7][0]), LAMB[(k + 1) % 7][1])
        return LAMB[(k + 1) % 7]

    frange(rear, "frange_ar", "x", AZ1, AZ1 + 0.6, -AX, AX, AY, 10.0, pitch=4.85, lambeaux=lamb_ar)

    # ------------------------------------------------------------ guirlandes d'or et lanternes
    # 1.50.0 (équipe V2, passe de fidélité ; 1.50.1 : chaînes encore épaissies comme sur la case) : maillons plus gros, festons doubles sous l'avant du toit et pendeloques
    # d'or, toujours dans les groupes chain_* (aucun os nouveau)
    def feston(g, nm, p0, p1, sag, n, size=1.3):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        for k in range(1, n):
            t = k / n
            q = p0 + (p1 - p0) * t
            q[1] -= sag * 4 * t * (1 - t)
            sz = size if k % 2 == 0 else size * 0.7
            g.box("%s_%d" % (nm, k), tuple(q - sz / 2), tuple(q + sz / 2), "gold" if k % 2 == 0 else "brass", seed=0)

    def pendeloque(g, nm, top, n=3):
        x, y, z = top
        for k in range(n):
            sz = 0.8 if k % 2 == 0 else 1.1
            g.box("%s_%d" % (nm, k), (x - sz / 2, y - 1.1 * (k + 1), z - sz / 2), (x + sz / 2, y - 1.1 * k, z + sz / 2),
                  "brass" if k % 2 == 0 else "gold", seed=0)
        g.box(nm + "_goutte", (x - 0.9, y - 1.1 * n - 1.8, z - 0.9), (x + 0.9, y - 1.1 * n, z + 0.9), "gold", seed=0)

    # 1.51 (V2, passe 2) : guirlandes simples, une pendeloque au creux (sans les festons doubles)
    # 1.54 (V2l) : revue V1j : maillons détachés (jusqu'à 2,05 px de vide) : guirlandes jointives (V.garland,
    # jointif), petits maillons de 0,9 fois les gros (0,7 avant : 1,54 px au lieu de 1,98)
    g0 = V.garland(body, "0", (-11.5, G_Y, G_AV_Z), (-11.5, G_Y, -10.6), G_SAG, size=2.2, jointif=True, petit=0.9)
    pendeloque(g0, "pendeloque", (-11.5, G_Y - G_SAG - 0.6, (G_AV_Z - 10.6) / 2))
    # 1.54 (V2f) : petite guirlande du flanc arrêtée à z = 0,8 (3,5 avant, 5 maillons au lieu de 7) : son dernier
    # maillon était de 0,8 px dans le chapeau de la lanterne du flanc, au repos
    V.garland(body, "1", (-11.5, 51.2, -5.4), (-11.5, 51.2, 0.8), 4.5, size=2.1, jointif=True, petit=0.9)
    g2 = V.garland(body, "2", (11.5, G_Y, G_AV_Z), (11.5, G_Y, -10.6), G_SAG, size=2.2, jointif=True, petit=0.9)
    pendeloque(g2, "pendeloque", (11.5, G_Y - G_SAG - 0.6, (G_AV_Z - 10.6) / 2))
    g3 = V.garland(body, "3", (-G3_X, 51.6, -27.1), (G3_X, 51.6, -27.1), 5.0, size=2.3, jointif=True, petit=0.9)
    for k in range(3):
        xa, xb = -G3_X + k * 2 * G3_X / 3, -G3_X + (k + 1) * 2 * G3_X / 3
        feston(g3, "feston_%d" % k, (xa, 50.5, -26.95), (xb, 50.5, -26.95), 2.6, FEST_N, size=1.5)
    pendeloque(g3, "pendeloque_c", (0.2, 51.6 - 5.0 - 0.85, -27.1), n=3)
    # 1.54 (V2f) : la lanterne avant dans un pendule swing_0 au même crochet (MontureBalancier, docs/MONTURES.md).
    # Celle du flanc reste fixe (son ancien balancement) : au bout du cône son pied entre dans la corniche de l'armoire
    # et son chapeau dans la frange et la petite guirlande du flanc
    # 1.54 (V2g) : crochet reculé de 0,9 px le long du bout de la longrine et anneau raccourci de 1 px (lanterne 1 px
    # plus haute) : en freinage sur la pente de +4,8 px, penchée en avant-droite au bout du cône, la lanterne entrait
    # de 1,09 px dans le rouleau de selle du sanglier ; elle le frôle maintenant sans y entrer
    # 1.54 (V2n) : contre-revue A2k : verres éclaircis, un cœur crème par carreau (v2lib, « window_lanterne ») :
    # aucun pixel des lanternes ne passait 230 en jeu, contre 16 à 17 % sur la photo
    hook = (-11.5, 51.4, L0_Z)
    V.lantern(body.group("swing_0", hook), "0", hook, size=7.0, height=10.0, hang=L0_HANG, glow="0",
              win="window_lanterne")
    V.lantern(body, "1", (-11.5, 52.0, 5.0), size=7.0, height=10.0, hang=4.0, glow="1", win="window_lanterne")

    # ------------------------------------------------------------ brancards jusqu'au sanglier
    # 1.50.0 (équipe V2, passe de fidélité) : les brancards forment un sous-groupe de shaft (même pivot) et s'arrêtent
    # juste après le repère hitch_0 au lieu de filer loin devant
    # 1.53 (V2) : brancards plus bas et plus écartés, hors du volume que balaie le sanglier de 1.51.5 (garrot plus haut,
    # plaques de flanc, pattes plus fortes) au repos, au pas, au trot, au galop et en virage : sous son ventre (y < 10)
    # et à BR_X du milieu, à 0,6 px au moins de ses pattes même quand il tourne sur place (articulation de 14°) et que
    # les brancards ne suivent qu'à moitié (MontureRig : lacet du timon = -articulation / 2)
    sh = body.group("shaft", (0, 12.5, -24.0))
    br = sh.group("brancards", (0, 12.5, -24.0))
    for sx in (-1, 1):
        x = sx * BR_X
        br.box("brancard", (x - 1.0, BR_Y, BR_Z), (x + 1.0, BR_Y + 2.0, -21.8), "beam")
        br.box("brancard_bout", (x - 1.3, BR_Y - 0.3, BR_Z - 2.0), (x + 1.3, BR_Y + 2.3, BR_Z + 0.4), "brass")
        xo = x + sx * 1.0
        br.box("anneau", (xo - 0.2 if sx > 0 else xo - 1.4, BR_Y + 0.2, BR_Z + 6.0), (xo + 1.4 if sx > 0 else xo + 0.2, BR_Y + 2.6, BR_Z + 8.0),
               "brass")
        br.box("chaine_trait", (x - 0.4, BR_Y + 2.0, BR_Z + 7.5), (x + 0.4, BR_Y + 2.8, -25.0), "iron_plain")
    # 1.53 (V2e) : palonnier un peu en retrait des brancards (mêmes faces dessus, dessous, arrière et bouts : il
    # scintillait dans leurs bouts arrière)
    sh.box("palonnier", (-BR_X - 0.95, BR_Y + 0.05, -23.6), (BR_X + 0.95, BR_Y + 1.95, -21.85), "beam_d")
    root.marker("hitch_0", HITCH)

    # ------------------------------------------------------------ roues
    for sx, nm in ((-1, "fl"), (1, "fr")):
        cx = sx * 15.0
        st = root.group("steer_" + nm, (cx, 7.05, -10.0))
        # 1.53 (V2d) : roues de la photo : jante de bois épaisse à crampons de bois clair cerclés de plaques d'or,
        # rayons d'or épais, platine d'or en étoile, chapeau de fer et boulon (span = 7 - 0,6 x 2 : rayon lu par le
        # jeu inchangé) ; 1.53 (V2e) : platine à 0,25 px du flanc et non 0,2 (les faces du moyeu à 45°)
        V.wheel_lug(st, nm, (cx, 7.05, -10.0), 7.0, 3.4, 5.8, lugs=8, rim_th=2.4, recess=0.5, lug="wood", rim="wood_d",
                    clamp="gold", clamp_len=1.0, spoke_w=1.3, spoke_t=0.9, hub_r=1.6, hub_x=0.4, plate="gold",
                    plate_s=3.6, plate_x=0.25, star=True, cap="iron", cap_s=1.8, cap_x=0.8, bolt="steel", bolt_s=0.9,
                    bolt_x=1.2)
    root.box("essieu_av", (-13.3, 6.3, -10.7), (13.3, 7.7, -9.3), "iron")
    root.box("sellette", (-9, 7.7, -12.5), (9, 9.0, -7.5), "wood_d")
    for sx, nm in ((-1, "bl"), (1, "br")):
        # 1.53 (V2d) : même roue en grand (span = 9 - 0,6 x 2,4 : rayon lu par le jeu inchangé)
        V.wheel_lug(root, nm, (sx * 16.0, 9.05, 13.0), 9.0, 4.2, 7.56, lugs=8, rim_th=2.8, recess=0.6,
                    lug="wood", rim="wood_d", clamp="gold", clamp_len=1.4, spoke_w=1.6, spoke_t=1.1, hub_r=2.0,
                    plate="gold", plate_s=4.6, star=True, cap="iron", cap_s=2.4, cap_x=0.9, bolt="steel", bolt_s=1.1,
                    bolt_x=1.4)
    root.box("essieu_ar", (-14, 8.3, 12.3), (14, 9.7, 13.7), "iron")
    for sx in (-1, 1):
        body.box("ressort", (sx * 10.5 - 0.9, 9.7, 8.0), (sx * 10.5 + 0.9, 10.5, 18.0), "iron_plain")
        # garde-roue doré au-dessus de la grande roue
        for k, a in enumerate((-45, -15, 15, 45)):
            body.box("garde_roue_%d" % k, (sx * 16.0 - 2.6, 19.4, 13.0 - 2.9), (sx * 16.0 + 2.6, 20.6, 13.0 + 2.9),
                     "gold" if k % 2 else "wood", rot=(a, 0, 0), origin=(sx * 16.0, 9.0, 13.0))

    # ------------------------------------------------------------ places
    body.marker("seat_0", (-5.0, 22.0, -18.5))
    body.marker("seat_1", (5.0, 22.0, -18.5))
    return m


FICHE = {
    "id": ID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.2, 3.6],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 3.0, "course": 6.0, "acceleration": 2.0, "virage": 4.0, "recul": 1.5},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 8.5, "hauteur": 3.4},
    "sons": {
        "pas": "medievalships:vehicle.wood.wheel_creak",
        "cri": "medievalships:vehicle.caravan.grelots",
        "souffle": "medievalships:vehicle.caravan.luggage",
        "meca": "medievalships:vehicle.wood.axle_squeak",
    },
    "attelage": {"animal": "sanglier_mecanique", "nombre": 1,
                 "positions": [[round(HITCH[0] / 16, 4), round(HITCH[1] / 16, 4), round(HITCH[2] / 16, 4)]]},
}

VUE = dict(az=34, dist=11.5, eye_h=2.3, look_h=1.85, fov=34, mid_h=1.8, center=(0, 0, 0.3))
POSE = {}
POSES_EXTREMES = [
    # 1.53 (V2) : bornes du jeu (MontureRig) : roues braquées de 25° au plus, brancards de la moitié de l'articulation
    # du sanglier (15° au plus)
    ("roues avant braquées (25°), brancards suivant le sanglier (7,5°)", {"steer_fl": (0, 25, 0), "steer_fr": (0, 25, 0),
                                                                        "shaft": (0, 7.5, 0)}),
    # 1.53 (V2c) : le jeu relève ou abaisse les brancards vers le poitrail du sanglier (6,6° pour 0,3 bloc de dénivelé
    # avec les brancards longs), en plus du braquage
    ("brancards relevés (6,6°) et braqués (7,5°)", {"shaft": (6.6, 7.5, 0)}),
    ("brancards abaissés (-6,6°) et braqués (-7,5°)", {"shaft": (-6.6, -7.5, 0)}),
    ("lanternes et guirlandes en balancement (25°)", {"lantern_0": (25, 0, 0), "lantern_1": (-25, 0, 18),
                                                      "chain_0": (0, 0, 20), "chain_3": (25, 0, 0)}),
    ("toile soulevée par le vent", {"cloth_1": (0, 0, -18), "cloth_2": (0, 0, 18), "cloth_3": (18, 0, 0)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
