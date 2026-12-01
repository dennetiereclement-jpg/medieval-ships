"""necro_cercle_rituel (1.37.0, groupe F) : cercle rituel brise (case 16 de necro2.png).

Plateforme circulaire de dalles sombres (~4.1 blocs de diametre, 0.3 de haut, on marche dessus) bordee de pierres
taillees, entamee a l'avant gauche (breche, blocs tombes) ; sur le sol, un cercle magique lumineux (couleur de la
variante) : anneau exterieur, bande de runes, rayons, anneau moyen (PLAN decoupe, pulse) et, au centre, un sceau
de runes qui tourne lentement (PLAN decoupe, spin). Une coulee (sang, energie, poison, givre) deborde par l'avant.
Autour : pile de blocs haute a l'arriere gauche, deux piles portant des bougies (cire et flamme de la variante),
blocs effondres a droite et devant, mousse, herbe.
~5 x 1.5 x 5 blocs. Os : pulse_0 (runes) > spin_0 (sceau central), flicker_0, flicker_1, fx_flame_0, fx_flame_1,
fx_rise_0, fx_rise_1.
    python3 tools/necro/generate_necro_cercle_rituel.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_cercle_rituel"
REQUIRED = ("pulse_0", "spin_0", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1", "fx_rise_0")
FLOOR = 0.36
CELL = 0.25
N = 16          # cellules de 1/4 de bloc sur [-2, 2]


def cells():
    """Grille du sol : ensemble des cellules (i, k) presentes (memes bords que la decoupe des runes)."""
    out = set()
    for i in range(N):
        for k in range(N):
            x, z = -2 + (i + 0.5) * CELL, -2 + (k + 0.5) * CELL
            if nf.cercle_floor(x, z):
                out.add((i, k))
    return out


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(16)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    C = cells()
    # ---- dalles du sol : une boite par rangee de cellules contigues (le long de x)
    rows = []
    for k in range(N):
        i = 0
        while i < N:
            if (i, k) in C:
                j = i
                while (j + 1, k) in C:
                    j += 1
                rows.append((i, j, k))
                i = j + 1
            else:
                i += 1
    for n, (i, j, k) in enumerate(rows):
        bx("sol_%d" % n, -2 + i * CELL, 0.0, -2 + k * CELL, -2 + (j + 1) * CELL, FLOOR, -2 + (k + 1) * CELL,
           {"all": "stone", "+y": "dark"})
    # ---- bordure de pierres taillees sur le pourtour (pas sur la breche : bord casse)
    def breach(i, k):
        x, z = -2 + (i + 0.5) * CELL, -2 + (k + 0.5) * CELL
        return x < -0.3 and z > 0.3 and math.hypot(x, z) < 2.2
    rim = []
    for (i, k) in sorted(C):
        out = [(i + di, k + dk) for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i + di, k + dk) not in C]
        if not out:
            continue
        missing_breach = all(breach(*o) for o in out) and breach(i, k)
        if missing_breach:
            continue
        rim.append((i, k, out))
    mats = ("block", "block_b", "block_light", "block_violet", "block")
    tops = (0.5, 0.56, 0.53, 0.6, 0.5, 0.57)
    for n, (i, k, out) in enumerate(rim):
        x0, z0 = -2 + i * CELL, -2 + k * CELL
        x1, z1 = x0 + CELL, z0 + CELL
        for (oi, ok) in out:                # deborde de 0.04 vers l'exterieur
            if oi > i:
                x1 += 0.04
            if oi < i:
                x0 -= 0.04
            if ok > k:
                z1 += 0.04
            if ok < k:
                z0 -= 0.04
        bx("bord_%d" % n, x0, 0.0, z0, x1, tops[n % len(tops)] - (0.03 if n % 7 == 3 else 0.0), z1, mats[n % len(mats)])
    # ---- runes : plan fixe (pulse) et sceau central tournant (spin)
    pul = m.bone("pulse_0", pivot=(0.0, FLOOR, 0.0))
    m.plane(pul, "glow_cut_cercle", (0.0, FLOOR + 3.0 / 64, 0.0), (2 * nf.CERCLE_R, 2 * nf.CERCLE_R), "glow_cut_cercle",
            axis="y")
    spn = m.bone("spin_0", parent=pul, pivot=(0.0, FLOOR, 0.0))
    m.plane(spn, "glow_cut_sceau", (0.0, FLOOR + 5.0 / 64, 0.0), (2 * nf.ANNEAU_R, 2 * nf.ANNEAU_R), "glow_cut_anneau",
            axis="y")
    # ---- coulee qui deborde a l'avant (couleur de la variante) et flaque
    front = sorted([b for b in m.boxes if b.name.startswith("bord_") and b.hi[2] > 1.7 and abs((b.lo[0] + b.hi[0]) / 2) < 0.9],
                   key=lambda b: b.lo[0])
    for n, b in enumerate(front[::2][:4]):
        nf.streak(m, r, "coulee_%d" % n, b, "+z", 0.5, b.hi[1] - 0.04 - 0.06 * (n % 2), w=2 * P if n % 2 else 3 * P,
                  drop=0.0)
    if front:
        m.box(r, "coulee_sol", front[0].lo[0] + 0.1, 0.0, front[0].hi[2] + 0.02, front[0].lo[0] + 0.7, P, front[0].hi[2] + 0.3,
              "flow")
    bx("coulee_dessus", -0.16, FLOOR, 1.6, 0.3, FLOOR + 1.0 / 64, 2.0, "flow")
    # ---- blocs effondres dans la breche, piles autour
    for n, (x, z, s, h, mat) in enumerate(((-1.45, 1.25, 0.42, 0.34, "block"), (-1.02, 1.72, 0.36, 0.26, "block_b"),
                                           (-1.82, 0.72, 0.3, 0.2, "block_violet"), (-0.62, 1.95, 0.26, 0.14, "block"))):
        bx("eboulis_%d" % n, x - s / 2, 0.0, z - s / 2, x + s / 2, h, z + s / 2, mat)
    # pile haute arriere gauche
    bx("pile_ag_0", -1.92, 0.0, -1.92, -1.28, 0.62, -1.28, "block")
    bx("pile_ag_1", -1.88, 0.62, -1.88, -1.3, 1.22, -1.32, "block_violet")
    bx("pile_ag_2", -1.8, 1.22, -1.76, -1.42, 1.46, -1.4, "block_b")
    bx("pile_ag_3", -1.36, 0.0, -2.1, -0.94, 0.42, -1.7, "block_violet")
    # pile gauche avec bougie
    bx("pile_g_0", -2.46, 0.0, -0.46, -1.9, 0.56, 0.1, "block_b")
    bx("pile_g_1", -2.42, 0.56, -0.42, -1.94, 0.96, 0.06, "block")
    bx("pile_g_2", -2.5, 0.0, 0.1, -2.06, 0.34, 0.54, "block_violet")
    nf.candle(m, "bougie_g", -2.18, 0.96, -0.18, w=0.26, h=0.38, n=0, flame=0.36)
    # pile arriere droite avec bougie
    bx("pile_ad_0", 1.16, 0.0, -2.16, 1.74, 0.62, -1.58, "block")
    bx("pile_ad_1", 1.74, 0.0, -1.84, 2.08, 0.34, -1.36, "block_violet")
    bx("pile_ad_2", 1.2, 0.62, -2.1, 1.7, 0.84, -1.62, "block_b")
    nf.candle(m, "bougie_ad", 1.45, 0.84, -1.86, w=0.26, h=0.38, n=1, flame=0.36)
    # pile droite
    bx("pile_d_0", 1.86, 0.0, -0.4, 2.44, 0.58, 0.2, "block_light")
    bx("pile_d_1", 1.9, 0.58, -0.34, 2.38, 1.08, 0.14, "block")
    bx("pile_d_2", 1.84, 0.0, 0.2, 2.36, 0.48, 0.74, "block_violet")
    bx("pile_d_3", 1.96, 1.08, -0.26, 2.28, 1.22, 0.04, "block_b")
    # amas avant droit
    bx("amas_ad_0", 0.92, 0.0, 1.48, 1.5, 0.6, 2.06, "block")
    bx("amas_ad_1", 0.98, 0.6, 1.54, 1.42, 0.96, 2.0, "block_light")
    bx("amas_ad_2", 1.46, 0.0, 1.3, 1.82, 0.3, 1.7, "block_b")
    # ---- mousse, lianes, herbe
    nf.crust(m, m.detail, "mousse_pile_d", B["pile_d_3"], "moss", th=P, cover=0.9, rng=rng)
    nf.crust(m, m.detail, "mousse_amas", B["amas_ad_2"], "moss", th=P, cover=0.8, rng=rng)
    nf.crust(m, m.detail, "mousse_pile_g", B["pile_g_0"], "moss", th=P, cover=0.35, rng=rng)
    nf.moss_hang(m, "mousse_pend_d", 2.44, 0.58, -0.1, 0.5, 0.4, axis="x", sgn=1)
    nf.moss_hang(m, "mousse_pend_d2", 2.36, 0.48, 0.47, 0.44, 0.3, axis="x", sgn=1)
    nf.moss_hang(m, "mousse_pend_ad", 1.2, 0.96, 2.0, 0.3, 0.4, axis="z", sgn=1)
    nf.vine(m, "liane_pile_d", (2.38 + P, 1.08, -0.1), 0.8, "x", 1, leaves=0.5)
    for n, (x, z, h) in enumerate(((-2.5, 0.55, 0.3), (2.55, 0.9, 0.3), (-1.9, 1.5, 0.24), (1.9, 1.85, 0.24),
                                   (2.4, -1.2, 0.28), (-2.3, -1.3, 0.26), (0.1, 2.35, 0.2), (-0.9, -2.3, 0.2),
                                   (-1.2, 2.1, 0.22))):
        nf.tuft(m, "herbe_%d" % n, x, z, h=h, w=0.32, mat="cut_grass" if n % 3 else "cut_grass_b")
    m.fx("fx_rise_0", (0.0, FLOOR + 0.2, 0.0))
    m.fx("fx_rise_1", (0.9, FLOOR + 0.2, -0.7))
    # ---- colliders : dalle (rangees groupees par deux), piles
    for n in range(0, N, 2):
        rr = [(i, j, k) for (i, j, k) in rows if k in (n, n + 1)]
        if not rr:
            continue
        x0 = min(-2 + i * CELL for i, j, k in rr)
        x1 = max(-2 + (j + 1) * CELL for i, j, k in rr)
        m.collide((x0, 0.0, -2 + n * CELL, x1, FLOOR, -2 + (n + 2) * CELL))
    m.collide((-1.92, 0.0, -1.92, -1.28, 1.46, -1.28))
    m.collide((-2.5, 0.0, -0.46, -1.9, 0.96, 0.54))
    m.collide((1.16, 0.0, -2.16, 1.74, 0.84, -1.58))
    m.collide((1.84, 0.0, -0.4, 2.44, 1.22, 0.74))
    m.collide((0.92, 0.0, 1.48, 1.5, 0.96, 2.06))
    return m


SOURCES = ({"box": ((-1.7, FLOOR, -1.7), (1.7, FLOOR + 0.05, 1.7)), "r": 0.7, "k": 0.3},
           {"p": (-2.18, 1.55, -0.18), "r": 1.0, "k": 0.6}, {"p": (1.45, 1.42, -1.86), "r": 1.0, "k": 0.6})


def main():
    return nf.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-10, pitch=32)


if __name__ == "__main__":
    main()
