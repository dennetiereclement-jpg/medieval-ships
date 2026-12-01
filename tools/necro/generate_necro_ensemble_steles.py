"""necro_ensemble_steles (1.37.0, groupe E) : ensemble de steles (case 18 de necro2.png).

Trois steles a cadre en relief dont le panneau en retrait est une plaque lumineuse (couleur de la variante) marquee
d'un symbole sombre (fleur, croix) : a gauche une stele haute au sommet ebreche, couverte de mousse et de lierre ;
puis une stele a arc ; une haute croix sur socle moussu (en retrait) ; a droite une stele a arc. Bougies devant,
petit cierge sur une tige de fer, etincelle flottante, ossements, herbes et pousses (plans decoupes).
~5 x 3 x 2 blocs. Os : pulse_0 (panneaux a symbole, etincelle) + fx_glint_0 / fx_glint_1, flicker_0..3 (flammes)
+ fx_flame_0..3 ; only_necrotique_runes, only_sang_coulures, only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_ensemble_steles.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_ensemble_steles"
REQUIRED = ("pulse_0", "fx_glint_0", "flicker_0", "flicker_1", "flicker_2", "flicker_3", "fx_flame_0", "fx_flame_1",
            "fx_flame_2", "fx_flame_3", "only_necrotique_runes", "only_sang_coulures", "only_impie_lichen",
            "only_spectral_givre")


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(18)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 181, [(-1.75, 0.15, 0.85, 0.65), (-0.55, 0.1, 0.75, 0.7), (0.5, -0.05, 0.75, 0.75),
                             (1.75, 0.15, 0.85, 0.65), (-1.0, 0.72, 0.85, 0.3), (1.0, 0.72, 0.85, 0.3)],
                    clods=14, pebbles=12, moss=8)
    # stele de gauche : haute, sommet ebreche, mousse et lierre
    s1 = ne.tombstone(m, r, "stele_g", -1.9, 0.02, 1.16, 1.96, d=0.34, base=0.18, rim=4 * P, recess=2.5 * P,
                      panel="glow_sym_fleur", panel_bone=pul, levels=3, archh=0.24, broken="d", mat="dark",
                      basemat="stone_moss", plaque=(0.46, 1.5))
    # sommet ebreche : blocs dentes de hauteurs inegales, mousse
    for i, (x0, x1, h) in enumerate(((-2.48, -2.22, 2.2), (-2.22, -1.98, 2.08), (-1.98, -1.72, 2.16), (-1.72, -1.5, 1.98))):
        m.box(r, "stele_g_dent_%d" % i, x0, 1.8, -0.13 + (0.02 if i % 2 else 0), x1, h, 0.17 - (0.02 if i % 2 else 0),
              {"all": "stone" if i % 2 else "block_moss", "-y": None})
    # stele a arc
    s2 = ne.tombstone(m, r, "stele_a", -0.72, 0.06, 1.06, 1.88, d=0.32, base=0.18, rim=4 * P, recess=2.5 * P,
                      panel="glow_sym_cross", panel_bone=pul, levels=5, archh=0.46, mat="dark", plaque=(0.42, 1.36))
    # croix en retrait sur socle moussu
    cr = ne.cross(m, r, "croix", 0.4, -0.2, 2.86, post=0.4, arm=1.24, armh=0.36, arm_y=2.24, d=0.36,
                  base=[(0.58, 0.42, 0.3), (0.44, 0.32, 0.34)], moss_h=0.66, mat="stone_clair")
    zf = cr["fut"].hi[2]
    m.box(r, "croix_fente", 0.4 - P, 1.98, zf - P / 4, 0.4 + P, 2.5, zf + P / 2, {"all": "dark", "-z": None})
    # stele de droite a arc
    s3 = ne.tombstone(m, r, "stele_d", 1.9, 0.04, 1.2, 1.86, d=0.34, base=0.2, rim=4 * P, recess=2.5 * P,
                      panel="glow_sym_cross", panel_bone=pul, levels=5, archh=0.5, mat="dark", plaque=(0.44, 1.32))
    # mousse et lierre sur la stele de gauche

    ne.vine_plane(m, "lierre_0", -2.38, 2.1, 0.2, 1.1, 0.24)
    ne.vine_plane(m, "lierre_1", -1.52, 1.92, 0.21, 0.7, 0.2)
    ne.vine_plane(m, "lierre_2", -2.5, 1.9, 0.0, 0.9, 0.26, axis="x")
    ne.vine_plane(m, "lierre_3", 0.4 - 0.14, 1.3, zf + 0.03, 0.62, 0.2)
    # bougies et cierge
    ne.candle(m, "bougie_0", -1.38, 0.6, 0.44, w=0.28, y0=top(-1.38, 0.6), k=0, drips=4)
    ne.candle(m, "bougie_1", 1.22, 0.58, 0.4, w=0.28, y0=top(1.22, 0.58), k=1, drips=4)
    ne.candle(m, "bougie_2", 1.66, 0.66, 0.3, w=0.24, y0=top(1.66, 0.66), k=2, drips=3)
    m.box(m.detail, "tige_cierge", 1.0 - P / 2, 0.0, -0.02 - P / 2, 1.0 + P / 2, 0.86, -0.02 + P / 2, "iron")
    m.box(m.detail, "coupelle_cierge", 0.95, 0.86, -0.07, 1.05, 0.9, 0.03, "iron")
    ne.candle(m, "cierge", 1.0, -0.02, 0.16, w=0.1, y0=0.9, k=3, drips=1, puddle=False, bone=m.detail)
    # etincelles flottantes, ossements
    m.plane(pul, "glow_cut_etincelle_0", "z", (1.42, 2.12, 0.1), (0.26, 0.26), "cut_spark", yaw=m.next_yaw())
    m.plane(pul, "glow_cut_etincelle_1", "z", (-1.1, 0.42, 0.75), (0.18, 0.18), "cut_spark", yaw=m.next_yaw())
    ne.bone_piece(m, m.detail, "os_0", (0.3, 0.72), L=0.46, d=0.08, y=top(0.3, 0.72))
    ne.bone_piece(m, m.detail, "os_1", (0.62, 0.6), L=0.3, d=0.07, y=top(0.62, 0.6))
    # herbes et pousses
    ne.tufts(m, "herbe", [(-2.55, 0.35), (-2.45, -0.25), (-1.05, 0.55), (-0.2, 0.62), (-0.05, -0.55), (0.95, 0.4),
                          (1.15, -0.55), (2.5, 0.4), (2.55, -0.2), (0.75, 0.8), (-1.6, 0.85), (2.1, 0.75)],
             rng, hr=(0.24, 0.46))
    ne.tufts(m, "pousse", [(-2.65, 0.05), (2.62, 0.1), (-0.1, 0.25)], rng, mats=("cut_weed",), hr=(0.4, 0.56))
    # details par variante
    fronts = [s1["mont_g"], s2["mont_d"], s3["mont_g"], s3["mont_d"], cr["fut"], s2["mont_g"]]
    tops = [s2["arc_4"], s3["arc_4"], cr["bras"], cr["base_0"], s1["socle_g"], s3["socle_d"]]
    ne.variant_marks(m, fronts, tops, 185, runes=3, streaks=5, crusts=4, slime=3, frost=4)
    m.fx("fx_glint_0", (1.42, 2.12, 0.1))
    m.fx("fx_glint_1", (-0.72, 0.9, 0.3))
    # colliders
    m.collide((-2.6, 0.0, -0.25, -1.2, 2.12, 0.33))
    m.collide((-1.35, 0.0, -0.22, -0.09, 1.88, 0.34))
    m.collide((-0.18, 0.0, -0.62, 0.98, 0.64, 0.22))
    m.collide((0.2, 0.64, -0.38, 0.6, 2.86, -0.02))
    m.collide((1.18, 0.0, -0.25, 2.62, 1.86, 0.35))
    return m


SOURCES = ({"box": ((-2.2, 0.48, 0.09), (-1.6, 1.56, 0.12)), "r": 0.7, "k": 0.9},
           {"box": ((-1.0, 0.42, 0.13), (-0.44, 1.36, 0.16)), "r": 0.7, "k": 0.9},
           {"box": ((1.6, 0.44, 0.11), (2.2, 1.32, 0.14)), "r": 0.7, "k": 0.9},
           {"p": (-1.38, 0.9, 0.6), "r": 0.7, "k": 0.7}, {"p": (1.22, 0.85, 0.58), "r": 0.7, "k": 0.7},
           {"p": (1.66, 0.75, 0.66), "r": 0.6, "k": 0.6})


def main():
    return ne.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=15,
                     icon_focus=((-0.6, 1.15, 0.0), 1.75))


if __name__ == "__main__":
    main()
