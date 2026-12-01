"""jungle_statue_serpent (1.37.0, groupe B) : statue serpent (case 17 de ref137/jungle.png).

Tete de serpent geante en blocs de pierre, legerement tournee vers le joueur (museau vers -x / +z, comme la case),
gueule grande ouverte : machoire superieure et museau, arcade, yeux jaunes lumineux (os pulse_0, pulsation lente),
grands crocs blancs effiles, dents, gorge sombre ; machoire inferieure articulee a la charniere (abaissee de 16 deg)
avec sa langue et ses dents. Cou de pierre qui descend vers un socle a degres (escalier devant), masse du corps
derriere couverte de mousse ; la mousse coule de la tete (franges longues, coulees sur le cou), lianes. Fleurs rouges
devant, plantes bleutees et fougeres au pied (pas de plateforme).
La tete et la machoire sont des groupes rigides : resolus (faces cachees, ecarts) dans leur repere, puis tournes en
bloc (junglelib_b.Model.set_group / apply_groups). ~4.4 x 3.4 x 3.0 blocs.
Os : pulse_0 (yeux), wave_0..1 (lianes libres devant le corps), fx_leaf_0.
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
YAW = 26.0                       # tete tournee vers le joueur
PIVOT = (-0.2, 2.2, -0.05)       # pivot de la tete (haut du cou)
HINGE = (-0.62, 1.88, 0.0)       # charniere de la machoire (repere de la tete)
JAW = 16.0                       # ouverture de la machoire


def build():
    m = jb.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(17)
    Ry = jb._ry(YAW)
    m.group_rot = {"tete": [(Ry, PIVOT)], "machoire": [(jb._rz(JAW), HINGE), (Ry, PIVOT)]}
    # ---- socle a degres : escalier devant (gauche), bloc a droite
    for i, (z0, z1, h) in enumerate(((1.12, 1.52, 0.25), (0.74, 1.12, 0.5), (-1.06, 0.74, 0.75))):
        jb.courses(m, r, "degre_%d" % i, -2.02, 0.72, 0.0, h, z0, z1, rng, heights=(0.25,), lengths=(0.38, 0.5, 0.62),
                   jz=(0, 1, 2) if i < 2 else (0,), jzb=(0,) if i < 2 else (0, 1), jx=(0, 1, 2), moss_rows=1, moss_p=0.45)
    jb.courses(m, r, "bloc_d", 0.72, 1.7, 0.0, 0.84, -1.04, 0.92, rng, heights=(0.28,), lengths=(0.42, 0.5),
               jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=1, moss_p=0.6)
    # ---- cou (monte dans la tete) et masse du corps derriere
    neck, _t = jb.courses(m, r, "cou", -0.84, 0.4, 0.75, 2.36, -0.66, 0.5, rng, heights=(0.3, 0.32, 0.34),
                          lengths=(0.4, 0.5), jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=0)
    body, bt = jb.courses(m, r, "corps", 0.4, 1.62, 0.84, 2.0, -1.02, 0.5, rng, heights=(0.3, 0.34, 0.32),
                          lengths=(0.4, 0.5), jz=(0, 1, 2), jzb=(0, 1), jx=(0, 1), moss_rows=2, moss_p=0.85,
                          top=lambda x: 2.0 if x < 1.15 else 1.62)
    # ---- tete (groupe rigide tourne vers le joueur)
    m.set_group("tete")
    Z0, Z1 = -0.7, 0.6
    cr, ct = jb.courses(m, r, "crane", -0.78, 0.86, 2.2, 3.16, Z0, Z1, rng, heights=(0.32,), lengths=(0.45, 0.55, 0.6),
                        jz=(0, 1), jzb=(0, 1), jx=(0,), moss_rows=1, moss_p=0.8)
    m.box(r, "museau_bas", -2.02, 2.15, -0.58, -0.76, 2.42, 0.48, "rock")
    m.box(r, "levre_haut", -2.06, 2.15, -0.5, -1.7, 2.3, 0.4, "rock")
    m.box(r, "museau_haut", -1.98, 2.42, -0.54, -0.76, 2.72, 0.44, "rock")
    m.box(r, "museau_front", -1.34, 2.72, -0.6, -0.76, 2.9, 0.5, "rock")
    m.box(r, "narine", -1.92, 2.72, 0.12, -1.8, 2.76, 0.24, "flesh")
    m.box(r, "narine_2", -1.92, 2.72, -0.32, -1.8, 2.76, -0.2, "flesh")
    m.box(r, "arcade", -0.86, 2.86, Z0 - P, -0.08, 3.06, Z1 + P, "carved")
    m.box(r, "joue", -0.78, 2.2, Z0 - P, -0.24, 2.52, Z1 + P, "rock")
    m.box(r, "charniere", -0.84, 1.62, -0.6, -0.4, 2.2, 0.5, "rock")
    m.box(r, "gorge", -1.84, 1.46, -0.42, -0.76, 2.15, 0.32, "flesh")
    m.box(r, "palais", -1.92, 2.1, -0.46, -0.76, 2.15, 0.36, "flesh")
    # grands crocs blancs effiles (machoire superieure), petites dents
    for i, (x, z, L) in enumerate(((-1.9, 0.33, 0.46), (-1.9, -0.43, 0.46), (-1.52, 0.37, 0.26), (-1.52, -0.47, 0.26),
                                   (-1.2, 0.37, 0.16), (-1.2, -0.47, 0.16))):
        w = 0.15 if L > 0.3 else 0.09
        m.box(r, "croc_%d" % i, x - w / 2, 2.15 - L * 0.6, z - w / 2, x + w / 2, 2.15, z + w / 2, "bone")
        m.box(r, "croc_mi_%d" % i, x - w * 0.33, 2.15 - L, z - w * 0.33, x + w * 0.33, 2.15 - L * 0.6, z + w * 0.33, "bone")
        if L > 0.3:
            m.box(r, "croc_pointe_%d" % i, x - 0.025, 2.15 - L - 0.07, z - 0.025, x + 0.025, 2.15 - L, z + 0.025, "bone")
    # yeux lumineux (pulsation lente)
    pul = m.bone("pulse_0", pivot=m.gpoint("tete", (-0.43, 2.67, 0.0)))
    for k, (za, zb) in enumerate(((Z1 + P, Z1 + 2 * P), (Z0 - 2 * P, Z0 - P))):
        m.box(pul, "glow_oeil_%d" % k, -0.6, 2.56, za, -0.2875, 2.81, zb, "glow_eye")
    # mousse epaisse sur la tete, qui coule sur les flancs (franges longues)
    m.box(r, "mousse_crane", -0.86, 3.16, Z0 - 0.08, 0.94, 3.28, Z1 + 0.08, {"all": "moss", "-y": "moss_dark"})
    jb.moss_lumps(m, r, "motte_crane", -0.6, 0.8, Z0, Z1, 3.28, 5, rng, size=(0.3, 0.7))
    m.box(r, "mousse_museau", -1.32, 2.9, -0.5, -0.8, 2.98, 0.4, "moss")
    m.box(r, "mousse_nuque", 0.86, 2.2, Z0 - 0.04, 1.0, 3.2, Z1 - 0.1, {"all": "moss", "-y": "moss_dark"})
    for key, a0, a1, h in (("+z", -0.86, 0.2, 0.55), ("+z", 0.2, 0.94, 0.85), ("-z", -0.86, 0.94, 0.8),
                           ("+x", Z0, Z1, 0.9)):
        b = max(ct, key=lambda c: c.hi[0]) if key == "+x" else ct[0]
        jb.fringe(m, d, m.uniq("cut_frange_crane"), b, key, h=h, off=0.08 + P / 2, a0=a0, a1=a1, y_top=3.16)
    for i, (x, z, L, key) in enumerate(((0.1, Z1 + 0.08 + P, 1.3, "+z"), (0.62, Z1 + 0.08 + 2.5 * P, 1.2, "+z"),
                                        (1.0 + P, -0.2, 1.3, "+x"), (1.0 + P + 1.0 / 64, 0.25, 0.9, "+x"),
                                        (0.5, Z0 - 0.08 - P, 1.3, "+z"))):
        jb.vine_plane(m, d, m.uniq("cut_liane_tete"), (x, 3.16, z), L, key, w=0.42)
    # ---- machoire inferieure (groupe articule a la charniere, puis tourne avec la tete)
    m.set_group("machoire")
    m.box(r, "machoire", -1.84, 1.6, -0.48, -0.6, 1.88, 0.38, "rock")
    m.box(r, "menton", -1.9, 1.52, -0.4, -1.42, 1.66, 0.3, "rock")
    m.box(r, "langue", -1.5, 1.88, -0.12, -0.84, 1.95, 0.1, "tongue")
    m.box(r, "langue_bout", -1.74, 1.88, -0.15, -1.5, 1.93, 0.07, "tongue")
    for i, (x, z) in enumerate(((-1.76, 0.2), (-1.76, -0.3), (-1.44, 0.21), (-1.44, -0.31), (-1.1, 0.21), (-1.1, -0.31))):
        m.box(r, "dent_%d" % i, x - 0.045, 1.88, z - 0.045, x + 0.045, 2.04, z + 0.045, "bone")
    m.set_group(None)
    # ---- mousse qui coule sur le cou et le corps, lianes libres devant le corps
    for b in bt:
        jb.moss_cap(m, r, m.uniq("mousse_corps"), b, rng, th=P * rng.choice((2, 3)), cover=1.0, over=P,
                    sides=("+z", "+x", "-z"), fr=0.6)
    for i, (x0, x1, y0, y1) in enumerate(((-0.6, -0.3, 1.5, 2.0), (0.0, 0.3, 1.1, 1.7))):
        zf = max(b.hi[2] for b in neck if b.lo[0] < (x0 + x1) / 2 < b.hi[0] and b.lo[1] < (y0 + y1) / 2 < b.hi[1])
        m.box(r, "coulee_mousse_%d" % i, x0, y0, zf - P, x1, y1, zf + P, "moss")
    for i, (x, L) in enumerate(((0.75, 0.95), (1.25, 0.7))):
        wb = m.bone("wave_%d" % i, pivot=(x, 2.0, 0.84 + i / 64.0))
        jb.vine_plane(m, wb, "cut_liane_libre_%d" % i, (x, 2.0, 0.84 + i / 64.0), L, "+z", w=0.42)
    jb.vine_plane(m, d, "cut_liane_corps", (1.62 + 0.1, 1.62, -0.4), 0.9, "+x", w=0.42)
    # ---- vegetation : fleurs rouges devant, plantes bleutees, fougeres, herbes
    for i, (x, y, z, h) in enumerate(((0.95, 0.0, 1.24, 0.78), (1.38, 0.0, 1.12, 0.68), (0.55, 0.5, 0.96, 0.52),
                                      (1.2, 0.84, 0.7, 0.46), (1.6, 0.0, 1.45, 0.48), (0.2, 0.25, 1.32, 0.42),
                                      (-0.35, 0.0, 1.68, 0.4))):
        jb.flower(m, d, "fleur_%d" % i, (x, y, z), h, rng, "red")
    jb.fern(m, d, "plante_bleue", (1.75, 0.02, 1.3), 6, 0.6, rng, kind="blue", pitch=(30, 55), w=0.36)
    jb.fern(m, d, "plante_bleue_2", (-1.0, 0.02, 1.7), 5, 0.5, rng, kind="blue", pitch=(30, 55), w=0.32)
    jb.fern(m, d, "fougere_g", (-2.2, 0.02, 0.9), 9, 1.25, rng, pitch=(46, 74), w=0.52, yaw0=-50, spread=230)
    jb.fern(m, d, "fougere_d", (1.95, 0.02, 0.5), 9, 1.15, rng, pitch=(46, 74), w=0.5, yaw0=60, spread=230)
    jb.fern(m, d, "fougere_dos", (1.4, 0.02, -1.25), 6, 0.9, rng, pitch=(40, 66), w=0.44, yaw0=180, spread=200)
    for i, (x, z, h) in enumerate(((-1.7, 1.7, 0.3), (0.3, 1.75, 0.3), (-2.2, 0.2, 0.32), (2.0, 1.1, 0.3),
                                   (1.9, -0.4, 0.34), (-1.4, 1.3, 0.22))):
        jb.tuft(m, d, "herbe_%d" % i, (x, 0.25 if (z < 1.52 and x < 0.72 and z > 1.12) else 0.0, z), h, rng)
    jb.rubble(m, r, "eclat", (-2.3, None, 1.45), (0.3, 0.16, 0.28), "rock_moss")
    jb.rubble(m, r, "eclat", (0.85, None, 1.72), (0.24, 0.12, 0.22), "rock")
    m.fx("fx_leaf_0", (0.6, 3.4, 0.0))
    m.collide((-2.02, 0.0, -1.06, 0.72, 0.25, 1.52))
    m.collide((-2.02, 0.25, -1.06, 0.72, 0.5, 1.12))
    m.collide((-2.02, 0.5, -1.06, 0.72, 0.75, 0.74))
    m.collide((0.72, 0.0, -1.04, 1.7, 0.84, 0.92))
    m.collide((-0.84, 0.84, -1.02, 1.62, 2.0, 0.6))
    m.collide((-1.9, 1.35, -0.75, 0.9, 3.28, 0.9))
    return m


SOURCES = ()


def main():
    m = build()
    eyes = [m.gpoint("tete", p) for p in ((-0.44, 2.68, 0.66), (-0.44, 2.68, -0.74))]
    src = tuple({"p": e, "r": 0.55, "k": 0.8, "c": (240, 220, 60)} for e in eyes)
    return jb.finish(m, light=2, required=REQUIRED, sources=src, yaw=-30, pitch=14)


if __name__ == "__main__":
    main()
