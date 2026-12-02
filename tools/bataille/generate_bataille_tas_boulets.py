"""bataille_tas_boulets (1.40.0, groupe K, element modulaire) : tas de boulets (taille dans la case 13 de siege.png).

Neuf boulets de pierre arrondis (trois gradins en croix ombres : calotte sombre, panse en degrade, calotte claire a
reflet) : six en lit du bas (3 x 2) et deux poses dans les creux, sur un plateau de planches a rebords (comme le plateau du stock de projectiles) ; un boulet a roule au pied du plateau. Touffes d'herbe jaune-vert,
plaques de mousse, cailloux.
~2 x 1.2 x 1.6 blocs. Collider : le plateau et le tas. Pas d'os anime.
    python3 tools/bataille/generate_bataille_tas_boulets.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_tas_boulets"
TRAY = (-0.96, 0.96, -0.64, 0.64)      # plateau (x0, x1, z0, z1)
TH = 0.09                             # epaisseur du fond
RIM = 0.17                            # hauteur des rebords


def tray(m, bone, name, x0, x1, z0, z1, th=TH, rim=RIM, w=0.08):
    """Plateau de planches a rebords (fond en planches en long, quatre rebords, pieds de bout clair)."""
    bk.beam(m, bone, name, x0 + w, 0.0, z0 + w, x1 - w, th, z1 - w, wood="plank")
    m.box(bone, name + "_rebord_av", x0, 0.0, z1 - w, x1, rim, z1, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    m.box(bone, name + "_rebord_ar", x0, 0.0, z0, x1, rim - 0.02, z0 + w, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    for k, (a, b) in enumerate(((x0, x0 + w), (x1 - w, x1))):
        m.box(bone, "%s_rebord_%d" % (name, k), a, 0.0, z0 + w, b, rim - 0.01, z1 - w,
              {"all": "plank_h", "+z": "wood_end", "-z": "wood_end"})


def build(seed=0, dr=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(23 + seed)
    tray(m, r, "plateau", *TRAY)
    R0 = 0.29 + dr
    y0 = TH + R0
    sp = 2 * R0 + 0.01
    balls = []
    # lit du bas : 3 x 2 boulets ; dessus : deux boulets dans les creux de quatre
    for k in range(3):
        for q in (-1, 1):
            balls.append(((k - 1) * sp, y0, q * sp / 2))
    d = math.sqrt((2 * R0) ** 2 - 2 * (sp / 2) ** 2)
    for k in (-1, 1):
        balls.append((k * sp / 2, y0 + d, 0.0))
    for i, (x, y, z) in enumerate(balls):
        rr = R0 * rng.uniform(0.95, 1.04)
        bk.ball(m, r, "boulet_%d" % i, (x + rng.uniform(-0.015, 0.015), y + (rr - R0), z + rng.uniform(-0.015, 0.015)), rr,
                yaw=rng.choice((0.0, 0.0, 12.0, -16.0, 22.0)))
    # boulet qui a roule au pied du plateau
    bk.ball(m, r, "boulet_roule", (0.74, R0 * 0.9, 0.86), R0 * 0.9, yaw=-25.0)
    m.collide((TRAY[0], 0.0, TRAY[2], TRAY[1], y0 + d + R0 * 0.8, TRAY[3]))
    # sol : plaques, cailloux, herbes
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-0.6, 0.62, 0.9, 0.5, "cut_patch_moss", 10),
                                                  (0.55, 0.66, 0.8, 0.45, "cut_patch_yellow", -15),
                                                  (0.0, -0.66, 1.2, 0.4, "cut_patch_dirt", 5))):
        bk.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.03, 0.022)[k], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((-0.95, 0.66, 0.12, 20), (0.35, 0.74, 0.09, -15), (1.0, -0.3, 0.1, 35))):
        bk.rock(m, r, "caillou_%d" % k, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw)
    for k, (x, z, tall) in enumerate(((-0.98, 0.3, True), (-0.5, 0.66, False), (0.15, 0.68, True), (1.02, 0.38, True),
                                      (0.98, -0.5, False), (-1.0, -0.45, True), (0.0, TH + 0.02, None))):
        if tall is None:
            continue
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.26, 0.36) if tall else rng.uniform(0.18, 0.24), 0.36,
                rng, tall=tall)
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 12)] + [dict(seed=k, dr=0.01) for k in range(6)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=False, yaw=-25, pitch=24, max_cubes=120)


if __name__ == "__main__":
    main()
