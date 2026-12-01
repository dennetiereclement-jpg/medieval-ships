"""jungle_statue_serpent (1.37.0, groupe B) : statue serpent (case 17 de ref137/jungle.png).

Tete de serpent geante en blocs de pierre, gueule grande ouverte vers la gauche (-x) : machoire superieure et museau,
arcade, yeux jaunes lumineux (os pulse_0, pulsation lente), crocs blancs, dents, gorge sombre et langue ; cou de
pierre qui descend vers un socle a degres (escalier devant), masse du corps derriere couverte de mousse (franges,
mottes, lianes). Fleurs rouges, plantes bleutees et fougeres au pied (pas de plateforme).
~4.4 x 3.4 x 3.0 blocs. Os : pulse_0 (yeux), wave_0..1 (lianes libres), fx_leaf_0.
    python3 tools/jungle/generate_jungle_statue_serpent.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_b as jb  # noqa: E402

P = jb.P
NAME = "jungle_statue_serpent"
REQUIRED = ("pulse_0", "wave_0", "wave_1", "fx_leaf_0")
SOURCES = ({"box": ((-0.56, 2.56, 0.6), (-0.3, 2.78, 0.68)), "r": 0.55, "k": 0.8, "c": (240, 220, 60)},
           {"box": ((-0.56, 2.56, -0.78), (-0.3, 2.78, -0.7)), "r": 0.55, "k": 0.8, "c": (240, 220, 60)})


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(17)
    # ---- socle a degres : escalier devant (gauche), bloc a droite
    for i, (z0, z1, h) in enumerate(((1.12, 1.52, 0.25), (0.74, 1.12, 0.5), (-1.06, 0.74, 0.75))):
        jb.courses(m, r, "degre_%d" % i, -2.02, 0.72, 0.0, h, z0, z1, rng, heights=(0.25,), lengths=(0.45, 0.55, 0.65),
                   jz=(0, 1) if i < 2 else (0,), jzb=(0,) if i < 2 else (0, 1), jx=(0, 1), moss_rows=1, moss_p=0.45)
    jb.courses(m, r, "bloc_d", 0.72, 1.7, 0.0, 0.84, -1.04, 0.92, rng, heights=(0.28,), lengths=(0.45, 0.5),
               jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=1, moss_p=0.6)
    # ---- cou et masse du corps derriere
    neck, _t = jb.courses(m, r, "cou", -0.82, 0.42, 0.75, 2.2, -0.72, 0.6, rng, heights=(0.3, 0.32, 0.34),
                          lengths=(0.4, 0.5), jz=(0, 1), jzb=(0, 1), jx=(0, 1), moss_rows=0)
    body, bt = jb.courses(m, r, "corps", 0.42, 1.62, 0.84, 2.0, -1.02, 0.5, rng, heights=(0.3, 0.34, 0.32),
                          lengths=(0.4, 0.5), jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=2, moss_p=0.85,
                          top=lambda x: 2.0 if x < 1.15 else 1.62)
    # ---- tete : crane, museau, arcade, machoire inferieure ouverte
    Z0, Z1 = -0.7, 0.6
    cr, ct = jb.courses(m, r, "crane", -0.78, 0.92, 2.2, 3.16, Z0, Z1, rng, heights=(0.32,), lengths=(0.45, 0.55, 0.6),
                        jz=(0, 1), jzb=(0, 1), jx=(0,), moss_rows=1, moss_p=0.8)
    m.box(r, "museau_bas", -2.02, 2.15, -0.58, -0.76, 2.42, 0.48, "rock")
    m.box(r, "museau_haut", -1.98, 2.42, -0.54, -0.76, 2.74, 0.44, "rock")
    m.box(r, "museau_front", -1.32, 2.74, -0.6, -0.76, 2.92, 0.5, "rock")
    m.box(r, "narine", -1.92, 2.74, 0.12, -1.8, 2.78, 0.24, "flesh")
    m.box(r, "narine_2", -1.92, 2.74, -0.32, -1.8, 2.78, -0.2, "flesh")
    m.box(r, "arcade", -0.86, 2.86, Z0 - P, -0.08, 3.06, Z1 + P, "carved")
    m.box(r, "joue", -0.78, 2.2, Z0 - P, -0.24, 2.52, Z1 + P, "rock")
    # machoire inferieure grande ouverte : bout bas, remonte vers la charniere
    m.box(r, "machoire_bout", -1.86, 1.2, -0.48, -1.22, 1.46, 0.38, "rock")
    m.box(r, "machoire_mil", -1.22, 1.32, -0.5, -0.66, 1.6, 0.4, "rock")
    m.box(r, "charniere", -0.82, 1.5, -0.6, -0.4, 2.2, 0.5, "rock")
    # gueule : gorge sombre, langue
    m.box(r, "gorge", -1.36, 1.6, -0.42, -0.76, 2.15, 0.32, "flesh")
    m.box(r, "palais", -1.9, 2.1, -0.46, -0.76, 2.15, 0.36, "flesh")
    m.box(r, "langue", -1.5, 1.6, -0.12, -0.9, 1.68, 0.1, "tongue")
    m.box(r, "langue_bout", -1.72, 1.46, -0.14, -1.5, 1.54, 0.08, "tongue")
    # crocs (machoire superieure), dents (inferieure)
    for i, (x, z, L) in enumerate(((-1.88, 0.34, 0.4), (-1.88, -0.44, 0.4), (-1.5, 0.38, 0.22), (-1.5, -0.48, 0.22),
                                   (-1.18, 0.38, 0.16), (-1.18, -0.48, 0.16))):
        w = 0.13 if L > 0.3 else 0.08
        m.box(r, "croc_%d" % i, x - w / 2, 2.15 - L, z - w / 2, x + w / 2, 2.15, z + w / 2, "bone")
        if L > 0.3:
            m.box(r, "croc_pointe_%d" % i, x - 0.03, 2.15 - L - 0.08, z - 0.03, x + 0.03, 2.15 - L, z + 0.03, "bone")
    for i, (x, y, z) in enumerate(((-1.78, 1.46, 0.28), (-1.78, 1.46, -0.38), (-1.42, 1.46, 0.3), (-1.42, 1.46, -0.4),
                                   (-1.0, 1.6, 0.32), (-1.0, 1.6, -0.42))):
        m.box(r, "dent_%d" % i, x - 0.04, y, z - 0.04, x + 0.04, y + 0.16, z + 0.04, "bone")
    # yeux lumineux (pulsation lente)
    pul = m.bone("pulse_0", pivot=(-0.43, 2.67, 0.0))
    for k, (za, zb) in enumerate(((Z1 + P, Z1 + 2 * P), (Z0 - 2 * P, Z0 - P))):
        m.box(pul, "glow_oeil_%d" % k, -0.6, 2.56, za, -0.2875, 2.81, zb, "glow_eye")
    # ---- mousse : crane, corps, franges, mottes ; lianes
    m.box(r, "mousse_crane", -0.86, 3.16, Z0 - 0.08, 0.98, 3.28, Z1 + 0.08, {"all": "moss", "-y": "moss_dark"})
    jb.moss_lumps(m, r, "motte_crane", -0.6, 0.85, Z0, Z1, 3.28, 5, rng, size=(0.3, 0.7))
    m.box(r, "mousse_nuque", 0.9, 2.0, Z0 - 0.04, 1.06, 3.2, Z1 - 0.1, {"all": "moss", "-y": "moss_dark"})
    m.box(r, "mousse_museau", -1.3, 2.92, -0.5, -0.8, 3.0, 0.4, "moss")
    for b in bt:
        jb.moss_cap(m, r, m.uniq("mousse_corps"), b, rng, th=P * rng.choice((2, 3)), cover=1.0, over=P,
                    sides=("+z", "+x", "-z"), fr=0.6)
    for key, a0, a1, h in (("+z", -0.86, 0.2, 0.32), ("+z", 0.2, 1.14, 0.5), ("-z", -0.86, 1.14, 0.55), ("+x", Z0, Z1, 0.7)):
        b = max(ct, key=lambda c: c.hi[0]) if key == "+x" else ct[0]
        jb.fringe(m, d, m.uniq("cut_frange_crane"), b, key, h=h, off=0.08 + P / 2, a0=a0, a1=a1, y_top=3.16)
    for i, (x, z, L, key, yt) in enumerate(((0.1, Z1 + 0.08 + P, 1.2, "+z", 3.16), (0.7, Z1 + 0.08 + 2.5 * P, 1.1, "+z", 3.16),
                                            (1.06 + P, -0.2, 1.3, "+x", 3.16), (1.06 + P + 1.0 / 64, 0.25, 0.9, "+x", 3.16),
                                            (0.5, Z0 - 0.08 - P, 1.3, "+z", 3.16), (1.62 + 0.1, -0.4, 0.9, "+x", 1.62))):
        jb.vine_plane(m, d, m.uniq("cut_liane"), (x, yt, z), L, key, w=0.42)
    for i, (x, z, L) in enumerate(((-0.7, Z1 + 0.22, 0.75), (-0.2, Z1 + 0.24, 0.55))):
        wb = m.bone("wave_%d" % i, pivot=(x, 2.86, z))
        jb.vine_plane(m, wb, "cut_liane_libre_%d" % i, (x, 2.86, z), L, "+z", w=0.4)
    # ---- vegetation : fleurs rouges, plantes bleutees, fougeres, herbes
    for i, (x, y, z, h) in enumerate(((0.95, 0.0, 1.22, 0.7), (1.35, 0.0, 1.12, 0.6), (0.6, 0.5, 0.96, 0.46),
                                      (1.2, 0.84, 0.7, 0.42), (1.55, 0.0, 1.45, 0.4))):
        jb.flower(m, d, "fleur_%d" % i, (x, y, z), h, rng, "red")
    jb.fern(m, d, "plante_bleue", (1.7, 0.02, 1.3), 5, 0.55, rng, kind="blue", pitch=(30, 55), w=0.34)
    jb.fern(m, d, "plante_bleue_2", (-0.2, 0.02, 1.7), 4, 0.45, rng, kind="blue", pitch=(30, 55), w=0.3)
    jb.fern(m, d, "fougere_g", (-2.2, 0.02, 0.9), 7, 1.1, rng, pitch=(44, 72), w=0.48, yaw0=-50, spread=230)
    jb.fern(m, d, "fougere_d", (1.95, 0.02, 0.5), 7, 1.0, rng, pitch=(44, 72), w=0.46, yaw0=60, spread=230)
    jb.fern(m, d, "fougere_dos", (1.4, 0.02, -1.25), 5, 0.85, rng, pitch=(40, 66), w=0.42, yaw0=180, spread=200)
    for i, (x, z, h) in enumerate(((-1.7, 1.7, 0.3), (-1.0, 1.75, 0.26), (0.3, 1.7, 0.3), (-2.2, 0.2, 0.32), (2.0, 1.1, 0.3),
                                   (1.9, -0.4, 0.34), (-1.4, 1.3, 0.22))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.25 if (z < 1.52 and x < 0.72 and z > 1.12) else 0.0, z), h, rng)
    jb.rubble(m, r, "eclat", (-2.3, None, 1.45), (0.3, 0.16, 0.28), "rock_moss")
    jb.rubble(m, r, "eclat", (0.85, None, 1.7), (0.24, 0.12, 0.22), "rock")
    m.fx("fx_leaf_0", (0.6, 3.4, 0.0))
    m.collide((-2.02, 0.0, -1.06, 0.72, 0.25, 1.52))
    m.collide((-2.02, 0.25, -1.06, 0.72, 0.5, 1.12))
    m.collide((-2.02, 0.5, -1.06, 0.72, 0.75, 0.74))
    m.collide((0.72, 0.0, -1.04, 1.7, 0.84, 0.92))
    m.collide((-0.82, 0.84, -1.02, 1.62, 2.0, 0.62))
    m.collide((-2.02, 1.2, -0.72, 1.06, 3.28, 0.62))
    return m


def main():
    return jb.finish(build(), light=2, required=REQUIRED, sources=SOURCES, yaw=-30, pitch=14)


if __name__ == "__main__":
    main()
