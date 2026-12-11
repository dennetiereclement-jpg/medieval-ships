#!/usr/bin/env python3
"""Génère les cinq montures animales de l'équipe A2 (1.50.0) : modèle .bbmodel, texture, fiche et icône.

    python3 tools/montures/A2/generer.py [id...]          (sans argument : les cinq)
    python3 tools/montures/A2/generer.py --sans-icone ...

Écrit, pour chaque id :
    src/main/resources/assets/medievalships/models/entity/montures/<id>.bbmodel
    src/main/resources/assets/medievalships/textures/entity/montures/<id>.png
    src/main/resources/assets/medievalships/textures/item/montures/<id>.png      (icône 32 x 32)
    src/main/resources/data/medievalships/montures/<id>.json                     (fiche, brief §1.4)
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montlib  # noqa: E402

IDS = ["smilodon_vapeur", "coureur_vapeur", "triceratops_mecanique", "chameau_vapeur", "tortue_mecanique"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = args or IDS
    for mid in ids:
        mod = importlib.import_module(mid)
        m = mod.build()
        m.save()
        print("  fiche :", os.path.relpath(montlib.save_fiche(mid, mod.FICHE), montlib.ROOT))
        if "--sans-icone" not in sys.argv:
            import rendu
            p = rendu.icon(rendu.Posed(mid), os.path.join(montlib.ASSETS, "textures/item/montures/%s.png" % mid),
                           getattr(mod, "CAM", None))
            print("  icône :", os.path.relpath(p, montlib.ROOT))


if __name__ == "__main__":
    main()
