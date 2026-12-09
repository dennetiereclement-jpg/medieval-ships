"""Decor commun des caravanes 1 a 5 (1.42.0, equipe C) : galerie de toit et bagages (os bagage_*), etal lateral
garni, lambrequins, lianes, cristaux (os cristal_*), fioles, engrenages (os engrenage_x_* / _z_), piston, cheminee,
tuyaux de cuivre. Chaque generateur compose ces briques dans sa fonction decor(m, cs, opts).

Regle de conception (audit a zero defaut) : deux faces paralleles qui se recouvrent sont a 0.02 bloc au moins l'une de
l'autre (ou se penetrent de 0.02 au moins) ; les objets poses s'enfoncent de 0.02 dans leur support (pas de jour).
"""
import math
import re

import numpy as np

import caravane_base as B
from caravane_base import HW, Y_EAVE, Y_FLOOR, ROOF_EX, ROOF_EY, ROOF_RIDGE, Z_ROOF0, Z_ROOF1, roof_y

cl = B.cl

GAL_Y = ROOF_RIDGE + 0.06   # dessus du plancher de la galerie, pose sur le faite de la toile
GAL_SEAT = GAL_Y - 0.02     # dessous des bagages (enfonces de 0.02)
GAL_HW = 0.70               # demi-largeur de la galerie (axe des lisses basses)


# ---------------------------------------------------------------- galerie de toit et bagages
def galerie(m, cs, z0=-1.95, z1=0.75, hw=GAL_HW, floor_margin=0.06):
    """Galerie basse posee sur le faite : plancher de lattes sur la toile, deux lisses basses couchees sur la toile
    (rebord de 0.06), jupes avant / arriere en escalier qui suivent l'arc (pas de jour sous le plancher) ; floor_margin = retrait du plancher sous les lisses."""
    fm = floor_margin
    m.box(cs, "galerie_plancher", -hw + fm, ROOF_RIDGE - 0.02, z0 + 0.03, hw - fm, GAL_Y, z1 - 0.03,
          {"all": "planks", "+x": "beam_h", "-x": "beam_h"})
    for s in (1, -1):
        x = s * hw
        m.box(cs, "galerie_lisse_%d" % (s > 0), x - 0.04, roof_y(hw + 0.04) - 0.03, z0 - 0.22, x + 0.04, GAL_Y + 0.06,
              z1 - 0.02,
              {"all": "beam_h", "+z": "end", "-z": "end"})
    xs = tuple(0.12 * i for i in range(int((hw - 0.05) / 0.12) + 1)) + (hw - 0.02,)
    if cl.LOD:
        xs = (0.0, hw - 0.02)               # niveau de detail (1.45.0) : jupe d'une piece (le bas, sous la toile, est cache)
    for e, (za, zb) in enumerate(((z1 - 0.08, z1 - 0.05), (z0 + 0.05, z0 + 0.08))):
        for s in (1, -1):
            for i in range(len(xs) - 1):
                if s < 0 and i == 0:
                    continue
                a, b = xs[i], xs[i + 1]
                xa, xb = (-b, b) if i == 0 else ((a, b) if s > 0 else (-b, -a))
                m.box(cs, "galerie_jupe_%d%d%d" % (e, s > 0, i), xa, roof_y(b) - 0.03, za, xb, ROOF_RIDGE, zb,
                      {"all": "dbeam_h", "+y": "end"})
    m.info["luggage"] = [0.0, GAL_Y + 0.25, (z0 + z1) / 2]
    m.info["galerie"] = (hw - fm, z0 + 0.03, z1 - 0.03)     # plancher (demi-largeur, z0, z1) : boite de collision
    return GAL_Y


def bag(m, cs, k, pivot):
    return m.bone("bagage_%d" % k, cs, pivot=pivot)


def rouleaux(m, cs, k, z0, z1, xs, r, mat="roll", y=GAL_SEAT, strap="leather"):
    """Rouleaux couches dans l'axe z (os bagage_k)."""
    b = bag(m, cs, k, (0.0, y, (z0 + z1) / 2))
    yc = y + r * math.cos(math.pi / 8) + 0.0
    for e, x in enumerate(xs):
        cl.roll(m, b, "rouleau_%d%d" % (k, e), (x, yc, z0), (x, yc, z1), r, mat=mat, strap=strap)
    return b, yc + r


def rouleau_x(m, cs, k, z, x0, x1, r, y, mat="roll", strap="leather"):
    """Rouleau couche en travers (axe x), pose a la hauteur y (os bagage_k)."""
    b = bag(m, cs, k, ((x0 + x1) / 2, y, z))
    yc = y + r * math.cos(math.pi / 8)
    cl.roll(m, b, "rouleau_%d" % k, (x0, yc, z), (x1, yc, z), r, mat=mat, strap=strap)
    return b, yc + r


def tonneau(m, b, name, x, z, r, h, y0=ROOF_RIDGE - 0.07, mat="planks_v", hoop="iron"):
    """Tonneau debout (prisme octogonal, douves verticales) cercle de deux frettes de fer. Le pied descend sous le
    plancher de la galerie (y0 < dessous du plancher) : aucun fond n'est coplanaire au plancher."""
    cl.octo(m, b, name, (x, y0, z), (x, y0 + h, z), r, mat, "end")
    for k, t in enumerate((0.42, 0.82)):
        yc = y0 + h * t
        cl.octo(m, b, "%s_frette%d" % (name, k), (x, yc - 0.05, z), (x, yc + 0.05, z), r + 0.025, hoop, hoop)
    return y0 + h


def on_slope(x, r, sink=0.03):
    """Centre (x, y) d'un objet de demi-hauteur r couche sur la pente de la toile a l'abscisse x (enfonce de sink),
    et angle de la pente (degres)."""
    y = roof_y(x)
    n = np.array([x, y - B.YC]) / B.RC
    c = np.array([x, y]) + n * (r - sink)
    return float(c[0]), float(c[1]), math.degrees(math.atan2(n[0], n[1]))


def pile(m, cs, band="dbeam_v", roll="roll", strap="leather", barrel="planks_v", sack="canvas", carpet=None,
         bales=("canvas", "cloth"), ropes=((-0.28, 0.28), (-0.28, 0.28))):
    """Pile de bagages basse et dense posee sur la galerie du faite (z -2.0 .. 1.62) : caisse + ballot de toile
    arrimes a l'arriere (bagage_0), deux couvertures roulees et un sac (bagage_1), caisse + ballot arrimes a l'avant
    (bagage_3), deux tonneaux (bagage_4), couverture roulee en travers en tete (bagage_5) ; tapis roule couche sur la
    pente +x et sac sur la pente -x, qui debordent de la galerie (bagage_2, bagage_6) ; lanterne de galerie a l'avant.
    1.44.0 : plus aucune malle ni aucun coffre (caisses sans couvercle ni serrure, ballots, rouleaux, sacs, tonneaux) ;
    ropes : cordes des ballots arriere et avant (fractions de leur longueur, () : sans corde).
    Renvoie les dessus utiles (fleurs, cristaux)."""
    tops = {}
    # arriere
    z0 = -1.50
    b0 = bag(m, cs, 0, (0.0, GAL_SEAT, z0))
    s0 = (1.20, 0.30, 0.70)
    cl.chest(m, b0, "caisse_0", (0.0, GAL_SEAT, z0), s0, mat="planks", band=band, lid=False, lock=False)
    s0h = (0.94, 0.24, 0.52)
    yt = cl.bale(m, b0, "ballot_0", (0.0, GAL_SEAT + s0[1], z0), s0h, mat=bales[0], ropes=ropes[0])
    tops["arriere"] = (b0, yt, z0, s0h)
    # milieu : deux couvertures roulees et un sac noue dans leur creux
    b1, _ = rouleaux(m, cs, 1, -1.05, -0.25, (-0.33, 0.33), 0.17, mat=roll, strap=strap)
    R = cl._ry(25.0) @ cl._rx(5.0)
    yc = GAL_SEAT + 0.34
    m.rbox(b1, "sac_1", (0.0, yc, -0.37), (0.46, 0.28, 0.32), sack, R)
    m.rbox(b1, "sac_1_col", (0.0, yc + 0.15, -0.37), (0.15, 0.11, 0.15), sack, R)
    m.rbox(b1, "sac_1_lien", (0.0, yc + 0.14, -0.37), (0.21, 0.04, 0.21), "rope_h", R)
    # avant
    z3 = 0.30
    b3 = bag(m, cs, 3, (0.0, GAL_SEAT, z3))
    s3 = (1.20, 0.30, 0.62)
    cl.chest(m, b3, "caisse_3", (0.0, GAL_SEAT, z3), s3, mat="planks", band=band, lid=False, lock=False)
    s3h = (0.86, 0.24, 0.46)
    yt = cl.bale(m, b3, "ballot_3", (0.0, GAL_SEAT + s3[1], z3), s3h, mat=bales[1], ropes=ropes[1])
    tops["avant"] = (b3, yt, z3, s3h)
    # tonneaux
    b4 = bag(m, cs, 4, (0.0, GAL_SEAT, 0.88))
    yt = 0.0
    for e, x in enumerate((-0.38, 0.38)):
        yt = tonneau(m, b4, "tonneau_%d" % e, x, 0.88, 0.18, 0.55, mat=barrel)
    tops["tonneaux"] = (b4, yt, 0.88, (-0.38, 0.38))
    # couverture roulee en travers, en tete
    rouleau_x(m, cs, 5, 1.40, -0.46, 0.46, 0.13, GAL_SEAT, mat=carpet or roll, strap=strap)
    # tapis roule couche sur la pente +x (deborde de la galerie)
    r = 0.13
    xc, yc, _a = on_slope(0.93, r * math.cos(math.pi / 8))
    b2 = bag(m, cs, 2, (xc, yc, -0.7))
    cl.roll(m, b2, "tapis_2", (xc, yc, -1.25), (xc, yc, -0.15), r, mat=carpet or roll, strap=strap,
            straps=(0.18, 0.82))
    # sac couche sur la pente -x, col noue vers l'avant
    xs_, ys_, a = on_slope(-0.85, 0.12)
    R = cl._rz(29.75)
    b6 = bag(m, cs, 6, (xs_, ys_, -1.0))
    m.rbox(b6, "sac_6", (xs_, ys_, -1.0), (0.36, 0.24, 0.52), sack, R)
    m.rbox(b6, "sac_6_col", (xs_, ys_, -0.70), (0.14, 0.12, 0.14), sack, R)
    m.rbox(b6, "sac_6_lien", (xs_, ys_, -0.70), (0.18, 0.16, 0.04), "rope_h", R)
    # lanterne de galerie : col de fer a l'angle avant de la galerie, potence a volutes vers l'exterieur ; la
    # lanterne pend au-dessus de la rive du toit
    zl = 1.52
    xc = GAL_HW + 0.03
    m.box(cs, "galerie_col_lanterne", xc - 0.03, roof_y(xc + 0.03) - 0.03, zl - 0.03, xc + 0.03, GAL_Y + 0.43,
          zl + 0.03, "iron")
    hook = cl.potence(m, cs, "potence_galerie", (xc + 0.03, GAL_Y + 0.36, zl), "x", 1, 0.60, drop=0.2)
    cl.hang_lantern(m, cs, "lanterne_galerie", hook, size=0.45)
    m.info["luggage"] = [0.0, GAL_Y + 0.25, -0.3]
    return tops


# ---------------------------------------------------------------- etal lateral garni
def etal(m, cs, opts, roll_mat=None, bale_mat="canvas"):
    """Etal sous la fenetre du flanc +x (tablette sur consoles), ballot de toile arrime pose dessus (1.44.0 : a la
    place du coffre), couverture roulee sur le ballot. Renvoie (y du dessus de la tablette, z0, z1, z du ballot,
    y du dessus du ballot)."""
    z0, z1 = opts.get("ledge_z", (-0.5, 0.3))
    y = 1.36
    m.box(cs, "tablette_g", HW - 0.04, y - 0.06, z0, HW + 0.52, y, z1, {"all": "planks", "+z": "beam_h", "-z": "beam_h"})
    for k, z in enumerate((z0 + 0.16, z1 - 0.08)):
        m.seg(cs, "console_g%d" % k, (HW + 0.02, y - 0.32, z), (HW + 0.4, y - 0.06, z), 0.05, 0.05, "beam", up=(0, 0, 1))
    zc = opts.get("ledge_chest_z", -0.14)
    ylid = cl.bale(m, cs, "ballot_etal", (1.31, y, zc), (0.26, 0.22, 0.46), mat=bale_mat, sink=0.02)
    if roll_mat:
        # couverture roulee couchee dans le long du ballot, enfoncee de 0.06 (sous ses cordes, qu'elle couvre) ; sans
        # sangles, plus courte que le bombe : aucune face parallele a moins de 0.02 de celles du ballot
        r = 0.085
        yc = ylid - 0.06 + r * math.cos(math.pi / 8)
        cl.roll(m, cs, "couverture_etal", (1.31, yc, zc - 0.18), (1.31, yc, zc + 0.18), r, mat=roll_mat, straps=())
    return y, z0, z1, zc, ylid


# ---------------------------------------------------------------- tissus
def lambrequins(m, cs, opts):
    """Lambrequins (draperies festonnees) sous les rives du toit, flancs (os tissu_lambrequin_g / _d)."""
    za, zb = opts.get("valance_z", (Z_ROOF0 + 0.1, Z_ROOF1 - 0.26))
    for s, sd in ((1, "g"), (-1, "d")):
        x = s * opts.get("valance_x", ROOF_EX + 0.025)
        b = m.bone("tissu_lambrequin_%s" % sd, cs, pivot=(x, ROOF_EY - 0.02, (za + zb) / 2))
        L = zb - za
        # pend sous l'ourlet festonne (visible de profil, couvre le haut des fenetres comme sur les references)
        m.plane_zy(b, "lambrequin_%s" % sd, za, ROOF_EY - 0.38, zb, ROOF_EY - 0.06, x, "cut_valance",
                   sub=(0, 0, L * 16 / 64, 1), flip=(s < 0))
    if opts.get("valance_front", True):
        # lambrequin du fronton : sous l'arc avant, entre les lanternes
        z = Z_ROOF1 - 0.05
        b = m.bone("tissu_lambrequin_av", cs, pivot=(0.0, ROOF_EY - 0.02, z))
        m.plane_xy(b, "lambrequin_av", -0.9, ROOF_EY - 0.33, 0.9, ROOF_EY - 0.02, z, "cut_valance",
                   sub=(0, 0, 1.8 * 16 / 64, 1))


def lianes(m, cs, opts):
    """Lianes pendantes (plans decoupes) : devant l'arc du fronton et le long des rives (os tissu_liane_*)."""
    out = []
    for k, (x, L) in enumerate(opts.get("vines_front", ((-0.78, 0.9), (-0.32, 0.6), (0.42, 0.8), (0.86, 1.0)))):
        y1 = roof_y(x) - 0.065
        z = Z_ROOF1 + 0.13 + 0.025 * (k % 2)
        b = m.bone("tissu_liane_av%d" % k, cs, pivot=(x, y1, z))
        m.plane_xy(b, "liane_av%d" % k, x - 0.1, y1 - L, x + 0.1, y1, z, "cut_vine", sub=(0, 0, 1, L / 1.5),
                   flip=(k % 2 == 1))
        out.append(b)
    for s, sd in ((1, "g"), (-1, "d")):
        x = s * (ROOF_EX + 0.1)
        for k, (zc, L) in enumerate(opts.get("vines_side", ((1.85, 0.75), (0.95, 0.55), (-0.2, 0.7), (-1.85, 0.6)))):
            b = m.bone("tissu_liane_%s%d" % (sd, k), cs, pivot=(x, ROOF_EY, zc))
            m.plane_zy(b, "liane_%s%d" % (sd, k), zc - 0.1, ROOF_EY - L, zc + 0.1, ROOF_EY + 0.03, x, "cut_vine",
                       sub=(0, 0, 1, (L + 0.03) / 1.5), flip=(s < 0))
            out.append(b)
    return out


def touffes(m, cs, pts, mat="cut_leaves", size=0.34, prefix="feuilles"):
    """Touffes de feuillage / fleurs : deux plans croises (decoupes) par touffe (un seul dans le niveau de detail)."""
    for k, (x, y, z) in enumerate(pts):
        for e, a in enumerate((45.0,) if cl.LOD else (45.0, -45.0)):
            R = cl._ry(a + 7 * k)
            m.sprite(cs, "%s_%d%d" % (prefix, k, e), (x, y + size / 2, z), size, size, R, mat)


def mousse(m, cs, boxes):
    """Plaques de mousse (boites texture mousse) posees sur des appuis : (x0, y0, z0, x1, y1, z1)."""
    for k, bx in enumerate(boxes):
        m.box(cs, "mousse_%d" % k, *bx, "moss")


# ---------------------------------------------------------------- magie
def cristaux(m, cs, k, base, specs, mat="glow_crystal"):
    """Grappe de cristaux lumineux (os cristal_k, pivot = pied de la grappe) : specs = [(dx, dz, h, w, tilt_x, tilt_z)]."""
    b = m.bone("cristal_%d" % k, cs, pivot=base)
    bx, by, bz = base
    for e, (dx, dz, h, w, tx, tz) in enumerate(specs):
        R = cl._rz(tz) @ cl._rx(tx)
        up = R @ np.array([0, 1.0, 0])
        c = np.array([bx + dx, by, bz + dz]) + up * (h / 2 - 0.03)
        m.rbox(b, "glow_cristal_%d_%d" % (k, e), c, (w, h, w), mat, R @ cl._ry(45.0 + 17 * e))
        tip = c + up * (h / 2 + w * 0.35 - 0.03)          # pointe enfoncee de 0.03 dans le fut
        m.rbox(b, "glow_cristal_%d_%dp" % (k, e), tip, (w * 0.5, w * 0.7, w * 0.5), mat, R @ cl._ry(45.0 + 17 * e))
    return b


def fioles(m, cs, y, pts):
    """Fioles lumineuses posees (verre glow + bouchon de liege) : pts = [(x, z, couleur, h)]."""
    for k, (x, z, col, h) in enumerate(pts):
        m.box(cs, "glow_fiole_%d" % k, x - 0.045, y - 0.02, z - 0.045, x + 0.045, y + h, z + 0.045, "glow_vial_" + col)
        m.box(cs, "fiole_col_%d" % k, x - 0.02, y + h - 0.02, z - 0.02, x + 0.02, y + h + 0.05, z + 0.02, "glass")
        m.box(cs, "fiole_bouchon_%d" % k, x - 0.044, y + h + 0.03, z - 0.044, x + 0.044, y + h + 0.075, z + 0.044, "cork")


# ---------------------------------------------------------------- mecanique
def engrenage(m, parent, name, c, axis, r, th, teeth=8, mat="brass", phase=0.0):
    """Engrenage (os name = engrenage_<axe>_k, pivot = axe) : disque octogonal (deux carres a 45 deg), dents,
    moyeu. axis = 'x' ou 'z'."""
    b = m.bone(name, parent, pivot=c)
    c = np.asarray(c, float)
    # size(tangentiel, radial, epaisseur) -> dimensions locales de la boite avant rotation autour de l'axe
    if axis == "x":
        rot = cl._rx
        size = lambda t, rad, e: (e, rad, t)  # noqa: E731
    else:
        rot = cl._rz
        size = lambda t, rad, e: (t, rad, e)  # noqa: E731
    s = 2 * r * math.cos(math.pi / 8)
    m.rbox(b, name + "_disque0", c, size(s, s, th), mat, rot(phase))
    m.rbox(b, name + "_disque1", c, size(s, s, th - 0.04), mat, rot(phase + 45.0))
    for k in range(teeth):
        a = phase + 22.5 + k * 360.0 / teeth
        R = rot(a)
        d = R @ np.array([0, 1.0, 0])
        m.rbox(b, "%s_dent%d" % (name, k), c + d * (r + 0.02), size(0.09, 0.12, th - 0.08), mat, R)
    m.rbox(b, name + "_moyeu", c, size(r * 0.5, r * 0.5, th + 0.06), "iron", rot(phase))
    return b


def octo_tube(m, bone, name, a, b, r, mat="copper", ends="copper", **kw):
    return cl.octo(m, bone, name, a, b, r, mat, ends, **kw)


# ---------------------------------------------------------------- pieces rapportees (objets vanilla / des mods)
def plancher_porche(m, cs, s, item, fallback, size, z=1.74, top=None, block=True):
    """Objet pose sur le plancher du porche, a cote de la banquette du conducteur (cote s) ; top = (item, repli,
    taille) d'un second objet pose dessus (son support est le premier, toujours present grace au repli)."""
    x = s * (0.835 - size / 2)
    cl.attach(m, "caisse", item, (x, B.Y_FLOOR - 0.005, z), size, fallback=fallback, block=block)
    if top:
        it, fb, sz = top[:3]
        cl.attach(m, "caisse", it, (x, B.Y_FLOOR - 0.005 + size - 0.005, z), sz, fallback=fb,
                  block=top[3] if len(top) > 3 else True, support=False)


def sur_pente(m, cs, item, fallback, x, z, size, sink=0.012, bone="caisse", rot_y=0.0):
    """Objet couche sur la pente de la toile a l'abscisse x (centre du dessous), incline comme elle."""
    y = roof_y(abs(x))
    nx, ny = x / B.RC, (y - B.YC) / B.RC
    pos = (x - nx * sink, y - ny * sink, z)
    rz = math.degrees(math.atan2(-nx, ny))
    return cl.attach(m, bone, item, pos, size, fallback=fallback, rot=(0.0, rot_y, rz))


# ---------------------------------------------------------------- descripteur et export
def attachments_json(m):
    """Champ "attachments" (avenant B, section 4 ; contrat de docs/CARAVANES.md, equipe B) : pos en pixels du
    .bbmodel (meme repere que ses elements : x et z opposes au repere de construction, 16 px = 1 bloc final) = CENTRE
    DU DESSOUS du bloc (pixel 8, 0, 8 du modele de bloc), ou, pour une piece pendue (hang), le CROCHET (dans l'anneau
    de fer de l'os lanterne_*, qui balance autour de son pivot) avec "chain" = longueur de chaine vanilla en pixels du
    crochet au haut du bloc ; rot en degres dans ce repere (le moteur applique Z, puis Y, puis X) ; scale = arete du
    bloc en blocs finaux. Lanterne du modele (arcanique) : "minecraft:air" (rien n'est dessine) et halo seul (light)
    au centre de la flamme, scale = rayon du halo."""
    K = 16.0 * m.scale
    out = []
    for a in m.info.get("attachments", []):
        x, y, z = a["pos"]
        rx, ry, rz = a["rot"]
        chain = None
        if a["hang"] and a.get("hook") is not None:
            chain = round((a["hook"][1] - (y + a["size"])) * K, 3)
            x, y, z = a["hook"]
        d = {"bone": a["bone"], "item": a["item"] or "minecraft:air", "fallback": a["fallback"], "block": a["block"],
             "pos": [round(-x * K, 3) + 0.0, round(y * K, 3) + 0.0, round(-z * K, 3) + 0.0],
             "rot": [round(-rx, 3) + 0.0, round(ry, 3) + 0.0, round(-rz, 3) + 0.0],
             "scale": round(a["size"] * m.scale, 4), "light": a["light"] or "aucune", "hang": bool(a["hang"])}
        if chain is not None:
            d["chain"] = chain
        if a.get("state"):
            d["state"] = a["state"]
        if a.get("interior"):
            d["interior"] = True        # 1.45.0 : piece de l'amenagement (pas dessinee camera dehors, porte fermee)
        out.append(d)
    return out


def lanterns_anchor(m):
    """Ancre sonore des lanternes : milieu de la paire avant (flammes), a defaut l'ancienne position."""
    front = [p for p in m.info.get("lights", []) if p[2] > 2.0 and abs(p[0]) > 0.8]
    if not front:
        return [0.0, ROOF_EY - 0.45, 2.3]
    return [0.0, round(sum(p[1] for p in front) / len(front), 3), round(sum(p[2] for p in front) / len(front), 3)]


# ---------------------------------------------------------------- boites de collision (1.44.0)
# La caisse est solide en 1.44 (on marche sur le toit avec les "boxes" du descripteur) : les boites collent a la
# geometrie visible, ni plus hautes ni plus larges qu'elle (a 5 cm pres). Repere FINAL (blocs). Le toit est un arc :
# tranches de ROOF_STEP ; les objets du toit (bagages, pieces rapportees solides, cheminee, cristaux) : carte des
# hauteurs au pas ROOF_CELL regroupee en rectangles de meme hauteur (a ROOF_STEP pres) ; pas de boite de moins de
# ROOF_MIN_SIDE de cote (tiges, cols, lisses), ni pour les plans decoupes, lanternes, chaines, cordes, paratonnerres,
# grappes d'amethyste rapportees et pointes des cristaux.
ROOF_STEP = 0.06
ROOF_CELL = 0.1
ROOF_MIN_SIDE = 0.2
ROOF_MIN_AREA = 0.05        # ni de boite d'un carre de 20 cm (col de sac, pointe de cristal)
SOFT_ATTACHMENTS = ("cobweb", "candle", "vines", "lantern", "chain", "lightning_rod", "rope", "torch", "roots",
                    "spore_blossom", "bunting", "amethyst")


def _elem_obbs(model):
    """Boite orientee de chaque element du .bbmodel (repere final, blocs) : [(nom, os, centre, axes (colonnes),
    demi-cotes)] ; les plans (une cote nulle) sont ignores."""
    pv = cl.DA.pv
    elements = {e["uuid"]: e for e in model["elements"]}
    out = []

    def tf(p, chain, e):
        o = np.array(e.get("origin", [0, 0, 0]), float)
        p = pv.rot_zyx(e.get("rotation", [0, 0, 0])) @ (p - o) + o
        for g in chain:
            og = np.array(g["origin"], float)
            p = pv.rot_zyx(np.array(g.get("rotation", [0, 0, 0]), float)) @ (p - og) + og
        return np.array([-p[0] / 16, p[1] / 16, -p[2] / 16])

    def walk(g, chain):
        chain = [g] + chain
        for ch in g["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
                continue
            e = elements[ch]
            f, t = np.array(e["from"], float), np.array(e["to"], float)
            if np.min(np.abs(t - f)) < 1e-6:
                continue
            p0 = tf(f, chain, e)
            ed = [tf(f + np.eye(3)[k] * (t - f)[k], chain, e) - p0 for k in range(3)]
            h = np.array([np.linalg.norm(v) for v in ed]) / 2
            A = np.stack([v / (2 * hk) for v, hk in zip(ed, h)], 1)
            out.append((e["name"], [x["name"] for x in chain], p0 + sum(ed) / 2, A, h))
    for g in model["outliner"]:
        walk(g, [])
    return out


def _att_obbs(m):
    """Boites approchees des pieces rapportees solides (forme d'apercu de caravlib.att_boxes), repere final."""
    S = B.S
    out = []
    for a in m.info.get("attachments", []):
        it = (a["item"] or a["fallback"] or "")
        n = it.split(":")[-1]
        if not it or a["hang"] or any(k in n for k in SOFT_ATTACHMENTS):
            continue
        shape = cl.att_boxes(it, a.get("state"))
        lo = np.min([np.array(s[0], float) for s in shape], 0)
        hi = np.max([np.array(s[1], float) for s in shape], 0)
        if not a["block"]:
            lo, hi = np.array([4.0, 0.0, 4.0]), np.array([12.0, 8.0, 12.0])
        sz = a["size"]
        q0 = np.array([(lo[0] - 8) / 16, lo[1] / 16, (lo[2] - 8) / 16]) * sz
        q1 = np.array([(hi[0] - 8) / 16, hi[1] / 16, (hi[2] - 8) / 16]) * sz
        rx, ry, rz = a["rot"]
        Rm = cl._rz(rz) @ cl._ry(ry) @ cl._rx(rx)
        c = (np.array(a["pos"], float) + Rm @ ((q0 + q1) / 2)) * S
        out.append(("piece_" + n, [a["bone"]], c, Rm, np.abs(q1 - q0) / 2 * S))
    return out


def roof_y_final(x):
    """Dessus de la toile (repere final) a l'abscisse x (repere final)."""
    S = B.S
    xx = min(abs(x) / S, B.RC)
    return S * (B.YC + math.sqrt(B.RC ** 2 - xx ** 2))


def roof_object_boxes(m, model):
    """Boites des objets poses sur le toit (au moins 15 cm au-dessus de la toile, au-dessus de la rive) : carte des
    hauteurs (haut exact de chaque boite orientee sur la verticale de la case) au pas ROOF_CELL, puis, du plus haut au
    plus bas, le plus grand rectangle de cases dont le haut est a ROOF_STEP pres du sien : une boite au sommet du
    rectangle (jamais plus haute que ce qu'elle couvre, a ROOF_STEP pres)."""
    S = B.S
    XR, YE = B.ROOF_EX * S, B.ROOF_EY * S
    cell = ROOF_CELL
    zr0, zr1 = B.Z_ROOF0 * S, B.Z_ROOF1 * S
    # pointes des cristaux (on ne se tient pas sur une pointe) : seuls leurs futs comptent
    found = [o for o in _elem_obbs(model) if not o[0].startswith("cut_") and not o[1][0].startswith("lanterne")
             and not (o[0].startswith("glow_cristal") and o[0].endswith("p"))]
    found += _att_obbs(m)
    xs = np.arange(-XR + cell / 2, XR, cell)
    zs = np.arange(zr0 + cell / 2, zr1, cell)
    top = np.full((len(xs), len(zs)), -np.inf)
    bot = np.full((len(xs), len(zs)), np.inf)
    for _name, _chain, c, A, h in found:
        P = np.array([c + A @ (h * np.array([sx, sy, sz])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
        lo, hi = P.min(0), P.max(0)
        near = 0.0 if lo[0] < 0.0 < hi[0] else min(abs(lo[0]), abs(hi[0]))
        if near > XR or hi[0] > XR + 0.05 or lo[0] < -XR - 0.05 or hi[2] < zr0 or lo[2] > zr1:
            continue
        if hi[1] <= roof_y_final(near) + 0.15 or lo[1] <= YE - 0.1:
            continue
        mi = np.nonzero((xs >= lo[0]) & (xs <= hi[0]))[0]
        mj = np.nonzero((zs >= lo[2]) & (zs <= hi[2]))[0]
        if not len(mi) or not len(mj):
            continue
        gx, gz = np.meshgrid(xs[mi], zs[mj], indexing="ij")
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
                i0, grown = i0 - 1, True
            if i1 < len(xs) - 1 and ok[i1 + 1, j0:j1 + 1].all():
                i1, grown = i1 + 1, True
            if j0 > 0 and ok[i0:i1 + 1, j0 - 1].all():
                j0, grown = j0 - 1, True
            if j1 < len(zs) - 1 and ok[i0:i1 + 1, j1 + 1].all():
                j1, grown = j1 + 1, True
        rect = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        done[rect] |= top[rect] <= T + 1e-9
        if (min(i1 - i0 + 1, j1 - j0 + 1) * cell < ROOF_MIN_SIDE - 1e-9
                or (i1 - i0 + 1) * (j1 - j0 + 1) * cell * cell < ROOF_MIN_AREA):
            continue
        out.append([xs[i0] - cell / 2, float(bot[rect].min()), zs[j0] - cell / 2, xs[i1] + cell / 2, float(T),
                    zs[j1] + cell / 2])
    # une boite entierement contenue dans la reunion des plus hautes (en plan, et leur bas sous le sien) est inutile
    out.sort(key=lambda b: -b[4])
    minbot = np.full(top.shape, np.inf)
    keep = []
    for b in out:
        ci = slice(int(round((b[0] - xs[0] + cell / 2) / cell)), int(round((b[3] - xs[0] + cell / 2) / cell)))
        cj = slice(int(round((b[2] - zs[0] + cell / 2) / cell)), int(round((b[5] - zs[0] + cell / 2) / cell)))
        if (minbot[ci, cj] <= b[1] + 1e-9).all():
            continue
        minbot[ci, cj] = np.minimum(minbot[ci, cj], b[1])
        keep.append(b)
    return keep


def collision_boxes(m, model):
    """1.44.0 : boites de collision collees a la geometrie, repere final : dessous de caisse et plancher du porche
    (jusqu'aux caissons de bas de caisse), roues (boite inscrite dans le haut de chaque paire, jusqu'a la jante, moyeux
    exclus), parois (poteaux et moulures, jusque sous la rive ; le porche reste ouvert), bord de la rive, tranches de
    l'arc du toit, plancher de la galerie, objets du toit."""
    S = B.S
    YF = B.Y_FLOOR * S
    YE = B.ROOF_EY * S
    zr0, zr1 = B.Z_ROOF0 * S, B.Z_ROOF1 * S
    xu = (B.HW + 0.04) * S                                       # caissons de bas de caisse
    xb = (B.HW + 0.05) * S                                       # poteaux, cadres et moulures des parois
    boxes = [[-xu, 0.0, (B.Z_REAR - 0.075) * S, xu, YF, (B.Z_PORCH + 0.05) * S]]
    for xw, hub, zw in ((B.XW, B.HUB_R, B.ZR), (B.XW_F, B.HUB_F, B.ZF)):
        xt, R = (xw + 0.105) * S, hub * S                        # jante : demi-epaisseur 0.105 ; rayon = moyeu
        boxes.append([-xt, 0.0, zw * S - 0.8 * R, xt, min(YF, hub * S + 0.6 * R), zw * S + 0.8 * R])
    boxes.append([-xb, YF, (B.Z_REAR - 0.05) * S, xb, YE - 0.07, (B.Z_FRONT + 0.05) * S])
    boxes.append([-B.ROOF_EX * S, YE - 0.07, zr0, B.ROOF_EX * S, YE, zr1])
    y, yr = YE, B.ROOF_RIDGE * S
    while y < yr - 0.015:
        y1 = min(y + ROOF_STEP, yr - 0.01)
        x1 = S * math.sqrt(max(0.0, B.RC ** 2 - (y1 / S - B.YC) ** 2))
        boxes.append([-x1, y, zr0, x1, y1, zr1])
        y = y1
    if m.info.get("galerie"):
        hw, z0, z1 = m.info["galerie"]
        boxes.append([-hw * S, yr - 0.03, z0 * S, hw * S, GAL_Y * S, z1 * S])
    boxes += roof_object_boxes(m, model)
    return [[round(float(v), 3) + 0.0 for v in b] for b in boxes]


def descriptor(m, model, profile, particles, anchors=None):
    """Descripteur caravanes/caravane_<id>.json au format du brief (section 6)."""
    fs = cl.DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    r3 = lambda v: [round(float(x), 3) for x in v]  # noqa: E731
    S = B.S
    sc = lambda v: [float(x) * S for x in v]  # noqa: E731  (repere de construction -> repere final)
    seats = [m.info["seat0"]] + list(m.info["seats_in"])
    head = B.HORSE[2] + 1.95                        # bout du nez du cheval au repos (repere final)
    top = float(hi[1])                              # model est deja a l'echelle finale
    sa = {"wheels_front": [0.0, B.HUB_F, B.ZF], "wheels_rear": [0.0, B.HUB_R, B.ZR], "axle": [0.0, 0.62, -0.25],
          "body": [0.0, 1.9, -0.3], "roof": [0.0, ROOF_RIDGE - 0.1, -0.3], "lanterns": lanterns_anchor(m),
          "luggage": m.info.get("luggage", [0.0, ROOF_RIDGE + 0.3, -0.6]), "fabric": [ROOF_EX, ROOF_EY - 0.2, -0.3]}
    sa.update(anchors or {})
    sa = {k: sc(v) for k, v in sa.items()}
    sa.update({"horse": [0.0, 1.6, B.HORSE[2]], "hooves": [0.0, 0.1, B.HORSE[2]]})
    out = {
        "seats": [{"pos": r3(sc(s["pos"])), "yaw": s["yaw"]} for s in seats],
        "hitch": r3(sc(m.info["hitch"])),
        "shaft_length": round(m.info["shaft_length"] * S, 3),
        "horse_offset": r3(B.HORSE),
        "reins": r3(sc(m.info["reins"])),
        "wheels": {k: round(float(v) * S, 3) for k, v in m.info["wheels"].items()},
        "boxes": collision_boxes(m, model),
        "dimensions": r3((head - lo[2], hi[0] - lo[0], top)),
        "camera_focus": r3(sc((0.0, 1.95, 0.4))),
        "sound_anchors": {k: r3(v) for k, v in sa.items()},
        "lights": [r3(sc(p)) for p in m.info.get("lights", [])],
        "attachments": attachments_json(m),
        "particles": [{"pos": r3(sc(p["pos"])), "kind": p["kind"], "rate": p["rate"]} for p in particles],
        "sound_profile": profile,
        "theme": m.tid,
        # 1.47.0 (equipe C) : les tissus que le proprietaire teint (bache, rideaux, tentures ; docs/CARAVANES.md)
        "dyeable": (["toile_*", "tissu_g", "tissu_d", "*rideau*", "!tringle*"] if m.tid == "druide"
                    else ["toile_*", "tissu_*", "*rideau*", "!tringle*"]),
    }
    if m.info.get("doors"):
        # 1.43.0 : battants animes (os porte*, rotation Blockbench en degres une fois ouverts)
        out["doors"] = [{"bone": d["bone"], "axis": d["axis"], "angle": round(float(d["angle"]), 1)}
                        for d in m.info["doors"]]
    return out


# ---------------------------------------------------------------- niveau de detail (1.45.0)
# caravane_<id>_lod.bbmodel : meme repere, memes os (tous, vides compris : memes noms d'os animes), meme texture ;
# primitives simplifiees (caravlib.LOD : roues, lattes du toit, pignons...), sans le groupe interieur ni les elements
# dont le cote moyen fait moins de LOD_MIN_PX pixels du modele final, faces cachees retirees ; au plus LOD_SHARE des
# elements du modele complet.
LOD_MIN_PX = 2.0
LOD_SHARE = 0.35
# petits accessoires retires du niveau de detail (a 28 blocs et plus : quelques pixels d'ecran chacun) : ressorts,
# meneaux, anneaux des lanternes, ferrures des brancards, socles et chapiteaux des poteaux, equerres, platines,
# volutes, embouts et cordes, frettes, sangles des rouleaux, bandes des caisses, fonds des medaillons...
LOD_DROP = re.compile(r"^(ressort_|meneau_|socle_|chapiteau_|equerre_|butee_brancard|"
                      r"embout_sangle|pilier_pommeau|pilier_boule|porte_medaillon|medaillon_flanc_fond|"
                      r"medaillon_fond_|limon_fer|charniere|lisoir_fer|palonnier_fer|cheminee_bague)"
                      r"|^lanterne_[a-z]+_anneau$|_platine$|_volute$|^sac_\d+_lien|_corde\d*$|_bombe$|"
                      r"^(rouleau|tapis)_\d+_sangle\d|_frette\d|^caisse_\d+_bande\d|^liane_roue_|"
                      r"^liane_(g|d|av)\d*[13579]$")


# ...mais gardes meme petits : ce qui ferme la coque ou tient une piece (montants des caissons de bas de caisse,
# jupes de la galerie, supports, bielles)
LOD_KEEP = re.compile(r"^caisson_caisse_montant|^galerie_jupe|_support$|_bielle$")


def lod_drop(name):
    return LOD_DROP.search(re.sub(r"^(glow_cut_|cut_|glow_)", "", name)) is not None


def lod_small(b, S):
    """Cote moyen (px du modele final) sous LOD_MIN_PX : tiges, cordes, clous, petits boutons (un plan a une
    epaisseur nulle : son cote moyen est le plus petit de ses deux cotes)."""
    d = sorted(float(v) for v in (b.hi - b.lo) * S * 16)
    return d[1] < LOD_MIN_PX


def lod_build(make):
    """Reconstruit la caravane en mode niveau de detail et retire l'interieur et les petits elements."""
    cl.LOD = True
    try:
        ml = make()
    finally:
        cl.LOD = False
    drop = {id(b) for b in ml.boxes
            if b.interior or ((lod_small(b, ml.scale) or lod_drop(b.name)) and not LOD_KEEP.search(b.name))}
    ml.boxes = [b for b in ml.boxes if id(b) not in drop]
    for i, b in enumerate(ml.boxes):
        b.idx = i

    def prune(bone):
        bone.boxes = [b for b in bone.boxes if id(b) not in drop]
        for ch in bone.children:
            prune(ch)
    prune(ml.root)
    ml.resolve_all(verbose=False)
    ml.cull_more()
    return ml


def without_interior(model):
    """Copie du .bbmodel sans les elements du groupe interieur (ce que le moteur dessine camera dehors, porte fermee)."""
    drop = set()

    def collect(g, inside):
        inside = inside or g["name"] == cl.INTERIOR
        for c in g["children"]:
            if isinstance(c, dict):
                collect(c, inside)
            elif inside:
                drop.add(c)
    for g in model["outliner"]:
        collect(g, False)

    def prune(g):
        g = dict(g)
        g["children"] = [prune(c) if isinstance(c, dict) else c for c in g["children"]
                         if isinstance(c, dict) or c not in drop]
        return g
    out = dict(model)
    out["elements"] = [e for e in model["elements"] if e["uuid"] not in drop]
    out["outliner"] = [prune(g) for g in model["outliner"]]
    return out, len(drop)


def face_stats(model):
    """(elements, faces dessinees, faces cachees retirees = cles absentes, ouvertures "texture": null)."""
    drawn = hidden = opening = 0
    for e in model["elements"]:
        f = e["faces"]
        drawn += sum(1 for v in f.values() if v.get("texture") is not None)
        opening += sum(1 for v in f.values() if v.get("texture") is None)
        hidden += 6 - len(f)
    return len(model["elements"]), drawn, hidden, opening


def lod_sheet(model, model_lod, tex, path, title):
    """Complet / niveau de detail cote a cote, vus de 3/4 avant et arriere a environ 30 blocs (petite image) et de
    pres (grande image)."""
    from PIL import Image as _I
    ims = []
    for yaw, pitch in ((52.0, 16.0), (-128.0, 22.0)):
        row = []
        for mdl in (model, model_lod):
            im = cl.compare_render(mdl, tex, W=420, H=300, yaw=yaw, pitch=pitch, zoom=0.62)
            far = im.resize((105, 75), _I.LANCZOS).resize((420, 300), _I.NEAREST)
            row += [im, far]
        ims.append(row)
    W, H = 420 * 4 + 30, 300 * 2 + 40
    sheet = _I.new("RGB", (W, H), (26, 24, 30))
    for j, row in enumerate(ims):
        for i, im in enumerate(row):
            sheet.paste(im.convert("RGB"), (i * 430, 34 + j * 304))
    cl.label(sheet, title, (8, 6), size=16)
    sheet.save(path)


def finish(m, profile, particles=(), anchors=None, write=True, title=None, lod=None):
    """resolve + faces cachees + export (.bbmodel dans les assets et copie blockbench/, atlas, descripteur, icone) +
    audit + planches ; lod = fonction qui reconstruit la caravane : modele de niveau de detail (1.45.0)."""
    import json
    import os
    m.resolve_all(verbose=False)
    extra_culled = m.cull_more()
    png = m.atlas.save() if write else m.atlas.save(os.path.join(cl.OUT, "tmp_%s.png" % m.tid))
    model = m.to_json(png)
    if write:
        for p in (os.path.join(cl.ASSETS, "models/entity/%s.bbmodel" % m.name),
                  os.path.join(cl.ROOT, "blockbench/%s.bbmodel" % m.name)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(model, f, separators=(",", ":"))
        desc = descriptor(m, model, profile, particles, anchors)
        p = os.path.join(cl.ASSETS, "caravanes/%s.json" % m.name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(desc, f, indent=1)
            f.write("\n")
        cl.icon_png(model, m.atlas.arr, os.path.join(cl.ASSETS, "textures/item/%s.png" % m.name))
    rep = cl.audit(model, m.atlas.arr, B.pivots(), verbose=True)
    atts = m.info.get("attachments", [])
    rep["attachments"] = cl.attachment_check(m, atts)
    for p in rep["attachments"]:
        print("  PIECE RAPPORTEE :", p)
    # 1.45.0 : faces cachees, coque sans l'interieur (aucun trou camera dehors, porte fermee), niveau de detail
    st = face_stats(model)
    rep["faces"] = st
    print("  FACES %s: elements=%d dessinees=%d cachees_retirees=%d (dont %d en passe finale) ouvertures=%d"
          % (m.name, st[0], st[1], st[2], extra_culled, st[3]))
    shell, n_in = without_interior(model)
    rep["shell_holes"] = cl.hole_spots(shell, m.atlas.arr)
    rep["interior_elements"] = n_in
    print("  COQUE %s (sans les %d elements interieurs): trous=%d" % (m.name, n_in, len(rep["shell_holes"])))
    for h in rep["shell_holes"][:8]:
        print("     trou %s aire=%.4f (%.2f, %.2f)" % h)
    rep["defects"] += len(rep["shell_holes"])
    if lod is not None:
        ml = lod_build(lod)
        model_lod = ml.to_json(png, lod=True)
        if write:
            for p in (os.path.join(cl.ASSETS, "models/entity/%s_lod.bbmodel" % m.name),
                      os.path.join(cl.ROOT, "blockbench/%s_lod.bbmodel" % m.name)):
                with open(p, "w") as f:
                    json.dump(model_lod, f, separators=(",", ":"))
        rl = cl.audit(model_lod, m.atlas.arr, B.pivots(), verbose=True, lod=True)
        sl = face_stats(model_lod)
        share = sl[0] / float(st[0])
        rep["lod"] = dict(elements=sl[0], faces=sl[1], hidden=sl[2], share=share, defects=rl["defects"])
        bones_full = sorted(n for n in rep["anim"])
        if sorted(rl["anim"]) != bones_full:
            print("  LOD : os animes differents", set(bones_full) ^ set(rl["anim"]))
            rep["defects"] += 1
        print("  LOD %s: elements=%d (%.1f %% du complet) dessinees=%d cachees_retirees=%d defauts=%d"
              % (m.name, sl[0], 100 * share, sl[1], sl[2], rl["defects"]))
        if share > LOD_SHARE:
            print("  LOD %s: TROP D'ELEMENTS (> %d %%)" % (m.name, round(100 * LOD_SHARE)))
            rep["defects"] += 1
        rep["defects"] += rl["defects"]
        lod_sheet(model, model_lod, m.atlas.arr, os.path.join(cl.OUT, "%s_lod.png" % m.name),
                  "%s : complet %d elements | niveau de detail %d (%.0f %%) ; de pres et a ~30 blocs"
                  % (m.name, st[0], sl[0], 100 * share))
    extra, tex = cl.standins(atts, m.scale, m.atlas.arr)
    na = sum(1 for a in atts if a.get("item"))
    cl.views_sheet(model, tex, os.path.join(cl.OUT, "%s_vues.png" % m.name),
                   title or "%s : %d cubes, %d defaut(s) ; %d pieces rapportees (apercu approche)"
                   % (m.name, rep["cubes"], rep["defects"], na), extra=extra)
    im = cl.compare_render(model, tex, extra=extra)
    im.save(os.path.join(cl.OUT, "%s_rendu.png" % m.name))
    return model, rep
