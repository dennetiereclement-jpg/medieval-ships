"""necro_sarcophage (1.36.0, groupe C) : sarcophage de pierre ouvert, energie et flammes (case 18 de necro.png).

Cuve de briques sur une plinthe, margelle de pierres taillees, fond sombre, nappe d'energie lumineuse et langues
de flammes qui depassent ; fumee et particules par les os fx. ~2.6 x 1.0 (flammes 1.75) x 1.35 blocs.
Os : pulse_0 (nappe), pulse_1 (flammes), fx_smoke_0, fx_rise_0, fx_rise_1 ; only_necrotique_runes (runes sur la
cuve), only_sang_coulures (sang qui deborde de la margelle), only_impie_lierre (mousse toxique, lianes),
only_spectral_givre (givre sur la margelle, stalactites). Lumiere cuite : la nappe eclaire l'interieur et la margelle.
    python3 tools/necro/generate_necro_sarcophage.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_c as nc  # noqa: E402

P = nc.P
NAME = "necro_sarcophage"
REQUIRED = ("pulse_0", "pulse_1", "fx_smoke_0", "fx_rise_0", "fx_rise_1", "only_necrotique_runes", "only_sang_coulures",
            "only_impie_lierre", "only_spectral_givre")
SOURCES = ({"box": ((-1.02, 0.34, -0.42), (1.02, 0.6, 0.42)), "r": 0.95, "k": 1.15},
           {"p": (0.0, 1.0, 0.0), "r": 1.0, "k": 0.55})


def flame(m, bone, name, x, z, h, w, rng):
    """Langue de flamme : 5 gradins qui s'amincissent en ondulant (coeur clair en bas, pointe saturee)."""
    y0 = 0.5
    ox = oz = 0.0
    n = 5
    for k in range(n):
        f0, f1 = k / n * 0.92, min(1.0, (k + 1) / n + 0.08)
        ww = max(2 * P, w * (1 - k * 0.19))
        dd = max(2 * P, w * 0.8 * (1 - k * 0.17))
        mat = "glow_fl_0" if k == 0 else ("glow_fl_1" if k < 3 else "glow_fl_2")
        m.box(bone, "glow_%s_%d" % (name, k), x + ox - ww / 2, y0 + h * f0, z + oz - dd / 2, x + ox + ww / 2, y0 + h * f1,
              z + oz + dd / 2, mat)
        ox += rng.choice((-1, -0.5, 0.5, 1)) * P
        oz += rng.choice((-0.5, 0, 0.5)) * P


def build():
    m = nc.Model(NAME)
    r = m.root
    nappe, flam = m.bone("pulse_0"), m.bone("pulse_1")
    m.box(r, "plinthe", -1.3, 0.0, -0.66, 1.3, 0.14, 0.66, "dark")
    rng = random.Random(18)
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
        m.box(r, "marg_av_%d" % i, x0, 0.8, 0.38, x1, 0.94 + (P if i % 2 else 0), 0.68, "block_sombre")
        x0b, x1b = (-1.3, -0.4, 0.3, 0.9, 1.3)[i], (-1.3, -0.4, 0.3, 0.9, 1.3)[i + 1]
        m.box(r, "marg_ar_%d" % i, x0b, 0.8, -0.68, x1b, 0.94 + (0 if i % 2 else P), -0.38, "block_sombre")
    m.box(r, "marg_g", -1.3, 0.8, -0.38, -0.98, 0.95, 0.38, "block_sombre")
    m.box(r, "marg_d", 0.98, 0.8, -0.38, 1.3, 0.95, 0.38, "block_sombre")
    # flammes : langues ondulantes
    for i, (x, z, h, w) in enumerate(((-0.62, 0.05, 0.46, 0.15), (-0.2, -0.14, 0.66, 0.17), (0.06, 0.12, 0.92, 0.19),
                                      (0.4, -0.08, 0.6, 0.15), (0.76, 0.12, 0.4, 0.13), (-0.84, -0.18, 0.32, 0.13),
                                      (-0.4, 0.2, 0.38, 0.13), (0.62, -0.22, 0.34, 0.12), (0.24, 0.24, 0.44, 0.13),
                                      (-0.06, -0.26, 0.4, 0.12))):
        flame(m, flam, "flamme_%d" % i, x, z, h, w, rng)
    # mousse sur la margelle (os detail)
    for i, (x, z, w) in enumerate(((-1.18, 0.5, 0.2), (0.7, -0.56, 0.3), (1.12, 0.1, 0.16))):
        m.box(m.detail, "mousse_%d" % i, x - w / 2, 0.94, z - 0.08, x + w / 2, 0.98 + P, z + 0.08, "moss")
    # details propres a chaque variante
    walls = {b.name: b for b in m.boxes}
    on = m.bone("only_necrotique_runes")
    for i, fr in enumerate((0.12, 0.31, 0.5, 0.69, 0.88)):
        nc.rune(m, on, "rune_%d" % i, walls["paroi_av"], "+z", fr, y=0.46)
    os_ = m.bone("only_sang_coulures")
    for i, (nm, fr, L) in enumerate((("marg_av_0", 0.4, 0.3), ("marg_av_1", 0.7, 0.5), ("marg_av_2", 0.3, 0.42),
                                     ("marg_av_3", 0.6, 0.62), ("marg_g", 0.5, 0.36), ("marg_d", 0.3, 0.5))):
        b = walls[nm]
        nc.streak(m, os_, "sang_%d" % i, b, "+z" if nm.startswith("marg_av") else ("-x" if nm == "marg_g" else "+x"),
                  fr, L + 0.14, w=2 * P, drop=0.08 if i % 2 else 0)
    oi = m.bone("only_impie_lierre")
    for i, nm in enumerate(("marg_av_0", "marg_av_2", "marg_ar_1", "marg_d", "marg_g")):
        nc.crust(m, oi, "mousse_%d" % i, walls[nm], "moss", th=P, cover=0.75, rng=rng)
    for i, (x, L) in enumerate(((-1.1, 0.5), (-0.3, 0.36), (0.5, 0.6), (1.0, 0.42))):
        nc.vine(m, "liane_%d" % i, (x, 0.9, 0.68 + 0.5 * P), L, "z", 1, bone=oi)
    og = m.bone("only_spectral_givre")
    for nm in ("marg_av_0", "marg_av_1", "marg_av_2", "marg_av_3", "marg_ar_0", "marg_ar_1", "marg_ar_2", "marg_ar_3",
               "marg_g", "marg_d"):
        nc.crust(m, og, "givre_" + nm, walls[nm], "frost", th=P, cover=0.9, rng=rng)
    for i, x in enumerate((-1.0, -0.4, 0.3, 0.9)):
        nc.icicle(m, og, "stalactite_%d" % i, (x, 0.8, 0.66), 0.16 + 0.06 * (i % 2))
    m.fx("fx_smoke_0", (0.0, 1.05, 0.0))
    m.fx("fx_rise_0", (-0.5, 0.7, 0.0))
    m.fx("fx_rise_1", (0.5, 0.7, 0.0))
    m.collide((-1.3, 0.0, -0.68, 1.3, 0.95, 0.68))
    return m


def main():
    return nc.finish(build(), light=12, required=REQUIRED, sources=SOURCES, yaw=-34, pitch=26)


if __name__ == "__main__":
    main()
