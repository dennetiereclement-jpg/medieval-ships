"""bataille_pieu_incline (1.39.0, groupe E, element modulaire) : pieu en bois incline (pieux des cases 6 / 14).

Un grand pieu de la palissade (meme fonction be.stake, memes textures) plante en biais vers l'avant comme une
defense contre la cavalerie : fut de bois, pointe taillee a 4 facettes de bois clair, ligature de corde a mi-hauteur,
motte de terre et cailloux au pied (calage), touffes d'herbe jaune-vert, plaque de mousse.
~0.6 x 2.6 x 1.2 blocs. Colliders : le fut en trois boites etagees. Pas d'os anime.
    python3 tools/bataille/generate_bataille_pieu_incline.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_e as be  # noqa: E402

NAME = "bataille_pieu_incline"
LEAN = 24.0          # vers l'avant (+z)
L, W = 2.76, 0.36


def build(dz=0.0, rk=1.0):
    m = be.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(22)
    f, hs = be.stake(m, r, "pieu", (0.0, -0.5 + dz), L, W, top="point", yaw=4.0, lean=(LEAN, 0.0), wood="wood", rng=rng)
    # ligature de corde a mi-hauteur (deux tours)
    for k, y in enumerate((0.95, 1.08)):
        f.box(r, "ligature_%d" % k, (-W / 2 - 0.022, y, -W / 2 - 0.022), (W / 2 + 0.022, y + 0.06, W / 2 + 0.022), "rope")
    # motte de terre et calage de cailloux au pied
    base = f.pt((0, 0, 0))
    bx, bz = float(base[0]), float(base[2])
    m.box(r, "motte", bx - 0.27, 0.0, bz - 0.24, bx + 0.25, 0.1, bz + 0.3, {"all": "soil", "+y": "moss"})
    m.box(r, "motte_2", bx - 0.18, 0.0, bz - 0.33, bx + 0.2, 0.06, bz - 0.2, "soil")
    for k, (x, z, s, yaw) in enumerate(((-0.24, 0.12, 0.14, 25), (0.22, 0.2, 0.12, -20), (0.05, -0.28, 0.13, 40),
                                        (-0.2, -0.22, 0.1, 10))):
        be.rock(m, r, "caillou_%d" % k, (bx + x * rk, bz + z * rk), (s, s * 0.7, s * 0.8), yaw=yaw)
    be.patch(m, r, "plaque", (bx, bz + 0.15), 0.9, 0.8, y=0.018, mat="cut_patch_moss", yaw=15)
    for k, (x, z, tall) in enumerate(((-0.28, 0.3, True), (0.26, -0.05, False), (0.12, 0.42, True))):
        be.tuft(m, dt, "herbe_%d" % k, (bx + x, 0.0, bz + z), 0.3 if tall else 0.22, 0.34, rng, tall=tall)
    # colliders : le fut en trois boites etagees
    for k in range(3):
        y0, y1 = k * hs / 3, (k + 1) * hs / 3
        cs = be._corners(f.pt((0, (y0 + y1) / 2, 0)), (W, y1 - y0, W), f.R)
        lo, hi = cs.min(0), cs.max(0)
        m.collide((lo[0], max(0.0, lo[1]), lo[2], hi[0], hi[1], hi[2]))
    return m


VARIANTS = [dict()] + [dict(dz=dz, rk=rk) for dz in (0.0, 0.02, -0.02) for rk in (1.0, 1.1, 0.9)]


def main():
    m, _v = be.search(build, VARIANTS)
    return be.finish(m, light=0, variant=False, yaw=-55, pitch=16, max_cubes=120, zoom=1.15)


if __name__ == "__main__":
    main()
