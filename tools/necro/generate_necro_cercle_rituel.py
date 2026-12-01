"""necro_cercle_rituel (1.37.0, groupe F) : cercle rituel brise (case 16 de necro2.png).

Plateforme circulaire de dalles sombres (~4.4 blocs de diametre, 0.36 de haut, on marche dessus) ceinte d'un
ANNEAU LISSE de 24 pierres taillees tournees selon le cercle (pas d'escalier visible), entamee a l'avant gauche :
breche au bord casse, pierres du rebord tombees, coulee lumineuse (couleur de la variante) qui s'en echappe et
s'etale au sol. Sur le sol, le cercle magique lumineux : cercles concentriques et huit RAYONS continus du centre a
l'anneau exterieur, runes et points (PLAN decoupe fixe, pulse) ; seul un anneau interieur de runes tourne
lentement (PLAN decoupe, spin) : les rayons restent alignes. Coulees lumineuses sur l'avant. Autour : pile haute a
l'arriere gauche, deux piles portant des bougies (cire et flamme de la variante), blocs effondres a droite et
devant, mousse, herbe.
~5 x 1.8 x 5 blocs. Os : pulse_0 (runes, coulees lumineuses) > spin_0 (anneau de runes), flicker_0, flicker_1,
fx_flame_0, fx_flame_1, fx_rise_0, fx_rise_1.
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
RIM_IN, RIM_OUT = 1.78, 2.18


def cells():
    """Grille du sol : ensemble des cellules (i, k) presentes (memes bords que la decoupe des runes)."""
    out = set()
    for i in range(N):
        for k in range(N):
            x, z = -2 + (i + 0.5) * CELL, -2 + (k + 0.5) * CELL
            if nf.cercle_floor(x, z):
                out.add((i, k))
    return out


def rotated(m, bone, name, c, size, yaw, mat):
    """Boite tournee de `yaw` degres autour de la verticale, centre c, posee au sol (pas de dessous)."""
    x, y, z = c
    sx, sy, sz = size
    return m.box(bone, name, x - sx / 2, y - sy / 2, z - sz / 2, x + sx / 2, y + sy / 2, z + sz / 2,
                 {"all": mat, "-y": None} if y - sy / 2 <= 1e-6 else mat, rot=nf._ry(yaw))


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
    # ---- anneau lisse : 24 pierres taillees tournees selon le cercle (hauteurs alternees), sauf dans la breche
    mats = ("block", "block_b", "block_light", "block_violet", "block_b", "block")
    tops = (0.5, 0.56, 0.52, 0.59)
    rim = {}
    for n in range(24):
        th = (n + 0.5) * 15.0
        if nf.BRECHE[0] < th < nf.BRECHE[1]:
            continue
        h = tops[n % 4]
        rc = (RIM_IN + RIM_OUT) / 2
        c = (rc * math.cos(math.radians(th)), h / 2, rc * math.sin(math.radians(th)))
        rim[n] = rotated(m, r, "bord_%d" % n, c, (0.6, h, RIM_OUT - RIM_IN), 90.0 - th, mats[n % len(mats)])
    # pierres du rebord tombees devant la breche
    for n, (th, rr, yaw, h, mat) in enumerate(((118.0, 2.42, 30.0, 0.34, "block"), (140.0, 2.5, -14.0, 0.28, "block_b"),
                                                (161.0, 2.38, 52.0, 0.3, "block_violet"), (132.0, 1.62, 8.0, 0.18, "block"))):
        c = (rr * math.cos(math.radians(th)), h / 2, rr * math.sin(math.radians(th)))
        rotated(m, r, "pierre_tombee_%d" % n, c, (0.5, h, 0.38), yaw, mat)
    # ---- runes : plan fixe (cercles + rayons continus, pulse) et anneau de runes tournant (spin)
    pul = m.bone("pulse_0", pivot=(0.0, FLOOR, 0.0))
    m.plane(pul, "glow_cut_cercle", (0.0, FLOOR + 3.0 / 64, 0.0), (2 * nf.CERCLE_R, 2 * nf.CERCLE_R), "glow_cut_cercle",
            axis="y")
    spn = m.bone("spin_0", parent=pul, pivot=(0.0, FLOOR, 0.0))
    m.plane(spn, "glow_cut_anneau", (0.0, FLOOR + 5.0 / 64, 0.0), (2 * nf.ANNEAU_R, 2 * nf.ANNEAU_R), "glow_cut_anneau",
            axis="y")
    # ---- coulee LUMINEUSE qui s'echappe de la breche (bord casse) et s'etale au sol, coulees sur l'avant
    edge = sorted(((i, k) for (i, k) in C if nf.BRECHE[0] < math.degrees(math.atan2(-2 + (k + 0.5) * CELL,
                                                                                       -2 + (i + 0.5) * CELL)) < nf.BRECHE[1]
                   and any((i + di, k + dk) not in C for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)))),
                  key=lambda c: math.hypot(-2 + (c[0] + 0.5) * CELL, -2 + (c[1] + 0.5) * CELL))
    pick = [c for c in edge if (c[0] + c[1]) % 2 == 0][:3]
    for n, (i, k) in enumerate(pick):
        x0, z0 = -2 + i * CELL, -2 + k * CELL
        if (i - 1, k) not in C:            # face ouest du bord casse
            m.box(pul, "glow_coulee_breche_%d" % n, x0 - 0.04, 0.0, z0 + 0.06, x0 + 0.02, FLOOR + 0.02, z0 + 0.19, "glow_flow")
            m.box(pul, "glow_flaque_breche_%d" % n, x0 - 0.42, 0.0, z0 - 0.06, x0 - 0.04, 0.03 + 0.016 * n, z0 + 0.3,
                  "glow_flow")
        else:                              # face avant
            z1 = z0 + CELL
            m.box(pul, "glow_coulee_breche_%d" % n, x0 + 0.06, 0.0, z1 - 0.02, x0 + 0.19, FLOOR + 0.02, z1 + 0.04, "glow_flow")
            m.box(pul, "glow_flaque_breche_%d" % n, x0 - 0.06, 0.0, z1 + 0.04, x0 + 0.32, 0.03 + 0.016 * n, z1 + 0.44,
                  "glow_flow")
    m.box(pul, "glow_ruisseau_breche", -0.92, FLOOR, 0.86, -0.7, FLOOR + 1.0 / 64, 1.12, "glow_flow")
    # coulees lumineuses sur la pierre avant de l'anneau (n = 5 : vers +z) et flaque au sol
    zf = RIM_OUT
    for n, (x, L, w) in enumerate(((-0.16, 0.42, 3 * P), (0.04, 0.3, 2 * P), (0.2, 0.5, 2 * P))):
        m.box(pul, "glow_coulee_av_%d" % n, x - w / 2, max(0.0, tops[5 % 4] - L), zf - 0.02, x + w / 2, tops[5 % 4] + 0.01,
              zf + 0.03, "glow_flow")
    m.box(pul, "glow_flaque_av", -0.3, 0.0, zf + 0.03, 0.34, 0.02, zf + 0.34, "glow_flow")
    m.box(pul, "glow_flaque_av_b", -0.1, 0.0, zf + 0.34, 0.2, 0.035, zf + 0.5, "glow_flow")
    m.box(pul, "glow_ruisseau_av", -0.2, FLOOR, 1.62, 0.24, FLOOR + 1.0 / 64, 1.86, "glow_flow")
    # ---- piles autour
    bx("pile_ag_0", -1.92, 0.0, -1.92, -1.28, 0.62, -1.28, "block")
    bx("pile_ag_1", -1.88, 0.62, -1.88, -1.3, 1.22, -1.32, "block_violet")
    bx("pile_ag_2", -1.8, 1.22, -1.76, -1.42, 1.46, -1.4, "block_b")
    bx("pile_ag_3", -1.36, 0.0, -2.3, -0.92, 0.42, -1.86, "block_violet")
    bx("pile_g_0", -2.5, 0.0, -0.46, -1.94, 0.64, 0.1, "block_b")
    bx("pile_g_1", -2.46, 0.64, -0.42, -1.98, 1.0, 0.06, "block")
    bx("pile_g_2", -2.56, 0.0, 0.1, -2.12, 0.36, 0.54, "block_violet")
    nf.candle(m, "bougie_g", -2.22, 1.0, -0.18, w=0.26, h=0.38, n=0, flame=0.36)
    bx("pile_ad_0", 1.16, 0.0, -2.36, 1.74, 0.66, -1.78, "block")
    bx("pile_ad_1", 1.74, 0.0, -2.04, 2.1, 0.38, -1.56, "block_violet")
    bx("pile_ad_2", 1.2, 0.66, -2.3, 1.7, 0.88, -1.82, "block_b")
    nf.candle(m, "bougie_ad", 1.45, 0.88, -2.06, w=0.26, h=0.38, n=1, flame=0.36)
    bx("pile_d_0", 2.02, 0.0, -0.4, 2.6, 0.62, 0.2, "block_light")
    bx("pile_d_1", 2.06, 0.62, -0.34, 2.54, 1.1, 0.14, "block")
    bx("pile_d_2", 2.0, 0.0, 0.2, 2.52, 0.46, 0.74, "block_violet")
    bx("pile_d_3", 2.12, 1.1, -0.26, 2.44, 1.24, 0.04, "block_b")
    bx("amas_ad_0", 1.1, 0.0, 1.66, 1.68, 0.62, 2.24, "block")
    bx("amas_ad_1", 1.16, 0.62, 1.72, 1.6, 0.98, 2.18, "block_light")
    bx("amas_ad_2", 1.68, 0.0, 1.4, 2.04, 0.32, 1.8, "block_b")
    # ---- mousse, lierre, herbe
    nf.crust(m, m.detail, "mousse_pile_d", B["pile_d_3"], "moss", th=P, cover=0.9, rng=rng)
    nf.crust(m, m.detail, "mousse_amas", B["amas_ad_2"], "moss", th=P, cover=0.8, rng=rng)
    nf.crust(m, m.detail, "mousse_pile_g", B["pile_g_2"], "moss", th=P, cover=0.7, rng=rng)
    nf.crust(m, m.detail, "mousse_pile_ag", B["pile_ag_3"], "moss", th=P, cover=0.6, rng=rng)
    nf.ivy(m, "lierre_pile_d", 2.6, 1.1, -0.1, 0.5, 0.75, axis="x", sgn=1, off=0.03, mat="cut_moss_hang")
    nf.ivy(m, "lierre_pile_d2", 2.52, 0.46, 0.47, 0.44, 0.36, axis="x", sgn=1, off=0.03, mat="cut_moss_hang")
    nf.ivy(m, "lierre_amas", 1.38, 0.98, 2.18, 0.34, 0.6, axis="z", sgn=1, off=0.03, mat="cut_moss_hang")
    nf.ivy(m, "lierre_pile_g", -2.22, 1.0, 0.06, 0.4, 0.5, axis="z", sgn=1, off=0.03, mat="cut_moss_hang")
    for n, (x, z, h) in enumerate(((-2.6, 0.75, 0.3), (2.7, 0.95, 0.3), (-2.0, 1.75, 0.24), (2.1, 1.95, 0.24),
                                   (2.5, -1.25, 0.28), (-2.4, -1.4, 0.26), (0.62, 2.45, 0.2), (-0.9, -2.45, 0.2),
                                   (-1.15, 2.3, 0.22), (2.3, -0.7, 0.24))):
        nf.tuft(m, "herbe_%d" % n, x, z, h=h, w=0.32, mat="cut_grass" if n % 3 else "cut_grass_b")
    m.fx("fx_rise_0", (0.0, FLOOR + 0.2, 0.0))
    m.fx("fx_rise_1", (-1.3, 0.3, 1.25))
    # ---- colliders : dalle (rangees groupees par deux, jusqu'a l'anneau), piles
    for n in range(0, N, 2):
        rr = [(i, j, k) for (i, j, k) in rows if k in (n, n + 1)]
        if not rr:
            continue
        x0 = min(-2 + i * CELL for i, j, k in rr)
        x1 = max(-2 + (j + 1) * CELL for i, j, k in rr)
        m.collide((x0, 0.0, -2 + n * CELL, x1, FLOOR, -2 + (n + 2) * CELL))
    m.collide((-1.92, 0.0, -1.92, -1.28, 1.46, -1.28))
    m.collide((-2.56, 0.0, -0.46, -1.94, 1.0, 0.54))
    m.collide((1.16, 0.0, -2.36, 1.74, 0.88, -1.78))
    m.collide((2.0, 0.0, -0.4, 2.6, 1.24, 0.74))
    m.collide((1.1, 0.0, 1.66, 1.68, 0.98, 2.24))
    return m


SOURCES = ({"box": ((-1.7, FLOOR, -1.7), (1.7, FLOOR + 0.05, 1.7)), "r": 0.6, "k": 0.16},
           {"p": (-1.4, 0.2, 1.3), "r": 0.8, "k": 0.6},
           {"p": (-2.22, 1.6, -0.18), "r": 1.0, "k": 0.6}, {"p": (1.45, 1.46, -2.06), "r": 1.0, "k": 0.6})


def main():
    return nf.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-10, pitch=32)


if __name__ == "__main__":
    main()
