"""Chariot marchand (#18, équipe V2, 1.50.0) : toit de toile rouge, étagères, fioles, lanternes, attelé à un sanglier.

    python3 tools/montures/V2/chariot_marchand.py

Image de référence : case 18 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Plateau de bois à tiroirs et ornements d'or, banquette du marchand à l'avant (deux places), sacs de toile, rangée de
fioles (violette, rose, magenta, rouge), étagère et caisses, armoire arrière à plaque peinte au lion (pas de bannière
pendante : l'emblème est peint sur le panneau). Quatre poteaux portent la charpente du toit ; la toile rouge couvre
l'arrière et retombe en pans déchiquetés (cloth_*), guirlandes d'or (chain_*) à l'avant, deux lanternes suspendues
(lantern_*). Brancards (shaft) jusqu'au sanglier, dont la place est le repère hitch_0.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "chariot_marchand"
# le sanglier mécanique (A1) : environ 1,4 bloc de large et 2,3 de long ; sa place, au sol, au milieu de la bête
HITCH = (0.0, 0.0, -50.0)


def build():
    m = V.Model(ID, tex=512, density=2.0)
    root = m.root
    body = root.group("body", (0, 12, 0))

    # ------------------------------------------------------------ plateau et caisse à tiroirs
    body.box("plateau", (-13, 16, -25), (13, 18.5, 23), {"*": "wood_h", "up": "wood_v"})
    # 1.50.2 : caisse à tiroirs, armoire, coffret et caisses biseautés ; bas de caisse étagé
    V.crate(body, "caisse_bas", (-12, 9, -22), (12, 16, 20), "wood_d", b=1.0, top=False, plinth="wood_dv", edge="brass")
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-12.6, -12.0) if sx < 0 else (12.0, 12.6)
        body.box("tiroir_av", (x0, 10, -21), (x1, 15.4, -10), {"*": "wood", face: "wood+drawer"})
        body.box("tiroir_mil", (x0, 10, -9), (x1, 15.4, 2), {"*": "wood", face: "wood+drawer"})
        body.box("tiroir_ar", (x0, 10, 3), (x1, 15.4, 19), {"*": "wood", face: "wood+motif"})
        xa, xb = (-13.6, -13.0) if sx < 0 else (13.0, 13.6)
        body.box("bord_or", (xa, 16.4, -25), (xb, 18.1, 23), "gold")
        for z in (-25.0, -1.0, 22.2):
            body.box("ferrure", (xa - 0.3 * (sx < 0), 15.5, z), (xb + 0.3 * (sx > 0), 18.6, z + 0.6), "brass")
    body.box("bord_or_av", (-13.6, 16.4, -25.6), (13.6, 18.1, -25.0), "gold")
    body.box("tiroir_face", (-11, 10, -22.6), (11, 15.4, -22.0), {"*": "wood", "north": "wood+drawer"})
    # nez du plateau : marchepied avant et gadgets d'or
    body.box("nez", (-11, 14.5, -29), (11, 16.4, -25), "wood_h")
    body.box("nez_bord", (-11.5, 16.5, -29.4), (11.5, 17.4, -28.4), "gold")
    body.box("boule_pied", (-9.0, 17.4, -28.5), (-7.6, 19.4, -27.1), "brass")
    body.box("boule", (-9.8, 19.4, -29.3), (-6.8, 22.4, -26.3), "gold")
    body.box("gadget_socle", (7.0, 17.4, -28.6), (10.0, 18.6, -26.4), "brass")
    body.box("gadget", (7.6, 18.6, -28.0), (9.4, 21.6, -27.0), "copper")
    body.box("gadget_roue", (6.8, 20.4, -28.4), (10.2, 21.0, -26.6), "gold")

    # ------------------------------------------------------------ banquette du marchand (deux places)
    body.box("banquette", (-11, 18.5, -22), (11, 22, -15.5), {"*": "wood", "up": "wood_lh", "north": "wood+border"})
    body.box("banquette_dossier", (-11, 22, -15.5), (11, 26, -14.2), {"*": "wood", "north": "wood_l+border"})
    for sx in (-1, 1):
        body.box("accoudoir", (11.0 if sx > 0 else -11.9, 22, -22), (11.9 if sx > 0 else -11.0, 24.5, -14.6), "gold")

    # ------------------------------------------------------------ marchandises
    # sacs de toile
    body.box("sac_0", (-10.5, 18.5, -13.5), (-3.5, 26.5, -7.0), "sack")
    body.box("sac_0_noeud", (-8.0, 26.5, -11.2), (-6.0, 28.0, -9.2), "rope")
    body.box("sac_1", (-4.0, 18.5, -12.5), (2.5, 24.0, -6.5), "sack")
    body.box("sac_2", (-9.5, 26.0, -8.0), (-4.0, 30.5, -3.0), "sack")
    body.box("cruche", (3.0, 18.5, -12.0), (7.0, 24.5, -8.0), "copper")
    body.box("cruche_col", (4.0, 24.5, -11.0), (6.0, 26.5, -9.0), "copper")
    # tablette de gauche et rangée de fioles (de l'avant à l'arrière : violette, rose, magenta, rouge)
    body.box("tablette", (-12.6, 18.5, -6.0), (-6.0, 20.0, 12.0), {"*": "wood", "west": "wood+border"})
    for i, (z, liq, h) in enumerate(((-3.0, "p_violet", 7.0), (0.6, "p_rose", 8.5), (4.2, "p_magenta", 9.0),
                                     (7.8, "p_rose", 8.0), (11.0, "p_rouge", 8.5))):
        V.potion(body, "fiole_%d" % i, -9.6 + (i % 2) * 0.8, 20.0, z, 3.4, h, liq)
    # étagère centrale : deux rayons de bocaux et de caisses
    body.box("etagere_fond", (-5.0, 18.5, 11.0), (11.5, 36.0, 12.6), "wood_d")
    for sx in (-1, 1):
        body.box("etagere_joue", (-5.6 if sx < 0 else 11.0, 18.5, 4.0), (-5.0 if sx < 0 else 11.6, 36.0, 12.4), "wood")
    body.box("etagere_rayon", (-5.0, 26.5, 4.0), (11.0, 27.5, 11.0), "wood")
    body.box("etagere_toit", (-5.6, 36.0, 3.6), (11.6, 37.2, 13.0), "wood_h")
    V.crate(body, "caisse_0", (-4.5, 18.5, 4.5), (3.5, 26.5, 11.0), {"*": "wood", "west": "wood+crate", "north": "wood+crate"},
            b=0.6, top=False, edge="gold")
    V.crate(body, "caisse_1", (4.0, 18.5, 5.0), (10.5, 24.5, 11.0), {"*": "wood_l", "north": "wood_l+crate"}, b=0.6, edge="gold")
    for i, (x, liq) in enumerate(((-3.2, "p_ambre"), (0.0, "p_violet"), (3.2, "p_rouge"), (6.4, "p_rose"), (9.4, "p_ambre"))):
        V.potion(body, "bocal_%d" % i, x, 27.5, 7.5, 2.6, 5.2, liq)
    # caisse dorée à l'avant de l'étagère, coffret
    V.crate(body, "coffret", (0.5, 18.5, -5.5), (9.5, 24.0, 2.5), {"*": "wood_r", "up": "wood_r", "north": "wood_r+crate",
                                                                  "west": "wood_r+crate"}, b=0.7, top=False, edge="gold")
    body.box("coffret_couvercle", (0.2, 24.0, -5.8), (9.8, 25.4, 2.8), "gold")

    # ------------------------------------------------------------ armoire arrière, plaque peinte au lion
    V.crate(body, "armoire", (-12, 18.5, 14.0), (12, 38, 22.5), {"*": "wood", "north": "wood+border", "south": "wood+bands_gold"},
            b=1.0, top=False, edge="gold")
    body.box("armoire_corniche", (-12.6, 38, 13.4), (12.6, 39.6, 23.1), "gold")
    for sx in (-1, 1):
        face = "west" if sx < 0 else "east"
        x0, x1 = (-12.7, -12.0) if sx < 0 else (12.0, 12.7)
        body.box("armoire_porte", (x0, 20, 14.6), (x1, 36.5, 18.0), {"*": "wood", face: "wood+crate"})
        # plaque peinte (rouge, lion d'or) sur le poteau arrière : l'emblème, sans bannière
        xa, xb = (-13.9, -13.0) if sx < 0 else (13.0, 13.9)
        body.box("plaque_lion", (xa, 26.0, 18.6), (xb, 40.0, 23.4), {"*": "gold", face: "cloth_flat+lion_plate"})

    # ------------------------------------------------------------ poteaux et charpente du toit
    for sx in (-1, 1):
        for z in (-8.0, 20.0):
            body.box("poteau", (sx * 11.5 - 1.6, 20.5, z - 1.6), (sx * 11.5 + 1.6, 49.5, z + 1.6), "beam")
            body.box("chapiteau", (sx * 11.5 - 2.4, 49.5, z - 2.4), (sx * 11.5 + 2.4, 52, z + 2.4), {"*": "beam_d"})
            body.box("chapiteau_or", (sx * 11.5 - 2.5, 47.8, z - 2.5), (sx * 11.5 + 2.5, 49.5, z + 2.5), "gold")
            body.box("poteau_pied", (sx * 11.5 - 2.0, 18.5, z - 2.0), (sx * 11.5 + 2.0, 20.5, z + 2.0), "brass")
    for sx in (-1, 1):
        body.box("longrine", (sx * 11.5 - 2.0, 52, -29.0), (sx * 11.5 + 2.0, 56.0, 24.0), "beam")
        body.box("longrine_bout", (sx * 11.5 - 2.6, 51.4, -32.0), (sx * 11.5 + 2.6, 56.6, -29.0), {"*": "wood_d", "north": "wood_d+crate"})
        body.box("longrine_bout_or", (sx * 11.5 - 2.7, 53.0, -32.4), (sx * 11.5 + 2.7, 54.6, -28.6), "gold")
        body.box("longrine_ar", (sx * 11.5 - 2.6, 51.4, 24.0), (sx * 11.5 + 2.6, 56.6, 26.6), "wood_d")
        body.box("bloc_mil", (sx * 11.5 - 2.8, 52.6, -11.6), (sx * 11.5 + 2.8, 58.6, -4.4), {"*": "wood_d", "up": "wood_d"})
        body.box("bloc_mil_or", (sx * 11.5 - 3.0, 54.8, -11.8), (sx * 11.5 + 3.0, 56.2, -4.2), "gold")
    for z in (-27.5, -8.0, 20.0):
        body.box("traverse", (-9.5, 52.5, z - 1.5), (9.5, 55.0, z + 1.5), "beam")
    body.box("faitage", (-1.5, 55.0, -29.0), (1.5, 57.0, 24.0), "beam")
    for sx in (-1, 1):
        body.box("console", (sx * 11.5 - 1.0, 47.0, -11.5), (sx * 11.5 + 1.0, 52, -9.5), "beam_d",
                 rot=(-35, 0, 0), origin=(sx * 11.5, 52, -9.5))

    # ------------------------------------------------------------ toile rouge (dessus, pans des côtés et de l'arrière)
    # 1.50.2 : toit de toile bombé (voûte de rayon 21 px, sept laizes), pignons de toile sous la voûte
    top = body.group("cloth_0", (0, 57.4, 6.0))
    V.arc_z(top, "toile_dessus", 0, 41.4, 21.0, 1.0, -36, 36, 12, -4.0, 27.3, {"*": "cloth", "down": "cloth_flat",
                                                                             "north": "cloth+border", "south": "cloth+border"})
    for k, (zc0, zc1) in enumerate(((-3.8, -3.2), (26.5, 27.1))):
        top.box("toile_pignon_%d" % k, (-12.0, 56.0, zc0), (12.0, 57.3, zc1), "cloth_flat")
        top.box("toile_pignon_%d_b" % k, (-9.0, 57.3, zc0), (9.0, 59.2, zc1), "cloth_flat")
        top.box("toile_pignon_%d_c" % k, (-5.0, 59.2, zc0), (5.0, 60.6, zc1), "cloth_flat")
    for sx, nm in ((-1, "cloth_1"), (1, "cloth_2")):
        x0 = -14.0 if sx < 0 else 13.4
        side = body.group(nm, (x0 + 0.3, 57.0, 10.0))
        side.box("toile_pan", (x0, 46.0, -4.0), (x0 + 0.6, 57.0, 25.5), "cloth")
        V.tattered(side, "toile_frange", x0 - 0.05 if sx < 0 else x0 + 0.05, x0 + 0.55 if sx < 0 else x0 + 0.65,
                   -4.0, 25.5, 46.0, 35.0, "cloth", axis="z", step=3.0, th=0.6, seed=(0 if sx < 0 else 2),
                   jag=(0, 4.0, 1.5, 6.0, 0.5, 3.0, 7.0, 2.0))
    rear = body.group("cloth_3", (0, 57.0, 27.0))
    rear.box("toile_ar", (-14.0, 47.0, 26.7), (14.0, 57.0, 27.3), "cloth")
    V.tattered(rear, "toile_ar_frange", -14.0, 14.0, 26.75, 27.25, 47.0, 40.0, "cloth", axis="x", step=3.5, th=0.5,
               seed=1, jag=(0, 2.5, 4.0, 1.0))

    # ------------------------------------------------------------ guirlandes d'or et lanternes
    # 1.50.0 (équipe V2, passe de fidélité ; 1.50.1 : chaînes encore épaissies comme sur la case) : maillons plus gros, festons doubles sous l'avant du toit et pendeloques
    # d'or, toujours dans les groupes chain_* (aucun os nouveau)
    def feston(g, nm, p0, p1, sag, n, size=1.3):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        for k in range(1, n):
            t = k / n
            q = p0 + (p1 - p0) * t
            q[1] -= sag * 4 * t * (1 - t)
            sz = size if k % 2 == 0 else size * 0.7
            g.box("%s_%d" % (nm, k), tuple(q - sz / 2), tuple(q + sz / 2), "gold" if k % 2 == 0 else "brass", seed=0)

    def pendeloque(g, nm, top, n=3):
        x, y, z = top
        for k in range(n):
            sz = 0.8 if k % 2 == 0 else 1.1
            g.box("%s_%d" % (nm, k), (x - sz / 2, y - 1.1 * (k + 1), z - sz / 2), (x + sz / 2, y - 1.1 * k, z + sz / 2),
                  "brass" if k % 2 == 0 else "gold", seed=0)
        g.box(nm + "_goutte", (x - 0.9, y - 1.1 * n - 1.8, z - 0.9), (x + 0.9, y - 1.1 * n, z + 0.9), "gold", seed=0)

    g0 = V.garland(body, "0", (-11.5, 51.2, -28.0), (-11.5, 51.2, -10.6), 8.0, n=12, size=2.3)
    feston(g0, "feston", (-11.9, 50.4, -28.0), (-11.9, 50.4, -19.3), 3.2, 6, size=1.6)
    feston(g0, "feston_b", (-11.9, 50.4, -19.3), (-11.9, 50.4, -10.6), 3.2, 6, size=1.6)
    pendeloque(g0, "pendeloque", (-11.5, 51.2 - 8.0 - 0.6, -19.3))
    V.garland(body, "1", (-11.5, 51.2, -5.4), (-11.5, 51.2, 3.5), 4.5, n=7, size=2.1)
    g2 = V.garland(body, "2", (11.5, 51.2, -28.0), (11.5, 51.2, -10.6), 8.0, n=12, size=2.3)
    feston(g2, "feston", (11.9, 50.4, -28.0), (11.9, 50.4, -19.3), 3.2, 6, size=1.6)
    feston(g2, "feston_b", (11.9, 50.4, -19.3), (11.9, 50.4, -10.6), 3.2, 6, size=1.6)
    pendeloque(g2, "pendeloque", (11.5, 51.2 - 8.0 - 0.6, -19.3))
    g3 = V.garland(body, "3", (-9.0, 51.6, -27.5), (9.0, 51.6, -27.5), 5.0, n=13, size=2.3)
    for k, (xa, xb) in enumerate(((-9.0, -3.0), (-3.0, 3.0), (3.0, 9.0))):
        feston(g3, "feston_%d" % k, (xa, 50.9, -29.8), (xb, 50.9, -29.8), 2.6, 4, size=1.6)
    for k, xp in enumerate((-3.0, 3.0)):
        pendeloque(g3, "pendeloque_%d" % k, (xp, 50.2, -29.8), n=2)
    pendeloque(g3, "pendeloque_c", (0.2, 51.6 - 5.0 - 0.85, -27.5), n=3)
    V.lantern(body, "0", (-11.5, 51.4, -30.5), size=7.0, height=10.0, hang=4.0, glow="0")
    V.lantern(body, "1", (-11.5, 52.0, 5.0), size=7.0, height=10.0, hang=4.0, glow="1")

    # ------------------------------------------------------------ brancards jusqu'au sanglier
    # 1.50.0 (équipe V2, passe de fidélité) : les brancards forment un sous-groupe de shaft (même pivot) et s'arrêtent
    # juste après le repère hitch_0 au lieu de filer loin devant
    sh = body.group("shaft", (0, 12.5, -24.0))
    br = sh.group("brancards", (0, 12.5, -24.0))
    for sx in (-1, 1):
        x = sx * 12.5
        br.box("brancard", (x - 1.0, 11.5, -53.6), (x + 1.0, 13.5, -22.0), "beam", rot=(-3, 0, 0), origin=(x, 12.5, -24))
        br.box("brancard_bout", (x - 1.3, 12.6, -55.6), (x + 1.3, 15.6, -53.2), "brass", rot=(-3, 0, 0), origin=(x, 12.5, -24))
        br.box("anneau", (x - 0.4 if sx > 0 else x - 1.8, 13.2, -46.0), (x + 1.8 if sx > 0 else x + 0.4, 15.8, -44.0),
               "brass", rot=(-3, 0, 0), origin=(x, 12.5, -24))
        br.box("chaine_trait", (x - 0.4, 12.0, -44.5), (x + 0.4, 12.8, -25.0), "iron_plain", rot=(-3, 0, 0),
               origin=(x, 12.5, -24))
    sh.box("palonnier", (-12.0, 11.8, -23.6), (12.0, 13.6, -21.8), "beam_d")
    root.marker("hitch_0", HITCH)

    # ------------------------------------------------------------ roues
    for sx, nm in ((-1, "fl"), (1, "fr")):
        cx = sx * 15.0
        st = root.group("steer_" + nm, (cx, 7.05, -10.0))
        V.wheel(st, nm, (cx, 7.05, -10.0), 7.0, 3.4, rim="wood_d", spokes="gold", hub="gold", n_seg=10, n_spokes=8,
                rim_th=2.0, flange="gold")
    root.box("essieu_av", (-13.3, 6.3, -10.7), (13.3, 7.7, -9.3), "iron")
    root.box("sellette", (-9, 7.7, -12.5), (9, 9.0, -7.5), "wood_d")
    for sx, nm in ((-1, "bl"), (1, "br")):
        V.wheel(root, nm, (sx * 16.0, 9.05, 13.0), 9.0, 4.2, rim="wood_d", spokes="gold", hub="gold", n_seg=12,
                n_spokes=8, rim_th=2.4, flange="gold")
    root.box("essieu_ar", (-14, 8.3, 12.3), (14, 9.7, 13.7), "iron")
    for sx in (-1, 1):
        body.box("ressort", (sx * 10.5 - 0.9, 9.7, 8.0), (sx * 10.5 + 0.9, 10.5, 18.0), "iron_plain")
        # garde-roue doré au-dessus de la grande roue
        for k, a in enumerate((-45, -15, 15, 45)):
            body.box("garde_roue_%d" % k, (sx * 16.0 - 2.6, 19.4, 13.0 - 2.9), (sx * 16.0 + 2.6, 20.6, 13.0 + 2.9),
                     "gold" if k % 2 else "wood", rot=(a, 0, 0), origin=(sx * 16.0, 9.0, 13.0))

    # ------------------------------------------------------------ places
    body.marker("seat_0", (-5.0, 22.0, -18.5))
    body.marker("seat_1", (5.0, 22.0, -18.5))
    return m


FICHE = {
    "id": ID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.2, 3.6],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 3.0, "course": 6.0, "acceleration": 2.0, "virage": 4.0, "recul": 1.5},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 8.5, "hauteur": 3.4},
    "sons": {
        "pas": "medievalships:vehicle.wood.wheel_creak",
        "cri": "medievalships:vehicle.caravan.grelots",
        "souffle": "medievalships:vehicle.caravan.luggage",
        "meca": "medievalships:vehicle.wood.axle_squeak",
    },
    "attelage": {"animal": "sanglier_mecanique", "nombre": 1,
                 "positions": [[round(HITCH[0] / 16, 4), round(HITCH[1] / 16, 4), round(HITCH[2] / 16, 4)]]},
}

VUE = dict(az=34, dist=11.5, eye_h=2.3, look_h=1.85, fov=34, mid_h=1.8, center=(0, 0, 0.3))
POSE = {}
POSES_EXTREMES = [
    ("roues avant braquées (30°), brancards suivant le sanglier", {"steer_fl": (0, 30, 0), "steer_fr": (0, 30, 0),
                                                                 "shaft": (0, 25, 0)}),
    ("lanternes et guirlandes en balancement (25°)", {"lantern_0": (25, 0, 0), "lantern_1": (-25, 0, 18),
                                                      "chain_0": (0, 0, 20), "chain_3": (25, 0, 0)}),
    ("toile soulevée par le vent", {"cloth_1": (0, 0, -18), "cloth_2": (0, 0, 18), "cloth_3": (18, 0, 0)}),
]


if __name__ == "__main__":
    mdl = build()
    print(mdl.write(FICHE))
