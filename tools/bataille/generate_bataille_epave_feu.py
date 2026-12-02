"""bataille_epave_feu (1.39.0, groupe D) : epave en feu (case 19 de bataille.png).

Restes d'une structure de bois effondree qui brule encore : un tas SERRE de decombres (blocs de bois carbonise
surtout, quelques pierres, un second rang de blocs empiles de travers, fentes de braise incandescentes), deux longues
poutres carbonisees appuyees qui montent vers la droite, une poutre dressee vers la gauche, une poutre couchee
devant, moignons de poteaux debout a gauche, toutes aux bouts eclates ; devant, un rang de pierres grises pales. Le
feu est REPARTI sur tout le tas : cinq foyers niches entre les blocs (lit de cendres, coeur et langues de flamme en
images successives : os flip_feu_f0..f3 pour le grand, ~1.2 de haut, flip_feu_b/c/d/e_f0..f2 pour les autres, 0.4 a
0.8), braises qui couvent dans les decombres et sur les poutres (os pulse_0) ; fleches plantees aux deux bouts,
mousse et herbe. ~4 x 2 x 3 blocs, lumiere 13. Points : fx_blacksmoke_0..2 (fumee noire epaisse), fx_ember_0..3
(braises qui montent), fx_flame_0 / fx_flame_1. Lumiere cuite : reflet des foyers sur les decombres.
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
REQUIRED = ("flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "flip_feu_f3", "flip_feu_b_f0", "flip_feu_c_f0",
            "flip_feu_d_f0", "flip_feu_e_f0", "pulse_0", "fx_blacksmoke_0", "fx_blacksmoke_1", "fx_blacksmoke_2",
            "fx_ember_0", "fx_ember_1", "fx_ember_2", "fx_ember_3", "fx_flame_0", "fx_flame_1")
# foyers nicheS entre les blocs : (famille, x, z, hauteur, images, langues, coeur)
FIRES = (("feu", -0.45, 0.12, 1.2, 4, 4, (0.4, 0.3)), ("feu_b", 0.32, 0.5, 0.7, 3, 2, (0.26, 0.2)),
         ("feu_c", 1.2, 0.95, 0.5, 3, 2, (0.22, 0.18)), ("feu_d", -1.15, 0.56, 0.42, 3, 2, (0.22, 0.17)),
         ("feu_e", -0.2, -0.66, 0.8, 3, 2, (0.26, 0.2)))
FIRE = (FIRES[0][1], 0.0, FIRES[0][2])
SOURCES = tuple({"p": (x, 0.2 + hh * 0.35, z), "r": 1.0 + hh * 1.2, "k": 0.5 + 0.4 * (hh > 1)}
                for _n, x, z, hh, _f, _t, _c in FIRES)


def near_fire(x, z, pad):
    return any(abs(x - fx) < c[0] / 2 + pad and abs(z - fz) < c[1] / 2 + pad for _n, fx, fz, _h, _f, _t, c in FIRES)


def crack(m, pul, b, rng, front=True):
    """Fentes de braise sur un bloc carbonise (cube glow_coal dans son repere, os pulse_0) : une sur le dessus, une
    sur la face avant."""
    lo, hi = b.lo, b.hi
    c = (lo + hi) / 2
    w = hi[0] - lo[0]
    m.box(pul, "glow_fente_%s" % b.name, c[0] - 0.3 * w, hi[1] - 0.02, c[2] - 0.018 + rng.uniform(-0.03, 0.03),
          c[0] + 0.3 * w, hi[1] + 0.02, c[2] + 0.018, "glow_coal", frame=b.frame, ground=False)
    if front and hi[1] - lo[1] > 0.16:
        xx = c[0] + rng.uniform(-0.2, 0.2) * w
        m.box(pul, "glow_fente_av_%s" % b.name, xx - 0.018, lo[1] + 0.04, hi[2] - 0.02, xx + 0.018, hi[1] - 0.035,
              hi[2] + 0.02, "glow_coal", frame=b.frame, ground=False)


def rubble(m, r, rng, pul):
    """Decombres serres : blocs de bois carbonise (surtout) et pierres en desordre sur une ellipse irreguliere,
    plus hauts au centre et vers l'arriere, un second rang de blocs empiles de travers, fentes de braise ; les
    foyers restent libres ; braises entre les blocs."""
    placed = []
    first = []
    n = 0
    tries = 0
    while n < 44 and tries < 1500:
        tries += 1
        a = rng.uniform(0, 6.283)
        rr = math.sqrt(rng.uniform(0, 1))
        x, z = 0.1 + 1.85 * rr * math.cos(a), -0.1 + 1.1 * rr * math.sin(a)
        s = rng.uniform(0.2, 0.4) * (1.15 - 0.4 * rr)
        if near_fire(x, z, s * 0.5 + 0.06):
            continue
        if any(math.hypot(x - px, z - pz) < (s + ps) * 0.4 for px, pz, ps in placed):
            continue
        placed.append((x, z, s))
        h = rng.uniform(0.12, 0.24) + (1 - rr) * rng.uniform(0.12, 0.3) + (0.08 if z < -0.2 else 0)
        stone = rng.random() < (0.12 + 0.3 * rr)
        mat = {"all": "block"} if stone else {"all": "char", "+x": "burnt_end", "-x": "burnt_end"}
        w, d = s * rng.uniform(0.85, 1.3), s * rng.uniform(0.65, 1.0)
        with m.prop("decombre_%d" % n):
            b = m.box(r, "decombre_%d" % n, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2, mat,
                      rot=bd.rot(y=rng.uniform(-50, 50)))
        if not stone:
            first.append(b)
        n += 1
    # second rang : blocs plus petits empiles de travers sur les plus gros
    big = sorted(first, key=lambda b: -float((b.hi[0] - b.lo[0]) * (b.hi[2] - b.lo[2])))[:14]
    cracked = []
    for k, b in enumerate(big):
        c = b.frame.apply((b.lo + b.hi) / 2)
        top = max(float(b.frame.apply(q)[1]) for q in (b.lo, b.hi))
        w, d = (b.hi[0] - b.lo[0]) * rng.uniform(0.5, 0.7), (b.hi[2] - b.lo[2]) * rng.uniform(0.55, 0.8)
        hh = rng.uniform(0.09, 0.18)
        x, z = c[0] + rng.uniform(-0.04, 0.04), c[2] + rng.uniform(-0.04, 0.04)
        with m.prop("empile_%d" % k):
            nb = m.box(r, "empile_%d" % k, x - w / 2, top - 0.03, z - d / 2, x + w / 2, top - 0.03 + hh, z + d / 2,
                       {"all": "char", "+x": "burnt_end", "-x": "burnt_end"},
                       rot=bd.rot(y=rng.uniform(-60, 60), z=rng.uniform(-6, 6)), ground=False)
        cracked.append(nb if k % 2 == 0 else b)
    for b in cracked[:9]:
        crack(m, pul, b, rng)
    # braises qui couvent entre les decombres
    pts = []
    for i in range(10):
        a = rng.uniform(0, 6.283)
        rr = rng.uniform(0.6, 1.5)
        pts.append((0.1 + rr * math.cos(a) * 1.15, 0.02 + 0.03 * (i % 2), -0.1 + rr * 0.65 * math.sin(a)))
    bd.embers(m, pul, "braise", [q for q in pts if not near_fire(q[0], q[2], 0.08)], rng, s=(0.06, 0.12))


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(19)
    pul = m.bone("pulse_0")
    fx, _fy, fz = FIRE
    # lit de decombres carbonises sous le tas (aucun jour entre les blocs), les foyers restent creux
    bd.mound(m, r, "lit", [(0.1, -0.1, 1.85, 1.15, 0.2)], 1919, cell=0.36, step=P, rough=0.04, moss=0.0, edge=0.2,
             clods=0, mosses=0, dips=tuple((x, z, max(c) * 0.8 + 0.12, 0.5) for _n, x, z, _h, _f, _t, c in FIRES),
             side="char", top_mat="ash", hmax=2 * P)
    # --- foyers : lit de cendres et de braises, flammes en images (4 a 5 foyers de hauteurs differentes)
    for k, (nm, x, z, hh, nf, nt, core) in enumerate(FIRES):
        cw, cd = core[0] + 0.12, core[1] + 0.12
        m.box(r, "lit_%s" % nm, x - cw / 2, 0.0, z - cd / 2, x + cw / 2, 0.15, z + cd / 2, "ash")
        bd.flames(m, nm, (x, 0.125, z), rng, frames=nf, r=(core[0] * 0.3, core[1] * 0.3), h=hh, n=nt,
                  w=(0.12, 0.22 if hh > 1 else 0.17), core=core)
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
    # --- rang de pierres grises pales devant (eboulis)
    for i in range(8):
        x = -1.35 + i * 0.38 + rng.uniform(-0.06, 0.06)
        s_, h_ = rng.uniform(0.2, 0.3), rng.uniform(0.1, 0.2)
        with m.prop("pierre_av_%d" % i):
            m.box(r, "pierre_av_%d" % i, x - s_ / 2, 0.0, 1.3 - s_ * 0.38, x + s_ / 2, h_, 1.3 + s_ * 0.38,
                  {"all": "block_pale"}, rot=bd.rot(y=rng.uniform(-30, 30)))
    # --- fleches plantees, mousse, herbes
    bd.arrow(m, m.detail, "fleche_0", (-2.2, 0.0, 0.05), yaw=-20.0, lean=28.0, L=0.85)
    bd.arrow(m, m.detail, "fleche_1", (2.05, 0.0, 0.98), yaw=10.0, lean=-26.0, L=0.8)
    for i, (x, z, s) in enumerate(((-1.85, 0.75, 0.2), (1.75, 0.95, 0.24), (-1.95, -0.25, 0.18))):
        with m.prop("mousse_%d" % i):
            m.box(m.detail, "mousse_%d" % i, x - s / 2, 0.0, z - s * 0.4, x + s / 2, s * 0.45, z + s * 0.4,
                  {"all": "moss"}, rot=bd.rot(y=rng.uniform(-40, 40)))
    for i, (x, z, h) in enumerate(((-2.1, 0.75, 0.3), (1.95, 0.85, 0.32), (2.15, -0.35, 0.26), (-1.85, -0.75, 0.24),
                                   (0.4, 1.35, 0.2))):
        bd.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), h=h, w=h, rng=rng)
    bd.patch(m, m.detail, "sol_cendres", (0.05, 0.1), 4.2, 2.9, y=0.008, mat="cut_patch_ash")
    # --- particules
    for i, (x, y, z) in enumerate(((fx, 1.55, fz), (-0.2, 1.3, -0.66), (fx + 0.3, 2.0, fz - 0.15))):
        m.fx("fx_blacksmoke_%d" % i, (x, y, z))
    for i, (x, y, z) in enumerate(((fx, 1.0, fz), (0.32, 0.75, 0.5), (1.2, 0.6, 0.95), (-0.2, 0.95, -0.66))):
        m.fx("fx_ember_%d" % i, (x, y, z))
    m.fx("fx_flame_0", (fx + 0.05, 0.65, fz + 0.05))
    m.fx("fx_flame_1", (-1.15, 0.4, 0.56))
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
