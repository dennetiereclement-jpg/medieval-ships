#!/usr/bin/env python3
"""Epave du grand dirigeable de cristal (1.38.0) : python3 tools/wreck/generate_wreck_crystal_airship.py [--fast]

Degats propres au dirigeable de cristal : tombe et pose au sol sur sa quille, gite sur babord ; ses CRISTAUX sont BRISES (la
grande grappe de cristal suspendue sous la coque et les lanternes de cristal de la proue ecrasees, leurs eclats repandus
au sol ; la plupart des gemmes bleues de l'enveloppe arrachees, quelques-unes tombees dans l'herbe ; les cristaux des moteurs
fendus) ; son ENVELOPPE de nuages blancs s'est EFFONDREE : les lobes degonfles retombes sur le pont et le chateau, ceux de
babord drapes jusqu'au sol, creves et dechires, les sangles dorees tordues ; la STRUCTURE est TORDUE : le grand anneau dore
du pont brise et couche en travers, le mat casse, le moteur de tribord arrache de son support et penche jusqu'au sol, les
rotors tordus, les nacelles a helice arrachees et couchees ; coque eventree a babord au ras du sol (on entre dans la cale),
pont creve, vitres du poste de pilotage brisees, ornements de proue et de poupe tombes, beaupre casse, fanions arraches.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
ROLL, PITCH, BURY = -12.0, 2.0, 1.0
STATE = {}


def place(wk, ref):
    """Largeur centree sur l'ancre, proue 1.5 bloc devant, le point le plus bas de la coque `ref` a -bury."""
    R = wk.posed.R()
    q = np.vstack([wk.corners_model(e) for e in ref]) @ R.T
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset = np.array([-(q[:, 0].min() + q[:, 0].max()) / 2, -q[:, 1].min(), 1.5 - a[:, 2].max()])
    wk.auto_offset = False


def rest_angle(wk, elems, pivot, axis, angles, ground=-0.04, shift=(0, 0, 0)):
    C = np.vstack([wk.corners_model(e) for e in elems])
    best = None
    for a in angles:
        Pm = (C - pivot) @ W.axis_rot(axis, a).T + pivot + np.asarray(shift)
        low = wk.posed.apply(Pm)[:, 1].min()
        if best is None or abs(low - ground) < best[1]:
            best = (a, abs(low - ground))
    return best[0]


def collapse(P):
    """Les lobes degonfles (calcules dans le monde, sol a y = 0) : l'enveloppe tombe sur le pont (et sur le toit du chateau a
    l'arriere, plus haut) et ne garde qu'un tiers de sa hauteur ; au-dela des plats-bords, les lobes lateraux passent
    par-dessus et pendent contre les flancs (plus bas a babord, le cote bas) ; le lobe avant pend sur la proue ; plis."""
    wk = STATE["wk"]
    P = np.atleast_2d(np.asarray(P, float))
    hm = np.maximum(P[:, 1] - 6.8, 0.0)
    h = 0.33 * np.minimum(hm, 14.5) + 0.85 * np.maximum(hm - 14.5, 0.0)
    ax = np.abs(P[:, 0])
    port = P[:, 0] > 0
    sgn = np.where(port, 1.0, -1.0)
    z = P[:, 2]
    zc = np.clip(z, -22.5, 25.5)
    deck = wk.world(np.stack([np.zeros(len(P)), np.zeros(len(P)), zc], 1))[:, 1]
    roof = deck + 8.4
    castle = np.clip((-z - 11.0) / 3.0, 0, 1)
    bow = np.clip((z - 15.0) / 6.0, 0, 1)
    ymid = (deck + 2.4) * (1 - castle) + (roof + 0.5) * castle - 2.2 * bow
    half = 5.6 + 0.4 * castle                       # demi-largeur du pont (et du toit)
    over = np.maximum(ax - half, 0.0)               # ce qui passe par-dessus le plat-bord
    rail = wk.world(np.stack([sgn * 6.0, np.full(len(P), 3.4), zc], 1))[:, 1]
    rail = np.where(castle > 0.5, roof, rail)
    cap = np.where(port, 1.35, 1.0) * over
    Yin = ymid + h * (1 - 0.3 * castle) - 0.5 * (np.minimum(ax, half) / half) ** 2
    Yout = rail + 0.25 + 0.25 * h - cap
    t = np.clip(over / 0.8, 0, 1)
    Y = Yin * (1 - t) + Yout * t
    Y += 0.28 * np.sin(z * 0.9 + P[:, 0] * 0.6) + 0.16 * np.sin(P[:, 0] * 1.4 + z * 0.35)
    Y = np.maximum(Y, 0.12)
    C = wk.world(np.stack([np.zeros(len(P)), np.full(len(P), 6.8), zc], 1))
    Cs = wk.world(np.stack([sgn * 6.0, np.full(len(P), 1.5), zc], 1))
    Xin = C[:, 0] + P[:, 0] * 0.98
    Xout = Cs[:, 0] + sgn * (0.35 + 0.06 * h + 0.12 * over)
    X = Xin * (1 - t) + Xout * t
    Z = C[:, 2] + (z - zc) * 0.6 + 0.8 * bow
    return wk.model_of_world(np.stack([X, Y, Z], 1))


def hang(P):
    P = np.atleast_2d(np.asarray(P, float))
    k = np.clip((P[:, 1] - 2.0) / 6.0, 0, 1)[:, None]
    return P + (collapse(P) - P) * k


def damage(wk):
    STATE["wk"] = wk
    wk.pose(roll=ROLL, pitch=PITCH, bury=BURY)
    place(wk, wk.select(bones=["hull"], exclude=["bowsprit"]))
    rng = np.random.default_rng(5)

    # ---- fanions arraches, drapeau dechire, lanternes eteintes
    wk.remove(wk.select(bones=["pennants"]))
    wk.tear(bones=["flag"], amount=0.5)
    wk.thin(wk.select(bones=["lanterns"], exclude=["lantern_crystal"]), keep=0.7, seed=1)
    wk.jostle(wk.select(bones=["lanterns"], exclude=["lantern_crystal"]), angle=22, shift=0.04, seed=2)

    # ---- les cristaux sous la coque ecrases : la grande grappe et les lanternes de cristal brisees, leurs eclats au sol
    under = wk.select(bones=["lights", "crystals", "detail", "lantern_crystal_2"], names=["unlit_bottom", "crystal_", "lantern", "unlit"],
                      exclude=["pod", "unlit_pod"], fn=lambda e: wk.center_model(e)[1] < -7.6 and abs(wk.center_model(e)[2]) < 11.5
                      and abs(wk.center_model(e)[0]) < 3.6)
    under += wk.select(bones=["lantern_crystal_2"])
    wk.thin(under, keep=0.3, seed=3)
    shards = [e for e in under if e.alive]
    wk.move(shards, pivot=(0, -11.0, 0.5), rotate=[("z", 74.0), ("y", 33.0)], move=(4.6, 6.4, -1.0), name="grappe_brisee")
    bowc = wk.select(bones=["lantern_crystal_0", "lantern_crystal_1"])
    wk.thin(bowc, keep=0.35, seed=4)
    wk.move([e for e in bowc if e.alive], pivot=(0, -5.0, 20.4), rotate=[("x", 63.0), ("z", 18.0)], move=(2.4, 2.6, 0.6), name="lanternes_cristal_brisees")
    wk.remove(wk.select(bones=["detail"], names=["stem_strap"], fn=lambda e: wk.center_model(e)[1] < -4.5))

    # ---- les nacelles a helice arrachees, couchees au sol de part et d'autre ; le moteur de tribord penche jusqu'au sol
    pods = {}
    for side, sx in (("p", 1), ("s", -1)):
        es = wk.select(bones=["pod_"], fn=lambda e, side=side: any(n in ("pod_" + side, "pod_prop_" + side) for n in e.chain)) + wk.select(bones=["engines", "detail", "lights"], names=["pod_", "unlit_pod"],
                                                              fn=lambda e, sx=sx: wk.center_model(e)[0] * sx > 2.0 and wk.center_model(e)[1] < -4.0)
        pods[side] = [e for e in es if e.group is None or wk.groups[e.group]["name"].startswith("wk_")]
    wk.move(pods["p"], pivot=(7.4, -6.0, -7.5), rotate=[("z", 81.0), ("y", -22.0)], move=(4.4, 3.6, -0.5), name="nacelle_helice_babord")
    wk.move(pods["s"], pivot=(-7.4, -6.0, -7.5), rotate=[("z", -67.0), ("x", 14.0)], move=(-3.4, 4.2, 1.6), name="nacelle_helice_tribord")
    eng = wk.select(bones=["engines", "detail", "lights", "rotor_s", "flap_s"],
                    names=["nacelle", "unlit_nacelle", "rotor", "flap"], fn=lambda e: wk.center_model(e)[0] < -4.2)
    eng += wk.select(bones=["rotor_s", "flap_s"])
    piv = np.array([-4.6, -2.2, -17.0])
    a = rest_angle(wk, eng, piv, "z", np.arange(0.0, 45.0, 0.5), ground=-0.1)
    wk.move(eng, pivot=piv, rotate=[("z", a), ("y", -4.0)], name="moteur_tribord_arrache")
    # les cristaux des moteurs fendus, les rotors tordus
    wk.thin(wk.select(bones=["detail"], names=["nacelle_crystal"]), keep=0.5, seed=6)
    wk.jostle(wk.select(bones=["rotor_p", "stern_gear"]), angle=28, shift=0.06, seed=7)

    # ---- coque eventree a babord au ras du sol (cale), le plafond creve au-dessus, pont creve, vitres brisees, beaupre casse
    wk.hole((4.7, -5.9, 1.0), (2.3, 2.1, 1.9), bones=["hull", "rooms", "detail", "furniture", "decks"], jag=0.35, seed=11)
    wk.hole((2.4, -3.4, 1.0), (2.7, 0.85, 1.6), bones=["rooms", "furniture", "decks"], jag=0.35, seed=12)
    wk.hole((-5.5, -1.8, 9.0), (0.9, 1.1, 1.8), bones=["hull", "detail"], jag=0.5, seed=13)
    wk.hole((-5.3, -5.0, -3.0), (0.9, 1.2, 1.5), bones=["hull", "detail"], jag=0.5, seed=14)
    wk.hole((-2.0, 0.0, 5.0), (1.5, 0.5, 2.0), bones=["decks", "rooms"], jag=0.5, seed=15)
    wk.jostle(wk.select(bones=["decks"], region=W.Ball((-2.0, 0.0, 5.0), (2.6, 1.0, 3.2)))[::2], angle=12, shift=0.05, lift=0.08, seed=16)
    wk.remove(wk.select(bones=["castle", "detail"], names=["cockpit_window"]))
    wk.hole((4.5, 4.5, -17.0), (1.4, 1.4, 1.8), bones=["castle", "detail", "roof"], jag=0.5, seed=17)
    wk.jostle(wk.select(bones=["roof", "detail"], names=["roof_", "mansard"], region=W.Ball((3.0, 7.5, -18.0), (3.0, 2.0, 3.0))), angle=16,
              shift=0.06, seed=18)
    wk.break_off(["hull", "detail"], at=(0, 0.6, 24.6), normal=(0, 0, 1), exclude=["hull_bow", "keel", "cap_", "trim", "fc_", "bulwark",
                 "stem", "scroll", "fan"], rotate=[("x", 58.0), ("z", 12.0)], move=(0.6, -1.0, 0.8), name="beaupre_casse", jag=0.15, seed=19)
    wk.remove(wk.select(bones=["detail"], names=["bowsprit_shroud"]))

    # ---- l'anneau dore brise et couche en travers du pont, le mat casse, ornements de proue et de poupe tombes
    ring = wk.select(bones=["ring"], exclude=["ring_plinth", "ring_pillar", "ring_cage"]) + \
        wk.select(bones=["detail"], names=["ring_bead", "ring_clamp", "ring_lip"])
    wk.move(ring, pivot=(0, 1.3, -0.3), rotate=[("z", 83.5), ("y", 17.0)], move=(-0.2, 0.15, 0.4), name="anneau_couche")
    wk.remove(wk.select(bones=["rigging"], names=["ring_rope"]))
    wk.remove(wk.select(bones=["mast"], names=["mast_stay"]))
    wk.break_off(["mast", "flag"], at=(0, 21.4, -0.3), normal=(0.05, 1, 0), rotate=[("x", -84.0), ("y", 20.0)], move=(0.4, -0.7, 0.2),
                 name="mat_casse", jag=0.2, seed=21)
    fr = wk.select(bones=["pod_front"]) + wk.select(bones=["detail"], names=["pod_front"])
    wk.move(fr, pivot=(0, 4.5, 24.4), rotate=[("x", 77.0), ("z", -24.0)], move=(-1.2, -3.6, -6.2), name="ornement_proue_tombe")
    rr = wk.select(bones=["pod_rear"]) + wk.select(bones=["detail", "crystals"], names=["pod_rear", "rear_spar"])
    wk.move(rr, pivot=(0, 10.2, -25.0), rotate=[("x", -76.0), ("z", 31.0)], move=(1.5, -6.0, -3.6), name="ornement_poupe_tombe")

    # ---- les gemmes de l'enveloppe arrachees (quelques-unes tombees au sol), l'enveloppe effondree et crevee
    gems = wk.select(bones=["gems"])
    wk.thin(gems, keep=0.4, seed=22)
    fallen = [e for e in wk.select(bones=["gems"], names=["unlit_gem"])][::9][:9]
    for k, e in enumerate(fallen):
        c = wk.center_model(e)
        tgt = np.array([7.5 + 3.5 * rng.random(), -6.0, -12.0 + 24.0 * rng.random()]) * np.array([1 if k % 3 else -0.75, 1, 1])
        wk.move([e], pivot=c, rotate=[("z", 90.0 * rng.random() + 7.0), ("x", 60.0 * rng.random() + 11.0)], move=tgt - c, name="gemme_tombee_%d" % k)
    for i, (c, r) in enumerate([((4.0, 19.0, 2.0), (2.6, 2.2, 3.0)), ((-6.0, 15.0, 9.0), (2.0, 2.4, 2.4)), ((7.5, 14.0, -9.0), (2.0, 2.4, 2.6)),
                                ((-1.5, 19.5, -14.0), (2.2, 1.8, 2.4)), ((1.5, 18.0, 16.0), (2.0, 2.0, 2.2))]):
        wk.hole(c, r, bones=["balloon", "straps", "gems"], jag=0.5, seed=30 + i, min_piece=0.2)
    wk.thin(wk.select(bones=["straps"]), keep=0.75, seed=31)
    env = wk.select(bones=["balloon", "straps", "gems"]) + [e for G in wk.groups if G["name"] == "mat_casse" for e in G["elems"] if e.alive] + \
        wk.select(bones=["mast"])
    wk.deform(env, collapse, stretch=(0.35, 1.3))
    wk.deform(wk.select(bones=["rigging"]), hang, stretch=(0.3, 1.2))
    wk.tear(bones=["balloon"], amount=0.24)

    # ---- les pieces tombees posees au sol
    wk.drop("grappe_brisee", -0.08)
    wk.drop("lanternes_cristal_brisees", -0.05)
    wk.drop("nacelle_helice_babord", -0.1)
    wk.drop("nacelle_helice_tribord", -0.12)
    wk.drop("beaupre_casse", -0.3)
    wk.drop("ornement_poupe_tombe", -0.1)
    for k in range(len(fallen)):
        wk.drop("gemme_tombee_%d" % k, -0.03)
    # l'ornement de proue tombe sur le pont avant (pas au sol)
    g = [i for i, G in enumerate(wk.groups) if G["name"] == "ornement_proue_tombe"][-1]
    C = np.vstack([wk.corners_model(e) for e in wk.groups[g]["elems"] if e.alive])
    low = C[np.argmin(wk.posed.apply(C)[:, 1])]
    wk.drop("ornement_proue_tombe", wk.world((low[0], 0.0, low[2]))[1] + 0.01)
    # la place definitive en largeur et en longueur
    R = wk.posed.R()
    a = np.vstack([wk.corners_model(e) for e in wk.live()]) @ R.T
    wk.posed.offset[0] = -(a[:, 0].min() + a[:, 0].max()) / 2
    wk.posed.offset[2] = 1.5 - a[:, 2].max()


def details(wk):
    up = wk.up()
    env = wk.surface(260, bones=["balloon"], facing="up", seed=51, y_range=(0.3, 22.0))
    under = wk.surface(50, bones=["balloon", "straps"], facing="down", seed=53, y_range=(2.5, 20.0))
    deck = wk.surface(160, bones=["decks", "castle", "roof"], facing="up", seed=54)
    hull_side = wk.surface(160, bones=["hull"], facing="side", seed=55, y_range=(0.2, 12.0))
    low = wk.surface(60, bones=["hull", "balloon"], facing="side", seed=56, y_range=(0.05, 1.0))

    # ---- toutes les variantes : la cale vue par la breche est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (1.0, -5.4, 1.0), (0.03, 2.4, 3.2), mat="soot", name="ombre_cale")

    # ---- classique : lambeaux de toile blanche, cordages, brume
    C = wk.variant("classique")
    for p, n in under[:12]:
        C.rag(p, length=1.0 + 0.9 * ((p[2] * 3.1) % 1.0), width=0.55, mat="cloth")
    for p, n in under[12:20]:
        C.rope(p, length=1.4)
    for p, n in deck[:8]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)
    for p, n in deck[8:12]:
        C.fx("glint", p + up * 0.2)

    # ---- sous-marine : algues, varech, balanes, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in env[:50]:
        S.algae(p, h=0.9 + 0.9 * ((p[0] * 5.0) % 1.0), count=2)
    for p, n in deck[:28]:
        S.algae(p, h=1.4, count=3, mat="kelp")
    for p, n in hull_side[:40]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in env[50:62] + deck[28:38]:
        S.coral(p, size=0.75)
    for p, n in env[62:80]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, fleurs, racines
    J = wk.variant("jungle")
    for p, n in env[:60]:
        J.moss(p, n, size=1.1)
    for p, n in hull_side[40:70]:
        J.moss(p, n, size=0.8, mat="moss_dark")
    for p, n in under[20:36]:
        J.vine(p, length=1.4 + 1.4 * ((p[0] * 7.1) % 1.0))
    for p, n in deck[38:52] + env[80:90]:
        J.fern(p, size=0.65)
    for p, n in env[90:104] + deck[52:58]:
        J.flower(p)
    for p, n in low[5:17]:
        J.root(p, -up + n * 0.4, length=1.6)
    for p, n in env[104:110]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck[58:62]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : les cristaux deviennent violets et repoussent, veines, flammes, ames, ossements
    M = wk.variant("maudite")
    M.colour = "necrotique"
    M.rng = np.random.default_rng(777)
    for p, n in env[110:132] + deck[62:70]:
        M.crystal(p, size=0.95, count=3)
    for p, n in hull_side[70:92]:
        M.vein(p, up * 0.7 + np.cross(n, up) * 0.7, length=1.2, n=n)
    for p, n in deck[70:76]:
        M.flame(p, size=0.42)
    for p, n in env[132:140]:
        M.fx("mist", p + up * 0.4)
    for p, n in env[140:144]:
        M.fx("soul", p + up * 0.9)
    for p, n in under[36:42]:
        M.rope(p, length=1.6, mat="chain")
    for p, n in deck[76:86]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))


def spots(wk):
    """La breche de babord (dehors, au sol) et la cale ; deux points du pont principal."""
    wk.spot_ground("trou_dehors", np.array([9.4, -5.8, 1.0]))
    wk.spot_floor("cale", np.array([3.4, -6.4, 1.0]))
    wk.spot_floor("pont_a", np.array([2.6, 0.4, 10.0]))
    wk.spot_floor("pont_b", np.array([2.6, 0.4, 7.2]))


def collide(wk):
    """La coque, les ponts, les cloisons, le chateau et son toit (pas l'enveloppe, les moteurs, les cordages ni les details)."""
    wk.collide(include=["hull", "decks", "rooms", "castle", "roof", "turret"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "bowsprit", "stem_head", "door", "window", "unlit"), step=0.5)


def main():
    wk = W.Wreck("crystal_airship")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
