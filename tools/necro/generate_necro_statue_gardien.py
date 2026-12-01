"""necro_statue_gardien (1.37.0, groupe F) : statue du gardien (case 3 de necro2.png).

Gardien encapuchonne de pierre violacee sur un socle de blocs brises : capuche haute et profonde (visage d'ombre),
cape aux pans dechiquetes qui retombent en coulures de pierre, avant-bras tendus qui tiennent un grimoire ouvert ;
au-dessus des pages flotte une boule d'energie de la couleur de la variante. Cristal sur l'epaule gauche, mousse et
lianes qui couvrent le flanc gauche, bougie (cire et flamme de la variante) sur un bloc a droite, touffes d'herbe.
~2.9 x 3.9 x 2.4 blocs. DIFFERENTE de la statue 1.36 (necro_statue : robe aux manches croisees, sans livre).
Os : pulse_0 > float_0 (energie entre les mains), pulse_1 (cristal), flicker_0 (flamme), fx_rise_0, fx_flame_0.
    python3 tools/necro/generate_necro_statue_gardien.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_statue_gardien"
REQUIRED = ("pulse_0", "float_0", "pulse_1", "flicker_0", "fx_rise_0", "fx_flame_0")
ORB = (0.0, 2.5, 0.76)
SOURCES = ({"p": ORB, "r": 0.95, "k": 0.75},
           {"p": (1.06, 1.0, 0.26), "r": 0.85, "k": 0.75},
           {"p": (-0.66, 3.05, 0.05), "r": 0.75, "k": 0.6})


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(3)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    # ---- socle : blocs brises en deux degres, bloc moussu a gauche, piedestal de la bougie a droite
    bx("socle_ar", -1.15, 0.0, -1.15, 1.2, 0.42, -0.1, "block")
    bx("socle_av_g", -1.0, 0.0, -0.1, -0.08, 0.36, 0.78, "block_b")
    bx("socle_av_d", -0.08, 0.0, -0.1, 0.82, 0.3, 0.86, "block_violet")
    bx("marche_g", -0.72, 0.0, 0.78, -0.06, 0.19, 1.16, "block")
    bx("marche_d", 0.04, 0.0, 0.86, 0.6, 0.14, 1.2, "block_light")
    bx("bloc_g", -1.46, 0.0, -0.36, -0.86, 0.94, 0.4, "block_moss")
    bx("bloc_g_haut", -1.38, 0.94, -0.28, -0.98, 1.16, 0.18, "block_violet_moss")
    bx("bloc_g2", -1.42, 0.0, 0.4, -0.98, 0.46, 0.82, "block")
    bx("piedestal", 0.8, 0.0, 0.0, 1.32, 0.62, 0.52, "block_violet")
    bx("bloc_d_ar", 0.86, 0.0, -0.78, 1.36, 0.4, 0.0, "block")
    bx("plinthe_g", -0.8, 0.36, -0.86, 0.02, 0.7, 0.56, "block_light")
    bx("plinthe_d", 0.02, 0.3, -0.86, 0.8, 0.64, 0.56, "block")
    for i, (x, z, s, h) in enumerate(((1.42, 0.7, 0.18, 0.12), (-1.58, 0.68, 0.14, 0.1), (0.7, 1.0, 0.12, 0.09),
                                      (1.46, -0.2, 0.16, 0.14), (-0.3, 1.3, 0.13, 0.07), (-1.6, -0.6, 0.18, 0.16))):
        bx("eclat_%d" % i, x - s / 2, 0.0, z - s / 2, x + s / 2, h, z + s / 2, "block" if i % 2 else "block_b")
    # ---- robe : evasement du bas, corps dans l'ombre, pan central plus clair, plis de face et du dos
    bx("robe_bas", -0.68, 0.6, -0.64, 0.68, 1.24, 0.5, "robe_dark")
    bx("robe", -0.6, 0.6, -0.58, 0.6, 2.7, 0.44, "robe_dark")
    bx("pan_central", -0.22, 0.64, 0.5, 0.22, 2.26, 0.56, "robe")
    bx("rainure", -P / 2, 0.66, 0.56, P / 2, 1.5, 0.6, "robe_dark")
    for i, (x, top) in enumerate(((-0.42, 2.0), (-0.3, 1.62), (0.3, 1.86), (0.42, 1.5))):
        bx("pli_%d" % i, x - 1.5 * P, 1.2, 0.48, x + 1.5 * P, top, 0.53, "robe_dark")
    for i, x in enumerate((-0.3, 0.05, 0.34)):
        bx("pli_dos_%d" % i, x - 1.5 * P, 0.7, -0.66, x + 1.5 * P, 2.5 - 0.2 * (i % 2), -0.58, "robe")
    # ---- epaules et cape : pans lateraux et pans avant dechiquetes (longues coulures de pierre claire)
    bx("epaules", -0.76, 2.58, -0.62, 0.76, 2.96, 0.5, "robe_light")
    for s, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((s * 0.6, s * 0.94))
        bx("cape_%s" % nm, x0, 1.72, -0.64, x1, 2.92, 0.5, "robe_light")
        zs = (-0.6, -0.42, -0.24, -0.06, 0.12, 0.3, 0.46)
        for i in range(len(zs) - 1):
            L = rng.choice((0.2, 0.34, 0.5, 0.62, 0.42, 0.7))
            xa, xb = sorted((s * (0.64 + 0.02 * (i % 2)), s * (0.92 - 0.02 * (i % 3))))
            bx("pan_%s_%d" % (nm, i), xa, 1.72 - L, zs[i] + P / 2, xb, 1.76, zs[i + 1] - P / 2, "robe_light")
        xs = (0.46, 0.58, 0.7, 0.82, 0.94)
        for i in range(len(xs) - 1):
            L = (1.0, 1.45, 1.2, 1.6)[i] + rng.uniform(-0.08, 0.08)
            xa, xb = sorted((s * (xs[i] + P / 4), s * (xs[i + 1] - P / 4)))
            bx("pan_av_%s_%d" % (nm, i), xa, 2.92 - L, 0.5, xb, 2.94, 0.58 + 0.03 * (i % 2), "robe_light")
            bx("goutte_%s_%d" % (nm, i), (xa + xb) / 2 - P / 2, 2.92 - L - 0.12 - 0.04 * (i % 2), 0.52,
               (xa + xb) / 2 + P / 2, 2.92 - L + P, 0.56, "robe_light")
    # ---- avant-bras, mains, grimoire ouvert (cuir clair, pages)
    for s, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((s * 0.18, s * 0.5))
        bx("avant_bras_%s" % nm, x0, 1.98, 0.2, x1, 2.24, 0.74, "robe")
        x0, x1 = sorted((s * 0.22, s * 0.38))
        bx("main_%s" % nm, x0, 2.06, 0.66, x1, 2.28, 0.9, "block_light")
    bx("livre", -0.34, 2.18, 0.52, 0.34, 2.28, 1.0, {"all": "book"})
    bx("pages", -0.31, 2.28, 0.55, 0.31, 2.34, 0.97, {"all": "book", "+y": "pages"})
    # ---- capuche : fond, joues epaisses, toit en auvent, rebord, visage d'ombre profond, sommet arrondi en gradins
    bx("capuche_fond", -0.44, 2.88, -0.5, 0.44, 3.56, 0.0, "robe_light")
    bx("capuche_g", -0.47, 2.86, 0.0, -0.26, 3.5, 0.56, "robe_light")
    bx("capuche_d", 0.26, 2.86, 0.0, 0.47, 3.5, 0.56, "robe_light")
    bx("capuche_toit", -0.4, 3.5, -0.46, 0.4, 3.7, 0.62, "robe_light")
    bx("rebord_haut", -0.3, 3.42, 0.56, 0.3, 3.52, 0.68, "robe_light")
    bx("rebord_g", -0.45, 2.9, 0.56, -0.33, 3.44, 0.64, "robe_light")
    bx("rebord_d", 0.33, 2.9, 0.56, 0.45, 3.44, 0.64, "robe_light")
    bx("visage", -0.26, 2.86, 0.0, 0.26, 3.5, 0.12, "void")
    for s, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((s * 0.26, s * 0.16))
        bx("arc_capuche_%s" % nm, x0, 3.34, 0.0, x1, 3.5, 0.5, "robe_light")
        x0, x1 = sorted((s * 0.26, s * 0.21))
        bx("arc_capuche_b_%s" % nm, x0, 3.22, 0.0, x1, 3.34, 0.48, "robe_light")
    bx("capuche_haut", -0.3, 3.7, -0.4, 0.3, 3.86, 0.42, "robe_light")
    bx("capuche_haut_b", -0.2, 3.86, -0.34, 0.2, 3.94, 0.3, "robe_light")
    bx("capuche_pointe", -0.12, 3.94, -0.28, 0.12, 4.02, 0.06, "robe_light")
    bx("col", -0.52, 2.76, -0.56, 0.52, 2.9, 0.52, "robe")
    # ---- energie entre les mains (flotte et pulse), cristal sur l'epaule gauche
    pul = m.bone("pulse_0", pivot=ORB)
    flo = m.bone("float_0", parent=pul, pivot=ORB)
    ox, oy, oz = ORB
    for nm, (sx, sy, sz) in (("x", (0.24, 0.13, 0.17)), ("y", (0.17, 0.24, 0.13)), ("z", (0.13, 0.17, 0.24))):
        m.cbox(flo, "glow_orbe_%s" % nm, ORB, (sx, sy, sz), "glow_core")
    for i, (dx, dy, dz) in enumerate(((0.2, 0.08, 0.05), (-0.18, -0.02, 0.1), (0.04, 0.18, -0.14))):
        m.cbox(flo, "glow_etincelle_%d" % i, (ox + dx, oy + dy, oz + dz), (P, P, P), "glow")
    cr = m.bone("pulse_1", pivot=(-0.66, 2.94, 0.05))
    nf.crystal(m, cr, "cristal_a", (-0.68, 2.94, 0.08), 0.38, 0.22, lean=(-0.08, 0.04))
    nf.crystal(m, cr, "cristal_b", (-0.48, 2.94, -0.2), 0.24, 0.15, lean=(0.04, -0.06))
    nf.crystal(m, cr, "cristal_c", (-0.84, 2.92, 0.32), 0.2, 0.13, lean=(-0.06, 0.06))
    # ---- mousse et lianes (flanc gauche, epaule, socle) : vertes dans les 4 variantes
    nf.crust(m, m.detail, "mousse_epaule", B["cape_g"], "moss", th=P, cover=0.9, rng=rng)
    nf.crust(m, m.detail, "mousse_bloc_g", B["bloc_g_haut"], "moss", th=P, cover=0.8, rng=rng)
    nf.crust(m, m.detail, "mousse_plinthe", B["plinthe_g"], "moss", th=P, cover=0.45, rng=rng)
    for i, (x, y, L) in enumerate(((-0.86, 2.94, 1.5), (-0.62, 2.9, 0.9))):
        nf.vine(m, "liane_av_%d" % i, (x, y, 0.62 + (P if i % 2 else 0)), L, "z", 1, leaves=0.4)
    for i, (z, y, L) in enumerate(((0.2, 2.9, 1.8), (-0.3, 2.84, 1.2))):
        nf.vine(m, "liane_g_%d" % i, (-0.96 - (P if i % 2 else 0), y, z), L, "x", -1, leaves=0.4)
    nf.vine(m, "liane_bloc", (-1.2, 1.16, 0.42 + P), 0.9, "z", 1, leaves=0.4)
    nf.moss_hang(m, "mousse_cape_av", -0.76, 2.94, 0.6, 0.34, 1.1, axis="z", sgn=1)
    nf.moss_hang(m, "mousse_cape_g", -0.94, 2.92, -0.05, 0.6, 0.9, axis="x", sgn=-1)
    nf.moss_hang(m, "mousse_pend_g", -1.46, 0.94, 0.0, 0.6, 0.55, axis="x", sgn=-1)
    nf.moss_hang(m, "mousse_pend_av", -1.15, 1.16, 0.4, 0.34, 0.5, axis="z", sgn=1)
    # ---- bougie sur le piedestal (cire et flamme de la variante)
    nf.candle(m, "bougie", 1.06, 0.62, 0.26, w=0.24, h=0.26, n=0, flame=0.26)
    # ---- touffes d'herbe au pied
    for i, (x, z, h) in enumerate(((-1.62, 0.95, 0.3), (1.52, 0.95, 0.26), (0.32, 1.32, 0.22), (-0.95, 1.08, 0.24),
                                   (1.58, -0.5, 0.3), (-1.66, -0.75, 0.26), (0.9, 1.15, 0.18), (-1.2, -1.2, 0.2))):
        nf.tuft(m, "herbe_%d" % i, x, z, h=h, w=0.32, mat="cut_grass" if i % 3 else "cut_grass_b")
    m.fx("fx_rise_0", (ox, oy + 0.2, oz))
    m.collide((-1.46, 0.0, -1.15, 1.36, 0.42, 0.86))
    m.collide((-1.46, 0.0, -0.36, -0.86, 1.16, 0.4))
    m.collide((0.8, 0.0, 0.0, 1.32, 0.62, 0.52))
    m.collide((-0.8, 0.42, -0.86, 0.8, 0.7, 0.56))
    m.collide((-0.92, 0.7, -0.66, 0.92, 3.9, 0.58))
    return m


def main():
    return nf.finish(build(), light=8, required=REQUIRED, sources=SOURCES, yaw=-20, pitch=20)


if __name__ == "__main__":
    main()
