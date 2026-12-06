"""Caravane 1 -- ROYALE (1.42.0, equipe C) : toile beige festonnee, panneaux bleus et or, banniere bleue au lion d'or,
bois noble, lanternes dorees ; malles, coffre et couvertures roulees sur la galerie du toit, etal garni sous la
fenetre. Usage : python3 tools/caravanes/generate_caravane_royale.py (ecrit le modele, l'atlas, le descripteur,
l'icone, puis audite et rend les planches dans le dossier de travail)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402

TID = "royale"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim")


def decor(m, cs, opts):
    D.galerie(m, cs)
    D.malle(m, cs, 0, -1.52, (1.12, 0.42, 0.62))
    D.rouleaux(m, cs, 1, -1.08, -0.32, (-0.27, 0.27), 0.17)
    D.rouleau_x(m, cs, 2, -0.70, -0.52, 0.52, 0.12, 3.71)
    D.malle(m, cs, 3, 0.40, (0.92, 0.36, 0.5), mat="chest_paint")
    D.etal(m, cs, opts)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=(), write=write)


if __name__ == "__main__":
    main()
