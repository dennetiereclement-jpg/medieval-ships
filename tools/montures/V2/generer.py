"""Génère les cinq véhicules de l'équipe V2 (1.50.0) : modèles .bbmodel, textures, fiches et icônes 32×32.

    python3 tools/montures/V2/generer.py [id ...]

Pour chaque id : models/entity/montures/<id>.bbmodel, textures/entity/montures/<id>.png,
data/medievalships/montures/<id>.json, puis l'icône textures/item/montures/<id>.png, rendue depuis le modèle
écrit sous l'angle de la case de référence (le même que les planches de comparaison).
Tout est déterministe : relancer le script redonne les mêmes fichiers.
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rendu as R  # noqa: E402
import v2lib as V  # noqa: E402
from planches import IDS, view_of  # noqa: E402


def icon(mid):
    mod = importlib.import_module(mid)
    model, tex = R.load(mid)
    # sans les brancards ni le timon : le véhicule seul, plus grand dans les 32 pixels
    q = R.mesh(model, getattr(mod, "POSE", {}), hide=("shaft",))
    im = R.icon(q, tex, view_of(mod), size=32)
    p = os.path.join(V.ASSETS, "textures", "item", "montures", mid + ".png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.save_png(im, p)
    return p


def main(ids):
    for mid in ids:
        mod = importlib.import_module(mid)
        res = mod.build().write(mod.FICHE)
        print("%-20s %4d cubes, %3d faces cachées retirées, atlas %d px de haut" % (mid, res["cubes"], res["culled"],
                                                                                    res["atlas"]))
        for a in res["audit"]:
            print("    audit :", a)
        print("    icône :", os.path.relpath(icon(mid), V.ROOT))


if __name__ == "__main__":
    main(sys.argv[1:] or IDS)
