#!/usr/bin/env python3
"""Epave du Vieux Corsaire (1.38.0) : python3 tools/wreck/generate_wreck_old_corsair.py [--fast]

Degats propres au brick pirate : couche sur tribord (gite 20 degres), profondement enfoui dans le sable ; une BRECHE a
tribord au niveau de l'entrepont, au ras du sol, par laquelle on entre dans les quartiers de l'equipage (portes ouvertes) ;
le CHATEAU ARRIERE INCENDIE : dunette crevee et affaissee, fenetres de poupe et galerie enfoncees, bois calcine (plaques de
suie et de cendre), la chaloupe de poupe a demi brulee, le pavillon noir en lambeaux, sa hampe cassee ; le GRAND MAT brise a
six blocs du pont et ABATTU VERS L'AVANT, appuye sur la hune de misaine (les deux mats en croix), ses voiles rouges
dechirees ; la corne et la brigantine affalees sur la dunette brulee ; le mat de perroquet de misaine casse, PENDU tete en
bas dans le greement ; bout-dehors casse, focs dechires ; tonneaux de la cale repandus par la breche ; pont creve, bordages
arraches ; gouvernail arrache ; cordages arraches, lanternes eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
FLOOR_BREACH = np.array([-4.3, 1.0, 2.6])     # le plancher de l'entrepont au bord de la breche (repere du modele)


def settle(wk):
    """Place d'apres la COQUE seule, puis l'enfouissement : le plancher de l'entrepont, au bord de la breche de tribord,
    a 0.3 bloc au-dessus du sol (on y entre a pied depuis le sol)."""
    R = wk.posed.R()
    hull = np.vstack([wk.corners_model(e) for e in wk.select(bones=["hull"])]) @ R.T
    allp = wk.all_points(details=False) @ R.T
    off = np.array([-(hull[:, 0].min() + hull[:, 0].max()) / 2, -hull[:, 1].min(), 1.5 - allp[:, 2].max()])
    floor = (FLOOR_BREACH @ R.T)[1] + off[1]
    wk.posed.bury = float(round(floor - 0.3, 3))
    wk.posed.offset = off
    wk.auto_offset = False


def heap(base_y, top_k=0.12):
    """Une voile affalee : sa toile tombe en tas (plissee) sur la hauteur base_y."""
    def f(P):
        P = np.atleast_2d(np.asarray(P, float)).copy()
        h = np.clip(P[:, 1] - base_y, 0, None)
        out = P.copy()
        out[:, 1] = base_y + 0.25 + h * top_k + 0.12 * np.sin(P[:, 2] * 1.7 + h * 1.1)
        out[:, 0] = P[:, 0] * 0.5 + 0.35 * np.sin(h * 1.5 + P[:, 2] * 0.7)
        return out
    return f


def scorch(P):
    """La dunette brulee s'affaisse : son milieu (x ~ 0, z ~ -17.5) s'enfonce, plus vers babord ou le feu a pris."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    h = np.clip((P[:, 1] - 4.8) / 2.4, 0, 1)
    d = ((P[:, 0] - 0.8) / 2.6) ** 2 + ((P[:, 2] + 17.6) / 3.0) ** 2
    out = P.copy()
    out[:, 1] -= 1.1 * np.exp(-d) * h
    return out


def damage(wk):
    # ---- pose : couche sur tribord, profondement enfoui (la breche de l'entrepont au ras du sol)
    wk.pose(roll=20.0, pitch=1.0, bury=2.0)
    settle(wk)

    # ---- breche de tribord dans l'entrepont (entree des quartiers de l'equipage) ; trous et bordages arraches
    wk.hole((-4.85, 1.9, 2.6), (1.4, 1.55, 2.3), bones=["hull", "detail"], jag=0.4, seed=1)
    wk.hole((-4.4, 2.0, 2.6), (0.9, 1.3, 1.6), bones=["rooms"], names=["lit_wall"], jag=0.3, seed=2)
    wk.hole((4.9, 2.6, -4.5), (1.0, 1.2, 1.7), bones=["hull", "detail"], jag=0.45, seed=3)
    wk.hole((4.6, 1.2, 12.5), (0.8, 1.0, 1.2), bones=["hull", "detail"], jag=0.5, seed=4)
    wk.hole((-4.8, 5.4, -9.5), (0.7, 0.9, 1.4), bones=["hull", "detail"], jag=0.5, seed=5)
    wk.thin(wk.select(bones=["hull"], names=["hull_p"], region=W.Box((3.8, -1.0, 4.0), (5.3, 3.5, 9.0))), keep=0.6, seed=6)
    # pont creve a babord devant le grand mat, caillebotis arraches
    wk.hole((2.2, 4.4, -1.5), (1.3, 0.5, 1.8), bones=["deck"], names=["deck"], jag=0.45, seed=7)
    wk.jostle(wk.select(bones=["deck"], names=["deck", "grating"], region=W.Ball((2.0, 4.5, -1.5), (2.6, 0.8, 3.0)))[::2], angle=13, shift=0.06,
              lift=0.08, seed=8)
    wk.jostle(wk.select(bones=["deck"], names=["grating_main", "grating_fore"]), angle=30, shift=0.2, lift=0.15, seed=9)
    wk.remove(wk.select(bones=["door_1", "door_2"]))

    # ---- chateau arriere incendie : dunette crevee et affaissee, poupe et galerie enfoncees, chaloupe a demi brulee
    castle = wk.select(bones=["sterncastle"], exclude=["helm", "flag"], fn=lambda e: wk.center_model(e)[1] > 4.8)
    wk.deform(castle, scorch, stretch=(0.6, 1.2))
    wk.hole((0.9, 6.9, -17.6), (1.9, 0.6, 2.4), bones=["sterncastle"], names=["qdeck", "qd_rail", "qgallery_roof"], jag=0.5, seed=10, min_piece=0.15)
    wk.hole((0.3, 6.1, -21.0), (2.1, 1.1, 0.8), bones=["sterncastle", "hull"], jag=0.45, seed=11)
    wk.hole((4.6, 5.8, -18.5), (0.7, 1.0, 1.9), bones=["sterncastle"], jag=0.5, seed=12)
    wk.thin(wk.select(bones=["sterncastle"], names=["boat_"]), keep=0.5, seed=13)
    wk.jostle(wk.select(bones=["sterncastle"], names=["boat_"]), angle=14, shift=0.06, seed=14)
    wk.thin(wk.select(bones=["sterncastle"], names=["gallery_rail", "upper_balcony", "stern_walk_rail", "qd_rail"]), keep=0.55, seed=15)
    wk.tear(bones=["flag_stern", "flag_gaff"], amount=0.55)
    wk.move(wk.select(bones=["sterncastle"], names=["ensign_staff"]) + wk.select(bones=["flag_stern"]), pivot=(-3.3, 7.1, -21.7),
            rotate=[("z", 63.0), ("x", -14.0)], name="hampe_cassee")

    # ---- cordages : les haubans et enfflechures du grand mat abattu, du perroquet et du bout-dehors casses n'ont plus d'attache
    wk.remove(wk.select(bones=["ropes"], names=["main_", "futtock_main", "rope_main", "rope_peak", "rope_throat", "rope_spanker", "rope_gaff", "fore_tg",
                                                 "rope_fore_tg", "rope_jib_guy", "rope_martingale"]))
    wk.remove(wk.select(bones=["rope_slack_main", "rope_slack_gaff", "rope_slack_jib"]))
    wk.thin(wk.select(bones=["ropes"], exclude=["chain_", "deadeye", "lanyard"]), keep=0.7, seed=16)

    # ---- la corne et la brigantine affalees sur la dunette brulee, la bome posee de travers sur le couronnement
    spank = wk.select(bones=["sail_spanker"])
    wk.thin(spank, keep=0.45, seed=17)
    wk.deform(wk.select(bones=["sail_spanker"]), heap(10.0), stretch=(0.35, 1.2))
    gaff = wk.select(bones=["mast_main"], names=["gaff"]) + wk.select(bones=["flag_gaff"])
    gi = wk.move(gaff, pivot=(0.0, 19.8, -7.75), rotate=[("x", -35.5), ("z", 3.0)], move=(0.35, -9.05, 0.0), name="wk_corne")
    boom = wk.select(bones=["mast_main"], names=["boom"])
    wk.move(boom + wk.select(bones=["sail_spanker"]) + [e for e in wk.groups[gi]["elems"] if e.alive], pivot=(0.0, 10.0, -7.9),
            rotate=[("x", -9.5), ("y", -6.0)], name="bome_affalee")
    wk.tear(bones=["sail_spanker"], amount=0.5)

    # ---- grand mat brise a six blocs du pont, abattu vers l'avant, appuye sur la hune de misaine (les deux mats en croix)
    wk.thin(wk.select(bones=["sail_main_topsail", "sail_main_topgallant"]), keep=0.7, seed=18)
    wk.break_off(["mast_main"], at=(0, 10.6, -7.5), normal=(0, 1, 0.02), exclude=["sail_spanker", "boom", "gaff", "flag_gaff", "bome", "wk_"],
                 rotate=[("x", 59.5), ("z", -3.4)], name="grand_mat_abattu", jag=0.2, seed=19)
    # ---- perroquet de misaine casse, pendu tete en bas dans le greement (sa voile perdue)
    wk.remove(wk.select(bones=["brace_fore_topgallant"]))
    wk.break_off(["mast_fore"], at=(0, 27.3, 7.2), normal=(0, 1, 0), exclude=["brace_"], rotate=[("x", 171.0), ("z", 7.0)], move=(0.25, -0.2, -0.45),
                 name="perroquet_pendu", jag=0.15, seed=20)
    wk.thin(wk.select(bones=["sail_fore_course", "sail_fore_topsail"]), keep=0.82, seed=21)
    # ---- bout-dehors casse, son bout pend ; focs dechires (en partie arraches)
    wk.break_off(["bow"], at=(0, 9.6, 26.9), normal=(0, 0.35, 1), exclude=["stem", "cathead", "anchor", "hawse", "dolphin"], rotate=[("x", 52.0), ("z", 9.0)],
                 name="boutdehors_pendant", jag=0.15, seed=22)
    wk.remove(wk.select(bones=["sail_jibs"], fn=lambda e: wk.center_model(e)[2] > 22.0))
    wk.thin(wk.select(bones=["sail_jibs", "sail_staysail"]), keep=0.6, seed=23)
    wk.tear(bones=["sail_", "brace_"], amount=0.45)

    # ---- tonneaux de la cale repandus par la breche, tonneaux du pont renverses
    spill = [("hold_barrel_s0", (-3.4, -0.3, 1.2), [("x", 88.0), ("y", 30.0)]), ("hold_barrel_s1", (-4.6, -0.2, 3.9), [("z", 86.0), ("y", -40.0)]),
             ("hold_barrel_s2", (-2.6, -0.1, 4.6), [("x", 93.0), ("y", 12.0)])]
    for i, (nm, mv, rot) in enumerate(spill):
        el = wk.select(bones=["furniture"], names=[nm])
        if el:
            c = np.mean([wk.center_model(e) for e in el], 0)
            wk.move(el, pivot=c, rotate=rot, move=mv, name="tonneau_dehors_%d" % i)
    for i, nm in enumerate(("deck_barrel_a0", "deck_barrel_m1", "deck_barrel_b1")):
        el = wk.select(bones=["furniture"], names=[nm])
        if el:
            c = np.mean([wk.center_model(e) for e in el], 0)
            wk.move(el, pivot=c, rotate=[("z", 84.0 + 7 * i), ("y", 25.0 * i - 20)], move=(-0.9 - 0.4 * i, -0.12, 0.3 - 0.4 * i), name="tonneau_pont_%d" % i)

    # ---- gouvernail arrache ; lanternes eteintes
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, 2.0, -21.7), rotate=[("z", -79.0), ("y", 34.0)], move=(2.6, 0, -1.8), name="gouvernail_arrache")
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=24)
    wk.jostle(wk.select(bones=["lanterns"]), angle=18, shift=0.04, seed=25)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    for i in range(3):
        if any(G["name"] == "tonneau_dehors_%d" % i for G in wk.groups):
            wk.drop("tonneau_dehors_%d" % i, -0.05)
    wk.drop("gouvernail_arrache", -0.1)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(260, bones=["deck", "hull", "sterncastle"], facing="up", seed=31, exclude=["boat_"])
    hull_side = wk.surface(220, bones=["hull"], facing="side", seed=32, y_range=(0.3, 8.0))
    low = wk.surface(70, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.2))
    spars = wk.surface(40, bones=["mast_main", "mast_fore", "grand_mat_abattu"], exclude=["brace_", "sail_"], facing="down", seed=34, y_range=(6.0, 30))
    rails = wk.surface(50, bones=["hull"], names=["rail_cap", "bulwark"], facing="up", seed=35, y_range=(3.0, 12))
    burnt = wk.surface(70, bones=["sterncastle"], names=["qdeck", "qgallery_roof"], facing="up", seed=36, y_range=(3.0, 12))
    burnt_side = wk.surface(40, bones=["sterncastle"], names=["castle_wall", "stern_wall", "qgallery_wall", "bulkhead"], facing="side", seed=37,
                            y_range=(3.0, 12))
    stump = wk.attach((0.0, 10.65, -7.5))

    # ---- toutes les variantes : le chateau arriere calcine (plaques de suie et de cendre), l'entrepont sombre
    sh = wk.group("wk_brulures")
    for i, (p, n) in enumerate(burnt_side[:26]):
        F = W.Details(wk, "classique")._frame(n, roll=float((p[0] * 70 + i * 37) % 180))
        s = 0.35 + 0.35 * ((p[2] * 3.3) % 1.0)
        wk.add_box(sh, p + n * (1.0 / 32 + 0.015), (s, 0.03, s * (0.6 + 0.4 * ((p[0] * 5.1) % 1.0))), F, mat="soot" if i % 3 else "ash", name="suie")
    wk.add_box(sh, (-1.6, 2.6, 2.6), (0.03, 2.0, 3.4), mat="soot", name="ombre_entrepont")

    # ---- classique : cordages et lambeaux qui pendent des mats, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:9]:
        C.rope(p, length=1.0 + 1.4 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[9:14]:
        C.rag(p, length=1.1, width=0.5)
    for p, n in rails[:6]:
        C.rope(p, length=1.3)
    for p, n in deck_top[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues hautes, varech aux pavois, balanes sur la coque noire, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:46]:
        S.algae(p, h=1.2 + 1.2 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[6:15]:
        S.algae(p, h=1.7, count=3, mat="kelp")
    for p, n in hull_side[:38]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in deck_top[46:60]:
        S.coral(p, size=0.85)
    for p, n in spars[14:19]:
        S.rag(p, length=1.2, width=0.35, mat="algae_brown")
    for p, n in deck_top[60:72]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:50]:
        J.moss(p, n, size=1.1)
    for p, n in hull_side[38:72]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[15:27] + spars[19:29]:
        J.vine(p, length=1.8 + 1.4 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[72:86]:
        J.fern(p, size=0.7)
    for p, n in deck_top[86:95]:
        J.flower(p)
    for p, n in low[5:17]:
        J.root(p, -up + n * 0.4, length=1.8)
    for p, n in deck_top[95:100]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[100:104]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux et veines lumineux, flammes spectrales (sur le chateau brule), ames, os
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[120:136]:
        M.crystal(p, size=0.85, count=3)
    M.crystal(stump, size=1.0, count=4)
    for p, n in hull_side[80:100]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.3, n=n)
    for p, n in burnt[40:46]:
        M.flame(p, size=0.45)
    for p, n in deck_top[136:141]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[141:145]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[145:155]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[29:33]:
        M.rope(p, length=1.8, mat="chain")


def spots(wk):
    """Points nommes : devant la breche de tribord (dehors), dans l'entrepont, deux points du pont principal."""
    wk.spot_ground("trou_dehors", np.array([-8.6, 1.6, 2.6]))
    wk.spot_floor("cale", np.array([-1.4, 1.6, 2.6]))
    wk.spot_floor("pont_a", np.array([-2.0, 5.2, 9.0]))
    wk.spot_floor("pont_b", np.array([-2.0, 5.2, -3.0]))


def collide(wk):
    """Coque, ponts, entrepont et cloisons, chateau arriere (pas les mats, voiles, portes, mobilier, chaloupe ni details)."""
    wk.collide(include=["hull", "deck", "sterncastle", "rooms", "bow"],
               exclude=W.NON_STRUCTURAL + ("lantern", "door", "boat_", "helm", "binnacle", "capstan", "bell", "bowsprit", "jib_boom", "dolphin",
                                           "cathead", "anchor", "ensign", "hampe", "boutdehors", "companion_rail", "qd_handrail", "gallery_rail",
                                           "upper_balcony_rail", "stern_walk_rail"))


def main():
    wk = W.Wreck("old_corsair")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
