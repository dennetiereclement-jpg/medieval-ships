#!/usr/bin/env python3
"""Epave du dirigeable steampunk (pilote 1.38.0) : python3 tools/wreck/generate_wreck_steampunk_airship.py [--fast]

Degats propres au dirigeable : tombe et pose au sol, nacelle inclinee, son avant ecrase (bordages tasses et souleves,
eventree a babord), enveloppe CREVEE et AFFAISSEE (le ballon se vide : ecrasee sur la nacelle, drapee sur les flancs
jusqu'au sol, plissee, dechiree de grands trous et de trous alpha dans sa toile), filet et suspentes detendus et en partie
arraches, empennage casse (aileron superieur arrache et tombe au sol, aileron de tribord plie), helice tordue (pales
vrillees et courbees, une pale arrachee au sol), cheminee d'echappement tordue, lanternes eteintes et tombees.
"""
import math
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def collapse(P):
    """Le ballon qui se vide : sa toile s'ecrase sur la nacelle, retombe sur les flancs jusqu'au sol, s'affaisse au milieu
    entre l'avant et l'arriere (la structure a cede), se couche un peu vers babord (+x), se plisse."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    y0 = 3.7
    h = np.maximum(P[:, 1] - y0, 0.0)
    r = np.clip(np.abs(P[:, 0]) / 4.6, 0, 1.2)
    u = np.clip(P[:, 2] / 10.8, -1.2, 1.2)
    mid = 1 - np.minimum(1, u * u)
    out = P.copy()
    out[:, 1] = y0 + h * 0.30 - 3.9 * r ** 2 - 1.4 * mid * (1 - 0.6 * r) + 0.5 * np.maximum(u, 0)
    out[:, 0] = P[:, 0] * (1.0 + 0.28 * r) + 0.18 * h
    out[:, 2] = P[:, 2] * 0.95 - 0.3
    # plis de la toile
    out[:, 1] += 0.32 * np.sin(P[:, 2] * 1.6 + 0.6) * np.sin(P[:, 0] * 1.2 + 1.1) * (0.5 + r)
    out[:, 0] += 0.16 * np.sin(P[:, 2] * 2.1 + P[:, 1] * 0.7)
    return out


def crush_bow(P):
    """L'avant de la nacelle ecrase a l'impact : tasse vers le bas et vers l'arriere, un peu pince."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    t = np.clip((P[:, 2] - 3.0) / 5.0, 0, 1)
    out = P.copy()
    out[:, 1] = -1.0 + (P[:, 1] + 1.0) * (1 - 0.42 * t) - 0.35 * t
    out[:, 2] = P[:, 2] - 0.9 * t * t
    out[:, 0] = P[:, 0] * (1 - 0.16 * t) + 0.25 * t * np.sin(P[:, 1] * 2.0)
    return out


def twist_prop(P):
    """L'helice vrillee : chaque point tourne autour du moyeu d'autant plus qu'il en est loin, et les pales se courbent."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    hub = np.array([0.0, 10.4])
    d = P[:, :2] - hub
    r = np.linalg.norm(d, axis=1)
    a = np.radians(28.0) * np.clip(r / 2.4, 0, 1.3)
    c, s = np.cos(a), np.sin(a)
    out = P.copy()
    out[:, 0] = hub[0] + d[:, 0] * c - d[:, 1] * s
    out[:, 1] = hub[1] + d[:, 0] * s + d[:, 1] * c
    out[:, 2] = P[:, 2] + 0.55 * (r / 2.4) ** 2
    return out


def damage(wk):
    # ---- pose : au sol, gite sur babord (+x vers le bas), le nez un peu bas, la quille de la nacelle enfouie
    wk.pose(roll=-11.0, pitch=4.0, bury=0.75)

    # ---- empennage : l'aileron superieur arrache tombe au sol a tribord ; l'helice se vrille (une pale arrachee)
    wk.break_off(["fin_top"], at=(0, 11.6, -8.5), normal=(0, 1, 0), rotate=[("z", 98), ("y", 15)], move=(-2.2, -8.2, -1.0),
                 name="aileron_arrache", jag=0.12, seed=21)
    prop = wk.select(bones=["propeller"])
    blade = [e for e in prop if wk.center_model(e)[0] > 0.9 and wk.center_model(e)[1] > 10.9]
    wk.move(blade, pivot=(1.6, 11.5, -15.4), rotate=[("z", -72), ("x", 25)], move=(3.2, -10.6, 2.0), name="pale_arrachee")
    wk.deform(wk.select(bones=["propeller"]), twist_prop, keep_size=True)
    # le reste de la queue (filet, longerons, ailerons lateraux, helice) tombe d'un bloc vers le sol, l'aileron de tribord
    # plie contre le sol
    root = np.array([0.0, 10.2, -8.8])
    drop = W.np.asarray(collapse(root[None])[0]) - root
    wk.move(wk.select(bones=["fin_starboard"]), pivot=(-1.0, 8.4, -8.0), rotate=[("z", -38), ("y", 6)], name="aileron_plie")
    tail = wk.select(bones=["tail", "fin_port", "propeller"], fn=lambda e: e.group is None or wk.groups[e.group]["name"].startswith("wk_"))
    tail += [e for g in ("aileron_plie",) for e in wk.groups[[G["name"] for G in wk.groups].index(g)]["elems"] if e.alive]
    wk.move(tail, pivot=root, rotate=[("x", -24), ("z", -6)], move=drop + np.array([0, -0.6, 0.4]), name="empennage_tombe")

    # ---- enveloppe affaissee (et son filet) puis crevee ; suspentes detendues, en partie arrachees
    wk.thin(wk.select(bones=["net"]), keep=0.6, seed=1)
    wk.thin(wk.select(bones=["suspension"]), keep=0.4, seed=2)
    wk.deform(wk.select(bones=["balloon", "net"]), collapse, stretch=(0.35, 1.15))
    hang = lambda P: P + (collapse(P) - P) * np.clip((np.atleast_2d(P)[:, 1:2] - 1.5) / 6.4, 0, 1)  # noqa: E731
    wk.deform(wk.select(bones=["suspension"]), hang, stretch=(0.3, 1.0))
    for i, (c, r) in enumerate([((1.5, 6.4, 3.0), (2.2, 1.6, 2.8)), ((-2.2, 4.8, -3.5), (1.6, 1.8, 2.4)), ((3.6, 3.0, -1.0), (1.3, 1.6, 2.0)),
                                ((0.4, 6.6, -7.0), (1.8, 1.4, 2.0)), ((-0.6, 6.4, 7.0), (1.7, 1.4, 1.8)), ((-4.4, 1.6, 4.5), (1.2, 1.4, 1.6))]):
        wk.hole(c, r, bones=["balloon", "net"], jag=0.5, seed=10 + i, min_piece=0.15)
    wk.tear(bones=["balloon"], names=["gore"], amount=0.2)
    wk.tear(bones=["fin_"], names=["fin_top_cloth", "fin_port_cloth", "fin_starboard_cloth"], amount=0.45)

    # ---- nacelle : l'avant ecrase, eventree a babord et a tribord, le pont creve, des planches arrachees
    bow = wk.select(bones=["gondola", "deck", "lanterns"], fn=lambda e: wk.center_model(e)[2] > 2.5)
    wk.deform(bow, crush_bow, stretch=(0.4, 1.1))
    wk.hole((2.0, 0.6, 4.2), (0.9, 1.0, 1.7), bones=["gondola"], jag=0.45, seed=31)
    wk.hole((-2.0, 0.9, -2.5), (0.8, 0.9, 1.3), bones=["gondola"], jag=0.5, seed=32)
    wk.hole((0.5, 0.2, 1.0), (1.0, 0.6, 1.4), bones=["deck"], jag=0.5, seed=33)
    wk.jostle(wk.select(bones=["gondola", "deck"], region=W.Ball((0.0, 1.0, 5.5), (2.4, 2.0, 2.4)))[::3], angle=16, shift=0.08, seed=34)
    wk.thin(wk.select(bones=["gondola"], region=W.Box((-2.2, 1.6, -6.0), (2.2, 3.6, -3.0))), keep=0.7, seed=35)

    # ---- machine : echappement tordu, petites pieces tombees ; lanternes tombees
    wk.jostle(wk.select(bones=["engine"], names=["exhaust"]), angle=22, shift=0.15, seed=41)
    wk.thin(wk.select(bones=["engine"], names=["gear_tooth", "steam_valve"]), keep=0.6, seed=42)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.7, seed=43)
    wk.jostle(wk.select(bones=["lanterns"]), angle=25, shift=0.05, seed=44)
    # ---- les pieces tombees reposent sur le sol (apres la gite) : l'aileron arrache, la pale, le bout de la queue
    wk.drop("aileron_arrache", -0.05)
    wk.drop("pale_arrachee", -0.05)
    wk.drop("empennage_tombe", -0.35)


def details(wk):
    up = wk.up()
    env_top = wk.surface(160, bones=["balloon"], facing="up", seed=51)
    env_side = wk.surface(80, bones=["balloon"], facing="side", seed=52, y_range=(1.0, 9.0))
    deck_top = wk.surface(80, bones=["deck", "gondola"], facing="up", seed=53, y_range=(0.0, 5.0))
    hull_side = wk.surface(80, bones=["gondola"], facing="side", seed=54, y_range=(0.1, 4.0))
    under = wk.surface(40, bones=["balloon", "tail", "fin_"], facing="down", seed=55, y_range=(1.5, 12.0))

    # ---- classique : lambeaux de toile qui pendent de l'enveloppe, cordages, brume
    C = wk.variant("classique")
    for p, n in under[:8]:
        C.rag(p, length=1.0 + 0.8 * ((p[2] * 3.1) % 1.0), width=0.6, mat="canvas_envelope")
    for p, n in under[8:14]:
        C.rope(p, length=1.6)
    for p, n in deck_top[:5]:
        C.fx("mist", p + up * 0.3)

    # ---- sous-marine : algues sur l'enveloppe et la nacelle, balanes, coraux, bulles qui s'echappent du ballon
    S = wk.variant("sous_marine")
    for p, n in env_top[:22]:
        S.algae(p, h=0.8 + 0.7 * ((p[0] * 5.0) % 1.0), count=2)
    for p, n in deck_top[:10]:
        S.algae(p, h=1.2, count=3, mat="kelp")
    for p, n in hull_side[:14]:
        S.barnacles(p, n, count=5, radius=0.35)
    for p, n in env_top[22:28]:
        S.coral(p, size=0.55)
    for p, n in env_top[28:40]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse sur l'enveloppe, lianes qui en pendent, fougeres et fleurs dans la nacelle, racines
    J = wk.variant("jungle")
    for p, n in env_top[:26]:
        J.moss(p, n, size=0.9)
    for p, n in hull_side[:12]:
        J.moss(p, n, size=0.6, mat="moss_dark")
    for p, n in under[14:24]:
        J.vine(p, length=1.4 + 1.2 * ((p[0] * 7.1) % 1.0))
    for p, n in deck_top[10:18]:
        J.fern(p, size=0.5)
    for p, n in env_top[26:32]:
        J.flower(p)
    for p, n in env_side[:6]:
        J.root(p, -up, length=1.5)
    for p, n in env_top[32:38]:
        J.fx("leaf", p + up * 1.2)
    for p, n in deck_top[18:22]:
        J.fx("insect", p + up * 0.5)

    # ---- maudites : cristaux qui percent l'enveloppe, veines sur la nacelle, flammes spectrales
    for key in ("maudite_sang", "maudite_impie", "maudite_necrotique", "maudite_spectral"):
        M = wk.variant(key)
        M.rng = np.random.default_rng(777)
        for p, n in env_top[40:52]:
            M.crystal(p, size=0.8, count=3)
        for p, n in hull_side[14:26]:
            M.vein(p, up * 0.7 + np.cross(n, up) * 0.7, length=1.0, n=n)
        for p, n in deck_top[22:25]:
            M.flame(p, size=0.4)
        for p, n in env_top[52:58]:
            M.fx("mist", p + up * 0.3)
        for p, n in env_top[58:61]:
            M.fx("soul", p + up * 0.8)
    G = wk.variant("maudite")
    for p, n in under[24:28]:
        G.rope(p, length=1.6, mat="chain")


def spots(wk):
    """Points nommes : deux points du pont de la nacelle (marche sur un pont incline)."""
    wk.spot_floor("pont_a", np.array([-1.0, 0.6, -1.5]))
    wk.spot_floor("pont_b", np.array([-1.0, 0.6, -3.0]))


def collide(wk):
    """La nacelle, son pont, la machine (pas l'enveloppe molle, le filet, les suspentes ni les details)."""
    wk.collide(include=["gondola", "deck", "engine"], exclude=W.NON_STRUCTURAL + ("helm", "lantern", "gear_tooth"))


def main():
    wk = W.Wreck("steampunk_airship")
    damage(wk)
    details(wk)
    collide(wk)
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
