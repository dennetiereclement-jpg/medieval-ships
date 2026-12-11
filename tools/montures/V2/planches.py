"""Planches de comparaison de l'équipe V2 (1.50.0) : la case de référence et notre rendu sous le même angle, puis les
vues de profil, de face, de dos, de dessus, de nuit et les poses extrêmes que le socle jouera.

    python3 tools/montures/V2/planches.py --ref <dossier des cases> --out <dossier> [id ...]

Les cases de référence ne sont pas dans le dépôt (images de l'utilisateur) : on donne leur dossier.
"""
import argparse
import importlib
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rendu as R  # noqa: E402

IDS = ["locomobile", "moto_vapeur", "chariot_marchand", "traineau_mecanique", "chariot_voile"]
NUM = {"locomobile": 16, "moto_vapeur": 17, "chariot_marchand": 18, "traineau_mecanique": 19, "chariot_voile": 20}
NOMS = {"locomobile": "Locomobile à vapeur", "moto_vapeur": "Moto à vapeur", "chariot_marchand": "Chariot marchand",
        "traineau_mecanique": "Traîneau mécanique", "chariot_voile": "Chariot à voile"}


def view_of(mod):
    """La vue de la case : œil à eye_h blocs, à dist blocs du centre, visant (cx, look_h, cz)."""
    v = mod.VUE
    c = v.get("center", (0, 0, 0))
    eye = R.cam2(v["az"], v["dist"], v["eye_h"], c)
    return eye, (c[0], v["look_h"], c[2]), v["fov"]


def comparison(mid, ref_dir, out_dir, W=520, H=654):
    mod = importlib.import_module(mid)
    model, tex = R.load(mid)
    q = R.mesh(model, getattr(mod, "POSE", {}))
    eye, target, fov = view_of(mod)
    im = R.render(q, tex, W, H, eye, target, fov=fov, scene=True, ss=2)
    ref = Image.open(os.path.join(ref_dir, "%02d_%s.png" % (NUM[mid], mid))).convert("RGBA").resize((W, H), Image.LANCZOS)
    sheet = Image.new("RGBA", (W * 2 + 12, H + 36), (24, 26, 32, 255))
    sheet.paste(ref, (0, 36))
    sheet.paste(im, (W + 12, 36))
    R.label(sheet, "#%d %s — référence" % (NUM[mid], NOMS[mid]), (10, 8))
    R.label(sheet, "rendu du modèle (.bbmodel + texture)", (W + 22, 8))
    p = os.path.join(out_dir, "comparaison_%s.png" % mid)
    sheet.convert("RGB").save(p)
    return p, im


def views(mid, out_dir):
    mod = importlib.import_module(mid)
    model, tex = R.load(mid)
    q = R.mesh(model, getattr(mod, "POSE", {}))
    v = mod.VUE
    c = v.get("center", (0, 0, 0))
    tgt = (c[0], v.get("mid_h", 1.4), c[2])
    d = v["dist"] * 0.8
    v = dict(v, el=12)
    tiles = []
    specs = [
        ("profil gauche", dict(eye=R.cam(0, 4, d, tgt), target=tgt, fov=v["fov"])),
        ("face (avant)", dict(eye=R.cam(90, 6, d, tgt), target=tgt, fov=v["fov"])),
        ("dos (arrière)", dict(eye=R.cam(-90, 10, d, tgt), target=tgt, fov=v["fov"])),
        ("trois-quarts arrière droit", dict(eye=R.cam(-140, 20, d, tgt), target=tgt, fov=v["fov"])),
        ("dessus", dict(eye=R.cam(30, 70, d * 1.05, tgt), target=tgt, fov=v["fov"])),
        ("de nuit", dict(eye=R.cam(v["az"], 14, d, tgt), target=tgt, fov=v["fov"], night=True)),
    ]
    for title, kw in specs:
        im = R.render(q, tex, 420, 340, scene=True, ss=2, **kw)
        R.label(im, title, (8, 6), size=14)
        tiles.append(im)
    extra = getattr(mod, "POSES_EXTREMES", None)
    if extra:
        for title, pose in extra:
            qq = R.mesh(model, pose)
            im = R.render(qq, tex, 420, 340, eye=R.cam(v["az"], v["el"] + 10, d, tgt), target=tgt, fov=v["fov"],
                          scene=True, ss=2)
            R.label(im, title, (8, 6), size=14)
            tiles.append(im)
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGBA", (420 * cols + 8 * (cols - 1), 340 * rows + 8 * (rows - 1)), (24, 26, 32, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * 428, (i // cols) * 348))
    p = os.path.join(out_dir, "vues_%s.png" % mid)
    sheet.convert("RGB").save(p)
    return p


def overview(out_dir, renders, ref_dir):
    W, H = 300, 377
    sheet = Image.new("RGBA", (W * 5 + 32, H * 2 + 60), (24, 26, 32, 255))
    for i, mid in enumerate(IDS):
        if mid not in renders:
            continue
        ref = Image.open(os.path.join(ref_dir, "%02d_%s.png" % (NUM[mid], mid))).convert("RGBA").resize((W, H))
        sheet.paste(ref, (i * (W + 8), 30))
        sheet.paste(renders[mid].resize((W, H), Image.LANCZOS), (i * (W + 8), H + 52))
        R.label(sheet, "#%d %s" % (NUM[mid], NOMS[mid]), (i * (W + 8) + 6, 6), size=14)
    R.label(sheet, "en haut : références ; en bas : nos modèles", (8, H + 32), size=14)
    p = os.path.join(out_dir, "planche_V2.png")
    sheet.convert("RGB").save(p)
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-views", action="store_true")
    ap.add_argument("ids", nargs="*")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ids = a.ids or IDS
    renders = {}
    for mid in ids:
        p, im = comparison(mid, a.ref, a.out)
        renders[mid] = im
        print(p)
        if not a.no_views:
            print(views(mid, a.out))
    if not a.ids:
        print(overview(a.out, renders, a.ref))
