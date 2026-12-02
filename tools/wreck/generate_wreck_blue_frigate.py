#!/usr/bin/env python3
"""Epave du grand navire aux voiles bleues (1.38.0) : python3 tools/wreck/generate_wreck_blue_frigate.py [--fast]

Degats propres a la fregate : couchee sur BABORD (gite 13 degres, l'avant un peu bas, la quille enfouie) ; les SABORDS de
tribord ENFONCES (la batterie basse eventree, mantelets arraches, un canon renverse dans l'entrepont, un autre culbute sur
le pont) ; MATS BRISES : le mat de misaine casse a quatre blocs au-dessus du pont, sa partie haute couchee en travers du
pavois de babord, la tete plantee dans le sable devant l'etrave, sa vergue basse tombee en travers du pont ; le grand mat
debout mais etete (perroquet arrache), ses voiles bleues dechirees ; le mat d'artimon etete, sa corne tombee, la brigantine
en lambeaux ; beaupre et bout-dehors casses et tombes sous l'etrave, focs arraches ; coque de babord crevee au ras du sol,
avant de tribord creve, pont creve, pavois casses, fenetres de poupe brisees, grand fanal de poupe tombe, gouvernail
degonde, cordages rompus.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def flat(wk, steps):
    """Rotation (modele) d'une piece tombee qui donne, apres la gite, l'orientation `steps` par rapport au navire droit."""
    return wk.posed.R().T @ W.steps_rot(steps)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def turn(a, b):
    """Rotation minimale qui amene la direction a sur la direction b."""
    a, b = unit(a), unit(b)
    k = np.cross(a, b)
    s = np.linalg.norm(k)
    if s < 1e-9:
        return np.eye(3)
    return W.axis_rot(k / s, float(np.degrees(np.arctan2(s, a @ b))))


def lay(wk, p0, p1, A, direction, spin=0.0):
    """Rotation et deplacement (modele) d'une piece d'axe p0 -> p1 (modele) dont le bout p0 vient au point A du MONDE et
    l'axe suit `direction` (monde) ; spin : rotation sur son axe. Renvoie (pivot, rotation, deplacement) pour move/break_off."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d_to = wk.posed.R().T @ unit(direction)
    R = turn(p1 - p0, d_to)
    if spin:
        R = W.axis_rot(d_to, spin) @ R
    return p0, R, wk.model_of_world(A) - p0


def splinters(wk, c, r, n, seed=0, inward=(1.0, 0.0, 0.0)):
    """Eclats de bordage au bord d'un trou de la coque (ellipse de centre c, demi-axes r, sur un flanc de normale -inward) :
    lattes brisees qui pointent vers le centre du trou, rabattues vers l'interieur (sabord enfonce)."""
    rng = np.random.default_rng(seed)
    g = wk.group(wk.numbered("wk_eclats"))
    c, r, inward = np.asarray(c, float), np.asarray(r, float), unit(inward)
    for k in range(n):
        t = 2 * np.pi * (k + rng.random() * 0.6) / n
        rim = c + np.array([0.0, r[1] * np.cos(t), r[2] * np.sin(t)]) * (0.92 + 0.12 * rng.random())
        d = unit((c - rim) * (0.5 + 0.4 * rng.random()) + inward * (0.35 + 0.5 * rng.random()) + rng.normal(size=3) * 0.12)
        L = 0.35 + 0.45 * rng.random()
        F = W.Details(wk, "seche")._frame(d, float(rng.random() * 180))
        wk.add_box(g, rim + d * L / 2, (0.1 + 0.08 * rng.random(), L, 0.05 + 0.03 * rng.random()), frame=F,
                   mat="wood_old" if k % 3 else "wood_dark", name="eclat")


def damage(wk):
    # ---- pose : couchee sur babord (+x en bas), l'avant un peu bas, la quille enfouie
    wk.pose(roll=-13.0, pitch=-2.0, bury=1.7)

    # ---- sabords de tribord (le flanc leve) enfonces : la batterie basse eventree en trois breches
    for i, (z, r) in enumerate([(-3.0, (0.75, 0.95, 2.3)), (4.5, (0.7, 0.85, 1.0)), (10.4, (0.65, 0.8, 0.9))]):
        wk.hole((-4.85, 3.9, z), r, bones=["hull", "detail"], jag=0.45, seed=1 + i)
    wk.remove(wk.select(bones=["detail"], names=["gunport_lid_s2", "gunport_hinge_s2", "gunport_lid_s3", "gunport_hinge_s3",
                                                  "gunport_lid_s5", "gunport_hinge_s5", "gunport_lid_s7", "gunport_hinge_s7"]))
    wk.jostle(wk.select(bones=["detail"], names=["gunport_lid_s"]), angle=24, shift=0.05, seed=5)
    # un canon de la batterie basse renverse en arriere dans l'entrepont, un autre culbute sur le pont
    gun = wk.select(bones=["furniture"], names=["lit_gun_hold_s16"])
    wk.move(gun, pivot=(-3.7, 2.1, -4.5), rotate=[("z", -27.5), ("y", 33.0)], move=(1.1, 0.25, 0.6), name="canon_renverse")
    gun2 = wk.select(bones=["deck"], names=["gun_deck_s28"])
    wk.move(gun2, pivot=(-3.3, 5.7, 8.0), rotate=[("z", -92.5), ("y", 21.0)], move=(1.4, 0.0, -0.4), name="canon_culbute")
    # ---- babord (le cote bas) creve au ras du sol, l'avant de tribord creve, un trou sous la poupe
    wk.hole((4.9, 1.0, -2.0), (1.2, 1.5, 2.5), bones=["hull", "detail"], jag=0.4, seed=6)
    wk.hole((-3.9, 1.6, 15.2), (1.0, 1.2, 1.6), bones=["hull", "bow"], jag=0.45, seed=7, exclude=["figurehead"])
    wk.hole((3.6, 3.2, -15.6), (1.0, 1.1, 1.3), bones=["hull", "sterncastle"], jag=0.5, seed=8)
    # bordages arraches sur le flanc leve
    wk.thin(wk.select(bones=["hull"], names=["hull_s"], region=W.Box((-5.3, -1.5, -12.0), (-3.6, 2.8, -7.0))), keep=0.6, seed=9)
    wk.thin(wk.select(bones=["hull"], names=["hull_s", "wale_s"], region=W.Box((-5.3, 4.8, 12.5), (-3.5, 8.0, 15.5))), keep=0.55, seed=10)
    # pavois casses
    wk.hole((-4.6, 8.3, -6.5), (0.8, 1.1, 2.0), bones=["hull"], jag=0.5, seed=11)
    wk.hole((4.6, 8.3, 9.5), (0.8, 1.1, 1.8), bones=["hull"], jag=0.5, seed=12)
    # pont creve devant le grand mat, planches soulevees
    wk.hole((0.9, 5.6, 1.0), (1.4, 0.6, 1.9), bones=["deck"], names=["deck"], jag=0.45, seed=13)
    wk.jostle(wk.select(bones=["deck"], names=["deck"], region=W.Ball((0.9, 5.6, 1.0), (2.6, 0.8, 3.0)))[::2], angle=13, shift=0.05,
              lift=0.1, seed=14)
    # fenetres de poupe brisees, grand fanal de poupe arrache
    wk.thin(wk.select(bones=["sterncastle"], names=["unlit_stern_window"]), keep=0.35, seed=15)
    wk.hole((-1.6, 9.6, -18.0), (1.1, 0.9, 0.7), bones=["sterncastle"], jag=0.5, seed=16, exclude=["great_stern_lantern"])
    wk.move(wk.select(bones=["sterncastle"], names=["great_stern_lantern"]), pivot=(0.0, 11.3, -17.9), rotate=flat(wk, [("x", -97.0), ("y", 33.0)]),
            move=(1.8, 0.0, -2.6), name="fanal_tombe")

    # ---- cordages : ceux qui montaient aux parties brisees n'ont plus d'attache, les autres a moitie arraches
    def floating(e):
        top = wk.corners_model(e)[:, 1].max()
        z = wk.center_model(e)[2]
        return top > (10.8 if z > 1.5 else (23.5 if z > -9.0 else 13.8))
    wk.remove(wk.select(bones=["ropes", "rope_slack", "rope_furl"], fn=floating))
    wk.thin(wk.select(bones=["ropes"]), keep=0.6, seed=17)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=18)

    # ---- misaine : huniers, perroquets, vergues et flamme arraches ; la vergue basse tombee en travers du pont ; le mat casse a
    # 11.5 blocs, sa partie haute couchee sur le pavois de babord, la tete plantee dans le sable devant l'etrave
    wk.remove(wk.select(bones=["brace_fore_topsail", "brace_fore_topgallant", "flag_fore"]))
    wk.remove(wk.select(bones=["sail_jibs"]))
    wk.remove(wk.select(bones=["brace_fore_course"], exclude=["fore_course_yard"]))
    yard = wk.select(bones=["brace_fore_course"], names=["fore_course_yard"])
    wk.freeze()
    A = wk.world((-2.6, 5.74, -1.0)) + np.array([0, 0.3, 0])
    B = wk.world((2.9, 5.74, 12.0)) + np.array([0, 0.3, 0])
    piv, R, mv = lay(wk, (-6.9, 15.4, 11.0), (7.4, 15.4, 2.1), A, B - A, spin=90.0)
    wk.move(yard, pivot=piv, rotate=R, move=mv, name="vergue_tombee")
    rail = wk.world((4.35, 9.36, 13.5)) + np.array([0, 0.42, 0])
    L = 17.2
    s = (rail[1] - 0.35) / L
    d = np.array([0.62 * np.sqrt(1 - s * s), -s, 0.78 * np.sqrt(1 - s * s)])
    piv, R, mv = lay(wk, (0.0, 11.5, 6.45), (0.0, 28.5, 6.75), rail, d, spin=17.0)
    wk.break_off(["mast_fore"], at=(0.0, 11.5, 6.45), normal=(0.0, 1.0, 0.03), pivot=piv, rotate=R, move=mv, name="misaine_couchee",
                 jag=0.25, seed=19)
    # ---- grand mat etete : le perroquet et sa voile arraches
    wk.remove(wk.select(bones=["brace_main_topgallant", "flag_main"]))
    stub = wk.break_off(["mast_main"], at=(0.0, 24.6, -3.5), normal=(0.0, 1.0, 0.0), name="perroquet_perdu", jag=0.25, seed=20)
    wk.remove(wk.groups[stub]["elems"])
    wk.thin(wk.select(bones=["brace_main_course", "brace_main_topsail"], exclude=["main_course_yard", "main_topsail_yard"]), keep=0.86, seed=21)
    # ---- artimon etete (mat de hune et hunier perdus), la corne tombee sur la dunette, la brigantine en lambeaux
    wk.remove(wk.select(bones=["brace_mizzen_topsail", "flag_mizzen"]))
    stub = wk.break_off(["mast_mizzen"], at=(0.0, 15.2, -13.6), normal=(0.0, 1.0, 0.0), name="artimon_perdu", jag=0.25, seed=22,
                        exclude=["sail_spanker", "gaff", "boom"])
    wk.remove(wk.groups[stub]["elems"])
    wk.thin(wk.select(bones=["sail_spanker"]), keep=0.6, seed=23)
    wk.jostle(wk.select(bones=["mast_mizzen"], names=["gaff"]), angle=9, shift=0.1, seed=24)
    # ---- beaupre casse a l'etrave : le bout-dehors et le beaupre tombes sous l'avant
    wk.break_off(["bow"], at=(0.0, 9.0, 21.0), normal=(0.0, 0.35, 1.0), rotate=flat(wk, [("x", 24.0), ("y", -28.0)]), move=(0.6, 0.0, 1.2),
                 name="beaupre_tombe", jag=0.2, seed=25, exclude=["figurehead", "head_rail", "anchor", "stem", "cathead"])
    # ---- gouvernail degonde
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, 5.5, -18.1), rotate=[("y", 21.0), ("x", 7.5)], name="gouvernail_degonde")

    # ---- voiles bleues dechirees, pavillons en lambeaux
    wk.tear(bones=["brace_", "sail_spanker"], amount=0.45)
    wk.tear(bones=["flag_"], amount=0.55)
    # ---- les pieces tombees au sol
    wk.drop("fanal_tombe", -0.08)
    wk.drop("canon_culbute", wk.world((-2.0, 5.74, 7.6))[1] - 0.04)
    wk.drop("vergue_tombee", wk.world((0.2, 5.74, 5.5))[1] - 0.12)
    # ---- eclats de bois autour des sabords enfonces (enfonces vers l'interieur)
    splinters(wk, (-4.95, 3.9, -3.0), (0.8, 1.0, 2.4), 16, seed=41)
    splinters(wk, (-4.95, 3.9, 4.5), (0.75, 0.9, 1.05), 9, seed=42)
    splinters(wk, (-4.85, 3.9, 10.4), (0.7, 0.85, 0.95), 8, seed=43)
    wk.drop("beaupre_tombe", -0.35)


def cursed(wk):
    """La variante maudite (une seule, aux couleurs necrotiques : violet)."""
    M = wk.variant("maudite")
    M.colour = "necrotique"
    return M


def details(wk):
    up = wk.up()
    deck_top = wk.surface(300, bones=["deck", "sterncastle", "bow"], facing="up", seed=31, y_range=(1.0, 14.0))
    hull_side = wk.surface(260, bones=["hull"], facing="side", seed=32, y_range=(0.3, 11.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.3))
    spars = wk.surface(50, bones=["mast_"], names=["fore_", "main_", "mizzen_", "gaff", "boom"], facing="down", seed=34, y_range=(1.0, 26))
    rails = wk.surface(50, bones=["hull"], names=["rail_cap", "bulwark"], facing="up", seed=35)
    stump = wk.attach((0.0, 11.6, 6.45))

    # ---- toutes les variantes : l'entrepont vu par les breches est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (-2.4, 3.2, 0.5), (0.03, 2.2, 13.0), mat="soot", name="ombre_cale")
    wk.add_box(sh, (2.6, 1.2, -2.0), (0.03, 2.4, 5.0), mat="soot", name="ombre_cale")

    # ---- classique : cordages et lambeaux de voile bleue qui pendent, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:10]:
        C.rope(p, length=1.2 + 1.4 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[10:18]:
        C.rag(p, length=1.3, width=0.55, mat="cloth")
    for p, n in rails[:8]:
        C.rope(p, length=1.6)
    for p, n in deck_top[:7]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:6]:
        C.fx("drip", p)

    # ---- sous-marine : algues hautes, varech aux pavois, balanes, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:56]:
        S.algae(p, h=1.2 + 1.3 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[8:20]:
        S.algae(p, h=1.9, count=3, mat="kelp")
    for p, n in hull_side[:44]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in deck_top[56:72]:
        S.coral(p, size=0.95)
    for p, n in spars[18:25]:
        S.rag(p, length=1.3, width=0.35, mat="algae_brown")
    for p, n in deck_top[72:86]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, fleurs, racines, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:60]:
        J.moss(p, n, size=1.15)
    for p, n in hull_side[44:84]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[20:34] + spars[25:37]:
        J.vine(p, length=1.9 + 1.5 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[60:76]:
        J.fern(p, size=0.7)
    for p, n in deck_top[76:88]:
        J.flower(p)
    for p, n in [q for q in low if wk.world(q[0])[1] < 0.7][:12]:
        J.root(p, -up + n * 0.4, length=1.5)
    for p, n in deck_top[88:95]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[95:99]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique) : cristaux, veines violettes, flammes, ossements, chaines
    M = cursed(wk)
    for p, n in deck_top[110:128]:
        M.crystal(p, size=0.9, count=3)
    M.crystal(stump, size=1.2, count=4)
    for p, n in hull_side[84:108]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.4, n=n)
    for p, n in deck_top[128:134]:
        M.flame(p, size=0.45)
    for p, n in deck_top[134:140]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[140:144]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[144:156]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[37:42]:
        M.rope(p, length=1.9, mat="chain")


def collide(wk):
    """Coque, ponts, chateau arriere, etrave et entreponts (pas les mats, voiles, cordages, canons ni details)."""
    wk.collide(include=["hull", "deck", "sterncastle", "bow", "rooms", "fittings"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "figurehead", "gun_", "capstan", "coil", "lit_gun", "great_stern", "anchor",
                                           "bowsprit", "jib_boom", "unlit"))


def spots(wk):
    """Deux points du pont principal (incline), devant et derriere le grand mat."""
    wk.spot_floor("pont_a", np.array([-2.2, 6.0, 8.0]))
    wk.spot_floor("pont_b", np.array([-2.2, 6.0, -6.5]))


def main():
    wk = W.Wreck("blue_frigate")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
