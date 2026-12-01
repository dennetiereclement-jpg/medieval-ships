"""jungle_disque_ancien (1.37.0, groupe B) : disque ancien (case 12 de ref137/jungle.png).

Grand disque de pierre debout (3 blocs de diametre) devant un mur de blocs moussus. Face avant CONTINUE : toutes
les assises de 2 px du disque (bords qui suivent le cercle) lisent UNE image ancree au monde (decalcomanie 48 x 48 px
a 16 px par bloc) : jante segmentee, gorge, cartouches a glyphes (un sur deux turquoise), anneaux, couronne
interieure a 8 rayons et glyphes turquoise, coeur turquoise ; seule la jante est en leger relief (sans ses rangees
extremes : aucune arete horizontale en travers). Incrustations turquoise vives (coeur, anneau, rayons, glyphes,
10 runes) qui pulsent (os pulse_0, cubes glow*) et scintillent (fx_glint). Palmier a droite, fougere a gauche,
herbes au pied (pas de plateforme). ~4.4 x 3.6 x 1.6 blocs. Os : pulse_0, fx_glint_0..2, fx_leaf_0.
    python3 tools/jungle/generate_jungle_disque_ancien.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_disque_ancien"
REQUIRED = ("pulse_0", "fx_glint_0", "fx_glint_1", "fx_glint_2")
CY = 1.52                      # centre du disque
ZB, ZF = -0.04, -0.04 + 7 * P  # dos et face du corps du disque
SOURCES = ({"box": ((-0.4, CY - 0.4, ZF), (0.4, CY + 0.4, ZF + P)), "r": 0.9, "k": 0.9, "c": (60, 220, 200)},)


def half(rpx, dy):
    """Demi-largeur (px, entiere) d'une assise centree a dy px du centre dans un cercle de rayon rpx."""
    return int(round(math.sqrt(max(0.0, rpx * rpx - dy * dy))))


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(12)
    anchor = (-1.5, CY + 1.5, 0.0)
    dec = ("disc", "decal", anchor)
    edge = "carved"
    # ---- corps : 24 assises de 2 px, face avant decalquee
    for j in range(24):
        dy = (j + 0.5) * 2 - 24
        w = half(24.3, dy)
        y0 = CY - 1.5 + j * 2 * P
        m.box(r, "disque_%d" % j, -w * P, y0, ZB, w * P, y0 + 2 * P, ZF, {"all": edge, "+z": dec})
    # ---- jante en leger relief (r 20..24) : pas sur les rangees extremes, aucune arete horizontale en travers
    for j in range(24):
        dy = (j + 0.5) * 2 - 24
        if abs(dy) >= 19.5:
            continue
        wo, wi = half(24.3, dy), half(20.0, dy)
        y0 = CY - 1.5 + j * 2 * P
        for k, (a, b) in enumerate(((-wo, -wi), (wi, wo))):
            m.box(r, "jante_%d_%d" % (j, k), a * P, y0, ZF, b * P, y0 + 2 * P, ZF + 1.5 * P, {"all": edge, "+z": dec})
    # ---- incrustations turquoise vives (os pulse_0) : coeur, anneau, 4 rayons, 4 glyphes en diagonale, 10 runes
    pul = m.bone("pulse_0", pivot=(0, CY, ZF))

    def inlay(nm, x0, x1, y0, y1, dz=0.5, mat="glow_turq"):
        m.box(pul, nm, x0 * P, CY + y0 * P, ZF, x1 * P, CY + y1 * P, ZF + dz * P, mat)
    inlay("glow_coeur", -1, 1, -1, 1, 1.5, "glow_turq_l")
    for k, (x0, x1, y0, y1) in enumerate(((-3, 3, 2, 3), (-3, 3, -3, -2), (-3, -2, -2, 2), (2, 3, -2, 2))):
        inlay("glow_anneau_%d" % k, x0, x1, y0, y1, 1.0)
    for k, (x0, x1, y0, y1) in enumerate(((-0.5, 0.5, 4, 8), (-0.5, 0.5, -8, -4), (4, 8, -0.5, 0.5), (-8, -4, -0.5, 0.5))):
        inlay("glow_rayon_%d" % k, x0, x1, y0, y1, 1.0)
    for k, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        xs, ys = sorted((sx * 4, sx * 6)), sorted((sy * 4, sy * 6))
        inlay("glow_glyphe_%d" % k, xs[0], xs[1], ys[0], ys[1], 1.0, "glow_turq_l")
    runes = []
    for i in range(10):
        ang = math.radians(18 + 36 * i)
        cx, cy = 15.3 * math.cos(ang), 15.3 * math.sin(ang)
        wpx = 3 if i % 2 == 0 else 2
        x0, y0 = round(cx - wpx / 2), round(cy - 1)
        inlay("glow_rune_%d" % i, x0, x0 + wpx, y0, y0 + 2, 0.5, "glow_turq_l" if i % 2 == 0 else "glow_turq")
        runes.append((cx * P, CY + cy * P))
    for i in range(3):
        x, y = runes[(i * 3) % len(runes)]
        m.fx("fx_glint_%d" % i, (x, y, ZF + 0.08))
    # ---- mur de blocs derriere (profil ruine), mousse et lianes
    def top(x):
        if x < -1.72:
            return 1.55
        if x < -1.4:
            return 2.1
        if x < 1.4:
            return 3.28 - (0.22 if 0.55 < x < 1.0 else 0.0)
        return 2.62
    boxes, tops = jb.courses(m, r, "mur", -1.98, 1.76, 0.0, 3.3, -0.66, ZB, rng, heights=(0.36, 0.42, 0.4),
                             lengths=(0.42, 0.55, 0.62), jz=(0,), jzb=(0, 1, 2), jx=(0, 1), top=top, moss_rows=1,
                             moss_p=0.75)
    for b in tops:
        jb.moss_cap(m, r, m.uniq("mousse_mur"), b, rng, th=P * rng.choice((1, 2, 2)), cover=rng.uniform(0.8, 1.0),
                    over=P / 2, sides=("+z", "-x", "+x") if b.lo[0] < -1.5 or b.hi[0] > 1.5 else ("+z",), fr=0.4)
    jb.moss_lumps(m, r, "motte_mur", -1.3, 1.3, -0.6, -0.1, 3.3, 3, rng, size=(0.3, 0.6))
    for i, (x, L) in enumerate(((-1.25, 1.1), (-0.55, 0.42), (0.35, 0.36), (1.15, 0.7), (-1.62, 0.9))):
        yt = top(x)
        jb.vine_plane(m, d, m.uniq("cut_liane_mur"), (x, yt, ZF + 1.5 * P + (i % 3) / 64.0), L, "+z", w=0.4)
    # ---- palmier a droite, fougere a gauche, herbes
    jb.palm(m, r, "palmier", (1.92, 0.0, 0.32), 2.3, rng, lean=(0.2, -0.05), n=9, L=1.7, trunk_w=0.24, fbone=d,
            p1=(22, 45), p2=(-50, -20), w=0.72)
    jb.fern(m, d, "fougere_g", (-1.8, 0.02, 0.45), 9, 1.3, rng, pitch=(45, 74), droop=(5, 30), w=0.52, yaw0=-40, spread=240)
    jb.fern(m, d, "fougere_gd", (-1.3, 0.02, 0.62), 4, 0.8, rng, pitch=(35, 60), w=0.4)
    for i, (x, z, h) in enumerate(((-0.9, 0.5, 0.3), (-0.3, 0.55, 0.26), (0.4, 0.55, 0.3), (1.0, 0.5, 0.32), (1.45, 0.7, 0.34),
                                   (-1.5, 0.95, 0.28), (2.3, 0.7, 0.3), (0.0, 0.75, 0.22))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    jb.rubble(m, r, "eclat", (2.25, None, 0.95), (0.3, 0.16, 0.26), "rock_moss")
    m.fx("fx_leaf_0", (2.2, 2.4, 0.3))
    m.collide((-1.55, 0.0, -0.66, 1.55, 3.05, ZF + P))
    m.collide((-1.98, 0.0, -0.66, -1.55, 2.1, ZB))
    m.collide((1.55, 0.0, -0.66, 1.76, 2.62, ZB))
    m.collide((-1.4, 3.05, -0.66, 1.4, 3.3, ZB))
    return m


def main():
    return jb.finish(build(), light=5, required=REQUIRED, sources=SOURCES, yaw=-18, pitch=10)


if __name__ == "__main__":
    main()
