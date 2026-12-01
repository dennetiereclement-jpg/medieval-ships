"""jungle_autel_sacrificiel (1.37.0, groupe B) : autel sacrificiel (case 11 de ref137/jungle.png).

Table d'autel en assises de pierres sous une dalle, tissu rouge a bandeau et symbole dores qui pend devant (bas
dechire, decoupe), crane et bol de bois au contenu rouge sur la dalle ; mur arriere en gradins couvert de mousse
(franges) ; deux piliers (gauche bas, droit haut) portant chacun une bougie allumee (flamme animee, lumiere cuite
chaude sur la pierre) ; bloc et fougere a droite, ossements epars et herbes au pied (pas de plateforme).
~3.9 x 2.4 x 2.0 blocs. Os : flicker_0..1 (flammes glow*), fx_flame_0..1, wave_0 (frange libre du mur), fx_leaf_0.
    python3 tools/jungle/generate_jungle_autel_sacrificiel.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_autel_sacrificiel"
REQUIRED = ("flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1")
FLAMES = ((-1.45, 1.6, 0.0), (1.45, 2.25, -0.02))
SOURCES = tuple({"p": f, "r": 1.9, "k": 1.25, "c": (255, 170, 70)} for f in FLAMES)


def candle(m, i, x, y, z, rng):
    """Bougie sur une coupelle de pierre : cire avec coulures, meche, flamme (os flicker_i, pivot = base de la flamme)."""
    r = m.root
    m.box(r, "coupelle_%d" % i, x - 0.16, y, z - 0.16, x + 0.16, y + 0.06, z + 0.16, "carved")
    m.box(r, "cire_%d" % i, x - 0.1, y + 0.06, z - 0.1, x + 0.1, y + 0.3, z + 0.1, "wax")
    m.box(r, "coulure_%d" % i, x + 0.04, y + 0.06, z + 0.07, x + 0.11, y + 0.19, z + 0.12, "wax")
    m.box(r, "meche_%d" % i, x - P / 4, y + 0.3, z - P / 4, x + P / 4, y + 0.33, z + P / 4, "flesh")
    fb = m.bone("flicker_%d" % i, pivot=(x, y + 0.32, z))
    m.box(fb, "glow_flamme_%d" % i, x - 0.07, y + 0.32, z - 0.07, x + 0.07, y + 0.6, z + 0.07, "glow_flame")
    m.box(fb, "glow_pointe_%d" % i, x - 0.035, y + 0.6, z - 0.035, x + 0.035, y + 0.7, z + 0.035, "glow_flame")
    m.box(fb, "glow_coeur_%d" % i, x - 0.03, y + 0.33, z - 0.095, x + 0.03, y + 0.44, z + 0.095, "glow_core")
    m.fx("fx_flame_%d" % i, (x, y + 0.66, z))


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(11)
    # ---- mur arriere en gradins
    _b, t0 = jb.courses(m, r, "mur_c", -0.78, 0.78, 0.0, 2.24, -1.12, -0.46, rng, heights=(0.28, 0.3, 0.26),
                        lengths=(0.4, 0.52, 0.6), jz=(0, 1, 2), jzb=(0, 1), jx=(0,), moss_rows=2, moss_p=0.7)
    _b, t1 = jb.courses(m, r, "mur_g", -1.36, -0.78, 0.0, 1.62, -1.06, -0.5, rng, heights=(0.28, 0.3, 0.26),
                        lengths=(0.3, 0.36), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=2, moss_p=0.7)
    _b, t2 = jb.courses(m, r, "mur_d", 0.78, 1.36, 0.0, 1.72, -1.08, -0.48, rng, heights=(0.28, 0.3, 0.26),
                        lengths=(0.3, 0.36), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=2, moss_p=0.7)
    for i, b in enumerate(t0 + t1 + t2):
        if b.hi[1] > 1.4:
            jb.moss_cap(m, r, m.uniq("mousse_mur"), b, rng, th=P * rng.choice((1, 2)), cover=rng.uniform(0.75, 1.0),
                        over=P / 2, sides=("+z",), fr=0.45)
    jb.moss_lumps(m, r, "motte_mur", -0.7, 0.7, -1.05, -0.55, 2.24 + 2 * P, 3, rng, size=(0.25, 0.5))
    # ---- table d'autel et dalle
    jb.courses(m, r, "table", -0.95, 0.95, 0.0, 0.85, -0.44, 0.6, rng, heights=(0.28, 0.3), lengths=(0.4, 0.5, 0.6),
               jz=(0, 1), jzb=(0,), jx=(0, 1), moss_rows=1, moss_p=0.3)
    for j, (a, b) in enumerate(((-1.06, -0.3), (-0.3, 0.42), (0.42, 1.06))):
        m.box(r, "dalle_%d" % j, a, 0.85, -0.5 - (j % 2) * P, b, 1.0 - (j == 2) * P / 2, 0.7, "carved")
    m.box(r, "mousse_dalle", 0.6, 1.0 - P / 2, -0.46, 1.02, 1.0 + P / 2, 0.1, "moss")
    # tissu rouge a bordure et losange dores : dessus (boite fine) et pan avant dechire a motif (plan)
    m.box(r, "tissu_dessus", -0.44, 1.0, -0.3, 0.62, 1.0 + P * 0.6, 0.745, {"all": "cloth", "+y": "cloth_top"})
    m.plane(r, "cut_tissu_pan", (-0.44, 0.16, 0.7 + 2.0 / 64), (0.62, 1.0, 0.7 + 2.0 / 64), "+z", "cloth_cut")
    # crane : boite cranienne, face aux grandes orbites, pommettes, machoire a dents
    m.box(r, "crane", -0.72, 1.06, -0.04, -0.34, 1.4, 0.3, {"all": "skull", "+z": "skull_face"})
    m.box(r, "crane_nuque", -0.68, 1.12, -0.12, -0.38, 1.36, -0.04, "skull")
    m.box(r, "machoire", -0.66, 1.0, 0.04, -0.4, 1.08, 0.32, {"all": "bone", "+z": "skull_jaw"})
    # bol de bois arrondi (pied, panse, levre) au contenu rouge sombre
    m.box(r, "bol_pied", -0.98, 1.0, 0.24, -0.76, 1.04, 0.46, "wood")
    m.box(r, "bol", -1.04, 1.04, 0.18, -0.7, 1.12, 0.52, "wood")
    m.box(r, "bol_bord", -1.08, 1.12, 0.14, -0.66, 1.18, 0.56, "wood")
    m.box(r, "bol_contenu", -1.04, 1.13, 0.18, -0.7, 1.195, 0.52, "bowl_in")
    # ---- piliers aux bougies
    _b, tg = jb.courses(m, r, "pilier_g", -1.76, -1.14, 0.0, 1.3, -0.32, 0.3, rng, heights=(0.3, 0.34),
                        lengths=(0.3, 0.32), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=1, moss_p=0.6)
    _b, td = jb.courses(m, r, "pilier_d", 1.14, 1.76, 0.0, 1.95, -0.36, 0.3, rng, heights=(0.3, 0.34),
                        lengths=(0.3, 0.32), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=1, moss_p=0.6)
    for b in tg + td:
        jb.moss_cap(m, r, m.uniq("mousse_pilier"), b, rng, th=P, cover=0.9, over=P / 2, sides=("+z", "-x", "+x"), fr=0.5)
    candle(m, 0, -1.45, 1.3 + P, 0.0, rng)
    candle(m, 1, 1.45, 1.95 + P, -0.02, rng)
    blk = m.box(r, "bloc_d", 1.76, 0.0, -0.22, 2.12, 0.74, 0.44, "rock_moss")
    jb.moss_cap(m, r, "mousse_bloc_d", blk, rng, th=P, cover=1.0, over=P / 2, sides=("+z", "+x"), fr=0.3)
    # frange libre qui pend du mur central devant le vide (ondule)
    top_c = max(t0, key=lambda b: b.hi[1])
    wb = m.bone("wave_0", pivot=(0.3, 2.24, -0.46 + 0.16))
    jb.vine_plane(m, wb, "cut_liane_mur_0", (0.3, 2.24, -0.46 + 0.16), 0.95, "+z", w=0.4)
    jb.vine_plane(m, d, "cut_liane_mur_1", (-0.6, 2.24, -0.46 + 0.16), 0.8, "+z", w=0.4)
    jb.vine_plane(m, d, "cut_liane_mur_2", (-1.3, 1.62, -0.5 + 0.14), 1.1, "+z", w=0.36)
    # ---- vegetation et ossements
    jb.fern(m, d, "fougere_d", (2.1, 0.02, -0.55), 7, 1.25, rng, pitch=(40, 70), w=0.46)
    jb.fern(m, d, "fougere_g", (-1.95, 0.02, -0.6), 5, 0.9, rng, pitch=(38, 64), w=0.4)
    for i, (x, z, h) in enumerate(((-2.0, 0.45, 0.32), (-1.6, 0.6, 0.28), (-1.05, 0.95, 0.24), (1.15, 0.8, 0.3),
                                   (1.75, 0.75, 0.34), (2.25, 0.5, 0.3), (0.0, 1.05, 0.2), (-1.85, -0.1, 0.3))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    for i, (x, z, L, ax) in enumerate(((0.25, 1.0, 0.24, 0), (0.62, 1.12, 0.18, 2), (-0.55, 1.05, 0.2, 0), (1.0, 1.0, 0.16, 2))):
        lo = [x - (L / 2 if ax == 0 else 0.025), 0.0, z - (L / 2 if ax == 2 else 0.025)]
        hi = [x + (L / 2 if ax == 0 else 0.025), 0.05, z + (L / 2 if ax == 2 else 0.025)]
        m.box(r, "os_%d" % i, *lo, *hi, "bone")
    m.box(r, "crane_sol", 0.4, 0.0, 0.78, 0.6, 0.16, 0.98, {"all": "skull", "+z": "skull_face"})
    m.fx("fx_leaf_0", (0.0, 2.5, -0.8))
    m.collide((-1.06, 0.0, -0.5, 1.06, 1.0, 0.7))
    m.collide((-1.36, 0.0, -1.12, 1.36, 1.62, -0.46))
    m.collide((-0.78, 1.62, -1.12, 0.78, 2.3, -0.46))
    m.collide((-1.76, 0.0, -0.32, -1.14, 1.3, 0.3))
    m.collide((1.14, 0.0, -0.36, 1.76, 1.95, 0.3))
    m.collide((1.76, 0.0, -0.22, 2.12, 0.74, 0.44))
    return m


def main():
    return jb.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-20, pitch=16)


if __name__ == "__main__":
    main()
