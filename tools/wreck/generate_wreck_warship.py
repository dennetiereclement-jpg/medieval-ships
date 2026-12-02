#!/usr/bin/env python3
"""Epave du grand vaisseau de guerre (1.38.0) : python3 tools/wreck/generate_wreck_warship.py [--fast]

Degats propres au vaisseau de ligne (une epave de BATAILLE) : couche sur tribord (gite 15 degres), quille enfouie ;
flancs CRIBLES DE BOULETS (rangees de petits trous ronds aux planches coupees des deux bords), une grande breche a tribord
au ras du sol par laquelle on entre dans la cale, une autre au milieu de babord ; pont principal creve pres du grand mat ;
galerie de poupe enfoncee (fenetres arrachees), mat de pavillon brise ; grand mat brise au-dessus de la hune, ses mats de
hune et de perroquet tombes au sol a tribord avec leurs voiles ; mat de misaine abattu par-dessus l'avant de tribord,
couche au sol ; mat d'artimon etete ; beaupre casse, le bout pendant, foc arrache ; CANONS : deux tombes par les sabords
au sol, d'autres manquants, un canon de pont renverse et un autre roule a travers le pont, un tombe par le pavois creve ;
la chaloupe arrachee du pont, retournee au sol ; gouvernail arrache ; voiles dechirees, cordages arraches, lanternes
eteintes.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv


def settle(wk):
    """Place d'apres la COQUE seule : largeur centree sur l'ancre, quille a -bury, la proue 1.5 bloc devant l'ancre."""
    R = wk.posed.R()
    hull = np.vstack([wk.corners_model(e) for e in wk.select(bones=["hull"])]) @ R.T
    allp = wk.all_points(details=False) @ R.T
    wk.posed.offset = np.array([-(hull[:, 0].min() + hull[:, 0].max()) / 2, -hull[:, 1].min(), 1.5 - allp[:, 2].max()])
    wk.auto_offset = False


def moved(wk, name, elems, rot, mv):
    c = np.mean([wk.center_model(e) for e in elems], 0)
    return wk.move(elems, pivot=c, rotate=rot, move=mv, name=name)


def damage(wk):
    # ---- pose : couche sur tribord, la proue un peu relevee, quille et bouchain de tribord enfouis
    wk.pose(roll=15.0, pitch=-1.2, bury=1.3)
    settle(wk)

    # ---- breche de tribord au ras du sol (entree de la cale) ; grande breche au milieu de babord
    wk.hole((-6.45, 0.35, -2.2), (1.5, 1.95, 2.5), bones=["hull", "guns"], jag=0.4, seed=1)
    wk.hole((6.4, 1.8, 6.5), (1.3, 1.5, 2.0), bones=["hull", "guns"], jag=0.45, seed=2)
    # flancs cribles de boulets : rangees de petits trous ronds aux deux bords (planches coupees)
    balls = [(-6.6, 3.6, 9.6, 0.55), (-6.5, 5.2, 13.9, 0.5), (-6.6, 3.2, -10.6, 0.6), (-6.4, 5.4, -14.2, 0.5), (-6.2, 4.6, -20.5, 0.55),
             (-6.6, 2.6, 17.4, 0.5), (-6.7, 4.8, 4.4, 0.45), (6.6, 3.4, -4.6, 0.55), (6.5, 5.3, -9.8, 0.5), (6.6, 2.9, -15.2, 0.6),
             (6.3, 4.4, 15.8, 0.5), (6.6, 3.9, 0.6, 0.45), (6.2, 5.6, -21.4, 0.5), (6.0, 2.5, 20.6, 0.5)]
    for i, (x, y, z, r) in enumerate(balls):
        wk.hole((x, y, z), (0.6, r, r * 1.1), bones=["hull", "stern"], jag=0.35, seed=10 + i)
    wk.thin(wk.select(bones=["hull"], region=W.Box((5.2, -2.5, -8.0), (7.0, 0.8, -1.0))), keep=0.6, seed=3)
    # pont principal creve pres du grand mat (planches soulevees), pavois de tribord creve ou un canon de pont est tombe
    wk.hole((2.1, 4.4, 4.2), (1.6, 0.6, 2.3), bones=["deck"], names=["deck_main"], jag=0.45, seed=4)
    wk.jostle(wk.select(bones=["deck"], names=["deck_main", "hatch"], region=W.Ball((2.1, 4.4, 4.2), (3.0, 0.8, 3.6)))[::2], angle=12, shift=0.06,
              lift=0.1, seed=5)
    wk.hole((-6.3, 5.9, 3.5), (0.6, 0.9, 1.1), bones=["hull"], jag=0.5, seed=6)
    # galerie de poupe enfoncee, fenetres arrachees ; mat de pavillon brise
    wk.hole((0.6, 9.0, -31.6), (2.3, 1.7, 1.6), bones=["stern"], jag=0.45, seed=7)
    wk.hole((-4.6, 8.4, -27.5), (1.0, 1.3, 1.5), bones=["stern"], jag=0.5, seed=8)
    wk.remove(wk.select(bones=["flag_stern"]))
    wk.remove(wk.select(bones=["stern"], names=["ensign_staff"]))

    # ---- cordages : ceux qui montaient aux mats brises n'ont plus d'attache (retires), les autres a moitie arraches
    def floating(e):
        c = wk.corners_model(e)
        z = wk.center_model(e)[2]
        return c[:, 1].max() > (10.5 if z > 10.0 else 18.5 if z < -9.0 else 21.5)
    wk.remove(wk.select(bones=["ropes", "rope_furl"], fn=floating))
    wk.thin(wk.select(bones=["ropes"]), keep=0.5, seed=9)
    wk.remove(wk.select(bones=["jib"]))

    # ---- grand mat brise au-dessus de la hune : mats de hune et de perroquet tombes au sol a tribord, voiles comprises
    wk.thin(wk.select(bones=["brace_main_topsail", "brace_main_topgallant"]), keep=0.6, seed=21)
    wk.break_off(["mainmast"], at=(0, 21.9, 0.4), normal=(0.03, 1, 0.0), exclude=["brace_main_course"], rotate=[("y", 90.0), ("z", 76.0), ("y", -24.0)],
                 name="mat_hune_tombe", jag=0.18, seed=22, drop=["flag_main"])
    # ---- misaine abattue par-dessus l'avant de tribord (avec sa basse voile), couchee au sol
    wk.thin(wk.select(bones=["brace_fore_course", "brace_fore_topsail", "brace_fore_topgallant"]), keep=0.55, seed=23)
    wk.break_off(["foremast"], at=(0, 10.0, 18.3), normal=(0.0, 1, 0.03), rotate=[("y", 90.0), ("z", 77.0), ("y", 38.0)], name="misaine_abattue", jag=0.2,
                 seed=24, drop=["flag_fore"], carry=["brace_fore_course"])
    # ---- artimon etete (son mat de hune perdu), la voile latine dechiree
    wk.remove(wk.select(bones=["brace_mizzen_topsail", "sail_mizzen_topsail"]))
    wk.break_off(["mizzen"], at=(0, 17.95, -13.0), normal=(0, 1, 0), exclude=["lateen", "sail_mizzen"], name="artimon_perdu", jag=0.18, seed=25)
    wk.remove([e for e in wk.groups[[G["name"] for G in wk.groups].index("artimon_perdu")]["elems"] if e.alive])
    wk.thin(wk.select(bones=["brace_main_course"]), keep=0.75, seed=26)
    wk.jostle(wk.select(bones=["brace_main_course"], names=["yard"]), angle=6, shift=0.05, seed=27)
    # ---- beaupre casse, son bout pend (bout-dehors et civadiere)
    wk.break_off(["bow"], at=(0, 9.4, 30.6), normal=(0, 0.45, 1), exclude=["figurehead", "stem", "knee", "head_", "trailboard", "beakhead", "anchor",
                                                                             "cathead", "hawse", "bow_breast"],
                 rotate=[("x", 47.0), ("z", -8.0)], name="beaupre_pendant", jag=0.15, seed=28)
    wk.tear(bones=["brace_", "sail_"], amount=0.46)

    # ---- canons : deux tombes par les sabords de tribord, d'autres manquants ; canons de pont renverses, un tombe dehors
    moved(wk, "canon_tombe_a", wk.select(bones=["cannon_r3"]), [("z", 63.0), ("y", 31.0)], (-1.8, 0, 0.4))
    moved(wk, "canon_tombe_b", wk.select(bones=["cannon_r9"]), [("x", 27.0), ("y", -48.0)], (-2.1, 0, -0.7))
    wk.remove(wk.select(bones=["cannon_r16", "cannon_r20", "cannon_l17", "cannon_l5"]))
    moved(wk, "canon_pont_dehors", wk.select(bones=["cannon_r27"]), [("z", 78.0), ("y", 24.0)], (-3.6, 0, 0.8))
    moved(wk, "canon_pont_roule", wk.select(bones=["cannon_l26"]), [("y", 161.0), ("z", -9.5)], (-5.6, 0.32, -0.6))
    moved(wk, "canon_pont_renverse", wk.select(bones=["cannon_l28"]), [("x", 84.0), ("y", 22.0)], (-1.7, 0.42, 0.2))
    # ---- la chaloupe arrachee du pont, retournee au sol a tribord ; tonneaux renverses ; gouvernail arrache
    moved(wk, "chaloupe_retournee", wk.select(bones=["ship_boat"]), [("z", 176.0), ("y", 21.0)], (-11.5, 0, 3.5))
    for i, nm in enumerate(("barrel_0", "barrel_2", "barrel_lying")):
        el = wk.select(bones=["deck"], names=[nm])
        moved(wk, "tonneau_%d" % i, el, [("z", 87.0 + 9 * i), ("y", 30.0 * i - 20)], (-1.2 - 0.9 * i, -0.15, 0.4 - 0.5 * i))
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, 1.0, -28.2), rotate=[("z", 79.0), ("y", -33.0)], move=(-2.2, 0, -2.0), name="gouvernail_arrache")
    wk.thin(wk.select(bones=["lanterns"]), keep=0.65, seed=29)
    wk.jostle(wk.select(bones=["lanterns"]), angle=18, shift=0.04, seed=30)

    # ---- les pieces tombees reposent sur le sol (apres la gite)
    wk.drop("mat_hune_tombe", -0.3)
    wk.drop("misaine_abattue", -0.3)
    for nm in ("canon_tombe_a", "canon_tombe_b", "canon_pont_dehors", "gouvernail_arrache"):
        wk.drop(nm, -0.08)
    wk.drop("chaloupe_retournee", -0.05)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(300, bones=["deck", "forecastle", "stern", "cabin"], facing="up", seed=31, exclude=["ship_boat"])
    hull_side = wk.surface(260, bones=["hull"], facing="side", seed=32, y_range=(0.3, 9.0))
    low = wk.surface(90, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.6))
    spars = wk.surface(50, bones=["mainmast", "foremast", "mizzen", "mat_hune_tombe", "misaine_abattue"], exclude=["brace_", "sail"], facing="down",
                       seed=34, y_range=(1.5, 30))
    rails = wk.surface(50, bones=["hull", "forecastle", "stern"], facing="up", seed=35, y_range=(4.5, 14))
    stump = wk.attach((0.0, 10.05, 18.3))

    # ---- toutes les variantes : l'interieur de la cale vu par la breche de tribord est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (2.5, 0.2, -2.2), (0.03, 3.4, 5.6), mat="soot", name="ombre_cale")
    wk.add_box(sh, (-1.6, -1.55, -2.2), (7.6, 0.03, 5.6), mat="tar", name="ombre_fond")

    # ---- classique : cordages et lambeaux qui pendent des mats et des vergues, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:10]:
        C.rope(p, length=1.0 + 1.5 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[10:16]:
        C.rag(p, length=1.2, width=0.5)
    for p, n in rails[:6]:
        C.rope(p, length=1.5)
    for p, n in deck_top[:7]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues hautes, varech aux pavois, balanes sur la coque, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:50]:
        S.algae(p, h=1.2 + 1.3 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[6:16]:
        S.algae(p, h=1.8, count=3, mat="kelp")
    for p, n in hull_side[:42]:
        S.barnacles(p, n, count=6, radius=0.5)
    for p, n in deck_top[50:64]:
        S.coral(p, size=0.9)
    for p, n in spars[16:22]:
        S.rag(p, length=1.3, width=0.35, mat="algae_brown")
    for p, n in deck_top[64:76]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse, lianes, fougeres, racines, fleurs, feuilles, insectes
    J = wk.variant("jungle")
    for p, n in deck_top[:56]:
        J.moss(p, n, size=1.2)
    for p, n in hull_side[42:80]:
        J.moss(p, n, size=0.95, mat="moss_dark")
    for p, n in rails[16:28] + spars[22:34]:
        J.vine(p, length=2.0 + 1.5 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[76:92]:
        J.fern(p, size=0.75)
    for p, n in deck_top[92:102]:
        J.flower(p)
    for p, n in low[5:18]:
        J.root(p, -up + n * 0.4, length=2.0)
    for p, n in deck_top[102:108]:
        J.fx("leaf", p + up * 1.6)
    for p, n in deck_top[108:112]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux et veines lumineux, flammes spectrales, brume, ames, os, chaines
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[130:148]:
        M.crystal(p, size=0.9, count=3)
    M.crystal(stump, size=1.1, count=4)
    M.crystal(wk.attach((0.0, 21.95, 0.4)), size=1.0, count=4)
    for p, n in hull_side[90:114]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.4, n=n)
    for p, n in deck_top[148:154]:
        M.flame(p, size=0.45)
    for p, n in deck_top[154:160]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[160:165]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[165:177]:
        M.box(M.bone("os"), p + up * 0.06, (0.36, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in spars[34:38]:
        M.rope(p, length=1.8, mat="chain")


def spots(wk):
    """Points nommes : devant la breche de tribord (dehors), dans la cale, deux points du pont principal."""
    wk.spot_ground("trou_dehors", np.array([-10.5, 0.35, -2.2]))
    wk.spot_floor("cale", np.array([-2.6, -0.8, -2.2]))
    wk.spot_floor("pont_a", np.array([-3.0, 5.6, 9.0]))
    wk.spot_floor("pont_b", np.array([-3.0, 5.6, -3.5]))


def collide(wk):
    """Coque, ponts, gaillard, chateau arriere et grande cabine (pas les mats, voiles, canons, chaloupe ni details)."""
    wk.collide(include=["hull", "deck", "stern", "forecastle", "cabin", "bow"],
               exclude=W.NON_STRUCTURAL + ("lantern", "ship_boat", "capstan", "coil", "barrel", "bucket", "crate", "fife", "helm", "cannon", "gun",
                                           "figurehead", "bowsprit", "jibboom", "jack_staff", "spritsail", "belfry", "anchor", "cathead", "arms_",
                                           "crest_", "cabin_arms", "cabin_books", "cabin_chest", "qd_handrail", "beaupre", "taffrail_crest",
                                           "stern_term"))


def main():
    wk = W.Wreck("warship")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
