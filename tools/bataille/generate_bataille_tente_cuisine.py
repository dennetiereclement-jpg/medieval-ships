"""bataille_tente_cuisine_<etat> (1.41.0, groupe P, 13 variantes) : TENTE DE CUISINE de campagne (NOUVELLE), 3 etats.

Silhouette (differente de la forge) : grand AUVENT OUVERT sur trois cotes, faitiere basse dans le sens de la LARGEUR
(4,5 blocs), versants avant / arriere de toile RAYEE (couleur principale / secondaire), au milieu un LANTERNON
d'evacuation de la fumee (petit toit sureleve au-dessus d'une fente de la faitiere, d'ou sort la fumee), 8 poteaux
de bois dore (4 devant, 4 derriere), poteaux de pignon, lambrequins festonnes rayes a galon (wave_), coupe-vent de
toile au fond et a gauche, haubans aux piquets tailles.
Interieur (9,2 x 7 blocs) : au centre, FOYER ouvert (cercle de pierres noircies, buches, braises pulse_, flammes
flip_feu_f0..f2) sous une GRANDE MARMITE de fonte suspendue (os sway_0, chaines en V) a une traverse portee par
deux chevalets en X ; vapeur (fx_steam_0 / fx_steam_1), fumee vers le lanternon (fx_smoke_0), braises (fx_ember_0).
Table de preparation a gauche (planche a decouper, couperet, choux, carottes, oignons, pain, jambon), table du fond
a droite (pots, cruches, louches, poele), etagere de provisions (pots, fromages, pains), tonneaux, sacs de farine
empiles, caisse de legumes, tas de bois, jambons et saucissons pendus, lanternes (sway_ + glow). Sol de terre battue.
Etats (meme emprise) : intacte (light 13) ; endommagee (toile trouee, poteau avant droit casse et versant affaisse,
chevalet droit effondre : la marmite est tombee et renversee pres du feu, table renversee, legumes epars, tonneau
couche, feu bas fumant, light 7) ; detruite (auvent effondre en lambeaux, poteaux casses ou couches, lanternon a
terre, foyer froid, marmite renversee, tables brisees, tonneaux defonces, sacs eventres, light 0).
Descripteur : "npc" (cuisinier a la marmite, aide a la table), "faction" (variantes faction1..7).
    python3 tools/bataille/generate_bataille_tente_cuisine.py [intacte|endommagee|detruite ...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_p as bp  # noqa: E402

P = bp.P
KEY = "cuisine"
X1, Z1 = 4.6, 3.45                    # poteaux d'angle (x = +-X1 avec le debord), avant / arriere (z = +-Z1)
YE, YR = 2.9, 4.5                      # avant-toit, faitiere (toile)
OV = 0.2
KS = (YR - YE) / Z1                    # pente des versants
GAP = 0.62                             # demi-largeur de la fente de la faitiere (lanternon)
VX = 2.5                               # demi-longueur du lanternon
FIRE = (0.0, 0.08, -0.45)
BAR_Y = 2.35
HOOK = (0.0, BAR_Y - 0.1, FIRE[2])
POSTS_X = (-4.45, -1.5, 1.5, 4.45)
TRESTLE_X = 1.25
LIGHT = {"intacte": 13, "endommagee": 7, "detruite": 0}


def roof_y(z):
    return YR - KS * abs(z)


def structure(m, r, state, rng):
    d = state == "detruite"
    if d:
        for i, x in enumerate(POSTS_X):
            for sz in (-1, 1):
                if (i + (sz > 0)) % 2:
                    bp.broken_pole(m, r, "poteau_moignon_%d_%d" % (i, sz > 0), (x, sz * Z1), 0.55 + 0.3 * (i % 3), w=0.2)
                else:
                    bp.lying_beam(m, m.detail, "poteau_couche_%d_%d" % (i, sz > 0), (x, sz * Z1),
                                  (x + (1.4 if x < 0 else -1.4), sz * (Z1 - 1.3)), w=0.19)
        bp.rod(m, m.detail, "faitiere_tombee", (-4.3, 0.14, 0.5), (3.9, 0.95, -0.4), w=0.2, mat="beam_h")
        bp.broken_pole(m, r, "poteau_pignon_g", (-X1, 0.0), 1.5, w=0.2, lean=(10.0, 0.0))
        return
    dm = state == "endommagee"
    for i, x in enumerate(POSTS_X):
        for sz in (-1, 1):
            if dm and sz > 0 and i == 3:
                bp.broken_pole(m, r, "poteau_casse", (x, sz * Z1), 1.05, w=0.2)
                bp.lying_beam(m, m.detail, "poteau_tombe", (x + 0.3, Z1 + 0.35), (x - 0.7, Z1 + 1.3), w=0.18)
                continue
            m.beam(r, "poteau_%d_%d" % (i, sz > 0), x - 0.1, 0.0, sz * Z1 - 0.1, x + 0.1, YE, sz * Z1 + 0.1)
            m.box(r, "poteau_socle_%d_%d" % (i, sz > 0), x - 0.14, 0.0, sz * Z1 - 0.14, x + 0.14, 0.14, sz * Z1 + 0.14,
                  {"all": "iron", "-y": None})
            m.box(r, "poteau_bague_%d_%d" % (i, sz > 0), x - 0.115, YE - 0.3, sz * Z1 - 0.115, x + 0.115, YE - 0.23,
                  sz * Z1 + 0.115, "brass")
    for sz in (-1, 1):
        x1 = (POSTS_X[2] + 0.1) if (dm and sz > 0) else X1 + 0.05
        m.beam(r, "sabliere_%d" % (sz > 0), -X1 - 0.05, YE, sz * Z1 - 0.1, x1, YE + 0.14, sz * Z1 + 0.1)
    # pignons : poteaux de faitiere aux deux bouts, faitiere, chevrons
    for sx in (-1, 1):
        m.beam(r, "poteau_pignon_%d" % (sx > 0), sx * X1 - 0.1, 0.0, -0.1, sx * X1 + 0.1, YR - 0.12, 0.1)
        m.box(r, "poteau_pignon_socle_%d" % (sx > 0), sx * X1 - 0.14, 0.0, -0.14, sx * X1 + 0.14, 0.14, 0.14,
              {"all": "iron", "-y": None})
    m.beam(m.detail, "faitiere", -X1 - 0.12, YR - 0.32, -0.09, X1 + 0.12, YR - 0.14, 0.09)
    for i, x in enumerate((-X1 + 0.02, -1.5, 1.5, X1 - 0.02)):
        for sz in (-1, 1):
            if dm and sz > 0 and i == 3:
                continue
            a = (x, YE + 0.1, sz * (Z1 - 0.12))
            b = (x, YR - 0.36, sz * 0.12)
            bp.rod(m, m.detail, "chevron_%d_%d" % (i, sz > 0), a, b, w=0.12, mat="beam_h")
    # lanternon : potelets sur la faitiere, faitiere du lanternon
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.beam(m.detail, "potelet_%d_%d" % (sx > 0, sz > 0), sx * VX - 0.06, roof_y(GAP) - 0.05, sz * GAP - 0.06,
                   sx * VX + 0.06, 4.78, sz * GAP + 0.06)
        m.beam(m.detail, "lanternon_ferme_%d" % (sx > 0), sx * VX - 0.06, 4.7, -GAP - 0.06, sx * VX + 0.06, 4.8, GAP + 0.06)
    m.beam(m.detail, "lanternon_faitiere", -VX - 0.1, 5.02, -0.06, VX + 0.1, 5.12, 0.06)
    for sx in (-1, 1):
        m.beam(m.detail, "lanternon_poincon_%d" % (sx > 0), sx * VX - 0.05, 4.8, -0.05, sx * VX + 0.05, 5.02, 0.05)


def canvas(m, r, state, rng):
    """Versants rayes, lanternon, lambrequins, coupe-vent, banniere. Renvoie le prochain wave_."""
    k = 0
    if state == "detruite":
        return collapsed(m, r, rng, k)
    dm = state == "endommagee"
    sfx = "_dmg" if dm else ""
    top, und = "cut_k_roof" + sfx, "cut_k_roof" + sfx + "_in"
    ez = Z1 + OV
    ye = YE - OV * KS
    xs = (-X1 - 0.15, -VX, VX, X1 + 0.15)
    W = xs[3] - xs[0]
    for sz, nm in ((1, "av"), (-1, "ar")):
        for j in range(3):
            xa, xb = xs[j], xs[j + 1]
            u0, u1 = (xa - xs[0]) / W, (xb - xs[0]) / W
            zt = GAP if j == 1 else 0.0
            v0 = zt / ez
            if dm and sz > 0 and j == 2:
                bp.slope(m, r, "toit_%s_%d" % (nm, j), (zt, roof_y(zt)), (sz * ez, 1.55), xa, xb, top, und, axis="x",
                         sub=(u0, v0, u1, 1.0))
                continue
            bp.slope(m, r, "toit_%s_%d" % (nm, j), (sz * zt, roof_y(zt)), (sz * ez, ye), xa, xb, top, und, axis="x",
                     sub=(u0, v0, u1, 1.0))
    # lanternon (petit toit sureleve au-dessus de la fente)
    for sz, nm in ((1, "av"), (-1, "ar")):
        bp.slope(m, r, "event_%s" % nm, (0.0, 5.18), (sz * (GAP + 0.38), 4.62), -VX - 0.2, VX + 0.2, "cut_k_vent",
                 "cut_k_vent_in", axis="x")
    # lambrequins rayes festonnes (wave_) devant et derriere
    val = "cut_k_val_dmg" if dm else "cut_k_val"
    for sz in (1, -1):
        for j in range(4):
            xa, xb = -X1 - 0.15 + j * (2 * X1 + 0.3) / 4, -X1 - 0.15 + (j + 1) * (2 * X1 + 0.3) / 4
            if dm and sz > 0 and j == 3:
                continue
            wb = m.bone("wave_%d" % k, r, pivot=((xa + xb) / 2, ye, sz * (ez + 0.03)))
            k += 1
            bp.panel_x(m, wb, "lambrequin_%d_%d" % (sz > 0, j), xa, xb, ye - 0.5, ye + 0.02, sz * (ez + 0.03), val,
                       in_mat=False if dm else "cut_k_val_in", facing=sz, off=0.012, sub=(j / 4.0, 0.0, (j + 1) / 4.0, 1.0))
    # coupe-vent de toile : fond et moitie arriere gauche
    wall = "cut_k_wall"
    bp.panel_x(m, r, "paroi_ar", -X1, X1, 0.35, YE - 0.05, -Z1 - 0.12, wall, facing=-1)
    bp.panel_z(m, r, "paroi_g", -Z1, 0.2, 0.35, YE - 0.05, -X1 - 0.12, wall, facing=-1, sub=(0.0, 0.0, 0.42, 1.0))
    # banniere a blason au poteau de pignon gauche (wave_)
    wb = m.bone("wave_%d" % k, r, pivot=(-X1 - 0.24, 3.7, 0.0))
    k += 1
    bp.panel_z(m, wb, "banniere", -0.4, 0.4, 2.35, 3.7, -X1 - 0.24, "cut_pbanner", in_mat="cut_pbanner", facing=-1,
               off=0.012)
    bp.panel_z(m, wb, "banniere_blason", -0.26, 0.26, 2.78, 3.3, -X1 - 0.29, "blason", in_mat=False, facing=-1, off=0.0)
    m.box(r, "banniere_potence", -X1 - 0.3, 3.7, -0.48, -X1 - 0.12, 3.78, 0.48, "iron")
    return k


def collapsed(m, r, rng, k):
    sheets = (((-2.3, 0.45, 1.5), 4.6, 3.0, 3.0, -12.0, 16.0, 0), ((2.2, 0.35, 1.8), 4.4, 2.8, -8.0, -9.0, -18.0, 1),
              ((-1.8, 0.5, -1.8), 4.4, 2.9, -4.0, 15.0, 10.0, 2), ((2.3, 0.7, -1.6), 3.6, 2.6, 10.0, 18.0, -20.0, 3),
              ((0.2, 0.95, -0.2), 3.6, 1.6, 0.0, -24.0, 3.0, 4))
    for i, (cc, w, h, yaw, ax, az, s) in enumerate(sheets):
        sub = ((s % 3) / 3.0, 0.0, (s % 3 + 1) / 3.0, 1.0) if s < 3 else None
        bp.collapsed_sheet(m, r, "toile_effondree_%d" % i, cc, w, h, yaw, ax, az, "cut_k_rag", "cut_k_rag_in", sub=sub)
    # lanternon tombe a terre (pans de toile, faitiere)
    bp.rod(m, m.detail, "lanternon_tombe", (-1.9, 0.08, 2.6), (1.4, 0.3, 2.9), w=0.11, mat="beam_h")
    bp.panel_x(m, r, "paroi_ar_lambeau", -3.8, -0.4, 0.35, 1.5, -Z1 - 0.12, "cut_k_wall", facing=-1,
               sub=(0.05, 0.3, 0.45, 1.0))
    return k


def hearth(m, r, state, rng):
    """Foyer ouvert, chevalets, traverse, marmite suspendue (ou renversee), feu selon l'etat."""
    cx, _cy, cz = FIRE
    d = state == "detruite"
    n = 12
    lift0 = getattr(m, "lift", 0.003)
    m.lift = 0.003                     # pierres du foyer : au ras du lit de cendres (tournees sur y : pas de dessous)
    for i in range(n):
        a = i * 360.0 / n + rng.uniform(-6, 6)
        ar = math.radians(a)
        x, z = cx + 0.72 * math.cos(ar), cz - 0.58 * math.sin(ar)
        w, h, dd = rng.uniform(0.24, 0.32), rng.uniform(0.13, 0.2), rng.uniform(0.17, 0.22)
        with m.prop("pierre_feu_%d" % i):
            m.box(r, "pierre_feu_%d" % i, x - w / 2, 0.0, z - dd / 2, x + w / 2, h, z + dd / 2,
                  {"all": "block_d", "-y": None}, rot=bp.rot(y=a + 90 + rng.uniform(-8, 8)))
    for i, (a, tilt, L) in enumerate(((15, 8, 0.72), (80, -7, 0.64), (140, 9, 0.68), (-35, -9, 0.6))):
        y = 0.05 + 0.035 * i
        m.box(r, "buche_feu_%d" % i, cx - L / 2, y, cz - 0.05, cx + L / 2, y + 0.1, cz + 0.05,
              {"all": "char", "+x": "end", "-x": "end"}, rot=bp.rot(y=a, z=tilt))
    m.lift = lift0
    m.box(r, "lit_cendres_0", cx - 0.55, 0.0, cz - 0.32, cx + 0.55, 0.035, cz + 0.32, "ash")
    m.box(r, "lit_cendres_1", cx - 0.42, 0.0, cz - 0.42, cx + 0.42, 0.035, cz + 0.42, "ash")
    if state != "detruite":
        pu = m.bone("pulse_0", r, pivot=(cx, 0.06, cz))
        bp.embers_bed(m, pu, "braises", (cx - 0.42, cz - 0.3), (cx + 0.42, cz + 0.3), 0.04, rng,
                      n=10 if state == "intacte" else 6, s=(0.07, 0.13), mat="glow_ember")
        if state == "intacte":
            bp.fire_flip(m, r, "feu", (cx, 0.1, cz), h=0.78, w=0.82, frames=3, tongues=2)
        else:
            bp.fire_flip(m, r, "feu", (cx, 0.08, cz), h=0.32, w=0.5, frames=2, tongues=1)
        m.fx("fx_ember_0", (cx + 0.05, 0.6, cz))
        m.fx("fx_smoke_0", (cx, 4.4 if state == "intacte" else 0.9, cz + 0.2))
    # chevalets en X, traverse
    for j, sx in enumerate((-1, 1)):
        if d or (state == "endommagee" and sx > 0):
            continue
        x = sx * TRESTLE_X
        for i, (fz, lean) in enumerate(((0.5, 0.0), (-0.5, 0.0))):
            foot = (x + sx * 0.08 * (i * 2 - 1), 0.0, cz + fz)
            top = (x, BAR_Y + 0.3, cz - fz * 0.55)
            bp.rod(m, m.detail, "chevalet_%d_%d" % (j, i), foot, top, w=0.13, mat="bark")
        m.box(m.detail, "chevalet_ligature_%d" % j, x - 0.11, BAR_Y - 0.14, cz - 0.11, x + 0.11, BAR_Y + 0.14, cz + 0.11, "rope_v")
    if state == "intacte":
        m.beam(m.detail, "traverse", -TRESTLE_X - 0.28, BAR_Y - 0.06, cz - 0.07, TRESTLE_X + 0.28, BAR_Y + 0.08, cz + 0.07,
               kind="bark")
        bp.hanging_cauldron(m, m.detail, 0, HOOK, 0.92, s=1.5)
        m.fx("fx_steam_0", (cx - 0.1, 1.85, cz))
        m.fx("fx_steam_1", (cx + 0.12, 1.9, cz + 0.08))
        # louche dans la marmite (detail)
        bp.rod(m, m.detail, "louche_manche", (0.18, 1.45, cz + 0.05), (0.38, 2.0, cz + 0.12), w=0.04, mat="beam_v")
    elif state == "endommagee":
        # chevalet droit effondre : traverse en biais, marmite tombee sur le flanc, ragout repandu (vapeur)
        bp.rod(m, m.detail, "traverse", (-TRESTLE_X - 0.2, BAR_Y, cz), (TRESTLE_X + 0.6, 0.08, cz + 0.3), w=0.13, mat="bark")
        bp.lying_beam(m, m.detail, "chevalet_tombe_0", (1.0, cz + 0.6), (2.2, cz - 0.4), w=0.12, mat="bark")
        bp.lying_beam(m, m.detail, "chevalet_tombe_1", (1.3, cz - 0.7), (2.4, cz + 0.5), w=0.12, mat="bark")
        fr = bp.Frame((1.1, 0.64, 0.55), bp.rot(z=-80.0) @ bp.rot(y=20.0))
        bp.cauldron(m, m.detail, "marmite", (1.1, 0.16, 0.55), s=1.5, frame=fr, soup=False)
        m.box(r, "ragout_repandu", 0.3, 0.0, 0.75, 1.2, 0.03, 1.3, "stew", rot=bp.rot(y=15.0))
        m.fx("fx_steam_0", (0.7, 0.3, 1.0))
    else:
        bp.lying_beam(m, m.detail, "traverse", (-1.9, cz + 0.8), (1.2, cz + 1.6), w=0.13, mat="bark")
        for j, (a, b) in enumerate((((-2.2, -1.4), (-1.0, -0.6)), ((1.4, -1.6), (2.3, -0.4)), ((1.8, 0.3), (0.9, 1.0)))):
            bp.lying_beam(m, m.detail, "chevalet_couche_%d" % j, a, b, w=0.12, mat="bark")
        fr = bp.Frame((-1.1, 0.64, 1.1), bp.rot(z=95.0) @ bp.rot(y=-30.0))
        bp.cauldron(m, m.detail, "marmite", (-1.1, 0.16, 1.1), s=1.5, frame=fr, soup=False)


def kitchen(m, r, state, rng):
    st = state
    det = m.detail
    # --- table de preparation a gauche
    if st == "intacte":
        bp.table(m, r, "table_prep", (-4.35, -2.3), (-3.55, 1.1), h=0.86)
        y = 0.86
        m.box(r, "planche_decouper", -4.15, y, -0.9, -3.6, y + 0.05, -0.2, {"all": "planks", "+y": "end"})
        bp.sword_flat(m, det, "couperet", (-3.85, y + 0.05, -0.45), yaw=80.0, L=0.55)
        for i, (x, z) in enumerate(((-4.05, 0.15), (-3.75, 0.35), (-4.0, 0.6))):
            bp.cabbage(m, det, "chou_%d" % i, (x, y, z), s=0.2)
        for i, (x, z) in enumerate(((-3.7, -1.3), (-3.75, -1.15), (-3.68, -1.0))):
            with m.prop("carotte_%d" % i):
                m.box(det, "carotte_%d" % i, x - 0.12, y, z - 0.03, x + 0.12, y + 0.05, z + 0.03, "carrot",
                      rot=bp.rot(y=10 * i))
        for i, (x, z) in enumerate(((-4.1, -1.6), (-4.0, -1.85), (-3.85, -1.7))):
            bp.cabbage(m, det, "oignon_%d" % i, (x, y, z), s=0.1, mat="onion")
        with m.prop("pain_table"):
            m.box(det, "pain_table", -4.1, y, 0.8, -3.75, y + 0.13, 1.0, "bread")
        with m.prop("jambon_table"):
            bp.rbox(m, det, "jambon_table", (-3.7, y + 0.08, -2.0), (0.32, 0.16, 0.18), "meat", bp.rot(y=30.0))
        bp.jar(m, det, "bol_table", (-4.1, y, -0.05), r=0.08, h=0.1, mat="planks")
    elif st == "endommagee":
        bp.table_over(m, r, "table_prep", (-3.6, 0.0, -0.6), L=3.0, W=0.8, h=0.86, yaw=95.0)
        for i, (x, z) in enumerate(((-2.6, 0.4), (-2.3, -0.4), (-2.0, 1.3), (-2.9, 1.7))):
            bp.cabbage(m, det, "chou_%d" % i, (x, 0.0, z), s=0.2)
        with m.prop("pain_table"):
            m.box(det, "pain_table", -2.5, 0.0, -1.2, -2.15, 0.13, -1.0, "bread")
    else:
        bp.lying_beam(m, r, "table_planche_0", (-4.2, -2.0), (-3.4, 0.8), w=0.1, mat="planks")
        bp.lying_beam(m, r, "table_planche_1", (-3.3, -1.5), (-2.4, 0.4), w=0.1, mat="planks")
        for i, (x, z) in enumerate(((-2.2, 0.9), (-3.1, 1.9))):
            bp.cabbage(m, det, "chou_%d" % i, (x, 0.0, z), s=0.18)
    # --- table du fond a droite (pots, cruches, louches, poele)
    if st != "detruite":
        bp.table(m, r, "table_fond", (1.6, -3.3), (4.1, -2.6), h=0.86)
        y = 0.86
        if st == "intacte":
            for i, x in enumerate((1.9, 2.3, 3.6)):
                bp.jar(m, det, "cruche_%d" % i, (x, y, -2.95), r=0.1, h=0.28)
            bp.cauldron(m, r, "pot_fond", (2.95, y, -2.95), s=0.6, soup=True)
            m.box(det, "poele", 3.2, y, -2.82, 3.55, y + 0.04, -2.68, "cauldron")
            m.box(det, "poele_manche", 3.55, y + 0.01, -2.77, 3.85, y + 0.035, -2.73, "beam_h")
            for i, x in enumerate((2.0, 2.4, 2.8)):
                m.box(det, "louche_%d" % i, x - 0.015, 1.2, -3.34, x + 0.015, 1.65, -3.3, "beam_v")
                m.box(det, "louche_cuiller_%d" % i, x - 0.05, 1.12, -3.36, x + 0.05, 1.2, -3.28, "iron")
            m.box(r, "barre_ustensiles", 1.7, 1.65, -3.38, 3.3, 1.71, -3.32, "iron")
        else:
            bp.jar(m, det, "cruche_0", (1.9, y, -2.95), r=0.1, h=0.28)
            with m.prop("cruche_tombee"):
                bp.rbox(m, det, "cruche_tombee", (2.6, 0.1, -2.1), (0.2, 0.2, 0.28), "block_l", bp.rot(x=90.0, y=30.0))
    else:
        bp.table_over(m, r, "table_fond", (2.8, 0.0, -2.8), L=2.4, W=0.7, h=0.86, yaw=-8.0)
    # --- etagere de provisions (fond gauche)
    if st != "detruite":
        bp.shelf(m, r, "etagere", -4.3, -2.5, -3.42, -3.02, levels=(0.45, 0.95, 1.45), h=1.75)
        for lv, y in enumerate((0.5, 1.0, 1.5)):
            for i in range(3):
                x = -4.0 + 0.5 * i + 0.08 * lv
                if st == "endommagee" and (i + lv) % 3 == 0:
                    continue
                if lv == 1:
                    with m.prop("fromage_%d_%d" % (lv, i)):
                        m.box(det, "fromage_%d_%d" % (lv, i), x - 0.13, y, -3.32, x + 0.13, y + 0.12, -3.1, "cheese")
                elif lv == 2:
                    with m.prop("pain_%d_%d" % (lv, i)):
                        m.box(det, "pain_%d_%d" % (lv, i), x - 0.14, y, -3.3, x + 0.14, y + 0.12, -3.12, "bread")
                else:
                    bp.jar(m, det, "pot_%d_%d" % (lv, i), (x, y, -3.22), r=0.09, h=0.24)
    else:
        bp.lying_beam(m, r, "etagere_couchee", (-4.2, -2.9), (-2.4, -2.3), w=0.1, mat="planks")
    # --- tonneaux, sacs de farine, caisse de legumes, tas de bois
    if st == "intacte":
        for i, (x, z) in enumerate(((4.05, -1.75), (4.05, -1.05), (4.05, -0.35))):
            bp.barrel(m, r, "tonneau_%d" % i, (x, 0.0, z), r=0.3, h=0.85)
    elif st == "endommagee":
        bp.barrel(m, r, "tonneau_0", (4.0, 0.0, -1.6), r=0.3, h=0.85)
        bp.barrel_side(m, r, "tonneau_1", (3.3, 0.0, -0.6), r=0.3, L=0.85, yaw=60.0)
    else:
        bp.barrel_side(m, r, "tonneau_0", (3.6, 0.0, -1.3), r=0.3, L=0.85, yaw=20.0, burst=True)
    sacks = ((4.0, 0.0, 0.55), (4.15, 0.0, 1.1), (3.95, 0.0, 1.65), (4.05, 0.48, 0.85))
    for i, c in enumerate(sacks):
        if (st == "endommagee" and i == 3) or (st == "detruite" and i % 2):
            continue
        bp.sack(m, r, "sac_farine_%d" % i, c, w=0.38, h=0.5, d=0.32, yaw=12.0 * i)
    if st != "detruite":
        with m.prop("caisse_legumes"):
            bp.crate(m, r, "caisse_legumes", (2.85, 0.0, 2.45), (3.6, 0.45, 3.1), brace=None, lid=False)
        for i, (x, z) in enumerate(((3.0, 2.65), (3.25, 2.85), (3.45, 2.6))):
            bp.cabbage(m, det, "chou_caisse_%d" % i, (x, 0.42, z), s=0.19)
    for i in range(5 if st != "detruite" else 3):
        z = 2.35 + 0.2 * (i % 3)
        y = 0.0 if i < 3 else 0.2
        bp.log(m, r, "buche_tas_%d" % i, (-3.75, y, z + (0.1 if i >= 3 else 0.0)), 0.95, 0.1, yaw=4.0 * i)

    # --- billot de boucher (devant a gauche), couperet, viande ; seaux, tabouret du cuisinier, corbeilles
    if st != "detruite":
        m.box(r, "billot_boucher", -2.95, 0.0, 2.15, -2.25, 0.62, 2.8, {"all": "bark", "+y": "end"})
        m.box(r, "billot_boucher_cercle", -2.97, 0.42, 2.13, -2.23, 0.48, 2.82, "iron")
        with m.prop("viande_billot"):
            bp.rbox(m, r, "viande_billot", (-2.6, 0.7, 2.45), (0.34, 0.16, 0.22), "meat", bp.rot(y=-20.0))
        bp.sword_flat(m, r, "couperet_billot", (-2.75, 0.62, 2.3), yaw=35.0, L=0.5)
        for i, (x, z) in enumerate(((0.95, 0.9), (-0.95, 0.85))):
            with m.prop("seau_%d" % i):
                m.box(r, "seau_%d" % i, x - 0.14, 0.0, z - 0.14, x + 0.14, 0.3, z + 0.14, {"all": "planks_v", "+y": "water"})
                m.box(r, "seau_cercle_%d" % i, x - 0.15, 0.2, z - 0.15, x + 0.15, 0.25, z + 0.15, "iron")
        with m.prop("tabouret"):
            m.box(r, "tabouret_assise", 0.35, 0.36, 1.2, 0.75, 0.44, 1.55, {"all": "planks", "+y": "end"})
            for i, (x, z) in enumerate(((0.38, 1.23), (0.66, 1.23), (0.38, 1.46), (0.66, 1.46))):
                m.box(r, "tabouret_pied_%d" % i, x, 0.0, z, x + 0.06, 0.36, z + 0.06, "beam_v")
        for i, (x, z, mat) in enumerate(((-1.9, 2.95, "carrot"), (-1.3, 3.05, "onion"))):
            with m.prop("corbeille_%d" % i):
                bp.crate(m, r, "corbeille_%d" % i, (x - 0.25, 0.0, z - 0.2), (x + 0.25, 0.3, z + 0.2), brace=None, lid=False)
            for j in range(3):
                bp.cabbage(m, r, "corbeille_%d_%d" % (i, j), (x - 0.12 + 0.12 * j, 0.27, z + 0.04 * (j % 2)), s=0.11, mat=mat)
    if st == "intacte":
        for i, x in enumerate((-3.6, -3.2, 3.2, 3.6)):
            m.box(r, "botte_corde_%d" % i, x - 0.012, 2.3, Z1 - 0.012, x + 0.012, YE, Z1 + 0.012, "rope_v")
            with m.prop("botte_%d" % i):
                m.box(r, "botte_%d" % i, x - 0.07, 2.0, Z1 - 0.06, x + 0.07, 2.3, Z1 + 0.06, "cabbage" if i % 2 else "onion")
    # --- jambons et saucissons pendus a la sabliere arriere
    if st == "intacte":
        for i, x in enumerate((-1.2, -0.8, 0.9, 1.25)):
            m.box(det, "pendu_corde_%d" % i, x - 0.012, 2.35, -Z1 - 0.012, x + 0.012, YE, -Z1 + 0.012, "rope_v")
            with m.prop("pendu_%d" % i):
                m.box(det, "pendu_%d" % i, x - 0.09, 1.95, -Z1 - 0.08, x + 0.09, 2.35, -Z1 + 0.08, "meat")


def lights(m, r, state, rng):
    if state == "detruite":
        with m.prop("lanterne_tombee"):
            bp.rbox(m, m.detail, "lanterne_tombee", (1.9, 0.13, 1.9), (0.26, 0.26, 0.3), "iron", bp.rot(z=90.0, y=10.0))
        return
    spots = [(-1.5, 1.7), (1.5, 1.7), (-1.5, -1.9)]
    for k, (x, z) in enumerate(spots, start=1):           # sway_0 = la marmite
        if state == "endommagee" and k == 2:
            continue
        # crochet sous le chevron (x = +-1.5)
        hy = roof_y(z) - 0.27
        bp.lantern(m, r, "lanterne_%d" % k, (x, hy, z), k, hang=True, chain=max(0.05, hy - 0.8 - 2.45))


def ropes(m, r, state, rng):
    d = state == "detruite"
    for sx in (-1, 1):
        for j, z in enumerate((-Z1, 0.0, Z1)):
            top = (sx * (X1 + 0.05), (YE - 0.05) if j != 1 else (YR - 0.3), z)
            foot = (sx * 5.75, z * 1.15)
            if d:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, j), (sx * (X1 - 0.5), 0.1, z), foot, slack=True, pulled=j == 1)
            elif state == "endommagee" and sx > 0 and j == 2:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, j), (sx * X1, 0.8, z), foot, slack=True)
            else:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, j), top, foot, sag=0.04)


def ground(m, r, state, rng):
    for i, (cx, cz) in enumerate(((-2.3, -1.75), (2.3, -1.75), (-2.3, 1.75), (2.3, 1.75))):
        if state != "intacte":
            break
        bp.patch(m, m.detail, "sol_terre_%d" % i, (cx, cz), 4.6, 3.5, y=0.012 + 0.004 * (i % 2), mat="cut_patch_dirt",
                 flip=bool(i % 2))
    bp.patch(m, m.detail, "sol_foyer", (FIRE[0], FIRE[2]), 2.4, 1.9, y=0.03 if state == "intacte" else 0.002,
             mat="cut_patch_lit" if state == "intacte" else "cut_patch_ash")
    bp.scatter_grass(m, m.detail, "herbe", ((-5.3, -2.0), (-5.4, 1.4), (5.3, -1.2), (5.4, 2.4), (-2.6, 4.1),
                                            (3.0, 4.2), (-0.6, -4.2), (1.9, -4.1), (5.1, -3.6), (-5.0, 3.6)), rng)
    for i, (x, z) in enumerate(((-4.95, 2.2), (4.9, 0.4), (1.2, 4.2), (-2.6, -4.0))):
        bp.rock(m, m.detail, "caillou_%d" % i, (x, z), (0.13, 0.07, 0.11), rng)


def colliders(m, state):
    d = state == "detruite"
    cz = FIRE[2]
    m.collide((-0.85, 0.0, cz - 0.7, 0.85, 0.22, cz + 0.7))            # cercle de pierres
    if state == "intacte":
        for sx in (-1, 1):
            m.collide((sx * TRESTLE_X - 0.15, 0.0, cz - 0.62, sx * TRESTLE_X + 0.15, BAR_Y + 0.3, cz - 0.38))
            m.collide((sx * TRESTLE_X - 0.15, 0.0, cz + 0.38, sx * TRESTLE_X + 0.15, BAR_Y + 0.3, cz + 0.62))
        m.collide((-0.48, 0.92, cz - 0.48, 0.48, 1.7, cz + 0.48))       # marmite suspendue
        m.collide((-4.35, 0.0, -2.3, -3.55, 0.86, 1.1))                 # table de preparation
        for i, (x, z) in enumerate(((4.05, -1.75), (4.05, -1.05), (4.05, -0.35))):
            m.collide((x - 0.3, 0.0, z - 0.3, x + 0.3, 0.85, z + 0.3))
    elif state == "endommagee":
        m.collide((-TRESTLE_X - 0.15, 0.0, cz - 0.62, -TRESTLE_X + 0.15, BAR_Y + 0.3, cz + 0.62))
        m.collide((0.75, 0.0, 0.1, 1.45, 0.75, 1.0))                      # marmite renversee
        m.collide((-4.0, 0.0, -2.1, -3.2, 0.8, 0.9))                      # table renversee
        m.collide((3.7, 0.0, -1.9, 4.3, 0.85, -1.3))
        m.collide((2.85, 0.0, -1.05, 3.75, 0.6, -0.15))
    else:
        m.collide((-1.6, 0.0, 0.6, -0.6, 0.75, 1.6))
        m.collide((3.2, 0.0, -1.7, 4.0, 0.6, -0.9))
    if not d:
        m.collide((1.6, 0.0, -3.3, 4.1, 0.86, -2.6))                      # table du fond
        m.collide((-4.3, 0.0, -3.42, -2.5, 1.75, -3.02))                   # etagere
        m.collide((2.85, 0.0, 2.45, 3.6, 0.45, 3.1))                       # caisse
        m.collide((3.75, 0.0, 0.35, 4.4, 0.95, 1.9))                       # sacs
    else:
        m.collide((1.6, 0.0, -3.2, 4.0, 0.7, -2.4))
    m.collide((-4.25, 0.0, 2.25, -3.25, 0.42, 2.95))                       # tas de bois
    if not d:
        m.collide((-2.97, 0.0, 2.13, -2.23, 0.62, 2.82))                   # billot de boucher
    if not d:
        for i, x in enumerate(POSTS_X):
            for sz in (-1, 1):
                h = 1.05 if (state == "endommagee" and sz > 0 and i == 3) else YE
                m.collide((x - 0.14, 0.0, sz * Z1 - 0.14, x + 0.14, h, sz * Z1 + 0.14))
        for sx in (-1, 1):
            m.collide((sx * X1 - 0.14, 0.0, -0.14, sx * X1 + 0.14, YR - 0.12, 0.14))


def build(state):
    m = bp.Model("bataille_tente_%s_%s" % (KEY, state))
    r = m.root
    if state != "intacte":
        m.lift = 0.025         # debris tournes poses au sol : releves de 1/3 px (au-dessus des plaques de sol)
    rng = random.Random(14200 + bp.STATES.index(state))
    structure(m, r, state, rng)
    hearth(m, r, state, rng)
    kitchen(m, m.detail, state, rng)           # mobilier et objets : os detail (hors controle des trous)
    canvas(m, r, state, rng)
    lights(m, m.detail, state, rng)
    ropes(m, r, state, rng)
    ground(m, r, state, rng)
    colliders(m, state)
    return m


REQUIRED = {
    "intacte": ("sway_0", "flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "pulse_0", "fx_steam_0", "fx_steam_1",
                "fx_smoke_0", "fx_ember_0", "flicker_1", "sway_1", "wave_0"),
    "endommagee": ("flip_feu_f0", "flip_feu_f1", "pulse_0", "fx_smoke_0", "fx_steam_0", "sway_1", "wave_0"),
    "detruite": (),
}
SOURCES = {
    "intacte": ({"p": (FIRE[0], 0.6, FIRE[2]), "r": 4.2, "k": 1.45}, {"p": (-1.5, 2.6, 1.7), "r": 2.0, "k": 0.7},
                {"p": (1.5, 2.6, 1.7), "r": 2.0, "k": 0.7}, {"p": (-1.5, 2.6, -1.9), "r": 2.0, "k": 0.7}),
    "endommagee": ({"p": (FIRE[0], 0.4, FIRE[2]), "r": 2.8, "k": 1.0}, {"p": (-1.5, 2.6, 1.7), "r": 2.0, "k": 0.6}),
    "detruite": (),
}
NPC = {"intacte": ({"pos": (0.0, 0.0, 0.75), "yaw": 180.0, "role": "cuisinier"},
                   {"pos": (-2.9, 0.0, -0.5), "yaw": 90.0, "role": "aide"}),
       "endommagee": ({"pos": (-0.3, 0.0, 1.6), "yaw": 180.0, "role": "cuisinier"},),
       "detruite": ()}


def main(states=bp.STATES):
    out = {}
    exts = []
    for st in states:
        m = build(st)
        model, rep = bp.finish(m, light=LIGHT[st], required=REQUIRED[st], sources=SOURCES[st], npc=NPC[st],
                               yaw=-30.0, pitch=24.0, zoom=0.6)
        out[st] = (model, rep)
        exts.append(rep["extent"])
    if tuple(states) == tuple(bp.STATES):
        bp.unify_extents(KEY, exts)
    else:
        bp.unify_files(KEY)            # generation partielle : emprise commune recalculee depuis les fichiers
    return out


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or bp.STATES)
