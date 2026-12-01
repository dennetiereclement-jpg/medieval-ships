"""necro_ensemble_tombes (1.37.0, groupe E) : ensemble de tombes (case 5 de necro2.png).

Trois pierres tombales differentes sur de la terre retournee basse : a gauche une tombe a arc (cadre en relief,
croix gravee) surmontee d'un petit feu follet ; au centre une grande croix sur un socle moussu a deux gradins, un
crane grave au croisement et une coulure lumineuse dessous ; a droite une tombe plus haute au crane grave. Ossements
au pied de la tombe de gauche, etincelle magique au sol a droite, herbes et pousses jaunes (plans decoupes).
~4 x 3 x 2 blocs. Os : flicker_0 (feu follet) + fx_flame_0, pulse_0 (coulure de la croix, etincelle) + fx_glint_0,
fx_smoke_0 / fx_smoke_1 (fumee spectrale occasionnelle) ; only_necrotique_runes, only_sang_coulures,
only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_ensemble_tombes.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_ensemble_tombes"
REQUIRED = ("flicker_0", "fx_flame_0", "pulse_0", "fx_glint_0", "fx_smoke_0", "only_necrotique_runes",
            "only_sang_coulures", "only_impie_lichen", "only_spectral_givre")


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(5)
    pul = m.bone("pulse_0")
    # terre retournee basse et irreguliere
    top = ne.ground(m, 51, [(-1.25, 0.15, 0.95, 0.62), (0.05, 0.0, 0.85, 0.72), (1.3, 0.12, 0.9, 0.6),
                            (-0.45, 0.62, 0.7, 0.3), (0.75, 0.6, 0.6, 0.3)], clods=12, pebbles=10, moss=6)
    # tombe de gauche : arc arrondi, cadre, croix gravee
    tg = ne.tombstone(m, r, "tombe_g", -1.36, 0.05, 1.08, 1.84, d=0.3, base=0.18, rim=3 * P, recess=1.5 * P,
                      panel="carved_cross", levels=5, archh=0.44, base_pad=(0.1, 0.12), mat="slab")
    # croix centrale sur socle moussu
    cr = ne.cross(m, r, "croix", 0.0, -0.18, 3.0, post=0.38, arm=1.2, armh=0.36, arm_y=2.34, d=0.34,
                  base=[(0.62, 0.42, 0.3), (0.44, 0.31, 0.38)], moss_h=0.62)
    fut = cr["fut"]
    zf = fut.hi[2]
    # croisement : bloc carre en saillie, crane grave ; coulure lumineuse dessous
    cb = m.box(r, "croix_crane", -0.25, 2.06, zf - 2 * P, 0.25, 2.6, zf + P, "stone")
    ne.skull_relief(m, r, pul, "croix_crane_relief", 0.0, 2.1, cb.hi[2], 0.42, d=0.07)
    m.box(pul, "glow_croix_coulure_a", -P, 1.9, zf - P / 4, P, 2.07, zf + 0.75 * P, "glow_soft")
    m.box(pul, "glow_croix_coulure_b", -P / 2, 1.76, zf - P / 4, P / 2, 1.92, zf + 0.5 * P, "glow_soft")
    # tombe de droite : plus haute, crane grave
    td = ne.tombstone(m, r, "tombe_d", 1.34, 0.02, 1.14, 2.12, d=0.32, base=0.2, rim=3 * P, recess=2 * P,
                      panel=None, levels=5, archh=0.46, base_pad=(0.12, 0.12), mat="slab")
    # crane sculpte en relief (orbites creuses lumineuses) dans le panneau
    ne.skull_relief(m, r, pul, "tombe_d_crane", 1.34, 0.84, td["corps"].hi[2], 0.66, d=0.1)
    # usure : eclats tombes au pied, mousse au bas des tombes
    m.box(m.detail, "eclat_0", -0.78, 0.0, 0.32, -0.6, 0.12, 0.48, "block")
    m.box(m.detail, "eclat_1", 2.1, 0.0, -0.3, 2.26, 0.1, -0.12, "block_sombre")
    # feu follet sur la tombe de gauche
    m.box(r, "meche_follet", -1.36 - P / 2, 1.84, 0.05 - P / 2, -1.36 + P / 2, 1.84 + 2 * P, 0.05 + P / 2, "iron")
    ne.wisp(m, "feu_follet", -1.36, 1.84 + P, 0.05, 0, size=0.7)
    # ossements au pied de la tombe de gauche, etincelle au sol a droite
    y0 = top(-0.8, 0.62)
    ne.bone_piece(m, m.detail, "os_0", (-0.86, 0.62), L=0.42, d=0.08, y=y0)
    ne.bone_piece(m, m.detail, "os_1", (-0.62, 0.52), L=0.34, d=0.07, y=top(-0.62, 0.52))
    ne.bone_piece(m, m.detail, "os_2", (-1.24, 0.72), L=0.3, d=0.07, y=top(-1.24, 0.72))
    ne.skull(m, m.detail, "crane_sol", (-0.98, top(-0.98, 0.5) - P / 2, 0.47), s=0.24, yaw=24.0)
    yg = top(0.95, 0.66)
    m.plane(pul, "glow_cut_etincelle", "z", (0.95, yg + 0.2, 0.66), (0.42, 0.42), "cut_spark", yaw=-30)
    m.box(pul, "glow_etincelle_coeur", 0.95 - P, yg, 0.66 - P, 0.95 + P, yg + 2 * P, 0.66 + P, "glow_soft")
    # mousse et lierre : sur les tombes, la croix, les socles
    ne.vine_plane(m, "lierre_0", -1.86, 1.62, 0.21, 0.9, 0.22)
    ne.vine_plane(m, "lierre_1", -1.9 - 0.02, 1.5, 0.05, 0.75, 0.22, axis="x")
    ne.vine_plane(m, "lierre_2", 1.86, 1.86, 0.19, 1.0, 0.22)
    ne.vine_plane(m, "lierre_3", 1.91 + 0.02, 1.7, 0.02, 0.9, 0.24, axis="x")
    ne.vine_plane(m, "lierre_4", -0.2, 2.16, -0.01 + 0.02, 0.9, 0.2)
    ne.vine_plane(m, "lierre_5", 0.21, 1.7, -0.01 + 0.025, 0.7, 0.18)
    m.box(r, "mousse_tg", -1.75, 1.56, -0.12, -1.3, 1.64, 0.22, "moss")
    m.box(r, "mousse_td", 1.42, 1.82, -0.14, 1.85, 1.9, 0.2, "moss")
    m.box(r, "mousse_bras", 0.24, 2.52, -0.33, 0.6, 2.56, -0.03, "moss")
    # herbes et pousses
    ne.tufts(m, "herbe", [(-2.0, 0.2), (-1.85, 0.55), (-0.75, 0.15), (-0.55, 0.65), (0.55, 0.32), (0.62, -0.42),
                          (0.75, 0.62), (1.95, 0.42), (2.05, -0.05), (1.65, 0.62), (-0.35, -0.55), (0.3, 0.7)],
             rng, hr=(0.24, 0.5))
    ne.tufts(m, "pousse", [(2.15, 0.25), (-2.05, -0.2), (0.48, 0.05)], rng, mats=("cut_weed",), hr=(0.42, 0.6))
    # details par variante
    fronts = [tg["mont_g"], td["mont_d"], fut, tg["mont_d"], td["mont_g"], cr["base_1"]]
    tops = [tg["arc_4"], td["arc_4"], cr["bras"], cr["base_0"], tg["socle_d"], td["socle_g"]]
    ne.variant_marks(m, fronts, tops, 55, runes=2, streaks=5, crusts=4, slime=3, frost=4)
    m.fx("fx_glint_0", (0.95, 0.3, 0.68))
    m.fx("fx_smoke_0", (-1.36, 0.25, 0.45))
    m.fx("fx_smoke_1", (1.34, 0.3, 0.48))
    # colliders : chaque pierre tombale, le socle et la croix
    m.collide((-1.98, 0.0, -0.2, -0.74, 1.84, 0.34))
    m.collide((-0.6, 0.0, -0.58, 0.6, 0.68, 0.22))
    m.collide((-0.58, 0.68, -0.35, 0.58, 3.0, -0.01))
    m.collide((0.65, 0.0, -0.24, 2.03, 2.12, 0.32))
    return m


SOURCES = ({"p": (-1.36, 2.0, 0.05), "r": 0.75, "k": 0.9},
           {"box": ((-0.06, 1.76, 0.0), (0.06, 2.07, 0.02)), "r": 0.5, "k": 0.6},
           {"p": (0.95, 0.22, 0.68), "r": 0.6, "k": 0.7})


def main():
    return ne.finish(build(), light=5, required=REQUIRED, sources=SOURCES, yaw=-18, pitch=16,
                     icon_focus=((0.35, 1.45, 0.0), 1.75))


if __name__ == "__main__":
    main()
