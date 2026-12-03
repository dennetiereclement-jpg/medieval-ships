"""bataille_tour_guet (1.39.0, groupe E) : tour de guet effondree (case 7 de bataille.png).

Tour de charpente qui PENCHE (vers la gauche et un peu en arriere) : quatre poteaux d'angle, croix de Saint-Andre sur
les quatre faces du bas, ceinture de poutres et plancher a la mi-hauteur (planches alternees, coin avant droit
effondre : planches cassees au bout eclate, une planche qui pend), garde-corps a lisses et balustres (lisse avant
cassee), ceinture haute aux bouts croises qui depassent, jambes de force, toit plat de planches (bouts arraches, celle du
bord a glisse), ferrures sombres. L'echelle a glisse : elle git en travers, appuyee au bord du plancher, un barreau manque,
un autre est casse. Au pied : rondins casses (bouts eclates), pile de pierres taillees moussues a gauche, cailloux,
fleche plantee a droite, plaques de mousse et de terre, herbes jaune-vert, fleurs blanches.
~6.3 x 5.3 x 5 blocs hors tout (pile de pierres, rondins et echelle compris ; la tour seule ~2.9 x 5.3 x 2.9).
L'echelle est DECORATIVE (tour effondree, echelle tombee vers l'avant droit, plancher casse) : pas de volume ladders.
Pieces fines dans l'os detail (masquees au loin) : croix de Saint-Andre, echelle, jambes de force, balustres,
echardes, planche qui pend. Colliders : poteaux, plancher, pile de pierres. Pas d'os anime.
    python3 tools/bataille/generate_bataille_tour_guet.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_e as be  # noqa: E402

NAME = "bataille_tour_guet"
ORIG = (-0.3, 0.0, -0.15)
LEAN = be.rot(x=-1.5, z=3.5)          # la tour penche vers -x (gauche) et un peu vers l'arriere
LX = LZ = 1.0                          # centres des poteaux d'angle (local)
HP = 0.13                              # demi-section des poteaux
TOP = 4.95                             # haut des poteaux
TW = "twood"


def ground_y0(f, lo, hi):
    """y0 local d'une piece verticale pour que son coin le plus bas touche juste le sol."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    lo[1] = 0.0
    for _ in range(3):
        c, s = (lo + hi) / 2, hi - lo
        my = f.min_y(c, s)
        lo[1] -= (my - 0.004) / f.R[1, 1]
    return lo[1]


def build(lad=0.0, seed=0):
    m = be.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(7)
    jit = random.Random(seed)
    f = be.Frame(m, ORIG, LEAN)
    wv = {"all": TW + "_v", "+y": "wood_end", "-y": "wood_end"}
    wx = be.wood_mat(TW, "x")
    wz = be.wood_mat(TW, "z")
    # ---- poteaux d'angle
    for sx in (-1, 1):
        for sz in (-1, 1):
            lo = (sx * LX - HP, 0.0, sz * LZ - HP)
            hi = (sx * LX + HP, TOP, sz * LZ + HP)
            y0 = ground_y0(f, lo, hi)
            b = f.box(r, "poteau_%d%d" % (sx + 1, sz + 1), (lo[0], y0, lo[2]), hi, dict(wv, **{"-y": None}))
            cs = be._corners(f.pt(((lo[0] + hi[0]) / 2, (y0 + TOP) / 2, (lo[2] + hi[2]) / 2)), (2 * HP, TOP - y0, 2 * HP), f.R)
            m.collide((cs[:, 0].min(), 0.0, cs[:, 2].min(), cs[:, 0].max(), cs[:, 1].max(), cs[:, 2].max()))
    # ---- croix de Saint-Andre du bas (deux diagonales decalees en profondeur, posees a l'exterieur des poteaux)
    yb0, yb1 = 0.3, 2.48
    o = LZ + HP + 0.035                # premiere diagonale dans l'epaisseur de la ceinture, seconde 0.075 devant
    for k, (a, b, off) in enumerate((((-LX, yb0, o), (LX, yb1, o), 0.0), ((LX, yb0, o), (-LX, yb1, o), 0.075),
                                     ((-LX, yb0, -o), (LX, yb1, -o), 0.0), ((LX, yb0, -o), (-LX, yb1, -o), -0.075))):
        a, b = np.array(a), np.array(b)
        a[2] += off
        b[2] += off
        f.beam(dt, "croix_fz_%d" % k, a, b, 0.13, TW + "_v", ext=0.06)
    for k, (a, b, off) in enumerate((((-o, yb0, -LZ), (-o, yb1, LZ), 0.0), ((-o, yb0, LZ), (-o, yb1, -LZ), -0.075),
                                     ((o, yb0, -LZ), (o, yb1, LZ), 0.0), ((o, yb0, LZ), (o, yb1, -LZ), 0.075))):
        a, b = np.array(a), np.array(b)
        a[0] += off
        b[0] += off
        f.beam(dt, "croix_fx_%d" % k, a, b, 0.13, TW + "_v", ext=0.06)
    # ---- ceinture du plancher (devant / derriere : y 2.36-2.60 ; cotes : 2.40-2.62), ferrures
    E = LX + HP + 0.17
    f.box(r, "ceinture_av", (-E, 2.36, LZ + 0.08), (E, 2.60, LZ + 0.28), wx)
    f.box(r, "ceinture_ar", (-E, 2.36, -LZ - 0.28), (E, 2.60, -LZ - 0.08), wx)
    f.box(r, "ceinture_g", (-LX - 0.28, 2.40, -E), (-LX - 0.08, 2.62, E), wz)
    f.box(r, "ceinture_d", (LX + 0.08, 2.40, -E), (LX + 0.28, 2.62, E), wz)
    for k, sx in enumerate((-1, 1)):
        f.box(r, "ferrure_%d" % k, (sx * LX - 0.12, 2.40, LZ + 0.26), (sx * LX + 0.12, 2.56, LZ + 0.31), "iron")
    # ---- plancher : planches en x alternees en hauteur ; coin avant droit effondre
    n = 9
    for k in range(n):
        zc = -1.1 + 0.1225 + k * 0.245
        y0, y1 = (2.54, 2.64) if k % 2 == 0 else (2.565, 2.665)
        x1 = {6: 0.72, 7: 0.2, 8: -0.18}.get(k, 1.25)
        f.box(r, "plancher_%d" % k, (-1.25, y0, zc - 0.135), (x1, y1, zc + 0.135),
                   {"all": "plank_h", "+x": "split_top" if x1 < 1.0 else "wood_end", "-x": "wood_end"})
        if x1 < 1.0:
            g = be.Frame(m, f.pt((x1, (y0 + y1) / 2, zc)), LEAN @ be._rz(-90))
            be.splinters(g, dt, "plancher_%d_eclat" % k, -0.02, y1 - y0, 0.27, rng, n=3, hmax=0.14, wood="plank")
    # planche qui pend du bord casse
    pc = f.pt((0.55, 2.5, 0.98))
    m.rbox(dt, "planche_pendante", (pc[0] + 0.12, pc[1] - 0.42, pc[2] + 0.12), (0.1, 0.95, 0.26),
           {"all": "plank_v", "+y": "split_top", "-y": "split_top"}, LEAN @ be._rz(-14) @ be._rx(22))
    # ---- garde-corps : lisses (arriere, cotes, avant gauche cassee) et balustres (os detail)
    yr0, yr1 = 3.42, 3.58
    f.box(r, "lisse_ar", (-E, yr0, -LZ - 0.25), (E, yr1, -LZ - 0.1), wx)
    f.box(r, "lisse_g", (-LX - 0.25, yr0 + 0.03, -E), (-LX - 0.1, yr1 + 0.03, E), wz)
    f.box(r, "lisse_d", (LX + 0.1, yr0 + 0.03, -E), (LX + 0.25, yr1 + 0.03, 0.35), dict(wz, **{"+z": "split_top"}))
    f.box(r, "lisse_av", (-E, yr0, LZ + 0.1), (-0.12, yr1, LZ + 0.25), dict(wx, **{"+x": "split_top"}))
    gl = be.Frame(m, f.pt((-0.12, (yr0 + yr1) / 2, LZ + 0.175)), LEAN @ be._rz(-90))
    be.splinters(gl, dt, "lisse_av_eclat", -0.02, 0.16, 0.15, rng, n=3, hmax=0.12, wood=TW)
    for k, (x, z) in enumerate(((-0.62, LZ + 0.175), (-0.5, -LZ - 0.175), (0.0, -LZ - 0.175), (0.5, -LZ - 0.175),
                                (-LX - 0.175, -0.4), (-LX - 0.175, 0.4), (LX + 0.175, -0.45))):
        f.box(dt, "balustre_%d" % k, (x - 0.05, 2.6, z - 0.05), (x + 0.05, yr0 + 0.04, z + 0.05), wv)
    # ---- ceinture haute aux bouts croises, jambes de force, toit plat de planches
    F = LX + HP + 0.32
    f.box(r, "haut_av", (-F, 4.70, LZ + 0.1), (F, 4.95, LZ + 0.32), wx)
    f.box(r, "haut_ar", (-F, 4.70, -LZ - 0.32), (F, 4.95, -LZ - 0.1), wx)
    f.box(r, "haut_g", (-LX - 0.32, 4.74, -F), (-LX - 0.1, 4.97, F), wz)
    f.box(r, "haut_d", (LX + 0.1, 4.74, -F), (LX + 0.32, 4.97, F), wz)
    for k, sx in enumerate((-1, 1)):
        f.box(r, "ferrure_h_%d" % k, (sx * LX - 0.11, 4.74, LZ + 0.3), (sx * LX + 0.11, 4.9, LZ + 0.35), "iron")
        f.beam(dt, "jambe_av_%d" % k, (sx * LX, 4.1, LZ + 0.2), (sx * 0.45, 4.72, LZ + 0.2), 0.11, TW + "_v", ext=0.05)
        f.beam(dt, "jambe_g_%d" % k, (-LX - 0.2, 4.1, sx * LZ), (-LX - 0.2, 4.74, sx * 0.45), 0.11, TW + "_v", ext=0.05)
    for k in range(10):
        xc = -1.35 + 0.135 + k * 0.27
        y0, y1 = (4.89, 4.99) if k % 2 == 0 else (4.91, 5.01)
        if k == 9:                         # planche du bord qui a glisse vers l'arriere
            c = f.pt((xc - 0.02, 4.84, -1.0))
            m.rbox(r, "toit_%d" % k, c, (0.28, 0.1, 1.9), {"all": "plank_v", "+z": "split_top", "-z": "wood_end"},
                   LEAN @ be._rx(-16) @ be._ry(6))
            continue
        z0, z1 = (-1.42 if k != 6 else -0.95), (1.42 if k not in (1, 5) else 0.98)
        f.box(r, "toit_%d" % k, (xc - 0.15, y0, z0), (xc + 0.15, y1, z1),
              {"all": "plank_v", "+z": "split_top" if z1 < 1.0 else "wood_end", "-z": "split_top" if z0 > -1.0 else "wood_end"})
    # ---- echelle tombee en travers, appuyee au bord du plancher (decorative)
    Tp = f.pt((0.78, 2.72, LZ + 0.36))
    B = Tp + (1.5 + lad + (jit.uniform(-0.05, 0.05) if seed else 0.0)) * np.array([0.35, 0.0, 0.94])
    B[1] = 0.0                         # tombee vers l'avant, barreaux vus de face
    d = Tp - B
    L = float(np.linalg.norm(d))
    u = d / L
    rr = np.cross(u, [0, 1.0, 0])
    rr /= np.linalg.norm(rr)
    nn = np.cross(rr, u)
    Rl = np.column_stack([rr, u, nn])
    fl = be.Frame(m, B, Rl)
    lift = -fl.min_y((0, L / 2, 0), (0.62, L, 0.1)) + 0.004
    fl.o = B + np.array([0, lift, 0])
    for k, sx in enumerate((-1, 1)):
        fl.box(dt, "montant_echelle_%d" % k, (sx * 0.26 - 0.055, 0.0, -0.045), (sx * 0.26 + 0.055, L, 0.045),
               {"all": TW + "_v", "+y": "wood_end", "-y": "wood_end"})
    for k in range(7):
        y = 0.32 + k * 0.42
        if k == 4 or y > L - 0.2:
            continue
        if k == 2:                         # barreau casse : un bout pend
            fl.cbox(dt, "barreau_casse", (-0.12, y - 0.05, 0.0), (0.06, 0.3, 0.06), {"all": TW + "_h", "-y": "split_top"},
                    be._rz(70))
            continue
        fl.box(dt, "barreau_%d" % k, (-0.3, y - 0.035, -0.035), (0.3, y + 0.035, 0.035), be.wood_mat(TW, "x"))
    # ---- rondins casses au pied
    for k, (x, z, yaw, Lg, w) in enumerate(((-1.75, 1.45, 18, 1.15, 0.22), (0.35, 1.75, -72, 0.95, 0.2),
                                            (1.55, 1.15, 35, 1.05, 0.22), (2.2, -0.75, 82, 0.9, 0.18),
                                            (-0.75, -1.75, 8, 1.3, 0.2), (-1.85, -0.95, 60, 0.7, 0.18))):
        if seed:
            x, z, yaw = x + jit.uniform(-0.06, 0.06), z + jit.uniform(-0.06, 0.06), yaw + jit.uniform(-6, 6)
        Rg = be.rot(y=yaw) @ be._rz(-90)
        be.stake(m, r, "rondin_%d" % k, (x, z), Lg, w, top="broken", R=Rg, wood=TW, rng=rng, shards=3, shard_h=0.16,
                 bottom="wood_end", shard_bone=dt)
    # ---- pile de pierres taillees a gauche (pilier ruine) et pierres tombees
    S = 0.44
    blocks = ((-2.45, 0.0, 0.2, "block_moss"), (-2.04, 0.0, 0.27, "block"), (-2.43, S, 0.22, "block_moss"),
              (-2.05, S - 0.02, 0.24, "block_moss"), (-2.45, 2 * S, 0.2, "block_moss"))
    for k, (x, y, z, mat) in enumerate(blocks):
        m.box(r, "pierre_%d" % k, x - S / 2, y, z - S / 2, x + S / 2, y + S, z + S / 2, {"all": mat, "+y": "block_moss"})
    m.collide((-2.68, 0.0, -0.03, -1.77, 3 * S, 0.5))
    for k, (x, z, yaw, s) in enumerate(((-2.15, 0.85, 22, 0.36), (-1.55, 0.7, -15, 0.26), (-2.75, 0.75, 40, 0.24))):
        m.rbox(r, "pierre_tombee_%d" % k, (x, s * 0.42, z), (s, s * 0.84, s * 0.9), {"all": "block_moss", "-y": None}, be._ry(yaw))
    for k, (x, z, s, yaw) in enumerate(((-1.2, 1.6, 0.16, 20), (-0.3, 1.45, 0.12, -15), (0.85, 1.8, 0.14, 35),
                                        (1.9, 1.7, 0.13, 0), (2.7, 1.1, 0.16, -25), (2.6, 0.2, 0.12, 10),
                                        (-1.5, -1.5, 0.15, 15), (0.6, -1.7, 0.13, -30), (1.9, -1.4, 0.14, 40),
                                        (-2.6, -0.4, 0.13, 5), (0.0, 0.55, 0.12, 25), (-0.9, -0.3, 0.1, -10))):
        be.rock(m, r, "caillou_%d" % k, (x + jit.uniform(-0.04, 0.04), z), (s, s * 0.6, s * 0.8), yaw=yaw)
    # ---- fleche plantee a droite
    R_ar = be.rot(y=30, z=-18)
    fa = be.Frame(m, (2.75, 0.0, 0.55), R_ar)
    fa.o[1] = -fa.min_y((0, 0.39, 0), (0.044, 0.78, 0.044)) + 0.004
    fa.box(r, "fleche", (-0.022, 0.0, -0.022), (0.022, 0.78, 0.022), {"all": TW + "_v", "-y": None})
    # empennage (1.40.1) : plumes en plans croises a encoches, encoche (nock) au bout ; le fer est fiche dans le sol
    be.fletching(fa, r, "fleche", 0.76, -0.2, 0.13, roll=0.0, nock=True, th=0.044, tail=0.78, nock_len=0.045)
    # ---- sol : plaques, herbes, fleurs
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-1.8, 0.9, 1.6, 1.2, "cut_patch_moss", 10), (0.3, 1.3, 1.8, 1.1, "cut_patch_dirt", -8),
                                                  (1.9, 0.6, 1.6, 1.2, "cut_patch_moss", 25), (-0.3, -1.4, 1.8, 1.0, "cut_patch_moss", -20),
                                                  (1.6, -1.2, 1.2, 0.9, "cut_patch_dirt", 30), (-2.2, -0.7, 1.0, 0.9, "cut_patch_dirt", 5))):
        be.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034, 0.05)[k % 3], mat=mat, yaw=yaw)
    for k, (x, z, tall) in enumerate(((-2.85, 0.4, True), (-2.6, 1.1, True), (-1.0, 1.75, False), (0.15, 1.95, True),
                                      (1.2, 1.9, True), (2.3, 1.55, True), (2.95, 0.9, True), (2.9, -0.2, False),
                                      (-1.35, 0.4, True), (1.35, -0.2, True), (-0.4, -1.95, True), (1.0, -1.95, False),
                                      (-2.3, -1.4, True), (2.4, -1.6, True))):
        be.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.3, 0.46) if tall else rng.uniform(0.2, 0.28), 0.42, rng,
                tall=tall)
    for k, (x, z, yaw) in enumerate(((-1.4, 1.2, 20), (0.9, 1.45, -10), (2.5, 0.9, 30))):
        m.plane(dt, "fleurs_%d" % k, (x, 0.094, z), (0.24, 0.18), "cut_flowers", be._ry(yaw))
    # ---- colliders : plancher (boite englobante du plancher penche, mince)
    cs = be._corners(f.pt((0, 2.6, 0)), (2 * E, 0.12, 2 * E), f.R)
    m.collide((cs[:, 0].min() + 0.1, cs[:, 1].min(), cs[:, 2].min() + 0.1, cs[:, 0].max() - 0.1, cs[:, 1].max(), cs[:, 2].max() - 0.1))
    return m


VARIANTS = [dict()] + [dict(seed=s) for s in range(1, 30)]


def main():
    m, _v = be.search(build, VARIANTS)
    return be.finish(m, light=0, variant=False, yaw=-32, pitch=14, zoom=1.0)


if __name__ == "__main__":
    main()
