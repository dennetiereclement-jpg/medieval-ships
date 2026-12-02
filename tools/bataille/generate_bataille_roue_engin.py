"""bataille_roue_engin (1.40.0, groupe G, element modulaire) : roue d'engin de siege (cases 01 et 05).

La roue de la baliste et du belier (meme fonction batlib_g.siege_wheel, memes textures), en grand : jante de 12
troncons en bois dore cerclee d'un bandage de fer clair, 8 gros rayons, fond sombre entre les rayons, moyeu
octogonal et long chapeau d'essieu en fer. Posee DE CHANT, legerement appuyee en arriere, calee au pied par deux
coins de bois ; bout d'essieu casse passe dans le moyeu ; eclats, terre et touffes d'herbe au pied.
~1.4 x 1.4 x 0.5 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_roue_engin.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402

P = bg.P
NAME = "bataille_roue_engin"
REQUIRED = ()
TILT = 7.0                      # appui en arriere (haut vers -z)
R_ = 0.56                       # rayon du milieu de la jante (diametre exterieur ~1.4)


def build():
    m = bg.Model(NAME)
    r = m.root
    a = math.radians(TILT)
    Rw = bg.rx(-TILT)
    _parts, c = bg.siege_wheel(m, r, "roue", (0.0, 0.8, -0.02), R_, R=Rw, phase=11.25)
    # bout d'essieu casse qui traverse le moyeu (derriere), bout eclate
    back = c + Rw @ bg.np.array([0, 0, -0.42])
    bg.beam(m, r, "essieu", tuple(c + Rw @ bg.np.array([0, 0, 0.1])), tuple(back), 0.13, 0.13, mat="beam_od",
            split_b=True, tip=0.1, seed=4)
    # coins de bois au pied (devant et derriere), un peu tournes
    for i, (z, yaw, s) in enumerate(((0.24, 14.0, 1), (-0.27, -10.0, -1))):
        cb = m.bone("coin_%d" % i, pivot=(0.05 * s, 0, z), rot=bg.ry(yaw))
        m.box(cb, "coin_%d" % i, -0.17 + 0.05 * s, 0, z - 0.08, 0.17 + 0.05 * s, 0.11, z + 0.08,
              {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
        m.box(cb, "coin_%d_haut" % i, -0.12 + 0.05 * s, 0.11, z - 0.06 - 0.02 * s, 0.12 + 0.05 * s, 0.17, z + 0.06 - 0.02 * s,
              {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    # eclats de bois, terre et herbe au pied (pas de plateforme)
    for i, (x, z, yaw, L) in enumerate(((0.45, 0.22, 35.0, 0.16), (-0.5, -0.15, -20.0, 0.13))):
        bg.rbox(m, m.detail, "eclat_%d" % i, (x, 0.5 * P + 0.01, z), (L, 1.0 * P, 1.5 * P), {"all": "beam_ol", "+x": "end_o"},
                bg.ry(yaw), ground=True)
    bg.debris(m, "terre", 0.0, 0.0, 0.6, 0.2, n=4, seed=9, mats=("soil", "soil", "stone"), hmax=1.25)
    for i, (x, z, s, k) in enumerate(((-0.55, 0.12, 0.3, "grass_a"), (0.5, -0.1, 0.26, "grass_b"),
                                      (0.15, 0.22, 0.22, "grass_c"), (-0.2, -0.24, 0.24, "grass_dry"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=25.0 * i, kind=k)
    m.collide((-0.7, 0.0, -0.25, 0.7, 1.35, 0.25))
    return m


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-28, pitch=16, max_cubes=120)


if __name__ == "__main__":
    main()
