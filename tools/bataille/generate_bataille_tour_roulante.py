"""bataille_tour_roulante (1.40.0, groupe H, 6 couleurs) : tour de siege roulante (case 5 de siege.png).

Tour de charpente a FRUIT (elle s'affine en montant) bardee de planches jointives cloutees, sur quatre grosses roues a
rayons cerclees de fer (essieux selon x : elle roule vers l'avant, +z). De bas en haut : jupe de planches verticales
derriere les roues (poteaux d'angle droits, plancher bas sombre), ceinture basse de grosses poutres aux bouts qui
depassent (platines de fer rivetees), premier etage en planches qui suivent le fruit (planches grises delavees ca et
la, bande de fer cloutee), ceinture du milieu, etage haut avec une trappe ferree sur la face avant, ceinture haute ;
poteaux d'angle penches qui finissent en merlons ; merlons de bois sur le pourtour du sommet ; plateforme haute
(plancher de planches) ou l'on monte par l'ECHELLE appuyee au flanc droit (+x, vers l'avant) ; banniere de la couleur
(epees croisees, bas dechire) pendue a une hampe horizontale tenue par deux potences, sur le flanc droit vers
l'arriere. Au pied : herbes jaune-vert, plaques de terre et de mousse, cailloux, cales de pierre sous l'echelle.
~4.6 x 6.4 x 4.4 blocs (echelle et banniere comprises).

Vue de reference (case 5) = le flanc droit (+x) : roues de face, echelle a gauche (vers l'avant), banniere a droite.
Os : roue_0..3 (pivot = centre du moyeu, animation `roues`), wavez_0 (banniere, ondule autour de son bord haut).
Animation `roues` (loop, 2 s : les quatre roues font un tour, sens de la marche vers +z), evenements `wheel`.
Colliders : corps de la tour par etages (on se tient au pied), plateforme haute et parapet (merlons) avec une breche
a l'arrivee de l'echelle ; LADDERS : l'echelle, du sol a la plateforme (+0.2) -> la plateforme haute est praticable.
    python3 tools/bataille/generate_bataille_tour_roulante.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_h as bh  # noqa: E402

P = bh.P
NAME = "bataille_tour_roulante"
REQUIRED = ("wavez_0", "roue_0", "roue_1", "roue_2", "roue_3")
H_SK = 1.75                     # demi-largeur de la jupe (face des planches)
Y1, Y2, Y3, Y4 = 2.1, 3.85, 4.1, 5.45   # etages a fruit : y bas / haut du premier, y bas / haut du second
K = -0.19                       # fruit (variation de la demi-largeur par bloc de hauteur)
H1 = 1.72                       # demi-largeur en Y1


def hw(y):
    return H1 + K * (y - Y1)


WR = 0.66                       # rayon de roue (milieu de la jante)
RIM = 0.27                      # jante epaisse (bandage de fer large, comme la case 5)
SEG2 = (2 * WR * math.tan(math.radians(15)) + RIM * 0.9) / 2
REACH = math.hypot(WR + RIM / 2, SEG2)          # rayon des coins de la jante
WY = REACH + 0.004                               # hauteur des moyeux (un coin touche le sol)
PHASE = 270.0 - math.degrees(math.atan2(SEG2, WR + RIM / 2)) - 240.0   # un coin de jante pointe vers le bas
WX = 2.11                       # plan median des roues
WZ = 1.3                        # moyeux avant / arriere
LADDER_FOOT = (2.82, 0.0, 0.64)
LADDER_TOP = (1.33, 5.95, 0.64)
TOP = 5.72                      # dessus de la ceinture haute (plateforme praticable)


def hubs():
    return [((sx * WX, WY, sz * WZ), sx) for sx in (1, -1) for sz in (1, -1)]


def build(seed=0, lad=0.0, post=0.0, wdx=0.0, lz=0.0):
    m = bh.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(5 + seed)
    tw = bh.wood_mat("twood", "x")
    tz = bh.wood_mat("twood", "z")
    # ---------------- roues (os mobiles pivotant sur le moyeu) et essieux
    for k, (c, sx) in enumerate(hubs()):
        wb = m.moving("roue_%d" % k, pivot=c)
        c = (c[0] + sx * wdx, c[1], c[2])
        wb.pivot = tuple(float(v) for v in c)
        bh.wheel(m, wb, "roue_%d" % k, c, WR, th=3.5 * P, rim=RIM, hub=0.22, R=bh._ry(90 * sx), phase=PHASE,
                 backing=True)
    for k, sz in enumerate((1, -1)):
        m.box(r, "essieu_%d" % k, -1.98, WY - 0.08, sz * WZ - 0.08, 1.98, WY + 0.08, sz * WZ + 0.08,
              {"all": "twood_h", "+x": "wood_end", "-x": "wood_end"})
    # ---------------- jupe de planches verticales (alignees), poteaux d'angle droits, plancher bas
    n = 11
    for face, (ax, sg) in (("+x", (0, 1)), ("-x", (0, -1)), ("+z", (2, 1)), ("-z", (2, -1))):
        for i in range(n):
            off = (P / 2) * (i % 2)
            a = -H_SK + 2 * H_SK * i / n
            b = -H_SK + 2 * H_SK * (i + 1) / n + (0.03 if i < n - 1 else 0.0)
            th0, th1 = H_SK + off, H_SK + 0.085 + off
            if ax == 0:
                x0, x1 = (th0, th1) if sg > 0 else (-th1, -th0)
                lo, hi = (x0, 0.3, a), (x1, 1.8, b)
            else:
                z0, z1 = (th0, th1) if sg > 0 else (-th1, -th0)
                lo, hi = (a, 0.3, z0), (b, 1.8, z1)
            out = face
            faces = {"all": "plank_v", out: bh.plank_face(rng.randrange(12), 1.5, "plank_v", rng.randrange(0, 40)),
                     "-y": "wood_end", "+y": "wood_end",
                     {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}[face]: "dplank_v"}
            m.box(r, "jupe_%s_%d" % (face[1] + ("p" if face[0] == "+" else "m"), i), *lo, *hi, faces, ground=False)
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        m.box(r, "poteau_bas_%d" % k, sx * (1.68 - post), 0.22, sz * (1.70 - post), sx * (1.92 + post), 1.8,
              sz * (1.98 + post),
              {"all": "twood_v", "+y": "wood_end", "-y": "wood_end"}, ground=False)
    m.box(r, "plancher_bas", -1.76, 0.3, -1.76, 1.76, 0.4, 1.76, {"all": "dplank_h"}, ground=False)
    # ---------------- ceinture basse (bouts qui depassent), platines de fer
    m.box(r, "ceinture1_av", -1.99, 1.7, 1.74, 1.99, 2.1, 2.02, tw, ground=False)
    m.box(r, "ceinture1_ar", -1.99, 1.7, -2.02, 1.99, 2.1, -1.74, tw, ground=False)
    m.box(r, "ceinture1_d", 1.74, 1.74, -2.18, 1.93, 2.14, 2.18, tz, ground=False)
    m.box(r, "ceinture1_g", -1.93, 1.74, -2.18, -1.74, 2.14, 2.18, tz, ground=False)
    for k, z in enumerate((-1.3, 0.0, 1.3)):
        m.box(r, "platine1_d_%d" % k, 1.91, 1.8, z - 0.14, 1.96, 2.09, z + 0.14, "bracket", ground=False)
        m.box(r, "platine1_g_%d" % k, -1.96, 1.8, z - 0.14, -1.91, 2.09, z + 0.14, "bracket", ground=False)
    for k, x in enumerate((-1.3, 0.0, 1.3)):
        m.box(r, "platine1_av_%d" % k, x - 0.14, 1.76, 2.0, x + 0.14, 2.05, 2.05, "bracket", ground=False)
        m.box(r, "platine1_ar_%d" % k, x - 0.14, 1.76, -2.05, x + 0.14, 2.05, -2.0, "bracket", ground=False)
    # ---------------- etages a fruit : planches en eventail (gris delave ca et la), bandes de fer cloutees
    walls = []
    for face in ("+x", "-x", "+z", "-z"):
        walls += bh.plank_wall(m, r, "mur1_%s" % face.replace("+", "p").replace("-", "m"), face, Y1 - 0.05, Y2 + 0.05,
                               hw(Y1 - 0.05), hw(Y2 + 0.05), 10, seed=seed)
        walls += bh.plank_wall(m, r, "mur2_%s" % face.replace("+", "p").replace("-", "m"), face, Y3 - 0.05, Y4 + 0.05,
                               hw(Y3 - 0.05), hw(Y4 + 0.05), 9, seed=seed + 1)
    grey = {"mur1_px_2", "mur1_px_3", "mur1_px_7", "mur2_px_5", "mur1_pz_4", "mur2_mx_2", "mur1_mz_6", "mur2_pz_1"}
    for b in walls:
        if b.name in grey:
            f = b.faces["+z"]
            U, V, w, h = f[0]
            U0, V0, _a, _b = bh.atlas().regions["plank_v"]
            G0, GV, _c, _d = bh.atlas().regions["gplank_v"]
            b.faces["+z"] = ((G0 + (U - U0), GV + (V - V0), w, h), "@")
    for face in ("+x", "-x", "+z", "-z"):
        y = 2.95
        h = hw(y)
        bh_ = 0.135
        out_v = bh.wall_point(face, 0, 1, 0) - bh.wall_point(face, 0, 0, 0)
        nrm = out_v - K * np.array([0, 1.0, 0])
        nrm /= np.linalg.norm(nrm)
        R = np.column_stack([np.cross(np.array([0, 1.0, 0]), out_v), np.cross(nrm, np.cross(np.array([0, 1.0, 0]), out_v)), nrm])
        c = bh.wall_point(face, y, h, 0.0) + nrm * (bh_ + 0.0175)
        m.rbox(r, "bande_%s" % face.replace("+", "p").replace("-", "m"), c, (2 * h - 0.1, 0.1, 0.035), "iron", R)
    # ---------------- ceinture du milieu et ceinture haute (bouts qui depassent), platines
    for lvl, (y0, y1, h, ext) in enumerate(((3.82, 4.12, hw(3.97), 0.32), (5.4, TOP, hw(5.56), 0.26))):
        e = h + ext
        m.box(r, "ceinture%d_av" % (lvl + 2), -e, y0, h - 0.02, e, y1, h + 0.24, tw, ground=False)
        m.box(r, "ceinture%d_ar" % (lvl + 2), -e, y0, -h - 0.24, e, y1, -h + 0.02, tw, ground=False)
        m.box(r, "ceinture%d_d" % (lvl + 2), h - 0.02, y0 + 0.03, -e, h + 0.24, y1 + 0.03, e, tz, ground=False)
        m.box(r, "ceinture%d_g" % (lvl + 2), -h - 0.24, y0 + 0.03, -e, -h + 0.02, y1 + 0.03, e, tz, ground=False)
        for k, s_ in enumerate((-1, 1)):
            q = s_ * (h - 0.25)
            m.box(r, "platine%d_d_%d" % (lvl + 2, k), h + 0.22, y0 + 0.07, q - 0.12, h + 0.27, y1 - 0.02, q + 0.12,
                  "bracket", ground=False)
            m.box(r, "platine%d_av_%d" % (lvl + 2, k), q - 0.12, y0 + 0.04, h + 0.22, q + 0.12, y1 - 0.05, h + 0.27,
                  "bracket", ground=False)
            m.box(r, "platine%d_g_%d" % (lvl + 2, k), -h - 0.27, y0 + 0.07, q - 0.12, -h - 0.22, y1 - 0.02, q + 0.12,
                  "bracket", ground=False)
            m.box(r, "platine%d_ar_%d" % (lvl + 2, k), q - 0.12, y0 + 0.04, -h - 0.27, q + 0.12, y1 - 0.05, -h - 0.22,
                  "bracket", ground=False)
    # ---------------- poteaux d'angle penches (suivent le fruit), finis en merlons
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        a = np.array([sx * (hw(1.9) + 0.06), 1.9, sz * (hw(1.9) + 0.06)])
        b = np.array([sx * (hw(6.35) + 0.06), 6.35, sz * (hw(6.35) + 0.06)])
        bh.rbeam(m, r, "poteau_%d" % k, a, b, 0.28, mat={"all": "twood_v", "+y": "wood_end", "-y": "wood_end"})
    # ---------------- merlons du sommet (breche a l'arrivee de l'echelle : flanc droit, vers l'avant)
    hT = hw(5.56)
    for k, (face, s_) in enumerate((("+x", -0.42), ("-x", -0.42), ("-x", 0.42), ("+z", -0.42), ("+z", 0.42),
                                     ("-z", -0.42), ("-z", 0.42))):
        hgt = 0.62 if k % 2 else 0.54
        if face in ("+x", "-x"):
            sg = 1 if face == "+x" else -1
            x0, x1 = sorted((sg * (hT - 0.05), sg * (hT + 0.28)))
            m.box(r, "merlon_%d" % k, x0, TOP + 0.03, s_ - 0.22, x1, TOP + 0.03 + hgt, s_ + 0.22,
                  {"all": "twood_v", "+y": "wood_end"}, ground=False)
        else:
            sg = 1 if face == "+z" else -1
            z0, z1 = sorted((sg * (hT - 0.05), sg * (hT + 0.28)))
            m.box(r, "merlon_%d" % k, s_ - 0.22, TOP, z0, s_ + 0.22, TOP + hgt, z1,
                  {"all": "twood_v", "+y": "wood_end"}, ground=False)
    # ---------------- plancher de la plateforme haute (planches alternees)
    m.box(r, "plancher_haut", -hT, 5.5, -hT + 0.01, hT, 5.61, hT - 0.01, {"all": "plank_h", "+y": "plank_v"},
          ground=False)
    # ---------------- trappe ferree sur la face avant (etage haut)
    y = 4.75
    h = hw(y)
    nrm = np.array([0, -K, 1.0]) / np.linalg.norm([0, -K, 1.0])
    Rf = np.column_stack([np.array([1.0, 0, 0]), np.cross(nrm, [1.0, 0, 0]), nrm])
    c = np.array([0.0, y, h]) + nrm * (0.135 + 0.03)
    m.rbox(r, "trappe", c, (0.86, 0.95, 0.06), {"all": "gplank_v", "+z": "plank_v"}, Rf)
    for k, dy in enumerate((-0.28, 0.28)):
        m.rbox(r, "trappe_ferrure_%d" % k, c + Rf[:, 1] * dy + nrm * 0.045, (0.8, 0.08, 0.03), "iron", Rf)
    m.rbox(r, "trappe_anneau", c + nrm * 0.05 + Rf[:, 0] * 0.28, (0.08, 0.12, 0.04), "iron", Rf)
    # ---------------- echelle appuyee au flanc droit (vers l'avant), jusqu'a la plateforme
    foot = np.array(LADDER_FOOT) + np.array([lad, 0, lz])
    bh.ladder(m, r, "echelle", foot, np.array(LADDER_TOP) + np.array([0, 0, lz]), (0, 0, 1.0), width=0.7, rail=0.13, rail_d=0.1, rung=0.085,
              step=0.4, first=0.34, wood="lwood", lash_every=3, extra=0.12, missing=(14,))
    for k, dz in enumerate((-0.42, 0.42)):        # cales de pierre au pied de l'echelle
        bh.rock(m, r, "cale_%d" % k, (foot[0] + 0.1, foot[2] + dz), (0.2, 0.12, 0.17), yaw=20 - 40 * k)
    # ---------------- banniere : hampe horizontale sur deux potences, flanc droit vers l'arriere
    ZB = -0.5
    XB = 1.85
    YB = 5.3
    for k, z in enumerate((ZB - 0.36, ZB + 0.36)):
        m.box(r, "potence_%d" % k, hw(5.35) + 0.05, YB + 0.0, z - 0.045, XB + 0.07, YB + 0.09, z + 0.045,
              {"all": "twood_h", "+x": "wood_end"}, ground=False)
    m.box(r, "hampe", XB - 0.035, YB - 0.035, ZB - 0.68, XB + 0.035, YB + 0.035, ZB + 0.68,
          {"all": "twood_h", "+z": "gold", "-z": "gold"}, ground=False)
    wv = m.bone("wavez_0", pivot=(XB, YB, ZB))
    m.plane(wv, "banniere", (XB + 0.0, YB - 1.3, ZB), (1.18, 2.6), "cut_banner_a", key="+x")
    # ---------------- sol : plaques, cailloux, herbes
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((2.3, 0.2, 1.1, 2.8, "cut_patch_dirt", 0), (-2.2, -0.3, 1.0, 2.6, "cut_patch_moss", 5),
                                                  (0.3, 2.25, 2.6, 0.9, "cut_patch_moss", -6), (-0.4, -2.2, 2.4, 0.9, "cut_patch_dirt", 8))):
        bh.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034)[k % 2], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((2.45, -0.35, 0.16, 20), (2.35, 2.25, 0.13, -15), (-2.4, 0.4, 0.15, 35),
                                        (-0.9, 2.3, 0.12, 0), (1.1, -2.3, 0.14, -25), (-2.3, -2.2, 0.13, 10))):
        bh.rock(m, r, "caillou_%d" % k, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw)
    bh.tuft_ring(m, dt, "herbe", ((2.75, 0.55), (2.6, -0.9), (2.7, 2.35), (-2.55, 0.1), (-2.5, 1.9), (1.2, 2.35),
                                 (-1.4, 2.3), (0.4, -2.35), (-2.6, -1.5), (2.55, -2.0), (0.0, 2.45)), rng)
    # ---------------- colliders (corps par etages, plateforme, parapet a breche) et echelle praticable
    m.collide((-1.92, 0.0, -1.92, 1.92, 2.14, 1.92))
    m.collide((-1.74, 2.14, -1.74, 1.74, 3.0, 1.74))
    m.collide((-1.55, 3.0, -1.55, 1.55, 4.15, 1.55))
    m.collide((-1.3, 4.15, -1.3, 1.3, TOP, 1.3))
    m.collide((1.0, TOP, -1.3, 1.3, TOP + 0.62, 0.24))             # parapet droit, breche z 0.24 -> 1.0
    m.collide((1.0, TOP, 1.0, 1.3, TOP + 0.62, 1.3))
    m.collide((-1.3, TOP, -1.3, -1.0, TOP + 0.62, 1.3))
    m.collide((-1.0, TOP, 1.0, 1.0, TOP + 0.62, 1.3))
    m.collide((-1.0, TOP, -1.3, 1.0, TOP + 0.62, -1.0))
    m.collide((1.3, TOP - 0.22, 0.24, 1.92, TOP, 1.04))      # palier en haut de l'echelle
    m.ladder((1.92, 0.0, 0.24, 2.78, TOP + 0.2, 1.04))
    return m


def add_anims(m):
    keys = [(t, (bh.rx_bb(360.0 * t / 2.0), 0, 0)) for t in (0.0, 0.5, 1.0, 1.5, 2.0)]
    m.anim("roues", "loop", 2.0, {"roue_%d" % k: {"rotation": keys} for k in range(4)},
           events=[(0.0, "wheel"), (1.0, "wheel")])


VARIANTS = [dict(lz=-0.07, wdx=0.01), dict(lz=-0.04), dict(lz=0.04), dict(lz=0.06, post=0.015), dict(lz=-0.02, lad=0.03)]


def main():
    m, _v = bh.search(build, VARIANTS)
    add_anims(m)
    wheel_cam = bh._cam_at((WX, WY + 0.1, WZ), 70, 12, 3.2, fov=34)
    return bh.finish(m, light=0, variant=True, required=REQUIRED, yaw=68, pitch=15, zoom=0.86, icon_yaw=60,
                     icon_pitch=20, max_cubes=600, checks=(bh.check_pivots("roue_", 4, 2.0, WR),),
                     frames=(("roues", (0.0, 0.25, 0.5), wheel_cam),))


if __name__ == "__main__":
    main()
