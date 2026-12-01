"""jungle_plateforme_observation (1.37.0, groupe C) : petite tour de guet de bois (case 16 de jungle.png).
ON MONTE A L'ECHELLE et ON MARCHE SUR LE PLANCHER.

Quatre gros poteaux sur des pieds de pierre, jambes de force, plancher de planches a 1.85 bloc sur une ceinture de
poutres (ferrures moussues), garde-corps (lisses et balustres) ouvert au-dessus de l'echelle, echelle de bois un peu
penchee a l'avant, toile a deux pans tendue sur un faitage porte par deux grands poteaux (croisillons de perches au
sommet) et sur des poteaux en retrait a gauche ; bord avant et cote gauche de la toile qui pendent et ondulent, lianes
du cote droit, bougie allumee sur le poteau d'angle avant gauche, crane sur le plancher, fougeres.
~3.9 x 4.7 x 3.0 blocs + echelle (fougeres comprises : 6 x 4.7 x 4.8). Colliders : poteaux, plancher (dessus 1.85), garde-corps (1.5 de haut, sauf l'ouverture de
l'echelle), poteaux du toit, dos de l'echelle ; ladders : l'echelle (du sol au plancher + 0.2). Os : flicker_0
(bougie), wave_0 (toile avant), wavez_1 (toile gauche), wave_2 / wave_3 / wavez_4 / wavez_5 (lianes), fx_flame_0,
fx_leaf_0. Lumiere cuite : la bougie eclaire le poteau et le garde-corps proches.
    python3 tools/jungle/generate_jungle_plateforme_observation.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_plateforme_observation"
FY = 1.85                      # dessus du plancher
CX, CZ = 1.75, 1.32            # centres des poteaux d'angle
HP = 0.19                      # demi-section des poteaux d'angle
EX, EZ = CX + HP, CZ + HP      # bords exterieurs du plancher / de la ceinture (affleurent les poteaux)
RAIL_Y = FY + 0.95             # dessus de la lisse
OPEN = (-0.05, 0.85)           # ouverture du garde-corps (x) au-dessus de l'echelle
LAD_X = (0.12, 0.68)           # montants de l'echelle (centres)
XR, YR = OPEN[1], 4.3         # faitage de la toile (porte par le grand poteau a droite de l'ouverture)
XL, YL = -1.31, 3.68          # poteaux du toit a gauche (en retrait des angles) et bord bas de la toile
YD = 3.88                      # bord droit de la toile (poteaux d'angle droits)
LEFT = math.degrees(math.atan((YR - YL) / (XR - XL)))
RIGHT = math.degrees(math.atan((YR - YD) / (CX - XR)))
CANDLE_Y = RAIL_Y + 0.08       # dessus du poteau d'angle avant gauche (la bougie)
REQUIRED = ("flicker_0", "fx_flame_0", "wave_0", "wavez_1")


def build(brace_y=0.86, lad_dz=0.06, brace_dx=0.75, brace_top=0.2):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(16)
    tops = {}
    # ---- pieds de pierre et poteaux d'angle (gauches : hauteur du garde-corps ; droits : bord droit de la toile)
    for sx, nx in ((-1, "g"), (1, "d")):
        for sz, nz in ((1, "av"), (-1, "ar")):
            x, z = sx * CX, sz * CZ
            m.box(r, "pied_%s%s" % (nx, nz), x - 0.3, 0.0, z - 0.3, x + 0.3, 0.4, z + 0.3,
                  {"all": "block_dark_moss", "+y": "block_top"})
            top = CANDLE_Y if sx < 0 else (YD - 0.12)
            tops[(sx, sz)] = top
            jc.beam(m, r, "poteau_%s%s" % (nx, nz), x - HP, 0.4, z - HP, x + HP, top, z + HP)
    # ---- ceinture de poutres sous le plancher, ferrures, solives
    ys0, ys1 = FY - 0.36, FY - 0.1
    jc.beam(m, r, "ceinture_av", -EX, ys0, EZ - 0.2, EX, ys1, EZ)
    jc.beam(m, r, "ceinture_ar", -EX, ys0, -EZ, EX, ys1, -EZ + 0.2)
    jc.beam(m, r, "ceinture_g", -EX, ys0 + P / 2, -EZ + 0.05, -EX + 0.2, ys1 - P / 2, EZ - 0.05)
    jc.beam(m, r, "ceinture_d", EX - 0.2, ys0 + P / 2, -EZ + 0.05, EX, ys1 - P / 2, EZ - 0.05)
    for k, x in enumerate((-1.15, -0.45, 1.3)):
        m.box(r, "ferrure_%d" % k, x - 0.08, ys0 + 0.04, EZ - P / 2, x + 0.08, ys1 - 0.04, EZ + P,
              {"all": "iron", "+z": "block_dark_moss"})
    for k, z in enumerate((-0.6, 0.0, 0.6)):
        jc.beam(m, r, "solive_%d" % k, -EX + 0.2, ys1 - 0.2, z - 0.09, EX - 0.2, ys1, z + 0.09)
    # ---- plancher : larges planches (en x), dessus a FY
    nz_ = 6
    w = 2 * EZ / nz_
    for k in range(nz_):
        z0 = -EZ + k * w
        m.box(r, "plancher_%d" % k, -EX, ys1, z0, EX, FY, z0 + w,
              {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- jambes de force sous le plancher
    by, bd, bt = brace_y, brace_dx, ys0 + brace_top
    for k, (a, b) in enumerate((((-CX, by, CZ), (-CX + bd, bt, CZ)), ((-CX, by, -CZ), (-CX, bt, -CZ + bd)),
                                ((CX, by, -CZ), (CX, bt, -CZ + bd)))):
        jc.rbeam(m, r, "jambe_%d" % k, a, b, 0.15, mat="wood_v")
    # ---- garde-corps (pieces fines : os detail, masquees au loin ; leurs colliders restent)
    gc = m.detail

    def rail_x(name, x0, x1, z):
        jc.beam(m, gc, name, x0, RAIL_Y - 0.16, z - 0.09, x1, RAIL_Y, z + 0.09)

    def rail_z(name, z0, z1, x):
        jc.beam(m, gc, name, x - 0.09, RAIL_Y - 0.16 + P / 2, z0, x + 0.09, RAIL_Y - P / 2, z1)
    rail_x("lisse_av_g", -CX, OPEN[0], CZ)
    rail_x("lisse_av_d", OPEN[1], CX, CZ)
    rail_x("lisse_ar", -CX, CX, -CZ)
    rail_z("lisse_g", -CZ, CZ, -CX)
    rail_z("lisse_d", -CZ, CZ, CX)
    jc.beam(m, gc, "montant_ouverture", OPEN[0] - 0.1, FY - P, CZ - 0.1, OPEN[0] + 0.1, RAIL_Y + 0.06, CZ + 0.1)
    bal = [(-0.5, CZ), (1.3, CZ), (-0.5, -CZ), (0.4, -CZ), (1.3, -CZ)]          # alignes avant / arriere
    bal += [(-CX, z) for z in (-0.62, 0.0, 0.62)] + [(CX, z) for z in (-0.62, 0.0, 0.62)]
    for k, (x, z) in enumerate(bal):
        m.box(gc, "balustre_%d" % k, x - 1.5 * P, FY - P, z - 1.5 * P, x + 1.5 * P, RAIL_Y - 0.16 + P / 4, z + 1.5 * P,
              "wood_v")
    # ---- echelle (montants tournes, barreaux alignes), un peu penchee
    zt, zb = EZ + 0.07 + lad_dz, EZ + 0.72 + lad_dz
    yt = FY + 0.45
    for k, x in enumerate(LAD_X):
        jc.rbeam(m, r, "montant_echelle_%d" % k, (x, 0.07, zb - 0.012), (x, yt, zt), 0.11, mat="wood_v")
    for k in range(6):
        y = 0.3 + k * 0.3
        z = zb + (zt - zb) * (y / yt)
        m.box(m.detail, "barreau_%d" % k, LAD_X[0] - 0.02, y - 0.045, z - 0.045, LAD_X[1] + 0.02, y + 0.045, z + 0.045,
              {"all": "wood_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- toit : grands poteaux du faitage, poteaux gauches en retrait, pannes, toile a deux pans
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * CZ
        jc.beam(m, r, "grand_poteau_" + nz, XR - 0.12, FY - 0.1, z - 0.12, XR + 0.12, YR + 0.1, z + 0.12)
        jc.beam(m, r, "poteau_toit_" + nz, XL - 0.1, FY - 0.05, z - 0.1, XL + 0.1, YL - 0.1, z + 0.1)
        for k, ang in enumerate((32.0, -32.0)):        # croisillon de perches au sommet
            m.rbox(m.detail, "perche_%s_%d" % (nz, k), (XR, YR + 0.1, z + 0.02 * (2 * k - 1)), (0.08, 0.6, 0.08), "wood_v",
                   jc._rz(ang))
        m.box(r, "ligature_" + nz, XR - 0.14, YR - 0.04, z - 0.14, XR + 0.14, YR + 0.05, z + 0.14, "rope")
    jc.beam(m, r, "faitage", XR - 0.07, YR - 0.12, -CZ - 0.28, XR + 0.07, YR, CZ + 0.28)
    jc.beam(m, r, "panne_g", XL - 0.07, YL - 0.12, -CZ - 0.28, XL + 0.07, YL, CZ + 0.28)
    jc.beam(m, r, "panne_d", CX - 0.07, YD - 0.12, -CZ - 0.28, CX + 0.07, YD, CZ + 0.28)
    gap = 0.035
    ov = 0.42
    xl0 = XL - ov
    yl0 = YL - ov * math.tan(math.radians(LEFT))
    wl = (XR - xl0) / math.cos(math.radians(LEFT))
    cl = ((XR + xl0) / 2, (YR + yl0) / 2 + gap / math.cos(math.radians(LEFT)), 0.0)
    depth = 2 * CZ + 0.62
    m.plane(r, "toile_g", cl, (wl, depth), "cut_tarp", jc._rz(LEFT), key="+y")
    xr1 = CX + 0.2
    wr = (xr1 - XR) / math.cos(math.radians(RIGHT))
    yd0 = YR - (xr1 - XR) * math.tan(math.radians(RIGHT))
    cr = ((XR + xr1) / 2, (YR + yd0) / 2 + gap / math.cos(math.radians(RIGHT)), 0.0)
    m.plane(r, "toile_d", cr, (wr, depth), "cut_tarp", jc._rz(-RIGHT), key="+y")
    zf = depth / 2 + 0.02
    w0 = m.bone("wave_0", pivot=(cl[0], cl[1], zf))
    m.plane(w0, "toile_avant", (cl[0], cl[1] - 0.16, zf), (wl, 0.32), "cut_valance", jc._rz(LEFT))
    w1 = m.bone("wavez_1", pivot=(xl0 - 0.02, yl0, 0.0))
    m.plane(w1, "toile_gauche", (xl0 - 0.02, yl0 - 0.14, 0.0), (depth, 0.28), "cut_valance", key="+x")
    # ---- bougie sur le poteau d'angle avant gauche (bougeoir, cire, flamme : flicker_0)
    bx, bz = -CX, CZ
    yb0 = CANDLE_Y
    m.box(r, "bougeoir", bx - 0.14, yb0, bz - 0.14, bx + 0.14, yb0 + 0.05, bz + 0.14, "iron")
    m.box(r, "bougie", bx - 0.1, yb0 + 0.05, bz - 0.1, bx + 0.1, yb0 + 0.38, bz + 0.1, "wax")
    m.box(r, "meche", bx - P / 4, yb0 + 0.38, bz - P / 4, bx + P / 4, yb0 + 0.42, bz + P / 4, "iron")
    fl = m.bone("flicker_0", pivot=(bx, yb0 + 0.4, bz))
    m.box(fl, "glow_flamme", bx - 0.06, yb0 + 0.4, bz - 0.06, bx + 0.06, yb0 + 0.6, bz + 0.06, "glow_flame")
    m.box(fl, "glow_flamme_pointe", bx - 0.025, yb0 + 0.6, bz - 0.025, bx + 0.025, yb0 + 0.68, bz + 0.025, "glow_flame")
    m.fx("fx_flame_0", (bx, yb0 + 0.74, bz))
    # ---- crane sur le plancher, pres du haut de l'echelle
    sk = (1.22, FY, 0.95)
    m.box(r, "crane", sk[0] - 0.14, sk[1], sk[2] - 0.14, sk[0] + 0.14, sk[1] + 0.24, sk[2] + 0.14,
          {"all": "bone", "+z": "skull"})
    m.box(r, "machoire", sk[0] - 0.1, sk[1], sk[2] + 0.06, sk[0] + 0.1, sk[1] + 0.07, sk[2] + 0.17, "bone")
    # ---- lianes du cote droit (pendent du pan droit) et sur les poteaux
    for k, (x, L_, mat) in enumerate(((1.12, 1.8, "cut_vine_a"), (1.5, 2.3, "cut_vine_b"))):
        ytop = YR - (x - XR) * math.tan(math.radians(RIGHT))
        top = (x, ytop, depth / 2 + 0.05)
        wv = m.bone("wave_%d" % (k + 2), pivot=top)
        jc.vine(m, wv, "liane_%d" % k, top, L_, "+z", 0.42, mat)
    for k, (z, L_, mat) in enumerate(((0.55, 1.9, "cut_vine_a"), (-0.45, 1.3, "cut_vine_c"))):
        top = (xr1 + 0.03, yd0 - 0.02, z)
        wv = m.bone("wavez_%d" % (k + 4), pivot=top)
        jc.vine(m, wv, "liane_%d" % (k + 2), top, L_, "+x", 0.42, mat)
    jc.vine(m, m.detail, "lierre_poteau_d", (CX, YD - 0.25, CZ + HP + 2 * P), 2.5, "+z", 0.34, "cut_vine_b")
    jc.vine(m, m.detail, "lierre_poteau_d2", (CX + HP + 2 * P, 1.5, CZ), 1.3, "+x", 0.3, "cut_vine_c")
    jc.vine(m, m.detail, "lierre_poteau_g", (-CX, 1.4, -CZ - HP - 2 * P), 1.1, "+z", 0.3, "cut_vine_a")
    jc.vine(m, m.detail, "lierre_ceinture", (-1.4, ys0 + 0.08, EZ + 2 * P), 0.7, "+z", 0.34, "cut_vine_c")
    m.plane(m.detail, "drape_ceinture", (0.3, ys1 - 0.1, EZ + 2 * P), (0.5, 0.26), "cut_drape")
    m.plane(m.detail, "drape_ceinture2", (1.45, ys1 - 0.1, EZ + 2 * P), (0.42, 0.26), "cut_drape")
    # ---- vegetation au sol
    jc.fern(m, r, "fougere_g", (-2.15, 0.0, 0.9), 0.95, 8, rng, 10)
    jc.fern(m, r, "fougere_d", (2.15, 0.0, 0.55), 1.05, 8, rng, 35)
    jc.fern(m, r, "fougere_ar", (0.3, 0.0, -1.75), 0.8, 6, rng, 0)
    jc.fern(m, r, "fougere_m", (-0.7, 0.0, 0.2), 0.62, 6, rng, 20)
    for k, (x, z) in enumerate(((-1.1, 1.7), (1.2, 1.8), (-1.75, -0.6), (1.8, -0.9), (0.9, 0.3), (-0.3, -0.7))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.2, 0.32), 0.4, rng)
    m.fx("fx_leaf_0", (1.4, YD + 0.25, 1.2))
    # ---- colliders et echelle
    for (sx, sz), top in tops.items():
        m.collide((sx * CX - 0.3, 0.0, sz * CZ - 0.3, sx * CX + 0.3, 0.4, sz * CZ + 0.3))
        m.collide((sx * CX - HP, 0.4, sz * CZ - HP, sx * CX + HP, top, sz * CZ + HP))
    m.collide((-EX, FY - 0.2, -EZ, EX, FY, EZ))                      # plancher
    for sz in (-1, 1):                                               # poteaux du toit (sur le plancher)
        m.collide((XR - 0.12, FY, sz * CZ - 0.12, XR + 0.12, YR, sz * CZ + 0.12))
        m.collide((XL - 0.1, FY, sz * CZ - 0.1, XL + 0.1, YL - 0.1, sz * CZ + 0.1))
    H = FY + 1.5
    m.collide((-EX, FY, -EZ, EX, H, -EZ + 0.28))                     # garde-corps arriere
    m.collide((-EX, FY, -EZ + 0.28, -EX + 0.28, H, EZ))              # gauche
    m.collide((EX - 0.28, FY, -EZ + 0.28, EX, H, EZ))                # droit
    m.collide((-EX + 0.28, FY, EZ - 0.28, OPEN[0] + 0.1, H, EZ))     # avant gauche (montant compris)
    m.collide((OPEN[1] - 0.12, FY, EZ - 0.28, EX - 0.28, H, EZ))     # avant droit (grand poteau compris)
    m.collide((OPEN[0] + 0.1, 0.0, EZ - 0.12, OPEN[1] - 0.12, FY - 0.2, EZ))   # dos de l'echelle (on s'y appuie)
    m.ladder((OPEN[0] + 0.1, 0.0, EZ - 0.12, OPEN[1] - 0.12, FY + 0.2, zb + 0.3))
    return m


VARIANTS = [dict()] + [dict(brace_y=by, lad_dz=dz, brace_dx=bd, brace_top=bt) for bt in (0.14, 0.2, 0.06)
                       for dz in (0.06, 0.09, 0.0) for by in (0.7, 0.78, 0.86) for bd in (0.75, 0.85)]


def main():
    m, _v = jc.search(build, VARIANTS)
    src = [{"p": (-CX, CANDLE_Y + 0.47, CZ), "r": 1.3, "k": 0.9}]
    return jc.finish(m, light=8, required=REQUIRED, sources=src, yaw=-14, pitch=14)


if __name__ == "__main__":
    main()
