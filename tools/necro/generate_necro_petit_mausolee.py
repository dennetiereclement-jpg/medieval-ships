"""necro_petit_mausolee (1.37.0, groupe F) : petit mausolee (case 8 de necro2.png).

Petite construction funeraire de briques violacees sur une plinthe : facade a chaines d'angle en pierres taillees,
pilastres de part et d'autre d'une porte cintree fermee par une grille de fer forge (interieur noir, ferme), arc de
claveaux ; toit en batiere a gradins de grandes dalles (pignon a l'avant, couvre-joints en pierres taillees), croix
de pierre au faite ; marches devant la porte ; deux grosses bougies (cire et flamme de la variante) devant les
angles ; mousse sur le toit, lianes et rideaux de mousse a gauche, touffes d'herbe.
~4.2 x 3.9 x 3.0 blocs. Os : flicker_0, flicker_1, fx_flame_0, fx_flame_1, fx_mist_0, fx_mist_1 (brume par la grille).
    python3 tools/necro/generate_necro_petit_mausolee.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_petit_mausolee"
REQUIRED = ("flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1", "fx_mist_0", "fx_mist_1")
EAVE = 2.6          # hauteur des murs (avant-toit)
RISE = 0.22         # hauteur d'un gradin du toit
ZF = 0.75           # nu de la facade
ZB = -1.5           # arriere


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(8)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    # ---- plinthe et marches
    bx("plinthe", -1.66, 0.0, ZB - 0.12, 1.66, 0.14, ZF + 0.28, "block_dark")
    bx("marche_0", -0.72, 0.0, ZF + 0.28, 0.72, 0.1, ZF + 0.6, "block")
    bx("marche_1", -0.56, 0.14, ZF + 0.02, 0.56, 0.2, ZF + 0.3, "block_light")
    for i, (x0, z0, x1, z1) in enumerate(((-1.18, 1.04, -0.78, 1.32), (0.8, 1.06, 1.24, 1.3), (-0.3, 1.36, 0.22, 1.52))):
        bx("dalle_%d" % i, x0, 0.0, z0, x1, 0.05 + 0.01 * i, z1, "block_b")
    # ---- corps de briques, interieur noir derriere la porte, piedroits de la facade
    y0 = 0.14
    bx("corps", -1.5, y0, ZB, 1.5, EAVE, 0.25, "bricks")
    bx("mur_g", -1.5, y0, 0.25, -0.56, EAVE, ZF, "bricks")
    bx("mur_d", 0.56, y0, 0.25, 1.5, EAVE, ZF, "bricks")
    bx("linteau", -0.56, 2.26, 0.25, 0.56, EAVE, ZF, "bricks")
    for s, nm in ((-1, "g"), (1, "d")):
        for k, (xa, xb, ya) in enumerate(((0.5, 0.56, 1.72), (0.38, 0.5, 1.94), (0.2, 0.38, 2.12))):
            x0, x1 = sorted((s * xa, s * xb))
            bx("cintre_%d_%s" % (k, nm), x0, ya, 0.25, x1, 2.26, ZF, "bricks")
    vd = {"all": "void", "+y": None, "-y": None}
    for k, (hw, ya, yb) in enumerate(((0.56, y0, 1.72), (0.5, 1.72, 1.94), (0.38, 1.94, 2.12), (0.2, 2.12, 2.26))):
        bx("interieur_%d" % k, -hw, ya, 0.25, hw, yb, 0.4, vd)
    # ---- chaines d'angle (pierres taillees alternees, base et chapiteau) et pilastres a base et chapiteau
    for s, nm in ((-1, "g"), (1, "d")):
        ys = (y0, 0.62, 1.06, 1.5, 1.96, EAVE - 0.16)
        for i in range(len(ys) - 1):
            wide = i % 2 == 0
            xa, xb = sorted((s * 1.28, s * (1.62 if wide else 1.56)))
            bx("chaine_%s_%d" % (nm, i), xa, ys[i], ZF - 0.12, xb, ys[i + 1], ZF + (0.18 if wide else 0.12),
               "block" if i % 2 else "block_light")
        xa, xb = sorted((s * 1.24, s * 1.68))
        bx("chaine_base_%s" % nm, xa, 0.0, ZF - 0.16, xb, 0.3, ZF + 0.24, "block_b")
        bx("chaine_chapiteau_%s" % nm, xa, EAVE - 0.16, ZF - 0.16, xb, EAVE, ZF + 0.24, "block_light")
        xa, xb = sorted((s * 0.54, s * 0.98))
        bx("pilastre_base_%s" % nm, xa, y0, ZF, xb, 0.36, ZF + 0.24, "block_b")
        ys = (0.36, 0.7, 1.04, 1.38, 1.6)
        for i in range(len(ys) - 1):
            xa, xb = sorted((s * 0.58, s * (0.9 if i % 2 == 0 else 0.86)))
            bx("pilastre_%s_%d" % (nm, i), xa, ys[i], ZF, xb, ys[i + 1], ZF + (0.18 if i % 2 == 0 else 0.15),
               "block_light" if i % 2 else "block")
        xa, xb = sorted((s * 0.52, s * 0.96))
        bx("pilastre_chapiteau_%s" % nm, xa, 1.6, ZF, xb, 1.72, ZF + 0.24, "block_light")
        xa, xb = sorted((s * 0.58, s * 0.92))
        bx("pilastre_imposte_%s" % nm, xa, 1.72, ZF, xb, 1.82, ZF + 0.12, "block")
    # ---- arc en eventail : 9 claveaux rayonnants (tournes autour de l'axe z), cle de voute plus haute
    import math as _m
    for k in range(9):
        th = (k + 0.5) * 20.0
        key = k == 4
        r0, r1 = 0.58, (0.96 if key else 0.86)
        rm = (r0 + r1) / 2
        cx, cy = rm * _m.cos(_m.radians(th)), 1.72 + rm * _m.sin(_m.radians(th))
        zb = ZF - (0.05 if k % 2 else 0.03)
        zf = ZF + (0.24 if key else (0.21 if k % 2 else 0.16))
        w = 0.3 if key else 0.27
        m.box(r, "claveau_%d" % k, cx - w / 2, cy - (r1 - r0) / 2, zb, cx + w / 2, cy + (r1 - r0) / 2, zf,
              "block_light" if k % 2 else "block", rot=nf._rz(th - 90.0))
    # ---- grille de fer forge
    gr = m.bone("grille")
    for i, x in enumerate((-0.44, -0.22, 0.0, 0.22, 0.44)):
        top = 2.27 if abs(x) < 0.2 else (2.13 if abs(x) < 0.38 else (1.95 if abs(x) < 0.5 else 1.73))
        m.box(gr, "barreau_%d" % i, x - P, y0, ZF - 0.25, x + P, top, ZF - 0.2, "iron")
    for i, y in enumerate((0.5, 0.98, 1.46)):
        m.box(gr, "traverse_%d" % i, -0.6, y - P, ZF - 0.27, 0.6, y + P, ZF - 0.22, "iron")
    m.box(gr, "traverse_haut", -0.52, 1.86, ZF - 0.27, 0.52, 1.86 + 2 * P, ZF - 0.22, "iron")
    for i, x in enumerate((-0.33, -0.11, 0.11, 0.33)):
        m.box(gr, "pointe_%d" % i, x - P / 2, 0.98 + P, ZF - 0.245, x + P / 2, 1.12, ZF - 0.225, "iron")
    # ---- toit en batiere a gradins (grandes dalles), couvre-joints du pignon, faitage, croix
    steps = 5
    for k in range(steps):
        hw = 1.78 - 0.35 * k
        ya, yb = EAVE + RISE * k, EAVE + RISE * (k + 1)
        bx("toit_%d" % k, -hw, ya, ZB - 0.16, hw, yb, ZF + 0.22, "slabs")
        for s, nm in ((-1, "g"), (1, "d")):
            xa, xb = sorted((s * (hw + 0.04), s * (hw - 0.42)))
            bx("couvre_%s_%d" % (nm, k), xa, ya - 0.04, ZF + 0.22, xb, yb + 0.1, ZF + 0.38 + 0.03 * (k % 2),
               "block_light" if (k + (s > 0)) % 2 else "block")
            bx("couvre_ar_%s_%d" % (nm, k), xa, ya - 0.04, ZB - 0.3, xb, yb + 0.1, ZB - 0.16, "block")
    top = EAVE + RISE * steps
    bx("faitage", -0.24, top, ZB - 0.1, 0.24, top + 0.12, ZF + 0.16, "block")
    bx("croix_base", -0.16, top + 0.04, ZF - 0.02, 0.16, top + 0.24, ZF + 0.3, "block_light")
    bx("croix_pied", -0.09, top + 0.24, ZF + 0.05, 0.09, top + 0.8, ZF + 0.23, "block_light")
    bx("croix_bras", -0.28, top + 0.5, ZF + 0.06, 0.28, top + 0.65, ZF + 0.22, "block_light")
    # ---- bougies devant les angles
    bx("socle_bougie_g", -2.12, 0.0, 0.92, -1.68, 0.1, 1.36, "block")
    nf.candle(m, "bougie_g", -1.9, 0.1, 1.14, w=0.36, h=0.56, n=0, flame=0.42)
    bx("socle_bougie_d", 1.66, 0.0, 0.82, 2.1, 0.08, 1.26, "block_b")
    nf.candle(m, "bougie_d", 1.88, 0.08, 1.04, w=0.36, h=0.5, n=1, flame=0.4)
    # ---- mousse sur le toit, lianes et rideaux a gauche, herbe
    for k, cov in ((0, 0.5), (1, 0.4), (3, 0.35)):
        nf.crust(m, m.detail, "mousse_toit_%d" % k, B["toit_%d" % k], "moss", th=P, cover=cov, rng=rng)
    nf.crust(m, m.detail, "mousse_couvre", B["couvre_g_1"], "moss", th=P, cover=0.8, rng=rng)
    nf.ivy(m, "lierre_angle_g", -1.46, EAVE + 0.06, ZF + 0.24, 0.36, 1.7, axis="z", sgn=1, off=0.04)
    nf.ivy(m, "lierre_g", -1.5, EAVE + 0.04, -0.2, 0.5, 1.4, axis="x", sgn=-1, off=0.04)
    nf.ivy(m, "lierre_pilastre", 0.74, 1.6, ZF + 0.24, 0.24, 0.7, axis="z", sgn=1, off=0.03, mat="cut_moss_hang")
    nf.moss_hang(m, "mousse_pend_g", -1.5, EAVE + 0.02, -0.7, 0.9, 0.7, axis="x", sgn=-1)
    nf.moss_hang(m, "mousse_pend_av", -1.0, EAVE + 0.02, ZF, 0.42, 0.55, axis="z", sgn=1)
    nf.moss_hang(m, "mousse_pend_d", 1.1, EAVE + 0.02, ZF, 0.3, 0.4, axis="z", sgn=1)
    for i, (x, z, h) in enumerate(((-2.2, 0.7, 0.3), (2.2, 0.6, 0.3), (-1.5, 1.45, 0.24), (1.4, 1.42, 0.22),
                                   (0.75, 1.0, 0.2), (-0.8, 1.0, 0.2), (2.0, -1.0, 0.28), (-1.9, -1.3, 0.26))):
        nf.tuft(m, "herbe_%d" % i, x, z, h=h, w=0.32, mat="cut_grass" if i % 3 else "cut_grass_b")
    m.fx("fx_mist_0", (-0.25, 0.3, ZF - 0.1))
    m.fx("fx_mist_1", (0.25, 0.3, ZF - 0.1))
    m.collide((-1.66, 0.0, ZB - 0.12, 1.66, 0.14, ZF + 0.28))
    m.collide((-1.62, 0.14, ZB, 1.62, EAVE, ZF + 0.18))
    m.collide((-1.82, EAVE, ZB - 0.3, 1.82, EAVE + 2 * RISE, ZF + 0.38))
    m.collide((-1.12, EAVE + 2 * RISE, ZB - 0.3, 1.12, EAVE + 4 * RISE, ZF + 0.38))
    m.collide((-0.72, 0.0, ZF + 0.28, 0.72, 0.1, ZF + 0.6))
    return m


SOURCES = ({"p": (-1.9, 0.95, 1.14), "r": 1.25, "k": 0.95}, {"p": (1.88, 0.9, 1.04), "r": 1.25, "k": 0.95})


def main():
    return nf.finish(build(), light=7, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=22, flame_tint=True)


if __name__ == "__main__":
    main()
