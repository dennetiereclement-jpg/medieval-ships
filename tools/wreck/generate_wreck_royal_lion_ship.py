#!/usr/bin/env python3
"""Epave du navire royal au lion (1.38.0) : python3 tools/wreck/generate_wreck_royal_lion_ship.py [--fast]

Degats propres au navire royal : couche sur tribord (gite 20 degres, la quille profondement enfouie) ; la FIGURE DE PROUE
au lion CASSEE (la tete couronnee de criniere, les crocs et les griffes tombes dans le sable sous l'etrave), le beaupre
et le bout-dehors casses ; le CHATEAU ARRIERE EFFONDRE (la dunette a fenetres en arcades tassee sur elle-meme, son toit
bleu creve et affaisse, ses murs ecartes, la lanterne de la tourelle tombee, le mat d'artimon etete couche en travers du
toit effondre, la galerie et les fenetres de poupe brisees) ; le grand mat brise a six blocs du pont, abattu par-dessus
le pavois de tribord jusque dans le sable (vergues et voiles arrachees) ; la misaine debout, ses voiles au lion dechirees ;
une breche a tribord au ras du sol par laquelle on entre dans la cale, babord creve, pont creve, pavois et ecus arraches,
gouvernail arrache couche dans le sable, cordages rompus, lanternes eteintes.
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
    """(pivot, rotation, deplacement) d'une piece d'axe p0 -> p1 (modele) dont le bout p0 vient au point A du MONDE et
    l'axe suit `direction` (monde)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d_to = wk.posed.R().T @ unit(direction)
    R = turn(p1 - p0, d_to)
    if spin:
        R = W.axis_rot(d_to, spin) @ R
    return p0, R, wk.model_of_world(A) - p0


def collapse(P):
    """La dunette (au-dessus de y 8.6, en arriere de z -11.2) tassee : murs ecrases et ecartes, toit creve et affaisse au
    milieu, le tout un peu couche vers l'arriere."""
    P = np.atleast_2d(np.asarray(P, float))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    w = np.clip((-11.2 - z) / 1.2, 0, 1)
    h = np.maximum(y - 8.6, 0)
    u, v = x / 5.2, (z + 16.0) / 4.6
    bowl = np.clip(1 - u * u - v * v, 0, 1)
    k = np.clip(h / 3.0, 0, 1.3)
    out = P.copy()
    out[:, 1] = 8.75 + h * (0.44 - 0.2 * bowl) - 0.8 * bowl * np.clip(h / 3.0, 0, 1) + 0.14 * np.sin(x * 2.1 + z * 1.3) * k
    out[:, 0] = x * (1 + 0.16 * k) - 0.35 * k
    out[:, 2] = z - 0.14 * h + 0.08 * np.sin(x * 1.7) * k
    out[:, 1] = np.where(y > 8.6, out[:, 1], y)
    return P + w[:, None] * (out - P)


def damage(wk):
    # ---- pose : couche sur tribord (-x en bas), la quille profondement enfouie : le plancher de la cale au ras du sol a tribord
    wk.pose(roll=20.0, pitch=1.5, bury=3.15)

    # ---- breche a tribord au ras du sol, dans la cale (on y entre a pied), et l'entrepont sombre derriere
    wk.hole((-5.7, 1.7, 5.0), (1.35, 1.9, 2.3), bones=["hull", "detail"], jag=0.4, seed=1)
    wk.hole((-5.7, 2.6, 5.0), (1.35, 1.3, 2.3), bones=["rooms"], names=["lit_hold_wall", "lit_wall", "lit_ceil"], jag=0.4, seed=23)
    # babord (le flanc leve) creve, l'avant de tribord creve au ras du sol
    wk.hole((5.9, 4.4, 6.0), (1.0, 1.2, 1.8), bones=["hull", "rooms", "detail"], jag=0.45, seed=2)
    wk.hole((-4.9, 1.0, 15.0), (1.1, 1.3, 1.7), bones=["hull", "rooms", "detail"], jag=0.45, seed=3)
    wk.thin(wk.select(bones=["hull"], names=["hull_p"], region=W.Box((5.0, -1.0, -12.0), (6.4, 3.0, -7.0))), keep=0.6, seed=4)
    wk.thin(wk.select(bones=["hull"], names=["hull_p", "wale_p"], region=W.Box((5.0, 1.0, 11.0), (6.4, 6.0, 14.0))), keep=0.6, seed=5)
    # pont creve au pied du grand mat, planches soulevees
    wk.hole((1.4, 7.0, 3.5), (1.5, 0.7, 2.0), bones=["deck"], names=["deck"], jag=0.45, seed=6)
    wk.jostle(wk.select(bones=["deck"], names=["deck"], region=W.Ball((1.4, 7.0, 3.5), (2.8, 0.9, 3.2)))[::2], angle=13, shift=0.05,
              lift=0.1, seed=7)
    # le pavois de tribord defonce la ou le grand mat est passe, celui de babord casse a l'avant ; des ecus arraches
    wk.hole((-5.7, 9.3, -1.6), (0.9, 1.5, 1.9), bones=["hull", "detail"], jag=0.5, seed=8)
    wk.hole((5.6, 9.0, 13.0), (0.8, 1.2, 1.6), bones=["hull", "detail"], jag=0.5, seed=9)
    wk.remove(wk.select(bones=["detail"], names=["shield", "hull_banner"], region=W.Box((-7.0, 2.0, -4.0), (-4.0, 8.0, 8.0))))
    wk.remove(wk.select(bones=["detail"], names=["shield", "hull_banner"], region=W.Box((4.0, 2.0, 4.0), (7.0, 8.0, 8.0))))

    # ---- le chateau arriere effondre : le toit creve, la dunette tassee, la lanterne de tourelle tombee, la poupe brisee
    wk.hole((0.3, 13.2, -15.8), (2.2, 1.6, 2.4), bones=["sterncastle"], jag=0.5, seed=10)
    wk.hole((-4.9, 10.3, -17.0), (0.8, 1.2, 1.6), bones=["sterncastle", "rooms"], jag=0.5, seed=11)
    wk.hole((4.8, 10.4, -15.0), (0.9, 1.3, 2.2), bones=["sterncastle", "rooms"], jag=0.5, seed=24)
    wk.hole((0.0, 10.4, -20.0), (2.0, 1.2, 0.9), bones=["sterncastle", "rooms"], jag=0.5, seed=25)
    lantern = wk.select(bones=["sterncastle"], names=["turret_lantern"])
    wk.move(lantern, pivot=(0.0, 14.1, -16.4), rotate=flat(wk, [("z", 96.0), ("y", 40.0)]), move=(-1.4, 0.0, -6.8), name="lanterne_tombee")
    roundhouse = wk.select(bones=["sterncastle", "rooms", "furniture", "fittings", "lanterns", "detail"],
                           fn=lambda e: wk.center_model(e)[2] < -11.0 and wk.center_model(e)[1] > 8.7)
    wk.thin([e for e in roundhouse if e.alive and any(e.name.startswith(n) for n in ("roof_rail", "finial", "rh_balcony_rail", "roof_end"))],
            keep=0.55, seed=12)
    wk.deform([e for e in roundhouse if e.alive], collapse, stretch=(0.5, 1.2))
    wk.thin(wk.select(bones=["sterncastle"], names=["unlit_stern_window", "gallery_rail", "balcony_rail"]), keep=0.4, seed=13)
    wk.hole((1.8, 7.4, -20.2), (1.3, 1.0, 0.8), bones=["sterncastle", "hull"], jag=0.5, seed=14)

    # ---- cordages et lanternes : ceux qui montaient aux mats brises n'ont plus d'attache
    def floating(e):
        top = wk.corners_model(e)[:, 1].max()
        z = wk.center_model(e)[2]
        return top > (40.0 if z > 7.0 else (13.6 if z > -7.0 else 14.6))
    wk.remove(wk.select(bones=["ropes", "rope_slack", "rope_furl", "lantern"], fn=floating))
    wk.thin(wk.select(bones=["ropes"]), keep=0.6, seed=15)
    wk.thin(wk.select(bones=["lanterns"]), keep=0.6, seed=16)

    # ---- grand mat brise a 13 blocs : sa partie haute (vergues et voiles arrachees) abattue par-dessus le pavois de tribord
    wk.remove(wk.select(bones=["sail_main_topsail", "brace_main_topsail", "flag_main"]))
    wk.thin(wk.select(bones=["sail_main_course"]), keep=0.0, seed=17)
    wk.remove(wk.select(bones=["brace_main_course"]))
    wk.freeze()
    at = np.array([0.0, 13.0, -0.5])
    start = wk.world(at)
    L = 30.4 - 13.0
    s = (start[1] - 0.15) / L
    c = np.sqrt(1 - s * s)
    d = np.array([-0.95 * c, -s, -0.31 * c])
    piv, R, mv = lay(wk, at, (0.0, 30.4, -0.5), start, d, spin=-23.0)
    wk.break_off(["mast_main"], at=tuple(at), normal=(0.0, 1.0, 0.0), pivot=piv, rotate=R, move=mv, name="grand_mat_abattu", jag=0.25, seed=18)
    # ---- artimon etete : sa partie haute couchee en travers du toit effondre de la dunette
    wk.remove(wk.select(bones=["brace_mizzen_course", "flag_mizzen"]))
    roof_p = wk.world(collapse(np.array([[4.6, 12.1, -15.0]]))[0]) + np.array([0, 0.55, 0])
    roof_s = wk.world(collapse(np.array([[-4.6, 12.1, -16.2]]))[0]) + np.array([0, 0.55, 0])
    piv, R, mv = lay(wk, (0.0, 14.0, -11.5), (0.0, 27.5, -11.4), roof_p + (roof_p - roof_s) * 0.12, roof_s - roof_p, spin=31.0)
    wk.break_off(["mast_mizzen"], at=(0.0, 14.0, -11.5), normal=(0.0, 1.0, 0.0), pivot=piv, rotate=R, move=mv, name="artimon_couche",
                 jag=0.25, seed=19)

    # ---- misaine debout, ses voiles au lion dechirees
    wk.thin(wk.select(bones=["sail_fore_course", "sail_fore_topsail"]), keep=0.88, seed=20)
    wk.remove(wk.select(bones=["sail_jibs"]))

    # ---- figure de proue au lion cassee : la tete (criniere, crocs, griffes) tombee dans le sable sous l'etrave
    wk.break_off(["bow"], at=(0.0, 8.0, 25.4), normal=(0.0, 0.12, 1.0), rotate=flat(wk, [("z", -71.0), ("x", 23.0), ("y", 31.0)]),
                 move=(1.1, 0.0, 1.6), name="tete_de_lion", jag=0.3, seed=21,
                 exclude=["bowsprit", "jib", "head_rail", "anchor", "stem", "cathead", "hawse", "dolphin"])
    # le beaupre et le bout-dehors casses, tombes le long de l'avant
    wk.break_off(["bow"], at=(0.0, 10.5, 20.5), normal=(0.0, 0.45, 1.0), rotate=flat(wk, [("x", 29.0), ("y", 24.0)]), move=(-2.4, 0.0, 0.5),
                 name="beaupre_tombe", jag=0.2, seed=22, exclude=["figurehead", "head_rail", "anchor", "stem", "cathead", "hawse", "dolphin"])
    # ---- gouvernail arrache, couche dans le sable
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, -1.0, -20.8), rotate=flat(wk, [("x", -87.0), ("y", -28.0)]), move=(-1.8, 0.0, -2.0),
            name="gouvernail_arrache")

    # ---- voiles au lion dechirees, pavillons en lambeaux
    wk.tear(bones=["sail_", "brace_"], amount=0.42)
    wk.tear(bones=["flag_"], amount=0.55)
    wk.drop("tete_de_lion", -0.25)
    wk.drop("beaupre_tombe", -0.3)
    wk.drop("gouvernail_arrache", -0.1)
    wk.drop("lanterne_tombee", -0.05)


def cursed(wk):
    """La variante maudite (une seule, aux couleurs necrotiques : violet)."""
    M = wk.variant("maudite")
    M.colour = "necrotique"
    return M


def details(wk):
    up = wk.up()
    deck_top = wk.surface(320, bones=["deck", "sterncastle", "bow"], facing="up", seed=31, y_range=(1.0, 16.0))
    hull_side = wk.surface(280, bones=["hull"], facing="side", seed=32, y_range=(0.3, 12.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.3))
    spars = wk.surface(50, bones=["mast_"], exclude=["sail_", "brace_", "flag_"], facing="down", seed=34, y_range=(1.0, 26))
    rails = wk.surface(50, bones=["hull", "detail"], names=["rail_cap", "bulwark", "baluster"], facing="up", seed=35)
    stump = wk.attach((0.0, 13.1, -0.5))

    # ---- toutes les variantes : la cale et l'entrepont vus par les breches sont sombres
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (3.4, 3.0, 6.0), (0.03, 2.6, 4.2), mat="soot", name="ombre_cale")
    wk.add_box(sh, (-3.2, 2.2, 15.0), (0.03, 2.2, 3.4), mat="soot", name="ombre_cale")
    wk.add_box(sh, (5.72, 1.2, -9.5), (0.03, 3.6, 5.0), mat="soot", name="ombre_cale")
    wk.add_box(sh, (5.72, 3.4, 12.5), (0.03, 3.0, 3.0), mat="soot", name="ombre_cale")

    # ---- classique : cordages et lambeaux de voile bleue, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:10]:
        C.rope(p, length=1.2 + 1.4 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[10:18]:
        C.rag(p, length=1.4, width=0.6, mat="cloth")
    for p, n in rails[:8]:
        C.rope(p, length=1.6)
    for p, n in deck_top[:8]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:6]:
        C.fx("drip", p)

    # ---- sous-marine
    S = wk.variant("sous_marine")
    for p, n in deck_top[:60]:
        S.algae(p, h=1.2 + 1.3 * ((p[2] * 7) % 1.0), count=3)
    for p, n in rails[8:20]:
        S.algae(p, h=1.9, count=3, mat="kelp")
    for p, n in hull_side[:48]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in deck_top[60:76]:
        S.coral(p, size=0.95)
    for p, n in spars[18:25]:
        S.rag(p, length=1.3, width=0.35, mat="algae_brown")
    for p, n in deck_top[76:90]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle
    J = wk.variant("jungle")
    for p, n in deck_top[:64]:
        J.moss(p, n, size=1.15)
    for p, n in hull_side[48:90]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[20:34] + spars[25:37]:
        J.vine(p, length=1.9 + 1.5 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[64:80]:
        J.fern(p, size=0.7)
    for p, n in deck_top[80:92]:
        J.flower(p)
    for p, n in [q for q in low if wk.world(q[0])[1] < 0.7][:12]:
        J.root(p, -up + n * 0.4, length=1.5)
    for p, n in deck_top[92:99]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[99:103]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique)
    M = cursed(wk)
    for p, n in deck_top[110:128]:
        M.crystal(p, size=0.9, count=3)
    M.crystal(stump, size=1.2, count=4)
    for p, n in hull_side[90:116]:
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
    """Coque, ponts, chateau arriere, etrave et interieurs (pas les mats, voiles, cordages, mobilier ni details)."""
    wk.collide(include=["hull", "deck", "sterncastle", "bow", "rooms"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "figurehead", "gun_", "capstan", "coil", "great_stern", "anchor",
                                           "bowsprit", "jib_boom", "unlit", "turret", "finial", "baluste", "lit_ceil"))


def spots(wk):
    """Devant la breche de tribord (dehors), dans la cale, deux points du pont."""
    wk.spot_ground("trou_dehors", np.array([-10.0, 0.0, 5.0]))
    wk.spot_floor("cale", np.array([-2.6, 2.2, 5.0]))
    wk.spot_floor("pont_a", np.array([-2.5, 7.4, 10.0]))
    wk.spot_floor("pont_b", np.array([-2.5, 7.4, -3.0]))


def main():
    wk = W.Wreck("royal_lion_ship")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
