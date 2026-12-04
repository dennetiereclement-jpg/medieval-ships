"""bataille_tente_officier_<etat> (1.41.0, groupe M, 13 variantes) : PAVILLON D'OFFICIER fonctionnel (logement de
capitaine / general). (Le nom generate_bataille_tente_officier.py est celui de la tente decorative 1.40, inchangee.)

Silhouette : haut pavillon ROND (16 pans, 7,8 blocs de diametre) a toit conique concave (fuseaux alternes principale /
secondaire, doublure sombre) sur un grand mat central a fleuron dore et fanion (6,9 blocs), petite COURONNE doree au
sommet ; lambrequin a COURONNE tout autour de l'avant-toit (galon dore a cabochons, fleurons en pointes) ; parois
rayees ; entree avant large (deux pans ouverts, rideaux retrousses de part et d'autre) entre deux grands poteaux a fer
de lance portant chacun une banniere de faction ; haubans de corde jusqu'a des piquets.
Dedans : lit a baldaquin (couverture de la faction, ciel de lit a lambrequins dores, rideaux), bureau a caissons
(carte, livre, encrier, bougie) et fauteuil, bibliotheque garnie, chevalet a carte epinglee, coffre ferre au pied du
lit, gueridon (carafe, gobelets) et tabouret, mannequin d'armure, banniere de faction sur hampe au fond, grand tapis
rond, LUSTRE de fer a quatre lanternes autour du mat (sway_, glow) ; places de PNJ (officier, aide de camp, gardes).
Couloir circulaire >= 2 blocs autour du mat, hauteur libre >= 2,6 sous la toile.
Etats : intacte ; endommagee (fuseau arrache, toile trouee, lambrequin dechire, bibliotheque couchee et livres
epars, bureau renverse, fauteuil couche, poteau d'entree brise, lanterne tombee, banniere dechiree) ; detruite (mat
brise, toile effondree drapee bas en cone, debris, livres, coffre ouvert, materiel abandonne).
    python3 tools/bataille/generate_bataille_tente_officier_141.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_m as bm  # noqa: E402

P = bm.P
KIND = "officier"
C = (0.0, 0.0)
N = 16
PH = math.radians(67.5)          # cotes 0 et 1 = l'entree (face a +z)
R2, Y2 = 3.9, 3.15               # avant-toit
R1, Y1 = 1.95, 4.7
APEX = 6.2
MAST_H = 6.85
RW = R2 - 0.1                    # parois
PX, PZ = 1.85, 4.2               # grands poteaux d'entree
LUSTRE_Y = 3.9
WALLS = range(3, 15)
CURTAINS = (15, 2)
INSIDE = [tuple(bm.ring_point(C, RW - 0.04, 0.0, PH + 2 * math.pi * k / N)[[0, 2]]) for k in range(N)]


def a_side(k):
    return math.degrees(PH) + 360.0 * (k + 0.5) / N


def place(r, a):
    """(centre (x, z), lacet propre) d'un meuble contre la paroi a l'angle a, a la distance r du mat."""
    return bm.polar(r, a), bm.face_centre_yaw(a)


def pavilion(m, r, st):
    d = st == "endommagee"
    skip = (6,) if d else ()
    lo = ("cut_cone_lo_d", "cut_cone_lo_d") if d else None
    # toit conique : fuseaux du haut intacts, ceux du bas endommages si besoin
    A = np.array([C[0], APEX, C[1]])
    eave = []
    for k in range(N):
        a0, a1 = PH + 2 * math.pi * k / N, PH + 2 * math.pi * (k + 1) / N
        kind = "ab"[k % 2]
        p0, p1 = bm.ring_point(C, R1, Y1, a0), bm.ring_point(C, R1, Y1, a1)
        q0, q1 = bm.ring_point(C, R2, Y2, a0), bm.ring_point(C, R2, Y2, a1)
        eave.append(q0)
        ax = (C[0], 0, C[1])
        bm._gore(m, r, "toit_haut_%d" % k, A, A, p0, p1, "cut_cone_up_" + kind, bm.CONE_UP[1], "cut_cone_up_i" + kind, axis=ax)
        if k in skip:
            continue
        lm = ("cut_cone_lo_d" + kind, "cut_cone_lo_di" + kind) if lo else ("cut_cone_lo_" + kind, "cut_cone_lo_i" + kind)
        bm._gore(m, r, "toit_bas_%d" % k, p0, p1, q0, q1, lm[0], bm.CONE_LO[1], lm[1], axis=ax)
    # lambrequin a couronne
    val = [bm.ring_point(C, R2 + 0.04, Y2, PH + 2 * math.pi * k / N) for k in range(N)]
    cr = ("cut_crown_da", "cut_crown_db") if d else ("cut_crown_a", "cut_crown_b")
    edges = [k for k in range(N) if not (d and k in (6, 7))]
    bm.poly_valance(m, r, "couronne", val, 0.5, cr, edges=edges, top_up=0.04)
    # mat central, couronne doree du sommet, fanion
    bm.mast(m, r, "mat", C[0], C[1], MAST_H, w=0.2)
    m.box(r, "mat_coiffe", C[0] - 0.17, APEX - 0.06, C[1] - 0.17, C[0] + 0.17, APEX + 0.1, C[1] + 0.17,
          {"all": "fabric", "+y": "gold"})
    m.box(r, "couronne_anneau", C[0] - 0.24, APEX + 0.1, C[1] - 0.24, C[0] + 0.24, APEX + 0.18, C[1] + 0.24, "gold")
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        x, z = C[0] + 0.2 * math.cos(a), C[1] + 0.2 * math.sin(a)
        m.box(r, "couronne_pointe_%d" % i, x - 0.03, APEX + 0.18, z - 0.03, x + 0.03, APEX + 0.33 + 0.05 * (i % 2), z + 0.03,
              "gold")
        if i % 2 == 0:
            m.box(m.detail, "couronne_gemme_%d" % i, x - 0.025, APEX + 0.12, z - 0.025, x + 0.025, APEX + 0.16, z + 0.025,
                  "gem_r" if i % 4 == 0 else "gem_b")
    bm.pennant(m, "fanion_mat", (C[0] + 0.1, MAST_H - 0.04, C[1]), 0, length=1.1, h=0.46)
    # parois rayees, rideaux retrousses
    SW, SWI = ("cut_swall_d", "cut_swall_in_d") if d else ("cut_swall", "cut_swall_in")
    wall = [bm.ring_point(C, RW, 0.0, PH + 2 * math.pi * k / N) for k in range(N)]
    wedges = [k for k in WALLS if not (d and k == 9)]
    bm.poly_walls(m, r, "paroi", wall, 0.03, Y2 - 0.04, wedges, mat_out=SW, mat_in=SWI, c=(C[0], 0, C[1]))
    if d:
        # pan 9 arrache : lambeaux qui pendent du haut
        a, b = wall[9], wall[10]
        dd_ = b - a
        L = float(np.linalg.norm(dd_))
        R = bm.basis(dd_ / L, (0, 1, 0))
        cc = (a + b) / 2 + np.array([0, Y2 - 0.6, 0])
        m.sprite(r, "paroi_lambeaux", tuple(cc), L + 0.06, 1.15, R, "cut_wall_out")
    for k, flip in ((CURTAINS[0], True), (CURTAINS[1], False)):
        a, b = wall[k], wall[(k + 1) % N]
        dd_ = b - a
        L = float(np.linalg.norm(dd_))
        R = bm.basis(dd_ / L, (0, 1, 0))
        cc = (a + b) / 2 + np.array([0, (Y2 - 0.02) / 2 + 0.02, 0])
        m.sprite(r, "rideau_%d" % k, tuple(cc), L + 0.08, Y2 - 0.04, R, "cut_curtain", flip=flip)
    # grands poteaux d'entree, bannieres en potence, haubans
    for i, sx in enumerate((-1, 1)):
        x = sx * PX
        if d and sx > 0:
            m.beam(r, "poteau_entree_brise", x - 0.12, 0.0, PZ - 0.12, x + 0.12, 1.4, PZ + 0.12)
            m.box(r, "poteau_entree_brise_socle", x - 0.16, 0.0, PZ - 0.16, x + 0.16, 0.16, PZ + 0.16, {"all": "iron", "-y": None})
            for k, (dx, dz, hh) in enumerate(((-0.06, -0.05, 0.16), (0.05, 0.05, 0.22))):
                m.box(r, "poteau_entree_eclat_%d" % k, x + dx - 0.035, 1.4, PZ + dz - 0.035, x + dx + 0.035, 1.4 + hh,
                      PZ + dz + 0.035, "beam_v")
            with m.prop("poteau_entree_chute"):
                m.box(r, "poteau_entree_chute", 1.25, 0.0, PZ + 0.5, 3.45, 0.24, PZ + 0.74, {"all": "beam_h", "+x": "end",
                      "-x": "end"}, rot=bm.rot(y=28, z=3))
            bm.ground_prop(m, "poteau_entree_chute")
            m.plane_xz(r, "banniere_entree_sol", 2.3, PZ + 0.9, 3.15, PZ + 2.2, 0.04, "cut_banner_md")
            m.collide((x - 0.14, 0.0, PZ - 0.14, x + 0.14, 1.5, PZ + 0.14))
            continue
        bm.post(m, r, "poteau_entree_%d" % i, x, PZ, 4.1, w=0.24, cap_y=Y2 - 0.1, finial="spear", collars=(1.3, 3.5))
        m.collide((x - 0.14, 0.0, PZ - 0.14, x + 0.14, 4.1, PZ + 0.14))
        ya = 3.35
        m.box(r, "potence_%d" % i, min(x, x + sx * 1.0), ya - 0.05, PZ - 0.04, max(x, x + sx * 1.0), ya + 0.05, PZ + 0.04,
              {"all": "gold", "+x": "end", "-x": "end"})
        xc = x + sx * 0.58
        wb = m.bone("wave_%d" % (2 + i), r, pivot=(xc, ya - 0.05, PZ + 0.06))
        m.plane_xy(wb, "banniere_entree_%d" % i, xc - 0.38, ya - 0.05 - 1.3, xc + 0.38, ya - 0.05, PZ + 0.06,
                   "cut_banner_m")
        bm.guy(m, "chaine_entree_%d" % i, (x + sx * 0.14, 3.6, PZ + 0.06), x + sx * 0.6, PZ + 0.95, yaw=20, chain=True)
    # haubans du pavillon (dos et flancs)
    for j, k in enumerate((3, 5, 7, 9, 11, 13)):
        e = bm.ring_point(C, R2 + 0.02, Y2 - 0.04, PH + 2 * math.pi * k / N)
        f = bm.ring_point(C, R2 + 1.05, 0.0, PH + 2 * math.pi * k / N)
        bm.guy(m, "hauban_%d" % j, tuple(e), f[0], f[2], yaw=15 * j)


def interior(m, r, st, rng):
    d = st == "endommagee"
    seats, beds, npc, src = [], [], [], []
    # lustre de fer et lanternes autour du mat
    nl = 4
    pts = bm.chandelier(m, r, "lustre", C, LUSTRE_Y, 0.95, 0, n=nl, chain=0.3, phase=45.0, skip=(2,) if d else ())
    for i, p_ in enumerate(pts):
        if p_ is not None:
            src.append({"p": (p_[0], p_[1] - 0.2, p_[2]), "r": 3.3, "k": 1.0})
    if d:
        with m.prop("lanterne_tombee"):
            fr = bm.Frame((-0.9, 0.16, -1.25), bm.rot(z=82, y=40))
            for nm, lo, hi in (("socle", (-0.15, -0.02, -0.15), (0.15, 0.1, 0.15)),
                               ("cage", (-0.13, 0.1, -0.13), (0.13, 0.4, 0.13)),
                               ("toit", (-0.15, 0.4, -0.15), (0.15, 0.5, 0.15))):
                m.box(r, "lanterne_tombee_" + nm, -0.9 + lo[0], 0.16 + lo[1], -1.25 + lo[2], -0.9 + hi[0], 0.16 + hi[1],
                      -1.25 + hi[2], "iron", frame=fr)
        bm.ground_prop(m, "lanterne_tombee")
    m.collide((-0.12, 0.0, -0.12, 0.12, MAST_H, 0.12))
    # lit a baldaquin (fond gauche)
    (bx, bz), yw = place(3.0, 220.0)
    top, byaw = bm.canopy_bed(m, r, "lit", (bx, bz), yaw=yw, W=1.2, head=1, dmg=d)
    beds.append((top, byaw))
    _bed_collider(m, (bx, bz), yw, 2.1, 1.2, 0.62)
    # coffre au pied du lit
    (cx, cz), yc = place(3.3, 189.0)
    bm.chest(m, r, "coffre", (cx, cz), w=0.82, h=0.46, d=0.46, yaw=yc, lid_open=False)
    _rot_collider(m, (cx, cz), yc, 0.82, 0.46, 0.56)
    # bureau et fauteuil (fond droit)
    (dx, dz), yd = place(2.75, 297.0)
    if d:
        (dx, dz), _ = place(2.95, 297.0)
        bm.writing_desk(m, r, "bureau", (dx, dz), yaw=yd, items=False)
        bm.tilt_prop(m, "bureau", (dx, 0.36, dz), bm.rot(x=-86, y=yd))
        _rot_collider(m, (dx, dz), yd, 1.45, 1.1, 0.75)
        bm.patch(m, r, "papiers_bureau", bm.polar(1.9, 290.0), 1.3, 1.0, y=0.042, mat="cut_papers")
        (ax_, az_), ya = place(3.3, 297.0)
        bm.armchair(m, r, "fauteuil", (ax_, az_), yaw=ya)
        bm.tilt_prop(m, "fauteuil", (ax_, 0.26, az_), bm.rot(z=84, y=ya + 20))
        _rot_collider(m, (ax_, az_), ya, 0.7, 0.7, 0.5)
    else:
        fr, cpos = bm.writing_desk(m, r, "bureau", (dx, dz), yaw=yd)
        cp = fr.apply((dx - 0.05, 0.802, dz - 0.18))
        with m.prop("bureau_coffret"):
            m.box(r, "bureau_coffret", cp[0] - 0.12, 0.802, cp[2] - 0.09, cp[0] + 0.12, 0.95, cp[2] + 0.09,
                  {"all": "chest_front", "+y": "chest_top"}, rot=bm.rot(y=yd + 12))
        sp = fr.apply((dx + 0.05, 0.802, dz + 0.22))
        with m.prop("bureau_sceau"):
            m.box(r, "bureau_sceau", sp[0] - 0.03, 0.802, sp[2] - 0.03, sp[0] + 0.03, 0.9, sp[2] + 0.03,
                  {"all": "gold", "+y": "brass"})
        bm.candle(m, r, "bureau_bougie", cpos, 4, h=0.15)
        src.append({"p": (cpos[0], cpos[1] + 0.22, cpos[2]), "r": 1.4, "k": 0.55})
        _rot_collider(m, (dx, dz), yd, 1.4, 0.72, 0.8)
        (ax_, az_), ya = place(3.3, 297.0)
        bm.armchair(m, r, "fauteuil", (ax_, az_), yaw=ya)
        sv = bm.Frame((ax_, 0.0, az_), bm.rot(y=ya)).Rw() @ np.array([0, 0, 1.0])
        seats.append(((ax_, 0.54, az_), bm.mc_yaw(sv[0], sv[2])))
        _rot_collider(m, (ax_, az_), ya, 0.56, 0.52, 0.5)
    # bibliotheque (droite, au fond)
    (kx, kz), yk = place(3.38, 330.0)
    if d:
        (kx2, kz2), _ = place(2.7, 334.0)
        fr = bm.Frame((kx2, 0.21, kz2), bm.rot(x=-86, z=3, y=yk))
        bm.bookcase(m, r, "bibliotheque", (kx2, kz2), w=1.4, h=2.1, d=0.42, shelves=4, frame=fr)
        bm.ground_prop(m, "bibliotheque")
        _rot_collider(m, (kx2, kz2), yk, 1.45, 1.5, 0.45, dz_=-0.6)
        for i, (rr, aa) in enumerate(((1.95, 322.0), (2.1, 345.0), (1.85, 355.0), (2.3, 312.0), (1.7, 335.0))):
            px, pz = bm.polar(rr, aa)
            with m.prop("livre_sol_%d" % i):
                bm.book(m, r, "livre_sol_%d" % i, (px, 0.0, pz), w=0.2, d=0.27, h=0.055, yaw=rng.uniform(0, 180),
                        mat=("leather", "fabric", "leather", "planks_dk", "leather")[i])
    else:
        bm.bookcase(m, r, "bibliotheque", (kx, kz), yaw=yk, w=1.4, h=2.1, d=0.42, shelves=4)
        _rot_collider(m, (kx, kz), yk, 1.45, 0.45, 2.2)
    # gueridon, carafe, gobelets, tabouret (droite)
    tx, tz = bm.polar(3.1, 7.0)
    bm.pedestal_table(m, r, "gueridon", (tx, tz))
    m.collide((tx - 0.3, 0.0, tz - 0.3, tx + 0.3, 0.72, tz + 0.3))
    with m.prop("carafe"):
        m.box(r, "carafe", tx - 0.06, 0.72, tz - 0.06, tx + 0.06, 0.92, tz + 0.06, {"all": "brass", "+y": "end"})
        m.box(r, "carafe_col", tx - 0.03, 0.92, tz - 0.03, tx + 0.03, 0.99, tz + 0.03, "brass")
    for i, (ox, oz) in enumerate(((0.16, 0.1), (-0.12, 0.15))):
        with m.prop("gobelet_%d" % i):
            m.box(r, "gobelet_%d" % i, tx + ox - 0.04, 0.72, tz + oz - 0.04, tx + ox + 0.04, 0.82, tz + oz + 0.04,
                  {"all": "gold", "+y": "end"})
    sx_, sz_ = bm.polar(2.62, 19.0)
    bm.stool(m, r, "tabouret", (sx_, sz_))
    seats.append(((sx_, 0.38, sz_), bm.mc_yaw(tx - sx_, tz - sz_)))
    m.collide((sx_ - 0.18, 0.0, sz_ - 0.18, sx_ + 0.18, 0.38, sz_ + 0.18))
    # mannequin d'armure (avant droit)
    (mx, mz), ym = place(3.2, 33.0)
    bm.armour_stand(m, r, "mannequin", (mx, mz), yaw=ym)
    m.collide((mx - 0.3, 0.0, mz - 0.3, mx + 0.3, 1.62, mz + 0.3))
    # chevalet a carte (avant gauche)
    (ex, ez), ye = place(3.0, 146.0)
    bm.easel(m, r, "chevalet", (ex, ez), yaw=ye, back=(-38.0, 0.25))
    _rot_collider(m, (ex, ez), ye, 1.0, 0.55, 1.75)
    # ratelier d'armes (gauche) : deux lances, bouclier de la faction appuye
    (wx, wz), yr = place(3.3, 174.0)
    fr_r = bm.Frame((wx, 0.0, wz), bm.rot(y=yr))
    with m.prop("ratelier"):
        for i, sx in enumerate((-1, 1)):
            m.box(r, "ratelier_montant_%d" % i, wx + sx * 0.42 - 0.05, 0.0, wz - 0.05, wx + sx * 0.42 + 0.05, 1.3, wz + 0.05,
                  {"all": "planks_dk_v", "-y": None}, frame=fr_r)
            m.box(r, "ratelier_patin_%d" % i, wx + sx * 0.42 - 0.07, 0.0, wz - 0.2, wx + sx * 0.42 + 0.07, 0.08, wz + 0.2,
                  {"all": "planks_dk", "-y": None}, frame=fr_r)
        m.box(r, "ratelier_traverse", wx - 0.37, 1.12, wz - 0.04, wx + 0.37, 1.2, wz + 0.04,
              {"all": "planks_dk", "+x": "end", "-x": "end"}, frame=fr_r)
        m.box(r, "ratelier_bas", wx - 0.37, 0.3, wz - 0.04, wx + 0.37, 0.37, wz + 0.04, {"all": "planks_dk", "+x": "end",
              "-x": "end"}, frame=fr_r)
    for i, dx_ in enumerate((-0.2, 0.18)):
        fl = bm.Frame((wx, 0.0, wz), bm.rot(y=yr) @ bm.rot(x=-6, z=3 * (1 - 2 * i)))
        with m.prop("ratelier_lance_%d" % i):
            bm.spear(m, r, "ratelier_lance_%d" % i, (wx + dx_, 0.03, wz + 0.08), 2.05 + 0.1 * i, frame=fl)
    if not d:
        fs = bm.Frame((wx, 0.0, wz), bm.rot(y=yr) @ bm.rot(x=-14))
        with m.prop("ratelier_bouclier"):
            bm.shield(m, r, "ratelier_bouclier", (wx, 0.03, wz + 0.32), 0.62, 0.84, frame=fs)
    _rot_collider(m, (wx, wz), yr, 1.0, 0.55, 1.3)
    # banniere de faction sur hampe (fond)
    bm.banner_stand(m, r, "banniere", (0.0, -RW + 0.55), 4, mat="cut_banner_md" if d else "cut_banner_m")
    m.collide((-0.1, 0.0, -RW + 0.45, 0.1, 2.75, -RW + 0.65))
    # tapis rond, sol
    m.plane_xz(r, "tapis", -2.15, -2.15, 2.15, 2.15, 0.034, "cut_rug_round")
    bm.patch(m, r, "sol_terre", C, 6.8, 6.8, y=0.021, mat="cut_patch_dirt")
    bm.patch(m, r, "dallage_entree", (0.0, RW + 0.55), 2.6, 1.2, y=0.027, mat="cut_patch_stone")
    if d:
        bm.patch(m, r, "brulure", bm.polar(2.3, 120.0), 1.5, 1.3, y=0.037, mat="cut_scorch")
    # PNJ
    op = bm.polar(2.1, 146.0)
    npc.append(((op[0], 0.0, op[1]), bm.mc_yaw(ex - op[0], ez - op[1]), "officier"))
    ap = bm.polar(1.65, 297.0)
    npc.append(((ap[0], 0.0, ap[1]), bm.mc_yaw(dx - ap[0], dz - ap[1]), "aide_de_camp"))
    if not d:
        npc.append(((-1.0, 0.0, PZ + 0.45), 0.0, "garde"))
    npc.append(((1.0, 0.0, PZ + 0.45), 0.0, "garde"))
    return seats, beds, npc, src


def _rot_collider(m, c, yaw, w, d, h, dz_=0.0):
    """Colliders d'un meuble w x d tourne de yaw autour de c (decale de dz_ en profondeur locale) : decoupe le long de
    son grand axe en troncons de <= 0,36 bloc, chacun sa boite englobante (serree meme pour un meuble en biais)."""
    R = bm.rot(y=yaw)
    n = max(1, int(math.ceil(w / 0.25)))
    for k in range(n):
        xa, xb = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        pts = [R @ np.array([sx, 0, sz * d / 2 + dz_]) for sx in (xa, xb) for sz in (-1, 1)]
        xs = [c[0] + p[0] for p in pts]
        zs = [c[1] + p[2] for p in pts]
        m.collide((min(xs), 0.0, min(zs), max(xs), h, max(zs)))


def _bed_collider(m, c, yaw, L, W, h):
    """Le lit : meme decoupe que _rot_collider."""
    _rot_collider(m, c, yaw, L, W, h)


def outside(m, r, rng):
    bm.patch(m, r, "sol_herbe_g", (-R2 + 0.2, R2 + 0.4), 1.6, 1.0, y=0.03)
    bm.patch(m, r, "sol_herbe_d", (R2 - 0.2, R2 + 0.4), 1.6, 1.0, y=0.031, flip=True)
    bm.scatter_grass(m, r, "herbe", ((-3.6, 3.1), (-2.6, 4.3), (2.9, 4.2), (3.7, 2.9), (-4.6, -0.5), (4.6, 0.6),
                                     (-3.0, -3.9), (3.2, -3.8), (0.6, -4.6), (-0.9, 4.75)), rng)
    for i, (x, z) in enumerate(((-2.2, 4.5), (1.4, 4.85), (3.65, 4.15))):
        bm.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.06, 0.1), rng)


def build_standing(st):
    m = bm.Model("bataille_tente_%s_%s" % (KIND, st))
    r = m.root
    rng = random.Random(1419 + len(st))
    pavilion(m, r, st)
    seats, beds, npc, src = interior(m, r, st, rng)
    outside(m, r, rng)
    d = st == "endommagee"
    req = tuple("sway_%d" % k for k in range(4) if not (d and k == 2))
    ring = [(bm.polar(1.15, a)[0], 0.0, bm.polar(1.15, a)[1]) for a in range(0, 360, 45)]
    meta = dict(light=12 if st == "intacte" else 10, sources=src, required=req, seats=seats, beds=beds, npc=npc,
                inside=INSIDE, centre=(-0.12, -0.12, 0.12, 0.12), ring_pts=ring)
    return m, meta


def build_destroyed():
    st = "detruite"
    m = bm.Model("bataille_tente_%s_%s" % (KIND, st))
    r = m.root
    rng = random.Random(1423)
    # mat brise (moignon) ; la toile s'effondre en cone bas depuis son sommet
    hs = 2.35
    m.box(r, "mat_moignon", -0.1, 0.0, -0.1, 0.1, hs, 0.1, {"all": "bark", "-y": None})
    for k, (dx, dz, hh) in enumerate(((-0.05, -0.05, 0.16), (0.05, 0.04, 0.22), (0.0, 0.06, 0.1))):
        m.box(r, "mat_eclat_%d" % k, dx - 0.035, hs, dz - 0.035, dx + 0.035, hs + hh, dz + 0.035, "end")
    m.collide((-0.12, 0.0, -0.12, 0.12, hs, 0.12))
    A = np.array([0.0, hs + 0.05, 0.0])
    for k in range(N):
        if k in (2, 9):
            continue
        a0, a1 = PH + 2 * math.pi * k / N, PH + 2 * math.pi * (k + 1) / N
        kind = "ab"[k % 2]
        rr = R2 - 0.25 + 0.3 * math.sin(k * 1.7)
        yy = 0.05 + 0.25 * (k % 3 == 0)
        p0, p1 = bm.ring_point(C, 0.28, hs - 0.05, a0), bm.ring_point(C, 0.28, hs - 0.05, a1)
        q0, q1 = bm.ring_point(C, rr, yy, a0), bm.ring_point(C, rr, yy, a1)
        bm._gore(m, r, "toile_%d" % k, p0, p1, q0, q1, "cut_cone_lo_d" + kind, bm.CONE_LO[1], "cut_cone_lo_di" + kind,
                 axis=(0, 0, 0))
        _ = A
    # mat superieur couche, couronne doree tombee
    with m.prop("mat_couche"):
        m.box(r, "mat_couche", 0.6, 0.0, -0.1, 5.0, 0.2, 0.1, {"all": "bark", "+x": "end", "-x": "end"}, rot=bm.rot(y=-38, z=4))
    bm.ground_prop(m, "mat_couche")
    with m.prop("couronne_sol"):
        m.box(r, "couronne_sol", 3.55, 0.0, -2.95, 4.0, 0.08, -2.5, "gold", rot=bm.rot(y=20, x=4))
    bm.ground_prop(m, "couronne_sol")
    # lambrequins a couronne tombes, banniere au sol, pans de toile
    for i, (x, z, a, mat) in enumerate(((-3.2, 2.9, 30, "cut_crown_da"), (3.4, 2.4, -50, "cut_crown_db"), (-4.0, -1.0, 80, "cut_crown_da"))):
        m.sprite(r, "couronne_tombee_%d" % i, (x, 0.064 + 0.004 * i, z), 1.4, 0.5, bm.rot(y=a) @ bm.rot(x=-90), mat)
    m.plane_xz(r, "banniere_sol", 1.0, RW + 0.1, 1.85, RW + 1.5, 0.05, "cut_banner_md")
    # poteaux d'entree : l'un debout, l'autre brise
    bm.post(m, r, "poteau_entree_0", -PX, PZ, 4.1, w=0.24, cap_y=Y2 - 0.1, finial="spear", collars=(1.3, 3.5))
    m.collide((-PX - 0.14, 0.0, PZ - 0.14, -PX + 0.14, 4.1, PZ + 0.14))
    m.beam(r, "poteau_entree_brise", PX - 0.12, 0.0, PZ - 0.12, PX + 0.12, 0.9, PZ + 0.12)
    m.box(r, "poteau_entree_eclat", PX - 0.06, 0.9, PZ - 0.04, PX + 0.02, 1.05, PZ + 0.05, "beam_v")
    m.collide((PX - 0.14, 0.0, PZ - 0.14, PX + 0.14, 0.9, PZ + 0.14))
    with m.prop("poteau_entree_chute"):
        m.box(r, "poteau_entree_chute", 2.0, 0.0, PZ + 0.3, 5.0, 0.24, PZ + 0.54, {"all": "beam_h", "+x": "end", "-x": "end"},
              rot=bm.rot(y=40))
    bm.ground_prop(m, "poteau_entree_chute")
    # debris et materiel abandonne autour
    fr = bm.Frame((3.3, 0.21, -0.6), bm.rot(x=-86, z=3, y=-70))
    bm.bookcase(m, r, "bibliotheque", (3.3, -0.6), w=1.4, h=2.1, d=0.42, shelves=4, frame=fr)
    bm.ground_prop(m, "bibliotheque")
    m.collide((2.5, 0.0, -1.7, 4.1, 0.48, 0.5))
    for i, (x, z) in enumerate(((3.0, 0.4), (2.7, -2.4), (4.6, 0.9), (3.4, 1.2), (2.6, -0.4))):
        with m.prop("livre_%d" % i):
            bm.book(m, r, "livre_%d" % i, (x, 0.0, z), w=0.2, d=0.27, h=0.055, yaw=rng.uniform(0, 180))
    bm.chest(m, r, "coffre", (-3.0, 3.0), w=0.82, h=0.46, d=0.46, yaw=35.0)
    m.collide((-3.45, 0.0, 2.55, -2.55, 0.56, 3.45))
    with m.prop("couvercle"):
        m.box(r, "couvercle", -2.4, 0.0, 3.5, -1.6, 0.1, 3.95, {"all": "iron_s", "+y": "chest_top"}, rot=bm.rot(y=20, z=4))
    bm.ground_prop(m, "couvercle")
    fr = bm.Frame((-3.6, 0.0, -2.2), bm.rot(z=-86, y=30))
    bm.armour_stand(m, r, "mannequin", (-3.6, -2.2))
    for b in m.boxes:
        if b.prop == "mannequin" or b.name.startswith("mannequin_heaume"):
            b.prop = "mannequin"
    bm.tilt_prop(m, "mannequin", (-3.6, 0.3, -2.2), bm.rot(z=-84, x=3, y=30))
    m.collide((-4.4, 0.0, -2.7, -2.8, 0.45, -1.7))
    for i, (x, z, L, a) in enumerate(((-1.6, RW + 0.6, 1.2, 25), (2.4, RW + 0.4, 0.9, -40), (-4.3, 1.2, 1.0, 95),
                                      (0.4, -RW - 0.5, 1.1, 10))):
        with m.prop("planche_%d" % i):
            bm.plank_debris(m, r, "planche_%d" % i, (x, 0.0, z), L, a)
        bm.ground_prop(m, "planche_%d" % i)
    with m.prop("lanterne_sol"):
        fr = bm.Frame((-0.6, 0.16, RW + 0.8), bm.rot(z=84, y=-30))
        for nm, lo, hi in (("socle", (-0.15, -0.02, -0.15), (0.15, 0.1, 0.15)), ("cage", (-0.13, 0.1, -0.13), (0.13, 0.4, 0.13)),
                           ("toit", (-0.15, 0.4, -0.15), (0.15, 0.5, 0.15))):
            m.box(r, "lanterne_sol_" + nm, -0.6 + lo[0], 0.16 + lo[1], RW + 0.8 + lo[2], -0.6 + hi[0], 0.16 + hi[1],
                  RW + 0.8 + hi[2], "iron", frame=fr)
    bm.ground_prop(m, "lanterne_sol")
    fr = bm.Frame((0.3, 0.05, RW + 1.0), bm.rot(x=-80, y=-25))
    with m.prop("bouclier"):
        bm.shield(m, r, "bouclier", (0.3, 0.05, RW + 1.0), 0.6, 0.8, frame=fr)
    bm.ground_prop(m, "bouclier")
    bm.lying_sword(m, r, "epee", (-2.2, RW + 0.4), yaw=-40)
    bm.patch(m, r, "papiers_sol", (2.6, 2.9), 1.5, 1.2, y=0.044, mat="cut_papers")
    bm.patch(m, r, "brulure_0", (-1.6, -1.2), 2.4, 2.2, y=0.037, mat="cut_scorch")
    bm.patch(m, r, "brulure_1", (2.0, 1.8), 1.6, 1.4, y=0.038, mat="cut_scorch")
    bm.patch(m, r, "sol_terre", C, 6.8, 6.8, y=0.021, mat="cut_patch_dirt")
    for i, k in enumerate((5, 9, 13)):
        f = bm.ring_point(C, R2 + 1.05, 0.0, PH + 2 * math.pi * k / N)
        bm.stake(m, r, "piquet_%d" % i, f[0], f[2], yaw=15 * i)
        bm.rope_line(m, m.detail, "corde_%d" % i, (f[0], 0.18, f[2]), (f[0] * 0.85, 0.07, f[2] * 0.85), n=2)
    outside(m, r, rng)
    meta = dict(light=0, sources=(), required=(), seats=[], beds=[], npc=[], inside=INSIDE, centre=None, ring_pts=[])
    return m, meta


def build(st):
    return build_destroyed() if st == "detruite" else build_standing(st)


def cut(e):
    """Coupe des planches : on ote le toit, le lambrequin et les parois avant."""
    fr, to = np.array(e["from"], float), np.array(e["to"], float)
    c = (fr + to) / 2 / 16
    y, z = c[1], -c[2]
    canvas_ = e["name"].startswith("cut_") and not e["name"].startswith(("cut_banniere", "cut_tapis", "cut_lit"))
    if canvas_ and y > 2.4:
        return False
    if canvas_ and z > 0.5 and e["name"].startswith(("cut_paroi", "cut_rideau")):
        return False
    if y > Y2 + 0.4:
        return "lustre" in e["name"] or "mat" == e["name"]
    return True


def main(states=bm.STATES):
    """Genere les etats demandes (les trois par defaut ; un etat seul pour les generer en parallele : l'emprise
    commune est toujours calculee sur les trois). "planches" : planches et reembarquement depuis les fichiers."""
    if tuple(states) == ("planches",):
        return bm.boards_from_disk(KIND, cut=cut, yaw=-30.0, pitch=24.0, zoom=0.6), {}
    allb = {st: build(st) for st in bm.STATES}
    ext = bm.common_extent([b[0] for b in allb.values()])
    builds = {st: allb[st] for st in states}
    return bm.finish_type(KIND, builds, yaw=-30.0, pitch=24.0, zoom=0.6, cut=cut, ext=ext, boards=len(builds) == 3)


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or bm.STATES)
