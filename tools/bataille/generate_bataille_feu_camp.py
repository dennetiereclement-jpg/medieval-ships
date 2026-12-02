"""bataille_feu_camp (1.39.0, groupe D) : feu de camp militaire (case 12 de bataille.png).

Deux chevalets de perches equarries croisees en X (ligatures de corde au croisement) portent une traverse ou sont
passes trois anneaux de fer ; au milieu, un chaudron de fonte rond en gradins (pied, panse, epaule, levre, dedans
noir de suie) pend a deux chaines en V (os sway_0, pivot = crochet : leger balancement) ; dessous, le feu : cercle de pierres noircies de suie, buches carbonisees
croisees sur un lit de cendres, braises (os pulse_0) et flammes animees en 4 images (os flip_feu_f0..f3) ; a
droite une pile de trois buches moussues ; une fleche plantee derriere a droite, une perche a gauche ; herbes,
cailloux, terre battue irreguliere.
~4 x 3 x 2.5 blocs, lumiere 13. Points : fx_flame_0, fx_ember_0 / fx_ember_1 (etincelles), fx_smoke_0 (fumee
legere), fx_steam_0 / fx_steam_1 (vapeur de la marmite). Lumiere cuite : reflet du feu sur les pierres, les
perches et les buches.
    python3 tools/bataille/generate_bataille_feu_camp.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_feu_camp"
REQUIRED = ("sway_0", "pulse_0", "flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "flip_feu_f3", "fx_flame_0",
            "fx_ember_0", "fx_ember_1", "fx_smoke_0", "fx_steam_0", "fx_steam_1")
FIRE = (0.0, 0.0, 0.08)               # centre du foyer
BAR_Y, BAR_Z = 2.36, -0.02            # axe de la traverse
HOOK = (0.0, BAR_Y - 0.1, BAR_Z)      # crochet (pivot du balancement)
SOURCES = ({"p": (FIRE[0], 0.45, FIRE[2]), "r": 2.4, "k": 1.0},)


def a_frame(m, r, nm, x, rng, lean):
    """Chevalet : deux perches croisees en X sous la traverse (pieds ecartes en z), ligature au croisement."""
    cross = np.array([x, BAR_Y - 0.17, BAR_Z])
    side = 1 if x > 0 else -1
    out = []
    # perche avant presque droite, perche arriere ecartee vers l'exterieur : X bien visible de face
    for i, (fx, foot_z, dx, ext, w) in enumerate(((-side * 0.08, 0.5, -side * 0.04, 0.52, 0.17),
                                                  (side * 0.62, -0.42, side * 0.05, 0.46, 0.16))):
        foot = np.array([x + fx + lean, 0.0, foot_z])
        c = cross + np.array([dx, 0.0, 0.0])
        d = (c - foot) / np.linalg.norm(c - foot)
        top = c + d * ext
        b, fr = bd.stick(m, r, "%s_perche_%d" % (nm, i), foot, top, w, d=w * 0.92, roll=rng.uniform(-6, 6),
                         kind="pole")
        out.append(fr)
    # ligature : paquet de corde qui enveloppe le croisement des perches et le pied de la traverse
    m.box(r, "%s_ligature" % nm, x - 0.14, BAR_Y - 0.33, BAR_Z - 0.13, x + 0.14, BAR_Y + 0.11, BAR_Z + 0.13,
          "rope_v")
    return out


def pot(m, r, rng):
    """Marmite suspendue (os sway_0, pivot au crochet) : panse en croix arrondie, cerclage du bord, interieur
    noir de suie, oreilles, anse en deux tiges, chaine (deux plans croises), crochet."""
    sw = m.bone("sway_0", pivot=HOOK)
    x, z = 0.0, BAR_Z
    y0 = 1.1
    # chaudron rond en gradins : pied, bas de panse, panse (la plus large), epaule, levre ; chaque gradin en croix
    # (deux boites croisees decalees de 1/40 en hauteur : silhouette octogonale) ; dedans noir de suie
    lv = (("pied", 0.15, 0.1, 0.0, 0.07, "cauldron"), ("bas", 0.25, 0.17, 0.05, 0.17, "cauldron"),
          ("panse", 0.31, 0.215, 0.15, 0.35, "cauldron"), ("epaule", 0.265, 0.185, 0.33, 0.43, "cauldron"),
          ("levre", 0.3, 0.21, 0.415, 0.5, "cauldron_rim"))
    for nm, hx, hz, a, b, mat in lv:
        for k, (ex, ez, dy) in enumerate(((hx, hz, 0.0), (hz, hx, 0.025))):
            m.box(sw, "marmite_%s_%d" % (nm, k), x - ex, y0 + a + dy, z - ez, x + ex, y0 + b + dy, z + ez,
                  {"all": mat, "+y": "soot", "-y": "soot" if nm == "pied" else "cauldron"}, ground=False)
    for s in (-1, 1):
        xa, xb = sorted((s * 0.29, s * 0.38))
        m.box(sw, "marmite_oreille_%d" % (s > 0), x + xa, y0 + 0.38, z - 0.04, x + xb, y0 + 0.44, z + 0.04,
              "cauldron_rim", ground=False)
    # chaines en V du crochet aux oreilles : pour chacune deux plans croises le long de la chaine
    top = np.array([x, HOOK[1] - 0.02, z])
    for s in (-1, 1):
        lug = np.array([x + s * 0.345, y0 + 0.42, z])
        d = top - lug
        Lc = float(np.linalg.norm(d))
        d /= Lc
        c = (top + lug) / 2
        for k, u in enumerate((np.cross(d, [0.0, 0.0, 1.0]), np.array([0.0, 0.0, 1.0]))):
            m.sprite(sw, "chaine_%d_%d" % (s > 0, k), tuple(c), 0.07, Lc + 0.03, bd.basis(u, d), "cut_chain",
                     flip=bool(k))
    m.box(sw, "crochet", x - 0.025, HOOK[1] - 0.03, z - 0.025, x + 0.025, HOOK[1] + 0.04, z + 0.025, "iron_band",
          ground=False)
    return sw


def fire_pit(m, r, rng):
    """Foyer : cercle de pierres noircies, buches carbonisees croisees, cendres, braises, flammes en images."""
    cx, _cy, cz = FIRE
    n = 12
    for i in range(n):
        a = i * 360.0 / n + rng.uniform(-6, 6)
        ar = math.radians(a)
        rx, rz = 0.68, 0.52
        x, z = cx + rx * math.cos(ar), cz - rz * math.sin(ar)
        w, h, d = rng.uniform(0.24, 0.32), rng.uniform(0.12, 0.19), rng.uniform(0.17, 0.22)
        with m.prop("pierre_feu_%d" % i):
            m.box(r, "pierre_feu_%d" % i, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2,
                  {"all": "block_sooty", "-y": None}, rot=bd.rot(y=a + 90 + rng.uniform(-8, 8)))
    for i, (a, tilt, L) in enumerate(((15, 8, 0.7), (80, -7, 0.62), (140, 9, 0.66), (-35, -9, 0.6), (50, 5, 0.5))):
        y = 0.06 + 0.035 * i
        m.box(r, "buche_feu_%d" % i, cx - L / 2, y, cz - 0.05, cx + L / 2, y + 0.1, cz + 0.05,
              {"all": "char", "+x": "burnt_end", "-x": "burnt_end"}, rot=bd.rot(y=a, z=tilt))
    # lit de cendres plein (en croix, arrondi) : aucun jour sous les flammes entre les pierres
    m.box(r, "lit_cendres_0", cx - 0.52, 0.0, cz - 0.3, cx + 0.52, 0.035, cz + 0.3, "ash")
    m.box(r, "lit_cendres_1", cx - 0.4, 0.0, cz - 0.4, cx + 0.4, 0.035, cz + 0.4, "ash")
    pul = m.bone("pulse_0")
    pts = []
    for i in range(10):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0.35, 0.5)
        pts.append((cx + rr * math.cos(a), 0.06, cz + rr * 0.75 * math.sin(a)))
    bd.embers(m, pul, "braise", pts, rng)
    bd.flames(m, "feu", (cx, 0.1, cz), rng, frames=4, r=(0.2, 0.15), h=1.12, n=6, w=(0.14, 0.22), core=(0.44, 0.32),
              ceil=1.02)


def log_pile(m, r, rng):
    """Pile de trois buches a droite (ecorce, bois de bout, mousse sur le dessus)."""
    for i, (x0, x1, z, y0, rr) in enumerate(((1.06, 2.04, 0.24, 0.0, 0.18), (1.1, 2.0, -0.18, 0.0, 0.17),
                                             (1.16, 1.96, 0.03, 0.3, 0.17))):
        m.box(r, "buche_%d" % i, x0, y0, z - rr, x1, y0 + 2 * rr * 0.9, z + rr, {"all": "wood_h", "+x": "end", "-x": "end"})
        m.box(r, "buche_%d_rond" % i, x0 + 0.03, y0 + 0.05, z - rr - 0.03, x1 - 0.03, y0 + 2 * rr * 0.9 - 0.05,
              z + rr + 0.03, {"all": "bark", "+x": "end", "-x": "end"})
    m.box(r, "buche_mousse", 1.35, 0.3 + 0.306, -0.08, 1.7, 0.3 + 0.306 + P, 0.14, {"all": "moss", "-y": None})
    m.box(r, "buche_mousse_b", 1.6, 0.324, 0.33, 1.9, 0.324 + P, 0.4, {"all": "moss", "-y": None})


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(12)
    # --- chevalets et traverse
    a_frame(m, r, "chevalet_g", -1.3, rng, lean=-0.04)
    a_frame(m, r, "chevalet_d", 1.35, rng, lean=0.05)
    bar, frb = bd.stick(m, r, "traverse", (-1.72, BAR_Y, BAR_Z), (1.78, BAR_Y + 0.02, BAR_Z), 0.16, roll=3.0,
                        kind="pole")
    for i, t in enumerate((1.72 - 0.3, 1.72 + 0.32, 1.72 - 1.3 + 0.0, 1.72 + 1.32)):
        if i < 2:
            bd.lash(m, r, "anneau_%d" % i, (-1.72, BAR_Y + t, BAR_Z), 0.16, 0.16, n=1, frame=frb, mat="iron_band")
    bd.lash(m, r, "anneau_crochet", (-1.72, BAR_Y + 1.72, BAR_Z), 0.16, 0.16, n=1, frame=frb, mat="iron_band")
    # --- marmite, foyer, buches
    pot(m, r, rng)
    fire_pit(m, r, rng)
    log_pile(m, r, rng)
    # --- fleche plantee derriere a droite, perche a gauche
    bd.arrow(m, m.detail, "fleche_0", (2.12, 0.0, 0.62), yaw=20.0, lean=-18.0, L=0.78)
    bd.arrow(m, m.detail, "fleche_1", (-1.92, 0.0, 0.18), yaw=-60.0, lean=-10.0, L=0.62)
    # --- cailloux, herbes, sol
    for i, (x, z, s) in enumerate(((-1.0, 0.85, (0.2, 0.1, 0.16)), (0.95, 0.8, (0.16, 0.09, 0.13)),
                                   (-0.55, 1.0, (0.12, 0.06, 0.1)), (1.55, 0.75, (0.18, 0.1, 0.14)),
                                   (-1.7, -0.45, (0.14, 0.08, 0.12)))):
        bd.rock(m, m.detail, "caillou_%d" % i, (x, z), s, rng=rng)
    for i, (x, z, h, mat) in enumerate(((-1.95, 0.55, 0.36, "cut_grass_tall"), (-1.65, -0.15, 0.3, "cut_grass"),
                                        (-0.85, -0.7, 0.28, "cut_grass"), (1.95, 0.7, 0.4, "cut_grass_tall"),
                                        (2.1, -0.35, 0.3, "cut_grass"), (0.55, -0.85, 0.26, "cut_grass"),
                                        (-0.35, 0.95, 0.2, "cut_grass"), (1.25, 0.95, 0.24, "cut_grass"),
                                        (0.75, -0.55, 0.42, "cut_grass_tall"), (-2.05, -0.5, 0.26, "cut_grass"))):
        bd.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), h=h, w=h * 1.2, rng=rng, mat=mat)
    bd.patch(m, m.detail, "sol_terre", (0.1, 0.05), 3.9, 2.3, y=0.008, mat="cut_patch_earth")
    bd.patch(m, m.detail, "sol_herbe_g", (-1.6, 0.35), 1.1, 1.0, y=0.03, mat="cut_patch_grass")
    bd.patch(m, m.detail, "sol_herbe_d", (1.75, 0.65), 1.0, 0.8, y=0.03, mat="cut_patch_grass", flip=True)
    # --- particules
    m.fx("fx_flame_0", (FIRE[0], 0.45, FIRE[2] + 0.02))
    m.fx("fx_ember_0", (FIRE[0] - 0.08, 0.7, FIRE[2]))
    m.fx("fx_ember_1", (FIRE[0] + 0.12, 0.6, FIRE[2] + 0.1))
    m.fx("fx_smoke_0", (FIRE[0] + 0.1, 0.95, FIRE[2] + 0.32))
    m.fx("fx_steam_0", (-0.08, 1.7, BAR_Z))
    m.fx("fx_steam_1", (0.1, 1.7, BAR_Z + 0.06))
    # --- colliders : chevalets, foyer, pile de buches, marmite
    for x in (-1.3, 1.35):
        m.collide((x - 0.14, 0.0, -0.66, x + 0.14, 2.45, 0.62))
    m.collide((-0.7, 0.0, -0.42, 0.7, 0.2, 0.58))
    m.collide((1.06, 0.0, -0.35, 2.04, 0.6, 0.42))
    m.collide((-0.31, 1.1, BAR_Z - 0.31, 0.31, 1.63, BAR_Z + 0.31))
    return m


def main():
    return bd.finish(build(), light=13, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=16, zoom=0.62,
                     icon_zoom=0.62)


if __name__ == "__main__":
    main()
