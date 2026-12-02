#!/usr/bin/env python3
"""Epave du grand galion (pilote 1.38.0) : python3 tools/wreck/generate_wreck_galleon.py [--fast]

Degats propres au galion : couche sur tribord (gite 17 degres, proue un peu basse, quille enfouie), grand trou a tribord
au niveau de la cale (on y entre depuis le sol), trou sous la proue a babord, pont principal creve au milieu (planches
soulevees autour), bastingage casse, grand mat brise au-dessus du pont et couche vers la poupe sur le chateau arriere,
mat de misaine casse et pendant le long de tribord jusqu'au sol, beaupre arrache et pique dans le sol, gouvernail arrache
couche contre la poupe, canons renverses (un tombe par le trou, un roule sur le pont), voiles dechirees (trous alpha et
panneaux arraches), cordages arraches, drapeaux en lambeaux, lanternes eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def damage(wk):
    # ---- pose : gite sur tribord (-x : le cote bas), proue un peu basse, quille et bouchain de tribord enfouis
    wk.pose(roll=16.0, pitch=-2.0, bury=1.0)

    # ---- grand trou a tribord au niveau de la cale : son bas au ras du sol, on y entre a pied
    wk.hole((-4.7, 0.05, 1.2), (1.6, 1.7, 2.3), bones=["hull", "gunports"], jag=0.4, seed=1)
    # un second, plus petit, a tribord vers la poupe
    wk.hole((-4.4, 1.2, -9.5), (1.2, 0.9, 1.3), bones=["hull", "cabin"], jag=0.45, seed=2)
    # trou sous la proue a babord (le cote leve, coque eventree bien visible) et un autre au milieu
    wk.hole((3.9, -0.8, 11.5), (1.3, 1.4, 1.9), bones=["hull"], jag=0.45, seed=3)
    wk.hole((4.6, 0.2, -4.0), (1.1, 1.0, 1.4), bones=["hull", "gunports"], jag=0.5, seed=9)
    # pont principal creve au milieu
    wk.hole((1.3, 1.0, -2.6), (1.6, 0.7, 2.2), bones=["deck"], jag=0.45, seed=4)
    # bastingage arrache a babord et a tribord
    wk.hole((4.6, 3.6, -5.5), (0.9, 1.0, 2.4), bones=["hull"], jag=0.5, seed=5)
    wk.hole((-4.5, 3.6, 7.5), (0.9, 1.0, 1.8), bones=["hull", "forecastle"], jag=0.5, seed=6)
    # chateau arriere : la galerie de poupe enfoncee par le grand mat tombe
    wk.hole((1.6, 7.0, -14.8), (1.4, 1.3, 1.4), bones=["poop_house", "sterncastle"], jag=0.5, seed=7)
    # bordages arraches ici et la sur le flanc leve (babord)
    wk.thin(wk.select(bones=["hull"], region=W.Box((3.4, -1.5, 3.5), (5.2, 2.6, 7.5))), keep=0.55, seed=10)
    wk.thin(wk.select(bones=["hull"], region=W.Box((3.0, -1.0, -14.0), (5.2, 2.0, -10.5))), keep=0.6, seed=14)
    # planches soulevees autour du trou du pont
    near = wk.select(bones=["deck"], region=W.Ball((1.3, 1.0, -2.6), (2.6, 0.8, 3.2)))
    wk.jostle(near[::2], angle=14, shift=0.06, lift=0.12, seed=8)

    # ---- grand mat : brise a 2.6 blocs au-dessus du pont, couche vers la poupe, sa tete sur le toit de la dunette
    wk.thin(wk.select(bones=["sail_main_topsail", "sail_main_course"]), keep=0.5, seed=23)
    wk.break_off(["mainmast"], at=(0, 3.6, 1.0), normal=(0.04, 1, 0.0), rotate=[("x", -76.5), ("z", 3.5)], name="mat_grand_tombe", jag=0.2,
                 seed=11, drop=["flag_main"])
    # ---- misaine : cassee a 7 blocs, sa tete pend le long de tribord jusqu'au sol
    wk.thin(wk.select(bones=["sail_fore_topsail", "sail_fore_course"]), keep=0.6, seed=24)
    wk.break_off(["foremast"], at=(0, 7.0, 13.0), normal=(0, 1, 0), rotate=[("z", 96), ("y", -8)], name="misaine_pendante", jag=0.18, seed=12,
                 drop=["flag_fore"], carry=["brace_fore_course"])
    # ---- le foc est arrache (il n'en reste que des lambeaux, details), le beaupre casse au ras de la figure de proue, pique au sol
    wk.remove(wk.select(bones=["jib"]))
    wk.break_off(["bow"], at=(0, 4.2, 21.6), normal=(0, 0, 1), rotate=[("x", 38)], move=(0.4, -0.6, 0.6), name="beaupre_arrache",
                 jag=0.15, seed=13)
    # ---- gouvernail arrache, couche contre la poupe
    wk.move(wk.select(bones=["rudder"]), pivot=(0, -1.6, -18.0), rotate=[("z", 78), ("y", 25)], move=(-0.6, 0.3, -1.4), name="gouvernail_arrache")
    # ---- canons : celui du trou tombe dehors, deux renverses sur le pont, des sabords arraches
    wk.move(wk.select(bones=["cannon_r3"]), pivot=(-3.8, 1.3, 0.0), rotate=[("x", 23), ("y", -41)], move=(-3.3, -1.25, -2.9), name="canon_tombe")
    wk.move(wk.select(bones=["cannon_l4"]), pivot=(3.7, 1.3, 2.7), rotate=[("x", 86.5), ("y", 31.7)], move=(-2.4, 0.19, 0.43), name="canon_renverse")
    wk.move(wk.select(bones=["cannon_r5"]), pivot=(-3.5, 1.3, 5.5), rotate=[("z", -70)], move=(0.6, 0.35, -0.4), name="canon_couche")
    wk.remove(wk.select(bones=["gunport_r3", "gunport_r2", "gunport_l5"]))
    # ---- cordages : ceux qui montaient aux mats brises n'ont plus d'attache (retires), les autres a moitie arraches
    def floating(e):
        top = wk.corners_model(e)[:, 1].max()
        z = wk.center_model(e)[2]
        return top > (18.0 if z < -7.0 else 7.2)
    wk.remove(wk.select(bones=["ropes", "rope_furl"], fn=floating))
    wk.thin(wk.select(bones=["ropes"]), keep=0.55, seed=21)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.75, seed=22)
    wk.thin(wk.select(bones=["sail_mizzen", "sail_sprit"]), keep=0.75, seed=25)
    # ---- voiles dechirees (trous dans la texture des voiles), drapeaux en lambeaux
    wk.tear(bones=["sail_", "brace_"], amount=0.44)
    wk.tear(bones=["flag_"], amount=0.5)
    # ---- les pieces tombees reposent sur le sol (apres la gite) : le canon, le gouvernail, le beaupre pique, la misaine
    wk.drop("canon_tombe", 0.0)
    wk.drop("gouvernail_arrache", -0.15)
    wk.drop("beaupre_arrache", -0.45)
    wk.drop("misaine_pendante", -0.3)


def details(wk):
    up = wk.up()
    # points de pose : surfaces des ponts et de la coque, dessous des mats et vergues tombes (repere du modele)
    deck_top = wk.surface(260, bones=["deck", "forecastle", "sterncastle", "cabin", "poop_house"], facing="up", seed=31)
    hull_side = wk.surface(220, bones=["hull"], facing="side", seed=32, y_range=(0.3, 6.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.4))
    spars = wk.surface(40, bones=["mainmast", "foremast", "mizzen"], exclude=["sail_"], facing="down", seed=34, y_range=(1.5, 30))
    rails = wk.surface(40, bones=["hull", "forecastle", "sterncastle"], facing="up", seed=35, y_range=(4.0, 12))
    stump = wk.attach((0.0, 3.75, 1.0))     # le moignon du grand mat

    # ---- toutes les variantes : l'interieur de la cale vu par le grand trou est sombre (suie, eau croupie)
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (3.55, -0.9, 1.2), (0.03, 2.6, 5.0), mat="soot", name="ombre_cale")
    wk.add_box(sh, (0.8, -2.2, 1.2), (5.6, 0.03, 5.0), mat="tar", name="ombre_fond")

    # ---- classique : cordages et lambeaux qui pendent des mats tombes, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:9]:
        C.rope(p, length=1.0 + 1.4 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[9:15]:
        C.rag(p, length=1.1, width=0.5)
    for p, n in rails[:5]:
        C.rope(p, length=1.4)
    for p, n in deck_top[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues hautes, varech aux bastingages, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:46]:
        S.algae(p, h=1.2 + 1.2 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[5:14]:
        S.algae(p, h=1.8, count=3, mat="kelp")
    for p, n in hull_side[:36]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in deck_top[46:60]:
        S.coral(p, size=0.9)
    for p, n in spars[15:21]:
        S.rag(p, length=1.2, width=0.35, mat="algae_brown")
    for p, n in deck_top[60:72]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:50]:
        J.moss(p, n, size=1.15)
    for p, n in hull_side[36:70]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[14:26] + spars[21:31]:
        J.vine(p, length=1.8 + 1.4 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[50:64]:
        J.fern(p, size=0.7)
    for p, n in deck_top[64:74]:
        J.flower(p)
    for p, n in low[:12]:
        J.root(p, -up + n * 0.4, length=1.8)
    for p, n in deck_top[74:80]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[80:84]:
        J.fx("insect", p + up * 0.5)

    # ---- maudites : cristaux et veines de la couleur, flammes spectrales, brume, ames (meme disposition pour les quatre)
    for key in ("maudite_sang", "maudite_impie", "maudite_necrotique", "maudite_spectral"):
        M = wk.variant(key)
        M.rng = np.random.default_rng(4242)
        for p, n in deck_top[100:116]:
            M.crystal(p, size=0.85, count=3)
        M.crystal(stump, size=1.1, count=4)
        for p, n in hull_side[70:90]:
            M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.3, n=n)
        for p, n in deck_top[116:121]:
            M.flame(p, size=0.42)
        for p, n in deck_top[121:127]:
            M.fx("mist", p + up * 0.3)
        for p, n in deck_top[127:131]:
            M.fx("soul", p + up * 0.8)
    G = wk.variant("maudite")
    for p, n in deck_top[131:141]:
        G.box(G.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[29:33]:
        G.rope(p, length=1.8, mat="chain")


def spots(wk):
    """Points nommes pour le test en jeu : devant le grand trou de tribord (dehors), dans la cale, deux points du pont."""
    out_m = np.array([-8.4, 0.05, 1.2])
    in_m = np.array([-1.6, -0.6, 1.2])
    wk.spot_ground("trou_dehors", out_m)
    wk.spot_floor("cale", in_m)
    wk.spot_floor("pont_a", np.array([-2.4, 1.4, 4.0]))
    wk.spot_floor("pont_b", np.array([-2.4, 1.4, -5.0]))


def collide(wk):
    """La coque, les ponts, les chateaux et la cabine (pas les mats tombes, les cordages, les voiles ni les details)."""
    wk.collide(include=["hull", "deck", "forecastle", "sterncastle", "cabin", "poop_house", "bow"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "figurehead", "gunport", "cannon"))


def main():
    wk = W.Wreck("galleon")
    damage(wk)
    details(wk)
    collide(wk)
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
