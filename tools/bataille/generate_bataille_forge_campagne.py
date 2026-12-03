"""bataille_forge_campagne (1.40.0, groupe J, 6 couleurs) : forge de campagne (case 11 de siege.png).

Forge de pierre sous un auvent dechire : haute cheminee de pierre claire en assises croisees (fumee au sommet),
contre-coeur de briques sombres noircies de suie ouvert par un grand ATRE VOUTE (fond et joues en briques incandescentes,
voussoirs en gradins), hotte en gradins ; foyer sur une table de pierre (dalles claires)
portee par deux piles, avec une GUEULE ouverte devant ou rougeoie un lit de charbon (cubes glow, pulse_) contre un
fond incandescent ; sur la table, un cercle de pierres plein de braises (pulse_) et une flamme animee en images
(flip_feu_f0..f2) ; reflet orange cuit sur toutes les pierres et le bois autour (lumiere cuite du foyer). Enclume
a bigorne sur un billot de bois, marteau pose sur la table de l'enclume, tenailles qui serrent une barre chauffee au
rouge sur la table du foyer, seau / tonneau de trempe, caisses ; a gauche, une echelle appuyee contre la poutre
avant et une caisse de fleches pointe en l'air ; poteaux d'angle, poutres, ferrures. Auvent de la couleur en deux
pans affaisses (gauche : du poteau a la cheminee ; droite : de la cheminee au poteau droit) au bord bas dechire,
lambrequins avant en dents dechirees (wave_), lambrequins de cote (wavez_). Sol de terre battue eclaire par le
foyer, herbes, cailloux, charbon epars.
~5 x 3.8 x 3.2 blocs. Os : flip_feu_f0..f2, pulse_0 (braises du foyer), pulse_1 (gueule), wave_*, wavez_0..1 ;
points fx_smoke_0 (cheminee), fx_spark_0 (foyer), fx_spark_1 (enclume), fx_ember_0 (foyer). light 13.
Collisions : cheminee, contre-coeur, foyer, billot et enclume, poteaux, tonneau, caisses (on passe sous l'auvent).
    python3 tools/bataille/generate_bataille_forge_campagne.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_j as bj  # noqa: E402

P = bj.P
NAME = "bataille_forge_campagne"
REQUIRED = ("flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "pulse_0", "pulse_1", "fx_smoke_0", "fx_spark_0",
            "fx_ember_0", "wave_0", "wavez_0")
FIRE = (0.47, 0.92, -0.27)          # pied de la flamme (sur la table du foyer)
SOURCES = ({"p": (FIRE[0], FIRE[1] + 0.35, FIRE[2]), "r": 2.9, "k": 1.45},
           {"p": (0.47, 1.3, -0.8), "r": 1.9, "k": 1.4},
           {"p": (0.32, 0.32, 0.25), "r": 1.5, "k": 1.0})
ZF, ZB = 0.62, -1.28                 # poteaux avant / arriere
XL, XR = -2.36, 2.42                 # poteaux gauche / droit
CH = (-1.46, -0.74, -1.02, -0.14)    # cheminee x0, x1, z0, z1


def build():
    m = bj.Model(NAME)
    r = m.root
    rng = random.Random(1140)
    # --- cheminee de pierre claire (assises croisees), chapeau
    bj.pillar(m, r, "cheminee", CH[0], CH[1], 0.0, 3.62, CH[2], CH[3], rng, mat="block_l", alt="block", alt_p=0.25)
    m.box(r, "cheminee_chapeau", CH[0] - 0.06, 3.62, CH[2] - 0.06, CH[1] + 0.06, 3.76, CH[3] + 0.06, "block_l")
    m.box(r, "cheminee_bouche", CH[0] + 0.12, 3.76, CH[2] + 0.12, CH[1] - 0.12, 3.8, CH[3] - 0.12, "block_s")
    # --- contre-coeur de briques de pierre sombre suie, ouvert au-dessus de la table par un grand ATRE VOUTE :
    # fond et joues en briques incandescentes (cubes glow), voussoirs en gradins ; reflet orange cuit autour
    m.box(r, "contrecoeur_bas", CH[1], 0.0, -1.16, 1.42, 0.9, -0.72, "brick_d")
    m.box(r, "contrecoeur_g", CH[1], 0.9, -1.16, -0.08, 1.85, -0.72 - P, "brick_d")
    m.box(r, "contrecoeur_d", 1.02, 0.9, -1.16, 1.42, 1.85, -0.72 - P, "brick_d")
    m.box(r, "atre_dos", -0.08, 0.9, -1.16, 1.02, 1.85, -1.02, "brick_d")
    m.box(r, "contrecoeur_haut", CH[1], 1.85, -1.16, 1.4, 2.7, -0.72, "brick_d")
    m.box(r, "glow_atre_fond", -0.06, 0.9, -1.02, 1.0, 1.72, -0.985, "glow_brick", ground=False)
    m.box(r, "glow_atre_joue_g", -0.08, 0.9, -0.97, -0.05, 1.6, -0.76, "glow_brick", ground=False)
    m.box(r, "glow_atre_joue_d", 0.99, 0.9, -0.97, 1.02, 1.6, -0.76, "glow_brick", ground=False)
    for i, (x0, x1, y0) in enumerate(((-0.08, 0.1, 1.42), (0.1, 0.27, 1.6), (0.27, 0.73, 1.72), (0.73, 0.9, 1.6),
                                      (0.9, 1.02, 1.42))):
        m.box(r, "voussoir_%d" % i, x0, y0, -1.02, x1, 1.85, -0.72 + P * (i % 2), "block_d")
    for i, (x, y, w, h, mat) in enumerate(((-0.42, 2.05, 0.4, 0.26, "block_d"), (1.15, 2.32, 0.3, 0.24, "block_s"),
                                           (-0.45, 1.2, 0.36, 0.3, "block"), (1.22, 1.3, 0.28, 0.26, "block_d"),
                                           (0.2, 2.45, 0.34, 0.22, "block_s"))):
        m.box(r, "contrecoeur_pierre_%d" % i, x - w / 2, y - h / 2, -0.8, x + w / 2, y + h / 2,
              -0.72 - (P if 0.9 <= y < 1.85 else 0) + P * (1 + i % 2), mat)
    for i, (ya, yb, zf) in enumerate(((1.92, 2.16, -0.36), (2.16, 2.4, -0.5), (2.4, 2.64, -0.62))):
        m.box(r, "hotte_%d" % i, CH[1] + 0.05 * i, ya, -0.72, 1.38 - 0.05 * i, yb, zf,
              {"all": "brick_d", "-y": "block_s"})
    # --- foyer : deux piles, fond de gueule, table de dalles
    bj.courses(m, r, "pile_g", -0.72, -0.36, 0.0, 0.72, -0.62, 0.48, rng, mat="block", alt="block_l", alt_p=0.4,
               heights=(0.24,), lengths=(0.4,), jx=(0,))
    bj.courses(m, r, "pile_d", 1.02, 1.38, 0.0, 0.72, -0.62, 0.48, rng, mat="block", alt="block_l", alt_p=0.4,
               heights=(0.24,), lengths=(0.4,), jx=(0,))
    bj.courses(m, r, "gueule_fond", -0.36, 1.02, 0.0, 0.72, -0.62, -0.26, rng, mat="block_s", heights=(0.24,),
               lengths=(0.45, 0.5), jzb=(0,), jz=(0,))
    # fond incandescent et lit de charbon dans la gueule (on voit le foyer rougeoyer de l'interieur)
    pu1 = m.bone("pulse_1", pivot=(0.33, 0.1, 0.0))
    m.box(pu1, "glow_gueule_fond", -0.3, 0.06, -0.255, 0.96, 0.5, -0.215, "glow_coal", ground=False)
    bj.embers_bed(m, pu1, "gueule_braises", (-0.32, -0.2), (0.98, 0.4), 0.03, rng, n=16, s=(0.1, 0.18))
    m.box(r, "gueule_cendres", -0.34, 0.0, -0.24, 1.0, 0.03, 0.44, "char")
    for i, (x0, x1) in enumerate(((-0.8, -0.05), (-0.05, 0.68), (0.68, 1.46))):
        m.box(r, "table_dalle_%d" % i, x0, 0.72, -0.74 + 0.02 * i, x1, 0.88 + 0.015 * (i % 2), 0.58 - 0.02 * (i % 2),
              "block_l" if i == 1 else "block")
    # cercle de pierres du feu, braises, flamme animee
    ring = []
    for i, (cx, cz, sx, sz) in enumerate(((0.06, -0.27, 0.13, 0.62), (0.88, -0.27, 0.13, 0.62),
                                          (0.47, -0.62, 0.7, 0.12), (0.47, 0.08, 0.7, 0.12))):
        ring.append(m.box(r, "foyer_bord_%d" % i, cx - sx / 2, 0.9, cz - sz / 2, cx + sx / 2, 1.02 + 0.02 * (i % 2),
                          cz + sz / 2, "block_d", ground=False))
    m.box(r, "foyer_cendres", 0.13, 0.9, -0.56, 0.81, 0.93, 0.02, "ash", ground=False)
    pu0 = m.bone("pulse_0", pivot=(FIRE[0], 0.95, FIRE[2]))
    bj.embers_bed(m, pu0, "foyer_braises", (0.15, -0.54), (0.79, 0.0), 0.93, rng, n=8, s=(0.09, 0.15))
    bj.embers_bed(m, pu0, "atre_braises", (0.0, -0.97), (0.95, -0.78), 0.9, rng, n=7, s=(0.1, 0.16))
    bj.fire_flip(m, r, "feu", (FIRE[0], 0.95, FIRE[2]), h=0.95, w=0.78, frames=3, tongues=2)
    m.fx("fx_ember_0", (FIRE[0], 1.45, FIRE[2]))
    m.fx("fx_spark_0", (FIRE[0], 1.15, FIRE[2] + 0.05))
    m.fx("fx_smoke_0", ((CH[0] + CH[1]) / 2, 3.95, (CH[2] + CH[3]) / 2))
    # tenailles et barre chauffee au rouge sur la table du foyer, petit tas de charbon
    bj.tongs(m, r, "tenailles", (-0.32, 0.88, 0.3), yaw=12.0, L=0.6, hot=True)
    for i, (x, z) in enumerate(((1.15, 0.25), (1.27, 0.12), (1.2, 0.0))):
        with m.prop("charbon_%d" % i):
            m.box(r, "charbon_%d" % i, x - 0.05, 0.88, z - 0.045, x + 0.05, 0.94 + 0.015 * i, z + 0.045, "char",
                  rot=bj.rot(y=20 * i))
    # --- enclume sur un billot, marteau
    m.box(r, "billot_bas", 1.5, 0.0, -0.14, 2.56, 0.22, 0.78, {"all": "planks_v", "+y": "end"})
    m.box(r, "billot_haut", 1.56, 0.22, -0.06, 2.5, 0.44, 0.7, {"all": "planks_v", "+y": "end"})
    bj.anvil(m, r, "enclume", (2.03, 0.44, 0.32), s=1.7)
    top = 0.44 + 0.45 * 1.7
    bj.hammer(m, r, "marteau", (2.06, top, 0.26), yaw=-24.0, L=0.62, s=1.5)
    m.fx("fx_spark_1", (1.9, top + 0.12, 0.3))
    # --- tonneau de trempe, caisses
    bj.barrel(m, r, "tonneau", (2.0, 0.0, -0.72), r=0.27, h=0.66)
    with m.prop("caisse_d"):
        bj.crate(m, r, "caisse_d", (1.62, 0.0, -1.32), (2.36, 0.52, -1.02), brace="x")
    with m.prop("caisse_d2"):
        bj.crate(m, r, "caisse_d2", (2.22, 0.0, 0.9), (2.62, 0.34, 1.26), brace=None)
    # --- poteaux, poutres, ferrures
    poles = {}
    for nm, (x, z, h) in (("ag", (XL, ZF, 2.98)), ("rg", (XL, ZB, 2.98)), ("ad", (XR, ZF, 2.52)), ("rd", (XR, ZB, 2.52))):
        poles[nm] = (x, z, h)
        m.beam(r, "poteau_%s" % nm, x - 0.09, 0.0, z - 0.09, x + 0.09, h, z + 0.09)
        m.box(r, "ferrure_%s" % nm, x - 0.105, h - 0.3, z - 0.105, x + 0.105, h - 0.2, z + 0.105, "iron")
    m.beam(r, "sabliere_g", XL - 0.1, 2.98, ZB - 0.12, XL + 0.1, 3.12, ZF + 0.14)
    m.beam(r, "sabliere_d", XR - 0.1, 2.52, ZB - 0.12, XR + 0.1, 2.66, ZF + 0.14)
    m.beam(r, "poutre_avant_g", XL + 0.1, 2.84, ZF - 0.08, CH[0], 2.98, ZF + 0.08)
    bj.rod(m, r, "poutre_avant_d", (CH[1], 3.22, ZF), (XR - 0.1, 2.62, ZF), w=0.15, mat="beam_h")
    m.box(r, "ferrure_poutre", XL - 0.12, 2.86, ZF - 0.12, XL + 0.12, 2.94, ZF + 0.12, "iron")
    # --- echelle appuyee contre la poutre avant, fleches dans une caisse
    bj.ladder(m, m.detail, "echelle", (-2.0, 0.0, 1.1), (-1.86, 2.84, ZF + 0.16), w=0.46, rungs=8)
    with m.prop("caisse_fleches"):
        bj.crate(m, r, "caisse_fleches", (-2.72, 0.0, 0.82), (-2.3, 0.36, 1.2), brace=None)
    for i, (x, z, lx) in enumerate(((-2.62, 0.94, -0.05), (-2.5, 1.06, 0.03), (-2.4, 0.92, 0.08))):
        bj.arrow_up(m, r, "fleche_%d" % i, (x, 0.3, z), (x + lx, 1.0 + 0.05 * i, z + 0.02), w=0.045, head=0.2)
    # --- auvent : deux pans affaisses de la couleur, lambrequins
    z0, z1 = ZB - 0.18, ZF + 0.2
    left = bj.roof_sag(m, r, "pan_g", (CH[0] + 0.02, 3.34), (XL - 0.16, 3.05), z0, z1, sag=0.06, n=2)
    right = bj.roof_sag(m, r, "pan_d", (CH[1] - 0.02, 3.4), (XR + 0.16, 2.6), z0, z1, sag=0.16, n=4)
    k = bj.valance_run(m, "lambrequin_g", list(reversed(left)), z1 + 0.035, 0.55, "cut_valance", 0, per=2)
    k = bj.valance_run(m, "lambrequin_d", right, z1 + 0.035, 0.62, "cut_valance", k, per=2)
    bj.side_valance(m, "lambrequin_cote_d", XR + 0.19, 2.6, z0, z1, 0.5, "cut_valance", 0)
    bj.side_valance(m, "lambrequin_cote_g", XL - 0.19, 3.05, z0, z1, 0.42, "cut_valance", 1, sub=(1.0, 0.0, 0.0, 1.0))
    # --- sol : terre battue eclairee, herbes, cailloux, charbon epars
    bj.patch(m, r, "sol_terre", (0.0, 0.0), 5.0, 3.0, y=0.02, mat="cut_patch_dirt")
    bj.patch(m, r, "sol_eclaire", (0.4, 0.75), 2.6, 1.3, y=0.045, mat="cut_patch_lit")
    bj.patch(m, r, "sol_herbe_g", (-2.0, 1.2), 1.1, 0.8, y=0.06)
    bj.patch(m, r, "sol_herbe_d", (1.6, 1.2), 1.0, 0.7, y=0.065, mat="cut_patch_grass", flip=True)
    bj.scatter_grass(m, r, "herbe", ((-2.5, 0.45), (-1.55, 1.3), (-0.9, 1.15), (1.3, 1.3), (2.45, 0.3),
                                     (2.45, -1.0), (-2.5, -0.6), (-0.15, 1.35)), rng)
    for i, (x, z) in enumerate(((-1.2, 1.3), (0.9, 1.25), (1.45, 1.05), (-0.4, 1.1), (2.6, -0.3))):
        bj.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.07, 0.1), rng)
    # --- collisions
    m.collide((CH[0], 0.0, CH[2], CH[1], 3.76, CH[3]))
    m.collide((CH[1], 0.0, -1.16, 1.42, 2.7, -0.72))
    m.collide((-0.8, 0.0, -0.74, 1.46, 0.9, 0.58))
    m.collide((1.5, 0.0, -0.14, 2.56, 1.2, 0.78))
    m.collide((1.73, 0.0, -1.0, 2.27, 0.66, -0.45))
    m.collide((1.62, 0.0, -1.32, 2.36, 0.52, -1.02))
    for nm, (x, z, h) in poles.items():
        m.collide((x - 0.1, 0.0, z - 0.1, x + 0.1, h, z + 0.1))
    return m


def main():
    return bj.finish(build(), light=13, required=REQUIRED, sources=SOURCES, yaw=-18, pitch=21, zoom=0.62)


if __name__ == "__main__":
    main()
