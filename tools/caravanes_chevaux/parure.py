#!/usr/bin/env python3
"""La parure du cheval de caravane (1.47.0, équipe C) : plumet, guirlande de fleurs, grelots.

    python3 tools/caravanes_chevaux/parure.py

Écrit src/main/resources/assets/medievalships/models/entity/caravane_parure.bbmodel, posé sur le cheval par le même
mécanisme que les armures (docs/CARAVANES_CHEVAUX.md : repère brut, groupes de premier niveau nommés comme les os du
cheval, éléments absolus au repos), donc sur le cheval de secours comme sur le cheval externe.

Pièces = plans fins à une face (vue des deux côtés), une texture par pièce, que le jeu remplace par une texture
VANILLA lue à l'exécution (rien n'est copié dans le dépôt) :
  0 plumet (os Skull, deux plans croisés)            -> minecraft:textures/item/feather.png, teinté par la teinture
  1-3 fleurs de la guirlande (os MainNeck1, 2 côtés)  -> la texture de la fleur posée (minecraft:textures/block/<fleur>.png)
  4 grelots (os FrontLeft / FrontRight, au poitrail)  -> minecraft:textures/item/bell.png
Les noms des éléments commencent par « plumet », « fleur1 », « fleur2 », « fleur3 », « grelot » : le jeu dessine ceux
des pièces que le cheval porte. Les cotes sont nos choix de forme (hors de l'espace balayé par l'encolure et les
épaules, comme les armures) ; aucune géométrie du cheval externe n'est recopiée.
"""
import base64
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import squelette as sq  # noqa: E402

OUT = os.path.join(cl.ASSETS, "models/entity/caravane_parure.bbmodel")
TEXTURES = ["parure_plumet", "parure_fleur1", "parure_fleur2", "parure_fleur3", "parure_grelots"]

# encolure : a = le long du dessus de l'encolure (de la nuque vers le garrot), b = au-dessus du bord supérieur
NECK_O, NECK_A = cl.v3(-22.33, 40.45, 0.0), -30.0
NECK_R = cl.rz_axes(NECK_A)


class SpriteAtlas:
    """Chaque face prend tout le sprite 16 x 16 de sa texture (pas d'atlas)."""
    w = h = 16

    def region_uv(self, m, fw, fh, key):
        return (0, 0, 16, 16)


def plane(m, bone, name, center, size, normal, rotation, tex):
    """Plan fin (épaisseur nulle) centré en center (pose de repos, repère brut) ; normal 'x' ou 'z' ; une face
    texturée (l'opposée à null : vue des deux côtés)."""
    c = np.asarray(center, float)
    w, h = size
    if normal == "z":
        half = cl.v3(w / 2, h / 2, 0)
        mats = {"all": None, "north": "s"}
    else:
        half = cl.v3(0, h / 2, w / 2)
        mats = {"all": None, "west": "s"}
    el = m.cube(bone, name, c - half, c + half, mats, rotation=rotation, origin=c)
    for f in el["faces"].values():
        if f["texture"] is not None:
            f["texture"] = tex
    return el


def placeholder(kind):
    """Une silhouette 16 x 16 dessinée ici (aperçu Blockbench ; le jeu dessine la texture vanilla) en data URI."""
    a = np.zeros((16, 16, 4), np.uint8)
    if kind == "plumet":
        for i in range(14):
            x, y = 1 + i, 14 - i
            a[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = (235, 235, 240, 255)
        for i in range(4):
            a[14 - i, 1 + i] = (120, 90, 60, 255)
    elif kind == "grelots":
        a[4:13, 4:12] = (230, 180, 40, 255)
        a[2:4, 7:9] = (90, 70, 40, 255)
    else:
        a[6:16, 7:9] = (40, 140, 40, 255)
        a[2:8, 4:12] = {"fleur1": (220, 40, 40, 255), "fleur2": (240, 220, 40, 255), "fleur3": (60, 90, 230, 255)}[kind]
    buf = io.BytesIO()
    Image.fromarray(a, "RGBA").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def build():
    m = cl.Model("caravane_parure", SpriteAtlas(), "parure_plumet.png", "")
    m.rest = sq.rest_matrices()
    for bone in ("Skull", "MainNeck1", "FrontLeft", "FrontRight"):
        m.group(bone, sq.BY[bone][2])

    # plumet : planté derrière le haut du front, entre les oreilles, penché vers l'arrière ; la plume du sprite va du
    # coin bas gauche au coin haut droit : tournée de 45 degrés, elle se dresse
    base = cl.v3(-23.3, 39.9, 0.0)
    side = 4.6
    up = side * math.sqrt(2) / 2
    lean = math.radians(12)
    center = base + cl.v3(math.sin(lean) * up, math.cos(lean) * up, 0)
    plane(m, "Skull", "plumet_profil", center, (side, side), "z", (0, 0, -45 - 12), 0)
    plane(m, "Skull", "plumet_face", center, (side, side), "x", (-45, 0, -12), 0)

    # guirlande : trois fleurs le long de l'encolure, de chaque côté (à gauche contre l'encolure, à droite sur les crins)
    for k in range(3):
        a, b = 5.0 + 2.2 * k, (-2.0, -2.05, -1.7)[k]      # 1.48.0 : la dernière au-dessus du poitrail des bardes
        #                                                    (seconde passe : remontée de 0,4 au-dessus du poitrail de tissu)
        for suf, z in (("_g", -5.85), ("_d", 5.85)):        # 1.48.0 : hors des lames du crinet des bardes
            #                                                    1.49.2 (équipe C) : à gauche aussi, hors du couvre-crinière
            p = NECK_O + NECK_R @ cl.v3(a, b, 0)
            p[2] = z
            plane(m, "MainNeck1", "fleur%d%s" % (k + 1, suf), p, (3.0, 3.0), "z", (0, 0, NECK_A + 8 * (k - 1)), k + 1)

    # grelots : devant le bas de chaque épaule (deux plans croisés chacun). 1.49.2 (équipe C) : un par épaule, sur le
    # côté plein du poitrail des bardes (les antérieurs avancent sous y 25 à |z| < 6,4 ; le couvre-crinière balaie le
    # devant de la poitrine quand la tête baisse) ; |z| <= 8,05 : l'épaule s'écarte de près d'un pixel vers le caparaçon
    # (9,03) et ses pans dans les virages
    for bone, sg in (("FrontLeft", -1), ("FrontRight", 1)):
        for k, (z, dy) in enumerate(((7.25, 0.0),)):
            c = cl.v3(-16.2, 21.0 + dy, sg * z)
            suf = "%s%d" % ("_g" if sg < 0 else "_d", k)
            plane(m, bone, "grelot" + suf + "_face", c, (1.6, 1.6), "x", (0, 0, 0), 4)
            plane(m, bone, "grelot" + suf + "_profil", c, (1.6, 1.6), "z", (0, 0, 0), 4)

    j = m.to_json(embed=False)
    j["textures"] = [{
        "path": "", "name": n + ".png", "folder": "entity", "namespace": "medievalships", "id": str(i),
        "width": 16, "height": 16, "uv_width": 16, "uv_height": 16, "particle": False, "render_mode": "default",
        "render_sides": "auto", "visible": True, "internal": False, "saved": True,
        "uuid": m.uid("tex", n), "relative_path": "", "source": placeholder(n[len("parure_"):]),
    } for i, n in enumerate(TEXTURES)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(j, f, separators=(",", ":"))
    return m.count()


if __name__ == "__main__":
    print("caravane_parure : %d plans" % build())
