#!/usr/bin/env python3
"""Dégagement des choses pendues (1.54.1, équipe R) : chaque os ``swing_<n>`` d'un modèle, balancé dans tout son cône.

Le socle balance un os ``swing_<n>`` autour de son pivot, rotation Blockbench (x, 0, z) avec √(x² + z²) ≤ 25°
(``MontureRig.SWING_MAX``, docs/MONTURES.md, « Les choses pendues se balancent »). Ce script balaye ce cône, diagonales
comprises (par défaut 24 azimuts × 5 inclinaisons, de 5° en 5° jusqu'à 25°), le reste du modèle au repos. Il signale tout
cube de l'os (enfants compris) qui entre dans un cube hors de l'os, au même jeu que l'outil d'attelage de V1 : deux cubes
plus proches que 0,6 px se touchent.

Ce qui touche déjà au repos (l'anneau de la lanterne sur son crochet, à son pivot) n'est signalé que s'il s'enfonce de
plus de 0,35 px de plus qu'au repos (la tolérance de ``tools/montures/A1/verif.py``).

Chaque cube est une boîte orientée (os et cubes tournés comme ``BbModel`` : rotations Z·Y·X autour de leur origine,
``inflate`` compris) ; le contact est un test des axes séparateurs. Les cubes « mesh » sont ignorés (le compte est donné).

    python3 tools/montures/swing_check.py <modele.bbmodel|id> [--comme lantern_,crate] [--jeu 0.6] [--azimuts 24]
                                          [--inclinaisons 5] [--max 25] [--tol 0.35] [--tous]

``--comme`` traite aussi ces os comme des ``swing_`` (par le début de leur nom, ou le nom exact), sans rien écrire : pour
vérifier une lanterne avant de la renommer. Un ``id`` seul est cherché dans les modèles des montures du dépôt. Sortie :
par os, ``ok`` ou la pire pose (inclinaison, côté où part le bas), le cube de l'os, le cube touché et son os, la
profondeur (jeu compris : au-delà du jeu, les cubes se traversent). « TRAVERSE » dit dès quelle inclinaison, sur les axes
(le bas vers l'avant, l'arrière ou un côté) et en diagonale ; « frôle » : dans le jeu seulement. Tous les os à balancer
prennent la même pose à la fois (ils battent à peu près ensemble). Code de sortie : 1 si un os traverse, 0 sinon.

Le même balayage tourne en JUnit (``MontureVolumes.balance``, ``MontureSwingDegagementTest``) : aucun os ``swing_`` des
montures ne doit traverser, et le test compare sa sortie, os par os, à celle de ce script sur les lanternes des véhicules.
Le Java fait foi : une règle changée ici doit l'être là aussi (et la table ``OUTIL`` du test remesurée).
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELES = os.path.join(HERE, "..", "..", "src/main/resources/assets/medievalships/models/entity/montures")

JEU = 0.6
TOL = 0.35
CONE = 25.0
COTES = ("l'avant", "l'avant-droite", "la droite", "l'arrière-droite", "l'arrière", "l'arrière-gauche", "la gauche",
         "l'avant-gauche")


def rot_bb(r):
    """La rotation Blockbench (degrés x, y, z) : Rz · Ry · Rx, comme ``BbModel.rotationMatrix``."""
    rx, ry, rz = (math.radians(float(v)) for v in r)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


class Modele:
    """Les os (pivot, rotation, parent) et les cubes (os, nom, centre, axes, demi-côtés) d'un .bbmodel."""

    def __init__(self, d):
        self.bones = {}  # nom -> (origine, rotation, parent)
        self.chain = {}  # uuid -> [os le plus proche, ..., racine]
        self.order = []

        def walk(g, chain):
            name = g["name"]
            self.bones[name] = (np.array(g.get("origin", [0, 0, 0]), float), np.array(g.get("rotation", [0, 0, 0]), float),
                                chain[0] if chain else None)
            self.order.append(name)
            chain = [name] + chain
            for c in g.get("children", []):
                if isinstance(c, dict):
                    walk(c, chain)
                else:
                    self.chain[c] = chain

        for g in d["outliner"]:
            if isinstance(g, dict):
                walk(g, [])
            else:
                self.chain[g] = []
        self.cubes = []
        self.meshes = 0
        for e in d["elements"]:
            if e.get("type", "cube") != "cube":
                self.meshes += 1
                continue
            inf = float(e.get("inflate", 0) or 0)
            f = np.array(e["from"], float) - inf
            t = np.array(e["to"], float) + inf
            o = np.array(e.get("origin", [0, 0, 0]), float)
            Re = rot_bb(e.get("rotation", [0, 0, 0]))
            c = Re @ ((f + t) / 2 - o) + o
            self.cubes.append((e.get("name", "?"), self.chain.get(e["uuid"], []), c, Re, np.abs(t - f) / 2))

    def world(self, pose):
        """Par os, sa transformation dans le modèle (R, t : p -> R p + t), avec les rotations de ``pose`` ajoutées."""
        out = {}

        def get(n):
            if n in out:
                return out[n]
            o, r, parent = self.bones[n]
            R = rot_bb(r + np.array(pose.get(n, (0, 0, 0)), float))
            t = o - R @ o
            if parent is not None:
                PR, Pt = get(parent)
                R, t = PR @ R, PR @ t + Pt
            out[n] = (R, t)
            return out[n]

        for n in self.order:
            get(n)
        return out

    def boxes(self, idx, world):
        """Les boîtes orientées des cubes ``idx`` dans cette pose : (centre, axes, demi-côtés)."""
        out = []
        for i in idx:
            name, chain, c, Re, e = self.cubes[i]
            R, t = world[chain[0]] if chain else (np.eye(3), np.zeros(3))
            out.append((R @ c + t, R @ Re, e))
        return out


def depth(a, b, jeu):
    """L'enfoncement de deux boîtes orientées (px, jeu compris : chaque boîte grossie de jeu/2) ; 0 si elles sont séparées."""
    ca, Ra, ea = a[0], a[1], a[2] + jeu / 2
    cb, Rb, eb = b[0], b[1], b[2] + jeu / 2
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            v = np.cross(Ra[:, i], Rb[:, j])
            n = np.linalg.norm(v)
            if n > 1e-6:
                axes.append(v / n)
    d = cb - ca
    best = np.inf
    for L in axes:
        p = np.sum(ea * np.abs(Ra.T @ L)) + np.sum(eb * np.abs(Rb.T @ L)) - abs(d @ L)
        if p <= 0:
            return 0.0
        best = min(best, p)
    return float(best)


def cote(az):
    """Le côté où part le bas de l'os pour cet azimut (0 : vers l'avant, 90 : vers la droite)."""
    return COTES[int(round((az % 360) / 45.0)) % 8]


def est_swing(name, comme):
    if name.startswith("swing_"):
        return True
    return any(name == c or (c.endswith("_") and name.startswith(c)) for c in comme)


def axe(az):
    """Cet azimut est-il sur un axe (le bas vers l'avant, l'arrière ou un côté) plutôt qu'en diagonale ?"""
    return abs(((az + 45) % 90) - 45) < 1e-6


def verifie(d, comme=(), jeu=JEU, azimuts=24, inclinaisons=5, cone=CONE, tol=TOL):
    """Pour chaque os à balancer : (nom, rapport). Tous les os à balancer prennent la même pose (ils battent à peu près
    ensemble) ; le reste du modèle est au repos."""
    m = Modele(d)
    rest = m.world({})
    swings = [b for b in m.order if est_swing(b, comme)]
    res = []
    for bone in swings:
        inside = [i for i, cb in enumerate(m.cubes) if bone in cb[1]]
        outside = [i for i, cb in enumerate(m.cubes) if bone not in cb[1]]
        rep = {"cubes": len(inside), "contacts": [], "repos": [], "attache": []}
        res.append((bone, rep))
        if not inside:
            continue
        R0, t0 = rest[bone]
        pivot = R0 @ m.bones[bone][0] + t0
        bin_rest = m.boxes(inside, rest)
        # l'attache : les cubes de l'os autour de son pivot (l'anneau, le crochet) ; ce qu'ils touchent au repos est
        # ce qui les porte, et ils tournent sur place
        for a, ia in zip(bin_rest, inside):
            if np.all(np.abs(a[1].T @ (pivot - a[0])) <= a[2] + jeu / 2):
                rep["attache"].append(ia)
        # les cubes de l'os restent dans la sphère de leur portée autour du pivot ; les autres os balancés bougent aussi
        reach = max(np.linalg.norm(b[0] - pivot) + np.linalg.norm(b[2]) for b in bin_rest) + jeu
        bout_rest = m.boxes(outside, rest)
        near = [k for k, b in enumerate(bout_rest) if np.linalg.norm(b[0] - pivot) <= 2 * reach + np.linalg.norm(b[2]) + jeu]
        near_idx = [outside[k] for k in near]
        base = {}
        for a, ia in zip(bin_rest, inside):
            for k in near:
                dd = depth(a, bout_rest[k], jeu)
                if dd > 0:
                    base[(ia, outside[k])] = dd
                    ob = m.cubes[outside[k]]
                    rep["repos"].append((round(dd, 2), m.cubes[ia][0], ob[0], ob[1][0] if ob[1] else "-"))
        rep["repos"].sort(reverse=True)
        # ce qui traverse déjà au repos, hors de l'attache : à corriger dans le modèle avant tout balancement
        names = {m.cubes[i][0] for i in rep["attache"]}
        rep["dedans"] = [r for r in rep["repos"] if r[0] > jeu and r[1] not in names]
        rep["rotation"] = m.bones[bone][1]
        for s in range(1, inclinaisons + 1):
            th = cone * s / inclinaisons
            for q in range(azimuts):
                az = 360.0 * q / azimuts
                x, z = th * math.cos(math.radians(az)), th * math.sin(math.radians(az))
                w = m.world({b: (x, 0, z) for b in swings})
                bin_pose = m.boxes(inside, w)
                bout_pose = m.boxes(near_idx, w)
                for a, ia in zip(bin_pose, inside):
                    for b, ib in zip(bout_pose, near_idx):
                        if np.linalg.norm(a[0] - b[0]) > np.linalg.norm(a[2]) + np.linalg.norm(b[2]) + jeu:
                            continue
                        dd = depth(a, b, jeu)
                        r0 = base.get((ia, ib), 0.0)
                        if dd <= 0 or (r0 > 0 and (ia in rep["attache"] or dd <= r0 + tol)):
                            continue
                        ob = m.cubes[ib]
                        rep["contacts"].append((round(dd, 2), round(th, 1), az, m.cubes[ia][0], ob[0], ob[1][0] if ob[1] else "-"))
        if rep["contacts"]:
            rep["pire"] = max(rep["contacts"])
            rep["frole"] = min(c[1] for c in rep["contacts"])
            trav = [c for c in rep["contacts"] if c[0] > jeu]
            ax = [c[1] for c in trav if axe(c[2])]
            dg = [c[1] for c in trav if not axe(c[2])]
            # traversé dès quelle inclinaison, sur les axes (ce que contrôlaient les tableaux d'amplitudes) et en diagonale
            rep["axes"] = min(ax) if ax else None
            rep["diag"] = min(dg) if dg else None
    return res, m


def fmt(v):
    return ("%.2f" % v).replace(".", ",")


def deg(v):
    return ("%.1f" % v).replace(".", ",").replace(",0", "")


def traverse(dd, jeu):
    return " (traverse de %s px)" % fmt(dd - jeu) if dd > jeu else " (dans le jeu)"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("modele", help="un .bbmodel, ou l'id d'une monture du dépôt")
    ap.add_argument("--comme", default="", help="d'autres os à balancer, séparés par des virgules (lantern_,crate)")
    ap.add_argument("--jeu", type=float, default=JEU)
    ap.add_argument("--azimuts", type=int, default=24)
    ap.add_argument("--inclinaisons", type=int, default=5)
    ap.add_argument("--max", type=float, default=CONE, help="le demi-angle du cône (degrés)")
    ap.add_argument("--tol", type=float, default=TOL)
    ap.add_argument("--tous", action="store_true", help="tous les contacts de la pire pose, et ce qui touche au repos")
    a = ap.parse_args(argv)
    a.azimuts = max(16, a.azimuts)
    a.inclinaisons = max(3, a.inclinaisons)
    path = a.modele
    if not os.path.exists(path):
        path = os.path.join(MODELES, a.modele + ".bbmodel")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    comme = tuple(c.strip() for c in a.comme.split(",") if c.strip())
    res, m = verifie(d, comme, a.jeu, a.azimuts, a.inclinaisons, a.max, a.tol)
    print("%s : %d os à balancer (cône de %s°, %d azimuts × %d inclinaisons, jeu %s px)%s"
          % (os.path.basename(path), len(res), deg(a.max), a.azimuts, a.inclinaisons, fmt(a.jeu),
             " ; %d cubes « mesh » ignorés" % m.meshes if m.meshes else ""))
    touche = False
    for bone, rep in res:
        if not rep["cubes"]:
            print("  %-12s aucun cube" % bone)
            continue
        if np.any(np.abs(rep["rotation"]) > 1e-6):
            print("  %-12s attention : rotation propre %s ; le socle y ajoute ses angles (x, 0, z) : mettez-la sur un groupe parent"
                  % (bone, tuple(round(float(v), 1) for v in rep["rotation"])))
        if rep["dedans"]:
            r = rep["dedans"][0]
            print("  %-12s déjà dedans au repos : %s dans %s (os %s), %s px%s" % (bone, r[1], r[2], r[3], fmt(r[0]), traverse(r[0], a.jeu)))
        if not rep["contacts"]:
            print("  %-12s ok" % bone)
        else:
            dd, th, az, ci, co, bo = rep["pire"]
            if rep["axes"] is None and rep["diag"] is None:
                quoi = "frôle dès %s° (dans le jeu, sans traverser)" % deg(rep["frole"])
            else:
                touche = True
                parts = []
                if rep["axes"] is not None:
                    parts.append("dès %s° sur les axes" % deg(rep["axes"]))
                if rep["diag"] is not None:
                    parts.append("dès %s° en diagonale" % deg(rep["diag"]))
                quoi = "TRAVERSE %s%s" % (", ".join(parts), " (en diagonale seulement)" if rep["axes"] is None else "")
            print("  %-12s %s ; pire : %s° le bas vers %s (azimut %d°) : %s dans %s (os %s), %s px%s"
                  % (bone, quoi, deg(th), cote(az), round(az), ci, co, bo, fmt(dd), traverse(dd, a.jeu)))
            cubes = sorted({(c[4], c[5]) for c in rep["contacts"]})
            print("  %-12s cubes touchés : %s" % ("", ", ".join("%s (%s)" % c for c in cubes[:8]) + (" …" if len(cubes) > 8 else "")))
            if a.tous:
                for c in sorted((c for c in rep["contacts"] if c[1] == th and c[2] == az), reverse=True)[:12]:
                    print("  %-14s %s px : %s dans %s (%s)" % ("", fmt(c[0]), c[3], c[4], c[5]))
        if a.tous and rep["repos"]:
            print("  %-12s au repos (signalé s'il s'enfonce de %s px de plus ; jamais pour l'attache %s) : %s"
                  % ("", fmt(a.tol), "/".join(m.cubes[i][0] for i in rep["attache"]) or "-",
                     ", ".join("%s/%s %s" % (r[1], r[2], fmt(r[0])) for r in rep["repos"][:6])))
    return 1 if touche else 0


if __name__ == "__main__":
    sys.exit(main())
