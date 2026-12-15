"""Bibliothèque de l'équipe V2 (1.50.0) : les véhicules 16 à 20 des montures steampunk.

    locomobile, moto_vapeur, chariot_marchand, traineau_mecanique, chariot_voile

Chaque générateur (tools/montures/V2/<id>.py) décrit son véhicule en boîtes et en groupes, en pixels Blockbench ;
cette bibliothèque fait le reste :

  * l'ATLAS de la texture, peint en pixel art (palettes de 6 tons, bois en planches, fer riveté et rouillé, laiton,
    cuivre, toile, cuir, verre allumé), 2 texels par pixel du modèle, une tuile par face (les faces identiques
    partagent la leur), décors peints par face (engrenage, lion héraldique sur écu, filigrane, fenêtres, tiroirs) ;
  * les FACES CACHÉES retirées (clé absente de "faces", contrat 1.45.0 de BbModel) : une face collée contre une autre
    boîte opaque du même os, ou enfouie dedans, n'est ni écrite ni peinte ;
  * l'AUDIT : faces coplanaires qui se recouvrent (scintillement), boîtes sous le sol, UV hors de l'atlas ;
  * l'EXPORT .bbmodel (Blockbench 4.10, format « free », texture embarquée pour s'ouvrir telle quelle dans
    Blockbench ; le jar ne garde pas la copie embarquée, voir build.gradle) et la FICHE JSON du contrat 1.50.0 (§1.4).

REPÈRE (celui des caravanes, docs/CARAVANES.md, et de BbModel) : pixels Blockbench, 16 px = 1 bloc, origine au sol au
centre du véhicule, Y vers le haut, AVANT vers -Z (nord de Blockbench), GAUCHE vers -X (ouest), droite vers +X.
Les repères seat_*, hitch_*, smoke_* sont des groupes vides : seul leur pivot compte. La fiche donne les positions
d'attelage en blocs dans ce même repère (pivot / 16).
"""
import base64
import hashlib
import io
import json
import math
import os
import sys
import uuid as _uuid

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
DATA = os.path.join(ROOT, "src/main/resources/data/medievalships")
sys.path.insert(0, os.path.join(ROOT, "tools"))

FACES = ("north", "south", "west", "east", "up", "down")
OPP = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}
# normale (axe, signe) de chaque face
NORMAL = {"north": (2, -1), "south": (2, 1), "west": (0, -1), "east": (0, 1), "up": (1, 1), "down": (1, -1)}
EPS = 1e-4
NS = _uuid.UUID("6b1f3c2e-9a4d-5e7f-8a1b-150000000016")


def _hex(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def ramp(*cols):
    return np.array([_hex(c) for c in cols], float)


# ---------------------------------------------------------------- palettes (sombre -> clair), 6 tons
PAL = {
    "iron": ramp("2a2622", "3a3530", "4a443d", "5c554c", "716859", "8a8070"),
    "iron_d": ramp("1e1b18", "2a2622", "37322c", "463f37", "574e44", "6a6052"),
    "rust": ramp("3e2a14", "5a3e1c", "765426", "8e6a32", "a68242", "bc9a58"),
    "gold": ramp("4e320c", "7e5416", "aa7624", "d09a34", "ecc256", "fae28e"),
    "brass": ramp("42300e", "6e4e1c", "9a702c", "bf9040", "dcb262", "f0d48e"),
    "copper": ramp("441e0c", "70341a", "9c5028", "c0703a", "dc9458", "f0ba86"),
    "wood": ramp("2e1608", "4c2a0e", "6a4016", "885822", "a4702e", "c08a3e"),
    "wood_l": ramp("54300c", "804e16", "a86e22", "c88e32", "e0aa46", "f0c464"),
    "wood_d": ramp("1e1006", "301a0a", "442810", "5a3818", "704a22", "86602e"),
    # 1.51 (V2, passe 2) : bois rouge plus profond et toit rouge-orangé, comme sur les cases
    "wood_r": ramp("2c0c06", "48160a", "642210", "823018", "9c4220", "b4562a"),
    "roof": ramp("3e1006", "64200c", "8a3412", "ac4c1a", "c86a26", "e08c3c"),
    "cloth": ramp("320a06", "52120c", "721c14", "90281c", "aa3826", "c24e32"),
    # 1.51 (V2, passe 2) : toile crème chaude (case 20)
    "canvas": ramp("a0844c", "c2a468", "dcc086", "eed6a2", "f8e8be", "fef6dc"),
    "leather": ramp("340e08", "541810", "742416", "90321e", "a84228", "be5834"),
    "steel": ramp("4c4c4a", "6a6a66", "888882", "a6a69e", "c2c2ba", "deded6"),
    "tire": ramp("121110", "1c1a18", "272421", "34302b", "433e37", "554f46"),
    "stone": ramp("26221d", "39332c", "4e463c", "64594c", "7c705f", "958874"),
    "sack": ramp("54402a", "74583a", "947650", "ae9068", "c4a87e", "d8c094"),
    "rope": ramp("4a3a20", "6a5430", "8a7044", "a88c5a", "c2a674", "d8c090"),
    "glow": ramp("b05410", "d8781c", "f2a02e", "ffc458", "ffe496", "fff8dc"),
    "fire": ramp("801c06", "c4420c", "f07218", "ffa230", "ffd262", "fff2b4"),
    "p_violet": ramp("2e1640", "4a2468", "683c90", "8a58b4", "ac80d4", "d2b4ee"),
    "p_rose": ramp("50182e", "80264c", "aa3e6c", "cc5e8c", "e888b0", "f8b8d4"),
    "p_magenta": ramp("440e3a", "721860", "9c2884", "c040a4", "dc6cc2", "f2a4e0"),
    "p_rouge": ramp("440c0c", "721812", "9e281c", "c4402c", "e2664a", "f69c7a"),
    "p_ambre": ramp("4a2a08", "7a4610", "a8661a", "cc8a28", "e8ae44", "f8d47c"),
    "glass": ramp("2a3438", "3e4c50", "56686a", "708484", "8ea2a0", "b0c4c0"),
    "black": ramp("0c0a08", "121010", "181614", "201d1a", "282420", "302b26"),
    "grass": ramp("2e4a16", "3a5a1c", "466a22", "527a2a", "5e8832", "6c963a"),
}
PAL["glow_b"] = PAL["glow"]


def _value_noise(rng, w, h, cu, cv):
    """Bruit de valeur lissé, cellules de cu x cv texels."""
    gw, gh = int(math.ceil(w / cu)) + 2, int(math.ceil(h / cv)) + 2
    g = rng.random((gh, gw))
    ys = np.arange(h) / cv
    xs = np.arange(w) / cu
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]
    d = g[np.ix_(y0 + 1, x0 + 1)]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def _gain_teinte(c, gl, gs):
    """1.54 (V2l) : gain de saturation (écart à la luma) puis de luma, sans changer la teinte : un pixel qui dépasse
    255 est ramené en bloc (ses trois canaux), pas écrêté canal par canal."""
    c = np.asarray(c, float)
    y = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
    o = np.maximum(y + (c - y) * gs, 0) * gl
    m = o.max(axis=-1, keepdims=True)
    o = np.where(m > 255, o * 255 / np.maximum(m, 1e-6), o)
    return np.clip(o, 0, 255)


class Tile:
    """Une tuile de texture (une face), peinte en champ scalaire puis quantifiée sur une palette."""

    def __init__(self, w, h, face, seed, dims):
        self.w, self.h, self.face, self.dims = w, h, face, dims
        self.rng = np.random.default_rng(seed)
        self.rgb = np.zeros((h, w, 3), float)
        self.alpha = np.full((h, w), 255, np.uint8)
        self.v = np.full((h, w), 0.5)

    # -- champ
    def noise(self, amp, cu=1.0, cv=1.0):
        if cu <= 1 and cv <= 1:
            self.v += (self.rng.random((self.h, self.w)) - 0.5) * 2 * amp
        else:
            self.v += (_value_noise(self.rng, self.w, self.h, max(cu, 1), max(cv, 1)) - 0.5) * 2 * amp

    def bevel(self, k=0.16, width=1):
        if self.w < 3 or self.h < 3:
            return
        for i in range(min(width, self.w // 3, self.h // 3)):
            f = k * (1 - i / max(width, 1))
            self.v[i, i:self.w - i] += f
            self.v[i:self.h - i, i] += f * 0.6
            self.v[self.h - 1 - i, i:self.w - i] -= f * 1.2
            self.v[i:self.h - i, self.w - 1 - i] -= f * 0.8

    def quant(self, pal):
        """1.51 (V2, passe 2) : la rampe de 6 tons est affinée en 11 demi-tons (comme le peintre « peint » des
        animaux) ; l'indice rendu reste celui de la rampe de 6 tons (pour les décors qui s'en servent)."""
        p = PAL[pal] if isinstance(pal, str) else pal
        n = len(p)
        f = np.clip(self.v * (n - 1), 0, n - 1)
        fi = np.clip(np.round(f * 2) / 2, 0, n - 1)
        lo = np.floor(fi).astype(int)
        hi = np.minimum(lo + 1, n - 1)
        a = (fi - lo)[..., None]
        self.rgb = p[lo] * (1 - a) + p[hi] * a
        return np.clip(np.round(f), 0, n - 1).astype(int)

    # -- dessin direct
    def px(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.rgb[y, x] = col

    def rect(self, x0, y0, x1, y1, col):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        if x1 > x0 and y1 > y0:
            self.rgb[y0:y1, x0:x1] = col

    def frame(self, x0, y0, x1, y1, col, t=1):
        self.rect(x0, y0, x1, y0 + t, col)
        self.rect(x0, y1 - t, x1, y1, col)
        self.rect(x0, y0, x0 + t, y1, col)
        self.rect(x1 - t, y0, x1, y1, col)

    def rivet(self, x, y, pal="iron"):
        p = PAL[pal]
        self.px(x, y, p[5])
        self.px(x + 1, y, p[3])
        self.px(x, y + 1, p[2])
        self.px(x + 1, y + 1, p[0])

    def mask_paint(self, mask, pal, base=0.6, amp=0.12, bevel=True):
        """Peint une forme (masque booléen h x w) : palette, léger relief en haut à gauche, ombre en bas à droite."""
        p = PAL[pal] if isinstance(pal, str) else pal
        v = np.full((self.h, self.w), base) + (self.rng.random((self.h, self.w)) - 0.5) * amp
        if bevel:
            up = np.zeros_like(mask)
            up[1:, :] = mask[:-1, :]
            lf = np.zeros_like(mask)
            lf[:, 1:] = mask[:, :-1]
            dn = np.zeros_like(mask)
            dn[:-1, :] = mask[1:, :]
            rt = np.zeros_like(mask)
            rt[:, :-1] = mask[:, 1:]
            v = v + np.where(mask & ~up, 0.22, 0) + np.where(mask & ~lf, 0.1, 0)
            v = v - np.where(mask & ~dn, 0.25, 0) - np.where(mask & ~rt, 0.12, 0)
        idx = np.clip(np.round(v * (len(p) - 1)), 0, len(p) - 1).astype(int)
        self.rgb[mask] = p[idx][mask]
        # ombre portée d'un texel en bas à droite, hors de la forme
        sh = np.zeros_like(mask)
        sh[1:, 1:] = mask[:-1, :-1]
        sh &= ~mask
        self.rgb[sh] = self.rgb[sh] * 0.62

    def image(self):
        out = np.zeros((self.h, self.w, 4), np.uint8)
        out[..., :3] = np.clip(self.rgb, 0, 255).astype(np.uint8)
        out[..., 3] = self.alpha
        return out


# ---------------------------------------------------------------- matériaux
def _grain_axis(t):
    """Fil du bois : le long de la plus grande dimension de la face (0 = horizontal, 1 = vertical)."""
    w, h = t.dims
    return 0 if w >= h else 1


def m_planks(t, pal, axis=None, plank=None, knots=True, seams=True):
    """Planches peintes (1.51, V2, passe 2) : fil net à deux ou trois tons par bandes de rangées, veines sombres
    rompues, taches douces allongées, joints sombres soulignés d'un trait clair, liseré clair en haut (biseau)."""
    axis = _grain_axis(t) if axis is None else axis
    w, h = t.w, t.h
    n, L = (h, w) if axis == 0 else (w, h)
    t.v[:] = 0.5
    if axis == 0:
        t.noise(0.06, cu=max(6, w / 2), cv=2.0)
    else:
        t.noise(0.06, cu=2.0, cv=max(6, h / 2))
    t.noise(0.018)
    # fil : un ton parmi trois par bande de 1 à 3 rangées
    tones = (-0.06, 0.0, 0.05)
    row = np.zeros(n)
    i = 0
    while i < n:
        k = int(t.rng.integers(1, 4))
        row[i:i + k] = tones[int(t.rng.integers(0, 3))]
        i += k
    # veines sombres rompues (traits de 3 à 9 texels le long du fil)
    vein = np.zeros((n, L))
    for _ in range(max(1, n * L // 40)):
        r = int(t.rng.integers(0, n))
        a = int(t.rng.integers(0, max(1, L - 2)))
        vein[r, a:a + int(t.rng.integers(3, 10))] = -0.09
    field = row[:, None] + vein
    t.v += field if axis == 0 else field.T
    pw = plank or max(5, min(9, n // 2 if n >= 10 else n))
    if seams and n >= 8:
        off = int(t.rng.integers(0, pw))
        for i in range(1, n - 1):
            if (i + off) % pw == 0:
                if axis == 0:
                    t.v[i, :] -= 0.26
                    t.v[i + 1, :] += 0.07
                else:
                    t.v[:, i] -= 0.26
                    t.v[:, i + 1] += 0.07
        # joints en bout de planche
        if L >= 24:
            for k in range(0, n, pw):
                cut = int(t.rng.integers(L // 4, 3 * L // 4))
                if axis == 0:
                    t.v[k:k + pw, cut] -= 0.26
                    t.v[k:k + pw, min(L - 1, cut + 1)] += 0.05
                else:
                    t.v[cut, k:k + pw] -= 0.26
                    t.v[min(L - 1, cut + 1), k:k + pw] += 0.05
    if knots and w * h > 260:
        for _ in range(int(w * h / 700) + (1 if t.rng.random() < 0.4 else 0)):
            x, y = int(t.rng.integers(2, max(3, w - 3))), int(t.rng.integers(2, max(3, h - 3)))
            t.v[y, x] -= 0.24
            t.v[y, min(w - 1, x + 1)] -= 0.16
            t.v[max(0, y - 1), x] += 0.06
    t.bevel(0.14)
    t.quant(pal)


def m_metal(t, pal="iron", rivets=True, rust=0.10, streaks=True):
    # 1.51 (V2, passe 2) : fer sombre propre : taches douces, grain fin léger, arête haute claire
    t.noise(0.06, cu=5, cv=5)
    t.noise(0.022)
    if streaks:
        # coulures verticales, discrètes
        for _ in range(max(1, t.w // 10)):
            x = int(t.rng.integers(0, t.w))
            y0 = int(t.rng.integers(0, max(1, t.h)))
            t.v[y0:, x] -= 0.035
    t.bevel(0.22, width=2 if min(t.w, t.h) >= 10 else 1)
    idx = t.quant(pal)
    if rust:
        # rouille et laiton terni en petites taches (jamais de grandes plaques), plus denses vers le bas et les bords
        bias = np.linspace(0.0, 1.0, t.h)[:, None] * 0.6 + 0.4
        edge = np.zeros((t.h, t.w))
        edge[:2, :] = edge[-2:, :] = edge[:, :2] = edge[:, -2:] = 0.6
        # 1.51 (V2) : métal plus propre, comme sur les cases : moins de taches de rouille (passe 2 : encore moins,
        # et plus sombres)
        prob = (rust * 0.55 * bias + rust * edge * 0.5) * 0.3
        m = t.rng.random((t.h, t.w)) < prob
        # quelques taches de 2 texels
        m2 = np.zeros_like(m)
        m2[:, 1:] = m[:, :-1] & (t.rng.random((t.h, t.w - 1)) < 0.4)
        m |= m2
        r = PAL["rust"]
        ri = np.clip(idx[m] - 1 + t.rng.integers(0, 2, size=idx[m].shape), 0, 4)
        t.rgb[m] = r[ri]
    if rivets and t.w >= 8 and t.h >= 8:
        for x, y in ((2, 2), (t.w - 4, 2), (2, t.h - 4), (t.w - 4, t.h - 4)):
            t.rivet(x, y, pal if pal in ("iron", "iron_d", "steel") else "iron")
        if t.w >= 40:
            for x in range(16, t.w - 12, 16):
                t.rivet(x, 2, "iron")
                t.rivet(x, t.h - 4, "iron")
        if t.h >= 40:
            for y in range(16, t.h - 12, 16):
                t.rivet(2, y, "iron")
                t.rivet(t.w - 4, y, "iron")


def m_shiny(t, pal="gold", rivets=False):
    # 1.51 (V2, passe 2) : laiton et or à reflet : clair en haut, sombre en bas, une bande de reflet en biais,
    # arête haute au ton le plus clair, à peine patiné
    t.v[:] = 0.56
    t.noise(0.04, cu=3, cv=3)
    t.noise(0.015)
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    t.v += np.linspace(0.12, -0.14, t.h)[:, None]
    c = (t.w + t.h) * (0.32 + 0.2 * t.rng.random())
    bw = max(1.5, 0.16 * (t.w + t.h))
    t.v += 0.2 * np.exp(-(((xx * 0.7 + yy) - c) / bw) ** 2)
    t.bevel(0.26, width=2 if min(t.w, t.h) >= 8 else 1)
    if t.h >= 3:
        t.v[0, :] += 0.12
    t.quant(pal)
    if t.w * t.h > 60:
        # quelques taches de patine
        m = t.rng.random((t.h, t.w)) < 0.012
        t.rgb[m] = PAL[pal][1]
        if pal == "brass":
            # 1.50.3 : laiton patiné, taches vert-de-gris (1.51, passe 2 : rares)
            m2 = (t.rng.random((t.h, t.w)) < 0.012) & ~m
            t.rgb[m2] = t.rgb[m2] * 0.6 + np.array([86.0, 104.0, 70.0]) * 0.4
    if rivets and t.w >= 8 and t.h >= 8:
        for x, y in ((2, 2), (t.w - 4, 2), (2, t.h - 4), (t.w - 4, t.h - 4)):
            t.rivet(x, y, pal)


def m_cloth(t, pal="cloth", folds=True):
    if folds:
        xx = np.arange(t.w)
        ph = t.rng.random() * 6
        t.v += (0.10 * np.sin(xx / 2.6 + ph) + 0.05 * np.sin(xx / 1.3 + ph * 2))[None, :]
    t.noise(0.05, cu=3, cv=5)
    t.noise(0.02)
    t.v += np.linspace(0.08, -0.08, t.h)[:, None]
    t.quant(pal)


def m_canvas(t, pal="canvas"):
    # 1.51 (V2, passe 2) : toile crème propre : plis doux verticaux, coutures fines, à peine plus sombre en bas
    xx = np.arange(t.w)
    ph = t.rng.random() * 6
    t.v += (0.05 * np.sin(xx / 3.1 + ph))[None, :]
    t.noise(0.04, cu=4, cv=6)
    t.noise(0.015)
    for x in range(8, t.w, 16):
        t.v[:, x] -= 0.08
    t.v += np.linspace(0.08, -0.06, t.h)[:, None]
    t.quant(pal)


def m_leather(t, pal="leather"):
    t.noise(0.06, cu=3, cv=3)
    t.noise(0.04)
    t.bevel(0.2, width=2 if min(t.w, t.h) >= 8 else 1)
    t.quant(pal)
    if t.w >= 10 and t.h >= 8:
        for y in range(4, t.h - 3, 6):
            for x in range(4 + (y // 6 % 2) * 3, t.w - 3, 6):
                t.px(x, y, PAL[pal][0])
                t.px(x - 1, y - 1, PAL[pal][4])


def m_tire(t):
    t.noise(0.06)
    t.bevel(0.16)
    t.quant("tire")
    if t.face in ("up", "down", "north", "south") and t.w >= 6:
        for x in range(1, t.w, 4):
            t.rect(x, 0, x + 1, t.h, PAL["tire"][0])


def m_stone(t):
    t.noise(0.12, cu=3, cv=3)
    t.noise(0.08)
    t.bevel(0.16, width=2 if min(t.w, t.h) >= 10 else 1)
    t.quant("stone")
    m = t.rng.random((t.h, t.w)) < 0.06
    t.rgb[m] = PAL["rust"][2]


def m_sack(t):
    t.noise(0.08, cu=3, cv=3)
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    t.v += 0.05 * ((xx + yy) % 2)
    t.bevel(0.2, width=2)
    t.quant("sack")


def m_rope(t):
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    t.v += 0.14 * (((xx + yy) % 3) == 0) - 0.08 * (((xx + yy) % 3) == 2)
    t.noise(0.04)
    t.quant("rope")


def m_glow(t, pal="glow"):
    """Verre allumé : clair au centre, plus orangé vers le bord, croisillon fin si la face est assez grande."""
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    cx, cy = (t.w - 1) / 2, (t.h - 1) / 2 + t.h * 0.08
    r = np.sqrt(((xx - cx) / max(1, t.w / 2)) ** 2 + ((yy - cy) / max(1, t.h / 2)) ** 2)
    # 1.53 (V2e) : en jeu, la face est ombrée comme les autres (x 0,6 à 0,8) : le verre presque tout crème de 1.53.3
    # y paraissait beige, éteint ; cœur blanc plus petit, verre surtout ambre et orangé vers le bord (photos)
    t.v = 0.98 - 0.72 * r ** 0.7
    t.noise(0.05)
    t.quant(pal)


def m_fire(t):
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    fl = np.sin(xx * 1.7 + t.rng.random() * 5) * 0.12
    t.v = 0.35 + (yy / max(1, t.h - 1)) * 0.6 + fl
    t.noise(0.10)
    t.quant("fire")


def m_potion(t, pal):
    """Fiole : verre teinté, liquide plus sombre en bas, reflet clair."""
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    t.v = 0.55 + 0.25 * (yy / max(1, t.h - 1)) * 0 - 0.15 * (yy > t.h * 0.35)
    t.v = np.where(yy > t.h * 0.3, 0.45 + 0.2 * (1 - yy / max(1, t.h)), 0.7)
    t.noise(0.05)
    t.quant(pal)
    if t.w >= 3 and t.h >= 4:
        t.rect(1, 1, 2, max(2, t.h - 2), PAL[pal][5])


def m_flat(t, pal, lvl=0.5, amp=0.08):
    t.v[:] = lvl
    t.noise(amp)
    t.bevel(0.1)
    t.quant(pal)


MATS = {
    "wood": lambda t: m_planks(t, "wood"),
    "wood_h": lambda t: m_planks(t, "wood", axis=0),
    "wood_v": lambda t: m_planks(t, "wood", axis=1),
    "wood_l": lambda t: m_planks(t, "wood_l"),
    "wood_lh": lambda t: m_planks(t, "wood_l", axis=0),
    "wood_lv": lambda t: m_planks(t, "wood_l", axis=1),
    "wood_d": lambda t: m_planks(t, "wood_d"),
    "wood_dv": lambda t: m_planks(t, "wood_d", axis=1),
    "wood_r": lambda t: m_planks(t, "wood_r", seams=False, knots=False),
    "beam": lambda t: m_planks(t, "wood", seams=False),
    "beam_d": lambda t: m_planks(t, "wood_d", seams=False),
    "beam_l": lambda t: m_planks(t, "wood_l", seams=False),
    "roof": lambda t: m_planks(t, "roof", axis=1, plank=7, knots=False),
    "roof_s": lambda t: m_planks(t, "roof", seams=False, knots=False),
    "iron": lambda t: m_metal(t, "iron"),
    "iron_plain": lambda t: m_metal(t, "iron", rivets=False, rust=0.06),
    "iron_d": lambda t: m_metal(t, "iron_d", rivets=False, rust=0.08),
    "iron_dr": lambda t: m_metal(t, "iron_d", rivets=True, rust=0.08),
    "steel": lambda t: m_metal(t, "steel", rivets=True, rust=0.03, streaks=False),
    "steel_plain": lambda t: m_metal(t, "steel", rivets=False, rust=0.02, streaks=False),
    "gold": lambda t: m_shiny(t, "gold"),
    "gold_r": lambda t: m_shiny(t, "gold", rivets=True),
    "brass": lambda t: m_shiny(t, "brass"),
    "copper": lambda t: m_shiny(t, "copper"),
    "cloth": lambda t: m_cloth(t, "cloth"),
    "cloth_flat": lambda t: m_cloth(t, "cloth", folds=False),
    "canvas": lambda t: m_canvas(t),
    "leather": lambda t: m_leather(t),
    "tire": m_tire,
    "stone": m_stone,
    "sack": m_sack,
    "rope": m_rope,
    "glow": lambda t: m_glow(t),
    "fire": m_fire,
    "black": lambda t: m_flat(t, "black", 0.4, 0.1),
    "glass": lambda t: m_flat(t, "glass", 0.55, 0.12),
    "p_violet": lambda t: m_potion(t, "p_violet"),
    "p_rose": lambda t: m_potion(t, "p_rose"),
    "p_magenta": lambda t: m_potion(t, "p_magenta"),
    "p_rouge": lambda t: m_potion(t, "p_rouge"),
    "p_ambre": lambda t: m_potion(t, "p_ambre"),
}


# ---------------------------------------------------------------- décors peints (après le matériau)
def _shape(w, h, fn):
    yy, xx = np.mgrid[0:h, 0:w]
    return fn((xx + 0.5) / w, (yy + 0.5) / h)


def gear_mask(S, teeth=8):
    yy, xx = np.mgrid[0:S, 0:S]
    c = (S - 1) / 2
    x, y = (xx - c) / (S / 2), (yy - c) / (S / 2)
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    tooth = (r < 0.98) & (r > 0.6) & (((a / (2 * np.pi / teeth)) % 1.0) < 0.5)
    ring = (r < 0.72) & (r > 0.38)
    spokes = (r <= 0.42) & (np.abs(((a / (2 * np.pi / 4)) % 1.0) - 0.5) > 0.36)
    hub = r < 0.2
    hole = r < 0.08
    return (tooth | ring | spokes | hub) & ~hole


def d_gear(t, frac=0.78, pal="gold"):
    S = int(min(t.w, t.h) * frac)
    if S < 5:
        return
    m = gear_mask(S)
    full = np.zeros((t.h, t.w), bool)
    x0, y0 = (t.w - S) // 2, (t.h - S) // 2
    full[y0:y0 + S, x0:x0 + S] = m
    t.mask_paint(full, pal, base=0.62)


def _lion_big(S=4):
    """1.51 (V2, passe 2) : lion rampant tourné vers la gauche, dessiné en formes simples (crinière en étoile, gueule
    ouverte, pattes avant levées à griffes, une patte arrière levée, queue en S à touffe) sur une grille de 120 x 150,
    agrandie S fois ; réduit ensuite à la taille voulue en gardant ses proportions (l'ancien lion en caractères,
    étiré en hauteur dans l'écu, ressemblait à un cheval)."""
    from PIL import ImageDraw
    W, H = 120 * S, 150 * S
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)

    def P(*pts):
        return [(x * S, y * S) for x, y in pts]

    def line(pts, w):
        d.line(P(*pts), fill=255, width=int(w * S), joint="curve")
        for (x, y) in pts:
            d.ellipse(P((x - w / 2, y - w / 2), (x + w / 2, y + w / 2)), fill=255)

    cx, cy = 55, 40
    star = []
    for k in range(22):
        a = math.pi * k / 11 - math.pi / 2
        r = 27 if k % 2 == 0 else 19
        star.append((cx + r * math.cos(a), cy + r * 1.15 * math.sin(a)))
    d.polygon(P(*star), fill=255)
    d.polygon(P((44, 24), (26, 26), (24, 33), (40, 34)), fill=255)
    d.polygon(P((40, 39), (27, 40), (28, 45), (44, 48)), fill=255)
    d.polygon(P((25, 34.2), (40, 34.6), (40, 38.6), (27, 39.6)), fill=0)
    d.polygon(P((42, 50), (72, 48), (88, 90), (97, 112), (68, 121), (58, 98), (44, 72)), fill=255)
    line([(50, 58), (34, 56), (17, 48)], 10)
    line([(52, 76), (35, 78), (18, 74)], 10)
    for (x, y) in ((17, 48), (18, 74)):
        for dy in (-4, 0, 4):
            line([(x, y + dy * 0.6), (x - 6, y + dy)], 2.2)
    line([(72, 108), (54, 124), (44, 140)], 13)
    line([(44, 140), (30, 142)], 6)
    line([(84, 110), (90, 128), (88, 144)], 14)
    line([(88, 144), (104, 146)], 6)
    for (x, y) in ((30, 142), (104, 146)):
        sg = -1 if x < 60 else 1
        for dy in (-3, 0, 3):
            line([(x, y + dy * 0.4), (x + sg * 5, y + dy)], 2.0)
    line([(92, 106), (106, 100), (112, 84), (104, 70), (108, 56)], 6)
    tuft = []
    for k in range(14):
        a = math.pi * k / 7
        r = 9 if k % 2 == 0 else 5
        tuft.append((109 + r * math.cos(a), 50 + r * math.sin(a)))
    d.polygon(P(*tuft), fill=255)
    eye = Image.new("L", (W, H), 0)
    ImageDraw.Draw(eye).ellipse(P((43, 27), (48, 32)), fill=255)
    return im, eye


_LION_IMG = []


def lion_mask(w, h):
    """Masque du lion (et de son œil) dans un cadre w x h : proportions gardées, centré."""
    if not _LION_IMG:
        _LION_IMG.extend(_lion_big())
    big, beye = _LION_IMG
    W0, H0 = big.size
    s = min(w / W0, h / H0)
    mw, mh = max(1, int(round(W0 * s))), max(1, int(round(H0 * s)))
    ox, oy = (w - mw) // 2, (h - mh) // 2
    a = np.asarray(big.resize((mw, mh), Image.BOX), float) / 255.0
    e = np.asarray(beye.resize((mw, mh), Image.BOX), float) / 255.0
    m = np.zeros((h, w), bool)
    eye = np.zeros((h, w), bool)
    m[oy:oy + mh, ox:ox + mw] = a > 0.45
    eye[oy:oy + mh, ox:ox + mw] = (e > 0.35) & (a > 0.45)
    return m, eye


def shield_mask(w, h):
    """Écu : haut droit, flancs droits puis pointe arrondie."""
    def f(x, y):
        inside = (np.abs(x - 0.5) < 0.5)
        lower = y > 0.55
        rr = np.hypot((x - 0.5) / 0.5, (y - 0.55) / 0.45)
        return inside & ((~lower) | (rr < 1.0))
    return _shape(w, h, f)


def d_lion_shield(t, frac=0.62, cy=0.5):
    """Écu rouge cerné d'or, lion d'or rampant (l'emblème de la voile et des plaques)."""
    sw = max(9, int(t.w * frac))
    sh = max(11, int(sw * 1.25))
    if sh > t.h * 0.86:
        sh = int(t.h * 0.86)
        sw = int(sh / 1.25)
    x0, y0 = (t.w - sw) // 2, int(t.h * cy - sh / 2)
    sm = np.zeros((t.h, t.w), bool)
    sm[y0:y0 + sh, x0:x0 + sw] = shield_mask(sw, sh)
    # bordure d'or (2 texels) puis champ rouge
    inner = np.zeros_like(sm)
    b = 2 if sw >= 14 else 1
    inner[y0 + b:y0 + sh - b, x0 + b:x0 + sw - b] = shield_mask(sw - 2 * b, sh - 2 * b)
    t.mask_paint(sm, "gold", base=0.66)
    field = np.zeros((t.h, t.w), bool)
    field[inner] = True
    t.rgb[field] = PAL["cloth"][2]
    nz = t.rng.random((t.h, t.w)) < 0.12
    t.rgb[field & nz] = PAL["cloth"][1]
    # ornements d'or aux coins de l'écu
    for (cx, cyy) in ((x0 - 1, y0 + 1), (x0 + sw, y0 + 1)):
        for dx, dy in ((0, 0), (0, 1), (1, 0)):
            t.px(cx + dx - (1 if cx > x0 else 0), cyy + dy, PAL["gold"][4])
    lw, lh = sw - 2 * b - 2, sh - 2 * b - 3
    if lw >= 6 and lh >= 7:
        lm, eye = lion_mask(lw, lh)
        full = np.zeros_like(sm)
        full[y0 + b + 1:y0 + b + 1 + lh, x0 + b + 1:x0 + b + 1 + lw] = lm
        full &= inner
        t.mask_paint(full, "gold", base=0.7, amp=0.1)
        ys, xs = np.nonzero(eye)
        for y, x in zip(ys, xs):
            t.px(x0 + b + 1 + x, y0 + b + 1 + y, PAL["cloth"][1])


def d_lion_half(t, part):
    """1.50.3 : moitié haute (part 0) ou basse (part 1) de l'écu de la voile, pour un écu peint sur deux panneaux de
    même hauteur (la voile gonflée) : l'écu est peint sur une tuile double, puis coupé."""
    tmp = Tile(t.w, 2 * t.h, t.face, 12345, t.dims)
    tmp.rgb = np.vstack([t.rgb, t.rgb]).copy()
    d_lion_shield(tmp, 0.96, 0.5)
    t.rgb = tmp.rgb[part * t.h:(part + 1) * t.h].copy()


def d_lion_plate(t):
    """Plaque peinte : panneau rouge bordé d'or, lion d'or (sans écu)."""
    t.rect(1, 1, t.w - 1, t.h - 1, PAL["gold"][3])
    t.rect(2, 2, t.w - 2, t.h - 2, PAL["cloth"][2])
    nz = t.rng.random((t.h, t.w)) < 0.12
    inner = np.zeros((t.h, t.w), bool)
    inner[2:t.h - 2, 2:t.w - 2] = True
    t.rgb[inner & nz] = PAL["cloth"][1]
    lw, lh = t.w - 6, min(t.h - 6, int((t.w - 6) * 1.2))
    if lw >= 6 and lh >= 7:
        lm, eye = lion_mask(lw, lh)
        full = np.zeros((t.h, t.w), bool)
        y0 = (t.h - lh) // 2
        full[y0:y0 + lh, 3:3 + lw] = lm
        t.mask_paint(full, "gold", base=0.7, amp=0.1)


def d_filigree(t):
    """Filigrane d'or symétrique (panneaux de la cabine) : médaillon, volutes, crosses."""
    w, h = t.w, t.h
    m = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, h * 0.45
    s = min(w, h) / 2
    r = np.hypot((xx - cx) / s, (yy - cy) / s)
    m |= (np.abs(r - 0.34) < 0.09)
    m |= (r < 0.14)
    # volutes de part et d'autre (spirales)
    for side in (-1, 1):
        ox, oy = cx + side * s * 0.62, cy - s * 0.25
        rr = np.hypot((xx - ox) / s, (yy - oy) / s)
        aa = np.arctan2(yy - oy, (xx - ox) * side)
        spiral = np.abs(rr - (0.1 + 0.08 * ((aa + np.pi) / (2 * np.pi)))) < 0.06
        m |= spiral & (rr < 0.26)
        ox2, oy2 = cx + side * s * 0.55, cy + s * 0.55
        rr2 = np.hypot((xx - ox2) / s, (yy - oy2) / s)
        m |= (np.abs(rr2 - 0.18) < 0.07) & ((yy - oy2) * 1 < 0)
        # tige verticale et crosse
        m |= (np.abs(xx - (cx + side * s * 0.36)) < max(0.8, s * 0.07)) & (np.abs(yy - cy - s * 0.15) < s * 0.55)
    m |= (np.abs(yy - (cy + s * 0.75)) < max(0.8, s * 0.07)) & (np.abs(xx - cx) < s * 0.6)
    m |= (np.abs(xx - cx) < max(0.8, s * 0.07)) & (yy > cy + s * 0.3) & (yy < cy + s * 0.75)
    # coins
    k = max(2, int(min(w, h) * 0.12))
    for (x0, y0, dx, dy) in ((2, 2, 1, 1), (w - 3, 2, -1, 1), (2, h - 3, 1, -1), (w - 3, h - 3, -1, -1)):
        for i in range(k):
            for (x, y) in ((x0 + dx * i, y0), (x0, y0 + dy * i)):
                if 0 <= x < w and 0 <= y < h:
                    m[y, x] = True
    t.mask_paint(m, "gold", base=0.66, amp=0.12)


# 1.54 (V2n) : cœur des vitres, jaune crème comme sur les photos (254, 248, 189), mais plus clair : en jeu, une lueur
# à l'arrêt sort à 0,937 de sa texture (le ton fff8dc de 247 de luma ressort en (239, 232, 207), 231) ; celui-ci, de
# 249 de luma, ressort vers (239, 238, 193), 233 : au-dessus de 230 sans blanchir
COEUR = np.array([255, 254, 206], float)


def d_window(t, panes=2, frame_pal="gold", glass="glow", clair=0.0, bord=None, coeur=0.0):
    """Fenêtre à petits bois : cadre doré, carreaux allumés (à mettre sur un élément glow*). clair (1.54, V2l) :
    éclaircit les carreaux (cœur clair plus large), pas le cadre ; bord : largeur du cadre en texels (2 sur les
    grandes vitres, 1 sur les petites par défaut) ; coeur (1.54, V2n) : demi-axes, en fraction du carreau, d'un cœur
    crème (COEUR) au milieu de chaque carreau (le dégradé autour vient de clair)."""
    w, h = t.w, t.h
    b = bord if bord is not None else (2 if min(w, h) >= 10 else 1)
    yy, xx = np.mgrid[0:h, 0:w]
    gl = np.zeros((h, w), bool)
    gl[b:h - b, b:w - b] = True
    cx = (w - 1) / 2
    r = np.sqrt(((xx - cx) / max(1, w / 2)) ** 2 + ((yy - h * 0.55) / max(1, h / 2)) ** 2)
    # 1.53 (V2e) : carreaux surtout ambre (voir m_glow), cœur clair plus petit
    v = 0.98 + clair - 0.72 * r ** 0.7 + (t.rng.random((h, w)) - 0.5) * 0.1
    p = PAL[glass]
    idx = np.clip(np.round(v * 5), 0, 5).astype(int)
    t.rgb[gl] = p[idx][gl]
    fr = ~gl
    bois = []
    if panes >= 2 and w >= 7:
        for k in range(1, panes):
            x = int(round(w * k / panes)) - 1
            bois.append((x, x + max(1, b - 1) + (1 if w >= 12 else 0)))
            fr[:, bois[-1][0]:bois[-1][1]] = True
    if coeur > 0:
        # 1.54 (V2n) : contre-revue A2k : aucun pixel des vitres de la moto, du marchand et de la locomobile ne
        # passait 230 en jeu (23, 17 et 5 % sur les photos) : le cœur clair de la vitre tombait sous le petit bois du
        # milieu. Un cœur par carreau, comme sur les photos (une flamme derrière chaque carreau), crème chaud et pas
        # blanc (pas de halo blanc de nuit). Sans anneau au ton 4 autour : sur des carreaux de 4 texels, il couvrait
        # presque tout le carreau (52 % des texels au-dessus de 200 en jeu, contre 35 à 38 % sur les photos)
        bords = [b] + [x for bb in bois for x in bb] + [w - b]
        cy, hh = (h - 1) / 2 + h * 0.05, max(1.0, (h - 2 * b) / 2)
        for a, c in zip(bords[0::2], bords[1::2]):
            if c - a < 2:
                continue
            cxp, hw = (a + c - 1) / 2, (c - a) / 2
            e = np.sqrt(((xx - cxp) / hw) ** 2 + ((yy - cy) / hh) ** 2)
            t.rgb[(xx >= a) & (xx < c) & gl & (e < coeur)] = COEUR
    if h >= 12:
        fr[h // 2 - (0 if h < 16 else 1):h // 2 + 1, :] |= False
    fv = 0.6 + (t.rng.random((h, w)) - 0.5) * 0.15
    fv[:b, :] += 0.2
    fv[h - b:, :] -= 0.2
    fi = np.clip(np.round(fv * 5), 0, 5).astype(int)
    t.rgb[fr] = PAL[frame_pal][fi][fr]


def d_drawer(t):
    w, h = t.w, t.h
    t.frame(1, 1, w - 1, h - 1, PAL["wood_d"][1])
    t.frame(2, 2, w - 2, h - 2, PAL["gold"][4] if w > 12 else PAL["gold"][3])
    cx, cy = w // 2, h // 2
    t.rect(cx - 2, cy - 1, cx + 2, cy + 2, PAL["steel"][4])
    t.rect(cx - 1, cy, cx + 1, cy + 1, PAL["steel"][1])


def d_crate(t, pal="gold"):
    """Caisse : coins et bandes de métal, serrure au milieu du haut."""
    w, h = t.w, t.h
    p = PAL[pal]
    t.frame(0, 0, w, h, p[2], t=2 if min(w, h) >= 12 else 1)
    t.rect(0, 0, w, 1, p[4])
    k = max(3, min(w, h) // 4)
    for (x0, y0) in ((0, 0), (w - k, 0), (0, h - k), (w - k, h - k)):
        t.rect(x0, y0, x0 + k, y0 + k, p[3])
        t.px(x0 + k // 2, y0 + k // 2, PAL["iron"][5])
    if w >= 10 and h >= 10:
        cx = w // 2
        t.rect(cx - 2, 2, cx + 2, 6, p[4])
        t.rect(cx - 1, 3, cx + 1, 5, PAL["iron"][0])


def d_motif(t, pal="gold"):
    """Motif doré des caisses du traîneau (losange et volutes)."""
    w, h = t.w, t.h
    def f(x, y):
        dia = np.abs(np.abs(x - 0.5) + np.abs(y - 0.5) - 0.28) < 0.06
        dot = np.hypot(x - 0.5, y - 0.5) < 0.08
        arms = (np.abs(x - 0.5) < 0.04) & (np.abs(y - 0.5) < 0.42) | (np.abs(y - 0.5) < 0.04) & (np.abs(x - 0.5) < 0.42)
        return dia | dot | arms
    m = _shape(w, h, f)
    t.mask_paint(m, pal, base=0.64)


def d_bands(t, pal="iron", n=2):
    w, h = t.w, t.h
    for k in range(n):
        x = int(w * (k + 1) / (n + 1)) - 1
        t.rect(x, 0, x + 2, h, PAL[pal][3])
        t.rect(x + 1, 0, x + 2, h, PAL[pal][1])
        for y in range(2, h - 1, 6):
            t.px(x, y, PAL[pal][5])


def d_grille(t):
    w, h = t.w, t.h
    for y in range(3, h - 3, 3):
        t.rect(3, y, w - 3, y + 1, PAL["iron_d"][0])


def d_tarp(t):
    """Bâche rouge du traîneau : galon d'or et motif floral d'or."""
    w, h = t.w, t.h
    t.rect(0, h - 3, w, h - 1, PAL["gold"][3])
    t.rect(0, h - 1, w, h, PAL["gold"][1])
    t.rect(1, 1, 2, h - 3, PAL["gold"][3])
    t.rect(w - 2, 1, w - 1, h - 3, PAL["gold"][3])

    def f(x, y):
        cx, cy = 0.5, 0.62
        petal = np.zeros_like(x, bool)
        for k in range(6):
            a = k * np.pi / 3
            petal |= np.hypot(x - cx - 0.12 * np.cos(a), (y - cy - 0.12 * np.sin(a)) * 0.8) < 0.07
        stem = (np.abs(x - cx) < 0.03) & (y > cy) & (y < 0.9)
        base = (np.abs(y - 0.9) < 0.04) & (np.abs(x - cx) < 0.3)
        top = (np.abs(y - 0.32) < 0.03) & (np.abs(x - cx) < 0.12)
        return petal | stem | base | top
    t.mask_paint(_shape(w, h, f), "gold", base=0.62)


def d_border(t, pal="gold"):
    t.frame(0, 0, t.w, t.h, PAL[pal][3])
    t.rect(0, 0, t.w, 1, PAL[pal][5])


def d_dark(t):
    t.rgb *= 0.55


def d_light(t):
    t.rgb = np.minimum(255, t.rgb * 1.12)


def d_dirt(t):
    """Salissure du bas (boue, suie)."""
    fall = np.clip(np.linspace(-0.4, 1.0, t.h), 0, 1)[:, None]
    m = t.rng.random((t.h, t.w)) < fall * 0.45
    t.rgb[m] = t.rgb[m] * 0.7


def d_numbers(t):
    """Cadran (manomètre) : disque clair, aiguille, cerclage laiton."""
    w, h = t.w, t.h
    def f(x, y):
        return np.hypot(x - 0.5, y - 0.5) < 0.42
    m = _shape(w, h, f)
    t.rgb[m] = PAL["canvas"][4]
    yy, xx = np.mgrid[0:h, 0:w]
    ring = _shape(w, h, lambda x, y: np.abs(np.hypot(x - 0.5, y - 0.5) - 0.44) < 0.07)
    t.rgb[ring] = PAL["brass"][4]
    cx, cy = w // 2, h // 2
    for i in range(max(1, w // 3)):
        t.px(cx - i, cy - i // 2, PAL["black"][0])


DECALS = {
    "gear": d_gear,
    "gear_s": lambda t: d_gear(t, 0.62),
    "gear_iron": lambda t: d_gear(t, 0.8, "iron"),
    "lion": d_lion_shield,
    "lion_voile": lambda t: d_lion_shield(t, 0.96, 0.48),
    "lion_voile_h": lambda t: d_lion_half(t, 0),
    "lion_voile_b": lambda t: d_lion_half(t, 1),
    "lion_plate": d_lion_plate,
    "filigree": d_filigree,
    "window": d_window,
    "window1": lambda t: d_window(t, panes=1),
    "window3": lambda t: d_window(t, panes=3),
    "window_fire": lambda t: d_window(t, panes=2, glass="fire"),
    "window_iron": lambda t: d_window(t, panes=2, frame_pal="iron"),
    # 1.53 (V2b) : petits bois de fer noirci (le verre est rendu en pleine lumière : le fer clair y paraît gris pâle)
    # 1.54 (V2l) : revue V1j : verre du traîneau (seul à s'en servir) à 122 de luma moyenne contre 160–170 pour les
    # autres lanternes, dont les petits bois d'or sont clairs ; le cadre de fer noirci prenait la moitié des texels :
    # cadre d'un texel (0,5 px) au lieu de deux, carreaux éclaircis : 161 de luma moyenne
    "window_sombre": lambda t: d_window(t, panes=2, frame_pal="iron_d", clair=0.25, bord=1),
    # 1.54 (V2n) : contre-revue A2k : clair = 0,25 comme au traîneau, un cœur crème par carreau, petits bois d'un
    # texel sur les petites vitres (la photo montre des montants fins). Part des texels au-dessus de 230 en jeu
    # (à 0,937 de la texture) : phare de la moto 20 à 26 % selon la face (photo 19 à 23 %), lanternes du
    # marchand 18 % (photo 16 à 17 %), foyer de la locomobile 7 % (photo 5 à 9 %)
    "window_phare": lambda t: d_window(t, panes=2, clair=0.25, bord=1, coeur=0.7),
    "window_lanterne": lambda t: d_window(t, panes=2, clair=0.25, bord=1, coeur=0.55),
    "window_foyer": lambda t: d_window(t, panes=2, glass="fire", clair=0.25, coeur=0.4),
    "drawer": d_drawer,
    "crate": d_crate,
    "crate_iron": lambda t: d_crate(t, "iron"),
    "motif": d_motif,
    "bands": d_bands,
    "bands_gold": lambda t: d_bands(t, "gold"),
    "grille": d_grille,
    "tarp": d_tarp,
    "border": d_border,
    "dark": d_dark,
    "light": d_light,
    "dirt": d_dirt,
    "dial": d_numbers,
}


# ---------------------------------------------------------------- modèle
def _rotm(deg):
    a, b, c = [math.radians(d) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


class Box:
    def __init__(self, name, frm, to, mat, rot=None, origin=None, faces=None, glow=False, seed=None, keep=False):
        f = [min(a, b) for a, b in zip(frm, to)]
        t = [max(a, b) for a, b in zip(frm, to)]
        self.name = ("glow_" + name) if glow and not name.startswith("glow") else name
        self.frm, self.to = f, t
        self.rot = tuple(rot) if rot and any(abs(r) > 1e-9 for r in rot) else None
        self.origin = tuple(origin) if origin else tuple((a + b) / 2 for a, b in zip(f, t))
        # matériau par face : chaîne « mat+décor+décor », None = face retirée volontairement (trou)
        if isinstance(mat, dict):
            base = mat.get("*", "iron")
            self.mats = {fc: mat.get(fc, base) for fc in FACES}
        else:
            self.mats = {fc: mat for fc in FACES}
        if faces is not None:
            for fc in FACES:
                if fc not in faces:
                    self.mats[fc] = None
        self.hidden = set()
        self.seed = seed
        self.keep = keep  # jamais retirée par le tri des faces cachées

    def dims(self, face):
        dx, dy, dz = (self.to[i] - self.frm[i] for i in range(3))
        return {"north": (dx, dy), "south": (dx, dy), "west": (dz, dy), "east": (dz, dy), "up": (dx, dz),
                "down": (dx, dz)}[face]

    def is_glow(self):
        return self.name.startswith("glow")


class Group:
    def __init__(self, name, pivot, rot=None):
        self.name = name
        self.pivot = tuple(float(v) for v in pivot)
        self.rot = tuple(rot) if rot else (0.0, 0.0, 0.0)
        self.children = []

    def group(self, name, pivot=None, rot=None):
        g = Group(name, pivot if pivot is not None else self.pivot, rot)
        self.children.append(g)
        return g

    def marker(self, name, pos):
        return self.group(name, pos)

    def box(self, name, frm, to, mat, **kw):
        b = Box(name, frm, to, mat, **kw)
        self.children.append(b)
        return b

    def add(self, b):
        self.children.append(b)
        return b

    def boxes(self):
        return [c for c in self.children if isinstance(c, Box)]

    def walk(self):
        yield self
        for c in self.children:
            if isinstance(c, Group):
                yield from c.walk()


class Model:
    def __init__(self, mid, tex=512, density=2.0):
        self.id = mid
        self.tex = tex
        self.density = density
        self.root = Group("root", (0, 0, 0))
        self.warnings = []
        # 1.54 (V2j) : gains de teinte par grande zone (tools/montures/teinte_jeu.py), {zone: (gain luma, gain saturation)}
        # appliqués aux tuiles des faces de la zone, lueurs exceptées ; vide : texture inchangée
        self.gains_jeu = {}
        # 1.54 (V2l) : teintes par pièce, [(préfixes de nom ou None, matériaux de base ou None, (gain luma, gain
        # saturation))] : la matière est corrigée avant ses décors (les dorures restent) ; la première règle qui
        # convient s'applique
        self.teintes = []

    # ------------------------------------------------------------ requêtes
    def groups(self):
        return list(self.root.walk())

    def group_named(self, name):
        for g in self.root.walk():
            if g.name == name:
                return g
        return None

    def all_boxes(self):
        out = []
        for g in self.root.walk():
            for b in g.boxes():
                out.append((g, b))
        return out

    def chains(self):
        """id(groupe) -> noms des os, du groupe à la racine (comme la chaîne d'os d'un élément du .bbmodel)."""
        out = {}

        def walk(g, chain):
            chain = [g.name] + chain
            out[id(g)] = chain
            for c in g.children:
                if isinstance(c, Group):
                    walk(c, chain)

        walk(self.root, [])
        return out

    def cube_count(self):
        return len(self.all_boxes())

    # ------------------------------------------------------------ faces cachées
    def cull(self):
        """Retire les faces collées contre une boîte opaque du même os, ou enfouies dedans (rotations exclues)."""
        n = 0
        for g in self.root.walk():
            bs = [b for b in g.boxes() if b.rot is None]
            solid = [b for b in bs if not b.is_glow() and all(m is not None for m in b.mats.values())
                     and min(b.to[i] - b.frm[i] for i in range(3)) > 0.6]
            for b in bs:
                if b.keep:
                    continue
                for fc in FACES:
                    if b.mats[fc] is None or fc in b.hidden:
                        continue
                    ax, sg = NORMAL[fc]
                    plane = b.to[ax] if sg > 0 else b.frm[ax]
                    lo = [b.frm[i] for i in range(3)]
                    hi = [b.to[i] for i in range(3)]
                    lo[ax] = hi[ax] = plane
                    for o in solid:
                        if o is b:
                            continue
                        # la face doit être dans le volume fermé de o, et o doit être de l'autre côté
                        inside = all(o.frm[i] - EPS <= lo[i] and hi[i] <= o.to[i] + EPS for i in range(3))
                        if not inside:
                            continue
                        # o doit s'étendre au-delà du plan, du côté où regarde la face
                        if sg > 0 and o.to[ax] <= plane + EPS and o.frm[ax] < plane - EPS:
                            continue  # o est derrière la face (même côté que b) : rien ne la couvre
                        if sg < 0 and o.frm[ax] >= plane - EPS and o.to[ax] > plane + EPS:
                            continue
                        b.hidden.add(fc)
                        n += 1
                        break
        return n

    # ------------------------------------------------------------ audit
    def audit(self):
        """Faces coplanaires de même sens qui se recouvrent (même os, sans rotation), rien sous le sol."""
        probs = []
        for g in self.root.walk():
            bs = [b for b in g.boxes() if b.rot is None]
            for i, a in enumerate(bs):
                for b in bs[i + 1:]:
                    for fc in FACES:
                        if a.mats[fc] is None or b.mats[fc] is None or fc in a.hidden or fc in b.hidden:
                            continue
                        ax, sg = NORMAL[fc]
                        pa = a.to[ax] if sg > 0 else a.frm[ax]
                        pb = b.to[ax] if sg > 0 else b.frm[ax]
                        if abs(pa - pb) > 0.05:
                            continue
                        ov = True
                        for k in range(3):
                            if k == ax:
                                continue
                            if min(a.to[k], b.to[k]) - max(a.frm[k], b.frm[k]) <= 0.01:
                                ov = False
                        if ov:
                            probs.append("%s/%s et %s : faces %s coplanaires" % (g.name, a.name, b.name, fc))
        lo = self.bounds()[0]
        if lo[1] < -0.01:
            probs.append("sous le sol : y min %.2f px" % lo[1])
        return probs

    # ------------------------------------------------------------ géométrie au repos (pour les mesures)
    def world_corners(self, pose=None):
        """[(groupe, boîte, 8 coins en px)] au repos (ou posé : {os: (rx, ry, rz)})."""
        out = []
        pose = pose or {}

        def rec(g, chain):
            chain = chain + [g]
            for c in g.children:
                if isinstance(c, Group):
                    rec(c, chain)
                else:
                    f, t = np.array(c.frm), np.array(c.to)
                    pts = np.array([[x, y, z] for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])])
                    if c.rot:
                        o = np.array(c.origin)
                        pts = (pts - o) @ _rotm(c.rot).T + o
                    for gg in reversed(chain):
                        r = np.array(gg.rot) + np.array(pose.get(gg.name, (0, 0, 0)))
                        if np.any(np.abs(r) > 1e-9):
                            o = np.array(gg.pivot)
                            pts = (pts - o) @ _rotm(r).T + o
                    out.append((g, c, pts))
        rec(self.root, [])
        return out

    def bounds(self):
        pts = np.concatenate([p for _, _, p in self.world_corners()])
        return pts.min(axis=0), pts.max(axis=0)

    # ------------------------------------------------------------ texture
    def _teinte_de(self, name, mat):
        """1.54 (V2l) : indice de la première règle de self.teintes qui convient à la pièce, ou None."""
        for i, (noms, mats, _g) in enumerate(self.teintes):
            if noms is not None and not any(name.startswith(n) for n in noms):
                continue
            if mats is not None and mat not in mats:
                continue
            return i
        return None

    def build_texture(self):
        """Peint une tuile par face visible (partagées quand tout est identique), les range dans l'atlas."""
        D = self.density
        tiles = {}
        order = []
        self._faceuv = {}
        zone_de, chains = None, {}
        if self.gains_jeu:  # 1.54 (V2j)
            sys.path.insert(0, os.path.join(ROOT, "tools", "montures"))
            from teinte_jeu import zone_de
            chains = self.chains()
        for g, b in self.all_boxes():
            zone = zone_de(b.name, chains[id(g)]) if zone_de else None
            for fc in FACES:
                spec = b.mats[fc]
                if spec is None or fc in b.hidden:
                    continue
                w, h = b.dims(fc)
                tw, th = max(1, int(round(w * D))), max(1, int(round(h * D)))
                parts = spec.split("+")
                unique = len(parts) > 1 and any(p in ("lion", "lion_voile", "lion_voile_h", "lion_voile_b", "lion_plate", "filigree", "tarp")
                                             for p in parts[1:])
                var = (int(hashlib.md5(b.name.encode()).hexdigest(), 16) % 3) if b.seed is None else b.seed
                key = (spec, tw, th, fc if fc in ("up", "down") else "side", var, b.name if unique else "")
                if zone in self.gains_jeu and spec.split("+")[0] not in ("glow", "fire"):
                    key = key + (zone,)  # 1.54 (V2j) : tuile à part pour la zone corrigée, même motif
                ti = self._teinte_de(b.name, parts[0])
                if ti is not None:
                    key = key + (("teinte", ti),)  # 1.54 (V2l) : tuile à part pour la pièce teintée, même motif
                if key not in tiles:
                    tiles[key] = None
                    order.append((key, (w, h)))
                self._faceuv[(id(b), fc)] = key
        # rangement en étagères (hauteur décroissante)
        W = self.tex
        place = {}
        x = y = rowh = 0
        for key, _ in sorted(order, key=lambda kv: (-kv[0][2], -kv[0][1])):
            tw, th = key[1], key[2]
            if x + tw > W:
                x, y, rowh = 0, y + rowh, 0
            place[key] = (x, y)
            x += tw
            rowh = max(rowh, th)
        used = y + rowh
        if used > W:
            raise RuntimeError("%s : atlas plein (%d px de haut pour %d), baisser la densité" % (self.id, used, W))
        img = np.zeros((W, W, 4), np.uint8)
        for key, dims in order:
            spec, tw, th, fcs, var = key[:5]
            seed = int(hashlib.md5(repr(key[:6]).encode()).hexdigest()[:8], 16)
            parts = spec.split("+")
            t = Tile(tw, th, "up" if fcs == "up" else fcs, seed, dims)
            mat = parts[0]
            if mat not in MATS:
                raise KeyError("matériau inconnu : " + mat)
            MATS[mat](t)
            extra = key[6:]
            zones = [e for e in extra if isinstance(e, str)]
            regle = [self.teintes[e[1]] for e in extra if isinstance(e, tuple)]
            if regle:  # 1.54 (V2l) : la matière seule, avant ses décors
                t.rgb = _gain_teinte(t.rgb, *regle[0][2])
            for d in parts[1:]:
                DECALS[d](t)
            tile = t.image()
            # 1.50.2 (équipe V2) : faces latérales ombrées vers le bas, reflet sur la rangée du haut (le biseau)
            # 1.51 (V2, passe 2) : comme le peintre des animaux : liseré clair en haut, plus sombre en bas sur près de
            # la moitié de la face ; dessus un peu plus clair, dessous sombre
            lit = mat not in ("glow", "fire", "black")
            if fcs == "side" and lit and th >= 3:
                f = np.ones(th)
                n = max(1, int(round(th * 0.45)))
                f[th - n:] = np.linspace(1.0, 0.76, n)
                f[-1] = min(f[-1], 0.66)  # 1.50.3 : ombre de contact sous les volumes
                f[0] = 1.16
                if th >= 8:
                    f[1] = max(f[1], 1.05)
                tile[..., :3] = np.clip(tile[..., :3].astype(float) * f[:, None, None], 0, 255).astype(np.uint8)
            elif fcs == "down" and lit:
                tile[..., :3] = (tile[..., :3].astype(float) * 0.74).astype(np.uint8)
            elif fcs == "up" and lit:
                tile[..., :3] = np.clip(tile[..., :3].astype(float) * 1.04, 0, 255).astype(np.uint8)
            if zones:  # 1.54 (V2j) : gain de la zone, saturation (écart au gris) puis luminance
                gl, gs = self.gains_jeu[zones[0]]
                c = tile[..., :3].astype(float)
                y = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
                tile[..., :3] = np.clip((y + (c - y) * gs) * gl, 0, 255).astype(np.uint8)
            px, py = place[key]
            img[py:py + th, px:px + tw] = tile
        self.atlas = img
        self.place = place
        self.atlas_used = used
        return img

    # ------------------------------------------------------------ export
    def _uuid(self, *parts):
        return str(_uuid.uuid5(NS, self.id + "/" + "/".join(str(p) for p in parts)))

    def to_bbmodel(self):
        elements = []
        counter = {}

        def uid(kind, name):
            k = (kind, name)
            counter[k] = counter.get(k, 0) + 1
            return self._uuid(kind, name, counter[k])

        def group_json(g):
            gj = {"name": g.name, "origin": [round(v, 4) for v in g.pivot], "color": 0, "uuid": uid("g", g.name),
                  "export": True, "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True,
                  "autouv": 0, "children": []}
            if any(abs(r) > 1e-9 for r in g.rot):
                gj["rotation"] = [round(r, 4) for r in g.rot]
            for c in g.children:
                if isinstance(c, Group):
                    gj["children"].append(group_json(c))
                else:
                    ej = self._element(c, uid)
                    elements.append(ej)
                    gj["children"].append(ej["uuid"])
            return gj

        outliner = [group_json(self.root)]
        buf = io.BytesIO()
        Image.fromarray(self.atlas, "RGBA").save(buf, "PNG", optimize=True)
        src = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        tex = {
            "path": "", "name": "%s.png" % self.id, "folder": "entity/montures", "namespace": "medievalships",
            "id": "0", "group": "", "width": self.tex, "height": self.tex, "uv_width": self.tex,
            "uv_height": self.tex, "particle": False, "use_as_default": True, "layers_enabled": False,
            "sync_to_project": "", "render_mode": "default", "render_sides": "auto", "frame_time": 1,
            "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False, "visible": True,
            "internal": True, "saved": True, "uuid": self._uuid("texture"),
            "relative_path": "../../../textures/entity/montures/%s.png" % self.id, "source": src,
        }
        return {
            "meta": {"format_version": "4.10", "model_format": "free", "box_uv": False},
            "name": self.id, "model_identifier": self.id, "visible_box": [4, 4, 1],
            "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [],
            "unhandled_root_fields": {}, "resolution": {"width": self.tex, "height": self.tex},
            "elements": elements, "outliner": outliner, "textures": [tex], "animations": [],
        }

    def _element(self, b, uid):
        faces = {}
        for fc in FACES:
            if fc in b.hidden:
                continue  # face cachée : clé absente (contrat 1.45.0)
            spec = b.mats[fc]
            if spec is None:
                faces[fc] = {"uv": [0, 0, 0, 0], "texture": None}
                continue
            key = self._faceuv[(id(b), fc)]
            x, y = self.place[key]
            faces[fc] = {"uv": [x, y, x + key[1], y + key[2]], "texture": 0}
        ej = {"name": b.name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
              "allow_mirror_modeling": True, "from": [round(v, 4) for v in b.frm], "to": [round(v, 4) for v in b.to],
              "autouv": 0, "color": 0, "origin": [round(v, 4) for v in b.origin], "faces": faces, "type": "cube",
              "uuid": uid("e", b.name)}
        if b.rot:
            ej["rotation"] = [round(r, 4) for r in b.rot]
        return ej

    def write(self, fiche=None):
        """Écrit le .bbmodel, la texture (et la fiche si donnée) dans les ressources du mod."""
        n = self.cull()
        self.build_texture()
        bb = self.to_bbmodel()
        mp = os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % self.id)
        tp = os.path.join(ASSETS, "textures/entity/montures/%s.png" % self.id)
        os.makedirs(os.path.dirname(mp), exist_ok=True)
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(bb, f, ensure_ascii=False, indent=1)
            f.write("\n")
        save_png(Image.fromarray(self.atlas, "RGBA"), tp)
        if fiche is not None:
            write_fiche(self.id, fiche)
        probs = self.audit()
        return {"model": mp, "texture": tp, "cubes": self.cube_count(), "culled": n, "atlas": self.atlas_used,
                "audit": probs}

    # ------------------------------------------------------------ repères
    def marker_pos(self, name):
        g = self.group_named(name)
        return None if g is None else g.pivot


def save_png(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
    try:
        import pngopt  # tools/pngopt.py (1.49.0) : recompression sans perte
        pngopt.optimize_file(path)
    except Exception:  # noqa: BLE001  (l'outil est facultatif)
        pass


def write_fiche(mid, fiche):
    p = os.path.join(DATA, "montures/%s.json" % mid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p


# ---------------------------------------------------------------- primitives
def wheel(parent, name, center, radius, width, rim="tire", spokes="gold", hub="gold", n_seg=12, n_spokes=8,
          rim_th=None, hub_r=None, cap="iron", tread=True, flange=None, bolts=4, flange_th=1.0, spoke_w=None):
    """Roue à rayons tournant autour de l'axe X : groupe wheel_<name>, pivot au moyeu.

    Jante en n_seg tronçons tournés, rayons, moyeu à deux étages et boulon ; flange : bande intérieure (laiton) ;
    bolts : boulons de fer autour du moyeu (1.51)."""
    cx, cy, cz = center
    g = parent.group("wheel_" + name, (cx, cy, cz))
    # 1.50.2 (équipe V2) : jantes d'au moins 14 tronçons (16 dès 8 px de rayon), rayons fins, moyeu à 16 pans
    # 1.51 (V2) : roues plus rondes : 20 tronçons dès 8 px de rayon, 16 dès 6 px
    n_seg = max(n_seg, 20 if radius >= 8.0 else (16 if radius >= 6.0 else 14))
    rt = rim_th or max(2.0, radius * 0.24)
    seg_len = 2 * math.pi * radius / n_seg * 1.04
    hw = width / 2
    for k in range(n_seg):
        a = 360.0 * k / n_seg
        d = 0.0 if k % 2 == 0 else 0.25  # un tronçon sur deux en retrait : pas de faces coplanaires aux joints
        g.box("jante_%d" % k, (cx - hw + d, cy + radius - rt, cz - seg_len / 2), (cx + hw - d, cy + radius, cz + seg_len / 2),
              rim, rot=(a, 0, 0), origin=(cx, cy, cz), seed=k % 2)
    if flange:
        fr = radius - rt
        fl = 2 * math.pi * fr / n_seg * 1.04
        for k in range(n_seg):
            a = 360.0 * k / n_seg + 180.0 / n_seg
            d = 0.0 if k % 2 == 0 else 0.25
            g.box("cercle_%d" % k, (cx - hw * 0.6 + d, cy + fr - flange_th, cz - fl / 2), (cx + hw * 0.6 - d, cy + fr, cz + fl / 2),
                  flange, rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
    hr = hub_r or max(1.5, radius * 0.26)
    sl = radius - rt * 0.6
    sw = spoke_w or max(0.8, min(1.4, radius * 0.12))
    for k in range(max(1, n_spokes // 2)):
        a = 360.0 * k / n_spokes
        g.box("rayon_%d" % k, (cx - sw * 0.45, cy - sl, cz - sw / 2), (cx + sw * 0.45, cy + sl, cz + sw / 2),
              spokes, rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
    g.box("moyeu", (cx - hw - 0.6, cy - hr, cz - hr), (cx + hw + 0.6, cy + hr, cz + hr), hub)
    g.box("moyeu_45", (cx - hw - 0.3, cy - hr * 0.95, cz - hr * 0.95), (cx + hw + 0.3, cy + hr * 0.95, cz + hr * 0.95),
          hub, rot=(45, 0, 0), origin=(cx, cy, cz))
    for k, a in enumerate((22.5, 67.5)):
        g.box("moyeu_%d" % (22 + 45 * k), (cx - hw - 0.15 - 0.05 * k, cy - hr * 0.9, cz - hr * 0.9),
              (cx + hw + 0.15 + 0.05 * k, cy + hr * 0.9, cz + hr * 0.9), hub, rot=(a, 0, 0), origin=(cx, cy, cz))
    g.box("boulon", (cx - hw - 1.4, cy - hr * 0.5, cz - hr * 0.5), (cx + hw + 1.4, cy + hr * 0.5, cz + hr * 0.5), cap)
    # 1.51 (V2) : boulons de fer autour du moyeu, à 45° des rayons (une tige qui traverse le moyeu de part en part)
    br = hr * 0.72
    bs = max(0.45, min(0.7, hr * 0.22))
    for k in range(bolts):
        a = math.radians(45.0 + 360.0 * k / max(1, bolts))
        by, bz = cy + br * math.cos(a), cz + br * math.sin(a)
        g.box("moyeu_boulon_%d" % k, (cx - hw - 0.9, by - bs, bz - bs), (cx + hw + 0.9, by + bs, bz + bs), cap)
    return g


def wheel_lug(parent, name, center, radius, width, span, lugs=8, rim_th=3.0, recess=0.45, lug_len=0.8, lug_x=0.0,
              lug="iron", rim="iron_d", clamp=None, clamp_len=1.4, spokes="gold", n_spokes=8, spoke_w=1.8,
              spoke_t=1.2, hub="gold", hub_r=2.0, hub_x=0.7, plate=None, plate_s=5.0, plate_x=0.3, star=False,
              teeth=0, cross=None, cross_l=None, cross_w=2.2, cross_x=None, cap="iron", cap_s=2.6, cap_x=1.1,
              bolt="steel", bolt_s=1.0, bolt_x=1.4):
    """1.53 (V2d) : roue massive des photos, tournant autour de X : groupe wheel_<name>, pivot au moyeu.

    Jante épaisse de 2 x lugs tronçons : un sur deux est un crampon (lug) à pleine hauteur et pleine largeur, centré en
    bas au repos, les autres en retrait de « recess » (lug_x : le crampon déborde aussi sur les flancs) ; clamp : plaque
    de jante sur les flancs de chaque crampon (sous le dessus du crampon). Rayons épais en barres traversantes, croix optionnelle (cross), moyeu rond, platine carrée
    (plate ; star : une seconde tournée de 45° ; teeth : dents d'engrenage autour), chapeau carré et boulon. Chaque
    étage du moyeu dépasse la face de la roue de *_x px de chaque côté (hub_x, plate_x, cap_x, bolt_x).

    span : demi-longueur des rayons. Le jeu lit le rayon d'une roue sur les cubes NON tournés de son os (moitié de leur
    étendue en y, MontureModelInfo) : le haut du crampon d'angle 0 donne cy + radius, le rayon vertical cy - span.
    Garder span d'une version à l'autre garde ce rayon lu, donc le roulement."""
    cx, cy, cz = center
    g = parent.group("wheel_" + name, (cx, cy, cz))
    hw = width / 2
    n = 2 * lugs
    da = 360.0 / n
    seg = 2 * math.pi * radius / n
    for k in range(n):
        a = da * k
        if k % 2 == 0:   # crampon : pleine hauteur, pleine largeur (celui de 180°, en bas au repos, porte au sol)
            ll = seg * lug_len
            g.box("crampon_%d" % (k // 2), (cx - hw - lug_x, cy + radius - rim_th, cz - ll / 2),
                  (cx + hw + lug_x, cy + radius, cz + ll / 2),
                  lug, rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
            if clamp:
                cl = min(clamp_len, ll - 0.4)
                g.box("plaque_%d" % (k // 2), (cx - hw - lug_x - 0.25, cy + radius - rim_th - 0.25, cz - cl / 2),
                      (cx + hw + lug_x + 0.25, cy + radius - 0.3, cz + cl / 2), clamp, rot=(a, 0, 0), origin=(cx, cy, cz),
                      seed=0)
        else:            # tronçon en retrait, plus étroit : pas de faces communes avec les crampons ; il couvre
            sl = seg * (2.0 - lug_len) * 1.05  # l'arc entre deux crampons
            g.box("jante_%d" % (k // 2), (cx - hw + 0.3, cy + radius - rim_th + 0.05, cz - sl / 2),
                  (cx + hw - 0.3, cy + radius - recess, cz + sl / 2), rim, rot=(a, 0, 0), origin=(cx, cy, cz), seed=1)
    # rayons : barres traversantes d'un bord à l'autre, la première verticale (elle fixe le bas lu par le jeu)
    st = spoke_t / 2
    for k in range(max(1, n_spokes // 2)):
        a = 360.0 * k / n_spokes
        g.box("rayon_%d" % k, (cx - st, cy - span, cz - spoke_w / 2), (cx + st, cy + span, cz + spoke_w / 2), spokes,
              rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
    if cross:            # croix pleine (plus), décalée de 22,5° des rayons s'il y en a 8
        cl = cross_l or (radius - rim_th) * 1.5
        cxw = cross_x if cross_x is not None else hw - 0.45
        a0 = 180.0 / n_spokes
        for k, a in enumerate((a0, a0 + 90.0)):
            g.box("croix_%d" % k, (cx - cxw, cy - cl / 2, cz - cross_w / 2), (cx + cxw, cy + cl / 2, cz + cross_w / 2),
                  cross, rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
    g.box("moyeu", (cx - hw - hub_x, cy - hub_r, cz - hub_r), (cx + hw + hub_x, cy + hub_r, cz + hub_r), hub)
    g.box("moyeu_45", (cx - hw - hub_x + 0.2, cy - hub_r, cz - hub_r), (cx + hw + hub_x - 0.2, cy + hub_r, cz + hub_r),
          hub, rot=(45, 0, 0), origin=(cx, cy, cz))
    if plate:
        p = plate_s / 2
        g.box("platine", (cx - hw - plate_x, cy - p, cz - p), (cx + hw + plate_x, cy + p, cz + p), plate)
        if star:
            g.box("platine_45", (cx - hw - plate_x + 0.15, cy - p, cz - p), (cx + hw + plate_x - 0.15, cy + p, cz + p),
                  plate, rot=(45, 0, 0), origin=(cx, cy, cz))
        tw = max(1.0, plate_s * 0.22)
        for k in range(teeth):
            a = 360.0 * k / teeth + 180.0 / teeth
            g.box("dent_%d" % k, (cx - hw - plate_x + 0.1, cy + p - 0.4, cz - tw / 2),
                  (cx + hw + plate_x - 0.1, cy + p + 1.1, cz + tw / 2), plate, rot=(a, 0, 0), origin=(cx, cy, cz), seed=0)
    c = cap_s / 2
    g.box("chapeau", (cx - hw - cap_x, cy - c, cz - c), (cx + hw + cap_x, cy + c, cz + c), cap)
    b = bolt_s / 2
    g.box("boulon", (cx - hw - bolt_x, cy - b, cz - b), (cx + hw + bolt_x, cy + b, cz + b), bolt)
    return g


def round_x(parent, name, x0, x1, cy, cz, r, mat, steps=3, inset=0.3):
    """Cylindre le long de X en marches (profil de cercle en 2 ou 3 rectangles qui se croisent)."""
    out = []
    prof = {2: [(1.0, 0.62), (0.62, 1.0)], 3: [(1.0, 0.55), (0.84, 0.84), (0.55, 1.0)]}[steps]
    for i, (fy, fz) in enumerate(prof):
        d = inset * i
        out.append(parent.box("%s_%d" % (name, i), (x0 + d, cy - r * fy, cz - r * fz), (x1 - d, cy + r * fy, cz + r * fz),
                              mat))
    return out


def round_z(parent, name, z0, z1, cx, cy, r, mat, steps=3, inset=0.3, end_mats=None):
    out = []
    prof = {2: [(1.0, 0.62), (0.62, 1.0)], 3: [(1.0, 0.55), (0.84, 0.84), (0.55, 1.0)]}[steps]
    for i, (fx, fy) in enumerate(prof):
        d = inset * i
        m = mat if end_mats is None else {"*": mat, "north": end_mats, "south": end_mats}
        out.append(parent.box("%s_%d" % (name, i), (cx - r * fx, cy - r * fy, z0 + d), (cx + r * fx, cy + r * fy, z1 - d),
                              m))
    return out


def round_y(parent, name, y0, y1, cx, cz, r, mat, steps=3, inset=0.3):
    out = []
    prof = {2: [(1.0, 0.62), (0.62, 1.0)], 3: [(1.0, 0.55), (0.84, 0.84), (0.55, 1.0)]}[steps]
    for i, (fx, fz) in enumerate(prof):
        d = inset * i
        out.append(parent.box("%s_%d" % (name, i), (cx - r * fx, y0 + d, cz - r * fz), (cx + r * fx, y1 - d, cz + r * fz),
                              mat))
    return out


def lantern(parent, name, hook, size=6.0, height=8.0, frame="iron", cap="iron", glass="glow", hang=2.0, glow=None,
            win="window", socle_av=0.4, socle_ar=0.4):
    """Lanterne suspendue : groupe lantern_<name>, pivot au crochet ; verre en élément glow (pleine lumière).

    glow="<n>" range le verre dans un os glow_<n> (pièce lumineuse qui pulse), enfant de la lanterne.
    win : décor des vitres (1.53, V2b : "window_sombre" pour des petits bois de fer noirci au lieu d'or).
    socle_av : débord du socle vers l'avant (-Z) ; 0,4 px comme sur les autres côtés (1.53, V2d) ; socle_ar : vers
    l'arrière (+Z) (1.54, V2f)."""
    hx, hy, hz = hook
    g = parent.group("lantern_" + name, hook)
    s = size / 2
    top = hy - hang
    bot = top - height
    g.box("anneau", (hx - 0.6, top, hz - 0.6), (hx + 0.6, hy, hz + 0.6), frame)
    g.box("chapeau", (hx - s - 0.6, top - 1.6, hz - s - 0.6), (hx + s + 0.6, top, hz + s + 0.6), cap)
    g.box("chapeau_haut", (hx - s * 0.55, top, hz - s * 0.55), (hx + s * 0.55, top + 0.01 + 0.9, hz + s * 0.55), cap)
    gv = g.group("glow_" + glow, (hx, (bot + top) / 2, hz)) if glow is not None else g
    gv.box("verre", (hx - s + 0.4, bot + 1.4, hz - s + 0.4), (hx + s - 0.4, top - 1.6, hz + s - 0.4), glass + "+" + win,
           glow=True)
    for (dx, dz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        g.box("montant", (hx + dx * s - (0.6 if dx > 0 else 0), bot + 1.4, hz + dz * s - (0.6 if dz > 0 else 0)),
              (hx + dx * s + (0 if dx > 0 else 0.6), top - 1.6, hz + dz * s + (0 if dz > 0 else 0.6)), frame)
    g.box("socle", (hx - s - 0.4, bot, hz - s - socle_av), (hx + s + 0.4, bot + 1.4, hz + s + socle_ar), cap)
    return g


def potion(parent, name, x, y, z, w, h, liquid, cork="wood_d"):
    """Fiole : panse, col et bouchon."""
    g = parent
    g.box(name + "_panse", (x - w / 2, y, z - w / 2), (x + w / 2, y + h * 0.55, z + w / 2), liquid)
    g.box(name + "_epaule", (x - w * 0.34, y + h * 0.55, z - w * 0.34), (x + w * 0.34, y + h * 0.66, z + w * 0.34), liquid)
    g.box(name + "_col", (x - w * 0.2, y + h * 0.66, z - w * 0.2), (x + w * 0.2, y + h * 0.9, z + w * 0.2), "glass")
    g.box(name + "_bouchon", (x - w * 0.24, y + h * 0.9, z - w * 0.24), (x + w * 0.24, y + h, z + w * 0.24), cork)


def _gear(parent, prefix, name, center, r, th, mat, teeth, axis):
    """Engrenage en plaques (1.54, V2l) : disque droit (épaisseur th) et disque à 45° (th - 0,5) de demi-côté 0,54 r
    (0,72 r jusqu'en 1.54.10 : ×0,75), huit dents qui vont du bord de leur disque jusqu'au rayon r, moyeu de fer.

    La revue V1j trouvait les dents en retrait du disque et ses coins plus loin que leurs pointes : une plaque carrée
    d'or une fois tournée. Les dents à 0° et 90° (cubes droits) ont l'épaisseur du disque droit et partent de son bord ;
    celles à 45° (tournées avec le disque à 45°) ont l'épaisseur de ce disque et partent de son bord. Aucune dent ne
    recouvre le disque de sa couche : pas de faces confondues, et chaque dent dépasse des deux disques de 0,24 r."""
    if teeth != 8:
        raise ValueError("engrenage %s%s : 8 dents seulement (%d)" % (prefix, name, teeth))
    cx, cy, cz = center
    g = parent.group(prefix + name, center)
    a = r * 0.54
    h = th / 2

    def box(nm, lo, hi, rot=None, m=mat):
        # lo/hi en (épaisseur, Y, v) : v = Z pour gear_x, X pour gear_z
        if axis == "x":
            f, t = (cx + lo[0], cy + lo[1], cz + lo[2]), (cx + hi[0], cy + hi[1], cz + hi[2])
            rr = None if rot is None else (rot, 0, 0)
        else:
            f, t = (cx + lo[2], cy + lo[1], cz + lo[0]), (cx + hi[2], cy + hi[1], cz + hi[0])
            rr = None if rot is None else (0, 0, rot)
        return g.box(nm, f, t, m, rot=rr, origin=center if rot is not None else None)

    box("disque", (-h, -a, -a), (h, a, a))
    box("disque_45", (-h + 0.25, -a, -a), (h - 0.25, a, a), rot=45)
    tw = max(1.0, r * 0.36)
    # dents 0..7 (angle k x 45° de +Y vers +v) : paires +Y/-Y d'une même rotation
    box("dent_0", (-h, a, -tw / 2), (h, r, tw / 2))
    box("dent_4", (-h, -r, -tw / 2), (h, -a, tw / 2))
    box("dent_2", (-h, -tw / 2, a), (h, tw / 2, r))
    box("dent_6", (-h, -tw / 2, -r), (h, tw / 2, -a))
    e = h - 0.25
    sg = 1 if axis == "x" else -1  # même sens de rotation que le disque à 45°, vu de son axe
    box("dent_1", (-e, a, -tw / 2), (e, r, tw / 2), rot=45 * sg)
    box("dent_5", (-e, -r, -tw / 2), (e, -a, tw / 2), rot=45 * sg)
    box("dent_3", (-e, -r, -tw / 2), (e, -a, tw / 2), rot=-45 * sg)
    box("dent_7", (-e, a, -tw / 2), (e, r, tw / 2), rot=-45 * sg)
    box("axe", (-h - 0.8, -r * 0.22, -r * 0.22), (h + 0.8, r * 0.22, r * 0.22), m="iron_plain")
    return g


def gear_x(parent, name, center, r, th, mat="gold", teeth=8):
    """Engrenage tournant autour de X : groupe gear_x_<name> (disque, dents, moyeu). 1.54 (V2l) : voir _gear."""
    return _gear(parent, "gear_x_", name, center, r, th, mat, teeth, "x")


def gear_z(parent, name, center, r, th, mat="gold", teeth=8):
    """Engrenage tournant autour de Z : groupe gear_z_<name>. 1.54 (V2l) : voir _gear."""
    return _gear(parent, "gear_z_", name, center, r, th, mat, teeth, "z")


def garland(parent, name, p0, p1, sag, n=9, mat="gold", size=1.3, bead="brass", jointif=False, petit=0.7,
            recouvre=0.12):
    """Guirlande (chaîne d'or qui pend entre deux points) : groupe chain_<name>, pivot au milieu de la ligne d'attache.

    Maillons alternés (un sur deux plus petit, en retrait), le long d'une parabole de flèche « sag » (px).

    jointif (1.54, V2l) : n est ignoré ; les maillons (petits : petit x size) sont répartis à pas égal le long de la
    parabole, mesurée en distance de Tchebychev (celle qui compte pour deux cubes droits), assez serrés pour que deux
    maillons voisins se recouvrent de « recouvre » px au moins sur chaque axe : la revue V1j trouvait jusqu'à 2,05 px
    de vide entre les maillons des guirlandes du marchand. Le nombre d'intervalles est pair : un maillon au creux."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    mid = (p0 + p1) / 2
    g = parent.group("chain_" + name, tuple(mid))
    if jointif:
        def at(t):
            q = p0 + (p1 - p0) * t
            q[1] -= sag * 4 * t * (1 - t)
            return q

        ts = np.linspace(0.0, 1.0, 2001)
        pts = np.array([at(t) for t in ts])
        seg = np.abs(np.diff(pts, axis=0)).max(axis=1)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        pas_max = (size + size * petit) / 2 - recouvre
        m = max(2, int(math.ceil(cum[-1] / pas_max)))
        m += m % 2
        while True:
            tk = np.interp(np.linspace(0.0, cum[-1], m + 1), cum, ts)
            qs = [at(t) for t in tk]
            ok = all(np.abs(qs[k + 1] - qs[k]).max() <= pas_max + 1e-9 for k in range(m))
            if ok:
                break
            m += 2
        for k, p in enumerate(qs):
            s = size if k % 2 == 0 else size * petit
            mm = mat if k % 2 == 0 else bead
            g.box("maillon_%d" % k, tuple(p - s / 2), tuple(p + s / 2), mm, seed=0)
        return g
    for k in range(n + 1):
        t = k / n
        p = p0 + (p1 - p0) * t
        p[1] -= sag * 4 * t * (1 - t)
        s = size if k % 2 == 0 else size * 0.7
        m = mat if k % 2 == 0 else bead
        g.box("maillon_%d" % k, tuple(p - s / 2), tuple(p + s / 2), m, seed=0)
    return g


def tattered(parent, name, x0, x1, z0, z1, y_top, y_bot, mat, axis="z", step=3.0, th=0.6, seed=0, jag=(0, 2.5, 1.0, 3.5)):
    """Pan de tissu au bord déchiqueté : bandes verticales de longueurs alternées.

    axis="z" : le pan court le long de Z à l'abscisse x0..x1 (épaisseur) ; axis="x" : le long de X, à z0..z1."""
    out = []
    lo, hi = (z0, z1) if axis == "z" else (x0, x1)
    k = 0
    a = lo
    while a < hi - 1e-6:
        b = min(hi, a + step)
        yb = y_bot + jag[(k + seed) % len(jag)]
        if axis == "z":
            out.append(parent.box("%s_%d" % (name, k), (x0, yb, a), (x1, y_top, b), mat, seed=k % 2))
        else:
            out.append(parent.box("%s_%d" % (name, k), (a, yb, z0), (b, y_top, z1), mat, seed=k % 2))
        a = b
        k += 1
    return out


def octo_z(parent, name, z0, z1, cx, cy, r, mat, n=8, stagger=0.03):
    """Cylindre couché le long de Z en plaques tournées (1.50.0, passe de fidélité) : n = 4 donne un octogone (0°, 45°,
    90°, 135°), n = 8 un polygone à 16 côtés (pas de 22,5°). r est l'apothème.

    Chaque plaque a la largeur d'un côté et la hauteur du diamètre ; les extrémités sont décalées de quelques
    centièmes de pixel d'une plaque à l'autre : aucune face coplanaire aux bouts."""
    out = []
    w = 2 * r * math.tan(math.pi / (2 * n)) * 1.02
    for k in range(n):
        a = 180.0 * k / n
        dims = (w / 2, r)
        if a > 45.0 + 1e-6:
            a -= 90.0
            dims = (r, w / 2)
        if a > 45.0 - 1e-6 and k % 2:
            a -= 90.0
            dims = (dims[1], dims[0])
        d = stagger * k
        out.append(parent.box("%s_%d" % (name, k), (cx - dims[0], cy - dims[1], z0 + d), (cx + dims[0], cy + dims[1], z1 - d),
                              mat, rot=(0, 0, a) if abs(a) > 1e-6 else None, origin=(cx, cy, (z0 + z1) / 2), seed=k % 2))
    return out


def arc_z(parent, name, cx, cy, R, t, a0, a1, step, z0, z1, mat, inset=0.25):
    """Voûte le long de Z : plaques d'épaisseur t sur un arc de rayon R (centre cx, cy), de a0 à a1 degrés
    (0 = en haut, positif vers -X), tournées autour de Z ; une plaque sur deux en retrait de « inset » aux bouts."""
    out = []
    n = int(round((a1 - a0) / step)) + 1
    w = 2 * R * math.tan(math.radians(step / 2)) * 1.06
    for k in range(n):
        a = a0 + k * step
        d = 0.0 if k % 2 == 0 else inset
        out.append(parent.box("%s_%d" % (name, k), (cx - w / 2, cy + R - t, z0 + d), (cx + w / 2, cy + R, z1 - d), mat,
                              rot=(0, 0, a) if abs(a) > 1e-6 else None, origin=(cx, cy, (z0 + z1) / 2), seed=k % 2))
    return out


def chain_segments(parent, name, start, segs, wid, th, mat, side_x=None, stagger=0.0):
    """Pièce courbée dans le plan YZ en segments inclinés (crosse de patin, pot recourbé, étrave) : depuis « start »
    (x, y, z), chaque segment (longueur, angle) part vers -Z quand l'angle vaut 0 et se relève quand il croît
    (rotation X positive). Renvoie le point d'arrivée. 1.53 (V2e) : stagger rétrécit un segment sur deux (les pairs,
    le premier compris) de stagger px : les flancs de deux segments qui se chevauchent ne sont plus confondus."""
    x, y, z = start
    for k, (L, ang) in enumerate(segs):
        a = math.radians(ang)
        hw = wid / 2 - (stagger / 2 if k % 2 == 0 else 0.0)
        parent.box("%s_%d" % (name, k), (x - hw, y - th / 2, z - L), (x + hw, y + th / 2, z + 0.15 * (k > 0)), mat,
                   rot=(ang, 0, 0) if abs(ang) > 1e-6 else None, origin=(x, y, z), seed=k % 2)
        y, z = y + L * math.sin(a), z - L * math.cos(a)
    return (x, y, z)


def octo_y(parent, name, y0, y1, cx, cz, r, mat, stagger=0.04):
    """Prisme vertical à 8 pans (1.50.2) : un carré d'apothème r et le même tourné de 45° autour de Y ; le second est
    un peu plus court pour que les dessus ne soient pas coplanaires."""
    a = parent.box(name, (cx - r, y0, cz - r), (cx + r, y1, cz + r), mat)
    b = parent.box(name + "_45", (cx - r, y0 + stagger, cz - r), (cx + r, y1 - stagger, cz + r), mat, rot=(0, 45, 0),
                   origin=(cx, (y0 + y1) / 2, cz))
    return [a, b]


def octo4_y(parent, name, y0, y1, cx, cz, r, mat, stagger=0.06):
    """Prisme vertical à 8 pans vrais (1.50.3, équipe V2) : quatre plaques de la largeur d'un pan et de la profondeur
    du diamètre, tournées de 0, 45, 90 et 135° autour de Y (deux carrés tournés de 45° donnent une étoile à huit
    pointes, pas un octogone). r est l'apothème ; les bouts sont décalés pour qu'aucun dessus ne soit coplanaire."""
    w = 2.0 * r * math.tan(math.pi / 8.0) * 1.02
    out = []
    for k, (a, hx, hz) in enumerate(((0.0, w / 2, r), (45.0, w / 2, r), (0.0, r, w / 2), (-45.0, w / 2, r))):
        d = stagger * k
        out.append(parent.box("%s_%d" % (name, k), (cx - hx, y0 + d, cz - hz), (cx + hx, y1 - d, cz + hz), mat,
                              rot=(0, a, 0) if a else None, origin=(cx, 0.5 * (y0 + y1), cz), seed=k % 2))
    return out


def crate(parent, name, frm, to, mats, b=1.0, top=True, plinth=None, edge="gold"):
    """Caisse biseautée (1.50.2) : arêtes verticales abattues à 45°, dessus en retrait bordé de quatre biseaux, et, si
    plinth est un matériau, un bas de caisse étagé (socle plus large d'un demi-pixel). mats : comme pour box ; les
    faces ouest/est vont à la plaque en X, nord/sud à la plaque en Z. edge : matériau des biseaux."""
    (x0, y0, z0), (x1, y1, z1) = frm, to
    m = mats if isinstance(mats, dict) else {"*": mats}
    base = m.get("*")
    yt = y1 - b if top else y1
    yb = y0 + (1.2 if plinth else 0.0)
    out = []
    mx = {"*": base, "west": m.get("west", base), "east": m.get("east", base), "down": m.get("down", base),
          "up": m.get("up", base)}
    mz = {"*": base, "north": m.get("north", base), "south": m.get("south", base), "down": m.get("down", base),
          "up": m.get("up", base)}
    out.append(parent.box(name, (x0, yb, z0 + b), (x1, yt, z1 - b), mx))
    out.append(parent.box(name + "_z", (x0 + b, yb + 0.08, z0), (x1 - b, yt - 0.08, z1), mz))
    d = b / math.sqrt(2.0)
    for i, (xc, zc) in enumerate(((x0 + b, z0 + b), (x1 - b, z0 + b), (x0 + b, z1 - b), (x1 - b, z1 - b))):
        out.append(parent.box("%s_arete_%d" % (name, i), (xc - d, yb + 0.16, zc - d), (xc + d, yt - 0.16, zc + d), edge,
                              rot=(0, 45, 0), origin=(xc, (yb + yt) / 2, zc), seed=0))
    if top:
        out.append(parent.box(name + "_dessus", (x0 + b, yt, z0 + b), (x1 - b, y1, z1 - b), m.get("up", base)))
        for i, (za, zb, zc) in enumerate(((z0, z0 + 2 * b, z0 + b), (z1 - 2 * b, z1, z1 - b))):
            out.append(parent.box("%s_biseau_z%d" % (name, i), (x0 + b, yt - d, zc - d), (x1 - b, yt + d, zc + d), edge,
                                  rot=(45, 0, 0), origin=(0.5 * (x0 + x1), yt, zc), seed=0))
        for i, xc in enumerate((x0 + b, x1 - b)):
            out.append(parent.box("%s_biseau_x%d" % (name, i), (xc - d, yt - d, z0 + b + 0.05), (xc + d, yt + d, z1 - b - 0.05),
                                  edge, rot=(0, 0, 45), origin=(xc, yt, 0.5 * (z0 + z1)), seed=0))
    if plinth:
        out.append(parent.box(name + "_socle", (x0 - 0.5, y0, z0 - 0.5), (x1 + 0.5, y0 + 1.2, z1 + 0.5), plinth))
    return out


def frustum_y(parent, name, y0, y1, cx, cz, r0, r1, n, th, mat):
    """Tronc de cône vertical (1.50.2) : n plaques inclinées vers l'extérieur, de l'apothème r0 (en y0) à r1 (en y1),
    tournées autour de l'axe (cx, cz). Chaque plaque pivote sur son arête basse, puis le tout tourne de 360/n degrés."""
    out = []
    tilt = math.degrees(math.atan2(r1 - r0, y1 - y0))
    L = math.hypot(r1 - r0, y1 - y0)
    w = 2.0 * r1 * math.tan(math.pi / n) * 1.04
    for k in range(n):
        th_k = 360.0 * k / n
        ry = _rotm((0, th_k, 0))
        o = np.array([cx, y0, cz]) + ry @ np.array([0.0, 0.0, -r0])
        e = 0.03 * (k % 2)
        out.append(parent.box("%s_%d" % (name, k), (o[0] - w / 2 + e, o[1] - 0.2, o[2] - th), (o[0] + w / 2 - e, o[1] + L, o[2]),
                              mat, rot=(-tilt, th_k, 0), origin=tuple(o), seed=k % 2))
    return out


def euler_zyx(M):
    """Angles (x, y, z) en degrés tels que M = Rz·Ry·Rx (l'ordre des rotations des éléments)."""
    b = -math.asin(max(-1.0, min(1.0, M[2, 0])))
    a = math.atan2(M[2, 1], M[2, 2])
    c = math.atan2(M[1, 0], M[0, 0])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def octo_seg(parent, name, start, L, h, rot, mat, axis="y", stagger=0.06):
    """Tube à section octogonale (1.50.3) : un carré de demi-côté h le long de l'axe local (y ou z) depuis start, et le
    même roulé de 45° autour de cet axe ; rot (x, y, z) oriente le tout autour de start."""
    x, y, z = start
    R = _rotm(rot)
    if axis == "y":
        frm, to = (x - h, y, z - h), (x + h, y + L, z + h)
        frm2, to2 = (x - h, y + stagger, z - h), (x + h, y + L - stagger, z + h)
        roll = _rotm((0, 45, 0))
    else:
        frm, to = (x - h, y - h, z), (x + h, y + h, z + L)
        frm2, to2 = (x - h, y - h, z + stagger), (x + h, y + h, z + L - stagger)
        roll = _rotm((0, 0, 45))
    a = parent.box(name, frm, to, mat, rot=rot if any(abs(r) > 1e-9 for r in rot) else None, origin=start)
    b = parent.box(name + "_45", frm2, to2, mat, rot=euler_zyx(R @ roll), origin=start)
    return [a, b]


def rounded_bar(parent, name, frm, to, b, mat, edge=None, axis="z"):
    """Poutre aux quatre arêtes longues arrondies (1.50.3) : deux plaques croisées et quatre baguettes tournées à 45°
    le long de l'axe (« z » ou « x »)."""
    (x0, y0, z0), (x1, y1, z1) = frm, to
    edge = edge or mat
    d = b / math.sqrt(2.0)
    out = []
    if axis == "z":
        out.append(parent.box(name, (x0, y0 + b, z0), (x1, y1 - b, z1), mat))
        out.append(parent.box(name + "_y", (x0 + b, y0, z0 + 0.08), (x1 - b, y1, z1 - 0.08), mat))
        for i, (xc, yc) in enumerate(((x0 + b, y0 + b), (x1 - b, y0 + b), (x0 + b, y1 - b), (x1 - b, y1 - b))):
            out.append(parent.box("%s_arete_%d" % (name, i), (xc - d, yc - d, z0 + 0.16), (xc + d, yc + d, z1 - 0.16), edge,
                                  rot=(0, 0, 45), origin=(xc, yc, 0.5 * (z0 + z1)), seed=0))
    else:
        out.append(parent.box(name, (x0, y0 + b, z0), (x1, y1 - b, z1), mat))
        out.append(parent.box(name + "_y", (x0 + 0.08, y0, z0 + b), (x1 - 0.08, y1, z1 - b), mat))
        for i, (zc, yc) in enumerate(((z0 + b, y0 + b), (z1 - b, y0 + b), (z0 + b, y1 - b), (z1 - b, y1 - b))):
            out.append(parent.box("%s_arete_%d" % (name, i), (x0 + 0.16, yc - d, zc - d), (x1 - 0.16, yc + d, zc + d), edge,
                                  rot=(45, 0, 0), origin=(0.5 * (x0 + x1), yc, zc), seed=0))
    return out

