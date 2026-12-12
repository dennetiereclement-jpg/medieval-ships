"""#10 tortue_mecanique : tortue mécanique, deux places, allure rampante (équipe A2, 1.50.0).

D'après la case 10 de la planche : tortue massive, large et basse ; carapace en dôme de huit gradins fins aux coins coupés,
écailles vert olive et brunes à joints sombres : une rangée d'écailles marginales fauves en saillie (relevée à l'avant au-dessus de la tête, basse sur
les flancs), un étage moyen vert, un étage supérieur au motif ocre, et dessus un tapis de cuir brun avec un coussin rouge
sombre et un coffre d'acier gris à moraillon doré ; sur le flanc une chaudière au hublot orange à trois fentes,
encadrée d'une roue dentée dorée (gear_x_1 / gear_x_2, qui tourne autour du hublot), et derrière elle un caisson
brun à nervures ; grosse tête carrée brun fauve, moussue sur le dessus, narines en fente, oeil de verre à reflet,
boulon d'acier à la charnière de la mâchoire ; pattes en colonnes, moussues en haut, quatre griffes pâles devant ;
queue minuscule. La carapace est cerclée d'une bande d'acier rivetée (brief : « carapace verte cerclée de métal »).

Deux places (seat_0 devant, seat_1 derrière, 13,6 px d'écart : les jambes du cavalier arrière passent au-dessus du
coussin avant). Deux évents de laiton au-dessus des chaudières (smoke_0, smoke_1) : la planche n'en montre pas, la
fumée de vapeur reste légère.

1.50.3 (équipe V2) : proportions calées sur la silhouette de la case (rond_v2.py, IoU au même angle) : carapace plus
courte, grand dôme rond en quatre gradins au plan octogonal, moussu, chaudière au milieu du flanc ; tête à bec ; pattes
plus épaisses aux coins, sous le bord d'écailles ; plastron qui remplit le dessous.
"""
import montlib
import rond_v2 as R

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

# 1.50.3 (équipe V2, reprise de la tortue) : pattes aux coins de la carapace, sous le bord (case 10 : écart
# gauche-droite ~23 px, avant-arrière ~20 px, mesurés sur les pieds)
LEG_X = 11.0
LEG_Z = {"f": -10.0, "b": 10.2}

# carapace : centre en z, gradins du dôme (bas, haut, demi-largeur x, avant, arrière, biseau du plan)
CZ = -1.6
GRADINS = ((15.6, 18.6, 12.8, -14.6, 12.4, 4.8, "shell"),
           (18.6, 21.4, 11.2, -13.2, 10.4, 4.4, "shell_top"),
           (21.4, 23.8, 9.4, -11.6, 10.2, 3.6, "shell_top"),
           (23.8, 25.4, 7.4, -9.8, 9.6, 2.8, "shell_light"))


def build():
    # 1.50.3 (équipe V2) : silhouette calée sur la case 10 (rond_v2.py) : carapace plus courte (le bord arrière
    # recule de 3,4 px), grand dôme rond et haut en quatre gradins au plan octogonal, bord d'écailles qui déborde sur
    # les pattes, mousse verte ; tête relevée, plus ronde, à bec ; pattes en colonnes arrondies aux quatre coins
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.83)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 12, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ corps de chair sous la carapace (les pattes y entrent)
    # plastron sombre qui remplit le dessous entre les pattes (case 10) : large entre avant et arrière, étroit vers
    # les pattes, pour que les pieds passent quand elles balancent
    m.rbox(B, "ventre", (-12.6, 8.6, -12.6), (12.6, 12.2, 11.6), "skin_dark", c=3.6, axis="y")
    m.rbox(B, "ventre_bas", (-7.2, 4.8, -11.6), (7.2, 8.6, 10.4), "skin_dark", c=2.4, axis="y")
    m.rbox(B, "ventre_flanc", (-11.0, 7.4, -4.4), (11.0, 8.6, 4.6), "skin_dark", c=1.4, axis="y")
    # ------------------------------------------------------------------ bord de la carapace (plan octogonal), échancrure du cou
    m.rbox(B, "carapace", (-13.8, 12.0, -11.4), (13.8, 15.6, 13.4), "shell", c=5.0, axis="y")
    for s, sx in (("l", -1), ("r", 1)):
        # lobes avant de part et d'autre du cou, coin extérieur coupé comme le reste du bord
        m.rbox(B, "carapace_avant_" + s, (min(sx * 7.4, sx * 13.8), 12.0, -15.6), (max(sx * 7.4, sx * 13.8), 15.6, -10.4), "shell",
               c=3.0, axis="y", corners=[(sx, -1)])
    # ------------------------------------------------------------------ grand dôme rond : quatre gradins au plan octogonal, moussus
    for k, (y0, y1, hx, z0, z1, c, mat) in enumerate(GRADINS):
        m.rbox(B, "dome%d" % k, (-hx, y0, z0), (hx, y1, z1), mat, c=c, axis="y")
        # mousse verte en coussinets sur le rebord de chaque gradin (côté vu et côté opposé, avant)
        for j, (mx, mz) in enumerate(((-0.62, -0.05), (0.55, 0.3), (-0.25, -0.62), (0.3, -0.55))):
            px, pz = mx * hx, CZ + mz * (z1 - z0) / 2
            w = 1.6 + 0.3 * (j % 2)
            m.box(B, "mousse%d_%d" % (k, j), (px - w, y1 - 0.05, pz - w * 0.8), (px + w, y1 + 0.25, pz + w * 0.8), "skin_moss")
    # motif ocre sur le devant du dôme
    for i, (x0, x1, y0, y1) in enumerate(((-5.0, -3.4, 19.4, 21.0), (-3.4, -0.6, 19.4, 20.2), (1.0, 2.4, 19.4, 21.0),
                                          (2.4, 5.0, 20.2, 21.0))):
        m.box(B, "motif_av%d" % i, (x0, y0, GRADINS[1][3] + 0.05), (x1, y1, GRADINS[1][3] + 0.2), "ochre")
    for i, (x0, x1) in enumerate(((-4.0, -1.8), (-0.6, 0.6), (1.8, 4.0))):
        m.box(B, "motif_haut%d" % i, (x0, 22.0, GRADINS[2][3] + 0.05), (x1, 23.0, GRADINS[2][3] + 0.2), "ochre")
    # ------------------------------------------------------------------ écailles marginales fauves en saillie (débordent sur les pattes)
    for s, sx in (("l", -1), ("r", 1)):
        # flancs : sept écailles le long du côté droit du plan, hauteurs alternées
        for i in range(7):
            z0 = -10.8 + i * 3.25
            y0 = 10.8 if i % 2 == 0 else 11.2
            y1 = 13.4 if i % 2 == 0 else 13.0
            m.rbox(B, "ecaille_%s%d" % (s, i), (min(sx * 13.4, sx * 16.0), y0, z0), (max(sx * 13.4, sx * 16.0), y1, z0 + 3.0), "scute",
                   c=0.8, axis="z", corners=[(sx, 1)])
        # coins coupés : deux écailles tournées à 45° (avant et arrière)
        for nm, (cx, cz) in (("ecaille_coin_av_", (sx * 13.0, -14.0)), ("ecaille_coin_ar_", (sx * 13.4, 13.4))):
            ang = 45 * sx * (1 if nm.endswith("av_") else -1)
            m.rbox(B, nm + s, (cx - 1.5, 10.9, cz - 2.0), (cx + 1.5, 13.4, cz + 2.0), "scute", c=0.5, axis="z", corners="top",
                   rot=(0, ang, 0), origin=(cx, 12.0, cz))
        # avant : les écailles remontent vers la nuque, au-dessus de la tête
        m.rbox(B, "ecaille_av3_" + s, (min(sx * 9.6, sx * 12.4), 12.8, -17.4), (max(sx * 9.6, sx * 12.4), 15.6, -14.8), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av2_" + s, (min(sx * 7.0, sx * 9.8), 14.8, -18.0), (max(sx * 7.0, sx * 9.8), 17.6, -15.4), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av1_" + s, (min(sx * 3.9, sx * 7.2), 17.6, -18.2), (max(sx * 3.9, sx * 7.2), 20.0, -15.4), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av0_" + s, (min(sx * 0.15, sx * 3.7), 18.0, -18.2), (max(sx * 0.15, sx * 3.7), 20.4, -15.4), "scute", c=0.5, corners="top")
    # nuque : le premier gradin couvre l'échancrure du cou
    m.box(B, "carapace_nuque", (-7.4, 17.4, -15.6), (7.4, 18.6, -13.4), "shell")
    # arrière : cinq écailles le long du bord arrière
    for i in range(5):
        x0 = -8.0 + i * 3.25
        y1 = 13.6 if i % 2 == 0 else 13.2
        m.rbox(B, "ecaille_ar%d" % i, (x0, 11.0, 13.2), (x0 + 3.0, y1, 15.4), "scute", c=0.5, axis="z", corners="top")
    # ------------------------------------------------------------------ cerclage d'acier riveté (anneau octogonal sous le premier gradin)
    xs, zf, zb, ch = 14.1, -15.9, 13.7, 5.0
    m.box(B, "cercle_av_l", (-xs + ch, 15.0, zf), (-7.4, 15.8, zf + 0.4), "steel_plain")
    m.box(B, "cercle_av_r", (7.4, 15.0, zf), (xs - ch, 15.8, zf + 0.4), "steel_plain")
    m.box(B, "cercle_ar", (-xs + ch, 15.0, zb - 0.4), (xs - ch, 15.8, zb), "steel_plain")
    L45 = ch * 1.4142
    for s, sx in (("l", -1), ("r", 1)):
        m.box(B, "cercle_" + s, (min(sx * xs, sx * (xs - 0.4)), 15.0, zf + ch), (max(sx * xs, sx * (xs - 0.4)), 15.8, zb - ch), "steel_plain")
        for nm, zc, sz in (("cercle_coin_av_", zf + ch / 2, -1), ("cercle_coin_ar_", zb - ch / 2, 1)):
            xc = sx * (xs - ch / 2)
            m.box(B, nm + s, (xc - 0.2, 15.0, zc - L45 / 2), (xc + 0.2, 15.8, zc + L45 / 2), "steel_plain",
                  rot=(0, 45 * sx * sz * -1, 0), origin=(xc, 15.4, zc))
        for i, z in enumerate((-9.4, -6.6, 9.6)):
            m.box(B, "cercle_rivet_%s%d" % (s, i), (min(sx * xs, sx * (xs + 0.3)), 15.1, z), (max(sx * xs, sx * (xs + 0.3)), 15.7, z + 0.6), "brass")
        # plaques d'écaille en relief sur l'avant du flanc, sous la chaudière
        lo, hi = min(sx * 13.8, sx * 14.2), max(sx * 13.8, sx * 14.2)
        for i, (z0, z1) in enumerate(((-10.2, -6.0), (-5.4, 1.8))):
            m.box(B, "plaque_%s%d" % (s, i), (lo, 12.4, z0), (hi, 14.8, z1), "shell_light")
        # caisson brun à nervures derrière la chaudière (avancé avec elle)
        m.rbox(B, "caisson_" + s, (min(sx * 11.6, sx * 13.8), 13.6, 3.4), (max(sx * 11.6, sx * 13.8), 18.8, 8.0), "mech", c=0.6,
               axis="x", corners="top")
        for i, z in enumerate((4.1, 5.4, 6.7)):
            m.box(B, "caisson_nervure_%s%d" % (s, i), (min(sx * 13.8, sx * 14.2), 13.8, z), (max(sx * 13.8, sx * 14.2), 18.4, z + 0.6), "mech_dark")
        m.box(B, "caisson_chapeau_" + s, (min(sx * 11.4, sx * 14.3), 18.8, 3.2), (max(sx * 11.4, sx * 14.3), 19.4, 8.2), "bronze")
        m.box(B, "caisson_rivet_%s" % s, (min(sx * 14.2, sx * 14.5), 16.6, 4.75), (max(sx * 14.2, sx * 14.5), 17.2, 5.35), "brass")
        m.box(B, "caisson_rivet2_%s" % s, (min(sx * 14.2, sx * 14.5), 16.6, 6.05), (max(sx * 14.2, sx * 14.5), 17.2, 6.65), "brass")
        # chaudière arrondie au hublot orange (glow_1 / glow_2), au milieu du flanc comme sur la case
        zc = CZ
        gc = (sx * 14.45, 18.8, zc)
        xi = sx * 13.8
        m.rbox(B, "chaudiere_corps_" + s, (min(sx * 10.4, sx * 13.8), 15.6, zc - 3.6), (max(sx * 10.4, sx * 13.8), 22.8, zc + 3.6), "mech",
               c=1.2, axis="x")
        m.rbox(B, "chaudiere_chapeau_" + s, (min(sx * 10.2, sx * 13.9), 22.8, zc - 3.8), (max(sx * 10.2, sx * 13.9), 23.4, zc + 3.8), "bronze",
               c=1.2, axis="y")
        m.box(B, "hublot_fond_" + s, (min(xi, sx * 13.95), 15.8, zc - 3.0), (max(xi, sx * 13.95), 21.8, zc + 3.0), "mech_dark")
        gl = "glow_" + ("1" if s == "l" else "2")
        m.bone(gl, (sx * 13.9, 18.8, zc), B)
        m.box(gl, "chaudiere_feu_" + s, (min(sx * 13.5, sx * 14.0), 16.5, zc - 1.7), (max(sx * 13.5, sx * 14.0), 21.1, zc + 1.7), "glow")
        for i, dz in enumerate((-0.72, 0.42)):
            m.box(B, "chaudiere_barreau_%s%d" % (s, i), (min(sx * 14.0, sx * 14.25), 16.5, zc + dz), (max(sx * 14.0, sx * 14.25), 21.1, zc + dz + 0.3), "iron")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, gc, B)
        m.gear(g, "roue_chaudiere_" + s, gc, "x", 4.2, 0.8, mat="gold", teeth=8, segs=12, ring=0.95, tooth=(1.2, 1.0), hub=False)
        # évent de laiton au-dessus de la chaudière (smoke_0 à gauche, smoke_1 à droite)
        vx = sx * 11.8
        m.box(B, "event_pied_" + s, (vx - 0.9, 23.4, zc - 0.9), (vx + 0.9, 24.0, zc + 0.9), "bronze")
        R.troncon(m, B, "event_" + s, 24.0, 25.6, vx, zc, (0.55, 0.55), (0.5, 0.5), "brass", n=1)
        m.box(B, "event_bouche_" + s, (vx - 0.75, 25.6, zc - 0.65), (vx + 0.75, 26.1, zc + 0.65), "steel_dark")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (vx, 26.3, zc), B)
    # ------------------------------------------------------------------ tapis épais sur le dôme, deux coussins, coffre d'acier
    m.bone("saddle", (0, 24, 2), B)
    S = "saddle"
    m.rbox(S, "tapis", (-7.6, 25.4, -9.4), (7.6, 27.0, 10.2), "pad", c=0.6, axis="z", corners="top")
    # le tapis retombe devant et derrière sur le gradin du dessous
    m.box(S, "tapis_bord_av", (-7.2, 23.8, -9.8), (7.2, 25.8, -9.2), "leather_dark")
    m.box(S, "tapis_bord_ar", (-7.2, 23.8, 9.6), (7.2, 25.8, 10.2), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_bord_" + s, (min(sx * 7.6, sx * 8.0), 24.6, -9.4), (max(sx * 7.6, sx * 8.0), 26.6, 10.2), "leather_dark")
        # sangles de cuir qui tiennent le tapis, descendues sur les gradins
        for i, z in enumerate((-6.4, 4.4)):
            m.box(S, "sangle_tapis_%s%d" % (s, i), (min(sx * 8.2, sx * 9.6), 23.6, z), (max(sx * 8.2, sx * 9.6), 24.0, z + 1.2), "strap")
            m.box(S, "sangle_gradin_%s%d" % (s, i), (min(sx * 9.4, sx * 9.8), 21.2, z), (max(sx * 9.4, sx * 9.8), 23.8, z + 1.2), "strap")
            m.box(S, "sangle_boucle_%s%d" % (s, i), (min(sx * 9.8, sx * 10.1), 21.8, z - 0.2), (max(sx * 9.8, sx * 10.1), 23.0, z + 1.4), "brass")
    # coussin avant raccourci derrière : les jambes du cavalier arrière passent au-dessus
    m.rbox(S, "coussin_0", (-4.6, 27.0, -8.4), (4.6, 28.4, -3.2), "cushion", c=0.6, axis="z", corners="top")
    m.box(S, "coussin_0_creux", (-3.4, 28.4, -7.6), (3.4, 28.5, -4.0), "leather_dark")
    m.bone("seat_0", (0, 28.6, -5.0), S)
    m.rbox(S, "coussin_1", (-4.4, 27.0, 5.6), (4.4, 28.4, 10.2), "cushion", c=0.6, axis="z", corners="top")
    m.box(S, "coussin_1_creux", (-3.4, 28.4, 6.4), (3.4, 28.5, 9.4), "leather_dark")
    m.bone("seat_1", (0, 28.6, 8.6), S)
    # coffre d'acier à l'arrière droit, sur le tapis, moraillon doré
    m.rbox(S, "coffre", (4.8, 27.0, 6.4), (9.4, 28.4, 10.2), "box", c=0.4, axis="z", corners="top")
    m.box(S, "coffre_couvercle", (4.6, 28.4, 6.2), (9.6, 29.0, 10.4), "box_dark")
    m.box(S, "coffre_moraillon", (4.3, 27.4, 7.8), (4.8, 28.8, 9.0), "gold")
    m.box(S, "coffre_serrure", (4.1, 27.6, 8.0), (4.3, 28.2, 8.8), "brass")
    m.box(S, "coffre_ferrure", (6.8, 27.0, 6.1), (7.6, 28.4, 6.4), "gold")
    # ------------------------------------------------------------------ cou court sous l'échancrure, tête ronde à bec, relevée
    m.bone("neck", (0, 9.8, -11.4), B)
    N = "neck"
    m.rbox(N, "cou", (-3.4, 7.4, -18.4), (3.4, 12.0, -10.4), "skin", c=1.4)
    m.rbox(N, "cou_pli", (-3.6, 7.2, -14.4), (3.6, 12.2, -13.4), "skin_dark", c=1.5)
    HU = 0.0
    with m.offset((0, HU, 0), pivots=True):
        m.bone("head", (0, 10.4, -17.8), N)
        H = "head"
        # crâne rond : section octogonale, dessus bombé moussu
        m.rbox(H, "crane", (-4.6, 9.4, -27.6), (4.6, 14.3, -17.6), "skin", c=1.9, cb=1.2, corners="all")
        m.rbox(H, "crane_dessus", (-3.2, 14.3, -26.6), (3.2, 14.75, -19.6), "skin_moss", c=0.4, axis="z", corners="top")
        # bec corné : le haut du museau avance et retombe sur la mâchoire
        m.rbox(H, "museau", (-4.0, 9.8, -29.6), (4.0, 14.0, -27.6), "skin", c=1.4, corners="top")
        m.rbox(H, "bec", (-2.8, 8.6, -30.8), (2.8, 12.8, -29.0), "skin_dark", c=1.0, corners="top")
        m.box(H, "bec_pointe", (-1.5, 8.0, -31.0), (1.5, 9.2, -29.6), "skin_dark")
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "narine_" + s, (min(sx * 0.7, sx * 1.9), 11.6, -30.95), (max(sx * 0.7, sx * 1.9), 12.2, -30.8), "nose_dark")
            m.box(H, "fente_" + s, (min(sx * 4.6, sx * 4.75), 12.0, -26.2), (max(sx * 4.6, sx * 4.75), 12.6, -24.6), "nose_dark")
            m.box(H, "oeil_cadre_" + s, (min(sx * 4.6, sx * 4.8), 10.8, -24.0), (max(sx * 4.6, sx * 4.8), 13.6, -20.8), "mech_dark")
            m.box(H, "oeil_" + s, (min(sx * 4.8, sx * 4.95), 11.2, -23.6), (max(sx * 4.8, sx * 4.95), 13.2, -21.2), "glass")
            m.box(H, "boulon_plaque_" + s, (min(sx * 4.6, sx * 4.9), 10.0, -20.2), (max(sx * 4.6, sx * 4.9), 12.2, -18.2), "steel_plain")
            m.box(H, "boulon_" + s, (min(sx * 4.9, sx * 5.15), 10.6, -19.7), (max(sx * 4.9, sx * 5.15), 11.6, -18.7), "iron")
            m.box(H, "commissure_" + s, (min(sx * 4.6, sx * 4.75), 9.3, -22.2), (max(sx * 4.6, sx * 4.75), 9.8, -20.6), "nose_dark")
        m.bone("jaw", (0, 9.4, -20.4), H)
        m.rbox("jaw", "machoire", (-4.3, 6.8, -29.2), (4.3, 9.4, -20.4), "skin_light", c=1.3, corners="bottom")
        m.box("jaw", "machoire_menton", (-3.2, 6.4, -28.4), (3.2, 6.8, -21.4), "skin")
    # ------------------------------------------------------------------ queue minuscule sous le bord arrière (pivots inchangés)
    m.bone("tail", (0, 6.8, 12.6), B)
    m.rbox("tail", "queue1", (-1.4, 5.6, 11.6), (1.4, 8.0, 14.4), "skin", c=0.6)
    m.bone("tail_2", (0, 6.8, 14.8), "tail")
    m.rbox("tail_2", "queue2", (-1.0, 5.9, 14.2), (1.0, 7.7, 15.8), "skin", c=0.45)
    m.bone("tail_3", (0, 6.8, 16.2), "tail_2")
    m.box("tail_3", "queue3", (-0.6, 6.2, 15.6), (0.6, 7.4, 16.6), "skin_dark")
    # ------------------------------------------------------------------ pattes en colonnes arrondies, griffes pâles
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z in LEG_Z.items():
            x = sx * LEG_X
            L = "leg_%s%s" % (fb, s)
            m.bone(L, (x, 9.6, z), "root")
            # colonne arrondie qui s'arrête sous le bord d'écailles (place pour le roulis), bourrelet moussu en haut
            R.troncon(m, L, "cuisse_%s%s" % (fb, s), 4.4, 9.0, x, z, (3.3, 3.3), (3.5, 3.5), "skin_leg", n=1, c=0.36)
            m.rbox(L, "cuisse_mousse_%s%s" % (fb, s), (x - 3.8, 7.2, z - 3.8), (x + 3.8, 9.0, z + 3.8), "skin_moss", c=1.6, axis="y")
            Lo = L + "_low"
            m.bone(Lo, (x, 4.6, z), L)
            m.rbox(Lo, "pied_%s%s" % (fb, s), (x - 4.0, 0.4, z - 4.1), (x + 4.0, 4.8, z + 4.0), "skin_light", c=1.6, axis="y")
            m.box(Lo, "plante_%s%s" % (fb, s), (x - 3.4, 0, z - 3.5), (x + 3.4, 0.4, z + 3.4), "skin_dark")
            for i in range(4):
                cx = x - 2.85 + i * 1.9
                m.box(Lo, "griffe_%s%s%d" % (fb, s, i), (cx - 0.6, 0, z - 4.9), (cx + 0.6, 1.6, z - 4.1), "claw_light")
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
