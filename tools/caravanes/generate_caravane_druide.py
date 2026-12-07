"""Caravane 3 -- DRUIDE (1.42.0, equipe C) : bois clair tres moussu, panneaux verts, banniere verte a l'arbre blanc,
lianes pendantes tout le long du fronton et des rives, le long des poteaux d'angle, des piliers du porche et sur les
jantes, touffes de feuillage et de fleurs roses / violettes le long du toit, sur les lisses et sur les malles, rouleau
blanc sur le coffre de l'etal ; pots fleuris et fleur de spore vanilla rapportes.
Usage : python3 tools/caravanes/generate_caravane_druide.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravane_mobilier as M  # noqa: E402
import caravlib as cl  # noqa: E402
from caravane_base import roof_y  # noqa: E402

TID = "druide"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim",
            vines_side=((2.15, 0.7), (1.85, 0.95), (1.55, 0.6), (1.25, 0.85), (0.95, 0.65), (0.65, 0.9),
                        (0.35, 0.6), (0.05, 0.8), (-0.25, 0.65), (-1.68, 0.8), (-1.95, 0.6)),
            vines_front=((-0.88, 1.0), (-0.62, 0.7), (-0.36, 0.85), (0.38, 0.9), (0.64, 0.7), (0.9, 1.0)))


def decor(m, cs, opts):
    M.druide(m, cs, opts)  # 1.43 : amenagement interieur du theme
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    tops = D.pile(m, cs, chest_top="chest", band="trim", sack="cloth")
    verdure(m, cs)
    D.etal(m, cs, opts, roll_mat="roll")
    D.lianes(m, cs, opts)
    # touffes de feuillage le long des deux rives du toit
    xe = 0.95
    pts = [(s * xe, roof_y(xe) - 0.04, z) for s in (1, -1) for z in (2.0, 1.55, 1.1, 0.65, 0.2, -0.3, -1.8)]
    D.touffes(m, cs, pts, size=0.34)
    # touffes fleuries (roses / violettes) sur les dessus des bagages (attachees a l'os du bagage)
    for i, key in enumerate(("arriere", "avant")):
        b, yt, z, size = tops[key]
        xs = (-0.3, 0.0, 0.28) if size[0] > 0.8 else (-0.22, 0.2)
        D.touffes(m, b, [(x, yt - 0.03, z + 0.04 * (k % 2)) for k, x in enumerate(xs)],
                  mat="cut_flowers", size=0.26, prefix="fleurs_%d" % i)
    b, yt, z, xs = tops["tonneaux"]
    D.touffes(m, b, [(x, yt - 0.03, z) for x in xs], mat="cut_flowers", size=0.24, prefix="fleurs_t")
    # feuillage sur la hampe des bannieres
    D.touffes(m, cs, [(s * 1.2325, B.ROOF_EY + 0.05, zz) for s in (1, -1) for zz in (-1.45, -0.47)],
              size=0.24, prefix="feuilles_hampe")
    # pieces rapportees : pots fleuris (allium, tulipe rose) sur le porche et sur l'etal, fleur de spore sous le
    # fronton (pendue a la toile)
    for s, it in ((1, "minecraft:potted_allium"), (-1, "minecraft:potted_pink_tulip")):
        cl.attach(m, "caisse", it, (s * 0.72, B.Y_FLOOR - 0.005, 1.95), 0.5)
    cl.attach(m, "caisse", "minecraft:potted_allium", (1.42, 1.36 - 0.005, 0.205), 0.5)
    cl.attach(m, "caisse", "minecraft:spore_blossom", (0.0, roof_y(0.0, inner=True) - 0.452, 1.92), 0.45,
              support=False)


def find_bone(b, name):
    if b.name == name:
        return b
    for c in b.children:
        r = find_bone(c, name)
        if r is not None:
            return r
    return None


def verdure(m, cs):
    """Lierre le long des poteaux d'angle, des piliers du porche et au-dessus des roues ; fleurs sur les rives et
    sur les bagages couches ; feuillage sur les lisses de la galerie."""
    L_post = B.Y_EAVE - 0.05 - (B.Y_FLOOR + 0.15)
    for s, sd in ((1, "g"), (-1, "d")):
        x = s * 1.13
        for k, (za, zb) in enumerate(((B.Z_FRONT - 0.11, B.Z_FRONT + 0.03), (B.Z_REAR - 0.03, B.Z_REAR + 0.11))):
            m.plane_zy(cs, "liane_poteau_%s%d" % (sd, k), za, B.Y_FLOOR + 0.15, zb, B.Y_EAVE - 0.05, x, "cut_vine",
                       sub=(0, 0, 1, min(1.0, L_post / 1.5)), flip=(s < 0))
        xp = s * 0.8825
        m.plane_xy(cs, "liane_pilier_%s" % sd, xp - 0.07, B.Y_FLOOR + 0.04, xp + 0.07, 1.46, B.Z_PORCH - 0.015,
                   "cut_vine", sub=(0, 0, 1, (1.42 - B.Y_FLOOR) / 1.5), flip=(s > 0))
        # lierre agrippe a la jante (dans l'os de la roue : il tourne avec elle), a l'exterieur, loin du moyeu
        for wn, (xw, yh, zh), rr, (hz, hy) in (("roue_ar_" + sd, (s * B.XW, B.HUB_R, B.ZR), 0.50, (0.11, 0.16)),
                                               ("roue_av_" + sd, (s * B.XW_F, B.HUB_F, B.ZF), 0.38, (0.09, 0.13))):
            wb = find_bone(m.root, wn)
            xo = xw + s * 0.13
            for k, ang in enumerate((50.0, 230.0)):
                zc = zh + rr * math.cos(math.radians(ang))
                yc = yh + rr * math.sin(math.radians(ang))
                m.plane_zy(wb, "liane_%s_%d" % (wn, k), zc - hz, yc - hy, zc + hz, yc + hy, xo, "cut_vine",
                           sub=(0, 0, 1, 0.21), flip=(s < 0), vflip=(k == 1))
    # fleurs roses / violettes le long des rives
    xf = 1.05
    D.touffes(m, cs, [(s * xf, roof_y(xf) - 0.04, z) for s in (1, -1) for z in (1.75, 0.8, -1.75)],
              mat="cut_flowers", size=0.26, prefix="fleurs_rive")
    # feuillage sur les lisses de la galerie
    D.touffes(m, cs, [(s * D.GAL_HW, D.GAL_Y + 0.02, z) for s in (1, -1) for z in (-1.7, -0.6, 0.6, 1.3)],
              size=0.26, prefix="feuilles_galerie")


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=({"pos": [0.0, 3.3, -0.3], "kind": "lucioles", "rate": 2},
                                                           {"pos": [1.2, 2.2, 1.6], "kind": "lucioles", "rate": 1}), write=write)


if __name__ == "__main__":
    main()
