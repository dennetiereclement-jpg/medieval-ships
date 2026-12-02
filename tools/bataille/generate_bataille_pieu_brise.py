"""bataille_pieu_brise (1.39.0, groupe E, element modulaire) : pieu brise (le pieu casse de la case 6).

Moignon de pieu de la palissade (meme fonction be.stake, memes textures) casse a hauteur de hanche : bout eclate en
echardes claires de hauteurs inegales, cassure claire, ligature de corde lachee ; le morceau casse git au pied (bout
eclate, pointe taillee) ; motte de terre, cailloux, herbes, petits champignons.
~0.6 x 1.4 x 0.6 blocs. Collider : le moignon. Pas d'os anime.
    python3 tools/bataille/generate_bataille_pieu_brise.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_e as be  # noqa: E402

NAME = "bataille_pieu_brise"
W = 0.38


def build(dz=0.0, rk=1.0, seed=23):
    m = be.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(seed)
    f, hs = be.stake(m, r, "pieu", (0.0, dz), 1.38, W, top="broken", yaw=3.0, lean=(-3.0, 2.0), wood="gwood", rng=rng,
                     shards=6, shard_h=0.36)
    f.box(r, "ligature", (-W / 2 - 0.022, 0.62, -W / 2 - 0.022), (W / 2 + 0.022, 0.69, W / 2 + 0.022), "rope")
    # le morceau casse, couche au pied (bout eclate vers le moignon, pointe taillee de l'autre cote)
    R = be.rot(y=-62.0) @ be._rz(-90.0)
    g = be.Frame(m, (0.12, 0.0, 0.3), R)
    lift = -g.min_y((0, 0.32, 0), (0.24, 0.64, 0.24)) + 0.004
    g.o[1] = lift
    g.box(r, "morceau", (-0.12, 0.0, -0.12), (0.12, 0.42, 0.12), be.wood_mat("gwood", "y", end="split_top"))
    be.tip(g, r, "morceau_pointe", 0.42, 0.24, 0.24, 0.3, "tip")
    # sol
    m.box(r, "motte", -0.29, 0.0, -0.27 + dz, 0.27, 0.08, 0.26 + dz, {"all": "soil", "+y": "moss"})
    for k, (x, z, s, yaw) in enumerate(((-0.3, 0.2, 0.13, 25), (0.3, -0.18, 0.11, -15), (-0.22, -0.3, 0.12, 40))):
        be.rock(m, r, "caillou_%d" % k, (x * rk, z * rk), (s, s * 0.7, s * 0.8), yaw=yaw)
    be.patch(m, r, "plaque", (0.0, 0.05), 0.85, 0.8, y=0.018, mat="cut_patch_dirt", yaw=-10)
    for k, (x, z, tall) in enumerate(((-0.3, -0.05, True), (0.28, 0.12, False), (-0.1, 0.36, False))):
        be.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), 0.3 if tall else 0.2, 0.32, rng, tall=tall)
    m.plane(dt, "champignons", (-0.12, 0.094, 0.3), (0.22, 0.18), "cut_mush", be._ry(-15))
    cs = be._corners(f.pt((0, hs / 2, 0)), (W, hs, W), f.R)
    lo, hi = cs.min(0), cs.max(0)
    m.collide((lo[0], 0.0, lo[2], hi[0], hi[1], hi[2]))
    return m


VARIANTS = [dict()] + [dict(dz=dz, rk=rk, seed=s) for s in (23, 24) for dz in (0.0, 0.02) for rk in (1.0, 1.1)]


def main():
    m, _v = be.search(build, VARIANTS)
    return be.finish(m, light=0, variant=False, yaw=-30, pitch=20, max_cubes=120, zoom=1.15)


if __name__ == "__main__":
    main()
