"""necro_panneau_funeraire (1.37.0, groupe D) : panneau funeraire (case 6 de necro2.png).

Poteau de bois sur un socle de pierres taillees (plinthe + deux blocs), chapeau ; trois planches en fleche peintes
(haut gauche : crane ; droite : runes « Bɛn » + crane ; basse gauche : nue) et une petite planche au dos ; equerre de
fer rivetee ; meches de mousse verte qui pendent des planches et du chapeau (plans), coussins de mousse.
~3.0 x 3.1 x 0.8 blocs. Os : fx_soul_0 (ame discrete) ; only_necrotique_runes (runes violettes du socle),
only_sang_coulures (sang sur les planches, flaque), only_impie_poison (coulures de poison vert, flaque),
only_spectral_givre (givre, stalactites).
    python3 tools/necro/generate_necro_panneau_funeraire.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_panneau_funeraire"
REQUIRED = ("fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_poison", "only_spectral_givre")


def px(*v):
    return [x / 16.0 for x in v]


def board(m, bone, name, x0, x1, y0, y1, z0, z1, front, tip):
    """Planche peinte (face avant = image) et pointe de fleche en gradins (tip = -1 a gauche, +1 a droite)."""
    b = m.box(bone, name, *px(x0, y0, z0, x1, y1, z1), {"all": "wood_s", "+z": front})
    h = y1 - y0
    edge = x0 if tip < 0 else x1
    steps = [(1.5, 1), (1.5, 2), (1.0, 3)] if h >= 7 else [(1.5, 1), (1.0, 2)]
    pos = edge
    for i, (w, inset) in enumerate(steps):
        a, bb = (pos - w, pos) if tip < 0 else (pos, pos + w)
        m.box(bone, "%s_pointe%d" % (name, i), *px(a, y0 + inset, z0 + 0.25 * (i % 2), bb, y1 - inset, z1 - 0.25 * (i % 2)),
              "wood_s")
        pos = a if tip < 0 else bb
    return b


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(6)
    # socle : plinthe, deux blocs de pierre empiles
    plinthe = m.box(r, "plinthe", *px(-7, 0, -5, 7, 3, 5), "block")
    bloc0 = m.box(r, "bloc0", *px(-4.5, 3, -4, 4.5, 8, 4), "block_moss")
    bloc1 = m.box(r, "bloc1", *px(-4, 8, -3.5, 4, 13, 3.5), "block")
    m.box(r, "eclat", *px(5.5, 0, 3.5, 8.5, 1.5, 6.5), "block_d")
    m.box(r, "eclat2", *px(-9.5, 0, -2, -7.5, 1, 1), "block_d")
    # poteau et chapeau
    m.box(r, "poteau", *px(-3, 13, -3, 3, 46, 3), "wood_v")
    chapeau = m.box(r, "chapeau", *px(-3.5, 46, -3.5, 3.5, 50, 3.5), "wood_v")
    # planches (avant du poteau) et petite planche au dos
    b1 = board(m, r, "planche_haut", -21, 12, 34, 42, 3, 6, "sign_skull", -1)
    b2 = board(m, r, "planche_droite", -2, 24, 25, 33, 3, 6, "sign_text", 1)
    b3 = board(m, r, "planche_basse", -19, 4, 17, 23, 3, 5.5, "sign_plain", -1)
    board(m, r, "planche_dos", -2, 12, 42.5, 46, -6, -3, "wood_s", 1)
    # equerre de fer rivetee
    m.box(r, "equerre", *px(-2.5, 21.5, 6, 1.5, 26.5, 6.75), "iron")
    m.box(r, "rivet", *px(-1.25, 23.5, 6.75, -0.25, 24.5, 7.25), "iron")
    m.box(r, "rivet2", *px(19.5, 31, 6, 20.5, 32, 6.5), "iron")
    # mousse : coussins (detail) et meches pendantes (plans)
    m.box(m.detail, "mousse_chapeau", *px(-4, 49.5, -4, 4, 51, 3), "moss")
    m.box(m.detail, "mousse_chapeau_av", *px(-3, 47.5, 3, 2.5, 50.25, 4.5), "moss")
    m.box(m.detail, "mousse_b1", *px(-1.5, 41.5, 2.5, 12.5, 43, 6.5), "moss")
    m.box(m.detail, "mousse_b3", *px(-14.5, 22.5, 2.5, -4.5, 24, 6), "moss")
    m.box(m.detail, "mousse_b2", *px(13, 32.5, 2.5, 21.5, 34, 6.5), "moss")
    m.box(m.detail, "mousse_bloc", *px(-5, 7.5, -2, -1, 9, 4.5), "moss")
    D = lambda *a: [x / 16.0 for x in a]  # noqa: E731
    nd.moss_drip(m, "mousse_poteau", "+z", *D(-2.5, 49, 3.5, 12, 5), "moss_drip_b")
    nd.moss_drip(m, "mousse_haut", "+z", *D(0, 47, 7.0, 17, 7), "moss_drip_l")
    nd.moss_drip(m, "mousse_basse", "+z", *D(-13.5, 24, 6.25, 17, 8), "moss_drip_l")
    nd.moss_drip(m, "mousse_droite", "+z", *D(13.5, 34, 7.0, 15, 7), "moss_drip_l")
    nd.moss_drip(m, "mousse_haut_g", "+z", *D(-11, 34.5, 6.75, 8, 6), "moss_drip_c")
    nd.moss_drip(m, "mousse_flanc", "+x", *D(-2.5, 49, -3.75, 12, 5), "moss_drip_b")
    nd.moss_drip(m, "mousse_dos", "+z", *D(3.5, 46, -6.5, 9, 6), "moss_drip")
    # pied : touffes d'herbe, petits debris
    for i, (x, z, s) in enumerate(((-0.55, 0.3, 0.34), (0.5, -0.25, 0.3), (-0.3, -0.45, 0.24), (0.62, 0.42, 0.22))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_b", "grass_c")[i % 3])
    nd.debris(m, "debris", 0.05, 0.1, 0.75, 0.55, n=6, seed=61)
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_bloc0", bloc0, "+z", 0.5, s=0.11)
    nd.rune(m, on, "rune_bloc1", bloc1, "+z", 0.5, s=0.09)
    nd.rune(m, on, "rune_flanc", bloc0, "-x", 0.5, s=0.1)
    nd.rune(m, on, "rune_plinthe", plinthe, "+x", 0.5, s=0.07)
    os_ = m.bone("only_sang_coulures")
    for i, (bx, fr, L, dr) in enumerate(((b1, 0.12, 0.3, 0.05), (b1, 0.62, 0.22, 0.0), (b2, 0.45, 0.32, 0.06),
                                         (b3, 0.3, 0.24, 0.0), (bloc1, 0.3, 0.2, 0.04))):
        nd.streak(m, os_, "sang_%d" % i, bx, "+z", fr, L, mat="blood", drop=dr)
    nd.puddle(m, os_, "flaque_sang", (0.32, 0.5), 0.16, 0.1, "blood")
    oi = m.bone("only_impie_poison")
    for i, (bx, fr, L, dr) in enumerate(((b1, 0.25, 0.26, 0.06), (b2, 0.62, 0.28, 0.05), (b3, 0.75, 0.22, 0.0),
                                         (bloc0, 0.7, 0.24, 0.04))):
        nd.streak(m, oi, "poison_%d" % i, bx, "+z", fr, L, mat="poison", drop=dr)
    nd.puddle(m, oi, "flaque_poison", (-0.3, 0.48), 0.15, 0.1, "poison")
    og = m.bone("only_spectral_givre")
    for nm, bx in (("b1", b1), ("b2", b2), ("chapeau", chapeau), ("plinthe", plinthe)):
        nd.crust(m, og, "givre_" + nm, bx, "frost", th=P * 0.75, cover=0.6, rng=rng)
    for i, x in enumerate((-1.0, -0.55, -0.1)):
        nd.icicle(m, og, "stalactite_b1_%d" % i, (x, 34 / 16, 4.5 / 16), 0.12 + 0.05 * (i % 2))
    for i, x in enumerate((0.75, 1.25)):
        nd.icicle(m, og, "stalactite_b2_%d" % i, (x, 25 / 16, 4.5 / 16), 0.1 + 0.05 * (i % 2))
    m.fx("fx_soul_0", (0.3, 2.2, 0.5))
    m.collide((-0.2, 0.0, -0.2, 0.2, 3.13, 0.2))
    m.collide((-0.45, 0.0, -0.32, 0.45, 0.8, 0.32))
    return m


def main():
    return nd.finish(build(), light={"necrotique": 2, "sang": 1, "impie": 1, "spectral": 1}, required=REQUIRED,
                     yaw=-14, pitch=12)


if __name__ == "__main__":
    main()
