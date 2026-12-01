"""necro_charrette_brisee (1.37.0, groupe D) : charrette brisee (case 1 de necro2.png).

Caisse de charrette en planches vieillies, INCLINEE (os statique tourne : l'arriere gauche releve sur une roue
cassee, l'avant droit vers le brancard), cornieres et ridelles gris violace qui depassent, planches cassees ;
grande roue avant droite a 8 rayons (jante octogonale, moyeu, chapeau d'essieu), roue arriere, roue avant gauche
brisee et penchee ; brancard pose au sol ; tissu dechire de la couleur de la variante jete sur la ridelle (os wave_0)
et chiffon a l'arriere (wave_1) ; mousse qui coule de la ridelle ; squelette au sol (grand crane, petit crane, cotes,
vertebres, femurs), borne de pierre, debris bas irreguliers et touffes d'herbe (pas de plateforme).
~4.5 x 2.2 x 2.4 blocs. Os : wave_0, wave_1, fx_soul_0 ; only_<variante>_* (traces : runes, sang, poison, givre).
    python3 tools/necro/generate_necro_charrette_brisee.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_charrette_brisee"
REQUIRED = ("wave_0", "wave_1", "fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_poison",
            "only_spectral_givre")
TILT = -13.0
PIV = np.array([0.95, 0.55, 0.0])
X0, X1 = -1.75, 1.45          # longueur de la caisse (repere non incline)
ZF, ZB = 0.6, -0.6            # faces avant / arriere des ridelles
YF, YT = 0.62, 1.45           # dessous du plancher, haut des ridelles


def world(p):
    return nd.placed(nd.rz(TILT), PIV, p)


def body(m, cb):
    """Caisse dans l'os incline cb (coordonnees non inclinees)."""
    out = {}
    out["plancher"] = m.box(cb, "plancher", X0 + 0.02, YF, ZB + 0.06, X1 - 0.08, YF + 0.12, ZF - 0.06,
                            {"all": "wood", "+y": "wood_d"})
    m.box(cb, "longeron_av", X0 + 0.02, YF - 0.1, ZF - 0.2, X1 - 0.06, YF, ZF - 0.08, "wood_d")
    m.box(cb, "longeron_ar", X0 + 0.02, YF - 0.1, ZB + 0.08, X1 - 0.06, YF, ZB + 0.2, "wood_d")
    # ridelle avant : trois planches (celle du milieu cassee), relief de 1/2 px
    ys = (YF + 0.12, YF + 0.39, YF + 0.64, YT)
    out["av0"] = m.box(cb, "ridelle_av0", X0 + 0.06, ys[0], ZF - 0.1, X1 - 0.06, ys[1], ZF, "wood")
    m.box(cb, "ridelle_av1a", X0 + 0.06, ys[1], ZF - 0.1, -1.5, ys[2], ZF - P / 2, "wood")
    m.box(cb, "ridelle_av1b", -1.27, ys[1], ZF - 0.1, X1 - 0.06, ys[2], ZF - P / 2, "wood")
    m.box(cb, "eclat_av1", -1.5, ys[1], ZF - 0.1, -1.39, ys[1] + 0.12, ZF - P, "wood")
    out["av2"] = m.box(cb, "ridelle_av2", X0 + 0.06, ys[2], ZF - 0.1, 1.18, ys[3], ZF, "wood")
    m.box(cb, "ridelle_av2_bout", 1.18, ys[2], ZF - 0.1, X1 - 0.06, ys[3] - 0.1, ZF - P / 2, "wood")
    # ridelle arriere
    out["ar0"] = m.box(cb, "ridelle_ar0", X0 + 0.06, ys[0], ZB, X1 - 0.06, ys[1], ZB + 0.1, "wood")
    m.box(cb, "ridelle_ar1", X0 + 0.06, ys[1], ZB + P / 2, X1 - 0.06, ys[2], ZB + 0.1, "wood")
    out["ar2"] = m.box(cb, "ridelle_ar2", X0 + 0.06, ys[2], ZB, 1.05, ys[3], ZB + 0.1, "wood")
    m.box(cb, "ridelle_ar2_bout", 1.05, ys[2], ZB + P / 2, X1 - 0.06, ys[3] - 0.12, ZB + 0.1, "wood")
    # bouts (gauche haut, droit plus bas et casse)
    out["bout_g"] = m.box(cb, "bout_g", X0, YF + 0.12, ZB + 0.1, X0 + 0.1, YT, ZF - 0.1, "wood_v")
    m.box(cb, "bout_d", X1 - 0.1, YF + 0.12, ZB + 0.1, X1, YT - 0.28, ZF - 0.1, "wood_v")
    # cornieres gris violace (depassent en haut) et ridelles verticales
    for i, (x, z, h, nm) in enumerate(((X0 - 0.04, ZF - 0.04, 0.3, "g_av"), (X0 - 0.04, ZB + 0.04, 0.26, "g_ar"),
                                       (X1 + 0.02, ZF - 0.04, 0.14, "d_av"), (X1 + 0.02, ZB + 0.04, 0.2, "d_ar"))):
        sz = 0.2 if i < 2 else 0.17
        out["corniere_" + nm] = m.box(cb, "corniere_" + nm, x - sz / 2, YF - (0.06 if i < 2 else 0.25), z - sz / 2,
                                      x + sz / 2, YT + h, z + sz / 2, "wood_p")
    for i, (x, h, mat) in enumerate(((-0.66, 0.3, "wood_p"), (0.84, 0.12, "wood"), (1.33, 0.22, "wood_p"))):
        out["ridelle_v%d" % i] = m.box(cb, "ridelle_v%d" % i, x - 0.08, YF - 0.02, ZF, x + 0.08, YT + h, ZF + 0.08, mat)
        m.box(cb, "ridelle_v%d_ar" % i, x - 0.07, YF - 0.02, ZB - 0.07, x + 0.07, YT + h * 0.6, ZB, mat)
    # blocs de la tete gauche (gros blocs gris violace de la planche)
    m.box(cb, "tete_g0", X0 - 0.12, YT - 0.32, -0.42, X0 + 0.04, YT - 0.02, -0.04, "wood_p")
    m.box(cb, "tete_g1", X0 - 0.1, YT - 0.66, 0.04, X0 + 0.04, YT - 0.38, 0.4, "wood_p")
    # ferrures
    m.box(cb, "ferrure_0", -1.3, ys[1] - 0.05, ZF, -1.18, ys[1] + 0.07, ZF + 0.04, "iron")
    return out


def skeleton(m, rng):
    det = m.detail
    nd.debris(m, "terre_squelette", -0.95, 1.1, 1.0, 0.42, n=9, seed=13, mats=("soil", "soil", "soil", "stone"), hmax=1.25)
    nd.skull(m, m.root, "crane", (-0.68, 0.0, 1.04), 0.6, yaw=18.0)
    nd.skull(m, m.root, "crane_p", (-0.06, 0.0, 1.3), 0.4, yaw=-16.0)
    nd.ribcage(m, det, "cage", (-1.36, 0.0, 0.98), yaw=12.0, n=4, w=0.58, h=0.3, step=0.11)
    nd.long_bone(m, det, "femur", (-1.82, 0.0, 1.36), 0.62, 0.09, yaw=8.0)
    nd.long_bone(m, det, "os_p0", (-0.36, 0.0, 1.5), 0.36, 0.06, yaw=68.0)
    nd.long_bone(m, det, "os_p1", (0.42, 0.0, 1.34), 0.36, 0.06, yaw=-24.0)
    nd.long_bone(m, det, "os_p2", (-1.06, 0.0, 1.56), 0.28, 0.055, yaw=-40.0)


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(1)
    cb = m.bone("caisse", pivot=tuple(PIV), rot=nd.rz(TILT))
    parts = body(m, cb)
    # tissu : partie posee sur la ridelle (os incline), partie qui pend (os wave_0, a la verticale)
    m.plane(cb, "tissu_dessus", "+y", -0.4, YT + 1.0 / 32, ZF - 0.13, 0.66, YT + 1.0 / 32, ZF + 0.02, "cloth_top")
    top_l = world((-0.4, YT, ZF))[1]
    w0 = m.bone("wave_0", pivot=(0.13, top_l + 0.01, ZF + 0.05))
    m.plane(w0, "tissu", "+z", -0.4, top_l + 0.01 - 1.5, ZF + 0.05, 0.66, top_l + 0.01, ZF + 0.05, "cloth_cart")
    # chiffon accroche a l'arriere
    ytop = world((-0.9, YT, ZB))[1]
    w1 = m.bone("wave_1", pivot=(-0.9, ytop, ZB - 0.04))
    m.plane(w1, "chiffon", "+z", -1.15, ytop - 0.62, ZB - 0.04, -0.65, ytop, ZB - 0.04, "cloth_rag")
    m.plane(cb, "chiffon_dessus", "+y", -1.15, YT + 1.0 / 32, ZB - 0.02, -0.65, YT + 1.0 / 32, ZB + 0.12, "cloth_top")
    # mousse qui coule de la ridelle avant (os incline) et coussins de mousse
    nd.moss_drip(m, "mousse_av", "+z", -0.98, YT + 0.04, ZF + 0.1, 0.62, 0.36, "moss_drip_l", bone=cb)
    nd.moss_drip(m, "mousse_av2", "+z", -0.4, YT + 0.02, ZF + 0.1, 0.32, 0.18, "moss_drip_b", bone=cb)
    nd.moss_drip(m, "mousse_ar", "+z", 0.2, YT + 0.02, ZB - 0.1, 0.4, 0.3, "moss_drip", bone=cb)
    for nm in ("corniere_g_av", "ridelle_v0"):
        nd.moss_cap(m, "mousse_" + nm, parts[nm], cover=1.0, th=1.5 * P, bone=cb)
    m.box(cb, "mousse_haut_av", -1.0, YT - P / 2, ZF - 0.13, -0.52, YT + 1.5 * P, ZF + 0.02, "moss")
    m.box(cb, "mousse_haut_g", X0 - 0.02, YT - P / 2, -0.5, X0 + 0.12, YT + 1.5 * P, 0.1, "moss")
    # roues : grande roue avant a rayons, roue gauche a rayons cassee (os detail), moyeu arriere
    nd.wheel(m, r, "roue_av", (0.95, 0.73, 0.86), 0.56, th=3 * P, rim=3.5 * P, hub=0.19, mat="wood_l", n_rim=12)
    nd.wheel(m, m.detail, "roue_cassee", (-1.52, 0.56, 0.74), 0.44, th=3 * P, rim=3 * P, hub=0.17, n_rim=12,
             skip_rim=(8, 9, 10), skip_spoke=(5, 6), R=nd.rx(-14.0), mat="wood_d", hub_mat="wood_d", phase=8.0)
    # dessous de la caisse dans l'ombre (vu entre les rayons, comme sur la planche) : gradins dans le repere incline
    sT, cT = math.sin(math.radians(TILT)), math.cos(math.radians(TILT))
    for i, (xa, xb) in enumerate(((0.08, 0.44), (0.44, 0.8), (0.8, 1.16), (1.16, 1.5))):
        yb = PIV[1] + (0.02 - PIV[1] - (xb - PIV[0]) * sT) / cT
        m.box(cb, "dessous_%d" % i, xa, yb, 0.458 + 0.004 * (i % 2), xb, YF, 0.498 - 0.004 * (i % 2), "wood_d")
    m.box(r, "moyeu_ar", 0.86, 0.62, -0.84, 1.04, 0.8, -0.72, "wood_d")
    m.box(r, "essieu_bout", 0.91, 0.67, -0.92, 0.99, 0.75, -0.84, "iron")
    # brancard pose au sol
    p0, p1 = np.array([1.42, 0.6]), np.array([2.16, 0.12])
    L = float(np.linalg.norm(p1 - p0))
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i, z in enumerate((0.3, -0.3)):
        c = ((p0 + p1) / 2).tolist() + [z]
        nd.rbox(m, r, "brancard_%d" % i, c, (L, 2.5 * P - i * P / 2, 2.5 * P - i * P / 2), "wood", nd.rz(ang))
    m.box(r, "traverse", 2.02, 0.0, -0.56, 2.3, 0.2, 0.56, "wood_p")
    m.box(r, "traverse_bout", 2.06, 0.2, 0.12, 2.26, 0.3, 0.46, "wood_p")
    # borne de pierre a gauche, squelette, debris et herbe
    m.box(r, "borne0", -2.22, 0.0, 0.4, -1.9, 0.3, 0.72, "block")
    borne1 = m.box(r, "borne1", -2.19, 0.3, 0.43, -1.93, 0.54, 0.69, "block_moss")
    skeleton(m, rng)
    nd.debris(m, "debris_a", -0.6, 0.85, 1.6, 0.55, n=12, seed=11)
    nd.debris(m, "debris_b", 1.2, 0.4, 0.9, 0.6, n=6, seed=12)
    for i, (x, z, s) in enumerate(((-2.0, 1.0, 0.36), (-1.65, 0.62, 0.3), (1.6, 1.0, 0.34), (2.15, 0.7, 0.3),
                                   (0.55, 1.25, 0.26), (-2.2, -0.2, 0.3), (1.7, -0.7, 0.3), (-0.4, -0.85, 0.28))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_b", "grass_c")[i % 3])
    # details propres a chaque variante (traces)
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_borne", borne1, "+z", 0.5, s=0.1)
    nd.rune(m, on, "rune_borne_f", borne1, "+x", 0.5, s=0.08)
    nd.puddle(m, on, "glow_flaque_rune", (-0.95, 0.72), 0.2, 0.1, "glow_rune")
    os_ = m.bone("only_sang_coulures")
    nd.puddle(m, os_, "flaque_sang", (-0.55, 0.72), 0.24, 0.12, "blood")
    for i, (fr, L) in enumerate(((0.28, 0.32), (0.66, 0.22))):
        nd.streak(m, os_, "sang_%d" % i, parts["av0"], "+z", fr, L, mat="blood", drop=0.05 * (i == 0),
                  top=parts["av0"].hi[1] - 0.02)
    oi = m.bone("only_impie_poison")
    nd.puddle(m, oi, "flaque_poison", (-0.6, 0.7), 0.22, 0.12, "poison")
    for i, (fr, L) in enumerate(((0.12, 0.28), (0.82, 0.24))):
        nd.streak(m, oi, "poison_%d" % i, parts["av0"], "+z", fr, L, mat="poison", drop=0.05 * (i == 1),
                  top=parts["av0"].hi[1] - 0.02)
    og = m.bone("only_spectral_givre")
    ogc = m.bone("only_spectral_givre_caisse", parent=cb)
    for nm in ("bout_g", "corniere_g_av", "corniere_g_ar"):
        nd.crust(m, ogc, "givre_" + nm, parts[nm], "frost", th=P * 0.75, cover=0.8, rng=rng)
    for i, x in enumerate((-1.3, -0.6, 0.75)):
        nd.icicle(m, ogc, "stalactite_%d" % i, (x, YF + 0.39, ZF + 0.04), 0.12 + 0.04 * (i % 2))
    nd.crust(m, og, "givre_borne", borne1, "frost", th=P, cover=0.9)
    m.fx("fx_soul_0", (-0.75, 0.62, 1.05))
    # colliders : caisse (deux boites qui suivent l'inclinaison), roues
    m.collide((-1.85, 0.0, -0.62, -0.2, 1.85, 0.62))
    m.collide((-0.2, 0.0, -0.62, 1.5, 1.6, 0.62))
    m.collide((0.3, 0.0, 0.66, 1.6, 1.4, 0.98))
    return m


def main():
    return nd.finish(build(), light=1, required=REQUIRED, yaw=-24, pitch=22)


if __name__ == "__main__":
    main()
