#!/usr/bin/env python3
"""Epave de la montgolfiere steampunk (1.38.0) : python3 tools/wreck/generate_wreck_hot_air_balloon.py [--fast]

Degats propres a la montgolfiere : la nacelle s'est ecrasee et s'est RENVERSEE sur tribord (couchee a pres de 40 degres, son
bouchain de tribord enfonce dans le sol, sa coque fendue et trouee, son plat-bord de tribord ecrase, des bordages souleves) ;
la colonne centrale s'est brisee et sa tete (plate-forme, bruleur eteint, anneau de charge) est tombee au sol a cote ;
l'ENVELOPPE s'est DEGONFLEE et s'est AFFAISSEE SUR LE COTE : la toile rayee git au sol devant la bouche de la nacelle, longue
poche aplatie, plissee, encore un peu gonflee pres de la bouche, la couronne doree au bout, creve de grands trous et de trous
dans la toile ; la ceinture doree et ses manilles suivent la toile ; les chaines de suspente sont arrachees (bouts qui pendent
aux plats-bords), les chaines de jupe emmelees dans la toile, un tas de cordages et de chaines emmeles au sol ; la roue a
engrenages de babord arrachee couchee dans l'herbe, les sacs de lest et le rouleau de cordage repandus, lanternes brisees.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv

ROLL, PITCH, BURY = 20.0, -3.0, 0.45
TIP = 19.5                     # la nacelle se couche encore de TIP degres sur tribord (autour de son bouchain)
TIP_PIVOT = (-1.9, -0.5, 0.0)
FALL = np.radians(200.0)       # direction (monde, angle depuis +x vers +z) ou git l'enveloppe : vers tribord et un peu l'arriere
MOUTH = 3.4                    # la bouche de la toile, a MOUTH blocs au-dela du plat-bord de tribord
STATE = {}


def _profile(wk):
    """Le meridien de l'enveloppe (rayon, hauteur) de la bouche a la couronne, et sa longueur d'arc cumulee."""
    pts = []
    for k in range(15):
        cs = np.vstack([wk.corners_model(e) for e in wk.select(names=["gore_%d_" % k])])
        rad = np.sqrt(cs[:, 0] ** 2 + cs[:, 2] ** 2)
        pts.append(((rad.min() + rad.max()) / 2, (cs[:, 1].min() + cs[:, 1].max()) / 2))
    pts = [(2.62, 4.95)] + pts + [(0.0, 19.5)]
    M = np.array(pts)
    seg = np.linalg.norm(np.diff(M, axis=0), axis=1)
    return M, np.concatenate([[0], np.cumsum(seg)])


def _arc(M, S, r, y):
    """Longueur d'arc du point du meridien le plus proche de (r, y) (vectorise)."""
    P = np.stack([r, y], 1)
    best_d = np.full(len(P), 1e9)
    best_s = np.zeros(len(P))
    for i in range(len(M) - 1):
        a, b = M[i], M[i + 1]
        ab = b - a
        L2 = max(1e-9, ab @ ab)
        t = np.clip(((P - a) @ ab) / L2, 0, 1)
        q = a + t[:, None] * ab
        d = np.linalg.norm(P - q, axis=1)
        m = d < best_d
        best_d[m] = d[m]
        best_s[m] = S[i] + t[m] * np.sqrt(L2)
    return best_s


def _radius_at(M, y):
    return np.interp(y, M[:, 1], M[:, 0])


def deflate(P):
    """La toile degonflee couchee au sol : l'axe de l'enveloppe (bouche -> couronne) devient une ligne au sol dans la direction
    FALL (un peu courbee), sa section s'aplatit en lentille (le cote oppose a la chute dessus, l'autre a plat sur le sol), encore
    gonflee pres de la bouche et au milieu, plissee en travers et en long."""
    wk, M, S, Rp = STATE["wk"], STATE["M"], STATE["S"], STATE["R"]
    P = np.atleast_2d(np.asarray(P, float))
    r = np.sqrt(P[:, 0] ** 2 + P[:, 2] ** 2)
    m = _arc(M, S, r, P[:, 1])
    Rr = np.maximum(_radius_at(M, P[:, 1]), np.maximum(r, 0.3))
    d = np.array([np.cos(FALL), np.sin(FALL)])          # direction de chute (x, z du modele ~ monde)
    lat = np.array([-d[1], d[0]])
    u = -(P[:, 0] * d[0] + P[:, 2] * d[1]) / Rr        # cote oppose a la chute : dessus
    v = (P[:, 0] * lat[0] + P[:, 2] * lat[1]) / Rr
    length = S[-1]
    s = m / length
    along = m * 0.86
    # la poche : gonflee a la bouche (2.1), un peu au milieu (1.5), plate vers la couronne (0.4), plis en travers
    H = 1.9 * np.exp(-((s - 0.02) / 0.2) ** 2) + 1.3 * np.exp(-((s - 0.48) / 0.15) ** 2) + 0.4
    H *= 1.0 + 0.16 * np.sin(m * 1.15 + 0.7)
    spread = 0.72 + 0.12 * np.sin(s * np.pi)
    top = np.maximum(u, 0.0) ** 0.7
    hgt = STATE["base"] + H * top + 0.06 * (1 - u * u) + 0.14 * np.sin(v * 3.0 + m * 0.55) * top
    lateral = v * Rr * spread + 0.25 * np.sin(m * 0.6 + 1.3) + 0.35 * np.sin(m * 1.7 + v * 2.0) * np.abs(v)
    # une grande poche d'air prisonniere d'un cote, un pan replie sur le dessus de l'autre
    hgt += 0.9 * np.exp(-((s - 0.3) / 0.1) ** 2 - ((v - 0.35) / 0.35) ** 2) * top
    hgt += 0.35 * np.exp(-((s - 0.7) / 0.12) ** 2 - ((v + 0.5) / 0.3) ** 2)
    bend = 1.2 * np.sin(s * np.pi * 0.9)                # la poche se courbe un peu
    A = STATE["mouth"]
    X = A[0] + d[0] * along + lat[0] * (lateral + bend)
    Z = A[1] + d[1] * along + lat[1] * (lateral + bend)
    q = np.stack([X, hgt + STATE["ground_q"], Z], 1)
    return q @ Rp       # repere tourne de la pose -> modele


def damage(wk):
    wk.pose(roll=ROLL, pitch=PITCH, bury=BURY)
    # ---- le bruleur est eteint : sa flamme a disparu
    wk.remove(wk.select(bones=["burner_flame", "burner_core"]))

    # ---- la colonne centrale se brise au-dessus des bancs : sa tete (plate-forme, bruleur, anneau de charge) tombe au sol
    links = ["chain_%d_" % i for i in range(8)]
    wk.break_off(["fittings", "burner", "rigging"], at=(0, 0.95, 0), normal=(0.12, 1, 0.05),
                 exclude=links + ["stay", "skirt", "band", "shackle", "chain_clamp", "helm", "bench", "bow_bench", "column_lantern",
                                  "unlit_column", "sack", "rope_coil"],
                 rotate=[("z", 64.5), ("y", -23.0)], move=(-4.6, 2.0, -1.2), name="tete_colonne_tombee", jag=0.25, seed=3)

    # ---- chaines de suspente arrachees : il n'en reste que les bouts accroches aux plats-bords ; etais arraches
    wk.remove(wk.select(bones=["rigging"], names=links, fn=lambda e: wk.center_model(e)[1] > 2.35))
    wk.thin(wk.select(bones=["rigging"], names=links), keep=0.75, seed=4)
    wk.remove(wk.select(bones=["rigging"], names=["stay"]))
    wk.jostle(wk.select(bones=["rigging"], names=links + ["chain_clamp"]), angle=28, shift=0.05, seed=5)

    # ---- la nacelle : coque fendue et trouee (babord et fond, le cote qui se leve), plat-bord de tribord ecrase au sol
    wk.hole((1.75, -0.45, 1.4), (0.6, 0.75, 1.25), bones=["basket"], jag=0.5, seed=11)
    wk.hole((0.8, -1.2, 3.6), (0.8, 0.5, 0.9), bones=["basket"], jag=0.5, seed=12)
    wk.hole((0.85, -1.05, 0.6), (0.42, 0.38, 2.3), bones=["basket"], jag=0.45, seed=10)   # le fond fendu en long
    wk.hole((1.7, 0.2, -3.3), (0.5, 0.55, 0.8), bones=["basket"], jag=0.5, seed=13)
    wk.hole((-1.95, 1.25, -0.6), (0.55, 0.6, 1.9), bones=["basket"], exclude=["deck"], jag=0.5, seed=14)
    wk.hole((-1.9, 0.9, 3.4), (0.5, 0.5, 0.9), bones=["basket"], exclude=["deck"], jag=0.5, seed=15)
    wk.jostle(wk.select(bones=["basket"], names=["hull_p"], region=W.Ball((1.6, -0.5, 1.0), (1.0, 1.4, 2.6)))[::2], angle=14, shift=0.06,
              seed=16)
    wk.jostle(wk.select(bones=["basket"], names=["deck"])[::4], angle=6, shift=0.03, lift=0.04, seed=17)
    wk.jostle(wk.select(bones=["basket"], names=["rail_s", "gunwale_s", "bead_s"], region=W.Box((-2.2, 0.8, -3.0), (0, 1.8, 2.0))),
              angle=18, shift=0.06, seed=18)
    # la tete de l'etrave arrachee, l'etambot casse
    wk.remove(wk.select(bones=["basket"], names=["stem_ball", "stem_cap", "stern_ball"]))
    wk.thin(wk.select(bones=["lantern_bow_s"]), keep=0.0, seed=19)          # la lanterne de tribord ecrasee sous la nacelle
    wk.jostle(wk.select(bones=["lantern_bow_p", "lantern_stern_p"]), angle=24, shift=0.04, seed=20)
    wk.jostle(wk.select(bones=["engine"], names=["stack"]), angle=16, shift=0.05, seed=21)
    wk.remove(wk.select(bones=["engine"], names=["pinion_bearing"]))

    # ---- la roue a engrenages de babord arrachee (couchee au sol), les sacs de lest et le rouleau de cordage repandus
    wheel = wk.select(bones=["side_wheel", "pinion"]) + wk.select(bones=["engine"], names=["wheel_axle", "pinion_shaft"])
    wk.move(wheel, pivot=(2.3, 2.3, -2.4), rotate=[("z", 63.5), ("y", -14.0)], move=(2.9, 1.0, -2.6), name="roue_arrachee")
    wk.move(wk.select(bones=["fittings"], names=["sack"]), pivot=(0, 0.1, -3.6), rotate=[("z", 31.0), ("y", 52.0)], move=(-3.6, 1.0, -3.2),
            name="sacs_repandus")
    wk.move(wk.select(bones=["fittings"], names=["rope_coil"]), pivot=(0, 0.1, -4.0), rotate=[("z", 17.0), ("x", 9.0)], move=(-3.1, 1.0, 0.9),
            name="cordage_repandu")
    wk.move(wk.select(bones=["lantern_stern_s"]), pivot=(-1.55, 0.3, -3.7), rotate=[("x", 78.0), ("z", 23.0)], move=(-2.0, 1.0, -1.6),
            name="lanterne_tombee")

    # ---- la nacelle se couche sur tribord (avec tout ce qui y reste)
    rest = wk.select(bones=["basket", "fittings", "engine", "lanterns", "rigging"],
                     exclude=["skirt", "band", "shackle"], fn=lambda e: e.group is None or not wk.groups[e.group]["name"].startswith(
                         ("tete_", "roue_", "sacs_", "cordage_", "lanterne_")))
    g = wk.move(rest, pivot=TIP_PIVOT, rotate=[("z", TIP)], name="nacelle_renversee")
    STATE["tip"] = g

    # ---- l'enveloppe : grands trous (cote du dessus apres la chute), chaines de jupe en partie arrachees, puis degonflee au sol
    for i, (c, r) in enumerate([((5.6, 12.0, 2.6), (1.9, 2.0, 1.9)), ((4.0, 7.6, -3.6), (1.6, 1.6, 1.6)), ((2.6, 16.4, -3.6), (1.7, 1.5, 1.7)),
                                ((6.2, 13.6, -1.8), (1.2, 1.3, 1.2)), ((-1.0, 15.0, 6.3), (1.4, 1.4, 1.4))]):
        wk.hole(c, r, bones=["balloon"], jag=0.5, seed=30 + i, min_piece=0.15)
    wk.thin(wk.select(bones=["rigging"], names=["skirt"]), keep=0.5, seed=31)
    wk.thin(wk.select(bones=["rigging"], names=["shackle_tooth", "band_boss"]), keep=0.6, seed=32)
    M, S = _profile(wk)
    Rp = wk.posed.R()
    basket = wk.select(bones=["basket"])
    qmin = min((wk.corners_model(e) @ Rp.T)[:, 1].min() for e in basket)
    # la bouche de la toile : au sol, juste au-dela du bord de la nacelle couchee (la ou la tete de colonne est tombee)
    rim = np.vstack([wk.corners_model(e) for e in wk.select(bones=["basket"], names=["gunwale_s", "rail_s"])]) @ Rp.T
    d = np.array([np.cos(FALL), np.sin(FALL)])
    STATE.update(wk=wk, M=M, S=S, R=Rp, ground_q=qmin + BURY, base=0.1,
                 mouth=np.array([rim[:, 0].mean(), rim[:, 2].mean()]) + d * MOUTH)
    crown = wk.select(bones=["balloon"], names=["crown_"])
    env = wk.select(bones=["balloon"], exclude=["crown_"]) + wk.select(bones=["rigging"], names=["skirt", "band", "shackle"])
    wk.deform(env, deflate, stretch=(0.3, 1.25))
    # la couronne doree retombe a plat au bout de la toile, un bord sur le sol, l'autre sur la toile
    end = deflate(np.array([[0.0, 19.4, 0.0]]))[0] @ Rp.T
    tgt = end + np.array([d[0], 0, d[1]]) * 0.2
    tgt[1] = qmin + BURY + 0.78
    lat = np.array([-d[1], 0, d[0]])
    Rc = Rp.T @ W.axis_rot(lat, 14.5) @ W.axis_rot((0, 1, 0), 17.0)
    wk.move(crown, pivot=(0, 19.1, 0), rotate=Rc, move=tgt @ Rp - np.array([0, 19.1, 0]), name="couronne_tombee")
    wk.tear(bones=["balloon"], names=["gore"], amount=0.22)
    # ---- la place definitive (apres la deformation), puis les pieces tombees posees au sol
    wk.pose(roll=ROLL, pitch=PITCH, bury=BURY)
    wk.drop("tete_colonne_tombee", -0.12)
    wk.drop("roue_arrachee", -0.04)
    wk.drop("sacs_repandus", -0.06)
    wk.drop("cordage_repandu", -0.03)
    wk.drop("lanterne_tombee", -0.05)


def details(wk):
    up = wk.up()
    env_top = wk.surface(220, bones=["balloon"], facing="up", seed=51, y_range=(0.6, 6.0))
    hull_side = wk.surface(90, bones=["basket"], facing="side", seed=52, y_range=(0.1, 4.0))
    hull_up = wk.surface(60, bones=["basket"], facing="up", seed=53, y_range=(0.1, 5.0))
    deck = wk.surface(50, bones=["basket", "fittings"], names=["deck", "bench", "bow_bench"], facing="up", seed=54, y_range=(0.0, 4.0))
    rails = wk.surface(50, bones=["basket"], names=["rail_", "gunwale_", "bead_"], seed=55, y_range=(1.0, 5.0))
    low = wk.surface(40, bones=["basket", "balloon"], facing="side", seed=56, y_range=(0.05, 0.9))

    # ---- un tas de cordages et de chaines emmeles au sol, entre la nacelle et la toile (toutes les variantes)
    tangle = wk.group("wk_cordages_emmeles")
    A = STATE["mouth"] + wk.posed.offset[[0, 2]]          # la bouche (repere tourne -> monde)
    d = np.array([np.cos(FALL), np.sin(FALL)])
    base_w = np.array([A[0] - d[0] * 1.6, 0.0, A[1] - d[1] * 1.6])
    rng = np.random.default_rng(7)
    for k in range(18):
        ang = rng.random() * np.pi
        c = base_w + np.array([(rng.random() - 0.5) * 2.6, 0.06 + 0.07 * (k % 4), (rng.random() - 0.5) * 2.0])
        cm = wk.model_of_world(c)
        dirw = np.array([np.cos(ang), 0.12 * (rng.random() - 0.5), np.sin(ang)])
        dm = wk.posed.inverse_dir(dirw)
        F = W.Details(wk, "classique")._frame(dm, roll=rng.random() * 180)
        wk.add_box(tangle, cm, (0.06, 1.4 + 1.2 * rng.random(), 0.06), F, mat="chain" if k % 3 == 0 else ("rope_dark" if k % 3 == 1 else "rope"),
                   name="cordage_emmele")

    # ---- des suspentes et des chaines arrachees trainent au sol de la nacelle a la bouche de la toile, emmelees
    lines = wk.group("wk_suspentes_trainees")
    Rp = wk.posed.R()
    rim = np.vstack([wk.corners_model(e) for e in wk.groups[STATE["tip"]]["elems"] if e.alive and e.name.startswith("rail_s")])
    rimw = wk.posed.apply(rim)
    lat = np.array([-d[1], 0.0, d[0]])
    for k in range(7):
        a = rimw[int(rng.integers(len(rimw)))].copy()
        b = np.array([A[0], 0.0, A[1]]) + np.array([d[0], 0, d[1]]) * 0.2 + lat * (rng.random() - 0.5) * 3.6
        b[1] = 0.25 + 0.6 * rng.random()
        mat = "chain" if k % 2 == 0 else "rope_dark"
        n = 7
        pts = []
        for i in range(n + 1):
            t = i / n
            q = a * (1 - t) + b * t
            q[1] = max(0.05, q[1] - 1.6 * np.sin(np.pi * t) * min(1.0, a[1]))   # mou : retombe au sol
            q += lat * 0.35 * np.sin(t * 7.0 + k) + np.array([0, 0.02 * (i % 2), 0])
            pts.append(q)
        for i in range(n):
            p0, p1 = pts[i], pts[i + 1]
            c, dv = wk.model_of_world((p0 + p1) / 2), wk.posed.inverse_dir(p1 - p0)
            L = float(np.linalg.norm(dv))
            if L < 0.05:
                continue
            F = W.Details(wk, "classique")._frame(dv / L, roll=37.0 * k + 11 * i)
            wk.add_box(lines, c, (0.05, L + 0.04, 0.05), F, mat=mat, name="suspente_trainee")

    # ---- classique : lambeaux de toile soulevee, cordages qui pendent des plats-bords, brume
    C = wk.variant("classique")
    for p, n in rails[:10]:
        C.rope(p, length=0.8 + 0.9 * ((p[2] * 3.1) % 1.0))
    for p, n in rails[10:15]:
        C.rag(p, length=0.9, width=0.45, mat="canvas_envelope")
    for p, n in env_top[:6]:
        C.fx("mist", p + up * 0.4)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues et varech sur la toile et dans la nacelle, balanes sur la coque, coraux, bulles de la poche
    S = wk.variant("sous_marine")
    for p, n in env_top[:40]:
        S.algae(p, h=0.8 + 0.8 * ((p[0] * 5.0) % 1.0), count=2)
    for p, n in deck[:12]:
        S.algae(p, h=1.3, count=3, mat="kelp")
    for p, n in hull_side[:26]:
        S.barnacles(p, n, count=5, radius=0.32)
    for p, n in env_top[40:50]:
        S.coral(p, size=0.6)
    for p, n in hull_up[:6]:
        S.coral(p, size=0.45)
    for p, n in env_top[50:64]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse sur la toile et la coque, lianes aux plats-bords, fougeres et fleurs, racines qui s'enfoncent
    J = wk.variant("jungle")
    for p, n in env_top[:48]:
        J.moss(p, n, size=0.95)
    for p, n in hull_side[26:46]:
        J.moss(p, n, size=0.6, mat="moss_dark")
    for p, n in rails[15:27]:
        J.vine(p, length=1.0 + 1.0 * ((p[0] * 7.1) % 1.0))
    for p, n in deck[12:20] + env_top[64:76]:
        J.fern(p, size=0.55)
    for p, n in env_top[76:88]:
        J.flower(p)
    for p, n in low[4:14]:
        J.root(p, -up + n * 0.5, length=1.2)
    for p, n in env_top[88:94]:
        J.fx("leaf", p + up * 1.4)
    for p, n in deck[20:24]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : cristaux qui percent la toile, veines sur la coque, flammes au bruleur tombe, ames
    M = wk.variant("maudite")
    M.colour = "necrotique"
    M.rng = np.random.default_rng(777)
    for p, n in env_top[94:110]:
        M.crystal(p, size=0.8, count=3)
    for p, n in hull_up[6:10]:
        M.crystal(p, size=0.6, count=2)
    for p, n in hull_side[46:62]:
        M.vein(p, up * 0.7 + np.cross(n, up) * 0.7, length=0.9, n=n)
    burner = [e for G in wk.groups if G["name"] == "tete_colonne_tombee" for e in G["elems"] if e.alive and e.name.startswith("burner_top")]
    if burner:
        M.flame(wk.center_model(burner[0]) + up * 0.15, size=0.5)
    for p, n in deck[24:27]:
        M.flame(p, size=0.35)
    for p, n in env_top[110:116]:
        M.fx("mist", p + up * 0.3)
    for p, n in env_top[116:119]:
        M.fx("soul", p + up * 0.8)
    for p, n in rails[27:31]:
        M.rope(p, length=1.3, mat="chain")
    for p, n in deck[27:33]:
        M.box(M.bone("os"), p + up * 0.06, (0.32, 0.09, 0.11), up, "bone", "os", roll=float((p[0] * 50) % 180))


def _tipped(wk, p):
    """Un point de la nacelle (repere du navire intact) a sa place dans la nacelle renversee."""
    R, t = wk._group_eff(STATE["tip"])
    return W.to_model(R @ W.to_bb(np.asarray(p, float)) + t)


def spots(wk):
    """Deux points du plancher de la nacelle couchee, le long du bord de tribord (le bas), entre la barre et l'arriere : on y
    marche dans la longueur, a la meme hauteur."""
    up = wk.up()
    wk.spot_floor("pont_a", _tipped(wk, (-1.05, 0.1, 0.62)) + up * 0.3)
    wk.spot_floor("pont_b", _tipped(wk, (-1.05, 0.1, -1.6)) + up * 0.3)


def collide(wk):
    """La nacelle (coque, plancher, plats-bords), ses bancs et la chaudiere (pas la toile molle, les chaines ni les details)."""
    wk.collide(include=["basket", "fittings", "engine"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "column_lantern", "unlit", "rope_coil", "sack", "x_brace", "post", "platform",
                                           "brace", "column", "coil", "whistle", "fuel", "steam_valve", "pinion", "wheel"))


def main():
    wk = W.Wreck("hot_air_balloon")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds(min_cells=12)   # 1.38.1 : la nacelle (petite) atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
