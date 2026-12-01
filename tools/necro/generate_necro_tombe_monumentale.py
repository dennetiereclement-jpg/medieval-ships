"""necro_tombe_monumentale (1.37.0, groupe E) : tombe monumentale (case 20 de necro2.png).

Grand tombeau de pierre en blocs sur une plinthe, couvercle debordant a deux niveaux portant un squelette sculpte en
relief (crane, colonne, cotes, bras, bassin, jambes) ; a l'arriere droit une stele de tete d'ou s'eleve une croix.
Lierre et mousse sur la face avant, deux grosses bougies sur de petits socles, un cierge sur une tige de fer a
flamme surnaturelle, terre retournee basse et herbes (plans decoupes).
~4.2 x 2.7 x 2 blocs. Os : flicker_0..2 (flammes) + fx_flame_0..2, fx_soul_0 / fx_soul_1 (ames occasionnelles) ;
only_necrotique_runes, only_sang_coulures, only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_tombe_monumentale.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_tombe_monumentale"
REQUIRED = ("flicker_0", "flicker_1", "flicker_2", "fx_flame_0", "fx_flame_1", "fx_flame_2", "fx_soul_0",
            "only_necrotique_runes", "only_sang_coulures", "only_impie_lichen", "only_spectral_givre")
YL = 1.1          # dessus du couvercle (lit du squelette)


def skeleton(m, r):
    """Squelette sculpte couche sur le couvercle, tete vers +x : boites alignees de hauteurs toutes differentes."""
    b = []

    def bx(nm, x0, x1, z0, z1, h, mat="bone"):
        b.append(m.box(r, "squelette_" + nm, x0, YL - P / 2, z0, x1, YL + h, z1, {"all": mat, "-y": None}))
    sk = ne.skull(m, r, "squelette_crane", (0.84, YL - P / 2, 0.0), s=0.32)
    b.extend(sk)
    bx("colonne", -0.12, 0.62, -0.035, 0.035, 0.075)
    for i, x in enumerate((0.5, 0.38, 0.26, 0.14)):
        w = 0.22 - 0.02 * i
        bx("cote_%d" % i, x - 0.025, x + 0.025, -w, w, 0.11 + 0.012 * i)
        bx("cote_g%d" % i, x - 0.045, x + 0.005, -w - 0.05, -w + 0.01, 0.16 + 0.01 * i)
        bx("cote_d%d" % i, x - 0.045, x + 0.005, w - 0.01, w + 0.05, 0.165 + 0.01 * i)
    bx("bassin", -0.32, -0.08, -0.16, 0.16, 0.088)
    for s, nm in ((-1, "g"), (1, "d")):
        bx("bras_" + nm, 0.2, 0.6, s * 0.3 - 0.035, s * 0.3 + 0.035, 0.07 + (0.006 if s > 0 else 0))
        bx("avbras_" + nm, -0.1, 0.22, s * 0.25 - 0.03, s * 0.25 + 0.03, 0.082 + (0.006 if s > 0 else 0))
        bx("main_" + nm, -0.2, -0.08, s * 0.22 - 0.045, s * 0.22 + 0.045, 0.1 + (0.004 if s > 0 else 0))
        bx("femur_" + nm, -0.74, -0.28, s * 0.09 - 0.04, s * 0.09 + 0.04, 0.076 + (0.005 if s > 0 else 0))
        bx("genou_" + nm, -0.8, -0.7, s * 0.09 - 0.05, s * 0.09 + 0.05, 0.106 + (0.005 if s > 0 else 0))
        bx("tibia_" + nm, -1.12, -0.78, s * 0.1 - 0.035, s * 0.1 + 0.035, 0.068 + (0.005 if s > 0 else 0))
        bx("pied_" + nm, -1.22, -1.1, s * 0.12 - 0.05, s * 0.12 + 0.05, 0.116 + (0.005 if s > 0 else 0))
    return b


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(20)
    top = ne.ground(m, 201, [(0.0, 0.0, 1.75, 0.95), (-1.85, 0.3, 0.45, 0.45), (1.85, 0.3, 0.45, 0.45),
                             (-0.6, 0.95, 0.9, 0.25), (0.8, 0.95, 0.8, 0.25)], clods=12, pebbles=14, moss=7)
    # plinthe, cuve, couvercle a deux niveaux
    pl = m.box(r, "plinthe", -1.46, 0.0, -0.86, 1.46, 0.16, 0.76, "stone_moss")
    cuve = m.box(r, "cuve", -1.2, 0.16, -0.6, 1.2, 0.86, 0.5, {"all": "stone_sombre", "-y": None})
    m.box(r, "cuve_bandeau", -1.24, 0.16, -0.64, 1.24, 0.3, 0.54, {"all": "block_sombre", "-y": None})
    lid = m.box(r, "couvercle", -1.32, 0.86, -0.72, 1.32, 1.0, 0.62, "slab")
    m.box(r, "couvercle_haut", -1.24, 1.0, -0.64, 1.24, YL, 0.54, {"all": "slab", "-y": None})
    # eclats du couvercle et pierres tombees
    m.box(m.detail, "eclat_0", -1.62, 0.0, 0.56, -1.44, 0.12, 0.74, "block")
    m.box(m.detail, "eclat_1", 1.5, 0.0, -0.3, 1.66, 0.1, -0.12, "block_sombre")
    sk = skeleton(m, r)
    # stele de tete et croix a l'arriere droit
    hs = m.box(r, "stele_tete", 0.56, 0.86, -0.86, 1.3, 1.62, -0.5, {"all": "stone", "-y": None})
    m.box(r, "stele_tete_haut", 0.62, 1.62, -0.8, 1.24, 1.7, -0.56, {"all": "block_moss", "-y": None})
    cr = ne.cross(m, r, "croix", 0.93, -0.68, 2.72, post=0.3, arm=0.96, armh=0.28, arm_y=2.32, d=0.22,
                  mat="stone_clair")
    cr["fut"].lo[1] = 1.7
    # lierre et mousse sur la face avant
    m.box(r, "mousse_avant_0", 0.1, 0.3, 0.5 - P, 0.3, 0.42, 0.5 + P, "moss")
    m.box(r, "mousse_avant_1", 0.36, 0.16, 0.5 - P, 0.58, 0.26, 0.54 + P, "moss")
    m.box(r, "mousse_couvercle", -0.1, 0.94, 0.62 - 0.08, 0.5, 1.02, 0.62 + P / 2, "moss")
    ne.vine_plane(m, "lierre_0", 0.12, 0.98, 0.66, 0.7, 0.24)
    ne.vine_plane(m, "lierre_1", 0.42, 0.98, 0.665, 0.58, 0.22)
    ne.vine_plane(m, "lierre_4", 0.27, 0.86, 0.53, 0.5, 0.2)
    ne.vine_plane(m, "lierre_2", -0.85, 0.98, 0.665, 0.42, 0.18)
    ne.vine_plane(m, "lierre_3", 1.34, 0.98, 0.1, 0.5, 0.22, axis="x")
    # bougies sur socles, cierge sur tige (flamme surnaturelle)
    for i, (x, z, h) in enumerate(((-1.86, 0.34, 0.46), (1.86, 0.36, 0.42))):
        m.box(r, "socle_bougie_%d" % i, x - 0.2, 0.0, z - 0.2, x + 0.2, 0.2, z + 0.2, "stone")
        m.box(r, "socle_bougie_h%d" % i, x - 0.16, 0.2, z - 0.16, x + 0.16, 0.26, z + 0.16, {"all": "block", "-y": None})
        ne.candle(m, "bougie_%d" % i, x, z, h, w=0.28, y0=0.26, k=i, drips=4)
    m.box(m.detail, "tige_cierge", 1.62 - 0.75 * P, 0.0, -0.5 - 0.75 * P, 1.62 + 0.75 * P, 1.06, -0.5 + 0.75 * P, "iron")
    m.box(m.detail, "coupelle_cierge", 1.56, 1.06, -0.56, 1.68, 1.1, -0.44, "iron")
    ne.candle(m, "cierge", 1.62, -0.5, 0.14, w=0.1, y0=1.1, k=2, drips=1, puddle=False, magic=True, bone=m.detail)
    # herbes et pousses
    ne.tufts(m, "herbe", [(-2.2, 0.0), (-2.15, 0.65), (-1.55, 0.95), (-0.4, 0.98), (0.4, 1.0), (1.4, 0.95),
                          (2.2, 0.05), (2.15, 0.7), (-1.6, -0.75), (1.75, -0.85), (0.0, -1.0), (-0.9, -0.95)],
             rng, hr=(0.22, 0.42))
    ne.tufts(m, "pousse", [(-2.3, 0.35), (2.32, 0.4), (1.2, -1.0)], rng, mats=("cut_weed",), hr=(0.4, 0.55))
    # details par variante
    fronts = [cuve, hs, cr["fut"]]
    tops = [lid, pl, cr["bras"], hs]
    ne.variant_marks(m, fronts, tops, 205, runes=3, streaks=6, crusts=4, slime=4, frost=4)
    m.fx("fx_soul_0", (-0.2, 1.4, 0.0))
    m.fx("fx_soul_1", (0.85, 1.5, 0.0))
    # colliders : tombeau, stele de tete, croix, socles des bougies
    m.collide((-1.46, 0.0, -0.86, 1.46, YL, 0.76))
    m.collide((0.56, YL, -0.86, 1.3, 1.7, -0.5))
    m.collide((0.78, 1.7, -0.81, 1.08, 2.72, -0.55))
    return m


SOURCES = ({"p": (-1.86, 0.95, 0.34), "r": 1.45, "k": 1.3}, {"p": (1.86, 0.9, 0.36), "r": 1.45, "k": 1.3},
           {"p": (1.62, 1.32, -0.5), "r": 0.8, "k": 0.7}, {"p": (0.0, 1.9, 0.2), "r": 1.6, "k": 0.35})


def main():
    return ne.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-26, pitch=20)


if __name__ == "__main__":
    main()
