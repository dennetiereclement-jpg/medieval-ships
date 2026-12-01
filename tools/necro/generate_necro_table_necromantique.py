"""necro_table_necromantique (1.37.0, groupe D) : table necromantique (case 14 de necro2.png).

Grosse table de bois (plateau de trois planches, ceinture, quatre pieds epais, cornieres gris violace) posee parmi
des pierres violacees et une caisse moussue ; chemin de table dechire de la couleur de la variante (dessus fixe, pans
qui pendent devant / derriere : os wave_0 et wave_1) ; mousse qui coule du bord droit ; dessus : pile de livres (rouge
et bleu), grande fiole lumineuse, pot d'ambre, rouleaux de parchemin et livre rouge, fiole carree sombre, grande
fiole ronde lumineuse au col de fer. Potions lumineuses de la couleur de la variante (os pulse_0, pulse_1), bulles
(fx_bubble_0, fx_bubble_1), reflets cuits sur le plateau. ~3.5 x 1.9 x 1.9 blocs. Lumiere 7.
Os : pulse_0, pulse_1, wave_0, wave_1, fx_bubble_0, fx_bubble_1 ; only_necrotique_runes, only_sang_coulures,
only_impie_poison, only_spectral_givre.
    python3 tools/necro/generate_necro_table_necromantique.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_table_necromantique"
REQUIRED = ("pulse_0", "pulse_1", "wave_0", "wave_1", "fx_bubble_0", "fx_bubble_1", "only_necrotique_runes",
            "only_sang_coulures", "only_impie_poison", "only_spectral_givre")
TX, TZ = 1.5, 0.72            # demi-dimensions du plateau
TY0, TY = 0.86, 1.12          # dessous / dessus du plateau


def book(m, r, name, x0, x1, z0, z1, y0, y1, col):
    """Livre a plat : couvertures dessus / dessous, dos a nervures (cote -x), tranche des pages ailleurs."""
    return m.box(r, name, x0, y0, z0, x1, y1, z1, {"+y": "book_%s" % col, "-y": "book_%s" % col, "-x": "book_%s_s" % col,
                                                 "+x": "book_%s_p" % col, "+z": "book_%s_p" % col, "-z": "book_%s_p" % col})


def bottle(m, r, glow_bone, name, x, z, w, h, neck=0.08, nh=0.14, liquid="glow_potion", round_=False):
    """Fiole : corps (liquide lumineux dans glow_bone si liquid = glow_potion), col de verre, collier de fer,
    bouchon de liege. Renvoie le haut du bouchon."""
    y = TY
    bone = glow_bone if liquid == "glow_potion" else r
    pre = "glow_" if liquid == "glow_potion" else ""
    if round_:
        m.box(bone, pre + name + "_panse", x - w / 2, y + 0.04, z - w / 2, x + w / 2, y + h * 0.72, z + w / 2, liquid)
        m.box(bone, pre + name + "_panse2", x - w * 0.36, y + 0.0, z - w * 0.36, x + w * 0.36, y + h * 0.86, z + w * 0.36, liquid)
        m.box(r, name + "_socle", x - w * 0.42, y, z - w * 0.42, x + w * 0.42, y + 0.04 + 0.5 * P, z + w * 0.42, "iron")
        top = y + h * 0.86
    else:
        m.box(bone, pre + name + "_corps", x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2, liquid)
        top = y + h
    m.box(r, name + "_col", x - neck / 2, top - 0.5 * P, z - neck / 2, x + neck / 2, top + nh, z + neck / 2, "glass")
    m.box(r, name + "_collier", x - neck / 2 - 0.75 * P, top + nh * 0.55, z - neck / 2 - 0.75 * P, x + neck / 2 + 0.75 * P,
          top + nh * 0.55 + 1.5 * P, z + neck / 2 + 0.75 * P, "iron")
    ct = top + nh + 0.08
    m.box(r, name + "_bouchon", x - neck / 2 - 0.25 * P, top + nh - 0.5 * P, z - neck / 2 - 0.25 * P, x + neck / 2 + 0.25 * P, ct,
          z + neck / 2 + 0.25 * P, "cork")
    return ct


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(14)
    # plateau (trois planches, celle du milieu un peu plus basse), ceinture, pieds, cornieres
    top_av = m.box(r, "plateau_av", -TX, TY0, 0.24, TX, TY, TZ, "wood_l")
    m.box(r, "plateau_mi", -TX + 0.03, TY0, -0.24, TX - 0.02, TY - 0.03, 0.24, "wood_l")
    top_ar = m.box(r, "plateau_ar", -TX, TY0, -TZ, TX, TY, -0.24, "wood_l")
    for nm, x0, x1, z0, z1 in (("ceinture_av", -1.2, 1.2, 0.46, 0.56), ("ceinture_ar", -1.2, 1.2, -0.56, -0.46),
                               ("ceinture_g", -1.32, -1.22, -0.4, 0.4), ("ceinture_d", 1.22, 1.32, -0.4, 0.4)):
        m.box(r, nm, x0, TY0 - 0.24, z0, x1, TY0, z1, "wood")
    legs = {}
    for nm, x, z in (("pied_ag", -1.18, 0.42), ("pied_ad", 1.14, 0.44), ("pied_rg", -1.12, -0.44), ("pied_rd", 1.2, -0.42)):
        legs[nm] = m.box(r, nm, x - 0.17, 0.0, z - 0.17, x + 0.17, TY0, z + 0.17, "wood_lv")
    m.box(r, "corniere_ag", -TX - 0.03, TY0 - 0.05, 0.42, -1.2, TY + 0.03, TZ + 0.03, "wood_p")
    m.box(r, "corniere_rd", 1.2, TY0 - 0.05, -TZ - 0.03, TX + 0.03, TY + 0.03, -0.42, "wood_p")
    m.box(r, "corniere_ad", 1.28, TY0 - 0.03, 0.5, TX + 0.02, TY0 + 0.12, TZ + 0.02, "iron")
    # chemin de table : dessus (plan fixe), pans qui pendent devant (wave_0) et derriere (wave_1)
    cx0, cx1 = -0.62, 0.06
    m.plane(r, "chemin_dessus", "+y", cx0, TY + 0.5 * P, -TZ - 0.02, cx1, TY + 0.5 * P, TZ + 0.02, "cloth_top")
    w0 = m.bone("wave_0", pivot=((cx0 + cx1) / 2, TY + 0.5 * P, TZ + 0.035))
    m.plane(w0, "chemin_avant", "+z", cx0, 0.05, TZ + 0.035, cx1, TY + 0.5 * P, TZ + 0.035, "cloth_table")
    w1 = m.bone("wave_1", pivot=((cx0 + cx1) / 2, TY + 0.5 * P, -TZ - 0.035))
    m.plane(w1, "chemin_arriere", "+z", cx0 + 0.04, TY + 0.5 * P - 0.55, -TZ - 0.035, cx1 - 0.04, TY + 0.5 * P, -TZ - 0.035,
            "cloth_rag")
    # objets du dessus : livres empiles, fiole verte (naturelle), pot brun, parchemins, livre rouge, fiole de la
    # couleur de la variante (pulse_0), grande fiole ronde lumineuse (pulse_1)
    book(m, r, "livre_rouge", -1.38, -0.7, 0.12, 0.6, TY, TY + 0.12, "red")
    book(m, r, "livre_brun", -1.32, -0.78, 0.17, 0.53, TY + 0.12, TY + 0.2, "brown")
    book(m, r, "livre_bleu", -1.36, -0.74, 0.2, 0.56, TY + 0.2, TY + 0.32, "blue")
    b0 = bottle(m, r, None, "fiole_verte", -0.95, -0.3, 0.21, 0.4, neck=0.09, nh=0.16, liquid="potion_verte")
    m.box(r, "pot", -0.66, TY, -0.18, -0.34, TY + 0.36, 0.12, "jar")
    m.box(r, "pot_bord", -0.68, TY + 0.33, -0.2, -0.32, TY + 0.4, 0.14, "jar")
    m.box(r, "pot_couvercle", -0.63, TY + 0.4, -0.15, -0.37, TY + 0.44, 0.09, "wood_d")
    book(m, r, "livre_dos", -0.12, 0.44, -0.56, -0.2, TY, TY + 0.11, "red")
    m.box(r, "rouleau_0", -0.42, TY + 0.02, 0.0, 0.2, TY + 0.15, 0.13, {"all": "parch", "+x": "wood_d", "-x": "wood_d"})
    nd.rbox(m, r, "rouleau_0b", (-0.11, TY + 0.085, 0.065), (0.56, 0.12, 0.12), "parch", nd.rx(45.0))
    m.box(r, "rouleau_1", -0.3, TY + 0.15, -0.1, 0.1, TY + 0.25, -0.0, {"all": "parch", "+x": "wood_d", "-x": "wood_d"})
    m.box(r, "rouleau_2", -0.06, TY + 0.11, -0.4, 0.42, TY + 0.2, -0.3, {"all": "parch", "+x": "wood_d", "-x": "wood_d"})
    m.box(r, "feuille", 0.12, TY, 0.08, 0.5, TY + 0.5 * P, 0.42, "parch")
    p0 = m.bone("pulse_0")
    b1 = bottle(m, r, p0, "fiole_carree", 0.4, -0.3, 0.24, 0.32, neck=0.1, nh=0.15)
    p1 = m.bone("pulse_1")
    fx_, fz = 1.02, -0.2
    for i, (w, y0, y1) in enumerate(((0.36, 0.0, 0.06), (0.5, 0.04, 0.14), (0.6, 0.12, 0.36), (0.5, 0.34, 0.44),
                                     (0.34, 0.42, 0.5))):
        m.box(p1, "glow_fiole_ronde_%d" % i, fx_ - w / 2, TY + y0, fz - w / 2, fx_ + w / 2, TY + y1, fz + w / 2, "glow_potion")
    nd.rbox(m, p1, "glow_fiole_ronde_oct", (fx_, TY + 0.24, fz), (0.52, 0.14, 0.52), "glow_potion", nd.ry(45.0))
    top = TY + 0.5
    m.box(r, "fiole_ronde_col", fx_ - 0.065, top - 0.5 * P, fz - 0.065, fx_ + 0.065, top + 0.2, fz + 0.065, "glass")
    m.box(r, "fiole_ronde_collier", fx_ - 0.11, top + 0.1, fz - 0.11, fx_ + 0.11, top + 0.15, fz + 0.11, "iron")
    m.box(r, "fiole_ronde_bouchon", fx_ - 0.08, top + 0.19, fz - 0.08, fx_ + 0.08, top + 0.3, fz + 0.08, "cork")
    m.fx("fx_bubble_0", (0.4, b1 + 0.04, -0.3))
    m.fx("fx_bubble_1", (fx_, top + 0.34, fz))
    # mousse au bord droit
    nd.moss_drip(m, "mousse_bord", "+z", 0.5, TY + 0.02, TZ + 0.75 * P, 0.48, 0.42, "moss_drip_l")
    nd.moss_drip(m, "mousse_pied", "+z", 1.0, TY0 - 0.02, 0.61 + 0.75 * P, 0.5, 0.26, "moss_drip")
    m.box(m.detail, "mousse_dessus", 0.48, TY - 0.5 * P, 0.38, 0.95, TY + 1.25 * P, TZ + 0.02, "moss")
    m.box(m.detail, "mousse_pied_g", -1.36, 0.0, 0.24, -1.0, 0.3, 0.6, "moss")
    # pierres et caisse au sol
    for i, (x0, x1, z0, z1, h, mat) in enumerate(((-1.78, -1.36, 0.36, 0.76, 0.22, "block"), (-1.5, -1.1, 0.62, 0.98, 0.16, "block_d"),
                                                  (-1.05, -0.66, 0.72, 1.02, 0.12, "block"), (-0.6, -0.22, 0.78, 1.04, 0.1, "block_d"),
                                                  (1.38, 1.76, 0.18, 0.58, 0.3, "block_moss"), (1.4, 1.72, -0.36, 0.06, 0.2, "block"),
                                                  (-1.8, -1.4, -0.34, 0.06, 0.18, "block_moss"), (0.1, 0.42, 0.82, 1.04, 0.09, "block"))):
        m.box(r, "pierre_%d" % i, x0, 0.0, z0, x1, h, z1, mat)
    caisse = m.box(r, "caisse", 0.42, 0.0, 0.66, 0.94, 0.34, 1.02, {"all": "wood_l", "+y": "wood"})
    nd.moss_cap(m, "mousse_caisse", caisse, cover=0.7, rng=rng)
    for i, (x, z, s) in enumerate(((1.85, 0.75, 0.34), (-1.95, 0.0, 0.28), (1.15, 1.0, 0.26), (-0.2, 1.15, 0.24))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_c", "grass_b")[i % 3])
    nd.debris(m, "debris", 0.0, 0.15, 1.7, 0.8, n=8, seed=141)
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_pied", legs["pied_ag"], "+z", 0.5, y=0.45, s=0.1)
    nd.rune(m, on, "rune_plateau", top_av, "+z", 0.82, s=0.09)
    nd.rune(m, on, "rune_caisse", caisse, "+z", 0.5, s=0.09)
    os_ = m.bone("only_sang_coulures")
    for i, (fr, L) in enumerate(((0.12, 0.2), (0.62, 0.16), (0.9, 0.22))):
        nd.streak(m, os_, "sang_%d" % i, top_av, "+z", fr, L, mat="blood", drop=0.05 * (i != 1))
    m.box(os_, "sang_flaque_dessus", 0.12, TY - 0.5 * P, 0.24, 0.46, TY + 0.75 * P, 0.6, "blood")
    nd.puddle(m, os_, "flaque_sang", (0.25, 0.86), 0.18, 0.09, "blood")
    oi = m.bone("only_impie_poison")
    m.box(oi, "poison_flaque_dessus", 0.66, TY - 0.5 * P, 0.0, 1.06, TY + 0.75 * P, 0.3, "poison")
    for i, (fr, L) in enumerate(((0.3, 0.18), (0.72, 0.24))):
        nd.streak(m, oi, "poison_%d" % i, top_av, "+z", fr, L, mat="poison", drop=0.05)
    nd.puddle(m, oi, "flaque_poison", (-0.8, 1.1), 0.16, 0.08, "poison")
    og = m.bone("only_spectral_givre")
    for i, x in enumerate((-1.35, -0.9, 0.3, 0.75, 1.3)):
        nd.icicle(m, og, "stalactite_%d" % i, (x, TY0, TZ - 0.04), 0.1 + 0.05 * (i % 2))
    m.box(og, "givre_plateau_g", -1.48, TY - 0.5 * P, 0.46, -1.3, TY + 0.75 * P, 0.7, "frost")
    m.box(og, "givre_caisse", 0.44, 0.34 - 0.5 * P, 0.68, 0.7, 0.34 + 0.75 * P, 1.0, "frost")
    # collider : boite pleine simple a la hauteur du plateau
    m.collide((-TX, 0.0, -TZ, TX, TY, TZ))
    sources = ({"box": ((0.28, TY, -0.42), (0.52, TY + 0.32, -0.18)), "r": 0.9, "k": 0.85},
               {"box": ((0.72, TY, -0.5), (1.32, TY + 0.5, 0.1)), "r": 1.4, "k": 1.0})
    return m, sources


def main():
    m, sources = build()
    return nd.finish(m, light=7, required=REQUIRED, sources=sources, yaw=-18, pitch=20)


if __name__ == "__main__":
    main()
