#!/usr/bin/env python3
"""Epave de la Jonque du Dragon (1.38.0) : python3 tools/wreck/generate_wreck_dragon_junk.py [--fast]

Degats propres a la jonque : echouee et couchee sur tribord (gite 19 degres, quille profonde enfouie) ; grand mat CASSE
a mi-hauteur, sa tete (chouque, drisses, haut des voiles) tombee en travers du bastingage de tribord jusqu'au sol ; VOILES A
LATTES DECHIREES : le haut des deux voiles arrache, de grands trous dans la toile (le dragon peint fendu en deux), des
lattes cassees et pendantes, des panneaux arraches ; toit a pagode du chateau arriere creve et affaisse (tuiles
arrachees, faitage casse), medaillon du pignon fendu, galerie de poupe arrachee ; coque eventree a tribord AU RAS DU SOL :
on entre a pied dans la cale (le magasin) ; autres trous a babord et a la proue, pont creve, bastingages et claire-voies
arraches, petite voile de proue en lambeaux, gouvernail arrache, flammes dechirees, lanternes eteintes et tombees.
"""
import sys

import numpy as np

import wrecklib as W

FAST = "--fast" in sys.argv
MAST = np.array([0.0, 0.894, -0.449])          # axe du mat (incline vers l'arriere)
BREAK = np.array([0.0, 14.0, 9.67])            # point de rupture sur l'axe du mat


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


def aim(wk, inner, length, yaw, end_y=-0.2):
    """Rotation (pas du modele) qui couche le mat (axe MAST) depuis le point `inner` (modele) vers tribord, `yaw` degres vers
    l'avant, assez incline pour que son bout touche le sol du monde a end_y."""
    wk.freeze()
    iw = wk.world(inner)
    s = np.clip((iw[1] - end_y) / length, -1, 1)
    slope, y = np.arcsin(s), np.radians(yaw)
    dw = np.array([-np.cos(slope) * np.cos(y), -np.sin(slope), np.cos(slope) * np.sin(y)])
    dm = wk.posed.R().T @ dw
    a = np.degrees(np.arccos(np.clip(dm[1], -1, 1)))
    b = np.degrees(np.arctan2(dm[2], -dm[0]))
    tilt = np.degrees(np.arctan2(MAST[1], MAST[2])) - 90.0      # redresse le mat a la verticale du modele
    return [("x", float(tilt)), ("z", float(a)), ("y", float(b))]


def sag_roof(P):
    """Le toit a pagode creve a tribord : affaisse en cuvette sur le haut du chateau (tuiles enfoncees)."""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    d2 = ((P[:, 0] + 1.6) / 3.0) ** 2 + ((P[:, 2] + 12.5) / 4.5) ** 2
    s = 1.5 * np.exp(-d2 * 1.4) * np.clip((P[:, 1] - 7.0) / 3.0, 0, 1.5)
    out = P.copy()
    out[:, 1] -= s
    out[:, 0] -= 0.2 * s
    return out


def damage(wk):
    # ---- pose : couchee sur tribord (-x : le cote bas), proue un peu haute, quille enfouie (la cale de tribord au ras du sol)
    wk.pose(roll=19.0, pitch=2.0, bury=2.0)

    # ---- mat casse a mi-hauteur : la tete tombe en travers du bastingage de tribord jusqu'au sol ; le haut des voiles arrache
    wk.remove(wk.select(bones=["rigging"], exclude=["sheet_", "clew_", "tack_"]))
    wk.remove(wk.select(bones=["slack_ropes", "pennant_mast"]))
    wk.remove(wk.select(bones=["spars"], names=["yard_chain"]))
    inner = np.array([-4.35, 2.95, 7.6])
    rot = aim(wk, inner, 8.4, yaw=-27.0)
    half = W.Half(tuple(BREAK), tuple(MAST))
    bands = wk.select(bones=["detail"], names=["mast_", "yard_"], fn=lambda e: half.inside(wk.corners_model(e)).all())
    g = wk.break_off(["spars", "sail_p", "sail_s"], at=tuple(BREAK), normal=tuple(MAST), rotate=rot, pivot=tuple(BREAK),
                     move=tuple(inner - BREAK), name="tete_du_mat", jag=0.25, seed=1, drop=["sail_"])
    # les cercles, la poulie et les bouts de vergue (os detail) partent avec la tete du mat, comme break_off le fait
    wk._place(bands, g, wk.groups[g]["R"].T @ W.to_bb(inner - BREAK))
    # voiles a lattes dechirees : grands trous dans la toile, panneaux et lattes arraches, lattes cassees qui pendent
    wk.tear(bones=["sail_p", "sail_s"], names=["sail_"], amount=0.3)
    wk.tear(bones=["bow_sail", "pennant_stern"], amount=0.55)
    for side, c, sd in (("p", (2.6, 8.5, 11.0), 2), ("s", (-2.8, 9.5, 12.5), 3)):
        wk.hole(c, (2.2, 2.6, 2.4), bones=["sail_" + side], jag=0.55, seed=sd)
    wk.thin(wk.select(bones=["sail_p", "sail_s"], names=["sail_p", "sail_s"]), keep=0.9, seed=4)
    wk.thin(wk.select(bones=["sail_p", "sail_s"], names=["sail_batten"]), keep=0.7, seed=5)
    wk.jostle(wk.select(bones=["sail_p", "sail_s"], names=["sail_batten"]), angle=16, shift=0.08, seed=6)
    wk.thin(wk.select(bones=["bow_sail"]), keep=0.6, seed=7)

    # ---- coque eventree a tribord au ras du sol : on entre a pied dans la cale ; d'autres trous
    for c, r, bones, sd in [((-3.3, -1.7, 12.6), (1.5, 1.7, 2.0), ["hull", "rooms", "detail"], 8), ((4.0, 0.0, -0.5), (1.0, 1.1, 1.6), ["hull", "detail"], 9),
                            ((1.2, -2.6, 19.4), (1.2, 1.2, 1.4), ["hull", "detail"], 10), ((-3.8, 1.2, -14.0), (0.9, 1.0, 1.4), ["hull", "detail"], 11)]:
        near = wk.select(bones=bones, region=W.Ball(c, np.asarray(r) * 1.6))
        refine(wk, [e for e in near if not e.name.startswith(("anchor", "lit_in_floor"))], target=0.34)
        wk.hole(c, r, bones=bones, jag=0.45, seed=sd, exclude=["lit_in_floor"])
    # les marches du plancher de la cale (le long du bordé) arrachees devant le trou : on y passe debout
    wk.remove(wk.select(bones=["rooms"], names=["lit_in_floor_hold", "lit_in_wall_hold"], region=W.Box((-3.6, -2.7, 10.4), (-1.9, 0.2, 14.8))))
    # le pont de la cale du magasin creve au-dessus du trou, planches soulevees
    wk.hole((-1.6, 0.0, 9.6), (1.1, 0.6, 1.4), bones=["decks"], jag=0.45, seed=12)
    wk.jostle(wk.select(bones=["decks"], names=["main_deck"], region=W.Ball((-1.6, 0.0, 9.6), (2.4, 0.8, 2.6)))[::2], angle=12, shift=0.05, lift=0.1,
              seed=13)
    # bastingages (panneaux blancs) et claire-voies arraches
    for c, sd in [((-4.0, 1.6, 4.0), 14), ((4.1, 1.6, 15.0), 15), ((-4.1, 3.0, -4.5), 16), ((4.0, 1.6, 7.5), 17)]:
        near = wk.select(bones=["hull", "decks"], region=W.Ball(c, (1.4, 1.6, 2.4)))
        refine(wk, [e for e in near if (e.size() / 16).max() > 1.2], target=0.5)
        wk.hole(c, (0.7, 1.1, 1.5), bones=["hull", "decks"], jag=0.5, seed=sd)

    # ---- chateau arriere : toit a pagode creve et affaisse a tribord, faitage casse, medaillon fendu, galerie arrachee
    roof_hole = (-1.8, 10.6, -12.5)
    near = wk.select(bones=["roof", "detail"], region=W.Ball(roof_hole, (2.6, 2.6, 3.4)))
    refine(wk, near, target=0.4)
    wk.hole(roof_hole, (1.9, 1.8, 2.5), bones=["roof", "detail"], jag=0.5, seed=18)
    wk.deform(wk.select(bones=["roof", "detail"], region=W.Box((-5.6, 6.5, -21.5), (1.5, 13.6, -4.0))), sag_roof, stretch=(0.5, 1.4))
    wk.thin(wk.select(bones=["roof"], region=W.Box((-5.6, 5.8, -21.4), (5.6, 9.0, -4.5))), keep=0.85, seed=19)
    wk.jostle(wk.select(bones=["roof"], region=W.Box((-5.6, 5.8, -21.4), (5.6, 13.6, -4.5)))[::5], angle=14, shift=0.06, seed=20)
    wk.move(wk.select(bones=["detail", "roof"], names=["roof_finial"]), pivot=(0.0, 13.0, -3.8), rotate=[("z", 64), ("x", 17)],
            move=(-0.3, -0.35, 0.1), name="faitage_casse")
    med = wk.select(bones=["house", "detail"], names=["porch_medallion"])
    wk.jostle(med, angle=18, shift=0.06, seed=21)
    wk.thin(wk.select(bones=["hull", "detail"], names=["gallery_"]), keep=0.6, seed=22)
    wk.jostle(wk.select(bones=["hull", "detail"], names=["gallery_"], region=W.Box((-5.5, 2.0, -21.0), (0.0, 4.0, -8.0))), angle=24, shift=0.1,
              seed=23)
    wk.thin(wk.select(bones=["decks"], names=["qd_lattice", "qd_rail"]), keep=0.6, seed=24)

    # ---- gouvernail arrache (couche contre la poupe), lanternes eteintes et tombees
    wk.move(wk.select(bones=["rudder"]), pivot=(0.0, -1.2, -17.0), rotate=[("z", 34), ("y", 22)], move=(-0.4, -0.4, -0.8), name="gouvernail_arrache")
    wk.thin(wk.select(bones=["lanterns"]), keep=0.65, seed=25)
    wk.jostle(wk.select(bones=["lanterns"]), angle=25, shift=0.05, seed=26)
    wk.jostle(wk.select(bones=["furniture"], region=W.Box((-4.0, -3.5, 7.5), (4.0, 0.0, 17.5))), angle=20, shift=0.08, seed=27)


def details(wk):
    up = wk.up()
    deck_top = wk.surface(240, bones=["decks", "hull", "companion_house", "roof"], facing="up", seed=31, y_range=(0.5, 14.0))
    hull_side = wk.surface(220, bones=["hull"], facing="side", seed=32, y_range=(0.3, 7.0))
    low = wk.surface(70, bones=["hull"], facing="side", seed=33, y_range=(0.0, 1.4))
    roof = wk.surface(80, bones=["roof"], facing="up", seed=34)
    eaves = wk.surface(50, bones=["roof", "house", "detail"], facing="down", seed=35, y_range=(2.0, 14))
    spars = wk.surface(30, bones=["spars", "tete_du_mat"], exclude=["sail_"], facing="down", seed=36, y_range=(1.0, 16))

    # ---- toutes les variantes : la cale vue par le trou de tribord est sombre
    sh = wk.group("wk_ombre_cale")
    wk.add_box(sh, (0.6, -1.6, 12.5), (0.03, 2.4, 3.6), mat="soot", name="ombre_cale")
    # le comble sous le trou du toit : sombre (plancher et dessous du versant de babord)
    wk.add_box(sh, (-1.2, 6.45, -12.5), (4.2, 0.03, 5.6), mat="soot", name="ombre_comble")
    wk.add_box(sh, (0.9, 9.0, -12.5), (0.03, 4.4, 5.6), mat="soot", name="ombre_comble_b")

    # ---- classique : lambeaux de voile, cordages qui pendent du toit et du mat, brume, gouttes
    C = wk.variant("classique")
    for p, n in eaves[:8]:
        C.rope(p, length=0.9 + 1.2 * ((p[2] * 3.7) % 1.0))
    for p, n in spars[:6]:
        C.rag(p, length=1.2, width=0.5, mat="cloth_dirty")
    for p, n in deck_top[:6]:
        C.fx("mist", p + up * 0.3)
    for p, n in low[:5]:
        C.fx("drip", p)

    # ---- sous-marine : algues sur le pont et le toit, varech, balanes, coraux, bulles
    S = wk.variant("sous_marine")
    for p, n in deck_top[:40]:
        S.algae(p, h=1.1 + 1.2 * ((p[2] * 7) % 1.0), count=3)
    for p, n in roof[:16]:
        S.algae(p, h=1.4, count=3, mat="kelp")
    for p, n in hull_side[:36]:
        S.barnacles(p, n, count=6, radius=0.45)
    for p, n in deck_top[40:54]:
        S.coral(p, size=0.85)
    for p, n in eaves[8:14]:
        S.rag(p, length=1.2, width=0.35, mat="algae_brown")
    for p, n in deck_top[54:66]:
        S.fx("bubble", p + up * 0.2)

    # ---- jungle : mousse sur le toit et le pont, lianes qui pendent des avant-toits, fougeres, fleurs, racines
    J = wk.variant("jungle")
    for p, n in deck_top[:40]:
        J.moss(p, n, size=1.1)
    for p, n in roof[16:46]:
        J.moss(p, n, size=1.0, mat="moss_light")
    for p, n in hull_side[36:66]:
        J.moss(p, n, size=0.9, mat="moss_dark")
    for p, n in eaves[14:30] + spars[6:12]:
        J.vine(p, length=1.6 + 1.4 * ((p[0] * 5.3) % 1.0))
    for p, n in deck_top[40:52]:
        J.fern(p, size=0.7)
    for p, n in deck_top[52:60] + roof[46:50]:
        J.flower(p)
    for p, n in low[:12]:
        J.root(p, -up + n * 0.4, length=1.8)
    for p, n in deck_top[60:66]:
        J.fx("leaf", p + up * 1.5)
    for p, n in deck_top[66:70]:
        J.fx("insect", p + up * 0.5)

    # ---- maudite (necrotique, violet) : cristaux, veines, flammes spectrales aux lanternes, os, chaines, brume, ames
    M = wk.variant("maudite")
    M.colour = "necrotique"
    for p, n in deck_top[90:108]:
        M.crystal(p, size=0.9, count=3)
    for p, n in roof[50:58]:
        M.crystal(p, size=0.8, count=3)
    for p, n in hull_side[66:96]:
        M.vein(p, up * 0.6 + np.cross(n, up) * 0.8, length=1.4, n=n)
    for p, n in deck_top[108:114]:
        M.flame(p, size=0.42)
    for p, n in deck_top[114:120]:
        M.fx("mist", p + up * 0.3)
    for p, n in deck_top[120:124]:
        M.fx("soul", p + up * 0.8)
    for p, n in deck_top[124:133]:
        M.box(M.bone("os"), p + up * 0.06, (0.35, 0.1, 0.12), up, "bone", "os", roll=float((p[0] * 50) % 180))
    for p, n in eaves[30:35]:
        M.rope(p, length=1.6, mat="chain")


def spots(wk):
    """Devant le trou de tribord (dehors, au sol), dans la cale du magasin, et deux points du pont."""
    wk.spot_ground("trou_dehors", np.array([-8.0, -1.7, 12.6]))
    wk.spot_floor("cale", np.array([-0.5, -2.4, 12.6]))
    wk.spot_floor("pont_a", np.array([1.6, 0.4, 14.0]))
    wk.spot_floor("pont_b", np.array([1.6, 0.4, 3.0]))


def collide(wk):
    """La coque, les ponts, les cloisons et planchers, le chateau et la cabine du milieu (pas le toit, le mat, les voiles ni
    les details)."""
    wk.collide(include=["hull", "decks", "house", "companion_house", "rooms"],
               exclude=W.NON_STRUCTURAL + ("helm", "lantern", "anchor", "lit_door", "lit_in_ceil", "cathead", "gallery_post_cap"))


def main():
    wk = W.Wreck("dragon_junk")
    damage(wk)
    details(wk)
    collide(wk)
    wk.open_holds()   # 1.38.1 : chaque cale, entrepont, cabine atteignable a pied depuis le sol
    spots(wk)
    wk.finish(boards=not FAST)


if __name__ == "__main__":
    main()
