"""Decor commun des caravanes 1 a 5 (1.42.0, equipe C) : galerie de toit et bagages (os bagage_*), etal lateral
garni, lambrequins, lianes, cristaux (os cristal_*), fioles, engrenages (os engrenage_x_* / _z_), piston, cheminee,
tuyaux de cuivre. Chaque generateur compose ces briques dans sa fonction decor(m, cs, opts).

Regle de conception (audit a zero defaut) : deux faces paralleles qui se recouvrent sont a 0.02 bloc au moins l'une de
l'autre (ou se penetrent de 0.02 au moins) ; les objets poses s'enfoncent de 0.02 dans leur support (pas de jour).
"""
import math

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
    return GAL_Y


def bag(m, cs, k, pivot):
    return m.bone("bagage_%d" % k, cs, pivot=pivot)


def malle(m, cs, k, z, size, mat="chest", band="trim", x=0.0, y=GAL_SEAT, yaw=0.0):
    """Coffre / malle de toit (os bagage_k, pivot = centre du dessous)."""
    b = bag(m, cs, k, (x, y, z))
    cl.chest(m, b, "malle_%d" % k, (x, y, z), size, yaw=yaw, mat=mat, band=band)
    return b, y + size[1]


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


def cordes(m, b, name, size, c, zs, y_base):
    """Cordes d'arrimage passees par-dessus un coffre a couvercle bombe (taille size, centre du dessous c) et
    descendant de chaque cote jusqu'a y_base : brins horizontaux aux z de zs, brins verticaux aux bords."""
    sx, sy, sz = size
    lt, bt = cl.chest_tops(size)
    x0, y0, z0 = c
    for k, dz in enumerate(zs):
        z = z0 + dz
        hb = 0.72 * sy
        yb = y0 + (hb + bt - 0.36 * (sy - hb)) / 2          # entre le dessus de la caisse et le dessous du bombe
        m.box(b, "%s_%d" % (name, k), x0 - sx / 2 - 0.045, yb, z - 0.025, x0 + sx / 2 + 0.045, y0 + bt + 0.05,
              z + 0.025, "rope_h")
        for e, s in enumerate((1, -1)):
            xa, xb = sorted((x0 + s * (sx / 2 - 0.045), x0 + s * (sx / 2 + 0.075)))
            m.box(b, "%s_%d%d" % (name, k, e), xa, y_base - 0.03, z - 0.025, xb, y0 + bt + 0.075, z + 0.025, "rope_h")


def pile(m, cs, chest="chest", chest_top="chest_paint", band="trim", roll="roll", strap="leather",
         barrel="planks_v", sack="canvas", carpet=None, ropes_front=True, rope_dz=(-0.13, 0.13)):
    """Pile de bagages basse et dense posee sur la galerie du faite (z -2.0 .. 1.62) : malle plate + coffre bombe
    arrimes a l'arriere (bagage_0), deux couvertures roulees et un sac (bagage_1), malle plate + coffre arrimes a
    l'avant (bagage_3), deux tonneaux (bagage_4), petit coffre de tete (bagage_5) ; tapis roule couche sur la pente
    +x et sac sur la pente -x, qui debordent de la galerie (bagage_2, bagage_6) ; lanterne de galerie a l'avant.
    Renvoie les dessus utiles (fleurs, cristaux)."""
    tops = {}
    # arriere
    z0 = -1.50
    b0 = bag(m, cs, 0, (0.0, GAL_SEAT, z0))
    s0 = (1.20, 0.30, 0.70)
    cl.chest(m, b0, "malle_0", (0.0, GAL_SEAT, z0), s0, mat=chest, band=band, lid=False)
    y = GAL_SEAT + s0[1] - 0.06
    s0h = (0.94, 0.24, 0.52)
    cl.chest(m, b0, "malle_0h", (0.0, y, z0), s0h, mat=chest_top, band=band)
    cordes(m, b0, "corde_0", s0h, (0.0, y, z0), rope_dz, GAL_SEAT + s0[1])
    tops["arriere"] = (b0, y + cl.chest_tops(s0h)[1], z0, s0h)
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
    cl.chest(m, b3, "caisse_3", (0.0, GAL_SEAT, z3), s3, mat="planks", band="dbeam_v", lid=False, lock=False)
    y = GAL_SEAT + s3[1] - 0.06
    s3h = (0.86, 0.24, 0.46)
    cl.chest(m, b3, "malle_3h", (0.0, y, z3), s3h, mat=chest_top, band=band)
    if ropes_front:
        cordes(m, b3, "corde_3", s3h, (0.0, y, z3), (-0.11, 0.11), GAL_SEAT + s3[1])
    tops["avant"] = (b3, y + cl.chest_tops(s3h)[1], z3, s3h)
    # tonneaux
    b4 = bag(m, cs, 4, (0.0, GAL_SEAT, 0.88))
    yt = 0.0
    for e, x in enumerate((-0.38, 0.38)):
        yt = tonneau(m, b4, "tonneau_%d" % e, x, 0.88, 0.18, 0.55, mat=barrel)
    tops["tonneaux"] = (b4, yt, 0.88, (-0.38, 0.38))
    # petit coffre de tete
    b5 = bag(m, cs, 5, (0.0, GAL_SEAT, 1.40))
    cl.chest(m, b5, "malle_5", (0.0, GAL_SEAT, 1.40), (1.0, 0.26, 0.30), mat=chest_top, band=band)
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
def etal(m, cs, opts, roll_mat=None, chest_mat="chest"):
    """Etal sous la fenetre du flanc +x (tablette sur consoles), coffre pose dessus (face vers l'exterieur),
    couverture roulee sur le coffre. Renvoie (y du dessus de la tablette, z0, z1, z du coffre, y du couvercle)."""
    z0, z1 = opts.get("ledge_z", (-0.5, 0.3))
    y = 1.36
    m.box(cs, "tablette_g", HW - 0.04, y - 0.06, z0, HW + 0.52, y, z1, {"all": "planks", "+z": "beam_h", "-z": "beam_h"})
    for k, z in enumerate((z0 + 0.16, z1 - 0.08)):
        m.seg(cs, "console_g%d" % k, (HW + 0.02, y - 0.32, z), (HW + 0.4, y - 0.06, z), 0.05, 0.05, "beam", up=(0, 0, 1))
    zc = opts.get("ledge_chest_z", -0.14)
    size = (0.5, 0.3, 0.24)
    cl.chest(m, cs, "coffre_etal", (1.31, y - 0.02, zc), size, yaw=90.0, mat=chest_mat)
    lt, bt = cl.chest_tops(size)
    ylid = y - 0.02 + lt
    if roll_mat:
        # couverture roulee couchee dans le long du coffre, posee sur les bandes du couvercle (au-dessus du bombe)
        r = 0.085
        yc = y - 0.02 + bt + 0.05 + r * math.cos(math.pi / 8)
        cl.roll(m, cs, "couverture_etal", (1.31, yc, zc - 0.235), (1.31, yc, zc + 0.235), r, mat=roll_mat,
                straps=(0.372, 0.628))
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
    """Touffes de feuillage / fleurs : deux plans croises (decoupes) par touffe."""
    for k, (x, y, z) in enumerate(pts):
        for e, a in enumerate((45.0, -45.0)):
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


def octo_tube(m, bone, name, a, b, r, mat="copper", ends="copper"):
    return cl.octo(m, bone, name, a, b, r, mat, ends)


# ---------------------------------------------------------------- pieces rapportees (objets vanilla / des mods)
def guirlande(m, cs, items, n=3, y_top=None, z=None, x_end=1.10):
    """Guirlande de fanions (Furnish *_bunting, sans repli : le modele reste complet sans elle) tendue en travers de
    l'avant, entre les pieds de l'arc du fronton, devant le lambrequin ; corde au ras du dessous des pieds."""
    y_top = ROOF_EY - 0.14 + 0.005 if y_top is None else y_top
    z = Z_ROOF1 + 0.04 if z is None else z
    size = 2 * x_end / n
    for k in range(n):
        x = -x_end + size * (k + 0.5)
        cl.attach(m, "caisse", items[k % len(items)], (x, y_top - 12.0 / 16 * size, z), size, support=False)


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
        out.append(d)
    return out


def lanterns_anchor(m):
    """Ancre sonore des lanternes : milieu de la paire avant (flammes), a defaut l'ancienne position."""
    front = [p for p in m.info.get("lights", []) if p[2] > 2.0 and abs(p[0]) > 0.8]
    if not front:
        return [0.0, ROOF_EY - 0.45, 2.3]
    return [0.0, round(sum(p[1] for p in front) / len(front), 3), round(sum(p[2] for p in front) / len(front), 3)]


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
        "boxes": [r3(sc((-1.05, 0.55, -2.12, 1.05, 2.8, 1.52))),
                  r3(sc((-1.24, 2.6, -2.34, 1.24, min(top / S, ROOF_RIDGE + 0.55), 2.42))),
                  r3(sc((-1.0, 0.95, 1.52, 1.0, 1.75, 2.28)))],
        "dimensions": r3((head - lo[2], hi[0] - lo[0], top)),
        "camera_focus": r3(sc((0.0, 1.95, 0.4))),
        "sound_anchors": {k: r3(v) for k, v in sa.items()},
        "lights": [r3(sc(p)) for p in m.info.get("lights", [])],
        "attachments": attachments_json(m),
        "particles": [{"pos": r3(sc(p["pos"])), "kind": p["kind"], "rate": p["rate"]} for p in particles],
        "sound_profile": profile,
        "theme": m.tid,
    }
    if m.info.get("doors"):
        # 1.43.0 : battants animes (os porte*, rotation Blockbench en degres une fois ouverts)
        out["doors"] = [{"bone": d["bone"], "axis": d["axis"], "angle": round(float(d["angle"]), 1)}
                        for d in m.info["doors"]]
    return out


def finish(m, profile, particles=(), anchors=None, write=True, title=None):
    """resolve + export (.bbmodel dans les assets et copie blockbench/, atlas, descripteur, icone) + audit + planches."""
    import json
    import os
    m.resolve_all(verbose=False)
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
    extra, tex = cl.standins(atts, m.scale, m.atlas.arr)
    na = sum(1 for a in atts if a.get("item"))
    cl.views_sheet(model, tex, os.path.join(cl.OUT, "%s_vues.png" % m.name),
                   title or "%s : %d cubes, %d defaut(s) ; %d pieces rapportees (apercu approche)"
                   % (m.name, rep["cubes"], rep["defects"], na), extra=extra)
    im = cl.compare_render(model, tex, extra=extra)
    im.save(os.path.join(cl.OUT, "%s_rendu.png" % m.name))
    return model, rep
