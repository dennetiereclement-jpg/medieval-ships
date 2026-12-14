"""Chariot à voile (#20, équipe V2, 1.50.0) : coque de barque sur roues, mât, vergue et voile au lion, manivelle d'appoint.

    python3 tools/montures/V2/chariot_voile.py

Image de référence : case 20 de la planche des véhicules. Avant vers -Z, gauche vers -X.
Coque de bois brun en bordages qui se resserrent vers la quille, liston doré, plat-bord de bois clair débordant, bouts de poutres
à la proue ; deux petites roues directrices à l'avant (steer_*), deux grandes roues à bandage de fer à l'arrière ;
mât (mast) au milieu, vergue (boom, en lacet vers le vent) et grande voile carrée crème au bas effrangé, en trois
laizes bombées (sail) : l'écu au lion est peint au milieu de la voile, qui sert à la propulsion ; gaillard arrière avec la manivelle du moteur d'appoint
(gear_x_1 et le grand engrenage gear_x_0 contre la roue arrière gauche), deux bittes de laiton, un levier et une
lanterne sur pied (lantern_0, verre glow_0). Deux places sur le banc derrière le mât.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2lib as V  # noqa: E402

ID = "chariot_voile"
# 1.54 (V2j) : gains de teinte par zone {zone: (luma, saturation)}, la moitié de l'écart mesuré entre la photo et le
# jeu par tools/montures/teinte_jeu.py (cap moyen) quand il dépasse 20 %. Mesuré : luma du corps (voile comprise)
# 1,22, saturation du métal 1,42.
# 1.54 (V2k) : vérifié sur les captures en jeu 1.54.2 et 1.54.7 (teinte_jeu.py --capture). En jeu, la voile est tournée
# vers le vent : elle n'est pas mesurable, seule la caisse l'est. Luma de la caisse 1,09 -> 0,99 au cap des captures,
# 1,00 -> 0,91 au cap moyen ; saturation du métal 1,35 -> 1,08. Tout est sous 15 % : inchangé.
GAINS_JEU = {"corps": (1.11, 1.0), "metal": (1.0, 1.21)}
# 1.54 (V2l) : revue V1j : mât presque noir en jeu (luma 38–51 contre 56–78 sur la photo), toile grise (sat 0,23
# contre 0,38) : luma ×1,4 sur le bois du mât, de la vergue et de la contrefiche ; sat ×1,6 sur la toile, avant ses
# décors (l'écu au lion reste), luma inchangée.
TEINTES = [(("mat", "vergue", "contrefiche"), ("beam_d", "wood_d", "beam"), (1.4, 1.0)),
           (("laize", "ecu"), ("canvas",), (1.0, 1.6))]
SAIL_TOP = 66.0
SAIL_BOT = 33.0  # 1.51 (V2, passe 2) : bas de la voile (1.53, V2b : effrangé dessous, voir FRANGE)
SZ = -3.4       # la vergue et la voile pendent devant le mât (Z de la toile)
BULGE = 7.0     # la voile se gonfle vers l'avant (rotation X des laizes, degrés)
SWEEP = 12.0    # les laizes des côtés reculent vers les bords (rotation Y, degrés)
FLARE = 1.5     # et s'évasent vers le bas (rotation Z, degrés)
# 1.51 (V2) : laizes des côtés moins reculées et presque pas évasées, jointes à celle du milieu : une seule toile
# gonflée comme sur la case 20, sans jour entre les laizes
# 1.53 (V2b) : longueur des bouts de toile effrangés sous le bas de chaque laize (px, de gauche à droite)
FRANGE = {"g": (1.8, 0.6, 2.4, 1.2, 2.8, 0.8), "mil": (1.4, 2.6, 0.8, 2.2, 1.0), "d": (2.2, 1.0, 2.8, 0.6, 1.6, 2.4)}

# 1.54 (V2f) : la lanterne du gaillard (lantern_0, sur son pied) était de 1,95 px dans le carter de la manivelle, au
# repos. Lanterne de 6,6 à 5,4 px de côté, centre de (-9,5 ; 31,75) à (-10,1 ; 32,6) (même coin extérieur gauche),
# arrière du carter de z = 30 à 28,4 : 0,5 px de jour avec la roue de la manivelle, rien d'autre à moins de 0,6 px.
# Elle reste un os lantern_ (pas de pendule swing_) : au bout du cône de 25° elle entrerait dans le carter et la
# manivelle (2,1 px). Centre, côté ; fond du carter
LX, LZ, LS = -10.1, 32.6, 5.4
CART_Z1 = 28.4
# 1.54 (V2h) : recouvrement des deux moitiés de l'écu peint sur la voile, de part et d'autre de la pliure (px)
ECU_RECOUV = 0.1


def frange(drops):
    return tuple(SAIL_BOT - d for d in drops)


def chaine(rot, origin, belly, y_bot):
    """Panneaux d'une laize gonflée : pour chacun, la rotation, le pivot, le décalage à appliquer à la boîte, la
    charnière (y, z) dans le repère de la laize et la hauteur (1.50.2, 1.50.3)."""
    O = np.array(origin, float)
    R = V._rotm(rot)
    L = (SAIL_TOP - y_bot) / len(belly)
    hy, hz = SAIL_TOP, SZ
    out = []
    for e in belly:
        H = np.array([O[0], hy, hz])
        Ok = O + R @ (H - O)
        out.append(dict(rot=(rot[0] + e, rot[1], rot[2]), origin=tuple(Ok), t=Ok - H, hy=hy, hz=hz, L=L))
        hy, hz = hy - L * math.cos(math.radians(e)), hz - L * math.sin(math.radians(e))
    return out


def laize(g, name, x0, x1, y_bot, rot, origin, tabs, belly=(0.0,)):
    """Une laize de voile gonflée en panneaux (belly : angles X ajoutés, du haut vers le bas) et ses languettes
    déchirées du bas, qui suivent le dernier panneau. Renvoie la chaîne des panneaux."""
    ch = chaine(rot, origin, belly, y_bot)
    for k, c in enumerate(ch):
        t, hy, hz, L = c["t"], c["hy"], c["hz"], c["L"]
        nm = name if len(ch) == 1 else "%s_%d" % (name, k)
        # 1.53 (V2e) : un panneau sur deux déborde de 0,03 px sur les côtés (flancs confondus aux charnières)
        dx = 0.03 * (k % 2)
        g.box(nm, (x0 - dx + t[0], hy - L - 0.2 + t[1], hz - 0.3 + 0.02 * k + t[2]),
              (x1 + dx + t[0], hy + 0.1 + t[1], hz + 0.3 - 0.02 * k + t[2]), "canvas", rot=c["rot"], origin=c["origin"], seed=k % 2)
    c = ch[-1]
    t, y_end, zc = c["t"], c["hy"] - c["L"], c["hz"]
    if not tabs:
        # 1.51 (V2, passe 2) : bord net : un ourlet un peu plus épais au bas de la laize, sans languettes déchirées
        g.box("%s_ourlet" % name, (x0 + t[0] - 0.05, y_end - 0.4 + t[1], zc - 0.45 + t[2]),
              (x1 + t[0] + 0.05, y_end + 1.0 + t[1], zc + 0.45 + t[2]), "canvas", rot=c["rot"], origin=c["origin"], seed=0)
        return ch
    n = len(tabs)
    w = (x1 - x0) / n
    for k, yb in enumerate(tabs):
        if yb >= y_bot:
            continue  # (1.53, V2b) : pas de languette ici, un cran dans le bord
        yb2 = y_end - (y_bot - yb)
        # 1.53 (V2e) : franges de 0,66 px d'épaisseur (0,6 : à 0,02 px des faces du dernier panneau)
        g.box("%s_bas_%d" % (name, k), (x0 + k * w + t[0], yb2 + t[1], zc - 0.33 + t[2]),
              (x0 + (k + 1) * w + t[0], y_end + t[1], zc + 0.33 + t[2]), "canvas", rot=c["rot"], origin=c["origin"], seed=k % 2)
    return ch


def build():
    m = V.Model(ID, tex=512, density=2.0)
    m.gains_jeu = GAINS_JEU  # 1.54 (V2j)
    m.teintes = TEINTES  # 1.54 (V2l)
    root = m.root
    body = root.group("body", (0, 12, 0))

    # ------------------------------------------------------------ coque : bordages bruns qui se resserrent
    # 1.50.1 (équipe V2) : proue large et ronde comme sur la case. Les bordages s'arrêtent sur un quart d'ellipse (vu de
    # flanc) et la proue est fermée par des planches transversales inclinées qui suivent cette courbe, de toute la
    # largeur de la coque à leur hauteur ; pas d'étrave saillante.
    ZC, YC, AZ, BY = -16.0, 20.0, 17.0, 13.5

    def courbe_z(y):
        """Abscisse Z de la proue (quart d'ellipse) à la hauteur y."""
        return ZC - AZ * math.sqrt(max(0.0, 1.0 - ((YC - y) / BY) ** 2))

    # 1.50.3 : flancs galbés : chaque rang de bordage est une planche inclinée (8°, 18°, 30°, puis 45° pour la quille),
    # de plus en plus rentrée vers le bas, posée sur un noyau plus étroit
    RANGS = (("bordage_0", 15.0, 20.0, 13.5, 35.0, {"*": "wood_h", "up": "wood_v"}, 8.0),
             ("bordage_1", 11.5, 15.0, 12.0, 34.0, "wood_h", 18.0),
             ("bordage_2", 8.5, 11.5, 10.0, 32.0, "wood_h", 30.0),
             ("quille", 6.5, 8.5, 7.0, 29.0, "wood_d", 45.0))

    def demi_largeur(y):
        for _, y0, y1, hw, _, _, tilt in RANGS:
            if y >= y0 - 1e-6:
                return hw - (y1 - min(y, y1)) * math.tan(math.radians(tilt))
        return 5.0

    for k, (nm, y0, y1, hw, zb, mat, tilt) in enumerate(RANGS):
        ta = math.tan(math.radians(tilt))
        hc = max(3.0, hw - (y1 - y0) * ta - 0.1)
        z0 = courbe_z(y0) - 0.3
        body.box(nm, (-hc, y0, z0), (hc, y1, zb), mat)
        hp = (y1 - y0) / math.cos(math.radians(tilt))
        pm = "wood_d" if nm == "quille" else {"*": "wood_h", "up": "wood_v"}
        for sx in (-1, 1):
            xa, xb = (-hw, -hw + 1.4) if sx < 0 else (hw - 1.4, hw)
            # 1.53 (V2e) : retrait de 0,05 px dès le premier rang (bouts confondus avec ceux du noyau)
            body.box(nm + "_flanc", (xa, y1 - hp, z0 + 0.05 * (k + 1)), (xb, y1, zb - 0.05 * (k + 1)), pm, rot=(0, 0, -sx * tilt),
                     origin=(sx * hw, y1, 0.5 * (z0 + zb)), seed=k % 2)
    pas = 15.0
    for k in range(6):
        fa, fb = math.radians(pas * k), math.radians(pas * (k + 1))
        za, ya = ZC - AZ * math.cos(fa), YC - BY * math.sin(fa)
        zb_, yb = ZC - AZ * math.cos(fb), YC - BY * math.sin(fb)
        corde = math.hypot(za - zb_, ya - yb)
        theta = math.degrees(math.atan2(ya - yb, zb_ - za))
        # 1.53 (V2e) : le premier morceau 0,06 px plus étroit : ses flancs étaient à 0,012 px de ceux du noyau du
        # premier rang (12,709 contre 12,697 : scintillement à la proue)
        hw = demi_largeur(min(ya, yb)) - 0.3 - (0.06 if k == 0 else 0.0)
        body.box("proue_%d" % k, (-hw, yb, zb_ - corde - 0.5), (hw, yb + 2.6, zb_ + 0.5),
                 {"*": "wood_h", "down": "wood_h", "up": "wood_d"}, rot=(theta, 0, 0), origin=(0, yb, zb_), seed=k % 2)
    body.box("tableau", (-12.6, 15.4, 35.0), (12.6, 19.8, 36.6), {"*": "wood", "south": "wood_h+bands_gold"})
    body.box("tableau_bas", (-10.6, 12.0, 34.8), (10.6, 15.4, 36.4), {"*": "wood", "south": "wood_h"})
    # 1.51 (V2, passe 2) : liston doré en saillie le long des flancs (case 20), interrompu au passage des grandes roues
    # arrière (leur jante frôle le flanc : au roulis elle aurait traversé le liston)
    for sx in (-1, 1):
        x0, x1 = (-14.0, -12.9) if sx < 0 else (12.9, 14.0)
        V.rounded_bar(body, "liston", (x0, 16.4, -29.0), (x1, 18.2, 15.0), 0.4, "gold", axis="z")
        V.rounded_bar(body, "liston_ar", (x0, 16.4, 31.0), (x1, 18.2, 34.4), 0.4, "gold", axis="z")
    # 1.51 (V2, passe 2) : ventre plus profond entre les roues et sous l'arrière : deux rangs de bordages de plus,
    # de z = -12 jusqu'au tableau (les petites roues avant, qui braquent, restent libres devant), relevés vers la proue
    # par deux planches inclinées
    for k, (nm, y0, y1, hw, tilt) in enumerate((("ventre_0", 4.8, 7.0, 10.6, 30.0), ("ventre_1", 3.2, 4.8, 8.2, 44.0))):
        ta = math.tan(math.radians(tilt))
        hc = max(3.0, hw - (y1 - y0) * ta - 0.1)
        body.box(nm, (-hc, y0, -11.0 - 1.6 * k), (hc, y1, 33.0 - 2.0 * k), "wood_d" if k else "wood_h")
        hp = (y1 - y0) / math.cos(math.radians(tilt))
        for sx in (-1, 1):
            xa, xb = (-hw, -hw + 1.3) if sx < 0 else (hw - 1.3, hw)
            # 1.53 (V2e) : bouts en retrait de 0,05 px (confondus avec ceux du noyau)
            body.box(nm + "_flanc", (xa, y1 - hp, -11.0 - 1.6 * k + 0.05), (xb, y1, 33.0 - 2.0 * k - 0.05), "wood_d" if k else "wood_h",
                     rot=(0, 0, -sx * tilt), origin=(sx * hw, y1, 11.0), seed=k % 2)
        body.box(nm + "_proue", (-hc - 0.6, y0, -16.4 + 1.6 * k), (hc + 0.6, y1, -10.6 - 1.6 * k), "wood_d",
                 rot=(-32.0 - 8 * k, 0, 0), origin=(0, y1, -10.8 - 1.6 * k))

    # ------------------------------------------------------------ plat-bord de bois clair, débordant, poutres de proue
    for sx in (-1, 1):
        x0, x1 = (-16.0, -12.5) if sx < 0 else (12.5, 16.0)
        V.rounded_bar(body, "plat_bord", (x0, 20.0, -33.0), (x1, 24.0, 37.5), 0.9, {"*": "beam_l", "up": "wood_lh"},
                      edge="beam_l", axis="z")
        body.box("cheville", (x0 - 0.3 if sx < 0 else x1 - 0.7, 21.6, -26.0), (x0 + 0.7 if sx < 0 else x1 + 0.3, 22.6, -25.0),
                 "iron_plain")
        body.box("cheville_ar", (x0 - 0.3 if sx < 0 else x1 - 0.7, 21.6, 30.0), (x0 + 0.7 if sx < 0 else x1 + 0.3, 22.6, 31.0),
                 "iron_plain")
    body.box("plat_bord_av", (-12.5, 20.0, -33.0), (12.5, 23.6, -29.5), "beam_l")
    body.box("poutre_proue", (-18.5, 21.0, -36.5), (18.5, 24.6, -33.0), {"*": "beam_l", "up": "wood_lh"})
    for sx in (-1, 1):
        body.box("poutre_bout", (sx * 10.0 - 2.0, 20.4, -40.0), (sx * 10.0 + 2.0, 24.0, -36.5), "beam_l")
        body.box("poutre_cheville", (sx * 17.0 - 0.5, 24.6, -35.3), (sx * 17.0 + 0.5, 25.2, -34.3), "iron_plain")
    body.box("plat_bord_ar", (-12.5, 20.0, 34.0), (12.5, 24.0, 37.5), "beam_l")

    # ------------------------------------------------------------ cockpit : plancher, banc, tonnelet à la proue
    V.crate(body, "banc", (-12.4, 20.0, 9.0), (12.4, 22.5, 15.0), {"*": "wood", "up": "wood_lh"}, b=0.7, edge="wood")
    body.box("tonnelet", (-7.0, 20.0, -27.0), (-1.0, 25.0, -21.0), {"*": "wood_d+bands", "up": "wood_d"})
    body.box("rouleau", (1.0, 20.0, -27.5), (8.0, 22.6, -24.5), "rope")

    # ------------------------------------------------------------ gaillard arrière et manivelle
    V.crate(body, "gaillard", (-12.4, 20.0, 18.0), (12.4, 27.0, 34.0), {"*": "wood", "north": "wood_h+border"}, b=0.9,
            top=False, edge="wood_d")
    body.box("gaillard_dessus", (-12.5, 27.0, 17.5), (12.5, 28.0, 34.0), "wood_lh")
    body.box("carter", (-8.0, 28.0, 21.0), (4.0, 33.0, CART_Z1),
             {"*": "wood_r", "west": "wood_r+crate", "north": "wood_r+crate", "up": "wood_r"})
    body.box("carter_bord", (-8.4, 32.4, 20.6), (4.4, 33.6, CART_Z1 + 0.4), "brass")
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
    body.box("lanterne_pied", (LX - 2.5, 28.0, LZ - 2.25), (LX + 2.5, 29.6, LZ + 2.25), "brass")
    V.lantern(body, "0", (LX, 41.6, LZ), size=LS, height=10.0, frame="iron", cap="brass", hang=1.4, glow="0")
    # 1.53 (V2e) : tige de 1,1 px (1,2 : les flancs de l'anneau de la lanterne)
    body.box("lanterne_tige", (LX - 0.55, 39.2, LZ - 0.55), (LX + 0.55, 41.6, LZ + 0.55), "iron")
    # 1.54 (V2f) : le bouton suit la taille de la lanterne (3,8 px pour 6,6)
    b = 1.9 * LS / 6.6
    body.box("lanterne_bouton", (LX - b, 41.6, LZ - b), (LX + b, 44.4, LZ + b), {"*": "brass", "up": "gold"})

    # ------------------------------------------------------------ mât, vergue (boom) et voile (sail)
    mast = body.group("mast", (0, 20.0, 0))
    mast.box("emplanture", (-3.2, 20.0, -3.2), (3.2, 22.6, 3.2), "brass")
    mast.box("mat", (-1.75, 22.6, -1.75), (1.75, 70.0, 1.75), "beam_d")
    mast.box("mat_bague", (-2.2, 40.0, -2.2), (2.2, 41.4, 2.2), "iron_plain")
    mast.box("mat_tete", (-2.4, 70.0, -2.4), (2.4, 74.0, 2.4), "beam_d")
    mast.box("contrefiche", (-1.2, 22.0, 2.0), (1.2, 24.4, 15.0), "beam", rot=(22, 0, 0), origin=(0, 23.0, 2.0))
    boom = mast.group("boom", (0, 67.5, 0))
    boom.box("vergue", (-26.5, 66.0, SZ - 1.3), (26.5, 69.0, SZ + 1.3), "beam_d")
    boom.box("racage", (-2.6, 66.4, SZ + 1.3), (2.6, 68.6, 2.6), "rope")
    for sx in (-1, 1):
        boom.box("vergue_bout", (sx * 26.5 - 0.8 if sx > 0 else -27.5, 65.6, SZ - 1.7), (27.5 if sx > 0 else -25.7, 69.4, SZ + 1.7),
                 "wood_d")
    for k, x in enumerate((-17.0, -6.0, 6.0, 17.0)):
        boom.box("collier_%d" % k, (x - 0.8, 65.6, SZ - 1.7), (x + 0.8, 69.4, SZ + 1.7), "steel_plain")
    sail = boom.group("sail", (0, SAIL_TOP, SZ))
    # 1.50.3 : la laize du milieu est gonflée elle aussi, en deux panneaux à faible angle ; l'écu (rouge bordé d'or,
    # lion d'or) est peint à cheval sur les deux, moitié haute et moitié basse
    # 1.51 (V2, passe 2) : grande voile carrée crème au bord net (case 20) : plus large (±25 px) et plus haute (jusqu'à
    # y = 33), sans languettes déchirées ; l'écu au lion, plus grand, reste peint au milieu
    # 1.53 (V2b) : la photo en gros plan montre un bas de voile usé, effrangé en crans inégaux (sans longues
    # languettes) : chaque laize se termine par des bouts de toile de 0,6 à 2,8 px de long (FRANGE, en px sous le bas)
    ch = laize(sail, "laize_mil", -7.4, 7.4, SAIL_BOT, (BULGE, 0, 0), (0, SAIL_TOP, SZ), frange(FRANGE["mil"]),
               belly=(3.0, -3.0))
    yj = SAIL_TOP - ch[0]["L"]
    EH = 13.0
    # 1.54 (V2h) : en jeu (captures 1.54.2, profil et trois-quarts), un trait crème pointillé barrait l'écu à
    # mi-hauteur. Les deux moitiés s'arrêtaient pile à la pliure, à 6° l'une de l'autre : devant, côté bombé, elles
    # s'écartaient de 0,1 px : on voyait le dessus de la moitié basse (crème, en pleine lumière) et, sous un angle
    # rasant, le fond au travers. Chaque moitié dépasse maintenant la pliure de ECU_RECOUV, comme les panneaux des
    # laizes, et la basse est 0,03 px plus large de chaque côté (flancs non confondus là où elles se recouvrent). Le dos
    # de l'écu, côté creux de la pliure, n'a pas de jour : inchangé
    for k, (ya, yb, part) in enumerate(((yj, yj + EH, "h"), (yj - EH, yj, "b"))):
        c = ch[k]
        t, hz = c["t"], c["hz"]
        ex, ra, rb = 9.4 + 0.03 * k, ECU_RECOUV * (k == 0), ECU_RECOUV * (k == 1)
        sail.box("ecu_%d" % k, (-ex + t[0], ya - ra + t[1], hz - 0.95 + t[2]),
                 (ex + t[0], yb + rb + t[1], hz - 0.35 + t[2]),
                 {"*": "canvas", "north": "canvas+lion_voile_" + part, "south": "canvas"}, rot=c["rot"], origin=c["origin"])
        sail.box("ecu_dos_%d" % k, (-7.3 + t[0], ya + t[1], hz + 0.35 + t[2]), (7.3 + t[0], yb + t[1], hz + 0.95 + t[2]),
                 {"*": "canvas", "south": "canvas+lion_voile_" + part, "north": "canvas"}, rot=c["rot"], origin=c["origin"])
    # 1.50.2 : laizes des côtés gonflées en trois panneaux (ventre vers l'avant), celle du milieu porte l'écu
    laize(sail, "laize_g", -25.0, -7.3, SAIL_BOT, (BULGE, SWEEP, -FLARE), (-7.4, SAIL_TOP, SZ), frange(FRANGE["g"]),
          belly=(7.0, 0.0, -9.0))
    laize(sail, "laize_d", 7.3, 25.0, SAIL_BOT, (BULGE, -SWEEP, FLARE), (7.4, SAIL_TOP, SZ), frange(FRANGE["d"]),
          belly=(7.0, 0.0, -9.0))

    # ------------------------------------------------------------ roues
    for sx, nm in ((-1, "fl"), (1, "fr")):
        cx = sx * 12.6
        st = root.group("steer_" + nm, (cx, 5.05, -20.0))
        # 1.53 (V2d) : petites roues de la photo : jante de bois épaisse à six crampons, moyeu d'or, chapeau de fer
        # et boulon (span = 5 - 0,6 x 1,6 : rayon lu par le jeu inchangé)
        V.wheel_lug(st, nm, (cx, 5.05, -20.0), 5.0, 2.8, 4.04, lugs=6, rim_th=1.9, recess=0.4, lug="wood", rim="wood_d",
                    n_spokes=6, spoke_w=0.9, spoke_t=0.8, hub_r=1.4, hub_x=0.5, cap="iron", cap_s=1.4, cap_x=0.8,
                    bolt="steel", bolt_s=0.8, bolt_x=1.1)
    # 1.53 (V2e) : 1,32 px de large (1,4 : les faces avant et arrière du chapeau des roues)
    root.box("essieu_av", (-11.0, 4.4, -20.66), (11.0, 5.8, -19.34), "iron")
    root.box("pivot_av", (-2.0, 5.8, -22.0), (2.0, 8.6, -18.0), "iron_plain")
    for sx, nm in ((-1, "bl"), (1, "br")):
        # 1.53 (V2d) : grandes roues de la photo : jante de fer épaisse à huit crampons, rayons d'or, grosse croix
        # d'or pleine sur le moyeu, chapeau de fer et boulon ; le moyeu ne dépasse pas plus qu'avant (le grand
        # engrenage de gauche y est monté) (span = 9,5 - 0,6 x 2,2 : rayon lu par le jeu inchangé)
        V.wheel_lug(root, nm, (sx * 15.5, 9.55, 23.0), 9.5, 3.6, 8.18, lugs=8, rim_th=2.8, recess=0.6, lug_x=0.2,
                    spoke_w=1.6, spoke_t=1.0, cross="gold", cross_l=11.4, cross_w=2.6, hub_r=2.4, hub_x=0.6, cap="iron",
                    cap_s=2.2, cap_x=0.9, bolt="steel", bolt_s=1.2, bolt_x=1.4)
    root.box("essieu_ar", (-13.4, 8.85, 22.3), (13.4, 10.25, 23.7), "iron")
    # 1.54 (V2l) : revue V1j : un grand losange d'or (7,8 px de disque, 41 % de la roue) qui cache la croix de rayons :
    # rayon 5,4 -> 4,2 px en plus du disque ×0,75 de v2lib (disque de 4,5 px, dents de 8,4 px) ; la croix (11,4 px)
    # dépasse tout autour
    V.gear_x(root, "0", (-18.2, 9.55, 23.0), 4.2, 1.4, mat="gold", teeth=8)
    # chaîne de transmission de la manivelle vers le grand engrenage
    # 1.53 (V2e) : flanc à -14,06 (en -14, celui de la jante de la grande roue : il scintillait quand elle tourne)
    body.box("transmission", (-15.0, 13.6, 24.2), (-14.06, 27.6, 25.2), "iron_plain", rot=(-8, 0, 0), origin=(-14.5, 20, 24.7))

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
    "voile": "carree",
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
