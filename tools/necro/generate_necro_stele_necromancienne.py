"""necro_stele_necromancienne (1.37.0, groupe E) : stele necromancienne (case 9 de necro2.png).

Grande stele a arc en plein cintre : socle a deux gradins, piliers de blocs, impostes, voussoirs en escalier et clef
de voute, panneau en retrait rempli d'energie lumineuse (couleur de la variante, sombre en haut, claire en bas) ou
se detache un crane sculpte dans la pierre claire. De part et d'autre : deux petites croix sur socle (rune
lumineuse au croisement) et deux grosses bougies devant. Mousse et lierre sur l'arc, terre retournee basse.
~4 x 2.5 x 1.5 blocs. Os : pulse_0 (panneau d'energie, runes des croix) + fx_glint_0 / fx_glint_1, flicker_0 /
flicker_1 (flammes des bougies) + fx_flame_0 / fx_flame_1 ; only_necrotique_runes, only_sang_coulures,
only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_stele_necromancienne.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_stele_necromancienne"
REQUIRED = ("pulse_0", "fx_glint_0", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1", "only_necrotique_runes",
            "only_sang_coulures", "only_impie_lichen", "only_spectral_givre")
RO, RI = 0.86, 0.45          # rayons exterieur / interieur de l'arc
YS = 1.5                     # naissance de l'arc
ZB, ZF = -0.26, 0.28         # dos / face avant des piliers et de l'arc
ZP = 0.06                    # fond du panneau en retrait


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(9)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 91, [(0.0, 0.15, 1.3, 0.75), (-1.45, 0.1, 0.55, 0.5), (1.45, 0.1, 0.55, 0.5),
                            (-0.6, 0.72, 0.7, 0.28), (0.7, 0.72, 0.7, 0.26)], clods=10, pebbles=12, moss=6)
    # socle a deux gradins
    b0 = m.box(r, "socle_0", -1.0, 0.0, -0.44, 1.0, 0.15, 0.48, "stone_moss")
    b1 = m.box(r, "socle_1", -0.9, 0.15, -0.36, 0.9, 0.3, 0.38, "stone")
    # piliers, fond du panneau, seuil
    pg = m.box(r, "pilier_g", -RO, 0.3, ZB, -RI, YS, ZF, {"all": "stone", "-y": None})
    pd = m.box(r, "pilier_d", RI, 0.3, ZB, RO, YS, ZF, {"all": "stone", "-y": None})
    m.box(r, "fond", -RI, 0.3, ZB, RI, YS, ZP, {"all": "dark", "-y": None})
    m.box(r, "seuil", -RI, 0.3, ZP, RI, 0.42, ZF - P, {"all": "block", "-y": None})
    # impostes (blocs en saillie a la naissance de l'arc)
    m.box(r, "imposte_g", -RO - 0.06, YS - 0.12, ZB - 0.02, -RI + 0.04, YS + 0.04, ZF + 0.04, "block")
    m.box(r, "imposte_d", RI - 0.04, YS - 0.12, ZB - 0.02, RO + 0.06, YS + 0.04, ZF + 0.04, "block")
    # arc en escalier : voussoirs a gauche / a droite, fond et panneau lumineux au milieu
    n = 7
    dy = RO / n
    glow_top = YS
    for k in range(n):
        y0, y1 = YS + 0.04 + k * dy, YS + 0.04 + (k + 1) * dy
        t = (k + 0.5) * dy
        ho = ne.snap(math.sqrt(max(0.0, RO ** 2 - t ** 2)), P / 2)
        hi_ = ne.snap(math.sqrt(max(0.0, RI ** 2 - t ** 2)), P / 2) if t < RI else 0.0
        ho = max(ho, hi_ + 2 * P)
        mat = "block" if k % 2 else "stone"
        if hi_ > 1.5 * P:
            m.box(r, "voussoir_g%d" % k, -ho, y0, ZB, -hi_, y1, ZF, {"all": mat, "-y": None})
            m.box(r, "voussoir_d%d" % k, hi_, y0, ZB, ho, y1, ZF, {"all": mat, "-y": None})
            m.box(r, "fond_arc%d" % k, -hi_, y0, ZB, hi_, y1, ZP, {"all": "dark", "-y": None})
            m.box(pul, "glow_energie_arc%d" % k, -hi_, y0, ZP - P / 4, hi_, y1, ZP + P / 2, {"all": "glow_energy_t", "-z": None})
            glow_top = y1
        else:
            m.box(r, "voussoir_%d" % k, -ho, y0, ZB, ho, y1, ZF, {"all": mat, "-y": None})
    # sous l'arc (entre impostes) : bande du fond et du panneau
    m.box(r, "fond_naissance", -RI, YS, ZB, RI, YS + 0.04, ZP, {"all": "dark", "-y": None})
    # clef de voute
    m.box(r, "clef", -0.16, YS + RO - 0.1, ZB - 0.03, 0.16, YS + RO + 0.16, ZF + 0.05, "block_moss")
    # panneau d'energie (pulse_0) entre les piliers
    m.box(pul, "glow_energie", -RI, 0.42, ZP - P / 4, RI, YS + 0.04, ZP + P / 2, {"all": "glow_energy_t", "-z": None})
    # crane sculpte en relief sur l'energie
    zc = ZP + P / 2
    m.box(r, "crane_voute", -0.31, 1.0, zc - P / 2, 0.31, 1.5, zc + 0.12, {"all": "stone_clair", "+z": "skull_relief"})
    m.box(r, "crane_dessus", -0.24, 1.5, zc - P / 2, 0.24, 1.58, zc + 0.09, "stone_clair")
    m.box(r, "crane_machoire", -0.2, 0.8, zc - P / 2, 0.2, 1.0, zc + 0.09, {"all": "stone_clair", "+z": "teeth"})
    m.box(r, "crane_pommette_g", -0.34, 0.98, zc - P / 2, -0.2, 1.1, zc + 0.08, "stone_clair")
    m.box(r, "crane_pommette_d", 0.2, 0.98, zc - P / 2, 0.34, 1.1, zc + 0.08, "stone_clair")
    # petites croix sur socle, rune au croisement
    crs = []
    for i, x in enumerate((-1.45, 1.45)):
        c = ne.cross(m, r, "croix_%d" % i, x, 0.02, 1.34, post=0.2, arm=0.62, armh=0.18, arm_y=1.02, d=0.18,
                     base=[(0.33, 0.27, 0.17), (0.25, 0.2, 0.2)], mat="stone_clair")
        zf = c["fut"].hi[2]
        m.box(pul, "glow_rune_croix_%d" % i, x - P, 0.96, zf - P / 4, x + P, 1.08, zf + P / 2, "glow_rune")
        crs.append(c)
    # bougies devant le socle
    ne.candle(m, "bougie_g", -0.98, 0.64, 0.42, w=0.26, y0=top(-0.98, 0.64), k=0, drips=4)
    ne.candle(m, "bougie_d", 1.0, 0.62, 0.38, w=0.26, y0=top(1.0, 0.62), k=1, drips=4)
    # mousse et lierre sur l'arc
    m.box(r, "mousse_arc_0", -0.72, YS + 0.35, ZF - 0.12, -0.5, YS + 0.47, ZF + P / 2, "moss")
    m.box(r, "mousse_arc_1", 0.36, YS + 0.62, ZB + 0.1, 0.56, YS + 0.7, ZF + P / 2, "moss")
    ne.vine_plane(m, "lierre_0", -0.5, YS + 0.5, ZF + 0.02, 0.62, 0.18)
    ne.vine_plane(m, "lierre_1", 0.56, YS + 0.66, ZF + 0.03, 0.8, 0.2)
    ne.vine_plane(m, "lierre_2", -RO - 0.02, YS + 0.3, 0.05, 0.7, 0.24, axis="x")
    # herbes, pousses, fleur lumineuse
    ne.tufts(m, "herbe", [(-1.9, 0.3), (-1.75, -0.25), (-1.15, 0.55), (-0.55, 0.62), (0.5, 0.66), (1.2, 0.5),
                          (1.85, 0.25), (1.9, -0.3), (0.0, 0.7), (-1.2, -0.4)], rng, hr=(0.22, 0.42))
    ne.tufts(m, "pousse", [(-2.0, 0.0), (1.98, 0.05)], rng, mats=("cut_weed",), hr=(0.42, 0.55))
    ne.tuft(m, "fleur_0", 1.72, 0.45, 0.32, 0.34, "cut_flower", top(1.72, 0.45), bone=pul, glow=True)
    # details par variante
    fronts = [pg, pd, crs[0]["fut"], crs[1]["fut"], b1]
    tops = [b0, crs[0]["bras"], crs[1]["bras"], crs[0]["base_0"], crs[1]["base_0"]]
    ne.variant_marks(m, fronts, tops, 95, runes=3, streaks=5, crusts=4, slime=3, frost=4)
    m.fx("fx_glint_0", (-0.2, 0.7, 0.2))
    m.fx("fx_glint_1", (0.25, 1.9, 0.2))
    # colliders : socle, stele, croix
    m.collide((-1.0, 0.0, -0.44, 1.0, 0.3, 0.48))
    m.collide((-0.92, 0.3, -0.29, 0.92, 2.52, 0.33))
    for x in (-1.45, 1.45):
        m.collide((x - 0.31, 0.0, -0.24, x + 0.31, 1.34, 0.28))
    return m


SOURCES = ({"box": ((-0.45, 0.42, 0.06), (0.45, 1.9, 0.09)), "r": 0.9, "k": 1.1},
           {"p": (-0.98, 1.2, 0.64), "r": 0.8, "k": 0.8}, {"p": (1.0, 1.15, 0.62), "r": 0.8, "k": 0.8})


def main():
    return ne.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=14)


if __name__ == "__main__":
    main()
