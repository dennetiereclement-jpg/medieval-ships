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
    """Un monument a niche centre en cx ; s = echelle. Pignon gothique en escalier fin (pas de 1/16, pente 45 deg) :
    mur de fond plein + cadre avant evide par l'arc brise (lancette) de la niche, rampants en blocs moussus en
    saillie, fleuron au faite ; remplage trilobe ajoure (cut_tracery) en relief au haut de la niche. Renvoie dict."""
    r = m.root
    out = {}
    q = lambda v: ne.snap(v * s, P / 2)  # noqa: E731
    zb, zf = -0.27, 0.27
    zw = -0.06                       # fond de la niche
    hb0, hb1 = 0.18, q(0.42)         # socle
    yt = hb1 + q(1.16)               # haut des piliers (naissance de l'arc)
    po, pi_ = q(0.6), q(0.27)        # demi-largeurs exterieure / interieure (niche)
    out["socle_0"] = m.box(r, name + "_socle_0", cx - q(0.74), 0.0, -0.38, cx + q(0.74), hb0, 0.42, "stone_moss")
    out["socle_1"] = m.box(r, name + "_socle_1", cx - q(0.66), hb0, -0.32, cx + q(0.66), hb1, 0.35, "stone")
    out["pilier_g"] = m.box(r, name + "_pilier_g", cx - po, hb1, zb, cx - pi_, yt, zf, {"all": "stone", "-y": None})
    out["pilier_d"] = m.box(r, name + "_pilier_d", cx + pi_, hb1, zb, cx + po, yt, zf, {"all": "stone", "-y": None})
    m.box(r, name + "_fond", cx - pi_, hb1, zb, cx + pi_, yt, zw, {"all": "dark", "-y": None})
    m.box(r, name + "_seuil", cx - pi_, hb1, zw, cx + pi_, hb1 + 0.1, zf - P, {"all": "block", "-y": None})
    # chapiteaux (blocs d'angle en saillie a la naissance du pignon)
    for sg, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((cx + sg * (po - 0.1), cx + sg * (po + 0.05)))
        m.box(r, "%s_chapiteau_%s" % (name, nm), x0, yt - 0.1, zb - 0.03, x1, yt + 0.09, zf + 0.04, "block_moss")
    # pignon : niveaux de 1/16 ; arc brise equilateral de la niche (centres aux naissances opposees)
    R = 2 * pi_
    n = int((po + 0.02 - 0.1) / P) + 1
    for j in range(n):
        y0, y1 = yt + j * P, yt + (j + 1) * P
        hw = po + 0.02 - j * P
        t = (j + 0.5) * P
        hi_ = ne.snap(math.sqrt(max(0.0, R * R - t * t)) - pi_, P / 2) if t < R * 0.866 else 0.0
        m.box(r, "%s_pignon_%d" % (name, j), cx - hw, y0, zb, cx + hw, y1, zw, {"all": "stone", "-y": None})
        if hi_ >= P:
            m.box(r, "%s_cadre_g%d" % (name, j), cx - hw, y0, zw, cx - hi_, y1, zf, {"all": "stone", "-y": None})
            m.box(r, "%s_cadre_d%d" % (name, j), cx + hi_, y0, zw, cx + hw, y1, zf, {"all": "stone", "-y": None})
        else:
            m.box(r, "%s_cadre_%d" % (name, j), cx - hw, y0, zw, cx + hw, y1, zf, {"all": "stone", "-y": None})
    yap = yt + n * P
    # rampants : blocs moussus en saillie le long des deux pentes, fleuron au faite
    for i, j in enumerate(range(0, n - 1, 2)):
        hw = po + 0.02 - j * P
        dz = P if i % 2 == 0 else 1.5 * P
        for sg, nm in ((-1, "g"), (1, "d")):
            x0, x1 = sorted((cx + sg * (hw - 0.15), cx + sg * (hw + 0.03)))
            m.box(r, "%s_rampant_%s%d" % (name, nm, i), x0, yt + j * P, zb - dz, x1, yt + (j + 2) * P + 0.03, zf + dz,
                  {"all": "block_moss" if i % 2 == 0 else "stone_moss", "-y": None})
    out["faite"] = m.box(r, name + "_faite", cx - 0.13, yap - 0.04, zb - P, cx + 0.13, yap + 0.1, zf + P,
                         {"all": "block_moss", "-y": None})
    yr = yap + 0.1
    out["toit_haut"] = yr
    ne.cross(m, r, name + "_croix", cx, 0.0, yr + q(0.46), post=0.11, arm=q(0.34), armh=0.1, arm_y=yr + q(0.3),
             d=0.11, mat="stone_clair", y0=yr)
    # energie de la niche (rectangle + arc), pulse_0
    m.box(pul, "glow_" + name + "_niche", cx - pi_, hb1 + 0.1, zw - P / 4, cx + pi_, yt, zw + P / 2,
          {"all": "glow_energy_t", "-z": None})
    m.box(pul, "glow_" + name + "_niche_arc", cx - pi_ + P / 2, yt, zw - P / 4, cx + pi_ - P / 2, yt + R * 0.87, zw + P / 2,
          {"all": "glow_energy_t", "-z": None})
    # coupelle et grande flamme surnaturelle
    yb = hb1 + 0.1
    m.box(r, name + "_coupelle_pied", cx - 0.06, yb, 0.0, cx + 0.06, yb + 0.06, 0.12, "stone_clair")
    m.box(r, name + "_coupelle", cx - 0.14, yb + 0.06, -0.04, cx + 0.14, yb + 0.15, 0.2, "stone_clair")
    y0 = yb + 0.15
    fl = m.bone("flicker_%d" % k, None, (cx, y0, 0.08))
    m.box(fl, "glow_%s_flamme_0" % name, cx - 0.11, y0, -0.01, cx + 0.11, y0 + 0.12, 0.17, "glow_mfl_0")
    m.box(fl, "glow_%s_flamme_1" % name, cx - 0.08, y0 + 0.12, 0.02, cx + 0.08, y0 + 0.27, 0.14, "glow_mfl_1")
    m.box(fl, "glow_%s_flamme_2" % name, cx - 0.05, y0 + 0.27, 0.045, cx + 0.05, y0 + 0.39, 0.115, "glow_mfl_2")
    m.box(fl, "glow_%s_flamme_3" % name, cx - 0.022, y0 + 0.39, 0.06, cx + 0.022, y0 + 0.47, 0.1, "glow_mfl_2")
    m.fx("fx_flame_%d" % k, (cx, y0 + 0.5, 0.08))
    m.box(pul, "glow_%s_halo" % name, cx - 0.21, y0 - 0.06, zw + P, cx + 0.21, y0 + 0.5, zw + 1.5 * P,
          {"all": "glow_soft", "-z": None})
    out["flamme"] = (cx, y0 + 0.18, 0.08)
    # haut de niche : remplage trilobe ajoure en relief (ou fleur lumineuse au milieu)
    if ornament:
        m.box(r, "cut_%s_remplage" % name, cx - pi_ + P / 2, yt - 0.24, zw + P, cx + pi_ - P / 2, yt + 0.36, zw + 3 * P,
              {"all": "stone_clair", "+z": "cut_tracery", "-z": "cut_tracery"})
    else:
        yo, zo = yt + 0.04, zw + P / 2
        m.box(pul, "glow_%s_fleur_v" % name, cx - 0.04, yo - 0.5, zo - P / 4, cx + 0.04, yo + 0.16, zo + 0.06, "glow_soft")
        m.box(pul, "glow_%s_fleur_h" % name, cx - 0.19, yo - 0.18, zo - P / 4, cx + 0.19, yo - 0.11, zo + 0.045, "glow_soft")
        m.box(pul, "glow_%s_fleur_g" % name, cx - 0.22, yo - 0.13, zo - P / 4, cx - 0.155, yo + 0.06, zo + 0.035, "glow_soft")
        m.box(pul, "glow_%s_fleur_d" % name, cx + 0.155, yo - 0.13, zo - P / 4, cx + 0.22, yo + 0.06, zo + 0.035, "glow_soft")
        m.box(pul, "glow_%s_fleur_b" % name, cx - 0.12, yo - 0.4, zo - P / 4, cx + 0.12, yo - 0.34, zo + 0.025, "glow_soft")
        m.box(pul, "glow_%s_fleur_t" % name, cx - 0.09, yo + 0.04, zo - P / 4, cx + 0.09, yo + 0.1, zo + 0.028, "glow_soft")
    m.collide((cx - q(0.74), 0.0, -0.38, cx + q(0.74), hb1, 0.42))
    m.collide((cx - po - 0.05, hb1, zb, cx + po + 0.05, yr, zf + 0.04))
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
    tops = [a["socle_0"], b["socle_0"], c["socle_0"], a["faite"], b["faite"], c["faite"]]
    ne.variant_marks(m, fronts, tops, 195, runes=3, streaks=5, crusts=4, slime=3, frost=5)
    m.sources = [{"box": ((x - 0.3, 0.5, -0.08), (x + 0.3, 1.9, -0.05)), "r": 0.7, "k": 1.0} for x in (-1.72, 0.0, 1.72)]
    m.sources += [{"p": d["flamme"], "r": 0.85, "k": 1.2} for d in (a, b, c)]
    return m


def main():
    m = build()
    return ne.finish(m, light=10, required=REQUIRED, sources=m.sources, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
