"""jungle_arche_naturelle (1.37.0, groupe B) : arche naturelle (case 18 de ref137/jungle.png).

Ouverture rocheuse : deux massifs de rochers en blocs empiles (le gauche plus bas a l'exterieur, le droit en gradins
avec une marche devant) portant une voute epaisse ; parois et plafond du passage sombres ; mousse epaisse sur le
dessus (franges qui debordent) et rideau de lianes devant l'entree (os wave_*, elles ondulent) ; palmier-fougere a
gauche, plantes bleutees, fougeres, eboulis et herbes au pied (pas de plateforme).
On PASSE dessous : passage libre de 1.24 bloc de large et 2.3 de haut sur toute la profondeur ; colliders =
massifs lateraux et voute seulement. ~4.8 x 3.5 x 2.6 blocs. Os : wave_0..wave_3, fx_leaf_0..1.
    python3 tools/jungle/generate_jungle_arche_naturelle.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_arche_naturelle"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "fx_leaf_0")
XO = 0.75            # demi-largeur du passage (coins arrondis au-dessus de 2.12 jusqu'a |x| = 0.5)
YV = 2.42            # dessous de la voute
Z0, Z1 = -1.25, 0.6  # profondeur des massifs


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(18)

    def dark(b, key):
        if key == "+x" and abs(b.hi[0] + XO) < 0.07 and b.lo[1] < YV:
            return "rock_dark"
        if key == "-x" and abs(b.lo[0] - XO) < 0.07 and b.lo[1] < YV:
            return "rock_dark"
        if key == "-y" and b.lo[0] < XO and b.hi[0] > -XO:
            return "rock_dark"
        return None

    jit = {}

    def att(z):
        return 0.2 * smooth((z - 0.05) / 0.55) + 0.24 * smooth((-0.7 - z) / 0.55)

    def jt(*k):
        jit.setdefault(k, rng.choice((-0.12, -0.06, 0.0, 0.06, 0.12)))
        return jit[k]

    def hl(x, z):
        return 1.05 + 1.5 * smooth((x + 2.26) / 1.3) - att(z) + jt(round(x, 2), round(z, 2), 0)

    def hr(x, z):
        return 1.1 + 1.5 * smooth((2.14 - x) / 1.25) - att(z) + jt(round(x, 2), round(z, 2), 1)

    def hv(x, z):
        return 3.46 - 0.6 * ((x + 0.05) / 1.3) ** 2 - 0.6 * att(z) + jt(round(x, 2), round(z, 2), 2)

    def tm(rg):
        return "rock_moss" if rg.random() < 0.35 else "rock_cap"

    left, lt = jb.rock_mass(m, r, "massif_g", -2.26, -XO, Z0, Z1, hl, rng, cell=0.56, face_mat=dark, top_mat=tm)
    right, rt = jb.rock_mass(m, r, "massif_d", XO, 2.14, Z0, Z1, hr, rng, cell=0.52, face_mat=dark, top_mat=tm)
    vault, vt = jb.rock_mass(m, r, "voute", -1.3, 1.24, Z0, Z1 + 0.14, hv, rng, cell=0.508, y0=YV - 0.14,
                             layers=(0.42, 0.5), face_mat=dark, top_mat="rock_top")
    # coins arrondis de l'ouverture (au-dessus du gabarit de passage 1 x 2.12)
    for sx in (-1, 1):
        a0, a1 = sorted((sx * 0.5, sx * XO))
        m.box(r, "coin_haut_%d" % (sx > 0), a0, 2.12, Z0 + 0.02, a1, YV + 0.02, Z1 + 0.04,
              {"all": "rock", "-y": "rock_dark", "+x" if sx < 0 else "-x": "rock_dark"})
        b0, b1 = sorted((sx * 0.62, sx * XO))
        m.box(r, "coin_bas_%d" % (sx > 0), b0, 1.86, Z0 + 0.04, b1, 2.14, Z1 + 0.02,
              {"all": "rock", "-y": "rock_dark", "+x" if sx < 0 else "-x": "rock_dark"})
    # marche devant le massif droit, bloc bas devant le massif gauche, eboulis
    stepd = m.box(r, "marche_d", XO + 0.04, 0.0, Z1, 1.76, 1.08, 1.16, "rock_moss")
    m.box(r, "marche_d2", 1.76, 0.0, Z1 + 0.06, 2.12, 0.62, 1.02, "rock")
    stepg = m.box(r, "bloc_g", -2.24, 0.0, Z1, -1.42, 0.66, 1.06, "rock_moss")
    jb.moss_cap(m, r, "mousse_marche", stepd, rng, th=2 * P, cover=0.9, over=P, sides=("+z", "-x"), fr=0.4)
    jb.moss_cap(m, r, "mousse_bloc_g", stepg, rng, th=P, cover=0.8, over=P / 2, sides=("+z",), fr=0.25)
    for i, (x, z, s) in enumerate(((-1.25, 1.42, (0.42, 0.26, 0.36)), (1.95, 1.4, (0.44, 0.22, 0.36)),
                                   (0.35, 1.25, (0.22, 0.12, 0.2)), (-2.5, -0.6, (0.3, 0.18, 0.3)))):
        jb.rubble(m, r, "eboulis", (x, None, z), s, "rock" if i % 2 else "rock_moss")
    # mousse epaisse sur le dessus : tapis, mottes ; franges qui debordent devant et sur les cotes
    for b in vt:
        if rng.random() < 0.55:
            jb.moss_lumps(m, r, "motte_voute", b.lo[0] + 0.02, b.hi[0] - 0.02, b.lo[2] + 0.02, b.hi[2] - 0.02, b.hi[1], 1, rng,
                          size=(0.25, min(0.5, b.hi[0] - b.lo[0] - 0.06)))
    for b in vt:
        if b.hi[2] > Z1:
            jb.fringe(m, d, m.uniq("cut_frange_voute"), b, "+z", h=rng.uniform(0.35, 0.7), off=P / 2 + rng.choice((0, 1, 2)) / 64.0)
        if b.lo[0] < -1.25:
            jb.fringe(m, d, m.uniq("cut_frange_voute"), b, "-x", h=rng.uniform(0.3, 0.6), off=P / 2 + rng.choice((0, 1)) / 64.0)
        if b.hi[0] > 1.2:
            jb.fringe(m, d, m.uniq("cut_frange_voute"), b, "+x", h=rng.uniform(0.3, 0.6), off=P / 2 + rng.choice((0, 1)) / 64.0)
    for b in lt + rt:
        if b.hi[2] > Z1 - 0.01 and b.hi[1] < YV - 0.1:
            jb.fringe(m, d, m.uniq("cut_frange_massif"), b, "+z", h=rng.uniform(0.25, 0.5), off=P / 2 + rng.choice((0, 1)) / 64.0)
    # rideau de lianes devant l'entree (libres : ondulent), lianes plaquees sur les massifs
    zf = Z1 + 0.14
    for i, (x, L) in enumerate(((-0.62, 1.7), (-0.3, 0.7), (0.2, 0.5), (0.6, 1.3))):
        wb = m.bone("wave_%d" % i, pivot=(x, YV + 0.05, zf + 0.12 + (i % 2) / 64.0))
        jb.vine_plane(m, wb, "cut_rideau_%d" % i, (x, YV + 0.05, zf + 0.12 + (i % 2) / 64.0), L, "+z", w=0.46)
    for i, (x, L) in enumerate(((-1.1, 1.7), (-0.8, 1.2), (0.85, 1.5), (1.25, 1.0), (1.9, 0.8))):
        top = max((b for b in left + right + vault if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02 and b.hi[2] > Z1 - 0.05),
                  key=lambda b: b.hi[1])
        zz = max(b.hi[2] for b in left + right + vault if b.lo[0] - 0.3 <= x <= b.hi[0] + 0.3 and b.hi[1] > top.hi[1] - L)
        jb.vine_plane(m, d, m.uniq("cut_liane"), (x, top.hi[1], zz + 1.5 * P + (i % 3) / 64.0), L, "+z", w=0.42)
    # palmier-fougere a gauche, plantes bleutees, fougeres, herbes
    jb.palm(m, r, "palmier", (-2.3, 0.0, 0.7), 1.45, rng, lean=(-0.14, 0.12), n=9, L=1.35, trunk_w=0.2, fbone=d,
            p1=(25, 50), p2=(-35, -5), w=0.7)
    jb.fern(m, d, "fougere_g", (-1.9, 0.02, 1.15), 6, 1.0, rng, pitch=(40, 66), w=0.46)
    jb.fern(m, d, "fougere_d", (2.25, 0.02, 0.9), 6, 0.85, rng, pitch=(42, 68), w=0.44, yaw0=60, spread=220)
    jb.fern(m, d, "fougere_dos", (1.2, 0.02, -1.45), 5, 0.8, rng, pitch=(40, 66), w=0.42, yaw0=180, spread=200)
    jb.fern(m, d, "plante_bleue_g", (-1.55, 0.02, 1.5), 7, 0.62, rng, kind="blue", pitch=(28, 55), w=0.4, v=False)
    jb.fern(m, d, "plante_bleue_d", (0.95, 0.02, 1.42), 7, 0.64, rng, kind="blue", pitch=(28, 55), w=0.4, v=False)
    for i, (x, z, h) in enumerate(((-0.4, 1.05, 0.3), (0.3, 0.9, 0.26), (-0.9, 1.3, 0.3), (1.4, 1.35, 0.32), (2.4, 0.3, 0.3),
                                   (-2.6, 0.1, 0.32), (0.0, -0.2, 0.22), (-0.3, 0.4, 0.26), (0.5, -0.8, 0.24))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng, n=2 + i % 2)
    m.fx("fx_leaf_0", (-2.4, 1.9, 0.6))
    m.fx("fx_leaf_1", (0.0, 3.4, 0.2))
    m.collide((-2.26, 0.0, Z0, -XO, YV, Z1))
    m.collide((XO, 0.0, Z0, 2.14, YV, Z1))
    m.collide((-1.3, YV, Z0, 1.24, 3.45, Z1 + 0.14))
    m.collide((-XO, 2.12, Z0, -0.5, YV, Z1))
    m.collide((0.5, 2.12, Z0, XO, YV, Z1))
    m.collide((XO, 0.0, Z1, 1.76, 1.08, 1.16))
    m.collide((-2.24, 0.0, Z1, -1.42, 0.66, 1.06))
    return m


def main():
    return jb.finish(build(), light=0, required=REQUIRED, yaw=-20, pitch=12)


if __name__ == "__main__":
    main()
