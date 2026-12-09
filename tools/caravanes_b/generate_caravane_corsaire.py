"""caravane_corsaire (1.42.0, caravane 8) : Caravane du corsaire.

Une roulotte de pirate sur la structure commune massive (caravane_base_b) : bois tres sombre goudronne, parois a
BORDAGES NOIRS filetes d'OR, toit de toile NOIRE a bandes ROUGES et arceaux dores, lambrequins ROUGES a galon dore,
rideaux et coussins rouges, medaillons des frontons a tete de mort dores, fenetres orangees (1.44 : plus de
bannieres ni de mat a fanion). Bagages arrimes par des
CHAINES : ballot de voile surmonte d'un rouleau de cordage, tonneau de rhum couche, caisse portant la marmite de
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
    wood="3a2618", wood_l="5c3e26", wood_d="1e140c", wood_h="80603c", wood_dd="0e0906", wood_g="2a221c",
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
    "bois_barre": (8, 8, cl.p_flat("crate", "crate_l", "crate_d")),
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
    dict(kind="ballot", x=0.0, z=(-2.52, -1.88), w=0.95, h=0.48, lash=(-2.42,),
         top=[dict(kind="corde", dx=0.1, zc=-2.13, r=0.2)]),
    dict(kind="tonneau_x", x=0.0, zc=-1.3, r=0.28, L=0.9),
    dict(kind="caisse", x=-0.05, z=(-0.78, -0.12), w=0.9, h=0.42, lash=(-0.66,),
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


# ---------------------------------------------------------------- 1.48 : marine (rose des vents, barre, ancre, cloche)
def orn_rose(p, cx, cy, r):
    """Ornement des panneaux encadres (1.48) : rose des vents doree a huit pointes sur un disque sombre cercle d'or,
    pointes ombrees de deux tons, nord rouge, oeil d'os au centre."""
    s = p.s
    R = r * 1.08
    for j in range(int(cy - R - 2), int(cy + R + 3)):
        for i in range(int(cx - R - 2), int(cx + R + 3)):
            d = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
            if d <= R:
                c = mix(V["pan_dd"], V["pan_d"], 0.5 + 0.5 * (d / R))
                if d > R - s:
                    c = V["trim_d"] if (i - cx) + (j - cy) > 0 else V["trim"]
                elif abs(d - R * 0.62) < s * 0.5:
                    c = V["trim_d"]
                p.put(i, j, p.jit(c, 3))
    pts = [(k * 45.0, R * (0.62 if k % 2 else 0.98), R * (0.13 if k % 2 else 0.2)) for k in range(8)]
    for ang, L, wb in sorted(pts, key=lambda t: t[1]):
        a = math.radians(ang)
        ux, uy = math.sin(a), -math.cos(a)
        north = ang == 0.0
        for j in range(int(cy - R - 1), int(cy + R + 2)):
            for i in range(int(cx - R - 1), int(cx + R + 2)):
                dx, dy = i + 0.5 - cx, j + 0.5 - cy
                u = dx * ux + dy * uy
                v = -dx * uy + dy * ux
                if 0 <= u <= L and abs(v) <= wb * (1 - u / L) + 0.35:
                    if north:
                        c = V["cur_l"] if v > 0 else V["cur_d"]
                    else:
                        c = V["trim_l"] if v > 0 else V["trim_d"]
                    if u > L - 1.2 * s and abs(v) < 0.8:
                        c = V["trim_h"] if not north else V["cur_l"]
                    p.put(i, j, c)
    for dj in range(-s, s):
        for di in range(-s, s):
            p.put(int(cx) + di, int(cy) + dj, V["emb_l"] if di + dj < 0 else V["emb"])


def barre_flanc(m, bone, name, side, c, R=0.3, n=8):
    """Roue de gouvernail accrochee a un flanc (plan YZ) : jante de huit segments, huit rayons tournes qui la
    traversent en poignees (bouts dores), plus epais qu'elle, moyeu dore sur son axe de fer."""
    cx, cy, cz = c
    L = 2 * R * math.tan(math.pi / n) + 0.004
    for k in range(n):
        cl.ring_seg(m, bone, "%s_jante_%d" % (name, k), c, R, k * 360.0 / n + 22.5, L, 0.06, 0.06, "bois_barre",
                    axis="x", off=0.02 * (k % 2))
    # rayons : faces x a -0.055 / +0.075 (jante : -0.03..+0.05), du moyeu (0.06) au bout de la poignee
    for k in range(n):
        fr = cl.Frame(c, cl._rx(k * 360.0 / n))
        m.box(bone, "%s_rayon_%d" % (name, k), cx - 0.055, cy + 0.06, cz - 0.022, cx + 0.075, cy + R + 0.13,
              cz + 0.022, {"all": "bois_barre", "+y": "trim_s"}, frame=fr)
    m.box(bone, name + "_moyeu", cx - 0.08, cy - 0.09, cz - 0.09, cx + 0.1, cy + 0.09, cz + 0.09, "trim_s")
    a0, a1 = cb.xs(side, 1.1, abs(cx) - 0.05)
    m.box(bone, name + "_axe", a0, cy - 0.03, cz - 0.03, a1, cy + 0.03, cz + 0.03, "iron_s")


def ancre(m, bone, name, side, x, yb, yt, z):
    """Ancre doree pendue a un flanc par son organeau : verge, jas de bois cercle de fer, bras en arc, pattes en
    losange, diamant, corde enroulee sur la verge."""
    m.box(bone, name + "_verge", x - 0.025, yb, z - 0.035, x + 0.025, yt, z + 0.035, "trim_s")
    rr = 0.075
    Lr = 2 * rr * math.tan(math.pi / 6) + 0.004
    for k in range(6):
        cl.ring_seg(m, bone, "%s_organeau_%d" % (name, k), (x, yt + rr - 0.01, z), rr, k * 60.0 + 30.0, Lr, 0.03,
                    0.025, "trim_s", axis="x", off=0.004 * (k % 2))
    ys = yt - 0.07
    m.box(bone, name + "_jas", x - 0.032, ys - 0.03, z - 0.29, x + 0.032, ys + 0.03, z + 0.29,
          {"all": "bois_barre", "+z": "end", "-z": "end"})
    for k, dz in enumerate((-0.22, 0.22)):
        m.box(bone, "%s_jas_cercle_%d" % (name, k), x - 0.037, ys - 0.035, z + dz - 0.015, x + 0.037, ys + 0.035,
              z + dz + 0.015, "iron_s")
    ra = 0.3
    yc = yb + ra
    La = 2 * ra * math.tan(math.radians(12.5)) + 0.006
    for k in range(5):
        cl.ring_seg(m, bone, "%s_bras_%d" % (name, k), (x, yc, z), ra, 132.0 + 24.0 * k, La, 0.05, 0.055, "trim_s",
                    axis="x", off=0.006 * (k % 2))
    m.box(bone, name + "_diamant", x - 0.03, yb - 0.035, z - 0.05, x + 0.03, yb + 0.06, z + 0.05, "trim_s")
    for k, a in enumerate((120.0, 240.0)):
        ty, tz = yc + ra * math.cos(math.radians(a)), z + ra * math.sin(math.radians(a))
        m.box(bone, "%s_patte_%d" % (name, k), x - 0.022, ty - 0.055, tz - 0.055, x + 0.022, ty + 0.055,
              tz + 0.055, "trim_s", frame=cl.Frame((x, ty, tz), cl._rx(45.0)))
    for k in range(3):
        y0 = yb + 0.36 + k * 0.045
        m.box(bone, "%s_corde_%d" % (name, k), x - 0.034, y0, z - 0.044, x + 0.034, y0 + 0.035, z + 0.044,
              "rope_h")
    h0, h1 = cb.xs(side, 1.1, abs(x) + 0.03)
    m.box(bone, name + "_croc", h0, yt + 0.1, z - 0.02, h1, yt + 0.135, z + 0.02, "iron_s")


def cloche(m, bone, name, ZB, y):
    """Cloche de poupe en laiton au milieu de la paroi arriere, au-dessus de la porte : potence de fer engagee dans
    l'imposte a bout de laiton, anse, corps, levre evasee, battant et courte ganse de corde (au-dessus du vantail
    ouvert)."""
    m.box(bone, name + "_bras", -0.025, y, ZB - 0.33, 0.025, y + 0.05, ZB + 0.04, "iron_s")
    m.box(bone, name + "_bras_bout", -0.05, y - 0.02, ZB - 0.36, 0.05, y + 0.07, ZB - 0.3, "brass_s")
    zc = ZB - 0.25
    # niveaux horizontaux espaces d'au moins 2 cm : anse -0.12..+0.025, corps -0.2..-0.05 (seconde boite
    # -0.175..-0.075), levre evasee -0.245..-0.14, battant -0.275..-0.225
    m.box(bone, name + "_anse", -0.018, y - 0.12, zc - 0.018, 0.018, y + 0.025, zc + 0.018, "brass_s")
    cl.cylinder_y(m, bone, name + "_corps", (0.0, y - 0.2, zc), 0.06, 0.15, "brass_s", end="brass_s")
    cl.cylinder_y(m, bone, name + "_levre", (0.0, y - 0.245, zc), 0.095, 0.105, "brass_s", end="iron", n=1)
    m.box(bone, name + "_battant", -0.02, y - 0.275, zc - 0.02, 0.02, y - 0.225, zc + 0.02, "iron_s")
    cl.rope_line(m, bone, name + "_ganse", (0.0, y - 0.27, zc), (0.015, y - 0.31, zc - 0.02), th=0.022,
                 mat="rope_h", n=1)


def sabord(m, bone, name, side, XW, zc, y0, y1, hw=0.15):
    """1.48 : sabord ouvert d'un flanc : cadre dore, fond rouge sombre, mantelet releve (bordage dehors, rouge
    dedans) sur sa charniere, bouche de caronade qui depasse (fut de fer, bourrelet dore). Faces paralleles a plus de
    2 cm les unes des autres."""
    fm = "trim_s"
    f0, f1 = cb.xs(side, XW - 0.03, XW + 0.08)
    m.box(bone, name + "_cadre_h", f0, y1 - 0.045, zc - hw - 0.045, f1, y1, zc + hw + 0.045, fm)
    m.box(bone, name + "_cadre_b", f0, y0, zc - hw - 0.045, f1, y0 + 0.045, zc + hw + 0.045, fm)
    for k, (za, zb) in enumerate(((zc - hw - 0.045, zc - hw), (zc + hw, zc + hw + 0.045))):
        m.box(bone, "%s_cadre_%d" % (name, k), f0, y0 + 0.045, za, f1, y1 - 0.045, zb, fm)
    r0, r1 = cb.xs(side, XW - 0.03, XW + 0.03)
    m.box(bone, name + "_fond", r0, y0 + 0.045, zc - hw, r1, y1 - 0.045, zc + hw, "sabord")
    yc = (y0 + y1) / 2
    cl.cylinder_x(m, bone, name + "_canon", (side * (XW + 0.17), yc, zc), 0.095, 0.34, "iron", end="iron_s")
    cl.cylinder_x(m, bone, name + "_canon_bourrelet", (side * (XW + 0.295), yc, zc), 0.115, 0.05, "trim_s",
                  end="trim_s", n=1)
    hx = side * (XW + 0.06)
    l0, l1 = cb.xs(side, XW + 0.04, XW + 0.08)
    m.box(bone, name + "_mantelet", l0, y1, zc - hw - 0.015, l1, y1 + 0.36, zc + hw + 0.015,
          {"all": "bois_barre", ("+x" if side > 0 else "-x"): "bordage", ("-x" if side > 0 else "+x"): "sabord"},
          frame=cl.Frame((hx, y1, zc), cl._rz(-side * 58.0)))


EXTRA["sabord"] = (8, 8, cl.p_flat("cur_d", "cur", "ban_dd"))


def marine(m, S, cs):
    """Le theme marin (1.48) : roue de gouvernail sur le panneau arriere gauche, ancre sur le panneau arriere droit,
    cloche de poupe au-dessus de la porte arriere, un sabord ouvert et sa caronade sur chaque flanc."""
    XW, ZB, ZRA = S["XW"], S["ZB"], S["ZRA"]
    zc = (ZRA + ZB) / 2
    barre_flanc(m, cs, "barre", 1, (XW + 0.115, 2.26, zc))
    ancre(m, cs, "ancre", -1, -(XW + 0.115), 1.86, 2.64, zc)
    cloche(m, cs, "cloche", ZB, 2.93)
    d0 = min(S["DOOR"])
    for side in (1, -1):
        sabord(m, cs, "sabord_%s" % cb.sn(side), side, XW, (d0 + ZRA) / 2, 1.7, 2.14, hw=0.23)


def interieur(m, S, cs, B):
    """Cabine du capitaine : table a cartes (carte, boussole, longue-vue, chandelle vanilla) et carte marine encadree
    au mur (flanc gauche) ; tonneau de rhum debout surmonte d'un tonneau vanilla dans l'angle arriere gauche ;
    tonneaux de rhum couches a robinet sur leur chantier et etagere a bouteilles (angle arriere droit) ; tonnelet
    du butin portant une bourse ouverte pleine de pieces d'or et filet de peche a flotteurs au mur (flanc droit) ;
    bouteilles, crane et chandelle sur les etageres avant (1.44 : plus de coffre au tresor)."""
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
    # 1.44 : tonnelet du butin (a la place du coffre au tresor) : bourse de toile ouverte pleine de pieces d'or sur
    # le fond, deux tas de pieces a cote (poses sur le fond, engages de 2 cm)
    cb.barrel(m, cs, "tonnelet_butin", (-0.71, YF - 0.02, -1.0), 0.17, 0.4, hoops="trim_s")
    yt = YF - 0.02 + 0.4
    m.box(cs, "bourse", -0.8, yt - 0.02, -1.1, -0.64, yt + 0.13, -0.95, {"all": "linen", "+y": "pieces"})
    m.box(cs, "bourse_col", -0.82, yt + 0.1, -1.12, -0.62, yt + 0.16, -0.93, "linen")
    m.box(cs, "bourse_lien", -0.83, yt + 0.08, -1.13, -0.61, yt + 0.11, -0.92, "rope_h")
    m.box(cs, "butin_tas", -0.68, yt - 0.02, -0.92, -0.58, yt + 0.03, -0.86, "pieces")
    m.box(cs, "butin_tas_b", -0.83, yt - 0.02, -0.93, -0.75, yt + 0.04, -0.87, "pieces")
    # filet de peche a flotteurs au mur
    cl.hang(m, cs, "cut_filet", (-0.995, 2.88, -0.95), 0.72, 0.62, (1, 0, 0), "cut_filet")
    for k, zz in enumerate((-1.24, -0.95, -0.66)):
        m.box(cs, "filet_flotteur_%d" % k, -1.04, 2.83, zz - 0.035, -0.95, 2.9, zz + 0.035, "crate")
    # --- dessus des etageres avant : bouteilles (gauche), crane a chandelle (droite)
    for k, (xx, zz) in enumerate(((0.62, 1.13), (0.72, 1.18), (0.84, 1.14))):
        bouteille(m, cs, "etagere_dessus_bouteille_%d" % k, (xx, 2.42, zz))
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (-0.74, 2.42 + 0.5 * 0.36, 1.16), 0.36,
                              rot=(0.0, -90.0, 0.0)))
    atts.append(cb.attachment("caisse", "minecraft:candle", (-0.74, 2.6 + 0.25, 1.16), 0.5,
                              state={"candles": "1", "lit": "true"}, light="chaude"))


def build():
    S = cb.spec()
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_crane, panel_ornament=orn_rose)
    o = dict(
        panel="bordage", gable_mat="bordage", frieze_mat="bordage", skirt_mat="bordage",
        roof_mat={"all": "canvas_in", "+y": "toile_noire", "-y": "canvas_in"},
        rib_mat={"all": "iron_s", "+y": "trim_s"}, valance_mat="cut_lambrequin_rouge", luggage=LUGGAGE,
        lash_mat="chain", lug_band="trim_s", lug_lock="trim_s", bracket_mat="iron_s",
        lantern_att=dict(item="minecraft:lantern", fallback=None, light="chaude"),
        wheel_kw=dict(cap_mat="trim_s"), shaft_rise=0.51, lantern_y=2.78,
        # 1.43 : porte arriere et interieur
        door_deco=porte_deco, interior_fn=interieur, hinge_mat="iron_s", handle_mat="trim_s", rose_mat="trim_s",
    )
    B = cb.build(m, S, o)
    marine(m, S, B["caisse"])
    X = {"particles": [], "anchors": {}}
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_bois", "corsaire", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
