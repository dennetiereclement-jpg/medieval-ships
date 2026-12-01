"""jungle_paniers_tresses (1.37.0, groupe C) : paniers d'osier tresse (case 15 de jungle.png).

Cinq paniers ronds (tranches de quatre boites croisees qui suivent un profil renfle : pied, ventre, epaule) de
tailles differentes : haute jarre a col etroit (vide) et grand panier de fruits verts a l'arriere, panier-tonneau
clair de fruits rouges a droite, petit panier sombre et panier moyen clair de fruits rouges et verts a l'avant ;
rebords tresses, fruits en tas qui debordent (quelques-uns tombes devant), osier clair, fougeres et touffes de
feuillage autour, herbes. ~3.6 x 1.75 x 2.6 blocs (vegetation comprise : 5.2 x 1.9 x 2.8).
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


BARREL = ((0.0, 0.84), (0.12, 0.94), (0.3, 1.02), (0.62, 1.04), (0.82, 0.97), (1.0, 0.9))
BOWL = ((0.0, 0.82), (0.2, 0.93), (0.5, 1.0), (1.0, 1.02))
JAR = ((0.0, 0.8), (0.1, 0.92), (0.28, 1.04), (0.55, 1.08), (0.75, 1.0), (0.88, 0.84), (1.0, 0.7))


def basket(m, bone, name, cx, cz, H, R, mat, rim_mat, fill=None, fruits=(), rng=None, neck=None, profile=BARREL):
    """Panier rond : tranches empilees qui suivent le profil (fraction de hauteur, fraction du rayon) - ventre
    renfle, epaule qui rentre -, col etroit (neck = (rayon, hauteur)) pour la jarre, rebord tresse epais ; fill =
    profondeur du dessus du contenu sous le rebord (None : vide, interieur sombre), fruits en tas bombe qui deborde."""
    rng = rng or random.Random(1)
    for k in range(len(profile) - 1):
        (f0, r0), (f1, r1) = profile[k], profile[k + 1]
        y0 = H * f0 - (P / 2 if k else 0.0)
        y1 = H * f1 if k < len(profile) - 2 else H
        ring(m, bone, "%s_t%d" % (name, k), cx, cz, max(0.0, y0), y1, R * (r0 + r1) / 2, mat)
    rr = R * profile[-1][1]
    top_y = H
    if neck:
        nr, nh = neck
        ring(m, bone, name + "_col", cx, cz, H - P / 2, H + nh, nr, mat)
        top_y = H + nh
        rr = nr
    th = 0.09
    a = rr * 0.72
    y0, y1 = top_y - P / 2, top_y + 0.11
    q = P / 8
    m.box(bone, name + "_rebord_av", cx - a, y0, cz + rr - th, cx + a, y1, cz + rr + 0.04, rim_mat)
    m.box(bone, name + "_rebord_ar", cx - a, y0 - q, cz - rr - 0.04, cx + a, y1 + q, cz - rr + th, rim_mat)
    m.box(bone, name + "_rebord_g", cx - rr - 0.04, y0 - 2 * q, cz - a, cx - rr + th, y1 + 2 * q, cz + a, rim_mat)
    m.box(bone, name + "_rebord_d", cx + rr - th, y0 - 3 * q, cz - a, cx + rr + 0.04, y1 + 3 * q, cz + a, rim_mat)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k = (sx > 0) * 2 + (sz > 0)
            m.box(bone, name + "_rebord_c%d%d" % (sx > 0, sz > 0), cx + sx * (a - 0.02) - 0.075, y0 - (4 + k) * q,
                  cz + sz * (a - 0.02) - 0.075, cx + sx * (a - 0.02) + 0.075, y1 + (4 + k) * q * 0.5,
                  cz + sz * (a - 0.02) + 0.075, rim_mat)
    inner_y = top_y - 0.08 if fill is None else top_y - fill
    m.box(bone, name + "_creux", cx - rr + th, top_y - 0.3, cz - rr + th, cx + rr - th, inner_y, cz + rr - th,
          {"all": "soil", "+y": "soil"})
    for k, (fx, fz, s, kind) in enumerate(fruits):
        x, z = cx + fx * (rr - 0.06), cz + fz * (rr - 0.06)
        dome = (1.0 - min(1.0, fx * fx + fz * fz)) * 0.2       # tas bombe qui deborde du rebord
        y = inner_y + dome + 0.004 * k
        if fx * fx + fz * fz > 0.6:
            y = max(y, y1 - 0.02)                                # fruits poses sur le rebord
        m.box(bone, "%s_fruit_%d" % (name, k), x - s / 2, y - s * 0.35, z - s / 2, x + s / 2, y + s * 0.65, z + s / 2,
              "fruit_" + kind)
    return top_y


def build(tx=1.16, tz=0.36):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(15)
    tops = {}
    # grande jarre a col etroit (arriere gauche, haute, osier sombre, vide)
    tops["jarre"] = basket(m, r, "jarre", -0.82, -0.5, 1.42, 0.45, "wicker_d", "wicker_d", None, (), rng,
                           neck=(0.3, 0.3), profile=JAR)
    # grand panier de fruits verts (arriere centre)
    fr_g = [(rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.choice((0.16, 0.19, 0.22)), "g") for _ in range(13)]
    tops["vert"] = basket(m, r, "vert", 0.38, -0.66, 1.2, 0.46, "wicker_d", "wicker", 0.0, fr_g, rng)
    # panier-tonneau clair de fruits rouges (avant droit)
    fr_r = [(rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.choice((0.14, 0.17, 0.19)), "r") for _ in range(12)]
    tops["tonneau"] = basket(m, r, "tonneau", tx, tz, 1.05, 0.46, "wicker", "wicker", 0.02, fr_r, rng)
    # petit panier sombre (avant gauche) et panier moyen clair (avant centre), fruits rouges et verts qui debordent
    fr_s = [(rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.choice((0.13, 0.16)), rng.choice("rrg")) for _ in range(8)]
    tops["petit"] = basket(m, r, "petit", -1.25, 0.62, 0.44, 0.34, "wicker_d", "wicker_d", 0.0, fr_s, rng, profile=BOWL)
    fr_m = [(rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.choice((0.16, 0.19, 0.21)), rng.choice("rrgg"))
            for _ in range(14)]
    tops["moyen"] = basket(m, r, "moyen", -0.22, 0.62, 0.54, 0.47, "wicker", "wicker", -0.02, fr_m, rng, profile=BOWL)
    # quelques fruits tombes devant
    for k, (x, z, s_, kind) in enumerate(((0.42, 1.12, 0.17, "r"), (0.62, 1.02, 0.15, "g"), (-0.78, 1.08, 0.15, "r"),
                                          (1.55, 0.85, 0.16, "r"))):
        m.box(r, "fruit_sol_%d" % k, x - s_ / 2, 0.0, z - s_ / 2, x + s_ / 2, s_, z + s_ / 2, "fruit_" + kind)
    # insectes : petits os float_ dont le cube est decale du pivot (ils tournent autour des fruits)
    for k, (x, y, z, off) in enumerate(((0.38, 1.75, -0.66, 0.22), (tx, 1.55, tz, 0.18), (-0.22, 1.02, 0.62, 0.16))):
        fl = m.bone("float_%d" % k, pivot=(x, y, z))
        m.box(fl, "insecte_%d" % k, x + off - P / 2, y - P / 2, z - P / 2, x + off + P / 2, y + P / 2, z + P / 2, "iron")
        m.box(fl, "insecte_%d_aile" % k, x + off - P, y + P / 2, z - P / 4, x + off + P, y + P, z + P / 4, "bone")
    m.fx("fx_insect_0", (0.38, 1.62, -0.66))
    m.fx("fx_insect_1", (-0.22, 0.9, 0.62))
    # vegetation : grandes fougeres a gauche et a droite, herbes
    jc.fern(m, r, "fougere_g", (-1.65, 0.0, -0.4), 1.4, 8, rng, 10, tilt=(16, 46))
    jc.fern(m, r, "fougere_g2", (-1.85, 0.0, 0.45), 0.85, 7, rng, 35, tilt=(25, 55))
    jc.fern(m, r, "fougere_d", (1.75, 0.0, -0.5), 1.5, 8, rng, 20, tilt=(14, 44))
    jc.fern(m, r, "fougere_d2", (1.85, 0.0, 0.6), 0.8, 6, rng, 0, tilt=(25, 55))
    jc.fern(m, r, "fougere_ar", (-0.2, 0.0, -1.2), 1.0, 6, rng, 40, tilt=(15, 40))
    for k, (x, z, wd, hg) in enumerate(((-1.55, 0.95, 0.6, 0.36), (1.55, 1.0, 0.55, 0.32), (0.5, 1.15, 0.5, 0.26),
                                        (-0.9, -1.1, 0.7, 0.5), (1.2, -1.0, 0.65, 0.45))):
        jc.bush(m, m.detail, "touffe_%d" % k, (x, 0.0, z), wd, hg, rng)
    for k, (x, z) in enumerate(((-0.75, 1.15), (0.1, 1.2), (1.35, 1.05), (-1.5, 1.2), (0.0, 0.08), (0.8, -0.05))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.2, 0.3), 0.38, rng)
    m.fx("fx_leaf_0", (1.6, 1.3, -0.45))
    # colliders : un par panier
    for nm, (cx, cz, R) in (("jarre", (-0.82, -0.5, 0.5)), ("vert", (0.38, -0.66, 0.5)), ("tonneau", (tx, tz, 0.5)),
                            ("petit", (-1.25, 0.62, 0.36)), ("moyen", (-0.22, 0.62, 0.5))):
        m.collide((cx - R, 0.0, cz - R, cx + R, tops[nm] + 0.1, cz + R))
    return m


VARIANTS = [dict()] + [dict(tx=x, tz=z) for x in (1.08, 1.0, 1.16) for z in (0.28, 0.2, 0.36)]


def main():
    m, _v = jc.search(build, VARIANTS)
    return jc.finish(m, light=0, required=REQUIRED, yaw=-10, pitch=22)


if __name__ == "__main__":
    main()
