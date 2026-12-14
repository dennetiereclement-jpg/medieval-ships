"""Montures 1.50.0 (equipe V1) : construction des vehicules 11 a 15 en boites, export Blockbench (.bbmodel lu par
BbModel), rendus hors jeu (planches de comparaison avec les images de reference), audit et icones.

REPERE : on travaille directement dans les axes de Blockbench, en BLOCS (export x 16) : origine au sol au centre du
vehicule, +y en haut, AVANT vers -Z (nord de Blockbench, comme les caravanes et les navires : BbModel lit
z_jeu = -z_bb / 16, l'avant du modele devient +z local du jeu), +X = cote DROIT du vehicule (est de Blockbench).
Les fiches (data/medievalships/montures/<id>.json) donnent les positions d'attelage dans ce meme repere, en blocs.

Os (contrat du brief 1.50.0, section 1.3) : root > body (suspension) ; roues wheel_<nom> (pivot au moyeu, axe X
local) ; steer_<nom> (pivot a la cheville ouvriere) ; shaft (pivot a l'attache) ; crane > crane_arm > crate ;
gear_x_<n> ; lantern_<n> (pivot au crochet) > glow_<n> ; cloth_<n> (pivot au bord fixe) ; chain_<n> ; reperes
vides seat_<n>, hitch_<n>, smoke_<n> (seul le pivot compte).
"""
import base64
import io
import json
import math
import os
import sys
import uuid as _uuid

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import vtex  # noqa: E402
import scintillement  # noqa: E402

ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
DATA = os.path.join(ROOT, "src/main/resources/data/medievalships")
# planches de controle (hors depot) : MONTURES_V1_OUT, sinon build/montures_v1 ; references decoupees de la planche
# (non versionnees) : MONTURES_V1_REF ; sans elles, la planche de comparaison ne montre que le rendu
OUT = os.environ.get("MONTURES_V1_OUT") or os.path.join(ROOT, "build", "montures_v1")
REF = os.environ.get("MONTURES_V1_REF") or os.path.join(OUT, "ref150")
PPB = vtex.PPB
TEX = vtex.TEX
EPS = 1.0 / 64

FACE_ALIAS = {"n": "north", "s": "south", "w": "west", "e": "east", "u": "up", "d": "down"}
FACES = ("north", "south", "west", "east", "up", "down")
# normale (axe, signe), axe u (axe, signe), axe v (axe, signe) -- conventions de Blockbench (tools/preview.py)
FACE_AXES = {
    "north": ((2, -1), (0, -1), (1, -1)),
    "south": ((2, 1), (0, 1), (1, -1)),
    "west": ((0, -1), (2, 1), (1, -1)),
    "east": ((0, 1), (2, -1), (1, -1)),
    "up": ((1, 1), (0, 1), (2, 1)),
    "down": ((1, -1), (0, 1), (2, -1)),
}
TILE_GRAIN = ("planks", "planks_v", "dplanks", "dplanks_v")


def rot_zyx(deg):
    a, b, c = [math.radians(d) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


# ---------------------------------------------------------------- modele
class Bone:
    def __init__(self, name, pivot, parent):
        self.name = name
        self.pivot = np.array(pivot, float)
        self.parent = parent
        self.children = []
        self.boxes = []
        self.rot = (0.0, 0.0, 0.0)
        if parent is not None:
            parent.children.append(self)


class Box:
    def __init__(self, name, lo, hi, faces, rot, origin):
        self.name = name
        self.lo = np.array(lo, float)
        self.hi = np.array(hi, float)
        self.faces = faces
        self.rot = tuple(float(r) for r in rot) if rot is not None else (0.0, 0.0, 0.0)
        self.origin = np.array(origin, float) if origin is not None else (self.lo + self.hi) / 2

    def rotated(self):
        return any(abs(r) > 1e-6 for r in self.rot)

    def corners_world(self):
        R = rot_zyx(self.rot)
        pts = []
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    p = np.array([(self.lo, self.hi)[i][0], (self.lo, self.hi)[j][1], (self.lo, self.hi)[k][2]])
                    pts.append(R @ (p - self.origin) + self.origin)
        return np.array(pts)


class Model:
    """Un vehicule : arbre d'os, boites, atlas."""

    def __init__(self, mid, atlas):
        self.id = mid
        self.atlas = atlas
        self.root = Bone("root", (0, 0, 0), None)
        self.bones = {"root": self.root}
        self._n = {}
        self.gains_jeu = {}  # 1.54.8 (V1h) : {zone de teinte_jeu: (gain luma, gain saturation)}, voir appliquer_gains_jeu
        # 1.54.11 (V1k) : {matiere: (gain luma, gain saturation)}, par matiere plutot que par zone (revue A2j) : un nom
        # de l'atlas (toutes ses faces, quelle que soit la zone) ou « @suffixe » (les faces peintes en « mat@suffixe »)
        self.gains_matiere = {}
        self._derives = set()

    # ------------------------------------------------------------ os
    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        assert name not in self.bones, "os en double : " + name
        b = Bone(name, pivot, parent or self.root)
        self.bones[name] = b
        return b

    def marker(self, name, pos, parent=None):
        """Repere vide (seat_*, hitch_*, smoke_*) : seul son pivot compte."""
        return self.bone(name, parent or self.root, pos)

    def uniq(self, name):
        n = self._n.get(name, 0)
        self._n[name] = n + 1
        return name if n == 0 else "%s%d" % (name, n)

    # ------------------------------------------------------------ boites
    def box(self, bone, name, lo, hi, mat, rot=None, origin=None, skip=()):
        lo0, hi0 = np.array(lo, float), np.array(hi, float)
        lo = np.minimum(lo0, hi0)
        hi2 = np.maximum(lo0, hi0)
        for k in range(3):                                  # epaisseur minimale 1/32 de bloc
            if hi2[k] - lo[k] < 1.0 / 32 and hi2[k] - lo[k] > 1e-9:
                c = (hi2[k] + lo[k]) / 2
                lo[k], hi2[k] = c - 1.0 / 64, c + 1.0 / 64
        faces = self._faces(mat, lo, hi2, skip)
        b = Box(self.uniq(name), lo, hi2, faces, rot, origin)
        bone.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, rot=None, origin=None, skip=()):
        c, s = np.array(c, float), np.array(s, float)
        return self.box(bone, name, c - s / 2, c + s / 2, mat, rot=rot, origin=origin if origin is not None else c,
                        skip=skip)

    def plane(self, bone, name, c, s, face, mat, rot=None, origin=None):
        """Plan a une seule face visible des deux cotes (epaisseur nulle) ; face = la face dessinee."""
        c, s = np.array(c, float), np.array(s, float)
        ax = FACE_AXES[face][0][0]
        s[ax] = 0.0
        lo, hi = c - s / 2, c + s / 2
        faces = {f: None for f in FACES}
        opp = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}[face]
        faces[face] = self._spec(mat, face, lo, hi)
        faces[opp] = "null"
        b = Box(self.uniq(name), lo, hi, faces, rot, origin if origin is not None else c)
        bone.boxes.append(b)
        return b

    def beam(self, bone, name, a, b, w, h, mat, ext=0.0, roll=0.0):
        """Piece tournee de a vers b (axe local z), section w (x local) x h (y local), prolongee de ext."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        L = float(np.linalg.norm(d))
        d /= L
        rx = -math.degrees(math.asin(max(-1.0, min(1.0, d[1]))))
        ry = math.degrees(math.atan2(d[0], d[2]))
        c = (a + b) / 2
        return self.cbox(bone, name, c, (w, h, L + 2 * ext), mat, rot=(rx, ry, roll), origin=c)

    # ------------------------------------------------------------ materiaux
    def _faces(self, mat, lo, hi, skip=()):
        if isinstance(mat, dict):
            spec = {}
            for k, v in mat.items():
                if k == "all":
                    continue
                if k == "sides":
                    for f in ("north", "south", "west", "east"):
                        spec.setdefault(f, v)
                    continue
                if k == "ends":
                    continue
                spec[FACE_ALIAS.get(k, k)] = v
            base = mat.get("all")
            out = {}
            for f in FACES:
                m = spec.get(f, base)
                out[f] = None if (m is None or f in skip or FACE_ALIAS.get(f) in skip) else self._spec(m, f, lo, hi)
            return out
        return {f: (None if f in skip else self._spec(mat, f, lo, hi)) for f in FACES}

    def _spec(self, m, face, lo, hi):
        """Resout le materiau d'une face : (nom, mode, options)."""
        if m == "null":
            return "null"
        if isinstance(m, str) and "@" in m:
            # 1.54.11 (V1k) : matiere derivee « mat@suffixe » : meme motif et meme placage que mat (grain compris),
            # copie a part dans l'atlas, a son propre gain (gains_matiere["@suffixe"]), voir appliquer_gains_jeu
            base, suf = m.split("@", 1)
            r = self._spec(base, face, lo, hi)
            if r == "null":
                return r
            nom = r[0] + "@" + suf
            self.atlas.materials.setdefault(nom, self.atlas.materials[r[0]])
            self._derives.add(nom)
            return (nom,) + tuple(r[1:])
        if isinstance(m, tuple):
            if len(m) == 2:
                return (m[0], m[1], {})
            return m
        if m in vtex.GRAIN:
            hname, vname, endname = vtex.GRAIN[m]
            size = hi - lo
            long_ax = int(np.argmax(size))
            n_ax, (u_ax, _), (v_ax, _) = FACE_AXES[face][0][0], FACE_AXES[face][1], FACE_AXES[face][2]
            if long_ax == n_ax:
                # bout de la piece : bois de bout (ou metal), sauf piece plate (planche) ou les deux autres sont
                # plus grandes : on suit la plus grande des deux autres
                others = [k for k in range(3) if k != n_ax]
                if size[n_ax] > 1.6 * max(size[others[0]], size[others[1]]):
                    return (endname, "stretch", {})
                long_ax = others[0] if size[others[0]] >= size[others[1]] else others[1]
            if long_ax == u_ax:
                return (hname, "tile" if hname in TILE_GRAIN else "band", {})
            return (vname, "tile" if vname in TILE_GRAIN else "bandv", {})
        w, h = self.atlas.materials[m][:2]
        if m.startswith(("glow_lantern", "glow_window", "window", "emblem", "medallion", "lion_carved", "crate",
                         "hubcap", "hubface", "rimseg", "gearplate", "grille", "gauge", "door", "panel_red", "barrel_top",
                         "end", "dend", "glow_flame", "curtain", "sack")):
            return (m, "stretch", {})
        if m in ("rim", "spoke", "barrel", "roll", "rope"):
            return (m, "bandv" if h > w else "band", {})
        return (m, "tile", {})

    def face_uv(self, b, face):
        mat, mode, opt = b.faces[face]
        U, V, RW, RH = self.atlas.regions[mat]
        (ua, us), (va, vs) = FACE_AXES[face][1], FACE_AXES[face][2]

        def tiled(ax, sg, R0, RWd):
            start = b.lo[ax] if sg > 0 else b.hi[ax]
            w = (b.hi[ax] - b.lo[ax]) * PPB
            off = (sg * start * PPB) % RWd
            if w >= RWd:
                off, w = 0, RWd
            elif off + w > RWd:
                off = RWd - w
            return R0 + off, R0 + off + w

        if mode == "tile":
            u0, u1 = tiled(ua, us, U, RW)
            v0, v1 = tiled(va, vs, V, RH)
        elif mode == "band":
            u0, u1 = tiled(ua, us, U, RW)
            v0, v1 = V, V + RH
        elif mode == "bandv":
            u0, u1 = U, U + RW
            v0, v1 = tiled(va, vs, V, RH)
        else:
            fu0, fv0, fu1, fv1 = opt.get("sub", (0, 0, 1, 1))
            u0, v0, u1, v1 = U + fu0 * RW, V + fv0 * RH, U + fu1 * RW, V + fv1 * RH
        if opt.get("flip"):
            u0, u1 = u1, u0
        if opt.get("vflip"):
            v0, v1 = v1, v0
        return [round(u0, 4), round(v0, 4), round(u1, 4), round(v1, 4)], opt.get("rot", 0)

    def appliquer_gains_jeu(self):
        """1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py : zone_de, nom de la boîte et
        chaîne de ses os), comme v2lib (V2j) : chaque face prend le gain de sa zone (écart au gris × gain de saturation,
        puis × gain de luma ; 1 hors des zones corrigées, lueurs exclues). L'atlas n'a pas la place de doubler les grands
        matériaux : chacun prend en place le gain de la zone qui en couvre le plus (en surface), les faces des autres
        zones une copie du matériau d'origine à leur gain (vtex.Atlas.variantes). Renvoie le nombre de copies.
        1.54.11 (V1k) : gains par matière (gains_matiere) : une matière nommée y prend son gain sur toutes ses faces, à la
        place de celui de sa zone ; une matière dérivée « mat@suffixe » est toujours une copie, au gain « @suffixe »."""
        if not (self.gains_jeu or self.gains_matiere or self._derives):
            return 0
        sys.path.insert(0, os.path.join(ROOT, "tools", "montures"))
        from teinte_jeu import zone_de
        usage, faces, var = {}, [], {}
        for bn, b in self.all_boxes():
            chaine, x = [], bn
            while x is not None:
                chaine.append(x.name)
                x = x.parent
            z = zone_de(b.name, chaine)
            gz = tuple(self.gains_jeu.get(z, (1.0, 1.0)))
            taille = b.hi - b.lo
            for f in FACES:
                spec = b.faces[f]
                if spec is None or spec == "null" or spec[0].startswith("glow"):
                    continue
                if "@" in spec[0]:
                    base_d, suf = spec[0].split("@", 1)
                    var[spec[0]] = (base_d, tuple(self.gains_matiere.get("@" + suf, (1.0, 1.0))))
                    continue
                g = tuple(self.gains_matiere[spec[0]]) if spec[0] in self.gains_matiere else gz
                ax = FACE_AXES[f][0][0]
                aire = float(np.prod([taille[k] for k in range(3) if k != ax]))
                u = usage.setdefault(spec[0], {})
                u[g] = u.get(g, 0.0) + aire
                faces.append((b, f, g))
        base = {mat: max(u, key=lambda g: (u[g], g)) for mat, u in usage.items()}
        copie = set()
        for b, f, g in faces:
            spec = b.faces[f]
            if g == base[spec[0]]:
                continue
            if id(b) not in copie:  # des boîtes jumelles partagent parfois le même dictionnaire de faces
                b.faces = dict(b.faces)
                copie.add(id(b))
            nom = "%s~%.3f~%.3f" % (spec[0], g[0], g[1])
            var[nom] = (spec[0], g)
            b.faces[f] = (nom,) + tuple(spec[1:])
        self.atlas.variantes(var)  # copies prises sur l'atlas d'origine, avant les gains en place
        for mat, g in sorted(base.items()):
            if g != (1.0, 1.0):
                self.atlas.variantes({mat: (mat, g)}, en_place=True)
        return len(var)

    # ------------------------------------------------------------ export
    def all_boxes(self):
        out = []

        def walk(bn):
            for b in bn.boxes:
                out.append((bn, b))
            for c in bn.children:
                walk(c)
        walk(self.root)
        return out

    def cull_hidden(self):
        """Faces cachees : une face d'une boite non tournee entierement recouverte, juste a l'exterieur, par des
        boites opaques non tournees du MEME os (reunion exacte de rectangles) n'est pas exportee. Renvoie le nombre."""
        n = 0
        stack = [self.root]
        while stack:
            bn = stack.pop()
            stack.extend(bn.children)
            boxes = [b for b in bn.boxes if not b.rotated() and all(v != "null" for v in b.faces.values())]
            for a in boxes:
                for f in FACES:
                    if a.faces[f] is None or a.faces[f] == "null":
                        continue
                    ax, sg = FACE_AXES[f][0]
                    o1, o2 = [k for k in range(3) if k != ax]
                    p = a.hi[ax] if sg > 0 else a.lo[ax]
                    r0 = (a.lo[o1], a.hi[o1], a.lo[o2], a.hi[o2])
                    rects = []
                    for b in boxes:
                        if b is a:
                            continue
                        if sg > 0:
                            ok = b.lo[ax] <= p + 1e-6 and b.hi[ax] >= p + 2e-3
                        else:
                            ok = b.hi[ax] >= p - 1e-6 and b.lo[ax] <= p - 2e-3
                        if not ok:
                            continue
                        rr = (max(r0[0], b.lo[o1]), min(r0[1], b.hi[o1]), max(r0[2], b.lo[o2]), min(r0[3], b.hi[o2]))
                        if rr[1] - rr[0] > 1e-6 and rr[3] - rr[2] > 1e-6:
                            rects.append(rr)
                    if rects and _covered(r0, rects):
                        a.faces[f] = None
                        n += 1
        return n

    def to_json(self, png_bytes):
        ns = _uuid.uuid5(_uuid.NAMESPACE_URL, "medievalships/montures/" + self.id)
        counter = [0]

        def uid():
            counter[0] += 1
            return str(_uuid.uuid5(ns, str(counter[0])))

        def bb(p):
            return [round(float(p[0]) * 16, 4), round(float(p[1]) * 16, 4), round(float(p[2]) * 16, 4)]

        elements = []

        def group(bone):
            children = []
            for b in bone.boxes:
                faces = {}
                for f in FACES:
                    spec = b.faces[f]
                    if spec is None:
                        continue
                    if spec == "null":
                        faces[f] = {"uv": [0, 0, 0, 0], "texture": None}
                        continue
                    uv, r = self.face_uv(b, f)
                    fj = {"uv": uv, "texture": 0}
                    if r:
                        fj["rotation"] = r
                    faces[f] = fj
                if not any(v.get("texture") is not None for v in faces.values()):
                    continue
                u = uid()
                el = {"name": b.name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
                      "allow_mirror_modeling": True, "from": bb(b.lo), "to": bb(b.hi), "autouv": 0, "color": 0,
                      "origin": bb(b.origin), "faces": faces, "type": "cube", "uuid": u}
                if b.rotated():
                    el["rotation"] = [round(r, 4) for r in b.rot]
                elements.append(el)
                children.append(u)
            for c in bone.children:
                children.append(group(c))
            g = {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": uid(), "export": True,
                 "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                 "children": children}
            if any(abs(r) > 1e-6 for r in bone.rot):
                g["rotation"] = list(bone.rot)
            return g

        outliner = [group(self.root)]
        tname = "montures/%s.png" % self.id
        texture = {"path": "", "name": tname, "folder": "entity/montures", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": uid(),
                   "relative_path": "../../../textures/entity/montures/%s.png" % self.id,
                   "source": "data:image/png;base64," + base64.b64encode(png_bytes).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.id,
                "model_identifier": self.id, "visible_box": [8, 6, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}


def _covered(r0, rects):
    """Le rectangle r0 (u0, u1, v0, v1) est-il entierement couvert par la reunion des rectangles ?"""
    us = sorted({r0[0], r0[1]} | {r[0] for r in rects} | {r[1] for r in rects})
    vs = sorted({r0[2], r0[3]} | {r[2] for r in rects} | {r[3] for r in rects})
    for i in range(len(us) - 1):
        if us[i + 1] - us[i] < 1e-7 or us[i] < r0[0] - 1e-9 or us[i + 1] > r0[1] + 1e-9:
            continue
        cu = (us[i] + us[i + 1]) / 2
        for j in range(len(vs) - 1):
            if vs[j + 1] - vs[j] < 1e-7 or vs[j] < r0[2] - 1e-9 or vs[j + 1] > r0[3] + 1e-9:
                continue
            cv = (vs[j] + vs[j + 1]) / 2
            if not any(r[0] <= cu <= r[1] and r[2] <= cv <= r[3] for r in rects):
                return False
    return True


# ---------------------------------------------------------------- primitives communes
def wheel(m, parent, name, hub, r, width=0.26, n_rim=12, spokes=8, rim_h=0.17, hub_s=0.34, side=-1,
          spoke_w=0.06, plate=True, gear_teeth=False, mat_rim="iron", mat_hub="gold", mat_plate="gold"):
    """Roue a rayons dans le plan y-z (axe x), os name (pivot = moyeu). Jante de seize troncons epais (1.53 : un sur
    deux en crampon large, les autres en retrait), gros moyeu a platine carree (dents en option, sans depuis la 1.51
    comme sur la photo), chapeau de fer. 1.54.10 (V1i, photos) : rais et jantes en bois brun, bandage de fer sombre et
    fin sur la jante (bande de fer peinte en haut des flancs, roulement en fer sombre), moyeu (mat_hub) et platine
    (mat_plate) en fer ou en laiton selon la photo ; la geometrie ne change pas (mat_rim ne sert plus).
    side = signe de x de l'exterieur."""
    hub = np.array(hub, float)
    b = m.bone(name, parent, hub)
    n_rim = max(16, n_rim + n_rim % 2)  # 1.50.2 : jante vraiment ronde (16 troncons), toujours un troncon en bas
    # 1.53 (gros plan des photos) : roue massive. Jante d'un bloc, plus haute et plus large ; un troncon sur deux est
    # un crampon large qui porte au sol (celui du bas en est un), les autres sont en retrait ; rayons epais ; gros
    # moyeu a grande platine carree et chapeau de fer en saillie. Matieres : voir 1.54.10 ci-dessus.
    rim_h = rim_h * 1.35
    off = side * width * 0.1            # la roue s'elargit vers l'exterieur seulement : sa face interieure ne bouge pas
    hub = hub + np.array([off, 0, 0])
    width = width * 1.2
    spoke_w = 0.1
    hub_s = hub_s * 1.02
    da = 360.0 / n_rim
    rr = r - rim_h / 2
    seg = 2 * rr * math.tan(math.radians(da / 2)) * 1.04
    for i in range(n_rim):
        a = i * da                      # un troncon centre en bas (a = 180) : le point bas est exactement a -r
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        if i % 2 == 0:                  # crampon : pleine hauteur, plus large en travers
            c = hub + np.array([side * 0.03, rr * ca, rr * sa])
            m.cbox(b, name + "_jante", c, (width + 0.06, rim_h, seg), {"all": "rim", "east": "rimseg",
                                                                        "west": "rimseg", "up": "darkiron"},
                   rot=(a, 0, 0))
        else:                           # troncon en retrait de 0,03
            rc = rr - 0.015
            c = hub + np.array([0, rc * ca, rc * sa])
            m.cbox(b, name + "_jante", c, (width, rim_h - 0.03, seg), {"all": "rim", "east": "rimseg2",
                                                                        "west": "rimseg2", "up": "darkiron"},
                   rot=(a, 0, 0))
    # rayons de bois brun (1.54.10 ; laiton dore avant)
    r0 = hub_s * 0.45
    L = rr - rim_h * 0.4 - r0
    for i in range(spokes):
        a = i * 360.0 / spokes + 180.0 / spokes
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        rm = r0 + L / 2
        c = hub + np.array([0, rm * ca, rm * sa])
        m.cbox(b, name + "_rayon", c, (spoke_w, L, spoke_w), {"all": ("spoke", "bandv", {}), "up": "end",
                                                               "down": "end"}, rot=(a, 0, 0))
    # moyeu arrondi : vrai cylindre + grande platine + chapeau
    cyl12(m, b, name + "_moyeu", hub, hub_s * 0.42, width + 0.12, "x", mat_hub, step=0.012)
    if plate:
        px = hub + np.array([side * (width / 2 + 0.07), 0, 0])
        m.cbox(b, name + "_platine", px, (0.07, hub_s, hub_s), {"all": mat_plate, ("east" if side > 0 else "west"):
                                                                  "hubface"})
        m.cbox(b, name + "_platine2", px, (0.05, hub_s * 0.74, hub_s * 0.74), mat_plate, rot=(45, 0, 0))
        if gear_teeth:
            for k in range(8):
                a = k * 45.0
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                rt = hub_s * 0.62
                c = px + np.array([0, rt * ca, rt * sa])
                m.cbox(b, name + "_dent", c, (0.04, 0.07, 0.07), mat_plate, rot=(a, 0, 0))
    cap = hub + np.array([side * (width / 2 + 0.16), 0, 0])
    m.cbox(b, name + "_chapeau", cap, (0.1, hub_s * 0.46, hub_s * 0.46), {"all": "iron", ("east" if side > 0
                                                                                         else "west"): "hubcap"})
    m.cbox(b, name + "_chapeau2", cap - np.array([side * 0.012, 0, 0]), (0.076, hub_s * 0.46, hub_s * 0.46), "iron",
           rot=(45, 0, 0))
    return b


# ---------------------------------------------------------------- rendu hors jeu
def load_bbmodel(path):
    with open(path) as f:
        model = json.load(f)
    tex = []
    for t in model["textures"]:
        src = t["source"].split(",", 1)[1]
        tex.append(np.array(Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA")).astype(float))
    return model, tex


PREVIEW_FACES = {
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}


def build_quads(model, pose=None):
    """Quads du .bbmodel exporte (memes regles que BbModel / tools/preview.py), en blocs, AXES DE BLOCKBENCH
    (x vers l'est, avant vers -z). pose = {os: (rx, ry, rz) ajoutes a la rotation de repos}."""
    pose = pose or {}
    elements = {e["uuid"]: e for e in model["elements"]}
    quads = []

    def walk(group, chain):
        chain = [group] + chain
        for ch in group["children"]:
            if isinstance(ch, dict):
                walk(ch, chain)
            else:
                emit(elements[ch], chain)

    def transform(p, chain):
        for g in chain:
            o = np.array(g["origin"], float)
            rot = np.array(g.get("rotation", [0, 0, 0]), float) + np.array(pose.get(g["name"], (0, 0, 0)), float)
            if rot.any():
                p = rot_zyx(rot) @ (p - o) + o
        return p

    def emit(e, chain):
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        o = np.array(e.get("origin", [0, 0, 0]), float)
        R = rot_zyx(e.get("rotation", [0, 0, 0]))
        glow = e["name"].startswith("glow")
        for fname, face in e["faces"].items():
            if face.get("texture") is None:
                continue
            n, ud, vd = [np.array(x, float) for x in PREVIEW_FACES[fname]]
            corners, uvs = [], []
            u1, v1, u2, v2 = face["uv"]
            rr = face.get("rotation", 0)
            cuv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            for k, (cu, cv) in enumerate(cuv):
                p = np.empty(3)
                for ax in range(3):
                    if n[ax] != 0:
                        p[ax] = t[ax] if n[ax] > 0 else f[ax]
                    elif ud[ax] != 0:
                        lo, hi = (f[ax], t[ax]) if ud[ax] > 0 else (t[ax], f[ax])
                        p[ax] = lo + (hi - lo) * cu
                    else:
                        lo, hi = (f[ax], t[ax]) if vd[ax] > 0 else (t[ax], f[ax])
                        p[ax] = lo + (hi - lo) * cv
                p = R @ (p - o) + o
                p = transform(p, chain)
                corners.append(p / 16.0)
                kk = (k + rr // 90) % 4
                uvs.append((u1 + (u2 - u1) * cuv[kk][0], v1 + (v2 - v1) * cuv[kk][1]))
            quads.append((corners, uvs, glow, face["texture"], (e["name"], fname)))

    for g in model["outliner"]:
        walk(g, [])
    return quads


def visible_faces(quads, res=24):
    """Faces vues depuis 14 directions (rendus orthographiques a tampon d'identifiants) : ensemble de (element, face)."""
    pts = np.array([c for q in quads for c in q[0]])
    lo, hi = pts.min(0), pts.max(0)
    ctr = (lo + hi) / 2
    ext = float(np.linalg.norm(hi - lo)) + 0.5
    W = int(ext * res)
    seen = set()
    dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    dirs += [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for d in dirs:
        d = np.array(d, float)
        d /= np.linalg.norm(d)
        up0 = np.array([0, 1.0, 0]) if abs(d[1]) < 0.99 else np.array([0, 0, 1.0])
        right = np.cross(d, up0)
        right /= np.linalg.norm(right)
        up = np.cross(right, d)
        zb = np.full((W, W), np.inf)
        ib = np.full((W, W), -1, int)
        for qi, q in enumerate(quads):
            P = []
            for c in q[0]:
                v = c - ctr
                P.append(np.array([W / 2 + (v @ right) * res, W / 2 - (v @ up) * res, v @ d]))
            for tri in ((0, 1, 2), (0, 2, 3)):
                a, b, c = (P[i] for i in tri)
                xmin = int(max(0, math.floor(min(a[0], b[0], c[0]))))
                xmax = int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
                ymin = int(max(0, math.floor(min(a[1], b[1], c[1]))))
                ymax = int(min(W - 1, math.ceil(max(a[1], b[1], c[1]))))
                if xmin > xmax or ymin > ymax:
                    continue
                det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                if abs(det) < 1e-9:
                    continue
                gx, gy = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
                w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
                w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
                w2 = 1 - w0 - w1
                mk = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                if not mk.any():
                    continue
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                sub = zb[ymin:ymax + 1, xmin:xmax + 1]
                mk &= z < sub - 1e-4
                sub[mk] = z[mk]
                ib[ymin:ymax + 1, xmin:xmax + 1][mk] = qi
        for qi in np.unique(ib):
            if qi >= 0:
                seen.add(quads[qi][4])
    return seen


L0 = np.array([0.2, 1.0, -0.7]) / np.linalg.norm([0.2, 1.0, -0.7])
L1 = np.array([-0.2, 1.0, 0.7]) / np.linalg.norm([-0.2, 1.0, 0.7])
SUN = np.array([-0.45, 1.0, -0.35]) / np.linalg.norm([-0.45, 1.0, -0.35])


def _grass(px, pz):
    ix, iz = np.floor(px).astype(np.int64), np.floor(pz).astype(np.int64)
    h = (ix * 73856093) ^ (iz * 19349663)
    h = (h % 1000) / 1000.0
    sx, sz = np.floor(px * 16).astype(np.int64), np.floor(pz * 16).astype(np.int64)
    g = ((sx * 2654435761) ^ (sz * 40503)) % 997 / 997.0
    base = np.stack([88 + 18 * h + 22 * g, 136 + 20 * h + 26 * g, 52 + 10 * h + 14 * g], -1)
    return base


def render(quads, tex, W, H, eye, target, fov=30.0, bg="sky", shadow=True, bloom=True, light="mc", ortho=None,
           transparent=False):
    """Rendu logiciel (z-buffer, eclairage d'entite de Minecraft, lueurs en pleine lumiere avec halo)."""
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    up0 = np.array([0, 1, 0.0]) if abs(fwd[1]) < 0.99 else np.array([0, 0, -1.0])
    right = np.cross(fwd, up0)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    img = np.zeros((H, W, 3), float)
    alpha = np.zeros((H, W), float)
    ys, xs = np.mgrid[0:H, 0:W]
    if ortho:
        s = W / ortho
        dirs = np.broadcast_to(fwd, (H, W, 3))
        origins = eye + ((xs + 0.5 - W / 2) / s)[..., None] * right - ((ys + 0.5 - H / 2) / s)[..., None] * up
    else:
        dirs = fwd + ((xs + 0.5 - W / 2) / f)[..., None] * right - ((ys + 0.5 - H / 2) / f)[..., None] * up
        dirs = dirs / np.linalg.norm(dirs, axis=-1, keepdims=True)
        origins = np.broadcast_to(eye, (H, W, 3))
    ground = np.zeros((H, W), bool)
    if bg == "sky":
        t = np.clip((dirs[..., 1] + 0.05) / 0.6, 0, 1)
        sky = np.stack([178 - 60 * t, 208 - 40 * t, 246 - 6 * t], -1)
        img[:] = sky
        with np.errstate(divide="ignore", invalid="ignore"):
            tg = -origins[..., 1] / dirs[..., 1]
        ground = (dirs[..., 1] < -1e-4) & (tg > 0)
        gp = origins + dirs * np.where(ground, tg, 0)[..., None]
        gcol = _grass(gp[..., 0], gp[..., 2])
        dist = np.linalg.norm(gp - eye, axis=-1)
        haze = np.clip((dist - 25) / 60, 0, 0.6)[..., None]
        gcol = gcol * (1 - haze) + np.array([150, 185, 150]) * haze
        img[ground] = gcol[ground]
    else:
        img[:] = bg
    zbuf = np.full((H, W), np.inf)
    glowbuf = np.zeros((H, W, 3), float)
    texs = tex if isinstance(tex, list) else [tex]

    def project(p):
        d = p - eye
        x, y, z = d @ right, d @ up, d @ fwd
        if ortho:
            s = W / ortho
            return np.array([W / 2 + x * s, H / 2 - y * s, z])
        return np.array([W / 2 + x * f / max(z, 1e-6), H / 2 - y * f / max(z, 1e-6), z])

    def raster(P, cb):
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = (P[i] for i in tri)
            if min(a[2], b[2], c[2]) <= 0.05:
                continue
            xmin = int(max(0, math.floor(min(a[0], b[0], c[0]))))
            xmax = int(min(W - 1, math.ceil(max(a[0], b[0], c[0]))))
            ymin = int(max(0, math.floor(min(a[1], b[1], c[1]))))
            ymax = int(min(H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if xmin > xmax or ymin > ymax:
                continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
            w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
            w2 = 1 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if mask.any():
                cb(tri, a, b, c, w0, w1, w2, mask, ymin, ymax, xmin, xmax)

    # ombre portee au sol (projection des faces le long du soleil)
    if shadow and bg == "sky":
        smask = np.zeros((H, W), bool)
        for q in quads:
            corners = q[0]
            pts = [c - SUN * (c[1] / SUN[1]) for c in corners]
            P = [project(p) for p in pts]

            def cbs(tri, a, b, c, w0, w1, w2, mask, ymin, ymax, xmin, xmax):
                smask[ymin:ymax + 1, xmin:xmax + 1] |= mask
            raster(P, cbs)
        sm = Image.fromarray((smask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
        sm = np.asarray(sm, float) / 255.0
        img[ground] *= (1 - 0.38 * sm[ground])[..., None]

    for q in quads:
        corners, uvs, glow, ti = q[:4]
        tx_ = texs[ti if ti < len(texs) else 0]
        tw, th = tx_.shape[1], tx_.shape[0]
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n /= nn
        cen = sum(corners) / 4
        if ortho:
            if n @ fwd > 0:
                n = -n
        elif n @ (cen - eye) > 0:
            n = -n
        if glow:
            shade = 1.0
        elif light == "mc":
            shade = min(1.0, 0.4 + 0.6 * (max(0.0, n @ L0) + max(0.0, n @ L1)))
        else:
            shade = 0.55 + 0.45 * max(0.0, n @ SUN) + 0.1 * max(0.0, n[1])
        P = [project(c) for c in corners]

        def cb(tri, a, b, c, w0, w1, w2, mask, ymin, ymax, xmin, xmax, uvs=uvs, tx_=tx_, shade=shade, glow=glow,
               tw=tw, th=th):
            ua, ub, uc = (np.array(uvs[i]) for i in tri)
            if ortho:
                z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                uu = w0 * ua[0] + w1 * ub[0] + w2 * uc[0]
                vv = w0 * ua[1] + w1 * ub[1] + w2 * uc[1]
            else:
                iz = w0 / a[2] + w1 / b[2] + w2 / c[2]
                z = 1 / iz
                uu = (w0 * ua[0] / a[2] + w1 * ub[0] / b[2] + w2 * uc[0] / c[2]) * z
                vv = (w0 * ua[1] / a[2] + w1 * ub[1] / b[2] + w2 * uc[1] / c[2]) * z
            txi = np.clip(np.floor(uu).astype(int), 0, tw - 1)
            tyi = np.clip(np.floor(vv).astype(int), 0, th - 1)
            col = tx_[tyi, txi]
            mk = mask & (col[..., 3] > 127)
            sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
            mk &= z < sub - 1e-5
            if not mk.any():
                return
            sub[mk] = z[mk]
            region = img[ymin:ymax + 1, xmin:xmax + 1]
            region[mk] = col[..., :3][mk] * shade
            alpha[ymin:ymax + 1, xmin:xmax + 1][mk] = 1
            gb = glowbuf[ymin:ymax + 1, xmin:xmax + 1]
            gb[mk] = col[..., :3][mk] if glow else 0
        raster(P, cb)
    if bloom:
        g = Image.fromarray(np.clip(glowbuf, 0, 255).astype(np.uint8))
        r = max(2, int(W / 90))
        b1 = np.asarray(g.filter(ImageFilter.GaussianBlur(r)), float)
        b2 = np.asarray(g.filter(ImageFilter.GaussianBlur(r * 3)), float)
        img = img + 0.55 * b1 + 0.45 * b2 * np.array([1.0, 0.8, 0.5])
    img = np.clip(img, 0, 255).astype(np.uint8)
    if transparent:
        a = (alpha * 255).astype(np.uint8)
        return Image.fromarray(np.dstack([img, a]), "RGBA")
    return Image.fromarray(img)


def cam(yaw, pitch, dist, target, fov=30.0):
    """Camera en orbite : yaw 0 = face a l'avant (camera au nord, -z), 90 = cote gauche (ouest, -x)."""
    target = np.array(target, float)
    y, p = math.radians(yaw), math.radians(pitch)
    d = np.array([-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])
    return dict(eye=target + d * dist, target=target, fov=fov)


def cam_eye(yaw, dist, eye_h, look_up, center=(0.0, 0.0), aim_h=None, fov=30.0):
    """Camera a hauteur d'oeil eye_h, a dist blocs (a l'horizontale) du point center (x, z), regardant vers lui avec
    une inclinaison look_up (degres, positive vers le haut) : l'horizon tombe sous le milieu de l'image comme sur les
    images de reference."""
    y = math.radians(yaw)
    cx, cz = center
    eye = np.array([cx - math.sin(y) * dist, eye_h, cz - math.cos(y) * dist])
    fwd = np.array([math.sin(y), math.tan(math.radians(look_up)), math.cos(y)])
    return dict(eye=eye, target=eye + fwd * dist, fov=fov)


def font(size=18):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def label(im, text, xy=(10, 8), size=18, fill=(255, 250, 235)):
    d = ImageDraw.Draw(im)
    x, y = xy
    fn = font(size)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
        d.text((x + dx, y + dy), text, font=fn, fill=(20, 16, 12))
    d.text((x, y), text, font=fn, fill=fill)
    return im


# ---------------------------------------------------------------- audit
def audit(model_json, required, wheels=(), verbose=True):
    """Controles : os obligatoires, reperes vides, roues au sol, rien sous le sol, faces coplanaires qui se recouvrent
    (scintillement) entre boites non tournees, UV dans l'atlas, nombre de cubes."""
    problems = []
    groups = {}
    parents = {}

    def walk(g, parent):
        groups[g["name"]] = g
        parents[g["name"]] = parent
        for c in g["children"]:
            if isinstance(c, dict):
                walk(c, g["name"])
    for g in model_json["outliner"]:
        walk(g, None)
    for r in required:
        if r not in groups:
            problems.append("os manquant : " + r)
    for name, g in groups.items():
        if name.startswith(("seat_", "hitch_", "smoke_")) and g["children"]:
            problems.append("repere non vide : " + name)
    quads = build_quads(model_json)
    miny = min(min(c[1] for c in q[0]) for q in quads)
    if miny < -0.01:
        problems.append("sous le sol : y min %.3f" % miny)
    # roues : point bas au sol
    els = {e["uuid"]: e for e in model_json["elements"]}
    for w in wheels:
        g = groups.get(w)
        if g is None:
            continue
        sub = {"outliner": [g], "elements": model_json["elements"]}
        qs = build_quads(sub)
        lo = min(min(c[1] for c in q[0]) for q in qs)
        if abs(lo) > 0.03:
            problems.append("roue %s : point bas a %.3f" % (w, lo))
    # uv
    for e in model_json["elements"]:
        for fn, fc in e["faces"].items():
            if fc.get("texture") is None:
                continue
            u0, v0, u1, v1 = fc["uv"]
            if min(u0, u1) < -1e-3 or max(u0, u1) > TEX + 1e-3 or min(v0, v1) < -1e-3 or max(v0, v1) > TEX + 1e-3:
                problems.append("uv hors atlas : %s %s" % (e["name"], fn))
    # faces coplanaires (boites non tournees, chaine d'os sans rotation), seulement entre faces visibles
    vis = visible_faces(quads)
    flist = []
    for e in model_json["elements"]:
        if any(abs(r) > 1e-6 for r in e.get("rotation", [0, 0, 0])):
            continue
        f, t = np.array(e["from"], float) / 16, np.array(e["to"], float) / 16
        for fn, fc in e["faces"].items():
            if fc.get("texture") is None or (e["name"], fn) not in vis:
                continue
            (ax, sg) = FACE_AXES[fn][0]
            o = [k for k in range(3) if k != ax]
            p = t[ax] if sg > 0 else f[ax]
            flist.append((ax, sg, p, f[o[0]], t[o[0]], f[o[1]], t[o[1]], e["name"]))
    buckets = {}
    for fc in flist:
        buckets.setdefault((fc[0], fc[1], int(round(fc[2] * 32))), []).append(fc)
    seen = set()
    zf = []
    for key, lst in buckets.items():
        cand = list(lst)
        for dk in (-1, 1):
            cand2 = buckets.get((key[0], key[1], key[2] + dk), [])
            cand = cand + cand2
        for i, a in enumerate(lst):
            for b in cand:
                if a[7] == b[7]:
                    continue
                if abs(a[2] - b[2]) >= EPS:
                    continue
                ou = min(a[4], b[4]) - max(a[3], b[3])
                ov = min(a[6], b[6]) - max(a[5], b[5])
                if ou > 1e-4 and ov > 1e-4:
                    k = tuple(sorted((a[7], b[7]))) + (a[0], a[1])
                    if k not in seen:
                        seen.add(k)
                        zf.append("%s / %s (axe %d%s, %.3f)" % (a[7], b[7], a[0], "+" if a[1] > 0 else "-", a[2]))
    problems += ["faces coplanaires : " + z for z in zf]
    n = len(model_json["elements"])
    if verbose:
        print("  %s : %d cubes, %d faces, %d os, %d problemes" % (model_json["name"], n, len(quads), len(groups),
                                                                   len(problems)))
        for p in problems[:40]:
            print("    -", p)
        if len(problems) > 40:
            print("    ... (%d de plus)" % (len(problems) - 40))
    return problems, groups


def collisions(model, pose, moving, ignore=(), shrink=0.02, n=4):
    """Interpenetrations dans une pose : les elements des os de `moving` (et de leurs enfants) qui entrent dans un
    element fixe (hors prefixes `ignore`). Echantillonne chaque element mobile sur une grille n x n x n ; les boites
    fixes sont retrecies de `shrink` bloc (le simple contact n'est pas une faute). Renvoie [(mobile, fixe)]."""
    pose = pose or {}
    elements = {e["uuid"]: e for e in model["elements"]}
    placed = []                                       # (element, A, b, mobile?)

    def walk(group, chain, mob):
        chain = [group] + chain
        mob = mob or group["name"] in moving
        for ch in group["children"]:
            if isinstance(ch, dict):
                walk(ch, chain, mob)
            else:
                e = elements[ch]
                o = np.array(e.get("origin", [0, 0, 0]), float)
                Re = rot_zyx(e.get("rotation", [0, 0, 0]))

                def T(p, chain=chain, o=o, Re=Re):
                    p = Re @ (p - o) + o
                    for g in chain:
                        go = np.array(g["origin"], float)
                        rot = np.array(g.get("rotation", [0, 0, 0]), float) + np.array(pose.get(g["name"], (0, 0, 0)),
                                                                                       float)
                        if rot.any():
                            p = rot_zyx(rot) @ (p - go) + go
                    return p
                b = T(np.zeros(3))
                A = np.stack([T(np.eye(3)[k]) - b for k in range(3)], axis=1)
                placed.append((e, A, b, mob))
    for g in model["outliner"]:
        walk(g, [], False)
    statics = [(e, A, b) for (e, A, b, mob) in placed if not mob and not e["name"].startswith(tuple(ignore))]
    sb = []
    for e, A, b in statics:
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        sh = np.minimum(shrink * 16, (t - f) / 2 - 1e-6)
        sb.append((e["name"], A, b, f + sh, t - sh))
    hits = []
    grid = np.linspace(0, 1, n)
    for (e, A, b, mob) in placed:
        if not mob:
            continue
        f, t = np.array(e["from"], float), np.array(e["to"], float)
        pts = np.array([f + (t - f) * np.array([i, j, k]) for i in grid for j in grid for k in grid])
        world = pts @ A.T + b
        for (sn, SA, Sb, lo, hi) in sb:
            loc = (world - Sb) @ SA            # A orthonormale : inverse = transposee
            inside = np.all((loc > lo) & (loc < hi), axis=1)
            if inside.any():
                hits.append((e["name"], sn))
    return sorted(set(hits))


def swing_checks(names, cone=25.0, azimuts=8, ignore=()):
    """1.54.1 : les pendules `names` (os swing_*) au bout du cone, tous dans la meme pose comme le fait
    tools/montures/swing_check.py, dans `azimuts` directions, diagonales comprises (docs/MONTURES.md, « Les choses
    pendues se balancent »). Le balayage fin du cone se fait avec swing_check.py. `ignore` : les pieces fixes qui
    portent l'anneau (il tourne sur son crochet contre elles, ce que swing_check.py compte comme l'attache)."""
    out = []
    for q in range(azimuts):
        az = 360.0 * q / azimuts
        x, z = cone * math.cos(math.radians(az)), cone * math.sin(math.radians(az))
        out.append(("pendules %g deg azimut %d" % (cone, az), {n: (x, 0, z) for n in names}, list(names), list(ignore)))
    return out


# ---------------------------------------------------------------- ecriture et planches
def write_all(m, fiche, cams, ref_name, required, wheels, poses=(), icon_cam=None, checks=(),
              icon_hide=("shaft",)):
    """Ecrit texture, .bbmodel, fiche, icone ; audite ; rend la planche de comparaison et les vues."""
    os.makedirs(os.path.join(ASSETS, "textures/entity/montures"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "models/entity/montures"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "textures/item/montures"), exist_ok=True)
    os.makedirs(os.path.join(DATA, "montures"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    if m.gains_jeu or m.gains_matiere or m._derives:
        print("  teinte en jeu (gains par zone et par matière) :", m.appliquer_gains_jeu(), "matériaux recopiés")
    im = m.atlas.image()
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    png = buf.getvalue()
    tpath = os.path.join(ASSETS, "textures/entity/montures/%s.png" % m.id)
    with open(tpath, "wb") as f:
        f.write(png)
    culled = m.cull_hidden()
    print("  faces cachees retirees :", culled)
    mj = m.to_json(png)
    # 1.53.5 (revue en jeu) : faces confondues qui scintillaient (jonctions de jante, d'arceaux, de brancards...)
    # (boites droites : au moins 1/64 de bloc d'ecart, le seuil de l'audit ci-dessous). 1.54.4 : l'ordre voulu tient
    # (scintillement.NET) ; les maillons d'une chaine (chain) n'en ont pas : entre eux, l'ancien ordre
    print("  faces confondues reculees :", scintillement.corriger_bbmodel(mj, delta_droit=EPS * 16 + 0.01,
                                                                          tol_droit=EPS * 16, egaux=("maillon",)))
    mpath = os.path.join(ASSETS, "models/entity/montures/%s.bbmodel" % m.id)
    with open(mpath, "w") as f:
        json.dump(mj, f, indent=1, ensure_ascii=False)
        f.write("\n")
    fpath = os.path.join(DATA, "montures/%s.json" % m.id)
    with open(fpath, "w") as f:
        json.dump(fiche, f, indent=2, ensure_ascii=False)
        f.write("\n")
    problems, groups = audit(mj, required, wheels)
    for title, pose, moving, ignore in checks:
        hits = collisions(mj, pose, moving, ignore)
        print("  pose %-40s : %s" % (title, "rien ne traverse" if not hits else "%d contacts" % len(hits)))
        for h in hits[:12]:
            print("    x", h[0], "dans", h[1])
        if hits:
            problems.append("pose %s : %d interpenetrations" % (title, len(hits)))
    tex = [np.array(im.convert("RGBA")).astype(float)]
    quads = build_quads(mj)
    # comparaison
    rpath = os.path.join(REF, ref_name)
    ref = Image.open(rpath).convert("RGB") if os.path.exists(rpath) else Image.new("RGB", (800, 1000), (40, 38, 44))
    H = 650
    W = int(ref.width * H / ref.height)
    refr = ref.resize((W, H), Image.LANCZOS)
    rend = render(quads, tex, W, H, **cams["ref"])
    sheet = Image.new("RGB", (W * 2 + 12, H + 40), (24, 22, 26))
    sheet.paste(refr, (0, 40))
    sheet.paste(rend, (W + 12, 40))
    label(sheet, "Référence (planche, case %s)" % ref_name[:2], (10, 10))
    label(sheet, "Modèle %s (rendu hors jeu, même angle)" % m.id, (W + 22, 10))
    cpath = os.path.join(OUT, "comparaison_%s.png" % m.id)
    sheet.save(cpath)
    # vues
    views = []
    for title, c in cams["views"]:
        v = render(quads, tex, 480, 360, **c)
        label(v, title, (8, 6), 16)
        views.append(v)
    for title, pose, c in poses:
        qp = build_quads(mj, pose)
        v = render(qp, tex, 480, 360, **c)
        label(v, title, (8, 6), 16)
        views.append(v)
    cols = 3
    rows = (len(views) + cols - 1) // cols
    vs = Image.new("RGB", (480 * cols, 360 * rows), (24, 22, 26))
    for i, v in enumerate(views):
        vs.paste(v, ((i % cols) * 480, (i // cols) * 360))
    vpath = os.path.join(OUT, "vues_%s.png" % m.id)
    vs.save(vpath)
    # icone 32 x 32
    ic = icon(build_quads(strip_groups(mj, icon_hide)), tex, icon_cam or cams["ref"])
    ipath = os.path.join(ASSETS, "textures/item/montures/%s.png" % m.id)
    ic.save(ipath, optimize=True)
    ic.resize((256, 256), Image.NEAREST).save(os.path.join(OUT, "icone_%s_x8.png" % m.id))
    print("  ecrit :", os.path.relpath(mpath, ROOT), "|", cpath)
    return mj, problems


def strip_groups(model, names):
    """Copie du modele sans les os nommes (ni leurs enfants) : l'icone se passe des longs brancards."""
    def keep(g):
        return {**g, "children": [keep(c) if isinstance(c, dict) else c for c in g["children"]
                                  if not (isinstance(c, dict) and c["name"] in names)]}
    return {**model, "outliner": [keep(g) for g in model["outliner"] if g["name"] not in names]}


def icon(quads, tex, c):
    """Icone 32 x 32 : rendu de trois-quarts sur fond transparent, recadre, reduit, contour sombre."""
    c = dict(c)
    c.setdefault("light", "sun")                     # eclairage d'inventaire : flancs plus clairs qu'en monde
    big = render(quads, tex, 512, 512, bg=(0, 0, 0), shadow=False, bloom=False, transparent=True, **c)
    bbox = big.getbbox()
    big = big.crop(bbox)
    s = 30.0 / max(big.width, big.height)
    w, h = max(1, round(big.width * s)), max(1, round(big.height * s))
    small = big.resize((w, h), Image.LANCZOS)
    a = np.array(small).astype(float)
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
    # contraste un peu releve (lisibilite)
    rgbv = a[..., :3]
    mean = rgbv[a[..., 3] > 0].mean(axis=0) if (a[..., 3] > 0).any() else np.zeros(3)
    a[..., :3] = np.clip((rgbv - mean) * 1.25 + mean * 1.05, 0, 255)
    out = np.zeros((32, 32, 4), float)
    ox, oy = (32 - w) // 2, (32 - h) // 2 + (1 if h < 31 else 0)
    oy = min(oy, 32 - h)
    out[oy:oy + h, ox:ox + w] = a
    al = out[..., 3] > 0
    edge = np.zeros_like(al)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= np.roll(np.roll(al, dy, 0), dx, 1)
    edge &= ~al
    out[edge] = (34, 22, 14, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- pieces communes
def lantern(m, parent, idx, hook, w=0.28, gh=0.3, drop=0.06, frame="darkiron", cap="iron", glass="glow_lantern",
            ring=True, swing=None):
    """Lanterne carree suspendue : os lantern_<idx> (pivot = crochet), verre allume dans glow_<idx>.
    swing (1.54.1) : numero du pendule swing_<swing> qui l'enveloppe, de meme pivot (docs/MONTURES.md, « Les choses
    pendues se balancent ») ; rien ne bouge au repos. Renvoie (os, point haut de la cheminee).
    1.54.11 (V1k, revue A2j) : chapeau et socle amincis (0,05 + 0,06 + 0,06 -> 0,04 + 0,045 + 0,045) pour un verre plus
    haut a hauteur de lanterne presque egale ; les appelants passent un gh 25 % plus grand qu'avant (bache : 18 %, pour le
    cone de balancement)."""
    hook = np.array(hook, float)
    hx, hz = hook[0], hook[2]
    if swing is not None:
        parent = m.bone("swing_%d" % swing, parent, hook)
    b = m.bone("lantern_%d" % idx, parent, hook)
    y = hook[1]
    if ring:
        m.cbox(b, "anneau", (hx, y - 0.035, hz), (0.07, 0.07, 0.07), "iron")
        y -= 0.07
    m.box(b, "tige", (hx - 0.016, y - drop, hz - 0.016), (hx + 0.016, y, hz + 0.016), "iron")
    y -= drop
    # chapeau : bouton, pyramide a deux etages, toit
    m.box(b, "bouton", (hx - 0.035, y - 0.04, hz - 0.035), (hx + 0.035, y, hz + 0.035), cap)
    y -= 0.04
    t2, t1, ts = 0.04, 0.045, 0.045                 # 1.54.11 : epaisseurs du chapeau (deux etages) et du socle
    m.box(b, "chapeau2", (hx - w * 0.29, y - t2, hz - w * 0.29), (hx + w * 0.29, y, hz + w * 0.29), cap)
    m.cbox(b, "chapeau2", (hx, y - t2 / 2, hz), (w * 0.5, t2 * 0.8, w * 0.5), cap, rot=(0, 45, 0))
    y -= t2
    m.box(b, "chapeau", (hx - w * 0.58, y - t1, hz - w * 0.58), (hx + w * 0.58, y, hz + w * 0.58), cap)
    m.cbox(b, "chapeau", (hx, y - t1 / 2, hz), (w * 0.98, t1 * 0.84, w * 0.98), cap, rot=(0, 45, 0))  # 1.50.2 : rond
    y -= t1
    top_glass = y
    g = m.bone("glow_%d" % idx, b, (hx, top_glass - gh / 2, hz))
    m.box(g, "glow_verre", (hx - w * 0.45, top_glass - gh, hz - w * 0.45), (hx + w * 0.45, top_glass, hz + w * 0.45),
          {"all": glass, "up": "glow_flame", "down": "glow_flame"})
    m.cbox(g, "glow_verre", (hx, top_glass - gh / 2, hz), (w * 0.76, gh - 0.02, w * 0.76), glass, rot=(0, 45, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = hx + sx * w * 0.47, hz + sz * w * 0.47
            m.box(b, "montant", (cx - 0.024, top_glass - gh, cz - 0.024), (cx + 0.024, top_glass, cz + 0.024), frame)
    m.box(b, "socle", (hx - w * 0.55, top_glass - gh - ts, hz - w * 0.55),
          (hx + w * 0.55, top_glass - gh, hz + w * 0.55), cap)
    m.cbox(b, "socle", (hx, top_glass - gh - ts / 2, hz), (w * 0.94, ts * 0.84, w * 0.94), cap, rot=(0, 45, 0))
    m.box(b, "goutte", (hx - w * 0.2, top_glass - gh - ts - 0.04, hz - w * 0.2),
          (hx + w * 0.2, top_glass - gh - ts, hz + w * 0.2), cap)
    return b, np.array([hx, hook[1] - 0.07 - drop, hz])


def cyl12(m, bone, name, c, r, h, axis, mat, step=0.006):
    """Vrai cylindre a douze pans tangents (1.50.3) : six plaques minces tournees de 30 deg autour de axis, chacune
    portant deux pans opposes (demi-longueur r = apotheme, demi-largeur r tan 15). Les fonds sont decales de step
    pour ne jamais etre confondus."""
    c = np.array(c, float)
    ax = "xyz".index(axis)
    w = r * math.tan(math.radians(15.0))
    out = []
    for k in range(6):
        a = 30.0 * k + 15.0                    # aucune plaque dans les axes : pas de face confondue avec un voisin
        sz = [0.0, 0.0, 0.0]
        sz[ax] = h - step * k
        cr = [i for i in range(3) if i != ax]
        sz[cr[0]], sz[cr[1]] = 2 * r, 2 * w
        rot = [0.0, 0.0, 0.0]
        rot[ax] = a
        out.append(m.cbox(bone, name, c, sz, mat, rot=tuple(rot), origin=c))
    return out


def arch_pts(half, y0, rise, n):
    """Sommets d'un arc surbaisse (demi-ellipse) de n troncons, de +x vers -x (1.50.2)."""
    return [np.array([half * math.cos(math.pi * i / n), y0 + rise * math.sin(math.pi * i / n)]) for i in range(n + 1)]


def _chords(half, y0, rise, n):
    """(milieu, normale exterieure, longueur, angle de la corde autour de z) de chaque troncon d'un arc."""
    pts = arch_pts(half, y0, rise, n)
    out = []
    for p, q in zip(pts[:-1], pts[1:]):
        d = q - p
        ln = float(np.linalg.norm(d))
        mid = (p + q) / 2
        nrm = np.array([d[1], -d[0]]) / ln
        if nrm @ (mid - np.array([0.0, y0])) < 0:
            nrm = -nrm
        ang = math.degrees(math.atan2(d[1], d[0]))
        while ang > 90:
            ang -= 180
        while ang <= -90:
            ang += 180
        out.append((mid, nrm, ln, 0.0 if abs(ang) < 1e-6 else ang))
    return out


def arch(m, bone, name, half, y0, rise, z0, z1, n, t, mat, ext=0.006, hip=0.0, hip_mat=None):
    """Voute en n troncons plats tournes progressivement autour de z (1.50.2) : la face exterieure de chaque troncon
    s'appuie sur la corde entre deux sommets de arch_pts, l'epaisseur t va vers l'interieur. hip > 0 (1.50.3) : les
    troncons s'arretent a hip des bouts et des facettes a 45 deg (croupe) descendent vers un pignon en retrait de hip."""
    out = []
    za, zb = z0 + hip, z1 - hip
    for mid, nrm, ln, ang in _chords(half, y0, rise, n):
        c2 = mid - nrm * t / 2
        c = np.array([c2[0], c2[1], (za + zb) / 2])
        out.append(m.cbox(bone, name, c, (ln + 2 * ext, t, zb - za), mat, rot=(0, 0, ang) if ang else None,
                          origin=c))
        if hip > 0:
            for sgn, ze in ((-1, za), (1, zb)):
                beta = 45.0 * sgn                     # la normale de la facette penche vers le bout
                nf = np.array([nrm[0] / math.sqrt(2), nrm[1] / math.sqrt(2), sgn / math.sqrt(2)])
                o = np.array([mid[0] - nrm[0] * hip / 2, mid[1] - nrm[1] * hip / 2, ze + sgn * hip / 2])
                cc = o - nf * t / 2
                lf = ln * (1.0 - 0.5 * hip / max(half, 1e-6)) + 2 * ext
                out.append(m.cbox(bone, name + "_croupe", cc, (lf, t, hip * math.sqrt(2) + t * 0.5), hip_mat or mat,
                                  rot=(beta, 0, ang), origin=cc))
    return out


def arch_gable(m, bone, name, half, y0, rise, z0, z1, t, mat, n=8, n_arc=7, ring=0.18):
    """Pignon lisse d'une voute (1.50.3) : une couronne de plaques tournees suit exactement les cordes de l'arc (plus
    de crans) et des bandes horizontales remplissent le milieu, en retrait de 0,005 derriere la couronne."""
    off = t + 0.002                             # la couronne commence sous l'epaisseur des troncons de la voute
    for mid, nrm, ln, ang in _chords(half, y0, rise, n_arc):
        c2 = mid - nrm * (off + ring / 2)
        c = np.array([c2[0], c2[1], (z0 + z1) / 2])
        m.cbox(bone, name, c, (ln + 0.012, ring, z1 - z0 + 0.016), mat, rot=(0, 0, ang) if ang else None, origin=c)
    am, rm = half - off - ring * 0.5, rise - off - ring * 0.5
    n = max(1, min(n, int(rm / 0.04)))
    for k in range(n):
        fa, fb = k / n, (k + 1) / n if k < n - 1 else 1.0
        w = am * math.sqrt(max(0.0, 1.0 - fb * fb)) if k < n - 1 else am * 0.45
        if w > 0.02 and rm > 0.03:
            m.box(bone, name, (-w, y0 + rm * fa, z0 + 0.008), (w, y0 + rm * fb, z1 - 0.008), mat)


def bent_beam(m, bone, name, a, b, bend, w, h, mat, n=3):
    """Piece legerement courbee de a vers b en n troncons (courbe de Bezier quadratique dont le point de controle est
    le milieu de ab deplace de bend : la fleche au milieu vaut bend / 2) (1.50.2). Renvoie la fonction t -> point."""
    a, b, bend = np.array(a, float), np.array(b, float), np.array(bend, float)
    c = (a + b) / 2 + bend

    def at(t):
        return (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t ** 2 * b
    pts = [at(i / n) for i in range(n + 1)]
    e = min(w, h) * 0.35                    # recouvrement aux joints seulement : les bouts restent ou ils etaient
    for i, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
        d = (q - p) / np.linalg.norm(q - p)
        m.beam(bone, name, p - d * e * (i > 0), q + d * e * (i < n - 1), w, h, mat)
    return at


def round_posts(m, names, k=1.05):
    """Montants d'angle en quart de rond (1.50.3) : chaque boite verticale non tournee dont le nom (sans numero) est
    dans names est remplacee par trois plaques minces tournees autour de y (15, 45 et 75 deg dans le quart exterieur
    du coin, donne par les signes de x et z de son centre) : trois facettes tangentes a un quart de cercle."""
    tan15 = math.tan(math.radians(15.0))

    def walk(bn):
        new = []
        for b in bn.boxes:
            base = b.name.rstrip("0123456789")
            if base not in names or b.rotated():
                new.append(b)
                continue
            c, sz = (b.lo + b.hi) / 2, b.hi - b.lo
            r = min(sz[0], sz[2]) / 2 * k
            sx, sz_ = (1.0 if c[0] >= 0 else -1.0), (1.0 if c[2] >= 0 else -1.0)
            for i, psi in enumerate((15.0, 45.0, 75.0)):
                dx, dz = sx * math.cos(math.radians(psi)), sz_ * math.sin(math.radians(psi))
                a = math.degrees(math.atan2(-dz, dx))
                h = sz[1] - 0.008 * i
                nb = Box(b.name + ("" if i == 0 else "_f%d" % i), c - np.array([r, h / 2, r * tan15]),
                         c + np.array([r, h / 2, r * tan15]), b.faces, (0.0, a, 0.0), c)
                new.append(nb)
        bn.boxes = new
        for ch in bn.children:
            walk(ch)
    walk(m.root)


def galbe(m, bone, name, x, y, z0, z1, sx, mat, h=0.3, out=0.04, tuck=0.12, t=0.06):
    """Bas de caisse galbe (1.50.3) : trois rangs le long de z sur le flanc sx, de (x + out, y + h) jusqu'a
    (x - tuck, y), de plus en plus couches vers l'interieur (la caisse rentre vers le bas)."""
    pts = [(x + out * 0.4, y + h), (x + out, y + h * 0.62), (x + out * 0.3, y + h * 0.25), (x - tuck, y)]
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        xa, xb = sx * xa, sx * xb
        d = np.array([xb - xa, yb - ya])
        ln = float(np.linalg.norm(d))
        nrm = np.array([sx * abs(d[1]), (d[0] * sx) if False else 0.0])
        ang = math.degrees(math.atan2(d[1], d[0]))
        while ang > 90:
            ang -= 180
        while ang <= -90:
            ang += 180
        mid = np.array([(xa + xb) / 2, (ya + yb) / 2])
        nv = np.array([-d[1], d[0]]) / ln
        if nv[0] * sx < 0:
            nv = -nv
        c2 = mid - nv * t / 2
        c = np.array([c2[0], c2[1], (z0 + z1) / 2])
        m.cbox(bone, name, c, (ln + 0.02, t, z1 - z0), mat, rot=(0, 0, ang), origin=c)


def bevel_long(m, names, k=0.82):
    """Comme bevel, l'axe de chaque baguette etant la plus grande dimension de sa boite (1.50.3 : cadres en relief)."""
    for ax in "xyz":
        i = "xyz".index(ax)
        sel = set()

        def walk(bn):
            for b in bn.boxes:
                base = b.name.rstrip("0123456789")
                if base in names and not b.rotated() and int(np.argmax(b.hi - b.lo)) == i:
                    sel.add(b.name)
            for ch in bn.children:
                walk(ch)
        walk(m.root)
        if sel:
            _bevel_exact(m, sel, ax, k)


def _bevel_exact(m, full_names, axis, k):
    ax = "xyz".index(axis)
    cross = [i for i in range(3) if i != ax]
    rot = tuple(45.0 if i == ax else 0.0 for i in range(3))

    def walk(bn):
        for b in bn.boxes:
            if b.name in full_names and not b.rotated():
                c, sz = (b.lo + b.hi) / 2, b.hi - b.lo
                s = min(sz[cross[0]], sz[cross[1]]) * k
                for i in cross:
                    sz[i] = s
                b.lo, b.hi, b.rot, b.origin = c - sz / 2, c + sz / 2, rot, c
        for ch in bn.children:
            walk(ch)
    walk(m.root)


def bevel(m, names, axis="y", k=0.82):
    """Arrondit les aretes (1.50.2) : chaque boite non tournee dont le nom (sans numero) est dans names devient une
    baguette de section carree tournee de 45 deg autour de axis, centree au meme endroit (k : cote / plus petit cote)."""
    ax = "xyz".index(axis)
    cross = [i for i in range(3) if i != ax]
    rot = tuple(45.0 if i == ax else 0.0 for i in range(3))

    def walk(bn):
        for b in bn.boxes:
            base = b.name.rstrip("0123456789")
            if base in names and not b.rotated():
                c, sz = (b.lo + b.hi) / 2, b.hi - b.lo
                s = min(sz[cross[0]], sz[cross[1]]) * k
                for i in cross:
                    sz[i] = s
                b.lo, b.hi, b.rot, b.origin = c - sz / 2, c + sz / 2, rot, c
        for ch in bn.children:
            walk(ch)
    walk(m.root)


def crate(m, bone, c, s, yaw=0.0, mat="crate"):
    """Caisse aux aretes abattues (1.50.3) : trois boites croisees, chacune en retrait de b sur deux axes."""
    c, s = np.array(c, float), np.array(s, float)
    b = max(min(s) * 0.08, 0.02)
    rot = (0, yaw, 0) if yaw else None
    first = None
    for k in range(3):
        sk = s.copy()
        for i in range(3):
            if i != k:
                sk[i] -= 2 * b * (2.0 if (i - k) % 3 == 1 else 1.0)   # retraits differents : pas de faces confondues
        bx = m.cbox(bone, "caisse", c, sk, mat, rot=rot, origin=c)
        first = first or bx
    return first


def sack(m, bone, lo, hi, mat="sack"):
    """Sac arrondi (1.50.3) : panse a douze pans couchee le long de son plus grand cote, col resserre."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, s = (lo + hi) / 2, hi - lo
    ax = "x" if s[0] >= s[2] else "z"
    r = min(s[1], s[2] if ax == "x" else s[0]) / 2
    cc = c.copy()
    cc[1] = lo[1] + r
    cyl12(m, bone, "sac", cc, r * 0.97, (s[0] if ax == "x" else s[2]) * 0.92, ax, mat, step=0.01)


def trunk_lid(m, bone, c, w, d, rise=0.08, mat="leather"):
    """Couvercle bombe d'une malle (1.50.3) : voute de cinq troncons le long de z posee sur le dessus c."""
    c = np.array(c, float)
    arch(m, bone, "couvercle", w / 2, c[1], rise, c[2] - d / 2, c[2] + d / 2, 5, 0.04, mat)
    for z0 in (c[2] - d / 2 + 0.004, c[2] + d / 2 - 0.044):
        arch_gable(m, bone, "couvercle_bout", w / 2, c[1], rise, z0, z0 + 0.04, 0.04, mat, n=1, n_arc=5, ring=0.05)


def barrel(m, bone, c, r, h, axis="y"):
    """Tonneau : vrai cylindre a douze pans (1.50.3) ; axe y (debout) ou x / z (couche)."""
    c = np.array(c, float)
    if axis == "y":
        mat = {"all": ("barrel", "bandv", {}), "up": "barrel_top", "down": "barrel_top"}
    elif axis == "x":
        mat = {"all": ("barrel", "stretch", {"rot": 90}), "east": "barrel_top", "west": "barrel_top"}
    else:
        mat = {"all": ("barrel", "stretch", {"rot": 90}), "north": "barrel_top", "south": "barrel_top"}
    cyl12(m, bone, "tonneau", c, r * 0.85, h, axis, mat)


def plaque(m, bone, c, w, h, face, mat, thick=1.0 / 16, frame="trim", fw=0.035):
    """Plaque peinte (embleme) collee contre une paroi : face = cote vers l'exterieur, cadre d'or autour."""
    c = np.array(c, float)
    ax = FACE_AXES[face][0][0]
    sg = FACE_AXES[face][0][1]
    size = np.zeros(3)
    if ax == 0:
        size = np.array([thick, h, w])
    elif ax == 2:
        size = np.array([w, h, thick])
    else:
        size = np.array([w, thick, h])
    m.cbox(bone, "plaque", c, size, {"all": "planks", face: mat})
    if frame:
        off = np.zeros(3)
        off[ax] = sg * (thick / 2 + 0.012)
        fr = c + off
        if ax in (0, 2):
            ud = np.array([0, 0, 1.0]) if ax == 0 else np.array([1.0, 0, 0])
            for sy in (-1, 1):
                p = fr + np.array([0, sy * (h / 2 + fw / 2 - 0.01), 0])
                s = np.abs(ud) * (w + 2 * fw) + np.array([0, fw, 0]) + np.eye(3)[ax] * 0.03
                m.cbox(bone, "cadre", p, s, frame)
            for su in (-1, 1):
                p = fr + ud * su * (w / 2 + fw / 2 - 0.01)
                s = np.abs(ud) * fw + np.array([0, h - 0.02, 0]) + np.eye(3)[ax] * 0.03
                m.cbox(bone, "cadre", p, s, frame)


def post(m, bone, x, z, y0, y1, s=0.14, mat="beam", cap="gold", capsize=0.04):
    """Poteau carre avec bagues de laiton en haut et en bas."""
    m.box(bone, "poteau", (x - s / 2, y0, z - s / 2), (x + s / 2, y1, z + s / 2), mat)
    if cap:
        m.box(bone, "bague", (x - s / 2 - 0.02, y1 - 0.06 - capsize, z - s / 2 - 0.02),
              (x + s / 2 + 0.02, y1 - 0.06, z + s / 2 + 0.02), cap)
        m.box(bone, "bague", (x - s / 2 - 0.02, y0 + 0.02, z - s / 2 - 0.02),
              (x + s / 2 + 0.02, y0 + 0.02 + capsize, z + s / 2 + 0.02), cap)


def gear(m, parent, name, c, r, axis="x", th=0.05, teeth=10, mat="gold"):
    """Engrenage de laiton (os name, pivot au centre, axe x / y / z) : disque octogonal, dents, moyeu."""
    c = np.array(c, float)
    b = m.bone(name, parent, c)
    if axis == "x":
        size = (th, r * 1.5, r * 1.5)
        rr = lambda a: (a, 0, 0)  # noqa: E731
        radial = lambda a: np.array([0, math.cos(math.radians(a)), math.sin(math.radians(a))])  # noqa: E731
        tsz = (th, r * 0.28, r * 0.3)
        hsz = (th + 0.04, r * 0.5, r * 0.5)
    elif axis == "z":
        size = (r * 1.5, r * 1.5, th)
        rr = lambda a: (0, 0, a)  # noqa: E731
        radial = lambda a: np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0])  # noqa: E731
        tsz = (r * 0.3, r * 0.28, th)
        hsz = (r * 0.5, r * 0.5, th + 0.04)
    else:
        size = (r * 1.5, th, r * 1.5)
        rr = lambda a: (0, a, 0)  # noqa: E731
        radial = lambda a: np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])  # noqa: E731
        tsz = (r * 0.3, th, r * 0.28)
        hsz = (r * 0.5, th + 0.04, r * 0.5)
    m.cbox(b, "engrenage", c, size, mat)
    m.cbox(b, "engrenage", c, tuple(s - (0.004 if s == th else 0) for s in size), mat, rot=rr(45))
    for k in range(teeth):
        a = k * 360.0 / teeth
        m.cbox(b, "dent", c + radial(a) * r * 0.98, tsz, mat, rot=rr(a))
    m.cbox(b, "axe", c, hsz, "iron")
    return b


def chain(m, bone, a, b, n=None, link=0.07, th=0.025, mat="iron"):
    """Chaine de maillons alternes de a vers b."""
    a, b = np.array(a, float), np.array(b, float)
    L = float(np.linalg.norm(b - a))
    n = n or max(2, int(L / (link * 0.8)))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0, p1 = a + (b - a) * t0, a + (b - a) * t1
        m.beam(bone, "maillon", p0, p1, th if i % 2 else link * 0.6, link * 0.6 if i % 2 else th, mat, ext=0.01)


def bench(m, bone, x0, x1, y, z, d=0.42, back=None, mat="beam", cushion="cushion", legs=True):
    """Banquette : assise a y (dessus du coussin), profondeur d centree en z ; back = (hauteur, cote +1/-1 en z)."""
    m.box(bone, "assise", (x0, y - 0.16, z - d / 2), (x1, y - 0.08, z + d / 2), mat)
    m.box(bone, "coussin", (x0 + 0.03, y - 0.08, z - d / 2 + 0.03), (x1 - 0.03, y, z + d / 2 - 0.02), cushion)
    if back:
        hb, sz = back
        zb = z + sz * (d / 2 - 0.04)
        m.box(bone, "dossier", (x0, y - 0.08, zb - 0.05), (x1, y + hb, zb + 0.05), mat)
        zc0, zc1 = (zb - 0.09, zb - 0.05) if sz > 0 else (zb + 0.05, zb + 0.09)
        m.box(bone, "dossier_coussin", (x0 + 0.04, y + 0.02, zc0), (x1 - 0.04, y + hb - 0.05, zc1), cushion)
