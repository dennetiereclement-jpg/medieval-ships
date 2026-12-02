#!/usr/bin/env python3
"""Epave du navire volant rustique (1.38.0) : python3 tools/wreck/generate_wreck_rustic_skiff.py [--fast]

Degats propres au navire volant : tombe et pose au sol sur sa quille, gite sur tribord ; ses quatre AILES de toile qui
pendaient sous la coque sont CASSEES (l'aile avant de tribord repliee a plat sous le flanc, l'aile arriere de tribord
arrachee et couchee dans l'herbe, l'aile avant de babord ecartee et appuyee au sol par sa pointe, l'aile arriere de babord
cassee en deux, son bout tombe) et dechirees ; le grand TAUD de toile (le « ballon » du navire) s'est EFFONDRE : poteaux de
tribord et mat central brises, la toile affaissee et retombee sur la passerelle et par-dessus bord, creve et dechiree,
franges arrachees ; la coque est FENDUE (grande breche a tribord au ras du sol par laquelle on entre dans la cale, longue
fente et bordages arraches a babord) ; les tuyeres et leurs HELICES cassees (une tuyere arrachee au sol, helices tordues
et sans pales) ; beaupre casse pique au sol, abri de proue ecrase, patin et derive arraches, guirlandes de fanions
arrachees, lanternes eteintes et tombees.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
ROLL, PITCH, BURY = 12.0, -2.5, 0.7
STATE = {}


def place(wk, ref):
    """Place l'epave : la largeur centree sur l'ancre, la proue 1.5 bloc devant elle, le point le plus bas de la coque `ref`
    (pas les ailes ni le patin, qui seront couches au sol) a -bury."""
    R = wk.posed.R()
    q = np.vstack([wk.corners_model(e) for e in ref]) @ R.T
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset = np.array([-(q[:, 0].min() + q[:, 0].max()) / 2, -q[:, 1].min(), 1.5 - a[:, 2].max()])
    wk.auto_offset = False


def rest_angle(wk, elems, pivot, axis, angles, ground=-0.04):
    """L'angle (parmi `angles`) dont la rotation autour de `pivot` amene le point le plus bas de ces elements (monde) le plus
    pres du sol : une aile qui pivote sur sa charniere jusqu'a toucher terre."""
    C = np.vstack([wk.corners_model(e) for e in elems])
    best = None
    for a in angles:
        Rm = W.axis_rot(axis, a)
        Pm = (C - pivot) @ Rm.T + pivot
        low = wk.posed.apply(Pm)[:, 1].min()
        if best is None or abs(low - ground) < best[1]:
            best = (a, abs(low - ground))
    return best[0]


def canopy_fall(P):
    """Le taud qui s'effondre sur les moignons de ses poteaux (brises a 5.6 blocs) : la toile tombe a plat un peu au-dessus
    de la passerelle, s'affaisse entre les moignons, glisse et retombe par-dessus le bord de tribord jusqu'au flanc, se plisse."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    out = P.copy()
    y = P[:, 1]
    high = y > 5.0
    ny = 5.75 + (y - 7.8) * 0.3
    # entre les moignons (x = +-2.75 / +-4.6, z = -4 / -12.5 / -17) la toile s'affaisse
    gx = np.minimum(np.abs(P[:, 0] - 2.75), np.abs(P[:, 0] + 2.75))
    gz = np.minimum(np.minimum(np.abs(P[:, 2] + 4.0), np.abs(P[:, 2] + 12.5)), np.abs(P[:, 2] + 8.2))
    ny -= 0.55 * np.clip(gx / 2.5, 0, 1) * np.clip(gz / 3.0, 0, 1)
    # tribord : la toile glisse et retombe par-dessus bord
    st = np.clip((-P[:, 0] - 1.5) / 4.0, 0, 1.2)
    ny -= 3.1 * st ** 1.6
    nx = P[:, 0] - 0.9 * st - 0.35
    # plis
    ny += 0.22 * np.sin(P[:, 2] * 1.25 + P[:, 0] * 0.7) + 0.12 * np.sin(P[:, 0] * 2.1 + 0.5)
    out[:, 1] = np.where(high, ny, y)
    out[:, 0] = np.where(high, nx, P[:, 0])
    return out


def lean_crush(P):
    """L'abri de proue ecrase : aplati vers le pont et couche vers tribord."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    h = np.maximum(P[:, 1] - 1.5, 0)
    out = P.copy()
    out[:, 1] = 1.5 + h * 0.38
    out[:, 0] -= h * 0.45
    return out


def twist_fan(c):
    def f(P):
        P = np.atleast_2d(np.asarray(P, float)).copy()
        d = P[:, :2] - c[:2]
        r = np.linalg.norm(d, axis=1)
        a = np.radians(35.0) * np.clip(r / 0.5, 0, 1.4)
        cs, sn = np.cos(a), np.sin(a)
        out = P.copy()
        out[:, 0] = c[0] + d[:, 0] * cs - d[:, 1] * sn
        out[:, 1] = c[1] + d[:, 0] * sn + d[:, 1] * cs
        out[:, 2] = P[:, 2] - 0.35 * (r / 0.5) ** 2
        return out
    return f


def damage(wk):
    wk.pose(roll=ROLL, pitch=PITCH, bury=BURY)
    ref = wk.select(bones=["hull"], exclude=["keel_tier", "skid", "bowsprit", "bow_head"])
    place(wk, ref)

    # ---- guirlandes de fanions arrachees (elles pendaient du beaupre au taud), lanternes de la coque sous l'eau / le sol
    wk.remove(wk.select(bones=["pennants_p", "pennants_s"]))
    wk.remove(wk.select(bones=["lantern_hull_s0", "lantern_hull_s1", "lantern_hull_s2", "lantern_under_s"]))
    wk.remove(wk.select(bones=["detail"], names=["lantern_chain"], fn=lambda e: wk.center_model(e)[0] < 0))
    wk.thin(wk.select(bones=["lanterns"]), keep=0.7, seed=1)
    wk.jostle(wk.select(bones=["lanterns"]), angle=22, shift=0.04, seed=2)

    # ---- le patin et la derive arraches sous la poupe : couches au sol a tribord
    skid = wk.select(bones=["hull", "detail"], names=["skid", "keel_tier"])
    wk.move(skid, pivot=(0, -6.0, -10.0), rotate=[("x", 83.0), ("y", 27.0)], move=(-6.4, 4.5, -2.5), name="patin_arrache")

    # ---- le beaupre casse au ras de l'etrave, pique au sol devant la proue
    keep_hull = ["board", "bulwark", "cap", "hull_", "keel", "ledge", "transom", "wale", "ring", "rail_bollard", "festoon", "lantern_chain",
                 "board_bolt", "lean"]
    at, nrm = np.array([0, 2.8, 13.9]), np.array([0, 0.12, 1])
    sprit = wk.select(bones=["hull", "detail", "lantern_bowsprit"], exclude=keep_hull, region=W.Half(at, nrm))
    wk.break_off(["hull", "detail", "lantern_bowsprit"], at=at, normal=nrm, exclude=keep_hull, rotate=[("z", -ROLL + 3.5), ("x", 9.5),
                 ("y", -34.0)], move=(-2.6, -1.0, -3.9), name="beaupre_arrache", jag=0.15, seed=3)
    wk.remove(wk.select(bones=["detail"], names=["festoon"], fn=lambda e: wk.center_model(e)[2] > 12.6))

    # ---- la coque fendue : breche a tribord au ras du sol (cale), longue fente et bordages arraches a babord
    wk.hole((-3.3, -1.25, 0.9), (1.9, 1.75, 1.5), bones=["hull", "rooms", "detail", "furniture", "decks"], jag=0.35, seed=11)
    wk.hole((-1.0, -0.3, 0.9), (1.7, 0.6, 1.25), bones=["rooms", "decks", "furniture"], jag=0.35, seed=19)   # le pont creve au-dessus
    wk.hole((3.85, -0.5, 5.4), (0.6, 0.8, 3.7), bones=["hull", "detail"], jag=0.5, seed=12)
    wk.hole((3.5, -2.0, -6.0), (0.75, 0.6, 1.5), bones=["hull", "detail"], jag=0.5, seed=13)
    wk.hole((-3.2, 0.9, 7.8), (0.7, 0.8, 1.6), bones=["hull", "detail"], jag=0.5, seed=14)
    wk.thin(wk.select(bones=["hull"], names=["hull_p", "wale_p"], region=W.Box((2.6, -3.0, -11.0), (4.3, 1.5, -8.0))), keep=0.6, seed=15)
    wk.jostle(wk.select(bones=["hull"], names=["hull_p", "board_p"], region=W.Ball((3.8, -0.6, 6.2), (1.0, 1.2, 4.2)))[::2], angle=14,
              shift=0.06, seed=16)
    wk.jostle(wk.select(bones=["decks"], names=["fore_deck"])[::4], angle=7, shift=0.03, lift=0.05, seed=17)
    wk.hole((1.2, 0.0, 6.6), (0.9, 0.5, 1.2), bones=["decks"], jag=0.5, seed=18)        # le pont creve a l'avant

    # ---- l'abri de proue ecrase
    wk.deform(wk.select(bones=["lean_to"]) + wk.select(bones=["detail"], names=["lean_"]), lean_crush, stretch=(0.4, 1.2))

    # ---- le taud effondre : ses poteaux, son mat central et les potences brises a 5.6 blocs (les bouts tombes : deux poutres
    # couchees sur la passerelle, les autres perdus) ; la toile retombe sur les moignons ; franges en partie arrachees
    wk.thin(wk.select(bones=["fringe"]), keep=0.55, seed=21)
    wk.remove(wk.select(bones=["detail"], names=["derrick_rope", "derrick_stay", "derrick_finial", "pole_finial", "pillar_finial",
                                                  "king_finial", "king_cap", "pillar_lamp"]))
    posts = ["pillar_p", "pillar_s", "pillar_beam", "pillar_cross", "pillar_cap", "pole_p", "pole_s", "king_post", "king_cap",
             "derrick_p", "derrick_s", "derrick_bar"]
    wk.break_off(["canopy", "detail"], at=(0, 5.6, 0), normal=(0.06, 1, 0.03), exclude=["canvas", "fringe", "roof_seam", "pole_band",
                 "derrick_foot", "pillar_base", "pole_foot"] + [n for n in ("bracket", "outrigger", "rail_lamp", "door", "window", "cabin",
                 "front", "transom", "tube", "stern", "aft_lamp", "board", "festoon", "ring", "lantern", "lean", "bowsprit", "skid", "keel",
                 "grate", "lit_")], name="poteaux_brises", jag=0.3, seed=24)
    tops = [e for G in wk.groups if G["name"] == "poteaux_brises" for e in G["elems"] if e.alive]
    wk.remove([e for e in tops if not e.name.startswith("king_post")])
    kp = [e for e in tops if e.name.startswith("king_post")]
    # le haut du mat central couche sur le pont avant, le long du bord de tribord
    wk.move(kp, pivot=(0, 5.6, -9.0), rotate=[("x", 88.5), ("y", -3.5)], move=(-2.9, -5.4, 7.2), name="mat_central_tombe")
    tent = wk.select(bones=["canopy", "fringe"], names=["canvas", "fringe"]) + wk.select(bones=["detail"], names=["roof_seam"])
    wk.deform(tent, canopy_fall, stretch=(0.35, 1.3))
    for i, (c, r) in enumerate([((1.5, 5.8, -6.0), (1.7, 1.0, 1.9)), ((-1.6, 5.2, -14.5), (1.6, 1.3, 1.8)), ((2.6, 5.6, -14.0), (1.3, 1.0, 1.4)),
                                ((-3.6, 3.6, -7.5), (1.2, 1.6, 1.4)), ((0.5, 5.6, -10.5), (1.0, 0.9, 1.2))]):
        wk.hole(c, r, bones=["canopy"], names=["canvas"], jag=0.5, seed=22 + i, min_piece=0.15)
    wk.tear(bones=["canopy", "fringe"], names=["canvas", "fringe"], amount=0.32)

    # ---- tuyeres : la tuyere haute de tribord arrachee au sol, la basse de tribord ecrasee, helices tordues et sans pales
    def tube_of(e, sx, upper):
        c = wk.center_model(e)
        return (c[0] > 0) == (sx > 0) and (c[1] > 1.75) == upper and c[2] < -13.0
    up_s = wk.select(bones=["tubes", "fans", "detail"], names=["tube", "unlit_tube"], fn=lambda e: tube_of(e, -1, True))
    up_s += wk.select(bones=["tube_fan_1"])
    wk.move(up_s, pivot=(-0.9, 2.4, -13.5), rotate=[("y", -38.0), ("z", 11.0)], move=(-5.2, -1.0, 1.5), name="tuyere_arrachee")
    wk.jostle(wk.select(bones=["tubes"], fn=lambda e: tube_of(e, -1, False)), angle=12, shift=0.08, seed=31)
    wk.thin(wk.select(bones=["tube_fan_3"]), keep=0.35, seed=32)
    wk.thin(wk.select(bones=["tube_fan_2"]), keep=0.6, seed=33)
    wk.deform(wk.select(bones=["tube_fan_0"]), twist_fan(np.array([1.1, 2.45, -20.75])), keep_size=True)
    wk.deform(wk.select(bones=["tube_fan_2"]), twist_fan(np.array([1.15, 1.1, -19.35])), keep_size=True)

    # ---- la barre arrachee de son pied, couchee sur la passerelle ; la chaise du pilote renversee
    wk.move(wk.select(bones=["helm_wheel"]), pivot=(0, 4.75, -4.1), rotate=[("x", -78.0), ("y", 21.0)], move=(-0.9, -1.5, -0.9),
            name="barre_tombee")

    # ---- les ailes
    wings = {b: wk.select(bones=[b]) for b in ("wing_fore_s", "wing_aft_s", "wing_fore_p", "wing_aft_p")}
    # avant tribord : repliee a plat sous le flanc, contre le sol
    wk.move(wings["wing_fore_s"], pivot=(-2.6, -1.8, -0.9), rotate=[("z", -99.5), ("y", -8.0)], name="aile_avant_tribord_pliee")
    # arriere tribord : arrachee, couchee dans l'herbe derriere
    wk.move(wings["wing_aft_s"], pivot=(-3.0, -1.2, -14.5), rotate=[("z", -101.0), ("y", 31.0)], move=(-2.6, 0.0, -3.4),
            name="aile_arriere_tribord_arrachee")
    # avant babord : ecartee, appuyee au sol par sa pointe
    pv = np.array([2.6, -1.8, -0.9])
    a = rest_angle(wk, wings["wing_fore_p"], pv, "z", np.arange(20.0, 110.0, 0.5))
    wk.move(wings["wing_fore_p"], pivot=pv, rotate=[("z", a + 0.3)], name="aile_avant_babord_ecartee")
    # arriere babord : cassee en deux, le bout couche au sol, le reste ecarte jusqu'a terre
    wk.break_off(["wing_aft_p"], at=(3.0, -6.6, -14.5), normal=(0, -1, 0), rotate=[("z", 96.0), ("y", -17.0)], move=(4.2, 4.5, -1.0),
                 name="aile_arriere_babord_bout", jag=0.3, seed=41)
    rest = wk.select(bones=["wing_aft_p"], fn=lambda e: e.group is None or wk.groups[e.group]["name"].startswith("wk_"))
    pv = np.array([2.9, -1.2, -14.5])
    a = rest_angle(wk, rest, pv, "z", np.arange(20.0, 110.0, 0.5))
    wk.move(rest, pivot=pv, rotate=[("z", a + 0.3)], name="aile_arriere_babord_ecartee")
    for i, (c, r) in enumerate([((-3.2, -5.0, -4.0), (1.0, 1.6, 1.4)), ((3.2, -4.4, -3.2), (1.0, 1.3, 1.2)), ((-3.0, -7.5, -15.5), (1.0, 1.4, 1.6))]):
        pass
    wk.tear(bones=["wing_"], names=["wing_"], amount=0.42)

    # ---- les pieces tombees posees au sol
    wk.drop("aile_avant_tribord_pliee", -0.03)
    wk.drop("aile_arriere_tribord_arrachee", -0.04)
    wk.drop("aile_arriere_babord_bout", -0.04)
    wk.drop("patin_arrache", -0.08)
    wk.drop("beaupre_arrache", -0.06)
    g = [i for i, G in enumerate(wk.groups) if G["name"] == "mat_central_tombe"][-1]
    C = np.vstack([wk.corners_model(e) for e in wk.groups[g]["elems"] if e.alive])
    low = C[np.argmin(wk.posed.apply(C)[:, 1])]
    wk.drop("mat_central_tombe", wk.world((low[0], 0.0, low[2]))[1] + 0.01)   # sur le pont, pas au sol
    # la place definitive en largeur et en longueur (le beaupre est tombe) : seulement une translation horizontale
    R = wk.posed.R()
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset[0] = -(a[:, 0].min() + a[:, 0].max()) / 2
    wk.posed.offset[2] = 1.5 - a[:, 2].max()
    wk.drop("tuyere_arrachee", -0.12)


def details(wk):
    up = wk.up()
    deck = wk.surface(160, bones=["decks"], facing="up", seed=51)
    tent = wk.surface(120, bones=["canopy"], names=["canvas"], facing="up", seed=52)
    under = wk.surface(50, bones=["canopy", "fringe"], facing="down", seed=53, y_range=(1.5, 12.0))
    hull_side = wk.surface(160, bones=["hull"], facing="side", seed=54, y_range=(0.2, 5.0))
    low = wk.surface(50, bones=["hull"], facing="side", seed=55, y_range=(0.05, 1.0))
    wings = wk.surface(80, bones=["wing_"], facing="up", seed=56, y_range=(0.0, 3.0))
    rails = wk.surface(50, bones=["hull", "pilot"], names=["cap_", "pilot_rail", "bulwark"], facing="up", seed=57, y_range=(1.0, 8.0))

    # ---- toutes les variantes : la cale vue par la breche est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (0.2, -1.2, 0.9), (0.03, 2.3, 3.0), mat="soot", name="ombre_cale")

    # ---- classique : lambeaux de fanions et de toile, cordages qui pendent, brume
    C = wk.variant("classique")
    for p, n in under[:10]:
        C.rag(p, length=0.8 + 0.8 * ((p[2] * 3.1) % 1.0), width=0.45, mat="cloth_dirty")
    for p, n in rails[:8]:
        C.rope(p, length=1.0 + 0.8 * ((p[0] * 5.1) % 1.0))
    for p, n in deck[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues sur le pont, la toile et les ailes, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck[:34]:
        S.algae(p, h=1.0 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in tent[:16] + wings[:14]:
        S.algae(p, h=0.8, count=2, mat="kelp")
    for p, n in hull_side[:34]:
        S.barnacles(p, n, count=6, radius=0.4)
    for p, n in deck[34:46]:
        S.coral(p, size=0.7)
    for p, n in under[10:16]:
        S.rag(p, length=1.1, width=0.3, mat="algae_brown")
    for p, n in deck[46:58]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse partout, lianes qui pendent du taud, fougeres et fleurs sur le pont, racines
    J = wk.variant("jungle")
    for p, n in deck[:36] + tent[:20]:
        J.moss(p, n, size=1.0)
    for p, n in hull_side[34:60]:
        J.moss(p, n, size=0.8, mat="moss_dark")
    for p, n in under[16:30] + rails[8:16]:
        J.vine(p, length=1.4 + 1.2 * ((p[0] * 5.3) % 1.0))
    for p, n in deck[58:70] + wings[14:22]:
        J.fern(p, size=0.65)
    for p, n in deck[70:80]:
        J.flower(p)
    for p, n in low[4:14]:
        J.root(p, -up + n * 0.4, length=1.6)
    for p, n in deck[80:86]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck[86:90]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : cristaux violets, veines sur la coque, flammes, ossements, chaines
    M = wk.variant("maudite")
    M.colour = "necrotique"
    M.rng = np.random.default_rng(4242)
    for p, n in deck[100:114] + tent[30:36]:
        M.crystal(p, size=0.85, count=3)
    for p, n in hull_side[60:80]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.2, n=n)
    for p, n in deck[114:119]:
        M.flame(p, size=0.42)
    for p, n in deck[119:125]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck[125:129]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck[129:139]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in under[30:34]:
        M.rope(p, length=1.6, mat="chain")


def spots(wk):
    """La breche de tribord (dehors, au sol) et la cale ; deux points du pont avant (on y marche dans la longueur)."""
    wk.spot_ground("trou_dehors", np.array([-7.4, -1.6, 0.9]))
    wk.spot_floor("cale", np.array([-0.5, -2.2, 0.9]))
    wk.spot_floor("pont_a", np.array([-1.2, 0.4, 6.0]))
    wk.spot_floor("pont_b", np.array([-1.2, 0.4, 3.4]))


def collide(wk):
    """La coque, les ponts, la cabine, la passerelle du pilote, les cloisons de la cale (pas la toile, les ailes ni les details)."""
    wk.collide(include=["hull", "decks", "cabin", "pilot", "rooms", "lean_to"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "outrigger", "bowsprit", "bow_head", "stair_rope", "pilot_newel", "lit_curtain",
                                           "window", "door"))


def main():
    wk = W.Wreck("rustic_skiff")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
