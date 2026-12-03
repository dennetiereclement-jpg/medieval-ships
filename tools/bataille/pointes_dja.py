"""POINTES 1.40.1 des groupes D, J et A (« Champ de bataille ») : peintres et pieces communs.

Une meme pointe pour un meme objet de la planche : les trois bibliotheques (batlib_d, batlib_j, batlib_a) peignent
ces materiaux avec les MEMES peintres (palette propre, independante du groupe) et posent les memes pieces :

  * fer de fleche  : deux PLANS croises a 90 degres (cut_arrowhead, 7 x 12 px decoupe en alpha : feuille effilee,
    nervure centrale claire, fil clair a gauche, trois tons d'acier, liseré sombre), douille de fer 3D ;
  * fer de lance   : deux PLANS croises (cut_spearhead, 11 x 24 px : feuille de laurier, nervure, deux fils, liseré
    sombre), douille OCTOGONALE 3D (deux boites, la seconde tournee de 45 degres autour de l'axe), collet, ligature de
    corde sur la hampe ;
  * empennage      : deux PLANS croises (cut_feather blanc a bande rouge / cut_feather_r rouge a bande creme,
    12 x 18 px : deux plumes en miroir de part et d'autre du tuyau, coupe en bouclier, deux ENCOCHES, barbes en biais,
    bord ombre), encoche de corne (nock) 3D au bout de la hampe ;
  * lame d'epee    : arete centrale (blade_spine) et deux demi-lames (blade_facet, fil blade_fil) INCLINEES en V de
    part et d'autre de l'arete et rabattues vers l'axe : les fils convergent vers la pointe (lame effilee, aucune
    marche), les faces des demi-lames ne sont jamais paralleles a celles de l'arete (aucune face coplanaire).

Les pieces prennent la bibliotheque du groupe en parametre (L) : L.basis, L.Frame, L._rz, L._ry, L._rx, L._wminy et
les methodes m.box / m.sprite de son Model.
"""
import math
import random

import numpy as np


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    return tuple(int(round(a[k] + (b[k] - a[k]) * t)) for k in range(3))


# acier clair et brillant (reflets argentes de la reference), liseré sombre
STEEL = {k: _rgb(v) for k, v in dict(o="30333a", d="5e6571", m="98a0ac", l="c8cdd5", e="f3f5f8", r="e4e8ee").items()}
FEATHER_W = {k: _rgb(v) for k, v in dict(w="f2eee4", c="d8cfbb", s="aa9d84", o="7c705a", q="cbbfa4").items()}
FEATHER_R = {k: _rgb(v) for k, v in dict(w="c8382a", c="a42a20", s="7a1b14", o="4e100c", q="d8cbb0").items()}
BAND_R = (_rgb("b42a22"), _rgb("861c16"))
BAND_W = (_rgb("ece4d2"), _rgb("c6b99e"))
HORN = {k: _rgb(v) for k, v in dict(d="4a3424", m="6a4c34", l="8a6a4a", s="140e0a").items()}


# ---------------------------------------------------------------- peintres (Painter des bibliotheques : put, clear,
# clear_all, jit, rng, w, h)
def _blade_sprite(p, profile, neck_rows):
    """Fer decoupe en alpha : profile(j) = demi-largeur (px) de la rangee j (j = 0 : pointe, en haut). Eclairage de
    pixel art : fil tres clair sur le bord gauche (et le haut de la pointe), liseré sombre sur le bord droit et les
    bords du bas, nervure centrale claire, pan gauche clair, pan droit moyen puis sombre ; collet (bas) plus sombre."""
    w, h = p.w, p.h
    S = STEEL
    p.clear_all(S["d"])
    cx = (w - 1) / 2.0
    hw = [profile(j) for j in range(h)]

    def inside(i, j):
        return 0 <= j < h and abs(i - cx) <= hw[j] + 1e-6

    for j in range(h):
        neck = j >= h - neck_rows
        for i in range(w):
            if not inside(i, j):
                continue
            d = i - cx
            lft, rgt = inside(i - 1, j), inside(i + 1, j)
            dn = inside(i, j + 1)
            if abs(d) < 0.5:
                c = S["r"] if not neck else S["m"]           # nervure (et extreme pointe)
                if not dn:
                    c = S["o"]
            elif d < 0:
                if not lft:
                    c = S["e"] if dn else S["d"]             # fil gauche (ombre sous un epaulement)
                elif not dn:
                    c = S["o"]
                else:
                    c = S["l"]
            else:
                if not rgt or not dn:
                    c = S["o"]                               # liseré sombre a droite et en bas
                elif not inside(i + 2, j):
                    c = S["l"]                               # fil droit
                elif d > hw[j] - 2.5 and hw[j] > 3:
                    c = S["d"]
                else:
                    c = S["m"]
            if neck and c not in (S["o"],):
                c = _mix(c, S["d"], 0.5)
            p.put(i, j, c)


def p_cut_arrowhead(p):
    """Fer de fleche 7 x 12 (haut = pointe) : feuille effilee, plus large aux deux tiers, collet de 3 px."""
    prof = [0, 0.6, 1, 1, 1.5, 2, 2.5, 3, 3, 2, 1, 1]
    _blade_sprite(p, lambda j: prof[min(len(prof) - 1, j * len(prof) // p.h)], 2)


def p_cut_spearhead(p):
    """Fer de lance 11 x 24 (haut = pointe) : feuille de laurier (la plus large a 60 %), collet de 3 px."""
    h = p.h
    half = (p.w - 1) / 2.0

    def prof(j):
        t = j / (h - 1.0)
        if t >= 0.84:
            return 1.0
        if t <= 0.6:
            return max(0.0, half * (t / 0.6) ** 0.8 - 0.15)
        u = (t - 0.6) / 0.24
        return 1.0 + (half - 1.0) * (1.0 - u ** 1.5)
    _blade_sprite(p, prof, 4)


def p_cut_feather(red=False):
    """Empennage (12 x 18, haut = cote de l'encoche) : deux plumes en miroir de part et d'autre du tuyau (colonnes
    centrales), coupe en bouclier (bord arriere en biais, pleine hauteur au premier tiers, effilee en courbe vers
    l'avant), deux encoches dans le bord, barbes en biais discretes, bande de l'autre couleur, bord avant ombre."""
    F = FEATHER_R if red else FEATHER_W
    band = BAND_W if red else BAND_R

    def paint(p):
        w, h = p.w, p.h
        p.clear_all(F["o"])
        half = w // 2
        ext = []
        for j in range(h):
            t = j / (h - 1.0)
            if j == 0 or j == h - 1:
                e = 0
            elif j <= 2:
                e = half - 3 + j
            elif t < 0.42:
                e = half
            else:
                u = (t - 0.42) / 0.58
                e = max(1, int(round(half * (1.0 - u ** 0.8 * 0.85))))
            ext.append(e)
        notch = {int(h * 0.34): 1, int(h * 0.64): 1}
        jb = int(h * 0.5)
        for j in range(h):
            e = ext[j] - notch.get(j, 0)
            for d in range(e):
                c = F["w"]
                if 1 < d < e - 1 and (j + d) % 5 == 0 and d % 2 == 0:
                    c = _mix(F["w"], F["c"], 0.6)            # barbes en biais (discretes)
                if d == 0:
                    c = F["q"]                                 # tuyau
                elif d == e - 1:
                    c = F["w"] if t_of(j, h) < 0.45 else F["s"]
                if jb <= j <= jb + 1 and 0 < d:
                    c = band[0] if d < e - 1 else band[1]
                if j == h - 2 and d > 0:
                    c = F["s"]
                for i in (half + d, half - 1 - d):
                    p.put(i, j, c)
    return paint


def t_of(j, h):
    return j / (h - 1.0)


def p_nock(p):
    """Encoche de corne (image 4 x 4) : fente noire au milieu du haut, corne sombre, reflet a gauche."""
    w, h = p.w, p.h
    for j in range(h):
        for i in range(w):
            c = HORN["m"] if i == 0 else HORN["d"]
            if j < max(1, h // 2) and 0 < i < w - 1:
                c = HORN["s"]
            if j == h - 1:
                c = HORN["l"] if i < w - 1 else HORN["m"]
            p.put(i, j, c)


def p_blade_facet(p):
    """Demi-lame (image 8 x 32, colonne 0 = FIL exterieur) : fil tres clair, pan clair martele, ombre vers l'arete,
    rares rayures et une piqure de rouille vers le bas."""
    w, h = p.w, p.h
    S = STEEL
    rng = random.Random(1401)
    for j in range(h):
        for i in range(w):
            if i == 0:
                c = S["e"]
            elif i == 1:
                c = S["l"]
            else:
                c = _mix(S["l"], S["m"], (i - 1) / (w - 1.5))
            if (j * 5 + i * 3) % 17 == 0 and i > 1:
                c = _mix(c, S["e"], 0.5)
            p.put(i, j, p.jit(c, 3))
    for _ in range(3):
        p.put(rng.randrange(2, w), rng.randrange(h), S["d"])
    p.put(rng.randrange(2, w), rng.randrange(h * 2 // 3, h), _rgb("7a4626"))


def p_blade_spine(p):
    """Arete centrale de la lame (image 4 x 32) : nervure tres claire entre deux tons d'acier."""
    S = STEEL
    cols = (S["m"], S["e"], S["r"], S["d"])
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(cols[min(i, 3)] if p.w == 4 else (S["r"] if i == p.w // 2 else S["m"]), 2))


def p_blade_fil(p):
    """Tranchant (image 2 x 16) : fil clair."""
    for j in range(p.h):
        for i in range(p.w):
            p.put(i, j, p.jit(STEEL["e"] if (i + j) % 4 else STEEL["l"], 2))


# (nom: largeur, hauteur, peintre) ajoutes A LA FIN des MATERIALS de chaque groupe (disposition des autres inchangee)
MATERIALS = {
    "cut_arrowhead": (7, 12, p_cut_arrowhead), "cut_spearhead": (11, 24, p_cut_spearhead),
    "cut_feather": (12, 18, p_cut_feather(False)), "cut_feather_r": (12, 18, p_cut_feather(True)),
    "nock": (4, 4, p_nock), "blade_facet": (8, 32, p_blade_facet), "blade_spine": (4, 32, p_blade_spine),
    "blade_fil": (2, 16, p_blade_fil),
}
FEATHER_OF = {"cut_fletch": "cut_feather", "cut_fletch_r": "cut_feather_r", "cut_feather": "cut_feather",
              "cut_feather_r": "cut_feather_r"}


# ---------------------------------------------------------------- pieces (repere fr : axe de la hampe = ax, "x" ou "y")
def axis_point(origin, ax, t):
    q = [float(v) for v in origin]
    q[0 if ax == "x" else 1] += t
    return q


def cross_R(L, ax, phi):
    """Repere d'un plan dont la verticale de l'image (haut) suit +ax et dont la largeur fait l'angle phi autour."""
    a = math.radians(phi)
    if ax == "y":
        return L.basis((math.cos(a), 0, -math.sin(a)), (0, 1, 0))
    return L.basis((0, math.cos(a), math.sin(a)), (1, 0, 0))


def cross_planes(L, m, bone, name, fr, origin, ax, tc, w, h, mat, phi0=45.0):
    """Deux PLANS croises a 90 degres centres sur l'axe en tc (haut de l'image vers +ax)."""
    out = []
    for k, phi in enumerate((phi0, phi0 + 90.0)):
        R = cross_R(L, ax, phi)
        out.append(m.sprite(bone, "%s_%d" % (name, k), axis_point(origin, ax, tc), w, h, R, mat, frame=fr,
                            flip=bool(k)))
    return out


def axis_box(m, bone, name, fr, origin, ax, t0, t1, hw, mat, phi=0.0, L=None):
    """Boite de section 2 hw x 2 hw centree sur l'axe, de t0 a t1 (tournee de phi autour de l'axe si phi)."""
    f = fr
    if phi:
        c = axis_point(origin, ax, (t0 + t1) / 2)
        f = L.Frame(c, L._rx(phi) if ax == "x" else L._ry(phi), fr)
    ox, oy, oz = origin
    if ax == "y":
        return m.box(bone, name, ox - hw, oy + t0, oz - hw, ox + hw, oy + t1, oz + hw, mat, frame=f)
    return m.box(bone, name, ox + t0, oy - hw, oz - hw, ox + t1, oy + hw, oz + hw, mat, frame=f)


def fletching(L, m, bone, name, fr, origin, ax, t_end, s, fs=1.0, mat="cut_feather", nock=True):
    """Empennage au bout t_end de la hampe (demi-section s) : encoche de corne 3D (qui depasse le bout) et deux plans
    de plumes croises juste en dessous. Rend les boites."""
    out = []
    if nock:          # encoche plus fine que la hampe (le bout de la hampe reste visible autour, dessous cache)
        hn = max(s * 0.72, 1.0 / 64 + 1e-4)
        out.append(axis_box(m, bone, name + "_encoche", fr, origin, ax, t_end, t_end + 0.032 * max(1.0, fs * 0.8),
                            hn, {"all": "nock", "-y" if ax == "y" else "-x": None}))
    wf, hf = 0.11 * fs + 2 * s, 0.2 * fs
    out += cross_planes(L, m, bone, name + "_plume", fr, origin, ax, t_end - 0.012 - hf / 2, wf, hf,
                        FEATHER_OF.get(mat, mat))
    return out


def arrowhead(L, m, bone, name, fr, origin, ax, t_end, s, head=0.18, shaft=None):
    """Fer de fleche au bout t_end de la hampe (demi-section s) : douille de fer 3D a peine plus epaisse que la hampe
    (la hampe shaft, boite de l'axe, est raccourcie jusqu'au pied de la douille : aucune face parallele proche) et
    deux plans croises du fer."""
    k = 0 if ax == "x" else 1
    if shaft is not None:
        shaft.hi[k] = min(shaft.hi[k], origin[k] + t_end - 0.05)
        shaft.faces["+" + ax] = None
    out = [axis_box(m, bone, name + "_douille", fr, origin, ax, t_end - 0.05, t_end + 0.012, s + 0.009,
                    {"all": "iron"})]
    out += cross_planes(L, m, bone, name + "_fer", fr, origin, ax, t_end - 0.012 + head / 2, head * 0.6, head,
                        "cut_arrowhead")
    return out


def spearhead(L, m, bone, name, fr, origin, ax, t_end, w, tip, collar=None):
    """Fer de lance au bout t_end de la hampe (section w) : douille OCTOGONALE (deux boites, la seconde a 45 degres),
    collet (liseré, materiau collar) au pied de la douille, deux plans croises en feuille de laurier (longueur
    1.25 tip, largeur 0.58 tip). La ligature de corde sous la douille est posee par l'appelant."""
    hs = w / 2 + 0.02          # douille carree + seconde boite tournee de 45 degres (aretes abattues : huit pans)
    out = [axis_box(m, bone, name + "_douille", fr, origin, ax, t_end - 0.1, t_end + 0.06, hs, {"all": "iron"}),
           axis_box(m, bone, name + "_douille_pans", fr, origin, ax, t_end - 0.05, t_end + 0.035, hs * 0.85,
                    {"all": "iron"}, phi=45.0, L=L)]
    if collar:        # collar = materiau du collet (liseré au pied de la douille), ou rien
        out.append(axis_box(m, bone, name + "_collet", fr, origin, ax, t_end - 0.125, t_end - 0.08, hs + 0.02,
                            {"all": collar}))
    Lb, Wb = tip * 1.25, tip * 0.58
    out += cross_planes(L, m, bone, name + "_fer", fr, origin, ax, t_end + 0.03 + Lb / 2, Wb, Lb, "cut_spearhead")
    return out


def lift_rigid(L, boxes, floor=0.004):
    """Remonte rigidement un objet (ses boites et tous leurs reperes, parents compris) pour que son point le plus bas
    soit a floor. Rend la hauteur ajoutee."""
    low = min(L._wminy(b) for b in boxes)
    d = floor - low
    if d <= 0:
        return 0.0
    frames = set()
    for b in boxes:
        b.lo = b.lo + np.array([0.0, d, 0.0])
        b.hi = b.hi + np.array([0.0, d, 0.0])
        f = b.frame
        while f is not None:
            frames.add(f)
            f = f.parent
    for f in frames:
        f.pivot = f.pivot + np.array([0.0, d, 0.0])
    return d


def tapered_blade(L, m, bone, name, fr, base, y0, y1, W, Th, ground_ratio=0.55, beta=9.0, sw=None, th=0.032):
    """Lame effilee d'une epee plantee (repere fr, axe +y passant par base) de y0 (pointe, dans le sol) a y1 (sous
    la garde) : arete centrale (2 sw x Th, faces blade_spine) et deux demi-lames d'epaisseur th INCLINEES de beta
    autour de l'axe (section en losange : arete devant, fils en retrait) et RABATTUES vers l'axe autour du haut de la
    lame : chaque fil passe de W/2 sous la garde a ground_ratio * W/2 au ras du sol (y = base) puis continue vers la
    pointe enfouie. Rend les trois boites."""
    bx, by, bz = base
    sw = sw if sw is not None else max(0.02, W * 0.19)
    ov = 0.006
    out = [m.box(bone, name + "_arete", bx - sw, y0, bz - Th / 2, bx + sw, y1, bz + Th / 2,
                 {"all": "blade_spine", "+y": None, "-y": None}, frame=fr)]
    alpha = math.degrees(math.atan2(W / 2 * (1.0 - ground_ratio), max(0.05, y1 - by)))
    for s in (-1, 1):
        R = L._rz(-s * alpha) @ L._ry(s * beta)
        f = L.Frame((bx, y1, bz), R, fr)
        xa, xb = sorted((bx + s * (sw - ov), bx + s * W / 2))
        b = m.box(bone, "%s_pan_%d" % (name, s > 0), xa, y0 - 0.01, bz - th / 2, xb, y1, bz + th / 2,
                  {"+z": "blade_facet", "-z": "blade_facet", "+x": "blade_fil" if s > 0 else None,
                   "-x": "blade_fil" if s < 0 else None, "+y": None, "-y": None}, frame=f, flip=s > 0)
        out.append(b)
    return out
