"""jungle_lanternes_suspendues (1.37.0, groupe C) : portique de bois couvert de lianes, deux lanternes qui pendent
(case 14 de jungle.png).

Deux poteaux (le droit sur un socle de pierre, le gauche dans des racines), poutre epaisse qui deborde, jambes de force
aux angles, deux colliers de fer moussus avec crochet et chaine, deux lanternes de bois a vitres ambre (la gauche plus
basse), lianes qui pendent de la poutre et grimpent au poteau droit, fougeres et herbes au pied.
~4.4 x 3.7 x 0.6 blocs (fougeres comprises : 5.7 x 3.7 x 2). Os : sway_0 / sway_1 (lanternes, pivot au crochet) avec flicker_0 / flicker_1 (vitres
lumineuses, pivot a la base), wave_0..wave_5 (lianes, pivot en haut), fx_flame_0 / fx_flame_1, fx_leaf_0 / fx_leaf_1.
Lumiere cuite : reflet chaud des lanternes sur la poutre et les poteaux.
    python3 tools/jungle/generate_jungle_lanternes_suspendues.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_lanternes_suspendues"
BEAM_Y0, BEAM_Y1 = 3.02, 3.46
BZ = 0.22
LANTERNS = ((-0.56, 0.42), (0.6, 0.16))      # (x du crochet, longueur de chaine)
REQUIRED = ("sway_0", "sway_1", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1")


def lantern(m, k, x, chain_len):
    hook_y = BEAM_Y0 - P
    sw = m.bone("sway_%d" % k, pivot=(x, BEAM_Y0, 0.0))
    m.box(sw, "crochet_%d" % k, x - P / 2, hook_y - P, -P, x + P / 2, BEAM_Y0, P, "iron")
    jc.chain(m, sw, "chaine_%d" % k, (x, hook_y - P / 2, 0.0), chain_len, link=0.1, mat="brass")
    top = hook_y - chain_len - P / 2
    w, h = 0.58, 0.6
    m.box(sw, "anneau_%d" % k, x - 1.5 * P, top - 2 * P, -P / 2, x + 1.5 * P, top + P / 2, P / 2, "iron")
    y = top - 2 * P
    m.box(sw, "chapeau_%d" % k, x - 0.09, y - 2 * P, -0.09, x + 0.09, y, 0.09, "wood_v")
    y -= 2 * P
    m.box(sw, "toit_%d" % k, x - 0.19, y - 2 * P, -0.19, x + 0.19, y, 0.19, "wood_h")
    y -= 2 * P
    m.box(sw, "haut_%d" % k, x - w / 2 - P, y - 2 * P, -w / 2 - P, x + w / 2 + P, y, w / 2 + P, "wood_h")
    y -= 2 * P
    y_core1 = y
    y_core0 = y - h
    fl = m.bone("flicker_%d" % k, sw, pivot=(x, y_core0, 0.0))
    m.box(fl, "glow_vitre_%d" % k, x - w / 2 + P, y_core0 - P / 2, -w / 2 + P, x + w / 2 - P, y_core1 + P, w / 2 - P,
          "glow_lantern")
    t = 1.5 * P
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(sw, "montant_%d_%d%d" % (k, sx > 0, sz > 0), x + sx * w / 2 - (t if sx > 0 else 0), y_core0,
                  sz * w / 2 - (t if sz > 0 else 0), x + sx * w / 2 + (0 if sx > 0 else t), y_core1,
                  sz * w / 2 + (0 if sz > 0 else t), "wood_v")
    m.box(sw, "bas_%d" % k, x - w / 2 - P, y_core0 - 2 * P, -w / 2 - P, x + w / 2 + P, y_core0, w / 2 + P, "wood_h")
    m.box(sw, "pied_%d" % k, x - 0.13, y_core0 - 3 * P, -0.13, x + 0.13, y_core0 - 2 * P, 0.13, "wood_h")
    m.fx("fx_flame_%d" % k, (x, top + P, 0.0))
    return (x, (y_core0 + y_core1) / 2, 0.0)


def build(xl=-0.56, xr=0.7):
    lanterns = ((xl, LANTERNS[0][1]), (xr, LANTERNS[1][1]))
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(14)
    # poteaux
    jc.beam(m, r, "poteau_g", -1.82, 0.0, -0.21, -1.4, BEAM_Y0, 0.21)
    m.box(r, "socle_d", 1.28, 0.0, -0.32, 1.94, 0.46, 0.32, {"all": "block_moss_j", "+y": "block_top"})
    jc.beam(m, r, "poteau_d", 1.4, 0.46, -0.21, 1.82, BEAM_Y0, 0.21)
    # racines / touffe au pied du poteau gauche (basses, irregulieres)
    m.box(r, "racine_g1", -2.0, 0.0, -0.08, -1.7, 0.12, 0.1, "wood_h")
    m.box(r, "racine_g2", -1.66, 0.0, 0.12, -1.48, 0.1, 0.42, "wood_h")
    m.box(r, "racine_g3", -1.5, 0.0, -0.06, -1.24, 0.08, 0.08, "wood_h")
    # poutre et jambes de force
    jc.beam(m, r, "poutre", -2.2, BEAM_Y0, -BZ, 2.2, BEAM_Y1, BZ)
    for sx, nm in ((-1, "g"), (1, "d")):
        a = (sx * 1.6, BEAM_Y0 - 0.62, 0.0)
        b = (sx * 1.0, BEAM_Y0 + 0.02, 0.0)
        jc.rbeam(m, r, "jambe_" + nm, a, b, 0.16, mat="wood_v")
    # colliers de fer moussus
    for k, (x, L) in enumerate(lanterns):
        m.box(r, "collier_%d" % k, x - 0.07, BEAM_Y0 - P, -BZ - P, x + 0.07, BEAM_Y1 + P, BZ + P,
              {"all": "iron", "+z": "block_dark_moss"})
        m.box(r, "mousse_collier_%d" % k, x - 2 * P, BEAM_Y1 + P / 2, -BZ - 1.5 * P, x + 2 * P, BEAM_Y1 + 2 * P,
              BZ + 1.5 * P, "moss")
    lights = [lantern(m, k, x, L) for k, (x, L) in enumerate(lanterns)]
    # mousse en touffes sur la poutre, qui retombe sur la face avant
    for i, (x0, x1, th) in enumerate(((-2.1, -1.62, 3), (-1.66, -1.3, 2), (-1.34, -0.9, 3), (-0.2, 0.12, 1), (1.02, 1.36, 2),
                                      (1.32, 1.74, 3), (1.7, 2.1, 2))):
        m.box(m.detail, "mousse_poutre_%d" % i, x0, BEAM_Y1 - P / 2, -BZ + (i % 2) * P, x1, BEAM_Y1 + th * P,
              BZ + P / 2 + (i % 3 == 0) * P / 2, "moss")
    for i, (x, w) in enumerate(((-1.85, 0.5), (-1.4, 0.42), (-1.0, 0.3), (1.25, 0.36), (1.75, 0.5))):
        m.plane(m.detail, "drape_poutre_%d" % i, (x, BEAM_Y1 - 0.12, BZ + 1.5 * P), (w, 0.3), "cut_drape")
    # lianes qui pendent (plans, os wave_ pivot en haut)
    zf = BZ + 3 * P
    vines = ((-2.0, 1.25, "cut_vine_a"), (-1.6, 1.45, "cut_vine_c"), (-1.2, 0.85, "cut_vine_b"), (0.1, 0.4, "cut_vine_c"),
             (1.25, 0.95, "cut_vine_b"), (1.95, 1.3, "cut_vine_a"))
    for k, (x, L, mat) in enumerate(vines):
        wv = m.bone("wave_%d" % k, pivot=(x, BEAM_Y1, zf))
        jc.vine(m, wv, "liane_%d" % k, (x, BEAM_Y1, zf + (k % 2) * P / 2), L + 0.38, "+z", 0.4, mat)
    # lierre qui grimpe au poteau droit et au poteau gauche (plans statiques, detail)
    jc.vine(m, m.detail, "lierre_d", (1.6, BEAM_Y0, 0.18 + 1.5 * P), 1.9, "+z", 0.3, "cut_vine_b")
    jc.vine(m, m.detail, "lierre_d2", (1.78 + 1.5 * P, BEAM_Y0 - 0.2, 0.0), 1.4, "+x", 0.3, "cut_vine_a")
    jc.vine(m, m.detail, "lierre_g", (-1.6, BEAM_Y0 - 0.3, 0.18 + 1.5 * P), 1.0, "+z", 0.26, "cut_vine_c")
    # vegetation au pied
    jc.fern(m, r, "fougere_g", (-2.1, 0.0, 0.25), 0.75, 6, rng, 10, tilt=(25, 55))
    jc.fern(m, r, "fougere_d", (2.15, 0.0, 0.2), 1.1, 7, rng, 30, tilt=(20, 50))
    jc.fern(m, r, "fougere_d2", (2.5, 0.0, -0.25), 0.65, 5, rng, 0)
    for k, (x, z, wd, hg) in enumerate(((-1.4, 0.4, 0.55, 0.34), (2.35, 0.55, 0.5, 0.3), (1.05, 0.35, 0.45, 0.26),
                                        (-2.35, -0.3, 0.55, 0.36))):
        jc.bush(m, m.detail, "touffe_%d" % k, (x, 0.0, z), wd, hg, rng)
    for i, (x, z) in enumerate(((-1.25, 0.32), (-2.3, -0.2), (1.0, 0.35), (2.2, 0.45), (-0.6, 0.3), (0.5, 0.25))):
        jc.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), 0.22 + 0.06 * (i % 3), 0.36, rng)
    m.plane(m.detail, "fleurs_d", (1.12, 0.14, 0.42), (0.34, 0.28), "cut_flowers", jc._ry(20))
    m.fx("fx_leaf_0", (-1.6, BEAM_Y1 + 0.1, 0.1))
    m.fx("fx_leaf_1", (1.6, BEAM_Y1 + 0.1, 0.1))
    # colliders : poteaux (avec socle) et poutre
    m.collide((-1.82, 0.0, -0.21, -1.4, BEAM_Y0, 0.21))
    m.collide((1.28, 0.0, -0.32, 1.94, 0.46, 0.32))
    m.collide((1.4, 0.46, -0.21, 1.82, BEAM_Y0, 0.21))
    m.collide((-2.2, BEAM_Y0, -BZ, 2.2, BEAM_Y1, BZ))
    m.sources = [{"p": p, "r": 1.9, "k": 1.0} for p in lights]
    return m


VARIANTS = [dict()] + [dict(xl=a, xr=b) for a in (-0.56, -0.5, -0.64, -0.44) for b in (0.6, 0.52, 0.7, 0.46)]


def main():
    m, _v = jc.search(build, VARIANTS)
    return jc.finish(m, light=12, required=REQUIRED, sources=m.sources, yaw=-8, pitch=14)


if __name__ == "__main__":
    main()
