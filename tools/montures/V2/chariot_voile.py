"""Chariot à voile (#20, équipe V2, 1.50.0) : coque de barque sur roues, mât, vergue et voile au lion, manivelle d'appoint.

    python3 tools/montures/V2/chariot_voile.py

Image de référence : case 20 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Coque de bois brun en bordages qui se resserrent vers la quille, plat-bord de bois clair débordant, bouts de poutres
à la proue ; deux petites roues directrices à l'avant (steer_*), deux grandes roues à bandage de fer à l'arrière ;
mât (mast) au milieu, vergue (boom, en lacet vers le vent) et voile carrée en trois laizes bombées (sail) : l'emblème
au lion est peint sur la voile, qui sert à la propulsion ; gaillard arrière avec la manivelle du moteur d'appoint
(gear_x_1 et le grand engrenage gear_x_0 contre la roue arrière gauche), deux bittes de laiton, un levier et une
lanterne sur pied (lantern_0, verre glow_0). Deux places sur le banc derrière le mât.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "chariot_voile"
SAIL_TOP = 66.0
SZ = -3.4       # la vergue et la voile pendent devant le mât (Z de la toile)
BULGE = 7.0     # la voile se gonfle vers l'avant (rotation X des laizes, degrés)
SWEEP = 18.0    # les laizes des côtés reculent vers les bords (rotation Y, degrés)
FLARE = 7.0     # et s'évasent vers le bas (rotation Z, degrés)


def laize(g, name, x0, x1, y_bot, rot, origin, tabs):
    """Une laize de voile (toile tendue) et ses languettes déchirées du bas, toutes tournées ensemble."""
    g.box(name, (x0, y_bot, SZ - 0.3), (x1, SAIL_TOP, SZ + 0.3), "canvas",
          rot=rot, origin=origin)
    n = len(tabs)
    w = (x1 - x0) / n
    for k, yb in enumerate(tabs):
        g.box("%s_bas_%d" % (name, k), (x0 + k * w, yb, SZ - 0.3), (x0 + (k + 1) * w, y_bot, SZ + 0.3), "canvas", rot=rot,
              origin=origin, seed=k % 2)


def build():
    m = V.Model(ID, tex=512, density=2.0)
    root = m.root
    body = root.group("body", (0, 12, 0))

    # ------------------------------------------------------------ coque : bordages bruns qui se resserrent
    # partie droite (du maître-couple ZB au tableau arrière), puis proue effilée : chaque bordage se poursuit par deux
    # planches inclinées qui convergent vers l'étrave, garnies à l'intérieur de marches pleines (plancher de proue)
    ZB = -16.0
    body.box("bordage_0", (-13.5, 15.0, ZB), (13.5, 20.0, 35.0), {"*": "wood_h", "up": "wood_v"})
    body.box("bordage_1", (-12.0, 11.5, ZB), (12.0, 15.0, 34.0), "wood_h")
    body.box("bordage_2", (-10.0, 8.5, ZB), (10.0, 11.5, 32.0), "wood_h")
    body.box("quille", (-7.0, 6.5, ZB), (7.0, 8.5, 29.0), "wood_d")
    for k, (y0, y1, hw, L) in enumerate(((15.0, 20.0, 13.5, 21.0), (11.5, 15.0, 12.0, 17.0), (8.5, 11.5, 10.0, 12.0))):
        dx = hw - 2.0
        alpha = math.degrees(math.atan2(dx, L))
        lp = L / math.cos(math.radians(alpha)) + 0.6
        for sx in (-1, 1):
            xo = sx * (hw - 0.8)
            body.box("proue_%d" % k, (xo - 0.8, y0 + 0.02 * k, ZB - lp), (xo + 0.8, y1 - 0.02 * k, ZB + 0.6),
                     {"*": "wood_h", "up": "wood"}, rot=(0, sx * alpha, 0), origin=(xo, (y0 + y1) / 2, ZB), seed=k % 2)
        j = 0
        while True:
            zf = ZB - 3.0 * (j + 1)
            w = hw - 1.6 - dx * (ZB - zf) / L - 0.15
            if w < 0.7:
                break
            body.box("proue_%d_plein_%d" % (k, j), (-w, y0 + 0.05, zf), (w, y1 - (0.05 if k else 0.0), ZB - 3.0 * j),
                     {"*": "wood_d", "up": "wood_v"})
            j += 1
    body.box("brion", (-1.5, 6.5, ZB - 18.0), (1.5, 8.5, ZB), "wood_d", rot=(16, 0, 0), origin=(0, 7.5, ZB))
    # étrave relevée, penchée vers l'avant, volute d'or au sommet
    body.box("etrave", (-1.6, 11.0, -36.6), (1.6, 30.0, -33.4), "beam_l", rot=(-12, 0, 0), origin=(0, 11.0, -35.0))
    body.box("etrave_volute", (-2.0, 28.4, -42.0), (2.0, 31.6, -38.8), "gold", rot=(45, 0, 0), origin=(0, 30.0, -40.4))
    body.box("tableau", (-12.6, 12.0, 35.0), (12.6, 19.8, 36.6), {"*": "wood", "south": "wood_h+bands_gold"})
    for sx in (-1, 1):
        x0, x1 = (-13.8, -13.4) if sx < 0 else (13.4, 13.8)
        body.box("liston", (x0, 17.0, ZB + 0.3), (x1, 18.0, 34.0), "wood_d")

    # ------------------------------------------------------------ plat-bord de bois clair, débordant, relevé à la proue
    for sx in (-1, 1):
        x0, x1 = (-16.0, -12.5) if sx < 0 else (12.5, 16.0)
        body.box("plat_bord", (x0, 20.0, ZB), (x1, 24.0, 37.5), {"*": "beam_l", "up": "wood_lh"})
        body.box("cheville", (x0 - 0.3 if sx < 0 else x1 - 0.7, 21.6, -13.0), (x0 + 0.7 if sx < 0 else x1 + 0.3, 22.6, -12.0),
                 "iron_plain")
        body.box("cheville_ar", (x0 - 0.3 if sx < 0 else x1 - 0.7, 21.6, 30.0), (x0 + 0.7 if sx < 0 else x1 + 0.3, 22.6, 31.0),
                 "iron_plain")
        # lisse de proue : monte de 12° et rejoint l'étrave
        xr = sx * 14.2
        dxr, lr = 12.8, 21.0
        ar = math.degrees(math.atan2(dxr, lr))
        body.box("plat_bord_proue", (xr - 1.2, 20.2, ZB - lr / math.cos(math.radians(ar)) - 0.4), (xr + 1.2, 23.8, ZB + 0.8),
                 {"*": "beam_l", "up": "wood_lh"}, rot=(12, sx * ar, 0), origin=(xr, 22.0, ZB))
    body.box("traverse_proue", (-18.0, 23.0, ZB - 3.6), (18.0, 25.4, ZB - 0.6), {"*": "beam_l", "up": "wood_lh"})
    body.box("plat_bord_ar", (-12.5, 20.0, 34.0), (12.5, 24.0, 37.5), "beam_l")

    # ------------------------------------------------------------ cockpit : plancher, banc, tonnelet à la proue
    body.box("banc", (-12.5, 20.0, 9.0), (12.5, 22.5, 15.0), {"*": "wood", "up": "wood_lh"})
    body.box("tonnelet", (-6.5, 20.0, -22.0), (-1.0, 25.0, -16.5), {"*": "wood_d+bands", "up": "wood_d"})
    body.box("rouleau", (1.0, 20.0, -21.5), (7.0, 22.6, -18.5), "rope")

    # ------------------------------------------------------------ gaillard arrière et manivelle
    body.box("gaillard", (-12.5, 20.0, 18.0), (12.5, 27.0, 34.0), {"*": "wood", "north": "wood_h+border"})
    body.box("gaillard_dessus", (-12.5, 27.0, 17.5), (12.5, 28.0, 34.0), "wood_lh")
    body.box("carter", (-8.0, 28.0, 21.0), (4.0, 33.0, 30.0),
             {"*": "wood_r", "west": "wood_r+crate", "north": "wood_r+crate", "up": "wood_r"})
    body.box("carter_bord", (-8.4, 32.4, 20.6), (4.4, 33.6, 30.4), "brass")
    crank = V.gear_x(body, "1", (-9.0, 30.6, 25.5), 3.4, 1.2, mat="brass", teeth=8)
    crank.box("manivelle_bras", (-10.2, 30.1, 25.0), (-9.6, 35.0, 26.0), "iron_plain")
    crank.box("manivelle_poignee", (-12.6, 34.0, 25.0), (-10.2, 35.0, 26.0), "wood_d")
    lev = body.group("levier", (1.0, 33.6, 25.5))
    lev.box("levier_tige", (0.4, 33.6, 25.0), (1.6, 40.0, 26.0), "iron", rot=(-28, 0, 0), origin=(1.0, 33.6, 25.5))
    lev.box("levier_tete", (-1.0, 39.0, 21.8), (3.0, 41.0, 24.0), "iron_plain")
    for k, (x, z) in enumerate(((-9.6, 20.2), (8.0, 21.0))):
        body.box("bitte_%d" % k, (x - 1.5, 28.0, z - 1.5), (x + 1.5, 36.0, z + 1.5), "brass")
        body.box("bitte_%d_bague" % k, (x - 1.9, 33.0, z - 1.9), (x + 1.9, 34.2, z + 1.9), "wood_d")
        body.box("bitte_%d_tete" % k, (x - 2.6, 36.0, z - 2.6), (x + 2.6, 39.6, z + 2.6), {"*": "brass", "up": "gold"})
        body.box("bitte_%d_bouton" % k, (x - 1.2, 39.6, z - 1.2), (x + 1.2, 40.8, z + 1.2), "gold")
    # lanterne sur pied, au coin arrière gauche
    body.box("lanterne_pied", (-12.0, 28.0, 29.5), (-7.0, 29.6, 34.0), "brass")
    V.lantern(body, "0", (-9.5, 41.6, 31.75), size=6.6, height=10.0, frame="iron", cap="brass", hang=1.4, glow="0")
    body.box("lanterne_tige", (-10.1, 39.2, 31.15), (-8.9, 41.6, 32.35), "iron")
    body.box("lanterne_bouton", (-11.4, 41.6, 29.85), (-7.6, 44.4, 33.65), {"*": "brass", "up": "gold"})

    # ------------------------------------------------------------ mât, vergue (boom) et voile (sail)
    mast = body.group("mast", (0, 20.0, 0))
    mast.box("emplanture", (-3.2, 20.0, -3.2), (3.2, 22.6, 3.2), "brass")
    mast.box("mat", (-1.75, 22.6, -1.75), (1.75, 70.0, 1.75), "beam_d")
    mast.box("mat_bague", (-2.2, 40.0, -2.2), (2.2, 41.4, 2.2), "iron_plain")
    mast.box("mat_tete", (-2.4, 70.0, -2.4), (2.4, 74.0, 2.4), "beam_d")
    mast.box("contrefiche", (-1.2, 22.0, 2.0), (1.2, 24.4, 15.0), "beam", rot=(22, 0, 0), origin=(0, 23.0, 2.0))
    boom = mast.group("boom", (0, 67.5, 0))
    boom.box("vergue", (-24.0, 66.0, SZ - 1.3), (24.0, 69.0, SZ + 1.3), "beam_d")
    boom.box("racage", (-2.6, 66.4, SZ + 1.3), (2.6, 68.6, 2.6), "rope")
    for sx in (-1, 1):
        boom.box("vergue_bout", (sx * 24.0 - 0.8 if sx > 0 else -25.0, 65.6, SZ - 1.7), (25.0 if sx > 0 else -23.2, 69.4, SZ + 1.7),
                 "wood_d")
    for k, x in enumerate((-15.0, -5.5, 5.5, 15.0)):
        boom.box("collier_%d" % k, (x - 0.8, 65.6, SZ - 1.7), (x + 0.8, 69.4, SZ + 1.7), "steel_plain")
    sail = boom.group("sail", (0, SAIL_TOP, SZ))
    laize(sail, "laize_mil", -7.0, 7.0, 37.0, (BULGE, 0, 0), (0, SAIL_TOP, SZ), (32.6, 31.0, 33.8, 31.8))
    laize(sail, "laize_g", -22.0, -8.0, 38.0, (BULGE, SWEEP, -FLARE), (-7.5, SAIL_TOP, SZ), (34.6, 32.4, 35.4, 33.0))
    laize(sail, "laize_d", 8.0, 22.0, 38.0, (BULGE, -SWEEP, FLARE), (7.5, SAIL_TOP, SZ), (33.2, 35.0, 32.0, 34.2))
    # l'emblème peint : écu rouge bordé d'or, lion d'or, à cheval sur la laize du milieu
    sail.box("ecu", (-8.6, 39.5, SZ - 0.95), (8.6, 63.0, SZ - 0.35), {"*": "canvas", "north": "canvas+lion_voile", "south": "canvas"},
             rot=(BULGE, 0, 0), origin=(0, SAIL_TOP, SZ))
    sail.box("ecu_dos", (-6.9, 39.5, SZ + 0.35), (6.9, 63.0, SZ + 0.95), {"*": "canvas", "south": "canvas+lion_voile", "north": "canvas"},
             rot=(BULGE, 0, 0), origin=(0, SAIL_TOP, SZ))

    # ------------------------------------------------------------ roues
    for sx, nm in ((-1, "fl"), (1, "fr")):
        cx = sx * 12.6
        st = root.group("steer_" + nm, (cx, 5.05, -20.0))
        V.wheel(st, nm, (cx, 5.05, -20.0), 5.0, 2.8, rim="wood_d", spokes="gold", hub="gold", n_seg=8, n_spokes=6,
                rim_th=1.6, hub_r=1.5)
    root.box("essieu_av", (-11.0, 4.4, -20.7), (11.0, 5.8, -19.3), "iron")
    root.box("pivot_av", (-2.0, 5.8, -22.0), (2.0, 8.6, -18.0), "iron_plain")
    for sx, nm in ((-1, "bl"), (1, "br")):
        V.wheel(root, nm, (sx * 15.5, 9.55, 23.0), 9.5, 3.6, rim="iron_plain", spokes="gold", hub="gold", n_seg=12,
                n_spokes=8, rim_th=2.2, hub_r=2.4, flange="wood_d")
    root.box("essieu_ar", (-13.4, 8.85, 22.3), (13.4, 10.25, 23.7), "iron")
    V.gear_x(root, "0", (-18.2, 9.55, 23.0), 5.4, 1.4, mat="gold", teeth=8)
    # chaîne de transmission de la manivelle vers le grand engrenage
    body.box("transmission", (-15.0, 13.6, 24.2), (-14.0, 27.6, 25.2), "iron_plain", rot=(-8, 0, 0), origin=(-14.5, 20, 24.7))

    # ------------------------------------------------------------ places
    body.marker("seat_0", (-5.0, 22.5, 12.0))
    body.marker("seat_1", (5.0, 22.5, 12.0))
    return m


FICHE = {
    "id": ID,
    "sorte": "autonome",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.4, 4.4],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 2.0, "course": 9.0, "acceleration": 1.5, "virage": 3.5, "recul": 1.0},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 9.0, "hauteur": 3.8},
    "sons": {
        "pas": "medievalships:vehicle.wood.wheel_creak",
        "cri": "medievalships:vehicle.sail.flap_strong",
        "souffle": "medievalships:vehicle.sail.flutter_loop",
        "meca": "medievalships:vehicle.wood.mast_creak",
    },
    "propulsion": "vent",
}

VUE = dict(az=22, dist=12.0, eye_h=2.4, look_h=2.3, fov=36, mid_h=2.2, center=(0, 0, 0.0))
# la case montre la vergue tournée au vent
POSE = {"boom": (0, 32, 0)}
POSES_EXTREMES = [
    ("vergue au vent de travers (70°), voile gonflée", {"boom": (0, 70, 0), "sail": (12, 0, 0)}),
    ("roues avant braquées (30°), manivelle tournée", {"steer_fl": (0, 30, 0), "steer_fr": (0, 30, 0),
                                                       "gear_x_1": (120, 0, 0), "gear_x_0": (60, 0, 0)}),
    ("roulis (8°) et lanterne en balancement", {"body": (0, 0, 8), "lantern_0": (0, 0, -25), "boom": (0, -40, 0)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
