"""jungle_paniers_tresses (1.37.0, groupe C) : paniers d'osier tresse (case 15 de jungle.png).

Cinq paniers ronds (sections en croix : aspect voxel de la planche) de tailles differentes : grande jarre a col etroit
(vide) et grand panier de fruits verts a l'arriere, panier-tonneau clair de fruits rouges a droite, petit panier sombre
et panier moyen clair de fruits rouges et verts a l'avant ; rebords tresses, fruits en petits cubes, fougeres a gauche
et a droite, herbes. ~3.6 x 1.75 x 2.6 blocs.
Os : float_0 / float_1 / float_2 (insectes qui tournent autour des fruits : le cube-insecte est decale du pivot),
fx_insect_0 / fx_insect_1, fx_leaf_0. Colliders : un par panier (jusqu'au rebord).
    python3 tools/jungle/generate_jungle_paniers_tresses.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_paniers_tresses"
REQUIRED = ("float_0", "float_1", "fx_insect_0", "fx_insect_1")


def ring(m, bone, name, cx, cz, y0, y1, R, mat, top=None):
    """Tranche ronde de panier : quatre boites croisees (cercle voxel a 16 pans) de rayon R entre y0 et y1 ; les
    dessus / dessous decales de 1/64 (jamais deux faces dans le meme plan)."""
    mats = {"all": mat}
    if top is not None:
        mats["+y"] = top
    q = P / 4
    out = []
    for k, (fx, fz) in enumerate(((1.0, 0.42), (0.92, 0.72), (0.72, 0.92), (0.42, 1.0))):
        yb = y0 + k * q if y0 > 1e-6 else 0.0          # au sol : pas de face du dessous, pas de decalage
        out.append(m.box(bone, "%s_%d" % (name, k), cx - fx * R, yb, cz - fz * R, cx + fx * R, y1 - k * q,
                         cz + fz * R, mats))
    return out


def basket(m, bone, name, cx, cz, H, R, mat, rim_mat, fill=None, fruits=(), rng=None, neck=None, bulge=0.06):
    """Panier : fond, ventre renfle (rayon R + bulge au milieu), rebord tresse epais ; fill = hauteur des fruits sous
    le rebord (None : vide, interieur sombre) ; neck = (rayon, hauteur) d'un col etroit (jarre)."""
    rng = rng or random.Random(1)
    h1 = max(0.13, H * 0.18)
    ring(m, bone, name + "_pied", cx, cz, 0.0, h1, R - 0.04, mat)
    ring(m, bone, name + "_ventre", cx, cz, h1 - P / 2, H * 0.72, R + bulge, mat)
    if neck:
        nr, nh = neck
        ring(m, bone, name + "_epaule", cx, cz, H * 0.72 - P / 2, H, R - 0.08, mat)
        ring(m, bone, name + "_col", cx, cz, H - P / 2, H + nh, nr, mat)
        top_y = H + nh
        rr = nr
    else:
        ring(m, bone, name + "_haut", cx, cz, H * 0.72 - P / 2, H, R, mat)
        top_y = H
        rr = R
    # rebord : quatre bourrelets autour d'un creux
    th = 0.09
    a = rr * 0.72
    y0, y1 = top_y - P / 2, top_y + 0.1
    q = P / 8
    m.box(bone, name + "_rebord_av", cx - a, y0, cz + rr - th, cx + a, y1, cz + rr + 0.03, rim_mat)
    m.box(bone, name + "_rebord_ar", cx - a, y0 - q, cz - rr - 0.03, cx + a, y1 + q, cz - rr + th, rim_mat)
    m.box(bone, name + "_rebord_g", cx - rr - 0.03, y0 - 2 * q, cz - a, cx - rr + th, y1 + 2 * q, cz + a, rim_mat)
    m.box(bone, name + "_rebord_d", cx + rr - th, y0 - 3 * q, cz - a, cx + rr + 0.03, y1 + 3 * q, cz + a, rim_mat)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k = (sx > 0) * 2 + (sz > 0)
            m.box(bone, name + "_rebord_c%d%d" % (sx > 0, sz > 0), cx + sx * (a - 0.02) - 0.07, y0 - (4 + k) * q,
                  cz + sz * (a - 0.02) - 0.07, cx + sx * (a - 0.02) + 0.07, y1 + (4 + k) * q * 0.5,
                  cz + sz * (a - 0.02) + 0.07, rim_mat)
    inner_y = top_y - 0.06 if fill is None else top_y - fill
    m.box(bone, name + "_creux", cx - rr + th, top_y - 0.3, cz - rr + th, cx + rr - th, inner_y, cz + rr - th,
          {"all": "soil", "+y": "soil"})
    for k, (fx, fz, s, kind) in enumerate(fruits):
        x, z = cx + fx * (rr - th - 0.05), cz + fz * (rr - th - 0.05)
        dome = (1.0 - min(1.0, fx * fx + fz * fz)) * 0.14       # tas bombe : plus haut au milieu
        y = inner_y + dome + 0.004 * k
        m.box(bone, "%s_fruit_%d" % (name, k), x - s / 2, y - s * 0.35, z - s / 2, x + s / 2, y + s * 0.65, z + s / 2,
              "fruit_" + kind)
    return top_y


def build():
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(15)
    tops = {}
    # grande jarre a col etroit (arriere gauche, osier sombre, vide)
    tops["jarre"] = basket(m, r, "jarre", -0.75, -0.55, 1.2, 0.46, "wicker_d", "wicker_d", None, (), rng,
                           neck=(0.3, 0.3), bulge=0.08)
    # grand panier de fruits verts (arriere centre)
    fr_g = [(rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.choice((0.15, 0.18, 0.21)), "g") for _ in range(11)]
    tops["vert"] = basket(m, r, "vert", 0.33, -0.62, 1.28, 0.46, "wicker_d", "wicker", 0.02, fr_g, rng, bulge=0.06)
    # panier-tonneau clair de fruits rouges (avant droit)
    fr_r = [(rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.choice((0.13, 0.16, 0.18)), "r") for _ in range(9)]
    tops["tonneau"] = basket(m, r, "tonneau", 1.05, 0.28, 1.1, 0.46, "wicker", "wicker", 0.04, fr_r, rng, bulge=0.08)
    # petit panier sombre (avant gauche) et panier moyen clair (avant centre), fruits rouges et verts
    fr_s = [(rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.choice((0.13, 0.15)), rng.choice("rrg")) for _ in range(7)]
    tops["petit"] = basket(m, r, "petit", -1.22, 0.62, 0.42, 0.34, "wicker_d", "wicker_d", 0.02, fr_s, rng, bulge=0.03)
    fr_m = [(rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.choice((0.15, 0.18, 0.2)), rng.choice("rrgg"))
            for _ in range(12)]
    tops["moyen"] = basket(m, r, "moyen", -0.22, 0.6, 0.52, 0.47, "wicker", "wicker", 0.0, fr_m, rng, bulge=0.03)
    # insectes : petits os float_ dont le cube est decale du pivot (ils tournent autour des fruits)
    for k, (x, y, z, off) in enumerate(((0.33, 1.78, -0.62, 0.22), (1.05, 1.52, 0.28, 0.18), (-0.22, 0.92, 0.6, 0.16))):
        fl = m.bone("float_%d" % k, pivot=(x, y, z))
        m.box(fl, "insecte_%d" % k, x + off - P / 2, y - P / 2, z - P / 2, x + off + P / 2, y + P / 2, z + P / 2, "iron")
        m.box(fl, "insecte_%d_aile" % k, x + off - P, y + P / 2, z - P / 4, x + off + P, y + P, z + P / 4, "bone")
    m.fx("fx_insect_0", (0.33, 1.62, -0.62))
    m.fx("fx_insect_1", (-0.22, 0.8, 0.6))
    # vegetation : grandes fougeres a gauche et a droite, herbes
    jc.fern(m, r, "fougere_g", (-1.5, 0.0, -0.35), 1.35, 7, rng, 10, tilt=(18, 48))
    jc.fern(m, r, "fougere_g2", (-1.75, 0.0, 0.45), 0.8, 6, rng, 35, tilt=(25, 55))
    jc.fern(m, r, "fougere_d", (1.6, 0.0, -0.5), 1.5, 7, rng, 20, tilt=(15, 45))
    jc.fern(m, r, "fougere_d2", (1.8, 0.0, 0.6), 0.75, 6, rng, 0, tilt=(25, 55))
    for k, (x, z) in enumerate(((-0.75, 1.05), (0.45, 1.05), (1.4, 0.95), (-1.5, 1.0), (0.0, 0.05), (0.75, -0.05))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.18, 0.28), 0.36, rng)
    m.fx("fx_leaf_0", (1.6, 1.3, -0.45))
    # colliders : un par panier
    for nm, (cx, cz, R) in (("jarre", (-0.75, -0.55, 0.54)), ("vert", (0.33, -0.62, 0.52)), ("tonneau", (1.05, 0.28, 0.54)),
                            ("petit", (-1.22, 0.62, 0.37)), ("moyen", (-0.22, 0.6, 0.5))):
        m.collide((cx - R, 0.0, cz - R, cx + R, tops[nm] + 0.1, cz + R))
    return m


def main():
    return jc.finish(build(), light=0, required=REQUIRED, yaw=-10, pitch=24)


if __name__ == "__main__":
    main()
