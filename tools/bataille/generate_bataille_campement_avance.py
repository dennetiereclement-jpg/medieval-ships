"""bataille_campement_avance (1.40.0, groupe J, 6 couleurs) : campement avance (case 20 de siege.png).

Petit abri de campagne : perche gauche inclinee ligaturee, poteau avant central, deux poteaux arriere, toit de toile
de la couleur qui s'AFFAISSE entre les perches (deux travees, troncons a angles propres, doublure dans l'ombre) au
lambrequin avant dechire en dents (wave_) ; a droite, une haute lance plantee en guise de mat (fer en losange au
sommet) avec une traverse d'ou pend la banniere de la couleur aux epees croisees (wave_). Devant a gauche, un
brasero de fer sur quatre pieds a entretoises, plein de charbon ardent (pulse_0) et de flammes animees en images
(flip_brasier_f0..f2), braises et fumee (fx_ember_0, fx_smoke_0 : le crepitement suit les braises), reflet orange
cuit sur ce qui l'entoure. Sous l'abri : banc couvert d'une nappe a l'ecusson de la couleur, vivres (miches, jambon,
sac, gourde), caisses empilees, petite echelle appuyee ; a droite, un grand baquet plein de fleches et d'herbes, un
tonnelet, des caisses, deux lances appuyees ; devant, un tas de pierres et un jambon ; a gauche, une caisse de
fleches. Terre battue, touffes d'herbe, cailloux.
~5 x 4 x 3.2 blocs (la lance depasse). Os : flip_brasier_f0..f2, pulse_0, wave_*. light 13.
Collisions : perches et poteaux, brasero, banc, caisses, baquet, mat (on passe sous l'abri).
    python3 tools/bataille/generate_bataille_campement_avance.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_j as bj  # noqa: E402

P = bj.P
NAME = "bataille_campement_avance"
REQUIRED = ("flip_brasier_f0", "flip_brasier_f1", "flip_brasier_f2", "pulse_0", "fx_ember_0", "fx_smoke_0", "wave_0")
BR = (-1.36, 0.84)                       # brasero (x, z)
BR_TOP = 0.78                           # dessus du bassin
SOURCES = ({"p": (BR[0], BR_TOP + 0.35, BR[1]), "r": 2.4, "k": 1.3},)
ZF, ZB = 0.62, -1.12
L_TOP = (-2.02, 2.5, 0.52)              # sommet de la perche gauche
C_TOP = (0.32, 2.82, ZF)                # sommet du poteau avant
S_POS = (1.62, 0.42)                     # mat (lance) de la banniere


def roof_bay(m, bone, name, fa, fb, ba, bb, sag_f, sag_b, n, lining=True):
    """Travee de toit affaissee : bord avant fa -> fb (affaisse de sag_f), bord arriere ba -> bb (sag_b) ; n troncons
    (plans) a angles propres, image continue en u ; doublure dans l'ombre sous le dessus."""
    F = bj.sag_points(fa, fb, sag_f, n)
    B = bj.sag_points(ba, bb, sag_b, n)
    for i in range(n):
        a, b = F[i], F[i + 1]
        down = (B[i] + B[i + 1]) / 2 - (a + b) / 2
        L = float(np.linalg.norm(down)) + 0.08
        sub = (i / n, 0.0, (i + 1) / n, 1.0)
        un = (b - a) / np.linalg.norm(b - a)
        dp = down - un * np.dot(down, un)
        up = 1.0 if np.cross(un, -dp)[1] > 0 else -1.0      # le dessus de la couleur toujours AU-DESSUS
        bj.hang_cloth(m, bone, "%s_%d" % (name, i), a, b, L, "cut_roof", down=tuple(down), off=0.022 * up, sub=sub,
                      wext=0.1)
        if lining:
            bj.hang_cloth(m, bone, "%s_%d_dessous" % (name, i), a, b, L, "cut_roof_in", down=tuple(down),
                          off=-0.022 * up, sub=sub, wext=0.1)
    return [(float(p[0]), float(p[1])) for p in F]


def build():
    m = bj.Model(NAME)
    r = m.root
    rng = random.Random(2040)
    # --- perches et poteaux
    pl = bj.rod(m, r, "perche_g", (-2.12, 0.0, 0.6), L_TOP, w=0.19, mat="bark")
    bj.lash(m, m.detail, "ligature_g", pl[1], pl[2], 0.9, w=0.19)
    m.beam(r, "poteau_av", C_TOP[0] - 0.1, 0.0, ZF - 0.1, C_TOP[0] + 0.1, C_TOP[1] + 0.06, ZF + 0.1)
    m.box(r, "ferrure_av", C_TOP[0] - 0.118, C_TOP[1] - 0.24, ZF - 0.118, C_TOP[0] + 0.118, C_TOP[1] - 0.12,
          ZF + 0.118, "iron")
    for i, (x, h) in enumerate(((-1.15, 2.95), (0.95, 3.0))):
        m.beam(r, "poteau_ar_%d" % i, x - 0.09, 0.0, ZB - 0.09, x + 0.09, h + 0.05, ZB + 0.09)
    m.beam(r, "faitiere_ar", -1.3, 2.95, ZB - 0.07, 1.06, 3.07, ZB + 0.07)
    bj.rod(m, r, "chevron_av", (C_TOP[0], C_TOP[1] - 0.05, ZF), (0.95, 2.98, ZB), w=0.12, mat="beam_h")
    # --- mat : haute lance, traverse, banniere
    sx, sz = S_POS
    with m.prop("mat"):                  # le mat, sa traverse et sa banniere forment un seul objet deplacable
        sp_fr, sp_L = bj.spear(m, r, "lance_mat", (sx, 0.0, sz), (sx, 3.55, sz), w=0.13, tip=0.42)
        m.beam(r, "traverse_banniere", sx - 0.25, 2.92, sz - 0.07, sx + 1.0, 3.04, sz + 0.07)
        m.box(r, "ferrure_mat", sx - 0.09, 2.88, sz - 0.09, sx + 0.09, 3.08, sz + 0.09, "iron")
        bj.lashing(m, m.detail, "ligature_mat", (sx, 2.6, sz), 0.13)
        k = int(bj.banner(m, r, "banniere", sx + 0.2, sx + 0.92, 2.92, 1.4, sz + 0.1, 0).name.split("_")[1]) + 1
    # --- toit de toile affaisse (deux travees), lambrequin avant
    fa, fc = np.array([L_TOP[0] - 0.05, L_TOP[1] + 0.03, L_TOP[2] + 0.05]), np.array([C_TOP[0], C_TOP[1] + 0.03, ZF + 0.05])
    fs = np.array([sx - 0.02, 2.72, sz + 0.12])
    bl, bc, bs = np.array([-1.3, 3.08, ZB - 0.05]), np.array([0.32, 3.12, ZB - 0.05]), np.array([1.12, 3.1, ZB - 0.05])
    f1 = roof_bay(m, r, "toit_g", fa, fc, bl, bc, 0.32, 0.12, 3)
    f2 = roof_bay(m, r, "toit_d", fc, fs, bc, bs, 0.22, 0.08, 2)
    k = bj.valance_run(m, "lambrequin_g", f1, ZF + 0.12, 0.48, "cut_valance", k, per=1)
    k = bj.valance_run(m, "lambrequin_d", f2, max(ZF, sz) + 0.13, 0.45, "cut_valance", k, per=1, mirror=True)
    # fond de toile dans l'ombre entre les poteaux arriere
    m.plane_xy(r, "fond", -1.1, 0.6, 0.9, 2.92, ZB - 0.11, "cut_wall")
    m.plane_xy(r, "fond_ext", -1.1, 0.6, 0.9, 2.92, ZB - 0.14, "cut_wall_out")
    # --- brasero : quatre pieds, entretoises, bassin a rebord, charbon ardent, flammes en images
    bx, bz = BR
    hw, hd = 0.4, 0.3
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        m.box(r, "brasero_pied_%d" % i, bx + dx * hw - 0.045 + dx * 0.02, 0.0, bz + dz * hd - 0.045 + dz * 0.02,
              bx + dx * hw + 0.045 + dx * 0.02, 0.56, bz + dz * hd + 0.045 + dz * 0.02, "iron")
    for i, (a, b, axis) in enumerate((((-hw, -hd), (hw, -hd), 0), ((-hw, hd), (hw, hd), 0), ((-hw, -hd), (-hw, hd), 2),
                                      ((hw, -hd), (hw, hd), 2))):
        if axis == 0:
            m.box(r, "brasero_entretoise_%d" % i, bx + a[0], 0.2, bz + a[1] - 0.025, bx + b[0], 0.27,
                  bz + a[1] + 0.025, "iron")
        else:
            m.box(r, "brasero_entretoise_%d" % i, bx + a[0] - 0.025, 0.21, bz + a[1], bx + a[0] + 0.025,
                  0.28, bz + b[1], "iron")
    # cendrier sombre entre les entretoises et le bassin (les jours du pied restent sombres, jamais des fentes)
    m.box(r, "brasero_cendrier", bx - hw, 0.27, bz - hd, bx + hw, 0.56, bz + hd, "shadow",
          ground=False)
    m.box(r, "brasero_bassin", bx - hw - 0.06, 0.56, bz - hd - 0.06, bx + hw + 0.06, BR_TOP - 0.06, bz + hd + 0.06,
          {"all": "block", "+y": "char"}, ground=False)
    for i, (x0, x1, z0, z1) in enumerate(((-hw - 0.1, hw + 0.1, -hd - 0.1, -hd + 0.0), (-hw - 0.1, hw + 0.1, hd, hd + 0.1),
                                          (-hw - 0.1, -hw, -hd, hd), (hw, hw + 0.1, -hd, hd))):
        m.box(r, "brasero_rebord_%d" % i, bx + x0, BR_TOP - 0.06, bz + z0, bx + x1, BR_TOP + 0.02 * (i % 2),
              bz + z1, "iron", ground=False)
    pu = m.bone("pulse_0", pivot=(bx, BR_TOP, bz))
    bj.embers_bed(m, pu, "brasero_braises", (bx - hw + 0.02, bz - hd + 0.02), (bx + hw - 0.02, bz + hd - 0.02),
                  BR_TOP - 0.06, rng, n=10, s=(0.1, 0.16))
    bj.fire_flip(m, r, "brasier", (bx, BR_TOP - 0.03, bz), h=0.85, w=0.72, frames=3, tongues=2)
    m.fx("fx_ember_0", (bx, BR_TOP + 0.6, bz))
    m.fx("fx_smoke_0", (bx, BR_TOP + 0.95, bz))
    # --- banc, nappe, vivres
    bj.bench(m, r, "banc", (-0.78, 0.08), (0.62, 0.62), h=0.5)
    m.plane_xz(r, "nappe_dessus", -0.55, 0.12, 0.25, 0.66, 0.515, "cut_bench_cloth", sub=(0.0, 0.0, 1.0, 0.4))
    wb = m.bone("wave_%d" % k, pivot=(-0.15, 0.5, 0.67))
    k += 1
    m.plane_xy(wb, "nappe_avant", -0.55, 0.16, 0.25, 0.515, 0.665, "cut_bench_cloth")
    for i, (x, z, a) in enumerate(((-0.42, 0.3, 15), (-0.12, 0.42, -25))):
        with m.prop("miche_%d" % i):
            m.box(r, "miche_%d" % i, x - 0.1, 0.515, z - 0.07, x + 0.1, 0.62, z + 0.07, "bread", rot=bj.rot(y=a))
    with m.prop("jambon_banc"):
        m.box(r, "jambon_banc", 0.33, 0.5, 0.2, 0.55, 0.62, 0.36, "meat", rot=bj.rot(y=30))
    bj.sack(m, r, "sac_banc", (0.12, 0.5, 0.22), w=0.22, h=0.3, d=0.2, yaw=10.0)
    with m.prop("gourde"):
        m.box(r, "gourde", -0.7, 0.5, 0.22, -0.6, 0.66, 0.32, {"all": "iron", "+y": "end"})
    # --- caisses empilees, petite echelle appuyee
    with m.prop("caisses_fond"):
        bj.crate(m, r, "caisse_f0", (-0.95, 0.0, -0.95), (-0.25, 0.6, -0.35), brace="x")
        bj.crate(m, r, "caisse_f1", (-0.85, 0.6, -0.88), (-0.35, 1.05, -0.42), brace=None)
    with m.prop("caisse_f2"):
        bj.crate(m, r, "caisse_f2", (-0.05, 0.0, -0.98), (0.55, 0.5, -0.48), brace=None)
    bj.ladder(m, m.detail, "echelle", (0.76, 0.0, 0.18), (0.62, 1.32, -0.42), w=0.4, rungs=4, rail=0.065, d=0.05)
    bj.sack(m, r, "sac_0", (-1.05, 0.0, -0.2), w=0.32, h=0.46, d=0.28, yaw=-15.0)
    # --- baquet de fleches, tonnelet, caisses, lances appuyees
    bj.barrel(m, r, "baquet", (1.98, 0.0, 0.52), r=0.44, h=0.62)
    bj.patch(m, r, "baquet_herbe", (1.98, 0.52), 0.66, 0.66, y=0.63)
    for i, (x, z, lx, lz) in enumerate(((1.85, 0.42, -6, 4), (2.05, 0.58, 3, -5), (2.18, 0.38, 8, 6))):
        bj.arrow(m, r, "fleche_%d" % i, (x, 0.55, z), lean=(lx, lz), L=0.78)
    bj.grass(m, r, "baquet_touffe", (1.95, 0.6, 0.62), h=0.38, w=0.5)
    bj.barrel(m, r, "tonnelet", (1.05, 0.0, 0.95), r=0.2, h=0.46)
    with m.prop("caisse_d"):
        bj.crate(m, r, "caisse_d", (1.55, 0.0, -0.95), (2.25, 0.5, -0.4), brace="x")
    for i, (a, b) in enumerate((((2.12, 0.04, -1.0), (2.08, 2.0, -1.28)), ((2.48, 0.04, -0.92), (2.44, 1.9, -1.24)))):
        bj.spear(m, r, "lance_%d" % i, a, b, w=0.06, tip=0.28)
    # --- devant : tas de pierres et jambon ; a gauche : caisse de fleches
    bj.stone_pile(m, r, "pierres", (0.62, 1.15), n=6, s=0.3, rng=rng)
    with m.prop("jambon_pierres"):
        m.box(r, "jambon_pierres", 0.85, 0.0, 1.0, 1.12, 0.16, 1.2, "meat", rot=bj.rot(y=-20))
    with m.prop("caisse_fleches"):
        bj.crate(m, r, "caisse_fleches", (-2.45, 0.0, -0.75), (-2.02, 0.4, -0.3), brace=None)
    for i, (x, z) in enumerate(((-2.32, -0.6), (-2.15, -0.45))):
        bj.arrow(m, r, "fleche_caisse_%d" % i, (x, 0.35, z), lean=(4 - 8 * i, 3), L=0.62)
    # --- sol
    bj.patch(m, r, "sol_terre", (0.0, 0.0), 4.9, 3.0, y=0.02, mat="cut_patch_dirt")
    bj.patch(m, r, "sol_eclaire", (BR[0], BR[1] + 0.2), 1.6, 1.1, y=0.045, mat="cut_patch_lit")
    bj.patch(m, r, "sol_herbe_d", (1.6, 1.2), 1.1, 0.7, y=0.06)
    bj.patch(m, r, "sol_herbe_g", (-2.2, -0.9), 0.9, 0.8, y=0.065, flip=True)
    bj.scatter_grass(m, r, "herbe", ((-2.4, 1.2), (-0.6, 1.3), (0.2, 1.35), (1.5, 1.3), (2.45, 1.1), (2.45, -0.2),
                                     (-2.45, 0.3), (-0.3, -1.25)), rng)
    for i, (x, z) in enumerate(((-0.85, 1.2), (1.35, 1.35), (-2.2, 1.3))):
        bj.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.07, 0.1), rng)
    # --- collisions
    p0 = bj.pole_point(pl[1], pl[2], 0.0)
    m.collide((p0[0] - 0.12, 0.0, p0[2] - 0.12, p0[0] + 0.12, 2.4, p0[2] + 0.12))
    m.collide((C_TOP[0] - 0.11, 0.0, ZF - 0.11, C_TOP[0] + 0.11, C_TOP[1], ZF + 0.11))
    for x in (-1.15, 0.95):
        m.collide((x - 0.1, 0.0, ZB - 0.1, x + 0.1, 2.95, ZB + 0.1))
    m.collide((sx - 0.08, 0.0, sz - 0.08, sx + 0.08, 3.5, sz + 0.08))
    m.collide((bx - hw - 0.1, 0.0, bz - hd - 0.1, bx + hw + 0.1, BR_TOP, bz + hd + 0.1))
    m.collide((-0.78, 0.0, 0.08, 0.62, 0.5, 0.62))
    m.collide((-0.95, 0.0, -0.95, 0.55, 1.05, -0.35))
    m.collide((1.54, 0.0, 0.08, 2.42, 0.62, 0.96))
    m.collide((1.55, 0.0, -0.95, 2.25, 0.5, -0.4))
    return m


def main():
    return bj.finish(build(), light=13, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=20, zoom=0.7)


if __name__ == "__main__":
    main()
