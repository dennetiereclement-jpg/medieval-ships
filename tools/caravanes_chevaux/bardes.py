"""Peintres des bardes de chevaux de caravane (1.48.0, équipe C) : plaques de métal (acier poli, fer noirci, laiton,
bronze, or, émail), de cuir bouilli, de bois, d'os ou de pierre, avec bords roulés, rivets, cannelures et motifs
repoussés ; pans de tissu (galon, broderie, découpe et franges à canal alpha) ; lames de crinet ; boucles.

Pixel-art procédural maison (aucune image téléchargée) : chaque peintre renvoie un tableau h x w x 4 (RGBA, 0..255).
"""
import math

import numpy as np

import chevlib as cl

hexc, mix, _rng = cl.hexc, cl.mix, cl._rng
WHITE = np.array([255.0, 255.0, 255.0])
WARM = np.array([255.0, 244.0, 210.0])


def lowfreq(w, h, rng, cells=4):
    """Bruit basse fréquence (-1..1) : grille aléatoire interpolée."""
    gw, gh = max(2, int(math.ceil(w / cells)) + 2), max(2, int(math.ceil(h / cells)) + 2)
    g = rng.uniform(-1, 1, (gh, gw))
    ys, xs = np.linspace(0, gh - 2.001, h), np.linspace(0, gw - 2.001, w)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    a = g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx
    b = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def _rgba(w, h, col):
    a = np.zeros((h, w, 4))
    a[..., :3] = col
    a[..., 3] = 255
    return a


# ---------------------------------------------------------------- surfaces

def surface(w, h, col, key, finish="acier", wear=1.0):
    """Surface d'une plaque selon sa finition (sans bord ni rivet)."""
    r = _rng("surface", key, finish)
    col = np.asarray(col, float)
    a = _rgba(w, h, col)
    yy, xx = np.mgrid[0:h, 0:w]
    v = yy / max(1, h - 1)
    u = xx / max(1, w - 1)
    lf = lowfreq(w, h, r, max(3, min(w, h) // 3))
    if finish in ("acier", "laiton", "or", "bronze", "email"):
        hi = WHITE if finish in ("acier", "email") else WARM
        # reflet de ciel en haut, bande spéculaire, ligne d'horizon sombre, reflet du sol en bas
        g = 1.18 - 0.42 * v
        spec = np.exp(-((v - 0.24) / 0.09) ** 2)
        dark = np.exp(-((v - 0.58) / 0.12) ** 2)
        a[..., :3] *= (g - 0.22 * dark + 0.04 * lf)[..., None]
        a[..., :3] = mix(a[..., :3], hi, (0.5 if finish != "email" else 0.32) * spec[..., None])
        # brossage horizontal
        a[..., :3] *= (1 + r.normal(0, 0.035, (h, 1)))[:, :, None]
        if finish == "bronze":
            pat = (lf + r.normal(0, 0.25, (h, w))) > 0.55 * (2 - wear)
            a[pat, :3] = mix(a[pat, :3], hexc("3fae96"), 0.55)
    elif finish == "noir":
        a[..., :3] *= (1.12 - 0.3 * v + 0.07 * lf)[..., None]
        spec = np.exp(-((v - 0.22) / 0.1) ** 2)
        a[..., :3] = mix(a[..., :3], hexc("b8c0d0"), 0.16 * spec[..., None])
        a[..., :3] += r.normal(0, 4.0, (h, w, 1))
        rust = (lf + r.normal(0, 0.35, (h, w))) > 1.05 - 0.25 * wear
        a[rust, :3] = mix(a[rust, :3], hexc("6a3a1c"), 0.45)
    elif finish == "cuir":
        a[..., :3] *= (1.1 - 0.25 * v + 0.1 * lf)[..., None]
        a[..., :3] += r.normal(0, 5.0, (h, w, 1))
        pores = r.uniform(0, 1, (h, w)) < 0.08
        a[pores, :3] *= 0.86
    elif finish == "bois":
        grain = np.sin(2 * math.pi * (yy / 3.2 + 0.9 * lf + 0.15 * np.sin(xx / 5.0)))
        a[..., :3] *= (1.06 - 0.2 * v + 0.09 * grain)[..., None]
        a[..., :3] += r.normal(0, 3.0, (h, w, 1))
        for _ in range(max(1, w * h // 400)):
            kx, ky = int(r.integers(2, max(3, w - 2))), int(r.integers(2, max(3, h - 2)))
            d = np.hypot(xx - kx, (yy - ky) * 1.6)
            a[d < 1.6, :3] *= 0.7
    elif finish == "os":
        a[..., :3] *= (1.1 - 0.22 * v + 0.06 * lf)[..., None]
        a[..., :3] += r.normal(0, 4.0, (h, w, 1))
        for _ in range(max(2, w * h // 110)):
            x, y = int(r.integers(0, w)), int(r.integers(0, h))
            for k in range(int(r.integers(3, 8))):
                x += int(r.integers(0, 2))
                y += int(r.integers(-1, 2))
                if 0 <= x < w and 0 <= y < h:
                    a[y, x, :3] = mix(a[y, x, :3], hexc("6a5a40"), 0.55)
    elif finish == "pierre":
        a[..., :3] *= (1.08 - 0.2 * v + 0.12 * lf)[..., None]
        a[..., :3] += r.normal(0, 9.0, (h, w, 1))
        moss = (lowfreq(w, h, r, 5) + r.normal(0, 0.3, (h, w))) > 0.75 * (2 - wear)
        a[moss & (yy > h * 0.3), :3] = mix(a[moss & (yy > h * 0.3), :3], hexc("4f7a34"), 0.6)
    else:
        a[..., :3] *= (1.1 - 0.25 * v)[..., None]
    # usure : rayures claires et chocs sombres
    if finish in ("acier", "laiton", "or", "bronze", "noir", "email") and wear > 0:
        for _ in range(int(w * h // 90 * wear)):
            x, y = int(r.integers(1, max(2, w - 3))), int(r.integers(1, max(2, h - 2)))
            for k in range(int(r.integers(2, 5))):
                if x + k < w:
                    a[y, x + k, :3] = mix(a[y, x + k, :3], WHITE, 0.22)
        for _ in range(int(w * h // 160 * wear)):
            x, y = int(r.integers(0, w)), int(r.integers(0, h))
            a[y, x, :3] *= 0.72
    return a


def dome(a, cx=0.4, cy=0.35, k=0.22):
    """Bombé : plus clair autour de (cx, cy) (fractions), plus sombre vers les bords."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx / max(1, w - 1) - cx) * 1.2, (yy / max(1, h - 1) - cy))
    a[..., :3] *= (1 + k * (0.55 - d))[..., None]
    return a


def rivet(a, x, y, col, big=False):
    """Rivet 2 x 2 (3 x 3 si big) : reflet en haut à gauche, ombre portée en bas à droite."""
    h, w = a.shape[:2]
    col = np.asarray(col, float)
    n = 3 if big else 2
    for j in range(n):
        for i in range(n):
            px, py = x + i, y + j
            if 0 <= px < w and 0 <= py < h:
                c = col if i + j else mix(col, WARM, 0.6)
                if i + j >= n:
                    c = col * 0.62
                a[py, px, :3] = c
    for dx, dy in ((n, 1), (1, n), (n, n)):
        px, py = x + dx, y + dy
        if 0 <= px < w and 0 <= py < h:
            a[py, px, :3] *= 0.6


def border(a, b, col, mask=None, roll=True):
    """Bord roulé de b texels autour de la plaque (ou du masque) : liseré clair dedans, trait sombre dehors."""
    h, w = a.shape[:2]
    col = np.asarray(col, float)
    m = np.ones((h, w), bool) if mask is None else mask
    dist = _inner_distance(m, b + 1)
    band = m & (dist < b)
    a[band, :3] = col * (1 + 0.04 * _rng("bord", h, w).uniform(-1, 1, (int(band.sum()), 1)))
    if roll and b >= 2:
        a[m & (dist == 0), :3] = col * 0.5
        a[m & (dist == 1), :3] = mix(col, WARM, 0.45)
        a[m & (dist == b - 1), :3] = col * 0.72
    inner = m & (dist == b)
    a[inner, :3] *= 0.72                     # ombre du bord sur la plaque
    return dist


def _inner_distance(m, cap):
    """Distance (en texels, 4-voisins) au bord du masque, plafonnée à cap."""
    h, w = m.shape
    dist = np.full((h, w), cap, int)
    cur = m.copy()
    for d in range(cap):
        er = cur.copy()
        er[1:, :] &= cur[:-1, :]
        er[:-1, :] &= cur[1:, :]
        er[:, 1:] &= cur[:, :-1]
        er[:, :-1] &= cur[:, 1:]
        er[0, :] = er[-1, :] = False
        er[:, 0] = er[:, -1] = False
        edge = cur & ~er
        dist[edge] = np.minimum(dist[edge], d)
        cur = er
    dist[~m] = -1
    return dist


def emboss(a, mask, x0, y0, col=None, k=0.22):
    """Motif repoussé : relevé (reflet en haut à gauche, ombre en bas à droite), teinte col si donnée."""
    h, w = a.shape[:2]
    pts = {(i, j) for j, row in enumerate(mask) for i, ch in enumerate(row) if ch in "#+-"}
    for (i, j) in pts:
        x, y = x0 + i, y0 + j
        if not (0 <= x < w and 0 <= y < h):
            continue
        c = a[y, x, :3] * (1 + k * 0.4) if col is None else mix(a[y, x, :3], col, 0.75)
        if (i - 1, j) not in pts or (i, j - 1) not in pts:
            c = mix(c, WARM, 0.35)
        if (i + 1, j) not in pts and (i, j + 1) not in pts:
            c = c * 0.75
        a[y, x, :3] = c
    for (i, j) in pts:
        for dx, dy in ((1, 1), (1, 0), (0, 1)):
            q = (i + dx, j + dy)
            x, y = x0 + q[0], y0 + q[1]
            if q not in pts and 0 <= x < w and 0 <= y < h:
                a[y, x, :3] *= 0.68
    return a


def shape_mask(w, h, shape, top, fringe=0):
    """Masque d'une découpe de bas de pièce : plein jusqu'à la ligne top, puis la forme (round, point, leaf, square,
    fang, wave) jusqu'à h - fringe. Renvoie (mask, contour[x] = première ligne hors du tissu)."""
    span = max(1, h - fringe - top)
    contour = np.zeros(w, int)
    for x in range(w):
        p = (x + 0.5) / w
        if shape == "point":
            d = 1 - abs(p - 0.5) * 2
        elif shape == "leaf":
            d = math.sin(math.pi * p) ** 0.55
        elif shape == "square":
            d = 1.0 if 0.1 < p < 0.9 else 0.55
        elif shape == "fang":                 # deux crocs
            q = (p * 2) % 1.0
            d = (1 - abs(q - 0.5) * 2) ** 0.8
        elif shape == "wave":                 # deux lobes arrondis
            q = (p * 2) % 1.0
            d = math.sqrt(max(0.0, 1 - ((q - 0.5) / 0.5) ** 2))
        elif shape == "flat":
            d = 1.0
        else:                                 # round
            d = math.sqrt(max(0.0, 1 - ((p - 0.5) / 0.5) ** 2)) ** 0.7
        contour[x] = top + int(round(span * d))
    yy = np.mgrid[0:h, 0:w][0]
    return yy < contour[None, :], contour


# ---------------------------------------------------------------- plaques

def plate(w, h, col, edge, key, finish="acier", b=2, rivets=None, rivet_step=5, flutes=0, motif=None,
          motif_col=None, scallop=None, scallop_depth=0.3, wear=1.0, ridge=None, lames=0, dome_k=0.22):
    """Plaque de barde : surface, bombé, cannelures (flutes > 0 : verticales), lames (bandes horizontales
    imbriquées), arête (ridge = 'v' ou 'h' : au milieu), motif repoussé centré, bord roulé, rivets sur le bord, bas
    découpé (scallop = forme) à canal alpha."""
    a = surface(w, h, col, key, finish, wear)
    dome(a, k=dome_k)
    col, edge = np.asarray(col, float), np.asarray(edge, float)
    yy, xx = np.mgrid[0:h, 0:w]
    if lames:
        step = h / (lames + 1)
        for k in range(1, lames + 1):
            y = int(round(k * step))
            if 1 < y < h - 2:
                a[y, :, :3] *= 0.55
                a[y + 1, :, :3] = mix(a[y + 1, :, :3], WARM, 0.35)
                a[max(0, y - 2):y, :, :3] *= 0.9
    if flutes:
        for k in range(1, flutes + 1):
            x = int(round(k * w / (flutes + 1)))
            a[:, x, :3] = mix(a[:, x, :3], WARM, 0.4)
            if x + 1 < w:
                a[:, x + 1, :3] *= 0.62
    if ridge == "v":
        c = w // 2
        a[:, c - 1, :3] = mix(a[:, c - 1, :3], WARM, 0.5)
        a[:, c, :3] *= 0.6
    elif ridge == "h":
        c = h // 2
        a[c - 1, :, :3] = mix(a[c - 1, :, :3], WARM, 0.5)
        a[c, :, :3] *= 0.6
    if motif is not None:
        mh, mw = len(motif), max(len(r) for r in motif)
        emboss(a, motif, (w - mw) // 2, (h - mh) // 2 - (1 if scallop else 0), motif_col)
    mask = None
    if scallop:
        mask, contour = shape_mask_row(w, h, scallop, scallop_depth)
        a[~mask, 3] = 0
    dist = border(a, b, edge, mask) if b else None
    if rivets is not None and b:
        rv = np.asarray(rivets, float)
        off = max(0, (b - 2) // 2)
        for x in range(b + 1, w - b - 2, rivet_step):
            rivet(a, x, off, rv)
            yb = h - b + off if mask is None else int(contour[min(w - 1, x)]) - b + off
            if 0 <= yb < h and (mask is None or mask[min(h - 1, yb), x]):
                rivet(a, x, yb, rv)
        if h > 3 * rivet_step:
            for y in range(b + rivet_step // 2, h - 2 * b - 1, rivet_step):
                rivet(a, off, y, rv)
                rivet(a, w - b + off, y, rv)
    return a


def shape_mask_row(w, h, shape, depth):
    """Bas découpé en festons répétés (largeur ~6 texels) : profondeur depth (fraction de h, plafonnée)."""
    period = max(5, int(round(w / max(1, round(w / 7)))))
    dep = max(2, min(int(round(h * depth)), 5))
    contour = np.zeros(w, int)
    for x in range(w):
        p = ((x % period) + 0.5) / period
        if shape == "point":
            d = 1 - abs(p - 0.5) * 2
        elif shape == "square":
            d = 1.0 if 0.18 < p < 0.82 else 0.0
        else:
            d = math.sqrt(max(0.0, 1 - ((p - 0.5) / 0.5) ** 2))
        contour[x] = h - dep + int(round(dep * d))
    yy = np.mgrid[0:h, 0:w][0]
    return yy < contour[None, :], contour


def lame(w, h, col, edge, key, finish="acier", rivets=None, wear=1.0, trim=True):
    """Lame de crinet : bombée, bord inférieur roulé (clair puis ombre), deux rivets en haut, liseré du thème."""
    a = surface(w, h, col, key, finish, wear)
    yy = np.mgrid[0:h, 0:w][0]
    a[..., :3] *= (1.2 - 0.45 * np.abs(yy - h * 0.4) / (h * 0.6))[..., None]
    edge = np.asarray(edge, float)
    if trim:
        a[h - 3:h, :, :3] = edge
        a[h - 3, :, :3] = mix(edge, WARM, 0.5)
        a[h - 1, :, :3] = edge * 0.45
        a[:, 0, :3] = edge * 0.8
        a[:, -1, :3] = edge * 0.55
    a[0, :, :3] *= 0.6
    if rivets is not None:
        rivet(a, 2, 2, rivets)
        rivet(a, w - 4, 2, rivets)
    return a


def buckle(w, h, col, key):
    """Boucle : cadre d'or (alpha au centre), ardillon."""
    a = cl.gold(w, h, col, key)
    a[2:h - 2, 2:w - 2, 3] = 0
    a[h // 2 - 1:h // 2 + 1, 1:w - 2, :3] = np.asarray(col, float) * 0.8
    a[h // 2 - 1:h // 2 + 1, 1:w - 2, 3] = 255
    return a


# ---------------------------------------------------------------- tissus

def pan(w, h, col, trim, key, shape="round", motif=None, motif_col=None, fringe=None, lining=False, band=6,
        stripes=None, edge_col=None):
    """Pan de caparaçon (vu de face, haut = bord accroché) : drap saturé à deux plis, galon d'or en haut, liseré sur
    les côtés, motif brodé au centre, bas découpé (shape) cerné d'un liseré, franges (fringe = couleur) à canal alpha.
    lining : la doublure (drap uni plus sombre, même découpe)."""
    r = _rng("pan", key, lining)
    col, trim = cl._sat(col, 1.15), np.asarray(trim, float)
    fr = 7 if fringe is not None else 0
    top = int(h * 0.62)
    mask, contour = shape_mask(w, h, shape, top, fr)
    a = _rgba(w, h, col if not lining else col * 0.62)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., :3] += r.normal(0, 4, (h, w, 1))
    a[..., :3] *= (1 + 0.035 * (((xx + yy) % 2) - 0.5))[..., None]          # trame
    if stripes is not None:                                                   # bandes verticales (mi-parti)
        s = np.asarray(stripes, float)
        sel = (xx * 3 // w) == 1
        a[sel, :3] = mix(a[sel, :3], s if not lining else s * 0.62, 0.85)
    fold = np.sin(2 * math.pi * (xx + 0.5) / w * 2 + 0.6)
    a[..., :3] *= (1 + 0.11 * np.round(fold * 1.4) / 1.4 * (0.3 + 0.7 * yy / h))[..., None]
    a[..., :3] *= np.linspace(1.04, 0.8, h)[:, None, None]
    edge_col = trim if edge_col is None else np.asarray(edge_col, float)
    if not lining:
        if motif is not None:
            mh, mw = len(motif), max(len(rw) for rw in motif)
            y0 = band + max(2, (top - band - mh) // 2)
            cl.embroider(a, motif, (w - mw) // 2, y0, motif_col if motif_col is not None else trim, col)
        # liseré sur les côtés
        for x in (0, w - 1):
            a[band:, x, :3] = edge_col * (0.85 if x else 1.0)
        a[band:, 1, :3] = mix(a[band:, 1, :3], edge_col * 0.5, 0.5)
        a[band:, w - 2, :3] = mix(a[band:, w - 2, :3], edge_col * 0.5, 0.5)
    # liseré qui suit la découpe
    dist = _inner_distance(mask, 3)
    lo = mask & (dist >= 0) & (dist < 2) & (yy >= top - 1)
    a[lo, :3] = edge_col if not lining else edge_col * 0.6
    a[mask & (dist == 1) & (yy >= top - 1), :3] = mix(edge_col, WARM, 0.35) if not lining else edge_col * 0.5
    a[mask & (dist == 2) & (yy >= top - 1), :3] *= 0.7
    a[~mask, 3] = 0
    # franges : un fil sur deux, longueur variable, nœud sombre en haut
    if fringe is not None:
        fc = np.asarray(fringe, float)
        for x in range(w):
            if x % 2:
                continue
            c0 = contour[x]
            ln = fr - int(r.integers(0, 3))
            for k in range(ln):
                y = c0 + k
                if y < h:
                    t = k / max(1, ln - 1)
                    a[y, x, :3] = (fc * (1.05 - 0.4 * t)) if not lining else fc * 0.55
                    a[y, x, 3] = 255
            if c0 < h:
                a[c0, x, :3] = fc * 0.55
    if band and not lining:
        cl.gold_band(a, 0, band, 0, w, trim)
    elif band:
        a[0:band, :, :3] = trim * 0.4
    return a


def lining(w, h, col, key):
    """Doublure unie (faces intérieures)."""
    r = _rng("lining", key)
    a = _rgba(w, h, np.asarray(col, float) * 0.6)
    a[..., :3] += r.normal(0, 3, (h, w, 1))
    return a


def leather_strap(w, h, col, key, stitch=None, studs=None, stud_step=6):
    """Courroie de cuir : bords plus sombres, piqûre, clous (studs) optionnels."""
    a = cl.leather(w, h, col, key, stitch=stitch)
    a[0, :, :3] *= 0.6
    a[-1, :, :3] *= 0.55
    if studs is not None and h >= 4:
        for x in range(2, w - 2, stud_step):
            rivet(a, x, h // 2 - 1, studs)
    return a


def chain(w, h, col, key):
    """Chaîne : maillons alternés (alpha entre les maillons)."""
    a = cl.gold(w, h, col, key)
    a[..., 3] = 0
    col = np.asarray(col, float)
    for x in range(0, w, 4):
        if (x // 4) % 2 == 0:
            a[h // 2 - 2:h // 2 + 2, x:x + 4, 3] = 255
            a[h // 2 - 1:h // 2 + 1, x + 1:x + 3, 3] = 0
        else:
            a[h // 2 - 1:h // 2 + 1, x:x + 4, 3] = 255
            a[h // 2 - 1:h // 2 + 1, x:x + 4, :3] = col * 0.75
    return a


# ---------------------------------------------------------------- caparaçon ajusté (1.48.0, seconde passe)
# Peu de bruit : des aplats éclairés d'en haut (dégradés doux), des galons nets, de grands motifs lisses (contour, reflet
# en haut, ombre en bas), des plaques aux reflets peints.

def epx(mask):
    """Agrandit un motif pixel-art d'un facteur 2 en arrondissant ses diagonales (EPX / Scale2x)."""
    h, w = len(mask), max(len(r) for r in mask)
    g = [r.ljust(w, ".") for r in mask]

    def at(y, x):
        return g[y][x] if 0 <= y < h and 0 <= x < w else "."
    out = [[" "] * (2 * w) for _ in range(2 * h)]
    for y in range(h):
        for x in range(w):
            p, a, b, c, d = g[y][x], at(y - 1, x), at(y, x + 1), at(y, x - 1), at(y + 1, x)
            out[2 * y][2 * x] = a if (c == a and c != d and a != b) else p
            out[2 * y][2 * x + 1] = b if (a == b and a != c and b != d) else p
            out[2 * y + 1][2 * x] = c if (d == c and d != b and c != a) else p
            out[2 * y + 1][2 * x + 1] = d if (b == d and b != a and d != c) else p
    return ["".join(r) for r in out]


def big_motif(a, mask, cx, cy, col, outline=None, light=0.32, shadow=0.72, flip=False):
    """Grand motif brodé centré en (cx, cy) : contour d'un texel (outline), aplat col, reflet sur les bords du haut,
    ombre sur ceux du bas ; '+' plus clair, '-' plus sombre. Écrit aussi l'alpha (décalque sur fond transparent)."""
    h, w = a.shape[:2]
    mh, mw = len(mask), max(len(r) for r in mask)
    rows = [r.ljust(mw, ".") for r in mask]
    if flip:
        rows = [r[::-1] for r in rows]
    fill = np.array([[ch != "." for ch in r] for r in rows])
    x0, y0 = int(round(cx - mw / 2)), int(round(cy - mh / 2))
    col = np.asarray(col, float)
    pad = np.pad(fill, 1)
    if outline is not None:
        dil = pad[1:-1, 1:-1] | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
        for j, i in zip(*np.nonzero(dil & ~fill)):
            x, y = x0 + i, y0 + j
            if 0 <= x < w and 0 <= y < h:
                a[y, x, :3] = outline
                a[y, x, 3] = 255
    up, down = ~pad[:-2, 1:-1], ~pad[2:, 1:-1]
    for j, i in zip(*np.nonzero(fill)):
        x, y = x0 + i, y0 + j
        if not (0 <= x < w and 0 <= y < h):
            continue
        c = col.copy()
        ch = rows[j][i]
        if ch == "+":
            c = mix(c, WARM, 0.45)
        elif ch == "-":
            c = c * 0.7
        if up[j, i]:
            c = mix(c, WARM, light)
        elif down[j, i]:
            c = c * shadow
        a[y, x, :3] = c
        a[y, x, 3] = 255
    return a


def galon_h(a, y0, y1, x0, x1, col, dots=True):
    """Galon horizontal net (lignes y0..y1-1, colonnes x0..x1-1) : filets sombres, reflet en haut, points réguliers."""
    h, w = a.shape[:2]
    y0, y1, x0, x1 = max(0, y0), min(h, y1), max(0, x0), min(w, x1)
    if y1 <= y0 or x1 <= x0:
        return a
    col = np.asarray(col, float)
    s = a[y0:y1, x0:x1]
    s[..., :3] = col
    s[..., 3] = np.maximum(s[..., 3], 255)
    n = y1 - y0
    s[0, :, :3] = col * 0.5
    if n >= 2:
        s[-1, :, :3] = col * 0.5
    if n >= 3:
        s[1, :, :3] = mix(col, WARM, 0.5)
    if n >= 4:
        s[-2, :, :3] = col * 0.8
    if dots and n >= 5:
        c = n // 2
        for i in range((x0 + 2) % 4, x1 - x0, 4):
            s[c, i, :3] = col * 0.62
    return a


def galon_v(a, x0, x1, y0, y1, col, dots=True):
    """Galon vertical (colonnes x0..x1-1, lignes y0..y1-1)."""
    galon_h(a.transpose(1, 0, 2), x0, x1, y0, y1, col, dots)
    return a


def galon2(a, y0, y1, x0, x1, col, col2, period=4):
    """1.49.4 : galon brodé deux tons (lignes y0..y1-1) : lisières de col filetées de sombre, champ col2 brodé d'un
    chevron de col (fil clair dessus, ombre dessous) ; un galon simple sous 5 lignes."""
    galon_h(a, y0, y1, x0, x1, col, dots=False)
    h, w = a.shape[:2]
    y0, y1, x0, x1 = max(0, y0), min(h, y1), max(0, x0), min(w, x1)
    n = y1 - y0
    if n < 5 or x1 <= x0:
        return a
    col, col2 = np.asarray(col, float), np.asarray(col2, float)
    f = a[y0 + 2:y1 - 2, x0:x1]
    m = f.shape[0]
    f[..., :3] = col2 * np.linspace(1.08, 0.86, m)[:, None, None]
    for i in range(x1 - x0):
        t = ((i + x0) % period) / period
        y = int(round(abs(t - 0.5) * 2 * (m - 1)))
        f[y, i, :3] = mix(col, WARM, 0.3)
        if y + 1 < m:
            f[y + 1, i, :3] = col * 0.62
    return a


def galon2_v(a, x0, x1, y0, y1, col, col2, period=4):
    """Galon brodé deux tons vertical (colonnes x0..x1-1)."""
    galon2(a.transpose(1, 0, 2), x0, x1, y0, y1, col, col2, period)
    return a


def creases(a, cols, y0, fade=8, dark=0.62, light=0.16, y1=None):
    """1.49.4 : plis peints des pans : creux sombre (un texel, et son voisin à moitié) à chaque jointure, crête claire au
    milieu de chaque pan ; plus marqués vers le bas (la cloche s'ouvre), en fondu sous y0."""
    h, w = a.shape[:2]
    y1 = h if y1 is None else y1
    rows = np.arange(h)
    ramp = np.clip((rows - y0) / max(1, fade), 0, 1) * (0.7 + 0.3 * np.clip((rows - y0) / max(1, y1 - y0), 0, 1))
    ramp[y1:] = 0
    for c0, c1 in cols:
        for x, k in ((int(math.floor(c0)), 1.0), (int(math.floor(c0)) + 1, 0.5), (int(math.ceil(c1)) - 1, 0.6)):
            if 0 <= x < w:
                a[:, x, :3] *= (1 - (1 - dark) * k * ramp)[:, None]
        xm = int(round((c0 + c1) / 2 - 0.5))
        if 0 <= xm < w:
            a[:, xm, :3] = a[:, xm, :3] + (WARM - a[:, xm, :3]) * (light * ramp)[:, None]
    return a


def rot_left(mask):
    """Masque tourné d'un quart de tour : le haut du motif passe à gauche."""
    w = max(len(r) for r in mask)
    rows = [r.ljust(w, ".") for r in mask]
    return ["".join(r[i] for r in rows) for i in reversed(range(w))]


def hem_cut(a, cols, depth, shape, rim=None, top=None):
    """Découpe du bas (canal alpha) : pour chaque bande (c0, c1) de colonnes (flottants), une languette de forme shape
    (round, point, leaf, square, wave, fang, step) de profondeur depth texels ; liseré rim le long de la découpe."""
    h, w = a.shape[:2]
    bottom = h if top is None else top
    for c0, c1 in cols:
        for x in range(max(0, int(math.floor(c0))), min(w, int(math.ceil(c1)))):
            p = min(1.0, max(0.0, (x + 0.5 - c0) / max(1e-6, c1 - c0)))
            q = abs(p - 0.5) * 2
            if shape == "point":
                cut = q
            elif shape == "leaf":
                cut = 1 - math.sqrt(max(0.0, 1 - q * q)) ** 0.6
            elif shape == "square":
                cut = 0.0 if q < 0.78 else 1.0
            elif shape == "wave":
                cut = 0.5 - 0.5 * math.cos(2 * math.pi * p)
                cut = 1 - cut
            elif shape == "fang":
                cut = q ** 0.6
            elif shape == "step":
                cut = 0.0 if q < 0.4 else 0.5 if q < 0.8 else 1.0
            elif shape == "flat":
                cut = 0.0
            else:                                    # round
                cut = 1 - math.sqrt(max(0.0, 1 - q * q))
            d = int(round(depth * cut))
            if d > 0:
                a[bottom - d:bottom, x, 3] = 0
            if rim is not None and bottom - d - 1 >= 0:
                a[bottom - d - 1, x, :3] = rim
    return a


def fringe_cut(a, depth, col, period=2, top=None):
    """Franges : les depth dernières lignes en fils de couleur col, un sur period (le reste transparent)."""
    h, w = a.shape[:2]
    bottom = h if top is None else top
    col = np.asarray(col, float)
    for x in range(w):
        on = x % period == 0
        for k in range(depth):
            y = bottom - depth + k
            if on:
                a[y, x, :3] = col * (1.0 - 0.35 * k / max(1, depth))
                a[y, x, 3] = 255
            else:
                a[y, x, 3] = 0
    return a


def pleats(a, cols, y0, fade=6, k=0.13):
    """Plis des pans : chaque bande (c0, c1) plus claire au milieu, plus sombre sur ses bords, en fondu sous y0."""
    h, w = a.shape[:2]
    ramp = np.clip((np.arange(h) - y0) / max(1, fade), 0, 1)[:, None]
    for n, (c0, c1) in enumerate(cols):
        xs = np.arange(max(0, int(math.floor(c0))), min(w, int(math.ceil(c1))))
        if not len(xs):
            continue
        p = np.clip((xs + 0.5 - c0) / (c1 - c0), 0, 1)
        prof = (1 - k) + 2 * k * np.sin(math.pi * p) ** 1.5 - k * 0.5 + (0.025 if n % 2 else -0.02)
        f = 1 + (prof[None, :] - 1) * ramp
        a[:, xs, :3] *= f[..., None]
    return a


def plaque(w, h, col, edge, finish="acier", rims="tblr", rim=2, ridge=None, spec=0.55, curve=0.22, key="pl"):
    """Plaque aux reflets peints, sans bruit : bombé en travers (v), bande de reflet, arête (ridge 'h' : au milieu des
    lignes), liseré du bord (edge) sur les côtés demandés (t, b, l, r) avec filet clair."""
    col, edge = np.asarray(col, float), np.asarray(edge, float)
    a = _rgba(w, h, col)
    v = (np.arange(h) + 0.5) / h
    u = (np.arange(w) + 0.5) / w
    if finish in ("cuir", "os", "pierre", "bois"):
        g = 1.08 - 0.22 * np.abs(v - 0.45) * 2
        a[..., :3] *= g[:, None, None]
        r = _rng("plaque", key, finish)
        lf = lowfreq(w, h, r, max(3, min(w, h) // 2))
        a[..., :3] *= (1 + (0.05 if finish != "pierre" else 0.09) * lf)[..., None]
    else:
        hi = WHITE if finish in ("acier", "email", "noir") else WARM
        g = 1.0 + curve * (0.5 - np.abs(v - 0.5) * 2)
        a[..., :3] *= g[:, None, None]
        band = np.exp(-((v - 0.32) / 0.1) ** 2)[:, None] * (0.75 + 0.25 * np.sin(u * math.pi))[None, :]
        a[..., :3] = mix(a[..., :3], hi, (spec * (0.55 if finish == "noir" else 1.0)) * band[..., None])
    if ridge == "h":
        c = h // 2
        a[c - 1, :, :3] = mix(a[c - 1, :, :3], WARM, 0.45)
        a[c, :, :3] *= 0.72
    elif ridge == "v":
        c = w // 2
        a[:, c - 1, :3] = mix(a[:, c - 1, :3], WARM, 0.45)
        a[:, c, :3] *= 0.72
    for side in rims:
        for k in range(rim):
            shade = edge * 0.55 if k == 0 else mix(edge, WARM, 0.4) if k == 1 else edge
            if side == "t":
                a[k, :, :3] = shade
            elif side == "b":
                a[h - 1 - k, :, :3] = shade
            elif side == "l":
                a[:, k, :3] = shade
            elif side == "r":
                a[:, w - 1 - k, :3] = shade
    if finish == "cuir":
        for side in rims:                            # piqûre le long du bord
            k = rim + 1
            if side in "tb":
                y = k if side == "t" else h - 1 - k
                if 0 <= y < h:
                    a[y, ::3, :3] = mix(a[y, ::3, :3], edge, 0.7)
            else:
                x = k if side == "l" else w - 1 - k
                if 0 <= x < w:
                    a[::3, x, :3] = mix(a[::3, x, :3], edge, 0.7)
    return a


def spirale_mask(n=32, turns=2.4, width=1.25):
    """Grande spirale (motif des ruines), masque n x n prêt à broder (pas d'agrandissement)."""
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    dx, dy = xx - n / 2, yy - n / 2
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    rmax = n / 2 - 1.5
    b = rmax / (turns * 2 * math.pi)
    k = np.round((r / b - th) / (2 * math.pi))
    d = np.abs(r - b * (th + 2 * math.pi * k))
    m = (d < width) & (r < rmax + 0.6) & (r > 1.2)
    m |= r < 2.2
    return ["".join("#" if v else "." for v in row) for row in m]


def rose_mask(n=32):
    """Rose des vents : quatre grandes pointes, quatre petites, demi-pointes claires, cercle (motif du corsaire)."""
    from PIL import Image, ImageDraw
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)
    c = (n - 1) / 2
    d.ellipse((c - 10.6, c - 10.6, c + 10.6, c + 10.6), outline=1, width=2)
    for k in (1, 3, 5, 7, 0, 2, 4, 6):
        ang = k * math.pi / 4 - math.pi / 2
        L, w = (15.2, 3.0) if k % 2 == 0 else (9.5, 2.2)
        tip = (c + L * math.cos(ang), c + L * math.sin(ang))
        lf = (c + w * math.cos(ang - math.pi / 2), c + w * math.sin(ang - math.pi / 2))
        rt = (c + w * math.cos(ang + math.pi / 2), c + w * math.sin(ang + math.pi / 2))
        d.polygon([(c, c), tip, lf], fill=2)
        d.polygon([(c, c), tip, rt], fill=1)
    a = np.array(img)
    sym = ".#+"
    return ["".join(sym[int(v)] for v in row) for row in a]


# ---------------------------------------------------------------- bardes de tournoi (1.49.2, troisième passe)
# Draps plissés, semis de petits motifs, bordures d'hermine, de runes, de lierre ou de clous, champs partis, usure.

def stamp_mask(a, mask, x0, y0, col, outline=None, alpha_only=True):
    """Petit motif ('#' couleur, '+' reflet, '-' ombre) posé en (x0, y0) ; seulement sur le tissu (alpha > 0) si
    alpha_only ; contour d'un texel (outline) autour."""
    h, w = a.shape[:2]
    col = np.asarray(col, float)
    pts = [(i, j, ch) for j, row in enumerate(mask) for i, ch in enumerate(row) if ch in "#+-"]
    if outline is not None:
        outline = np.asarray(outline, float)
        S = {(i, j) for i, j, _ in pts}
        for i, j, _ in pts:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (i + dx, j + dy)
                x, y = x0 + q[0], y0 + q[1]
                if q not in S and 0 <= x < w and 0 <= y < h and (not alpha_only or a[y, x, 3] > 0):
                    a[y, x, :3] = mix(a[y, x, :3], outline, 0.7)
    for i, j, ch in pts:
        x, y = x0 + i, y0 + j
        if 0 <= x < w and 0 <= y < h and (not alpha_only or a[y, x, 3] > 0):
            c = col if ch == "#" else mix(col, WARM, 0.45) if ch == "+" else col * 0.68
            a[y, x, :3] = c
    return a


def semis(a, mask, col, step=(12, 10), outline=None, offset=(0, 0), region=None, key="semis", jitter=0):
    """Semis : le petit motif mask posé en quinconce (pas step), sur le tissu ; region : masque (h, w) des texels où il
    peut aller (le motif entier doit y tenir)."""
    h, w = a.shape[:2]
    mh, mw = len(mask), max(len(r) for r in mask)
    sx, sy = step
    r = _rng("semis", key)
    row = 0
    for y in range(offset[1] - sy, h, sy):
        x_start = offset[0] + (sx // 2 if row % 2 else 0) - sx
        row += 1
        for x in range(x_start, w, sx):
            jx = int(r.integers(-jitter, jitter + 1)) if jitter else 0
            jy = int(r.integers(-jitter, jitter + 1)) if jitter else 0
            X, Y = x + jx, y + jy
            if X < 0 or Y < 0 or X + mw > w or Y + mh > h:
                continue
            if region is not None and not region[Y:Y + mh, X:X + mw].all():
                continue
            if (a[Y:Y + mh, X:X + mw, 3] == 0).any():
                continue
            stamp_mask(a, mask, X, Y, col, outline)
    return a


def plis(a, period=8.0, k=0.16, phase=0.0, y0=0, fade=6, sharp=1.6):
    """Plis verticaux : creux sombres, crêtes claires (période en texels), en fondu sous la ligne y0."""
    h, w = a.shape[:2]
    xs = np.arange(w) + 0.5
    s = np.sin(2 * math.pi * (xs / period + phase))
    prof = np.sign(s) * np.abs(s) ** (1 / sharp)
    ramp = np.clip((np.arange(h) - y0) / max(1, fade), 0, 1)[:, None]
    f = 1 + k * prof[None, :] * ramp
    a[..., :3] *= f[..., None]
    crest = (np.abs(s - 1) < 0.08)[None, :] & (ramp > 0.5)
    a[..., :3] = np.where(crest[..., None], mix(a[..., :3], WARM, 0.12), a[..., :3])
    return a


ERMINE = [".#.", "#+#", ".#.", "###", "#.#"]


def hermine(a, y0, y1, x0=0, x1=None, key="hermine"):
    """Bordure d'hermine : fourrure blanche (mèches douces) semée de mouchetures noires, de y0 à y1."""
    h, w = a.shape[:2]
    x1 = w if x1 is None else x1
    y0, y1 = max(0, y0), min(h, y1)
    r = _rng("hermine", key)
    s = a[y0:y1, x0:x1]
    hh, ww = s.shape[:2]
    if hh <= 0 or ww <= 0:
        return a
    base = np.array([244.0, 240.0, 230.0])
    s[..., :3] = base * (1 + r.normal(0, 0.025, (hh, ww, 1)))
    yy, xx = np.mgrid[0:hh, 0:ww]
    s[..., :3] *= (1.02 - 0.12 * yy / max(1, hh - 1))[..., None]
    streak = r.uniform(0, 1, (hh, ww)) < 0.12
    s[streak, :3] *= 0.9
    s[0, :, :3] = base * 0.72
    s[-1, :, :3] = base * 0.7
    sx = 7
    for j, yy0 in enumerate(range(1, hh - 4, 6)):
        for xx0 in range(1 + (3 if j % 2 else 0), ww - 2, sx):
            stamp_mask(s, ERMINE, xx0, yy0, (24, 22, 26), alpha_only=False)
    return a


def bande_motifs(a, y0, y1, mask, col, bg, x0=0, x1=None, gap=3, trim=None, outline=None):
    """Bande brodée : fond bg entre deux filets trim, petits motifs répétés au milieu."""
    h, w = a.shape[:2]
    x1 = w if x1 is None else x1
    y0, y1 = max(0, y0), min(h, y1)
    if y1 - y0 < 3:
        return a
    a[y0:y1, x0:x1, :3] = np.asarray(bg, float) * np.linspace(1.04, 0.9, y1 - y0)[:, None, None]
    if trim is not None:
        t = np.asarray(trim, float)
        a[y0, x0:x1, :3] = t * 0.6
        a[y0 + 1, x0:x1, :3] = mix(t, WARM, 0.4)
        a[y1 - 1, x0:x1, :3] = t * 0.55
        a[y1 - 2, x0:x1, :3] = t
    mh, mw = len(mask), max(len(r) for r in mask)
    yy = y0 + (y1 - y0 - mh) // 2
    for x in range(x0 + gap // 2 + 1, x1 - mw, mw + gap):
        stamp_mask(a, mask, x, yy, col, outline, alpha_only=False)
    return a


def clous(a, y, col, x0=0, x1=None, step=5, big=False):
    """Rangée de clous (rivets) sur la ligne y."""
    h, w = a.shape[:2]
    x1 = w if x1 is None else x1
    for x in range(x0 + 1, x1 - 2, step):
        if 0 <= y < h and a[y, x, 3] > 0:
            rivet(a, x, y, col, big)
    return a


def usure(a, key, amount=1.0, holes=True, sand=None):
    """Usure : délavé par plaques, taches, accrocs (alpha) et fils tirés près des bords."""
    h, w = a.shape[:2]
    r = _rng("usure", key)
    lf = lowfreq(w, h, r, max(5, min(w, h) // 3))
    sand = np.array([196.0, 178.0, 134.0]) if sand is None else np.asarray(sand, float)
    fade = np.clip(0.25 * amount * (lf + 0.6), 0, 0.45)[..., None]
    a[..., :3] = mix(a[..., :3], sand, fade)
    for _ in range(int(w * h // 260 * amount)):
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        rr = r.uniform(1.0, 2.6)
        yy, xx = np.ogrid[0:h, 0:w]
        m = (xx - x) ** 2 + (yy - y) ** 2 < rr * rr
        a[m, :3] *= r.uniform(0.78, 0.9)
    if holes:
        for _ in range(int(w * h // 1500 * amount)):
            x, y = int(r.integers(2, max(3, w - 2))), int(r.integers(h // 3, max(h // 3 + 1, h - 2)))
            for k in range(int(r.integers(2, 5))):
                xx, yy = x + int(r.integers(-1, 2)), y + k
                if 0 <= xx < w and 0 <= yy < h:
                    a[yy, xx, 3] = 0
                    if yy - 1 >= 0 and a[yy - 1, xx, 3] > 0:
                        a[yy - 1, xx, :3] *= 0.6
    return a


def ecailles(w, h, col, edge, key, sx=6, sy=4, light=None):
    """Grandes écailles imbriquées (bord du bas arrondi, reflet en haut, ombre portée sur la rangée du dessous)."""
    r = _rng("ecailles", key)
    col, edge = np.asarray(col, float), np.asarray(edge, float)
    light = mix(col, WARM, 0.45) if light is None else np.asarray(light, float)
    a = _rgba(w, h, col)
    yy, xx = np.mgrid[0:h, 0:w]
    for j in range(-1, h // sy + 2):
        off = (sx // 2) if j % 2 else 0
        for i in range(-1, w // sx + 2):
            cx, cy = i * sx + off + sx / 2, j * sy
            d = ((xx + 0.5 - cx) / (sx / 2)) ** 2 + ((yy + 0.5 - cy) / sy) ** 2
            m = (d <= 1.0) & (yy + 0.5 >= cy)
            t = np.clip((yy + 0.5 - cy) / sy, 0, 1)
            shade = (1.08 - 0.3 * t) * (1 + 0.04 * r.uniform(-1, 1))
            a[m, :3] = col * shade[m, None]
            rim = m & (d > 0.62)
            a[rim, :3] = edge
            top = m & (t < 0.3) & (d < 0.55)
            a[top, :3] = mix(a[top, :3], light, 0.5)
    return a


def lamelles(w, h, col, edge, key, n=4, finish="noir", rivets=None, trim=None):
    """Plaque de lamelles horizontales imbriquées (la lame du dessous passe sous celle du dessus), rivets."""
    a = surface(w, h, col, key, finish, 0.6)
    edge = np.asarray(edge, float)
    step = h / n
    for k in range(n):
        y0 = int(round(k * step))
        y1 = int(round((k + 1) * step))
        seg = a[y0:y1]
        seg[..., :3] *= np.linspace(1.16, 0.78, y1 - y0)[:, None, None]
        a[y0, :, :3] = mix(a[y0, :, :3], WARM, 0.35)
        if y1 - 1 < h:
            a[y1 - 1, :, :3] = edge * 0.5
        if trim is not None and y1 - 2 >= y0:
            a[y1 - 2, :, :3] = np.asarray(trim, float)
        if rivets is not None:
            for x in range(2, w - 2, 6):
                rivet(a, x, y0 + 1, rivets)
    return a


def gland(w, h, col, cap, key):
    """Gland (houppe) : tête ronde d'or, franges de fils (alpha entre les fils)."""
    a = np.zeros((h, w, 4))
    col, cap = np.asarray(col, float), np.asarray(cap, float)
    ch = max(2, h // 3)
    for y in range(ch):
        for x in range(w):
            q = abs((x + 0.5) / w - 0.5) * 2
            if q <= math.sqrt(max(0.0, 1 - ((y + 0.5) / ch - 0.6) ** 2)) + 0.15:
                a[y, x, :3] = mix(cap, WARM, 0.4) if y < ch / 2 and x < w / 2 else cap * (0.9 if x < w / 2 else 0.7)
                a[y, x, 3] = 255
    for x in range(w):
        if x % 2 == 0 or w <= 3:
            for y in range(ch, h):
                t = (y - ch) / max(1, h - ch - 1)
                a[y, x, :3] = col * (1.05 - 0.35 * t)
                a[y, x, 3] = 255
    return a
