"""jungle_arche_ruinee (1.37.0, groupe B) : arche ruinee (case 9 de ref137/jungle.png).

Deux piliers (base large, fut de pierres en deux colonnes decalees, chapiteau debordant) portant un arc de gros
blocs irreguliers (un bloc tombe au sommet droit), mousse sur les chapiteaux et l'arc, nombreuses lianes : celles
qui pendent sous l'arc ondulent (os wave_*), les autres sont plaquees sur les faces. Fougeres au pied des piliers.
On PASSE dessous : passage libre de 2.5 blocs de large et 2.3 de haut (sous les chapiteaux), colliders = piliers
et arc seulement. ~5.4 x 4.8 x 1.6 blocs. Os : wave_0..wave_5, fx_leaf_0..1.
    python3 tools/jungle/generate_jungle_arche_ruinee.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_arche_ruinee"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "wave_5", "fx_leaf_0")


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(9)
    caps = []
    for sx, nm in ((-1, "g"), (1, "d")):
        xo, xi = sx * 2.62, sx * 1.22                  # bords exterieur / interieur de la base
        x0, x1 = sorted((xo, xi))
        # base : deux assises
        jb.courses(m, r, "base_%s" % nm, x0, x1, 0.0, 0.5, -0.74, 0.74, rng, heights=(0.25,), lengths=(0.4, 0.5, 0.6),
                   jz=(0, 1, 2), jzb=(0, 1, 2), jx=(0, 1), moss_rows=1, moss_p=0.5)
        # fut : deux colonnes de pierres decalees
        s0, s1 = sorted((sx * 2.3, sx * 1.56))
        sm = (s0 + s1) / 2
        y = 0.5
        k = 0
        while y < 2.3 - 1e-6:
            h = min(rng.choice((0.3, 0.36, 0.33)), 2.3 - y)
            if 2.3 - (y + h) < 0.12:
                h = 2.3 - y
            cut = sm + (0.12 if k % 2 else -0.12)
            for j, (a, b) in enumerate(((s0, cut), (cut, s1))):
                ja = rng.choice((0, P, 2 * P)) if j == 0 else 0
                jbb = rng.choice((0, P, 2 * P)) if j == 1 else 0
                mat = "rock_moss" if rng.random() < 0.18 else "rock"
                m.box(r, "fut_%s_%d_%d" % (nm, k, j), a - ja, y, -0.4 - rng.choice((0, P, 2 * P)), b + jbb, y + h,
                      0.4 + rng.choice((0, P, 2 * P, 3 * P)), mat)
            y += h
            k += 1
        # chapiteau : deux dalles debordantes
        c0, c1 = sorted((sx * 2.66, sx * 1.2))
        cm = (c0 + c1) / 2 + sx * 0.08
        for j, (a, b) in enumerate(((c0, cm), (cm, c1))):
            caps.append(m.box(r, "chapiteau_%s_%d" % (nm, j), a, 2.3, -0.72 - rng.choice((0, P)), b, 2.68,
                              0.72 + rng.choice((0, P)), "carved"))
    # arc de gros blocs (intrados 1.3 x 1.3, extrados 2.3 x 2.05), un bloc tombe au sommet droit
    arc = jb.arc_stones(m, r, "arc", 0.0, 2.68, 2.32, 1.95, 1.4, 1.2, -0.46, 0.46, rng, h=0.4, piece=0.56,
                        jz=(0, 1, 2, 3), jtop=(-1, 0, 0, 1, 2))
    tops = sorted(arc, key=lambda b: -b.hi[1])
    gone = [b for b in tops[:5] if b.lo[0] > 0.2][:1]
    for b in gone:
        m.remove(b)
    jb.rubble(m, r, "bloc_tombe", (1.95, None, 1.02), (0.5, 0.36, 0.44), "rock_moss")
    jb.rubble(m, r, "bloc_tombe", (-1.85, None, 1.0), (0.36, 0.26, 0.32), "rock")
    for b in caps[::3]:
        jb.rubble(m, r, "eclat_chap", ((b.lo[0] + b.hi[0]) / 2 + 0.1, b.hi[1], b.lo[2] + 0.25), (0.22, 0.12, 0.2), "rock")
    jb.rubble(m, r, "eclat", (-0.42, None, 0.98), (0.26, 0.14, 0.22), "rock")
    jb.rubble(m, r, "eclat", (2.78, None, -0.4), (0.3, 0.18, 0.28), "rock")
    jb.rubble(m, r, "eclat", (-2.8, None, 0.5), (0.24, 0.14, 0.24), "rock_moss")
    # mousse : chapiteaux et dessus de l'arc
    for b in caps:
        jb.moss_cap(m, r, m.uniq("mousse_chap"), b, rng, th=P * 1.5, cover=0.85, over=P / 2, sides=("+z", "-z"), fr=0.3)
    arc_tops = [b for b in arc if b in m.boxes and not any(
        c is not b and c.lo[1] >= b.hi[1] - 0.12 and c.lo[0] < (b.lo[0] + b.hi[0]) / 2 < c.hi[0] for c in arc if c in m.boxes)]
    for i, b in enumerate(arc_tops):
        if rng.random() < 0.8:
            jb.moss_cap(m, r, m.uniq("mousse_arc"), b, rng, th=P * rng.choice((1, 2)), cover=rng.uniform(0.6, 1.0),
                        over=P / 2, sides=("+z", "-z"), fr=0.35)
    # lianes libres sous l'arc (ondulent), lianes plaquees sur l'arc et les piliers
    arc_now = [b for b in arc if b in m.boxes]
    for i, (x, L) in enumerate(((-0.95, 1.6), (-0.5, 1.2), (0.05, 0.9), (0.55, 1.45), (0.98, 1.05), (-0.25, 0.6))):
        yb = min(b.lo[1] for b in arc_now if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02)
        z = 0.2 - 0.12 * (i % 3)
        wb = m.bone("wave_%d" % i, pivot=(x, yb + P, z))
        jb.vine_plane(m, wb, "cut_liane_arc_%d" % i, (x, yb + P, z), L, "+z", w=0.46)
    for i, (x, L) in enumerate(((-2.1, 2.6), (-1.85, 1.9), (-1.55, 1.2), (-1.2, 1.5), (-0.9, 0.9), (-0.2, 0.7), (0.5, 0.8),
                                (1.25, 1.2), (1.6, 1.7), (1.85, 2.4), (2.2, 1.3))):
        cands = [b for b in arc_now + caps if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02]
        if not cands:
            continue
        b = max(cands, key=lambda b: b.hi[1])
        zf = max(c.hi[2] for c in arc_now + caps if c.lo[0] - 0.3 <= x <= c.hi[0] + 0.3 and c.hi[1] > b.hi[1] - L)
        jb.vine_plane(m, d, m.uniq("cut_liane_face"), (x, b.hi[1] - P, zf + P + (i % 3) / 64.0), L, "+z", w=0.48)
    for i, (x, L) in enumerate(((-1.4, 1.6), (1.6, 1.4), (0.2, 1.0))):
        cands = [b for b in arc_now + caps if b.lo[0] - 0.02 <= x <= b.hi[0] + 0.02]
        b = max(cands, key=lambda b: b.hi[1])
        zb = min(c.lo[2] for c in arc_now + caps if c.lo[0] - 0.3 <= x <= c.hi[0] + 0.3 and c.hi[1] > b.hi[1] - L)
        jb.vine_plane(m, d, m.uniq("cut_liane_dos"), (x, b.hi[1] - P, zb - P - (i % 3) / 64.0), L, "+z", w=0.42)
    for i, (sx, z, L) in enumerate(((-1, 0.2, 1.6), (1, -0.25, 1.9), (-1, -0.35, 1.0), (1, 0.3, 1.2))):
        jb.vine_plane(m, d, m.uniq("cut_liane_flanc"), (sx * (2.58 + P + (i % 2) / 64.0), 2.7, z), L,
                      "+x" if sx > 0 else "-x", w=0.4)
    # fougeres au pied, herbes
    jb.fern(m, d, "fougere_g", (-2.62, 0.02, 0.62), 7, 1.15, rng, pitch=(42, 70), droop=(10, 30), w=0.5, yaw0=-50, spread=220)
    jb.fern(m, d, "fougere_gi", (-1.05, 0.02, 0.62), 6, 1.2, rng, pitch=(38, 66), w=0.46)
    jb.fern(m, d, "fougere_di", (1.05, 0.02, 0.55), 6, 1.1, rng, pitch=(38, 66), w=0.44)
    jb.fern(m, d, "fougere_d", (2.55, 0.02, 0.75), 6, 1.0, rng, pitch=(40, 66), w=0.46, yaw0=50, spread=220)
    jb.fern(m, d, "fougere_dos", (1.9, 0.02, -0.92), 5, 0.8, rng, pitch=(40, 64), w=0.42, yaw0=180, spread=200)
    for i, (x, z, h) in enumerate(((-2.0, 0.95, 0.34), (-1.4, 0.9, 0.3), (0.3, 0.7, 0.26), (1.5, 0.95, 0.32), (2.3, 1.0, 0.3),
                                   (-0.7, 0.3, 0.24), (0.8, -0.2, 0.26), (-1.8, -0.95, 0.3), (2.9, 0.1, 0.32))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    m.fx("fx_leaf_0", (-0.6, 4.6, 0.1))
    m.fx("fx_leaf_1", (1.2, 4.0, 0.0))
    m.collide((-2.5, 0.0, -0.75, -1.3, 2.7, 0.75))
    m.collide((1.3, 0.0, -0.75, 2.5, 2.7, 0.75))
    m.collide((-2.4, 2.7, -0.55, -1.1, 3.9, 0.55))
    m.collide((1.1, 2.7, -0.55, 2.4, 3.9, 0.55))
    m.collide((-1.7, 3.9, -0.55, 1.7, 4.72, 0.55))
    return m


def main():
    return jb.finish(build(), light=0, required=REQUIRED, yaw=-14, pitch=12)


if __name__ == "__main__":
    main()
