"""necro_racines (1.36.0, groupe C) : racines tordues aux veines lumineuses et coulures (case 6 de necro.png).

Un tronc noueux sort d'un pied de racines etalees, monte en S puis se recourbe vers la droite en deux bras d'ou
pendent des coulures lumineuses ; un cristal au pied, des pierres autour. ~3 x 2.8 x 2.2 blocs.
Os : pulse_0 (veines), pulse_1 (coulures), pulse_2 (cristaux), fx_drip_0 / fx_drip_1 (gouttes) ;
only_necrotique_cristaux (eclats violets), only_sang_coulures (sang sur l'ecorce), only_impie_lierre (mousse
pendante), only_spectral_givre (givre et stalactites). Lumiere cuite : reflet du cristal sur les racines.
    python3 tools/necro/generate_necro_racines.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_racines"
REQUIRED = ("pulse_0", "pulse_1", "pulse_2", "fx_drip_0", "fx_drip_1", "only_necrotique_cristaux", "only_sang_coulures",
            "only_impie_lierre", "only_spectral_givre")
SOURCES = ({"box": ((-1.12, 0.0, 0.6), (-0.84, 0.72, 0.88)), "r": 1.15, "k": 1.0},
           {"box": ((-0.74, 0.0, 0.92), (-0.58, 0.32, 1.08)), "r": 0.6, "k": 0.6},
           {"p": (0.85, 2.1, 0.12), "r": 0.6, "k": 0.45}, {"p": (0.7, 1.4, 0.2), "r": 0.5, "k": 0.4})


def build():
    m = nc.Model(NAME)
    r = m.root
    veins, drips, crys = m.bone("pulse_0"), m.bone("pulse_1"), m.bone("pulse_2")
    trunk = nc.limb(m, r, "tronc", [(0.0, 0.25, 0.0), (-0.08, 0.9, 0.0), (-0.32, 1.4, 0.04), (-0.4, 1.9, 0.0),
                                    (-0.26, 2.32, 0.0), (0.08, 2.58, 0.02), (0.55, 2.68, 0.06), (0.95, 2.58, 0.1),
                                    (1.16, 2.36, 0.12)], 0.64, 0.26, step=1.2)
    mid = nc.limb(m, r, "bras", [(-0.3, 1.5, 0.05), (0.1, 1.74, 0.1), (0.5, 1.84, 0.16), (0.86, 1.78, 0.2),
                                 (1.04, 1.6, 0.22)], 0.34, 0.2)
    left = nc.limb(m, r, "pousse", [(-0.36, 0.98, 0.0), (-0.76, 1.1, -0.06), (-1.0, 1.34, -0.08)], 0.24, 0.14)
    base = (0.0, 0.5, 0.0)
    roots = [
        [base, (0.42, 0.46, 0.16), (0.72, 0.28, 0.3), (0.98, 0.1, 0.4)],
        [base, (-0.4, 0.44, 0.2), (-0.72, 0.26, 0.34), (-0.98, 0.1, 0.46)],
        [base, (0.12, 0.44, 0.42), (0.24, 0.26, 0.72), (0.3, 0.1, 0.92)],
        [base, (-0.18, 0.44, -0.4), (-0.3, 0.26, -0.7), (-0.38, 0.1, -0.88)],
        [base, (0.4, 0.44, -0.3), (0.68, 0.26, -0.52), (0.86, 0.1, -0.66)],
        [base, (-0.44, 0.42, -0.16), (-0.78, 0.24, -0.3), (-1.0, 0.1, -0.36)],
        [base, (-0.24, 0.4, 0.44), (-0.44, 0.22, 0.72), (-0.52, 0.1, 0.86)],
    ]
    rootb = []
    for i, pts in enumerate(roots):
        rootb.append(nc.limb(m, r, "racine%d" % i, pts, 0.38, 0.2))
    m.box(r, "pied", -0.36, 0.0, -0.34, 0.36, 0.56, 0.36, "bark")
    # veines lumineuses (faces avant / cotes du tronc, des racines)
    k = 0
    for i, b in enumerate(trunk):
        if i % 2 == 0:
            key = ("+z", "-x", "+z", "+x", "-z")[(i // 2) % 5]
            nc.vein(m, veins, "glow_veine_%d" % k, b, key, 0.5, h=5 * P if key != "-z" else 3 * P)
            k += 1
    for i, b in enumerate(mid):
        if i % 3 == 1:
            nc.vein(m, veins, "glow_veine_%d" % k, b, "+z", 0.5, h=2 * P, w=2 * P)
            k += 1
    for j, rb in enumerate(rootb):
        b = rb[min(2, len(rb) - 1)]
        nc.vein(m, veins, "glow_veine_%d" % k, b, "+y", 0.5, h=3 * P)
        k += 1
    # coulures sous les deux bras
    tips = []
    top_arm = [b for b in trunk if b.lo[0] > 0.3]
    for i, b in enumerate(top_arm):
        if i % 2:
            continue
        L = (0.5, 0.78, 0.42, 0.7, 0.56)[(i // 2) % 5]
        x = (b.lo[0] + b.hi[0]) / 2 + (P if i % 2 else -P)
        tips.append(nc.drip(m, drips, "glow_coulure_h%d" % i, (x, b.lo[1], (b.lo[2] + b.hi[2]) / 2), L))
    mid_arm = [b for b in mid if b.lo[0] > 0.2]
    for i, b in enumerate(mid_arm):
        if i % 2 == 0:
            continue
        L = (0.62, 0.4, 0.74, 0.48)[(i // 2) % 4]
        x = (b.lo[0] + b.hi[0]) / 2
        tips.append(nc.drip(m, drips, "glow_coulure_m%d" % i, (x, b.lo[1], (b.lo[2] + b.hi[2]) / 2 + P), L))
    tips.sort(key=lambda t: t[1])
    m.fx("fx_drip_0", tips[0])
    m.fx("fx_drip_1", tips[1] if len(tips) > 1 else tips[0])
    # cristaux au pied, pierres autour
    nc.crystal(m, crys, "cristal_a", (-0.98, 0.0, 0.74), 0.72, 0.28, lean=(-0.16, 0.04))
    nc.crystal(m, crys, "cristal_b", (-0.66, 0.0, 1.0), 0.32, 0.16, lean=(0.05, 0.05))
    for i, (c, s) in enumerate([((1.12, None, 0.5), (0.34, 0.22, 0.3)), ((-1.3, None, -0.62), (0.3, 0.18, 0.3)),
                                ((0.5, None, 1.0), (0.3, 0.16, 0.26)), ((0.92, None, -0.86), (0.34, 0.24, 0.3)),
                                ((-0.62, None, -0.98), (0.28, 0.16, 0.28)), ((-1.2, None, 0.3), (0.26, 0.14, 0.24))]):
        nc.rubble(m, r, "pierre_%d" % i, c, s, "block_moss" if i % 2 else "block")
    # details propres a chaque variante
    rng = random.Random(6)
    on = m.bone("only_necrotique_cristaux")
    nc.crystal(m, on, "eclat_a", (0.92, 0.0, -0.98), 0.34, 0.16, lean=(0.08, -0.06))
    nc.crystal(m, on, "eclat_b", (1.2, 0.0, 0.16), 0.26, 0.13, lean=(0.06, 0.02))
    os_ = m.bone("only_sang_coulures")
    for i, b in enumerate(trunk[1:-2:2]):
        key = ("+z", "-x", "+x", "+z")[i % 4]
        nc.streak(m, os_, "sang_tronc_%d" % i, b, key, 0.3 + 0.4 * rng.random(), 0.22 + 0.2 * rng.random(), drop=0.08)
    for j, rb in enumerate(rootb[:5]):
        nc.streak(m, os_, "sang_racine_%d" % j, rb[1], "+z" if j % 2 == 0 else "+x", 0.5, 0.1)
    oi = m.bone("only_impie_lierre")
    for i, b in enumerate([b for b in trunk if b.lo[0] > 0.2][::2] + [b for b in mid if b.lo[0] > 0.2][1::2]):
        nc.vine(m, "mousse_pend_%d" % i, ((b.lo[0] + b.hi[0]) / 2 + P, b.lo[1] + P, b.hi[2] + P / 2), 0.35 + 0.3 * rng.random(),
                "z", 1, bone=oi)
    for i, b in enumerate(trunk[::3]):
        nc.crust(m, oi, "mousse_dessus_%d" % i, b, "moss", th=P, cover=0.8, rng=rng)
    for j, rb in enumerate(rootb):
        nc.crust(m, oi, "mousse_racine_%d" % j, rb[1], "moss", th=P, cover=0.9, rng=rng)
    og = m.bone("only_spectral_givre")
    for i, b in enumerate([b for b in trunk if b.lo[1] > 2.2][::2]):
        nc.crust(m, og, "givre_%d" % i, b, "frost", th=P, cover=0.9, rng=rng)
    for i, b in enumerate([b for b in mid if b.lo[0] > -0.1][::2]):
        nc.crust(m, og, "givre_bras_%d" % i, b, "frost", th=P, cover=0.9, rng=rng)
        nc.icicle(m, og, "stalactite_%d" % i, ((b.lo[0] + b.hi[0]) / 2 - P, b.lo[1], b.lo[2] + P * 1.5), 0.18 + 0.1 * (i % 2))
    for j, rb in enumerate(rootb[:4]):
        nc.crust(m, og, "givre_racine_%d" % j, rb[2], "frost", th=P, cover=0.85, rng=rng)
    m.collide((-0.36, 0.0, -0.32, 0.32, 2.4, 0.32))
    return m


def main():
    m = build()
    return nc.finish(m, light=6, required=REQUIRED, sources=SOURCES, yaw=-28, pitch=22)


if __name__ == "__main__":
    main()
