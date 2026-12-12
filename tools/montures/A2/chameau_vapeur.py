"""#9 chameau_vapeur : chameau à vapeur, une place, porteur de lanternes (équipe A2, 1.50.0).

D'après la case 09 de la planche : chameau brun moyen au long cou recourbé en C ; tête carrée, licol de cuir sombre à
rivets de bronze, oeil sombre à reflet dans un cadre de cuir, petites oreilles ; une lanterne à quatre vitres
lumineuses pend sous le museau au bout d'une chaînette (lantern_1) ; grand caparaçon d'acier bruni gris-brun,
bordé de bronze, avec un engrenage doré sur chaque flanc et des sangles à boucles ; chaîne dorée drapée sur le
poitrail ; selle et pile de bagages (rouleaux, sacs) avec un tuyau gris à l'avant gauche (smoke_0) ; sacoches à
l'arrière ; hautes pattes fauves à bandes sombres, sabots larges ; petite queue. Il tire le chariot bâché : hitch_0
au poitrail. Une seconde lanterne (lantern_2) pend à une potence derrière les bagages (la planche n'en montre qu'une,
le brief en demande plusieurs).
"""
import numpy as np

import montlib

ID = "chameau_vapeur"

MATS = {
    # pelage brun moyen, deux tons proches ; harnois d'acier bruni et de cuir (case 09)
    "fur": ("fur", dict(base="a87a4a", spots=[("966a3e", 0.22, 2, 4), ("b48654", 0.10, 2, 3)])),
    "fur_shade": ("fur", dict(base="8e6640", spots=[("7c5836", 0.20, 2, 3)])),
    "fur_dark": ("fur", dict(base="503622", spots=[("442e1c", 0.18, 2, 3)])),
    "fur_leg": ("fur", dict(base="9a7246", spots=[("886440", 0.20, 2, 4)])),
    "hoof": ("plain", dict(base="5a4434")),
    "nose_dark": ("plain", dict(base="3a2a1c", noise=2)),
    "halter": ("leather", dict(base="4e301c", stitch=False)),
    "caparison": ("metal", dict(base="584c40", spots=[("4c4238", 0.14, 2, 3), ("64503c", 0.08, 2, 3)])),
    "caparison_dark": ("metal", dict(base="3c342c", rivets=False)),
    "saddle": ("leather", dict(base="7e3a20", stitch_col="c08a50")),
    "pack": ("leather", dict(base="6e4024", stitch_col="b08050")),
    "pack_dark": ("leather", dict(base="4e2e1a", stitch_col="9a7048")),
}


def lantern(m, bone, name, top, w, h):
    """Lanterne : coeur lumineux, toit et fond de fer, montants aux coins et croix de fer sur chaque face (4 vitres)."""
    cx, cy, cz = top
    hw = w / 2
    m.box(bone, name + "_feu", (cx - hw + 0.25, cy - h + 0.2, cz - hw + 0.25), (cx + hw - 0.25, cy - 0.2, cz + hw - 0.25), "glow")
    m.box(bone, name + "_toit", (cx - hw - 0.3, cy, cz - hw - 0.3), (cx + hw + 0.3, cy + 0.8, cz + hw + 0.3), "iron")
    m.box(bone, name + "_toit2", (cx - hw + 0.6, cy + 0.8, cz - hw + 0.6), (cx + hw - 0.6, cy + 1.3, cz + hw - 0.6), "bronze")
    m.box(bone, name + "_fond", (cx - hw - 0.2, cy - h - 0.6, cz - hw - 0.2), (cx + hw + 0.2, cy - h, cz + hw + 0.2), "iron")
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, z = cx + dx * hw, cz + dz * hw
        m.box(bone, "%s_montant%d" % (name, i), (x - 0.35, cy - h, z - 0.35), (x + 0.35, cy, z + 0.35), "iron")
    for f, sz in (("av", -1), ("ar", 1)):
        z = cz + sz * hw
        m.box(bone, "%s_croix_v_%s" % (name, f), (cx - 0.25, cy - h, z - 0.12), (cx + 0.25, cy, z + 0.12), "iron")
        m.box(bone, "%s_croix_h_%s" % (name, f), (cx - hw, cy - h / 2 - 0.25, z - 0.12), (cx + hw, cy - h / 2 + 0.25, z + 0.12), "iron")
    for f, sx in (("g", -1), ("d", 1)):
        x = cx + sx * hw
        m.box(bone, "%s_croix_v_%s" % (name, f), (x - 0.12, cy - h, cz - 0.25), (x + 0.12, cy, cz + 0.25), "iron")
        m.box(bone, "%s_croix_h_%s" % (name, f), (x - 0.12, cy - h / 2 - 0.25, cz - hw), (x + 0.12, cy - h / 2 + 0.25, cz + hw), "iron")


def build():
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.9)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 18, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ tronc, bosse, caparaçon d'acier
    m.box(B, "tronc", (-6.4, 13, -13), (6.4, 21, 16), "fur")
    m.box(B, "poitrail", (-5.6, 12.4, -15), (5.6, 20, -13), "fur")
    m.box(B, "croupe", (-6.0, 13.4, 16), (6.0, 20.6, 18), "fur")
    m.rbox(B, "bosse", (-5.0, 21, -6), (5.0, 23.4, 8), "fur", c=1.6, corners="top")
    # avant de la bosse, bien visible devant la selle (sous les jambes du cavalier)
    m.rbox(B, "bosse_avant", (-3.6, 21.8, -10.6), (3.6, 24.2, -4.8), "fur", c=1.3, corners="top")
    m.bone("hitch_0", (0, 15, -15.2), B)
    m.box(B, "caparacon_dessus", (-7.2, 21, -11.0), (7.2, 21.8, 17.4), "caparison")
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 6.4, sx * 7.2
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(B, "caparacon_" + s, (lo, 11.6, -13.6), (hi, 21.8, 17.4), "caparison")
        m.box(B, "caparacon_coin_" + s, (min(sx * 4.6, xo), 16.4, -14.4), (max(sx * 4.6, xo), 21.8, -13.6), "caparison")
        m.box(B, "caparacon_epaule_" + s, (min(sx * 4.6, xo), 21.0, -13.6), (max(sx * 4.6, xo), 21.8, -11.0), "caparison")
        m.box(B, "caparacon_bord_" + s, (min(sx * 7.0, sx * 7.5), 11.2, -14.6), (max(sx * 7.0, sx * 7.5), 12.0, 17.8), "bronze")
        m.box(B, "caparacon_bord_h_" + s, (min(sx * 7.0, sx * 7.5), 21.4, -14.0), (max(sx * 7.0, sx * 7.5), 22.0, 17.8), "bronze")
        # sangles verticales à boucle de laiton
        for i, z in enumerate((3.0, 10.4)):
            m.box(B, "sangle_%s%d" % (s, i), (min(sx * 7.2, sx * 7.6), 12.2, z), (max(sx * 7.2, sx * 7.6), 21.8, z + 1.2), "halter")
            m.box(B, "sangle_boucle_%s%d" % (s, i), (min(sx * 7.6, sx * 7.9), 14.0, z - 0.2), (max(sx * 7.6, sx * 7.9), 15.6, z + 1.4), "brass")
        # engrenage doré sur le flanc
        g = "gear_x_" + ("1" if s == "l" else "2")
        gx = sx * 7.7
        m.bone(g, (gx, 16.6, -3.0), B)
        m.gear(g, "engrenage_" + s, (gx, 16.6, -3.0), "x", 3.2, 0.8, mat="gold", teeth=8, segs=16, ring=1.2, tooth=(1.2, 1.15),
               hub_mat="wood_dark")
        m.box(g, "engrenage_centre_" + s, (min(gx, gx + sx * 0.7), 16.1, -3.5), (max(gx, gx + sx * 0.7), 17.1, -2.5), "brass")
        # sacoches arrière à rabat
        xi2, xo2 = sx * 7.2, sx * 9.0
        m.box(B, "sacoche_" + s, (min(xi2, xo2), 12.4, 11.8), (max(xi2, xo2), 19.4, 16.8), "pack")
        m.box(B, "sacoche_rabat_" + s, (min(xo2, xo2 + sx * 0.4), 16.0, 11.6), (max(xo2, xo2 + sx * 0.4), 19.6, 17.0), "pack_dark")
        m.box(B, "sacoche_boucle_" + s, (min(xo2 + sx * 0.4, xo2 + sx * 0.7), 15.2, 13.7), (max(xo2 + sx * 0.4, xo2 + sx * 0.7), 16.6, 14.9), "brass")
    # chaîne dorée drapée sur le poitrail (décor fixe ; les chain_* du contrat sont facultatives)
    pts = [(-7.0, 21.0, -13.4), (-6.2, 16.6, -14.8), (-4.8, 13.0, -15.6), (-2.0, 11.8, -15.8), (2.0, 11.8, -15.8),
           (4.8, 13.0, -15.6), (6.2, 16.6, -14.8), (7.0, 21.0, -13.4)]
    for i in range(len(pts) - 1):
        m.chain(B, "chaine_poitrail%d" % i, pts[i], pts[i + 1], links=3, mat="gold", size=1.0)
    # tuyau de vapeur gris à l'avant gauche (repère smoke_0), sur un collier de bronze
    px, pz = -7.8, -13.0
    m.box(B, "tuyau_pied", (px - 1.3, 19.4, pz - 1.3), (px + 1.3, 21.0, pz + 1.3), "bronze")
    m.box(B, "tuyau", (px - 0.9, 21.0, pz - 0.65), (px + 0.9, 29.0, pz + 0.65), "steel")
    m.box(B, "tuyau_b", (px - 0.65, 21.0, pz - 0.9), (px + 0.65, 29.0, pz + 0.9), "steel")
    m.box(B, "tuyau_bague", (px - 1.1, 26.0, pz - 1.1), (px + 1.1, 26.6, pz + 1.1), "brass")
    m.box(B, "tuyau_bouche", (px - 1.15, 29.0, pz - 1.15), (px + 1.15, 29.8, pz + 1.15), "steel_dark")
    m.bone("smoke_0", (px, 30.0, pz), B)
    # ------------------------------------------------------------------ selle, bagages, potence de la seconde lanterne
    m.bone("saddle", (0, 22, 2), B)
    S = "saddle"
    m.box(S, "tapis", (-5.6, 22.0, -4.8), (5.6, 23.4, 17.0), "saddle")
    m.box(S, "siege", (-4.4, 23.4, -3.6), (4.4, 24.6, 3.0), "saddle")
    m.box(S, "siege_creux", (-3.4, 24.6, -2.8), (3.4, 24.75, 2.4), "leather_dark")
    m.box(S, "pommeau", (-0.8, 24.6, -5.0), (0.8, 26.8, -3.8), "leather_dark")
    m.box(S, "pommeau_cap", (-1.0, 26.6, -5.2), (1.0, 27.1, -3.6), "brass")
    m.box(S, "troussequin", (-4.4, 24.6, 3.0), (4.4, 26.0, 4.2), "leather_dark")
    # quartiers de selle tombant sur le caparaçon : la selle se lit nettement sur l'acier
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "quartier_" + s, (min(sx * 7.3, sx * 7.8), 15.8, 4.4), (max(sx * 7.3, sx * 7.8), 22.4, 10.0), "saddle")
        m.box(S, "quartier_bord_" + s, (min(sx * 7.3, sx * 7.9), 15.4, 4.3), (max(sx * 7.3, sx * 7.9), 16.0, 10.1), "leather_dark")
        m.box(S, "quartier_clou_" + s, (min(sx * 7.8, sx * 8.1), 18.6, 6.7), (max(sx * 7.8, sx * 8.1), 19.6, 7.7), "brass")
    m.bone("seat_0", (0, 24.8, 0.0), S)
    m.roll(S, "rouleau_brun", (0, 25.2, 5.8), 12.4, 1.8, axis="x", mat="roll_brown")
    m.box(S, "sac", (-5.6, 23.4, 7.4), (5.6, 27.2, 12.8), "pack")
    m.strap(S, "sac_sangle_a", -5.6, 5.6, 23.4, 27.2, 8.4, 9.2)
    m.strap(S, "sac_sangle_b", -5.6, 5.6, 23.4, 27.2, 11.0, 11.8)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "sac_boucle_" + s, (min(sx * 6.0, sx * 6.3), 24.6, 8.2), (max(sx * 6.0, sx * 6.3), 25.8, 9.4), "brass")
    m.roll(S, "rouleau_rouge", (0.6, 28.6, 9.8), 10.4, 1.5, axis="x", mat="roll_red", straps=2)
    m.box(S, "coffret", (-4.4, 27.2, 11.4), (-0.8, 29.2, 13.4), "steel")
    m.box(S, "sac_arriere", (-5.0, 23.4, 12.8), (5.0, 26.2, 16.6), "pack_dark")
    m.roll(S, "rouleau_arriere", (0, 27.2, 15.0), 9.0, 1.2, axis="x", mat="roll_tan", straps=1)
    # potence : une tige de fer qui sort derrière les bagages, crochet de la seconde lanterne
    m.box(S, "potence_pied", (-5.0, 24.0, 16.6), (-3.8, 27.6, 17.6), "iron")
    m.box(S, "potence", (-5.0, 27.0, 17.6), (-3.8, 27.8, 23.0), "iron")
    m.box(S, "potence_crochet", (-4.7, 26.0, 22.2), (-4.1, 27.0, 22.8), "iron")
    m.bone("lantern_2", (-4.4, 26.0, 22.5), S)
    m.chain("lantern_2", "chainette_2", (-4.4, 26.0, 22.5), (-4.4, 24.2, 22.5), links=2, mat="iron", size=0.7)
    lantern(m, "lantern_2", "lanterne_2", (-4.4, 23.6, 22.5), 2.8, 3.6)
    # ------------------------------------------------------------------ long cou recourbé en C
    m.bone("neck", (0, 17, -13), B)
    N = "neck"
    # quatre tronçons à rotation progressive, chacun à section octogonale (arêtes coupées à 45°)
    for nm, ctr, size, mat, rx, cc in (("cou_a", (0, 17.6, -16.0), (6.6, 6.4, 6.0), "fur", -34, 1.5),
                                        ("cou_b", (0, 21.6, -18.6), (6.6, 6.4, 5.8), "fur", -12, 1.5),
                                        ("cou_c", (0, 26.6, -18.6), (6.4, 6.2, 5.6), "fur", 10, 1.4),
                                        ("cou_d", (0, 30.6, -17.4), (6.2, 4.4, 5.4), "fur_shade", 22, 1.4)):
        ctr, size = np.array(ctr, float), np.array(size, float)
        m.rbox(N, nm, ctr - size / 2, ctr + size / 2, mat, c=cc, axis="y", rot=(rx, 0, 0), origin=ctr, ends=False)
    # collier de licol sous la tête
    m.box(N, "collier", (-3.5, 30.2, -19.8), (3.5, 31.6, -14.6), "halter")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * 3.5, sx * 3.9), 30.4, -18.0), (max(sx * 3.5, sx * 3.9), 31.4, -17.0), "bronze")
    # ------------------------------------------------------------------ tête carrée, licol, lanterne sous le museau
    m.bone("head", (0, 30.4, -16.4), N)
    H = "head"
    # crâne et museau en trapèze : arêtes du haut coupées à 45°
    m.rbox(H, "crane", (-3.8, 31.6, -19.6), (3.8, 39.2, -12.6), "fur", c=1.4, corners="top")
    m.rbox(H, "museau", (-3.2, 31.0, -26.4), (3.2, 37.4, -19.6), "fur", c=1.4, corners="top")
    m.box(H, "levre", (-3.0, 30.4, -26.0), (3.0, 31.4, -19.8), "fur_shade")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "narine_" + s, (min(sx * 0.8, sx * 2.4), 34.6, -26.6), (max(sx * 0.8, sx * 2.4), 35.4, -26.4), "nose_dark")
        m.box(H, "narine_fente_" + s, (min(sx * 1.6, sx * 2.4), 35.4, -26.6), (max(sx * 1.6, sx * 2.4), 36.0, -26.4), "nose_dark")
        # oeil sombre à reflet dans un cadre de cuir
        m.box(H, "oeil_cadre_" + s, (min(sx * 3.8, sx * 4.2), 34.2, -18.6), (max(sx * 3.8, sx * 4.2), 37.0, -15.6), "halter")
        m.box(H, "oeil_" + s, (min(sx * 4.2, sx * 4.4), 34.7, -18.0), (max(sx * 4.2, sx * 4.4), 36.5, -16.2), "eye_dark")
        # licol : montants de joue, rivets de bronze
        m.box(H, "licol_joue_" + s, (min(sx * 3.8, sx * 4.15), 32.2, -23.0), (max(sx * 3.8, sx * 4.15), 33.6, -12.8), "halter")
        m.box(H, "licol_rivet_" + s, (min(sx * 4.15, sx * 4.6), 32.0, -16.2), (max(sx * 4.15, sx * 4.6), 33.8, -14.6), "bronze")
        m.box(H, "licol_rivet_av_" + s, (min(sx * 3.5, sx * 3.9), 32.5, -23.4), (max(sx * 3.5, sx * 3.9), 33.9, -22.0), "bronze")
        e = "ear_" + s
        m.bone(e, (sx * 3.0, 38.4, -13.4), H)
        m.box(e, "oreille_" + s, (min(sx * 2.0, sx * 3.8), 37.7, -14.2), (max(sx * 2.0, sx * 3.8), 40.4, -12.8), "fur_shade")
        m.box(e, "oreille_creux_" + s, (min(sx * 2.4, sx * 3.4), 38.8, -14.4), (max(sx * 2.4, sx * 3.4), 40.0, -14.2), "fur_dark")
    m.box(H, "muserolle", (-3.5, 32.4, -23.2), (3.5, 33.8, -21.8), "halter")
    m.box(H, "frontal", (-4.0, 36.6, -13.8), (4.0, 37.6, -12.8), "halter")
    m.bone("jaw", (0, 31.2, -22.6), H)
    m.box("jaw", "machoire", (-2.8, 29.4, -25.0), (2.8, 31.2, -22.6), "fur_shade")
    # lanterne sous le bout du museau : anneau, chaînette, lanterne à quatre vitres (devant la mâchoire)
    m.box(H, "anneau_tige", (-0.4, 30.6, -28.0), (0.4, 31.2, -26.2), "brass")
    m.box(H, "anneau", (-0.6, 29.9, -28.0), (0.6, 30.6, -27.2), "brass")
    m.bone("lantern_1", (0, 30.0, -27.6), H)
    m.chain("lantern_1", "chainette_1", (0, 30.0, -27.6), (0, 27.6, -27.6), links=3, mat="brass", size=0.8)
    lantern(m, "lantern_1", "lanterne_1", (0, 27.2, -27.6), 3.2, 3.8)
    # ------------------------------------------------------------------ petite queue
    m.bone("tail", (0, 19.0, 18.0), B)
    # queue qui part vers l'arrière et retombe (un tangage positif la ramène à la verticale, pas dans la croupe)
    # queue en tronçons octogonaux qui s'affinent
    m.rbox("tail", "queue1", (-1.2, 15.4, 17.4), (1.2, 19.4, 19.2), "fur", c=0.6, axis="y", rot=(-40, 0, 0), origin=(0, 19.0, 18.0))
    m.bone("tail_2", (0, 16.4, 20.6), "tail")
    m.rbox("tail_2", "queue2", (-1.0, 13.2, 19.8), (1.0, 16.8, 21.4), "fur_shade", c=0.5, axis="y", rot=(-22, 0, 0),
           origin=(0, 16.4, 20.6))
    m.bone("tail_3", (0, 13.6, 21.8), "tail_2")
    m.rbox("tail_3", "queue3", (-1.2, 10.8, 21.0), (1.2, 14.0, 22.6), "fur_dark", c=0.6, axis="y", rot=(-10, 0, 0),
           origin=(0, 13.6, 21.8))
    # ------------------------------------------------------------------ hautes pattes à bandes sombres
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z in (("f", -9.6), ("b", 12.6)):
            x = sx * 3.9
            L = "leg_%s%s" % (fb, s)
            # pivot de hanche bas (le haut de la cuisse tourne à l'envers dans le corps) : au galop les sabots avant et
            # arrière, qui se rapprochent de ±35°, ne se touchent pas
            m.bone(L, (x, 14, z), "root")
            # pattes coniques à section octogonale : cuisse épaisse, canon fin entre le genou et la bande
            m.rbox(L, "cuisse_%s%s" % (fb, s), (x - 2.0, 8.6, z - 2.4), (x + 2.0, 16.6, z + 2.4), "fur_leg", c=0.9, axis="y")
            Lo = L + "_low"
            m.bone(Lo, (x, 8.4, z + 2.2), L)
            m.box(Lo, "genou_%s%s" % (fb, s), (x - 2.3, 6.8, z - 2.4), (x + 2.3, 8.8, z + 2.3), "fur_dark")
            m.rbox(Lo, "canon_%s%s" % (fb, s), (x - 1.7, 3.4, z - 1.8), (x + 1.7, 6.8, z + 1.8), "fur_leg", c=0.7, axis="y")
            m.box(Lo, "bande_%s%s" % (fb, s), (x - 2.2, 2.4, z - 2.3), (x + 2.2, 3.4, z + 2.3), "fur_dark")
            # pied large et rond (section octogonale), sabot double : fente sombre au milieu de l'avant
            m.rbox(Lo, "sabot_%s%s" % (fb, s), (x - 2.8, 0, z - 3.1), (x + 2.8, 2.4, z + 2.7), "hoof", c=1.4, axis="y")
            m.box(Lo, "sabot_fente_%s%s" % (fb, s), (x - 0.2, 0.1, z - 3.2), (x + 0.2, 2.2, z - 2.4), "nose_dark")
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ("collier", "frontal", "muserolle", "licol_joue")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=36, el=9, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.3, 2.4],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.2, "course": 7.5, "acceleration": 2.6, "virage": 6.0, "recul": 1.6},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 7.0, "hauteur": 2.6},
    "sons": {"pas": "minecraft:entity.camel.step", "cri": "minecraft:entity.camel.ambient",
             "souffle": "minecraft:entity.camel.stand", "meca": "minecraft:block.piston.contract"},
    "fumee": "vapeur",
}
