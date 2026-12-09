"""caravane_chasseur_dragons (1.42.0, caravane 10) : Caravane des chasseurs de dragons.

Une roulotte de chasseurs sur la structure commune massive (caravane_base_b) : bois tres sombre a FERRURES DE FER
NOIRCI (planches cerclees de bandes rivetees), panneaux et frontons tendus de PEAUX D'ECAILLES rouge sombre, toit de
TOILE ROUGE PROFOND a arceaux de fer, lambrequins rouges a DENTS d'os, rideaux et coussins rouges, fenetres rougeoyant
comme des braises. A l'avant du toit, sur un socle cercle de fer, un grand CRANE DE DRAGON : machoire entrouverte et
crocs, braises dans la gueule, orbites ou luisent deux braises, arcades, pommettes, crete et deux grandes CORNES
recourbees vers l'arriere. Medaillons au crane de dragon (1.44 : plus de bannieres ni de mat a fanion). Trophees :
os longs croises et griffes sur le flanc gauche, cage thoracique sur le flanc droit, long HARPON de chasse range sur le flanc droit, ARBALETE LOURDE sur son affut au
milieu du toit, os longs arrimes le long des rives. BRASERO suspendu a l'arriere (os lanterne_6, braises et flammes
lumineuses, particules de braises), braises aussi dans la gueule du crane. Lanternes : six LANTERNES vanilla (pieces
rapportees, lumiere chaude) aux potences de fer forge a fleurons d'os. Pieces rapportees avec repli vanilla : tete de
dragon (trophee), cranes de squelette sur les pommeaux du perron, bloc d'os, tonneau, marmite de Farmer's Delight
(repli : chaudron), botte de paille (repli : botte de foin), corde (repli : chaine de fer), chaine de fer.

    python3 tools/caravanes_b/generate_caravane_chasseur_dragons.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402
import deco_b as dk  # noqa: E402

NAME = "caravane_chasseur_dragons"
P = cl.P
V = cl.V
rgb, mix, shade = cl.rgb, cl.mix, cl.shade

PALETTE = dict(
    wood="402a1a", wood_l="664630", wood_d="24180e", wood_h="8c6640", wood_dd="100a06", wood_g="2e2a24",
    crate="54402a", crate_l="74583a", crate_d="302214",
    # peaux d'ecailles (panneaux encadres), garnitures de fer noirci
    pan="5a1c14", pan_l="8a3420", pan_d="34100a", pan_dd="1a0604",
    sca="6e2216", sca_l="a8422a", sca_d="3a0e08", sca_h="d8784a", sca_dd="1c0604",
    trim="403c38", trim_l="7a736a", trim_d="1c1a18", trim_h="a89e90",
    iron="34312e", iron_l="5e5a54", iron_d="181614", iron_h="8e877c",
    cur="8e1612", cur_l="b82a20", cur_d="500a08",
    can="7e1812", can_l="a42c20", can_d="500e0a", can_dd="2a0605",
    ban="9a1a14", ban_l="c4322a", ban_d="5e0e0a", ban_dd="2a0505",
    emb="181010", emb_l="3a2622", emb_d="080404",
    fr="b8863a", fr_l="e4b864", fr_d="6a4618",
    win="ff8a34", win_l="ffd890", win_d="b03a10",
    gl="ffc060", g="ff7420", gd="b82c08", gw="fff0c0",
    leather="4a2818", leather_l="6a3c24", leather_d="2a160a",
    bone="dcd0b0", bone_l="f4ead0", bone_d="a09276", bone_dd="5e5440",
    horn="3e3228", horn_l="6e5a44", horn_d="1a140e",
    coal="2a0e08", coal_l="ff9a30", coal_d="120604",
)


# ---------------------------------------------------------------- peintres du theme
def p_planches_ferrees(p):
    """Planches verticales de bois sombre (8 px), joints, grain, nœuds ; bande de fer noirci rivetee tous les 32 px."""
    w, h = p.w, p.h
    rng = p.rng
    knots = [(rng.randint(0, w), rng.randint(0, h)) for _ in range(5)]
    for j in range(h):
        for i in range(w):
            col = i // 8
            tone = shade(V["wood"], 1.0 + 0.1 * (((col * 7) % 5) - 2) / 2)
            g = math.sin(j * 0.21 + col * 2.3 + math.sin(i * 0.9 + col) * 1.4)
            c = mix(tone, V["wood_l"] if g > 0 else V["wood_d"], abs(g) * 0.35)
            for kx, ky in knots:
                if (i - kx) ** 2 + ((j - ky) * 0.6) ** 2 < 3.0:
                    c = V["wood_dd"]
            if i % 8 == 7:
                c = V["wood_dd"]
            elif i % 8 == 0:
                c = mix(c, V["wood_l"], 0.25)
            jj = j % 32
            if 12 <= jj <= 17:
                c = V["iron"] if 13 <= jj <= 16 else V["iron_d"]
                if jj == 13:
                    c = V["iron_l"]
                if jj in (14, 15) and i % 8 in (3, 4):
                    c = V["iron_h"] if jj == 14 else V["iron_d"]
            p.put(i, j, p.jit(c, 3))


def p_ecailles(p):
    """Peau d'ecailles de dragon (haute definition) : ecailles en demi-lune de 8 px decalees d'une rangee a l'autre,
    degrade sombre -> clair vers le bord libre, liseré sombre, reflet, quelques ecailles plus claires."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            row = j // 6
            off = 4 if row % 2 else 0
            cx = ((i + off) // 8) * 8 + 4 - off
            cy = row * 6
            dx = (i + 0.5 - cx) / 4.6
            dy = (j + 0.5 - cy) / 6.0
            r = math.hypot(dx, dy)
            k = ((i + off) // 8 * 7 + row * 3) % 11
            base = V["sca_l"] if k == 0 else V["sca"]
            c = mix(V["sca_d"], base, min(1.0, 0.25 + dy * 0.9))
            if r > 0.88:
                c = V["sca_dd"]
            elif r > 0.72:
                c = mix(c, V["sca_d"], 0.6)
            if 0.25 < dy < 0.5 and -0.45 < dx < -0.1:
                c = mix(c, V["sca_h"], 0.45)
            p.put(i, j, p.jit(c, 3))


p_ecailles.hires = True


def p_cut_lambrequin_dents(p):
    """Lambrequin rouge : bande de fer noirci rivetee en haut, drap rouge a plis, bas en dents d'os pointues
    (decoupe)."""
    w, h = p.w, p.h
    p.clear_all(V["cur_d"])
    for i in range(w):
        t = abs(((i % 8) + 0.5) - 4.0) / 4.0
        L = int(round(h - 1 - 4.0 * t))
        for j in range(L + 1):
            f = math.sin(i * 0.8) * 0.5 + 0.5
            c = mix(V["cur_d"], V["cur_l"], 0.25 + 0.4 * f)
            if j < 2:
                c = V["trim_l"] if (j == 0 and i % 4 == 1) else (V["trim"] if j == 0 else V["trim_d"])
            elif j == 2:
                c = mix(V["cur_d"], V["can_dd"], 0.5)
            elif j >= L - 2 and j >= h - 5:
                c = V["bone_l"] if j == L - 2 else (V["bone"] if j < L else V["bone_d"])
            p.put(i, j, p.jit(c, 3))


DRAGON = [
    "X......................X",
    "XX.......X....X.......XX",
    "XmX......XX..XX......XmX",
    "XmmX......XXXX......XmmX",
    "XmmmX....XXXXXX....XmmmX",
    "XmmmmX...XoXXoX...XmmmmX",
    "XmXmmmX...XXXX...XmmmXmX",
    "XmmXmmmX..XttX..XmmmXmmX",
    "XmmmXmmmX..XX..XmmmXmmmX",
    "XmmmmXmmmXXXXXXmmmXmmmmX",
    ".mmm.mmXmmXXXXmmXmm.mmm.",
    "..m...m..mXXXXm..m...m..",
    "..........XXXX..........",
    ".........XXXXXX.........",
    "........XX.XX.XX........",
    ".......XX..XX..XX.......",
    "......X....XX....X......",
    "...........XX...........",
    "............XX..........",
    ".............XX.........",
    "..............XX...X....",
    "...............XX.XX....",
    "................XXX.....",
    "...............XXXXX....",
]

SKULL = [
    "X......X",
    "XX....XX",
    ".XXXXXX.",
    "XXoXXoXX",
    ".XXXXXX.",
    "..XttX..",
    "..XXXX..",
    "...XX...",
]


def emblem_dragon(p, cx, cy, s, small=False):
    """Dragon noir aux ailes deployees (yeux de braise, crocs d'os) cerne d'ocre ; en petit, crane de dragon cornu
    couleur d'os aux orbites de braise."""
    art = SKULL if small else DRAGON
    n = len(art[0])
    k = max(1, int(round(2.0 * s / n)))
    x0 = int(round(cx - n * k / 2))
    y0 = int(round(cy - len(art) * k / 2))
    if small:
        cols = {"X": V["bone"], "o": V["g"], "t": V["ban_dd"]}
    else:
        cols = {"X": V["emb"], "m": mix(V["emb"], V["ban_dd"], 0.55), "o": V["gl"], "t": V["bone_l"]}
    drawn = set()
    for r, line in enumerate(art):
        for q, ch in enumerate(line):
            if ch == ".":
                continue
            for a in range(k):
                for b in range(k):
                    i, j = x0 + q * k + a, y0 + r * k + b
                    if p.alpha(i, j):
                        c = cols[ch]
                        if ch == "X" and not small and b == 0 and (q + r) % 3 == 0:
                            c = V["emb_l"]
                        p.put(i, j, c)
                        drawn.add((i, j))
    if small:
        return
    for (i, j) in list(drawn):
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if q not in drawn and p.alpha(*q):
                p.put(q[0], q[1], V["fr_d"])
                drawn.add(q)


def p_os(p):
    """Os : ivoire patine, fissures fines, ombre sur les bords, taches brunes."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            e = min(i, j, w - 1 - i, h - 1 - j)
            c = mix(V["bone_d"], V["bone"], min(1.0, 0.45 + e * 0.22))
            if (i * 3 + j * 5) % 23 == 0:
                c = V["bone_l"]
            p.put(i, j, p.jit(c, 4))
    for _ in range(3):
        x, y = rng.randint(1, w - 1), rng.randint(1, h - 1)
        for t in range(rng.randint(2, 5)):
            p.put(x, y, V["bone_dd"])
            x += rng.randint(-1, 2)
            y += 1
    for _ in range(4):
        p.put(rng.randint(0, w), rng.randint(0, h), mix(V["bone_d"], V["leather"], 0.5))


def p_glow_braise(p):
    """Lit de braises : charbons sombres, fentes incandescentes orange et jaunes."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            v = math.sin(i * 1.3 + math.sin(j * 0.9) * 2.0) * math.sin(j * 1.1 + math.cos(i * 0.7) * 1.7)
            c = mix(V["coal_d"], V["coal"], 0.5 + 0.5 * v)
            if abs(v) < 0.18:
                c = mix(V["g"], V["gl"], 1.0 - abs(v) / 0.18)
            elif abs(v) < 0.32:
                c = mix(V["gd"], V["g"], (0.32 - abs(v)) / 0.14)
            p.put(i, j, p.jit(c, 4))
    for _ in range(6):
        p.put(rng.randint(0, w), rng.randint(0, h), V["gw"])


def p_cut_flamme(p):
    """Langue de flamme (decoupe) : bord rouge, corps orange, coeur jaune pale."""
    w, h = p.w, p.h
    p.clear_all(V["gd"])
    for j in range(h):
        y = 1.0 - (j + 0.5) / h               # 0 en bas, 1 en haut
        half = (w / 2) * (1.0 - y ** 1.4) * (0.9 + 0.1 * math.sin(y * 9))
        for i in range(w):
            d = abs(i + 0.5 - w / 2 - math.sin(y * 5.0) * y * 1.2)
            if d > half:
                continue
            t = d / max(half, 0.01)
            c = mix(V["gw"], V["gl"], min(1.0, t * 1.6 + y * 0.5))
            if t > 0.55:
                c = mix(V["g"], V["gd"], (t - 0.55) / 0.45)
            p.put(i, j, c)


EXTRA = {
    "planches_ferrees": (64, 64, p_planches_ferrees), "ecailles": (64, 64, p_ecailles),
    "cut_lambrequin_dents": (32, 10, p_cut_lambrequin_dents),
    "os": (16, 16, p_os), "bone_s": (8, 8, cl.p_metal_s("bone", "bone_l", "bone_d")),
    "horn_s": (8, 8, cl.p_metal_s("horn", "horn_l", "horn_d")),
    "orbite": (8, 8, cl.p_flat("emb_d", "emb", "emb_d")),
    "glow_braise": (16, 16, p_glow_braise), "cut_flamme": (8, 16, p_cut_flamme),
    "hampe": (16, 8, cl.p_flat("crate_l", "wood_h", "crate")),
}


# ---------------------------------------------------------------- petites formes
def corne(m, bone, name, base, direction, L, w0, segs=4, curl=(0.0, -0.25, 0.0), mats=None, taper=0.2):
    """Corne recourbee : segments de plus en plus fins, chacun engage dans le precedent ; les derniers segments en
    corne sombre (pointe)."""
    p = np.array(base, float)
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    cu = np.array(curl, float)
    mats = mats or ["bone_s"] * (segs - 1) + ["horn_s"]
    for i in range(segs):
        w = w0 * (1.0 - taper * i)
        q = p + d * (L / segs)
        cl.rod(m, bone, "%s_%d" % (name, i), p - d * (max(0.065, 0.9 * w) if i else 0.0), q, w=w, mat=mats[i], end=mats[i])
        p = q
        d = d + cu
        d /= np.linalg.norm(d)
    return p


def os_long(m, bone, name, a, b, w=0.06, frame=None):
    """Os long (femur) de a a b : diaphyse et, a chaque bout, une epiphyse double (deux noeuds decales)."""
    a, b = np.array(a, float), np.array(b, float)
    if frame is not None:
        a, b = frame.apply(a), frame.apply(b)
    _bx, fr, L = cl.rod(m, bone, name, a, b, w=w, mat="os", end="bone_s")
    c = (a + b) / 2
    for k, s in enumerate((-1, 1)):
        e = c[0] + s * (L / 2 - 0.04)
        m.box(bone, "%s_bout_%d_a" % (name, k), e - 0.045, c[1] + w * 0.05, c[2] - w * 0.62, e + 0.045,
              c[1] + w * 1.12, c[2] + w * 0.62, "bone_s", frame=fr)
        m.box(bone, "%s_bout_%d_b" % (name, k), e - 0.035 + s * 0.012, c[1] - w * 1.08, c[2] - w * 0.7,
              e + 0.035 + s * 0.012, c[1] + w * 0.12, c[2] + w * 0.7, "bone_s", frame=fr)


# ---------------------------------------------------------------- le crane de dragon
def dragon_skull(m, S, cs, X):
    """Grand crane de dragon sur un socle cercle de fer, a l'avant du toit (face vers +z)."""
    yb = S["YC"] + 0.24                       # dessus du socle
    zs0, zs1 = 1.3, 1.64
    ys0 = cb.roof_y(S, 0.31) - 0.05
    m.box(cs, "crane_socle", -0.3, ys0, zs0, 0.3, yb, zs1, {"all": "beam_v", "+y": "end", "-y": "end"})
    m.box(cs, "crane_socle_cercle", -0.325, yb - 0.11, zs0 - 0.025, 0.325, yb - 0.05, zs1 + 0.025, "iron_s")
    m.box(cs, "crane_socle_plateau", -0.34, yb - 0.035, zs0 - 0.04, 0.34, yb + 0.02, zs1 + 0.04,
          {"all": "beam_h", "+z": "end", "-z": "end"})
    y0 = yb + 0.0
    # boite cranienne, dome, crete
    m.box(cs, "crane", -0.25, y0, 1.32, 0.25, y0 + 0.4, 1.8, "os")
    m.box(cs, "crane_dome", -0.19, y0 + 0.37, 1.37, 0.19, y0 + 0.47, 1.74, "os")
    for i, z in enumerate((1.46, 1.64)):
        dk.shard(m, cs, "crane_crete_%d" % i, (0.0, y0 + 0.45, z), 0.13 - 0.02 * i, 0.05, ax=-35.0, mat="bone_s",
                 sink=0.04)
    # arcades, orbites aux braises, pommettes
    for side in (1, -1):
        sn = cb.sn(side)
        a0, a1 = cb.xs(side, 0.05, 0.29)
        m.box(cs, "crane_arcade_%s" % sn, a0, y0 + 0.29, 1.66, a1, y0 + 0.37, 1.87, "bone_s")
        o0, o1 = cb.xs(side, 0.075, 0.215)
        m.box(cs, "crane_orbite_%s" % sn, o0, y0 + 0.17, 1.78, o1, y0 + 0.295, 1.825, "orbite")
        g0, g1 = cb.xs(side, 0.105, 0.185)
        m.box(cs, "glow_crane_oeil_%s" % sn, g0, y0 + 0.195, 1.8, g1, y0 + 0.265, 1.845, "glow_braise")
        p0, p1 = cb.xs(side, 0.21, 0.31)
        m.box(cs, "crane_pommette_%s" % sn, p0, y0 + 0.06, 1.46, p1, y0 + 0.18, 1.86, "bone_s")
    # museau, arete, naseaux
    m.box(cs, "crane_museau", -0.15, y0 + 0.09, 1.78, 0.15, y0 + 0.245, 2.3, "os")
    m.box(cs, "crane_museau_arete", -0.1, y0 + 0.225, 1.82, 0.1, y0 + 0.295, 2.2, "bone_s")
    for side in (1, -1):
        n0, n1 = cb.xs(side, 0.035, 0.105)
        m.box(cs, "crane_naseau_%s" % cb.sn(side), n0, y0 + 0.15, 2.28, n1, y0 + 0.21, 2.325, "orbite")
    # crocs du haut (le plus long a l'avant)
    for side in (1, -1):
        for i, (z, L) in enumerate(((1.95, 0.08), (2.24, 0.15))):
            t0, t1 = cb.xs(side, 0.095, 0.135)
            m.box(cs, "crane_croc_%s_%d" % (cb.sn(side), i), t0, y0 + 0.11 - L, z - 0.02, t1, y0 + 0.11, z + 0.02,
                  "bone_s")
    # machoire entrouverte (repere tourne autour de la charniere), braises dans la gueule
    fr = cl.Frame((0.0, y0 + 0.05, 1.56), cl._rx(9.0))
    for side in (1, -1):
        r0, r1 = cb.xs(side, 0.095, 0.165)
        m.box(cs, "crane_machoire_%s" % cb.sn(side), r0, y0 - 0.02, 1.5, r1, y0 + 0.07, 2.2, "os", frame=fr)
        for i, z in enumerate((1.9, 2.1)):
            t0, t1 = cb.xs(side, 0.11, 0.145)
            m.box(cs, "crane_dent_%s_%d" % (cb.sn(side), i), t0, y0 + 0.05, z - 0.018, t1, y0 + 0.1,
                  z + 0.018, "bone_s", frame=fr)
    m.box(cs, "crane_machoire_fond", -0.12, y0 - 0.015, 1.62, 0.12, y0 + 0.02, 2.14, "os", frame=fr)
    # gueule emplie de braises (du plancher de la machoire au palais : on ne voit pas au travers)
    m.box(cs, "glow_crane_braises", -0.075, y0 + 0.0, 1.64, 0.075, y0 + 0.24, 2.24, "glow_braise", frame=fr)
    m.box(cs, "crane_menton", -0.12, y0 - 0.03, 2.12, 0.12, y0 + 0.06, 2.22, "bone_s", frame=fr)
    # grandes cornes recourbees vers l'arriere, petites cornes des joues
    for side in (1, -1):
        sn = cb.sn(side)
        corne(m, cs, "crane_corne_%s" % sn, (side * 0.17, y0 + 0.36, 1.42), (side * 0.32, 0.6, -0.72), 1.05, 0.14,
              segs=4, curl=(0.0, -0.3, 0.02))
        corne(m, cs, "crane_corne_joue_%s" % sn, (side * 0.27, y0 + 0.14, 1.5), (side * 0.62, 0.18, -0.78), 0.4,
              0.075, segs=2, curl=(0.0, 0.0, 0.0), mats=["bone_s", "horn_s"])
    X["particles"].append({"pos": [0.0, round(y0 + 0.08, 3), 2.12], "kind": "braises", "rate": 1})


# ---------------------------------------------------------------- trophees des flancs
def plaque(m, cs, name, side, S, zc, y0, y1, w):
    """Ecu de bois sombre cercle de fer cloue sur un panneau arriere du flanc."""
    XW = S["XW"]
    a0, a1 = cb.xs(side, XW + 0.03, XW + 0.1)
    m.box(cs, name, a0, y0, zc - w / 2, a1, y1, zc + w / 2, {"all": "beam_v", ("+x" if side > 0 else "-x"):
                                                             "planches_ferrees"})
    b0, b1 = cb.xs(side, XW + 0.02, XW + 0.12)
    m.box(cs, name + "_cercle_h", b0, y1 - 0.06, zc - w / 2 - 0.02, b1, y1 - 0.01, zc + w / 2 + 0.02, "iron_s")
    m.box(cs, name + "_cercle_b", b0, y0 + 0.01, zc - w / 2 - 0.02, b1, y0 + 0.06, zc + w / 2 + 0.02, "iron_s")
    return side * (XW + 0.1)


def trophies(m, S, cs, B):
    XW = S["XW"]
    zc = (S["ZRA"] + S["ZB"]) / 2
    # flanc gauche : os longs croises sur l'ecu, trois griffes pendues a une laniere
    side = 1
    xf = plaque(m, cs, "trophee_g", side, S, zc, 1.98, 2.62, 0.56)
    for i, s in enumerate((1, -1)):
        x = xf + 0.018 + 0.026 * i
        os_long(m, cs, "trophee_g_os_%d" % i, (x, 2.06, zc - s * 0.3), (x, 2.56, zc + s * 0.3), w=0.055)
    m.box(cs, "trophee_g_laniere", xf - 0.01, 1.93, zc - 0.22, xf + 0.035, 2.0, zc + 0.22, "leather")
    for i, dz in enumerate((-0.15, 0.0, 0.15)):
        x = xf + 0.012
        L = 0.2 if i == 1 else 0.15
        corne(m, cs, "trophee_g_griffe_%d" % i, (x, 1.97, zc + dz), (0.35, -1.0, 0.0), L, 0.045, segs=2,
              curl=(0.7, 0.2, 0.0), mats=["bone_s", "horn_s"], taper=0.3)
    # corde (repli : chaine de fer) qui pend du crochet sous la corniche jusqu'a l'ecu
    hx = side * (XW + 0.075)
    m.box(cs, "trophee_g_crochet", hx - 0.03, 2.74, zc - 0.03, hx + 0.03, 2.8, zc + 0.03, "iron_s")
    B["atts"].append(cb.attachment("caisse", "farmersdelight:rope", (hx, 2.7, zc), 0.25,
                                   fallback="minecraft:iron_chain"))
    # flanc droit : cage thoracique (colonne et quatre paires de cotes) sur l'ecu
    side = -1
    xf = plaque(m, cs, "trophee_d", side, S, zc, 1.98, 2.62, 0.56)
    m.box(cs, "trophee_d_colonne", xf - 0.04, 2.07, zc - 0.03, xf + 0.05, 2.53, zc + 0.03, "bone_s")
    for i, y in enumerate((2.47, 2.37, 2.27, 2.17)):
        for s in (1, -1):
            L = 0.24 - 0.025 * i
            a = (xf, y, zc + s * 0.012)
            b = (xf, y - 0.1, zc + s * L)
            cl.rod(m, cs, "trophee_d_cote_%d_%s" % (i, "a" if s > 0 else "b"), a, b, w=0.04, mat="bone_s",
                   end="bone_s", d=0.04)
    hx = side * (XW + 0.075)
    m.box(cs, "trophee_d_crochet", hx - 0.03, 2.74, zc - 0.03, hx + 0.03, 2.8, zc + 0.03, "iron_s")
    B["atts"].append(cb.attachment("caisse", "minecraft:iron_chain", (hx, 2.7, zc), 0.25))


def ecus_ecailles(m, S, cs):
    """1.48 (deuxieme passe) : piece-signature visible de profil. Sur le panneau d0..ZRA de chaque flanc, un ecu en
    losange d'ecailles de dragon cercle d'os, une corne d'os en umbo, et deux lances de chasse croisees
    derriere (hampes claires, fers d'acier plats). Couches en x espacees d'au moins 2 cm (rien de coplanaire)."""
    XW = S["XW"]
    zc = (min(S["DOOR"]) + S["ZRA"]) / 2
    yc = 2.32
    for side in (1, -1):
        sn = cb.sn(side)
        for k, s in enumerate((1, -1)):
            xl = side * (XW + 0.0875 + 0.0175 * k)
            a = np.array([xl, 1.84, zc - s * 0.3])
            b = np.array([xl, 2.72, zc + s * 0.3])
            u = (b - a) / np.linalg.norm(b - a)
            cl.rod(m, cs, "lance_%s_%d_hampe" % (sn, k), a, b, w=0.04, mat="hampe", end="end", d=0.035)
            cl.rod(m, cs, "lance_%s_%d_fer" % (sn, k), b - u * 0.03, b + u * 0.16, w=0.09, mat="steel_s",
                   end="steel_s", d=0.068)
        fr = cl.Frame((side * XW, yc, zc), cl._rx(45.0))
        h = 0.25
        a0, a1 = cb.xs(side, XW + 0.145, XW + 0.18)
        m.box(cs, "ecu_%s_cercle" % sn, a0, yc - h, zc - h, a1, yc + h, zc + h, "bone_s", frame=fr)
        h = 0.215
        b0, b1 = cb.xs(side, XW + 0.2, XW + 0.24)
        m.box(cs, "ecu_%s" % sn, b0, yc - h, zc - h, b1, yc + h, zc + h,
              {"all": "iron_s", ("+x" if side > 0 else "-x"): "ecailles"}, frame=fr)
        c0, c1 = cb.xs(side, XW + 0.215, XW + 0.27)
        m.box(cs, "ecu_%s_umbo" % sn, c0, yc - 0.065, zc - 0.065, c1, yc + 0.065, zc + 0.065, "iron_s")
        corne(m, cs, "ecu_%s_corne" % sn, (side * (XW + 0.255), yc, zc), (side, 0.3, 0.0), 0.22, 0.075, segs=2,
              curl=(0.0, 0.25, 0.0), mats=["bone_s", "horn_s"], taper=0.3)


def harpoon(m, S, cs):
    """Long harpon de chasse range sur le flanc droit, sous les fenetres : hampe claire, douille, fer en losange,
    deux barbes, corde enroulee ; pose sur trois crochets de fer (repere a peine incline : aucune face parallele aux
    parois)."""
    XW = S["XW"]
    x = -(XW + 0.165)
    y = S["YF"] + 0.255
    z0, z1 = -2.05, 1.05
    zc = (z0 + z1) / 2
    hf = cl.Frame((x, y, zc), cl.rot(x=-0.9, y=0.7))
    w = 0.0275
    m.box(cs, "harpon_hampe", x - w, y - w, z0, x + w, y + w, z1, {"all": "hampe", "+z": "end", "-z": "end"},
          frame=hf)
    m.box(cs, "harpon_douille", x - 0.04, y - 0.04, z1 - 0.02, x + 0.04, y + 0.04, z1 + 0.12, "iron_s", frame=hf)
    zf = z1 + 0.2
    fr = cl.Frame((x, y, zf), cl._rx(45.0), parent=hf)
    m.box(cs, "harpon_fer", x - 0.018, y - 0.075, zf - 0.075, x + 0.018, y + 0.075, zf + 0.075, "steel_s", frame=fr)
    for k, sg in enumerate((1, -1)):
        bf = cl.Frame((x, y + sg * 0.07, z1 + 0.15), cl._rx(sg * 35.0), parent=hf)
        m.box(cs, "harpon_barbe_%d" % k, x - 0.014, y + sg * 0.07 - 0.022, z1 + 0.07, x + 0.014, y + sg * 0.07 + 0.022,
              z1 + 0.23, "steel_s", frame=bf)
    for i, zz in enumerate((-1.55,)):
        m.box(cs, "harpon_corde_%d" % i, x - 0.05, y - 0.05, zz, x + 0.05, y + 0.05, zz + 0.2, "rope_h", frame=hf)
    for i, zz in enumerate((-1.85, -0.35, 0.75)):
        q = hf.apply((x, y - w, zz))
        a0, a1 = cb.xs(-1, XW - 0.02, -q[0] + 0.06)
        m.box(cs, "harpon_crochet_%d" % i, a0, q[1] - 0.045, zz - 0.03, a1, q[1] + 0.008, zz + 0.03, "iron_s")
        b0, b1 = cb.xs(-1, -q[0] + 0.045, -q[0] + 0.08)
        m.box(cs, "harpon_crochet_%d_bec" % i, b0, q[1] - 0.045, zz - 0.03, b1, q[1] + 0.07, zz + 0.03, "iron_s")


# ---------------------------------------------------------------- 1.48 : epines dorsales et serres sur le toit
def epines_serres(m, S, cs):
    """Le toit en dos de dragon (1.48) : une grande epine d'os recourbee vers l'arriere sur les embouts des arceaux
    (sauf l'arceau avant, sous le crane ; os puis pointe de corne sombre), et aux quatre coins des rives une serre
    de trois griffes qui agrippe le bord du toit (phalange d'os, griffes recourbees vers le bas par-dessus
    l'avant-toit)."""
    XR, YR = S["XR"], S["YR"]
    for k, zz in enumerate(S["RIBS"][:-1]):       # pas sur l'arceau avant : le crane y regne
        for side in (1, -1):
            corne(m, cs, "epine_%d_%s" % (k, cb.sn(side)), (side * (XR + 0.02), YR + 0.08, zz),
                  (side * 0.3, 1.0, -0.15), 0.46, 0.1, segs=3, curl=(0.0, -0.12, -0.28),
                  mats=["bone_s", "bone_s", "horn_s"], taper=0.28)
    for k, zr in enumerate((S["ZRF"] - 0.1, S["ZRB"] + 0.1)):
        for side in (1, -1):
            nm = "serre_%d_%s" % (k, cb.sn(side))
            x0, x1 = cb.xs(side, XR - 0.2, XR - 0.02)
            m.box(cs, nm + "_phalange", x0, YR + 0.02, zr - 0.09, x1, YR + 0.13, zr + 0.09, "bone_s",
                  frame=cl.Frame((side * (XR - 0.11), YR + 0.075, zr), cl._rz(side * 14.0)))
            for i, dz in enumerate((-0.07, 0.0, 0.07)):
                corne(m, cs, "%s_griffe_%d" % (nm, i), (side * (XR - 0.06), YR + 0.09, zr + dz),
                      (side * 1.0, 0.15, dz * 2.0), 0.24 if i == 1 else 0.2, 0.05, segs=3,
                      curl=(0.0, -0.55, 0.0), mats=["bone_s", "horn_s", "horn_s"], taper=0.3)


# ---------------------------------------------------------------- chargement du toit
def _arbalete(pl, it, o, base):
    """Arbalete lourde sur son affut, couchee le long de z (carreau vers l'arriere) : affut, fut, arc de fer, corde,
    carreau a fer de lance."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    z0, z1 = it["z"]
    pl.box("affut", x0 - 0.17, base, z0 + 0.12, x0 + 0.17, base + 0.12, z1 - 0.12,
           {"all": "beam_h", "+z": "end", "-z": "end"})
    yf = base + 0.1
    pl.box("fut", x0 - 0.06, yf, z0 + 0.05, x0 + 0.06, yf + 0.1, z1, {"all": "beam_h", "+z": "end", "-z": "end"})
    pl.box("fut_ferrure", x0 - 0.08, yf - 0.01, z0 + 0.22, x0 + 0.08, yf + 0.115, z0 + 0.28, "iron_s")
    za = z0 + 0.16
    m = pl.m
    for s in (1, -1):
        sd = "g" if s > 0 else "d"
        a = pl.world([x0 + s * 0.04, yf + 0.06, za])
        b = pl.world([x0 + s * 0.48, yf + 0.06, za + 0.16])
        cl.rod(m, pl.bone, "%s_arc_%s" % (pl.name, sd), a, b, w=0.05, mat="iron_s", end="iron_s")
        e = pl.world([x0 + s * 0.46, yf + 0.06, za + 0.16])
        f = pl.world([x0 + s * 0.02, yf + 0.06, z1 - 0.2])
        cl.rod(m, pl.bone, "%s_corde_arc_%s" % (pl.name, sd), e, f, w=0.016, mat="rope_h", end="rope_h")
    pl.box("carreau", x0 - 0.017, yf + 0.095, z0 - 0.06, x0 + 0.017, yf + 0.135, z1 - 0.25, "beam_h")
    pl.box("carreau_fer", x0 - 0.035, yf + 0.085, z0 - 0.16, x0 + 0.035, yf + 0.145, z0 - 0.04, "steel_s")
    pl.box("treuil", x0 - 0.12, yf + 0.02, z1 - 0.1, x0 + 0.12, yf + 0.09, z1 - 0.03, "iron_s")
    pl.items.append((x0 - 0.17, x0 + 0.17, z0, z1, yf + 0.14))
    return yf + 0.14


def _os_pile(pl, it, o, base):
    """Fagot d'os longs lies d'une laniere, couche le long de z sur la pente."""
    x0 = pl.P[0] + it.get("dx", 0.0)
    z0, z1 = it["z"]
    for i, (dx, dy, w) in enumerate(((-0.045, 0.0, 0.055), (0.05, 0.035, 0.063))):
        za, zb = z0 + 0.03 * i, z1 - 0.05 * i
        yy = base + dy
        pl.box("os_%d" % i, x0 + dx - w / 2, yy, za + 0.04, x0 + dx + w / 2, yy + w, zb - 0.04,
               {"all": "os", "+z": "bone_s", "-z": "bone_s"})
        for k, ze in enumerate((za, zb)):
            pl.box("os_%d_bout_%d_a" % (i, k), x0 + dx - w * 0.62, yy - 0.006, ze - 0.045, x0 + dx + w * 0.62,
                   yy + w * 0.6, ze + 0.045, "bone_s")
            pl.box("os_%d_bout_%d_b" % (i, k), x0 + dx - w * 0.5, yy + w * 0.45, ze - 0.035 + (0.012 if k else -0.012),
                   x0 + dx + w * 0.5, yy + w * 1.12, ze + 0.035 + (0.012 if k else -0.012), "bone_s")
    zm = (z0 + z1) / 2
    pl.box("laniere", x0 - 0.1, base - 0.01, zm - 0.04, x0 + 0.115, base + 0.12, zm + 0.04, "leather")
    pl.items.append((x0 - 0.1, x0 + 0.11, z0, z1, base + 0.11))
    return base + 0.11


cb.ITEMS["arbalete"] = _arbalete
cb.ITEMS["os_pile"] = _os_pile

LUGGAGE = [
    dict(kind="caisse", x=0.0, z=(-2.62, -2.02), w=0.92, h=0.42, lash=(-2.52,),
         top=[dict(kind="att", item="farmersdelight:cooking_pot", fallback="minecraft:cauldron", scale=0.4,
                   zc=-2.26, dx=0.14, h=0.94)]),
    dict(kind="arbalete", x=0.0, z=(-1.82, -0.8)),
    dict(kind="caisse", x=0.36, z=(-0.62, -0.12), w=0.46, h=0.3,
         top=[dict(kind="att", item="minecraft:dragon_head", fallback="minecraft:skeleton_skull", scale=0.4,
                   zc=-0.37, h=0.5, yaw=270.0)]),
    dict(kind="caisse", x=-0.36, z=(-0.62, -0.12), w=0.46, h=0.3,
         top=[dict(kind="att", item="farmersdelight:straw_bale", fallback="minecraft:hay_block", scale=0.36,
                   zc=-0.37)]),
    dict(kind="sac", x=0.0, z=(0.02, 0.36), w=0.36, h=0.3,
         top=[dict(kind="att", item="minecraft:bone_block", fallback=None, scale=0.26, zc=0.19)]),
    dict(kind="os_pile", x=0.86, z=(-2.3, -0.75)),
    dict(kind="os_pile", x=-0.86, z=(-2.3, -0.75)),
]


# ---------------------------------------------------------------- brasero suspendu a l'arriere
def brazier(m, S, cs, B, X, k=6):
    """Brasero de fer suspendu a une potence au-dessus de la porte arriere (os lanterne_k, pivot au crochet) :
    chaine, couronne a pointes, quatre barreaux, coupe, lit de braises et flammes lumineuses."""
    y = S["YE"] + 0.04
    # 1.43 : a droite de la porte arriere animee (hors du debattement du vantail)
    wall = (-0.68, y, S["ZB"] - 0.02)
    hook = (-0.64, y, S["ZB"] - 0.52)
    cb.scroll_bracket(m, cs, "potence_brasero", wall, hook, {"bracket_mat": "iron_s", "finial_mat": "bone_s"})
    hx, hy, hz = hook
    b = m.bone("lanterne_%d" % k, cs, pivot=hook)
    m.box(b, "brasero_chaine", hx - 0.022, hy - 0.2, hz - 0.022, hx + 0.022, hy + 0.012, hz + 0.022, "chain")
    yt = hy - 0.2
    R = 0.17
    m.box(b, "brasero_anneau", hx - 0.05, yt - 0.03, hz - 0.05, hx + 0.05, yt + 0.02, hz + 0.05, "iron_s")
    yc = yt - 0.05                         # couronne
    m.box(b, "brasero_couronne", hx - R, yc - 0.035, hz - R, hx + R, yc, hz + R, {"all": "iron_s", "+y": None,
                                                                                    "-y": None})
    for i, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        px, pz = hx + sx * (R - 0.02), hz + sz * (R - 0.02)
        m.box(b, "brasero_barreau_%d" % i, px - 0.018, yc - 0.25, pz - 0.018, px + 0.018, yc + 0.05, pz + 0.018,
              "iron_s")
        m.box(b, "brasero_pointe_%d" % i, px - 0.01, yc + 0.05, pz - 0.01, px + 0.01, yc + 0.1, pz + 0.01, "bone_s")
        cl.rope_line(m, b, "brasero_suspente_%d" % i, (hx, yt - 0.01, hz), (px, yc + 0.0, pz), th=0.02, mat="chain")
    yb = yc - 0.22                         # coupe
    cl.cylinder_y(m, b, "brasero_coupe", (hx, yb, hz), R + 0.02, 0.1, "iron", end="iron")
    m.box(b, "glow_brasero_braises", hx - R + 0.03, yb + 0.07, hz - R + 0.03, hx + R - 0.03, yb + 0.14,
          hz + R - 0.03, "glow_braise")
    for i, (dx, dz, h, a) in enumerate(((0.0, 0.0, 0.2, 30.0), (0.05, -0.04, 0.14, 105.0))):
        ar = math.radians(a)
        m.sprite(b, "glow_brasero_flamme_%d" % i, (hx + dx, yb + 0.12 + h / 2, hz + dz), 0.12, h,
                 cl.basis((math.cos(ar), 0, -math.sin(ar)), (0, 1, 0)), "cut_flamme")
    B["lights"].append((hx, yb + 0.2, hz))
    X["particles"].append({"pos": [hx, round(yb + 0.25, 3), hz], "kind": "braises", "rate": 3})


def porch_skulls(S, B):
    """Cranes de squelette (pieces rapportees) sur les pommeaux du perron."""
    yf = S["YF"]
    for side in (1, -1):
        x = side * (S["XW"] - 0.08)
        s = 0.34
        B["atts"].append(cb.attachment("caisse", "minecraft:skeleton_skull", (x, yf + 0.636 + 0.5 * s, S["ZP"] - 0.095),
                                       s, rot=(0.0, 180.0, 0.0)))


# ---------------------------------------------------------------- 1.43 : salle des trophees et porte arriere
# tenture de cuir a fleurons au-dessus du lambris (la peau d'ecailles tendue s'en detache)
EXTRA["lambris"] = (64, 64, cl.p_lambris_f(low="wood", up="leather", rail="fr", up_kind="damas"))
EXTRA["tapis"] = (16, 64, cl.p_tapis_f(field="cur", border="bone", motif="fr", fringe="bone"))
EXTRA["porte_ar"] = (12, 20, cl.p_porte_ar_f(plank="wood", brace="iron", frame="iron"))


def porte_deco(m, pb, d):
    """Decor de la porte arriere (os porte) : ecu en pointe tendu de peau d'ecailles, fasce de fer et umbo d'os au
    milieu du vantail."""
    zo = d["zo"]
    x = (d["x0"] + d["x1"]) / 2 + 0.02
    m.box(pb, "porte_ecu", x - 0.14, 2.0, zo - 0.035, x + 0.14, 2.3, zo + 0.012, {"all": "iron_s", "-z": "ecailles"})
    m.box(pb, "porte_ecu_bas", x - 0.09, 1.9, zo - 0.03, x + 0.09, 2.0, zo + 0.008, {"all": "iron_s", "-z": "ecailles"})
    m.box(pb, "porte_ecu_pointe", x - 0.045, 1.84, zo - 0.025, x + 0.045, 1.9, zo + 0.006, "iron_s")
    m.box(pb, "porte_ecu_fasce", x - 0.165, 2.13, zo - 0.06, x + 0.165, 2.17, zo + 0.012, "iron_s")
    m.box(pb, "porte_ecu_umbo", x - 0.035, 2.11, zo - 0.085, x + 0.035, 2.19, zo - 0.03, "bone_s")


def arbalete_murale(m, cs):
    """Arbalete de chasse accrochee au flanc gauche (paroi de la section 2), couchee le long de z, dessus vers l'allee :
    fut et crosse engages dans la paroi, arc de fer a bouts d'os, etrier, noix et corde, deux chevilles de fer."""
    m.box(cs, "arbalete_m_fut", 0.93, 2.36, -1.22, 1.05, 2.42, -0.72, "beam_h")
    m.box(cs, "arbalete_m_crosse", 0.91, 2.31, -1.33, 1.06, 2.44, -1.22, {"all": "beam_h", "-z": "end"})
    m.box(cs, "arbalete_m_arc", 0.95, 2.08, -0.8, 1.05, 2.7, -0.76, "iron_s")
    for k, (ya, yb) in enumerate(((2.66, 2.72), (2.06, 2.12))):
        m.box(cs, "arbalete_m_bout_%d" % k, 0.93, ya, -0.82, 1.06, yb, -0.74, "bone_s")
    m.box(cs, "arbalete_m_etrier", 0.91, 2.33, -0.72, 1.06, 2.45, -0.66, "iron_s")
    m.box(cs, "arbalete_m_noix", 0.86, 2.365, -1.08, 0.93, 2.415, -0.98, "iron_s")
    # corde (au-dessus du fut, cote allee) : des bouts de l'arc a la noix
    cl.rope_line(m, cs, "arbalete_m_corde_h", (0.895, 2.69, -0.78), (0.895, 2.4, -1.0), th=0.032)
    cl.rope_line(m, cs, "arbalete_m_corde_b", (0.895, 2.09, -0.78), (0.895, 2.38, -1.06), th=0.032)
    for k, zc in enumerate((-1.1, -0.86)):
        m.box(cs, "arbalete_m_cheville_%d" % k, 0.95, 2.31, zc - 0.02, 1.04, 2.36, zc + 0.02, "iron_s")


def trophee_crane(m, cs):
    """Crane de dragon (modele) sur un ecu de planches ferrees, flanc gauche (paroi de la section 3) : boite
    cranienne, dome, museau et arete, yeux de braise, crocs, machoire entrouverte et braises dans la gueule, deux
    cornes."""
    m.box(cs, "trophee_ecu", 0.98, 2.22, -2.15, 1.05, 2.8, -1.65, {"all": "beam_v", "-x": "planches_ferrees"})
    for k, (ya, yb) in enumerate(((2.73, 2.78), (2.24, 2.29))):
        m.box(cs, "trophee_ecu_cercle_%d" % k, 0.96, ya, -2.17, 1.04, yb, -1.63, "iron_s")
    m.box(cs, "trophee_crane", 0.8, 2.32, -2.02, 0.99, 2.58, -1.78, "os")
    m.box(cs, "trophee_crane_dome", 0.84, 2.58, -1.97, 0.99, 2.62, -1.83, "os")
    m.box(cs, "trophee_crane_museau", 0.62, 2.4, -1.96, 0.8, 2.5, -1.84, "os")
    m.box(cs, "trophee_crane_arete", 0.64, 2.5, -1.94, 0.8, 2.54, -1.86, "bone_s")
    for k, (za, zb) in enumerate(((-2.0, -1.96), (-1.84, -1.8))):
        m.box(cs, "glow_trophee_oeil_%d" % k, 0.78, 2.52, za, 0.82, 2.56, zb, "glow_braise")
    for k, (za, zb) in enumerate(((-1.955, -1.924), (-1.876, -1.845))):
        m.box(cs, "trophee_crane_croc_%d" % k, 0.635, 2.32, za, 0.666, 2.4, zb, "bone_s")
    m.box(cs, "trophee_crane_machoire", 0.69, 2.33, -1.95, 0.8, 2.37, -1.85, "os")
    m.box(cs, "glow_trophee_gueule", 0.71, 2.37, -1.93, 0.8, 2.4, -1.87, "glow_braise")
    for k, (zc, s) in enumerate(((-1.97, -1), (-1.83, 1))):
        corne(m, cs, "trophee_corne_%d" % k, (0.9, 2.58, zc), (0.05, 0.55, s * 0.8), 0.3, 0.06, segs=3,
              curl=(0.1, -0.35, 0.0))


def interieur(m, S, cs, B):
    """Salle des trophees : arbalete de chasse accrochee au flanc gauche au-dessus d'un tonnelet de carreaux, crane de
    dragon sur son ecu au-dessus d'une caisse d'ecailles cerclee de fer (bloc d'os vanilla dessus) dans l'angle arriere
    gauche ; peau d'ecailles tendue sur son cadre au flanc droit au-dessus d'un tonneau (crane de squelette vanilla),
    tonneau de lances dans l'angle arriere droit, collier de crocs cloue au mur ; tete de dragon vanilla, ecailles
    eparses et bougies rouges sur les etageres avant (1.44 : plus de coffre)."""
    YF = S["YF"]
    atts = B["atts"]
    # --- flanc gauche : arbalete au mur, tonnelet de carreaux dessous (1.44 : a la place du coffre) ; carreaux
    # debout dans le tonnelet, pointe en bas, empennages alternes (jamais deux faces paralleles voisines)
    arbalete_murale(m, cs)
    cb.barrel(m, cs, "tonnelet_carreaux", (0.75, YF - 0.02, -1.05), 0.15, 0.42)
    yt = YF - 0.02 + 0.42
    for k, (xc, zc, top) in enumerate(((0.7, -1.1, 2.06), (0.8, -1.085, 2.0), (0.72, -0.995, 2.03),
                                       (0.795, -1.0, 2.09))):
        m.box(cs, "carreau_%d" % k, xc - 0.016, yt - 0.12, zc - 0.016, xc + 0.016, top, zc + 0.016, "hampe")
        if k % 2:
            lo, hi = (xc - 0.006, top - 0.11, zc - 0.04), (xc + 0.006, top - 0.01, zc + 0.04)
        else:
            lo, hi = (xc - 0.04, top - 0.11, zc - 0.006), (xc + 0.04, top - 0.01, zc + 0.006)
        m.box(cs, "carreau_%d_empennage" % k, *lo, *hi, "fabric")
    # angle arriere gauche : caisse d'ecailles cerclee de fer, bloc d'os vanilla dessus ; crane de dragon au mur
    m.box(cs, "caisse_ecailles", 0.54, YF - 0.02, -2.18, 0.9, 1.84, -1.82,
          {"all": "planches_ferrees", "+y": "ecailles"})
    for k, yy in enumerate((1.5, 1.72)):
        m.box(cs, "caisse_ecailles_cercle_%d" % k, 0.52, yy, -2.2, 0.92, yy + 0.04, -1.8, "iron_s")
    atts.append(cb.attachment("caisse", "minecraft:bone_block", (0.72, 1.84 + 0.5 * 0.26, -2.0), 0.26))
    trophee_crane(m, cs)
    # --- flanc droit : peau d'ecailles tendue sur son cadre (paroi de la section 2)
    m.box(cs, "peau_tendue", -1.04, 2.2, -1.25, -0.985, 2.8, -0.65, {"all": "leather", "+x": "ecailles"})
    for k, (za, zb) in enumerate(((-1.27, -1.23), (-0.67, -0.63))):
        m.box(cs, "peau_cadre_montant_%d" % k, -0.965, 2.1, za, -0.925, 2.9, zb, "beam_v")
        for j, (ya, yb) in enumerate(((2.1, 2.14), (2.86, 2.9))):
            m.box(cs, "peau_cadre_cheville_%d%d" % (k, j), -1.04, ya, za + 0.005, -0.965, yb, zb - 0.005, "iron_s")
    for k, (ya, yb) in enumerate(((2.16, 2.2), (2.8, 2.84))):
        m.box(cs, "peau_cadre_traverse_%d" % k, -0.945, ya, -1.33, -0.905, yb, -0.57, "beam_h")
    # tonneau sous la peau, crane de squelette vanilla dessus (vers l'allee)
    cb.barrel(m, cs, "tonneau_peau", (-0.74, YF - 0.02, -0.95), 0.16, 0.46)
    atts.append(cb.attachment("caisse", "minecraft:skeleton_skull", (-0.74, YF + 0.44 + 0.5 * 0.34, -0.95), 0.34,
                              rot=(0.0, -90.0, 0.0)))
    # angle arriere droit : tonneau de lances
    cb.barrel(m, cs, "tonneau_lances", (-0.72, YF - 0.02, -2.0), 0.14, 0.44)
    for k, (xc, zc, top) in enumerate(((-0.68, -2.06, 2.62), (-0.77, -1.98, 2.72), (-0.69, -1.93, 2.5))):
        m.box(cs, "lance_%d" % k, xc - 0.02, YF + 0.1, zc - 0.02, xc + 0.02, top - 0.05, zc + 0.02, "hampe")
        m.box(cs, "lance_%d_douille" % k, xc - 0.03, top - 0.05, zc - 0.03, xc + 0.03, top + 0.01, zc + 0.03, "iron_s")
        m.box(cs, "lance_%d_fer" % k, xc - 0.016, top + 0.01, zc - 0.028, xc + 0.016, top + 0.17, zc + 0.028, "steel_s")
        m.box(cs, "lance_%d_pointe" % k, xc - 0.0156, top + 0.17, zc - 0.016, xc + 0.0156, top + 0.22, zc + 0.016,
              "steel_s")
    # collier de crocs cloue au mur (paroi de la section 3), le croc du milieu a pointe de corne
    m.box(cs, "collier_crocs", -1.04, 2.49, -2.04, -0.985, 2.57, -1.56, "leather")
    for k, (za, zb) in enumerate(((-2.02, -1.99), (-1.61, -1.58))):
        m.box(cs, "collier_crocs_clou_%d" % k, -1.04, 2.51, za, -0.965, 2.55, zb, "iron_s")
    # crocs en eventail (orientations toutes differentes : aucune face parallele entre deux crocs voisins)
    crocs = ((-1.96, 0.14, 0.04, -0.17), (-1.88, 0.18, 0.045, -0.08), (-1.8, 0.26, 0.06, 0.0),
             (-1.72, 0.18, 0.045, 0.09), (-1.64, 0.14, 0.04, 0.18))
    for k, (zc, L, w, dz) in enumerate(crocs):
        corne(m, cs, "collier_croc_%d" % k, (-0.995, 2.5, zc), (0.2 + 0.01 * k, -1.0, dz), L, w, segs=2,
              curl=(0.5, 0.1, 0.0), mats=["bone_s", "horn_s" if k == 2 else "bone_s"], taper=0.3)
    # --- dessus des etageres avant : tete de dragon vanilla (gauche) ; ecailles eparses et bougies rouges (droite)
    atts.append(cb.attachment("caisse", "minecraft:dragon_head", (0.74, 2.42 + 0.5 * 0.26, 1.16), 0.26,
                              rot=(0.0, 90.0, 0.0)))
    m.box(cs, "etagere_dessus_ecaille_0", -0.9, 2.42, 1.1, -0.72, 2.452, 1.22, {"all": "leather", "+y": "ecailles"})
    m.box(cs, "etagere_dessus_ecaille_1", -0.86, 2.452, 1.12, -0.74, 2.484, 1.2, {"all": "leather", "+y": "ecailles"})
    atts.append(cb.attachment("caisse", "minecraft:red_candle", (-0.62, 2.42 + 0.25, 1.16), 0.5,
                              "minecraft:candle", state={"candles": "2", "lit": "true"}, light="chaude"))


def build():
    S = cb.spec(RIBS=(-1.6, -0.45, 0.7))
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_dragon)
    o = dict(
        panel="planches_ferrees", panneau="ecailles", panneau_l="ecailles", gable_mat="ecailles",
        frieze_mat="ecailles", roof_mat={"all": "canvas_in", "+y": "canvas", "-y": "canvas_in"},
        rib_mat={"all": "iron_s", "+y": "iron_s"}, valance_mat="cut_lambrequin_dents", luggage=LUGGAGE,
        lash_mat="chain", lug_band="iron_s", lug_lock="iron_s", bracket_mat="iron_s", finial_mat="bone_s",
        stud_mat="iron_s",
        lantern_att=dict(item="minecraft:lantern", fallback=None, light="chaude"),
        wheel_kw=dict(cap_mat="iron_s", inner_band_mat="bone_s"), side_barrel=False, skirt_mat="ecailles",
        # 1.43 : porte arriere et interieur (lanterne du plafond : os lanterne_7, le brasero occupe lanterne_6)
        door_deco=porte_deco, interior_fn=interieur, interior_lantern_k=7, interior_lantern_z=-1.8,
        hinge_mat="iron_s", handle_mat="bone_s",
        rose_mat="iron_s", shelf_back="planches_ferrees",
    )
    B = cb.build(m, S, o)
    cs = B["caisse"]
    X = {"particles": [], "anchors": {}}
    dragon_skull(m, S, cs, X)
    trophies(m, S, cs, B)
    harpoon(m, S, cs)
    epines_serres(m, S, cs)
    ecus_ecailles(m, S, cs)
    brazier(m, S, cs, B, X)
    porch_skulls(S, B)
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_dragon", "chasseur_dragons", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
