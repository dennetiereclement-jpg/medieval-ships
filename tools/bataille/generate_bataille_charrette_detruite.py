"""bataille_charrette_detruite (1.39.0, groupe B, V : 6 couleurs de toile) : charrette detruite (case 01).

Caisse de charrette en planches dorees (plancher, ridelles a deux planches, ranchers, longerons qui depassent a
droite, planche du haut cassee net aux bouts eclates) dont la PARTIE GAUCHE S'EST EFFONDREE : planches du plancher
et ridelles brisees et calcinees qui tombent jusqu'au sol, braises rougeoyantes dans un tas de cendres (os pulse_0,
cubes glow) ; grande roue avant a rayons cerclee de fer (un rayon casse), roue arriere brisee ; armature de bache
sur quatre poteaux (longerons du toit en pente, traverses, perche tombee en travers) qui porte la TOILE DECHIREE de
la couleur de la variante, AFFAISSEE (cinq pans inclines : retombees avant et arriere, creux entre les longerons),
sept lambeaux serres en lanieres qui pendent devant (os wave_0 a wave_4, wave_7, wave_8), un sur le cote gauche
(wavez_5) et un derriere (wave_6) ; caisse eventree a gauche, caisse ouverte a droite, sac,
tas de pierres devant, lance brisee plantee a gauche (fer acere en plans croises, douille, chiffon noue), foin et herbes sur la ridelle, touffes.
~4 x 3 x 2.5 blocs. Os : wave_0..wave_4, wavez_5, wave_6..wave_8, pulse_0, fx_cartsmoke_0..2 (fumee seulement si
le reglage cartSmoke est actif).
    python3 tools/bataille/generate_bataille_charrette_detruite.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_b as bb  # noqa: E402

P = bb.P
NAME = "bataille_charrette_detruite"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "wavez_5", "wave_6", "wave_7", "wave_8", "pulse_0",
            "fx_cartsmoke_0",
            "fx_cartsmoke_1", "fx_cartsmoke_2")
XL, XR = -0.55, 1.7             # caisse intacte : bouts gauche (casse) et droit
ZF, ZB = 0.6, -0.6              # faces avant / arriere des ridelles
YF, YT = 0.76, 1.34             # dessus des longerons (dessous du plancher), haut des ridelles
AX = 0.22                       # essieu
# armature : longerons du toit en pente (centre de la piece) de (-2.0, Y0) a (1.02, Y1)
RX0, RX1, RY0, RY1 = -2.0, 1.02, 2.12, 2.4
PL, PR = -1.62, 0.82            # poteaux gauche et droit
PZ = 0.64                       # poteaux avant (+PZ) et arriere (-PZ)


def ybeam(x):
    return RY0 + (x - RX0) * (RY1 - RY0) / (RX1 - RX0)


SLOPE = math.degrees(math.atan2(RY1 - RY0, RX1 - RX0))


def bed(m, r):
    """Caisse intacte (alignee : le resolveur regle les contacts)."""
    out = {}
    out["plancher"] = m.box(r, "plancher", XL, YF, ZB + 0.06, XR, YF + 0.1, ZF - 0.06, {"all": "wood", "+y": "wood_d"})
    for nm, z in (("av", ZF - 0.16), ("ar", ZB + 0.16)):
        m.box(r, "longeron_" + nm, XL - 0.25, YF - 0.12, z - 0.07, XR + 0.32, YF, z + 0.07, {"all": "beam", "+x": "end", "-x": "end"})
    m.box(r, "essieu", AX - 0.07, YF - 0.2, ZB - 0.2, AX + 0.07, YF - 0.12, ZF + 0.2, {"all": "beam", "+z": "end", "-z": "end"})
    ys = (YF + 0.1, YF + 0.36, YT)
    for nm, z0, z1 in (("av", ZF - 0.1, ZF), ("ar", ZB, ZB + 0.1)):
        out["ridelle_%s0" % nm] = m.box(r, "ridelle_%s0" % nm, XL, ys[0], z0, XR, ys[1], z1, "wood")
        # planche du haut cassee : morceau droit (bout gauche eclate), morceau gauche plus court
        bb.beam(m, r, "ridelle_%s1" % nm, (-0.22 if nm == "av" else -0.4, (ys[1] + ys[2]) / 2, (z0 + z1) / 2 + 0.004),
                (XR + 0.18, (ys[1] + ys[2]) / 2, (z0 + z1) / 2 + 0.004), ys[2] - ys[1], 0.1 + 0.008, mat="wood",
                split_a=True, split_b=nm == "av", tip=0.16, seed=3 if nm == "av" else 4)
    out["bout_d"] = m.box(r, "bout_d", XR - 0.1, YF + 0.1, ZB + 0.1, XR, YT - 0.06, ZF - 0.1, "wood_v")
    # ranchers (montants exterieurs) avant et arriere
    for i, (x, h) in enumerate(((-0.45, 0.04), (0.62, 0.02), (1.18, 0.12), (1.62, 0.06))):
        for nm, z0, z1 in (("av", ZF, ZF + 0.08), ("ar", ZB - 0.08, ZB)):
            out["rancher_%s%d" % (nm, i)] = m.box(r, "rancher_%s%d" % (nm, i), x - 0.06, YF - 0.12, z0, x + 0.06, YT + h, z1,
                                                  {"all": "beam_v", "+y": "end"})
    # ferrures
    for i, x in enumerate((0.1, 1.4)):
        m.box(r, "ferrure_%d" % i, x - 0.05, ys[0] + 0.08, ZF + 0.0, x + 0.05, ys[0] + 0.2, ZF + 0.03, "iron")
    return out


def collapsed(m, r, rng):
    """Partie gauche effondree et calcinee : planches qui tombent jusqu'au sol, ridelle brisee, braises."""
    for i, (z, y1, x1) in enumerate(((-0.36, 0.06, -1.32), (-0.02, 0.1, -1.22), (0.32, 0.06, -1.26))):
        bb.beam(m, r, "plancher_casse_%d" % i, (XL + 0.12, YF + 0.05 - 0.012 * i, z), (x1, y1 + 0.07, z + 0.04 * (i - 1)),
                0.3, 1.5 * P, mat="wood_burnt", roll=90.0, split_b=True, tip=0.14, seed=10 + i)
    # ridelle avant tombee (planche dans le plan x-y), ridelle arriere qui pend
    bb.beam(m, r, "ridelle_tombee", (XL + 0.1, YF + 0.32, ZF - 0.01), (-1.3, 0.16, ZF + 0.14), 0.26, 1.5 * P,
            mat="wood_burnt", split_a=True, split_b=True, tip=0.15, seed=21)
    bb.beam(m, r, "ridelle_pend", (XL + 0.08, YF + 0.3, ZB + 0.02), (-0.95, 0.42, ZB - 0.02), 0.25, 1.5 * P,
            mat="wood_burnt", split_b=True, tip=0.16, seed=22)
    # bout gauche arrache, couche au sol ; rancher casse
    bb.rbox(m, r, "bout_g_tombe", (-1.45, 0.05, -0.32), (0.62, 0.1, 0.42), {"all": "wood_burnt", "+x": "end", "-x": "end"},
            bb.ry(24.0), ground=True)
    bb.beam(m, r, "rancher_casse", (-0.98, 0.06, 0.82), (-0.6, 0.26, 0.98), 0.12, 0.1, mat="beam_burnt", split_b=True,
            tip=0.1, seed=23, ground=True)
    # cendres, tisons et braises (os pulse_0 : cubes glow qui pulsent)
    det = m.detail
    m.box(det, "cendres", -1.12, 0.0, -0.3, -0.62, 0.06, 0.24, "ash")
    m.box(det, "cendres_b", -1.02, 0.06, -0.18, -0.72, 0.1, 0.12, "ash")
    for i, (a, b) in enumerate((((-1.1, 0.13, -0.2), (-0.7, 0.13, 0.05)), ((-0.98, 0.17, 0.16), (-0.66, 0.17, -0.12)))):
        bb.beam(m, det, "tison_%d" % i, a, b, 0.09, 0.09, mat="char", end_mat="char")
    pu = m.bone("pulse_0")
    for i, (x, z, s, h) in enumerate(((-0.92, -0.08, 0.13, 0.07), (-0.8, 0.04, 0.1, 0.06), (-0.98, 0.1, 0.09, 0.05),
                                      (-0.76, -0.16, 0.08, 0.05))):
        m.box(pu, "glow_braise_%d" % i, x - s / 2, 0.1, z - s / 2, x + s / 2, 0.1 + h + 0.01 * i, z + s / 2, "glow_ember")
    # foyer qui couve sur le bout casse du plancher (visible de face, comme sur la planche)
    m.box(r, "tison_plancher", XL + 0.04, YF + 0.1, 0.02, XL + 0.36, YF + 0.17, 0.3, "char")
    m.box(pu, "glow_foyer_0", XL + 0.08, YF + 0.17, 0.08, XL + 0.26, YF + 0.25, 0.22, "glow_ember")
    m.box(pu, "glow_foyer_1", XL + 0.12, YF + 0.25, 0.11, XL + 0.2, YF + 0.31, 0.19, "glow_ember")


def canopy(m, r):
    """Armature de bache : quatre poteaux, longerons du toit en pente (bouts gauches eclates), traverses, perche
    tombee ; renvoie rien."""
    for nm, x, y0 in (("g", PL, 0.0), ("d", PR, YT - 0.02)):
        for side, z in (("av", PZ), ("ar", -PZ)):
            zz = z + (0.06 if (nm == "d" and side == "av") else 0.0)
            m.box(r, "poteau_%s_%s" % (nm, side), x - 0.07, y0, zz - 0.07, x + 0.07, ybeam(x) + 0.11, zz + 0.07,
                  {"all": "beam_v", "+y": "end"})
    for side, z in (("av", PZ + 0.03), ("ar", -PZ)):
        bb.beam(m, r, "longeron_toit_" + side, (RX0, RY0, z), (RX1 + (0.12 if side == "av" else 0.0), ybeam(RX1 + 0.12), z),
                0.16, 0.2, mat="beam", split_a=True, tip=0.14, seed=31 if side == "av" else 32)
    for nm, x in (("g", PL), ("d", PR)):
        m.box(r, "traverse_" + nm, x - 0.09, ybeam(x) - 0.02, -PZ - 0.2, x + 0.09, ybeam(x) + 0.11, PZ + 0.25,
              {"all": "beam", "+z": "end", "-z": "end"})
    # perche du toit tombee en travers dans la caisse (bout eclate)
    dp = m.bone("detail_perche")             # piece fine : masquee au loin
    bb.beam(m, dp, "perche_tombee", (PR + 0.16, ybeam(PR) + 0.1, 0.12), (0.3, YF + 0.16, -0.1), 0.11, 0.11, mat="beam",
            split_b=True, tip=0.12, seed=33)
    # liens de corde aux coins
    for i, (x, z) in enumerate(((PL, PZ), (PR, PZ + 0.06))):
        m.box(r, "lien_%d" % i, x - 0.09, ybeam(x) - 0.24, z - 0.09, x + 0.09, ybeam(x) - 0.14, z + 0.09, "rope_h")


# coupe de la toile (z, hauteur au-dessus de l'axe des longerons) : pan arriere qui retombe, creux entre les longerons,
# remontee sur le longeron avant, pan qui retombe devant ; les lambeaux pendent sous ce dernier
SAG = ((-PZ - 0.32, -0.12), (-PZ - 0.15, 0.13), (-0.32, -0.06), (0.1, -0.15), (PZ + 0.08, 0.13), (PZ + 0.26, -0.07))
SAG_MATS = ("sheet_droop", "sheet_a", "sheet_b", "sheet_c", "sheet_droop")


def cloth(m, r):
    """Toile AFFAISSEE : cinq pans plans inclines (retombee arriere, creux en deux pans, remontee, retombee avant),
    puis sept lambeaux serres qui se chevauchent et ondulent devant (wave_0..wave_4, wave_7, wave_8), un sur le cote
    gauche (wavez_5), un derriere (wave_6)."""
    cx = (PL + PR) / 2
    W = PR - PL + 0.38
    for k in range(len(SAG) - 1):
        (za, da), (zb, db) = SAG[k], SAG[k + 1]
        L = math.hypot(zb - za, db - da)
        th = math.degrees(math.atan2(-(db - da), zb - za))
        R = bb.rz(SLOPE) @ bb.rx(th)
        if k == len(SAG) - 2:           # retombee avant : bord dechire en bas (image retournee)
            R = R @ bb.ry(180.0)
        c = (cx, ybeam(cx) + (da + db) / 2, (za + zb) / 2)
        m.plane(r, "toile_pan_%d" % k, "+y", c[0] - W / 2, c[1], c[2] - L / 2, c[0] + W / 2, c[1], c[2] + L / 2,
                SAG_MATS[k], rot=R)
    zf = SAG[-1][0] + 0.03
    mats = ("canvas_a", "canvas_f", "canvas_c", "canvas_g", "canvas_e", "canvas_b", "canvas_d")
    lens = (0.95, 0.7, 1.02, 0.6, 0.86, 0.55, 0.8)
    bones = (0, 1, 2, 3, 4, 7, 8)
    for k in range(7):                  # lambeaux serres : 0.46 de large, chevauchement 0.08, un sur deux 1/48 devant
        x0 = PL - 0.16 + 0.38 * k
        x1 = x0 + 0.46
        top = ybeam((x0 + x1) / 2) + SAG[-1][1] + 0.04
        bb.strip(m, bones[k], x0, x1, top, lens[k], zf + 0.021 * (k % 2), mats[k])
    # cote gauche (wavez_5) et lambeau arriere (wave_6)
    bb.strip(m, 5, -PZ - 0.1, PZ - 0.1, ybeam(PL) + 0.1, 0.72, PL - 0.09 - 0.035, "canvas_side", axis="x")
    bb.strip(m, 6, -0.7, -0.05, ybeam(-0.37) + SAG[0][1] + 0.02, 0.55, SAG[0][0] - 0.03, "canvas_back")
    return cx


def props(m, r, rng):
    det = m.detail
    # caisse eventree a gauche (devant le poteau), caisse ouverte a droite
    bl = m.bone("caisse_g", pivot=(-1.86, 0.0, 0.2), rot=bb.ry(-8.0))
    bb.crate(m, bl, "caisse_g", -2.14, -1.56, 0.0, 0.5, -0.06, 0.46, broken=(-2.0, -1.72, 0.14, 0.42))
    br = m.bone("caisse_d", pivot=(1.62, 0.0, 0.78), rot=bb.ry(10.0))
    bb.crate(m, br, "caisse_d", 1.32, 1.92, 0.0, 0.46, 0.52, 1.02, plank="crate_v", open_top=True, rivets=False)
    bb.goods(m, br, "caisse_d_contenu", (1.62, 0.77), 3, 0.14, 0.1, seed=5, kinds=("cabbage", "apple", "apple"))
    for b in m.boxes[-3:]:
        b.lo[1] += 0.34
        b.hi[1] += 0.34
    # sac couche contre la caisse gauche
    bs = m.bone("sac", pivot=(-1.35, 0.0, 0.62), rot=bb.ry(28.0))
    bb.sack(m, bs, "sac", (-1.35, 0.0, 0.62), 0.32, 0.42, 0.26)
    # tas de pierres devant a gauche
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate((
            (-0.9, 0.86, 0.4, 0.28, 0.32, 12, "block"), (-0.52, 0.98, 0.3, 0.2, 0.26, -20, "block_g"),
            (-1.22, 1.02, 0.3, 0.18, 0.26, 35, "block"), (-0.84, 1.2, 0.22, 0.14, 0.2, 50, "block_g"),
            (-0.22, 0.86, 0.18, 0.12, 0.16, 8, "block"), (0.92, 1.12, 0.2, 0.12, 0.16, -30, "block_g"))):
        bb.rock(m, r if i < 3 else det, "pierre_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    bb.rock(m, det, "pierre_haut", (-0.86, 0.88), (0.22, 0.14, 0.2), yaw=-14, mat="block_moss", y=0.25)
    # lance brisee plantee a gauche (le bout casse, eclate, dans la terre), fer acere en haut, chiffon noue dessous
    la, ld = np.array([-2.12, 0.03, 0.86]), np.array([0.14, 1.25, -0.14])
    ld = ld / np.linalg.norm(ld)
    lc = la + ld * 0.86
    bb.beam(m, r, "lance", la, lc + ld * 0.035, 0.075, 0.075, mat="beam_l", split_a=True, tip=0.1, seed=41, ground=True)
    lh = m.bone("lance_fer", pivot=tuple(lc), rot=bb.up_frame(ld))
    bb.spear_head(m, lh, "lance", lc[0], lc[1], lc[2], 0.4)
    m.box(r, "lance_chiffon", -2.1, 0.7, 0.716, -1.976, 0.82, 0.84, "cloth_s")
    m.box(r, "lance_chiffon_noeud", -2.08, 0.82, 0.736, -1.996, 0.86, 0.82, "rope_h")
    # foin et herbes sur la ridelle, touffes au sol
    for i, (x, z, s, k) in enumerate(((0.9, 0.0, 0.42, "straw"), (1.3, -0.2, 0.38, "grass_dry"), (0.55, -0.3, 0.3, "straw"))):
        bb.grass(m, "foin_%d" % i, (x, YF + 0.1, z), s, yaw=rng.uniform(0, 90), kind=k)
    for i, (x, z, s, k) in enumerate(((-1.95, 0.6, 0.3, "grass_a"), (2.0, 0.6, 0.32, "grass_b"), (1.2, 0.95, 0.24, "grass_c"),
                                      (-0.2, 1.05, 0.26, "grass_a"), (0.5, -0.95, 0.3, "grass_b"), (-2.0, -0.5, 0.28, "grass_dry"),
                                      (1.95, -0.6, 0.3, "grass_a"), (-1.2, 0.95, 0.22, "grass_c"))):
        bb.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    bb.debris(m, "terre", -0.3, 0.6, 1.9, 0.5, n=10, seed=51, mats=("soil", "stone", "soil"), hmax=1.25)
    bb.goods(m, det, "marchandises", (0.0, 1.1), 5, 0.5, 0.1, seed=52, kinds=("apple", "carrot", "cabbage", "apple", "cheese"))


def build():
    m = bb.Model(NAME)
    r = m.root
    rng = random.Random(139)
    bed(m, r)
    collapsed(m, r, rng)
    kw = dict(th=3 * P, rim=3.5 * P, spokes=8, R=bb.rx(-3.0), broken={2: 0.5})
    cy = 0.68
    cy -= bb.wheel_low((AX, cy, ZF + 0.16), 0.56, **kw) - 0.004
    bb.wheel(m, r, "roue_av", (AX, cy, ZF + 0.16), 0.56, **kw)
    kb = dict(th=3 * P, rim=4 * P, spokes=8, R=bb.rx(4.0), skip_rim=(5, 6), skip_spoke=(3, 4), phase=20.6, backing=True)
    cb = 0.68
    cb -= bb.wheel_low((AX, cb, ZB - 0.16), 0.56, **kb) - 0.004
    bb.wheel(m, r, "roue_ar", (AX, cb, ZB - 0.16), 0.56, **kb)
    canopy(m, r)
    cloth(m, r)
    props(m, r, rng)
    m.fx("fx_cartsmoke_0", (-0.86, 0.3, -0.02))
    m.fx("fx_cartsmoke_1", (-0.4, 1.0, 0.1))
    m.fx("fx_cartsmoke_2", (-1.1, 2.0, 0.0))
    # colliders : caisse, partie effondree basse, poteaux et caisses (rien pour la toile ni les petits objets)
    m.collide((XL, 0.0, ZB - 0.1, XR + 0.1, YT, ZF + 0.1))
    m.collide((-1.4, 0.0, -0.6, XL, 0.6, 0.7))
    m.collide((-2.14, 0.0, -0.1, -1.54, 0.52, 0.5))
    m.collide((1.3, 0.0, 0.5, 1.94, 0.46, 1.04))
    for x in (PL, PR):
        for z in (PZ, -PZ):
            m.collide((x - 0.08, 0.0, z - 0.08, x + 0.08, ybeam(x), z + 0.08))
    return m


def main():
    return bb.finish(build(), light=0, required=REQUIRED, variants=bb.VARIANTS, yaw=-22, pitch=20)


if __name__ == "__main__":
    main()
