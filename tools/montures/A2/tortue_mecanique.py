"""#10 tortue_mecanique : tortue mécanique, deux places, allure rampante (équipe A2, 1.50.0).

D'après la case 10 de la planche : tortue massive, large et basse ; carapace en dôme de huit gradins fins aux coins coupés,
écailles vert olive et brunes à joints sombres : une rangée d'écailles marginales fauves en saillie (relevée à l'avant au-dessus de la tête, basse sur
les flancs), un étage moyen vert, un étage supérieur au motif ocre, et dessus un tapis de cuir brun avec un coussin rouge
sombre et un coffre d'acier gris à moraillon doré ; sur le flanc une chaudière au hublot orange à trois fentes,
encadrée d'une roue dentée dorée (gear_x_1 / gear_x_2, qui tourne autour du hublot), et derrière elle un caisson
brun à nervures ; grosse tête carrée brun fauve, moussue sur le dessus, narines en fente, oeil de verre à reflet,
boulon d'acier à la charnière de la mâchoire ; pattes en colonnes, moussues en haut, quatre griffes pâles devant ;
queue minuscule. La carapace est cerclée d'une bande d'acier rivetée (brief : « carapace verte cerclée de métal »).

Deux places (seat_0 devant, seat_1 derrière, 14,8 px d'écart : les jambes du cavalier arrière passent au-dessus du
coussin avant). Deux évents de laiton derrière les chaudières (smoke_0, smoke_1) : la planche n'en montre pas, la
fumée de vapeur reste légère.
"""
import montlib

ID = "tortue_mecanique"

MATS = {
    # peau brun-olive ; écailles vert olive et brunes à joints sombres, sans mouchetis (case 10)
    "skin": ("shell", dict(base="7a6242", spots=[("6a5438", 0.20, 2, 3), ("706a3c", 0.10, 2, 3)])),
    "skin_moss": ("shell", dict(base="6a6834", spots=[("5c5a2c", 0.20, 2, 3)])),
    "skin_light": ("shell", dict(base="9c8460", spots=[("8a7452", 0.18, 2, 3)])),
    "skin_dark": ("shell", dict(base="52402a", spots=[("463624", 0.18, 2, 3)])),
    "skin_leg": ("shell", dict(base="7c6242", spots=[("6a5438", 0.20, 2, 3), ("6a6636", 0.10, 2, 3)])),
    "shell": ("shell", dict(base="5a5a28", spots=[("4e4e22", 0.18, 2, 4)], joints=(6, 4), joint_k=0.6)),
    "shell_top": ("shell", dict(base="66562a", spots=[("5a4c24", 0.16, 2, 4), ("5e5e2a", 0.12, 2, 4)], joints=(6, 4), joint_k=0.6)),
    "shell_light": ("shell", dict(base="6e6c34", spots=[("62602e", 0.18, 2, 3)], joints=(4, 3), joint_k=0.62)),
    "scute": ("shell", dict(base="9a7c4e", spots=[("886c42", 0.18, 2, 3)])),
    "ochre": ("plain", dict(base="b88e2c", noise=5)),
    "pad": ("leather", dict(base="745030", stitch_col="b89064")),
    "cushion": ("leather", dict(base="7a3220", stitch_col="b0704a")),
    "mech": ("leather", dict(base="5e3c22", stitch=False)),
    "mech_dark": ("leather", dict(base="45291a", stitch=False)),
    "box": ("metal", dict(base="6e675e", spots=[("615a52", 0.10, 2, 3)])),
    "box_dark": ("metal", dict(base="4a443e", rivets=False)),
    "nose_dark": ("plain", dict(base="2e2216", noise=2)),
}

LEG_X = 9.4
LEG_Z = {"f": -8.2, "b": 8.4}


def build():
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.83)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 12, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ corps de chair sous la carapace (les pattes y entrent)
    # le bas du ventre est étroit : les pieds, qui remontent quand la patte balance, passent à côté
    m.box(B, "ventre", (-12.2, 9.0, -13.0), (12.2, 12.2, 13.4), "skin_dark")
    m.box(B, "ventre_bas", (-5.6, 6.0, -12.0), (5.6, 9.0, 12.4), "skin_dark")
    # ------------------------------------------------------------------ étage moyen de la carapace, avec l'échancrure du cou
    # bord de la carapace biseauté à 45° jusqu'au premier gradin du dôme
    m.rbox(B, "carapace", (-13.8, 12.0, -11.4), (13.8, 16.6, 15.6), "shell", c=1.0, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(B, "carapace_avant_" + s, (min(sx * 7.4, sx * 13.8), 12.0, -15.6), (max(sx * 7.4, sx * 13.8), 16.6, -11.4), "shell")
    m.box(B, "carapace_nuque", (-7.4, 17.4, -15.6), (7.4, 18.6, -13.4), "shell")
    # ------------------------------------------------------------------ écailles marginales fauves en saillie
    for s, sx in (("l", -1), ("r", 1)):
        # flancs : huit écailles, hauteurs alternées
        for i in range(8):
            z0 = -14.0 + i * 3.6
            y0 = 10.8 if i % 2 == 0 else 11.2
            y1 = 13.2 if i % 2 == 0 else 12.9
            m.box(B, "ecaille_%s%d" % (s, i), (min(sx * 13.6, sx * 16.0), y0, z0), (max(sx * 13.6, sx * 16.0), y1, z0 + 3.3), "scute")
        # coins arrière
        m.box(B, "ecaille_coin_ar_" + s, (min(sx * 13.2, sx * 15.6), 11.0, 15.0), (max(sx * 13.2, sx * 15.6), 13.6, 17.2), "scute")
        # avant : les écailles remontent vers la nuque (au-dessus de la tête)
        m.box(B, "ecaille_coin_av_" + s, (min(sx * 13.6, sx * 15.8), 11.4, -16.6), (max(sx * 13.6, sx * 15.8), 14.0, -14.0), "scute")
        m.box(B, "ecaille_av3_" + s, (min(sx * 11.2, sx * 14.2), 12.8, -17.4), (max(sx * 11.2, sx * 14.2), 15.6, -14.8), "scute")
        m.box(B, "ecaille_av2_" + s, (min(sx * 7.7, sx * 11.0), 14.8, -18.0), (max(sx * 7.7, sx * 11.0), 17.6, -15.4), "scute")
        m.box(B, "ecaille_av1_" + s, (min(sx * 3.9, sx * 7.5), 17.6, -18.2), (max(sx * 3.9, sx * 7.5), 20.0, -15.4), "scute")
        m.box(B, "ecaille_av0_" + s, (min(sx * 0.15, sx * 3.7), 18.0, -18.2), (max(sx * 0.15, sx * 3.7), 20.4, -15.4), "scute")
    # arrière : sept écailles
    for i in range(7):
        x0 = -13.0 + i * 3.75
        y1 = 13.8 if i % 2 == 0 else 13.4
        m.box(B, "ecaille_ar%d" % i, (x0, 11.2, 15.6), (x0 + 3.5, y1, 17.8), "scute")
    # ------------------------------------------------------------------ étages supérieurs en gradins, motif ocre
    # dôme arrondi : huit gradins de 0,875 px dont la largeur suit un quart d'ellipse ; chaque gradin a les coins coupés
    # en deux crans (un bloc large et court, un bloc moyen, un bloc étroit et long)
    DY = 0.875
    HW = (12.6, 12.4, 12.1, 11.6, 11.0, 10.3, 9.5, 8.6)
    ZF = (-13.4, -13.1, -12.7, -12.2, -11.6, -10.9, -10.1, -9.4)
    ZB = (14.8, 14.6, 14.3, 13.9, 13.4, 12.9, 12.4, 11.8)
    for k in range(8):
        y0, y1 = 16.6 + k * DY, 16.6 + (k + 1) * DY
        c = 2.0 if k < 5 else 1.6
        hw, zf, zb = HW[k], ZF[k], ZB[k]
        # chaque marche a l'arête de côté biseautée ; les trois pièces d'un gradin ont des dessus décalés de 0,03 px
        # (aucune face superposée dans le même plan, donc pas de scintillement)
        m.rbox(B, "dome%d" % k, (-hw, y0, zf + c), (hw, y1, zb - c), "shell_top", c=0.35, corners="top")
        m.box(B, "dome%d_mi" % k, (-(hw - c / 2), y0, zf + c / 2), (hw - c / 2, y1 - 0.03, zb - c / 2), "shell_top")
        m.box(B, "dome%d_long" % k, (-(hw - c), y0, zf), (hw - c, y1 - 0.06, zb), "shell_top")
    # motif ocre sur le devant (gradin 3), le haut (gradin 7) et les marches du dôme
    for i, (x0, y0, x1, y1) in enumerate(((-6.0, 19.8, -4.6, 21.6), (-4.6, 19.8, -1.4, 20.6), (-1.4, 20.6, 0.2, 21.6),
                                          (1.6, 19.8, 3.0, 21.6), (3.0, 20.8, 6.2, 21.6))):
        m.box(B, "motif_av%d" % i, (x0, 19.3 + (y0 - 19.8) * 0.38, ZF[3] - 0.15), (x1, 19.3 + (y1 - 19.8) * 0.38, ZF[3]), "ochre")
    for i, (x0, y0, x1, y1) in enumerate(((-5.0, 22.3, -2.2, 23.0), (-0.8, 22.3, 0.8, 23.3), (2.2, 22.3, 5.0, 23.0))):
        m.box(B, "motif_haut%d" % i, (x0, 22.8 + (y0 - 22.3) * 0.7, ZF[7] - 0.15), (x1, 22.8 + (y1 - 22.3) * 0.7, ZF[7]), "ochre")
    for i, (x0, x1) in enumerate(((-6.2, -3.4), (-1.0, 0.8), (3.2, 6.0))):
        m.box(B, "motif_marche%d" % i, (x0, 16.6 + 4 * DY, ZF[3] + 0.1), (x1, 16.6 + 4 * DY + 0.15, ZF[4] - 0.1), "ochre")
    for i, (x0, z0, x1, z1, k) in enumerate(((-10.6, -9.0, -10.35, -6.6, 4), (-10.6, -3.6, -10.35, -2.2, 4),
                                             (10.35, -9.0, 10.6, -6.6, 4), (-9.1, -6.0, -8.65, -4.6, 6),
                                             (8.65, 2.0, 9.1, 3.6, 6))):
        yt = 16.6 + (k + 1) * DY
        m.box(B, "motif_gradin%d" % i, (x0, yt, z0), (x1, yt + 0.15, z1), "ochre")
    # ------------------------------------------------------------------ cerclage d'acier riveté, plaques d'écaille, caissons
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 13.8, sx * 14.2
        lo, hi = min(xi, xo), max(xi, xo)
        # la bande s'interrompt à la chaudière (roue dentée tournante) et au caisson
        m.box(B, "cercle_" + s, (lo, 15.6, -15.8), (hi, 16.6, -0.6), "steel_plain")
        m.box(B, "cercle_ar_" + s, (lo, 15.6, 15.0), (hi, 16.6, 15.8), "steel_plain")
        for i, z in enumerate((-14.2, -10.6, -7.0, -3.4)):
            m.box(B, "cercle_rivet_%s%d" % (s, i), (min(xo, xo + sx * 0.3), 15.8, z), (max(xo, xo + sx * 0.3), 16.4, z + 0.6), "brass")
        m.box(B, "cercle_av_" + s, (min(sx * 7.4, sx * 14.2), 15.6, -16.0), (max(sx * 7.4, sx * 14.2), 16.6, -15.6), "steel_plain")
        m.box(B, "cercle_dos_" + s, (min(sx * 0.2, sx * 14.2), 15.6, 15.6), (max(sx * 0.2, sx * 14.2), 16.6, 16.0), "steel_plain")
        # plaques d'écaille en relief sur l'avant du flanc
        for i, (z0, z1) in enumerate(((-13.6, -8.0), (-7.4, -1.4))):
            m.box(B, "plaque_%s%d" % (s, i), (lo, 12.6, z0), (hi, 15.4, z1), "shell_light")
        # caisson brun à nervures derrière la chaudière
        m.box(B, "caisson_" + s, (min(sx * 12.4, sx * 14.4), 13.4, 10.4), (max(sx * 12.4, sx * 14.4), 18.6, 15.0), "mech")
        for i, z in enumerate((11.1, 12.6, 14.1)):
            m.box(B, "caisson_nervure_%s%d" % (s, i), (min(sx * 14.4, sx * 14.8), 13.6, z), (max(sx * 14.4, sx * 14.8), 18.4, z + 0.6), "mech_dark")
        m.box(B, "caisson_chapeau_" + s, (min(sx * 13.8, sx * 14.9), 18.6, 10.2), (max(sx * 13.8, sx * 14.9), 19.2, 15.2), "bronze")
        m.box(B, "caisson_rivet_%s" % s, (min(sx * 14.8, sx * 15.1), 16.6, 11.75), (max(sx * 14.8, sx * 15.1), 17.2, 12.35), "brass")
        m.box(B, "caisson_rivet2_%s" % s, (min(sx * 14.8, sx * 15.1), 16.6, 13.25), (max(sx * 14.8, sx * 15.1), 17.2, 13.85), "brass")
        # chaudière : hublot orange (glow_1 / glow_2), deux barreaux, fond de bronze sombre, roue dentée qui tourne
        gc = (sx * 14.45, 18.8, 5.0)
        # corps de la chaudière, monté sur les gradins ; hublot au fond sombre
        m.box(B, "chaudiere_corps_" + s, (min(sx * 10.6, sx * 13.8), 15.6, 1.4), (max(sx * 10.6, sx * 13.8), 22.8, 8.6), "mech")
        m.box(B, "chaudiere_chapeau_" + s, (min(sx * 10.4, sx * 13.9), 22.8, 1.2), (max(sx * 10.4, sx * 13.9), 23.4, 8.8), "bronze")
        m.box(B, "hublot_fond_" + s, (min(xi, sx * 13.95), 15.8, 2.0), (max(xi, sx * 13.95), 21.8, 8.0), "mech_dark")
        gl = "glow_" + ("1" if s == "l" else "2")
        m.bone(gl, (sx * 13.9, 18.8, 5.0), B)
        m.box(gl, "chaudiere_feu_" + s, (min(sx * 13.5, sx * 14.0), 16.5, 3.3), (max(sx * 13.5, sx * 14.0), 21.1, 6.7), "glow")
        for i, z in enumerate((4.28, 5.42)):
            m.box(B, "chaudiere_barreau_%s%d" % (s, i), (min(sx * 14.0, sx * 14.25), 16.5, z), (max(sx * 14.0, sx * 14.25), 21.1, z + 0.3), "iron")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, gc, B)
        m.gear(g, "roue_chaudiere_" + s, gc, "x", 4.2, 0.8, mat="gold", teeth=8, segs=12, ring=0.95, tooth=(1.2, 1.0), hub=False)
        # évent de laiton au-dessus de la chaudière, sur le gradin (smoke_0 à gauche, smoke_1 à droite)
        vx = sx * 11.8
        m.box(B, "event_pied_" + s, (vx - 0.9, 23.4, 4.1), (vx + 0.9, 24.0, 5.9), "bronze")
        m.box(B, "event_" + s, (vx - 0.55, 24.0, 4.55), (vx + 0.55, 25.6, 5.45), "brass")
        m.box(B, "event_bouche_" + s, (vx - 0.75, 25.6, 4.35), (vx + 0.75, 26.1, 5.65), "steel_dark")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (vx, 26.3, 5.0), B)
    # ------------------------------------------------------------------ tapis, deux coussins, coffre d'acier
    m.bone("saddle", (0, 24, 2), B)
    S = "saddle"
    m.box(S, "tapis", (-7.6, 23.6, -9.6), (7.6, 24.8, 14.0), "pad")
    m.box(S, "tapis_bord_av", (-7.8, 23.4, -10.0), (7.8, 24.6, -9.4), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_bord_" + s, (min(sx * 7.6, sx * 8.0), 23.0, -9.6), (max(sx * 7.6, sx * 8.0), 24.6, 14.0), "leather_dark")
        # sangles de cuir qui tiennent le tapis, descendues sur les gradins
        for i, z in enumerate((-3.0, 9.6)):
            m.box(S, "sangle_tapis_%s%d" % (s, i), (min(sx * 8.6, sx * 9.0), 22.0, z), (max(sx * 8.6, sx * 9.0), 23.8, z + 1.2), "strap")
            m.box(S, "sangle_gradin_%s%d" % (s, i), (min(sx * 9.0, sx * 10.8), 22.0, z), (max(sx * 9.0, sx * 10.8), 22.3, z + 1.2), "strap")
            m.box(S, "sangle_bas_%s%d" % (s, i), (min(sx * 10.8, sx * 11.2), 19.4, z), (max(sx * 10.8, sx * 11.2), 22.3, z + 1.2), "strap")
            m.box(S, "sangle_boucle_%s%d" % (s, i), (min(sx * 11.2, sx * 11.5), 20.2, z - 0.2), (max(sx * 11.2, sx * 11.5), 21.4, z + 1.4), "brass")
    m.box(S, "coussin_0", (-4.4, 24.8, -8.2), (4.4, 26.4, -2.0), "cushion")
    m.box(S, "coussin_0_creux", (-3.4, 26.4, -7.4), (3.4, 26.5, -2.8), "leather_dark")
    m.bone("seat_0", (0, 26.6, -5.0), S)
    m.box(S, "coussin_1", (-4.4, 24.8, 6.8), (4.4, 26.4, 12.8), "cushion")
    m.box(S, "coussin_1_creux", (-3.4, 26.4, 7.6), (3.4, 26.5, 12.0), "leather_dark")
    m.bone("seat_1", (0, 26.6, 9.8), S)
    # coffre d'acier à l'arrière droit, moraillon doré
    m.box(S, "coffre", (4.8, 24.8, 10.4), (9.6, 28.0, 15.0), "box")
    m.box(S, "coffre_couvercle", (4.6, 28.0, 10.2), (9.8, 28.8, 15.2), "box_dark")
    m.box(S, "coffre_coin_av", (4.5, 24.8, 10.1), (5.1, 28.0, 10.7), "box_dark")
    m.box(S, "coffre_coin_ar", (4.5, 24.8, 14.7), (5.1, 28.0, 15.3), "box_dark")
    m.box(S, "coffre_moraillon", (4.3, 26.2, 12.1), (4.8, 28.4, 13.3), "gold")
    m.box(S, "coffre_serrure", (4.1, 26.4, 12.3), (4.3, 27.2, 13.1), "brass")
    m.box(S, "coffre_ferrure", (6.8, 24.8, 10.1), (7.6, 28.0, 10.4), "gold")
    # ------------------------------------------------------------------ cou court sous l'échancrure, grosse tête carrée
    m.bone("neck", (0, 9.8, -11.4), B)
    N = "neck"
    # cou et tête à section octogonale / en trapèze
    m.rbox(N, "cou", (-3.4, 7.4, -18.4), (3.4, 11.8, -10.4), "skin", c=1.2)
    m.rbox(N, "cou_pli", (-3.6, 7.2, -14.4), (3.6, 12.0, -13.4), "skin_dark", c=1.3)
    m.bone("head", (0, 10.4, -17.8), N)
    H = "head"
    m.rbox(H, "crane", (-4.6, 9.4, -28.0), (4.6, 14.3, -17.6), "skin", c=1.6, cb=1.0, corners="all")
    m.box(H, "crane_dessus", (-2.8, 14.3, -27.2), (2.8, 14.6, -18.0), "skin_moss")
    m.rbox(H, "museau", (-4.0, 9.4, -29.2), (4.0, 13.8, -28.0), "skin", c=1.2, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        # narines en fente sur le devant, fente sur le côté du museau
        m.box(H, "narine_" + s, (min(sx * 0.8, sx * 2.4), 11.8, -29.35), (max(sx * 0.8, sx * 2.4), 12.4, -29.2), "nose_dark")
        m.box(H, "fente_" + s, (min(sx * 4.6, sx * 4.75), 12.0, -26.6), (max(sx * 4.6, sx * 4.75), 12.6, -24.8), "nose_dark")
        # oeil de verre à reflet dans un cadre sombre
        m.box(H, "oeil_cadre_" + s, (min(sx * 4.6, sx * 4.8), 10.8, -24.0), (max(sx * 4.6, sx * 4.8), 13.6, -20.8), "mech_dark")
        m.box(H, "oeil_" + s, (min(sx * 4.8, sx * 4.95), 11.2, -23.6), (max(sx * 4.8, sx * 4.95), 13.2, -21.2), "glass")
        # boulon d'acier à la charnière de la mâchoire
        m.box(H, "boulon_plaque_" + s, (min(sx * 4.6, sx * 4.9), 10.0, -20.2), (max(sx * 4.6, sx * 4.9), 12.2, -18.2), "steel_plain")
        m.box(H, "boulon_" + s, (min(sx * 4.9, sx * 5.15), 10.6, -19.7), (max(sx * 4.9, sx * 5.15), 11.6, -18.7), "iron")
        m.box(H, "commissure_" + s, (min(sx * 4.6, sx * 4.75), 9.3, -22.2), (max(sx * 4.6, sx * 4.75), 9.8, -20.6), "nose_dark")
    m.bone("jaw", (0, 9.4, -20.4), H)
    m.box("jaw", "machoire", (-4.3, 7.0, -29.4), (4.3, 9.4, -20.4), "skin_light")
    m.box("jaw", "machoire_menton", (-3.8, 6.6, -28.8), (3.8, 7.0, -21.2), "skin")
    # ------------------------------------------------------------------ queue minuscule sous le bord arrière
    m.bone("tail", (0, 6.8, 12.6), B)
    m.rbox("tail", "queue1", (-1.4, 5.6, 12.6), (1.4, 8.0, 15.0), "skin", c=0.6)
    m.bone("tail_2", (0, 6.8, 14.8), "tail")
    m.rbox("tail_2", "queue2", (-1.0, 5.9, 14.6), (1.0, 7.7, 16.4), "skin", c=0.45)
    m.bone("tail_3", (0, 6.8, 16.2), "tail_2")
    m.box("tail_3", "queue3", (-0.6, 6.2, 16.1), (0.6, 7.4, 17.4), "skin_dark")
    # ------------------------------------------------------------------ pattes en colonnes, griffes pâles
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z in LEG_Z.items():
            x = sx * LEG_X
            L = "leg_%s%s" % (fb, s)
            m.bone(L, (x, 9.6, z), "root")
            # pattes en piliers octogonaux : genou moussu en bourrelet, pied plus large
            m.rbox(L, "cuisse_%s%s" % (fb, s), (x - 3.0, 4.4, z - 3.0), (x + 3.0, 9.7, z + 3.0), "skin_leg", c=1.1, axis="y")
            m.rbox(L, "cuisse_mousse_%s%s" % (fb, s), (x - 3.35, 7.6, z - 3.35), (x + 3.35, 9.7, z + 3.35), "skin_moss", c=1.25,
                   axis="y")
            Lo = L + "_low"
            m.bone(Lo, (x, 4.6, z), L)
            m.rbox(Lo, "pied_%s%s" % (fb, s), (x - 3.6, 0.4, z - 3.7), (x + 3.6, 4.8, z + 3.6), "skin_light", c=1.3, axis="y")
            m.box(Lo, "plante_%s%s" % (fb, s), (x - 3.4, 0, z - 3.5), (x + 3.4, 0.4, z + 3.4), "skin_dark")
            for i in range(4):
                cx = x - 2.55 + i * 1.7
                m.box(Lo, "griffe_%s%s%d" % (fb, s, i), (cx - 0.55, 0, z - 4.5), (cx + 0.55, 1.6, z - 3.7), "claw_light")
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ()

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=40, el=12, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.1, 1.7],
    "echelle": 1.0,
    "allure": "rampant",
    "vitesse": {"pas": 1.5, "course": 3.5, "acceleration": 1.0, "virage": 3.0, "recul": 1.0},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 8.5, "hauteur": 2.6},
    "sons": {"pas": "minecraft:entity.turtle.shamble", "cri": "minecraft:entity.turtle.ambient_land",
             "souffle": "minecraft:entity.turtle.shamble_baby", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
