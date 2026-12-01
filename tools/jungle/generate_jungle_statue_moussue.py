"""jungle_statue_moussue (1.37.0, groupe B) : statue ancienne moussue (case 3 de ref137/jungle.png).

Statue HAUTE (~2 fois plus haute que large) : visage allonge type moai (front, arcade saillante, orbites creuses,
long nez, levres, menton, oreilles) pose sur un CORPS en colonne de blocs de pierre empiles, aussi large que la tete,
qui descend jusqu'a un socle bas de deux assises ; mousse epaisse sur le crane (mottes, franges), longues lianes sur
les flancs, taches de mousse sur le corps et le socle. A gauche un bloc moussu plus bas, un palmier-fougere derriere
et de grandes fleurs orange devant ; a droite une fougere et une fleur mauve ; touffes d'herbe et cailloux au pied
(pas de plateforme). Statue ~2.0 de large (socle 2.4) x 4.35 de haut x 1.5 ; ~4.1 x 4.35 x 2.5 avec la vegetation.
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
    # ---- socle bas : deux assises, pierres en deux epaisseurs (avant / arriere)
    for half, front in ((0, True), (1, False)):
        for ri, (ya, yb, xw, zw) in enumerate(((0.0, 0.24, 1.2, 1.0), (0.24, 0.46, 1.08, 0.88))):
            off = 0.24 if (ri + half) % 2 else 0.0
            cuts = [-xw] + [x for x in (-0.8 + off, -0.34 + off, 0.12 + off, 0.58 + off) if -xw + 0.15 < x < xw - 0.15] + [xw]
            mats = ["rock_moss" if (ri == 1 and rng.random() < 0.5) else "rock" for _ in cuts[:-1]]
            row(m, r, "socle_%d_%d" % (half, ri), ya, yb, cuts, (0.0 if front else -zw), (zw if front else 0.0), rng,
                jz=(0, 1, 2) if front else (0,), jzb=(0,) if front else (0, 1, 2), mat=mats)
    # ---- corps : colonne de blocs de pierre empiles, aussi large que la tete, du socle au menton
    Z0, ZF = -0.72, 0.62
    X = 0.98
    body, _t = jb.courses(m, r, "corps", -0.96, 0.96, 0.46, 2.1, -0.66, 0.5, rng, heights=(0.3, 0.36, 0.33),
                          lengths=(0.5, 0.62, 0.72), jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=0)
    for b in body:
        if rng.random() < 0.3:
            b.faces = {k: m._spec("rock_moss") for k in jb.KEYS}
    for i, (x0, x1, y0, y1) in enumerate(((-0.8, -0.36, 1.2, 1.5), (0.3, 0.74, 0.62, 0.86), (-0.2, 0.28, 1.72, 1.9))):
        front = max(b.hi[2] for b in body if b.lo[0] < (x0 + x1) / 2 < b.hi[0] and b.lo[1] < (y0 + y1) / 2 < b.hi[1])
        m.box(r, "mousse_corps_%d" % i, x0, y0, front - P, x1, y1, front + P, "moss")
    # ---- tete moai : visage allonge (plus haut que large), grandes assises traversantes, traits sculptes en saillie
    YT = 4.12
    row(m, r, "bas", 2.1, 2.48, [-X, -0.6, 0.6, X], Z0, ZF, rng, jz=(0,))
    row(m, r, "bouche", 2.48, 2.6, [-X, -0.62, 0.62, X], Z0, ZF, rng, jz=(0,), zf=[None, ZF - 3 * P, None],
        mat=["rock", "rock_dark", "rock"])
    row(m, r, "joues", 2.6, 2.96, [-X, -0.62, 0.0, 0.62, X], Z0, ZF, rng, jz=(0,))
    row(m, r, "joues_h", 2.96, 3.28, [-X, -0.66, -0.1, 0.4, X], Z0, ZF, rng, jz=(0,))
    row(m, r, "yeux", 3.28, 3.6, [-X, -0.8, -0.22, 0.22, 0.8, X], Z0, ZF, rng, jz=(0,),
        zf=[None, ZF - 6 * P, None, ZF - 6 * P, None], mat=["rock", "rock_dark", "rock", "rock_dark", "rock"])
    row(m, r, "front", 3.6, 3.84, [-X, -0.3, 0.34, X], Z0, ZF - P, rng, jz=(0,))
    row(m, r, "crane", 3.84, YT, [-X, -0.35, 0.3, X], Z0, ZF, rng, jz=(0,), mat="rock_moss")
    zb = ZF - 2 * P
    m.box(r, "menton", -0.46, 2.12, zb, 0.46, 2.32, ZF + 3 * P, "carved")
    m.box(r, "levre_bas", -0.56, 2.32, zb, 0.56, 2.48, ZF + 5 * P, "carved")
    m.box(r, "levre_haut", -0.6, 2.6, zb, 0.6, 2.74, ZF + 5 * P, "carved")
    m.box(r, "narines", -0.28, 2.74, zb, 0.28, 2.9, ZF + 7 * P, "carved")
    m.box(r, "nez", -0.2, 2.9, zb, 0.2, 3.5, ZF + 7 * P, "carved")
    m.box(r, "nez_haut", -0.15, 3.5, zb, 0.15, 3.66, ZF + 5 * P, "carved")
    m.box(r, "arcade", -0.94, 3.6, zb, 0.94, 3.8, ZF + 4 * P, "carved")
    for sx in (-1, 1):
        m.box(r, "oeil_%d" % (sx > 0), sx * 0.6, 3.36, ZF - 6 * P, sx * 0.42, 3.5, ZF - 3 * P, "carved")
        m.box(r, "pommette_%d" % (sx > 0), sx * 0.64, 3.1, zb, sx * 0.94, 3.28, ZF + 2 * P, "carved")
        m.box(r, "oreille_%d" % (sx > 0), sx * X, 2.62, -0.2, sx * (X + 0.12), 3.6, 0.2, "rock")
        m.box(r, "lobe_%d" % (sx > 0), sx * X, 2.36, -0.12, sx * (X + 0.08), 2.62, 0.14, "rock")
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
    m.box(r, "mousse_joue_g", -X + P, 2.74, ZF, -0.7, 2.9, ZF + 1.5 * P, "moss")
    m.box(r, "mousse_front", 0.36, 3.9, ZF, 0.9, 3.98, ZF + 1.5 * P, "moss")
    socle_tops = [b for b in m.boxes if b.name.startswith("socle_0_1")]
    for i, b in enumerate(socle_tops[::2]):
        jb.moss_cap(m, r, m.uniq("mousse_socle"), b, rng, th=P, cover=0.7, over=P / 2, sides=("+z",), fr=0.18)
    # ---- bloc moussu plus bas a gauche, palmier-fougere derriere, fleurs orange devant
    blk = m.box(r, "bloc_g", -2.02, 0.0, 0.0, -1.3, 0.66, 0.74, "rock")
    jb.moss_cap(m, r, "mousse_bloc", blk, rng, th=2 * P, cover=1.0, over=P, sides=("+z", "-x", "+x"), fr=0.36)
    jb.rubble(m, r, "eclat", (-1.5, None, 1.1), (0.3, 0.16, 0.26), "rock")
    jb.rubble(m, r, "eclat", (1.36, None, 1.1), (0.36, 0.14, 0.3), "rock_moss")
    jb.rubble(m, r, "eclat", (0.45, None, 1.2), (0.22, 0.1, 0.2), "rock")
    jb.palm(m, r, "palmier_g", (-1.68, 0.0, -0.42), 1.45, rng, lean=(0.06, 0.04), n=11, L=2.6, kind="fern", trunk_w=0.2,
            p1=(60, 84), p2=(26, 55), w=0.66, fbone=d)
    jb.fern(m, d, "fougere_d", (1.42, 0.02, 0.0), 10, 1.6, rng, pitch=(50, 78), droop=(5, 30), w=0.56, yaw0=60, spread=230)
    jb.fern(m, d, "fougere_dd", (1.25, 0.02, -0.8), 5, 1.0, rng, pitch=(40, 66), w=0.4)
    jb.fern(m, d, "fougere_gg", (-2.0, 0.02, 0.95), 4, 0.6, rng, pitch=(38, 62), w=0.36)
    for i, (x, z, h) in enumerate(((-1.86, 0.98, 0.86), (-1.42, 1.16, 0.76), (-1.04, 1.3, 0.62), (-1.72, 1.42, 0.52),
                                   (-2.2, 0.75, 0.6))):
        jb.flower(m, d, "fleur_%d" % i, (x, 0.0, z), h, rng, "or")
    jb.flower(m, d, "fleur_mauve", (1.62, 0.0, 1.0), 0.4, rng, "lil")
    for i, (x, z, h) in enumerate(((-0.72, 1.18, 0.36), (0.0, 1.16, 0.3), (0.76, 1.18, 0.4), (1.16, 1.3, 0.3), (-1.26, 1.5, 0.3),
                                   (1.74, 0.6, 0.34), (-2.2, 0.5, 0.32), (0.3, 1.36, 0.26), (-1.0, -1.14, 0.3),
                                   (0.9, -1.1, 0.34))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    # ---- lianes : longues, plaquees sur les flancs de la tete et du corps, au bord du visage ; deux libres (wave)
    for i, (z, L, sx) in enumerate(((0.45, 3.1, -1), (-0.45, 2.4, -1), (-0.62, 1.6, -1), (0.4, 2.2, 1), (-0.5, 3.0, 1),
                                    (0.52, 1.3, 1))):
        xo = sx * (X + 2.0 / 64 + (i % 3) / 64.0)
        jb.vine_plane(m, d, m.uniq("cut_liane_flanc"), (xo, YT, z), L, "+x" if sx > 0 else "-x", w=0.36)
    for i, (x, L) in enumerate(((-0.86, 0.8), (0.84, 1.0), (-0.5, 0.3), (0.55, 0.36))):
        jb.vine_plane(m, d, m.uniq("cut_liane_face"), (x, YT, ZF + 0.16 + P + (i % 3) / 64.0), L, "+z", w=0.36)
    for i, (sx, L) in enumerate(((-1, 1.45), (1, 1.25))):
        wb = m.bone("wave_%d" % i, pivot=(sx * 0.95, YT + 0.01, ZF + 0.34))
        jb.vine_plane(m, wb, "cut_liane_libre_%d" % i, (sx * 0.95, YT + 0.01, ZF + 0.34), L, "+z", w=0.44)
    for i, (x, L) in enumerate(((0.4, 2.6), (-0.5, 1.8), (-0.05, 1.1))):
        jb.vine_plane(m, d, m.uniq("cut_liane_dos"), (x, YT, Z0 - 0.1 - 2 * P - i / 64.0), L, "+z")
    m.fx("fx_leaf_0", (-1.6, 2.4, -0.4))
    m.fx("fx_leaf_1", (0.2, 4.35, 0.1))
    m.collide((-1.2, 0.0, -1.0, 1.2, 0.24, 1.0))
    m.collide((-1.08, 0.24, -0.88, 1.08, 0.46, 0.88))
    m.collide((-0.98, 0.46, -0.72, 0.98, 4.25, 0.75))
    m.collide((-2.02, 0.0, 0.0, -1.3, 0.8, 0.74))
    return m


def main():
    return jb.finish(build(), light=0, required=REQUIRED, yaw=-20, pitch=12)


if __name__ == "__main__":
    main()
