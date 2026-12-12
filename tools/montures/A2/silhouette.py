"""Silhouette de la case de référence contre celle du modèle (équipe A2, 1.50.3).

python3 silhouette.py <ids> --ref <dossier des cases> --out <dossier> [--angle]

- masque de la référence : fond sombre modélisé par un polynôme du second degré (ajusté sur les bords puis sur tout ce qui
  n'est pas l'animal), premier plan = plus clair que le fond ou plus coloré ; fermeture, trous bouchés, plus grande zone ;
- masque du modèle : rendu hors jeu au même angle (CAM du script du modèle, ou meilleur angle trouvé avec --angle) ;
- calage : échelle uniforme et décalage du rendu qui maximisent l'IoU (la « caméra » ; les proportions ne sont pas
  touchées) ;
- silhouette_<id>.png : rendu calé avec le contour de la référence en rouge, et la référence avec le contour du modèle en
  cyan ; rapports hauteur / longueur des deux boîtes englobantes.
"""
import argparse
import importlib
import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rendu  # noqa: E402

W, H = 520, 654


def _closing(mask, k):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
    return np.asarray(im) > 127


def _opening(mask, k):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))
    return np.asarray(im) > 127


def _fill_holes(mask):
    im = Image.fromarray((mask * 255).astype(np.uint8)).convert("L")
    pad = Image.new("L", (im.width + 2, im.height + 2), 0)
    pad.paste(im, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    a = np.asarray(pad)[1:-1, 1:-1]
    return a != 128


def _largest(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        lab[y0, x0] = cur
        n = 0
        dq = deque([(y0, x0)])
        while dq:
            y, x = dq.popleft()
            n += 1
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    dq.append((yy, xx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best


def ref_mask(path):
    im = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:H, 0:W]
    u, v = xx / W, yy / H
    X = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
    fit = (xx < 14) | (xx >= W - 14) | (yy < 14) | (yy >= H - 14)
    fg = np.zeros((H, W), bool)
    for _ in range(3):
        bg = np.zeros_like(a)
        for ch in range(3):
            coef, *_ = np.linalg.lstsq(X[fit], a[..., ch][fit], rcond=None)
            bg[..., ch] = X @ coef
        d = a - bg
        dl = d.mean(-1)
        chroma = (a - a.mean(-1, keepdims=True)) - (bg - bg.mean(-1, keepdims=True))
        dc = np.linalg.norm(chroma, axis=-1)
        fg = (dl > 9) | (dc > 7) | (dl < -48)
        fg = _opening(fg, 3)
        fg = _closing(fg, 9)
        fg = _fill_holes(fg)
        fg = _largest(fg)
        grown = np.asarray(Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15))) > 127
        fit = ~grown
    return fg, im


def model_render(mid, az, el, fov, fill=0.95, alpha=True):
    m = rendu.Posed(mid)
    q = m.quads()
    v = rendu.view_3q(q, W, H, az=az, el=el, fov=fov, fill=fill)
    img = rendu.render(q, m.tex, W, H, alpha=True, ssaa=1, **v)
    a = np.asarray(img)
    return a[..., 3] > 127, img.convert("RGB")


def _bbox(mask):
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _warp(arr_img, s, cx, cy, tx, ty, resample=Image.NEAREST):
    """Image transformée : agrandie de s autour de (cx, cy) puis déplacée pour que ce point tombe en (tx, ty)."""
    # PIL affine : pour chaque pixel de sortie (x, y), lit (a x + b y + c, d x + e y + f)
    a, c = 1 / s, cx - tx / s
    e, f = 1 / s, cy - ty / s
    return arr_img.transform((W, H), Image.AFFINE, (a, 0, c, 0, e, f), resample=resample)


def iou(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def fit(ref, mine):
    """Échelle uniforme et décalage qui maximisent l'IoU (recherche grossière puis fine)."""
    rx0, ry0, rx1, ry1 = _bbox(ref)
    mx0, my0, mx1, my1 = _bbox(mine)
    mim = Image.fromarray((mine * 255).astype(np.uint8))
    cx, cy = (mx0 + mx1) / 2, (my0 + my1) / 2
    s0 = math.sqrt(((rx1 - rx0) / (mx1 - mx0)) * ((ry1 - ry0) / (my1 - my0)))
    t0 = ((rx0 + rx1) / 2, (ry0 + ry1) / 2)
    best = (-1, s0, t0[0], t0[1])
    for step_s, step_t, rng in ((0.03, 6, 4), (0.01, 2, 3), (0.004, 1, 2)):
        _, sb, xb, yb = best
        for s in sb + step_s * np.arange(-rng, rng + 1):
            for tx in xb + step_t * np.arange(-rng, rng + 1):
                for ty in yb + step_t * np.arange(-rng, rng + 1):
                    w = np.asarray(_warp(mim, s, cx, cy, tx, ty)) > 127
                    v = iou(ref, w)
                    if v > best[0]:
                        best = (v, s, tx, ty)
    return best, (cx, cy)


def contour(mask, k=3):
    er = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k))) > 127
    return mask & ~er


def analyse(mid, ref_dir, out_dir, cam, tag=""):
    ref, refim = ref_mask(os.path.join(ref_dir, rendu.REF_FILES[mid]))
    mine, img = model_render(mid, cam["az"], cam["el"], cam["fov"])
    (v, s, tx, ty), (cx, cy) = fit(ref, mine)
    wmask = np.asarray(_warp(Image.fromarray((mine * 255).astype(np.uint8)), s, cx, cy, tx, ty)) > 127
    wimg = np.asarray(_warp(img, s, cx, cy, tx, ty, Image.BILINEAR)).copy()
    bgcol = np.array(rendu.BG, np.uint8)
    wimg[~wmask] = bgcol
    left = wimg.copy()
    left[contour(ref)] = (255, 40, 40)
    right = np.asarray(refim).copy()
    right[contour(wmask)] = (40, 230, 255)
    # zones en trop / manquantes
    diff = np.zeros((H, W, 3), np.uint8)
    diff[:] = bgcol
    diff[ref & wmask] = (120, 120, 120)
    diff[ref & ~wmask] = (230, 60, 60)
    diff[~ref & wmask] = (60, 170, 240)
    sheet = Image.new("RGB", (W * 3, H), rendu.BG)
    for i, a in enumerate((left, right, diff)):
        sheet.paste(Image.fromarray(a), (i * W, 0))
    rb, mb = _bbox(ref), _bbox(wmask)
    rr = (rb[3] - rb[1]) / (rb[2] - rb[0])
    mr = (mb[3] - mb[1]) / (mb[2] - mb[0])
    rendu.label(sheet, "%s : IoU %.3f%s" % (mid, v, tag), (10, 8), 18)
    rendu.label(sheet, "contour rouge = référence", (10, 32), 14)
    rendu.label(sheet, "contour cyan = modèle", (W + 10, 8), 14)
    rendu.label(sheet, "gris = commun, rouge = manque au modèle, bleu = en trop", (2 * W + 10, 8), 14)
    rendu.label(sheet, "haut./long. réf %.3f  modèle %.3f   az %g el %g" % (rr, mr, cam["az"], cam["el"]), (10, H - 26), 14)
    out = os.path.join(out_dir, "silhouette_%s.png" % mid)
    sheet.save(out)
    return v, out, (rr, mr)


def best_angle(mid, ref_dir, cam):
    ref, _ = ref_mask(os.path.join(ref_dir, rendu.REF_FILES[mid]))
    res = []
    for daz in (-10, -5, 0, 5, 10):
        for de in (-6, -3, 0, 3, 6):
            az, el = cam["az"] + daz, max(0, cam["el"] + de)
            mine, _ = model_render(mid, az, el, cam["fov"])
            (v, *_), _ = fit(ref, mine)
            res.append((v, az, el))
    res.sort(reverse=True)
    return res[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--angle", action="store_true", help="cherche le meilleur angle autour de CAM et l'écrit dans angles.json")
    ap.add_argument("--tag", default="")
    ap.add_argument("--mask", action="store_true", help="écrit aussi le masque de la référence (contrôle)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    apath = os.path.join(HERE, "silhouette_angles.json")
    angles = json.load(open(apath)) if os.path.exists(apath) else {}
    for mid in args.ids:
        mod = importlib.import_module(mid)
        cam = dict(az=35.0, el=14.0, fov=30.0)
        cam.update({k: v for k, v in getattr(mod, "CAM", {}).items() if k in ("az", "el", "fov")})
        if args.angle:
            v, az, el = best_angle(mid, args.ref, cam)
            angles[mid] = dict(az=az, el=el, fov=cam["fov"])
            json.dump(angles, open(apath, "w"), indent=1, sort_keys=True)
            print("%s : meilleur angle az %g el %g (IoU %.3f)" % (mid, az, el, v))
        if mid in angles:
            cam.update(angles[mid])
        if args.mask:
            ref, refim = ref_mask(os.path.join(args.ref, rendu.REF_FILES[mid]))
            a = np.asarray(refim).copy()
            a[contour(ref)] = (255, 40, 40)
            Image.fromarray(a).save(os.path.join(args.out, "masque_ref_%s.png" % mid))
        v, out, (rr, mr) = analyse(mid, args.ref, args.out, cam, args.tag)
        print("%s : IoU %.3f  (haut./long. réf %.3f, modèle %.3f)  %s" % (mid, v, rr, mr, out))


if __name__ == "__main__":
    main()
