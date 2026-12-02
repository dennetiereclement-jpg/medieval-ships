"""bataille_atelier_reparation (1.40.0, groupe J, 6 couleurs) : atelier de reparation (case 12 de siege.png).

Atelier de charpentier sous un auvent : charpente de six poteaux equarris (ferrures de fer aux tetes), poutres
avant / arriere / de cote ; auvent de la couleur en deux travees affaissees qui penchent vers l'avant, lambrequin
avant en dents dechirees qui pend en festons entre les poteaux (wave_), lambrequins de cote (wavez_). A gauche, un
poteau a banniere (traverse en T, banniere de la couleur aux epees croisees qui ondule, wave_) planté dans un tas de
caisses et de bois. Dessous : grande roue a rayons a bandage de fer appuyee contre une pile de planches et de
caisses ; etabli massif a gauche duquel pend une nappe de lin a l'ecusson de la couleur (wave_), couvert d'outils
(scie, marteau, ciseau, maillet), de cales et de planchettes ; pile de bois equarri au fond ; lanterne de fer
suspendue a la poutre avant par une chaine (sway_0, flicker_0, fx_flame_0) qui eclaire l'etabli (lumiere cuite) ;
rondin, hache, cailloux, herbes, terre battue.
~5.6 x 3.4 x 3.2 blocs. Os : wave_* (lambrequins, banniere, nappe), wavez_0..1, sway_0, flicker_0, fx_flame_0.
light 12. Collisions : poteaux, etabli, piles, roue, poteau a banniere (on passe sous l'auvent).
    python3 tools/bataille/generate_bataille_atelier_reparation.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_j as bj  # noqa: E402

P = bj.P
NAME = "bataille_atelier_reparation"
REQUIRED = ("wave_0", "wavez_0", "sway_0", "flicker_0", "fx_flame_0")
ZF, ZB = 0.78, -1.18                 # poteaux avant / arriere
XS = (-1.55, 0.38, 2.42)             # poteaux gauche / milieu / droit
HF, HB = 2.62, 2.86                  # hauteur des poteaux avant / arriere
LAMP_HOOK = (1.72, HF - 0.08, ZF)


def build():
    m = bj.Model(NAME)
    r = m.root
    rng = random.Random(1240)
    # --- charpente : poteaux, ferrures, poutres
    posts = []
    for i, x in enumerate(XS):
        for j, (z, h) in enumerate(((ZF, HF), (ZB, HB))):
            m.beam(r, "poteau_%d%d" % (i, j), x - 0.1, 0.0, z - 0.1, x + 0.1, h + 0.08, z + 0.1)
            m.box(r, "ferrure_%d%d" % (i, j), x - 0.118, h - 0.2, z - 0.118, x + 0.118, h - 0.08, z + 0.118, "iron")
            m.box(r, "socle_%d%d" % (i, j), x - 0.13, 0.0, z - 0.13, x + 0.13, 0.1, z + 0.13, "iron")
            posts.append((x, z, h))
    m.beam(r, "poutre_avant", XS[0] - 0.2, HF - 0.08, ZF - 0.075, XS[2] + 0.2, HF + 0.07, ZF + 0.075)
    m.beam(r, "poutre_arriere", XS[0] - 0.2, HB - 0.08, ZB - 0.075, XS[2] + 0.2, HB + 0.07, ZB + 0.075)
    for i, x in enumerate(XS):
        bj.rod(m, r, "chevron_%d" % i, (x, HB + 0.1, ZB - 0.15), (x, HF + 0.1, ZF + 0.15), w=0.13, mat="beam_h")
    for i, x in enumerate(XS):           # ferrures d'angle (plaques cloutees) aux tetes avant
        m.box(r, "plaque_%d" % i, x - 0.16, HF - 0.1, ZF + 0.075, x + 0.16, HF + 0.1, ZF + 0.105, "iron")
    # --- auvent : deux travees affaissees qui penchent vers l'avant, lambrequins
    zb, zf = ZB - 0.22, ZF + 0.24
    for i, (x0, x1) in enumerate(((XS[0] - 0.22, XS[1] + 0.02), (XS[1] - 0.02, XS[2] + 0.22))):
        bj.roof_sag_z(m, r, "toit_%d" % i, (zb, HB + 0.26), (zf, HF + 0.22), x0, x1, sag=0.2, n=3, flip=bool(i),
                      top="cut_canopy", under="cut_canopy_in")
    k = 0
    for i, (x0, x1) in enumerate(((XS[0] - 0.24, XS[1]), (XS[1], XS[2] + 0.24))):
        pts = bj.sag_points((x0, HF + 0.24, 0.0), (x1, HF + 0.24, 0.0), 0.14, 3)
        k = bj.valance_run(m, "lambrequin_%d" % i, [(float(p[0]), float(p[1])) for p in pts], zf + 0.03, 0.55,
                           "cut_valance", k, per=1, mirror=bool(i))
    bj.side_valance(m, "lambrequin_cote_g", XS[0] - 0.25, HF + 0.24, zb + 0.1, zf, 0.45, "cut_valance", 0)
    bj.side_valance(m, "lambrequin_cote_d", XS[2] + 0.25, HF + 0.24, zb + 0.1, zf, 0.5, "cut_valance", 1,
                    sub=(1.0, 0.0, 0.0, 1.0))
    # --- poteau a banniere (traverse en T) dans un tas de caisses et de bois
    BX, BZ = -2.52, 0.66
    with m.prop("poteau_banniere"):
        m.beam(r, "poteau_banniere", BX - 0.1, 0.0, BZ - 0.1, BX + 0.1, 3.2, BZ + 0.1)
        m.beam(r, "traverse_banniere", BX - 0.48, 2.62, BZ - 0.07, BX + 0.48, 2.76, BZ + 0.07)
        m.box(r, "ferrure_banniere", BX - 0.118, 2.58, BZ - 0.118, BX + 0.118, 2.8, BZ + 0.118, "iron")
        m.box(r, "chapeau_banniere", BX - 0.13, 3.2, BZ - 0.13, BX + 0.13, 3.3, BZ + 0.13, "iron")
        for i, x in enumerate((BX - 0.41, BX + 0.41)):
            m.box(r, "embout_%d" % i, x - 0.06, 2.6, BZ - 0.09, x + 0.06, 2.78, BZ + 0.09, "brass")
    k = bj.banner(m, r, "banniere", BX - 0.36, BX + 0.36, 2.6, 1.42, BZ + 0.15, k).name
    k = int(k.split("_")[1]) + 1
    with m.prop("caisse_banniere"):
        bj.crate(m, r, "caisse_banniere", (BX - 0.4, 0.0, BZ - 0.55), (BX - 0.03, 0.36, BZ - 0.12), brace=None)
    bj.barrel(m, r, "tonneau_banniere", (BX + 0.36, 0.0, BZ - 0.3), r=0.24, h=0.5)
    for i, (x, z, a) in enumerate(((BX - 0.12, BZ + 0.55, 25), (BX + 0.62, BZ + 0.5, -15))):
        with m.prop("cale_%d" % i):
            m.box(r, "cale_%d" % i, x - 0.12, 0.0, z - 0.09, x + 0.12, 0.14, z + 0.09, "planks", rot=bj.rot(y=a))
    # --- pile de planches et caisses derriere la roue
    bj.plank_stack(m, r, "planches", -1.4, 0.15, 0.0, -0.95, -0.35, 6, rng)
    with m.prop("caisses_fond"):
        bj.crate(m, r, "caisse_f0", (-1.42, 0.54, -1.08), (-0.82, 1.06, -0.52), brace="x")
        bj.crate(m, r, "caisse_f1", (-0.7, 0.54, -0.98), (-0.2, 0.94, -0.5), brace=None)
    for i in range(3):
        bj.log(m, r, "poutre_fond_%d" % i, (-0.55 + 0.02 * i, 0.94 + 0.17 * i, -0.78), 1.1 - 0.15 * i, 0.085,
               yaw=4.0 * (i - 1))
    # --- grande roue a rayons appuyee contre la pile
    bj.wheel(m, r, "roue", (-0.78, 0.82, 0.2), 0.6, R=bj.rot(x=-12.0, y=12.0), spokes=8, n_rim=12, rim=5 * P)
    # --- etabli, nappe, outils
    bj.table(m, r, "etabli", (0.68, -0.4), (2.25, 0.5), h=0.86, top_th=0.13, leg=0.15)
    m.plane_xz(r, "nappe_dessus", 0.78, -0.05, 1.48, 0.52, 0.875, "cut_bench_cloth", sub=(0.0, 0.0, 1.0, 0.35))
    wb = m.bone("wave_%d" % k, pivot=(1.13, 0.86, 0.53))
    k += 1
    m.plane_xy(wb, "nappe_avant", 0.78, 0.32, 1.48, 0.875, 0.535, "cut_bench_cloth")
    bj.saw(m, r, "scie", (1.85, 0.86, 0.1), yaw=-18.0, L=0.48)
    bj.hammer(m, r, "marteau", (1.25, 0.875, -0.18), yaw=35.0, L=0.4, s=1.0)
    with m.prop("ciseau"):
        m.box(r, "ciseau", 1.6, 0.86, 0.33, 1.84, 0.895, 0.36, {"all": "beam_h", "+x": "steel"}, rot=bj.rot(y=-10))
    with m.prop("maillet"):
        m.box(r, "maillet_tete", 2.0, 0.86, -0.28, 2.14, 1.0, -0.12, {"all": "end", "+x": "end"}, rot=bj.rot(y=20))
    for i, (x, z, w, h, d) in enumerate(((0.95, -0.28, 0.22, 0.16, 0.18), (1.5, -0.3, 0.3, 0.1, 0.14),
                                         (1.62, 0.2, 0.16, 0.12, 0.12))):
        with m.prop("cale_etabli_%d" % i):
            m.box(r, "cale_etabli_%d" % i, x - w / 2, 0.86, z - d / 2, x + w / 2, 0.86 + h, z + d / 2,
                  {"all": "planks", "+y": "end"}, rot=bj.rot(y=12.0 * (i - 1)))
    # pile de bois equarri au fond de l'etabli
    for i, (x0, x1, y0, y1, z0, z1) in enumerate(((0.9, 1.5, 0.0, 0.42, -1.12, -0.62), (1.55, 2.04, 0.0, 0.36, -1.1, -0.66),
                                                  (1.0, 1.95, 0.42, 0.62, -1.06, -0.7), (1.15, 1.7, 0.62, 0.9, -1.02, -0.72))):
        with m.prop("bois_fond"):
            m.box(r, "bois_fond_%d" % i, x0, y0, z0, x1, y1, z1, {"all": "planks", "+x": "end", "-x": "end"})
    # --- lanterne suspendue a la poutre avant
    lc = bj.lantern(m, r, "lanterne", LAMP_HOOK, 0, scale=1.12, hang=True, chain=0.14)
    # --- sol : terre battue, rondin, hache, cailloux, herbes
    bj.patch(m, r, "sol_terre", (0.0, 0.0), 5.2, 2.9, y=0.02, mat="cut_patch_dirt")
    bj.patch(m, r, "sol_herbe_g", (-2.2, 1.15), 1.0, 0.7, y=0.06)
    bj.patch(m, r, "sol_herbe_d", (2.2, 1.1), 0.9, 0.7, y=0.065, flip=True)
    bj.log(m, r, "rondin", (-0.25, 0.0, 1.05), 0.7, 0.11, yaw=12.0)
    with m.prop("hache"):
        m.box(r, "hache_manche", 0.2, 0.0, 0.95, 0.68, 0.05, 1.0, {"all": "beam_h", "+x": "end", "-x": "end"},
              rot=bj.rot(y=-30))
    for i, (x, z) in enumerate(((0.55, 1.2), (-1.1, 1.2), (1.9, 1.25), (-2.0, 1.25))):
        bj.rock(m, r, "caillou_%d" % i, (x, z), (0.13, 0.08, 0.11), rng)
    bj.scatter_grass(m, r, "herbe", ((-2.5, 1.0), (-1.75, 1.3), (-0.6, 1.3), (0.9, 1.35), (2.5, 0.95), (2.5, -0.9),
                                     (-2.5, -0.8), (1.6, 1.32)), rng)
    # --- collisions
    for (x, z, h) in posts:
        m.collide((x - 0.12, 0.0, z - 0.12, x + 0.12, h, z + 0.12))
    m.collide((BX - 0.4, 0.0, BZ - 0.55, BX + 0.6, 0.5, BZ - 0.06))
    m.collide((BX - 0.11, 0.0, BZ - 0.11, BX + 0.11, 3.2, BZ + 0.11))
    m.collide((0.68, 0.0, -0.4, 2.25, 0.86, 0.5))
    m.collide((-1.42, 0.0, -1.08, 0.15, 1.06, -0.35))
    m.collide((0.9, 0.0, -1.12, 2.2, 0.9, -0.62))
    m.collide((-1.3, 0.0, -0.05, -0.26, 1.35, 0.3))
    return m, lc


def main():
    m, lc = build()
    src = ({"p": (lc[0], lc[1], lc[2]), "r": 2.3, "k": 1.15},)
    return bj.finish(m, light=12, required=REQUIRED, sources=src, yaw=-16, pitch=20, zoom=0.62)


if __name__ == "__main__":
    main()
