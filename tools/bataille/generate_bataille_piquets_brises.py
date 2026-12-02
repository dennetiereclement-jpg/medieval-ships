"""bataille_piquets_brises (1.39.0, groupe E, 6 couleurs) : piquets brises (case 6 de bataille.png).

Palissade de douze pieux tailles en pointe claire (gradins de bois taille a vif), deux troncons : a gauche sept
pieux plus bas (un pieu casse au bout eclate, un pieu penche en arriere, le premier penche vers l'exterieur), a droite
cinq grands pieux (un mince en retrait, le dernier penche vers l'exterieur). Trois traverses clouees devant les pieux
(basse et milieu sur toute la longueur, haute sur le troncon droit), ligatures de corde jaune (bande + brin en
diagonale) et ferrures sombres aux croisements. Tissus de la couleur : grande toile pliee sur la traverse du milieu a
gauche (embleme d'epees croisees), bande drapee sur la traverse haute et deux bannieres a epees croisees a droite,
deux lambeaux noues aux pieux. Mottes de terre au pied des pieux, plaques de mousse et de terre, cailloux, herbes
jaune-vert, petits champignons blancs.
~5 x 2.8 x 1.2 blocs. Os : wave_0 (grande toile), wave_1 / wave_2 (bannieres), wave_3 / wave_4 (lambeaux).
Colliders : chaque pieu (son fut), les trois traverses.
    python3 tools/bataille/generate_bataille_piquets_brises.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_e as be  # noqa: E402

P = be.P
NAME = "bataille_piquets_brises"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4")
Z0, Z1 = 0.14, 0.27                 # traverses devant les pieux (demi-profondeur des pieux ~0.17)
RB = (0.50, 0.64)                   # traverse basse
RM = (1.00, 1.15)                   # traverse du milieu
RH = (1.84, 1.98)                   # traverse haute (troncon droit)
XH = (0.46, 2.6)                    # etendue de la traverse haute
# pieux : (x, longueur, section, bout, inclinaison avant/arriere, inclinaison laterale, rotation, bois, z)
STAKES = [
    (-2.30, 1.98, 0.36, "point", 1.5, 4.0, 0, "gwood", 0.0),
    (-1.88, 2.05, 0.35, "point", 0.0, 0.0, 2, "wood", 0.0),
    (-1.45, 2.24, 0.37, "point", -1.0, 0.0, 0, "wood", 0.0),
    (-1.02, 1.42, 0.36, "broken", -6.0, 0.0, 0, "gwood", 0.0),
    (-0.58, 2.28, 0.37, "point", 1.0, 0.0, 0, "wood", 0.0),
    (-0.16, 1.72, 0.32, "point", -9.0, 0.0, 0, "wood", -0.02),
    (0.26, 2.12, 0.36, "point", 1.5, 0.0, 0, "gwood", 0.0),
    (0.72, 2.76, 0.39, "point", 0.0, 0.0, 2, "wood", 0.0),
    (1.12, 2.30, 0.26, "point", -3.0, 0.0, 0, "gwood", -0.1),
    (1.50, 2.60, 0.38, "point", 1.0, 0.0, -2, "wood", 0.0),
    (1.94, 2.48, 0.38, "point", -1.0, 0.0, 0, "wood", 0.0),
    (2.38, 2.22, 0.36, "point", 2.0, -6.0, 0, "gwood", 0.0),
]
IRON = {(0, "m"), (4, "m"), (6, "m"), (11, "m"), (7, "b")}     # ferrures au lieu des ligatures
CLOTH_L = (-2.44, -1.30)            # grande toile (x) sur la traverse du milieu
BAN = ((1.20, 0.58, 0.98, "cut_banner_a"), (1.92, 0.56, 1.32, "cut_banner_b"))   # (x, largeur, hauteur, sprite)


def hidden(x, y):
    """Le croisement (x, y) est-il cache par un tissu (on n'y met pas de ligature) ?"""
    if CLOTH_L[0] - 0.05 < x < CLOTH_L[1] + 0.05 and y < RM[1] + 0.1:
        return True
    if y > RH[0] - 0.05 and XH[0] < x:
        return True
    for bx, bw, bh, _s in BAN:
        if abs(x - bx) < bw / 2 + 0.05 and RH[0] - bh < y:
            return True
    return False


def build(dz=0.0, mound=1.0, shift=0.0):
    m = be.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(6)
    frames = []
    # ---- pieux
    for i, (x, h, w, top, ax, az, yaw, wood, z) in enumerate(STAKES):
        x += shift * (1 if i % 2 else -1) * (i in (5, 8))
        f, hs = be.stake(m, r, "pieu_%d" % i, (x, z + dz * (i % 2)), h, w, top=top, yaw=yaw, lean=(ax, az), wood=wood,
                         rng=rng, shards=5, shard_h=0.32)
        frames.append((f, hs, x, w, ax))
        # collider : le fut (boite englobante)
        cs = be._corners(f.pt((0, hs / 2, 0)), (w, hs, w), f.R)
        lo, hi = cs.min(0), cs.max(0)
        m.collide((lo[0], 0.0, lo[2], hi[0], hi[1], hi[2]))
    # ---- planches de fond derriere les jours entre les pieux (on y voit du bois sombre, pas le vide)
    for i in range(len(frames) - 1):
        xa = frames[i][2] + frames[i][3] / 2
        xb = frames[i + 1][2] - frames[i + 1][3] / 2
        top = RH[1] + 0.04 if xa > XH[0] else RM[1] + 0.12
        m.box(r, "fond_%d" % i, xa - 0.04, 0.0, -0.13, xb + 0.04, top, -0.07, {"all": "dwood_v", "+y": "wood_end"})
    # ---- traverses (devant les pieux) et ligatures / ferrures
    rails = (("b", RB, -2.55, 2.62), ("m", RM, -2.55, 2.62), ("h", RH, XH[0], XH[1]))
    for key, (y0, y1), x0, x1 in rails:
        be.beam(m, r, "traverse_" + key, x0, y0, Z0, x1, y1, Z1, wood="wood")
        m.collide((x0, y0, Z0, x1, y1, Z1))
    for i, (f, hs, x, w, ax) in enumerate(frames):
        for key, (y0, y1), x0, x1 in rails:
            if not (x0 < x < x1) or hidden(x, (y0 + y1) / 2) or y1 > hs - 0.05:
                continue
            yc = (y0 + y1) / 2
            if (i, key) in IRON:
                m.box(r, "ferrure_%d%s" % (i, key), x - 0.075, y0 - 0.035, Z0 + 0.02, x + 0.075, y1 + 0.035, Z1 + 0.03, "iron")
                continue
            if abs(ax) > 2.0:
                continue
            sz = float(f.pt((0, yc - f.o[1], 0))[2])
            m.box(r, "ligature_%d%s" % (i, key), x - 0.055, y0 - 0.03, sz - w / 2 - 0.025, x + 0.055, y1 + 0.03, Z1 + 0.025,
                  "rope")
            for k, a in enumerate((40, -40)):
                m.rbox(r, "brin_%d%s%d" % (i, key, k), (x, yc, Z1 + 0.012 + 0.025 * k), (0.045, (y1 - y0) + 0.07, 0.05),
                       "rope", be._rz(a))
    # ---- grande toile pliee sur la traverse du milieu (a gauche)
    cx, cw = (CLOTH_L[0] + CLOTH_L[1]) / 2, CLOTH_L[1] - CLOTH_L[0]
    ytop, zc = RM[1] + 0.03, Z1 + 0.035
    w0 = m.bone("wave_0", pivot=(cx, ytop, zc))
    m.plane(w0, "toile_g", (cx, ytop - 0.53, zc), (cw, 1.06), "cut_cloth_big")
    m.plane(r, "toile_g_pli", (cx, RM[1] + 0.025, (Z0 + zc) / 2), (cw, zc - Z0), "cut_cloth_fold", key="+y")
    # ---- bande drapee sur la traverse haute et bannieres
    zd = Z1 + 0.06
    dw = XH[1] - XH[0] - 0.06
    m.plane(r, "drape", ((XH[0] + XH[1]) / 2, RH[1] + 0.04 - 0.18, zd), (dw, 0.36), "cut_cloth_drape")
    m.plane(r, "drape_pli", ((XH[0] + XH[1]) / 2, RH[1] + 0.025, (Z0 + zd) / 2), (dw, zd - Z0), "cut_cloth_fold", key="+y")
    zb = Z1 + 0.03
    for k, (bx, bw, bh, spr) in enumerate(BAN):
        yt = RH[1] - 0.02
        wb = m.bone("wave_%d" % (k + 1), pivot=(bx, yt, zb))
        m.plane(wb, "banniere_%d" % k, (bx, yt - bh / 2, zb), (bw, bh), spr)
    # ---- lambeaux noues aux pieux 5 et 7 (noeud de corde autour du fut, ruban qui pend devant)
    for k, (i, yk, L) in enumerate(((4, 1.68, 0.5), (6, 1.6, 0.44))):
        f, hs, x, w, ax = frames[i]
        f.box(r, "noeud_%d" % k, (-w / 2 - 0.022, yk - 0.03, -w / 2 - 0.022), (w / 2 + 0.022, yk + 0.025, w / 2 + 0.022), "rope")
        pt = f.pt((0.02, yk - f.o[1], w / 2 + 0.045))
        ws = m.bone("wave_%d" % (k + 3), pivot=tuple(pt))
        m.plane(ws, "lambeau_%d" % k, (pt[0], pt[1] - L / 2, pt[2]), (0.13, L), "cut_strip")
    # ---- sol : mottes au pied des pieux, plaques, cailloux, herbes, champignons
    for i, (f, hs, x, w, ax) in enumerate(frames):
        hx = w / 2 + rng.uniform(0.04, 0.09) * mound
        hz = w / 2 + rng.uniform(0.06, 0.12) * mound
        hy = (0.06, 0.08, 0.1, 0.12)[i % 4]
        oz = float(f.pt((0, 0.0, 0))[2])
        m.box(r, "motte_%d" % i, x - hx, 0.0, oz - hz, x + hx, hy, oz + hz, {"all": "soil", "+y": "moss" if i % 3 else "soil"})
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-1.7, 0.42, 1.4, 0.8, "cut_patch_moss", 8), (0.1, 0.5, 1.3, 0.7, "cut_patch_dirt", -12),
                                                  (1.6, 0.45, 1.5, 0.8, "cut_patch_moss", 20), (-0.7, -0.45, 1.3, 0.7, "cut_patch_dirt", 5),
                                                  (1.3, -0.48, 1.2, 0.6, "cut_patch_moss", -6), (2.3, 0.62, 0.7, 0.5, "cut_patch_mud", 30))):
        be.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034, 0.046)[k % 3], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((-2.1, 0.48, 0.16, 20), (-1.25, 0.52, 0.11, -15), (-0.35, 0.5, 0.14, 35),
                                        (0.48, 0.55, 0.12, 0), (1.25, 0.5, 0.17, -25), (2.05, 0.46, 0.12, 10),
                                        (-1.6, -0.42, 0.13, 15), (0.9, -0.4, 0.15, -30), (2.55, 0.25, 0.1, 40))):
        be.rock(m, r, "caillou_%d" % k, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw)
    for k, (x, z, tall) in enumerate(((-2.55, 0.35, True), (-1.95, 0.4, False), (-0.95, 0.38, True), (-0.2, 0.42, False),
                                      (0.5, 0.38, True), (1.05, 0.4, False), (1.75, 0.36, True), (2.6, 0.45, True),
                                      (-1.3, -0.3, True), (0.2, -0.32, True), (1.7, -0.3, False), (2.3, -0.25, True))):
        be.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.26, 0.42) if tall else rng.uniform(0.18, 0.26), 0.4, rng,
                tall=tall)
    for k, (x, z, yaw) in enumerate(((-1.62, 0.36, 10), (-0.38, 0.32, -20), (0.95, 0.34, 15), (2.15, 0.33, -10))):
        m.plane(dt, "champignons_%d" % k, (x, 0.09 + 0.004, z), (0.22, 0.18), "cut_mush", be._ry(yaw))
    return m


VARIANTS = [dict()] + [dict(dz=dz, mound=mo, shift=s) for s in (0.0, 0.02, -0.02) for dz in (0.0, 0.02, -0.02)
                       for mo in (1.0, 0.7)]


def main():
    m, _v = be.search(build, VARIANTS)
    return be.finish(m, light=0, variant=True, required=REQUIRED, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
