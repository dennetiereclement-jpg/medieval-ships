"""bataille_belier (1.40.0, groupe G, V : 6 couleurs de la toile du toit) : belier de siege couvert (case 07), ANIME.

Chariot couvert sur quatre roues d'engin A RAYONS (batlib_g.siege_wheel : bois dore, bandage de fer clair, fond
sombre), longerons, traverses et essieux ; six poteaux, sablieres, entraits et jambes de force ; TOIT a deux pans
en bardeaux (rangees en relief), faitiere, CHEVRONS CROISES aux deux pignons (ils depassent du faite en X,
LIGATURES de corde et ferrures), ferrures d'angle ; grosse POUTRE de belier renforcee (batlib_g.ram_beam : tronc
octogonal en trois etages de ~0.9 bloc, TETE DE FER rivetee qui depasse de ~1.9 bloc devant le cadre, bandes de fer,
grand DISQUE cercle de fer et rouleau de corde au milieu) qui coulisse dans deux ETRIERS de fer (os berceau)
SUSPENDUS par deux CHAINES a deux entraits hauts sous le faite ; roues PLEINES en planches cerclees de fer ; TOILE de la couleur de la variante jetee sur le faite (embleme epees croisees), dechiree, qui
pend devant l'avant-toit en LANIERES animees (wave_0..2) ; touffes d'herbe, cailloux, terre.
Animation `frappe` (once, 2.2 s ; rejouable en boucle par la commande) : long recul (pendule de 40 deg : les deux
chaines pivotent sur leurs crochets, le berceau se translate sur l'arc) et la poutre recule aussi dans ses etriers,
puis lancee acceleree vers l'avant (-x : la tete est a gauche vue de face, comme la case) avec une POUSSEE le long de
l'axe : a l'impact la tete passe ~0.9 bloc plus loin qu'au repos (impact + poussiere a la tete, fx_impact_0),
rebond, retour au repos ; le toit et les roues restent fixes. Controle : chaines accrochees aux etriers, poutre
toujours dans l'axe des etriers (glissiere).
~5.5 x 3.5 x 3 blocs.
    python3 tools/bataille/generate_bataille_belier.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402

P = bg.P
NAME = "bataille_belier"
REQUIRED = ("fx_impact_0", "poutre", "berceau", "chaine_0", "chaine_1", "wave_0", "wave_1", "wave_2")
WR = 0.36
WX, WZ = (-1.05, 1.95), 1.22
XC0, XC1 = -1.95, 2.6               # chassis
ZL0, ZL1 = 0.85, 1.05               # longerons a +-
YL0, YL1 = 0.5, 0.78
POSTS = (-1.55, 0.35, 2.3)
YP = 2.42                           # haut des poteaux
YR = 3.3                            # faite
ALPHA = math.degrees(math.atan2(YR - 2.42, 1.5))
LS = 1.75                           # longueur du pan
HX = (-1.0, 0.85)                   # points de suspension (etriers du berceau)
YH = 2.9                            # crochets
YB, RB = 1.48, 0.45                 # poutre : axe, demi-largeur (~0.9 bloc de diametre)
XB0, XB1 = -3.3, 1.75               # tete (depasse de ~1.9 bloc devant le cadre), queue
SL = 0.5                            # demi-cote exterieur des etriers (serres sur la poutre)
YRING = YB + SL                     # haut des etriers (bas des chaines)
DISK_X = -0.15                      # grand disque au milieu de la poutre
SLIDE = (-0.5, 0.3)                 # course de la poutre dans ses etriers (poussee / recul)


def chassis(m, r):
    for s in (-1, 1):
        m.box(r, "longeron_%d" % (s > 0), XC0, YL0, s * ZL0, XC1, YL1, s * ZL1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    for i, x in enumerate((-1.85, 2.5)):
        m.box(r, "traverse_%d" % i, x - 0.08, YL0 + 0.02, -ZL1 + 0.02, x + 0.08, YL1 - 0.02, ZL1 - 0.02,
              {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
    for i, x in enumerate(WX):
        m.box(r, "essieu_%d" % i, x - 0.07, 0.4, -WZ + 0.1, x + 0.07, 0.56, WZ - 0.1, {"all": "beam_od", "+z": "end_o", "-z": "end_o"})
        for s in (-1, 1):
            m.box(r, "ferrure_essieu_%d_%d" % (i, s > 0), x - 0.1, 0.35, s * 0.95 - 0.06, x + 0.1, 0.55, s * 0.95 + 0.06, "iron_l")
    # planches du plancher a l'arriere (sous la queue de la poutre)
    for i, x in enumerate((1.24, 1.47, 1.7, 1.93)):
        m.box(r, "planche_%d" % i, x - 0.13, YL1 - 0.02, -ZL0 - 0.02 + 0.02 * (i % 2), x + 0.13, YL1 + 0.05 + 0.02 * (i % 2),
              ZL0 + 0.02 - 0.03 * (i % 3), {"all": "oak", "+z": "end_o", "-z": "end_o"})
    for s in (-1, 1):
        for i, x in enumerate((XC0 + 0.06, XC1 - 0.06)):
            m.box(r, "capuchon_%d_%d" % (i, s > 0), x - 0.1, YL0 - 0.02, s * 0.95 - 0.12, x + 0.1, YL1 + 0.02, s * 0.95 + 0.12,
                  {"all": "iron_l", "+y": "iron"})


def wheels(m, r):
    """Roues PLEINES en planches (comme la case 07) : trois planches + carre tourne, jante octogonale cerclee de fer
    clair, moyeu carre et chapeau d'essieu en fer (batlib_g.plank_wheel), posees au sol."""
    for i, x in enumerate(WX):
        for s in (-1, 1):
            R = bg.ry(0.0 if s > 0 else 180.0) @ bg.rz(11.0 + 7.0 * i)
            kw = dict(th=4 * P, R=R, mat="oak_v", rim_mat="beam_o", cap_mat="iron_l", rim_img="rim_o", band_mat="iron_l")
            t = bg.Model("essai")
            low = bg.min_y(t, bg.plank_wheel(t, t.root, "essai", (x, 0.6, s * WZ), WR, **kw))
            bg.plank_wheel(m, r, "roue_%d%s" % (i, "av" if s > 0 else "ar"), (x, 0.6 - low + 0.004, s * WZ), WR, **kw)


def frame(m, r):
    de = m.bone("detail_entraits")
    for i, x in enumerate(POSTS):
        for s in (-1, 1):
            m.box(r, "poteau_%d_%d" % (i, s > 0), x - 0.12, YL1 - 0.02, s * 0.95 - 0.12, x + 0.12, YP, s * 0.95 + 0.12,
                  {"all": "beam_ov", "+y": "end_o"})
            if i != 1:
                m.box(r, "pied_%d_%d" % (i, s > 0), x - 0.16, YL1 - 0.01, s * 0.95 - 0.15, x + 0.16, YL1 + 0.12,
                      s * 0.95 + 0.15, "iron_l")
        for k, (za, zb, dx, dy) in enumerate(((-1.08, 0.06, 0.0, 0.0), (-0.06, 1.08, 0.02, -0.02))):   # entrait en deux pieces
            # entraits des pignons : os detail (pieces fines sous l'avant-toit, masquees au loin)
            m.box(r if i == 1 else de, "entrait_%d_%d" % (i, k), x - 0.09 - dx, YP - 0.04 - dy, za, x + 0.09 + dx,
                  YP + 0.12 + dy, zb,
                  {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
    for s in (-1, 1):
        m.box(r, "sabliere_%d" % (s > 0), -1.85, YP - 0.06, s * 0.95 - 0.14, 2.6, YP + 0.14, s * 0.95 + 0.14,
              {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
        for j, (xa, xb) in enumerate(((-1.6, -1.0), (2.35, 1.75), (0.35, -0.12), (0.35, 0.82))):
            bg.beam(m, r, "jambe_%d_%d" % (j, s > 0), (xa, 1.86, s * 0.95), (xb, YP + 0.02, s * 0.95), 0.13,
                    (0.15, 0.15, 0.15, 0.11)[j], mat="beam_o", end_mat="end_o")
        for j, x in enumerate((-1.55, 2.3)):
            m.box(r, "ferrure_angle_%d_%d" % (j, s > 0), x - 0.15, YP - 0.08, s * 0.95 - 0.16, x + 0.15, YP + 0.16,
                  s * 0.95 + 0.16, "iron_l")
    # entraits hauts sous le faite (crochets des chaines)
    for i, x in enumerate(HX):
        m.box(r, "entrait_haut_%d" % i, x - 0.08, YH, -0.35, x + 0.08, YH + 0.16, 0.35, {"all": "beam_o", "+z": "end_o", "-z": "end_o"})
        m.box(r, "crochet_%d" % i, x - 0.05, YH - 0.06, -0.06, x + 0.05, YH + 0.02, 0.06, "iron")


def roof(m, r):
    """Deux pans (os tournes autour du faite) : voligeage en bardeaux, rangees en relief, chevrons croises aux
    pignons (ils depassent du faite), toile de la variante sur le pan avant et le pan arriere."""
    for side, sgn in (("av", 1), ("ar", -1)):
        b = m.bone("toit_" + side, pivot=(0.0, YR, 0.0), rot=bg.rx(ALPHA * sgn))
        xa, xb = (-1.92, 2.7) if sgn > 0 else (-1.94, 2.72)
        z0, z1 = sorted((0.0, sgn * LS))
        m.box(b, "pan_" + side, xa, YR - 0.08, z0, xb, YR, z1, {"all": "shingle", "-y": "oak_d", "+x": "beam_o", "-x": "beam_o"})
        for k, zz in enumerate((0.5, 0.98, 1.42)):
            zc = sgn * zz
            m.box(b, "rangee_%s_%d" % (side, k), xa + 0.03, YR - 0.02, zc - 0.05, xb - 0.03, YR + 0.045, zc + 0.05,
                  {"all": "oak", "+x": "end_o", "-x": "end_o"})
        m.box(b, "rive_%s" % side, xa - 0.02, YR - 0.11, sgn * LS - 0.07 if sgn > 0 else -LS - 0.0, xb + 0.02, YR + 0.02,
              sgn * LS + 0.0 if sgn > 0 else -LS + 0.07, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
        # chevrons croises aux pignons : du bas du pan jusqu'au-dela du faite (X), epaisseurs differentes
        # panne sous le pan, posee sur la sabliere (ferme le coin entre sabliere et voligeage)
        za, zb = sorted((sgn * 0.88, sgn * 1.32))
        m.box(b, "panne_" + side, -1.82, YR - 0.3, za, 2.57, YR - 0.06, zb, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
        for j, xg in enumerate((-1.76, 2.52)):
            th = 0.22 if sgn > 0 else 0.17
            za, zb = sorted((sgn * -0.62, sgn * (LS + 0.12)))
            m.box(b, "chevron_%s_%d" % (side, j), xg - th / 2, YR - 0.03, za, xg + th / 2, YR + 0.19, zb,
                  {"all": "beam_ol", "+z": "end_o", "-z": "end_o"})
        # toile
        if sgn > 0:
            m.plane(b, "toile_pan_av", "+y", -0.55, YR + 0.07, 0.13, 0.75, YR + 0.07, LS + 0.04, "roof_cloth")
        else:
            m.plane(b, "toile_pan_ar", "+y", -0.55, YR + 0.07, -1.25, 0.75, YR + 0.07, -0.13, "roof_cloth_b")
    m.box(r, "faitiere", -1.98, YR - 0.05, -0.14, 2.76, YR + 0.08, 0.14, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    m.plane(r, "toile_faite", "+y", -0.55, YR + 0.1, -0.17, 0.75, YR + 0.1, 0.17, "cloth_cap")
    for j, xg in enumerate((-1.76, 2.52)):
        m.box(r, "ferrure_faite_%d" % j, xg - 0.135, YR + 0.02, -0.16, xg + 0.135, YR + 0.24, 0.16, "iron_l")
        m.box(r, "ligature_%d" % j, xg - 0.145, YR + 0.26, -0.09, xg + 0.145, YR + 0.4, 0.09, "rope_h")
    # lanieres dechirees qui pendent devant l'avant-toit (wave_)
    ze = LS * math.cos(math.radians(ALPHA)) + 0.08
    ye = YR - LS * math.sin(math.radians(ALPHA)) + 0.06
    for n, (x0, x1, L, mat) in enumerate(((-0.52, -0.12, 0.62, "strip_b"), (-0.12, 0.34, 1.0, "strip_c"),
                                          (0.34, 0.72, 0.78, "strip_a"))):
        bg.strip(m, n, x0, x1, ye, L, ze, mat)


def beam_and_chains(m):
    """Poutre de belier (os `poutre`) : gros tronc octogonal en trois etages, tete de fer rivetee, bandes de fer, grand
    DISQUE de bois cercle de fer au milieu et rouleau de corde ; elle coulisse dans deux ETRIERS de fer (os `berceau`)
    suspendus par deux chaines (os `chaine_0`, `chaine_1`) aux entraits hauts."""
    pb = m.bone("poutre", pivot=(0.0, YB, 0.0), trig=True)
    bg.ram_beam(m, pb, "poutre", XB0, XB1, (YB, 0.0), RB, bands=(-2.3, -1.6, 1.5), tiers=3)
    bg.octo(m, pb, "disque", DISK_X - 0.09, DISK_X + 0.09, (YB, 0.0), 0.6, "oak_v", "oak")
    bg.octo(m, pb, "disque_cercle", DISK_X - 0.05, DISK_X + 0.05, (YB, 0.0), 0.63, "iron_l", inset=1.0 / 64)
    bg.octo(m, pb, "disque_moyeu", DISK_X - 0.16, DISK_X + 0.16, (YB, 0.0), RB + 0.05, "beam_od", "end_o", inset=1.0 / 64)
    bg.octo(m, pb, "rouleau", DISK_X + 0.11, DISK_X + 0.38, (YB, 0.0), 0.53, "rope", "rope", inset=1.0 / 64)
    m.box(pb, "poutre_poignee", XB1 - 0.02, YB - 0.06, -0.06, XB1 + 0.18, YB + 0.06, 0.06, "rope_h")
    cr = m.bone("berceau", pivot=(0.0, YB, 0.0), trig=True)
    for i, x in enumerate(HX):
        e = 0.05
        bg.octo(m, cr, "etrier_%d" % i, x - e, x + e, (YB, 0.0), RB + 0.03, "iron", inset=1.0 / 64, tiers=3)
        m.box(cr, "etrier_%d_anneau" % i, x - 0.035, YB + RB + 0.01, -0.06, x + 0.035, YB + SL + 0.08, 0.06, "iron_l")
    chains = []
    for i, x in enumerate(HX):
        cb = m.bone("chaine_%d" % i, pivot=(x, YH - 0.03, 0.0), trig=True)
        bg.chain(m, cb, "chaine_%d" % i, [(x, YH - 0.03, 0.0), (x, YRING + 0.06, 0.0)], link=0.18, w=0.1, t=0.045)
        chains.append(cb)
    return pb, chains


def surroundings(m, r):
    rng = random.Random(71)
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate(((-2.45, 0.7, 0.24, 0.14, 0.2, 20, "block"), (-2.3, -0.9, 0.2, 0.12, 0.16, -25, "block_g"),
                                                     (2.65, 0.9, 0.18, 0.1, 0.16, 40, "block_moss"), (0.9, 1.45, 0.14, 0.08, 0.12, 10, "block"))):
        bg.rock(m, r if i == 0 else m.detail, "caillou_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    for i, (x, z, s, k) in enumerate(((-2.6, 0.2, 0.3, "grass_a"), (2.75, -0.3, 0.3, "grass_b"), (0.4, 1.45, 0.26, "grass_a"),
                                      (-0.6, -1.4, 0.26, "grass_c"), (1.2, -1.45, 0.24, "grass_dry"), (-1.6, 1.42, 0.24, "grass_b"),
                                      (2.2, 1.45, 0.22, "grass_c"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    bg.debris(m, "terre", 0.3, 0.0, 2.6, 1.4, n=10, seed=73, mats=("soil", "soil", "stone"), hmax=1.25)


def animations(m):
    """frappe : pendule theta(t) (> 0 : vers l'arriere +x) des chaines et du berceau (translation (Lp sin theta,
    Lp (1 - cos theta))) + POUSSEE de la poutre dans ses etriers le long de son axe (s(t), > 0 : recul) : long recul
    lent, lancee acceleree, la tete passe largement devant le cadre a l'impact, rebond, retour au repos."""
    Lp = (YH - 0.03) - (YRING + 0.06)
    a = m.anim("frappe", 2.2, "once")
    TH, TH_HIT, S_BACK, S_HIT, T_HIT = 40.0, -24.0, SLIDE[1], SLIDE[0], 1.32
    keys = [(0.0, 0.0, 0.0)]
    for i in range(1, 9):                       # recul lent : l'equipe tire la poutre en arriere
        u = i / 8
        e = bg.ease_io(u)
        keys.append((0.95 * u, TH * e, S_BACK * e))
    keys.append((1.04, TH + 0.5, S_BACK))
    for i in range(1, 7):                       # lancee : pendule et poussee acceleres
        u = i / 6
        e = bg.ease_in(u)
        keys.append((1.04 + (T_HIT - 1.04) * u, TH + 0.5 + (TH_HIT - TH - 0.5) * e, S_BACK + (S_HIT - S_BACK) * e))
    for t, th, sl in ((1.4, -14.0, -0.44), (1.52, -4.0, -0.3), (1.64, 4.0, -0.16), (1.78, 3.0, -0.06), (1.92, -1.2, 0.0),
                      (2.05, -0.4, 0.0), (2.2, 0.0, 0.0)):
        keys.append((t, th, sl))
    for t, th, sl in keys:
        rad = math.radians(th)
        dx, dy = Lp * math.sin(rad), Lp * (1 - math.cos(rad))
        a.pos("berceau", t, (dx, dy, 0))
        a.pos("poutre", t, (dx + sl, dy, 0))
        for i in range(len(HX)):
            a.rot("chaine_%d" % i, t, (0, 0, th))
    rad = math.radians(TH_HIT)
    m.fx("fx_impact_0", (XB0 - 0.16 + Lp * math.sin(rad) + S_HIT - 0.05, YB + Lp * (1 - math.cos(rad)), 0.0))
    a.event(0.0, "creak")
    a.event(0.4, "chain")
    a.event(0.9, "creak")
    a.event(1.08, "chain")
    a.event(T_HIT, "impact", "fx_impact_0")
    a.event(1.66, "chain")
    a.event(2.05, "creak")
    m.rest_start = ("frappe",)
    m.rest_end = ("frappe",)
    for i, x in enumerate(HX):
        m.link("chaine_%d_etrier" % i, "chaine_%d" % i, (x, YRING + 0.06, 0.0), "berceau", (x, YRING + 0.06, 0.0))
        m.slide("etrier_%d_poutre" % i, "berceau", (x, YB, 0.0), "poutre", (x, YB, 0.0), axis=0, lo=SLIDE[0] - 0.01,
                hi=SLIDE[1] + 0.01, tol=0.02)


def build():
    m = bg.Model(NAME)
    r = m.root
    chassis(m, r)
    wheels(m, r)
    frame(m, r)
    roof(m, r)
    beam_and_chains(m)
    surroundings(m, r)
    animations(m)
    m.collide((-1.95, 0.0, -1.4, 2.65, YP + 0.14, 1.4))
    m.collide((-3.45, YB - 0.58, -0.58, -1.95, YB + 0.58, 0.58))
    m.collide((-1.95, YP + 0.14, -1.55, 2.75, YR + 0.3, 1.55))
    return m


FRAMES = {"frappe": (0.0, 0.5, 1.0, 1.2, 1.32, 1.6, 2.2)}


def side(model):
    """Vue de face (depuis +z) : repos, plein recul (1.0 s) et impact (1.32 s) superposes, repere = fx_impact_0."""
    A = bg.atlas()
    imp = None
    for g, _p in bg._bones(model):
        if g["name"] == "fx_impact_0":
            o = g["origin"]
            imp = (-o[0] / 16, o[1] / 16, -o[2] / 16)
    out = []
    for t, lab in ((1.0, "plein recul"), (T_HIT_FRAME, "impact")):
        out.append(("frappe vue de face : %s (%.2f s) + repos" % (lab, t),
                    bg.trail_frame(model, A.arr["rouge"], "frappe", (0.0, t), 520, 300, eye=(-0.6, 1.9, 14.0),
                                   target=(-0.6, 1.6, 0.0), fov=30, marks=[imp] if (imp and t > 1.1) else [])))
    return out


T_HIT_FRAME = 1.32


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.VARIANTS, yaw=-24, pitch=16, frames=FRAMES,
                     extra=side)


if __name__ == "__main__":
    main()
