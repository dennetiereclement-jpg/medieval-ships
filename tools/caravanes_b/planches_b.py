"""planches_b.py [id ...] : planche d'ensemble des caravanes 6 a 10 cote a cote, <OUT>/caravanes_6_10_planche.png.

Lit les modeles d'apercu <OUT>/caravane_<id>_apercu.bbmodel (ecrits par chaque generateur, avec l'apercu des pieces
rapportees et l'atlas en base64) ; une colonne par caravane : profil gauche (meme echelle pour toutes), 3/4 avant
gauche, 3/4 arriere droit. Les caravanes dont l'apercu manque sont sautees.

    CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py

1.43 : porte arriere animee et interieur.

    CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py interieur [id ...]
        <OUT>/caravane_<id>_porte_interieur.png : vue de pilotage (derriere, 27 degres) porte fermee puis ouverte
        (angle de "doors" du descripteur), 3/4 arriere haut porte ouverte, arriere a hauteur d'homme (l'interieur
        par la porte ouverte), coupe de dessus avec les quatre passagers (gabarits), vues depuis les places
        assises (yeux a y du siege + 1) vers l'allee, l'avant et l'arriere ; puis les controles : balayage de la
        porte de 0 a l'angle (rien ne la traverse) et volumes des passagers (rien dedans), ecrits sur la planche et
        dans la console.
    CARAVANES_B_OUT=<dossier> CARAVANES_B_AVANT=<dossier des apercus d'avant> python3 tools/caravanes_b/planches_b.py \
        avant_apres [id ...]
        <OUT>/caravane_<id>_avant_apres.png : memes vues avant / apres (+ flancs gauche et droit, avant de
        l'habitacle).

1.44 : controle des objets flottants (dans la planche interieur, ou seul) :

    CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py flottants [id ...]
        elements et pieces rapportees qui ne touchent pas la masse de la caravane (composantes connexes du graphe
        « se touchent a 3,5 cm pres » : le resolveur tient les plans decoupes a 1/32 bloc des faces voisines), hors la
        plus grande ; zero attendu.

1.45 : niveau de detail.

    CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py lod [id ...]
        <OUT>/caravane_<id>_lod.png : modele complet (apercu, pieces rapportees comprises, sans l'interieur que le
        moteur ne dessine pas dehors porte fermee) / LOD (<OUT>/caravane_<id>_lod.bbmodel + les pieces rapportees
        exterieures) / ecart, vus a 30 et 20 blocs a la densite de pixels d'un ecran 1080p (champ vertical 70 degres),
        agrandis x2 ; ecart moyen et part des pixels qui changent.
"""
import base64
import math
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


# ================================================================ 1.43 : porte et interieur
def load_desc(cid):
    p = os.path.join(cl.ASSETS, "caravanes", "caravane_%s.json" % cid)
    return json.load(open(p)) if os.path.exists(p) else {}


def door_rots(desc, k=1.0):
    """Rotations d'os de la porte ouverte (fraction k de l'angle) d'apres l'entree doors du descripteur."""
    rots = {}
    for d in desc.get("doors", ()):
        r = [0.0, 0.0, 0.0]
        r["xyz".index(d.get("axis", "y"))] = float(d["angle"]) * k
        rots[d["bone"]] = r
    return rots


def pilot_cam(desc, W, H, elev=26.565, yaw=180.0, dist=None):
    """Camera de pilotage approchee (VehicleFraming : derriere le point de visee, tan(elevation) = 0.5, champ
    vertical 70)."""
    f = np.array(desc.get("camera_focus", [0.0, 3.3, 0.67]), float)
    L, Wd, Hh = desc.get("dimensions", [9.0, 4.9, 4.9])
    d = dist or max(9.0, 0.95 * L + 0.9)
    a, e = math.radians(yaw), math.radians(elev)
    eye = f + d * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(eye=tuple(eye), target=tuple(f), fov=70.0)


def seat_eye(seat, look):
    """Oeil d'un joueur assis (y du siege + 1, un peu en avant de la tete) et point vise : look = 'allee', 'avant',
    'arriere'."""
    (sx, sy, sz), yaw = seat["pos"], seat["yaw"]
    s = -1.0 if abs(yaw - 90.0) < 1 else 1.0
    eye = np.array([sx + s * 0.18, sy + 1.0, sz])
    tg = {"allee": eye + np.array([s, -0.28, 0.0]), "avant": eye + np.array([s * 0.35, -0.18, 1.0]),
          "arriere": eye + np.array([s * 0.35, -0.18, -1.0])}[look]
    return dict(eye=tuple(eye), target=tuple(tg))


def checks(model, desc, base_model=None, step=5.0):
    """Controles 1.43 : (1) balayage de chaque porte de 0 a son angle (pas de step degres) : elements de la porte
    contre tous les autres elements et les pieces rapportees ; (2) volumes des quatre passagers contre les elements
    et les pieces (hors banquettes et coussins sous l'assise). Si base_model est donne (modele 1.42), seules les
    intersections NOUVELLES sont gardees pour (2). Renvoie une liste de lignes."""
    lines = []
    atts = desc.get("attachments") or []
    eps = 1.0 / 64
    doors = desc.get("doors", ())
    for d in doors:
        bone = d["bone"]
        hits = {}
        n = int(abs(d["angle"]) // step) + 1
        for i in range(n + 1):
            k = min(1.0, i * step / abs(d["angle"]))
            ob = cl.elem_obbs(model, door_rots({"doors": [d]}, k))
            mine = [o for o in ob if bone in o[1]]
            other = [o for o in ob if bone not in o[1] and "apercu_pieces" not in o[1]] + cl.att_obbs(atts)
            for a in mine:
                for b in other:
                    if np.linalg.norm(a[2] - b[2]) > np.linalg.norm(a[4]) + np.linalg.norm(b[4]):
                        continue
                    # noeud de penture centre sur l'axe : tourne sur place dans le gond / contre le chambranle
                    if "noeud" in a[0] and ("gond" in b[0] or "chamb" in b[0]):
                        continue
                    if cl.obb_overlap(a[2], a[3], a[4], b[2], b[3], b[4], eps):
                        hits.setdefault((a[0], b[0]), []).append(round(k * d["angle"], 1))
        if hits:
            for (a, b), angs in sorted(hits.items())[:12]:
                lines.append("PORTE %s : %s traverse %s a %s deg" % (bone, a, b, angs[:4]))
        else:
            lines.append("porte %s : balayage 0 -> %s deg sans traversee (pas %g deg)" % (bone, d["angle"], step))
    if not doors:
        lines.append("aucune porte (doors absent)")
    ob = [o for o in cl.elem_obbs(model) if "apercu_pieces" not in o[1]] + cl.att_obbs(atts)
    old = set()
    if base_model is not None:
        old = {o[0] for o in cl.elem_obbs(base_model)}
    bad = []
    for si, seat in enumerate(desc.get("seats", [])[1:], start=1):
        for nm, lo, hi in cl.seat_zones(seat):
            lo, hi = np.array(lo), np.array(hi)
            c, h = (lo + hi) / 2, (hi - lo) / 2
            for o in ob:
                if o[0] in old:
                    continue
                if cl.obb_overlap(c, np.eye(3), h, o[2], o[3], o[4], eps):
                    bad.append("PASSAGER %d (%s) : %s" % (si, nm, o[0]))
    lines += bad[:16] if bad else ["passagers 1-4 : volumes libres (jambes, buste, tete)"]
    return lines


def flottants(model, atts, tol=0.035):
    """1.44 : groupes d'elements (et de pieces rapportees) qui ne touchent pas la masse principale de la caravane :
    composantes connexes du graphe « boites orientees a moins de tol l'une de l'autre », hors la plus grande. Renvoie
    une liste de listes de noms (vide = rien ne flotte). Une piece suspendue (hang) tient a son crochet par la chaine
    que le jeu dessine (comptee ici comme une tige de 4 cm), une lanterne posee par son socle ; les vitres (glow_*vitre*) sont tenues dans leur
    encadrement (leur contour est celui du jour du chambranle), on ne les compte pas."""
    ob = [o for o in cl.elem_obbs(model) if "apercu_pieces" not in o[1]
          and not (o[0].startswith("glow_") and "vitre" in o[0])] + cl.att_obbs(atts)
    for i, a in enumerate(atts):
        it = (a.get("item") or a.get("fallback") or "").split(":")[-1]
        if it.endswith("lantern") and not a.get("hang") and a.get("block", True):
            # lanterne posee : son socle est au bas du bloc (l'apercu dessine la lanterne suspendue, 1 px plus haut)
            p, sc = a["pos"], a.get("scale", 1.0)
            base = np.array([-p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])
            ob.append(("socle_%d" % i, ["socle"], base + np.array([0.0, sc / 32.0, 0.0]), np.eye(3),
                       np.array([0.18 * sc, sc / 32.0, 0.18 * sc])))
        if a.get("hang") and a.get("chain"):
            p = a["pos"]
            hook = np.array([-p[0] / 16.0, p[1] / 16.0, -p[2] / 16.0])
            L = a["chain"] / 16.0 + 0.02
            ob.append(("chaine_%d" % i, ["chaine"], hook - np.array([0.0, L / 2 - 0.01, 0.0]), np.eye(3),
                       np.array([0.02, L / 2, 0.02])))
    n = len(ob)
    C = np.array([o[2] for o in ob], float)
    R = np.array([np.linalg.norm(o[4]) for o in ob], float)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(n - 1):
        d = np.linalg.norm(C[i + 1:] - C[i], axis=1)
        for j in np.nonzero(d <= R[i + 1:] + R[i] + tol)[0] + i + 1:
            a, b = find(i), find(int(j))
            if a == b:
                continue
            if cl.obb_overlap(ob[i][2], ob[i][3], ob[i][4], ob[j][2], ob[j][3], ob[j][4], -tol):
                parent[a] = b
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(ob[i][0])
    gs = sorted(groups.values(), key=len, reverse=True)
    return gs[1:]


def flottants_lines(model, desc):
    gs = flottants(model, desc.get("attachments") or [])
    if not gs:
        return ["flottants : aucun (tout touche la caravane)"]
    return ["FLOTTANT : %s" % ", ".join(g[:6]) for g in gs[:12]]


def planche_interieur(cid, out_name=None):
    model, tex = load(cid)
    if model is None:
        print("pas d'apercu pour", cid)
        return None
    desc = load_desc(cid)
    seats = desc.get("seats", [])
    rots = door_rots(desc)
    W, H = 992, 600
    man = []
    for s in seats[1:]:
        man += cl.mannequin_quads(s)
    cut = 3.06

    def low(f):
        return f["corners"][:, 1].min() < cut and "apercu_pieces" not in f["chain"] or (
            "apercu_pieces" in f["chain"] and f["corners"][:, 1].max() < cut + 0.4)
    views = []
    views.append(("pilotage (derriere, 27 deg), porte fermee", cl.render_in(model, tex, W, H, **pilot_cam(desc, W, H))))
    views.append(("pilotage, porte ouverte %s" % [d["angle"] for d in desc.get("doors", ())],
                  cl.render_in(model, tex, W, H, rots=rots, **pilot_cam(desc, W, H))))
    views.append(("3/4 arriere droit haut, porte ouverte",
                  cl.render_in(model, tex, W, H, rots=rots, **cl.cam(model, -150.0, 30.0, fov=30, zoom=0.62))))
    zb = min(f["corners"][:, 2].min() for f in cl.DA.faces_of(model) if "caisse" in f["chain"])
    views.append(("arriere a hauteur d'homme : l'interieur par la porte ouverte",
                  cl.render_in(model, tex, W, H, eye=(-0.35, 2.35, zb - 2.2), target=(0.05, 2.1, 0.5), fov=58,
                               rots=rots)))
    views.append(("coupe de dessus (y < %.2f) avec les quatre passagers, porte ouverte" % cut,
                  cl.render_in(model, tex, W, H, eye=(0.0, 30.0, -0.55), target=(0.0, 0.0, -0.25), rots=rots,
                               keep=low, flats=man, ortho=cl.ortho_for(W, H, 5.0, 5.6) * 1.0)))
    others = lambda i: [q for j, s in enumerate(seats[1:], start=1) if j != i for q in cl.mannequin_quads(s)]  # noqa
    if len(seats) >= 5:
        views.append(("place 1 (gauche, arriere) : vers l'allee",
                      cl.render_in(model, tex, W, H, fov=78, flats=others(1), **seat_eye(seats[1], "allee"))))
        views.append(("place 2 (gauche, avant) : vers l'avant",
                      cl.render_in(model, tex, W, H, fov=78, flats=others(2), **seat_eye(seats[2], "avant"))))
        views.append(("place 4 (droite, avant) : vers l'arriere (porte fermee)",
                      cl.render_in(model, tex, W, H, fov=78, flats=others(4), **seat_eye(seats[4], "arriere"))))
    lines = checks(model, desc, base_model=load_avant(cid)[0]) + flottants_lines(model, desc)
    for ln in lines:
        print("  ", cid, ln)
    rows = (len(views) + 1) // 2
    hdr = 30 + 16 * len(lines)
    sh = Image.new("RGB", (8 + 2 * (W + 8), hdr + rows * (H + 8)), (18, 16, 22))
    dr = ImageDraw.Draw(sh)
    n_el = len([e for e in model["elements"] if not e["name"].startswith("apercu_")])
    dr.text((8, 6), "caravane_%s : porte arriere animee et interieur (1.43) ; %d elements ; doors=%s" % (
        cid, n_el, json.dumps(desc.get("doors"))), fill=(240, 230, 210))
    for i, ln in enumerate(lines):
        dr.text((8, 24 + 16 * i), ln, fill=(255, 140, 120) if ln.isupper() or ln.startswith(("PORTE", "PASSAGER",
                                                                                             "FLOTTANT"))
                else (170, 220, 170))
    for i, (t, im) in enumerate(views):
        x, y = 8 + (i % 2) * (W + 8), hdr + (i // 2) * (H + 8)
        sh.paste(im, (x, y))
        dr.text((x + 6, y + 4), t, fill=(235, 225, 200))
    out = os.path.join(cl.OUT, out_name or ("caravane_%s_porte_interieur.png" % cid))
    sh.save(out)
    print("planche:", out)
    return out


def load_avant(cid):
    d = os.environ.get("CARAVANES_B_AVANT")
    if not d:
        return None, None
    p = os.path.join(d, "caravane_%s_apercu.bbmodel" % cid)
    if not os.path.exists(p):
        return None, None
    model = json.load(open(p))
    src = model["textures"][0]["source"].split(",", 1)[1]
    tex = np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA"))
    return model, tex


def planche_avant_apres(cid):
    a_model, a_tex = load_avant(cid)
    b_model, b_tex = load(cid)
    if a_model is None or b_model is None:
        print("avant ou apres manquant pour", cid)
        return None
    desc = load_desc(cid)
    seats = desc.get("seats", [])
    W, H = 992, 560
    rows = []
    for t, fn in (
            ("pilotage (derriere, 27 deg)", lambda m, x, r: cl.render_in(m, x, W, H, rots=r, **pilot_cam(desc, W, H))),
            ("3/4 arriere droit haut", lambda m, x, r: cl.render_in(m, x, W, H, rots=r,
                                                                     **cl.cam(m, -150.0, 30.0, fov=30, zoom=0.62))),
            ("3/4 avant gauche", lambda m, x, r: cl.render_in(m, x, W, H, **cl.cam(m, 38.0, 16.0, fov=26, zoom=0.7))),
            ("place 4 (droite, avant) vers l'arriere", lambda m, x, r: cl.render_in(
                m, x, W, H, fov=78, flats=[q for s in seats[1:4] for q in cl.mannequin_quads(s)],
                **seat_eye(seats[4], "arriere"))),
            ("arriere a hauteur d'homme", lambda m, x, r: cl.render_in(m, x, W, H, eye=(-0.35, 2.35, -4.6),
                                                                        target=(0.05, 2.1, 0.5), fov=58, rots=r)),
            ("flanc gauche (porte laterale) a hauteur d'homme", lambda m, x, r: cl.render_in(
                m, x, W, H, eye=(5.2, 1.7, -0.2), target=(0.0, 1.3, -0.2), fov=50)),
            ("flanc droit (sous le plancher) a hauteur d'homme", lambda m, x, r: cl.render_in(
                m, x, W, H, eye=(-5.2, 1.4, 0.1), target=(0.0, 1.1, 0.0), fov=50)),
            ("place 1 (gauche, arriere) vers l'avant", lambda m, x, r: cl.render_in(
                m, x, W, H, fov=78, flats=[q for s in seats[2:5] for q in cl.mannequin_quads(s)],
                **seat_eye(seats[1], "avant")))):
        rows.append((t, fn(a_model, a_tex, {}), fn(b_model, b_tex, door_rots(desc))))
    sh = Image.new("RGB", (8 + 2 * (W + 8), 26 + len(rows) * (H + 8)), (18, 16, 22))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "caravane_%s : AVANT (a gauche) / APRES (porte ouverte quand elle existe)" % cid,
            fill=(240, 230, 210))
    for i, (t, a, b) in enumerate(rows):
        y = 26 + i * (H + 8)
        sh.paste(a, (8, y))
        sh.paste(b, (16 + W, y))
        dr.text((14, y + 4), "avant : " + t, fill=(235, 225, 200))
        dr.text((22 + W, y + 4), "apres : " + t, fill=(235, 225, 200))
    out = os.path.join(cl.OUT, "caravane_%s_avant_apres.png" % cid)
    sh.save(out)
    print("planche:", out)
    return out


# ================================================================ 1.45 : niveau de detail
def lod_view(full, lod, desc):
    """Modele LOD + les formes d'apercu des pieces rapportees exterieures (celles du modele d'apercu complet)."""
    atts = desc.get("attachments") or []

    def exterior(e):
        parts = e["name"].split("_")
        if not e["name"].startswith("apercu_") or len(parts) < 2 or not parts[1].isdigit():
            return False
        i = int(parts[1])
        return i < len(atts) and not atts[i].get("interior")
    extra = [e for e in full["elements"] if exterior(e)]
    view = dict(lod)
    view["elements"] = list(lod["elements"]) + extra
    view["outliner"] = list(lod["outliner"]) + [{"name": "apercu_pieces", "origin": [0, 0, 0], "rotation": [0, 0, 0],
                                                  "uuid": "apercu-lod", "children": [e["uuid"] for e in extra]}]
    return view


def exterior_view(full, desc):
    """Modele complet sans l'interieur (os interieur et pieces rapportees "interior") : ce que le moteur dessine
    quand la camera est dehors et la porte fermee, donc juste avant de basculer sur le LOD."""
    atts = desc.get("attachments") or []
    inner = set()

    def walk(g, inside):
        for c in g.get("children", []):
            if isinstance(c, dict):
                walk(c, inside or c["name"] == "interieur")
            elif inside:
                inner.add(c)
    walk({"children": full["outliner"]}, False)
    for e in full["elements"]:
        parts = e["name"].split("_")
        if e["name"].startswith("apercu_") and len(parts) > 1 and parts[1].isdigit() and int(parts[1]) < len(atts) \
                and atts[int(parts[1])].get("interior"):
            inner.add(e["uuid"])

    def prune(g):
        return dict(g, children=[prune(c) if isinstance(c, dict) else c for c in g.get("children", [])
                                 if isinstance(c, dict) or c not in inner])
    view = dict(full)
    view["elements"] = [e for e in full["elements"] if e["uuid"] not in inner]
    view["outliner"] = [prune(g) if isinstance(g, dict) else g for g in full["outliner"]
                        if isinstance(g, dict) or g not in inner]
    return view


def planche_lod(cid):
    full, tex = load(cid)
    p = os.path.join(cl.OUT, "caravane_%s_lod.bbmodel" % cid)
    if full is None or not os.path.exists(p):
        print("apercu ou LOD manquant pour", cid)
        return None
    desc = load_desc(cid)
    lod = json.load(open(p))
    view = lod_view(full, lod, desc)
    n_full = len(full["elements"]) - sum(1 for e in full["elements"] if e["name"].startswith("apercu_"))
    full = exterior_view(full, desc)
    pts = np.vstack([f["corners"] for f in cl.DA.faces_of(full)])
    c = (pts.min(0) + pts.max(0)) / 2
    W, H = 400, 240
    rows, stats = [], []
    fov = 2 * math.degrees(math.atan(H * math.tan(math.radians(35)) / 1080))     # densite d'un ecran 1080p a 70 deg
    for dist in (30.0, 20.0):
        for t, yaw, pitch in (("3/4 avant gauche", 38.0, 12.0), ("profil droit", -90.0, 6.0),
                              ("3/4 arriere droit", -140.0, 14.0)):
            a, e = math.radians(yaw), math.radians(pitch)
            eye = c + dist * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
            ra = np.asarray(cl.render_in(full, tex, W, H, eye=tuple(eye), target=tuple(c), fov=fov)).astype(int)
            rb = np.asarray(cl.render_in(view, tex, W, H, eye=tuple(eye), target=tuple(c), fov=fov)).astype(int)
            d = np.abs(ra - rb).max(axis=2)
            obj = (np.abs(ra - np.array([26, 24, 30])).max(axis=2) > 0) | (np.abs(rb - np.array([26, 24, 30])).max(
                axis=2) > 0)
            share = float((d[obj] > 40).mean()) if obj.any() else 0.0
            mean = float(d[obj].mean()) if obj.any() else 0.0
            heat = np.zeros_like(ra)
            heat[..., 0] = np.clip(d * 3, 0, 255)
            heat[..., 1] = np.where(obj, 40, 0)
            heat[..., 2] = np.where(obj, 40, 0)
            label = "%s a %d blocs" % (t, dist)
            stats.append("%s : ecart moyen %.1f / 255, pixels changes (> 40) %.1f %%" % (label, mean, 100 * share))
            rows.append((label, [Image.fromarray(x.astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST)
                                 for x in (ra, rb, heat)]))
    sh = Image.new("RGB", (8 + 3 * (2 * W + 8), 26 + len(rows) * (2 * H + 8)), (18, 16, 22))
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), "caravane_%s : COMPLET (%d elements ; sans l'interieur, comme le moteur dehors porte fermee) / LOD "
            "(%d elements) / ECART (rouge), 1080p, champ 70 deg, x2" % (cid, n_full, len(lod["elements"])),
            fill=(240, 230, 210))
    for i, (t, ims) in enumerate(rows):
        y = 26 + i * (2 * H + 8)
        for k, im in enumerate(ims):
            sh.paste(im, (8 + k * (2 * W + 8), y))
        dr.text((14, y + 4), t + " - " + stats[i].split(" : ", 1)[1], fill=(235, 225, 200))
    out = os.path.join(cl.OUT, "caravane_%s_lod.png" % cid)
    sh.save(out)
    for ln in stats:
        print("  ", cid, ln)
    print("planche:", out)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["interieur"]:
        for c in sys.argv[2:] or IDS:
            planche_interieur(c)
    elif sys.argv[1:2] == ["avant_apres"]:
        for c in sys.argv[2:] or IDS:
            planche_avant_apres(c)
    elif sys.argv[1:2] == ["lod"]:
        for c in sys.argv[2:] or IDS:
            planche_lod(c)
    elif sys.argv[1:2] == ["flottants"]:
        for c in sys.argv[2:] or IDS:
            mdl, _tex = load(c)
            if mdl is None:
                print("pas d'apercu pour", c)
                continue
            for ln in flottants_lines(mdl, load_desc(c)):
                print("  ", c, ln)
    else:
        main()
