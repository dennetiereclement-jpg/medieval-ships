"""#6 smilodon_vapeur : tigre à dents de sabre à vapeur (équipe A2, 1.50.0).

D'après la case 06 de la planche : félin bas et compact, épaules hautes et dos qui descend en courbe (tranches fines
chanfreinées) vers la croupe ; pelage sable taché de brun en taches irrégulières sur le dos et les flancs, dessous
plus clair ; grosse tête de félin modelée (crâne arrondi, front, arcades, museau en deux paliers, joues, oreilles
rondes, nez sombre), gueule entrouverte ; canines fines et longues qui sortent sous la babine et descendent bien
sous le menton en s'inclinant vers l'arrière ; yeux orange lumineux, bandeau de cuir ; armure brune et rouille
bordée d'or : plaque sur le garrot, épaulières portant une chaudière à trois fentes lumineuses, plaque arrière avec
un engrenage de bronze ; sangles et boucles dorées ; selle de cuir, couverture roulée, ballot, coffre et coffret à
lucarne lumineuse, sacoches ; longue queue tombante ; pattes avant puissantes, coude plié.
"""
import numpy as np

import montlib

ID = "smilodon_vapeur"

MATS = {
    # pelage sable taché de brun en taches irrégulières sur le dos et les flancs, dessous plus clair (case 06)
    "fur": ("fur", dict(base="a6865a", spots=[("6e4a2a", 0.11, 2, 4), ("8e6a40", 0.15, 3, 5), ("b49466", 0.06, 2, 3)])),
    "fur_shade": ("fur", dict(base="90704a", spots=[("664426", 0.12, 2, 4), ("86643c", 0.10, 3, 4)])),
    "fur_dark": ("fur", dict(base="5e3e24", spots=[("4e3320", 0.18, 2, 3)])),
    "fur_light": ("fur", dict(base="b89e74", spots=[("a08660", 0.16, 2, 3), ("8c6640", 0.07, 2, 3)])),
    "fur_light_shade": ("fur", dict(base="a28862", spots=[("8c7450", 0.14, 2, 3), ("7c5a38", 0.07, 2, 3)])),
    "nose": ("plain", dict(base="2a1c16", noise=2)),
    "mouth": ("plain", dict(base="6a2820", noise=2)),
    "fang": ("plain", dict(base="e2d4b2", spots=[("cfc09c", 0.14, 2, 3)])),
    "fang_tip": ("plain", dict(base="f8f2e2")),
    "helmet": ("leather", dict(base="6e4022", stitch_col="b88450")),
    "paw": ("fur", dict(base="ae946c", spots=[("967c58", 0.16, 2, 3)])),
    "chest_box": ("wood", dict(base="6a4226")),
    "saddle": ("leather", dict(base="70391e", stitch_col="c08a50")),
    "pack": ("leather", dict(base="5e3820", stitch_col="b08050")),
    # armure brune et rouille, bordée d'or (remplace l'acier commun)
    "steel": ("metal", dict(base="6a4a32", spots=[("7e4c2a", 0.16, 2, 3), ("5c3f2a", 0.10, 2, 3)])),
    "steel_dark": ("metal", dict(base="4a3424", rivets=False)),
    "rust": ("metal", dict(base="8a4a26", spots=[("783e20", 0.16, 2, 3), ("9a5a30", 0.08, 2, 3)])),
}

X = 7.6  # demi-largeur du tronc


def build():
    m = montlib.Model(ID, MATS, tex_size=256)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 19, 0), "root")
    B = "body"
    belly = {"bottom": "fur_light", "all": "fur"}
    # ------------------------------------------------------------------ tronc : épaules hautes, dos qui descend vers la croupe
    # dos en courbe : quatorze tranches fines, chacune chanfreinée (un chapeau plus étroit de 0,9 px sur les arêtes du dos)
    tr = ((-17.4, -16.4, 12.2, 26.4, 7.0), (-16.4, -15.4, 11.8, 27.4, 7.3), (-15.4, -13.0, 11.4, 27.9, X),
          (-13.0, -7.0, 11.4, 28.0, X), (-7.0, -5.0, 11.6, 27.7, 7.5), (-5.0, -1.0, 11.8, 27.3, 7.3),
          (-1.0, 3.0, 11.9, 27.0, 7.2), (3.0, 7.0, 12.2, 26.6, 7.1), (7.0, 10.0, 12.6, 26.2, 7.0),
          (10.0, 12.4, 12.9, 25.9, 7.0), (12.4, 14.4, 13.2, 25.5, 6.9), (14.4, 16.4, 13.5, 25.0, 6.8),
          (16.4, 17.6, 13.9, 24.5, 6.6), (17.6, 18.4, 14.4, 23.8, 6.3))
    for i, (z0, z1, y0, y1, hw) in enumerate(tr):
        mat = {"north": "fur_light", "bottom": "fur_light", "all": "fur"} if i < 2 else belly
        # arêtes du dos coupées à 45° (2 px) : le dos se lit rond ; les tranches se touchent, leurs bouts restent pleins
        m.rbox(B, "tronc%d" % i, (-hw, y0, z0), (hw, y1, z1), mat, c=2.2, corners="top", ends=i in (0, len(tr) - 1))
    m.box(B, "fesses", (-5.6, 15.0, 18.4), (5.6, 23.4, 19.4), "fur_shade")
    m.box(B, "fesses_bas", (-4.4, 16.2, 19.4), (4.4, 22.0, 19.9), "fur_shade")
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
    # ------------------------------------------------------------------ garrot : bosse des épaules sous une plaque rouille bordée d'or
    m.box(B, "garrot", (-6.0, 28.0, -17.0), (6.0, 29.0, -12.8), "fur")
    m.rbox(B, "plaque_garrot", (-6.6, 29.0, -16.6), (6.6, 30.2, -13.0), "rust", c=0.8, corners="top")
    m.box(B, "plaque_garrot_bord", (-6.8, 28.6, -17.2), (6.8, 29.4, -16.4), "gold")
    m.box(B, "plaque_garrot_arete", (-1.0, 30.0, -16.4), (1.0, 30.6, -13.2), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(B, "plaque_garrot_rivet_" + s, (sx * 4.6 - 0.5, 30.0, -15.4), (sx * 4.6 + 0.5, 30.4, -14.4), "brass")
    # ------------------------------------------------------------------ épaulières d'armure brune à bord d'or + chaudières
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
    # bords du tapis pliés sur le biseau du dos : ils tombent jusqu'au début du biseau (pas de vide sous le tapis)
    for k, (z0, z1, yb) in enumerate(((-5.0, 6.4, 26.6), (6.4, 12.4, 25.8), (12.4, 17.6, 24.8))):
        sl = [t for t in tr if t[0] < z1 and t[1] > z0]
        hw, ylo = min(t[4] for t in sl), min(t[3] for t in sl) - 2.2
        for s, sx in (("l", -1), ("r", 1)):
            m.box(S, "tapis_pli_%s%d" % (s, k), (min(sx * (hw - 2.2), sx * hw), ylo, z0), (max(sx * (hw - 2.2), sx * hw), yb + 0.3, z1),
                  "saddle")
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
    m.rbox(N, "cou_haut", (-6.2, 22.6, -20.0), (6.2, 27.0, -16.2), "fur", c=2.0, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collerette_" + s, (min(sx * 6.2, sx * 6.9), 17.8, -20.4), (max(sx * 6.2, sx * 6.9), 24.6, -17.0), "fur_shade")
    m.box(N, "collier", (-6.7, 17.6, -20.0), (6.7, 24.0, -18.2), "leather_dark")
    m.box(N, "collier_haut", (-5.4, 24.0, -20.0), (5.4, 26.6, -18.2), "leather_dark")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * 6.7, sx * 7.3), 18.0, -19.8), (max(sx * 6.7, sx * 7.3), 20.2, -18.4), "gold")
        m.box(N, "collier_rivet_coeur_" + s, (min(sx * 7.3, sx * 7.6), 18.6, -19.4), (max(sx * 7.3, sx * 7.6), 19.6, -18.8), "iron")
    # ------------------------------------------------------------------ grosse tête de félin, modelée : front, arcades, museau en deux paliers
    m.bone("head", (0, 19.0, -22.0), N)
    H = "head"
    # crâne arrondi par coins coupés : trois étages de plus en plus étroits, front en deux paliers
    m.rbox(H, "crane", (-6.4, 15.0, -29.0), (6.4, 25.0, -22.0), {"bottom": "fur_light", "all": "fur"}, c=2.8, corners="top")
    m.rbox(H, "front", (-5.4, 19.6, -30.6), (5.4, 24.0, -29.0), "fur", c=1.6, corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        # arcade au-dessus de l'oeil, joue ronde et touffe de bajoue claire
        m.box(H, "arcade_" + s, (min(sx * 1.0, sx * 6.0), 22.2, -31.4), (max(sx * 1.0, sx * 6.0), 23.4, -30.4), "fur_shade")
        m.rbox(H, "joue_" + s, (min(sx * 6.4, sx * 7.8), 14.6, -29.2), (max(sx * 6.4, sx * 7.8), 19.4, -23.6), "fur_light", c=0.9,
               corners=[(sx, 1)])
        m.box(H, "joue_haut_" + s, (min(sx * 6.4, sx * 7.0), 19.4, -28.6), (max(sx * 6.4, sx * 7.0), 21.2, -24.2), "fur_light_shade")
        m.box(H, "joue_touffe_" + s, (min(sx * 7.8, sx * 8.5), 15.2, -27.8), (max(sx * 7.8, sx * 8.5), 18.6, -24.8), "fur_light")
        m.box(H, "joue_touffe_bas_" + s, (min(sx * 6.0, sx * 7.2), 14.0, -28.4), (max(sx * 6.0, sx * 7.2), 14.6, -24.8), "fur_light_shade")
    # museau : un palier large, puis un palier étroit qui avance, nez sombre au bout
    m.rbox(H, "museau", (-4.8, 15.2, -33.2), (4.8, 20.4, -30.6), "fur_light", c=1.5, corners="top")
    m.rbox(H, "museau_avant", (-3.4, 15.4, -35.4), (3.4, 19.4, -33.2), "fur_light", c=1.2, corners="top")
    m.box(H, "chanfrein", (-2.4, 20.4, -33.4), (2.4, 21.2, -30.6), "fur")
    m.box(H, "chanfrein_avant", (-1.8, 19.4, -35.0), (1.8, 19.9, -33.2), "fur_shade")
    m.box(H, "truffe", (-1.6, 18.2, -36.0), (1.6, 19.8, -35.4), "nose")
    m.box(H, "truffe_haut", (-1.0, 19.8, -35.6), (1.0, 20.2, -34.8), "nose")
    for s, sx in (("l", -1), ("r", 1)):
        # babine qui pend : la canine sort dessous, sur le côté de la mâchoire supérieure
        m.box(H, "babine_" + s, (min(sx * 0.6, sx * 4.4), 14.4, -35.2), (max(sx * 0.6, sx * 4.4), 15.6, -30.8), "fur_light_shade")
    m.box(H, "levre", (-0.5, 15.6, -35.6), (0.5, 18.2, -35.4), "fur_light_shade")
    m.box(H, "palais", (-2.6, 14.0, -34.8), (2.6, 14.4, -27.0), "mouth")
    m.box(H, "dents", (-1.6, 13.4, -35.0), (1.6, 14.4, -34.2), "fang")
    m.box(H, "nuque", (-6.0, 15.0, -24.0), (6.0, 24.2, -22.0), "fur_shade")
    # bandeau de cuir sur le front, entre les arcades et les oreilles, rivets dorés
    m.box(H, "casque_bord", (-5.6, 23.8, -28.2), (5.6, 25.4, -26.6), "helmet")
    m.box(H, "casque_rivet", (-0.7, 25.4, -27.8), (0.7, 25.8, -27.0), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "casque_joue_" + s, (min(sx * 6.4, sx * 7.0), 21.6, -28.2), (max(sx * 6.4, sx * 7.0), 24.6, -26.6), "helmet")
        m.box(H, "casque_rivet_" + s, (min(sx * 7.0, sx * 7.3), 22.4, -27.8), (max(sx * 7.0, sx * 7.3), 23.6, -27.0), "gold")
    for s, sx in (("l", -1), ("r", 1)):
        m.bone("glow_eye_" + s, (sx * 4.4, 20.9, -30.6), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 3.0, sx * 5.8), 20.2, -31.0), (max(sx * 3.0, sx * 5.8), 21.6, -30.4), "glow_eye")
    # canines : fines (2 px), sous la babine sur les côtés, deux segments qui s'inclinent vers l'arrière, pointe claire
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 3.3
        b0, d0, L0 = np.array([x, 14.8, -33.6]), np.array([0.0, -1.0, 0.10]), 8.8
        m.horn(H, "sabre_" + s, tuple(b0), tuple(d0), L0, 1.0, 0.8, mat="fang", segs=2, curve=(0, 0, 0.36))
        m.horn(H, "sabre_pointe_" + s, tuple(horn_end(b0, d0, L0, 2, (0, 0, 0.36))), (0, -1.0, 0.5), 2.6, 0.7, 0.45,
               mat="fang_tip", segs=1)
    for s, sx in (("l", -1), ("r", 1)):
        e = "ear_" + s
        m.bone(e, (sx * 4.4, 24.2, -25.0), H)
        # oreilles rondes : base large, sommet plus étroit
        m.box(e, "oreille_" + s, (sx * 4.4 - 1.8, 24.0, -25.6), (sx * 4.4 + 1.8, 26.0, -24.4), "fur_dark")
        m.box(e, "oreille_haut_" + s, (sx * 4.4 - 1.1, 26.0, -25.5), (sx * 4.4 + 1.1, 26.8, -24.5), "fur_dark")
        m.box(e, "oreille_creux_" + s, (sx * 4.4 - 1.0, 24.6, -25.8), (sx * 4.4 + 1.0, 26.0, -25.6), "fur_light")
    # mâchoire entrouverte (ouverte de 12° au repos, dans les cubes : l'os n'a pas de rotation de repos), étroite
    # à l'avant pour passer entre les canines
    jo = (0, 14.4, -24.4)
    m.bone("jaw", jo, H)
    m.box("jaw", "machoire", (-2.2, 11.8, -33.0), (2.2, 13.8, -29.0), "fur_light", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "machoire_arriere", (-3.6, 11.8, -29.0), (3.6, 13.8, -25.6), "fur_light", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "menton", (-1.8, 11.2, -34.8), (1.8, 13.8, -33.0), "fur_light_shade", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "gueule", (-1.8, 13.8, -32.8), (1.8, 14.2, -25.8), "mouth", rot=(-12, 0, 0), origin=jo)
    m.box("jaw", "dents_bas", (-1.2, 13.8, -34.4), (1.2, 14.4, -33.4), "fang", rot=(-12, 0, 0), origin=jo)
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
        # coude un peu plié : bras incliné vers l'arrière, avant-bras qui revient vers l'avant
        m.box(fl, "epaule_" + s, (x - 3.2, 9.0, -16.0), (x + 3.2, 14.6, -9.0), "fur", rot=(-9, 0, 0), origin=piv)
        m.box(fl, "epaule_haut_" + s, (x - 3.1, 14.6, -13.8), (x + 3.1, 17.4, -9.2), "fur", rot=(-9, 0, 0), origin=piv)
        lo = (x, 9.6, -12.6)
        m.bone(fl + "_low", lo, fl)
        m.rbox(fl + "_low", "avant_bras_" + s, (x - 2.6, 3.0, -14.8), (x + 2.6, 9.6, -10.4), "fur_light", c=1.0, axis="y",
               rot=(14, 0, 0), origin=lo)
        m.box(fl + "_low", "avant_bras_tache_" + s, (x - 1.5, 6.0, -15.0), (x + 1.5, 9.0, -14.7), "fur_light_shade", rot=(14, 0, 0), origin=lo)
        paw(m, fl + "_low", "patte_av_" + s, x, -14.6, big=True)
        bl = "leg_b" + s
        m.bone(bl, (x, 19.0, 14.5), "root")
        m.box(bl, "cuisse_" + s, (x - 2.7, 9.6, 10.8), (x + 2.7, 20.4, 18.4), "fur")
        m.bone(bl + "_low", (x, 10.0, 15.0), bl)
        m.rbox(bl + "_low", "jarret_" + s, (x - 2.3, 2.8, 12.8), (x + 2.3, 10.4, 17.2), "fur_light", c=1.0, axis="y")
        m.box(bl + "_low", "jarret_tache_" + s, (x - 1.2, 5.0, 17.0), (x + 1.2, 9.2, 17.4), "fur_light_shade")
        paw(m, bl + "_low", "patte_ar_" + s, x, 15.0)
    return m


def horn_end(p, d, length, segs, curve):
    """Bout d'une corne de montlib.Model.horn (même pas à pas), pour y poser la pointe."""
    p, d, curve = np.asarray(p, float), np.asarray(d, float), np.asarray(curve, float)
    d = d / np.linalg.norm(d)
    for i in range(segs):
        dd = d + curve * (i + 0.5) / segs
        p = p + dd / np.linalg.norm(dd) * length / segs
    return p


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
