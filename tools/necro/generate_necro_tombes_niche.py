"""necro_tombes_niche (1.37.0, groupe E) : tombes a niche (case 19 de necro2.png).

Trois monuments gothiques cote a cote (celui du milieu un peu plus grand) : socle a deux gradins, piliers de blocs,
niche en arc brise dont le fond est une energie lumineuse (couleur de la variante), ornement de pierre claire en
quatre-feuilles au sommet de la niche (fleur lumineuse dans celle du milieu), coupelle de pierre sur un seuil ou
brule une flamme surnaturelle ; toit a pignon en escalier couvert de mousse, petite croix au faite.
~5 x 3 x 1.5 blocs. Os : pulse_0 (fonds de niche, fleur), flicker_0..2 (flammes des niches) + fx_flame_0..2 ;
only_necrotique_runes, only_sang_coulures, only_impie_lichen, only_spectral_givre.
    python3 tools/necro/generate_necro_tombes_niche.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_tombes_niche"
REQUIRED = ("pulse_0", "flicker_0", "flicker_1", "flicker_2", "fx_flame_0", "fx_flame_1", "fx_flame_2",
            "only_necrotique_runes", "only_sang_coulures", "only_impie_lichen", "only_spectral_givre")


def monument(m, pul, name, cx, k, s=1.0, ornament=True):
    """Un monument a niche centre en cx ; s = echelle. Renvoie dict des boites utiles."""
    r = m.root
    out = {}
    q = lambda v: ne.snap(v * s, P / 2)  # noqa: E731
    zb, zf = -0.27, 0.27
    zw = -0.08                       # fond de la niche
    hb0, hb1 = 0.18, q(0.4)          # socle
    yt = hb1 + q(1.22)               # haut des piliers
    po, pi_ = q(0.58), q(0.31)       # demi-largeurs exterieure / interieure (niche)
    out["socle_0"] = m.box(r, name + "_socle_0", cx - q(0.72), 0.0, -0.38, cx + q(0.72), hb0, 0.42, "stone_moss")
    out["socle_1"] = m.box(r, name + "_socle_1", cx - q(0.64), hb0, -0.32, cx + q(0.64), hb1, 0.35, "stone")
    out["pilier_g"] = m.box(r, name + "_pilier_g", cx - po, hb1, zb, cx - pi_, yt, zf, {"all": "stone", "-y": None})
    out["pilier_d"] = m.box(r, name + "_pilier_d", cx + pi_, hb1, zb, cx + po, yt, zf, {"all": "stone", "-y": None})
    m.box(r, name + "_fond", cx - pi_, hb1, zb, cx + pi_, yt, zw, {"all": "dark", "-y": None})
    m.box(pul, "glow_" + name + "_niche", cx - pi_, hb1 + 0.1, zw - P / 4, cx + pi_, yt, zw + P / 2,
          {"all": "glow_energy_t", "-z": None})
    m.box(r, name + "_seuil", cx - pi_, hb1, zw, cx + pi_, hb1 + 0.1, zf - P, {"all": "block", "-y": None})
    # coupelle et flamme surnaturelle
    yb = hb1 + 0.1
    m.box(r, name + "_coupelle_pied", cx - 0.05, yb, 0.0, cx + 0.05, yb + 0.06, 0.1, "stone_clair")
    m.box(r, name + "_coupelle", cx - 0.11, yb + 0.06, -0.06, cx + 0.11, yb + 0.14, 0.16, "stone_clair")
    fl = m.bone("flicker_%d" % k, None, (cx, yb + 0.14, 0.05))
    y0 = yb + 0.14
    m.box(fl, "glow_%s_flamme_0" % name, cx - 0.08, y0, -0.03, cx + 0.08, y0 + 0.08, 0.13, "glow_mfl_0")
    m.box(fl, "glow_%s_flamme_1" % name, cx - 0.055, y0 + 0.08, -0.005, cx + 0.055, y0 + 0.18, 0.105, "glow_mfl_1")
    m.box(fl, "glow_%s_flamme_2" % name, cx - 0.03, y0 + 0.18, 0.02, cx + 0.03, y0 + 0.27, 0.08, "glow_mfl_2")
    m.fx("fx_flame_%d" % k, (cx, y0 + 0.3, 0.05))
    out["flamme"] = (cx, y0 + 0.12, 0.05)
    # arc brise (niveaux) puis pignon en escalier
    n_arc = 4
    ah = q(0.36)
    dy = ah / n_arc
    for j in range(n_arc):
        y0_, y1_ = yt + j * dy, yt + (j + 1) * dy
        t = (j + 0.5) / n_arc
        hi_ = ne.snap(pi_ * (1 - t) ** 0.8, P / 2)          # arc brise : la niche se referme en pointe
        ho = po + (0.06 if j == 0 else 0.0) - j * q(0.035)
        mat = "stone" if j % 2 == 0 else "block"
        if hi_ >= 1.5 * P:
            m.box(r, "%s_arc_g%d" % (name, j), cx - ho, y0_, zb, cx - hi_, y1_, zf + (0.04 if j == 0 else 0),
                  {"all": mat, "-y": None})
            m.box(r, "%s_arc_d%d" % (name, j), cx + hi_, y0_, zb, cx + ho, y1_, zf + (0.04 if j == 0 else 0),
                  {"all": mat, "-y": None})
            m.box(r, "%s_fond_arc%d" % (name, j), cx - hi_, y0_, zb, cx + hi_, y1_, zw, {"all": "dark", "-y": None})
            m.box(pul, "glow_%s_niche_arc%d" % (name, j), cx - hi_, y0_, zw - P / 4, cx + hi_, y1_, zw + P / 2,
                  {"all": "glow_energy_t", "-z": None})
        else:
            m.box(r, "%s_arc_%d" % (name, j), cx - ho, y0_, zb, cx + ho, y1_, zf, {"all": mat, "-y": None})
    yr = yt + ah
    roof = [(q(0.5), q(0.12)), (q(0.38), q(0.12)), (q(0.26), q(0.12)), (q(0.15), q(0.1))]
    for j, (hw, hh) in enumerate(roof):
        out["toit_%d" % j] = m.box(r, "%s_toit_%d" % (name, j), cx - hw, yr, zb + 0.02 * j, cx + hw, yr + hh,
                                   zf - 0.02 * j, {"all": "block_moss" if j % 2 == 0 else "stone_moss", "-y": None})
        yr += hh
    out["toit_haut"] = yr
    # croix au faite
    ne.cross(m, r, name + "_croix", cx, 0.0, yr + q(0.46), post=0.11, arm=q(0.34), armh=0.1, arm_y=yr + q(0.3),
             d=0.11, mat="stone_clair")
    # ornement de la niche : quatre-feuilles de pierre claire (ou fleur lumineuse)
    yo = yt + 0.04
    zo = zw + P / 2
    if ornament:      # quatre-feuilles : croisillon court et coeur, en haut de la niche
        m.box(r, name + "_orn_v", cx - 0.04, yo - 0.12, zo - P / 4, cx + 0.04, yo + 0.1, zo + 0.06, "stone_clair")
        m.box(r, name + "_orn_h", cx - 0.13, yo - 0.04, zo - P / 4, cx + 0.13, yo + 0.03, zo + 0.05, "stone_clair")
        m.box(r, name + "_orn_c", cx - 0.075, yo - 0.08, zo - P / 4, cx + 0.075, yo + 0.07, zo + 0.035, "stone_clair")
        m.box(r, name + "_orn_q", cx - 0.02, yo - 0.24, zo - P / 4, cx + 0.02, yo - 0.12, zo + 0.025, "stone_clair")
    else:             # fleur lumineuse : tige, bras recourbes, trois pointes
        m.box(pul, "glow_%s_fleur_v" % name, cx - 0.035, yo - 0.42, zo - P / 4, cx + 0.035, yo + 0.12, zo + 0.05, "glow_soft")
        m.box(pul, "glow_%s_fleur_h" % name, cx - 0.17, yo - 0.16, zo - P / 4, cx + 0.17, yo - 0.1, zo + 0.04, "glow_soft")
        m.box(pul, "glow_%s_fleur_g" % name, cx - 0.2, yo - 0.12, zo - P / 4, cx - 0.14, yo + 0.04, zo + 0.035, "glow_soft")
        m.box(pul, "glow_%s_fleur_d" % name, cx + 0.14, yo - 0.12, zo - P / 4, cx + 0.2, yo + 0.04, zo + 0.035, "glow_soft")
        m.box(pul, "glow_%s_fleur_b" % name, cx - 0.1, yo - 0.34, zo - P / 4, cx + 0.1, yo - 0.29, zo + 0.03, "glow_soft")
    m.collide((cx - q(0.72), 0.0, -0.38, cx + q(0.72), hb1, 0.42))
    m.collide((cx - po - 0.06, hb1, zb, cx + po + 0.06, out["toit_haut"], zf + 0.04))
    return out


def build():
    m = ne.Model(NAME)
    rng = random.Random(19)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 191, [(-1.75, 0.1, 0.9, 0.6), (0.0, 0.05, 0.9, 0.66), (1.75, 0.1, 0.9, 0.6),
                             (-0.9, 0.62, 0.7, 0.24), (0.9, 0.62, 0.7, 0.24)], clods=12, pebbles=14, moss=7)
    a = monument(m, pul, "niche_g", -1.72, 0, 0.96, ornament=True)
    b = monument(m, pul, "niche_m", 0.0, 1, 1.08, ornament=False)
    c = monument(m, pul, "niche_d", 1.72, 2, 0.96, ornament=True)
    # mousse qui deborde des toits (lierre pendant), herbes
    ne.vine_plane(m, "lierre_0", -2.2, 2.0, 0.3, 0.42, 0.16)
    ne.vine_plane(m, "lierre_1", 0.52, 2.12, 0.3, 0.5, 0.16)
    ne.vine_plane(m, "lierre_2", 2.22, 1.98, 0.3, 0.36, 0.14)
    ne.tufts(m, "herbe", [(-2.55, 0.3), (-2.5, -0.3), (-0.86, 0.45), (-0.86, -0.25), (0.86, 0.45), (0.86, -0.3),
                          (2.55, 0.3), (2.5, -0.25), (-0.4, 0.6), (0.4, 0.62), (-1.4, 0.62), (1.35, 0.6)],
             rng, hr=(0.22, 0.42))
    ne.tufts(m, "pousse", [(-0.9, 0.1), (0.92, 0.12), (2.62, 0.05)], rng, mats=("cut_weed",), hr=(0.42, 0.58))
    fronts = [a["pilier_g"], a["pilier_d"], b["pilier_g"], b["pilier_d"], c["pilier_g"], c["pilier_d"]]
    tops = [a["socle_0"], b["socle_0"], c["socle_0"], a["toit_1"], b["toit_1"], c["toit_1"]]
    ne.variant_marks(m, fronts, tops, 195, runes=3, streaks=5, crusts=4, slime=3, frost=5)
    m.sources = [{"box": ((x - 0.3, 0.5, -0.08), (x + 0.3, 1.9, -0.05)), "r": 0.7, "k": 1.0} for x in (-1.72, 0.0, 1.72)]
    m.sources += [{"p": d["flamme"], "r": 0.6, "k": 0.9} for d in (a, b, c)]
    return m


def main():
    m = build()
    return ne.finish(m, light=10, required=REQUIRED, sources=m.sources, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
