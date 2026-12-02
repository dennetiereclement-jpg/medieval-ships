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
    rng = np.random.default_rng(1381)
    # ---- pose : gite sur tribord (-x), proue un peu basse, quille enfouie
    wk.pose(roll=17.0, pitch=-2.5, bury=1.7)

    # ---- grand trou a tribord, au niveau de la cale (entree depuis le sol)
    wk.hole((-4.7, -0.9, 1.2), (1.5, 1.65, 2.3), bones=["hull", "gunports", "deck"], jag=0.4, seed=1)
    # un second, plus petit, a tribord vers la poupe
    wk.hole((-4.4, 0.3, -9.5), (1.2, 0.9, 1.3), bones=["hull", "cabin"], jag=0.45, seed=2)
    # trou sous la proue a babord (le cote leve, bien visible)
    wk.hole((3.9, -0.6, 11.5), (1.3, 1.2, 1.8), bones=["hull"], jag=0.45, seed=3)
    # pont principal creve au milieu
    wk.hole((1.3, 1.0, -2.6), (1.6, 0.7, 2.2), bones=["deck"], jag=0.45, seed=4)
    # bastingage arrache a babord et a tribord
    wk.hole((4.6, 3.6, -5.5), (0.9, 1.0, 2.4), bones=["hull"], jag=0.5, seed=5)
    wk.hole((-4.5, 3.6, 7.5), (0.9, 1.0, 1.8), bones=["hull", "forecastle"], jag=0.5, seed=6)
    # chateau arriere : une partie de la galerie de poupe enfoncee par le mat tombe
    wk.hole((1.8, 7.6, -14.5), (1.3, 1.1, 1.2), bones=["poop_house", "sterncastle"], jag=0.5, seed=7)
    # planches soulevees autour du trou du pont
    near = wk.select(bones=["deck"], region=W.Ball((1.3, 1.0, -2.6), (2.6, 0.8, 3.2)))
    wk.jostle(near[::2], angle=14, shift=0.06, lift=0.12, seed=8)

    # ---- grand mat : brise a 9.5 blocs, la tete couchee vers la poupe sur le chateau arriere
    wk.break_off(["mainmast"], at=(0, 9.4, 1.0), normal=(0.05, 1, 0.0), rotate=[("x", -78), ("z", 6)], name="mat_grand_tombe", jag=0.18,
                 seed=11, drop=["flag_main"])
    # ---- misaine : cassee a 7 blocs, pend le long de tribord jusqu'au sol
    wk.break_off(["foremast"], at=(0, 7.0, 13.0), normal=(0, 1, 0), rotate=[("z", 104), ("y", -8)], name="misaine_pendante", jag=0.18, seed=12,
                 drop=["flag_fore"])
    # ---- beaupre arrache, pique vers le sol devant la proue
    wk.break_off(["bow", "jib"], at=(0, 4.2, 21.6), normal=(0, 0.25, 1), rotate=[("x", 38)], move=(0.4, -0.6, 0.6), name="beaupre_arrache",
                 jag=0.15, seed=13)
    # ---- gouvernail arrache, couche contre la poupe
    wk.move(wk.select(bones=["rudder"]), pivot=(0, -1.6, -18.0), rotate=[("z", 78), ("y", 25)], move=(-0.6, 0.3, -1.4), name="gouvernail_arrache")
    # ---- canons : celui du trou tombe dehors, deux renverses sur le pont, un sabord arrache
    wk.move(wk.select(bones=["cannon_r3"]), pivot=(-3.8, 1.3, 0.0), rotate=[("z", 95), ("x", 20)], move=(-2.9, -2.3, 0.6), name="canon_tombe")
    wk.move(wk.select(bones=["cannon_l4"]), pivot=(3.7, 1.3, 2.7), rotate=[("x", 90), ("y", 30)], move=(-2.4, 0.15, 0.4), name="canon_renverse")
    wk.move(wk.select(bones=["cannon_r5"]), pivot=(-3.5, 1.3, 5.5), rotate=[("z", -70)], move=(0.6, 0.35, -0.4), name="canon_couche")
    wk.remove(wk.select(bones=["gunport_r3", "gunport_r2", "gunport_l5"]))
    # ---- cordages arraches, lanternes tombees, drapeaux en lambeaux, voiles dechirees
    wk.thin(wk.select(bones=["ropes"]), keep=0.4, seed=21)
    lan = wk.select(bones=["lanterns"])
    wk.thin(lan, keep=0.75, seed=22)
    wk.thin(wk.select(bones=["sail_main_topsail", "sail_fore_topsail", "sail_fore_course", "sail_main_course", "sail_mizzen", "sail_sprit"]),
            keep=0.72, seed=23)
    wk.tear(bones=["sail_", "brace_", "jib"], amount=0.44)
    wk.tear(bones=["flag_"], amount=0.5)


def details(wk):
    up = wk.up()
    # points de pose : surfaces des ponts et de la coque (repere du modele)
    deck_top = wk.surface(160, bones=["deck", "forecastle", "sterncastle", "cabin"], facing="up", seed=31)
    hull_side = wk.surface(160, bones=["hull"], facing="side", seed=32, y_range=(0.2, 6.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(-0.2, 1.6))

    # ---- classique : cordages qui pendent, lambeaux de voiles, brume, debris
    C = wk.variant("classique")
    for p in [(0.0, 9.0, 1.0), (2.2, 12.0, 2.2), (-1.5, 11.5, 2.6), (0.4, 8.0, -14.0), (3.0, 4.3, -6.0)]:
        C.rope(wk.attach(p), length=1.6 + (p[1] % 1.0))
    for p in [(1.6, 12.6, 2.5), (-2.0, 13.0, 3.1), (0.9, 14.0, 13.4)]:
        C.rag(wk.attach(p), length=1.3, width=0.55)
    for i, (p, n) in enumerate(deck_top[:6]):
        C.fx("mist", p + up * 0.3)
    for i, (p, n) in enumerate(low[:5]):
        C.fx("drip", p)

    # ---- sous-marine : algues, balanes, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:22]:
        S.algae(p, h=0.9 + 0.8 * ((p[2] * 7) % 1.0), count=2)
    for p, n in hull_side[:18]:
        S.barnacles(p, n, count=5, radius=0.4)
    for p, n in deck_top[22:30]:
        S.coral(p, size=0.6)
    for p, n in deck_top[30:40]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:26]:
        J.moss(p, n, size=0.8)
    for p, n in hull_side[:20]:
        J.moss(p, n, size=0.6, mat="moss_dark")
    for p in [(4.3, 4.3, -4.0), (4.4, 4.3, 3.0), (3.8, 4.3, 10.0), (0.0, 9.3, 1.0), (-1.2, 10.8, -4.5), (2.4, 12.0, 2.2), (-3.9, 4.4, -12.0)]:
        J.vine(wk.attach(p), length=2.2)
    for p, n in deck_top[26:34]:
        J.fern(p, size=0.55)
    for p, n in deck_top[34:40]:
        J.flower(p)
    for p, n in low[:8]:
        J.root(p, -up + n * 0.4, length=1.6)
    for p, n in deck_top[40:46]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[46:50]:
        J.fx("insect", p + up * 0.5)

    # ---- maudites : cristaux et veines de la couleur, flammes spectrales, brume, ames (meme disposition pour les quatre)
    for key in ("maudite_sang", "maudite_impie", "maudite_necrotique", "maudite_spectral"):
        M = wk.variant(key)
        M.rng = np.random.default_rng(4242)
        for p, n in deck_top[50:62]:
            M.crystal(p, size=0.75, count=3)
        M.crystal(wk.attach((0.0, 9.3, 1.0)), size=1.0, count=4)
        for p, n in hull_side[20:34]:
            M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.3, n=n)
        for p in [(2.4, 4.6, -6.5), (-2.0, 4.5, 4.0), (0.3, 7.6, -15.0), (2.2, 4.6, 9.5)]:
            M.flame(wk.attach(p), size=0.4)
        for p, n in deck_top[62:68]:
            M.fx("mist", p + up * 0.3)
        for p, n in deck_top[68:72]:
            M.fx("soul", p + up * 0.8)
    G = wk.variant("maudite")
    for p, n in deck_top[72:80]:
        G.box(G.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))


def spots(wk):
    """Points nommes pour le test en jeu : devant le grand trou de tribord (dehors), dans la cale, deux points du pont."""
    out_m = np.array([-6.6, -0.9, 1.2])
    in_m = np.array([-2.0, -1.2, 1.2])
    wk.spot_ground("trou_dehors", out_m)
    wk.spot_floor("cale", in_m)
    wk.spot_floor("pont_a", np.array([-2.6, 1.4, -6.0]))
    wk.spot_floor("pont_b", np.array([2.4, 1.4, -6.5]))


def main():
    wk = W.Wreck("galleon")
    damage(wk)
    details(wk)
    wk.collide(include=["hull", "deck", "forecastle", "sterncastle", "cabin", "poop_house", "bow", "wk_", "mat_grand", "misaine", "beaupre",
                        "gouvernail", "canon_"], exclude=W.NON_STRUCTURAL + ("helm", "lantern", "figurehead"))
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
