"""Monture 15 -- FOURGON BLINDE (1.50.0, equipe V1) : caisse d'acier gris clair a plaques rivetees, basse, trapue et
large, posee juste au-dessus de petites roues ; des jupes d'acier rivetees descendent jusqu'a mi-hauteur des roues,
qui braquent sur leurs fusees derriere elles. Trois fenetres etroites eclairees et deux meurtrieres lumineuses de chaque cote, embleme au lion peint
sur la tole et sur la porte arriere (aucune banniere pendante), toit en dome de plaques dorees barre d'arceaux de fer
sombre rivetes, deux cheminees de vapeur, chaine pendue a l'angle arriere, porte arriere a deux battants et cadenas dore.
A l'avant, un pont bas : banquette du conducteur, caisses arrimees, fanal pose, lanternes allumees aux angles et devant
la facade de fer (1.53, comme sur la photo), gros pare-chocs renforce.
1.54.11 (V1k, revue A2j) : fenetres en verre sombre avec une petite lampe (seule emissive), tole plus claire et plus
saturee que le toit (matieres calees a part), toit a pans a 45 deg et faite plat (plus de voute), courte potence de chaine.
1.54.15 (V1l, contre-revue A2k) : interieur chaud derriere les vitres, lampes de 3 x 2 px, tole moins saturee.

Attelage : 1 triceratops_mecanique entre de lourds brancards (hitch_0). Places : 5 (seat_0 conducteur sur le pont,
seat_1 a seat_4 sur les banquettes interieures, face a face, assez bas pour que les tetes restent sous le dome).
Usage : python3 tools/montures/V1/fourgon_blinde.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "fourgon_blinde"
# 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, cap moyen), la moitié de l'écart à la photo
# au-delà de 20 %, zones stables d'au moins 5 % : corps L 0,69 et S 1,49 (métal : S 1,20, au seuil)
GAINS_JEU = {"corps": (0.846, 1.246)}
# 1.54.11 (V1k, revue A2j) : teintes par matiere ; le toit clair menait la mesure de la zone et assombrissait la tole.
# Tole des parois (en jeu luma 61, sat 0,14 contre 82 et 0,25 sur la photo) : luma x1,35 et sat x1,8 sur le gain de zone ;
# toit (115 contre 101) : luma x0,88.
# 1.54.15 (V1l, contre-revue A2k) : de dos, la face eclairee tirait sur le gres (luma 122, sat 0,34 contre 88 et 0,23) :
# saturation de la tole de x2,24 a x1,8 en tout, luma inchangee.
TOLE = (0.846 * 1.35, 1.8)
GAINS_MATIERE = {"steelplate": TOLE, "steel": TOLE, "steelriv": TOLE, "emblem_steel": TOLE,
                 "brassplate": (0.846 * 0.88, 1.246)}
R = 0.5
WX = 0.82                    # plan median des roues, sous la caisse, derriere les jupes (fusees directrices)
WW = 0.3
ZF, ZR = -1.3, 1.15          # essieux
YJ = 0.45                    # bas des jupes (a hauteur des moyeux)
YC = 1.12                    # dessous du caisson, juste au-dessus du haut des roues
YF = 1.24                    # plancher
XW = 1.3                     # flancs (caisse large)
LK_DX, LK_DZ, LK_DG = 0.13, 0.13, 0.05   # 1.54.1 : potences des lanternes allongees (blocs)
ZC0, ZC1 = -1.55, 1.65       # caisse blindee
YE = 2.58                    # haut des parois (le dome monte de 0,58 au-dessus)
YD = 1.26                    # dessus du pont avant
ZD0 = -2.8                   # avant du pont
HITCH = (0.0, 0.0, -5.1)
WINS = (-0.92, 0.05, 1.02)   # 1.53 : trois grandes fenetres, comme sur la photo (centre z)
WH = 0.31                    # demi-largeur des fenetres
YW0, YW1 = 1.9, 2.36         # fenetres
ZJ0, ZJ1 = -0.72, 0.58       # 1.53 : jupes entre les roues seulement, les roues massives se voient
HEAD = 1.32                  # haut de la tete d'un joueur assis au-dessus du repere seat_*
# 1.54.11 (V1k) : toit a pans a 45 deg et faite plat sur 21 px (la moitie de la largeur), au lieu de la voute
FT = 21.0 / 16 / 2           # demi-largeur du faite plat
YT_ANCIEN = YE + 0.58        # faite de l'ancienne voute : les cheminees gardent leur haut (et smoke_*) a la meme place


def pans(m, bone, name, pts, z0, z1, t, mat, ext=0.006):
    """Plaques plates le long d'une ligne brisee (x, y), face exterieure sur la ligne, epaisseur t vers l'interieur
    (vers y plus bas), comme les troncons de vlib.arch. Renvoie les (milieu, normale, longueur, angle)."""
    out = []
    for p, q in zip(pts[:-1], pts[1:]):
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        ln = float(np.linalg.norm(d))
        mid = (p + q) / 2
        nrm = np.array([d[1], -d[0]]) / ln
        if nrm[1] < -1e-9 or (abs(nrm[1]) < 1e-9 and nrm[0] * mid[0] < 0):
            nrm = -nrm
        ang = float(np.degrees(np.arctan2(d[1], d[0])))
        while ang > 90:
            ang -= 180
        while ang <= -90:
            ang += 180
        c2 = mid - nrm * t / 2
        c = np.array([c2[0], c2[1], (z0 + z1) / 2])
        m.cbox(bone, name, c, (ln + 2 * ext, t, z1 - z0), mat, rot=(0, 0, ang) if abs(ang) > 1e-6 else None, origin=c)
        out.append((mid, nrm, ln, ang))
    return out


def build():
    m = L.Model(MID, vtex.Atlas(15, extra={"window_dark": (24, 16, vtex.p_window_dark)}))
    m.gains_jeu = GAINS_JEU
    m.gains_matiere = GAINS_MATIERE
    root = m.root
    body = m.bone("body", root, (0, YC, 0))

    def sym(bone, name, xa, xb, y0, y1, z0, z1, mat, side=(-1, 1)):
        for sx in side:
            lo, hi = sorted((sx * xa, sx * xb))
            mm = mat
            if isinstance(mat, dict):
                mm = {(("east" if sx > 0 else "west") if k == "out" else
                       ("west" if sx > 0 else "east") if k == "in" else k): v for k, v in mat.items()}
            m.box(bone, name, (lo, y0, z0), (hi, y1, z1), mm)

    # -------------------------------------------------- chassis, caisson, plancher
    sym(body, "longeron", 0.45, 0.6, YC - 0.04, YC + 0.04, ZD0 + 0.04, ZC1 - 0.1, "darkiron")
    m.box(body, "caisson", (-XW + 0.02, YC, ZC0 + 0.02), (XW - 0.02, YF, ZC1 - 0.02),
          {"all": "darkiron", "up": "floor"})
    sym(body, "plinthe", XW - 0.02, XW + 0.05, YC, YF + 0.06, ZC0 + 0.02, ZC1 - 0.02, {"all": "ironriv", "up": "iron"})

    # -------------------------------------------------- jupes d'acier : elles cachent la moitie haute des roues
    # 1.53 : jupe sombre en retrait sous la caisse, entre les roues (la caisse pose sur les roues, comme sur la photo)
    XJ = XW - 0.14
    sym(body, "jupe", XJ - 0.08, XJ, YJ + 0.1, YC, ZJ0, ZJ1, "darkiron")
    sym(body, "jupe_bord", XJ, XJ + 0.04, YJ + 0.1, YJ + 0.18, ZJ0 + 0.02, ZJ1 - 0.02, "ironriv")
    for z in (ZJ0 + 0.04, -0.07, ZJ1 - 0.04):
        sym(body, "jupe_montant", XJ, XJ + 0.035, YJ + 0.18, YC, z - 0.04, z + 0.04, "ironriv")
    # passages de roue : linteau de fer rivete au-dessus de chaque roue
    for (z0, z1) in ((ZC0, ZJ0), (ZJ1, ZC1)):
        sym(body, "linteau_roue", XW - 0.08, XW + 0.04, YC - 0.08, YC, z0, z1, "ironriv")

    # -------------------------------------------------- parois d'acier a plaques rivetees, fenetres, meurtrieres
    sym(body, "paroi", XW - 0.08, XW, YF, YE, ZC0, ZC1, {"all": "steel", "out": "steelplate", "up": None})
    for (y0, y1, mat, ep) in ((YW0 - 0.14, YW0 - 0.06, "steelriv", 0.05), (YW1 + 0.02, YW1 + 0.1, "steelriv", 0.05),
                              (YE - 0.14, YE, "ironriv", 0.075)):
        sym(body, "bande", XW, XW + ep, y0, y1, ZC0, ZC1, mat)
    for z in (-1.15, -0.62, -0.18, 0.28, 0.72, 1.25):     # couvre-joints des plaques
        sym(body, "couvre_joint", XW, XW + 0.04, YF + 0.06, YW0 - 0.14, z - 0.04, z + 0.04, "steelriv")
    for zc in WINS:
        z0, z1 = zc - WH, zc + WH
        # 1.54.11 (V1k, revue A2j) : de jour, verre sombre (l'interieur est dans l'ombre) ; seule une petite lampe au
        # milieu est emissive, la nuit chaque fenetre garde sa lueur. 1.54.15 (V1l, contre-revue A2k) : interieur chaud
        # (vtex.p_window_dark) et lampe de 3 x 2 px au lieu de 4 x 3 (elle se lisait comme un ecran) ; la texture de
        # lanterne y fait un coeur blanc borde d'ambre
        sym(body, "vitre_fen", XW, XW + 0.025, YW0, YW1, z0, z1, {"all": "darkiron", "out": "window_dark"})
        yl = (YW0 + YW1) / 2
        sym(body, "glow_lampe_fen", XW + 0.01, XW + 0.05, yl - 1.0 / 16, yl + 1.0 / 16, zc - 1.5 / 16, zc + 1.5 / 16,
            "glow_lantern")
        sym(body, "cadre_fen", XW, XW + 0.07, YW0 - 0.02, YW1 + 0.02, z0 - 0.06, z0, "ironriv")
        sym(body, "cadre_fen", XW, XW + 0.07, YW0 - 0.02, YW1 + 0.02, z1, z1 + 0.06, "ironriv")
        sym(body, "appui_fen", XW, XW + 0.1, YW0 - 0.06, YW0, z0 - 0.04, z1 + 0.04, "gold")
    for sx, face in ((-1, "west"), (1, "east")):
        L.plaque(m, body, (sx * (XW + 0.05), 1.5, 0.05), 0.5, 0.6, face, "emblem_steel", thick=0.1)
    # facade (1.53 : de fer a plaques rivetees), guichet grillage, meurtriere
    m.box(body, "paroi_av", (-XW + 0.08, YF, ZC0), (XW - 0.08, YE, ZC0 + 0.08),
          {"all": "steel", "north": "steelplate", "up": None})       # 1.53 : facade de fer comme sur la photo
    for (y0, y1) in ((YF, YF + 0.1), (YE - 0.14, YE)):
        m.box(body, "bande_av", (-XW + 0.06, y0, ZC0 - 0.04), (XW - 0.06, y1, ZC0), "ironriv")
    for x in (-0.72, 0.72):
        m.box(body, "penture_av", (x - 0.05, YF + 0.1, ZC0 - 0.03), (x + 0.05, YE - 0.14, ZC0), "strap")
    m.box(body, "glow_guichet", (-0.24, 2.1, ZC0 - 0.02), (0.24, 2.36, ZC0), {"all": "darkiron", "north": "glow_window"})
    for (x0, x1, y0, y1) in ((-0.29, 0.29, 2.05, 2.1), (-0.29, 0.29, 2.36, 2.41), (-0.29, -0.24, 2.1, 2.36),
                             (0.24, 0.29, 2.1, 2.36)):
        m.box(body, "cadre_guichet", (x0, y0, ZC0 - 0.05), (x1, y1, ZC0), "iron")
    for x in (-0.08, 0.08):
        m.box(body, "barreau", (x - 0.015, 2.1, ZC0 - 0.04), (x + 0.015, 2.36, ZC0 - 0.02), "darkiron")
    for x in (-1.0, 1.0):
        m.box(body, "glow_meurtriere_av", (x - 0.035, 1.9, ZC0 - 0.02), (x + 0.035, 2.3, ZC0),
              {"all": "darkiron", "north": "glow_lantern"})
    # arriere : porte a deux battants, lion peint sur la porte, feuillards, cadenas
    m.box(body, "paroi_ar", (-XW + 0.08, YF, ZC1 - 0.08), (XW - 0.08, YE, ZC1), {"all": "steel", "up": None})
    for (y0, y1) in ((YF, YF + 0.1), (YE - 0.14, YE)):
        m.box(body, "bande_ar", (-XW + 0.06, y0, ZC1), (XW - 0.06, y1, ZC1 + 0.04), "ironriv")
    for (x0, x1) in ((-0.5, -0.01), (0.01, 0.5)):
        m.box(body, "porte_ar", (x0, YF + 0.1, ZC1), (x1, YE - 0.16, ZC1 + 0.03), {"all": "darkiron", "south": "door"})
    for y in (1.5, 2.22):
        m.box(body, "feuillard_porte", (-0.54, y, ZC1 + 0.03), (0.54, y + 0.07, ZC1 + 0.06), "ironriv")
    L.plaque(m, body, (0.0, 1.86, ZC1 + 0.06), 0.42, 0.52, "south", "emblem_steel", thick=0.06)
    m.box(body, "cadenas", (-0.07, 1.34, ZC1 + 0.03), (0.07, 1.46, ZC1 + 0.09), "gold")
    m.box(body, "cadenas_anse", (-0.04, 1.46, ZC1 + 0.05), (0.04, 1.5, ZC1 + 0.07), "iron")
    for x in (-0.95, 0.95):
        m.box(body, "glow_meurtriere_ar", (x - 0.035, 1.9, ZC1), (x + 0.035, 2.3, ZC1 + 0.02),
              {"all": "darkiron", "south": "glow_lantern"})
    # angles de fer
    for sx in (-1, 1):
        for (z0, z1) in ((ZC0 - 0.08, ZC0 + 0.06), (ZC1 - 0.06, ZC1 + 0.08)):
            lo, hi = sorted((sx * (XW - 0.06), sx * (XW + 0.09)))
            m.box(body, "angle", (lo, YC - 0.08, z0), (hi, YE, z1), "ironriv")     # 1.53 : s'arrete au-dessus des roues

    # -------------------------------------------------- toit a pans de plaques dorees, arceaux sombres rivetes
    m.box(body, "corniche", (-XW - 0.12, YE, ZC0 - 0.12), (XW + 0.12, YE + 0.1, ZC1 + 0.12), "ironriv")
    # 1.54.11 (V1k, revue A2j) : deux pans a 45 deg et un faite plat sur 21 px (la photo), au lieu de la voute ronde ;
    # pignons a deux gradins sous une couronne de plaques qui suit les pans
    yd0, dh = YE + 0.1, XW + 0.02
    ytop = yd0 + (dh - FT)                          # 45 deg
    prof = [(dh, yd0), (FT, ytop), (-FT, ytop), (-dh, yd0)]
    pans(m, body, "toit", prof, ZC0 - 0.06, ZC1 + 0.06, 0.08, "brassplate")
    for z0 in (ZC0 - 0.06, ZC1 + 0.06 - 0.08):
        ring, off = 0.25, 0.082
        for sx in (-1, 1):
            p, q = np.array([sx * dh, yd0]), np.array([sx * FT, ytop])
            d = q - p
            ln = float(np.linalg.norm(d))
            nrm = np.array([sx, 1.0]) / np.sqrt(2.0)
            c2 = (p + q) / 2 - nrm * (off + ring / 2)
            ang = 45.0 if sx < 0 else -45.0
            c = np.array([c2[0], c2[1], z0 + 0.04])
            m.cbox(body, "toit_pignon", c, (ln + 0.012, ring, 0.08 + 0.016), "brassplate", rot=(0, 0, ang), origin=c)
        h1 = (ytop - yd0) / 2
        w1 = dh - h1 - 0.08 * np.sqrt(2.0) - 0.008       # le coin haut du gradin reste sous la couronne
        w2 = FT - 0.08
        m.box(body, "toit_pignon", (-w1, yd0, z0 + 0.008), (w1, yd0 + h1, z0 + 0.072), "brassplate")
        m.box(body, "toit_pignon", (-w2, yd0 + h1, z0 + 0.008), (w2, ytop - 0.075, z0 + 0.072), "brassplate")
    for sx in (-1, 1):                              # biseau de fer le long des deux egouts du toit
        m.cbox(body, "biseau_toit", (sx * (dh + 0.02), yd0 + 0.02, (ZC0 + ZC1) / 2), (0.1, 0.1, ZC1 - ZC0 + 0.2),
               "ironriv", rot=(0, 0, 45))
    for z in (-1.1, -0.38, 0.38, 1.14):             # arceaux : sur les pans et le faite, rivets aux deux plis
        e = 0.03
        k2 = e * np.sqrt(2.0)                      # pans : x + y = cte, decales de e vers l'exterieur
        pa = [(dh + k2 + 0.4 * e, yd0 - 0.4 * e), (FT + k2 - e, ytop + e), (-FT - k2 + e, ytop + e),
              (-dh - k2 - 0.4 * e, yd0 - 0.4 * e)]
        pans(m, body, "arceau", pa, z - 0.08, z + 0.08, 0.042, "darkiron", ext=0.02)
        for sx in (-1, 1):
            m.cbox(body, "rivet", (sx * (FT + 0.02), ytop + e + 0.012, z), (0.05, 0.05, 0.05), "iron", rot=(0, 0, 45))
    for z in (-1.1, -0.38, 0.38, 1.14):             # 1.53 (photo) : anneaux de fer au faite des arceaux
        m.box(body, "anneau_toit", (-0.1, ytop + 0.07, z - 0.025), (0.1, ytop + 0.11, z + 0.025), "iron")
        for sx in (-1, 1):
            lo, hi = sorted((sx * 0.06, sx * 0.1))
            m.box(body, "anneau_toit", (lo, ytop + 0.03, z - 0.025), (hi, ytop + 0.07, z + 0.025), "iron")
    # cheminees sur le faite plat, plus courtes : leur haut et smoke_* restent ou ils etaient (YT_ANCIEN)
    for i, z in enumerate((-0.74, 0.76)):
        m.box(body, "cheminee_pied", (-0.13, ytop, z - 0.13), (0.13, ytop + 0.06, z + 0.13), "darkiron")
        m.box(body, "cheminee", (-0.09, ytop + 0.06, z - 0.09), (0.09, YT_ANCIEN + 0.32, z + 0.09), "iron")
        m.box(body, "cheminee_haut", (-0.12, YT_ANCIEN + 0.32, z - 0.12), (0.12, YT_ANCIEN + 0.38, z + 0.12), "copper")
        m.marker("smoke_%d" % i, (0.0, YT_ANCIEN + 0.42, z), body)
    for sx in (-1, 1):                              # gros coins de fer sur la corniche
        for z in (ZC0 - 0.02, ZC1 + 0.02):
            lo, hi = sorted((sx * (XW - 0.06), sx * (XW + 0.1)))
            m.box(body, "coin_toit", (lo, YE + 0.1, z - 0.08), (hi, YE + 0.32, z + 0.08), "ironriv")
    # 1.54.1 : la chaine et son crochet pendent a l'angle arriere et se balancent (swing_3, pivot en haut de l'anneau) ;
    # une courte potence de fer les ecarte de 0,16 bloc de plus des parois et de l'angle, pour le cone de 25 deg
    # 1.54.11 (V1k, revue A2j) : potence de 6 a 2,5 px hors de la paroi (de dos, la chaine ne sort plus de cote) : chaine
    # a x 22 a 23,5 px ; pour garder le cone de 25 deg au large de l'angle de fer, elle recule de 0,07 bloc (z) et
    # raccourcit de 0,06 bloc
    cx, cz = XW + 0.12, ZC1 + 0.40
    m.beam(body, "potence_chaine", (XW + 0.02, YE + 0.125, ZC1 + 0.02), (cx + 0.025, YE + 0.125, cz + 0.03), 0.05, 0.05,
           "darkiron")
    ch = m.bone("swing_3", body, (cx, YE + 0.1, cz))
    m.box(ch, "anneau_chaine", (cx - 0.05, YE + 0.0, cz - 0.03), (cx + 0.05, YE + 0.1, cz + 0.03), "iron")
    L.chain(m, ch, (cx, YE - 0.0, cz), (cx, YE - 0.49, cz), link=0.07, th=0.025)
    m.box(ch, "crochet_chaine", (cx - 0.04, YE - 0.58, cz - 0.02), (cx + 0.04, YE - 0.49, cz + 0.02), "darkiron")

    # -------------------------------------------------- pont avant : banquette, caisses, fanal, pare-chocs renforce
    m.box(body, "pont", (-1.0, YD - 0.12, ZD0), (1.0, YD, ZC0 - 0.08), {"all": "beam", "up": "floor"})
    sym(body, "ridelle_pont", 0.92, 1.0, YD, YD + 0.14, ZD0 + 0.12, ZC0 - 0.12, "dbeam")
    # pare-chocs en deux moities sous une traverse haute : la queue du triceratops passe dans l'echancrure
    sym(body, "pare_choc", 0.24, 1.2, 1.11, YD + 0.06, ZD0 - 0.16, ZD0, {"all": "iron", "north": "ironriv"})  # 1.50.3 : releve
    m.box(body, "traverse_pc", (-0.24, 1.24, ZD0 - 0.03), (0.24, YD + 0.06, ZD0), {"all": "iron", "north": "ironriv"})
    for sx in (-1, 1):
        lo, hi = sorted((sx * 1.2, sx * 1.28))
        m.box(body, "embout_pc", (lo, 1.0, ZD0 - 0.2), (hi, YD + 0.1, ZD0 + 0.02), "gold")
        lo, hi = sorted((sx * 0.47, sx * 0.57))
        m.box(body, "console_pont", (lo, 1.06, ZD0 + 0.02), (hi, YD - 0.12, ZD0 + 0.42), "darkiron")
    for x in (-0.84, -0.42, 0.42, 0.84):    # butoirs ; le milieu reste libre pour la queue du triceratops
        m.box(body, "butoir", (x - 0.14, 1.07, ZD0 - 0.28), (x + 0.14, 1.29, ZD0 - 0.16), "ironriv")
        m.box(body, "plaque_pc", (x - 0.1, 1.11, ZD0 - 0.3), (x + 0.1, 1.25, ZD0 - 0.28),
              {"all": "gold", "north": "gearplate"})
    # banquette du conducteur contre la facade
    yb0 = YD + 0.36
    m.box(body, "coffre_banc", (-0.98, YD, -2.06), (0.08, yb0 - 0.16, -1.68), "planks_v")
    L.bench(m, body, -0.98, 0.08, yb0, -1.86, d=0.42, back=(0.3, 1), mat="dbeam", cushion="leather")
    # caisses arrimees et fanal pose
    L.crate(m, body, (0.62, YD + 0.21, -2.15), (0.42, 0.42, 0.42))
    L.crate(m, body, (0.25, YD + 0.16, -2.6), (0.32, 0.32, 0.32))
    L.crate(m, body, (-0.3, YD + 0.13, -2.6), (0.26, 0.26, 0.26), yaw=-8)
    L.barrel(m, body, (0.74, YD + 0.16, -2.62), 0.12, 0.32)
    fx, fz = -0.72, -2.56
    m.box(body, "fanal_socle", (fx - 0.13, YD, fz - 0.13), (fx + 0.13, YD + 0.05, fz + 0.13), "darkiron")
    m.box(body, "glow_fanal", (fx - 0.1, YD + 0.05, fz - 0.1), (fx + 0.1, YD + 0.31, fz + 0.1),
          {"all": "glow_lantern", "up": "glow_flame"})
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(body, "fanal_montant", (fx + sx * 0.1 - 0.025, YD + 0.05, fz + sz * 0.1 - 0.025),
                  (fx + sx * 0.1 + 0.025, YD + 0.31, fz + sz * 0.1 + 0.025), "darkiron")
    m.box(body, "fanal_chapeau", (fx - 0.14, YD + 0.31, fz - 0.14), (fx + 0.14, YD + 0.37, fz + 0.14), "iron")
    m.box(body, "fanal_anse", (fx - 0.04, YD + 0.37, fz - 0.04), (fx + 0.04, YD + 0.43, fz + 0.04), "iron")

    # -------------------------------------------------- lanternes : deux aux angles avant, une devant la facade
    # 1.54.1 : elles se balancent (swing_0..2) ; potences allongees (LK_D*) pour que le socle passe au large de l'angle
    # de la caisse et du cadre du guichet dans tout le cone de 25 deg, diagonales comprises
    hooks = []
    for sx in (-1, 1):
        hook = np.array([sx * (XW + 0.3 + LK_DX), YE - 0.05, ZC0 - 0.27 - LK_DZ])
        m.beam(body, "potence", (sx * (XW + 0.02), YE + 0.02, ZC0 - 0.04), hook + [0, 0.04, 0], 0.05, 0.05,
               "darkiron")
        m.box(body, "potence_bout", hook + [-0.04, 0.0, -0.04], hook + [0.04, 0.08, 0.04], "gold")
        hooks.append((hook, 0.3, 0.425))   # 1.54.11 : verres 25 % plus hauts
    hook = np.array([0.3, 2.5, ZC0 - 0.42 - LK_DG])
    m.box(body, "potence", (0.27, 2.5, ZC0 - 0.46 - LK_DG), (0.33, 2.56, ZC0 - 0.04), "darkiron")
    m.box(body, "potence_pied", (0.23, 2.42, ZC0 - 0.1), (0.37, 2.58, ZC0 - 0.04), "ironriv")
    m.box(body, "potence_bout", hook + [-0.04, 0.0, -0.08], hook + [0.04, 0.08, -0.04], "gold")
    hooks.append((hook, 0.26, 0.375))
    for i, (hk, w, gh) in enumerate(hooks):
        L.lantern(m, body, i, hk, w=w, gh=gh, drop=0.0, swing=i)

    # -------------------------------------------------- essieux fixes, roues avant sur fusees (sous la caisse)
    for z, nm in ((ZF, "essieu_av"), (ZR, "essieu_ar")):
        m.box(root, nm, (-(WX - 0.2), R - 0.07, z - 0.07), (WX - 0.2, R + 0.07, z + 0.07), "darkiron")
    for sx in (-1, 1):
        sd = "r" if sx > 0 else "l"
        st = m.bone("steer_f" + sd, root, (sx * WX, R, ZF))
        lo, hi = sorted((sx * (WX - 0.24), sx * (WX - 0.1)))
        m.box(st, "fusee", (lo, R - 0.09, ZF - 0.09), (hi, R + 0.09, ZF + 0.09), "ironriv")
        L.wheel(m, st, "wheel_f" + sd, (sx * WX, R, ZF), R, width=WW, n_rim=12, spokes=8, rim_h=0.17, hub_s=0.4,
                side=sx, spoke_w=0.09)
        m.box(root, "fusee_ar", (lo, R - 0.09, ZR - 0.09), (hi, R + 0.09, ZR + 0.09), "ironriv")
        # suspension avant : support et bride entre le chassis et l'essieu
        sym(body, "support_av", 0.3, 0.42, R + 0.09, YC + 0.02, ZF - 0.08, ZF + 0.08, "darkiron", side=(sx,))
        sym(body, "bride_av", 0.27, 0.45, R - 0.1, R + 0.09, ZF - 0.1, ZF + 0.1, "ironriv", side=(sx,))
        for k, w in enumerate((0.9, 0.66, 0.42)):
            sym(body, "lame_ar", 0.38, 0.52, R + 0.07 + 0.04 * k, R + 0.11 + 0.04 * k, ZR - w / 2, ZR + w / 2, "iron",
                side=(sx,))
            sym(body, "lame_ar", 0.38, 0.52, YC - 0.2 - 0.04 * k, YC - 0.16 - 0.04 * k, ZR - w / 2, ZR + w / 2,
                "iron", side=(sx,))
        sym(body, "jumelle", 0.39, 0.51, R + 0.19, YC - 0.28, ZR - 0.06, ZR + 0.06, "ironriv", side=(sx,))
        sym(body, "bride_ar", 0.36, 0.54, YC - 0.16, YC - 0.1, ZR - 0.1, ZR + 0.1, "darkiron", side=(sx,))
        L.wheel(m, root, "wheel_b" + sd, (sx * WX, R, ZR), R, width=WW, n_rim=12, spokes=8, rim_h=0.17, hub_s=0.4,
                side=sx, spoke_w=0.09)

    # -------------------------------------------------- lourds brancards vers le triceratops
    zv = ZD0 + 0.18
    m.box(body, "cheville", (-0.045, 0.97, zv - 0.045), (0.045, YD - 0.12, zv + 0.045), "iron")
    shaft = m.bone("shaft", body, (0, 0.91, zv))
    m.box(shaft, "volee", (-1.0, 0.84, zv - 0.07), (1.0, 0.97, zv + 0.07), "dbeam")
    tipz = HITCH[2] - 1.0
    for sx in (-1, 1):
        a = np.array([sx * 0.93, 0.91, zv])
        b = np.array([sx * 1.04, 1.12, tipz])
        at = L.bent_beam(m, shaft, "brancard", a, b, (0, -0.1, 0), 0.15, 0.16, "lbeam")   # 1.50.3 : cintres en creux, sous le pare-chocs
        m.box(shaft, "bout", (b[0] - 0.1, b[1] - 0.1, b[2] - 0.12), (b[0] + 0.1, b[1] + 0.1, b[2] + 0.04), "gold")
        for t in (0.25, 0.5, 0.75):
            p = at(t)
            m.box(shaft, "frette", (p[0] - 0.1, p[1] - 0.1, p[2] - 0.045), (p[0] + 0.1, p[1] + 0.1, p[2] + 0.045),
                  "ironriv")
        lo, hi = sorted((sx * 1.0, sx * 1.05))
        m.box(shaft, "embout_volee", (lo, 0.82, zv - 0.09), (hi, 0.99, zv + 0.09), "gold")
    m.marker("hitch_0", HITCH, root)

    # -------------------------------------------------- banquettes interieures (basses) et places
    yb = YF + 0.2
    for sx in (-1, 1):
        lo, hi = sorted((sx * (XW - 0.08), sx * (XW - 0.6)))
        m.box(body, "banquette", (lo, YF, -1.3), (hi, yb, 1.6), {"all": "dbeam", "up": "planks"})
        lo, hi = sorted((sx * (XW - 0.1), sx * (XW - 0.58)))
        m.box(body, "coussin", (lo, yb, -1.27), (hi, yb + 0.06, 1.57), "redcloth")
    m.marker("seat_0", (-0.45, yb0, -1.86), body)
    for i, (x, z, ry) in enumerate(((-0.8, -0.7, -90.0), (-0.8, 0.75, -90.0), (0.8, -0.7, 90.0), (0.8, 0.75, 90.0))):
        s = m.marker("seat_%d" % (i + 1), (x, yb + 0.06, z), body)
        s.rot = (0.0, ry, 0.0)
    L.round_posts(m, ('angle', 'coin_toit'))            # 1.50.3 : montants d'angle en quart de rond
    for sx in (-1, 1):                                  # arete basse de la corniche abattue
        m.cbox(body, "boudin", (sx * (XW + 0.12), YE + 0.005, (ZC0 + ZC1) / 2), (0.07, 0.07, ZC1 - ZC0 + 0.24),
               "ironriv", rot=(0, 0, 45))
    L.bevel(m, ("jupe_bord",), axis="z")
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.6, 3.5],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 1.8, "course": 4.5, "acceleration": 1.4, "virage": 2.6, "recul": 0.9},
    "pas_hauteur": 1.0,
    "places": 5,
    "camera": {"distance": 11.0, "hauteur": 3.8},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_slow_loop", "cri": "medievalships:vehicle.chain.clank",
             "souffle": "medievalships:vehicle.steam.hiss", "meca": "medievalships:vehicle.metal.pressure_groan"},
    "attelage": {"animal": "triceratops_mecanique", "nombre": 1, "positions": [list(HITCH)]},
    "fumee": "vapeur",
}

WHEELS = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
LANTERNS = ["lantern_%d" % i for i in range(3)]
SWINGS = ["swing_%d" % i for i in range(4)]   # 1.54.1 : les lanternes (0..2) et la chaine de l'angle arriere (3)
REQUIRED = ["root", "body", "steer_fl", "steer_fr", "shaft", "hitch_0", "smoke_0", "smoke_1", "glow_0"] + \
    ["seat_%d" % i for i in range(5)] + WHEELS + LANTERNS


def cams():
    t = (0.0, 1.7, -0.3)
    return {
        "ref": L.cam_eye(62, 9.4, 1.6, 4.0, center=(0.0, -0.3), fov=42),     # 1.53 : angle de la photo
        "views": [
            ("Profil gauche", L.cam(90, 4, 15, t, fov=30)),
            ("Face avant", L.cam(0, 8, 14, t, fov=30)),
            ("Arrière", L.cam(180, 10, 13, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 14, t, fov=30)),
            ("Dessus", L.cam(90, 80, 16, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(40, 16, 14, (0, 1.6, -0.6), fov=32)
    return [
        ("Fusées +25°, brancards +15°", {"steer_fl": (0, 25, 0), "steer_fr": (0, 25, 0), "shaft": (0, 15, 0)}, c),
        ("Caisse roulis 3° / tangage 2°, lanternes 20°", {"body": (2, 0, 3), "lantern_0": (20, 0, 0),
                                                         "lantern_1": (20, 0, 0), "lantern_2": (0, 0, 20)}, c),
    ]


def checks():
    out = []
    for a in (-25, 25):
        out.append(("braquage %+d" % a, {"steer_fl": (0, a, 0), "steer_fr": (0, a, 0)}, ["steer_fl", "steer_fr"],
                    ["essieu"]))
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("brancards lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    for rx, rz in ((2, 3), (-2, -3), (2, -3), (-2, 3)):
        out.append(("caisse %+d / %+d" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu"]))
    out += L.swing_checks(SWINGS)   # 1.54.1 : lanternes et chaine dans tout leur cone de 25 deg
    for a in (-1, 1):   # virage : fusees et brancards tournent dans le meme sens
        out.append(("braquage %+d et brancards %+d" % (25 * a, 15 * a),
                    {"steer_fl": (0, 25 * a, 0), "steer_fr": (0, 25 * a, 0), "shaft": (0, 15 * a, 0)}, ["shaft"],
                    []))
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "15_fourgon_blinde.png", REQUIRED, WHEELS, poses(), checks=checks())


if __name__ == "__main__":
    main()
