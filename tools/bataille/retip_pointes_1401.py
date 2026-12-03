"""1.40.1 : REMPLACE les pointes des modeles bataille committes (groupes e, k, h) par celles des bibliotheques
(pointes a facettes, fers en plans croises + douille octogonale + ligature, empennage a encoches + encoche), en
gardant TOUT le reste du modele a l'identique (les generateurs ne reproduisent plus exactement les modeles 1.39 /
1.40 : fix_rot departage par id(), quelques pieces bougent d'un demi-pixel et des jours reapparaissent).
Chaque nouvelle piece est calculee par la fonction de la bibliotheque sur le repere REEL de la piece porteuse
(fut, hampe, bouton) lu dans le .bbmodel committe. Puis : atlas du groupe (6 couleurs), texture embarquee, etendue des
descripteurs, icones, audit sur les 6 atlas, planche de comparaison.
    python3 tools/bataille/retip_pointes_1401.py e|k|h   (planches et copies "avant" dans $RETIP_OUT, par defaut build/retip ;
    les modeles "avant" sont ceux de la 1.40.0, a extraire de git dans $RETIP_OUT/ekh_before)"""
import base64
import importlib
import json
import os
import re
import sys
import uuid

import numpy as np

WT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, WT + "/tools/bataille")
sys.path.insert(0, WT + "/tools")
import preview as pv  # noqa: E402

SCR = os.environ.get("RETIP_OUT", os.path.join(WT, "build", "retip"))
BEFORE = SCR + "/ekh_before"
MM = np.diag([-1.0, 1.0, -1.0])

# objet -> (variante V, yaw, pitch, icon_yaw, icon_pitch, zoom, max_cubes, os requis)
OBJ = {
    "e": {"piquets_brises": (True, -10, 14, None, None, 0.8, 400), "tour_guet": (False, -32, 14, None, None, 1.0, 400),
          "obstacle_anticavalerie": (False, -8, 16, None, None, 0.8, 400),
          "pieu_incline": (False, -55, 16, None, None, 1.15, 120), "pieu_brise": (False, -30, 20, None, None, 1.15, 120)},
    "k": {"stock_projectiles": (True, -12, 18, None, None, 0.8, 400), "obstacles_siege": (False, -8, 16, None, None, 0.8, 400),
          "palissade_camp": (True, -10, 12, None, None, 0.8, 400), "drapeau_victoire": (True, -14, 12, None, None, 0.86, 400),
          "tas_boulets": (False, -25, 24, None, None, 0.8, 120), "panneau_palissade": (False, -18, 14, None, None, 0.8, 120),
          "pieu_defense": (False, -40, 16, None, None, 0.8, 120)},
    "h": {"tour_roulante": (True, 68, 15, 60, None, 0.86, 600), "tour_mobile": (True, 58, 14, 55, None, 0.86, 600),
          "echelle_militaire": (False, -38, 14, -40, 16, 1.25, 120)},
}
TIPMAT = {"piquets_brises": ("tip", 4), "obstacle_anticavalerie": ("tipg", 4), "pieu_incline": ("tip", 4),
          "pieu_brise": ("tip", 4), "obstacles_siege": ("tipg", 4), "pieu_defense": ("tipg", 4),
          "palissade_camp": ("tip", 8), "panneau_palissade": ("tip", 8)}


# noyaux pleins inscrits dans les pointes (invisibles) essayes dans l'ordre : aucun d'abord
CORES = (None,)
# jours d'echantillonnage de l'audit (la projection des pieces pleines change de cadre quand les gradins pleins des
# pointes disparaissent) : petites pieces voisines grossies de 1/32 comme le fait fix_holes (cailloux, mottes)
GROW = {}
# idem par petits deplacements (unites Blockbench, 1 = 1/16 de bloc) d'un caillou et d'une motte au pied de la
# premiere croix de l'obstacle : un jour d'echantillonnage entre les deux pieds de la croix
MOVE = {"obstacle_anticavalerie": (("caillou_6", -1.0, -1.0), ("motte_0", -1.0, 1.0))}


def move(model, moves):
    for name, dx, dz in moves:
        for e in model["elements"]:
            if e["name"] == name:
                for k, d in ((0, dx), (2, dz)):
                    e["from"][k] += d
                    e["to"][k] += d
                    e["origin"][k] += d


def grow(model, names):
    for e in model["elements"]:
        if e["name"] not in names:
            continue
        frm, to = list(e["from"]), list(e["to"])
        for k in range(3):
            lo, hi = min(frm[k], to[k]), max(frm[k], to[k])
            if not (k == 1 and abs(lo) < 1e-6 and not e.get("rotation")):
                lo -= 0.5
            hi += 0.5
            frm[k], to[k] = lo, hi
        e["from"], e["to"] = [round(x, 4) for x in frm], [round(x, 4) for x in to]


SMALL = re.compile(r"^(caillou|motte|pierre|cale|gravat|rock|noyau)")


def nudge_search(L, model, A, maxc, fixed=(), budget=300, partial=False):
    """Jours d'echantillonnage restants (audit rouge) : essaie des deplacements de 1/32 ou 1/16 (x, z) des petites
    pieces de sol (cailloux, mottes, pierres) les plus proches de chaque jour, une puis deux a la fois ; rend la liste
    des deplacements retenus (deja appliques au modele) ou None."""
    import copy
    import itertools
    tex = {"rouge": A.arr["rouge"]}
    rep = L.audit(model, tex, verbose=False, max_cubes=maxc, colors=("rouge",))
    if rep["defects"] == 0:
        return []
    if rep["coplanar"]:
        print("    recherche : paires coplanaires, pas de recherche", flush=True)
        return None
    spots = rep["per"]["rouge"]["holes"]
    faces = [f for f in L.DA.faces_of(model) if not L.DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    vol = {e["name"]: float(np.prod(np.abs(np.array(e["to"]) - np.array(e["from"])) / 16)) for e in model["elements"]}
    near = []
    for view, area, u, v in spots:
        d, r, up = L.FA.view_basis(L.FA.VIEW_DIRS[view])
        dist, dist2 = {}, {}
        for f in faces:
            if not SMALL.match(f["el"]):
                if vol.get(f["el"], 1) <= 0.012:
                    c = f["corners"]
                    X, Y = c @ r, c @ up
                    dd = float(np.hypot(max(X.min() - u, 0, u - X.max()), max(Y.min() - v, 0, v - Y.max())))
                    dist2[f["el"]] = min(dd, dist2.get(f["el"], 9))
                continue
            c = f["corners"]
            X, Y = c @ r, c @ up
            dd = float(np.hypot(max(X.min() - u, 0, u - X.max()), max(Y.min() - v, 0, v - Y.max())))
            dist[f["el"]] = min(dd, dist.get(f["el"], 9))
        near += [n for n, _d in sorted(dist.items(), key=lambda t: t[1])[:3]]
        near2 = [n for n, _d in sorted(dist2.items(), key=lambda t: t[1])[:2]]
        near += near2
        # pieces qui bordent le jour (hors pieux / poutres / futs porteurs et pieces des pointes) : cordes, caisses...
        border = set()
        for f in faces:
            c = f["corners"]
            X, Y = c @ r, c @ up
            if X.min() - 0.02 <= u <= X.max() + 0.02 and Y.min() - 0.02 <= v <= Y.max() + 0.02:
                border.add(f["el"])
        near += sorted(n for n in border if not re.match(r"^(pieu|poutre|fleche|hampe)", n))
    near = list(dict.fromkeys(near))[:9]
    steps = sorted([(dx, dz) for dx, dz in itertools.product((-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0), repeat=2)
                    if (dx, dz) != (0, 0)], key=lambda t: max(abs(t[0]), abs(t[1])))
    cands = [((n, dx, dz),) for dx, dz in steps[:8] for n in near] + [((n, dx, dz),) for dx, dz in steps[8:24] for n in near]
    cands += [((a, dx, dz), (b, ex, ez)) for a, b in itertools.combinations(near, 2)
              for dx, dz in ((-1.0, -1.0), (1.0, 1.0), (-1.0, 1.0), (1.0, -1.0))
              for ex, ez in ((-1.0, -1.0), (1.0, 1.0), (-1.0, 1.0), (1.0, -1.0))]
    best = (rep["defects"], None)
    for c in cands[:budget]:
        m2 = copy.deepcopy(model)
        move(m2, c)
        r2 = L.audit(m2, tex, verbose=False, max_cubes=maxc, colors=("rouge",))
        if r2["defects"] < best[0]:
            best = (r2["defects"], c)
        if r2["defects"] == 0:
            break
    if best[1] is None or (best[0] > 0 and not partial):
        print("    recherche : pas de solution (meilleur %s, voisins %s)" % (best, near), flush=True)
        return None
    if best[0] > 0:
        print("    recherche : amelioration %d -> %d par %s" % (rep["defects"], best[0], best[1]), flush=True)
    move(model, best[1])
    return list(best[1])


def el_frame(e):
    """(centre, rotation, tailles) d'un element Blockbench dans le repere de la decoration (blocs)."""
    Rb = pv.rot_zyx(np.array(e.get("rotation", [0, 0, 0]), float))
    o = np.array(e["origin"], float)
    frm, to = np.array(e["from"], float), np.array(e["to"], float)
    c = MM @ (o + Rb @ ((frm + to) / 2 - o)) / 16
    return c, MM @ Rb @ MM, np.abs(to - frm) / 16


def corners(e):
    c, R, s = el_frame(e)
    return np.array([c + R @ (s / 2 * np.array([a, b, d])) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)])


def parent_of(model, u):
    def walk(g):
        if u in g["children"]:
            return g
        for ch in g["children"]:
            if isinstance(ch, dict):
                r = walk(ch)
                if r is not None:
                    return r
        return None
    for g in model["outliner"]:
        r = walk(g)
        if r is not None:
            return r
    raise KeyError(u)


class Retip:
    def __init__(self, L, name, model):
        self.L, self.name, self.model = L, name, model
        self.byname = {e["name"]: e for e in model["elements"]}
        self.n = 0
        self.changes = []

    def new_model(self):
        return self.L.Model("bataille_" + self.name)

    def replace(self, old_names, tmp, tag):
        """Remplace les elements old_names (meme os) par ceux du modele temporaire tmp."""
        olds = [self.byname[n] for n in old_names]
        grp = parent_of(self.model, olds[0]["uuid"])
        tmp._cull()
        js = tmp.to_json(b"")
        new = js["elements"]
        for e in new:
            self.n += 1
            e["uuid"] = str(uuid.uuid5(uuid.NAMESPACE_URL, "medievalships/%s/p1401/%s/%d" % (self.name, tag, self.n)))
        oldu = {e["uuid"] for e in olds}
        pos = min(grp["children"].index(u) for u in oldu)
        grp["children"] = [c for c in grp["children"] if isinstance(c, dict) or c not in oldu]
        grp["children"][pos:pos] = [e["uuid"] for e in new]
        idx = min(i for i, e in enumerate(self.model["elements"]) if e["uuid"] in oldu)
        self.model["elements"] = [e for e in self.model["elements"] if e["uuid"] not in oldu]
        self.model["elements"][idx:idx] = new
        for e in olds:
            del self.byname[e["name"]]
        for e in new:
            self.byname[e["name"]] = e
        self.changes.append("%s : %d -> %d elements" % (tag, len(olds), len(new)))

    # ---- pieux : gradins -> facettes
    def stakes(self, mat, n, core=None):
        L = self.L
        for sh in sorted({m.group(1) for m in (re.match(r"(.*)_pointe_0$", e["name"]) for e in self.model["elements"]) if m}):
            if sh not in self.byname:
                continue
            olds = sorted(k for k in self.byname if re.match(re.escape(sh) + r"_pointe_\d+$", k))
            c, R, s = el_frame(self.byname[sh])
            ax = R[:, 1]
            top = c + ax * s[1] / 2
            Lt = max(float((p - top) @ ax) for k in olds for p in corners(self.byname[k]))
            tmp = self.new_model()
            f = L.Frame(tmp, top, R)
            L.facets(f, tmp.root, sh + "_pointe", 0.0, s[0], s[2], Lt, n=n, mat="cut_%s%d" % (mat, n), core=core)
            self.replace(olds, tmp, sh + "_pointe")

    # ---- grandes fleches du stock : douille + 3 gradins d'acier + talon + 2 plumes -> nouveau carreau
    def bolts(self):
        """Grandes fleches du stock : douille + 3 gradins d'acier + talon + 2 plumes -> nouveau carreau (bolt_parts).
        Les fleches du ratelier sont paralleles et decalees : longueurs de douille / ligature choisies fleche par fleche
        pour qu'aucune face ne soit coplanaire avec celles des voisines."""
        L = self.L
        import copy
        data = []
        for base in sorted({m.group(1) for m in (re.match(r"(.*)_douille$", e["name"]) for e in self.model["elements"]) if m}):
            sh = self.byname[base]
            c, R, s = el_frame(sh)
            ax = R[:, 1]
            a = c - ax * s[1] / 2
            th = float(s[0])
            ys = float(s[1]) - 0.03
            fers = ["%s_fer_%d" % (base, k) for k in range(3)]
            Lb = max(float((p - a) @ ax) for k in fers for p in corners(self.byname[k]))
            hw = float(el_frame(self.byname[fers[0]])[2][0])
            pl = el_frame(self.byname["cut_%s_plume_0" % base])[2]
            olds = [base, base + "_douille"] + fers + [base + "_talon", "cut_%s_plume_0" % base, "cut_%s_plume_1" % base]
            data.append((base, a, R, Lb, th, ys, hw, float(pl[0]), float(pl[1]), olds))
        opts = [(0.11, 0.07)] + [(sk / 100.0, lk / 100.0) for sk in range(8, 15, 2) for lk in (5, 9)]
        first = {d[0]: 0 for d in data}

        def mine(nm, b):
            return re.match(r"^(cut_)?%s(_|$)" % re.escape(b), nm) is not None

        def build(d, k):
            base, a, R, Lb, th, ys, hw, fw, fl, olds = d
            sock, lash = opts[k]
            tmp = self.new_model()
            f = L.Frame(tmp, a, R)
            L.bolt_parts(f, tmp.root, base, Lb, th=th, head=Lb - ys, hw=hw, fl=fl, fw=fw, nock=True, sock=sock, lash=lash,
                         turn=9.0 * int(base.rsplit("_", 1)[1]),
                         tilt=(3.0 if int(base.rsplit("_", 1)[1]) % 2 else -3.0) if "dressee" not in base else 0.0)
            return tmp

        from bolts_dp import choose
        pick = choose(self, data, build, opts, first, L)
        if pick is None:
            print("    fleches : pas de combinaison sans paire coplanaire", flush=True)
            pick = dict(first)
        for d in data:
            self.replace(d[9], build(d, pick[d[0]]), d[0])
            print("    fleche %s : douille / ligature %s" % (d[0], opts[pick[d[0]]]), flush=True)

    # ---- fleche de la tour de guet : 2 plumes -> empennage a encoches + encoche
    def arrow(self):
        L = self.L
        c, R, s = el_frame(self.byname["fleche"])
        tmp = self.new_model()
        f = L.Frame(tmp, c - R[:, 1] * s[1] / 2, R)
        L.fletching(f, tmp.root, "fleche", 0.76, -0.2, 0.13, roll=0.0, nock=True, th=0.044, tail=0.78, nock_len=0.045)
        self.replace(["cut_plume_0", "cut_plume_1"], tmp, "fleche")

    # ---- fleuron du drapeau : 3 gradins dores -> pointe doree a 4 facettes
    def finial(self):
        L = self.L
        c, R, s = el_frame(self.byname["fleuron_bouton"])
        top = c + R[:, 1] * s[1] / 2
        tmp = self.new_model()
        f = L.Frame(tmp, top, R)
        L.tip(f, tmp.root, "fleuron_pointe", 0.0, s[0], s[2], 0.3, mat="gold")
        self.replace(["fleuron_pointe_%d" % k for k in range(3)], tmp, "fleuron_pointe")


def run(g):
    L = importlib.import_module("batlib_" + g)
    A = L.atlas()
    pngs = A.save()
    # les regions d'origine de l'atlas ne bougent pas : pixels identiques hors de la bande des pointes
    for col in L.COLORS:
        old = np.asarray(__import__("PIL.Image").Image.open(os.path.join(BEFORE, "bataille_%s_%s.png" % (g, col))).convert("RGBA"))
        diff = np.argwhere(np.any(old != A.arr[col], axis=2))
        assert diff.size == 0 or diff[:, 0].min() >= L.EXTRA_Y, (col, diff[:5])
    total = 0
    report = []
    only = sys.argv[2:]
    for name, (variant, yaw, pitch, iyaw, ipitch, zoom, maxc) in OBJ[g].items():
        if only and name not in only:
            continue
        nm = "bataille_" + name
        for core in CORES:
            model = json.load(open(os.path.join(BEFORE, nm + ".bbmodel")))
            rt = Retip(L, name, model)
            if name in TIPMAT:
                rt.stakes(*TIPMAT[name], core=core)
            if name not in TIPMAT:
                break
            rep = L.audit(model, {"rouge": A.arr["rouge"]}, verbose=False, max_cubes=maxc, colors=("rouge",))
            print("  %s noyau %s : %d defaut(s)" % (nm, core, rep["defects"]), flush=True)
            if rep["defects"] == 0:
                break
        if name in MOVE:
            move(model, MOVE[name])
            rt.changes.append("deplaces de 1/16 : %s" % ", ".join(x[0] for x in MOVE[name]))
        if name in GROW:
            grow(model, GROW[name])
            rt.changes.append("grossis de 1/32 : %s" % ", ".join(GROW[name]))
        if name == "stock_projectiles":
            rt.bolts()
        if name == "tour_guet":
            rt.arrow()
        if name == "drapeau_victoire":
            rt.finial()
        if rt.changes:
            mv = []
            for _it in range(4):                     # deplacements successifs tant que le nombre de jours baisse
                got = nudge_search(L, model, A, maxc, partial=True)
                if not got:
                    break
                mv += got
                if L.audit(model, {"rouge": A.arr["rouge"]}, verbose=False, max_cubes=maxc, colors=("rouge",))["defects"] == 0:
                    break
            if mv:
                rt.changes.append("jour d'audit : %s" % ", ".join("%s deplace de (%.0f, %.0f)/16" % x for x in mv))
        model["textures"][0]["source"] = "data:image/png;base64," + base64.b64encode(pngs["rouge"]).decode()
        for p in (os.path.join(L.ASSETS, "models/entity/%s.bbmodel" % nm), os.path.join(L.ROOT, "blockbench/%s.bbmodel" % nm)):
            with open(p, "w") as f:
                if "resources" in p:
                    json.dump(model, f, separators=(",", ":"))
                else:
                    json.dump(model, f, indent=1)
        faces = L.DA.faces_of(model)
        pts = np.vstack([f["corners"] for f in faces])
        lo, hi = pts.min(0), pts.max(0)
        ext = [round(float(x), 3) for x in (lo[0] - 0.05, max(0.0, lo[1]), lo[2] - 0.05, hi[0] + 0.05, hi[1] + 0.05, hi[2] + 0.05)]
        keys = ["%s_%s" % (nm, c) for c in L.COLORS] if variant else [nm]
        cols = list(L.COLORS) if variant else ["rouge"]
        for key, col in zip(keys, cols):
            dp = os.path.join(L.ASSETS, "bataille/%s.json" % key)
            desc = json.load(open(dp))
            if rt.changes and desc["extent"] != ext:
                report.append("%s : etendue %s -> %s" % (key, desc["extent"], ext))
                desc["extent"] = ext
                with open(dp, "w") as f:
                    json.dump(desc, f, indent=1)
            if rt.changes:
                L.icon_png(model, A.arr[col], os.path.join(L.ASSETS, "textures/item/%s.png" % key), iyaw if iyaw is not None else yaw,
                           ipitch if ipitch is not None else pitch + 8)
        rep = L.audit(model, A.arr, verbose=False, max_cubes=maxc, colors=L.COLORS)
        extra = ""
        if g == "h":
            # descripteur et animations inchanges : controle d'animation sur le modele tel quel
            bad = anim_h(L, name, model)
            extra = " anim=%d" % bad
            total += bad
        total += rep["defects"]
        print("%s: %s | audit 6 atlas DEFAUTS=%d cubes=%d coplanaires=%d trous=%s contrat=%s%s" % (
            nm, "; ".join(rt.changes) or "geometrie inchangee", rep["defects"], rep["cubes"], len(rep["coplanar"]),
            {c: len(rep["per"][c]["holes"]) for c in L.COLORS}, rep["contract"], extra), flush=True)
        for p in rep["coplanar"][:6]:
            print("     coplanaire", p)
        if rt.changes:
            L.board(model, nm, variant, yaw=yaw, pitch=pitch, zoom=zoom,
                    label="audit: %d defaut(s) sur les 6 atlas, %d cubes (max %d) - pointes 1.40.1" % (rep["defects"], rep["cubes"], maxc))
    for r in report:
        print("  " + r)
    print("GROUPE %s : DEFAUTS TOTAUX = %d" % (g.upper(), total))


def anim_h(L, name, model):
    """Controle d'animation du groupe h (anim_check avec les verifications du generateur) sur le modele ecrit."""
    gen = importlib.import_module("generate_bataille_" + name)
    m = gen.build(**gen.VARIANTS[0])
    if not m.anims:
        return 0
    checks = [L.check_pivots("roue_", 4, 2.0, gen.WR)]
    if hasattr(gen, "check_chains"):
        checks.append(gen.check_chains)
    probs = L.anim_check(model, m, checks, verbose=True)
    return len(probs)


if __name__ == "__main__":
    run(sys.argv[1])
