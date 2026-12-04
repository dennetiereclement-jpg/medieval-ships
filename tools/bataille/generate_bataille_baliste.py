"""bataille_baliste (1.40.0, groupe G) : baliste de siege (case 04), ANIMEE (tension, tir, rechargement).

Grande arbalete sur affut a roues, tiree vers l'AVANT (+z) :
- affut : deux longerons et trois traverses en bois dore, plancher, deux essieux, quatre roues d'engin A RAYONS
  (batlib_g.siege_wheel : jante cerclee de fer clair, fond sombre), chevalets avant et arriere, jambes de force ;
- fut : deux rails et une gorge (le carreau y repose), manchons et embout de fer a l'arriere, nez ferre ;
- arc : cadre avant (traverses haute et basse, montants de la fenetre du carreau), deux ECHEVEAUX de torsion gaines
  de tissu rouge et coiffes de plaques de fer, deux BRAS RECOURBES (trois troncons : vers l'exterieur et l'arriere,
  pointes recourbees vers l'avant, bagues et pointes de fer, ligature rouge), CORDE en deux brins attaches aux
  pointes ;
- GRIFFE (chariot de detente) qui retient la corde, TREUIL a l'arriere (tambour garni de corde entre deux joues,
  croisillons de manoeuvre) et son cable jusqu'a la griffe ;
- CARREAU (os `carreau`) dans la gorge : fut clair, grand fer d'acier clair en feuille de laurier (1.40.1 : plans
  croises a decoupes, nervure, douille octogonale a collet), encoche fourchue, empennage rouge et creme
  (batlib_g.bolt ; memes os, pivots, cles et evenements qu'en 1.40.0) ;
- autour : caisse de carreaux debout, coffre ferre, cailloux, tas de bois, herbe ; deux chiffons rouges (wave_).
Animations (contrat 1.40.0 C, cles lineaires, rotation en degres autour des axes des blocs dans ce fichier) :
- `tension` (hold, 1.5 s) : le treuil tourne de deux tours, le cable raccourcit, la griffe recule de 0.95 bloc en
  tirant la corde (deux brins en V) et le carreau ; les bras se recourbent de 20 deg ;
- `tir` (hold, 1.0 s) : la corde claque (rebond), les bras reviennent, le carreau file vers l'avant, plonge et se
  plante a ~16 blocs (fx_impact_0) puis disparait (echelle 0) ; la griffe reste en arriere ;
- `rechargement` (hold, 2.5 s) : la griffe revient (le treuil se deroule), un nouveau carreau apparait au-dessus du
  nez, descend dans la gorge et glisse en place ; pose finale = repos.
- `rechargement_arme` (1.41.0, hold, 5.0 s) : part de la pose FINALE de `tir` (bras droits, griffe en arriere, sans
  carreau) : le treuil se deroule et la griffe revient saisir la corde (0-1.2 s), un nouveau carreau apparait au-dessus
  du nez, descend dans la gorge et glisse en place (1.25-2.3 s, ~2 s), puis le treuil retend la corde (2.4-4.4 s :
  bras recourbes, corde en V, carreau recule avec la griffe) ; pose finale = EXACTEMENT la pose finale de `tension`
  (etat `charge`). Descripteur : bloc "engine" (1.41.0).
~4 x 2.2 x 3.5 blocs.
    python3 tools/bataille/generate_bataille_baliste.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402

P = bg.P
NAME = "bataille_baliste"
REQUIRED = ("fx_impact_0", "carreau", "bras_g", "bras_d", "corde_g", "corde_d", "griffe", "treuil", "cable")
# fut et arc
YS0, YG, YS1 = 1.3, 1.43, 1.6        # dessous du fut, dessus de la gorge, dessus des rails
YA = 1.66                            # hauteur des bras et de la corde
ZF0, ZF1 = 0.82, 1.0                 # cadre de l'arc
PIV = np.array([0.46, YA, 0.91])     # pivot du bras droit (centre de l'echeveau)
ZS = 0.675                           # corde au repos
SX = 1.88                            # attache de la corde (x) au repos
DRAW = 0.95                          # recul de la griffe a la tension
ARM_T = 20.0                         # flexion des bras a la tension (deg)
YC = 1.675                           # cable du treuil
ZW = -1.4                            # axe du treuil
YW = 1.56
CLAW = (0.4, 0.62)                   # griffe (z) au repos
BOLT_T, BOLT_H = 0.8, 2.16           # carreau : encoche, pointe (z)
YB = 1.615                           # axe du carreau
BPIV = np.array([0.0, YB, (BOLT_T + BOLT_H) / 2])
# affut
XL0, XL1 = 0.5, 0.72                 # longerons a +-
YL0, YL1 = 0.46, 0.78
WR = 0.36
WX, WZ = 0.88, (-0.95, 0.84)


# ---------------------------------------------------------------- geometrie de la corde
def tip(theta, side=1):
    """Attache de la corde (monde) quand le bras du cote side (+1 droit, -1 gauche) est flechi de theta (> 0 : vers
    l'arriere)."""
    s = np.array([SX, YA, ZS])
    p0 = PIV.copy()
    if side < 0:
        s[0], p0[0] = -s[0], -p0[0]
    return p0 + bg.ry(theta * side) @ (s - p0)


def string_key(theta, zv, side=1):
    """(rotation propre du brin autour de y, echelle x) pour que le brin aille de la pointe du bras flechi de theta
    au sommet (0, YA, zv)."""
    s = tip(theta, side)
    d = np.array([0.0, YA, zv]) - s
    L = float(np.linalg.norm(d))
    dn = d / L
    if side > 0:
        phi = math.degrees(math.atan2(dn[2], -dn[0]))
        return phi - theta, L / SX
    phi = math.degrees(math.atan2(-dn[2], dn[0]))
    return phi + theta, L / SX


# ---------------------------------------------------------------- pieces
def chassis(m, r):
    for s in (-1, 1):
        m.box(r, "longeron_%d" % (s > 0), s * XL0, YL0, -1.45, s * XL1, YL1, 1.3,
              {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
    for i, z in enumerate((-1.36, -0.2, 1.2)):
        m.box(r, "traverse_%d" % i, -XL1 - 0.02, YL0 + 0.02, z - 0.08, XL1 + 0.02, YL1 - 0.02, z + 0.08,
              {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    xs = (-0.6, -0.38, -0.18, 0.02, 0.22, 0.42, 0.6)
    for i in range(len(xs) - 1):
        x0, x1 = xs[i] - 0.01, xs[i + 1] + 0.01
        m.box(r, "planche_%d" % i, x0, YL1 - 0.02, -1.3 + 0.03 * (i % 2), x1, YL1 + 0.05 + 0.02 * (i % 2), 1.16 - 0.02 * (i % 2),
              {"all": "oak", "+z": "end_o", "-z": "end_o"})
    for s in (-1, 1):
        for j, (z0, z1) in enumerate(((-1.5, -1.38), (1.25, 1.37))):
            m.box(r, "capuchon_longeron_%d_%d" % (j, s > 0), s * (XL0 - 0.02), YL0 - 0.02, z0, s * (XL1 + 0.02), YL1 + 0.02, z1,
                  {"all": "iron_l", "+y": "iron"})
    for i, z in enumerate(WZ):
        m.box(r, "essieu_%d" % i, -WX + 0.1, 0.42, z - 0.07, WX - 0.1, 0.56, z + 0.07, {"all": "beam_od", "+x": "end_o", "-x": "end_o"})
        for s in (-1, 1):
            m.box(r, "ferrure_essieu_%d_%d" % (i, s > 0), s * 0.61 - 0.06, 0.39, z - 0.1, s * 0.61 + 0.06, 0.59, z + 0.1, "iron_l")


def wheels(m, r):
    for i, z in enumerate(WZ):
        for s in (-1, 1):
            R = bg.ry(90.0 * s) @ bg.rx(0.0)
            bg.siege_wheel(m, r, "roue_%d%s" % (i, "d" if s > 0 else "g"), (s * WX, 0.5, z), WR, R=R,
                           phase=7.0 + 13.0 * i + (5.0 if s > 0 else 0.0))


def stock(m, r):
    """Fut : rails, gorge, embout et manchons de fer, nez ferre ; chevalets et jambes de force."""
    for s in (-1, 1):
        m.box(r, "rail_%d" % (s > 0), s * 0.13, YS0, -1.15, s * 0.33, YS1, 1.22, {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
        m.box(r, "capuchon_rail_%d" % (s > 0), s * 0.11, YS0 - 0.02, -1.16, s * 0.35, YS1 + 0.02, -1.0, {"all": "iron_l", "+y": "iron"})
    m.box(r, "gorge", -0.15, YS0 + 0.02, -1.62, 0.15, YG, 1.22, {"all": "oak_d", "+z": "end_o", "-z": "end_o"})
    # joues du treuil
    for s in (-1, 1):
        m.box(r, "joue_%d" % (s > 0), s * 0.33, YS0, -1.62, s * 0.43, 1.86, -1.18, {"all": "beam_ov", "+y": "end_o"})
        m.box(r, "joue_fer_%d" % (s > 0), s * 0.31, 1.8, -1.64, s * 0.45, 1.9, -1.2, "iron_l")
    m.box(r, "embout", -0.48, YS0 - 0.04, -1.7, 0.48, 1.5, -1.6, "iron_l")
    # manchons de fer du fut et nez
    for i, z in enumerate((-1.0, 0.1)):
        m.box(r, "manchon_%d" % i, -0.36, YS0 - 0.03, z - 0.06, 0.36, YS1 + 0.02, z + 0.06, {"all": "iron_l", "+y": "iron"})
    m.box(r, "nez", -0.36, YS0 - 0.03, 1.1, 0.36, YS1 + 0.025, 1.25, "iron_l")
    # chevalets : traverse sous le fut, montants, jambes de force
    for nm, z0, z1, xp in (("av", 0.12, 0.4, 0.33), ("ar", -1.48, -1.24, 0.34)):
        m.box(r, "chevalet_" + nm, -0.46, 1.16, z0, 0.46, YS0 + 0.04, z1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
        for s in (-1, 1):
            m.box(r, "montant_%s_%d" % (nm, s > 0), s * (xp - 0.06), YL1 + 0.02, (z0 + z1) / 2 - 0.07, s * (xp + 0.06), 1.18,
                  (z0 + z1) / 2 + 0.07, {"all": "beam_ov", "+y": "end_o"})
    for s in (-1, 1):
        bg.beam(m, r, "jambe_%d" % (s > 0), (s * 0.42, YL1 + 0.03, -0.75), (s * 0.38, 1.22, 0.1), 0.12, 0.12, mat="beam_o")
        bg.beam(m, r, "jambe_av_%d" % (s > 0), (s * 0.42, YL1 + 0.03, 1.0), (s * 0.3, 1.22, 0.42), 0.11, 0.11, mat="beam_o")


def bow_frame(m, r):
    """Cadre de l'arc : traverses, montants de la fenetre, echeveaux gaines de rouge, plaques de fer."""
    m.box(r, "cadre_bas", -0.62, YS0 - 0.03, ZF0, 0.62, 1.52, ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    m.box(r, "cadre_haut", -0.62, 1.8, ZF0, 0.62, 1.98, ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    for s in (-1, 1):
        m.box(r, "fenetre_%d" % (s > 0), s * 0.15, YS1 - 0.02, ZF0 + 0.01, s * 0.27, 1.82, ZF1 - 0.01, "beam_ov")
        m.box(r, "echeveau_%d" % (s > 0), s * 0.36, 1.5, ZF0 - 0.02, s * 0.56, 1.82, ZF1 + 0.02, "cloth_s")
        for nm, y0, y1 in (("haut", 1.96, 2.03), ("bas", 1.28, YS0 - 0.01)):
            m.box(r, "plaque_%s_%d" % (nm, s > 0), s * 0.33, y0, ZF0 - 0.03, s * 0.59, y1, ZF1 + 0.03, "iron_l")
        m.box(r, "cheville_%d" % (s > 0), s * 0.43, 2.03, ZF0 + 0.05, s * 0.49, 2.1, ZF1 - 0.05, "iron")
        # chiffons rouges qui pendent devant le cadre
        bg.strip(m, 0 if s < 0 else 1, s * 0.47 - 0.09, s * 0.47 + 0.09, 1.93, 0.36, ZF1 + 0.045, "rag_a" if s < 0 else "rag_b")


def arm(m, side):
    """Bras recourbe (os bras_d / bras_g, pivot au centre de l'echeveau) et son brin de corde (os corde_*, enfant du
    bras, pivot a l'attache)."""
    nm = "d" if side > 0 else "g"
    p0 = PIV * np.array([side, 1, 1])
    b = m.bone("bras_" + nm, pivot=tuple(p0), trig=True)

    def L(x, z):
        return p0 + np.array([side * x, 0.0, z])
    segs = (((0.0, 0.0), (0.6, -0.07), 0.22, 0.17), ((0.56, -0.065), (1.1, -0.2), 0.18, 0.14),
            ((1.06, -0.19), (1.44, -0.17), 0.14, 0.11))
    for i, (a, c, w, h) in enumerate(segs):
        bg.beam(m, b, "bras_%s_%d" % (nm, i), L(*a), L(*c), w, h, mat="beam_ol", end_mat="end_o")
    # ligature rouge pres de l'echeveau, bagues de fer aux jointures, pointe de fer
    d1 = L(0.6, -0.07) - L(0, 0)
    R1 = bg.frame_of(d1)
    bg.rbox(m, b, "ligature_%s" % nm, L(0, 0) + R1 @ np.array([0.33, 0, 0]), (0.26, 0.26, 0.21), "cloth_s", R1)
    for i, ((x, z), (x2, z2), sz) in enumerate((((0.58, -0.068), (0.6, -0.07), 0.27), ((1.08, -0.195), (1.1, -0.2), 0.22))):
        Rb = bg.frame_of(L(*segs[i + 1][1]) - L(*segs[i + 1][0]))
        bg.rbox(m, b, "bague_%s_%d" % (nm, i), L(x, z), (0.09, sz, sz - 0.04), "iron_l", Rb)
    R3 = bg.frame_of(L(1.44, -0.17) - L(1.06, -0.19))
    bg.rbox(m, b, "pointe_%s" % nm, L(1.44, -0.17), (0.16, 0.2, 0.15), {"all": "iron_l", "+x": "iron", "-x": "iron"}, R3)
    bg.rbox(m, b, "pointe_%s_bout" % nm, L(1.55, -0.16), (0.1, 0.12, 0.09), "iron_l", R3 @ bg.rx(45.0))
    # brin de corde : de x = 0 (sommet, face interieure ouverte) a l'attache
    s = np.array([side * SX, YA, ZS])
    c = m.bone("corde_" + nm, parent=b, pivot=tuple(s), trig=True)
    x0, x1 = sorted((0.0, side * SX))
    m.box(c, "corde_" + nm, x0, YA - 0.03, ZS - 0.03, x1, YA + 0.03, ZS + 0.03,
          {"all": "rope_h", ("-x" if side > 0 else "+x"): None})
    return b, c


def claw_winch(m, r):
    g = m.bone("griffe", pivot=(0.0, YA, CLAW[0]), trig=True)
    m.box(g, "griffe", -0.2, 1.56, CLAW[0], 0.2, 1.72, CLAW[1], {"all": "oak_d", "+y": "beam_o"})
    m.box(g, "griffe_noeud", -0.055, 1.6, 0.6, 0.055, 1.74, 0.735, "iron_l")
    m.box(g, "griffe_detente", -0.04, 1.7, 0.44, 0.04, 1.76, 0.52, "iron")
    t = m.bone("treuil", pivot=(0.0, YW, ZW), trig=True)
    bg.octo(m, t, "tambour", -0.36, 0.36, (YW, ZW), 0.11, "rope", "end_o")
    bg.octo(m, t, "axe", -0.6, 0.6, (YW, ZW), 0.035, "iron", inset=1.0 / 32)
    for s in (-1, 1):
        m.box(t, "manivelle_a_%d" % (s > 0), s * 0.46, YW - 0.3, ZW - 0.035, s * 0.56, YW + 0.3, ZW + 0.035,
              {"all": "beam_ol", "+y": "end_o", "-y": "end_o"})
        m.box(t, "manivelle_b_%d" % (s > 0), s * 0.48, YW - 0.035, ZW - 0.3, s * 0.54, YW + 0.035, ZW + 0.3,
              {"all": "beam_ol", "+z": "end_o", "-z": "end_o"})
    k = m.bone("cable", pivot=(0.0, YC, ZW), trig=True)
    m.box(k, "cable", -0.025, YC - 0.025, ZW, 0.025, YC + 0.025, CLAW[0] + 0.03, {"all": "rope", "-z": None})
    return g, t, k


def surroundings(m, r):
    rng = random.Random(41)
    # caisse de carreaux debout (devant a gauche)
    bg.crate(m, r, "caisse", -1.7, -1.22, 0.0, 0.36, 0.92, 1.36, plank="oak", frame="beam_o", open_top=True, rivets=False)
    dc = m.bone("detail_carreaux")              # petits accessoires : masques au loin
    for i, (x, z, dx, dz) in enumerate(((-1.62, 1.02, -0.2, -0.06), (-1.46, 1.14, 0.0, 0.1), (-1.3, 1.26, 0.2, 0.04))):
        bg.bolt(m, dc, "carreau_debout_%d" % i, (x, 0.1, z), (x + dx, 1.2 + 0.07 * i, z + dz), shaft=0.09, head_len=0.34,
                vane_len=0.26, vane_h=0.085, roll=20.0 * i, blade_roll=-30.0 + 30.0 * i)
    bg.chest(m, r, "coffre", (-1.36, 0.42), 0.46, 0.34, 0.32, yaw=14.0)
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate(((-1.0, 1.55, 0.2, 0.12, 0.16, 20, "block"),
                                                     (-1.75, 0.55, 0.16, 0.1, 0.14, -30, "block_g"),
                                                     (-0.8, 1.45, 0.12, 0.08, 0.1, 45, "block_moss"),
                                                     (1.3, 0.3, 0.18, 0.1, 0.14, 10, "block"))):
        bg.rock(m, r if i == 0 else m.detail, "caillou_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    # tas de bois a l'arriere gauche
    for i, (x, y, z, sx, sy, sz, yaw) in enumerate(((1.42, 0.0, -1.3, 0.3, 0.16, 0.22, 10.0), (1.66, 0.0, -0.98, 0.24, 0.14, 0.2, -20.0),
                                                    (1.45, 0.14, -1.25, 0.22, 0.13, 0.18, 30.0), (1.2, 0.0, -1.62, 0.22, 0.12, 0.2, 40.0))):
        b = m.bone("bois_%d" % i, pivot=(x, y, z), rot=bg.ry(yaw))
        m.box(b, "bois_%d" % i, x - sx / 2, y, z - sz / 2, x + sx / 2, y + sy, z + sz / 2, {"all": "oak", "+x": "end_o", "-x": "end_o"},
              ground=(y == 0.0))
    for i, (x, z, s, k) in enumerate(((-1.85, 0.0, 0.3, "grass_a"), (1.35, -0.6, 0.3, "grass_b"), (1.2, 1.5, 0.26, "grass_a"),
                                      (-0.2, 1.6, 0.24, "grass_c"), (0.4, -1.7, 0.26, "grass_dry"), (-1.0, -1.65, 0.24, "grass_b"),
                                      (-1.15, 1.6, 0.22, "grass_c"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    bg.debris(m, "terre", 0.0, 0.2, 1.6, 1.6, n=9, seed=43, mats=("soil", "soil", "stone"), hmax=1.25)


# ---------------------------------------------------------------- animations
def animations(m):
    th_tip0 = tip(0.0)[2]

    def put_string(a, t, theta, zv):
        for side, nm in ((1, "corde_d"), (-1, "corde_g")):
            rs, sc = string_key(theta, zv, side)
            a.rot(nm, t, (0, rs, 0))
            a.scale(nm, t, (sc, 1, 1))

    def put_arms(a, t, theta):
        a.rot("bras_d", t, (0, theta, 0))
        a.rot("bras_g", t, (0, -theta, 0))

    Lc = CLAW[0] + 0.03 - ZW
    # tension : treuil, cable, griffe, corde en V, bras, carreau
    a = m.anim("tension", 1.5, "hold")
    for i in range(16):
        t = 1.5 * i / 15
        u = bg.ease_io(i / 15)
        d = DRAW * u
        th = ARM_T * u
        put_arms(a, t, th)
        zv = ZS - d
        put_string(a, t, th, zv)
        a.pos("griffe", t, (0, 0, -d))
        a.pos("carreau", t, (0, 0, -d))
        a.scale("cable", t, (1, 1, (Lc - d) / Lc))
        a.rot("treuil", t, (-720.0 * u, 0, 0))
    for t in (0.0, 0.5, 1.0):
        a.event(t, "creak")
    for t in (0.25, 0.75, 1.25):
        a.event(t, "chain")
    # tir : la corde claque, les bras reviennent, le carreau file et se plante
    a = m.anim("tir", 1.0, "hold")
    arm_k = ((0.0, ARM_T), (0.04, ARM_T), (0.07, 8.0), (0.1, -4.0), (0.16, 2.0), (0.22, -0.7), (0.3, 0.0), (1.0, 0.0))
    bulge_k = ((0.0, None), (0.04, None), (0.07, -0.25), (0.1, 0.1), (0.16, -0.04), (0.22, 0.015), (0.3, 0.0), (1.0, 0.0))
    for (t, th), (_t, bu) in zip(arm_k, bulge_k):
        put_arms(a, t, th)
        zv = ZS - DRAW if bu is None else tip(th)[2] + bu + (ZS - th_tip0)
        put_string(a, t, th, zv)
    a.pos("griffe", 0.0, (0, 0, -DRAW))
    a.pos("griffe", 1.0, (0, 0, -DRAW))
    a.scale("cable", 0.0, (1, 1, (Lc - DRAW) / Lc))
    a.scale("cable", 1.0, (1, 1, (Lc - DRAW) / Lc))
    a.rot("treuil", 0.0, (-720.0, 0, 0))
    a.rot("treuil", 1.0, (-720.0, 0, 0))
    a.pos("carreau", 0.0, (0, 0, -DRAW))
    a.pos("carreau", 0.04, (0, 0, -DRAW))
    a.pos("carreau", 0.07, (0, 0, -0.5))
    a.pos("carreau", 0.1, (0, 0, 0.1))
    PITCH, ZFLY = 12.0, 16.0
    tipoff = BOLT_H - BPIV[2]
    dy_end = 0.1 + tipoff * math.sin(math.radians(PITCH)) - YB
    T0, T1 = 0.1, 0.55
    for i in range(1, 10):
        u = i / 9
        t = T0 + (T1 - T0) * u
        a.pos("carreau", t, (0, dy_end * u * u, 0.1 + (ZFLY - 0.1) * u ** 0.85))
        a.rot("carreau", t, (PITCH * u ** 1.5, 0, 0))
    a.rot("carreau", 0.0, (0, 0, 0))
    a.rot("carreau", T0, (0, 0, 0))
    a.scale("carreau", 0.0, (1, 1, 1))
    a.scale("carreau", T1 + 0.01, (1, 1, 1))
    a.scale("carreau", T1 + 0.03, (0, 0, 0))
    a.scale("carreau", 1.0, (0, 0, 0))
    a.pos("carreau", 1.0, (0, dy_end, ZFLY))
    a.rot("carreau", 1.0, (PITCH, 0, 0))
    imp = BPIV + np.array([0, dy_end, ZFLY]) + np.array([0, -tipoff * math.sin(math.radians(PITCH)),
                                                          tipoff * math.cos(math.radians(PITCH))])
    m.fx("fx_impact_0", (0.0, max(0.05, float(imp[1])), float(imp[2])))
    a.event(0.0, "release")
    a.event(0.04, "twang")
    a.event(0.1, "whoosh")
    a.event(T1, "impact", "fx_impact_0")
    # rechargement : la griffe revient (treuil deroule), un nouveau carreau descend et glisse en place
    a = m.anim("rechargement", 2.5, "hold")
    for i in range(9):
        u = i / 8
        t = 1.2 * u
        e = bg.ease_io(u)
        d = DRAW * (1 - e)
        a.pos("griffe", t, (0, 0, -d))
        a.scale("cable", t, (1, 1, (Lc - d) / Lc))
        a.rot("treuil", t, (-720.0 * (1 - e), 0, 0))
    a.pos("griffe", 2.5, (0, 0, 0))
    a.scale("cable", 2.5, (1, 1, 1))
    a.rot("treuil", 2.5, (0, 0, 0))
    for nm in ("bras_d", "bras_g", "corde_d", "corde_g"):
        a.rot(nm, 0.0, (0, 0, 0))
        a.rot(nm, 2.5, (0, 0, 0))
    a.scale("corde_d", 0.0, (1, 1, 1))
    a.scale("corde_g", 0.0, (1, 1, 1))
    a.pos("carreau", 0.0, (0, dy_end, ZFLY))
    a.rot("carreau", 0.0, (PITCH, 0, 0))
    a.scale("carreau", 0.0, (0, 0, 0))
    a.pos("carreau", 1.24, (0, dy_end, ZFLY))
    a.rot("carreau", 1.24, (PITCH, 0, 0))
    a.pos("carreau", 1.25, (0, 0.32, 0.65))
    a.rot("carreau", 1.25, (0, 0, 0))
    a.scale("carreau", 1.25, (0, 0, 0))
    a.scale("carreau", 1.28, (1, 1, 1))
    a.scale("carreau", 2.5, (1, 1, 1))
    for i in range(1, 5):
        u = i / 4
        a.pos("carreau", 1.28 + 0.42 * u, (0, 0.32 * (1 - bg.ease_io(u)), 0.65))
    for i in range(1, 7):
        u = i / 6
        a.pos("carreau", 1.7 + 0.6 * u, (0, 0, 0.65 * (1 - bg.ease_io(u))))
    a.pos("carreau", 2.5, (0, 0, 0))
    a.rot("carreau", 2.5, (0, 0, 0))
    for t in (0.0, 0.6, 1.3, 2.3):
        a.event(t, "creak")
    # rechargement_arme (1.41.0) : fin de tir -> griffe revient, nouveau carreau, retension -> pose finale de tension
    RA = 5.0
    TA0, TA1 = 2.4, 4.4                       # retension
    a = m.anim("rechargement_arme", RA, "hold")
    for i in range(9):                        # la griffe revient saisir la corde (treuil deroule)
        u = i / 8
        t = 1.2 * u
        e = bg.ease_io(u)
        d = DRAW * (1 - e)
        a.pos("griffe", t, (0, 0, -d))
        a.scale("cable", t, (1, 1, (Lc - d) / Lc))
        a.rot("treuil", t, (-720.0 * (1 - e), 0, 0))
    for t in (1.2, TA0):
        a.pos("griffe", t, (0, 0, 0))
        a.scale("cable", t, (1, 1, 1))
        a.rot("treuil", t, (0, 0, 0))
        put_arms(a, t, 0.0)
        put_string(a, t, 0.0, ZS)
    put_arms(a, 0.0, 0.0)
    put_string(a, 0.0, 0.0, ZS)
    # nouveau carreau : cache (pose finale de tir) puis au-dessus du nez, descend dans la gorge, glisse en place
    a.pos("carreau", 0.0, (0, dy_end, ZFLY))
    a.rot("carreau", 0.0, (PITCH, 0, 0))
    a.scale("carreau", 0.0, (0, 0, 0))
    a.pos("carreau", 1.24, (0, dy_end, ZFLY))
    a.rot("carreau", 1.24, (PITCH, 0, 0))
    a.pos("carreau", 1.25, (0, 0.32, 0.65))
    a.rot("carreau", 1.25, (0, 0, 0))
    a.scale("carreau", 1.25, (0, 0, 0))
    a.scale("carreau", 1.32, (1, 1, 1))
    a.scale("carreau", RA, (1, 1, 1))
    for i in range(1, 5):
        u = i / 4
        a.pos("carreau", 1.32 + 0.38 * u, (0, 0.32 * (1 - bg.ease_io(u)), 0.65))
    for i in range(1, 7):
        u = i / 6
        a.pos("carreau", 1.7 + 0.6 * u, (0, 0, 0.65 * (1 - bg.ease_io(u))))
    a.pos("carreau", TA0, (0, 0, 0))
    a.rot("carreau", RA, (0, 0, 0))
    # retension : memes cles que `tension` (u = ease_io), etiree sur TA0 .. TA1 ; fin = pose finale de tension
    for i in range(16):
        t = TA0 + (TA1 - TA0) * i / 15
        u = bg.ease_io(i / 15)
        d = DRAW * u
        th = ARM_T * u
        put_arms(a, t, th)
        put_string(a, t, th, ZS - d)
        a.pos("griffe", t, (0, 0, -d))
        a.pos("carreau", t, (0, 0, -d))
        a.scale("cable", t, (1, 1, (Lc - d) / Lc))
        a.rot("treuil", t, (-720.0 * u, 0, 0))
    put_arms(a, RA, ARM_T)
    put_string(a, RA, ARM_T, ZS - DRAW)
    a.pos("griffe", RA, (0, 0, -DRAW))
    a.pos("carreau", RA, (0, 0, -DRAW))
    a.scale("cable", RA, (1, 1, (Lc - DRAW) / Lc))
    a.rot("treuil", RA, (-720.0, 0, 0))
    for t in (0.0, 0.6, 1.2):
        a.event(t, "creak")
    a.event(0.3, "chain")
    a.event(0.9, "chain")
    a.event(1.3, "creak")
    a.event(2.3, "release")
    for k in range(4):
        a.event(TA0 + 0.5 * k, "creak")
        a.event(TA0 + 0.25 + 0.5 * k, "chain")
    a.event(TA1, "creak")
    m.chain = (("tension", "tir"), ("tir", "rechargement"), ("tir", "rechargement_arme"), ("rechargement_arme", "tir"))
    m.rest_start = ("tension",)
    m.rest_end = ("rechargement",)
    # liens controles : brins joints au sommet, corde retenue par la griffe et poussant le carreau pendant la tension,
    # cable accroche a la griffe
    v = (0.0, YA, ZS)
    m.link("brins", "corde_d", v, "corde_g", v)
    m.link("corde_griffe", "corde_d", v, "griffe", v, anims=("tension", ("rechargement_arme", TA0, RA)))
    m.link("corde_carreau", "corde_d", v, "carreau", v, anims=("tension", ("rechargement_arme", TA0, RA)))
    m.link("cable_griffe", "cable", (0.0, YC, CLAW[0] + 0.03), "griffe", (0.0, YC, CLAW[0] + 0.03))


def build():
    m = bg.Model(NAME)
    m.hole_prune = True          # 1.40.1 : rebouchage des trous sans grossir une piece qui n'y sert pas
    r = m.root
    chassis(m, r)
    wheels(m, r)
    stock(m, r)
    bow_frame(m, r)
    arm(m, 1)
    arm(m, -1)
    claw_winch(m, r)
    c = m.bone("carreau", pivot=tuple(BPIV), trig=True)
    bg.bolt(m, c, "carreau", (0.0, YB, BOLT_T), (0.0, YB, BOLT_H), shaft=0.09, head_len=0.4)
    surroundings(m, r)
    animations(m)
    m.collide((-1.05, 0.0, -1.5, 1.05, 0.82, 1.35))
    m.collide((-0.65, 0.82, -1.7, 0.65, 2.05, 1.25))
    m.collide((-1.75, 0.0, 0.2, -1.05, 0.42, 1.4))
    # 1.41.0 : engin de siege utilisable (contrat 1.41.0, lu par le Java)
    m.engine = {"kind": "baliste", "ammo": "fleche", "ammo_bone": "carreau", "fire": "tir", "reload": "rechargement_arme",
                "loaded_pose": "tension", "unloaded_pose": "tir", "impact": "fx_impact_0", "yaw_limit": 60,
                "turn_speed": 45, "damaged": "bataille_baliste_endommagee", "construction": "bataille_baliste_construction"}
    return m


FRAMES = {"tension": (0.0, 0.5, 1.0, 1.5), "tir": (0.05, 0.08, 0.12, 0.25, 0.6),
          "rechargement": (0.6, 1.3, 1.6, 2.0, 2.5), "rechargement_arme": (0.6, 1.3, 2.0, 3.0, 3.8, 5.0)}


def trail(model):
    A = bg.atlas()
    imp = None
    for g, _p in bg._bones(model):
        if g["name"] == "fx_impact_0":
            o = g["origin"]
            imp = (-o[0] / 16, o[1] / 16, -o[2] / 16)
    im = bg.trail_frame(model, A.arr["rouge"], "tir", (0.0, 0.15, 0.25, 0.35, 0.45, 0.55), 920, 300,
                        eye=(15.5, 4.0, 8.5), target=(0.0, 1.0, 8.5), fov=62, marks=[imp] if imp else [])
    im2 = bg.trail_frame(model, A.arr["rouge"], "rechargement", (1.3, 1.6, 1.9, 2.5), 300, 300,
                         eye=(5.0, 3.4, 3.0), target=(0.0, 1.5, 0.8), fov=40)
    im3 = bg.trail_frame(model, A.arr["rouge"], "tension", (0.0, 1.5), 300, 300, eye=(0.0, 8.0, 0.25),
                         target=(0.0, 1.6, 0.2), fov=34)
    im4 = bg.trail_frame(model, A.arr["rouge"], "tir", (0.07, 0.1), 300, 300, eye=(0.0, 8.0, 0.25),
                         target=(0.0, 1.6, 0.2), fov=34)
    return [("tir : trajectoire du carreau (0 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55 s), repere = fx_impact_0", im),
            ("rechargement : descente et glissement", im2),
            ("tension vue de dessus : repos + 1.5 s (corde en V)", im3),
            ("tir vue de dessus : 0.07 + 0.10 s (claquement)", im4)]


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-148, pitch=16, icon_yaw=-140,
                     icon_pitch=24, frames=FRAMES, extra=trail)


if __name__ == "__main__":
    main()
