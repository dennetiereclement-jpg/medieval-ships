"""bataille_munition_fleche (1.41.0, groupe G) : grande fleche de baliste PORTEE dans les bras / posee au sol.

Le carreau de l'os `carreau` de la baliste (meme fonction batlib_g.bolt, memes cotes : 1.36 de long, fut 0.09, fer de
0.40 en feuille de laurier, douille octogonale, encoche fourchue, empennage rouge et creme), SEUL, sans sol ni
herbe, CENTRE et HORIZONTAL le long de +z : la pointe vers +z, l'encoche vers -z, le milieu de son etendue a
l'origine (0, 0, 0). Fichiers : modele + copie blockbench/, descripteur minimal bataille/bataille_munition_fleche.json
(modele, texture bataille_g_rouge, etendue reelle centree, aucun collider) ; pas d'icone.
Construit, resolu et audite au-dessus du sol (axe a y = 0.3), puis ecrit DEPLACE (centre de l'etendue a l'origine).
    python3 tools/bataille/generate_bataille_munition_fleche.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402
import generate_bataille_baliste as gb  # noqa: E402
from generate_bataille_munition_boulet import shifted, write  # noqa: E402

NAME = "bataille_munition_fleche"
L = gb.BOLT_H - gb.BOLT_T       # longueur du carreau de la baliste
LIFT = 0.3


def build():
    m = bg.Model(NAME)
    bg.bolt(m, m.root, "carreau", (0.0, LIFT, -L / 2), (0.0, LIFT, L / 2), shaft=0.09, head_len=0.4)
    return m


def main():
    m = build()
    m.resolve(verbose=False)
    bg.fix_holes(m)
    up = m.to_json(m.atlas.save()["rouge"])
    rep = bg.audit(up, bg.atlas().arr, (), verbose=True, max_cubes=120, variants=bg.PLAIN)
    pts = np.vstack([f["corners"] for f in bg.DA.faces_of(up)])
    c = (pts.min(0) + pts.max(0)) / 2
    model = shifted(up, (-round(float(c[0]), 4), -round(float(c[1]), 4), -round(float(c[2]), 4)))
    ext = write(model, bg, "g", NAME)
    lo, hi = np.array(ext[:3]), np.array(ext[3:])
    print("%s: %d cubes, etendue %s (longueur z %.3f)" % (NAME, len(model["elements"]), ext, hi[2] - lo[2]))
    if np.abs(lo + hi).max() > 0.01 or hi[2] - lo[2] < L:
        print("  DEFAUT : carreau non centre / pas le long de z")
        rep["defects"] += 1
    bg.board(up, NAME, bg.PLAIN, yaw=-60, pitch=24, label="audit: %d defaut(s), %d cubes (rendu remonte de 0.30)" % (
        rep["defects"], rep["cubes"]))
    return model, rep


if __name__ == "__main__":
    main()
