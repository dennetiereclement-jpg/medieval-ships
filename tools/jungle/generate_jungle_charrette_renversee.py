"""jungle_charrette_renversee (1.37.0, groupe A) : charrette d'explorateur renversee (case 1 de jungle.png).

Caisse de charrette basculee (bout gauche releve, roulee vers l'avant : on voit dedans), ridelles a montants, arceaux
dont la bache blanchie et dechiree retombe en lanieres sur l'avant ; grande roue a rayons appuyee devant ; rideaux
de mousse qui pendent du bord ; sac et planches dans la caisse ; brancard casse ; deux caisses empilees devant a
gauche (celle du haut ouverte), fougeres, herbes, cailloux.
~4 x 2.4 x 3 blocs. Os : wave_0 / wave_2 / wave_3 / wave_4 (lambeaux de bache a l'avant), wavez_5 (bache du
bout droit), wave_1 (rideau de mousse), fx_leaf_0. Rayons de la roue dans l'os detail.
    python3 tools/jungle/generate_jungle_charrette_renversee.py
"""
import math
import os

import numpy as np
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_charrette_renversee"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "wavez_5", "fx_leaf_0")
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
    bf = m.frame((0.25, 0.86, -0.3), ja.rot(x=24, z=17))
    X0, X1, Z0, Z1, Y0, Y1 = -1.25, 1.75, -0.95, 0.35, 0.82, 1.5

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
    # bache affaissee sur les arceaux : deux pans inclines qui se creusent au milieu (repere de la caisse)
    zm, ys = (Z0 + Z1) / 2, Y1 + 0.16
    for k, (za, zb, sub) in enumerate(((Z1 + 0.09, zm, (0, 0.05, 1, 0.5)), (zm, Z0 - 0.09, (0, 0.5, 1, 0.95)))):
        p_top = np.array([0.0, Y1 + 0.41, za if k == 0 else zb])
        p_low = np.array([0.0, ys, zm])
        v = p_top - p_low
        cc = (p_top + p_low) / 2
        m.sprite(r, "bache_dessus_%d" % k, (0.95, cc[1], cc[2]), X1 - 0.15 + 0.1, float(np.linalg.norm(v)),
                 ja.basis((1, 0, 0), v), "cut_cloth_white", frame=bf, sub=sub)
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
    # --- lambeaux de bache qui pendent a l'avant et au bout droit (chacun ondule), rideaux de mousse et lianes
    for k, (xa, xb, L, mat, sub) in enumerate(((0.3, 0.72, 0.85, "cut_cloth_white", (0.0, 0.3, 0.35, 1)),
                                               (0.78, 1.12, 1.05, "cut_canvas_c", (0.1, 0.0, 0.5, 1)),
                                               (1.18, 1.5, 0.75, "cut_cloth_white", (0.5, 0.35, 0.8, 1)),
                                               (1.52, 1.82, 0.95, "cut_cloth_white", (0.7, 0.3, 1.0, 1)))):
        tl = bf.apply(((xa + xb) / 2, Y1 + 0.4, Z1 + 0.1))
        zz = tl[2] + 0.05 + 0.02 * k
        bn = m.bone("wave_%d" % (0 if k == 0 else k + 1), pivot=(tl[0], tl[1], zz))
        m.plane_xy(bn, "bache_lambeau_%d" % k, xa, max(0.05, tl[1] - L), xb, tl[1] + 0.04, zz, mat, sub=sub, flip=bool(k % 2))
    te = bf.apply((X1 + 0.1, Y1 + 0.4, zm))
    bz = m.bone("wavez_5", pivot=(te[0] + 0.03, te[1], te[2]))
    m.plane_zy(bz, "bache_bout", te[2] - 0.5, max(0.05, te[1] - 0.8), te[2] + 0.5, te[1] + 0.04, te[0] + 0.03,
               "cut_cloth_white", sub=(0.1, 0.2, 0.7, 1))
    tm = bf.apply((-0.5, Y1, Z1 + 0.1))
    w1 = m.bone("wave_1", pivot=(-0.55, tm[1], tm[2] + 0.06))
    m.plane_xy(w1, "mousse_avant_0", -1.0, max(0.06, tm[1] - 1.0), -0.2, tm[1] + 0.06, tm[2] + 0.06, "cut_moss")
    for k, (xa, xb, L, dz) in enumerate(((-0.45, 0.1, 0.8, 0.09), (-1.3, -0.85, 0.6, 0.03), (-0.75, -0.4, 1.1, 0.12),
                                         (-0.1, 0.25, 0.6, 0.0))):
        t2 = bf.apply(((xa + xb) / 2, Y1, Z1 + 0.1))
        m.plane_xy(r, "mousse_avant_%d" % (k + 1), xa, max(0.06, t2[1] - L), xb, t2[1] + 0.06, t2[2] + dz, "cut_moss",
                   flip=bool(k % 2))
    for k, x in enumerate((-1.1, -0.62, -0.05, 0.2)):
        t3 = bf.apply((x, Y1 + 0.02, Z1 + 0.1))
        ja.vine(m, r, "liane_%d" % k, (t3[0], t3[1] + 0.04, t3[2] + 0.15 + 0.02 * k), 0.7 + 0.25 * (k % 2), 0.24,
                flip=bool(k % 2))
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
    # --- outils au pied a gauche : pelle appuyee contre la caisse, pioche couchee
    with m.prop("pelle"):
        fp = m.frame((-0.55, 0.0, 1.28), ja.rot(z=24, x=-12))
        m.box(r, "pelle_manche", -0.58, 0.25, 1.25, -0.52, 0.98, 1.31, "beam_v", frame=fp)
        m.box(r, "pelle_poignee", -0.64, 0.98, 1.255, -0.46, 1.03, 1.305, "beam_h", frame=fp)
        m.box(r, "pelle_fer", -0.66, 0.1, 1.26, -0.44, 0.29, 1.3, "iron", frame=fp)
    with m.prop("pioche"):
        fq = m.frame((-1.15, 0.04, 1.42), ja.rot(y=18))
        m.box(r, "pioche_manche", -1.45, 0.03, 1.395, -0.85, 0.08, 1.445, {"all": "beam_h", "-y": None}, frame=fq)
        m.box(r, "pioche_fer", -0.9, 0.02, 1.27, -0.84, 0.09, 1.57, {"all": "iron", "-y": None}, frame=fq)
    # --- vegetation : grande fougere derriere a gauche, fougere a droite, herbes, cailloux
    ja.fern(m, r, "fougere_g", (-1.75, 0.0, -1.35), n=8, L=1.5, W=0.52, rng=rng, elev=(50, 80))
    ja.fern(m, r, "fougere_g2", (-2.2, 0.0, 0.3), n=6, L=1.0, W=0.4, rng=rng, yaw0=110, spread=200)
    ja.fern(m, r, "fougere_d", (2.1, 0.0, 0.62), n=6, L=0.85, W=0.36, rng=rng)
    ja.fern(m, r, "fougere_fond", (0.5, 0.0, -1.5), n=5, L=1.05, W=0.4, rng=rng)
    for i, (x, z) in enumerate(((-0.4, 1.05), (0.15, 1.15), (1.4, 1.15), (1.85, 0.95), (-2.0, 0.9), (0.9, 1.2))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.28 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol_g", (-0.9, 0.5), 2.4, 1.4, y=0.02)
    ja.patch(m, r, "sol_d", (1.1, 0.6), 1.9, 1.2, y=0.035, flip=True)
    with m.prop("dalle"):
        m.box(r, "dalle", -2.05, 0.0, 1.0, -1.72, 0.07, 1.26, "block")
    ja.rock(m, r, "caillou_rose", (1.62, 1.0), (0.16, 0.1, 0.14), rng)
    m.fx("fx_leaf_0", (-1.75, 1.45, -1.35))
    m.collide((-1.3, 0.0, -1.0, 1.85, 1.7, 0.6))
    m.collide((-0.12, 0.0, 0.62, 1.36, 1.46, 1.08))
    m.collide((-1.68, 0.0, 0.55, -0.72, 0.82, 1.18))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-12, pitch=26)


if __name__ == "__main__":
    main()
