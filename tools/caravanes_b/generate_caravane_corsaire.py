"""caravane_corsaire (1.42.0, caravane 8) : Caravane du corsaire.

Une roulotte de pirate sur la structure commune massive (caravane_base_b) : bois tres sombre goudronne, parois a
BORDAGES NOIRS filetes d'OR, toit de toile NOIRE a bandes ROUGES et arceaux dores, lambrequins ROUGES a galon dore,
rideaux et coussins rouges, grandes BANNIERES NOIRES A TETE DE MORT, medaillons des frontons a tete de mort dores,
fanion pirate au sommet d'un mat a l'arriere du toit (os banniere_2), fenetres orangees. Bagages arrimes par des
CHAINES : malle au tresor surmontee d'un vrai coffre vanilla, tonneau de rhum couche, malle portant la marmite de
Farmer's Delight (repli : chaudron vanilla), sacs, CARONADE sur son affut a l'avant du toit, caisse surmontee d'un
tonneau vanilla, couvertures roulees cerclees d'or. Lanternes : six LANTERNES vanilla (pieces rapportees, lumiere
chaude) aux potences de fer forge.

    python3 tools/caravanes_b/generate_caravane_corsaire.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402
import deco_b as dk  # noqa: E402

NAME = "caravane_corsaire"
P = cl.P
V = cl.V
rgb, mix, shade = cl.rgb, cl.mix, cl.shade

PALETTE = dict(
    wood="2e2018", wood_l="4a3424", wood_d="1a120c", wood_h="5e4430", wood_dd="0e0906", wood_g="2a221c",
    crate="5a3e24", crate_l="7a5634", crate_d="34220e",
    pan="1e1a1a", pan_l="3a3230", pan_d="121010", pan_dd="080606",
    trim="d8a838", trim_l="f8d878", trim_d="80580e", trim_h="fff0b0",
    iron="2e2c2a", iron_l="56524c", iron_d="161412", iron_h="8a847a",
    cur="9a1a1a", cur_l="c83228", cur_d="5a0c0c",
    ban="141212", ban_l="2e2a28", ban_d="0a0808", ban_dd="040303",
    emb="ece6d4", emb_l="ffffff", emb_d="9a9282",
    win="ffa040", win_l="ffe0a0", win_d="b44c14",
    gl="ffcc70", g="ff9228", gd="c04e10", gw="fff0c8",
    can="1c1a1c", can_l="34303a", can_d="0e0c0e", can_dd="050405",
    leather="4a2818", leather_l="6a3c24", leather_d="2a160a",
    brass="c08a34", brass_l="e8b860", brass_d="6e4a18",
    bone="dcd2b8", bone_l="f4ecd6", bone_d="9e927a", bone_dd="5e5644",
)


# ---------------------------------------------------------------- peintres du theme
def p_bordage(p):
    """Bordages de coque noirs : virures de 8 px, joints goudronnes, filet d'or tous les 32 px, clous dores."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            row = j // 8
            tone = shade(V["pan"], 1.0 + 0.12 * ((row * 5) % 3 - 1))
            c = mix(tone, V["pan_l"], 0.2 * (math.sin(i * 0.2 + row * 1.7) * 0.5 + 0.5))
            if j % 8 == 7:
                c = V["pan_dd"]
            if j % 32 in (0, 1):
                c = V["trim"] if j % 32 == 0 else V["trim_d"]
            if j % 8 == 3 and i % 16 == (row * 5) % 16:
                c = V["trim_l"]
            p.put(i, j, p.jit(c, 3))


def p_toile_noire(p):
    """Toile noire a larges bandes rouges (une bande de 8 px sur 32), coutures."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            red = (i % 32) < 9
            c = mix(V["cur_d"], V["cur"], 0.5 + 0.3 * math.sin(j * 0.3)) if red else \
                mix(V["can"], V["can_l"], 0.3 + 0.2 * math.sin(j * 0.25 + i * 0.05))
            if i % 32 in (0, 9):
                c = V["can_dd"]
            if j % 16 == 0 and not red:
                c = V["can_d"]
            p.put(i, j, p.jit(c, 3))


def p_cut_lambrequin_rouge(p):
    """Lambrequin rouge : galon dore, festons ronds, glands dores (decoupe)."""
    w, h = p.w, p.h
    p.clear_all(V["cur_d"])
    for i in range(w):
        sc = 2.5 * abs(math.sin(math.pi * (i + 0.5) / 8.0))
        L = int(round(h - 1 - sc))
        for j in range(L):
            c = mix(V["cur"], V["cur_l"], 0.2) if (i + j) % 2 else V["cur"]
            if j < 2:
                c = V["trim"] if j == 0 else V["trim_d"]
            elif j >= L - 2:
                c = V["trim"] if (i % 8 in (3, 4)) else V["cur_d"]
            p.put(i, j, p.jit(c, 3))
        if i % 8 in (3, 4):
            for j in range(L, min(h, L + 2)):
                p.put(i, j, V["trim_l"] if j == L else V["trim_d"])


def p_cartouche(p):
    """Cartouche dore de poupe : volutes, cadre, fond noir."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.5
            r = math.hypot(x * 1.2, y * 2.0)
            c = V["ban"]
            if r > 0.36 or abs(abs(x) - 0.42) < 0.05:
                c = V["trim"] if (i + j) % 3 else V["trim_l"]
            if abs(y) > 0.42:
                c = V["trim_d"]
            p.put(i, j, c)


def emblem_crane(p, cx, cy, s, small=False):
    """Tete de mort et tibias croises (blanc os)."""
    def put(i, j, c):
        if p.alpha(i, j):
            p.put(i, j, c)
    if not small:
        for t in range(-int(s), int(s) + 1):                      # tibias en croix
            for d in (-1, 0, 1):
                for sgn in (1, -1):
                    i = int(cx + t * 0.95)
                    j = int(cy + s * 0.25 + sgn * t * 0.62 + d * 0.5)
                    put(i, j, V["emb_d"] if d else V["emb"])
            for sgn in (1, -1):
                for e in (-int(s), int(s)):
                    put(int(cx + e * 0.95), int(cy + s * 0.25 + sgn * e * 0.62) - 1, V["emb_l"])
    r = s * (0.48 if not small else 0.8)
    for j in range(int(cy - r - 1), int(cy + r + 2)):
        for i in range(int(cx - r - 1), int(cx + r + 2)):
            dx, dy = (i + 0.5 - cx) / r, (j + 0.5 - cy + r * 0.15) / r
            if dx * dx + dy * dy * 1.1 <= 1.0 or (abs(dx) < 0.55 and 0.4 < dy < 1.15):
                c = V["emb"]
                if abs(abs(dx) - 0.38) < 0.2 and -0.25 < dy < 0.2:
                    c = V["ban_dd"]                                   # orbites
                if abs(dx) < 0.1 and 0.25 < dy < 0.45:
                    c = V["ban_dd"]                                   # nez
                if 0.85 < dy < 1.15 and int(i) % 2 == 0:
                    c = V["emb_d"]                                    # dents
                put(i, j, c)


EXTRA = {
    "bordage": (64, 64, p_bordage), "toile_noire": (64, 64, p_toile_noire),
    "cut_lambrequin_rouge": (32, 10, p_cut_lambrequin_rouge), "cartouche": (16, 8, p_cartouche),
    "brass_s": (8, 8, cl.p_flat("brass", "brass_l", "brass_d")),
    "cut_porthole": (16, 16, None),
}


def p_cut_porthole(p):
    """Hublot rond eclaire d'orange (decoupe)."""
    w, h = p.w, p.h
    p.clear_all(V["win_d"])
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            if r > 1.0:
                continue
            c = mix(V["win_l"], V["win"], min(1.0, r * 1.3))
            c = mix(c, V["win_d"], max(0.0, r - 0.75) * 3)
            if abs(i + 0.5 - w / 2) < 0.8 or abs(j + 0.5 - h / 2) < 0.8:
                c = mix(V["wood_dd"], V["win_d"], 0.3)
            p.put(i, j, p.jit(c, 3))


EXTRA["cut_porthole"] = (16, 16, p_cut_porthole)


def porthole(m, bone, name, side, XW, c, r=0.13):
    """Hublot rond d'un flanc : verre lumineux decoupe (1.5/64 devant le panneau), bague doree de 8 barres
    (diagonales plus saillantes), les barres engagees dans le panneau."""
    y, z = c
    n = (side, 0.0, 0.0)
    cl.hang(m, bone, "glow_cut_" + name, (side * (XW + 1.5 / 64), y + r, z), 2 * r, 2 * r, n, "cut_porthole")
    half = r * math.tan(math.radians(22.5)) + 0.012
    for k in range(8):
        xf = side * (XW + 0.06 + 0.024 * (k % 2))
        xb = side * (XW - 0.025)
        fr = cl.Frame((side * XW, y, z), cl._rx(45.0 * k))
        m.box(bone, "%s_bague_%d" % (name, k), min(xb, xf), y + r - 0.005, z - half, max(xb, xf), y + r + 0.05,
              z + half, "trim_s", frame=fr)


def helm(m, bone, name, c, R=0.36, n=8):
    """Roue de gouvernail (dans le plan XY, face vers -Z) : jante de 8 segments, rayons prolonges en poignees,
    moyeu dore."""
    cx, cy, cz = c
    L = 2 * R * math.tan(math.pi / n) + 0.004
    for k in range(n):
        cl.ring_seg(m, bone, "%s_jante_%d" % (name, k), c, R, k * 360.0 / n + 22.5, L, 0.07, 0.07,
                    {"all": "beam_h", "-z": "beam_h"}, axis="z", off=(1.5 / 64) * (k % 2))
    for k in range(n // 2):
        fr = cl.Frame(c, cl._rz(k * 360.0 / n))
        o = (1.5 / 64) * (k % 2) - 0.75 / 64
        m.box(bone, "%s_rayon_%d" % (name, k), cx - 0.025, cy - R - 0.14, cz - 0.025 + o, cx + 0.025, cy + R + 0.14,
              cz + 0.025 + o, {"all": "beam_v", "+y": "trim_s", "-y": "trim_s"}, frame=fr)
    m.box(bone, name + "_moyeu", cx - 0.07, cy - 0.07, cz - 0.07, cx + 0.07, cy + 0.07, cz + 0.06, "trim_s")


# ---------------------------------------------------------------- chargement et decor
def _canon(pl, it, o, base):
    """Caronade sur son affut, couchee le long de z sur la pile (bouche vers l'avant) : affut, quatre roulettes,
    fut de fer, bourrelet et bouche dores."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    z0, z1 = it["z"]
    pl.box("affut", x0 - 0.2, base, z0 + 0.05, x0 + 0.2, base + 0.16, z1 - 0.12,
           {"all": "beam_h", "+z": "end", "-z": "end"})
    for sx in (-1, 1):
        for k, zz in enumerate((z0 + 0.16, z1 - 0.24)):
            xa, xb = sorted((x0 + sx * 0.175, x0 + sx * 0.24))
            pl.box("roulette_%d_%d" % (sx > 0, k), xa, base - 0.02, zz - 0.075, xb, base + 0.13, zz + 0.075,
                   {"all": "beam_h", "+x": "end", "-x": "end"})
    yc = base + 0.24
    cl.cylinder_z(pl.m, pl.bone, pl.name + "_canon", (x0, yc, (z0 + z1) / 2 + 0.03), 0.11, z1 - z0 - 0.08, "iron",
                  end="iron_s")
    cl.cylinder_z(pl.m, pl.bone, pl.name + "_canon_bouche", (x0, yc, z1 - 0.05), 0.135, 0.09, "trim_s", end="iron",
                  n=1)
    cl.cylinder_z(pl.m, pl.bone, pl.name + "_canon_culasse", (x0, yc, z0 + 0.06), 0.08, 0.1, "trim_s", end="trim_s",
                  n=1)
    pl.items.append((x0 - 0.24, x0 + 0.24, z0, z1, base + 0.36))
    return base + 0.36


cb.ITEMS["canon"] = _canon

LUGGAGE = [
    dict(kind="malle", x=0.0, z=(-2.52, -1.88), w=0.95, h=0.48, lash=(-2.42,),
         top=[dict(kind="att", item="minecraft:chest", fallback=None, scale=0.42, zc=-2.08, dx=0.12, h=0.875,
                   yaw=180.0)]),
    dict(kind="tonneau_x", x=0.0, zc=-1.3, r=0.28, L=0.9),
    dict(kind="malle", x=-0.05, z=(-0.78, -0.12), w=0.9, h=0.42, lash=(-0.66,),
         top=[dict(kind="att", item="farmersdelight:cooking_pot", fallback="minecraft:cauldron", scale=0.4,
                   zc=-0.36, dx=0.14, h=0.94)]),
    dict(kind="sac", x=0.3, z=(0.0, 0.32), w=0.34, h=0.32),
    dict(kind="sac", x=-0.32, z=(0.02, 0.3), w=0.32, h=0.28),
    dict(kind="canon", x=0.0, z=(0.45, 1.15)),
    dict(kind="caisse", x=0.0, z=(1.24, 1.72), w=0.6, h=0.34,
         top=[dict(kind="att", item="minecraft:barrel", fallback=None, scale=0.36, zc=1.48)]),
    dict(kind="rouleau", x=0.88, z=(-1.95, -0.4), r=0.14, strap="trim_s"),
    dict(kind="rouleau", x=-0.88, z=(-1.95, -0.4), r=0.14, strap="trim_s"),
]


def mast(m, S, cs, X):
    """Mat a l'arriere gauche du toit, pomme doree, fanion pirate (os banniere_2, pivot au haut du guindant)."""
    x, zm = 0.7, -2.45
    yb = cb.roof_y(S, x) - 0.05
    top = 4.72
    m.box(cs, "mat", x - 0.035, yb, zm - 0.035, x + 0.035, top + 0.04, zm + 0.035, "beam_v")
    m.box(cs, "mat_pomme", x - 0.06, top + 0.02, zm - 0.06, x + 0.06, top + 0.1, zm + 0.06, "trim_s")
    m.box(cs, "mat_bague", x - 0.05, yb + 0.1, zm - 0.05, x + 0.05, yb + 0.18, zm + 0.05, "trim_s")
    mb = m.bone("banniere_2", cs, pivot=(x, top, zm))
    cl.hang(m, mb, "cut_fanion", (x, top, zm - 0.31), 0.56, 0.38, (1, 0, 0), "cut_flag")


# ---------------------------------------------------------------- 1.43 : cabine du capitaine et porte arriere
def p_carte(p):
    """Carte marine sur parchemin : mer claire, iles cernees d'encre, quadrillage, route en pointilles rouges vers une
    croix, rose des vents ; bords taches."""
    import random
    rng = random.Random(1717)
    w, h = p.w, p.h
    blobs = [(rng.uniform(0.15, 0.85) * w, rng.uniform(0.2, 0.8) * h, rng.uniform(0.08, 0.17) * w) for _ in range(5)]

    def land(i, j):
        return sum(math.exp(-((i - bx) ** 2 + (j - by) ** 2) / (r * r)) for bx, by, r in blobs) > 0.55

    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = mix(V["paper"], V["linen_l"], 0.25)
            if land(i, j):
                c = mix(V["paper_d"], V["paper"], 0.35)
                if not (land(i - 1, j) and land(i + 1, j) and land(i, j - 1) and land(i, j + 1)):
                    c = V["ink"]
            elif i % 8 == 0 or j % 8 == 0:
                c = mix(c, V["paper_d"], 0.35)
            if e < 2:
                c = mix(c, V["paper_d"], 0.6 - 0.25 * e)
            p.put(i, j, p.jit(c, 3))
    pts = [(w * 0.12, h * 0.82), (w * 0.35, h * 0.6), (w * 0.55, h * 0.66), (w * 0.74, h * 0.34)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for t in range(0, n, 2):
            p.put(int(x0 + (x1 - x0) * t / n), int(y0 + (y1 - y0) * t / n), V["blood"])
    xx, yy = int(pts[-1][0]), int(pts[-1][1])
    for d in range(-2, 3):
        p.put(xx + d, yy + d, V["blood_l"])
        p.put(xx + d, yy - d, V["blood_l"])
    cx, cy = w - 6, h - 6
    for d in range(-4, 5):
        p.put(cx + d, cy, V["ink"])
        p.put(cx, cy + d, V["ink"])
    for d in (-2, 2):
        p.put(cx + d, cy + d, V["ink"])
        p.put(cx + d, cy - d, V["ink"])
    p.put(cx, cy - 5, V["blood"])


def p_cut_filet(p):
    """Filet de peche (decoupe) : mailles en losange de corde, noeuds plus sombres, bas effiloche."""
    w, h = p.w, p.h
    p.clear_all(V["rope_d"])
    for j in range(h):
        for i in range(w):
            sag = int(round(1.2 * math.sin(i * math.pi / w)))
            jj = j - sag
            a, b = (i + jj) % 6, (i - jj) % 6
            if a == 0 or b == 0:
                if j > h - 3 and (i * 7 + j) % 3 == 0:
                    continue
                c = V["rope_d"] if (a == 0 and b == 0) else (V["rope"] if a == 0 else V["rope_l"])
                p.put(i, j, c)
    for i in range(w):
        p.put(i, 0, V["rope_d"])
        p.put(i, 1, V["rope"])


def p_pieces(p):
    """Pieces d'or entassees : disques clairs a liseré sombre, reflets."""
    import random
    rng = random.Random(99)
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            p.put(i, j, p.jit(V["gold_d"], 4))
    for _ in range(int(w * h / 5)):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        for j in range(int(cy) - 2, int(cy) + 3):
            for i in range(int(cx) - 2, int(cx) + 3):
                r = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
                if 0 <= i < w and 0 <= j < h and r < 2.2:
                    c = V["gold_d"] if r > 1.6 else (V["gold_l"] if (i + j) % 3 == 0 else V["gold"])
                    p.put(i, j, c)


PALETTE.update(verre="24482e", verre_l="4e7e54", verre_d="12261a")
EXTRA["lambris"] = (64, 64, cl.p_lambris_f(low="wood", up="cur", rail="trim", up_kind="damas"))
EXTRA["tapis"] = (16, 64, cl.p_tapis_f(field="cur", border="trim", motif="ban", fringe="trim"))
EXTRA["porte_ar"] = (12, 20, cl.p_porte_ar_f(plank="wood", brace="iron", frame="iron"))
EXTRA["carte"] = (32, 24, p_carte)
EXTRA["cut_filet"] = (32, 32, p_cut_filet)
EXTRA["pieces"] = (16, 16, p_pieces)
EXTRA["bouteille"] = (8, 8, cl.p_flat("verre", "verre_l", "verre_d"))


def bouteille(m, cs, name, base, r=0.035, h=0.16):
    """Bouteille de rhum : panse de verre sombre, col et bouchon."""
    x, y, z = base
    cl.cylinder_y(m, cs, name, (x, y, z), r, h, "bouteille", end="bouteille", n=1)
    m.box(cs, name + "_col", x - 0.016, y + h, z - 0.016, x + 0.016, y + h + 0.07, z + 0.016,
          {"all": "bouteille", "+y": "crate"})


def porte_deco(m, pb, d):
    """Decor de la porte arriere (os porte) : hublot eclaire a bague doree dans le haut du vantail."""
    cb.door_porthole(m, pb, "porte_hublot", d, 2.15, r=0.1, ring="trim_s")


def interieur(m, S, cs, B):
    """Cabine du capitaine : table a cartes (carte, boussole, longue-vue, chandelle vanilla) et carte marine encadree
    au mur (flanc gauche) ; tonneau de rhum debout surmonte d'un tonneau vanilla dans l'angle arriere gauche ;
    tonneaux de rhum couches a robinet sur leur chantier et etagere a bouteilles (angle arriere droit) ; coffre au
    tresor ouvert deborde de pieces d'or et filet de peche a flotteurs au mur (flanc droit) ; bouteilles, crane et
    chandelle sur les bahuts avant."""
    YF = S["YF"]
    atts = B["atts"]
    # --- flanc gauche : table a cartes
    z0, z1 = -1.8, -0.66
    m.box(cs, "table_cartes", 0.55, 1.98, z0, 0.94, 2.05, z1, {"all": "beam_h", "+y": "planks"})
    for i, xx in enumerate((0.58, 0.86)):
        for j, zz in enumerate((z0 + 0.03, z1 - 0.09)):
            m.box(cs, "table_cartes_pied_%d%d" % (i, j), xx, YF - 0.02, zz, xx + 0.06, 1.98, zz + 0.06, "beam_v")
    m.box(cs, "table_cartes_tablette", 0.6, 1.6, z0 + 0.06, 0.9, 1.64, z1 - 0.06, {"all": "beam_h", "+y": "planks"})
    for k, zz in enumerate((-1.62, -1.42, -1.22)):
        cl.cylinder_x(m, cs, "carte_roulee_%d" % k, (0.75, 1.63 + 0.92 * 0.045, zz), 0.045, 0.26, "paper", end="paper",
                      n=1)
    m.box(cs, "carte_table", 0.6, 2.04, -1.62, 0.9, 2.07, -1.02, {"all": "paper", "+y": "carte"})
    cl.cylinder_y(m, cs, "boussole", (0.8, 2.07, -1.16), 0.05, 0.035, "brass_s", end="brass_s", n=1)
    yv = 2.05 + 0.92 * 0.03
    cl.cylinder_z(m, cs, "longue_vue", (0.66, yv, -0.86), 0.03, 0.24, "brass_s", end="brass_s", n=1)
    cl.cylinder_z(m, cs, "longue_vue_oculaire", (0.66, 2.05 + 0.92 * 0.02, -0.7), 0.02, 0.08, "leather",
                  end="brass_s", n=1)
    atts.append(cb.attachment("caisse", "minecraft:candle", (0.68, 2.05 + 0.25, -1.72), 0.5,
                              state={"candles": "3", "lit": "true"}, light="chaude"))
    # carte marine encadree au mur, au-dessus de la table
    m.box(cs, "carte_murale", 0.99, 2.2, -1.3, 1.04, 2.75, -0.6, {"all": "paper", "-x": "carte"})
    for nm, (ya, yb, za, zb) in (("h", (2.75, 2.79, -1.34, -0.56)), ("b", (2.16, 2.2, -1.34, -0.56)),
                                 ("ar", (2.2, 2.75, -1.34, -1.3)), ("av", (2.2, 2.75, -0.6, -0.56))):
        m.box(cs, "carte_murale_cadre_" + nm, 0.965, ya, za, 1.04, yb, zb, "trim_s")
    # angle arriere gauche : tonneau de rhum debout, tonneau vanilla dessus
    cb.barrel(m, cs, "tonneau_angle", (0.72, YF - 0.02, -2.03), 0.16, 0.48)
    atts.append(cb.attachment("caisse", "minecraft:barrel", (0.72, YF - 0.02 + 0.48 + 0.5 * 0.34, -2.0), 0.34))
    # --- flanc droit : chantier a tonneaux de rhum couches, robinets vers l'allee
    for k, (xa, xb) in enumerate(((-0.88, -0.82), (-0.64, -0.58))):
        m.box(cs, "chantier_%d" % k, xa, YF - 0.02, -2.24, xb, YF + 0.08, -1.34, "beam_h")
    yc = YF + 0.08 + 0.22
    for k, zc in enumerate((-2.02, -1.56)):
        cb.barrel(m, cs, "tonneau_rhum_%d" % k, (-0.73, yc, zc), 0.16, 0.42, axis="x")
        m.box(cs, "tonneau_rhum_%d_robinet" % k, -0.535, yc - 0.025, zc - 0.035, -0.44, yc + 0.025, zc + 0.035,
              "brass_s")
        m.box(cs, "tonneau_rhum_%d_bec" % k, -0.4956, yc - 0.08, zc - 0.0156, -0.4644, yc - 0.01, zc + 0.0156,
              "brass_s")
    # etagere a bouteilles au-dessus
    m.box(cs, "etagere_rhum", -1.04, 2.3, -2.2, -0.8, 2.34, -1.62, {"all": "beam_h", "+y": "planks"})
    for k, zz in enumerate((-2.12, -1.72)):
        m.box(cs, "etagere_rhum_console_%d" % k, -1.04, 2.16, zz, -0.86, 2.3, zz + 0.05, "beam_v")
    for k, (xx, zz) in enumerate(((-0.9, -2.1), (-0.88, -1.98), (-0.91, -1.86), (-0.87, -1.74))):
        bouteille(m, cs, "bouteille_%d" % k, (xx, 2.34, zz))
    # coffre au tresor ouvert
    cz0, cz1 = -1.22, -0.78
    m.box(cs, "coffre_tresor", -0.89, YF - 0.02, cz0, -0.53, 1.72, cz1, {"all": "crate", "+x": "chest_front",
                                                                          "+y": "pieces"})
    for k, zz in enumerate((-1.12, -0.88)):
        m.box(cs, "coffre_tresor_ferrure_%d" % k, -0.91, YF - 0.02, zz - 0.025, -0.51, 1.74, zz + 0.025, "iron_s")
    m.box(cs, "coffre_tresor_serrure", -0.545, 1.58, -1.02, -0.49, 1.68, -0.98, "trim_s")
    m.box(cs, "coffre_tresor_tas", -0.8, 1.7, -1.07, -0.62, 1.77, -0.93, "pieces")
    m.box(cs, "coffre_tresor_tas_b", -0.76, 1.75, -1.05, -0.66, 1.81, -0.95, "pieces")
    fr = cl.Frame((-0.89, 1.72, (cz0 + cz1) / 2), cl._rz(80.0))
    m.box(cs, "coffre_tresor_couvercle", -0.89, 1.72, cz0 - 0.02, -0.51, 1.8, cz1 + 0.02,
          {"all": "crate", "+y": "chest_top"}, frame=fr)
    for k, zz in enumerate((-1.12, -0.88)):
        m.box(cs, "coffre_tresor_couvercle_ferrure_%d" % k, -0.87, 1.79, zz - 0.025, -0.53, 1.82, zz + 0.025, "iron_s",
              frame=fr)
    # filet de peche a flotteurs au mur
    cl.hang(m, cs, "cut_filet", (-0.995, 2.88, -0.95), 0.72, 0.62, (1, 0, 0), "cut_filet")
    for k, zz in enumerate((-1.24, -0.95, -0.66)):
        m.box(cs, "filet_flotteur_%d" % k, -1.04, 2.83, zz - 0.035, -0.95, 2.9, zz + 0.035, "crate")
    # --- bahuts avant : bouteilles (gauche), crane a chandelle (droite)
    for k, (xx, zz) in enumerate(((0.62, 1.13), (0.72, 1.18), (0.84, 1.14))):
        bouteille(m, cs, "bahut_bouteille_%d" % k, (xx, 2.42, zz))
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (-0.74, 2.42 + 0.5 * 0.36, 1.16), 0.36,
                              rot=(0.0, -90.0, 0.0)))
    atts.append(cb.attachment("caisse", "minecraft:candle", (-0.74, 2.6 + 0.25, 1.16), 0.5,
                              state={"candles": "1", "lit": "true"}, light="chaude"))


def build():
    S = cb.spec()
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_crane)
    o = dict(
        panel="bordage", gable_mat="bordage", frieze_mat="bordage",
        roof_mat={"all": "canvas_in", "+y": "toile_noire", "-y": "canvas_in"},
        rib_mat={"all": "iron_s", "+y": "trim_s"}, valance_mat="cut_lambrequin_rouge", luggage=LUGGAGE,
        lash_mat="chain", lug_band="trim_s", lug_lock="trim_s", bracket_mat="iron_s",
        lantern_att=dict(item="minecraft:lantern", fallback=None, light="chaude"),
        wheel_kw=dict(cap_mat="trim_s", tyre_mat="iron"), shaft_rise=0.51, lantern_y=2.78,
        # 1.43 : porte arriere et interieur
        door_deco=porte_deco, interior_fn=interieur, hinge_mat="iron_s", handle_mat="trim_s", rose_mat="trim_s",
    )
    B = cb.build(m, S, o)
    cs = B["caisse"]
    X = {"particles": [], "anchors": {}}
    mast(m, S, cs, X)
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_bois", "corsaire", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
