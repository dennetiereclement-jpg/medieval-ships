"""jungle_statue_moussue (1.37.0, groupe B) : statue ancienne moussue (case 3 de ref137/jungle.png).

Grande tete de pierre type moai (front, arcade saillante, orbites creuses, long nez, levres, menton, oreilles) posee
sur un cou etroit a rainure et un socle a deux degres d'assises de pierres ; mousse epaisse sur le crane (mottes,
franges) et lianes sur les flancs, taches de mousse sur le socle. A gauche un bloc moussu, un petit palmier-fougere
derriere et de grandes fleurs orange devant ; a droite une fougere et une fleur mauve ; touffes d'herbe et cailloux
au pied (pas de plateforme). ~4.2 x 3.3 x 2.6 blocs.
Os : wave_0..wave_1 (lianes libres devant les angles de la tete), fx_leaf_0..1.
    python3 tools/jungle/generate_jungle_statue_moussue.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_statue_moussue"
REQUIRED = ("wave_0", "wave_1", "fx_leaf_0")


def row(m, bone, name, y0, y1, cuts, z0, z1, rng, jz=(0, 1, 2), jzb=(0, 1), mat="rock", zf=None):
    """Assise de pierres traversantes [cuts[i], cuts[i+1]] ; zf[i] force l'avant de la pierre i."""
    out = []
    for i in range(len(cuts) - 1):
        f = (zf[i] if zf and zf[i] is not None else z1 + rng.choice(jz) * P)
        mm = mat[i] if isinstance(mat, (list, tuple)) else mat
        out.append(m.box(bone, m.uniq(name), cuts[i], y0, z0 - rng.choice(jzb) * P, cuts[i + 1], y1, f, mm))
    return out


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(3)
    # ---- socle : deux degres de deux assises, pierres en deux epaisseurs (avant / arriere)
    for half, front in ((0, True), (1, False)):
        for ri, (ya, yb) in enumerate(((0.0, 0.26), (0.26, 0.5))):
            off = 0.24 if (ri + half) % 2 else 0.0
            cuts = [-1.25] + [x for x in (-0.86 + off, -0.4 + off, 0.06 + off, 0.52 + off, 0.92) if -1.1 < x < 1.1] + [1.25]
            mats = ["rock_moss" if (ri == 1 and rng.random() < 0.45) else "rock" for _ in cuts[:-1]]
            row(m, r, "socle_%d_%d" % (half, ri), ya, yb, cuts, (0.0 if front else -1.0), (1.02 if front else 0.0), rng,
                jz=(0, 1, 2) if front else (0,), jzb=(0,) if front else (0, 1, 2), mat=mats)
        for ri, (ya, yb) in enumerate(((0.5, 0.75), (0.75, 1.0))):
            off = 0.2 if (ri + half) % 2 else 0.0
            cuts = [-1.08] + [x for x in (-0.66 + off, -0.22 + off, 0.24 + off, 0.66) if -0.95 < x < 0.95] + [1.08]
            mats = ["rock_moss" if (ri == 1 and rng.random() < 0.55) else "rock" for _ in cuts[:-1]]
            row(m, r, "degre_%d_%d" % (half, ri), ya, yb, cuts, (0.0 if front else -0.86), (0.86 if front else 0.0), rng,
                jz=(0, 1, 2) if front else (0,), jzb=(0,) if front else (0, 1, 2), mat=mats)
    # ---- cou etroit : deux montants et une rainure centrale en retrait
    for ri, (ya, yb) in enumerate(((1.0, 1.26), (1.26, 1.5))):
        row(m, r, "cou_%d" % ri, ya, yb, [-0.66, -0.18, 0.18, 0.66], -0.56, 0.48, rng, jz=(0, 1), jzb=(0, 1),
            zf=[None, 0.34, None], mat=["rock", "rock_dark", "rock"])
    # ---- tete : grandes assises traversantes (arriere z=-0.72, plan du visage z=0.62), grands traits sculptes
    Z0, ZF = -0.72, 0.62
    X = 0.98
    YT = 3.1
    row(m, r, "bas", 1.5, 1.84, [-X, -0.6, 0.6, X], Z0, ZF, rng, jz=(0,))
    row(m, r, "bouche", 1.84, 1.96, [-X, -0.62, 0.62, X], Z0, ZF, rng, jz=(0,), zf=[None, ZF - 3 * P, None],
        mat=["rock", "rock_dark", "rock"])
    row(m, r, "joues", 1.96, 2.4, [-X, -0.62, 0.0, 0.62, X], Z0, ZF, rng, jz=(0,))
    row(m, r, "yeux", 2.4, 2.72, [-X, -0.8, -0.22, 0.22, 0.8, X], Z0, ZF, rng, jz=(0,),
        zf=[None, ZF - 6 * P, None, ZF - 6 * P, None], mat=["rock", "rock_dark", "rock", "rock_dark", "rock"])
    row(m, r, "crane", 2.72, YT, [-X, -0.35, 0.3, X], Z0, ZF, rng, jz=(0,), mat="rock_moss")
    zb = ZF - 2 * P
    m.box(r, "menton", -0.46, 1.52, zb, 0.46, 1.7, ZF + 3 * P, "carved")
    m.box(r, "levre_bas", -0.56, 1.7, zb, 0.56, 1.84, ZF + 5 * P, "carved")
    m.box(r, "levre_haut", -0.6, 1.96, zb, 0.6, 2.08, ZF + 5 * P, "carved")
    m.box(r, "narines", -0.28, 2.08, zb, 0.28, 2.22, ZF + 7 * P, "carved")
    m.box(r, "nez", -0.2, 2.22, zb, 0.2, 2.74, ZF + 7 * P, "carved")
    m.box(r, "nez_haut", -0.15, 2.74, zb, 0.15, 2.9, ZF + 5 * P, "carved")
    m.box(r, "arcade", -0.94, 2.72, zb, 0.94, 2.9, ZF + 4 * P, "carved")
    for sx in (-1, 1):
        m.box(r, "oeil_%d" % (sx > 0), sx * 0.6, 2.48, ZF - 6 * P, sx * 0.42, 2.6, ZF - 3 * P, "carved")
        m.box(r, "pommette_%d" % (sx > 0), sx * 0.64, 2.24, zb, sx * 0.94, 2.4, ZF + 2 * P, "carved")
        m.box(r, "oreille_%d" % (sx > 0), sx * X, 1.96, -0.2, sx * (X + 0.12), 2.76, 0.2, "rock")
        m.box(r, "lobe_%d" % (sx > 0), sx * X, 1.74, -0.12, sx * (X + 0.08), 1.96, 0.14, "rock")
    # mousse epaisse sur le crane (tapis, mottes, franges longues)
    crane = sorted([b for b in m.boxes if b.name.startswith("crane")], key=lambda b: b.lo[0])
    m.box(r, "mousse_crane", -X - 0.08, YT, Z0 - 0.1, X + 0.08, YT + 2 * P, ZF + 0.16, {"all": "moss", "-y": "moss_dark"})
    jb.moss_lumps(m, r, "motte_crane", -X + 0.05, X - 0.05, Z0, ZF, YT + 2 * P, 7, rng, size=(0.3, 0.75))
    for key in ("+z", "-z", "+x", "-x"):
        b = crane[0] if key == "-x" else crane[-1]
        k = 2 if key in ("+z", "-z") else 0
        for i, (a0, a1, h) in enumerate(((-X, -0.55, 0.4), (-0.55, 0.45, 0.14), (0.45, X, 0.46)) if k == 2 else
                                        ((Z0, -0.2, 0.55), (-0.2, ZF, 0.4),)):
            jb.fringe(m, d, m.uniq("cut_frange_crane"), b, key, h=h * rng.uniform(0.9, 1.3), off=0.1 + P / 2 + (i % 2) / 64.0,
                      a0=a0, a1=a1, y_top=YT)
    # mousse en coulees sur le visage et taches sur le socle
    m.box(r, "mousse_joue_g", -X + P, 2.08, ZF, -0.7, 2.24, ZF + 1.5 * P, "moss")
    m.box(r, "mousse_front", 0.36, 2.92, ZF, 0.9, 3.0, ZF + 1.5 * P, "moss")
    socle_tops = [b for b in m.boxes if b.name.startswith(("degre_0_1", "socle_0_1"))]
    for i, b in enumerate(socle_tops[::2]):
        jb.moss_cap(m, r, m.uniq("mousse_socle"), b, rng, th=P, cover=0.7, over=P / 2, sides=("+z",), fr=0.22)
    # ---- bloc moussu a gauche, palmier-fougere derriere, fleurs orange
    blk = m.box(r, "bloc_g", -2.1, 0.0, -0.02, -1.32, 0.8, 0.78, "rock")
    jb.moss_cap(m, r, "mousse_bloc", blk, rng, th=2 * P, cover=1.0, over=P, sides=("+z", "-x", "+x"), fr=0.4)
    jb.rubble(m, r, "eclat", (-1.5, None, 1.1), (0.3, 0.16, 0.26), "rock")
    jb.rubble(m, r, "eclat", (1.4, None, 1.16), (0.36, 0.14, 0.3), "rock_moss")
    jb.rubble(m, r, "eclat", (0.45, None, 1.28), (0.22, 0.1, 0.2), "rock")
    jb.palm(m, r, "palmier_g", (-1.72, 0.0, -0.42), 1.3, rng, lean=(0.08, 0.04), n=11, L=2.3, kind="fern", trunk_w=0.2,
            p1=(60, 84), p2=(26, 55), w=0.66, fbone=d)
    jb.fern(m, d, "fougere_d", (1.5, 0.02, 0.0), 8, 1.2, rng, pitch=(45, 74), droop=(5, 30), w=0.48, yaw0=60, spread=230)
    jb.fern(m, d, "fougere_dd", (1.3, 0.02, -0.82), 5, 1.0, rng, pitch=(40, 66), w=0.4)
    jb.fern(m, d, "fougere_gg", (-2.05, 0.02, 0.95), 4, 0.6, rng, pitch=(38, 62), w=0.36)
    for i, (x, z, h) in enumerate(((-1.86, 1.0, 0.86), (-1.4, 1.2, 0.74), (-1.02, 1.36, 0.6), (-1.72, 1.45, 0.5))):
        jb.flower(m, d, "fleur_%d" % i, (x, 0.0, z), h, rng, "or")
    jb.flower(m, d, "fleur_mauve", (1.7, 0.0, 1.04), 0.4, rng, "lil")
    for i, (x, z, h) in enumerate(((-0.72, 1.28, 0.36), (0.0, 1.26, 0.3), (0.76, 1.28, 0.4), (1.2, 1.36, 0.3), (-1.26, 1.56, 0.3),
                                   (1.82, 0.62, 0.34), (-2.24, 0.5, 0.32), (0.3, 1.44, 0.26), (-1.0, -1.2, 0.3),
                                   (0.9, -1.16, 0.34))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    # ---- lianes : statiques sur les flancs (jusqu'au socle) et au bord du visage, deux libres (wave) aux angles
    for i, (z, L) in enumerate(((0.5, 2.05), (0.22, 1.5), (-0.08, 1.85), (-0.38, 1.25), (-0.62, 1.7))):
        for sx in (-1, 1):
            if (i + (sx > 0)) % 5 == 4:
                continue
            xo = sx * (X + 0.12 + 0.1 + (i % 3) / 64.0)
            jb.vine_plane(m, d, m.uniq("cut_liane_flanc"), (xo, YT, z), L * (0.9 if sx > 0 else 1.0), "+x" if sx > 0 else "-x")
    for i, (x, L) in enumerate(((-0.86, 0.75), (0.84, 0.95), (-0.5, 0.3), (0.55, 0.36))):
        jb.vine_plane(m, d, m.uniq("cut_liane_face"), (x, YT, ZF + 0.16 + P + (i % 3) / 64.0), L, "+z", w=0.36)
    for i, (sx, L) in enumerate(((-1, 1.3), (1, 1.15))):
        wb = m.bone("wave_%d" % i, pivot=(sx * 0.95, YT + 0.01, ZF + 0.34))
        jb.vine_plane(m, wb, "cut_liane_libre_%d" % i, (sx * 0.95, YT + 0.01, ZF + 0.34), L, "+z", w=0.44)
    for i, (x, L) in enumerate(((0.4, 1.5), (-0.5, 1.1), (-0.05, 0.8))):
        jb.vine_plane(m, d, m.uniq("cut_liane_dos"), (x, YT, Z0 - 0.1 - 2 * P - i / 64.0), L, "+z")
    m.fx("fx_leaf_0", (-1.6, 2.2, -0.4))
    m.fx("fx_leaf_1", (0.2, 3.3, 0.2))
    m.collide((-1.25, 0.0, -1.0, 1.25, 0.5, 1.02))
    m.collide((-1.08, 0.5, -0.86, 1.08, 1.0, 0.86))
    m.collide((-0.98, 1.0, -0.72, 0.98, 3.22, 0.75))
    m.collide((-2.1, 0.0, -0.02, -1.32, 0.92, 0.78))
    return m


def main():
    return jb.finish(build(), light=0, required=REQUIRED, yaw=-24, pitch=14)


if __name__ == "__main__":
    main()
