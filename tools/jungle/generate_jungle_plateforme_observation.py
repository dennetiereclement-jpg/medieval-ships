"""jungle_plateforme_observation (1.37.0, groupe C) : plateforme de guet de bois (case 16 de jungle.png).
ON MONTE A L'ECHELLE et ON MARCHE SUR LE PLANCHER.

Plateforme LARGE et basse comme la case : plancher de planches a 1.62 bloc sur une ceinture de poutres (ferrures
moussues), quatre poteaux d'angle et deux grands poteaux centraux sur des pieds de pierre, jambes de force, garde-corps
a croisillons (lisse haute, montants, croix de Saint-Andre) ouvert au-dessus de l'echelle, echelle de bois penchee a
l'avant droit, toile tendue en auvent a deux pans sur le faitage des grands poteaux (croisillons de perches au
sommet), les poteaux du toit a gauche et les poteaux d'angle droits ; bord avant et cote gauche de la toile qui pendent
et ondulent, lianes du cote droit, bougie allumee sur le poteau d'angle avant gauche, crane sur le plancher, fougeres
et touffes de feuillage. ~4.5 x 4.3 x 2.8 blocs + echelle (vegetation comprise : 6.2 x 4.3 x 4.6).
Colliders : pieds et poteaux, plancher (dessus 1.62), garde-corps (1.5 de haut, sauf l'ouverture de l'echelle),
poteaux du toit, dos de l'echelle ; ladders : l'echelle (du sol au plancher + 0.2). Os : flicker_0 (bougie), wave_0
(toile avant), wavez_1 (toile gauche), wave_2 / wave_3 / wavez_4 / wavez_5 (lianes), fx_flame_0, fx_leaf_0.
Lumiere cuite : la bougie eclaire le poteau et le garde-corps proches. Le garde-corps et les barreaux de l'echelle
(pieces fines) sont dans l'os detail (masques au loin), leurs colliders restent.
    python3 tools/jungle/generate_jungle_plateforme_observation.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_plateforme_observation"
FY = 1.62                      # dessus du plancher
CX, CZ = 2.05, 1.2             # centres des poteaux d'angle
HP = 0.2                       # demi-section des poteaux d'angle
EX, EZ = CX + HP, CZ + HP      # bords exterieurs du plancher (affleurent les poteaux) : 4.5 x 2.8
RAIL_Y = FY + 0.92             # dessus de la lisse
XR, YR = 0.71, 4.0             # grands poteaux centraux (faitage de la toile)
OPEN = (-0.24, XR)             # ouverture du garde-corps (x) au-dessus de l'echelle (le cote droit = grand poteau)
LAD_X = (0.04, 0.56)           # montants de l'echelle (centres)
XL, YL = -1.3, 3.36            # poteaux du toit a gauche (sur le plancher) et bord bas de la toile
YD = 3.6                       # bord droit de la toile (poteaux d'angle droits)
LEFT = math.degrees(math.atan((YR - YL) / (XR - XL)))
RIGHT = math.degrees(math.atan((YR - YD) / (CX - XR)))
CANDLE_Y = RAIL_Y + 0.08       # dessus du poteau d'angle avant gauche (la bougie)
REQUIRED = ("flicker_0", "fx_flame_0", "wave_0", "wavez_1")


def xbrace(m, bone, name, a, b, th=0.1):
    """Croix de Saint-Andre dans le rectangle a-b (deux coins opposes, meme plan vertical)."""
    a, b = np.array(a, float), np.array(b, float)
    c1 = np.array([a[0], b[1], a[2]])
    c2 = np.array([b[0], a[1], b[2]])
    jc.rbeam(m, bone, name + "_1", a, b, th, mat="wood_v")
    jc.rbeam(m, bone, name + "_2", c2, c1, th * 0.6, mat="wood_v")


def build(brace_y=0.62, lad_dz=0.0, brace_dx=0.7, xl=XL):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(16)
    tops = {}
    # ---- pieds de pierre et poteaux d'angle (gauches : hauteur du garde-corps ; droits : bord droit de la toile)
    for sx, nx in ((-1, "g"), (1, "d")):
        for sz, nz in ((1, "av"), (-1, "ar")):
            x, z = sx * CX, sz * CZ
            m.box(r, "pied_%s%s" % (nx, nz), x - 0.3, 0.0, z - 0.3, x + 0.3, 0.38, z + 0.3,
                  {"all": "block_dark_moss", "+y": "block_top"})
            top = CANDLE_Y if sx < 0 else (YD - 0.12)
            tops[(sx, sz)] = top
            jc.beam(m, r, "poteau_%s%s" % (nx, nz), x - HP, 0.38, z - HP, x + HP, top, z + HP)
    # grands poteaux centraux (du sol au faitage) sur leurs pieds
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * CZ
        m.box(r, "pied_c" + nz, XR - 0.25, 0.0, z - 0.25, XR + 0.25, 0.32, z + 0.25, {"all": "block_moss_j", "+y": "block_top"})
        jc.beam(m, r, "grand_poteau_" + nz, XR - 0.14, 0.32, z - 0.14, XR + 0.14, YR + 0.1, z + 0.14)
    # ---- ceinture de poutres sous le plancher, ferrures, solives
    ys0, ys1 = FY - 0.34, FY - 0.1
    jc.beam(m, r, "ceinture_av", -EX, ys0, EZ - 0.2, EX, ys1, EZ)
    jc.beam(m, r, "ceinture_ar", -EX, ys0, -EZ, EX, ys1, -EZ + 0.2)
    jc.beam(m, r, "ceinture_g", -EX, ys0 + P / 2, -EZ + 0.05, -EX + 0.2, ys1 - P / 2, EZ - 0.05)
    jc.beam(m, r, "ceinture_d", EX - 0.2, ys0 + P / 2, -EZ + 0.05, EX, ys1 - P / 2, EZ - 0.05)
    for k, x in enumerate((-1.6, -0.75, 1.35)):
        m.box(r, "ferrure_%d" % k, x - 0.08, ys0 + 0.04, EZ - P / 2, x + 0.08, ys1 - 0.04, EZ + P,
              {"all": "iron", "+z": "block_dark_moss"})
    for k, z in enumerate((-0.55, 0.0, 0.55)):
        jc.beam(m, r, "solive_%d" % k, -EX + 0.2, ys1 - 0.2, z - 0.09, EX - 0.2, ys1, z + 0.09)
    # ---- plancher : larges planches (en x), dessus a FY
    nz_ = 6
    w = 2 * EZ / nz_
    for k in range(nz_):
        z0 = -EZ + k * w
        m.box(r, "plancher_%d" % k, -EX, ys1, z0, EX, FY, z0 + w, {"all": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- jambes de force sous le plancher (avant gauche, cotes)
    by, bd, bt = brace_y, brace_dx, ys0 + 0.16
    for k, (a, b) in enumerate((((-CX, by, CZ), (-CX + bd, bt, CZ)), ((-CX, by, -CZ), (-CX, bt, -CZ + bd)),
                                ((CX, by, -CZ), (CX, bt, -CZ + bd)), ((CX, by, CZ), (CX, bt, CZ - bd)))):
        jc.rbeam(m, r, "jambe_%d" % k, a, b, 0.15, mat="wood_v")
    # ---- garde-corps a croisillons (os detail, masque au loin ; colliders plus bas)
    gc = m.detail

    def rail_x(name, x0, x1, z):
        jc.beam(m, gc, name, x0, RAIL_Y - 0.15, z - 0.09, x1, RAIL_Y, z + 0.09)

    def rail_z(name, z0, z1, x):
        jc.beam(m, gc, name, x - 0.09, RAIL_Y - 0.15 + P / 2, z0, x + 0.09, RAIL_Y - P / 2, z1)
    rail_x("lisse_av_g", -CX, OPEN[0], CZ)
    rail_x("lisse_av_d", OPEN[1], CX, CZ)
    rail_x("lisse_ar", -CX, CX, -CZ)
    rail_z("lisse_g", -CZ, CZ, -CX)
    rail_z("lisse_d", -CZ, CZ, CX)
    jc.beam(m, gc, "montant_ouverture", OPEN[0] - 0.09, FY - P, CZ - 0.09, OPEN[0] + 0.09, RAIL_Y + 0.06, CZ + 0.09)
    yb0, yb1 = FY + 0.02, RAIL_Y - 0.15
    panels = []                                          # (nom, coin a, coin b) des panneaux a croix
    for k, (x0, x1) in enumerate(((-CX + HP, xl - 0.1), (xl + 0.1, OPEN[0] - 0.09), (OPEN[1] + 0.14, CX - HP))):
        panels.append(("croix_av_%d" % k, (x0, yb0, CZ), (x1, yb1, CZ)))
    for k, (x0, x1) in enumerate(((-CX + HP, xl - 0.1), (xl + 0.1, XR - 0.14), (XR + 0.14, CX - HP))):
        panels.append(("croix_ar_%d" % k, (x0, yb0, -CZ), (x1, yb1, -CZ)))
    for sx, nx in ((-1, "g"), (1, "d")):
        panels.append(("croix_%s" % nx, (sx * CX, yb0, -CZ + HP), (sx * CX, yb0 + (yb1 - yb0), CZ - HP)))
    for nm, a, b in panels:
        if abs(a[0] - b[0]) < 0.05 and abs(a[2] - b[2]) < 0.05:
            continue
        xbrace(m, gc, nm, a, b)
    # ---- echelle (montants tournes, barreaux alignes), penchee, a l'avant droit
    zt, zb = EZ + 0.07 + lad_dz, EZ + 0.68 + lad_dz
    yt = FY + 0.45
    for k, x in enumerate(LAD_X):
        jc.rbeam(m, r, "montant_echelle_%d" % k, (x, 0.07, zb - 0.012), (x, yt, zt), 0.11, mat="wood_v")
    for k in range(5):
        y = 0.3 + k * 0.3
        z = zb + (zt - zb) * (y / yt)
        m.box(m.detail, "barreau_%d" % k, LAD_X[0] - 0.02, y - 0.045, z - 0.045, LAD_X[1] + 0.02, y + 0.045, z + 0.045,
              {"all": "wood_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- toit : poteaux du toit a gauche, pannes, croisillons de perches, toile a deux pans
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * CZ
        jc.beam(m, r, "poteau_toit_" + nz, xl - 0.11, FY - 0.05, z - 0.11, xl + 0.11, YL - 0.1, z + 0.11)
        for k, ang in enumerate((32.0, -32.0)):
            m.rbox(m.detail, "perche_%s_%d" % (nz, k), (XR, YR + 0.1, z + 0.02 * (2 * k - 1)), (0.08, 0.6, 0.08), "wood_v",
                   jc._rz(ang))
        m.box(r, "ligature_" + nz, XR - 0.16, YR - 0.04, z - 0.16, XR + 0.16, YR + 0.05, z + 0.16, "rope")
    # faitage et pannes : sous la toile (os detail, masques au loin)
    jc.beam(m, m.detail, "faitage", XR - 0.07, YR - 0.12, -CZ - 0.3, XR + 0.07, YR, CZ + 0.3)
    jc.beam(m, m.detail, "panne_g", xl - 0.07, YL - 0.12, -CZ - 0.3, xl + 0.07, YL, CZ + 0.3)
    jc.beam(m, m.detail, "panne_d", CX - 0.07, YD - 0.12, -CZ - 0.3, CX + 0.07, YD, CZ + 0.3)
    left = math.degrees(math.atan((YR - YL) / (XR - xl)))
    gap = 0.035
    ov = 0.85
    xl0 = xl - ov
    yl0 = YL - ov * math.tan(math.radians(left))
    wl = (XR - xl0) / math.cos(math.radians(left))
    cl = ((XR + xl0) / 2, (YR + yl0) / 2 + gap / math.cos(math.radians(left)), 0.0)
    depth = 2 * CZ + 0.66
    m.plane(r, "toile_g", cl, (wl, depth), "cut_tarp", jc._rz(left), key="+y")
    xr1 = CX + 0.22
    wr = (xr1 - XR) / math.cos(math.radians(RIGHT))
    yd0 = YR - (xr1 - XR) * math.tan(math.radians(RIGHT))
    cr = ((XR + xr1) / 2, (YR + yd0) / 2 + gap / math.cos(math.radians(RIGHT)), 0.0)
    m.plane(r, "toile_d", cr, (wr, depth), "cut_tarp", jc._rz(-RIGHT), key="+y")
    zf = depth / 2 + 0.02
    w0 = m.bone("wave_0", pivot=(cl[0], cl[1], zf))
    m.plane(w0, "toile_avant", (cl[0], cl[1] - 0.17, zf), (wl, 0.34), "cut_valance", jc._rz(left))
    w1 = m.bone("wavez_1", pivot=(xl0 - 0.02, yl0, 0.0))
    m.plane(w1, "toile_gauche", (xl0 - 0.02, yl0 - 0.15, 0.0), (depth, 0.3), "cut_valance", key="+x")
    # ---- bougie sur le poteau d'angle avant gauche (bougeoir, cire, flamme : flicker_0)
    bx, bz = -CX, CZ
    y0 = CANDLE_Y
    m.box(r, "bougeoir", bx - 0.15, y0, bz - 0.15, bx + 0.15, y0 + 0.05, bz + 0.15, "iron")
    m.box(r, "bougie", bx - 0.1, y0 + 0.05, bz - 0.1, bx + 0.1, y0 + 0.4, bz + 0.1, "wax")
    m.box(r, "meche", bx - P / 4, y0 + 0.4, bz - P / 4, bx + P / 4, y0 + 0.44, bz + P / 4, "iron")
    fl = m.bone("flicker_0", pivot=(bx, y0 + 0.42, bz))
    m.box(fl, "glow_flamme", bx - 0.06, y0 + 0.42, bz - 0.06, bx + 0.06, y0 + 0.62, bz + 0.06, "glow_flame")
    m.box(fl, "glow_flamme_pointe", bx - 0.025, y0 + 0.62, bz - 0.025, bx + 0.025, y0 + 0.7, bz + 0.025, "glow_flame")
    m.fx("fx_flame_0", (bx, y0 + 0.76, bz))
    # ---- crane sur le plancher, pres du haut de l'echelle
    sk = (1.3, FY, 0.85)
    m.box(r, "crane", sk[0] - 0.15, sk[1], sk[2] - 0.15, sk[0] + 0.15, sk[1] + 0.26, sk[2] + 0.15,
          {"all": "bone", "+z": "skull"})
    m.box(r, "machoire", sk[0] - 0.11, sk[1], sk[2] + 0.06, sk[0] + 0.11, sk[1] + 0.07, sk[2] + 0.18, "bone")
    # ---- lianes du cote droit (pendent du pan droit) et sur les poteaux
    for k, (x, L_, mat) in enumerate(((1.35, 1.9, "cut_vine_a"), (1.8, 2.4, "cut_vine_b"))):
        ytop = YR - (x - XR) * math.tan(math.radians(RIGHT))
        top = (x, ytop, depth / 2 + 0.05)
        wv = m.bone("wave_%d" % (k + 2), pivot=top)
        jc.vine(m, wv, "liane_%d" % k, top, L_, "+z", 0.44, mat)
    for k, (z, L_, mat) in enumerate(((0.5, 2.0, "cut_vine_a"), (-0.4, 1.4, "cut_vine_c"))):
        top = (xr1 + 0.03, yd0 - 0.02, z)
        wv = m.bone("wavez_%d" % (k + 4), pivot=top)
        jc.vine(m, wv, "liane_%d" % (k + 2), top, L_, "+x", 0.44, mat)
    jc.vine(m, m.detail, "lierre_poteau_d", (CX, YD - 0.25, CZ + HP + 2 * P), 2.6, "+z", 0.36, "cut_vine_b")
    jc.vine(m, m.detail, "lierre_poteau_d2", (CX + HP + 2 * P, 1.4, CZ), 1.2, "+x", 0.3, "cut_vine_c")
    jc.vine(m, m.detail, "lierre_grand_poteau", (XR, 1.5, CZ + 0.14 + 2 * P), 1.1, "+z", 0.28, "cut_vine_a")
    jc.vine(m, m.detail, "lierre_poteau_g", (-CX, 1.3, -CZ - HP - 2 * P), 1.0, "+z", 0.3, "cut_vine_a")
    jc.vine(m, m.detail, "lierre_ceinture", (-1.9, ys0 + 0.08, EZ + 2 * P), 0.7, "+z", 0.36, "cut_vine_c")
    for k, (x, wd) in enumerate(((-1.15, 0.5), (0.2, 0.42), (1.7, 0.5))):
        m.plane(m.detail, "drape_ceinture_%d" % k, (x, ys1 - 0.1, EZ + 2 * P), (wd, 0.26), "cut_drape")
    # ---- vegetation au sol : grandes fougeres et touffes
    jc.fern(m, r, "fougere_g", (-2.45, 0.0, 0.85), 1.05, 8, rng, 10, tilt=(25, 58))
    jc.fern(m, r, "fougere_d", (2.5, 0.0, 0.45), 1.15, 8, rng, 35, tilt=(22, 55))
    jc.fern(m, r, "fougere_ar", (0.0, 0.0, -1.7), 0.85, 6, rng, 0)
    jc.fern(m, r, "fougere_m", (-1.1, 0.0, 0.1), 0.65, 6, rng, 20)
    jc.fern(m, r, "fougere_m2", (1.5, 0.0, -0.3), 0.6, 6, rng, 50)
    for k, (x, z, wd, hg) in enumerate(((-1.6, 1.6, 0.7, 0.42), (1.4, 1.7, 0.6, 0.36), (-2.5, -0.5, 0.7, 0.45),
                                        (2.45, -0.8, 0.6, 0.4), (-0.6, 1.55, 0.45, 0.3))):
        jc.bush(m, m.detail, "touffe_%d" % k, (x, 0.0, z), wd, hg, rng)
    for k, (x, z) in enumerate(((-0.9, 1.7), (0.95, 1.55), (-2.1, -1.4), (2.2, -1.4), (0.4, 0.3), (-0.3, -0.8))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.22, 0.34), 0.42, rng)
    m.fx("fx_leaf_0", (1.6, YD + 0.25, 1.1))
    # ---- colliders et echelle
    for (sx, sz), top in tops.items():
        m.collide((sx * CX - 0.3, 0.0, sz * CZ - 0.3, sx * CX + 0.3, 0.38, sz * CZ + 0.3))
        m.collide((sx * CX - HP, 0.38, sz * CZ - HP, sx * CX + HP, top, sz * CZ + HP))
    for sz in (-1, 1):
        m.collide((XR - 0.25, 0.0, sz * CZ - 0.25, XR + 0.25, 0.32, sz * CZ + 0.25))
        m.collide((XR - 0.14, 0.32, sz * CZ - 0.14, XR + 0.14, YR, sz * CZ + 0.14))
        m.collide((xl - 0.11, FY, sz * CZ - 0.11, xl + 0.11, YL - 0.1, sz * CZ + 0.11))
    m.collide((-EX, FY - 0.2, -EZ, EX, FY, EZ))                      # plancher
    H = FY + 1.5
    m.collide((-EX, FY, -EZ, EX, H, -CZ + 0.1))                      # garde-corps arriere
    m.collide((-EX, FY, -CZ + 0.1, -CX + 0.1, H, EZ))                # gauche
    m.collide((CX - 0.1, FY, -CZ + 0.1, EX, H, EZ))                  # droit
    m.collide((-CX + 0.1, FY, CZ - 0.1, OPEN[0] + 0.09, H, EZ))      # avant gauche (montant compris)
    m.collide((OPEN[1] - 0.14, FY, CZ - 0.1, CX - 0.1, H, EZ))       # avant droit (grand poteau compris)
    m.collide((OPEN[0] + 0.09, 0.0, EZ - 0.12, OPEN[1] - 0.14, FY - 0.2, EZ))   # dos de l'echelle (on s'y appuie)
    m.ladder((OPEN[0] + 0.09, 0.0, EZ - 0.12, OPEN[1] - 0.14, FY + 0.2, zb + 0.3))
    return m


VARIANTS = [dict()] + [dict(brace_y=by, lad_dz=dz, brace_dx=bd, xl=x_) for x_ in (XL, -1.24, -1.56) for dz in (0.0, 0.05)
                       for by in (0.62, 0.7, 0.54) for bd in (0.8, 0.7)]


def main():
    m, _v = jc.search(build, VARIANTS)
    src = [{"p": (-CX, CANDLE_Y + 0.52, CZ), "r": 1.3, "k": 0.9}]
    return jc.finish(m, light=8, required=REQUIRED, sources=src, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
