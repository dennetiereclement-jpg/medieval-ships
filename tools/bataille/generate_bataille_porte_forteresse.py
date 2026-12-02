"""bataille_porte_forteresse (1.40.0, groupe L, 6 couleurs) : porte de forteresse detruite (case 18 de
ref140/siege.png).

Grande arche de pierre pale qu'on PASSE dessous : deux piliers couronnes d'une assise de gros blocs (tours), murs
exterieurs plus bas couverts de lierre, arc surbaisse en assises a gradins et clef saillante. Les vantaux de bois ont
ete arraches : celui de gauche, a planches aux bouts eclates, deux bandes de fer cloutees et une penture, s'appuie de
travers contre le pilier gauche ; celui de droite git au sol devant l'arche (bandes de fer, traverses au dos) ; un
reste de vantail aux planches cassees tient encore au pilier droit. Deux bannieres de la couleur (epees croisees, bas
dechire en pointes, pampilles dorees) pendent sous les couronnes, a des perches aux embouts de laiton (os wave_0,
wave_1). Gros blocs du soubassement, blocs tombes, eclats, mousse, herbes.
Passage libre sous l'arche : 1.9 bloc de large (x -1.25 .. 0.65) x 3.05 de haut au moins (3.35 au milieu).
~6.2 x 4.2 x 2.6 blocs. Os : wave_0, wave_1.
    python3 tools/bataille/generate_bataille_porte_forteresse.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_l as bl  # noqa: E402

P = bl.P
NAME = "bataille_porte_forteresse"
REQUIRED = ("wave_0", "wave_1")
Z0, Z1 = -0.6, 0.6            # piliers
AX = 1.25                     # bords de la baie (x = +-AX)
SPRING = 2.45                 # naissance de l'arc
RI, RIY = AX, 0.95            # intrados
RO, ROY = 2.4, 1.62           # extrados
BODY = 3.45                   # haut du corps des piliers
CAP = 4.12                    # haut des couronnes
OUT_TOP = 3.1                 # haut des murs exterieurs


def arch(m, bone, rng, clip=1.42, heights=(0.3, 0.3, 0.3, 0.3, 0.32, 0.3), piece=0.42, kw=0.28):
    """Arc surbaisse en assises a gradins : le bord interieur de chaque assise suit l'intrados (pris au bas de
    l'assise : aucune pierre ne descend dans la baie), le bord exterieur l'extrados ; coupe a |x| <= clip (les
    naissances s'encastrent dans les piliers) ; au-dessus de la cle de l'intrados, les assises laissent la place de la
    clef (|x| < kw)."""
    out = []
    y, c = SPRING, 0
    top = SPRING + ROY
    crown = SPRING + RIY
    while y < top - 0.08:
        hh = heights[min(c, len(heights) - 1)]
        hh = min(hh, top - y)
        if top - (y + hh) < 0.1:
            hh = top - y
        ym = y + hh * 0.5 - SPRING
        xo = min(clip, RO * math.sqrt(max(0.0, 1 - (ym / ROY) ** 2)))
        xi = RI * math.sqrt(max(0.0, 1 - ((y - SPRING) / RIY) ** 2)) if y < crown - 1e-6 else 0.0
        if xi < kw and y >= crown - 0.3:
            xi = kw                                        # place de la clef
        spans = [(-xo, -xi), (xi, xo)]
        for si, (x0, x1) in enumerate(spans):
            if x1 - x0 < 0.08:
                continue
            n = max(1, int(round((x1 - x0) / piece)))
            cuts = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
            for k in range(1, n):
                cuts[k] += rng.uniform(-0.06, 0.06)
            for k in range(n):
                a, b = cuts[k], cuts[k + 1]
                mm = "rock_moss" if (y + hh > top - 0.3 and rng.random() < 0.35) else "rock"
                out.append(m.box(bone, m.uniq("arc_%d_%d_%d" % (c, si, k)), a, y, Z0 + 0.06 - rng.choice((0, 1, 2)) * P,
                                 b, y + hh + rng.choice((0, 0, 1)) * P, Z1 - 0.06 + rng.choice((0, 1, 2)) * P, mm))
        y += hh
        c += 1
    return out


def build():
    m = bl.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(18)
    H = (0.36, 0.42, 0.44)
    # ---- piliers (tours) et murs exterieurs
    lp, ltop = bl.wall(m, r, "pilier_g", -2.48, -AX, 0.0, BODY, Z0, Z1, rng, heights=H, lengths=(0.38, 0.44, 0.5),
                       moss_rows=0, moss_p=0.0)
    rp, rtop = bl.wall(m, r, "pilier_d", AX, 2.42, 0.0, BODY, Z0, Z1, rng, heights=H, lengths=(0.38, 0.44, 0.5),
                       moss_rows=0, moss_p=0.0)

    def out_top_l(x):
        return OUT_TOP if x > -2.82 else 2.62
    lo_, lot = bl.wall(m, r, "mur_ext_g", -3.06, -2.48, 0.0, OUT_TOP, Z0 + 0.12, Z1 - 0.12, rng, heights=H,
                       lengths=(0.3, 0.32), top=out_top_l, moss_rows=1, moss_p=0.7)

    def out_top_r(x):
        return OUT_TOP + 0.1 if x < 2.75 else 2.7
    ro_, rot_ = bl.wall(m, r, "mur_ext_d", 2.42, 3.04, 0.0, OUT_TOP + 0.1, Z0 + 0.12, Z1 - 0.12, rng, heights=H,
                        lengths=(0.3, 0.34), top=out_top_r, moss_rows=1, moss_p=0.7)
    # couronnes : deux assises de gros blocs, la premiere en encorbellement
    lc = bl.lintel(m, r, "couronne_g1", -2.62, -1.3, BODY, BODY + 0.32, Z0 - 0.06, Z1 + 0.06, rng, pieces=(0.42, 0.46))
    lc += bl.lintel(m, r, "couronne_g2", -2.56, -1.36, BODY + 0.32, CAP, Z0 - 0.02, Z1 + 0.02, rng, pieces=(0.58, 0.62))
    rc = bl.lintel(m, r, "couronne_d1", 1.3, 2.58, BODY, BODY + 0.32, Z0 - 0.06, Z1 + 0.06, rng, pieces=(0.42, 0.46))
    rc += bl.lintel(m, r, "couronne_d2", 1.36, 2.52, BODY + 0.32, CAP - 0.05, Z0 - 0.02, Z1 + 0.02, rng,
                    pieces=(0.58, 0.62))
    # ---- arc et clef
    ring = arch(m, r, rng)
    key = m.box(r, "clef", -0.28, SPRING + RIY - 0.04, Z0 + 0.02, 0.28, SPRING + ROY + 0.26, Z1 - 0.02, "rock")
    # soubassement : gros blocs devant le pied des piliers
    base = [m.box(r, "socle_g0", -3.14, 0.0, Z1 - 0.02, -2.6, 0.48, Z1 + 0.36, "rock"),
            m.box(r, "socle_g1", -2.6, 0.0, Z1 - 0.02, -2.0, 0.42, Z1 + 0.3, "rock_moss"),
            m.box(r, "socle_g2", -2.0, 0.0, Z1 - 0.02, -1.42, 0.5, Z1 + 0.34, "rock"),
            m.box(r, "socle_g3", -2.92, 0.48, Z1 - 0.02, -2.4, 0.84, Z1 + 0.2, "rock"),
            m.box(r, "socle_d0", 1.42, 0.0, Z1 - 0.02, 2.02, 0.46, Z1 + 0.32, "rock_moss"),
            m.box(r, "socle_d1", 2.02, 0.0, Z1 - 0.02, 2.6, 0.5, Z1 + 0.36, "rock"),
            m.box(r, "socle_d2", 2.6, 0.0, Z1 - 0.02, 3.12, 0.42, Z1 + 0.3, "rock"),
            m.box(r, "socle_d3", 2.2, 0.5, Z1 - 0.02, 2.78, 0.86, Z1 + 0.18, "rock")]
    # ---- vantail gauche arrache, appuye de travers contre le pilier gauche (ouvert vers l'avant)
    W1, H1 = 1.18, 2.42
    bl.door(m, r, "vantail_g", (-AX + 0.05, 0.0, Z1 + 0.06), W1, H1, 0.12, rng,
            tops=[0.93, 1.0, 0.96, 0.88, 0.97], bands=(0.42, 1.72), strap=(-AX + 0.65, 0.62, 1.62))
    R1 = bl._ry(-30.0) @ bl._rz(-5.0) @ bl._rx(-7.0)
    bl.rotate_group(m, "vantail_g", R1, (-AX + 0.05, 0.0, Z1 + 0.06))
    # ---- reste du vantail droit, encore pendu au pilier droit (ouvert vers l'arriere)
    bl.door(m, r, "vantail_reste", (AX - 0.74, 0.0, -0.3), 0.72, 1.62, 0.12, rng, tops=[0.62, 1.0, 0.78],
            bands=(0.3, 0.86), plank=0.24)
    bl.rotate_group(m, "vantail_reste", bl._ry(-36.0), (AX - 0.02, 0.0, -0.18))
    # ---- vantail droit tombe a plat devant l'arche, un bout souleve sur un bloc
    # couche presque a plat (face avant vers le ciel), long axe vers la droite, bout du haut (eclate) souleve sur
    # le soubassement du pilier droit
    FP = (0.0, 0.0, 0.78)
    bl.door(m, r, "vantail_tombe", FP, 1.04, 1.95, 0.12, rng, tops=[0.97, 0.9, 1.0, 0.84],
            bands=(0.32, 1.42), plank=0.26, battens=True)
    bl.rotate_group(m, "vantail_tombe", bl._ry(-80.0) @ bl._rx(-76.0), FP)
    # ---- bannieres sous les couronnes (perches a embouts de laiton, boucles de tissu)
    for i, (x0, x1) in enumerate(((-2.5, -1.46), (1.42, 2.46))):
        zc = Z1 + 0.2
        yp = BODY - 0.02
        cx = (x0 + x1) / 2
        bl.pole_h(m, r, "perche_%d" % i, x0, x1, yp, zc, th=0.11, ropes=(cx - 0.24, cx + 0.24), tie="cloth")
        for sx in (x0 + 0.1, x1 - 0.1):
            m.box(r, m.uniq("support_%d" % i), sx - 0.04, yp - 0.05, Z1 + 0.04, sx + 0.04, yp + 0.03, zc - 0.05, "iron_s")
        wb = m.bone("wave_%d" % i, pivot=(cx, yp - 0.03, zc))
        bl.banner(m, wb, "banniere_%d" % i, cx - 0.33, cx + 0.33, yp - 0.03, zc, 1.78, "banner_siege", lanes=3, yaw=8.0)
    # ---- mousse et lierre
    for b in lc[-1:] + ring[-6:] + lot + rot_:
        if rng.random() < 0.6:
            bl.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5)), cover=rng.uniform(0.45, 0.8),
                        over=P / 2, sides=("+z",), fr=0.22, frb=d)
    zf = Z1 - 0.12 + 2 * P + 1.0 / 64
    for b in lo_ + ro_:
        if b.lo[1] > 0.3 and rng.random() < 0.8:
            bl.ivy_patch(m, d, "cut_lierre_ext", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.02, b.hi[1] + 0.04,
                         (b.hi[1] - b.lo[1]) + 0.12, off=3 * P + rng.choice((0, 1)) / 64.0)
    for i, (x, top, L) in enumerate(((-2.95, 2.64, 2.2), (-2.72, 3.02, 2.5), (-2.55, 3.02, 1.6), (2.55, 3.12, 2.4),
                                     (2.78, 3.12, 2.6), (2.95, 2.72, 2.0))):
        bl.ivy(m, d, "cut_lierre", (x, top, zf + 2 * P + (i % 2) / 64.0), L, "+z", w=0.42, rng=rng)
    for i, (z, L) in enumerate(((0.3, 2.3), (-0.15, 1.8), (0.0, 1.2))):
        bl.ivy(m, d, "cut_lierre_flanc", (-3.06 - 3 * P - (i % 2) / 64.0, 2.62, z), L, "-x", w=0.42, rng=rng)
        bl.ivy(m, d, "cut_lierre_flanc", (3.04 + 3 * P + (i % 2) / 64.0, 2.72, z), L + 0.2, "+x", w=0.42, rng=rng)
    # lierre qui pend de l'arc et des couronnes
    for i, (x, top, L) in enumerate(((-1.05, SPRING + 0.28, 0.7), (0.95, SPRING + 0.3, 0.9), (-2.4, BODY + 0.02, 0.9),
                                     (2.38, BODY + 0.02, 1.1), (-0.62, 3.6, 0.5))):
        bl.ivy(m, d, "cut_lierre_arc", (x, top, Z1 + 0.06 + (i % 2) / 64.0), L, "+z", w=0.36, rng=rng)
    bl.ivy(m, d, "cut_lierre_dos", (-2.7, 3.02, Z0 + 0.12 - 2 * P - 1.0 / 64), 1.8, "+z", w=0.42, rng=rng)
    bl.ivy(m, d, "cut_lierre_dos", (2.8, 3.12, Z0 + 0.12 - 2 * P - 1.0 / 64), 2.0, "+z", w=0.42, rng=rng)
    # ---- gravats, blocs tombes, herbes
    bl.fallen_block(m, "bloc_tombe", (-0.55, 0.0, 1.22), (0.42, 0.3, 0.36), yaw=18, tilt=6)
    bl.fallen_block(m, "bloc_tombe", (1.95, 0.0, 1.3), (0.44, 0.32, 0.38), yaw=-14, tilt=4, mat="rock_moss")
    bl.fallen_block(m, "bloc_tombe", (-2.3, 0.0, 1.32), (0.4, 0.28, 0.34), yaw=24, tilt=-5)
    bl.fallen_block(m, "bloc_tombe", (2.75, 0.0, 1.22), (0.36, 0.26, 0.32), yaw=-30, tilt=0)
    bl.fallen_block(m, "bloc_tombe", (-1.45, 0.0, 1.28), (0.34, 0.24, 0.3), yaw=10, tilt=5, mat="rock_moss")
    bl.fallen_block(m, "bloc_tombe", (0.35, 0.0, -0.95), (0.4, 0.3, 0.34), yaw=-22, tilt=6)
    bl.fallen_block(m, "bloc_tombe", (-2.6, 0.0, -0.95), (0.42, 0.3, 0.36), yaw=12, tilt=-4)
    bl.debris(m, d, "eclat", ((-1.0, 1.25), (-0.15, 1.35), (0.55, 0.62), (0.9, 1.45), (1.5, 1.42), (-1.85, 1.3),
                              (-2.85, 1.15), (3.0, 1.2), (-0.3, 0.75, 0.18), (0.25, 0.3, 0.16), (-0.6, -0.4, 0.2),
                              (-1.0, -0.85), (1.1, -0.95), (2.4, -0.9), (-2.0, -0.9)), rng)
    bl.grass(m, d, "herbe_haute", ((-3.1, 0.75, 0.48), (3.12, 0.72, 0.5), (-1.2, 1.0, 0.38), (1.3, 0.98, 0.4),
                                   (-0.1, 1.05, 0.32)), rng, mats=("tall_0", "tall_1"))
    bl.grass(m, d, "herbe", ((-2.7, 1.3), (-1.7, 1.5), (-0.8, 1.45), (0.4, 1.55), (1.2, 1.25), (2.3, 1.55), (2.95, 1.0),
                             (-0.9, -0.75), (0.8, -0.8), (-2.3, -0.85), (1.9, -0.85), (0.0, 0.2)), rng)
    bl.tuft(m, d, "plante_seche", (-0.8, 0.0, 0.85), 0.36, rng, mat=("dry_0", "dry_1"))
    # ---- colliders : piliers, murs, couronnes, arc (le passage reste libre), vantaux
    m.collide((-3.06, 0.0, Z0, -AX, BODY, Z1))
    m.collide((-2.62, BODY, Z0 - 0.06, -1.3, CAP, Z1 + 0.06))
    m.collide((AX, 0.0, Z0, 3.04, BODY, Z1))
    m.collide((1.3, BODY, Z0 - 0.06, 2.58, CAP - 0.05, Z1 + 0.06))
    m.collide((-AX, SPRING + 0.6, Z0 + 0.06, -0.97, SPRING + ROY - 0.3, Z1 - 0.06))
    m.collide((0.97, SPRING + 0.6, Z0 + 0.06, AX, SPRING + ROY - 0.3, Z1 - 0.06))
    m.collide((-0.97, SPRING + 0.9, Z0 + 0.06, 0.97, SPRING + ROY + 0.26, Z1 - 0.06))
    m.collide((-3.14, 0.0, Z1, -1.42, 0.84, Z1 + 0.36))
    m.collide((1.42, 0.0, Z1, 3.12, 0.86, Z1 + 0.36))
    m.collide((-1.22, 0.0, Z1 + 0.1, -0.62, 2.2, Z1 + 0.62))       # vantail appuye
    m.collide((0.66, 0.0, -0.75, AX, 1.5, -0.1))                     # reste du vantail
    m.collide((0.1, 0.0, 0.62, 1.6, 0.3, 1.75))                      # vantail tombe (on l'enjambe)
    return m


def main():
    return bl.finish(build(), light=0, required=REQUIRED, variants=True, yaw=-16, pitch=12)


if __name__ == "__main__":
    main()
