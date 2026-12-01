"""necro_tombe_effondree (1.37.0, groupe E) : tombe effondree (case 17 de necro2.png).

Tombe ouverte : un lourd cercueil de pierre en blocs est sorti de terre, incline (le bout droit, vers l'arriere,
repose sur un tas de pierres eboulees), couvercle debordant moussu ; a gauche une petite stele a arc dont le panneau
lumineux (couleur de la variante) porte une fleur sombre, un moignon de stele brisee ; devant le cercueil un crane
au sol et des ossements ; terre retournee en monticule bas, eclats lumineux, herbes (plans decoupes).
~4 x 2 x 3 blocs. Os : pulse_0 (panneau de la stele, eclats, fleur) ; fx_smoke_0 (fumee spectrale qui sort de la
fosse), fx_soul_0 (ame qui s'echappe du cercueil) ; only_necrotique_runes, only_sang_coulures, only_impie_lichen,
only_spectral_givre.
    python3 tools/necro/generate_necro_tombe_effondree.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_e as ne  # noqa: E402

P = ne.P
NAME = "necro_tombe_effondree"
REQUIRED = ("pulse_0", "fx_smoke_0", "fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_lichen",
            "only_spectral_givre")
YAW, TILT = 22.0, 9.5
L, H, W = 2.45, 0.7, 1.0          # cercueil (repere propre : x = longueur, y = hauteur, z = largeur)


def coffin(m, r):
    """Cercueil incline : boites tournees de la meme rotation (dimensions decalees d'au moins 1/32 entre elles)."""
    R = ne._ry(YAW) @ ne._rz(TILT)
    corners = [R @ np.array([sx * L / 2, sy * 0.5, sz * W / 2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    low = min(c[1] for c in corners)
    c0 = np.array([0.5, 0.03 - low, -0.12])
    out = []

    def rb(nm, lo, hi, faces):
        lo, hi = np.array(lo, float), np.array(hi, float)
        wc = c0 + R @ ((lo + hi) / 2)
        half = (hi - lo) / 2
        b = m.box(r, nm, *(wc - half), *(wc + half), faces, rot=R)
        b.grp = "cercueil"
        out.append(b)
        return b
    rb("cercueil_cuve", (-L / 2, -0.25, -W / 2), (L / 2, H - 0.25, W / 2), {"all": "stone_brun", "+y": None})
    rb("cercueil_bandeau", (-L / 2 - 0.035, -0.25, -W / 2 - 0.035), (L / 2 + 0.035, -0.12, W / 2 + 0.035),
       {"all": "block_sombre", "+y": None, "-y": None})
    rb("cercueil_couvercle", (-L / 2 - 0.07, H - 0.25, -W / 2 - 0.06), (L / 2 + 0.07, H - 0.12, W / 2 + 0.06),
       {"all": "stone_brun", "-y": None})
    rb("cercueil_mousse_g", (-L / 2 + 0.1, H - 0.05, -W / 2 + 0.2), (-L / 2 + 0.42, H - 0.015, W / 2 - 0.3),
       {"all": "moss", "-y": None})
    rb("cercueil_dessus", (-L / 2 + 0.06, H - 0.12, -W / 2 + 0.07), (L / 2 - 0.1, H - 0.05, W / 2 - 0.07),
       {"all": "stone_brun", "-y": None})
    rb("cercueil_mousse", (L / 2 - 0.62, H - 0.05, -W / 2 + 0.12), (L / 2 - 0.16, H - 0.01, W / 2 - 0.2),
       {"all": "moss", "-y": None})
    ends = {"g": c0 + R @ np.array([-L / 2, 0.0, 0.0]), "d": c0 + R @ np.array([L / 2, 0.0, 0.0])}
    bottom_d = c0 + R @ np.array([L / 2 - 0.3, -0.25, 0.0])
    return out, ends, bottom_d, c0, R


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(17)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 171, [(0.3, -0.05, 1.5, 0.95), (-1.3, 0.0, 0.8, 0.7), (1.4, -0.3, 0.75, 0.75),
                             (-0.3, 0.75, 0.9, 0.4), (0.9, 0.6, 0.7, 0.35)], h=(P, 2 * P), clods=16, pebbles=10,
                    moss=6)
    # monticule de terre retournee le long du cercueil
    for i, (x0, z0, x1, z1, h) in enumerate(((-0.75, -0.6, 0.0, 0.42, 0.16), (-0.35, 0.3, 0.55, 0.62, 0.12),
                                             (0.6, -0.95, 1.5, -0.55, 0.14), (1.0, 0.1, 1.6, 0.42, 0.1))):
        m.box(r, "monticule_%d" % i, x0, 0.0, z0, x1, h, z1, "earth")
    cof, ends, bottom_d, c0, R = coffin(m, r)
    # eboulis sous le bout releve (il s'y appuie)
    bx, by, bz = bottom_d
    for i, (dx, dz, s, h) in enumerate(((0.0, 0.0, 0.42, by + 0.02), (0.28, 0.2, 0.3, by * 0.62),
                                        (-0.2, 0.28, 0.28, by * 0.45), (0.3, -0.26, 0.32, by * 0.55),
                                        (0.55, 0.05, 0.24, 0.26), (-0.05, -0.38, 0.26, 0.3))):
        m.box(r, "eboulis_%d" % i, bx + dx - s / 2, 0.0, bz + dz - s / 2, bx + dx + s / 2, h, bz + dz + s / 2,
              "block" if i % 2 else "block_sombre")
    # stele a gauche, panneau lumineux a fleur sombre
    st = ne.tombstone(m, r, "stele", -1.36, -0.35, 0.88, 1.26, d=0.28, base=0.16, rim=3 * P, recess=2 * P,
                      panel="glow_sym_fleur", panel_bone=pul, levels=4, archh=0.36, mat="dark", plaque=(0.36, 0.98),
                      base_pad=(0.1, 0.1))
    # moignon de stele brisee a l'extreme gauche
    m.box(r, "moignon", -2.05, 0.0, -0.05, -1.72, 0.34, 0.22, "stone")
    m.box(r, "moignon_eclat", -1.98, 0.34, -0.02, -1.82, 0.44, 0.17, "block_moss")
    m.box(m.detail, "eclat_0", -1.7, 0.0, 0.36, -1.54, 0.1, 0.52, "block_sombre")
    # crane au sol et ossements devant le cercueil
    ne.skull(m, m.detail, "crane", (-0.5, top(-0.5, 0.62) - P / 2, 0.64), s=0.42, yaw=14.0)
    ne.bone_piece(m, m.detail, "os_0", (-0.12, 0.96), L=0.46, d=0.08, y=top(-0.12, 0.96))
    ne.bone_piece(m, m.detail, "os_1", (0.62, 0.86), L=0.32, d=0.07, y=top(0.62, 0.86))
    ne.ribs(m, m.detail, "cotes", (0.22, 0.56), n=3, w=0.26, yaw=-62.0, y=top(0.22, 0.56))
    # eclats lumineux au pied de la stele, fleur lumineuse a droite
    for i, (x, z, s) in enumerate(((-0.98, 0.0, 0.07), (-0.86, 0.08, 0.05), (-1.08, 0.12, 0.05))):
        y = top(x, z)
        m.box(pul, "glow_eclat_%d" % i, x - s / 2, y - P / 2, z - s / 2, x + s / 2, y + s * 1.4, z + s / 2, "glow_soft")
    ne.tuft(m, "fleur_0", 2.0, -0.1, 0.34, 0.36, "cut_flower", top(2.0, -0.1), bone=pul, glow=True)
    # herbes
    ne.tufts(m, "herbe", [(-2.2, 0.3), (-2.15, -0.35), (-1.75, 0.6), (-0.95, -0.75), (0.4, -0.95), (1.9, 0.35),
                          (2.1, -0.55), (1.2, 0.75), (-1.0, 0.7), (0.0, -0.75)], rng, hr=(0.22, 0.42))
    ne.tufts(m, "pousse", [(-0.75, -0.62), (2.2, 0.1), (-2.25, 0.05)], rng, mats=("cut_weed",), hr=(0.4, 0.58))
    # details par variante (stele et moignon : le cercueil tourne n'en porte pas)
    fronts = [st["mont_g"], st["mont_d"], st["corps"]]
    tops = [st["arc_3"], st["socle_g"], st["socle_d"]]
    ne.variant_marks(m, fronts, tops, 175, runes=2, streaks=4, crusts=3, slime=2, frost=3)
    m.fx("fx_smoke_0", (-0.3, 0.3, 0.3))
    m.fx("fx_soul_0", tuple(c0 + np.array([0.0, 0.5, 0.0])))
    # colliders : stele, moignon, cercueil (deux boites qui suivent la pente), eboulis
    m.collide((-1.9, 0.0, -0.59, -0.82, 1.26, -0.11))
    m.collide((-2.05, 0.0, -0.05, -1.72, 0.44, 0.22))
    ge, de = ends["g"], ends["d"]
    mid = (ge + de) / 2
    m.collide((min(ge[0], mid[0]) - 0.3, 0.0, mid[2] - 0.5, mid[0], mid[1] + 0.05, max(ge[2], mid[2]) + 0.5))
    m.collide((mid[0], 0.0, min(de[2], mid[2]) - 0.5, de[0] + 0.3, de[1] + 0.3, mid[2] + 0.5))
    return m


SOURCES = ({"box": ((-1.62, 0.36, -0.2), (-1.1, 0.98, -0.17)), "r": 0.7, "k": 0.9},
           {"p": (-0.95, 0.1, 0.06), "r": 0.5, "k": 0.6})


def main():
    return ne.finish(build(), light=4, required=REQUIRED, sources=SOURCES, yaw=-24, pitch=20)


if __name__ == "__main__":
    main()
