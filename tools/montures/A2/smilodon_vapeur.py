"""#6 smilodon_vapeur : tigre à dents de sabre à vapeur (équipe A2, 1.50.0).

D'après la case 06 de la planche : fourrure crème tachée de fauve, très grandes canines ivoire, casque de cuir sur le
museau et le front, yeux orange lumineux ; épaulières d'acier à bord de bronze portant une chaudière à trois fentes
lumineuses ; sangles et boucles dorées au milieu ; plaque arrière avec un engrenage de bronze ; selle de cuir,
couverture roulée, ballot, coffre d'acier et coffret à lucarne lumineuse, sacoches sur les flancs ; longue queue un peu
tombante, grosses pattes, pattes avant inclinées vers l'avant comme sur l'image.
"""
import montlib

ID = "smilodon_vapeur"

MATS = {
    "fur": ("fur", dict(base="e4d6b8", spots=[("c49a62", 0.24, 1, 3), ("8e6438", 0.07, 1, 2), ("f4ecd8", 0.06, 1, 2)])),
    "fur_shade": ("fur", dict(base="cfbb94", spots=[("a87c4c", 0.26, 1, 3), ("7a5432", 0.08, 1, 2)])),
    "fur_dark": ("fur", dict(base="9c7248", spots=[("74502e", 0.25, 1, 2), ("c49a64", 0.1, 1, 2)])),
    "nose": ("plain", dict(base="3a2a22", noise=3)),
    "mouth": ("plain", dict(base="5c2c26", noise=4)),
    "helmet": ("leather", dict(base="8a5228", stitch_col="c8965a")),
    "paw": ("fur", dict(base="eadcc0", spots=[("c49a64", 0.18, 1, 2), ("8e6438", 0.04, 1, 1)])),
    "chest_box": ("wood", dict(base="7a4c2a")),
    "saddle": ("leather", dict(base="7e4a26", stitch_col="c08a50")),
    "pack": ("leather", dict(base="6a4024", stitch_col="b08050")),
}

X = 7.5  # demi-largeur du tronc


def build():
    m = montlib.Model(ID, MATS, tex_size=256)
    m.bone("root", (0, 0, 0))
    up = m.offset((0, 3, 0))
    up.__enter__()
    m.bone("body", (0, 16, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ tronc (fourrure)
    m.box(B, "poitrail", (-X, 8.4, -16), (X, 24, -3), "fur")
    m.box(B, "ventre", (-7.1, 8.8, -3), (7.1, 23.4, 4), "fur")
    m.box(B, "ventre_arriere", (-7.1, 9.6, 4), (7.1, 23.4, 8), "fur")
    m.box(B, "croupe", (-7.2, 9.4, 8), (7.2, 23.0, 17.6), "fur")
    m.box(B, "garrot", (-5.4, 24, -15), (5.4, 25, -4.5), "fur_shade")
    m.box(B, "dos_croupe", (-5.4, 23.0, 9), (5.4, 23.8, 17), "fur_shade")
    m.box(B, "ventre_bas", (-5.4, 8.0, -2.5), (5.4, 8.8, 3.5), "fur_shade")
    m.box(B, "poitrail_bas", (-6, 7.6, -15.5), (6, 8.4, -9.5), "fur_shade")
    m.box(B, "fesses", (-5.6, 11, 17.6), (5.6, 21.6, 18.4), "fur_shade")
    for i, (z, y) in enumerate(((-16.8, 11), (-17.0, 15.5), (-16.7, 20))):
        m.box(B, "touffe_poitrail%d" % i, (-4.4 + (i % 2), y - 1.6, z - 0.8), (4.4 - (i % 2), y + 1.6, z + 0.9), "fur")
    for s, sx in (("l", -1), ("r", 1)):
        for i, z in enumerate((-2.5, 1.5, 5.5, 9.5, 13.5)):
            x0 = sx * 7.1
            m.box(B, "frange_%s%d" % (s, i), (min(x0, x0 + sx * 0.6), 8.2, z), (max(x0, x0 + sx * 0.6), 10.4, z + 3), "fur_shade")
        # fourrure visible sous l'épaulière (bas du flanc avant)
        m.box(B, "flanc_touffe_" + s, (min(sx * X, sx * 8.0), 9.0, -13.0), (max(sx * X, sx * 8.0), 14.2, -5.0), "fur")
    # ------------------------------------------------------------------ épaulières d'acier à bord de bronze + chaudières
    front = m.offset((0, 0, -1.5))
    front.__enter__()
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * X, sx * 8.9
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(B, "epauliere_" + s, (min(sx * 8.0, xo), 14.2, -14), (max(sx * 8.0, xo), 24, -3.2), "steel")
        m.box(B, "epauliere_dessus_" + s, (min(sx * 5.6, xo), 24, -13.6), (max(sx * 5.6, xo), 24.8, -3.6), "steel")
        m.box(B, "epauliere_arrondi_" + s, (min(sx * 8.9, sx * 9.5), 21.0, -13.0), (max(sx * 8.9, sx * 9.5), 24.6, -4.2), "steel")
        m.box(B, "epauliere_bord_av_" + s, (min(xo, sx * 9.3), 14.2, -14.3), (max(xo, sx * 9.3), 21.0, -13.3), "bronze")
        m.box(B, "epauliere_bord_ar_" + s, (min(xo, sx * 9.3), 14.2, -3.9), (max(xo, sx * 9.3), 21.0, -2.9), "bronze")
        m.box(B, "epauliere_bas_" + s, (min(sx * 7.9, sx * 9.3), 13.6, -14.3), (max(sx * 7.9, sx * 9.3), 14.3, -2.9), "bronze")
        m.box(B, "epauliere_bord_h_" + s, (min(sx * 9.5, sx * 9.8), 23.6, -13.4), (max(sx * 9.5, sx * 9.8), 24.4, -3.8), "brass")
        n = "1" if s == "l" else "2"
        m.bone("glow_" + n, (sx * 9.2, 17.6, -8.6), B)
        m.boiler(B, "glow_" + n, "chaudiere_" + s, sx * 8.9, sx, 14.9, 20.6, -11.4, -5.8)
        # évent de vapeur à l'arrière de l'épaulière (repère smoke_n), hors des jambes du cavalier
        ex = sx * 8.3
        m.box(B, "event_" + s, (ex - 0.7, 25.4, -5.4), (ex + 0.7, 27.4, -4.0), "brass")
        m.box(B, "event_bague_" + s, (ex - 0.9, 26.9, -5.6), (ex + 0.9, 27.5, -3.8), "bronze")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (ex, 27.6, -4.7), B)
    front.__exit__()
    # ------------------------------------------------------------------ plaques arrière avec engrenage
    rear = m.offset((0, 0, 2))
    rear.__enter__()
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 7.2, sx * 8.4
        m.box(B, "cuissard_" + s, (min(xi, xo), 12.4, 6.6), (max(xi, xo), 22.6, 15.4), "steel")
        m.box(B, "cuissard_bord_" + s, (min(xo, sx * 8.8), 21.8, 6.4), (max(xo, sx * 8.8), 22.8, 15.6), "bronze")
        m.box(B, "cuissard_bas_" + s, (min(xo, sx * 8.8), 12.0, 6.4), (max(xo, sx * 8.8), 12.8, 15.6), "bronze")
        m.box(B, "cuissard_disque_" + s, (min(xo, sx * 8.8), 13.8, 7.8), (max(xo, sx * 8.8), 20.6, 14.2), "steel_dark")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, (sx * 9.3, 17.2, 11.0), B)
        m.gear(g, "engrenage_" + s, (sx * 9.3, 17.2, 11.0), "x", 3.2, 0.9, mat="bronze", teeth=10, hub_mat="iron")
    rear.__exit__()
    # ------------------------------------------------------------------ sangles et boucles du milieu
    for i, z in enumerate((-2.2, 5.2)):
        for s, sx in (("l", -1), ("r", 1)):
            m.box(B, "sangle_%s%d" % (s, i), (min(sx * 7.0, sx * 7.5), 9.2, z), (max(sx * 7.0, sx * 7.5), 23.4, z + 1.4), "strap")
            m.box(B, "boucle_%s%d" % (s, i), (min(sx * 7.5, sx * 8.0), 9.8, z - 0.3), (max(sx * 7.5, sx * 8.0), 11.4, z + 1.7), "gold")
    # ------------------------------------------------------------------ selle, bagages empilés, sacoches
    m.bone("saddle", (0, 25, 2), B)
    S = "saddle"
    m.box(S, "tapis", (-7.9, 23.4, -4.6), (7.9, 24.6, 17.4), "saddle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pan_" + s, (min(sx * 7.5, sx * 8.1), 20.0, -4.2), (max(sx * 7.5, sx * 8.1), 23.4, 17.0), "saddle")
        m.box(S, "tapis_frange_" + s, (min(sx * 7.5, sx * 8.2), 19.5, -4.4), (max(sx * 7.5, sx * 8.2), 20.1, 17.2), "bronze")
    m.box(S, "siege", (-4.8, 24.6, -3.0), (4.8, 26.3, 4.4), "saddle")
    m.box(S, "siege_creux", (-3.8, 26.3, -2.0), (3.8, 26.6, 3.6), "leather_dark")
    m.box(S, "pommeau", (-1.0, 26.3, -4.8), (1.0, 28.9, -3.2), "leather_dark")
    m.box(S, "pommeau_cap", (-1.3, 28.7, -5.0), (1.3, 29.3, -3.0), "brass")
    m.box(S, "troussequin", (-5.0, 26.3, 4.2), (5.0, 28.1, 5.6), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "troussequin_corne_" + s, (sx * 4.2 - 0.8, 28.1, 4.2), (sx * 4.2 + 0.8, 29.9, 5.6), "leather_dark")
    # rouleau en travers, ballot de cuir, coffre d'acier et rouleau dessus, coffret à lucarne au bout
    m.roll(S, "couverture", (0, 26.6, 7.3), 15.4, 1.9, axis="x", mat="roll_red")
    m.box(S, "ballot", (-6.2, 24.6, 8.4), (6.2, 27.8, 16.4), "pack")
    m.strap(S, "ballot_sangle_a", -6.2, 6.2, 24.6, 27.8, 9.6, 10.6)
    m.strap(S, "ballot_sangle_b", -6.2, 6.2, 24.6, 27.8, 14.2, 15.2)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "ballot_boucle_" + s, (min(sx * 6.6, sx * 7.0), 25.6, 9.4), (max(sx * 6.6, sx * 7.0), 26.8, 10.8), "gold")
    m.box(S, "coffre", (-6.0, 28.2, 8.8), (-0.6, 30.6, 13.0), "steel")
    m.box(S, "coffre_couvercle", (-6.2, 30.6, 8.6), (-0.4, 31.2, 13.2), "steel_dark")
    m.roll(S, "rouleau_haut", (3.3, 29.2, 10.6), 6.4, 1.4, axis="z", mat="roll_brown", straps=1)
    m.box(S, "coffret", (-3.2, 27.8, 13.6), (3.2, 30.4, 16.6), "chest_box")
    m.box(S, "coffret_bord", (-3.4, 30.0, 13.4), (3.4, 30.8, 16.8), "bronze")
    m.bone("glow_3", (-3.3, 29.0, 15.1), S)
    m.box("glow_3", "lucarne", (-3.5, 28.3, 14.2), (-3.2, 29.8, 16.0), "glow")
    m.box(S, "lucarne_cadre_h", (-3.6, 29.8, 14.0), (-3.2, 30.1, 16.2), "brass")
    m.box(S, "lucarne_cadre_b", (-3.6, 28.0, 14.0), (-3.2, 28.3, 16.2), "brass")
    m.box(S, "coffret_poignee", (-1.0, 30.8, 14.6), (1.0, 31.4, 15.6), "iron")
    m.roll(S, "couverture_bas", (0, 26.0, 18.4), 11.0, 1.4, axis="x", mat="roll_brown")
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 8.1, sx * 10.2
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(S, "sacoche_" + s, (lo, 12.6, -2.2), (hi, 20.4, 5.6), "leather")
        m.box(S, "sacoche_rabat_" + s, (min(xo, xo + sx * 0.4), 16.8, -2.4), (max(xo, xo + sx * 0.4), 20.6, 5.8), "leather_dark")
        m.box(S, "sacoche_boucle_" + s, (min(xo + sx * 0.4, xo + sx * 0.8), 16.0, 0.9), (max(xo + sx * 0.4, xo + sx * 0.8), 17.6, 2.5), "gold")
        m.box(S, "sacoche_laniere_" + s, (lo, 20.4, 0.5), (hi, 23.4, 2.9), "strap")
    m.bone("seat_0", (0, 26.6, 0.8), S)
    # ------------------------------------------------------------------ cou court et collier, grosse tête
    front.__enter__()
    m.bone("neck", (0, 17.2, -14.5), B)
    N = "neck"
    m.box(N, "cou", (-6.2, 14.6, -19.5), (6.2, 23.6, -14.7), "fur")
    m.box(N, "cou_dessus", (-4.8, 23.6, -18.6), (4.8, 24.4, -15.4), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collerette_" + s, (min(sx * 6.2, sx * 6.9), 14.8, -19.0), (max(sx * 6.2, sx * 6.9), 21.6, -15.6), "fur")
    m.box(N, "collier", (-6.7, 14.6, -18.6), (6.7, 21.0, -16.8), "leather_dark")
    m.box(N, "collier_haut", (-5.2, 21.0, -18.6), (5.2, 24.4, -16.8), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * 6.7, sx * 7.3), 15.0, -18.4), (max(sx * 6.7, sx * 7.3), 17.2, -17.0), "bronze")
        m.box(N, "collier_rivet_coeur_" + s, (min(sx * 7.3, sx * 7.6), 15.6, -18.0), (max(sx * 7.3, sx * 7.6), 16.6, -17.4), "iron")
    m.bone("head", (0, 18.5, -19), N)
    H = "head"
    m.box(H, "crane", (-6.6, 12.6, -29.4), (6.6, 25.0, -19), "fur")
    m.box(H, "crane_dessus", (-5.0, 25.0, -28.4), (5.0, 25.8, -20), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "joue_" + s, (min(sx * 6.6, sx * 7.5), 12.8, -28.0), (max(sx * 6.6, sx * 7.5), 19.8, -20.4), "fur")
        m.box(H, "joue_touffe_" + s, (min(sx * 7.5, sx * 8.0), 13.4, -26.6), (max(sx * 7.5, sx * 8.0), 17.6, -22.0), "fur_shade")
    m.box(H, "museau", (-5.2, 13.2, -35.0), (5.2, 21.2, -29.4), "fur")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "babine_" + s, (min(sx * 2.6, sx * 5.6), 12.4, -34.6), (max(sx * 2.6, sx * 5.6), 15.6, -29.4), "fur")
    m.box(H, "truffe", (-2.0, 19.2, -35.6), (2.0, 20.8, -34.8), "nose")
    m.box(H, "levre", (-1.2, 14.0, -35.3), (1.2, 18.2, -34.9), "fur_shade")
    # casque de cuir : chanfrein en visière, frontal, oreillettes
    m.box(H, "casque_chanfrein", (-5.6, 21.2, -35.8), (5.6, 22.6, -27.6), "helmet")
    m.box(H, "casque_nez", (-5.6, 20.0, -36.0), (5.6, 21.2, -35.2), "helmet")
    m.box(H, "casque_front", (-6.0, 24.6, -28.0), (6.0, 26.2, -22.4), "helmet")
    m.box(H, "casque_bord", (-7.0, 23.0, -23.2), (7.0, 26.4, -21.6), "helmet")
    m.box(H, "nuque", (-5.6, 14.0, -21.0), (5.6, 23.6, -19.0), "fur_shade")
    m.box(H, "casque_rivet", (-0.8, 26.2, -26.0), (0.8, 26.6, -24.4), "brass")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "casque_joue_" + s, (min(sx * 6.6, sx * 7.2), 19.0, -27.8), (max(sx * 6.6, sx * 7.2), 23.0, -21.6), "helmet")
        m.box(H, "casque_rivet_" + s, (min(sx * 7.2, sx * 7.6), 20.2, -25.2), (max(sx * 7.2, sx * 7.6), 21.6, -23.8), "brass")
        m.box(H, "arcade_" + s, (min(sx * 3.0, sx * 6.9), 22.6, -29.8), (max(sx * 3.0, sx * 6.9), 24.0, -27.2), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        m.bone("glow_eye_" + s, (sx * 6.0, 21.4, -28.6), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 4.6, sx * 6.75), 20.4, -29.8), (max(sx * 4.6, sx * 6.75), 22.4, -27.3), "glow_eye")
    # canines en sabre : de très grands crocs ivoire qui descendent bien sous le menton
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 3.5
        m.box(H, "sabre_racine_" + s, (x - 1.6, 12.0, -34.4), (x + 1.6, 14.2, -31.4), "ivory")
        m.box(H, "sabre_" + s, (x - 1.4, 8.4, -34.2), (x + 1.4, 12.0, -31.6), "ivory")
        m.box(H, "sabre_bas_" + s, (x - 1.15, 5.6, -34.0), (x + 1.15, 8.4, -31.9), "ivory")
        m.box(H, "sabre_pointe_" + s, (x - 0.85, 3.6, -33.9), (x + 0.85, 5.6, -32.3), "ivory")
        m.box(H, "sabre_bout_" + s, (x - 0.5, 2.4, -33.8), (x + 0.5, 3.6, -32.8), "ivory")
    for s, sx in (("l", -1), ("r", 1)):
        e = "ear_" + s
        m.bone(e, (sx * 4.4, 26.4, -22.4), H)
        m.box(e, "oreille_" + s, (sx * 4.4 - 1.7, 26.4, -23.1), (sx * 4.4 + 1.7, 28.4, -21.7), "fur_dark")
        m.box(e, "oreille_pointe_" + s, (sx * 4.4 - 0.85, 28.4, -22.9), (sx * 4.4 + 0.85, 29.8, -21.9), "fur_dark")
        m.box(e, "oreille_creux_" + s, (sx * 4.4 - 0.9, 26.6, -23.3), (sx * 4.4 + 0.9, 28.0, -23.1), "fur")
    m.bone("jaw", (0, 14.4, -21.5), H)
    m.box("jaw", "machoire", (-4.2, 11.4, -33.4), (4.2, 13.4, -23.6), "fur")
    m.box("jaw", "menton", (-3.0, 10.8, -33.0), (3.0, 11.4, -26), "fur_shade")
    m.box("jaw", "gueule", (-3.2, 13.4, -32.8), (3.2, 13.8, -23.4), "mouth")
    front.__exit__()
    # ------------------------------------------------------------------ queue en trois segments, un peu tombante
    rear.__enter__()
    m.bone("tail", (0, 20.6, 15.6), B)
    m.box("tail", "queue1", (-2.3, 18.4, 15.4), (2.3, 22.6, 21.8), "fur")
    m.bone("tail_2", (0, 20.0, 21.6), "tail")
    m.box("tail_2", "queue2", (-1.9, 17.8, 21.4), (1.9, 21.6, 27.8), "fur", rot=(-10, 0, 0), origin=(0, 20.0, 21.6))
    m.bone("tail_3", (0, 18.9, 27.4), "tail_2")
    m.box("tail_3", "queue3", (-1.6, 16.8, 27.2), (1.6, 20.0, 32.6), "fur", rot=(-16, 0, 0), origin=(0, 18.9, 27.4))
    m.box("tail_3", "queue_bout", (-1.3, 16.0, 32.2), (1.3, 18.8, 35.0), "fur_dark", rot=(-16, 0, 0), origin=(0, 18.9, 27.4))
    rear.__exit__()
    up.__exit__()
    # ------------------------------------------------------------------ pattes épaisses (dans root : pieds au sol)
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 4.4
        fl = "leg_f" + s
        m.bone(fl, (x, 20.0, -12.5), "root")
        # bras incliné vers l'avant (8°), comme les pattes avant de la référence
        m.box(fl, "epaule_" + s, (x - 3.1, 9.0, -16.0), (x + 3.1, 14.6, -9.0), "fur", rot=(8, 0, 0), origin=(x, 20.0, -12.5))
        m.box(fl, "epaule_haut_" + s, (x - 3.0, 14.6, -13.8), (x + 3.0, 17.4, -9.2), "fur", rot=(8, 0, 0), origin=(x, 20.0, -12.5))
        m.bone(fl + "_low", (x, 9.6, -14.0), fl)
        m.box(fl + "_low", "avant_bras_" + s, (x - 2.8, 2.8, -16.6), (x + 2.8, 10.2, -11.4), "fur")
        m.box(fl + "_low", "avant_bras_tache_" + s, (x - 2.9, 5.0, -16.8), (x + 2.9, 8.0, -16.5), "fur_shade")
        paw(m, fl + "_low", "patte_av_" + s, x, -14.2)
        bl = "leg_b" + s
        m.bone(bl, (x, 19.5, 14.5), "root")
        m.box(bl, "cuisse_" + s, (x - 2.7, 9.6, 10.8), (x + 2.7, 20.6, 18.4), "fur")
        m.bone(bl + "_low", (x, 10.0, 15.0), bl)
        m.box(bl + "_low", "jarret_" + s, (x - 2.6, 2.8, 12.6), (x + 2.6, 10.4, 17.4), "fur")
        m.box(bl + "_low", "jarret_tache_" + s, (x - 2.7, 5.0, 17.0), (x + 2.7, 9.2, 17.6), "fur_shade")
        paw(m, bl + "_low", "patte_ar_" + s, x, 15.0)
    return m


def paw(m, bone, name, x, z):
    """Grosse patte de félin : semelle large, quatre doigts devant."""
    m.box(bone, name, (x - 3.5, 0, z - 3.4), (x + 3.5, 3.0, z + 2.6), "paw")
    for i, dx in enumerate((-2.55, -0.85, 0.85, 2.55)):
        m.box(bone, "%s_doigt%d" % (name, i), (x + dx - 0.75, 0, z - 4.3), (x + dx + 0.75, 2.0, z - 3.4), "paw")
    m.box(bone, name + "_poignet", (x - 3.0, 3.0, z - 2.6), (x + 3.0, 3.6, z + 2.0), "fur_shade")


# pièces portées serrées sur la peau : elles plient avec la jointure comme la fourrure (rendu.flesh_names)
SKIN = ("collier", "casque_bord", "nuque", "sangle_")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=28, el=9, fov=50, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.3, 1.9],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 4.0, "course": 10.0, "acceleration": 3.4, "virage": 7.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.0, "hauteur": 2.2},
    "sons": {"pas": "minecraft:entity.wolf.step", "cri": "minecraft:entity.ocelot.ambient",
             "souffle": "minecraft:entity.cat.purr", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
