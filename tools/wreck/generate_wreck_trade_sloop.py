#!/usr/bin/env python3
"""Epave du petit voilier de commerce (sloop) (1.38.0) : python3 tools/wreck/generate_wreck_trade_sloop.py [--fast]

Degats propres au sloop : echoue l'etrave la premiere (nez enfonce, gite 17 degres sur tribord), l'etrave EVENTREE a tribord
(bordages bleus enfonces, planches coupees et soulevees) ; le mat tient debout mais son mat de fleche est casse et tombe au
sol ; la corne a glisse le long du mat, la grand-voile AFFALEE en tas sur la bome, et la bome a pivote par-dessus le
plat-bord de tribord, son bout au sol ; beaupre casse en son milieu, son bout pendant, le foc arrache (lambeaux) ;
CARGAISON RENVERSEE : tonneaux et caisses tombes par-dessus bord au sol, une caisse eventree, la cargaison de l'arriere
glissee contre le plat-bord ; panneau de cale arrache ; gouvernail arrache au sol ; coque trouee a babord, bordages
arraches ; cordages arraches, lanternes eteintes. L'epave fantome (sloop fantome) a la meme geometrie.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def settle(wk):
    """Place d'apres la COQUE seule (le gouvernail et l'etrave descendent sous la quille) : largeur centree sur l'ancre,
    quille a -bury, la proue 1.5 bloc devant l'ancre."""
    R = wk.posed.R()
    hull = np.vstack([wk.corners_model(e) for e in wk.select(bones=["hull"])]) @ R.T
    allp = wk.all_points(details=False) @ R.T
    wk.posed.offset = np.array([-(hull[:, 0].min() + hull[:, 0].max()) / 2, -hull[:, 1].min(), 1.5 - allp[:, 2].max()])
    wk.auto_offset = False


def heap(P):
    """La grand-voile affalee : sa toile tombe en tas sur la bome (y ~ 3.3), plissee."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    h = np.clip(P[:, 1] - 3.3, 0, None)
    out = P.copy()
    out[:, 1] = 3.55 + h * 0.13 + 0.12 * np.sin(P[:, 2] * 1.9 + h * 1.3)
    out[:, 0] = P[:, 0] * 0.6 + 0.32 * np.sin(h * 1.7 + P[:, 2] * 0.8) - 0.1
    return out


def damage(wk):
    # ---- pose : nez enfonce (echoue l'etrave la premiere), couche sur tribord, quille enfouie
    wk.pose(roll=17.0, pitch=2.2, bury=0.8)
    settle(wk)

    # ---- etrave eventree a tribord : bordages enfonces et souleves autour ; trous a babord et a tribord vers l'arriere
    wk.hole((-1.65, 0.55, 5.4), (0.75, 1.05, 1.5), bones=["hull"], jag=0.5, seed=1)
    wk.jostle(wk.select(bones=["hull"], region=W.Ball((-1.6, 0.6, 5.4), (1.0, 1.6, 2.4)))[::2], angle=16, shift=0.08, seed=2)
    wk.hole((2.3, 0.6, -2.4), (0.7, 0.9, 1.3), bones=["hull"], jag=0.45, seed=3)
    wk.hole((-2.2, 0.1, -4.4), (0.6, 0.7, 0.9), bones=["hull"], jag=0.5, seed=4)
    wk.hole((2.3, 2.6, 3.0), (0.5, 0.6, 1.0), bones=["hull"], jag=0.5, seed=5)
    wk.thin(wk.select(bones=["hull"], region=W.Box((1.6, -1.0, -7.4), (2.6, 1.6, -4.6))), keep=0.6, seed=6)
    # pont : panneau de cale arrache, planches soulevees vers l'etrave
    wk.jostle(wk.select(bones=["deck"], names=["hatch_grating"]), angle=35, shift=0.25, lift=0.2, seed=7)
    wk.hole((-0.9, 0.7, 4.6), (0.65, 0.4, 0.9), bones=["deck"], names=["deck"], jag=0.45, seed=8)

    # ---- mat de fleche casse a la hune, tombe au sol a tribord ; cordages qui y montaient retires
    def high(e):
        return wk.corners_model(e)[:, 1].max() > 9.6
    wk.remove(wk.select(bones=["ropes", "rope_furl", "rope_slack"], fn=high))
    wk.thin(wk.select(bones=["ropes", "rope_furl"]), keep=0.5, seed=9)
    wk.break_off(["mast"], at=(0, 10.25, 1.2), normal=(0, 1, 0), exclude=["sail_main", "gaff", "jaws", "hoop", "boom"],
                 rotate=[("z", 101.0), ("y", -24.0)], move=(-2.4, 0, -1.2), name="fleche_tombee", jag=0.18, seed=10)

    # ---- grand-voile affalee en tas sur la bome, la corne glissee dessus ; puis la bome pivote par-dessus tribord
    wk.thin(wk.select(bones=["sail_main"]), keep=0.85, seed=11)
    wk.deform(wk.select(bones=["sail_main"]), heap, stretch=(0.35, 1.2))
    gaff = wk.select(bones=["mast"], names=["gaff"]) + [e for e in wk.select(bones=["mast"], names=["jaws"]) if wk.center_model(e)[1] > 6]
    hoops = wk.select(bones=["mast"], names=["hoop"])
    wk.remove(hoops[::2])
    boom = wk.select(bones=["mast"], names=["boom"]) + [e for e in wk.select(bones=["mast"], names=["jaws"]) if wk.center_model(e)[1] <= 6]
    sail = wk.select(bones=["sail_main"])
    # la corne (et ses machoires) couchee sur le tas de toile, parallele a la bome
    gi = wk.move(gaff, pivot=(0.0, 10.3, 1.15), rotate=[("x", -10.7), ("z", 4.0)], move=(0.3, -5.6, -0.4), name="wk_corne")
    gaff = [e for e in wk.groups[gi]["elems"] if e.alive]
    # tout l'ensemble (bome, toile, corne) pivote autour du vit-de-mulet : par-dessus le plat-bord de tribord, son bout au sol
    wk.move(boom + sail + gaff, pivot=(0.0, 3.1, 1.2), rotate=[("y", 58.0), ("z", 7.0)], name="bome_tombee")
    wk.tear(bones=["sail_main"], amount=0.38)

    # ---- beaupre casse en son milieu, son bout pend ; le foc arrache, il en reste des lambeaux
    wk.thin(wk.select(bones=["sail_jib"]), keep=0.3, seed=12)
    wk.break_off(["bow"], at=(0, 4.3, 9.4), normal=(0, 0.15, 1), exclude=["stem", "bitt", "windlass", "coil", "knighthead", "gammon", "sail_jib"],
                 rotate=[("x", 63.0), ("z", -9.0)], name="beaupre_pendant", jag=0.15, seed=13)
    wk.remove(wk.select(bones=["sail_jib"], fn=lambda e: wk.center_model(e)[1] > 3.6))
    wk.tear(bones=["sail_jib"], amount=0.55)

    # ---- cargaison renversee : tonneaux et caisses passes par-dessus bord (tribord), une caisse eventree, glissements
    spill = [("barrel_1", [("x", 88.0), ("y", 30.0)], (-2.9, -1.2, 0.6)), ("barrel_2", [("z", 84.0), ("y", -55.0)], (-2.2, -1.3, 2.6)),
             ("crate_3", [("y", 33.0), ("z", 21.0)], (-4.0, -1.1, 3.4)), ("barrel_0", [("x", 91.0), ("y", -12.0)], (-2.25, 0.1, -0.5)),
             ("crate_2", [("y", -17.0), ("z", 6.0)], (-1.2, -0.03, 0.15)), ("sack", [("z", 74.0), ("x", 20.0)], (0.3, -1.05, 0.4))]
    for nm, rot, mv in spill:
        el = wk.select(bones=["cargo"], names=[nm])
        if nm == "crate_2":
            el += wk.select(bones=["cargo"], names=["chest"])
        c = np.mean([wk.center_model(e) for e in el], 0)
        wk.move(el, pivot=c, rotate=rot, move=mv, name="cargo_" + nm)
    wk.jostle(wk.select(bones=["cargo"], names=["crate_4"]), angle=40, shift=0.2, lift=0.1, seed=14)

    # ---- gouvernail arrache, au sol derriere la poupe ; lanternes eteintes
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, 0.5, -7.9), rotate=[("z", -82.0), ("y", 37.0)], move=(1.9, 0, -1.6), name="gouvernail_arrache")
    wk.thin(wk.select(bones=["lanterns"]), keep=0.67, seed=15)
    wk.jostle(wk.select(bones=["lanterns"]), angle=20, shift=0.03, seed=16)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    wk.drop("fleche_tombee", -0.05)
    wk.drop("gouvernail_arrache", -0.1)
    for nm in ("barrel_1", "barrel_2", "crate_3"):
        wk.drop("cargo_" + nm, -0.04)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(180, bones=["deck", "hull", "cargo"], facing="up", seed=31)
    hull_side = wk.surface(150, bones=["hull"], facing="side", seed=32, y_range=(0.2, 4.0))
    low = wk.surface(50, bones=["hull"], facing="side", seed=33, y_range=(0.0, 0.9))
    spars = wk.surface(30, bones=["mast", "bome_tombee", "beaupre_pendant"], exclude=["sail"], facing="down", seed=34, y_range=(1.0, 11))
    rails = wk.surface(40, bones=["hull"], facing="up", seed=35, y_range=(1.6, 6))
    top = wk.attach((0.0, 10.3, 1.2))

    # ---- classique : cordages qui pendent du mat et de la bome, lambeaux, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:7]:
        C.rope(p, length=0.8 + 1.0 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[7:10]:
        C.rag(p, length=0.9, width=0.4)
    for p, n in rails[:5]:
        C.rope(p, length=1.0)
    C.rope(top + np.array([0.15, -0.2, 0.0]), length=2.2)
    for p, n in deck_top[:4]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues, balanes sur la coque bleue, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:32]:
        S.algae(p, h=0.9 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[5:12]:
        S.algae(p, h=1.4, count=3, mat="kelp")
    for p, n in hull_side[:26]:
        S.barnacles(p, n, count=5, radius=0.35)
    for p, n in deck_top[32:41]:
        S.coral(p, size=0.7)
    for p, n in spars[10:14]:
        S.rag(p, length=1.0, width=0.3, mat="algae_brown")
    for p, n in deck_top[41:50]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes (du mat et de la bome), fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:36]:
        J.moss(p, n, size=0.85)
    for p, n in hull_side[26:50]:
        J.moss(p, n, size=0.65, mat="moss_dark")
    for p, n in rails[12:20] + spars[14:22]:
        J.vine(p, length=1.2 + 1.2 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[50:60]:
        J.fern(p, size=0.6)
    for p, n in deck_top[60:67]:
        J.flower(p)
    for p, n in low[4:12]:
        J.root(p, -up + n * 0.4, length=1.3)
    for p, n in deck_top[67:72]:
        J.fx("leaf", p + up * 1.4)
    for p, n in deck_top[72:75]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux et veines lumineux, flammes spectrales, brume, ames, os, chaines
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[90:101]:
        M.crystal(p, size=0.65, count=3)
    M.crystal(top, size=0.8, count=4)
    for p, n in hull_side[55:71]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.0, n=n)
    for p, n in deck_top[101:105]:
        M.flame(p, size=0.36)
    for p, n in deck_top[105:110]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[110:113]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[113:120]:
        M.box(M.bone("os"), p + up * 0.06, (0.32, 0.09, 0.11), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[22:25]:
        M.rope(p, length=1.4, mat="chain")

    # ---- epave fantome (sloop fantome) : brume et ames qui s'en echappent
    F = wk.variant("fantome")
    for p, n in deck_top[120:126]:
        F.fx("mist", p + up * 0.3)
    for p, n in deck_top[126:130]:
        F.fx("soul", p + up * 0.8)


def spots(wk):
    """Points nommes : deux points du pont (sous ce pont, la cale est trop basse pour s'y tenir debout)."""
    wk.spot_floor("pont_a", np.array([-0.4, 1.0, 2.2]))
    wk.spot_floor("pont_b", np.array([-0.4, 1.0, -2.6]))


def collide(wk):
    """La coque, le pont, l'etrave et l'etambot (pas le mat, la bome, le beaupre, les voiles, la cargaison ni les details)."""
    wk.collide(include=["hull", "deck", "bow", "stern"],
               exclude=W.NON_STRUCTURAL + ("lantern", "bowsprit", "gammon", "windlass", "coil", "bitt", "hatch_grating", "beaupre"))


def main():
    wk = W.Wreck("trade_sloop")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
