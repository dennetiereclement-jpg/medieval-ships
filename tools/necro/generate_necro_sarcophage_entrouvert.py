"""necro_sarcophage_entrouvert (1.37.0, groupe F) : sarcophage entrouvert (case 13 de necro2.png).

Cuve de pierres taillees violacees sur une plinthe, margelle de blocs ; le couvercle (dalle a cadre en relief) a glisse : il repose sur le bord gauche, recule et souleve a droite, et laisse voir a l'avant droit
une nappe d'energie (couleur de la variante) d'ou montent des langues lumineuses. Le couvercle porte un
gisant sculpte en relief sombre. Crane appuye devant la cuve,
ossements epars au sol a gauche, blocs tombes, touffes d'herbe. (La 1.36 a deja necro_sarcophage, ouvert.)
~3.3 x 1.8 x 2.0 blocs. Os : pulse_0 (nappe), pulse_1 (langues), fx_smoke_0, fx_rise_0, fx_rise_1.
    python3 tools/necro/generate_necro_sarcophage_entrouvert.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_sarcophage_entrouvert"
TERRE = 0.05
LID_R = nf._ry(22.0) @ nf._rz(14.0)
LID_OFFSET = (-0.2, 1.45, -0.42)
REQUIRED = ("pulse_0", "pulse_1", "fx_smoke_0", "fx_rise_0", "fx_rise_1")
SOURCES = ({"box": ((-1.14, 0.3, -0.46), (1.14, 0.62, 0.46)), "r": 0.9, "k": 1.1},
           {"p": (0.7, 0.9, 0.15), "r": 0.9, "k": 0.6})


def lid():
    """Couvercle a plat (centre a l'origine, long de x) : dalle de blocs, cadre en relief, gisant sculpte sombre."""
    s = nf.Model("couvercle", sub=True)
    r = s.root
    s.box(r, "couvercle_dalle", -1.45, -0.15, -0.66, 1.45, 0.11, 0.66, {"all": "bricks", "+y": "slabs"})
    s.box(r, "cadre_av", -1.4, 0.08, 0.44, 1.4, 0.19, 0.62, "block_light")
    s.box(r, "cadre_ar", -1.4, 0.08, -0.62, 1.4, 0.19, -0.44, "block_light")
    s.box(r, "cadre_g", -1.4, 0.08, -0.46, -1.16, 0.17, 0.46, "block")
    s.box(r, "cadre_d", 1.16, 0.08, -0.46, 1.4, 0.17, 0.46, "block")
    # gisant sculpte en relief sombre : crane, colonne, cotes, bassin, jambes
    s.box(r, "gisant_crane", 0.78, 0.08, -0.14, 1.06, 0.15, 0.14, "block_dark")
    s.box(r, "gisant_colonne", -0.2, 0.08, -0.05, 0.8, 0.12, 0.05, "block_dark")
    for i, x in enumerate((0.34, 0.48, 0.62)):
        s.box(r, "gisant_cote_%d" % i, x - 0.04, 0.08, -0.22, x + 0.04, 0.135, 0.22, "block_dark")
    s.box(r, "gisant_bassin", -0.32, 0.08, -0.16, -0.12, 0.14, 0.16, "block_dark")
    for i, z in enumerate((-0.1, 0.1)):
        s.box(r, "gisant_jambe_%d" % i, -0.98, 0.08, z - 0.045, -0.3, 0.125, z + 0.045, "block_dark")
    s.box(r, "fissure_0", -0.62, 0.08, 0.22, -0.3, 0.12, 0.28, "block_dark")
    s.box(r, "mousse_couv_0", -1.32, 0.12, 0.18, -0.9, 0.21, 0.6, "moss")
    s.box(r, "mousse_couv_1", 0.2, 0.14, -0.6, 0.7, 0.23, -0.42, "moss")
    s.resolve(verbose=False)
    return s


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(13)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    # ---- plinthe et cuve de pierres taillees (deux rangees decalees), margelle
    bx("plinthe", -1.44, 0.0, -0.74, 1.44, 0.1, 0.74, "block_dark")
    mats = ("block", "block_violet", "block_b", "block_light", "block_violet_moss")
    rows = ((0.1, 0.46, (-1.32, -0.66, 0.02, 0.7, 1.32)), (0.46, 0.82, (-1.32, -0.92, -0.26, 0.4, 1.0, 1.32)))
    k = 0
    for ri, (ya, yb, xs) in enumerate(rows):
        for i in range(len(xs) - 1):
            d = (0.0, 0.02, -0.01, 0.03, 0.01)[(i + ri) % 5]
            bx("paroi_av_%d_%d" % (ri, i), xs[i], ya, 0.46, xs[i + 1], yb, 0.64 + d, mats[k % 5])
            bx("paroi_ar_%d_%d" % (ri, i), xs[i], ya, -0.64 - d, xs[i + 1], yb, -0.46, mats[(k + 2) % 5])
            k += 1
    for s, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((s * 1.14, s * 1.32))
        bx("paroi_%s_0" % nm, x0, 0.1, -0.46, x1, 0.46, 0.46, "block")
        bx("paroi_%s_1" % nm, x0 - 0.01 * s, 0.46, -0.46, x1 + 0.01 * s, 0.82, 0.46, "block_violet")
    bx("fond", -1.14, 0.1, -0.46, 1.14, 0.3, 0.46, "dark")
    xs = (-1.36, -0.7, -0.04, 0.62, 1.36)
    for i in range(4):
        bx("marg_av_%d" % i, xs[i], 0.82, 0.42, xs[i + 1], 0.94 + (0.02 if i % 2 else 0), 0.68, "block_light" if i % 2 else "block")
        xb = (-1.36, -0.6, 0.06, 0.72, 1.36)
        bx("marg_ar_%d" % i, xb[i], 0.82, -0.68, xb[i + 1], 0.94 + (0 if i % 2 else 0.02), -0.42, "block" if i % 2 else "block_b")
    bx("marg_g", -1.36, 0.82, -0.42, -1.1, 0.95, 0.42, "block_b")
    bx("marg_d", 1.1, 0.82, -0.42, 1.36, 0.93, 0.42, "block_light")
    # ---- nappe d'energie et langues lumineuses (visibles a l'avant droit)
    nap = m.bone("pulse_0")
    m.box(nap, "glow_nappe", -1.14, 0.3, -0.46, 1.14, 0.62, 0.46, "glow_liquid")
    lan = m.bone("pulse_1")
    for i, (x, z, h, w) in enumerate(((0.42, 0.22, 0.34, 0.12), (0.72, 0.1, 0.46, 0.14), (0.95, 0.28, 0.26, 0.1),
                                      (0.2, 0.32, 0.2, 0.09), (0.84, -0.12, 0.3, 0.1))):
        y0 = 0.6
        m.box(lan, "glow_langue_%d_0" % i, x - w / 2, y0, z - w / 2, x + w / 2, y0 + h * 0.5, z + w / 2, "glow_fl_0")
        m.box(lan, "glow_langue_%d_1" % i, x - w / 2 + P / 2, y0 + h * 0.36, z - w / 2 + P / 2, x + w / 2 - P / 2,
              y0 + h * 0.8, z + w / 2 - P / 2, "glow_fl_1")
        m.box(lan, "glow_langue_%d_2" % i, x - P / 2 + 0.01 * (i % 2), y0 + h * 0.7, z - P / 2, x + P / 2 + 0.01 * (i % 2),
              y0 + h, z + P / 2, "glow_fl_2")
    m.box(lan, "glow_volute_0", 0.98, 1.0, -0.06, 1.0 + P, 1.2, -0.06 + P, "glow")
    m.box(lan, "glow_volute_1", 1.0 + P, 1.18, -0.06, 1.0 + 2 * P, 1.32, -0.06 + P, "glow")
    # ---- couvercle decale : repose sur le bord gauche, recule et souleve a droite
    m.attach(lid(), r, LID_R, offset=LID_OFFSET)
    # ---- crane appuye devant la cuve
    bx("crane", 0.14, 0.07, 0.74, 0.62, 0.52, 1.12, {"all": "bone", "+z": "skull"})
    bx("crane_machoire", 0.24, 0.0, 0.8, 0.52, 0.09, 1.06, "bone")
    # ---- ossements epars au sol (assemblages tournes), blocs tombes
    for i, (x, z, L, yaw) in enumerate(((-1.0, 1.1, 0.52, 18), (-0.38, 1.3, 0.44, -34), (0.1, 1.38, 0.36, 62),
                                        (-1.56, 1.16, 0.34, -70), (-1.0, 1.5, 0.3, 8))):
        s = nf.Model("os_%d" % i, sub=True)
        nf.bone_piece(s, "os_%d" % i, L * 1.25, t=1.5 * P, knob=0.13)
        s.resolve(verbose=False)
        m.attach(s, r, nf._ry(yaw), offset=(x, TERRE, z))
    # petite plaque de terre irreguliere (basse, non carree) sous les ossements
    for i, (z0, z1, x0, x1) in enumerate(((0.7, 0.95, -1.78, 0.3), (0.95, 1.2, -1.88, 0.42), (1.2, 1.42, -1.66, 0.18),
                                          (1.42, 1.62, -1.24, 0.12))):
        bx("terre_%d" % i, x0, 0.0, z0, x1, TERRE, z1, "dirt")
    bx("bloc_tombe_0", -1.82, 0.0, 0.1, -1.46, 0.32, 0.5, "block_moss")
    bx("bloc_tombe_1", -1.76, 0.0, 0.5, -1.48, 0.18, 0.78, "block")
    bx("bloc_tombe_2", -1.7, 0.0, -0.4, -1.46, 0.2, -0.1, "block_violet")
    bx("eclat_0", 1.5, 0.0, 0.5, 1.68, 0.12, 0.68, "block_b")
    bx("eclat_1", 1.06, 0.0, 0.8, 1.2, 0.09, 0.94, "block")
    nf.crust(m, m.detail, "mousse_marg_g", B["marg_g"], "moss", th=P, cover=0.7, rng=rng)
    nf.crust(m, m.detail, "mousse_marg_av", B["marg_av_3"], "moss", th=P, cover=0.5, rng=rng)
    nf.moss_hang(m, "mousse_pend_av", -0.9, 0.94, 0.68, 0.4, 0.4, axis="z", sgn=1)
    nf.moss_hang(m, "mousse_pend_d", 1.36, 0.93, 0.1, 0.5, 0.35, axis="x", sgn=1)
    for i, (x, z, h) in enumerate(((1.62, 0.9, 0.3), (1.3, 1.02, 0.24), (1.78, 0.2, 0.28), (-1.9, 0.8, 0.26),
                                   (-1.4, 1.2, 0.22), (0.05, 1.22, 0.18), (1.7, -0.6, 0.24))):
        nf.tuft(m, "herbe_%d" % i, x, z, h=h, w=0.3, mat="cut_grass" if i % 3 else "cut_grass_b")
    m.fx("fx_smoke_0", (0.7, 0.95, 0.18))
    m.fx("fx_rise_0", (0.35, 0.8, 0.28))
    m.fx("fx_rise_1", (0.95, 0.8, 0.0))
    m.collide((-1.44, 0.0, -0.74, 1.44, 0.95, 0.74))
    # couvercle : deux boites englobant chacune une moitie de la dalle tournee
    import numpy as np
    off = np.array(LID_OFFSET)
    for xa, xb in ((-1.45, 0.0), (0.0, 1.45)):
        pts = np.array([off + LID_R @ np.array([x, y, z]) for x in (xa, xb) for y in (-0.15, 0.17) for z in (-0.66, 0.66)])
        lo, hi = pts.min(0), pts.max(0)
        m.collide((lo[0], max(0.95, lo[1]), lo[2], hi[0], hi[1], hi[2]))
    return m


def main():
    return nf.finish(build(), light=10, required=REQUIRED, sources=SOURCES, yaw=-22, pitch=30)


if __name__ == "__main__":
    main()
