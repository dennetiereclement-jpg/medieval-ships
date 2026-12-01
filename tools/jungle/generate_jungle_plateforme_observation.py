"""jungle_plateforme_observation (1.37.0, groupe C) : petite tour de guet de bois (case 16 de jungle.png).
ON MONTE A L'ECHELLE et ON MARCHE SUR LE PLANCHER.

Quatre poteaux sur des pieds de pierre, jambes de force, plancher de planches a 2 blocs de haut sur une ceinture de
poutres (ferrures moussues), garde-corps (lisses et balustres) ouvert au-dessus de l'echelle, echelle de bois un peu
penchee a l'avant, toit de toile tendu sur des chevrons (bord avant et cote gauche qui pendent et ondulent), lianes
du cote droit, bougie allumee sur l'angle avant gauche du garde-corps, crane de pierre sur le plancher, fougeres.
~3.5 x 4.8 x 3.6 blocs. Colliders : poteaux, plancher (dessus 2.0), garde-corps (1.5 de haut, sauf l'ouverture de
l'echelle), dos de l'echelle ; ladders : l'echelle (du sol au plancher + 0.2). Os : flicker_0 (bougie), wave_0 (toile
avant), wavez_1 (toile gauche), wave_2..wave_5 (lianes), fx_flame_0, fx_leaf_0.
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
FY = 2.0                       # dessus du plancher
C = 1.48                       # centre des poteaux d'angle
HP = 0.18                      # demi-section des poteaux
E = 1.66                       # bord exterieur du plancher / de la ceinture
RAIL_Y = 2.98                  # dessus de la lisse
OPEN = (-0.1, 0.9)             # ouverture du garde-corps (x) au-dessus de l'echelle
LAD_X = (0.08, 0.72)           # montants de l'echelle (centres)
XR, YR = 0.9, 4.72             # faitage de la toile (x, dessus) porte par les grands poteaux de l'ouverture
XL, YL = -1.0, 4.06            # bord gauche de la toile (poteaux du toit, en retrait des angles)
YD = 4.3                       # bord droit (poteaux d'angle droits)
LEFT = math.degrees(math.atan((YR - YL) / (XR - XL)))
RIGHT = math.degrees(math.atan((YR - YD) / (C - XR)))
REQUIRED = ("flicker_0", "fx_flame_0", "wave_0", "wavez_1")
assert OPEN[1] == XR


def build(brace_y=0.78, lad_dz=0.0, brace_dx=0.85, brace_top=0.06):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(16)
    # ---- pieds de pierre et poteaux d'angle (les arriere montent au toit, les avant aussi, plus bas)
    for sx, nx in ((-1, "g"), (1, "d")):
        for sz, nz in ((1, "av"), (-1, "ar")):
            x, z = sx * C, sz * C
            m.box(r, "pied_%s%s" % (nx, nz), x - 0.25, 0.0, z - 0.25, x + 0.25, 0.34, z + 0.25,
                  {"all": "block_dark_moss", "+y": "block_top"})
            top = (RAIL_Y + 0.08) if sx < 0 else (YD - 0.12)
            jc.beam(m, r, "poteau_%s%s" % (nx, nz), x - HP, 0.34, z - HP, x + HP, top, z + HP)
    # ---- ceinture de poutres sous le plancher, ferrures, solives
    ys0, ys1 = FY - 0.36, FY - 0.1
    jc.beam(m, r, "ceinture_av", -E, ys0, E - 0.2, E, ys1, E)
    jc.beam(m, r, "ceinture_ar", -E, ys0, -E, E, ys1, -E + 0.2)
    jc.beam(m, r, "ceinture_g", -E, ys0 + P / 2, -E + 0.05, -E + 0.2, ys1 - P / 2, E - 0.05)
    jc.beam(m, r, "ceinture_d", E - 0.2, ys0 + P / 2, -E + 0.05, E, ys1 - P / 2, E - 0.05)
    for k, x in enumerate((-1.0, -0.45, 1.08)):
        m.box(r, "ferrure_%d" % k, x - 0.07, ys0 + 0.04, E - P / 2, x + 0.07, ys1 - 0.04, E + P, "iron")
    for k, z in enumerate((-0.65, 0.0, 0.65)):
        jc.beam(m, r, "solive_%d" % k, -E + 0.2, ys1 - 0.2, z - 0.09, E - 0.2, ys1, z + 0.09)
    # ---- plancher : larges planches (en x), hauteurs alternees de 1/32 (use)
    nz_ = 6
    w = 2 * E / nz_
    for k in range(nz_):
        z0 = -E + k * w
        m.box(r, "plancher_%d" % k, -E, ys1, z0, E, FY, z0 + w,
              {"all": "plank_h", "+y": "plank_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- jambes de force sous le plancher (avant, gauche, droite)
    by, bd = brace_y, brace_dx
    bt = ys0 + brace_top
    for k, (a, b) in enumerate((((-C, by, C), (-C + bd, bt, C)), ((C, by, C), (C - bd, bt, C)),
                                ((-C, by, -C), (-C, bt, -C + bd)), ((C, by, -C), (C, bt, -C + bd)))):
        jc.rbeam(m, r, "jambe_%d" % k, a, b, 0.14, mat="wood_v")
    # ---- garde-corps : lisses hautes, lisses basses, balustres ; ouverture au-dessus de l'echelle
    # (garde-corps et barreaux : pieces fines, os detail, masquees au loin ; leurs colliders restent)
    gc = m.detail

    def rail_x(name, x0, x1, z):
        jc.beam(m, gc, name, x0, RAIL_Y - 0.15, z - 0.08, x1, RAIL_Y, z + 0.08)

    def rail_z(name, z0, z1, x):
        jc.beam(m, gc, name, x - 0.08, RAIL_Y - 0.15 + P / 2, z0, x + 0.08, RAIL_Y - P / 2, z1)
    zr = C
    rail_x("lisse_av_g", -C, OPEN[0], zr)
    rail_x("lisse_av_d", OPEN[1], C, zr)
    rail_x("lisse_ar", -C, C, -zr)
    rail_z("lisse_g", -zr, zr, -zr)
    rail_z("lisse_d", -zr, zr, zr)
    for x in OPEN[:1]:                      # montant gauche de l'ouverture (le droit = grand poteau du faitage)
        jc.beam(m, gc, "montant_%d" % (x > 0.4), x - 0.09 + (0.0 if x < 0.4 else 0.0), FY - P, zr - 0.09, x + 0.09,
                RAIL_Y + 0.06, zr + 0.09)
    bal = []
    for x in (-0.55, 1.155):                            # balustres avant / arriere alignes (vus de face : pas de fente)
        bal.append(("av", x, zr))
    for x in (-0.55, 0.4, 1.155):
        bal.append(("ar", x, -zr))
    for z in (-0.75, -0.2, 0.35, 0.85):
        bal.append(("g", -zr, z))
        bal.append(("d", zr, z))
    for k, (side, x, z) in enumerate(bal):
        m.box(gc, "balustre_%d" % k, x - P, FY - P, z - P, x + P, RAIL_Y - 0.15 + P / 4, z + P, "wood_v")
    # ---- echelle (montants tournes, barreaux alignes), un peu penchee
    zt, zb = E + 0.07 + lad_dz, E + 0.45 + lad_dz
    yt = FY + 0.42
    for k, x in enumerate(LAD_X):
        jc.rbeam(m, r, "montant_echelle_%d" % k, (x, 0.07, zb - 0.012), (x, yt, zt), 0.11, mat="wood_v")
    n = 7
    for k in range(n):
        y = 0.3 + k * (FY - 0.15) / n
        z = zb + (zt - zb) * (y / yt)
        m.box(m.detail, "barreau_%d" % k, LAD_X[0] - 0.02, y - 0.045, z - 0.045, LAD_X[1] + 0.02, y + 0.045, z + 0.045,
              {"all": "wood_h", "+x": "wood_end", "-x": "wood_end"})
    # ---- toit : grands poteaux du faitage (cotes de l'ouverture), poteaux gauches en retrait, toile a deux pans
    for sz, nz in ((1, "av"), (-1, "ar")):
        z = sz * C
        zz = z if sz > 0 else z
        jc.beam(m, r, "grand_poteau_" + nz, XR - 0.12, FY - 0.1, zz - 0.12, XR + 0.12, YR + 0.12, zz + 0.12)
        jc.beam(m, r, "poteau_toit_" + nz, XL - 0.1, FY - 0.05, zz - 0.1, XL + 0.1, YL - 0.1, zz + 0.1)
        for k, ang in enumerate((35.0, -35.0)):        # croisillon de perches au sommet
            m.rbox(r, "perche_%s_%d" % (nz, k), (XR, YR + 0.18, zz), (0.08, 0.5, 0.08), "wood_v", jc._rz(ang))
        m.box(r, "ligature_" + nz, XR - 0.14, YR - 0.02, zz - 0.14, XR + 0.14, YR + 0.06, zz + 0.14, "rope")
    jc.beam(m, r, "faitage", XR - 0.07, YR - 0.12, -C - 0.25, XR + 0.07, YR, C + 0.25)
    jc.beam(m, r, "panne_g", XL - 0.07, YL - 0.12, -C - 0.25, XL + 0.07, YL, C + 0.25)
    jc.beam(m, r, "panne_d", C - 0.07, YD - 0.12, -C - 0.25, C + 0.07, YD, C + 0.25)
    gap = 0.035
    ov = 0.32                                        # debord de la toile a gauche
    xl0 = XL - ov
    yl0 = YL - ov * math.tan(math.radians(LEFT))
    wl = (XR - xl0) / math.cos(math.radians(LEFT))
    cl = ((XR + xl0) / 2, (YR + yl0) / 2 + gap / math.cos(math.radians(LEFT)), 0.0)
    m.plane(r, "toile_g", cl, (wl, 2 * C + 0.5), "cut_tarp", jc._rz(LEFT), key="+y")
    wr = (C + 0.18 - XR) / math.cos(math.radians(RIGHT))
    yd0 = YR - (C + 0.18 - XR) * math.tan(math.radians(RIGHT))
    cr = ((XR + C + 0.18) / 2, (YR + yd0) / 2 + gap / math.cos(math.radians(RIGHT)), 0.0)
    m.plane(r, "toile_d", cr, (wr, 2 * C + 0.5), "cut_tarp", jc._rz(-RIGHT), key="+y")
    zf = C + 0.25 + 0.02
    w0 = m.bone("wave_0", pivot=(cl[0], cl[1], zf))
    m.plane(w0, "toile_avant", (cl[0], cl[1] - 0.15, zf), (wl, 0.3), "cut_valance", jc._rz(LEFT))
    w1 = m.bone("wavez_1", pivot=(xl0 - 0.02, yl0, 0.0))
    m.plane(w1, "toile_gauche", (xl0 - 0.02, yl0 - 0.13, 0.0), (2 * C + 0.5, 0.26), "cut_valance", key="+x")
    y_front = YD
    # ---- bougie sur l'angle avant gauche (bougeoir, cire, flamme : flicker_0)
    bx, bz = -C, C
    m.box(r, "bougeoir", bx - 0.09, RAIL_Y + 0.08, bz - 0.09, bx + 0.09, RAIL_Y + 0.12, bz + 0.09, "iron")
    RY = RAIL_Y + 0.06
    m.box(r, "bougie", bx - 0.06, RY + 0.06, bz - 0.06, bx + 0.06, RY + 0.34, bz + 0.06, "wax")
    m.box(r, "meche", bx - P / 4, RY + 0.34, bz - P / 4, bx + P / 4, RY + 0.38, bz + P / 4, "iron")
    fl = m.bone("flicker_0", pivot=(bx, RY + 0.36, bz))
    m.box(fl, "glow_flamme", bx - 0.04, RY + 0.36, bz - 0.04, bx + 0.04, RY + 0.52, bz + 0.04, "glow_flame")
    m.box(fl, "glow_flamme_pointe", bx - P / 4, RY + 0.52, bz - P / 4, bx + P / 4, RY + 0.58, bz + P / 4, "glow_flame")
    m.fx("fx_flame_0", (bx, RY + 0.62, bz))
    # ---- crane de pierre sur le plancher, pres de l'echelle
    sk = (1.12, FY, 1.05)
    m.box(r, "crane", sk[0] - 0.13, sk[1], sk[2] - 0.13, sk[0] + 0.13, sk[1] + 0.22, sk[2] + 0.13,
          {"all": "bone", "+z": "skull"})
    m.box(r, "machoire", sk[0] - 0.09, sk[1], sk[2] + 0.06, sk[0] + 0.09, sk[1] + 0.07, sk[2] + 0.16, "bone")
    # ---- lianes du cote droit (pendent du toit) et sur les poteaux
    vines = ((1.1, 1.7, "cut_vine_a", "+z"), (1.45, 2.3, "cut_vine_b", "+z"), (0.0, 1.9, "cut_vine_a", "+x"),
             (-0.9, 1.3, "cut_vine_c", "+x"))
    for k, (x, L_, mat, face) in enumerate(vines):
        if face == "+z":
            ytop = YR - (x - XR) * math.tan(math.radians(RIGHT))
            top = (x, ytop, C + 0.29)
            wv = m.bone("wave_%d" % (k + 2), pivot=top)
            jc.vine(m, wv, "liane_%d" % k, top, L_, "+z", 0.42, mat)
        else:
            top = (C + 0.22, YD - 0.04, x)
            wv = m.bone("wavez_%d" % (k + 2), pivot=top)
            jc.vine(m, wv, "liane_%d" % k, top, L_, "+x", 0.42, mat)
    jc.vine(m, m.detail, "lierre_poteau_d", (C, YD - 0.2, C + HP + 2 * P), 2.4, "+z", 0.3, "cut_vine_b")
    jc.vine(m, m.detail, "lierre_poteau_d2", (C + HP + 2 * P, 1.6, C), 1.4, "+x", 0.3, "cut_vine_c")
    jc.vine(m, m.detail, "lierre_poteau_g", (-C, 1.5, -C - HP - 2 * P), 1.2, "+z", 0.3, "cut_vine_a")
    jc.vine(m, m.detail, "lierre_ceinture", (-0.9, ys0 + 0.06, E + 1.5 * P), 0.6, "+z", 0.32, "cut_vine_c")
    m.plane(m.detail, "drape_ceinture", (0.45 if False else 1.2, ys1 - 0.12, E + 1.5 * P), (0.5, 0.26), "cut_drape")
    # ---- vegetation au sol
    jc.fern(m, r, "fougere_g", (-1.75, 0.0, 0.7), 0.85, 7, rng, 10)
    jc.fern(m, r, "fougere_d", (1.75, 0.0, 0.4), 0.95, 7, rng, 35)
    jc.fern(m, r, "fougere_ar", (0.2, 0.0, -1.6), 0.8, 6, rng, 0)
    jc.fern(m, r, "fougere_m", (-0.6, 0.0, 0.3), 0.6, 6, rng, 20)
    for k, (x, z) in enumerate(((-1.0, 1.6), (1.1, 1.75), (-1.6, -0.6), (1.65, -0.9), (0.9, 0.4), (-0.3, -0.7))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.2, 0.32), 0.4, rng)
    m.fx("fx_leaf_0", (1.3, YD + 0.2, 1.4))
    # ---- colliders et echelle
    for sx in (-1, 1):
        for sz in (-1, 1):
            top = (RAIL_Y + 0.08) if sx < 0 else (YD - 0.12)
            m.collide((sx * C - 0.25, 0.0, sz * C - 0.25, sx * C + 0.25, 0.34, sz * C + 0.25))
            m.collide((sx * C - HP, 0.34, sz * C - HP, sx * C + HP, top, sz * C + HP))
    m.collide((-E, FY - 0.2, -E, E, FY, E))                          # plancher
    for sz in (-1, 1):                                               # poteaux du toit (sur le plancher)
        m.collide((XR - 0.12, FY, sz * C - 0.12, XR + 0.12, YR, sz * C + 0.12))
        m.collide((XL - 0.1, FY, sz * C - 0.1, XL + 0.1, YL - 0.1, sz * C + 0.1))
    H = FY + 1.5
    m.collide((-E, FY, -E, E, H, -E + 0.2))                          # garde-corps arriere
    m.collide((-E, FY, -E + 0.2, -E + 0.2, H, E))                    # gauche
    m.collide((E - 0.2, FY, -E + 0.2, E, H, E))                      # droite
    m.collide((-E + 0.2, FY, E - 0.2, OPEN[0] + 0.09, H, E))         # avant gauche (montant compris)
    m.collide((OPEN[1] - 0.09, FY, E - 0.2, E - 0.2, H, E))          # avant droit (montant compris)
    m.collide((OPEN[0] - 0.09, 0.0, E - 0.12, OPEN[1] + 0.09, FY - 0.2, E))   # dos de l'echelle (on s'y appuie pour grimper)
    m.ladder((OPEN[0] - 0.06, 0.0, E - 0.12, OPEN[1] + 0.06, FY + 0.2, zb + 0.3))
    return m


VARIANTS = [dict(brace_y=0.78, lad_dz=0.06, brace_dx=0.75, brace_top=0.14)] + [dict(brace_y=by, lad_dz=dz, brace_dx=bd, brace_top=bt) for bt in (0.14, 0.2, 0.06) for dz in (0.06, 0.09, 0.0)
            for by in (0.78, 0.7, 0.86, 0.94) for bd in (0.75, 0.85, 0.95)]


def main():
    m, v = jc.search(build, VARIANTS)
    return jc.finish(m, light=8, required=REQUIRED, yaw=-20, pitch=16)


if __name__ == "__main__":
    main()
