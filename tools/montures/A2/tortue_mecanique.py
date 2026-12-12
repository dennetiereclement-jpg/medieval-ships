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
plus épaisses aux coins, sous le bord d'écailles ; plastron qui remplit le dessous. Passe 2 : dôme en coupole (plaques
inclinées de plus en plus couchées vers le haut, profil en arc), écailles à joints sombres, mousse vert olive ; tête plus
petite et plus ronde, bec court ; pattes d'éléphant à écailles peintes et cinq ongles clairs ; couleurs de la case.
"""
import montlib
import rond_v2 as R

ID = "tortue_mecanique"

MATS = {
    # peau brun-olive ; écailles vert olive et brunes à joints sombres, sans mouchetis (case 10)
    "skin": ("shell", dict(base="7a6242", spots=[("6a5438", 0.20, 2, 3), ("706a3c", 0.10, 2, 3)])),
    "skin_moss": ("shell", dict(base="7c7a30", spots=[("6a6828", 0.22, 2, 3), ("8c8a3a", 0.10, 2, 3)])),
    "skin_light": ("shell", dict(base="8a7250", spots=[("786244", 0.18, 2, 3)])),
    "skin_dark": ("shell", dict(base="4a3a26", spots=[("3e3020", 0.18, 2, 3)])),
    # pattes d'éléphant : peau brun-olive sombre à écailles peintes (joints sombres)
    "skin_leg": ("shell", dict(base="6e573a", spots=[("5e4a32", 0.20, 2, 3), ("646034", 0.10, 2, 3)], joints=(3, 3), joint_k=0.74)),
    # 1.50.3 (V2) : écailles du dôme brun-vert et vert olive, plus claires et plus chaudes (luminance de la case),
    # joints sombres : chaque facette de la coupole montre deux ou trois plaques
    "shell": ("shell", dict(base="6e5c2c", spots=[("5e4e24", 0.18, 2, 4), ("6a6a2e", 0.10, 2, 3)], joints=(5, 4), joint_k=0.58)),
    "shell_top": ("shell", dict(base="7a6230", spots=[("6a5428", 0.16, 2, 4), ("727030", 0.12, 2, 4)], joints=(5, 4), joint_k=0.58)),
    "shell_light": ("shell", dict(base="827636", spots=[("72682e", 0.18, 2, 3), ("8e6e34", 0.10, 2, 3)], joints=(4, 4), joint_k=0.6)),
    "scute": ("shell", dict(base="9a7c4e", spots=[("886c42", 0.18, 2, 3)])),
    "ochre": ("plain", dict(base="c49a34", noise=5)),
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

# carapace : centre en z ; coupole : anneaux octogonaux (y, demi-largeur x, avant z, arrière z, coin coupé) reliés par
# des plaques inclinées, de plus en plus couchées vers le haut (flancs à 26°, 36°, 46° puis 56° de la verticale)
CZ = -1.6
ANNEAUX = ((15.6, 13.4, -15.0, 13.0, 5.0),
           (19.0, 11.74, -13.8, 12.4, 4.6),
           (21.8, 9.71, -12.3, 11.5, 4.0),
           (24.0, 7.43, -10.5, 10.4, 3.2),
           (25.4, 5.35, -8.7, 9.2, 2.4))
DOME_MATS = ("shell", "shell_top", "shell_top", "shell_light")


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
    # ------------------------------------------------------------------ grand dôme rond en coupole, moussu
    # 1.50.3 (V2, passe 2) : les gradins à faces verticales deviennent une coupole : huit plaques inclinées par étage,
    # de plus en plus couchées vers le haut, le profil est un arc continu ; écailles bombées à joints sombres (peinture)
    fac = R.coupole(m, B, "dome", ANNEAUX, DOME_MATS, t=1.0)
    F = lambda k, j: fac[k * 8 + j]
    # mousse vert olive en plaques sur les facettes (flancs, coins avant, devant), plus dense en haut
    for i, (k, j, u, v, w, h) in enumerate(((0, 0, -0.18, 0.1, 4.4, 2.2), (0, 4, 0.22, 0.05, 4.0, 2.0), (0, 7, 0.0, 0.0, 3.0, 2.2),
                                            (1, 0, 0.2, 0.0, 5.0, 2.0), (1, 4, -0.15, 0.0, 4.6, 1.8), (1, 6, -0.22, 0.0, 3.2, 1.8),
                                            (1, 5, 0.1, 0.0, 2.6, 1.8), (2, 0, -0.1, 0.0, 4.4, 1.6), (2, 4, 0.18, 0.0, 4.0, 1.6),
                                            (2, 7, 0.0, 0.0, 2.2, 1.6), (3, 1, 0.0, 0.0, 2.0, 1.2), (3, 6, 0.15, 0.0, 3.0, 1.2))):
        R.pastille(m, B, "mousse%d" % i, F(k, j), u, v, w, h, "skin_moss")
    # motif ocre sur le devant du dôme
    for i, (k, j, u, w, h) in enumerate(((1, 6, 0.22, 2.4, 1.4), (1, 7, -0.1, 1.6, 1.2), (2, 6, -0.2, 2.2, 1.0), (2, 5, 0.15, 1.4, 1.0))):
        R.pastille(m, B, "motif%d" % i, F(k, j), u, 0.05, w, h, "ochre", d=0.2, t=0.3)
    # ------------------------------------------------------------------ écailles marginales fauves en saillie (débordent sur les pattes)
    for s, sx in (("l", -1), ("r", 1)):
        # flancs : sept écailles le long du côté droit du plan, hauteurs alternées
        for i in range(7):
            z0 = -10.8 + i * 3.25
            y0 = 10.8 if i % 2 == 0 else 11.2
            y1 = 13.4 if i % 2 == 0 else 13.0
            m.rbox(B, "ecaille_%s%d" % (s, i), (min(sx * 13.4, sx * 15.9), y0, z0), (max(sx * 13.4, sx * 15.9), y1, z0 + 3.0), "scute",
                   c=0.8, axis="z", corners=[(sx, 1)], rot=(0, 0, -12 * sx), origin=(sx * 13.4, (y0 + y1) / 2, z0 + 1.5))
        # coins coupés : deux écailles tournées à 45° (avant et arrière)
        for nm, (cx, cz) in (("ecaille_coin_av_", (sx * 13.0, -14.0)), ("ecaille_coin_ar_", (sx * 13.4, 13.4))):
            ang = 45 * sx * (1 if nm.endswith("av_") else -1)
            m.rbox(B, nm + s, (cx - 1.5, 10.9, cz - 2.0), (cx + 1.5, 13.4, cz + 2.0), "scute", c=0.5, axis="z", corners="top",
                   rot=(0, ang, 0), origin=(cx, 12.0, cz))
        # avant : les écailles remontent vers la nuque, au-dessus de la tête
        m.rbox(B, "ecaille_av3_" + s, (min(sx * 9.6, sx * 12.4), 12.8, -17.4), (max(sx * 9.6, sx * 12.4), 15.6, -14.2), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av2_" + s, (min(sx * 7.0, sx * 9.8), 14.8, -18.0), (max(sx * 7.0, sx * 9.8), 17.6, -14.0), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av1_" + s, (min(sx * 3.9, sx * 7.2), 17.6, -18.2), (max(sx * 3.9, sx * 7.2), 20.0, -13.4), "scute", c=0.5, corners="top")
        m.rbox(B, "ecaille_av0_" + s, (min(sx * 0.15, sx * 3.7), 18.0, -18.2), (max(sx * 0.15, sx * 3.7), 20.4, -13.2), "scute", c=0.5, corners="top")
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
    m.rbox(S, "tapis", (-6.6, 25.4, -9.4), (6.6, 27.0, 10.2), "pad", c=0.6, axis="z", corners="top")
    # le tapis retombe sur les plaques du haut de la coupole, tout autour (pans inclinés comme elles)
    def uz(f, z):
        c, ex, ey, n, w, h = f
        return (z - c[2]) / (ex[2] * w)
    R.pastille(m, S, "tapis_pan_av", F(3, 6), 0.0, 0.05, 7.6, 2.3, "leather_dark", d=0.1, t=0.5)
    R.pastille(m, S, "tapis_pan_ar", F(3, 2), 0.0, 0.05, 7.2, 2.3, "leather_dark", d=0.1, t=0.5)
    for s, sx in (("l", -1), ("r", 1)):
        j = 0 if sx > 0 else 4
        R.pastille(m, S, "tapis_pan_" + s, F(3, j), uz(F(3, j), 0.4), 0.05, 12.6, 2.3, "leather_dark", d=0.1, t=0.5)
        # sangles de cuir qui tiennent le tapis, couchées sur les plaques de la coupole, boucle de laiton
        for i, z in enumerate((-6.4, 4.4)):
            R.pastille(m, S, "sangle_tapis_%s%d" % (s, i), F(3, j), uz(F(3, j), z + 0.6), 0.0, 1.2, 2.6, "strap", d=0.45, t=0.3)
            R.pastille(m, S, "sangle_gradin_%s%d" % (s, i), F(2, j), uz(F(2, j), z + 0.6), 0.1, 1.2, 3.2, "strap", d=0.15, t=0.3)
            R.pastille(m, S, "sangle_boucle_%s%d" % (s, i), F(2, j), uz(F(2, j), z + 0.6), 0.2, 1.6, 1.2, "brass", d=0.3, t=0.3)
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
    # 1.50.3 (V2, passe 2) : cou rallongé, tête avancée de 2 px (pivot de la tête déplacé, case 10)
    m.rbox(N, "cou", (-3.2, 7.4, -20.2), (3.2, 12.0, -10.4), "skin", c=1.4)
    m.rbox(N, "cou_pli", (-3.6, 7.2, -14.4), (3.6, 12.2, -13.4), "skin_dark", c=1.5)
    HD = (0.0, 0.0, -2.0)
    with m.offset(HD, pivots=True):
        m.bone("head", (0, 10.4, -17.8), N)
        H = "head"
        # 1.50.3 (V2, passe 2) : tête plus petite (-20 %) et plus ronde : crâne octogonal coiffé d'un dôme moussu,
        # museau arrondi de profil, bec court, yeux sur les côtés sous une arcade
        m.rbox(H, "crane", (-3.7, 9.2, -25.2), (3.7, 13.2, -17.4), "skin", c=1.7, cb=1.1, corners="all")
        m.rbox(H, "crane_dome", (-3.0, 13.2, -24.2), (3.0, 14.0, -18.4), "skin_moss", c=0.7, axis="x", corners="top")
        m.rbox(H, "museau", (-3.1, 9.6, -27.2), (3.1, 12.8, -25.0), "skin", c=1.3, axis="x", corners=[(-1, 1)])
        m.rbox(H, "bec", (-2.0, 8.6, -27.9), (2.0, 11.0, -26.6), "skin_dark", c=0.8, axis="x", corners=[(-1, -1)])
        m.box(H, "bec_pointe", (-1.1, 8.2, -28.0), (1.1, 9.0, -27.0), "skin_dark")
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "narine_" + s, (min(sx * 0.6, sx * 1.5), 11.4, -27.25), (max(sx * 0.6, sx * 1.5), 11.9, -27.1), "nose_dark")
            m.box(H, "arcade_" + s, (min(sx * 3.0, sx * 3.9), 12.8, -23.6), (max(sx * 3.0, sx * 3.9), 13.4, -20.4), "skin_dark")
            m.box(H, "oeil_cadre_" + s, (min(sx * 3.7, sx * 3.85), 10.8, -23.2), (max(sx * 3.7, sx * 3.85), 12.8, -20.8), "mech_dark")
            m.box(H, "oeil_" + s, (min(sx * 3.85, sx * 4.0), 11.1, -22.9), (max(sx * 3.85, sx * 4.0), 12.5, -21.1), "glass")
            m.box(H, "boulon_plaque_" + s, (min(sx * 3.7, sx * 3.95), 9.6, -19.6), (max(sx * 3.7, sx * 3.95), 11.2, -18.2), "steel_plain")
            m.box(H, "boulon_" + s, (min(sx * 3.95, sx * 4.15), 10.0, -19.3), (max(sx * 3.95, sx * 4.15), 10.8, -18.5), "iron")
            m.box(H, "commissure_" + s, (min(sx * 3.7, sx * 3.82), 9.2, -23.0), (max(sx * 3.7, sx * 3.82), 9.6, -20.0), "nose_dark")
        m.bone("jaw", (0, 9.2, -19.6), H)
        m.rbox("jaw", "machoire", (-3.4, 7.0, -27.0), (3.4, 9.2, -19.6), "skin_light", c=1.1, corners="bottom")
        m.box("jaw", "machoire_menton", (-2.4, 6.7, -26.2), (2.4, 7.0, -20.6), "skin")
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
            # 1.50.3 (V2, passe 2) : patte d'éléphant : colonne arrondie à écailles peintes, bourrelet moussu sous le bord
            # d'écailles, pied rond posé au sol, cinq ongles clairs devant
            R.troncon(m, L, "cuisse_%s%s" % (fb, s), 3.4, 9.0, x, z, (3.45, 3.45), (3.45, 3.45), "skin_leg", n=1, c=0.38)
            m.rbox(L, "cuisse_mousse_%s%s" % (fb, s), (x - 3.8, 7.4, z - 3.8), (x + 3.8, 9.0, z + 3.8), "skin_moss", c=1.6, axis="y")
            Lo = L + "_low"
            m.bone(Lo, (x, 4.6, z), L)
            m.rbox(Lo, "pied_%s%s" % (fb, s), (x - 3.9, 0, z - 3.9), (x + 3.9, 3.6, z + 3.9), "skin_leg", c=1.2, axis="y")
            for i in range(5):
                cx = x - 2.6 + i * 1.3
                m.box(Lo, "griffe_%s%s%d" % (fb, s, i), (cx - 0.42, 0, z - 4.4), (cx + 0.42, 1.5, z - 3.7), "claw_light")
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
