"""bataille_bouclier_<couleur> (1.39.0, groupe D, element modulaire, 6 couleurs) : bouclier abandonne.

Le bouclier de l'obstacle anti-cavalerie (case 14 de bataille.png) : bouclier rectangulaire de planches, face peinte
de la couleur de la variante (rouge sombre, bleu sombre, vert militaire, beige, noir, blanc sale ; peinture rayee,
ecaillee, boueuse en bas), cerclage d'acier rivete aux coins renforces, bande verticale et traverse de laiton, umbo
central ; poignee de cuir au revers. Il est appuye, incline vers l'arriere, contre un pieu brise ; touffes d'herbe
et cailloux au pied. ~1 x 1.1 x 0.6 blocs. Aucune animation.
    python3 tools/bataille/generate_bataille_bouclier.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_bouclier"


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(27)
    bd.shield(m, r, "bouclier", (0.0, 0.0, 0.12), yaw=-6.0, lean=17.0, W=0.72, H=1.04)
    # pieu brise derriere, contre lequel le bouclier s'appuie (bout eclate)
    with m.prop("pieu"):
        bd.stick(m, r, "pieu", (0.12, 0.0, -0.3), (0.14, 0.72, -0.31), 0.13, kind="pole")
        for i, (dx, dz, h) in enumerate(((-0.03, -0.03, 0.08), (0.035, 0.02, 0.13), (0.0, 0.035, 0.05))):
            m.box(r, "pieu_esquille_%d" % i, 0.13 + dx - 0.03, 0.72, -0.31 + dz - 0.03, 0.13 + dx + 0.03, 0.72 + h,
                  -0.31 + dz + 0.03, {"all": "pole_v", "+y": "end"})
    bd.grass(m, m.detail, "herbe_0", (-0.48, 0.0, 0.1), h=0.24, w=0.3, rng=rng, mat="cut_grass_tall")
    bd.grass(m, m.detail, "herbe_1", (0.47, 0.0, 0.18), h=0.2, w=0.26, rng=rng)
    bd.grass(m, m.detail, "herbe_2", (-0.05, 0.0, -0.4), h=0.18, w=0.24, rng=rng)
    bd.rock(m, m.detail, "caillou_0", (0.36, 0.34), (0.11, 0.07, 0.09), rng=rng)
    bd.rock(m, m.detail, "caillou_1", (-0.38, 0.34), (0.08, 0.05, 0.07), rng=rng)
    bd.patch(m, m.detail, "terre", (0.0, 0.05), 1.1, 0.75, y=0.012, mat="cut_patch_grass")
    m.collide((-0.42, 0.0, -0.18, 0.42, 0.95, 0.2))
    return m


def main():
    return bd.finish(build(), light=0, yaw=-24, pitch=20, zoom=0.95, icon_zoom=0.85, variants=True)


if __name__ == "__main__":
    main()
