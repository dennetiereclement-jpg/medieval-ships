"""bataille_baliste_construction (1.41.0, groupe G) : baliste EN CONSTRUCTION (etat `construction` de l'engin).

La baliste de la 1.40.0 (memes pieces, memes textures, meme repere : generate_bataille_baliste) en cours de montage :
- affut complet sur ses quatre roues, fut et treuil (tambour encore nu, sans corde) ; cadre de l'arc monte avec
  ses echeveaux de corde nue, mais SANS bras ni corde d'arc ; un gabarit de bois ferme la fenetre du carreau ;
- ECHAFAUDAGE autour de l'avant : quatre perches, deux longrines ligaturees de corde, deux traverses hautes, un
  plateau de planches du cote droit, deux lisses basses ;
- les deux BRAS a monter reposent sur deux treteaux a gauche ;
- OUTILS : maillet, scie, marteau, ciseau sur un etabli de planches a droite, rouleau de corde ;
- CARREAUX dans une caisse ouverte (debout, pointes en haut) a l'avant gauche ; copeaux, chutes de bois, herbe.
Pas d'animation (ne tire jamais). Un seul atlas (bataille_g_rouge). ~4.2 x 2.5 x 3.8 blocs.
    python3 tools/bataille/generate_bataille_baliste_construction.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402
import generate_bataille_baliste as gb  # noqa: E402  (pieces et cotes de la baliste)

P = bg.P
NAME = "bataille_baliste_construction"
REQUIRED = ()


def bow_frame(m, r):
    """Cadre de l'arc monte, sans echeveaux : plaques de fer haut et bas, chevilles ; montants de la fenetre."""
    m.box(r, "cadre_bas", -0.62, gb.YS0 - 0.03, gb.ZF0, 0.62, 1.52, gb.ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    m.box(r, "cadre_haut", -0.62, 1.8, gb.ZF0, 0.62, 1.98, gb.ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    for s in (-1, 1):
        m.box(r, "fenetre_%d" % (s > 0), s * 0.15, gb.YS1 - 0.02, gb.ZF0 + 0.01, s * 0.38, 1.82, gb.ZF1 - 0.01, "beam_ov")
        # echeveau de corde nue (pas encore gaine ni tordu : les bras ne sont pas montes)
        m.box(r, "echeveau_%d" % (s > 0), s * 0.36, 1.5, gb.ZF0 - 0.02, s * 0.56, 1.82, gb.ZF1 + 0.02, "rope")
        for nm, y0, y1 in (("haut", 1.96, 2.03), ("bas", 1.28, gb.YS0 - 0.01)):
            m.box(r, "plaque_%s_%d" % (nm, s > 0), s * 0.33, y0, gb.ZF0 - 0.03, s * 0.59, y1, gb.ZF1 + 0.03, "iron_l")
    # piece de bois provisoire qui ferme la fenetre du carreau (gabarit de montage)
    m.box(r, "gabarit", -0.17, 1.5, gb.ZF0 - 0.04, 0.17, 1.82, gb.ZF1 + 0.04, {"all": "oak", "+x": "end_o", "-x": "end_o"})


def winch(m, r):
    """Treuil monte, tambour nu (sans corde), croisillons ; pas de griffe ni de cable."""
    bg.octo(m, r, "tambour", -0.36, 0.36, (gb.YW, gb.ZW), 0.11, "oak", "end_o")
    bg.octo(m, r, "axe", -0.6, 0.6, (gb.YW, gb.ZW), 0.035, "iron", inset=1.0 / 32)
    for s in (-1, 1):
        m.box(r, "manivelle_a_%d" % (s > 0), s * 0.46, gb.YW - 0.3, gb.ZW - 0.035, s * 0.56, gb.YW + 0.3, gb.ZW + 0.035,
              {"all": "beam_ol", "+y": "end_o", "-y": "end_o"})
        m.box(r, "manivelle_b_%d" % (s > 0), s * 0.48, gb.YW - 0.035, gb.ZW - 0.3, s * 0.54, gb.YW + 0.035, gb.ZW + 0.3,
              {"all": "beam_ol", "+z": "end_o", "-z": "end_o"})


def scaffold(m, r):
    """Echafaudage autour de l'avant : perches, longrines ligaturees, traverses, plateau a droite, lisses basses."""
    xs, zs = (-1.32, 1.32), (0.3, 1.62)
    top = 2.42
    for i, x in enumerate(xs):
        for k, z in enumerate(zs):
            m.box(r, "perche_%d%d" % (i, k), x - 0.06, 0.0, z - 0.06, x + 0.06, top, z + 0.06, {"all": "beam_ov", "+y": "end_o"})
    for i, x in enumerate(xs):                  # longrines le long de z, ligatures
        m.box(r, "longrine_%d" % i, x - 0.05 + 0.11 * (1 if x > 0 else -1), 1.86, zs[0] - 0.12,
              x + 0.05 + 0.11 * (1 if x > 0 else -1), 1.96, zs[1] + 0.2, {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
        for k, z in enumerate(zs):
            xo = x + 0.11 * (1 if x > 0 else -1)
            m.box(r, "ligature_%d%d" % (i, k), xo - 0.075, 1.83, z - 0.09, xo + 0.075, 1.99, z + 0.09, "rope_h")
    for k, z in enumerate(zs):                  # traverses hautes le long de x
        m.box(r, "traverse_h_%d" % k, xs[0] - 0.2, 2.2, z - 0.05 + 0.11 * (1 if k else -1), xs[1] + 0.2, 2.3,
              z + 0.05 + 0.11 * (1 if k else -1), {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    # plateau de planches du cote droit (sur la longrine et une traverse basse)
    x0, x1 = 0.86, 1.52
    m.box(r, "plateau_appui", x0 - 0.1, 1.78, zs[0] + 0.1, x0, 1.86, zs[1] - 0.1, {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
    for k in range(4):
        z0 = zs[0] + 0.06 + k * 0.34
        m.box(r, "plateau_%d" % k, x0 - 0.12, 1.96 + 0.01 * (k % 2), z0, x1 + 0.08, 2.02 + 0.01 * (k % 2), z0 + 0.32,
              {"all": "oak", "+x": "end_o", "-x": "end_o"}, ground=False)
    # lisses basses (contreventement) entre les perches de chaque cote, et le long de l'avant a gauche
    for i, x in enumerate(xs):
        xo = x - 0.11 * (1 if x > 0 else -1)
        m.box(r, "lisse_%d" % i, xo - 0.045, 0.86, zs[0] - 0.12, xo + 0.045, 0.95, zs[1] + 0.12,
              {"all": "beam_o", "+z": "end_o", "-z": "end_o"})


def trestle(m, r, name, x, z, h=0.62, w=0.7):
    """Treteau : barre haute le long de x, deux flasques de planche aux bouts (pieds pleins evases)."""
    m.box(r, name, x - w / 2, h - 0.1, z - 0.06, x + w / 2, h, z + 0.06, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    for i, sx in enumerate((-1, 1)):
        xc = x + sx * (w / 2 - 0.08)
        m.box(r, "%s_flasque%d" % (name, i), xc - 0.035, 0.0, z - 0.2, xc + 0.035, h - 0.1, z + 0.2,
              {"all": "oak", "+y": "end_o"})
        m.box(r, "%s_semelle%d" % (name, i), xc - 0.06, 0.0, z - 0.25, xc + 0.06, 0.07, z + 0.25,
              {"all": "beam_o", "+z": "end_o", "-z": "end_o"})


def waiting_arms(m, r):
    """Les deux bras a monter, poses sur deux treteaux a gauche (troncons, bagues de fer, pointes)."""
    xt = -1.9
    for k, z in enumerate((-0.95, -0.15)):
        trestle(m, r, "treteau_%d" % k, xt, z, h=0.8, w=0.42)
    for j, dx in enumerate((-0.11, 0.11)):
        a = np.array([xt + dx, 0.8 + 0.085, -1.3])
        b = np.array([xt + dx * 1.2, 0.8 + 0.075, 0.18])
        bm = bg.beam(m, r, "bras_attente_%d" % j, a, b, 0.17, 0.14 - 0.02 * j, mat="beam_ol", end_mat="end_o")
        for i, s in enumerate((0.45, 1.0)):
            bg.rbox(m, r, "bras_attente_%d_bague%d" % (j, i), a + bm["R"] @ np.array([s, 0, 0]),
                    (0.09, 0.17 + 0.04, 0.14 - 0.02 * j + 0.04), "iron_l", bm["R"])
        bg.rbox(m, r, "bras_attente_%d_pointe" % j, b + bm["R"] @ np.array([0.02, 0, 0]), (0.14, 0.21, 0.18 - 0.02 * j),
                {"all": "iron_l", "+x": "iron", "-x": "iron"}, bm["R"])


def workbench_tools(m, r):
    """Etabli de planches a droite avec les outils, rouleau de corde."""
    x0, x1, z0, z1, h = 1.2, 1.95, -1.55, -0.65, 0.66
    m.box(r, "etabli", x0, h - 0.08, z0, x1, h, z1, {"all": "oak", "+x": "end_o", "-x": "end_o"})
    for i, (x, z) in enumerate(((x0 + 0.08, z0 + 0.08), (x1 - 0.08, z0 + 0.08), (x0 + 0.08, z1 - 0.08), (x1 - 0.08, z1 - 0.08))):
        m.box(r, "etabli_pied%d" % i, x - 0.05, 0.0, z - 0.05, x + 0.05, h - 0.08, z + 0.05, {"all": "beam_ov", "+y": "end_o"})
    y = h
    # outils poses sur l'etabli (aucune paire de dessous coplanaire qui se recouvre) : maillet (manche releve sur sa
    # tete), marteau, scie (lame plate + poignee), ciseau
    bg.rbox(m, r, "maillet_tete", (1.33, y + 0.085, -1.36), (0.14, 0.17, 0.24), {"all": "oak_d", "+z": "end_o", "-z": "end_o"},
            bg.ry(25.0))
    bg.rbox(m, r, "maillet_manche", (1.55, y + 0.075, -1.27), (0.36, 0.05, 0.05), "beam_ol", bg.ry(25.0))
    bg.rbox(m, r, "marteau_manche", (1.42, y + 0.025, -0.95), (0.04, 0.05, 0.3), "beam_ol", bg.ry(-15.0))
    bg.rbox(m, r, "marteau_tete", (1.385, y + 0.02, -0.81), (0.16, 0.1, 0.06), "iron", bg.ry(-15.0))
    bg.rbox(m, r, "scie_lame", (1.8, y + 0.02, -1.02), (0.09, 0.04, 0.36), "steel", np.eye(3))
    bg.rbox(m, r, "scie_poignee", (1.8, y + 0.025, -0.8), (0.13, 0.09, 0.12), "oak_d", np.eye(3))
    bg.rbox(m, r, "ciseau", (1.76, y + 0.012, -1.44), (0.035, 0.06, 0.22), "steel_d", bg.ry(70.0))
    # rouleau de corde au pied de l'etabli
    m.box(r, "rouleau_corde", 1.45, 0.0, -0.48, 1.75, 0.14, -0.18, {"all": "rope_h", "+y": "rope"})
    m.box(r, "rouleau_corde_b", 1.49, 0.0, -0.52, 1.71, 0.1, -0.14, {"all": "rope_h", "+y": "rope"})


def bolts_crate(m, r):
    """Carreaux neufs debout dans une caisse ouverte a l'avant gauche."""
    bg.crate(m, r, "caisse", -1.15, -0.62, 0.0, 0.4, 1.9, 2.32, plank="oak", frame="beam_o", open_top=True, rivets=False)
    dc = m.bone("detail_carreaux")
    for i, (x, z, dx, dz) in enumerate(((-1.03, 2.0, -0.12, -0.05), (-0.88, 2.12, 0.0, 0.08), (-0.74, 2.04, 0.12, 0.02),
                                        (-0.95, 2.22, -0.05, 0.1))):
        bg.bolt(m, dc, "carreau_neuf_%d" % i, (x, 0.1, z), (x + dx, 1.18 + 0.06 * i, z + dz), shaft=0.09, head_len=0.34,
                vane_len=0.26, vane_h=0.085, roll=20.0 * i, blade_roll=-30.0 + 25.0 * i)


def scenery(m, r):
    rng = random.Random(1411)
    bg.debris(m, "copeaux", 0.6, -0.9, 1.3, 0.9, n=8, seed=53, mats=("soil", "soil", "stone"), hmax=1.0)
    for i, (a, b, w, h, seed) in enumerate((((0.35, 0.037, -1.75), (1.0, 0.037, -1.62), 0.07, 0.18, 61),
                                            ((0.2, 0.037, 1.75), (0.75, 0.037, 1.95), 0.07, 0.16, 62))):
        bg.beam(m, r, "chute_%d" % i, a, b, w, h, mat="oak", end_mat="end_o", ground=True, seed=seed)
    for i, (x, z, s, k) in enumerate(((-1.95, 1.0, 0.3, "grass_a"), (1.95, 1.3, 0.28, "grass_b"), (0.5, 2.1, 0.26, "grass_c"),
                                      (-0.3, -1.8, 0.24, "grass_dry"), (2.0, -1.8, 0.24, "grass_a"),
                                      (-1.55, 2.2, 0.22, "grass_b"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)


def build():
    m = bg.Model(NAME)
    m.hole_prune = True
    r = m.root
    gb.chassis(m, r)
    gb.wheels(m, r)
    gb.stock(m, r)
    bow_frame(m, r)
    winch(m, r)
    scaffold(m, r)
    waiting_arms(m, r)
    workbench_tools(m, r)
    bolts_crate(m, r)
    scenery(m, r)
    m.collide((-1.05, 0.0, -1.5, 1.05, 0.82, 1.35))
    m.collide((-0.65, 0.82, -1.7, 0.65, 2.05, 1.25))
    for x in (-1.32, 1.32):
        for z in (0.3, 1.62):
            m.collide((x - 0.08, 0.0, z - 0.08, x + 0.08, 2.42, z + 0.08))
    m.collide((0.74, 1.78, 0.36, 1.6, 2.03, 1.56))
    m.collide((1.2, 0.0, -1.55, 1.95, 0.66, -0.65))
    m.collide((-2.15, 0.0, -1.35, -1.65, 0.96, 0.25))
    m.collide((-1.15, 0.0, 1.9, -0.62, 0.4, 2.32))
    return m


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-148, pitch=18, icon_yaw=-140,
                     icon_pitch=24)


if __name__ == "__main__":
    main()
