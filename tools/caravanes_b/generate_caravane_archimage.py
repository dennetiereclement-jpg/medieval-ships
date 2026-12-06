"""caravane_archimage (1.42.0, caravane 9) : Caravane de l'archimage.

Une roulotte de mage sur la structure commune massive (caravane_base_b), VIOLET et OR (plus d'or que l'arcanique) :
parois de planches violettes semees de RUNES dorees, toit de toile indigo a ETOILES et croissant d'or, arceaux,
chapiteaux, corniches et lambrequins dores, rideaux et coussins de velours violet, fenetres et interieur violets,
grandes BANNIERES au GRIMOIRE ouvert surmonte d'une etoile, CERCLES DE RUNES lumineux sur les flancs arriere. Sur le
toit : malle cerclee d'or portant une pile de livres (Furnish ; repli : bibliotheque vanilla), ETAGERE DE LIVRES a
corniche doree, GLOBE terrestre sur pied dore, casier a PARCHEMINS, malle portant des bougies violettes allumees
(vanilla), caisse portant une grappe d'amethyste (vanilla), couvertures violettes roulees, trois grappes de CRISTAUX
violets lumineux (os cristal_*, particules magie). Lanternes : six LANTERNES VIOLETTES du modele (verre violet
lumineux a resille doree, flamme, armature et chapeaux dores) aux potences de fer forge, lumiere violette.

    python3 tools/caravanes_b/generate_caravane_archimage.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402
import deco_b as dk  # noqa: E402

NAME = "caravane_archimage"
P = cl.P
V = cl.V
rgb, mix, shade = cl.rgb, cl.mix, cl.shade

PALETTE = dict(
    wood="4a3040", wood_l="6a4a5e", wood_d="2e1c28", wood_h="8a6a7c", wood_dd="1a0e16", wood_g="56404e",
    crate="5e4050", crate_l="80606e", crate_d="3a2632",
    pan="4a2472", pan_l="6a3c98", pan_d="2e144a", pan_dd="1a0a2c",
    can="34206a", can_l="4e368e", can_d="221448", can_dd="120a2a",
    cur="7a2a9e", cur_l="a24cc8", cur_d="4a1a64",
    ban="2e1454", ban_l="4a2a7c", ban_d="1c0c36", ban_dd="0c061a",
    emb="f2c24c", emb_l="ffe88c", emb_d="9a6a18",
    trim="e2b242", trim_l="fde282", trim_d="8c5c14", trim_h="fff6c4",
    win="c47aff", win_l="f2d8ff", win_d="6a2ab4",
    gl="f2d4ff", g="c27cff", gd="7432c2", gw="fff6ff",
    iron="3c3644", iron_l="605a6c", iron_d="201c26", iron_h="8c8698",
    crys="b070ff", crys_l="e6caff", crys_d="6a2aa8", crys_h="ffffff",
    leather="4e2c3e", leather_l="704660", leather_d="2c1622",
    globe="2c5c9c", globe_l="4a86c4", globe_d="1a3a6a", terre="5a8a3a", terre_l="c8b070",
)


# ---------------------------------------------------------------- peintres du theme
GLYPHS = [
    ("01110", "10001", "10101", "10001", "01110"),
    ("00100", "01110", "10101", "00100", "01010"),
    ("10001", "01010", "00100", "01010", "10001"),
    ("01010", "11111", "01010", "01010", "10001"),
    ("11100", "10100", "11111", "00101", "00111"),
]


def _glyph(p, x, y, g, c, ch=None):
    for j, row in enumerate(GLYPHS[g % len(GLYPHS)]):
        for i, b in enumerate(row):
            if b == "1" and 0 <= x + i < p.w and 0 <= y + j < p.h:
                p.put(x + i, y + j, c)
                if ch is not None and 0 <= y + j + 1 < p.h and 0 <= x + i + 1 < p.w:
                    p.put(x + i + 1, y + j + 1, ch)


def _star(p, cx, cy, r, c, core):
    for d in range(-r, r + 1):
        for (i, j) in ((cx + d, cy), (cx, cy + d)):
            if 0 <= i < p.w and 0 <= j < p.h:
                p.put(i, j, c if abs(d) > 0 else core)


def p_runes(p):
    """Planches peintes violettes, chaque planche semee de runes dorees ombrees et de petites etoiles."""
    cl._painted_boards(p, True, (6, 7), 0.02, False)
    rng = p.rng
    for j in range(3, p.h - 6, 13):
        off = rng.randrange(10)
        for i in range(off, p.w - 5, 16):
            _glyph(p, i, j, rng.randrange(5), V["trim"], V["pan_dd"])
    for _ in range(10):
        _star(p, rng.randrange(2, p.w - 2), rng.randrange(2, p.h - 2), 1, V["trim_d"], V["trim_l"])


def p_toit_etoiles(p):
    """Toile indigo en lés cousus, semee d'etoiles d'or a quatre branches et d'un croissant."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = i % 16
            c = mix(V["can"], V["can_l"], 0.35 * math.sin(k / 16 * math.pi) ** 2)
            if k == 0:
                c = V["can_dd"]
            elif k == 1:
                c = mix(V["can"], V["can_l"], 0.6)
            p.put(i, j, p.jit(c, 3))
    for _ in range(14):
        _star(p, rng.randrange(3, w - 3), rng.randrange(3, h - 3), rng.choice((1, 1, 2)), V["trim"], V["trim_h"])
    for _ in range(20):
        p.put(rng.randrange(w), rng.randrange(h), V["trim_l"])
    cx, cy, r = 40, 18, 6
    for j in range(cy - r - 1, cy + r + 2):
        for i in range(cx - r - 1, cx + r + 2):
            if math.hypot(i - cx, j - cy) <= r and math.hypot(i - cx - 3, j - cy + 1) > r - 1:
                p.put(i, j, V["trim_l"] if i < cx - 2 else V["trim"])


def p_cut_lambrequin_or(p):
    """Lambrequin : galon d'or en haut, festons de velours violet bordes d'or, glands dores (decoupe)."""
    w, h = p.w, p.h
    p.clear_all(V["cur_d"])
    for i in range(w):
        p.put(i, 0, V["trim_d"])
        p.put(i, 1, V["trim_l"] if i % 3 else V["trim"])
        p.put(i, 2, V["trim"])
        p.put(i, 3, V["trim_d"])
    for i in range(w):
        k = (i % 8) - 3.5
        depth = 4 + int(4.5 * math.sqrt(max(0.0, 1 - (k / 4.2) ** 2)))
        for j in range(4, depth):
            p.put(i, j, mix(V["cur"], V["cur_d"], (j - 4) / 6))
        p.put(i, depth, V["trim"])
        if i % 8 == 0:
            for j in range(4, h - 1):
                p.put(i, j, V["trim_d"] if j < h - 3 else V["trim_l"])
            p.put(i, h - 1, V["trim"])


def emblem_grimoire(p, cx, cy, s, small=False):
    """Grimoire ouvert d'or et de parchemin, lignes d'ecriture violettes ; grande etoile d'or au-dessus."""
    by = cy + (0.0 if small else 0.25 * s)
    for j in range(int(by - s - 2), int(by + s + 3)):
        for i in range(int(cx - s - 2), int(cx + s + 3)):
            if not p.alpha(i, j):
                continue
            dx, dy = (i + 0.5 - cx) / s, (j + 0.5 - by) / s
            ax = abs(dx)
            top, bot = -0.32 - 0.14 * ax, 0.4 - 0.1 * ax
            if ax <= 0.98 and top - 0.12 <= dy <= bot + 0.12:
                inner = ax <= 0.88 and top <= dy <= bot
                if not inner:
                    p.put(i, j, V["emb"] if (i + j) % 3 else V["emb_l"])
                elif ax < 0.07:
                    p.put(i, j, V["emb_d"])
                else:
                    c = V["paper"]
                    if not small and 0.18 < ax < 0.78 and int(dy * s) % 2 == 0 and top + 0.1 < dy < bot - 0.08:
                        c = V["ban_l"]
                    p.put(i, j, c)
    if small:
        return
    sy = cy - 0.62 * s
    for j in range(int(sy - 0.5 * s), int(sy + 0.5 * s) + 1):
        for i in range(int(cx - 0.5 * s), int(cx + 0.5 * s) + 1):
            if not p.alpha(i, j):
                continue
            dx, dy = abs(i + 0.5 - cx) / s, abs(j + 0.5 - sy) / s
            if dx * dy < 0.006 and dx < 0.45 and dy < 0.45 or dx + dy < 0.12:
                p.put(i, j, V["emb_l"] if dx + dy < 0.1 else V["emb"])


def p_livres(p):
    """Dos de livres serres sur une etagere : hauteurs et largeurs inegales, nervures dorees, planche du bas."""
    rng = p.rng
    w, h = p.w, p.h
    cols = [V["cur"], V["cur_d"], V["ban_l"], rgb("2a4a7a"), rgb("6a2a2a"), rgb("2a5a3a"), V["leather_l"]]
    p.clear_all(V["wood_dd"])
    for i in range(w):
        for j in range(h):
            p.put(i, j, V["wood_dd"])
        p.put(i, h - 1, V["wood_l"])
        p.put(i, h - 2, V["wood"])
        p.put(i, 0, V["wood"])
    i = 0
    while i < w:
        bw = rng.choice((2, 3, 3, 4))
        top = rng.randrange(1, 5)
        c = rng.choice(cols)
        for x in range(i, min(w, i + bw)):
            for j in range(top, h - 2):
                cc = shade(c, 1.15) if x == i else (shade(c, 0.8) if x == i + bw - 1 else c)
                if j in (top + 1, h - 4):
                    cc = V["trim"]
                p.put(x, j, cc)
        i += bw + (1 if rng.random() < 0.15 else 0)


def p_globe(p):
    """Globe terrestre : oceans bleus, continents verts et ocre, meridiens fins."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            u, v = i / w * 6.283, j / h * 3.1416
            n = math.sin(u * 2 + 1.3) * math.sin(v * 3) + 0.6 * math.sin(u * 3 + v * 2 + 0.7)
            c = V["globe"] if n < 0.35 else (V["terre"] if n < 0.9 else V["terre_l"])
            if n < 0.35:
                c = mix(c, V["globe_l"], 0.3 * math.sin(v) ** 2)
            if i % 8 == 0:
                c = mix(c, V["globe_d"], 0.5)
            p.put(i, j, p.jit(c, 3))


def p_glow_violette(p):
    """Vitre de la lanterne violette : flamme blanche et rose au coeur, halo violet, resille doree en losanges."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            d = math.hypot((i + 0.5 - w / 2) / (w * 0.32), (j + 0.5 - h * 0.6) / (h * 0.42))
            c = mix(V["gw"], V["gl"], min(1.0, d * 1.4))
            c = mix(c, V["g"], max(0.0, min(1.0, d * 1.2 - 0.35)))
            c = mix(c, V["gd"], max(0.0, min(1.0, d - 0.95)))
            if d > 0.55 and ((i + j) % 5 == 0 or (i - j) % 5 == 0):
                c = mix(c, V["trim"], 0.65)
            p.put(i, j, p.jit(c, 2))
    for i in range(w):
        p.put(i, 0, V["trim_d"])
        p.put(i, h - 1, V["trim_d"])


def p_glow_cercle(p):
    """Cercle de runes lumineux : fond violet nuit, deux anneaux, pentagramme, runes dorees, coeur blanc."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = V["ban_d"]
            if 0.8 < r <= 0.95:
                c = V["crys_l"]
            elif 0.66 < r <= 0.72:
                c = V["crys"]
            elif r > 0.95:
                c = V["trim_d"]
            p.put(i, j, c)
    pts = [(w / 2 + 0.62 * w / 2 * math.cos(-math.pi / 2 + k * 2 * math.pi / 5),
            h / 2 + 0.62 * h / 2 * math.sin(-math.pi / 2 + k * 2 * math.pi / 5)) for k in range(5)]
    for k in range(5):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 2) % 5]
        for t in range(24):
            f = t / 23
            p.put(int(x0 + (x1 - x0) * f), int(y0 + (y1 - y0) * f), V["crys_l"])
    for k in range(8):
        a = k * math.pi / 4 + 0.39
        p.put(int(w / 2 + 0.76 * w / 2 * math.cos(a)), int(h / 2 + 0.76 * h / 2 * math.sin(a)), V["trim_l"])
    p.put(w // 2, h // 2, V["gw"])
    p.put(w // 2 - 1, h // 2, V["gw"])


EXTRA = {
    "runes": (64, 64, p_runes), "toit_etoiles": (64, 64, p_toit_etoiles),
    "cut_lambrequin_or": (32, 12, p_cut_lambrequin_or), "livres": (32, 16, p_livres), "globe": (16, 16, p_globe),
    "glow_violette": (10, 14, p_glow_violette), "glow_cercle": (16, 16, p_glow_cercle), "block": (16, 16, cl.p_block),
}


# ---------------------------------------------------------------- chargement et decor
def _etagere(pl, it, o, base):
    """Etagere de livres couchee le long de z sur la pile : dos des livres sur les flancs, corniche doree."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    w, h = it["w"], it["h"]
    z0, z1 = it["z"]
    pl.box("etagere", x0 - w / 2, base, z0, x0 + w / 2, base + h, z1,
           {"all": "beam_h", "+x": "livres", "-x": "livres", "+y": "planks", "+z": "end", "-z": "end"})
    pl.box("etagere_corniche", x0 - w / 2 - 0.03, base + h - 0.025, z0 - 0.03, x0 + w / 2 + 0.03, base + h + 0.05,
           z1 + 0.03, "trim_s")
    pl.items.append((x0 - w / 2, x0 + w / 2, z0, z1, base + h))
    return base + h + 0.05


def _globe(pl, it, o, base):
    """Globe terrestre sur pied dore (pile centrale, non inclinee) : socle, tige, sphere, equateur et pivot dores."""
    x0 = pl.P[0]
    z0, z1 = it["z"]
    zc = (z0 + z1) / 2
    pl.box("globe_socle", x0 - 0.13, base, zc - 0.13, x0 + 0.13, base + 0.05, zc + 0.13, "trim_s")
    pl.box("globe_tige", x0 - 0.035, base + 0.04, zc - 0.035, x0 + 0.035, base + 0.2, zc + 0.035, "trim_s")
    m, b, nm = pl.m, pl.bone, pl.name
    cl.cylinder_y(m, b, nm + "_globe", (x0, base + 0.22, zc), 0.19, 0.3, "globe", end="globe")
    cl.cylinder_y(m, b, nm + "_globe_poles", (x0, base + 0.17, zc), 0.12, 0.4, "globe", end="globe")
    cl.cylinder_y(m, b, nm + "_globe_equateur", (x0, base + 0.35, zc), 0.225, 0.04, "trim_s", end="trim_s")
    pl.box("globe_pivot", x0 - 0.02, base + 0.5, zc - 0.02, x0 + 0.02, base + 0.63, zc + 0.02, "trim_s")
    pl.items.append((x0 - 0.225, x0 + 0.225, zc - 0.225, zc + 0.225, base + 0.63))
    return base + 0.63


def _parchemins(pl, it, o, base):
    """Casier bas portant trois rouleaux de parchemin couches en travers, bagues dorees (pile centrale)."""
    x0 = pl.P[0]
    z0, z1 = it["z"]
    pl.box("casier", x0 - 0.32, base, z0, x0 + 0.32, base + 0.14, z1, {"all": "beam_h", "+y": "planks"})
    m, b, nm = pl.m, pl.bone, pl.name
    yc = base + 0.17
    for k, zz in enumerate((z0 + 0.12, (z0 + z1) / 2, z1 - 0.12)):
        cl.cylinder_x(m, b, "%s_parchemin_%d" % (nm, k), (x0, yc, zz), 0.055, 0.56, "paper", end="paper")
        for s in (-1, 1):
            cl.cylinder_x(m, b, "%s_parchemin_%d_bague_%d" % (nm, k, s > 0), (x0 + s * 0.22, yc, zz), 0.07, 0.05,
                          "trim_s", end="trim_s", n=1)
    pl.items.append((x0 - 0.32, x0 + 0.32, z0, z1, yc + 0.07))
    return yc + 0.07


cb.ITEMS["etagere"] = _etagere
cb.ITEMS["globe"] = _globe
cb.ITEMS["parchemins"] = _parchemins

LUGGAGE = [
    dict(kind="malle", x=0.0, z=(-2.55, -1.95), w=0.95, h=0.46, lash=(-2.47,),
         top=[dict(kind="att", item="furnish:book_pile", fallback="minecraft:bookshelf", scale=0.4, zc=-2.2,
                   dx=0.1, h=0.5)]),
    dict(kind="etagere", x=0.0, z=(-1.82, -1.04), w=0.7, h=0.42),
    dict(kind="globe", x=0.0, z=(-0.9, -0.4)),
    dict(kind="parchemins", x=0.0, z=(-0.24, 0.3)),
    dict(kind="malle", x=0.0, z=(0.45, 1.0), w=0.85, h=0.38, lash=(0.53,),
         top=[dict(kind="att", item="minecraft:purple_candle", fallback=None, scale=0.5, zc=0.8, dx=0.12, h=0.4,
                   state={"candles": "3", "lit": "true"})]),
    dict(kind="caisse", x=0.0, z=(1.14, 1.6), w=0.5, h=0.3,
         top=[dict(kind="att", item="minecraft:amethyst_cluster", fallback=None, scale=0.42, zc=1.37, h=0.45)]),
    dict(kind="rouleau", x=0.88, z=(-1.95, -0.4), r=0.14, strap="trim_s"),
    dict(kind="rouleau", x=-0.88, z=(-1.95, -0.4), r=0.14, strap="trim_s"),
]


def lanterne_violette(m, parent, k, hook, w=0.3, hg=0.36, chain=0.16, metal="trim_s", **kw):
    """Lanterne violette du modele : armature, chapeaux et socle dores, verre violet lumineux a resille doree."""
    return cl.lantern(m, parent, k, hook, w=w, hg=hg, chain=chain, metal="trim_s", glass="glow_violette")


def rune_circles(m, S, cs, X):
    """Cercles de runes lumineux sur les panneaux arriere des flancs : plaque doree a disque lumineux, couronne
    doree, joyau de cristal."""
    XW, yf = S["XW"], S["YF"]
    zc = (S["ZRA"] + S["ZB"]) / 2
    for side in (1, -1):
        sn = cb.sn(side)
        key = "+x" if side > 0 else "-x"
        a0, a1 = cb.xs(side, XW - 0.03, XW + 0.1)
        m.box(cs, "glow_cercle_runes_%s" % sn, a0, yf + 0.5, zc - 0.29, a1, yf + 1.08, zc + 0.29,
              {"all": "trim_s", key: "glow_cercle"})
        c0, c1 = cb.xs(side, XW - 0.03, XW + 0.13)
        m.box(cs, "cercle_runes_%s_couronne" % sn, c0, yf + 1.04, zc - 0.33, c1, yf + 1.16, zc + 0.33, "trim_s")
        g0, g1 = cb.xs(side, XW + 0.11, XW + 0.155)
        m.box(cs, "glow_cercle_runes_%s_joyau" % sn, g0, yf + 1.07, zc - 0.05, g1, yf + 1.13, zc + 0.05,
              "glow_crystal")
        X["particles"].append({"pos": [round(side * (XW + 0.2), 3), round(yf + 0.79, 3), round(zc, 3)],
                               "kind": "magie", "rate": 1})


def build():
    S = cb.spec()
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_grimoire)
    o = dict(
        panel="runes", gable_mat="runes", frieze_mat="runes", capital_mat="trim_s",
        roof_mat={"all": "canvas_in", "+y": "toit_etoiles", "-y": "canvas_in"},
        rib_mat={"all": "trim_s"}, valance_mat="cut_lambrequin_or", luggage=LUGGAGE,
        lash_mat="trim_s", lug_band="trim_s", lug_lock="trim_s", bracket_mat="iron_s",
        lantern_fn=lanterne_violette, lantern_kw=dict(chain=0.34), banner_kw=dict(z_center=-0.95, width=0.8, length=1.2),
        wheel_kw=dict(cap_mat="trim_s"),
    )
    B = cb.build(m, S, o)
    cs = B["caisse"]
    X = {"particles": [], "anchors": {}}
    # lumiere violette des lanternes du modele : une bougie violette allumee (vanilla) posee au fond de chaque verre,
    # source du halo violet (les pieces sans objet sont ignorees par le jeu)
    for k, c in enumerate(B["lights"]):
        B["atts"].append(cb.attachment("lanterne_%d" % k, "minecraft:purple_candle", (c[0], c[1] - 0.12 + 0.25, c[2]),
                                       0.5, state={"candles": "1", "lit": "true"}, light="violette"))
    rune_circles(m, S, cs, X)
    # grappes de cristaux violets : une grande sur l'auvent avant, deux aux coins arriere du toit
    _b0, c0 = dk.crystal_cluster(m, cs, 0, (0.0, S["YC"] - 0.02, 1.9), s=1.0, n=5, seed=5, rock="trim_s")
    X["particles"].append({"pos": [round(c0[0], 3), round(c0[1] + 0.3, 3), round(c0[2], 3)], "kind": "magie",
                           "rate": 3})
    for k, side in ((1, 1), (2, -1)):
        x = side * 0.66
        _b, c = dk.crystal_cluster(m, cs, k, (x, cb.roof_y(S, 0.66) - 0.01, -2.32), s=0.7, n=3, seed=11 + k,
                                   rock="trim_s")
        X["particles"].append({"pos": [round(c[0], 3), round(c[1] + 0.15, 3), round(c[2], 3)], "kind": "magie",
                               "rate": 1})
    X["anchors"]["crystals"] = [0.0, S["YC"] + 0.5, 0.0]
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_magique", "archimage", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
