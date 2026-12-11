"""#6 smilodon_vapeur : tigre à dents de sabre à vapeur (équipe A2, 1.50.0).

D'après la case 06 de la planche : félin bas et compact, épaules hautes et dos qui descend vers la croupe ; fourrure
brun foncé, ventre, museau et pattes beige chaud ; grosse tête portée en avant, gueule entrouverte, très longues
canines blanches qui pendent sous la mâchoire ; casque de cuir sur le front, yeux orange lumineux ; plaque d'acier
bruni bordée d'or sur le garrot, épaulières portant une chaudière à trois fentes lumineuses ; sangles et boucles
dorées ; plaque arrière avec un engrenage de bronze ; selle de cuir, couverture roulée, ballot, coffre d'acier et
coffret à lucarne lumineuse, sacoches sur les flancs ; longue queue tombante ; grosses pattes avant un peu fléchies.
"""
import montlib

ID = "smilodon_vapeur"

MATS = {
    # brun foncé sur le dos et les flancs, beige chaud dessous : deux ou trois tons proches par matière
    "fur": ("fur", dict(base="5e3e24", spots=[("50341e", 0.20, 2, 4), ("6c4a2c", 0.10, 2, 3)])),
    "fur_shade": ("fur", dict(base="4c321e", spots=[("40291a", 0.18, 2, 3)])),
    "fur_dark": ("fur", dict(base="38261a", spots=[("2e1e14", 0.18, 2, 3)])),
    "fur_light": ("fur", dict(base="c4a274", spots=[("b08e60", 0.20, 2, 3), ("caa87a", 0.08, 2, 3)])),
    "fur_light_shade": ("fur", dict(base="a4845a", spots=[("947450", 0.18, 2, 3)])),
    "nose": ("plain", dict(base="2a1c16", noise=2)),
    "mouth": ("plain", dict(base="6a2820", noise=2)),
    "fang": ("plain", dict(base="f4ecd8", spots=[("e2d6bc", 0.16, 2, 3)])),
    "helmet": ("leather", dict(base="6e4022", stitch_col="b88450")),
    "paw": ("fur", dict(base="c2a070", spots=[("ac8a5c", 0.18, 2, 3)])),
    "chest_box": ("wood", dict(base="6a4226")),
    "saddle": ("leather", dict(base="70391e", stitch_col="c08a50")),
    "pack": ("leather", dict(base="5e3820", stitch_col="b08050")),
}

X = 7.6  # demi-largeur du tronc


def build():
    m = montlib.Model(ID, MATS, tex_size=256)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 19, 0), "root")
    B = "body"
    belly = {"bottom": "fur_light", "all": "fur"}
    # ------------------------------------------------------------------ tronc : épaules hautes, dos qui descend vers la croupe
    m.box(B, "poitrail", (-X, 11.4, -17.4), (X, 28.0, -5.0), {"north": "fur_light", "bottom": "fur_light", "all": "fur"})
    m.box(B, "dos", (-7.3, 11.8, -5.0), (7.3, 27.0, 6.0), {"side": "fur_shade", "bottom": "fur_light", "all": "fur"})
    m.box(B, "reins", (-7.1, 12.6, 6.0), (7.1, 26.2, 12.0), {"side": "fur_shade", "bottom": "fur_light", "all": "fur"})
    m.box(B, "croupe", (-6.9, 13.4, 12.0), (6.9, 25.2, 18.4), belly)
    m.box(B, "fesses", (-5.6, 14.6, 18.4), (5.6, 23.8, 19.4), "fur_shade")
    m.box(B, "croupe_haut", (-5.2, 25.2, 12.6), (5.2, 25.8, 17.6), "fur_shade")
    # ventre et poitrail beige chaud
    m.box(B, "ventre_bas", (-5.4, 11.0, -5.0), (5.4, 11.8, 6.0), "fur_light")
    for i, (z, y) in enumerate(((-18.2, 12.6), (-18.4, 16.8), (-18.1, 21.0))):
        m.box(B, "touffe_poitrail%d" % i, (-4.6 + (i % 2), y - 1.8, z - 0.6), (4.6 - (i % 2), y + 1.8, z + 0.9), "fur_light")
    for s, sx in (("l", -1), ("r", 1)):
        # fourrure claire du bas des flancs, en dents de scie
        for i, z in enumerate((-3.6, 0.6, 4.8, 9.0, 13.2)):
            x0 = sx * (7.3 if z < 6 else 7.0)
            m.box(B, "frange_%s%d" % (s, i), (min(x0, x0 + sx * 0.6), 11.4 + (i % 2) * 0.6 + (0.8 if z > 6 else 0), z),
                  (max(x0, x0 + sx * 0.6), 13.6 + (0.8 if z > 6 else 0), z + 3.2), "fur_light_shade")
        m.box(B, "flanc_touffe_" + s, (min(sx * X, sx * 8.0), 11.6, -15.0), (max(sx * X, sx * 8.0), 16.4, -6.4), "fur_light_shade")
    # ------------------------------------------------------------------ garrot : bosse des épaules sous une plaque d'acier bruni bordée d'or
    m.box(B, "garrot", (-6.0, 28.0, -17.0), (6.0, 29.0, -12.8), "fur")
    m.box(B, "plaque_garrot", (-6.6, 29.0, -16.6), (6.6, 30.0, -13.0), "steel")
    m.box(B, "plaque_garrot_bord", (-6.8, 28.6, -17.2), (6.8, 29.4, -16.4), "gold")
    m.box(B, "plaque_garrot_arete", (-1.0, 30.0, -16.4), (1.0, 30.6, -13.2), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(B, "plaque_garrot_rivet_" + s, (sx * 4.6 - 0.5, 30.0, -15.4), (sx * 4.6 + 0.5, 30.4, -14.4), "brass")
    # ------------------------------------------------------------------ épaulières d'acier bruni à bord d'or + chaudières
    for s, sx in (("l", -1), ("r", 1)):
        xo = sx * 8.9
        m.box(B, "epauliere_" + s, (min(sx * 8.0, xo), 17.2, -15.5), (max(sx * 8.0, xo), 27.0, -4.7), "steel")
        m.box(B, "epauliere_dessus_" + s, (min(sx * 5.6, xo), 27.0, -15.1), (max(sx * 5.6, xo), 28.4, -5.1), "steel")
        m.box(B, "epauliere_arrondi_" + s, (min(sx * 8.9, sx * 9.5), 24.0, -14.5), (max(sx * 8.9, sx * 9.5), 27.6, -5.7), "steel")
        m.box(B, "epauliere_bord_av_" + s, (min(xo, sx * 9.3), 17.2, -15.8), (max(xo, sx * 9.3), 24.0, -14.8), "gold")
        m.box(B, "epauliere_bord_ar_" + s, (min(xo, sx * 9.3), 17.2, -5.4), (max(xo, sx * 9.3), 24.0, -4.4), "gold")
        m.box(B, "epauliere_bas_" + s, (min(sx * 7.9, sx * 9.3), 16.6, -15.8), (max(sx * 7.9, sx * 9.3), 17.3, -4.4), "bronze")
        m.box(B, "epauliere_bord_h_" + s, (min(sx * 9.5, sx * 9.8), 26.6, -14.9), (max(sx * 9.5, sx * 9.8), 27.4, -5.3), "gold")
        n = "1" if s == "l" else "2"
        m.bone("glow_" + n, (sx * 9.2, 20.6, -10.1), B)
        m.boiler(B, "glow_" + n, "chaudiere_" + s, sx * 8.9, sx, 17.9, 23.6, -12.9, -7.3)
        # évent de vapeur à l'arrière de l'épaulière (repère smoke_n), hors des jambes du cavalier
        ex = sx * 8.3
        m.box(B, "event_" + s, (ex - 0.7, 28.4, -6.9), (ex + 0.7, 30.4, -5.5), "brass")
        m.box(B, "event_bague_" + s, (ex - 0.9, 29.9, -7.1), (ex + 0.9, 30.5, -5.3), "bronze")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (ex, 30.6, -6.2), B)
    # ------------------------------------------------------------------ plaques arrière avec engrenage
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 7.2, sx * 8.4
        m.box(B, "cuissard_" + s, (min(xi, xo), 15.0, 8.6), (max(xi, xo), 24.6, 17.4), "steel")
        m.box(B, "cuissard_bord_" + s, (min(xo, sx * 8.8), 23.8, 8.4), (max(xo, sx * 8.8), 24.8, 17.6), "gold")
        m.box(B, "cuissard_bas_" + s, (min(xo, sx * 8.8), 14.6, 8.4), (max(xo, sx * 8.8), 15.4, 17.6), "bronze")
        m.box(B, "cuissard_disque_" + s, (min(xo, sx * 8.8), 16.8, 9.8), (max(xo, sx * 8.8), 23.6, 16.2), "steel_dark")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, (sx * 9.3, 20.2, 13.0), B)
        m.gear(g, "engrenage_" + s, (sx * 9.3, 20.2, 13.0), "x", 3.2, 0.9, mat="bronze", teeth=10, hub_mat="iron")
    # ------------------------------------------------------------------ sangles et boucles du milieu
    for i, z in enumerate((-3.4, 4.2)):
        for s, sx in (("l", -1), ("r", 1)):
            m.box(B, "sangle_%s%d" % (s, i), (min(sx * 7.3, sx * 7.8), 11.8, z), (max(sx * 7.3, sx * 7.8), 26.8, z + 1.4), "strap")
            m.box(B, "boucle_%s%d" % (s, i), (min(sx * 7.8, sx * 8.3), 12.6, z - 0.3), (max(sx * 7.8, sx * 8.3), 14.2, z + 1.7), "gold")
    # ------------------------------------------------------------------ selle, bagages empilés, sacoches (le tapis suit la pente du dos)
    m.bone("saddle", (0, 28, 2), B)
    S = "saddle"
    m.box(S, "tapis", (-7.9, 26.6, -5.0), (7.9, 27.6, 6.4), "saddle")
    m.box(S, "tapis_reins", (-7.7, 25.8, 6.4), (7.7, 26.8, 12.4), "saddle")
    m.box(S, "tapis_croupe", (-7.5, 24.8, 12.4), (7.5, 25.8, 17.6), "saddle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pan_" + s, (min(sx * 7.4, sx * 8.0), 22.4, -4.6), (max(sx * 7.4, sx * 8.0), 26.6, 12.0), "saddle")
        m.box(S, "tapis_frange_" + s, (min(sx * 7.4, sx * 8.1), 21.9, -4.8), (max(sx * 7.4, sx * 8.1), 22.5, 12.2), "gold")
    m.box(S, "siege", (-4.8, 27.6, -3.0), (4.8, 29.3, 4.4), "saddle")
    m.box(S, "siege_creux", (-3.8, 29.3, -2.0), (3.8, 29.6, 3.6), "leather_dark")
    m.box(S, "pommeau", (-1.0, 29.3, -4.8), (1.0, 31.9, -3.2), "leather_dark")
    m.box(S, "pommeau_cap", (-1.3, 31.7, -5.0), (1.3, 32.3, -3.0), "gold")
    m.box(S, "troussequin", (-5.0, 29.3, 4.2), (5.0, 31.1, 5.6), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "troussequin_corne_" + s, (sx * 4.2 - 0.8, 31.1, 4.2), (sx * 4.2 + 0.8, 32.9, 5.6), "leather_dark")
    # rouleau en travers, ballot de cuir, coffre d'acier et rouleau dessus, coffret à lucarne au bout
    m.roll(S, "couverture", (0, 28.8, 7.4), 15.4, 1.9, axis="x", mat="roll_red")
    m.box(S, "ballot", (-6.2, 26.6, 8.6), (6.2, 29.8, 16.4), "pack")
    m.strap(S, "ballot_sangle_a", -6.2, 6.2, 26.6, 29.8, 9.8, 10.8)
    m.strap(S, "ballot_sangle_b", -6.2, 6.2, 26.6, 29.8, 14.2, 15.2)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "ballot_boucle_" + s, (min(sx * 6.6, sx * 7.0), 27.6, 9.6), (max(sx * 6.6, sx * 7.0), 28.8, 11.0), "gold")
    m.box(S, "coffre", (-6.0, 30.2, 8.8), (-0.6, 32.6, 13.0), "steel")
    m.box(S, "coffre_couvercle", (-6.2, 32.6, 8.6), (-0.4, 33.2, 13.2), "steel_dark")
    m.roll(S, "rouleau_haut", (3.3, 31.2, 10.6), 6.4, 1.4, axis="z", mat="roll_brown", straps=1)
    m.box(S, "coffret", (-3.2, 29.8, 13.6), (3.2, 32.4, 16.6), "chest_box")
    m.box(S, "coffret_bord", (-3.4, 32.0, 13.4), (3.4, 32.8, 16.8), "bronze")
    m.bone("glow_3", (-3.3, 31.0, 15.1), S)
    m.box("glow_3", "lucarne", (-3.5, 30.3, 14.2), (-3.2, 31.8, 16.0), "glow")
    m.box(S, "lucarne_cadre_h", (-3.6, 31.8, 14.0), (-3.2, 32.1, 16.2), "brass")
    m.box(S, "lucarne_cadre_b", (-3.6, 30.0, 14.0), (-3.2, 30.3, 16.2), "brass")
    m.box(S, "coffret_poignee", (-1.0, 32.8, 14.6), (1.0, 33.4, 15.6), "iron")
    m.roll(S, "couverture_bas", (0, 26.6, 18.2), 11.0, 1.4, axis="x", mat="roll_brown")
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 8.0, sx * 10.0
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(S, "sacoche_" + s, (lo, 15.2, -2.2), (hi, 23.0, 5.6), "leather")
        m.box(S, "sacoche_rabat_" + s, (min(xo, xo + sx * 0.4), 19.4, -2.4), (max(xo, xo + sx * 0.4), 23.2, 5.8), "leather_dark")
        m.box(S, "sacoche_boucle_" + s, (min(xo + sx * 0.4, xo + sx * 0.8), 18.6, 0.9), (max(xo + sx * 0.4, xo + sx * 0.8), 20.2, 2.5), "gold")
        m.box(S, "sacoche_laniere_" + s, (lo, 23.0, 0.5), (hi, 26.6, 2.9), "strap")
    m.bone("seat_0", (0, 29.6, 0.8), S)
    # ------------------------------------------------------------------ cou court et épais, collier
    m.bone("neck", (0, 20.2, -16.0), B)
    N = "neck"
    m.box(N, "cou", (-6.2, 17.6, -21.6), (6.2, 22.6, -16.2), {"bottom": "fur_light", "north": "fur_light", "all": "fur"})
    m.box(N, "cou_haut", (-6.2, 22.6, -20.0), (6.2, 26.4, -16.2), "fur")
    m.box(N, "cou_dessus", (-4.8, 26.4, -19.2), (4.8, 27.2, -16.9), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collerette_" + s, (min(sx * 6.2, sx * 6.9), 17.8, -20.4), (max(sx * 6.2, sx * 6.9), 24.6, -17.0), "fur_shade")
    m.box(N, "collier", (-6.7, 17.6, -20.0), (6.7, 24.0, -18.2), "leather_dark")
    m.box(N, "collier_haut", (-5.4, 24.0, -20.0), (5.4, 26.6, -18.2), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * 6.7, sx * 7.3), 18.0, -19.8), (max(sx * 6.7, sx * 7.3), 20.2, -18.4), "gold")
        m.box(N, "collier_rivet_coeur_" + s, (min(sx * 7.3, sx * 7.6), 18.6, -19.4), (max(sx * 7.3, sx * 7.6), 19.6, -18.8), "iron")
    # ------------------------------------------------------------------ grosse tête portée en avant, gueule entrouverte
    m.bone("head", (0, 19.0, -22.0), N)
    H = "head"
    m.box(H, "crane", (-7.0, 14.6, -30.6), (7.0, 25.2, -22.0), {"bottom": "fur_light", "all": "fur"})
    m.box(H, "crane_dessus", (-5.4, 25.2, -29.8), (5.4, 25.8, -22.8), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        # bajoues claires, très larges (tête plus large que le cou)
        m.box(H, "joue_" + s, (min(sx * 7.0, sx * 8.4), 14.0, -29.4), (max(sx * 7.0, sx * 8.4), 20.6, -22.6), "fur_light")
        m.box(H, "joue_touffe_" + s, (min(sx * 8.4, sx * 9.1), 14.6, -28.0), (max(sx * 8.4, sx * 9.1), 19.0, -23.4), "fur_light_shade")
        m.box(H, "arcade_" + s, (min(sx * 1.0, sx * 7.0), 21.8, -31.4), (max(sx * 1.0, sx * 7.0), 23.2, -30.0), "fur_shade")
    m.box(H, "museau", (-5.0, 15.6, -36.4), (5.0, 21.4, -30.6), "fur_light")
    m.box(H, "chanfrein", (-3.4, 21.4, -35.6), (3.4, 22.6, -30.6), "fur")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "babine_" + s, (min(sx * 1.6, sx * 5.4), 14.6, -36.2), (max(sx * 1.6, sx * 5.4), 16.6, -30.8), "fur_light_shade")
    m.box(H, "truffe", (-2.0, 20.0, -37.0), (2.0, 21.6, -36.2), "nose")
    m.box(H, "levre", (-1.0, 16.0, -36.7), (1.0, 19.8, -36.3), "fur_light_shade")
    # gueule entrouverte : palais sombre et rangée de petites dents sous le museau
    m.box(H, "palais", (-3.2, 14.2, -35.8), (3.2, 14.6, -27.0), "mouth")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "dents_" + s, (min(sx * 1.4, sx * 2.0), 13.4, -35.6), (max(sx * 1.4, sx * 2.0), 14.6, -33.6), "fang")
    # casque de cuir : calotte entre les oreilles, bandeau, sangle de nez et oreillettes rivetées
    m.box(H, "casque_front", (-2.4, 25.2, -30.2), (2.4, 26.2, -24.0), "helmet")
    m.box(H, "casque_calotte", (-5.0, 25.2, -30.2), (5.0, 25.9, -26.6), "helmet")
    m.box(H, "casque_bord", (-7.4, 22.8, -25.4), (7.4, 25.6, -23.8), "helmet")
    m.box(H, "casque_chanfrein", (-3.2, 22.4, -36.0), (3.2, 23.4, -30.0), "helmet")
    m.box(H, "casque_nez", (-3.8, 22.2, -34.0), (3.8, 23.0, -33.0), "helmet")
    m.box(H, "casque_front_bas", (-2.2, 23.6, -31.0), (2.2, 25.8, -30.0), "helmet")
    m.box(H, "nuque", (-6.0, 15.0, -24.0), (6.0, 24.8, -22.0), "fur_shade")
    m.box(H, "casque_rivet", (-0.8, 26.2, -28.2), (0.8, 26.6, -26.6), "gold")
    m.box(H, "casque_rivet_nez", (-0.6, 23.4, -33.8), (0.6, 23.7, -32.6), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "casque_joue_" + s, (min(sx * 7.0, sx * 7.6), 22.2, -29.6), (max(sx * 7.0, sx * 7.6), 25.2, -24.2), "helmet")
        m.box(H, "casque_rivet_" + s, (min(sx * 7.6, sx * 8.0), 23.2, -27.8), (max(sx * 7.6, sx * 8.0), 24.6, -26.4), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.bone("glow_eye_" + s, (sx * 6.0, 20.3, -30.6), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 3.8, sx * 7.05), 19.4, -31.2), (max(sx * 3.8, sx * 7.05), 21.2, -29.4), "glow_eye")
    # canines en sabre : très longues, blanches, qui pendent bien sous la mâchoire, devant elle
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 3.5
        m.box(H, "sabre_racine_" + s, (x - 1.7, 13.0, -36.2), (x + 1.7, 15.6, -33.2), "fang")
        m.box(H, "sabre_" + s, (x - 1.5, 9.4, -36.0), (x + 1.5, 13.0, -33.4), "fang")
        m.box(H, "sabre_bas_" + s, (x - 1.25, 6.4, -35.8), (x + 1.25, 9.4, -33.7), "fang")
        m.box(H, "sabre_pointe_" + s, (x - 0.9, 4.4, -35.6), (x + 0.9, 6.4, -34.1), "fang")
        m.box(H, "sabre_bout_" + s, (x - 0.5, 3.2, -35.5), (x + 0.5, 4.4, -34.5), "fang")
    for s, sx in (("l", -1), ("r", 1)):
        e = "ear_" + s
        m.bone(e, (sx * 4.8, 26.2, -25.2), H)
        m.box(e, "oreille_" + s, (sx * 4.8 - 1.8, 26.2, -25.9), (sx * 4.8 + 1.8, 28.2, -24.5), "fur_dark")
        m.box(e, "oreille_pointe_" + s, (sx * 4.8 - 0.9, 28.2, -25.7), (sx * 4.8 + 0.9, 29.6, -24.7), "fur_dark")
        m.box(e, "oreille_creux_" + s, (sx * 4.8 - 0.9, 26.4, -26.1), (sx * 4.8 + 0.9, 27.8, -25.9), "fur_light_shade")
    # mâchoire entrouverte (ouverte de 12° au repos, dans la pièce : l'os n'a pas de rotation de repos)
    jo = (0, 14.4, -24.4)
    m.bone("jaw", jo, H)
    m.box("jaw", "machoire", (-3.6, 11.6, -33.0), (3.6, 13.8, -25.6), "fur_light", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "menton", (-1.8, 11.2, -35.0), (1.8, 13.8, -33.0), "fur_light_shade", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "gueule", (-2.8, 13.8, -32.8), (2.8, 14.2, -25.8), "mouth", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "dents_bas", (-1.4, 14.2, -34.6), (1.4, 14.8, -33.4), "fang", rot=(-12, 0, 0), origin=jo)
    # ------------------------------------------------------------------ queue en trois segments, tombante
    m.bone("tail", (0, 22.4, 18.6), B)
    m.box("tail", "queue1", (-2.3, 20.2, 18.4), (2.3, 24.4, 24.8), "fur", rot=(-6, 0, 0), origin=(0, 22.4, 18.6))
    m.bone("tail_2", (0, 21.4, 24.6), "tail")
    m.box("tail_2", "queue2", (-1.9, 19.2, 24.4), (1.9, 23.0, 30.8), "fur", rot=(-16, 0, 0), origin=(0, 21.4, 24.6))
    m.bone("tail_3", (0, 19.6, 30.4), "tail_2")
    m.box("tail_3", "queue3", (-1.6, 17.5, 30.2), (1.6, 20.7, 35.6), "fur", rot=(-24, 0, 0), origin=(0, 19.6, 30.4))
    m.box("tail_3", "queue_bout", (-1.3, 16.7, 35.2), (1.3, 19.5, 38.0), "fur_dark", rot=(-24, 0, 0), origin=(0, 19.6, 30.4))
    # ------------------------------------------------------------------ pattes (dans root : pieds au sol) ; avant puissantes, un peu fléchies
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 4.4
        fl = "leg_f" + s
        piv = (x, 20.0, -12.5)
        m.bone(fl, piv, "root")
        # bras incliné vers l'avant, coude en arrière : la patte avant fléchie de la référence
        m.box(fl, "epaule_" + s, (x - 3.2, 9.0, -16.0), (x + 3.2, 14.6, -9.0), "fur", rot=(8, 0, 0), origin=piv)
        m.box(fl, "epaule_haut_" + s, (x - 3.1, 14.6, -13.8), (x + 3.1, 17.4, -9.2), "fur", rot=(8, 0, 0), origin=piv)
        lo = (x, 9.6, -14.4)
        m.bone(fl + "_low", lo, fl)
        m.box(fl + "_low", "avant_bras_" + s, (x - 2.9, 3.0, -16.6), (x + 2.9, 10.0, -11.6), "fur_light", rot=(-4, 0, 0), origin=lo)
        m.box(fl + "_low", "avant_bras_tache_" + s, (x - 3.0, 6.2, -16.8), (x + 3.0, 9.4, -16.5), "fur_light_shade", rot=(-4, 0, 0), origin=lo)
        paw(m, fl + "_low", "patte_av_" + s, x, -14.8, big=True)
        bl = "leg_b" + s
        m.bone(bl, (x, 19.0, 14.5), "root")
        m.box(bl, "cuisse_" + s, (x - 2.7, 9.6, 10.8), (x + 2.7, 20.4, 18.4), "fur")
        m.bone(bl + "_low", (x, 10.0, 15.0), bl)
        m.box(bl + "_low", "jarret_" + s, (x - 2.6, 2.8, 12.6), (x + 2.6, 10.4, 17.4), "fur_light")
        m.box(bl + "_low", "jarret_tache_" + s, (x - 2.7, 5.0, 17.0), (x + 2.7, 9.2, 17.6), "fur_light_shade")
        paw(m, bl + "_low", "patte_ar_" + s, x, 15.0)
    return m


def paw(m, bone, name, x, z, big=False):
    """Grosse patte de félin : semelle large, quatre doigts devant (plus larges à l'avant)."""
    k = 1.1 if big else 1.0
    m.box(bone, name, (x - 3.5 * k, 0, z - 3.4), (x + 3.5 * k, 3.0, z + 2.6), "paw")
    for i, dx in enumerate((-2.55, -0.85, 0.85, 2.55)):
        m.box(bone, "%s_doigt%d" % (name, i), (x + dx * k - 0.75 * k, 0, z - 4.3), (x + dx * k + 0.75 * k, 2.0, z - 3.4), "paw")
    m.box(bone, name + "_poignet", (x - 3.0 * k, 3.0, z - 2.6), (x + 3.0 * k, 3.6, z + 2.0), "fur_light_shade")


# pièces portées serrées sur la peau : elles plient avec la jointure comme la fourrure (rendu.flesh_names)
SKIN = ("collier", "casque_bord", "nuque", "sangle_")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=40, el=8, fov=50, fill=0.95)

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
