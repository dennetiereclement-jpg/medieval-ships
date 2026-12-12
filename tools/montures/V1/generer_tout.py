"""Regenere les cinq vehicules de l'equipe V1 (1.50.0) : texture, .bbmodel, fiche et icone de chacun, puis l'audit
(os du contrat, faces coplanaires) et le controle des poses extremes. Sort en erreur au moindre probleme.

Usage : python3 tools/montures/V1/generer_tout.py
Planches de controle : MONTURES_V1_OUT (defaut build/montures_v1) ; references : MONTURES_V1_REF."""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

IDS = ["charrette_voyage", "chariot_bache", "diligence_imperiale", "chariot_grue", "fourgon_blinde"]


def main():
    bad = 0
    for mid in IDS:
        print("==", mid)
        _mj, problems = importlib.import_module(mid).main()
        bad += len(problems)
    print("total : %d probleme(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
