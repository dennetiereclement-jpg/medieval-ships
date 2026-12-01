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
    """Cercueil de pierre CASSE et incline : cuve creuse (fond, deux longs pans dont l'avant est ebreche au bout
    bas, deux bouts ; interieur sombre), couvercle fendu en trois dalles DEPLACEES (glissees vers le haut de la
    pente, chacune un peu de travers : le bout bas est ouvert), un eclat de dalle tombe a terre. Boites tournees
    (groupe "cercueil") ; les faces paralleles d'une meme rotation sont ecartees d'au moins 1/32."""
    R = ne._ry(YAW) @ ne._rz(TILT)
    t = 0.12
    yb, yt = -0.25, H - 0.25
    corners = [R @ np.array([sx * L / 2, y, sz * W / 2]) for sx in (-1, 1) for y in (yb, yt + 0.2) for sz in (-1, 1)]
    low = min(c[1] for c in corners)
    c0 = np.array([0.62, 0.03 - low - yb * 0 , -0.36])
    c0[1] = 0.03 - min((R @ np.array([sx * L / 2, yb, sz * W / 2]))[1] for sx in (-1, 1) for sz in (-1, 1))
    out = []

    def rb(nm, lo, hi, faces, rot=None, off=(0, 0, 0)):
        lo, hi = np.array(lo, float), np.array(hi, float)
        Rr = R if rot is None else R @ rot
        wc = c0 + R @ ((lo + hi) / 2 + np.array(off, float))
        half = (hi - lo) / 2
        b = m.box(r, nm, *(wc - half), *(wc + half), faces, rot=Rr)
        b.grp = "cercueil"
        out.append(b)
        return b
    sb = "stone_brun"
    rb("cercueil_fond", (-L / 2, yb, -W / 2), (L / 2, yb + t, W / 2), {"all": sb, "+y": "dark"})
    rb("cercueil_pan_ar", (-L / 2 + t / 2, yb + t, -W / 2), (L / 2 - t / 2, yt, -W / 2 + t),
       {"all": sb, "+z": "dark", "-y": None})
    rb("cercueil_pan_av", (-0.42, yb + t, W / 2 - t), (L / 2 - t / 2, yt, W / 2), {"all": sb, "-z": "dark", "-y": None})
    rb("cercueil_pan_av_casse", (-L / 2 + t / 2, yb + t, W / 2 - t + 0.03), (-0.37, yt - 0.17, W / 2 - 0.03),
       {"all": sb, "-z": "dark", "-y": None})
    rb("cercueil_bout_g", (-L / 2, yb + t, -W / 2 + t / 2), (-L / 2 + t, yt - 0.06, W / 2 - t / 2),
       {"all": sb, "+x": "dark", "-y": None})
    rb("cercueil_bout_d", (L / 2 - t, yb + t, -W / 2 + t / 2), (L / 2, yt - 0.035, W / 2 - t / 2),
       {"all": sb, "-x": "dark", "-y": None})
    # couvercle fendu en trois dalles, glissees vers le haut de la pente et de travers
    th = 0.12
    for i, (x0, x1, rot, dy) in enumerate(((-0.62, 0.12, ne._rz(2.0) @ ne._ry(5.0), -0.045),
                                           (0.16, 0.86, ne._ry(-3.5) @ ne._rx(1.5), -0.04),
                                           (0.9, 1.5, ne._rx(-2.0) @ ne._rz(-1.5), -0.045))):
        rb("cercueil_dalle_%d" % i, (x0, yt + dy, -W / 2 - 0.05 + 0.02 * i), (x1, yt + dy + th, W / 2 + 0.05 - 0.015 * i),
           {"all": "stone_brun" if i != 1 else "stone"}, rot=rot)
    rb("cercueil_mousse", (0.98, yt - 0.06 + th, -W / 2 + 0.1), (1.4, yt - 0.015 + th, W / 2 - 0.25),
       {"all": "moss", "-y": None}, rot=ne._rx(-2.0) @ ne._rz(-1.5))
    rb("cercueil_mousse_g", (-0.5, yt - 0.06 + th, -W / 2 + 0.25), (-0.18, yt - 0.02 + th, W / 2 - 0.3),
       {"all": "moss", "-y": None}, rot=ne._rz(2.0) @ ne._ry(5.0))
    ends = {"g": c0 + R @ np.array([-L / 2, 0.0, 0.0]), "d": c0 + R @ np.array([L / 2, 0.0, 0.0])}
    bottom_d = c0 + R @ np.array([L / 2 - 0.3, yb, 0.0])
    inside = c0 + R @ np.array([-0.85, yb + 0.25, 0.0])
    return out, ends, bottom_d, c0, R, inside


def build():
    m = ne.Model(NAME)
    r = m.root
    rng = random.Random(17)
    pul = m.bone("pulse_0")
    top = ne.ground(m, 171, [(0.3, -0.05, 1.5, 0.95), (-1.3, 0.0, 0.8, 0.7), (1.4, -0.3, 0.75, 0.75),
                             (-0.3, 0.75, 0.9, 0.4), (0.9, 0.6, 0.7, 0.35)], h=(P, 2 * P), clods=16, pebbles=10,
                    moss=6)
    det = m.detail
    # monticule de terre retournee le long du cercueil
    for i, (x0, z0, x1, z1, h) in enumerate(((-0.95, -0.55, -0.15, 0.3, 0.16), (-0.3, 0.42, 0.45, 0.62, 0.12),
                                             (0.2, -1.05, 1.2, -0.75, 0.2), (1.25, -0.75, 1.75, -0.35, 0.14),
                                             (1.3, 0.1, 1.8, 0.45, 0.1), (-0.7, -0.95, 0.1, -0.6, 0.24),
                                             (-0.15, 0.62, 0.3, 0.88, 0.07))):
        m.box(r, "monticule_%d" % i, x0, 0.0, z0, x1, h, z1, "earth")
    cof, ends, bottom_d, c0, R, inside = coffin(m, r)
    # eclat de dalle tombe a terre, appuye de biais devant le cercueil
    Rf = ne._ry(-28.0) @ ne._rz(11.0)
    fc = np.array([0.28, 0.13, 0.7])
    fr = m.box(r, "eclat_dalle", *(fc - np.array([0.24, 0.055, 0.17])), *(fc + np.array([0.24, 0.055, 0.17])),
               "stone_brun", rot=Rf)
    fr.grp = "eclat_dalle"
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
    ne.skull(m, r, "crane", (-0.62, top(-0.62, 0.82) - P / 2, 0.82), s=0.44, yaw=12.0)
    ne.bone_piece(m, m.detail, "os_0", (-0.18, 1.0), L=0.46, d=0.08, y=top(-0.18, 1.0))
    ne.bone_piece(m, m.detail, "os_1", (1.2, 0.72), L=0.32, d=0.07, y=top(1.2, 0.72))
    ne.ribs(m, m.detail, "cotes", (0.82, 0.62), n=3, w=0.26, yaw=-62.0, y=top(0.82, 0.62))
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
    m.fx("fx_soul_0", tuple(inside))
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
