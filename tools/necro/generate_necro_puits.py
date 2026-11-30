"""necro_puits (1.36.0, groupe C) : puits de pierre contamine a potence et chaine (case 19 de necro.png).

Margelle octogonale de briques sur une plinthe, nappe lumineuse a l'interieur, deux piliers de pierres taillees,
traverse de bois boulonnee, chaine lumineuse et seau suspendu (statiques), mousse / lierre.
~2.3 x 2.55 x 1.9 blocs. Os : pulse_0 (liquide), fx_rise_0, fx_rise_1 ; only_necrotique_runes (runes des
piliers), only_sang_coulures (sang sur la margelle), only_impie_lierre (lierre sur le pilier droit et la traverse),
only_spectral_givre (givre sur la traverse et la margelle, stalactites). Lumiere cuite : le liquide eclaire la
margelle, l'interieur et le pied des piliers ; la chaine eclaire un peu les piliers.
    python3 tools/necro/generate_necro_puits.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_puits"
REQUIRED = ("pulse_0", "fx_rise_0", "fx_rise_1", "only_necrotique_runes", "only_sang_coulures", "only_impie_lierre",
            "only_spectral_givre")
SOURCES = ({"box": ((-0.62, 0.5, -0.62), (0.62, 0.78, 0.62)), "r": 1.05, "k": 1.15},
           {"box": ((-0.05, 1.4, -0.05), (0.05, 2.3, 0.05)), "r": 0.75, "k": 0.4})


def build():
    m = nc.Model(NAME)
    r = m.root
    liq = m.bone("pulse_0")
    rng = random.Random(19)
    # plinthe en croix + coins
    m.box(r, "plinthe_x", -0.96, 0.0, -0.56, 0.96, 0.12, 0.56, "dark")
    m.box(r, "plinthe_z", -0.56, 0.0, -0.96, 0.56, 0.1, 0.96, "dark")
    # margelle : quatre murs et quatre pans coupes
    m.box(r, "mur_av", -0.5, 0.0, 0.62, 0.5, 0.86, 0.9, "bricks")
    m.box(r, "mur_ar", -0.5, 0.0, -0.9, 0.5, 0.86, -0.62, "bricks")
    m.box(r, "mur_g", -0.9, 0.0, -0.5, -0.62, 0.86, 0.5, "bricks")
    m.box(r, "mur_d", 0.62, 0.0, -0.5, 0.9, 0.86, 0.5, "bricks")
    for sx in (-1, 1):
        for sz in (-1, 1):
            nm = "pan_%s%s" % ("g" if sx < 0 else "d", "av" if sz > 0 else "ar")
            m.box(r, nm, sx * 0.4, 0.0, sz * 0.4, sx * 0.78, 0.83, sz * 0.78, "bricks")
            m.box(r, "rebord_" + nm, sx * 0.38, 0.83, sz * 0.38, sx * 0.8, 0.96, sz * 0.8, "block_sombre")
    m.box(r, "rebord_av", -0.52, 0.86, 0.6, 0.52, 0.99, 0.93, "block_sombre_moss")
    m.box(r, "rebord_ar", -0.52, 0.86, -0.93, 0.52, 0.99, -0.6, "block_sombre")
    m.box(r, "rebord_g", -0.93, 0.86, -0.52, -0.6, 0.99, 0.52, "block_sombre_moss")
    m.box(r, "rebord_d", 0.6, 0.86, -0.52, 0.93, 0.99, 0.52, "block_sombre")
    # interieur : fond sombre et liquide lumineux
    m.box(r, "fond", -0.62, 0.0, -0.62, 0.62, 0.5, 0.62, "dark")
    m.box(liq, "glow_liquide", -0.62, 0.5, -0.62, 0.62, 0.78, 0.62, "glow_liquid")
    # piliers de pierres taillees
    for sx, nm in ((-1, "g"), (1, "d")):
        y = 0.0
        for i, hgt in enumerate((0.5, 0.46, 0.48, 0.46, 0.46)):
            j = (P if (i + (sx > 0)) % 2 else 0)
            x0, x1 = sorted((sx * (0.66 - j * 0.5), sx * (0.98 + j)))
            m.box(r, "pilier_%s_%d" % (nm, i), x0, y, -0.16 - j, x1, y + hgt, 0.16 + j * 0.5,
                  "block_sombre_moss" if (i == 4 and sx > 0) else "block_sombre")
            y += hgt
    # traverse et boulons
    m.box(r, "traverse", -1.16, 2.3, -0.13, 1.16, 2.55, 0.13, "wood")
    for sx in (-1, 1):
        m.box(r, "boulon_%d" % (sx > 0), sx * 0.82 - 0.04, 2.38, 0.12, sx * 0.82 + 0.04, 2.46, 0.15, "iron")
        m.box(r, "cale_%d" % (sx > 0), sx * 1.16 - 0.06 * sx, 2.26, -0.15, sx * 1.16 + 0.04 * sx, 2.58, 0.15, "wood")
    # chaine lumineuse (statique) et seau
    y = 2.3
    k = 0
    while y > 1.38:
        if k % 2:
            m.box(r, "glow_chaine_%d" % k, -P / 2, y - 0.16, -1.5 * P, P / 2, y, 1.5 * P, "glow_dark")
        else:
            m.box(r, "glow_chaine_%d" % k, -1.5 * P, y - 0.16, -P / 2, 1.5 * P, y, P / 2, "glow_dark")
        y -= 0.11
        k += 1
    m.box(r, "anse", -0.18, 1.25, -P / 2, 0.18, 1.32, P / 2, "iron")
    m.box(r, "seau", -0.15, 1.0, -0.15, 0.15, 1.27, 0.15, "wood")
    m.box(r, "cercle_bas", -0.165, 1.04, -0.165, 0.165, 1.09, 0.165, "iron")
    m.box(r, "cercle_haut", -0.165, 1.19, -0.165, 0.165, 1.24, 0.165, "iron")
    # mousse et lierre (os detail)
    m.box(m.detail, "mousse_traverse", 0.58, 2.55, -0.1, 1.08, 2.6, 0.1, "moss")
    nc.vine(m, "lierre_pilier_d", (0.92, 2.55, 0.18), 1.2, "z", 1)
    nc.vine(m, "lierre_pilier_d2", (0.74, 2.3, 0.18), 0.6, "z", 1)
    nc.vine(m, "lierre_mur", (-0.3, 0.99, 0.94), 0.5, "z", 1)
    nc.vine(m, "lierre_mur2", (0.38, 0.99, 0.94), 0.36, "z", 1)
    # details propres a chaque variante
    bx = {b.name: b for b in m.boxes}
    on = m.bone("only_necrotique_runes")
    for nm in ("g", "d"):
        for i in (1, 3):
            nc.rune(m, on, "rune_%s_%d" % (nm, i), bx["pilier_%s_%d" % (nm, i)], "+z", 0.5, s=0.11)
    nc.rune(m, on, "rune_mur", bx["mur_av"], "+z", 0.5, y=0.45, s=0.13)
    os_ = m.bone("only_sang_coulures")
    for i, (nm, key, fr, L) in enumerate((("rebord_av", "+z", 0.2, 0.5), ("rebord_av", "+z", 0.62, 0.72), ("rebord_g", "-x", 0.4, 0.6),
                                          ("rebord_d", "+x", 0.6, 0.44), ("traverse", "+z", 0.3, 0.16), ("pilier_g_4", "+z", 0.5, 0.3))):
        nc.streak(m, os_, "sang_%d" % i, bx[nm], key, fr, L, w=2 * P, drop=0.06 if i % 2 else 0)
    m.box(os_, "flaque", 0.1, 0.0, 0.94, 0.46, 0.04, 1.06, "blood")
    oi = m.bone("only_impie_lierre")
    nc.vine(m, "lierre_pilier_d3", (0.86, 2.3, 0.18), 1.5, "z", 1, bone=oi)
    nc.vine(m, "lierre_pilier_d4", (0.98 + 0.5 * P, 2.0, 0.0), 1.2, "x", 1, bone=oi)
    nc.vine(m, "lierre_traverse", (0.3, 2.3, 0.14), 0.36, "z", 1, bone=oi)
    nc.vine(m, "lierre_pilier_g", (-0.76, 1.6, 0.18), 0.8, "z", 1, bone=oi)
    for nm in ("traverse", "rebord_d", "rebord_av", "pilier_d_4"):
        nc.crust(m, oi, "mousse_" + nm, bx[nm], "moss", th=P, cover=0.6, rng=rng)
    og = m.bone("only_spectral_givre")
    for nm in ("traverse", "rebord_av", "rebord_ar", "rebord_g", "rebord_d", "pilier_g_4", "pilier_d_4"):
        nc.crust(m, og, "givre_" + nm, bx[nm], "frost", th=P, cover=0.92, rng=rng)
    for i, x in enumerate((-0.5, -0.24, 0.34, 0.6)):
        nc.icicle(m, og, "stalactite_%d" % i, (x, 2.3, 0.1), 0.14 + 0.08 * (i % 2))
    m.fx("fx_rise_0", (0.3, 0.82, 0.24))
    m.fx("fx_rise_1", (-0.3, 0.82, -0.2))
    m.collide((-0.93, 0.0, -0.93, 0.93, 0.99, 0.93))
    m.collide((-1.0, 0.99, -0.18, -0.64, 2.3, 0.18))
    m.collide((0.64, 0.99, -0.18, 1.0, 2.3, 0.18))
    m.collide((-1.16, 2.3, -0.13, 1.16, 2.55, 0.13))
    return m


def main():
    return nc.finish(build(), light=10, required=REQUIRED, sources=SOURCES, yaw=-18, pitch=20)


if __name__ == "__main__":
    main()
