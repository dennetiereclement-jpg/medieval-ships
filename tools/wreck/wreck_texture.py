"""Textures des epaves (1.38.0) : le MEME algorithme que src/main/java/fr/medievalships/core/WreckTexture.java.

Le jeu calcule les textures des 7 variantes a partir des textures du navire (aucune copie dans le jar) ; ce module fait
exactement le meme calcul (numpy, float64, uniquement + - * / floor min max : aucun ulp ne differe de Java) pour les
apercus, les planches et les icones. Le test JUnit WreckTest compare les deux (empreinte de fixture ecrite par
fixture()).

    import wreck_texture as WT
    out = WT.transform(rgba, "classique", WT.seed("galleon", 0, "classique"), tears=[(u0, v0, u1, v1, amount)])
"""
import hashlib
import json
import os

import numpy as np

VARIANTS = ("classique", "sous_marine", "jungle", "maudite_sang", "maudite_impie", "maudite_necrotique", "maudite_spectral")
# ordre de l'enum Java WreckTypes.Variant (fantome en dernier)
ORDINAL = {v: i for i, v in enumerate(VARIANTS + ("fantome",))}
# couleurs primaires des variantes maudites (NecroTypes.Variant)
PRIMARY = {"maudite_sang": 0xC0121E, "maudite_impie": 0x66D42A, "maudite_necrotique": 0x9B3BFF, "maudite_spectral": 0x35E6D8}
M32 = 0xFFFFFFFF


def fnv1a(s):
    h = 0x811c9dc5
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & M32
    return h


def seed(ship, texture, variant):
    return (fnv1a(ship) ^ ((texture * 0x9E3779B1) & M32) ^ (((ORDINAL[variant] + 1) * 0x2545F491) & M32)) & M32


def _hash(x, y, s):
    """Hash entier d'un point du reseau, dans [0, 1) (WreckTexture.hash)."""
    with np.errstate(over="ignore"):
        x = np.asarray(x).astype(np.int64).astype(np.uint32)
        y = np.asarray(y).astype(np.int64).astype(np.uint32)
        s = np.uint32(s & M32)
        h = (x * np.uint32(0x27d4eb2d)) ^ (y * np.uint32(0x165667b1)) ^ (s * np.uint32(0x9E3779B9))
        h ^= h >> np.uint32(15)
        h = h * np.uint32(0x85ebca6b)
        h ^= h >> np.uint32(13)
        h = h * np.uint32(0xc2b2ae35)
        h ^= h >> np.uint32(16)
        return (h >> np.uint32(8)).astype(np.float64) / 16777216.0


def _noise(px, py, scale, s):
    gx = (px + 0.5) / scale
    gy = (py + 0.5) / scale
    fx0, fy0 = np.floor(gx), np.floor(gy)
    ix, iy = fx0.astype(np.int64), fy0.astype(np.int64)
    fx, fy = gx - fx0, gy - fy0
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)
    a, b = _hash(ix, iy, s), _hash(ix + 1, iy, s)
    c, d = _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
    top = a + (b - a) * sx
    bottom = c + (d - c) * sx
    return top + (bottom - top) * sy


def _fbm(px, py, scale, s):
    return 0.5 * _noise(px, py, scale, s) + 0.3 * _noise(px, py, scale / 2.0, (s + 1) & M32) + 0.2 * _noise(px, py, scale / 4.0, (s + 2) & M32)


def _clamp01(v):
    return np.minimum(np.maximum(v, 0.0), 1.0)


def _mix(c, col, k, m=None):
    """c = c + (col - c) * k, la ou m (masque) est vrai."""
    for i in range(3):
        nv = c[i] + (col[i] - c[i]) * k
        c[i] = nv if m is None else np.where(m, nv, c[i])


def _scale(c, k, m=None):
    for i in range(3):
        nv = c[i] * k
        c[i] = nv if m is None else np.where(m, nv, c[i])


def texels(rgb, X, Y, variant, s):
    """Les texels (3 x N float64) d'une variante (WreckTexture.texel)."""
    r, g, b = rgb
    c = [r.copy(), g.copy(), b.copy()]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(r, np.maximum(g, b))
    mn = np.minimum(r, np.minimum(g, b))
    with np.errstate(divide="ignore", invalid="ignore"):
        sat = np.where(mx <= 0.0, 0.0, (mx - mn) / np.where(mx <= 0.0, 1.0, mx))
    S = lambda k: (s + k) & M32  # noqa: E731
    grain = _hash(X, Y, S(9))
    if variant == "classique":
        _mix(c, (lum, lum, lum), 0.62)
        c[0] = c[0] * 0.93 + 9.0
        c[1] = c[1] * 0.90 + 9.0
        c[2] = c[2] * 0.86 + 10.0
        stain = _fbm(X, Y, 24.0, S(3))
        m = stain > 0.58
        k = 1.0 - np.minimum(0.42, (stain - 0.58) * 1.6)
        c[0] = np.where(m, c[0] * k, c[0])
        c[1] = np.where(m, c[1] * k, c[1])
        c[2] = np.where(m, c[2] * (k * 1.02), c[2])
        bleach = _fbm(X, Y, 40.0, S(5))
        m = bleach < 0.36
        k = (0.36 - bleach) * 95.0
        c[0] = np.where(m, c[0] + k, c[0])
        c[1] = np.where(m, c[1] + k, c[1])
        c[2] = np.where(m, c[2] + k * 0.95, c[2])
        _scale(c, 0.9 + 0.2 * grain)
    elif variant == "sous_marine":
        _mix(c, (lum, lum, lum), 0.5)
        c[0] = c[0] * 0.38 + 20.0
        c[1] = c[1] * 0.52 + 34.0
        c[2] = c[2] * 0.50 + 36.0
        iron = (sat < 0.2) & (lum > 40.0) & (lum < 190.0)
        rust = _fbm(X, Y, 7.0, S(17))
        _mix(c, (122.0, 66.0, 34.0), _clamp01((rust - 0.45) * 3.0) * 0.8, iron & (rust > 0.45))
        algae = _fbm(X, Y, 20.0, S(11))
        _mix(c, (44.0, 88.0, 40.0), _clamp01((algae - 0.55) * 4.0) * 0.72, algae > 0.55)
        silt = _fbm(X, Y, 34.0, S(15))
        _mix(c, (120.0, 118.0, 92.0), _clamp01((silt - 0.62) * 3.0) * 0.45, silt > 0.62)
        dot = _hash(X, Y, S(13))
        _mix(c, (206.0, 202.0, 186.0), 0.8, dot > 0.972)
        _mix(c, (214.0, 160.0, 150.0), 0.7, (dot <= 0.972) & (dot < 0.006))
        _scale(c, 0.82 + 0.16 * grain)
    elif variant == "jungle":
        _mix(c, (lum, lum, lum), 0.42)
        c[0] = c[0] * 0.84 + 6.0
        c[1] = c[1] * 0.90 + 12.0
        c[2] = c[2] * 0.72 + 2.0
        damp = _fbm(X, Y, 30.0, S(23))
        m = damp > 0.55
        k = 1.0 - np.minimum(0.3, (damp - 0.55) * 1.2)
        _scale(c, k, m)
        moss = _fbm(X, Y, 18.0, S(21))
        m = moss > 0.45
        k = _clamp01((moss - 0.45) * 3.5) * 0.85
        light = _noise(X, Y, 3.0, S(25))
        _mix(c, (58.0 + 30.0 * light, 92.0 + 34.0 * light, 30.0 + 14.0 * light), k, m)
        dot = _hash(X, Y, S(27))
        _mix(c, (152.0, 162.0, 72.0), 0.75, dot > 0.986)
        _scale(c, 0.9 + 0.18 * grain)
    else:
        col = PRIMARY[variant]
        pr, pg, pb = float((col >> 16) & 0xff), float((col >> 8) & 0xff), float(col & 0xff)
        _mix(c, (lum, lum, lum), 0.78)
        c[0] = c[0] * 0.40 + 6.0 + pr * 0.035
        c[1] = c[1] * 0.40 + 5.0 + pg * 0.035
        c[2] = c[2] * 0.40 + 8.0 + pb * 0.035
        vein = _noise(X, Y, 14.0, S(31))
        patch = _fbm(X, Y, 28.0, S(35))
        d = np.where(vein > 0.5, vein - 0.5, 0.5 - vein)
        strong = (d < 0.022) & (patch > 0.5)
        halo = (~strong) & (d < 0.055) & (patch > 0.5)
        _mix(c, (pr, pg, pb), 0.88, strong)
        _mix(c, (pr, pg, pb), 0.22, halo)
        crack = _noise(X, Y, 5.0, S(33))
        e = np.where(crack > 0.5, crack - 0.5, 0.5 - crack)
        _mix(c, (pr * 0.8, pg * 0.8, pb * 0.8), 0.6, (e < 0.025) & (patch > 0.55))
        _scale(c, 0.88 + 0.2 * grain)
    return c


def _channel(v):
    return np.clip(np.floor(v + 0.5), 0, 255).astype(np.uint8)


HOLE_SHARE = 0.8
FRAY_BAND = 0.22


def _small(cls, c):
    """Texels de classe c dans des composantes (4-connexes, dans la zone) de 1 ou 2 texels (WreckTexture.small)."""
    m = cls == c
    H, W = m.shape
    left = np.zeros_like(m)
    right = np.zeros_like(m)
    up = np.zeros_like(m)
    down = np.zeros_like(m)
    left[:, 1:] = m[:, :-1]
    right[:, :-1] = m[:, 1:]
    up[1:, :] = m[:-1, :]
    down[:-1, :] = m[1:, :]
    nb = (left.astype(int) + right + up + down) * m
    out = m & (nb == 0)
    one = m & (nb == 1)
    # le voisin unique (meme ordre de recherche que Java : gauche, droite, haut, bas) n'a lui aussi qu'un voisin
    nbl = np.zeros_like(nb)
    nbr = np.zeros_like(nb)
    nbu = np.zeros_like(nb)
    nbd = np.zeros_like(nb)
    nbl[:, 1:] = nb[:, :-1]
    nbr[:, :-1] = nb[:, 1:]
    nbu[1:, :] = nb[:-1, :]
    nbd[:-1, :] = nb[1:, :]
    j = np.where(left, nbl, np.where(right, nbr, np.where(up, nbu, nbd)))
    return out | (one & (j == 1))


def tear(out, rect, amount, s):
    """Dechire une zone (u0, v0, u1, v1 en texels, u1/v1 exclus) comme WreckTexture.tear : quelques GRANDS trous aux bords
    irreguliers (bruit basse frequence sous le quantile amount x HOLE_SHARE de la toile), le bas effiloche en lanieres
    verticales de longueurs inegales, aucun texel isole (composantes de moins de 3 texels comblees / arrachees), une bordure
    de toile brulee autour des trous."""
    Ht, Wt = out.shape[:2]
    u0, v0, u1, v1 = max(0, int(rect[0])), max(0, int(rect[1])), min(Wt, int(rect[2])), min(Ht, int(rect[3]))
    W, H = u1 - u0, v1 - v0
    if W < 2 or H < 2:
        return
    Y, X = np.mgrid[v0:v1, u0:u1]
    noise = 0.7 * _noise(X, Y, 10.0, (s + 41) & M32) + 0.3 * _noise(X, Y, 4.5, (s + 43) & M32)
    sub = out[v0:v1, u0:u1]
    cls = np.where(sub[..., 3] != 0, 1, 0).astype(np.int8)
    canvas = int((cls == 1).sum())
    if canvas == 0:
        return
    values = np.sort(noise[cls == 1])
    k = int(np.floor(amount * HOLE_SHARE * canvas))
    k = max(0, min(canvas - 1, k))
    thr = values[k]
    cls[(cls == 1) & (noise < thr)] = 2
    band = max(2, int(np.floor(H * FRAY_BAND)))
    q = np.arange(W) // 2
    h1 = _hash(q, np.full(W, 7), (s + 47) & M32)
    h2 = _hash(q, np.full(W, 13), (s + 49) & M32)
    length = np.where(h1 < 0.35, 0, np.floor(h2 * (band + 1)).astype(int))
    rows = np.arange(H)[:, None]
    fray = rows >= (H - length)[None, :]
    cls[(cls == 1) & fray] = 2
    cls[_small(cls, 2)] = 1
    cls[_small(cls, 1)] = 2
    # bordure brulee : distance de Tchebychev 1 ou 2 au trou le plus proche
    hole = cls == 2
    pad = np.zeros((H + 4, W + 4), bool)
    pad[2:-2, 2:-2] = hole
    d1 = np.zeros((H, W), bool)
    d2 = np.zeros((H, W), bool)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dx == 0 and dy == 0:
                continue
            sh = pad[2 + dy:2 + dy + H, 2 + dx:2 + dx + W]
            if max(abs(dx), abs(dy)) == 1:
                d1 |= sh
            else:
                d2 |= sh
    canv = cls == 1
    m1 = canv & d1
    m2 = canv & d2 & ~d1
    for target, kk, m in (((34.0, 24.0, 16.0), 0.55, m1), ((60.0, 45.0, 30.0), 0.3, m2)):
        for i in range(3):
            ch = sub[..., i].astype(np.float64)
            nv = ch + (target[i] - ch) * kk
            sub[..., i] = np.where(m, np.clip(np.floor(nv + 0.5), 0, 255), sub[..., i]).astype(np.uint8)
    sub[hole] = 0


def transform(rgba, variant, s, tears=()):
    """Texture d'une variante (tableau H x W x 4 uint8) ; tears = [(u0, v0, u1, v1, amount), ...]."""
    a = np.asarray(rgba).astype(np.uint8)
    out = a.copy()
    if variant != "fantome":
        H, W = a.shape[:2]
        Y, X = np.mgrid[0:H, 0:W]
        m = a[..., 3] != 0
        rgb = [a[..., i][m].astype(np.float64) for i in range(3)]
        c = texels(rgb, X[m], Y[m], variant, s)
        for i in range(3):
            out[..., i][m] = _channel(c[i])
    for t in tears:
        tear(out, t[:4], float(t[4]), s)
    return out


def synthetic(w=64, h=48):
    """Image d'essai deterministe (la meme que WreckTest.synthetic)."""
    Y, X = np.mgrid[0:h, 0:w]
    r = (X * 7 + Y * 3) % 256
    g = (X * 2 + Y * 11 + 40) % 256
    b = (X * 5 + Y * 5 + 90) % 256
    a = np.where((X + Y) % 17 == 0, 0, 255)
    return np.stack([r, g, b, a], -1).astype(np.uint8)


def digest(rgba):
    """Empreinte SHA-1 des texels ARGB (entiers 32 bits gros-boutistes, ligne par ligne), comme WreckTest."""
    a = np.asarray(rgba).astype(np.uint32)
    argb = (a[..., 3] << 24) | (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    return hashlib.sha1(argb.astype(">u4").tobytes()).hexdigest()


def fixture(path):
    """Ecrit la fixture JUnit : empreinte de chaque variante sur l'image d'essai (graine du galion, texture 0, une dechirure)."""
    img = synthetic()
    out = {"ship": "galleon", "texture": 0, "w": 64, "h": 48, "tear": [10, 8, 40, 30, 0.4], "digests": {}}
    for v in VARIANTS + ("fantome",):
        s = seed("galleon", 0, v)
        out["digests"][v] = digest(transform(img, v, s, [tuple(out["tear"])]))
    # la vraie texture du galion avec les dechirures de son patch (classique, texture 0) : le test Java refait le calcul
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    assets = os.path.join(root, "src/main/resources/assets/medievalships")
    ppath = os.path.join(assets, "wreck/galleon.patch.json")
    if os.path.exists(ppath):
        from PIL import Image
        with open(ppath) as f:
            tears = [tuple(t["rect"]) + (t["amount"],) for t in json.load(f)["tears"] if t["texture"] == 0]
        real = np.array(Image.open(os.path.join(assets, "textures/entity/galleon.png")).convert("RGBA"))
        out["galleon_classique_0"] = digest(transform(real, "classique", seed("galleon", 0, "classique"), tears))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    return out
