"""caravane_ruines (1.42.0, caravane 7) : Caravane des ruines.

Une caravane sortie d'une jungle oubliee, sur la structure commune massive (caravane_base_b) : parois et frontons
de PIERRE SCULPTEE (blocs a glyphes en spirale, joints moussus), poteaux et chapiteaux de pierre, panneaux de pierre
a filets turquoise, toit de FEUILLES tressees a arceaux de pierre moussus, LIANES fleuries pendant de l'avant-toit
(tissu_*), grands MASQUES DE PIERRE a coiffe moussue et joyau turquoise sur les flancs, medaillons a visage sur les
frontons, GRAPPES DE CRISTAUX TURQUOISE sur le toit (os cristal_0..2, particules turquoise), fenetres et interieur
eclaires de turquoise (1.44 : plus de banniere). Bagages arrimes sur le toit : ballot de
toile surmonte d'une amphore de Furnish (repli : pot decore vanilla), tete d'idole, panier moussu, sacs, nattes roulees,
jarre de terre cuite. Lanternes : six LANTERNES D'AME vanilla (pieces rapportees, lumiere ame) aux potences de fer
forge ; baies lumineuses vanilla pendues sous l'auvent ; lucioles le long des avant-toits.

    python3 tools/caravanes_b/generate_caravane_ruines.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402
import deco_b as dk  # noqa: E402

NAME = "caravane_ruines"
P = cl.P
V = cl.V
rgb, mix, shade = cl.rgb, cl.mix, cl.shade

PALETTE = dict(
    wood="5a4a32", wood_l="7c6a48", wood_d="3a2e1e", wood_h="94845a", wood_dd="211a10", wood_g="56583e",
    crate="7a6038", crate_l="a08450", crate_d="4a381e",
    pan="7a7a6a", pan_l="9c9c88", pan_d="56564a", pan_dd="34342c",
    stone="7e7c6c", stone_l="a2a08c", stone_d="545244", mortar="3a3a2c",
    trim="3aa894", trim_l="76dcc6", trim_d="1a6458", trim_h="b8f6e8",
    iron="4c4a3c", iron_l="76735e", iron_d="28271e", iron_h="a09c84",
    cur="a8582a", cur_l="d07c3c", cur_d="6a3416",
    ban="2a4a30", ban_l="3e6646", ban_d="1a321e", ban_dd="0c1a10",
    emb="4ae0c8", emb_l="b0fff0", emb_d="1a8a7c",
    win="56e2cc", win_l="c8fff4", win_d="168a7c",
    gl="90fff0", g="2ad4c0", gd="0e8a80", gw="e8fffb",
    can="4e6e34", can_l="6e9244", can_d="304a1e", can_dd="1a2c10",
    crys="2ad8c8", crys_l="a8fff4", crys_d="0a7a72", crys_h="ffffff",
    moss="5a7a2a", moss_l="84a63c", moss_d="324618", moss_h="aac850",
    leather="5a3a22", leather_l="7a5434", leather_d="321e10",
    copper="a8683a", copper_l="d08e58", copper_d="623618",
)


# ---------------------------------------------------------------- peintres du theme
def p_pierre_glyphes(p):
    """Blocs de pierre sculptee : assises de 16 px, blocs decales, glyphe en spirale creuse dans chaque bloc,
    incrustations turquoise, mousse dans les joints du bas."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            row = j // 16
            off = 11 if row % 2 else 0
            bi = (i + off) // 22
            tone = shade(V["stone"], 1.0 + 0.06 * (((bi * 7 + row * 3) % 5) - 2) / 2)
            c = mix(tone, V["stone_l"], 0.18 * math.sin(i * 0.4 + j * 0.3) ** 2)
            if j % 16 == 15 or (i + off) % 22 == 21:
                c = V["mortar"]
            elif j % 16 == 0 or (i + off) % 22 == 0:
                c = mix(tone, V["stone_l"], 0.45)
            p.put(i, j, p.jit(c, 4))
    for row in range(h // 16):
        off = 11 if row % 2 else 0
        for bi in range(-1, w // 22 + 2):
            cx = bi * 22 - off + 10.5
            cy = row * 16 + 7.5
            for t in range(28):
                a = t * 0.5
                r = 0.9 + t * 0.19
                x, y = int(cx + math.cos(a) * r), int(cy + math.sin(a) * r * 0.85)
                if 0 <= x < w and 0 <= y < h and (x + off) % 22 not in (0, 21) and y % 16 not in (0, 15):
                    p.put(x, y, V["stone_d"])
                    if 0 <= y - 1 < h:
                        p.put(x, y - 1, mix(V["stone_l"], V["stone"], 0.3))
            if (bi + row) % 3 == 0:
                x, y = int(cx), int(cy)
                if 0 <= x < w - 1 and 0 <= y < h:
                    p.put(x, y, V["trim_l"])
                    p.put(x + 1, y, V["trim"])
    for _ in range(26):
        i = rng.randrange(w)
        j = (rng.randrange(h // 16)) * 16 + 15
        for d in range(rng.randint(2, 6)):
            x = (i + d) % w
            p.put(x, j, rng.choice((V["moss"], V["moss_l"], V["moss_d"])))
            if rng.random() < 0.5:
                p.put(x, max(0, j - 1), V["moss"])


def _face(p, ox, oy, w, h, stone=True):
    """Visage de pierre stylise dans le rectangle (ox, oy, w, h) : coiffe a bandeau turquoise, sourcils, yeux en
    fente, nez, bouche ouverte, oreilles a disques."""
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            c = mix(V["stone_l"], V["stone_d"], 0.25 + 0.5 * abs(x - 0.5))
            if y < 0.22:                                                   # coiffe
                c = V["stone_d"] if (i % 3 == 0) else mix(V["stone"], V["stone_l"], 0.3)
                if 0.12 < y < 0.2:
                    c = V["trim"] if (i % 4) else V["trim_l"]
            elif 0.3 < y < 0.36 and (0.14 < x < 0.44 or 0.56 < x < 0.86):  # sourcils
                c = V["stone_d"]
            elif 0.38 < y < 0.46 and (0.18 < x < 0.42 or 0.58 < x < 0.82):  # yeux
                c = V["mortar"]
                if abs(x - 0.3) < 0.04 or abs(x - 0.7) < 0.04:
                    c = V["trim_l"]
            elif 0.42 < y < 0.66 and 0.44 < x < 0.56:                        # nez
                c = V["stone_l"] if x < 0.5 else V["stone_d"]
            elif 0.72 < y < 0.84 and 0.28 < x < 0.72:                        # bouche
                c = V["mortar"] if 0.74 < y < 0.82 else V["stone_d"]
                if 0.74 < y < 0.78 and (i % 2 == 0) and 0.32 < x < 0.68:
                    c = V["stone_l"]
            elif 0.4 < y < 0.62 and (x < 0.1 or x > 0.9):                   # oreilles
                c = V["trim_d"] if abs(y - 0.51) < 0.06 else V["stone_d"]
            p.put(ox + i, oy + j, p.jit(c, 3))


def p_visage(p):
    _face(p, 0, 0, p.w, p.h)


def p_cut_medallion(p):
    """Medaillon du fronton : disque de pierre portant un visage, anneau turquoise (decoupe ronde)."""
    w, h = p.w, p.h
    p.clear_all(V["stone_d"])
    _face(p, 2, 2, w - 4, h - 4)
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            if r > 1.0:
                p.clear(i, j, V["stone_d"])
            elif r > 0.8:
                p.put(i, j, V["trim"] if (i + j) % 3 else V["trim_l"])
            elif r > 0.72:
                p.put(i, j, V["stone_d"])


def p_cut_liane(p):
    """Lianes et feuilles pendant de l'avant-toit : tiges de longueurs inegales, feuilles en losange, fleurs
    turquoise (decoupe)."""
    import random
    rng = random.Random(4242)
    w, h = p.w, p.h
    p.clear_all(V["moss_d"])
    for i in range(w):
        p.put(i, 0, V["wood_d"])
        p.put(i, 1, V["moss_d"] if i % 3 else V["moss"])
    for i in range(1, w, 3):
        L = rng.randint(h // 2, h - 1)
        for j in range(2, L):
            p.put(i, j, V["moss_d"] if j % 3 else V["moss"])
            if j % 3 == 1:
                p.put(i - 1 if i else i, j, V["moss_l"])
                if i + 1 < w:
                    p.put(i + 1, j, V["moss"])
        if rng.random() < 0.35:
            p.put(i, L - 1, V["trim_l"])


def p_toit_feuilles(p):
    """Toit de grandes feuilles tressees : rangees de feuilles qui se chevauchent, nervures, mousse."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            jj = j % 8
            k = (i + (4 if (j // 8) % 2 else 0)) % 8
            t = abs(k - 3.5) / 4.0
            c = mix(V["can_l"], V["can"], jj / 8.0)
            if jj > 6 - 3 * t:
                c = V["can_d"]
            if k == 0:
                c = mix(c, V["can_dd"], 0.5)
            if k == 4 and jj < 6:
                c = mix(c, V["moss_h"], 0.35)
            p.put(i, j, p.jit(c, 4))
    for _ in range(18):
        i, j = rng.randrange(w), rng.randrange(h)
        for d in range(rng.randint(2, 5)):
            p.put((i + d) % w, j, rng.choice((V["moss"], V["moss_d"], V["wood_g"])))


def p_terre(p):
    """Terre cuite de jarre : ocre rouge, frise sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["cur_l"], V["cur_d"], j / max(1, h - 1) * 0.6)
            if h // 3 <= j <= h // 3 + 1:
                c = V["wood_dd"] if (i % 2) else V["trim_d"]
            p.put(i, j, p.jit(c, 4))


def emblem_soleil(p, cx, cy, s, small=False):
    """Soleil-visage turquoise : disque, rayons en triangles, yeux et bouche sombres."""
    for j in range(int(cy - s - 2), int(cy + s + 3)):
        for i in range(int(cx - s - 2), int(cx + s + 3)):
            if not p.alpha(i, j):
                continue
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            ray = s * (0.62 + 0.38 * max(0.0, math.cos(a * 6)))
            if r <= s * 0.55:
                c = V["emb"] if r < s * 0.45 else V["emb_d"]
                p.put(i, j, c)
            elif r <= ray:
                p.put(i, j, V["emb_l"] if math.cos(a * 6) > 0.8 else V["emb"])
    if small:
        return
    for ex in (-0.2, 0.2):
        p.put(int(cx + ex * s), int(cy - 0.12 * s), V["ban_dd"])
    for dx in range(-int(s * 0.2), int(s * 0.2) + 1):
        p.put(int(cx + dx), int(cy + 0.22 * s), V["ban_dd"])


EXTRA = {
    "pierre_glyphes": (64, 64, p_pierre_glyphes), "pierre": (64, 64, cl.p_stone), "block": (16, 16, cl.p_block),
    "visage": (16, 16, p_visage), "cut_medallion": (16, 16, p_cut_medallion), "cut_liane": (32, 12, p_cut_liane),
    "toit_feuilles": (64, 64, p_toit_feuilles), "terre": (8, 8, p_terre), "moss": (64, 64, cl.p_moss),
}


# ---------------------------------------------------------------- chargement et decor
def _idole(pl, it, o, base):
    """Tete d'idole de pierre posee sur la pile : bloc a visage (vers l'avant), coiffe moussue, joyau turquoise."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    w, h = it["w"], it["h"]
    z0, z1 = it["z"]
    pl.box("idole", x0 - w / 2, base, z0, x0 + w / 2, base + h, z1, {"all": "pierre", "+z": "visage"})
    pl.box("idole_coiffe", x0 - w / 2 - 0.04, base + h - 0.025, z0 - 0.04, x0 + w / 2 + 0.04, base + h + 0.08,
           z1 + 0.04, {"all": "pierre", "+y": "moss"})
    pl.box("glow_idole_joyau", x0 - 0.035, base + h, z1 + 0.025, x0 + 0.035, base + h + 0.06, z1 + 0.065,
           "glow_crystal")
    pl.items.append((x0 - w / 2, x0 + w / 2, z0, z1, base + h))
    return base + h + 0.08


cb.ITEMS["idole"] = _idole

LUGGAGE = [
    dict(kind="ballot", x=0.0, z=(-1.9, -1.2), w=0.9, h=0.44, lash=(-1.33,),
         top=[dict(kind="att", item="furnish:amphora", fallback="minecraft:decorated_pot", scale=0.4, zc=-1.68,
                   dx=0.18)]),
    dict(kind="sac", x=0.3, z=(-0.86, -0.5), w=0.36, h=0.32),
    dict(kind="sac", x=-0.3, z=(-0.84, -0.52), w=0.34, h=0.3),
    dict(kind="idole", x=0.3, z=(0.42, 0.8), w=0.38, h=0.4),
    dict(kind="caisse", x=-0.32, z=(0.4, 0.88), w=0.46, h=0.34, mat="crate_side", top_mat="moss", lash=(0.64,)),
    dict(kind="rouleau", x=0.88, z=(-2.05, -0.5), r=0.14, strap="rope_h"),
    dict(kind="rouleau", x=-0.88, z=(-2.05, -0.5), r=0.14, strap="rope_h"),
]


def masks(m, S, cs):
    """Grands masques de pierre sur les panneaux arriere des flancs : visage, coiffe moussue, joyau turquoise."""
    XW, yf = S["XW"], S["YF"]
    zc = (S["ZRA"] + S["ZB"]) / 2
    for side in (1, -1):
        sn = cb.sn(side)
        key = "+x" if side > 0 else "-x"
        a0, a1 = cb.xs(side, XW - 0.03, XW + 0.1)
        m.box(cs, "masque_%s" % sn, a0, yf + 0.5, zc - 0.24, a1, yf + 1.08, zc + 0.24, {"all": "pierre", key: "visage"})
        c0, c1 = cb.xs(side, XW - 0.03, XW + 0.13)
        m.box(cs, "masque_%s_coiffe" % sn, c0, yf + 1.04, zc - 0.29, c1, yf + 1.16, zc + 0.29,
              {"all": "pierre", "+y": "moss"})
        g0, g1 = cb.xs(side, XW + 0.11, XW + 0.155)
        m.box(cs, "glow_masque_%s_joyau" % sn, g0, yf + 1.07, zc - 0.05, g1, yf + 1.13, zc + 0.05, "glow_crystal")


# ---------------------------------------------------------------- 1.43 : interieur de crypte et porte arriere
def p_terre_verte(p):
    """Jarre vernissee : glacure vert-turquoise coulee sur la terre cuite, frise sombre."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = mix(V["trim"], V["moss_d"], 0.35 + 0.4 * j / max(1, h - 1))
            if j > h * 0.7 and (i * 5 + j * 3) % 7 < 3:
                c = mix(V["cur_d"], V["cur"], 0.5)
            if h // 3 <= j <= h // 3 + 1:
                c = V["mortar"] if (i % 2) else V["trim_l"]
            p.put(i, j, p.jit(c, 4))


def p_cut_toile(p):
    """Toile d'araignee d'angle (decoupe) : fils rayonnants depuis le haut, spirale affaissee, quelques fils casses ;
    le bord haut et les cotes s'accrochent au plafond et aux parois."""
    import random
    rng = random.Random(77)
    w, h = p.w, p.h
    silk = (226, 230, 222)
    silk_d = (172, 178, 170)
    p.clear_all(silk_d)
    cx, cy = (w - 1) / 2.0, h * 0.22
    ends = [(0, 0), (w * 0.3, 0), (w * 0.7, 0), (w - 1, 0), (w - 1, h * 0.35), (w - 1, h * 0.62),
            (w * 0.74, h * 0.86), (w * 0.5, h - 1), (w * 0.26, h * 0.86), (0, h * 0.62), (0, h * 0.35)]

    def line(x0, y0, x1, y1, c, gap=0.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 1
        for t in range(n + 1):
            if gap and rng.random() < gap:
                continue
            x = int(round(x0 + (x1 - x0) * t / n))
            y = int(round(y0 + (y1 - y0) * t / n))
            if 0 <= x < w and 0 <= y < h:
                p.put(x, y, c)

    for ex, ey in ends:
        line(cx, cy, ex, ey, silk)
    for k in range(1, 6):
        f = k / 6.0
        pts = []
        for ex, ey in ends:
            pts.append((cx + (ex - cx) * f, cy + (ey - cy) * f + 1.2 * math.sin(f * math.pi)))
        for a, b in zip(pts, pts[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.9 * f
            line(a[0], a[1], mx, my, silk_d if k % 2 else silk, gap=0.08)
            line(mx, my, b[0], b[1], silk_d if k % 2 else silk, gap=0.08)
    for _ in range(3):
        x, y = rng.randrange(w), rng.randrange(h // 2, h)
        line(x, y, x + rng.randint(-2, 2), min(h - 1, y + rng.randint(2, 5)), silk_d)


EXTRA["lambris"] = (64, 64, cl.p_lambris_f(low="stone", up="pan", rail="trim", up_kind="pierre"))
EXTRA["tapis"] = (16, 64, cl.p_tapis_f(field="ban", border="trim", motif="crys", fringe="moss"))
EXTRA["porte_ar"] = (12, 20, cl.p_porte_ar_f(plank="wood", brace="iron", frame="iron"))
EXTRA["terre_verte"] = (8, 8, p_terre_verte)
EXTRA["cut_toile"] = (32, 32, p_cut_toile)


def urne(m, bone, name, base, r, h, mat="terre"):
    """Urne de terre cuite (os bone) posee en base : panse, epaule, col et levre, prismes octogonaux empiles (chaque
    piece commence au sommet de la precedente : sa face du bas est cachee, aucun flanc coplanaire)."""
    x, y, z = base
    hb, he = h * 0.62, h * 0.2
    cl.cylinder_y(m, bone, name, (x, y, z), r, hb, mat, end=mat)
    cl.cylinder_y(m, bone, name + "_epaule", (x, y + hb, z), r * 0.74, he, mat, end=mat)
    rc = max(0.025, r * 0.4)
    yl = max(y + h * 0.9, y + hb + he + 0.035)
    cl.cylinder_y(m, bone, name + "_col", (x, y + hb + he, z), rc, yl - (y + hb + he), mat, end=mat, n=1)
    lr = rc * 0.92 + 0.022
    m.box(bone, name + "_levre", x - lr, yl, z - lr, x + lr, max(y + h, yl + 0.035), z + lr, mat)


def toile(m, bone, name, a, b, ytop, length):
    """Toile d'araignee tendue dans un angle : plan decoupe vertical de a a b (x, z), bord haut a ytop."""
    (xa, za), (xb, zb) = a, b
    dx, dz = xb - xa, zb - za
    L = math.hypot(dx, dz)
    n = (dz / L, 0.0, -dx / L)
    cl.hang(m, bone, name, ((xa + xb) / 2, ytop, (za + zb) / 2), L, length, n, "cut_toile")


def porte_deco(m, pb, d):
    """Decor de la porte arriere (os porte) : masque de pierre a coiffe moussue et joyau turquoise au milieu du
    vantail."""
    zo = d["zo"]
    x = (d["x0"] + d["x1"]) / 2 + 0.02
    m.box(pb, "porte_masque", x - 0.13, 1.95, zo - 0.035, x + 0.13, 2.25, zo + 0.012, {"all": "pierre", "-z": "visage"})
    m.box(pb, "porte_masque_coiffe", x - 0.155, 2.22, zo - 0.06, x + 0.155, 2.3, zo + 0.012,
          {"all": "pierre", "+y": "moss"})
    m.box(pb, "glow_porte_masque_joyau", x - 0.03, 2.24, zo - 0.085, x + 0.03, 2.28, zo - 0.04, "glow_crystal")


def interieur(m, S, cs, B):
    """Crypte roulante : sarcophage de pierre sculptee a lanterne d'ame et cranes, niche murale a urnes et cranes
    (flanc gauche) ; jarres de terre cuite, amphore, masque de pierre et console a cranes et chandelles (flanc droit) ;
    grande amphore dans l'angle arriere ; toiles d'araignee dans les angles du plafond ; crane et chandelles sur les
    etageres avant. La lanterne du plafond est une lanterne d'ame (lantern_att du theme)."""
    YF = S["YF"]
    atts = B["atts"]
    # --- flanc gauche : sarcophage
    z0, z1 = -1.76, -0.74
    m.box(cs, "sarcophage", 0.58, YF - 0.02, z0, 0.94, 1.84, z1, {"all": "pierre", "-x": "pierre_glyphes"})
    m.box(cs, "sarcophage_socle", 0.555, YF - 0.02, z0 - 0.03, 0.92, 1.48, z1 + 0.03, "pierre")
    m.box(cs, "sarcophage_couvercle", 0.56, 1.84, z0 - 0.03, 0.96, 1.9, z1 + 0.03, {"all": "pierre", "+y": "moss"})
    m.box(cs, "sarcophage_gisant", 0.63, 1.88, z0 + 0.1, 0.89, 1.95, z1 - 0.1,
          {"all": "pierre", "+y": "pierre_glyphes"})
    m.box(cs, "sarcophage_visage", 0.68, 1.88, z1 - 0.32, 0.84, 2.0, z1 - 0.14, {"all": "pierre", "+y": "visage"})
    for j, zz in enumerate((-1.5, -1.0)):
        m.box(cs, "glow_sarcophage_joyau_%d" % j, 0.555, 1.66, zz - 0.03, 0.59, 1.72, zz + 0.03, "glow_crystal")
    atts.append(cb.attachment("caisse", "minecraft:soul_lantern", (0.76, 1.95 + 0.5 * 0.42, z0 + 0.25), 0.42,
                              "minecraft:lantern", light="ame"))
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (0.76, 1.95 + 0.5 * 0.36, -1.3), 0.36,
                              rot=(0.0, 90.0, 0.0)))
    # niche murale de pierre : cranes en bas, urnes en haut
    nz0, nz1 = -1.74, -0.76
    m.box(cs, "niche_fond", 0.92, 2.08, nz0 + 0.03, 0.96, 2.9, nz1 - 0.03, "pierre_glyphes")
    for j, zz in enumerate((nz0, nz1 - 0.05)):
        m.box(cs, "niche_pilier_%d" % j, 0.7, 2.06, zz, 0.94, 2.92, zz + 0.05, "pierre")
    for i, yy in enumerate((2.08, 2.47, 2.86)):
        m.box(cs, "niche_tablette_%d" % i, 0.68, yy, nz0 - 0.02, 0.9, yy + 0.04, nz1 + 0.02,
              {"all": "pierre", "+y": "pierre" if i < 2 else "moss"})
    for k, zz in enumerate((-1.5, -1.0)):
        atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (0.8, 2.12 + 0.5 * 0.4, zz), 0.4,
                                  rot=(0.0, 90.0, 0.0)))
    atts.append(cb.attachment("caisse", "minecraft:cyan_candle", (0.8, 2.12 + 0.25, -1.25), 0.5, "minecraft:candle",
                              state={"candles": "2", "lit": "true"}, light="ame"))
    for k, (zz, r, h, mat) in enumerate(((-1.55, 0.07, 0.3, "terre"), (-1.25, 0.09, 0.32, "terre_verte"),
                                         (-0.95, 0.065, 0.26, "terre"))):
        urne(m, cs, "niche_urne_%d" % k, (0.8, 2.51, zz), r, h, mat)
    # angle arriere gauche : grande amphore
    urne(m, cs, "amphore_angle", (0.73, YF - 0.02, -2.02), 0.17, 0.62)
    # --- flanc droit : jarres, amphore, masque et console
    urne(m, cs, "jarre_0", (-0.72, YF - 0.02, -1.98), 0.19, 0.6)
    urne(m, cs, "jarre_1", (-0.76, YF - 0.02, -1.56), 0.15, 0.46, "terre_verte")
    urne(m, cs, "jarre_2", (-0.6, YF - 0.02, -1.3), 0.09, 0.3)
    atts.append(cb.attachment("caisse", "furnish:cyan_amphora", (-0.78, YF + 0.5 * 0.36, -1.04), 0.36,
                              "minecraft:decorated_pot"))
    m.box(cs, "masque_int", -1.04, 2.24, -1.17, -0.955, 2.66, -0.75, {"all": "pierre", "+x": "visage"})
    m.box(cs, "masque_int_coiffe", -1.04, 2.63, -1.21, -0.93, 2.72, -0.71, {"all": "pierre", "+y": "moss"})
    m.box(cs, "glow_masque_int_joyau", -0.935, 2.65, -0.99, -0.905, 2.7, -0.93, "glow_crystal")
    m.box(cs, "console", -1.04, 2.06, -1.3, -0.72, 2.11, -0.62, {"all": "pierre", "+y": "moss"})
    for j, zz in enumerate((-1.24, -0.74)):
        m.box(cs, "console_corbeau_%d" % j, -1.04, 1.92, zz, -0.86, 2.06, zz + 0.06, "pierre")
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (-0.82, 2.11 + 0.5 * 0.36, -0.96), 0.36,
                              rot=(0.0, -90.0, 0.0)))
    for k, zz in enumerate((-1.2, -0.7)):
        atts.append(cb.attachment("caisse", "minecraft:cyan_candle", (-0.82, 2.11 + 0.25, zz), 0.5,
                                  "minecraft:candle", state={"candles": str(3 - k), "lit": "true"}, light="ame"))
    # --- toiles d'araignee : angles avant du plafond (modele), angles arriere (toiles vanilla)
    for side in (1, -1):
        toile(m, cs, "cut_toile_avant_%s" % cb.sn(side), (side * 0.955, 0.99), (side * 0.64, 1.285), 2.99, 0.36)
        atts.append(cb.attachment("caisse", "minecraft:cobweb", (side * 0.8, 2.98, -2.08), 0.34))
    # --- dessus des etageres avant : crane, chandelles et petite urne
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (0.74, 2.42 + 0.5 * 0.36, 1.16), 0.36,
                              rot=(0.0, 90.0, 0.0)))
    atts.append(cb.attachment("caisse", "minecraft:cyan_candle", (-0.7, 2.42 + 0.25, 1.16), 0.5, "minecraft:candle",
                              state={"candles": "3", "lit": "true"}, light="ame"))
    urne(m, cs, "etagere_dessus_urne", (-0.87, 2.42, 1.16), 0.06, 0.2, "terre_verte")


# ---------------------------------------------------------------- 1.48 : glyphes, mousse, lierre, jardinieres, pinacles
def orn_glyphe(p, cx, cy, r):
    """Ornement des panneaux encadres : glyphe ancien en meandre carre (anneaux carres ouverts tour a tour, comme
    une spirale) incruste de turquoise dans un cartouche creuse, oeil lumineux au centre, angles ebreches."""
    s = p.s
    rng = p.rng
    hw, hh = r * 0.98, r * 1.2
    for j in range(int(cy - hh - 1), int(cy + hh + 2)):
        for i in range(int(cx - hw - 1), int(cx + hw + 2)):
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            if abs(dx) <= hw and abs(dy) <= hh:
                edge = abs(dx) > hw - s or abs(dy) > hh - s
                c = mix(V["pan_d"], V["pan"], 0.4) if not edge else (V["pan_dd"] if (dy < 0 or dx < 0) else
                                                                      V["pan_l"])
                p.put(i, j, p.jit(c, 4))
    k = 0
    q = min(hw, hh) - 2.2 * s
    while q > 1.6 * s:
        gap = k % 4
        for j in range(int(cy - q - s), int(cy + q + s) + 1):
            for i in range(int(cx - q - s), int(cx + q + s) + 1):
                dx, dy = i + 0.5 - cx, j + 0.5 - cy
                m = max(abs(dx), abs(dy))
                if q - s * 0.5 <= m <= q + s * 0.5:
                    side = 0 if dy < -abs(dx) + 0.01 else (1 if dx > abs(dy) - 0.01 else (2 if dy > abs(dx) - 0.01
                                                                                        else 3))
                    t = dx if side in (0, 2) else dy
                    if side == gap and -1.6 * s < t < 1.6 * s:
                        continue
                    c = V["trim"] if (dx + dy) > 0 else V["trim_l"]
                    if m > q + s * 0.25:
                        c = V["trim_d"]
                    p.put(i, j, c)
        q -= 2.4 * s
        k += 1
    for dj in range(-s, s):
        for di in range(-s, s):
            p.put(int(cx) + di, int(cy) + dj, V["emb_l"] if di + dj < 0 else V["emb"])
    for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        if rng.random() < 0.7:
            for t in range(rng.randint(2, 4) * s):
                p.put(int(cx + u * (hw - t % (2 * s))), int(cy + v * (hh - t // (2 * s))), V["pan_l"])


EXTRA["cut_fougere"] = (16, 16, cl.p_cut_fougere_f("moss"))
EXTRA["cut_herbes"] = (16, 16, cl.p_cut_herbes_f("moss", "crys_l", "emb"))
EXTRA["cut_lierre"] = (16, 32, cl.p_cut_lierre_f("moss"))


def breche_cristaux(m, S, cs):
    """1.48 (deuxieme passe) : piece-signature visible de profil. Sur le panneau d0..ZRA de chaque flanc, une breche
    de pierre brute aux levres ebrechees d'ou jaillit un eventail de six eclats de cristal turquoise lumineux,
    adosses au flanc (pointes a moins de 0.25 de la paroi, sous le lambrequin)."""
    XW = S["XW"]
    zc = (min(S["DOOR"]) + S["ZRA"]) / 2
    yc = 2.2
    for side in (1, -1):
        sn = cb.sn(side)
        # levres de la breche : quatre blocs de pierre en saillie decroissante, decales en z et en y
        lips = ((-0.3, -0.14, 0.27, 0.47, XW + 0.105), (0.15, 0.32, 0.18, 0.4, XW + 0.13),
                (-0.2, 0.22, -0.34, -0.17, XW + 0.085), (-0.12, 0.2, 0.37, 0.49, XW + 0.06))
        for k, (dz0, dz1, dy0, dy1, xo) in enumerate(lips):
            a0, a1 = cb.xs(side, XW - 0.04, xo)
            m.box(cs, "breche_%s_levre_%d" % (sn, k), a0, yc + dy0, zc + dz0, a1, yc + dy1, zc + dz1,
                  {"all": "block", "+y": "moss"} if k == 0 else "block")
        f0, f1 = cb.xs(side, XW - 0.04, XW + 0.035)
        m.box(cs, "breche_%s_fond" % sn, f0, yc - 0.2, zc - 0.17, f1, yc + 0.3, zc + 0.15, "pierre")
        # eclats en eventail le long de la paroi (ouverture vers l'exterieur faible : ils restent adosses au flanc,
        # aucun jour dans les vues de face, de dos et de trois quarts)
        # (dz, dy, hauteur, largeur, inclinaison x, ouverture vers l'exterieur)
        specs = ((0.0, -0.05, 0.55, 0.16, 0.0, 10.0), (-0.12, -0.08, 0.42, 0.12, -32.0, 12.0),
                 (0.12, -0.08, 0.44, 0.12, 30.0, 12.0), (-0.2, -0.16, 0.3, 0.095, -58.0, 14.0),
                 (0.2, -0.16, 0.3, 0.095, 55.0, 14.0), (0.02, -0.2, 0.22, 0.1, 5.0, 40.0))
        for k, (dz, dy, h, w, ax, op) in enumerate(specs):
            dk.shard(m, cs, "glow_breche_%s_%d" % (sn, k), (side * (XW + 0.02), yc + dy, zc + dz), h, w,
                     ax=ax, az=-side * op, sink=0.05)


def vie_ruines(m, S, cs, B):
    """Mousse sur les embouts des arceaux et des rives, pinacles de pierre ebreches moussus aux quatre coins du toit,
    lierre pendu aux poteaux d'angle, jardinieres de pierre a fougeres et herbes fleuries sous les fenetres."""
    XW, XR, YR = S["XW"], S["XR"], S["YR"]
    rives = (S["ZRF"] - 0.07, S["ZRB"] + 0.07)
    for k, zz in enumerate(S["RIBS"]):
        for side in (1, -1):
            x0, x1 = cb.xs(side, XR - 0.05, XR + 0.1)
            m.box(cs, "mousse_embout_%d_%s" % (k, cb.sn(side)), x0, YR + 0.07, zz - 0.13, x1, YR + 0.14, zz + 0.12,
                  "moss")
    for k, zz in enumerate(rives):
        for side in (1, -1):
            nm = "pinacle_%d_%s" % (k, cb.sn(side))
            x = side * (XR + 0.02)
            m.box(cs, nm, x - 0.09, YR + 0.07, zz - 0.09, x + 0.09, YR + 0.27, zz + 0.09,
                  {"all": "pierre", "+y": "moss"})
            m.box(cs, nm + "_fleche", x - 0.055, YR + 0.25, zz - 0.055, x + 0.055, YR + 0.42, zz + 0.055, "pierre",
                  rot=cl._ry(45.0))
            m.box(cs, nm + "_mousse", x - 0.105, YR + 0.18, zz - 0.07 * (1 if k else -1) - 0.035, x + 0.105, YR + 0.23,
                  zz - 0.07 * (1 if k else -1) + 0.035, "moss")
    for front in (True, False):
        zo = S["ZF"] if front else S["ZB"]
        sz = 1 if front else -1
        for side in (1, -1):
            nm = "lierre_%s_%s" % ("avant" if front else "arriere", cb.sn(side))
            cl.hang(m, cs, "cut_%s_x" % nm, (side * (XW + 0.18), S["YE"] + 0.0, zo - sz * 0.0), 0.3, 1.0,
                    (side, 0, 0), "cut_lierre", flip=side < 0)
            cl.hang(m, cs, "cut_%s_z" % nm, (side * (XW - 0.0), S["YE"] + 0.0, zo + sz * 0.18), 0.3, 0.8,
                    (0, 0, sz), "cut_lierre", flip=front)
    jb = {"all": "pierre", "+y": "terre_verte"}
    for side, ks in ((1, (0,)), (-1, (0, 1))):
        for k in ks:
            w = B["windows"][side].get(k)
            if w:
                cb.window_box(m, S, cs, "jardiniere_%s_%d" % (cb.sn(side), k), side, w,
                              ["cut_fougere", "cut_herbes", "cut_fougere"], box_mat=jb)


def build():
    S = cb.spec()
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_soleil, panel_ornament=orn_glyphe)
    o = dict(
        panel="pierre_glyphes", gable_mat="pierre_glyphes", post_mat="pierre", capital_mat="pierre",
        frieze_mat="pierre_glyphes", roof_mat={"all": "canvas_in", "+y": "toit_feuilles", "-y": "canvas_in"},
        rib_mat={"all": "pierre", "+y": "moss"}, valance_mat="cut_liane", luggage=LUGGAGE, lug_lock="trim_s",
        lantern_att=dict(item="minecraft:soul_lantern", fallback="minecraft:lantern", light="ame"),
        bracket_mat="iron_s", finial_mat="trim_s",
        wheel_kw=dict(cap_mat="trim_s"), shaft_rise=0.51,
        # 1.43 : porte arriere et interieur
        door_deco=porte_deco, interior_fn=interieur, shelf_back="pierre_glyphes", hinge_mat="iron_s",
        handle_mat="trim_s",
    )
    B = cb.build(m, S, o)
    cs = B["caisse"]
    X = {"particles": [], "anchors": {}}
    masks(m, S, cs)
    vie_ruines(m, S, cs, B)
    breche_cristaux(m, S, cs)
    # grappes de cristaux turquoise : une grande sur le faitage arriere, deux petites a l'avant
    _b0, c0 = dk.crystal_cluster(m, cs, 0, (0.0, S["YC"] - 0.02, -2.32), s=1.3, n=5, seed=3)
    X["particles"].append({"pos": [round(c0[0], 3), round(c0[1] + 0.35, 3), round(c0[2], 3)], "kind": "turquoise",
                           "rate": 3})
    for k, side in ((1, 1), (2, -1)):
        x = side * 0.5
        _b, c = dk.crystal_cluster(m, cs, k, (x, cb.roof_y(S, 0.5) - 0.01, 1.47), s=0.7, n=3, seed=9 + k)
        X["particles"].append({"pos": [round(c[0], 3), round(c[1] + 0.15, 3), round(c[2], 3)], "kind": "turquoise",
                               "rate": 1})
    # jarre de terre cuite entre les deux petites grappes
    yb = S["YC"] - cb.EMB
    jb = m.bone("bagage_%d" % len(LUGGAGE), cs, pivot=(0.0, yb, 1.45))
    cl.cylinder_y(m, jb, "jarre", (0.0, yb, 1.45), 0.16, 0.3, "terre", end="terre")
    cl.cylinder_y(m, jb, "jarre_col", (0.0, yb + 0.27, 1.45), 0.1, 0.12, "terre", end="terre", n=1)
    # baies lumineuses (lianes vanilla) pendues sous l'auvent avant
    ytop = cb.roof_y(S, 0.6, True)
    for side in (1, -1):
        B["atts"].append(cb.attachment("caisse", "minecraft:cave_vines", (side * 0.6, ytop - 0.2, 1.7), 0.4,
                                       state={"berries": "true"}))
    for side in (1, -1):
        X["particles"].append({"pos": [side * (S["XR"] + 0.2), S["YR"] - 0.3, -0.4], "kind": "lucioles", "rate": 2})
    X["anchors"]["crystals"] = [0.0, S["YC"] + 0.5, -0.4]
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_ruines", "ruines", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
