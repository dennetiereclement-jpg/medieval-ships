"""necro_trone_ruine (1.37.0, groupe F) : trone en ruine (case 15 de necro2.png).

Trone de blocs de pierre violacee empiles et ebreches : haut dossier (panneau central couronne d'un bloc,
colonne gauche moussue, colonne droite), assise, accoudoirs en piles de blocs qui descendent en gradins vers
l'avant ; un long tissu (rouge/noir sang, violet/noir necrotique, vert pourri impie, turquoise pale spectral)
tombe du haut du dossier, couvre l'assise et coule par-devant jusqu'a une flaque au sol (couleur de la coulee de
la variante). Rideaux de mousse sur la colonne gauche, mousse sur les blocs de droite, herbe.
~3.1 x 3.1 x 2.4 blocs. Os : wave_0 (pan avant du tissu, pivot au bord de l'assise), wave_1 (pan du dossier, pivot
en haut), fx_drip_0 (goutte au bas du tissu).
    python3 tools/necro/generate_necro_trone_ruine.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_f as nf  # noqa: E402

P = nf.P
NAME = "necro_trone_ruine"
REQUIRED = ("wave_0", "wave_1", "fx_drip_0")
SEAT = 0.9
ZS = 0.45      # devant de l'assise


def build():
    m = nf.Model(NAME)
    r = m.root
    rng = random.Random(15)
    B = {}

    def bx(name, *a, **kw):
        B[name] = m.box(r, name, *a, **kw)
        return B[name]

    # ---- assise, dossier central couronne d'un bloc
    bx("assise_bas", -0.56, 0.0, -0.5, 0.56, 0.46, ZS, "block")
    bx("assise_haut", -0.54, 0.46, -0.48, 0.54, SEAT, ZS - 0.02, "block_violet")
    ys = (SEAT - 0.3, 1.36, 1.84, 2.3, 2.7)
    for i in range(len(ys) - 1):
        d = (0.0, 0.03, -0.02, 0.02)[i]
        bx("dossier_%d" % i, -0.5 - d, ys[i], -0.86, 0.5 + d, ys[i + 1], -0.48, ("block", "block_b", "block_violet", "block")[i])
    bx("couronne", -0.2, 2.7, -0.88, 0.38, 3.08, -0.46, "block_light")
    bx("couronne_eclat", -0.42, 2.7, -0.84, -0.2, 2.86, -0.56, "block")
    # ---- colonne gauche (moussue) et colonne droite
    ys = (0.0, 0.62, 1.2, 1.8, 2.42)
    for i in range(len(ys) - 1):
        d = (0.0, 0.03, -0.02, 0.04)[i]
        bx("col_g_%d" % i, -0.96 - d, ys[i], -0.92 + d, -0.5, ys[i + 1], -0.4 - d,
           ("block", "block_violet", "block_b", "block_moss")[i])
    ys = (0.0, 0.58, 1.12, 1.66, 2.2, 2.58)
    for i in range(len(ys) - 1):
        d = (0.0, -0.02, 0.03, 0.0, 0.02)[i]
        bx("col_d_%d" % i, 0.5, ys[i], -0.96 - d, 1.0 + d, ys[i + 1], -0.44 + d,
           ("block_violet", "block", "block_violet", "block_b", "block_light")[i])
    # ---- accoudoir gauche : piles de blocs, gradin avant
    bx("acc_g_bas", -1.3, 0.0, -0.42, -0.56, 0.74, 0.5, "block_b")
    bx("acc_g_haut", -1.2, 0.74, -0.36, -0.56, 1.3, 0.34, "block_violet")
    bx("acc_g_eclat", -1.16, 1.3, -0.3, -0.84, 1.44, -0.02, "block")
    bx("gradin_g", -1.56, 0.0, 0.26, -1.0, 0.42, 0.84, "block_light")
    bx("gradin_g_bas", -1.62, 0.0, -0.2, -1.3, 0.26, 0.26, "block")
    bx("bloc_ar_g", -1.36, 0.0, -0.9, -0.96, 0.5, -0.42, "block")
    # ---- accoudoir droit : grosse pile qui descend vers l'avant droit
    bx("acc_d_bas", 0.56, 0.0, -0.44, 1.4, 0.8, 0.46, "block")
    bx("acc_d_haut", 0.56, 0.8, -0.4, 1.26, 1.4, 0.32, "block_b")
    bx("acc_d_eclat", 0.84, 1.4, -0.36, 1.2, 1.54, -0.04, "block_violet")
    bx("gradin_d", 0.9, 0.0, 0.46, 1.56, 0.52, 0.9, "block_violet")
    bx("gradin_d_2", 1.4, 0.0, -0.3, 1.68, 0.36, 0.46, "block")
    bx("bloc_ar_d", 1.0, 0.0, -0.92, 1.5, 0.96, -0.36, "block_b")
    bx("bloc_ar_d_haut", 1.04, 0.96, -0.86, 1.42, 1.22, -0.46, "block")
    # dalles au pied
    for i, (x0, z0, x1, z1, h) in enumerate(((-0.86, 0.5, -0.5, 0.86, 0.06), (0.5, 0.6, 0.88, 0.98, 0.05),
                                             (-0.4, 1.04, 0.1, 1.3, 0.04))):
        bx("dalle_%d" % i, x0, 0.0, z0, x1, h, z1, "block" if i % 2 else "block_dark")
    # ---- tissu : pan du dossier (wave_1), couverture de l'assise, pan avant (wave_0), flaque
    back = m.bone("wave_1", pivot=(0.0, 2.68, -0.44))
    m.box(back, "tissu_dos", -0.4, SEAT + 0.04, -0.47, 0.36, 2.68, -0.42, "cloth")
    m.box(r, "tissu_haut", -0.38, 2.66, -0.88, 0.36, 2.72, -0.42, "cloth")
    m.box(r, "tissu_assise", -0.44, SEAT, -0.42, 0.44, SEAT + 0.06, ZS + 0.12, "cloth")
    fall = m.bone("wave_0", pivot=(0.0, SEAT + 0.04, ZS + 0.09))
    m.box(fall, "tissu_avant", -0.44, 0.44, ZS + 0.07, 0.44, SEAT + 0.04, ZS + 0.12, "cloth")
    xs = (-0.44, -0.32, -0.2, -0.08, 0.04, 0.16, 0.28, 0.44)
    for i in range(len(xs) - 1):
        L = (0.2, 0.27, 0.12, 0.26, 0.16, 0.24, 0.1)[i]
        m.box(fall, "frange_%d" % i, xs[i] + P / 4, 0.44 - L, ZS + 0.075, xs[i + 1] - P / 4, 0.46, ZS + 0.115, "cloth")
    # coulures du tissu : bords du pan du dossier, cotes de l'assise
    for i, (x, y, L) in enumerate(((-0.43, 2.4, 0.3), (-0.43, 1.8, 0.42), (-0.43, 1.3, 0.2), (0.39, 2.5, 0.5),
                                   (0.39, 1.9, 0.26), (0.39, 1.4, 0.36))):
        m.box(back, "coulure_dos_%d" % i, x - P / 2 if x < 0 else x - P, y - L, -0.465, x + P if x < 0 else x + P / 2, y,
              -0.43, "cloth")
    for s, nm in ((-1, "g"), (1, "d")):
        for i, (z, L) in enumerate(((-0.3, 0.22), (0.0, 0.36), (0.3, 0.16))):
            x0, x1 = sorted((s * 0.44, s * 0.5))
            m.box(r, "coulure_assise_%s_%d" % (nm, i), x0, SEAT + 0.04 - L, z - 0.05, x1, SEAT + 0.05, z + 0.05, "cloth")
    # trainees de la coulee sur la colonne droite et le dossier
    for i, (nm, fr, L) in enumerate((("col_d_4", 0.3, 0.7), ("col_d_3", 0.65, 0.5), ("couronne", 0.6, 0.3))):
        nf.streak(m, r, "trainee_%d" % i, B[nm], "+z", fr, L, w=2 * P, mat="flow", drop=0.05 if i % 2 else 0)
    # coulee jusqu'au sol puis flaque (couleur de la coulee)
    # le tissu continue jusqu'au sol (partie basse fixe, juste devant le pan qui ondule) et s'y amasse en plis
    m.box(r, "tissu_bas", -0.42, 0.0, ZS + 0.135, 0.42, 0.36, ZS + 0.19, "cloth")
    for i, (x0, x1, L) in enumerate(((-0.42, -0.22, 0.08), (0.0, 0.18, 0.06), (0.26, 0.42, 0.1))):
        m.box(r, "tissu_bas_coulure_%d" % i, x0, 0.36, ZS + 0.14, x1, 0.36 + L, ZS + 0.185, "cloth")
    m.box(r, "tissu_sol", -0.5, 0.0, ZS + 0.19, 0.46, 0.07, ZS + 0.52, "cloth")
    m.box(r, "tissu_pli_0", -0.34, 0.07, ZS + 0.19, 0.06, 0.15, ZS + 0.4, "cloth")
    m.box(r, "tissu_pli_1", 0.12, 0.07, ZS + 0.22, 0.36, 0.12, ZS + 0.34, "cloth")
    # flaque au sol (couleur de la coulee de la variante)
    m.box(r, "flaque_0", -0.66, 0.0, ZS + 0.4, 0.5, P, 1.1, "flow")
    m.box(r, "flaque_1", -0.46, 0.0, 1.1, 0.26, P * 0.75 + 0.01, 1.3, "flow")
    m.box(r, "flaque_2", 0.5, 0.0, 0.62, 0.68, P + 0.01, 0.94, "flow")
    m.box(r, "flaque_3", -0.9, 0.0, 0.74, -0.66, P * 0.6 + 0.01, 1.0, "flow")
    # ---- mousse
    nf.crust(m, m.detail, "mousse_col_g", B["col_g_3"], "moss", th=P, cover=0.95, rng=rng)
    nf.crust(m, m.detail, "mousse_acc_d", B["acc_d_haut"], "moss", th=P, cover=0.6, rng=rng)
    nf.crust(m, m.detail, "mousse_gradin_d", B["gradin_d_2"], "moss", th=P, cover=0.7, rng=rng)
    nf.crust(m, m.detail, "mousse_gradin_g", B["gradin_g_bas"], "moss", th=P, cover=0.8, rng=rng)
    nf.moss_hang(m, "mousse_col_g_av", -0.73, 2.42, -0.4, 0.46, 1.1, axis="z", sgn=1)
    nf.moss_hang(m, "mousse_col_g_cote", -0.96, 2.42, -0.66, 0.5, 0.9, axis="x", sgn=-1)
    nf.moss_hang(m, "mousse_dossier", -0.5, 2.3, -0.3, 0.3, 0.7, axis="x", sgn=1)
    nf.moss_hang(m, "mousse_acc_d", 1.0, 1.4, 0.32, 0.4, 0.5, axis="z", sgn=1)
    nf.moss_hang(m, "mousse_gradin_d", 1.68, 0.36, 0.1, 0.5, 0.3, axis="x", sgn=1)
    nf.vine(m, "liane_col_g", (-0.62, 2.42, -0.38 + P), 1.4, "z", 1, leaves=0.5)
    nf.vine(m, "liane_dossier", (-0.44, 2.7, -0.46), 0.8, "z", 1, leaves=0.4)
    for i, (x, z, h) in enumerate(((-1.78, 0.6, 0.3), (1.8, 0.7, 0.3), (-1.1, 1.0, 0.24), (1.3, 1.08, 0.24),
                                   (1.85, -0.5, 0.28), (-1.75, -0.6, 0.26), (0.6, 1.2, 0.18))):
        nf.tuft(m, "herbe_%d" % i, x, z, h=h, w=0.32, mat="cut_grass" if i % 3 else "cut_grass_b")
    m.fx("fx_drip_0", (-0.05, 0.3, ZS + 0.1))
    m.collide((-0.56, 0.0, -0.5, 0.56, SEAT + 0.06, ZS + 0.12))
    m.collide((-1.0, 0.0, -0.96, 1.02, 2.7, -0.4))
    m.collide((-1.3, 0.0, -0.42, -0.56, 1.3, 0.5))
    m.collide((0.56, 0.0, -0.92, 1.5, 1.4, 0.46))
    m.collide((-1.56, 0.0, 0.26, -1.0, 0.42, 0.84))
    m.collide((0.9, 0.0, 0.46, 1.56, 0.52, 0.9))
    return m


# lumiere cuite legere : reflet de la couleur du tissu sur la pierre voisine, et faible lueur d'ambiance (pierre
# assombrie vers le sol : moins plate)
SOURCES = ({"box": ((-0.44, SEAT, -0.47), (0.44, 2.7, -0.42)), "r": 0.75, "k": 0.42},
           {"box": ((-0.44, 0.0, -0.42), (0.44, SEAT + 0.06, ZS + 0.52)), "r": 0.7, "k": 0.4},
           {"p": (0.0, 1.4, 0.2), "r": 3.2, "k": 0.1})


def main():
    return nf.finish(build(), light=3, required=REQUIRED, sources=SOURCES, yaw=-14, pitch=20, tint="cloth", ao=0.36)


if __name__ == "__main__":
    main()
