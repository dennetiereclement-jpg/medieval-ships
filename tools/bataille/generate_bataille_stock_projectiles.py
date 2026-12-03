"""bataille_stock_projectiles (1.40.0, groupe K, 6 couleurs) : stock de projectiles (case 13 de siege.png).

De gauche a droite : une cuve basse cerclee de fer (herbe sur le couvercle) ; derriere, une haute caisse a coins de
fer coiffee d'une caisse plus petite, un maillet de siege appuye contre elle ; devant, un tas de boulets de pierre
arrondis (six boulets, voxel en gradins ombres) sur un plateau de planches ; au fond, le grand tonneau (le plus haut
du stock) ; devant lui la caisse couverte de la nappe de la couleur (galon or, bas en dents) ; un petit chevalet en T ;
une petite caisse portant un petit tonneau ; un tonneau moyen cercle ; au fond a droite une caisse ouverte d'ou sortent
trois grandes fleches dressees ; a droite un ratelier en chevalets (barre haute, planches inclinees) ou sont
appuyees cinq grandes fleches (fers en
losange d'acier clair, empennage creme). Plaques de mousse et de terre, cailloux, touffes d'herbe jaune-vert.
~5 x 2.8 x 3 blocs. Tissu de la couleur : la nappe. Colliders : chaque tonneau / caisse, le plateau, le ratelier.
    python3 tools/bataille/generate_bataille_stock_projectiles.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

P = bk.P
NAME = "bataille_stock_projectiles"
TRAY = (-1.55, -0.35, 0.18, 1.12)        # plateau des boulets (x0, x1, z0, z1)
CLOTH_CRATE = (-0.78, 0.22, -0.52, 0.32, 1.34)   # caisse a la nappe (x0, x1, z0, z1, h)
RACK = (1.42, 2.58)                      # ratelier : x des deux chevalets


def tray(m, bone, name, x0, x1, z0, z1, th=0.09, rim=0.16, w=0.08):
    bk.beam(m, bone, name, x0 + w, 0.0, z0 + w, x1 - w, th, z1 - w, wood="plank")
    m.box(bone, name + "_rebord_av", x0, 0.0, z1 - w, x1, rim, z1, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    m.box(bone, name + "_rebord_ar", x0, 0.0, z0, x1, rim - 0.02, z0 + w, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    for k, (a, b) in enumerate(((x0, x0 + w), (x1 - w, x1))):
        m.box(bone, "%s_rebord_%d" % (name, k), a, 0.0, z0 + w, b, rim - 0.01, z1 - w,
              {"all": "plank_h", "+z": "wood_end", "-z": "wood_end"})


def build(seed=0, ax=0.0, bz=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(13 + seed)
    # ---- cuve basse a gauche
    bk.barrel(m, r, "cuve", (-2.02, 0.0, 0.52), 0.74, 0.46, hoops=(0.16, 0.7))
    m.collide((-2.48, 0.0, 0.06, -1.56, 0.74, 0.98))
    # ---- haute caisse (coiffee d'une petite caisse) et maillet appuye
    bk.crate(m, r, "caisse_haute", (-1.86, 0.0, -1.0), (-0.86, 1.52, -0.08))
    bk.crate(m, r, "caisse_haute_dessus", (-1.7, 1.52, -0.86), (-1.02, 1.8, -0.24), corners=False)
    m.collide((-1.86, 0.0, -1.0, -0.86, 1.8, -0.08))
    a = np.array([-2.2, 0.0, -0.52])
    b = np.array([-1.83 + ax, 1.3, -0.56])
    bk.rbeam(m, r, "maillet_manche", a + np.array([0, 0.03, 0]), b, 0.07, wood="plank_v")
    fm = bk.Frame(m, b, bk.axis_frame(b - a))
    fm.box(r, "maillet_tete", (-0.13, -0.02, -0.09), (0.13, 0.17, 0.09), {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    fm.box(r, "maillet_frette", (-0.135 + 0.03, 0.035, -0.095), (0.135 - 0.03, 0.115, 0.095), "band")
    # ---- tas de boulets sur plateau
    tray(m, r, "plateau", *TRAY)
    R0 = 0.235
    y0 = 0.09 + R0
    sp = 2 * R0 + 0.01
    cx, cz = (TRAY[0] + TRAY[1]) / 2, (TRAY[2] + TRAY[3]) / 2
    balls = [(cx + (k - 1) * sp, y0, cz + sp / 2 - 0.02) for k in range(3)]
    balls += [(cx + (k - 0.5) * sp, y0, cz - sp / 2 + 0.03) for k in range(2)]
    d = math.sqrt((2 * R0) ** 2 - (sp / 2) ** 2 - (sp / 2) ** 2)
    balls.append((cx - sp / 2 + 0.02, y0 + d, cz + 0.0))
    for i, (x, y, z) in enumerate(balls):
        bk.ball(m, r, "boulet_%d" % i, (x + rng.uniform(-0.01, 0.01), y, z), R0 * rng.uniform(0.97, 1.03),
                yaw=rng.choice((0.0, 14.0, -18.0, 0.0, 24.0)))
    m.collide((TRAY[0], 0.0, TRAY[2], TRAY[1], y0 + d + R0, TRAY[3]))
    # ---- grand tonneau au fond
    bk.barrel(m, r, "grand_tonneau", (-0.04, 0.0, -0.92), 2.1, 0.43, hoops=(0.1, 0.5, 0.86))
    m.collide((-0.47, 0.0, -1.35, 0.39, 2.1, -0.49))
    # ---- caisse a la nappe (tissu de la couleur)
    x0, x1, z0, z1, h = CLOTH_CRATE
    bk.crate(m, r, "caisse_nappe", (x0, 0.0, z0), (x1, h, z1))
    m.collide((x0, 0.0, z0, x1, h, z1))
    nx0, nx1 = x0 + 0.1, x1 - 0.12
    m.plane(r, "nappe_dessus", ((nx0 + nx1) / 2, h + P / 2 + 0.002, (z0 + z1) / 2 + 0.04), (nx1 - nx0, z1 - z0 - 0.02),
            "cut_drape_top", key="+y")
    m.plane(r, "nappe", ((nx0 + nx1) / 2, h + P / 2 - 0.29, z1 + 0.05), (nx1 - nx0, 0.62), "cut_drape")
    m.box(r, "nappe_pli", nx0, h - 0.04, z1 - 0.02, nx1, h + P / 2 + 0.03, z1 + 0.06, {"all": "rope"})
    # ---- chevalet en T (derriere le petit tonneau)
    m.box(r, "chevalet_pied", 0.36, 0.0, -0.2, 0.47, 1.24, -0.09, {"all": "plank_v", "+y": "wood_end"})
    m.box(r, "chevalet_bras", 0.2, 1.06, -0.22, 0.63, 1.15, -0.07, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    m.box(r, "chevalet_tete", 0.34, 1.24, -0.22, 0.49, 1.32, -0.07, {"all": "plank_h", "+y": "wood_end"})
    m.box(r, "chevalet_cale", 0.28, 0.0, -0.26, 0.55, 0.1, -0.03, {"all": "plank_h"})
    # ---- petite caisse et petit tonneau
    bk.crate(m, r, "petite_caisse", (0.02, 0.0, 0.3), (0.6, 0.42, 0.86), corners=False)
    bk.barrel(m, r, "petit_tonneau", (0.3, 0.42, 0.58), 0.5, 0.22, hoops=(0.2, 0.72), hoop_th=1.5 * P)
    m.collide((0.02, 0.0, 0.3, 0.6, 0.92, 0.86))
    # ---- tonneau moyen
    bk.barrel(m, r, "tonneau", (0.95, 0.0, 0.12 + bz), 0.82, 0.32, hoops=(0.14, 0.7))
    m.collide((0.63, 0.0, -0.2 + bz, 1.27, 0.82, 0.44 + bz))
    # ---- caisse ouverte aux grandes fleches dressees (fond a droite)
    bk.crate(m, r, "caisse_fleches", (0.56, 0.0, -1.18), (1.36, 1.28, -0.4), lid=False)
    m.collide((0.56, 0.0, -1.18, 1.36, 1.28, -0.4))
    for k, (bx, bz_, tx, tz, L) in enumerate(((0.76, -0.86, 0.62, -0.92, 1.66), (0.98, -0.7, 1.1, -0.62, 1.52),
                                             (1.2, -0.98, 1.1, -1.24, 1.22))):
        base = np.array([bx, 0.95, bz_])
        tipp = np.array([tx, 0.95 + L, tz])
        bk.bolt(m, r, "fleche_dressee_%d" % k, base, tipp, th=0.075, head=0.4, hw=0.2, fl=0.3, fw=0.18, roll=20 * k,
                turn=9.0 * k)
    # ---- ratelier a chevalets (barre haute) et cinq grandes fleches appuyees, penchees vers la droite
    xa, xb = RACK
    zt, yt = 0.3, 0.95                  # barre haute (les fleches s'y appuient devant)
    for k, x in enumerate((xa, xb)):
        bk.rbeam(m, r, "ratelier_jambe_av_%d" % k, (x, 0.004 + 0.04, 0.92), (x, yt + 0.12, zt - 0.03), 0.09, wood="plank_v")
        bk.rbeam(m, r, "ratelier_jambe_ar_%d" % k, (x + 0.03, 0.004 + 0.04, -0.3), (x + 0.03, yt + 0.1, zt + 0.05), 0.09,
                 wood="plank_v")
    bk.beam(m, r, "ratelier_barre_haute", xa - 0.14, yt - 0.045, zt - 0.05, xb + 0.2, yt + 0.045, zt + 0.05, wood="plank")
    m.collide((xa - 0.14, 0.0, -0.3, xb + 0.14, yt + 0.5, 1.0))
    d = np.array([0.5, 1.0, -0.3])
    d /= np.linalg.norm(d)
    for k in range(5):
        x = xa + 0.16 + k * (xb - xa - 0.32) / 4
        contact = np.array([x, yt, zt + 0.05 + 0.045])
        base = contact - d * ((yt - 0.035) / d[1])
        L = 1.72
        # (1.40.1) fleches paralleles decalees le long de leur axe : douille et ligature inclinees de +-3 deg et fer
        # tourne de 9 deg de plus a chaque fleche, jamais deux faces coplanaires d'une fleche a sa voisine
        bk.bolt(m, r, "fleche_%d" % k, base, base + d * L, th=0.075, head=0.38, hw=0.16, fl=0.34, fw=0.2, roll=8.0,
                turn=9.0 * k, tilt=3.0 if k % 2 else -3.0)
    # planches inclinees du ratelier, juste derriere les fleches (entre elles on voit du bois, jamais le vide)
    e1 = np.array([1.0, 0.0, 0.0])
    e2 = d - np.dot(d, e1) * e1
    e2 /= np.linalg.norm(e2)
    nrm = np.cross(e1, e2)
    p0 = np.array([0.0, yt, zt + 0.05 + 0.045]) - d * ((yt - 0.035) / d[1])
    p1 = np.array([0.0, yt, zt + 0.05 + 0.045])
    Lp = float(np.dot(p1 - p0, e2)) + 0.02
    cy = (p0 + p1) / 2 - nrm * (0.0375 + 0.03) + np.array([0.0, 0.004, 0.0])
    x0p, x1p = xa - 0.36, xb + 0.12
    cy[0] = (x0p + x1p) / 2
    m.rbox(r, "ratelier_planches", cy, (x1p - x0p, Lp, 0.06), {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"},
           np.column_stack([e1, e2, nrm]))
    # ---- herbe sur les couvercles
    for k, (pos, hh) in enumerate((((-2.12, 0.74, 0.44), 0.26), ((-1.86 + 0.05, 0.74, 0.7), 0.2), ((-1.12, 1.8, -0.5), 0.24),
                                   ((-0.86 + 0.05, 1.52, -0.18), 0.22), ((1.18, 1.28, -0.5), 0.26), ((0.62, 1.28, -0.44), 0.22),
                                   ((0.46, 0.42, 0.36), 0.2))):
        bk.tuft(m, dt, "herbe_haut_%d" % k, pos, hh, 0.3, rng, tall=bool(k % 2))
    # ---- sol
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-1.8, 1.08, 1.4, 0.6, "cut_patch_yellow", 8),
                                                  (-0.4, 1.12, 1.4, 0.5, "cut_patch_moss", -10),
                                                  (0.9, 1.2, 1.2, 0.5, "cut_patch_yellow", 15),
                                                  (2.1, 1.25, 1.0, 0.45, "cut_patch_dirt", -5),
                                                  (0.4, 0.9, 0.7, 0.4, "cut_patch_dirt", 25))):
        bk.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.03, 0.022, 0.026, 0.038)[k], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((-2.45, 1.12, 0.14, 20), (-1.2, 1.3, 0.1, -15), (-0.12, 1.25, 0.16, 35),
                                        (0.62, 1.12, 0.1, 0), (1.62, 1.36, 0.12, -25), (2.56, 0.5, 0.11, 10))):
        bk.rock(m, r, "caillou_%d" % k, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw)
    for k, (x, z, tall) in enumerate(((-2.5, 0.95, True), (-1.62, 1.22, False), (-0.6, 1.25, True), (-0.18, 0.62, True),
                                      (0.75, 0.6, False), (1.1, 1.3, True), (2.0, 1.32, False), (2.62, 0.95, True),
                                      (-2.45, -0.3, True), (-0.7, -0.75, False), (1.6, -0.7, True), (2.55, -0.2, True))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.28, 0.42) if tall else rng.uniform(0.18, 0.26), 0.38, rng,
                tall=tall)
    for k, (x, z, yaw) in enumerate(((-1.0, 1.32, 20), (1.45, 1.42, -10))):
        m.plane(dt, "fleurs_%d" % k, (x, 0.094, z), (0.24, 0.18), "cut_flowers", bk._ry(yaw))
    return m


VARIANTS = [dict()] + [dict(seed=k, ax=0.02 * (k % 3), bz=0.02 * (k % 2)) for k in range(1, 30)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=True, yaw=-12, pitch=18)


if __name__ == "__main__":
    main()
