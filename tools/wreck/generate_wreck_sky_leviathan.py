#!/usr/bin/env python3
"""Epave du Leviathan des cieux (1.38.0) : python3 tools/wreck/generate_wreck_sky_leviathan.py [--fast]

Degats propres au Leviathan : le grand vaisseau est tombe et pose au sol sur sa quille, gite sur tribord ; son immense
ENVELOPPE turquoise est CREVEE et AFFAISSEE : elle s'est ecrasee sur la tour et la coque, retombe sur les flancs jusqu'au
sol, ses deux bouts (la proue a engrenages et la queue) pendent jusqu'a terre, elle s'affaisse entre la tour et les bouts,
plissee, eventree de grands trous et de trous dans la toile ; ses cerceaux de cuivre, ses chaines et ses draperies noires
suivent la toile tordue ; le pont superieur (sur le dos de l'enveloppe) est retombe avec elle, son mat brise ; les six
AILERONS de queue sont PLIES (l'aileron bas replie a plat sur le sol, les lateraux plies contre terre, les hauts couches
de cote) et dechires ; la COQUE est BRISEE : une fente la traverse de la quille au pont a babord, une breche a tribord au ras
du sol ouvre la cale, le pont principal est creve, la galerie de poupe enfoncee, l'eperon de proue casse et tombe au sol,
la derive de quille arrachee ; suspentes et filets arraches, voiles noires dechirees, fanions arraches, lanternes eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
ROLL, PITCH, BURY = 10.5, -2.0, 1.0
STATE = {}


def place(wk, ref):
    """Largeur centree sur l'ancre, proue 1.5 bloc devant, le point le plus bas de la coque `ref` a -bury."""
    R = wk.posed.R()
    q = np.vstack([wk.corners_model(e) for e in ref]) @ R.T
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset = np.array([-(q[:, 0].min() + q[:, 0].max()) / 2, -q[:, 1].min(), 1.5 - a[:, 2].max()])
    wk.auto_offset = False


def rest_angle(wk, elems, pivot, axis, angles, ground=-0.04, shift=(0, 0, 0)):
    """L'angle de `angles` dont la rotation autour de `pivot` (puis le deplacement `shift`) pose le point le plus bas pres du sol."""
    C = np.vstack([wk.corners_model(e) for e in elems])
    best = None
    for a in angles:
        Pm = (C - pivot) @ W.axis_rot(axis, a).T + pivot + np.asarray(shift)
        low = wk.posed.apply(Pm)[:, 1].min()
        if best is None or abs(low - ground) < best[1]:
            best = (a, abs(low - ground))
    return best[0]


def collapse(P):
    """L'enveloppe crevee (calculee dans le monde, sol a y = 0) : elle s'ecrase sur la tour (11.5 blocs) et ne garde qu'un tiers
    de sa hauteur ; son flanc de babord glisse et retombe jusqu'au sol (et s'y etale), son flanc de tribord (dechire) ne
    descend que jusqu'au plat-bord ; ses bouts au-dela de la coque pendent jusqu'a terre ; elle s'affaisse entre la tour et les
    bouts, se plisse ; ce qui depasse du dos (le pont superieur) garde sa hauteur propre."""
    wk = STATE["wk"]
    P = np.atleast_2d(np.asarray(P, float))
    hm = np.maximum(P[:, 1] - 8.0, 0.0)
    h = 0.3 * np.minimum(hm, 19.6) + 0.85 * np.maximum(hm - 19.6, 0.0)
    r = np.abs(P[:, 0]) / 12.3
    port = P[:, 0] > 0
    u = P[:, 2] / 26.0
    t = np.clip((np.abs(u) - 0.5) / 0.5, 0, 1) ** 1.3
    ymid = 11.5 * (1 - t) + 0.5 * t - 1.5 * np.exp(-((np.abs(u) - 0.33) / 0.12) ** 2)
    top = ymid + h * (1 - 0.55 * t)
    side = np.clip((r - 0.28) / 0.72, 0, 1.25) ** 1.4
    low = np.where(port, 0.15, np.maximum(9.2 * (1 - t), 0.15))
    Y = top - (top - low) * side
    Y += 0.35 * np.sin(P[:, 2] * 0.85 + P[:, 0] * 0.45) * (0.4 + side) + 0.2 * np.sin(P[:, 0] * 1.3 + P[:, 2] * 0.3)
    under = np.maximum(0.12 - Y, 0)
    Y = np.maximum(Y, 0.12) + 0.04 * np.sin(P[:, 2] * 3.1)
    # la ligne du milieu de la coque (monde), sous l'enveloppe ; l'enveloppe glisse un peu vers babord
    C = wk.world(np.stack([np.zeros(len(P)), np.full(len(P), 8.0), P[:, 2]], 1))
    widen = np.where(port, 1.0 + 0.35 * side, 1.0 - 0.15 * side)
    X = C[:, 0] + 1.2 + P[:, 0] * widen + np.where(port, 1.8 * under + 1.2 * side, 0.0)
    Z = C[:, 2] - 0.06 * P[:, 2] * t
    return wk.model_of_world(np.stack([X, Y, Z], 1))


def hang(P):
    """Les suspentes et filets : leur bas reste a la coque, leur haut suit l'enveloppe."""
    P = np.atleast_2d(np.asarray(P, float))
    k = np.clip((P[:, 1] - 3.0) / 6.0, 0, 1)[:, None]
    return P + (collapse(P) - P) * k


def damage(wk):
    STATE["wk"] = wk
    wk.pose(roll=ROLL, pitch=PITCH, bury=BURY)
    place(wk, wk.select(bones=["hull"], exclude=["rudder"]))

    # ---- ce qui pendait ou flottait : fanions, lanternes de l'enveloppe et de la quille, suspentes en partie
    wk.remove(wk.select(bones=["pennants"]))
    wk.remove(wk.select(bones=["lantern_keel_0", "lantern_keel_1", "lantern_balloon_p0", "lantern_balloon_p1", "lantern_balloon_p2",
                               "lantern_balloon_s0", "lantern_balloon_s1", "lantern_balloon_s2", "lantern_flank_p0", "lantern_flank_p1",
                               "lantern_flank_p2", "lantern_flank_s0", "lantern_flank_s1", "lantern_flank_s2", "lantern_nose"]))
    wk.thin(wk.select(bones=["lanterns"]), keep=0.7, seed=1)
    wk.jostle(wk.select(bones=["lanterns"]), angle=20, shift=0.04, seed=2)
    wk.thin(wk.select(bones=["suspension"]), keep=0.3, seed=3)
    wk.remove(wk.select(bones=["rooms"], fn=lambda e: wk.center_model(e)[1] > 8.4))     # le puits de la tour, dans l'enveloppe
    wk.remove(wk.select(bones=["fittings"], names=["lit_ladder_tower"], fn=lambda e: wk.center_model(e)[1] > 8.4))

    # ---- la derive de quille arrachee, couchee au sol a tribord
    wk.move(wk.select(bones=["fin_keel"]), pivot=(0, -6.0, 3.7), rotate=[("z", -92.0), ("y", 18.0)], move=(-7.0, 3.0, -1.0), name="derive_arrachee")

    # ---- la coque brisee : fente de la quille au pont a babord, breche a tribord au ras du sol (cale), pont creve, poupe enfoncee
    for i, (c, r) in enumerate([((4.4, -4.6, -4.5), (0.9, 1.1, 0.55)), ((4.9, -2.4, -4.2), (0.8, 1.2, 0.5)), ((5.1, 0.0, -4.7), (0.8, 1.3, 0.55)),
                                ((5.0, 2.4, -4.3), (0.8, 1.2, 0.5)), ((4.8, 4.6, -4.6), (0.8, 1.1, 0.6))]):
        wk.hole(c, r, bones=["hull", "detail", "decks"], jag=0.5, seed=10 + i)
    wk.jostle(wk.select(bones=["hull"], names=["hull_p", "wale"], region=W.Box((3.6, -6.0, -6.4), (5.6, 5.6, -2.6)))[::2], angle=12, shift=0.08,
              seed=15)
    wk.hole((-4.4, -4.1, -1.6), (1.5, 1.75, 1.9), bones=["hull", "rooms", "detail", "furniture", "decks"], jag=0.35, seed=16)
    wk.hole((-1.9, -3.25, -1.6), (2.7, 0.85, 1.6), bones=["rooms", "furniture", "decks"], jag=0.35, seed=26)   # le plafond de la cale creve
    wk.hole((2.4, 0.0, 3.6), (1.4, 0.6, 1.9), bones=["decks", "rooms"], jag=0.5, seed=17)
    wk.jostle(wk.select(bones=["decks"], names=["main_deck"], region=W.Ball((2.4, 0.0, 3.6), (2.6, 1.0, 3.2)))[::2], angle=12, shift=0.05,
              lift=0.1, seed=18)
    wk.hole((-4.6, 1.0, -15.0), (1.2, 1.3, 2.6), bones=["hull", "detail"], names=["gallery", "balcony", "awning", "side_window"], jag=0.5, seed=19)
    wk.jostle(wk.select(bones=["hull", "detail"], names=["gallery", "awning"], region=W.Ball((-4.6, 1.0, -15.0), (2.0, 2.0, 4.0))), angle=18,
              shift=0.08, seed=20)
    wk.thin(wk.select(bones=["hull"], names=["hull_p", "wale"], region=W.Box((3.4, -6.0, 8.0), (5.6, 0.0, 12.5))), keep=0.6, seed=21)
    # voiles noires dechirees
    wk.thin(wk.select(bones=["black_sails"], names=["black_sail"]), keep=0.7, seed=22)
    wk.tear(bones=["black_sail"], names=["black_sail"], amount=0.5)
    # l'eperon de proue casse, pique au sol
    head = ["head_", "bow_gear", "bowsprit", "beak", "figure", "cutwater", "trail"]
    at, nrm = np.array([0, 1.0, 18.6]), np.array([0, 0.1, 1])
    spur = wk.select(bones=["beakhead", "lantern_bowsprit"], region=W.Half(at, nrm))
    a = rest_angle(wk, spur, at, "x", np.arange(5.0, 85.0, 0.5), ground=-0.3)
    wk.break_off(["beakhead", "lantern_bowsprit"], at=at, normal=nrm, rotate=[("z", -8.0), ("x", a)], name="eperon_tombe", jag=0.2, seed=23)
    del head

    # ---- le mat du pont superieur brise, couche sur le pont ; drapeau et etais arraches
    wk.remove(wk.select(bones=["top_deck"], names=["stay", "flag", "yardarm"]))
    wk.remove(wk.select(bones=["flag"]))
    wk.break_off(["top_deck"], at=(0, 29.6, 1.5), normal=(0.05, 1, 0), rotate=[("x", -87.0), ("y", 12.0)], move=(-0.6, -0.95, -1.2),
                 name="mat_haut_brise", jag=0.2, seed=24)

    # ---- l'enveloppe crevee et affaissee (cerceaux, chaines, draperies, nez, queue et pont superieur avec elle)
    for i, (c, r) in enumerate([((6.0, 24.0, 8.0), (3.0, 2.6, 3.4)), ((-7.5, 21.5, -10.0), (2.6, 2.6, 3.0)), ((9.5, 15.0, -4.0), (2.2, 2.8, 3.0)),
                                ((-10.0, 14.0, 12.0), (2.0, 2.6, 2.6)), ((3.0, 26.0, -18.0), (2.2, 1.8, 2.6)), ((-3.5, 25.0, 19.0), (2.0, 2.0, 2.4)),
                                ((11.0, 18.0, 15.0), (1.6, 2.2, 2.2))]):
        wk.hole(c, r, bones=["balloon", "hoops", "rigging", "swags", "detail"], exclude=["porthole", "frame", "chain", "deadeye"], jag=0.5,
                seed=30 + i, min_piece=0.2)
    # le bas du flanc de tribord arrache (la coque se voit dessous), quelques lambeaux restent
    torn = wk.select(bones=["balloon", "hoops", "rigging", "swags", "detail"], exclude=["porthole", "frame", "deadeye", "chainplate", "chainring"],
                     fn=lambda e: (lambda c: c[0] < -6.4 and 8.0 < c[1] < 21.5 + 0.4 * np.sin(c[2] * 0.7) and abs(c[2]) < 22.0)(wk.center_model(e)))
    wk.remove(torn)
    wk.thin(wk.select(bones=["rigging"]), keep=0.6, seed=31)
    wk.thin(wk.select(bones=["swags"]), keep=0.75, seed=32)
    env = wk.select(bones=["balloon", "hoops", "rigging", "swags", "top_deck", "tail", "door_1"]) + \
        wk.select(bones=["detail"], names=["band", "rivet", "collar"]) + [e for G in wk.groups if G["name"] == "mat_haut_brise" for e in G["elems"] if e.alive]
    wk.deform(env, collapse, stretch=(0.35, 1.3))
    wk.deform(wk.select(bones=["nose"]) + wk.select(names=["fin_"], fn=lambda e: len(e.chain) == 1), collapse, keep_size=True)
    wk.deform(wk.select(bones=["suspension", "tower"], fn=lambda e: wk.center_model(e)[1] > 7.0 or e.chain[-2] == "suspension"), hang,
              stretch=(0.3, 1.2))
    wk.tear(bones=["balloon"], names=["gore"], amount=0.24)
    wk.tear(bones=["swags"], amount=0.45)

    # ---- les six ailerons plies (chacun pivote sur sa charniere, emportee par la queue affaissee)
    def fin(bone, root, axis, angles, ground=-0.05, extra=None):
        es = wk.select(bones=[bone])
        root = np.asarray(root, float)
        dm = collapse(root[None])[0] - root
        a = rest_angle(wk, es, root, axis, angles, ground, shift=dm) if angles is not None else extra
        wk.move(es, pivot=root, rotate=[(axis, a)], move=dm, name="aileron_" + bone[4:])
    fin("fin_lower", (0, 16.3, -28.5), "z", np.arange(-60.0, -125.0, -0.5))
    fin("fin_side_s", (-1.3, 15.0, -30.0), "z", np.arange(-45.0, 45.0, 0.5), ground=-0.02)
    fin("fin_side_p", (1.3, 15.0, -30.0), "z", np.arange(-70.0, 20.0, 0.5))
    fin("fin_upper_p", (0.6, 19.0, -30.0), "z", None, extra=-41.5)
    fin("fin_upper_s", (-0.6, 19.0, -30.0), "z", None, extra=47.0)
    fin("fin_dorsal", (0.0, 25.4, -18.5), "z", None, extra=-63.0)
    wk.tear(bones=["fin_"], names=["fin_lower_web", "fin_side", "fin_upper", "fin_dorsal_web"], amount=0.35)

    # ---- les pieces tombees posees au sol
    wk.drop("derive_arrachee", -0.05)
    wk.drop("eperon_tombe", -0.25)
    # la place definitive en largeur et en longueur (l'eperon est tombe) : seulement une translation horizontale
    R = wk.posed.R()
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset[0] = -(a[:, 0].min() + a[:, 0].max()) / 2
    wk.posed.offset[2] = 1.5 - a[:, 2].max()


def details(wk):
    up = wk.up()
    env = wk.surface(320, bones=["balloon"], facing="up", seed=51, y_range=(0.3, 25.0))
    env_side = wk.surface(80, bones=["balloon"], facing="side", seed=52, y_range=(0.5, 18.0))
    under = wk.surface(60, bones=["balloon", "hoops"], facing="down", seed=53, y_range=(2.5, 20.0))
    deck = wk.surface(160, bones=["decks"], facing="up", seed=54)
    hull_side = wk.surface(160, bones=["hull"], facing="side", seed=55, y_range=(0.2, 12.0))
    low = wk.surface(60, bones=["hull", "balloon"], facing="side", seed=56, y_range=(0.05, 1.0))
    top = wk.surface(40, bones=["top_deck"], names=["top_deck"], facing="up", seed=57)

    # ---- toutes les variantes : la cale vue par la breche est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (0.6, -3.6, -1.6), (0.03, 2.4, 3.2), mat="soot", name="ombre_cale")

    # ---- classique : lambeaux de toile qui pendent de l'enveloppe, cordages, brume
    C = wk.variant("classique")
    for p, n in under[:14]:
        C.rag(p, length=1.0 + 1.0 * ((p[2] * 3.1) % 1.0), width=0.6, mat="canvas_envelope")
    for p, n in under[14:24]:
        C.rope(p, length=1.6, mat="chain" if p[0] > 0 else "rope")
    for p, n in deck[:8]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:6]:
        C.fx("drip", p)

    # ---- sous-marine : algues sur l'enveloppe et les ponts, balanes sur la coque, coraux, bulles des poches d'air
    S = wk.variant("sous_marine")
    for p, n in env[:60]:
        S.algae(p, h=1.0 + 1.0 * ((p[0] * 5.0) % 1.0), count=2)
    for p, n in deck[:30] + top[:10]:
        S.algae(p, h=1.4, count=3, mat="kelp")
    for p, n in hull_side[:40]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in env[60:76] + deck[30:40]:
        S.coral(p, size=0.8)
    for p, n in env[76:96]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse sur l'enveloppe, lianes, fougeres, fleurs, racines
    J = wk.variant("jungle")
    for p, n in env[:70]:
        J.moss(p, n, size=1.2)
    for p, n in hull_side[40:70]:
        J.moss(p, n, size=0.8, mat="moss_dark")
    for p, n in under[24:44]:
        J.vine(p, length=1.6 + 1.6 * ((p[0] * 7.1) % 1.0))
    for p, n in deck[40:54] + env[96:108]:
        J.fern(p, size=0.7)
    for p, n in env[108:124] + top[10:16]:
        J.flower(p)
    for p, n in low[6:18] + env_side[:8]:
        J.root(p, -up + n * 0.4, length=1.8)
    for p, n in env[124:132]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck[54:60]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : cristaux violets qui percent l'enveloppe, veines sur la coque, flammes, ames, ossements
    M = wk.variant("maudite")
    M.colour = "necrotique"
    M.rng = np.random.default_rng(777)
    for p, n in env[132:156]:
        M.crystal(p, size=1.0, count=3)
    for p, n in deck[60:66] + top[16:20]:
        M.crystal(p, size=0.7, count=2)
    for p, n in hull_side[70:94]:
        M.vein(p, up * 0.7 + np.cross(n, up) * 0.7, length=1.3, n=n)
    for p, n in deck[66:72]:
        M.flame(p, size=0.45)
    for p, n in env[156:164]:
        M.fx("mist", p + up * 0.4)
    for p, n in env[164:169]:
        M.fx("soul", p + up * 0.9)
    for p, n in under[44:50]:
        M.rope(p, length=1.8, mat="chain")
    for p, n in deck[72:82]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))


def spots(wk):
    """La breche de tribord (dehors, au sol) et la cale ; deux points du pont principal (on y marche dans la longueur)."""
    wk.spot_ground("trou_dehors", np.array([-8.0, -4.4, -1.6]))
    wk.spot_floor("cale", np.array([-1.7, -4.6, -1.6]))
    wk.spot_floor("pont_a", np.array([-2.2, 0.4, 5.3]))
    wk.spot_floor("pont_b", np.array([-2.2, 0.4, 2.4]))


def collide(wk):
    """La coque, les ponts, les cloisons, la tour (pas l'enveloppe molle, les ailerons, les cordages ni les details)."""
    wk.collide(include=["hull", "decks", "rooms", "tower"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "stair_rail", "castle_rail", "front_rail", "companion_rail", "tower_gear",
                                           "tower_pipe", "door", "window"), step=0.25)


def main():
    wk = W.Wreck("sky_leviathan")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
