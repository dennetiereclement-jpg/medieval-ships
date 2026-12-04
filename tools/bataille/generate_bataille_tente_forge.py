"""bataille_tente_forge_<etat> (1.41.0, groupe P, 13 variantes) : TENTE DE FORGE militaire fonctionnelle, 3 etats.

Silhouette : grande tente a pignons, faitiere haute (5,9 blocs) portee par deux chevres (perches croisees en X qui
depassent au-dessus de la faitiere) devant et derriere, parois droites de 2,85 blocs, et une CHEMINEE de pierre claire
qui sort du versant gauche et monte au-dessus de la faitiere (chapeau de fer, fumee). Toile epaisse de la couleur :
plis, coutures doubles, bande de renfort secondaire a la faitiere, ourlet a galon, suie pres de la cheminee ; paroi
droite relevee au milieu (toile roulee, liens) pour la chaleur ; lambrequins festonnes a galon le long des
avant-toits (wavez_), rideaux d'entree retrousses (wave_), banniere a blason sur le pignon avant (wave_) ; haubans
tendus jusqu'a des piquets tailles (4 par cote, 2 devant, 2 derriere).
Interieur (9,2 x 7 blocs) : FOYER de pierre au fond a gauche (assises, contre-coeur de briques sombres, atre
incandescent, lit de charbon pulse_, flammes flip_feu_f0..f2, hotte en gradins sous la cheminee), grand SOUFFLET de
cuir sur treteaux (buse vers le foyer, levier), bac de trempe, GRANDE ENCLUME sur billot au centre (marteau,
etincelles), etabli au fond a droite (tenailles, marteaux, limes, fers a cheval, etau, heaume en reparation, lame
cassee) et panneau d'outils, mannequin d'armure (plastron, heaume), ratelier d'armes en reparation (epees, lances),
meule a aiguiser, bac a charbon et pelle, tonneau d'eau, sacs de charbon, caisse de pieces d'armure, lanternes
suspendues (sway_ + vitre glow flicker_). Sol de terre battue, reflet orange cuit du foyer.
Etats (meme emprise) : intacte (light 13) ; endommagee (toile trouee et brulee, poteau d'angle avant droit casse et
versant droit affaisse, etabli et tonneau renverses, mannequin tombe, armes eparses, une lanterne tombee eteinte, foyer
bas : braises et petites flammes, light 8) ; detruite (tente effondree : toiles en lambeaux drapees sur les debris,
chevres et poteaux casses ou couches, haubans detendus, piquets arraches, cheminee ecroulee a mi-hauteur, foyer
froid, enclume renversee, materiel abandonne, light 0).
Descripteur : "anvil" (zone de clic de l'enclume, intacte / endommagee), "npc" (forgeron a l'enclume, apprenti au
soufflet), "faction" (variantes faction1..7).
    python3 tools/bataille/generate_bataille_tente_forge.py [intacte|endommagee|detruite ...]
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_p as bp  # noqa: E402

P = bp.P
KEY = "forge"
X1, Z0, Z1 = 4.6, -3.5, 3.5           # parois (x = +-X1), fond, avant
YE, YR = 2.85, 5.9                    # avant-toit, faitiere (toile)
OV = 0.15                              # debord du toit
DW = 1.5                               # demi-largeur de l'entree
K = (YR - YE) / X1                     # pente du toit
HX0, HX1, HZ0, HZ1 = -4.35, -2.05, -3.3, -2.0     # foyer
CX0, CX1, CZ0, CZ1 = -3.6, -2.8, -3.25, -2.45    # cheminee
FIRE = (-3.2, 1.0, -2.55)              # pied des flammes
ANVIL = (0.1, 0.22, -0.25)             # centre du pied de l'enclume (sur le billot)
POSTS_Z = (Z0, -1.17, 1.17, Z1)
AZ = 0.45                              # chevres : en avant du pignon avant / en arriere du pignon arriere
LIGHT = {"intacte": 13, "endommagee": 8, "detruite": 0}


def roof_y(x):
    return YR - K * abs(x)


def aframe(m, r, nm, z, state, rng, fx=2.6):
    """Chevre : deux perches croisees en X au-dessus de la faitiere (pieds a x = +-2.6), ligature au croisement.
    Renvoie les sommets des perches."""
    tops = []
    for k, sg in enumerate((-1, 1)):
        foot = (sg * fx, 0.0, z)
        top = (-sg * 0.35, 6.75, z)
        if state == "detruite":
            continue
        with m.prop("%s_perche_%d" % (nm, k)):
            bp.rod(m, r, "%s_perche_%d" % (nm, k), foot, top, w=0.2, mat="bark")
        tops.append(top)
    if state != "detruite":
        m.box(r, nm + "_ligature", -0.17, 5.86, z - 0.15, 0.17, 6.12, z + 0.15, "rope_v")
    return tops


def frame_structure(m, r, state, rng):
    """Chevres, faitiere, poteaux de paroi, sablieres, chevrons, linteau de l'entree."""
    d = state == "detruite"
    tops = {}
    for nm, z in (("chevre_av", Z1 + AZ), ("chevre_ar", Z0 - AZ)):
        tops[nm] = aframe(m, r, nm, z, state, rng, fx=2.6)
    if not d:
        m.beam(m.detail, "faitiere", -0.1, YR - 0.27, Z0 - AZ - 0.15, 0.1, YR - 0.07, Z1 + AZ + 0.15)
        for sx in (-1, 1):
            m.beam(m.detail, "sabliere_%d" % (sx > 0), sx * X1 - 0.09, YE - 0.02, Z0 - 0.02, sx * X1 + 0.09, YE + 0.12,
                   Z1 + 0.02)
            for i, z in enumerate(POSTS_Z):
                if state == "endommagee" and sx > 0 and i == 3:
                    continue
                m.beam(r, "poteau_%d_%d" % (sx > 0, i), sx * X1 - 0.09, 0.0, z - 0.09, sx * X1 + 0.09, YE - 0.02,
                       z + 0.09)
                m.box(r, "ferrure_%d_%d" % (sx > 0, i), sx * X1 - 0.105, YE - 0.32, z - 0.105, sx * X1 + 0.105,
                      YE - 0.22, z + 0.105, "iron")
            for i, z in enumerate((-1.17, 1.17)):
                a = (sx * (X1 - 0.12), YE + 0.02, z)
                b = (sx * 0.12, YR - 0.32, z)
                bp.rod(m, m.detail, "chevron_%d_%d" % (sx > 0, i), a, b, w=0.13, mat="beam_h")
        m.beam(m.detail, "linteau", -DW - 0.1, YE - 0.12, Z1 - 0.2, DW + 0.1, YE, Z1 - 0.08)
        for sx in (-1, 1):
            m.beam(m.detail, "montant_porte_%d" % (sx > 0), sx * DW - 0.08, 0.0, Z1 - 0.2, sx * DW + 0.08, YE - 0.12, Z1 - 0.08)
        if state == "endommagee":
            bp.broken_pole(m, r, "poteau_casse", (X1, Z1), 1.15, w=0.18)
            bp.lying_beam(m, m.detail, "poteau_tombe", (X1 + 0.35, Z1 + 0.25), (X1 - 0.9, Z1 + 1.15), w=0.17)
    else:
        # chevres : moignons derriere, perches couchees devant ; faitiere tombee en travers
        for k, sg in enumerate((-1, 1)):
            bp.broken_pole(m, r, "chevre_ar_moignon_%d" % k, (sg * 2.6, Z0 - AZ), 1.3 + 0.5 * k, w=0.2,
                           lean=(-sg * 18.0, 0.0))
        bp.lying_beam(m, m.detail, "chevre_av_couchee_0", (-2.7, Z1 + 0.5), (0.4, Z1 + 1.3), w=0.19, mat="bark")
        bp.lying_beam(m, m.detail, "chevre_av_couchee_1", (2.9, Z1 + 0.1), (1.2, Z1 - 1.6), w=0.19, mat="bark")
        bp.rod(m, m.detail, "faitiere_tombee", (-0.9, 0.17, Z1 + 0.4), (0.5, 1.75, Z0 + 0.1), w=0.2, mat="beam_h")
        for sx in (-1, 1):
            for i, z in enumerate(POSTS_Z):
                if (i + (sx > 0)) % 2 == 0:
                    bp.broken_pole(m, r, "poteau_moignon_%d_%d" % (sx > 0, i), (sx * X1, z), 0.6 + 0.25 * (i % 3), w=0.18)
                else:
                    bp.lying_beam(m, m.detail, "poteau_couche_%d_%d" % (sx > 0, i), (sx * X1, z),
                                  (sx * (X1 - 1.9), z + (0.9 if i < 2 else -0.9)), w=0.17)
    return tops


def canvas(m, r, state, rng, k0=0):
    """Toile : versants, pignons, parois, rideaux, lambrequins, banniere. Renvoie le prochain numero wave_."""
    k = k0
    if state == "detruite":
        return collapsed(m, r, rng, k)
    dm = state == "endommagee"
    sfx = "_dmg" if dm else ""
    roof, roof_in = "cut_f_roof" + sfx, "cut_f_roof" + sfx + "_in"
    ex = X1 + OV
    # versant gauche (traverse par la cheminee)
    bp.slope(m, r, "toit_g", (0.0, YR), (-ex, YE - OV * K), Z0 - 0.12, Z1 + 0.12, roof, roof_in)
    if dm:
        bp.slope(m, r, "toit_d_ar", (0.0, YR), (ex, YE - OV * K), Z0 - 0.12, 0.0, roof, roof_in, sub=(0.0, 0.0, 0.5, 1.0))
        bp.slope(m, r, "toit_d_av", (0.0, YR), (ex, 1.75), 0.0, Z1 + 0.12, roof, roof_in, sub=(0.5, 0.0, 1.0, 1.0))
    else:
        bp.slope(m, r, "toit_d", (0.0, YR), (ex, YE - OV * K), Z0 - 0.12, Z1 + 0.12, roof, roof_in)
    tri = "cut_f_tri" + sfx
    bp.panel_x(m, r, "pignon_av", -X1, X1, YE, YR, Z1, tri, in_mat=tri + "_in", facing=1)
    bp.panel_x(m, r, "pignon_ar", -X1, X1, YE, YR, Z0, tri, in_mat=tri + "_in", facing=-1)
    wall = "cut_f_wall" + sfx
    bp.panel_x(m, r, "paroi_ar", -X1, X1, 0.03, YE, Z0, wall, in_mat=wall + "_in", facing=-1)
    # pan avant gauche RELEVE (toile roulee sous le pignon, liens) : la lueur du foyer se voit depuis l'entree
    bp.rolled(m, m.detail, "paroi_av_g_roulee", (-X1 + 0.06, YE - 0.13, Z1 + 0.1), (-DW - 0.06, YE - 0.13, Z1 + 0.1),
              r=0.12)
    bp.panel_x(m, r, "paroi_av_d", DW, X1, 0.03, YE, Z1, wall, in_mat=wall + "_in", facing=1, sub=(0.66, 0.0, 1.0, 1.0))
    bp.panel_z(m, r, "paroi_g", Z0, Z1, 0.03, YE, -X1, wall, in_mat=wall + "_in", facing=-1)
    # paroi droite : relevee au milieu (toile roulee) ; endommagee : le pan avant pend sous l'avant-toit affaisse
    bp.panel_z(m, r, "paroi_d_ar", Z0, -1.17, 0.03, YE, X1, wall, in_mat=wall + "_in", facing=1, sub=(0.0, 0.0, 0.33, 1.0))
    bp.rolled(m, r, "paroi_d_roulee", (X1 + 0.08, YE - 0.08, -1.12), (X1 + 0.08, YE - 0.08, 1.12), r=0.11)
    if dm:
        bp.panel_z(m, r, "paroi_d_av", 1.17, Z1, 0.55, 2.2, X1, wall, in_mat=wall + "_in", facing=1,
                   sub=(0.67, 0.25, 1.0, 1.0))
    else:
        bp.panel_z(m, r, "paroi_d_av", 1.17, Z1, 0.03, YE, X1, wall, in_mat=wall + "_in", facing=1,
                   sub=(0.67, 0.0, 1.0, 1.0))
    # lambrequins le long des avant-toits (os wavez_), festonnes, galon dore
    val = "cut_f_val_dmg" if dm else "cut_f_val"
    ye = YE - OV * K
    for sx in (-1, 1):
        for j, (za, zb) in enumerate(((Z0 - 0.1, -1.2), (-1.2, 1.2), (1.2, Z1 + 0.1))):
            if dm and sx > 0 and j == 2:
                continue
            wb = m.bone("wavez_%d" % (2 * j + (sx > 0)), r, pivot=(sx * (ex + 0.03), ye, (za + zb) / 2))
            bp.panel_z(m, wb, "lambrequin_%d_%d" % (sx > 0, j), za, zb, ye - 0.42, ye + 0.02, sx * (ex + 0.03),
                       val, in_mat=False if dm else "cut_f_val_in", facing=sx, off=0.012,
                       sub=(j / 3.0, 0.0, (j + 1) / 3.0, 1.0))
    # rideaux d'entree retrousses (wave_)
    for j, (x0, x1, sub) in enumerate(((-DW, -DW + 0.62, None), (DW - 0.62, DW, (1.0, 0.0, 0.0, 1.0)))):
        if dm and j == 1:
            continue
        wb = m.bone("wave_%d" % k, r, pivot=((x0 + x1) / 2, YE - 0.05, Z1 + 0.07))
        k += 1
        bp.panel_x(m, wb, "rideau_%d" % j, x0, x1, 0.1, YE - 0.05, Z1 + 0.07, "cut_curtain", in_mat="cut_curtain",
                   facing=1, off=0.012, sub=sub)
    # banniere a blason sur le pignon avant (wave_), traverse de fer sous le croisement de la chevre
    yb = 4.75                           # banniere lacee sur le pignon avant (son fourreau sur une corde)
    wb = m.bone("wave_%d" % k, r, pivot=(0.0, yb, Z1 + 0.09))
    k += 1
    m.plane_xy(wb, "banniere", -0.42, yb - 1.4, 0.42, yb, Z1 + 0.09, "cut_pbanner")
    m.plane_xy(wb, "banniere_blason", -0.27, yb - 0.92, 0.27, yb - 0.38, Z1 + 0.125, "blason")
    return k


def collapsed(m, r, rng, k):
    """Tente effondree : lambeaux de toile (dessus de la couleur, dessous dans l'ombre) drapes sur la faitiere
    tombee et sur les debris, a des angles tous differents."""
    # (centre, largeur, longueur, lacet, inclinaison x, inclinaison z, tranche de l'image)
    sheets = (((-2.2, 0.55, -0.9), 4.4, 3.3, 4.0, 8.0, -24.0, 0), ((2.0, 0.5, -0.6), 4.2, 3.4, -6.0, -6.0, 21.0, 1),
              ((-0.4, 0.3, 2.1), 3.8, 2.2, 12.0, -14.0, 6.0, 2), ((2.7, 0.22, 2.3), 2.4, 1.9, -25.0, 9.0, -8.0, 3),
              ((-3.0, 0.25, 2.2), 2.2, 1.6, 30.0, -10.0, 12.0, 4), ((-1.2, 1.0, -2.6), 2.8, 1.5, 3.0, 38.0, 4.0, 5))
    for i, (c, w, h, yaw, ax, az, s) in enumerate(sheets):
        sub = ((s % 3) / 3.0, 0.0, (s % 3 + 1) / 3.0, 1.0) if s < 3 else None
        bp.collapsed_sheet(m, r, "toile_effondree_%d" % i, c, w, h, yaw, ax, az, "cut_f_rag", "cut_f_rag_in", sub=sub)
    # pan de pignon encore accroche au moignon de la chevre arriere (pend)
    bp.panel_x(m, r, "pignon_ar_lambeau", -2.4, 1.2, 0.35, 1.6, Z0, "cut_f_wall_dmg", in_mat="cut_f_wall_dmg_in",
               facing=-1, sub=(0.1, 0.3, 0.55, 1.0))
    return k


def hearth(m, r, state, rng):
    """Foyer de pierre, contre-coeur, hotte en gradins, cheminee ; feu selon l'etat."""
    d = state == "detruite"
    bp.courses(m, r, "foyer_base", HX0, HX1, 0.0, 0.9, HZ0, HZ1, rng, mat="block", alt="block_l", alt_p=0.35,
               heights=(0.3,), lengths=(0.45, 0.55), jx=(0,), jzb=(0,))
    m.box(r, "foyer_ame", HX0 + P / 2, 0.0, HZ0 + P / 2, HX1 - P / 2, 0.9, HZ1 - P / 2, "block_s")
    for i, (x0, x1, z0, z1) in enumerate(((HX0, HX1, HZ1 - 0.2, HZ1), (HX0, HX0 + 0.2, -3.0, HZ1 - 0.2),
                                          (HX1 - 0.2, HX1, -3.0, HZ1 - 0.2))):
        m.box(r, "foyer_bord_%d" % i, x0, 0.9, z0, x1, 1.04 + 0.02 * (i % 2), z1, "block_d", ground=False)
    m.box(r, "foyer_cendres", HX0 + 0.2, 0.9, -3.0, HX1 - 0.2, 0.94, HZ1 - 0.2, "ash" if d else "char", ground=False)
    m.box(r, "contrecoeur", HX0, 0.9, HZ0, HX1, 1.8, -3.0, "brick_d")
    for i, (x0, x1) in enumerate(((HX0, HX0 + 0.22), (HX1 - 0.22, HX1))):
        m.box(r, "joue_%d" % i, x0, 1.04, -3.0, x1, 1.8, -2.65, "brick_d", ground=False)
    if state != "detruite":
        m.box(r, "glow_atre_fond", HX0 + 0.24, 0.94, -2.995, HX1 - 0.24, 1.62, -2.96,
              "glow_brick" if state == "intacte" else "block_s", ground=False)
    if d:
        # hotte et cheminee ecroulees a mi-hauteur : moignon dentele, pierres tombees, gravats
        m.box(r, "hotte_0", HX0, 1.8, HZ0, HX1, 2.15, -2.3, {"all": "brick_d", "-y": "block_s"})
        bp.pillar(m, r, "cheminee", CX0, CX1, 2.15, 3.05, CZ0, CZ1, rng, mat="block_l", alt="block", alt_p=0.3)
        m.box(r, "cheminee_dent", CX0, 3.05, CZ0, CX0 + 0.42, 3.38, CZ1 - 0.1, "block_l")
        bp.stone_pile(m, m.detail, "gravats_cheminee", (-2.6, -1.6), n=7, s=0.34, rng=rng)
        bp.stone_pile(m, m.detail, "gravats_cheminee_b", (-1.6, -2.7), n=5, s=0.28, rng=rng)
        return
    for i, (x0, x1, z1, ya, yb) in enumerate(((HX0, HX1, -2.15, 1.8, 2.18), (HX0 + 0.25, HX1 - 0.25, -2.4, 2.18, 2.56),
                                              (CX0 - 0.15, CX1 + 0.15, -2.55, 2.56, 2.96))):
        m.box(r, "hotte_%d" % i, x0, ya, HZ0, x1, yb, z1, {"all": "brick_d", "-y": "block_s"}, ground=False)
        m.box(r, "hotte_fer_%d" % i, x0 - P, ya, z1 - 0.06, x1 + P, ya + 0.06, z1 + P, "iron", ground=False)
    bp.pillar(m, r, "cheminee", CX0, CX1, 2.96, 6.32, CZ0, CZ1, rng, mat="block_l", alt="block", alt_p=0.25)
    m.box(r, "cheminee_chapeau", CX0 - 0.07, 6.32, CZ0 - 0.07, CX1 + 0.07, 6.46, CZ1 + 0.07, "block_l")
    m.box(r, "chapeau_bouche", CX0 + 0.1, 6.46, CZ0 + 0.1, CX1 - 0.1, 6.56, CZ1 - 0.1, "block_s", ground=False)
    m.box(r, "chapeau_toit_0", CX0 - 0.04, 6.56, CZ0 - 0.04, CX1 + 0.04, 6.62, CZ1 + 0.04, "iron", ground=False)
    m.box(r, "chapeau_toit_1", CX0 + 0.12, 6.62, CZ0 + 0.12, CX1 - 0.12, 6.7, CZ1 - 0.12, "iron", ground=False)
    # solin de fer ou la cheminee traverse la toile
    yc = roof_y((CX0 + CX1) / 2)
    m.box(r, "solin", CX0 - 0.1, yc - 0.16, CZ0 - 0.1, CX1 + 0.1, yc + 0.06, CZ1 + 0.1, "iron")
    # feu : braises (pulse_0), flammes en images, etincelles, braises, fumee
    pu = m.bone("pulse_0", r, pivot=(FIRE[0], 0.98, FIRE[2]))
    bp.embers_bed(m, pu, "foyer_braises", (HX0 + 0.25, -2.95), (HX1 - 0.25, HZ1 - 0.25), 0.94, rng,
                  n=12 if state == "intacte" else 7, s=(0.1, 0.17))
    if state == "intacte":
        bp.fire_flip(m, r, "feu", FIRE, h=0.82, w=0.95, frames=3, tongues=2)
        m.fx("fx_spark_0", (FIRE[0], 1.2, FIRE[2] + 0.1))
        m.fx("fx_ember_0", (FIRE[0] + 0.1, 1.5, FIRE[2]))
        m.fx("fx_smoke_0", ((CX0 + CX1) / 2, 6.85, (CZ0 + CZ1) / 2))
    else:
        bp.fire_flip(m, r, "feu", FIRE, h=0.38, w=0.6, frames=2, tongues=1)
        m.fx("fx_ember_0", (FIRE[0], 1.25, FIRE[2]))
        m.fx("fx_smoke_0", ((CX0 + CX1) / 2, 6.85, (CZ0 + CZ1) / 2))
    bp.tongs(m, m.detail, "tenailles_foyer", (HX1 - 0.12, 1.05, -2.25), yaw=-150.0, L=0.6, hot=False)


def workshop(m, r, state, rng):
    """Soufflet, bac de trempe, enclume, etabli, outils, mannequin, ratelier, meule, charbon, tonneau, caisses."""
    st = state
    # --- soufflet (buse vers le foyer)
    bp.bellows(m, r, "soufflet", (-3.85, 0.0, -1.2), yaw=-90.0, lever=st != "detruite")
    # --- bac de trempe
    with m.prop("bac_trempe"):
        m.box(r, "bac_trempe", -1.95, 0.0, -3.3, -1.05, 0.55, -2.75, {"all": "planks", "+y": "water"})
        for i, x in enumerate((-1.8, -1.2)):
            m.box(r, "bac_cercle_%d" % i, x, 0.0, -3.3 - P, x + 0.06, 0.56, -2.75 + P, "iron")
    # --- enclume sur billot
    az = ANVIL[2]
    m.box(r, "billot_bas", -0.32, 0.0, az - 0.37, 0.52, 0.12, az + 0.37, {"all": "planks_v", "+y": "end"})
    m.box(r, "billot", -0.26, 0.12, az - 0.31, 0.46, 0.22, az + 0.31, {"all": "planks_v", "+y": "end"})
    top = ANVIL[1] + 0.45 * 1.75
    if st != "detruite":
        bp.anvil(m, r, "enclume", ANVIL, s=1.75)
        bp.hammer(m, r, "marteau", (ANVIL[0] + 0.05, top, ANVIL[2] - 0.04), yaw=-24.0, L=0.62, s=1.5)
        if st == "intacte":
            m.fx("fx_spark_1", (ANVIL[0] - 0.1, top + 0.12, ANVIL[2]))
            bp.tongs(m, r, "tenailles_enclume", (ANVIL[0] - 0.25, top, ANVIL[2] + 0.1), yaw=20.0, L=0.55, hot=True)
    else:
        bp.anvil_fr(m, r, "enclume", (0.9, 0.36, 0.35), s=1.75, R=bp.rot(y=30.0) @ bp.rot(x=88.0))
        bp.hammer(m, r, "marteau", (-0.6, 0.035, 0.5), yaw=60.0, L=0.62, s=1.5)
    # --- etabli au fond a droite + panneau d'outils
    if st == "intacte":
        bp.table(m, r, "etabli", (0.9, -3.35), (3.5, -2.7), h=0.88)
        y = 0.88
        bp.tongs(m, r, "tenailles_etabli", (1.3, y, -3.0), yaw=8.0, L=0.55, hot=False)
        bp.hammer(m, r, "marteau_etabli", (2.0, y, -2.95), yaw=80.0, L=0.42)
        bp.sword_flat(m, r, "lame_cassee", (2.55, y, -2.92), yaw=-6.0, broken=True)
        bp.helm(m, r, "heaume_etabli", (3.2, y, -3.0), s=0.95, yaw=-30.0)
        for i, (x, z) in enumerate(((1.6, -2.85), (1.72, -2.8))):
            m.box(r, "fer_cheval_%d" % i, x, y, z, x + 0.12, y + 0.025 + 0.02 * i, z + 0.1, "iron", rot=bp.rot(y=15 * i))
        m.box(r, "etau_mors", 0.95, y, -2.84, 1.1, y + 0.18, -2.72, "iron")
        m.box(r, "etau_vis", 0.98, y + 0.09, -2.72, 1.07, y + 0.13, -2.55, "iron")
        # panneau d'outils au fond
        m.box(r, "panneau_outils", 1.0, 1.15, -3.42, 3.4, 1.95, -3.36, {"all": "planks", "+x": "end", "-x": "end"})
        for i, x in enumerate((1.25, 1.6, 1.95, 2.35, 2.75, 3.1)):
            h = 0.32 + 0.08 * (i % 3)
            m.box(r, "outil_manche_%d" % i, x - 0.02, 1.85 - h, -3.36, x + 0.02, 1.85, -3.32, "beam_v")
            m.box(r, "outil_tete_%d" % i, x - 0.07, 1.85 - h - 0.06, -3.36, x + 0.07, 1.85 - h + 0.03, -3.31, "iron")
    elif st == "endommagee":
        bp.table_over(m, r, "etabli", (2.2, 0.0, -2.85), L=2.4, W=0.65, h=0.88, yaw=0.0)
        bp.helm(m, r, "heaume_etabli", (1.2, 0.15, -1.9), s=0.95, R=bp.rot(z=95.0))
        bp.tongs(m, r, "tenailles_etabli", (1.6, 0.03, -1.5), yaw=40.0, L=0.55, hot=False)
        m.box(r, "panneau_outils", 1.0, 1.15, -3.42, 3.4, 1.95, -3.36, {"all": "planks", "+x": "end", "-x": "end"})
    else:
        bp.table_over(m, r, "etabli", (2.3, 0.0, -2.6), L=2.4, W=0.65, h=0.88, yaw=12.0)
        bp.helm(m, r, "heaume_etabli", (-1.9, 0.24, 1.2), s=0.95, R=bp.rot(z=100.0, y=40.0))
    # --- mannequin d'armure
    if st == "intacte":
        x, z = 3.5, -1.05
        m.beam(r, "mannequin_pied_x", x - 0.3, 0.0, z - 0.05, x + 0.3, 0.08, z + 0.05)
        m.beam(r, "mannequin_pied_z", x - 0.05, 0.0, z - 0.3, x + 0.05, 0.08, z + 0.3)
        m.beam(r, "mannequin_mat", x - 0.05, 0.08, z - 0.05, x + 0.05, 1.3, z + 0.05)
        bp.breastplate(m, r, "plastron", (x, 1.18, z), s=1.0, yaw=-90.0)
        bp.helm(m, r, "heaume", (x, 1.5, z), s=1.0, yaw=-90.0)
    else:
        bp.rod(m, r, "mannequin_tombe", (3.9, 0.06, -1.6), (2.75, 0.06, -0.9), w=0.1, mat="beam_v")
        bp.helm(m, r, "heaume", (2.4, 0.16, 0.3), s=1.0, R=bp.rot(x=80.0, y=20.0))
        with m.prop("plastron_tombe"):
            for i, (w, d, y0, y1) in enumerate(((0.44, 0.24, 0.0, 0.2), (0.5, 0.28, 0.2, 0.42))):
                bp.rbox(m, r, "plastron_tombe_%d" % i, (3.1, 0.13, -0.5 + (y0 + y1) / 2 - 0.2), (w, d * 0.9, y1 - y0),
                        "plate", bp.rot(y=-25.0))
    # --- ratelier d'armes (mur droit)
    if st == "intacte":
        x0, x1, za, zb = 3.95, 4.42, -0.05, 1.75
        for i, z in enumerate((za, zb)):
            m.beam(r, "ratelier_montant_%d" % i, x0 + 0.1, 0.0, z - 0.05, x0 + 0.2, 1.3, z + 0.05)
        m.beam(r, "ratelier_barre", x0 + 0.1, 1.1, za, x0 + 0.2, 1.2, zb)
        m.beam(r, "ratelier_bas", x0, 0.0, za, x1, 0.12, zb)
        for i, z in enumerate((0.25, 0.6, 0.95, 1.3)):
            bp.sword(m, r, "epee_ratelier_%d" % i, (x0 + 0.08, 0.12, z), yaw=90.0, lean=(-8.0, 0.0), L=1.05)
        bp.spear(m, r, "lance_ratelier_0", (4.32, 0.12, 0.1), (4.2, 2.3, 0.12), w=0.06, tip=0.32)
        bp.spear(m, r, "lance_ratelier_1", (4.32, 0.12, 1.6), (4.18, 2.25, 1.5), w=0.06, tip=0.32)
    else:
        for i, (x, z, yaw, br) in enumerate(((2.6, 0.9, 30.0, False), (3.4, 1.3, -70.0, True), (1.0, 2.4, 120.0, False),
                                            (-1.2, 1.9, 200.0, True))):
            if st == "detruite" or i < 3:
                bp.sword_flat(m, r, "epee_eparse_%d" % i, (x, 0.035, z), yaw=yaw, broken=br)
        bp.lying_beam(m, r, "ratelier_tombe", (4.2, -0.1), (3.0, 1.7), w=0.1)
    # --- meule a aiguiser
    if st != "detruite":
        bp.grindstone(m, r, "meule", (3.2, 0.0, 2.35), yaw=0.0)
    else:
        bp.rbox(m, r, "meule_disque", (2.9, 0.06, 2.3), (0.55, 0.1, 0.55), {"all": "block_l", "+y": "grind"}, bp.rot(y=20.0))
        bp.lying_beam(m, r, "meule_bati", (3.5, 2.8), (2.4, 2.9), w=0.08)
    # --- bac a charbon, pelle, tonneau, sacs, caisse
    bx0, bx1, bz0, bz1 = -4.35, -3.25, 1.95, 3.1
    for i, (a, b, c, d) in enumerate(((bx0, bx1, bz0, bz0 + 0.07), (bx0, bx1, bz1 - 0.07, bz1), (bx0, bx0 + 0.07, bz0 + 0.07, bz1 - 0.07),
                                      (bx1 - 0.07, bx1, bz0 + 0.07, bz1 - 0.07))):
        if st == "detruite" and i == 1:
            continue
        m.box(r, "bac_charbon_%d" % i, a, 0.0, c, b, 0.52 - 0.03 * (i % 2), d, {"all": "planks", "+y": "end"})
    for i in range(7):
        cx, cz = rng.uniform(bx0 + 0.18, bx1 - 0.18), rng.uniform(bz0 + 0.18, bz1 - 0.18)
        s = rng.uniform(0.12, 0.2)
        with m.prop("charbon_%d" % i):
            m.box(r, "charbon_%d" % i, cx - s / 2, 0.3 + 0.025 * (i % 4), cz - s / 2, cx + s / 2, 0.42 + 0.03 * (i % 3),
                  cz + s / 2, "char", rot=bp.rot(y=rng.uniform(0, 90)))
    m.box(r, "charbon_lit", bx0 + 0.07, 0.0, bz0 + 0.07, bx1 - 0.07, 0.36, bz1 - 0.07, "char")
    if st != "detruite":
        bp.rod(m, r, "pelle_manche", (-3.35, 0.35, 2.2), (-3.0, 1.35, 2.05), w=0.05, mat="beam_v")
        bp.rbox(m, r, "pelle_fer", (-3.39, 0.33, 2.22), (0.2, 0.16, 0.03), "iron", bp.rot(y=-15.0, z=20.0))
        bp.barrel(m, r, "tonneau_eau", (-2.75, 0.0, 2.95), r=0.3, h=0.85)
    else:
        bp.barrel_side(m, r, "tonneau_eau", (-2.4, 0.0, 2.5), r=0.3, L=0.85, yaw=35.0, burst=True)
    for i, (x, z) in enumerate(((-4.2, 0.35), (-4.2, 0.85))):
        if st == "detruite" and i:
            continue
        bp.sack(m, r, "sac_charbon_%d" % i, (x, 0.0, z), w=0.34, h=0.5, d=0.3, yaw=10.0 * i)
    if st != "detruite":
        with m.prop("caisse_armures"):
            bp.crate(m, r, "caisse_armures", (3.7, 0.0, 2.75), (4.42, 0.5, 3.35), brace="x")
        bp.helm(m, r, "heaume_caisse", (4.05, 0.5, 3.05), s=0.85, yaw=20.0)
    else:
        for i, (x, z, a) in enumerate(((3.9, 3.0, 20.0), (3.3, 2.9, 75.0), (4.0, 2.5, -30.0))):
            with m.prop("planche_caisse_%d" % i):
                bp.rbox(m, r, "planche_caisse_%d" % i, (x, 0.03, z), (0.72, 0.05, 0.16),
                        {"all": "crate", "+x": "end", "-x": "end"}, bp.rot(y=a))
    if st == "endommagee":
        bp.barrel_side(m, r, "tonneau_renverse", (1.9, 0.0, 1.6), r=0.28, L=0.78, yaw=-25.0)


def lights(m, r, state, rng):
    """Lanternes suspendues aux chevrons (sway_ + vitre glow dans flicker_), une a l'entree."""
    hooks = []
    if state == "detruite":
        with m.prop("lanterne_tombee"):
            bp.rbox(m, m.detail, "lanterne_tombee", (-0.9, 0.13, 1.4), (0.26, 0.26, 0.3), "iron", bp.rot(z=90.0, y=20.0))
        return hooks
    spots = [(-2.3, 1.17), (2.3, 1.17), (2.3, -1.17)]
    for k, (x, z) in enumerate(spots):
        if state == "endommagee" and k == 1:
            with m.prop("lanterne_tombee"):
                bp.rbox(m, r, "lanterne_tombee", (1.4, 0.13, 0.9), (0.26, 0.26, 0.3), "iron", bp.rot(z=90.0, y=30.0))
            continue
        hy = roof_y(x) - 0.28
        c = bp.lantern(m, r, "lanterne_%d" % k, (x, hy, z), k, hang=True, chain=hy - 0.8 - 2.55)
        hooks.append(c)
    # lanterne d'entree sur une potence au poteau de porte gauche (dehors)
    m.box(r, "potence", -DW - 0.05, 2.45, Z1 - 0.12, -DW + 0.03, 2.53, Z1 + 0.42, "iron")
    c = bp.lantern(m, r, "lanterne_entree", (-DW - 0.01, 2.45, Z1 + 0.38), 3, hang=True, chain=0.08, scale=0.85)
    hooks.append(c)
    return hooks


def ropes(m, r, state, rng):
    """Haubans : 4 par cote (des poteaux aux piquets), 2 devant et 2 derriere (des sommets des chevres)."""
    d = state == "detruite"
    ex = X1 + OV
    for sx in (-1, 1):
        for i, z in enumerate(POSTS_Z):
            top = (sx * (ex - 0.05), YE - 0.08, z)
            if state == "endommagee" and sx > 0 and i == 3:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, i), (sx * ex, 0.9, z), (sx * 5.75, z), slack=True)
                continue
            if d:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, i), (sx * (ex - 0.6), 0.1, z), (sx * 5.75, z), slack=True,
                       pulled=(i % 2 == 1))
            else:
                bp.guy(m, r, "hauban_%d_%d" % (sx > 0, i), top, (sx * 5.75, z), sag=0.04)
    for nm, z, zs in (("av", Z1 + AZ, 5.05), ("ar", Z0 - AZ, -5.05)):
        for j, sg in enumerate((-1, 1)):
            top = (-sg * 0.3, 6.62, z)
            if d:
                bp.guy(m, r, "hauban_%s_%d" % (nm, j), (sg * 1.2, 0.1, z), (sg * 2.4, zs), slack=True, pulled=j == 1)
            else:
                bp.guy(m, r, "hauban_%s_%d" % (nm, j), top, (sg * 2.4, zs), sag=0.05)


def ground(m, r, state, rng):
    """Sol : terre battue sous la tente, reflet du foyer, cendres, herbes et cailloux autour."""
    for i, (cx, cz, sx, sz, mat) in enumerate(((-2.3, -1.75, 4.6, 3.5, "cut_patch_dirt"), (2.3, -1.75, 4.6, 3.5, "cut_patch_dirt"),
                                              (-2.3, 1.75, 4.6, 3.5, "cut_patch_dirt"), (2.3, 1.75, 4.6, 3.5, "cut_patch_dirt"))):
        if state != "intacte":
            break
        y = 0.012 + 0.004 * (i % 2)
        bp.patch(m, m.detail, "sol_terre_%d" % i, (cx, cz), sx, sz, y=y, mat=mat, flip=bool(i % 2))
    if state == "intacte":
        bp.patch(m, m.detail, "sol_eclaire", (-1.9, -1.2), 4.6, 3.0, y=0.03, mat="cut_patch_lit")
    else:
        bp.patch(m, m.detail, "sol_cendres", (-2.4, -1.4), 3.2, 2.0, y=0.002, mat="cut_patch_ash")
    bp.scatter_grass(m, m.detail, "herbe", ((-5.3, -2.2), (-5.4, 0.4), (5.3, -0.6), (5.4, 2.1), (-3.6, 4.1),
                                            (3.4, 4.2), (-1.0, -4.4), (1.4, -4.3), (5.2, -3.1), (-5.1, 3.0)), rng)
    for i, (x, z) in enumerate(((-4.95, 1.7), (4.9, 0.6), (2.6, 4.4), (-2.2, -4.2), (0.6, 4.6))):
        bp.rock(m, m.detail, "caillou_%d" % i, (x, z), (0.13, 0.07, 0.11), rng)


def build(state):
    m = bp.Model("bataille_tente_%s_%s" % (KEY, state))
    r = m.root
    if state != "intacte":
        m.lift = 0.025         # debris tournes poses au sol : releves de 1/3 px (au-dessus des plaques de sol)
    rng = random.Random(14100 + bp.STATES.index(state))
    frame_structure(m, r, state, rng)
    hearth(m, r, state, rng)
    workshop(m, m.detail, state, rng)          # mobilier et objets : os detail (hors controle des trous)
    canvas(m, r, state, rng, 0)
    lights(m, m.detail, state, rng)
    ropes(m, r, state, rng)
    ground(m, r, state, rng)
    colliders(m, state)
    return m


def colliders(m, state):
    d = state == "detruite"
    m.collide((HX0, 0.0, HZ0, HX1, 2.18 if not d else 2.15, HZ1))
    m.collide((CX0, 0.0, CZ0, CX1, 6.46 if not d else 3.38, CZ1))
    m.collide((-4.25, 0.0, -2.0, -3.45, 1.0, -0.42))                 # soufflet
    m.collide((-1.95, 0.0, -3.3, -1.05, 0.55, -2.75))                # bac de trempe
    if not d:
        m.collide((-0.85, 0.0, ANVIL[2] - 0.37, 0.75, ANVIL[1] + 0.8, ANVIL[2] + 0.37))  # enclume + billot
    else:
        m.collide((-0.32, 0.0, ANVIL[2] - 0.37, 0.52, 0.22, ANVIL[2] + 0.37))
        m.collide((0.2, 0.0, -0.2, 1.6, 0.65, 1.2))
    if state == "intacte":
        m.collide((0.9, 0.0, -3.35, 3.5, 0.88, -2.7))                # etabli
        m.collide((3.2, 0.0, -1.35, 3.8, 1.85, -0.75))               # mannequin
        m.collide((3.95, 0.0, -0.1, 4.42, 1.3, 1.8))                 # ratelier
    else:
        m.collide((1.0, 0.0, -3.2, 3.4, 0.7, -2.5))                  # etabli renverse
    if not d:
        m.collide((2.75, 0.0, 2.1, 3.65, 0.8, 2.75))                 # meule
        m.collide((3.7, 0.0, 2.75, 4.42, 0.5, 3.35))                 # caisse
        m.collide((-3.05, 0.0, 2.65, -2.45, 0.85, 3.25))             # tonneau d'eau
    m.collide((-4.35, 0.0, 1.95, -3.25, 0.52, 3.1))                  # bac a charbon
    if not d:
        for sx in (-1, 1):
            for i, z in enumerate(POSTS_Z):
                if state == "endommagee" and sx > 0 and i == 3:
                    m.collide((sx * X1 - 0.1, 0.0, z - 0.1, sx * X1 + 0.1, 1.2, z + 0.1))
                    continue
                m.collide((sx * X1 - 0.1, 0.0, z - 0.1, sx * X1 + 0.1, YE, z + 0.1))
        for z, fx in ((Z1 + AZ, 2.6), (Z0 - AZ, 2.6)):          # pieds des chevres (bas des perches inclinees)
            for sx in (-1, 1):
                m.collide((sx * fx - 0.14, 0.0, z - 0.12, sx * fx + 0.14, 0.8, z + 0.12))
                m.collide((sx * (fx - 0.3) - 0.14, 0.8, z - 0.12, sx * (fx - 0.3) + 0.14, 1.6, z + 0.12))


REQUIRED = {
    "intacte": ("flip_feu_f0", "flip_feu_f1", "flip_feu_f2", "pulse_0", "fx_spark_0", "fx_spark_1", "fx_smoke_0",
                "fx_ember_0", "sway_0", "flicker_0", "wave_0", "wavez_0"),
    "endommagee": ("flip_feu_f0", "flip_feu_f1", "pulse_0", "fx_smoke_0", "fx_ember_0", "sway_0", "wave_0"),
    "detruite": (),
}
SOURCES = {
    "intacte": ({"p": (FIRE[0], 1.35, FIRE[2] + 0.2), "r": 5.4, "k": 1.55},
                {"p": (FIRE[0] + 0.6, 0.9, FIRE[2] + 0.9), "r": 3.0, "k": 1.0},
                {"p": (-2.3, 2.6, 1.17), "r": 2.2, "k": 0.8},
                {"p": (2.3, 2.6, 1.17), "r": 2.2, "k": 0.8}, {"p": (2.3, 2.6, -1.17), "r": 2.2, "k": 0.8}),
    "endommagee": ({"p": (FIRE[0], 1.15, FIRE[2] + 0.2), "r": 3.6, "k": 1.1}, {"p": (-2.3, 2.6, 1.17), "r": 2.0, "k": 0.7}),
    "detruite": (),
}
NPC = {"intacte": ({"pos": (ANVIL[0], 0.0, ANVIL[2] - 0.85), "yaw": 0.0, "role": "forgeron"},
                   {"pos": (-3.0, 0.0, -0.25), "yaw": 90.0, "role": "apprenti"}),
       "endommagee": ({"pos": (ANVIL[0], 0.0, ANVIL[2] - 0.85), "yaw": 0.0, "role": "forgeron"},),
       "detruite": ()}
ANVIL_BOX = (-0.95, 0.0, ANVIL[2] - 0.45, 0.8, 1.25, ANVIL[2] + 0.45)


def main(states=bp.STATES):
    out = {}
    exts = []
    for st in states:
        m = build(st)
        model, rep = bp.finish(m, light=LIGHT[st], required=REQUIRED[st], sources=SOURCES[st], npc=NPC[st],
                               anvil=None if st == "detruite" else ANVIL_BOX, yaw=-28.0, pitch=24.0, zoom=0.6)
        out[st] = (model, rep)
        exts.append(rep["extent"])
    if tuple(states) == tuple(bp.STATES):
        bp.unify_extents(KEY, exts)
    else:
        bp.unify_files(KEY)            # generation partielle : emprise commune recalculee depuis les fichiers
    return out


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or bp.STATES)
