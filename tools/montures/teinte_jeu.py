#!/usr/bin/env python3
"""Teinte en jeu contre photo de référence, par grande zone (1.54, V2j).

    python3 tools/montures/teinte_jeu.py <id ...|tous> --ref <dossier des photos> [--out <dossier>] [--cap moyenne|<degrés>]

Pour chaque monture :

- photo : masque de premier plan (fond sombre en dégradé des photos d'animaux, modélisé par un polynôme comme
  A2/silhouette.py ; ciel et herbe des photos de véhicules, reconnus à la couleur) ;
- angle : le rendu du modèle (pose de repos, sans brancards ni timon, texture du jeu) est cherché, en trois-quarts avant
  gauche (az 5 à 65°, él 0 à 30°, champ 30 ou 45°), sous l'angle dont la silhouette, calée en échelle et en position,
  recouvre le mieux celle de la photo (IoU) ;
- rendu « jeu » sous cet angle avec l'éclairage des entités du jeu (rendu.py, mc_light : flancs 0.50, avant et arrière
  0.74, dessus 1.0 au cap des captures ; --cap moyenne, par défaut, fait la moyenne sur tous les caps : 0.625 pour une
  face verticale) ;
- zones : chaque face du modèle est rangée dans une grande zone (zone_de : os et nom de l'élément), les zones sont
  reportées sur la photo puis érodées de 2 px pour ne garder que l'intérieur ; les lueurs sont exclues ;
- mesure : luma moyenne (0.299 R + 0.587 G + 0.114 B) et saturation TSL moyenne, sur la photo et sur le rendu jeu, aux
  mêmes pixels ; gain proposé = photo / jeu (au-dessus de 1 : le jeu est plus sombre ou plus terne que la photo) ;
- stabilité : la mesure est refaite sur l'intérieur des zones (érosion de 4 px) ; si elle disparaît ou si le gain bouge
  de plus de 0,1 (luma) ou 0,15 (saturation), la zone est marquée « * » : pièces fines ou mal calées, gain douteux.

Sorties dans --out : teinte_jeu.json (toutes les mesures), teinte_jeu.md (le tableau), teinte_<id>.png (photo | rendu jeu
calé | zones). Les gains ne sont qu'une proposition : la photo a sa propre lumière (douce, venue du haut), le rendu jeu
n'a ni brouillard ni ciel, et le calage d'une pose différente de la photo mélange un peu les zones des pattes.
"""
import argparse
import glob
import importlib.util
import json
import math
import os
import re
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
W, H = 520, 654

ZONES = ("corps", "tete", "pattes", "selle", "metal")
NOMS = {"corps": "corps", "tete": "tête et cou", "pattes": "pattes / roues", "selle": "selle / siège", "metal": "métal",
        "tout": "ensemble"}

# ---------------------------------------------------------------- zones (sans dépendance : importable par les générateurs)
METAL = set("""acier fer metal laiton bronze cuivre or dore doree rivet clou boulon ecrou engrenage gear cercle frette bague
bride plaque platine chaudiere cheminee tuyau conduite chaine chainette maillon anneau boucle jauge piston cylindre tige
axe crampon pignon sifflet soupape dome reservoir echappement tube collier ferrure penture equerre corniere etrier mors
phare disque lame barreau tampon chanfrein armure blindage grille fusee""".split())
SELLE = set("selle siege banc banquette coussin dossier assise accoudoir tapis troussequin pommeau".split())
OS_METAL = ("gear", "lantern", "chain", "piston", "cheminee")
OS_SELLE = ("saddle",)
OS_TETE = ("head", "neck", "jaw", "ear")
OS_PATTES = ("leg", "arm", "wheel", "skid")


def mots(nom):
    return set(w for w in re.split(r"[_\d]+", nom.lower()) if w)


def zone_de(nom, chaine):
    """Grande zone d'un élément : nom de l'élément et chaîne de ses os (du plus proche à la racine). None : lueur.

    Ordre : lueur (exclue), métal (os gear_/lantern/chain/piston ou mot du nom : acier, laiton, plaque, chaudière…),
    selle (os saddle ou mot : selle, siège, banc, coussin…), tête et cou, pattes et roues, et le reste au corps."""
    if nom.startswith("glow") or any(b.startswith("glow") for b in chaine):
        return None
    m = mots(nom)
    if any(b.startswith(OS_METAL) for b in chaine) or m & METAL:
        return "metal"
    if any(b.startswith(OS_SELLE) for b in chaine) or m & SELLE:
        return "selle"
    if any(b.startswith(OS_TETE) for b in chaine):
        return "tete"
    if any(b.startswith(OS_PATTES) for b in chaine):
        return "pattes"
    return "corps"


def gain_applique(g, seuil=0.2):
    """Règle de la 1.54 (V2j) : la moitié de l'écart quand il dépasse le seuil, rien sinon."""
    return 1.0 + (g - 1.0) / 2.0 if abs(g - 1.0) > seuil else 1.0


# ---------------------------------------------------------------- rendu (chargé à la demande)
_R = None


def rendu_a1():
    global _R
    if _R is None:
        spec = importlib.util.spec_from_file_location("rendu_a1_teinte", os.path.join(HERE, "A1", "rendu.py"))
        _R = importlib.util.module_from_spec(spec)
        sys.path.insert(0, os.path.join(HERE, "A1"))
        spec.loader.exec_module(_R)
    return _R


def charge(mid):
    """Modèle du dépôt, texture du jeu (le .png, pas celle embarquée), pose de repos (rotations des os comprises)."""
    from PIL import Image
    R = rendu_a1()
    d, tex = R.load(os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % mid))
    tp = os.path.join(ASSETS, "textures/entity/montures/%s.png" % mid)
    if os.path.exists(tp):
        tex = np.array(Image.open(tp).convert("RGBA")).astype(float)
    repos = {}

    def walk(g):
        r = g.get("rotation")
        if r and any(abs(v) > 1e-9 for v in r):
            repos[g["name"]] = tuple(r)
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c)

    for g in d["outliner"]:
        walk(g)
    # sans brancards ni timon (comme les icônes) : les photos des véhicules attelés ne les montrent pas toutes
    piv, _ = R.groups(d)
    q = R.mesh(d, pose=repos, skip=[b for b in piv if b.startswith(("shaft", "brancard"))])

    def chaine(b):  # os de l'élément puis ses parents (les noms d'éléments se répètent d'un os à l'autre)
        out = []
        while b is not None:
            out.append(b)
            b = piv[b][1]
        return out

    zq = [None if glow else zone_de(name, chaine(bone)) for (_, _, glow, name, bone) in q]
    return q, tex, zq


# ---------------------------------------------------------------- masques
def _morpho(mask, k, op):
    from PIL import Image, ImageFilter
    im = Image.fromarray((mask * 255).astype(np.uint8))
    f = ImageFilter.MaxFilter(k) if op == "max" else ImageFilter.MinFilter(k)
    return np.asarray(im.filter(f)) > 127


def _fermeture(m, k):
    return _morpho(_morpho(m, k, "max"), k, "min")


def _ouverture(m, k):
    return _morpho(_morpho(m, k, "min"), k, "max")


def _sans_trous(mask):
    from PIL import Image, ImageDraw
    im = Image.fromarray((mask * 255).astype(np.uint8))
    pad = Image.new("L", (im.width + 2, im.height + 2), 0)
    pad.paste(im, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    return np.asarray(pad)[1:-1, 1:-1] != 128


def _plus_grande(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(mask)):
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


def masque_photo(path):
    """Premier plan de la photo (à W×H) et la photo redimensionnée."""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    haut = a[:20].reshape(-1, 3).mean(0)
    if haut[2] > haut[0] + 25:  # ciel bleu au-dessus, herbe en dessous : photo de véhicule
        fond = ((b > r + 20) & (b > g)) | ((g > r + 6) & (g > b + 6))
        fond |= (saturation(a) < 0.26) & (luma(a) > 135)  # fumée grise au-dessus de la cheminée (la toile crème reste)
        fg = _plus_grande(_fermeture(_ouverture(~fond, 3), 7))  # sans boucher les trous : le ciel vu entre les montants
        return fg, a
    else:  # fond sombre en dégradé (A2/silhouette.py, 1.50.3)
        yy, xx = np.mgrid[0:H, 0:W]
        u, v = xx / W, yy / H
        X = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
        ajust = (xx < 14) | (xx >= W - 14) | (yy < 14) | (yy >= H - 14)
        for _ in range(3):
            bg = np.zeros_like(a)
            for ch in range(3):
                coef, *_ = np.linalg.lstsq(X[ajust], a[..., ch][ajust], rcond=None)
                bg[..., ch] = X @ coef
            dl = (a - bg).mean(-1)
            chroma = (a - a.mean(-1, keepdims=True)) - (bg - bg.mean(-1, keepdims=True))
            fg = (dl > 9) | (np.linalg.norm(chroma, axis=-1) > 7) | (dl < -48)
            fg = _fermeture(_ouverture(fg, 3), 9)
            fg = _plus_grande(_sans_trous(fg))
            ajust = ~(np.asarray(Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15))) > 127)
    fg = _plus_grande(_sans_trous(fg))
    return fg, a


def masque_modele(q, cam, w, h):
    """Silhouette du modèle (polygones des faces) ; la caméra est recentrée par rendu.fit, qui donne l'échelle."""
    from PIL import Image, ImageDraw
    R = rendu_a1()
    scale = R.fit(q, cam, w, h)
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    P = R.project(np.concatenate([c for c, *_ in q]), cam, w, h, scale).reshape(-1, 4, 3)
    for quad in P:
        if (quad[:, 2] > 0.05).all():
            dr.polygon([tuple(p[:2]) for p in quad], fill=255)
    return np.asarray(im) > 127, scale


# ---------------------------------------------------------------- calage
def _bbox(m):
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _warp(img, s, cx, cy, tx, ty, size, resample=0):
    """Image agrandie de s autour de (cx, cy) puis déplacée pour que ce point tombe en (tx, ty)."""
    from PIL import Image
    return img.transform(size, Image.AFFINE, (1 / s, 0, cx - tx / s, 0, 1 / s, cy - ty / s), resample=resample)


def _iou(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def cale(ref, mine, etapes=((0.03, 6, 4), (0.01, 2, 3), (0.004, 1, 2))):
    """Échelle uniforme et décalage du rendu qui maximisent l'IoU avec la photo (comme A2/silhouette.py)."""
    from PIL import Image
    rx0, ry0, rx1, ry1 = _bbox(ref)
    mx0, my0, mx1, my1 = _bbox(mine)
    mim = Image.fromarray((mine * 255).astype(np.uint8))
    cx, cy = (mx0 + mx1) / 2, (my0 + my1) / 2
    s0 = math.sqrt(((rx1 - rx0) / (mx1 - mx0)) * ((ry1 - ry0) / (my1 - my0)))
    size = (ref.shape[1], ref.shape[0])
    best = (_iou(ref, np.asarray(_warp(mim, s0, cx, cy, (rx0 + rx1) / 2, (ry0 + ry1) / 2, size)) > 127), s0,
            (rx0 + rx1) / 2, (ry0 + ry1) / 2)
    for step_s, step_t, rng in etapes:
        _, sb, xb, yb = best
        for s in sb + step_s * np.arange(-rng, rng + 1):
            for tx in xb + step_t * np.arange(-rng, rng + 1):
                for ty in yb + step_t * np.arange(-rng, rng + 1):
                    v = _iou(ref, np.asarray(_warp(mim, s, cx, cy, tx, ty, size)) > 127)
                    if v > best[0]:
                        best = (v, s, tx, ty)
    return best, (cx, cy)


def cherche_angle(q, ref):
    """Angle (az, él, champ) du rendu dont la silhouette recouvre le mieux la photo : grille grossière à mi-résolution
    (calage par boîtes englobantes), puis calage fin des meilleurs candidats."""
    from PIL import Image
    R = rendu_a1()
    w2, h2 = W // 2, H // 2
    ref2 = np.asarray(Image.fromarray((ref * 255).astype(np.uint8)).resize((w2, h2), Image.NEAREST)) > 127
    cands = []
    for fov in (30.0, 45.0):
        for az in range(5, 66, 5):  # trois-quarts avant gauche, comme toutes les photos
            for el in range(0, 31, 3):
                m, _ = masque_modele(q, R.Cam(az, el, fov), w2, h2)
                if not m.any():
                    continue
                (v, *_), _ = cale(ref2, m, etapes=())
                cands.append((v, az, el, fov))
    cands.sort(reverse=True)
    best = None
    for _, az, el, fov in cands[:4]:
        for daz in (-2.5, 0, 2.5):
            for de in (-1.5, 0, 1.5):
                m, _ = masque_modele(q, R.Cam(az + daz, max(0.0, el + de), fov), w2, h2)
                (v, *_), _ = cale(ref2, m, etapes=((0.02, 3, 2), (0.008, 1, 2)))
                if best is None or v > best[0]:
                    best = (v, az + daz, max(0.0, el + de), fov)
    return best


# ---------------------------------------------------------------- mesures
def luma(a):
    return a @ np.array([0.299, 0.587, 0.114])


def saturation(a):
    """Saturation TSL (0..1) : (max - min) / (1 - |max + min - 1|), nulle pour le noir et le blanc purs."""
    c = a / 255.0
    mx, mn = c.max(-1), c.min(-1)
    den = 1 - np.abs(mx + mn - 1)
    return np.where(den > 1e-3, (mx - mn) / np.maximum(den, 1e-3), 0.0)


def photo_de(ref_dir, mid):
    f = sorted(glob.glob(os.path.join(ref_dir, "*_%s.png" % mid)) + glob.glob(os.path.join(ref_dir, "%s.png" % mid)))
    if not f:
        raise FileNotFoundError("pas de photo pour %s dans %s" % (mid, ref_dir))
    return f[0]


def mesure(mid, ref_dir, cap=None, out=None, angle=None):
    """Mesures par zone (dict) pour une monture ; écrit la planche teinte_<id>.png si out."""
    from PIL import Image
    R = rendu_a1()
    q, tex, zq = charge(mid)
    ref, photo = masque_photo(photo_de(ref_dir, mid))
    if angle is None:
        v0, az, el, fov = cherche_angle(q, ref)
    else:
        az, el, fov = angle
    cam = R.Cam(az, el, fov)
    mine, scale = masque_modele(q, cam, W, H)
    (iou, s, tx, ty), (cx, cy) = cale(ref, mine)
    im, buf = R.render(q, tex, W, H, cam, scale=scale, ss=2, bloom=False, shadow=False, bg=False, mc_light=True,
                       mc_yaw=cap, ret_buf=True)
    zid = np.array([ZONES.index(z) + 1 if z else 0 for z in zq] + [0], np.uint8)  # -1 (fond) -> 0
    zones = zid[buf["quad"]]
    zw = np.asarray(_warp(Image.fromarray(zones), s, cx, cy, tx, ty, (W, H)))
    jeu = np.asarray(_warp(im, s, cx, cy, tx, ty, (W, H))).astype(float)
    Ls_p, Ss_p = luma(photo), saturation(photo)
    Ls_j, Ss_j = luma(jeu), saturation(jeu)
    res = {"photo": os.path.basename(photo_de(ref_dir, mid)), "angle": [az, el, fov], "iou": round(float(iou), 3),
           "cap": "moyenne" if cap is None else cap, "zones": {}}
    tous, tous9 = np.zeros((H, W), bool), np.zeros((H, W), bool)
    masques, masques9 = {}, {}
    for i, z in enumerate(ZONES, 1):
        masques[z] = _morpho(zw == i, 5, "min") & ref
        masques9[z] = _morpho(zw == i, 9, "min") & ref  # contrôle : intérieur plus profond
        tous |= masques[z]
        tous9 |= masques9[z]
    masques["tout"], masques9["tout"] = tous, tous9
    n_tot = max(1, int(tous.sum()))

    def gains(m):
        pL, pS, jL, jS = (float(x[m].mean()) for x in (Ls_p, Ss_p, Ls_j, Ss_j))
        return pL, pS, jL, jS, pL / max(jL, 1), pS / max(jS, 1e-3)

    for z in ZONES + ("tout",):
        m = masques[z]
        n = int(m.sum())
        if n < 150:
            continue
        pL, pS, jL, jS, gL, gS = gains(m)
        # stable : la mesure tient quand on n'en garde que l'intérieur (pièces fines ou mal calées sinon)
        stable = False
        if masques9[z].sum() >= 150:
            _, _, _, _, gL9, gS9 = gains(masques9[z])
            stable = abs(gL9 - gL) <= 0.1 and abs(gS9 - gS) <= 0.15
        res["zones"][z] = {"px": round(100.0 * n / n_tot, 1), "photo_L": round(pL, 1), "jeu_L": round(jL, 1),
                           "photo_S": round(pS, 3), "jeu_S": round(jS, 3), "gain_L": round(gL, 2),
                           "gain_S": round(gS, 2), "stable": stable}
    masques.pop("tout")
    if out:
        planche(mid, out, photo, ref, jeu, zw, masques, res)
    return res


COUL = {"corps": (200, 120, 60), "tete": (230, 210, 80), "pattes": (90, 160, 230), "selle": (200, 70, 160),
        "metal": (150, 230, 150)}


def planche(mid, out, photo, ref, jeu, zw, masques, res):
    from PIL import Image, ImageDraw
    a = photo.copy()
    edge = ref ^ _morpho(ref, 3, "min")
    a[edge] = (255, 40, 40)
    b = np.where((zw > 0)[..., None], jeu, 30.0)
    c = np.full((H, W, 3), 30.0)
    for z, m in masques.items():
        c[m] = COUL[z]
    sheet = Image.new("RGB", (3 * W, H + 22), (30, 30, 30))
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except OSError:
        font = None
    for i, x in enumerate((a, b, c)):
        sheet.paste(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)), (i * W, 22))
    dr = ImageDraw.Draw(sheet)
    dr.text((6, 5), "%s : photo (contour rouge) | rendu jeu calé (cap %s) | zones mesurées   IoU %.3f  az %g él %g champ %g"
            % (mid, res["cap"], res["iou"], *res["angle"]), fill=(255, 255, 255), font=font)
    x = 2 * W + 6
    for z in ZONES:
        dr.rectangle([x, 24, x + 10, 34], fill=COUL[z])
        dr.text((x + 14, 22), NOMS[z], fill=(255, 255, 255), font=font)
        x += 14 + 7 * len(NOMS[z]) + 10
    sheet.save(os.path.join(out, "teinte_%s.png" % mid))


def tableau(tout):
    """Tableau Markdown ; * : mesure instable (pièces fines ou mal calées), à ne pas appliquer telle quelle."""
    lignes = ["| monture | IoU | zone | px % | luma photo | luma jeu | gain luma | sat. photo | sat. jeu | gain sat. |",
              "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for mid, r in tout.items():
        for z in ZONES + ("tout",):
            v = r["zones"].get(z)
            if v is None:
                continue
            lignes.append("| %s | %.2f | %s%s | %.0f | %.0f | %.0f | %.2f | %.2f | %.2f | %.2f |" % (
                mid, r["iou"], NOMS[z], "" if v.get("stable", True) else " *", v["px"], v["photo_L"], v["jeu_L"],
                v["gain_L"], v["photo_S"], v["jeu_S"], v["gain_S"]))
    return "\n".join(lignes) + "\n"


TOUTES = ["cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "ours_mecanique", "raptor_mecanique", "smilodon_vapeur",
          "coureur_vapeur", "triceratops_mecanique", "chameau_vapeur", "tortue_mecanique", "charrette_voyage",
          "chariot_bache", "diligence_imperiale", "chariot_grue", "fourgon_blinde", "locomobile", "moto_vapeur",
          "chariot_marchand", "traineau_mecanique", "chariot_voile"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ids", nargs="+", help="ids des montures, ou « tous »")
    ap.add_argument("--ref", required=True, help="dossier des photos de référence (NN_<id>.png ou <id>.png)")
    ap.add_argument("--out", default=".", help="dossier des sorties")
    ap.add_argument("--angles", help="teinte_jeu.json dont reprendre les angles (pas de recherche)")
    ap.add_argument("--cap", default="moyenne", help="cap de la monture pour l'éclairage : « moyenne » ou des degrés (0 = "
                                                     "cap des captures du gametest)")
    args = ap.parse_args()
    ids = TOUTES if args.ids == ["tous"] else args.ids
    cap = None if args.cap == "moyenne" else float(args.cap)
    os.makedirs(args.out, exist_ok=True)
    jp = os.path.join(args.out, "teinte_jeu.json")
    tout = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else {}
    angles = json.load(open(args.angles, encoding="utf-8")) if args.angles else {}
    for mid in ids:
        tout[mid] = mesure(mid, args.ref, cap, args.out, angle=angles.get(mid, {}).get("angle"))
        z = tout[mid]["zones"].get("tout", {})
        print("%-22s IoU %.3f  az %g él %g champ %g  ensemble : gain luma %s, gain sat. %s" % (
            mid, tout[mid]["iou"], *tout[mid]["angle"], z.get("gain_L"), z.get("gain_S")), flush=True)
    tout = {k: tout[k] for k in TOUTES + sorted(set(tout) - set(TOUTES)) if k in tout}
    json.dump(tout, open(jp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(os.path.join(args.out, "teinte_jeu.md"), "w", encoding="utf-8") as f:
        f.write(tableau(tout))


if __name__ == "__main__":
    main()
