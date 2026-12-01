"""necro_groupement_tombes (1.37.0, groupe E) : groupement de tombes (case 10 de necro2.png).

Quatre monuments sur de la terre retournee basse et moussue : a gauche une large tombe a arc au crane grave, au
centre (en retrait) une haute croix au fut moussu sur un socle a deux gradins, devant a droite une petite tombe a
la fleur gravee, a droite (en retrait) une tombe plus haute, elle aussi gravee. Fleurs lumineuses, etincelles
flottantes de la couleur de la variante, ossements, herbes et pousses (plans decoupes).
~4.5 x 3 x 2.5 blocs. Os : pulse_0 (fleurs et etincelles) + fx_glint_0..2, fx_smoke_0 / fx_smoke_1 (fumee
spectrale occasionnelle) ; only_necrotique_runes, only_sang_coulures, only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_groupement_tombes.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_groupement_tombes"
REQUIRED = ("pulse_0", "fx_glint_0", "fx_smoke_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_lichen",
            "only_spectral_givre")


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(10)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 101, [(-1.55, 0.2, 0.95, 0.7), (-0.2, 0.05, 0.85, 0.85), (1.05, 0.25, 0.75, 0.62),
                             (1.75, -0.2, 0.7, 0.6), (-0.6, 0.78, 0.8, 0.32), (0.6, 0.85, 0.7, 0.28)],
                    clods=14, pebbles=12, moss=9)
    # tombe de gauche : large, crane grave
    ta = ne.tombstone(m, r, "tombe_a", -1.6, 0.12, 1.22, 1.86, d=0.32, base=0.18, rim=3 * P, recess=2 * P,
                      panel=None, levels=5, archh=0.52, base_pad=(0.12, 0.12), mat="slab")
    # crane sculpte en relief (orbites creuses lumineuses)
    ne.skull_relief(m, r, pul, "tombe_a_crane", -1.6, 0.66, ta["corps"].hi[2], 0.72, d=0.1)
    # croix centrale en retrait, fut moussu
    cr = ne.cross(m, r, "croix", 0.02, -0.5, 2.92, post=0.36, arm=1.02, armh=0.32, arm_y=2.3, d=0.34,
                  base=[(0.52, 0.38, 0.24), (0.38, 0.29, 0.3)], moss_h=0.72, mat="stone_clair")
    zf = cr["fut"].hi[2]
    m.box(r, "croix_fente", -P, 2.12, zf - P / 4, P, 2.48, zf + P / 2, {"all": "dark", "-z": None})
    # petite tombe devant, fleur gravee
    tb = ne.tombstone(m, r, "tombe_b", 0.82, 0.3, 0.94, 1.62, d=0.3, base=0.16, rim=2.5 * P, recess=2 * P,
                      panel="carved_fleur", levels=4, archh=0.42, base_pad=(0.1, 0.12), mat="slab")
    # tombe de droite en retrait, plus haute, fleur gravee
    tc = ne.tombstone(m, r, "tombe_c", 1.86, -0.3, 0.94, 1.94, d=0.3, base=0.2, rim=2.5 * P, recess=2 * P,
                      panel="carved_fleur", levels=4, archh=0.42, base_pad=(0.1, 0.12), mat="slab")
    # eclats et pierres tombees
    m.box(m.detail, "eclat_0", -0.82, 0.0, 0.5, -0.64, 0.12, 0.66, "block")
    m.box(m.detail, "eclat_1", 2.4, 0.0, 0.05, 2.56, 0.1, 0.24, "block_sombre")
    m.box(m.detail, "eclat_2", 0.28, 0.0, 0.72, 0.42, 0.09, 0.86, "block_sombre")
    # ossements devant la tombe de gauche
    ne.skull(m, m.detail, "crane_sol", (-1.12, top(-1.12, 0.72) - P / 2, 0.72), s=0.22, yaw=-28.0)
    ne.bone_piece(m, m.detail, "os_0", (-0.8, 0.86), L=0.5, d=0.09, y=top(-0.8, 0.86))
    ne.bone_piece(m, m.detail, "os_1", (-1.42, 0.82), L=0.3, d=0.07, y=top(-1.42, 0.82))
    # fleurs lumineuses et etincelles flottantes (pulse_0)
    for i, (x, z, h) in enumerate(((-0.62, 0.52, 0.3), (0.2, 0.62, 0.26), (1.4, 0.48, 0.28), (-0.8, -0.25, 0.32),
                                   (2.3, 0.3, 0.24))):
        ne.tuft(m, "fleur_%d" % i, x, z, h, h * 1.1, "cut_flower", top(x, z), bone=pul, glow=True)
    for i, (x, y, z, s) in enumerate(((-0.56, 1.72, -0.05, 0.22), (-0.48, 1.36, 0.0, 0.16), (2.36, 1.08, 0.05, 0.2))):
        m.plane(pul, "glow_cut_etincelle_%d" % i, "z", (x, y, z), (s, s), "cut_spark", yaw=m.next_yaw())
        m.fx("fx_glint_%d" % i, (x, y, z))
    # mousse et lierre
    ne.vine_plane(m, "lierre_0", -2.15, 1.56, 0.3, 0.95, 0.24)
    ne.vine_plane(m, "lierre_1", -2.23, 1.5, 0.1, 0.8, 0.22, axis="x")
    ne.vine_plane(m, "lierre_2", 0.42, 1.36, 0.47, 0.8, 0.2)
    ne.vine_plane(m, "lierre_3", 2.29, 1.62, -0.13, 0.9, 0.2)
    ne.vine_plane(m, "lierre_4", -0.17, 2.1, -0.31, 1.1, 0.18)
    ne.vine_plane(m, "lierre_5", 0.2, 1.76, -0.305, 0.66, 0.16)
    m.box(r, "mousse_ta", -2.0, 1.6, -0.06, -1.62, 1.68, 0.3, "moss")
    m.box(r, "mousse_tc", 1.6, 1.74, -0.47, 1.98, 1.82, -0.13, "moss")
    # herbes et pousses
    ne.tufts(m, "herbe", [(-2.25, 0.3), (-2.1, 0.75), (-0.95, 0.4), (-0.35, 0.55), (-0.45, -0.75), (0.45, -0.6),
                          (0.3, 0.3), (1.35, 0.1), (1.3, 0.75), (2.35, -0.35), (2.45, 0.55), (-1.95, -0.3),
                          (0.95, -0.55)], rng, hr=(0.24, 0.48))
    ne.tufts(m, "pousse", [(-2.3, -0.05), (2.5, 0.15), (-0.3, 0.1), (0.55, 0.85)], rng, mats=("cut_weed",),
             hr=(0.4, 0.58))
    # details par variante
    fronts = [ta["mont_g"], ta["mont_d"], tb["mont_d"], tc["mont_g"], cr["fut"], tc["mont_d"]]
    tops = [ta["arc_4"], tb["arc_3"], tc["arc_3"], cr["bras"], ta["socle_d"], cr["base_0"]]
    ne.variant_marks(m, fronts, tops, 105, runes=3, streaks=5, crusts=4, slime=3, frost=4)
    m.fx("fx_smoke_0", (-1.6, 0.3, 0.5))
    m.fx("fx_smoke_1", (0.82, 0.25, 0.65))
    # colliders
    m.collide((-2.33, 0.0, -0.16, -0.87, 1.86, 0.4))
    m.collide((-0.5, 0.0, -0.88, 0.54, 0.54, -0.12))
    m.collide((-0.5, 0.54, -0.67, 0.54, 2.92, -0.33))
    m.collide((0.25, 0.0, 0.03, 1.39, 1.62, 0.57))
    m.collide((1.29, 0.0, -0.57, 2.43, 1.94, -0.03))
    return m


SOURCES = ({"p": (-0.62, 0.3, 0.52), "r": 0.6, "k": 0.6}, {"p": (0.2, 0.3, 0.62), "r": 0.6, "k": 0.6},
           {"p": (1.4, 0.3, 0.48), "r": 0.6, "k": 0.6}, {"p": (-0.8, 0.3, -0.25), "r": 0.6, "k": 0.6},
           {"p": (-0.52, 1.6, 0.0), "r": 0.6, "k": 0.5}, {"p": (2.36, 1.08, 0.05), "r": 0.6, "k": 0.5})


def main():
    return ne.finish(build(), light=4, required=REQUIRED, sources=SOURCES, yaw=-16, pitch=16,
                     icon_focus=((-0.85, 1.15, 0.0), 1.55))


if __name__ == "__main__":
    main()
