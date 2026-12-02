#!/usr/bin/env python3
"""Epave du navire a vapeur a engrenages (1.38.0) : python3 tools/wreck/generate_wreck_gear_steamship.py [--fast]

Degats propres au vapeur a engrenages : echoue et couche sur babord (gite 15 degres, proue basse, quille enfouie) ;
ENGRENAGES ARRACHES : la grande roue dentee de babord arrachee et tombee a plat au sol contre la coque, celle de tribord
de travers sur son axe (dents cassees), l'engrenage de proue de babord tombe, les petits engrenages de la cheminee et de la
galerie edentes ; CHEMINEE COUCHEE : cassee en deux, son tronc penche vers babord, sa tete (collerette et chapeau) tombee
et couchee au sol a babord ; CHAUDIERE EVENTREE : la coque de tribord crevee devant la salle des machines, la chaudiere
ouverte (toles arrachees et retroussees), le dome de vigie en cuivre creve et ses toles soulevees ; grand mat casse et
couche vers l'avant avec sa voile sur le gaillard, voiles dechirees, beaupre (boute-hors) arrache et pique au sol avec sa
lanterne, grue de poupe tordue et sa caisse tombee au sol, gouvernail arrache, coque trouee (proue de babord au ras du
sol, tableau arriere), pont avant creve, bastingages arraches, cordages arraches, lanternes eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
FUNNEL_OTHERS = ["dome", "crane", "gear_crane", "helm", "rail_", "deckhouse", "ladder", "binnacle", "bridge_lamp", "casing", "poop_lamp", "roof_lamp",
                 "speaking_tube", "unlit_deckhouse"]


def refine(wk, elems, target=0.34):
    """Decoupe des plaques en petits morceaux (uv recalculees par wrecklib) : bords de trous dechiquetes."""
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


BOILER = np.array([-4.8, 5.8, -4.3])     # centre du trou de la chaudiere (flanc de tribord)


def petals(P):
    """Les toles autour du trou de la chaudiere retroussees vers l'exterieur (l'explosion les a ouvertes en petales)."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    dy, dz = (P[:, 1] - BOILER[1]) / 2.0, (P[:, 2] - BOILER[2]) / 2.4
    d = np.sqrt(dy * dy + dz * dz) + 1e-9
    w = np.clip((1.75 - d) / 0.75, 0, 1) * (P[:, 0] < -3.4)
    out = P.copy()
    out[:, 0] -= 0.75 * w * w
    out[:, 1] += 0.35 * w * dy / d
    out[:, 2] += 0.35 * w * dz / d
    return out


def in_group(wk, name):
    return [e for e in wk.live() if e.group is not None and wk.groups[e.group]["name"] == name]


def damage(wk):
    # ---- pose : couche sur babord (+x : le cote bas), proue basse, quille enfouie
    wk.pose(roll=-15.0, pitch=-3.0, bury=1.4)

    # ---- cheminee : la tete (collerette, chapeau) cassee et tombee au sol a babord, le tronc penche vers babord
    wk.break_off(["upperworks"], at=(0, 14.05, -5.6), normal=(0.06, 1, 0.04), rotate=[("z", -84), ("y", 28)], pivot=(0, 14.05, -5.6),
                 move=(8.6, -9.0, -2.4), name="tete_cheminee", jag=0.25, seed=1, exclude=FUNNEL_OTHERS)
    head = in_group(wk, "tete_cheminee")
    for e in head:
        e.alive = False
    wk.break_off(["upperworks"], at=(0, 9.7, -5.6), normal=(0, 1, 0), rotate=[("z", -19.5), ("x", -7)], pivot=(0, 9.65, -5.6),
                 name="cheminee_penchee", jag=0.12, seed=2, exclude=FUNNEL_OTHERS)
    for e in head:
        e.alive = True

    # ---- engrenages arraches
    wk.thin(wk.select(bones=["gear_big_p"], names=["gear_big_p_tooth"]), keep=0.6, seed=3)
    wk.move(wk.select(bones=["gear_big_p"]), pivot=(5.25, 4.5, -0.4), rotate=[("z", -76), ("y", 17)], move=(3.4, -3.0, 1.6), name="engrenage_tombe")
    wk.thin(wk.select(bones=["gear_big_s"], names=["gear_big_s_tooth", "gear_big_s_spoke"]), keep=0.55, seed=4)
    wk.move(wk.select(bones=["gear_big_s"]), pivot=(-5.25, 4.5, -0.4), rotate=[("x", 34), ("z", 27)], move=(-0.45, -0.7, 0.2),
            name="engrenage_de_travers")
    wk.move(wk.select(bones=["gear_bow_p"]), pivot=(2.8, 5.8, 17.5), rotate=[("z", -71), ("x", 22)], move=(3.6, -2.0, -1.2),
            name="engrenage_proue_tombe")
    wk.thin(wk.select(bones=["gear_bow_s", "gear_gallery", "gear_funnel"], names=["gear_bow_s_tooth", "gear_gallery_", "gear_funnel_"]), keep=0.65,
            seed=5)

    # ---- dome de vigie creve, toles soulevees ; rambarde de la vigie arrachee
    near = wk.select(bones=["upperworks"], names=["dome"], region=W.Ball((-1.8, 12.6, 0.6), (3.2, 2.8, 3.2)))
    refine(wk, near, target=0.3)
    wk.hole((-1.9, 12.6, 0.7), (1.9, 1.6, 2.0), bones=["upperworks"], names=["dome"], jag=0.5, seed=6)
    wk.jostle(wk.select(bones=["upperworks"], names=["dome_cap"], region=W.Ball((-1.7, 13.0, 0.3), (2.6, 2.2, 2.7)))[::2], angle=28, shift=0.12,
              lift=0.15, seed=7)
    wk.thin(wk.select(bones=["upperworks"], names=["dome_rail"]), keep=0.45, seed=8)
    wk.jostle(wk.select(bones=["upperworks"], names=["dome_rail"]), angle=20, shift=0.05, seed=9)

    # ---- chaudiere eventree : la coque de tribord crevee devant la salle des machines, la chaudiere ouverte
    hull_near = wk.select(bones=["hull", "rooms"], region=W.Ball((-4.8, 5.8, -4.3), (2.6, 3.2, 3.8)))
    refine(wk, hull_near, target=0.34)
    wk.hole(tuple(BOILER), (1.6, 2.0, 2.4), bones=["hull", "rooms"], jag=0.45, seed=10)
    wk.deform(wk.select(bones=["hull"], region=W.Ball(tuple(BOILER), (2.4, 3.8, 4.4))), petals, stretch=(0.6, 1.4))
    wk.remove(wk.select(bones=["furniture"], names=["lit_boiler_shell", "lit_boiler_band", "lit_boiler_gauge"],
                        fn=lambda e: wk.center_model(e)[0] < -0.4))
    wk.jostle(wk.select(bones=["furniture"], names=["lit_boiler"]), angle=34, shift=0.12, seed=11)
    wk.jostle(wk.select(bones=["furniture"], region=W.Box((-4.5, 4.4, -7.0), (0.5, 8.5, -2.0)), exclude=["lit_boiler"]), angle=18, shift=0.1, seed=12)
    # le pont de la salle des machines creve autour du pied de la cheminee
    wk.hole((-2.2, 8.9, -3.0), (1.3, 0.6, 1.3), bones=["deck", "rooms"], jag=0.5, seed=13)

    # ---- coque : proue de babord crevee au ras du sol, tableau arriere, flanc de tribord a l'avant
    for c, r, sd in [((4.4, 1.0, 13.0), (1.2, 1.5, 2.0), 14), ((0.6, 3.5, -16.0), (1.6, 1.3, 0.6), 15), ((-4.2, 3.4, 9.5), (1.0, 1.1, 1.5), 16),
                     ((4.9, 4.2, -10.5), (0.9, 1.0, 1.4), 17)]:
        near = wk.select(bones=["hull"], region=W.Ball(c, np.asarray(r) * 1.6))
        refine(wk, near, target=0.34)
        wk.hole(c, r, bones=["hull"], jag=0.45, seed=sd)
    # pont avant (le grand mat y est tombe) creve, planches soulevees
    wk.hole((1.6, 5.9, 14.0), (1.1, 0.6, 1.4), bones=["deck"], jag=0.45, seed=18)
    wk.jostle(wk.select(bones=["deck"], names=["deck_fc", "deck_waist"], region=W.Ball((1.4, 5.5, 12.5), (2.6, 1.2, 3.4)))[::2], angle=12, shift=0.05,
              lift=0.1, seed=19)
    # bastingages arraches
    for c, sd in [((4.4, 9.7, -2.0), 20), ((3.0, 8.0, 15.5), 21), ((-4.3, 8.8, -11.0), 22), ((-4.4, 9.7, 2.5), 23), ((2.4, 11.6, -9.5), 24)]:
        wk.hole(c, (0.7, 0.8, 1.6), bones=["hull", "upperworks"], names=["rail_"], jag=0.5, seed=sd)

    # ---- grand mat casse a 12 blocs, couche vers l'avant avec sa voile sur le gaillard
    wk.break_off(["mast_main"], at=(0, 12.0, 7.5), normal=(0, 1, 0), rotate=[("x", 114), ("z", -9)], name="grand_mat_tombe", jag=0.2, seed=25,
                 carry=["brace_main_sail"])
    wk.tear(bones=["brace_", "sail_"], amount=0.45)
    # ---- beaupre arrache et pique au sol avec sa lanterne
    wk.break_off(["bow"], at=(0, 10.7, 21.5), normal=(0, 0.2, 1), rotate=[("x", 52), ("z", -14)], move=(1.0, -2.0, 1.2), name="boute_hors_arrache",
                 jag=0.15, seed=26)
    wk.move(wk.select(bones=["lanterns"], names=["lantern_bow"]) + wk.select(bones=["lantern_bow"]), pivot=(0.0, 9.4, 24.8),
            rotate=[("z", 78), ("x", 15)], move=(2.4, -3.0, 0.8), name="lanterne_tombee")
    # ---- grue de poupe tordue, sa caisse tombee au sol ; gouvernail arrache
    crane = wk.select(bones=["upperworks"], names=["crane", "gear_crane"])
    wk.move(crane, pivot=(0.0, 12.0, -19.0), rotate=[("x", 27), ("z", 11)], name="grue_tordue")
    wk.remove(wk.select(bones=["crate_hang"], names=["crate_chain"]))
    wk.move(wk.select(bones=["crate_hang"]), pivot=(0.0, 8.0, -23.0), rotate=[("y", 33), ("z", -17)], move=(1.5, -6.0, -0.5), name="caisse_tombee")
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, 2.0, -16.2), rotate=[("z", -29), ("y", -24)], move=(0.3, -0.1, -0.5), name="gouvernail_arrache")
    # ---- cordages : ceux du grand mat n'ont plus d'attache (retires), les autres a moitie arraches ; lanternes eteintes
    def floating(e):
        c = wk.corners_model(e)
        return c[:, 1].max() > 12.2 and wk.center_model(e)[2] > -11.0
    wk.remove(wk.select(bones=["ropes"], fn=floating))
    wk.remove(wk.select(bones=["rope_furl_sheet_main"]))
    wk.thin(wk.select(bones=["ropes"]), keep=0.6, seed=27)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.7, seed=28)
    wk.jostle(wk.select(bones=["lanterns"]), angle=22, shift=0.05, seed=29)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    wk.drop("tete_cheminee", -0.3)
    wk.drop("engrenage_tombe", -0.1)
    wk.drop("engrenage_proue_tombe", -0.1)
    wk.drop("boute_hors_arrache", -0.4)
    wk.drop("lanterne_tombee", -0.05)
    wk.drop("caisse_tombee", -0.15)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(240, bones=["deck", "upperworks", "hull"], facing="up", seed=31, y_range=(1.0, 16.0))
    hull_side = wk.surface(220, bones=["hull"], facing="side", seed=32, y_range=(0.3, 9.0))
    low = wk.surface(70, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.4))
    rails = wk.surface(50, bones=["hull", "upperworks"], names=["rail_"], facing="up", seed=34, y_range=(4.0, 16))
    under = wk.surface(50, bones=["mast_mizzen", "upperworks", "grand_mat", "bow"], exclude=["sail_"], facing="down", seed=35, y_range=(2.0, 20))
    metal = wk.surface(40, names=["funnel", "dome", "gear_"], facing="side", seed=36, y_range=(1.0, 16))

    # ---- toutes les variantes : la salle des machines eventree est sombre (suie)
    sh = wk.group("wk_ombre_machines")
    wk.add_box(sh, (-1.6, 6.4, -4.6), (0.03, 3.4, 4.6), mat="soot", name="ombre_machines")
    # traces de brulure autour du trou de la chaudiere (toutes les variantes)
    for p, n in wk.surface(26, bones=["hull"], facing="side", seed=37, region=W.Ball(tuple(BOILER), (2.0, 3.2, 3.6))):
        wk.add_box(sh, p + n * (1.0 / 32 + 0.015), (0.5, 0.5, 0.03), frame=wk.variant("classique")._frame(n, float((p[2] * 77) % 90))[:, [0, 2, 1]],
                   mat="soot", name="brulure")

    # ---- classique : cordages et lambeaux qui pendent, brume, gouttes
    C = wk.variant("classique")
    for p, n in under[:9]:
        C.rope(p, length=1.0 + 1.3 * ((p[2] * 3.7) % 1.0))
    for p, n in under[9:14]:
        C.rag(p, length=1.0, width=0.5)
    for p, n in rails[:5]:
        C.rope(p, length=1.3)
    for p, n in deck_top[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues, varech aux bastingages, balanes et rouille sur les toles, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:46]:
        S.algae(p, h=1.1 + 1.2 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[5:15]:
        S.algae(p, h=1.7, count=3, mat="kelp")
    for p, n in hull_side[:38]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in metal[:10]:
        S.barnacles(p, n, count=5, radius=0.3)
    for p, n in deck_top[46:60]:
        S.coral(p, size=0.85)
    for p, n in under[14:19]:
        S.rag(p, length=1.2, width=0.35, mat="algae_brown")
    for p, n in deck_top[60:72]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:50]:
        J.moss(p, n, size=1.1)
    for p, n in hull_side[38:72]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[15:27] + under[19:29]:
        J.vine(p, length=1.8 + 1.4 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[50:63]:
        J.fern(p, size=0.7)
    for p, n in deck_top[63:72]:
        J.flower(p)
    for p, n in low[:12]:
        J.root(p, -up + n * 0.4, length=1.8)
    for p, n in deck_top[72:78]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[78:82]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux, veines, flammes spectrales, os, chaines, brume, ames
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[100:124]:
        M.crystal(p, size=1.0, count=3)
    for p, n in hull_side[72:110]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.5, n=n)
    for p, n in metal[10:16]:
        M.vein(p, up, length=1.0, n=n)
    for p, n in deck_top[124:130]:
        M.flame(p, size=0.42)
    for p, n in deck_top[130:136]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[136:140]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[140:149]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in under[29:33]:
        M.rope(p, length=1.8, mat="chain")


def spots(wk):
    """Deux points du pont : la dunette et le pont avant (le test y marche)."""
    # la dunette, vers l'arriere : le chemin vers le pont avant etait barre des 0,3 bloc (une cloison) ; points du repere monde
    # du decor (face au sud), verifies par une simulation de marche (joueur 0,6 x 1,8, marche de 0,6) : 4,6 blocs praticables
    wk.spot_floor("pont_a", np.array([-1.6, 7.6, -13.0]))
    wk.spot("pont_b", (-3.82, 9.75, -42.2))


def collide(wk):
    """La coque, les ponts, la proue, les superstructures et les cloisons (pas la cheminee, les mats, la grue ni les details)."""
    wk.collide(include=["hull", "deck", "bow", "upperworks", "rooms"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "gear_big", "gear_bow", "gear_gallery", "gear_funnel", "gear_crane", "funnel", "crane", "boom", "lit_door", "ladder", "fc_lamp", "lit_ceil", "lit_hold_wall",
                                           "lit_crew_wall", "lit_wall", "dome_cap", "dome_rail", "pipe_", "rail_post_cap"))


def main():
    wk = W.Wreck("gear_steamship")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
