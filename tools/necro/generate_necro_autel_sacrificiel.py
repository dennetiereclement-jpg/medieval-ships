"""necro_autel_sacrificiel (1.37.0, groupe F) : autel sacrificiel (case 4 de necro2.png).

Table de pierre sombre violacee : plateau de blocs tailles d'epaisseurs inegales, bloc releve a l'arriere, niche
d'ombre sous le rebord avant, plinthe ; une flaque sur le plateau deborde en longues coulees sur l'avant et le cote
droit jusqu'a une flaque au sol (sang rouge, energie violette, poison vert ou givre-ames turquoise selon la
variante). Pilier a chapiteau a gauche, pile de blocs et grande bougie a l'arriere gauche, haut pilier et bougie a
l'arriere droit, deux petites bougies au sol devant ; coulures de cire, dalles brisees, blocs mauves, herbe.
~4.1 x 2.5 x 2.0 blocs. Os : flicker_0..3 (flammes), fx_flame_0..3, fx_rise_0, fx_smoke_0 (au-dessus de la flaque).
    python3 tools/necro/generate_necro_autel_sacrificiel.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_autel_sacrificiel"
REQUIRED = ("flicker_0", "flicker_1", "flicker_2", "flicker_3", "fx_flame_0", "fx_flame_3", "fx_rise_0", "fx_smoke_0")


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(4)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    # ---- plinthe, supports, niche d'ombre, plateau de blocs tailles, bloc releve
    bx("plinthe", -1.46, 0.0, -0.7, 1.42, 0.12, 0.7, "block_dark")
    bx("support_g_bas", -1.34, 0.12, -0.56, -0.84, 0.46, 0.58, "block")
    bx("support_g_haut", -1.3, 0.46, -0.52, -0.86, 0.8, 0.54, "block_violet")
    bx("support_d_bas", 0.84, 0.12, -0.56, 1.32, 0.42, 0.58, "block_violet")
    bx("support_d_haut", 0.86, 0.42, -0.52, 1.28, 0.8, 0.54, "block")
    bx("niche", -0.86, 0.12, -0.5, 0.86, 0.8, 0.3, "bricks")
    tops = (("plateau_g", -1.42, -0.52, 1.06, "block"), ("plateau_m", -0.52, 0.28, 1.0, "block_violet"),
            ("plateau_d", 0.28, 1.38, 1.08, "block_b"))
    for nm, x0, x1, y1, mat in tops:
        bx(nm, x0, 0.78, -0.64, x1, y1, 0.64, mat)
    bx("releve", -0.36, 1.06, -0.62, 0.78, 1.3, -0.12, "block_light")
    bx("releve_b", 0.78, 1.08, -0.6, 1.08, 1.22, -0.26, "block")
    bx("eclat_plateau", -1.2, 1.06, 0.1, -0.92, 1.14, 0.4, "block_b")
    # ---- flaque sur le plateau, coulees par-dessus le rebord avant et sur le cote droit, flaque au sol
    fl = m.bone("coulees")
    m.box(fl, "flaque_m", -0.5, 1.0, -0.12, 0.26, 1.0 + P, 0.6, "flow")
    m.box(fl, "flaque_g", -0.82, 1.06, 0.02, -0.52, 1.06 + P, 0.5, "flow")
    m.box(fl, "flaque_d", 0.28, 1.08, -0.06, 0.74, 1.08 + P, 0.46, "flow")
    m.box(fl, "flaque_releve", -0.1, 1.3, -0.5, 0.36, 1.3 + P, -0.2, "flow")
    for i, (nm, fr, L, drop) in enumerate((("plateau_m", 0.12, 0.28, 0.0), ("plateau_m", 0.38, 0.22, 0.06),
                                           ("plateau_m", 0.62, 0.3, 0.0), ("plateau_m", 0.88, 0.18, 0.05),
                                           ("plateau_g", 0.82, 0.24, 0.04), ("plateau_d", 0.12, 0.3, 0.0),
                                           ("plateau_d", 0.4, 0.16, 0.05), ("plateau_d", 0.7, 0.26, 0.0))):
        nf.streak(m, fl, "coulee_av_%d" % i, B[nm], "+z", fr, L, w=2 * P if i % 3 else 3 * P, drop=drop)
    # filets qui pendent sous le rebord devant la niche
    for i, (x, L) in enumerate(((-0.42, 0.52), (-0.14, 0.7), (0.06, 0.36), (0.36, 0.6), (0.6, 0.42))):
        m.box(fl, "filet_%d" % i, x - P, 0.78 - L, 0.56, x + P, 0.8, 0.6, "flow")
        m.box(fl, "filet_%d_g" % i, x - P / 2, 0.78 - L - 0.08, 0.565, x + P / 2, 0.78 - L + P, 0.595, "flow")
    for i, (fr, L) in enumerate(((0.3, 0.5), (0.62, 0.34), (0.85, 0.7))):
        nf.streak(m, fl, "coulee_d_%d" % i, B["plateau_d"], "+x", fr, L, w=2 * P, drop=0.05 if i % 2 else 0)
    nf.streak(m, fl, "coulee_releve", B["releve"], "+z", 0.45, 0.2, w=2 * P)
    # ---- dalles brisees au sol devant, flaque au sol, blocs mauves effondres a l'avant gauche
    for i, (x0, z0, x1, z1, h) in enumerate(((-1.02, 0.7, -0.38, 1.08, 0.06), (-0.34, 0.72, 0.42, 1.2, 0.05),
                                             (0.48, 0.72, 1.16, 1.02, 0.07), (1.2, 0.7, 1.56, 0.98, 0.05),
                                             (-1.4, 0.72, -1.06, 0.98, 0.04))):
        bx("dalle_%d" % i, x0, 0.0, z0, x1, h, z1, "block" if i % 2 else "block_dark")
    m.box(fl, "flaque_sol", -0.46, 0.05, 0.74, 0.36, 0.05 + P, 1.12, "flow")
    m.box(fl, "flaque_sol_b", 0.36, 0.07, 0.76, 0.7, 0.07 + P, 0.98, "flow")
    m.box(fl, "flaque_sol_c", -0.7, 0.06, 0.72, -0.46, 0.06 + P, 0.96, "flow")
    bx("bloc_mauve_0", -2.12, 0.0, 0.44, -1.62, 0.36, 0.94, "block_violet")
    bx("bloc_mauve_1", -1.66, 0.0, 0.6, -1.32, 0.22, 1.0, "block_violet")
    bx("bloc_mauve_2", -2.06, 0.36, 0.5, -1.74, 0.56, 0.82, "block_light")
    bx("bloc_d_sol", 1.6, 0.0, 0.2, 2.0, 0.24, 0.62, "block_b")
    # ---- pilier gauche a chapiteau, pile de blocs et grande bougie a l'arriere gauche
    bx("pilier_g_0", -2.0, 0.0, -0.16, -1.5, 0.46, 0.4, "block")
    bx("pilier_g_1", -1.97, 0.46, -0.13, -1.53, 0.9, 0.37, "block_violet")
    bx("pilier_g_2", -1.99, 0.9, -0.15, -1.51, 1.3, 0.39, "block")
    bx("chapiteau_g", -2.06, 1.3, -0.22, -1.44, 1.46, 0.46, "block_light")
    bx("pile_ar_g_0", -1.86, 0.0, -0.68, -1.38, 0.62, -0.18, "block_b")
    bx("pile_ar_g_1", -1.82, 0.62, -0.64, -1.42, 1.12, -0.22, "block_violet")
    bx("pile_ar_g_2", -1.8, 1.12, -0.62, -1.44, 1.36, -0.24, "block")
    # ---- haut pilier droit a chapiteau
    bx("pilier_d_0", 1.44, 0.0, -0.68, 1.96, 0.52, -0.14, "block_violet")
    bx("pilier_d_1", 1.47, 0.52, -0.65, 1.93, 1.04, -0.17, "block")
    bx("pilier_d_2", 1.45, 1.04, -0.67, 1.95, 1.56, -0.15, "block_b")
    bx("chapiteau_d", 1.38, 1.56, -0.74, 2.02, 1.72, -0.08, "block_light")
    # ---- bougies (cire et flamme de la variante) et coulures de cire sur les piliers
    nf.candle(m, "bougie_ar_g", -1.62, 1.36, -0.43, w=0.28, h=0.42, n=0, flame=0.4)
    nf.candle(m, "bougie_d", 1.7, 1.72, -0.41, w=0.3, h=0.4, n=1, flame=0.42)
    bx("socle_bougie_av_g", -1.46, 0.0, 0.8, -1.12, 0.08, 1.12, "block")
    nf.candle(m, "bougie_av_g", -1.29, 0.08, 0.96, w=0.18, h=0.24, n=2, flame=0.28)
    bx("socle_bougie_av_d", 1.34, 0.05, 0.62, 1.68, 0.12, 0.94, "block_light")
    nf.candle(m, "bougie_av_d", 1.51, 0.12, 0.78, w=0.2, h=0.3, n=3, flame=0.3)
    wx = m.bone("cire")
    for i, (nm, fr, L) in enumerate((("chapiteau_g", 0.25, 0.5), ("chapiteau_g", 0.7, 0.3), ("pilier_g_2", 0.5, 0.26),
                                     ("chapiteau_d", 0.3, 0.42), ("chapiteau_d", 0.75, 0.62))):
        nf.streak(m, wx, "cire_%d" % i, B[nm], "+z", fr, L, w=2 * P, mat="wax", drop=0.04 if i % 2 else 0)
    nf.crust(m, wx, "cire_chapiteau_g", B["chapiteau_g"], "wax", th=P, cover=0.5, rng=rng)
    # ---- mousse et herbe
    nf.crust(m, m.detail, "mousse_plinthe_g", B["support_g_bas"], "moss", th=P, cover=0.3, rng=rng)
    nf.crust(m, m.detail, "mousse_bloc_mauve", B["bloc_mauve_1"], "moss", th=P, cover=0.6, rng=rng)
    nf.moss_hang(m, "mousse_pilier_g", -1.75, 0.46, 0.4, 0.3, 0.3, axis="z", sgn=1)
    for i, (x, z, h) in enumerate(((-2.2, 1.0, 0.3), (-0.95, 1.18, 0.22), (1.05, 1.12, 0.24), (2.05, 0.9, 0.28),
                                   (2.1, -0.3, 0.3), (-2.2, -0.4, 0.26), (0.55, 1.15, 0.18))):
        nf.tuft(m, "herbe_%d" % i, x, z, h=h, w=0.3, mat="cut_grass" if i % 3 else "cut_grass_b")
    m.fx("fx_rise_0", (-0.12, 1.2, 0.2))
    m.fx("fx_smoke_0", (0.3, 1.25, -0.1))
    m.collide((-1.46, 0.0, -0.7, 1.42, 1.08, 0.7))
    m.collide((-2.06, 0.0, -0.22, -1.44, 1.46, 0.46))
    m.collide((-1.86, 0.0, -0.68, -1.38, 1.36, -0.18))
    m.collide((1.38, 0.0, -0.74, 2.02, 1.72, -0.08))
    m.collide((-2.12, 0.0, 0.44, -1.62, 0.56, 0.94))
    return m


SOURCES = ({"p": (-1.62, 1.95, -0.43), "r": 1.2, "k": 0.9}, {"p": (1.7, 2.3, -0.41), "r": 1.3, "k": 0.9},
           {"p": (-1.29, 0.45, 0.96), "r": 0.8, "k": 0.7}, {"p": (1.51, 0.55, 0.78), "r": 0.8, "k": 0.7})


def main():
    return nf.finish(build(), light=8, required=REQUIRED, sources=SOURCES, yaw=-16, pitch=21, flame_tint=True)


if __name__ == "__main__":
    main()
