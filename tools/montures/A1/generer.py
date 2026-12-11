#!/usr/bin/env python3
"""Génère les cinq animaux de l'équipe A1 (1.50.0) : .bbmodel, texture, icône 32 × 32, fiche JSON ; et, avec --rendus,
les planches de comparaison et de poses extrêmes (hors dépôt, dans le dossier donné).

    python3 tools/montures/A1/generer.py [ids...] [--rendus DOSSIER] [--verif]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montlib  # noqa: E402
import rendu  # noqa: E402
import cheval  # noqa: E402

ANIMAUX = {"cheval_mecanique": cheval}
for _mod in ("sanglier", "loup", "ours", "raptor"):
    try:
        _m = __import__(_mod)
        ANIMAUX[_m.ID] = _m
    except ImportError:
        pass
ORDRE = ["cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "ours_mecanique", "raptor_mecanique"]
REF = {i: "%02d_%s.png" % (k + 1, i) for k, i in enumerate(ORDRE)}


def icone(d, tex, ident, az=18, el=9):
    """Icône 32 × 32 : rendu de trois quarts sur fond transparent, échantillonné au plus proche (pixel art net), lueurs
    ravivées, contraste rehaussé, contour sombre pour la lisibilité."""
    q = rendu.mesh(d)
    cam = rendu.Cam(az, el, 24)
    scale = rendu.fit(q, cam, 90, 90, margin=0.04)
    rgb, glow = rendu.render(q, tex, 90, 90, cam, scale=scale, ss=1, bloom=False, shadow=False, bg=False, ret_glow=True)
    white = np.full_like(tex, 255.0)
    white[..., 3] = tex[..., 3]
    mask = rendu.render(q, white, 90, 90, cam, scale=scale, ss=1, bloom=False, shadow=False, bg=False, light=(0, 1, 0))
    a = np.array(rgb).astype(float)[1::3, 1::3][:30, :30]
    g = np.array(glow).astype(float)[1::3, 1::3][:30, :30]
    al = np.array(mask.convert("L")).astype(float)[1::3, 1::3][:30, :30] > 8
    out = np.zeros((32, 32, 4))
    rgbs = np.clip((a - 110) * 1.25 + 125, 0, 255)
    lit = g.max(-1) > 40
    rgbs[lit] = np.clip(g[lit] * 1.1 + 30, 0, 255)
    out[1:31, 1:31, :3] = rgbs
    out[1:31, 1:31, 3] = np.where(al, 255, 0)
    inside = out[..., 3] > 0
    edge = np.zeros_like(inside)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= np.roll(np.roll(inside, dy, 0), dx, 1)
    edge &= ~inside
    out[edge] = (30, 24, 20, 255)
    out[~(inside | edge)] = 0
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    p = os.path.join(montlib.ASSETS, "textures/item/montures/%s.png" % ident)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)
    montlib._opt(p)
    return p


def fiche(spec):
    p = os.path.join(montlib.DATA, "montures/%s.json" % spec["id"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p


def generer(ident, rendus=None, verif=False):
    mod = ANIMAUX[ident]
    m = mod.build()
    mp, tp = m.write()
    d, tex = rendu.load(mp)
    ip = icone(d, tex, ident, *getattr(mod, "ICONE", (18, 9)))
    spec = dict(mod.SPEC)
    fp = fiche(spec)
    st = m.stats()
    print("%-20s %s" % (ident, st))
    if rendus:
        os.makedirs(rendus, exist_ok=True)
        ref = os.path.join(rendus, "..", "..", "ref150", REF[ident])
        ref = os.path.abspath(ref)
        rendu.comparaison(d, tex, ref, os.path.join(rendus, "comparaison_%s.png" % ident),
                          "%s : référence et modèle (%d cubes)" % (ident, st["cubes"]))
        if hasattr(mod, "POSES"):
            poses = mod.POSES
        else:
            import verif as V  # noqa: E402
            poses = V.poses_pour(d)
        rendu.poses_extremes(d, tex, os.path.join(rendus, "poses_%s.png" % ident), "%s : poses extrêmes" % ident, poses)
        ic = Image.open(ip).convert("RGBA")
        bgi = Image.new("RGBA", (32, 32), (139, 139, 139, 255))
        bgi.alpha_composite(ic)
        bgi.resize((256, 256), Image.NEAREST).save(os.path.join(rendus, "icone_%s_x8.png" % ident))
    if verif:
        import verif as V  # noqa: E402
        V.rapport(d, m)
        cav = V.cavalier(d)
        print("  %-26s %s" % ("cavalier à seat_0", "ok" if not cav else "%d : %s" % (len(cav), cav[:6])))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--rendus")
    ap.add_argument("--verif", action="store_true")
    a = ap.parse_args()
    ids = a.ids or [i for i in ORDRE if i in ANIMAUX]
    for i in ids:
        generer(i, a.rendus, a.verif)


if __name__ == "__main__":
    main()
