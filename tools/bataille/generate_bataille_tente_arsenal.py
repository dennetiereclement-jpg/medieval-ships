"""bataille_tente_arsenal (1.40.0, groupe I, 6 couleurs) : tente d'arsenal (case 10 de siege.png).

Tente ouverte a pignon : haut poteau central avant (chapiteau a croisillon de fer, fleuron dore, fanion a queue
d'aronde), faitiere jusqu'au poteau du fond, deux versants de toile blanc sale (beige sur « blanc ») a bande de la
couleur de la faction pres de l'ourlet, qui s'AFFAISSENT entre la faitiere et les poteaux d'angle (trois pans par
versant, doublure sombre), bords avant dechires en dents qui pendent ; poteaux d'angle equarris a chapiteau et
haubans de chaine de laiton ; fond a bandes verticales faction / blanc sale (sombre dedans) et pignon triangulaire.
Dedans : deux rateliers de lances (fers d'acier), grand bouclier peint (couleur de la faction, croix doree, bordure
d'acier) appuye devant, deux boucliers pendus au fond, caisse ouverte d'ou sortent une hache et une masse, caisses
herbues, caisse portant un heaume, tonneau, lanterne suspendue a la faitiere ; herbes, cailloux.
Tente ~5.5 x 3.9 x 3.6 blocs (etendue 6.4 x 3.9 x 4 avec les haubans, les piquets et la caisse de droite). Os : wave_0 / wave_1 (fanion en chaine), sway_0 (lanterne) + flicker_0, fx_flame_0.
Lumiere cuite : degrade orange autour de la lanterne (sol, fond, dessous des versants, caisses, rateliers). light 11.
Collisions : poteaux, rateliers, caisses, tonneau (on entre sous la tente).
    python3 tools/bataille/generate_bataille_tente_arsenal.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_i as bi  # noqa: E402

P = bi.P
NAME = "bataille_tente_arsenal"
REQUIRED = ("wave_0", "wave_1", "sway_0", "flicker_0", "fx_flame_0")
ZF, ZB = 1.2, -1.7              # avant / fond
XE, YE = 2.42, 2.42             # avant-toits (x = +-XE)
YR = 3.2                        # faitiere
SAG = 0.22
HOOK = (0.0, YR - 0.08, -0.35)
LEAN = (7.0, 2.0, 3.0)          # inclinaison des lances des rateliers (reglage sans enclave parasite a l'audit)
JIGGLE = 40
SOURCES = ({"p": (HOOK[0], 2.15, HOOK[2]), "r": 2.8, "k": 1.05},)


def build():
    m = bi.Model(NAME)
    r = m.root
    rng = random.Random(10)
    # --- poteaux, faitiere, entrait du fond, haubans
    bi.post(m, r, "poteau_c", 0.0, ZF, 3.58, w=0.26, cap_y=YR - 0.2, finial="fleuron", collars=(1.4,))
    bi.post(m, r, "poteau_cf", 0.0, ZB, 3.2, w=0.22, finial=None, foot=False)
    for sx, nm in ((-1, "g"), (1, "d")):
        bi.post(m, r, "poteau_%s" % nm, sx * XE, ZF - 0.05, 2.78, w=0.24, cap_y=YE - 0.12, finial="knob")
        bi.post(m, r, "poteau_%sf" % nm, sx * XE, ZB + 0.05, 2.5, w=0.2, finial=None, foot=False)
        bi.chain_line(m, m.detail, "chaine_%s" % nm, (sx * (XE + 0.14), YE, ZF - 0.05), (sx * (XE + 0.5), 0.12, ZF + 0.42),
                      sag=0.05)
        bi.stake(m, r, "piquet_%s" % nm, sx * (XE + 0.52), ZF + 0.44, yaw=20)
    bi.rod(m, r, "faitiere", (0.0, YR + 0.02, ZF - 0.1), (0.0, YR + 0.02, ZB + 0.08), w=0.13, mat="beam_h")
    m.beam(r, "entrait", -XE + 0.1, 2.25, ZB - 0.05, XE - 0.1, 2.37, ZB + 0.07)
    bi.pennant(m, "fanion", (0.14, 3.55, ZF), 0, length=0.95, h=0.4)
    # --- versants affaisses : toile blanc sale a bande de la faction, doublure sombre
    for sx in (-1, 1):
        pts = bi.sag_points((sx * (XE + 0.12), YE - 0.04, 0.0), (0.0, YR + 0.1, 0.0), SAG, 3)
        for i in range(3):
            p0, p1 = pts[i], pts[i + 1]
            up = p1 - p0
            R = bi.basis((0, 0, -1.0 * sx), up)
            Nn = R[:, 2] if R[1, 2] > 0 else -R[:, 2]
            cc = (p0 + p1) / 2 + np.array([0, 0, (ZF + ZB) / 2 + 0.04])
            Lseg = float(np.linalg.norm(up)) + 0.06
            v0, v1 = (2 - i) / 3.0, (3 - i) / 3.0
            m.sprite(r, "versant_%d_%d" % (sx > 0, i), tuple(cc), ZF - ZB + 0.3, Lseg, R, "cut_canvas", sub=(0, v0, 1, v1))
            m.sprite(r, "versant_%d_%d_dessous" % (sx > 0, i), tuple(cc - Nn * 0.03), ZF - ZB + 0.3, Lseg, R,
                     "cut_canvas_in", sub=(0, v0, 1, v1))
        # bord avant : dents dechirees qui pendent sous la ligne affaissee
        fp = bi.sag_points((sx * (XE + 0.14), YE - 0.02, ZF + 0.22), (0.0, YR + 0.08, ZF + 0.22), SAG, 3)
        for i in range(3):
            a, b = (fp[i], fp[i + 1]) if sx < 0 else (fp[i + 1], fp[i])
            bi.valance(m, r, "bord_%d_%d" % (sx > 0, i), a, b, 2, 0.5, "cut_val_b", zoff=0.025)
    # --- fond : paroi rayee (sombre dedans) et pignon triangulaire
    m.plane_xy(r, "fond", -XE + 0.05, 0.03, XE - 0.05, YE - 0.05, ZB - 0.02, "cut_swall_in")
    m.plane_xy(r, "fond_ext", -XE + 0.05, 0.03, XE - 0.05, YE - 0.05, ZB - 0.05, "cut_swall")
    R = bi.basis((1, 0, 0), (0, 1, 0))
    m.sprite(r, "pignon", (0.0, (YE + YR) / 2 - 0.02, ZB - 0.0), 2 * XE + 0.2, YR - YE + 0.1, R, "cut_cone_up_ib")
    m.sprite(r, "pignon_ext", (0.0, (YE + YR) / 2 - 0.02, ZB - 0.03), 2 * XE + 0.2, YR - YE + 0.1, R, "cut_cone_up_b")
    # --- lanterne suspendue a la faitiere
    bi.lantern(m, r, "lanterne", HOOK, 0, scale=1.1, hang=True, chain=0.5)
    # --- rateliers et lances
    for k, (x0, x1, z) in enumerate(((-1.38, -0.3, -0.25), (0.42, 1.5, -0.4))):
        bi.rack(m, r, "ratelier_%d" % k, x0, x1, z, h=0.95, bars=(0.82,))
        for j in range(3):
            x = x0 + 0.22 + j * (x1 - x0 - 0.44) / 2
            base = (x, 0.0, z + 0.14)
            fr = bi.Frame(base, bi.rot(x=-LEAN[0] - LEAN[1] * j, z=LEAN[2] * (j - 1)))
            with m.prop("lance_%d_%d" % (k, j)):
                bi.spear(m, r, "lance_%d_%d" % (k, j), (x, 0.03, z + 0.14), 2.15 + 0.1 * (j % 2), frame=fr)
    # grand bouclier appuye devant le ratelier de droite
    fr = bi.Frame((0.98, 0.0, 0.3), bi.rot(x=-14, y=-8))
    with m.prop("bouclier"):
        bi.shield(m, r, "bouclier", (0.98, 0.03, 0.3), 0.74, 1.0, frame=fr)
    # boucliers pendus au fond
    for k, x in enumerate((-1.75, 1.85)):
        fr = bi.Frame((x, 1.1, ZB + 0.12), bi.rot(x=-6, z=4 * (1 - 2 * k)))
        bi.shield(m, r, "bouclier_fond_%d" % k, (x, 1.1, ZB + 0.12), 0.58, 0.78, th=0.08, frame=fr)
    # caisse ouverte : hache et masse
    bi.box_crate(m, r, "caisse_armes", (-2.05, 0.0, 0.2), (-1.35, 0.58, 0.78), lid=False)
    fr = bi.Frame((-1.85, 0.3, 0.45), bi.rot(z=14, x=-6))
    with m.prop("hache"):
        m.box(r, "hache_manche", -1.885, 0.3, 0.42, -1.815, 1.18, 0.48, {"all": "beam_v", "+y": "end"}, frame=fr)
        m.box(r, "hache_fer", -1.85, 0.98, 0.425, -1.62, 1.2, 0.475, {"all": "steel_s", "+x": "blade", "-x": "blade"},
              frame=fr)
    fr = bi.Frame((-1.58, 0.3, 0.55), bi.rot(z=-12, x=8))
    with m.prop("masse"):
        m.box(r, "masse_manche", -1.615, 0.3, 0.52, -1.545, 1.05, 0.58, {"all": "beam_v", "+y": "end"}, frame=fr)
        m.box(r, "masse_tete", -1.66, 1.02, 0.47, -1.5, 1.18, 0.63, "iron", frame=fr)
    # caisses herbues, caisse au heaume, tonneau
    bi.box_crate(m, r, "caisse_g", (-2.95, 0.0, 0.55), (-2.45, 0.45, 1.05))
    bi.box_crate(m, r, "caisse_d0", (1.6, 0.0, -0.05), (2.25, 0.5, 0.55), yaw=-6)
    bi.box_crate(m, r, "caisse_d1", (2.62, 0.0, 0.62), (3.08, 0.42, 1.08), yaw=10)
    bi.box_crate(m, r, "caisse_heaume", (1.55, 0.0, -1.45), (2.1, 0.55, -0.95), yaw=15)
    with m.prop("heaume"):
        bi.helmet(m, r, "heaume", (1.82, 0.55, -1.2), 0.17, 0.26)
    bi.tonneau(m, r, "tonneau", (-1.95, 0.0, -1.15), r=0.3, h=0.82)
    for i, (x, z, h) in enumerate(((-2.8, 0.7, 0.45), (-2.6, 0.95, 0.45), (-1.9, 0.35, 0.58), (-1.5, 0.7, 0.58),
                                   (1.75, 0.3, 0.5), (2.05, 0.1, 0.5), (2.8, 0.8, 0.42))):
        bi.grass(m, r, "herbe_caisse_%d" % i, (x, h, z), h=0.22, w=0.3, rng=rng)
    # --- sol : terre, herbes, cailloux
    bi.patch(m, r, "sol_terre", (0.0, -0.2), 5.2, 3.6, y=0.012, mat="cut_patch_dirt")
    bi.patch(m, r, "sol_herbe_g", (-2.6, 1.5), 1.0, 0.7, y=0.018)
    bi.patch(m, r, "sol_herbe_d", (2.7, 1.5), 1.0, 0.7, y=0.019, flip=True)
    bi.scatter_grass(m, r, "herbe", ((-2.75, 1.55), (-1.0, 1.6), (0.55, 1.65), (2.4, 1.6), (-2.85, -1.2), (2.85, -1.1),
                                     (1.5, 1.5), (-0.45, 0.9), (0.3, 0.95)), rng)
    for i, (x, z) in enumerate(((-0.6, 1.5), (0.9, 1.55), (1.9, 1.7), (-1.6, 1.65))):
        bi.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.06, 0.1), rng)
    # --- collisions
    m.collide((-0.15, 0.0, ZF - 0.15, 0.15, 3.58, ZF + 0.15))
    m.collide((-0.12, 0.0, ZB - 0.12, 0.12, 3.2, ZB + 0.12))
    for sx in (-1, 1):
        m.collide((sx * XE - 0.14, 0.0, ZF - 0.19, sx * XE + 0.14, 2.78, ZF + 0.09))
        m.collide((sx * XE - 0.12, 0.0, ZB - 0.07, sx * XE + 0.12, 2.5, ZB + 0.17))
    m.collide((-1.46, 0.0, -0.58, -0.22, 0.95, 0.1))
    m.collide((0.34, 0.0, -0.73, 1.58, 0.95, -0.05))
    m.collide((-2.05, 0.0, 0.2, -1.35, 0.58, 0.78))
    m.collide((-2.95, 0.0, 0.55, -2.45, 0.45, 1.05))
    m.collide((1.6, 0.0, -0.05, 2.25, 0.5, 0.55))
    m.collide((2.62, 0.0, 0.62, 3.08, 0.42, 1.08))
    m.collide((1.55, 0.0, -1.45, 2.1, 0.55, -0.95))
    m.collide((-2.25, 0.0, -1.45, -1.65, 0.82, -0.85))
    return m


def main():
    return bi.finish(build(), light=11, required=REQUIRED, sources=SOURCES, yaw=-10, pitch=16, zoom=0.62,
                     max_cubes=400, jiggle=JIGGLE)


if __name__ == "__main__":
    main()
