"""necro_potence (1.37.0, groupe D) : potence (case 12 de necro2.png).

Deux poteaux de bois (le gauche sur une colonne de pierres taillees posee au sol, le droit sur un socle de pierres
pose sur l'estrade), grande poutre qui deborde des deux cotes, jambes de force a 45 deg, ferrures ; estrade basse
de pierres violacees autour d'une fosse sombre (trappe brisee) ; corde et noeud coulant qui oscillent (os sway_0,
pivot a la poutre) ; tissu dechire de la couleur de la variante jete sur la poutre (os wave_0) ; mousse qui pend de
la poutre et des poteaux ; touffes d'herbe. ~3.7 x 3.4 x 1.6 blocs.
Os : sway_0, wave_0, fx_soul_0 ; only_necrotique_runes, only_sang_coulures, only_impie_poison, only_spectral_givre.
    python3 tools/necro/generate_necro_potence.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_potence"
REQUIRED = ("sway_0", "wave_0", "fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_poison",
            "only_spectral_givre")
XL, XR = -1.15, 1.05          # axes des poteaux
YB0, YB1 = 3.0, 3.34          # dessous / dessus de la poutre
PT = 0.36                     # section des poteaux
PX0, PX1, PZ0, PZ1, PH = -0.8, 1.75, -0.74, 0.78, 0.44     # estrade


def platform(m, r, rng):
    """Estrade : anneau de blocs de pierre jointifs (hauteurs et largeurs variees) autour d'une fosse sombre."""
    blocks = []
    xs = [PX0, -0.36, 0.06, 0.5, 0.92, 1.33, PX1]
    for row, (z0, z1) in enumerate(((PZ1 - 0.42, PZ1), (PZ0, PZ0 + 0.4))):
        for i in range(6):
            h = PH + rng.choice((-2, -1, 0, 1)) * P
            mat = "block_moss" if rng.random() < 0.3 else "block"
            dz = (rng.choice((-1, 0, 1)) * P) if 0 < i < 5 else 0.0
            blocks.append(m.box(r, "dalle_%d%d" % (row, i), xs[i], 0.0, z0 + (dz if row == 0 else 0), xs[i + 1], h,
                                z1 + (dz if row == 1 else 0), mat))
    for side, (x0, x1) in enumerate(((PX0, PX0 + 0.42), (PX1 - 0.41, PX1))):
        for i, (z0, z1) in enumerate(((PZ0 + 0.4, 0.0), (0.0, PZ1 - 0.42))):
            h = PH + rng.choice((-1, 0, 1)) * P
            blocks.append(m.box(r, "dalle_c%d%d" % (side, i), x0, 0.0, z0, x1, h, z1, "block"))
    # fosse : fond sombre, trappe brisee
    m.box(r, "fosse", PX0 + 0.42, 0.0, PZ0 + 0.4, PX1 - 0.41, 0.12, PZ1 - 0.42, "void")
    m.box(r, "trappe_0", PX0 + 0.5, 0.12, PZ0 + 0.46, PX0 + 1.3, 0.2, -0.02, "wood_d")
    m.box(r, "trappe_1", PX0 + 1.45, 0.12, 0.06, PX1 - 0.5, 0.18, PZ1 - 0.5, "wood_d")
    return blocks


def noose(m, sw, cx, top):
    """Corde, noeud et boucle (plan x-y), bout effiloche ; tout dans l'os sway_0."""
    y_knot = top - 0.82
    m.box(sw, "corde", cx - 0.75 * P, y_knot + 0.06, -0.75 * P, cx + 0.75 * P, top + 0.06, 0.75 * P, "rope")
    m.box(sw, "noeud", cx - 1.5 * P, y_knot - 0.04, -1.25 * P, cx + 1.5 * P, y_knot + 0.1, 1.25 * P, "rope")
    rr, bt = 0.17, 1.5 * P
    cy = y_knot - 0.04 - rr + 0.5 * P
    for nm, sgn in (("haut", 1), ("bas", -1)):
        y1 = cy + sgn * rr
        m.box(sw, "boucle_" + nm, cx - rr + 0.5 * P, min(y1, y1 - sgn * bt), -0.875 * P, cx + rr - 0.5 * P, max(y1, y1 - sgn * bt),
              0.875 * P, "rope")
    for nm, sgn in (("g", -1), ("d", 1)):
        x1 = cx + sgn * rr
        m.box(sw, "boucle_" + nm, min(x1, x1 - sgn * bt), cy - rr + 0.5 * P, -0.5 * P, max(x1, x1 - sgn * bt), cy + rr - 0.5 * P,
              0.5 * P, "rope")
    m.box(sw, "bout", cx + 1.5 * P - 0.25 * P, y_knot - 0.32, -0.5 * P, cx + 2.5 * P, y_knot - 0.02, 0.5 * P, "rope")


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(12)
    blocks = platform(m, r, rng)
    # colonne de pierres du poteau gauche (au sol), socle du poteau droit (sur l'estrade)
    col = []
    for i, (hw, y0, y1, mat) in enumerate(((0.34, 0.0, 0.36, "block"), (0.31, 0.36, 0.7, "block_moss"),
                                          (0.28, 0.7, 1.0, "block"))):
        col.append(m.box(r, "colonne_%d" % i, XL - hw, y0, -hw + 0.02 * i, XL + hw, y1, hw - 0.02 * i, mat))
    m.box(r, "colonne_eclat", XL - 0.52, 0.0, 0.1, XL - 0.3, 0.2, 0.36, "block_d")
    socle = []
    for i, (hw, y0, y1, mat) in enumerate(((0.3, PH + P, 0.8, "block"), (0.27, 0.8, 1.12, "block_moss"))):
        socle.append(m.box(r, "socle_%d" % i, XR - hw, y0, -hw, XR + hw, y1, hw, mat))
    # poteaux, poutre, jambes de force, ferrures
    m.box(r, "poteau_g", XL - PT / 2, 1.0, -PT / 2, XL + PT / 2, YB0, PT / 2, "wood_lv")
    m.box(r, "poteau_d", XR - PT / 2, 1.12, -PT / 2, XR + PT / 2, YB0, PT / 2, "wood_lv")
    poutre = m.box(r, "poutre", -1.95, YB0, -0.21, 1.58, YB1, 0.21, "wood_l")
    m.box(r, "poutre_bout_g", -1.98, YB0 + 0.03, -0.18, -1.95, YB1 - 0.03, 0.18, "wood_d")
    for nm, x0, x1, y0, y1 in (("jambe_g", XL + PT / 2, XL + PT / 2 + 0.74, YB0 - 0.74, YB0),
                               ("jambe_d", XR - PT / 2 - 0.72, XR - PT / 2, YB0 - 0.72, YB0)):
        L = math.hypot(x1 - x0, y1 - y0) + 0.3
        ang = 45.0 if nm == "jambe_g" else -45.0
        nd.rbox(m, r, nm, ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), (L, 2.5 * P, 3.5 * P), "wood_l", nd.rz(ang))
    for i, x in enumerate((XL, XR)):
        m.box(r, "ferrure_av%d" % i, x - 0.12, YB0 - 0.1, 0.21, x + 0.12, YB1 - 0.04, 0.25, "iron")
        m.box(r, "ferrure_dos%d" % i, x - 0.12, YB0 - 0.1, -0.25, x + 0.12, YB1 - 0.04, -0.21, "iron")
        m.box(r, "ferrure_haut%d" % i, x - 0.12, YB1, -0.25 + P / 4, x + 0.12, YB1 + 0.04, 0.25 - P / 4, "iron")
    m.box(r, "crochet", 0.38, YB0 + 0.04, 0.21, 0.5, YB1 + 0.02, 0.25, "iron")
    m.box(r, "crochet_haut", 0.38, YB1, -0.23, 0.5, YB1 + 0.04, 0.23, "iron")
    # corde et noeud coulant (oscillent autour du point d'attache)
    cx = 0.0
    sw = m.bone("sway_0", pivot=(cx, YB0, 0.0))
    noose(m, sw, cx, YB0)
    # tissu jete sur la poutre : dessus (fixe) et pan qui pend devant (wave_0)
    m.plane(r, "tissu_dessus", "+y", -0.98, YB1 + 0.5 * P, -0.23, -0.3, YB1 + 0.5 * P, 0.23, "cloth_top")
    w0 = m.bone("wave_0", pivot=(-0.64, YB1 + 0.5 * P, 0.24))
    m.plane(w0, "tissu", "+z", -0.98, YB1 + 0.5 * P - 1.25, 0.24, -0.3, YB1 + 0.5 * P, 0.24, "cloth_gallows")
    m.plane(r, "tissu_dos", "+z", -0.9, YB1 - 0.45, -0.24, -0.4, YB1 + 0.5 * P, -0.24, "cloth_rag")
    # mousse
    D = 1.0 / 16
    nd.moss_drip(m, "mousse_poutre_g", "+z", -1.95, YB1 + 0.02, 0.24, 0.85, 0.42, "moss_drip_l")
    nd.moss_drip(m, "mousse_poutre_g2", "+x", -0.2, YB1 + 0.02, -1.99, 0.5, 0.36, "moss_drip")
    nd.moss_drip(m, "mousse_poteau_g", "+z", XL - 0.16, YB0 - 0.1, PT / 2 + D * 0.75, 0.9, 0.3, "moss_drip_l")
    nd.moss_drip(m, "mousse_jambe", "+z", XL + 0.3, YB0 - 0.2, 0.13, 0.55, 0.2, "moss_drip_b")
    m.box(m.detail, "mousse_poutre", -1.96, YB1 - P / 2, -0.22, -1.3, YB1 + 1.5 * P, 0.22, "moss")
    for b in (col[2], socle[1]):
        nd.moss_cap(m, "mousse_" + b.name, b, cover=0.8, rng=rng)
    for b in blocks[::4]:
        nd.moss_cap(m, "mousse_" + b.name, b, cover=0.6, rng=rng)
    # herbe, debris
    for i, (x, z, s) in enumerate(((-1.75, 0.55, 0.42), (-1.55, -0.4, 0.3), (1.95, 0.55, 0.4), (2.0, -0.35, 0.3),
                                   (-0.4, 1.0, 0.28), (1.0, 1.0, 0.3), (0.3, -0.95, 0.26))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_b", "grass_c")[i % 3])
    nd.debris(m, "debris", 0.1, 0.2, 2.0, 0.95, n=10, seed=121)
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_col1", col[1], "+z", 0.5, s=0.1)
    nd.rune(m, on, "rune_socle", socle[0], "+z", 0.5, s=0.09)
    nd.rune(m, on, "rune_dalle", blocks[2], "+z", 0.5, s=0.09)
    nd.rune(m, on, "rune_dalle2", blocks[4], "+z", 0.5, s=0.08)
    os_ = m.bone("only_sang_coulures")
    nd.puddle(m, os_, "flaque_sang", (0.05, 0.05), 0.2, 0.14, "blood")
    for i, (fr, L) in enumerate(((0.22, 0.2), (0.47, 0.16), (0.72, 0.22))):
        nd.streak(m, os_, "sang_poutre_%d" % i, poutre, "+z", fr, L, mat="blood", drop=0.05 * (i != 1))
    nd.streak(m, os_, "sang_col", col[1], "+z", 0.6, 0.25, mat="blood")
    oi = m.bone("only_impie_poison")
    nd.puddle(m, oi, "flaque_poison", (0.3, 0.1), 0.2, 0.13, "poison")
    for i, (fr, L) in enumerate(((0.3, 0.2), (0.82, 0.18))):
        nd.streak(m, oi, "poison_poutre_%d" % i, poutre, "+z", fr, L, mat="poison", drop=0.05)
    nd.streak(m, oi, "poison_socle", socle[1], "+z", 0.4, 0.22, mat="poison")
    og = m.bone("only_spectral_givre")
    m.box(og, "givre_poutre", -1.2, YB1 - P / 2, -0.23, 1.5, YB1 + 0.75 * P, 0.23, "frost")
    for i, x in enumerate((-1.75, -1.48, -0.02, 1.33, 1.5)):
        nd.icicle(m, og, "stalactite_%d" % i, (x, YB0, 0.12 * (1 if i % 2 else -1)), 0.13 + 0.05 * (i % 2))
    for b in (col[2], socle[1]):
        nd.crust(m, og, "givre_" + b.name, b, "frost", th=P * 0.75, cover=0.85)
    m.fx("fx_soul_0", (cx, 1.9, 0.0))
    # colliders : poteaux (avec leurs pierres), poutre, estrade
    m.collide((XL - 0.34, 0.0, -0.34, XL + 0.34, 1.0, 0.34))
    m.collide((XL - PT / 2, 1.0, -PT / 2, XL + PT / 2, YB0, PT / 2))
    m.collide((XR - PT / 2, 1.12, -PT / 2, XR + PT / 2, YB0, PT / 2))
    m.collide((XR - 0.3, PH, -0.3, XR + 0.3, 1.12, 0.3))
    m.collide((-1.95, YB0, -0.21, 1.58, YB1, 0.21))
    m.collide((PX0, 0.0, PZ0, PX1, PH - P, PZ1))
    return m


def main():
    return nd.finish(build(), light=1, required=REQUIRED, yaw=-20, pitch=16)


if __name__ == "__main__":
    main()
