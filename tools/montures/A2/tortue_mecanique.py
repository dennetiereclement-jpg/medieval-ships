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

Passe 4 (1.50.3, V2) : grosse tête ronde beige clair, presque aussi haute que la patte avant, sur un cou court et épais,
collée sous le bord avant ; oeil dans une petite lunette de laiton, bouche fermée en léger sourire. Pattes en piliers
épais beige-brun clair, quatre griffes claires devant ; tout le bas du corps (plastron, bord, écailles, tête, queue)
descend de 1,5 px : les pattes paraissent plus courtes, les places ne bougent pas. Dôme plus haut et plus rond (cinq
étages depuis un bord plus bas), écaille marbrée sans quadrillage (peintre « marbre » de rond_v2.py), mousse vert-jaune ;
grosses écailles marginales beige clair, irrégulières, moussues dessus, qui cachent le bord ; cerclage d'acier aminci.
Passe 4b : tête moins carrée (même taille) : joues aux arêtes coupées et à l'avant arrondi, dessus du crâne bombé en
trois étages dont chacun part du biseau du précédent, museau et mâchoire arrondis vers l'avant, bouche creusée sous la
lèvre ; six grandes écailles hexagonales en léger relief à liseré clair sur le dôme (peintre « plaque_hex ») ; deux
griffes claires de plus sur le côté extérieur des pattes arrière, visibles de trois quarts.

1.51 (V2) : pattes trapues écailleuses (case 10) : haut olive-brun, pli du coude moussu centré sur le pivot de
leg_*_low, pied brun fauve à coins arrondis posé à plat, griffes beige clair ; plastron relevé d'un pixel au-dessus des
pattes. Peau, écailles du bord, griffes, laiton et acier peints à la main (peintre « peint » de rond_v2.py).
"""
import montlib
import rond_v2 as R

ID = "tortue_mecanique"

MATS = {
    # 1.50.3 (V2, passe 4) : peau beige-brun clair (case 10) ; tête beige clair, museau et mâchoire plus clairs
    "skin": ("shell", dict(base="8a6e4a", spots=[("7a6040", 0.20, 2, 3), ("96784e", 0.10, 2, 3)])),
    "skin_dark": ("shell", dict(base="3c2e1e", spots=[("32261a", 0.18, 2, 3)])),
    "skin_head": ("shell", dict(base="a88456", spots=[("96744a", 0.18, 2, 3), ("b89464", 0.12, 2, 3)])),
    "skin_head_light": ("shell", dict(base="b49262", spots=[("a28056", 0.16, 2, 3)])),
    "skin_head_top": ("marbre", dict(base="a28052", spots=[("8e8a3a", 0.30, 2, 3), ("a4a044", 0.14, 2, 3), ("9a7a50", 0.12, 2, 3)],
                                     mix=0.8)),
    # pattes : piliers beige-brun clair à écailles peintes à peine marquées ; griffes claires
    "skin_leg": ("shell", dict(base="9a7a52", spots=[("886a48", 0.20, 2, 3), ("aa8a60", 0.12, 2, 3)], joints=(4, 3), joint_k=0.88)),
    "claw": ("plain", dict(base="e6d8b6", noise=1.5, top=1.1, bottom=0.92)),
    # dôme : écaille marbrée olive et brune, mousse vert-jaune en taches, joints épars (pas de grille), plus clair en haut
    "dome_bas": ("marbre", dict(base="5e4824", spots=[("7a7430", 0.28, 2, 4), ("4a3a1e", 0.24, 2, 3), ("8e8638", 0.10, 2, 3)],
                                mix=0.75, joints=0.5, joint_k=0.82)),
    "dome": ("marbre", dict(base="664e26", spots=[("848030", 0.30, 2, 4), ("503e1e", 0.22, 2, 3), ("9a923c", 0.12, 2, 3)],
                            mix=0.75, joints=0.45, joint_k=0.82)),
    "dome_haut": ("marbre", dict(base="6e5428", spots=[("8e8836", 0.34, 2, 4), ("584420", 0.20, 2, 3), ("a49a42", 0.14, 2, 3)],
                                 mix=0.75, joints=0.4, joint_k=0.82)),
    # grandes écailles hexagonales : intérieur marbré, liseré clair, coins hors de l'hexagone couleur du dôme
    "hex_bas": ("plaque_hex", dict(base="6e5428", spots=[("8a8434", 0.30, 2, 3), ("584420", 0.18, 2, 3)], mix=0.75,
                                   bord="b0a066", fond="664e26", bout="bas")),
    "hex_haut": ("plaque_hex", dict(base="6e5428", spots=[("8a8434", 0.30, 2, 3), ("584420", 0.18, 2, 3)], mix=0.75,
                                    bord="b0a066", fond="664e26", bout="haut")),
    "moss": ("marbre", dict(base="7a7630", spots=[("949038", 0.34, 2, 3), ("625e26", 0.20, 2, 3), ("aaa046", 0.10, 2, 2)], mix=0.7)),
    # écailles marginales beige clair, moussues sur le dessus
    "scute": ("marbre", dict(base="a4845a", spots=[("94764e", 0.22, 2, 3), ("b4966a", 0.14, 2, 3)], mix=0.7, joints=0.3,
                             joint_k=0.88)),
    "scute_moss": ("marbre", dict(base="a08458", spots=[("848032", 0.32, 2, 3), ("9a943e", 0.14, 2, 3)], mix=0.8)),
    "ochre": ("plain", dict(base="c49a34", noise=5)),
    "pad": ("leather", dict(base="745030", stitch_col="b89064")),
    "cushion": ("leather", dict(base="7a3220", stitch_col="b0704a")),
    "mech": ("leather", dict(base="5e3c22", stitch=False)),
    "mech_dark": ("leather", dict(base="45291a", stitch=False)),
    "box": ("metal", dict(base="6e675e", spots=[("615a52", 0.10, 2, 3)])),
    "box_dark": ("metal", dict(base="4a443e", rivets=False)),
    "nose_dark": ("plain", dict(base="2e2216", noise=2)),
}

# 1.51 (V2) : peint à la main (peintre « peint » de rond_v2.py, comme la tête de l'ours 1.50.9) : peau, pattes,
# griffes, écailles du bord, laiton et acier ; palettes de 5 tons autour des couleurs de la case 10. Pattes écailleuses
# (écailles en quinconce peintes), pli du coude moussu, griffes beige clair ; le dôme garde sa peinture « marbre »
MATS.update({
    "skin": R.peint(R.palette("7c6040"), ecailles=(3, 2), ecailles_k=0.5, poils=0, tache=0.45, cellule=6),
    "skin_dark": R.peint(R.palette("3a2c1e", chaud=0.0), poils=0, tache=0.3),
    "skin_head": R.peint(R.palette("9a784c"), poils=0, tache=0.45, cellule=6, arriere=0.6),
    "skin_head_light": R.peint(R.palette("ae8a5c"), poils=0, tache=0.4, cellule=5),
    # pattes : haut olive-brun, pli du coude moussu, bas brun fauve ; écailles en quinconce
    "skin_leg_haut": R.peint(R.palette("6c5e34"), ecailles=(3, 2), ecailles_k=0.9, poils=0, tache=0.6, cellule=4),
    "skin_leg": R.peint(R.palette("7c5c3a"), ecailles=(4, 3), ecailles_k=0.8, poils=0, tache=0.45, cellule=5),
    "skin_fold": R.peint(R.palette("6a5a30"), poils=0, tache=0.5, cellule=4, grad=0.6),
    "skin_moss": R.peint(R.palette("7c7832"), poils=1 / 30.0, tache=0.7, cellule=3, grad=0.3, biseau=0.4),
    "claw": R.peint(["f2e4c2", "dccaa2", "c4ae84", "a28a62", "7e6a4a"], R.LAITON, poils=0, tache=0.2, grad=0.8),
    "scute": R.peint(R.palette("94744c"), poils=0, tache=0.5, cellule=5),
    "nose_dark": R.peint(R.palette("2e2216", chaud=0.0), poils=0, tache=0.2),
    "brass": R.peint(["f0d27e", "d4aa50", "b48a36", "8c6828", "62481a"], R.LAITON, eclats=0.03, **R.METAL),
    "gold": R.peint(["f8dc84", "e2b452", "c08e30", "966c22", "6a4c16"], R.LAITON, eclats=0.03, **R.METAL),
    "bronze": R.peint(["c88e52", "a8703a", "8a5a2c", "6a4420", "4c3016"], R.LAITON, eclats=0.02, **R.METAL),
    "steel_plain": R.peint(R.palette("7c766e", chaud=0.0), **R.METAL),
    "steel_dark": R.peint(R.palette("4e4a45", chaud=0.0), **R.METAL),
    "box": R.peint(R.palette("6e675e", chaud=0.0), eclats=0.01, **R.METAL),
    "box_dark": R.peint(R.palette("4a443e", chaud=0.0), **R.METAL),
})

# 1.50.3 (équipe V2, reprise de la tortue) : pattes aux coins de la carapace, sous le bord (case 10 : écart
# gauche-droite ~23 px, avant-arrière ~20 px, mesurés sur les pieds)
LEG_X = 11.0
LEG_Z = {"f": -10.0, "b": 10.2}
# 1.50.3 (V2, passe 4) : tout le bas du corps descend de DY (plastron, bord, écailles, cou, tête, queue, pivots des
# pattes) ; le haut du dôme, le tapis et les places restent où ils sont
DY = -1.5

# carapace : centre en z ; coupole : anneaux octogonaux (y, demi-largeur x, avant z, arrière z, coin coupé) reliés par
# des plaques inclinées. Passe 4 : cinq étages depuis le bord abaissé ; les deux premiers presque droits (le dôme se
# bombe), puis de plus en plus couchés : plus haut et plus rond
CZ = -1.6
ANNEAUX = ((14.1, 13.4, -15.0, 13.0, 5.0),
           (17.1, 13.0, -14.7, 12.8, 4.9),
           (19.9, 11.9, -13.8, 12.2, 4.6),
           (22.4, 10.0, -12.3, 11.1, 4.0),
           (24.2, 7.7, -10.4, 9.9, 3.2),
           (25.4, 5.35, -8.7, 9.2, 2.4))
DOME_MATS = ("dome_bas", "dome", "dome", "dome_haut", "dome_haut")


def patte(m, s, sx, fb, z):
    """1.51 (V2) : patte de tortue trapue (case 10) : leg_* au centre de l'épaule ou de la hanche, sous la carapace ;
    haut de patte écailleux (olive-brun, dessus dans l'ombre) ; pli du coude ou du genou plus large, moussu dessus, centré
    sur le pivot de leg_*_low (il couvre la jointure quand le pied plie) ; pied écailleux brun fauve à coins arrondis, à
    plat au sol ; quatre griffes beige clair devant, deux de plus sur le côté extérieur des pattes arrière."""
    x = sx * LEG_X
    nm = fb + s
    L = "leg_" + nm
    m.bone(L, (x, 9.6 + DY, z), "root")
    YK = 3.9
    m.rbox(L, "cuisse_" + nm, (x - 3.55, YK, z - 3.55), (x + 3.55, 7.3, z + 3.55), {"up": "skin_dark", "all": "skin_leg_haut"},
           c=1.2, axis="y")
    Lo = L + "_low"
    m.bone(Lo, (x, YK, z), L)
    m.rbox(Lo, "coude_" + nm, (x - 4.1, YK - 0.7, z - 3.95), (x + 4.1, YK + 0.7, z + 3.95), {"up": "skin_moss", "all": "skin_fold"},
           c=1.45, axis="y")
    m.rbox(Lo, "pied_" + nm, (x - 3.75, 0, z - 3.8), (x + 3.75, YK - 0.5, z + 3.75), "skin_leg", c=1.3, axis="y")
    for i, dx in enumerate((-2.4, -0.8, 0.8, 2.4)):
        cx = x + dx
        m.box(Lo, "griffe_%s%d" % (nm, i), (cx - 0.55, 0, z - 4.5), (cx + 0.55, 1.6, z - 3.6), "claw")
    if fb == "b":
        # pattes arrière : deux griffes claires de plus sur le côté extérieur, vers l'avant, visibles de trois quarts
        for i, dz in enumerate((-2.3, -0.7)):
            m.box(Lo, "griffe_%s_cote%d" % (nm, i), (min(x + sx * 3.6, x + sx * 4.5), 0, z + dz - 0.55),
                  (max(x + sx * 3.6, x + sx * 4.5), 1.6, z + dz + 0.55), "claw")


def build():
    # 1.50.3 (équipe V2) : silhouette calée sur la case 10 (rond_v2.py) : carapace plus courte, grand dôme rond au plan
    # octogonal, bord d'écailles qui déborde sur les pattes, mousse ; grosse tête ronde ; pattes en piliers aux coins
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.83)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 12, 0), "root")
    B = "body"
    with m.offset((0, DY, 0), pivots=True):
        # -------------------------------------------------------------- corps de chair sous la carapace (les pattes y entrent)
        # plastron sombre qui remplit le dessous entre les pattes : large entre avant et arrière, étroit vers les pattes
        # (plus étroit que le bord intérieur des pieds, pour qu'ils passent quand elles balancent)
        # 1.51 (V2) : plastron relevé d'un pixel au-dessus des pattes (le pli du coude passe dessous quand la patte plie)
        m.rbox(B, "ventre", (-12.6, 9.6, -12.6), (12.6, 12.2, 11.6), "skin_dark", c=3.6, axis="y")
        m.rbox(B, "ventre_bas", (-6.6, 4.8, -11.6), (6.6, 9.7, 10.4), "skin_dark", c=2.2, axis="y")
        m.rbox(B, "ventre_flanc", (-11.0, 7.7, -3.0), (11.0, 9.7, 3.2), "skin_dark", c=1.4, axis="y")
        # -------------------------------------------------------------- bord de la carapace (plan octogonal), échancrure du cou
        m.rbox(B, "carapace", (-13.8, 12.0, -11.4), (13.8, 15.6, 13.4), "dome_bas", c=5.0, axis="y")
        for s, sx in (("l", -1), ("r", 1)):
            m.rbox(B, "carapace_avant_" + s, (min(sx * 7.4, sx * 13.8), 12.0, -15.6), (max(sx * 7.4, sx * 13.8), 15.6, -10.4),
                   "dome_bas", c=3.0, axis="y", corners=[(sx, -1)])
        # -------------------------------------------------------------- écailles marginales : grosses, beige clair, irrégulières
        # (hauteurs, largeurs, saillie et pente variées ; plus hautes au-dessus des pattes, qui passent dessous en
        # balançant), moussues sur le dessus ; elles couvrent tout le bord, jusqu'au pied du dôme
        FL = ((-11.8, -7.9, 11.0, 15.6, 16.0, 11), (-7.5, -3.9, 11.2, 14.9, 16.7, 18), (-3.5, 1.0, 10.1, 15.5, 16.2, 14),
              (1.4, 4.6, 10.6, 15.0, 16.9, 20), (5.0, 9.0, 11.1, 15.7, 15.7, 10), (9.4, 13.2, 11.3, 15.2, 16.4, 15))
        for s, sx in (("l", -1), ("r", 1)):
            for i, (z0, z1, y0, y1, xo, ang) in enumerate(FL):
                if sx < 0:
                    # côté gauche : hauts, saillies et pentes permutés, pour que les deux flancs ne soient pas en miroir
                    # (les écailles au-dessus des pattes restent hautes)
                    y1, xo, ang = FL[(i + 2) % 6][3], FL[(i + 3) % 6][4], FL[(i + 1) % 6][5]
                    y0 = (10.4, 10.1)[i - 2] if i in (2, 3) else max(11.0, FL[(i + 4) % 6][2])
                m.rbox(B, "ecaille_%s%d" % (s, i), (min(sx * 12.6, sx * xo), y0, z0), (max(sx * 12.6, sx * xo), y1, z1), "scute",
                       c=0.9, axis="z", corners="top", mat_top="scute_moss", rot=(0, ((i * 2 + (sx > 0)) % 3 - 1) * 5 * sx, -ang * sx),
                       origin=(sx * 12.6, (y0 + y1) / 2, (z0 + z1) / 2))
            # coins coupés : grosses écailles tournées à 45° (avant et arrière)
            for nm, (cx, cz), ang in (("ecaille_coin_av_", (sx * 12.6, -14.4), 45), ("ecaille_coin_ar_", (sx * 12.8, 13.8), -45)):
                m.rbox(B, nm + s, (cx - 2.0, 11.0, cz - 2.2), (cx + 2.0, 15.3, cz + 2.2), "scute", c=0.8, axis="z", corners="top",
                       mat_top="scute_moss", rot=(0, ang * sx, 0), origin=(cx, 13.0, cz))
            # avant : les écailles remontent en voûte au-dessus de la tête, sans la toucher quand elle se relève
            for nm, (xa, xb, y0, y1, za, zb) in (("ecaille_av3_", (9.4, 12.8, 11.8, 15.6, -18.4, -14.0)),
                                                 ("ecaille_av2_", (6.8, 9.8, 13.0, 16.8, -19.0, -14.0)),
                                                 ("ecaille_av1_", (3.6, 7.0, 15.7, 18.6, -19.4, -13.6)),
                                                 ("ecaille_av0_", (0.1, 3.8, 16.3, 19.2, -19.6, -13.4))):
                m.rbox(B, nm + s, (min(sx * xa, sx * xb), y0, za), (max(sx * xa, sx * xb), y1, zb), "scute", c=0.7,
                       corners="top", mat_top="scute_moss", rot=(0 if xa < 5 else -8, 0, 0), origin=(sx * (xa + xb) / 2, (y0 + y1) / 2, zb))
        # nuque : le premier étage couvre l'échancrure du cou
        m.box(B, "carapace_nuque", (-7.4, 17.4, -15.6), (7.4, 18.6, -13.4), "dome_bas")
        # arrière : cinq grosses écailles le long du bord arrière, penchées vers l'arrière
        # (largeurs, hauteurs, saillies et pentes variées : pas de rangée régulière)
        for i, (x0, x1, y0, y1, zo, ax, ay) in enumerate(((-9.8, -6.0, 11.4, 15.4, 16.0, 10, 4), (-5.8, -2.4, 11.0, 14.8, 16.6, 16, -3),
                                                          (-2.2, 1.9, 11.6, 15.6, 15.8, 9, 2), (2.1, 5.5, 11.1, 15.0, 16.4, 15, -4),
                                                          (5.7, 9.8, 11.5, 15.4, 16.1, 12, 3))):
            m.rbox(B, "ecaille_ar%d" % i, (x0, y0, 12.8), (x1, y1, zo), "scute", c=0.8, axis="z", corners="top",
                   mat_top="scute_moss", rot=(ax, ay, 0), origin=((x0 + x1) / 2, (y0 + y1) / 2, 12.8))
        # cerclage d'acier riveté, mince, au pied du dôme (brief : « carapace cerclée de métal ») : les écailles du bord le
        # cachent en partie, il ne forme plus un anneau plat
        xs, zf, zb, ch = 13.8, -15.4, 13.4, 5.0
        m.box(B, "cercle_av_l", (-xs + ch, 15.5, zf), (-7.4, 16.0, zf + 0.4), "steel_plain")
        m.box(B, "cercle_av_r", (7.4, 15.5, zf), (xs - ch, 16.0, zf + 0.4), "steel_plain")
        m.box(B, "cercle_ar", (-xs + ch, 15.5, zb - 0.4), (xs - ch, 16.0, zb), "steel_plain")
        L45 = ch * 1.4142
        for s, sx in (("l", -1), ("r", 1)):
            m.box(B, "cercle_" + s, (min(sx * xs, sx * (xs - 0.4)), 15.5, zf + ch), (max(sx * xs, sx * (xs - 0.4)), 16.0, zb - ch), "steel_plain")
            for nm, zc, sz in (("cercle_coin_av_", zf + ch / 2, -1), ("cercle_coin_ar_", zb - ch / 2, 1)):
                xc = sx * (xs - ch / 2)
                m.box(B, nm + s, (xc - 0.2, 15.5, zc - L45 / 2), (xc + 0.2, 16.0, zc + L45 / 2), "steel_plain",
                      rot=(0, 45 * sx * sz * -1, 0), origin=(xc, 15.75, zc))
            for i, z in enumerate((-8.0, 2.6)):
                m.box(B, "cercle_rivet_%s%d" % (s, i), (min(sx * xs, sx * (xs + 0.3)), 15.55, z), (max(sx * xs, sx * (xs + 0.3)), 15.95, z + 0.5), "brass")
    # ------------------------------------------------------------------ grand dôme rond en coupole, moussu
    # 1.50.3 (V2, passe 4) : cinq étages depuis le bord abaissé, écaille marbrée sans quadrillage (pas de gradins)
    fac = R.coupole(m, B, "dome", ANNEAUX, DOME_MATS, t=1.0)
    F = lambda k, j: fac[k * 8 + j]
    # mousse vert-jaune en plaques irrégulières sur les facettes (flancs, coins, devant), plus dense en haut
    for i, (k, j, u, v, w, h) in enumerate(((0, 0, -0.2, 0.1, 5.0, 2.2), (0, 4, 0.25, 0.0, 4.2, 2.4), (0, 7, 0.0, 0.1, 3.0, 2.0),
                                            (0, 5, 0.1, 0.0, 2.6, 2.2), (1, 0, 0.22, 0.0, 5.6, 2.0), (1, 4, -0.18, 0.05, 4.8, 2.2),
                                            (2, 0, -0.12, 0.0, 4.6, 1.8), (2, 4, 0.2, 0.0, 4.4, 1.6), (3, 0, 0.15, 0.0, 3.8, 1.2),
                                            (3, 4, -0.1, 0.0, 3.4, 1.2), (3, 6, 0.2, 0.0, 3.0, 1.2))):
        R.pastille(m, B, "mousse%d" % i, F(k, j), u, v, w, h, "moss")
    # 1.50.3 (V2, passe 4b) : six grandes écailles hexagonales en léger relief, à liseré clair, à cheval sur les deux
    # étages moyens (coins, devant, arrière) : les plaques de la case, sans grille sombre
    for i, (j, w) in enumerate(((5, 5.4), (6, 7.0), (7, 5.4), (3, 5.4), (1, 5.4), (2, 7.0))):
        R.plaque_hex(m, B, "plaque%d" % i, F(1, j), F(2, j), 0.0, w, ("hex_bas", "hex_haut"))
    # motif ocre sur le haut du devant du dôme
    for i, (k, j, u, w, h) in enumerate(((3, 6, -0.2, 2.2, 1.0), (3, 5, 0.15, 1.4, 1.0))):
        R.pastille(m, B, "motif%d" % i, F(k, j), u, 0.05, w, h, "ochre", d=0.2, t=0.3)
    for s, sx in (("l", -1), ("r", 1)):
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
    R.pastille(m, S, "tapis_pan_av", F(4, 6), 0.0, 0.05, 7.6, 2.3, "leather_dark", d=0.1, t=0.5)
    R.pastille(m, S, "tapis_pan_ar", F(4, 2), 0.0, 0.05, 7.2, 2.3, "leather_dark", d=0.1, t=0.5)
    for s, sx in (("l", -1), ("r", 1)):
        j = 0 if sx > 0 else 4
        R.pastille(m, S, "tapis_pan_" + s, F(4, j), uz(F(4, j), 0.4), 0.05, 12.6, 2.3, "leather_dark", d=0.1, t=0.5)
        # sangles de cuir qui tiennent le tapis, couchées sur les plaques de la coupole, boucle de laiton
        for i, z in enumerate((-6.4, 4.4)):
            R.pastille(m, S, "sangle_tapis_%s%d" % (s, i), F(4, j), uz(F(4, j), z + 0.6), 0.0, 1.2, 2.6, "strap", d=0.45, t=0.3)
            R.pastille(m, S, "sangle_gradin_%s%d" % (s, i), F(3, j), uz(F(3, j), z + 0.6), 0.1, 1.2, 3.2, "strap", d=0.15, t=0.3)
            R.pastille(m, S, "sangle_boucle_%s%d" % (s, i), F(3, j), uz(F(3, j), z + 0.6), 0.2, 1.6, 1.2, "brass", d=0.3, t=0.3)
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

    # ------------------------------------------------------------------ cou court et épais, grosse tête ronde collée sous le bord
    # 1.50.3 (V2, passe 4) : tête beige clair presque aussi haute que la patte avant (case 10), sur un cou court et épais,
    # rentrée sous la voûte des écailles avant ; pivots dans le corps abaissé
    with m.offset((0, DY, 0), pivots=True):
        # cou court derrière (il ne heurte pas le bord de la carapace quand il plonge), qui entre d'un pixel dans la tête
        m.bone("neck", (0, 9.3, -16.5), B)
        N = "neck"
        m.rbox(N, "cou", (-4.3, 7.5, -18.9), (4.3, 12.1, -12.4), "skin", c=1.6)
        m.rbox(N, "cou_pli", (-4.6, 7.3, -15.6), (4.6, 12.3, -14.6), "skin_dark", c=1.7)
        m.bone("head", (0, 9.9, -18.2), N)
        H = "head"
        # 1.50.3 (V2, passe 4b) : tête arrondie en étages (taille inchangée) : joues larges aux arêtes coupées, dessus
        # du crâne bombé en trois gradins de plus en plus étroits et courts (moussus), museau qui s'arrondit vers l'avant
        # (deux étages, le bout du nez coupé aux coins), mâchoire en deux étages ; ligne de bouche creusée sous la lèvre
        # chaque étage commence où finit le biseau de celui du dessous : le profil suit une courbe, sans rebord
        m.rbox(H, "joues", (-4.9, 7.7, -25.8), (4.9, 12.5, -17.4), "skin_head", c=0.5, cb=0.9)
        m.rbox(H, "joues_avant", (-4.9, 7.9, -27.0), (4.9, 12.4, -25.6), "skin_head", c=1.4, axis="y", corners="front")
        m.rbox(H, "crane", (-4.4, 12.3, -27.0), (4.4, 13.5, -17.6), "skin_head", c=1.0, corners="top")
        m.rbox(H, "crane_haut", (-3.5, 13.3, -26.4), (3.5, 14.2, -18.0), "skin_head", c=0.9, corners="top", mat_top="skin_head_top")
        m.rbox(H, "crane_dome", (-2.6, 14.0, -25.6), (2.6, 14.6, -18.6), "skin_head_top", c=0.6, corners="top")
        # gorge sous l'arrière du crâne, derrière la mâchoire
        m.rbox(H, "gorge", (-4.3, 5.9, -21.4), (4.3, 7.9, -17.0), "skin_head", c=1.1, corners="bottom")
        m.rbox(H, "museau", (-4.0, 8.1, -28.4), (4.0, 12.1, -26.6), "skin_head_light", c=1.4, axis="x", corners=[(-1, 1)])
        m.rbox(H, "nez", (-3.4, 8.4, -29.0), (3.4, 10.9, -27.6), "skin_head_light", c=1.1, axis="y", corners="front")
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "narine_" + s, (min(sx * 0.7, sx * 1.5), 10.1, -29.08), (max(sx * 0.7, sx * 1.5), 10.6, -28.96), "nose_dark")
            # oeil sombre à reflet dans une petite lunette de laiton
            m.box(H, "lunette_" + s, (min(sx * 4.9, sx * 5.2), 9.3, -25.4), (max(sx * 4.9, sx * 5.2), 11.9, -22.8), "brass")
            m.box(H, "oeil_" + s, (min(sx * 5.2, sx * 5.35), 9.8, -24.9), (max(sx * 5.2, sx * 5.35), 11.4, -23.3), "eye_dark", dens=2.0)
            # bouche fermée, creusée sous la lèvre (le bas des joues avance au-dessus) ; le coin remonte en léger sourire
            m.box(H, "bouche_av_" + s, (min(sx * 3.95, sx * 4.08), 7.85, -28.2), (max(sx * 3.95, sx * 4.08), 8.25, -26.5), "nose_dark")
            m.box(H, "bouche_" + s, (min(sx * 4.55, sx * 4.68), 7.85, -26.6), (max(sx * 4.55, sx * 4.68), 8.25, -23.5), "nose_dark")
            m.box(H, "bouche_coin_" + s, (min(sx * 4.62, sx * 4.78), 8.1, -23.6), (max(sx * 4.62, sx * 4.78), 8.45, -22.9), "nose_dark")
            m.box(H, "bouche_coin2_" + s, (min(sx * 4.85, sx * 5.0), 8.4, -23.0), (max(sx * 4.85, sx * 5.0), 8.8, -22.4), "nose_dark")
            # boulon d'acier à la charnière, au bout du sourire
            m.box(H, "boulon_" + s, (min(sx * 4.9, sx * 5.15), 8.5, -22.4), (max(sx * 4.9, sx * 5.15), 9.3, -21.6), "iron")
        m.box(H, "bouche_avant", (-3.0, 8.1, -28.5), (3.0, 8.45, -28.42), "nose_dark")
        m.bone("jaw", (0, 7.9, -21.2), H)
        m.rbox("jaw", "machoire", (-4.5, 6.5, -26.2), (4.5, 8.1, -21.2), "skin_head_light", c=1.0, corners="bottom")
        m.rbox("jaw", "machoire_avant", (-4.3, 6.7, -28.2), (4.3, 8.1, -26.0), "skin_head_light", c=1.4, axis="y", corners="front")
        m.rbox("jaw", "menton", (-3.5, 5.8, -27.6), (3.5, 6.7, -21.6), "skin_head_light", c=0.5, corners="bottom")
        # -------------------------------------------------------------- queue minuscule sous le bord arrière
        m.bone("tail", (0, 6.8, 12.6), B)
        m.rbox("tail", "queue1", (-1.4, 5.6, 11.6), (1.4, 8.0, 14.4), "skin", c=0.6)
        m.bone("tail_2", (0, 6.8, 14.8), "tail")
        m.rbox("tail_2", "queue2", (-1.0, 5.9, 14.2), (1.0, 7.7, 15.8), "skin", c=0.45)
        m.bone("tail_3", (0, 6.8, 16.2), "tail_2")
        m.box("tail_3", "queue3", (-0.6, 6.2, 15.6), (0.6, 7.4, 16.6), "skin_dark")
    # ------------------------------------------------------------------ pattes trapues écailleuses, griffes claires
    # 1.51 (V2) : pattes refaites (patte() plus bas) : haut écailleux, pli du coude moussu centré sur le pivot du bas de
    # patte, pied écailleux posé à plat, griffes beige clair
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z in LEG_Z.items():
            patte(m, s, sx, fb, z)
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
