"""jungle_colonne_brisee (1.37.0, groupe B) : colonne brisee (case 10 de ref137/jungle.png).

Une colonne cannelee octogonale couchee sur le sol (tambours, bagues a grecques gravees aux deux bouts, bout avant
a creux circulaire) et, a droite, un pilier debout (socle a deux degres, tore, fut cannele octogonal, gorgerin,
chapiteau carre couvert de mousse avec une petite fougere ; lianes qui pendent du chapiteau et ondulent). Grande
fougere derriere la colonne couchee, eclats de pierre et herbes au pied (pas de plateforme).
~5.4 x 3.9 x 2.4 blocs. Os : wave_0..wave_2 (lianes du chapiteau), fx_leaf_0..1.
    python3 tools/jungle/generate_jungle_colonne_brisee.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_colonne_brisee"
REQUIRED = ("wave_0", "wave_1", "wave_2", "fx_leaf_0")


def octo_x(m, bone, name, x0, x1, yc, zc, R, mat, end=None, rot=None, pivot=None):
    """Prisme octogonal (gradins) couche le long de x ; end = {'-x': spec} pour le bout ; rot / pivot : tout le
    prisme tourne autour de pivot."""
    out = []
    for i, (hz, hy) in enumerate(((R, R * 0.42), (R * 0.42, R), (R * 0.76, R * 0.76))):
        spec = {"all": mat}
        if end:
            spec.update(end)
        st = (0.0, 2.0 / 64, 4.0 / 64)[i] if rot is not None else 0.0     # bouts en gradins (jamais coplanaires)
        lo, hi = (x0 + st, yc - hy, zc - hz), (x1 - st, yc + hy, zc + hz)
        if rot is None:
            out.append(m.box(bone, "%s_%d" % (name, i), *lo, *hi, spec))
        else:
            out.append(m.rbox(bone, "%s_%d" % (name, i), lo, hi, spec, rot, pivot))
    return out


def octo_y(m, bone, name, y0, y1, xc, zc, R, mat):
    out = []
    for i, (hx, hz) in enumerate(((R, R * 0.42), (R * 0.42, R), (R * 0.76, R * 0.76))):
        out.append(m.box(bone, "%s_%d" % (name, i), xc - hx, y0, zc - hz, xc + hx, y1, zc + hz, mat))
    return out


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(10)
    # ---- colonne couchee : fut cannele, bagues a grecques, bout avant a creux
    R, zc = 0.6, 0.3
    Rc = R + 2 * P
    yc = Rc + 0.002
    piv = (-0.8, yc, zc)
    Ry = jb._ry(24.0)                       # la colonne couchee file en biais vers l'arriere droit
    octo_x(m, r, "fut", -1.9, 0.3, yc, zc, R, "flutes_h", rot=Ry, pivot=piv)
    octo_x(m, r, "bague_av", -2.48, -1.98, yc, zc, Rc, "meander", end={"-x": ("col_end", "decal", (-2.48, yc + 0.75, zc - 0.75))},
           rot=Ry, pivot=piv)
    octo_x(m, r, "bague_ar", 0.4, 0.82, yc, zc, Rc, "meander", end={"+x": ("col_end", "decal", (0.82, yc + 0.75, zc + 0.75))},
           rot=Ry, pivot=piv)
    for nm, lo, hi in (("mousse_fut_0", (-1.5, yc + R - P, zc - 0.2), (-0.7, yc + R + P, zc + 0.2)),
                       ("mousse_fut_1", (-0.3, yc + R * 0.76 - P, zc + 0.1), (0.3, yc + R * 0.76 + P, zc + 0.48)),
                       ("mousse_bague", (-2.4, yc + Rc - P, zc - 0.22), (-2.1, yc + Rc + P * 1.5, zc + 0.22))):
        m.rbox(r, nm, lo, hi, "moss", Ry, piv)
    # ---- pilier debout (plus trapu que la colonne couchee n'est longue, comme sur la planche)
    xc, zp = 1.98, -0.2
    jb.courses(m, r, "socle", xc - 0.9, xc + 0.9, 0.0, 0.28, zp - 0.88, zp + 0.88, rng, heights=(0.28,),
               lengths=(0.55, 0.65), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=1, moss_p=0.4)
    jb.courses(m, r, "socle_h", xc - 0.76, xc + 0.76, 0.28, 0.54, zp - 0.74, zp + 0.74, rng, heights=(0.26,),
               lengths=(0.7, 0.8), jz=(0, 1), jzb=(0, 1), jx=(0,), moss_rows=1, moss_p=0.5)
    octo_y(m, r, "tore", 0.54, 0.68, xc, zp, 0.66, "carved")
    octo_y(m, r, "pilier", 0.68, 2.72, xc, zp, 0.56, "flutes_v")
    octo_y(m, r, "gorgerin", 2.72, 2.84, xc, zp, 0.63, "carved")
    caps = []
    for j, (a, b) in enumerate(((xc - 0.8, xc + 0.06), (xc + 0.06, xc + 0.8))):
        caps.append(m.box(r, "chapiteau_%d" % j, a, 2.84, zp - 0.8 - j * P, b, 3.22 - j * P, zp + 0.8, "rock"))
    YC = 3.22
    m.box(r, "mousse_chap", xc - 0.86, YC, zp - 0.86, xc + 0.84, YC + 0.12, zp + 0.86, {"all": "moss", "-y": "moss_dark"})
    jb.moss_lumps(m, r, "motte_chap", xc - 0.7, xc + 0.7, zp - 0.7, zp + 0.7, YC + 0.12, 4, rng, size=(0.3, 0.6))
    for key in ("+z", "-z", "+x", "-x"):
        jb.fringe(m, d, m.uniq("cut_frange_chap"), caps[1] if key != "-x" else caps[0], key,
                  h=rng.uniform(0.25, 0.45), off=0.06 + P / 2, a0=(xc - 0.82) if key in ("+z", "-z") else zp - 0.82,
                  a1=(xc + 0.82) if key in ("+z", "-z") else zp + 0.82, y_top=YC - P)
    jb.fern(m, d, "fougere_chap", (xc + 0.15, YC + 0.14, zp - 0.1), 6, 0.7, rng, pitch=(40, 70), w=0.36)
    # lianes du chapiteau : libres devant le fut (ondulent), et sur le flanc droit
    for i, (x, z, L, key) in enumerate(((xc - 0.6, zp + 0.92, 1.6, "+z"), (xc + 0.5, zp + 0.92, 1.1, "+z"))):
        wb = m.bone("wave_%d" % i, pivot=(x, YC + 0.01, z))
        jb.vine_plane(m, wb, "cut_liane_chap_%d" % i, (x, YC + 0.01, z), L, key, w=0.42)
    wb = m.bone("wavez_0", pivot=(xc + 0.92, YC + 0.01, zp + 0.2))
    jb.vine_plane(m, wb, "cut_liane_chap_2", (xc + 0.92, YC + 0.01, zp + 0.2), 1.9, "+x", w=0.44)
    wb = m.bone("wave_2", pivot=(xc - 0.1, YC + 0.01, zp - 0.92))
    jb.vine_plane(m, wb, "cut_liane_chap_3", (xc - 0.1, YC + 0.01, zp - 0.92), 1.4, "+z", w=0.42)
    jb.vine_plane(m, d, "cut_liane_chap_4", (xc - 0.91, YC + 0.01, zp - 0.3), 1.0, "-x", w=0.4)
    # ---- fougere derriere la colonne couchee, eclats, herbes
    jb.fern(m, d, "fougere_g", (-2.3, 0.02, -0.25), 14, 2.4, rng, pitch=(58, 84), droop=(0, 22), w=0.8)
    jb.fern(m, d, "fougere_g2", (-1.5, 0.02, -0.75), 7, 1.5, rng, pitch=(50, 78), w=0.6)
    jb.fern(m, d, "fougere_m", (-0.6, 0.02, -0.75), 6, 1.2, rng, pitch=(40, 66), w=0.46)
    jb.fern(m, d, "fougere_d", (2.95, 0.02, 0.45), 5, 0.7, rng, pitch=(40, 64), w=0.42, yaw0=60, spread=200)
    for i, (x, z, s) in enumerate(((-2.3, 1.12, (0.4, 0.2, 0.32)), (-0.75, 1.15, (0.44, 0.2, 0.34)), (0.95, 0.95, (0.26, 0.14, 0.24)),
                                   (3.0, -0.9, (0.3, 0.16, 0.3)))):
        jb.rubble(m, r, "eclat", (x, None, z), s, "rock" if i % 2 else "rock_moss")
    for i, (x, z, h) in enumerate(((-1.6, 1.2, 0.34), (-1.1, 1.05, 0.3), (-0.2, 1.1, 0.36), (0.5, 1.15, 0.3), (1.2, 0.85, 0.38),
                                   (1.6, 0.95, 0.42), (2.2, 0.95, 0.36), (2.85, 0.8, 0.4), (-2.75, 0.6, 0.3),
                                   (0.95, -0.3, 0.3), (1.0, 0.45, 0.32), (3.0, -0.2, 0.34), (-0.1, -0.6, 0.3),
                                   (-2.7, 1.0, 0.34), (-0.5, 1.35, 0.3), (0.3, 0.95, 0.36), (2.5, 1.0, 0.36), (1.3, 1.1, 0.32))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.0, z), h, rng)
    m.fx("fx_leaf_0", (xc, 3.7, zp))
    m.fx("fx_leaf_1", (-2.1, 1.9, -0.7))
    m.collide((-2.4, 0.0, zc - 0.2, -1.2, yc + Rc, zc + 1.2))
    m.collide((-1.4, 0.0, zc - 0.65, 0.0, yc + Rc, zc + 0.65))
    m.collide((-0.2, 0.0, zc - 1.25, 0.65, yc + Rc, zc - 0.05))
    m.collide((xc - 0.9, 0.0, zp - 0.88, xc + 0.9, 0.68, zp + 0.88))
    m.collide((xc - 0.62, 0.68, zp - 0.62, xc + 0.62, 2.84, zp + 0.62))
    m.collide((xc - 0.84, 2.84, zp - 0.84, xc + 0.84, YC + 0.12, zp + 0.84))
    return m


def main():
    return jb.finish(build(), light=0, required=REQUIRED, yaw=-26, pitch=16)


if __name__ == "__main__":
    main()
