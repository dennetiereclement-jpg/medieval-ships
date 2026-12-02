#!/usr/bin/env python3
"""Epave de la galere (1.38.0) : python3 tools/wreck/generate_wreck_galley.py [--fast]

Degats propres a la galere : echouee et couchee sur tribord (gite 12 degres), la quille enfouie ; coque trouee des deux
cotes (planches coupees), pont des rameurs creve (planches soulevees, bancs renverses), bastingage casse la ou la vergue
est tombee ; mat brise a quatre blocs du pont, sa tete couchee vers la poupe sur le dais de poupe qu'elle a enfonce (dais
affaisse, toile rouge dechiree, un poteau arrache) ; la longue vergue latine tombee en travers du bastingage de tribord,
sa voile dechiree drapee jusqu'au sol ; RAMES BRISEES (moignons aux tolets, pelles cassees couchees au sol, rames perdues,
d'autres plantees dans le sable) ; aviron de gouverne de tribord arrache au sol, celui de babord de travers ; volute de
poupe cassee et tombee ; eperon tordu ; amphores renversees, tonneau roule contre le bastingage ; lanternes eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def settle(wk):
    """Place de l'epave d'apres la COQUE seule (les rames et les avirons de tribord, plus bas que la quille apres la gite,
    souleveraient sinon toute la coque) : largeur centree sur l'ancre, quille a -bury, la proue 1.5 bloc devant l'ancre."""
    R = wk.posed.R()
    hull = np.vstack([wk.corners_model(e) for e in wk.select(bones=["hull"])]) @ R.T
    allp = wk.all_points(details=False) @ R.T
    wk.posed.offset = np.array([-(hull[:, 0].min() + hull[:, 0].max()) / 2, -hull[:, 1].min(), 1.5 - allp[:, 2].max()])
    wk.auto_offset = False


def drape(wk, ground=0.05, out=(-1.0, 0.0, 0.0)):
    """Champ de deformation : ce qui passe sous le sol du monde s'y couche (repousse vers `out`, monde)."""
    o = np.asarray(out, float)

    def f(P):
        P = np.atleast_2d(np.asarray(P, float))
        Wp = wk.world(P)
        ex = np.clip(ground - Wp[:, 1], 0, None)
        Wp[:, 1] = np.maximum(Wp[:, 1], ground + 0.03 * np.sin(Wp[:, 2] * 2.3) ** 2)
        Wp += o[None] * ex[:, None] * 0.9
        return wk.model_of_world(Wp)
    return f


def canopy_sag(P):
    """Le dais de poupe enfonce par la tete du mat : creux sous le mat (x ~ 0, z ~ -8), le coin avant de tribord tombe
    (son poteau arrache)."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    h = np.clip((P[:, 1] - 2.9) / 1.1, 0, 1)
    dz = (P[:, 2] + 8.0) / 1.8
    dx = P[:, 0] / 1.6
    bowl = np.exp(-(dz * dz + dx * dx)) * 0.7
    corner = np.clip((-P[:, 0]) / 1.9, 0, 1) * np.clip((P[:, 2] + 9.0) / 2.6, 0, 1) * 1.15
    out = P.copy()
    out[:, 1] -= (bowl + corner) * h
    out[:, 0] -= 0.12 * corner * h
    return out


def damage(wk):
    # ---- pose : couchee sur tribord (-x : le cote bas), proue un peu basse, quille et bouchain de tribord enfouis
    wk.pose(roll=12.0, pitch=-1.5, bury=0.7)
    settle(wk)

    # ---- coque : trous a tribord (le cote vu de pres) et a babord, planches coupees
    wk.hole((-2.45, 0.35, 2.6), (0.75, 0.85, 1.45), bones=["hull"], jag=0.45, seed=1)
    wk.hole((-2.3, 0.0, -5.4), (0.65, 0.7, 1.0), bones=["hull"], jag=0.5, seed=2)
    wk.hole((2.45, 0.45, -5.6), (0.8, 0.95, 1.35), bones=["hull"], jag=0.45, seed=3)
    wk.hole((2.15, 0.1, 6.6), (0.7, 0.85, 1.0), bones=["hull"], jag=0.5, seed=4)
    # bastingage de tribord casse la ou la vergue est tombee, et a babord vers la proue
    wk.hole((-2.6, 2.2, 5.6), (0.55, 0.75, 1.3), bones=["hull"], jag=0.5, seed=5)
    wk.hole((2.7, 2.3, 4.2), (0.5, 0.6, 1.0), bones=["hull"], jag=0.5, seed=6)
    # bordages arraches sur le flanc leve (babord) vers la poupe
    wk.thin(wk.select(bones=["hull"], names=["hull_p"], region=W.Box((1.6, -1.0, -9.6), (2.9, 1.2, -7.4))), keep=0.55, seed=7)
    # pont des rameurs creve a babord (planches coupees, voisines soulevees), un banc renverse
    wk.hole((1.25, 0.37, -3.2), (0.85, 0.5, 1.15), bones=["deck"], names=["deck_main"], jag=0.45, seed=8)
    near = wk.select(bones=["deck"], names=["deck_main"], region=W.Ball((1.2, 0.37, -3.2), (1.9, 0.6, 2.4)))
    wk.jostle(near[::2], angle=12, shift=0.05, lift=0.08, seed=9)
    wk.jostle(wk.select(bones=["deck"], names=["bench"], region=W.Box((-2.5, 0.0, -5.4), (2.5, 1.2, -4.4))), angle=16, shift=0.08, lift=0.05, seed=10)

    # ---- rames : brisees aux tolets (moignons), pelles cassees au sol, rames perdues, d'autres plantees dans le sable
    YAW = {"l": [14.0, 33.0, -17.0, 0, 41.0, -9.0, 0, 0], "r": [0, -27.0, 0, 18.0, 0, 0, -36.0, 0]}
    for side, sx in (("l", 1.0), ("r", -1.0)):
        for k in range(1, 9):
            bone = "oar_%s%d" % (side, k)
            mode = {"l": "BSBKSBLK", "r": "LSKBLKSL"}[side][k - 1]
            if mode == "K":
                continue          # gardee (a babord en l'air, a tribord plantee dans le sable)
            z = float(np.mean([wk.center_model(e)[2] for e in wk.select(bones=[bone])]))
            cut = 2.95 + 0.25 * ((k * 7) % 3) if mode != "S" else 3.9 + 0.3 * (k % 2)
            # la piece cassee se couche a plat sur le sol (la rame descendait de 28 degres vers l'exterieur, plus la gite)
            flat = 16.0 if side == "l" else -40.0
            g = wk.break_off([bone], at=(sx * cut, 0.8, z), normal=(sx, 0, 0), name="rame_%s%d" % (side, k), jag=0.25,
                             seed=40 + k + (10 if side == "r" else 0),
                             rotate=[("z", flat + 3.0 * ((k % 3) - 1)), ("y", YAW[side][k - 1])],
                             move=(sx * (0.4 + 0.45 * ((k * 3) % 4)), 0.0, 0.5 * ((k * 5) % 3) - 0.5))
            if mode == "L":
                wk.remove([e for e in wk.groups[g]["elems"] if e.alive])
    # le reste de la rame cassee a mi-longueur (mode S) : la pelle tombee aussi

    # ---- mat : brise a 4 blocs du pont, sa tete couchee vers la poupe sur le dais (qu'elle enfonce)
    wk.remove(wk.select(bones=["ropes", "rope_furl"]))
    wk.remove(wk.select(bones=["flag"]))
    wk.break_off(["mast"], at=(0, 3.0, 0.5), normal=(0.05, 1, 0.02), exclude=["yard"], rotate=[("x", -72.7), ("y", 2.5)], move=(0.3, -2.22, -0.8),
                 name="mat_tombe", jag=0.2, seed=11)
    canopy = wk.select(bones=["stern"], names=["canopy", "cabin_beam"])
    wk.remove(wk.select(bones=["stern"], names=["cabin_post_1", "cabin_post_base_1", "cabin_post_cap_1"]))
    wk.deform(canopy, canopy_sag, stretch=(0.5, 1.2))
    wk.hole((-0.6, 3.3, -8.3), (0.8, 0.6, 0.9), bones=["stern"], names=["canopy"], jag=0.5, seed=12, min_piece=0.15)
    wk.hole((0.25, 3.1, -6.8), (0.45, 0.6, 0.5), bones=["stern"], names=["canopy", "cabin_beam"], jag=0.4, seed=18, min_piece=0.15)
    wk.tear(bones=["stern"], names=["canopy_0", "canopy_1", "canopy_2", "canopy_3", "canopy_4", "canopy_5", "canopy_6", "canopy_7", "canopy_8",
                                     "canopy_9", "canopy_eave"], amount=0.3)

    # ---- la vergue latine tombee en travers du bastingage de tribord, sa voile dechiree drapee jusqu'au sol
    wk.thin(wk.select(bones=["sail"]), keep=0.5, seed=13)
    wk.move(wk.select(bones=["yard"]), pivot=(0.25, 10.3, 0.5), rotate=[("x", -39.0), ("y", 4.0), ("z", -63.0)], move=(-2.8, -7.45, -2.6),
            name="vergue_tombee")
    wk.freeze()
    wk.deform(wk.select(bones=["sail"]), drape(wk, 0.05, (-1, 0, 0)), stretch=(0.6, 1.3))
    wk.tear(bones=["sail"], amount=0.5)
    wk.remove(wk.select(bones=["streamer"]))

    # ---- avirons de gouverne : celui de tribord arrache au sol, celui de babord de travers
    wk.move(wk.select(bones=["rudder_s"]), pivot=(-1.5, 1.0, -9.0), rotate=[("z", 71.0), ("y", -28.0)], move=(-1.6, 0.0, -1.2), name="gouvernail_arrache")
    wk.move(wk.select(bones=["rudder_p"]), pivot=(1.45, 2.0, -8.4), rotate=[("x", 21.0), ("z", -9.0)], name="gouvernail_de_travers")
    # ---- volute de poupe cassee et tombee derriere la poupe ; eperon tordu vers le bas
    wk.break_off(["stern"], at=(0, 3.62, -10.9), normal=(0, 1, -0.35), exclude=["canopy", "cabin", "lantern", "streamer"], rotate=[("x", 118.0), ("z", 23.0)],
                 move=(0.5, 0, -1.6), name="volute_tombee", jag=0.1, seed=14)
    wk.move(wk.select(bones=["bow"], names=["ram"]), pivot=(0.0, 0.1, 9.6), rotate=[("x", 13.5), ("y", -7.0)], name="eperon_tordu")
    # ---- cargaison : amphores renversees, tonneau roule contre le bastingage de tribord
    for i, (nm, rot, mv) in enumerate([("amphora_0", [("z", 84.0), ("y", 20.0)], (-0.55, -0.12, 0.2)), ("amphora_1", [("x", 79.0), ("z", 31.0)], (-0.6, -0.1, -0.35)),
                                       ("amphora_3", [("z", 96.0), ("y", -40.0)], (-1.0, -0.08, 0.3))]):
        el = wk.select(bones=["deck"], names=[nm])
        c = np.mean([wk.center_model(e) for e in el], 0)
        wk.move(el, pivot=c, rotate=rot, move=mv, name="amphore_%d" % i)
    wk.move(wk.select(bones=["deck"], names=["barrel"]), pivot=(-1.3, 0.8, 6.2), rotate=[("z", 87.0), ("y", 15.0)], move=(-0.62, -0.18, -0.6), name="tonneau_roule")
    wk.thin(wk.select(bones=["deck"], names=["crate"]), keep=0.5, seed=15)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=16)
    wk.jostle(wk.select(bones=["lanterns"]), angle=18, shift=0.04, seed=17)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    for g in list(wk.groups):
        if g["name"].startswith("rame_") and any(e.alive for e in g["elems"]):
            wk.drop(g["name"], -0.04)
    wk.drop("gouvernail_arrache", -0.1)
    wk.drop("volute_tombee", -0.05)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(200, bones=["deck", "stern", "hull"], facing="up", seed=31)
    hull_side = wk.surface(160, bones=["hull"], facing="side", seed=32, y_range=(0.2, 3.5))
    low = wk.surface(60, bones=["hull"], facing="side", seed=33, y_range=(0.0, 0.9))
    spars = wk.surface(40, bones=["mat_tombe", "vergue_tombee", "mast", "yard"], exclude=["sail"], facing="down", seed=34, y_range=(0.8, 8))
    rails = wk.surface(40, bones=["hull"], names=["rail"], facing="up", seed=35, y_range=(1.0, 6))
    canopy = wk.surface(30, bones=["stern"], names=["canopy", "cabin_beam"], facing="down", seed=36, y_range=(1.5, 6))
    stump = wk.attach((0.0, 3.05, 0.5))

    # ---- classique : cordages et lambeaux qui pendent du mat, du dais, du bastingage ; brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:6]:
        C.rope(p, length=0.7 + 0.9 * ((p[2] * 3.7) % 1.0))
    for p, n in canopy[:5]:
        C.rag(p, length=0.9, width=0.45, mat="cloth_dirty")
    for p, n in rails[:6]:
        C.rope(p, length=1.0)
    C.rope(stump + np.array([0.0, -0.3, 0.2]), length=1.4)
    for p, n in deck_top[:5]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues sur le pont et aux bastingages, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:36]:
        S.algae(p, h=0.9 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[6:14]:
        S.algae(p, h=1.4, count=3, mat="kelp")
    for p, n in hull_side[:28]:
        S.barnacles(p, n, count=5, radius=0.35)
    for p, n in deck_top[36:46]:
        S.coral(p, size=0.7)
    for p, n in spars[6:11]:
        S.rag(p, length=1.0, width=0.3, mat="algae_brown")
    for p, n in deck_top[46:56]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:40]:
        J.moss(p, n, size=0.9)
    for p, n in hull_side[28:54]:
        J.moss(p, n, size=0.7, mat="moss_dark")
    for p, n in rails[14:24] + spars[11:19] + canopy[5:11]:
        J.vine(p, length=1.2 + 1.1 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[56:68]:
        J.fern(p, size=0.6)
    for p, n in deck_top[68:76]:
        J.flower(p)
    for p, n in low[4:14]:
        J.root(p, -up + n * 0.4, length=1.4)
    for p, n in deck_top[76:81]:
        J.fx("leaf", p + up * 1.4)
    for p, n in deck_top[81:84]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux et veines lumineux, flammes spectrales, brume, ames, os, chaines
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[100:112]:
        M.crystal(p, size=0.7, count=3)
    M.crystal(stump, size=0.9, count=4)
    for p, n in hull_side[60:76]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.1, n=n)
    for p, n in deck_top[112:116]:
        M.flame(p, size=0.38)
    for p, n in deck_top[116:121]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[121:124]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[124:132]:
        M.box(M.bone("os"), p + up * 0.06, (0.32, 0.09, 0.11), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[19:22]:
        M.rope(p, length=1.4, mat="chain")


def spots(wk):
    """Points nommes : deux points du pont des rameurs (pas de cale ou l'on tienne debout sous ce pont bas)."""
    wk.spot_floor("pont_a", np.array([-0.6, 0.9, 3.6]))
    wk.spot_floor("pont_b", np.array([-0.6, 0.9, -1.8]))


def collide(wk):
    """La coque, le pont des rameurs, la poupe et la proue (pas les rames, le mat, la vergue, la voile, le dais ni les details)."""
    wk.collide(include=["hull", "deck", "stern", "bow"],
               exclude=W.NON_STRUCTURAL + ("lantern", "canopy", "cabin_beam", "cabin_post", "figurehead", "stern_scroll", "stern_rosette", "anchor",
                                           "amphora", "barrel", "bucket", "coil", "crate", "fife", "cushion", "helm_seat", "captain", "cabin_jar",
                                           "cabin_rug", "ram"))


def main():
    wk = W.Wreck("galley")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
