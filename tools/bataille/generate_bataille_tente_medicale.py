"""bataille_tente_medicale_<etat> (1.41.0, groupe N, 13 variantes) : tente MEDICALE fonctionnelle (infirmerie de
campagne), etats intacte / endommagee / detruite (meme emprise).

Silhouette : longue tente a FAITIERE (marquise d'hopital) en lin blanc, pignons droits, versants a laizes cousues qui
s'affaissent entre les chevrons, GRANDES CROIX ROUGES sur les deux versants et sur les pignons (rouges sur le lin dans
les 13 variantes), bande de la couleur principale a passepoil dore le long des avant-toits et lambrequin festonne ;
cote gauche : deux travees ouvertes, pans releves en AUVENT sur des perches ; cote droit : une travee a paroi roulee.
Entree au pignon avant (2,4 de large, 3 de haut) aux rideaux de lin retrousses, faitiere prolongee d'un mat a fanion,
banniere de faction (emplacement de blason) et banniere a croix de soins (croix blanche si la principale est rouge)
devant ; haubans de corde jusqu'a des piquets (cotes, auvents, deux en V a chaque pignon).
Dedans (intacte) : allee centrale de caillebotis ; SIX LITS DE CAMP (lits utilisables, tete au mur) separes par des
RIDEAUX sur tringles (tires ou retrousses), caisses de chevet (fioles, bandages) ; au fond, coin du MEDECIN : grande
table (fioles de soin, mortier, livre, cuvette, bandages, bougie), armoire a pharmacie, caisses medicales a croix,
BRANCARD sur treteaux (7e lit), tabouret (siege), place du medecin PNJ ; herbes sechees pendues a la faitiere ; trois
lanternes suspendues (sway_ + flicker_ + lumiere). Dehors : brancard au sol, caisse medicale, seau.
Endommagee : toile trouee et fendue (alpha), auvent arrache qui pend sur sa perche cassee, poteau et chevron casses,
deux lits renverses, brancard tombe des treteaux, tringle tombee, fioles et bandages epars, une lanterne au sol.
Detruite : toile EFFONDREE drapee bas sur la faitiere tombee, poteaux casses qui la percent, debris, lit renverse,
brancard et materiel abandonnes, une lanterne encore allumee au sol.
Os : wave_0 / wave_1 (fanion), wave_2 (banniere de faction), wave_3 (banniere a croix), sway_0..2 (lanternes) +
flicker_0..2, flicker_3 (bougie), sway_20.. (herbes), fx_flame_*. Collisions : poteaux, perches, lits, table, armoire,
caisses (jamais la toile ; l'allee et l'entree restent libres).
    python3 tools/bataille/generate_bataille_tente_medicale.py [intacte|endommagee|detruite]
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_n as bn  # noqa: E402

P = bn.P
BASE = "bataille_tente_medicale"
XW = 3.3                         # parois laterales (x = +-XW)
ZF, ZB = 4.4, -4.4               # pignons
BZ = (-4.4, -2.2, 0.0, 2.2, 4.4)  # chevrons / poteaux de paroi
YW = 2.26                        # haut des poteaux de paroi
RY, XE, EY = 4.51, 3.47, 2.25    # toile : faitiere, bord de l'avant-toit (x, y)
ZR0, ZR1 = -4.7, 4.7             # toile : debord sur les pignons
HZ = (-4.7, -3.3, -2.2, -1.1, 0.0, 1.1, 2.2, 3.3, 4.7)   # demi-travees
SAG = 0.07                       # affaissement de la toile au milieu des travees
RIDGE_Y = 4.34                   # axe de la perche de faite
DOOR = (1.25, 3.05)
COTS = [(-1, z) for z in (-1.1, 1.1, 3.3)] + [(1, z) for z in (-1.1, 1.1, 3.3)]
LAMPS = ((0.0, 4.27, -3.05), (0.0, 4.27, 0.25), (0.0, 4.27, 2.75))
SOURCES = tuple({"p": (x, 3.2, z), "r": 3.1, "k": 1.0} for x, _y, z in LAMPS)
ST = {"intacte": "i", "endommagee": "e", "detruite": "x"}


def slope_panel(m, bone, name, s, za, zb, da, db, mat, inner_mat=None, ry=RY, xe=XE, ey=EY, x_in=0.0):
    """Pan de versant (cote s) de za a zb : du faite (x = s * x_in, y = ry) a l'avant-toit (s * xe, ey), affaisse de
    da / db (blocs, vers l'interieur) a ses deux bouts ; image = tranche continue du versant. Renvoie les coins de son
    bord bas (avant-toit)."""
    up = np.array([-s * (xe - x_in), ry - ey, 0.0])
    up /= np.linalg.norm(up)
    nrm = np.array([s * (ry - ey), xe - x_in, 0.0])
    nrm /= np.linalg.norm(nrm)
    Ra = np.array([s * x_in, ry, za]) - nrm * da
    Rb = np.array([s * x_in, ry, zb]) - nrm * db
    Ea = np.array([s * xe, ey, za]) - nrm * da
    Eb = np.array([s * xe, ey, zb]) - nrm * db
    if s < 0:
        u = Rb - Ra
        f0, f1 = (za - ZR0) / (ZR1 - ZR0), (zb - ZR0) / (ZR1 - ZR0)
    else:
        u = Ra - Rb
        f0, f1 = (ZR1 - za) / (ZR1 - ZR0), (ZR1 - zb) / (ZR1 - ZR0)
    W = float(np.linalg.norm(u))
    R = bn.basis(u, up)
    if s > 0:
        f0, f1 = f1, f0
    c = (Ra + Rb + Ea + Eb) / 4
    L = float(np.linalg.norm(Ra - Ea))
    m.sprite(bone, name, tuple(c), W, L, R, mat, sub=(min(f0, f1), 0.0, max(f0, f1), 1.0))
    if inner_mat:
        n2 = R[:, 2] if np.dot(R[:, 2], nrm) > 0 else -R[:, 2]
        m.sprite(bone, name + "_dessous", tuple(c - n2 * 0.03), W, L, R, inner_mat,
                 sub=(min(f0, f1), 0.0, max(f0, f1), 1.0))
    return Ea, Eb


def build(state="intacte"):
    st = ST[state]
    m = bn.Model("%s_%s" % (BASE, state))
    r, d = m.root, m.detail
    rng = random.Random(141 + len(state))
    roof, wall = "cut_mroof_" + st, "cut_mwall_" + st
    gst = "e" if st != "i" else "i"
    # ------------------------------------------------------------------ structure et toile
    if st in "ie":
        # perche de faite, chevrons, poteaux de paroi, sablieres
        bn.rod(m, d, "faitiere", (0.0, RIDGE_Y, ZR0 + 0.12), (0.0, RIDGE_Y, ZR1 - 0.12), w=0.14, mat="beam_h")
        m.box(d, "faitage", -0.14, RY - 0.05, ZR0 - 0.02, 0.14, RY + 0.045, ZR1 + 0.02,
              {"all": "fabric", "+z": "end", "-z": "end"})
        for s in (-1, 1):
            for k, z in enumerate(BZ):
                broken = st == "e" and s > 0 and k == 3
                if broken:
                    bn.broken_pole(m, r, "poteau_%d_%d" % (s > 0, k), s * XW, z, 1.12, w=0.16,
                                top_to=((s * (XW + 0.1), 1.2, z + 0.05), (s * (XW + 0.95), 0.06, z + 0.75)))
                else:
                    m.beam(r, "poteau_%d_%d" % (s > 0, k), s * XW - 0.08, 0.0, z - 0.08, s * XW + 0.08, YW, z + 0.08)
                if st == "e" and s < 0 and k == 1:
                    a = (s * (XW - 0.05), YW - 0.03, z)
                    mid = (s * 1.75, RIDGE_Y - 1.0, z)
                    bn.rod(m, d, "chevron_%d_%d" % (s > 0, k), (0.0, RIDGE_Y - 0.03, z), mid, w=0.11, mat="beam_h")
                    bn.rod(m, d, "chevron_%d_%d_bas" % (s > 0, k), (s * 1.9, RIDGE_Y - 1.35, z + 0.1),
                           (s * 2.3, 0.05, z + 0.55), w=0.11, mat="beam_h")
                else:
                    zc = max(min(z, ZF - 0.32), ZB + 0.32)          # chevrons des pignons : bien dedans
                    bn.rod(m, d, "chevron_%d_%d" % (s > 0, k), (s * (XW - 0.05), YW - 0.03, zc),
                           (0.0, RIDGE_Y - 0.03, zc), w=0.11, mat="beam_h")
            m.box(d, "sabliere_%d" % (s > 0), s * XW - 0.06, YW - 0.11, ZB - 0.06, s * XW + 0.06, YW + 0.01, ZF + 0.06,
                  {"all": "beam_h", "+z": "end", "-z": "end"})
        # versants affaisses (dessus + dessous), lambrequin le long de l'avant-toit
        for s in (-1, 1):
            for i in range(len(HZ) - 1):
                za, zb = HZ[i], HZ[i + 1]
                da, db = (0.0, SAG) if i % 2 == 0 else (SAG, 0.0)
                Ea, Eb = slope_panel(m, r, "toit_%d_%d" % (s > 0, i), s, za, zb, da, db, roof, roof + "_in")
                lam = "lambrequin_%s" % ("g" if s < 0 else "d")
                a, b = (Ea, Eb) if s < 0 else (Eb, Ea)
                bn.hang_cloth(m, r, "%s_%d" % (lam, i), a + np.array([s * 0.012, 0.03, 0]),
                              b + np.array([s * 0.012, 0.03, 0]), 0.42, "cut_val_ga")
        # pignons : avant (porte) et fond ; cadres de porte (montants, linteau, poincon)
        for zp, kind in ((ZF, "av"), (ZB, "ar")):
            sg = 1 if zp > 0 else -1
            mat = "cut_mgable_%s_%s" % (kind, gst)
            R = bn.basis((sg, 0, 0), (0, 1, 0))
            m.sprite(r, "pignon_%s" % kind, (0.0, 4.62 / 2, zp + sg * 0.03), 6.9, 4.62, R, mat)
            m.sprite(r, "pignon_%s_dedans" % kind, (0.0, 4.62 / 2, zp), 6.9, 4.62, R, mat + "_in")
            zq = zp - sg * 0.15                              # cadre de porte : 5 cm derriere la toile du pignon
            for sx in (-1, 1):
                m.beam(r, "montant_%s_%d" % (kind, sx > 0), sx * 1.33 - 0.09, 0.0, zq - 0.09, sx * 1.33 + 0.09, 3.12,
                       zq + 0.09)
            m.beam(r, "linteau_%s" % kind, -1.42, 3.04, zq - 0.07, 1.42, 3.16, zq + 0.07)
            m.beam(r, "poincon_%s" % kind, -0.07, 3.1, zq - 0.06, 0.07, RIDGE_Y - 0.06, zq + 0.06)
        # mat du fanion au bout de la faitiere avant
        m.box(r, "mat_fanion", -0.05, RIDGE_Y - 0.05, ZR1 - 0.23, 0.05, 5.02, ZR1 - 0.13, {"all": "bark", "+y": "end",
                                                                                        "-y": "end"})
        bn.fleuron(m, r, "mat_fanion_fleuron", 0.0, 5.02, ZR1 - 0.18, 0.1)
        # parois laterales fermees
        closed = {-1: (0, 3), 1: (0, 1, 3)} if st == "i" else {-1: (0, 3), 1: (0, 1, 3)}
        for s in (-1, 1):
            for k in closed[s]:
                z0, z1 = BZ[k], BZ[k + 1]
                R = bn.basis((0, 0, -s), (0, 1, 0))
                c = (s * (XW + 0.015), (0.02 + 2.3) / 2, (z0 + z1) / 2)
                m.sprite(r, "paroi_%s_%d" % ("g" if s < 0 else "d", k), c, z1 - z0, 2.28, R, wall)
                m.sprite(r, "paroi_%s_%d_dedans" % ("g" if s < 0 else "d", k), (s * (XW - 0.015), c[1], c[2]),
                         z1 - z0, 2.28, R, wall + "_in")
        # paroi roulee (droite, travee 2) et ses attaches
        m.box(r, "rouleau_d", XW + 0.02, 2.0, 0.04, XW + 0.22, 2.2, 2.16, {"all": "roll", "+z": "end", "-z": "end"})
        for k, z in enumerate((0.5, 1.7)):
            m.box(d, "attache_rouleau_%d" % k, XW + 0.0, 1.96, z - 0.02, XW + 0.25, 2.24, z + 0.02, "rope_v")
        # auvents (gauche, travees 1 et 2) sur perches + barre
        for k, (z0, z1) in enumerate(((BZ[1], BZ[2]), (BZ[2], BZ[3]))):
            torn = st == "e" and k == 0
            down = (-0.32, -1.0, 0.0) if torn else (-1.23, -0.26, 0.0)
            a, b = (-XW - 0.02, YW + 0.02, z1), (-XW - 0.02, YW + 0.02, z0)
            bn.hang_cloth(m, r, "auvent_%d" % k, a, b, 1.26, "cut_mflap", down=down)
            off = np.array((0.03, 0.0, 0.0) if torn else (0.0, -0.03, 0.0))
            bn.hang_cloth(m, r, "auvent_%d_dessous" % k, np.array(a) + off, np.array(b) + off, 1.26, "cut_mflap_in",
                          down=down)
        for k, z in enumerate((BZ[1] + 0.05, 0.0, BZ[3] - 0.05)):
            if st == "e" and k == 0:
                bn.broken_pole(m, r, "perche_auvent_%d" % k, -4.55, z, 0.85, w=0.1,
                            top_to=((-4.6, 0.06, z + 0.2), (-5.3, 0.06, z + 1.05)))
                continue
            m.box(r, "perche_auvent_%d" % k, -4.6, 0.0, z - 0.05, -4.5, 2.04, z + 0.05, {"all": "bark", "+y": "end"})
            bn.guy(m, "hauban_auvent_%d" % k, (-4.55, 2.02, z), (-5.42, 0.0, z), stake_yaw=10 * k)
        m.box(d, "barre_auvent", -4.6, 1.96, (BZ[1] + 0.25 if st == "e" else BZ[1]), -4.5, 2.04, BZ[3],
              {"all": "beam_h", "+z": "end", "-z": "end"})
        # haubans des avant-toits et des pignons
        for s in (-1, 1):
            for k, z in enumerate(BZ):
                if s < 0 and k in (1, 2, 3):
                    continue
                if st == "e" and s > 0 and k == 3:
                    continue
                bn.guy(m, "hauban_%d_%d" % (s > 0, k), (s * (XE - 0.02), EY + 0.02, z), (s * 4.78, 0.0, z),
                    stake_yaw=15 * k)
        for sg, nm in ((1, "av"), (-1, "ar")):
            for sx in (-1, 1):
                bn.guy(m, "hauban_%s_%d" % (nm, sx > 0), (0.0, RY + 0.02, sg * (ZR1 - 0.02)), (sx * 2.6, 0.0, sg * 6.2),
                    stake_yaw=20 * sx, n=6, sag=0.05)
        # rideaux d'entree retrousses
        for sx in (-1, 1):
            m.plane_xy(r, "rideau_porte_%d" % (sx > 0), sx * 1.22 if sx < 0 else 1.22, 0.04,
                       sx * 2.08 if sx < 0 else 2.08, 3.04, ZF + 0.11, "cut_dcurtain_lin", flip=sx > 0)
    else:
        # ---------------------------------------------------------- DETRUITE : toile effondree sur la faitiere tombee
        bn.rod(m, r, "faitiere", (0.25, 0.86, ZR0 + 0.2), (-0.2, 1.22, 3.6), w=0.14, mat="beam_h")

        def yr(z):
            t = (z - (ZR0 + 0.2)) / (3.6 - ZR0 - 0.2)
            return 0.86 + 0.36 * min(1.0, max(0.0, t)) + 0.1

        for s in (-1, 1):
            for i in range(len(HZ) - 1):
                if (s, i) in ((1, 4), (-1, 6)):
                    continue                         # pans arraches : on voit les debris
                za, zb = HZ[i], HZ[i + 1]
                yy = yr((za + zb) / 2) + (0.06 if i % 2 else -0.02)
                da, db = (0.0, 0.12) if i % 2 == 0 else (0.12, 0.0)
                slope_panel(m, r, "toit_%d_%d" % (s > 0, i), s, za, zb, da, db, roof, roof + "_in", ry=yy,
                            xe=3.72 + 0.1 * ((i + (s > 0)) % 2), ey=0.07 + 0.03 * (i % 3), x_in=0.06)
        # pignon avant tombe en avant, a moitie, sur le seuil ; paroi qui pend d'un montant encore debout
        R = bn.basis((1, 0, 0), (0, 0.18, -1))
        m.sprite(r, "pignon_tombe", (-0.4, 0.3, ZF + 1.0), 3.4, 1.7, R, "cut_mwall_x")
        R = bn.basis((0.94, -0.34, 0), (0.34, 0.94, 0))
        m.sprite(r, "pan_pendu", (-1.95, 1.05, ZF + 0.12), 1.4, 1.9, R, "cut_mwall_x")
        bn.broken_pole(m, r, "montant_av_0", -1.33, ZF - 0.07, 2.25, w=0.18)
        bn.broken_pole(m, r, "montant_av_1", 1.33, ZF - 0.07, 1.35, w=0.18,
                    top_to=((1.45, 0.08, ZF + 0.25), (2.9, 0.08, ZF + 1.4)))
        bn.broken_pole(m, r, "montant_ar_0", -1.33, ZB + 0.07, 1.05, w=0.18)
        bn.broken_pole(m, r, "montant_ar_1", 1.33, ZB + 0.07, 1.7, w=0.18)
        bn.rod(m, d, "linteau_tombe", (-1.3, 2.2, ZF - 0.02), (1.6, 0.06, ZF + 0.55), w=0.12, mat="beam_h")
        for s, z, h in ((-1, -2.2, 1.3), (-1, 2.2, 0.62), (1, -4.4, 0.9), (1, 0.0, 1.55), (1, 4.4, 0.7), (-1, -4.4, 1.0)):
            bn.broken_pole(m, r, "poteau_%d_%d" % (s > 0, int(z * 10)), s * XW, z, h, w=0.16)
        for k, (a, b) in enumerate((((-1.0, 0.04, -1.8), (-2.6, 1.5, -2.3)), ((1.1, 0.04, 1.5), (2.7, 1.25, 2.4)),
                                    ((3.5, 0.04, -2.9), (2.2, 0.95, -3.6)))):
            bn.rod(m, d, "chevron_brise_%d" % k, a, b, w=0.11, mat="beam_h")
        bn.rod(m, r, "perche_auvent_tombee", (-5.2, 0.085, -1.6), (-4.4, 0.085, 1.2), w=0.1, mat="bark")
        for k, (a, b) in enumerate((((-4.78, 0.13, -4.4), (-3.75, 0.1, -4.2)), ((4.78, 0.13, 2.2), (3.8, 0.1, 2.4)),
                                    ((2.6, 0.13, 6.2), (0.9, 0.15, 5.1)))):
            bn.rope_line(m, d, "corde_lache_%d" % k, a, b, th=1.5 * P, n=3)
            bn.stake(m, d, "piquet_lache_%d" % k, a[0], a[2], yaw=25 * k)
        bn.stake(m, d, "piquet_seul_0", -4.78, 2.3, yaw=40)
        bn.stake(m, d, "piquet_seul_1", 4.78, -2.2, yaw=-20)
    # ------------------------------------------------------------------ lanternes, herbes
    if st == "i":
        for k, hook in enumerate(LAMPS):
            bn.lantern(m, r, "lanterne_%d" % k, hook, k, scale=1.25, hang=True, chain=0.45)
    elif st == "e":
        for k, hook in enumerate((LAMPS[0], LAMPS[2])):
            bn.lantern(m, r, "lanterne_%d" % k, hook, k, scale=1.25, hang=True, chain=0.45)
        bn.lantern_down(m, r, "lanterne_tombee", (0.55, 0.0, 0.6), ang=35)
    else:
        bn.lantern(m, r, "lanterne_sol", (1.95, 0.0, 4.95), 0, scale=1.15)
    if st in "ie":
        for k, (x, z) in enumerate(((-0.16, -3.75), (0.15, -4.05), (0.0, -3.45))):
            if st == "e" and k == 1:
                continue
            bn.herbs(m, r, 20 + k, (x, RIDGE_Y - 0.08, z), L=0.42 + 0.06 * (k % 2))
    # ------------------------------------------------------------------ lits de camp, rideaux, chevets
    beds_up = []
    for k, (s, z) in enumerate(COTS):
        ang = 180.0 if s < 0 else 0.0
        if st == "x":
            continue
        over = st == "e" and k in (1, 3)
        cx = s * (2.08 if over else 2.2)
        fr, top = bn.cot(m, r, "lit_%d" % k, (cx, z), ang, overturned=over, side=1 if k == 1 else -1)
        if over:
            bn.prop_collide(m, "lit_%d" % k)
        else:
            m.collide((cx - 0.97, 0.0, z - 0.43, cx + 0.97, 0.55, z + 0.43))
            m.bed(top, bn.mc_yaw(s, 0.0))
            beds_up.append((s, z))
        bn.patch(m, r, "paille_%d" % k, (cx, z), 2.0, 1.1, y=0.055, mat="cut_patch_straw", flip=bool(k % 2))
    if st in "ie":
        # chevets : caisses basses, fioles, bandages
        for k, (s, z) in enumerate(((-1, -1.1), (1, 1.1), (-1, 3.3))):
            x0, z0 = s * 2.95, z + 0.52
            bn.box_crate(m, d, "chevet_%d" % k, (x0 - 0.2, 0.0, z0), (x0 + 0.2, 0.38, z0 + 0.4))
            m.collide((x0 - 0.2, 0.0, z0, x0 + 0.2, 0.38, z0 + 0.4))
            bn.vial(m, d, "fiole_chevet_%d" % k, (x0 - 0.08, 0.38, z0 + 0.2), "r" if k % 2 == 0 else "g")
            if not (st == "e" and k == 1):
                with m.prop("bandage_chevet_%d" % k):
                    bn.bandage_roll(m, d, "bandage_chevet_%d" % k, (x0 + 0.08, 0.38, z0 + 0.14), yaw=30 * k)
        # rideaux de separation (tringle pendue aux chevrons)
        for k, z in enumerate((BZ[1], BZ[2], BZ[3])):
            for s in (-1, 1):
                drawn = (k, s) in ((0, -1), (0, 1), (1, -1), (2, 1))
                zc = z + 0.05
                fallen = st == "e" and k == 1 and s < 0
                if fallen:
                    bn.rod(m, d, "tringle_%d_%d" % (k, s > 0), (s * 3.25, 2.1, zc), (s * 1.3, 0.55, zc + 0.3), w=0.05,
                           mat="iron")
                    m.sprite(r, "rideau_%d_%d" % (k, s > 0), (s * 2.25, 0.62, zc + 0.12), 1.7, 1.0,
                             bn.basis((s * 1.0, -0.8, 0.1), (0, 0.15, 1.0)), "cut_mcurtain_e")
                    continue
                m.box(d, "tringle_%d_%d" % (k, s > 0), min(s * 3.25, s * 1.3), 2.08, zc - 0.025, max(s * 3.25, s * 1.3),
                      2.13, zc + 0.025, {"all": "iron", "+x": "end", "-x": "end"})
                for j, xx in enumerate((3.0, 1.55)):
                    yt = 2.22 + (XW - 0.05 - xx) / (XW - 0.05) * (RIDGE_Y - 2.22) - 0.05
                    m.box(d, "cordon_%d_%d_%d" % (k, s > 0, j), s * xx - 0.012, 2.13, zc - 0.012, s * xx + 0.012, yt,
                          zc + 0.012, "rope_v")
                cmat = "cut_mcurtain_" + ("e" if st == "e" else "i")
                if drawn:
                    x0, x1 = sorted((s * 3.18, s * 1.34))
                    m.plane_xy(r, "rideau_%d_%d" % (k, s > 0), x0, 0.24, x1, 2.08, zc, cmat, flip=s > 0)
                else:
                    x0, x1 = sorted((s * 3.18, s * 2.62))
                    m.plane_xy(r, "rideau_%d_%d" % (k, s > 0), x0, 0.3, x1, 2.08, zc, cmat, flip=s > 0)
        if st == "i":
            m.plane_xy(d, "bande_sechage", 1.6, 1.55, 1.75, 2.08, BZ[3] + 0.09, "linen")
        # caillebotis de l'allee
        for k, x in enumerate((-0.38, 0.38)):
            m.box(d, "caillebotis_%d" % k, x - 0.24, 0.0, -2.1, x + 0.24, 0.065, 5.3, {"all": "planks", "+z": "end",
                                                                                      "-z": "end"})
    # ------------------------------------------------------------------ coin du medecin (travee du fond)
    if st in "ie":
        bn.table(m, r, "table", (-1.4, -4.15), (1.1, -3.5), h=0.86, stretcher=True, apron=True)
        m.collide((-1.4, 0.0, -4.15, 1.1, 0.86, -3.5))
        T = 0.86
        kinds = "rrgbrgr"
        for k, x in enumerate((-1.25, -1.13, -1.02, -0.86, 0.62, 0.74, 0.9)):
            if st == "e" and k in (2, 4, 6):
                continue
            bn.vial(m, d, "fiole_%d" % k, (x, T, -3.95 + 0.06 * (k % 3)), kinds[k], h=0.13 + 0.03 * (k % 2))
        with m.prop("mortier"):
            m.box(d, "mortier", -0.6, T, -3.95, -0.4, T + 0.12, -3.75, {"all": "stone", "+y": "block"})
            m.box(d, "pilon", -0.52, T + 0.08, -3.86, -0.47, T + 0.26, -3.81, "beam_v", rot=bn.rot(z=18))
        with m.prop("livre"):
            m.box(d, "livre", -0.25, T, -3.9, 0.12, T + 0.05, -3.62, {"all": "leather", "+y": "paper"}, rot=bn.rot(y=8))
        with m.prop("cuvette"):
            m.box(d, "cuvette", 0.22, T, -4.05, 0.52, T + 0.08, -3.75, {"all": "brass", "+y": "end"})
        for k in range(3):
            with m.prop("bandage_table_%d" % k):
                bn.bandage_roll(m, d, "bandage_table_%d" % k, (0.3 + 0.16 * k, T, -3.6), yaw=-20 + 25 * k)
        bn.candle(m, r, "bougie", (-0.75, T, -3.62), 3, h=0.13)
        # armoire a pharmacie (coin gauche du fond)
        x0, x1, z0, z1 = -3.15, -2.25, -4.27, -3.77
        for k, xx in enumerate((x0, x1 - 0.05)):
            m.box(r, "armoire_flanc_%d" % k, xx, 0.0, z0, xx + 0.05, 1.86, z1, {"all": "planks_v", "+y": "end"})
        m.box(r, "armoire_fond", x0 + 0.05, 0.0, z0, x1 - 0.05, 1.86, z0 + 0.04, "planks_v")
        for k, yy in enumerate((0.02, 0.6, 1.15, 1.8)):
            m.box(r, "armoire_planche_%d" % k, x0 + 0.05, yy, z0 + 0.04, x1 - 0.05, yy + 0.05, z1,
                  {"all": "planks", "+x": "end", "-x": "end"})
        for k, (yy, kk) in enumerate(((0.65, "rgr"), (1.2, "bgr"))):
            for j, ch in enumerate(kk):
                bn.vial(m, d, "fiole_armoire_%d_%d" % (k, j), (x0 + 0.2 + 0.2 * j, yy, z0 + 0.2), ch, h=0.14)
        bn.tonneau(m, d, "pot_armoire", (x0 + 0.65, 0.07, z0 + 0.26), r=0.12, h=0.3)
        with m.prop("bandages_armoire"):
            for j in range(2):
                bn.bandage_roll(m, d, "bandage_armoire_%d" % j, (x0 + 0.17 + 0.17 * j, 0.07, z0 + 0.25), yaw=90)
        m.collide((x0, 0.0, z0, x1, 1.86, z1))
        # caisses medicales (coin droit du fond)
        with m.prop("caisse_med_0"):
            m.box(r, "caisse_med_0", 2.35, 0.0, -4.22, 3.1, 0.6, -3.55, {"all": "crate_med", "+y": "crate_top"})
        if st == "i":
            with m.prop("caisse_med_1"):
                m.box(r, "caisse_med_1", 2.45, 0.6, -4.15, 3.0, 1.0, -3.65, {"all": "crate_med", "+y": "crate_top"},
                      rot=bn.rot(y=8))
        else:
            m.box(r, "caisse_med_1", 1.75, 0.0, -2.0, 2.3, 0.4, -1.5, {"all": "crate_med", "+y": "crate_top"},
                  rot=bn.rot(y=31))
            m.collide((1.7, 0.0, -2.05, 2.35, 0.45, -1.45))
        m.collide((2.35, 0.0, -4.22, 3.1, 1.0 if st == "i" else 0.6, -3.55))
        # brancard sur treteaux (lit d'examen)
        if st == "i":
            for k, xx in enumerate((1.45, 2.85)):
                bn.trestle(m, r, "treteau_%d" % k, (xx, -2.85), 0.0, 0.7)
            fr = bn.stretcher(m, r, "brancard", (2.15, -2.85), 0.0, y=0.63, L=2.0)
            m.box(d, "brancard_couverture", 1.25, 0.78, -3.1, 1.7, 0.83, -2.6, "blanket")
            m.collide((1.15, 0.0, -3.17, 3.15, 0.78, -2.53))
            m.bed((2.15, 0.78, -2.85), 270.0)
            bn.stool(m, r, "tabouret", (0.45, -3.15), h=0.46)
            m.collide((0.28, 0.0, -3.32, 0.62, 0.46, -2.98))
            m.seat((0.45, 0.46, -3.15), 180.0)
        else:
            bn.trestle(m, r, "treteau_0", (1.45, -2.85), 0.0, 0.62)
            with m.prop("treteau_tombe"):
                m.box(d, "treteau_tombe", 2.7, 0.0, -3.2, 3.25, 0.12, -2.5, {"all": "beam_h"}, rot=bn.rot(y=20))
            bn.stretcher(m, r, "brancard", (2.15, -2.8), 0.0, frame=bn.Frame((3.15, 0.04, -2.8), bn.rot(z=-16)), y=0.0)
            m.collide((1.3, 0.0, -3.1, 1.6, 0.62, -2.6))
            bn.stool(m, r, "tabouret", (0.45, -3.15), h=0.46)
            m.collide((0.28, 0.0, -3.32, 0.62, 0.46, -2.98))
            m.seat((0.45, 0.46, -3.15), 180.0)
            # desordre : fioles et bandages epars, planches
            for k, (x, z, kk) in enumerate(((0.4, -2.2, "r"), (-0.6, -1.5, "g"), (0.8, 1.9, "r"), (-0.2, 3.1, "b"))):
                bn.vial(m, d, "fiole_sol_%d" % k, (x, 0.0, z), kk, lying=True)
            m.box(d, "bande_sol", -0.75, 0.0, 0.4, -0.65, 0.05, 1.35, "linen", rot=bn.rot(y=25))
            for k, (x, z, a) in enumerate(((1.0, -0.6, 30), (-1.0, 2.6, -50))):
                with m.prop("planche_%d" % k):
                    m.box(d, "planche_%d" % k, x - 0.5, 0.0, z - 0.06, x + 0.5, 0.075, z + 0.06,
                          {"all": "planks", "+x": "end", "-x": "end"}, rot=bn.rot(y=a))
        m.npc((-0.45, 0.0, -2.85), 0.0, "medecin")
    # ------------------------------------------------------------------ dehors : bannieres, brancard, caisse
    if st in "ie":
        for k, (x, mat, wid, hgt) in enumerate(((-2.05, "cut_fbanner", 0.66, 1.04), (2.05, "cut_xbanner", 0.6, 0.96))):
            lean = st == "e" and k == 0
            if lean:
                fr = bn.Frame((x, 0.0, 5.05), bn.rot(z=-14, x=6))
                m.box(r, "hampe_%d" % k, x - 0.05, 0.03, 5.0, x + 0.05, 2.9, 5.1, {"all": "bark", "+y": "end",
                                                                                    "-y": "end"}, frame=fr)
                top = fr.apply(np.array([x, 2.72, 5.05]))
                bw = m.bone("wave_%d" % (2 + k), pivot=tuple(top))
                m.sprite(bw, "banniere_%d" % k, (top[0] + 0.36, top[1] - hgt / 2, top[2] + 0.06), wid, hgt,
                         bn.basis((1, 0, 0), (0, 1, 0)), mat)
                m.collide((x - 0.08, 0.0, 4.98, x + 0.08, 2.0, 5.12))
                continue
            m.box(r, "hampe_%d" % k, x - 0.05, 0.0, 5.0, x + 0.05, 2.9, 5.1, {"all": "bark", "+y": "end"})
            bn.fleuron(m, r, "hampe_%d_fleuron" % k, x, 2.9, 5.05, 0.1)
            xo = x + (0.42 if x < 0 else -0.42)
            m.box(r, "potence_%d" % k, min(x, xo) - 0.04, 2.7, 5.01, max(x, xo) + 0.04, 2.77, 5.09,
                  {"all": "beam_h", "+x": "end", "-x": "end"})
            bw = m.bone("wave_%d" % (2 + k), pivot=(xo, 2.7, 5.06))
            m.plane_xy(bw, "banniere_%d" % k, xo - wid / 2, 2.7 - hgt, xo + wid / 2, 2.7, 5.06, mat)
            m.collide((x - 0.07, 0.0, 4.98, x + 0.07, 2.9, 5.12))
        if st in "ie":
            bn.pennant(m, "fanion", (0.07, 4.93, ZR1 - 0.18), 0, length=0.95, h=0.4)
    if st != "x":
        bn.stretcher(m, r, "brancard_dehors", (-3.3, 5.65), 0.0)
        m.box(d, "brancard_dehors_drap", -3.6, 0.13, 5.42, -2.9, 0.17, 5.9, "blanket", rot=bn.rot(y=6))
    with m.prop("caisse_dehors"):
        m.box(r, "caisse_dehors", 2.65, 0.0, 5.45, 3.25, 0.5, 6.05, {"all": "crate_med", "+y": "crate_top"},
              rot=bn.rot(y=14) if st != "x" else bn.rot(y=40, x=8))
    m.collide((2.6, 0.0, 5.4, 3.3, 0.5, 6.1))
    bn.tonneau(m, d, "seau", (3.55, 0.0, 4.95), r=0.17, h=0.32)
    # ------------------------------------------------------------------ DETRUITE : debris et materiel abandonne
    if st == "x":
        bn.cot(m, r, "lit_renverse", (-4.25, -0.9), 90.0, overturned=True, side=1)
        bn.prop_collide(m, "lit_renverse")
        bn.stretcher(m, r, "brancard_abandonne", (0.5, 6.6), 5.0)
        for k, (x, z, a) in enumerate(((3.9, -1.1, 15), (-2.6, 4.9, -25))):
            with m.prop("lit_brise_%d" % k):
                m.box(d, "lit_brise_%d" % k, x - 0.9, 0.0, z - 0.4, x + 0.9, 0.14, z + 0.4,
                      {"all": "linen", "-y": None}, rot=bn.rot(y=a))
                m.box(d, "lit_brise_%d_long" % k, x - 0.95, 0.14, z - 0.42, x + 0.95, 0.22, z - 0.34, "beam_h",
                      rot=bn.rot(y=a))
        with m.prop("armoire_couchee"):
            m.box(r, "armoire_couchee", 1.6, 0.0, 3.2, 3.4, 0.5, 4.0, {"all": "planks_v", "+y": "planks"},
                  rot=bn.rot(y=-18))
        m.collide((1.65, 0.0, 3.0, 3.35, 0.5, 4.2))
        for k, (x, z, a, h) in enumerate(((-3.2, -3.9, 20, 0.55), (3.6, 3.3, -30, 0.45), (-1.0, 5.4, 45, 0.4))):
            bn.box_crate(m, r, "caisse_brisee_%d" % k, (x - 0.3, 0.0, z - 0.3), (x + 0.3, h, z + 0.3), yaw=a, lid=False)
            m.collide((x - 0.32, 0.0, z - 0.32, x + 0.32, h, z + 0.32))
        for k, (x, z, kk) in enumerate(((0.6, 5.0, "r"), (-0.5, 4.75, "g"), (1.3, 5.6, "r"), (-1.6, 5.9, "b"),
                                         (3.9, 0.6, "r"))):
            bn.vial(m, d, "fiole_sol_%d" % k, (x, 0.0, z), kk, lying=True)
        for k, (x, z, a) in enumerate(((0.2, 5.35, 30), (-3.9, 2.4, -70), (4.0, -2.4, 10))):
            m.box(d, "bande_sol_%d" % k, x - 0.05, 0.0, z - 0.45, x + 0.05, 0.05, z + 0.45, "linen", rot=bn.rot(y=a))
        for k, (x, z, a) in enumerate(((-2.2, 5.3, 35), (3.95, 1.6, -10), (-4.0, 3.4, 60), (0.9, -5.0, 5))):
            with m.prop("planche_%d" % k):
                m.box(d, "planche_%d" % k, x - 0.55, 0.0, z - 0.06, x + 0.55, 0.075, z + 0.06,
                      {"all": "planks", "+x": "end", "-x": "end"}, rot=bn.rot(y=a))
        # bannieres : hampe cassee, banniere de faction a terre ; banniere a croix sur sa hampe penchee
        bn.broken_pole(m, r, "hampe_0", -2.05, 5.05, 1.1, w=0.1, top_to=((-2.0, 0.06, 5.25), (-0.4, 0.06, 6.1)))
        m.plane_xz(r, "banniere_0", -1.75, 5.55, -1.1, 6.4, 0.05, "cut_fbanner")
        fr = bn.Frame((2.05, 0.0, 5.05), bn.rot(z=22, x=-8))
        m.box(r, "hampe_1", 2.0, 0.035, 5.0, 2.1, 2.5, 5.1, {"all": "bark", "+y": "end", "-y": "end"}, frame=fr)
        top = fr.apply(np.array([2.05, 2.35, 5.05]))
        bw = m.bone("wave_3", pivot=tuple(top))
        m.sprite(bw, "banniere_1", (top[0] - 0.33, top[1] - 0.48, top[2] + 0.06), 0.6, 0.96,
                 bn.basis((1, 0, 0), (0, 1, 0)), "cut_xbanner")
        m.collide((2.0, 0.0, 4.98, 2.25, 1.5, 5.12))
        with m.prop("couverture_sol"):
            m.box(d, "couverture_sol", -3.9, 0.0, 5.0, -3.0, 0.075, 5.75, {"all": "blanket", "-y": None},
                  rot=bn.rot(y=-12))
    # ------------------------------------------------------------------ sol
    bn.patch(m, r, "sol_terre", (0.0, 0.0), 6.9, 9.2, y=0.025, mat="cut_patch_floor")
    if st != "x":
        bn.patch(m, r, "sol_seuil", (0.0, 5.4), 2.6, 1.4, y=0.045, mat="cut_patch_dirt", flip=True)
    for k, (x, z) in enumerate(((-4.3, 4.9), (4.3, -4.9), (-4.4, -3.2), (4.5, 3.6))):
        bn.patch(m, r, "sol_herbe_%d" % k, (x, z), 1.2, 0.9, y=0.018 + 0.002 * k, flip=bool(k % 2))
    bn.scatter_grass(m, r, "herbe", ((-4.6, 4.7), (-3.9, 5.4), (4.6, -4.6), (4.2, -5.3), (-4.8, -3.0), (4.9, 3.4),
                                     (3.95, 5.6), (-1.6, 6.3), (1.4, 6.5), (-4.9, 0.9), (5.0, -0.8), (0.5, -5.4)), rng)
    for k, (x, z) in enumerate(((-1.4, 5.9), (1.2, 6.0), (4.2, 5.1), (-4.4, 5.9))):
        bn.rock(m, r, "caillou_%d" % k, (x, z), (0.12, 0.06, 0.1), rng)
    # ------------------------------------------------------------------ collisions de la structure
    if st in "ie":
        for s in (-1, 1):
            for k, z in enumerate(BZ):
                h = 1.12 if (st == "e" and s > 0 and k == 3) else YW
                m.collide((s * XW - 0.09, 0.0, z - 0.09, s * XW + 0.09, h, z + 0.09))
        for zp in (ZF, ZB):
            sg = 1 if zp > 0 else -1
            for sx in (-1, 1):
                m.collide((sx * 1.33 - 0.1, 0.0, zp - sg * 0.15 - 0.1, sx * 1.33 + 0.1, 3.12, zp - sg * 0.15 + 0.1))
        for k, z in enumerate((BZ[1] + 0.05, 0.0, BZ[3] - 0.05)):
            m.collide((-4.61, 0.0, z - 0.06, -4.49, 0.85 if (st == "e" and k == 0) else 2.04, z + 0.06))
    else:
        for x, z, h in ((-1.33, ZF - 0.07, 2.25), (1.33, ZF - 0.07, 1.35), (-1.33, ZB + 0.07, 1.05), (1.33, ZB + 0.07, 1.7)):
            m.collide((x - 0.1, 0.0, z - 0.1, x + 0.1, h, z + 0.1))
        for s, z, h in ((-1, -2.2, 1.3), (-1, 2.2, 0.62), (1, -4.4, 0.9), (1, 0.0, 1.55), (1, 4.4, 0.7), (-1, -4.4, 1.0)):
            m.collide((s * XW - 0.09, 0.0, z - 0.09, s * XW + 0.09, h, z + 0.09))
    return m


def walk_args(state):
    pts = []
    if state != "detruite":
        for k, (s, z) in enumerate(COTS):
            pts.append(("lit%d" % k, s * 0.95, z))
        pts += [("brancard", 2.15, -2.2), ("tabouret", 0.45, -2.62), ("medecin", -0.45, -2.85)]
    return dict(inside=lambda x, z: abs(x) < XW - 0.05 and abs(z) < ZF - 0.05, points=pts,
                aisle=(lambda x, z: abs(x) < 1.0 and -2.1 < z < ZF - 0.1) if state != "detruite" else None,
                door=(-1.1, ZF - 0.25, 1.1, ZF + 0.3) if state != "detruite" else None)


def main(states=("intacte", "endommagee", "detruite")):
    out = []
    for state in states:
        m = build(state)
        light = {"intacte": 12, "endommagee": 10, "detruite": 9}[state]
        req = {"intacte": ("wave_0", "wave_1", "wave_2", "wave_3", "sway_0", "sway_1", "sway_2", "flicker_3"),
               "endommagee": ("wave_0", "wave_1", "wave_2", "wave_3", "sway_0", "sway_1"),
               "detruite": ("wave_3", "flicker_0")}[state]
        src = SOURCES if state == "intacte" else (SOURCES[0], SOURCES[2]) if state == "endommagee" else (
            {"p": (1.95, 0.5, 4.95), "r": 2.2, "k": 0.9},)
        res = bn.finish(m, light=light, required=req, sources=src, yaw=-24, pitch=20, zoom=0.58, icon_zoom=0.6,
                        max_cubes=900, main_variant="rouge", jiggle=30, cut=(2.45, ("pignon_av", "paroi_g", "auvent",
                                                                         "lambrequin_g", "rideau_porte")),
                        walk=walk_args(state))
        out.append((state, res))
    return out


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("intacte", "endommagee", "detruite"))
