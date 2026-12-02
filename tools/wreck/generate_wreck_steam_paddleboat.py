#!/usr/bin/env python3
"""Epave du bateau a roue a vapeur (1.38.0) : python3 tools/wreck/generate_wreck_steam_paddleboat.py [--fast]

Degats propres au bateau a roue : echoue et couche sur tribord (gite 14 degres, quille et bouchain de tribord enfouis),
roue a aubes de babord (le cote leve, bien visible) BRISEE : un secteur de la jante arrache qui pend, la moitie des aubes
et des rayons arraches, les aubes restantes tordues, des morceaux tombes au sol, le tambour (la caisse de roue) creve au
sommet ; roue de tribord ECRASEE sous la coque (tassee, aubes arrachees) ; cheminee avant cassee net et TOMBEE par-dessus
le bastingage de tribord jusqu'au sol, cheminee arriere fendue a sa base et penchee ; CABINE EFFONDREE : le toit creve et
affaisse la ou la cheminee l'a frappe, la cloison de tribord enfoncee, les vitres de la passerelle brisees ; coque trouee
(bordages arraches a babord sous le tambour, proue eventree a tribord, poupe), bastingage arrache, canon avant renverse,
mat de pavillon casse et couche sur la poupe, pavillon en lambeaux, gouvernail arrache, haubans des cheminees arraches,
lanternes eteintes et tombees.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
HUB_P = np.array([4.95, 0.75, 1.2])     # moyeu de la roue de babord (modele)
HUB_S = np.array([-4.95, 0.75, 1.2])


def refine(wk, elems, target=0.34):
    """Decoupe des plaques (bordages carres, toit) en petits morceaux (uv recalculees par wrecklib) pour que les trous qui
    suivent aient des bords dechiquetes au lieu de marches d'une plaque entiere."""
    out = []
    for e in elems:
        if not e.alive:
            continue
        sz = e.size() / 16
        k = [max(1, int(round(s / target))) for s in sz]
        if k == [1, 1, 1]:
            out.append(e)
            continue
        for i in range(k[0]):
            for j in range(k[1]):
                for m in range(k[2]):
                    lo = e.lo + (e.hi - e.lo) * np.array([i / k[0], j / k[1], m / k[2]])
                    hi = e.lo + (e.hi - e.lo) * np.array([(i + 1) / k[0], (j + 1) / k[1], (m + 1) / k[2]])
                    out.append(wk._clone(e, lo, hi))
        wk._kill(e)
    return out


def angle_on_wheel(wk, e, hub):
    c = wk.center_model(e)
    return np.degrees(np.arctan2(c[1] - hub[1], c[2] - hub[2])) % 360.0


def crush_wheel(P):
    """La roue de tribord ecrasee sous la coque couchee : tassee vers le haut (le sol la pousse), un peu pincee et vrillee."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    top = 3.3
    out = P.copy()
    out[:, 1] = top - (top - P[:, 1]) * 0.52 + 0.12 * np.sin(P[:, 2] * 2.3)
    out[:, 0] = P[:, 0] + 0.22 * (top - P[:, 1]) / 5.0 + 0.08 * np.sin(P[:, 2] * 3.1 + 0.4)
    return out


def cave_roof(P):
    """Le toit de la cabine creve la ou la cheminee avant l'a frappe (tribord avant) : affaisse en cuvette, plus bas a tribord."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    c = np.array([-1.2, 1.8])
    d2 = ((P[:, 0] - c[0]) / 2.6) ** 2 + ((P[:, 2] - c[1]) / 3.0) ** 2
    sag = 2.0 * np.exp(-d2 * 1.2) + 0.5 * np.clip(-P[:, 0] / 2.7, 0, 1)
    out = P.copy()
    out[:, 1] = P[:, 1] - sag * np.clip((P[:, 1] - 4.4) / 0.6, 0, 1.5)
    out[:, 0] = P[:, 0] - 0.25 * sag
    return out


def damage(wk):
    # ---- pose : couche sur tribord (-x : le cote bas), proue un peu basse, quille enfouie
    wk.pose(roll=14.0, pitch=-2.5, bury=1.1)

    # ---- roue de tribord : ecrasee sous la coque (tassee), des aubes et des rayons arraches
    star = wk.select(bones=["paddle_wheel"], exclude=["paddle_wheel_port"])
    wk.thin([e for e in star if e.name.startswith(("paddle_s", "spoke_s", "brace_s"))], keep=0.5, seed=1)
    wk.deform(wk.select(bones=["paddle_wheel"], exclude=["paddle_wheel_port"]), crush_wheel, stretch=(0.4, 1.2))
    wk.hole((-5.6, 1.6, 1.2), (0.9, 1.4, 2.0), bones=["paddle_box"], names=["box_cover_s", "box_arch_s", "box_strap_s", "box_rib_s"],
            jag=0.5, seed=2)

    # ---- roue de babord BRISEE : un secteur de jante arrache (il pend), la moitie des aubes et des rayons arraches
    port = wk.select(bones=["paddle_wheel_port"])
    sector = [e for e in port if 25 <= angle_on_wheel(wk, e, HUB_P) <= 100
              and np.linalg.norm(wk.center_model(e)[1:] - HUB_P[1:]) > 1.3]
    wk.move(sector, pivot=(5.0, 0.95, 3.75), rotate=[("x", 203), ("z", -9)], move=(0.25, 0.0, 0.0), name="jante_pendante")
    rest = wk.select(bones=["paddle_wheel_port"], exclude=["jante_pendante"])
    rest = [e for e in rest if e.group is None or not wk.groups[e.group]["name"].startswith("jante")]
    wk.thin([e for e in rest if e.name.startswith(("paddle_p", "spoke_p", "brace_p"))], keep=0.5, seed=3)
    wk.thin([e for e in rest if e.name.startswith(("rim_p", "ring_p")) and 160 <= angle_on_wheel(wk, e, HUB_P) <= 230], keep=0.3, seed=4)
    # deux aubes arrachees (celles du bas de la roue) tombees a plat au sol a cote du tambour
    fall = sorted([e for e in wk.select(bones=["paddle_wheel_port"], names=["paddle_p"]) if e.group is None],
                  key=lambda e: abs(angle_on_wheel(wk, e, HUB_P) - 270))[:2]
    wk.move(fall[:1], pivot=tuple(wk.center_model(fall[0])), rotate=[("x", 88), ("y", 33), ("z", -14)], move=(2.1, 0.0, 2.6), name="aube_tombee")
    wk.move(fall[1:2], pivot=tuple(wk.center_model(fall[1])), rotate=[("x", 92), ("y", -52), ("z", -14)], move=(2.6, 0.0, -2.2),
            name="aube_tombee_b")
    wk.jostle([e for e in wk.select(bones=["paddle_wheel_port"], names=["paddle_p", "spoke_p", "brace_p"]) if e.group is None], angle=18,
              shift=0.06, seed=5)
    # le tambour de babord creve au sommet (on voit la roue brisee)
    wk.hole((5.3, 3.4, 1.9), (1.2, 1.0, 1.5), bones=["paddle_box"], names=["box_cover_p", "box_arch_p", "box_strap_p", "box_rib_p", "crest_"],
            jag=0.5, seed=6)

    # ---- cheminees : l'avant cassee net (coupe en biais) et tombee a tribord jusqu'au sol, l'arriere fendue et penchee
    wk.remove(wk.select(bones=["ropes"]))          # haubans des cheminees et du mat : plus d'attache
    wk.break_off(["funnels"], at=(0, 5.0, -0.25), normal=(0, 0, -1), rotate=[("z", 23.5), ("x", -11)], pivot=(-0.6, 4.95, -1.9),
                 move=(0.0, -0.22, 0.0), name="cheminee_penchee", jag=0.1, seed=8, exclude=["funnel_base"])
    aft = [e for e in wk.live() if e.group is not None and wk.groups[e.group]["name"] == "cheminee_penchee"]
    for e in aft:                   # cachee le temps de casser l'autre (le plan de coupe la traverserait)
        e.alive = False
    wk.break_off(["funnels"], at=(0, 6.1, 1.3), normal=(0.08, 1, 0.05), rotate=[("z", 94.7), ("y", 37.9)], pivot=(0.0, 6.1, 1.3),
                 move=(-1.5, -1.85, 1.0), name="cheminee_tombee", jag=0.3, seed=7)
    for e in aft:
        e.alive = True

    # ---- cabine effondree : toit creve et affaisse, cloison de tribord enfoncee, vitres brisees
    roof = wk.select(bones=["deckhouse"], names=["house_roof", "house_eave", "roof_rail", "roof_post", "skylight", "house_roof_rail",
                                                   "unlit_skylight"])
    refine(wk, [e for e in roof if e.name in ("house_roof", "house_roof_rail") or e.name.startswith("house_eave")], target=0.6)
    wk.hole((-1.2, 4.8, 1.0), (1.1, 0.8, 1.3), bones=["deckhouse"], jag=0.5, seed=9)
    caved = wk.select(bones=["deckhouse", "funnels", "lanterns"], region=W.Box((-3.0, 4.4, -5.5), (3.0, 6.7, 4.4)))
    caved = [e for e in caved if e.group is None or wk.groups[e.group]["name"].startswith("wk_")]
    wk.deform(caved, cave_roof, stretch=(0.5, 1.3))
    wall = wk.select(bones=["deckhouse"], region=W.Box((-2.75, 2.3, -4.9), (-2.25, 4.75, 3.8)))
    refine(wk, [e for e in wall if e.name == "house_wall_s"], target=0.8)
    wk.hole((-2.5, 3.8, 1.2), (0.6, 1.4, 2.3), bones=["deckhouse"], jag=0.5, seed=10)
    wk.thin(wk.select(bones=["deckhouse"], names=["roof_post", "roof_rail", "skylight"]), keep=0.55, seed=37)
    wk.jostle(wk.select(bones=["deckhouse"], region=W.Box((-2.8, 2.3, -1.0), (-2.2, 4.8, 3.9))), angle=14, shift=0.1, seed=11)
    wk.remove(wk.select(bones=["deckhouse"], names=["unlit_bridge_window", "unlit_bridge_top_window"]))
    wk.thin(wk.select(bones=["deckhouse"], names=["unlit_house_window"]), keep=0.4, seed=12)

    # ---- coque : bordages arraches a babord sous le tambour et a la proue, proue eventree a tribord, poupe
    for c, r, sd in [((3.9, 0.3, 6.4), (0.8, 1.1, 1.6), 13), ((-3.4, 0.6, 8.6), (1.0, 1.0, 1.3), 14), ((3.7, 0.9, -6.5), (0.8, 0.9, 1.2), 15),
                     ((-3.6, 1.4, -8.8), (0.9, 0.8, 1.1), 16)]:
        near = wk.select(bones=["hull"], region=W.Ball(c, np.asarray(r) * 1.6))
        refine(wk, near, target=0.34)
        wk.hole(c, r, bones=["hull"], jag=0.45, seed=sd)
    wk.thin(wk.select(bones=["hull"], names=["band_p"], region=W.Box((3.0, -1.0, 4.0), (4.5, 2.0, 9.0))), keep=0.4, seed=17)
    # pont creve a l'avant (le canon a roule), planches soulevees
    wk.hole((-1.6, 2.6, 7.2), (1.0, 0.6, 1.2), bones=["deck"], exclude=["deckhouse"], jag=0.45, seed=18)
    wk.jostle(wk.select(bones=["deck"], exclude=["deckhouse"], names=["deck"], region=W.Ball((-1.6, 2.6, 7.2), (2.4, 0.8, 2.4)))[::2], angle=12,
              shift=0.05, lift=0.1, seed=19)
    # bastingage arrache par endroits
    for c, sd in [((-3.8, 3.0, 4.3), 20), ((-3.6, 3.0, 7.0), 21), ((3.8, 3.0, -4.0), 22), ((3.6, 3.0, 8.5), 23)]:
        wk.hole(c, (0.6, 0.8, 1.5) if sd != 20 else (0.6, 0.8, 0.7), bones=["railing"], jag=0.5, seed=sd)
    # le bastingage de tribord ecrase sous la cheminee tombee
    wk.jostle(wk.select(bones=["railing"], region=W.Box((-4.3, 2.3, 2.6), (-3.3, 3.6, 6.2))), angle=24, shift=0.08, seed=38)
    wk.thin(wk.select(bones=["railing"]), keep=0.85, seed=24)

    # ---- canon avant renverse sur le pont, canon arriere de travers
    wk.move(wk.select(bones=["guns"], names=["gun_fore_barrel", "gun_fore_chase", "gun_fore_cheek", "gun_fore_ring", "gun_fore_turntable",
                                              "gun_fore_wheel"]),
            pivot=(0.0, 2.9, 8.0), rotate=[("z", -63.5), ("y", 21)], move=(-0.9, -0.15, -0.6), name="canon_renverse")
    wk.jostle(wk.select(bones=["guns"], names=["gun_aft"]), angle=6, shift=0.04, seed=25)
    wk.thin(wk.select(bones=["guns"], names=["gun_fore_rail", "gun_aft_rail"]), keep=0.5, seed=26)

    # ---- mat de pavillon casse, couche sur la poupe ; pavillon en lambeaux
    wk.break_off(["deck"], at=(0, 4.6, -9.0), normal=(0, 1, 0), rotate=[("x", 84.5), ("z", 7)], name="mat_tombe", jag=0.2, seed=27,
                 exclude=["deckhouse", "helm"], drop=["flag"])
    wk.remove(wk.select(bones=["lanterns"], region=W.Box((-0.5, 7.8, -9.5), (0.5, 9.2, -8.5))))   # la lanterne du mat
    # ---- gouvernail arrache (pend de travers), lanternes eteintes et tombees, tonneaux renverses
    wk.move(wk.select(bones=["rudder"]), pivot=(0, 0.9, -12.0), rotate=[("z", 23), ("y", 31)], move=(-0.3, -0.2, -0.2), name="gouvernail_arrache")
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=28)
    wk.jostle(wk.select(bones=["lanterns"]), angle=25, shift=0.05, seed=29)
    wk.jostle(wk.select(bones=["deck"], names=["barrel", "crate"]), angle=30, shift=0.15, seed=30)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    wk.drop("aube_tombee", -0.05)
    wk.drop("aube_tombee_b", -0.05)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(220, bones=["deck", "deckhouse", "paddle_box"], facing="up", seed=31)
    hull_side = wk.surface(200, bones=["hull"], facing="side", seed=32, y_range=(0.2, 4.0))
    low = wk.surface(70, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.0))
    rails = wk.surface(50, bones=["railing", "paddle_box"], facing="up", seed=34, y_range=(1.5, 8))
    under = wk.surface(40, bones=["paddle_box", "paddle_wheel", "deckhouse", "funnels"], facing="down", seed=35, y_range=(1.2, 12))
    funnel = wk.surface(40, bones=["funnels"], facing="side", seed=36, y_range=(1.0, 12))

    # ---- toutes les variantes : le dessous creve de la cabine et la coque vus par les trous sont sombres
    sh = wk.group("wk_ombre_coque")
    wk.add_box(sh, (0.0, -0.7, 0.0), (5.0, 0.03, 12.0), mat="tar", name="ombre_fond")

    # ---- classique : cordages et lambeaux qui pendent, suie sur les cheminees, brume, gouttes
    C = wk.variant("classique")
    for p, n in under[:8]:
        C.rope(p, length=0.9 + 1.2 * ((p[2] * 3.7) % 1.0))
    for p, n in under[8:12]:
        C.rag(p, length=0.9, width=0.4)
    for p, n in rails[:4]:
        C.rope(p, length=1.2)
    for p, n in deck_top[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues sur le pont et les tambours, varech, balanes, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:40]:
        S.algae(p, h=1.0 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[4:14]:
        S.algae(p, h=1.6, count=3, mat="kelp")
    for p, n in hull_side[:34]:
        S.barnacles(p, n, count=6, radius=0.4)
    for p, n in funnel[:8]:
        S.barnacles(p, n, count=5, radius=0.3)
    for p, n in deck_top[40:52]:
        S.coral(p, size=0.8)
    for p, n in under[12:16]:
        S.rag(p, length=1.1, width=0.3, mat="algae_brown")
    for p, n in deck_top[52:64]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes qui pendent des tambours et des cheminees, fougeres, racines, fleurs
    J = wk.variant("jungle")
    for p, n in deck_top[:44]:
        J.moss(p, n, size=1.0)
    for p, n in hull_side[34:64]:
        J.moss(p, n, size=0.8, mat="moss_dark")
    for p, n in rails[14:24] + under[16:26]:
        J.vine(p, length=1.6 + 1.2 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[44:56]:
        J.fern(p, size=0.6)
    for p, n in deck_top[56:64]:
        J.flower(p)
    for p, n in low[:10]:
        J.root(p, -up + n * 0.4, length=1.6)
    for p, n in deck_top[64:70]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[70:74]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux, veines, flammes spectrales qui sortent des cheminees, os, chaines, brume, ames
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[90:104]:
        M.crystal(p, size=0.75, count=3)
    for p, n in hull_side[64:84]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.2, n=n)
    for p, n in funnel[8:14]:
        M.vein(p, up, length=1.0, n=n)
    for p, n in deck_top[104:109]:
        M.flame(p, size=0.4)
    for p, n in deck_top[109:115]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[115:118]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[118:126]:
        M.box(M.bone("os"), p + up * 0.06, (0.32, 0.1, 0.11), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in under[26:30]:
        M.rope(p, length=1.5, mat="chain")


def spots(wk):
    """Deux points du pont (a l'arriere de la cabine et a l'avant) : le test y marche."""
    wk.spot_floor("pont_a", np.array([-1.4, 2.8, -7.0]))
    wk.spot_floor("pont_b", np.array([1.6, 2.8, 6.0]))


def collide(wk):
    """La coque, le pont, la cabine et les tambours des roues (pas les cheminees tombees, les roues, les cordages ni les details)."""
    wk.collide(include=["hull", "deck", "deckhouse", "paddle_box", "guns"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "flag", "mast", "crest_", "vent_", "barrel", "crate", "anchor", "telegraph",
                                           "gun_fore_barrel", "whistle"))


def main():
    wk = W.Wreck("steam_paddleboat")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
