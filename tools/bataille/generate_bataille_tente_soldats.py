"""bataille_tente_soldats_<etat> (1.41.0, groupe N, 13 variantes) : tente des SOLDATS fonctionnelle (chambree),
etats intacte / endommagee / detruite (meme emprise).

Silhouette : GRANDE TENTE EN CLOCHE, large et basse (9,7 blocs de diametre, avant-toit a 2,6, sommet a 4,3) : toit a 18
fuseaux alternes couleur principale / secondaire au profil concave (doublure sombre), lambrequin festonne alterne,
parois droites a pans alternes (coutures, sangles, oeillets d'aeration, bas boueux), mat central a fleuron dore et
fanion ; AUVENT D'ENTREE releve sur deux perches (toile rayee, lambrequin dore, fanions), rideaux d'entree retrousses
contre la paroi, banniere de faction (emplacement de blason) ; huit haubans de corde jusqu'a des piquets.
Dedans (intacte) : charpente rayonnante (9 chevrons), SIX LITS DE CAMP rayonnants (lits utilisables, pieds vers le
mat ; couvertures de laine aux couleurs, paquetages), COFFRES PERSONNELS entre les tetes de lit (heaumes, laine
roulee), TROIS BANCS (sieges utilisables, deux places chacun), ratelier d'armes au fond (lances a fers aceres,
boucliers aux couleurs avec emplacement de blason), faisceau de lances autour du mat sur une croix d'appui, trois
lanternes pendues aux chevrons (sway_ + flicker_ + lumiere), paille sous les lits ; allee circulaire >= 2 blocs.
Endommagee : toile trouee (alpha), fuseaux et pans arraches, auvent a moitie effondre (perche cassee), deux lits
et un banc renverses, ratelier abattu, coffre renverse, boucliers a terre, une lanterne tombee.
Detruite : cloche EFFONDREE sur le mat brise (moignon), toile drapee jusqu'au sol, fuseaux arraches, parois a terre,
auvent abattu, debris, lit renverse, coffre eventre, armes, boucliers et heaumes abandonnes, une lanterne allumee au sol.
Os : wave_0 / wave_1 (fanion du mat), wave_2 (banniere), wave_3..6 (fanions de l'auvent), sway_0..2 (lanternes) +
flicker_0..2, fx_flame_*. Collisions : mat et faisceau, perches, lits (par troncons), coffres, bancs, ratelier.
    python3 tools/bataille/generate_bataille_tente_soldats.py [intacte|endommagee|detruite]
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_n as bn  # noqa: E402

P = bn.P
BASE = "bataille_tente_soldats"
C = (0.0, 0.0)
N = 18
PH = math.radians(70.0)          # sommets a 70 + 20 k degres : la porte = cotes 0 et 1 (70..110, face +z)
RW = 4.72                        # parois (sommets du polygone)
R2, Y2 = 4.85, 2.66              # avant-toit (hauteur libre >= 2.6 sous l'avant-toit de la porte)
R1, Y1 = 2.425, 3.68
APEX = 4.36
POLE_H = 4.95
DOOR_SIDES = (0, 1)
BEDS = (135.0, 180.0, 225.0, 315.0, 3.0, 45.0)
CHESTS = (157.5, 202.5, 247.5, 292.5, 337.5, 22.5)
BENCHES = (157.5, 337.5, 22.5)
BED_R, BED_L = 3.6, 1.85
LAMP_ANG = (150.0, 270.0, 30.0)
ST = {"intacte": "i", "endommagee": "e", "detruite": "x"}


def vert(k, r=RW, y=0.0):
    a = PH + 2 * math.pi * k / N
    return np.array([r * math.cos(a), y, r * math.sin(a)])


def polar(a, r):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def align_y(dv):
    """Rotation dont la colonne y vaut la direction dv (Rodrigues)."""
    dv = np.array(dv, float)
    dv /= np.linalg.norm(dv)
    ax = np.cross([0.0, 1.0, 0.0], dv)
    s = np.linalg.norm(ax)
    if s < 1e-9:
        return np.eye(3)
    ax /= s
    c = dv[1]
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + K * s + K @ K * (1 - c)


def wall_side(m, bone, name, k, mat, y0=0.02, y1=Y2 - 0.02, tilt=None):
    """Pan de paroi du cote k (dehors + dedans dans l'ombre)."""
    a, b = vert(k), vert(k + 1)
    u = b - a
    L = float(np.linalg.norm(u))
    R = bn.basis(u, (0, 1, 0))
    nrm = R[:, 2] if np.dot(R[:, 2], (a + b) / 2) > 0 else -R[:, 2]
    mid = (a + b) / 2
    c = np.array([mid[0], (y0 + y1) / 2, mid[2]])
    if tilt is not None:                       # pan tombe : pivote vers l'exterieur autour de son bas
        R = bn.rot(**{"x": 0.0}) @ R
        Rt = align_y(np.array([0, 1.0, 0]) * math.cos(math.radians(tilt)) + nrm * math.sin(math.radians(tilt)))
        R = bn.basis(u, Rt[:, 1])
        c = np.array([mid[0], y0, mid[2]]) + Rt[:, 1] * (y1 - y0) / 2 + nrm * 0.02
    kind = "a" if k % 2 == 0 else "b"
    m.sprite(bone, name, tuple(c), L + 0.05, y1 - y0, R, "%s_%s" % (mat[0], kind) + mat[1])
    m.sprite(bone, name + "_dedans", tuple(c - nrm * 0.03), L + 0.05, y1 - y0, R, "%s_i%s" % (mat[0], kind) + mat[1])


def spear_lean(m, bone, name, base, top, L=None):
    base, top = np.array(base, float), np.array(top, float)
    dv = top - base
    L = L or float(np.linalg.norm(dv))
    fr = bn.Frame(tuple(base), align_y(dv))
    with m.prop(name):
        bn.spear(m, bone, name, tuple(base), L, frame=fr)


def build(state="intacte"):
    st = ST[state]
    m = bn.Model("%s_%s" % (BASE, state))
    r, d = m.root, m.detail
    rng = random.Random(1410 + len(state))
    # ------------------------------------------------------------------ toit, parois, mat, charpente
    if st in "ie":
        skip = (7, 8) if st == "e" else ()
        kinds = ("a_i", "b_i") if st == "i" else ("a_e", "b_e", "a_e2", "b_e2", "a_e", "b_e2")
        bn.cone_roof(m, r, "toit", C, APEX, R1, Y1, R2, Y2, n=N, phase=PH, kinds=kinds, skip=skip)
        val = [bn.ring_point(C, R2 + 0.03, Y2, PH + 2 * math.pi * k / N) for k in range(N)]
        edges = [k for k in range(N) if k not in DOOR_SIDES and k not in skip]
        bn.poly_valance(m, r, "lambrequin", val, 0.4, ("cut_val_a", "cut_val_b"), edges=edges)
        for k in range(N):
            if k in DOOR_SIDES:
                continue
            if st == "e" and k in (8,):
                continue
            if st == "e" and k == 12:
                wall_side(m, r, "paroi_%d" % k, k, ("cut_bwall", "_e"), y0=1.25)
                continue
            if st == "e" and k == 5:
                wall_side(m, r, "paroi_%d" % k, k, ("cut_bwall", "_e"), y0=0.03, y1=2.4, tilt=78.0)
                continue
            wall_side(m, r, "paroi_%d" % k, k, ("cut_bwall", "_" + ("e" if st == "e" else "i")))
        bn.post(m, r, "mat", 0.0, 0.0, POLE_H, w=0.22, finial="fleuron", collars=(2.3, 4.0))
        m.box(r, "mat_coiffe", -0.2, APEX - 0.08, -0.2, 0.2, APEX + 0.1, 0.2, {"all": "fabric", "+y": "gold"})
        bn.pennant(m, "fanion_mat", (0.1, POLE_H - 0.04, 0.0), 0, length=1.05, h=0.44)
        for j in range(0, N, 2):
            a = PH + 2 * math.pi * j / N
            p0 = np.array([0.13 * math.cos(a), 4.18, 0.13 * math.sin(a)])
            p1 = np.array([2.38 * math.cos(a), 3.56, 2.38 * math.sin(a)])
            p2 = np.array([4.74 * math.cos(a), 2.59, 4.74 * math.sin(a)])
            bn.rod(m, d, "chevron_%d" % j, p0, p1, w=0.075, mat="beam_h")
            bn.rod(m, d, "chevron_%d_bas" % j, p1, p2, w=0.075, mat="beam_h")
        # poteaux de porte, rideaux retrousses contre la paroi
        for k, side_k in ((0, 17), (2, 2)):
            v = vert(k)
            m.beam(r, "poteau_porte_%d" % k, v[0] - 0.07, 0.0, v[2] - 0.07, v[0] + 0.07, Y2 - 0.02, v[2] + 0.07)
            a, b = vert(side_k), vert(side_k + 1)
            u = (b - a) / np.linalg.norm(b - a)
            nrm = np.array([v[0], 0, v[2]]) / np.linalg.norm([v[0], v[2]])
            start = v
            sgn = 1.0 if k == 0 else -1.0                    # vers l'exterieur de la porte
            dirv = -u if k == 0 else u
            c = start + dirv * 0.45 + nrm * 0.06
            R = bn.basis(dirv * sgn, (0, 1, 0))
            m.sprite(r, "rideau_porte_%d" % k, (c[0], 1.28, c[2]), 0.9, 2.5, R, "cut_dcurtain_raye", flip=k == 0)
        # auvent d'entree
        zb, zf, yb, yf = 4.12, 6.05, 3.02, 2.74    # auvent : du toit (au-dessus de la porte) aux perches
        for sx in (-1, 1):
            broke = st == "e" and sx > 0
            if broke:
                bn.broken_pole(m, r, "perche_auvent_%d" % (sx > 0), sx * 1.7, zf, 1.2, w=0.11,
                               top_to=((sx * 1.85, 0.07, zf + 0.15), (sx * 2.6, 0.07, zf + 1.65)))
                continue
            bn.post(m, r, "perche_auvent_%d" % (sx > 0), sx * 1.7, zf, yf + 0.02, w=0.12, finial="fleuron", foot=False)
            bn.pennant(m, "fanion_auvent_%d" % (sx > 0), (sx * 1.7 + 0.07, yf + 0.42, zf), 3 + 2 * (sx > 0),
                       length=0.7, h=0.3)
            bn.guy(m, "hauban_auvent_%d" % (sx > 0), (sx * 1.7, yf - 0.02, zf), (sx * 2.55, 0.0, 7.0), stake_yaw=20 * sx)
        porch = "cut_porch_" + ("e" if st == "e" else "i")
        if st == "i":
            v = np.array([0.0, yb - yf, zb - zf])
            R = bn.basis((1, 0, 0), v)
            cc = np.array([0.0, (yb + yf) / 2 + 0.02, (zb + zf) / 2])
            nn = R[:, 2] if R[1, 2] > 0 else -R[:, 2]
            m.sprite(r, "auvent", tuple(cc), 3.6, float(np.linalg.norm(v)), R, porch)
            m.sprite(r, "auvent_dessous", tuple(cc - nn * 0.03), 3.6, float(np.linalg.norm(v)), R, porch + "_in")
            m.box(d, "barre_auvent", -1.7, yf - 0.08, zf - 0.04, 1.7, yf, zf + 0.04, {"all": "beam_h", "+x": "end",
                                                                                    "-x": "end"})
        else:
            # moitie gauche encore tendue, moitie droite effondree qui pend
            v = np.array([0.0, yb - yf, zb - zf])
            R = bn.basis((1, 0, 0), v)
            nn = R[:, 2] if R[1, 2] > 0 else -R[:, 2]
            cc = np.array([-0.9, (yb + yf) / 2, (zb + zf) / 2])
            m.sprite(r, "auvent", tuple(cc), 1.8, float(np.linalg.norm(v)), R, porch, sub=(0, 0, 0.5, 1))
            m.sprite(r, "auvent_dessous", tuple(cc - nn * 0.03), 1.8, float(np.linalg.norm(v)), R, porch + "_in",
                     sub=(0, 0, 0.5, 1))
            bn.hang_cloth(m, r, "auvent_pend", (1.75, yb, zb + 0.4), (0.02, yb, zb + 0.4), 1.7, porch,
                          down=(0.0, -0.9, 0.45), sub=(1.0, 0, 0.5, 1))
        # banniere de faction (perche gauche de l'auvent)
        if st == "i":
            m.box(r, "potence_banniere", -2.2, yf - 0.32, zf - 0.03, -1.66, yf - 0.26, zf + 0.03,
                  {"all": "beam_h", "+x": "end", "-x": "end"})
            bw = m.bone("wave_2", pivot=(-1.98, yf - 0.32, zf + 0.06))
            m.plane_xy(bw, "banniere", -2.31, yf - 0.32 - 1.04, -1.65, yf - 0.32, zf + 0.06, "cut_fbanner")
        else:
            bw = m.bone("wave_2", pivot=(-1.98, yf - 0.32, zf + 0.06))
            m.box(r, "potence_banniere", -2.2, yf - 0.32, zf - 0.03, -1.66, yf - 0.26, zf + 0.03,
                  {"all": "beam_h", "+x": "end", "-x": "end"})
            m.plane_xy(bw, "banniere", -2.31, yf - 0.32 - 0.8, -1.65, yf - 0.32, zf + 0.06, "cut_fbanner",
                       sub=(0, 0, 1, 0.77))
        # haubans de l'avant-toit
        for k in (3, 5, 7, 9, 11, 13, 15, 17):
            if st == "e" and k == 7:
                continue
            p = vert(k, R2 - 0.02, Y2 - 0.02)
            q = vert(k, 5.95)
            bn.guy(m, "hauban_%d" % k, tuple(p), tuple(q), stake_yaw=13 * k)
    else:
        # ---------------------------------------------------------- DETRUITE : cloche effondree sur le mat brise
        bn.cone_roof(m, r, "toit", (0.1, 0.12), 1.9, 2.45, 1.0, 4.9, 0.1, n=N, phase=PH + 0.08,
                     kinds=("a_x", "b_x2", "a_x3", "b_x", "a_x2", "b_x3"), skip=(4, 11, 12))
        bn.broken_pole(m, r, "mat", 0.1, 0.12, 1.78, w=0.22)
        bn.rod(m, r, "mat_haut", (-0.25, 0.13, 4.6), (-0.6, 0.2, 7.6), w=0.2, mat="beam_v")
        m.box(d, "fleuron_tombe", -0.68, 0.0, 7.6, -0.5, 0.18, 7.78, "gold", rot=bn.rot(y=20))
        for k, (ang, tilt) in enumerate(((95.0, 84.0), (215.0, 80.0), (300.0, 86.0), (20.0, 82.0))):
            a = math.radians(ang)
            u = np.array([-math.sin(a), 0.0, math.cos(a)])
            nrm = np.array([math.cos(a), 0, math.sin(a)])
            Rt = align_y(np.array([0, 1.0, 0]) * math.cos(math.radians(tilt)) + nrm * math.sin(math.radians(tilt)))
            R = bn.basis(u, Rt[:, 1])
            c = nrm * 5.0 + Rt[:, 1] * 0.8 + np.array([0, 0.06, 0])
            m.sprite(r, "paroi_tombee_%d" % k, tuple(c), 1.7, 1.6, R, "cut_bwall_%s_e" % ("a" if k % 2 else "b"))
        for k, (x, z, a, h) in enumerate(((-1.75, 6.0, 30, 0.95), (1.7, 6.05, -20, 0.6))):
            bn.broken_pole(m, r, "perche_auvent_%d" % k, x, z, h, w=0.11)
            m.collide((x - 0.07, 0.0, z - 0.07, x + 0.07, h, z + 0.07))
        R = bn.basis((1, 0, 0), (0, 0.12, -1))
        m.sprite(r, "auvent_tombe", (0.0, 0.13, 6.5), 3.6, 1.55, R, "cut_porch_e")
        bw = m.bone("wave_2", pivot=(-1.75, 0.95, 6.06))
        m.plane_xy(bw, "banniere", -2.05, 0.15, -1.45, 0.95, 6.06, "cut_fbanner", sub=(0, 0, 1, 0.8))
        for k in (3, 9, 15):
            q = vert(k, 5.95)
            bn.stake(m, d, "piquet_%d" % k, q[0], q[2], yaw=13 * k)
            p = vert(k, 5.0, 0.12)
            bn.rope_line(m, d, "corde_lache_%d" % k, tuple(q + np.array([0, 0.13, 0])), tuple(p), th=1.5 * P, n=2)
    # ------------------------------------------------------------------ lanternes
    if st == "i":
        for k, a in enumerate(LAMP_ANG):
            x, z = polar(a, 1.75)
            bn.lantern(m, r, "lanterne_%d" % k, (x, 3.7, z), k, scale=1.15, hang=True, chain=0.08)
    elif st == "e":
        for k, a in enumerate((LAMP_ANG[0], LAMP_ANG[2])):
            x, z = polar(a, 1.75)
            bn.lantern(m, r, "lanterne_%d" % k, (x, 3.7, z), k, scale=1.15, hang=True, chain=0.08)
        bn.lantern_down(m, r, "lanterne_tombee", (0.9, 0.0, -1.55), ang=60)
    else:
        bn.lantern(m, r, "lanterne_sol", (2.3, 0.0, 5.2), 0, scale=1.1)
    # ------------------------------------------------------------------ lits, coffres, bancs
    if st != "x":
        for k, a in enumerate(BEDS):
            cx, cz = polar(a, BED_R)
            over = st == "e" and k in (1, 3)
            fr, top = bn.cot(m, r, "lit_%d" % k, (cx, cz), a, L=BED_L, overturned=over, side=1 if k == 1 else -1)
            if over:
                bn.prop_collide(m, "lit_%d" % k, shrink=0.1)
            else:
                bn.collide_rot(m, (cx, cz), a, BED_L + 0.06, 0.86, 0.55, n=3)
                m.bed(top, bn.mc_yaw(math.cos(math.radians(a)), math.sin(math.radians(a))))
                # paquetage roule a la tete
                hx, hz = polar(a, BED_R + BED_L / 2 - 0.55)
                if k % 2 == 0:
                    with m.prop("paquetage_%d" % k):
                        m.box(d, "paquetage_%d" % k, hx - 0.09, top[1] + 0.08, hz - 0.3, hx + 0.09, top[1] + 0.26,
                              hz + 0.3, {"all": "wool", "+x": "end", "-x": "end"},
                              rot=bn.rot(y=-a + 90.0))
            sx, sz = polar(a, BED_R)
            bn.patch(m, r, "paille_%d" % k, (sx, sz), 1.9, 1.9, y=0.055, mat="cut_patch_straw", flip=bool(k % 2))
        for k, a in enumerate(CHESTS):
            cx, cz = polar(a, 4.24)
            ar = math.radians(a)
            yaw = math.degrees(math.atan2(-math.cos(ar), -math.sin(ar)))
            tipped = st == "e" and k == 3
            if tipped:
                with m.prop("coffre_%d" % k):
                    m.box(r, "coffre_%d" % k, cx - 0.35, 0.0, cz - 0.21, cx + 0.35, 0.42, cz + 0.21,
                          {"all": "crate_side", "+y": "chest_front", "-y": "chest_top", "+z": "chest_front"},
                          rot=bn.rot(y=yaw) @ bn.rot(x=92))
                    m.box(r, "coffre_%d_couvercle" % k, cx - 0.62, 0.0, cz + 0.2, cx - 0.0, 0.08, cz + 0.6,
                          {"all": "iron_s", "+y": "chest_top"}, rot=bn.rot(y=yaw + 25))
                m.collide((cx - 0.4, 0.0, cz - 0.4, cx + 0.4, 0.45, cz + 0.4))
                continue
            bn.chest(m, r, "coffre_%d" % k, (cx, cz), w=0.7, h=0.42, d=0.42, yaw=yaw)
            bn.collide_rot(m, (cx, cz), a + 90.0, 0.74, 0.46, 0.52, n=1)
            if k in (0, 2, 4):
                with m.prop("heaume_%d" % k):
                    bn.helmet(m, d, "heaume_%d" % k, (cx, 0.52, cz), 0.15, 0.22)
        for k, a in enumerate(BENCHES):
            cx, cz = polar(a, 3.2)
            over = st == "e" and k == 1
            seats = bn.bench(m, r, "banc_%d" % k, (cx, cz), a, L=1.0, overturned=over)
            if over:
                bn.prop_collide(m, "banc_%d" % k, shrink=0.05)
                continue
            bn.collide_rot(m, (cx, cz), a, 1.02, 0.34, 0.46, n=2)
            t = (-math.sin(math.radians(a)), math.cos(math.radians(a)))
            for sp in seats:
                m.seat(sp, bn.mc_yaw(t[0], t[1]))
        # ratelier d'armes au fond, lances, boucliers
        zr = -4.02
        if st == "i":
            bn.rack(m, r, "ratelier", -1.0, 1.0, zr, h=1.25, bars=(1.1,))
            for j, x in enumerate((-0.72, -0.36, 0.0, 0.36, 0.72)):
                spear_lean(m, d, "lance_%d" % j, (x, 0.03, zr + 0.2), (x + 0.05 * (j - 2), 2.25, zr - 0.18))
            for j, (x, rz) in enumerate(((-1.25, 6), (1.25, -6))):
                fr = bn.Frame((x, 0.0, zr + 0.25), bn.rot(x=-12, z=rz, y=-8 * (1 if x > 0 else -1)))
                with m.prop("bouclier_%d" % j):
                    bn.shield(m, r, "bouclier_%d" % j, (x, 0.07, zr + 0.25), 0.62, 0.86, frame=fr)
            fr = bn.Frame((0.0, 0.5, zr - 0.02), bn.rot(x=-4))
            bn.shield(m, r, "bouclier_pendu", (0.0, 0.42, zr - 0.06), 0.56, 0.74, th=0.08, frame=fr)
            m.collide((-1.08, 0.0, zr - 0.33, 1.08, 1.25, zr + 0.32))
            m.collide((-1.6, 0.0, zr - 0.05, -0.95, 0.9, zr + 0.5))
            m.collide((0.95, 0.0, zr - 0.05, 1.6, 0.9, zr + 0.5))
        else:
            fr = bn.Frame((0.0, 0.1, zr + 0.4), bn.rot(x=86, y=8))
            with m.prop("ratelier_abattu"):
                for i_, x in enumerate((-1.0, 1.0)):
                    m.box(r, "ratelier_montant_%d" % i_, x - 0.06, 0.0, zr + 0.34, x + 0.06, 1.25, zr + 0.46,
                          "beam_v", frame=fr)
                m.box(r, "ratelier_traverse", -0.94, 1.1, zr + 0.35, 0.94, 1.19, zr + 0.45, "beam_h", frame=fr)
            m.collide((-1.2, 0.0, zr - 0.95, 1.2, 0.3, zr + 0.55))
            for j, (x, z, a) in enumerate(((-0.6, -2.4, 70), (0.7, -2.7, 110))):
                fr = bn.Frame((x, 0.115, z), bn.rot(z=90) @ bn.rot(x=a - 90))
                with m.prop("lance_%d" % j):
                    bn.spear(m, d, "lance_%d" % j, (x, 0.115, z), 2.1, frame=fr)
            for j, (x, z, a) in enumerate(((1.6, -1.2, 20), (-1.8, 0.6, -35))):
                fr = bn.Frame((x, 0.11, z), bn.rot(y=a) @ bn.rot(x=-88))
                with m.prop("bouclier_%d" % j):
                    bn.shield(m, r, "bouclier_%d" % j, (x, 0.11, z), 0.6, 0.82, frame=fr)
        # faisceau de lances autour du mat sur une croix d'appui
        m.box(r, "croix_appui_0", -0.52, 0.92, -0.05, 0.52, 1.0, 0.05, {"all": "beam_h", "+x": "end", "-x": "end"})
        m.box(r, "croix_appui_1", -0.05, 0.86, -0.52, 0.05, 0.92, 0.52, {"all": "beam_h", "+z": "end", "-z": "end"})
        nsp = 5 if st == "i" else 3
        for j in range(nsp):
            a = 25.0 + 360.0 / 5 * j
            bx, bz = polar(a, 0.46)
            tx, tz = polar(a, 0.15)
            spear_lean(m, d, "faisceau_%d" % j, (bx, 0.03, bz), (tx, 2.25, tz))
        m.collide((-0.52, 0.0, -0.52, 0.52, 1.0, 0.52))
        m.collide((-0.13, 0.0, -0.13, 0.13, POLE_H, 0.13))
        m.npc((0.0, 0.0, -3.2), 180.0, "soldat")
        m.npc((-1.35, 0.0, 1.35), 315.0, "soldat")
    # ------------------------------------------------------------------ DETRUITE : debris, materiel abandonne
    if st == "x":
        m.collide((0.0, 0.0, 0.0, 0.22, 1.78, 0.24))
        bn.cot(m, r, "lit_renverse", (-4.6, 2.1), 100.0, overturned=True, side=1)
        bn.prop_collide(m, "lit_renverse", shrink=0.1)
        with m.prop("lit_brise"):
            m.box(r, "lit_brise", 3.2, 0.0, -3.8, 5.0, 0.12, -3.0, {"all": "linen", "-y": None}, rot=bn.rot(y=-40))
            m.box(r, "lit_brise_long", 3.1, 0.12, -3.85, 5.05, 0.2, -3.77, "beam_h", rot=bn.rot(y=-40))
        bn.chest(m, r, "coffre_eventre", (3.7, 2.3), w=0.7, h=0.42, d=0.42, yaw=-120)
        m.collide((3.3, 0.0, 1.9, 4.1, 0.52, 2.7))
        m.box(r, "coffre_couvercle", 2.8, 0.0, 2.9, 3.4, 0.08, 3.35, {"all": "iron_s", "+y": "chest_top"},
              rot=bn.rot(y=35))
        with m.prop("banc_brise"):
            m.box(r, "banc_brise", -3.4, 0.0, -3.4, -2.2, 0.07, -3.1, {"all": "planks", "+x": "end", "-x": "end"},
                  rot=bn.rot(y=50, z=6))
        for j, (x, z, a) in enumerate(((1.0, 5.1, 30), (-3.6, 5.6, 0), (4.9, -0.4, 80))):
            fr = bn.Frame((x, 0.145, z), bn.rot(y=a) @ bn.rot(z=90))
            with m.prop("lance_%d" % j):
                bn.spear(m, d, "lance_%d" % j, (x, 0.145, z), 2.0, frame=fr)
        for j, (x, z, a) in enumerate(((2.6, 4.4, 15), (-3.6, -3.9, -40))):
            fr = bn.Frame((x, 0.11, z), bn.rot(y=a) @ bn.rot(x=-88))
            with m.prop("bouclier_%d" % j):
                bn.shield(m, r, "bouclier_%d" % j, (x, 0.11, z), 0.6, 0.82, frame=fr)
        for j, (x, z) in enumerate(((-1.4, 5.5), (4.6, 1.2))):
            fr = bn.Frame((x, 0.18, z), bn.rot(z=55, y=40 * j))
            with m.prop("heaume_%d" % j):
                bn.helmet(m, d, "heaume_%d" % j, (x, 0.18, z), 0.15, 0.22, frame=fr)
        with m.prop("paquetage"):
            m.box(d, "paquetage", 0.4, 0.0, 5.6, 1.0, 0.18, 5.8, {"all": "wool", "+x": "end", "-x": "end"},
                  rot=bn.rot(y=20))
        for j, (x, z, a) in enumerate(((-4.9, -1.6, 20), (1.8, -5.1, -15), (-0.9, 6.9, 70))):
            with m.prop("planche_%d" % j):
                m.box(d, "planche_%d" % j, x - 0.55, 0.0, z - 0.06, x + 0.55, 0.075, z + 0.06,
                      {"all": "planks", "+x": "end", "-x": "end"}, rot=bn.rot(y=a))
    # ------------------------------------------------------------------ dehors, sol
    bn.tonneau(m, r, "tonneau", (-2.75, 0.0, 5.35), r=0.3, h=0.8, lid=st != "x")
    m.collide((-3.06, 0.0, 5.04, -2.44, 0.8, 5.66))
    if st != "x":
        fr = bn.Frame((-2.32, 0.0, 5.55), bn.rot(x=-14, y=30))
        with m.prop("bouclier_dehors"):
            bn.shield(m, r, "bouclier_dehors", (-2.32, 0.03, 5.6), 0.58, 0.8, frame=fr)
    bn.patch(m, r, "sol_terre", (0.0, 0.0), 9.0, 9.0, y=0.025, mat="cut_patch_floor")
    bn.patch(m, r, "sol_seuil", (0.0, 5.4), 3.2, 1.6, y=0.045, mat="cut_patch_dirt", flip=True)
    for k, (x, z) in enumerate(((-5.4, 4.0), (5.3, -4.3), (-5.3, -4.9), (5.3, 4.9))):
        bn.patch(m, r, "sol_herbe_%d" % k, (x, z), 1.2, 0.9, y=0.018 + 0.002 * k, flip=bool(k % 2))
    bn.scatter_grass(m, r, "herbe", ((-5.4, 3.6), (-4.6, 4.6), (5.3, -3.8), (4.6, -4.9), (-4.9, -4.2), (4.3, 4.9),
                                     (3.3, 6.3), (-3.6, 6.4), (5.8, 1.0), (-5.9, -0.8), (1.0, -5.9), (-1.6, -5.9)), rng)
    for k, (x, z) in enumerate(((-1.2, 6.7), (1.4, 6.9), (4.5, 5.3), (-5.0, 5.0))):
        bn.rock(m, r, "caillou_%d" % k, (x, z), (0.12, 0.06, 0.1), rng)
    # ------------------------------------------------------------------ collisions de la structure
    if st in "ie":
        for k in (0, 2):
            v = vert(k)
            m.collide((v[0] - 0.08, 0.0, v[2] - 0.08, v[0] + 0.08, Y2, v[2] + 0.08))
        for sx in (-1, 1):
            h = 1.2 if (st == "e" and sx > 0) else 3.0
            m.collide((sx * 1.7 - 0.07, 0.0, 6.05 - 0.07, sx * 1.7 + 0.07, h, 6.05 + 0.07))
    return m


def walk_args(state):
    pts = []
    if state != "detruite":
        for k, a in enumerate(BEDS):
            pts.append(("lit%d" % k, *polar(a, BED_R - BED_L / 2 - 0.45)))
        for k, a in enumerate(BENCHES):                      # bout du banc cote allee
            pts.append(("banc%d" % k, *polar(a, 3.2 - 0.5 - 0.42)))
        pts += [("soldat0", 0.0, -3.2), ("soldat1", -1.35, 1.35)]
    return dict(inside=lambda x, z: math.hypot(x, z) < RW - 0.12, points=pts,
                aisle=(lambda x, z: 0.6 < math.hypot(x, z) < BED_R - BED_L / 2 - 0.05) if state != "detruite" else None,
                door=(-1.3, 4.1, 1.3, 4.9) if state != "detruite" else None)


def main(states=("intacte", "endommagee", "detruite")):
    out = []
    for state in states:
        m = build(state)
        light = {"intacte": 12, "endommagee": 10, "detruite": 9}[state]
        req = {"intacte": ("wave_0", "wave_1", "wave_2", "wave_3", "wave_5", "sway_0", "sway_1", "sway_2"),
               "endommagee": ("wave_0", "wave_1", "wave_2", "wave_3", "sway_0", "sway_1"),
               "detruite": ("wave_2", "flicker_0")}[state]
        src = tuple({"p": (polar(a, 1.75)[0], 3.0, polar(a, 1.75)[1]), "r": 3.0, "k": 1.0} for a in LAMP_ANG)
        if state == "endommagee":
            src = (src[0], src[2])
        elif state == "detruite":
            src = ({"p": (2.3, 0.5, 5.2), "r": 2.2, "k": 0.9},)
        res = bn.finish(m, light=light, required=req, sources=src, yaw=-24, pitch=20, zoom=0.58, icon_zoom=0.6,
                        max_cubes=900, main_variant="bleu", jiggle=30,
                        cut=(2.5, ("paroi_0", "paroi_1", "paroi_2", "paroi_15", "paroi_16", "paroi_17", "paroi_3",
                                   "auvent", "lambrequin_auvent", "rideau_porte", "banniere", "potence")),
                        walk=walk_args(state))
        out.append((state, res))
    return out


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("intacte", "endommagee", "detruite"))
