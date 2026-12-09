"""Finitions 1.48.0 des caravanes 1 a 5 (royale, guerrier, druide, arcanique, ingenieur) : ce qui fait la difference de
pres et de la camera basse, sans sortir de l'enveloppe (memes boites de collision, dimensions, places, os animes).

Communes (communes, appelee par caravane_base.build apres le bas de caisse) :
  * dessous : fleche (perche) entre l'essieu arriere et le train avant ; frein arriere (traverse, deux sabots contre
    les bandages, suspentes) et sa manivelle a l'angle arriere ;
  * tonnelet d'eau couche sur deux consoles a l'arriere (cote -x, hors du debattement de la porte) ; corde lovee pendue
    a une cheville sur le flanc -x ;
  (les roues -- rayons effiles, jantes cerclees et cloutees, moyeux frettes -- sont dans caravlib.wheel ; les bois bas
  salis, la toile tendue sur ses arceaux, les panneaux du theme dans les peintres de caravlib.)
Du theme (theme, appelee par caravane_base.build apres le decor du generateur) :
  * royale : couronne doree sur l'arc du fronton, jardinieres fleuries (rouge, blanc, or) sous les grandes fenetres,
    batterie de cuivre pendue sous l'etal ;
  * guerrier : bande de fer rivetee sur les flancs, panoplies (ecu cloue sur deux lances croisees), marmite, louche et
    poele de fer sous l'etal ;
  * druide : bois vivant (rameaux d'ecorce sur l'arc du fronton, feuilles), polypores sur les caissons,
    champignons sur la galerie, bottes d'herbes qui sechent sous le fronton, jardinieres moussues ;
  * arcanique : croissant de lune et etoile dores sur l'arc du fronton, runes lumineuses sur les chapeaux de moyeu ;
  * ingenieur : conduite de cuivre basse sur le flanc -x (colliers, coudes dans la paroi), vanne a volant et son
    manometre, outils pendus sous l'etal.
Regle de conception (audit a zero defaut, comme le reste des generateurs) : faces paralleles a 0.02 au moins, objets
poses enfonces de 0.02 dans leur support ; ni coffre, ni marche, ni drapeau.
"""
import math

import numpy as np

import caravane_base as B
from caravane_base import HW, Y_SLAB0, Z_REAR, ROOF_RIDGE, Z_ROOF1, roof_y

cl = B.cl
S2 = math.sqrt(0.5)


def find_bone(b, name):
    if b.name == name:
        return b
    for c in b.children:
        r = find_bone(c, name)
        if r is not None:
            return r
    return None


def _rim_reach(r, rim, n, ph):
    """Rayon maximal (coins compris) de la jante polygonale : les sabots de frein restent dehors quand elle tourne."""
    da = 360.0 / n
    seg = 2 * r * math.tan(math.radians(da / 2)) + rim * 0.9
    best = 0.0
    for i in range(n):
        a = math.radians(ph + i * da)
        c = np.array([r * math.cos(a), r * math.sin(a)])
        t = np.array([-math.sin(a), math.cos(a)])
        nn = np.array([math.cos(a), math.sin(a)])
        for st in (-1, 1):
            for sn in (-1, 1):
                best = max(best, float(np.linalg.norm(c + t * st * seg / 2 + nn * sn * rim / 2)))
    return best


# ---------------------------------------------------------------- communes
def dessous(m, cs):
    """Fleche, frein arriere et sa manivelle (dessous vu de la camera basse)."""
    ess = find_bone(m.root, "essieu_ar")
    hy = B.HUB_R
    # fleche (perche) : de l'essieu arriere au train avant, hors du plateau tournant (rayon 0.36)
    m.box(ess, "fleche", -0.055, hy - 0.04, B.ZR - 0.10, 0.055, hy + 0.03, B.ZF - 0.40,
          {"all": "dbeam_h", "+z": "end", "-z": "end"})
    m.box(ess, "fleche_fer", -0.075, hy - 0.06, B.ZF - 0.52, 0.075, hy + 0.05, B.ZF - 0.44, "iron")
    # frein : sabots contre l'arriere des bandages, traverse, suspentes
    zt = B.ZR - _rim_reach(B.R_RIM_R, 0.11, B.N_RIM_R, B.PH_R) - 0.015
    for s in (1, -1):
        x = s * B.XW
        m.box(ess, "frein_sabot_%d" % (s > 0), x - 0.05, hy - 0.10, zt - 0.05, x + 0.05, hy + 0.10, zt,
              {"all": "dbeam_v", "+z": "iron", "-z": "iron"})
    m.box(ess, "frein_traverse", -B.XW - 0.03, hy - 0.02, zt - 0.095, B.XW + 0.03, hy + 0.05, zt - 0.03,
          {"all": "dbeam_h", "+x": "end", "-x": "end"})
    # suspentes : posees sur la traverse, montent dans la ceinture arriere (z -2.15 .. -2.08) et la depassent de
    # 0.02 vers l'avant (faces a plus de 1/64 des siennes ; vue de flanc, le jour entre suspente et vis reste large)
    for s in (1, -1):
        m.box(ess, "frein_suspente_%d" % (s > 0), s * 0.75 - 0.025, hy + 0.05, Z_REAR - 0.05, s * 0.75 + 0.025,
              Y_SLAB0 + 0.03, Z_REAR - 0.01, "iron")
    # manivelle du frein a l'angle arriere +x (vis verticale derriere la ceinture, bras et poignee)
    # (pas dans le niveau de detail : la vis y serait retiree, trop fine, et la bielle flotterait)
    if cl.LOD:
        return
    zp = (Z_REAR - 0.21, Z_REAR - 0.165)              # 0.065 derriere la ceinture : pas de fente fermee de flanc
    m.box(cs, "frein_vis", 0.93, hy + 0.01, zp[0], 0.97, 1.42, zp[1], "iron")
    m.box(cs, "frein_bielle", 0.93, hy + 0.0, zp[1] - 0.005, 0.97, hy + 0.03, zt - 0.06, "iron")
    m.box(cs, "frein_bras", 0.66, 1.39, zp[0] + 0.005, 0.99, 1.43, zp[1] - 0.005, "iron")
    m.box(cs, "frein_poignee", 0.64, 1.41, zp[0] - 0.005, 0.70, 1.52, zp[1] + 0.005, {"all": "beam_v", "+y": "end"})


def tonnelet(m, cs):
    """Tonnelet d'eau couche sur deux consoles de fer a l'arriere, cote -x (la porte s'ouvre cote +x), robinet."""
    x0, x1, yc, zc, r = -0.84, -0.42, 1.28, Z_REAR - 0.215, 0.135
    cl.octo(m, cs, "tonnelet", (x0, yc, zc), (x1, yc, zc), r, "planks", "end")
    for k, xc in enumerate((x0 + 0.09, x1 - 0.09)):
        cl.octo(m, cs, "tonnelet_cercle%d" % k, (xc - 0.035, yc, zc), (xc + 0.035, yc, zc), r + 0.02, "iron", "iron",
                inset=0.0175)
        # console engagee dans la ceinture arriere (z -2.15 .. -2.08, haut 1.09) : pas de jour dessous vue de flanc
        m.box(cs, "tonnelet_console%d" % k, xc - 0.055, 1.06, Z_REAR - 0.36, xc + 0.055, yc - r + 0.01,
              Z_REAR - 0.05, "iron")
    m.box(cs, "tonnelet_robinet", -0.66, yc - 0.10, zc - r - 0.05, -0.60, yc - 0.04, zc - r + 0.03, "brass")


def corde(m, cs):
    """Corde lovee pendue a une cheville, travee arriere du flanc -x, sous la petite fenetre."""
    xs = -(HW + 0.11)
    # cheville : dessus a 0.035 du haut du caisson (1.54) et a 0.025 du haut des runes (1.48), dessous engage de 0.025 ;
    # bouts a 0.02 et 0.03 des faces des runes (z -1.745 .. -1.655)
    m.box(cs, "corde_cheville", -(HW + 0.14), 1.455, -1.725, -(HW - 0.02), 1.505, -1.685,
          {"all": "beam_h", "-x": "end"})
    m.plane_zy(cs, "corde_lovee", -1.86, 1.18, -1.56, 1.50, xs, "cut_coil", flip=True)


def communes(m, cs, opts):
    dessous(m, cs)
    tonnelet(m, cs)
    corde(m, cs)


# ---------------------------------------------------------------- pieces du theme
def jardinieres(m, cs, flowers, box_mat, band_mat, top_mat="dplanks"):
    """Jardinieres sous les grandes fenetres des deux flancs (au-dessus de l'etal), engagees de 0.04 dans la paroi,
    sur deux consoles de fer ; fleurs en deux plans croises (un seul dans le niveau de detail). Le dessus reste sous
    celui des caissons bas (1.54) : aucune face parallele a moins de 0.02 de la paroi, des caissons ou de l'appui."""
    z0, z1 = 0.33, 0.84
    for s, sd in ((1, "g"), (-1, "d")):
        def X(a, b):
            return (s * a, s * b) if s > 0 else (s * b, s * a)
        xa, xb = X(HW - 0.04, HW + 0.20)
        face = "+x" if s > 0 else "-x"
        m.box(cs, "jardiniere_%s" % sd, xa, 1.34, z0, xb, 1.50, z1, {"all": box_mat, "+y": top_mat})
        xa, xb = X(HW - 0.06, HW + 0.22)
        m.box(cs, "jardiniere_bande_%s" % sd, xa, 1.455, z0 - 0.02, xb, 1.52, z1 + 0.02,
              {"all": band_mat, face: band_mat})
        for k, z in enumerate((z0 + 0.06, z1 - 0.06)):
            xa, xb = X(HW - 0.03, HW + 0.16)
            m.box(cs, "jardiniere_console_%s%d" % (sd, k), xa, 1.29, z - 0.02, xb, 1.36, z + 0.02, "iron")
        xm = s * (HW + 0.11)
        for k, z in enumerate((z0 + 0.15, z1 - 0.14)):
            for e, a in enumerate((90.0 + 32.0,) if cl.LOD else (90.0 + 32.0, 90.0 - 32.0)):
                m.sprite(cs, "fleurs_jardiniere_%s%d%d" % (sd, k, e), (xm, 1.50 + 0.115 - 0.02, z + 0.02 * e), 0.30,
                         0.23, cl._ry(a + 9 * k), flowers)


def ustensiles(m, cs, metal):
    """Batterie de cuisine pendue sous le bord de l'etal (flanc +x) : poele, louche, marmite a sa chaine. Pas dans le
    niveau de detail (queues et chaine trop fines y seraient retirees : les recipients flotteraient)."""
    if cl.LOD:
        return
    x = HW + 0.48                                     # pres du bord de la tablette, hors de l'aplomb des consoles
    zs = (-0.38, -0.13, 0.13)
    # poele : disque (axe x) et queue engagee de 0.02 dans la tablette
    z = zs[0]
    cl.octo(m, cs, "poele", (x - 0.035, 1.05, z), (x + 0.035, 1.05, z), 0.085, metal, "iron", inset=0.0175)
    m.box(cs, "poele_queue", x - 0.012, 1.11, z - 0.014, x + 0.012, 1.32, z + 0.014, "iron")
    # louche
    z = zs[1]
    m.box(cs, "louche_manche", x - 0.01, 1.02, z - 0.012, x + 0.01, 1.32, z + 0.012, "iron")
    m.box(cs, "louche_cuilleron", x - 0.04, 0.97, z - 0.04, x + 0.04, 1.04, z + 0.04, metal)
    # marmite pendue a sa chaine
    z = zs[2]
    cl.octo(m, cs, "marmite", (x, 0.98, z), (x, 1.10, z), 0.055, metal, "soot")
    m.box(cs, "marmite_chaine", x - 0.01, 1.08, z - 0.01, x + 0.01, 1.32, z + 0.01, "iron")


def herbes(m, cs, pts, size=(0.15, 0.30)):
    """Bottes d'herbes qui sechent, pendues tete en bas sous l'arc (deux plans croises, haut engage dans l'arc)."""
    w, h = size
    for k, (x, ytop, z) in enumerate(pts):
        for e, a in enumerate((45.0,) if cl.LOD else (45.0, -45.0)):
            m.sprite(cs, "herbes_botte_%d%d" % (k, e), (x, ytop + 0.03 - h / 2, z), w, h, cl._ry(a + 13 * k),
                     "cut_herbs", vflip=True)


def royale(m, cs, opts):
    """Couronne doree sur l'arc du fronton (bandeau, bonnet de velours, fleurons, globe et croix), jardinieres
    fleuries, batterie de cuivre."""
    y0 = ROOF_RIDGE + 0.01
    zc = 2.3025                                       # arc du fronton : z 2.21 .. 2.395
    m.box(cs, "couronne_bandeau", -0.17, y0, zc - 0.0725, 0.17, y0 + 0.075, zc + 0.0725, "gold")
    m.box(cs, "couronne_bonnet", -0.13, y0 + 0.055, zc - 0.0475, 0.13, y0 + 0.18, zc + 0.0525,
          {"all": "cloth", "+y": "cushion"})
    for k, x in enumerate((-0.15, -0.075, 0.0, 0.075, 0.15)):
        if k % 2 == 0:      # grands fleurons : losanges, z 2.335 .. 2.395
            hgt = 0.11
            yf = y0 + (0.10 if k == 2 else 0.07 + hgt / 2)
            m.rbox(cs, "couronne_fleuron_%d" % k, (x, yf, zc + 0.0625), (hgt * 0.72, hgt * 0.72, 0.06),
                   "gold", cl._rz(45.0))
        else:               # perles : losanges tournes de 60 deg, plus saillants (z 2.315 .. 2.42)
            hgt = 0.075
            m.rbox(cs, "couronne_fleuron_%d" % k, (x, y0 + 0.075 + hgt / 2, zc + 0.065),
                   (hgt * 0.62, hgt * 0.62, 0.105), "gold", cl._rz(60.0))
    m.box(cs, "couronne_globe", -0.03, y0 + 0.16, zc - 0.03 + 0.0025, 0.03, y0 + 0.24, zc + 0.03 + 0.0025, "gold")
    m.box(cs, "couronne_croix_v", -0.012, y0 + 0.22, zc - 0.012 + 0.0025, 0.012, y0 + 0.34, zc + 0.012 + 0.0025, "gold")
    m.box(cs, "couronne_croix_h", -0.045, y0 + 0.28, zc - 0.032 + 0.0025, 0.045, y0 + 0.305, zc + 0.032 + 0.0025,
          "gold")
    jardinieres(m, cs, "cut_flowers_r", "paint_h", "trim")
    ustensiles(m, cs, "copper")


def guerrier(m, cs, opts):
    """Bande de fer rivetee basse sur les flancs (chene cercle de fer), panoplies : ecu cloue sur deux lances
    croisees dans la travee sans fenetre ; marmite, louche et poele de fer."""
    for s, sd in ((1, "g"), (-1, "d")):
        def out(a, b):
            return (s * HW + s * a, s * HW + s * b) if s > 0 else (s * HW + s * b, s * HW + s * a)
        xa, xb = out(0.04, 0.08)
        m.box(cs, "bande_fer_%s" % sd, xa, 1.42, B.Z_REAR + 0.02, xb, 1.47, B.Z_FRONT - 0.02, "iron")
        # panoplie de la travee z -0.40 .. -0.02 (caisson haut, entre les poteaux 0.08 et -0.5)
        zc, yc = -0.21, 2.03
        xl = s * (HW + 0.055)
        for e, sg in enumerate((1, -1)):
            up = (0.05 * sg, 1.0, 0.0)
            a = np.array([xl, 1.75, zc - sg * 0.13])
            b = np.array([xl, 2.25, zc + sg * 0.13])
            m.seg(cs, "panoplie_lance_%s%d" % (sd, e), a, b, 0.03, 0.03, "beam", up=up)
            d = (b - a) / np.linalg.norm(b - a)
            m.seg(cs, "panoplie_fer_%s%d" % (sd, e), b - d * 0.03, b + d * 0.10, 0.07, 0.065, "steel", up=up)
        xs = s * (HW + 0.12)
        m.plane_zy(cs, "panoplie_ecu_%s" % sd, zc - 0.15, yc - 0.19, zc + 0.15, yc + 0.19, xs, "cut_shield",
                   flip=(s < 0))
        xa, xb = out(0.10, 0.14)
        m.box(cs, "panoplie_umbo_%s" % sd, xa, yc + 0.03, zc - 0.035, xb, yc + 0.10, zc + 0.035, "iron")
    ustensiles(m, cs, "iron")


def druide(m, cs, opts):
    """Bois vivant : rameaux d'ecorce qui montent sur l'arc du fronton et s'y croisent (feuilles au bout),
    polypores sur les caissons de bas de caisse, champignons sur la galerie, bottes
    d'herbes sous le fronton, jardinieres moussues."""
    # rameaux sur les flancs de l'arc avant (bord interieur engage de 0.02 dans l'arc, hors de l'aplomb de la galerie)
    zc = 2.30
    for s, sd in ((1, "g"), (-1, "d")):
        angs, ws = (31.0, 25.0, 19.0), (0.07, 0.055)
        pts = []
        for k, a in enumerate(angs):
            w = ws[min(k, len(ws) - 1)]
            rr = B.RC + 0.01 + w / 2
            pts.append(np.array([s * rr * math.sin(math.radians(a)), B.YC + rr * math.cos(math.radians(a)), zc]))
        # sections roulees de quelques degres (+/-) : les faces des rameaux, de la brindille et de l'arc ne sont
        # jamais paralleles a moins de 1/64 (sinon le resolveur les epaissit et pousse l'arc)
        for k in range(len(pts) - 1):
            w = ws[k]
            m.seg(cs, "rameau_%s%d" % (sd, k), pts[k], pts[k + 1], w, w, {"all": "bark", "+x": "end", "-x": "end"},
                  up=(0, 1, 0.10 if k % 2 == 0 else -0.10), ext=0.02)
        # brindille qui se dresse, touffe de feuilles au bout
        base = pts[1]
        tip = base + np.array([s * 0.07, 0.20, 0.0])
        m.seg(cs, "brindille_%s" % sd, base, tip, 0.04, 0.04, "bark", up=(0, 1, 0.05), ext=0.01)
        for e, a in enumerate(() if cl.LOD else (30.0, -60.0)):    # brindille retiree du LOD : pas de touffe en l'air
            m.sprite(cs, "rameau_feuilles_%s%d" % (sd, e), (tip[0], tip[1] + 0.06, tip[2]), 0.26, 0.26, cl._ry(a),
                     "cut_leaves")
        for e, a in enumerate((-20.0,) if cl.LOD else (-20.0, 70.0)):
            p = pts[-1]
            m.sprite(cs, "rameau_bout_%s%d" % (sd, e), (p[0], p[1] + 0.08, p[2]), 0.24, 0.24, cl._ry(a), "cut_leaves")
    # polypores (champignons en console) sur les caissons de bas de caisse, engages de 0.025 dans leurs montants
    shelves = []
    for s in (1, -1):
        xo = s * (HW + 0.04)
        shelves += [(xo, 0.60, -0.44, 0.15), (xo, 0.67, -0.30, 0.11), (xo, 0.56, 0.10, 0.13)]
    for k, (xo, y, z, w) in enumerate(shelves):
        s = 1 if xo > 0 else -1
        xa, xb = (xo - 0.02, xo + 0.07) if s > 0 else (xo - 0.07, xo + 0.02)
        m.box(cs, "polypore_%d" % k, xa, y, z - w / 2, xb, y + 0.04, z + w / 2, "champignon")
    # champignons sur la galerie : chapeaux larges dont le dessous est sous le haut des lisses (3.24) ; pieds caches ;
    # hors des rouleaux (z -1.05 .. -0.25), le troisieme entre rouleau et caisse ; les deux de l'avant aux coins, hors
    # de l'aplomb des tonneaux, haut 3.30 (a plus de ROOF_STEP des lisses) : pas de nouvelle boite de collision
    for k, (x, z, r, top) in enumerate(((-0.58, 1.24, 0.06, 3.30), (0.58, 1.24, 0.05, 3.30),
                                         (0.47, -0.15, 0.05, 3.29))):
        y = ROOF_RIDGE + 0.04
        m.box(cs, "champignon_pied_%d" % k, x - 0.02, y, z - 0.02, x + 0.02, 3.24, z + 0.02, "candle")
        m.box(cs, "champignon_chapeau_%d" % k, x - r, 3.22, z - r, x + r, top, z + r, "champignon")
    # bottes d'herbes sous l'arc du fronton (devant le cocher)
    herbes(m, cs, [(-0.42, roof_y(0.42, inner=True) - 0.12, Z_ROOF1 - 0.08),
                   (0.0, roof_y(0.0, inner=True) - 0.13, Z_ROOF1 - 0.09),
                   (0.42, roof_y(0.42, inner=True) - 0.12, Z_ROOF1 - 0.08)])
    jardinieres(m, cs, "cut_flowers", "planks", "dbeam_h", top_mat="moss")


def arcanique(m, cs, opts):
    """Croissant de lune et etoile dores sur l'arc du fronton (tige), runes lumineuses sur les chapeaux de moyeu
    (les caissons bas gardent leurs runes : pas de jardinieres)."""
    y0 = ROOF_RIDGE + 0.02
    zc = Z_ROOF1 - 0.07
    m.box(cs, "astre_socle", -0.06, y0 - 0.02, zc - 0.05, 0.06, y0 + 0.05, zc + 0.05, "gold")
    m.box(cs, "astre_tige", -0.015, y0 + 0.04, zc - 0.015, 0.015, y0 + 0.16, zc + 0.015, "gold")
    cy = y0 + 0.30
    for k in range(6):
        a = math.radians(-115.0 + k * 46.0)
        c = (0.15 * math.cos(a) - 0.03, cy + 0.15 * math.sin(a), zc)
        m.rbox(cs, "astre_croissant_%d" % k, c, (0.075, 0.05 + 0.012 * (2.5 - abs(k - 2.5)), 0.04), "gold",
               cl._rz(math.degrees(a) + 90.0))
    for e, a in enumerate((0.0, 45.0)):
        m.rbox(cs, "astre_etoile_%d" % e, (-0.13, cy, zc + 0.002 * e), (0.075, 0.075, 0.035 + 0.02 * e), "gold",
               cl._rz(a))
    # runes lumineuses sur les chapeaux de moyeu (dans l'os de la roue : elles tournent avec elle)
    for wn, (xw, yh, zh), hl in (("roue_ar_g", (B.XW, B.HUB_R, B.ZR), 0.15),
                                 ("roue_ar_d", (-B.XW, B.HUB_R, B.ZR), 0.15),
                                 ("roue_av_g", (B.XW_F, B.HUB_F, B.ZF), 0.13),
                                 ("roue_av_d", (-B.XW_F, B.HUB_F, B.ZF), 0.13)):
        wb = find_bone(m.root, wn)
        s = 1 if xw > 0 else -1
        xa = xw + s * (hl + 0.03)
        xb = xw + s * (hl + 0.075)
        m.box(wb, "glow_rune_moyeu_%s" % wn[5:], min(xa, xb), yh - 0.05, zh - 0.05, max(xa, xb), yh + 0.05, zh + 0.05,
              "glow_rune")


def ingenieur(m, cs, opts):
    """Conduite de cuivre basse sur le flanc -x (coudes dans la paroi, colliers), vanne a volant, manometre ; outils
    pendus sous l'etal (cle, marteau, lime)."""
    # hauteur choisie entre les faces des caissons bas (1.26 / 1.54) : coudes, colliers et manometre s'engagent dans la
    # paroi sans face parallele a moins de 0.02 ; toute piece qui traverse la conduite en est a 0.02 au moins
    xp, yp = -(HW + 0.12), 1.40
    za, zb = -0.365, 0.78                            # entre le poteau -0.5 et l'avant : jamais au-dessus des roues ;
    # face arriere du coude (demi-cote 0.0554) a 0.02 de celle du caisson (-0.40) et du poteau (-0.44)
    cl.octo(m, cs, "conduite", (xp, yp, za), (xp, yp, zb), 0.04, "copper", "brass")
    # niveau de detail : la conduite (trop fine) y est retiree, ses coudes et colliers aussi
    for k, z in enumerate(() if cl.LOD else (za, zb)):
        cl.octo(m, cs, "conduite_coude%d" % k, (-(HW + 0.18), yp, z), (-(HW - 0.04), yp, z), 0.06, "copper", "copper")
    for k, z in enumerate(() if cl.LOD else (0.33, 0.60)):
        m.box(cs, "conduite_collier_%d" % k, -(HW + 0.18), yp - 0.06, z - 0.025, -(HW - 0.04), yp + 0.06, z + 0.025,
              "iron")
    # vanne a volant (axe x, devant la conduite), entre les poteaux 0.08 et -0.5
    zv = -0.21
    m.box(cs, "vanne_corps", -(HW + 0.20), yp - 0.06, zv - 0.06, -(HW + 0.05), yp + 0.08, zv + 0.06, "brass")
    if not cl.LOD:                                   # tige trop fine pour le LOD : le volant y flotterait
        m.box(cs, "vanne_tige", -(HW + 0.30), yp - 0.015, zv - 0.015, -(HW + 0.18), yp + 0.015, zv + 0.015, "steel")
        m.rbox(cs, "vanne_volant", (-(HW + 0.265), yp, zv), (0.03, 0.13, 0.13), {"all": "iron", "-x": "hub_cap"},
               cl._rx(45.0))
    # manometre sur le corps de la vanne, engage dans la paroi, cadran vers l'exterieur
    m.box(cs, "manometre_d_lunette", -(HW + 0.18), yp + 0.06, zv - 0.085, -(HW - 0.04), 1.60, zv + 0.085, "brass")
    m.box(cs, "manometre_d_cadran", -(HW + 0.22), 1.50, zv - 0.065, -(HW + 0.16), 1.58, zv + 0.065,
          {"all": "brass", "-x": "gauge"})
    # outils pendus sous l'etal (haut engage de 0.02 dans la tablette)
    x = HW + 0.48
    zs = (-0.36, -0.12, 0.12)
    z = zs[0]
    m.box(cs, "cle_manche", x - 0.012, 1.00, z - 0.02, x + 0.012, 1.32, z + 0.02, "steel")
    m.box(cs, "cle_machoire", x - 0.032, 0.94, z - 0.06, x + 0.032, 1.02, z + 0.06, "steel")
    z = zs[1]
    m.box(cs, "marteau_manche", x - 0.014, 1.02, z - 0.014, x + 0.014, 1.32, z + 0.014, "beam_v")
    m.box(cs, "marteau_tete", x - 0.035, 0.96, z - 0.08, x + 0.035, 1.04, z + 0.08, "iron")
    z = zs[2]
    m.box(cs, "lime", x - 0.01, 0.98, z - 0.022, x + 0.01, 1.32, z + 0.022, "steel")


THEMES = {"royale": royale, "guerrier": guerrier, "druide": druide, "arcanique": arcanique, "ingenieur": ingenieur}


def theme(m, cs, opts):
    fn = THEMES.get(m.tid)
    if fn is not None:
        fn(m, cs, opts)
