"""Caravane 1 -- ROYALE (1.42.0, equipe C) : toile beige festonnee, lambrequins bleus, panneaux bleus et or,
banniere bleue au lion d'or, bois noble, lanternes dorees ; pile de malles, coffres, couvertures roulees et tonneaux
sur la galerie du toit, etal garni sous la fenetre. Usage : python3 tools/caravanes/generate_caravane_royale.py
(ecrit le modele, l'atlas, le descripteur, l'icone, puis audite et rend les planches dans le dossier de travail)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402

TID = "royale"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim")


def decor(m, cs, opts):
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    D.pile(m, cs)
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=(), write=write)


if __name__ == "__main__":
    main()
