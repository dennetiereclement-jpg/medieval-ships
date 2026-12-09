"""caravane_industrielle (1.42.0, caravane 6) : Caravane industrielle.

Structure commune massive (caravane_base_b) habillee de TOLES NOIRES rivetees d'or, toit de tole a arceaux de fer
et embouts de laiton ; sur le faitage une grande CHAUDIERE couchee (cerclages de laiton, berceaux de fer, dome de
vapeur, soupape a contrepoids, sifflet) avec sa boite a fumee et une haute CHEMINEE a l'avant (os cheminee,
emetteur de fumee au sommet), son FOYER a porte rougeoyante a l'arriere, deux ECHAPPEMENTS de cuivre aux coins
arriere (vapeur) et quatre tuyaux de cuivre vers des boites a vannes posees sur la toile (vapeur) ; sous le plancher
du flanc droit un BLOC MOTEUR (deux cylindres, tiges de piston animees piston_0/1, grand engrenage engrenage_x_0 et
pignon engrenage_x_1). Chargement a l'avant : caisse de charbon, ballot de toile, caisse surmontee d'une caisse
de pommes de terre de Farmer's Delight (repli : tonneau), couvertures roulees cerclees de fer.
Lanternes : six vraies LANTERNES DE CUIVRE vanilla (pieces rapportees, lumiere cuivre) pendues aux potences de fer
forge ; deux paratonnerres vanilla sur le foyer.

    python3 tools/caravanes_b/generate_caravane_industrielle.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402

NAME = "caravane_industrielle"
P = cl.P
V = cl.V
rgb, mix, shade = cl.rgb, cl.mix, cl.shade

PALETTE = dict(
    wood="573a22", wood_l="825a38", wood_d="2e1e12", wood_h="a87c4a", wood_dd="1a100a", wood_g="3a3028",
    crate="5a4028", crate_l="7a5838", crate_d="301e10",
    pan="34343c", pan_l="5a5a66", pan_d="202026", pan_dd="101014",
    trim="d4a640", trim_l="f6d67c", trim_d="7e5a16", trim_h="fff2b8",
    iron="4a4844", iron_l="76716a", iron_d="26241f", iron_h="a8a196",
    cur="6a2018", cur_l="8e3424", cur_d="40120c",
    ban="26242a", ban_l="403c44", ban_d="16141a", ban_dd="0a090c",
    emb="e0b04a", emb_l="fcd880", emb_d="8a6418",
    win="ffa848", win_l="ffe2a8", win_d="b8501a",
    gl="ffd07a", g="ff9a30", gd="c4561a", gw="fff0c8",
    brass="c08a34", brass_l="e8b860", brass_d="6e4a18",
    copper="b8693a", copper_l="e49a62", copper_d="6a3418",
    can="3a3a3e", can_l="56565c", can_d="222226", can_dd="121214",
    leather="4a2a1a", leather_l="6a4028", leather_d="28160c",
)


# ---------------------------------------------------------------- peintres du theme
def p_tole(p):
    """Toles noires : plaques de 32 x 16 px, joints sombres, rivets dores le long des joints, reflets brosses,
    traces de suie."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            pi, pj = i // 32, j // 16
            tone = shade(V["pan"], 1.0 + 0.07 * ((pi * 3 + pj * 5) % 4 - 1.5) / 1.5)
            f = math.sin((i + j * 0.6) * 0.18 + pj) * 0.5 + 0.5
            c = mix(tone, V["pan_l"], 0.25 * f)
            if i % 32 == 31 or j % 16 == 15:
                c = V["pan_dd"]
            elif i % 32 == 0 or j % 16 == 0:
                c = mix(tone, V["pan_l"], 0.5)
            p.put(i, j, p.jit(c, 3))
    for j in range(2, h, 16):
        for i in range(2, w, 4):
            p.put(i, j, V["trim_l"])
            p.put(i, j + 1, V["trim_d"])
    for j in range(h):
        for i in (2, 29):
            if j % 4 == 2:
                p.put(i, j, V["trim_l"])
                p.put(i + 32 if i + 32 < w else i, j, V["trim_l"])
    for _ in range(5):
        i, j = rng.randrange(w), rng.randrange(h)
        for d in range(rng.randint(4, 12)):
            if rng.random() < 0.8:
                p.put(i, (j + d) % h, p.jit(mix(p.get(i, (j + d) % h), (8, 8, 8), 0.4), 2))


def p_tole_toit(p):
    """Tole du toit : bandes horizontales qui se chevauchent (joint dore rivete), reflets, suie."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            jj = j % 16
            c = mix(V["pan"], V["pan_l"], 0.35 * (1 - jj / 16))
            if jj == 15:
                c = V["pan_dd"]
            if jj in (0, 1):
                c = V["trim"] if jj == 0 else V["trim_d"]
                if i % 6 == 2 and jj == 0:
                    c = V["trim_h"]
            if i % 32 == 31 and jj > 1:
                c = V["pan_d"]
            p.put(i, j, p.jit(c, 3))


def p_boiler(p):
    """Corps de chaudiere : fer noir bleui, viroles de 16 px, rangees de rivets clairs, reflet en bande."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            k = (j % 16) / 16.0
            c = mix(V["iron_d"], V["iron_l"], 0.25 + 0.3 * math.sin(k * math.pi))
            if i % 16 in (0, 15):
                c = V["iron_d"]
            if i % 16 == 2 and j % 3 == 1:
                c = V["iron_h"]
            p.put(i, j, p.jit(c, 3))


def p_boiler_end(p):
    """Fond de chaudiere / porte de boite a fumee : disque rivete, charniere doree."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = mix(V["iron_l"], V["iron_d"], min(1.0, r))
            if 0.78 < r < 0.9:
                c = V["iron_d"]
            if 0.82 < r < 0.88 and (i + j) % 2 == 0:
                c = V["trim_l"]
            if r < 0.14:
                c = V["trim"]
            p.put(i, j, p.jit(c, 3))
    for i in range(2, w - 2):
        p.put(i, h // 2, V["trim_d"] if i % 3 else V["trim_l"])


def p_cut_porthole(p):
    """Hublot rond eclaire d'orange (decoupe) : verre lumineux, croisillon de fer."""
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
                c = mix(V["iron_d"], V["win_d"], 0.3)
            p.put(i, j, p.jit(c, 3))


def p_glow_gauge(p):
    """Cadran de manometre eclaire : fond creme orange, graduations, aiguille, zone rouge."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = mix(V["gw"], V["gl"], min(1.0, r))
            if r > 0.86:
                c = V["trim_d"]
            p.put(i, j, c)
    for a in range(-120, 121, 40):
        x = w / 2 + math.sin(math.radians(a)) * w * 0.34
        y = h / 2 - math.cos(math.radians(a)) * h * 0.34
        p.put(int(x), int(y), V["iron_d"])
    p.put(w - 3, 2, (190, 40, 20))
    for t in range(3):
        p.put(int(w / 2 + t * 0.7), int(h / 2 - t * 0.7), (40, 20, 10))


def p_glow_grate(p):
    """Porte de foyer : barreaux de fer devant des braises rougeoyantes."""
    w, h = p.w, p.h
    rng = p.rng
    for j in range(h):
        for i in range(w):
            t = j / max(1, h - 1)
            c = mix(V["gw"], V["g"], min(1.0, abs(t - 0.6) * 2.2 + rng.random() * 0.3))
            c = mix(c, V["gd"], max(0.0, 0.6 - t) * 0.9)
            if i % 4 == 0:
                c = V["iron_d"]
            if j in (0, h - 1):
                c = V["iron"]
            p.put(i, j, p.jit(c, 6))


def emblem_gear_flame(p, cx, cy, s, small=False):
    """Engrenage dore a 8 dents et flamme orange au centre."""
    rng_r = s * 0.62
    for j in range(int(cy - s - 2), int(cy + s + 3)):
        for i in range(int(cx - s - 2), int(cx + s + 3)):
            if not p.alpha(i, j):
                continue
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            tooth = (math.cos(a * 8) > 0.35)
            outer = s if tooth else rng_r * 1.18
            if rng_r * 0.62 <= r <= outer:
                c = V["emb"] if (dx + dy) < 0 else V["emb_d"]
                if r > outer - 1.0:
                    c = V["emb_d"]
                if r < rng_r * 0.62 + 1.0:
                    c = V["emb_l"]
                p.put(i, j, c)
    if small:
        _disc_f(p, cx, cy, rng_r * 0.5, V["g"])
        return
    # flamme
    fh = rng_r * 1.15
    for j in range(int(cy - fh), int(cy + rng_r * 0.55)):
        for i in range(int(cx - rng_r), int(cx + rng_r)):
            if not p.alpha(i, j):
                continue
            t = (cy + rng_r * 0.5 - (j + 0.5)) / (fh + rng_r * 0.5)
            hw = rng_r * 0.5 * (1 - t) ** 0.8 * min(1.0, (t + 0.25) / 0.4)
            xc = cx + 0.8 * math.sin(t * 5.0) * t
            dx = abs(i + 0.5 - xc)
            if dx <= hw:
                q = 1 - dx / max(hw, 0.3)
                c = V["gw"] if (q > 0.7 and t < 0.45) else (V["gl"] if q > 0.45 else V["g"])
                p.put(i, j, c)


def _disc_f(p, cx, cy, r, c):
    for j in range(int(cy - r - 1), int(cy + r + 2)):
        for i in range(int(cx - r - 1), int(cx + r + 2)):
            if math.hypot(i + 0.5 - cx, j + 0.5 - cy) <= r and p.alpha(i, j):
                p.put(i, j, c)


EXTRA = {
    "tole": (64, 64, p_tole), "tole_toit": (64, 64, p_tole_toit), "boiler": (64, 64, p_boiler),
    "boiler_end": (16, 16, p_boiler_end), "cut_porthole": (16, 16, p_cut_porthole), "glow_gauge": (8, 8, p_glow_gauge),
    "glow_grate": (16, 10, p_glow_grate),
    "brass_s": (8, 8, cl.p_flat("brass", "brass_l", "brass_d")),
    "copper_s": (8, 8, cl.p_flat("copper", "copper_l", "copper_d")),
}


# ---------------------------------------------------------------- outils
def pipe(m, bone, name, pts, w=0.075, mat="copper", joint="brass_s", jw=0.11):
    """Tuyau de cuivre : troncons droits entre les points, colliers de laiton aux coudes."""
    pts = [np.array(p, float) for p in pts]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        u = (b - a) / np.linalg.norm(b - a)
        cl.rod(m, bone, "%s_%d" % (name, i), a - u * 0.02 * (i > 0), b + u * 0.02 * (i < len(pts) - 2), w=w, mat=mat,
               end="copper_s")
    for i in range(1, len(pts) - 1):
        c = pts[i]
        m.box(bone, "%s_coude_%d" % (name, i), c[0] - jw / 2, c[1] - jw / 2, c[2] - jw / 2, c[0] + jw / 2,
              c[1] + jw / 2, c[2] + jw / 2, joint)


def gauge(m, bone, name, c, n, r=0.09, embed=0.02):
    """Manometre pose sur une surface : c = point de la surface, n = normale (axe +-x ou +-z). Boitier de laiton
    encastre de 0.02, cadran lumineux (glow) encastre de 0.02 dans le boitier (aucune face coplanaire)."""
    k = int(np.argmax(np.abs(n)))
    s = 1 if n[k] > 0 else -1
    lo = [c[0] - r, c[1] - r, c[2] - r]
    hi = [c[0] + r, c[1] + r, c[2] + r]
    a, b = c[k] - s * embed, c[k] + s * 0.045
    lo[k], hi[k] = min(a, b), max(a, b)
    m.box(bone, name + "_boitier", *lo, *hi, "brass_s")
    q = r * 0.74
    lo2 = [c[0] - q, c[1] - q, c[2] - q]
    hi2 = [c[0] + q, c[1] + q, c[2] + q]
    a, b = c[k] + s * 0.025, c[k] + s * 0.07
    lo2[k], hi2[k] = min(a, b), max(a, b)
    key = ("+" if s > 0 else "-") + "xyz"[k]
    m.box(bone, "glow_" + name + "_cadran", *lo2, *hi2, {"all": "trim_s", key: "glow_gauge"})


def porthole(m, bone, name, c, z_wall, r=0.14):
    """Hublot rond de la paroi avant : verre lumineux (plan decoupe, 1.5/64 devant la paroi) et bague octogonale de
    laiton (8 barres, les diagonales 1.5/64 plus saillantes)."""
    x, y = c
    cl.hang(m, bone, "glow_cut_" + name, (x, y + r, z_wall + 1.5 / 64), 2 * r, 2 * r, (0, 0, 1), "cut_porthole")
    half = r * math.tan(math.radians(22.5)) + 0.012
    for k in range(8):
        zf = z_wall + 0.088 + 0.024 * (k % 2)       # devant les poteaux d'angle (ZF + 0.0625)
        fr = cl.Frame((x, y, z_wall), cl._rz(45.0 * k))
        m.box(bone, "%s_bague_%d" % (name, k), x - half, y + r - 0.005, z_wall - 0.025, x + half, y + r + 0.05, zf,
              "brass_s", frame=fr)


def p_charbon(p):
    """Charbon en morceaux (dessus de caisse) : blocs anguleux noirs a facettes brillantes."""
    rng = p.rng
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            p.put(i, j, p.jit((22, 20, 22), 3))
    for _ in range(w * h // 10):
        ci, cj = rng.randrange(w), rng.randrange(h)
        r = rng.randint(1, 2)
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                if abs(di) + abs(dj) <= r:
                    c = (58, 56, 62) if di + dj < 0 else (34, 32, 36)
                    if di == -r // 2 and dj == -r // 2:
                        c = (110, 108, 118)
                    p.put((ci + di) % w, (cj + dj) % h, p.jit(c, 4))


EXTRA["charbon"] = (16, 16, p_charbon)


def ring_z(m, bone, name, c, half, z0, z1, mat):
    """Cerclage d'un prisme octogonal d'axe z (deux carres, le second tourne de 45 degres)."""
    x, y, _z = c
    m.box(bone, name, x - half, y - half, z0, x + half, y + half, z1, mat)
    m.box(bone, name + "_b", x - half, y - half, z0 + 0.0, x + half, y + half, z1, mat,
          frame=cl.Frame((x, y, (z0 + z1) / 2), cl._rz(45)))


def ring_y(m, bone, name, c, half, y0, y1, mat):
    x, _y, z = c
    m.box(bone, name, x - half, y0, z - half, x + half, y1, z + half, mat)
    m.box(bone, name + "_b", x - half, y0, z - half, x + half, y1, z + half, mat,
          frame=cl.Frame((x, (y0 + y1) / 2, z), cl._ry(45)))


def seat_frame(S, x, z, avoid):
    """Point de pose sur la toile en (x, z) et repere incline selon la pente (None a plat)."""
    P_, a = cb.roof_seat(S, x, avoid)
    P_[2] = z
    return P_, (None if a == 0.0 else cl.Frame(tuple(P_), cl._rz(-a))), a


# ---------------------------------------------------------------- chargement et decor
def boiler(m, S, cs, avoid, X):
    """Chaudiere couchee sur le faitage (os caisse) : corps octogonal a cerclages de laiton, berceaux, boite a fumee
    et cheminee a l'avant (os cheminee, emetteur au sommet), foyer a porte rougeoyante a l'arriere, dome de vapeur,
    soupape et sifflet, deux echappements de cuivre contre le foyer, tuyaux de cuivre plongeant dans la toile le long
    des berceaux, boites a vannes a event posees sur la toile des deux cotes."""
    r = 0.33
    h = r * 0.92
    yb = S["YC"] + 0.08
    yc = yb + h
    z0, z1 = -2.2, 0.3
    c = (0.0, yc, (z0 + z1) / 2)
    cl.cylinder_z(m, cs, "chaudiere", c, r, z1 - z0, "boiler", end="boiler_end")
    for k, zz in enumerate((-1.62, -0.86, -0.1)):
        ring_z(m, cs, "chaudiere_cercle_%d" % k, c, h + 0.03, zz - 0.035, zz + 0.035, "brass_s")
    # berceaux (entre les arceaux du toit)
    for k, zz in enumerate((-2.02, -1.27, -0.4)):
        yr = cb.roof_y(S, 0.36) - 0.04
        m.box(cs, "berceau_%d" % k, -0.37, yr, zz - 0.06, 0.37, yc - 0.17, zz + 0.06, {"all": "iron", "+y": "iron_s"})
        m.box(cs, "berceau_%d_semelle" % k, -0.42, yr, zz - 0.085, 0.42, yr + 0.09, zz + 0.085, "iron_s")
    # boite a fumee
    sc = (0.0, yc, 0.4)
    cl.cylinder_z(m, cs, "boite_fumee", sc, r + 0.03, 0.22, "iron", end="boiler_end")
    ring_z(m, cs, "boite_fumee_cercle", sc, h + 0.06, 0.33, 0.37, "brass_s")
    # cheminee (os cheminee, pivot au sommet = emetteur)
    top = (0.0, 4.98, 0.4)
    ch = m.bone("cheminee", cs, pivot=top)
    cl.cylinder_y(m, ch, "cheminee_fut", (0.0, yc + h - 0.02, 0.4), 0.11, 4.72 - (yc + h - 0.02), "iron", end="iron")
    ring_y(m, ch, "cheminee_bague", (0.0, 0.0, 0.4), 0.13, yc + h + 0.12, yc + h + 0.18, "brass_s")
    cl.cylinder_y(m, ch, "cheminee_couronne", (0.0, 4.7, 0.4), 0.17, 0.16, "iron_s", end="iron")
    ring_y(m, ch, "cheminee_levre", (0.0, 0.0, 0.4), 0.18, 4.83, 4.89, "brass_s")
    m.box(ch, "cheminee_pare_etincelles", -0.12, 4.89, 0.28, 0.12, 4.95, 0.52, "iron_s")
    # foyer a l'arriere
    m.box(cs, "foyer", -0.44, cb.roof_y(S, 0.44) - 0.05, -2.5, 0.44, yc + 0.25, -2.16,
          {"all": "tole", "+y": "iron_s", "-z": "tole"})
    m.box(cs, "foyer_couronne", -0.48, yc + 0.22, -2.53, 0.48, yc + 0.3, -2.13, "brass_s")
    m.box(cs, "foyer_porte", -0.2, yc - 0.3, -2.535, 0.2, yc + 0.02, -2.48, {"all": "iron_s", "-z": "glow_grate"})
    m.box(cs, "foyer_porte_cadre", -0.25, yc - 0.345, -2.56, 0.25, yc - 0.3, -2.47, "brass_s")
    m.box(cs, "foyer_porte_linteau", -0.25, yc + 0.02, -2.56, 0.25, yc + 0.065, -2.47, "brass_s")
    # dome de vapeur, soupape, sifflet
    ytop = yc + h
    cl.cylinder_y(m, cs, "dome", (0.0, ytop - 0.04, -0.95), 0.15, 0.2, "brass_s", end="brass_s")
    cl.cylinder_y(m, cs, "dome_chapeau", (0.0, ytop + 0.14, -0.95), 0.18, 0.06, "brass_s", end="trim_s")
    cl.cylinder_y(m, cs, "soupape", (0.0, ytop - 0.03, -1.55), 0.055, 0.17, "brass_s", end="brass_s")
    m.box(cs, "soupape_levier", -0.02, ytop + 0.1, -1.8, 0.02, ytop + 0.135, -1.5, "iron_s")
    m.box(cs, "soupape_poids", -0.05, ytop + 0.06, -1.84, 0.05, ytop + 0.15, -1.76, "iron")
    cl.cylinder_y(m, cs, "sifflet", (0.0, ytop - 0.03, -0.35), 0.045, 0.2, "brass_s", end="trim_s")
    m.box(cs, "sifflet_levre", -0.06, ytop + 0.12, -0.41, 0.06, ytop + 0.145, -0.29, "trim_s")
    X["particles"] += [{"pos": [0.0, 5.0, 0.4], "kind": "fumee", "rate": 4},
                       {"pos": [0.0, ytop + 0.2, -1.55], "kind": "vapeur", "rate": 1}]
    # echappements de cuivre aux coins arriere
    for k, side in enumerate((1, -1)):
        x = side * 0.525           # contre les flancs du foyer
        yr = cb.roof_y(S, x) - 0.05
        cl.cylinder_y(m, cs, "echappement_%d" % k, (x, yr, -2.3), 0.07, 4.34 - yr, "copper", end="copper_s")
        cl.cylinder_y(m, cs, "echappement_%d_pavillon" % k, (x, 4.31, -2.3), 0.1, 0.12, "copper", end="iron_s")
        X["particles"].append({"pos": [x, 4.5, -2.3], "kind": "vapeur", "rate": 3})
    # tuyaux de cuivre : des flancs de la chaudiere jusque dans la toile, le long des berceaux
    for k, (side, zz) in enumerate(((1, -1.12), (-1, -1.12), (1, -0.25), (-1, -0.25))):
        p0 = np.array([side * (h - 0.03), yc - 0.02, zz])
        p1 = np.array([side * 0.44, yc - 0.02, zz])
        p2 = np.array([side * 0.44, cb.roof_y(S, 0.47) - 0.04, zz])
        pipe(m, cs, "tuyau_%d" % k, [p0, p1, p2], w=0.065)
    # boites a vannes posees sur la toile des deux cotes, event vertical (vapeur)
    for k, (side, zz) in enumerate(((1, -1.32), (-1, -1.32), (1, -0.45), (-1, -0.45))):
        Pv, fr, a = seat_frame(S, side * 0.98, zz, avoid)
        y0 = Pv[1] - 0.04
        m.box(cs, "vanne_%d" % k, Pv[0] - 0.13, y0, zz - 0.11, Pv[0] + 0.13, y0 + 0.2, zz + 0.11,
              {"all": "brass_s", "+y": "iron_s"}, frame=fr)
        m.box(cs, "vanne_%d_couvercle" % k, Pv[0] - 0.155, y0 + 0.17, zz - 0.135, Pv[0] + 0.155, y0 + 0.23,
              zz + 0.135, "copper_s", frame=fr)
        tv = fr.apply([Pv[0], y0 + 0.2, zz]) if fr is not None else np.array([Pv[0], y0 + 0.2, zz])
        cl.cylinder_y(m, cs, "vanne_%d_event" % k, (tv[0], tv[1], zz), 0.045, 0.3, "copper", end="iron_s")
        ring_y(m, cs, "vanne_%d_event_bague" % k, (tv[0], 0, zz), 0.06, tv[1] + 0.24, tv[1] + 0.29, "brass_s")
        X["particles"].append({"pos": [float(tv[0]), float(tv[1]) + 0.36, zz], "kind": "vapeur", "rate": 1})
    X["anchors"]["chimney"] = [0.0, 4.98, 0.4]
    X["anchors"]["boiler"] = [0.0, yc, (z0 + z1) / 2]
    return yc, h


def engine(m, S, cs, X):
    """Bloc moteur sous le plancher, flanc droit (entre les roues) : deux cylindres verticaux cercles de laiton,
    tiges de piston animees (piston_0/1, axe Y) a crosse, grand engrenage engrenage_x_0 et pignon engrenage_x_1
    sur leurs axes, tuyau de vapeur vers le plancher."""
    XW = S["XW"]
    xc = -(XW - 0.1)
    y_top = S["YF0"] + 0.04
    for k, zz in enumerate((-0.36, 0.44)):
        cl.cylinder_y(m, cs, "cylindre_%d" % k, (xc, 0.78, zz), 0.13, y_top - 0.78, "boiler", end="iron_s")
        ring_y(m, cs, "cylindre_%d_bague" % k, (xc, 0, zz), 0.145, 0.8, 0.87, "brass_s")
        ring_y(m, cs, "cylindre_%d_bague_h" % k, (xc, 0, zz), 0.145, 1.0, 1.07, "brass_s")
        pb = m.bone("piston_%d" % k, cs, pivot=(xc, 0.78, zz))
        m.box(pb, "piston_%d_tige" % k, xc - 0.025, 0.5, zz - 0.025, xc + 0.025, 0.8, zz + 0.025, "steel_s")
        m.box(pb, "piston_%d_crosse" % k, xc - 0.08, 0.44, zz - 0.06, xc + 0.08, 0.52, zz + 0.06, "brass_s")
    gx = -(XW + 0.12)
    g0 = m.bone("engrenage_x_0", cs, pivot=(gx, 0.92, 0.04))
    cl.gear(m, g0, "engrenage_x_0", (gx, 0.92, 0.04), 0.26, 0.08, teeth=12, mat="brass_s", face="trim_s")
    m.box(cs, "engrenage_x_0_axe", -(XW + 0.1), 0.888, 0.008, -(XW - 0.2), 0.952, 0.072, "steel_s")
    g1 = m.bone("engrenage_x_1", cs, pivot=(gx - 0.08, 0.6, 0.36))
    cl.gear(m, g1, "engrenage_x_1", (gx - 0.08, 0.6, 0.36), 0.18, 0.08, teeth=8, mat="copper_s", face="brass_s")
    m.box(cs, "engrenage_x_1_axe", gx - 0.06, 0.584, 0.344, -(XW - 0.2), 0.616, 0.376, "steel_s")
    m.box(cs, "moteur_support", -(XW - 0.04), 0.52, -0.5, -(XW - 0.26), 0.98, 0.58, {"all": "tole", "-x": "tole"})
    # reservoir d'eau de tole sous le caisson (cercles de laiton)
    m.box(cs, "reservoir", -(XW - 0.3), 0.54, -0.36, XW - 0.35, 0.9, 0.42, {"all": "tole", "-y": "iron"})
    for k, zz in enumerate((-0.2, 0.26)):
        m.box(cs, "reservoir_cercle_%d" % k, -(XW - 0.32), 0.515, zz - 0.035, XW - 0.33, 0.865, zz + 0.035,
              "brass_s")
    X["anchors"]["engine"] = [round(gx, 3), 0.92, 0.04]


LUGGAGE = [
    dict(kind="caisse", x=0.3, z=(0.62, 1.04), w=0.48, h=0.38, top_mat="charbon", lash=(0.83,)),
    dict(kind="ballot", x=-0.3, z=(0.6, 1.08), w=0.46, h=0.4, lash=(0.84,)),
    dict(kind="caisse", x=0.0, z=(1.22, 1.72), w=0.76, h=0.34, lash=(1.64,),
         top=[dict(kind="att", item="farmersdelight:potato_crate", fallback="minecraft:barrel", scale=0.38, zc=1.38,
                   dx=0.12)]),
    dict(kind="rouleau", x=0.9, z=(-2.42, -1.55), r=0.14, strap="iron_s"),
    dict(kind="rouleau", x=-0.9, z=(-2.42, -1.55), r=0.14, strap="iron_s"),
]


# ---------------------------------------------------------------- 1.43 : interieur d'atelier et porte arriere
EXTRA["lambris"] = (64, 64, cl.p_lambris_f(low="wood", up="pan", rail="brass", up_kind="toles"))
EXTRA["tapis"] = (16, 64, cl.p_tapis_f(field="cur", border="brass", motif="copper", fringe="brass"))
EXTRA["porte_ar"] = (12, 20, cl.p_porte_ar_f(plank="pan", brace="iron", frame="iron"))


def porte_deco(m, pb, d):
    """Decor de la porte arriere (os porte) : hublot eclaire a bague de laiton dans le haut du vantail."""
    cb.door_porthole(m, pb, "porte_hublot", d, 2.15, r=0.1)


def interieur(m, S, cs, B):
    """Atelier roulant : etabli a etau, engrenages et outils, panneau a outils au mur (flanc gauche) ; reservoir de
    cuivre cercle de laiton, tuyauterie, vannes a volant et panneau de manometres (flanc droit) ; caisses empilees et
    caisse de charbon ; lampe de cuivre (piece vanilla) et caisse de pieces sur les etageres avant."""
    YF = S["YF"]
    # --- flanc gauche : etabli
    z0, z1 = -1.8, -0.66
    m.box(cs, "etabli", 0.55, 1.98, z0, 0.94, 2.05, z1, {"all": "beam_h", "+y": "planks"})
    for i, xx in enumerate((0.58, 0.86)):
        for j, zz in enumerate((z0 + 0.03, z1 - 0.09)):
            m.box(cs, "etabli_pied_%d%d" % (i, j), xx, YF - 0.02, zz, xx + 0.06, 1.98, zz + 0.06, "beam_v")
    m.box(cs, "etabli_tablette", 0.6, 1.6, z0 + 0.06, 0.9, 1.64, z1 - 0.06, {"all": "beam_h", "+y": "planks"})
    m.box(cs, "etabli_caisse_outils", 0.62, 1.64, -1.6, 0.88, 1.82, -1.2, {"all": "tole", "+y": "iron_s"})
    m.box(cs, "etabli_caisse_outils_poignee", 0.72, 1.82, -1.48, 0.78, 1.86, -1.32, "brass_s")
    m.box(cs, "etabli_caisse_pieces", 0.63, 1.64, -1.08, 0.89, 1.9, -0.8, {"all": "crate_side", "+y": "crate_top"})
    m.box(cs, "etabli_etau", 0.52, 2.03, -1.06, 0.63, 2.16, -0.9, "iron_s")
    m.box(cs, "etabli_etau_mors", 0.5, 2.07, -1.1, 0.545, 2.19, -0.86, "iron")
    cl.cylinder_y(m, cs, "etabli_engrenage_0", (0.77, 2.03, -1.45), 0.12, 0.055, "brass_s", end="brass_s")
    cl.cylinder_y(m, cs, "etabli_engrenage_1", (0.7, 2.03, -1.24), 0.075, 0.07, "brass_s", end="brass_s")
    m.box(cs, "etabli_marteau_manche", 0.7, 2.05, -0.96, 0.735, 2.085, -0.74, "beam_h")
    m.box(cs, "etabli_marteau_tete", 0.66, 2.05, -0.78, 0.78, 2.11, -0.735, "iron_s")
    # panneau a outils et outils suspendus
    m.box(cs, "panneau_outils", 0.92, 2.15, -1.76, 0.96, 2.86, -0.7, {"all": "beam_v", "-x": "planks_v"})
    tools = [("cle", "iron_s", (2.3, 2.62, -1.64, -1.6)), ("cle_mors", "iron_s", (2.62, 2.69, -1.665, -1.575)),
             ("marteau_manche", "beam_v", (2.28, 2.6, -1.43, -1.39)), ("marteau_tete", "iron_s", (2.6, 2.67, -1.48,
                                                                                                      -1.34)),
             ("scie_lame", "iron_s", (2.36, 2.62, -1.24, -1.02)), ("scie_poignee", "beam_h", (2.6, 2.74, -1.04,
                                                                                               -0.94)),
             ("tenaille_0", "iron_s", (2.32, 2.66, -0.88, -0.845)), ("tenaille_1", "iron_s", (2.32, 2.66, -0.81,
                                                                                               -0.775))]
    for nm, mat, (ya, yb, za, zb) in tools:
        m.box(cs, "outil_" + nm, 0.885, ya, za, 0.92, yb, zb, mat)
    # angle arriere gauche : caisses empilees
    m.box(cs, "caisse_angle_0", 0.5, YF - 0.02, -2.27, 0.9, 1.84, -1.86, {"all": "crate_side", "+y": "crate_top"})
    m.box(cs, "caisse_angle_1", 0.58, 1.84, -2.22, 0.86, 2.04, -1.94, {"all": "crate_side", "+y": "crate_top"})
    # --- flanc droit : reservoir, tuyauterie, vannes, manometres
    xt, zt = -0.7, -1.98
    cl.cylinder_y(m, cs, "reservoir_int", (xt, YF - 0.02, zt), 0.2, 0.6, "copper", end="brass_s")
    for k, yy in enumerate((1.6, 1.86)):
        ring_y(m, cs, "reservoir_int_cercle_%d" % k, (xt, yy, zt), 0.205, yy - 0.025, yy + 0.025, "brass_s")
    m.box(cs, "reservoir_int_soupape", xt - 0.04, 2.0, zt - 0.04, xt + 0.04, 2.08, zt + 0.04, "brass_s")
    gauge(m, cs, "reservoir_int_mano", (xt + 0.23, 1.73, zt), (1, 0, 0), r=0.07)
    pipe(m, cs, "tuyau_int_0", [(-0.86, 1.9, -1.86), (-0.86, 2.82, -1.86), (-0.86, 2.82, -0.72), (-0.86, 2.3, -0.72)])
    pipe(m, cs, "tuyau_int_1", [(-0.88, 2.2, -1.2), (-0.88, 1.75, -1.2), (-0.88, 1.75, -1.8)])
    m.box(cs, "vanne_int", -0.92, 2.15, -0.8, -0.78, 2.3, -0.64, "iron_s")
    m.box(cs, "vanne_int_volant", -0.78, 2.18, -0.77, -0.745, 2.28, -0.67, "brass_s")
    m.box(cs, "vanne_int_volant_b", -0.78, 2.18, -0.77, -0.745, 2.28, -0.67, "brass_s",
          frame=cl.Frame((-0.7625, 2.23, -0.72), cl._rx(45)))
    m.box(cs, "panneau_manometres", -0.975, 2.2, -1.32, -0.935, 2.7, -0.95, {"all": "iron_s", "+x": "tole"})
    gauge(m, cs, "mano_int_0", (-0.935, 2.55, -1.22), (1, 0, 0), r=0.075)
    gauge(m, cs, "mano_int_1", (-0.935, 2.36, -1.05), (1, 0, 0), r=0.065)
    m.box(cs, "caisse_charbon_int", -0.92, YF - 0.02, -1.64, -0.56, 1.68, -1.3, {"all": "crate_side", "+y": "charbon"})
    # --- dessus des etageres avant : lampe de cuivre vanilla (repli lanterne) et caisse de pieces
    B["atts"].append(cb.attachment("caisse", "minecraft:copper_lantern", (0.75, 2.42 + 0.25, 1.17), 0.5,
                                   "minecraft:lantern", light="cuivre"))
    m.box(cs, "etagere_dessus_caisse_pieces", -0.88, 2.42, 1.1, -0.66, 2.6, 1.24,
          {"all": "crate_side", "+y": "crate_top"})
    cl.cylinder_y(m, cs, "etagere_dessus_engrenage", (-0.58, 2.4, 1.17), 0.06, 0.06, "brass_s", end="brass_s")


# ---------------------------------------------------------------- 1.48 : panneaux, corniers, vapeur, outils
def orn_plaque_engrenage(p, cx, cy, r):
    """Ornement des panneaux encadres : plaque de fer noirci a coins rivetes (rivets dores), grand engrenage dore a
    flamme au centre, ombre portee de la plaque."""
    s = p.s
    hw, hh = r * 1.0, r * 1.25
    for j in range(int(cy - hh - 2), int(cy + hh + 3)):
        for i in range(int(cx - hw - 2), int(cx + hw + 3)):
            dx, dy = i + 0.5 - cx, j + 0.5 - cy
            if abs(dx) <= hw and abs(dy) <= hh:
                c = mix(V["iron_d"], V["iron"], 0.35 + 0.25 * (-(dx + dy) / (hw + hh)))
                if abs(dx) > hw - s or abs(dy) > hh - s:
                    c = V["iron_l"] if (dx + dy) < 0 else V["iron_d"]
                p.put(i, j, p.jit(c, 3))
            elif hw < dx <= hw + s and -hh + s < dy <= hh + s or hh < dy <= hh + s and -hw + s < dx <= hw + s:
                p.put(i, j, mix(p.get(i, j), V["pan_dd"], 0.6))
    for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
        rx, ry = cx + u * (hw - 2.2 * s), cy + v * (hh - 2.2 * s)
        if u == 0 or v == 0:
            if u == 0 and v != 0:
                rx = cx
            else:
                ry = cy
        for dj in range(s):
            for di in range(s):
                p.put(int(rx) + di, int(ry) + dj, V["trim_l"] if di + dj == 0 else V["trim"])
        p.put(int(rx) + s, int(ry) + s, V["trim_d"])
    emblem_gear_flame(p, cx, cy, r * 0.82)


def corniers(m, S, cs):
    """Corniers de tole rivetee sur les quatre poteaux d'angle (deux plaques en equerre, sous et sur la bague)."""
    XW, YF, YE = S["XW"], S["YF"], S["YE"]
    ym = (YF + YE) / 2
    for front in (True, False):
        zo = S["ZF"] if front else S["ZB"]
        sz = 1 if front else -1
        for side in (1, -1):
            nm = "cornier_%s_%s" % ("avant" if front else "arriere", cb.sn(side))
            for k, (ya, yb) in enumerate(((YF + 0.24, ym - 0.03), (ym + 0.03, YE - 0.1))):
                x0, x1 = cb.xs(side, XW + 0.115, XW + 0.17)
                z0, z1 = sorted((zo - sz * 0.13, zo + sz * 0.17))
                m.box(cs, "%s_%d_x" % (nm, k), x0, ya, z0, x1, yb, z1, {"all": "iron_s",
                      ("+x" if side > 0 else "-x"): "tole"})
                q0, q1 = cb.xs(side, XW - 0.13, XW + 0.115)
                w0, w1 = sorted((zo + sz * 0.115, zo + sz * 0.17))
                m.box(cs, "%s_%d_z" % (nm, k), q0, ya, w0, q1, yb, w1, {"all": "iron_s",
                      ("+z" if front else "-z"): "tole"})


def vapeur_flanc(m, S, cs, X):
    """Conduite de vapeur de cuivre le long du flanc droit (pattes de fer aux poteaux, volant de vanne au milieu),
    colonne montante au coin arriere et sifflet de laiton qui crache la vapeur. Boites droites (resolveur)."""
    XW = S["XW"]
    x, y, r = -(XW + 0.16), 1.70, 0.0325
    za, zb = S["ZB"] + 0.25, S["ZF"] - 0.19
    m.box(cs, "conduite_flanc", x - r, y - r, za, x + r, y + r, zb, {"all": "copper", "+z": "copper_s"})
    m.box(cs, "conduite_flanc_colonne", x - r, y, za - r, x + r, 2.86, za + r, "copper")
    m.box(cs, "conduite_flanc_coude", x - 0.05, y - 0.05, za - 0.05, x + 0.05, y + 0.05, za + 0.05, "brass_s")
    for k, zz in enumerate((0.47, -0.45, -1.45)):
        m.box(cs, "conduite_flanc_patte_%d" % k, x - 0.045, y - 0.02, zz - 0.025, -(XW + 0.09), y + 0.02, zz + 0.025,
              "iron_s")
        m.box(cs, "conduite_flanc_bride_%d" % k, x - 0.045, y - 0.045, zz + 0.04, x + 0.045, y + 0.045, zz + 0.08,
              "brass_s")
    m.box(cs, "conduite_flanc_patte_h", x - 0.045, 2.42, za - 0.02, -(XW + 0.09), 2.46, za + 0.02, "iron_s")
    m.box(cs, "conduite_flanc_bout", x - 0.05, y - 0.05, zb - 0.03, x + 0.05, y + 0.05, zb + 0.03, "brass_s")
    m.box(cs, "conduite_flanc_tige", x - 0.12, y - 0.015, -0.015, x - r + 0.01, y + 0.015, 0.015, "steel_s")
    cl.cylinder_x(m, cs, "conduite_flanc_volant", (x - 0.13, y, 0.0), 0.075, 0.025, "brass_s", end="brass_s")
    cl.cylinder_y(m, cs, "conduite_flanc_sifflet", (x, 2.84, za), 0.045, 0.13, "brass_s", end="trim_s")
    ring_y(m, cs, "conduite_flanc_sifflet_levre", (x, 0, za), 0.06, 2.94, 3.0, "brass_s")
    X["particles"].append({"pos": [round(x, 3), 3.08, round(za, 3)], "kind": "vapeur", "rate": 1})


def volant_flanc(m, S, cs, side=1, R=0.28, n=12, nm="volant", spokes=6):
    """1.48 : grand volant dente de laiton sur le panneau d0..ZRA d'un flanc (piece-signature, visible de profil) :
    jante de n segments, n dents plus epaisses qu'elle (aux joints), rayons de fer, moyeu de cuivre sur
    son axe. Faces x : jante -0.03..+0.05, rayons -0.055/+0.075, dents +-0.075, moyeu -0.08/+0.1 (autour du centre)."""
    XW = S["XW"]
    zc = (min(S["DOOR"]) + S["ZRA"]) / 2
    cx, cy = side * (XW + 0.12), 2.3
    c = (cx, cy, zc)
    L = 2 * R * math.tan(math.pi / n) + 0.004
    for k in range(n):
        cl.ring_seg(m, cs, "%s_jante_%d" % (nm, k), c, R, k * 360.0 / n + 180.0 / n, L, 0.06, 0.07, "brass_s",
                    axis="x", off=0.02 * (k % 2))
        cl.ring_seg(m, cs, "%s_dent_%d" % (nm, k), c, R + 0.06, k * 360.0 / n, 0.075, 0.15, 0.065, "brass_s",
                    axis="x")
    for k in range(spokes):
        fr = cl.Frame(c, cl._rx(k * 360.0 / spokes))
        m.box(cs, "%s_rayon_%d" % (nm, k), cx - 0.055, cy + 0.06, zc - 0.025, cx + 0.075, cy + R - 0.035, zc + 0.025,
              "iron_s", frame=fr)
    m.box(cs, nm + "_moyeu", cx - 0.08, cy - 0.09, zc - 0.09, cx + 0.1, cy + 0.09, zc + 0.09, "copper_s")
    a0, a1 = cb.xs(side, XW, abs(cx) - 0.05)
    m.box(cs, nm + "_axe", a0, cy - 0.03, zc - 0.03, a1, cy + 0.03, zc + 0.03, "iron_s")


def outils_flanc(m, S, cs):
    """Rateau a outils sur le panneau arriere du flanc gauche : liteau cheville, pelle a charbon et pic pendus."""
    XW = S["XW"]
    xa = XW + 0.06
    m.box(cs, "rateau_outils", xa, 2.68, -2.28, xa + 0.06, 2.76, -1.58, {"all": "beam_h", "+z": "end", "-z": "end"})
    for k, zz in enumerate((-1.74, -2.06)):
        m.box(cs, "rateau_outils_cheville_%d" % k, xa + 0.05, 2.7, zz - 0.02, xa + 0.13, 2.74, zz + 0.02, "beam_v")
    # pelle a charbon : manche, douille de fer, pelle
    m.box(cs, "outil_pelle_manche", xa + 0.08, 2.08, -1.76, xa + 0.115, 2.79, -1.725, "beam_v")
    m.box(cs, "outil_pelle_poignee", xa + 0.075, 2.79, -1.8, xa + 0.12, 2.83, -1.685, "beam_h")
    m.box(cs, "outil_pelle_douille", xa + 0.075, 2.0, -1.765, xa + 0.12, 2.1, -1.72, "iron_s")
    m.box(cs, "outil_pelle_fer", xa + 0.065, 1.8, -1.85, xa + 0.095, 2.02, -1.635, {"all": "iron_s", "+x": "tole"})
    # pic : manche et fer recourbe en bas
    m.box(cs, "outil_pic_manche", xa + 0.08, 2.0, -2.075, xa + 0.115, 2.74, -2.04, "beam_v")
    m.box(cs, "outil_pic_fer", xa + 0.075, 1.95, -2.27, xa + 0.12, 2.0, -1.85, "iron_s")
    m.box(cs, "outil_pic_pointe_0", xa + 0.08, 1.97, -2.33, xa + 0.115, 2.0, -2.26, "steel_s")
    m.box(cs, "outil_pic_pointe_1", xa + 0.08, 1.97, -1.86, xa + 0.115, 2.0, -1.79, "steel_s")


def build():
    S = cb.spec()
    m = cl.begin(NAME, PALETTE, EXTRA, emblem_gear_flame, panel_ornament=orn_plaque_engrenage)
    o = dict(
        panel="tole", roof_mat={"all": "iron_s", "+y": "tole_toit", "-y": "iron"},
        rib_mat={"all": "iron_s", "+y": "brass_s"}, cap_mat="brass_s", finial_mat="brass_s",
        luggage=LUGGAGE, side_barrel=False, lantern_y=S["YE"] - 0.24, lug_band="brass_s", lug_lock="brass_s",
        lantern_att=dict(item="minecraft:copper_lantern", fallback="minecraft:lantern", light="cuivre",
                         items={2: "minecraft:exposed_copper_lantern", 3: "minecraft:exposed_copper_lantern"}),
        wheel_kw=dict(spoke_mat="rai_fer", hub_mat={"all": "iron", "+x": "iron_s", "-x": "iron_s"}, cap_mat="brass_s"),
        # 1.43 : porte arriere et interieur
        door_deco=porte_deco, interior_fn=interieur, shelf_back="tole", rose_mat="brass_s", hinge_mat="iron_s",
        handle_mat="brass_s",
        # 1.48 : bas de caisse de tole rivetee ; pas de fleche (le bloc moteur occupe le dessous)
        skirt_mat="tole", fleche=False,
    )
    B = cb.build(m, S, o)
    X = {"particles": [], "anchors": {}}
    cs = B["caisse"]
    avoid = cb.roof_angles(S, o)
    yc, h = boiler(m, S, cs, avoid, X)
    engine(m, S, cs, X)
    corniers(m, S, cs)
    vapeur_flanc(m, S, cs, X)
    outils_flanc(m, S, cs)
    volant_flanc(m, S, cs)
    volant_flanc(m, S, cs, side=-1, R=0.25, n=10, nm="volant_d", spokes=5)
    # paratonnerres vanilla sur la couronne du foyer
    for k, side in enumerate((1, -1)):
        B["atts"].append(cb.attachment("caisse", "minecraft:lightning_rod", (side * 0.36, yc + 0.3 + 0.2 - 0.004,
                                                                              -2.33), 0.4))
    return m, S, B, X


def main():
    m, S, B, X = build()
    cl.finish(m, lambda mod: cb.descriptor(S, B, mod, "caravane_vapeur", "industrielle", X["particles"],
                                           anchors_extra=X["anchors"]), pivots=B["pivots"])


if __name__ == "__main__":
    main()
