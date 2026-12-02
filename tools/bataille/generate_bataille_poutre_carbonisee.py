"""bataille_poutre_carbonisee (1.39.0, groupe D, element modulaire) : poutre carbonisee.

Une poutre de l'epave en feu (case 19 de bataille.png) : longue poutre de bois brule (ecailles noires, aretes de
cendre), bouts ECLATES en esquilles de longueurs inegales (bois brun-orange dedans), couchee de biais et relevee a
droite sur un troncon brule pose en travers ; quelques braises qui couvent encore dans les fentes du dessus (os
pulse_0) ; eclats charbonneux et cendres au pied. ~2.5 x 0.8 x 1 blocs.
    python3 tools/bataille/generate_bataille_poutre_carbonisee.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_poutre_carbonisee"
REQUIRED = ("pulse_0",)


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(24)
    pul = m.bone("pulse_0")
    # troncon en travers sous le bout droit, puis la poutre qui s'y appuie
    bd.charred_beam(m, r, "troncon", (0.78, 0.135, 0.36), (0.7, 0.135, -0.38), w=0.26, h=0.26, roll=2.0, rng=rng,
                    glow_bone=pul, embers=0)
    bd.charred_beam(m, r, "poutre", (-1.15, 0.13, 0.28), (1.12, 0.41, -0.18), w=0.27, h=0.25, roll=-6.0, rng=rng,
                    glow_bone=pul, embers=3)
    # eclats charbonneux, cendres
    for i, (x, z, s, a) in enumerate(((-0.55, -0.3, 0.14, 20), (0.2, 0.42, 0.12, -35), (-0.95, 0.55, 0.1, 50),
                                      (1.05, 0.3, 0.11, 10))):
        with m.prop("eclat_%d" % i):
            m.box(m.detail, "eclat_%d" % i, x - s, 0.0, z - s * 0.45, x + s, s * 0.55, z + s * 0.45,
                  {"all": "char", "+x": "burnt_end", "-x": "burnt_end"}, rot=bd.rot(y=a))
    bd.patch(m, m.detail, "cendres", (0.0, 0.05), 2.4, 1.1, y=0.012, mat="cut_patch_ash")
    bd.grass(m, m.detail, "herbe_0", (-1.2, 0.0, -0.25), h=0.2, w=0.26, rng=rng)
    bd.grass(m, m.detail, "herbe_1", (0.4, 0.0, -0.45), h=0.16, w=0.22, rng=rng)
    m.collide((-1.15, 0.0, -0.4, 1.15, 0.45, 0.45))
    return m


def main():
    return bd.finish(build(), light=0, required=REQUIRED, yaw=-24, pitch=26, zoom=0.75, icon_zoom=0.7)


if __name__ == "__main__":
    main()
