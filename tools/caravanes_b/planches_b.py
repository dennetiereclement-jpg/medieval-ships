"""planches_b.py [id ...] : planche d'ensemble des caravanes 6 a 10 cote a cote, <OUT>/caravanes_6_10_planche.png.

Lit les modeles d'apercu <OUT>/caravane_<id>_apercu.bbmodel (ecrits par chaque generateur, avec l'apercu des pieces
rapportees et l'atlas en base64) ; une colonne par caravane : profil gauche (meme echelle pour toutes), 3/4 avant
gauche, 3/4 arriere droit. Les caravanes dont l'apercu manque sont sautees.

    CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py
"""
import base64
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carlib_b as cl  # noqa: E402

IDS = ["industrielle", "ruines", "corsaire", "archimage", "chasseur_dragons"]
CW, H1, H2 = 760, 520, 560


def load(cid):
    p = os.path.join(cl.OUT, "caravane_%s_apercu.bbmodel" % cid)
    if not os.path.exists(p):
        return None, None
    model = json.load(open(p))
    src = model["textures"][0]["source"].split(",", 1)[1]
    tex = np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA"))
    return model, tex


def main():
    ids = sys.argv[1:] or IDS
    cols = [(cid,) + load(cid) for cid in ids]
    cols = [c for c in cols if c[1] is not None]
    if not cols:
        print("aucun apercu dans", cl.OUT)
        return
    W = 8 + len(cols) * (CW + 8)
    sh = Image.new("RGB", (W, 30 + H1 + 8 + H2 + 8 + H2 + 8), (18, 16, 22))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 8), "Caravanes 6 a 10 : profil gauche (meme echelle), 3/4 avant gauche, 3/4 arriere droit",
            fill=(240, 230, 210))
    for i, (cid, model, tex) in enumerate(cols):
        x = 8 + i * (CW + 8)
        pts = np.vstack([f["corners"] for f in cl.DA.faces_of(model)])
        lo, hi = pts.min(0), pts.max(0)
        c = (lo + hi) / 2
        c[1] = 2.6
        prof = cl.render(model, tex, CW, H1, eye=(c[0] + 60, c[1], c[2]), target=tuple(c),
                         ortho=cl.ortho_for(CW, H1, 9.2, 5.6))
        q1 = cl.render(model, tex, CW, H2, **cl.cam(model, 38.0, 16.0, fov=26, zoom=0.74))
        q2 = cl.render(model, tex, CW, H2, **cl.cam(model, -140.0, 20.0, fov=26, zoom=0.74))
        for im, y in ((prof, 30), (q1, 30 + H1 + 8), (q2, 30 + H1 + 8 + H2 + 8)):
            sh.paste(im, (x, y))
        dr.text((x + 6, 34), "caravane_%s" % cid, fill=(235, 225, 200))
    os.makedirs(cl.OUT, exist_ok=True)
    out = os.path.join(cl.OUT, "caravanes_6_10_planche.png")
    sh.save(out)
    print("planche d'ensemble:", out)


if __name__ == "__main__":
    main()
