"""Structure commune des caravanes 6 a 10 (1.42.0, equipe D), dans le style des references 1 a 5, en proportions
massives : grandes roues a douze rais (arriere ~1.8 bloc, avant ~1.35) a bandage de fer et gros moyeu a chapeau,
essieux et ressorts a lames visibles, chassis lourd (longerons, traverses, bas de caisse boulonne, caisson sous le
plancher), caisse haute a poteaux epais et poteaux d'angle sculptes, panneaux peints en retrait dans des cadres
cloutes, fenetres a meneaux eclairees avec rideaux drapes, porte laterale gauche (devant la roue arriere), porte
arriere animee, sans marches ni escaliers depuis la 1.44 (le bas de caisse ferme le dessous des portes), porte avant en
arc ouverte sur un interieur eclaire (rideaux mi-ouverts), perron du conducteur (banquette capitonnee a dossier,
repose-pieds, garde-corps), toit en voute epaisse (toile a plis ou tole) a arceaux et embouts dores, planches de
rive cintrees ornees, grand auvent avant, lambrequins festonnes sur les flancs ET a l'avant, bagages poses et
arrimes directement sur la toile (pas de galerie), potences de fer forge (volute, goutte et fleuron dores) aux coins
et crochets de part et d'autre du perron, avec un os lanterne_k a chaque crochet (1.44 : plus de bannieres ni de
drapeaux), tonneau d'eau suspendu sur le flanc droit (1.44 : remplace le coffre), brancards (deux limons, volee, palonnier). Les
generateurs ajoutent le chargement du toit et le decor du theme.

Lanternes et pieces rapportees : avec opts["lantern_att"], les lanternes sont des blocs vanilla rapportes (champ
attachments du descripteur, hang=true, pendus au crochet de l'os lanterne_k) ; sinon ce sont des lanternes du modele
(cl.lantern ou opts["lantern_fn"]). attachment() suit la convention de docs/CARAVANES.md (equipe B) : pos en px du
.bbmodel, au centre de la base d'un bloc, au centre d'un objet, ou au crochet d'une piece suspendue (avec chain, en
px, entre le crochet et le haut du bloc). Aucun fichier de mod n'est copie : les ids sont lus dans les jars et chaque
id de mod a un repli vanilla.

    import caravane_base_b as cb
    S = cb.spec(...)                          # gabarit (cotes en blocs, repere de PilotedVehicle)
    m = cl.begin("caravane_<id>", palette, materiaux, embleme)
    B = cb.build(m, S, opts)                  # os, points utiles (B["caisse"], B["lights"], ...)
    ... chargement et decor du theme ...
    cl.finish(m, cb.descriptor(S, B, ...), pivots=B["pivots"])

Echelle des saillies sur un flanc (x = XW + ...) : panneau 0, cadre 0.045, lisse / sabliere 0.07, clous 0.085,
poteau 0.11, poteau d'angle 0.12, bas de caisse 0.1, plancher 0.14. Toutes les pieces collees sont
engagees l'une dans l'autre d'au moins 0.02 et deux faces paralleles voisines sont a 0.02 au moins.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402

P = cl.P
D = 1.5 / 64            # ecart anti-coplanaire courant


# ---------------------------------------------------------------- pieces rapportees (champ "attachments")
# pos = CENTRE du bloc (8, 8, 8 du modele de bloc) en pixels du .bbmodel (x -16, y 16, z -16) ; rot en degres
# (repere du .bbmodel, autour du centre) ; scale 1 = taille reelle du bloc.
LANTERN_TOP = 15.0 / 16     # haut de l'anse de la lanterne vanilla suspendue (repere du bloc, 0..1)
LANTERN_FLAME = 4.5 / 16    # centre de la flamme
LANTERN_BOTTOM = 1.0 / 16   # dessous du corps


def att_rot(rot):
    """Matrice (repere du vehicule) de la rotation rot d'une piece, donnee en degres du .bbmodel (Z, puis Y, puis X)."""
    rx, ry, rz = rot
    return cl._rz(-rz) @ cl._ry(ry) @ cl._rx(-rx)


def attachment(bone, item, c, scale=1.0, fallback=None, block=True, rot=(0.0, 0.0, 0.0), light=None, hang=False,
               state=None, hook=None):
    """Entree du champ attachments (convention de docs/CARAVANES.md) pour un objet item (repli fallback) dont le
    centre de l'espace du bloc est au point c (repere du vehicule, en blocs), attache a l'os bone. pos (px du
    .bbmodel) : centre de la base du bloc (block), centre de l'objet (sinon), ou crochet hook d'une piece suspendue
    (hang), avec chain = longueur (px) entre le crochet et le haut du bloc."""
    c = np.array(c, float)
    chain = None
    if hang and hook is not None:
        p = np.array(hook, float)
        chain = max(0.0, (p[1] - (c[1] + 0.5 * scale)) * 16)
    elif block:
        p = c + att_rot(rot) @ np.array([0.0, -0.5 * scale, 0.0])
    else:
        p = c
    d = {"bone": bone, "item": item, "fallback": fallback, "block": bool(block),
         "pos": [round(-float(p[0]) * 16, 3), round(float(p[1]) * 16, 3), round(-float(p[2]) * 16, 3)],
         "rot": [round(float(r), 3) for r in rot], "scale": round(float(scale), 4)}
    if light:
        d["light"] = light
    if hang:
        d["hang"] = True
        if chain is not None:
            d["chain"] = round(chain, 3)
    if state:
        d["state"] = dict(state)
    return d


def att_world(a):
    """Centre de l'espace du bloc (repere du vehicule, blocs) d'une piece rapportee (inverse de attachment)."""
    p = a["pos"]
    q = np.array([-p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])
    s = a.get("scale", 1.0)
    if a.get("hang") and "chain" in a:
        return q - np.array([0.0, a["chain"] / 16.0 + 0.5 * s, 0.0])
    if a.get("block", True):
        return q + att_rot(a.get("rot", (0.0, 0.0, 0.0))) @ np.array([0.0, 0.5 * s, 0.0])
    return q


def spec(**kw):
    """Gabarit d'une caravane (valeurs par defaut = caravane standard : caisse 2.2 x 3.8, faitage a 3.5)."""
    S = dict(
        XW=1.1,                 # demi-largeur des parois (face exterieure des panneaux)
        ZB=-2.4,                # paroi arriere (face exterieure)
        ZF=1.4,                 # paroi avant (face exterieure)
        ZP=2.35,                # bord avant du perron
        YF0=1.28, YF=1.42,      # dessous / dessus du plancher
        YE=3.0,                 # haut des panneaux (sabliere de YE a YE + 0.14)
        XR=1.36, YR=3.17,       # toit : bord de l'avant-toit (voute surbaissee sur de hautes parois)
        YC=3.6,                 # toit : faitage
        ZRF=2.12, ZRB=-2.75,    # toit : bords avant (grand auvent sur le perron) / arriere
        RR=0.9, ZRA=-1.45, TR=1.46,      # roues arriere : rayon (bandage), z de l'essieu, x du plan de roue
        RF=0.68, ZFA=1.3, TF=1.45,       # roues avant
        NR=18, NF=16, SR=12, SF=10,      # segments de jante, rais
        HY=None,                # hauteur d'attelage ; None = hauteur du moyeu avant
        SHAFT=2.6,              # longueur des brancards depuis le point d'attelage
        DOOR=(-0.45, 0.47),     # porte laterale gauche (z arriere, z avant), au-dessus du bas de caisse
        DECK=(-2.86, 1.12),     # etendue en z des bagages poses sur la toile
        RIBS=(-1.72, -0.82, 0.08, 0.98),     # arceaux intermediaires du toit
        wheel_w=0.21, felloe=0.15,
    )
    S.update(kw)
    yc, Rr, amax = cl.arc_params(S["XR"], S["YR"], S["YC"])
    S.update(yc=yc, Rr=Rr, amax=amax)
    S["hubR"] = cl.wheel_hub_y(S["RR"], S["NR"])
    S["hubF"] = cl.wheel_hub_y(S["RF"], S["NF"])
    if S["HY"] is None:
        S["HY"] = S["hubF"]
    return S


def roof_y(S, x, inner=False, th=0.07):
    r = S["Rr"] - (th if inner else 0.0)
    return S["yc"] + math.sqrt(max(0.0, r * r - x * x))


def sn(side):
    return "g" if side > 0 else "d"


def xs(side, a, b):
    """Intervalle [min, max] des x side * a .. side * b."""
    return min(side * a, side * b), max(side * a, side * b)


# ---------------------------------------------------------------- roues
def big_wheel(m, bone, name, c, R, side, n, ns, w, fel, hub, hub_len, cap_r, o):
    """Grande roue tournant sur X (moyeu c) : bandage de fer (rayon exterieur R, n segments, un segment centre en bas),
    jante de bois (n segments decales d'un demi-pas), ns rais epais, moyeu octogonal a frette, chapeau dore a bossette.
    Segments voisins et rais alternes de +-D/2 le long de l'axe (jamais de faces coplanaires)."""
    cx, cy, cz = c
    kw = o.get("wheel_kw", {})
    Rf = R - 0.035
    Lf = 2 * Rf * math.tan(math.pi / n) + 0.004
    # 1.45 : flancs de jante peints (ombre du bandage, joints, cheville), bandage boulonne a bande de roulement polie,
    # rais biseautes, moyeu a cercles de fer peints (images etirees, voir carlib_b)
    rim = kw.get("rim_mat", {"all": "beam_h", "+x": "jante", "-x": "jante", "+z": "end", "-z": "end"})
    for k in range(n):
        cl.ring_seg(m, bone, "%s_jante_%d" % (name, k), c, Rf, 180 + (k + 0.5) * 360.0 / n, Lf, w, fel, rim,
                    off=D * (k % 2) - D / 2)
    Lt = 2 * R * math.tan(math.pi / n) + 0.004
    for k in range(n):
        cl.ring_seg(m, bone, "%s_bandage_%d" % (name, k), c, R, 180 + k * 360.0 / n, Lt, w - 0.1, 0.06,
                    kw.get("tyre_mat", {"all": "iron", "+x": "bandage", "-x": "bandage", "+y": "bande_roul"}),
                    off=D * (k % 2) - D / 2)
    cl.OPENWORK.append((np.array(c, float), Rf - fel + 0.005))
    sw, sd = kw.get("spoke", (0.085, 0.1))
    taper = kw.get("taper", 0.34)
    for j in range(ns):
        a = 180 + (j + 0.5) * 360.0 / ns
        fr = cl.Frame(c, cl._rx(a))
        of = D * (j % 2) - D / 2
        y0s, y1s = cy + hub * 0.6, cy + Rf - fel + 0.035
        if taper:
            # 1.48 : rai effile (plus mince vers la jante) sur un pied epais engage dans le moyeu
            m.box(bone, "%s_rai_%d" % (name, j), cx - sw * 0.39 + of, y0s, cz - sd * 0.4, cx + sw * 0.39 + of, y1s,
                  cz + sd * 0.4, {"all": kw.get("spoke_mat", "rai"), "+y": "end", "-y": "end"}, frame=fr)
            m.box(bone, "%s_rai_%d_pied" % (name, j), cx - sw * 0.62 + of, cy + hub * 0.85, cz - sd * 0.6,
                  cx + sw * 0.62 + of,
                  y0s + (y1s - y0s) * taper, cz + sd * 0.6, {"all": kw.get("spoke_mat", "rai"), "+y": "end",
                                                               "-y": "end"}, frame=fr)
        else:
            m.box(bone, "%s_rai_%d" % (name, j), cx - sw / 2 + of, y0s, cz - sd / 2, cx + sw / 2 + of, y1s,
                  cz + sd / 2, {"all": kw.get("spoke_mat", "rai"), "+y": "end", "-y": "end"}, frame=fr)
    hm = kw.get("hub_mat", {"all": "moyeu", "+x": "end", "-x": "end"})
    m.box(bone, name + "_moyeu", cx - hub_len / 2, cy - hub, cz - hub, cx + hub_len / 2, cy + hub, cz + hub, hm)
    m.box(bone, name + "_moyeu_b", cx - hub_len / 2 + 0.03, cy - hub, cz - hub, cx + hub_len / 2 - 0.03, cy + hub,
          cz + hub, {"all": "iron_s"}, frame=cl.Frame(c, cl._rx(45)))
    # frette exterieure et chapeau dore a bossette
    x0, x1 = cx + side * (hub_len / 2 - 0.1), cx + side * (hub_len / 2 - 0.05)
    m.box(bone, name + "_frette", min(x0, x1), cy - hub - 0.025, cz - hub - 0.025, max(x0, x1), cy + hub + 0.025,
          cz + hub + 0.025, kw.get("band_mat", "trim_s"))
    if taper:
        # 1.48 : frette interieure (cote caisse) et frette de fer au pied des rais : moyeu cercle des deux cotes
        x0, x1 = cx - side * (hub_len / 2 - 0.1), cx - side * (hub_len / 2 - 0.05)
        m.box(bone, name + "_frette_int", min(x0, x1), cy - hub - 0.025, cz - hub - 0.025, max(x0, x1),
              cy + hub + 0.025, cz + hub + 0.025, kw.get("inner_band_mat", "iron_s"))
    xo = cx + side * hub_len / 2
    m.box(bone, name + "_chapeau", min(xo - side * 0.02, xo + side * 0.06), cy - cap_r, cz - cap_r,
          max(xo - side * 0.02, xo + side * 0.06), cy + cap_r, cz + cap_r,
          {"all": kw.get("cap_mat", "trim_s"), ("+x" if side > 0 else "-x"): "hubcap"})
    xb = xo + side * 0.06
    m.box(bone, name + "_bossette", min(xb - side * 0.02, xb + side * 0.04), cy - cap_r * 0.7, cz - cap_r * 0.7,
          max(xb - side * 0.02, xb + side * 0.04), cy + cap_r * 0.7, cz + cap_r * 0.7, kw.get("cap_mat", "trim_s"))


def leaf_spring(m, bone, name, x, z, y0, y1, half, mat="iron", brides=True, top=None):
    """Ressort a lames longitudinal (de l'essieu y0 au chassis y1), lames de plus en plus longues vers le haut,
    brides de serrage ; mains et jumelles aux bouts."""
    n = 3
    hl = [half * (0.3 + 0.7 * i / (n - 1)) for i in range(n)]
    dy = (y1 - y0) / n
    for i in range(n):
        ya = y0 - 0.045 if i == 0 else y0 + dy * i
        yb = y1 + 0.03 if i == n - 1 else y0 + dy * (i + 1) + 0.02
        m.box(bone, "%s_%d" % (name, i), x - 0.06 + 0.02 * (i % 2), ya, z - hl[i], x + 0.06 - 0.02 * (i % 2), yb,
              z + hl[i], mat if i else "iron_s")
    if brides:
        dz = hl[0] * 0.5
        for k, s in enumerate((-1, 1)):
            m.box(bone, "%s_bride_%d" % (name, k), x - 0.085, y0 - 0.06, z + s * dz - 0.03, x + 0.085,
                  (y0 + dy * (n - 1) + 0.02 + y1 + 0.03) / 2, z + s * dz + 0.03, "iron_s")
    for k, s in enumerate((-1, 1)):
        m.box(bone, "%s_main_%d" % (name, k), x - 0.085, y0 + dy * (n - 1) + 0.04, z + s * half - 0.05, x + 0.085,
              y1 + 0.05 if top is None else top, z + s * half + 0.05, "iron_s")


def brake(m, S, bone, hy):
    """1.45 : patin de frein devant chaque roue arriere, a hauteur du moyeu (bois a semelle de fer, desserre : a 6 cm
    des coins du bandage, qui ne le touchent jamais en tournant), levier de fer en biais jusque sous le bas de caisse."""
    R = S["RR"] * 1.0155 + 0.003            # coins des segments de bandage
    z0 = S["ZRA"] + R + 0.06
    for side in (1, -1):
        t = S["TR"]
        x0, x1 = xs(side, t - 0.06, t + 0.06)
        m.box(bone, "frein_patin_%s" % sn(side), x0, hy - 0.14, z0, x1, hy + 0.14, z0 + 0.07,
              {"all": "beam_h", "-z": "iron_s", "+y": "end", "-y": "end"})
        zc = z0 + 0.035
        cl.rod(m, bone, "frein_levier_%s" % sn(side), (side * (t - 0.02), hy + 0.08, zc),
               (side * (S["XW"] + 0.05), S["YF0"] - 0.1, zc), w=0.05, d=0.05, mat="iron_s", end="iron_s")


def underside(m, S, bone, o):
    """1.48 : dessous vu par la camera basse : fleche (longue piece de chene sous la caisse, de l'arriere de l'essieu
    arriere jusqu'a la traverse des armons du train avant, frettes de fer), deux epars en biais des bouts de l'essieu
    arriere vers la fleche, seau a graisse pendu a la fleche par un crochet (anse de fer). Os racine (comme l'essieu
    arriere) : rien ne suit la suspension de la caisse ; 7 cm sous le caisson."""
    yb, yt = 0.68, 0.79
    za, zb = S["ZRA"] - 0.32, S["ZFA"] - 0.6
    wood = o.get("perch_mat", {"all": "beam_h", "+z": "end", "-z": "end"})
    m.box(bone, "fleche", -0.065, yb, za, 0.065, yt, zb, wood)
    for k, zz in enumerate((S["ZRA"] - 0.24, S["ZRA"] + 0.95, zb - 0.32)):
        m.box(bone, "fleche_frette_%d" % k, -0.085, yb - 0.02, zz - 0.03, 0.085, yt + 0.02, zz + 0.03, "iron_s")
    for side in (1, -1):
        cl.rod(m, bone, "epar_%s" % sn(side), (side * 0.72, 0.8, S["ZRA"] + 0.02),
               (side * 0.07, 0.735, S["ZRA"] + 0.85), w=0.07, d=0.08, mat="beam_h", end="iron_s")
    zs = S["ZRA"] + 0.55
    m.box(bone, "seau_crochet", -0.012, yb - 0.09, zs - 0.012, 0.012, yb + 0.01, zs + 0.012, "iron_s")
    m.box(bone, "seau_anse", -0.1, yb - 0.105, zs - 0.012, 0.1, yb - 0.08, zs + 0.012, "iron_s")
    for side in (1, -1):
        m.box(bone, "seau_anse_%s" % sn(side), side * 0.1 - 0.012, yb - 0.24, zs - 0.012, side * 0.1 + 0.012,
              yb - 0.08, zs + 0.012, "iron_s")
    cl.cylinder_y(m, bone, "seau", (0.0, yb - 0.4, zs), 0.105, 0.2, o.get("bucket_mat", "barrel_side"),
                  end="barrel_top")


# ---------------------------------------------------------------- roues, essieux, train avant, brancards
def running_gear(m, S, o):
    root = m.root
    B = {}
    w = S["wheel_w"]
    for side, nm in ((1, "roue_ar_g"), (-1, "roue_ar_d")):
        c = (side * S["TR"], S["hubR"], S["ZRA"])
        b = m.bone(nm, root, pivot=c)
        big_wheel(m, b, nm, c, S["RR"], side, S["NR"], S["SR"], w, S["felloe"], 0.17, 0.44, 0.115, o)
        B[nm] = c
    hy = S["hubR"]
    ax_mat = o.get("axle_mat", {"all": "beam_h", "+x": "iron_s", "-x": "iron_s"})
    m.box(root, "essieu_ar", -S["TR"] + 0.12, hy - 0.15, S["ZRA"] - 0.085, S["TR"] - 0.12, hy + 0.085,
          S["ZRA"] + 0.085, ax_mat)
    m.box(root, "essieu_ar_fer", -S["TR"] + 0.17, hy - 0.06, S["ZRA"] - 0.13, S["TR"] - 0.17, hy + 0.06,
          S["ZRA"] + 0.13, "iron")
    for side in (1, -1):
        leaf_spring(m, root, "ressort_ar_%s" % sn(side), side * 0.8, S["ZRA"], hy + 0.085, S["YF0"] - 0.16, 0.5,
                    top=S["YF0"] + 0.03)
    if o.get("frein", True):
        brake(m, S, root, hy)
    if o.get("fleche", True):
        underside(m, S, root, o)
    # train avant (pivot = cheville ouvriere)
    yt = S["YF0"] - 0.12
    ta = m.bone("train_avant", root, pivot=(0.0, yt, S["ZFA"]))
    wf = w - 0.02
    for side, nm in ((1, "roue_av_g"), (-1, "roue_av_d")):
        c = (side * S["TF"], S["hubF"], S["ZFA"])
        b = m.bone(nm, ta, pivot=c)
        big_wheel(m, b, nm, c, S["RF"], side, S["NF"], S["SF"], wf, S["felloe"] - 0.02, 0.14, 0.38, 0.095, o)
        B[nm] = c
    hf = S["hubF"]
    z = S["ZFA"]
    m.box(ta, "essieu_av", -S["TF"] + 0.12, hf - 0.075, z - 0.075, S["TF"] - 0.12, hf + 0.075, z + 0.075, ax_mat)
    ys0 = S["YF0"] - 0.3
    for side in (1, -1):
        leaf_spring(m, ta, "ressort_av_%s" % sn(side), side * 0.36, z, hf + 0.075, ys0, 0.34, brides=False)
    m.box(ta, "sellette", -0.66, ys0 - 0.02, z - 0.13, 0.66, ys0 + 0.12, z + 0.13,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    yr0, yr1 = ys0 + 0.1, S["YF0"] - 0.08
    m.box(ta, "cercle", -0.4, yr0, z - 0.4, 0.4, yr1, z + 0.4, {"all": "iron", "+y": "beam_h"})
    m.box(ta, "cercle_b", -0.4, yr0 - 0.025, z - 0.4, 0.4, yr1 + 0.025, z + 0.4, {"all": "iron"},
          frame=cl.Frame((0.0, (yr0 + yr1) / 2, z), cl._ry(45)))
    for side in (1, -1):
        cl.rod(m, ta, "armon_%s" % sn(side), (side * 0.5, hf, z - 0.05), (side * 0.1, hf + 0.08, z - 0.7), w=0.09,
               mat="beam_h", end="end")
    m.box(ta, "armon_traverse", -0.17, hf + 0.03, z - 0.79, 0.17, hf + 0.15, z - 0.63, "iron_s")
    # brancards (pivot = point d'attelage, meme axe vertical que le train avant)
    hitch = (0.0, S["HY"], z)
    br = m.bone("brancards", root, pivot=hitch)
    L = S["SHAFT"]
    for side in (1, -1):
        sx = side * 0.62
        a = np.array([sx, S["HY"], z - 0.16])
        mid = np.array([sx, S["HY"] + 0.16, z + 1.05])
        tip = np.array([side * 0.68, S["HY"] + o.get("shaft_rise", 0.5), z + L])
        cl.rod(m, br, "limon_%s_0" % sn(side), a, mid + (mid - a) / np.linalg.norm(mid - a) * 0.05, w=0.16, d=0.12,
               mat="beam_h", end="end")
        cl.rod(m, br, "limon_%s_1" % sn(side), mid, tip, w=0.14, d=0.105, mat="beam_h", end="iron_s")
        # 1.45 : deux frettes de fer sur le limon (porte-traits et bout de la dossiere)
        u = (tip - mid) / np.linalg.norm(tip - mid)
        for q, f in enumerate((0.38, 0.72)):
            pc = mid + (tip - mid) * f
            cl.rod(m, br, "limon_%s_frette_%d" % (sn(side), q), pc - u * 0.035, pc + u * 0.035, w=0.18, d=0.145,
                   mat="iron_s", end="iron_s")
        m.box(br, "attache_%s" % sn(side), sx - 0.09, S["HY"] - 0.1, z - 0.24, sx + 0.09, S["HY"] + 0.1, z + 0.02,
              "iron_s")
    yv = S["HY"] + o.get("volee_dy", 0.24)
    zv = z + 0.06
    m.box(br, "volee", -0.64, yv - 0.06, zv + 0.75, 0.64, yv + 0.06, zv + 0.87,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    for side in (1, -1):
        m.box(br, "volee_ferrure_%s" % sn(side), side * 0.62 - 0.085, yv - 0.085, zv + 0.69, side * 0.62 + 0.085,
              yv + 0.13, zv + 0.93, "iron_s")
    m.box(br, "palonnier", -0.32, yv - 0.08, zv + 0.79, 0.32, yv + 0.04, zv + 0.9,
          {"all": "beam_h", "+x": "iron_s", "-x": "iron_s"})
    m.box(br, "palonnier_ferrure", -0.06, yv - 0.13, zv + 0.73, 0.06, yv + 0.085, zv + 0.95, "iron_s")
    B["hitch"] = hitch
    B["train_avant"] = (0.0, yt, z)
    return B


# ---------------------------------------------------------------- chassis et plancher
def chassis(m, S, cs, o):
    XW, YF0, YF, ZB, ZP = S["XW"], S["YF0"], S["YF"], S["ZB"], S["ZP"]
    fm = {"all": "beam_h", "+y": "planks", "-y": "planks", "+z": "beam_h", "-z": "beam_h"}
    m.box(cs, "plancher", -XW - 0.14, YF0, ZB - 0.2, XW + 0.14, YF, ZP, fm)
    for side in (1, -1):
        x = side * 0.55
        m.box(cs, "longeron_%s" % sn(side), x - 0.11, YF0 - 0.22, ZB - 0.26, x + 0.11, YF0 + 0.025, S["ZFA"] - 0.42,
              {"all": "beam_h", "+z": "end", "-z": "end"})
        # bas de caisse boulonne
        x0, x1 = xs(side, XW - 0.12, XW + 0.1)
        m.box(cs, "bas_de_caisse_%s" % sn(side), x0, YF0 - 0.16, ZB - 0.15, x1, YF0 + 0.02, ZP - 0.06,
              {"all": o.get("skirt_mat", "beam_h"), "+z": "end", "-z": "end"})
        n = int((ZP - 0.06 - ZB) / 0.42)
        for i in range(n + 1):
            zz = ZB + 0.12 + i * (ZP - 0.34 - ZB) / n
            if S["ZRA"] - S["RR"] - 0.05 < zz < S["ZRA"] + S["RR"] + 0.05:
                continue                   # derriere la roue arriere : invisible
            a0, a1 = xs(side, XW + 0.08, XW + 0.125)
            m.box(cs, "boulon_%s_%d" % (sn(side), i), a0, YF0 - 0.1, zz - 0.03, a1, YF0 - 0.04, zz + 0.03, "iron_s")
    m.box(cs, "bas_de_caisse_ar", -XW - 0.12, YF0 - 0.33, ZB - 0.23, XW + 0.12, YF0 + 0.045, ZB - 0.02,
          {"all": o.get("skirt_mat", "beam_h"), "+x": "end", "-x": "end"})
    for i, zz in enumerate((S["ZRA"] + 0.65, S["ZRA"] - 0.65, -0.1, 0.7, ZP - 0.2)):
        m.box(cs, "traverse_%d" % i, -XW + 0.04, YF0 - 0.18, zz - 0.07, XW - 0.04, YF0 + 0.045, zz + 0.07,
              {"all": "beam_h", "+x": "end", "-x": "end"})
    m.box(cs, "sellette_haute", -0.3, YF0 - 0.1, S["ZFA"] - 0.3, 0.3, YF0 + 0.03, S["ZFA"] + 0.3, "iron")
    # caisson sous le plancher entre les roues (ferme le dessous : rien ne se voit au travers)
    z0, z1 = S["ZRA"] + S["RR"] + 0.12, S["ZFA"] - S["RF"] - 0.14
    m.box(cs, "caisson", -XW + 0.22, YF0 - 0.4, z0, XW - 0.22, YF0 - 0.1, z1,
          {"all": o.get("panel", "panel"), "+y": "beam_h", "-y": "planks"})
    for k, zz in enumerate((z0 + 0.04, z1 - 0.04)):
        m.box(cs, "caisson_montant_%d" % k, -XW + 0.2, YF0 - 0.42, zz - 0.06, XW - 0.2, YF0 - 0.08, zz + 0.06,
              {"all": "beam_h", "+x": "end", "-x": "end"})


# ---------------------------------------------------------------- parois laterales
def post(m, S, bone, name, side, z, o, w=0.18):
    """Poteau epais de paroi (saillie 0.11) avec base et chapiteau."""
    XW = S["XW"]
    x0, x1 = xs(side, XW - 0.12, XW + 0.11)
    pm = o.get("post_mat", "beam_v")
    m.box(bone, name, x0, S["YF"] + 0.12, z - w / 2, x1, S["YE"] + 0.1, z + w / 2, {"all": pm, "+y": "end", "-y": "end"})


def framed_panel(m, S, bone, name, side, z0, z1, y0, y1, o, mat=None, studs=True, top_studs=True, shift=(0.0, 0.0),
                 capped=True):
    """Panneau peint en retrait (z0..z1, y0..y1) dans un cadre sculpte : traverses haute et basse saillantes (0.065),
    montants plus plats (0.045) poses entre elles, clous dores sur les traverses aux coins. Le panneau descend de 0.02
    sous le cadre (pose sur la lisse) ; shift = retrait des montants (et clous) aux bouts lo / hi (contre un poteau
    d'angle a socle et chapiteau)."""
    XW = S["XW"]
    lo, hi = min(z0, z1), max(z0, z1)
    k_out = "+x" if side > 0 else "-x"
    k_in = "-x" if side > 0 else "+x"
    if mat is None:
        mat = o.get("panneau", "panneau") if (hi - lo) <= (y1 - y0) * 1.25 else o.get("panneau_l", "panneau_l")
    a0, a1 = xs(side, XW - 0.08, XW)
    m.box(bone, name, a0, y0 - 0.02, lo, a1, y1, hi, {"all": "beam_v", k_out: mat, k_in: o.get("lining", "lambris")})
    fm = o.get("frame_mat", "beam_h")
    fv = o.get("frame_mat_v", "beam_v")
    t = 0.075
    b0, b1 = xs(side, XW - 0.05, XW + 0.065)
    yh = y1 if capped else y1 - 0.04      # sans sabliere au-dessus : traverse haute sous le bord du panneau
    m.box(bone, name + "_cadre_h", b0, yh - t, lo - 0.02, b1, yh, hi + 0.02, fm)
    m.box(bone, name + "_cadre_b", b0, y0, lo - 0.02, b1, y0 + t, hi + 0.02, fm)
    c0, c1 = xs(side, XW - 0.03, XW + 0.045)
    sl, sh = shift
    m.box(bone, name + "_cadre_ar", c0, y0 + t, lo - 0.02 + sl, c1, yh - t, lo + t + sl, fv)
    m.box(bone, name + "_cadre_av", c0, y0 + t, hi - t - sh, c1, yh - t, hi + 0.02 - sh, fv)
    if studs:
        s0, s1 = xs(side, XW + 0.045, XW + 0.09)
        sm = o.get("stud_mat", "trim_s")
        yt, yb = yh - t / 2, y0 + t / 2
        za, zb = lo + 0.06 + sl, hi - 0.06 - sh
        pts = ([(yt, za), (yt, zb)] if top_studs else []) + [(yb, za), (yb, zb)]
        for k, (yy, zz) in enumerate(pts):
            m.box(bone, "%s_clou_%d" % (name, k), s0, yy - 0.0175, zz - 0.0175, s1, yy + 0.0175, zz + 0.0175, sm)


def window(m, S, bone, name, side, z0, z1, o, wz=None, wy=None, curtains=True, shift=(0.0, 0.0)):
    """Section de paroi (z0..z1, entre deux poteaux) percee d'une fenetre a meneaux : panneaux encadres autour,
    vitre eclairee en retrait, chambranle, meneau et traverse, rideaux drapes, appui sur consoles."""
    XW = S["XW"]
    lo, hi = min(z0, z1), max(z0, z1)
    y0, y1 = S["YF"] + 0.16, S["YE"]
    if wz is None:
        ww = min(0.52, hi - lo - 0.4)
        wz = ((lo + hi) / 2 - ww / 2, (lo + hi) / 2 + ww / 2)
    wz0, wz1 = wz
    wy0, wy1 = wy or (S["YF"] + 0.62, S["YE"] - 0.26)
    k_out = "+x" if side > 0 else "-x"
    t = 0.08
    # panneaux : allege (encadree), bandeau haut, trumeaux
    framed_panel(m, S, bone, name + "_allege", side, lo, hi, y0, wy0 - t - 0.05, o, top_studs=False, shift=shift,
                 capped=False)
    pm = o.get("panel", "panel")
    for nm2, (za, zb, ya, yb) in (("haut", (lo, hi, wy1 + t - 0.02, y1)), ("ar", (lo, wz0 - t + 0.02,
                                  wy0 - t - 0.05, wy1 + t - 0.02)), ("av", (wz1 + t - 0.02, hi, wy0 - t - 0.05,
                                  wy1 + t - 0.02))):
        a0, a1 = xs(side, XW - 0.08, XW)
        m.box(bone, "%s_%s" % (name, nm2), a0, ya, za, a1, yb, zb, {"all": "beam_v", k_out: pm, ("-x" if side > 0
              else "+x"): o.get("lining", "lambris")})
    g0, g1 = xs(side, XW - 0.112, XW - 0.088)
    m.box(bone, "glow_%s_vitre" % name, g0, wy0, wz0, g1, wy1, wz1, {"all": None, k_out: o.get("glass", "glow_window"),
          ("-x" if side > 0 else "+x"): o.get("glass_in", o.get("glass", "glow_window"))})
    fm = o.get("casing_mat", o.get("frame_mat", "beam_h"))
    c0, c1 = xs(side, XW - 0.03, XW + 0.065)
    m.box(bone, name + "_chamb_h", c0, wy1, wz0 - t, c1, wy1 + t, wz1 + t, fm)
    m.box(bone, name + "_chamb_b", c0, wy0 - t, wz0 - t, c1, wy0, wz1 + t, fm)
    m.box(bone, name + "_chamb_ar", c0, wy0, wz0 - t, c1, wy1, wz0, o.get("frame_mat_v", "beam_v"))
    m.box(bone, name + "_chamb_av", c0, wy0, wz1, c1, wy1, wz1 + t, o.get("frame_mat_v", "beam_v"))
    mm = o.get("mullion_mat", fm)
    v0, v1 = xs(side, XW - 0.06, XW - 0.01)
    zm = (wz0 + wz1) / 2
    m.box(bone, name + "_meneau", v0, wy0 - 0.02, zm - 0.025, v1, wy1 + 0.02, zm + 0.025, mm)
    h0, h1 = xs(side, XW + 0.01, XW + 0.045)
    ym = wy0 + (wy1 - wy0) * 0.62
    m.box(bone, name + "_traverse", h0, ym - 0.025, wz0 - 0.02, h1, ym + 0.025, wz1 + 0.02, mm)
    if curtains:
        xc = side * (XW - 0.065)
        for k, (zc, fl) in enumerate(((wz0 + 0.07, side < 0), (wz1 - 0.07, side > 0))):
            cl.hang(m, bone, "cut_%s_rideau_%d" % (name, k), (xc, wy1, zc), 0.14, (wy1 - wy0) * 0.95, (side, 0, 0),
                    "cut_drape", flip=fl)
    s0, s1 = xs(side, XW - 0.1, XW + 0.15)
    m.box(bone, name + "_appui", s0, wy0 - t - 0.07, wz0 - t - 0.05, s1, wy0 - t, wz1 + t + 0.05,
          o.get("sill_mat", "beam_h"))
    if o.get("hood", True):
        # 1.48 : larmier saillant au-dessus du chambranle (corniche, fronton en retrait), porte par deux consoles ;
        # faces paralleles a plus de 2 cm de celles du chambranle, des panneaux et de la sabliere
        hm = o.get("hood_mat", o.get("cornice_mat", "trim_s"))
        yh = wy1 + t
        za, zb = wz0 - t - 0.07, wz1 + t + 0.07
        h0, h1 = xs(side, XW - 0.05, XW + 0.16)
        m.box(bone, name + "_larmier", h0, yh - 0.04, za, h1, yh + 0.08, zb, hm)
        p0, p1 = xs(side, XW - 0.03, XW + 0.12)
        m.box(bone, name + "_larmier_fronton", p0, yh + 0.06, za + 0.08, p1, min(yh + 0.14, S["YE"] - 0.02),
              zb - 0.08, {"all": o.get("hood_mat2", hm), "-y": None})
        for k, (q0, q1) in enumerate(((wz0 - t - 0.045, wz0 - t + 0.025), (wz1 + t - 0.025, wz1 + t + 0.045))):
            c0, c1 = xs(side, XW + 0.03, XW + 0.13)
            m.box(bone, "%s_larmier_console_%d" % (name, k), c0, yh - 0.1, q0, c1, yh + 0.02, q1, hm)
    if o.get("reveals", True):
        # 1.43 : tableaux dans le plan de la vitre (cotes et haut) : ferment les fentes entre la vitre et les
        # panneaux, par lesquelles on voyait a travers la caisse depuis que l'arche avant est ouverte
        rv = o.get("frame_mat_v", "beam_v")
        m.box(bone, name + "_tableau_ar", g0, wy0, wz0 - 0.06, g1, wy1 + 0.06, wz0, rv)
        m.box(bone, name + "_tableau_av", g0, wy0, wz1, g1, wy1 + 0.06, wz1 + 0.06, rv)
        m.box(bone, name + "_tableau_h", g0, wy1, wz0, g1, wy1 + 0.06, wz1, fm)
    return dict(sill=(side * (XW + 0.06), wy0 - t, (wz0 + wz1) / 2), wz=(wz0, wz1), wy=(wy0, wy1))


def side_door(m, S, bone, name, side, z0, z1, o):
    """Porte laterale (z0..z1 entre deux poteaux) : chambranles pleine hauteur, vantail en retrait entre eux, linteau,
    imposte peinte, fronton dore, anneau ; le seuil est la lisse. Pieces jointives (faces cachees) sans recouvrement."""
    XW = S["XW"]
    lo, hi = min(z0, z1), max(z0, z1)
    y0, y1 = S["YF"] + 0.14, S["YE"] - 0.32
    k_out = "+x" if side > 0 else "-x"
    za, zb = lo + 0.16, hi - 0.16
    c0, c1 = xs(side, XW - 0.08, XW + 0.09)
    fm = o.get("frame_mat_v", "beam_v")
    m.box(bone, name + "_chamb_ar", c0, y0 - 0.05, lo + 0.07, c1, S["YE"] + 0.02, za, fm)
    m.box(bone, name + "_chamb_av", c0, y0 - 0.05, zb, c1, S["YE"] + 0.02, hi - 0.07, fm)
    a0, a1 = xs(side, XW - 0.075, XW - 0.04)
    m.box(bone, name + "_vantail", a0, y0, za, a1, y1, zb, {"all": "beam_v", k_out: o.get("door_mat", "door"),
          ("-x" if side > 0 else "+x"): o.get("side_door_in", o.get("lining", "lambris"))})
    m.box(bone, name + "_linteau", c0, y1, za, c1, y1 + 0.1, zb, o.get("frame_mat", "beam_h"))
    p0, p1 = xs(side, XW - 0.08, XW)
    m.box(bone, name + "_imposte", p0, y1 + 0.1, za, p1, S["YE"] + 0.02, zb,
          {"all": "beam_v", k_out: o.get("panneau_nu", "panneau_nu"), ("-x" if side > 0 else "+x"):
           o.get("lining", "lambris")})
    f0, f1 = xs(side, XW + 0.02, XW + 0.13)
    m.box(bone, name + "_fronton", f0, y1 + 0.06, lo + 0.03, f1, y1 + 0.14, hi - 0.03, o.get("trim_mat", "trim_s"))
    r0, r1 = xs(side, XW - 0.02, XW + 0.02)
    m.box(bone, name + "_anneau", r0, y0 + 0.52, zb - 0.12, r1, y0 + 0.62, zb - 0.06, "trim_s")


def side_wall(m, S, cs, side, layout, o):
    """Paroi laterale : lisse basse, sabliere, corniche, frise sous le toit, poteaux aux limites interieures des
    sections, sections de layout = [(type, z0, z1, params)] de l'avant vers l'arriere (panel, window, door, open)."""
    XW, YF, YE, ZB, ZF = S["XW"], S["YF"], S["YE"], S["ZB"], S["ZF"]
    rm = o.get("rail_mat", "beam_h")
    a0, a1 = xs(side, XW - 0.1, XW + 0.07)
    m.box(cs, "lisse_%s" % sn(side), a0, YF - 0.02, ZB + 0.06, a1, YF + 0.14, ZF - 0.06, {"all": rm, "+z": "end",
          "-z": "end"})
    b0, b1 = xs(side, XW - 0.15, XW + 0.07)
    m.box(cs, "sabliere_%s" % sn(side), b0, YE, ZB + 0.06, b1, YE + 0.14, ZF - 0.06, {"all": rm, "+z": "end",
          "-z": "end"})
    c0, c1 = xs(side, XW - 0.05, XW + 0.1)
    m.box(cs, "corniche_%s" % sn(side), c0, YE + 0.12, ZB + 0.1, c1, YE + 0.2, ZF - 0.1,
          o.get("cornice_mat", "trim_s"))
    # frise : ferme le jour entre la corniche et la voute
    xf = XW + 0.01
    yt = roof_y(S, xf + 0.03, True) + 0.02
    g0 = YE + 0.16
    yt = g0 + (math.ceil((yt - g0) / 0.075 - 0.5) + 0.5) * 0.075
    # face interieure de la frise : a plus de 2 cm des flancs des tranches du fronton qu'elle croise
    hws = []
    gy = YE + 0.16
    while gy < S["yc"] + S["Rr"] - 0.09:
        gy1 = gy + 0.075
        if gy < yt and gy1 > YE + 0.14:
            hws.append(min(XW - 0.02, math.sqrt(max(0.0, (S["Rr"] - 0.06) ** 2 - (gy1 - S["yc"]) ** 2))))
        gy = gy1
    hws += [XW - 0.13, XW - 0.175]       # poteaux d'angle (fut, socle / bague / chapiteau)
    fin = next(c for c in (XW - 0.1, XW - 0.15, XW - 0.07, XW - 0.21, XW - 0.24)
               if all(abs(c - h) >= 0.02 for h in hws))
    f0, f1 = xs(side, fin, XW + 0.01)
    m.box(cs, "frise_%s" % sn(side), f0, YE + 0.14, ZB + 0.06, f1, yt, ZF - 0.06,
          {"all": "beam_h", ("+x" if side > 0 else "-x"): o.get("frieze_mat", o.get("panel", "panel"))})
    bounds = sorted({round(z, 4) for _t, z0, z1, _p in layout for z in (z0, z1)})
    for i, z in enumerate(bounds):
        if z > ZF - 0.2 or z < ZB + 0.2:
            continue                       # les poteaux d'angle ferment la paroi
        post(m, S, cs, "poteau_%s_%d" % (sn(side), i), side, z, o)
    out = {}
    for k, (typ, z0, z1, prm) in enumerate(layout):
        lo, hi = min(z0, z1), max(z0, z1)
        lo2 = lo + (0.09 if lo > ZB + 0.2 else 0.13)
        hi2 = hi - (0.09 if hi < ZF - 0.2 else 0.13)
        nm = "paroi_%s_%d" % (sn(side), k)
        sh = (0.065 if lo < ZB + 0.2 else 0.0, 0.065 if hi > ZF - 0.2 else 0.0)
        if typ == "panel":
            framed_panel(m, S, cs, nm, side, lo2 - 0.02, hi2 + 0.02, YF + 0.16, YE, o, mat=prm.get("mat"), shift=sh)
        elif typ == "window":
            out[k] = window(m, S, cs, nm, side, lo2 - 0.02, hi2 + 0.02, o, wz=prm.get("wz"), wy=prm.get("wy"),
                            curtains=prm.get("curtains", True), shift=sh)
        elif typ == "door":
            side_door(m, S, cs, nm, side, lo2 - 0.09, hi2 + 0.09, o)
    return out


# ---------------------------------------------------------------- poteaux d'angle, parois avant / arriere
def corner_post(m, S, cs, name, side, front, o):
    """Poteau d'angle sculpte : fut carre epais, socle, bague au milieu, chapiteau, pommeau au-dessus de la
    corniche."""
    XW, YF, YE = S["XW"], S["YF"], S["YE"]
    zo = S["ZF"] if front else S["ZB"]
    s = 1 if front else -1
    pm = o.get("post_mat", "beam_v")
    cm = o.get("capital_mat", pm)
    x0, x1 = xs(side, XW - 0.13, XW + 0.12)
    z0, z1 = min(zo - s * 0.13, zo + s * 0.12), max(zo - s * 0.13, zo + s * 0.12)
    m.box(cs, name, x0, YF - 0.03, z0, x1, YE + 0.18, z1, {"all": pm, "+y": "end", "-y": "end"})
    a0, a1 = xs(side, XW - 0.175, XW + 0.16)
    b0, b1 = min(zo - s * 0.175, zo + s * 0.16), max(zo - s * 0.175, zo + s * 0.16)
    for nm2, ya, yb in (("socle", YF + 0.02, YF + 0.26), ("bague", (YF + YE) / 2 - 0.05, (YF + YE) / 2 + 0.05),
                        ("chapiteau", YE - 0.12, YE + 0.04)):
        m.box(cs, "%s_%s" % (name, nm2), a0, ya, b0, a1, yb, b1, cm)


def front_wall(m, S, cs, o):
    """Paroi avant : panneaux encadres de part et d'autre, porte en arc ouverte (chambranle en voussoirs, interieur
    eclaire en retrait, embrasures, rideaux mi-ouverts sur tringle), tympan au-dessus de l'arc, lisse et sabliere,
    fronton sous la voute avec medaillon."""
    XW, YF, YE, ZF = S["XW"], S["YF"], S["YE"], S["ZF"]
    za, zb = ZF - 0.08, ZF
    pm = {"all": "beam_v", "+z": o.get("panel", "panel"), "-z": o.get("lining", "lambris")}
    dw, dc = 0.4, 0.12                  # demi-largeur du passage, epaisseur du chambranle
    yac = S.get("ARCH_Y", YE - 0.55)    # centre de l'arc
    # panneaux lateraux encadres (vus de face : face +z)
    for side in (1, -1):
        x0, x1 = xs(side, dw + dc - 0.02, XW - 0.11)
        m.box(cs, "avant_panneau_%s" % sn(side), x0, YF + 0.11, za, x1, YE + 0.02, zb,
              {"all": "beam_v", "+z": o.get("panneau", "panneau"), "-z": o.get("lining", "lambris")})
        fm = o.get("frame_mat_v", "beam_v")
        q0, q1 = xs(side, XW - 0.21, XW - 0.11)
        m.box(cs, "avant_cadre_%s" % sn(side), q0, YF + 0.16, ZF - 0.06, q1, YE - 0.04, ZF + 0.065, fm)
        q0, q1 = xs(side, dw + dc - 0.04, XW - 0.085)
        m.box(cs, "avant_cadre_%s_h" % sn(side), q0, YE - 0.08, ZF - 0.035, q1, YE + 0.06, ZF + 0.03,
              o.get("frame_mat", "beam_h"))
        m.box(cs, "avant_cadre_%s_b" % sn(side), q0, YF + 0.09, ZF - 0.035, q1, YF + 0.22, ZF + 0.03,
              o.get("frame_mat", "beam_h"))
    # chambranle : jambages et arc en voussoirs (faces z alternees)
    for side in (1, -1):
        x0, x1 = xs(side, dw, dw + dc)
        m.box(cs, "porte_avant_jambage_%s" % sn(side), x0, YF + 0.12, ZF - 0.06, x1, yac + 0.03, ZF + 0.05,
              o.get("frame_mat_v", "beam_v"))
    cl.arch_rib(m, cs, "porte_avant_arc", yac, dw + dc, 90.0, ZF + 0.013, 3, dc, 0.11,
                o.get("arch_mat", o.get("frame_mat", "beam_h")), outer=0.0, ext=0.05)
    m.box(cs, "porte_avant_cle", -0.07, yac + dw + dc - 0.06, ZF - 0.1, 0.07, yac + dw + dc + 0.07, ZF + 0.12,
          o.get("trim_mat", "trim_s"))
    # tympan (au-dessus et autour de l'arc) en tranches
    r_in = dw + dc / 2
    y = yac
    i = 0
    while y < YE - 0.005:
        y1 = min(YE + 0.02, y + 0.07)
        ym = min(y1, yac + r_in)
        hx = math.sqrt(max(0.0, r_in * r_in - (ym - yac) ** 2)) if ym < yac + r_in else 0.0
        hx = max(hx, 0.0)
        if hx < 0.02:
            m.box(cs, "avant_tympan_%d" % i, -dw - dc + 0.02, y, za, dw + dc - 0.02, y1, zb, pm)
        else:
            for side in (1, -1):
                x0, x1 = xs(side, hx, dw + dc - 0.02)
                if x1 - x0 > 0.03:
                    m.box(cs, "avant_tympan_%d_%s" % (i, sn(side)), x0, y, za, x1, y1, zb, pm)
        y = y1
        i += 1
    # 1.42 : interieur peint eclaire en retrait ; 1.43 : le vrai interieur (o["front_glow"] pour l'ancien)
    if o.get("front_glow", False):
        zi = ZF - 0.36
        m.box(cs, "glow_porte_avant_interieur", -dw - 0.02, YF + 0.12, zi - 0.012, dw + 0.02, yac + dw + 0.04,
              zi + 0.012, {"all": None, "+z": o.get("interior", "glow_interieur")})
    # rideaux mi-ouverts (os rideau_0 / rideau_1, pivot au bord haut)
    rideaux = []
    top = yac + 0.18
    for k, side in enumerate((1, -1)):
        x = side * (dw - 0.13)
        b = m.bone("rideau_%d" % k, cs, pivot=(x, top, ZF - 0.12))
        cl.hang(m, b, "cut_rideau_%d" % k, (x, top, ZF - 0.13 - D * k), 0.3, top - YF - 0.16, (0, 0, 1), "cut_curtain")
        rideaux.append(b)
    m.box(cs, "tringle_rideaux", -dw - 0.04, top, ZF - 0.18, dw + 0.04, top + 0.04, ZF - 0.145, "trim_s")
    for side in (1, -1):        # 1.44 : pattes de fer (colliers) qui tiennent la tringle a l'arc (elle flottait)
        q0, q1 = xs(side, dw - 0.03, dw + 0.01)
        m.box(cs, "tringle_rideaux_patte_%s" % sn(side), q0, top - 0.02, ZF - 0.2, q1, top + 0.06, ZF - 0.02,
              "iron_s")
    # lisse et sabliere de la paroi (engagees dans les poteaux d'angle)
    rm = o.get("rail_mat", "beam_h")
    m.box(cs, "avant_lisse", -XW + 0.12, YF - 0.02, ZF - 0.1, XW - 0.12, YF + 0.13, ZF + 0.07,
          {"all": rm, "+x": "end", "-x": "end"})
    m.box(cs, "avant_sabliere", -XW + 0.2, YE, ZF - 0.15, XW - 0.2, YE + 0.14, ZF + 0.07,
          {"all": rm, "+x": "end", "-x": "end"})
    m.box(cs, "avant_corniche", -XW + 0.09, YE + 0.12, ZF - 0.035, XW - 0.09, YE + 0.2, ZF + 0.1,
          o.get("cornice_mat", "trim_s"))
    for side in (1, -1):        # bouts de sabliere : ferment le jour entre cadre, corniche et poteau d'angle
        f0, f1 = xs(side, XW - 0.225, XW - 0.11)
        m.box(cs, "avant_sabliere_bout_%s" % sn(side), f0, YE - 0.02, ZF - 0.01, f1, YE + 0.16, ZF + 0.05, rm)
    gable_and_medallion(m, S, cs, True, o)
    return rideaux


def rear_door(m, S, cs, o, dw, dy1):
    """1.43 : vantail de la porte arriere dans l'os porte (enfant de caisse), pivot sur l'axe des gonds. Gonds du cote
    o["door_hinge"] (1 = flanc gauche +x, defaut ; -1 = droit) ; l'axe est 4.4 cm DEVANT la face exterieure du
    vantail (pentures coudees) : la porte s'ouvre vers l'exterieur sans toucher les chambranles (bord libre a 3 cm du
    chambranle oppose au plus pres, cote gonds a 4 cm). Ferme au repos ; ouvert = rotation y de -hs * o["door_angle"]
    (valeur Blockbench, 100 deg par defaut : rabattue un peu au-dela de l'equerre contre la paroi). Pentures, noeuds,
    poignee et serrure dans l'os ; gonds, battees (feuillure de 4 cm derriere les jeux) fixes dans caisse.
    o["door_deco"](m, os, d) ajoute le decor du theme sur le vantail (d = cotes du vantail). Toutes les faces
    paralleles voisines a 1/64 au moins (audit). Renvoie l'entree doors."""
    YF, ZB = S["YF"], S["ZB"]
    hs = o.get("door_hinge", 1)
    xh = hs * (dw - 0.04)                       # axe des gonds (= chant du vantail cote gonds)
    xl = -hs * (dw - 0.04)                      # bord libre
    y0, y1 = YF + 0.15, dy1 - 0.02              # 2 cm au-dessus de la lisse, 2 cm sous le linteau
    zo, zi = ZB + 0.015, ZB + 0.08              # faces exterieure / interieure du vantail
    zp = ZB - 0.029                              # axe des gonds
    pb = m.bone("porte", cs, pivot=(xh, (y0 + y1) / 2, zp))
    m.box(pb, "porte_battant", min(xh, xl), y0, zo, max(xh, xl), y1, zi,
          {"all": "beam_v", "-z": o.get("door_mat", "door"), "+z": o.get("door_in", "porte_ar")})
    metal = o.get("hinge_mat", "iron_s")
    for k, yy in enumerate((y0 + 0.17, y1 - 0.17)):
        # penture : bande de fer saillante (engagee dans le vantail) jusqu'au noeud qui enveloppe l'axe et le chant
        a0, a1 = sorted((xh, xh - hs * 0.42))
        m.box(pb, "porte_penture_%d" % k, a0, yy - 0.035, zp + 0.012, a1, yy + 0.035, zo + 0.012, metal)
        n0, n1 = sorted((xh - hs * 0.03, xh + hs * 0.02))
        m.box(pb, "porte_noeud_%d" % k, n0, yy - 0.055, zp - 0.018, n1, yy + 0.055, zo + 0.02,
              metal)
        # gonds fixes, engages dans le chambranle, de part et d'autre du noeud
        g0, g1 = sorted((xh - hs * 0.012, xh + hs * 0.07))
        for j, (ga, gb) in enumerate(((yy + 0.075, yy + 0.11), (yy - 0.11, yy - 0.075))):
            m.box(cs, "arriere_porte_gond_%d_%d" % (k, j), g0, ga, zp - 0.024, g1, gb, zp + 0.012, metal)
    # poignee, platine et serrure du cote libre (engagees dans le vantail)
    xc = xl + hs * 0.11
    m.box(pb, "porte_poignee_platine", xc - 0.04, YF + 0.55, zo - 0.02, xc + 0.04, YF + 0.69, zo + 0.015, metal)
    m.box(pb, "porte_poignee", xc - 0.03, YF + 0.45, zo - 0.045, xc + 0.03, YF + 0.53, zo + 0.01,
          o.get("handle_mat", "trim_s"))
    m.box(pb, "porte_serrure", xc - 0.025, YF + 0.75, zo - 0.02, xc + 0.025, YF + 0.83, zo + 0.015,
          o.get("handle_mat", "trim_s"))
    # interieur : loquet sur le vantail, battees fixes (feuillure) derriere les jeux du vantail
    m.box(pb, "porte_loquet", xc - 0.05, YF + 0.66, zi - 0.012, xc + 0.05, YF + 0.7, zi + 0.025, metal)
    for side in (1, -1):
        b0, b1 = xs(side, dw - 0.07, dw + 0.02)
        m.box(cs, "arriere_porte_battee_%s" % sn(side), b0, y0 + 0.03, zi + 0.02, b1, y1, zi + 0.065, "beam_v")
    m.box(cs, "arriere_porte_battee_h", -dw, y1 - 0.05, zi + 0.04, dw, y1 + 0.02, zi + 0.085, "beam_h")
    d = dict(x0=min(xh, xl), x1=max(xh, xl), y0=y0, y1=y1, zo=zo, zi=zi, hinge=hs, xc=xc)
    if o.get("door_deco"):
        o["door_deco"](m, pb, d)
    return {"bone": "porte", "axis": "y", "angle": -hs * float(o.get("door_angle", 100.0))}


def rear_wall(m, S, cs, o):
    """Paroi arriere : porte centrale animee (os porte, rear_door), deux petites fenetres eclairees, panneaux
    encadres, lisse, sabliere, corniche, fronton. Renvoie l'entree doors de la porte."""
    XW, YF, YE, ZB = S["XW"], S["YF"], S["YE"], S["ZB"]
    za, zb = ZB, ZB + 0.08
    lining = o.get("lining", "lambris")
    pm = {"all": "beam_v", "-z": o.get("panel", "panel"), "+z": lining}
    dw = 0.36
    dy1 = YE - 0.36
    door = rear_door(m, S, cs, o, dw, dy1)
    fm = o.get("frame_mat_v", "beam_v")
    for side in (1, -1):
        x0, x1 = xs(side, dw, dw + 0.1)
        m.box(cs, "arriere_porte_chamb_%s" % sn(side), x0, YF + 0.08, ZB - 0.09, x1, dy1 + 0.1, ZB + 0.12, fm)
    m.box(cs, "arriere_porte_linteau", -dw - 0.02, dy1, ZB - 0.11, dw + 0.02, dy1 + 0.1, ZB + 0.04,
          o.get("frame_mat", "beam_h"))
    m.box(cs, "arriere_porte_fronton", -dw - 0.12, dy1 + 0.08, ZB - 0.13, dw + 0.12, dy1 + 0.16, ZB + 0.06,
          o.get("trim_mat", "trim_s"))
    m.box(cs, "arriere_imposte", -dw - 0.02, dy1 + 0.14, za, dw + 0.02, YE + 0.02, zb, pm)
    # fenetres et panneaux de part et d'autre
    wx0, wx1 = dw + 0.24, XW - 0.3
    wy0, wy1 = YF + 0.66, YE - 0.3
    for side in (1, -1):
        s = sn(side)
        x0, x1 = xs(side, dw + 0.08, XW - 0.11)
        m.box(cs, "arriere_allege_%s" % s, x0, YF + 0.11, za, x1, wy0 - 0.1, zb,
              {"all": "beam_v", "-z": o.get("panneau_l", "panneau_l"), "+z": lining})
        m.box(cs, "arriere_bandeau_%s" % s, x0, wy1 + 0.06, za, x1, YE + 0.02, zb, pm)
        for k, (xa, xb) in enumerate(((dw + 0.08, wx0 - 0.06), (wx1 + 0.06, XW - 0.11))):
            q0, q1 = xs(side, xa, xb)
            m.box(cs, "arriere_trumeau_%s_%d" % (s, k), q0, wy0 - 0.1, za, q1, wy1 + 0.06, zb, pm)
        g0, g1 = xs(side, wx0, wx1)
        m.box(cs, "glow_arriere_vitre_%s" % s, g0, wy0, ZB + 0.088, g1, wy1, ZB + 0.112,
              {"all": None, "-z": o.get("glass", "glow_window"),
               "+z": o.get("glass_in", o.get("glass", "glow_window"))})
        c0, c1 = xs(side, wx0 - 0.08, wx1 + 0.08)
        cm = o.get("casing_mat", o.get("frame_mat", "beam_h"))
        m.box(cs, "arriere_chamb_h_%s" % s, c0, wy1, ZB - 0.065, c1, wy1 + 0.08, ZB + 0.03, cm)
        m.box(cs, "arriere_chamb_b_%s" % s, c0, wy0 - 0.08, ZB - 0.065, c1, wy0, ZB + 0.03, cm)
        for k, (xa, xb) in enumerate(((wx0 - 0.08, wx0), (wx1, wx1 + 0.08))):
            q0, q1 = xs(side, xa, xb)
            m.box(cs, "arriere_chamb_%s_%d" % (s, k), q0, wy0, ZB - 0.065, q1, wy1, ZB + 0.03,
                  o.get("frame_mat_v", "beam_v"))
        q0, q1 = xs(side, (wx0 + wx1) / 2 - 0.025, (wx0 + wx1) / 2 + 0.025)
        m.box(cs, "arriere_meneau_%s" % s, q0, wy0 - 0.02, ZB - 0.045, q1, wy1 + 0.02, ZB + 0.0,
              o.get("mullion_mat", cm))
        s0, s1 = xs(side, wx0 - 0.12, wx1 + 0.12)
        m.box(cs, "arriere_appui_%s" % s, s0, wy0 - 0.15, ZB - 0.15, s1, wy0 - 0.08, ZB + 0.03,
              o.get("sill_mat", "beam_h"))
    rm = o.get("rail_mat", "beam_h")
    m.box(cs, "arriere_lisse", -XW + 0.12, YF - 0.02, ZB - 0.07, XW - 0.12, YF + 0.13, ZB + 0.1,
          {"all": rm, "+x": "end", "-x": "end"})
    m.box(cs, "arriere_sabliere", -XW + 0.2, YE, ZB - 0.07, XW - 0.2, YE + 0.14, ZB + 0.15,
          {"all": rm, "+x": "end", "-x": "end"})
    m.box(cs, "arriere_corniche", -XW + 0.09, YE + 0.12, ZB - 0.1, XW - 0.09, YE + 0.2, ZB + 0.035,
          o.get("cornice_mat", "trim_s"))
    gable_and_medallion(m, S, cs, False, o)
    return door


def gable_and_medallion(m, S, cs, front, o):
    """Fronton sous la voute (tranches), medaillon a l'embleme."""
    zo = S["ZF"] if front else S["ZB"]
    s = 1 if front else -1
    za, zb = min(zo, zo - s * 0.08), max(zo, zo - s * 0.08)
    k_out = "+z" if front else "-z"
    k_in = "-z" if front else "+z"
    nm = "avant" if front else "arriere"
    gm = {"all": "beam_h", k_out: o.get("gable_mat", o.get("panel", "panel")), k_in: o.get("lining", "lambris")}
    y0 = S["YE"] + 0.16
    cl.gable(m, cs, "fronton_%s" % nm, S["yc"], S["Rr"], y0, za, zb, gm, margin=0.06, xmax=S["XW"] - 0.02)
    my = (y0 + roof_y(S, 0.0, True)) / 2
    cl.hang(m, cs, "cut_%s_medaillon" % nm, (0.0, my + 0.2, zo + s * 0.02), 0.4, 0.4, (0, 0, s), "cut_medallion")


# ---------------------------------------------------------------- toit
def roof(m, S, cs, o):
    yc, Rr, amax = S["yc"], S["Rr"], S["amax"]
    n = o.get("roof_n", 7)
    th = 0.07
    mat = o.get("roof_mat", {"all": "canvas_in", "+y": "canvas", "-y": "canvas_in"})
    cl.arc_strips(m, cs, "toit", yc, Rr, amax, S["ZRB"] + 0.07, S["ZRF"] - 0.05, n, th, mat)
    rib = o.get("rib_mat", {"all": "beam_h", "+y": "trim_s"})
    board = o.get("board_mat", {"all": "beam_h", "+z": o.get("panel", "panel"), "-z": o.get("panel", "panel")})
    trim = o.get("board_trim", "trim_s")
    caps = []
    # planches de rive cintrees (avant / arriere) : epaisses, galon dore, embouts
    for k, (zc, s) in enumerate(((S["ZRF"] - 0.07, 1), (S["ZRB"] + 0.07, -1))):
        nm = ("rive_avant", "rive_arriere")[k]
        cl.arch_rib(m, cs, nm, yc, Rr, amax, zc, n, 0.26, 0.12, board, outer=0.05, ext=0.075)
        zt = zc + s * 0.0625
        cl.arch_rib(m, cs, nm + "_galon", yc, Rr, amax, zt, n, 0.06, 0.095, trim, outer=0.08, ext=0.03)
        caps.append((zc, 0.155))
    for k, zz in enumerate(S["RIBS"]):
        cl.arch_rib(m, cs, "arceau_%d" % k, yc, Rr, amax, zz, n, 0.13, 0.1, rib, outer=0.035, ext=0.05)
        caps.append((zz, 0.1))
    # embouts dores au pied des arceaux et des rives
    for k, (zz, hz) in enumerate(caps):
        for side in (1, -1):
            x0, x1 = xs(side, S["XR"] - 0.03, S["XR"] + 0.08)
            m.box(cs, "embout_%d_%s" % (k, sn(side)), x0, S["YR"] - 0.03, zz - hz, x1, S["YR"] + 0.09, zz + hz,
                  o.get("cap_mat", "trim_s"))
    # medaillon a la cle de la rive avant
    ytop = yc + Rr + 0.05
    zf = S["ZRF"] - 0.07
    cl.hang(m, cs, "cut_rive_avant_medaillon", (0.0, ytop + 0.02, zf + 0.14), 0.4, 0.4, (0, 0, 1), "cut_medallion")
    # lambrequins festonnes (tissu_0 / tissu_1 sur les flancs, tissu_2 sous la rive avant)
    tissus = []
    vm = o.get("valance_mat", "cut_valance")
    if o.get("valance", True):
        for k, side in enumerate((1, -1)):
            b = m.bone("tissu_%d" % k, cs, pivot=(side * (S["XR"] + 0.02), S["YR"] + 0.02, (S["ZRF"] + S["ZRB"]) / 2))
            nseg = 5
            L = (S["ZRF"] - S["ZRB"] - 0.1) / nseg
            for i in range(nseg):
                z0 = S["ZRB"] + 0.05 + i * L
                x = side * (S["XR"] + 0.018 + D * (i % 2))
                cl.hang(m, b, "cut_lambrequin_%d_%d" % (k, i), (x, S["YR"] + 0.03, z0 + L / 2), L + 0.03, 0.34,
                        (side, 0, 0), vm)
            tissus.append(b)
        rin = Rr + 0.05 - 0.26
        b = m.bone("tissu_2", cs, pivot=(0.0, yc + rin, S["ZRF"] - 0.15))
        nseg = 6
        a_max = 56.0
        for i in range(nseg):
            a0 = -a_max + i * 2 * a_max / nseg
            a1 = a0 + 2 * a_max / nseg
            am = math.radians((a0 + a1) / 2)
            # bandes jointives dans un meme plan (bords communs, aucun recouvrement) : bords a x = rin sin(a)
            xa, xb = rin * math.sin(math.radians(a0)), rin * math.sin(math.radians(a1))
            wseg = xb - xa
            x, y = (xa + xb) / 2, yc + rin * math.cos(am)
            cl.hang(m, b, "cut_lambrequin_avant_%d" % i, (x, y + 0.03, S["ZRF"] - 0.17), wseg, 0.28,
                    (0, 0, 1), vm)
            # 1.44 : avec des lanternes du modele (o["lantern_fn"]), les bandes des bouts (au-dela de la voute) sont
            # accrochees au fleuron de la potence avant par un crochet dore (elles flottaient a quelques centimetres
            # devant lui) ; une lanterne rapportee (lantern_att) les touche deja
            side = 1 if x > 0 else -1
            out = o.get("lantern_out", 0.4)
            fx, fz = side * (S["XW"] + out + 0.053), S["ZF"] + out + 0.053
            fy = o.get("lantern_y", S["YE"] - 0.2)
            zl = S["ZRF"] - 0.17
            if not o.get("lantern_att") and min(xa, xb) + 0.03 < fx < max(xa, xb) - 0.03 and fz + 0.03 < zl \
                    and y - 0.25 < fy < y + 0.09:
                m.box(b, "lambrequin_avant_crochet_%d" % i, fx - 0.016, min(fy - 0.03, y - 0.02), fz - 0.02,
                      fx + 0.016, fy + 0.03, zl + 0.012, o.get("finial_mat", "trim_s"))
        tissus.append(b)
    return tissus


# ---------------------------------------------------------------- bagages poses sur la voute
LUGGAGE_DEFAULT = [
    dict(kind="ballot", x=0.0, z=(-2.56, -1.82), w=1.0, h=0.52, lash=(-2.47, -2.17),
         top=[dict(kind="caisse", dx=-0.1, z=(-2.36, -2.0), w=0.6, h=0.34)]),
    dict(kind="tonneau_x", x=0.0, zc=-1.3, r=0.3, L=0.92),
    dict(kind="sac", x=0.3, z=(-0.72, -0.36), w=0.36, h=0.34),
    dict(kind="sac", x=-0.32, z=(-0.7, -0.38), w=0.34, h=0.3),
    dict(kind="ballot", x=-0.05, z=(-0.28, 0.52), w=0.95, h=0.48, lash=(-0.16, 0.38),
         top=[dict(kind="corde", dx=0.15, zc=0.12, r=0.17)]),
    dict(kind="caisse", x=-0.28, z=(0.6, 1.1), w=0.55, h=0.45, lash=(0.85,)),
    dict(kind="tonneau", x=0.36, zc=0.84, r=0.24, h=0.55),
    dict(kind="caisse", x=0.0, z=(1.22, 1.7), w=0.7, h=0.36, lash=(1.46,)),
    dict(kind="rouleau", x=0.88, z=(-2.5, -0.5), r=0.15),
    dict(kind="rouleau", x=-0.88, z=(-1.9, 0.4), r=0.15),
]
EMB = 0.045         # enfoncement des bagages dans la toile (jamais de jour sous un bord)


def roof_angles(S, o):
    """Angles (degres) des bandes de toile et des segments d'arceaux : un bagage incline ne leur est jamais
    parallele."""
    n = o.get("roof_n", 7)
    step = 2.0 * S["amax"] / (2 * n)
    return [-S["amax"] + (i + 0.5) * step for i in range(2 * n)]


def roof_seat(S, xc, avoid=()):
    """Point de pose sur la toile (surface exterieure) a l'abscisse xc et pente (degres)."""
    R = S["Rr"]
    a = math.degrees(math.asin(max(-0.9, min(0.9, xc / R))))
    if abs(a) < 0.5:
        a = 0.0
    for am in avoid:
        if abs(a - am) < 0.45:
            a = am + (0.45 if a >= am else -0.45)
    r = math.radians(a)
    return np.array([R * math.sin(r), S["yc"] + R * math.cos(r), 0.0]), a


class Pile:
    """Pile de bagages posee sur la voute en (x, z) : inclinee selon la pente (un seul repere tourne pour toute la
    pile), chaque objet enfonce de 0.03 dans celui du dessous ; os bagage_k (pivot = point de pose)."""

    def __init__(self, m, S, cs, k, x, zc, avoid):
        self.m, self.S = m, S
        self.P, self.a = roof_seat(S, x, avoid)
        self.P[2] = zc
        self.bone = m.bone("bagage_%d" % k, cs, pivot=tuple(self.P))
        self.fr = None if self.a == 0.0 else cl.Frame(tuple(self.P), cl._rz(-self.a))
        self.y = self.P[1] - EMB
        self.name = "bagage_%d" % k
        self.items = []         # (x0, x1, z0, z1, top) dans le repere de la pile
        self.atts = []          # pieces rapportees posees sur la pile
        self.n = 0
        self.forb = roof_planes(S)

    def box(self, nm, x0, y0, z0, x1, y1, z1, mat):
        return self.m.box(self.bone, "%s_%s" % (self.name, nm), x0, y0, z0, x1, y1, z1, mat, frame=self.fr)

    def world(self, p):
        return self.fr.apply(p) if self.fr is not None else np.array(p, float)


def _ballot(pl, it, o, base):
    """1.44 : ballot d'etoffe (remplace les malles cerclees, qui ressemblaient a des coffres) : balle de toile cousue,
    dessus bombe en retrait, oreilles de toile nouees aux deux bouts ; deux liens de corde en travers si la pile n'est
    pas arrimee (sinon les cordes d'arrimage en tiennent lieu). it : w, h, z, dx, mat (o["lug_bale"], "toile_ballot" : jute)."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    w, h = it["w"], it["h"]
    z0, z1 = it["z"]
    y = base
    mat = it.get("mat", o.get("lug_bale", "toile_ballot"))
    hb = y + h * 0.74
    pl.box("ballot", x0 - w / 2, y, z0, x0 + w / 2, hb, z1, mat)
    pl.box("ballot_dessus", x0 - w / 2 + 0.05, hb - 0.03, z0 + 0.04, x0 + w / 2 - 0.05, y + h, z1 - 0.04, mat)
    yo = y + h * 0.42
    for i, (za, zb) in enumerate(((z0 - 0.05, z0 + 0.03), (z1 - 0.03, z1 + 0.05))):
        pl.box("oreille_%d" % i, x0 - 0.08, yo - 0.07, za, x0 + 0.08, yo + 0.07, zb, mat)
    for i, zz in enumerate(() if it.get("lash") else (z0 + 0.14, z1 - 0.14)):
        pl.box("lien_%d" % i, x0 - w / 2 - 0.025, y + 0.02, zz - 0.025, x0 + w / 2 + 0.025, y + h * 0.74 + 0.025,
               zz + 0.025, o.get("lash_mat", "rope_h"))
    pl.items.append((x0 - w / 2, x0 + w / 2, z0, z1, y + h))
    return y + h


def _caisse(pl, it, o, base):
    x0 = pl.P[0] + it.get("dx", 0.0)
    w, h = it["w"], it["h"]
    z0, z1 = it["z"]
    y = base
    pl.box("caisse", x0 - w / 2, y, z0, x0 + w / 2, y + h, z1,
           {"all": it.get("mat", "crate_side"), "+y": it.get("top_mat", "crate_top")})
    for i, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        xa, xb = sorted((x0 + sx * (w / 2 - 0.04), x0 + sx * (w / 2 + 0.025)))
        za, zb = sorted(((z0 + z1) / 2 + sz * ((z1 - z0) / 2 - 0.04), (z0 + z1) / 2 + sz * ((z1 - z0) / 2 + 0.025)))
        pl.box("montant_%d" % i, xa, y + 0.02, za, xb, y + h - 0.025, zb, {"all": "beam_v", "+y": "end", "-y": "end"})
    pl.items.append((x0 - w / 2, x0 + w / 2, z0, z1, y + h))
    return y + h


def _sac(pl, it, o, base):
    x0 = pl.P[0] + it.get("dx", 0.0)
    w, h = it["w"], it["h"]
    z0, z1 = it["z"]
    y = base
    mat = it.get("mat", o.get("lug_sack", "linen"))
    pl.box("sac", x0 - w / 2, y, z0, x0 + w / 2, y + h * 0.78, z1, mat)
    pl.box("sac_haut", x0 - w / 2 + 0.06, y + h * 0.78 - 0.03, z0 + 0.05, x0 + w / 2 - 0.06, y + h, z1 - 0.05, mat)
    pl.box("sac_lien", x0 - 0.06, y + h - 0.02, (z0 + z1) / 2 - 0.06, x0 + 0.06, y + h + 0.07, (z0 + z1) / 2 + 0.06,
           "rope_v")
    pl.items.append((x0 - w / 2, x0 + w / 2, z0, z1, y + h))
    return y + h


def _corde(pl, it, o, base):
    """Rouleau de corde a plat (octogone) sur le dessus d'une pile."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    r, zc = it["r"], it["zc"]
    hh = it.get("h", 0.09)
    m = pl.m
    nm = "%s_corde" % pl.name
    m.box(pl.bone, nm, x0 - r * 0.92, base, zc - r * 0.92, x0 + r * 0.92, base + hh, zc + r * 0.92,
          {"all": "rope_h", "+y": "rope_h"}, frame=pl.fr)
    cfr = cl.Frame((x0, base + hh / 2, zc), cl._ry(45), parent=pl.fr)
    m.box(pl.bone, nm + "_b", x0 - r * 0.92, base + 0.05, zc - r * 0.92, x0 + r * 0.92, base + hh + 0.05,
          zc + r * 0.92, {"all": "rope_h"}, frame=cfr)
    return base + hh


def _att(pl, it, o, base):
    """Objet rapporte (bloc d'un mod ou vanilla) pose sur le dessus de la pile : rien dans le modele, une entree
    attachments (os de la pile) ; it : item, fallback, scale, dx, zc, h (hauteur du modele de bloc, 0..1), sink
    (enfoncement), yaw."""
    s = it["scale"]
    x0 = pl.P[0] + it.get("dx", 0.0)
    yb = base - it.get("sink", 0.004)
    c = pl.world([x0, yb + 0.5 * s, it["zc"]])
    if not isinstance(pl.m, _Dry):
        rz = 0.0 if pl.fr is None else pl.a     # inclinaison de la pile (repere .bbmodel : z inverse)
        pl.atts.append(attachment(pl.name, it["item"], c, s, it.get("fallback"), block=it.get("block", True),
                                  rot=(0.0, it.get("yaw", 0.0), rz), light=it.get("light"), state=it.get("state")))
    return yb + it.get("h", 1.0) * s


ITEMS = {"ballot": _ballot, "caisse": _caisse, "sac": _sac, "corde": _corde, "att": _att}


def _lash(m, pl, zr, k, o):
    """Corde d'arrimage en travers de la pile a z = zr, plaquee contre les objets : monte le long du flanc de l'objet
    du bas (depuis la toile), suit les dessus et flancs des objets empiles, redescend de l'autre cote ; troncons
    droits (repere de la pile) alternes de 0.025 en z, bouts prolonges de 7 cm au-dela des coins (noeuds ; jamais de
    face commune entre deux troncons ni avec la levre d'un couvercle)."""
    its = [t for t in pl.items if t[2] < zr < t[3]]
    if not its:
        return
    base = pl.y
    pts = [(its[0][0], base)]
    for i, t in enumerate(its):
        if i:
            pts.append((t[0], its[i - 1][4]))
        pts.append((t[0], t[4]))
    rpts = [(t[1], t[4]) for t in its]
    rr = []
    for i in range(len(its) - 1, -1, -1):
        rr.append(rpts[i])
        rr.append((its[i][1], its[i - 1][4] if i else base))
    pts += rr
    th = o.get("lash_th", 0.045)
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        zz = zr + 0.025 * (i % 2)
        L = math.hypot(xb - xa, yb - ya) + 0.14
        cx, cy = (xa + xb) / 2, (ya + yb) / 2
        if abs(yb - ya) > abs(xb - xa):
            lo, hi = (cx - th / 2, cy - L / 2, zz - th / 2), (cx + th / 2, cy + L / 2, zz + th / 2)
        else:
            lo, hi = (cx - L / 2, cy - th / 2, zz - th / 2), (cx + L / 2, cy + th / 2, zz + th / 2)
        m.box(pl.bone, "%s_corde_%d_%d" % (pl.name, k, i), lo[0], lo[1], lo[2], hi[0], hi[1], hi[2],
              o.get("lash_mat", "rope_h"), frame=pl.fr)


class _Dry:
    """Modele factice : note les plans z (et l'etendue en x) des boites d'un bagage sans rien creer."""

    def __init__(self):
        self.z = []
        self.x = [9.0, -9.0]

    def bone(self, name, parent, pivot=None):
        return None

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, frame=None):
        pts = np.array([[a, b, c] for a in (x0, x1) for b in (y0, y1) for c in (z0, z1)], float)
        if frame is not None:
            pts = np.array([frame.apply(q) for q in pts])
        zz = sorted(set(round(float(v), 6) for v in pts[:, 2]))
        if len(zz) == 2:            # boite dont deux faces restent perpendiculaires a z
            self.z += zz
        self.x = [min(self.x[0], float(pts[:, 0].min())), max(self.x[1], float(pts[:, 0].max()))]


def roof_planes(S):
    """Plans z des rives (planche et galon) et des arceaux du toit (segments alternes), bouts des bandes de toile."""
    alt = 1.5 / 64
    zs = [S["ZRB"] + 0.07, S["ZRF"] - 0.05]
    for zc, s in ((S["ZRF"] - 0.07, 1), (S["ZRB"] + 0.07, -1)):
        for c, d in ((zc, 0.12), (zc + s * 0.0625, 0.095)):
            zs += [c - d / 2, c + d / 2, c - d / 2 + alt, c + d / 2 + alt]
    for zz in S["RIBS"]:
        zs += [zz - 0.05, zz + 0.05, zz - 0.05 + alt, zz + 0.05 + alt]
    return zs


def _build_item(m, S, cs, k, it, o, avoid, dz, atts=None):
    """Construit le bagage it decale de dz en z (m peut etre un _Dry) ; renvoie le haut atteint ; les pieces
    rapportees de la pile vont dans atts."""
    kind = it["kind"]

    def sz(z):
        return (z[0] + dz, z[1] + dz)
    if kind in ITEMS:
        z0, z1 = sz(it["z"])
        pl = Pile(m, S, cs, k, it["x"], (z0 + z1) / 2, avoid)
        y = ITEMS[kind](pl, dict(it, z=(z0, z1)), o, pl.y)
        for sub in it.get("top", ()):
            sub = dict(sub)
            if "z" in sub:
                sub["z"] = sz(sub["z"])
            if "zc" in sub:
                sub["zc"] = sub["zc"] + dz
            y = ITEMS[sub["kind"]](pl, sub, o, y - 0.03)
        for j, zr in enumerate(it.get("lash", ())):
            _lash(m, pl, zr + dz, j, o)
        if atts is not None:
            atts += pl.atts
        return float(pl.world([pl.P[0], y, pl.P[2]])[1])
    zc = it.get("zc", sum(it.get("z", (0, 0))) / 2) + dz
    P, _a = roof_seat(S, it["x"])
    b = m.bone("bagage_%d" % k, cs, pivot=(float(P[0]), float(P[1]), zc))
    nm = "bagage_%d" % k
    if kind == "tonneau_x":
        r = it["r"]
        cl.lying_barrel(m, b, nm + "_tonneau", (P[0], P[1] - EMB + r * 0.92, zc), r, it["L"], axis="x")
        return P[1] - EMB + r * 1.84
    if kind == "tonneau":
        r, h = it["r"], it["h"]
        yb = P[1] - EMB - r * abs(it["x"]) / S["Rr"]
        cl.cylinder_y(m, b, nm + "_tonneau", (P[0], yb, zc), r, h, "barrel_side", end="barrel_top")
        for i, yy in enumerate((yb + h * 0.2, yb + h * 0.72)):
            m.box(b, "%s_cercle_%d" % (nm, i), P[0] - r * 0.92 - 0.025, yy, zc - r * 0.92 - 0.025,
                  P[0] + r * 0.92 + 0.025, yy + 0.06, zc + r * 0.92 + 0.025, "iron_s")
        return yb + h
    # rouleau (couverture, tapis) couche le long de z sur la pente
    r = it["r"]
    z0, z1 = sz(it["z"])
    nrm = P - np.array([0.0, S["yc"], 0.0])
    nrm /= np.linalg.norm(nrm)
    c = P + nrm * (r * 0.92 - 0.008)
    cl.bedroll(m, b, nm + "_rouleau", (c[0], c[1], (z0 + z1) / 2), r, z1 - z0, strap=it.get("strap", "leather"),
               axis="z")
    return c[1] + r


def luggage(m, S, cs, o):
    """Bagages poses directement sur la toile (pas de galerie) : ballots, caisses, sacs, tonneaux, couvertures
    roulees, arrimes par des cordes ; chaque pile dans un os bagage_k. Chaque bagage est decale en z (au plus
    6 cm) pour que ses faces ne tombent jamais a moins de 2 cm d'une face d'arceau, de rive ou d'un bagage voisin.
    Renvoie le haut de la pile la plus haute et les pieces rapportees posees sur les piles."""
    avoid = roof_angles(S, o)
    atts = []
    forb = roof_planes(S)
    placed = []                 # (x0, x1, plans z) des bagages deja poses
    top = S["YC"]
    for k, it in enumerate(o.get("luggage", LUGGAGE_DEFAULT)):
        best = None
        for step in range(26):
            for dz in ((0.0,) if step == 0 else (0.004 * step, -0.004 * step)):
                d = _Dry()
                _build_item(d, S, cs, k, it, o, avoid, dz)
                fz = list(forb)
                for x0, x1, zs in placed:
                    if x0 < d.x[1] and d.x[0] < x1:
                        fz += zs
                gap = min((abs(a - b) for a in d.z for b in fz), default=1.0)
                if best is None or gap > best[0] + 1e-9:
                    best = (gap, dz, d)
                if gap >= 0.021:
                    break
            if best[0] >= 0.021:
                break
        _gap, dz, d = best
        if _gap < 0.0175:
            print("  bagage_%d : ecart %.4f malgre le decalage" % (k, _gap))
        top = max(top, _build_item(m, S, cs, k, it, o, avoid, dz, atts))
        placed.append((d.x[0], d.x[1], d.z))
    return top, atts



# ---------------------------------------------------------------- perron, habitacle (1.44 : plus d'escaliers)
def porch(m, S, cs, o):
    XW, ZF, ZP, yf = S["XW"], S["ZF"], S["ZP"], S["YF"]
    z0, z1 = ZF + 0.3, ZP - 0.2
    pm = o.get("panel", "panel")
    m.box(cs, "banquette_coffre", -0.62, yf - 0.02, z0, 0.62, yf + 0.33, z1, {"all": "beam_v", "+z": pm, "+y": "planks"})
    m.box(cs, "banquette_coussin", -0.6, yf + 0.31, z0 + 0.03, 0.6, yf + 0.43, z1 - 0.02, "cushion")
    m.box(cs, "banquette_dossier", -0.62, yf + 0.31, z0 - 0.09, 0.62, yf + 0.8, z0 - 0.02,
          {"all": "beam_v", "+z": pm})
    m.box(cs, "banquette_dossier_coussin", -0.57, yf + 0.46, z0 - 0.04, 0.57, yf + 0.74, z0 + 0.05, "cushion")
    m.box(cs, "banquette_dossier_haut", -0.69, yf + 0.78, z0 - 0.115, 0.69, yf + 0.85, z0 + 0.01,
          o.get("trim_mat", "trim_s"))
    for side in (1, -1):
        x = side * 0.69
        m.box(cs, "accoudoir_%s" % sn(side), x - 0.05, yf + 0.31, z0 - 0.06, x + 0.05, yf + 0.58, z1 - 0.02, "beam_v")
        m.box(cs, "accoudoir_%s_haut" % sn(side), x - 0.09, yf + 0.56, z0 - 0.11, x + 0.09, yf + 0.63, z1 + 0.01,
              o.get("trim_mat", "trim_s"))
    fr = cl.Frame((0.0, yf + 0.12, ZP + 0.04), cl._rx(-32))
    m.box(cs, "repose_pieds", -0.74, yf + 0.02, ZP + 0.0, 0.74, yf + 0.24, ZP + 0.07, {"all": "beam_h", "+z": pm},
          frame=fr)
    m.box(cs, "repose_pieds_bord", -0.78, yf - 0.03, ZP - 0.07, 0.78, yf + 0.05, ZP + 0.03, o.get("trim_mat", "trim_s"))
    for side in (1, -1):
        x = side * (XW - 0.08)
        m.box(cs, "perron_poteau_%s" % sn(side), x - 0.07, yf - 0.03, ZP - 0.16, x + 0.07, yf + 0.56, ZP - 0.03,
              {"all": o.get("post_mat", "beam_v"), "+y": "end"})
        m.box(cs, "perron_pommeau_%s" % sn(side), x - 0.05, yf + 0.54, ZP - 0.14, x + 0.05, yf + 0.64, ZP - 0.05,
              o.get("finial_mat", "trim_s"))
        m.box(cs, "perron_main_%s" % sn(side), x - 0.048, yf + 0.42, ZF + 0.235, x + 0.048, yf + 0.5, ZP - 0.14,
              "beam_h")
        m.box(cs, "perron_garde_%s" % sn(side), x - 0.025, yf - 0.03, ZF + 0.185, x + 0.025, yf + 0.44, ZP - 0.12,
              {"all": "beam_v", "+x": pm, "-x": pm})
        m.box(cs, "perron_lisse_%s" % sn(side), x - 0.045, yf + 0.16, ZF + 0.21, x + 0.045, yf + 0.23, ZP - 0.1,
              o.get("trim_mat", "trim_s"))
    return dict(seat=(0.0, yf + 0.43, (z0 + z1) / 2), reins=(0.0, yf + 0.78, z1 + 0.16))


def cabin(m, S, cs, o):
    """Habitacle : deux banquettes face a face (deux places chacune), tout SOUS l'assise ou contre la paroi : socle a
    facade moulure (o["bench_front"], "banc"), nez dore, coussins d'assise, coussins de dossier contre la paroi (sous
    les fenetres, derriere le buste), joues d'extremite basses (sous les bras). Le volume des passagers (assise + 0.15
    a + 1.4, voir cl.seat_zones) reste libre."""
    XW, ZF, yf = S["XW"], S["ZF"], S["YF"]
    seats = []
    za, zb = ZF - 1.78, ZF - 0.52
    wood = o.get("bench_wood", "beam_v")
    trim = o.get("bench_trim", o.get("trim_mat", "trim_s"))
    cush = o.get("cushion_mat", "cushion")
    # plans en x (flanc gauche ; poteaux a XW - 0.12, doublure a XW - 0.08) : tous a 0.02 au moins les uns des autres
    for side in (1, -1):
        s = sn(side)
        k_aisle = "-x" if side > 0 else "+x"
        x0, x1 = xs(side, XW - 0.6, XW - 0.14)
        m.box(cs, "banc_%s" % s, x0, yf - 0.02, za + 0.055, x1, yf + 0.19, zb - 0.055,
              {"all": wood, "+y": "planks", k_aisle: o.get("bench_front", "banc")})
        n0, n1 = xs(side, XW - 0.63, XW - 0.575)
        m.box(cs, "banc_%s_nez" % s, n0, yf + 0.14, za + 0.08, n1, yf + 0.215, zb - 0.08, trim)
        for k, zc in enumerate((ZF - 1.45, ZF - 0.85)):
            c0, c1 = xs(side, XW - 0.555, XW - 0.18)
            m.box(cs, "coussin_%s_%d" % (s, k), c0, yf + 0.18, zc - 0.25, c1, yf + 0.27, zc + 0.25, cush)
            seats.append(((side * (XW - 0.36), yf + 0.27, zc), 90.0 if side > 0 else 270.0))
            b0, b1 = xs(side, XW - 0.21, XW - 0.14)
            m.box(cs, "dossier_%s_%d" % (s, k), b0, yf + 0.24, zc - 0.23, b1, yf + 0.55, zc + 0.23, cush)
        for j, zz in enumerate((za, zb)):
            j0, j1 = xs(side, XW - 0.65, XW - 0.14)
            m.box(cs, "banc_%s_joue_%d" % (s, j), j0, yf - 0.02, zz - 0.03, j1, yf + 0.37, zz + 0.03,
                  {"all": wood, "+y": trim})
    return seats


def interior(m, S, cs, o, B):
    """1.43 : amenagement commun de l'interieur : tapis d'allee (o["carpet"], "tapis"), lanterne au plafond (os
    lanterne_k, k = o["interior_lantern_k"] ; piece rapportee ou lanterne du modele comme celles du theme), rideaux
    interieurs des fenetres arriere sur tringle, deux etageres ouvertes garnies dans les angles avant (1.44 : elles
    remplacent les bahuts ; fond o["shelf_back"], voir corner_shelf). Le theme meuble ensuite l'arriere
    (o["interior_fn"](m, S, cs, B)). Zones libres : allee |x| < 0.42 ; places assises z > ZF - 1.95
    (cl.seat_zones) ; meubles hauts contre les flancs a z < ZF - 2.0, sous 1.96 contre la paroi arriere (fenetres)."""
    XW, YF, YE, ZB, ZF = S["XW"], S["YF"], S["YE"], S["ZB"], S["ZF"]
    trim = o.get("trim_mat", "trim_s")
    # tapis d'allee, de la porte arriere a la porte avant
    m.box(cs, "tapis", -0.36, YF - 0.03, ZB + 0.17, 0.36, YF + 0.018, ZF - 0.15,
          {"all": o.get("carpet_edge", "beam_h"), "+y": o.get("carpet", "tapis")})
    # lanterne au plafond, au-dessus de l'arriere amenage
    k = o.get("interior_lantern_k", 6)
    zl = o.get("interior_lantern_z", -1.1)
    yb = roof_y(S, 0.0, True)
    m.box(cs, "plafond_rosace", -0.065, yb - 0.05, zl - 0.065, 0.065, yb + 0.015, zl + 0.065, o.get("rose_mat", trim))
    hook = (0.0, yb - 0.05, zl)
    la = o.get("lantern_att")
    lights = B["lights"]
    if la:
        _att_lantern(m, cs, k, hook, o.get("interior_chain", 0.2), la.get("interior_scale", 0.62), la, B["atts"],
                     lights)
    else:
        lfn = o.get("lantern_fn", cl.lantern)
        lk = dict(w=0.24, hg=0.22, chain=o.get("interior_chain", 0.2), metal=o.get("lantern_metal", "trim_s"))
        lk.update(o.get("interior_lantern_kw", {}))
        lights.append(lfn(m, cs, k, hook, **lk))
    # rideaux interieurs des fenetres arriere (sur tringle, de part et d'autre de la vitre)
    dw = 0.36
    wx0, wx1 = dw + 0.24, XW - 0.3
    wy1 = YE - 0.3
    for side in (1, -1):
        s = sn(side)
        r0, r1 = xs(side, wx0 - 0.1, wx1 + 0.1)
        m.box(cs, "arriere_tringle_%s" % s, r0, wy1 + 0.065, ZB + 0.125, r1, wy1 + 0.1, ZB + 0.16, trim)
        for j, xx in enumerate((wx0 - 0.07, wx1 + 0.07)):     # 1.44 : pattes vissees dans le bandeau
            q0, q1 = xs(side, xx - 0.015, xx + 0.015)
            m.box(cs, "arriere_tringle_%s_patte_%d" % (s, j), q0, wy1 + 0.07, ZB + 0.06, q1, wy1 + 0.095, ZB + 0.14,
                  "iron_s")
        for j, xx in enumerate((wx0 - 0.0, wx1 + 0.0)):
            cl.hang(m, cs, "cut_arriere_rideau_in_%s_%d" % (s, j), (side * xx, wy1 + 0.075, ZB + 0.18), 0.13,
                    (wy1 - YF - 0.66) * 0.92, (0, 0, 1), o.get("drape_in", "cut_drape"), flip=(j == 0) == (side > 0))
    # etageres ouvertes des angles avant (entre le bout des banquettes et la paroi avant, sous les fenetres) ;
    # le theme pose ses objets sur le dessus (y = cupboard_h + 0.04)
    for side in (1, -1):
        corner_shelf(m, S, cs, o, side)
    if o.get("interior_fn"):
        o["interior_fn"](m, S, cs, B)


# ---------------------------------------------------------------- meubles d'interieur (outils des themes)
def shelves(m, cs, name, side, z0, z1, y0, y1, depth, o, n=3, back=None, fill=None, XW=1.1):
    """Etagere contre un flanc (side) de z0 a z1, de y0 a y1, profondeur depth depuis la paroi interieure : montants,
    n planches, fond (back) ; fill = [(materiau ou None)] par case (rangees du bas vers le haut) : bloc de garniture
    (livres, bocaux, ...) pose sur chaque planche. Renvoie les y des planches."""
    xi = XW - 0.14                     # 2 cm devant les poteaux, 6 cm devant la doublure
    wood = o.get("shelf_wood", "beam_v")
    if back:
        b0, b1 = xs(side, xi - 0.04, xi)
        m.box(cs, name + "_fond", b0, y0, z0 + 0.02, b1, y1, z1 - 0.02, back)
    a0, a1 = xs(side, xi - depth, xi - 0.02)
    for j, zz in enumerate((z0, z1 - 0.045)):
        m.box(cs, "%s_montant_%d" % (name, j), a0, y0 - 0.02, zz, a1, y1, zz + 0.045, wood)
    ys = [y0 + (y1 - y0 - 0.04) * i / n for i in range(n + 1)]
    for i, yy in enumerate(ys):
        p0, p1 = xs(side, xi - depth, xi - 0.06)
        m.box(cs, "%s_planche_%d" % (name, i), p0, yy, z0 + 0.045, p1, yy + 0.04, z1 - 0.045,
              {"all": wood, "+y": "planks"})
        if fill and i < n and i < len(fill) and fill[i]:
            f0, f1 = xs(side, xi - depth + 0.03, xi - 0.065)
            h = min(0.27, (ys[i + 1] - yy) - 0.06)
            m.box(cs, "%s_garniture_%d" % (name, i), f0, yy + 0.04, z0 + 0.065, f1, yy + 0.04 + h, z1 - 0.065,
                  fill[i])
    return ys


def barrel(m, cs, name, c, r, h, o=None, axis="y", hoops="iron_s"):
    """Tonneau du modele : prisme octogonal (douelles barrel_side, fonds barrel_top) et deux cercles de fer ; c = centre
    de la base (axis y, debout) ou centre (axis x / z, couche)."""
    o = o or {}
    side, top = o.get("barrel_side", "barrel_side"), o.get("barrel_top", "barrel_top")
    x, y, z = c
    if axis == "y":
        cl.cylinder_y(m, cs, name, c, r, h, side, end=top)
        for k, f in enumerate((0.22, 0.78)):
            yy = y + h * f
            m.box(cs, "%s_cercle_%d" % (name, k), x - r * 0.92 - 0.018, yy - 0.02, z - r * 0.92 - 0.018,
                  x + r * 0.92 + 0.018, yy + 0.02, z + r * 0.92 + 0.018, hoops)
    elif axis == "z":
        cl.cylinder_z(m, cs, name, c, r, h, side, end=top)
        for k, f in enumerate((-0.28, 0.28)):
            zz = z + h * f
            m.box(cs, "%s_cercle_%d" % (name, k), x - r * 0.92 - 0.018, y - r * 0.92 - 0.018, zz - 0.02,
                  x + r * 0.92 + 0.018, y + r * 0.92 + 0.018, zz + 0.02, hoops)
    else:
        cl.cylinder_x(m, cs, name, c, r, h, side, end=top)
        for k, f in enumerate((-0.28, 0.28)):
            xx = x + h * f
            m.box(cs, "%s_cercle_%d" % (name, k), xx - 0.02, y - r * 0.92 - 0.018, z - r * 0.92 - 0.018,
                  xx + 0.02, y + r * 0.92 + 0.018, z + r * 0.92 + 0.018, hoops)


def corner_shelf(m, S, cs, o, side):
    """1.44 : etagere ouverte d'un angle avant (remplace le bahut, meme encombrement : x de XW - 0.55 a XW - 0.15, z de
    ZF - 0.3 a ZF - 0.15, du plancher a o["cupboard_h"]) : fond (face o["shelf_back"]), deux joues, socle, deux
    tablettes, dessus moulure ; garniture posee (engagee de 2 cm) : linge plie et coussin sur le socle, pot couvert et
    caissette sur la tablette du milieu, rouleau d'etoffe sur celle du haut."""
    XW, YF, ZF = S["XW"], S["YF"], S["ZF"]
    s = sn(side)
    wood = o.get("bench_wood", "beam_v")
    trim = o.get("trim_mat", "trim_s")
    z0, z1 = ZF - 0.3, ZF - 0.15
    yt = o.get("cupboard_h", 2.38)
    nm = "etagere_angle_%s" % s
    x0, x1 = xs(side, XW - 0.55, XW - 0.15)
    m.box(cs, nm + "_fond", x0, YF - 0.02, z1 - 0.035, x1, yt, z1, {"all": wood, "-z": o.get("shelf_back", "planks_v")})
    for j, (a, b) in enumerate(((XW - 0.55, XW - 0.505), (XW - 0.195, XW - 0.15))):
        j0, j1 = xs(side, a, b)
        m.box(cs, "%s_joue_%d" % (nm, j), j0, YF - 0.02, z0, j1, yt, z1 - 0.02, wood)
    p0, p1 = xs(side, XW - 0.57, XW - 0.13)
    m.box(cs, nm + "_socle", p0, YF - 0.02, z0 - 0.02, p1, YF + 0.08, z1 - 0.01, wood)
    t0, t1 = xs(side, XW - 0.575, XW - 0.125)
    m.box(cs, nm + "_dessus", t0, yt, z0 - 0.025, t1, yt + 0.04, z1, trim)
    ys = (YF + 0.37, YF + 0.66)
    for i, yy in enumerate(ys):
        a0, a1 = xs(side, XW - 0.525, XW - 0.175)
        m.box(cs, "%s_tablette_%d" % (nm, i), a0, yy - 0.035, z0 + 0.005, a1, yy, z1 - 0.025,
              {"all": wood, "+y": "planks"})
    zc = (z0 + z1) / 2 - 0.012
    # en bas (sur le socle) : linge plie, coussin
    b0, b1 = xs(side, XW - 0.49, XW - 0.21)
    m.box(cs, nm + "_linge", b0, YF + 0.06, zc - 0.05, b1, YF + 0.15, zc + 0.05, o.get("shelf_linen", "linen"))
    c0, c1 = xs(side, XW - 0.47, XW - 0.24)
    m.box(cs, nm + "_coussin", c0, YF + 0.13, zc - 0.045, c1, YF + 0.22, zc + 0.045, o.get("cushion_mat", "cushion"))
    # au milieu : pot couvert et caissette
    yb = ys[0] - 0.02
    cl.cylinder_y(m, cs, nm + "_pot", (side * (XW - 0.42), yb, zc), 0.05, 0.15, o.get("shelf_pot", "barrel_side"),
                  end=o.get("shelf_pot_top", "barrel_top"))
    k0, k1 = xs(side, XW - 0.33, XW - 0.2)
    m.box(cs, nm + "_caissette", k0, yb, zc - 0.045, k1, yb + 0.12, zc + 0.045,
          {"all": "crate_side", "+y": "crate_top"})
    # en haut : rouleau d'etoffe couche
    yb = ys[1] - 0.02
    cl.cylinder_x(m, cs, nm + "_rouleau", (side * (XW - 0.36), yb + 0.05 * 0.92, zc), 0.05, 0.24,
                  o.get("shelf_roll", "fabric"), end=o.get("shelf_roll_end", "linen"))


def side_barrel(m, S, cs, o, side=-1, z0=None, z1=None):
    """1.44 : tonneau d'eau couche sous le plancher entre les roues (flanc droit par defaut ; remplace le coffre
    suspendu) : son dessus engage de 2.5 cm sous le bas de caisse, son flanc interieur dans le caisson ; deux etriers
    de fer montes dans le bas de caisse, robinet de laiton vers l'arriere."""
    XW, YF0 = S["XW"], S["YF0"]
    z0 = S["ZRA"] + S["RR"] + 0.25 if z0 is None else z0
    z1 = S["ZFA"] - S["RF"] - 0.29 if z1 is None else z1
    r = 0.2
    a = r * 0.92
    xc = side * (XW - 0.1)
    yc = YF0 - 0.16 + 0.025 - a
    zc = (z0 + z1) / 2
    L = z1 - z0
    barrel(m, cs, "tonneau_flanc", (xc, yc, zc), r, L, o, axis="z")
    metal = o.get("bracket_mat", "iron_s")
    for k, f in enumerate((-0.28, 0.28)):
        zz = zc + L * f
        e0, e1 = xs(side, XW - 0.1 + a + 0.005, XW - 0.1 + a + 0.045)
        m.box(cs, "tonneau_flanc_etrier_%d" % k, e0, yc - 0.06, zz - 0.035, e1, YF0 - 0.12, zz + 0.035, metal)
    m.box(cs, "tonneau_flanc_robinet", xc - 0.03, yc - 0.1, z0 - 0.07, xc + 0.03, yc - 0.04, z0 + 0.02,
          o.get("handle_mat", "trim_s"))
    m.box(cs, "tonneau_flanc_bec", xc - 0.016, yc - 0.15, z0 - 0.07, xc + 0.016, yc - 0.09, z0 - 0.038,
          o.get("handle_mat", "trim_s"))


def window_box(m, S, cs, name, side, w, plants, box_mat=None, bracket_mat="iron_s", h=0.17, out=0.24,
               plant_h=0.24):
    """1.48 : jardiniere sous une fenetre laterale (w = cotes de la fenetre rendues par window : appui, wz) : bac pose
    sur deux consoles de fer engagees dans la paroi, juste sous l'appui ; plants = liste de materiaux cut_ (plantes,
    herbes) poses dans le bac en plans croises, sans masquer plus que le bas de la vitre."""
    XW = S["XW"]
    wz0, wz1 = w["wz"]
    ys = w["sill"][1] - 0.075 - 0.01         # dessous de l'appui
    y0 = ys - h
    za, zb = wz0 - 0.06, wz1 + 0.06
    x0, x1 = xs(side, XW + 0.075, XW + out)
    bm = box_mat or {"all": "planks_v", "+y": "dirt", "-y": "beam_h"}
    m.box(cs, name, x0, y0, za, x1, ys, zb, bm)
    for k, zz in enumerate((za + 0.07, zb - 0.07)):
        b0, b1 = xs(side, XW - 0.02, XW + out - 0.05)
        m.box(cs, "%s_console_%d" % (name, k), b0, y0 - 0.1, zz - 0.02, b1, y0 + 0.02, zz + 0.02, bracket_mat)
    xc = side * ((XW + 0.075) + (XW + out)) / 2
    n = len(plants)
    for i, pm in enumerate(plants):
        zc = za + (zb - za) * (i + 0.5) / n
        for j, a in enumerate((35.0, 125.0)):
            ar = math.radians(a + 17 * i)
            m.sprite(cs, "cut_%s_plante_%d_%d" % (name, i, j), (xc, ys - 0.02 + plant_h / 2, zc),
                     min(0.26, (zb - za) / n + 0.06), plant_h, cl.basis((math.cos(ar), 0, -math.sin(ar)), (0, 1, 0)),
                     pm, flip=bool(j))


def door_porthole(m, pb, name, d, cy, r=0.12, glass="cut_porthole", ring="brass_s"):
    """Hublot rond sur la face exterieure (-z) du vantail de la porte arriere (dans l'os porte) : verre (plan
    decoupe 3.5 cm devant la face) et bague octogonale (8 barres engagees dans le vantail, diagonales plus saillantes)."""
    x = (d["x0"] + d["x1"]) / 2
    zo = d["zo"]
    cl.hang(m, pb, "glow_cut_" + name, (x, cy + r, zo - 0.035), 2 * r, 2 * r, (0, 0, -1), glass)
    half = r * math.tan(math.radians(22.5)) + 0.012
    for k in range(8):
        zf = zo - 0.06 - 0.024 * (k % 2)
        fr = cl.Frame((x, cy, zo), cl._rz(45.0 * k))
        m.box(pb, "%s_bague_%d" % (name, k), x - half, cy + r - 0.005, zf, x + half, cy + r + 0.05, zo + 0.02,
              ring, frame=fr)


# ---------------------------------------------------------------- lanternes
def scroll_bracket(m, bone, name, wall, hook, o, hook_box=True):
    """Potence de fer forge : bras epais (0.06), gousset plein sous les deux tiers du bras, volute (anneau) sous le
    bras au bout du gousset terminee par une goutte doree, fleuron dore au bout du bras, crochet."""
    mat = o.get("bracket_mat", "iron_s")
    gold = o.get("finial_mat", "trim_s")
    th = o.get("bracket_th", 0.06)
    cl.bracket(m, bone, name, wall, hook, mat=mat, th=th, hook_box=hook_box, gusset=0.62)
    wall, hook = np.array(wall, float), np.array(hook, float)
    y = wall[1]
    p = wall + (hook - wall) * 0.72
    m.box(bone, name + "_volute", p[0] - 0.045, y - 0.17, p[2] - 0.045, p[0] + 0.045, y + 0.008, p[2] + 0.045, mat)
    m.box(bone, name + "_goutte", p[0] - 0.025, y - 0.225, p[2] - 0.025, p[0] + 0.025, y - 0.145, p[2] + 0.025, gold)
    u = hook - wall
    u[1] = 0.0
    u /= max(1e-6, np.linalg.norm(u))
    t = hook + u * 0.075
    m.box(bone, name + "_fleuron", t[0] - 0.03, y - 0.06, t[2] - 0.03, t[0] + 0.03, y + 0.06, t[2] + 0.03, gold)


def _att_lantern(m, cs, k, hook, chain, scale, la, atts, lights):
    """Lanterne rapportee (bloc vanilla suspendu) : os lanterne_k au crochet (pendule) contenant le maillon de fer ;
    la lanterne pend sous le crochet, la chaine vanilla (hang) est tiree jusqu'au crochet."""
    x, y, z = hook
    b = m.bone("lanterne_%d" % k, cs, pivot=hook)
    m.box(b, "lanterne_%d_maillon" % k, x - 0.021, y - 0.085, z - 0.021, x + 0.021, y + 0.012, z + 0.021, "chain")
    top = y - chain
    c = (x, top - (LANTERN_TOP - 0.5) * scale, z)
    item = la.get("items", {}).get(k, la["item"])
    atts.append(attachment("lanterne_%d" % k, item, c, scale, la.get("fallback"), light=la.get("light", "chaude"),
                           hang=True, state={"hanging": "true"}, rot=(0.0, la.get("yaw", {}).get(k, 0.0), 0.0),
                           hook=hook))
    lights.append((x, c[1] - (0.5 - LANTERN_FLAME) * scale, z))


def lanterns(m, S, cs, o, atts=None):
    """Grandes lanternes : quatre aux coins (potence diagonale depuis le poteau d'angle), deux de part et d'autre du
    perron (sous l'auvent, pendues a la rive avant). Avec o["lantern_att"] (item, fallback, light, scale,
    porch_scale), les lanternes sont des blocs vanilla rapportes (atts) pendus aux crochets ; sinon lanternes du
    modele (cl.lantern ou o["lantern_fn"])."""
    XW = S["XW"]
    lights = []
    la = o.get("lantern_att")
    atts = [] if atts is None else atts
    lfn = o.get("lantern_fn", cl.lantern)
    lk = dict(w=0.34, hg=0.3, chain=0.1, metal=o.get("lantern_metal", "trim_s"))
    lk.update(o.get("lantern_kw", {}))
    out = o.get("lantern_out", 0.4)
    k = 0
    y = o.get("lantern_y", S["YE"] - 0.2)
    for front in (True, False):
        zo = S["ZF"] if front else S["ZB"]
        s = 1 if front else -1
        for side in (1, -1):
            hook = (side * (XW + out), y, zo + s * out)
            wall = (side * (XW + 0.02), y, zo + s * 0.02)
            scroll_bracket(m, cs, "potence_%d" % k, wall, hook, o, hook_box=la is None)
            if la:
                _att_lantern(m, cs, k, hook, la.get("chain", 0.11), la.get("scale", 0.9), la, atts, lights)
            else:
                lights.append(lfn(m, cs, k, hook, **lk))
            k += 1
    # lanternes du perron : pendues par une chaine longue a la rive avant
    yb = roof_y(S, 0.92, True) - 0.0
    for side in (1, -1):
        x = side * 0.92
        hook = (x, yb, S["ZRF"] - 0.42)
        lk2 = dict(lk, w=0.28, hg=0.26, chain=max(0.08, yb - (S["YE"] + 0.15)))
        m.box(cs, "piton_%d" % k, x - 0.06, yb - 0.04, S["ZRF"] - 0.48, x + 0.06, yb + 0.12, S["ZRF"] - 0.36, "iron_s")
        if la:
            _att_lantern(m, cs, k, hook, la.get("porch_chain", lk2["chain"] + 0.06), la.get("porch_scale", 0.75), la,
                         atts, lights)
        else:
            lights.append(lfn(m, cs, k, hook, **lk2))
        k += 1
    return lights


# ---------------------------------------------------------------- assemblage
def build(m, S, o=None):
    """Structure commune ; o = options du theme (materiaux, disposition des parois, ...). Renvoie un dict."""
    o = o or {}
    B = running_gear(m, S, o)
    cs = m.bone("caisse", m.root, pivot=(0.0, S["YF0"], (S["ZB"] + S["ZP"]) / 2))
    B["caisse"] = cs
    chassis(m, S, cs, o)
    ZF, ZB = S["ZF"], S["ZB"]
    d0, d1 = S["DOOR"]
    lay_g = o.get("layout_g") or [
        ("window", ZF, d1, {}),
        ("door", d1, d0, {}),
        ("panel", d0, S["ZRA"], {}),
        ("panel", S["ZRA"], ZB, {}),
    ]
    lay_d = o.get("layout_d") or [
        ("window", ZF, d1, {}),
        ("window", d1, d0, {}),
        ("panel", d0, S["ZRA"], {}),
        ("panel", S["ZRA"], ZB, {}),
    ]
    B["windows"] = {1: side_wall(m, S, cs, 1, lay_g, o), -1: side_wall(m, S, cs, -1, lay_d, o)}
    for front in (True, False):
        for side in (1, -1):
            corner_post(m, S, cs, "angle_%s_%s" % ("avant" if front else "arriere", sn(side)), side, front, o)
    B["rideaux"] = front_wall(m, S, cs, o)
    B["doors"] = [rear_wall(m, S, cs, o)]
    B["tissus"] = roof(m, S, cs, o)
    B["atts"] = []
    if o.get("luggage", True) is not False:
        B["lug_top"], la_ = luggage(m, S, cs, o)
        B["atts"] += la_
    else:
        B["lug_top"] = S["YC"]
    B["deck_y"] = S["YC"]
    B["driver"] = porch(m, S, cs, o)
    # 1.44 : plus d'escaliers (porte laterale, porte arriere) ni de coffre suspendu : le bas de caisse et la lisse
    # ferment le dessous des portes ; un tonneau d'eau prend la place du coffre (o["side_barrel"])
    if o.get("side_barrel", True):
        side_barrel(m, S, cs, o)
    # 1.45 : tout ce qui ne se voit que de l'interieur (banquettes, tapis, mobilier, rideaux interieurs, lanterne du
    # plafond, pieces rapportees interieures) dans le groupe interieur (enfant de caisse, sans rotation) : le moteur ne
    # le dessine pas quand la camera est dehors et la porte fermee ; ses pieces rapportees portent "interior": true et
    # ses elements (hors glow_ et cut_) sont nommes lit_* (eclaires par la lanterne interieure)
    ib = m.bone("interieur", cs, pivot=tuple(cs.pivot))
    B["interieur"] = ib
    B["cabin_seats"] = cabin(m, S, ib, o)
    B["lights"] = lanterns(m, S, cs, o, B["atts"])
    n_ext = len(B["atts"])
    if o.get("amenagement", True):
        interior(m, S, ib, o, B)
    for a in B["atts"][n_ext:]:
        a["interior"] = True
    light_interior(ib)
    B["pivots"] = {"roue_ar_g": B["roue_ar_g"], "roue_ar_d": B["roue_ar_d"], "roue_av_g": B["roue_av_g"],
                   "roue_av_d": B["roue_av_d"], "train_avant": B["train_avant"], "brancards": B["hitch"]}
    return B


def light_interior(bone):
    """1.45 : les elements du groupe interieur (et de ses os : lanterne du plafond) sont nommes lit_* (le moteur les
    eclaire par la lanterne interieure, lumiere chaude qui scintille), sauf les glow_ (deja lumineux) et les cut_."""
    for b in bone.boxes:
        if not b.name.startswith(("glow", "cut_", "lit")):
            b.name = "lit_" + b.name
    for ch in bone.children:
        light_interior(ch)


# ---------------------------------------------------------------- descripteur
HORSE_BACK = 2.3        # du point d'attelage a l'origine du cheval (bout des brancards = epaules du cheval)
HORSE_NOSE = 1.95       # de l'origine du cheval au bout du nez


# cotes (longueur, largeur) des caravanes 6 a 10 en 1.43, escaliers compris : la largeur cadre la camera de pilotage
# (CaravanCamera), la longueur la place demandee a l'invocation ; la 1.44 les garde (vue de pilotage inchangee)
FRAME_DIMS = (8.969, 4.859)

# 1.44 : la caisse est solide (on marche sur le toit) : les boites de collision collent a la geometrie visible, ni plus
# hautes ni plus larges qu'elle (a 5 cm pres). Le toit est un arc : on l'approche par des tranches de ROOF_STEP ; les
# objets du toit (bagages et leurs pieces rapportees, chaudiere, cristaux, trophees) par une carte des hauteurs au pas
# ROOF_CELL, regroupee en rectangles de meme hauteur (a ROOF_STEP pres) ; un rectangle de moins de ROOF_MIN_SIDE de
# cote (corne, crete, tige) n'a pas de boite.
ROOF_STEP = 0.06
ROOF_CELL = 0.1
ROOF_MIN_SIDE = 0.2
SOFT_ATTACHMENTS = ("cobweb", "candle", "vines", "lantern", "chain", "lightning_rod", "rope", "torch")


def _obb_corners(o):
    c, A, h = o[2], o[3], o[4]
    return np.array([c + A @ (h * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])


def arc_x(S, y):
    """Demi-largeur de la face exterieure du toit a la hauteur y."""
    d = y - S["yc"]
    return math.sqrt(max(0.0, S["Rr"] ** 2 - d * d))


def roof_object_boxes(S, model, atts):
    """Boites des objets poses sur le toit ou qui le depassent de plus de 15 cm : carte des hauteurs (haut exact des
    elements et des pieces rapportees solides sur la verticale de chaque case) au pas ROOF_CELL ; puis, du plus haut
    au plus bas, le plus grand rectangle de cases dont le haut est a ROOF_STEP pres du sien : une boite au sommet du
    rectangle, jamais plus haute que ce qu'elle couvre (a ROOF_STEP pres), au plus une demi-case plus large."""
    XR, cell = S["XR"], ROOF_CELL
    zr0, zr1 = S["ZRB"] - 0.3, S["ZRF"] + 0.4
    found = [o for o in cl.elem_obbs(model) if "apercu_pieces" not in o[1] and not o[1][0].startswith("lanterne")]
    for o, a in zip(cl.att_obbs(atts), [a for a in atts if a.get("item") or a.get("fallback")]):
        it = (a.get("item") or a.get("fallback") or "").split(":")[-1]
        if not (a.get("hang") or any(k in it for k in SOFT_ATTACHMENTS)):
            found.append(o)
    xs = np.arange(-XR - 0.1 + cell / 2, XR + 0.1, cell)
    zs = np.arange(zr0 + cell / 2, zr1, cell)
    top = np.full((len(xs), len(zs)), -np.inf)
    bot = np.full((len(xs), len(zs)), np.inf)
    for o in found:
        P = _obb_corners(o)
        lo, hi = P.min(0), P.max(0)
        near = 0.0 if lo[0] < 0.0 < hi[0] else min(abs(lo[0]), abs(hi[0]))
        if near > XR or hi[0] > XR + 0.05 or lo[0] < -XR - 0.05 or hi[2] < zr0 or lo[2] > zr1:
            continue
        if hi[1] <= roof_y(S, near) + 0.15 or lo[1] <= S["YE"] - 0.1:
            continue
        mi = np.nonzero((xs >= lo[0]) & (xs <= hi[0]))[0]
        mj = np.nonzero((zs >= lo[2]) & (zs <= hi[2]))[0]
        if not len(mi) or not len(mj):
            continue
        # haut et bas exacts de la boite orientee sur la verticale de chaque case
        gx, gz = np.meshgrid(xs[mi], zs[mj], indexing="ij")
        c, A, h = o[2], o[3], o[4]
        d = np.stack([gx - c[0], -c[1] + 0.0 * gx, gz - c[2]], -1)
        u = d @ A
        v = A[1, :]
        t0 = np.full(gx.shape, -np.inf)
        t1 = np.full(gx.shape, np.inf)
        for k in range(3):
            if abs(v[k]) < 1e-9:
                out_k = np.abs(u[..., k]) > h[k]
                t0[out_k], t1[out_k] = np.inf, -np.inf
                continue
            a_, b_ = (-h[k] - u[..., k]) / v[k], (h[k] - u[..., k]) / v[k]
            t0 = np.maximum(t0, np.minimum(a_, b_))
            t1 = np.minimum(t1, np.maximum(a_, b_))
        hit = t0 <= t1
        sub = np.ix_(mi, mj)
        top[sub] = np.where(hit, np.maximum(top[sub], t1), top[sub])
        bot[sub] = np.where(hit, np.minimum(bot[sub], t0), bot[sub])
    covered = np.isfinite(top)
    done = ~covered
    out = []
    while not done.all():
        i, j = np.unravel_index(np.argmax(np.where(done, -np.inf, top)), top.shape)
        T = top[i, j]
        ok = covered & (top >= T - ROOF_STEP)
        i0 = i1 = i
        j0 = j1 = j
        grown = True
        while grown:
            grown = False
            if i0 > 0 and ok[i0 - 1, j0:j1 + 1].all():
                i0 -= 1
                grown = True
            if i1 < len(xs) - 1 and ok[i1 + 1, j0:j1 + 1].all():
                i1 += 1
                grown = True
            if j0 > 0 and ok[i0:i1 + 1, j0 - 1].all():
                j0 -= 1
                grown = True
            if j1 < len(zs) - 1 and ok[i0:i1 + 1, j1 + 1].all():
                j1 += 1
                grown = True
        rect = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        done[rect] |= top[rect] <= T + 1e-9
        if min(i1 - i0 + 1, j1 - j0 + 1) * cell < ROOF_MIN_SIDE - 1e-9:
            continue
        out.append([xs[i0] - cell / 2, float(bot[rect].min()), zs[j0] - cell / 2, xs[i1] + cell / 2, float(T),
                    zs[j1] + cell / 2])
    # une boite couverte (en plan) par une plus haute est inutile
    keep = []
    for k, b in enumerate(out):
        if not any(c is not b and c[4] >= b[4] - 1e-9 and c[0] <= b[0] + 1e-9 and c[2] <= b[2] + 1e-9
                   and c[3] >= b[3] - 1e-9 and c[5] >= b[5] - 1e-9 and (c[4] > b[4] + 1e-9 or out.index(c) < k)
                   for c in out):
            keep.append(b)
    return keep


def collision_boxes(S, model, atts):
    """1.44 : boites de collision collees a la geometrie (voir ROOF_STEP) : dessous de caisse et perron (jusqu'au
    bas de caisse boulonne), roues (jusqu'a la jante, moyeux exclus), parois (panneaux et moulures, jusque sous
    l'avant-toit ; le perron reste ouvert sous l'auvent), bord de l'avant-toit, tranches du toit, objets du toit."""
    XR, YR, YC, YF = S["XR"], S["YR"], S["YC"], S["YF"]
    xb = S["XW"] + 0.04                                          # cadres et moulures des panneaux : 4 a 6 cm
    xu = S["XW"] + 0.18                                          # bas de caisse boulonne
    xt = max(S["TR"], S["TF"]) + S["wheel_w"] / 2 + 0.045        # jante des roues
    boxes = [
        [-xu, 0.0, S["ZB"] - 0.26, xu, YF, S["ZP"]],
        # roues : la boite inscrite dans le haut de la roue (coin sur le bandage), jamais plus grande qu'elle
        [-xt, 0.0, S["ZRA"] - 0.8 * S["RR"], xt, min(YF, S["hubR"] + 0.6 * S["RR"]), S["ZRA"] + 0.8 * S["RR"]],
        [-xt, 0.0, S["ZFA"] - 0.8 * S["RF"], xt, min(YF, S["hubF"] + 0.6 * S["RF"]), S["ZFA"] + 0.8 * S["RF"]],
        [-xb, YF, S["ZB"] - 0.05, xb, YR - 0.07, S["ZF"] + 0.05],
        [-XR, YR - 0.07, S["ZRB"], XR, YR, S["ZRF"]],
    ]
    y = YR
    while y < YC - 0.015:
        y1 = min(y + ROOF_STEP, YC - 0.01)
        x1 = arc_x(S, y1)
        boxes.append([-x1, y, S["ZRB"], x1, y1, S["ZRF"]])
        y = y1
    boxes += roof_object_boxes(S, model, atts)
    return [[round(float(v), 3) for v in b] for b in boxes]


def descriptor(S, B, model, sound_profile, theme, particles, anchors_extra=None, boxes=None, attachments=None,
               frame_dims=FRAME_DIMS):
    """Descripteur caravanes/caravane_<id>.json. Boites de collision : collision_boxes (1.44)."""
    lo, hi = cl.model_bounds(model)
    hitch = B["hitch"]
    horse_z = hitch[2] + S["SHAFT"] - 0.7
    nose = horse_z + HORSE_NOSE
    rear = float(lo[2])
    length = nose - rear
    width = float(max(hi[0], -lo[0]) * 2)
    if frame_dims:
        length, width = max(length, frame_dims[0]), max(width, frame_dims[1])
        rear = nose - length
    height = float(hi[1])
    seats = [{"pos": list(B["driver"]["seat"]), "yaw": 0.0}]
    for pos, yaw in B["cabin_seats"]:
        seats.append({"pos": list(pos), "yaw": yaw})
    XW = S["XW"]
    if boxes is None:
        boxes = collision_boxes(S, model, list(B.get("atts", [])) if attachments is None else attachments)
    lights = [list(p) for p in B["lights"]]
    anchors = {
        "wheels_front": [0.0, S["hubF"], S["ZFA"]],
        "wheels_rear": [0.0, S["hubR"], S["ZRA"]],
        "axle": [0.0, S["hubR"], (S["ZRA"] + S["ZFA"]) / 2],
        "body": [0.0, (S["YF"] + S["YE"]) / 2, (S["ZB"] + S["ZF"]) / 2],
        "roof": [0.0, S["YC"], (S["ZRB"] + S["ZRF"]) / 2],
        "lanterns": [0.0, float(np.mean([p[1] for p in lights])), float(np.mean([p[2] for p in lights]))],
        "luggage": [0.0, B["deck_y"] + 0.3, (S["DECK"][0] + S["DECK"][1]) / 2],
        "fabric": [XW + 0.17, S["YE"] - 0.5, S["ZRA"]],
        "horse": [0.0, 1.5, horse_z],
        "hooves": [0.0, 0.1, horse_z],
    }
    anchors.update(anchors_extra or {})
    return {
        "seats": seats,
        "hitch": list(hitch),
        "shaft_length": S["SHAFT"],
        "horse_offset": [0.0, 0.0, horse_z],
        "reins": list(B["driver"]["reins"]),
        "wheels": {"front_radius": S["hubF"], "rear_radius": S["hubR"]},
        "boxes": boxes,
        "dimensions": [length, width, height],
        "camera_focus": [0.0, round((S["YE"] + S["YC"]) / 2, 2), round((nose + rear) / 2, 2)],
        "sound_anchors": anchors,
        "lights": lights,
        "particles": particles,
        "sound_profile": sound_profile,
        "theme": theme,
        # 1.47.0 (equipe C) : les tissus que le proprietaire teint (lambrequins, rideaux ; docs/CARAVANES.md)
        "dyeable": ["tissu_*", "*rideau*", "!tringle*", "!*crochet*"],
        "attachments": list(B.get("atts", [])) if attachments is None else attachments,
        "doors": list(B.get("doors", [])),
    }
