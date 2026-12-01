"""jungle_pont_corde (1.37.0, groupe C) : pont de corde effondre (case 5 de jungle.png). ON MARCHE DESSUS.

Deux paires de piliers de pierre moussus (assises taillees, chapiteau moussu, lianes), traverses de bois entre les
piliers, tablier de planches abime qui s'affaisse au milieu (planches inclinees qui suivent la courbe, deux planches
manquantes, deux cassees a moitie, une qui pend), cordes porteuses sous les planches, rampes de corde detendues avec
suspentes nouees, marches de pierre aux deux bouts (sol -> 0.5 -> 1.0 : on monte sans sauter), eboulis, fougeres.
~8.1 x 3.6 x 3.4 blocs (fougeres comprises : 8.1 x 3.6 x 4.6). Colliders : planches restantes (dessus = dessus des planches, 1/8 d'epaisseur ; trous du tablier
sans boite), marches, piliers, rampes de corde (boites fines de 1/8). Os : sway_0 (suspente cassee), sway_1 (planche
qui pend), sway_2 (corde porteuse rompue), fx_leaf_0 / fx_leaf_1.
    python3 tools/jungle/generate_jungle_pont_corde.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_pont_corde"
XA = 2.66                 # face interieure des piliers
PX0, PX1 = 2.66, 3.48     # piliers (x) : 0.82 de large (vus de 3/4, jamais une fente entre pilier avant et arriere)
PZ0, PZ1 = 0.62, 1.42     # piliers (|z|)
DECK_END, SAG = 1.0, 0.24
DZ = 0.6                  # demi-largeur du tablier
RAIL_Y, RAIL_SAG = 3.3, 1.38
TH = 5 * P                # epaisseur des planches (tablier massif)
RZ = 0.66                 # z des rampes et des suspentes
RT = 1.25 * P             # demi-epaisseur des rampes et des suspentes (corde de 2.5 px)
REQUIRED = ("sway_0", "sway_1", "sway_2", "sway_3", "fx_leaf_0", "fx_leaf_1")
PLANK_MAT = {"+y": "plank_top", "-y": "plank_v", "+x": "plank_h", "-x": "plank_h", "+z": "plank_h", "-z": "plank_h"}


def deck_y(x):
    """Dessus du tablier en x (flat sous les piliers, parabole entre eux)."""
    if abs(x) >= XA:
        return DECK_END
    return DECK_END - SAG * (1 - (x / XA) ** 2)


def deck_slope(x):
    if abs(x) >= XA:
        return 0.0
    return SAG * 2 * x / XA ** 2


def rail_y(x, sag=RAIL_SAG):
    return RAIL_Y - sag * (1 - (x / XA) ** 2)


def pillar(m, r, name, x0, x1, z0, z1, top, rng, broken=False, jit=P / 2):
    y = 0.0
    k = 0
    heights = [0.5] + [0.46] * 8
    while y < top - 0.05:
        h = min(heights[k], top - y)
        j = (jit if k % 2 else 0.0) + (0.04 if k == 0 else 0.0)
        mat = rng.choice(("block_moss_j", "block_moss2", "block_j", "block_moss")) if k else "block_dark_moss"
        m.box(r, "%s_%d" % (name, k), x0 - j, y, z0 - j, x1 + j * 0.6, y + h, z1 + j * 0.6,
              {"all": mat, "+y": "block_top"})
        y += h
        k += 1
    if not broken:
        b = m.box(r, name + "_chapiteau", x0 - 0.05, y, z0 - 0.05, x1 + 0.05, y + 0.38, z1 + 0.05,
                  {"all": "wood_h", "+y": "moss", "+x": "wood_end", "-x": "wood_end"})
        y += 0.38
        jc.crust(m, m.detail, name + "_mousse", b, "moss", th=1.5 * P, cover=0.75, rng=rng)
        for key, (dx, dz) in (("+z", (0, 1)), ("-x", (-1, 0)), ("+x", (1, 0))):
            cx, cz = (x0 + x1) / 2 + dx * ((x1 - x0) / 2 + 0.05 + 1.5 * P), (z0 + z1) / 2 + dz * ((z1 - z0) / 2 + 0.05 + 1.5 * P)
            if key == "+z":
                m.plane(m.detail, name + "_drape_z", (cx, y - 0.2, cz), (x1 - x0, 0.4), "cut_drape")
            else:
                m.plane(m.detail, name + "_drape" + key[0].replace("+", "p").replace("-", "m"), (cx, y - 0.18, cz),
                        (z1 - z0, 0.36), "cut_drape", key="+x")
    return y


def build(seed=7, jit=P / 4, hoff=0.05):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(seed)
    # ---- piliers (le pilier arriere droit est casse plus bas)
    tops = {}
    for sx, nx in ((-1, "g"), (1, "d")):
        for sz, nz in ((1, "av"), (-1, "ar")):
            x0, x1 = sorted((sx * PX0, sx * PX1))
            z0, z1 = sorted((sz * PZ0, sz * PZ1))
            broken = (sx > 0 and sz < 0)
            top = 2.6 if broken else 3.42
            tops[(sx, sz)] = pillar(m, r, "pilier_%s%s" % (nx, nz), x0, x1, z0, z1, top, rng, broken, jit)
    # ---- traverses de bois sous le tablier, entre les piliers ; marches de pierre aux bouts
    for sx, nx in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((sx * 2.82, sx * 3.28))
        jc.beam(m, r, "traverse_" + nx, x0, DECK_END - TH - 0.16, -1.0, x1, DECK_END - TH, 1.0, end=False)
        s0, s1 = sorted((sx * PX1, sx * 4.0))
        m.box(r, "marche_" + nx, s0, 0.0, -0.52, s1, 0.5, 0.52, {"all": "block_moss_j", "+y": "block_top"})
        m.box(r, "marche_" + nx + "_b", s0 + (0.06 if sx > 0 else 0.0), 0.0, 0.52, s1 - (0.0 if sx > 0 else 0.06), 0.28,
              0.86, {"all": "block_dark_moss", "+y": "block_top"})
    # ---- planches (en travers), jointives, inclinees selon la pente du tablier ; sous les piliers, a plat
    NPL = 20
    pitch = 2 * PX1 / NPL
    xs = [-PX1 + pitch * (i + 0.5) for i in range(NPL)]
    missing = set()
    half_front = {7, 8, 11}    # moitie avant cassee (trou de 0.5 au plus en z : on ne passe pas au travers)
    half_back = {14, 15}       # moitie arriere cassee
    planks = []
    for i, x in enumerate(xs):
        if i in missing:
            continue
        inside = abs(x) < PX0 - 0.1
        z0 = -DZ + rng.choice((0.0, P, 2 * P)) - (rng.choice((0.0, 0.0, P, 2 * P)) if inside else 0.0)
        z1 = DZ + (rng.choice((-2 * P, -P, 0.0, P, 2 * P, 3 * P)) if inside else -rng.choice((0.0, P)))
        if i in half_front:
            z1 = 0.1 if i != 11 else -0.05
        if i in half_back:
            z0 = -0.08
        w = pitch + 0.012
        y = deck_y(x)
        ang = math.degrees(math.atan(deck_slope(x)))
        if i == 6:
            ang += 6.0            # planche voisine d'un trou, affaissee
        c = (x, y - TH / 2, (z0 + z1) / 2)
        if abs(ang) < 0.5:
            m.cbox(r, "planche_%d" % i, c, (w, TH, z1 - z0), PLANK_MAT)
        else:
            m.rbox(r, "planche_%d" % i, c, (w, TH, z1 - z0), PLANK_MAT, jc._rz(ang))
        planks.append((i, x, w, y, z0, z1))
    # ---- cordes porteuses sous les planches (avant / arriere), en escalier sous la courbe
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * (DZ - 0.06)
        pts = []
        for x in [-3.45] + [-XA + 0.19 * k for k in range(31)] + [3.45]:
            pts.append((x, deck_y(x) - TH - P + 0.06))
        boxes = []
        for k in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]
            if sz < 0 and 1.55 < xa < 2.1:
                continue                # corde arriere rompue (le bout pend : sway_2)
            if sz > 0 and any(abs((xa + xb) / 2 - xs[i]) < pitch * 0.62 for i in half_front):
                continue                # corde avant rompue sous les planches cassees
            yy = (ya + yb) / 2
            boxes.append(m.box(r, "porteuse_%s_%d" % (nz, k), xa - P, yy - P, z - P, xb + P, yy + P, z + P, "rope"))
    # ---- rampes de corde detendues (accrochees aux piliers) et suspentes
    rails = {}
    XBREAK = 1.25               # la rampe arriere est rompue ici (le bout pend : sway_3)
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * RZ
        pts = []
        n = 30
        for k in range(n + 1):
            x = -XA - 0.1 + (2 * XA + 0.2) * k / n
            xx = max(-XA, min(XA, x))
            pts.append((x, jc.snap(RAIL_Y - RAIL_SAG * (1 - (xx / XA) ** 2))))
        rails[sz] = pts
        for k in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]
            if sz < 0 and xb > XBREAK:
                break
            yy = (ya + yb) / 2
            m.box(r, "rampe_%s_%d" % (nz, k), xa - RT / 2, min(ya, yb) - RT, z - RT, xb + RT / 2, max(ya, yb) + RT, z + RT,
                  "rope")
            if k % 2 == 1 and -XA + 0.45 < xa < XA - 0.55 and abs(xa - XBREAK) > 0.45:   # mailles : un noeud / 2 troncons
                m.cbox(r, "maille_%s_%d" % (nz, k), ((xa + xb) / 2, yy, z), (2 * RT + P, 2 * RT + P, 2 * RT + P),
                       "rope").grow_ok = True
    # bout de la rampe arriere encore noue au pilier droit casse
    m.box(r, "rampe_ar_bout", PX0 - 0.35, tops[(1, -1)] - 0.2 - P, -RZ - P, PX0 + 0.1, tops[(1, -1)] - 0.2 + P,
          -RZ + P, "rope")
    hx = tuple(x + hoff for x in (-1.6, -0.8, 0.0, 0.8, 1.6))
    hx_back = tuple(x - 0.36 for x in hx if -2.7 < x - 0.36)   # decalees : jamais une fente entre deux suspentes vues de 3/4
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * RZ
        for k, x in enumerate(hx if sz > 0 else hx_back):
            if sz > 0 and k == 3:
                continue                # suspente cassee (sway_0)
            if sz < 0 and x > XBREAK:
                continue
            yt = np.interp(x, [p[0] for p in rails[sz]], [p[1] for p in rails[sz]])
            yb = deck_y(x) - TH - P
            m.box(r, "suspente_%s_%d" % (nz, k), x - RT, yb, z - RT, x + RT, yt, z + RT, "rope")
            m.cbox(r, "noeud_%s_%d" % (nz, k), (x, yt, z), (3 * P, 3 * P, 3 * P), "rope").grow_ok = True
            m.cbox(r, "noeud_b_%s_%d" % (nz, k), (x, yb + 0.16, z), (3 * P, 3 * P, 3 * P), "rope")
    # ---- os animes : suspente cassee, planche qui pend, corde porteuse rompue
    x = hx[3]
    yt = float(np.interp(x, [p[0] for p in rails[1]], [p[1] for p in rails[1]]))
    s0 = m.bone("sway_0", pivot=(x, yt, RZ))
    m.box(s0, "suspente_cassee", x - P, yt - 0.62, RZ - P, x + P, yt, RZ + P, "rope")
    m.cbox(s0, "suspente_cassee_bout", (x, yt - 0.62, RZ), (3 * P, 2 * P, 3 * P), "rope")
    xm = xs[7]
    yd = deck_y(xm) - TH
    s1 = m.bone("sway_1", pivot=(xm, yd, -(DZ - 0.1)))
    a1 = 34.0
    m.rbox(s1, "planche_pendante", (xm, yd - 0.26 * math.sin(math.radians(a1)), -(DZ - 0.1) + 0.26 * math.cos(math.radians(a1))),
           (0.22, TH, 0.52), PLANK_MAT, jc._rx(a1) @ jc._ry(6.0))
    xr = 1.55
    yr = deck_y(xr) - TH - P + 0.06
    s2 = m.bone("sway_2", pivot=(xr, yr, -(DZ - 0.06)))
    m.box(s2, "porteuse_rompue", xr - P, yr - 0.4, -(DZ - 0.06) - P, xr + P, yr, -(DZ - 0.06) + P, "rope")
    yb_ = float(np.interp(XBREAK, [p[0] for p in rails[-1]], [p[1] for p in rails[-1]]))
    s3 = m.bone("sway_3", pivot=(XBREAK, yb_, -RZ))
    m.box(s3, "rampe_rompue", XBREAK - P, yb_ - 0.7, -RZ - P, XBREAK + P, yb_ + P, -RZ + P, "rope")
    m.cbox(s3, "rampe_rompue_bout", (XBREAK, yb_ - 0.7, -RZ), (3 * P, 2 * P, 3 * P), "rope")
    # ---- vegetation : lianes sur les piliers, mousse, fougeres, herbes, eboulis
    for k, (x, ztop, L, mat) in enumerate(((-3.38, 3.75, 2.0, "cut_vine_a"), (-3.05, 3.75, 1.2, "cut_vine_b"),
                                           (-2.78, 3.75, 1.6, "cut_vine_c"), (2.75, 3.75, 1.5, "cut_vine_a"),
                                           (3.05, 3.75, 2.3, "cut_vine_b"), (3.36, 3.75, 1.1, "cut_vine_c"))):
        jc.vine(m, m.detail, "lierre_av_%d" % k, (x, ztop, PZ1 + 0.06 + 1.5 * P), L, "+z", 0.34, mat)
    for k, (x, L) in enumerate(((-3.2, 1.2), (3.25, 0.9))):
        jc.vine(m, m.detail, "lierre_ar_%d" % k, (x, 3.75 if x < 0 else 2.6, -PZ1 - 0.06 - 1.5 * P), L, "+z", 0.3, "cut_vine_b")
    for sx in (-1, 1):
        jc.vine(m, m.detail, "lierre_int_%d" % (sx > 0), (sx * (PX0 - 1.5 * P), 3.6, PZ0 + 0.35), 1.6, "+x", 0.3,
                "cut_vine_a")
        jc.vine(m, m.detail, "lierre_ext_%d" % (sx > 0), (sx * (PX1 + 1.5 * P), 3.6, PZ0 + 0.4), 1.9, "+x", 0.32,
                "cut_vine_b")
    jc.fern(m, r, "fougere_g", (-3.2, 0.0, 1.6), 0.75, 8, rng, 15)
    jc.fern(m, r, "fougere_g2", (-2.05, 0.0, 1.3), 0.7, 7, rng, 40)
    jc.fern(m, r, "fougere_g3", (-3.25, 0.0, -1.5), 0.8, 7, rng, 0)
    jc.fern(m, r, "fougere_d", (3.2, 0.0, -1.55), 0.75, 7, rng, 5)
    jc.fern(m, r, "fougere_d2", (2.05, 0.0, 1.25), 0.8, 7, rng, 25)
    jc.fern(m, r, "fougere_d3", (3.3, 0.0, 1.65), 0.6, 6, rng, 50)
    jc.fern(m, r, "fougere_m", (0.5, 0.0, 0.45), 0.55, 6, rng, 60, tilt=(40, 70))
    jc.fern(m, r, "fougere_m2", (-1.3, 0.0, -0.4), 0.55, 6, rng, 10, tilt=(40, 70))
    jc.fern(m, r, "fougere_m3", (-0.6, 0.0, 1.15), 0.75, 7, rng, 33)
    jc.fern(m, r, "fougere_m4", (1.4, 0.0, -1.1), 0.6, 6, rng, 70)
    jc.fern(m, r, "fougere_m5", (1.1, 0.0, 1.25), 0.7, 7, rng, 12)
    jc.fern(m, r, "fougere_m6", (-1.7, 0.0, 0.9), 0.6, 6, rng, 48)
    for k, (x, z, wd, hg) in enumerate(((-0.2, 0.9, 0.7, 0.42), (0.9, -0.6, 0.65, 0.4), (-1.0, -0.9, 0.6, 0.36),
                                        (1.7, 0.95, 0.55, 0.34), (-2.3, 0.2, 0.55, 0.38), (2.3, -0.25, 0.55, 0.36))):
        jc.bush(m, m.detail, "touffe_%d" % k, (x, 0.0, z), wd, hg, rng)
    for k, (x, z) in enumerate(((-1.8, 1.1), (-0.6, 1.3), (1.0, 1.25), (1.9, 0.9), (-2.4, -1.5), (2.5, -1.55),
                                (-0.2, -1.1), (0.9, -1.2))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.2, 0.32), 0.4, rng)
    jc.rubble(m, r, "eboulis_g", (-2.75, None, 1.78), (0.72, 0.5, 0.56), "block_moss_j")
    jc.rubble(m, r, "eboulis_g2", (-2.1, None, 1.9), (0.34, 0.24, 0.3), "block_dark_moss")
    jc.rubble(m, r, "eboulis_d", (2.85, None, 1.75), (0.62, 0.42, 0.5), "block_moss")
    jc.rubble(m, r, "eboulis_d2", (3.3, None, -1.68), (0.48, 0.3, 0.4), "block_dark_moss")
    m.fx("fx_leaf_0", (-3.05, 3.6, 1.0))
    m.fx("fx_leaf_1", (3.05, 3.6, 1.0))
    # ---- colliders
    for (sx, sz), top in tops.items():
        x0, x1 = sorted((sx * PX0, sx * PX1))
        z0, z1 = sorted((sz * PZ0, sz * PZ1))
        m.collide((x0, 0.0, z0, x1, top, z1))
    for sx in (-1, 1):
        s0_, s1_ = sorted((sx * PX1, sx * 4.0))
        m.collide((s0_, 0.0, -0.52, s1_, 0.5, 0.52))
    # planches : regroupees quand leurs dessus sont a moins de 1/32 l'un de l'autre et qu'aucune ne manque entre elles
    groups = []
    for i, x, w, y, z0, z1 in planks:
        top = y + 0.02
        full = (i not in half_front and i not in half_back)
        g = groups[-1] if groups else None
        if g and full and g["full"] and g["last"] == i - 1 and abs(top - g["top"]) < 1.0 / 32:
            g["x1"] = x + w / 2
            g["top"] = max(g["top"], top)
            g["last"] = i
        else:
            groups.append(dict(x0=x - w / 2, x1=x + w / 2, top=top, z0=-DZ if full else z0, z1=DZ if full else z1,
                               full=full, first=i, last=i))
    for k, g in enumerate(groups):
        x0, x1 = g["x0"], g["x1"]
        if k + 1 < len(groups) and groups[k + 1]["first"] == g["last"] + 1:
            x1 = groups[k + 1]["x0"]          # pas de fente entre deux groupes voisins
        m.collide((x0, g["top"] - 0.125, g["z0"], x1, g["top"], g["z1"]))
    # rampes de corde : boites fines (1/8) qui suivent la corde par troncons
    for sz in (1, -1):
        z = sz * RZ
        pts = rails[sz]
        seg = [p for p in pts if -XA <= p[0] <= (XA if sz > 0 else 1.25)]
        for k in range(0, len(seg) - 3, 3):
            xa, xb = seg[k][0], seg[k + 3][0]
            ys = [p[1] for p in seg[k:k + 4]]
            m.collide((xa, min(ys) - 0.0625, z - 0.0625, xb, max(ys) + 0.0625, z + 0.0625))
    return m


VARIANTS = [dict()] + [dict(seed=sd, jit=jt, hoff=ho) for jt in (P / 4, P / 2) for ho in (0.0, -0.05, 0.05)
            for sd in (5, 6, 7, 8, 9)]


def main():
    m, _v = jc.search(build, VARIANTS)
    return jc.finish(m, light=0, required=REQUIRED, yaw=-16, pitch=17)


if __name__ == "__main__":
    main()
