"""Architecture commune des caravanes 1 a 5 (1.42.0, equipe C) : train de roulement, chassis, caisse a panneaux, toit
arrondi, fronton, porche et banquette du conducteur, habitacle a quatre places, lanternes, medaillons de
flanc, rideaux, caissons de bas de caisse, galerie de toit, brancards (1.44.0 : ni marches, ni escaliers, ni coffres,
ni bannieres ou fanions). Chaque generateur (generate_caravane_<id>.py) appelle
build(tid, opts, decor) puis ajoute son decor de theme (bagages du toit, vegetation, cristaux, mecanique...).

Mesures (blocs, repere du brief : +z avant, +x flanc gauche = flanc montre par les references, y = 0 au sol) :
  caisse 2.0 de large (parois), 3.5 de long (z -2.05 -> 1.45), plancher a 1.07, haut des parois a 2.76 ;
  porche + banquette jusqu'a z = 2.22 ; toit de toile en arc (rayon 1.296, faite a 3.38, rives a +-1.18 / 2.62)
  de z -2.28 a 2.36 (le fronton couvre le porche) ; roues arriere 1.40 (moyeux a z -1.30), avant 1.11 (z 0.85),
  voie 2.28 (x +-1.14) ; brancards de 3 blocs depuis le point d'attelage (0, 0.66, 1.55) ; cheval au repos a z 4.0.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravlib as cl  # noqa: E402

P = cl.P
Y_FLOOR = 1.07
Y_SLAB0 = 0.97
Y_SILL0 = 0.83
Y_EAVE = 2.76
HW = 1.0
WT = 0.1
Z_FRONT = 1.45
Z_REAR = -2.05
Z_PORCH = 2.22
ROOF_RIDGE, ROOF_EX, ROOF_EY = 3.12, 1.18, 2.74
RC = (ROOF_EX ** 2 + (ROOF_RIDGE - ROOF_EY) ** 2) / (2 * (ROOF_RIDGE - ROOF_EY))
YC = ROOF_RIDGE - RC
A_EDGE = math.degrees(math.asin(ROOF_EX / RC))
CT = 0.06
Z_ROOF0, Z_ROOF1 = -2.28, 2.36
XW = 1.27
XW_F = 1.19                               # voie avant un peu plus large (la roue avant depasse le plancher)
ZR, ZF = -1.30, 0.85
R_RIM_R, N_RIM_R, PH_R = 0.628, 14, 270.0 % (360.0 / 14)
R_RIM_F, N_RIM_F, PH_F = 0.482, 12, 0.0
HUB_R = cl.wheel_reach(R_RIM_R, 0.11, N_RIM_R, PH_R) + 0.002
HUB_F = cl.wheel_reach(R_RIM_F, 0.11, N_RIM_F, PH_F) + 0.002
HITCH = (0.0, 0.66, 1.55)
SHAFT_LEN = 2.2                           # (echelle de construction ; x S a l'export)
FRONT_POT = (0.30, 0.16)                  # potences des lanternes avant (longueur, hauteur de la jambe)
LISOIR_FER = (0.60, 0.04)                 # fers du lisoir avant (x, descente sous le moyeu : dans l'essieu)
CAISSON_SC = (0.70, 0.52, -1.10)          # caisson sous la caisse (x0, y0, z0)
S = 1.25                                  # echelle d'export : caisse ~2.5 x 4.4, roues ~1.7 / 1.35 de diametre
HORSE = (0.0, 0.0, 4.2)                   # position du cheval dans le repere FINAL (le cheval n'est pas mis a l'echelle)
KINGPIN = (0.0, 0.76, ZF)
CAISSE_PIVOT = (0.0, 1.0, -0.3)
ROOF_TOP = ROOF_RIDGE                     # dessus de la toile au faite
RACK_Y = ROOF_RIDGE + 0.06                # dessus de la galerie de toit
# 1.43.0 : porte arriere animee et habitacle amenage
LINING = "lambris"                        # doublage des faces interieures des parois
LIN = 0.032                               # 1.45.0 : epaisseur du doublage interieur (lit_doublage_*, groupe interieur)
XL = HW - WT + LIN                        # face interieure (cachee) des parois laterales amincies
DOOR_OPEN = (0.31, 2.34)                  # embrasure de la porte arriere (demi-largeur, haut)
DOOR_LEAF = (-0.255, 0.255, 1.13, 2.28, Z_REAR - 0.025, Z_REAR + 0.02)   # battant (x0, x1, y0, y1, z0, z1)
DOOR_HINGE = (0.30, Z_REAR - 0.11)        # axe des gonds (x, z) : cote +x, hors de la paroi (ouverture vers l'arriere)
DOOR_ANGLE = -100.0                       # rotation Y du battant ouvert (convention Blockbench : vers l'arriere)
DOOR_BANDS = (1.335, 2.075)               # hauteurs des pentures (alignees sur celles peintes sur la porte)
DOOR_LANTERN_X = -0.50                    # lanterne de porte cote gache, hors du debattement du battant


def roof_y(x, inner=False):
    """Hauteur de la toile (surface exterieure, ou interieure) a l'abscisse x."""
    r = RC - (CT if inner else 0.0)
    return YC + math.sqrt(max(0.0, r * r - x * x))


def pivots():
    """Pivots attendus des os du contrat (audit), dans le repere final (x S)."""
    p = {
        "train_avant": KINGPIN,
        "roue_av_g": (XW_F, HUB_F, ZF), "roue_av_d": (-XW_F, HUB_F, ZF),
        "roue_ar_g": (XW, HUB_R, ZR), "roue_ar_d": (-XW, HUB_R, ZR),
        "brancards": HITCH, "caisse": CAISSE_PIVOT, cl.INTERIOR: CAISSE_PIVOT,
    }
    return {k: tuple(c * S for c in v) for k, v in p.items()}


# ---------------------------------------------------------------- train de roulement
def running_gear(m):
    root = m.root
    tr = m.bone("train_avant", root, pivot=KINGPIN)
    # essieu avant (entre les moyeux), sellette (plateau tournant), lisoir
    m.box(tr, "essieu_av", -XW_F + 0.15, HUB_F - 0.055, ZF - 0.06, XW_F - 0.15, HUB_F + 0.055, ZF + 0.06,
          {"all": "dbeam_h", "+x": "iron", "-x": "iron"})
    m.box(tr, "lisoir_av", -0.78, HUB_F + 0.035, ZF - 0.08, 0.78, 0.79, ZF + 0.08, {"all": "dbeam_h", "+x": "end", "-x": "end"})
    for s in (1, -1):
        m.box(tr, "lisoir_fer_%d" % (s > 0), s * LISOIR_FER[0] - 0.04, HUB_F - LISOIR_FER[1], ZF - 0.11,
              s * LISOIR_FER[0] + 0.04, 0.72,
              ZF + 0.11, "iron")
    # plateau tournant : deux carres de fer (0 et 45 deg) a des hauteurs decalees
    m.rbox(tr, "sellette", (0, 0.71, ZF), (0.5, 0.06, 0.5), "iron", cl._ry(45.0))
    for s, nm in ((1, "roue_av_g"), (-1, "roue_av_d")):
        cl.wheel(m, tr, nm, (s * XW_F, HUB_F, ZF), R_RIM_F, rim=0.11, th=0.19, n_rim=N_RIM_F, spokes=10, hub_r=0.19, spoke_w=0.08,
                 hub_len=0.26, phase=PH_F, outward=s)
    # essieu arriere et ressorts a lames (fixes)
    ess = m.bone("essieu_ar", root, pivot=(0, HUB_R, ZR))
    m.box(ess, "essieu_ar", -XW + 0.12, HUB_R - 0.06, ZR - 0.065, XW - 0.12, HUB_R + 0.05, ZR + 0.065,
          {"all": "dbeam_h", "+x": "iron", "-x": "iron"})
    for s in (1, -1):
        x = s * 0.58
        for k, (L, y0, y1) in enumerate(((0.95, HUB_R + 0.03, HUB_R + 0.07), (0.7, HUB_R + 0.07, HUB_R + 0.105),
                                         (0.45, HUB_R + 0.105, Y_SILL0 + 0.02))):
            m.box(ess, "ressort_%d_%d" % (s > 0, k), x - 0.05, y0, ZR - L / 2, x + 0.05, y1, ZR + L / 2, "iron")
        for e in (-1, 1):
            m.box(ess, "jumelle_%d_%d" % (s > 0, e > 0), x - 0.03, HUB_R + 0.0, ZR + e * 0.475 - 0.03, x + 0.03,
                  Y_SILL0 + 0.02, ZR + e * 0.475 + 0.03, "iron")
    for s, nm in ((1, "roue_ar_g"), (-1, "roue_ar_d")):
        cl.wheel(m, root, nm, (s * XW, HUB_R, ZR), R_RIM_R, rim=0.11, th=0.19, n_rim=N_RIM_R, spokes=12, hub_r=0.23, spoke_w=0.08,
                 hub_len=0.3, phase=PH_R, outward=s)
    m.info["wheels"] = {"front_radius": round(HUB_F, 3), "rear_radius": round(HUB_R, 3)}


# ---------------------------------------------------------------- brancards
def shafts(m):
    b = m.bone("brancards", m.root, pivot=HITCH)
    hx, hy, hz = HITCH
    tips = []
    for s in (1, -1):
        a = np.array([s * 0.42, hy, hz + 0.05])
        tip = np.array([s * (0.42 + 0.2 * SHAFT_LEN / 3.0), hy + 0.193 * SHAFT_LEN, hz + SHAFT_LEN])
        tips.append(tip)
        m.seg(b, "limon_%d" % (s > 0), a, tip, 0.13, 0.12, "beam", up=(0, 1, 0))
        d = (tip - a) / np.linalg.norm(tip - a)
        for k, t in enumerate((0.36 / SHAFT_LEN, 0.55, 0.9)):
            p = a + (tip - a) * t
            m.seg(b, "limon_fer_%d_%d" % (s > 0, k), p - d * 0.03, p + d * 0.03, 0.165, 0.155, "iron", up=(0, 1, 0))
        # crochet de trait et anneau de bout (attaches avant)
        ring = a + (tip - a) * 0.86
        m.cbox(b, "crochet_%d" % (s > 0), ring + np.array([s * 0.09, 0.0, 0]), (0.08, 0.05, 0.07), "iron")
        m.cbox(b, "crochet_bout_%d" % (s > 0), ring + np.array([s * 0.09, -0.04, 0]), (0.03, 0.1, 0.03), "iron")
    # palonnier (traverse entre les limons) et charniere au point d'attelage
    z1 = hz + 0.42
    t = (z1 - hz - 0.05) / SHAFT_LEN
    y1 = hy + 0.193 * SHAFT_LEN * t
    x1 = 0.42 + 0.2 * SHAFT_LEN / 3.0 * t
    m.box(b, "palonnier", -x1 + 0.02, y1 - 0.055, z1 - 0.055, x1 - 0.02, y1 + 0.055, z1 + 0.055,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(b, "palonnier_fer", -0.12, y1 - 0.075, z1 - 0.075, 0.12, y1 + 0.075, z1 + 0.075, "iron")
    m.box(b, "charniere", -0.5, hy - 0.04, hz - 0.04, 0.5, hy + 0.04, hz + 0.04, "iron")
    for s in (1, -1):
        m.box(b, "charniere_patte_%d" % (s > 0), s * 0.42 - 0.06, hy - 0.08, hz - 0.08, s * 0.42 + 0.06, hy + 0.08,
              hz + 0.14, "iron")
    m.info["hitch"] = list(HITCH)
    m.info["shaft_length"] = SHAFT_LEN
    m.info["tips"] = [t.tolist() for t in tips]


# ---------------------------------------------------------------- chassis et plancher
def chassis(m, cs):
    for s in (1, -1):
        m.box(cs, "longeron_%d" % (s > 0), s * 0.58 - 0.07, Y_SILL0, Z_REAR - 0.06, s * 0.58 + 0.07, Y_SLAB0 + 0.02,
              Z_PORCH - 0.06, {"all": "dbeam_h", "+z": "end", "-z": "end"})
        # butee des brancards sous le bout du longeron (ferme le coin entre limon et longeron)
        m.box(cs, "butee_brancard_%d" % (s > 0), s * 0.58 - 0.045, 0.76, 1.90, s * 0.58 + 0.045, 0.88, Z_PORCH - 0.08,
              {"all": "dbeam_v", "-y": "end"})
    for k, z in enumerate((-1.9, -1.0, -0.2, 0.55, 1.35, 2.05)):
        m.box(cs, "traverse_%d" % k, -0.92, Y_SILL0 + 0.03, z - 0.06, 0.92, Y_SLAB0, z + 0.06,
              {"all": "dbeam_h", "+x": "end", "-x": "end"})
    m.box(cs, "plancher", -HW, Y_SLAB0, Z_REAR - 0.05, HW, Y_FLOOR, Z_PORCH, "dplanks")
    # caisson de planches sous la caisse, entre deux traverses (masque le jour sous le plancher)
    m.box(cs, "caisson_sous_caisse", CAISSON_SC[0], CAISSON_SC[1], CAISSON_SC[2], HW - 0.06, Y_SLAB0 + 0.025, -0.32,
          "dplanks")
    # lisoir de caisse au-dessus du plateau tournant
    m.box(cs, "lisoir_caisse", -0.7, 0.77, ZF - 0.1, 0.7, Y_SILL0 + 0.05, ZF + 0.1, {"all": "dbeam_h", "+x": "end", "-x": "end"})
    # bordure du plancher (ceinture basse) : x de HW - 0.04 a HW + 0.02
    for s in (1, -1):
        xa, xb = (HW - 0.04, HW + 0.02) if s > 0 else (-HW - 0.02, -HW + 0.04)
        m.box(cs, "ceinture_%d" % (s > 0), xa, Y_SLAB0 - 0.04, Z_REAR - 0.075, xb, Y_FLOOR + 0.04, Z_PORCH + 0.03,
              {"all": "beam_h", "+z": "end", "-z": "end", "+x": "beam_bas", "-x": "beam_bas"})
    m.box(cs, "ceinture_av", -HW - 0.115, Y_SLAB0 - 0.06, Z_PORCH - 0.02, HW + 0.115, Y_FLOOR + 0.02, Z_PORCH + 0.05,
          {"all": "beam_h", "+x": "end", "-x": "end", "+z": "beam_bas", "-z": "beam_bas"})
    m.box(cs, "ceinture_ar", -HW - 0.115, Y_SLAB0 - 0.06, Z_REAR - 0.10, HW + 0.115, Y_FLOOR + 0.02, Z_REAR - 0.03,
          {"all": "beam_h", "+x": "end", "-x": "end", "+z": "beam_bas", "-z": "beam_bas"})


# ---------------------------------------------------------------- parois
def lining(m, name, x0, y0, z0, x1, y1, z1, face):
    """Doublage interieur (1.45.0) : plaque du groupe interieur (element lit_* : eclaire par la lanterne) contre la
    paroi exterieure amincie d'autant ; seule sa face `face` (tuile lambris, memes UV que l'ancienne face interieure
    de la paroi : UV alignees sur le monde) se voit ; la face opposee, collee a la paroi, est declaree cachee (comme
    la face interieure de la paroi). Pas de doublage dans le niveau de detail (paroi pleine)."""
    b = m.box(m.ci, name, x0, y0, z0, x1, y1, z1, {"all": "planks_v", face: LINING})
    b.hide = {("+" if face[0] == "-" else "-") + face[1]}
    return b


# Couches en saillie de la face exterieure d'une paroi (recul, saillie) : deux faces paralleles qui se recouvrent
# sont toujours a 0.02 au moins l'une de l'autre (audit : 1/64).
L_PANE = (-0.02, 0.02)
L_MEN_V = (-0.04, 0.06)
L_MEN_H = (-0.06, 0.04)
L_FRAME = (-0.08, 0.08)
L_SILL = (-0.04, 0.11)
L_POST = (-0.06, 0.06)
L_COLLAR = (-0.04, 0.08)
L_LISSE_B = (-0.02, 0.04)
L_LISSE_M = (-0.02, 0.03)
L_CORNICHE = (-0.02, 0.035)
L_EQUERRE = (-0.02, 0.10)


def side_wall(m, cs, s, opts):
    """Paroi laterale du cote s (+1 = flanc +x) : panneau peint, poteaux, lisses, fenetres, ferrures."""
    x0, x1 = (HW - WT, HW) if s > 0 else (-HW, -HW + WT)
    xo = s * HW                           # face exterieure
    sd = "g" if s > 0 else "d"
    pm = opts.get("panel", "paint_v")
    inner = "-x" if s > 0 else "+x"
    mat = {"all": "planks_v", ("+x" if s > 0 else "-x"): pm, inner: LINING}
    if cl.LOD:
        m.box(cs, "paroi_%s" % sd, x0, Y_FLOOR, Z_REAR + 0.1, x1, Y_EAVE, Z_FRONT - 0.1, mat)
    else:
        # 1.45.0 : paroi amincie cote interieur (sa face interieure, cachee par le doublage, est retiree) et prolongee
        # jusqu'aux parois avant et arriere amincies elles aussi ; doublage du groupe interieur contre elle
        xa, xb = (XL, x1) if s > 0 else (x0, -XL)
        m.box(cs, "paroi_%s" % sd, xa, Y_FLOOR, Z_REAR + 0.1 - LIN, xb, Y_EAVE, Z_FRONT - 0.1 + LIN, mat).hide = {inner}
        xa, xb = (x0, XL) if s > 0 else (-XL, x1)
        lining(m, "doublage_%s" % sd, xa, Y_FLOOR, Z_REAR + 0.1, xb, Y_EAVE, Z_FRONT - 0.1, inner)

    def out(layer):
        a, b = layer
        return (xo + s * a, xo + s * b) if s > 0 else (xo + s * b, xo + s * a)
    # poteaux (ceux des angles depassent les pignons avant / arriere de 0.03)
    posts = opts.get("posts", (Z_FRONT - 0.06, 0.98, 0.08, -0.5, -1.42, Z_REAR + 0.06))
    for k, z in enumerate(posts):
        w = 0.07 if k in (0, len(posts) - 1) else 0.06
        za, zb = z - w, z + w
        if k == 0:
            za, zb = Z_FRONT - 0.13, Z_FRONT + 0.05
        elif k == len(posts) - 1:
            za, zb = Z_REAR - 0.05, Z_REAR + 0.13
        xa, xb = out(L_POST)
        m.box(cs, "poteau_%s%d" % (sd, k), xa, Y_FLOOR - 0.03, za, xb, Y_EAVE - 0.02, zb,
              {"all": "beam_v", "+y": "end", "-y": "end"})
        xa, xb = out(L_COLLAR)
        m.box(cs, "chapiteau_%s%d" % (sd, k), xa, Y_EAVE - 0.2, za - 0.02, xb, Y_EAVE - 0.08, zb + 0.02, "trim")
        m.box(cs, "socle_%s%d" % (sd, k), xa, Y_FLOOR + 0.08, za - 0.02, xb, Y_FLOOR + 0.2, zb + 0.02, "trim")
        if 0 < k < len(posts) - 1 and not cl.LOD:
            # 1.45.0 : corbeau de bois sculpte sous le chapiteau des poteaux intermediaires (silhouette du flanc)
            xa, xb = out((-0.02, 0.10))
            m.box(cs, "corbeau_flanc_%s%d" % (sd, k), xa, Y_EAVE - 0.38, z - 0.04, xb, Y_EAVE - 0.2, z + 0.04,
                  {"all": "beam_v", "+y": "end", "-y": "end"})
    # lisses haute (corniche) et basse : depassent les poteaux d'angle de 0.02 (la corniche file a l'arriere jusque sous
    # l'arc de la toile : pas de jour entre corniche, arc et potence vus de flanc)
    xa, xb = out(L_CORNICHE)
    m.box(cs, "corniche_%s" % sd, xa, Y_EAVE - 0.14, Z_REAR - 0.15, xb, Y_EAVE + 0.02, Z_FRONT + 0.09,
          {"all": "beam_h", "+z": "end", "-z": "end"})
    xa, xb = out(L_LISSE_B)
    m.box(cs, "lisse_basse_%s" % sd, xa, Y_FLOOR + 0.06, Z_REAR - 0.09, xb, Y_FLOOR + 0.17, Z_FRONT + 0.09,
          {"all": "beam_h", "+z": "end", "-z": "end", "+x": "beam_bas", "-x": "beam_bas"})
    # fenetres : (z0, z1, y0, y1)
    for k, (z0, z1, y0, y1) in enumerate(opts.get("windows", ((0.24, 0.82, 1.72, 2.42), (-1.82, -1.58, 1.92, 2.34)))):
        if cl.LOD:
            # niveau de detail (1.45.0) : vitre (+0.04/+0.08, au nu du cadre du modele complet : meme silhouette)
            # devant un seul cadre (-0.08/+0.02), appui
            xa, xb = out((0.04, 0.08))
            m.box(cs, "glow_fenetre_%s%d" % (sd, k), xa, y0, z0, xb, y1, z1, "glow_window")
            xa, xb = out((-0.08, 0.02))
            m.box(cs, "cadre_%s%d" % (sd, k), xa, y0 - 0.06, z0 - 0.06, xb, y1 + 0.07, z1 + 0.06,
                  {"all": "beam_h", "+z": "end", "-z": "end"})
            xa, xb = out(L_SILL)
            m.box(cs, "appui_%s%d" % (sd, k), xa, y0 - 0.12, z0 - 0.08, xb, y0 - 0.04, z1 + 0.08,
                  {"all": "beam_h", "+z": "end", "-z": "end"})
            continue
        xa, xb = out(L_PANE)
        m.box(cs, "glow_fenetre_%s%d" % (sd, k), xa, y0, z0, xb, y1, z1, "glow_window")
        xa, xb = out(L_FRAME)
        m.box(cs, "cadre_h_%s%d" % (sd, k), xa, y1, z0 - 0.06, xb, y1 + 0.07, z1 + 0.06, {"all": "beam_h", "+z": "end", "-z": "end"})
        m.box(cs, "cadre_b_%s%d" % (sd, k), xa, y0 - 0.06, z0 - 0.06, xb, y0, z1 + 0.06, {"all": "beam_h", "+z": "end", "-z": "end"})
        for e, zz in ((0, z0 - 0.03), (1, z1 + 0.03)):
            m.box(cs, "cadre_v_%s%d%d" % (sd, k, e), xa, y0, zz - 0.03, xb, y1, zz + 0.03, {"all": "beam_v", "+y": "end", "-y": "end"})
        zm, ym = (z0 + z1) / 2, (y0 + y1) / 2
        xa, xb = out(L_MEN_V)
        m.box(cs, "meneau_v_%s%d" % (sd, k), xa, y0, zm - 0.02, xb, y1, zm + 0.02, "dbeam_v")
        xa, xb = out(L_MEN_H)
        m.box(cs, "meneau_h_%s%d" % (sd, k), xa, ym - 0.02, z0, xb, ym + 0.02, z1, "dbeam_h")
        xa, xb = out(L_SILL)
        m.box(cs, "appui_%s%d" % (sd, k), xa, y0 - 0.12, z0 - 0.08, xb, y0 - 0.04, z1 + 0.08,
              {"all": "beam_h", "+z": "end", "-z": "end"})
    # lisse mediane entre les poteaux (sous les fenetres)
    xa, xb = out(L_LISSE_M)
    m.box(cs, "lisse_mediane_%s" % sd, xa, 1.56, Z_REAR + 0.1, xb, 1.62, Z_FRONT - 0.1, {"all": "beam_h", "+z": "end", "-z": "end"})
    # caissons encadres (image etiree panel_*) entre poteaux et lisses : bas partout, haut dans les travees sans
    # fenetre ; a 0.02 des poteaux / socles / lisses, epaisseur 0.98 .. 1.02 (dans la paroi de 0.02)
    xa, xb = out((-0.02, 0.02))
    wins = opts.get("windows", ((0.24, 0.82, 1.72, 2.42), (-1.82, -1.58, 1.92, 2.34)))
    half = [0.07 if k in (0, len(posts) - 1) else 0.06 for k in range(len(posts))]
    edges = [(Z_FRONT - 0.13 - 0.02, Z_FRONT + 0.05)] + [(z - w - 0.02, z + w + 0.02) for z, w in
                                                         zip(posts[1:-1], half[1:-1])] + [(Z_REAR - 0.05, Z_REAR + 0.13 + 0.02)]
    for k in range(len(posts) - 1):
        za, zb = edges[k + 1][1] + 0.02, edges[k][0] - 0.02
        if k == 0:
            zb = min(zb, Z_FRONT - 0.17)                  # equerres avant
        if k == len(posts) - 2:
            za = max(za, Z_REAR + 0.17)                   # equerres arriere
        face = "+x" if s > 0 else "-x"
        m.box(cs, "caisson_bas_%s%d" % (sd, k), xa, Y_FLOOR + 0.19, za, xb, 1.54, zb, {"all": pm, face: "panel_low"})
        if opts.get("runes"):
            # runes lumineuses incrustees en relief sur le caisson (0.025 en saillie)
            xr0, xr1 = out((-0.04, 0.045))
            nr = int((zb - za) / 0.22)
            for e in range(nr):
                zc = za + (zb - za) * (e + 0.5) / nr
                m.box(cs, "glow_rune_%s%d%d" % (sd, k, e), xr0, 1.39, zc - 0.045, xr1, 1.48, zc + 0.045, "glow_rune")
        if not any(w0 < zb and w1 > za for (w0, w1, _, _) in wins) and k not in opts.get("no_upper_panel", ()):
            m.box(cs, "caisson_haut_%s%d" % (sd, k), xa, 1.64, za, xb, Y_EAVE - 0.16, zb, {"all": pm, face: "panel_up"})
    # ferrures d'angle (equerres du theme)
    for k, (za, zb) in enumerate(((Z_FRONT - 0.15, Z_FRONT + 0.07), (Z_REAR - 0.03, Z_REAR + 0.15))):
        for e, y in enumerate((Y_FLOOR + 0.32, Y_EAVE - 0.44)):
            xa, xb = out(L_EQUERRE)
            m.box(cs, "equerre_%s%d%d" % (sd, k, e), xa, y, za, xb, y + 0.14, zb, "trim")


def front_wall(m, cs, opts):
    z0, z1 = Z_FRONT - WT, Z_FRONT
    pm = opts.get("panel_front", "paint_v")
    mat = {"all": "planks_v", "+z": pm, "-z": LINING}
    if cl.LOD:
        m.box(cs, "paroi_av", -HW, Y_FLOOR, z0, HW, Y_EAVE, z1, mat)
    else:
        m.box(cs, "paroi_av", -HW, Y_FLOOR, z0 + LIN, HW, Y_EAVE, z1, mat).hide = {"-z"}   # 1.45.0 : amincie, doublee
        lining(m, "doublage_av", -XL, Y_FLOOR, z0, XL, Y_EAVE, z0 + LIN, "-z")
    # porte et son cadre (couches : porte -0.02/+0.025, chambranles -0.04/+0.06, linteau -0.06/+0.08)
    m.box(cs, "porte_av", -0.3, Y_FLOOR, z1 - 0.02, 0.3, 2.42, z1 + 0.025, {"all": "planks_v", "+z": "door"})
    for s in (1, -1):
        m.box(cs, "chambranle_av_%d" % (s > 0), s * 0.34 - 0.045, Y_FLOOR - 0.02, z1 - 0.04, s * 0.34 + 0.045, 2.5, z1 + 0.06,
              {"all": "beam_v", "+y": "end", "-y": "end"})
    m.box(cs, "linteau_av", -0.42, 2.42, z1 - 0.06, 0.42, 2.53, z1 + 0.08, {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(cs, "linteau_av_or", -0.18, 2.44, z1 + 0.05, 0.18, 2.51, z1 + 0.10, "trim")
    gable(m, cs, z0, z1, "av", pm)


def rear_wall(m, cs, opts):
    """Paroi arriere percee de la porte (1.43.0) : trois pans autour de l'embrasure, chambranles et linteau qui
    traversent la paroi (et depassent a l'interieur), seuil, battant anime (os porte) et ses gonds fixes."""
    z0, z1 = Z_REAR, Z_REAR + WT
    pm = opts.get("panel_rear", "paint_v")
    mat = {"all": "planks_v", "-z": pm, "+z": LINING}
    xo, yo = DOOR_OPEN
    # pans lateraux sur toute la hauteur, pan central au-dessus de l'embrasure (son dessous est noye dans le linteau) :
    # les faces internes sont toutes cachees (aucune face coplanaire avec les cadres des fenetres)
    zi = z1 if cl.LOD else z1 - LIN       # 1.45.0 : pans amincis cote interieur (doublage du groupe interieur)
    pans = [m.box(cs, "paroi_ar", -xo, yo, z0, xo, Y_EAVE, zi, mat),
            m.box(cs, "paroi_ar_g", xo, Y_FLOOR, z0, HW, Y_EAVE, zi, mat),
            m.box(cs, "paroi_ar_d", -HW, Y_FLOOR, z0, -xo, Y_EAVE, zi, mat)]
    if not cl.LOD:
        for b in pans:
            b.hide = {"+z"}
        lining(m, "doublage_ar", -xo, yo, zi, xo, Y_EAVE, z1, "+z")
        lining(m, "doublage_ar_g", xo, Y_FLOOR, zi, XL, Y_EAVE, z1, "+z")
        lining(m, "doublage_ar_d", -XL, Y_FLOOR, zi, -xo, Y_EAVE, z1, "+z")
    for s in (1, -1):
        m.box(cs, "chambranle_ar_%d" % (s > 0), s * 0.32 - 0.045, Y_FLOOR - 0.02, z0 - 0.06, s * 0.32 + 0.045, 2.38,
              Z_REAR + 0.13, {"all": "beam_v", "+y": "end", "-y": "end"})
    m.box(cs, "linteau_ar", -0.4, 2.3, z0 - 0.08, 0.4, 2.41, Z_REAR + 0.15, {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(cs, "seuil_ar", -0.33, Y_FLOOR - 0.04, z0 - 0.08, 0.33, DOOR_LEAF[2] - 0.02, Z_REAR + 0.15,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    rear_door(m, cs, opts)
    # petites fenetres de part et d'autre de la porte (vitre -0.02/+0.02, cadre -0.08/+0.08, meneau -0.04/+0.06)
    for s in (1, -1):
        xc = s * 0.66
        if cl.LOD:
            # niveau de detail (1.45.0) : vitre devant un seul cadre
            m.box(cs, "glow_fenetre_ar_%d" % (s > 0), xc - 0.15, 1.85, z0 - 0.06, xc + 0.15, 2.28, z0 - 0.02,
                  "glow_window")
            m.box(cs, "cadre_ar_%d" % (s > 0), xc - 0.2, 1.79, z0 - 0.04, xc + 0.2, 2.34, z0 + 0.08,
                  {"all": "beam_h", "+x": "end", "-x": "end"})
            continue
        m.box(cs, "glow_fenetre_ar_%d" % (s > 0), xc - 0.15, 1.85, z0 - 0.02, xc + 0.15, 2.28, z0 + 0.02, "glow_window")
        m.box(cs, "cadre_ar_h_%d" % (s > 0), xc - 0.2, 2.28, z0 - 0.08, xc + 0.2, 2.34, z0 + 0.08, {"all": "beam_h", "+x": "end", "-x": "end"})
        m.box(cs, "cadre_ar_b_%d" % (s > 0), xc - 0.2, 1.79, z0 - 0.08, xc + 0.2, 1.85, z0 + 0.08, {"all": "beam_h", "+x": "end", "-x": "end"})
        for e in (-1, 1):
            m.box(cs, "cadre_ar_v_%d%d" % (s > 0, e > 0), xc + e * 0.175 - 0.025, 1.85, z0 - 0.08, xc + e * 0.175 + 0.025,
                  2.28, z0 + 0.08, {"all": "beam_v", "+y": "end", "-y": "end"})
        m.box(cs, "meneau_ar_%d" % (s > 0), xc - 0.018, 1.85, z0 - 0.06, xc + 0.018, 2.28, z0 + 0.04, "dbeam_v")
    gable(m, cs, z0, z1, "ar", pm)


def rear_door(m, cs, opts):
    """Battant de la porte arriere (os porte, enfant de caisse, pivot sur l'axe des gonds, ferme au repos) : planches
    peintes (door) dehors, emboiture a trois traverses dedans, deux pentures du theme qui rejoignent les noeuds des
    gonds (hors du plan de la paroi : le battant s'ouvre vers l'arriere sans toucher les chambranles), poignee,
    medaillon, tirette interieure. Les gonds fixes (mamelons et pattes scellees dans le chambranle) restent dans la
    caisse. Ouverture : rotation Y de DOOR_ANGLE (descripteur doors)."""
    x0, x1, y0, y1, z0, z1 = DOOR_LEAF
    hx, hz = DOOR_HINGE
    met = opts.get("door_metal", "trim")
    d = m.bone("porte", cs, pivot=(hx, (y0 + y1) / 2, hz))
    m.box(d, "porte_battant", x0, y0, z0, x1, y1, z1, {"all": "planks_v", "-z": "door"},
          flip=opts.get("door_flip", False))
    for k, yc in enumerate(DOOR_BANDS):
        m.box(d, "porte_penture_%d" % k, -0.12, yc - 0.03, z0 - 0.02, 0.20, yc + 0.03, z0 + 0.02, met)
        m.rbox(d, "porte_penture_bout_%d" % k, (-0.12, yc, z0 - 0.005), (0.07, 0.07, 0.04), met, cl._rz(45))
        m.seg(d, "porte_penture_bras_%d" % k, (0.21, yc, z0 - 0.01), (hx, yc, hz), 0.05, 0.025, met)
        m.cbox(d, "porte_noeud_%d" % k, (hx, yc, hz), (0.05, 0.14, 0.05), met)
        # gond fixe : mamelon dans l'axe (au-dessus du noeud du haut, sous celui du bas) et patte dans le chambranle
        yp = yc + (0.13 if k else -0.13)
        m.rbox(cs, "gond_mamelon_%d" % k, (hx, yp, hz), (0.05, 0.08, 0.05), "iron", cl._ry(30))
        m.seg(cs, "gond_patte_%d" % k, (hx, yp, hz), (hx + 0.035, yp, Z_REAR - 0.04), 0.032, 0.04, "iron")
    m.box(d, "porte_poignee_platine", -0.235, 1.62, z0 - 0.02, -0.165, 1.80, z0 + 0.02, met)
    m.box(d, "porte_poignee", -0.21, 1.65, z0 - 0.055, -0.19, 1.77, z0 - 0.01, "iron")
    m.box(d, "porte_medaillon", -0.06, 1.85, z0 - 0.03, 0.06, 1.97, z0 + 0.02, {"all": met, "-z": "medallion"})
    for k, yc in enumerate((y0 + 0.11, (y0 + y1) / 2, y1 - 0.11)):
        m.box(d, "porte_traverse_%d" % k, x0 + 0.02, yc - 0.045, z1 - 0.01, x1 - 0.02, yc + 0.045, z1 + 0.04,
              {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(d, "porte_tirette", -0.215, 1.80, z1 - 0.01, -0.185, 1.92, z1 + 0.045, "iron")
    m.info["doors"] = [{"bone": "porte", "axis": "y", "angle": DOOR_ANGLE}]


def gable(m, cs, z0, z1, tag, pm):
    """Pignon sous la toile : colonnes de planches dont le haut suit l'arc interieur de la toile."""
    n = 16
    face = "+z" if tag == "av" else "-z"
    cols = [(-HW + 2 * HW * i / n, -HW + 2 * HW * (i + 1) / n) for i in range(n)]
    if cl.LOD:
        # niveau de detail (1.45.0) : colonnes de largeur variable, larges au faite (toile presque plate), etroites
        # pres des rives ; la toile ne descend pas plus vite sur une colonne que sur celle du bord du modele complet
        dmax = roof_y(HW - 2 * HW / n, inner=True) - roof_y(HW, inner=True)
        edges = [0.0]
        while edges[-1] < HW - 1e-9:
            x0 = edges[-1]
            x1 = min(HW, x0 + 0.02)
            while x1 < HW and roof_y(x0, inner=True) - roof_y(min(HW, x1 + 0.02), inner=True) <= dmax:
                x1 = min(HW, x1 + 0.02)
            edges.append(x1)
        half = [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]
        cols = [(-b, -a) for a, b in reversed(half[1:])] + [(-half[0][1], half[0][1])] + list(half[1:])
    for i, (xa, xb) in enumerate(cols):
        xe = max(abs(xa), abs(xb))
        # (niveau de detail : la toile a larges lattes s'ecarte de l'arc de 0.025 aux joints, le pignon monte plus)
        top = roof_y(xe, inner=True) + (0.045 if cl.LOD else 0.025)
        if top <= Y_EAVE + 0.02:
            continue
        xa, xb = max(xa, -HW + 0.04), min(xb, HW - 0.04)
        m.box(cs, "pignon_%s%d" % (tag, i), xa, Y_EAVE - 0.04, z0 + 0.02, xb, top, z1 - 0.02,
              {"all": "planks_v", face: pm})


# ---------------------------------------------------------------- toit
def roof(m, cs, opts):
    """Toile (ou tole) en arc : lattes tournees (une par pas d'angle, une par travee), sangles, ourlets festonnes
    (os tissu_g / tissu_d), arc du fronton (avant) et arc arriere, medaillon. L'arc, son galon et les sangles sont
    dans le repere de leur latte (faces cachees retirees, ecarts geres par le resolveur) ; niveaux z en echelle de
    1/50 de bloc entre troncons voisins (jamais deux faces paralleles a moins de 1/64)."""
    n = opts.get("slats", 12)
    if cl.LOD:
        n = max(4, n // 3)          # niveau de detail (1.45.0) : lattes trois fois plus larges (fleche < 1/2 px)
    metal = opts.get("metal", False)
    bays = opts.get("bays", ((Z_ROOF0, Z_ROOF1, "canvas", "canvas_in"),))
    ct = CT + (0.02 if metal else 0.0)
    straps = opts.get("straps", (1.2, 0.0, -1.15))
    strap_mat = opts.get("strap", "leather")
    arch_mat = opts.get("arch", "beam_h")
    arch_face = opts.get("arch_face", "trim")
    dA = 2 * A_EDGE / n
    frames = []
    for i in range(n):
        a = -A_EDGE + dA * (i + 0.5)                       # angle depuis la verticale (+ vers +x)
        rm = RC - ct / 2
        cx, cy = rm * math.sin(math.radians(a)), YC + rm * math.cos(math.radians(a))
        chord = 2 * RC * math.sin(math.radians(dA / 2)) + 0.03
        frames.append((cl.Frame((cx, cy, 0.0), cl._rz(-a)), cx, cy, chord, a))
    ZA = Z_ROOF1 + 0.035                                    # face avant de l'arc (troncons pairs)
    ZB = Z_ROOF0 - 0.035                                    # face arriere de l'arc arriere (troncons pairs)
    for i, (fr, cx, cy, chord, a) in enumerate(frames):
        for k, (za, zb, top, inn) in enumerate(bays):
            m.fbox(cs, "toile_%d_%d" % (i, k), fr, (cx, cy, (za + zb) / 2), (chord, ct, zb - za),
                   {"all": inn, "+y": top, "-y": inn})
        for k, zs in enumerate(straps):
            wz = 0.15 if i % 2 else 0.11
            m.fbox(cs, "sangle_%d_%d" % (i, k), fr, (cx, cy + ct / 2, zs), (chord + 0.04, 0.05, wz), strap_mat)
            if not metal and i in (0, n - 1):
                # embout dore qui coiffe le bout de la sangle et la rive de la toile (repere de la latte)
                sg = 1 if i == n - 1 else -1
                m.fbox(cs, "embout_sangle_%d_%d" % (i, k), fr, (cx + sg * (chord / 2 - 0.0075), cy + 0.0175, zs),
                       (0.105, 0.135, wz + 0.06), "gold")
        if not metal:
            for k, zs in enumerate(opts.get("ropes", (0.62, -0.6))):
                m.fbox(cs, "corde_toile_%d_%d" % (i, k), fr, (cx, cy + 0.0275, zs + 0.02 * (i % 2)), (chord + 0.05, 0.055, 0.045),
                       "rope_h")
        dz = 0.02 if i % 2 else 0.0
        # arc avant : de r = RC - ct - 0.10 a RC + 0.03 (depasse la toile), z de Z_ROOF1 - 0.15 - dz a ZA + dz
        z0, z1 = Z_ROOF1 - 0.15 - dz, ZA + dz
        yc = cy + (0.03 - 0.10) / 2
        m.fbox(cs, "arc_av%d" % i, fr, (cx, yc, (z0 + z1) / 2), (chord + 0.06, ct + 0.13, z1 - z0), arch_mat)
        # galon : plaques du theme, toutes au meme niveau (elles ne se touchent pas)
        m.fbox(cs, ("glow_arc_galon_%d" if arch_face.startswith("glow") else "arc_galon_%d") % i, fr, (cx, cy - ct / 2 - 0.035, (ZA - 0.025 + ZA + 0.05) / 2),
               (chord - 0.08, 0.05, 0.075), arch_face)
        # arc arriere
        z0, z1 = ZB - dz, Z_ROOF0 + 0.10 + dz
        m.fbox(cs, "arc_ar%d" % i, fr, (cx, yc, (z0 + z1) / 2), (chord + 0.06, ct + 0.13, z1 - z0), arch_mat)
    m.info["roof_frames"] = frames
    m.info["roof_ct"] = ct
    # rives : ourlets festonnes (ou larmier de tole) suspendus aux bords de la toile
    XH = ROOF_EX + 0.055
    for s, sd in ((1, "g"), (-1, "d")):
        x = s * XH
        if metal:
            for k, (za, zb) in enumerate(((Z_ROOF0 + 0.16, -0.2), (-0.2, Z_ROOF1 - 0.22))):
                xl = s * ROOF_EX                # larmier plaque contre le bord de la tole (pas de jour)
                m.box(cs, "larmier_%s%d" % (sd, k), xl - 0.02, ROOF_EY - 0.12, za + 0.02 * k, xl + 0.02, ROOF_EY,
                      zb, {"all": "iron", ("+x" if s > 0 else "-x"): "hem_metal"})
        else:
            tb = m.bone("tissu_%s" % sd, cs, pivot=(x, ROOF_EY, 0.0))
            L = Z_ROOF1 - Z_ROOF0 - 0.04
            m.plane_zy(tb, "ourlet_%s" % sd, Z_ROOF0 + 0.02, ROOF_EY - 5 * P, Z_ROOF1 - 0.02, ROOF_EY + 0.012, x,
                       "cut_hem", sub=(0, 0, L * 16 / 80, 1), flip=(s < 0))
    # pieds des arcs (blocs d'angle sur les poteaux) : niveaux z hors de l'echelle des troncons
    for tag, za, zb in (("av", Z_ROOF1 - 0.19, ZA + 0.085),):
        for s in (1, -1):
            xa, xb = (1.04, 1.21) if s > 0 else (-1.21, -1.04)
            m.box(cs, "arc_pied_%s%d" % (tag, s > 0), xa, ROOF_EY - 0.14, za, xb, ROOF_EY + 0.08, zb,
                  {"all": arch_mat, "-y": "end", "+z" if tag == "av" else "-z": arch_face})
    # medaillon au sommet de l'arc avant
    ym = ROOF_RIDGE - 0.2
    m.rbox(cs, "medaillon_fond_0", (0, ym, ZA + 0.0125), (0.26, 0.26, 0.125), "trim", cl._rz(0))
    m.rbox(cs, "medaillon_fond_1", (0, ym, ZA + 0.0125), (0.24, 0.24, 0.165), "trim", cl._rz(45))
    m.box(cs, "medaillon", -0.11, ym - 0.11, ZA - 0.09, 0.11, ym + 0.11, ZA + 0.115, {"all": "trim", "+z": "medallion"})


# ---------------------------------------------------------------- porche et banquette du conducteur
def porch(m, cs, opts):
    zb0, zb1 = Z_FRONT + 0.08, Z_FRONT + 0.4
    seat = "paint_h" if opts.get("bench_paint", True) else "planks"
    m.box(cs, "banquette", -0.5, Y_FLOOR, zb0, 0.5, 1.45, zb1, {"all": "planks", "+z": seat})
    m.box(cs, "banquette_coussin", -0.47, 1.45, zb0 + 0.02, 0.47, 1.53, zb1 - 0.02, {"all": "cloth", "+y": "cushion"})
    m.box(cs, "banquette_dossier", -0.42, 1.51, zb0 - 0.0, 0.42, 1.86, zb0 + 0.07, {"all": "cloth", "+z": "cushion"})
    for s in (1, -1):
        m.box(cs, "accoudoir_%d" % (s > 0), s * 0.485 - 0.035, Y_FLOOR, zb0 + 0.04, s * 0.485 + 0.035,
              1.72, zb1 + 0.02, {"all": "beam_v", "+y": "end"})
        m.box(cs, "accoudoir_or_%d" % (s > 0), s * 0.53 - 0.04, 1.70, zb1 - 0.06, s * 0.53 + 0.04, 1.78, zb1 + 0.05, "trim")
    # repose-pieds et poteaux d'angle du porche
    m.box(cs, "repose_pieds", -0.62, Y_FLOOR, Z_PORCH - 0.16, 0.62, Y_FLOOR + 0.12, Z_PORCH - 0.04,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    for s in (1, -1):
        x = s * 0.8825
        m.box(cs, "pilier_porche_%d" % (s > 0), x - 0.0575, Y_FLOOR, Z_PORCH - 0.14, x + 0.0575, 1.54, Z_PORCH - 0.04,
              {"all": "beam_v", "+y": "end"})
        m.box(cs, "pilier_pommeau_%d" % (s > 0), x - 0.095, 1.48, Z_PORCH - 0.16, x + 0.095, 1.58, Z_PORCH - 0.02, "trim")
        m.box(cs, "pilier_boule_%d" % (s > 0), x - 0.035, 1.56, Z_PORCH - 0.125, x + 0.035, 1.64, Z_PORCH - 0.055, "trim")
        m.box(cs, "garde_corps_plein_%d" % (s > 0), s * 0.88 - 0.015, Y_FLOOR, Z_FRONT - 0.03, s * 0.88 + 0.015, 1.28,
              Z_PORCH - 0.10, {"all": "planks_v", "+y": "end"})
        m.box(cs, "garde_corps_%d" % (s > 0), s * 0.88 - 0.035, 1.24, Z_FRONT - 0.02, s * 0.88 + 0.035, 1.31,
              Z_PORCH - 0.12,
              {"all": "beam_h", "+z": "end", "-z": "end"})
    m.info["seat0"] = {"pos": [0.0, 1.53, round((zb0 + zb1) / 2, 3)], "yaw": 0}
    m.info["reins"] = [0.0, 1.92, round(zb1 + 0.36, 3)]


# ---------------------------------------------------------------- habitacle
RIBS_Z = (-0.85, 0.12, 1.00)              # arceaux interieurs (z) ; le dernier descend jusqu'au plancher
RIDGE_Y = 2.95                            # dessous de la panne faitiere interieure (crochet de la lanterne)


def interior(m, cs, opts):
    """Habitacle (1.43.0) : banquettes a facade sculptee, coussins et traversins, tapis d'allee, parois doublees (tuile
    lambris : tenture du theme, cimaise, lambris, plinthe), cimaises et corniches en relief, arceaux sous la toile et
    panne faitiere, lanterne au faite, fenetres vues de l'interieur (vitre claire, encadrement, rideaux ou
    lambrequin), etagere au-dessus de la porte arriere, revers de la porte avant. Les places restent celles de 1.42."""
    seats = []
    cush = opts.get("in_cushion", "cushion")
    for s in (1, -1):
        xa, xb = (0.52, HW - WT) if s > 0 else (-HW + WT, -0.52)
        aisle = "-x" if s > 0 else "+x"
        m.box(cs, "banc_%d" % (s > 0), xa, Y_FLOOR, -1.85, xb, 1.44, 0.15, {"all": "planks", aisle: "bench_front"})
        xc = (xa + xb) / 2
        for k, z in enumerate((-1.3, -0.4)):
            m.box(cs, "coussin_%d%d" % (s > 0, k), xa + 0.03, 1.44, z - 0.4, xb - 0.03, 1.52, z + 0.4,
                  {"all": "cloth", "+y": cush})
            seats.append({"pos": [round(xc, 3), 1.52, z], "yaw": 90 if s > 0 else -90})
        m.box(cs, "dossier_%d" % (s > 0), (xb - 0.07) if s > 0 else xa, 1.50, -1.82, xb if s > 0 else (xa + 0.07), 1.98,
              0.12, {"all": "cloth", aisle: cush})
        # traversins aux deux bouts de la banquette (hors du volume des passagers)
        for k, zc in enumerate((-1.775, 0.075)):
            m.rbox(cs, "traversin_%d%d" % (s > 0, k), (s * 0.70, 1.555, zc), (0.30, 0.16, 0.11),
                   {"all": "cloth", "+z": cush, "-z": cush}, cl._rz(s * 18))
    # tapis d'allee (enfonce dans le plancher)
    m.box(cs, "tapis", -0.5, Y_FLOOR - 0.02, -1.88, 0.5, Y_FLOOR + 0.02, 1.27, {"all": "cloth", "+y": "carpet"})
    # petite table pliante
    m.box(cs, "table", -0.2, 1.42, -1.35, 0.2, 1.47, -0.35, "planks")
    m.box(cs, "table_pied", -0.04, Y_FLOOR, -0.9, 0.04, 1.42, -0.8, "beam_v")
    wins = opts.get("windows", ((0.24, 0.82, 1.72, 2.42), (-1.82, -1.58, 1.92, 2.34)))
    for s in (1, -1):
        sd = "g" if s > 0 else "d"

        def X(a, b):
            return (s * a, s * b) if s > 0 else (s * b, s * a)
        # cimaise (en deux troncons de part et d'autre de la grande fenetre), corniche sous la toile
        for k, (za, zb) in enumerate(((-1.97, RIBS_Z[1]), (0.90, 1.37))):
            xa, xb = X(0.85, 0.92)
            m.box(cs, "cimaise_%s%d" % (sd, k), xa, 2.00, za, xb, 2.06, zb, {"all": "beam_h", "+z": "end", "-z": "end"})
        xa, xb = X(0.80, 0.92)
        m.box(cs, "corniche_int_%s" % sd, xa, 2.66, -1.99, xb, 2.79, 1.39, {"all": "beam_h", "+z": "end", "-z": "end"})
        # montants des arceaux (celui de l'avant part du plancher)
        for k, z in enumerate(RIBS_Z):
            xa, xb = X(0.82, 0.94)
            m.box(cs, "montant_%s%d" % (sd, k), xa, Y_FLOOR - 0.02 if k == 2 else 2.04, z - 0.035, xb, 2.70, z + 0.035,
                  {"all": "beam_v", "+y": "end", "-y": "end"})
        # grande fenetre : vitre claire, encadrement, deux rideaux sur tringle
        z0, z1, y0, y1 = wins[0]
        xa, xb = X(0.875, 0.905)
        m.box(cs, "glow_vitre_int_%s0" % sd, xa, y0, z0, xb, y1, z1, "glow_pane")
        xa, xb = X(0.80, 0.92)
        m.box(cs, "appui_int_%s0" % sd, xa, y0 - 0.06, z0 - 0.06, xb, y0, z1 + 0.06,
              {"all": "beam_h", "+z": "end", "-z": "end"})
        xa, xb = X(0.85, 0.92)
        m.box(cs, "linteau_int_%s0" % sd, xa, y1, z0 - 0.06, xb, y1 + 0.08, z1 + 0.06,
              {"all": "beam_h", "+z": "end", "-z": "end"})
        xa, xb = X(0.85, 0.92)
        for e, (za, zb) in enumerate(((z0 - 0.06, z0), (z1, z1 + 0.06))):
            m.box(cs, "jambage_int_%s0%d" % (sd, e), xa, y0, za, xb, y1, zb, "beam_v")
        xa, xb = X(0.80, 0.87)
        m.box(cs, "tringle_int_%s0" % sd, xa, y1 + 0.03, z0 - 0.04, xb, y1 + 0.06, z1 + 0.04, "iron")
        for e, (za, zb) in enumerate(((z0 - 0.04, z0 + 0.14), (z1 - 0.14, z1 + 0.04))):
            m.plane_zy(cs, "rideau_int_%s%d" % (sd, e), za, y0 + 0.025, zb, y1 + 0.045, s * 0.83, "cut_curtain",
                       flip=(e == 1))
        # petite fenetre arriere : au-dessus de la cimaise (qui lui sert d'appui), lambrequin
        z0, z1, y0, y1 = wins[1]
        xa, xb = X(0.875, 0.905)
        m.box(cs, "glow_vitre_int_%s1" % sd, xa, 2.06, z0, xb, y1, z1, "glow_pane")
        xa, xb = X(0.85, 0.92)
        m.box(cs, "linteau_int_%s1" % sd, xa, y1, z0 - 0.06, xb, y1 + 0.06, z1 + 0.06,
              {"all": "beam_h", "+z": "end", "-z": "end"})
        xa, xb = X(0.85, 0.92)
        for e, (za, zb) in enumerate(((z0 - 0.06, z0), (z1, z1 + 0.06))):
            m.box(cs, "jambage_int_%s1%d" % (sd, e), xa, 2.06, za, xb, y1, zb, "beam_v")
        m.plane_zy(cs, "lambrequin_int_%s" % sd, z0 - 0.05, y1 - 0.105, z1 + 0.05, y1 - 0.005, s * 0.83, "cut_valance",
                   flip=(s < 0))
    # arceaux sous la toile (dans le repere des lattes : le dessus 0.0175 au-dessus du dessous de la toile, sous les
    # sangles) et panne faitiere
    ct = m.info.get("roof_ct", CT)
    frames = m.info["roof_frames"]
    n = len(frames)
    for k, z in enumerate(RIBS_Z):
        for i, (fr, cx, cy, chord, a) in enumerate(frames):
            if i < 2 or i >= n - 2:
                continue
            # largeurs alternees : les faces z de deux troncons voisins (qui se chevauchent) restent a 0.02
            # (plus longs de 0.04 que les lattes : leurs bouts ne sont pas coplanaires avec ceux des lattes)
            m.fbox(cs, "arceau_%d_%d" % (k, i), fr, (cx, cy - ct / 2 + 0.0175 - 0.05, z),
                   (chord + 0.04, 0.10, 0.11 if i % 2 else 0.07),
                   "beam_h")
    m.box(cs, "panne_faitiere", -0.082, RIDGE_Y, -1.99, 0.082, RIDGE_Y + 0.10, 1.39,
          {"all": "beam_h", "+z": "end", "-z": "end"})
    # fenetres de la paroi arriere vues de l'interieur : vitre, appui, rideaux, tringle
    for s in (1, -1):
        xc = s * 0.66
        # (de Z_REAR + WT - 0.015 : ni la vitre ni l'appui ne touchent les cadres exterieurs, qui finissent a -0.02)
        m.box(cs, "glow_vitre_int_ar_%d" % (s > 0), xc - 0.15, 1.85, Z_REAR + WT - 0.015, xc + 0.15, 2.28,
              Z_REAR + WT + 0.025, "glow_pane")
        m.box(cs, "appui_int_ar_%d" % (s > 0), xc - 0.19, 1.79, Z_REAR + WT - 0.015, xc + 0.19, 1.85, Z_REAR + WT + 0.09,
              {"all": "beam_h", "+x": "end", "-x": "end"})
        m.box(cs, "tringle_int_ar_%d" % (s > 0), xc - 0.17, 2.36, Z_REAR + WT - 0.01, xc + 0.17, 2.39, Z_REAR + WT + 0.08,
              "iron")
        for e in (-1, 1):
            m.plane_xy(cs, "rideau_int_ar_%d%d" % (s > 0, e > 0), xc + e * 0.17 - (0.12 if e > 0 else 0), 1.87,
                       xc + e * 0.17 + (0 if e > 0 else 0.12), 2.355, Z_REAR + WT + 0.065, "cut_curtain", flip=(e > 0))
    # etagere au-dessus de la porte arriere (au-dessus du linteau) sur deux corbeaux
    m.box(cs, "etagere", -0.84, 2.46, Z_REAR + WT - 0.02, 0.84, 2.51, Z_REAR + WT + 0.18,
          {"all": "planks", "+x": "beam_h", "-x": "beam_h", "+z": "beam_h"})
    for s in (1, -1):
        m.box(cs, "corbeau_%d" % (s > 0), s * 0.45 - 0.025, 2.41, Z_REAR + WT - 0.02, s * 0.45 + 0.025, 2.47,
              Z_REAR + WT + 0.11, {"all": "beam_v", "-y": "end"})
    # revers de la porte avant : battant, chambranles et linteau interieurs, anneau
    zf = Z_FRONT - WT
    m.box(cs, "porte_av_int", -0.30, Y_FLOOR - 0.02, zf - 0.03, 0.30, 2.44, zf + 0.02, {"all": "planks_v", "-z": "door"},
          flip=True)
    for s in (1, -1):
        m.box(cs, "chambranle_av_int_%d" % (s > 0), s * 0.33 - 0.03, Y_FLOOR - 0.02, zf - 0.05, s * 0.33 + 0.03, 2.44,
              zf + 0.02, {"all": "beam_v", "+y": "end", "-y": "end"})
    m.box(cs, "linteau_av_int", -0.38, 2.42, zf - 0.07, 0.38, 2.50, zf + 0.02, {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(cs, "porte_av_int_anneau", -0.23, 1.70, zf - 0.065, -0.19, 1.80, zf - 0.02, "iron")
    cl.hang_lantern(m, cs, "lanterne_int", (0.0, RIDGE_Y + 0.01, RIBS_Z[0]), size=0.45, chain=0.04)
    m.info["seats_in"] = seats


# ---------------------------------------------------------------- lanternes d'angle, medaillons de flanc, rideaux
def corner_lanterns(m, cs, opts):
    """Lanternes d'angle et de porte sur potences de fer forge a volutes (os lanterne_avg/avd/arg/ard/porte, pivot =
    crochet) : a l'avant, potences qui sortent des pieds de l'arc du fronton vers l'exterieur (jambe de force au-dessus
    du bras) ; a l'arriere, potences qui sortent des poteaux d'angle vers l'arriere ; petite lanterne a cote de la
    porte arriere (cote gache, hors du debattement du battant). Lanternes vanilla rapportees (pendule et chaine en
    jeu) ou lanternes du modele (arcanique). 1.43 : crochet releve de 0.01 (l'anneau mord de 0.02 dans le bras, a 0.02
    au moins de ses faces)."""
    def mord(h):
        return (h[0], h[1] + 0.01, h[2])
    for s, sd in ((1, "g"), (-1, "d")):
        L, dr = opts.get("front_pot", FRONT_POT)
        # (1.43 : platine enfoncee de 0.02 dans le pied de l'arc, et non de 0.01 ; bras allonge d'autant pour une
        # lanterne vanilla, qui ne bouge pas ; raccourci pour une lanterne du modele, dont le toit passe sous le pied de
        # l'arc : ni jour entre eux vu de trois quarts, ni face sur le plan de l'ourlet)
        Lb = L - 0.035 if m.info.get("lantern", {}).get("model") else L + 0.01
        hook = cl.potence(m, cs, "potence_av_%s" % sd, (s * 1.20, ROOF_EY - 0.08, Z_ROOF1 + 0.04), "x", s, Lb,
                          drop=dr, up=True)
        cl.hang_lantern(m, cs, "lanterne_av%s" % sd, mord(hook), size=0.8)
    for s, sd in ((1, "g"), (-1, "d")):
        # 1.43 : large semelle de fer scellee dans la paroi, qui enveloppe le dos du poteau d'angle (la platine de la
        # potence y est noyee) ; bras sous le chapiteau. Toutes les faces sont a 0.02 au moins de celles du poteau, du
        # chapiteau, de l'equerre, de la corniche et de la paroi : rien a ecarter au resolveur, pas de jour entre bras,
        # volute et poteau.
        xa, xb = (0.91, 1.12) if s > 0 else (-1.12, -0.91)
        m.box(cs, "potence_ar_%s_semelle" % sd, xa, Y_EAVE - 0.46, Z_REAR - 0.11, xb, Y_EAVE - 0.04, Z_REAR + 0.02, "iron")
        hook = cl.potence(m, cs, "potence_ar_%s" % sd, (s * 1.00, Y_EAVE - 0.22, Z_REAR - 0.01), "z", -1,
                          opts.get("rear_arm", 0.42), drop=0.18, top=0.12, pw=0.05)
        cl.hang_lantern(m, cs, "lanterne_ar%s" % sd, mord(hook), size=0.8)
    if opts.get("door_lantern", True):
        hook = cl.potence(m, cs, "potence_porte", (DOOR_LANTERN_X, ROOF_EY - 0.08, Z_REAR), "z", -1, 0.36, drop=0.22)
        cl.hang_lantern(m, cs, "lanterne_porte", mord(hook), size=0.6)


def medallions(m, cs, opts):
    """Medaillons de flanc (1.44.0 : a la place des bannieres, retirees avec leurs hampes) : au centre du caisson
    haut de la travee entre les poteaux z -1.42 et -0.5, rosace du theme (carre et carre a 45 deg) et medaillon peint
    au symbole du theme. Couches (vers l'exterieur depuis la face de la paroi) : -0.04/+0.04, -0.06/+0.06, -0.08/+0.08
    (le caisson est a -0.02/+0.02, le doublage interieur a -0.10)."""
    zc, yc = opts.get("medallion_zy", (-0.96, 2.12))
    for s, sd in ((1, "g"), (-1, "d")):
        def lay(a, b):
            return ((s * HW + s * a, s * HW + s * b) if s > 0 else (s * HW + s * b, s * HW + s * a))
        face = "+x" if s > 0 else "-x"
        xa, xb = lay(-0.04, 0.04)
        m.box(cs, "medaillon_flanc_fond_%s0" % sd, xa, yc - 0.18, zc - 0.18, xb, yc + 0.18, zc + 0.18, "trim")
        xa, xb = lay(-0.06, 0.06)
        m.rbox(cs, "medaillon_flanc_fond_%s1" % sd, ((xa + xb) / 2, yc, zc), (xb - xa, 0.32, 0.32), "trim", cl._rx(45))
        xa, xb = lay(-0.08, 0.08)
        m.box(cs, "medaillon_flanc_%s" % sd, xa, yc - 0.14, zc - 0.14, xb, yc + 0.14, zc + 0.14,
              {"all": "trim", face: "medallion"})


def curtains(m, cs, opts):
    """Rideaux retrousses de part et d'autre de la porte avant (os rideau_g / rideau_d, pivot = bord haut)."""
    z = Z_FRONT + 0.12
    for s, sd in ((1, "g"), (-1, "d")):
        xa, xb = (0.56, 0.92) if s > 0 else (-0.92, -0.56)
        b = m.bone("rideau_%s" % sd, cs, pivot=((xa + xb) / 2, Y_EAVE - 0.06, z))
        m.plane_xy(b, "rideau_%s" % sd, xa, Y_FLOOR + 0.04, xb, Y_EAVE - 0.06, z, "cut_curtain", flip=(s > 0))
        m.box(cs, "tringle_%s" % sd, xa - 0.03, Y_EAVE - 0.08, z - 0.02, xb + 0.03, Y_EAVE - 0.04, z + 0.02, "iron")


# ---------------------------------------------------------------- bas de caisse, galerie
def belly(m, cs, opts):
    """Caissons de bas de caisse sous le plancher entre les roues, des deux cotes (1.44.0 : planches de bas de caisse
    entre deux montants, ni serrure ni ferrures : rien qui ressemble a un coffre ; plus de marches sur le flanc)."""
    for s, sd in ((1, "g"), (-1, "d")):
        xa, xb = (0.6, HW + 0.04) if s > 0 else (-HW - 0.04, -0.6)
        m.box(cs, "caisson_caisse_%s" % sd, xa, 0.5, -0.58, xb, 0.95, 0.24,
              {"all": "dplanks", ("+x" if s > 0 else "-x"): "planks_bas"})
        xo = s * (HW + 0.04)
        xa2, xb2 = (xo, xo + 0.06) if s > 0 else (xo - 0.06, xo)
        for k, z in enumerate((-0.53, 0.18)):
            m.box(cs, "caisson_caisse_montant_%s%d" % (sd, k), xa2, 0.52, z - 0.04, xb2, 0.925, z + 0.04,
                  {"all": "dbeam_v", "+y": "end", "-y": "end"})


def ledge(m, cs, opts, s=1):
    """Etal / tablette laterale (flanc s) sous la fenetre : planche sur consoles ; renvoie (x de la face, y du dessus,
    z0, z1) pour y poser des bagages."""
    sd = "g" if s > 0 else "d"
    z0, z1 = opts.get("ledge_z", (-0.62, 0.3))
    xa, xb = (HW, HW + 0.3) if s > 0 else (-HW - 0.3, -HW)
    y = 1.36
    m.box(cs, "tablette_%s" % sd, xa - (0.02 if s > 0 else 0), y - 0.06, z0, xb + (0 if s > 0 else 0.02), y, z1,
          {"all": "planks", "+z": "beam_h", "-z": "beam_h"})
    for k, z in enumerate((z0 + 0.08, z1 - 0.08)):
        m.seg(cs, "console_%s%d" % (sd, k), (s * (HW + 0.02), y - 0.32, z), (s * (HW + 0.26), y - 0.06, z), 0.05, 0.05,
              "beam", up=(0, 0, 1))
    return (s * HW, y, z0, z1)


def rack(m, cs, opts, z0=-1.75, z1=1.45, hw=0.66):
    """Galerie de toit : deux lisses sur plots, traverses ; renvoie le y du dessus (pose des bagages)."""
    y0 = ROOF_RIDGE - 0.01
    for s in (1, -1):
        x = s * hw
        yb = roof_y(x) - 0.02
        for k, z in enumerate((z0 + 0.08, (z0 + z1) / 2, z1 - 0.08)):
            m.box(cs, "galerie_plot_%d%d" % (s > 0, k), x - 0.04, yb, z - 0.04, x + 0.04, y0 + 0.05, z + 0.04, "dbeam_v")
        m.box(cs, "galerie_lisse_%d" % (s > 0), x - 0.035, y0 + 0.05, z0, x + 0.035, y0 + 0.12, z1,
              {"all": "beam_h", "+z": "end", "-z": "end"})
    for k in range(7):
        z = z0 + 0.1 + (z1 - z0 - 0.2) * k / 6
        m.box(cs, "galerie_traverse_%d" % k, -hw - 0.02, y0, z - 0.05, hw + 0.02, y0 + 0.05, z + 0.05,
              {"all": "beam_h", "+x": "end", "-x": "end"})
    return y0 + 0.05


# ---------------------------------------------------------------- montage
def amenagement(m, fn, opts):
    """Construit fn(m, groupe interieur, opts) : ses boites vont dans le groupe interieur (elements lit_* a l'export)
    et ses pieces rapportees portent "interior": true dans le descripteur (1.45.0)."""
    m.in_interior = True
    try:
        return fn(m, m.ci, opts)
    finally:
        m.in_interior = False


def build(tid, opts, decor=None):
    m = cl.Model(tid)
    m.scale = S
    m.info["lantern"] = dict(opts.get("lantern", {}))
    running_gear(m)
    shafts(m)
    cs = m.bone("caisse", m.root, pivot=CAISSE_PIVOT)
    m.cs = cs
    # 1.45.0 : groupe interieur (enfant de caisse, meme pivot : neutre) ; habitacle et amenagement du theme
    m.ci = m.bone(cl.INTERIOR, cs, pivot=CAISSE_PIVOT)
    chassis(m, cs)
    side_wall(m, cs, 1, opts)
    side_wall(m, cs, -1, opts)
    front_wall(m, cs, opts)
    rear_wall(m, cs, opts)
    roof(m, cs, opts)
    porch(m, cs, opts)
    amenagement(m, interior, opts)
    corner_lanterns(m, cs, opts)
    medallions(m, cs, opts)
    curtains(m, cs, opts)
    belly(m, cs, opts)
    import caravane_finitions as F                    # 1.48.0 (import ici : le module importe celui-ci)
    F.communes(m, cs, opts)
    if decor is not None:
        decor(m, cs, opts)
    F.theme(m, cs, opts)
    return m
