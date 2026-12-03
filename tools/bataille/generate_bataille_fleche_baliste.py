"""bataille_fleche_baliste (1.40.0, groupe G, element modulaire) : grande fleche de baliste (case 04).

Le carreau de la baliste (meme fonction batlib_g.bolt, memes textures), en grand : fut carre en bois clair, DOUILLE
octogonale d'acier clair et son collet, FER en feuille de laurier acere (1.40.1 : deux plans croises a decoupes,
nervure 3D ; lame inclinee de 35 deg), encoche fourchue, EMPENNAGE de 4 plumes rouges dont une creme (plans a
decoupes). Posee INCLINEE : la pointe a laboure le sol (petite motte de terre et cailloux devant elle), l'arriere repose sur un
eclat de poutre ; touffes d'herbe. ~2.5 x 0.5 x 0.6 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_fleche_baliste.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402

P = bg.P
NAME = "bataille_fleche_baliste"
REQUIRED = ()


def build():
    m = bg.Model(NAME)
    r = m.root
    tail = np.array([-1.18, 0.47, -0.06])
    head = np.array([1.2, 0.11, 0.08])
    bg.bolt(m, r, "carreau", tail, head, shaft=0.12, head_len=0.52, vane_len=0.46, vane_h=0.15, roll=0.0,
            blade_roll=35.0)
    # eclat de poutre sous l'arriere (le carreau y repose)
    bg.beam(m, r, "cale", (-0.98, 0.1, -0.32), (-0.82, 0.1, 0.3), 0.2, 0.18, mat="beam_o", split_a=True, split_b=True,
            tip=0.08, seed=3, ground=True)
    # motte de terre labouree devant la pointe, cailloux
    for i, (x, z, sx, sy, sz, yaw) in enumerate(((1.16, 0.08, 0.3, 0.11, 0.26, 12.0), (1.02, 0.12, 0.2, 0.08, 0.3, -20.0),
                                                 (1.3, -0.02, 0.14, 0.05, 0.16, 35.0))):
        bg.rbox(m, r, "motte_%d" % i, (x, sy / 2, z), (sx, sy, sz), "soil", bg.ry(yaw), ground=True)
    bg.rock(m, r, "caillou_0", (0.9, -0.12), (0.1, 0.06, 0.08), yaw=25.0, mat="block")
    bg.rock(m, r, "caillou_1", (1.38, 0.18), (0.08, 0.05, 0.07), yaw=-15.0, mat="block_g")
    for i, (x, z, s, k) in enumerate(((-0.6, 0.2, 0.26, "grass_a"), (0.3, -0.2, 0.22, "grass_c"),
                                      (1.0, -0.24, 0.24, "grass_b"), (-1.1, 0.22, 0.22, "grass_dry"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=30.0 * i, kind=k)
    return m


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-30, pitch=24, max_cubes=120)


if __name__ == "__main__":
    main()
