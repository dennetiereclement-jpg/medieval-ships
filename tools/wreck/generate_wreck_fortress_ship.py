#!/usr/bin/env python3
"""Epave du navire forteresse (1.38.0) : python3 tools/wreck/generate_wreck_fortress_ship.py [--fast]

Degats propres au navire forteresse : couche sur babord (gite 11 degres), la POUPE ALOURDIE par son donjon de pierre
enfoncee dans le sable (assiette arriere), la quille enfouie ; la TOURELLE du donjon (la maison au toit rouge et sa
lanterne) ARRACHEE et tombee d'un bloc dans le sable a babord de la poupe ; les creneaux du donjon, du gaillard et de la
coursive en partie abattus ; les BLINDAGES ROUGES de tribord ARRACHES par pans entiers (les membrures a nu, des plaques
pendantes de travers, d'autres tombees dans le sable), la ceinture de pierre ebrechee ; le mat d'artimon brise, sa hune
crenelee couchee sur le toit du donjon a la place de la tourelle ; la hune et le mat de hune de misaine tombes sur le
gaillard d'avant ; le grand mat debout, ses voiles a la forteresse dechirees ; une breche a babord au ras du sol par
laquelle on entre dans la cale ; beaupre casse, banniere en lambeaux, pont creve, gouvernail arrache, cordages rompus.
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


BATTLEMENTS = ("merlon", "keep_parapet", "qd_parapet", "keep_merlon_rail", "stern_merlon_rail")


def damage(wk):
    # ---- pose : couche sur babord (+x en bas), la poupe (le donjon de pierre) enfoncee, la quille enfouie
    wk.pose(roll=-11.0, pitch=3.0, bury=3.3)

    # ---- breche a babord au ras du sol dans la cale (on y entre a pied ; le plancher de la cale reste)
    wk.hole((6.4, 1.3, -5.5), (1.3, 1.8, 2.3), bones=["hull", "detail"], jag=0.4, seed=1)
    wk.hole((6.4, 2.4, -5.5), (1.3, 1.3, 2.3), bones=["rooms"], names=["lit_hold_wall", "lit_wall", "lit_ceil"], jag=0.4, seed=2)

    # ---- blindages rouges de tribord arraches par pans : les membrures a nu, des plaques pendantes, la ceinture ebrechee
    panels = [((-7.5, 1.2, -3.6), (-5.0, 4.35, 1.8)), ((-7.5, 1.2, -9.2), (-5.0, 4.35, -5.4)), ((-7.5, 4.2, 6.8), (-3.8, 8.9, 12.6))]
    for i, (lo, hi) in enumerate(panels):
        wk.thin(wk.select(bones=["hull"], names=["hull_s"], region=W.Box(lo, hi)), keep=0.12, seed=3 + i)
        wk.thin(wk.select(bones=["hull", "detail"], names=["belt_s", "belt_low_s", "wale_low_s", "rib_post_s"], region=W.Box(lo, hi)), keep=0.7,
                seed=6 + i)
        wk.jostle(wk.select(bones=["hull"], names=["hull_s"], region=W.Box(lo, hi)), angle=31, shift=0.14, seed=9 + i)
    # des plaques de blindage tombees dans le sable le long de tribord
    plates = wk.select(bones=["hull"], names=["hull_s"], region=W.Box((-7.5, 1.2, 2.0), (-5.0, 4.35, 5.5)))
    wk.move(plates, pivot=(-6.4, 2.8, 3.8), rotate=flat(wk, [("z", 84.0), ("y", 17.0)]), move=(-3.6, 0.0, 0.6), name="blindage_tombe")
    plates = wk.select(bones=["hull"], names=["hull_s"], region=W.Box((-7.5, 1.2, -13.0), (-5.0, 4.35, -10.0)))
    wk.move(plates, pivot=(-6.4, 2.8, -11.5), rotate=flat(wk, [("z", 79.0), ("y", -23.0)]), move=(-3.2, 0.0, -0.4), name="blindage_tombe_2")
    # babord : un pan arrache a l'avant ; la poupe crevee
    wk.thin(wk.select(bones=["hull"], names=["hull_p"], region=W.Box((5.0, 4.0, 12.0), (7.0, 8.8, 16.0))), keep=0.3, seed=12)
    wk.hole((2.6, 1.0, -19.0), (1.2, 1.2, 0.9), bones=["hull", "sterncastle"], jag=0.5, seed=13)
    # pont creve devant le grand mat, planches soulevees
    wk.hole((1.5, 4.4, 2.4), (1.3, 0.6, 1.5), bones=["deck"], names=["deck"], jag=0.45, seed=14)
    wk.jostle(wk.select(bones=["deck"], names=["deck"], region=W.Ball((1.5, 4.4, 2.4), (2.4, 0.8, 2.6)))[::2], angle=13, shift=0.05,
              lift=0.1, seed=15)

    # ---- la tourelle du donjon arrachee : tombee d'un bloc dans le sable a babord de la poupe
    turret = wk.select(region=W.Box((-3.4, 10.95, -19.4), (3.4, 18.7, -13.6)), exclude=BATTLEMENTS + ("keeproof", "keep_hatch", "keep_corbel"))
    wk.move(turret, pivot=(2.7, 11.0, -16.5), rotate=flat(wk, [("z", -97.0), ("y", 21.0)]), move=(6.8, 0.0, -2.6), name="tourelle_tombee")
    # les creneaux abattus (donjon, gaillard, coursive), des merlons tombes sur le pont
    wk.thin(wk.select(names=["keep_merlon", "stern_merlon", "keep_front_merlon", "merlon_waist", "qd_front_merlon"]), keep=0.45, seed=16)
    wk.thin(wk.select(names=["keep_parapet", "qd_parapet"]), keep=0.7, seed=17)
    wk.jostle(wk.select(names=["keep_merlon", "stern_merlon", "keep_front_merlon"]), angle=18, shift=0.1, seed=18)
    wk.hole((-5.6, 11.6, -17.0), (0.8, 1.0, 1.8), bones=["sterncastle", "rooms"], jag=0.5, seed=19)
    wk.hole((5.6, 9.6, -15.5), (0.8, 1.0, 1.6), bones=["sterncastle", "rooms"], jag=0.5, seed=20)

    # ---- cordages et lanternes : ceux qui montaient aux parties brisees n'ont plus d'attache
    def floating(e):
        top = wk.corners_model(e)[:, 1].max()
        z = wk.center_model(e)[2]
        return top > (17.4 if z > 3.0 else (40.0 if z > -7.0 else 13.8))
    wk.remove(wk.select(bones=["ropes", "rope_slack", "rope_furl", "lantern"], fn=floating))
    wk.thin(wk.select(bones=["ropes"]), keep=0.6, seed=21)
    wk.thin(wk.select(bones=["lanterns"], exclude=["banner_"]), keep=0.6, seed=22)
    wk.remove(wk.select(bones=["banner_bowsprit", "banner_keep_s", "banner_fc_p"]))

    # ---- artimon brise a 14 blocs : sa hune crenelee couchee sur le toit du donjon, a la place de la tourelle
    wk.remove(wk.select(bones=["brace_mizzen_course", "flag_mizzen"]))
    wk.freeze()
    at = np.array([0.0, 14.0, -11.5])
    start = wk.world(at)
    rest = wk.world((0.6, 12.0, -20.6)) + np.array([0, 0.75, 0])
    piv, R, mv = lay(wk, at, (0.0, 24.5, -11.2), start, rest - start, spin=12.0)
    wk.break_off(["mast_mizzen"], at=tuple(at), normal=(0.0, 1.0, 0.0), pivot=piv, rotate=R, move=mv, name="artimon_couche", jag=0.25, seed=23)
    # ---- misaine : la hune et le mat de hune tombes sur le gaillard d'avant
    wk.remove(wk.select(bones=["brace_fore_topsail", "flag_fore"]))
    A = wk.world((-1.6, 7.0, 16.5)) + np.array([0, 0.9, 0])
    B = wk.world((2.2, 7.0, 10.5)) + np.array([0, 0.9, 0])
    piv, R, mv = lay(wk, (0.0, 17.2, 8.4), (0.0, 25.0, 8.5), A, B - A, spin=-28.0)
    wk.break_off(["mast_fore"], at=(0.0, 17.2, 8.4), normal=(0.0, 1.0, 0.0), pivot=piv, rotate=R, move=mv, name="hune_tombee", jag=0.25, seed=24,
                 exclude=["brace_fore_course", "sail_fore_course"])
    # ---- grand mat debout, voiles dechirees
    wk.thin(wk.select(bones=["brace_main_course", "brace_main_topsail", "brace_fore_course"], exclude=["main_course_yard", "main_topsail_yard",
                                                                                                       "fore_course_yard"]), keep=0.86, seed=25)
    wk.thin(wk.select(bones=["sail_jibs"]), keep=0.35, seed=26)
    # ---- beaupre casse a l'etrave, tombe sous l'avant
    wk.break_off(["bow"], at=(0.0, 9.8, 22.5), normal=(0.0, 0.4, 1.0), rotate=flat(wk, [("x", 27.0), ("y", -31.0)]), move=(1.2, 0.0, 1.0),
                 name="beaupre_tombe", jag=0.2, seed=27, exclude=["stem", "beak"])
    # ---- gouvernail arrache, couche dans le sable
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, -0.5, -17.8), rotate=flat(wk, [("x", -88.0), ("y", 31.0)]), move=(1.6, 0.0, -2.6),
            name="gouvernail_arrache")

    # ---- voiles dechirees, pavillons et bannieres en lambeaux
    wk.tear(bones=["brace_", "sail_"], amount=0.42)
    wk.tear(bones=["flag_"], amount=0.55)
    wk.tear(bones=["banner_"], amount=0.45)
    wk.drop("tourelle_tombee", -0.3)
    wk.drop("blindage_tombe", -0.04)
    wk.drop("blindage_tombe_2", -0.04)
    wk.drop("beaupre_tombe", -0.3)
    wk.drop("gouvernail_arrache", -0.1)


def cursed(wk):
    """La variante maudite (une seule, aux couleurs necrotiques : violet)."""
    M = wk.variant("maudite")
    M.colour = "necrotique"
    return M


def details(wk):
    up = wk.up()
    deck_top = wk.surface(320, bones=["deck", "sterncastle", "bow"], facing="up", seed=31, y_range=(1.0, 16.0))
    hull_side = wk.surface(280, bones=["hull"], facing="side", seed=32, y_range=(0.3, 11.0))
    low = wk.surface(80, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.3))
    spars = wk.surface(50, bones=["mast_"], exclude=["sail_", "brace_", "flag_"], facing="down", seed=34, y_range=(1.0, 24))
    rails = wk.surface(50, bones=["sterncastle", "detail"], names=["keep_parapet", "qd_parapet", "fc_rail", "waist_rail"], facing="up", seed=35)
    stump = wk.attach((0.0, 14.1, -11.5))

    # ---- toutes les variantes : la cale vue par les breches est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (-4.6, 6.2, 10.0), (0.03, 4.4, 4.6), mat="soot", name="ombre_cale")
    wk.add_box(sh, (-4.6, 6.2, -0.8), (0.03, 4.4, 4.2), mat="soot", name="ombre_cale")
    wk.add_box(sh, (4.9, 6.4, 14.0), (0.03, 3.8, 3.6), mat="soot", name="ombre_cale")

    # ---- classique : cordages, lambeaux de voile, brume, gouttes
    C = wk.variant("classique")
    for p, n in spars[:10]:
        C.rope(p, length=1.2 + 1.4 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[10:16]:
        C.rag(p, length=1.3, width=0.55, mat="cloth")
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
    for p, n in spars[16:23]:
        S.rag(p, length=1.3, width=0.35, mat="algae_brown")
    for p, n in deck_top[76:90]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle
    J = wk.variant("jungle")
    for p, n in deck_top[:64]:
        J.moss(p, n, size=1.15)
    for p, n in hull_side[48:90]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in rails[20:34] + spars[23:35]:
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
    for p, n in spars[35:40]:
        M.rope(p, length=1.9, mat="chain")


def collide(wk):
    """Coque, ponts, donjon, etrave et interieurs (pas les mats, voiles, cordages, mobilier, tourelle tombee ni details)."""
    wk.collide(include=["hull", "deck", "sterncastle", "bow", "rooms"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "gun_", "capstan", "coil", "anchor", "bowsprit", "unlit", "turret", "lit_ceil",
                                           "banner", "keep_hatch"))


def spots(wk):
    """Devant la breche de babord (dehors), dans la cale, deux points du pont."""
    wk.spot_ground("trou_dehors", np.array([10.5, 0.0, -5.5]))
    wk.spot_floor("cale", np.array([2.8, 1.6, -5.5]))
    wk.spot_floor("pont_a", np.array([-3.0, 4.9, -4.5]))
    wk.spot_floor("pont_b", np.array([-3.0, 4.9, 3.0]))


def main():
    wk = W.Wreck("fortress_ship")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
