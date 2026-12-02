"""bataille_tour_mobile (1.40.0, groupe H, 6 couleurs) : grande tour de siege mobile (case 6 de siege.png).

Haute tour a etages sur quatre roues a rayons cerclees de fer (essieux selon x : elle avance vers +z). De bas en
haut : chassis de grosses poutres (longerons, traverses, plancher bas sombre) ; CHARPENTE OUVERTE du bas aux
poteaux d'angle et intermediaires penches vers l'interieur (fruit), lisses aux bouts qui depassent, croix de
Saint-Andre et contre-fiches, platines de fer rivetees, cloisons interieures de planches sombres en retrait
(l'interieur reste dans l'ombre, comme la case 6) ; premier plancher (palier avant praticable, merlons d'angle,
parapets de planches) ; etage haut ferme de planches cloutees (fenetre sombre a encadrement sur le flanc droit) ;
ceinture haute en encorbellement (platines), plateforme haute crenelee (merlons) ; sur l'avant de la plateforme, la
PASSERELLE d'assaut (planches,
traverses et ferrures) dressee a la verticale entre deux poteaux, tenue par deux CHAINES. Banniere de la couleur
(epees croisees, galon d'or, bas dechire) pendue a une hampe sur deux potences, sur le flanc droit vers l'arriere.
Echelle de siege appuyee au flanc droit (vers l'avant) jusqu'au premier plancher. Au pied : caisse, herbes, terre.
~4.6 x 7.4 x 4.6 blocs (passerelle levee comprise ; abaissee, elle avance de 1.2 bloc a 6 blocs de haut).

Vue de reference (case 6) = le flanc droit (+x). Os : roue_0..3 (pivot = moyeu), passerelle (pivot = charniere, au
bord avant de la plateforme haute), chaine_<k>_a (pivot = attache au poteau) et chaine_<k>_b (enfant de la passerelle,
pivot = piton de la passerelle) : chaque chaine = deux troncons rigides articules (elle pend en V quand la passerelle
est levee, elle se tend quand elle s'abat) ; wavez_0 (banniere) ; fx_impact_0 (point de chute du bout de la
passerelle, poussiere a l'impact).
Animations : `roues` (loop, 2 s, evenements wheel), `passerelle_ouvre` (hold, 2.5 s : de la verticale a
l'horizontale vers l'avant, les chaines suivent ; chain, creak, impact au point fx_impact_0), `passerelle_ferme`
(hold, 2.5 s : l'inverse, retour a la pose de repos ; chain, creak).
Colliders : chassis, poteaux, premier plancher et son parapet (breche a l'arrivee de l'echelle), etage haut (bloc
plein), plateforme haute ; LADDERS : l'echelle exterieure, du sol au premier plancher (+0.2) -> le palier avant du
premier plancher est praticable ; la plateforme haute et la passerelle sont DECORATIVES (pas d'acces, pas de
collision pour la passerelle, qui bouge).
    python3 tools/bataille/generate_bataille_tour_mobile.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_h as bh  # noqa: E402

P = bh.P
NAME = "bataille_tour_mobile"
REQUIRED = ("wavez_0", "roue_0", "roue_1", "roue_2", "roue_3", "passerelle", "chaine_0_a", "chaine_0_b",
            "chaine_1_a", "chaine_1_b", "fx_impact_0")
WR, RIM = 0.62, 0.26
SEG2 = (2 * WR * math.tan(math.radians(15)) + RIM * 0.9) / 2
REACH = math.hypot(WR + RIM / 2, SEG2)
WY = REACH + 0.004
PHASE = 30.0 - math.degrees(math.atan2(SEG2, WR + RIM / 2))
WX, WZ = 2.1, 1.35
YC = 1.3                        # dessus du chassis (pied de la charpente)
YD = 4.07                       # dessus du premier plancher
HB, HT = 1.72, 1.5              # demi-largeur de la charpente en YC et en YD (fruit)
BX, BZ0, BZ1 = 1.34, -1.68, 0.62   # etage haut : demi-largeur x, z arriere / avant
YB = 5.85                       # haut des murs de l'etage
YP = 6.07                       # dessus de la plateforme haute (charniere de la passerelle)
ZH = 0.92                       # charniere : bord avant de la plateforme
LB = 1.28                       # longueur de la passerelle
XCH = 0.89                      # plan des chaines (|x|)
ANCH = (7.28, 0.86)             # attache des chaines au poteau (y, z)
EYE0 = (7.24, 0.97)             # piton de la passerelle levee (y, z)
LADDER_FOOT = (2.75, 0.0, 1.0)
LADDER_TOP = (1.95, 4.4, 1.0)
LADDER_Z = 1.0


def hfr(y):
    return HB + (HT - HB) * (y - YC) / (YD - YC)


def hubs():
    return [((sx * WX, WY, sz * WZ), sx) for sx in (1, -1) for sz in (1, -1)]


# ---------------------------------------------------------------- cinematique passerelle + chaines (repere y-z)
def rot_yz(v, a):
    """Rotation de +a degres autour de +x du vecteur v = (y, z)."""
    a = math.radians(a)
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def phi(v):
    return math.degrees(math.atan2(v[1], v[0]))


H2 = np.array([YP, ZH])
P2 = np.array(ANCH)
T02 = np.array(EYE0)
T_OPEN = H2 + rot_yz(T02 - H2, 90.0)
SEG_A = SEG_B = (np.linalg.norm(P2 - T_OPEN) + 0.03) / 2


def knee(T, prev=None):
    """Genou de la chaine (deux troncons SEG_A, SEG_B) entre l'attache P2 et le piton T : la solution qui pend
    (la plus basse), ou la plus proche de la precedente."""
    d = T - P2
    L = float(np.linalg.norm(d))
    a = (SEG_A ** 2 - SEG_B ** 2 + L ** 2) / (2 * L)
    h = math.sqrt(max(0.0, SEG_A ** 2 - a ** 2))
    base = P2 + d / L * a
    nrm = np.array([-d[1], d[0]]) / L
    sols = [base + nrm * h, base - nrm * h]
    if prev is None:
        return min(sols, key=lambda k: k[0])
    return min(sols, key=lambda k: np.linalg.norm(k - prev))


K02 = knee(T02)


def bridge_angle(name, t):
    if name == "passerelle_ouvre":
        if t <= 2.25:
            u = t / 2.25
            return 90.0 * (u ** 2 * (3 - 2 * u)) * 0.35 + 90.0 * (u ** 2) * 0.65
        return 90.0 - 5.0 * math.sin(math.pi * (t - 2.25) / 0.25)
    u = min(1.0, t / 2.4)
    return 90.0 * (1 - u ** 2 * (3 - 2 * u))


def chain_keys(name, times):
    """Images cles (convention Blockbench) de la passerelle et des troncons de chaine aux instants `times`."""
    kb, ka, kc = [], [], []
    prev = K02
    ua = ub = 0.0
    pa0, pb0 = phi(K02 - P2), phi(K02 - T02)
    last_a = last_b = None
    for t in times:
        th = bridge_angle(name, t)
        T = H2 + rot_yz(T02 - H2, th)
        K = knee(T, prev)
        prev = K
        al = phi(K - P2) - pa0
        be = phi(K - T) - pb0 - th
        if last_a is not None:
            al += 360.0 * round((last_a - al) / 360.0)
            be += 360.0 * round((last_b - be) / 360.0)
        last_a, last_b = al, be
        kb.append((t, (bh.rx_bb(th), 0, 0)))
        ka.append((t, (bh.rx_bb(al), 0, 0)))
        kc.append((t, (bh.rx_bb(be), 0, 0)))
    return kb, ka, kc


# ---------------------------------------------------------------- modele
def build(seed=0, lad=0.0, ms=0.36, wdx=0.0, lz=0.0):
    m = bh.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(6 + seed)
    tw = bh.wood_mat("twood", "x")
    tz = bh.wood_mat("twood", "z")
    tv = {"all": "twood_v", "+y": "wood_end", "-y": "wood_end"}
    # ---------------- roues et essieux
    for k, (c, sx) in enumerate(hubs()):
        c = (c[0] + sx * wdx, c[1], c[2])
        wb = m.moving("roue_%d" % k, pivot=c)
        bh.wheel(m, wb, "roue_%d" % k, c, WR, th=3.5 * P, rim=RIM, hub=0.21, R=bh._ry(90 * sx), phase=PHASE,
                 hub_in=0.25)
    for k, sz in enumerate((1, -1)):
        m.box(r, "essieu_%d" % k, -1.9, WY - 0.075, sz * WZ - 0.075, 1.9, WY + 0.075, sz * WZ + 0.075,
              {"all": "twood_h", "+x": "wood_end", "-x": "wood_end"}, ground=False)
    # ---------------- chassis : longerons, traverses (bouts qui depassent), plancher bas
    for k, sx in enumerate((1, -1)):
        m.box(r, "longeron_%d" % k, sx * 1.58, WY + 0.075, -2.12, sx * 1.84, YC - 0.14, 2.12, tz, ground=False)
    for k, z in enumerate((1.86, -1.86)):
        m.box(r, "traverse_%d" % k, -1.9, YC - 0.3, z - 0.14, 1.9, YC, z + 0.14, tw, ground=False)
        for j, sx in enumerate((1, -1)):
            if True:
                m.box(r, "platine_chassis_%d_%d" % (k, j), sx * 1.62 - 0.12, YC - 0.27, z + sx * 0 + (0.14 if z > 0 else -0.19),
                      sx * 1.62 + 0.12, YC - 0.03, z + (0.19 if z > 0 else -0.14), "bracket", ground=False)
    m.box(r, "plancher_bas", -1.86, YC - 0.14, -1.8, 1.86, YC - 0.04, 1.8, {"all": "dplank_h"}, ground=False)
    # ---------------- charpente ouverte du bas : poteaux penches (fruit), lisses, croix, contre-fiches
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        a = np.array([sx * HB, YC - 0.02, sz * HB])
        b = np.array([sx * HT, YD + 0.25, sz * HT])
        b = b + (b - a) / np.linalg.norm(b - a) * 0.0
        bh.rbeam(m, r, "poteau_%d" % k, a, b, 0.3, mat=tv)
    for face in ("+x", "-x", "+z", "-z"):
        f = face.replace("+", "p").replace("-", "m")
        for j, s_ in enumerate((-ms, ms)):
            a = bh.wall_point(face, YC - 0.02, HB, s_ * HB)
            b = bh.wall_point(face, YD - 0.1, HT, s_ * HT)
            bh.rbeam(m, r, "montant_%s_%d" % (f, j), a, b, 0.22, mat=tv)
    for lvl, (y0, y1) in enumerate(((2.45, 2.72), (YD - 0.3, YD + 0.0))):
        h = hfr((y0 + y1) / 2) + 0.13
        e = h + (0.34 if lvl == 0 else 0.2)
        m.box(r, "lisse%d_av" % lvl, -e, y0, h - 0.02, e, y1, h + 0.22, tw, ground=False)
        m.box(r, "lisse%d_ar" % lvl, -e, y0, -h - 0.22, e, y1, -h + 0.02, tw, ground=False)
        m.box(r, "lisse%d_d" % lvl, h - 0.02, y0 + 0.03, -e, h + 0.22, y1 + 0.03, e, tz, ground=False)
        m.box(r, "lisse%d_g" % lvl, -h - 0.22, y0 + 0.03, -e, -h + 0.02, y1 + 0.03, e, tz, ground=False)
        for j, s_ in enumerate((-1, 1)):
            for q_, sp in enumerate((s_ * (h - 0.13), s_ * ms * (h - 0.13))):
                m.box(r, "platine%d_d_%d%d" % (lvl, j, q_), h + 0.2, y0 + 0.06, sp - 0.11, h + 0.25, y1 - 0.0, sp + 0.11,
                      "bracket", ground=False)
                m.box(r, "platine%d_av_%d%d" % (lvl, j, q_), sp - 0.11, y0 + 0.03, h + 0.2, sp + 0.11, y1 - 0.03, h + 0.25,
                      "bracket", ground=False)
    for face in ("+x", "-x", "+z", "-z"):
        f = face.replace("+", "p").replace("-", "m")
        # croix de Saint-Andre dans la travee du milieu (etage bas), deux pieces decalees en profondeur
        for j, (s0, s1, off) in enumerate(((-0.33, 0.33, 0.0), (0.33, -0.33, 0.09))):
            a = bh.wall_point(face, YC + 0.05, hfr(YC + 0.05), s0 * hfr(YC + 0.05), off=0.02 + off)
            b = bh.wall_point(face, 2.45, hfr(2.45), s1 * hfr(2.45), off=0.02 + off)
            bh.rbeam(m, dt, "croix_%s_%d" % (f, j), a, b, 0.13, mat="twood_v")
        # contre-fiches dans les travees laterales (etage haut)
        for j, (s0, s1) in enumerate(((-0.95, -0.42), (0.95, 0.42))):
            a = bh.wall_point(face, 2.75, hfr(2.75), s0 * hfr(2.75), off=0.03)
            b = bh.wall_point(face, YD - 0.32, hfr(YD - 0.32), s1 * hfr(YD - 0.32), off=0.03)
            bh.rbeam(m, dt, "fiche_%s_%d" % (f, j), a, b, 0.13, mat="twood_v")
    # cloisons interieures de planches sombres en retrait de la charpente (l'interieur dans l'ombre, comme la
    # case 6 : les travees ouvertes montrent des planches sombres, jamais le jour a travers la tour)
    for face in ("+x", "-x", "+z", "-z"):
        f = face.replace("+", "p").replace("-", "m")
        bh.plank_wall(m, r, "cloison_%s" % f, face, YC - 0.06, YD - 0.1, hfr(YC - 0.06) - 0.3, hfr(YD - 0.1) - 0.3, 9,
                      mat="dplank_v", inner="dplank_v", seed=seed, lat0=-1.27, lat1=1.27)
    # ---------------- premier plancher, palier avant : merlons d'angle, garde-corps
    nb = 9
    for k in range(nb):
        z0 = -HT - 0.08 + (2 * HT + 0.16) * k / nb
        z1 = -HT - 0.08 + (2 * HT + 0.16) * (k + 1) / nb + (0.04 if k < nb - 1 else 0.0)
        yy = YD if k % 2 == 0 else YD + 0.025
        m.box(r, "plancher1_%d" % k, -HT - 0.08, yy - 0.11, z0, HT + 0.08, yy, z1, {"all": "plank_v", "+y": "plank_h"},
              ground=False)
    he = hfr(YD) + 0.35
    for k, (x0, x1, z0, z1) in enumerate(((1.36, he - 0.02, 1.36, he - 0.02), (-he + 0.02, -1.36, 1.36, he - 0.02))):
        m.box(r, "merlon1_%d" % k, x0, YD + 0.03, z0, x1, YD + 0.62, z1, {"all": "twood_v", "+y": "wood_end"}, ground=False)
    m.box(r, "parapet_av", -1.42, YD - 0.03, 1.5, 1.42, YD + 0.5, 1.62, {"all": "plank_v", "+y": "twood_h"}, ground=False)
    m.box(r, "parapet_g", -1.62, YD - 0.03, BZ1 - 0.02, -1.5, YD + 0.47, 1.42, {"all": "plank_v", "+y": "twood_h"},
          ground=False)
    m.box(r, "garde_d", 1.5, YD + 0.42, BZ1 - 0.02, 1.64, YD + 0.56, 0.68, tz, ground=False)
    for k, (x, z) in enumerate(((1.57, BZ1 + 0.02),)):
        m.box(r, "balustre_%d" % k, x - 0.05, YD + 0.03, z - 0.05, x + 0.05, YD + 0.42, z + 0.05, tv, ground=False)
    # ---------------- etage haut : planches cloutees (alignees), poteaux d'angle, fenetre sombre (flanc droit)
    for face, (ax, sg, a0, a1, h) in (("+x", (0, 1, BZ0, BZ1, BX)), ("-x", (0, -1, BZ0, BZ1, BX)),
                                      ("+z", (2, 1, -BX, BX, BZ1)), ("-z", (2, -1, -BX, BX, -BZ0))):
        n = int(round((a1 - a0) / 0.29))
        f = face.replace("+", "p").replace("-", "m")
        for i in range(n):
            off = (P / 2) * (i % 2)
            a = a0 + (a1 - a0) * i / n
            b = a0 + (a1 - a0) * (i + 1) / n + (0.03 if i < n - 1 else 0.0)
            pieces = [(YD - 0.02, YB + 0.02)]
            if face == "+x" and i in (3, 4):
                pieces = [(YD - 0.02, 4.95), (5.7, YB + 0.02)]
            for q_, (y0, y1) in enumerate(pieces):
                t0, t1 = h + off, h + 0.085 + off
                if ax == 0:
                    lo, hi = ((t0, y0, a) if sg > 0 else (-t1, y0, a)), ((t1, y1, b) if sg > 0 else (-t0, y1, b))
                else:
                    lo, hi = ((a, y0, t0) if sg > 0 else (a, y0, -t1)), ((b, y1, t1) if sg > 0 else (b, y1, -t0))
                inner = {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}[face]
                faces = {"all": "plank_v", face: bh.plank_face(rng.randrange(12), y1 - y0, "plank_v", rng.randrange(0, 30)),
                         inner: "dplank_v", "+y": "wood_end", "-y": "wood_end"}
                m.box(r, "mur_%s_%d%s" % (f, i, "abc"[q_]), *lo, *hi, faces, ground=False)
    # fenetre : fond sombre, encadrement
    zw0, zw1 = BZ0 + (BZ1 - BZ0) * 3 / 8, BZ0 + (BZ1 - BZ0) * 5 / 8
    m.box(r, "fenetre_fond", BX - 0.3, 4.9, zw0 - 0.02, BX - 0.2, 5.75, zw1 + 0.02, "void", ground=False)
    m.box(r, "fenetre_appui", BX - 0.02, 4.86, zw0 - 0.1, BX + 0.17, 4.98, zw1 + 0.1, tz, ground=False)
    m.box(r, "fenetre_linteau", BX - 0.02, 5.68, zw0 - 0.1, BX + 0.17, 5.8, zw1 + 0.1, tz, ground=False)
    for k, z in enumerate((zw0 - 0.04, zw1 + 0.04)):
        m.box(r, "fenetre_jambage_%d" % k, BX - 0.21, 4.98, z - 0.06, BX + 0.15, 5.68, z + 0.06, tv, ground=False)
    for k, (sx, z) in enumerate(((1, BZ1), (-1, BZ1), (1, BZ0), (-1, BZ0))):
        top = 7.42 if z > 0 else 6.98
        x0, x1 = sorted((sx * (BX - 0.16), sx * (BX + 0.14)))
        z0, z1 = (z - 0.14, z + 0.16) if z > 0 else (z - 0.16, z + 0.14)
        m.box(r, "poteau_haut_%d" % k, x0, YD - 0.02, z0, x1, top, z1, tv, ground=False)
    # ---------------- ceinture haute en encorbellement, platines, plateforme haute, merlons
    yb0, yb1 = 5.75, YP
    ox = BX + 0.3
    m.box(r, "bande_av", -ox, yb0, BZ1 + 0.02, ox, yb1, ZH, dict(tw, **{"+y": "twood_h"}), ground=False)
    m.box(r, "bande_ar", -ox, yb0, BZ0 - 0.3, ox, yb1, BZ0 - 0.0, tw, ground=False)
    m.box(r, "bande_d", BX + 0.02, yb0 + 0.03, BZ0 - 0.28, ox + 0.02, yb1 + 0.03, ZH - 0.02, tz, ground=False)
    m.box(r, "bande_g", -ox - 0.02, yb0 + 0.03, BZ0 - 0.28, -BX - 0.02, yb1 + 0.03, ZH - 0.02, tz, ground=False)
    for k, z in enumerate((BZ0 + 0.25, -0.5, 0.45)):
        m.box(r, "platine_bande_d_%d" % k, ox, yb0 + 0.07, z - 0.12, ox + 0.06, yb1 - 0.02, z + 0.12, "bracket",
              ground=False)
    for k, x in enumerate((-0.9, 0.0, 0.9)):
        m.box(r, "platine_bande_ar_%d" % k, x - 0.12, yb0 + 0.04, BZ0 - 0.35, x + 0.12, yb1 - 0.05, BZ0 - 0.29,
              "bracket", ground=False)
    nb = 8
    for k in range(nb):
        x0 = -BX + 2 * BX * k / nb
        x1 = -BX + 2 * BX * (k + 1) / nb + (0.04 if k < nb - 1 else 0.0)
        yy = YP - 0.02 if k % 2 == 0 else YP - 0.045
        m.box(r, "plancher_haut_%d" % k, x0, yy - 0.1, BZ0 + 0.01, x1, yy, BZ1 + 0.01, {"all": "plank_h", "+y": "plank_v"},
              ground=False)
    for k, (x0, x1, z0, z1, hh) in enumerate((
            (BX - 0.12, ox - 0.02, -1.25, -0.85, 0.82), (BX - 0.12, ox - 0.02, -0.3, 0.1, 0.74),
            (-ox + 0.02, -BX + 0.12, -1.25, -0.85, 0.82), (-ox + 0.02, -BX + 0.12, -0.3, 0.1, 0.74),
            (-0.82, -0.42, BZ0 - 0.28, BZ0 + 0.0, 0.8), (0.0, 0.4, BZ0 - 0.28, BZ0 + 0.0, 0.74),
            (BX - 0.12, ox - 0.02, 0.38, 0.62, 0.66), (-ox + 0.02, -BX + 0.12, 0.38, 0.62, 0.66))):
        m.box(r, "merlon_%d" % k, x0, YP + 0.035, z0, x1, YP + hh, z1, {"all": "twood_v", "+y": "wood_end"}, ground=False)
    # anneaux d'attache des chaines (poteaux avant), charnieres
    for k, sx in enumerate((1, -1)):
        x0, x1 = sorted((sx * (BX - 0.16), sx * (BX - 0.26)))
        m.box(r, "anneau_%d" % k, x0, ANCH[0] - 0.06, ANCH[1] - 0.05, x1, ANCH[0] + 0.06, ANCH[1] + 0.05, "iron",
              ground=False)
        m.box(r, "attache_%d" % k, min(sx * XCH, sx * (BX - 0.2)) - 0.0, ANCH[0] - 0.03, ANCH[1] - 0.025,
              max(sx * XCH, sx * (BX - 0.2)), ANCH[0] + 0.03, ANCH[1] + 0.025, "iron", ground=False)
        m.box(r, "gond_%d" % k, sx * 0.45 - 0.11, YP - 0.08, ZH - 0.06, sx * 0.45 + 0.11, YP + 0.01, ZH + 0.03, "iron",
              ground=False)
    # ---------------- passerelle (levee) : planches, traverses, ferrures, pitons ; os pivotant sur la charniere
    pb = m.moving("passerelle", pivot=(0.0, YP, ZH))
    npl = 5
    for k in range(npl):
        x0 = -0.75 + 1.5 * k / npl
        x1 = -0.75 + 1.5 * (k + 1) / npl + (0.04 if k < npl - 1 else 0.0)
        off = 0.02 * (k % 2)
        m.box(pb, "passerelle_planche_%d" % k, x0, YP - 0.025 * (k % 2), ZH + off, x1, YP + LB - 0.03 * (k % 2),
              ZH + 0.1 + off,
              {"all": "plank_v", "+z": bh.plank_face(rng.randrange(12), LB, "plank_v", 8), "-z": bh.plank_face(k + 3, LB, "plank_v", 20),
               "+y": "wood_end", "-y": "wood_end"}, ground=False)
    for k, y in enumerate((YP + 0.3, YP + 1.0)):
        m.box(pb, "passerelle_traverse_%d" % k, -0.78, y - 0.08, ZH + 0.12, 0.78, y + 0.08, ZH + 0.22, tw, ground=False)
        m.box(pb, "passerelle_ferrure_%d" % k, -0.62, y - 0.045, ZH + 0.22, -0.32, y + 0.045, ZH + 0.25, "bracket",
              ground=False)
        m.box(pb, "passerelle_ferrure_%d_b" % k, 0.32, y - 0.045, ZH + 0.22, 0.62, y + 0.045, ZH + 0.25, "bracket",
              ground=False)
    for k, sx in enumerate((1, -1)):
        x0, x1 = sorted((sx * 0.72, sx * (XCH + 0.03)))
        m.box(pb, "passerelle_piton_%d" % k, x0, EYE0[0] - 0.04, EYE0[1] - 0.04, x1, EYE0[0] + 0.04, EYE0[1] + 0.04, "iron",
              ground=False)
    # ---------------- chaines : deux troncons rigides articules (A au poteau, B a la passerelle)
    for k, sx in enumerate((1, -1)):
        x = sx * XCH
        Pp = np.array([x, P2[0], P2[1]])
        Kp = np.array([x, K02[0], K02[1]])
        Tp = np.array([x, T02[0], T02[1]])
        ca = m.moving("chaine_%d_a" % k, pivot=tuple(Pp))
        bh.chain(m, ca, "chaine_%d_a" % k, Pp, Kp + (Kp - Pp) / np.linalg.norm(Kp - Pp) * 0.04)
        cb = m.moving("chaine_%d_b" % k, parent=pb, pivot=tuple(Tp))
        bh.chain(m, cb, "chaine_%d_b" % k, Tp, Kp, roll=45.0)
    m.fx("fx_impact_0", (0.0, YP, ZH + LB))
    # ---------------- faisceau de lances (angle arriere droit de la plateforme)
    for k, (bx, bz, tx, tz_) in enumerate(()):
        a = np.array([bx, YP + 0.01, bz])
        b = np.array([tx, YP + 0.62 + 0.06 * k, tz_])
        bh.rbeam(m, r, "lance_%d" % k, a, b, 0.055, mat="wood_v")
        d = (b - a) / np.linalg.norm(b - a)
        R = bh.axis_frame(d)
        m.rbox(r, "lance_%d_fer" % k, b + d * 0.08, (0.1, 0.16, 0.035), "iron", R)
        m.rbox(r, "lance_%d_pointe" % k, b + d * 0.2, (0.05, 0.1, 0.03), "tip", R)
    # ---------------- echelle exterieure (flanc droit, vers l'avant), jusqu'au premier plancher
    bh.ladder(m, r, "echelle", np.array(LADDER_FOOT) + np.array([lad, 0, lz]), np.array(LADDER_TOP) + np.array([0, 0, lz]),
              (0, 0, 1.0), width=0.7,
              rail=0.13, rail_d=0.1, rung=0.085, step=0.38, first=0.3, wood="lwood", lash_every=3, extra=0.15)
    for k, dz in enumerate((-0.42, 0.42)):        # cales de pierre au pied de l'echelle
        bh.rock(m, r, "cale_%d" % k, (LADDER_FOOT[0] + lad + 0.1, LADDER_FOOT[2] + lz + dz), (0.2, 0.12, 0.17),
                yaw=20 - 40 * k)
    # ---------------- banniere : hampe sur deux potences (bande haute), flanc droit vers l'arriere
    ZBn, XBn, YBn = -0.85, 2.08, 5.95
    for k, z in enumerate((ZBn - 0.42, ZBn + 0.42)):
        m.box(r, "potence_%d" % k, ox + 0.0, YBn + 0.035, z - 0.045, XBn + 0.07, YBn + 0.125, z + 0.045,
              {"all": "twood_h", "+x": "wood_end"}, ground=False)
    m.box(r, "hampe", XBn - 0.035, YBn - 0.035, ZBn - 0.58, XBn + 0.035, YBn + 0.035, ZBn + 0.58,
          {"all": "twood_h", "+z": "gold", "-z": "gold"}, ground=False)
    wv = m.bone("wavez_0", pivot=(XBn, YBn, ZBn))
    m.plane(wv, "banniere", (XBn, YBn - 1.45, ZBn), (0.95, 2.9), "cut_banner_b", key="+x")
    # ---------------- caisse au pied, sol
    m.box(r, "caisse", 1.95, 0.0, 2.25, 2.5, 0.5, 2.8, {"all": "crate", "+y": "plank_h"})
    m.box(r, "caisse_couvercle", 1.92, 0.5, 2.22, 2.53, 0.56, 2.83, {"all": "twood_h", "+y": "plank_h"}, ground=False)
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((2.4, 0.4, 1.1, 2.8, "cut_patch_dirt", 0), (-2.3, -0.2, 1.0, 2.6, "cut_patch_moss", 5),
                                                  (0.2, 2.35, 2.6, 0.9, "cut_patch_moss", -6), (-0.3, -2.3, 2.4, 0.9, "cut_patch_dirt", 8))):
        bh.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034)[k % 2], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((2.5, -0.4, 0.15, 20), (1.6, 2.45, 0.12, -15), (-2.45, 0.5, 0.15, 35),
                                        (-1.0, 2.4, 0.12, 0), (1.1, -2.4, 0.14, -25), (-2.4, -2.25, 0.13, 10))):
        bh.rock(m, r, "caillou_%d" % k, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw)
    bh.tuft_ring(m, dt, "herbe", ((2.85, 0.3), (2.7, -1.0), (2.75, 2.2), (-2.6, 0.1), (-2.55, 1.9), (0.9, 2.5),
                                 (-1.5, 2.4), (0.4, -2.45), (-2.65, -1.5), (2.6, -2.05), (1.6, 2.9)), rng)
    # ---------------- colliders et echelle praticable
    m.collide((-1.92, 0.0, -2.0, 1.92, YC, 2.0))                    # chassis
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        x0, x1 = sorted((sx * 1.42, sx * 1.86))
        z0, z1 = sorted((sz * 1.42, sz * 1.86))
        m.collide((x0, YC, z0, x1, YD - 0.12, z1))                  # poteaux d'angle
    m.collide((-1.9, YD - 0.12, -1.9, 1.9, YD, 1.9))                # premier plancher
    m.collide((-1.9, YD, 1.5, 1.9, YD + 0.55, 1.9))                  # parapet avant
    m.collide((-1.9, YD, -1.9, -1.5, YD + 0.55, 1.5))                # parapet gauche
    m.collide((1.5, YD, -1.9, 1.9, YD + 0.55, 0.62))                 # parapet droit (breche z 0.62 -> 1.38)
    m.collide((1.5, YD, 1.38, 1.9, YD + 0.55, 1.5))
    m.collide((-1.9, YD, -1.9, 1.9, YD + 0.55, -1.5))                # parapet arriere
    m.collide((-BX - 0.16, YD, BZ0 - 0.16, BX + 0.16, YP, BZ1 + 0.16))   # etage haut (bloc plein)
    m.collide((-ox, YB, BZ0 - 0.3, ox, YP, ZH))                     # ceinture haute, plateforme
    m.ladder((1.9, 0.0, 0.62 + min(0.0, lz), 2.62, YD + 0.2, 1.38 + max(0.0, lz)))
    return m


def check_chains(model, name, t):
    """Les deux troncons de chaque chaine restent articules (genou commun) ; la passerelle finit horizontale (ouvre)
    ou levee (ferme) ; la charniere ne bouge pas."""
    if not name.startswith("passerelle"):
        return None
    hinge = np.array([0.0, YP, ZH])
    if np.linalg.norm(bh.pose_point(model, {name: t}, "passerelle", hinge) - hinge) > 1e-3:
        return "charniere deplacee"
    for k, sx in enumerate((1, -1)):
        kp = np.array([sx * XCH, K02[0], K02[1]])
        a = bh.pose_point(model, {name: t}, "chaine_%d_a" % k, kp)
        b = bh.pose_point(model, {name: t}, "chaine_%d_b" % k, kp)
        if np.linalg.norm(a - b) > 0.06:
            return "chaine %d disloquee (%.3f)" % (k, np.linalg.norm(a - b))
    tip = np.array([0.0, YP + LB, ZH])
    q = bh.pose_point(model, {name: 2.5}, "passerelle", tip)
    if name == "passerelle_ouvre" and (abs(q[1] - YP) > 0.02 or abs(q[2] - (ZH + LB)) > 0.02):
        return "pose finale non horizontale (%s)" % np.round(q, 3)
    if name == "passerelle_ferme" and np.linalg.norm(q - tip) > 0.02:
        return "pose finale differente du repos"
    return None


def add_anims(m):
    keys = [(t, (bh.rx_bb(360.0 * t / 2.0), 0, 0)) for t in (0.0, 0.5, 1.0, 1.5, 2.0)]
    m.anim("roues", "loop", 2.0, {"roue_%d" % k: {"rotation": keys} for k in range(4)},
           events=[(0.0, "wheel"), (1.0, "wheel")])
    for name, ev in (("passerelle_ouvre", [(0.0, "chain"), (0.15, "creak"), (1.2, "chain"), (2.25, "impact", "fx_impact_0")]),
                     ("passerelle_ferme", [(0.0, "chain"), (0.05, "creak"), (1.0, "chain"), (1.9, "chain"), (2.4, "creak")])):
        times = [round(0.1 * k, 2) for k in range(26)]
        if name == "passerelle_ouvre":
            times = sorted(set(times + [2.25, 2.3, 2.35, 2.45]))
        kb, ka, kc = chain_keys(name, times)
        tracks = {"passerelle": {"rotation": kb}}
        for k in range(2):
            tracks["chaine_%d_a" % k] = {"rotation": ka}
            tracks["chaine_%d_b" % k] = {"rotation": kc}
        m.anim(name, "hold", 2.5, tracks, events=ev)


VARIANTS = [dict(lz=-0.05), dict(lz=0.05), dict(lz=0.08, ms=0.39), dict(lz=-0.08, wdx=0.016), dict(lz=0.03, lad=0.02)]


def main():
    m, _v = bh.search(build, VARIANTS)
    add_anims(m)
    top_cam = bh._cam_at((0.0, 6.4, 1.2), 62, 18, 5.2, fov=34)
    wheel_cam = bh._cam_at((WX, WY + 0.1, WZ), 70, 12, 3.0, fov=34)
    return bh.finish(m, light=0, variant=True, required=REQUIRED, yaw=58, pitch=14, zoom=0.86, icon_yaw=55,
                     icon_pitch=18, max_cubes=600, checks=(bh.check_pivots("roue_", 4, 2.0, WR), check_chains),
                     frames=(("passerelle_ouvre", (0.0, 0.8, 1.4, 1.9, 2.25, 2.5), top_cam),
                             ("passerelle_ferme", (0.6, 1.3, 2.0), top_cam),
                             ("roues", (0.0, 0.25, 0.5), wheel_cam)))


if __name__ == "__main__":
    main()
