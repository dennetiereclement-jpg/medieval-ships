"""necro_statue (1.36.0, groupe C) : statue encapuchonnee de pierre contaminee (case 17 de necro.png).

Socle a deux degres ebreche, robe a plis, epaules et manches croisees sur un medaillon, capuche au visage
d'ombre ; mousse / sang / lierre / givre selon la variante (texture robe + lianes), un cristal au pied.
~1.4 x 2.7 x 1.25 blocs. Os : pulse_0 (cristal, coulee lumineuse), fx_soul_0 (ame discrete dans la capuche).
    python3 tools/necro/generate_necro_statue.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_statue"
REQUIRED = ("pulse_0", "fx_soul_0")


def build():
    m = nc.Model(NAME)
    r = m.root
    glow = m.bone("pulse_0")
    # socle : dalle basse en pierres taillees, degre superieur, eclats
    m.box(r, "socle_g", -0.72, 0.0, -0.62, -0.02, 0.2, 0.64, "block")
    m.box(r, "socle_d", 0.0, 0.0, -0.6, 0.72, 0.18, 0.62, "block")
    m.box(r, "degre", -0.56, 0.18, -0.48, 0.56, 0.32, 0.5, "block_moss")
    m.box(r, "eclat_0", 0.5, 0.0, 0.5, 0.78, 0.12, 0.76, "block")
    m.box(r, "eclat_1", -0.84, 0.0, -0.3, -0.62, 0.1, -0.06, "block")
    # robe : evasement du bas, corps, plis
    m.box(r, "robe_bas", -0.47, 0.32, -0.4, 0.47, 0.62, 0.4, "robe")
    m.box(r, "robe", -0.42, 0.32, -0.35, 0.42, 1.5, 0.35, "robe")
    for i, x in enumerate((-0.27, -0.06, 0.16, 0.33)):
        m.box(r, "pli_%d" % i, x - P * 1.5, 0.36, 0.34, x + P * 1.5, 1.18 - 0.06 * (i % 2), 0.42, "robe")
    for i, x in enumerate((-0.2, 0.2)):
        m.box(r, "pli_dos_%d" % i, x - P * 1.5, 0.4, -0.42, x + P * 1.5, 1.4, -0.34, "robe")
    # epaules, manches croisees, mains et medaillon
    m.box(r, "epaules", -0.46, 1.62, -0.36, 0.46, 1.84, 0.36, "robe")
    m.box(r, "cape", -0.58, 1.38, -0.4, 0.58, 1.64, 0.46, "robe")
    m.box(r, "manche_g", -0.56, 1.04, -0.16, -0.12, 1.4, 0.4, "robe")
    m.box(r, "manche_d", 0.12, 1.04, -0.16, 0.56, 1.4, 0.4, "robe")
    m.box(r, "echarpe", -0.36, 1.2, 0.44, -0.24, 1.86, 0.5, "block")
    m.box(r, "mains", -0.14, 1.16, 0.3, 0.14, 1.4, 0.5, "block")
    m.box(r, "chaine_med", -P / 2, 0.98, 0.42, P / 2, 1.16, 0.46, "iron")
    m.box(r, "medaillon", -0.06, 0.88, 0.4, 0.06, 1.0, 0.48, "block")
    # capuche : toit, joues, fond, visage d'ombre en retrait, pointe
    m.box(r, "capuche_toit", -0.34, 2.3, -0.32, 0.34, 2.54, 0.38, "robe")
    m.box(r, "capuche_g", -0.34, 1.8, -0.32, -0.21, 2.3, 0.38, "robe")
    m.box(r, "capuche_d", 0.21, 1.8, -0.32, 0.34, 2.3, 0.38, "robe")
    m.box(r, "capuche_fond", -0.21, 1.8, -0.32, 0.21, 2.3, -0.02, "robe")
    m.box(r, "visage", -0.21, 1.82, -0.02, 0.21, 2.3, 0.22, "void")
    m.box(r, "capuche_pointe", -0.16, 2.54, -0.3, 0.16, 2.66, 0.08, "robe")
    m.box(r, "col", -0.36, 1.78, -0.3, 0.36, 1.9, 0.4, "robe")
    # coulee lumineuse sur le flanc droit, cristal au pied
    m.box(glow, "glow_coulee_a", 0.41, 0.82, 0.04, 0.45, 1.42, 0.12, "glow")
    m.box(glow, "glow_coulee_b", 0.42, 0.62, 0.06, 0.45, 0.86, 0.1, "glow")
    nc.crystal(m, glow, "cristal", (0.5, 0.18, 0.5), 0.34, 0.18, lean=(0.05, 0.03))
    nc.crystal(m, glow, "cristal_p", (0.32, 0.32, 0.6), 0.14, 0.1, lean=(-0.02, 0.02))
    # lianes (os detail)
    for i, (x, y, L) in enumerate(((-0.3, 1.8, 0.9), (-0.12, 1.36, 0.7), (0.26, 1.7, 0.56), (0.36, 1.14, 0.62))):
        nc.vine(m, "liane_av_%d" % i, (x, y, 0.42 + (P if i % 2 else 0.5 * P)), L, "z", 1)
    for i, (z, y, L) in enumerate(((0.1, 1.8, 1.0), (-0.18, 1.5, 0.8))):
        nc.vine(m, "liane_g_%d" % i, (-0.43 - (P if i else 0.5 * P), y, z), L, "x", -1)
    nc.vine(m, "liane_capuche", (0.1, 2.56, 0.39), 0.5, "z", 1)
    m.fx("fx_soul_0", (0.0, 2.08, 0.26))
    m.collide((-0.72, 0.0, -0.62, 0.72, 0.32, 0.64))
    m.collide((-0.5, 0.32, -0.4, 0.5, 2.6, 0.45))
    return m


def main():
    return nc.finish(build(), light=3, required=REQUIRED, yaw=-24, pitch=14)


if __name__ == "__main__":
    main()
