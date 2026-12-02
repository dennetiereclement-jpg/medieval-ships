#!/usr/bin/env python3
"""Epave du voilier elfique (1.38.0) : python3 tools/wreck/generate_wreck_elven_sailboat.py [--fast]

Degats propres au voilier elfique : echoue sur tribord (gite 17 degres, quille et bouchain de tribord enfouis) ; ses
voiles FINES dechirees en lambeaux (la grand-voile a la lune et le foc a la rose des vents troues, des pans arraches) ;
le mat unique brise aux deux cinquiemes, sa tete tombee par-dessus tribord jusqu'au sol en emportant le haut de la
grand-voile et le hunier ; le foc arrache au-dessus de l'etai casse, les haubans et le pataras rompus ; la crosse en col
de cygne de la proue (l'aile doree de l'etrave) cassee et tombee au sol avec sa lanterne, les feuilles dorees de la
poupe arrachees ; coque de babord crevee sous les volutes dorees, bordages arraches, pont creve, plat-bord casse,
bancs renverses, gouvernail arrache couche dans le sable.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def flat(wk, steps):
    """Rotation (modele) d'une piece tombee qui donne, apres la gite, l'orientation `steps` par rapport au navire droit."""
    return wk.posed.R().T @ W.steps_rot(steps)


def fall_angle(wk, pivot, tip, axis, ground, lo=40.0, hi=170.0):
    """Angle (degres, autour de `axis` du modele) qui amene `tip` (tourne autour de `pivot`) a la hauteur `ground` du monde."""
    pivot, tip = np.asarray(pivot, float), np.asarray(tip, float)
    best, err = lo, 1e9
    for a in np.arange(lo, hi, 0.25):
        R = W.axis_rot(axis, a)
        y = wk.world(pivot + R @ (tip - pivot))[1]
        if abs(y - ground) < err:
            best, err = a, abs(y - ground)
    return float(best)


def damage(wk):
    # ---- pose : couche sur tribord (-x), la poupe un peu basse, la quille enfouie
    wk.pose(roll=17.0, pitch=2.5, bury=1.35)

    # ---- coque : babord (le flanc leve) creve sous les volutes dorees, tribord creve au ras du sol
    wk.hole((2.95, 0.35, 3.2), (0.8, 0.95, 1.55), bones=["hull"], jag=0.45, seed=1)
    wk.hole((2.7, -0.9, -5.6), (0.7, 0.7, 1.1), bones=["hull"], jag=0.5, seed=2)
    wk.hole((-2.9, 0.1, -1.5), (0.8, 0.9, 1.8), bones=["hull"], jag=0.45, seed=3)
    # plat-bord arrache a babord vers la poupe et a tribord a l'avant
    wk.hole((2.9, 3.4, -3.0), (0.6, 0.7, 1.6), bones=["hull"], jag=0.5, seed=4)
    wk.hole((-2.7, 3.3, 7.6), (0.6, 0.7, 1.3), bones=["hull"], jag=0.5, seed=5)
    # bordages arraches ici et la sur babord
    wk.thin(wk.select(bones=["hull"], names=["hull_p"], region=W.Box((2.2, -1.6, -2.0), (3.2, 1.6, 1.4))), keep=0.6, seed=6)
    wk.thin(wk.select(bones=["hull"], names=["hull_p", "moulding_p"], region=W.Box((2.0, -1.0, 7.0), (3.2, 2.0, 10.0))), keep=0.65, seed=7)
    # pont creve devant le mat, planches soulevees autour
    wk.hole((0.9, 1.9, 5.6), (1.4, 0.7, 1.9), bones=["deck"], names=["deck"], jag=0.45, seed=8)
    wk.hole((-0.8, 1.9, -7.0), (1.0, 0.7, 1.2), bones=["deck"], names=["deck"], jag=0.5, seed=20)
    wk.jostle(wk.select(bones=["deck"], names=["deck"], region=W.Ball((0.9, 1.9, 5.6), (2.2, 0.8, 2.6)))[::2], angle=12, shift=0.05,
              lift=0.1, seed=9)
    # bancs renverses, coffre deplace
    wk.jostle(wk.select(bones=["deck"], names=["bench", "bow_bench", "chest"]), angle=14, shift=0.08, seed=10)

    # ---- haubans, pataras et etai rompus (ils montaient a la tete du mat), le foc arrache au-dessus de l'etai casse
    wk.remove(wk.select(bones=["ropes"], names=["rope_shroud", "rope_backstay", "rope_top_yard"]))
    stay = wk.break_off(["ropes"], at=(0, 4.8, 0), normal=(0, 1, 0), name="etai_casse", jag=0.2, seed=11, exclude=["rope_main_sheet"])
    wk.remove(wk.groups[stay]["elems"])
    wk.remove(wk.select(bones=["sail_jib"], fn=lambda e: wk.center_model(e)[1] > 4.4))
    wk.thin(wk.select(bones=["sail_jib"]), keep=0.75, seed=12)
    # ---- grand-voile : des pans arraches
    wk.thin(wk.select(bones=["mast"], names=["sail_main"]), keep=0.86, seed=13)
    wk.thin(wk.select(bones=["mast"], names=["sail_top"]), keep=0.75, seed=14)

    # ---- le mat brise a 7 blocs : sa tete tombe par-dessus tribord jusqu'au sol (haut de la grand-voile, hunier, flamme)
    at = np.array([0.0, 7.0, -0.2])
    tip = np.array([0.0, 19.7, -0.2])
    a = fall_angle(wk, at, tip, "z", -0.25)
    wk.break_off(["mast"], at=tuple(at), normal=(0.0, 1.0, 0.05), rotate=[("z", a), ("y", -9.5)], name="mat_tombe", jag=0.25, seed=15)
    wk.jostle(wk.select(bones=["mast"], names=["boom"]), angle=6, shift=0.05, seed=16)

    # ---- la crosse en col de cygne de la proue cassee, tombee au sol devant tribord avec sa lanterne
    wk.break_off(["bow", "lantern_prow"], at=(0.0, 3.0, 14.2), normal=(0.0, 0.85, 0.53), rotate=flat(wk, [("z", 84.5), ("y", 38.0)]),
                 move=(-1.9, 0.0, 1.3), name="crosse_cassee", jag=0.3, seed=17, carry=["lantern_prow"])
    # les feuilles dorees et la lanterne de la poupe arrachees
    wk.thin(wk.select(bones=["stern"], names=["stern_leaf", "stern_web"]), keep=0.45, seed=18)
    wk.remove(wk.select(bones=["lantern_stern"]))
    wk.thin(wk.select(bones=["lanterns"], exclude=["lantern_prow", "lantern_stern"]), keep=0.6, seed=19)

    # ---- gouvernail arrache, couche dans le sable derriere la poupe
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, -0.9, -13.1), rotate=flat(wk, [("x", -86.0), ("y", 24.0)]),
            move=(-1.4, 0.0, -2.2), name="gouvernail_arrache")

    # ---- voiles fines dechirees (trous alpha), flamme en lambeaux
    wk.tear(bones=["mast"], names=["sail_main", "sail_top"], amount=0.42)
    wk.tear(bones=["sail_jib"], amount=0.48)
    wk.tear(bones=["mast"], names=["flag"], amount=0.6)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    wk.drop("crosse_cassee", -0.12)
    wk.drop("gouvernail_arrache", -0.08)


def cursed(wk):
    """La variante maudite (une seule, aux couleurs necrotiques : violet)."""
    M = wk.variant("maudite")
    M.colour = "necrotique"
    return M


def details(wk):
    up = wk.up()
    deck_top = wk.surface(220, bones=["deck", "hull"], facing="up", seed=31, y_range=(0.6, 6.0))
    hull_side = wk.surface(200, bones=["hull"], facing="side", seed=32, y_range=(0.3, 5.0))
    low = wk.surface(60, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.2))
    spars = wk.surface(40, bones=["mast"], names=["mast", "boom"], facing="down", seed=34, y_range=(0.8, 12))
    rails = wk.surface(40, bones=["hull"], names=["gunwale"], facing="up", seed=35)
    curls = wk.surface(24, bones=["bow", "stern"], facing="up", seed=36)
    stump = wk.attach((0.0, 7.05, -0.2))

    # ---- toutes les variantes : l'interieur de la coque vu par les trous est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (1.9, -0.4, 2.6), (0.03, 2.0, 3.6), mat="soot", name="ombre_cale")
    wk.add_box(sh, (-1.95, -0.2, -1.5), (0.03, 2.0, 3.6), mat="soot", name="ombre_cale")

    # ---- classique : lambeaux de voile et cordages qui pendent, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:6]:
        C.rag(p, length=0.8 + 0.8 * ((p[2] * 3.7) % 1.0), width=0.45, mat="cloth")
    for p, n in spars[6:12]:
        C.rope(p, length=0.9 + 0.9 * ((p[1] * 2.3) % 1.0))
    for p, n in rails[:6]:
        C.rope(p, length=1.1)
    for p, n in deck_top[:5]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:4]:
        C.fx("drip", p)

    # ---- sous-marine : algues, varech aux plats-bords, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:40]:
        S.algae(p, h=0.9 + 1.0 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[6:14] + curls[:4]:
        S.algae(p, h=1.5, count=3, mat="kelp")
    for p, n in hull_side[:34]:
        S.barnacles(p, n, count=5, radius=0.4)
    for p, n in deck_top[40:52]:
        S.coral(p, size=0.75)
    for p, n in spars[12:16]:
        S.rag(p, length=1.0, width=0.3, mat="algae_brown")
    for p, n in deck_top[52:62]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes qui pendent du mat tombe et des crosses, fougeres, fleurs, racines
    J = wk.variant("jungle")
    for p, n in deck_top[:44]:
        J.moss(p, n, size=0.9)
    for p, n in hull_side[34:64]:
        J.moss(p, n, size=0.7, mat="moss_dark")
    for p, n in rails[14:24] + spars[16:24] + curls[4:8]:
        J.vine(p, length=1.4 + 1.2 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[44:56]:
        J.fern(p, size=0.6)
    for p, n in deck_top[56:66]:
        J.flower(p)
    for p, n in [q for q in low if wk.world(q[0])[1] < 0.6][:10]:
        J.root(p, -up + n * 0.4, length=0.9)
    for p, n in deck_top[66:71]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[71:74]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : cristaux, veines violettes, flammes, ossements, chaines
    M = cursed(wk)
    for p, n in deck_top[90:104]:
        M.crystal(p, size=0.8, count=3)
    M.crystal(stump, size=1.0, count=4)
    for p, n in curls[8:11]:
        M.crystal(p, size=0.6, count=2)
    for p, n in hull_side[64:84]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.1, n=n)
    for p, n in deck_top[104:108]:
        M.flame(p, size=0.4)
    for p, n in deck_top[108:113]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[113:116]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[116:124]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[24:28]:
        M.rope(p, length=1.5, mat="chain")


def collide(wk):
    """La coque, le pont et les crosses (pas le mat tombe, les voiles, les cordages ni les details)."""
    wk.collide(include=["hull", "deck", "bow", "stern"], exclude=W.NON_STRUCTURAL + ("helm", "lantern", "coil", "bench", "chest", "prow_leaf",
                                                                                   "stern_leaf", "gem", "unlit"))


def spots(wk):
    """Deux points du pont (incline), devant et derriere le mat."""
    wk.spot_floor("pont_a", np.array([-1.0, 2.4, 3.0]))
    wk.spot_floor("pont_b", np.array([-1.0, 2.4, -4.5]))


def main():
    wk = W.Wreck("elven_sailboat")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
