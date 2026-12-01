"""jungle_charrette_renversee (1.37.0, groupe A) : charrette d'explorateur renversee (case 1 de jungle.png).

Caisse de charrette basculee (bout gauche releve, roulee vers l'avant : on voit dedans), ridelles a montants, arceaux
dont la bache blanchie et dechiree retombe en lanieres sur l'avant ; grande roue a rayons appuyee devant ; rideaux
de mousse qui pendent du bord ; sac et planches dans la caisse ; brancard casse ; deux caisses empilees devant a
gauche (celle du haut ouverte), fougeres, herbes, cailloux.
~4 x 2.3 x 3 blocs. Os : wave_0 (bache avant), wave_1 (rideau de mousse), fx_leaf_0.
    python3 tools/jungle/generate_jungle_charrette_renversee.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_charrette_renversee"
REQUIRED = ("wave_0", "wave_1", "fx_leaf_0")
WC, WR = (0.62, 0.74, 0.86), 0.72        # roue : centre, rayon


def wheel(m, r):
    """Roue : jante de 16 troncons (epaisseurs alternees), 10 demi-rayons (os detail : les jours entre les rayons
    sont de vraies ouvertures, pas des fentes), moyeu octogonal et chapeau de fer."""
    fw = m.frame(WC, ja.rot(y=10))
    cx, cy, cz = WC
    for k in range(16):
        fk = m.frame(WC, ja.rot(z=k * 22.5), fw)
        L = 2 * math.pi * WR / 16 * 1.12
        th = 0.085 if k % 2 else 0.065
        m.box(r, "jante_%d" % k, cx - L / 2, cy + WR - 0.12, cz - th, cx + L / 2, cy + WR, cz + th,
              {"all": "beam_h", "+y": "planks"}, frame=fk)
    for k in range(10):
        fk = m.frame(WC, ja.rot(z=k * 36 + 18), fw)
        m.box(m.detail, "rayon_%d" % k, cx - 0.036, cy + 0.15, cz - 0.04, cx + 0.036, cy + WR - 0.08, cz + 0.04, "beam_v", frame=fk)
    m.box(r, "moyeu", cx - 0.16, cy - 0.16, cz - 0.11, cx + 0.16, cy + 0.16, cz + 0.11, {"all": "beam_h", "+z": "end"}, frame=fw)
    f45 = m.frame(WC, ja.rot(z=45), fw)
    m.box(r, "moyeu_45", cx - 0.15, cy - 0.15, cz - 0.08, cx + 0.15, cy + 0.15, cz + 0.08, {"all": "beam_h", "+z": "end"},
          frame=f45)
    m.box(r, "moyeu_fer", cx - 0.08, cy - 0.08, cz - 0.16, cx + 0.08, cy + 0.08, cz + 0.16, "iron", frame=fw)


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(1)
    # --- caisse basculee (repere tourne) : fond, ridelles, bouts, montants, arceaux
    bf = m.frame((0.25, 0.74, -0.3), ja.rot(x=20, z=12))
    X0, X1, Z0, Z1, Y0, Y1 = -1.25, 1.75, -0.95, 0.35, 0.7, 1.38

    def B(name, x0, y0, z0, x1, y1, z1, mat, **kw):
        return m.box(r, name, x0, y0, z0, x1, y1, z1, mat, frame=bf, **kw)
    B("fond", X0, Y0, Z0, X1, Y0 + 0.1, Z1, {"all": "planks", "-y": "planks"})
    B("ridelle_av", X0, Y0 + 0.1, Z1 - 0.08, X1, Y1, Z1, "planks")
    B("ridelle_ar", X0, Y0 + 0.1, Z0, X1, Y1, Z0 + 0.08, "planks")
    B("bout_g", X0, Y0 + 0.1, Z0 + 0.08, X0 + 0.08, Y1, Z1 - 0.08, "planks")
    B("bout_d", X1 - 0.08, Y0 + 0.1, Z0 + 0.08, X1, Y1, Z1 - 0.08, "planks")
    for i, x in enumerate((X0 + 0.04, -0.3, 0.35, 0.8, 1.25, X1 - 0.04)):
        top = Y1 + (0.42 if x > 0 else 0.06)
        for nm, z in (("av", Z1 + 0.03), ("ar", Z0 - 0.03)):
            B("montant_%s_%d" % (nm, i), x - 0.06, Y0 - 0.02, z - 0.05, x + 0.06, top, z + 0.05,
              {"all": "beam_v", "+y": "end", "-y": "end"})
    for nm, z in (("av", Z1 + 0.03), ("ar", Z0 - 0.03)):
        B("lisse_%s" % nm, X0 - 0.05, Y1 - 0.08, z - 0.04, X1 + 0.05, Y1 + 0.02, z + 0.04, "beam_h")
    # bache posee sur les arceaux (plan dans le repere de la caisse)
    m.plane_xz(r, "bache_dessus", 0.15, Z0 - 0.06, X1 + 0.08, Z1 + 0.1, Y1 + 0.39, "cut_cloth_white", frame=bf,
               sub=(0, 0.25, 1, 0.8))
    # contenu : sac, planches, petite caisse
    B("sac", -1.1, Y0 + 0.1, -0.85, -0.5, Y0 + 0.42, -0.2, "sack")
    B("sac_noeud", -0.86, Y0 + 0.42, -0.6, -0.72, Y0 + 0.5, -0.46, "rope_h")
    B("planche_int_0", -0.45, Y0 + 0.1, -0.8, 0.15, Y0 + 0.16, -0.62, "planks")
    B("planche_int_1", -0.42, Y0 + 0.16, -0.55, 0.12, Y0 + 0.22, -0.38, "planks")
    B("caissette", -0.2, Y0 + 0.1, -0.3, 0.12, Y0 + 0.36, 0.0, "crate")
    # brancard casse (bout gauche vers le sol)
    p_a = bf.apply((X0 - 0.02, Y0 + 0.06, -0.55))
    ja.rope_line(m, r, "brancard", tuple(p_a), (-2.05, 0.08, -0.65), th=0.1, mat="beam_h", n=1)
    # --- roue appuyee devant
    with m.prop("roue"):
        wheel(m, r)
    # --- bache avant (ondule) et rideaux de mousse (monde : pendent a la verticale)
    tf = bf.apply((0.9, Y1 + 0.38, Z1 + 0.1))
    w0 = m.bone("wave_0", pivot=(0.95, tf[1], 0.66))
    m.plane_xy(w0, "bache_avant", 0.55, 0.75, 1.9, tf[1] + 0.05, 0.66, "cut_cloth_white", sub=(0.2, 0.45, 1, 1))
    tm = bf.apply((-0.5, Y1, Z1 + 0.1))
    w1 = m.bone("wave_1", pivot=(-0.55, tm[1], 0.6))
    m.plane_xy(w1, "mousse_avant_0", -1.05, max(0.06, tm[1] - 0.95), -0.25, tm[1] + 0.06, 0.6, "cut_moss")
    m.plane_xy(r, "mousse_avant_1", -0.45, max(0.06, tm[1] - 0.75), 0.15, tm[1] + 0.05, 0.63, "cut_moss", flip=True)
    m.plane_xy(r, "mousse_avant_2", -1.3, max(0.06, tm[1] - 0.45), -0.9, tm[1] + 0.12, 0.57, "cut_moss")
    B("mousse_bord", -1.2, Y1 - 0.02, Z1 - 0.1, 0.1, Y1 + 0.06, Z1 + 0.1, "moss")
    B("mousse_bout", X0 - 0.04, Y1 - 0.02, Z0, X0 + 0.12, Y1 + 0.08, -0.2, "moss")
    # --- caisses empilees devant a gauche (celle du haut ouverte)
    with m.prop("caisse_bas"):
        ja.crate(m, r, "caisse_bas", (-1.68, 0.0, 0.55), (-0.72, 0.5, 1.18), brace=None)
    with m.prop("caisse_haut"):
        x0, x1, z0, z1, y0, y1 = -1.62, -0.98, 0.62, 1.1, 0.5, 0.82
        m.box(r, "caisse_haut_fond", x0, y0, z0, x1, y0 + 0.06, z1, "crate")
        m.box(r, "caisse_haut_av", x0, y0, z1 - 0.06, x1, y1, z1, "crate")
        m.box(r, "caisse_haut_ar", x0, y0, z0, x1, y1, z0 + 0.06, "crate")
        m.box(r, "caisse_haut_g", x0, y0, z0 + 0.06, x0 + 0.06, y1, z1 - 0.06, "crate_v")
        m.box(r, "caisse_haut_d", x1 - 0.06, y0, z0 + 0.06, x1, y1, z1 - 0.06, "crate_v")
        m.box(r, "caisse_haut_outils", x0 + 0.08, y0 + 0.06, z0 + 0.1, x1 - 0.2, y1 - 0.08, z1 - 0.14, "iron")
        m.box(r, "caisse_haut_pierre", x0 + 0.3, y0 + 0.06, z0 + 0.12, x1 - 0.08, y1 - 0.04, z1 - 0.2, "stone")
    # --- vegetation : grande fougere derriere a gauche, fougere a droite, herbes, cailloux
    ja.fern(m, r, "fougere_g", (-1.6, 0.0, -0.75), n=9, L=1.6, W=0.52, rng=rng, elev=(50, 80))
    ja.fern(m, r, "fougere_g2", (-2.0, 0.0, 0.2), n=6, L=1.1, W=0.4, rng=rng, yaw0=110, spread=200)
    ja.fern(m, r, "fougere_d", (1.95, 0.0, 0.45), n=6, L=0.95, W=0.36, rng=rng)
    for i, (x, z) in enumerate(((-0.4, 1.05), (0.15, 1.15), (1.4, 1.15), (1.85, 0.95), (-2.0, 0.9), (0.9, 1.2))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.28 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol_g", (-0.9, 0.5), 2.4, 1.4, y=0.02)
    ja.patch(m, r, "sol_d", (1.1, 0.6), 1.9, 1.2, y=0.035, flip=True)
    with m.prop("dalle"):
        m.box(r, "dalle", -2.05, 0.0, 1.0, -1.72, 0.07, 1.26, "block")
    ja.rock(m, r, "caillou_rose", (1.62, 1.0), (0.16, 0.1, 0.14), rng)
    m.fx("fx_leaf_0", (-1.6, 1.5, -0.75))
    m.collide((-1.3, 0.0, -1.0, 1.85, 1.55, 0.6))
    m.collide((-0.12, 0.0, 0.62, 1.36, 1.46, 1.08))
    m.collide((-1.68, 0.0, 0.55, -0.72, 0.82, 1.18))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-12, pitch=26)


if __name__ == "__main__":
    main()
