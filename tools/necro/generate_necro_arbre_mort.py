"""necro_arbre_mort (1.36.0, groupe C) : arbre mort tordu, branches a coulures lumineuses, yeux (case 13).

Tronc epais evase sur ses racines, couronne de branches en escalier (gauche, droite, hautes, avant, arriere) avec
leurs rameaux ; coulures lumineuses sous les branches ; deux yeux et une fente lumineuse dans le tronc ; tertre de
pierres eboulees avec deux amas de cristaux. ~4.9 x 4.3 x 3 blocs.
Os : pulse_0 (yeux, fente, taches), pulse_1 (coulures), pulse_2 (cristaux), fx_drip_0..2.
    python3 tools/necro/generate_necro_arbre_mort.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_arbre_mort"
REQUIRED = ("pulse_0", "pulse_1", "pulse_2", "fx_drip_0", "fx_drip_1", "fx_drip_2")


def build():
    m = nc.Model(NAME)
    r = m.root
    glow, drips, crys = m.bone("pulse_0"), m.bone("pulse_1"), m.bone("pulse_2")
    # tertre : deux dalles sombres croisees, pierres eboulees par-dessus (tailles et hauteurs variees)
    rng = random.Random(13)
    m.box(r, "dalle_x", -2.2, 0.0, -0.95, 2.2, 0.08, 0.95, "dark")
    m.box(r, "dalle_z", -1.5, 0.0, -1.35, 1.5, 0.11, 1.35, "dark")
    placed = []
    for n in range(80):
        if len(placed) >= 26:
            break
        x, z = rng.uniform(-2.3, 2.3), rng.uniform(-1.4, 1.4)
        if (x / 2.4) ** 2 + (z / 1.45) ** 2 > 1.0 or (abs(x) < 0.75 and abs(z) < 0.7):
            continue
        if min((x + 1.62) ** 2 + (z - 0.5) ** 2, (x - 1.66) ** 2 + (z - 0.42) ** 2) < 0.6 ** 2:
            continue
        sx, sz = rng.choice((0.375, 0.4375, 0.5, 0.5625)), rng.choice((0.375, 0.4375, 0.5))
        if any(abs(x - px) < (sx + psx) / 2 + 0.02 and abs(z - pz) < (sz + psz) / 2 + 0.02 for px, pz, psx, psz in placed):
            continue
        h = rng.choice((0.19, 0.25, 0.3125, 0.375)) * (1.0 if abs(x) < 1.7 else 0.75)
        placed.append((x, z, sx, sz))
        nc.rubble(m, r, "pierre_%d" % len(placed), (nc.snap(x), None, nc.snap(z)), (sx, h, sz),
                  rng.choice(("block_dark", "block_dark", "block", "block_moss")))
    # tronc et racines
    trunk = nc.limb(m, r, "tronc", [(0.0, 0.2, 0.0), (0.04, 0.9, 0.0), (-0.04, 1.5, 0.02), (0.0, 1.95, 0.0)], 1.0, 0.8, step=1.1)
    m.box(r, "souche", -0.66, 0.0, -0.6, 0.66, 0.46, 0.62, "bark")
    roots = [[(0.3, 0.42, 0.2), (0.8, 0.32, 0.4), (1.28, 0.2, 0.55)], [(-0.3, 0.42, 0.2), (-0.8, 0.32, 0.42), (-1.32, 0.2, 0.5)],
             [(0.1, 0.42, 0.4), (0.18, 0.32, 0.86), (0.2, 0.2, 1.2)], [(0.3, 0.42, -0.3), (0.76, 0.32, -0.62), (1.06, 0.2, -0.88)],
             [(-0.3, 0.42, -0.3), (-0.72, 0.32, -0.66), (-1.02, 0.2, -0.92)]]
    for i, pts in enumerate(roots):
        nc.limb(m, r, "racine%d" % i, pts, 0.46, 0.26)
    # couronne large : branches presque horizontales, branches hautes, avant / arriere, rameaux qui remontent
    br = {}
    br["g"] = nc.limb(m, r, "br_g", [(-0.25, 1.8, 0.0), (-1.0, 2.24, 0.0), (-1.8, 2.44, 0.04), (-2.46, 2.5, 0.06)], 0.48, 0.24)
    br["d"] = nc.limb(m, r, "br_d", [(0.25, 1.8, 0.0), (1.0, 2.3, 0.02), (1.8, 2.56, 0.04), (2.46, 2.62, 0.06)], 0.48, 0.24)
    br["hg"] = nc.limb(m, r, "br_hg", [(-0.18, 1.95, 0.0), (-0.5, 2.7, -0.04), (-0.94, 3.14, -0.06), (-1.0, 3.52, -0.06)], 0.44, 0.22)
    br["hd"] = nc.limb(m, r, "br_hd", [(0.2, 1.95, 0.0), (0.6, 2.8, 0.0), (0.96, 3.2, 0.02), (1.06, 3.56, 0.02)], 0.44, 0.22)
    br["h"] = nc.limb(m, r, "br_h", [(0.0, 1.95, 0.0), (0.1, 2.8, -0.04), (-0.04, 3.36, -0.06)], 0.4, 0.22)
    br["ar"] = nc.limb(m, r, "br_ar", [(0.0, 1.9, -0.1), (0.24, 2.5, -0.8), (0.16, 2.96, -1.14)], 0.38, 0.2)
    br["av"] = nc.limb(m, r, "br_av", [(0.0, 1.9, 0.1), (-0.3, 2.42, 0.74), (-0.42, 2.84, 1.0)], 0.36, 0.2)
    m.box(r, "fourche_g", -0.66, 1.96, -0.2, -0.28, 2.4, 0.2, "bark")
    m.box(r, "fourche_d", 0.28, 1.96, -0.2, 0.66, 2.44, 0.2, "bark")
    twigs = [[(-2.3, 2.5, 0.06), (-2.34, 2.92, 0.06)], [(-1.5, 2.42, 0.03), (-1.56, 2.96, 0.03), (-1.84, 3.12, 0.03)],
             [(-0.96, 3.3, -0.06), (-1.4, 3.6, -0.06)], [(0.0, 3.2, -0.06), (0.3, 3.58, -0.06)],
             [(0.98, 3.36, 0.02), (1.42, 3.64, 0.02)], [(1.56, 2.5, 0.04), (1.62, 3.06, 0.04), (1.9, 3.22, 0.04)],
             [(2.32, 2.62, 0.06), (2.36, 3.0, 0.06)], [(0.2, 2.8, -0.98), (0.56, 3.1, -1.1)], [(-0.36, 2.66, 0.86), (-0.1, 2.96, 1.0)]]
    for i, pts in enumerate(twigs):
        br["t%d" % i] = nc.limb(m, r, "rameau%d" % i, pts, 0.22, 0.14)
    # visage : orbites sombres, yeux, fente lumineuse
    tb = min(trunk, key=lambda b: abs((b.lo[1] + b.hi[1]) / 2 - 1.62))
    zf = tb.hi[2]
    for s, nm in ((-1, "g"), (1, "d")):
        x = s * 0.17 + (tb.lo[0] + tb.hi[0]) / 2
        m.box(r, "orbite_" + nm, x - 0.12, 1.56, zf - P, x + 0.12, 1.74, zf + P / 2, "void")
        m.box(glow, "glow_oeil_" + nm, x - 0.06 + s * P, 1.62, zf - P, x + 0.04 + s * P, 1.68, zf + P, "glow_eye")
        m.box(glow, "glow_pupille_" + nm, x - 0.02 + s * P, 1.6, zf - P, x + 0.02 + s * P, 1.7, zf + 0.75 * P, "glow_eye")
    tl = min(trunk, key=lambda b: abs((b.lo[1] + b.hi[1]) / 2 - 1.0))
    zl = tl.hi[2]
    m.box(r, "fente", -0.06, 0.78, zl - P, 0.08, 1.3, zl + P / 2, "void")
    m.box(glow, "glow_fente", -0.01, 0.86, zl - P, 0.05, 1.22, zl + P, "glow_eye")
    # taches lumineuses sur les branches
    k = 0
    for key in ("g", "d", "hg", "hd", "h"):
        for i, b in enumerate(br[key]):
            if i % 3 == 1:
                nc.vein(m, glow, "glow_tache_%d" % k, b, "+z", 0.5, w=2 * P, h=2 * P)
                k += 1
    # coulures sous les branches
    tips = []
    n = 0
    for key, lens in (("g", (0.62, 0.42, 0.8, 0.5, 0.7)), ("d", (0.5, 0.78, 0.4, 0.66, 0.84)), ("hg", (0.36, 0.5)),
                      ("hd", (0.44, 0.3)), ("ar", (0.5,)), ("av", (0.38,))):
        bs = [b for b in br[key] if b.lo[1] > 2.0 and abs((b.lo[0] + b.hi[0]) / 2) > 0.7]
        for i, b in enumerate(bs[1::2]):
            L = lens[i % len(lens)]
            x = (b.lo[0] + b.hi[0]) / 2
            tips.append(nc.drip(m, drips, "glow_coulure_%d" % n, (x, b.lo[1], (b.lo[2] + b.hi[2]) / 2), L))
            n += 1
    tips.sort(key=lambda t: t[1])
    for i in range(3):
        m.fx("fx_drip_%d" % i, tips[i * max(1, len(tips) // 3)])
    # cristaux sur le tertre
    for nm, base, items in (("cg", (-1.62, 0.08, 0.5), ((0, 0, 0.62, 0.4, (-0.04, 0.04)), (0.3, 0.12, 0.32, 0.2, (0.06, 0.02)),
                                                          (-0.3, 0.2, 0.28, 0.18, (-0.05, 0.05)))),
                            ("cd", (1.66, 0.08, 0.42), ((0, 0, 0.5, 0.36, (0.04, 0.03)), (-0.3, 0.14, 0.3, 0.2, (-0.04, 0.03)),
                                                         (0.28, -0.16, 0.26, 0.16, (0.05, -0.03))))):
        for i, (dx, dz, h, w, lean) in enumerate(items):
            nc.crystal(m, crys, "%s%d" % (nm, i), (base[0] + dx, base[1], base[2] + dz), h, w, lean)
    m.collide((-0.5, 0.0, -0.5, 0.5, 2.6, 0.5))
    m.collide((-0.65, 0.0, -0.6, 0.65, 0.42, 0.6))
    return m


def main():
    return nc.finish(build(), light=7, required=REQUIRED, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
