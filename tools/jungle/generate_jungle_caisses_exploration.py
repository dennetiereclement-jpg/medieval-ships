"""jungle_caisses_exploration (1.37.0, groupe A) : caisses d'exploration (case 8 de jungle.png).

Grande caisse a croisillons a gauche (tissu violet drape sur le dessus et l'avant, rouleau de corde), caisse du fond
et caisse empilee dessus (corde qui pend en boucles), coffre ouvert a droite (couvercle releve, cartes roulees,
gemmes et pieces), lianes et mousse sur les aretes, fougeres derriere, herbes et caillou au pied.
~4 x 2.2 x 3 blocs. Os : wave_0 (liane de la caisse haute), fx_leaf_0 (fougere du fond).
    python3 tools/jungle/generate_jungle_caisses_exploration.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_caisses_exploration"
REQUIRED = ("wave_0", "fx_leaf_0")


def chest(m, bone, x0, x1, z0, z1, h=0.55):
    """Coffre ouvert : fond, quatre parois de planches, cornieres de fer, couvercle releve en arriere (repere
    tourne autour de la charniere), contenu : cartes roulees, gemmes, pieces."""
    t = 1.5 * P
    m.box(bone, "coffre_fond", x0 + t, 0.0, z0 + t, x1 - t, 0.12, z1 - t, "crate")
    m.box(bone, "coffre_av", x0, 0.0, z1 - t, x1, h, z1, "crate")
    m.box(bone, "coffre_ar", x0, 0.0, z0, x1, h, z0 + t, "crate")
    m.box(bone, "coffre_g", x0, 0.0, z0 + t, x0 + t, h, z1 - t, "crate_v")
    m.box(bone, "coffre_d", x1 - t, 0.0, z0 + t, x1, h, z1 - t, "crate_v")
    for i, (ya, yb) in enumerate(((0.0, 0.1), (h - 0.1, h + P * 0.5))):
        m.beam(m.root, "coffre_cein_%d" % i, x0 - P * 0.5, ya, z1 - P * 0.5, x1 + P * 0.5, yb, z1 + P * 0.5)
    for i, xa in enumerate((x0 - P * 0.5, x1 - 2.5 * P)):
        for j, (ya, yb) in enumerate(((0.0, 0.14), (h - 0.14, h + P))):
            m.box(bone, "coffre_coin_%d_%d" % (i, j), xa, ya, z1 - 2 * P, xa + 3 * P, yb, z1 + P, "paint_teal")
    m.box(bone, "coffre_serrure", (x0 + x1) / 2 - 1.5 * P, h - 0.2, z1 + P * 0.5, (x0 + x1) / 2 + 1.5 * P, h - 0.04,
          z1 + 1.5 * P, "iron")
    # contenu
    m.box(bone, "coffre_pieces", x0 + t, 0.12, z0 + t, x1 - t, h - 0.14, z1 - t, "gold")
    for i, (x, z, c) in enumerate(((x0 + 0.3, z1 - 0.2, "gem_g"), (x0 + 0.42, z1 - 0.26, "gem_b"),
                                    (x0 + 0.62, z1 - 0.18, "gem_g"), (x1 - 0.32, z1 - 0.22, "gem_b"),
                                    (x1 - 0.5, z1 - 0.3, "gem_g"))):
        m.box(bone, "coffre_gemme_%d" % i, x - 1.5 * P, h - 0.14, z - 1.5 * P, x + 1.5 * P, h - 0.14 + 2.5 * P,
              z + 1.5 * P, c)
    for i, (x, z, a) in enumerate(((x0 + 0.42, (z0 + z1) / 2 - 0.05, 14), (x1 - 0.45, (z0 + z1) / 2 + 0.02, -18))):
        m.box(bone, "carte_%d" % i, x - 0.17, h - 0.2, z - 0.035, x + 0.17, h + 0.26, z + 0.035,
              {"all": "paper", "+y": "paper", "-y": "paper"}, rot=ja.rot(x=-12 + 6 * i, y=a, z=4 - 8 * i))
    # couvercle ouvert (charniere sur l'arete arriere haute)
    fr = m.frame((0, h, z0), ja.rot(x=-112))
    lz1 = z0 + (z1 - z0) - P
    m.box(bone, "couv_panneau", x0 + P, h, z0, x1 - P, h + 0.09, lz1, {"all": "crate", "-y": "planks"}, frame=fr)
    m.box(bone, "couv_bord_av", x0, h, lz1 - t, x1, h + 0.16, lz1 + P, "beam_h", frame=fr)
    m.box(bone, "couv_bord_ar", x0, h, z0, x1, h + 0.16, z0 + t, "beam_h", frame=fr)
    m.box(bone, "couv_bord_g", x0, h, z0 + t, x0 + t, h + 0.16, lz1 - t, "beam_v", frame=fr)
    m.box(bone, "couv_bord_d", x1 - t, h, z0 + t, x1, h + 0.16, lz1 - t, "beam_v", frame=fr)
    m.box(bone, "couv_fer", (x0 + x1) / 2 - 1.5 * P, h + 0.09, lz1 - 0.14, (x0 + x1) / 2 + 1.5 * P, h + 0.2, lz1 + 1.5 * P,
          "iron", frame=fr)


def rope_coil(m, bone, c, r=0.17, y=0.0):
    """Rouleau de corde pose : anneau de 8 troncons (tournes de 45 deg) et dessus en spirale (plan decoupe)."""
    cx, cz = c
    hs = (0.08, 0.125, 0.1, 0.145)
    for i in range(8):
        a = i * 45.0 + 22.5
        ar = math.radians(a)
        px, pz = cx + r * math.cos(ar), cz - r * math.sin(ar)
        L = 2 * r * math.tan(math.radians(22.5)) + 1.5 * P
        m.box(bone, "corde_rouleau_%d" % i, px - 1.25 * P, y, pz - L / 2, px + 1.25 * P, y + hs[i % 4], pz + L / 2,
              {"all": "rope_v", "-y": None}, rot=ja.rot(y=a))
    m.plane_xz(bone, "rouleau_dessus", cx - r - 2 * P, cz - r - 2 * P, cx + r + 2 * P, cz + r + 2 * P, y + 0.165,
               "cut_rope_coil")


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(8)
    # --- grande caisse (gauche), caisse support (droite, derriere le coffre), caisse haute posee sur les deux
    ja.crate(m, r, "grande", (-1.95, 0.0, -0.62), (0.32, 1.1, 0.75), brace="x")
    ja.crate(m, r, "fond", (0.36, 0.0, -1.15), (1.5, 1.1, 0.02), brace="x")
    ja.crate(m, r, "haute", (-0.26, 1.1, -0.92), (1.3, 2.08, -0.02), brace=None, bands=True)
    m.beam(r, "haute_milieu", -0.18, 1.52, -0.02, 1.22, 1.64, 0.02 + P * 0.5)
    # --- coffre ouvert (droite devant)
    chest(m, r, 0.42, 1.86, 0.36, 1.18)
    # --- tissu violet drape sur la grande caisse (dessus + pan avant dechire)
    m.plane_xz(r, "tissu_dessus", -1.58, -0.1, -0.12, 0.79, 1.1 + 2.5 * P, "cut_cloth_purple", sub=(0, 0, 1, 0.45))
    m.plane_xy(r, "tissu_avant", -1.58, 0.3, -0.12, 1.16, 0.75 + 2 * P, "cut_cloth_purple", sub=(0, 0.2, 1, 1))
    # --- corde : rouleau sur la grande caisse, boucle devant, montee vers la caisse haute, boucle sur sa face
    rope_coil(m, r, (-0.62, -0.25), y=1.1 + P)
    with m.prop("corde_boucle"):
        ja.rope_line(m, r, "corde_boucle", (-0.75, 1.17, 0.8), (0.1, 1.15, 0.81), sag=0.55, n=7)
    with m.prop("corde_montee"):
        ja.rope_line(m, r, "corde_montee", (0.1, 1.15, 0.81), (0.3, 2.12, 0.02), n=5)
    with m.prop("corde_dessus"):
        ja.rope_line(m, r, "corde_dessus", (0.3, 2.12, 0.02), (0.5, 2.12, -0.88), n=3)
    with m.prop("corde_haute"):
        ja.rope_line(m, r, "corde_haute", (0.36, 2.1, 0.06), (1.22, 1.62, 0.06), sag=0.3, n=5)
    # --- mousse et lianes
    m.box(r, "mousse_grande", -1.97, 1.08, -0.64, -1.25, 1.16, 0.77, "moss")
    m.box(r, "mousse_haute", 0.82, 2.06, -0.94, 1.32, 2.13, 0.0, "moss")
    m.plane_xy(r, "mousse_av_g", -1.98, 0.32, -1.62, 1.12, 0.75 + 3 * P, "cut_moss")
    m.plane_zy(r, "mousse_cote_g", -0.5, 0.3, 0.4, 1.12, -1.95 - 2 * P, "cut_moss", flip=True)
    wv = m.bone("wave_0", pivot=(1.3, 2.09, 0.0))
    m.plane_xy(wv, "liane_haute", 1.02, 1.2, 1.36, 2.09, -0.02 + 3 * P, "cut_moss", flip=True)
    ja.vine(m, r, "liane_haute_d", (1.3 + 2 * P, 2.08, -0.45), 1.0, 0.24, axis="x")
    ja.vine(m, r, "liane_fond", (1.5 + 2 * P, 1.1, -0.7), 0.8, 0.22, axis="x", flip=True)
    # --- vegetation : grande fougere derriere a gauche, fougere a gauche devant, fougere a droite, herbes, caillou
    ja.fern(m, r, "fougere_fond", (-1.15, 0.0, -1.1), n=8, L=1.6, W=0.55, rng=rng, elev=(60, 84), droop=32)
    ja.fern(m, r, "fougere_g", (-2.15, 0.0, 0.3), n=6, L=1.05, W=0.4, rng=rng, yaw0=100, spread=200)
    ja.fern(m, r, "fougere_d", (2.05, 0.0, -0.3), n=7, L=1.2, W=0.44, rng=rng, elev=(55, 80))
    for i, (x, z) in enumerate(((-1.2, 0.95), (-0.45, 0.98), (1.95, 1.05), (0.25, 1.1), (-1.85, 0.95))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.28 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol_g", (-0.9, 0.55), 2.6, 1.3, y=0.02)
    ja.patch(m, r, "sol_d", (1.2, 0.75), 1.4, 1.2, y=0.04, flip=True)
    ja.rock(m, r, "caillou", (-0.75, 1.05), (0.2, 0.08, 0.16), rng)
    m.fx("fx_leaf_0", (-1.1, 1.5, -1.05))
    m.collide((-1.95, 0.0, -0.62, 0.32, 1.1, 0.75))
    m.collide((0.36, 0.0, -1.15, 1.5, 1.1, 0.02))
    m.collide((-0.26, 1.1, -0.92, 1.3, 2.08, -0.02))
    m.collide((0.42, 0.0, 0.36, 1.86, 0.55, 1.18))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-18, pitch=24)


if __name__ == "__main__":
    main()
