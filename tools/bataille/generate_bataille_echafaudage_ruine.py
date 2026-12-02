"""bataille_echafaudage_ruine (1.40.0, groupe L) : echafaudage de ruine (case 16 de ref140/siege.png).

Facade de pierre pale d'un batiment ruine : a gauche un pilier couvert de lierre (gradin bas, bloc sommital decale),
un arc casse qui le relie au pilier droit, puis le mur qui continue derriere l'echafaudage au haut casse en gradins.
Devant, un echafaudage de charpente orange : cinq poteaux avant et cinq arriere sur des dez de pierre, lisses
horizontales a trois niveaux (la grande travee monte a ~4.3 blocs, la travee droite plus basse), ferrures de fer
boulonnees a chaque croisement, entretoises laterales, croix de Saint-Andre et contrefiches au dos, plancher de
planches au deuxieme niveau (une planche manque) et restes de plancher en haut. Une echelle (un barreau casse, un
autre manque) s'appuie de biais contre la travee droite. A gauche une caisse a outils ouverte (pierres taillees,
maillet) ; gravats, blocs tombes, planche cassee, herbes au pied.
~5.6 x 4.4 x 2.8 blocs. Pas d'animation. L'echelle est DECORATIVE (pas de volume ladders). Colliders : facade,
poteaux, plancher du deuxieme niveau, caisse.
    python3 tools/bataille/generate_bataille_echafaudage_ruine.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_l as bl  # noqa: E402

P = bl.P
NAME = "bataille_echafaudage_ruine"
REQUIRED = ()
FZ0, FZ1 = -0.45, 0.15                       # facade de pierre
ZB, ZF = 0.52, 1.6                           # poteaux arriere / avant (centres)
S = 0.18                                     # section des poteaux
BH, BT = 0.18, 0.15                          # lisses : hauteur, epaisseur
XS = (-0.22, 0.5, 1.22, 1.94, 2.66)          # poteaux (x) : aucun frolement vu de 3/4
TOPS = (4.3, 4.3, 4.06, 3.46, 3.46)          # haut des poteaux
L1, L2, L3 = 1.24, 2.58, 3.72                # niveaux des lisses (bas de la lisse)
R1 = 3.26                                    # lisse haute de la travee droite
PINE = {"all": "pine_v", "+y": "pine_end", "-y": "pine_end"}


def facade(m, r, d, rng):
    H = (0.36, 0.42, 0.46)
    out = {}
    # pilier gauche, gradin bas a gauche, bloc sommital
    out["pg"], out["pgt"] = bl.wall(m, r, "pilier_g", -2.2, -1.3, 0.0, 3.3, FZ0 - 0.05, FZ1 + 0.05, rng, heights=H,
                                    lengths=(0.42, 0.48), moss_rows=0, moss_p=0.0)
    out["gr"], out["grt"] = bl.wall(m, r, "gradin_g", -2.44, -2.2, 0.0, 2.3, FZ0, FZ1, rng, heights=H, lengths=(0.24,),
                                    moss_rows=1, moss_p=0.5)
    out["sommet"] = [m.box(r, "sommet_g0", -2.32, 3.3, FZ0 - 0.02, -1.62, 3.66, FZ1 + 0.02, "rock"),
                     m.box(r, "sommet_g1", -1.62, 3.3, FZ0 - 0.06, -1.24, 3.58, FZ1 + 0.06, "rock_moss"),
                     m.box(r, "sommet_g2", -2.02, 3.66, FZ0 + 0.04, -1.5, 3.98, FZ1 - 0.04, "rock")]
    # arc casse entre les deux piliers (baie etroite)
    out["arc"] = [m.box(r, "arc_0", -1.3, 2.3, FZ0 + 0.02, -1.1, 2.62, FZ1 - 0.02, "rock"),
                  m.box(r, "arc_1", -1.32, 2.62, FZ0 + 0.04, -0.9, 2.94, FZ1 - 0.04, "rock"),
                  m.box(r, "arc_2", -1.3, 2.94, FZ0 + 0.02, -0.74, 3.28, FZ1 - 0.02, "rock_moss"),
                  m.box(r, "arc_3", -1.02, 2.54, FZ0 + 0.06, -0.74, 2.94, FZ1 - 0.06, "rock")]
    # pilier droit (devant le mur) et mur qui continue derriere l'echafaudage, haut casse
    out["pd"], out["pdt"] = bl.wall(m, r, "pilier_d", -0.76, -0.3, 0.0, 4.02, FZ0 - 0.05, FZ1 + 0.05, rng, heights=H,
                                    lengths=(0.46,), moss_rows=1, moss_p=0.4)

    def top(x):
        for xe, h in ((0.3, 3.96), (0.8, 3.62), (1.2, 3.28), (1.9, 2.86)):
            if x < xe:
                return h
        return 2.86
    out["mur"], out["murt"] = bl.wall(m, r, "mur", -0.3, 1.9, 0.0, 4.0, FZ0, FZ1 - 0.04, rng, top=top, heights=H,
                                      lengths=(0.44, 0.52, 0.6), moss_rows=1, moss_p=0.35, dark_p=0.05)
    return out


def scaffold(m, r, d, rng):
    out = {"posts": []}
    # poteaux sur dez de pierre
    for i, (x, t) in enumerate(zip(XS, TOPS)):
        out["posts"] += bl.post(m, r, "poteau_av_%d" % i, x, ZF, t, s=S)
        out["posts"] += bl.post(m, r, "poteau_ar_%d" % i, x, ZB, t - (0.12 if i in (1, 3) else 0.0), s=S)
    zf0, zb1 = ZF + S / 2, ZB - S / 2
    beams = []
    # lisses avant (devant les poteaux) et arriere (derriere les poteaux arriere : entre eux et la facade)
    spans = ((L1, XS[0] - 0.12, XS[4] + 0.12), (L2, XS[0] - 0.12, XS[4] + 0.12), (L3, XS[0] - 0.12, XS[2] + 0.16),
             (R1, XS[3] - 0.1, XS[4] + S / 2 - 0.01),)
    for k, (y, x0, x1) in enumerate(spans):
        beams.append(bl.beam(m, r, "lisse_av_%d" % k, x0, y, zf0, x1, y + BH, zf0 + BT, wood="pine"))
        if k < 3:
            beams.append(bl.beam(m, r, "lisse_ar_%d" % k, x0 + 0.08, y + 0.02, zb1 - BT, x1 - 0.06, y + BH + 0.02, zb1,
                                 wood="pine"))
    # entretoises laterales (le long de z) sur les faces exterieures des poteaux d'extremite et du milieu
    for (x, side, levels) in ((XS[0], -1, (L1, L2, L3)), (XS[4], 1, (L1,))):
        xa = x + side * S / 2
        for y in levels:
            beams.append(bl.beam(m, r, "entretoise", min(xa, xa + side * BT), y + BH - 0.04, zb1 - 0.04, max(xa, xa + side * BT),
                                 y + BH - 0.04 + BH * 0.9, zf0 + 0.04, wood="pine"))
    out["beams"] = beams
    # ferrures boulonnees a chaque croisement visible (devant)
    for i, x in enumerate(XS):
        for k, (y, x0, x1) in enumerate(spans):
            if x0 <= x <= x1 and y + BH < TOPS[i] + 0.01:
                bl.plate(m, d, "ferrure", (x, y + BH / 2, zf0 + BT), S + 0.12, BH + 0.06, "+z")
    for (x, side, levels) in ((XS[0], -1, (L1, L2, L3)), (XS[4], 1, (L1,))):
        for y in levels:
            for z in (ZB, ZF):
                bl.plate(m, d, "ferrure_cote", (x + side * (S / 2 + BT), y + BH - 0.04 + BH * 0.45, z), S + 0.1, BH + 0.04,
                         "+x" if side > 0 else "-x")
    # plancher du deuxieme niveau (planches le long de z, posees sur les lisses), une planche manque
    deck = []
    y0 = L2 + BH + 0.02
    x = XS[0] - 0.06
    k = 0
    while x < XS[2] + 0.04:
        w = 0.24
        if k != 3:
            zz0, zz1 = zb1 - BT + 0.04, zf0 + BT - 0.02
            deck.append(m.box(r, m.uniq("planche"), x + 0.01, y0, zz0, x + w - 0.01, y0 + 0.07 + (P / 4 if k % 2 else 0),
                              zz1, {"all": "pine_v", "+z": "pine_end", "-z": "pine_end"}))
        x += w
        k += 1
    # restes de plancher en haut (deux planches, une cassee qui pend)
    y3 = L3 + BH + 0.02
    deck.append(m.box(r, "planche_haut_0", XS[0] + 0.08, y3, zb1 - 0.1, XS[0] + 0.32, y3 + 0.07, zf0 + 0.1,
                      {"all": "pine_v", "+z": "pine_end", "-z": "pine_end"}))
    deck.append(m.box(r, "planche_haut_1", XS[1] + 0.12, y3, zb1 - 0.06, XS[1] + 0.36, y3 + 0.07, zf0 - 0.3,
                      {"all": "pine_v", "+z": "split", "-z": "pine_end"}))
    m.set_group("planche_pend")
    m.box(d, "planche_pend", XS[1] - 0.2, y3 - 0.6, zf0 - 0.24, XS[1] - 0.0, y3 + 0.05, zf0 - 0.17,
          {"all": "pine_v", "-y": "split"})
    m.set_group(None)
    m.group_rot["planche_pend"] = [(bl._rz(-14.0), (XS[1] - 0.1, y3 + 0.05, zf0 - 0.2))]
    out["deck"] = deck
    # croix de Saint-Andre et contrefiches au dos (dans le plan des poteaux arriere, cote interieur)
    zc = ZB + S / 2 + 0.05
    for (xa, xb) in ((XS[0], XS[1]), (XS[1], XS[2])):
        bl.strut(m, d, "croix", (xa + 0.06, 0.2, zc), (xb - 0.06, L1 - 0.02, zc), 0.12, 0.09, mat=PINE)
        bl.strut(m, d, "croix", (xb - 0.06, 0.2, zc + 0.1), (xa + 0.06, L1 - 0.02, zc + 0.1), 0.12, 0.09, mat=PINE)
    # rail du milieu et contrefiches en V (sous la lisse L2)
    beams.append(bl.beam(m, r, "rail_milieu", XS[0] + S / 2, 1.78, zc - 0.045, XS[2] - S / 2, 1.92, zc + 0.045,
                         wood="pine"))
    for (a, b) in (((XS[1], 1.92), (XS[0] + 0.12, L2 - 0.01)), ((XS[1], 1.92), (XS[2] - 0.12, L2 - 0.01))):
        bl.strut(m, d, "contrefiche", (a[0], a[1], zc + 0.1), (b[0], b[1], zc + 0.1), 0.1, 0.09, mat=PINE)
    # contrefiche laterale (travee droite)
    bl.strut(m, d, "contrefiche_d", (XS[4] + S / 2 + 0.06, 0.12, ZB + 0.1), (XS[4] + S / 2 + 0.06, L1 - 0.04, ZF - 0.1),
             0.1, 0.09, mat=PINE)
    return out


def build():
    m = bl.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(16)
    fa = facade(m, r, d, rng)
    sc = scaffold(m, r, d, rng)
    # ---- echelle appuyee de biais contre la travee droite (decorative)
    bl.ladder(m, d, "echelle", (2.84, ZF + S / 2 + BT + 0.12), 2.9, rng, w=0.5, missing=(6,), broken=(4,),
              R=bl._rz(21.0) @ bl._rx(-4.0))
    # ---- caisse a outils (pierres taillees, maillet)
    bl.crate(m, r, "caisse", -2.78, 0.0, 0.5, -2.12, 0.62, 1.06, lid=False)
    m.box(r, "caisse_pierre_0", -2.7, 0.5, 0.58, -2.42, 0.78, 0.86, "rock")
    m.box(r, "caisse_pierre_1", -2.4, 0.46, 0.64, -2.18, 0.7, 0.98, "rock_moss")
    m.set_group("maillet")
    bl.beam(m, r, "maillet_manche", -2.34, 0.55, 0.76, -2.3, 1.15, 0.8)
    m.box(r, "maillet_tete", -2.43, 1.1, 0.7, -2.21, 1.24, 0.86, {"all": "wood_h", "+x": "wood_end", "-x": "wood_end"})
    m.set_group(None)
    m.group_rot["maillet"] = [(bl._rz(-16.0), (-2.32, 0.55, 0.78))]
    # ---- mousse et lierre
    for b in fa["pgt"] + fa["grt"] + fa["sommet"] + fa["arc"][-2:] + fa["pdt"] + fa["murt"]:
        if rng.random() < 0.35:
            bl.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5)), cover=rng.uniform(0.45, 0.8),
                        over=P / 2, sides=("+z",), fr=0.24, frb=d)
    for b in fa["pg"] + fa["gr"]:
        cxb = (b.lo[0] + b.hi[0]) / 2
        if cxb < -1.55 and b.lo[1] > 0.25 and rng.random() < 0.85:
            bl.ivy_patch(m, d, "cut_lierre_pilier", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.02, b.hi[1] + 0.05,
                         (b.hi[1] - b.lo[1]) + 0.12, off=3 * P + rng.choice((0, 1)) / 64.0)
    zf = FZ1 + 0.05 + 2 * P + 1.0 / 64
    for i, (x, top, L) in enumerate(((-2.32, 2.32, 2.0), (-2.05, 3.32, 3.0), (-1.75, 3.32, 2.6), (-1.48, 3.6, 1.6),
                                     (-0.98, 2.96, 0.8), (-0.6, 4.04, 1.2), (0.2, 3.98, 1.0))):
        bl.ivy(m, d, "cut_lierre", (x, top, zf + 2 * P + (i % 2) / 64.0), L, "+z", w=0.42, rng=rng)
    bl.ivy(m, d, "cut_lierre_flanc", (-2.44 - 3 * P, 2.3, -0.1), 1.8, "-x", w=0.4, rng=rng)
    bl.ivy(m, d, "cut_lierre_dos", (-1.8, 3.3, FZ0 - 0.05 - 2 * P - 1.0 / 64), 2.2, "+z", w=0.42, rng=rng)
    # ---- gravats, blocs tombes, planche cassee, herbes
    bl.fallen_block(m, "bloc_tombe", (-1.02, 0.0, 0.62), (0.42, 0.3, 0.36), yaw=14, tilt=5)
    bl.fallen_block(m, "bloc_tombe", (-0.6, 0.0, 0.98), (0.36, 0.26, 0.32), yaw=-20, tilt=0, mat="rock_moss")
    bl.fallen_block(m, "bloc_tombe", (-1.42, 0.0, 1.12), (0.4, 0.28, 0.34), yaw=30, tilt=-5)
    bl.fallen_block(m, "bloc_tombe", (0.9, 0.0, 2.05), (0.34, 0.24, 0.3), yaw=-12, tilt=4)
    bl.fallen_block(m, "bloc_tombe", (-1.85, 0.0, 1.55), (0.32, 0.22, 0.28), yaw=8, tilt=6)
    bl.debris(m, d, "eclat", ((-1.2, 1.4), (-0.4, 1.6), (0.15, 2.0), (1.6, 2.1), (-2.0, 0.6), (-1.1, 1.0, 0.22),
                              (-2.6, -0.7), (-1.0, -0.7),
                              (0.6, -0.75), (1.4, -0.7)), rng)
    m.set_group("planche_sol")
    bl.beam(m, r, "planche_sol", 1.5, 0.003, 2.15, 2.3, 0.07, 2.37)
    m.box(r, "planche_sol_bout", 2.3, 0.003, 2.17, 2.42, 0.06, 2.35, "split")
    m.set_group(None)
    m.group_rot["planche_sol"] = [(bl._ry(-24.0), (1.9, 0.0, 2.26))]
    bl.grass(m, d, "herbe_haute", ((-2.9, 0.3, 0.46), (2.95, 2.0, 0.5), (-1.3, 0.62, 0.36), (2.2, 2.2, 0.42),
                                   (0.5, 2.1, 0.32), (-0.2, 0.9, 0.34)), rng, mats=("tall_0", "tall_1"))
    bl.grass(m, d, "herbe", ((-2.4, 1.3), (-1.7, 1.25), (-0.8, 1.5), (0.3, 1.45), (1.2, 2.0), (2.6, 2.3), (-2.2, -0.7),
                             (-0.2, -0.7), (1.0, -0.75), (2.4, 0.4), (3.0, 1.0)), rng)
    bl.tuft(m, d, "plante_seche", (-0.3, 0.0, 2.05), 0.38, rng, mat=("dry_0", "dry_1"))
    # ---- colliders
    m.collide((-2.44, 0.0, FZ0 - 0.05, -1.3, 3.3, FZ1 + 0.05))
    m.collide((-2.32, 3.3, FZ0 - 0.06, -1.24, 3.98, FZ1 + 0.06))
    m.collide((-1.32, 2.3, FZ0, -0.74, 3.28, FZ1))
    m.collide((-0.76, 0.0, FZ0 - 0.05, 0.3, 4.0, FZ1 + 0.05))
    m.collide((0.3, 0.0, FZ0, 0.8, 3.62, FZ1))
    m.collide((0.8, 0.0, FZ0, 1.2, 3.28, FZ1))
    m.collide((1.2, 0.0, FZ0, 1.9, 2.86, FZ1))
    for i, (x, t) in enumerate(zip(XS, TOPS)):
        for z in (ZB, ZF):
            m.collide((x - S / 2, 0.0, z - S / 2, x + S / 2, t, z + S / 2))
    m.collide((XS[0] - 0.06, L2, ZB - S / 2 - BT, XS[2] + 0.04, L2 + BH + 0.09, ZF + S / 2 + BT))
    m.collide((-2.78, 0.0, 0.5, -2.12, 0.62, 1.06))
    return m


def main():
    return bl.finish(build(), light=0, required=REQUIRED, variants=False, yaw=-16, pitch=12,
                     nogrow=("lisse", "poteau", "entretoise", "planche", "rail", "caisse"))


if __name__ == "__main__":
    main()
