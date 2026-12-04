"""1.41.0 : STOCKS INTERACTIFS du groupe K (bataille_tas_boulets, bataille_stock_projectiles), edites EN PLACE.

Les generateurs du groupe K ne reproduisent plus exactement les modeles committes (1.40.1 : retip_pointes_1401.py) :
on garde donc la geometrie committee a l'identique et on se contente de REGROUPER chaque munition dans son propre os
(`stock_boulet_<n>` / `stock_fleche_<n>`, numerotes dans l'ordre ou elles disparaissent : le dessus et l'avant
d'abord, pour qu'un prefixe masque ne laisse jamais rien en l'air), puis d'ecrire le champ "stocks" des
descripteurs (contrat 1.41.0, section B) :
    "stocks": [{"ammo": "boulet"|"fleche", "box": [x0, y0, z0, x1, y1, z1], "bones": ["stock_boulet_0", ...]}]
box = zone cliquable (blocs, repere de la decoration) : la boite englobante des munitions et de leur support.
Controles : geometrie inchangee (memes elements), audit du groupe K (6 atlas pour l'objet V) a 0, et pour chaque
prefixe masque, chaque munition restante repose sur le sol, sur une piece fixe ou sur une munition restante.
Planche : <BATAILLE_OUT>/<objet>_stocks.png (100 %, 50 %, 0 %).
    python3 tools/bataille/stocks_141.py"""
import json
import os
import re
import sys
import uuid

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import batlib_k as bk  # noqa: E402
import preview as PV  # noqa: E402

OUT = os.environ.get("BATAILLE_OUT") or os.path.join(bk.SCRATCH, "out141")

# objet -> (V, zones [(munition, [(os, motif des elements)])]) ; ordre = ordre de disparition
BALL = r"^boulet_%s_\d+$"
BOLT = r"^(cut_)?%s(_.*)?$"
OBJ = {
    "tas_boulets": (False, [("boulet", [
        ("stock_boulet_0", BALL % "roule"),          # le boulet qui a roule au pied du plateau (devant)
        ("stock_boulet_1", BALL % 7), ("stock_boulet_2", BALL % 6),   # les deux du dessus
        ("stock_boulet_3", BALL % 5), ("stock_boulet_4", BALL % 3), ("stock_boulet_5", BALL % 1),   # rang avant
        ("stock_boulet_6", BALL % 4), ("stock_boulet_7", BALL % 2), ("stock_boulet_8", BALL % 0)])]),   # rang arriere
    "stock_projectiles": (True, [
        ("boulet", [("stock_boulet_0", BALL % 5),                     # le boulet du dessus
                    ("stock_boulet_1", BALL % 2), ("stock_boulet_2", BALL % 1), ("stock_boulet_3", BALL % 0),
                    ("stock_boulet_4", BALL % 4), ("stock_boulet_5", BALL % 3)]),
        ("fleche", [("stock_fleche_%d" % i, BOLT % ("fleche_%d" % k)) for i, k in enumerate((4, 3, 2, 1, 0))]),
        ("fleche", [("stock_fleche_%d" % (5 + i), BOLT % ("fleche_dressee_%d" % k)) for i, k in enumerate((2, 1, 0))])]),
}
# pieces de support incluses dans la zone cliquable (prefixes de noms d'elements)
SUPPORT = {("tas_boulets", 0): ("plateau",), ("stock_projectiles", 0): ("plateau",),
           ("stock_projectiles", 1): ("ratelier",), ("stock_projectiles", 2): ("caisse_fleches",)}


def el_corners(e):
    Rb = PV.rot_zyx(np.array(e.get("rotation", [0, 0, 0]), float))
    o = np.array(e["origin"], float)
    frm, to = np.array(e["from"], float), np.array(e["to"], float)
    pts = []
    for a in (frm[0], to[0]):
        for b in (frm[1], to[1]):
            for c in (frm[2], to[2]):
                q = o + Rb @ (np.array([a, b, c]) - o)
                pts.append((-q[0] / 16, q[1] / 16, -q[2] / 16))
    return np.array(pts)


def bb_point(p):
    return [round(-p[0] * 16, 4), round(p[1] * 16, 4), round(-p[2] * 16, 4)]


def group_bones(model, name, zones):
    """Regroupe les elements de chaque munition dans un os (enfant de l'os racine, a la place du premier element)."""
    els = {e["uuid"]: e for e in model["elements"]}
    root = model["outliner"][0]
    taken = set()
    out = []
    for ammo, bones in zones:
        for bone, pat in bones:
            rx = re.compile(pat)
            us = [u for u in root["children"] if isinstance(u, str) and rx.match(els[u]["name"])]
            assert us, (name, bone, pat)
            assert not (set(us) & taken), (name, bone)
            taken |= set(us)
            pts = np.vstack([el_corners(els[u]) for u in us])
            c = (pts.min(0) + pts.max(0)) / 2
            g = {"name": bone, "origin": bb_point(c), "color": 0,
                 "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, "medievalships/bataille_%s/s141/%s" % (name, bone))),
                 "export": True, "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                 "children": us}
            pos = root["children"].index(us[0])
            root["children"] = [x for x in root["children"] if not (isinstance(x, str) and x in us)]
            root["children"].insert(pos, g)
            out.append((ammo, bone, us))
    return out


def zone_box(model, name, zi, bones):
    els = {e["uuid"]: e for e in model["elements"]}
    pts = [el_corners(els[u]) for _b, us in bones for u in us]
    for e in model["elements"]:
        if any(e["name"].startswith(p) for p in SUPPORT.get((name, zi), ())):
            pts.append(el_corners(e))
    P = np.vstack(pts)
    lo, hi = P.min(0) - 0.05, P.max(0) + 0.05
    lo[1] = max(0.0, lo[1])
    return [round(float(x), 3) for x in (*lo, *hi)]


def hidden_model(model, hide):
    m2 = json.loads(json.dumps(model))
    drop = set()
    root = m2["outliner"][0]
    keep = []
    for c in root["children"]:
        if isinstance(c, dict) and c["name"] in hide:
            drop |= set(c["children"])
        else:
            keep.append(c)
    root["children"] = keep
    m2["elements"] = [e for e in m2["elements"] if e["uuid"] not in drop]
    return m2


def support_check(model, groups, zones):
    """Pour chaque zone et chaque prefixe masque : chaque munition restante touche le sol, une piece fixe ou une
    munition restante plus basse (boites englobantes : recouvrement en x-z et contact en hauteur)."""
    els = {e["uuid"]: e for e in model["elements"]}
    ammo_u = {u for _a, _b, us in groups for u in us}
    static = [el_corners(e) for e in model["elements"] if e["uuid"] not in ammo_u and not e["name"].startswith("cut_")]
    sbox = [(p.min(0), p.max(0)) for p in static]
    box = {b: (np.vstack([el_corners(els[u]) for u in us]).min(0), np.vstack([el_corners(els[u]) for u in us]).max(0))
           for _a, b, us in groups}
    order = [b for _a, b, _us in groups]
    probs = []
    for bones in zones:
        for h in range(len(bones) + 1):
            hide = set(bones[:h])
            for b in bones[h:]:
                lo, hi = box[b]
                if lo[1] < 0.03:
                    continue
                ok = False
                for (slo, shi) in sbox + [box[o] for o in order if o != b and o not in hide]:
                    if slo[0] < hi[0] and shi[0] > lo[0] and slo[2] < hi[2] and shi[2] > lo[2] \
                            and shi[1] >= lo[1] - 0.03 and slo[1] < lo[1]:
                        ok = True
                        break
                if not ok:
                    probs.append("%s en l'air quand %s masques" % (b, sorted(hide)))
    return probs


def render(model, tex, yaw, pitch, dist, target, W=440, H=330, fov=34):
    import math
    import doorlib_large as DL
    y, p = math.radians(yaw), math.radians(pitch)
    tg = np.array(target, float)
    eye = tg + dist * np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)])
    q = [(np.array(c), uv, g, 0) for c, uv, g, _ti in PV.build_mesh(model, {})]
    return DL.render(q, tex, W, H, eye=tuple(eye), target=tuple(tg), fov=fov, bg=(28, 26, 34))


def run():
    total = 0
    for name, (variant, zones) in OBJ.items():
        nm = "bataille_" + name
        mp = os.path.join(bk.ASSETS, "models/entity/%s.bbmodel" % nm)
        model = json.load(open(mp))
        if any(isinstance(c, dict) and c["name"].startswith("stock_") for c in model["outliner"][0]["children"]):
            print("%s : os stock_ deja presents, rien a faire" % nm)
            groups = []
            for c in model["outliner"][0]["children"]:
                if isinstance(c, dict) and c["name"].startswith("stock_"):
                    groups.append(("boulet" if "boulet" in c["name"] else "fleche", c["name"], c["children"]))
        else:
            before = sorted(json.dumps(e, sort_keys=True) for e in model["elements"])
            groups = group_bones(model, name, zones)
            assert sorted(json.dumps(e, sort_keys=True) for e in model["elements"]) == before
            with open(mp, "w") as f:
                json.dump(model, f, separators=(",", ":"))
            with open(os.path.join(bk.ROOT, "blockbench/%s.bbmodel" % nm), "w") as f:
                json.dump(model, f, indent=1)
        # descripteurs
        stocks = []
        k = 0
        for zi, (ammo, bones) in enumerate(zones):
            gb = [(b, us) for _a, b, us in groups[k:k + len(bones)]]
            k += len(bones)
            stocks.append({"ammo": ammo, "box": zone_box(model, name, zi, gb), "bones": [b for b, _us in gb]})
        keys = ["%s_%s" % (nm, c) for c in bk.COLORS] if variant else [nm]
        for key in keys:
            dp = os.path.join(bk.ASSETS, "bataille/%s.json" % key)
            desc = json.load(open(dp))
            desc["stocks"] = stocks
            with open(dp, "w") as f:
                json.dump(desc, f, indent=1)
        # controles
        cols = bk.COLORS if variant else ("rouge",)
        texs = {c: np.asarray(Image.open(os.path.join(bk.ASSETS, "textures/entity/bataille_k_%s.png" % c)).convert("RGBA"))
                for c in cols}
        rep = bk.audit(model, texs, verbose=False, max_cubes=400 if variant else 120, colors=cols)
        probs = support_check(model, groups, [s["bones"] for s in stocks])
        total += rep["defects"] + len(probs)
        print("%s : %d os de munition, zones %s | audit %d atlas DEFAUTS=%d | appuis %s" % (
            nm, len(groups), [(s["ammo"], len(s["bones"]), s["box"]) for s in stocks], len(cols), rep["defects"],
            probs or "ok"))
        # planche 100 / 50 / 0 %
        tex = texs["rouge"].astype(float)
        pts = np.vstack([el_corners(e) for e in model["elements"]])
        c = (pts.min(0) + pts.max(0)) / 2
        span = float(np.max(pts.max(0) - pts.min(0)))
        tiles = []
        for pct in (100, 50, 0):
            hide = set()
            for s in stocks:
                n = len(s["bones"])
                hide |= set(s["bones"][:n - int(round(n * pct / 100))])
            hm = hidden_model(model, hide)
            for yaw in (-28, 40):
                tiles.append(("%d %% (%s)" % (pct, "3/4 gauche" if yaw < 0 else "3/4 droite"),
                              render(hm, tex, yaw, 26, span * 1.55, (c[0], c[1] * 0.8, c[2]))))
        W, H = tiles[0][1].size
        sheet = Image.new("RGB", (2 * (W + 6) + 6, 3 * (H + 22) + 30), (16, 14, 18))
        dr = ImageDraw.Draw(sheet)
        dr.text((8, 6), "%s : stocks %s" % (nm, "; ".join("%s %s" % (s["ammo"], s["bones"]) for s in stocks))[:180],
                fill=(240, 230, 210))
        for i, (lab, im) in enumerate(tiles):
            x, y = 6 + (i % 2) * (W + 6), 30 + (i // 2) * (H + 22)
            sheet.paste(im, (x, y + 16))
            dr.text((x + 2, y + 1), lab, fill=(235, 225, 200))
        os.makedirs(OUT, exist_ok=True)
        out = os.path.join(OUT, "%s_stocks.png" % nm)
        sheet.save(out)
        print("planche:", out)
    print("STOCKS 1.41 : DEFAUTS TOTAUX = %d" % total)
    return total


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, "..", "doors"))
    run()
