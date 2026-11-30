"""necro_statue (1.36.0, groupe C) : statue encapuchonnee de pierre contaminee (case 17 de necro.png).

Socle a deux degres ebreche, robe a plis, epaules et manches croisees sur un medaillon, capuche au visage
d'ombre ; mousse / sang / lierre / givre selon la variante (texture robe + lianes), un cristal au pied.
~1.4 x 2.7 x 1.25 blocs. Os : pulse_0 (cristal, coulee lumineuse), fx_soul_0 (ame discrete dans la capuche) ;
only_necrotique_runes (runes du socle), only_sang_coulures (coulees de sang sur la robe, flaque), only_impie_lierre
(lierre qui couvre la statue), only_spectral_givre (givre sur la capuche et les epaules, stalactites).
Lumiere cuite : reflet du cristal sur le socle et le bas de la robe.
    python3 tools/necro/generate_necro_statue.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_statue"
REQUIRED = ("pulse_0", "fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_lierre", "only_spectral_givre")
SOURCES = ({"box": ((0.38, 0.18, 0.38), (0.62, 0.56, 0.64)), "r": 1.0, "k": 1.1},
           {"box": ((0.41, 0.62, 0.04), (0.46, 1.42, 0.12)), "r": 0.4, "k": 0.5})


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
    for i, (x, y, L) in enumerate(((-0.3, 1.36, 0.7), (0.36, 1.04, 0.5))):
        nc.vine(m, "liane_av_%d" % i, (x, y, 0.42 + (P if i % 2 else 0.5 * P)), L, "z", 1)
    nc.vine(m, "liane_g_0", (-0.43 - 0.5 * P, 1.36, 0.1), 0.8, "x", -1)
    # details propres a chaque variante
    rng = random.Random(17)
    on = m.bone("only_necrotique_runes")
    socle = {b.name: b for b in m.boxes}
    nc.rune(m, on, "rune_socle_g", socle["socle_g"], "+z", 0.5, s=0.09)
    nc.rune(m, on, "rune_socle_d", socle["socle_d"], "+z", 0.35, s=0.08)
    nc.rune(m, on, "rune_cape", socle["cape"], "+z", 0.8, s=0.08)
    nc.rune(m, on, "rune_cote", socle["robe"], "-x", 0.5, y=0.9, s=0.12)
    os_ = m.bone("only_sang_coulures")
    robe = {b.name: b for b in m.boxes}
    for i, (nm, key, fr, L) in enumerate((("cape", "+z", 0.18, 0.2), ("cape", "+z", 0.8, 0.18), ("robe", "+z", 0.55, 0.8),
                                          ("robe", "+z", 0.12, 0.6), ("robe", "-x", 0.4, 0.7), ("robe", "+x", 0.7, 0.9),
                                          ("capuche_toit", "+z", 0.3, 0.14), ("epaules", "-x", 0.5, 0.2))):
        nc.streak(m, os_, "sang_%d" % i, robe[nm], key, fr, L, w=2 * P, drop=0.06 if i % 3 == 0 else 0)
    m.box(os_, "flaque", -0.34, 0.32, 0.36, 0.2, 0.34, 0.5, "blood")
    oi = m.bone("only_impie_lierre")
    for i, (x, y, L) in enumerate(((-0.1, 1.8, 1.0), (0.26, 1.7, 0.6), (-0.36, 1.12, 0.6), (0.16, 1.1, 0.7), (-0.2, 2.52, 0.6))):
        nc.vine(m, "lierre_av_%d" % i, (x, y, 0.47 + (0.5 * P if i % 2 else P)), L, "z", 1, bone=oi)
    for i, (z, y, L) in enumerate(((0.1, 1.8, 1.1), (-0.2, 1.4, 0.9))):
        nc.vine(m, "lierre_g_%d" % i, (-0.48 - (P if i else 0.5 * P), y, z), L, "x", -1, bone=oi)
    nc.vine(m, "lierre_d_0", (0.48 + 0.5 * P, 1.62, -0.1), 1.0, "x", 1, bone=oi)
    for nm in ("capuche_toit", "epaules", "cape", "degre"):
        nc.crust(m, oi, "mousse_" + nm, robe[nm], "moss", th=P, cover=0.7, rng=rng)
    og = m.bone("only_spectral_givre")
    for nm in ("capuche_toit", "capuche_pointe", "epaules", "cape", "manche_g", "manche_d", "degre"):
        nc.crust(m, og, "givre_" + nm, robe[nm], "frost", th=P, cover=0.92, rng=rng)
    for i, x in enumerate((-0.5, -0.1, 0.24, 0.46)):
        nc.icicle(m, og, "stalactite_cape_%d" % i, (x, 1.38, 0.4), 0.12 + 0.06 * (i % 2))
    for i, x in enumerate((-0.4, 0.38)):
        nc.icicle(m, og, "stalactite_manche_%d" % i, (x, 1.04, 0.3), 0.14)
    m.fx("fx_soul_0", (0.0, 2.08, 0.26))
    m.collide((-0.72, 0.0, -0.62, 0.72, 0.32, 0.64))
    m.collide((-0.5, 0.32, -0.4, 0.5, 2.6, 0.45))
    return m


def main():
    return nc.finish(build(), light=3, required=REQUIRED, sources=SOURCES, yaw=-24, pitch=14)


if __name__ == "__main__":
    main()
