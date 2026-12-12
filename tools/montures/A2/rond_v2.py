#!/usr/bin/env python3
"""Aides de l'équipe V2 pour le chameau et la tortue (1.50.3) : volumes arrondis et contrôle des silhouettes.

    python3 tools/montures/A2/rond_v2.py <id>... --ref <dossier des cases> --out <dossier> [--strict] [--libre]
                                         [--assets <dossier assets>] [--label <texte>]

Silhouette : la case de référence est détourée (fond sombre rempli depuis les bords), le modèle est rendu sous
l'angle de la case (rendu.view_3q, réglage CAM du module, azimut et hauteur de vue fixes), puis calé en échelle et en
décalage. --strict : même hauteur que la case et pieds sur la même ligne, seul le décalage horizontal est cherché
(fichier silhouette_<id>_strict.png) ; sinon l'échelle varie de ±10 % et le décalage vertical de ±12 px. --libre
cherche aussi l'angle, pour information. --assets lit un autre état du modèle (par exemple l'état d'avant, extrait de
git dans un dossier à part). On écrit silhouette_<id>.png (case avec son contour en rouge ; rendu calé, zones en trop
en vert, zones manquantes en magenta) et l'IoU des deux masques.

Volumes : tranches (masse en ellipse faite de tranches octogonales), troncon (membre conique vertical), tube (cou ou
queue coudé dans le plan y-z, tronçons alignés sur la tangente, sans marche ; courbe lisse et rééchantillonne sa ligne
médiane), coupole (dôme d'anneaux octogonaux
reliés par des plaques inclinées), plaque (plaque inclinée quelconque) et pastille (relief posé sur une facette).
Peintures : « marbre » (écaille marbrée sans quadrillage) et « lisse » (pelage sans strie ni arête sombre, pour un
cou en tronçons), « plaque_hex » (moitié d'écaille hexagonale à liseré clair, posée par plaque_hex() à cheval sur deux
facettes de coupole), ajoutées aux peintres de montlib à l'import ; degrade() mêle deux couleurs.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

W, H = 520, 654


# ======================================================================== silhouettes

def ref_mask(path):
    """Masque de la case : un pixel est « objet » s'il est nettement plus clair ou plus coloré que le fond gris-bleu
    sombre ; le fond est rempli depuis les bords (les trous intérieurs restent pleins)."""
    im = np.array(Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)).astype(int)
    mx, mn = im.max(axis=2), im.min(axis=2)
    # fond et ombre portée : gris froid (bleu >= rouge) ; l'animal : plus clair, ou chaud (rouge > bleu), ou très sombre
    fg = (mx > 68) | ((im[..., 0] - im[..., 2]) > 16) | (mn < 20)
    fg[:4, :] = fg[-4:, :] = False
    fg[:, :4] = fg[:, -4:] = False
    m = Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    big = Image.new("L", (W + 2, H + 2), 0)
    big.paste(m, (1, 1))
    ImageDraw.floodfill(big, (0, 0), 128)
    a = np.array(big)[1:-1, 1:-1]
    return a != 128


def model_mask(mid, az, el, fov=32.0):
    import rendu
    m = rendu.Posed(mid)
    q = m.quads()
    v = rendu.view_3q(q, W, H, az=az, el=el, fov=fov, fill=0.9)
    img = rendu.render(q, m.tex, W, H, alpha=True, **v)
    a = np.array(img)
    return a[..., 3] > 127, Image.fromarray(a[..., :3].astype(np.uint8))


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def place(mask, s, dx, dy, ref_box, src_box):
    """Met le masque (ou l'image) à l'échelle s autour de sa boîte, bas et milieu calés sur ceux de la case, puis décalé."""
    x0, y0, x1, y1 = src_box
    rx0, ry0, rx1, ry1 = ref_box
    w, h = max(1, int(round((x1 - x0) * s))), max(1, int(round((y1 - y0) * s)))
    out_is_mask = isinstance(mask, np.ndarray)
    src = Image.fromarray((mask * 255).astype(np.uint8)) if out_is_mask else mask
    crop = src.crop((x0, y0, x1, y1)).resize((w, h), Image.NEAREST if out_is_mask else Image.LANCZOS)
    cx = (rx0 + rx1) / 2 + dx
    px, py = int(round(cx - w / 2)), int(round(ry1 + dy - h))
    if out_is_mask:
        canvas = Image.new("L", (W, H), 0)
        canvas.paste(crop, (px, py))
        return np.array(canvas) > 127
    canvas = Image.new("RGB", (W, H), (38, 41, 50))
    canvas.paste(crop, (px, py))
    return canvas


def iou(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def fit(mid, refm, cam, free=False, strict=False):
    """Calage : angle de la case (CAM du module : azimut et hauteur de vue fixes), échelle d'abord calée sur la
    hauteur puis ajustée, et décalage. free=True cherche aussi l'angle autour de CAM (±12° et -4..+8°), pour
    information seulement : un angle libre compense en partie de mauvaises proportions. strict=True : même hauteur
    que la case (échelle fixée par la hauteur), pieds sur la même ligne, seul le décalage horizontal est cherché.
    Renvoie (iou, réglages, masque placé, image placée)."""
    rb = bbox(refm)
    best = None
    az0, el0 = cam.get("az", 36), cam.get("el", 9)
    fov = cam.get("fov", 32)
    for daz in ((-12, -8, -4, 0, 4, 8, 12) if free else (0,)):
        for dl in ((-4, 0, 4, 8) if free else (0,)):
            mm, img = model_mask(mid, az0 + daz, el0 + dl, fov)
            sb = bbox(mm)
            s0 = (rb[3] - rb[1]) / (sb[3] - sb[1])
            dss = (1.0,) if strict else (0.9, 0.94, 0.97, 1.0, 1.03, 1.06, 1.1)
            dxs = range(-40, 41, 2) if strict else (-30, -20, -12, -6, 0, 6, 12, 20, 30)
            dys = (0,) if strict else (-12, -6, 0, 6, 12)
            for ds in dss:
                for dx in dxs:
                    for dy in dys:
                        pm = place(mm, s0 * ds, dx, dy, rb, sb)
                        v = iou(pm, refm)
                        if best is None or v > best[0]:
                            best = (v, dict(az=az0 + daz, el=el0 + dl, s=s0 * ds, dx=dx, dy=dy), mm, img, sb)
    v, p, mm, img, sb = best
    return v, p, place(mm, p["s"], p["dx"], p["dy"], rb, sb), place(img, p["s"], p["dx"], p["dy"], rb, sb)


def contour(mask):
    e = np.zeros_like(mask)
    e[1:-1, 1:-1] = mask[1:-1, 1:-1] & ~(mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:])
    return e


def silhouette(mid, ref_dir, out_dir, label="", free=False, strict=False):
    import rendu
    sys.path.insert(0, HERE)
    cam = dict(getattr(__import__(mid), "CAM", {}))
    path = os.path.join(ref_dir, rendu.REF_FILES[mid])
    refm = ref_mask(path)
    v, p, pm, pimg = fit(mid, refm, cam, free, strict)
    ref_img = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.array(pimg).astype(float)
    over = pm & ~refm
    miss = refm & ~pm
    a[over] = a[over] * 0.45 + np.array([40, 200, 60]) * 0.55
    a[miss] = np.array([150, 40, 150])
    ed = contour(refm)
    ed = ed | np.roll(ed, 1, 0) | np.roll(ed, 1, 1)
    a[ed] = (235, 30, 30)
    left = np.array(ref_img).astype(float)
    left[ed] = (235, 30, 30)
    sheet = Image.new("RGB", (W * 2, H), (38, 41, 50))
    sheet.paste(Image.fromarray(left.astype(np.uint8)), (0, 0))
    sheet.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (W, 0))
    d = ImageDraw.Draw(sheet)
    f = rendu.font(15)
    d.text((10, 8), "Référence (contour en rouge)", fill=(240, 228, 200), font=f)
    d.text((W + 10, 8), "Rendu calé : vert = en trop, magenta = manquant", fill=(240, 228, 200), font=f)
    d.text((W + 10, H - 26), "%s IoU = %.3f  (az %d, el %d%s) %s" % (mid, v, p["az"], p["el"], ", calage strict" if strict else "",
                                                                    label), fill=(240, 228, 200), font=f)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "silhouette_%s%s.png" % (mid, "_strict" if strict else ""))
    sheet.save(out)
    return v, p, out


# ======================================================================== volumes arrondis

def tranches(m, bone, name, axis, a0, a1, cu, cv, hu, hv, mat, n=6, p=2.0, plancher=0.5, c=0.3, dv=None, **kw):
    """Masse en ellipse le long de axis (« z » : section (u, v) = (x, y) ; « x » : (z, y) ; « y » : (x, z)) : n
    tranches à section octogonale (rbox) dont les demi-largeurs suivent (1 - |t|^p)^(1/p), sans descendre sous
    plancher ; dv(t) décale le centre v de chaque tranche (ligne du dos ou du ventre). c : biseau en fraction du
    plus petit côté de la tranche."""
    L = (a1 - a0) / n
    for i in range(n):
        t = -1.0 + (2 * i + 1) / n
        f = max(plancher, (1.0 - abs(t) ** p) ** (1.0 / p))
        u, v = hu * f, hv * f
        vv = cv + (dv(t) if dv else 0.0)
        lo, hi = a0 + i * L, a0 + (i + 1) * L
        if axis == "z":
            frm, to = (cu - u, vv - v, lo), (cu + u, vv + v, hi)
        elif axis == "x":
            frm, to = (lo, vv - v, cu - u), (hi, vv + v, cu + u)
        else:
            frm, to = (cu - u, lo, vv - v), (cu + u, hi, vv + v)
        m.rbox(bone, "%s_%d" % (name, i), frm, to, mat, c=c * 2 * min(u, v), axis=axis, **kw)


def troncon(m, bone, name, y0, y1, x, z, r0, r1, mat, n=2, c=0.32, **kw):
    """Membre en tronçon conique vertical : n étages à section octogonale, demi-largeurs (rx, rz) de r0 (en bas) à r1
    (en haut)."""
    r0, r1 = np.asarray(r0, float), np.asarray(r1, float)
    h = (y1 - y0) / n
    for i in range(n):
        t = (i + 0.5) / n
        rx, rz = r0 + (r1 - r0) * t
        m.rbox(bone, "%s_%d" % (name, i), (x - rx, y0 + i * h, z - rz), (x + rx, y0 + (i + 1) * h, z + rz), mat,
               c=c * 2 * min(rx, rz), axis="y", **kw)


def tube(m, bone, name, pts, secs, mat, x=0.0, c=0.28, ext=0.3, mats=None, ext_debut=None, **kw):
    """Cou ou queue en tube coudé dans le plan (y, z) : pts = points (y, z) de la ligne médiane, secs = sections
    (largeur en x, épaisseur) en chaque point. Un tronçon octogonal (rbox, axe y) par intervalle, tourné sur la
    tangente et allongé de ext x épaisseur à chaque bout pour fermer le coude : les tronçons se suivent sans marche.
    ext_debut : allongement (x épaisseur) du tout premier bout, s'il diffère (0 : le tube s'arrête net sur pts[0])."""
    for i in range(len(pts) - 1):
        (y0, z0), (y1, z1) = pts[i], pts[i + 1]
        dy, dz = y1 - y0, z1 - z0
        L = math.hypot(dy, dz)
        a = math.degrees(math.asin(dz / L)) * (1 if dy >= 0 else -1)
        w = (secs[i][0] + secs[i + 1][0]) / 2
        dp = (secs[i][1] + secs[i + 1][1]) / 2
        e1 = ext * dp
        e0 = (ext_debut if (i == 0 and ext_debut is not None) else ext) * dp
        uy, uz = dy / L, dz / L
        cy = (y0 - uy * e0 + y1 + uy * e1) / 2
        cz = (z0 - uz * e0 + z1 + uz * e1) / 2
        Lt = L + e0 + e1
        m.rbox(bone, "%s_%d" % (name, i), (x - w / 2, cy - Lt / 2, cz - dp / 2), (x + w / 2, cy + Lt / 2, cz + dp / 2),
               mats[i] if mats else mat, c=c * min(w, dp), axis="y", rot=(a, 0, 0), origin=(x, cy, cz), ends=False, **kw)

def courbe(pts, secs, n):
    """Ligne médiane lissée (Catmull-Rom passant par pts) rééchantillonnée en n intervalles, sections interpolées :
    plus de tronçons, plus courts et moins tournés l'un par rapport à l'autre (contour sans marche)."""
    P = [np.asarray(p, float) for p in pts]
    S = [np.asarray(q, float) for q in secs]
    ext = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out_p, out_s = [], []
    for k in range(n + 1):
        u = k * (len(P) - 1) / n
        i = min(int(u), len(P) - 2)
        t = u - i
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
        out_p.append((round(float(q[0]), 3), round(float(q[1]), 3)))
        sv = S[i] + (S[i + 1] - S[i]) * t
        out_s.append((round(float(sv[0]), 3), round(float(sv[1]), 3)))
    return out_p, out_s

def _octo(y, hx, zf, zb, ch, x=0.0):
    """Sommets (x, y, z) d'un octogone horizontal (plan de la carapace), dans l'ordre, en partant du flanc +x."""
    return [np.array(v, float) for v in ((x + hx, y, zf + ch), (x + hx, y, zb - ch), (x + hx - ch, y, zb), (x - hx + ch, y, zb),
                                         (x - hx, y, zb - ch), (x - hx, y, zf + ch), (x - hx + ch, y, zf), (x + hx - ch, y, zf))]


def plaque(m, bone, name, c, ex, ey, t, w, h, mat, d=0.0, **kw):
    """Plaque inclinée : centre c (sur la face extérieure), axes ex (largeur) et ey (hauteur) unitaires et orthogonaux ;
    épaisseur t vers l'intérieur (la face extérieure reste sur le plan), décalée de d vers l'extérieur."""
    import montlib
    ez = np.cross(ex, ey)
    cc = np.asarray(c, float) + ez * (d - t / 2)
    Rm = np.stack([ex, ey, ez], axis=1)
    half = np.array([w / 2, h / 2, t / 2])
    return m.box(bone, name, cc - half, cc + half, mat, rot=montlib.euler_bb(Rm), origin=cc, **kw)


def paint_marbre(w, h, face, rng, c):
    """1.50.3 (V2, passe 4) : écaille marbrée sans quadrillage (dôme et bord de la tortue) : aplat bruité, grandes
    taches de plusieurs tons mêlés (c["spots"], contraste c["mix"]), quelques joints sombres courts et épars
    (c["joints"] : environ un par 64 px², c["joint_k"] : assombrissement), ombrage très doux. Pas de rangée sombre au bas
    de chaque face ni de dégradé marqué : les étages d'une coupole se suivent sans gradins."""
    import montlib
    a = montlib.spots(montlib.base(w, h, c["base"], rng, c.get("noise", 3.0)), c, rng)
    n = int(round(c.get("joints", 0.0) * w * h / 64.0))
    k = c.get("joint_k", 0.84)
    for _ in range(n):
        if h >= 3 and rng.random() < 0.6:
            x, y0 = int(rng.integers(0, w)), int(rng.integers(0, h))
            a[y0:y0 + int(rng.integers(2, max(3, h // 2 + 2))), x] *= k
        else:
            y, x0 = int(rng.integers(0, h)), int(rng.integers(0, w))
            a[y, x0:x0 + int(rng.integers(2, max(3, w // 3 + 2)))] *= k
    return montlib.bevel(montlib.zone(a, face, 1.03, 0.95, 1.04, 0.78), face, 1.03, 0.97, 0.98)


def paint_lisse(w, h, face, rng, c):
    """1.50.3 (V2, passe 4) : pelage lisse pour un cou en tronçons (chameau) : aplat peu bruité, taches douces, sans
    dégradé de haut en bas ni arête sombre (pas de biseau) : deux tronçons voisins se raccordent sans strie. Seuls le
    dessus (à peine éclairé) et le dessous (un peu plus sombre) changent de ton : les bouts des tronçons qui dépassent
    aux coudes ne font pas de liseré."""
    import montlib
    a = montlib.spots(montlib.base(w, h, c["base"], rng, c.get("noise", 1.4)), c, rng)
    if face == "up":
        a *= 1.02
    elif face == "down":
        a *= 0.9
    return a


def paint_plaque_hex(w, h, face, rng, c):
    """1.50.3 (V2, passe 4b) : moitié de grande écaille hexagonale en relief (dôme de la tortue) : intérieur marbré
    (c["base"], c["spots"], c["mix"]), liseré clair (c["bord"]) sur les bords biais et le bout, hors de l'hexagone la
    couleur du dôme (c["fond"]) : la plaque rectangulaire se lit comme un hexagone. c["bout"] = "bas" : la moitié du bas
    (l'hexagone se resserre vers le bas, bord du haut ouvert sur l'autre moitié), "haut" : la moitié du haut."""
    import montlib
    if face != "south" or w < 4 or h < 3:
        return montlib.base(w, h, c["bord"], rng, 1.5) * 0.92
    a = montlib.spots(montlib.base(w, h, c["base"], rng, c.get("noise", 3.0)), c, rng)
    bord, fond = montlib._c(c["bord"]), montlib._c(c["fond"])
    s = c.get("biais", 0.55) * h
    for y in range(h):
        t = (y + 0.5) / h if c["bout"] == "bas" else 1.0 - (y + 0.5) / h
        cut = s * t
        for x in range(w):
            d = min(x + 0.5 - cut, w - 0.5 - x - cut)
            if d < 0:
                a[y, x] = fond + rng.normal(0, 2.0, 3)
            elif d < 1.0 or t * h > h - 1.0:
                a[y, x] = bord + rng.normal(0, 2.0, 3)
    return montlib.zone(a, face, 1.03, 0.96, 1.04, 0.8)


def plaque_hex(m, bone, name, fa, fb, a, w, mats, d=0.18, t=0.5, frac=(0.8, 0.8)):
    """Grande écaille hexagonale en léger relief, à cheval sur deux facettes voisines d'une coupole (fa en bas, fb en
    haut, même rang j) : une plaque sur chacune, jointes sur l'arête qui les sépare. a : décalage (px) le long de la
    largeur des facettes, w : largeur ; frac : part de la hauteur de chaque facette couverte ; mats = (bas, haut),
    matériaux « plaque_hex » (bout « bas » et « haut »)."""
    out = []
    for f, sgn, fr, mt, nm in ((fa, 1, frac[0], mats[0], "_bas"), (fb, -1, frac[1], mats[1], "_haut")):
        c, ex, ey, n, fw, fh = f
        hh = fh * fr + 0.1
        cc = c + ex * a + ey * sgn * (fh / 2 - hh / 2 + 0.1)
        out.append(plaque(m, bone, name + nm, cc, ex, ey, t, w, hh, mt, d=d, dens=2.0))
    return out


def degrade(c0, c1, t):
    """Couleur hexadécimale entre c0 (t = 0) et c1 (t = 1)."""
    a = [int(c0[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(c1[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join("%02x" % int(round(x + (y - x) * t)) for x, y in zip(a, b))


def _peintres():
    """Ajoute les peintres « marbre », « lisse » et « plaque_hex » à ceux de montlib (sans modifier montlib.py)."""
    import montlib
    montlib.PAINTERS.setdefault("marbre", paint_marbre)
    montlib.PAINTERS.setdefault("lisse", paint_lisse)
    montlib.PAINTERS.setdefault("plaque_hex", paint_plaque_hex)


_peintres()


def coupole(m, bone, name, rings, mats, t=1.0, ext=0.35, core=True, cap=True):
    """Dôme en coupole : rings = anneaux octogonaux (y, demi-largeur x, avant z, arrière z, coin coupé) du bas vers le
    haut. Entre deux anneaux, huit plaques inclinées dont la face extérieure passe par l'arête du bas et celle du haut
    (biseaux de plus en plus couchés si les anneaux rentrent de plus en plus vite) : le profil devient un arc continu.
    mats[k] : matériau de l'étage k (ou fonction (k, j) -> matériau, j = face de 0 à 7). Un cœur en croix par étage
    bouche les coins ; cap : couvercle octogonal sur le dernier anneau. Renvoie les facettes (centre, ex, ey, n, w, h)."""
    facettes = []
    for k in range(len(rings) - 1):
        lo, hi = _octo(*rings[k]), _octo(*rings[k + 1])
        cen = np.array([0.0, rings[k][0], (rings[k][2] + rings[k][3]) / 2])
        for j in range(8):
            p0, p1, q0, q1 = lo[j], lo[(j + 1) % 8], hi[j], hi[(j + 1) % 8]
            e = p1 - p0
            lb, lt = np.linalg.norm(p1 - p0), np.linalg.norm(q1 - q0)
            e = e / lb
            m0, m1 = (p0 + p1) / 2, (q0 + q1) / 2
            sv = m1 - m0
            sv = sv - (sv @ e) * e
            hgt = np.linalg.norm(sv)
            ey = sv / hgt
            n = np.cross(e, ey)
            if n @ (m0 - cen) < 0:
                e, n = -e, -n
            mat = mats(k, j) if callable(mats) else mats[k]
            w = (lb + lt) / 2 + ext
            c = (m0 + m1) / 2
            plaque(m, bone, "%s%d_%d" % (name, k, j), c, e, ey, t, w, hgt + 0.12, mat)
            facettes.append((c, e, ey, n, w, hgt))
        if core:
            y0, y1 = rings[k][0], rings[k + 1][0]
            _, hx, zf, zb, ch = rings[k + 1]
            mat = mats(k, 8) if callable(mats) else mats[k]
            m.box(bone, "%s%d_coeur_a" % (name, k), (-hx + 0.3, y0, zf + ch), (hx - 0.3, y1 - 0.05, zb - ch), mat)
            m.box(bone, "%s%d_coeur_b" % (name, k), (-hx + ch, y0, zf + 0.3), (hx - ch, y1 - 0.05, zb - 0.3), mat)
    if cap:
        y, hx, zf, zb, ch = rings[-1]
        mat = mats(len(rings) - 1, 0) if callable(mats) else mats[-1]
        m.rbox(bone, name + "_dessus", (-hx, y - t, zf), (hx, y, zb), mat, c=ch, axis="y")
    return facettes


def pastille(m, bone, name, fac, u, v, w, h, mat, d=0.12, t=0.3):
    """Pastille (mousse, écaille en relief) posée sur une facette de coupole, en (u, v) dans [-0,5 ; 0,5]."""
    c, ex, ey, n, fw, fh = fac
    return plaque(m, bone, name, c + ex * u * fw + ey * v * fh, ex, ey, t, w, h, mat, d=d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--libre", action="store_true", help="cherche aussi l'angle de vue (pour information)")
    ap.add_argument("--strict", action="store_true", help="même hauteur que la case et pieds alignés")
    ap.add_argument("--assets", help="autre dossier assets (par exemple l'état d'avant, extrait de git)")
    a = ap.parse_args()
    if a.assets:
        import rendu
        rendu.ASSETS = a.assets
    for mid in a.ids:
        v, p, out = silhouette(mid, a.ref, a.out, a.label, a.libre, a.strict)
        print("%s : IoU %.3f  az %s el %s échelle %.3f dx %s dy %s -> %s" % (mid, v, p["az"], p["el"], p["s"], p["dx"], p["dy"], out))


if __name__ == "__main__":
    main()
