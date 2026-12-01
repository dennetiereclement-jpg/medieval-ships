"""necro_caisses_eventrees (1.37.0, groupe D) : caisses eventrees (case 7 de necro2.png).

Grande caisse au fond a droite (planches, poteaux d'angle, traverses, rivets, planches arrachees qui montrent
l'interieur sombre) couverte d'un tissu dechire de la couleur de la variante (dessus fixe, pan avant : os wave_0, pan
de cote : os wavez_0) ; caisse penchee a gauche (os statique tourne) appuyee contre elle, cadre gris violace, mousse
qui coule ; caisse ouverte devant, pleine d'ossements ; petite caisse gris violace a droite ; os longs et bout de
chaine au sol, pierres, touffes d'herbe. ~4.0 x 1.45 x 2.6 blocs.
Os : wave_0, wavez_0, fx_soul_0 ; only_necrotique_runes, only_sang_coulures, only_impie_poison, only_spectral_givre.
    python3 tools/necro/generate_necro_caisses_eventrees.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
NAME = "necro_caisses_eventrees"
REQUIRED = ("wave_0", "wavez_0", "fx_soul_0", "only_necrotique_runes", "only_sang_coulures", "only_impie_poison",
            "only_spectral_givre")
TILT = -14.0


def crate(m, bone, name, x0, x1, y0, y1, z0, z1, plank="wood", frame="wood_l", fw=2.0 * P, broken=None, open_top=False):
    """Caisse : corps en planches, poteaux d'angle (debordent de fw/2), traverses hautes et basses (debordent un peu
    moins), rivets ; broken = (x0, x1, y0, y1) : planches arrachees sur la face avant (interieur sombre en retrait) ;
    open_top : caisse ouverte (rebord de 1.5 px, interieur sombre a 0.12 sous le bord). Renvoie un dict de boites."""
    out = {}
    if open_top:
        t = 1.5 * P
        out["fond"] = m.box(bone, name + "_rempli", x0 + t, y0, z0 + t, x1 - t, y1 - 0.12, z1 - t, {"all": plank, "+y": "wood_d"})
        out["av"] = m.box(bone, name + "_paroi_av", x0, y0, z1 - t, x1, y1, z1, {"all": plank, "-z": "wood_d", "+y": frame})
        out["ar"] = m.box(bone, name + "_paroi_ar", x0, y0, z0, x1, y1, z0 + t, {"all": plank, "+z": "wood_d", "+y": frame})
        out["g"] = m.box(bone, name + "_paroi_g", x0, y0, z0 + t, x0 + t, y1, z1 - t, {"all": plank, "+x": "wood_d", "+y": frame})
        out["d"] = m.box(bone, name + "_paroi_d", x1 - t, y0, z0 + t, x1, y1, z1 - t, {"all": plank, "-x": "wood_d", "+y": frame})
    elif broken:
        bx0, bx1, by0, by1 = broken
        ins = 1.5 * P
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1 - ins, {"all": plank, "+z": "wood_d"})
        # planches de la face avant (hauteur ~0.2), interrompues par le trou (bords dechiquetes)
        ys = []
        y = y0
        k = 0
        while y < y1 - 1e-6:
            h = min(0.2 + 0.03 * (k % 2), y1 - y)
            ys.append((y, y + h))
            y += h
            k += 1
        for i, (a, b) in enumerate(ys):
            dz = 0.25 * P * (i % 2)
            if b <= by0 or a >= by1:
                out["planche%d" % i] = m.box(bone, "%s_planche%d" % (name, i), x0, a, z1 - ins, x1, b, z1 - dz, plank)
            else:
                jag = (i % 3) * 0.05
                if bx0 - jag > x0 + 0.05:
                    m.box(bone, "%s_planche%dg" % (name, i), x0, a, z1 - ins, bx0 - jag, b, z1 - dz, plank)
                if bx1 + jag < x1 - 0.05:
                    m.box(bone, "%s_planche%dd" % (name, i), bx1 + jag, a, z1 - ins, x1, b, z1 - dz, plank)
    else:
        out["corps"] = m.box(bone, name, x0, y0, z0, x1, y1, z1, plank)
    h = fw / 2
    for i, (cx, cz) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
        out["poteau%d" % i] = m.box(bone, "%s_poteau%d" % (name, i), cx - h, y0, cz - h, cx + h, y1 + P, cz + h, frame)
    hr = h - 0.5 * P
    for nm, ya, yb in (("haut", y1 - fw, y1 + 0.5 * P), ("bas", y0, y0 + fw)):
        out["rail_av_" + nm] = m.box(bone, "%s_rail_av_%s" % (name, nm), x0 + h, ya, z1 - hr, x1 - h, yb, z1 + hr, frame)
        m.box(bone, "%s_rail_ar_%s" % (name, nm), x0 + h, ya, z0 - hr, x1 - h, yb, z0 + hr, frame)
        m.box(bone, "%s_rail_g_%s" % (name, nm), x0 - hr, ya, z0 + h, x0 + hr, yb, z1 - h, frame)
        m.box(bone, "%s_rail_d_%s" % (name, nm), x1 - hr, ya, z0 + h, x1 + hr, yb, z1 - h, frame)
    for i, (cx, yy) in enumerate(((x0, y1 - fw / 2), (x1, y1 - fw / 2), (x0, y0 + fw / 2), (x1, y0 + fw / 2))):
        m.box(bone, "%s_rivet%d" % (name, i), cx - 0.5 * P, yy - 0.5 * P, z1 + h - 0.25 * P, cx + 0.5 * P, yy + 0.5 * P,
              z1 + h + 0.5 * P, "iron")
    return out


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(7)
    # grande caisse du fond, eventree devant (sous le tissu)
    big = crate(m, r, "grande", -0.45, 0.95, 0.0, 1.3, -1.1, 0.1, plank="wood", frame="wood_d", fw=2.5 * P,
                broken=(0.17, 0.61, 0.18, 0.7))
    # tissu : dessus (fixe), pan avant (wave_0), pan de cote (wavez_0)
    m.plane(r, "tissu_dessus", "+y", -0.03, 1.3 + 1.5 * P, -1.12, 0.99, 1.3 + 1.5 * P, 0.12, "cloth_top")
    w0 = m.bone("wave_0", pivot=(0.47, 1.3 + 1.5 * P, 0.1 + 2.5 * P / 2 + 0.6 * P))
    zf = 0.1 + 2.5 * P / 2 + 0.6 * P
    m.plane(w0, "tissu_avant", "+z", 0.01, 1.3 + 1.5 * P - 1.0, zf, 0.93, 1.3 + 1.5 * P, zf, "cloth_crate")
    xs = 0.95 + 2.5 * P / 2 + 0.6 * P
    wz = m.bone("wavez_0", pivot=(xs, 1.3 + 1.5 * P, -0.45))
    m.plane(wz, "tissu_cote", "+x", xs, 1.3 + 1.5 * P - 0.62, -0.95, xs, 1.3 + 1.5 * P, 0.02, "cloth_rag")
    # caisse penchee a gauche (os tourne autour de son arete basse droite), appuyee contre la grande
    # appuyee : son coin haut droit touche le poteau gauche de la grande caisse
    XR = -0.45 - 1.25 * P - 0.27 + 0.02 - 1.25 * P
    cg = m.bone("caisse_g", pivot=(XR + 1.25 * P, 0.0, 0.0), rot=nd.rz(TILT))
    left = crate(m, cg, "penchee", XR - 1.06, XR, 0.0, 1.06, -0.72, 0.3, plank="wood", frame="wood_p", fw=2.5 * P,
                 broken=(XR - 0.78, XR - 0.41, 0.52, 0.88))
    nd.moss_drip(m, "mousse_penchee", "+z", XR - 0.98, 1.04, 0.3 + 2.5 * P / 2 + 0.6 * P, 0.75, 0.34, "moss_drip_l", bone=cg)
    nd.moss_drip(m, "mousse_penchee2", "+z", XR - 0.36, 0.99, 0.3 + 2.5 * P / 2 + 0.6 * P, 0.45, 0.22, "moss_drip_b", bone=cg)
    m.box(cg, "mousse_penchee_haut", XR - 1.1, 1.06 + P / 2, -0.4, XR - 0.54, 1.06 + 2.5 * P, 0.34, "moss")
    # caisse ouverte devant, pleine d'ossements
    front = crate(m, r, "ouverte", -1.05, 0.25, 0.0, 0.85, 0.4, 1.3, plank="wood_l", frame="wood_l", fw=2.0 * P, open_top=True)
    # tas d'ossements qui deborde au-dessus du rebord
    for i, (x, y, z, L, d, yaw, roll) in enumerate(((-0.72, 0.74, 0.7, 0.66, 0.09, 18.0, 8.0), (-0.36, 0.76, 0.98, 0.6, 0.09, -32.0, -6.0),
                                                    (-0.12, 0.74, 0.66, 0.52, 0.085, 62.0, 5.0), (-0.78, 0.78, 1.06, 0.46, 0.085, -70.0, 0.0),
                                                    (-0.45, 0.84, 0.74, 0.5, 0.075, 95.0, 10.0), (-0.1, 0.83, 1.06, 0.44, 0.075, 30.0, -8.0))):
        nd.long_bone(m, r, "os_caisse_%d" % i, (x, y, z), L, d, yaw=yaw, roll=roll)
    nd.skull(m, r, "crane_caisse", (-0.5, 0.8, 0.92), 0.3, yaw=-25.0, pitch=-12.0, jaw=False)
    # crane et os vus par le trou de la grande caisse
    nd.skull(m, r, "crane_trou", (0.38, 0.2, -0.05), 0.24, yaw=15.0, jaw=False)
    # petite caisse gris violace a droite
    small = crate(m, r, "petite", 1.12, 1.74, 0.0, 0.62, -0.58, 0.04, plank="wood_p", frame="wood_p", fw=2.0 * P)
    # sol : os longs, chaine, pierres, herbe, debris
    nd.long_bone(m, m.detail, "os_sol_0", (0.48, 0.0, 1.22), 0.58, 0.085, yaw=16.0)
    nd.long_bone(m, m.detail, "os_sol_1", (1.05, 0.0, 0.98), 0.46, 0.075, yaw=-34.0)
    for i in range(3):
        m.box(m.detail, "chaine_%d" % i, 0.62 + i * 0.1, 0.0, 0.62 + (i % 2) * 0.02, 0.7 + i * 0.1, 0.05 + 0.02 * (i % 2),
              0.7 + (i % 2) * 0.02, "iron")
    stones = []
    for i, (x0, x1, z0, z1, h, mat) in enumerate(((-1.62, -1.32, 0.56, 0.86, 0.28, "block"), (-1.3, -1.08, 0.88, 1.12, 0.18, "block_d"),
                                                  (1.36, 1.7, 0.12, 0.44, 0.3, "block"), (1.62, 1.88, 0.2, 0.48, 0.2, "block_moss"),
                                                  (1.2, 1.42, 0.5, 0.72, 0.14, "block_d"), (-2.1, -1.92, 0.36, 0.6, 0.16, "block"))):
        stones.append(m.box(r, "pierre_%d" % i, x0, 0.0, z0, x1, h, z1, mat))
    for i, (x, z, s) in enumerate(((-1.95, 0.75, 0.42), (-1.55, 1.1, 0.34), (1.95, 0.7, 0.42), (2.0, 0.2, 0.34),
                                   (0.0, 1.45, 0.26), (1.3, -0.95, 0.3), (-2.15, -0.5, 0.3))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_b", "grass_c")[i % 3])
    nd.debris(m, "debris", 0.1, 0.55, 1.8, 0.8, n=10, seed=71)
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_petite", small["corps"], "+z", 0.5, s=0.1)
    nd.rune(m, on, "rune_pierre", stones[2], "+z", 0.5, s=0.08)
    nd.rune(m, on, "rune_ouverte", front["av"], "+z", 0.75, s=0.1)
    os_ = m.bone("only_sang_coulures")
    for i, (bx, fr, L) in enumerate(((front["av"], 0.2, 0.3), (front["av"], 0.55, 0.22), (big["planche5"], 0.15, 0.4))):
        nd.streak(m, os_, "sang_%d" % i, bx, "+z", fr, L, mat="blood", drop=0.05 * (i != 1))
    nd.puddle(m, os_, "flaque_sang", (0.05, 1.42), 0.2, 0.1, "blood")
    oi = m.bone("only_impie_poison")
    for i, (bx, fr, L) in enumerate(((front["av"], 0.35, 0.26), (front["av"], 0.85, 0.2), (big["planche5"], 0.08, 0.3))):
        nd.streak(m, oi, "poison_%d" % i, bx, "+z", fr, L, mat="poison", drop=0.05 * (i == 0))
    nd.puddle(m, oi, "flaque_poison", (0.75, 1.3), 0.2, 0.1, "poison")
    og = m.bone("only_spectral_givre")
    nd.crust(m, og, "givre_petite", small["corps"], "frost", th=0.75 * P, cover=0.85)
    for i, b in enumerate(stones[:3]):
        nd.crust(m, og, "givre_pierre_%d" % i, b, "frost", th=0.75 * P, cover=0.8)
    for i, x in enumerate((-0.85, -0.45, -0.05)):
        nd.icicle(m, og, "stalactite_%d" % i, (x, 0.85 - 2.0 * P, 1.3 + 1.5 * P), 0.1 + 0.04 * (i % 2))
    m.fx("fx_soul_0", (-0.35, 1.15, 0.85))
    # colliders : les quatre caisses
    m.collide((-0.49, 0.0, -1.14, 0.99, 1.3, 0.14))
    m.collide((-1.9, 0.0, -0.74, -0.55, 1.05, 0.32))
    m.collide((-1.05, 0.0, 0.4, 0.25, 0.85, 1.3))
    m.collide((1.1, 0.0, -0.6, 1.76, 0.62, 0.06))
    return m


def main():
    return nd.finish(build(), light=1, required=REQUIRED, yaw=-18, pitch=20)


if __name__ == "__main__":
    main()
