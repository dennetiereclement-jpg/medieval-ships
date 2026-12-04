"""bataille_trebuchet (1.40.0, groupe F, 6 couleurs de banniere, ANIME) : trebuchet operationnel (case 01 de siege.png).

Grand trebuchet monte sur un chassis a QUATRE ROUES A RAYONS cerclees de fer (batlib_f.wheel, fond sombre entre les
rayons) : deux longerons, traverses aux bouts apparents, plancher de planches a l'avant ; de chaque cote un CHEVALET
(poteau central jusqu'a l'axe, deux jambes inclinees avant / arriere, traverse horizontale ligaturee de corde,
ferrures de fer a croix laiton aux assemblages, palier d'axe et chapeau de fer) ; axe de fer qui traverse les deux
chevalets ; long BRAS (bagues de fer, flasques a croix de part et d'autre de l'axe, traverse de bout) : le petit bout
porte a l'avant (+z) la CAISSE DE CONTREPOIDS evasee (bandages et ferrures de fer, pierres) pendue par quatre
CHAINES a une broche de fer ; le grand bout, abaisse vers l'arriere, porte la FRONDE (deux cordes et une poche)
dont le BOULET de pierre repose au sol ; une chaine de DETENTE tient le bras a une caisse moussue posee sur le
chassis. Bannière de la couleur (galon or, epees croisees) pendue a une perche plantee a l'arriere droite (os
wave_0). Pile de poutres de reserve et foin a l'avant, bobine de corde a l'avant droite, pierres, touffes d'herbe.
~5 x 6.9 x 8 blocs, bois massifs (poteaux 0.54, jambes 0.48, bras 0.62 x 0.5), plancher plein, blocs empiles a
l'avant, caisse de contrepoids de 1.5 a cornieres de fer (le bras est dans le plan y-z : le boulet part vers l'AVANT, +z).

Animations (brief 1.40.0 C) :
  tir (hold, 3.5 s) : le bras tremble (grincement), la detente lache (0.35 s), le contrepoids tombe, le bras pivote
      vite (jusqu'a 150 deg puis oscille et se pose a 100 deg : bras leve), la fronde fouette et lache le boulet a
      0.85 s ; le boulet (os `projectile`) vole en cloche vers l'avant jusqu'a z = 14 (fx_impact_0) ou il disparait
      (scale 0) a 3.3 s. Chaines du contrepoids, fronde et chaine de detente suivent.
  retour (hold, 4.0 s) : le bras redescend lentement, le contrepoids remonte, la detente se raccroche, un nouveau
      boulet reapparait dans la fronde (scale 0 -> 1) ; pose finale = repos.
  rechargement (1.41.0, hold, 8.0 s) : part de la pose FINALE de tir (bras leve, fronde vide) ; la corde du TREUIL
      (os `corde_treuil`, cachee dans le tambour au repos) monte et s'accroche a l'anneau sous le bras (0.15-1.15 s,
      le tambour se deroule), puis le treuil (os `treuil` : tambour garni de corde, flasques, deux croisillons de
      manoeuvre) l'enroule par a-coups : le bras redescend (1.3-6.0 s), le contrepoids remonte, la fronde pend ; la
      detente se raccroche (6.0 s) ; la corde est decrochee et rembobinee (6.05-6.55 s) ; un boulet apparait dans la
      fronde vers 6.5 s ; pose finale = repos (la munition est en place : etat `charge`).
Os mobiles : bras > (contrepoids, fronde, chaine_detente), projectile (racine), treuil, corde_treuil (1.41.0).
Points : fx_impact_0 (impact), fx_impact_1 (poussiere au depart du boulet). light 0.
Descripteur : bloc "engine" (1.41.0, engin utilisable : munition boulet, os projectile, tir / rechargement).
    python3 tools/bataille/generate_bataille_trebuchet.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_trebuchet"
REQUIRED = ("wavez_0", "bras", "contrepoids", "fronde", "projectile", "chaine_detente", "fx_impact_0", "fx_impact_1",
            "treuil", "corde_treuil")
XF = 1.2                        # chevalets a x = +-XF
RW = 0.22                       # demi-largeur des longerons (bois massifs)
PH = 0.27                       # demi-section des poteaux
AW, AH = 0.62, 0.5              # section du bras (hauteur dans son plan, epaisseur en x)
YA = 5.85                       # hauteur de l'axe
A = np.array([0.0, YA, 0.0])    # axe du bras
LL, LS, ALPHA = 3.9, 1.75, 22.0  # grand bras, petit bras, angle de repos (sous l'horizontale vers l'arriere)
UL = np.array([0.0, -math.sin(math.radians(ALPHA)), -math.cos(math.radians(ALPHA))])   # direction du grand bras
H = A - LS * UL                 # broche du contrepoids (petit bout, en haut a l'avant)
TB = A + (LL - 0.12) * UL       # traverse de bout (attache de la fronde)
KD = A + 2.75 * UL + np.array([-0.48, 0.0, 0.0])   # anneau de la chaine de detente (cote gauche du bras)
BD = 0.86                       # diametre du boulet
SX = 0.65                       # la fronde pend a DROITE du bras (x > 0) : elle ne croise jamais le bras
BC = np.array([SX, 0.1 + BD / 2, TB[2]])          # centre du boulet au repos (dans la poche, au sol)
SL = TB[1] - BC[1]              # longueur de fronde (traverse -> centre de la poche)
YB, YT = 0.42, 0.92             # longerons (dessous / dessus)
ZE = 2.75                       # bouts des longerons
WR = 0.55                       # rayon des roues
ZW = 1.75                       # essieux a z = +-ZW
CW_DROP = 0.85                  # chaines du contrepoids (broche -> dessus de la caisse)
ANCHOR_Y = 1.42                 # dessus de la caisse d'ancrage
IMPACT = np.array([SX, 0.0, 14.0])
BANNER = (2.15, -2.75)          # perche de la banniere (x, z)
# treuil du rechargement (1.41.0) : tambour d'axe x pose sur le plancher a l'arriere, corde vers l'anneau sous le bras
YD, ZD = 1.62, -1.4             # axe du tambour
RD = 0.2                        # demi-cote du tambour (deux prismes carres croises)
XJ = 0.88                       # montants (joues) a x = +-XJ
XC = 0.65                       # croisillons de manoeuvre a x = +-XC
BARL = 0.5                      # demi-longueur des barres de manoeuvre
NRM = np.array([0.0, -math.cos(math.radians(ALPHA)), math.sin(math.radians(ALPHA))])   # dessous du bras (repos)
S_HOOK = 2.0                    # anneau du treuil : a 2 blocs de l'axe sur le grand bras, sous le bras
HK = A + S_HOOK * UL + 0.36 * NRM
PIVR = np.array([0.0, YD, ZD])  # pivot de la corde (centre du tambour)
ROPE0 = 0.45                    # longueur de la corde au repos (cachee dans le tambour, le long de -x)
ROPE_HID = 0.3                  # echelle a laquelle la corde, orientee vers l'anneau, reste dans le tambour
WIND = 1080.0                   # tours du tambour pour toute la corde (3 tours : rayon effectif ~0.32)


# ---------------------------------------------------------------- cinematique (degres ; angles du MONDE autour de +x)
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


T_REL, T_OUT, T_TOP, T_HIT = 0.35, 0.85, 1.05, 3.3
TH_FINAL = 100.0


def theta_tir(t):
    """Rotation du bras : tremblement, chute du contrepoids (montee a 150 deg), oscillation amortie vers 100 deg."""
    if t <= T_REL:
        return 0.8 * math.sin(math.pi * t / T_REL)
    if t <= T_TOP:
        return 150.0 * smooth((t - T_REL) / (T_TOP - T_REL))
    tau = t - T_TOP
    return TH_FINAL + 50.0 * math.exp(-2.6 * tau) * math.cos(2 * math.pi * tau / 1.0)


def psi_tir(t):
    """Direction (angle phi dans le plan z-y, depuis +z vers +y) de la fronde : pend (270), fouette jusqu'a 135 deg
    au lacher (le boulet part a 45 deg vers l'avant), continue a vide puis retombe et pend (-90 = 270 - 360)."""
    if t <= T_REL + 0.1:
        return 270.0
    if t <= T_OUT:
        u = (t - T_REL - 0.1) / (T_OUT - T_REL - 0.1)
        return 270.0 - 135.0 * u ** 2.2
    tau = t - T_OUT
    k = 135.0 * 2.2 / (T_OUT - T_REL - 0.1) / 225.0
    return -90.0 + 225.0 * math.exp(-k * tau) * math.cos(4.2 * tau)


def gamma_tir(t):
    """Balancement du contrepoids (ecart a la verticale, monde)."""
    if t <= T_REL:
        return 0.0
    if t <= T_TOP:
        return -16.0 * math.sin(math.pi * (t - T_REL) / (T_TOP - T_REL))
    tau = t - T_TOP
    return 11.0 * math.exp(-1.6 * tau) * math.sin(2 * math.pi * tau / 1.1)


def delta_tir(t):
    """Chaine de detente : accrochee jusqu'au lacher, puis pend du bras en trainant (ecart a la verticale, monde)."""
    if t <= T_REL:
        return 0.0
    if t <= T_TOP:
        return 22.0 * math.sin(math.pi * (t - T_REL) / (T_TOP - T_REL))
    tau = t - T_TOP
    return -12.0 * math.exp(-1.5 * tau) * math.sin(2 * math.pi * tau / 1.2)


def theta_ret(t):
    if t <= 0.3:
        return TH_FINAL
    if t <= 3.3:
        return TH_FINAL * (1.0 - smooth((t - 0.3) / 3.0))
    return 0.0


def psi_ret(t):
    return 270.0 + 4.0 * math.sin(math.pi * min(1.0, t / 3.3)) * math.sin(2 * math.pi * t / 1.7) ** 2


def gamma_ret(t):
    return 4.0 * math.sin(2 * math.pi * t / 1.8) * math.exp(-0.6 * t) * (1 if t < 3.3 else 0)


def delta_ret(t):
    return 5.0 * math.sin(math.pi * min(1.0, t / 3.4))


def rotx_pt(p, c, ang):
    return c + bf.rx(ang) @ (np.asarray(p, float) - c)


def pouch(theta, psi):
    """Centre de la poche (monde) pour un bras tourne de theta et une fronde de direction psi."""
    tb = rotx_pt(TB, A, theta)
    r = math.radians(psi)
    return tb + SL * np.array([0.0, math.sin(r), math.cos(r)]) + np.array([SX, 0.0, 0.0])


# ---------------------------------------------------------------- geometrie
def wheels(m, r):
    """Quatre grosses roues A RAYONS cerclees de fer ; renvoie la hauteur du centre (essieux)."""
    base_kw = dict(th=4 * P, rim=4.5 * P, hub=0.22, spokes=8, spoke_w=3 * P, spoke_d=2 * P, n_rim=12, backing=True)
    cy = None
    for nm, s, z, ph in (("roue_avg", -1, ZW, 7.0), ("roue_avd", 1, ZW, 3.5), ("roue_arg", -1, -ZW, 12.5),
                         ("roue_ard", 1, -ZW, 1.5)):
        R = bf.ry(90.0 * s)
        kw = dict(base_kw, R=R, phase=ph)
        c = np.array([s * (XF + RW + 0.04 + 2 * P + 0.01), WR + 0.15, z])
        c[1] -= bf.wheel_low(c, WR, **kw) - 0.004
        bf.wheel(m, r, nm, c, WR, **kw)
        cy = c[1]
    return cy


def base(m, r, wc):
    """Chassis massif : longerons epais, traverses porte-essieu, essieux, PLANCHER plein de planches, ferrures."""
    for s, nm in ((-1, "g"), (1, "d")):
        m.box(r, "longeron_" + nm, s * XF - RW, YB, -ZE, s * XF + RW, YT, ZE, {"all": "beam", "+z": "end", "-z": "end"})
        key = "+x" if s > 0 else "-x"
        for i, z in enumerate((-0.95, 0.95)):
            bf.plate(m, r, "longeron_ferrure_%s%d" % (nm, i), (s * (XF + RW + 0.02), (YB + YT) / 2, z), key, (0.3, 0.3), 0.08)
    for i, z in enumerate((-ZW, ZW)):             # traverses porte-essieu (l'essieu passe dedans)
        m.box(r, "traverse_%d" % i, -XF - RW - 0.03, wc - 0.14, z - 0.15, XF + RW + 0.03, YT - 0.06, z + 0.15,
              {"all": "beam", "+x": "end", "-x": "end"})
        m.box(r, "essieu_%d" % i, -XF - RW - 0.2, wc - 0.08, z - 0.08, XF + RW + 0.2, wc + 0.08, z + 0.08,
              {"all": "beam", "+x": "iron", "-x": "iron"})
    xs = np.linspace(-(XF - RW + 0.04), XF - RW + 0.04, 8)
    for i in range(7):                            # plancher plein (planches le long de z, hauteurs alternees)
        x0 = xs[i] - (0.01 if i else 0.0)
        x1 = xs[i + 1] + (0.01 if i < 6 else 0.0)
        y0 = YT - (0.04 if i % 2 == 0 else 0.055)
        y1 = YT + (0.06 if i % 2 == 0 else 0.08)
        zz = 2.6 if i % 2 == 0 else 2.57
        m.box(r, "plancher_%d" % i, x0, y0, -zz, x1, y1, zz, {"all": "wood", "+z": "end", "-z": "end"})


def front_stack(m, r):
    """Blocs et caisses empiles a l'avant du plancher (case 01)."""
    yb = YT + 0.035
    for i, (x0, x1, z0, z1, h, y, yaw, mat) in enumerate(((-0.95, -0.35, 2.0, 2.5, 0.42, yb, 3.0, "crate"),
                                                          (-0.3, 0.25, 2.04, 2.54, 0.36, yb, -4.0, "crate_v"),
                                                          (-0.78, -0.2, 2.08, 2.46, 0.36, yb + 0.4, 6.0, "crate"),
                                                          (0.32, 0.78, 2.1, 2.5, 0.3, yb, 2.0, "wood_d"))):
        c = ((x0 + x1) / 2, y + h / 2, (z0 + z1) / 2)
        bf.rbox(m, r, "bloc_av_%d" % i, c, (x1 - x0, h, z1 - z0), {"all": mat, "+y": "wood_l"}, bf.ry(yaw))


def trestle(m, r, s, nm):
    x = s * XF
    m.box(r, "poteau_" + nm, x - PH, YT - 0.1, -PH, x + PH, YA + 0.5, PH, {"all": "beam_v", "+y": "end"})
    m.box(r, "chapeau_" + nm, x - 0.29, YA + 0.48, -0.29, x + 0.29, YA + 0.6, 0.29, "iron")
    m.box(r, "pied_" + nm, x - 0.32, YT - 0.02, -0.36, x + 0.32, 1.3, 0.36, {"all": "beam", "+y": "iron"})
    m.box(r, "palier_" + nm, x - 0.32, YA - 0.28, -0.33, x + 0.32, YA + 0.28, 0.33,
          {"all": "beam", "+y": "iron", "-y": "iron"})
    key = "+x" if s > 0 else "-x"
    bf.plate(m, r, "palier_ferrure_" + nm, (x + s * 0.33, YA, 0.0), key, (0.5, 0.5), 0.1)
    legs = []
    for side, zb, th in (("av", 2.4, 0.4), ("ar", -2.4, 0.32)):
        legs.append(bf.beam(m, r, "jambe_%s_%s" % (side, nm), (x, YT - 0.02, zb), (x, 4.75, 0.12 * np.sign(zb)), 0.48, th,
                            mat="beam"))
        m.box(r, "semelle_%s_%s" % (side, nm), x - 0.26, YT - 0.01, zb * 0.98 - 0.25, x + 0.26, YT + 0.15,
              zb * 0.98 + 0.25, {"all": "beam", "+y": "iron"})
    bf.plate(m, r, "ferrure_haut_" + nm, (x + s * 0.255, 4.5, 0.0), key, (0.56, 0.56), 0.07)
    # traverse horizontale (cote exterieur), ligatures de corde sur les jambes
    xo = x + s * 0.29
    m.box(m.detail, "traverse_h_" + nm, xo - 0.07, 2.5, -1.85, xo + 0.07, 2.75, 1.85, {"all": "beam", "+z": "end", "-z": "end"})
    for i, z in enumerate((-1.44, 1.44)):
        m.box(m.detail, "ligature_%s_%d" % (nm, i), xo - 0.11, 2.46, z - 0.24, xo + 0.11, 2.79, z + 0.24, "rope_h")
    for i, (leg, f) in enumerate(((legs[0], 0.3), (legs[1], 0.3), (legs[0], 0.78), (legs[1], 0.78))):
        bf.band(m, m.detail, "bague_%s_%d" % (nm, i), leg, leg["L"] * f, 0.1, 0.5 * P, "iron" if i < 2 else "rope_h")
    return legs


def axle(m, r):
    m.box(r, "axe", -XF - 0.45, YA - 0.14, -0.14, XF + 0.45, YA + 0.14, 0.14, {"all": "iron"})
    for s in (-1, 1):
        m.box(r, "axe_clavette_%d" % (s > 0), s * (XF + 0.4) - 0.03, YA - 0.2, -0.05, s * (XF + 0.4) + 0.03, YA + 0.2,
              0.05, "iron")


def arm(m, bras):
    """Bras massif (os mobile, pivot = axe) : poutre, bagues de fer, flasques a croix autour de l'axe, broche du
    contrepoids, traverse de bout, anneau de detente."""
    a = H + 0.2 * UL * -1
    b = A + (LL + 0.06) * UL
    bm = bf.beam(m, bras, "bras", a, b, AW, AH, mat="beam_l")
    R, L = bm["R"], bm["L"]
    sA = float(np.linalg.norm(A - a))
    db = m.bone("detail_bras", parent=bras, pivot=tuple(A))      # bagues : details (masques au loin)
    for i, s in enumerate((0.42, 0.72, sA - 0.55, sA + 0.55, sA + 1.45, sA + 2.5, L - 0.42)):
        bf.band(m, db, "bras_bague_%d" % i, bm, s, 0.12, 0.5 * P, "iron")
    for s in (-1, 1):
        bf.rbox(m, bras, "bras_flasque_%d" % (s > 0), A + np.array([s * 0.27, 0, 0]), (0.8, 0.72, 0.08),
                {"all": "iron", "+z": "plate_x", "-z": "plate_x"}, R)
    m.cbox(bras, "broche", H, (0.72, 0.14, 0.14), "iron")
    for s in (-1, 1):
        bf.rbox(m, bras, "broche_oeil_%d" % (s > 0), H + np.array([s * 0.27, 0, 0]), (0.26, 0.26, 0.08),
                {"all": "iron", "+z": "plate", "-z": "plate"}, R)
    # traverse de bout (fronde), ligature
    bf.rbox(m, bras, "bras_traverse", TB + np.array([0.3, 0, 0]), (0.2, 0.2, 1.3), {"all": "beam", "+z": "end", "-z": "end"}, R)
    bf.band(m, bras, "bras_ligature", bm, L - 0.62, 0.08, 0.75 * P, "rope_h")
    # anneau de detente (cote gauche)
    bf.rbox(m, bras, "anneau_detente", np.array([-0.38, KD[1], KD[2]]), (0.14, 0.12, 0.36), "iron", R)
    # 1.41.0 : anneau du treuil sous le bras (la corde de rechargement s'y accroche) et sa platine
    Rh = np.column_stack([np.array([1.0, 0, 0]), -NRM, -UL])
    bf.rbox(m, bras, "anneau_treuil", A + S_HOOK * UL + 0.385 * NRM, (0.13, 0.11, 0.2), "iron", Rh)
    bf.rbox(m, bras, "anneau_treuil_platine", A + S_HOOK * UL + 0.32 * NRM, (0.3, 0.06, 0.34),
            {"all": "iron", "-y": "plate"}, Rh)
    return bm


def counterweight(m, bras):
    cw = m.bone("contrepoids", parent=bras, pivot=tuple(H), moving=True)
    top = (0.0, H[1] - CW_DROP, H[2])
    corners = bf.counterweight(m, cw, "caisse", top, wtop=1.5, h=1.1, corners=True)
    dc = m.bone("detail_chaines_cp", parent=cw, pivot=tuple(H))
    for i, c in enumerate(corners):
        start = (0.3 * np.sign(c[0]), H[1] - 0.02, H[2])
        bf.chain(m, dc, "chaine_cp%d" % i, [start, c], link=0.15, w=0.09, t=0.04)
    return cw


def sling(m, bras):
    fr = m.bone("fronde", parent=bras, pivot=tuple(TB), moving=True)
    yb = BC[1]
    dc = m.bone("detail_cordes_fronde", parent=fr, pivot=tuple(TB))
    for k, x in enumerate((SX - 0.15, SX + 0.15)):
        bf.rope_line(m, dc, "fronde_corde_%d" % k, (x, TB[1] - 0.08, TB[2]), (x, yb + 0.02, TB[2]), th=1.5 * P, mat="rope", n=1)
    # poche : fond (cuir de jute), deux sangles qui remontent sur les cotes du boulet
    m.box(fr, "poche_fond", SX - 0.19, 0.0, TB[2] - 0.2, SX + 0.19, 0.125, TB[2] + 0.2, {"all": "sack"}, ground=False)
    for k, x in enumerate((SX - 0.15, SX + 0.15)):
        m.box(fr, "poche_sangle_%d" % k, x - 0.035, 0.05, TB[2] - 0.13, x + 0.035, yb + 0.06, TB[2] + 0.13, "sack",
              ground=False)
    return fr


def trigger(m, bras, r):
    ch = m.bone("chaine_detente", parent=bras, pivot=tuple(KD), moving=True)
    dc = m.bone("detail_chaine_det", parent=ch, pivot=tuple(KD))
    bf.chain(m, dc, "chaine_det", [KD + np.array([0, -0.05, 0]), (KD[0], ANCHOR_Y + 0.12, KD[2])], link=0.2, w=0.1, t=0.045)
    bf.rbox(m, ch, "crochet_det", (KD[0], ANCHOR_Y + 0.09, KD[2]), (0.06, 0.12, 0.14), "iron", np.eye(3))
    # caisse d'ancrage moussue posee sur le plancher (anneau)
    z0 = KD[2]
    bf.crate(m, r, "ancre_caisse", KD[0] - 0.24, KD[0] + 0.24, YT + 0.035, ANCHOR_Y - 0.06, z0 - 0.24, z0 + 0.24,
             plank="crate", ground=False)
    m.box(r, "ancre_anneau", KD[0] - 0.05, ANCHOR_Y - 0.02, z0 - 0.06, KD[0] + 0.05, ANCHOR_Y + 0.04, z0 + 0.06, "iron",
          ground=False)
    bf.moss_cap(m, "ancre_mousse", _find(m, "ancre_caisse"), 0.7, rng=random.Random(4))
    return ch


def windlass(m, r):
    """Treuil de rechargement (1.41.0) : deux joues (montant, semelle, jambes de force, chapeau de fer) posees sur le
    plancher a l'arriere ; os mobile `treuil` (tambour garni de corde, flasques de planches, axe de fer, deux
    croisillons de manoeuvre) ; os mobile `corde_treuil` : la corde (image etiree) cachee dans le tambour au repos,
    le long de -x depuis l'axe ; pendant le rechargement elle est orientee vers l'anneau sous le bras et allongee."""
    yf = 0.95                                   # pieds noyes dans le plancher (dessus a 0.98 / 1.0)
    for s, nm in ((-1, "g"), (1, "d")):
        x0, x1 = sorted((s * (XJ - 0.07), s * (XJ + 0.07)))
        m.box(r, "treuil_montant_" + nm, x0, yf, ZD - 0.1, x1, YD + 0.17, ZD + 0.1, {"all": "beam_v", "+y": "end"})
        x0, x1 = sorted((s * (XJ - 0.09), s * (XJ + 0.09)))
        m.box(r, "treuil_semelle_" + nm, x0, yf, ZD - 0.38, x1, 1.12, ZD + 0.38, {"all": "beam", "+z": "end", "-z": "end"})
        m.box(r, "treuil_chapeau_" + nm, x0 - 0.005, YD + 0.15, ZD - 0.12, x1 + 0.005, YD + 0.23, ZD + 0.12, "iron")
        bf.beam(m, r, "treuil_jambe_" + nm, (s * XJ, 1.1, ZD - 0.34), (s * XJ, YD - 0.16, ZD - 0.08), 0.08, 0.07, mat="beam")
        bf.beam(m, r, "treuil_jambe2_" + nm, (s * XJ, 1.1, ZD + 0.34), (s * XJ, YD - 0.16, ZD + 0.08), 0.08, 0.07, mat="beam")
        key = "+x" if s > 0 else "-x"
        bf.plate(m, r, "treuil_palier_" + nm, (s * (XJ + 0.075), YD, ZD), key, (0.22, 0.22), 0.05, cross=False)
    t = m.bone("treuil", pivot=tuple(PIVR), moving=True)
    c = PIVR
    bf.rbox(m, t, "treuil_tambour", c, (1.1, 2 * RD, 2 * RD), {"all": "rope", "+x": "end", "-x": "end"}, bf.rx(22.5))
    bf.rbox(m, t, "treuil_tambour_b", c, (1.06, 2 * RD, 2 * RD), {"all": "rope_h", "+x": "end", "-x": "end"}, bf.rx(67.5))
    for k, s in enumerate((-1, 1)):
        xc = s * XC
        cc = c + np.array([xc, 0, 0])
        # roue de manoeuvre : deux plaques carrees croisees (octogone) traversees par les barres (croisillon)
        bf.rbox(m, t, "treuil_roue%d" % k, cc, (0.16, 0.6, 0.6), {"all": "wood_l", "+x": "wood_lv", "-x": "wood_lv"},
                bf.rx(10.0))
        bf.rbox(m, t, "treuil_roue%db" % k, cc, (0.12, 0.6, 0.6), {"all": "wood_l", "+x": "wood_lv", "-x": "wood_lv"},
                bf.rx(55.0))
        m.box(t, "treuil_barre_a%d" % k, xc - 0.04, YD - BARL, ZD - 0.04, xc + 0.04, YD + BARL, ZD + 0.04,
              {"all": "beam_l", "+y": "end", "-y": "end"}, ground=False)
        m.box(t, "treuil_barre_b%d" % k, xc - 0.02, YD - 0.03, ZD - BARL + 0.04, xc + 0.02, YD + 0.03, ZD + BARL - 0.04,
              {"all": "beam_l", "+z": "end", "-z": "end"}, ground=False)
    m.box(t, "treuil_axe", -XJ - 0.13, YD - 0.05, ZD - 0.05, XJ + 0.13, YD + 0.05, ZD + 0.05, "iron", ground=False)
    k = m.bone("corde_treuil", pivot=tuple(PIVR), moving=True)
    m.box(k, "corde_treuil", -ROPE0, YD - 0.035, ZD - 0.035, 0.0, YD + 0.035, ZD + 0.035,
          {"all": "rope_long", "+x": None, "-x": "iron"}, ground=False)
    return t, k


def _find(m, name):
    for b in m.boxes:
        if b.name == name:
            return b
    raise KeyError(name)


def banner(m, r):
    x, z = BANNER
    m.box(r, "perche", x - 0.08, 0.0, z - 0.08, x + 0.08, 4.35, z + 0.08, {"all": "beam_v", "+y": "end"})
    # traverse le long de z, banniere dans le plan z-y tournee vers +x (vue de cote comme la case) : os wavez_0
    m.box(r, "perche_traverse", x - 0.07, 4.02, z - 0.5, x + 0.07, 4.16, z + 0.5, {"all": "beam", "+z": "end", "-z": "end"})
    m.box(r, "perche_ferrure", x - 0.1, 3.99, z - 0.11, x + 0.1, 4.19, z + 0.11, "iron")
    for i, dz in enumerate((-0.33, 0.33)):
        m.box(m.detail, "perche_anneau_%d" % i, x - 0.09, 3.97, z + dz - 0.035, x + 0.12, 4.2, z + dz + 0.035, "rope")
    wv = m.bone("wavez_0", pivot=(x + 0.11, 4.0, z))
    w = 14 * P
    m.plane(wv, "banniere", "+x", x + 0.11, 4.0 - 26 * P, z - w / 2, x + 0.11, 4.0, z + w / 2, "banner_f")
    bf.rock(m, r, "perche_cale_0", (x + 0.17, z + 0.06), (0.2, 0.12, 0.16), yaw=20.0, mat="block")
    bf.rock(m, r, "perche_cale_1", (x - 0.15, z - 0.12), (0.18, 0.1, 0.16), yaw=-30.0, mat="block_moss")


def scenery(m, r, rng):
    bf.lumber(m, r, "reserve", (-0.95, 3.15), n=3, L=1.3, s=0.22, yaw=0.0, seed=11)
    for i, (x, z, sx, sy, sz, yaw) in enumerate(((0.3, 3.18, 0.34, 0.26, 0.3, 8), (0.61, 3.13, 0.26, 0.2, 0.26, -12),
                                                  (0.45, 3.25, 0.22, 0.42, 0.22, 21))):
        bf.rbox(m, r, "foin_%d" % i, (x, sy / 2, z), (sx, sy, sz), "hay", bf.ry(yaw), ground=True)
    bf.spool(m, r, "bobine", (1.9, 0.505, 3.1), r=0.38, length=0.66, axis="x")
    for i, x in enumerate((1.62, 2.18)):
        for k, z in enumerate((2.78, 3.42)):
            m.box(r, "bobine_cale_%d%d" % (i, k), x - 0.07, 0.0, z - 0.07, x + 0.07, 0.18, z + 0.07, "beam_g")
    bf.rope_line(m, m.detail, "bobine_bout", (2.0, 0.3, 3.37), (2.3, 0.06, 3.65), th=1.5 * P, sag=0.0, n=1)
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate(((1.45, -3.9, 0.3, 0.2, 0.26, 15, "block_g"),
                                                      (-0.7, -3.75, 0.26, 0.16, 0.22, -25, "block_moss"),
                                                      (1.0, 3.65, 0.24, 0.14, 0.2, 40, "block"),
                                                      (-1.9, 2.6, 0.22, 0.13, 0.2, 10, "block_g"))):
        bf.rock(m, r if i < 2 else m.detail, "pierre_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    bf.debris(m, "gravats", 0.1, -3.35, 1.0, 0.4, n=6, seed=41, mats=("soil", "stone", "soil"), hmax=1.75)
    for i, (x, z, s, k) in enumerate(((-1.95, 3.0, 0.34, "grass_a"), (1.25, 3.3, 0.3, "grass_b"), (0.15, 3.35, 0.26, "grass_c"),
                                      (2.05, -1.0, 0.32, "grass_a"), (-1.9, -2.9, 0.3, "grass_dry"), (1.2, -3.55, 0.3, "grass_a"),
                                      (-0.45, -4.0, 0.26, "grass_b"), (2.3, -2.3, 0.28, "grass_c"), (-2.3, 0.6, 0.3, "grass_a"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    for i, (x, z) in enumerate(((-XF, -1.6), (XF, 1.3))):
        m.box(m.detail, "mousse_%d" % i, x + 0.08 * np.sign(x) - 0.12, YT - P / 2, z - 0.2, x + 0.08 * np.sign(x) + 0.12,
              YT + 1.5 * P, z + 0.2, "moss")


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(140)
    wc = wheels(m, r)
    base(m, r, wc)
    front_stack(m, r)
    for s, nm in ((-1, "g"), (1, "d")):
        trestle(m, r, s, nm)
    axle(m, r)
    bras = m.bone("bras", pivot=tuple(A), moving=True)
    arm(m, bras)
    counterweight(m, bras)
    sling(m, bras)
    trigger(m, bras, r)
    windlass(m, r)
    pr = m.bone("projectile", pivot=tuple(BC), moving=True)
    bf.stone_ball(m, pr, "boulet", BC, BD)
    banner(m, r)
    scenery(m, r, rng)
    m.fx("fx_impact_0", tuple(IMPACT))
    m.fx("fx_impact_1", (SX, 0.05, BC[2]))
    # articulations (contacts permis pendant les animations) et paires mobiles controlees
    m.joints = [("bras", "axe"), ("bras", "palier"), ("chaine_detente", "ancre"), ("treuil", "treuil_montant"),
                ("treuil", "treuil_chapeau")]
    m.pairs = [("fronde", "bras", ("bras_traverse",)), ("projectile", "bras", ()), ("contrepoids", "bras", ("broche",)),
               ("chaine_detente", "contrepoids", ()), ("fronde", "contrepoids", ()), ("chaine_detente", "bras", ("anneau",)),
               ("projectile", "contrepoids", ())]
    animations(m)
    # colliders : chassis et roues, chevalets, perche, boulet au repos
    m.collide((-XF - 0.6, 0.0, -ZE, XF + 0.6, YT + 0.08, ZE))
    m.collide((-0.95, YT + 0.08, 2.0, 0.78, YT + 0.8, 2.55))
    for s in (-1, 1):
        m.collide((s * XF - 0.3, YT, -2.2, s * XF + 0.3, 3.2, 2.2))
        m.collide((s * XF - 0.3, 3.2, -1.0, s * XF + 0.3, YA + 0.6, 1.0))
    m.collide((BANNER[0] - 0.1, 0.0, BANNER[1] - 0.1, BANNER[0] + 0.1, 4.35, BANNER[1] + 0.1))
    m.collide((SX - 0.45, 0.0, BC[2] - 0.45, SX + 0.45, BD + 0.06, BC[2] + 0.45))
    # 1.41.0 : engin de siege utilisable (contrat 1.41.0, lu par le Java)
    m.engine = {"kind": "trebuchet", "ammo": "boulet", "ammo_bone": "projectile", "fire": "tir", "reload": "rechargement",
                "loaded_pose": "repos", "unloaded_pose": "tir", "impact": "fx_impact_0", "yaw_limit": 30,
                "turn_speed": 15, "damaged": "bataille_trebuchet_endommage",
                "construction": "bataille_trebuchet_construction"}
    return m


def animations(m):
    tir = m.anim("tir", "hold", 3.5, events=[[0.0, "creak"], [T_REL, "release"], [T_REL, "chain"],
                                            [0.55, "dust", "fx_impact_1"], [T_OUT, "whoosh"], [T_TOP, "creak"],
                                            [T_HIT, "impact", "fx_impact_0"]])
    ts = [round(0.05 * i, 3) for i in range(int(3.5 / 0.05) + 1)]
    for t in ts:
        th, ps, ga, de = theta_tir(t), psi_tir(t), gamma_tir(t), delta_tir(t)
        if t >= 3.5 - 1e-9:
            th, ps, ga, de = TH_FINAL, -90.0, 0.0, 0.0
        tir.key("bras", "rotation", t, bf.kf_rot(th))
        tir.key("fronde", "rotation", t, bf.kf_rot(270.0 - ps - th))
        tir.key("contrepoids", "rotation", t, bf.kf_rot(ga - th))
        tir.key("chaine_detente", "rotation", t, bf.kf_rot(de - th))
    # projectile : dans la poche jusqu'au lacher, puis vol en cloche jusqu'a l'impact, puis scale 0
    p_out = pouch(theta_tir(T_OUT), psi_tir(T_OUT))
    zi, yi = IMPACT[2], BD / 2 + 0.05
    Hc = ((zi - p_out[2]) - (yi - p_out[1])) / 4.0         # depart a 45 deg
    spin_out = 270.0 - psi_tir(T_OUT)
    SPIN = 450.0 + (-(spin_out + 450.0)) % 90.0          # tours en vol ; a l'impact le boulet est d'equerre (pose au sol)
    for t in [round(0.05 * i, 3) for i in range(int(T_OUT / 0.05) + 1)]:
        p = pouch(theta_tir(t), psi_tir(t))
        tir.key("projectile", "position", t, bf.kf_pos(p - BC))
        tir.key("projectile", "rotation", t, bf.kf_rot(270.0 - psi_tir(t)))
    n = 24
    for k in range(1, n + 1):
        u = k / n
        t = T_OUT + (T_HIT - T_OUT) * u
        p = np.array([SX, p_out[1] + (yi - p_out[1]) * u + 4 * Hc * u * (1 - u), p_out[2] + (zi - p_out[2]) * u])
        tir.key("projectile", "position", t, bf.kf_pos(p - BC))
        tir.key("projectile", "rotation", t, bf.kf_rot(spin_out + SPIN * u))
    tir.key("projectile", "position", 3.5, bf.kf_pos(np.array([SX, yi, zi]) - BC))
    tir.key("projectile", "rotation", 3.5, bf.kf_rot(spin_out + SPIN))
    for t, sc in ((0.0, 1.0), (T_HIT, 1.0), (T_HIT + 0.06, 0.0), (3.5, 0.0)):
        tir.key("projectile", "scale", t, (sc, sc, sc))
    m.flight = dict(release=p_out, apex=Hc)

    ret = m.anim("retour", "hold", 4.0, events=[[0.3, "creak"], [1.8, "creak"], [3.3, "chain"],
                                               [3.55, "dust", "fx_impact_1"]])
    ts = [round(0.1 * i, 3) for i in range(41)]
    for t in ts:
        th, ps, ga, de = theta_ret(t), psi_ret(t), gamma_ret(t), delta_ret(t)
        if t >= 3.3:
            ps, ga = 270.0, 0.0
            de = 5.0 * math.sin(math.pi * min(1.0, t / 3.4)) if t < 3.4 else 0.0
        ret.key("bras", "rotation", t, bf.kf_rot(th))
        ret.key("fronde", "rotation", t, bf.kf_rot(270.0 - ps - th))
        ret.key("contrepoids", "rotation", t, bf.kf_rot(ga - th))
        ret.key("chaine_detente", "rotation", t, bf.kf_rot(de - th))
    for t, sc in ((0.0, 0.0), (3.35, 0.0), (3.65, 1.0), (4.0, 1.0)):
        ret.key("projectile", "scale", t, (sc, sc, sc))
    ret.key("projectile", "position", 0.0, (0, 0, 0))
    ret.key("projectile", "position", 4.0, (0, 0, 0))
    reload_anim(m)


# ---------------------------------------------------------------- rechargement (1.41.0)
RL = 8.0                                        # duree
T_HOOK0, T_HOOK1 = 0.15, 1.15                   # la corde monte jusqu'a l'anneau
T_DN0, T_DN1 = 1.3, 6.0                         # le treuil enroule : le bras redescend
T_UNHOOK0, T_UNHOOK1 = 6.05, 6.55               # corde decrochee et rembobinee
T_BALL = 6.5                                    # le boulet apparait dans la fronde
STROKES = 5                                     # a-coups du treuil (poussees sur les barres)


def hook_pt(theta):
    return rotx_pt(HK, A, theta)


def rope_len(theta):
    return float(np.linalg.norm(hook_pt(theta) - PIVR))


L_MAX, L_REST = rope_len(TH_FINAL), rope_len(0.0)
L_HID = ROPE0 * ROPE_HID


def rope_aim(theta):
    """Angle b (degres) de la cle Blockbench (0, b, 90) qui oriente la corde (cube le long de +x Blockbench = -x des
    blocs) vers l'anneau : Rz(90) Ry(b) ex = (0, cos b, -sin b) en Blockbench = (0, cos b, sin b) dans les blocs."""
    d = hook_pt(theta) - PIVR
    return math.degrees(math.atan2(d[2], d[1]))


def theta_rel(t):
    """Bras : leve (100 deg) jusqu'a T_DN0 puis descente par a-coups (STROKES poussees) jusqu'au repos a T_DN1."""
    if t <= T_DN0:
        return TH_FINAL
    if t >= T_DN1:
        return 0.0
    u = (t - T_DN0) / (T_DN1 - T_DN0)
    g = u - 0.55 * math.sin(2 * math.pi * STROKES * u) / (2 * math.pi * STROKES)
    return TH_FINAL * (1.0 - smooth(g))


def rope_rel(t):
    """Longueur de la corde (blocs) : cachee, montee vers l'anneau, suit l'anneau, rembobinee."""
    if t <= T_HOOK0:
        return L_HID
    if t <= T_HOOK1:
        return L_HID + (L_MAX - L_HID) * smooth((t - T_HOOK0) / (T_HOOK1 - T_HOOK0))
    if t <= T_UNHOOK0:
        return rope_len(theta_rel(t))
    if t <= T_UNHOOK1:
        return L_REST + (L_HID - L_REST) * smooth((t - T_UNHOOK0) / (T_UNHOOK1 - T_UNHOOK0))
    return L_HID


def drum_rel(t):
    """Rotation du tambour (deg, autour de x, monde) : liee a la longueur de corde deroulee (0 au debut et a la fin)."""
    return -WIND * (rope_rel(t) - L_HID) / (L_MAX - L_HID)


def psi_rel(t):
    if T_DN0 < t < T_DN1:
        u = (t - T_DN0) / (T_DN1 - T_DN0)
        return 270.0 + 5.0 * math.sin(math.pi * u) * math.sin(2 * math.pi * STROKES * u)
    return 270.0


def gamma_rel(t):
    if T_DN0 < t < T_DN1:
        u = (t - T_DN0) / (T_DN1 - T_DN0)
        return -3.0 * math.sin(math.pi * u) * math.sin(2 * math.pi * STROKES * u)
    if T_DN1 <= t < RL - 0.4:
        tau = t - T_DN1
        return 4.0 * math.exp(-1.8 * tau) * math.sin(2 * math.pi * tau / 1.1) * (1 - tau / (RL - 0.4 - T_DN1))
    return 0.0


def delta_rel(t):
    if T_DN0 < t < T_DN1 - 0.1:
        u = (t - T_DN0) / (T_DN1 - 0.1 - T_DN0)
        return 4.0 * math.sin(math.pi * u)
    return 0.0


def reload_anim(m):
    a = m.anim("rechargement", "hold", RL, events=[[0.0, "creak"], [T_HOOK1, "chain"], [T_DN0, "creak"]] +
               [[round(T_DN0 + (T_DN1 - T_DN0) * (k + 0.5) / STROKES, 2), "wheel"] for k in range(STROKES)] +
               [[3.6, "creak"], [T_DN1, "chain"], [T_UNHOOK0 + 0.1, "wheel"], [T_BALL, "dust", "fx_impact_1"],
                [7.0, "creak"]])
    a.events.sort(key=lambda e: e[0])
    ts = sorted({round(0.1 * i, 3) for i in range(int(RL / 0.1) + 1)} |
                {round(T_DN0 + (T_DN1 - T_DN0) * k / 40, 4) for k in range(41)} |
                {T_HOOK0, T_HOOK1, T_UNHOOK0, T_UNHOOK1})
    for t in ts:
        th, ps, ga, de = theta_rel(t), psi_rel(t), gamma_rel(t), delta_rel(t)
        a.key("bras", "rotation", t, bf.kf_rot(th))
        a.key("fronde", "rotation", t, bf.kf_rot(270.0 - ps - th))
        a.key("contrepoids", "rotation", t, bf.kf_rot(ga - th))
        a.key("chaine_detente", "rotation", t, bf.kf_rot(de - th))
        a.key("treuil", "rotation", t, bf.kf_rot(drum_rel(t)))
    # corde : repliee dans le tambour (echelle 0.3, le long de -x), tournee vers l'anneau (toujours cachee), allongee,
    # suit l'anneau, rembobinee, ramenee le long de -x (cachee) puis echelle 1 = repos
    a.key("corde_treuil", "scale", 0.0, (1, 1, 1))
    a.key("corde_treuil", "scale", 0.07, (ROPE_HID, 1, 1))
    a.key("corde_treuil", "rotation", 0.0, (0, 0, 0))
    a.key("corde_treuil", "rotation", 0.07, (0, 0, 0))
    for t in [x for x in ts if T_HOOK0 <= x <= T_UNHOOK1]:
        th = theta_rel(t) if t > T_HOOK1 else TH_FINAL
        a.key("corde_treuil", "rotation", t, (0.0, rope_aim(th), 90.0))
        a.key("corde_treuil", "scale", t, (rope_rel(t) / ROPE0, 1, 1))
    a.key("corde_treuil", "rotation", T_UNHOOK1 + 0.1, (0, 0, 0))
    a.key("corde_treuil", "scale", T_UNHOOK1 + 0.1, (ROPE_HID, 1, 1))
    a.key("corde_treuil", "scale", T_UNHOOK1 + 0.2, (1, 1, 1))
    a.key("corde_treuil", "rotation", RL, (0, 0, 0))
    a.key("corde_treuil", "scale", RL, (1, 1, 1))
    # boulet : cache (pose finale de tir) puis pose dans la fronde au repos (echelle 0 -> 1 autour de T_BALL)
    tir = next(x for x in m.anims if x.name == "tir")
    p_end = tir.tracks["projectile"]["position"][-1][1]
    r_end = tir.tracks["projectile"]["rotation"][-1][1]
    for t in (0.0, T_BALL - 0.12):
        a.key("projectile", "position", t, p_end)
        a.key("projectile", "rotation", t, r_end)
    for t in (T_BALL - 0.11, RL):
        a.key("projectile", "position", t, (0, 0, 0))
        a.key("projectile", "rotation", t, (0, 0, 0))
    for t, sc in ((0.0, 0.0), (T_BALL - 0.1, 0.0), (T_BALL + 0.1, 1.0), (RL, 1.0)):
        a.key("projectile", "scale", t, (sc, sc, sc))
    return a


FRAMES = {"tir": [0.0, 0.55, 0.75, 0.85, 1.05, 1.6, 3.5], "retour": [0.0, 0.9, 1.8, 2.7, 3.5, 4.0],
          "rechargement": [0.0, 0.6, 1.2, 2.5, 3.7, 5.0, 6.0, 6.5, 8.0]}


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.VARIANTS, yaw=66, pitch=14, max_cubes=600,
                     anim_frames=FRAMES)


if __name__ == "__main__":
    main()
