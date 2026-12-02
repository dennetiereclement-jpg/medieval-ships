#!/usr/bin/env python3
"""Epave de la galere rouge (drakkar) (1.38.0) : python3 tools/wreck/generate_wreck_medieval_galley.py [--fast]

Degats propres au drakkar : echoue et couche sur tribord (gite 14 degres), l'etrave un peu relevee, la quille enfouie ;
la TETE DE DRAGON de la proue arrachee au cou et tombee au sol devant l'etrave, la volute de la queue de poupe cassee ;
le mat brise au ras du pont et abattu par-dessus le plat-bord de tribord (casse sous lui), sa tete au sol ; la vergue
tombee au pied du mat et la voile rayee rouge et blanc etalee a plat sur le sol, dechiree ; boucliers arraches (beaucoup
manquent, quelques-uns tombes au sol et sur le pont) ; rames brisees (moignons aux sabords, rames cassees au sol, rames
perdues) ; coque trouee des deux cotes (planches coupees), bordages arraches, pont creve ; aviron de gouverne arrache au
sol ; tonneaux renverses ; lanternes eteintes. L'epave fantome (drakkar fantome) a la meme geometrie.
"""
import re
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
SHIELD = re.compile(r"shield_(?:rim_|boss_top_|boss_)?([ps])(\d+)")


def settle(wk):
    """Place d'apres la COQUE seule (les rames de tribord, plus basses que la quille apres la gite, souleveraient sinon la
    coque) : largeur centree sur l'ancre, quille a -bury, la proue 1.5 bloc devant l'ancre."""
    R = wk.posed.R()
    hull = np.vstack([wk.corners_model(e) for e in wk.select(bones=["hull"])]) @ R.T
    allp = wk.all_points(details=False) @ R.T
    wk.posed.offset = np.array([-(hull[:, 0].min() + hull[:, 0].max()) / 2, -hull[:, 1].min(), 1.5 - allp[:, 2].max()])
    wk.auto_offset = False


def group_elems(wk, name):
    return [e for e in wk.groups[[G["name"] for G in wk.groups].index(name)]["elems"] if e.alive]


def shield(wk, side, k):
    return wk.select(bones=["shields"], fn=lambda e: (lambda m: m is not None and m.group(1) == side and int(m.group(2)) == k)(SHIELD.match(e.name)))


def damage(wk):
    # ---- pose : couche sur tribord (-x : le cote bas), l'etrave un peu relevee, quille et bouchain de tribord enfouis
    wk.pose(roll=14.0, pitch=-2.5, bury=0.75)
    settle(wk)

    # ---- coque : trous a tribord (le cote vu de pres) et a babord, planches coupees ; plat-bord casse sous le mat abattu
    wk.hole((-2.35, 0.35, 4.6), (0.75, 0.9, 1.6), bones=["hull"], jag=0.45, seed=1)
    wk.hole((-2.2, 0.1, -6.2), (0.65, 0.75, 1.1), bones=["hull"], jag=0.5, seed=2)
    wk.hole((2.4, 0.5, -3.4), (0.8, 1.0, 1.5), bones=["hull"], jag=0.45, seed=3)
    wk.hole((2.1, 0.3, 8.4), (0.7, 0.8, 1.1), bones=["hull"], jag=0.5, seed=4)
    wk.hole((-2.55, 1.85, 0.55), (0.6, 0.55, 0.85), bones=["hull"], jag=0.5, seed=5)
    wk.hole((2.55, 2.2, 5.0), (0.5, 0.6, 1.1), bones=["hull"], jag=0.5, seed=6)
    wk.thin(wk.select(bones=["hull"], names=["hull_p", "band_p"], region=W.Box((1.4, -1.0, -11.0), (2.8, 1.5, -8.0))), keep=0.55, seed=7)
    # pont creve a babord, planches et bancs voisins souleves
    wk.hole((1.2, 0.4, 2.6), (0.8, 0.5, 1.2), bones=["deck"], names=["deck"], jag=0.45, seed=8)
    wk.jostle(wk.select(bones=["deck"], names=["deck", "bench"], region=W.Ball((1.1, 0.5, 2.6), (1.8, 0.7, 2.4)))[::2], angle=13, shift=0.05, lift=0.08, seed=9)

    # ---- boucliers : beaucoup arraches, quelques-uns tombes au sol (des deux cotes) et sur le pont
    for side, ks in (("p", (1, 5, 8, 12)), ("s", (2, 6, 9, 13))):
        for k in ks:
            wk.remove(shield(wk, side, k))
    fallen = [("p", 4, (3.4, 0.0, -4.9), [("z", -90.0), ("y", 23.0)]), ("p", 11, (3.7, 0.0, 6.6), [("z", -84.0), ("y", -41.0)]),
              ("s", 3, (-4.3, 0.0, 7.4), [("z", 87.0), ("y", 31.0)]), ("s", 10, (-4.7, 0.0, -3.0), [("z", 93.0), ("y", -17.0)]),
              ("p", 7, (0.7, 1.15, -6.0), [("z", -79.0), ("y", 33.0)])]
    for side, k, dest, rot in fallen:
        el = shield(wk, side, k)
        c = np.mean([wk.center_model(e) for e in el], 0)
        wk.move(el, pivot=c, rotate=rot, move=np.asarray(dest) - c, name="bouclier_%s%d" % (side, k))

    # ---- rames : brisees aux sabords, cassees au sol, perdues ; celles de tribord ecrasees sous la coque
    YAW = {"p": [12.0, 0, -21.0, 34.0, 0, -8.0, 27.0, 0, -33.0, 0, 15.0, 0], "s": [0, -24.0, 0, 19.0, 0, 0, -37.0, 0, 11.0, 0, -15.0, 0]}
    MODE = {"p": "BKSLBKSBLKBS", "s": "LBKSLBLKSBLK"}
    for side, sx, tag in (("p", 1.0, "l"), ("s", -1.0, "r")):
        for k in range(1, 13):
            mode = MODE[side][k - 1]
            if mode == "K":
                continue
            bone = "oar_%s%d" % (tag, k)
            z = float(np.mean([wk.center_model(e)[2] for e in wk.select(bones=[bone])]))
            cut = 2.85 + 0.2 * ((k * 7) % 3) if mode != "S" else 3.7 + 0.3 * (k % 2)
            flat = 16.0 if side == "p" else -42.0
            g = wk.break_off([bone], at=(sx * cut, 0.6, z), normal=(sx, 0, 0), name="rame_%s%d" % (tag, k), jag=0.25,
                             seed=40 + k + (20 if side == "s" else 0), rotate=[("z", flat + 3.0 * ((k % 3) - 1)), ("y", YAW[side][k - 1])],
                             move=(sx * (0.4 + 0.45 * ((k * 3) % 4)), 0.0, 0.5 * ((k * 5) % 3) - 0.5))
            if mode == "L":
                wk.remove([e for e in wk.groups[g]["elems"] if e.alive])

    # ---- tete de dragon : arrachee au cou, tombee au sol devant l'etrave (cote tribord), la gueule de cote
    wk.break_off(["bow"], at=(0, 5.6, 13.7), normal=(0, 1, 0.2), rotate=[("x", 104.0), ("z", 71.0), ("y", -18.0)], move=(-1.3, 0.0, 0.7),
                 name="tete_dragon", jag=0.18, seed=11)
    # ---- queue de poupe : la volute cassee, tombee au sol a babord derriere la poupe
    wk.break_off(["stern"], at=(0, 4.2, -12.4), normal=(0, 1, 0.15), exclude=["rudder"], rotate=[("z", -96.0), ("y", 24.0)], move=(2.4, 0, -1.4),
                 name="volute_tombee", jag=0.12, seed=12)

    # ---- mat : brise au ras du pont, abattu par-dessus le plat-bord de tribord, sa tete au sol
    wk.remove(wk.select(bones=["ropes", "rope_furl", "flag"]))
    wk.break_off(["mast"], at=(0, 1.75, 0.6), normal=(0.05, 1, 0.03), exclude=["brace_yard", "sail"], rotate=[("z", 86.6), ("y", 6.0)],
                 move=(0.0, 0.18, 0.0), name="mat_abattu", jag=0.2, seed=13)
    # ---- vergue et voile : tombees au pied de la tete du mat, la voile etalee a plat sur le sol (vers la coque), dechiree
    wk.thin(wk.select(bones=["sail"]), keep=0.8, seed=14)
    yc = np.array([0.2, 12.0, 0.82])
    g = wk.move(wk.select(bones=["brace_yard"]), pivot=yc, rotate=[("y", 47.9), ("z", 90.0), ("x", 2.5), ("z", -14.0)], name="voile_au_sol")
    wk.freeze()
    mast = group_elems(wk, "mat_abattu")
    pts = np.vstack([wk.corners_model(e) for e in mast])
    head = pts[np.argmin(pts[:, 0])]
    target = wk.model_of_world(wk.world(head) * np.array([1, 0, 1]) + np.array([0, 0.3, 0])) + np.array([-0.4, 0, 0])
    G = wk.groups[g]
    Rg, _ = wk._group_eff(g)
    for e in G["elems"]:
        e.t = e.t + Rg.T @ W.to_bb(target - yc)
    wk.tear(bones=["sail"], amount=0.42)

    # ---- aviron de gouverne arrache, couche au sol a tribord ; tonneaux renverses ; lanternes eteintes
    wk.move(wk.select(bones=["rudder"]), pivot=(-1.3, 1.5, -11.2), rotate=[("z", 74.0), ("y", -31.0)], move=(-1.7, 0, -0.8), name="gouvernail_arrache")
    for i, (nm, rot, mv) in enumerate([("barrel_1", [("z", 88.0), ("y", 25.0)], (-0.55, -0.15, -0.6)), ("barrel_0", [("x", 86.0), ("y", 40.0)], (-0.9, -0.12, 0.7))]):
        el = wk.select(bones=["deck"], names=[nm])
        c = np.mean([wk.center_model(e) for e in el], 0)
        wk.move(el, pivot=c, rotate=rot, move=mv, name="tonneau_%d" % i)
    wk.jostle(wk.select(bones=["deck"], names=["chest_lid"]), angle=25, shift=0.03, seed=15)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=16)
    wk.jostle(wk.select(bones=["lanterns"]), angle=18, shift=0.04, seed=17)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    for G in list(wk.groups):
        if G["name"].startswith("rame_") and any(e.alive for e in G["elems"]):
            wk.drop(G["name"], -0.04)
    wk.drop("tete_dragon", -0.2)
    wk.drop("volute_tombee", -0.08)
    wk.drop("gouvernail_arrache", -0.08)
    wk.drop("voile_au_sol", -0.02)
    for side, k in (("p", 4), ("p", 11), ("s", 3), ("s", 10)):
        wk.drop("bouclier_%s%d" % (side, k), -0.03)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(220, bones=["deck", "hull"], facing="up", seed=31)
    hull_side = wk.surface(170, bones=["hull"], facing="side", seed=32, y_range=(0.2, 4.5))
    low = wk.surface(60, bones=["hull"], facing="side", seed=33, y_range=(0.0, 0.9))
    spars = wk.surface(30, bones=["mat_abattu"], facing="down", seed=34, y_range=(0.4, 6))
    rails = wk.surface(50, bones=["hull"], names=["gunwale"], facing="up", seed=35, y_range=(1.0, 7))
    dragon = wk.surface(20, bones=["tete_dragon", "bow", "stern"], facing="up", seed=36)
    stump = wk.attach((0.0, 1.8, 0.6))

    # ---- classique : cordages qui pendent du plat-bord et du mat, lambeaux, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:5]:
        C.rope(p, length=0.6 + 0.8 * ((p[2] * 3.7) % 1.0))
    for p, n in rails[:8]:
        C.rope(p, length=1.0 + 0.5 * ((p[2] * 2.3) % 1.0))
    for p, n in rails[8:12]:
        C.rag(p, length=0.8, width=0.4)
    for p, n in deck_top[:5]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues, varech aux plats-bords, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:40]:
        S.algae(p, h=0.9 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[12:22]:
        S.algae(p, h=1.5, count=3, mat="kelp")
    for p, n in hull_side[:32]:
        S.barnacles(p, n, count=5, radius=0.35)
    for p, n in deck_top[40:50] + dragon[:4]:
        S.coral(p, size=0.7)
    for p, n in spars[5:9]:
        S.rag(p, length=0.9, width=0.3, mat="algae_brown")
    for p, n in deck_top[50:60]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:44]:
        J.moss(p, n, size=0.9)
    for p, n in hull_side[32:60]:
        J.moss(p, n, size=0.7, mat="moss_dark")
    for p, n in rails[22:34] + spars[9:15]:
        J.vine(p, length=1.2 + 1.1 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[60:72]:
        J.fern(p, size=0.6)
    for p, n in deck_top[72:80] + dragon[4:8]:
        J.flower(p)
    for p, n in low[4:14]:
        J.root(p, -up + n * 0.4, length=1.4)
    for p, n in deck_top[80:85]:
        J.fx("leaf", p + up * 1.4)
    for p, n in deck_top[85:88]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux et veines lumineux, flammes spectrales, brume, ames, os, chaines
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[100:113]:
        M.crystal(p, size=0.7, count=3)
    M.crystal(stump, size=0.9, count=4)
    for p, n in dragon[8:11]:
        M.crystal(p, size=0.6, count=3)
    for p, n in hull_side[60:78]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.1, n=n)
    for p, n in deck_top[113:117]:
        M.flame(p, size=0.38)
    for p, n in deck_top[117:122]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[122:125]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[125:133]:
        M.box(M.bone("os"), p + up * 0.06, (0.32, 0.09, 0.11), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in rails[34:37]:
        M.rope(p, length=1.4, mat="chain")

    # ---- epave fantome (drakkar fantome) : brume et ames qui s'en echappent
    F = wk.variant("fantome")
    for p, n in deck_top[133:139]:
        F.fx("mist", p + up * 0.3)
    for p, n in deck_top[139:143]:
        F.fx("soul", p + up * 0.8)


def spots(wk):
    """Points nommes : deux points du pont (pas de cale ou l'on tienne debout sous ce pont bas)."""
    wk.spot_floor("pont_a", np.array([-0.5, 0.9, 5.6]))
    wk.spot_floor("pont_b", np.array([-0.5, 0.9, -4.0]))


def collide(wk):
    """La coque, le pont et les bancs, l'etrave et l'etambot (pas les rames, le mat, la voile, les boucliers ni les details)."""
    wk.collide(include=["hull", "deck", "bow", "stern"],
               exclude=W.NON_STRUCTURAL + ("lantern", "shield", "barrel", "coil", "chest", "helm_stool", "oar", "rudder", "dragon_bow_head",
                                           "tete_dragon", "volute"))


def main():
    wk = W.Wreck("medieval_galley")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
