"""bataille_poutre_renforcee (1.40.0, groupe G, element modulaire) : poutre renforcee (case 07).

La poutre du belier (meme fonction batlib_g.ram_beam, memes textures), posee au sol : tronc octogonal en bois dore,
TETE DE FER (manchon octogonal plus large, plaque avant rivetee, collier, bout de bois qui depasse), deux bandes de
fer, bout arriere en bois de bout ; calee sur deux coins de bois, corde nouee autour ; eclats et herbe.
~3 x 0.6 x 0.8 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_poutre_renforcee.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402

P = bg.P
NAME = "bataille_poutre_renforcee"
REQUIRED = ()
R_ = 0.235


def build():
    m = bg.Model(NAME)
    r = m.root
    rh = R_ * 1.28
    y = rh + 0.005
    bg.ram_beam(m, r, "poutre", -1.34, 1.5, (y, 0.0), R_, bands=(0.05, 0.95))
    # coins de bois sous le tronc (le tronc est plus fin que la tete)
    for i, x in enumerate((0.45, 1.25)):
        m.box(r, "coin_%d" % i, x - 0.09, 0, -0.4, x + 0.09, y - R_ + 0.03, 0.4, {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
    # corde nouee autour du tronc, bout qui pend
    bg.octo(m, r, "corde", 0.6, 0.7, (y, 0.0), R_ + 0.02, "rope", inset=1.0 / 32)
    bg.rope_line(m, m.detail, "corde_bout", (0.65, y - 0.02, R_ + 0.03), (0.72, 0.03, R_ + 0.18), n=1)
    for i, (x, z, yaw, L) in enumerate(((-0.6, 0.36, 30.0, 0.16), (1.6, -0.25, -25.0, 0.13))):
        bg.rbox(m, m.detail, "eclat_%d" % i, (x, 0.5 * P + 0.01, z), (L, 1.0 * P, 1.5 * P), {"all": "beam_ol", "+x": "end_o"},
                bg.ry(yaw), ground=True)
    for i, (x, z, s, k) in enumerate(((-0.2, 0.38, 0.26, "grass_a"), (1.0, -0.36, 0.24, "grass_b"),
                                      (-1.2, -0.34, 0.22, "grass_c"), (0.2, -0.38, 0.22, "grass_dry"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=30.0 * i, kind=k)
    m.collide((-1.5, 0.0, -0.32, 1.5, 0.6, 0.32))
    return m


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-26, pitch=22, max_cubes=120)


if __name__ == "__main__":
    main()
