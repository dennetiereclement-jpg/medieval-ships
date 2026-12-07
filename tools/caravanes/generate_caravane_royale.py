"""Caravane 1 -- ROYALE (1.42.0, equipe C) : toile beige festonnee, lambrequins bleus, panneaux bleus et or,
banniere bleue au lion d'or, bois noble ; lanternes vanilla rapportees sur potences a volutes ; pile de malles,
coffres, couvertures roulees et tonneaux arrimee sur la galerie du toit, etal garni sous la fenetre ; fanions, caisse,
amphore, panier et sac rapportes (Furnish, Farmer's Delight, replis vanilla). Usage : python3 tools/caravanes/generate_caravane_royale.py
(ecrit le modele, l'atlas, le descripteur, l'icone, puis audite et rend les planches dans le dossier de travail)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caravane_base as B  # noqa: E402
import caravane_decor as D  # noqa: E402
import caravane_mobilier as M  # noqa: E402

TID = "royale"
OPTS = dict(panel="paint_v", strap="leather", arch="beam_h", arch_face="trim")


def decor(m, cs, opts):
    M.royale(m, cs, opts)  # 1.43 : amenagement interieur du theme
    D.galerie(m, cs, z0=-2.0, z1=1.62)
    D.pile(m, cs, carpet="cloth")
    D.etal(m, cs, opts)
    D.lambrequins(m, cs, opts)
    # pieces rapportees : fanions rouges et or en travers du fronton, caisse de carottes surmontee d'une amphore et
    # panier sur le porche, sac de riz couche sur la pente -x
    D.guirlande(m, cs, ("furnish:red_bunting", "furnish:yellow_bunting"))
    D.plancher_porche(m, cs, 1, "farmersdelight:carrot_crate", "minecraft:barrel", 0.30,
                      top=("furnish:amphora", "minecraft:decorated_pot", 0.26))
    D.plancher_porche(m, cs, -1, "farmersdelight:wooden_basket", "minecraft:barrel", 0.28)
    D.sur_pente(m, cs, "farmersdelight:rice_bag", "minecraft:hay_block", -0.84, 0.30, 0.28)


def make():
    return B.build(TID, OPTS, decor)


def main(write=True):
    return D.finish(make(), "caravane_bois", particles=(), write=write)


if __name__ == "__main__":
    main()
