"""necro_sarcophage (1.36.0, groupe C) : sarcophage de pierre ouvert, energie et flammes (case 18 de necro.png).

Cuve de briques sur une plinthe, margelle de pierres taillees, fond sombre, nappe d'energie lumineuse et langues
de flammes qui depassent ; fumee et particules par les os fx. ~2.6 x 1.0 (flammes 1.75) x 1.35 blocs.
Os : pulse_0 (nappe), pulse_1 (flammes), fx_smoke_0, fx_rise_0, fx_rise_1.
    python3 tools/necro/generate_necro_sarcophage.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_sarcophage"
REQUIRED = ("pulse_0", "pulse_1", "fx_smoke_0", "fx_rise_0", "fx_rise_1")


def build():
    m = nc.Model(NAME)
    r = m.root
    nappe, flam = m.bone("pulse_0"), m.bone("pulse_1")
    m.box(r, "plinthe", -1.3, 0.0, -0.66, 1.3, 0.14, 0.66, "dark")
    m.box(r, "paroi_av", -1.22, 0.14, 0.42, 1.22, 0.8, 0.6, "bricks")
    m.box(r, "paroi_ar", -1.22, 0.14, -0.6, 1.22, 0.8, -0.42, "bricks")
    m.box(r, "paroi_g", -1.22, 0.14, -0.42, -1.02, 0.8, 0.42, "bricks")
    m.box(r, "paroi_d", 1.02, 0.14, -0.42, 1.22, 0.8, 0.42, "bricks")
    m.box(r, "fond", -1.02, 0.14, -0.42, 1.02, 0.34, 0.42, "dark")
    m.box(nappe, "glow_nappe", -1.02, 0.34, -0.42, 1.02, 0.6, 0.42, "glow_liquid")
    # margelle : pierres taillees de longueurs inegales
    xs = (-1.3, -0.62, 0.04, 0.6, 1.3)
    for i in range(4):
        x0, x1 = xs[i], xs[i + 1]
        m.box(r, "marg_av_%d" % i, x0, 0.8, 0.38, x1, 0.94 + (P if i % 2 else 0), 0.68, "block")
        x0b, x1b = (-1.3, -0.4, 0.3, 0.9, 1.3)[i], (-1.3, -0.4, 0.3, 0.9, 1.3)[i + 1]
        m.box(r, "marg_ar_%d" % i, x0b, 0.8, -0.68, x1b, 0.94 + (0 if i % 2 else P), -0.38, "block")
    m.box(r, "marg_g", -1.3, 0.8, -0.38, -0.98, 0.95, 0.38, "block")
    m.box(r, "marg_d", 0.98, 0.8, -0.38, 1.3, 0.95, 0.38, "block")
    # flammes : colonnes en gradins (glow_flame etire = bas clair, pointe saturee)
    flames = ((-0.62, 0.05, 0.42, 0.16), (-0.2, -0.14, 0.62, 0.18), (0.06, 0.12, 0.9, 0.2), (0.4, -0.08, 0.56, 0.16),
              (0.76, 0.12, 0.36, 0.14), (-0.84, -0.18, 0.3, 0.14), (-0.4, 0.2, 0.34, 0.14), (0.62, -0.22, 0.3, 0.12),
              (0.22, 0.24, 0.4, 0.14), (-0.06, -0.26, 0.36, 0.12))
    for i, (x, z, h, w) in enumerate(flames):
        y0 = 0.5
        m.box(flam, "glow_flamme_%d_a" % i, x - w / 2, y0, z - w / 2 + P / 2, x + w / 2, y0 + h * 0.55, z + w / 2 - P / 2, "glow_flame")
        w2 = w * 0.6
        m.box(flam, "glow_flamme_%d_b" % i, x - w2 / 2 + P / 2, y0 + h * 0.4, z - w2 / 2, x + w2 / 2 + P / 2, y0 + h * 0.85, z + w2 / 2,
              "glow_flame")
        w3 = max(2 * P, w * 0.28)
        m.box(flam, "glow_flamme_%d_c" % i, x - w3 / 2 - P / 2, y0 + h * 0.75, z - w3 / 2 + P / 4, x + w3 / 2 - P / 2, y0 + h,
              z + w3 / 2 + P / 4, "glow_flame")
    # mousse sur la margelle (os detail)
    for i, (x, z, w) in enumerate(((-1.18, 0.5, 0.2), (0.7, -0.56, 0.3), (1.12, 0.1, 0.16))):
        m.box(m.detail, "mousse_%d" % i, x - w / 2, 0.94, z - 0.08, x + w / 2, 0.98 + P, z + 0.08, "moss")
    m.fx("fx_smoke_0", (0.0, 1.05, 0.0))
    m.fx("fx_rise_0", (-0.5, 0.7, 0.0))
    m.fx("fx_rise_1", (0.5, 0.7, 0.0))
    m.collide((-1.3, 0.0, -0.68, 1.3, 0.95, 0.68))
    return m


def main():
    return nc.finish(build(), light=12, required=REQUIRED, yaw=-34, pitch=26)


if __name__ == "__main__":
    main()
