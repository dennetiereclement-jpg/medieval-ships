"""bataille_contrepoids (1.40.0, groupe F, element modulaire) : contrepoids de trebuchet (case 01).

La caisse de contrepoids du trebuchet (meme fonction batlib_f.counterweight, memes textures) posee au sol : evasee
en trois etages de planches verticales, bandages et ferrures de fer, pierres qui depassent du haut ; ses quatre
CHAINES (batlib_f.chain) remontent des coins vers un gros anneau de levage a crochet, pret a etre hisse ; touffes
d'herbe et cailloux au pied.
~1.3 x 1.4 x 1.3 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_contrepoids.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_contrepoids"
REQUIRED = ()
TOP = 0.95
RING = 1.3


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(27)
    corners = bf.counterweight(m, r, "caisse", (0.0, TOP, 0.0), wtop=1.2, h=TOP, corners=True)
    # anneau de levage (quatre barres) et crochet
    s, t = 0.11, 0.035
    m.box(r, "anneau_av", -s, RING - t, s - t, s, RING + t, s + t, "iron", ground=False)
    m.box(r, "anneau_ar", -s, RING - t, -s - t, s, RING + t, -s + t, "iron", ground=False)
    m.box(r, "anneau_g", -s - t, RING - t + 0.005, -s + t, -s + t, RING + t - 0.005, s - t, "iron", ground=False)
    m.box(r, "anneau_d", s - t, RING - t + 0.005, -s + t, s + t, RING + t - 0.005, s - t, "iron", ground=False)
    m.box(r, "crochet", -0.025, RING + t - 0.01, -0.025, 0.025, RING + 0.12, 0.025, "iron", ground=False)
    m.box(r, "crochet_bec", -0.025, RING + 0.08, 0.02, 0.025, RING + 0.12, 0.09, "iron", ground=False)
    for i, c in enumerate(corners):
        end = (0.09 * (1 if c[0] > 0 else -1), RING - 0.02, 0.09 * (1 if c[2] > 0 else -1))
        bf.chain(m, r, "chaine_%d" % i, [c, end], link=0.14, w=0.08, t=0.035)
    bf.rock(m, m.detail, "caillou_0", (0.72, 0.3), (0.12, 0.07, 0.1), yaw=20.0, mat="block_g")
    bf.rock(m, m.detail, "caillou_1", (-0.66, -0.5), (0.1, 0.06, 0.09), yaw=-35.0, mat="block")
    for i, (x, z, s_, k) in enumerate(((-0.7, 0.5, 0.26, "grass_a"), (0.68, -0.55, 0.24, "grass_b"), (0.3, 0.72, 0.2, "grass_c"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s_, yaw=rng.uniform(0, 90), kind=k)
    m.collide((-0.62, 0.0, -0.62, 0.62, TOP + 0.05, 0.62))
    return m


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.PLAIN, yaw=-30, pitch=22, max_cubes=120)


if __name__ == "__main__":
    main()
