"""Faces confondues (1.53.5, équipe V1) : deux faces de même sens dans le même plan qui se recouvrent scintillent en
jeu (le tampon de profondeur ne sait pas laquelle est devant). La revue des captures en jeu de la 1.53.3 en a trouvé
aux jonctions des tronçons de jante, d'arceaux et de brancards, au bout des traverses au ras des longerons, au revers
des engrenages et sur les pattes des bêtes (noyau et tranche d'un même membre au ras l'un de l'autre).

corriger() recule l'une des deux faces de DELTA px dans sa propre boîte (la boîte raccourcit d'autant de ce côté-là,
rien d'autre ne bouge : ni pivot, ni os, ni repère). Celle qui recule : si l'une était déjà derrière l'autre avant la
première passe (de plus de NET, 1.54.4 ; de plus de tol avant), elle (la couronne d'un pignon reste devant ses bandes,
la tranche d'un tambour devant son noyau) ; sinon la pièce la plus épaisse selon la normale
(une plaque mince posée sur un mur reste devant, le bout d'une traverse rentre dans le longeron), à égalité la plus
grande face, puis la dernière créée. Une face au sol (dessous à y ≈ 0) ne bouge jamais, ni une boîte trop mince. Seules
les paires visibles d'au-dessus de l'horizon comptent ; trois passes règlent les recouvrements à trois. Entre deux
boîtes droites (sans rotation), un véhicule demande plus : son audit (vlib.audit) tient pour confondues deux faces à
moins d'1/64 de bloc ; delta_droit et tol_droit le suivent alors, et une face droite ne recule pas si elle passait
ainsi à moins de tol_droit d'une autre face droite (c'est l'autre face de la paire qui recule). Les bêtes n'ont pas
cet audit : sans tol_droit, cette garde ne joue pas.

Boîtes : dicts {"frm", "to", "origin", "rot", "faces", "chain"} en pixels (axes de Blockbench), "faces" = faces
peintes, "chain" = [(pivot, rotation)] de l'os de la boîte jusqu'à la racine. frm et to sont modifiés sur place. Une
boîte marquée "fige" (1.54, V1e) ne bouge jamais, comme une face au sol : c'est l'autre face de la paire qui recule
(la mâchoire, le palais et les joues du raptor, que jaw_check tient)."""
import math

import numpy as np

DELTA = 0.06      # recul (px) : sûr jusqu'à une cinquantaine de blocs de distance
TOL = 0.05        # plans à moins de TOL px l'un de l'autre : confondus
AIRE_MIN = 0.02   # recouvrement minimal (px²)
SOL = 0.05        # une face de dessous plus basse que SOL px est au sol
NET = 0.005       # 1.54.4 : une face devant sa voisine de plus de NET px le reste (corriger, net)
# 1.54.6 (V1g) : décalages des grilles des tampons de profondeur (en pixels du tampon), corriger(grilles=n) prend les n
# premiers ; une paire est visible si elle l'est sur l'une d'elles (une seule grille : une fente fine se voit ou non
# selon l'endroit où tombent les pixels du tampon, qui change avec la boîte englobante du modèle)
GRILLES = ((0.0, 0.0), (0.5, 0.0), (0.0, 0.5), (0.5, 0.5))

FACES = {"east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1), "south": (2, 1), "north": (2, -1)}


def rot_zyx(deg):
    a, b, c = [math.radians(float(d)) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _monde(b):
    """Transformation affine de la boîte vers le modèle au repos : p -> R p + t."""
    R = rot_zyx(b.get("rot") or (0, 0, 0))
    o = np.asarray(b["origin"], float)
    t = o - R @ o
    for piv, rot in b["chain"]:
        if rot is None or not any(abs(float(v)) > 1e-9 for v in rot):
            continue
        Rb = rot_zyx(rot)
        p = np.asarray(piv, float)
        R, t = Rb @ R, Rb @ (t - p) + p
    return R, t


def _faces(boxes):
    out = []
    for i, b in enumerate(boxes):
        R, t = _monde(b)
        f, T = np.asarray(b["frm"], float), np.asarray(b["to"], float)
        for fn in b["faces"]:
            ax, sg = FACES[fn]
            u, v = [k for k in range(3) if k != ax]
            cs = []
            for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.empty(3)
                p[ax] = T[ax] if sg > 0 else f[ax]
                p[u] = f[u] if cu == 0 else T[u]
                p[v] = f[v] if cv == 0 else T[v]
                cs.append(R @ p + t)
            nl = np.zeros(3)
            nl[ax] = sg
            n = R @ nl
            out.append({"i": i, "f": fn, "C": np.array(cs), "n": n, "o": float(n @ cs[0]),
                        "aire": float((T[u] - f[u]) * (T[v] - f[v])), "ep": float(T[ax] - f[ax]),
                        "droit": _droite(b)})
    return out


def _clip(poly, a, b):
    out = []
    for k in range(len(poly)):
        p, q = poly[k], poly[(k + 1) % len(poly)]
        sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            r = sp / (sp - sq)
            out.append((p[0] + r * (q[0] - p[0]), p[1] + r * (q[1] - p[1])))
    return out


def _aire(poly):
    return sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
               for k in range(len(poly))) / 2


def _inter(p1, p2):
    p1 = p1 if _aire(p1) >= 0 else p1[::-1]
    p2 = p2 if _aire(p2) >= 0 else p2[::-1]
    out = p1
    for k in range(len(p2)):
        if len(out) < 3:
            return []
        out = _clip(out, p2[k], p2[(k + 1) % len(p2)])
    return out


def _tampons(F, res=3.0, decalage=(0.0, 0.0)):
    """Profondeur du modèle vu de 17 directions (caméra au-dessus de l'horizon), faces de dos sautées ; decalage :
    grille du tampon décalée (pixels du tampon)."""
    dx, dy = decalage
    pts = np.concatenate([q["C"] for q in F])
    lo, hi = pts.min(0), pts.max(0)
    ctr = (lo + hi) / 2
    W = int((float(np.linalg.norm(hi - lo)) + 4) * res)
    bufs = []
    for sx in (-1, 0, 1):
        for sy in (-1, 0):
            for sz in (-1, 0, 1):
                if (sx, sy, sz) == (0, 0, 0):
                    continue
                d = np.array((sx, sy, sz), float)
                d /= np.linalg.norm(d)
                up0 = np.array([0, 1.0, 0]) if abs(d[1]) < 0.99 else np.array([0, 0, 1.0])
                right = np.cross(d, up0)
                right /= np.linalg.norm(right)
                up = np.cross(right, d)
                zb = np.full((W, W), np.inf)
                for q in F:
                    if q["n"] @ d > 1e-6:
                        continue
                    P = [np.array([W / 2 + dx + ((c - ctr) @ right) * res, W / 2 + dy - ((c - ctr) @ up) * res,
                                   (c - ctr) @ d]) for c in q["C"]]
                    for tri in ((0, 1, 2), (0, 2, 3)):
                        a, b, c = (P[k] for k in tri)
                        x0 = int(max(0, math.floor(min(a[0], b[0], c[0]))))
                        x1 = int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
                        y0 = int(max(0, math.floor(min(a[1], b[1], c[1]))))
                        y1 = int(min(W - 1, math.ceil(max(a[1], b[1], c[1]))))
                        if x0 > x1 or y0 > y1:
                            continue
                        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                        if abs(det) < 1e-9:
                            continue
                        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                        w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
                        w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
                        w2 = 1 - w0 - w1
                        mk = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                        z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                        sub = zb[y0:y1 + 1, x0:x1 + 1]
                        mk &= z < sub
                        sub[mk] = z[mk]
                bufs.append((d, right, up, zb))
    return bufs, ctr, W, res, dx, dy


def _vue(p, n, tamp):
    bufs, ctr, W, res, dx, dy = tamp
    for d, right, up, zb in bufs:
        if n @ d > 1e-6:
            continue
        x = int(W / 2 + dx + ((p - ctr) @ right) * res)
        y = int(W / 2 + dy - ((p - ctr) @ up) * res)
        if 0 <= x < W and 0 <= y < W and (p - ctr) @ d <= zb[y, x] + 0.1:
            return True
    return False


def paires(boxes, tol=TOL, tol_droit=None, grilles=1):
    """Paires de faces confondues visibles : [(face a, face b, aire px²)]. tol_droit : écart admis entre deux boîtes
    droites (par défaut tol). grilles (1.54.6) : nombre de grilles de tampons (GRILLES) ; visible sur l'une d'elles."""
    tol_droit = tol if tol_droit is None else tol_droit
    F = _faces(boxes)
    tamps = [_tampons(F, decalage=GRILLES[g]) for g in range(grilles)]
    seaux = {}
    for q in F:
        seaux.setdefault(tuple(np.round(q["n"], 3)), []).append(q)
    out = []
    for k in sorted(seaux):
        lst = sorted(seaux[k], key=lambda q: (q["o"], q["i"], q["f"]))
        for a in range(len(lst)):
            A = lst[a]
            for b in range(a + 1, len(lst)):
                B = lst[b]
                if B["o"] - A["o"] > max(tol, tol_droit):
                    break
                if A["i"] == B["i"]:
                    continue
                if B["o"] - A["o"] > (tol_droit if A["droit"] and B["droit"] else tol):
                    continue
                u = A["C"][1] - A["C"][0]
                u /= np.linalg.norm(u)
                v = np.cross(A["n"], u)
                I = _inter([(float(c @ u), float(c @ v)) for c in A["C"]],
                           [(float(c @ u), float(c @ v)) for c in B["C"]])
                if len(I) < 3 or abs(_aire(I)) < AIRE_MIN:
                    continue
                cx = sum(p[0] for p in I) / len(I)
                cy = sum(p[1] for p in I) / len(I)
                pts = [(cx, cy)] + [(cx + 0.7 * (p[0] - cx), cy + 0.7 * (p[1] - cy)) for p in I]
                if any(_vue(x * u + y * v + A["o"] * A["n"], A["n"], tamp) for tamp in tamps for x, y in pts):
                    out.append((A, B, abs(_aire(I))))
    return out


def _au_sol(q):
    return q["n"][1] < -0.5 and q["C"][:, 1].min() < SOL


def _droite(b):
    return not any(abs(float(r)) > 1e-6 for r in (b.get("rot") or (0, 0, 0)))


def _rapproche(boxes, i, f, recul, tol_droit):
    """Vrai si reculer la face f de la boîte droite i la ferait passer à moins de tol_droit d'une face droite de même
    sens qui la recouvre (le contrôle de l'audit, en coordonnées d'élément) : on recule alors l'autre face de la
    paire."""
    b = boxes[i]
    if not _droite(b):
        return False
    ax, sg = FACES[f]
    o = [k for k in range(3) if k != ax]
    p0 = float(b["to"][ax] if sg > 0 else b["frm"][ax])
    p1 = p0 - recul if sg > 0 else p0 + recul
    for j, c in enumerate(boxes):
        if j == i or f not in c["faces"] or not _droite(c):
            continue
        pc = float(c["to"][ax] if sg > 0 else c["frm"][ax])
        if abs(pc - p1) >= tol_droit or abs(pc - p0) < tol_droit:
            continue
        if all(min(float(b["to"][k]), float(c["to"][k])) - max(float(b["frm"][k]), float(c["frm"][k])) > 1e-4
               for k in o):
            return True
    return False


def _niveaux(P, fixe, tol, devant=None):
    """Rangs des faces des paires P : 0 reste en place, 1 recule d'un cran derrière ses voisines de rang 0, etc.
    Coloriage glouton du graphe des recouvrements (une chaîne de tronçons alterne 0, 1, 0, 1 : aucun ne recule de
    plus d'un cran). Ordre : faces figées d'abord, une face nettement devant une voisine (plus de tol) avant elle, puis
    la plus mince, la plus petite, la première créée. devant(ka, kb) (1.54.4, V1f), s'il est donné, dit laquelle des
    deux est devant (ou None) à la place de leur écart actuel. Rend (faces par clé, voisines, rangs, ordre)."""
    import heapq
    face, vois, avant = {}, {}, {}
    for A, B, _a in P:
        ka, kb = (A["i"], A["f"]), (B["i"], B["f"])
        face[ka], face[kb] = A, B
        vois.setdefault(ka, set()).add(kb)
        vois.setdefault(kb, set()).add(ka)
        d = devant(ka, kb) if devant else (kb if B["o"] - A["o"] > tol else None)
        if d == kb:                                     # B devant A : B se range d'abord
            avant.setdefault(ka, set()).add(kb)
        elif d == ka:
            avant.setdefault(kb, set()).add(ka)
    cle = {k: (0 if fixe(q) else 1, round(q["ep"], 2), round(q["aire"], 2), q["i"], q["f"]) for k, q in face.items()}
    reste = {k: len(avant.get(k, ())) for k in face}
    apres = {}
    for k, ks in avant.items():
        for kb in ks:
            apres.setdefault(kb, []).append(k)
    tas = [(cle[k], k) for k in face if reste[k] == 0]
    heapq.heapify(tas)
    ordre, rang = [], {}
    while tas or len(rang) < len(face):
        if not tas:                                     # un cycle (ordres mémorisés) : la suite sans contrainte
            k0 = min((k for k in face if k not in rang and reste[k] > 0), key=lambda k: cle[k])
            reste[k0] = 0
            heapq.heappush(tas, (cle[k0], k0))
        _c, k = heapq.heappop(tas)
        if k in rang:
            continue
        pris = {rang[v] for v in vois[k] if v in rang}
        if fixe(face[k]):
            r = 0
        else:
            r = 1 + max([rang[v] for v in avant.get(k, ()) if v in rang] or [-1])
            while r in pris:
                r += 1
        rang[k] = r
        ordre.append(k)
        for kn in apres.get(k, ()):
            reste[kn] -= 1
            if reste[kn] == 0 and kn not in rang:
                heapq.heappush(tas, (cle[kn], kn))
    return face, vois, rang, ordre


def corriger(boxes, delta=DELTA, tol=TOL, passes=3, delta_droit=None, tol_droit=None, net=NET, grilles=1):
    """Recule les faces confondues visibles par rangs (_niveaux) : une face de rang r finit à delta (delta_droit entre
    deux boîtes droites) derrière chacune de ses voisines de rang plus petit. Une face qui ne peut pas reculer (au sol,
    boîte trop mince, garde de l'audit) reste en place et devient figée pour les passes suivantes. Rend le nombre de
    faces reculées à chaque passe. net (1.54, V1e ; NET par défaut depuis la 1.54.4, None : tol, l'ancien ordre) :
    l'écart au-delà duquel une face est déjà devant sa voisine et le reste. Les tambours d'articulation des bêtes posent
    exprès la tranche 0,02 px devant le noyau et les coins 0,02 px derrière (cheval.bande, membres.tambour), et cet
    ordre doit tenir ; avec tol, la passe en inversait (ours, loup, grue, bâché, diligence, blindé, en 1.53.5).

    Ordre de départ (1.54.4, V1f) : laquelle de deux faces est devant se lit sur la place qu'elles avaient avant la
    première passe, pas sur leur place du moment ; deux faces alors confondues (à moins de net) gardent l'ordre choisi
    la première fois que la passe les a vues. Une face qui recule et tombe dans le plan d'une autre ne passe donc pas
    derrière une face qu'elle avait devant elle au départ (le cœur du dôme de la tortue, sous ses coins biseautés).
    Entre deux boîtes marquées "egal" (pièces répétées sans ordre voulu, comme les maillons d'une chaîne : vlib.chain),
    c'est tol et non net qui dit laquelle est devant. grilles (1.54.6, V1g ; 1 par défaut, comme avant) : les paires
    visibles sur l'une des grilles décalées des tampons (paires) ; l'ours, le loup et le sanglier en prennent 4."""
    delta_droit = delta if delta_droit is None else delta_droit
    tol_droit = tol if tol_droit is None else tol_droit
    figees = set()
    seuil = tol if net is None else net
    o0 = {(q["i"], q["f"]): q["o"] for q in _faces(boxes)}
    memo = {}

    def devant(ka, kb):
        d = o0[kb] - o0[ka]
        s = tol if boxes[ka[0]].get("egal") and boxes[kb[0]].get("egal") else seuil
        if d > s:
            return kb
        if -d > s:
            return ka
        return memo.get((min(ka, kb), max(ka, kb)))

    def fixe(q):
        return _au_sol(q) or (q["i"], q["f"]) in figees or bool(boxes[q["i"]].get("fige"))

    faites = []
    for _ in range(passes):
        P = paires(boxes, tol, tol_droit, grilles)
        face, vois, rang, ordre = _niveaux(P, fixe, seuil, devant)
        cible = {}
        n = 0
        pos = {k: j for j, k in enumerate(ordre)}
        for k in sorted(ordre, key=lambda k: (rang[k], pos[k])):
            q = face[k]
            t = q["o"]
            for v in vois[k]:
                if v in cible and rang[v] < rang[k]:
                    d = delta_droit if q["droit"] and face[v]["droit"] else delta
                    t = min(t, cible[v] - d)
            recul = q["o"] - t
            if recul > 1e-6:
                if fixe(q) or q["ep"] < recul + 0.05 or (tol_droit > tol and _rapproche(boxes, q["i"], q["f"], recul,
                                                                                         tol_droit)):
                    figees.add(k)
                    t = q["o"]
                else:
                    b = boxes[q["i"]]
                    ax, sg = FACES[q["f"]]
                    if sg > 0:
                        b["to"][ax] = float(b["to"][ax]) - recul
                    else:
                        b["frm"][ax] = float(b["frm"][ax]) + recul
                    n += 1
            cible[k] = t
        for A, B, _a in P:                              # l'ordre choisi entre deux faces confondues au départ
            ka, kb = (A["i"], A["f"]), (B["i"], B["f"])
            cle = (min(ka, kb), max(ka, kb))
            if cle not in memo and abs(cible[kb] - cible[ka]) > 1e-6:
                memo[cle] = kb if cible[kb] > cible[ka] else ka
        faites.append(n)
        if n == 0:
            break
    return faites


# ---------------------------------------------------------------- adaptateurs
def depuis_bbmodel(model, egaux=()):
    """Boîtes d'un .bbmodel (dict) : les listes from / to des éléments sont partagées (corriger les modifie)."""
    els = {e["uuid"]: e for e in model["elements"]}
    boxes = []

    def walk(g, chain):
        chain = [(g["origin"], g.get("rotation"))] + chain
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c, chain)
            else:
                e = els[c]
                faces = [f for f, fc in e["faces"].items() if fc.get("texture") is not None]
                boxes.append({"frm": e["from"], "to": e["to"], "origin": e.get("origin", [0, 0, 0]),
                              "rot": e.get("rotation", [0, 0, 0]), "faces": faces, "chain": chain,
                              "egal": bool(egaux) and e["name"].startswith(tuple(egaux))})

    for g in model["outliner"]:
        walk(g, [])
    return boxes


def corriger_bbmodel(model, egaux=(), **kw):
    """egaux (1.54.4, V1f) : débuts de noms des éléments marqués "egal" (corriger)."""
    boxes = depuis_bbmodel(model, egaux)
    r = corriger(boxes, **kw)
    for b in boxes:
        for k in ("frm", "to"):
            for a in range(3):
                b[k][a] = round(float(b[k][a]), 4)
    return r


def corriger_montlib(m, figer=None, **kw):
    """Modèle de tools/montures/A1/montlib.py : ses Element (frm, to en px), os sans rotation au repos. figer(e) vrai :
    l'élément ne bouge pas (1.54, V1e)."""
    boxes = []
    for e in m.elements:
        chain = []
        bo = e.bone
        while bo is not None:
            chain.append((bo.pivot, None))
            bo = bo.parent
        boxes.append({"frm": e.frm, "to": e.to, "origin": e.origin, "rot": e.rot, "faces": m._faces_for(e),
                      "chain": chain, "fige": bool(figer and figer(e))})
    r = corriger(boxes, **kw)
    for b in boxes:
        for k in ("frm", "to"):
            for a in range(3):
                b[k][a] = round(float(b[k][a]), 4)
    return r


def corriger_montlib_apres_peinture(m, **kw):
    """1.54 (V1e) : corriger_montlib juste après la peinture de l'atlas (Model.build_texture de
    tools/montures/A1/montlib.py, appelé par write), comme le fait l'équipe A2 : chaque face garde sa taille et sa
    place dans l'atlas, seule sa boîte raccourcit. Une seule fois ; m.scintillement rend les faces reculées par passe."""
    peindre = m.build_texture

    def build_texture():
        img = peindre()
        if not getattr(m, "scintillement", None):
            m.scintillement = corriger_montlib(m, **kw) or [0]
        return img
    m.build_texture = build_texture
    return m
