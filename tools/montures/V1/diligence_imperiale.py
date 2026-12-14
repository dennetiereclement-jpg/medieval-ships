"""Monture 13 -- DILIGENCE IMPERIALE (1.50.0, equipe V1) : habitacle ferme d'acajou richement dore : montants d'angle
dores, moulures dorees autour des vitres, des panneaux et de la porte, corniche debordante a angles dores, vitraux et
rideaux rouges drapes de part et d'autre de chaque vitre (cloth_*), porte vitree au milieu de chaque flanc sous un grand
medaillon dore au lion en saillie (il deborde sur la corniche), deux marches dorees sous chaque porte (les seules
marches permises), galerie de toit a balustres et grosses boules dorees aux coins, chargee de bagages, quatre lanternes
dorees allumees aux angles ; depuis la 1.50.1 la caisse est basse, posee entre des roues cerclees de fer montees a
l'exterieur des flancs sur des fusees dorees (les roues avant braquent chacune sur sa fusee : steer_fl, steer_fr),
coffre avant et banquette du cocher, porte-bagages arriere, timon entre deux chevaux (shaft) ; aucune banniere pendante.

1.54.11 (V1k, revue A2j) : galerie de toit en rondins plus epais (elle se lisait comme une dentelle), deux marches
pleines au lieu de trois plaques, lanternes plus claires (verre plus haut, sans cadre).

Attelage : 2 cheval_mecanique de part et d'autre du timon (hitch_0 a gauche, hitch_1 a droite).
Places : 5 (seat_0 cocher sur le coffre avant ; seat_1 a seat_4 dans l'habitacle, deux banquettes face a face).
Usage : python3 tools/montures/V1/diligence_imperiale.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "diligence_imperiale"
R = 0.42                    # rayon des roues (petites roues, comme sur la planche)
ZF, ZR = -1.1, 1.1          # essieux
WX = 1.06                   # plan median des roues
WW = 0.24
YC = 1.06                   # dessous du chassis (au-dessus des roues qui braquent)
YF = 1.26                   # plancher de l'habitacle
XW = 1.0                    # face exterieure des parois
ZC0, ZC1 = -1.48, 1.52      # habitacle
YE = 2.86                   # haut des parois (dessous de la corniche)
YK = 3.02                   # haut de la corniche
ROOF_RISE = 0.35            # 1.50.3 : fleche de la voute du toit (plus marquee)
XK = 1.12                   # debord de la corniche
HK_DX, HK_DZ = 0.14, 0.12    # 1.54.1 : potences des lanternes allongees (blocs)
HITCH = [(-0.85, 0.0, -4.15), (0.85, 0.0, -4.15)]    # ecartes : le timon passe entre les harnais
# repere final (la caisse est dessinee dans l'ancien repere ci-dessus, puis recalee, voir remap)
YFN = 0.72                  # plancher de l'habitacle, entre les roues
KX, KY = 0.88, 1.12         # resserrement des flancs, allongement de l'habitacle
RN = 0.45                   # rayon des roues
WXN = 1.3                   # plan median des roues, hors des flancs (fusees directrices)
WWN = 0.24
ZFN, ZRN = -1.0, 1.05       # essieux, aux angles de la caisse
WIN = ((-1.14, -0.62), (0.62, 1.14))    # vitres laterales (z)
YW0, YW1 = 1.86, 2.5                    # vitres (y)


def remap(bone, fx, fy):
    """Recale un os et sa descendance : x -> fx(x), y -> fy(y) (boites, origines, pivots, reperes)."""
    for b in bone.boxes:
        b.lo = np.array([fx(b.lo[0]), fy(b.lo[1]), b.lo[2]])
        b.hi = np.array([fx(b.hi[0]), fy(b.hi[1]), b.hi[2]])
        b.origin = np.array([fx(b.origin[0]), fy(b.origin[1]), b.origin[2]])
    bone.pivot = np.array([fx(bone.pivot[0]), fy(bone.pivot[1]), bone.pivot[2]])
    for c in bone.children:
        remap(c, fx, fy)


def build():
    # 1.53.5 (revue en jeu) : vitres eclairees de l'interieur (os glow_*), materiau ajoute a la fin de l'atlas
    m = L.Model(MID, vtex.Atlas(13, extra={"window_lit": (20, 28, vtex.p_window_lit)}))
    root = m.root
    body = m.bone("body", root, (0, YF, 0))

    def sym(bone, name, xa, xb, y0, y1, z0, z1, mat, side=(-1, 1)):
        for sx in side:
            lo, hi = sorted((sx * xa, sx * xb))
            mm = mat
            if isinstance(mat, dict):
                mm = {(("east" if sx > 0 else "west") if k == "out" else
                       ("west" if sx > 0 else "east") if k == "in" else k): v for k, v in mat.items()}
            m.box(bone, name, (lo, y0, z0), (hi, y1, z1), mm)

    # -------------------------------------------------- chassis et plancher
    sym(body, "longeron", 0.48, 0.62, YC, YC + 0.08, -2.06, ZC1 + 0.4, "mbeam")
    m.box(body, "plancher", (-XW + 0.08, YC + 0.08, ZC0 + 0.08), (XW - 0.08, YF, ZC1 - 0.08),
          {"all": "mplanks", "up": "floor"})

    # -------------------------------------------------- parois de l'habitacle
    sym(body, "paroi", XW - 0.08, XW, YC + 0.08, YE, ZC0, ZC1, {"all": "mplanks_v", "up": None})
    for z0, z1, nm in ((ZC0, ZC0 + 0.08, "paroi_av"), (ZC1 - 0.08, ZC1, "paroi_ar")):
        m.box(body, nm, (-XW + 0.08, YC + 0.08, z0), (XW - 0.08, YE, z1), {"all": "mplanks_v", "up": None})
    m.box(body, "plafond", (-XW + 0.08, YE - 0.06, ZC0 + 0.08), (XW - 0.08, YE, ZC1 - 0.08), "dplanks")
    # soubassement sombre, poteaux d'angle et de porte, moulures dorees
    sym(body, "soubassement", XW, XW + 0.05, YC + 0.06, YF + 0.02, ZC0, ZC1, "mbeam")
    for k, (z0, z1) in enumerate(((ZC0 - 0.06, ZC0 + 0.08), (-0.5, -0.38), (0.38, 0.5), (ZC1 - 0.08, ZC1 + 0.06))):
        corner = k in (0, 3)
        sym(body, "poteau", XW - 0.06, XW + 0.06, YF + 0.02, YE, z0, z1, "trimriv" if corner else "mbeam")
        sym(body, "chapiteau", XW - 0.1, XW + 0.08, YE - 0.1, YE - 0.04, z0 - 0.02, z1 + 0.02, "gold")
        sym(body, "base_poteau", XW - 0.08, XW + 0.08, YF, YF + 0.1, z0 - 0.02, z1 + 0.02, "gold")
        if not corner:
            sym(body, "filet_poteau", XW + 0.06, XW + 0.08, YF + 0.1, YE - 0.1, (z0 + z1) / 2 - 0.035,
                (z0 + z1) / 2 + 0.035, "trim")
    for zs in ((ZC0 + 0.08, -0.5), (0.5, ZC1 - 0.08)):
        sym(body, "moulure_b", XW, XW + 0.035, 1.78, 1.84, zs[0], zs[1], "trim")
        sym(body, "moulure_h", XW, XW + 0.035, 2.6, 2.66, zs[0], zs[1], "trim")
    # panneaux d'acajou sous les vitres, vitres encadrees d'or, lambrequins
    for (z0, z1) in WIN:
        sym(body, "panneau", XW, XW + 0.025, YF + 0.06, 1.74, z0, z1, {"all": "mbeam", "out": "mpanel"})
        sym(body, "cadre_pan", XW, XW + 0.05, YF + 0.02, YF + 0.06, z0 - 0.04, z1 + 0.04, "trim")
        sym(body, "cadre_pan", XW, XW + 0.05, 1.74, 1.78, z0 - 0.04, z1 + 0.04, "trim")
        sym(body, "cadre_pan", XW, XW + 0.05, YF + 0.06, 1.74, z0 - 0.04, z0, "trim")
        sym(body, "cadre_pan", XW, XW + 0.05, YF + 0.06, 1.74, z1, z1 + 0.04, "trim")
        sym(body, "glow_vitre", XW, XW + 0.02, YW0, YW1, z0, z1, {"all": "gold", "out": "window_lit"})
        sym(body, "cadre_v", XW, XW + 0.06, YW0 - 0.05, YW0, z0 - 0.05, z1 + 0.05, "trim")
        sym(body, "cadre_v", XW, XW + 0.06, YW1, YW1 + 0.05, z0 - 0.05, z1 + 0.05, "trim")
        sym(body, "cadre_v", XW, XW + 0.06, YW0, YW1, z0 - 0.05, z0, "trim")
        sym(body, "cadre_v", XW, XW + 0.06, YW0, YW1, z1, z1 + 0.05, "trim")
        sym(body, "meneau", XW + 0.02, XW + 0.04, YW0, YW1, (z0 + z1) / 2 - 0.015, (z0 + z1) / 2 + 0.015, "gold")
        sym(body, "lambrequin", XW, XW + 0.09, YW1 + 0.04, YW1 + 0.13, z0 - 0.12, z1 + 0.12,
            {"all": "redcloth", "down": "trim_h"})
    # porte vitree au milieu de chaque flanc
    sym(body, "porte", XW, XW + 0.03, YF + 0.04, 2.4, -0.34, 0.34, {"all": "mbeam", "out": "door"})
    sym(body, "glow_vitre_porte", XW + 0.03, XW + 0.045, 1.92, 2.28, -0.2, 0.2, {"all": "gold", "out": "window_lit"})
    sym(body, "cadre_porte", XW + 0.03, XW + 0.07, 1.88, 1.92, -0.24, 0.24, "trim")
    sym(body, "cadre_porte", XW + 0.03, XW + 0.07, 2.28, 2.32, -0.24, 0.24, "trim")
    sym(body, "cadre_porte", XW + 0.03, XW + 0.07, 1.92, 2.28, -0.24, -0.2, "trim")
    sym(body, "cadre_porte", XW + 0.03, XW + 0.07, 1.92, 2.28, 0.2, 0.24, "trim")
    sym(body, "poignee", XW + 0.03, XW + 0.08, 1.7, 1.78, 0.22, 0.29, "gold")
    sym(body, "chambranle", XW, XW + 0.05, YF + 0.04, 2.4, -0.38, -0.34, "trim")
    sym(body, "chambranle", XW, XW + 0.05, YF + 0.04, 2.4, 0.34, 0.38, "trim")
    sym(body, "linteau_porte", XW, XW + 0.06, 2.4, 2.46, -0.38, 0.38, "trim")
    # grand medaillon dore au lion au-dessus de chaque porte, en saillie et debordant sur la corniche :
    # socle contre la paroi, cartouche dore en gradins (ovale), champ peint au lion, volutes et cimier
    for sx in (-1, 1):
        f = "east" if sx > 0 else "west"
        sym(body, "socle_medaillon", XW, XK + 0.02, 2.47, 2.58, -0.18, 0.18, "gold", side=(sx,))
        sym(body, "socle_medaillon", XW, XK + 0.02, 2.58, YE, -0.28, 0.28, "gold", side=(sx,))
        for (y0, y1, hw) in ((2.47, 2.58, 0.2), (2.58, 2.72, 0.3), (2.72, 3.08, 0.42), (3.08, 3.18, 0.32),
                             (3.18, 3.25, 0.17)):
            sym(body, "cartouche", XK + 0.02, XK + 0.07, y0, y1, -hw, hw, "gold", side=(sx,))
        m.box(body, "champ_medaillon", (min(sx * (XK + 0.07), sx * (XK + 0.085)), 2.5, -0.37),
              (max(sx * (XK + 0.07), sx * (XK + 0.085)), 3.2, 0.37), {"all": "gold", f: "medallion"})
        for sz in (-1, 1):
            za, zb = sorted((sz * 0.42, sz * 0.5))
            sym(body, "volute", XK + 0.02, XK + 0.06, 2.8, 3.0, za, zb, "gold", side=(sx,))
        sym(body, "cimier", XK + 0.02, XK + 0.06, 3.25, 3.33, -0.07, 0.07, "gold", side=(sx,))
    # rideaux rouges de part et d'autre des vitres (ondulent) ; 1.53 (photo) : tires dans la vitre, devant le verre et
    # sous le lambrequin, une bande de vitrail reste visible au milieu
    nc = 0
    for (z0, z1) in WIN:
        for zc, sz in ((z0 + 0.08, 1), (z1 - 0.08, -1)):
            for sx in (-1, 1):
                cb = m.bone("cloth_%d" % nc, body, (sx * (XW + 0.12), YW1 + 0.13, zc))
                # drape : deux plis en relief alterne au-dessus de l'embrasse, chute plus etroite dessous
                for j in range(2):
                    za = zc - 0.1 + j * 0.1
                    d = 0.14 if j % 2 == 0 else 0.125
                    lo, hi = sorted((sx * (XW + 0.1), sx * (XW + d)))
                    m.box(cb, "rideau", (lo, 2.12, za), (hi, YW1 + 0.13, za + 0.1), "redcloth")
                lo, hi = sorted((sx * (XW + 0.1), sx * (XW + 0.135)))
                zb0, zb1 = sorted((zc - sz * 0.1, zc + sz * 0.04))
                m.box(cb, "rideau_bas", (lo, YW0 + 0.02, zb0), (hi, 2.06, zb1), "redcloth")
                lo, hi = sorted((sx * (XW + 0.095), sx * (XW + 0.145)))
                m.box(cb, "embrasse", (lo, 2.06, zc - 0.11), (hi, 2.12, zc + 0.11), "gold")
                nc += 1
    # face avant : petite vitre ; face arriere : embleme peint
    m.box(body, "glow_vitre_av", (-0.4, 2.05, ZC0 - 0.02), (0.4, 2.55, ZC0), {"all": "gold", "north": "window_lit"})
    for (x0, x1, y0, y1) in ((-0.44, 0.44, 2.01, 2.05), (-0.44, 0.44, 2.55, 2.59), (-0.44, -0.4, 2.05, 2.55),
                             (0.4, 0.44, 2.05, 2.55)):
        m.box(body, "cadre_av", (x0, y0, ZC0 - 0.05), (x1, y1, ZC0), "trim")
    L.plaque(m, body, (0.0, 2.3, ZC1 + 1.0 / 32), 0.5, 0.66, "south", "emblem_wood")
    for sz, z in ((-1, ZC0), (1, ZC1)):
        zz = z + sz * 0.0
        for x in (-0.6, 0.6):
            m.box(body, "panneau_bout", (x - 0.28, YF + 0.06, min(zz, zz + sz * 0.025)),
                  (x + 0.28, 1.74, max(zz, zz + sz * 0.025)), {"all": "mbeam", ("north" if sz < 0 else "south"):
                                                                "mpanel"})

    # -------------------------------------------------- corniche, toit, galerie a bagages
    sym(body, "corniche", XW, XK, YE, YK, ZC0 - 0.12, ZC1 + 0.12, "mbeam")
    m.box(body, "corniche_av", (-XW, YE, ZC0 - 0.12), (XW, YK, ZC0), "mbeam")
    m.box(body, "corniche_ar", (-XW, YE, ZC1), (XW, YK, ZC1 + 0.12), "mbeam")
    sym(body, "frise", XK, XK + 0.02, YE + 0.04, YE + 0.11, ZC0 - 0.08, ZC1 + 0.08, "trim")
    sym(body, "bordure_corniche", XK - 0.05, XK, YK, YK + 0.04, ZC0 - 0.05, ZC1 + 0.05, "trim")
    # 1.50.2 : le toit plat devient une voute surbaissee, construite apres la remise a l'echelle (plus bas) ;
    # un plafond plat ferme l'habitacle sous la voute
    m.box(body, "plafond", (-XW - 0.01, YK - 0.02, ZC0), (XW + 0.01, YK + 0.02, ZC1), "mplanks")
    corners = [(sx, z) for sx in (-1, 1) for z in (ZC0 - 0.12, ZC1 + 0.12)]
    for sx, z in corners:
        lo, hi = sorted((sx * (XK - 0.08), sx * (XK + 0.06)))
        m.box(body, "angle_dore", (lo, YE - 0.06, z - 0.07), (hi, YK + 0.12, z + 0.07), "gold")
    yr = YK + ROOF_RISE                 # la galerie et les bagages posent sur le faite de la voute
    rz = (-1.28, 0.0, 1.32)
    # 1.54.11 (V1k, revue A2j) : sections en px vus en jeu (x resserre de KX ensuite, y inchange au-dessus des parois) :
    # rambarde et lisse 1,4 x 1,6 px, montants 2,0 x 2,0, balustres 1,0 x 1,0 (avant : 0,8 x 1,0, 0,7 x 0,6, 1,1 x 1,3,
    # 0,6 x 0,7 ; la revue demandait 1,6 et 1,8 : les flancs des lisses et des montants seraient a 0,1 px, l'audit veut
    # 1/64 de bloc) ; les boules et la barre haute etaient deja justes
    gx = lambda px: px / 16.0 / KX / 2      # noqa: E731  demi-largeur en x (repere avant resserrement)
    gz = lambda px: px / 16.0 / 2           # noqa: E731  demi-largeur en y ou z
    def balustre(x, z):         # 1.51 : barreaux de laiton espaces, comme la galerie de la photo
        m.box(body, "balustre", (x - gx(1.0), yr + 0.03, z - gz(1.0)), (x + gx(1.0), yr + 0.18, z + gz(1.0)), "brass")

    for sx in (-1, 1):
        for z in rz:
            corner = z != 0.0
            m.box(body, "montant_galerie", (sx * 0.9 - gx(2.0), YK + 0.06, z - gz(2.0)),
                  (sx * 0.9 + gx(2.0), yr + 0.32, z + gz(2.0)), "trim" if corner else "mbeam")
            if corner:      # grosse boule doree (deux carres croises) sur un collet
                m.box(body, "collet", (sx * 0.9 - 0.095, yr + 0.32, z - 0.085), (sx * 0.9 + 0.095, yr + 0.36, z + 0.085),
                      "gold")
                m.cbox(body, "boule", (sx * 0.9, yr + 0.45, z), (0.17, 0.18, 0.17), "gold")
                m.box(body, "boule_bout", (sx * 0.9 - 0.03, yr + 0.55, z - 0.03), (sx * 0.9 + 0.03, yr + 0.6, z + 0.03),
                      "gold")
            else:
                m.box(body, "pommeau", (sx * 0.9 - 0.07, yr + 0.32, z - 0.07),
                      (sx * 0.9 + 0.07, yr + 0.45, z + 0.07), "gold")
                m.box(body, "pommeau_bout", (sx * 0.9 - 0.035, yr + 0.45, z - 0.035),
                      (sx * 0.9 + 0.035, yr + 0.5, z + 0.035), "gold")
        for z0, z1 in zip(rz[:-1], rz[1:]):
            m.box(body, "rambarde", (sx * 0.9 - gx(1.4), yr + 0.18, z0 + 0.04), (sx * 0.9 + gx(1.4), yr + 0.28, z1 - 0.04),
                  "brassb")
            m.box(body, "lisse_galerie", (sx * 0.9 - gx(1.4), yr - 0.07, z0 + 0.04),
                  (sx * 0.9 + gx(1.4), yr + 0.03, z1 - 0.04), "brassb")
            nb = int(round((z1 - z0) / 0.42))
            for j in range(1, nb):
                balustre(sx * 0.9, z0 + (z1 - z0) * j / nb)
    for z in (rz[0], rz[-1]):
        m.box(body, "rambarde_t", (-0.84, yr + 0.18, z - gz(1.4)), (0.84, yr + 0.28, z + gz(1.4)), "brassb")
        m.box(body, "lisse_galerie_t", (-0.84, yr - 0.07, z - gz(1.4)), (0.84, yr + 0.03, z + gz(1.4)), "brassb")
        for j in range(1, 4):
            balustre(-0.9 + 1.8 * j / 4, z)
    # 1.51 : bagages en ballots sangles comme sur la photo (plus de caisse ni de malle sur la galerie)
    L.sack(m, body, (-0.62, yr, -0.86), (0.62, yr + 0.4, -0.38), mat="roll")
    m.box(body, "rouleau", (-0.66, yr, 0.2), (0.66, yr + 0.26, 0.46), {"all": ("roll", "stretch", {}),
                                                                       "east": "end", "west": "end"})
    m.box(body, "sac_cuir", (0.18, yr, 0.75), (0.7, yr + 0.3, 1.2), "leather")
    L.barrel(m, body, (-0.42, yr + 0.14, 0.98), 0.14, 0.46, axis="z")
    m.box(body, "ballot", (0.2, yr, -1.26), (0.68, yr + 0.24, -0.96), "leather")
    m.box(body, "ballot", (-0.68, yr, -1.26), (-0.2, yr + 0.22, -0.96), "sack")
    # barre haute de la galerie, sur deux montants, a bouts dores
    for z in (-1.15, 1.2):
        m.box(body, "montant_haut", (-0.045, yr, z - 0.045), (0.045, yr + 0.56, z + 0.045), "mbeam")
    m.box(body, "barre_haute", (-0.07, yr + 0.56, -1.3), (0.07, yr + 0.68, 1.34), "mbeam")
    for z0, z1 in ((-1.46, -1.3), (1.34, 1.5)):
        m.box(body, "bout_barre", (-0.1, yr + 0.54, z0), (0.1, yr + 0.7, z1), "gold")

    # -------------------------------------------------- coffre avant et banquette du cocher
    zb0 = -2.1
    m.box(body, "coffre_av", (-0.82, YC + 0.04, zb0), (0.82, 1.66, ZC0), {"all": "mplanks", "north": "mpanel"})
    for sx in (-1, 1):
        m.box(body, "coin_coffre", (sx * 0.82 - 0.05, YC + 0.02, zb0 - 0.05), (sx * 0.82 + 0.05, 1.68, zb0 + 0.05),
              "gold")
    m.box(body, "galon_coffre", (-0.78, 1.36, zb0 - 0.02), (0.78, 1.41, zb0), "trim")
    m.box(body, "banc_cocher", (-0.84, 1.66, -1.98), (0.84, 1.72, ZC0), "lbeam")
    m.box(body, "coussin_cocher", (-0.76, 1.72, -1.92), (0.76, 1.8, ZC0 - 0.02), "cushion")
    m.box(body, "dossier_cocher", (-0.76, 1.8, ZC0 - 0.08), (0.76, 2.0, ZC0 - 0.02), "cushion")
    sym(body, "accoudoir", 0.76, 0.84, 1.72, 1.92, -1.98, ZC0 - 0.02, "mbeam")
    # entre les queues des chevaux ; 1.53 : plus etroit, les sabots arriere des chevaux 1.52 passent a cote au pas
    m.box(body, "marchepied_av", (-0.3, 1.18, -2.42), (0.3, 1.26, zb0), "lbeam")
    for x in (-0.22, 0.22):
        m.box(body, "console_av", (x - 0.04, 1.26, -2.38), (x + 0.04, 1.38, zb0), "darkiron")
    # porte-bagages arriere et son ballot de toile sangle (1.51 : plus de malle)
    m.box(body, "porte_bagages", (-0.8, YC + 0.1, ZC1), (0.8, YC + 0.18, ZC1 + 0.46), "lbeam")
    for x in (-0.6, 0.6):
        m.box(body, "console_ar", (x - 0.04, YC - 0.12, ZC1 + 0.38), (x + 0.04, YC + 0.1, ZC1 + 0.44), "darkiron")
    m.box(body, "ballot", (-0.64, YC + 0.18, ZC1 + 0.1), (0.64, YC + 0.5, ZC1 + 0.42), {"all": ("roll", "stretch", {}), "east": "end", "west": "end"})
    m.box(body, "ballot", (-0.6, YC + 0.22, ZC1 + 0.06), (0.6, YC + 0.54, ZC1 + 0.46), {"all": ("roll", "stretch", {}), "east": "end", "west": "end"})

    # -------------------------------------------------- quatre lanternes aux angles de la corniche
    # 1.54.1 : elles se balancent (swing_0..3) ; potences allongees de HK_DX, HK_DZ pour que le socle passe au large du
    # poteau d'angle et de la paroi dans tout le cone de 25 deg, diagonales comprises
    nl = 0
    for sx in (-1, 1):
        for sz, z in ((-1, ZC0 - 0.12), (1, ZC1 + 0.12)):
            hook = np.array([sx * (XK + 0.24 + HK_DX), YE - 0.03, z + sz * (0.16 + HK_DZ)])
            m.beam(body, "potence", (sx * (XK + 0.02), YE + 0.04, z), hook + [0, 0.04, 0], 0.05, 0.05, "darkiron")
            m.box(body, "potence_bout", hook + [-0.04, 0.0, -0.04], hook + [0.04, 0.08, 0.04], "gold")
    for i, (sx, sz, z) in enumerate([(sx, sz, z) for sx in (-1, 1) for sz, z in ((-1, ZC0 - 0.12), (1, ZC1 + 0.12))]):
        hook = (sx * (XK + 0.24 + HK_DX), YE - 0.03, z + sz * (0.16 + HK_DZ))
        lb, top = L.lantern(m, body, i, hook, w=0.3, gh=0.425, drop=0.02, frame="gold", cap="brass", swing=i)
        m.marker("smoke_%d" % i, top + [0, 0.04, 0], body)

    # -------------------------------------------------- banquettes interieures et places
    for sz, z0 in ((-1, ZC0 + 0.08), (1, ZC1 - 0.08)):
        za, zb = sorted((z0, z0 - sz * 0.5))
        m.box(body, "banquette", (-0.9, YF, za), (0.9, 1.6, zb), {"all": "mbeam", "up": "planks"})
        m.box(body, "coussin", (-0.86, 1.6, za + 0.02), (0.86, 1.68, zb - 0.02), "cushion")
        zd = (z0 - sz * 0.06, z0)
        m.box(body, "dossier", (-0.86, 1.68, min(zd)), (0.86, 2.5, max(zd)), "cushion")
    m.marker("seat_0", (0.0, 1.8, -1.75), body)
    for i, (x, z, ry) in enumerate(((-0.45, ZC0 + 0.36, 180.0), (0.45, ZC0 + 0.36, 180.0), (-0.45, ZC1 - 0.36, 0.0),
                                    (0.45, ZC1 - 0.36, 0.0))):
        s = m.marker("seat_%d" % (i + 1), (x, 1.68, z), body)
        s.rot = (0.0, ry, 0.0)

    # -------------------------------------------------- recalage : la caisse descend entre les roues
    # (tout ce qui precede a ete dessine dans l'ancien repere ; on l'abaisse de YF - YFN, on la resserre de KX et on
    # allonge un peu l'habitacle de KY pour que la caisse ne paraisse pas petite a cote des deux chevaux)
    def fy(y):
        if y <= YF:
            return y - YF + YFN
        if y <= YE:
            return YFN + (y - YF) * KY
        return YFN + (YE - YF) * KY + (y - YE)

    remap(body, lambda x: x * KX, fy)
    xw, yc = XW * KX, fy(YC)
    # voute du toit en 7 troncons de planches tournes progressivement, pignons en bandes (1.50.2)
    xr, yk = (XK - 0.06) * KX, fy(YK)
    L.arch(m, body, "toit", xr, yk, ROOF_RISE, ZC0 - 0.08, ZC1 + 0.08, 7, 0.07, {"all": "dplanks", "down": "mplanks"})
    for z0 in (ZC0 - 0.06, ZC1):
        L.arch_gable(m, body, "toit_pignon", xr, yk, ROOF_RISE, z0, z0 + 0.06, 0.07, "mplanks", n=6)
    # 1.50.3 : corniche galbee qui deborde (gorge a 45 deg sous le debord, boudin sur l'arete haute)
    xwn, xkn, ye = XW * KX, XK * KX, fy(YE)
    for sx in (-1, 1):
        m.cbox(body, "gorge", (sx * (xwn + 0.03), ye + 0.005, (ZC0 + ZC1) / 2), (0.085, 0.085, ZC1 - ZC0 + 0.2), "mbeam",
               rot=(0, 0, 45))
        m.cbox(body, "boudin", (sx * (xkn + 0.005), yk - 0.03, (ZC0 + ZC1) / 2), (0.07, 0.07, ZC1 - ZC0 + 0.26),
               "trim", rot=(0, 0, 45))
    for sz, zc in ((-1, ZC0 - 0.12), (1, ZC1 + 0.12)):
        m.cbox(body, "gorge", (0.0, ye + 0.005, zc - sz * 0.09), (2 * xwn - 0.02, 0.085, 0.085), "mbeam", rot=(45, 0, 0))
        m.cbox(body, "boudin", (0.0, yk - 0.03, zc + sz * 0.005), (2 * xkn + 0.02, 0.07, 0.07), "trim", rot=(45, 0, 0))
    # 1.50.3 : bas de caisse galbe (la caisse rentre vers le bas en trois rangs), coupe au droit des portes
    for sx in (-1, 1):
        for z0, z1 in ((ZC0, -0.3), (0.3, ZC1)):
            L.galbe(m, body, "galbe", xwn, yc - 0.04, z0, z1, sx, "mplanks", h=0.32, out=0.04, tuck=0.12)

    # -------------------------------------------------- trains : essieux fixes, roues hors des flancs sur fusees dorees
    for z, nm in ((ZFN, "essieu_av"), (ZRN, "essieu_ar")):
        m.box(root, nm, (-(WXN - 0.22), RN - 0.06, z - 0.06), (WXN - 0.22, RN + 0.06, z + 0.06), "darkiron")
        sym(body, "bride", 0.38, 0.58, RN - 0.09, yc + 0.02, z - 0.09, z + 0.09, "brass")
    for sx in (-1, 1):
        sd = "r" if sx > 0 else "l"
        st = m.bone("steer_f" + sd, root, (sx * WXN, RN, ZFN))       # la roue avant pivote sur son moyeu
        lo, hi = sorted((sx * (WXN - 0.24), sx * (WXN - 0.1)))
        m.box(st, "fusee", (lo, RN - 0.08, ZFN - 0.08), (hi, RN + 0.08, ZFN + 0.08), "gold")
        lo, hi = sorted((sx * (WXN - 0.21), sx * (WXN - 0.15)))
        m.box(st, "pivot_fusee", (lo, RN - 0.15, ZFN - 0.03), (hi, RN + 0.15, ZFN + 0.03), "brass")
        L.wheel(m, st, "wheel_f" + sd, (sx * WXN, RN, ZFN), RN, width=WWN, n_rim=10, spokes=6, rim_h=0.13,
                hub_s=0.34, side=sx, spoke_w=0.08, mat_hub="gold")
        lo, hi = sorted((sx * (WXN - 0.24), sx * (WXN - 0.1)))
        m.box(root, "fusee_ar", (lo, RN - 0.08, ZRN - 0.08), (hi, RN + 0.08, ZRN + 0.08), "gold")
        L.wheel(m, root, "wheel_b" + sd, (sx * WXN, RN, ZRN), RN, width=WWN, n_rim=10, spokes=6, rim_h=0.13,
                hub_s=0.34, side=sx, spoke_w=0.08, mat_hub="gold")

    # -------------------------------------------------- marches dorees sous chaque porte
    # 1.54.11 (V1k, revue A2j) : deux marches pleines d'environ 2,45 px en escalier, de y 4,4 a 6,85 px et de 6,85 px au
    # soubassement de la caisse (9,28 px ; la revue disait 9,6, le bas des parois : la marche y collerait au soubassement,
    # face contre face), au lieu de trois plaques de 1,1 px jusqu'a 1,8 px du sol ; nez dore a chaque marche
    ysb = fy(YC + 0.06)                         # dessous du soubassement
    for (y0, y1, xo) in ((6.85 / 16, ysb, 0.2), (4.4 / 16, 6.85 / 16, 0.36)):
        sym(body, "marche", xw, xw + xo, y0, y1, -0.33, 0.33, {"all": "gold", "up": "brassplate"})
        sym(body, "nez_marche", xw + xo - 0.035, xw + xo + 0.02, y1 - 0.04, y1 + 0.02, -0.35, 0.35, "trim")

    # -------------------------------------------------- timon entre les deux chevaux, volee sous le coffre avant
    zp = -1.85
    m.box(body, "cheville", (-0.04, 0.4, zp - 0.04), (0.04, fy(YC + 0.04), zp + 0.04), "iron")
    shaft = m.bone("shaft", body, (0, 0.34, zp))
    p0 = np.array([0.0, 0.34, zp])
    tip = np.array([0.0, 1.14, HITCH[0][2] - 1.0])     # 1.53 : un peu plus bas, sous les chaudieres des chevaux
    tat = L.bent_beam(m, shaft, "timon", p0, tip, (0, -0.14, 0), 0.13, 0.14, "lbeam")  # 1.50.3 : timon cintre (creux)
    m.box(shaft, "pointe", tip + [-0.09, -0.09, -0.12], tip + [0.09, 0.09, 0.02], "gold")
    for t in (0.25, 0.55, 0.85):
        p = tat(t)
        m.box(shaft, "frette", p + [-0.09, -0.09, -0.04], p + [0.09, 0.09, 0.04], "iron")
    m.box(shaft, "volee", (-1.0, 0.28, zp - 0.06), (1.0, 0.4, zp + 0.06), "beam")
    for sx in (-1, 1):
        hx = abs(HITCH[0][0])
        m.box(shaft, "palonnier", (sx * hx - 0.3, 0.29, zp - 0.17), (sx * hx + 0.3, 0.39, zp - 0.07), "lbeam")
        lo, hi = sorted((sx * 1.0, sx * 1.05))
        m.box(shaft, "embout_volee", (lo, 0.26, zp - 0.08), (hi, 0.42, zp + 0.08), "gold")
    for i, h in enumerate(HITCH):
        m.marker("hitch_%d" % i, h, root)
    L.round_posts(m, ('angle_dore', 'coin_coffre'))     # 1.50.3 : montants d'angle en quart de rond
    L.bevel(m, ("moulure_b", "moulure_h", "cadre_pan", "cadre_porte"), axis="z")   # cadres en relief, biseautes
    L.bevel_long(m, ("cadre_v", "cadre_pan", "cadre_porte"))
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.5, 3.6],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 2.8, "course": 7.5, "acceleration": 2.6, "virage": 4.0, "recul": 1.4},
    "pas_hauteur": 1.0,
    "places": 5,
    "camera": {"distance": 9.0, "hauteur": 3.4},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_medium_loop", "cri": "medievalships:vehicle.wood.creak_small",
             "souffle": "medievalships:vehicle.caravan.grelots", "meca": "medievalships:vehicle.caravan.body_rattle"},
    "attelage": {"animal": "cheval_mecanique", "nombre": 2, "positions": [list(h) for h in HITCH]},
}

WHEELS = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
LANTERNS = ["lantern_%d" % i for i in range(4)]
SWINGS = ["swing_%d" % i for i in range(4)]   # 1.54.1 : une par lanterne
CLOTHS = ["cloth_%d" % i for i in range(8)]
REQUIRED = ["root", "body", "seat_0", "seat_1", "seat_2", "seat_3", "seat_4", "steer_fl", "steer_fr", "shaft", "hitch_0",
            "hitch_1", "smoke_0", "glow_0"] + WHEELS + LANTERNS + CLOTHS


def cams():
    t = (0.0, 1.8, -0.4)
    return {
        "ref": L.cam_eye(72, 8.4, 1.7, 3.0, center=(0.0, -0.2), fov=40),    # 1.53 : angle de la photo
        "views": [
            ("Profil gauche", L.cam(90, 4, 13, t, fov=30)),
            ("Face avant", L.cam(0, 8, 13, t, fov=30)),
            ("Arrière", L.cam(180, 10, 11, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 12, t, fov=30)),
            ("Dessus", L.cam(90, 80, 14, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(45, 14, 12, (0, 1.4, -1.0), fov=32)
    return [
        ("Fusées braquées 25°, roues tournées", {"steer_fl": (0, 25, 0), "steer_fr": (0, 25, 0), "wheel_fl": (40, 0, 0),
                                                 "wheel_bl": (40, 0, 0), "lantern_0": (20, 0, 20)}, c),
        ("Fusées -25°, timon -15°", {"steer_fl": (0, -25, 0), "steer_fr": (0, -25, 0), "shaft": (0, -15, 0)}, c),
        ("Caisse roulis 6° / tangage 4°, rideaux", dict({"body": (4, 0, 6)}, **{cl: (15, 0, 0) for cl in CLOTHS}), c),
    ]


def checks():
    out = []
    for a in (-25, 25):
        out.append(("braquage %+d" % a, {"steer_fl": (0, a, 0), "steer_fr": (0, a, 0)}, ["steer_fl", "steer_fr"],
                    ["essieu"]))
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("timon lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    for rx, rz in ((4, 6), (-4, -6), (4, -6), (-4, 6)):
        out.append(("caisse %+d / %+d" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu"]))
    out += L.swing_checks(SWINGS)   # 1.54.1 : les lanternes dans tout leur cone de 25 deg
    for a in (-25, 25):
        out.append(("rideaux %+d" % a, {c: (a, 0, 0) for c in CLOTHS}, CLOTHS, []))
    for a in (-1, 1):   # virage : roues et timon tournent dans le meme sens
        pose = {"steer_fl": (0, 25 * a, 0), "steer_fr": (0, 25 * a, 0), "shaft": (0, 15 * a, 0)}
        out.append(("braquage %+d et timon %+d" % (25 * a, 15 * a), pose, ["shaft"], []))
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "13_diligence_imperiale.png", REQUIRED, WHEELS, poses(), checks=checks())


if __name__ == "__main__":
    main()
