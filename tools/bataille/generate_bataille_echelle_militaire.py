"""bataille_echelle_militaire (1.40.0, groupe H, element modulaire) : echelle militaire (taillee dans les cases 3, 5
et 16 de siege.png : l'echelle des tours de siege).

Echelle d'assaut APPUYEE, inclinee vers l'arriere (pied devant, sommet 0.85 bloc plus loin vers -z) : deux montants
de bois clair, barreaux encastres, ligature de corde a chaque barreau (comme les tours), frettes et CROCHETS de fer au
sommet (pour mordre le haut d'un mur), sabots ferres au pied. Memes pieces et memes textures que les echelles des
tours (batlib_h.ladder, bois "lwood"). Au pied : plaque de terre, deux touffes d'herbe.
~1 x 3.3 x 1.1 blocs. Pas d'os anime.
LADDERS : on y grimpe (volume du sol au sommet, dossier cote mur, a l'arriere) ; posee contre un mur, elle permet
d'y monter. Pas d'autre collider (pieces fines).
    python3 tools/bataille/generate_bataille_echelle_militaire.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_h as bh  # noqa: E402

NAME = "bataille_echelle_militaire"
FOOT = (0.0, 0.0, 0.42)
TOP = (0.0, 3.12, -0.42)


def build(dz=0.0):
    m = bh.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(28)
    bh.ladder(m, r, "echelle", np.array(FOOT) + np.array([0, 0.0, dz]), TOP, (1.0, 0, 0), width=0.7, rail=0.13,
              rail_d=0.1, rung=0.085, step=0.4, first=0.34, wood="lwood", lash_every=1, hooks=True, feet=True,
              extra=0.0)
    bh.patch(m, r, "plaque", (0.0, 0.42), 1.0, 0.7, y=0.02, mat="cut_patch_dirt", yaw=8)
    for k, (x, z) in enumerate(((-0.42, 0.62), (0.45, 0.25))):
        bh.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.24, 0.34), 0.36, rng, tall=k == 0)
    m.ladder((-0.42, 0.0, -0.46, 0.42, 3.3, 0.52))
    return m


VARIANTS = [dict(), dict(dz=0.01), dict(dz=-0.012)]


def main():
    m, _v = bh.search(build, VARIANTS)
    return bh.finish(m, light=0, variant=False, yaw=-38, pitch=14, zoom=1.25, icon_yaw=-40, icon_pitch=16,
                     max_cubes=120)


if __name__ == "__main__":
    main()
