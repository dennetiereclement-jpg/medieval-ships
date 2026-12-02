"""bataille_roue_cassee (1.39.0, groupe B, element modulaire) : roue de charrette cassee (cases 01 et 20).

La grande roue de la charrette detruite (meme fonction batlib_b.wheel, memes textures) posee DE CHANT et legerement
appuyee en arriere : jante cerclee de fer dont deux troncons manquent en haut a droite (bouts de bois casses),
dix rayons dont deux casses (moignons et echardes) et un absent, moyeu et chapeau d'essieu ; calee au pied par deux
pierres ; troncon de jante et rayon arraches poses au sol, eclats de bois, touffes d'herbe.
~1.3 x 1.3 x 0.4 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_roue_cassee.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_b as bb  # noqa: E402

P = bb.P
NAME = "bataille_roue_cassee"
REQUIRED = ()
TILT = 8.0                      # appui en arriere (haut vers -z)
R_, RIM, TH = 0.55, 3.5 * P, 3 * P


def build():
    m = bb.Model(NAME)
    r = m.root
    a = math.radians(TILT)
    cy = (R_ + RIM / 2) * math.cos(a) + (TH / 2 + 0.5 * P) * math.sin(a) + 0.026
    Rw = bb.rx(-TILT)
    kw = dict(th=TH, rim=RIM, spokes=8, skip_rim=(1, 2), skip_spoke=(5,), broken={0: 0.35, 1: 0.55}, R=Rw)
    cy -= bb.wheel_low((0.0, cy, -0.02), R_, **kw) - 0.004
    bb.wheel(m, r, "roue", (0.0, cy, -0.02), R_, **kw)
    # cales : deux pierres au pied (devant et derriere)
    bb.rock(m, r, "cale_av", (0.12, 0.17), (0.2, 0.12, 0.14), yaw=18.0, mat="block")
    bb.rock(m, r, "cale_ar", (-0.16, -0.2), (0.24, 0.15, 0.16), yaw=-24.0, mat="block_moss")
    # troncon de jante arrache pose a plat, rayon casse au sol, eclats
    bb.rbox(m, r, "jante_tombee", (0.52, 0.09 + 0.5 * P, 0.14), (0.3, 2.5 * P, 3 * P),
            {"all": "rim", "+z": "iron", "+x": "end", "-x": "end"}, bb.ry(-28.0) @ bb.rx(90.0) @ bb.rz(0.0), ground=True)
    bb.beam(m, m.detail, "rayon_tombe", (-0.7, 0.075, 0.2), (-0.3, 0.075, 0.3), 2.25 * P, 1.25 * P, split_b=True, tip=0.08,
            ground=True)
    for i, (x, z, yaw, L) in enumerate(((0.3, 0.2, 40.0, 0.14), (-0.42, -0.12, -15.0, 0.12))):
        bb.rbox(m, m.detail, "eclat_%d" % i, (x, 0.5 * P + 0.01, z), (L, 1.0 * P, 1.5 * P), {"all": "beam_l", "+x": "end"},
                bb.ry(yaw), ground=True)
    # herbe et terre au pied (pas de plateforme)
    bb.debris(m, "terre", 0.0, 0.0, 0.5, 0.18, n=4, seed=3, mats=("soil", "soil", "stone"), hmax=1.25)
    for i, (x, z, s, k) in enumerate(((-0.5, 0.12, 0.3, "grass_a"), (0.42, -0.12, 0.26, "grass_b"),
                                      (0.06, 0.2, 0.22, "grass_c"))):
        bb.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=30.0 * i, kind=k)
    m.collide((-0.62, 0.0, -0.2, 0.62, 1.25, 0.2))
    return m


def main():
    return bb.finish(build(), light=0, required=REQUIRED, variants=bb.PLAIN, yaw=-28, pitch=18, max_cubes=120)


if __name__ == "__main__":
    main()
