#!/usr/bin/env python3
"""Aides de l'équipe V1 pour l'ours et le loup (1.50.3) : masses en ellipse, tronçons coniques, silhouette contre la photo.

Volumes (pixels Blockbench, avant vers −Z, gauche vers −X) :
  - masse : bloc en ellipse ; section en polygone inscrit dans l'ellipse (8 ou 12 côtés : cubes étagés dont les coins
    sont sur l'ellipse, plaques tournées sur les cordes), bouts en dôme (tranches plus petites) ;
  - prisme : une tranche seule (même section), orientée par une rotation ;
  - troncon : membre conique incliné, en tranches octogonales de rayon décroissant.

Silhouette (méthode obligatoire de la 1.50.3) :
    python3 tools/montures/A1/rond_v1.py <id|chemin.bbmodel> --ref photo.png [--out dossier] [--avant 0.66]
  isole l'animal sur la photo (fond sombre bleuté modélisé par une quadratique, seuils de clarté et de teinte, plus
  grande composante, trous bouchés), rend le modèle sous l'angle des planches (vue « ref » de rendu.py), cale la longueur
  et le sol sur ceux de la photo, calcule l'IoU des deux masques et écrit silhouette_<id>.png (photo avec les deux
  contours, modèle avec le contour de la photo en rouge, carte des écarts).
"""
import argparse
import math
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from montlib import euler_zyx, rot_bb  # noqa: E402
import montlib  # noqa: E402


def p_uni(w, h, face, rng, o):
    """Peintre « uni » (pièces en blocs nets) : un ton de palette par face, grain à peine visible (± 1,5 %), dégradé
    vertical des flancs compensé (la face reste d'un ton), lisière d'un pixel plus sombre en bas des flancs : deux tons
    par face au plus. Le dessous garde l'assombrissement commun de build_texture."""
    c = montlib.pal(o.get("pal", "noir"))[o.get("tone", 2)]
    img = c[None, None, :] * (0.985 + 0.03 * rng.random((h, w)))[..., None]
    if face in ("north", "south", "east", "west") and h > 1:
        img = img / np.linspace(1.05, 0.85, h)[:, None, None]
        if h >= 4 and o.get("lisiere", True):
            img[-1] *= 0.88
    return np.concatenate([img, np.full((h, w, 1), 255.0)], axis=2)


montlib.PAINTERS.setdefault("uni", p_uni)   # ajout au registre (montlib inchangé)


def _lisse(rng, w, h, cell):
    """Bruit doux (grille de cell texels, interpolation en S) : grandes taches sans contour franc."""
    lw, lh = max(2, -(-w // cell) + 1), max(2, -(-h // cell) + 1)
    n = rng.random((lh, lw))
    xs = np.linspace(0, lw - 1, w) if w > 1 else np.zeros(1)
    ys = np.linspace(0, lh - 1, h) if h > 1 else np.zeros(1)
    x0 = np.clip(np.floor(xs).astype(int), 0, lw - 2)
    y0 = np.clip(np.floor(ys).astype(int), 0, lh - 2)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = n[y0][:, x0], n[y0][:, x0 + 1]
    c, d = n[y0 + 1][:, x0], n[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy[:, None]) + (c * (1 - fx) + d * fx) * fy[:, None]


def p_peint(w, h, face, rng, o):
    """Peintre « peint » (tête de l'ours, 1.50.9) : pixel art peint à la main, comme la planche. La palette de 5 tons est
    affinée en 9 demi-tons ; chaque texel prend le demi-ton le plus proche d'une valeur faite de :
      - tone (ton de base de la face, réel), taches douces (tache, cellule) et grain fin (grain) ;
      - dégradé des flancs (grad : haut plus clair, bas plus sombre ; dessus un peu plus clair, dessous plus sombre) ;
      - biseau : liseré clair sur l'arête haute (et l'arête avant du dessus), liseré sombre en bas et sur les côtés ;
      - poils : petits traits de 2 à 3 texels, verticaux (sur le dessus, couchés vers l'arrière), un demi-ton de part et
        d'autre ;
      - marques : zones [(u0, v0, u1, v1, delta)] en fractions de la face (u de gauche à droite vue de dehors, v du haut),
        bord adouci d'un texel (ombre autour des yeux) ; reflets : zones mises au ton le plus clair (éclat de la truffe).
    Le dégradé commun de build_texture est compensé : les demi-tons de la palette restent nets."""
    P = montlib.pal(o.get("pal", "noir"))
    F = []
    for i in range(len(P)):
        F.append(P[i])
        if i + 1 < len(P):
            F.append(montlib.mix(P[i], P[i + 1], 0.5))
    F = np.array(F)
    cote = face in ("north", "south", "east", "west")
    v = np.full((h, w), 2.0 * o.get("tone", 2.0))
    v += 2.0 * o.get("tache", 0.5) * (_lisse(rng, w, h, o.get("cellule", 11)) - 0.5) * 2
    v += (rng.random((h, w)) - 0.5) * o.get("grain", 0.3)
    g = o.get("grad", 1.0)
    if cote and h > 1:
        v += g * np.linspace(-1.4, 1.8, h)[:, None]
    elif face == "up":
        v -= 0.4 * g
    elif face == "down":
        v += 0.8 * g
    ar = o.get("arriere", 0.0)          # plus sombre vers l'arrière (côtés : u croît vers l'arrière à gauche, vers l'avant
    if ar and w > 1 and face in ("west", "east"):   # à droite ; dessus : v croît vers l'arrière)
        r = np.linspace(0.0, 1.0, w)
        v += ar * (r if face == "west" else r[::-1])[None, :]
    elif ar and h > 1 and face == "up":
        v += ar * np.linspace(0.0, 1.0, h)[:, None]
    b = o.get("biseau", 1.0)
    if b and w >= 4 and h >= 4:
        if cote:
            v[0, :] -= 1.8 * b
            v[1, :] -= 0.6 * b
            v[-1, :] += 1.0 * b
            v[:, 0] += 0.5 * b
            v[:, -1] += 0.5 * b
        elif face == "up":
            v[0, :] -= 1.4 * b          # arête avant du dessus (v croît vers l'arrière)
            v[:, 0] -= 0.7 * b
            v[:, -1] -= 0.7 * b
            v[-1, :] += 0.5 * b
        else:
            v[0, :] += 0.6 * b
            v[-1, :] += 0.6 * b
    for _ in range(int(w * h * o.get("poils", 1 / 45.0))):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, max(1, h - 1)))
        L = int(rng.integers(2, 4))
        v[y:y + L, x] += 1.0 if rng.random() < 0.6 else -1.0
    for u0, v0, u1, v1, dlt in o.get("marques", ()):
        c0, c1 = int(round(u0 * w)), max(int(round(u0 * w)) + 1, int(round(u1 * w)))
        r0, r1 = int(round(v0 * h)), max(int(round(v0 * h)) + 1, int(round(v1 * h)))
        v[max(0, r0 - 1):r1 + 1, max(0, c0 - 1):c1 + 1] += 2.0 * dlt * 0.5
        v[r0:r1, c0:c1] += 2.0 * dlt * 0.5
    idx = np.clip(np.rint(v), 0, len(F) - 1).astype(int)
    for u0, v0, u1, v1 in o.get("reflets", ()):
        c0, c1 = int(round(u0 * w)), max(int(round(u0 * w)) + 1, int(round(u1 * w)))
        r0, r1 = int(round(v0 * h)), max(int(round(v0 * h)) + 1, int(round(v1 * h)))
        idx[r0:r1, c0:c1] = 0
    img = F[idx]
    if cote and h > 1:
        img = img / np.linspace(1.05, 0.85, h)[:, None, None]
    return np.concatenate([np.clip(img, 0, 255), np.full((h, w, 1), 255.0)], axis=2)


montlib.PAINTERS.setdefault("peint", p_peint)

# ====================================================================== volumes


def _R(rot):
    if rot is None:
        return np.eye(3)
    rot = np.asarray(rot, float)
    return rot if rot.shape == (3, 3) else rot_bb(rot)


def _put(m, bone, name, c, R, local_c, size, mat, Rl=None, **kw):
    """Cube de taille size, centré en local_c dans le repère (c, R), tourné en plus de Rl dans ce repère."""
    Rt = R if Rl is None else R @ Rl
    e = euler_zyx(Rt)
    if all(abs(v) < 1e-7 for v in e):
        e = (0, 0, 0)
    return m.cbox(bone, name, np.asarray(c, float) + R @ np.asarray(local_c, float), size, mat, rot=tuple(e), **kw)


def _verts(a, b, sec):
    """Sommets du premier quadrant (x ≥ 0, y ≥ 0) du polygone inscrit, du plus à droite au plus haut."""
    ang = (22.5, 67.5) if sec == 8 else (15.0, 45.0, 75.0)
    return [np.array([a * math.cos(math.radians(t)), b * math.sin(math.radians(t))]) for t in ang]


def prisme(m, bone, name, c, a, b, length, mat, rot=None, sec=8, shrink=0.0, **kw):
    """Prisme de section elliptique (demi-axes a en x local, b en y local), de longueur length en z local, centré en c.
    sec = 4 : un cube ; 2 : croix (deux cubes) ; 8 : octogone (six cubes) ; 12 : dodécagone (onze cubes).
    Les cubes intérieurs sont un peu plus courts (shrink + 0,02 par rang) pour qu'aucune face de bout ne se superpose."""
    R = _R(rot)
    out = []
    if sec == 4:
        return [_put(m, bone, name, c, R, (0, 0, 0), (2 * a, 2 * b, length), mat, **kw)]
    if sec == 2:
        p = _verts(a, b, 8)
        out.append(_put(m, bone, name, c, R, (0, 0, 0), (2 * p[0][0], 2 * p[0][1], length), mat, **kw))
        out.append(_put(m, bone, name + "_l", c, R, (0, 0, 0), (2 * p[1][0], 2 * p[1][1], length - 0.04), mat, **kw))
        return out
    p = _verts(a, b, sec)
    # faces cachées non peintes : dessus et dessous du cube large, flancs du cube haut, tout le cube du milieu sauf les
    # bouts ; plaques : seulement la face extérieure et les bouts
    hide = [("east", "west", "north", "south"), ("north", "south"), ("up", "down", "north", "south")]
    if sec == 8:
        hide = [hide[0], hide[2]]
    for k, v in enumerate(p):  # cubes étagés : leurs coins sont les sommets
        out.append(_put(m, bone, name if k == 0 else name + "_l", c, R, (0, 0, 0), (2 * v[0], 2 * v[1], length - 0.04 * k - shrink),
                        mat, faces=hide[k], **kw))
    kh = dict(kw)
    kh.setdefault("hl", 1.1)
    for k in range(len(p) - 1):  # plaques sur les cordes, dans les quatre quadrants
        p1, p2 = p[k], p[k + 1]
        d = p2 - p1
        L = float(np.linalg.norm(d))
        t = d / L
        n = np.array([t[1], -t[0]])
        if n @ (p1 + p2) < 0:
            n = -n
        q = np.array([p2[0], p1[1]])  # coin rentrant entre les deux cubes étagés
        th = abs((p1 - q) @ n) + 0.15
        mid = (p1 + p2) / 2 - n * th / 2
        phi = math.degrees(math.atan2(t[1], t[0]))
        ln = length - 0.04 * len(p) - 0.03 * k - shrink
        for sx in (1, -1):
            for sy in (1, -1):
                ph = phi
                if sx * sy < 0:
                    ph = -phi
                # même volume tourné d'un demi-tour (y local vers l'extérieur) : la face vue est « up » sur les plaques
                # du haut (texturée comme un dessus, claire) et « down » sur celles du bas (comme un dessous, sombre)
                ph = ph - 180.0 if ph > 90.0 else (ph + 180.0 if ph < -90.0 else ph)
                out.append(_put(m, bone, name + "_ch", c, R, (sx * mid[0], sy * mid[1], 0), (L + 0.02, th, ln), mat,
                                Rl=rot_bb((0, 0, ph)), faces=("up" if sy > 0 else "down", "north", "south"), **kh))
    return out


def masse(m, bone, name, c, half, mat, rot=None, sec=12, bouts=(0.35, 0.35), sec_bout=(8, 2), echelons=((0.55, 0.84), (0.45, 0.55)),
          **kw):
    """Bloc en ellipse de demi-dimensions half = (a, b, h) (x, y, z locaux) : prisme central et, à chaque bout (bouts =
    part de la demi-longueur arrondie à l'avant −z et à l'arrière +z), des tranches de plus en plus petites
    (echelons : (part de la longueur du bout, échelle de la section)), qui font le dôme."""
    a, b, h = half
    R = _R(rot)
    c = np.asarray(c, float)
    fa, fb = bouts
    z0, z1 = -h * (1 - fa), h * (1 - fb)
    out = prisme(m, bone, name, c + R @ np.array([0, 0, (z0 + z1) / 2]), a, b, z1 - z0, mat, rot=R, sec=sec, **kw)
    for sg, f in ((-1, fa), (1, fb)):
        if f <= 0:
            continue
        L = h * f
        zz = h * (1 - f)
        for j, (part, k) in enumerate(echelons):
            ln = L * part
            zc = sg * (zz + ln / 2 - 0.05)
            out += prisme(m, bone, name + "_bout", c + R @ np.array([0, 0, zc]), a * k, b * k, ln + 0.1, mat, rot=R,
                          sec=sec_bout[min(j, len(sec_bout) - 1)], **kw)
            zz += ln
    return out


def troncon(m, bone, name, p0, p1, r0, r1, mat, n=2, sec="octo", ell=1.0, extra=0.0, **kw):
    """Membre conique de p0 (rayon r0) à p1 (rayon r1), en n tranches ; section octogonale régulière (sec="octo", deux
    cubes), elliptique (sec=8, rayon en z = r * ell) ou carrée (sec=4). Les tranches se chevauchent un peu."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    d /= L
    # repère : z local le long du membre, x local proche de x monde
    xw = np.array([1.0, 0, 0])
    x = xw - d * (xw @ d)
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    R = np.stack([x, y, d], 1)
    out = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        r = r0 + (r1 - r0) * (t0 + t1) / 2
        ln = L / n + (0.3 if i < n - 1 else 0.0) + (extra if i in (0, n - 1) else 0.0)
        cz = (t0 + t1) / 2 * L + (0.15 if i < n - 1 else 0.0) + (-extra / 2 if i == 0 else 0.0)
        c = p0 + d * cz
        if sec == "octo":
            s = 2 * r * math.cos(math.radians(22.5))
            out.append(_put(m, bone, name, c, R, (0, 0, 0), (s, s * ell, ln), mat, **kw))
            out.append(_put(m, bone, name + "_o", c, R, (0, 0, 0), (s - 0.02, s * ell - 0.02, ln - 0.02), mat, Rl=rot_bb((0, 0, 45)),
                            **kw))
        else:
            out += prisme(m, bone, name, c, r, r * ell, ln, mat, rot=R, sec=sec, **kw)
    return out


def touffe_ronde(m, bone, name, base, direction, normal, length, width, thick, mat, **kw):
    """Touffe de fourrure arrondie (collerette en couches) : galette de largeur width et d'épaisseur thick couchée de base
    vers direction, longues arêtes abattues (deux cubes en croix), bout en dôme (une tranche plus petite) ; normal donne le
    côté extérieur (la face large le regarde). Trois cubes."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    n = np.asarray(normal, float)
    n = n - d * (n @ d)
    n /= np.linalg.norm(n)
    t = np.cross(n, d)
    R = np.stack([t, n, d], 1)
    c = np.asarray(base, float) + d * length / 2
    ch = min(width, thick) * 0.32
    return [_put(m, bone, name, c, R, (0, 0, 0), (width - 2 * ch, thick, length), mat, **kw),
            _put(m, bone, name + "_l", c, R, (0, 0, -0.02), (width, thick - 2 * ch, length - 0.04), mat, **kw),
            _put(m, bone, name + "_bout", c, R, (0, 0, length / 2 + 0.45), (width * 0.62, thick * 0.7, 0.9), mat, **kw)]


def touffe_pointue(m, bone, name, base, direction, normal, length, width, thick, mat, corps=0.7, pointe=(0.45, 0.6, 1.2), **kw):
    """1.54.8 (V1h) : mèche pointue (collerette hérissée) : la galette de touffe_ronde (longues arêtes abattues, deux cubes
    en croix) sur la fraction corps de la longueur, puis une pointe étroite au lieu du dôme, plaquée sur le dessous :
    pointe = (largeur, épaisseur en fractions, dépassement en px au-delà de length). Trois cubes."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    n = np.asarray(normal, float)
    n = n - d * (n @ d)
    n /= np.linalg.norm(n)
    t = np.cross(n, d)
    R = np.stack([t, n, d], 1)
    ls = length * corps
    c = np.asarray(base, float) + d * ls / 2
    ch = min(width, thick) * 0.32
    kp, ep, dp = pointe
    lp = length - ls + dp + 0.2                          # la pointe part 0,2 px avant le bout de la galette
    return [_put(m, bone, name, c, R, (0, 0, 0), (width - 2 * ch, thick, ls), mat, **kw),
            _put(m, bone, name + "_l", c, R, (0, 0, -0.02), (width, thick - 2 * ch, ls - 0.04), mat, **kw),
            _put(m, bone, name + "_pointe", c, R, (0, -thick * (1 - ep) / 2, ls / 2 - 0.2 + lp / 2), (width * kp, thick * ep, lp),
                 mat, **kw)]


def tuft(m, bone, name, base, direction, length, width, mat, roll=0.0, **kw):
    """Mèche de fourrure : cube allongé de base vers direction (unitaire), section width = (largeur, épaisseur)."""
    base, dd = np.asarray(base, float), np.asarray(direction, float)
    dd /= np.linalg.norm(dd)
    a = -math.degrees(math.asin(max(-1.0, min(1.0, dd[1]))))
    b = math.degrees(math.atan2(dd[0], dd[2]))
    return m.cbox(bone, name, base + dd * length / 2, (width[0], width[1], length), mat, rot=(a, b, roll), **kw)


# ====================================================================== peinture du corps entier (1.51)

_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def normales(e):
    """Faces d'un cube (montlib.Element, os au repos) : {face: (normale monde, centre monde de la face)}."""
    R = rot_bb(e.rot)
    f, t, o = np.asarray(e.frm, float), np.asarray(e.to, float), np.asarray(e.origin, float)
    c = R @ ((f + t) / 2 - o) + o
    half = (t - f) / 2
    out = {}
    for k, n in _N.items():
        n = np.asarray(n, float)
        out[k] = (R @ n, c + R @ (n * half))
    return out


def peindre(elems, pal, ton=1.8, dessus=-0.8, dessous=1.1, y=None, z=None, x=None, **opts):
    """Peint une liste de cubes au peintre « peint » comme la tête de l'ours (1.50.9), d'un seul geste pour tout un
    volume : le ton de chaque face suit sa normale réelle (dessus clair, dessous sombre, même sur les plaques tournées
    des masses en ellipse) et la position de son centre :
      - y = (y_bas, y_haut, écart) : plus sombre vers le bas (écart ajouté au bas, retiré au haut, linéaire) ;
      - z = (z_avant, z_arriere, écart) : plus sombre vers l'arrière (ou vers l'avant si l'écart est négatif) ;
      - x = (x_centre, x_bord, écart) : selon |x| (plus sombre vers l'intérieur des pattes, par exemple).
    Les options restantes (tache, cellule, grain, poils, grad, biseau) vont au peintre ; face_opts en plus par face."""
    extra = opts.pop("face_opts", None) or {}
    for e in elems:
        fo = {}
        for f, (n, p) in normales(e).items():
            t = ton + dessus * max(0.0, n[1]) + dessous * max(0.0, -n[1])
            if y is not None:
                y0, y1, k = y
                t += k * (1.0 - 2.0 * min(1.0, max(0.0, (p[1] - y0) / (y1 - y0))))
            if z is not None:
                z0, z1, k = z
                t += k * min(1.0, max(0.0, (p[2] - z0) / (z1 - z0)))
            if x is not None:
                x0, x1, k = x
                t += k * min(1.0, max(0.0, (abs(p[0]) - x0) / (x1 - x0)))
            fo[f] = {"tone": float(min(4.0, max(0.0, t)))}
            if f in extra:
                fo[f].update(extra[f])
        e.mat = "peint"
        e.opts = dict(opts, pal=pal, tone=fo["north"]["tone"], face_opts=fo)
    return elems


def p_metal_net(w, h, face, rng, o):
    """Métal propre (1.51) : acier ou laiton peint en demi-tons nets, sans mouchetis de rouille : ton de base par face,
    grandes taches douces de patine (tache), reflet clair sur l'arête haute (et l'arête avant du dessus), ombre en bas et
    sur les côtés, rivets à reflet (rivets, rivet_step) et bord d'une autre palette (border = (palette, largeur))."""
    P = montlib.pal(o.get("pal", "acier_clair"))
    F = []
    for i in range(len(P)):
        F.append(P[i])
        if i + 1 < len(P):
            F.append(montlib.mix(P[i], P[i + 1], 0.5))
    F = np.array(F)
    cote = face in ("north", "south", "east", "west")
    v = np.full((h, w), 2.0 * o.get("tone", 2.0))
    v += 2.0 * o.get("tache", 0.35) * (_lisse(rng, w, h, o.get("cellule", 9)) - 0.5) * 2
    v += (rng.random((h, w)) - 0.5) * o.get("grain", 0.25)
    if cote and h > 1:
        v += o.get("grad", 0.8) * np.linspace(-1.0, 1.4, h)[:, None]
    elif face == "up":
        v -= 0.6
    elif face == "down":
        v += 1.2
    if w >= 3 and h >= 3:
        if face == "up":
            v[0, :] -= 2.0
        else:
            v[0, :] -= 2.4
            v[-1, :] += 1.2
        v[:, 0] -= 0.4
        v[:, -1] += 0.9
    idx = np.clip(np.rint(v), 0, len(F) - 1).astype(int)
    img = F[idx]
    bd = o.get("border")
    if bd and w >= 5 and h >= 5:
        B = montlib.pal(bd[0])
        k = bd[1]
        img[:k, :] = B[1]
        img[-k:, :] = B[3]
        img[:, :k] = B[1]
        img[:, -k:] = B[3]
        img[:1, :] = B[0]
    if o.get("rivets") and w >= 7 and h >= 7:
        k = (bd[1] if bd else 0) + 1
        step = o.get("rivet_step", 0)
        pts = [(k, k), (w - k - 2, k), (k, h - k - 2), (w - k - 2, h - k - 2)]
        if step:
            pts += [(xx, yy) for xx in range(k + step, w - k - 2, step) for yy in (k, h - k - 2)]
            pts += [(xx, yy) for yy in range(k + step, h - k - 2, step) for xx in (k, w - k - 2)]
        for xx, yy in pts:
            img[yy, xx] = F[0]
            img[yy, xx + 1] = F[3]
            img[yy + 1, xx] = F[4]
            img[yy + 1, xx + 1] = F[7]
    if cote and h > 1:
        img = img / np.linspace(1.05, 0.85, h)[:, None, None]
    return np.concatenate([np.clip(img, 0, 255), np.full((h, w, 1), 255.0)], axis=2)


montlib.PAINTERS.setdefault("metal_net", p_metal_net)


montlib.PAL.setdefault("acier_net", ["#d4d0c6", "#b3aea3", "#938e84", "#757068", "#58544e"])   # acier propre, gris neutre
METAL_NET = {  # matière montlib -> (palette, ton) du peintre « metal_net »
    "acier": ("acier_net", 2.0), "acier_riv": ("acier_net", 2.0), "acier_sombre": ("acier_net", 3.0), "fer": ("fer", 1.6),
    "laiton": ("laiton", 1.3), "bronze": ("bronze", 1.2),
}


def metal_propre(m, pals=None, cuir=None, garder=()):
    """Repeint au propre le métal d'un modèle déjà construit (1.51) : acier, fer, laiton et bronze passent au peintre
    « metal_net » (demi-tons nets, reflet sur l'arête haute, sans mouchetis de rouille), en gardant rivets et bords ;
    pals remplace les palettes par matière ({"acier": ("acier_ours", 2.0), ...}). cuir = options du peintre « peint »
    pour le cuir (sans coutures en pointillés). Les cubes déjà peints (« peint ») et les lueurs ne changent pas."""
    table = dict(METAL_NET)
    table.update(pals or {})
    for e in m.elements:
        if e.name in garder or e.mat == "peint":
            continue
        if e.mat in table:
            pal, ton = table[e.mat]
            if e.mat in ("acier", "acier_riv", "acier_sombre") and e.opts.get("pal") == "acier_sombre":
                pal, ton = table["acier_sombre"]
            e.opts = {k: v for k, v in e.opts.items() if k in ("border", "rivets", "rivet_step", "hl", "dens", "faces")}
            e.opts.update(painter="metal_net", pal=pal, tone=ton)
            if e.mat in ("laiton", "bronze"):
                e.opts.update(tache=0.25, cellule=5)
        elif cuir is not None and e.mat in ("cuir", "cuir_rouge"):
            o = dict(cuir)
            o.setdefault("pal", e.opts.get("pal", e.mat))
            o.setdefault("tone", 1.8)
            e.opts = dict(painter="peint", **o, **({"dens": e.opts["dens"]} if "dens" in e.opts else {}))


def gain_teinte(c, gl, gs, plafond=0.8):
    """1.54.8 (V1h) : gain de teinte d'une zone sur des texels RGB (flottants) : écart au gris × gain de saturation, puis
    × gain de luma (comme v2lib). Quand la saturation monte, un texel ne dépasse pas la saturation TSV plafond (un texel
    déjà au-dessus ne bouge pas) : les gris et les bois prennent tout le gain, les cuirs et laitons francs ne virent pas
    au criard. Un texel qui dépasserait 255 est ramené en entier (sa teinte ne vire pas)."""
    y = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
    k = gs
    if gs > 1.0:
        mx, mn = c.max(-1, keepdims=True), c.min(-1, keepdims=True)
        den = (mx - mn) - plafond * (mx - y)   # saturation TSV de y + k (c - y) : k (mx - mn) / (y + k (mx - y))
        lim = np.where(den > 1e-6, plafond * y / np.maximum(den, 1e-6), gs)
        k = np.clip(lim, 1.0, gs)
    v = (y + (c - y) * k) * gl
    v = v * np.minimum(1.0, 255.0 / np.maximum(v.max(-1, keepdims=True), 1e-6))
    return np.clip(v, 0, 255)


def gains_jeu(m, gains, pieces=None):
    """1.54.8 (V1h) : teinte en jeu par grande zone, comme v2lib (V2j). gains = {zone: (gain luma, gain saturation)},
    zones de tools/montures/teinte_jeu.py (zone_de : nom du cube et chaîne de ses os). Après la peinture de l'atlas,
    chaque face d'un cube de la zone (marge recopiée comprise : une face a sa place à elle dans l'atlas) passe par
    gain_teinte (écart au gris × gain de saturation, puis × gain de luma). Les lueurs ne changent pas. pieces =
    {préfixe de nom: (gain luma, gain saturation)} : ces cubes prennent leur gain à eux au lieu de celui de leur zone
    (couleur franche réglée à part). Sans gains : rien."""
    if not gains and not pieces:
        return m
    pieces = dict(pieces or {})
    sys.path.insert(0, os.path.join(HERE, ".."))
    from teinte_jeu import zone_de
    peindre_atlas = m.build_texture

    def chaine(b):
        out = []
        while b is not None:
            out.append(b.name)
            b = b.parent
        return out

    def build_texture():
        img = peindre_atlas()
        a = np.asarray(img).astype(float)
        for e in m.elements:
            if montlib.MATS.get(e.mat, (e.mat,))[0] == "glow" or e.opts.get("painter") == "glow":
                continue
            p = [k for k in sorted(pieces) if e.name.startswith(k)]
            z = zone_de(e.name, chaine(e.bone))
            if not p and z not in gains:
                continue
            gl, gs = pieces[p[0]] if p else gains[z]
            for f, (x0, y0, x1, y1) in e.uv.items():
                a[y0 - 1:y1 + 1, x0 - 1:x1 + 1, :3] = gain_teinte(a[y0 - 1:y1 + 1, x0 - 1:x1 + 1, :3], gl, gs)
        m.image = montlib.Image.fromarray(np.round(a).astype(np.uint8), "RGBA")
        return m.image
    m.build_texture = build_texture
    return m


def bloc(m, bone, name, frm, to, pal, tons, faces=None, **opts):
    """Cube peint (peintre « peint », comme la tête de l'ours) : ton de base de la palette pal par face (tons : {face: ton
    réel}, « north » sert aux faces absentes) ; opts valent pour toutes les faces, faces : {face: options} en plus."""
    t = dict(tons)
    fo = {f: {"tone": t.get(f, t.get("north", 2.0))} for f in ("north", "south", "west", "east", "up", "down")}
    for f, x in (faces or {}).items():
        fo[f].update(x)
    return m.box(bone, name, frm, to, "peint", pal=pal, tone=t.get("north", 2.0), face_opts=fo, **opts)


# ====================================================================== pattes (1.51)


def boule(m, bone, name, c, half, mat, rot=None, sec=8, **kw):
    """Petite masse arrondie (articulation : coude, genou, jarret ; muscle) : prisme et un dôme à chaque bout."""
    return masse(m, bone, name, c, half, mat, rot=rot, sec=sec, bouts=(0.4, 0.4), sec_bout=(2,), echelons=((1.0, 0.7),), **kw)


def pied(m, bone, name, x, talon, bout, largeur, haut, doigts=4, doigt=(2.2, 2.4, 3.0), griffe=(0.9, 1.1, 1.4),
         mat="fur", griffe_mat="ivoire_blanc", dessus=None, coussinet=None, ecart=0.3, recul=None, chanfrein=1.2):
    """Patte posée à plat (y = 0) : semelle aux coins abattus du talon (z = talon) à la base des doigts (z = bout),
    dessus bombé (dessus = (rentrée, hauteur) : un second bloc plus étroit), doigts arrondis en éventail au bout
    (doigt = (largeur, hauteur, longueur) ; recul = retrait des doigts extérieurs, en pixels), griffes au bout de chaque
    doigt, penchées vers le sol (griffe = (largeur, hauteur, longueur)), coussinet sombre sous le talon (coussinet =
    (matière, longueur)). Avant vers −z. Rend (cubes de fourrure, cubes de griffes et de coussinets)."""
    fur, dur = [], []
    z0, z1 = min(talon, bout), max(talon, bout)
    hw = largeur / 2
    fur += m.rbox(bone, name, (x - hw, 0.0, z0), (x + hw, haut, z1), mat, c=chanfrein, axis="y", diag=False)
    if dessus:
        rin, hh = dessus
        fur += m.rbox(bone, name + "_dessus", (x - hw + rin, haut - 0.1, z0 + rin * 0.6), (x + hw - rin, haut + hh, z1 - rin),
                      mat, c=chanfrein * 0.9, axis="y", diag=False)
    dw, dh, dl = doigt
    pas = (largeur - dw) / max(1, doigts - 1)
    for k in range(doigts):
        cx = x - hw + dw / 2 + pas * k
        ext = abs(k - (doigts - 1) / 2) / max(1.0, (doigts - 1) / 2)       # 0 au milieu, 1 aux bords
        r = (recul or 0.0) * ext
        zb = z0 + r                                                         # base du doigt (côté avant de la semelle)
        h_ = dh * (1 - 0.15 * ext)
        fur.append(m.box(bone, name + "_doigt", (cx - dw / 2 + ecart / 2, 0.0, zb - dl), (cx + dw / 2 - ecart / 2, h_, zb + 0.6), mat))
        gw, gh, gl = griffe
        if gl > 0:
            dur.append(m.box(bone, name + "_griffe", (cx - gw / 2, 0.0, zb - dl - gl), (cx + gw / 2, gh, zb - dl + 0.3), griffe_mat))
    if coussinet:
        cm, cl = coussinet
        dur.append(m.box(bone, name + "_coussinet", (x - hw + chanfrein, -0.0, z1 - cl), (x + hw - chanfrein, 0.5, z1 + 0.25), cm))
    return fur, dur


# ====================================================================== silhouette


def ref_mask(path, H=520):
    """Masque de l'animal sur la photo (H lignes) : fond bleuté sombre modélisé, l'animal est plus clair, plus chaud
    (R > B) ou plus coloré ; l'ombre au sol, sombre et bleutée, reste du fond."""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    W = int(round(im.width * H / im.height))
    im = im.resize((W, H), Image.LANCZOS)
    a = np.array(im).astype(float)
    yy, xx = np.mgrid[0:H, 0:W]
    u, v = xx / W - 0.5, yy / H - 0.5
    band = (xx < W * 0.08) | (xx > W * 0.92) | (yy < H * 0.30) | (yy > H * 0.96)
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1)
    bg = np.zeros_like(a)
    sel = band.copy()
    for _ in range(3):
        for ch in range(3):
            coef, *_ = np.linalg.lstsq(A[sel], a[..., ch][sel], rcond=None)
            bg[..., ch] = A @ coef
        sel = band & (np.abs(a - bg).max(-1) < 10)
    d = a - bg
    lum = d.mean(-1)
    warm = d[..., 0] - d[..., 2]
    chroma = np.abs(d - d.mean(-1, keepdims=True)).max(-1)
    rb = a[..., 0] - a[..., 2]  # fond et ombre : R − B entre −6 et −2
    fg = (lum > 12) | (rb > 1.5) | (warm > 7) | (chroma > 12)
    mk = Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    mk = mk.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    return im, _fill_holes(_largest(np.array(mk) > 127))


def _largest(mask):
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    best, best_n, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        n = 0
        q = deque([(y0, x0)])
        lab[y0, x0] = cur
        while q:
            y, x = q.popleft()
            n += 1
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = cur
                    q.append((ny, nx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best


def _fill_holes(mask):
    from PIL import Image, ImageDraw
    H, W = mask.shape
    im = Image.new("L", (W + 2, H + 2), 0)
    im.paste(Image.fromarray((mask * 255).astype(np.uint8)), (1, 1))
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.array(im)[1:-1, 1:-1] != 128


def _bbox(mk):
    ys, xs = np.nonzero(mk)
    return xs.min(), xs.max() + 1, ys.min(), ys.max() + 1


def _contour(mk, w=2):
    from PIL import Image, ImageFilter
    er = np.array(Image.fromarray((mk * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * w + 1))) > 127
    return mk & ~er


def mesure(d, tex, ref, vue="ref"):
    """IoU du modèle (dict .bbmodel chargé, texture) contre la photo, sous la vue de planche donnée ; longueur et sol calés."""
    from PIL import Image
    import rendu
    rim, rm = ref_mask(ref)
    H, W = rm.shape
    cam = rendu.cam_for(vue)
    q = rendu.mesh(d)
    N = 900
    scale = rendu.fit(q, cam, N, N, margin=0.06)
    white = np.full_like(tex, 255.0)
    white[..., 3] = tex[..., 3]
    mm0 = np.array(rendu.render(q, white, N, N, cam, scale=scale, ss=1, bloom=False, shadow=False, bg=False,
                                light=(0, 1, 0)).convert("L")) > 8
    col0 = rendu.render(q, tex, N, N, cam, scale=scale, ss=2, bloom=True, shadow=False, bg=False)
    x0, x1, y0, y1 = _bbox(mm0)
    X0, X1, Y0, Y1 = _bbox(rm)
    s = (X1 - X0) / (x1 - x0)
    tx, ty = (X0 + X1) / 2 - s * (x0 + x1) / 2, Y1 - s * y1
    inv = (1 / s, 0, -tx / s, 0, 1 / s, -ty / s)
    mm = np.array(Image.fromarray((mm0 * 255).astype(np.uint8)).transform((W, H), Image.AFFINE, inv, Image.BILINEAR)) > 127
    col = col0.transform((W, H), Image.AFFINE, inv, Image.BILINEAR)
    iou = float((mm & rm).sum()) / float((mm | rm).sum())
    return dict(iou=iou, rim=rim, rm=rm, mm=mm, col=col, h_ref=int(Y1 - Y0), h_mod=int(_bbox(mm)[3] - _bbox(mm)[2]))


def planche(r, out, titre, avant=None):
    from PIL import Image, ImageDraw
    import rendu
    rim, rm, mm, col = r["rim"], r["rm"], r["mm"], r["col"]
    H, W = rm.shape
    p1 = np.array(rim).astype(float)
    p1[_contour(mm)] = (60, 230, 255)
    p1[_contour(rm)] = (255, 40, 40)
    c = np.array(col.convert("RGBA")).astype(float)
    al = c[..., 3:4] / 255.0
    p2 = (np.zeros((H, W, 3)) + (40, 42, 48)) * (1 - al) + c[..., :3] * al
    p2[_contour(rm)] = (255, 40, 40)
    p3 = np.zeros((H, W, 3)) + (24, 26, 30)
    p3[rm & mm] = (150, 150, 150)
    p3[mm & ~rm] = (60, 220, 90)
    p3[rm & ~mm] = (230, 60, 200)
    sh = Image.new("RGB", (W * 3 + 20, H + 50), (20, 22, 26))
    for i, p in enumerate((p1, p2, p3)):
        sh.paste(Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)), (i * (W + 10), 50))
    dr = ImageDraw.Draw(sh)
    t = "%s   IoU %.3f" % (titre, r["iou"]) + ("   (avant %.3f)" % avant if avant is not None else "")
    dr.text((10, 6), t, fill=(250, 235, 190), font=rendu.font(22))
    dr.text((10, 30), "rouge : contour de la photo   cyan : contour du modèle   vert : modèle en trop   magenta : manque au modèle",
            fill=(200, 200, 200), font=rendu.font(13))
    sh.save(out)
    return out


def main():
    import rendu
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--avant", type=float)
    a = ap.parse_args()
    path = a.model if a.model.endswith(".bbmodel") else os.path.join(montlib.ASSETS, "models/entity/montures/%s.bbmodel" % a.model)
    d, tex = rendu.load(path)
    r = mesure(d, tex, a.ref)
    os.makedirs(a.out, exist_ok=True)
    p = planche(r, os.path.join(a.out, "silhouette_%s.png" % d["name"]), d["name"], a.avant)
    print("%s : IoU %.3f (hauteur photo %d, modèle %d) -> %s" % (d["name"], r["iou"], r["h_ref"], r["h_mod"], p))


if __name__ == "__main__":
    main()
