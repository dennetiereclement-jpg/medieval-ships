#!/usr/bin/env python3
"""Les 10 bardes des chevaux de caravane (1.42.0, refaites en 1.48.0) : un .bbmodel + une texture par caravane.

    python3 tools/caravanes_chevaux/armures.py [id ...]

Écrit src/main/resources/assets/medievalships/models/entity/caravane_armure_<id>.bbmodel, sa copie
blockbench/caravane_armure_<id>.bbmodel et textures/entity/caravane_armure_<id>.png.

Contrat (docs/CARAVANES_CHEVAUX.md) : repère brut du cheval (pixels, le cheval regarde -X, sa gauche en -Z), au repos ;
chaque groupe de premier niveau porte le nom exact de l'os qu'il suit ; éléments en coordonnées absolues ; éléments
« glow* » émissifs ; éléments « pan_* » (1.48.0) : pans de tissu qui flottent, chacun pivote autour de son origine
(le milieu de son bord accroché). Les cotes ci-dessous sont nos choix de forme : chaque couche est placée hors de
l'espace que le corps balaie pendant les allures dans le repère de l'os qui la porte (mesuré en local sur le cheval
externe, voir rendu.py --verif, pans compris à leurs angles extrêmes) ; aucune géométrie du cheval externe n'est
recopiée.

Une barde de tournoi (1.48.0, seconde passe) : un caparaçon de drap ajusté qui épouse la silhouette — flancs des
épaules à la croupe, haut arrondi par des biseaux jusqu'à un dessus bas sous la selle, housse de croupe ouverte pour la
queue, épaules et poitrail fendus devant pour les antérieurs — dont le bas est fait de fines bandes (pan_*) qui
ondulent ensemble jusqu'au canon, avec un ourlet découpé sous un galon ; un grand motif brodé par flanc ; un
couvre-crinière de drap (de lames pour deux thèmes) ; un chanfrein mince et galbé ajusté au visage (étroit au nez, large
au front, garde-oreilles, reflets peints) ; une selle basse, la bride, la bricole ; un seul ornement du thème. Palette
de deux ou trois couleurs et un métal par thème, dégradés doux (le haut plus clair), peu de bruit.
"""
import math
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import bardes as bd  # noqa: E402
import motifs as mo  # noqa: E402
import squelette as sq  # noqa: E402

v3, hexc, mix = cl.v3, cl.hexc, cl.mix

# ---------------------------------------------------------------- repères locaux (cotes de forme, repère brut)
# visage (chanfrein) : incliné de 43,5 deg ; a = distance depuis le haut du front vers le bout du nez, b = hauteur
# au-dessus de la surface du chanfrein, z = côté (gauche négatif)
FACE_O, FACE_A = v3(-24.5, 39.87, 0.0), 43.5
# encolure : a = le long du dessus de l'encolure (de la nuque vers le garrot), b = au-dessus du bord supérieur
NECK_O, NECK_A = v3(-22.33, 40.45, 0.0), -30.0


class Frame:
    def __init__(self, origin, deg, flip_a=False):
        self.o = np.asarray(origin, float)
        self.R = cl.rz_axes(deg)
        self.deg = deg
        self.fa = -1.0 if flip_a else 1.0

    def p(self, a, b, z):
        return self.o + self.R @ v3(self.fa * a, b, z)

    def vec(self, a, b, z):
        return self.R @ v3(self.fa * a, b, z)

    def box(self, m, bone, name, lo, hi, mats, spin=0.0, normal_spin=0.0):
        """Boîte du repère (a, b, z) ; spin tourne autour de z, normal_spin autour de la normale b."""
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        c = (lo + hi) / 2
        R = self.R @ cl.rz_axes(spin) @ cl.rot_bb([0, normal_spin, 0])
        center = self.o + self.R @ v3(self.fa * c[0], c[1], c[2])
        return m.oriented(bone, name, center, R, hi - lo, mats)

    def strap(self, m, bone, name, p0, p1, width, z0, z1, mats, extend=0.0):
        """Bande droite de p0 à p1 (coordonnées (a, b) du repère), largeur width, épaisseur de z0 à z1."""
        p0, p1 = v3(self.fa * p0[0], p0[1], 0), v3(self.fa * p1[0], p1[1], 0)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        R = self.R @ cl.rz_axes(ang)
        c = (p0 + p1) / 2
        center = self.o + self.R @ v3(c[0], c[1], (z0 + z1) / 2)
        return m.oriented(bone, name, center, R, (L + 2 * extend, width, abs(z1 - z0)), mats)


FACE = Frame(FACE_O, FACE_A, flip_a=True)        # a = s (vers le nez)
NECK = Frame(NECK_O, NECK_A)
FLAT = Frame((0, 0, 0), 0.0)                    # plan de profil (x, y) du repère brut

# ---------------------------------------------------------------- couches (|z| en px) et cotes du caparaçon
# Chaque couche est hors de l'espace balayé, dans le repère de son os, par le reste du cheval (allures et autres
# animations) ; entre deux os, l'écart couvre leur mouvement relatif.
# flancs (Middle) : drap fixe des épaules à la croupe (les épaules balaient jusqu'à |z| 8,9, les cuisses 8,6)
X_CAP = (-13.6, 16.0)
Y_CAP = (19.8, 28.6)
Z_CAP = (9.0, 9.25)
# bas du caparaçon : N_PAN bandes (pan_*) par flanc, accrochées en Y_PAN[1] par-dessus le bas du flanc, sur deux
# sous-couches alternées (deux voisines se recouvrent de PAN_OVER sans se toucher en flottant) ; elles ne tournent que
# vers l'extérieur (et dans leur plan)
Y_PAN = (11.8, 20.6)
Z_PAN = (9.27, 9.52)
N_PAN, PAN_OVER = 19, 0.08
HEM_H = 2.5                     # galon de l'ourlet à HEM_H au-dessus du bas (dessous : couleur d'ourlet du thème)


def pan_bottom(x):
    """Bas des pans : au canon au milieu, remonté devant (fendu pour les antérieurs) et un peu derrière."""
    return (Y_PAN[0] + 3.0 * min(1.0, max(0.0, (-9.5 - x) / 4.1)) ** 1.5 + 2.4 * max(0.0, (x - 9.0) / 7.0) ** 2)
# dos (Middle) : biseau arrondi du haut du flanc au dessus, dessus bas sous la selle, entre épaules et housse de croupe
X_DOS = (-3.3, 3.4)
Y_DOS = (31.1, 31.4)
Z_DOS = 6.5
# housse de croupe (Base) : bande de côté par-dessus le flanc, biseau, dessus ; elle s'arrête devant la queue
X_CRP = (5.4, 16.3)
Y_CRP = (27.6, 29.2)
Z_CRP = (9.6, 9.85)
Y_CRP_TOP, Z_CRP_TOP = (32.1, 32.4), 6.4
X_CRP_TOP = 14.0                  # le dessus s'arrête avant : le tronçon de queue se relève sous lui quand le moteur
                                  # mêle la queue d'une réaction (SpeedUp) à l'allure (petit galop)
# arrière de la croupe : ouvert pour la queue (le tronçon de queue du cheval externe, 10 px, balaie tout l'arrière de la
# croupe presque en travers en fouettant, et les jambes arrière y reviennent au galop : rien n'y tient)
# épaules (FrontLeft / FrontRight) : bande d'épaule au-dessus du flanc (près du pivot de l'épaule, qui bouge peu), biseau
# et dessus ; poitrail devant, fendu au milieu (la gorge descend quand la tête s'abaisse : rien à |z| < 3,45, ni sous
# y 25,45 à |z| < 5,05 : les pectoraux montent en virant) et ouvert sous y 22,6 pour les antérieurs ; les panneaux
# intérieurs s'arrêtent à y 27,4 (encolure en V : au galop, le bas du couvre-cou descend devant eux quand la tête
# secoue ou se relève, comme le moteur mélange les réactions à l'allure)
X_EP = (-13.6, -7.9)
Y_EP = (28.1, 30.45)              # le bas passe sous le haut du flanc
X_COIN = -15.0                    # la bricole tourne le coin du poitrail, loin du flanc (l'épaule tourne en virant)
Z_EP = (8.15, 8.4)
Z_EP_TOP, Y_EP_TOP = (6.1, 7.25), (31.35, 31.6)
X_PT = (-15.5, -15.2)
Y_PT = (22.6, 28.9)
Z_PT = (3.45, 5.05, 7.5)
Y_PT_INT, Y_PT_INT_TOP = 25.45, 27.4
Y_BRICOLE = (25.7, 26.6)
# couvre-crinière (MainNeck1, repère NECK) : à gauche contre l'encolure, à droite hors des crins ; peu profond près de la
# tête (les ganaches)
Z_COU_G, Z_COU_D = (3.32, 3.62), (4.95, 5.25)
A_COU = (3.8, 10.4)
B_COU = ((3.8, -2.3), (6.4, -2.55), (8.6, -3.4), (10.4, -3.8))
N_COU, B_COU_TOP = 10, -0.3
# chanfrein (Skull, repère FACE) : plaque de b 0,05 à 0,35 au-dessus de la peau
CH_A = (0.4, 4.6, 10.0)         # haut du front (devant les oreilles), fin du front, bout de la plaque
CH_B = (0.05, 0.35)
CH_Z = (3.05, 1.65)             # demi-largeur au front, au bout
CH_BIS = 0.15                   # épaisseur du biseau du front (45 deg, hors de l'arête du crâne)
CH_JOUE = ((0.6, 4.4), (-1.25, -0.35), (3.5, 3.75))

# ---------------------------------------------------------------- thèmes
# cloth : drap ; hem : bas de l'ourlet ; trim : galons ; lining : doublure ; leather : selle et bride ; metal / finish /
# edge : chanfrein (et lames) ; motif / motif_col / motif_out : grand motif des flancs ; glow : décalque lumineux du motif ;
# dag : découpe de l'ourlet ; fringe : franges ; cou : drap ou lames ; frontal : ornement du front
THEMES = {
    "royale": dict(nom="Royale", cloth="20408e", hem="ece2c8", trim="e2b23e", lining="ece2c8", leather="4a2a16",
                   metal="c8d0dc", finish="acier", edge="e2b23e", motif=mo.FLEUR_LYS, motif_col="e8bc44",
                   motif_out="6a4a10", dag="round", fringe="e8c050", cou="drap", frontal="fleuron", gemme="d8283a",
                   selle="8e1c22"),
    "guerrier": dict(nom="Guerrier", cloth="9c1e1e", hem="1e1e24", trim="b8892c", lining="2a1012", leather="241612",
                     metal="5c626c", finish="noir", edge="a8b0ba", motif=mo.CROIX_PATTEE, motif_col="222228",
                     motif_out="b8892c", dag="point", cou="lames", frontal="pointe", gemme="ff8a3a", selle="1e1e24"),
    "druide": dict(nom="Druide", cloth="3f6e2c", hem="6a4a2a", trim="c9a440", lining="2c4a1e", leather="5a3c22",
                   metal="6e4e2c", finish="cuir", edge="b08a3c", motif=mo.ARBRE, motif_col="d8b84a",
                   motif_out="2a4018", dag="leaf", cou="drap", frontal="rameau", gemme="f0c040", selle="6a4a2a"),
    "arcanique": dict(nom="Arcanique", cloth="4e2a82", hem="22163c", trim="c4ccdc", lining="22163c", leather="2a1a30",
                      metal="4a3a7c", finish="email", edge="c4ccdc", motif=mo.ROUE, motif_col="b878ff",
                      motif_out="22163c", glow="c070ff", dag="point", cou="drap", frontal="cristal", gemme="d090ff",
                      selle="22163c", yeux=0.8),
    "ingenieur": dict(nom="Ingénieur", cloth="2c5c5a", hem="5a3a22", trim="c8963c", lining="1e3a38", leather="3a2416",
                      metal="c08a3e", finish="laiton", edge="b8683a", motif=mo.ENGRENAGE, motif_col="d0a048",
                      motif_out="1a3634", dag="square", cou="drap", frontal="lunettes", gemme="ffb040", selle="5a3a22"),
    "industrielle": dict(nom="Industrielle", cloth="36363e", hem="1c1c20", trim="d4a43c", lining="1c1c20",
                         leather="1a1614", metal="2e2e34", finish="noir", edge="d4a43c", motif=mo.FLAMME_ROUE,
                         motif_col="ff9a30", motif_out="1c1c20", glow="ff8a20", dag="step", cou="drap",
                         frontal="event", gemme="ff8a20", selle="1c1c20"),
    "ruines": dict(nom="Ruines", cloth="a8864e", hem="2e8a80", trim="3cc4b4", lining="5c4a32", leather="5a3e24",
                   metal="8a7a4a", finish="bronze", edge="c8b890", motif=bd.spirale_mask, motif_col="48e0d0",
                   motif_out="4a3a22", glow="40f0e0", dag="step", cou="drap", frontal="plumes", gemme="40e0d0",
                   selle="2e8a80"),
    "corsaire": dict(nom="Corsaire", cloth="1c1a1e", hem="8c1619", trim="d6a640", lining="120e10", leather="1e1414",
                     metal="3a3a40", finish="noir", edge="d6a640", motif=bd.rose_mask, motif_col="dcae48",
                     motif_out="5a1010", dag="point", cou="drap", frontal="boussole", gemme="d02030", selle="8c1619"),
    "archimage": dict(nom="Archimage", cloth="3c1f72", hem="d4a43e", trim="ecc250", lining="22104a", leather="2a1640",
                      metal="dcae44", finish="or", edge="7a48b8", motif=mo.ETOILE, motif_col="f0c858",
                      motif_out="22104a", glow="c890ff", dag="wave", cou="drap", frontal="cristal", gemme="d090ff",
                      selle="22104a", sabots=True),
    "chasseur_dragons": dict(nom="Chasseur de dragons", cloth="7e2016", hem="2a1a12", trim="e2d4b2", lining="3a120c",
                             leather="2a1a12", metal="e2d4b2", finish="os", edge="6a3a20", motif=mo.DRAGON,
                             motif_col="e8dab8", motif_out="2a0e08", dag="fang", cou="lames", frontal="cornes",
                             gemme="ff5a1a", selle="2a1a12", scales=True, yeux=0.7),
}

# ---------------------------------------------------------------- outils de pose


def sides(fn):
    """Appelle fn(sg, suffix) pour la gauche (sg = -1, z négatif) puis la droite (sg = +1)."""
    for sg, suf in ((-1, "_g"), (1, "_d")):
        fn(sg, suf)


def zr(sg, z0, z1):
    """Intervalle |z| [z0, z1] (z0, z1 >= 0, ou valeurs négatives données pour la gauche) -> côté sg."""
    a, b = abs(z0), abs(z1)
    lo, hi = min(a, b), max(a, b)
    return (-hi, -lo) if sg < 0 else (lo, hi)


def out_face(sg):
    return "north" if sg < 0 else "south"


def in_face(sg):
    return "south" if sg < 0 else "north"


def boxz(m, bone, name, x0, x1, y0, y1, sg, z0, z1, mats, **kw):
    a, b = zr(sg, z0, z1)
    return m.cube(bone, name, (x0, y0, a), (x1, y1, b), mats, **kw)


def uv(region, u0, v0, u1, v1, flip_u=False, flip_v=False):
    """Portion (fractions) d'une région de l'atlas ; flip : texture retournée sur la face."""
    if flip_u:
        u0, u1 = u1, u0
    if flip_v:
        v0, v1 = v1, v0
    return (region, u0, v0, u1, v1)


def slab(m, bone, name, p0, p1, axis, lo, hi, t, out, mats_out, mats_in=None, edge=None, extend=0.0):
    """Plaque mince dont la face extérieure passe par p0 et p1 (repère brut, au repos), d'épaisseur t vers l'intérieur
    (à l'opposé de out), étendue de lo à hi le long de axis (unitaire, perpendiculaire à p1 - p0). La face extérieure
    reçoit mats_out avec u de p0 vers p1 et v le long de axis. Renvoie l'élément."""
    ax = np.asarray(axis, float)
    ax = ax / np.linalg.norm(ax)
    p0 = np.asarray(p0, float) - ax * (np.asarray(p0, float) @ ax)
    p1 = np.asarray(p1, float) - ax * (np.asarray(p1, float) @ ax)
    e1 = p1 - p0
    L = float(np.linalg.norm(e1))
    e1 = e1 / L
    e2 = np.cross(ax, e1)
    flipped = e2 @ np.asarray(out, float) < 0
    if flipped:
        e1, e2 = -e1, -e2
    c = (p0 + p1) / 2 - e2 * t / 2 + ax * (lo + hi) / 2
    R = np.column_stack([e1, e2, ax])
    mo_ = mats_out
    if flipped and isinstance(mats_out, tuple):
        r, u0, v0, u1, v1 = mats_out
        mo_ = (r, u1, v0, u0, v1)
    elif flipped and isinstance(mats_out, str):
        mo_ = (mats_out, 1, 0, 0, 1)
    return m.oriented(bone, name, c, R, (L + 2 * extend, t, hi - lo), {"all": edge, "up": mo_, "down": mats_in})


class Atlas2(cl.Atlas):
    """Atlas dont une face peut prendre une portion de région : (nom, u0, v0, u1, v1) en fractions."""

    def region_uv(self, name, fw, fh, key):
        if isinstance(name, tuple):
            reg, u0, v0, u1, v1 = name
            x, y, w, h = self.regions[reg][:4]
            return (x + u0 * w, y + v0 * h, x + u1 * w, y + v1 * h)
        return super().region_uv(name, fw, fh, key)


# ---------------------------------------------------------------- peinture

D_DRAP = 4.5                    # texels par pixel des draps
D_PLAQUE = 8                    # texels par pixel du chanfrein
Y_LO, Y_HI = Y_PAN[0], Y_CRP_TOP[1]


def lum(y):
    """Éclairage d'en haut : 0,80 à l'ourlet, 1,06 sur le dessus de la croupe."""
    t = (np.asarray(y, float) - Y_LO) / (Y_HI - Y_LO)
    return 0.80 + 0.26 * np.clip(t, 0, 1)


def pan_xs():
    """Les bandes du bas d'un flanc : [(x0, x1)] (recouvrements compris)."""
    x0, x1 = X_CAP
    w = (x1 - x0) / N_PAN
    out = []
    for k in range(N_PAN):
        a = x0 + k * w - (PAN_OVER / 2 if k else 0)
        b = x0 + (k + 1) * w + (PAN_OVER / 2 if k < N_PAN - 1 else 0)
        out.append((a, b))
    return out


def neck_slices():
    """Tranches du couvre-crinière : [(a0, a1, b_bas)]."""
    a0, a1 = A_COU
    w = (a1 - a0) / N_COU
    pa, pb = [p[0] for p in B_COU], [p[1] for p in B_COU]
    return [(a0 + k * w, a0 + (k + 1) * w, float(np.interp(a0 + (k + 0.5) * w, pa, pb))) for k in range(N_COU)]


MOTIF_C = (2.2, 24.3)           # centre du grand motif des flancs (x, y)


class Peintre:
    """Les régions peintes d'une barde (palette du thème)."""

    def __init__(self, aid, th):
        self.aid, self.th = aid, th
        self.C, self.HM, self.T = hexc(th["cloth"]), hexc(th["hem"]), hexc(th["trim"])
        self.L, self.LE = hexc(th["lining"]), hexc(th["leather"])
        self.M, self.E = hexc(th["metal"]), hexc(th["edge"])

    def drap(self, w, h, ys, col=None, var=0.022):
        col = self.C if col is None else col
        a = bd._rgba(w, h, col)
        ys = np.broadcast_to(np.asarray(ys, float), (h,))
        a[..., :3] *= lum(ys)[:, None, None]
        if var:
            r = cl._rng("drap", self.aid, w, h)
            lf = bd.lowfreq(w, h, r, max(6, min(w, h) // 2))
            a[..., :3] *= (1 + var * lf)[..., None]
        return a

    def ourlet(self, a, ys, cols, bottoms):
        """Bas d'une pièce : pour chaque bande (c0, c1) de colonnes et son bas (px), couleur d'ourlet sous le galon,
        plis, découpe (ou franges) du thème ; transparent sous le bas."""
        h, w = a.shape[:2]
        ys = np.asarray(ys, float)
        idx = np.arange(h)
        rb_s = []
        for (c0, c1), yb in zip(cols, bottoms):
            x0, x1 = max(0, int(math.floor(c0 + 0.01))), min(w, int(math.ceil(c1 - 0.01)))
            rb = int(round(np.interp(-yb, -ys, idx + 0.5)))
            rh = int(round(np.interp(-(yb + HEM_H), -ys, idx + 0.5)))
            a[rh:rb, x0:x1, :3] = self.HM * lum(ys[rh:rb])[:, None, None] * 1.05
            bd.galon_h(a, rh - 3, rh + 1, x0, x1, self.T, dots=False)
            a[rb:, x0:x1, 3] = 0
            rb_s.append(rb)
        bd.pleats(a, cols, int(np.searchsorted(-ys, -Y_PAN[1])), fade=8, k=0.09)
        dep = int(round(0.95 * D_DRAP))
        for (c0, c1), rb in zip(cols, rb_s):
            if self.th.get("fringe"):
                x0, x1 = max(0, int(math.floor(c0 + 0.01))), min(w, int(math.ceil(c1 - 0.01)))
                bd.fringe_cut(a[:, x0:x1], 4, hexc(self.th["fringe"]), top=rb)
            else:
                bd.hem_cut(a, [(c0, c1)], dep, self.th["dag"], rim=self.HM * 0.55, top=rb)
        return a

    # -------------------------------------------------------- flancs et pans (une seule texture : un seul tissu)
    def flanc(self, W, H):
        x0, x1 = X_CAP
        yt, yb = Y_CAP[1], Y_PAN[0]
        ys = yt - (np.arange(H) + 0.5) / H * (yt - yb)
        a = self.drap(W, H, ys)
        X = lambda x: (x - x0) / (x1 - x0) * W  # noqa: E731
        Y = lambda y: (yt - y) / (yt - yb) * H  # noqa: E731
        xs = x0 + (np.arange(W) + 0.5) / W * (x1 - x0)
        a[..., :3] *= (1 - 0.13 * ((xs - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)[None, :, None]
        cols = [(X(p), X(q)) for p, q in pan_xs()]
        bottoms = [pan_bottom((p + q) / 2) for p, q in pan_xs()]
        # galons des bords de devant et de derrière
        bd.galon_v(a, 0, 3, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 3, W, 0, H, self.T, dots=False)
        # grand motif brodé
        self.motif(a, X(MOTIF_C[0]), Y(MOTIF_C[1]))
        self.ourlet(a, ys, cols, bottoms)
        return a

    def motif(self, a, cx, cy, glow=False):
        th = self.th
        mask = th["motif"]() if callable(th["motif"]) else bd.epx(th["motif"])
        col = hexc(th.get("glow") or th["motif_col"]) if glow else hexc(th["motif_col"])
        out = mix(col, [255, 255, 255], 0.0) * 0.45 if glow else hexc(th["motif_out"])
        bd.big_motif(a, mask, cx, cy, col, outline=out)

    def motif_glow(self, n):
        a = np.zeros((n, n, 4))
        self.motif(a, n / 2, n / 2, glow=True)
        return a

    def pan_in(self):
        a = bd._rgba(16, 32, self.L * 0.85)
        a[..., :3] *= np.linspace(1.0, 0.8, 32)[:, None, None]
        return a

    # -------------------------------------------------------- dos, croupe
    def dessus(self, w, h, y, galon=None, scales=False):
        a = self.drap(w, h, y)
        if scales:
            sc = cl.scales(w, h, self.C * lum(y) * 1.04, self.aid + "sc", edge=self.C * 0.55)
            a[..., :3] = mix(a[..., :3], sc[..., :3], 0.6)
        for g in galon or ():
            if g == "t":
                bd.galon_h(a, 0, 3, 0, w, self.T, dots=False)
            elif g == "b":
                bd.galon_h(a, h - 3, h, 0, w, self.T, dots=False)
            elif g == "l":
                bd.galon_v(a, 0, 3, 0, h, self.T, dots=False)
            elif g == "r":
                bd.galon_v(a, w - 3, w, 0, h, self.T, dots=False)
        return a

    def biseau(self, w, h, y0, y1):
        """Biseau : u le long de la pente (de y0 à y1), v le long de l'os."""
        ys = np.linspace(y0, y1, w)
        a = bd._rgba(w, h, self.C)
        a[..., :3] *= lum(ys)[None, :, None]
        return a

    def croupe_cote(self, w, h):
        ys = np.linspace(Y_CRP[1], Y_CRP[0], h)
        a = self.drap(w, h, ys)
        bd.galon_h(a, h - 3, h, 0, w, self.T, dots=False)
        bd.galon_v(a, w - 3, w, 0, h, self.T, dots=False)
        return a

    # -------------------------------------------------------- épaules et poitrail
    def bande(self, w, h, y0, y1, galon=""):
        """Bande de drap sans ourlet (le bas passe sous une autre pièce) : dégradé de haut en bas, galons."""
        ys = y1 - (np.arange(h) + 0.5) / h * (y1 - y0)
        a = self.drap(w, h, ys)
        if "l" in galon:
            bd.galon_v(a, 0, 3, 0, h, self.T, dots=False)
        if "r" in galon:
            bd.galon_v(a, w - 3, w, 0, h, self.T, dots=False)
        return a

    def epaule(self, w, h, y0, y1, galon="", n_dags=4):
        ys = y1 - (np.arange(h) + 0.5) / h * (y1 - y0)
        a = self.drap(w, h, ys)
        if "l" in galon:
            bd.galon_v(a, 0, 3, 0, h, self.T, dots=False)
        if "r" in galon:
            bd.galon_v(a, w - 3, w, 0, h, self.T, dots=False)
        cols = [(k * w / n_dags, (k + 1) * w / n_dags) for k in range(n_dags)]
        self.ourlet(a, ys, cols, [y0] * n_dags)
        return a

    def poitrail_int(self, w, h):
        ys = np.linspace(Y_PT_INT_TOP, Y_PT_INT, h)
        a = self.drap(w, h, ys)
        bd.galon_v(a, w - 3, w, 0, h, self.T, dots=False)
        bd.galon_h(a, h - 3, h, 0, w, self.T, dots=False)
        return a

    # -------------------------------------------------------- couvre-crinière
    def cou(self, w, h):
        """u de la tête vers le garrot, v du haut (crête) vers le bas ; galon en bas de chaque tranche, en haut, devant."""
        depth = -min(b for _, _, b in neck_slices()) + B_COU_TOP
        a = bd._rgba(w, h, self.C)
        a[..., :3] *= np.linspace(1.04, 0.90, h)[:, None, None]
        bd.galon_h(a, 0, 3, 0, w, self.T, dots=False)
        bd.galon_v(a, 0, 3, 0, h, self.T, dots=False)
        a0, a1 = A_COU
        for s0, s1, b in neck_slices():
            c0, c1 = int(round((s0 - a0) / (a1 - a0) * w)), int(round((s1 - a0) / (a1 - a0) * w))
            yb = int(round((B_COU_TOP - b) / depth * h))
            bd.galon_h(a, yb - 4, yb, c0, c1, self.T, dots=False)
            a[yb - 1:yb, c0:c1, :3] = self.T * 0.5
        return a

    # -------------------------------------------------------- selle
    def selle(self, w, h):
        S = hexc(self.th["selle"])
        a = bd._rgba(w, h, S)
        a[..., :3] *= np.linspace(1.08, 0.86, h)[:, None, None]
        bd.galon_h(a, 0, 2, 0, w, self.T, dots=False)
        bd.galon_h(a, h - 2, h, 0, w, self.T, dots=False)
        bd.galon_v(a, 0, 2, 0, h, self.T, dots=False)
        bd.galon_v(a, w - 2, w, 0, h, self.T, dots=False)
        return a

    # -------------------------------------------------------- chanfrein
    def plaque(self, w, h, rims, ridge=None):
        return bd.plaque(w, h, self.M, self.E, self.th["finish"], rims=rims, ridge=ridge, key=self.aid + str(w) + rims)


def regions(aid, th):
    """Les régions de l'atlas : (nom, w, h, mode, densité, peintre)."""
    P = Peintre(aid, th)
    T, LE, G = P.T, P.LE, hexc(th.get("glow") or th["trim"])
    GEM = hexc(th["gemme"])
    d = D_DRAP
    FW = int(round((X_CAP[1] - X_CAP[0]) * d))
    FH = int(round((Y_CAP[1] - Y_PAN[0]) * d))
    crp_l = int(round((X_CRP[1] - X_CRP[0]) * d))
    crt_l = int(round((X_CRP_TOP - X_CRP[0]) * d))
    bis = lambda p, q: int(round(math.hypot(p[0] - q[0], p[1] - q[1]) * d)) + 1  # noqa: E731
    cou_w = int(round((A_COU[1] - A_COU[0]) * d))
    cou_h = int(round((-min(b for _, _, b in neck_slices()) + B_COU_TOP) * d))
    ep_w, ep_h = int(round((X_EP[1] - X_EP[0]) * d)), int(round((Y_EP[1] - Y_EP[0]) * d))
    pt_w, pt_h = int(round((Z_PT[2] - Z_PT[1]) * d)), int(round((Y_PT[1] - Y_PT[0]) * d))
    pi_w, pi_h = int(round((Z_PT[1] - Z_PT[0]) * d)), int(round((Y_PT_INT_TOP - Y_PT_INT) * d))
    dp = D_PLAQUE
    chf = (int(round((CH_A[1] - CH_A[0]) * dp)), int(round(2 * CH_Z[0] * dp)))
    chn = (int(round((CH_A[2] - CH_A[1]) * dp)), int(round(2 * CH_Z[1] * dp)))
    regs = [
        ("flanc", FW, FH, "full", d, lambda: P.flanc(FW, FH)),
        ("pan_in", 16, 32, "full", 4, P.pan_in),
        ("dos", int(round((X_DOS[1] - X_DOS[0]) * d)), int(round(2 * Z_DOS * d)), "full", d,
         lambda: P.dessus(int(round((X_DOS[1] - X_DOS[0]) * d)), int(round(2 * Z_DOS * d)), Y_DOS[1])),
        ("dos_biseau", bis((Y_CAP[1], Z_CAP[1]), (Y_DOS[1], Z_DOS)), int(round((X_DOS[1] - X_DOS[0]) * d)), "full", d,
         lambda: P.biseau(bis((Y_CAP[1], Z_CAP[1]), (Y_DOS[1], Z_DOS)), int(round((X_DOS[1] - X_DOS[0]) * d)),
                          Y_CAP[1], Y_DOS[1])),
        ("croupe_cote", crp_l, int(round((Y_CRP[1] - Y_CRP[0]) * d)) + 1, "full", d,
         lambda: P.croupe_cote(crp_l, int(round((Y_CRP[1] - Y_CRP[0]) * d)) + 1)),
        ("croupe_biseau", bis((Y_CRP[1], Z_CRP[1]), (Y_CRP_TOP[1], Z_CRP_TOP)), crp_l, "full", d,
         lambda: P.biseau(bis((Y_CRP[1], Z_CRP[1]), (Y_CRP_TOP[1], Z_CRP_TOP)), crp_l, Y_CRP[1], Y_CRP_TOP[1])),
        ("croupe_dessus", crt_l, int(round(2 * Z_CRP_TOP * d)), "full", d,
         lambda: P.dessus(crt_l, int(round(2 * Z_CRP_TOP * d)), Y_CRP_TOP[1], galon="r",
                          scales=th.get("scales", False))),
        ("epaule", ep_w, ep_h, "full", d, lambda: P.bande(ep_w, ep_h, Y_EP[0], Y_EP[1], "l")),
        ("epaule_biseau", bis((Y_EP[1], Z_EP[1]), (Y_EP_TOP[1], Z_EP_TOP[1])), ep_w, "full", d,
         lambda: P.biseau(bis((Y_EP[1], Z_EP[1]), (Y_EP_TOP[1], Z_EP_TOP[1])), ep_w, Y_EP[1], Y_EP_TOP[1])),
        ("epaule_dessus", ep_w, int(round((Z_EP_TOP[1] - Z_EP_TOP[0]) * d)) + 1, "full", d,
         lambda: P.dessus(ep_w, int(round((Z_EP_TOP[1] - Z_EP_TOP[0]) * d)) + 1, Y_EP_TOP[1])),
        ("poitrail", pt_w, pt_h, "full", d, lambda: P.epaule(pt_w, pt_h, Y_PT[0], Y_PT[1], galon="r", n_dags=2)),
        ("poitrail_int", pi_w, pi_h, "full", d, lambda: P.poitrail_int(pi_w, pi_h)),
        ("cou", cou_w, cou_h, "full", d, lambda: P.cou(cou_w, cou_h)),
        ("cou_crete", cou_w, int(round(3.5 * d)), "full", d,
         lambda: P.dessus(cou_w, int(round(3.5 * d)), 38.0, galon="b")),
        ("selle", 28, 28, "full", 4, lambda: P.selle(28, 28)),
        ("chanfrein_front", chf[0], chf[1], "full", dp, lambda: P.plaque(chf[0], chf[1], "r", ridge="h")),
        ("chanfrein_nez", chn[0], chn[1], "full", dp, lambda: P.plaque(chn[0], chn[1], "l", ridge="h")),
        ("chanfrein_aile", 44, 12, "full", dp, lambda: P.plaque(44, 12, "tl")),
        ("chanfrein_biseau", chf[0], 9, "full", dp, lambda: P.plaque(chf[0], 9, "b")),
        ("chanfrein_joue", 30, 9, "full", dp, lambda: P.plaque(30, 9, "bl")),
        ("garde", 12, 14, "full", dp, lambda: P.plaque(12, 14, "tlr")),
        ("lame", 14, 26, "full", 8, lambda: bd.plaque(14, 26, P.M, P.E, th["finish"], rims="tblr", key=aid + "la")),
        ("metal", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, P.M, P.E, th["finish"], rims="", key=aid + "m")),
        ("edge", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, P.E, P.E, "or", rims="", key=aid + "e")),
        ("gold", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, T, T, "or", rims="", key=aid + "g")),
        ("leather", 64, 8, "tile", 4, lambda: bd.leather_strap(64, 8, LE, aid + "l", stitch=mix(T, LE, 0.45))),
        ("bricole", 64, 8, "tile", 4, lambda: bd.leather_strap(64, 8, LE, aid + "b", stitch=mix(T, LE, 0.45),
                                                               studs=T, stud_step=7)),
        ("lining", 32, 32, "tile", 2, lambda: P.drap(32, 32, 16.0, mix(P.L, P.C, 0.5) * 0.6, var=0)),
        ("trim", 32, 8, "tile", 4, lambda: bd.galon_h(bd._rgba(32, 8, T), 0, 8, 0, 32, T, dots=False)),
        ("glow", 16, 16, "tile", 4, lambda: cl.glow(16, 16, G, aid + "w")),
        ("gemme", 8, 8, "full", 4, lambda: cl.gem(8, 8, GEM, aid + "gm")),
        ("anneau", 8, 8, "full", 4, lambda: ring_tex(T)),
    ]
    if th.get("glow"):
        regs.append(("motif_glow", 36, 36, "full", d, lambda: P.motif_glow(36)))
    extra = ATLAS_EXTRA.get(th["frontal"])
    if extra:
        regs += extra(aid, th)
    return regs


def ring_tex(T):
    a = np.zeros((8, 8, 4))
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(xx - 3.5, yy - 3.5)
    ring = (d > 1.6) & (d < 3.9)
    a[ring, :3] = T
    a[ring & (xx + yy < 7), :3] = mix(T, [255, 250, 225], 0.45)
    a[ring & (xx + yy > 8), :3] = T * 0.6
    a[ring, 3] = 255
    return a


def symbol_tex(mask, col, bg=None, n=16):
    """Petit symbole (fleuron du front...) sur fond transparent ou uni."""
    a = np.zeros((n, n, 4)) if bg is None else bd._rgba(n, n, bg)
    bd.big_motif(a, mask, n / 2, n / 2, col, outline=np.asarray(col, float) * 0.45)
    return a


def _ex_fleuron(aid, th):
    return [("fleuron", 16, 16, "full", 4, lambda: symbol_tex(mo.FLEUR_LYS, hexc(th["trim"])))]


def _ex_rameau(aid, th):
    return [("feuilles", 32, 32, "tile", 4, lambda: cl.leaves(32, 32, "fd")),
            ("fleur", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("e88ab8"), "fl1")),
            ("fleur2", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("f4f0e0"), "fl2"))]


def _ex_cristal(aid, th):
    return [("cristal", 16, 16, "tile", 4, lambda: cl.glow(16, 16, hexc(th["glow"]), "cr"))]


def _ex_lunettes(aid, th):
    return [("verre", 16, 16, "full", 4, lambda: cl.lens(16, 16, "lv")),
            ("laiton", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, hexc("c8963c"), hexc("c8963c"), "laiton", rims="",
                                                            key="la"))]


def _ex_event(aid, th):
    def grille():
        g = cl.glow(16, 16, hexc(th["glow"]), "gr")
        g[::3, :, :3] = hexc("2a1a10")
        return g
    return [("grille", 16, 16, "tile", 4, grille)]


def _ex_plumes(aid, th):
    def plume():
        pl = bd._rgba(16, 16, hexc("ece4cc"))
        pl[..., :3] *= np.linspace(1.05, 0.85, 16)[:, None, None]
        pl[:, 7:9, :3] = hexc("5a4a3a")
        pl[11:, :, :3] = hexc("2fb8a8")
        return pl
    return [("plume", 16, 16, "tile", 4, plume),
            ("pierre", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("8a8f84"), hexc("6a6658"), "pierre",
                                                            rims="", key="pi"))]


def _ex_boussole(aid, th):
    return [("boussole", 16, 16, "full", 4, lambda: symbol_tex(mo.ROSE_VENTS, hexc(th["trim"]), bg=hexc("1c1a1e")))]


def _ex_cornes(aid, th):
    return [("os", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("e2d4b2"), hexc("e2d4b2"), "os", rims="",
                                                        key="os"))]


def _ex_pointe(aid, th):
    return [("acier", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("a8b0ba"), hexc("a8b0ba"), "acier", rims="",
                                                           key="pt"))]


ATLAS_EXTRA = {"fleuron": _ex_fleuron, "rameau": _ex_rameau, "cristal": _ex_cristal, "lunettes": _ex_lunettes,
               "event": _ex_event, "plumes": _ex_plumes, "boussole": _ex_boussole, "cornes": _ex_cornes,
               "pointe": _ex_pointe}

ATLAS_SIZES = ((256, 256), (512, 256), (512, 512))


def build_atlas(aid, th):
    regs = sorted(regions(aid, th), key=lambda r: (-r[2], -r[1]))
    for w, h in ATLAS_SIZES:
        A = Atlas2(w, h, density=4)
        try:
            for name, rw, rh, mode, dens, _ in regs:
                A.alloc(name, rw, rh, mode=mode, density=dens)
        except ValueError:
            continue
        for name, rw, rh, mode, dens, paint in regs:
            A.paint(name, paint())
        return A
    raise ValueError("atlas trop petit pour %s" % aid)


# ---------------------------------------------------------------- la barde


class Armure:
    def __init__(self, aid):
        self.aid = aid
        self.th = THEMES[aid]
        self.atlas = build_atlas(aid, self.th)
        self.m = cl.Model("caravane_armure_" + aid, self.atlas, "caravane_armure_%s.png" % aid,
                          "../src/main/resources/assets/medievalships/textures/entity/caravane_armure_%s.png" % aid)
        self.m.rest = sq.rest_matrices()
        # groupes de premier niveau (os du cheval) ; origines = pivots (indicatifs, sans effet)
        for bone in ("Skull", "MainNeck1", "FrontLeft", "FrontRight", "Middle", "Base"):
            self.m.group(bone, sq.BY[bone][2])

    def groupe(self, bone):
        if bone not in self.m.groups:
            self.m.group(bone, sq.BY[bone][2])

    def oct_face(self, name, a, b0, b1, r, mats, zc=0.0):
        """Octogone posé sur le chanfrein (normale b)."""
        for k, ang in enumerate((0.0, 45.0)):
            FACE.box(self.m, "Skull", "%s%d" % (name, k), (a - r * 0.93, b0, zc - r * 0.93),
                     (a + r * 0.93, b1, zc + r * 0.93), mats, normal_spin=ang)

    # ------------------------------------------------------------ tête (os Skull) : chanfrein et bride
    def tete(self):
        m, B = self.m, "Skull"
        a0, a1, a2 = CH_A
        b0, b1 = CH_B
        zf, zn = CH_Z
        # front : plaque large ; nez : bande étroite et deux ailes qui s'affinent vers le bout
        FACE.box(m, B, "chanfrein_front", (a0, b0, -zf), (a1, b1, zf), {"all": "edge", "up": "chanfrein_front"})
        FACE.box(m, B, "chanfrein_nez", (a1, b0, -zn), (a2, b1, zn), {"all": "edge", "up": "chanfrein_nez"})
        ang = math.degrees(math.atan2(zf - zn, a2 - a1))
        L = math.hypot(a2 - a1, zf - zn)
        wid = 1.5

        def aile(sg, suf):
            # bord extérieur de (a1, zf) à (a2, zn) ; la plaque s'étend de wid vers le milieu, un peu sous la bande
            pa, pz = (a1 + a2) / 2, sg * (zf + zn) / 2
            na, nz = -(zf - zn) / L, -sg * (a2 - a1) / L         # normale vers le milieu
            ca, cz = pa + na * wid / 2, pz + nz * wid / 2
            FACE.box(m, B, "chanfrein_aile" + suf, (ca - L / 2, b0 - 0.01, cz - wid / 2),
                     (ca + L / 2, b1 - 0.05, cz + wid / 2),
                     {"all": "edge", "up": uv("chanfrein_aile", 0, 0, 1, 1, flip_v=sg > 0)},
                     normal_spin=-sg * ang)
        sides(aile)

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            # biseau du front (45 deg), au-dessus de l'arête du crâne, puis flanc du front jusqu'au-dessus de l'oeil
            zt = zf
            p0 = FACE.p(a0, b1, sg * zt)
            p1 = FACE.p(a0, b1 - 0.7, sg * (zt + 0.7))
            ax = FACE.vec(1, 0, 0)
            ea, eb = sorted((float(FACE.p(a0, 0, 0) @ ax), float(FACE.p(a1, 0, 0) @ ax)))
            slab(m, B, "chanfrein_biseau" + suf, p0, p1, ax, ea, eb, CH_BIS,
                 FACE.vec(0, 1, 0) + v3(0, 0, sg), uv("chanfrein_biseau", 0, 0, 1, 1), edge="edge", extend=0.05)
            (ja, jb, jz) = CH_JOUE
            z0, z1 = zr(sg, *jz)
            FACE.box(m, B, "chanfrein_joue" + suf, (ja[0], jb[0], z0), (ja[1], jb[1], z1),
                     {"all": "edge", o: uv("chanfrein_joue", 0, 0, 1, 1, flip_u=sg < 0), i: None})
            # garde-oreille : plaque dressée devant l'oreille
            z0, z1 = zr(sg, 1.2, 3.0)
            FACE.box(m, B, "garde_oreille" + suf, (0.4, b0, z0), (0.75, 0.95, z1),
                     {"all": "edge", "east": "garde", "west": "garde"})
            # bride : montant, muserolle (par-dessus la plaque), anneau de mors
            z0, z1 = zr(sg, 3.77, 3.97)
            FACE.strap(m, B, "montant" + suf, (4.5, -0.6), (9.0, -2.9), 0.55, z0, z1, "leather", extend=0.2)
            z0, z1 = zr(sg, 3.2, 3.45)
            FACE.box(m, B, "muserolle" + suf, (8.0, -4.4, z0), (8.7, b1, z1), "leather")
            z0, z1 = zr(sg, 3.45, 4.0)
            FACE.box(m, B, "mors" + suf, (8.9, -3.55, z0), (10.0, -2.45, z1), {"all": "gold", o: "anneau",
                                                                                 i: "anneau"})

        sides(cote)
        FACE.box(m, B, "muserolle", (8.0, b1, -3.45), (8.7, b1 + 0.2, 3.45), "leather")
        getattr(self, "frontal_" + self.th["frontal"])()

    # ornements du front (un par thème, posés sur la plaque : b >= CH_B[1])
    def frontal_fleuron(self):
        b = CH_B[1]
        FACE.box(self.m, "Skull", "fleuron", (1.6, b, -1.0), (3.6, b + 0.12, 1.0), {"all": None, "up": "fleuron"})
        FACE.box(self.m, "Skull", "fleuron_gemme", (2.95, b + 0.02, -0.3), (3.55, b + 0.3, 0.3),
                 {"all": "gold", "up": "gemme"})

    def frontal_pointe(self):
        m, B, b = self.m, "Skull", CH_B[1]
        self.oct_face("pointe_base", 2.8, b, b + 0.2, 0.75, "edge")
        FACE.box(m, B, "pointe", (2.5, b + 0.2, -0.32), (3.1, b + 0.9, 0.32), "acier")
        FACE.box(m, B, "pointe_bout", (2.67, b + 0.9, -0.13), (2.93, b + 1.6, 0.13), "acier")

    def frontal_rameau(self):
        m, B, b = self.m, "Skull", CH_B[1]
        FACE.box(m, B, "rameau", (CH_A[0], b, -2.9), (1.1, b + 0.3, 2.9), "feuilles")
        for k, z in enumerate((-1.9, 0.0, 1.9)):
            FACE.box(m, B, "rameau_fleur%d" % k, (0.45, b + 0.3, z - 0.3), (1.0, b + 0.5, z + 0.3),
                     "fleur" if k != 1 else "fleur2")

    def frontal_cristal(self):
        b = CH_B[1]
        self.oct_face("cristal_serti", 2.9, b, b + 0.2, 0.7, "edge")
        FACE.box(self.m, "Skull", "glow_cristal_front", (2.58, b + 0.15, -0.32), (3.22, b + 1.1, 0.32), "cristal",
                 normal_spin=45.0)

    def frontal_lunettes(self):
        """Lunettes de laiton relevées sur le front, reliées par une bride (ingénieur)."""
        m, B, b = self.m, "Skull", CH_B[1]

        def lun(sg, suf):
            z0, z1 = zr(sg, 0.35, 2.15)
            FACE.box(m, B, "lunette" + suf, (1.3, b, z0), (3.1, b + 0.45, z1), {"all": "laiton", "up": "verre"})
        sides(lun)
        FACE.box(m, B, "lunettes_bride", (1.9, b, -2.95), (2.5, b + 0.15, 2.95), "leather")

    def frontal_event(self):
        m, B, b = self.m, "Skull", CH_B[1]
        FACE.box(m, B, "frontal_plaque", (1.8, b, -1.25), (3.9, b + 0.15, 1.25), "edge")
        FACE.box(m, B, "glow_event_front", (2.1, b + 0.15, -0.9), (3.6, b + 0.2, 0.9), {"all": None, "up": "grille"})

    def frontal_plumes(self):
        m, B, b = self.m, "Skull", CH_B[1]

        def plume(sg, suf):
            z0, z1 = zr(sg, 3.8, 4.02)
            FACE.box(m, B, "plume" + suf, (0.2, -0.3, z0), (1.0, 2.9, z1), "plume", spin=-10.0)
        sides(plume)
        self.oct_face("pierre_front", 2.9, b, b + 0.2, 0.75, "pierre")
        FACE.box(m, B, "pierre_front_gemme", (2.62, b + 0.2, -0.28), (3.18, b + 0.42, 0.28),
                 {"all": "pierre", "up": "gemme"})

    def frontal_boussole(self):
        b = CH_B[1]
        self.oct_face("boussole_cercle", 2.9, b, b + 0.15, 0.95, "gold")
        FACE.box(self.m, "Skull", "boussole", (2.05, b + 0.15, -0.85), (3.75, b + 0.2, 0.85),
                 {"all": None, "up": "boussole"})

    def frontal_cornes(self):
        """Cornes d'os vers l'arrière depuis les tempes (chasseur de dragons)."""
        m, B = self.m, "Skull"

        def corne(sg, suf):
            start = FACE.p(-0.9, -1.7, 4.1 * sg)
            for k, (deg, ln, w) in enumerate(((50.0, 1.6, 0.8), (30.0, 1.3, 0.6), (15.0, 1.0, 0.4))):
                fr = Frame(start, deg)
                fr.box(m, B, "corne%d%s" % (k, suf), (-0.15, -w / 2, -w / 2), (ln, w / 2, w / 2), "os")
                start = fr.p(ln - 0.15, 0.0, 0.0)
        sides(corne)

    # ------------------------------------------------------------ encolure (MainNeck1) : couvre-crinière ou lames
    def cou(self):
        m, B = self.m, "MainNeck1"
        a0, a1 = A_COU
        depth = -min(b for _, _, b in neck_slices()) + B_COU_TOP
        lames = self.th["cou"] == "lames"

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            z0, z1 = zr(sg, *(Z_COU_G if sg < 0 else Z_COU_D))
            for k, (s0, s1, b) in enumerate(neck_slices()):
                if lames:
                    # lames imbriquées une sur deux (les impaires par-dessus leurs voisines) : à plat sur le
                    # couvre-cou, les lames du bas ne débordent pas vers le poitrail quand l'épaule monte au galop
                    dz = 0.04 * (k % 2) * sg
                    NECK.box(m, B, "crinet%s%d" % (suf, k), (s0 - (0.2 if k else 0.0), b, z0 + dz),
                             (s1 + 0.04, B_COU_TOP, z1 + dz),
                             {"all": "edge", o: "lame", i: None})
                    continue
                mats = {"all": "lining", o: uv("cou", (s0 - a0) / (a1 - a0), 0, (s1 - a0) / (a1 - a0),
                                               (B_COU_TOP - b) / depth, flip_u=sg < 0), "up": "trim", "down": "trim"}
                if k == 0:
                    mats["west"] = "trim"
                if k == N_COU - 1:
                    mats["east"] = "trim"
                NECK.box(m, B, "cou%s%d" % (suf, k), (s0, b, z0), (s1, B_COU_TOP, z1), mats)

        sides(cote)
        # crête (à gauche des crins, qui tombent à droite)
        NECK.box(m, B, "cou_crete", (a0 + 0.4, 0.05, -Z_COU_G[1]), (a1, 0.3, -0.15),
                 {"all": "trim", "up": "edge" if lames else "cou_crete"})

    # ------------------------------------------------------------ garrot, épaules, poitrail, bricole
    def epaules(self):
        m = self.m

        def cote(sg, suf):
            B = "FrontLeft" if sg < 0 else "FrontRight"
            o, i = out_face(sg), in_face(sg)
            # panneau d'épaule (sous le flanc du caparaçon)
            boxz(m, B, "epaule" + suf, X_EP[0], X_EP[1], Y_EP[0], Y_EP[1], sg, *Z_EP,
                 {"all": "trim", o: uv("epaule", 0, 0, 1, 1, flip_u=sg < 0), i: "lining", "up": None})
            slab(m, B, "epaule_biseau" + suf, v3(0, Y_EP[1], sg * Z_EP[1]), v3(0, Y_EP_TOP[1], sg * Z_EP_TOP[1]),
                 v3(1, 0, 0), X_EP[0], X_EP[1], 0.25, v3(0, 1, sg), uv("epaule_biseau", 0, 0, 1, 1), "lining", "trim",
                 extend=0.1)
            boxz(m, B, "epaule_dessus" + suf, X_EP[0], X_EP[1], Y_EP_TOP[0], Y_EP_TOP[1], sg, *Z_EP_TOP,
                 {"all": "trim", "up": "epaule_dessus", "down": "lining"})
            # poitrail : devant fendu au milieu (pas de coin jusqu'au flanc : l'épaule tourne trop dans les virages)
            boxz(m, B, "poitrail" + suf, X_PT[0], X_PT[1], Y_PT[0], Y_PT[1], sg, Z_PT[1], Z_PT[2],
                 {"all": "trim", "west": uv("poitrail", 0, 0, 1, 1, flip_u=sg > 0), "east": "lining"})
            boxz(m, B, "poitrail_int" + suf, X_PT[0], X_PT[1], Y_PT_INT, Y_PT_INT_TOP, sg, Z_PT[0], Z_PT[1],
                 {"all": "trim", "west": uv("poitrail_int", 0, 0, 1, 1, flip_u=sg > 0), "east": "lining"})
            # bricole : bande de cuir devant le poitrail, autour du coin et le long de l'épaule
            y0, y1 = Y_BRICOLE
            boxz(m, B, "bricole" + suf, X_PT[0] - 0.25, X_PT[0], y0, y1, sg, Z_PT[0], Z_PT[2],
                 {"all": "leather", "west": "bricole", "east": None})
            p0, p1 = np.array([X_PT[0], sg * Z_PT[2]]), np.array([X_COIN, sg * Z_EP[1]])
            d = p1 - p0
            n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * 0.25
            if n[0] > 0:
                n = -n                                          # vers l'avant et le dehors
            slab(m, B, "bricole_coin" + suf, v3(p0[0] + n[0], 0, p0[1] + n[1]), v3(p1[0] + n[0], 0, p1[1] + n[1]),
                 v3(0, 1, 0), y0, y1, 0.25, v3(-1, 0, 2 * sg), "bricole", None, "leather", extend=0.1)

        sides(cote)

    # ------------------------------------------------------------ flancs et pans (Middle)
    def flancs(self):
        """Flanc fixe des épaules à la croupe et bas en N_PAN bandes (pan_*) par flanc : une seule texture pour le
        flanc et ses bandes (un seul tissu, le motif et les plis continus), voisines sur deux sous-couches."""
        m = self.m
        x0, x1 = X_CAP
        yt, yb = Y_CAP[1], Y_PAN[0]
        U = lambda x: (x - x0) / (x1 - x0)  # noqa: E731
        V = lambda y: (yt - y) / (yt - yb)  # noqa: E731
        half = (Z_PAN[1] - Z_PAN[0]) / 2

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            fl = sg < 0
            boxz(m, "Middle", "caparacon" + suf, x0, x1, Y_CAP[0], Y_CAP[1], sg, *Z_CAP,
                 {"all": "trim", o: uv("flanc", 0, 0, 1, V(Y_CAP[0]), flip_u=fl), i: "lining", "down": "lining"})
            for k, (px0, px1) in enumerate(pan_xs()):
                lz = (Z_PAN[0], Z_PAN[0] + half) if k % 2 == 0 else (Z_PAN[0] + half, Z_PAN[1])
                za, zb = zr(sg, *lz)
                yb = pan_bottom((px0 + px1) / 2)
                mats = {"all": None, o: uv("flanc", U(px0), V(Y_PAN[1]), U(px1), V(yb), flip_u=fl), i: "pan_in"}
                m.cube("Middle", "pan%s%d" % (suf, k), (px0, yb, za), (px1, Y_PAN[1], zb), mats,
                       origin=((px0 + px1) / 2, Y_PAN[1], (za + zb) / 2))
            if self.th.get("glow"):
                r = 18 / D_DRAP
                cx, cy = MOTIF_C
                z = Z_CAP[1]
                boxz(m, "Middle", "glow_motif" + suf, cx - r, cx + r, cy - r, cy + r, sg, z + 0.004, z + 0.012,
                     {"all": None, o: uv("motif_glow", 0, 0, 1, 1, flip_u=fl)})

        sides(cote)

    # ------------------------------------------------------------ dos (Middle) et selle
    def dos(self):
        m = self.m
        xa, xb = X_DOS
        sides(lambda sg, suf: slab(m, "Middle", "dos_biseau" + suf, v3(0, Y_CAP[1], sg * Z_CAP[1]),
                                   v3(0, Y_DOS[1], sg * Z_DOS), v3(1, 0, 0), xa, xb, 0.25, v3(0, 1, sg),
                                   uv("dos_biseau", 0, 0, 1, 1), "lining", "trim", extend=0.12))
        m.cube("Middle", "dos", (xa, Y_DOS[0], -Z_DOS), (xb, Y_DOS[1], Z_DOS),
               {"all": "trim", "up": "dos", "down": "lining"})

    def selle(self):
        """Selle basse de tournoi : siège, pommeau, troussequin, quartiers sur le haut des biseaux."""
        m = self.m
        y = Y_DOS[1]
        m.cube("Middle", "selle", (-2.4, y, -3.3), (1.9, y + 0.45, 3.3), {"all": "leather", "up": "selle"})
        m.cube("Middle", "selle_pommeau", (-3.2, y, -2.3), (-2.4, y + 1.2, 2.3), {"all": "leather", "west": "selle"},
               rotation=(0, 0, 8), origin=(-2.8, y, 0))
        m.cube("Middle", "selle_troussequin", (1.9, y, -3.3), (2.8, y + 1.35, 3.3), {"all": "leather", "east": "selle"},
               rotation=(0, 0, -8), origin=(2.35, y, 0))
        sides(lambda sg, suf: boxz(m, "Middle", "selle_quartier" + suf, -2.3, 1.8, y, y + 0.18, sg, 3.3, 5.9,
                                   {"all": "leather", "up": "selle"}))

    # ------------------------------------------------------------ housse de croupe (Base)
    def croupe(self):
        m = self.m
        x0, x1 = X_CRP

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            boxz(m, "Base", "croupe" + suf, x0, x1, Y_CRP[0], Y_CRP[1], sg, *Z_CRP,
                 {"all": "trim", o: uv("croupe_cote", 0, 0, 1, 1, flip_u=sg < 0), i: "lining", "up": None})
            slab(m, "Base", "croupe_biseau" + suf, v3(0, Y_CRP[1], sg * Z_CRP[1]), v3(0, Y_CRP_TOP[1], sg * Z_CRP_TOP),
                 v3(1, 0, 0), x0, x1, 0.25, v3(0, 1, sg), uv("croupe_biseau", 0, 0, 1, 1), "lining", "trim",
                 extend=0.12)

        sides(cote)
        m.cube("Base", "croupe_dessus", (x0, Y_CRP_TOP[0], -Z_CRP_TOP), (X_CRP_TOP, Y_CRP_TOP[1], Z_CRP_TOP),
               {"all": "trim", "up": "croupe_dessus", "down": "lining"})

    def build(self):
        self.tete()
        self.cou()
        self.epaules()
        self.flancs()
        self.dos()
        self.selle()
        self.croupe()
        if self.th.get("yeux"):
            self.yeux_glow(self.th["yeux"])
        if self.th.get("sabots"):
            self.sabots_glow()
        return self

    def save(self):
        aid = self.aid
        png = os.path.join(cl.ASSETS, "textures/entity/caravane_armure_%s.png" % aid)
        self.atlas.save(png)
        path = os.path.join(cl.ASSETS, "models/entity/caravane_armure_%s.bbmodel" % aid)
        self.m.save(path)
        bb = os.path.join(cl.ROOT, "blockbench/caravane_armure_%s.bbmodel" % aid)
        shutil.copyfile(path, bb)
        return self.m.count()

    def quads(self):
        return sum(1 for e in self.m.elements for f in e["faces"].values() if f["texture"] is not None)

    # ------------------------------------------------------------ lueurs de thème
    SABOTS = {"HoofFrontLeft": (-11.25, -7.75, -5.5, -2.0), "HoofFrontRight": (-11.25, -7.75, 2.0, 5.5),
              "HoofBackLeft": (11.25, 14.75, -5.25, -1.75), "HooftBackRight": (11.25, 14.75, 1.75, 5.25)}
    NOM_JAMBE = {"HoofFrontLeft": "av_g", "HoofFrontRight": "av_d", "HoofBackLeft": "ar_g", "HooftBackRight": "ar_d"}

    def sabots_glow(self, y=(0.05, 0.6), c=0.08, t=0.2):
        """Cerclage lumineux des sabots (devant et côtés : l'arrière du sabot frôle le canon quand il se plie)."""
        m = self.m
        for bone, (x0, x1, z0, z1) in self.SABOTS.items():
            self.groupe(bone)
            n = self.NOM_JAMBE[bone]
            X0, X1, Z0, Z1 = x0 - c, x1 + c, z0 - c, z1 + c
            m.cube(bone, "glow_sabot_devant_" + n, (X0 - t, y[0], Z0 - t), (X0, y[1], Z1 + t), "glow")
            m.cube(bone, "glow_sabot_gauche_" + n, (X0, y[0], Z0 - t), (X1 - 0.6, y[1], Z0), "glow")
            m.cube(bone, "glow_sabot_droite_" + n, (X0, y[0], Z1), (X1 - 0.6, y[1], Z1 + t), "glow")

    def yeux_glow(self, taille=1.0):
        """Yeux lumineux : décalques émissifs posés sur l'oeil (os Skull)."""
        m = self.m
        d = (1.0 - taille) / 2

        def oeil(sg, suf):
            z0, z1 = zr(sg, 3.14, 3.24)
            FACE.box(m, "Skull", "glow_oeil" + suf, (2.35 + d, -2.6 + d, z0), (3.15 - d, -1.6 - d, z1),
                     {"all": None, out_face(sg): "glow"})
        sides(oeil)


def main():
    ids = sys.argv[1:] or list(THEMES)
    for aid in ids:
        a = Armure(aid).build()
        n = a.save()
        print("caravane_armure_%s : %d cubes, %d quads, texture %dx%d" % (aid, n, a.quads(), a.atlas.w, a.atlas.h))


if __name__ == "__main__":
    main()
