"""jungle_totem_casse (1.37.0, groupe A) : totem tribal casse (case 4 de jungle.png).

Totem de bois sculpte et peint qui penche : base de planches fendues ceinturee de corde, bloc a motifs rouges /
sarcelle / cremes, cou, bloc a grande bouche ouverte (machoire en saillie), tete aux yeux et sourcils peints, nez,
crete ; bras transversaux (le droit casse et tombant) portant des lanieres de tissu rouge et de la mousse ; un
fragment casse a encoche en V appuye contre la base, eclats et racines au pied, fougeres derriere.
~2.6 x 3.6 x 2 blocs. Os : wave_0 / wave_1 (tissus rouges), wave_2 (mousse du bras), fx_leaf_0.
    python3 tools/jungle/generate_jungle_totem_casse.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_totem_casse"
REQUIRED = ("wave_0", "wave_1", "wave_2", "fx_leaf_0")
LEAN_Z, LEAN_X = -13.0, -3.0
PIV = (-0.2, 0.0, -0.05)
Y0 = 0.16


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(4)
    fr = m.frame(PIV, ja.rot(x=LEAN_X, z=LEAN_Z))
    cx, cz = PIV[0], PIV[2]

    def B(name, x0, y0, z0, x1, y1, z1, mat, **kw):
        return m.box(r, name, cx + x0, y0 + Y0, cz + z0, cx + x1, y1 + Y0, cz + z1, mat, frame=fr, **kw)

    # --- base : planches verticales fendues (hauteurs irregulieres), ceinture de corde, peinture
    B("base_coeur", -0.42, 0.0, -0.38, 0.42, 0.92, 0.38, {"all": "planks_v", "+y": "end"})
    for i, (x0, x1, h, mat) in enumerate(((-0.5, -0.27, 0.86, "planks_v"), (-0.26, -0.02, 1.0, "planks_v"),
                                          (-0.01, 0.24, 0.94, "paint_red"), (0.25, 0.5, 0.8, "planks_v"))):
        B("base_planche_%d" % i, x0, 0.0, 0.34, x1, h, 0.46, {"all": mat, "+y": "end"})
    for i, (z0, z1, h) in enumerate(((-0.4, -0.12, 0.9), (-0.1, 0.18, 0.96))):
        B("base_flanc_g_%d" % i, -0.5, 0.0, z0, -0.38, h, z1, {"all": "planks_v", "+y": "end"})
        B("base_flanc_d_%d" % i, 0.38, 0.0, z0, 0.5, h - 0.08, z1, {"all": "planks_v", "+y": "end"})
    B("base_corde", -0.53, 0.56, -0.43, 0.53, 0.66, 0.49, "rope_h")
    # --- bloc a motifs
    B("bande", -0.44, 0.92, -0.38, 0.44, 1.46, 0.4, {"all": "planks_v", "+z": "totem_band", "-z": "totem_band"})
    B("bande_teal", -0.47, 1.12, -0.41, 0.47, 1.24, 0.43, "paint_teal")
    # --- cou
    B("cou", -0.3, 1.46, -0.3, 0.3, 1.86, 0.3, {"all": "beam_v"})
    B("cou_peint", -0.33, 1.6, -0.33, 0.33, 1.7, 0.33, "paint_teal")
    # --- bloc de la bouche : bouche peinte, levre et machoire en saillie
    B("bouche", -0.46, 1.86, -0.38, 0.46, 2.46, 0.38, {"all": "beam_v", "+z": "totem_mouth"})
    B("machoire", -0.44, 1.8, 0.36, 0.44, 1.94, 0.56, {"all": "paint_red", "+y": "beam_h"})
    B("levre", -0.46, 2.36, 0.36, 0.46, 2.48, 0.5, "paint_red")
    for i, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        B("dent_%d" % i, x - 0.04, 1.94, 0.44, x + 0.04, 2.02, 0.52, "bone")
    # --- tete : visage peint, nez, sourcils, crete
    B("tete", -0.42, 2.46, -0.36, 0.42, 3.12, 0.38, {"all": "beam_v", "+z": "totem_face"})
    B("nez", -0.07, 2.58, 0.38, 0.07, 2.82, 0.5, "paint_red")
    B("sourcils", -0.44, 2.88, 0.36, 0.44, 2.96, 0.46, "bone")
    B("tete_teal_g", -0.46, 2.5, -0.2, -0.4, 2.8, 0.3, "paint_teal")
    B("tete_teal_d", 0.4, 2.5, -0.2, 0.46, 2.8, 0.3, "paint_teal")
    B("crete", -0.34, 3.12, -0.28, 0.34, 3.34, 0.3, {"all": "beam_v", "+z": "paint_red", "+y": "end"})
    B("crete_haut", -0.2, 3.34, -0.16, 0.22, 3.48, 0.18, {"all": "bone", "+y": "end"})
    # --- bras : gauche releve (dans le repere du totem), droit casse et tombant
    B("bras_g", -1.28, 2.66, -0.1, -0.42, 2.86, 0.12, {"all": "beam_h", "-x": "end"})
    B("bras_g_peint", -1.0, 2.64, -0.12, -0.84, 2.88, 0.14, "paint_red")
    B("bras_moyeu", -0.46, 2.62, -0.12, 0.46, 2.9, 0.14, "beam_h")
    frd = m.frame((cx + 0.44, 2.76 + Y0, cz), ja.rot(z=-18), fr)
    m.box(r, "bras_d", cx + 0.42, 2.66 + Y0, cz - 0.1, cx + 1.25, 2.86 + Y0, cz + 0.12, {"all": "beam_h", "+x": "end"},
          frame=frd)
    m.box(r, "bras_d_bout", cx + 1.05, 2.62 + Y0, cz - 0.12, cx + 1.22, 2.9 + Y0, cz + 0.14, "paint_red", frame=frd)
    m.box(r, "bras_d_mousse", cx + 0.6, 2.86 + Y0, cz - 0.1, cx + 0.95, 2.93 + Y0, cz + 0.12, "moss", frame=frd)
    B("bras_g_mousse", -1.2, 2.86, -0.1, -0.86, 2.93, 0.12, "moss")
    B("tete_mousse", -0.42, 3.12, -0.36, 0.05, 3.18, 0.1, "moss")
    # points d'attache des tissus (monde)
    lg = fr.apply((cx - 1.08, 2.66 + Y0, cz + 0.13))
    ld = frd.apply((cx + 1.0, 2.66 + Y0, cz + 0.13))
    w0 = m.bone("wave_0", pivot=tuple(lg))
    m.plane_xy(w0, "tissu_g", lg[0] - 0.12, lg[1] - 0.95, lg[0] + 0.12, lg[1], lg[2], "cut_cloth_red")
    w1 = m.bone("wave_1", pivot=tuple(ld))
    m.plane_xy(w1, "tissu_d", ld[0] - 0.12, ld[1] - 1.05, ld[0] + 0.12, ld[1], ld[2], "cut_cloth_red", flip=True)
    lm = fr.apply((cx - 0.92, 2.66 + Y0, cz + 0.15))
    w2 = m.bone("wave_2", pivot=tuple(lm))
    m.plane_xy(w2, "mousse_bras_g", lm[0] - 0.14, lm[1] - 0.5, lm[0] + 0.14, lm[1], lm[2] + 0.02, "cut_moss")
    lm2 = frd.apply((cx + 0.75, 2.66 + Y0, cz + 0.15))
    ja.vine(m, r, "liane_bras_d", (lm2[0], lm2[1], lm2[2] + 0.02), 0.55, 0.22)
    ja.vine(m, r, "liane_tete", tuple(fr.apply((cx - 0.3, 3.1 + Y0, cz + 0.4))), 0.75, 0.22)
    # --- fragment casse appuye contre la base (encoche en V), eclats, racines
    ff = m.frame((0.66, 0.0, 0.32), ja.rot(z=12, y=-25))
    with m.prop("fragment"):
        m.box(r, "fragment", 0.44, 0.1, 0.04, 0.84, 0.86, 0.36, {"all": "paint_red", "+z": "planks_v", "+y": "end"}, frame=ff)
        m.box(r, "fragment_v_g", 0.44, 0.86, 0.04, 0.58, 1.06, 0.36, {"all": "paint_red", "+y": "end"}, frame=ff)
        m.box(r, "fragment_v_d", 0.7, 0.86, 0.04, 0.84, 1.12, 0.36, {"all": "paint_red", "+y": "end"}, frame=ff)
        m.box(r, "fragment_teal", 0.42, 0.4, 0.02, 0.86, 0.48, 0.38, "paint_teal", frame=ff)
    for i, (x, z, a, L) in enumerate(((-0.75, 0.55, 30, 0.34), (0.45, 0.8, -50, 0.28), (1.2, 0.65, 10, 0.3),
                                      (-0.45, 0.85, 75, 0.22))):
        m.box(r, "eclat_%d" % i, x - L / 2, 0.0, z - 0.05, x + L / 2, 0.07, z + 0.05, {"all": "planks", "-y": None},
              rot=ja.rot(y=a))
    for i, (a, L) in enumerate(((200, 0.55), (160, 0.5), (240, 0.45), (-20, 0.42))):
        ar = math.radians(a)
        x0, z0 = cx + 0.4 * math.cos(ar), cz - 0.35 * math.sin(ar)
        x1, z1 = cx + (0.4 + L) * math.cos(ar), cz - (0.35 + L) * math.sin(ar)
        ja.rope_line(m, r, "racine_%d" % i, (x0, 0.12, z0), (x1, 0.055, z1), th=0.08, mat="bark", n=1)
    for i, (x0, x1, z0, z1, h) in enumerate(((-0.78, 0.4, -0.5, 0.55, 0.16), (-0.6, 0.25, -0.62, 0.66, 0.1))):
        m.box(r, "souche_%d" % i, x0, 0.0, z0, x1, h, z1, {"all": "dirt", "+y": "moss"})
    # --- vegetation : fougeres derriere de part et d'autre, herbes
    ja.fern(m, r, "fougere_g", (-0.85, 0.0, -0.45), n=8, L=1.35, W=0.46, rng=rng)
    ja.fern(m, r, "fougere_d", (0.95, 0.0, -0.5), n=8, L=1.4, W=0.46, rng=rng)
    ja.fern(m, r, "fougere_av", (-1.0, 0.0, 0.45), n=5, L=0.85, W=0.34, rng=rng)
    for i, (x, z) in enumerate(((-0.3, 0.75), (0.75, 0.75), (-1.3, 0.1), (1.35, 0.2), (0.2, 0.85))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.3 + 0.05 * (i % 2), w=0.4, rng=rng)
    ja.patch(m, r, "sol", (0.05, 0.15), 2.4, 1.7, y=0.02)
    m.fx("fx_leaf_0", (0.95, 1.4, -0.5))
    m.collide((-0.75, 0.0, -0.5, 0.6, 1.6, 0.5))
    m.collide((-0.45, 1.6, -0.45, 0.85, 3.5, 0.5))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-14, pitch=16, zoom=0.8, icon_zoom=0.72)


if __name__ == "__main__":
    main()
