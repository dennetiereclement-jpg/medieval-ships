"""bataille_munition_boulet (1.41.0, groupe F) : boulet de trebuchet PORTE dans les bras / pose au sol.

Le boulet de l'os `projectile` du trebuchet (meme fonction batlib_f.stone_ball, meme diametre 0.86, memes textures :
sphere en voxels de 7 etages a empreinte octogonale, pierre plus sombre en bas, mousse en haut), SEUL, sans sol ni
herbe, CENTRE : son centre est a l'origine du modele (0, 0, 0) ; le rendu (bras du joueur, munition au sol) le place
et le tourne lui-meme. Fichiers : modele + copie blockbench/, descripteur minimal bataille/bataille_munition_boulet.json
(modele, texture bataille_f_rouge, etendue reelle centree, aucun collider) ; pas d'icone (ce n'est pas un objet pose).
Construit, resolu et audite au-dessus du sol (centre a y = 0.45 : le resolveur ne descend jamais sous y = 0), puis
ecrit DEPLACE pour que le centre du boulet soit a l'origine.
    python3 tools/bataille/generate_bataille_munition_boulet.py
"""
import copy
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

NAME = "bataille_munition_boulet"
D = 0.86                        # = BD du trebuchet (os projectile)
LIFT = D / 2 + 0.02             # hauteur du centre pendant la construction et l'audit


def build():
    m = bf.Model(NAME)
    # os tourne (comme le grand boulet) ; centre au-dessus du sol pendant la construction
    bf.stone_ball(m, m.root, "boulet", (0.0, LIFT, 0.0), D, R=bf.ry(17.0))
    return m


def shifted(model, d):
    """Copie du .bbmodel deplacee de d = (dx, dy, dz) blocs (elements, origines des os)."""
    out = copy.deepcopy(model)
    bb = (-16 * d[0], 16 * d[1], -16 * d[2])
    for e in out["elements"]:
        for k in ("from", "to", "origin"):
            e[k] = [round(e[k][i] + bb[i], 4) for i in range(3)]

    def walk(g):
        g["origin"] = [round(g["origin"][i] + bb[i], 4) for i in range(3)]
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c)
    for g in out["outliner"]:
        walk(g)
    return out


def write(model, group_lib, group, name):
    """Ecrit le modele, sa copie blockbench et le descripteur minimal ; renvoie l'etendue."""
    for p in (os.path.join(group_lib.ASSETS, "models/entity/%s.bbmodel" % name),
              os.path.join(group_lib.ROOT, "blockbench/%s.bbmodel" % name)):
        with open(p, "w") as f:
            json.dump(model, f, separators=(",", ":"))
    pts = np.vstack([f["corners"] for f in group_lib.DA.faces_of(model)])
    lo, hi = pts.min(0), pts.max(0)
    ext = [round(float(x), 3) for x in (*lo, *hi)]
    data = {"model": "models/entity/%s.bbmodel" % name,
            "texture": "textures/entity/bataille_%s_rouge.png" % group,
            "extent": ext, "colliders": [], "light": 0, "group": group}
    with open(os.path.join(group_lib.ASSETS, "bataille/%s.json" % name), "w") as f:
        json.dump(data, f, indent=1)
    return ext


def main():
    m = build()
    m.resolve(verbose=False)
    bf.fix_holes(m)
    up = m.to_json(m.atlas.save()["rouge"])
    rep = bf.audit(up, bf.atlas().arr, (), verbose=True, max_cubes=120, variants=bf.PLAIN)
    model = shifted(up, (0.0, -LIFT, 0.0))
    ext = write(model, bf, "f", NAME)
    c = (np.array(ext[:3]) + np.array(ext[3:])) / 2
    print("%s: %d cubes, etendue %s (centre %s)" % (NAME, len(model["elements"]), ext, np.round(c, 3)))
    if max(abs(float(x)) for x in c) > 0.02:
        print("  DEFAUT : boulet non centre")
        rep["defects"] += 1
    bf.board(up, NAME, bf.PLAIN, yaw=-28, pitch=20, label="audit: %d defaut(s), %d cubes (rendu remonte de %.2f)" % (
        rep["defects"], rep["cubes"], LIFT))
    return model, rep


if __name__ == "__main__":
    main()
