"""bataille_epave_feu (1.39.0, groupe D) : epave en feu (case 19 de bataille.png).

Restes d'une structure de bois effondree qui brule encore : un tas de decombres (blocs de bois carbonise et pierres
grises tombees, en desordre, plus haut au centre), deux longues poutres carbonisees appuyees qui montent vers la
droite, une poutre dressee vers la gauche, une poutre couchee devant, moignons de poteaux debout a gauche ; toutes
aux bouts eclates (bois brun-orange dedans). Le feu brule au centre-gauche (lit de braises, grandes flammes en 4
images : os flip_feu_f0..f3), petites flammes au pied droit et a gauche (os flicker_0 / flicker_1), braises qui
couvent dans les decombres et sur les poutres (os pulse_0) ; fleches plantees aux deux bouts, touffes de mousse et
d'herbe. ~4 x 2 x 3 blocs, lumiere 13. Points : fx_blacksmoke_0..2 (fumee noire epaisse), fx_ember_0..3 (braises
qui montent), fx_flame_0 / fx_flame_1. Lumiere cuite : reflet du feu sur les decombres.
    python3 tools/bataille/generate_bataille_epave_feu.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_epave_feu"
REQUIRED = ("flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "flip_feu_f3", "flicker_0", "flicker_1", "pulse_0",
            "fx_blacksmoke_0", "fx_blacksmoke_1", "fx_blacksmoke_2", "fx_ember_0", "fx_ember_1", "fx_ember_2",
            "fx_ember_3", "fx_flame_0", "fx_flame_1")
FIRE = (-0.4, 0.0, 0.14)
SOURCES = ({"p": (FIRE[0], 0.55, FIRE[2]), "r": 2.6, "k": 1.0}, {"p": (1.3, 0.25, 0.55), "r": 1.0, "k": 0.6})


def rubble(m, r, rng, pul):
    """Decombres : blocs de bois carbonise et pierres en desordre sur une ellipse irreguliere (plus hauts au
    centre et vers l'arriere), braises entre les blocs."""
    placed = []
    n = 0
    tries = 0
    while n < 46 and tries < 900:
        tries += 1
        a = rng.uniform(0, 6.283)
        rr = math.sqrt(rng.uniform(0, 1))
        x, z = 0.1 + 1.85 * rr * math.cos(a), -0.05 + 1.2 * rr * math.sin(a)
        if math.hypot(x - FIRE[0], (z - FIRE[2]) * 1.3) < 0.5:
            continue                     # le foyer reste libre
        s = rng.uniform(0.16, 0.36) * (1.15 - 0.45 * rr)
        if any(math.hypot(x - px, z - pz) < (s + ps) * 0.42 for px, pz, ps in placed):
            continue
        placed.append((x, z, s))
        h = rng.uniform(0.1, 0.22) + (1 - rr) * rng.uniform(0.1, 0.3) + (0.08 if z < -0.2 else 0)
        stone = rng.random() < (0.22 + 0.4 * rr)
        mat = {"all": "block"} if stone else {"all": "char", "+x": "burnt_end", "-x": "burnt_end"}
        if stone and rng.random() < 0.3:
            mat = {"all": "block", "+y": "moss"}
        w, d = s * rng.uniform(0.8, 1.25), s * rng.uniform(0.6, 1.0)
        with m.prop("decombre_%d" % n):
            m.box(r if (s > 0.18 or not stone) else m.detail, "decombre_%d" % n, x - w / 2, 0.0, z - d / 2, x + w / 2,
                  h, z + d / 2, mat, rot=bd.rot(y=rng.uniform(-50, 50)))
        n += 1
    # braises qui couvent entre les decombres
    pts = []
    for i in range(9):
        a = rng.uniform(0, 6.283)
        rr = rng.uniform(0.55, 1.2)
        pts.append((FIRE[0] + rr * math.cos(a) * 1.2, 0.02 + 0.03 * (i % 2), FIRE[2] + rr * 0.7 * math.sin(a)))
    bd.embers(m, pul, "braise", pts, rng, s=(0.06, 0.12))


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(19)
    pul = m.bone("pulse_0")
    fx, _fy, fz = FIRE
    # lit de decombres carbonises sous le tas (aucun jour entre les blocs), le foyer reste creux
    bd.mound(m, r, "lit", [(0.1, -0.05, 1.85, 1.2, 0.2)], 1919, cell=0.25, step=P, rough=0.04, moss=0.0, edge=0.2,
             clods=0, mosses=0, dips=((fx, fz, 0.62, 0.5),), side="char", top_mat="ash", hmax=2 * P)
    # --- lit de braises et feu central
    m.box(r, "lit_cendres_0", fx - 0.55, 0.0, fz - 0.36, fx + 0.55, 0.05, fz + 0.36, "ash")
    m.box(r, "lit_cendres_1", fx - 0.42, 0.0, fz - 0.46, fx + 0.42, 0.05, fz + 0.46, "ash")
    for i, (dx, dz, w, d) in enumerate(((-0.25, -0.1, 0.2, 0.14), (0.2, 0.12, 0.18, 0.16), (0.02, -0.25, 0.16, 0.12),
                                        (-0.1, 0.27, 0.2, 0.12))):
        m.box(pul, "glow_lit_braise_%d" % i, fx + dx - w / 2, 0.05 + 0.025 * (i % 2), fz + dz - d / 2, fx + dx + w / 2,
              0.11 + 0.025 * (i % 2), fz + dz + d / 2, "glow_ember", ground=False)
    bd.flames(m, "feu", (fx, 0.12, fz), rng, frames=4, r=(0.32, 0.22), h=1.3, n=8, w=(0.16, 0.27),
              core=(0.62, 0.42))
    # --- poutres carbonisees
    beams = (("poutre_a", (0.0, 0.3, 0.36), (1.45, 1.5, -0.5), 0.27, 0.25, 3),
             ("poutre_b", (0.5, 0.26, 0.74), (1.72, 0.9, 0.2), 0.25, 0.24, 2),
             ("poutre_c", (-0.95, 0.22, -0.4), (-1.5, 1.32, -0.48), 0.24, 0.22, 1),
             ("poutre_d", (-1.32, 0.14, 0.84), (0.6, 0.2, 1.02), 0.26, 0.24, 2),
             ("poutre_e", (0.75, 0.13, -0.7), (1.85, 0.36, 0.25), 0.22, 0.2, 1))
    for nm, a, b, w, h, ne in beams:
        bd.charred_beam(m, r, nm, a, b, w=w, h=h, roll=rng.uniform(-8, 8), rng=rng, glow_bone=pul, embers=ne)
    # moignons de poteaux debout a gauche (bout haut eclate)
    for i, (x, z, hh, w) in enumerate(((-1.5, -0.12, 0.78, 0.22), (-1.18, 0.38, 0.55, 0.2), (-1.02, -0.84, 0.66, 0.21))):
        bd.charred_beam(m, r, "poteau_%d" % i, (x, 0.0, z), (x + 0.03, hh, z - 0.02), w=w, h=w * 0.9, roll=10.0 * i,
                        rng=rng, splinter=(False, True))
    rubble(m, r, rng, pul)
    # --- petites flammes au pied droit et a gauche
    bd.flicker_flame(m, "flicker_0", (1.32, 0.18, 0.5), h=0.42, w=0.16, rng=rng)
    bd.flicker_flame(m, "flicker_1", (-1.05, 0.2, 0.62), h=0.32, w=0.13, rng=rng)
    # --- fleches plantees, mousse, herbes
    bd.arrow(m, m.detail, "fleche_0", (-2.2, 0.0, 0.05), yaw=-20.0, lean=28.0, L=0.85)
    bd.arrow(m, m.detail, "fleche_1", (2.05, 0.0, 0.98), yaw=10.0, lean=-26.0, L=0.8)
    for i, (x, z, s) in enumerate(((-1.75, 0.6, 0.2), (1.55, 0.95, 0.24), (1.9, 0.45, 0.16), (-1.95, -0.25, 0.18))):
        with m.prop("mousse_%d" % i):
            m.box(m.detail, "mousse_%d" % i, x - s / 2, 0.0, z - s * 0.4, x + s / 2, s * 0.45, z + s * 0.4,
                  {"all": "moss"}, rot=bd.rot(y=rng.uniform(-40, 40)))
    for i, (x, z, h) in enumerate(((-2.1, 0.75, 0.3), (1.95, 0.85, 0.32), (2.15, -0.35, 0.26), (-1.85, -0.75, 0.24),
                                   (0.4, 1.35, 0.2))):
        bd.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), h=h, w=h, rng=rng)
    bd.patch(m, m.detail, "sol_cendres", (0.05, 0.1), 4.2, 2.9, y=0.008, mat="cut_patch_ash")
    # --- particules
    for i, (x, y, z) in enumerate(((fx, 1.55, fz), (fx + 0.35, 1.8, fz - 0.2), (fx - 0.2, 2.0, fz + 0.1))):
        m.fx("fx_blacksmoke_%d" % i, (x, y, z))
    for i, (x, y, z) in enumerate(((fx, 0.9, fz), (fx + 0.25, 0.7, fz - 0.1), (1.3, 0.55, 0.5), (0.5, 0.9, 0.0))):
        m.fx("fx_ember_%d" % i, (x, y, z))
    m.fx("fx_flame_0", (fx + 0.05, 0.6, fz + 0.05))
    m.fx("fx_flame_1", (1.32, 0.45, 0.5))
    # --- colliders : tas de decombres (deux paliers), poutres montantes, poteaux
    m.collide((-1.75, 0.0, -1.05, 1.95, 0.3, 1.05))
    m.collide((0.2, 0.3, -0.6, 1.5, 0.95, 0.4))
    m.collide((-1.65, 0.0, -0.85, -0.7, 0.75, 0.5))
    return m


def main():
    return bd.finish(build(), light=13, required=REQUIRED, sources=SOURCES, yaw=-18, pitch=22, zoom=0.66,
                     icon_zoom=0.62)


if __name__ == "__main__":
    main()
