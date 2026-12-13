"""Traîneau mécanique (#19, équipe V2, 1.50.0) : grands patins d'acier, attelé à deux loups à vapeur.

    python3 tools/montures/V2/traineau_mecanique.py

Image de référence : case 19 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Deux longs patins d'acier gris (skid_l, skid_r) à pointe recourbée, liserés d'or ; montants de bois ; châssis de fer
riveté avec pare-chocs avant ; grosse lanterne posée sur le pare-chocs (lantern_0) ; caisson du mécanisme à
engrenages d'or (gear_x_*) et anse de laiton ; banquette des deux places (seat_0, seat_1) entre le mécanisme et le
chargement ; caisses dorées à coins de fer, la dernière couverte d'une bâche rouge à galon et fleuron d'or (cloth_*,
une bâche de chargement ajustée aux caisses, pas une bannière). Timon, palonnier et chaînes (chain_*) jusqu'aux deux
loups, dont les places sont hitch_0 et hitch_1.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "traineau_mecanique"
# les deux loups à vapeur (A1) côte à côte devant le traîneau : places au sol, au milieu de chaque bête
HITCH = [(-10.0, 0.0, -60.0), (10.0, 0.0, -60.0)]
SX = 12.0  # demi-écartement des patins
# 1.50.1 (équipe V2) : arrière du traîneau ramené de z = 34 à 28 px (plus court, comme sur la case) ; le chargement
# monte plus haut à la place (malles empilées, bâche bombée)
ZR = 28.0


def skid(root, side):
    sx = -1 if side == "l" else 1
    x = sx * SX
    g = root.group("skid_" + side, (x, 2.0, 0.0))
    x0, x1 = x - 1.7, x + 1.7
    face = "west" if sx < 0 else "east"
    g.box("patin", (x0, 0.0, -33.0), (x1, 3.2, ZR - 3.0), {"*": "steel", face: "steel_plain+border"})
    g.box("patin_or", (x0 - 0.2, 3.2, -31.0), (x1 + 0.2, 4.6, ZR - 5.0), "gold")
    # crosse avant : segments inclinés qui se relèvent puis s'enroulent vers l'arrière, embout d'or
    # 1.51 (V2) : sept segments de 2,1 px tous les 16° (au lieu de quatre tous les 30°) : la crosse s'enroule en
    # courbe ronde, même point d'arrivée ; le liseré d'or suit en quatre segments
    end = V.chain_segments(g, "crosse", (x, 1.6, -33.0), tuple((2.13, a) for a in (10, 26, 42, 58, 74, 92, 112)),
                           3.4, 3.2, "steel")
    V.chain_segments(g, "crosse_or", (x, 3.6, -31.0), ((3.3, 14.0), (3.2, 28.0), (2.0, 42.0), (1.6, 54.0)), 3.8, 1.0,
                     "gold")
    g.box("crosse_bout", (x0 - 0.4, end[1] - 1.6, end[2] - 1.6), (x1 + 0.4, end[1] + 1.6, end[2] + 1.6), "gold")
    g.box("crosse_rivet", (x0 - 0.5, 5.6, -39.2), (x1 + 0.5, 6.8, -38.0), "brass")
    # talon arrière relevé
    g.box("talon", (x0, 0.0, ZR - 3.0), (x1, 3.2, ZR + 1.0), "steel", rot=(-25, 0, 0), origin=(x, 1.6, ZR - 3.0))
    g.box("talon_or", (x0 - 0.2, 3.0, ZR - 0.6), (x1 + 0.2, 4.6, ZR + 1.6), "gold")
    return g


def build():
    m = V.Model(ID, tex=512, density=2.0)
    root = m.root
    body = root.group("body", (0, 10, 0))

    # ------------------------------------------------------------ patins
    skid(root, "l")
    skid(root, "r")

    # ------------------------------------------------------------ montants et traverses
    for z in (-22.0, -2.0, 18.0):
        for sx in (-1, 1):
            x = sx * SX
            body.box("montant", (x - 1.4, 4.6, z - 1.4), (x + 1.4, 12.0, z + 1.4), "beam")
            body.box("montant_or", (x - 1.6, 7.0, z - 1.6), (x + 1.6, 8.2, z + 1.6), "gold")
            body.box("montant_pied", (x - 1.9, 4.65, z - 1.9), (x + 1.9, 5.4, z + 1.9), "iron_plain")
        body.box("traverse", (-10.6, 9.0, z - 1.0), (10.6, 11.0, z + 1.0), "iron")

    # ------------------------------------------------------------ châssis et pare-chocs
    # 1.50.3 : châssis et pare-chocs aux arêtes longues arrondies
    V.rounded_bar(body, "chassis", (-14.5, 12.0, -26.0), (14.5, 17.0, ZR), 1.2,
                  {"*": "iron_d", "west": "iron_dr", "east": "iron_dr"}, edge="iron_dr", axis="z")
    # arrière du châssis relevé en biseau (la caisse du bas n'est plus un bloc droit)
    body.box("chassis_queue", (-14.0, 12.0, ZR - 2.0), (14.0, 16.0, ZR + 5.0), {"*": "iron_d", "up": "wood_dv"},
             rot=(-30, 0, 0), origin=(0, 14.0, ZR - 1.0))
    for sx in (-1, 1):
        xa, xb = (-14.9, -14.5) if sx < 0 else (14.5, 14.9)
        body.box("chassis_or", (xa, 14.4, -25.6), (xb, 15.4, ZR - 0.4), "gold")
        for k in range(7):
            z = -22.0 + k * 7.6
            body.box("chassis_clou_%d" % k, (xa - 0.3 if sx < 0 else xa, 13.2, z), (xb if sx < 0 else xb + 0.3, 14.4, z + 1.2), "brass")
    V.rounded_bar(body, "pare_chocs", (-15.0, 10.5, -36.0), (15.0, 16.0, -26.0), 1.4,
                  {"*": "iron_d", "north": "wood_d+bands", "west": "wood_d+bands", "east": "wood_d+bands"}, edge="wood_d",
                  axis="x")
    body.box("pare_chocs_dessus", (-15.4, 16.0, -36.4), (15.4, 17.0, -26.0), "wood_dv")
    for sx in (-1, 1):
        body.box("pare_chocs_coin", (sx * 15.0 - 1.2 if sx > 0 else -16.2, 10.2, -37.0),
                 (16.2 if sx > 0 else -13.8, 16.4, -34.6), "iron_plain")

    # ------------------------------------------------------------ lanterne posée sur le pare-chocs
    body.box("lanterne_socle", (-14.0, 17.0, -35.0), (-4.0, 18.6, -26.0), "brass")
    body.box("lanterne_potence", (-3.6, 17.0, -31.2), (-2.4, 34.4, -30.0), "iron")
    body.box("lanterne_bras", (-9.6, 33.4, -31.2), (-3.6, 34.4, -30.0), "iron")
    V.lantern(body, "0", (-9.0, 33.4, -30.6), size=8.6, height=13.2, frame="iron", cap="brass", hang=1.4, glow="0")

    # ------------------------------------------------------------ caisson du mécanisme
    V.crate(body, "mecanisme", (-12.0, 17.0, -26.0), (12.0, 33.0, -13.0),
            {"*": "iron_d", "west": "wood_d+crate_iron", "east": "wood_d+crate_iron", "north": "wood_d+crate_iron"},
            b=1.2, top=True, edge="iron_plain")
    body.box("mecanisme_dessus", (-10.5, 33.0, -24.6), (10.5, 36.0, -14.4), {"*": "wood_l", "up": "wood_lh"})
    body.box("mecanisme_bord", (-12.4, 31.6, -26.4), (12.4, 32.8, -12.6), "gold")
    for k, z in enumerate((-22.0, -16.4)):
        body.box("anse_pied_%d" % k, (-1.2, 36.0, z - 1.0), (1.2, 40.6, z + 1.0), "brass")
    body.box("anse", (-1.2, 40.6, -23.0), (1.2, 42.6, -15.4), "brass")
    V.gear_x(body, "0", (-12.9, 24.5, -19.5), 4.6, 1.6, mat="gold", teeth=8)
    V.gear_x(body, "1", (12.9, 24.5, -19.5), 4.6, 1.6, mat="gold", teeth=8)
    # petit piston de régulateur sur le dessus
    pst = body.group("piston_0", (6.0, 36.0, -19.5))
    pst.box("tige", (5.4, 36.0, -20.1), (6.6, 40.0, -18.9), "steel_plain")
    pst.box("tete", (4.6, 40.0, -20.9), (7.4, 41.4, -18.1), "brass")
    body.box("cylindre", (4.2, 36.0, -21.3), (7.8, 37.6, -17.7), "copper")
    # tuyau de cuivre le long du flanc gauche
    body.box("tuyau", (-13.2, 29.0, -13.0), (-12.0, 30.2, 6.0), "copper")
    body.box("tuyau_coude", (-13.4, 26.0, -13.6), (-12.1, 30.4, -12.0), "copper")

    # ------------------------------------------------------------ banquette des deux places
    body.box("plancher", (-12.0, 17.0, -13.0), (12.0, 17.6, 6.0), "wood_h")
    V.crate(body, "banquette", (-11.0, 17.6, -7.0), (11.0, 23.0, 3.0), {"*": "wood_d", "up": "leather", "north": "wood_d+border"},
            b=1.0, edge="gold")
    body.box("dossier", (-11.0, 23.0, 3.0), (11.0, 31.0, 5.6), {"*": "wood_d", "north": "leather"})
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-14.0, -12.0) if sx < 0 else (12.0, 14.0)
        body.box("joue", (x0, 17.0, -13.0), (x1, 28.0, 6.0), {"*": "wood_d", face: "wood_l+crate_iron+gear_s"})
        body.box("joue_bord", (x0 - 0.2, 28.0, -13.2), (x1 + 0.2, 29.2, 6.2), "gold")

    # ------------------------------------------------------------ chargement : caisses dorées à coins de fer
    # 1.50.1 : trois caisses de hauteurs et de largeurs différentes en bas (silhouette moins rectangulaire), malle à
    # couvercle bombé devant, pile haute sous une bâche bombée derrière
    # 1.50.2 : caisses biseautées (arêtes abattues à 45° en fer ou en or), bas de caisse étagé devant et derrière
    V.crate(body, "caisse_bas_0", (-12.6, 17.0, 6.0), (12.6, 28.6, 14.0),
            {"*": "wood_l", "west": "iron_plain+crate+motif", "east": "iron_plain+crate+motif", "north": "wood_l+crate_iron"},
            b=1.0, top=True, plinth="wood_dv", edge="iron_plain")
    V.crate(body, "caisse_bas_1", (-13.4, 17.0, 14.0), (13.4, 30.6, 21.6),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "up": "wood_lh"}, b=1.0, edge="iron_plain")
    V.crate(body, "caisse_bas_2", (-12.8, 17.0, 21.6), (12.8, 29.6, ZR),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "south": "wood_l+crate_iron+motif"},
            b=1.0, top=True, plinth="wood_dv", edge="iron_plain")
    body.box("caisse_bas_biseau", (-12.4, 26.0, ZR - 3.2), (12.4, 29.4, ZR + 0.6), {"*": "wood_l", "up": "gold"},
             rot=(-45, 0, 0), origin=(0, 29.6, ZR))
    V.crate(body, "caisse_haut_0", (-12.0, 28.6, 6.6), (12.0, 39.0, 15.8),
            {"*": "wood_l", "west": "wood_l+crate_iron+motif", "east": "wood_l+crate_iron+motif",
             "north": "wood_l+crate_iron", "up": "wood_lh"}, b=1.0, top=False, edge="gold")
    V.arc_z(body, "couvercle", 0, 23.1, 20.0, 1.5, -30, 30, 15, 6.2, 16.2, {"*": "wood_l", "north": "gold", "south": "gold"})
    body.box("couvercle_comble_0", (-8.0, 39.0, 6.5), (8.0, 39.6, 15.9), "wood_d")
    body.box("couvercle_comble_1", (-6.0, 39.6, 6.5), (6.0, 40.4, 15.9), "wood_d")
    body.box("couvercle_comble_2", (-3.0, 40.4, 6.5), (3.0, 41.3, 15.9), "wood_d")
    V.arc_z(body, "sangle", 0, 23.1, 20.6, 1.2, -30, 30, 15, 10.6, 11.8, "leather", inset=0.0)
    for sx in (-1, 1):
        body.box("sangle_flanc", (sx * 12.0 - (0.4 if sx < 0 else 0), 30.0, 10.6), (sx * 12.0 + (0.4 if sx > 0 else 0), 38.6, 11.8),
                 "leather")
        body.box("serrure", (sx * 12.0 - (0.6 if sx < 0 else 0), 34.0, 13.2), (sx * 12.0 + (0.6 if sx > 0 else 0), 36.4, 14.8), "gold")
    V.crate(body, "caisse_haut_1", (-13.0, 30.6, 15.8), (13.0, 42.0, ZR),
            {"*": "wood_l", "west": "wood_l+crate_iron", "east": "wood_l+crate_iron", "north": "wood_l+crate_iron",
             "south": "wood_l+crate_iron"}, b=1.0, edge="gold")
    V.crate(body, "malle_sommet", (-8.0, 42.0, 17.4), (8.0, 45.4, 26.6),
            {"*": "wood_r", "north": "wood_r+crate", "south": "wood_r+crate"}, b=0.8, edge="brass")

    # bâche rouge bombée sur la pile du haut (voûte et rabats à glands d'or) et sur les flancs de la caisse du bas
    # (le pivot de cloth_0 est celui du contrat)
    top = body.group("cloth_0", (0, 41.6, 26.0))
    BZ0, BZ1 = 15.4, ZR + 0.6
    V.arc_z(top, "bache", 0, 29.0, 20.0, 1.5, -36, 36, 12, BZ0, BZ1, {"*": "cloth", "down": "cloth_flat",
                                                                   "north": "cloth+border", "south": "cloth+border"})
    top.box("bache_comble_0", (-10.0, 42.0, BZ0 + 0.3), (10.0, 44.4, BZ1 - 0.3), "cloth_flat")
    top.box("bache_comble_1", (-6.5, 44.4, BZ0 + 0.3), (6.5, 46.1, BZ1 - 0.3), "cloth_flat")
    top.box("bache_comble_2", (-3.0, 46.1, BZ0 + 0.3), (3.0, 47.1, BZ1 - 0.3), "cloth_flat")
    for sx in (-1, 1):
        x0, x1 = (-14.3, -13.7) if sx < 0 else (13.7, 14.3)
        top.box("bache_rabat", (x0, 38.6, BZ0 + 0.2), (x1, 44.6, BZ1 - 0.2), {"*": "cloth", "west" if sx < 0 else "east": "cloth+border"})
        top.box("bache_gland", (x0 - 0.2, 37.2, BZ0 + 0.6), (x1 + 0.2, 38.6, BZ0 + 1.8), "gold")
        top.box("bache_gland_ar", (x0 - 0.2, 37.2, BZ1 - 1.8), (x1 + 0.2, 38.6, BZ1 - 0.6), "gold")
    top.box("bache_rabat_ar", (-13.0, 38.8, BZ1 - 0.6), (13.0, 42.0, BZ1), "cloth")
    for sx, nm in ((-1, "cloth_1"), (1, "cloth_2")):
        x0, x1 = (-14.0, -13.4) if sx < 0 else (13.4, 14.0)
        face = "west" if sx < 0 else "east"
        side = body.group(nm, (x0 + 0.3, 30.0, 26.5))
        side.box("bache_flanc", (x0, 18.0, 14.6), (x1, 30.0, 21.0), {"*": "cloth", face: "cloth_flat+tarp"})
        side.box("bache_galon", (x0 - 0.1 if sx < 0 else x0 + 0.05, 29.0, 14.2), (x1 - 0.05 if sx < 0 else x1 + 0.1, 30.4, 21.4), "gold")
        xe0, xe1 = (x0 - 0.25, x0 + 0.05) if sx < 0 else (x1 - 0.05, x1 + 0.25)
        for z0 in (14.2, 20.4):
            side.box("bache_montant", (xe0, 17.8, z0), (xe1, 29.0, z0 + 1.0), "gold")
        side.box("bache_medaillon", (xe0 - 0.2 if sx < 0 else xe0, 22.4, 15.9), (xe1 if sx < 0 else xe1 + 0.2, 26.8, 19.7),
                 {"*": "gold", face: "gold+gear_s"})
        for k in range(4):
            z = 15.0 + k * 1.5
            side.box("frange_%d" % k, (x0, 16.4 + 0.5 * (k % 2), z), (x1, 18.0, z + 0.9), "gold")

    # ------------------------------------------------------------ frein arrière
    body.box("frein_axe", (6.0, 12.2, ZR + 2.6), (8.0, 14.0, ZR + 4.6), "iron")
    body.box("frein_levier", (6.4, 14.0, ZR + 2.6), (7.6, 22.0, ZR + 3.8), "iron_plain", rot=(-15, 0, 0),
             origin=(7.0, 14.0, ZR + 3.2))
    body.box("frein_poignee", (5.8, 21.0, ZR + 4.0), (8.2, 23.0, ZR + 6.0), "brass")

    # ------------------------------------------------------------ timon, palonnier, joug et chaînes jusqu'aux loups
    sh = body.group("shaft", (0, 11.0, -36.0))
    sh.box("timon", (-1.2, 10.0, -74.0), (1.2, 12.4, -36.0), "beam_d")
    sh.box("timon_bout", (-1.6, 9.6, -76.6), (1.6, 12.8, -74.0), "brass")
    sh.box("palonnier", (-13.0, 10.2, -40.6), (13.0, 11.8, -38.6), "iron")
    for sx in (-1, 1):
        sh.box("palonnier_bout", (sx * 13.0 - 1.0 if sx > 0 else -14.0, 9.8, -41.0),
               (14.0 if sx > 0 else -12.0, 12.2, -38.2), "brass")
    sh.box("joug", (-15.0, 14.0, -69.0), (15.0, 15.8, -67.2), "beam_d")
    sh.box("joug_montant", (-1.0, 12.4, -69.0), (1.0, 14.0, -67.2), "iron")
    for sx in (-1, 1):
        sh.box("joug_anneau", (sx * 10.0 - 1.3, 12.6, -69.3), (sx * 10.0 + 1.3, 14.0, -66.9), "brass")
    V.garland(sh, "0", (-12.6, 11.0, -40.6), (-10.0, 12.0, -50.0), 1.2, n=8, mat="iron_plain", size=1.2, bead="steel")
    V.garland(sh, "1", (12.6, 11.0, -40.6), (10.0, 12.0, -50.0), 1.2, n=8, mat="iron_plain", size=1.2, bead="steel")
    for i, h in enumerate(HITCH):
        root.marker("hitch_%d" % i, h)

    # ------------------------------------------------------------ places
    body.marker("seat_0", (-5.0, 23.0, -2.0))
    body.marker("seat_1", (5.0, 23.0, -2.0))
    return m


FICHE = {
    "id": ID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.0, 2.8],
    "echelle": 1.0,
    "allure": "patins",
    "vitesse": {"pas": 4.0, "course": 9.0, "acceleration": 2.5, "virage": 4.5, "recul": 1.5},
    "pas_hauteur": 0.6,
    "places": 2,
    "camera": {"distance": 8.0, "hauteur": 3.0},
    "sons": {
        "pas": "minecraft:block.snow.step",
        "cri": "medievalships:vehicle.caravan.grelots",
        "souffle": "medievalships:vehicle.steam.hiss",
        "meca": "medievalships:vehicle.steam.gears_loop",
    },
    "attelage": {"animal": "loup_vapeur", "nombre": 2,
                 "positions": [[round(h[0] / 16, 4), round(h[1] / 16, 4), round(h[2] / 16, 4)] for h in HITCH]},
    "terrain": {"neige": 1.0, "glace": 1.0, "ailleurs": 0.4},
}

VUE = dict(az=34, dist=12.0, eye_h=2.5, look_h=1.3, fov=32, mid_h=1.4, center=(0, 0, 0.0))
POSE = {}
POSES_EXTREMES = [
    ("timon braqué (30°), patins en tangage sur une bosse", {"shaft": (0, 30, 0), "skid_l": (8, 0, 0),
                                                             "skid_r": (-6, 0, 0)}),
    ("lanterne et chaînes en balancement (25°)", {"lantern_0": (0, 0, 25), "chain_0": (0, 0, 25), "chain_1": (0, 0, -25)}),
    ("bâche soulevée, piston sorti", {"cloth_0": (8, 0, 0), "cloth_1": (0, 0, -14), "cloth_2": (0, 0, 14)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
