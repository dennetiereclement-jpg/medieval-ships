"""necro_groupement_bougies (1.37.0, groupe D) : groupement de bougies (case 11 de necro2.png).

Amas de pierres taillees violacees en gradins (pile centrale de trois assises au fond, gradins a gauche et a droite,
rangee basse devant), mousse sur les pierres de gauche ; cinq bougies : deux grandes bougies de cire de la couleur de
la variante en haut de la pile, une bougie blanche a gauche, une grande bougie blanche a droite, une bougie de couleur
devant a droite ; coulures et flaques de cire, cire de couleur qui coule sur les pierres ; flammes de la couleur de la
variante (os flicker_0..4, points fx_flame_0..4), fumee discrete (fx_smoke_0), reflet de la flamme cuit sur les
pierres. ~3.6 x 1.9 x 1.9 blocs. Lumiere 10.
Os : flicker_0..4, fx_flame_0..4, fx_smoke_0 ; only_necrotique_runes, only_sang_coulures, only_impie_poison,
only_spectral_givre.
    python3 tools/necro/generate_necro_groupement_bougies.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_groupement_bougies"
REQUIRED = tuple("flicker_%d" % i for i in range(5)) + tuple("fx_flame_%d" % i for i in range(5)) + (
    "fx_smoke_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_poison", "only_spectral_givre")

# pierres : nom -> (x0, x1, z0, z1, y0, y1, materiau)
STONES = {
    "c0": (-0.62, -0.18, -0.95, -0.5, 0.0, 0.42, "block"), "c1": (-0.18, 0.28, -0.95, -0.5, 0.0, 0.4, "block_d"),
    "c2": (-0.62, -0.18, -0.5, -0.06, 0.0, 0.4, "block"), "c3": (-0.18, 0.3, -0.5, -0.06, 0.0, 0.44, "block"),
    "c4": (-0.6, -0.16, -0.92, -0.48, 0.42, 0.8, "block"), "c5": (-0.16, 0.26, -0.92, -0.48, 0.4, 0.78, "block_d"),
    "c6": (-0.58, -0.14, -0.48, -0.08, 0.4, 0.82, "block"), "c7": (-0.14, 0.28, -0.48, -0.1, 0.44, 0.8, "block"),
    "c8": (-0.5, 0.31, -0.84, -0.2, 0.8, 1.12, "block"),
    "c9": (-0.42, 0.16, -0.78, -0.3, 1.12, 1.36, "block_d"),
    "l5": (-1.06, -0.6, -0.62, -0.16, 0.0, 0.62, "block"), "l6": (-1.5, -1.1, -0.85, -0.45, 0.0, 0.44, "block_d"),
    "r5": (0.3, 0.76, -0.95, -0.5, 0.0, 0.66, "block"), "r6": (0.76, 1.16, -0.98, -0.6, 0.0, 0.52, "block_moss"),
    "r7": (1.2, 1.56, -0.8, -0.4, 0.0, 0.4, "block"),
    "l0": (-1.5, -1.08, -0.45, 0.0, 0.0, 0.36, "block"), "l1": (-1.08, -0.62, -0.4, 0.05, 0.0, 0.4, "block_moss"),
    "l2": (-1.28, -0.82, -0.3, 0.18, 0.36, 0.56, "block"), "l3": (-1.72, -1.32, 0.0, 0.42, 0.0, 0.24, "block_moss"),
    "l4": (-1.32, -0.86, 0.05, 0.5, 0.0, 0.3, "block_moss"),
    "r0": (0.3, 0.74, -0.75, -0.3, 0.0, 0.42, "block"), "r1": (0.74, 1.2, -0.6, -0.12, 0.0, 0.46, "block"),
    "r3": (1.2, 1.6, -0.4, 0.05, 0.0, 0.32, "block"), "r4": (0.3, 0.84, -0.3, 0.2, 0.0, 0.26, "block"),
    "f0": (-1.2, -0.78, 0.5, 0.92, 0.0, 0.26, "block_moss"), "f1": (-0.78, -0.34, 0.45, 0.88, 0.0, 0.36, "block"),
    "f2": (-0.34, 0.1, 0.48, 0.9, 0.0, 0.24, "block_d"), "f3": (0.1, 0.54, 0.45, 0.85, 0.0, 0.34, "block"),
    "f4": (0.54, 0.98, 0.42, 0.82, 0.0, 0.22, "block"), "f5": (0.98, 1.4, 0.35, 0.75, 0.0, 0.3, "block"),
    "f6": (1.4, 1.72, 0.1, 0.5, 0.0, 0.18, "block"),
    "m0": (-0.62, -0.14, -0.06, 0.45, 0.0, 0.42, "block"), "m1": (-0.14, 0.3, -0.06, 0.48, 0.0, 0.38, "block"),
    "s0": (-1.85, -1.6, 0.5, 0.75, 0.0, 0.14, "block_d"), "s1": (1.62, 1.85, -0.3, -0.05, 0.0, 0.15, "block_d"),
}
# bougies : (nom, base, largeur, hauteur, cire, flamme)
CANDLES = (("bougie_a", (-0.16, 1.36, -0.52), 0.32, 0.58, "wax_v", 1.0),
           ("bougie_b", (0.2, 1.12, -0.36), 0.24, 0.42, "wax_v", 0.85),
           ("bougie_c", (-1.05, 0.56, -0.06), 0.3, 0.48, "wax", 0.9),
           ("bougie_d", (0.97, 0.46, -0.36), 0.3, 0.66, "wax", 0.95),
           ("bougie_e", (0.69, 0.26, -0.02), 0.28, 0.46, "wax_v", 0.9))


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(11)
    st = {}
    for nm, (x0, x1, z0, z1, y0, y1, mat) in STONES.items():
        st[nm] = m.box(r, "pierre_" + nm, x0, y0, z0, x1, y1, z1, mat)
    sources = []
    for n, (nm, base, w, h, mat, fl) in enumerate(CANDLES):
        _body, fc = nd.candle(m, nm, n, base, w, h, mat, drips=3 + (n % 2), flame=fl, seed=40 + n)
        sources.append({"p": fc, "r": 1.25, "k": 0.95})
    # cire de couleur qui coule sur les pierres (sous les bougies de couleur)
    for i, (sn, key, fr, L) in enumerate((("c8", "+z", 0.3, 0.3), ("c8", "+z", 0.55, 0.22), ("c8", "+z", 0.8, 0.14),
                                          ("c7", "+z", 0.3, 0.3), ("c7", "+z", 0.75, 0.2), ("c6", "+z", 0.8, 0.24),
                                          ("c3", "+z", 0.55, 0.2), ("r4", "+z", 0.62, 0.2), ("r4", "-x", 0.55, 0.16),
                                          ("c8", "+x", 0.6, 0.22), ("c7", "+x", 0.4, 0.18))):
        nd.streak(m, r, "cire_%d" % i, st[sn], key, fr, L, w=2 * P, mat="wax_v", drop=0.04 * (i % 2))
    m.box(r, "cire_flaque_r1", 0.74, 0.46, -0.6, 1.08, 0.46 + 0.75 * P, -0.2, "wax_v")
    # mousse a gauche (rideaux plans et coussins)
    nd.moss_drip(m, "mousse_l3", "+z", -1.7, 0.24, 0.42 + 0.75 * P, 0.22, 0.36, "moss_drip_c")
    nd.moss_drip(m, "mousse_l4", "+z", -1.28, 0.3, 0.5 + 0.75 * P, 0.28, 0.4, "moss_drip_b")
    nd.moss_drip(m, "mousse_f0", "+z", -1.18, 0.26, 0.92 + 0.75 * P, 0.22, 0.34, "moss_drip_c")
    nd.moss_drip(m, "mousse_l1", "+x", -0.3, 0.4, -0.62 + 0.75 * P, 0.3, 0.3, "moss_drip_b")
    for nm in ("l0", "c6", "f1", "m0"):
        nd.moss_cap(m, "mousse_" + nm, st[nm], cover=0.55, th=1.25 * P, rng=rng)
    for i, (x, z, s) in enumerate(((-1.9, 0.2, 0.3), (-1.55, 0.75, 0.26), (1.85, 0.35, 0.28), (-0.9, -0.75, 0.26),
                                   (1.4, -0.65, 0.26))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_b", "grass_c", "grass_a")[i % 3])
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_c7", st["c7"], "+z", 0.5, s=0.11)
    nd.rune(m, on, "rune_f2", st["f2"], "+z", 0.5, s=0.09)
    nd.rune(m, on, "rune_l0", st["l0"], "-x", 0.5, s=0.09)
    nd.rune(m, on, "rune_r3", st["r3"], "+x", 0.5, s=0.08)
    os_ = m.bone("only_sang_coulures")
    for i, (sn, fr, L) in enumerate((("f1", 0.4, 0.2), ("f3", 0.6, 0.18), ("m1", 0.3, 0.2))):
        nd.streak(m, os_, "sang_%d" % i, st[sn], "+z", fr, L, mat="blood", drop=0.04 * (i == 1))
    nd.puddle(m, os_, "flaque_sang", (0.2, 1.08), 0.2, 0.08, "blood")
    oi = m.bone("only_impie_poison")
    for i, (sn, fr, L) in enumerate((("f2", 0.5, 0.16), ("f4", 0.35, 0.16), ("l4", 0.7, 0.2))):
        nd.streak(m, oi, "poison_%d" % i, st[sn], "+z", fr, L, mat="poison", drop=0.04 * (i == 0))
    nd.puddle(m, oi, "flaque_poison", (-0.5, 1.1), 0.2, 0.08, "poison")
    og = m.bone("only_spectral_givre")
    for nm in ("f2", "l0", "r3", "f5"):
        nd.crust(m, og, "givre_" + nm, st[nm], "frost", th=P * 0.75, cover=0.75, rng=rng)
    for i, x in enumerate((-0.4, -0.05)):
        nd.icicle(m, og, "stalactite_%d" % i, (x, 0.8, -0.2 + 0.08), 0.12)
    m.fx("fx_smoke_0", (-0.16, 2.2, -0.52))
    # colliders : le socle de pierres seulement
    m.collide((-0.62, 0.0, -0.95, 0.3, 1.36, -0.06))
    m.collide((-1.72, 0.0, -0.85, -0.6, 0.56, 0.5))
    m.collide((0.3, 0.0, -0.98, 1.6, 0.6, 0.2))
    m.collide((-1.2, 0.0, -0.06, 1.72, 0.26, 0.92))
    return m, sources


def main():
    m, sources = build()
    return nd.finish(m, light=10, required=REQUIRED, sources=sources, yaw=-20, pitch=24)


if __name__ == "__main__":
    main()
