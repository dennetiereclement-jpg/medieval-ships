"""bataille_tente_commandement_<etat> (1.41.0, groupe M, 13 variantes) : tente de COMMANDEMENT fonctionnelle.

Silhouette : grande marquise rectangulaire a NEF SURELEVEE (faitiere haute a 5,3 blocs sur deux mats porte-fanion qui
percent la toile, claire-voie rayee sous un lambrequin festonne a ourlet dore) et BAS-COTES (appentis plus bas devant et
derriere, lambrequin festonne a ourlet dore a l'avant-toit), pignons verticaux au profil de basilique ; toile rayee
principale / secondaire a coutures, bandes de renfort et ourlet dore ; poteaux equarris a chapiteau, grands poteaux de
porte a fer de lance et fanions, haubans de corde tendus jusqu'a des piquets ; grande entree avant a rideaux retrousses,
porte laterale droite a rideau.
Dedans : grande table de strategie (plateau de bois sombre, pieds tournes a bagues de laiton) couverte d'une nappe de la
faction (pans a BLASON devant et derriere), grande carte deroulee a rouleaux, figurines de troupes en cinq couleurs
(pions, cavaliers, drapeaux), dague plantee, compas, encrier, parchemins, livre, bougies ; fauteuil du general et
chaises (sieges utilisables) ; deux grandes bannieres de faction sur hampes au fond, coffre de guerre, armoire a
documents, tonneau de cartes roulees ; chevalet a carte epinglee a gauche ; pupitre du scribe et tabouret a droite ;
mannequin d'armure, caisses ; grand tapis ; quatre lanternes suspendues a la faitiere (sway_, glow) ; places de PNJ
(general, officiers, cartographe, scribe, gardes). Allees >= 2 blocs autour de la table, hauteur libre >= 2,6.
Etats : intacte ; endommagee (toile trouee, poteau de porte brise et pan affaisse, table effondree d'un bout, chaises
renversees, armoire couchee, figurines et papiers au sol, une lanterne tombee, banniere dechiree) ; detruite (nef
effondree drapee bas sur la table, mat brise, l'autre couche, pans de toile au sol, debris, materiel abandonne).
    python3 tools/bataille/generate_bataille_tente_commandement.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_m as bm  # noqa: E402

P = bm.P
KIND = "commandement"
C = bm.CMD
XW, ZD, ZN, YE, YB, YN, YR = (C[k] for k in ("XW", "ZD", "ZN", "YE", "YB", "YN", "YR"))
XK = 3.5                          # mats de faitiere (x = +-XK, z = 0)
XDOOR = 1.55                      # demi-largeur de l'entree avant
ZDOOR = 0.8                       # demi-largeur de la porte laterale droite
TBL = (-1.3, -0.8, 1.3, 0.8)      # table de strategie (x0, z0, x1, z1)
TH = 0.92
INSIDE = [(-XW + 0.05, -ZD + 0.05), (XW - 0.05, -ZD + 0.05), (XW - 0.05, ZD - 0.05), (-XW + 0.05, ZD - 0.05)]
LAMPS = ((-0.75, 0.0), (0.75, 0.0), (-2.45, 0.0), (2.45, 0.0))


def roof_y(z):
    """Hauteur du dessus de la toile a la profondeur z (intacte)."""
    a = abs(z)
    if a <= ZN:
        return YR - (YR - YN) * a / ZN
    return YB - (YB - YE) * (a - ZN) / (ZD - ZN)


def canvas(m, r, st):
    """Toiles de la marquise (intacte / endommagee)."""
    d = st == "endommagee"
    R_, RI = ("cut_roof_d", "cut_roof_in_d") if d else ("cut_roof", "cut_roof_in")
    SW, SWI = ("cut_swall_d", "cut_swall_in_d") if d else ("cut_swall", "cut_swall_in")
    WG, WGI = ("cut_wing_d", "cut_wing_in_d") if d else ("cut_wing", "cut_wing_in")
    GB, GBI = ("cut_gable_d", "cut_gable_in_d") if d else ("cut_gable", "cut_gable_in")
    VA, VB = ("cut_val_gda", "cut_val_gdb") if d else ("cut_val_ga", "cut_val_gb")
    xo = XW + 0.12
    # nef : deux versants de la faitiere a l'avant-toit de la nef
    bm.slope_roof(m, r, "nef_av", -xo, xo, (0.0, YR), (ZN + 0.06, YN - 0.035), R_, RI, 5)
    bm.slope_roof(m, r, "nef_ar", -xo, xo, (0.0, YR), (-ZN - 0.06, YN - 0.035), R_, RI, 5)
    # claire-voie rayee et lambrequin festonne de la nef
    for sz, nm in ((1, "av"), (-1, "ar")):
        bm.wall_x(m, r, "clairevoie_" + nm, -XW, XW, sz * ZN, YB - 0.03, YN - 0.02, WG, WGI, 5, -sz)
        bm.valance_x(m, r, "lambrequin_nef_" + nm, -xo, xo, YN + 0.02, sz * (ZN + 0.07), 0.32, (VA, VB), 10, out=sz)
    # bas-cotes : appentis de la claire-voie a l'avant-toit
    if d:
        # pan avant droit affaisse (poteau de porte brise) : le troncon x > 1.6 descend
        bm.slope_roof(m, r, "bas_av", -xo, 1.6, (ZN - 0.02, YB + 0.02), (ZD + 0.1, YE - 0.03), R_, RI, 3)
        top, bot = np.array([0.0, YB + 0.02, ZN - 0.02]), np.array([0.0, YE - 0.55, ZD + 0.1])
        up = top - bot
        Rm = bm.basis((1.0, 0, 0), up)
        Rm = bm.rot(z=-7) @ Rm
        L = float(np.linalg.norm(up))
        for i, xc in enumerate((2.45, 4.15)):
            c = np.array([xc, (top[1] + bot[1]) / 2 - (xc - 1.6) * 0.06, (top[2] + bot[2]) / 2])
            m.sprite(r, "bas_av_aff_%d" % i, tuple(c), 1.72, L, Rm, R_)
            N = Rm[:, 2] if Rm[1, 2] > 0 else -Rm[:, 2]
            m.sprite(r, "bas_av_aff_%d_dessous" % i, tuple(c - N * 0.03), 1.72, L, Rm, RI)
    else:
        bm.slope_roof(m, r, "bas_av", -xo, xo, (ZN - 0.02, YB + 0.02), (ZD + 0.1, YE - 0.03), R_, RI, 5)
    bm.slope_roof(m, r, "bas_ar", -xo, xo, (-ZN + 0.02, YB + 0.02), (-ZD - 0.1, YE - 0.03), R_, RI, 5)
    # lambrequins de l'avant-toit (devant, derriere)
    for sz, nm in ((1, "av"), (-1, "ar")):
        xe, nv = (xo, 10) if not (d and sz > 0) else (1.6, 6)
        bm.valance_x(m, r, "lambrequin_" + nm, -xo, xe, YE + 0.01, sz * (ZD + 0.14), 0.36, (VA, VB), nv, out=sz)
    # pignons au profil de basilique
    for sx, nm in ((-1, "g"), (1, "d")):
        hgt = YR - YE
        m.plane_zy(r, "pignon_" + nm, -ZD, YE, ZD, YR, sx * (XW + 0.0), GB)
        m.plane_zy(r, "pignon_%s_dedans" % nm, -ZD, YE, ZD, YR, sx * (XW - 0.03), GBI)
        _ = hgt
    # parois : avant (entree au milieu), fond, cotes (porte a droite)
    y0, y1 = 0.02, YE - 0.02
    bm.wall_x(m, r, "paroi_av_g", -XW, -XDOOR, ZD, y0, y1, SW, SWI, 3, -1)
    if d:
        bm.wall_x(m, r, "paroi_av_d", XDOOR, XW, ZD, y0, y1 - 0.5, SW, SWI, 3, -1)
    else:
        bm.wall_x(m, r, "paroi_av_d", XDOOR, XW, ZD, y0, y1, SW, SWI, 3, -1)
    bm.wall_x(m, r, "paroi_ar", -XW, XW, -ZD, y0, y1, SW, SWI, 8, 1)
    bm.wall_z(m, r, "paroi_g", -ZD, ZD, -XW, y0, y1, SW, SWI, 6, 1)
    bm.wall_z(m, r, "paroi_d0", -ZD, -ZDOOR, XW, y0, y1, SW, SWI, 3, -1)
    bm.wall_z(m, r, "paroi_d1", ZDOOR, ZD, XW, y0, y1, SW, SWI, 3, -1)
    # rideaux : entree avant retroussee, porte laterale (un pan qui pend, un pan retrousse)
    m.plane_xy(r, "rideau_av_g", -XDOOR - 0.02, 0.03, -XDOOR + 0.78, YE - 0.06, ZD + 0.06, "cut_curtain")
    m.plane_xy(r, "rideau_av_d", XDOOR - 0.78, 0.03, XDOOR + 0.02, YE - 0.06, ZD + 0.06, "cut_curtain", flip=True)
    m.plane_zy(r, "rideau_lat_0", 0.0, 0.05, ZDOOR + 0.02, YE - 0.06, XW + 0.06,
               "cut_curtain_free_d" if d else "cut_curtain_free")
    m.plane_zy(r, "rideau_lat_1", -ZDOOR - 0.02, 0.03, -ZDOOR + 0.62, YE - 0.06, XW + 0.06, "cut_curtain", flip=True)


def frame_posts(m, r, st, broken=False):
    """Poteaux, faitiere, mats porte-fanion, haubans."""
    d = st == "endommagee"
    # faitiere (perche au-dessus de la toile) et ses bouts dores
    bm.rod(m, r, "faitiere", (-XW - 0.2, YR + 0.06, 0.0), (XW + 0.2, YR + 0.06, 0.0), w=0.12, mat="beam_h")
    for sx in (-1, 1):
        m.box(r, "faitiere_bout_%d" % (sx > 0), sx * (XW + 0.2) - 0.07, YR - 0.01, -0.07, sx * (XW + 0.2) + 0.07,
              YR + 0.13, 0.07, "gold")
    # mats de faitiere : percent la toile, fleuron et fanion
    for i, sx in enumerate((-1, 1)):
        bm.mast(m, r, "mat_%d" % i, sx * XK, 0.0, YR + 0.55, w=0.2)
        bm.pennant(m, "fanion_mat_%d" % i, (sx * XK + 0.1, YR + 0.52, 0.0), 2 * i, length=1.0, h=0.42)
    # grands poteaux de porte (fer de lance, fanion)
    for i, sx in enumerate((-1, 1)):
        if d and sx > 0:
            continue
        bm.post(m, r, "poteau_porte_%d" % i, sx * (XDOOR + 0.1), ZD + 0.14, 4.05, w=0.24, cap_y=YE - 0.12,
                finial="spear", collars=(1.3, 3.3))
        bm.pennant(m, "fanion_porte_%d" % i, (sx * (XDOOR + 0.1) + 0.12, 3.98, ZD + 0.14), 4 + 2 * i, length=0.9, h=0.38)
    # poteaux d'angle et intermediaires (au droit des parois, dehors)
    posts = [(-XW - 0.1, ZD + 0.1), (XW + 0.1, ZD + 0.1), (-XW - 0.1, -ZD - 0.1), (XW + 0.1, -ZD - 0.1),
             (-XK, ZD + 0.12), (XK, ZD + 0.12), (-XK, -ZD - 0.12), (XK, -ZD - 0.12), (-XDOOR - 0.1, -ZD - 0.12),
             (XDOOR + 0.1, -ZD - 0.12)]
    for i, (x, z) in enumerate(posts):
        if d and i == 1:
            continue
        bm.post(m, r, "poteau_%d" % i, x, z, YE + 0.24, w=0.22, cap_y=YE - 0.16, finial="knob")
    # poteaux des pignons (porte laterale a droite)
    for i, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        bm.post(m, r, "poteau_pignon_%d" % i, sx * (XW + 0.12), sz * (ZDOOR + 0.12), YN + 0.25, w=0.2, cap_y=YE - 0.16,
                finial="knob")
    # haubans tendus jusqu'aux piquets
    gy = []
    for i, (x, z) in enumerate(posts[:8]):
        if d and i == 1:
            continue
        sx = 1 if x > 0 else -1
        sz = 1 if z > 0 else -1
        if i < 4:
            gy.append(("hauban_%d" % i, (x + sx * 0.1, YE + 0.1, z + sz * 0.1), x + sx * 0.75, z + sz * 0.95, 30 * sx))
        else:
            gy.append(("hauban_%d" % i, (x, YE + 0.1, z + sz * 0.1), x + sx * 0.25, z + sz * 1.05, 10))
    for sx in (-1, 1):
        gy.append(("hauban_faite_%d" % (sx > 0), (sx * (XW + 0.3), YR + 0.1, 0.0), sx * (XW + 1.0), 0.0, 0))
    for i, sx in enumerate((-1, 1)):
        if d and sx > 0:
            continue
        gy.append(("hauban_porte_%d" % i, (sx * (XDOOR + 0.24), 3.7, ZD + 0.16), sx * (XDOOR + 0.45), ZD + 1.15, 15))
    for nm, a, sx_, sz_, yw in gy:
        bm.guy(m, nm, a, sx_, sz_, yaw=yw, chain=nm.startswith("hauban_porte"))
    if d:
        # poteau de porte droit BRISE : moignon eclate, moitie haute couchee en travers devant l'entree
        x, z = XDOOR + 0.1, ZD + 0.14
        m.beam(r, "poteau_porte_brise", x - 0.12, 0.0, z - 0.12, x + 0.12, 1.25, z + 0.12)
        m.box(r, "poteau_porte_brise_socle", x - 0.16, 0.0, z - 0.16, x + 0.16, 0.16, z + 0.16, {"all": "iron", "-y": None})
        for k, (dx, dz, hh) in enumerate(((-0.06, -0.06, 0.16), (0.05, 0.04, 0.24), (0.06, -0.07, 0.1))):
            m.box(r, "poteau_porte_eclat_%d" % k, x + dx - 0.035, 1.25, z + dz - 0.035, x + dx + 0.035, 1.25 + hh,
                  z + dz + 0.035, "beam_v")
        with m.prop("poteau_porte_chute"):
            m.box(r, "poteau_porte_chute", 2.0, 0.0, ZD + 0.75, 4.6, 0.24, ZD + 0.99,
                  {"all": "beam_h", "+x": "end", "-x": "end"}, rot=bm.rot(y=-14, z=4))
        bm.ground_prop(m, "poteau_porte_chute")
        # poteau d'angle avant droit penche
        with m.prop("poteau_angle_penche"):
            m.box(r, "poteau_angle_penche", XW - 0.01, 0.0, ZD - 0.01, XW + 0.21, YE + 0.05, ZD + 0.21,
                  {"all": "beam_v", "+y": "end", "-y": "end"}, rot=bm.rot(z=-16, x=8))
        bm.ground_prop(m, "poteau_angle_penche")


def interior(m, r, st, rng):
    """Mobilier et objets de l'interieur ; renvoie (seats, npc, sources)."""
    d = st == "endommagee"
    seats, npc, src = [], [], []
    x0, z0, x1, z1 = TBL
    # --- table de strategie, nappe a blason, carte, figurines
    if d:
        fr = bm.Frame((x1 - 0.1, 0.0, 0.0), bm.rot(z=-14))       # bout droit effondre (pieds droits brises)
        bm.big_table(m, r, "table", (x0, z0), (x1, z1), h=TH, frame=fr, legs=(True, False, True, False))
        with m.prop("table_pied_brise"):
            m.box(r, "table_pied_brise", 1.7, 0.0, -1.05, 2.45, 0.11, -0.94, {"all": "planks_dk_v", "+x": "end", "-x": "end"},
                  rot=bm.rot(y=20))
        top = TH + 0.003
        m.box(r, "nappe", x0 + 0.05, top, z0 + 0.05, x1 - 0.05, top + 0.01, z1 - 0.05,
              {"all": None, "+y": "runner_top"}, frame=fr)
        m.box(r, "carte", -0.95, top + 0.012, -0.5, 0.15, top + 0.024, 0.55, {"all": None, "+y": "map_big"}, frame=fr)
        # carte glissee et pions au sol
        with m.prop("carte_sol"):
            m.box(r, "carte_sol", 1.35, 0.0, -0.35, 2.25, 0.012, 0.3, {"all": "paper", "+y": "map_big", "-y": None},
                  rot=bm.rot(y=-18, x=3))
        bm.ground_prop(m, "carte_sol")
        figs = [(1.5, 0.45, "fig_r"), (1.75, 0.75, "fig_b"), (2.1, 0.55, "fig_r"), (1.3, 0.95, "fig_w"),
                (2.35, -0.6, "fig_v"), (1.95, 1.05, "fig_b"), (0.95, 1.3, "fig_k")]
        for i, (x, z, mt) in enumerate(figs):
            with m.prop("pion_sol_%d" % i):
                m.box(r, "pion_sol_%d" % i, x - 0.05, 0.0, z - 0.022, x + 0.05, 0.044, z + 0.022, mt,
                      rot=bm.rot(y=rng.uniform(0, 180), x=4))
        for i, (x, z, c_) in enumerate(((-0.6, 0.1, "fig_r"), (-0.4, 0.25, "fig_r"), (-0.2, -0.2, "fig_b"),
                                        (-0.75, -0.25, "fig_b"))):
            p_ = fr.apply((x, top + 0.024, z))
            with m.prop("pion_%d" % i):
                m.box(r, "pion_%d" % i, -0.022, 0, -0.022, 0.022, 0.08, 0.022, c_, frame=bm.Frame((0, 0, 0), bm.rot(z=-14)))
                bm.shift_prop(m, "pion_%d" % i, p_)
    else:
        bm.big_table(m, r, "table", (x0, z0), (x1, z1), h=TH)
        top = TH + 0.003
        m.plane_xz(r, "nappe", x0 + 0.04, z0 + 0.04, x1 - 0.04, z1 - 0.04, top, "runner_top")
        for sz in (1, -1):
            zz = sz * (z1 + 0.012)
            m.plane_xy(r, "nappe_pan_%d" % (sz > 0), -0.48, TH - 0.42, 0.48, top, zz, "cut_runner", flip=sz < 0)
        m.box(r, "carte", -0.98, top, -0.56, 0.98, top + 0.022, 0.56, {"all": "paper", "+y": "map_big", "-y": None})
        for sx in (-1, 1):
            m.box(r, "carte_rouleau_%d" % (sx > 0), sx * 1.0 - 0.04, top, -0.6, sx * 1.0 + 0.04, top + 0.08, 0.6,
                  {"all": "paper", "+z": "end", "-z": "end"})
        yt = top + 0.022
        army = [(-0.7, -0.3, "fig_r", "pion"), (-0.58, -0.3, "fig_r", "pion"), (-0.46, -0.3, "fig_r", "pion"),
                (-0.64, -0.14, "fig_r", "pion"), (-0.52, -0.14, "fig_r", "pion"), (-0.3, -0.38, "fig_r", "cavalier"),
                (-0.82, -0.2, "fig_r", "drapeau"),
                (0.55, 0.22, "fig_b", "pion"), (0.67, 0.22, "fig_b", "pion"), (0.61, 0.36, "fig_b", "pion"),
                (0.4, 0.3, "fig_b", "cavalier"), (0.8, 0.3, "fig_b", "drapeau"),
                (0.1, -0.35, "fig_v", "pion"), (0.22, -0.32, "fig_v", "pion"), (-0.2, 0.32, "fig_k", "pion"),
                (0.25, 0.42, "fig_w", "pion")]
        for i, (x, z, mt, kd) in enumerate(army):
            bm.figurine(m, m.detail, "figurine_%d" % i, x, z, yt, mt, kd, yaw=rng.uniform(-30, 30))
        with m.prop("dague"):
            fd_ = bm.Frame((0.03, yt, 0.06), bm.rot(z=8))
            m.box(r, "dague_lame", 0.012, yt, 0.045, 0.044, yt + 0.17, 0.07, {"all": "steel_s", "+z": "blade", "-z": "blade"},
                  frame=fd_)
            m.box(r, "dague_garde", -0.03, yt + 0.17, 0.035, 0.09, yt + 0.195, 0.08, "brass", frame=fd_)
            m.box(r, "dague_fusee", 0.01, yt + 0.195, 0.042, 0.046, yt + 0.28, 0.073, "leather", frame=fd_)
        with m.prop("compas"):
            m.box(m.detail, "compas_0", 0.3, yt, -0.2, 0.32, yt + 0.012, 0.0, "brass", rot=bm.rot(y=20))
            m.box(m.detail, "compas_1", 0.36, yt, -0.2, 0.38, yt + 0.012, 0.0, "brass", rot=bm.rot(y=-10))
        with m.prop("encrier"):
            m.box(r, "encrier", 1.08, top, 0.35, 1.18, top + 0.08, 0.45, {"all": "iron", "+y": "end"})
            m.box(m.detail, "plume", 1.12, top + 0.06, 0.38, 1.13, top + 0.26, 0.4, "paper", rot=bm.rot(z=-18))
        with m.prop("parchemin_0"):
            bm.scroll(m, r, "parchemin_0", (1.12, top, -0.3), 0.34, yaw=75, ribbon=False)
        with m.prop("parchemin_1"):
            bm.scroll(m, r, "parchemin_1", (-1.12, top, 0.32), 0.3, yaw=100, ribbon=False)
        with m.prop("livre"):
            bm.book(m, r, "livre", (-1.12, top + 0.018, -0.35), yaw=8)
        with m.prop("gobelet"):
            m.box(r, "gobelet", 1.08, top, 0.6, 1.17, top + 0.11, 0.69, {"all": "brass", "+y": "end"})
        bm.candle(m, r, "bougie_g", (-1.15, top, 0.62), 4, h=0.16)
        bm.candle(m, r, "bougie_d", (1.16, top, -0.62), 5, h=0.14)
        src += [{"p": (-1.15, top + 0.25, 0.62), "r": 1.3, "k": 0.5}, {"p": (1.16, top + 0.23, -0.62), "r": 1.3, "k": 0.5}]
    m.collide((x0 + 0.06, 0.0, z0 + 0.06, x1 - 0.06, TH if not d else TH, z1 - 0.06))
    # --- fauteuil du general, chaises (sieges)
    chairs = [((0.0, -1.2), 0.0, True), ((-0.86, -1.12), 0.0, False), ((0.86, -1.12), 0.0, False),
              ((-0.78, 1.12), 180.0, False), ((0.78, 1.12), 180.0, False)]
    for i, ((x, z), yw, arm) in enumerate(chairs):
        nm = "fauteuil" if arm else "chaise_%d" % i
        if d and i in (2, 4):
            # chaise renversee (couchee sur le flanc ; la 4 repoussee vers l'avant droit)
            if i == 4:
                x, z = 2.05, 2.25
            bm.chair(m, r, nm, (x, z), yaw=0.0, seat=0.46)
            bm.tilt_prop(m, nm, (x, 0.24, z), bm.rot(z=88 if i == 2 else -86, y=yw + (47 if i == 2 else 30)))
            m.collide((x - 0.3, 0.0, z - 0.3, x + 0.3, 0.45, z + 0.3))
            continue
        if arm:
            bm.armchair(m, r, nm, (x, z), yaw=yw)
        else:
            bm.chair(m, r, nm, (x, z), yaw=yw, seat=0.46)
        sh = 0.54 if arm else 0.46
        seats.append(((x, sh, z), 0.0 if yw == 0.0 else 180.0))
        m.collide((x - 0.24, 0.0, z - 0.24, x + 0.24, 0.5, z + 0.24))
    # --- fond : deux bannieres de faction, coffre de guerre, armoire a documents, tonneau de cartes
    for k, x in enumerate((-1.15, 1.15)):
        torn = d and k == 1
        bm.banner_stand(m, r, "banniere_%d" % k, (x, -ZD + 0.3), 8 + k, h=2.98, mat="cut_banner_md" if torn else "cut_banner_m")
        m.collide((x - 0.1, 0.0, -ZD + 0.2, x + 0.1, 2.98, -ZD + 0.4))
    bm.chest(m, r, "coffre_guerre", (0.0, -ZD + 0.3), w=0.92, h=0.46, d=0.4)
    m.collide((-0.47, 0.0, -ZD + 0.08, 0.47, 0.56, -ZD + 0.52))
    if d:
        fr = bm.Frame((-3.0, 0.21, -ZD + 0.75), bm.rot(x=-86, z=3, y=8))
        bm.bookcase(m, r, "armoire", (-3.0, -ZD + 0.75), w=1.3, h=1.7, d=0.4, shelves=3, frame=fr)
        bm.ground_prop(m, "armoire")
        m.collide((-3.7, 0.0, -ZD + 0.08, -2.3, 0.45, -ZD + 1.75))
        for i, (x, z) in enumerate(((-2.4, -1.9), (-3.6, -1.8))):
            with m.prop("parchemin_sol_%d" % i):
                bm.scroll(m, r, "parchemin_sol_%d" % i, (x, 0.0, z), 0.3, yaw=rng.uniform(0, 180))
        bm.patch(m, r, "papiers_sol", (-2.9, -1.95), 1.4, 1.1, y=0.042, mat="cut_papers")
    else:
        bm.bookcase(m, r, "armoire", (-3.0, -ZD + 0.3), w=1.3, h=1.7, d=0.4, shelves=3)
        for i, (x, y) in enumerate(((-3.35, 0.62), (-2.75, 1.17))):
            with m.prop("armoire_parchemin_%d" % i):
                bm.scroll(m, r, "armoire_parchemin_%d" % i, (x, y, -ZD + 0.36), 0.26, yaw=0, ribbon=False)
        m.collide((-3.66, 0.0, -ZD + 0.08, -2.34, 1.78, -ZD + 0.52))
    bm.tonneau(m, r, "tonneau_cartes", (3.0, 0.0, -ZD + 0.42), r=0.3, h=0.78)
    for i, (dx, dz, a) in enumerate(((-0.08, 0.05, 8), (0.07, -0.06, -10), (0.0, 0.1, 4))):
        with m.prop("carte_roulee_%d" % i):
            m.box(r, "carte_roulee_%d" % i, 3.0 + dx - 0.035, 0.6, -ZD + 0.42 + dz - 0.035, 3.0 + dx + 0.035, 1.02,
                  -ZD + 0.42 + dz + 0.035, {"all": "paper", "+y": "end"}, rot=bm.rot(z=a, x=a / 2))
    m.collide((2.7, 0.0, -ZD + 0.12, 3.3, 0.8, -ZD + 0.72))
    bm.chest(m, r, "coffre_d", (3.9, -ZD + 0.34), w=0.8, h=0.42, d=0.44, lid_open=False)
    m.collide((3.5, 0.0, -ZD + 0.1, 4.3, 0.52, -ZD + 0.58))
    # --- gauche : chevalet a carte, mannequin d'armure, caisses
    bm.easel(m, r, "chevalet", (-4.35, -1.55), yaw=90.0, back=(-38.0, 0.25))
    m.collide((-4.6, 0.0, -2.2, -4.1, 1.75, -0.9))
    bm.armour_stand(m, r, "mannequin", (-4.3, 2.0), yaw=90.0)
    m.collide((-4.65, 0.0, 1.65, -3.95, 1.6, 2.35))
    bm.box_crate(m, r, "caisse_0", (-4.85, 0.0, 3.2), (-4.25, 0.55, 3.85))
    bm.box_crate(m, r, "caisse_1", (-4.78, 0.55, 3.27), (-4.32, 0.95, 3.78), yaw=12)
    m.collide((-4.85, 0.0, 3.2, -4.25, 0.95, 3.85))
    # --- droite : pupitre du scribe, tabouret, caisses et tonneau
    bm.writing_desk(m, r, "pupitre", (4.55, -2.05), yaw=-90.0, w=1.4, d=0.6, h=0.82, items=False)
    m.collide((4.25, 0.0, -2.75, 4.85, 0.82, -1.35))
    tp = 0.822
    with m.prop("pupitre_livre"):
        bm.book(m, r, "pupitre_livre", (4.55, tp, -2.3), w=0.34, d=0.24, h=0.04, yaw=80, mat="paper")
    with m.prop("pupitre_encrier"):
        m.box(r, "pupitre_encrier", 4.5, tp, -1.6, 4.58, tp + 0.07, -1.52, {"all": "iron", "+y": "end"})
    bm.patch(m, m.detail, "pupitre_papiers", (4.55, -1.85), 0.5, 0.5, y=tp + 0.004, mat="cut_papers")
    if not d:
        bm.candle(m, r, "pupitre_bougie", (4.7, tp, -2.62), 6, h=0.15)
        src.append({"p": (4.7, tp + 0.24, -2.62), "r": 1.3, "k": 0.5})
    bm.stool(m, r, "tabouret", (3.88, -2.05))
    seats.append(((3.88, 0.38, -2.05), 270.0))
    m.collide((3.7, 0.0, -2.23, 4.06, 0.38, -1.87))
    bm.tonneau(m, r, "tonneau_d", (4.55, 0.0, 3.55), r=0.3, h=0.8)
    bm.box_crate(m, r, "caisse_2", (3.7, 0.0, 3.3), (4.2, 0.48, 3.85), yaw=-8)
    m.collide((4.25, 0.0, 3.25, 4.85, 0.8, 3.85))
    m.collide((3.68, 0.0, 3.28, 4.22, 0.48, 3.87))
    # --- grand tapis, sol
    m.plane_xz(r, "tapis", -2.7, -2.05, 2.7, 2.05, 0.034, "cut_rug_big")
    bm.patch(m, r, "sol_terre", (0.0, 0.0), 2 * XW + 0.6, 2 * ZD + 0.6, y=0.021, mat="cut_patch_dirt")
    bm.patch(m, r, "dallage_entree", (0.0, ZD + 0.55), 2.8, 1.2, y=0.027, mat="cut_patch_stone")
    if d:
        bm.patch(m, r, "brulure_0", (2.6, 2.6), 1.6, 1.4, y=0.037, mat="cut_scorch")
    # --- PNJ
    npc += [((0.0, 0.0, -2.05), 0.0, "general"), ((-1.85, 0.0, 0.0), 270.0, "officier"),
            ((1.85, 0.0, 0.0), 90.0, "officier"), ((-3.45, 0.0, -1.55), 90.0, "cartographe"),
            ((2.3, 0.0, ZD - 0.6), 0.0, "garde"), ((-2.4, 0.0, ZD + 0.75), 0.0, "garde")]
    if d:
        npc = npc[:3] + npc[4:5]
    return seats, npc, src


def lamps(m, r, st):
    d = st == "endommagee"
    src = []
    for k, (x, z) in enumerate(LAMPS):
        if d and k == 3:
            continue
        hook = (x, roof_y(z) - 0.06, z)
        c = bm.lantern(m, r, "lanterne_%d" % k, hook, k, scale=1.3, hang=True, chain=1.42)
        src.append({"p": (c[0], c[1] - 0.25, c[2]), "r": 3.2, "k": 1.0})
    if d:
        # lanterne tombee (eteinte) au sol, tige pendante
        with m.prop("lanterne_tombee"):
            fr = bm.Frame((2.9, 0.16, 1.4), bm.rot(z=80, y=25))
            for nm, lo, hi in (("socle", (-0.17, -0.02, -0.17), (0.17, 0.11, 0.17)),
                               ("cage", (-0.15, 0.11, -0.15), (0.15, 0.46, 0.15)),
                               ("toit", (-0.17, 0.46, -0.17), (0.17, 0.57, 0.17))):
                m.box(r, "lanterne_tombee_" + nm, 2.9 + lo[0], 0.16 + lo[1], 1.4 + lo[2], 2.9 + hi[0], 0.16 + hi[1],
                      1.4 + hi[2], "iron", frame=fr)
        bm.ground_prop(m, "lanterne_tombee")
        m.box(r, "lanterne_tige_pendante", 2.45 - P / 2, roof_y(0.0) - 1.1, -P / 2, 2.55 + P / 2, roof_y(0.0) - 0.06, P / 2,
              "iron")
    return src


def outside(m, r, st, rng):
    bm.patch(m, r, "sol_herbe_g", (-XW - 0.4, ZD + 0.6), 1.4, 0.9, y=0.03)
    bm.patch(m, r, "sol_herbe_d", (XW + 0.4, ZD + 0.6), 1.4, 0.9, y=0.031, flip=True)
    bm.scatter_grass(m, r, "herbe", ((-XW - 0.5, ZD + 0.5), (-2.6, ZD + 0.9), (2.9, ZD + 0.85), (XW + 0.55, ZD + 0.4),
                                     (-XW - 0.6, -ZD - 0.4), (XW + 0.6, -ZD - 0.5), (XW + 0.7, 1.6), (-XW - 0.7, 0.9),
                                     (0.6, -ZD - 0.6), (-1.9, -ZD - 0.7)), rng)
    for i, (x, z) in enumerate(((-1.95, ZD + 0.95), (1.2, ZD + 1.05), (3.6, ZD + 0.9), (-3.9, ZD + 0.75))):
        bm.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.06, 0.1), rng)


def build_standing(st):
    m = bm.Model("bataille_tente_%s_%s" % (KIND, st))
    r = m.root
    rng = random.Random(141 + len(st))
    canvas(m, r, st)
    frame_posts(m, r, st)
    src = lamps(m, r, st)
    seats, npc, src2 = interior(m, r, st, rng)
    outside(m, r, st, rng)
    # colliders des poteaux et mats (on entre sous la marquise)
    for i, sx in enumerate((-1, 1)):
        m.collide((sx * XK - 0.11, 0.0, -0.11, sx * XK + 0.11, YR + 0.55, 0.11))
        if not (st == "endommagee" and sx > 0):
            m.collide((sx * (XDOOR + 0.1) - 0.14, 0.0, ZD + 0.0, sx * (XDOOR + 0.1) + 0.14, 4.05, ZD + 0.28))
    for (x, z) in ((-XW - 0.1, ZD + 0.1), (XW + 0.1, ZD + 0.1), (-XW - 0.1, -ZD - 0.1), (XW + 0.1, -ZD - 0.1),
                   (-XK, ZD + 0.12), (XK, ZD + 0.12), (-XK, -ZD - 0.12), (XK, -ZD - 0.12), (-XDOOR - 0.1, -ZD - 0.12),
                   (XDOOR + 0.1, -ZD - 0.12)):
        m.collide((x - 0.13, 0.0, z - 0.13, x + 0.13, YE + 0.24, z + 0.13))
    for (sx, sz) in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        x, z = sx * (XW + 0.12), sz * (ZDOOR + 0.12)
        m.collide((x - 0.12, 0.0, z - 0.12, x + 0.12, YN + 0.25, z + 0.12))
    if st == "endommagee":
        m.collide((XDOOR + 0.1 - 0.14, 0.0, ZD + 0.0, XDOOR + 0.1 + 0.14, 1.45, ZD + 0.28))
    nl = len([k for k in range(4) if not (st == "endommagee" and k == 3)])
    req = tuple("sway_%d" % k for k in range(4) if not (st == "endommagee" and k == 3))
    req += tuple("flicker_%d" % k for k in range(4) if not (st == "endommagee" and k == 3))
    ring = [(-2.05, 0.0, 0.0), (2.05, 0.0, 0.0), (-1.5, 0.0, 2.0), (1.5, 0.0, 2.0), (-1.6, 0.0, -2.1), (1.6, 0.0, -2.1),
            (0.0, 0.0, 2.1), (0.0, 0.0, -2.15)]
    meta = dict(light=12 if st == "intacte" else 10, sources=src + src2, required=req, seats=seats, beds=[], npc=npc,
                inside=INSIDE, centre=TBL, ring_pts=ring, skip_head=((TBL[0] - 0.1, TBL[1] - 0.1, TBL[2] + 0.1, TBL[3] + 0.1),))
    _ = nl
    return m, meta


def build_destroyed():
    st = "detruite"
    m = bm.Model("bataille_tente_%s_%s" % (KIND, st))
    r = m.root
    rng = random.Random(1417)
    # --- nef effondree : la toile pend du moignon du mat gauche (2,3) et du bout de table, jusqu'au sol
    stump = (-XK, 2.3, 0.0)
    hump = (0.4, 1.12, 0.0)                      # la toile retombe sur la table
    end = (XW + 0.1, 0.32, 0.0)
    ridge = [np.array(stump), np.array(hump), np.array(end)]
    for sz, nm in ((1, "av"), (-1, "ar")):
        for i in range(2):
            a, b = ridge[i], ridge[i + 1]
            xa, xb = a[0], b[0]
            n = 3 if i == 0 else 2
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                pa, pb = a + (b - a) * t0, a + (b - a) * t1
                top = (pa + pb) / 2
                foot_z = sz * (ZD - 0.2 - 0.25 * math.sin(k + i * 2))
                foot = np.array([top[0], 0.04, foot_z])
                up = top - foot
                u = (pb - pa)
                u[1] = 0
                u /= np.linalg.norm(u)
                Rm = bm.basis(u * sz, up)
                L = float(np.linalg.norm(up))
                W = float(np.linalg.norm(pb - pa)) + 0.1
                c = (top + foot) / 2
                N = Rm[:, 2] if Rm[1, 2] > 0 else -Rm[:, 2]
                m.sprite(r, "toile_%s_%d_%d" % (nm, i, k), tuple(c), W, L, Rm, "cut_roof_d")
                m.sprite(r, "toile_%s_%d_%d_dessous" % (nm, i, k), tuple(c - N * 0.03), W, L, Rm, "cut_roof_in_d")
            _ = (xa, xb)
    # pan de pignon gauche encore debout, a moitie
    m.plane_zy(r, "pignon_g", -ZD - 0.1, 0.02, ZD + 0.1, 2.0, -XW, "cut_swall_d")
    m.plane_zy(r, "pignon_g_dedans", -ZD - 0.1, 0.02, ZD + 0.1, 2.0, -XW + 0.03, "cut_swall_in_d")
    # pans de paroi couches au sol (plans a plat, dechires)
    for i, (x, z, sx, sz_, mat) in enumerate(((2.6, ZD + 0.35, 2.4, 1.1, "cut_swall_d"), (-2.8, ZD + 0.4, 2.2, 1.0, "cut_swall_d"),
                                              (XW + 0.5, -2.2, 1.0, 2.6, "cut_wing_d"), (0.0, -ZD - 0.45, 3.0, 0.9, "cut_swall_d"))):
        m.plane_xz(r, "toile_sol_%d" % i, x - sx / 2, z - sz_ / 2, x + sx / 2, z + sz_ / 2, 0.047 + 0.004 * i, mat)
    # --- mats : moignon gauche (2,3) ; droit couche en travers ; poteaux brises a hauteurs diverses
    m.box(r, "mat_moignon", -XK - 0.1, 0.0, -0.1, -XK + 0.1, 2.3, 0.1, {"all": "bark", "-y": None})
    for k, (dx, dz, hh) in enumerate(((-0.05, -0.05, 0.14), (0.05, 0.04, 0.2), (0.0, 0.06, 0.09))):
        m.box(r, "mat_eclat_%d" % k, -XK + dx - 0.035, 2.3, dz - 0.035, -XK + dx + 0.035, 2.3 + hh, dz + 0.035, "end")
    with m.prop("mat_couche"):
        m.box(r, "mat_couche", 1.2, 0.0, -0.1, 5.6, 0.2, 0.1, {"all": "bark", "+x": "end", "-x": "end"},
              rot=bm.rot(y=24, z=7))
    bm.ground_prop(m, "mat_couche")
    fleur = bm.Frame((5.5, 0.6, -1.7), bm.rot(z=-80))
    _ = fleur
    posts = [(-XW - 0.1, ZD + 0.1, 1.6), (XW + 0.1, ZD + 0.1, 0.7), (-XW - 0.1, -ZD - 0.1, 2.4), (XW + 0.1, -ZD - 0.1, 1.1),
             (-XK, ZD + 0.12, 0.9), (XK, -ZD - 0.12, 2.0), (-XDOOR - 0.1, ZD + 0.14, 2.7), (XDOOR + 0.1, ZD + 0.14, 1.3)]
    for i, (x, z, h) in enumerate(posts):
        m.beam(r, "poteau_%d" % i, x - 0.11, 0.0, z - 0.11, x + 0.11, h, z + 0.11)
        m.box(r, "poteau_%d_socle" % i, x - 0.15, 0.0, z - 0.15, x + 0.15, 0.15, z + 0.15, {"all": "iron", "-y": None})
        m.box(r, "poteau_%d_eclat" % i, x - 0.07, h, z - 0.03, x + 0.0, h + 0.12, z + 0.05, "beam_v")
        m.collide((x - 0.13, 0.0, z - 0.13, x + 0.13, h, z + 0.13))
    # moities hautes des poteaux, couchees
    for i, (x, z, L, a) in enumerate(((-XW + 0.6, ZD + 1.0, 1.6, 30), (XW - 0.3, ZD + 0.9, 2.2, -50), (-1.2, ZD + 0.95, 1.4, 80))):
        with m.prop("poteau_chute_%d" % i):
            m.box(r, "poteau_chute_%d" % i, x - L / 2, 0.0, z - 0.1, x + L / 2, 0.2, z + 0.1,
                  {"all": "beam_h", "+x": "end", "-x": "end"}, rot=bm.rot(y=a))
        bm.ground_prop(m, "poteau_chute_%d" % i)
    # --- debris et materiel abandonne
    bm.big_table(m, r, "table", (TBL[0], TBL[1]), (TBL[2], TBL[3]), h=TH)
    m.collide((TBL[0] + 0.06, 0.0, TBL[1] + 0.06, TBL[2] - 0.06, TH, TBL[3] - 0.06))
    for i, (x, z, a) in enumerate(((-2.0, 2.6, 30), (1.8, 2.8, -60), (-3.6, -2.6, 128))):
        bm.chair(m, r, "chaise_%d" % i, (x, z), yaw=0.0)
        bm.tilt_prop(m, "chaise_%d" % i, (x, 0.24, z), bm.rot(z=88, y=a))
        m.collide((x - 0.3, 0.0, z - 0.3, x + 0.3, 0.45, z + 0.3))
    for i, (x, z, L, a) in enumerate(((2.3, ZD + 0.5, 1.1, 20), (-3.3, ZD + 0.9, 0.9, -35), (3.9, ZD + 0.6, 0.7, 70),
                                      (-1.0, ZD + 0.75, 0.8, 110), (XW + 0.6, 1.0, 1.0, 85))):
        with m.prop("planche_%d" % i):
            bm.plank_debris(m, r, "planche_%d" % i, (x, 0.0, z), L, a)
        bm.ground_prop(m, "planche_%d" % i)
    bm.box_crate(m, r, "caisse_0", (-4.85, 0.0, 3.2), (-4.25, 0.55, 3.85), yaw=14)
    m.collide((-4.9, 0.0, 3.15, -4.2, 0.55, 3.9))
    with m.prop("caisse_ouverte"):
        bm.box_crate(m, r, "caisse_ouverte", (3.6, 0.0, 3.2), (4.15, 0.45, 3.75), lid=False)
    m.collide((3.6, 0.0, 3.2, 4.15, 0.45, 3.75))
    bm.tonneau(m, r, "tonneau", (4.6, 0.0, 3.6), r=0.3, h=0.8)
    m.collide((4.3, 0.0, 3.3, 4.9, 0.8, 3.9))
    # banniere tombee au sol, bouclier, heaume, epee, lanterne eteinte
    m.plane_xz(r, "banniere_sol", -1.7, ZD + 0.3, -0.85, ZD + 1.7, 0.05, "cut_banner_md")
    bm.rod(m, r, "hampe_sol", (-1.95, 0.05, ZD + 0.25), (-0.4, 0.07, ZD + 1.9), w=0.08, mat="planks_dk")
    fr = bm.Frame((1.0, 0.05, ZD + 0.9), bm.rot(x=-80, y=20))
    with m.prop("bouclier"):
        bm.shield(m, r, "bouclier", (1.0, 0.05, ZD + 0.9), 0.62, 0.82, frame=fr)
    bm.ground_prop(m, "bouclier")
    with m.prop("heaume"):
        bm.helmet(m, r, "heaume", (0.25, 0.0, ZD + 1.25), 0.15, 0.24)
    bm.lying_sword(m, r, "epee", (-0.3, ZD + 0.6), yaw=30)
    with m.prop("lanterne_sol"):
        fr = bm.Frame((2.0, 0.16, ZD + 1.25), bm.rot(z=84, y=-30))
        for nm, lo, hi in (("socle", (-0.17, -0.02, -0.17), (0.17, 0.11, 0.17)), ("cage", (-0.15, 0.11, -0.15), (0.15, 0.46, 0.15)),
                           ("toit", (-0.17, 0.46, -0.17), (0.17, 0.57, 0.17))):
            m.box(r, "lanterne_sol_" + nm, 2.0 + lo[0], 0.16 + lo[1], ZD + 1.25 + lo[2], 2.0 + hi[0], 0.16 + hi[1],
                  ZD + 1.25 + hi[2], "iron", frame=fr)
    bm.ground_prop(m, "lanterne_sol")
    for i, (x, z, mt) in enumerate(((0.9, ZD + 0.4, "fig_r"), (1.4, ZD + 0.75, "fig_b"), (-0.6, ZD + 1.3, "fig_v"))):
        with m.prop("pion_%d" % i):
            m.box(r, "pion_%d" % i, x - 0.05, 0.0, z - 0.022, x + 0.05, 0.044, z + 0.022, mt, rot=bm.rot(y=rng.uniform(0, 180), x=4))
    with m.prop("carte_sol"):
        m.box(r, "carte_sol", -3.6, 0.0, ZD + 0.2, -2.6, 0.012, ZD + 0.85, {"all": "paper", "+y": "map_big", "-y": None},
              rot=bm.rot(y=12, x=3))
    bm.ground_prop(m, "carte_sol")
    bm.patch(m, r, "papiers_sol", (2.9, ZD + 1.0), 1.6, 1.2, y=0.044, mat="cut_papers")
    bm.patch(m, r, "brulure_0", (-1.5, 1.5), 2.6, 2.2, y=0.037, mat="cut_scorch")
    bm.patch(m, r, "brulure_1", (3.1, -2.2), 1.8, 1.6, y=0.038, mat="cut_scorch")
    bm.patch(m, r, "sol_terre", (0.0, 0.0), 2 * XW + 0.6, 2 * ZD + 0.6, y=0.021, mat="cut_patch_dirt")
    # quelques piquets et cordes lachees restent
    for i, (x, z) in enumerate(((-XW - 0.85, ZD + 1.05), (XW + 0.85, -ZD - 1.05), (-XW - 1.0, 0.0))):
        bm.stake(m, r, "piquet_%d" % i, x, z, yaw=20 * i)
        bm.rope_line(m, m.detail, "corde_%d" % i, (x, 0.18, z), (x * 0.82, 0.07, z * 0.8), n=2)
    outside(m, r, st, rng)
    meta = dict(light=0, sources=(), required=(), seats=[], beds=[], npc=[], inside=INSIDE, centre=None, ring_pts=[])
    return m, meta


def build(st):
    return build_destroyed() if st == "detruite" else build_standing(st)


def cut(e):
    """Coupe des planches : on ote les toiles hautes (toit, lambrequins, pignons, claire-voie) et la paroi avant."""
    fr, to = np.array(e["from"], float), np.array(e["to"], float)
    c = (fr + to) / 2 / 16
    y, z = c[1], -c[2]
    canvas_ = e["name"].startswith("cut_") and not e["name"].startswith(("cut_banniere", "cut_tapis", "cut_nappe"))
    if canvas_ and y > 2.4:
        return False
    if canvas_ and z > ZD - 0.25:
        return False
    if y > YE + 0.3 and not e["name"].startswith(("glow", "lanterne")):
        return "lanterne" in e["name"]
    return True


def main(states=bm.STATES):
    """Genere les etats demandes (les trois par defaut ; un etat seul pour les generer en parallele : l'emprise
    commune est toujours calculee sur les trois). "planches" : planches et reembarquement depuis les fichiers."""
    if tuple(states) == ("planches",):
        return bm.boards_from_disk(KIND, cut=cut, yaw=-28.0, pitch=22.0, zoom=0.6), {}
    allb = {st: build(st) for st in bm.STATES}
    ext = bm.common_extent([b[0] for b in allb.values()])
    builds = {st: allb[st] for st in states}
    return bm.finish_type(KIND, builds, yaw=-28.0, pitch=22.0, zoom=0.6, cut=cut, ext=ext, boards=len(builds) == 3)


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or bm.STATES)
