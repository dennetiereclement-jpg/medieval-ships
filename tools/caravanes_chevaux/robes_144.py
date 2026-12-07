#!/usr/bin/env python3
"""Robes au choix du cheval de secours (1.44.0) : deux robes de plus et les calques des marques, à nous.

    python3 tools/caravanes_chevaux/robes_144.py

Écrit, dans la disposition UV du cheval de secours (celle de cheval_secours.py, vérifiée contre le .bbmodel livré) :

  textures/entity/caravane_cheval_pie.png           robe pie (bai à grandes plages blanches)
  textures/entity/caravane_cheval_palomino.png      robe palomino (doré, crins lavés)
  textures/entity/caravane_cheval_marques_<m>.png   calques transparents des marques, posés par-dessus la robe :
      balzanes  balzanes hautes aux quatre membres et liste en tête
      plages    grandes plages blanches
      neige     petites taches blanches (neigé)
      mouchete  petites taches sombres (moucheté)

Mêmes principes que les huit robes de cheval_secours.py : chaque texel prend la couleur de son point sur le cheval au
repos (peinture 3D), bruit stable par texel, graines fixes (deux générations donnent les mêmes fichiers). Rien n'est
repris d'un autre mod ni du jeu : les robes et marques vanilla ne servent qu'au cheval provisoire intégré au code, qui
les référence à l'exécution.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cheval_secours as cs  # noqa: E402
import chevlib as cl  # noqa: E402

BLANC = np.array((234, 230, 222), float)
VIDE = np.array((-1.0, -1.0, -1.0))

cs.ROBE["palomino"] = dict(corps=(206, 158, 82), crin=(240, 232, 206), jambe=(188, 142, 76), museau=(126, 96, 70),
                           sabot=(92, 78, 62), balzane=None, liste="liste")


def _taches(P, echelle, graine):
    """Bruit lisse 3D (somme de sinus déphasés) : grandes formes stables sur le cheval au repos."""
    x, y, z = P
    a = math.sin(x * 0.31 * echelle + 1.7 + graine) * math.sin(y * 0.37 * echelle + 0.4) * math.cos(z * 0.52 * echelle + 2.1 + graine)
    b = math.sin(x * 0.67 * echelle + 0.3) * math.sin(y * 0.59 * echelle + 2.6 + graine) * math.sin(z * 0.83 * echelle + 0.9)
    return a + 0.45 * b


def _plage(part, P, n):
    """Grandes plages blanches (pie) : sur le corps, l'encolure, la croupe et le haut des membres, jamais les crins."""
    if part not in ("corps", "tete", "jambe", "oreille"):
        return False
    x, y, z = P
    v = _taches(P, 1.0, 0.0)
    if part == "jambe":
        v += 0.25          # les membres plus souvent blancs
    if part == "tete":
        v -= 0.2
    return v > 0.22


def _point(P, taille, graine, densite):
    """Petites taches : une cellule 3D sur `taille` px en porte une avec la probabilité `densite`, rondes au centre."""
    q = np.asarray(P) / taille
    c = np.floor(q)
    h = cs._hash(c, graine)
    if h > densite:
        return False
    centre = c + 0.5 + 0.3 * (np.array([cs._hash(c, graine + 1), cs._hash(c, graine + 2), cs._hash(c, graine + 3)]) - 0.5)
    return np.linalg.norm(q - centre) < 0.42


def robe_pie(robe, part, P, n, rng):
    base = cs.couleur_orig("bai", part, P, n, rng)
    if _plage(part, P, n):
        return BLANC * (0.93 + 0.08 * rng.uniform()) * (0.82 if n[1] < -0.5 else 1.0)
    return base


def marque(nom):
    def f(robe, part, P, n, rng):
        x, y, z = P
        if part in ("oeil", "sabot", "crin"):
            return VIDE
        if nom == "balzanes":
            if (part == "jambe" or part == "corps") and y < 7.2:
                return BLANC * (0.94 + 0.08 * rng.uniform())
            if part in ("tete", "museau"):
                c = cs.couleur_orig("_balzanes", part, P, n, rng)
                return c if c[0] > 200 else VIDE
            return VIDE
        if nom == "plages":
            return BLANC * (0.93 + 0.08 * rng.uniform()) if _plage(part, P, n) else VIDE
        if nom == "neige":
            if part in ("corps", "tete") and y > 10 and _point(P, 1.6, 11, 0.16):
                return BLANC * (0.92 + 0.08 * rng.uniform())
            return VIDE
        if nom == "mouchete":
            if part in ("corps", "tete", "oreille") and y > 9 and _point(P, 1.5, 23, 0.14):
                return np.array((46, 34, 28), float) * (0.9 + 0.2 * rng.uniform())
            return VIDE
        raise ValueError(nom)
    return f


# une « robe » qui ne garde que la liste blanche de la tête (le reste est remplacé par VIDE dans marque())
cs.ROBE["_balzanes"] = dict(corps=(0, 0, 0), crin=(0, 0, 0), jambe=(0, 0, 0), museau=(0, 0, 0), sabot=(0, 0, 0),
                            balzane=None, liste="liste")


def peindre(m, atlas, cle, fn):
    cs.couleur = fn
    try:
        return cs.paint(m, atlas, cle)
    finally:
        cs.couleur = cs.couleur_orig


def verifier_uv(m):
    """Les UV recalculées doivent être celles du .bbmodel livré (sinon les calques ne tomberaient pas juste)."""
    path = os.path.join(cl.ASSETS, "models/entity/caravane_cheval.bbmodel")
    with open(path, encoding="utf-8") as f:
        livre = json.load(f)
    uv_livre = {(e["name"], k): tuple(v.get("uv", ())) for e in livre["elements"] for k, v in e["faces"].items()}
    ecarts = 0
    for e in m.elements:
        for k, v in e["faces"].items():
            a, b = tuple(v.get("uv", ())), uv_livre.get((e["name"], k))
            if b is None or any(abs(p - q) > 1e-6 for p, q in zip(a, b)):
                ecarts += 1
    if ecarts:
        raise SystemExit("disposition UV différente du .bbmodel livré (%d faces) : régénérez d'abord cheval_secours.py" % ecarts)


def main():
    from PIL import Image
    cs.couleur_orig = cs.couleur
    atlas = cs.FaceAtlas()
    cs.build(atlas)
    atlas.pack()
    m = cs.build(atlas)
    verifier_uv(m)
    sorties = {
        "caravane_cheval_pie": peindre(m, atlas, "pie", robe_pie),
        "caravane_cheval_palomino": peindre(m, atlas, "palomino", cs.couleur_orig),
    }
    for nom in ("balzanes", "plages", "neige", "mouchete"):
        img = peindre(m, atlas, "marque_" + nom, marque(nom))
        vide = img[..., 0] < 0
        img[vide] = 0
        sorties["caravane_cheval_marques_" + nom] = img
    for nom, img in sorties.items():
        out = os.path.join(cl.ASSETS, "textures/entity/%s.png" % nom)
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out)
        opaque = int((img[..., 3] > 0).sum())
        print("%s : %dx%d, %d texels peints" % (nom, img.shape[1], img.shape[0], opaque))


if __name__ == "__main__":
    main()
