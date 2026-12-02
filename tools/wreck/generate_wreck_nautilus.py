#!/usr/bin/env python3
"""Epave du Nautilus (1.38.0) : python3 tools/wreck/generate_wreck_nautilus.py [--fast]

Degats propres au Nautilus : ENFOUI EN BIAIS dans le fond (gite 22 degres sur tribord, la proue plongee, le milieu enfoui
de 3 a 4 blocs, la queue soulevee) ; COQUE PERCEE : eventree a tribord au ras du sol (on entre a pied dans la coursive basse,
la cuisine), grande breche a babord sur la salle des machines, le pont de la carene creve, des toles de couture arrachees ;
HUBLOTS BRISES (verres arraches, collerettes tordues) et la grande baie du salon de babord crevee, un de ses volets arrache
et tombe au sol, l'autre pendant de travers ; EPERON CASSE : sa pointe (lame, dents, ailerons) arrachee et couchee au sol
devant la proue ; HELICE TORDUE : pales vrillees et courbees, une pale arrachee tombee sous la queue, la couronne de
l'helice cabossee ; aileron superieur de queue plie, barre de plongee de babord tordue vers le haut, canot arrache et
couche au sol, projecteur eteint et creve (plus de faisceau), lanterne du kiosque fendue, rambardes arrachees.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
HUB = np.array([0.0, -0.25, -40.4])     # moyeu de l'helice (modele)


BREACH = np.array([6.0, 2.6, -14.5])    # breche de babord (salle des machines)


def petals(P):
    """Les toles autour de la breche de babord retroussees vers l'exterieur, en petales."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    dy, dz = (P[:, 1] - BREACH[1]) / 3.0, (P[:, 2] - BREACH[2]) / 4.4
    d = np.sqrt(dy * dy + dz * dz) + 1e-9
    w = np.clip((1.7 - d) / 0.7, 0, 1) * (P[:, 0] > 4.2)
    out = P.copy()
    out[:, 0] += 0.9 * w * w
    out[:, 1] += 0.4 * w * dy / d
    out[:, 2] += 0.4 * w * dz / d
    return out


def only(wk, keep, action):
    """Cache tous les elements vivants hors de `keep` le temps d'une coupe (break_off ne prend que des noms d'os)."""
    keep = set(id(e) for e in keep)
    hidden = [e for e in wk.live() if id(e) not in keep]
    for e in hidden:
        e.alive = False
    try:
        return action()
    finally:
        for e in hidden:
            e.alive = True


def twist_prop(P):
    """L'helice vrillee : chaque point tourne autour de l'axe (z) d'autant plus qu'il est loin du moyeu, les pales se courbent
    vers l'arriere et se tordent d'un cote."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    d = P[:, :2] - HUB[:2]
    r = np.linalg.norm(d, axis=1)
    a = np.radians(34.0) * np.clip(r / 2.5, 0, 1.3)
    c, s = np.cos(a), np.sin(a)
    out = P.copy()
    out[:, 0] = HUB[0] + d[:, 0] * c - d[:, 1] * s
    out[:, 1] = HUB[1] + d[:, 0] * s + d[:, 1] * c
    out[:, 2] = P[:, 2] - 0.7 * (r / 2.5) ** 2 + 0.25 * np.sin(np.arctan2(d[:, 1], d[:, 0]) * 2.0) * (r / 2.5)
    return out


def dent_shroud(P):
    """La couronne de l'helice cabossee d'un cote (elle a touche le fond)."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    out = P.copy()
    w = np.clip((-P[:, 0] - 1.0) / 2.6, 0, 1) * np.clip((-P[:, 1] + 0.5) / 3.5, 0, 1)
    out[:, 0] += 0.9 * w
    out[:, 1] += 0.6 * w
    return out


def damage(wk):
    # ---- pose : enfoui en biais (gite sur tribord, la proue plongee, le milieu enfoui)
    wk.pose(roll=22.0, pitch=3.5, bury=3.8)

    # ---- projecteur eteint : plus de faisceau ; lentille fendue
    wk.remove(wk.select(bones=["fx_beam"]))
    wk.jostle(wk.select(bones=["fx_lens", "lens_off"]), angle=18, shift=0.05, seed=1)

    # ---- eperon casse : sa pointe arrachee couchee au sol devant la proue, a babord
    wk.break_off(["superstructure"], at=(0, 0, 43.6), normal=(0, 0, 1), rotate=[("y", 31), ("z", 63), ("x", -9)], pivot=(0, -0.3, 43.6),
                 move=(4.2, -2.0, 1.5), name="eperon_arrache", jag=0.3, seed=2)

    # ---- coque percee : eventree a tribord au ras du sol (entree de la coursive basse), breche a babord, carene crevee
    hulls = ["hull", "detail", "rooms", "fittings", "fx_portholes", "lights", "superstructure"]
    wk.hole((-6.2, -1.7, 9.0), (2.0, 2.7, 2.4), bones=hulls, jag=0.4, seed=3, exclude=["lit_floor", "lit_carpet"])
    wk.remove(wk.select(bones=["furniture", "fittings"], region=W.Box((-6.5, -4.4, 6.6), (-3.0, -1.0, 11.4))))   # le passage est libre
    wk.hole(tuple(BREACH), (2.3, 3.0, 4.4), bones=hulls, jag=0.5, seed=4)
    wk.deform(wk.select(bones=["hull", "detail", "superstructure"], region=W.Ball(tuple(BREACH), (3.0, 5.0, 6.8))), petals, stretch=(0.6, 1.4))
    wk.hole((0.6, 9.0, -21.0), (1.9, 1.2, 3.4), bones=["superstructure", "detail", "rooms"], jag=0.5, seed=5)
    wk.hole((5.2, 3.6, 24.5), (1.6, 2.0, 2.6), bones=hulls, jag=0.5, seed=25)
    # flanc de tribord (vu d'en haut, le cote couche) creve au-dessus de la cuisine et vers l'arriere
    wk.hole((-5.4, 4.4, 15.0), (1.7, 2.0, 2.8), bones=hulls, jag=0.5, seed=26)
    wk.hole((-5.8, 2.2, -9.5), (1.5, 1.8, 2.4), bones=hulls, jag=0.5, seed=27)
    wk.hole((5.6, -1.5, 33.0), (1.2, 1.4, 1.8), bones=hulls, jag=0.5, seed=6)
    wk.hole((-4.8, 4.3, -26.0), (1.2, 1.3, 1.9), bones=hulls, jag=0.5, seed=7)
    wk.thin(wk.select(bones=["detail"], names=["seam_"], region=W.Box((2.0, -8.0, -32.0), (7.5, 7.0, 10.0))), keep=0.6, seed=8)
    wk.jostle(wk.select(bones=["hull"], region=W.Ball(tuple(BREACH), (3.0, 4.0, 5.6)))[::3], angle=18, shift=0.08, seed=9)

    # ---- hublots brises : verres arraches, collerettes tordues ; grande baie du salon de babord crevee, ses volets arraches
    wk.thin(wk.select(bones=["fx_portholes"]), keep=0.2, seed=10)
    wk.thin(wk.select(bones=["fittings", "detail"], names=["lit_porthole", "lowlight", "deadlight"], fn=lambda e: "glass" in e.name), keep=0.25, seed=11)
    wk.jostle(wk.select(bones=["fittings"], names=["lit_porthole"], fn=lambda e: "collar" in e.name), angle=14, shift=0.04, seed=12)
    wk.remove(wk.select(names=["salon_glass"], fn=lambda e: wk.center_model(e)[0] > 0))
    wk.thin(wk.select(names=["salon_glass"], fn=lambda e: wk.center_model(e)[0] < 0), keep=0.5, seed=13)
    wk.thin(wk.select(bones=["fittings"], names=["lit_bay_p_rib"]), keep=0.55, seed=14)
    wk.move(wk.select(bones=["shutter_p_fore"]), pivot=(6.9, 2.75, 1.6), rotate=[("z", -83), ("y", 22)], move=(4.4, -2.6, 3.0), name="volet_tombe")
    wk.move(wk.select(bones=["shutter_p_aft"]), pivot=(5.8, 5.8, -0.1), rotate=[("x", 27), ("z", -13)], move=(0.2, -0.3, 0.0), name="volet_pendant")
    wk.move(wk.select(bones=["shutter_s_fore"]), pivot=(-5.8, 5.8, 0.1), rotate=[("x", -31), ("z", 17)], move=(-0.2, -0.3, 0.0),
            name="volet_tribord_pendant")
    wk.remove(wk.select(bones=["shutter_s_aft"]))

    # ---- helice tordue : pales vrillees, une pale arrachee tombee, couronne cabossee
    blades = wk.select(bones=["propeller"], names=["prop_blade"])
    one = [e for e in blades if wk.center_model(e)[1] > 0.9 and abs(wk.center_model(e)[0]) < 1.2]
    wk.move(one, pivot=(0.0, 1.6, -40.4), rotate=[("x", 84), ("z", 31)], move=(1.4, -3.0, -1.2), name="pale_arrachee")
    wk.deform(wk.select(bones=["propeller"]), twist_prop, keep_size=True)
    wk.deform(wk.select(bones=["superstructure"], names=["prop_shroud"]), dent_shroud, stretch=(0.6, 1.3))
    wk.thin(wk.select(bones=["superstructure"], names=["prop_shroud"], fn=lambda e: wk.center_model(e)[0] < -1.5), keep=0.6, seed=15)

    # ---- aileron superieur de la queue plie vers babord, barre de plongee de babord tordue vers le haut
    fin = wk.select(bones=["superstructure"], names=["fin_top"])
    only(wk, fin, lambda: wk.break_off(["superstructure"], at=(0, 4.2, -44.0), normal=(0, 1, 0), rotate=[("z", -38), ("x", 6)], pivot=(0, 4.2, -44.0),
                                       name="aileron_plie", jag=0.25, seed=16))
    plane = wk.select(bones=["detail"], names=["lit_plane_p", "lit_plane_boss_p"])
    wk.move(plane, pivot=(4.6, -0.85, 32.5), rotate=[("z", 33), ("y", -12)], name="barre_tordue")

    # ---- canot arrache, couche au sol a tribord ; rambardes arrachees, bittes et manches a air de travers
    wk.move(wk.select(bones=["lifeboat"]), pivot=(0.0, 8.6, -19.0), rotate=[("z", 152), ("y", 18)], move=(-11.5, -2.0, 2.0), name="canot_tombe")
    wk.thin(wk.select(bones=["detail"], names=["deck_post", "deck_rail"]), keep=0.45, seed=17)
    wk.jostle(wk.select(bones=["detail"], names=["deck_post", "deck_rail"]), angle=20, shift=0.05, seed=18)
    wk.jostle(wk.select(bones=["detail"], names=["lit_bollard", "lit_deck_vent"]), angle=14, shift=0.04, seed=19)
    # lanterne du kiosque fendue, vitres du kiosque brisees
    wk.hole((-1.0, 13.8, 17.0), (0.9, 0.9, 1.0), bones=["superstructure"], names=["lantern_"], jag=0.5, seed=20)
    wk.jostle(wk.select(bones=["superstructure"], names=["lantern_cap"]), angle=10, shift=0.04, seed=21)
    wk.thin(wk.select(bones=["lights"], names=["lit_glow_front_lamp"]), keep=0.5, seed=22)
    # le mobilier pres des breches renverse
    wk.jostle(wk.select(bones=["furniture"], region=W.Box((-5.5, -4.6, 4.0), (1.5, -0.5, 14.0))), angle=24, shift=0.1, seed=23)
    wk.jostle(wk.select(bones=["furniture"], region=W.Box((2.0, -4.6, -20.0), (5.5, 6.0, -9.0))), angle=24, shift=0.1, seed=24)

    # ---- les pieces tombees reposent sur le sol
    wk.drop("eperon_arrache", -0.35)
    wk.drop("volet_tombe", -0.05)
    wk.drop("pale_arrachee", -0.1)
    wk.drop("canot_tombe", -0.2)


def details(wk):
    up = wk.up()
    top = wk.surface(260, bones=["superstructure", "hull", "detail"], exclude=["lit_"], facing="up", seed=31, y_range=(0.5, 20.0))
    side = wk.surface(240, bones=["hull"], facing="side", seed=32, y_range=(0.3, 10.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.4))
    under = wk.surface(40, bones=["superstructure", "hull"], facing="down", seed=34, y_range=(1.5, 16.0))

    # ---- toutes les variantes : la coursive vue par la breche de tribord et la salle des machines sont sombres
    sh = wk.group("wk_ombre_coque")
    wk.add_box(sh, (1.6, -2.6, 9.0), (0.03, 3.4, 4.4), mat="soot", name="ombre_coursive")
    wk.add_box(sh, (2.2, 2.4, -14.5), (0.03, 5.4, 8.4), mat="soot", name="ombre_machines")

    # ---- classique : rouille, cables qui pendent, brume, gouttes
    C = wk.variant("classique")
    for p, n in under[:10]:
        C.rope(p, length=1.0 + 1.3 * ((p[2] * 3.7) % 1.0), mat="chain" if (p[2] * 7) % 1.0 < 0.3 else "rope")
    for p, n in top[:8]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:6]:
        C.fx("drip", p)

    # ---- sous-marine : algues hautes, varech, balanes, coraux, coquillages, bulles
    S = wk.variant("sous_marine")
    for p, n in top[:60]:
        S.algae(p, h=1.2 + 1.4 * ((p[2] * 7) % 1.0), count=3)
    for p, n in top[60:76]:
        S.algae(p, h=2.0, count=3, mat="kelp")
    for p, n in side[:46]:
        S.barnacles(p, n, count=6, radius=0.5)
    for p, n in top[76:94]:
        S.coral(p, size=1.0)
    for p, n in under[10:16]:
        S.rag(p, length=1.3, width=0.35, mat="algae_brown")
    for p, n in top[94:110]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in top[:64]:
        J.moss(p, n, size=1.3)
    for p, n in side[46:86]:
        J.moss(p, n, size=1.0, mat="moss_dark")
    for p, n in under[16:30]:
        J.vine(p, length=1.8 + 1.4 * ((p[0] * 5.3) % 1.0))
    for p, n in top[64:80]:
        J.fern(p, size=0.8)
    for p, n in top[80:92]:
        J.flower(p)
    for p, n in low[:16]:
        J.root(p, -up + n * 0.4, length=2.0)
    for p, n in top[92:100]:
        J.fx("leaf", p + up * 1.5)
    for p, n in top[100:106]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux qui percent la coque, veines, flammes spectrales, os, chaines, ames
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in top[120:146]:
        M.crystal(p, size=1.1, count=3)
    for p, n in side[86:126]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.6, n=n)
    for p, n in top[146:153]:
        M.flame(p, size=0.45)
    for p, n in top[153:160]:
        M.fx("mist", p + up * 0.3)
    for p, n in top[160:165]:
        M.fx("soul", p + up * 0.8)
    for p, n in top[165:175]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in under[30:35]:
        M.rope(p, length=1.8, mat="chain")


def spots(wk):
    """Devant la breche de tribord (dehors, au sol), dans la coursive basse, et deux points du pont de la carene."""
    wk.spot_ground("trou_dehors", np.array([-11.0, -3.0, 9.0]))
    wk.spot_floor("cale", np.array([-2.0, -3.6, 9.0]))
    # le dessus de la carene : points du repere monde du decor (face au sud), le chemin verifie par une simulation de marche
    # (joueur 0,6 x 1,8, marche de 0,6) : 6,7 blocs praticables ; pont_a sur la plus haute boite sous les pieds du joueur
    wk.spot("pont_a", (-2.72, 15.5, -54.58))
    wk.spot("pont_b", (-2.72, 14.5, -47.9))


def collide(wk):
    """La coque, la carene et le kiosque, les cloisons et planchers (pas le mobilier, l'helice, l'eperon tombe ni les details) ;
    voxels d'un demi-bloc (marches d'un demi-bloc, encore montables)."""
    wk.collide(include=["hull", "superstructure", "rooms"],
               exclude=W.NON_STRUCTURAL + ("lit_ceil", "lantern_", "skeg_strap", "lit_wheelhouse_rail", "prop_shroud", "fin_"), step=0.5)


def main():
    wk = W.Wreck("nautilus")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
