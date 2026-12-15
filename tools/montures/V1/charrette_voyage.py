"""Monture 11 -- PETITE CHARRETTE DE VOYAGE (1.50.0, equipe V1) : deux grandes roues a jante de fer boulonnee et
moyeu de laiton, caisse de bois dore renforcee de ferrures, coffre avant, banquette rouge, haut dossier sculpte au
lion, petit toit de poutres sombres sur quatre poteaux, lanterne allumee pendue a l'angle avant gauche, brancards
de bois clair et leur bequille, embleme au lion PEINT sur le flanc et sur l'arriere (pas de banniere pendante).
1.54.11 (V1k, revue A2j) : caisse et toit 5 px plus hauts (les sieges ne bougent pas : la garde au toit gagne 5 px),
bois de la caisse plus sombre, poutres et poteaux plus clairs (charpente claire sur caisse sombre, comme la photo).
1.54.15 (V1l, contre-revue A2k) : le coffre avant revient a sa hauteur de la 1.54.9 (jambes du cheval vues du pilote).

Attelage : 1 cheval_mecanique entre les brancards (hitch_0). Places : 2 (seat_0 conducteur, seat_1 a sa droite).
Usage : python3 tools/montures/V1/charrette_voyage.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "charrette_voyage"
# 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, cap moyen), la moitié de l'écart à la photo
# au-delà de 20 %, zones stables d'au moins 5 % : roues S 3,64, siège L 1,40 (corps L 0,80 : juste au seuil, rien).
# 1.54.10 (V1i) : plus de gain sur les roues, passées au bois brun des photos (leur écart était le gris du fer).
GAINS_JEU = {"selle": (1.202, 1.0)}
# 1.54.11 (V1k, revue A2j) : teintes par matiere ; la zone « corps » melait la caisse (en jeu 1,20 x la photo) et les
# poutres du toit (0,75). Bois de la caisse (planks, planks_v, dossier compris, qui prenait le gain du siege) : luma x0,85,
# sat x1,07 ; poutres et planches du toit (« @toit ») et poteaux (« @poteau ») : luma x1,35.
GAINS_MATIERE = {"planks": (0.85, 1.07), "planks_v": (0.85, 1.07), "@toit": (1.35, 1.0), "@poteau": (1.35, 1.0)}
DY = 5.0 / 16                # 1.54.11 : caisse et toit rehausses de 5 px
R = 0.6             # rayon des roues
AXZ = 0.48          # essieu (vers l'arriere, comme sur l'image)
WX = 0.98           # plan median des roues
FL = 0.72           # dessus du plancher
HITCH = (0.0, 0.0, -3.4)


def build():
    # 1.54.10 (V1i, photo 11) : roues de bois dore, moyeu de fer
    m = L.Model(MID, vtex.Atlas(11, extra=dict(vtex.roues_bois("dore"), hubface=(24, 24, vtex.p_hubface_fer))))
    m.gains_jeu = GAINS_JEU
    m.gains_matiere = GAINS_MATIERE
    root = m.root
    body = m.bone("body", root, (0, R, AXZ))

    # -------------------------------------------------- chassis et plancher
    for sx in (-1, 1):
        m.box(body, "longeron", (sx * 0.6 - 0.07, FL - 0.22, -1.18), (sx * 0.6 + 0.07, FL - 0.08, 1.08), "dbeam")
        # jupe : planches de flanc sous le plancher (caisse haute, comme sur l'image)
        m.box(body, "jupe", (sx * 0.78 - 0.04, 0.36, -1.18), (sx * 0.78 + 0.04, FL, 1.08),
              {"all": "planks", "up": None})
        m.box(body, "jupe_bas", (sx * 0.78 - 0.06, 0.31, -1.2), (sx * 0.78 + 0.06, 0.38, 1.1), "dbeam")
    for z in (-1.05, -0.3, 0.95):
        m.box(body, "traverse", (-0.67, FL - 0.2, z - 0.06), (0.67, FL - 0.08, z + 0.06), "dbeam")
    m.box(body, "plancher", (-0.78, FL - 0.08, -1.2), (0.78, FL, 1.1), {"all": "planks", "up": "floor"})
    m.box(root, "essieu", (-0.86, R - 0.055, AXZ - 0.055), (0.86, R + 0.055, AXZ + 0.055), "darkiron")
    for sx in (-1, 1):
        m.box(body, "bride", (sx * 0.6 - 0.09, R - 0.08, AXZ - 0.08), (sx * 0.6 + 0.09, FL - 0.06, AXZ + 0.08),
              "ironriv")
        m.box(root, "bride_e", (sx * 0.84 - 0.03, R - 0.075, AXZ - 0.075), (sx * 0.84 + 0.03, R + 0.075,
                                                                            AXZ + 0.075), "brass")

    # -------------------------------------------------- coffre avant
    # 1.54.15 (V1l, contre-revue A2k) : le coffre revient a sa hauteur de la 1.54.9 (haut a 22,4 px) : rehausse, il
    # cachait les jambes du cheval au pilote ; ridelles et dossier gardent leurs +5 px, le coin avant des ridelles monte
    # avec elles et ferme leur bout
    y1 = 1.4
    m.box(body, "coffre_av", (-0.76, FL, -1.18), (0.76, y1, -0.46), {"all": "planks", "north": "planks_v"})
    m.box(body, "coffre_couv", (-0.8, y1, -1.22), (0.8, y1 + 0.06, -0.47), "lbeam")   # s'arrete au bout des ridelles
    m.box(body, "pare_choc", (-0.84, 0.5, -1.32), (0.84, 0.74, -1.18), "beam")
    m.box(body, "pare_choc_fer", (-0.8, 0.55, -1.345), (0.8, 0.69, -1.32), "strap")
    for sx in (-1, 1):
        m.box(body, "embout_pc", (sx * 0.86 - 0.1 * (sx > 0), 0.48, -1.375), (sx * 0.86 + 0.1 * (sx < 0), 0.76,
                                                                               -1.16), "gold")
        for z, yc in ((-1.18, y1), (-0.46, 1.34 + DY)):
            m.box(body, "coin", (sx * 0.76 - 0.05, FL, z - 0.05), (sx * 0.76 + 0.05, yc, z + 0.05), "gold")
    for y in (0.92, 1.18):
        m.box(body, "galon_av", (-0.72, y - 0.025, -1.2), (0.72, y + 0.025, -1.18), "trim")
        for sx in (-1, 1):
            m.box(body, "galon_fl", (sx * 0.76 - 0.01, y - 0.025, -1.14), (sx * 0.76 + 0.01, y + 0.025, -0.5),
                  "trim")
    for x in (-0.4, 0.4):
        m.box(body, "penture", (x - 0.05, 0.8, -1.225), (x + 0.05, 1.36, -1.18), "strap")
    m.box(body, "serrure", (-0.08, 1.0, -1.23), (0.08, 1.12, -1.18), "gold")

    # -------------------------------------------------- flancs de l'habitacle, banquette, dossier sculpte
    for sx in (-1, 1):
        m.box(body, "ridelle", (sx * 0.76 - 0.03, FL, -0.46), (sx * 0.76 + 0.03, 1.34 + DY, 0.5), "planks")
        m.box(body, "lisse", (sx * 0.76 - 0.075, 1.34 + DY, -0.46), (sx * 0.76 + 0.075, 1.43 + DY, 0.5), "brassb")
        m.box(body, "montant_r", (sx * 0.76 - 0.085, FL - 0.02, 0.0), (sx * 0.76 + 0.085, 1.34 + DY, 0.1), "beam")
    bench_y = 1.18
    m.box(body, "caisson_banc", (-0.7, FL, 0.04), (0.7, bench_y - 0.1, 0.48), "planks_v")
    m.box(body, "banc", (-0.72, bench_y - 0.1, 0.02), (0.72, bench_y - 0.04, 0.5), "lbeam")
    m.box(body, "coussin", (-0.66, bench_y - 0.04, 0.05), (0.66, bench_y + 0.03, 0.47), "cushion")
    y2 = 1.98 + DY
    m.box(body, "dossier", (-0.76, FL, 0.5), (0.76, y2, 1.08), {"all": "planks_v", "up": "planks"})
    m.box(body, "dossier_couv", (-0.8, y2, 0.46), (0.8, y2 + 0.06, 1.12), "lbeam")
    m.box(body, "dossier_coussin", (-0.62, bench_y + 0.06, 0.44), (0.62, 1.62, 0.5), "cushion")
    for sx in (-1, 1):
        m.box(body, "panneau_lion", (sx * 0.76 - 0.025, 1.12 + DY, 0.56), (sx * 0.76 + 0.025, 1.86 + DY, 1.02),
              {"all": "lbeam", ("east" if sx > 0 else "west"): "lion_carved"})
        for z in (0.5, 1.08):
            m.box(body, "coin", (sx * 0.76 - 0.05, FL, z - 0.05), (sx * 0.76 + 0.05, y2, z + 0.05), "gold")
        m.box(body, "galon_d", (sx * 0.76 - 0.01, 0.9, 0.54), (sx * 0.76 + 0.01, 0.95, 1.04), "trim")
    m.box(body, "galon_ar", (-0.72, 1.6 + DY, 1.08), (0.72, 1.65 + DY, 1.1), "trim")
    m.box(body, "galon_ar", (-0.72, 0.9, 1.08), (0.72, 0.95, 1.1), "trim")
    for x in (-0.45, 0.0):
        m.box(body, "penture_ar", (x - 0.05, 1.0, 1.08), (x + 0.05, 1.55 + DY, 1.1), "strap")
    # emblemes peints (a la place des bannieres de l'image)
    L.plaque(m, body, (0.42, 1.22 + DY / 2, 1.08 + 1.0 / 32 + 0.02), 0.36, 0.56, "south", "emblem_wood")
    for sx in (-1, 1):
        L.plaque(m, body, (sx * (0.82 + 1.0 / 32), 0.86 + DY / 2, -0.42), 0.48, 0.88, "east" if sx > 0 else "west",
                 "emblem_wood")

    # -------------------------------------------------- toit sur quatre poteaux
    # 1.53 (gros plan de la photo) : poteaux epais de bois clair a bagues d'or, toit de grosses poutres sombres
    # empilees (sablieres, chevrons, faitage), bouts coiffes de fer rivete, coin avant gauche dore
    yt = 2.3 + DY
    for (x, z) in [(-0.72, -0.44), (0.72, -0.44), (-0.72, 1.0), (0.72, 1.0)]:
        L.post(m, body, x, z, (y1 + 0.06) if z < 0 else (y2 + 0.06), yt, s=0.19, mat="lbeam@poteau", capsize=0.06)
    for sx in (-1, 1):
        m.box(body, "sabliere", (sx * 0.74 - 0.11, yt, -1.74), (sx * 0.74 + 0.11, yt + 0.2, 1.2), "dbeam@toit")
    for z in (-1.62, -0.44, 0.28, 1.0):
        x0 = -1.3 if z == -1.62 else -0.98
        m.box(body, "chevron", (x0, yt + 0.2, z - 0.11), (0.98, yt + 0.4, z + 0.11), "dbeam@toit")
    m.box(body, "chevron_m", (-0.98, yt + 0.2, -1.14), (0.98, yt + 0.4, -0.92), "dbeam@toit")
    m.box(body, "toit", (-0.9, yt + 0.4, -1.78), (0.9, yt + 0.48, 1.24), "dplanks@toit")
    m.box(body, "faitage", (-0.12, yt + 0.48, -1.8), (0.12, yt + 0.62, 1.26), "dbeam@toit")
    for x in (-0.52, 0.52):
        m.box(body, "latte", (x - 0.08, yt + 0.48, -1.74), (x + 0.08, yt + 0.56, 1.2), "dbeam@toit")
    # jambes de force des sablieres en porte-a-faux
    for sx in (-1, 1):
        m.beam(body, "jambe", (sx * 0.72, yt - 0.44, -0.46), (sx * 0.72, yt + 0.02, -1.05), 0.1, 0.1, "dbeam@toit")
    for sx in (-1, 1):
        for z in (-1.62, 1.0):
            m.box(body, "equerre", (sx * 0.74 - 0.14, yt - 0.04, z - 0.13),
                  (sx * 0.74 + 0.14, yt + 0.24, z + 0.13), "ironriv")
        for z in (-0.44, 0.28):
            m.box(body, "equerre", (sx * 0.74 - 0.13, yt + 0.03, z - 0.13), (sx * 0.74 + 0.13, yt + 0.16,
                                                                             z + 0.13), "ironriv")
    for (x, z) in ((-1.3, -1.62), (0.98, -1.62), (-0.98, 1.0), (0.98, 1.0), (-0.98, -0.44), (0.98, -0.44),
                   (-0.98, 0.28), (0.98, 0.28), (-0.98, -1.03), (0.98, -1.03)):
        sx = 1 if x > 0 else -1
        m.box(body, "embout", (x - 0.07 * (sx < 0), yt + 0.17, z - 0.13),
              (x + 0.07 * (sx > 0), yt + 0.43, z + 0.13), "iron" if abs(z) < 0.5 or abs(z + 1.03) < 0.1 else "gold")
    for sx in (-1, 1):                      # bouts des sablieres coiffes de fer
        for z in (-1.74, 1.2):
            m.box(body, "embout_s", (sx * 0.74 - 0.165, yt - 0.02, z - 0.07 * (z < 0)),
                  (sx * 0.74 + 0.165, yt + 0.22, z + 0.07 * (z > 0)), "ironriv")
    # coin avant gauche dore (comme sur la photo) et volutes d'or sous les sablieres
    m.box(body, "coin_toit", (-1.4, yt + 0.36, -1.78), (-1.12, yt + 0.54, -1.46), "gold")
    for sx in (-1, 1):
        for z in (-0.44, 1.0):
            for dz in (-1, 1):
                if z == 1.0 and dz > 0:
                    continue
                m.beam(body, "volute", (sx * 0.72, yt - 0.2, z + dz * 0.1), (sx * 0.72, yt, z + dz * 0.3),
                       0.05, 0.05, "gold")
    # lanterne pendue au bout du chevron avant gauche (toit en porte-a-faux). 1.54.1 : elle se balance (swing_0) ; son
    # crochet recule de 0,01 bloc vers l'exterieur pour que le chapeau passe a cote de l'equerre dans tout le cone de 25 deg.
    # 1.54.11 : monte avec le toit (yt), smoke_0 aussi
    lb, top = L.lantern(m, body, 0, (-1.28, yt + 0.2, -1.62), w=0.38, gh=0.525, drop=0.12, swing=0)
    m.marker("smoke_0", top + [0, 0.12, 0], body)

    # -------------------------------------------------- garde-boue de fer au-dessus des roues
    for sx in (-1, 1):
        for (dz, ang) in ((-0.5, 38), (-0.2, 12), (0.2, -12), (0.5, -38)):
            a = np.radians(ang)
            yy = R + (R + 0.22) * np.cos(np.radians(abs(ang)))
            zz = AXZ + (R + 0.22) * np.sin(np.radians(-ang))
            m.cbox(body, "garde_boue", (sx * WX, yy, zz), (0.3, 0.06, 0.3), {"all": "iron", "up": "ironriv"},
                   rot=(ang, 0, 0))

    # -------------------------------------------------- roues
    for sx, nm in ((-1, "wheel_l"), (1, "wheel_r")):
        L.wheel(m, root, nm, (sx * WX, R, AXZ), R, width=0.22, n_rim=12, spokes=8, rim_h=0.15, hub_s=0.32, side=sx,
                spoke_w=0.08, mat_hub="iron", mat_plate="iron")

    # -------------------------------------------------- brancards (suivent le cheval) et leur bequille
    zv = -1.25                                        # volee sous l'avant, pivot sur la cheville
    m.box(body, "cheville", (-0.04, 0.42, zv - 0.04), (0.04, FL - 0.08, zv + 0.04), "iron")
    shaft = m.bone("shaft", body, (0, 0.36, zv))
    m.box(shaft, "volee", (-0.58, 0.3, zv - 0.06), (0.58, 0.42, zv + 0.06), "beam")
    tipz = HITCH[2] - 0.7
    for sx in (-1, 1):
        # 1.53 : coudes juste devant la volee puis evases, les sabots et jarrets du cheval 1.52 (jambes ecartees)
        # passent entre les brancards ; la volee reste etroite et ne balaie pas la jupe en virage
        a = np.array([sx * 0.5, 0.34, zv])
        k = np.array([sx * 0.76, 0.35, zv - 0.27])
        b = np.array([sx * 1.0, 0.86, tipz])
        m.beam(shaft, "brancard", a, k + (k - a) * 0.12, 0.14, 0.15, "lbeam")
        at = L.bent_beam(m, shaft, "brancard", k, b, (0, 0.12, 0), 0.14, 0.15, "lbeam")   # 1.53 : plus epais
        lo, hi = sorted((sx * 0.58, sx * 0.62))
        m.box(shaft, "embout_volee", (lo, 0.28, zv - 0.08), (hi, 0.44, zv + 0.08), "gold")
        m.box(shaft, "bout", (b[0] - 0.075, b[1] - 0.075, b[2] - 0.09), (b[0] + 0.075, b[1] + 0.075, b[2] + 0.03),
              "gold")
        m.box(shaft, "bequille", (b[0] - 0.05, 0.08, b[2] + 0.05), (b[0] + 0.05, b[1] - 0.06, b[2] + 0.15), "beam")
        m.box(shaft, "pied", (b[0] - 0.08, 0.0, b[2] + 0.02), (b[0] + 0.08, 0.08, b[2] + 0.18), "dbeam")
        m.box(shaft, "frette", (b[0] - 0.07, 0.48, b[2] + 0.03), (b[0] + 0.07, 0.54, b[2] + 0.17), "iron")
        m.box(shaft, "frette", (b[0] - 0.07, 0.16, b[2] + 0.03), (b[0] + 0.07, 0.22, b[2] + 0.17), "iron")
        for t in (0.3, 0.62):                       # 1.53 : bagues dorees sur les brancards
            p = at(t)
            m.box(shaft, "bague_br", (p[0] - 0.09, p[1] - 0.09, p[2] - 0.035), (p[0] + 0.09, p[1] + 0.09, p[2] + 0.035),
                  "gold")
    m.box(shaft, "palonnier", (-0.6, 0.31, -1.46), (0.6, 0.42, -1.36), "beam")     # derriere les sabots au pas
    m.marker("hitch_0", HITCH, root)

    # -------------------------------------------------- places
    m.marker("seat_0", (-0.34, bench_y + 0.03, 0.26), body)
    m.marker("seat_1", (0.34, bench_y + 0.03, 0.26), body)
    L.round_posts(m, ('coin',))                         # 1.50.3 : montants d'angle en quart de rond
    L.bevel_long(m, ("galon_av", "galon_fl", "galon_d", "galon_ar"))
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.2, 2.7],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 3.0, "course": 8.0, "acceleration": 3.2, "virage": 5.0, "recul": 1.6},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 7.0, "hauteur": 2.6},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_medium_loop", "cri": "medievalships:vehicle.wood.creak_small",
             "souffle": "medievalships:vehicle.caravan.harness_jingle", "meca": "medievalships:vehicle.wood.wheel_creak"},
    "attelage": {"animal": "cheval_mecanique", "nombre": 1, "positions": [list(HITCH)]},
}

REQUIRED = ["root", "body", "seat_0", "seat_1", "wheel_l", "wheel_r", "shaft", "hitch_0", "lantern_0", "glow_0",
            "smoke_0"]


def cams():
    t = (0.0, 1.25, -0.6)
    return {
        "ref": L.cam_eye(68, 8.4, 1.75, 2.5, center=(0.3, -0.5), fov=42),    # 1.53 : angle de la photo
        "views": [
            ("Profil gauche", L.cam(90, 4, 11, t, fov=30)),
            ("Face avant", L.cam(0, 8, 11, t, fov=30)),
            ("Arrière", L.cam(180, 10, 9, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 10, t, fov=30)),
            ("Dessus", L.cam(90, 80, 11, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(55, 18, 9.5, (0, 1.2, -0.6), fov=32)
    return [
        ("Roues tournées, lanterne ±25°", {"wheel_l": (40, 0, 0), "wheel_r": (40, 0, 0), "lantern_0": (25, 0, 20)}, c),
        ("Brancards ±12° (virage)", {"shaft": (0, 12, 0), "lantern_0": (-25, 0, -20)}, c),
        ("Caisse : tangage 5° / roulis 2,5°", {"body": (5, 0, 2.5), "shaft": (0, -12, 0)}, c),
    ]


def checks():
    """Poses extremes que le socle peut jouer : rien ne doit traverser."""
    out = []
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("brancards lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    # deux roues : la caisse bascule sur l'essieu (tangage) mais ne roule guere entre les grandes roues
    for rx, rz in ((5, 2.5), (-5, -2.5), (5, -2.5), (-5, 2.5)):
        out.append(("caisse %+g / %+g" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu", "bride_e"]))
    # 1.54.1 : la lanterne dans tout son cone de 25 deg ; son anneau tourne sur le crochet, sous le chevron et son embout
    out += L.swing_checks(["swing_0"], ignore=["chevron", "embout"])
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "11_charrette_voyage.png", REQUIRED, ["wheel_l", "wheel_r"], poses(),
                       checks=checks())


if __name__ == "__main__":
    main()
