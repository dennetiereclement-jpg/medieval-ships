"""Monture 14 -- CHARIOT DE MANUTENTION (1.50.0, equipe V1) : poste de conduite a l'avant (cornic, deux lanternes
allumees, calandre de fer, gros pare-choc dore), mecanique sur le toit (tubes de laiton, deux pistons, cheminee de
vapeur), plateau de bois a ridelles basses et caisses arrimees, petite grue mecanique pivotante (crane > crane_arm >
crate : la caisse cerclee de fer pend a sa chaine), engrenages de laiton aux flancs (gear_x_*), citerne rouge a
l'angle arriere, quatre roues lourdes a jante de fer et moyeu dore, roues avant directrices sur fusees.
1.54.11 (V1k, revue A2j) : tringle des lanternes 5 px plus haut (les lanternes brillent au-dessus du plateau), mat plus
clair a cornieres plus fines. Le bloc du poste, les sieges et la vue du pilote ne bougent pas.
1.54.15 (V1l, contre-revue A2k) : plus de tringle (elle faisait un cadre gris aux epaules du pilote) ; deux corbeaux
courts, un au-dessus de chaque lanterne des angles. Les deux lanternes du milieu (devant les tetes des pilotes) sont
retirees : deux lanternes, comme sur la photo ; la caisse de la grue devient swing_2.

Attelage : 1 ours_mecanique entre les brancards (hitch_0). Places : 2 (seat_0 conducteur, seat_1 a sa droite).
Usage : python3 tools/montures/V1/chariot_grue.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "chariot_grue"
# 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, cap moyen), la moitié de l'écart à la photo
# au-delà de 20 %, zones stables d'au moins 5 % : corps S 1,23 (roues et métal : mesure instable ; siège : 3 %)
GAINS_JEU = {"corps": (1.0, 1.115)}
# 1.54.11 (V1k, revue A2j) : bois du fut du mat (« beam@fut ») en luma x1,25 et sat x1,25 sur le gain de zone (en jeu
# luma 50, sat 0,41 contre 64 et 0,52 sur la photo)
GAINS_MATIERE = {"@fut": (1.25, 1.115 * 1.25)}
DYL = 5.0 / 16               # 1.54.11 : tringle et crochets des lanternes rehausses
R = 0.5
ZF, ZR = -1.35, 1.3
WX = 1.08
WW = 0.26
YP = 1.45                   # dessus du plateau
YL = 0.9                    # dessous de la caisse
XB = 0.86                   # flancs de la caisse basse
XN = 0.62                   # flancs etroits des passages de roue avant
ZW0, ZW1 = -2.0, -0.72      # passage de roue avant
ZC0, ZC1 = -2.0, -0.45      # poste de conduite
YC = 1.62                   # 1.53 : bloc moteur bas (comme sur la photo), le conducteur est assis dessus
ZB1 = 2.05                  # arriere du plateau
HITCH = (0.0, 0.0, -4.3)
CRANE = (0.0, 0.75)         # pied de la grue (x, z) ; 1.53 : recule, la grue est a l'arriere du long plateau
YA = 3.0                    # bras de la grue
ZH = 2.55                   # crochet ; 1.53 : la caisse pend derriere le plateau, comme sur la photo


def build():
    m = L.Model(MID, vtex.Atlas(14, extra=vtex.roues_bois("dore")))   # 1.54.10 (V1i) : roues de bois dore (photo 14)
    m.gains_jeu = GAINS_JEU
    m.gains_matiere = GAINS_MATIERE
    root = m.root
    body = m.bone("body", root, (0, 1.0, 0))

    def sym(bone, name, xa, xb, y0, y1, z0, z1, mat):
        for sx in (-1, 1):
            lo, hi = sorted((sx * xa, sx * xb))
            mm = mat
            if isinstance(mat, dict):
                mm = {(("east" if sx > 0 else "west") if k == "out" else
                       ("west" if sx > 0 else "east") if k == "in" else k): v for k, v in mat.items()}
            m.box(bone, name, (lo, y0, z0), (hi, y1, z1), mm)

    # -------------------------------------------------- caisse basse et plateau
    sym(body, "longeron", 0.4, 0.54, YL - 0.08, YL + 0.06, -2.3, ZB1 - 0.12, "dbeam")
    m.box(body, "fond", (-XN + 0.06, YL, ZW0), (XN - 0.06, YP - 0.08, ZW1), "dplanks")
    m.box(body, "fond_ar", (-XB + 0.08, YL, ZW1), (XB - 0.08, YP - 0.08, ZB1 - 0.08), "planks")
    sym(body, "flanc", XB - 0.08, XB, YL, YP - 0.08, ZW1, ZB1 - 0.08, {"all": "planks", "up": None})
    sym(body, "paroi_pr", XN - 0.06, XN, YL, 1.14, ZW0, ZW1, {"all": "dplanks", "up": None})
    sym(body, "coffre_pr", XN - 0.06, XB, 1.14, YP - 0.08, ZW0, ZW1, {"all": "planks", "up": None})
    sym(body, "arc_pr", XB - 0.02, XB + 0.03, 1.1, 1.18, ZW0 - 0.02, ZW1, "strap")
    m.box(body, "arriere", (-XB, YL, ZB1 - 0.08), (XB, YP - 0.08, ZB1), "planks")
    m.box(body, "plateau", (-0.98, YP - 0.08, ZC0), (0.98, YP, ZB1 + 0.04), {"all": "beam", "up": "floor"})
    for (z0, z1) in ((ZW1 + 0.05, -0.68), (0.46, ZB1 - 0.05)):
        sym(body, "galon", XB, XB + 0.02, 1.0, 1.05, z0, z1, "trim")
    sym(body, "lisse_basse", XB - 0.1, XB + 0.02, YL - 0.06, YL + 0.04, ZW1 + 0.03, ZB1 + 0.02, "dbeam")
    # ridelles basses du plateau, coins de fer
    sym(body, "ridelle", 0.9, 0.98, YP, YP + 0.14, ZC1, ZB1, "beam")
    m.box(body, "ridelle_ar", (-0.9, YP, ZB1 - 0.08), (0.9, YP + 0.14, ZB1), "beam")
    for sx in (-1, 1):
        for z in (ZC1 + 0.05, 1.0, ZB1 - 0.04):
            m.box(body, "coin_fer", (sx * 0.94 - 0.06, YP - 0.1, z - 0.06), (sx * 0.94 + 0.06, YP + 0.18, z + 0.06),
                  "ironriv")
    # engrenages de laiton aux flancs (tournent sur x)
    ng = 0
    for sx in (-1, 1):
        for (z, y, r) in ((-0.3, 1.16, 0.2), (0.22, 1.1, 0.14)):
            L.gear(m, body, "gear_x_%d" % ng, (sx * (XB + 0.075), y, z), r, axis="x", th=0.05, teeth=10)
            ng += 1
    sym(body, "platine_eng", XB, XB + 0.04, 0.88, 1.44, -0.62, 0.42, {"all": "gold", "out": "gearplate"})
    # caisses arrimees sur le plateau : empilees derriere le poste, hors du cercle balaye par le pied de grue
    L.crate(m, body, (-0.66, YP + 0.2, -0.2), (0.4, 0.4, 0.4))
    L.crate(m, body, (-0.64, YP + 0.55, -0.22), (0.3, 0.3, 0.3), yaw=12)
    L.crate(m, body, (0.62, YP + 0.17, -0.22), (0.34, 0.34, 0.34))
    L.barrel(m, body, (-0.62, YP + 0.15, 1.22), 0.14, 0.3)
    L.sack(m, body, (-0.8, YP, 1.5), (-0.4, YP + 0.2, 1.84))
    m.box(body, "corde", (0.42, YP, 1.25), (0.86, YP + 0.1, 1.7), "rope")
    # citerne rouge a l'angle arriere droit
    tz, tx = ZB1 + 0.2, 0.74
    m.cbox(body, "citerne", (tx, 0.95, tz), (0.32, 0.86, 0.32), {"all": ("panel_red", "stretch", {}),
                                                                 "up": "brass", "down": "iron"})
    m.cbox(body, "citerne", (tx, 0.95, tz), (0.31, 0.85, 0.31), {"all": ("panel_red", "stretch", {}),
                                                                 "up": "brass", "down": "iron"}, rot=(0, 45, 0))
    for y in (0.66, 1.24):
        m.cbox(body, "cercle", (tx, y, tz), (0.36, 0.05, 0.36), "gold")
    m.box(body, "robinet", (tx - 0.04, 1.38, tz - 0.04), (tx + 0.04, 1.5, tz + 0.04), "brass")
    for y in (0.75, 1.15):
        m.box(body, "patte_citerne", (tx - 0.04, y, ZB1), (tx + 0.04, y + 0.06, tz - 0.12), "darkiron")

    # -------------------------------------------------- bloc moteur bas a l'avant (1.53, gros plan de la photo)
    # plus de cabine vitree : un bloc de planches ferre, a montants sombres et ornements d'or, porte la mecanique (tubes,
    # pistons, cheminee) ; la banquette du conducteur est posee dessus, a l'arriere du bloc
    sym(body, "paroi_poste", 0.9, 0.98, YP, YC, ZC0, ZC1, {"all": "planks_v", "up": None})
    m.box(body, "facade", (-0.9, YP, ZC0), (0.9, YC, ZC0 + 0.08), {"all": "planks_v", "up": None})
    m.box(body, "dos_poste", (-0.9, YP, ZC1 - 0.08), (0.9, YC, ZC1), {"all": "planks_v", "up": None})
    for (z0, z1) in ((ZC0 - 0.04, ZC0 + 0.1), (-1.3, -1.18), (ZC1 - 0.1, ZC1 + 0.04)):
        sym(body, "montant", 0.88, 1.02, YP, YC, z0, z1, "dbeam")
    sym(body, "ornement", 0.98, 1.0, YP + 0.03, YC - 0.03, -1.84, -1.4, {"all": "gold", "out": "gearplate"})
    sym(body, "ornement", 0.98, 1.0, YP + 0.03, YC - 0.03, -1.08, -0.6, {"all": "gold", "out": "gearplate"})
    m.box(body, "corniche", (-1.06, YC, ZC0 - 0.1), (1.06, YC + 0.08, ZC1 + 0.1), "dbeam")
    m.box(body, "toit_poste", (-1.0, YC + 0.08, ZC0 - 0.04), (1.0, YC + 0.14, ZC1 + 0.04), "dplanks")
    for sx in (-1, 1):
        for z in (ZC0 - 0.1, ZC1 + 0.1):
            lo, hi = sorted((sx * 1.0, sx * 1.1))
            m.box(body, "angle_dore", (lo, YC - 0.05, z - 0.05), (hi, YC + 0.13, z + 0.05), "gold")
    # calandre de fer et pare-choc dore
    m.box(body, "calandre", (-0.7, YL + 0.06, ZC0 - 0.04), (0.7, YP - 0.1, ZC0), {"all": "darkiron", "north": "grille"})
    m.box(body, "pare_choc", (-1.04, 0.6, -2.34), (1.04, 0.92, ZC0 - 0.04), {"all": "iron", "up": "ironriv"})  # 1.50.2 : releve
    for x in (-0.6, 0.0, 0.6):
        m.box(body, "plaque_pc", (x - 0.16, 0.64, -2.36), (x + 0.16, 0.88, -2.34), {"all": "gold", "north": "gearplate"})
    for sx in (-1, 1):
        lo, hi = sorted((sx * 1.04, sx * 1.14))
        m.box(body, "embout_pc", (lo, 0.46, -2.38), (hi, 0.96, ZC0 - 0.04), "gold")
    # banquette du conducteur sur le bloc, dossier bas
    bench_y = 1.86
    yb = YC + 0.14
    m.box(body, "banc", (-0.82, yb, -0.88), (0.82, bench_y - 0.04, -0.5), "lbeam")
    m.box(body, "coussin", (-0.78, bench_y - 0.04, -0.85), (0.78, bench_y + 0.03, -0.54), "cushion")
    m.box(body, "dossier", (-0.8, yb, -0.5), (0.8, bench_y + 0.3, -0.44), "beam")
    m.box(body, "dossier_coussin", (-0.74, bench_y + 0.03, -0.54), (0.74, bench_y + 0.26, -0.5), "cushion")
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.8, sx * 0.86))
        m.box(body, "accoudoir", (lo, yb, -0.9), (hi, bench_y + 0.14, -0.44), "gold")
    # mecanique sur le bloc : tubes de laiton, pistons, chaudiere, cheminee
    yt = YC + 0.14
    for z in (-1.82, -1.52):
        m.box(body, "tube", (-0.78, yt + 0.02, z - 0.09), (0.78, yt + 0.2, z + 0.09), "brassb")
        for sx in (-1, 1):
            lo, hi = sorted((sx * 0.78, sx * 0.88))
            m.box(body, "bouchon", (lo, yt, z - 0.12), (hi, yt + 0.24, z + 0.12), "copper")
        for x in (-0.4, 0.4):
            m.box(body, "collier", (x - 0.04, yt, z - 0.11), (x + 0.04, yt + 0.22, z + 0.11), "darkiron")
    L.cyl12(m, body, "chaudiere", (0.0, yt + 0.24, -1.67), 0.2, 0.9, "x", "copper")
    for x in (-0.3, 0.3):
        m.box(body, "cercle_ch", (x - 0.03, yt, -1.93), (x + 0.03, yt + 0.46, -1.41), "gold")
    for i, x in enumerate((-0.55, -0.2)):
        z = -1.15
        m.box(body, "cylindre", (x - 0.09, yt, z - 0.09), (x + 0.09, yt + 0.3, z + 0.09), "brass")
        m.box(body, "cylindre_bague", (x - 0.11, yt + 0.2, z - 0.11), (x + 0.11, yt + 0.25, z + 0.11), "gold")
        pb = m.bone("piston_%d" % i, body, (x, yt + 0.3, z))
        m.box(pb, "tige", (x - 0.03, yt + 0.3, z - 0.03), (x + 0.03, yt + 0.5, z + 0.03), "iron")
        m.box(pb, "tete", (x - 0.07, yt + 0.5, z - 0.07), (x + 0.07, yt + 0.56, z + 0.07), "darkiron")
    cx, cz = 0.5, -1.15
    m.box(body, "cheminee", (cx - 0.09, yt, cz - 0.09), (cx + 0.09, yt + 0.7, cz + 0.09), "darkiron")
    m.box(body, "cheminee_bague", (cx - 0.11, yt + 0.25, cz - 0.11), (cx + 0.11, yt + 0.3, cz + 0.11), "brass")
    m.box(body, "cheminee_haut", (cx - 0.13, yt + 0.7, cz - 0.13), (cx + 0.13, yt + 0.78, cz + 0.13), "copper")
    m.marker("smoke_0", (cx, yt + 0.82, cz), body)

    # -------------------------------------------------- lanternes : deux, aux angles devant le haut du bloc (photo)
    # 1.54.11 (V1k, revue A2j) : 5 px plus haut (crochets a 34,8 px), le verre brille au-dessus du plateau comme sur la
    # photo ; les potences posent sur deux montants au bord du toit du poste
    # 1.54.15 (V1l, contre-revue A2k) : la tringle de 32 px est remplacee par deux corbeaux de 6,5 px (x +-9,4 a +-15,9),
    # rien ne passe entre x -9,4 et 9,4 devant les pilotes ; meme hauteur de lanternes
    yh, zh = YC + 0.24 + DYL, ZC0 - 0.55  # 1.54.11 : 0,05 plus en avant, le socle balance au large de la corniche
    for sx in (-1, 1):
        lo, hi = sorted((sx * 9.4 / 16, sx * 15.9 / 16))
        m.box(body, "corbeau", (lo, yh, zh - 0.03), (hi, yh + 0.06, zh + 0.03), "brassb")
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.98, sx * 1.04))
        m.box(body, "potence", (lo, yh - 0.02, zh - 0.04), (hi, yh + 0.08, ZC0 - 0.06), "darkiron")
        m.box(body, "montant_potence", (lo, YC + 0.13, ZC0 - 0.13), (hi, yh - 0.02, ZC0 - 0.06), "darkiron")
        m.box(body, "potence_bout", (sx * 1.01 - 0.05, yh - 0.045, zh - 0.05), (sx * 1.01 + 0.05, yh + 0.105, zh + 0.05),
              "gold")
    for i, x in enumerate((-0.8, 0.8)):
        L.lantern(m, body, i, (x, yh, zh), w=0.28, gh=0.375, drop=0.0, swing=i)   # 1.54.1 : pendule swing_<i>

    # -------------------------------------------------- grue : pied pivotant, bras, caisse pendue
    px, pz = CRANE
    crane = m.bone("crane", body, (px, YP, pz))
    m.cbox(crane, "tourelle", (px, YP + 0.04, pz), (0.56, 0.08, 0.56), "brass")
    m.cbox(crane, "tourelle", (px, YP + 0.04, pz), (0.55, 0.075, 0.55), "brass", rot=(0, 45, 0))
    # 1.53 (photo) : fut massif a cornieres de fer
    # 1.54.11 (V1k, revue A2j) : fut plus clair (beam@fut), cornieres de 1,1 a 0,6 px (elles prenaient 40 % des faces)
    m.box(crane, "fut", (px - 0.17, YP + 0.08, pz - 0.17), (px + 0.17, YA - 0.12, pz + 0.17), "beam@fut")
    for sx in (-1, 1):
        for sz in (-1, 1):
            lo, hi = sorted((sx * 0.152, sx * 0.19))
            zl, zh2 = sorted((sz * 0.152, sz * 0.19))
            m.box(crane, "corniere", (px + lo, YP + 0.12, pz + zl), (px + hi, YA - 0.2, pz + zh2), "darkiron")
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.15, sx * 0.2))
        m.box(crane, "chape", (px + lo, YA - 0.18, pz - 0.21), (px + hi, YA + 0.16, pz + 0.21), "gold")
        lo, hi = sorted((sx * 0.2, sx * 0.25))
        m.box(crane, "axe_bras", (px + lo, YA - 0.05, pz - 0.05), (px + hi, YA + 0.05, pz + 0.05), "iron")
    for y in (YP + 0.3, 2.3):
        m.box(crane, "bague_fut", (px - 0.225, y, pz - 0.225), (px + 0.225, y + 0.08, pz + 0.225), "gold")
    m.box(crane, "treuil", (px - 0.22, YP + 0.42, pz - 0.4), (px + 0.22, YP + 0.62, pz - 0.19), "darkiron")
    m.box(crane, "tambour", (px - 0.18, YP + 0.44, pz - 0.38), (px + 0.18, YP + 0.6, pz - 0.21), "rope")
    m.box(crane, "contrepoids", (px - 0.2, YP + 0.08, pz - 0.46), (px + 0.2, YP + 0.36, pz - 0.21),
          {"all": "darkiron", "north": "ironriv"})
    arm = m.bone("crane_arm", crane, (px, YA, pz))
    fz0, fz1 = pz - 0.26, ZH + 0.14                 # 1.50.2 : fleche galbee en trois troncons (bouts inchanges)
    fat = L.bent_beam(m, arm, "fleche", (px, YA + 0.03, fz0), (px, YA + 0.03, fz1), (0, 0.14, 0), 0.2, 0.18, "lbeam")
    m.beam(arm, "jambe", (px, YA - 0.3, pz + 0.25), (px, YA - 0.06, pz + 0.75), 0.08, 0.08, "beam")
    m.box(arm, "embout_fleche", (px - 0.12, YA - 0.08, ZH + 0.14), (px + 0.12, YA + 0.14, ZH + 0.22), "gold")
    m.box(arm, "poulie", (px - 0.05, YA - 0.18, ZH - 0.07), (px + 0.05, YA - 0.06, ZH + 0.07), "iron")
    for z in (pz + 0.6, 1.2):
        dy = fat((z + 0.025 - fz0) / (fz1 - fz0))[1] - (YA + 0.03)
        m.box(arm, "bague_fleche", (px - 0.12, YA - 0.1 + dy, z), (px + 0.12, YA + 0.16 + dy, z + 0.05), "brass")
    # 1.54.1 : la caisse se balance au bout de sa chaine (meme pivot : le haut du crochet) ; swing_2 depuis la 1.54.15
    cr = m.bone("crate", m.bone("swing_2", arm, (px, YA - 0.18, ZH)), (px, YA - 0.18, ZH))
    yk = YA - 0.18
    m.box(cr, "crochet", (px - 0.04, yk - 0.18, ZH - 0.04), (px + 0.04, yk, ZH + 0.04), "iron")
    m.box(cr, "anneau_crochet", (px - 0.08, yk - 0.24, ZH - 0.03), (px + 0.08, yk - 0.18, ZH + 0.03), "iron")
    ytop = 2.42
    for sx in (-1, 1):
        for sz in (-1, 1):
            L.chain(m, cr, (px, yk - 0.24, ZH), (px + sx * 0.32, ytop + 0.02, ZH + sz * 0.32), link=0.06, th=0.02)
    m.cbox(cr, "caisse_grue", (px, (ytop + 1.8) / 2, ZH), (0.8, ytop - 1.8, 0.8), "crate")
    for y in (1.88, ytop - 0.08):
        m.cbox(cr, "cercle_caisse", (px, y, ZH), (0.84, 0.05, 0.84), "ironriv")

    # -------------------------------------------------- roues et fusees
    m.box(root, "essieu_av", (-0.82, R - 0.06, ZF - 0.06), (0.82, R + 0.06, ZF + 0.06), "darkiron")
    m.box(root, "essieu_ar", (-0.88, R - 0.06, ZR - 0.06), (0.88, R + 0.06, ZR + 0.06), "darkiron")
    for z in (ZF, ZR):
        sym(body, "lame", 0.41, 0.53, R + 0.06, R + 0.09, z - 0.4, z + 0.4, "iron")
        sym(body, "lame", 0.43, 0.51, R + 0.09, YL - 0.08, z - 0.26, z + 0.26, "iron")
        sym(body, "bride", 0.37, 0.57, R - 0.09, YL - 0.075, z - 0.09, z + 0.09, "ironriv")
    for sx in (-1, 1):
        sd = "r" if sx > 0 else "l"
        st = m.bone("steer_f" + sd, root, (sx * WX, R, ZF))
        lo, hi = sorted((sx * 0.82, sx * 0.92))
        m.box(st, "fusee", (lo, R - 0.09, ZF - 0.09), (hi, R + 0.09, ZF + 0.09), "ironriv")
        L.wheel(m, st, "wheel_f" + sd, (sx * WX, R, ZF), R, width=WW, n_rim=10, spokes=6, rim_h=0.16, hub_s=0.4,
                side=sx, spoke_w=0.1)
        L.wheel(m, root, "wheel_b" + sd, (sx * WX, R, ZR), R, width=WW, n_rim=10, spokes=6, rim_h=0.16, hub_s=0.4,
                side=sx, spoke_w=0.1)

    # -------------------------------------------------- brancards vers l'ours (sous le pare-choc)
    zv = -2.2
    m.box(body, "cheville", (-0.04, 0.42, zv - 0.04), (0.04, YL - 0.08, zv + 0.04), "iron")
    shaft = m.bone("shaft", body, (0, 0.36, zv))
    m.box(shaft, "volee", (-0.98, 0.3, zv - 0.06), (0.98, 0.42, zv + 0.06), "beam")
    tipz = HITCH[2] - 0.9
    for sx in (-1, 1):
        a = np.array([sx * 0.92, 0.36, zv])       # brancards ecartes : l'ours (0,83 de demi-largeur) passe entre
        b = np.array([sx * 1.03, 1.25, tipz])
        at = L.bent_beam(m, shaft, "brancard", a, b, (0, -0.14, 0), 0.13, 0.14, "lbeam")  # 1.50.2 : cintres, bas sous le pare-choc
        m.box(shaft, "bout", (b[0] - 0.09, b[1] - 0.09, b[2] - 0.11), (b[0] + 0.09, b[1] + 0.09, b[2] + 0.03), "gold")
        for t in (0.35, 0.68):
            p = at(t)
            m.box(shaft, "frette", (p[0] - 0.09, p[1] - 0.09, p[2] - 0.04), (p[0] + 0.09, p[1] + 0.09, p[2] + 0.04),
                  "iron")
        lo, hi = sorted((sx * 0.98, sx * 1.02))
        m.box(shaft, "embout_volee", (lo, 0.28, zv - 0.08), (hi, 0.44, zv + 0.08), "gold")
    pal = at(0.07)      # 1.51 : recule pres de la volee, hors de portee des pattes arriere de l'ours
    m.box(shaft, "palonnier", (-0.84, pal[1] - 0.06, pal[2] - 0.06), (0.84, pal[1] + 0.06, pal[2] + 0.06), "beam")
    m.marker("hitch_0", HITCH, root)

    # -------------------------------------------------- places
    m.marker("seat_0", (-0.38, bench_y + 0.03, -0.69), body)
    m.marker("seat_1", (0.38, bench_y + 0.03, -0.69), body)
    L.round_posts(m, ('coin_fer', 'angle_dore'))        # 1.50.3 : montants d'angle en quart de rond
    L.bevel(m, ("ridelle",), axis="z")                  # aretes hautes du plateau abattues
    L.bevel(m, ("ridelle_ar",), axis="x")
    for sx in (-1, 1):                                  # bas de caisse galbe
        L.galbe(m, body, "galbe", XB, YL - 0.02, ZW1 + 0.02, ZB1 - 0.1, sx, "planks", h=0.26, out=0.02, tuck=0.1)
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.4, 3.2],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 2.2, "course": 5.5, "acceleration": 1.8, "virage": 3.0, "recul": 1.0},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 9.5, "hauteur": 3.4},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_slow_loop", "cri": "medievalships:vehicle.metal.creak",
             "souffle": "medievalships:vehicle.steam.hiss", "meca": "medievalships:vehicle.rope.pulley"},
    "attelage": {"animal": "ours_mecanique", "nombre": 1, "positions": [list(HITCH)]},
    "fumee": "vapeur",
}

WHEELS = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
LANTERNS = ["lantern_%d" % i for i in range(2)]
SWINGS = ["swing_%d" % i for i in range(3)]   # 1.54.1 : les lanternes (0, 1) et la caisse (2) ; 1.54.15 : deux lanternes
REQUIRED = ["root", "body", "seat_0", "seat_1", "steer_fl", "steer_fr", "shaft", "hitch_0", "crane", "crane_arm",
            "crate", "smoke_0", "glow_0", "gear_x_0", "piston_0"] + WHEELS + LANTERNS


def cams():
    t = (0.0, 1.6, -0.2)
    return {
        "ref": L.cam_eye(62, 9.6, 1.5, 4.0, center=(0.0, -0.1), fov=42),
        "views": [
            ("Profil gauche", L.cam(90, 4, 14, t, fov=30)),
            ("Face avant", L.cam(0, 8, 13, t, fov=30)),
            ("Arrière", L.cam(180, 10, 12, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 13, t, fov=30)),
            ("Dessus", L.cam(90, 80, 15, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(40, 16, 13, (0, 1.5, -0.4), fov=32)
    return [
        ("Grue pivotée 90°, caisse en pendule 20°", {"crane": (0, 90, 0), "crate": (20, 0, 0),
                                                      "steer_fl": (0, 25, 0), "steer_fr": (0, 25, 0)}, c),
        ("Bras -10°, caisse 20° de côté, pistons", {"crane_arm": (-10, 0, 0), "crate": (0, 0, 20),
                                                    "gear_x_0": (45, 0, 0)}, c),
        ("Caisse roulis 6° / tangage 4°", {"body": (4, 0, 6), "shaft": (0, -15, 0)}, c),
    ]


def checks():
    out = []
    for a in (-30, 30):
        out.append(("braquage %+d" % a, {"steer_fl": (0, a, 0), "steer_fr": (0, a, 0)}, ["steer_fl", "steer_fr"],
                    ["essieu_av"]))
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("brancards lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    for rx, rz in ((4, 6), (-4, -6), (4, -6), (-4, 6)):
        out.append(("caisse %+d / %+d" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu"]))
    for yaw in (-90, -60, 60, 90):
        out.append(("grue lacet %+d" % yaw, {"crane": (0, yaw, 0)}, ["crane"], []))
    for p in (-10, 10):
        out.append(("bras tangage %+d" % p, {"crane_arm": (p, 0, 0)}, ["crane_arm"], []))
    out += L.swing_checks(SWINGS)   # 1.54.1 : lanternes et caisse dans tout leur cone de 25 deg
    for p in (-10, 10):   # la caisse au bout du cone, le bras leve ou baisse
        out += [(n + ", bras %+d" % p, dict(pose, crane_arm=(p, 0, 0)), mv, ig)
                for n, pose, mv, ig in L.swing_checks(["swing_2"])]
    for a in (-1, 1):   # virage : roues et brancards tournent dans le meme sens
        pose = {"steer_fl": (0, 30 * a, 0), "steer_fr": (0, 30 * a, 0)}
        pose["shaft"] = (0, 15 * a, 0)
        out.append(("braquage %+d et brancards %+d" % (30 * a, 15 * a), pose, ["shaft"], []))
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "14_chariot_grue.png", REQUIRED, WHEELS, poses(), checks=checks())


if __name__ == "__main__":
    main()
