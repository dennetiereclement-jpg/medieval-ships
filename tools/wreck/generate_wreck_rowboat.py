#!/usr/bin/env python3
"""Epave de la petite barque (1.38.0) : python3 tools/wreck/generate_wreck_rowboat.py [--fast]

Degats propres a la barque : echouee et a moitie enfouie dans le sable (gite 21 degres sur tribord, la proue plus basse,
le fond et tout le flanc de tribord sous le sol) ; FENDUE en deux en travers vers l'arriere (la poupe s'est detachee,
tournee et affaissee : une breche en V dont les bordages et la quille sont eclates) ; longue fente le long des bordages
de babord (le flanc leve), bordages arraches ou souleves, banc de nage casse et banc arriere de travers, tolets arraches ;
la rame de babord BRISEE (le moignon reste dans son tolet, la pelle git dans le sable), la rame de tribord tombee et a
moitie enfouie le long de la coque, le cordage love deroule.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def flat(wk, steps):
    """Rotation (modele) d'une piece tombee qui donne, apres la gite de l'epave, l'orientation `steps` par rapport au navire
    droit (une rame couchee a plat sur le sol)."""
    return wk.posed.R().T @ W.steps_rot(steps)


def damage(wk):
    # ---- pose : couchee sur tribord (-x en bas), la proue enfoncee, le fond et le flanc de tribord dans le sable
    wk.pose(roll=21.0, pitch=-5.0, bury=0.8)

    # ---- la barque fendue en deux : la poupe se detache (coupe un peu oblique), pivote sur sa charniere de tribord,
    # s'ouvre en V du cote de babord, s'affaisse et se couche un peu plus
    wk.break_off(["hull", "fittings", "detail"], at=(0.0, 0.5, -1.05), normal=(0.22, 0.0, -1.0),
                 pivot=(-1.05, -0.2, -1.05), rotate=[("y", 11.5), ("x", -4.5), ("z", 5.5)], move=(0.05, -0.08, -0.12),
                 name="poupe_fendue", jag=0.45, seed=1)
    # ---- longue fente dans les bordages de babord (le flanc leve), du milieu vers la proue, et un trou sous l'etrave
    wk.hole((1.02, 0.35, 0.55), (0.32, 0.26, 1.15), bones=["hull"], jag=0.5, seed=2, min_piece=0.12)
    wk.hole((0.55, -0.15, 1.75), (0.4, 0.3, 0.45), bones=["hull"], jag=0.5, seed=3, min_piece=0.12)
    # bordages arraches et souleves sur le flanc leve
    wk.thin(wk.select(bones=["hull"], names=["strake_p"], region=W.Box((0.6, 0.7, -0.9), (1.3, 1.5, 0.2))), keep=0.55, seed=4)
    wk.jostle(wk.select(bones=["hull"], names=["strake_p"], region=W.Box((0.6, -0.1, -0.9), (1.3, 1.5, 2.4)))[::3],
              angle=9, shift=0.03, lift=0.04, seed=5)
    # ---- le banc de nage du milieu casse, les tolets et quelques membrures arraches
    wk.hole((0.0, 0.85, 0.35), (0.22, 0.4, 0.4), bones=["fittings"], names=["thwart"], jag=0.5, seed=6, min_piece=0.1)
    wk.thin(wk.select(bones=["fittings"], names=["pin_"]), keep=0.4, seed=7)
    wk.thin(wk.select(bones=["fittings"], names=["riser_p", "knee_"]), keep=0.7, seed=8)
    # ---- le cordage love s'est defait (des tours arraches)
    wk.thin(wk.select(bones=["detail"], names=["rope_coil", "rope_turn"]), keep=0.6, seed=9)
    # ---- la rame de babord brisee : le moignon reste dans le tolet, la pelle tombe dans le sable, de travers
    wk.break_off(["oars_left"], at=(1.75, 0.0, 0.35), normal=(1.0, 0.0, 0.0), rotate=flat(wk, [("z", 22.5), ("y", -31.5)]),
                 move=(0.3, 0.0, 0.9), name="rame_brisee", jag=0.5, seed=10)
    # ---- la rame de tribord est tombee le long de la coque, a moitie enfouie dans le sable
    wk.move(wk.select(bones=["oars_right"]), pivot=(-1.2, 0.8, 0.35), rotate=flat(wk, [("z", -18.5), ("y", 63.0)]), move=(-0.5, 0.0, 0.4),
            name="rame_tombee")
    wk.drop("rame_brisee", -0.03)
    wk.drop("rame_tombee", -0.09)


def cursed(wk):
    """La variante maudite (une seule, aux couleurs necrotiques : violet)."""
    M = wk.variant("maudite")
    M.colour = "necrotique"
    return M


def details(wk):
    up = wk.up()
    inside = wk.surface(90, bones=["hull", "fittings"], facing="up", seed=31)
    side = wk.surface(90, bones=["hull"], facing="side", seed=32, y_range=(0.05, 1.6))
    rim = wk.surface(40, bones=["fittings"], names=["gunwale"], facing="up", seed=33)
    under = wk.surface(30, bones=["fittings", "hull"], facing="down", seed=34, y_range=(0.25, 2.0))

    # ---- classique : cordages qui pendent du plat-bord, lambeau, brume, gouttes
    C = wk.variant("classique")
    for p, n in rim[:4]:
        C.rope(p, length=0.5 + 0.4 * ((p[2] * 3.7) % 1.0))
    for p, n in under[:2]:
        C.rag(p, length=0.45, width=0.25)
    for p, n in inside[6:9]:
        C.fx("mist", p + up * 0.3)
    for p, n in side[:3]:
        C.fx("drip", p)

    # ---- sous-marine : algues, balanes sur les bordages, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in inside[9:27]:
        S.algae(p, h=0.55 + 0.5 * ((p[2] * 7) % 1.0), count=2, spread=0.15)
    for p, n in rim[4:8]:
        S.algae(p, h=0.8, count=2, mat="kelp", spread=0.12)
    for p, n in side[3:21]:
        S.barnacles(p, n, count=4, radius=0.22)
    for p, n in inside[27:31]:
        S.coral(p, size=0.42)
    for p, n in inside[31:35]:
        S.fx("bubble", p + up * 0.15)

    # ---- jungle : mousse, lianes, fougeres, fleurs, racines
    J = wk.variant("jungle")
    for p, n in inside[9:28]:
        J.moss(p, n, size=0.34)
    for p, n in side[21:36]:
        J.moss(p, n, size=0.28, mat="moss_dark")
    for p, n in rim[8:13]:
        J.vine(p, length=0.6 + 0.4 * ((p[0] * 5.3) % 1.0))
    for p, n in inside[28:34]:
        J.fern(p, size=0.42)
    for p, n in inside[34:38]:
        J.flower(p)
    for p, n in [q for q in side if wk.world(q[0])[1] < 0.45][:6]:
        J.root(p, -up + n * 0.5, length=0.6)
    J.fx("leaf", inside[38][0] + up * 1.2)
    for p, n in inside[39:41]:
        J.fx("insect", p + up * 0.4)

    # ---- maudite (necrotique) : cristaux qui percent le fond par la fente, veines sur les bordages, flammes, ossements
    M = cursed(wk)
    for p, n in inside[41:47]:
        M.crystal(p, size=0.5, count=3)
    for p, n in side[42:52]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=0.6, n=n)
    for p, n in inside[47:49]:
        M.flame(p, size=0.3)
    M.fx("mist", inside[49][0] + up * 0.3)
    M.fx("soul", inside[50][0] + up * 0.6)
    for p, n in inside[51:55]:
        M.box(M.bone("os"), p + up * 0.06, (0.3, 0.08, 0.1), up, "bone", "os", roll=float((p[0] * 50) % 180))
    M.box(M.bone("crane"), inside[55][0] + up * 0.11, (0.2, 0.2, 0.22), up, "skull", "crane", roll=33.0)
    for p, n in rim[13:16]:
        M.rope(p, length=0.7, mat="chain")


def collide(wk):
    """La coque et les bancs (pas les rames, le cordage ni les details)."""
    wk.collide(include=["hull", "fittings", "poupe_fendue"], exclude=W.NON_STRUCTURAL + ("pin_", "rope_", "band_", "strap_", "oar"))


def spots(wk):
    """Deux points du flanc de tribord couche (le cote bas), le long de la barque : entre les bancs, un banc de 0,75 bloc
    barrait le chemin (le joueur ne pouvait pas l'enjamber). Points du repere monde du decor (face au sud), choisis par une
    simulation de marche sur les boites de collision (joueur 0,6 x 1,8, marche de 0,6) : 3,2 blocs praticables."""
    wk.spot("pont_a", (-1.2, 1.25, 0.6))
    wk.spot("pont_b", (-1.2, 0.5, -2.6))


def main():
    wk = W.Wreck("rowboat")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
