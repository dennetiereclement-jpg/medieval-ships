"""wrecklib : epaves des navires de Medieval Ships (1.38.0). API FIGEE apres la phase fondation (voir README.md).

Une epave = le .bbmodel du navire (jamais copie) + un PATCH geometrique calcule ici : elements retires (plages d'indices),
elements ajoutes (morceaux des planches trouees, eclats, parties deplacees, details de variante), os ajoutes (poses), pose
de repos (gite, assiette, enfouissement), zones de voiles dechirees. Le jeu (Java) applique le patch au chargement.

    import wrecklib as W
    wk = W.Wreck("galleon")                                    # charge le navire (blocs : x = -bbX/16, y = bbY/16, z = -bbZ/16,
                                                               # proue vers +z), ses textures, l'index de ses elements
    wk.info()                                                  # os, nombres d'elements, bornes (aide a viser)
    wk.pose(roll=16, pitch=-2.5, bury=1.4)                     # gite, assiette, enfouissement (degres, blocs)
    wk.hole((4.2, 2.0, -3.0), (1.0, 1.6, 2.2), bones=["hull"]) # trou : planches coupees, UV recalculees, bords dechiquetes
    wk.break_off(["mainmast"], at=(0, 14, -1.5), rotate=[("z", 75)], name="mat_grand")   # mat brise couche
    wk.move(wk.select(bones=["cannon_l2"]), pivot=..., rotate=[("x", 90)], name="canon_renverse")
    wk.jostle(wk.select(bones=["deck"], region=W.Ball((0, 3, 2), 1.5)), angle=12, seed=3)  # planches soulevees
    wk.deform(wk.select(bones=["balloon"]), W.sag(...))       # enveloppe affaissee
    wk.tear(bones=["sail_main_course"], amount=0.42)           # trous alpha dans la texture (voiles dechirees)
    V = wk.variant("sous_marine"); V.algae(p, h=1.4) ...       # details par variante (os only_<variante>_*)
    wk.collide(include=[...], exclude=[...])                   # boites de collision (voxels 1/4 bloc fusionnes)
    wk.spot("trou_dehors", (x, y, z))                          # points nommes pour les tests en jeu
    wk.finish()                                                # patch, 4 descripteurs, icones, planches, audit

Les os, elements, points sont donnes en BLOCS dans le repere du MODELE (avant la pose), sauf mention "monde" (repere du
prop pose : y = 0 le niveau du bloc d'ancrage, +z la proue vers le joueur).
"""
import copy
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wreck_atlas as WA  # noqa: E402
import wreck_render as WR  # noqa: E402
import wreck_texture as WT  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = os.environ.get("WRECK_OUT", "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad/out138")
VARIANTS = WT.VARIANTS
VARIANT_FR = {"classique": "classique", "sous_marine": "sous-marine", "jungle": "jungle", "maudite": "maudite", "fantome": "fantôme"}
VARIANT_EN = {"classique": "Classic", "sous_marine": "Sunken", "jungle": "Jungle", "maudite": "Cursed", "fantome": "Ghost"}
# la variante maudite prend les materiaux et teintes de la variante necrotique des decors (violet)
CURSE = {"maudite": "necrotique"}
# cles des anciennes variantes maudites (7 variantes, jusqu'a la 1.38.0 finale) : ignorees avec un avertissement (aucun
# detail cree), maudite_necrotique lue comme maudite. Leurs fichiers (descripteurs, icones, registre) sont supprimes.
RETIRED = ("maudite_sang", "maudite_impie", "maudite_spectral")
ALIASES = {"maudite_necrotique": "maudite"}
OBSOLETE_VARIANTS = RETIRED + ("maudite_necrotique",)
# (id, nom FR du navire = 2e argument de ShipType, nom EN) : la liste fixe de WreckTypes.SHIPS
SHIPS = [
    ("galley", "galère", "Medieval Galley"), ("galleon", "grand galion", "Great Galleon"),
    ("warship", "grand vaisseau de guerre", "Great Warship"), ("medieval_galley", "galère rouge", "Red Medieval Galley"),
    ("steam_paddleboat", "bateau à roue à vapeur", "Steam Paddleboat"), ("elven_sailboat", "voilier elfique", "Elven Sailboat"),
    ("steampunk_airship", "dirigeable steampunk", "Steampunk Airship"), ("nautilus", "Nautilus", "Nautilus"),
    ("old_corsair", "Vieux Corsaire", "Old Corsair"), ("sky_leviathan", "Léviathan des Cieux", "Sky Leviathan"),
    ("crystal_airship", "Grand Dirigeable de Cristal", "Crystal Airship"), ("rustic_skiff", "Navire Volant Rustique", "Rustic Skyskiff"),
    ("dragon_junk", "Jonque du Dragon", "Dragon Junk"), ("hot_air_balloon", "montgolfière steampunk", "Steampunk Hot-Air Balloon"),
    ("blue_frigate", "grand navire aux voiles bleues", "Blue-Sailed Frigate"), ("rowboat", "petite barque", "Rowboat"),
    ("trade_sloop", "petit voilier de commerce", "Trade Sloop"), ("royal_lion_ship", "navire royal au lion", "Royal Lion Ship"),
    ("fortress_ship", "navire forteresse", "Fortress Ship"), ("gear_steamship", "navire à vapeur à engrenages", "Gear Steamship"),
]
# navire de base -> (fantome, nom FR, nom EN) : l'epave fantome a la geometrie de l'epave de son navire de base
GHOSTS = {"medieval_galley": ("ghost_viking", "drakkar fantôme", "Ghost Viking Ship"), "trade_sloop": ("ghost_sloop", "sloop fantôme", "Ghost Sloop")}
DETAILS_TEXTURE = {"name": "wreck_details.png", "path": "textures/entity/wreck_details.png", "uv_width": WA.SIZE, "uv_height": WA.SIZE}
FACES = {  # normale, direction u, direction v (axes de l'element, comme BbModel.FACE_AXES)
    "north": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
OPP = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}
PX = 1.0 / 16
MIN_DIM = 1.0 / 64            # plus petite epaisseur d'un cube (audit)
NON_STRUCTURAL = ("rope", "sail", "flag", "lantern", "net", "streamer", "pennant", "jib", "only_", "detail", "fx_", "brace", "chain",
                  "propeller", "prop_", "line_", "suspension", "rigging", "shroud", "stay", "wave_", "sway_", "flicker_", "pulse_")


# ---------------------------------------------------------------- algebre
def rot_zyx(deg):
    """Rotation Blockbench (ordre ZYX : R = Rz Ry Rx, degres) : la meme que BbModel.rotationMatrix."""
    a, b, c = [math.radians(float(d)) for d in deg]
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa],
                     [sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa],
                     [-sb, cb * sa, cb * ca]])


def euler_zyx(R):
    """Angles Blockbench (degres) d'une rotation : inverse de rot_zyx."""
    sb = -R[2, 0]
    sb = max(-1.0, min(1.0, sb))
    b = math.asin(sb)
    if abs(math.cos(b)) > 1e-6:
        a = math.atan2(R[2, 1], R[2, 2])
        c = math.atan2(R[1, 0], R[0, 0])
    else:
        a = math.atan2(-R[1, 2], R[1, 1])
        c = 0.0
    return [math.degrees(a), math.degrees(b), math.degrees(c)]


D = np.diag([-1.0, 1.0, -1.0])   # bb <-> modele (sans l'echelle 1/16) : une rotation (det +1)


def to_bb(p):
    """Point du modele (blocs) -> Blockbench (pixels)."""
    p = np.asarray(p, float)
    return np.array([-16 * p[0], 16 * p[1], -16 * p[2]]) if p.ndim == 1 else p * np.array([-16, 16, -16.0])


def to_model(p):
    """Point Blockbench (pixels) -> modele (blocs)."""
    p = np.asarray(p, float)
    return p * np.array([-1, 1, -1.0]) / 16


def axis_rot(axis, deg):
    """Rotation (droite) autour d'un axe du modele : "x", "y", "z" ou un vecteur."""
    if isinstance(axis, str):
        axis = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    t = math.radians(deg)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def steps_rot(steps):
    """Rotation du modele d'une liste de pas [("z", 75), ("x", -10)] appliques dans l'ordre (ou d'une matrice 3x3)."""
    if steps is None:
        return np.eye(3)
    if isinstance(steps, np.ndarray):
        return steps
    R = np.eye(3)
    for ax, deg in steps:
        R = axis_rot(ax, deg) @ R
    return R


def model_rot_to_bb(Rm):
    return D @ Rm @ D


class Pose:
    """Pose de repos (meme formule que WreckPatch.Pose.apply) : roulis (z), puis tangage (x), puis lacet (y), puis offset, - bury."""

    def __init__(self, roll=0.0, pitch=0.0, yaw=0.0, bury=0.0, offset=(0.0, 0.0, 0.0)):
        self.roll, self.pitch, self.yaw, self.bury = float(roll), float(pitch), float(yaw), float(bury)
        self.offset = np.asarray(offset, float)

    def R(self):
        return axis_rot("y", self.yaw) @ axis_rot("x", self.pitch) @ axis_rot("z", self.roll)

    def apply(self, p):
        p = np.asarray(p, float)
        q = p @ self.R().T
        return q + self.offset + np.array([0, -self.bury, 0])

    def inverse_dir(self, d):
        return np.asarray(d, float) @ self.R()

    def to_json(self):
        return {"roll": round(self.roll, 3), "pitch": round(self.pitch, 3), "yaw": round(self.yaw, 3), "bury": round(self.bury, 4),
                "offset": [round(float(x), 4) for x in self.offset]}


# ---------------------------------------------------------------- regions de selection (repere du modele, blocs)
class Ball:
    def __init__(self, c, r):
        self.c, self.r = np.asarray(c, float), np.asarray(r, float) * np.ones(3)

    def inside(self, P):
        return (((np.atleast_2d(P) - self.c) / self.r) ** 2).sum(1) <= 1.0


class Box:
    def __init__(self, lo, hi):
        self.lo, self.hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)

    def inside(self, P):
        P = np.atleast_2d(P)
        return np.all((P >= self.lo) & (P <= self.hi), axis=1)


class Half:
    """Demi-espace : les points du cote de la normale (point du plan, normale)."""

    def __init__(self, p, n):
        self.p, self.n = np.asarray(p, float), np.asarray(n, float) / np.linalg.norm(n)

    def inside(self, P):
        return (np.atleast_2d(P) - self.p) @ self.n >= 0


# ---------------------------------------------------------------- deformations (enveloppes de dirigeable)
def sag(base_y, factor=0.5, droop=0.0, center=(0, 0, 0), length=10.0, lean=(0.0, 0.0)):
    """Affaissement : y ramene vers base_y (facteur), le milieu de la longueur (z) plus bas de `droop` blocs, un devers
    (decalage x proportionnel a la hauteur perdue : lean = (dx par bloc perdu, dz par bloc perdu))."""
    c = np.asarray(center, float)

    def f(P):
        P = np.atleast_2d(np.asarray(P, float)).copy()
        lost = (P[:, 1] - base_y) * (1 - factor)
        P[:, 1] = base_y + (P[:, 1] - base_y) * factor
        u = np.clip((P[:, 2] - c[2]) / max(1e-6, length / 2), -1, 1)
        P[:, 1] -= droop * (1 - u * u)
        P[:, 0] += lean[0] * lost
        P[:, 2] += lean[1] * lost
        return P
    return f


def wrinkle(amp=0.25, freq=1.3, seed=0):
    """Plis : petits deplacements lisses (bruit de sinus) en x, y, z."""
    rng = np.random.default_rng(seed)
    ph = rng.random((3, 3)) * 6.283
    fr = (0.6 + rng.random((3, 3))) * freq

    def f(P):
        P = np.atleast_2d(np.asarray(P, float)).copy()
        out = P.copy()
        for i in range(3):
            out[:, i] += amp * (np.sin(P[:, 0] * fr[i, 0] + ph[i, 0]) * np.sin(P[:, 1] * fr[i, 1] + ph[i, 1]) * np.sin(P[:, 2] * fr[i, 2] + ph[i, 2]))
        return out
    return f


def chain(*fs):
    def f(P):
        for g in fs:
            P = g(P)
        return P
    return f


# ---------------------------------------------------------------- elements
class Elem:
    """Un cube : boite locale [lo, hi] (pixels Blockbench), transformation monde bb = R p + t, faces (uv, texture, rotation),
    groupe d'arrivee (None : a sa place d'origine), chaine de noms d'os d'origine (selection), sorte."""
    __slots__ = ("src", "name", "faces", "lo", "hi", "R", "t", "group", "chain", "kind", "alive", "uid")

    def __init__(self, src, name, faces, lo, hi, R, t, group, chain, kind):
        self.src, self.name, self.faces = src, name, faces
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)
        self.R, self.t = np.asarray(R, float), np.asarray(t, float)
        self.group, self.chain, self.kind, self.alive = group, chain, kind, True
        self.uid = None

    def corners_bb(self):
        lo, hi = self.lo, self.hi
        c = np.array([[lo[0] if i & 1 == 0 else hi[0], lo[1] if i & 2 == 0 else hi[1], lo[2] if i & 4 == 0 else hi[2]] for i in range(8)])
        return c @ self.R.T + self.t

    def center_bb(self):
        return self.R @ ((self.lo + self.hi) / 2) + self.t

    def size(self):
        return self.hi - self.lo


def _face_uv_slice(face, fname, lo, hi, plo, phi):
    """Les uv d'une face du morceau [plo, phi] d'une boite [lo, hi] (rotation de face comprise)."""
    n, ud, vd = [np.array(x) for x in FACES[fname]]
    au, av = int(np.argmax(np.abs(ud))), int(np.argmax(np.abs(vd)))

    def param(axis, sign, x):
        L = hi[axis] - lo[axis]
        if L <= 1e-12:
            return 0.0
        return (x - lo[axis]) / L if sign > 0 else (hi[axis] - x) / L
    s0, s1 = sorted((param(au, ud[au], plo[au]), param(au, ud[au], phi[au])))
    t0, t1 = sorted((param(av, vd[av], plo[av]), param(av, vd[av], phi[av])))
    u1, v1, u2, v2 = [float(x) for x in face["uv"]]
    r = int(face.get("rotation", 0) or 0) // 90 % 4
    cu, cv = (0, 1, 1, 0), (0, 0, 1, 1)
    # uv d'un coin geometrique k du rectangle d'origine
    corner = [(u1 + (u2 - u1) * cu[(k + r) % 4], v1 + (v2 - v1) * cv[(k + r) % 4]) for k in range(4)]

    def uv_at(s, t):
        a = (corner[0][0] + (corner[1][0] - corner[0][0]) * s, corner[0][1] + (corner[1][1] - corner[0][1]) * s)
        b = (corner[3][0] + (corner[2][0] - corner[3][0]) * s, corner[3][1] + (corner[2][1] - corner[3][1]) * s)
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    T = [uv_at(s0 + (s1 - s0) * cu[k], t0 + (t1 - t0) * cv[k]) for k in range(4)]
    k0, k2 = (-r) % 4, (2 - r) % 4
    nf = dict(face)
    nf["uv"] = [round(T[k0][0], 4), round(T[k0][1], 4), round(T[k2][0], 4), round(T[k2][1], 4)]
    return nf


# ---------------------------------------------------------------- le navire et son epave
class Wreck:
    def __init__(self, ship, unlight=True, verbose=True):
        if ship not in [s[0] for s in SHIPS]:
            raise ValueError("navire inconnu : " + ship)
        self.ship = ship
        self.french = dict((s[0], s[1]) for s in SHIPS)[ship]
        self.english = dict((s[0], s[2]) for s in SHIPS)[ship]
        self.path = os.path.join(ASSETS, "models/entity/%s.bbmodel" % ship)
        with open(self.path, "rb") as f:
            raw = f.read()
        self.hash = hashlib.sha1(raw).hexdigest()
        self.model = json.loads(raw.decode("utf-8"))
        self.n_src = len(self.model["elements"])
        self.textures = []
        for t in self.model.get("textures", []):
            name = t.get("name", ship + ".png")
            p = os.path.join(ASSETS, "textures/entity", name if name.endswith(".png") else name + ".png")
            self.textures.append(np.array(Image.open(p).convert("RGBA")))
        if not self.textures:
            self.textures.append(np.array(Image.open(os.path.join(ASSETS, "textures/entity/%s.png" % ship)).convert("RGBA")))
        self.tex_sizes = [(t.get("uv_width", self.model["resolution"]["width"]), t.get("uv_height", self.model["resolution"]["height"]))
                          for t in self.model.get("textures", [])] or [(self.model["resolution"]["width"], self.model["resolution"]["height"])]
        self.atlas_index = len(self.tex_sizes)       # indice de texture de l'atlas des details dans le modele patche
        self.atlas = WA.load()
        self.groups = []         # os ajoutes : dict(name, origin (bb), R (bb), parent, elems)
        self.posed = Pose()
        self.auto_offset = True
        self.tears = []
        self.spots = {}
        self.colliders = None
        self.light = 0
        self.extent_pad = 0.25
        self.counters = {}
        self._retired_warned = set()
        self._tex_cache = {}
        self.seed = WT.fnv1a(ship)
        self._root_groups = {}
        self.els = []
        self._load(unlight)
        if verbose:
            print("%s : %d elements, %d textures, %d os" % (ship, self.n_src, len(self.textures), len(self.bones())))

    # ------------------------------------------------------------ chargement
    def _load(self, unlight):
        elements = self.model["elements"]
        index = {e["uuid"]: i for i, e in enumerate(elements)}
        placed = [None] * len(elements)

        def walk(g, chain, M):
            if g.get("visibility") is False:
                return
            o = np.array(g.get("origin", [0, 0, 0]), float)
            Rg = rot_zyx(g.get("rotation", [0, 0, 0]))
            # M : (R, t) de la chaine jusqu'a ce groupe (applique apres)
            R0, t0 = M
            R = R0 @ Rg
            t = R0 @ (o - Rg @ o) + t0
            names = [g["name"]] + chain
            for ch in g.get("children", []):
                if isinstance(ch, dict):
                    walk(ch, names, (R, t))
                else:
                    i = index.get(ch)
                    if i is not None:
                        placed[i] = (names, R, t)
        for g in self.model["outliner"]:
            if isinstance(g, dict):
                walk(g, [], (np.eye(3), np.zeros(3)))
        for i, e in enumerate(elements):
            if placed[i] is None or e.get("visibility") is False or e.get("type", "cube") != "cube":
                self.els.append(None)
                continue
            names, Rc, tc = placed[i]
            infl = float(e.get("inflate", 0) or 0)
            lo = np.array(e["from"], float) - infl
            hi = np.array(e["to"], float) + infl
            lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
            Re = rot_zyx(e.get("rotation", [0, 0, 0]))
            oe = np.array(e.get("origin", [0, 0, 0]), float)
            R = Rc @ Re
            t = Rc @ (oe - Re @ oe) + tc
            faces = {k: dict(v) for k, v in e["faces"].items() if v.get("texture") is not None}
            for v in faces.values():
                v["texture"] = int(v["texture"]) if not isinstance(v["texture"], bool) else 0
            el = Elem(i, e.get("name", "cube"), faces, lo, hi, R, t, None, names, "src")
            self.els.append(el)
        if unlight:
            # les lanternes d'un navire abandonne sont eteintes : les cubes glow* deviennent unlit_* (eclaires par le monde)
            n = 0
            for el in list(self.live()):
                if el.src is not None and el.name.startswith("glow"):
                    c = self._clone(el, el.lo, el.hi)
                    c.name = "unlit" + el.name[4:]
                    self._kill(el)
                    n += 1
            self.unlit = n

    # ------------------------------------------------------------ acces
    def live(self):
        return [e for e in self.els if e is not None and e.alive]

    def bones(self):
        out = []

        def walk(g, d):
            out.append((d, g["name"]))
            for c in g.get("children", []):
                if isinstance(c, dict):
                    walk(c, d + 1)
        for g in self.model["outliner"]:
            if isinstance(g, dict):
                walk(g, 0)
        return out

    def eff(self, e):
        """Transformation effective (bb) d'un element : sa transformation puis les poses de ses os ajoutes."""
        R, t = e.R, e.t
        g = e.group
        while g is not None and g >= 0:
            G = self.groups[g]
            R = G["R"] @ R
            t = G["R"] @ (t - G["origin"]) + G["origin"]
            g = G["parent"]
        return R, t

    def corners_model(self, e):
        R, t = self.eff(e)
        lo, hi = e.lo, e.hi
        c = np.array([[lo[0] if i & 1 == 0 else hi[0], lo[1] if i & 2 == 0 else hi[1], lo[2] if i & 4 == 0 else hi[2]] for i in range(8)])
        return to_model(c @ R.T + t)

    def center_model(self, e):
        R, t = self.eff(e)
        return to_model(R @ ((e.lo + e.hi) / 2) + t)

    def info(self, depth=2):
        """Affiche les os (avec leurs nombres d'elements vivants et leurs bornes, blocs du modele)."""
        stats = {}
        for e in self.live():
            key = e.chain[-1] if e.chain else "?"
            for nm in e.chain:
                s = stats.setdefault(nm, [0, np.full(3, 1e9), np.full(3, -1e9)])
                c = self.corners_model(e)
                s[0] += 1
                s[1] = np.minimum(s[1], c.min(0))
                s[2] = np.maximum(s[2], c.max(0))
            del key
        for d, nm in self.bones():
            if d > depth or nm not in stats:
                continue
            n, lo, hi = stats[nm]
            print("  " * d + "%-28s %5d  x[%6.2f %6.2f] y[%6.2f %6.2f] z[%6.2f %6.2f]" % (nm, n, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        allc = np.vstack([self.corners_model(e) for e in self.live()])
        print("bornes du navire : %s -> %s" % (allc.min(0).round(2), allc.max(0).round(2)))

    def _bone_hit(self, nm, prefixes):
        """Un nom d'os de la chaine commence-t-il par un des prefixes ? L'os racine nomme comme le navire (`gear_steamship`)
        n'est pris que par son nom exact : le prefixe "gear_" ne l'attrape pas (il attraperait tout le navire)."""
        if nm == self.ship:
            return nm in prefixes
        return any(nm.startswith(p) for p in prefixes)

    def select(self, bones=None, names=None, region=None, exclude=None, fn=None, kinds=None):
        """Elements vivants : dont la chaine d'os contient un nom commencant par un des `bones`, dont le nom commence par un
        des `names`, dont le centre (modele) est dans `region` (Ball, Box, Half), sans aucun os/nom de `exclude`, et fn(e).
        L'os racine nomme comme le navire n'est pris que par son nom exact (jamais par un prefixe : "gear_" n'attrape pas
        l'os racine gear_steamship)."""
        out = []
        for e in self.live():
            if kinds is not None and e.kind not in kinds:
                continue
            if bones is not None and not any(self._bone_hit(nm, bones) for nm in e.chain):
                continue
            if names is not None and not any(e.name.startswith(n) for n in names):
                continue
            if exclude is not None and (any(self._bone_hit(nm, exclude) for nm in e.chain) or any(e.name.startswith(x) for x in exclude)):
                continue
            if region is not None and not region.inside(self.center_model(e))[0]:
                continue
            if fn is not None and not fn(e):
                continue
            out.append(e)
        return out

    # ------------------------------------------------------------ edition bas niveau
    def _kill(self, e):
        e.alive = False

    def _root_group(self, e):
        """L'os ajoute (sans rotation) ou vont les morceaux d'un element d'origine : wk_<os racine>."""
        root = e.chain[-2] if len(e.chain) >= 2 else (e.chain[-1] if e.chain else "piece")
        if root not in self._root_groups:
            self._root_groups[root] = self.group("wk_" + root)
        return self._root_groups[root]

    def _clone(self, e, lo, hi, kind=None):
        """Nouvel element : le morceau [lo, hi] de e (uv recalculees), dans son os ajoute (ou celui de ses morceaux)."""
        faces = {k: _face_uv_slice(v, k, e.lo, e.hi, lo, hi) for k, v in e.faces.items()}
        g = e.group if e.group is not None else self._root_group(e)
        c = Elem(None, e.name, faces, lo, hi, e.R.copy(), e.t.copy(), g, list(e.chain), kind or ("piece" if e.kind == "src" else e.kind))
        self.els.append(c)
        self.groups[g]["elems"].append(c)
        return c

    def group(self, name, parent=None, pivot=None, rotate=None):
        """Nouvel os : nom, parent (indice d'un os ajoute ou None), pivot (blocs du modele), rotation de pose (pas du modele)."""
        o = to_bb(pivot) if pivot is not None else np.zeros(3)
        R = model_rot_to_bb(steps_rot(rotate))
        self.groups.append(dict(name=name, origin=o, R=R, parent=-1 if parent is None else parent, elems=[]))
        return len(self.groups) - 1

    def numbered(self, prefix):
        """Un nom unique numerote : wave_7, fx_bubble_3..."""
        k = self.counters.get(prefix, 0)
        self.counters[prefix] = k + 1
        return "%s_%d" % (prefix, k)

    def _long_axis(self, e):
        s = e.size()
        a = int(np.argmax(s))
        others = sorted(s[[i for i in range(3) if i != a]])
        return a, s[a], others

    def _cut(self, e, axis, s, jag, rng, keep_minus=True, keep_plus=True):
        """Coupe e en s (pixels locaux) le long de `axis` : morceaux cote moins / cote plus, avec une dent (une moitie de la
        largeur coupee plus loin) quand la planche est assez large ; jag = longueur de la dent en pixels."""
        lo, hi = e.lo, e.hi
        s = float(min(max(s, lo[axis] + 0.25), hi[axis] - 0.25))
        sz = e.size()
        w = [i for i in range(3) if i != axis]
        wa = w[int(np.argmax(sz[w]))]
        minus, plus = [], []
        d = jag * (0.35 + 0.65 * rng.random()) if jag > 0 else 0.0
        if d > 0.2 and sz[wa] >= 2.0 and s - d > lo[axis] + 0.25 and s + d < hi[axis] - 0.25:
            frac = 0.35 + 0.3 * rng.random()
            wm = lo[wa] + sz[wa] * frac
            first = rng.random() < 0.5
            a_lo, a_hi = lo.copy(), hi.copy()
            # partie pleine largeur cote moins
            a_hi[axis] = s - d
            if keep_minus:
                minus.append((a_lo.copy(), a_hi.copy()))
            # dent : la moitie A va jusqu'a s + d du cote moins, la moitie B part de s - d du cote plus
            ta_lo, ta_hi = lo.copy(), hi.copy()
            ta_lo[axis], ta_hi[axis] = s - d, s + d
            tb_lo, tb_hi = ta_lo.copy(), ta_hi.copy()
            if first:
                ta_hi[wa] = wm
                tb_lo[wa] = wm
            else:
                ta_lo[wa] = wm
                tb_hi[wa] = wm
            if keep_minus:
                minus.append((ta_lo, ta_hi))
            if keep_plus:
                plus.append((tb_lo, tb_hi))
            b_lo, b_hi = lo.copy(), hi.copy()
            b_lo[axis] = s + d
            if keep_plus:
                plus.append((b_lo, b_hi))
        else:
            m_hi = hi.copy()
            m_hi[axis] = s
            p_lo = lo.copy()
            p_lo[axis] = s
            if keep_minus:
                minus.append((lo.copy(), m_hi))
            if keep_plus:
                plus.append((p_lo, hi.copy()))
        return minus, plus

    # ------------------------------------------------------------ degats
    def _tooth(self, lo, hi, axis, end, d, rng):
        """Le bout coupe d'un morceau [lo, hi] (cote `end` : "lo" ou "hi") dechiquete : une moitie de la largeur raccourcie de
        d pixels (la planche se termine en escalier, comme cassee)."""
        sz = hi - lo
        w = [i for i in range(3) if i != axis]
        wa = w[int(np.argmax(sz[w]))]
        if d < 0.3 or sz[wa] < 2.0 or sz[axis] < d + 1.0:
            return [(lo, hi)]
        frac = 0.35 + 0.3 * rng.random()
        wm = lo[wa] + sz[wa] * frac
        full_lo, full_hi = lo.copy(), hi.copy()
        half_lo, half_hi = lo.copy(), hi.copy()
        if end == "hi":
            full_hi[axis] = hi[axis] - d
            half_lo[axis] = hi[axis] - d
        else:
            full_lo[axis] = lo[axis] + d
            half_hi[axis] = lo[axis] + d
        if rng.random() < 0.5:
            half_hi[wa] = wm
        else:
            half_lo[wa] = wm
        return [(full_lo, full_hi), (half_lo, half_hi)]

    def hole(self, center, radius, bones=None, exclude=None, jag=0.35, seed=0, min_piece=0.2, names=None):
        """Trou dans la coque (ellipsoide de centre `center` et de demi-axes `radius`, blocs du modele). Les planches qui le
        traversent sont COUPEES : les morceaux hors du trou restent (uv recalculees), leurs bouts sont dechiquetes (longueurs
        irregulieres d'une planche a l'autre, dents) ; les petits cubes dont le centre est dans le trou sont retires.
        jag : irregularite (0 net, 0.5 tres dechiquete) ; min_piece : morceau le plus court garde (blocs).
        Renvoie le nombre d'elements touches."""
        rng = np.random.default_rng((self.seed + 7919 * (seed + 1)) & 0xFFFFFFFF)
        c = np.asarray(center, float)
        r = np.asarray(radius, float) * np.ones(3)
        region_lo, region_hi = c - r * (1 + jag), c + r * (1 + jag)
        touched = 0
        for e in self.select(bones=bones, exclude=exclude, names=names):
            cm = self.corners_model(e)
            if np.any(cm.max(0) < region_lo) or np.any(cm.min(0) > region_hi):
                continue
            # une ellipsoide propre a chaque planche : bords irreguliers
            k = 1.0 + jag * (rng.random() * 2 - 1) * 0.6
            shift = (rng.random(3) * 2 - 1) * r * jag * 0.25
            ball = Ball(c + shift, r * k)
            a, L, others = self._long_axis(e)
            R, t = self.eff(e)
            if L < 2.5 * max(others[1], 1e-6) or L < 3.0:
                if ball.inside(self.center_model(e))[0]:
                    self._kill(e)
                    touched += 1
                continue
            n = max(10, int(L / 0.75))
            ss = np.linspace(e.lo[a], e.hi[a], n)
            mid = (e.lo + e.hi) / 2
            P = np.repeat(mid[None], n, 0)
            P[:, a] = ss
            inside = ball.inside(to_model(P @ R.T + t))
            if not inside.any():
                continue
            touched += 1
            step = ss[1] - ss[0]
            # intervalles gardes (hors du trou), bornes dans le pas d'echantillonnage, un peu au hasard
            keep, cur, i = [], e.lo[a], 0
            cut_lo = False
            while i < n:
                if inside[i]:
                    j = i
                    while j + 1 < n and inside[j + 1]:
                        j += 1
                    s0 = ss[i] - step * (0.2 + 0.6 * rng.random()) if i > 0 else None
                    s1 = ss[j] + step * (0.2 + 0.6 * rng.random()) if j < n - 1 else None
                    if s0 is not None and s0 - cur >= min_piece * 16:
                        keep.append((cur, s0, cut_lo, True))
                    if s1 is None:
                        cur = None
                        break
                    cur, cut_lo = s1, True
                    i = j + 1
                else:
                    i += 1
            if cur is not None and e.hi[a] - cur >= min_piece * 16:
                keep.append((cur, e.hi[a], cut_lo, False))
            self._kill(e)
            for (a0, a1, clo, chi) in keep:
                lo2, hi2 = e.lo.copy(), e.hi.copy()
                lo2[a], hi2[a] = a0, a1
                boxes = [(lo2, hi2)]
                if chi:
                    boxes = [bb for (l3, h3) in boxes for bb in self._tooth(l3, h3, a, "hi", jag * 12 * rng.random(), rng)]
                if clo:
                    boxes = [bb for (l3, h3) in boxes for bb in self._tooth(l3, h3, a, "lo", jag * 12 * rng.random(), rng)]
                for l3, h3 in boxes:
                    if np.all(h3 - l3 > 0.26):
                        self._clone(e, l3, h3)
        return touched

    def remove(self, elems):
        """Retire des elements (un par un)."""
        for e in elems:
            self._kill(e)
        return len(elems)

    def thin(self, elems, keep=0.5, seed=0):
        """Retire au hasard une part des elements (planches arrachees ici et la) : garde `keep`."""
        rng = np.random.default_rng((self.seed + 104729 * seed) & 0xFFFFFFFF)
        n = 0
        for e in elems:
            if rng.random() > keep:
                self._kill(e)
                n += 1
        return n

    def _place(self, elems, g, shift_bb=None):
        """Met des elements (vivants) dans l'os ajoute g : copies aplaties, decalees de shift_bb (repere de repos de g)."""
        out = []
        for e in elems:
            R, t = self.eff(e)
            # retire la pose des os parents de g : les elements sont exprimes dans le repere de repos commun
            c = Elem(None, e.name, {k: dict(v) for k, v in e.faces.items()}, e.lo.copy(), e.hi.copy(), R.copy(), t.copy(), g, list(e.chain),
                     "moved" if e.kind in ("src", "piece") else e.kind)
            if shift_bb is not None:
                c.t = c.t + shift_bb
            self._kill(e)
            self.els.append(c)
            self.groups[g]["elems"].append(c)
            out.append(c)
        return out

    def move(self, elems, pivot, rotate=None, move=(0, 0, 0), name=None, parent=None):
        """Deplace des elements entiers dans un nouvel os pose : rotation `rotate` (pas du modele) autour de `pivot` (blocs du
        modele), puis translation `move` (blocs du modele). Les elements doivent etre a leur place de repos (pas dans un os
        deja pose). Renvoie l'indice de l'os."""
        g = self.group(name or self.numbered("wk_moved"), parent=parent, pivot=pivot, rotate=rotate)
        G = self.groups[g]
        # translation apres la rotation : R (p + R^-1 T - o) + o
        Tbb = to_bb(np.asarray(move, float))
        shift = G["R"].T @ Tbb
        self._place(elems, g, shift)
        return g

    def break_off(self, bones, at, normal=(0, 1, 0), rotate=None, move=(0, 0, 0), pivot=None, name=None, jag=0.12, seed=0, exclude=None,
                  drop=None, carry=None):
        """Brise une partie (mat, vergue, beaupre, cheminee...) : les elements des `bones` qui traversent le plan (point `at`,
        normale) sont coupes (bout eclate a dents), la partie du cote de la normale part dans un nouvel os tourne de `rotate`
        autour de `pivot` (par defaut `at`) puis deplacee de `move`. drop : liste de noms d'os a NE PAS emporter (ils sont
        retires, ex. une vergue perdue) ; carry : noms d'os emportes ENTIERS meme sous le plan (la vergue basse et sa voile).
        Renvoie l'indice de l'os."""
        rng = np.random.default_rng((self.seed + 15485863 * seed) & 0xFFFFFFFF)
        half = Half(at, normal)
        up, dn = [], []
        for e in self.select(bones=bones, exclude=exclude):
            cm = self.corners_model(e)
            side = half.inside(cm)
            if carry and any(self._bone_hit(nm, carry) for nm in e.chain):
                up.append(e)
                continue
            if side.all():
                up.append(e)
                continue
            if not side.any():
                continue
            a, L, others = self._long_axis(e)
            R, t = self.eff(e)
            # parametre ou l'axe long traverse le plan
            mid = (e.lo + e.hi) / 2
            p0, p1 = mid.copy(), mid.copy()
            p0[a], p1[a] = e.lo[a], e.hi[a]
            q0, q1 = to_model(R @ p0 + t), to_model(R @ p1 + t)
            f0, f1 = (q0 - half.p) @ half.n, (q1 - half.p) @ half.n
            if abs(f1 - f0) < 1e-9 or L < 1.0:
                (up if half.inside(self.center_model(e))[0] else dn).append(e)
                continue
            s = e.lo[a] + (e.hi[a] - e.lo[a]) * (-f0 / (f1 - f0))
            minus, plus = self._cut(e, a, s, jag * 16 * max(1.0, others[1] / 4), rng)
            plus_side_is_hi = f1 > f0
            keep_dn, go_up = (minus, plus) if plus_side_is_hi else (plus, minus)
            for lo2, hi2 in keep_dn:
                if np.all(hi2 - lo2 > 0.2):
                    self._clone(e, lo2, hi2)
            for lo2, hi2 in go_up:
                if np.all(hi2 - lo2 > 0.2):
                    up.append(self._clone(e, lo2, hi2))
            self._kill(e)
        if drop:
            gone = [e for e in up if any(self._bone_hit(nm, drop) for nm in e.chain)]
            for e in gone:
                self._kill(e)
            up = [e for e in up if e.alive]
        return self.move([e for e in up if e.alive], pivot if pivot is not None else at, rotate=rotate, move=move, name=name)

    def drop(self, name, ground=0.0):
        """Pose un os ajoute (par son nom : une piece tombee) sur le sol du MONDE : le point le plus bas de ses elements,
        apres la pose de l'epave, est amene a la hauteur `ground` (0 : le niveau de l'ancre ; negatif : un peu enfoui).
        A appeler apres pose() ; la place automatique ne bouge plus (freeze). Renvoie le deplacement (blocs du modele)."""
        self.freeze()
        idx = [i for i, G in enumerate(self.groups) if G["name"] == name]
        if not idx:
            raise ValueError("os inconnu : " + name)
        g = idx[-1]
        elems = [e for e in self.groups[g]["elems"] if e.alive]
        if not elems:
            return np.zeros(3)
        low = min(self.posed.apply(self.corners_model(e))[:, 1].min() for e in elems)
        dm = self.posed.inverse_dir((0, ground - low, 0))
        Rg, _ = self._group_eff(g)
        shift = Rg.T @ to_bb(dm)
        for e in elems:
            e.t = e.t + shift
        return dm

    def jostle(self, elems, angle=10.0, shift=0.08, seed=0, lift=0.0):
        """Planches soulevees / arrachees : chaque element tourne un peu autour de son centre (jusqu'a `angle` degres) et bouge
        (jusqu'a `shift` blocs, plus `lift` vers le haut du modele)."""
        rng = np.random.default_rng((self.seed + 32452843 * seed) & 0xFFFFFFFF)
        out = []
        for e in elems:
            if not e.alive:
                continue
            R, t = self.eff(e)
            ax = rng.normal(size=3)
            Rm = axis_rot(ax, (rng.random() * 2 - 1) * angle)
            Rb = model_rot_to_bb(Rm)
            c = R @ ((e.lo + e.hi) / 2) + t
            d = (rng.random(3) * 2 - 1) * shift + np.array([0, lift * rng.random(), 0])
            nc = c + to_bb(d)
            n = self._clone(e, e.lo, e.hi, kind="moved")
            n.R = Rb @ R
            n.t = nc - n.R @ ((e.lo + e.hi) / 2)
            if e.group is not None:
                # exprime dans le repere de repos de son os (deja pose) : inverse de la pose de l'os
                Rg, tg = self._group_eff(e.group)
                n.R = Rg.T @ n.R
                n.t = Rg.T @ (n.t - tg)
            self._kill(e)
            out.append(n)
        return out

    def _group_eff(self, g):
        R, t = np.eye(3), np.zeros(3)
        while g is not None and g >= 0:
            G = self.groups[g]
            R = G["R"] @ R
            t = G["R"] @ (t - G["origin"]) + G["origin"]
            g = G["parent"]
        return R, t

    def deform(self, elems, fn, keep_size=False, stretch=(0.3, 2.5)):
        """Deforme des elements par une fonction des points du modele (sag, wrinkle, chain) : chaque cube suit le champ (son
        centre deplace, ses axes tournes comme le champ autour de lui, et etires sauf keep_size)."""
        out = []
        for e in elems:
            if not e.alive:
                continue
            R, t = self.eff(e)
            c_loc = (e.lo + e.hi) / 2
            hs = e.size() / 2
            cm = to_model(R @ c_loc + t)
            axes_m = [(D @ R[:, i]) * hs[i] * PX for i in range(3)]   # demi-axes en blocs du modele
            P = np.array([cm] + [cm + ax for ax in axes_m] + [cm - ax for ax in axes_m])
            Q = fn(P)
            nc = Q[0]
            na = [(Q[1 + i] - Q[4 + i]) / 2 for i in range(3)]
            M = np.stack([na[i] / max(1e-9, hs[i] * PX) for i in range(3)], 1)
            U, S, Vt = np.linalg.svd(M)
            Qr = U @ Vt
            if np.linalg.det(Qr) < 0:
                U[:, -1] *= -1
                Qr = U @ Vt
            n = self._clone(e, e.lo.copy(), e.hi.copy(), kind="moved")
            n.R = D @ Qr
            if not keep_size:
                lens = np.clip(np.array([np.linalg.norm(na[i]) for i in range(3)]) / (hs * PX + 1e-12), stretch[0], stretch[1])
                half = np.maximum(hs * lens, np.minimum(hs, MIN_DIM * 16 * 0.62))  # jamais plus mince que 1/64 bloc (audit)
                n.lo, n.hi = c_loc - half, c_loc + half
            n.t = to_bb(nc) - n.R @ ((n.lo + n.hi) / 2)
            if e.group is not None:
                Rg, tg = self._group_eff(e.group)
                n.R = Rg.T @ n.R
                n.t = Rg.T @ (n.t - tg)
            self._kill(e)
            out.append(n)
        return out

    def tear(self, bones=None, names=None, amount=0.4, texture=None, elems=None):
        """Voiles dechirees : les rectangles uv (texels) des faces de ces elements deviennent des zones `tears` (trous alpha
        calcules par le jeu et par wreck_texture). Les rectangles d'une meme texture qui se touchent forment UNE zone (leur
        boite englobante `rect`) ; les rectangles de cette zone qu'utilisent les faces des AUTRES elements vivants (une planche,
        une banniere rangee entre deux voiles dans la texture) sont gardes (`keep`) : jamais dechires."""
        elems = elems if elems is not None else self.select(bones=bones, names=names)
        rects = {}
        for e in elems:
            for f in e.faces.values():
                ti = int(f["texture"])
                if texture is not None and ti != texture:
                    continue
                if ti >= len(self.textures):
                    continue
                tw, th = self.tex_sizes[ti]
                img = self.textures[ti]
                sx, sy = img.shape[1] / tw, img.shape[0] / th
                u1, v1, u2, v2 = f["uv"]
                r = (int(math.floor(min(u1, u2) * sx)), int(math.floor(min(v1, v2) * sy)), int(math.ceil(max(u1, u2) * sx)),
                     int(math.ceil(max(v1, v2) * sy)))
                if r[2] - r[0] >= 2 and r[3] - r[1] >= 2:
                    rects.setdefault(ti, set()).add(r)
        torn = set(id(e) for e in elems)
        n = 0
        for ti, rs in rects.items():
            groups = _group_rects(sorted(rs))
            others = []
            for e in self.live():
                if id(e) in torn:
                    continue
                for f in e.faces.values():
                    if int(f["texture"]) != ti:
                        continue
                    others.append(self._texel_rect(ti, f["uv"]))
            for box, parts in groups:
                keep = []
                for o in others:
                    k = (max(o[0], box[0]), max(o[1], box[1]), min(o[2], box[2]), min(o[3], box[3]))
                    if k[2] > k[0] and k[3] > k[1]:
                        keep.append(k)
                keep = sorted(set(keep))
                keep = [r for r in keep if not any(o != r and o[0] <= r[0] and o[1] <= r[1] and r[2] <= o[2] and r[3] <= o[3] for o in keep)]
                t = dict(texture=ti, rect=list(box), amount=float(amount))
                if keep:
                    t["keep"] = [list(k) for k in keep]
                self.tears.append(t)
                n += 1
        return n

    def _texel_rect(self, ti, uv):
        """Le rectangle de texels (u0, v0, u1, v1, fin exclue) d'une face uv de la texture ti (arrondi vers l'exterieur)."""
        tw, th = self.tex_sizes[ti]
        img = self.textures[ti]
        sx, sy = img.shape[1] / tw, img.shape[0] / th
        u1, v1, u2, v2 = uv
        return (int(math.floor(min(u1, u2) * sx)), int(math.floor(min(v1, v2) * sy)), int(math.ceil(max(u1, u2) * sx)),
                int(math.ceil(max(v1, v2) * sy)))

    # ------------------------------------------------------------ pose, points nommes
    def pose(self, roll=0.0, pitch=0.0, yaw=0.0, bury=0.0, offset=None):
        """Pose de repos : gite (roulis autour de z, degres ; positif : tribord vers le bas), assiette (autour de x), lacet,
        enfouissement `bury` (blocs sous le niveau de l'ancre). offset None : place automatiquement (largeur centree sur
        l'ancre, la proue 1.5 bloc devant elle, le point le plus bas a -bury)."""
        self.posed = Pose(roll, pitch, yaw, bury, (0, 0, 0) if offset is None else offset)
        self.auto_offset = offset is None
        if self.auto_offset:
            self._auto()

    def _auto(self):
        pts = self.all_points(details=False)
        R = self.posed.R()
        q = pts @ R.T
        lo, hi = q.min(0), q.max(0)
        self.posed.offset = np.array([-(lo[0] + hi[0]) / 2, -lo[1], 1.5 - hi[2]])

    def freeze(self):
        """Fige la place automatique (offset) d'apres la geometrie endommagee actuelle : appele par collide() et finish(),
        les points nommes et les boites sont calcules avec la place definitive."""
        if self.auto_offset:
            self._auto()
            self.auto_offset = False

    def world(self, p):
        """Point du modele -> monde (prop pose, face sud)."""
        return self.posed.apply(np.asarray(p, float))

    def model_of_world(self, w):
        """Point du monde (prop pose) -> modele."""
        w = np.asarray(w, float) - self.posed.offset + np.array([0, self.posed.bury, 0])
        return w @ self.posed.R()

    def up(self):
        """La verticale du monde exprimee dans le repere du modele (les algues poussent, les lianes pendent selon elle)."""
        return self.posed.inverse_dir((0, 1, 0))

    def spot(self, name, world_point):
        """Point nomme (monde, prop face sud) ecrit dans les descripteurs ("spots") pour les tests en jeu."""
        self.spots[name] = [round(float(x), 3) for x in world_point]

    def spot_ground(self, name, model_point, y=0.0):
        """Point nomme au sol (monde y = `y`) a l'aplomb d'un point du modele."""
        w = self.world(model_point)
        self.spot(name, (w[0], y, w[2]))
        return self.spots[name]

    def spot_floor(self, name, model_point, above=1.2):
        """Point nomme sur le plancher (dessus de la plus haute boite de collision sous le point du modele + `above`, ou le
        sol y = 0) : ou un joueur se tient. collide() doit avoir ete appele."""
        w = self.world(model_point)
        f = self.floor_below(w[0], w[2], top=w[1] + above)
        self.spot(name, (w[0], max(0.0, f if f is not None else 0.0), w[2]))
        return self.spots[name]

    def attach(self, p):
        """Un point du modele ou accrocher un detail (aide de lisibilite : le point tel quel)."""
        return np.asarray(p, float)

    def surface(self, n, bones=None, facing=None, seed=0, y_range=None, region=None, exclude=None, names=None):
        """n points tires sur les faces des elements vivants (hors details) : [(point du modele, normale du modele)], au hasard
        selon l'aire. facing : "up" / "down" / "side" (normale du MONDE, apres la pose), y_range : hauteur du monde (min, max),
        region : Ball / Box / Half (modele). Les points sont sur la face (un detail s'en ecarte lui-meme d'1/32 bloc)."""
        rng = np.random.default_rng((self.seed + 999331 * (seed + 1)) & 0xFFFFFFFF)
        Rp = self.posed.R()
        cand = []
        for e in self.select(bones=bones, exclude=exclude, names=names):
            if e.kind == "detail":
                continue
            R, t = self.eff(e)
            for fname in e.faces:
                nrm = np.array(FACES[fname][0], float)
                nm = D @ (R @ nrm)
                nw = Rp @ nm
                if facing == "up" and nw[1] < 0.65:
                    continue
                if facing == "down" and nw[1] > -0.65:
                    continue
                if facing == "side" and abs(nw[1]) > 0.45:
                    continue
                ax = int(np.argmax(np.abs(nrm)))
                o = [i for i in range(3) if i != ax]
                sz = e.size() * PX
                area = sz[o[0]] * sz[o[1]]
                if area < 1e-3:
                    continue
                cand.append((e, fname, ax, o, area, R, t, nm))
        if not cand:
            return []
        areas = np.array([c[4] for c in cand])
        out, tries = [], 0
        while len(out) < n and tries < n * 30:
            tries += 1
            e, fname, ax, o, area, R, t, nm = cand[int(rng.choice(len(cand), p=areas / areas.sum()))]
            loc = e.lo + (e.hi - e.lo) * rng.random(3)
            loc[ax] = e.hi[ax] if FACES[fname][0][ax] > 0 else e.lo[ax]
            pm = to_model(R @ loc + t)
            pw = self.posed.apply(pm)
            if y_range is not None and not (y_range[0] <= pw[1] <= y_range[1]):
                continue
            if region is not None and not region.inside(pm)[0]:
                continue
            if pw[1] < 0.05:
                continue  # sous le sol : invisible
            out.append((pm, nm / np.linalg.norm(nm)))
        return out

    def all_points(self, details=True):
        cs = [self.corners_model(e) for e in self.live() if details or e.kind != "detail"]
        return np.vstack(cs) if cs else np.zeros((1, 3))

    # ------------------------------------------------------------ details
    def variant(self, key):
        """Les details d'une variante (classique, sous_marine, jungle, maudite, fantome) ou du groupe "seche" (toutes sauf la
        sous-marine). Les anciennes cles maudite_sang, maudite_impie, maudite_spectral sont ignorees avec un avertissement
        (un objet qui ne cree rien) ; maudite_necrotique est un alias de maudite."""
        key = ALIASES.get(key, key)
        if key in RETIRED:
            if key not in self._retired_warned:
                self._retired_warned.add(key)
                print("AVERTISSEMENT : variante %s abandonnee (4 variantes : classique, sous_marine, jungle, maudite) : "
                      "aucun detail cree, utiliser wk.variant(\"maudite\")" % key)
            return Ignored(key)
        return Details(self, key)

    def add_box(self, g, center, size, frame=None, mat="wood_old", name="detail", glow=False, faces=None, texture=None, uv_offset=None):
        """Cube de detail : centre (modele), taille (blocs, axes du repere), repere 3x3 (colonnes : axes locaux en modele ;
        None = axes du modele), materiau de l'atlas commun (ou texture du navire si `texture`=indice et `faces` donnees)."""
        size = np.maximum(np.asarray(size, float), MIN_DIM * 1.05)
        Fm = np.eye(3) if frame is None else np.asarray(frame, float)
        # repere bb : axes locaux bb = D @ Fm @ D (les axes locaux bb correspondent aux axes locaux du modele par D)
        Rb = D @ Fm @ D
        if np.linalg.det(Rb) < 0:
            Rb[:, 2] *= -1
        half = size * 16 / 2
        c_bb = to_bb(center)
        lo, hi = -half, half
        if faces is None:
            faces = self._atlas_faces(mat, size, uv_offset)
        nm = ("glow_" + name) if glow and not name.startswith("glow") else name
        e = Elem(None, nm, faces, lo, hi, Rb, c_bb, g, [self.groups[g]["name"]], "detail")
        self.els.append(e)
        self.groups[g]["elems"].append(e)
        return e

    def _atlas_faces(self, mat, size, uv_offset=None):
        u0, v0, u1, v1 = WA.tile_rect(mat)
        key = mat + repr(tuple(float(x) for x in np.round(size, 3)))
        rng = np.random.default_rng(WT.fnv1a(key) if uv_offset is None else uv_offset)  # deterministe (jamais hash() : aleatoire par processus)
        faces = {}
        sx, sy, sz = size * 16
        dims = {"north": (sx, sy), "south": (sx, sy), "west": (sz, sy), "east": (sz, sy), "up": (sx, sz), "down": (sx, sz)}
        for f, (w, h) in dims.items():
            w = min(WA.TILE, max(1.0, w))
            h = min(WA.TILE, max(1.0, h))
            ou = u0 + rng.random() * (WA.TILE - w)
            ov = v0 + rng.random() * (WA.TILE - h)
            faces[f] = {"uv": [round(ou, 3), round(ov, 3), round(ou + w, 3), round(ov + h, 3)], "texture": self.atlas_index}
        return faces

    # ------------------------------------------------------------ collisions
    def collide(self, include=None, exclude=NON_STRUCTURAL, step=0.25, min_y=0.0, extra=(), thicken=0.55):
        """Boites de collision : les elements STRUCTURELS vivants (os/noms `include`, sans `exclude`) poses (os et pose de
        l'epave) sont voxelises a `step` bloc (un plan mince compte au moins `thicken` voxel d'epaisseur), coupes sous min_y,
        fusionnes (glouton) en boites. extra : boites monde (x0, y0, z0, x1, y1, z1) ajoutees (rampes...)."""
        self.freeze()
        self._collide_args = dict(include=include, exclude=exclude, step=step, min_y=min_y, extra=tuple(extra), thicken=thicken)
        extra = tuple(extra) + tuple(getattr(self, "_ramps", ()))
        elems = self.select(bones=include, exclude=exclude)
        obbs = []
        Rp = self.posed.R()
        for e in elems:
            R, t = self.eff(e)
            c = to_model(R @ ((e.lo + e.hi) / 2) + t)
            axes = [D @ R[:, i] for i in range(3)]
            hs = e.size() / 2 * PX
            wc = self.posed.apply(c)
            wa = np.stack([Rp @ a for a in axes], 1)
            obbs.append((wc, wa, np.maximum(hs, step * thicken)))
        lo = np.min([o[0] - np.abs(o[1]) @ o[2] for o in obbs], 0) - step
        hi = np.max([o[0] + np.abs(o[1]) @ o[2] for o in obbs], 0) + step
        lo = np.floor(lo / step) * step
        nx, ny, nz = [int(math.ceil((hi[i] - lo[i]) / step)) for i in range(3)]
        grid = np.zeros((nx, ny, nz), bool)
        for wc, wa, hs in obbs:
            ext = np.abs(wa) @ hs
            i0 = np.maximum(0, np.floor((wc - ext - lo) / step).astype(int))
            i1 = np.minimum([nx, ny, nz], np.ceil((wc + ext - lo) / step).astype(int) + 1)
            if np.any(i1 <= i0):
                continue
            xs = lo[0] + (np.arange(i0[0], i1[0]) + 0.5) * step
            ys = lo[1] + (np.arange(i0[1], i1[1]) + 0.5) * step
            zs = lo[2] + (np.arange(i0[2], i1[2]) + 0.5) * step
            X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
            P = np.stack([X - wc[0], Y - wc[1], Z - wc[2]], -1)
            loc = P @ wa
            m = np.all(np.abs(loc) <= hs + 1e-9, axis=-1)
            grid[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]] |= m
        # sous min_y : rien (le terrain)
        ymin = int(round((min_y - lo[1]) / step))
        if ymin > 0:
            grid[:, :max(0, min(ny, ymin)), :] = False
        boxes = _greedy(grid)
        q = 1.0 / step
        out = []
        for (x0, y0, z0, x1, y1, z1) in boxes:
            out.append([int(round((lo[0] + x0 * step) * 4)), int(round((lo[1] + y0 * step) * 4)), int(round((lo[2] + z0 * step) * 4)),
                        int(round((lo[0] + x1 * step) * 4)), int(round((lo[1] + y1 * step) * 4)), int(round((lo[2] + z1 * step) * 4))])
        for b in extra:
            out.append([int(round(v * 4)) for v in b])
        del q
        self.colliders = out
        self._grid = (grid, lo, step)
        print("collisions %s : %d elements structurels, %d voxels, %d boites" % (self.ship, len(elems), int(grid.sum()), len(out)))
        return out

    def solid_at(self, w):
        """Le point du monde est-il dans une boite de collision ?"""
        for b in self.colliders or []:
            if b[0] / 4 <= w[0] <= b[3] / 4 and b[1] / 4 <= w[1] <= b[4] / 4 and b[2] / 4 <= w[2] <= b[5] / 4:
                return True
        return False

    def floor_below(self, x, z, top=40.0):
        """Le dessus de la boite la plus haute sous (x, top, z) (monde), ou None."""
        best = None
        for b in self.colliders or []:
            if b[0] / 4 <= x <= b[3] / 4 and b[2] / 4 <= z <= b[5] / 4 and b[4] / 4 <= top:
                best = b[4] / 4 if best is None else max(best, b[4] / 4)
        return best

    # ------------------------------------------------------------ acces aux cales
    def open_holds(self, min_cells=32, rounds=12, per_round=8, max_run=28, verbose=True):
        """Rend chaque espace couvert (cale, entrepont, cabine) atteignable a pied depuis le sol, sans sauter : simulation de
        marche sur les boites de collision (joueur 0.6 x 1.8, marche de 0.5 bloc au plus), puis, pour chaque espace couvert
        de plus de `min_cells` cases inaccessible, une breche droite depuis la case atteignable la plus proche : la structure
        est COUPEE sur le passage (hole : planches coupees, bords dechiquetes) et, s'il faut monter ou descendre, une rampe de
        planches (os wk_rampe_*, boites de collision en marches de 1/4 de bloc, pente <= 45 degres). Recommence jusqu'a ce
        qu'il ne reste rien (ou `rounds` tours). Ecrit les points acces_dep / acces_arr (la plus grande breche) pour le test
        en jeu. collide() doit avoir ete appele (ses arguments sont repris)."""
        if self.colliders is None:
            raise RuntimeError("open_holds() : appeler collide() d'abord")
        if not hasattr(self, "_ramps"):
            self._ramps = []
        self._banned = []
        good = []
        report = []
        for rnd in range(rounds):
            S, lo = _solid_grid(self.colliders)
            stand, clear, land = _standables(S)
            walk = _walk(stand, clear, land, _border_starts(stand), 2)
            U = _covered(S, stand, lo, self.colliders) & ~walk
            comps = [c for c in _components(U, clear) if len(c[0]) >= min_cells]
            if verbose:
                print("acces %s, tour %d : %d espace(s) couvert(s) inaccessible(s) (%s cases)" % (
                    self.ship, rnd, len(comps), ", ".join(str(len(c[0])) for c in comps[:12])))
            if not comps:
                break
            paths = []
            for comp in comps[:per_round]:
                path = _best_path(comp, walk, max_run, self._banned, lo)
                if path is None:
                    report.append("aucun passage pour un espace de %d cases" % len(comp[0]))
                    continue
                path["lo"] = lo.copy()
                path["size"] = len(comp[0])
                self._carve(path, S, lo, rnd * 101 + len(paths))
                paths.append(path)
            if not paths:
                break
            self.collide(**self._collide_args)
            # les passages encore bouches (une piece trop courte pour etre coupee, un bout de pont epais) : degages
            for fix in range(3):
                S, lo = _solid_grid(self.colliders)
                stand, clear, land = _standables(S)
                walk = _walk(stand, clear, land, _border_starts(stand), 2)
                bad = [pa for pa in paths if not _reached(walk, pa, lo)]
                if not bad:
                    break
                for pa in bad:
                    self._clear_path(pa, clear, lo, rnd * 31 + fix)
                self.collide(**self._collide_args)
            failed = [pa for pa in paths if not _reached(walk, pa, lo)]
            if failed:
                for pa in failed:
                    self._banned.append((pa["start"], pa["end"], pa["lo"].copy()))
                    gone = set(pa.get("ramps", []))
                    self._ramps = [r for k, r in enumerate(self._ramps) if k not in gone]
                    for other in paths:
                        if other is not pa and other.get("ramps"):
                            other["ramps"] = [k - sum(1 for j in gone if j < k) for k in other["ramps"]]
                    if "group" in pa:
                        for e in self.groups[pa["group"]]["elems"]:
                            self._kill(e)
                self.collide(**self._collide_args)
            good.extend(pa for pa in paths if pa not in failed)
        # les passages ouverts (monde) : pour les vues de controle
        self.access_paths = []
        for pa in good:
            glo = pa["lo"]
            (rx, ry, rz), (cx, cy, cz) = pa["start"], pa["end"]
            self.access_paths.append(dict(a=((rx + 1.5 + glo[0]) / 4, (ry + glo[1]) / 4, (rz + 1.5 + glo[2]) / 4),
                                          b=((cx + 1.5 + glo[0]) / 4, (cy + glo[1]) / 4, (cz + 1.5 + glo[2]) / 4),
                                          size=pa["size"], ramp="group" in pa))
        # le bilan final
        S, lo = _solid_grid(self.colliders)
        stand, clear, land = _standables(S)
        walk = _walk(stand, clear, land, _border_starts(stand), 2)
        cov = _covered(S, stand, lo, self.colliders)
        n, nw = int(cov.sum()), int((cov & walk).sum())
        left = [len(c[0]) for c in _components(cov & ~walk, clear) if len(c[0]) >= min_cells]
        self.access = dict(covered=n, walkable=nw, closed=left, ramps=len(self._ramps), notes=report)
        if verbose:
            print("acces %s : %d cases couvertes, %d atteignables a pied (%.0f%%), espaces fermes restants : %s" % (
                self.ship, n, nw, 100.0 * nw / max(1, n), left or "aucun"))
        # les points du test en jeu : dans le plus grand espace ouvert, une case qu'un joueur atteint en marchant tout droit
        # (marche continue) depuis une case atteignable a 1..6 blocs selon x ou z
        found = False
        for path in sorted(good, key=lambda pa: -pa["size"]):
            glo = path["lo"]
            (cx, cy, cz) = path["end"]
            cx, cy, cz = cx + glo[0] - lo[0], cy + glo[1] - lo[1], cz + glo[2] - lo[2]
            b = ((cx + 1.5 + lo[0]) / 4, (cy + lo[1]) / 4, (cz + 1.5 + lo[2]) / 4)
            tries = [path["start"]] if path["start"] else []
            tries = [(t[0] + glo[0] - lo[0], t[1] + glo[1] - lo[1], t[2] + glo[2] - lo[2]) for t in tries]
            for L in range(4, 25):
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    px, pz = cx + dx * L, cz + dz * L
                    if not (0 <= px < walk.shape[0] and 0 <= pz < walk.shape[2]):
                        continue
                    ys = np.nonzero(walk[px, max(0, cy - 8):cy + 9, pz])[0]
                    tries.extend((px, int(y) + max(0, cy - 8), pz) for y in ys)
            # d'abord les departs a ciel ouvert (dehors), puis les autres
            tries.sort(key=lambda t: bool(cov[t[0], t[1], t[2]]))
            for (rx, ry, rz) in tries:
                a = ((rx + 1.5 + lo[0]) / 4, (ry + lo[1]) / 4, (rz + 1.5 + lo[2]) / 4)
                done, length, y = _straight_walk(S, lo, a, b)
                if length >= 1.5 and done >= length - 0.06 and abs(y - b[1]) < 0.3:
                    self.spot("acces_dep", a)
                    self.spot("acces_arr", b)
                    found = True
                    break
            if found:
                break
        return self.access

    def _clear_path(self, path, clear, lo, seed):
        """Degage un passage encore bouche : les pieces de structure qui coupent le corps du joueur (au-dessus de la marche)
        sont retirees si elles sont courtes (< 4 blocs), coupees (hole) sinon."""
        args = self._collide_args
        obbs = None
        glo = path["lo"]
        for i, (c, h) in enumerate(path["cells"]):
            x, y, z = c[0] + glo[0] - lo[0], h + glo[1] - lo[1], c[1] + glo[2] - lo[2]
            if not (0 <= x < clear.shape[0] and 0 <= z < clear.shape[2]):
                continue
            if clear[x, y:y + 3, z].any():
                continue
            blo = np.array([(c[0] + glo[0]) / 4 + 0.01, (h + glo[1]) / 4 + 0.3, (c[1] + glo[2]) / 4 + 0.01])
            bhi = np.array([(c[0] + 3 + glo[0]) / 4 - 0.01, (h + 8 + glo[1]) / 4 - 0.01, (c[1] + 3 + glo[2]) / 4 - 0.01])
            if obbs is None:
                obbs = self._obbs()
            for o in obbs:
                if o[0].alive and _obb_hits(o, blo, bhi):
                    self._window(o[0], blo - 0.08, bhi + 0.08)
            obbs = None

    def _window(self, e, blo, bhi):
        """Decoupe dans l'element e une breche a l'endroit de la boite alignee du monde [blo, bhi] : e est remplace par les
        morceaux autour, sur ses deux plus grands axes ; le bord de la breche est dechiquete (bandes d'environ 1/3 de bloc
        aux bords decales au hasard), un jour de 1/20 de pixel entre les morceaux (uv recalculees)."""
        R, t = self.eff(e)
        cs = np.array([[x, y, z] for x in (blo[0], bhi[0]) for y in (blo[1], bhi[1]) for z in (blo[2], bhi[2])])
        loc = np.array([R.T @ (to_bb(self.model_of_world(c)) - t) for c in cs])
        w0, w1 = np.maximum(loc.min(0), e.lo), np.minimum(loc.max(0), e.hi)
        if np.any(w1 <= w0):
            return
        order = np.argsort(-(e.hi - e.lo))
        a, b = int(order[0]), int(order[1])
        rng = np.random.default_rng(int(abs(e.lo[a] * 131 + e.hi[b] * 17 + e.t[0] * 7)) & 0xFFFFFFFF)
        gap = 0.05
        boxes = []
        lo, hi = e.lo, e.hi
        # au-dessous et au-dessus de la breche (selon b) : entiers ; au milieu, des bandes trouees aux bords decales
        jag_b = 3.0
        s0 = max(lo[b], w0[b] - jag_b * rng.random())
        s1 = min(hi[b], w1[b] + jag_b * rng.random())
        if s0 - lo[b] > gap:
            l1, h1 = lo.copy(), hi.copy()
            h1[b] = s0 - gap
            boxes.append((l1, h1))
        if hi[b] - s1 > gap:
            l2, h2 = lo.copy(), hi.copy()
            l2[b] = s1 + gap
            boxes.append((l2, h2))
        n = max(1, int(round((s1 - s0) / 5.0)))
        edges = np.linspace(s0, s1, n + 1)
        for k in range(n):
            b0, b1 = edges[k], edges[k + 1] - (gap if k < n - 1 else 0.0)
            inner = 1.0 if (edges[k] >= w0[b] and edges[k + 1] <= w1[b]) else 0.0
            e0 = w0[a] - 4.0 * rng.random() * (0.4 + 0.6 * inner)
            e1 = w1[a] + 4.0 * rng.random() * (0.4 + 0.6 * inner)
            if edges[k + 1] <= w0[b] or edges[k] >= w1[b]:
                # une bande hors de la breche (le bord dechiquete deborde) : seulement entamee
                e0, e1 = (w0[a] + w1[a]) / 2 - 2.0 * rng.random(), (w0[a] + w1[a]) / 2 + 2.0 * rng.random()
            if e0 - lo[a] > gap:
                l3, h3 = lo.copy(), hi.copy()
                l3[b], h3[b] = b0, b1
                h3[a] = max(lo[a], e0 - gap)
                boxes.append((l3, h3))
            if hi[a] - e1 > gap:
                l4, h4 = lo.copy(), hi.copy()
                l4[b], h4[b] = b0, b1
                l4[a] = min(hi[a], e1 + gap)
                boxes.append((l4, h4))
        self._kill(e)
        for l, h in boxes:
            if np.all(h - l >= MIN_DIM * 16 * 1.05):
                self._clone(e, l, h)

    def _obbs(self):
        """Les boites orientees (monde) des elements de structure comptes par collide()."""
        args = self._collide_args
        Rp = self.posed.R()
        out = []
        for e in self.select(bones=args["include"], exclude=args["exclude"]):
            R, t = self.eff(e)
            c = to_model(R @ ((e.lo + e.hi) / 2) + t)
            axes = [D @ R[:, i] for i in range(3)]
            hs = e.size() / 2 * PX
            out.append((e, self.posed.apply(c), np.stack([Rp @ a for a in axes], 1), np.maximum(hs, args["step"] * args["thicken"])))
        return out

    def _carve(self, path, S, lo, seed):
        """Ouvre le passage `path` (cases de la grille des collisions, quarts de bloc) : coupe la structure la ou le corps du
        joueur la touche, pose une rampe de planches s'il faut monter ou descendre."""
        args = self._collide_args
        cells = path["cells"]
        dx, dz = path["dir"]
        X, Y, Z = S.shape

        def world(c, h):
            return np.array([(c[0] + 1.5 + lo[0]) / 4, (h + lo[1]) / 4, (c[1] + 1.5 + lo[2]) / 4])

        # 1) couper : partout ou le corps (3 x 3 x 8 cases, et une marge d'une case) touche une boite
        blocked = []
        for i, (c, h) in enumerate(cells):
            x0, z0 = max(0, c[0] - 1), max(0, c[1] - 1)
            body = S[x0:c[0] + 4, h:min(Y, h + 9), z0:c[1] + 4]
            hit = bool(body.any())
            blocked.append(hit)
            if hit or i % 4 == 0 and _near_solid(S, c, h):
                w = world(c, h) + np.array([0, 1.32, 0])   # le bas de la breche au ras du plancher : le plancher reste
                self.hole(self.model_of_world(w), (1.0, 1.25, 1.0), bones=args["include"], exclude=args["exclude"], jag=0.15,
                          seed=seed * 7 + i, min_piece=0.25)
        rng = np.random.default_rng((self.seed + 4099 * (seed + 1)) & 0xFFFFFFFF)
        d_w = world(cells[-1][0], cells[-1][1]) - world(cells[0][0], cells[0][1])
        d_w[1] = 0.0
        d_w = d_w / max(1e-9, np.linalg.norm(d_w))
        perp = np.array([dz, 0, dx], float) if dx == 0 else np.array([0, 0, 1.0])
        # eclats de bois au bord de chaque paroi traversee (a l'entree et a la sortie), quelques debris au pied de la breche
        runs, i = [], 0
        while i < len(blocked):
            if blocked[i]:
                j = i
                while j + 1 < len(blocked) and blocked[j + 1]:
                    j += 1
                runs.append((i, j))
                i = j + 1
            else:
                i += 1
        if runs:
            gs = self.group(self.numbered("wk_breche"))

            def wall(w):
                q = np.floor(np.asarray(w) * 4).astype(int) - lo
                x0, y0, z0 = np.maximum(q - 1, 0)
                return bool(S[x0:q[0] + 2, y0:q[1] + 2, z0:q[2] + 2].any())
            for (i0, i1) in runs[:3]:
                for idx, inward, nmax in ((i0, d_w, 9), (i1, -d_w, 5)):
                    c, h = cells[idx]
                    self._splinters(gs, world(c, h) + np.array([0, 1.32, 0]), perp, inward, world(c, h)[1], rng, wall, nmax)
            # des planches arrachees au pied de la breche, dehors seulement (rien au-dessus) et pas plus de 6 breches par epave
            c, h = cells[0]
            if not S[c[0]:c[0] + 3, h + 9:min(Y, h + 24), c[1]:c[1] + 3].any() and self.counters.get("debris_breche", 0) < 6:
                self.counters["debris_breche"] = self.counters.get("debris_breche", 0) + 1
                self._debris(gs, world(c, h), perp, d_w, rng)
        # 2) la rampe : des marches de collision sous le chemin la ou il passe au-dessus du plancher existant (pente, ou
        # trou du plancher sur un passage a plat), et des planches posees dessus
        sup = []
        floors = []
        path["ramps"] = []
        for i, (c, h) in enumerate(cells):
            f = 0
            col = S[c[0] + 1:c[0] + 3, :h, c[1] + 1:c[1] + 3].any(axis=(0, 2))
            if col.any():
                f = int(np.nonzero(col)[0].max()) + 1
            floors.append(f)
            if h <= f:
                continue
            sup.append(i)
            ax0 = c[0] + 1 if dx else c[0] - 0.5
            ax1 = c[0] + 2 if dx else c[0] + 3.5
            az0 = c[1] + 1 if dz else c[1] - 0.5
            az1 = c[1] + 2 if dz else c[1] + 3.5
            bot = max(f, h - 2)
            self._ramps.append(((ax0 + lo[0]) / 4, (bot + lo[1]) / 4, (az0 + lo[2]) / 4, (ax1 + lo[0]) / 4, (h + lo[1]) / 4, (az1 + lo[2]) / 4))
        path["ramps"] = list(range(len(self._ramps) - len(sup), len(self._ramps)))
        if not sup:
            return
        g = self.group(self.numbered("wk_rampe"))
        path["group"] = g
        i0, i1 = max(0, sup[0] - 1), min(len(cells) - 1, sup[-1] + 1)
        a = world(cells[i0][0], cells[i0][1])
        b = world(cells[i1][0], cells[i1][1])
        # les planchers sous la rampe (pour les etais) : (point de la rampe, hauteur du plancher dessous), monde
        under = [(world(cells[i][0], cells[i][1]), (floors[i] + lo[1]) / 4) for i in range(i0, i1 + 1)]
        self._ramp(g, a, b, perp, under, rng)

    # ------------------------------------------------------------ rampes et breches : pieces taillees dans le navire
    def _donors(self):
        """Pieces du navire (planches, bordages, plaques) dans lesquelles on taille les planches des rampes, les eclats et les
        debris des breches : la texture du navire lui-meme (vieillie, moussue, corrompue avec ses variantes)."""
        if getattr(self, "_donor_cache", None) is not None:
            return self._donor_cache
        out = []
        for e in self.els:
            if e is None or e.kind == "detail" or e.src is None or len(e.faces) < 6:
                continue
            if any(int(f["texture"]) >= self.atlas_index for f in e.faces.values()):
                continue
            d = np.sort(e.size() * PX)[::-1]
            if d[0] < 0.9 or d[1] < 0.18 or d[2] > 0.4 or d[2] < 0.05:
                continue
            nm = (" ".join([e.name] + list(e.chain))).lower()
            if any(k in nm for k in NON_STRUCTURAL) or any(k in nm for k in ("glass", "window", "lit_", "glow", "gold", "lamp", "pipe")):
                continue
            # la couleur de la piece (sa plus grande face) : ni doree / cuivree (trop saturee), ni trop claire
            big = max(e.faces.items(), key=lambda kv: abs((kv[1]["uv"][2] - kv[1]["uv"][0]) * (kv[1]["uv"][3] - kv[1]["uv"][1])))[1]
            ti = int(big["texture"])
            tw, th = self.tex_sizes[ti] if ti < len(self.tex_sizes) else self.tex_sizes[0]
            img = self.textures[ti] if ti < len(self.textures) else self.textures[0]
            sx, sy = img.shape[1] / tw, img.shape[0] / th
            u1, v1, u2, v2 = big["uv"]
            x0, x1 = sorted((int(min(u1, u2) * sx), int(max(u1, u2) * sx) + 1))
            y0, y1 = sorted((int(min(v1, v2) * sy), int(max(v1, v2) * sy) + 1))
            px = img[max(0, y0):max(y0 + 1, y1), max(0, x0):max(x0 + 1, x1)].reshape(-1, 4)
            px = px[px[:, 3] > 128][:, :3].astype(float) / 255
            if px.size == 0:
                continue
            m = px.mean(0)
            sat = (m.max() - m.min()) / max(1e-6, m.max())
            if sat > 0.45 or m.max() > 0.8:
                continue
            pref = 2 if any(k in nm for k in ("deck", "plank", "floor", "board", "wood")) else (
                1 if any(k in nm for k in ("strake", "hull", "beam", "bulwark", "rail")) else 0)
            out.append((e, self.posed.apply(self.center_model(e)), d, pref))
        self._donor_cache = out
        return out

    def _donor(self, near, rng, length=1.0, wood=True):
        """Une piece donneuse proche de `near` (monde) d'au moins `length` blocs, de preference en bois."""
        ds = self._donors()
        if not ds:
            return None
        P = np.array([x[1] for x in ds])
        dist = np.linalg.norm(P - np.asarray(near), axis=1)
        L = np.array([x[2][0] for x in ds])
        W = np.array([x[3] for x in ds])
        score = dist + np.where(L >= length, 0.0, 6.0) - (W * 4.0 if wood else 0.0)
        k = np.argsort(score)[:5]
        return ds[int(k[int(rng.integers(len(k)))])][0]

    def _piece(self, g, donor, center, axes, size, name, rng):
        """Une piece taillee dans `donor` (ses uv : sa texture) : centre (monde), axes (monde, unitaires : long, large, epais),
        tailles (blocs ; bornees par celles de la piece donneuse). Renvoie la longueur obtenue."""
        e = donor
        dd = e.size()
        order = np.argsort(-dd)
        want = np.minimum(np.asarray(size, float) * 16, dd[order])
        lo2, hi2 = e.lo.copy(), e.hi.copy()
        for role, ax in enumerate(order):
            free = dd[ax] - want[role]
            lo2[ax] = e.lo[ax] + (rng.random() * free if free > 0 else 0.0)
            hi2[ax] = lo2[ax] + want[role]
        faces = {k: _face_uv_slice(v, k, e.lo, e.hi, lo2, hi2) for k, v in e.faces.items()}
        Fw = np.zeros((3, 3))
        sz = np.zeros(3)
        for role, ax in enumerate(order):
            Fw[:, ax] = axes[role]
            sz[ax] = want[role] / 16
        if np.linalg.det(Fw) < 0:
            Fw[:, order[1]] *= -1
        self.add_box(g, self.model_of_world(np.asarray(center, float)), sz, frame=self.posed.R().T @ Fw, faces=faces, name=name)
        return want[0] / 16

    def _plank(self, g, near, center, u, side, nrm, length, width, thick, name, rng):
        """Une planche (en un ou deux morceaux si la piece donneuse est plus courte) centree en `center`, d'axe u."""
        donor = self._donor(near, rng, length)
        if donor is None:
            return
        dl = float(np.max(donor.size())) * PX
        n = max(1, int(np.ceil(length / max(0.3, dl - 0.02))))
        seg = length / n
        for k in range(n):
            c = center + u * ((k + 0.5) * seg - length / 2)
            self._piece(g, donor, c, (u, side, nrm), (seg - 0.01, width, thick), name, rng)

    def _ramp(self, g, a, b, perp, under, rng):
        """La rampe de a a b (monde, hauteur des pieds) : 3 ou 4 planches de largeurs et longueurs inegales, un peu de
        travers, posees sur des traverses ; dessous, la ou elle passe au-dessus du plancher (`under` : points de la rampe
        et hauteur du plancher), des paires d'etais avec entretoises et echarpes."""
        along = b - a
        L = float(np.linalg.norm(along))
        u = along / L
        nrm = np.cross(u, perp)
        if nrm[1] < 0:
            nrm = -nrm
        side = np.cross(nrm, u)
        mid = (a + b) / 2
        n = 4 if rng.random() < 0.55 else 3
        offs = (-0.38, -0.13, 0.13, 0.38) if n == 4 else (-0.33, 0.0, 0.33)
        width = 0.23 if n == 4 else 0.29
        missing = int(rng.integers(n)) if n == 4 and rng.random() < 0.3 else -1
        for k, off in enumerate(offs):
            if k == missing:
                continue
            yaw = np.radians(rng.normal(0, 2.5))
            roll = np.radians(rng.normal(0, 3.0))
            uk = u * np.cos(yaw) + side * np.sin(yaw)
            sk = side * np.cos(yaw) - u * np.sin(yaw)
            nk = nrm * np.cos(roll) + sk * np.sin(roll)
            sk = np.cross(nk, uk)
            th = 0.08 + 0.04 * rng.random()
            ln = L * (0.9 + 0.12 * rng.random()) + 0.3
            c = mid + side * (off + 0.025 * (rng.random() - 0.5)) + u * (0.2 * (rng.random() - 0.5)) - nrm * (th / 2 - 0.03)
            self._plank(g, mid, c, uk, sk, nk, ln, width - 0.03 * rng.random(), th, "planche_rampe", rng)
        ts = (0.12, 0.5, 0.88) if L > 2.2 else (0.18, 0.82)
        for t in ts:
            c = a + along * t - nrm * 0.17 + u * (0.08 * (rng.random() - 0.5))
            self._plank(g, c, c, side, u, nrm, 1.1 + 0.15 * rng.random(), 0.14, 0.1, "traverse_rampe", rng)
        # etais : une paire de poteaux tous les 1.5 bloc environ la ou la rampe passe a plus de 0.55 bloc au-dessus du plancher
        # (et sous le bout haut), une entretoise entre eux s'ils sont hauts, une echarpe en diagonale entre deux paires
        up = np.array([0, 1.0, 0])
        picks, last = [], -99
        for k, (w, f) in enumerate(under):
            gap = w[1] - f
            end = k == len(under) - 1 or k == 0
            if gap >= 0.55 and (k - last >= 6 or end and k - last >= 3):
                picks.append((w, f))
                last = k
        prev = None
        for w, f in picks:
            post = w[1] - f - 0.2
            if post < 0.3:
                continue
            for sgn in (-1, 1):
                c = np.array([w[0], f + post / 2, w[2]]) + perp * sgn * 0.42
                self._plank(g, c, c, up, perp, np.cross(up, perp), post, 0.17, 0.15, "etai_rampe", rng)
            if post > 0.9:
                c = np.array([w[0], f + post * 0.45, w[2]])
                self._plank(g, c, c, perp, up, np.cross(perp, up), 0.98, 0.13, 0.09, "entretoise_rampe", rng)
            if prev is not None and post > 0.9:
                p0 = np.array([prev[0][0], prev[1] + 0.15, prev[0][2]]) + perp * 0.5
                p1 = np.array([w[0], w[1] - 0.25, w[2]]) + perp * 0.5
                dd = p1 - p0
                ln = float(np.linalg.norm(dd))
                if ln > 0.6:
                    du = dd / ln
                    q = np.cross(du, perp)
                    q = q / np.linalg.norm(q)
                    self._plank(g, (p0 + p1) / 2, (p0 + p1) / 2, du, q, np.cross(du, q), ln, 0.12, 0.08, "echarpe_rampe", rng)
            prev = (w, f)

    def _splinters(self, g, center, perp, inward, floor_y, rng, wall, n=9):
        """Eclats au bord d'une breche : des lattes cassees qui partent de la paroi (la ou elle etait, `wall`), sur le
        pourtour de la breche (ellipse de 1 x 1.25 bloc autour de `center`, dans le plan de la paroi), pointees vers son
        centre et un peu vers l'interieur."""
        up = np.array([0, 1.0, 0])
        placed = 0
        for k in range(n * 3):
            if placed >= n:
                break
            # les cotes et le haut de la breche seulement : en bas, c'est le plancher ou l'on marche (pas de piquets)
            t = -0.35 + (np.pi + 0.7) * rng.random()
            r = 0.9 + 0.12 * rng.random()
            rim = center + perp * 1.0 * np.cos(t) * r + up * 1.25 * np.sin(t) * r
            if rim[1] < floor_y + 0.25 or not wall(rim):
                continue
            radial = center - rim
            radial = radial / np.linalg.norm(radial)
            d = radial + inward * (0.15 + 0.3 * rng.random()) + rng.normal(size=3) * 0.08
            d = d / np.linalg.norm(d)
            q = np.cross(d, inward)
            if np.linalg.norm(q) < 1e-3:
                q = np.cross(d, up)
            q = q / np.linalg.norm(q)
            ln = 0.18 + 0.27 * rng.random()
            donor = self._donor(rim, rng, ln, wood=False)
            if donor is not None:
                self._piece(g, donor, rim + d * (ln / 2 - 0.06), (d, q, np.cross(d, q)), (ln, 0.06 + 0.06 * rng.random(), 0.04),
                            "eclat_breche", rng)
                placed += 1

    def _debris(self, g, foot, perp, d, rng, n=3):
        """Quelques planches cassees couchees au pied de la breche, de part et d'autre du passage."""
        up = np.array([0, 1.0, 0])
        for k in range(n):
            sgn = -1 if k % 2 == 0 else 1
            yaw = rng.random() * np.pi
            u = np.array([np.cos(yaw), 0, np.sin(yaw)])
            tilt = np.radians(4 + 10 * rng.random())
            u = u * np.cos(tilt) + up * np.sin(tilt)
            q = np.cross(up, u)
            q = q / np.linalg.norm(q)
            nn = np.cross(u, q)
            ln = 0.6 + 0.6 * rng.random()
            c = foot + perp * sgn * (0.95 + 0.5 * rng.random()) + d * (rng.random() - 0.7) * 0.9 + up * (0.05 + np.sin(tilt) * ln / 2)
            donor = self._donor(c, rng, ln, wood=False)
            if donor is not None:
                self._piece(g, donor, c, (u, q, nn), (ln, 0.2 + 0.08 * rng.random(), 0.07), "debris_breche", rng)


    # ------------------------------------------------------------ export
    def patch(self):
        """Le patch (dict) : plages retirees, elements et os ajoutes, textures, pose, dechirures."""
        removed = sorted(e.src for e in self.els if e is not None and e.src is not None and not e.alive)
        # elements d'origine invisibles ou non-cubes : jamais retires (le jeu les ignore aussi)
        ranges = []
        for i in removed:
            if ranges and ranges[-1][1] == i - 1:
                ranges[-1][1] = i
            else:
                ranges.append([i, i])
        add, gl = [], []
        index = {}
        for gi, G in enumerate(self.groups):
            ids = []
            for e in G["elems"]:
                if not e.alive or id(e) in index:
                    continue
                index[id(e)] = len(add)
                ids.append(len(add))
                add.append(self._element_json(e))
            gl.append({"name": G["name"], "origin": [round(float(x), 4) for x in G["origin"]],
                       "rotation": [round(x, 4) for x in euler_zyx(G["R"])], "parent": int(G["parent"]), "elements": ids})
        uses_atlas = any(int(f["texture"]) >= self.atlas_index for a in add for f in a["faces"].values())
        return {"format": 1, "ship": self.ship, "source": "models/entity/%s.bbmodel" % self.ship, "sourceElements": self.n_src,
                "sourceHash": self.hash, "remove": ranges, "add": add, "groups": gl,
                "textures": [DETAILS_TEXTURE] if uses_atlas else [], "pose": self.posed.to_json(), "tears": self.tears}

    def _element_json(self, e):
        c = e.R @ ((e.lo + e.hi) / 2) + e.t
        h = (e.hi - e.lo) / 2
        fr = c - h
        to = c + h
        faces = {}
        for k, v in e.faces.items():
            f = {"uv": [round(float(x), 4) for x in v["uv"]], "texture": int(v["texture"])}
            if v.get("rotation"):
                f["rotation"] = int(v["rotation"])
            faces[k] = f
        return {"name": e.name, "from": [round(float(x), 4) for x in fr], "to": [round(float(x), 4) for x in to],
                "origin": [round(float(x), 4) for x in c], "rotation": [round(x, 4) for x in euler_zyx(e.R)], "faces": faces}

    def patched_model(self):
        """Le modele patche (comme WreckPatch.apply en Java) : pour les apercus et l'audit."""
        p = self.patch()
        return apply_patch(copy.deepcopy(self.model), p), p

    # ------------------------------------------------------------ quads pour le rendu
    def quads(self, variant=None, posed=True, details=True, intact=False):
        """Quads (blocs) des elements vivants, poses (os ajoutes et pose de l'epave) ; variant : os only_* filtres."""
        P, UV, T, G, S, N = [], [], [], [], [], []
        Rp = self.posed.R()
        elems = [e for e in self.els if e is not None and (e.src is not None)] if intact else self.live()
        for e in elems:
            if not intact and not details and e.kind == "detail":
                continue
            if variant is not None and not intact and not self._shown(e, variant):
                continue
            R, t = (e.R, e.t) if intact else self.eff(e)
            for fname, f in e.faces.items():
                n, ud, vd = [np.array(x) for x in FACES[fname]]
                cu, cv = (0, 1, 1, 0), (0, 0, 1, 1)
                lo, hi = e.lo, e.hi
                corners = []
                for k in range(4):
                    p = np.empty(3)
                    for ax in range(3):
                        if n[ax] != 0:
                            p[ax] = hi[ax] if n[ax] > 0 else lo[ax]
                        elif ud[ax] != 0:
                            a0, a1 = (lo[ax], hi[ax]) if ud[ax] > 0 else (hi[ax], lo[ax])
                            p[ax] = a0 + (a1 - a0) * cu[k]
                        else:
                            a0, a1 = (lo[ax], hi[ax]) if vd[ax] > 0 else (hi[ax], lo[ax])
                            p[ax] = a0 + (a1 - a0) * cv[k]
                    corners.append(R @ p + t)
                cm = to_model(np.array(corners))
                if posed and not intact:
                    cm = self.posed.apply(cm)
                ti = int(f["texture"])
                tw, th = (WA.SIZE, WA.SIZE) if ti >= self.atlas_index else self.tex_sizes[ti]
                u1, v1, u2, v2 = [float(x) for x in f["uv"]]
                r = int(f.get("rotation", 0) or 0) // 90 % 4
                uvs = [((u1 + (u2 - u1) * cu[(k + r) % 4]) / tw, (v1 + (v2 - v1) * cv[(k + r) % 4]) / th) for k in range(4)]
                nn = np.cross(cm[1] - cm[0], cm[3] - cm[0])
                L = np.linalg.norm(nn)
                if L < 1e-12:
                    continue
                nn /= L
                ctr = cm.mean(0)
                nw = (R @ n)
                nw = to_model(nw) * 16
                if posed and not intact:
                    nw = Rp @ nw
                nw /= max(1e-12, np.linalg.norm(nw))
                P.append(cm)
                UV.append(uvs)
                T.append(ti)
                G.append(e.name.startswith("glow"))
                S.append(OPP[fname] not in e.faces)
                N.append(nw)
                del ctr
        return {"P": np.array(P).reshape(-1, 4, 3), "UV": np.array(UV).reshape(-1, 4, 2), "T": np.array(T, int), "G": np.array(G, bool),
                "S": np.array(S, bool), "N": np.array(N).reshape(-1, 3)}

    def _shown(self, e, variant):
        g = e.group
        while g is not None and g >= 0:
            if not shown_for(self.groups[g]["name"], variant):
                return False
            g = self.groups[g]["parent"]
        return True

    def variant_textures(self, variant, ghost=None):
        """Les textures d'une variante (navire transforme comme en Java) + l'atlas des details."""
        out = []
        owner = ghost if ghost else self.ship
        for i, img in enumerate(self.textures):
            src = img
            if ghost:
                p = os.path.join(ASSETS, "textures/entity/%s.png" % ghost)
                src = np.array(Image.open(p).convert("RGBA"))
            tears = [(t["rect"][0], t["rect"][1], t["rect"][2], t["rect"][3], t["amount"], t.get("keep")) for t in self.tears if t["texture"] == i]
            key = (variant, owner, i, json.dumps(tears))
            if key not in self._tex_cache:
                self._tex_cache[key] = WT.transform(src, variant, WT.seed(owner, i, variant), tears)
            out.append(self._tex_cache[key])
        out.append(self.atlas)
        return out

    # ------------------------------------------------------------ audit (methode necrolib_c.audit : zero defaut)
    def audit(self, verbose=True):
        """Defauts des elements AJOUTES (details et parties deplacees) : faces paralleles superposees a moins de 1/64 bloc
        (deux sens, contre tous les elements voisins), cubes plus minces que 1/64 bloc (faces opposees texturees), texels
        alpha hors {0, 255} et faces pleines sur texels transparents de l'atlas ; textures des variantes alpha 0/255 ;
        contrat des os (fx_* vides, pulse_*/flicker_* avec des cubes glow*, only_* valides)."""
        rep = {"coplanar": [], "thin": [], "alpha": [], "contract": [], "tex_alpha": []}
        live = self.live()
        added = [e for e in live if e.kind == "detail" or (e.kind == "moved" and e.group is not None)]
        faces_all = []
        for e in live:
            R, t = self.eff(e)
            for fname, f in e.faces.items():
                n = np.array(FACES[fname][0], float)
                axis = int(np.argmax(np.abs(n)))
                coord = e.hi[axis] if n[axis] > 0 else e.lo[axis]
                nw = D @ (R @ n)
                c = (e.lo + e.hi) / 2
                c[axis] = coord
                pw = to_model(R @ c + t)
                faces_all.append((e, fname, nw, float(nw @ pw), pw))
        # paires paralleles proches : regroupees par direction
        buckets = {}
        for i, (e, fname, nw, d, pw) in enumerate(faces_all):
            s = 1
            for x in nw:
                if abs(x) > 1e-3:
                    s = 1 if x > 0 else -1
                    break
            key = tuple(np.round(nw * s * 500).astype(int))
            buckets.setdefault(key, []).append((d * s, i))
        added_ids = set(id(e) for e in added)

        def posed(e):
            g = e.group
            while g is not None and g >= 0:
                if not np.allclose(self.groups[g]["R"], np.eye(3)):
                    return True
                g = self.groups[g]["parent"]
            return False
        # les variantes ou chaque element est dessine (os only_*) : deux details de variantes differentes ne se voient jamais
        looks = list(VARIANTS) + ["fantome"]
        masks = {}
        for e in live:
            m = 0
            for k, v in enumerate(looks):
                if self._shown(e, v):
                    m |= 1 << k
            masks[id(e)] = m
        for key, lst in buckets.items():
            lst.sort()
            for a in range(len(lst)):
                da, ia = lst[a]
                ea = faces_all[ia][0]
                for b in range(a + 1, len(lst)):
                    db, ib = lst[b]
                    if db - da >= MIN_DIM - 1e-6:
                        break
                    eb = faces_all[ib][0]
                    if ea is eb or (id(ea) not in added_ids and id(eb) not in added_ids):
                        continue
                    # deux morceaux du navire deplaces ensemble (meme os) gardent leurs rapports d'origine : pas un defaut ajoute
                    if ea.kind != "detail" and eb.kind != "detail" and (ea.group == eb.group or not (posed(ea) or posed(eb))):
                        # parties du navire : seule une partie deplacee dans un os pose (mat tombe, canon renverse) peut creer
                        # un conflit nouveau ; les planches soulevees ou deformees sur place gardent les rapports du navire
                        continue
                    if masks[id(ea)] & masks[id(eb)] == 0:
                        continue
                    if _faces_overlap(self, faces_all[ia], faces_all[ib]):
                        rep["coplanar"].append((ea.name, faces_all[ia][1], eb.name, faces_all[ib][1], round((db - da) * 16, 4)))
                        rep.setdefault("pairs", []).append((ea, eb))
        for e in added:
            if e.kind != "detail":
                continue  # l'epaisseur des pieces du navire est la sienne (deform() ne les amincit jamais sous 1/64)
            s = e.size() * PX
            for k, (a, b) in enumerate((("west", "east"), ("down", "up"), ("north", "south"))):
                if s[k] < MIN_DIM - 1e-6 and a in e.faces and b in e.faces:
                    rep["thin"].append((e.name, k, round(s[k] * 16, 3)))
            for fname, f in e.faces.items():
                if int(f["texture"]) < self.atlas_index:
                    continue
                u1, v1, u2, v2 = f["uv"]
                sub = self.atlas[int(math.floor(min(v1, v2))):max(int(math.ceil(max(v1, v2))), int(math.floor(min(v1, v2))) + 1),
                                 int(math.floor(min(u1, u2))):max(int(math.ceil(max(u1, u2))), int(math.floor(min(u1, u2))) + 1), 3]
                if sub.size == 0 or sub.min() < 255:
                    rep["alpha"].append((e.name, fname))
        for v in VARIANTS:
            for i, t in enumerate(self.variant_textures(v)[:-1]):
                a = np.unique(t[..., 3])
                if not set(a.tolist()) <= {0, 255}:
                    rep["tex_alpha"].append((v, i, a.tolist()[:6]))
        for G in self.groups:
            nm = G["name"]
            mine = [e for e in G["elems"] if e.alive]
            if nm.startswith("fx_") and mine:
                rep["contract"].append("os fx non vide : " + nm)
            if (nm.startswith("pulse_") or nm.startswith("flicker_")) and any(not e.name.startswith("glow") for e in mine):
                rep["contract"].append("cube non glow dans " + nm)
            if nm.startswith("only_") and only_key(nm) is None:
                rep["contract"].append("os only mal nomme : " + nm)
        rep["defects"] = sum(len(v) for k, v in rep.items() if isinstance(v, list) and k != "pairs")
        if verbose:
            print("AUDIT %s : coplanaires=%d fins=%d alpha=%d alpha_textures=%d contrat=%s -> DEFAUTS = %d" % (
                self.ship, len(rep["coplanar"]), len(rep["thin"]), len(rep["alpha"]), len(rep["tex_alpha"]), rep["contract"], rep["defects"]))
            for c in rep["coplanar"][:10]:
                print("   coplanaire %s.%s ~ %s.%s d=%.4fpx" % c)
            for c in rep["thin"][:5]:
                print("   fin", c)
        return rep

    def fix_coplanar(self, rep=None):
        """Retire, de chaque paire coplanaire, le detail (le plus petit des deux s'ils le sont tous deux) : les details sont semes
        au hasard, en perdre quelques-uns ne change rien. Les conflits entre parties du navire deplacees se corrigent dans le
        generateur (angles non ronds, petit decalage). Renvoie le nombre de details retires."""
        rep = rep or self.audit(verbose=False)
        n = 0
        for ea, eb in rep.get("pairs", []):
            cand = [e for e in (ea, eb) if e.kind == "detail" and e.alive]
            if not cand:
                continue
            victim = min(cand, key=lambda e: float(np.prod(e.size())))
            victim.alive = False
            n += 1
        return n

    # ------------------------------------------------------------ fin : ecriture
    def finish(self, write=True, boards=True, icon_yaw=-40.0, icon_pitch=26.0, label=""):
        """Ecrit le patch, les 7 descripteurs (+ celui de l'epave fantome du navire de base), les icones, la planche de
        comparaison (scratchpad out138) et imprime l'audit. Renvoie (patch, rapport d'audit)."""
        self.freeze()
        rep = self.audit()
        if rep["coplanar"]:
            for _ in range(4):
                if not self.fix_coplanar(rep):
                    break
                rep = self.audit()
                if not rep["coplanar"]:
                    break
        if self.colliders is None:
            self.collide()
        p = self.patch()
        pts = self.posed.apply(self.all_points())
        lo, hi = pts.min(0), pts.max(0)
        pad = self.extent_pad
        ext = [round(float(lo[0] - pad), 3), round(float(lo[1]), 3), round(float(lo[2] - pad), 3), round(float(hi[0] + pad), 3),
               round(float(hi[1] + pad), 3), round(float(hi[2] + pad), 3)]
        cq = []
        for b in self.colliders:
            cq.extend(b)
        if write:
            os.makedirs(os.path.join(ASSETS, "wreck"), exist_ok=True)
            with open(os.path.join(ASSETS, "wreck/%s.patch.json" % self.ship), "w") as f:
                json.dump(p, f, separators=(",", ":"))
            descs = [(v, "epave_%s_%s" % (self.ship, v), None) for v in VARIANTS]
            if self.ship in GHOSTS:
                descs.append(("fantome", "epave_" + GHOSTS[self.ship][0], GHOSTS[self.ship][0]))
            for v, did, ghost in descs:
                d = {"model": "models/entity/%s.bbmodel" % self.ship, "texture": "textures/entity/%s.png" % (ghost or self.ship),
                     "patch": "wreck/%s.patch.json" % self.ship, "ship": self.ship, "variant": v, "decor": None, "extent": ext,
                     "colliders": [], "colliders_q": cq, "light": int(self.light), "spots": self.spots}
                if ghost:
                    d["ghost"] = ghost
                with open(os.path.join(ASSETS, "wreck/%s.json" % did), "w") as f:
                    f.write(json.dumps(d, separators=(",", ":")) + "\n")
            # les fichiers des anciennes variantes maudites de ce navire (sept variantes) : supprimes
            for v in OBSOLETE_VARIANTS:
                for rel in ("wreck/epave_%s_%s.json" % (self.ship, v), "textures/item/epave_%s_%s.png" % (self.ship, v)):
                    if os.path.exists(os.path.join(ASSETS, rel)):
                        os.remove(os.path.join(ASSETS, rel))
            # icones
            for v, did, ghost in descs:
                Q = self.quads(v)
                ic = WR.icon(Q, self.variant_textures(v, ghost), yaw=icon_yaw, pitch=icon_pitch)
                Image.fromarray(ic, "RGBA").save(os.path.join(ASSETS, "textures/item/%s.png" % did))
        size = os.path.getsize(os.path.join(ASSETS, "wreck/%s.patch.json" % self.ship)) if write else 0
        print("%s : patch %d Ko, %d retires, %d ajoutes, %d os, %d dechirures, etendue %s, %d boites" % (
            self.ship, size // 1024, sum(r[1] - r[0] + 1 for r in p["remove"]), len(p["add"]), len(p["groups"]), len(self.tears), ext,
            len(self.colliders)))
        if boards:
            self.board(label=label or "audit : %d defaut(s)" % rep["defects"])
        return p, rep

    # ------------------------------------------------------------ planches
    def board(self, label="", out=None, W=520, H=340):
        """Planche de comparaison : navire intact + epave des 4 variantes (3/4), puis profil, dessus, nuit (maudite)."""
        Qi = self.quads(intact=True)
        cam = WR.frame(Qi, -38, 20, fov=30, margin=0.82)
        tiles = [("navire intact", WR.render(Qi, self.textures + [self.atlas], W, H, **cam))]
        Qs = {}
        for v in VARIANTS:
            Q = self.quads(v)
            Qs[v] = Q
            cw = WR.frame(Q, -38, 20, fov=30, margin=0.66)
            bg = (24, 46, 58) if v == "sous_marine" else (26, 28, 34)
            tiles.append(("epave " + VARIANT_FR[v], WR.render(Q, self.variant_textures(v), W, H, bg=bg, **cw)))
        Q = Qs["classique"]
        pts = Q["P"].reshape(-1, 3)
        lo, hi = pts.min(0), pts.max(0)
        c = (lo + hi) / 2
        span = max(hi - lo) * 1.1
        tex = self.variant_textures("classique")
        tiles.append(("profil (classique)", WR.render(Q, tex, W, H, eye=(c[0] + 80, c[1], c[2]), target=tuple(c), ortho=span)))
        tiles.append(("dessus (classique)", WR.render(Q, tex, W, H, eye=(c[0], c[1] + 80, c[2] + 0.01), target=tuple(c), ortho=span)))
        tiles.append(("3/4 arriere, nuit (maudite)", WR.render(Qs["maudite"], self.variant_textures("maudite"), W, H,
                                                               light=0.35, night=True, **WR.frame(Qs["maudite"], 145, 24, fov=30, margin=0.82))))
        tiles.append(("pres, cote bas (classique)", WR.render(Q, tex, W, H, **WR.frame(Q, -75, 10, fov=30, margin=0.42))))
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (W + 8) + 8, rows * (H + 24) + 36), (16, 16, 20))
        dr = ImageDraw.Draw(sheet)
        dr.text((8, 8), "Epave : %s (%s)  %s" % (self.french, self.ship, label), fill=(240, 230, 210))
        for k, (t, im) in enumerate(tiles):
            x, y = 8 + (k % cols) * (W + 8), 30 + (k // cols) * (H + 24)
            sheet.paste(im, (x, y + 16))
            dr.text((x + 4, y + 2), t, fill=(235, 225, 200))
        out = out or os.path.join(SCRATCH, "%s_planche.png" % self.ship)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        sheet.save(out)
        print("planche :", out)
        return out


def _faces_overlap(wk, fa, fb):
    """Deux faces (presque) paralleles se recouvrent-elles (projetees) ? Approximation par les rectangles des faces."""
    ea, na_, _, _, _ = fa[0], fa[1], fa[2], fa[3], fa[4]
    eb, nb_ = fb[0], fb[1]

    def rect(e, fname):
        R, t = wk.eff(e)
        n, ud, vd = [np.array(x, float) for x in FACES[fname]]
        lo, hi = e.lo, e.hi
        pts = []
        for cu in (0, 1):
            for cv in (0, 1):
                p = np.empty(3)
                for ax in range(3):
                    if n[ax] != 0:
                        p[ax] = hi[ax] if n[ax] > 0 else lo[ax]
                    elif ud[ax] != 0:
                        p[ax] = lo[ax] + (hi[ax] - lo[ax]) * cu
                    else:
                        p[ax] = lo[ax] + (hi[ax] - lo[ax]) * cv
                pts.append(R @ p + t)
        return to_model(np.array(pts))
    A, B = rect(ea, na_), rect(eb, nb_)
    axes = []
    for X in (A, B):
        for a in (X[1] - X[0], X[2] - X[0]):
            L = np.linalg.norm(a)
            if L > 1e-9:
                axes.append(a / L)
    for ax in axes:
        pa, pb = A @ ax, B @ ax
        if min(pa.max(), pb.max()) - max(pa.min(), pb.min()) <= 1e-4:
            return False
    return True


def _group_rects(rects):
    """Groupes de rectangles (u0, v0, u1, v1) qui se touchent ou se recouvrent : [(boite englobante, [rectangles])], les
    rectangles contenus dans un autre retires (deterministe : ordre trie)."""
    rs = sorted(set(tuple(int(x) for x in r) for r in rects))
    keep = [r for r in rs if not any(o != r and o[0] <= r[0] and o[1] <= r[1] and r[2] <= o[2] and r[3] <= o[3] for o in rs)]
    groups = []
    for r in keep:
        hit = [g for g in groups if any(r[0] <= o[2] and o[0] <= r[2] and r[1] <= o[3] and o[1] <= r[3] for o in g)]
        merged = [r]
        for g in hit:
            merged.extend(g)
            groups.remove(g)
        groups.append(merged)
    out = []
    for g in groups:
        g = sorted(g)
        box = (min(o[0] for o in g), min(o[1] for o in g), max(o[2] for o in g), max(o[3] for o in g))
        out.append((box, g))
    return sorted(out)


def _merge_rects(rects):
    """Fusionne les rectangles (u0, v0, u1, v1) qui se touchent ou se recouvrent (boite englobante, iteratif)."""
    rs = [list(r) for r in rects]
    changed = True
    while changed:
        changed = False
        out = []
        while rs:
            a = rs.pop()
            i = 0
            while i < len(rs):
                b = rs[i]
                if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                    a = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    rs.pop(i)
                    changed = True
                else:
                    i += 1
            out.append(a)
        rs = out
    return [tuple(r) for r in rs]


def _greedy(grid):
    """Fusion gloutonne d'une grille de voxels en boites (x0, y0, z0, x1, y1, z1) d'indices (fin exclue)."""
    g = grid.copy()
    nx, ny, nz = g.shape
    boxes = []
    for y in range(ny):
        layer = g[:, y, :]
        if not layer.any():
            continue
        for x in range(nx):
            if not g[x, y, :].any():
                continue
            z = 0
            while z < nz:
                if not g[x, y, z]:
                    z += 1
                    continue
                z1 = z
                while z1 + 1 < nz and g[x, y, z1 + 1]:
                    z1 += 1
                x1 = x
                while x1 + 1 < nx and g[x1 + 1, y, z:z1 + 1].all():
                    x1 += 1
                y1 = y
                while y1 + 1 < ny and g[x:x1 + 1, y1 + 1, z:z1 + 1].all():
                    y1 += 1
                g[x:x1 + 1, y:y1 + 1, z:z1 + 1] = False
                boxes.append((x, y, z, x1 + 1, y1 + 1, z1 + 1))
                z = z1 + 1
    return boxes


# ---------------------------------------------------------------- os des variantes
KEYS = list(VARIANTS) + ["fantome", "seche"]
# cles reconnues dans les noms d'os (les anciennes aussi, pour lire un vieux patch comme le jeu : WreckTypes.RETIRED)
BONE_KEYS = KEYS + list(RETIRED) + list(ALIASES)


def only_key(bone):
    """La cle de variante d'un os only_<cle>_* (la plus longue), ou None : comme WreckTypes.onlyKey (only_maudite_necrotique_*
    lu comme maudite ; only_maudite_sang_* etc. : cle abandonnee, dessinee par aucune variante)."""
    if not bone.startswith("only_"):
        return None
    rest = bone[5:]
    best = None
    for k in BONE_KEYS:
        if (rest == k or rest.startswith(k + "_")) and (best is None or len(k) > len(best)):
            best = k
    return ALIASES.get(best, best)


def shown_for(bone, variant):
    k = only_key(bone)
    if k is None:
        return True
    if k == "seche":
        return variant != "sous_marine"
    return k == variant


# ---------------------------------------------------------------- details de variante
class Ignored:
    """Details d'une variante abandonnee (maudite_sang, maudite_impie, maudite_spectral) : chaque appel ne cree rien."""

    def __init__(self, key):
        self.key = key
        self.colour = None
        self.rng = np.random.default_rng(0)

    def __getattr__(self, name):
        return lambda *a, **k: None


class Details:
    """Fabrique de details d'une variante (ou d'un groupe) : chaque appel cree un os only_<cle>_<nom> (et ses os animes)."""

    def __init__(self, wk, key):
        if key not in KEYS:
            raise ValueError("variante inconnue : " + key)
        self.wk, self.key = wk, key
        self.rng = np.random.default_rng((wk.seed + sum(map(ord, key)) * 7) & 0xFFFFFFFF)
        self.colour = CURSE.get(key)

    def bone(self, what, pivot=None, parent=None):
        return self.wk.group(self.wk.numbered("only_%s_%s" % (self.key, what)), parent=parent, pivot=pivot)

    def anim(self, kind, pivot, parent):
        """Os anime du contrat NecroRig (sway, wave, wavez, flicker, pulse, bob) sous un os de variante."""
        return self.wk.group(self.wk.numbered(kind), parent=parent, pivot=pivot)

    def _frame(self, direction, roll=0.0):
        """Repere (colonnes : x, y, z locaux en modele) dont l'axe y suit `direction`."""
        y = np.asarray(direction, float)
        y = y / np.linalg.norm(y)
        h = np.array([1.0, 0, 0]) if abs(y[0]) < 0.9 else np.array([0, 0, 1.0])
        x = np.cross(y, h)
        x /= np.linalg.norm(x)
        z = np.cross(x, y)
        F = np.stack([x, y, z], 1)
        if roll:
            F = axis_rot(y, roll) @ F
        return F

    def box(self, g, center, size, direction=(0, 1, 0), mat="wood_old", name="detail", glow=False, roll=0.0):
        return self.wk.add_box(g, center, size, self._frame(direction, roll), mat, name, glow)

    def fx(self, kind, p, parent=None):
        """Point d'emission de particules (os vide fx_<kind>_<n>) : bubble, leaf, insect, mist, flame, glint, soul, drip."""
        g = parent if parent is not None else self.bone("fx")
        return self.wk.group(self.wk.numbered("fx_" + kind), parent=g, pivot=p)

    # -------- fond marin
    def algae(self, p, h=1.3, count=3, mat="algae", spread=0.25):
        """Touffe d'algues qui ondulent (os wave_) : brins minces qui montent selon la verticale du monde depuis p."""
        g = self.bone("algues", pivot=p)
        up = self.wk.up()
        for i in range(count):
            a = self.anim("wave" if i % 2 == 0 else "wavez", p, g)
            off = (self.rng.random(3) - 0.5) * spread
            off -= up * (off @ up)
            hh = h * (0.6 + 0.6 * self.rng.random())
            base = np.asarray(p, float) + off
            lean = up + (self.rng.random(3) - 0.5) * 0.25
            self.box(a, base + lean / np.linalg.norm(lean) * hh / 2, (0.07 + 0.04 * self.rng.random(), hh, 0.04), lean,
                     mat if self.rng.random() < 0.7 else "kelp", "algue", roll=self.rng.random() * 180)
        return g

    def barnacles(self, p, n, count=6, radius=0.35, mat="barnacle"):
        """Balanes : petits cubes sur une surface (p, normale n)."""
        g = self.bone("balanes")
        n = np.asarray(n, float) / np.linalg.norm(n)
        F = self._frame(n)
        for i in range(count):
            d = F[:, 0] * (self.rng.random() - 0.5) * 2 * radius + F[:, 2] * (self.rng.random() - 0.5) * 2 * radius
            s = 0.06 + 0.06 * self.rng.random()
            self.box(g, np.asarray(p) + d + n * (s / 2 + 1.0 / 32), (s, s * 0.8, s), n, mat if self.rng.random() < 0.8 else "shell", "balane",
                     roll=self.rng.random() * 90)
        return g

    def coral(self, p, size=0.6, mat=None):
        """Corail branchu (quelques branches qui montent)."""
        mat = mat or ["coral_pink", "coral_orange", "coral_purple", "coral_yellow"][int(self.rng.integers(4))]
        g = self.bone("corail")
        up = self.wk.up()
        for i in range(4):
            dirn = up + (self.rng.random(3) - 0.5) * 1.2
            dirn /= np.linalg.norm(dirn)
            L = size * (0.5 + 0.6 * self.rng.random())
            self.box(g, np.asarray(p) + dirn * L / 2, (0.09, L, 0.09), dirn, mat, "corail", roll=self.rng.random() * 90)
        return g

    # -------- jungle
    def moss(self, p, n, size=0.7, mat="moss"):
        """Plaque de mousse en relief sur une surface (deux plaques decalees, 1/32 bloc au-dessus)."""
        g = self.bone("mousse")
        n = np.asarray(n, float) / np.linalg.norm(n)
        th = 0.03
        for k in range(2):
            s = size * (0.6 + 0.5 * self.rng.random())
            # plaque k : son dessous a 1/32 bloc de la surface, la seconde posee 1/32 au-dessus de la premiere
            off = 1.0 / 32 + th / 2 + k * (th + 1.0 / 32)
            self.box(g, np.asarray(p) + n * off, (s, th, s * (0.6 + 0.6 * self.rng.random())), n,
                     mat if k == 0 else "moss_light", "mousse", roll=self.rng.random() * 180)
        return g

    def vine(self, p, length=2.0, leaves=True, mat="vine"):
        """Liane qui pend (os wave_ au point d'attache) : brin vertical (monde) et feuilles."""
        g = self.bone("liane", pivot=p)
        a = self.anim("wave", p, g)
        down = -self.wk.up()
        L = length * (0.7 + 0.5 * self.rng.random())
        self.box(a, np.asarray(p) + down * L / 2, (0.06, L, 0.06), down, mat, "liane")
        if leaves:
            Fv = self._frame(down)
            for k in range(int(L / 0.45)):
                q = np.asarray(p) + down * (0.3 + k * 0.45 + 0.1 * self.rng.random())
                side = 1 if k % 2 == 0 else -1
                # la feuille a plat, ecartee du brin (jamais dans le plan de ses faces)
                c = q + Fv[:, 0] * side * (0.03 + 0.015 + 1.0 / 32 + 0.04 * self.rng.random())
                self.box(a, c, (0.2, 0.03, 0.14), Fv[:, 0], "leaf" if k % 2 else "leaf_dark", "feuille", roll=20 + self.rng.random() * 140)
        return g

    def fern(self, p, size=0.6):
        g = self.bone("fougere")
        up = self.wk.up()
        for i in range(5):
            d = up + (self.rng.random(3) - 0.5) * 1.6
            d /= np.linalg.norm(d)
            self.box(g, np.asarray(p) + d * size / 2, (0.16, size, 0.03), d, "fern", "fougere", roll=self.rng.random() * 180)
        return g

    def flower(self, p, mat=None):
        mat = mat or ["flower_red", "flower_yellow", "flower_white", "flower_purple", "flower_blue"][int(self.rng.integers(5))]
        g = self.bone("fleur")
        up = self.wk.up()
        self.box(g, np.asarray(p) + up * 0.15, (0.04, 0.3, 0.04), up, "grass", "tige")
        self.box(g, np.asarray(p) + up * 0.32, (0.16, 0.08, 0.16), up, mat, "fleur")
        return g

    def root(self, p, direction, length=1.5, mat="root"):
        g = self.bone("racine")
        d = np.asarray(direction, float) / np.linalg.norm(direction)
        self.box(g, np.asarray(p) + d * length / 2, (0.14, length, 0.12), d, mat, "racine", roll=self.rng.random() * 180)
        return g

    # -------- maudites
    def crystal(self, p, size=0.7, count=3):
        """Amas de cristaux lumineux de la couleur de la variante (os pulse_)."""
        col = self.colour or "spectral"
        g = self.bone("cristaux", pivot=p)
        a = self.anim("pulse", p, g)
        up = self.wk.up()
        for i in range(count):
            d = up + (self.rng.random(3) - 0.5) * 0.9
            d /= np.linalg.norm(d)
            L = size * (0.5 + 0.7 * self.rng.random())
            w = 0.12 + 0.1 * self.rng.random()
            self.box(a, np.asarray(p) + d * L / 2, (w, L, w), d, "glow_crystal_" + col, "glow_cristal", glow=True, roll=45)
        return g

    def vein(self, p, direction, length=1.2, n=(0, 1, 0)):
        """Veine lumineuse posee sur une surface (os pulse_)."""
        col = self.colour or "spectral"
        g = self.bone("veine", pivot=p)
        a = self.anim("pulse", p, g)
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        nn = np.asarray(n, float) / np.linalg.norm(n)
        F = np.stack([np.cross(d, nn), d, nn], 1)
        self.wk.add_box(a, np.asarray(p) + nn * (1.0 / 32 + 0.02), (0.06, length, 0.03), F, "glow_vein_" + col, "glow_veine", glow=True)
        return g

    def flame(self, p, size=0.35):
        """Flamme spectrale (os flicker_) de la couleur de la variante, et son point fx_flame."""
        col = self.colour or "spectral"
        g = self.bone("flamme", pivot=p)
        a = self.anim("flicker", p, g)
        up = self.wk.up()
        self.box(a, np.asarray(p) + up * size / 2, (size * 0.45, size, size * 0.45), up, "glow_flame_" + col, "glow_flamme", glow=True)
        self.box(a, np.asarray(p) + up * size * 0.3, (size * 0.7, size * 0.45, size * 0.7), up, "glow_flame_" + col, "glow_flamme", glow=True,
                 roll=45)
        self.fx("flame", np.asarray(p) + up * size, parent=g)
        return g

    # -------- communs
    def rag(self, p, length=1.2, width=0.5, mat="cloth_dirty"):
        """Lambeau de toile qui pend et ondule (os wave_)."""
        g = self.bone("lambeau", pivot=p)
        a = self.anim("wavez", p, g)
        down = -self.wk.up()
        F = self._frame(down, self.rng.random() * 180)
        self.wk.add_box(a, np.asarray(p) + down * length / 2, (width, length, 0.03), F, mat, "lambeau")
        return g

    def rope(self, p, length=1.5, mat="rope"):
        """Cordage qui pend et se balance (os sway_)."""
        g = self.bone("cordage", pivot=p)
        a = self.anim("sway", p, g)
        down = -self.wk.up()
        self.box(a, np.asarray(p) + down * length / 2, (0.05, length, 0.05), down, mat, "cordage")
        return g


# ---------------------------------------------------------------- application du patch (comme WreckPatch.apply)
def apply_patch(model, patch):
    elements = model["elements"]
    removed = set()
    for a, b in patch["remove"]:
        removed.update(range(a, b + 1))
    gone = set(elements[i]["uuid"] for i in removed)
    kept = [e for i, e in enumerate(elements) if i not in removed]
    uuids = []
    for k, e in enumerate(patch["add"]):
        e = dict(e)
        e["uuid"] = "wreck-%d" % k
        e.setdefault("type", "cube")
        uuids.append(e["uuid"])
        kept.append(e)
    model["elements"] = kept

    def prune(ch):
        out = []
        for c in ch:
            if isinstance(c, str):
                if c not in gone:
                    out.append(c)
            else:
                c["children"] = prune(c.get("children", []))
                out.append(c)
        return out
    model["outliner"] = prune(model["outliner"])
    groups = []
    for g in patch["groups"]:
        b = {"name": g["name"], "origin": g["origin"], "rotation": g["rotation"], "uuid": "wreck-bone-%d" % len(groups),
             "children": [uuids[i] for i in g["elements"]]}
        if 0 <= g.get("parent", -1) < len(groups):
            groups[g["parent"]]["children"].append(b)
        else:
            model["outliner"].append(b)
        groups.append(b)
    for t in patch.get("textures", []):
        model.setdefault("textures", []).append({"name": t["name"], "uv_width": t["uv_width"], "uv_height": t["uv_height"]})
    model.pop("animations", None)
    return model


# ---------------------------------------------------------------- registre des 82 objets (agent fondation, une fois)
def all_ids():
    """[(id, nom FR capitalise, nom EN, navire, variante)] dans l'ordre de WreckTypes.ALL."""
    out = []
    for sid, fr, en in SHIPS:
        for v in VARIANTS:
            nfr = "Épave de %s (%s)" % (fr, VARIANT_FR[v])
            nen = "%s Wreck (%s)" % (en, VARIANT_EN[v])
            out.append(("epave_%s_%s" % (sid, v), nfr, nen, sid, v))
    for base, (gid, fr, en) in GHOSTS.items():
        out.append(("epave_" + gid, "Épave de " + fr, en + " Wreck", base, "fantome"))
    return out


def write_registry():
    """Ecrit blockstates, items, modeles d'item, noms FR/EN, onglet, tags dragon_immune / wither_immune des 82 epaves, et
    retire ceux des anciennes variantes maudites (OBSOLETE_VARIANTS).
    Idempotent. A NE PAS relancer par les agents des navires (fichiers partages, deja ecrits)."""
    sys.path.insert(0, os.path.join(ROOT, "tools/jungle"))
    import write_jungle_registry as WJ
    WJ.write(os.path.join(ASSETS, "models/block/wreck.json"),
             {"parent": "minecraft:block/block", "textures": {"particle": "minecraft:block/dark_oak_planks"}, "elements": []})
    fr = [("itemGroup.medievalships.wrecks", "Épaves de navires")]
    en = [("itemGroup.medievalships.wrecks", "Ship Wrecks")]
    ids = []
    for did, nfr, nen, sid, v in all_ids():
        WJ.write(os.path.join(ASSETS, "blockstates", did + ".json"), {"variants": {"": {"model": "medievalships:block/wreck"}}})
        WJ.write(os.path.join(ASSETS, "items", did + ".json"), {"model": {"type": "minecraft:model", "model": "medievalships:item/" + did}})
        WJ.write(os.path.join(ASSETS, "models/item", did + ".json"), {"parent": "minecraft:item/generated", "textures": {"layer0": "medievalships:item/" + did}})
        fr.append(("block.medievalships." + did, nfr))
        en.append(("block.medievalships." + did, nen))
        ids.append(did)
    WJ.lang("fr_fr", fr)
    WJ.lang("en_us", en)
    WJ.tags(ids)
    removed = remove_obsolete()
    print("%d epaves : blockstates, items, modeles d'item, noms et tags ecrits (%d fichiers ou entrees d'anciennes variantes retires)"
          % (len(ids), removed))


def remove_obsolete():
    """Retire tout ce qui reste des anciennes variantes maudites (maudite_sang, maudite_impie, maudite_necrotique,
    maudite_spectral) : descripteurs, icones, blockstates, items, modeles d'item, noms FR/EN, entrees des tags. Idempotent."""
    old = set("epave_%s_%s" % (sid, v) for sid, _, _ in SHIPS for v in OBSOLETE_VARIANTS)
    n = 0
    for did in sorted(old):
        for rel in ("wreck/%s.json" % did, "textures/item/%s.png" % did, "blockstates/%s.json" % did, "items/%s.json" % did,
                    "models/item/%s.json" % did):
            p = os.path.join(ASSETS, rel)
            if os.path.exists(p):
                os.remove(p)
                n += 1
    for lang in ("fr_fr", "en_us"):
        p = os.path.join(ASSETS, "lang", lang + ".json")
        with open(p, encoding="utf-8") as f:
            lines = f.read().rstrip().split("\n")
        keep = []
        for line in lines:
            s = line.strip()
            if s.startswith('"block.medievalships.') and s.split('"')[1][len("block.medievalships."):] in old:
                n += 1
                continue
            keep.append(line)
        # la derniere entree ne garde pas de virgule
        k = len(keep) - 2
        while k >= 0 and not keep[k].strip():
            k -= 1
        if k >= 0 and keep[k].rstrip().endswith(","):
            keep[k] = keep[k].rstrip()[:-1]
        out = "\n".join(keep) + "\n"
        json.loads(out)
        with open(p, "w", encoding="utf-8") as f:
            f.write(out)
    for name in ("dragon_immune", "wither_immune"):
        p = os.path.join(ROOT, "src/main/resources/data/minecraft/tags/block", name + ".json")
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        values = [x for x in data["values"] if x.split(":", 1)[-1] not in old]
        n += len(data["values"]) - len(values)
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps({"replace": data.get("replace", False), "values": values}, indent=2, ensure_ascii=False) + "\n")
    return n


def placeholder_icons(force=False):
    """Icones provisoires (navire intact, texture de la variante) des epaves dont le generateur n'a pas encore tourne."""
    for sid, fr, en in SHIPS:
        if os.path.exists(os.path.join(ASSETS, "wreck/%s.patch.json" % sid)):
            continue  # un navire genere a les icones de son epave (ecrites par finish())
        todo = [v for v in VARIANTS if force or not os.path.exists(os.path.join(ASSETS, "textures/item/epave_%s_%s.png" % (sid, v)))]
        ghost = GHOSTS.get(sid)
        gpath = os.path.join(ASSETS, "textures/item/epave_%s.png" % ghost[0]) if ghost else None
        if not todo and (not ghost or os.path.exists(gpath)):
            continue
        wk = Wreck(sid, unlight=False, verbose=False)
        wk.pose(roll=14, pitch=-2, bury=0.5)
        Q = wk.quads(intact=False)
        for v in todo:
            ic = WR.icon(Q, wk.variant_textures(v), yaw=-40, pitch=26)
            Image.fromarray(ic, "RGBA").save(os.path.join(ASSETS, "textures/item/epave_%s_%s.png" % (sid, v)))
        if ghost and (force or not os.path.exists(gpath)):
            ic = WR.icon(Q, wk.variant_textures("fantome", ghost[0]), yaw=-40, pitch=26)
            Image.fromarray(ic, "RGBA").save(gpath)
        print("icones provisoires :", sid, len(todo))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "registry":
        write_registry()
    elif cmd == "icons":
        placeholder_icons(force="--force" in sys.argv)
    elif cmd == "fixture":
        print(WT.fixture(os.path.join(ROOT, "src/test/resources/wreck_texture_fixture.json")))
    else:
        print(__doc__)


# ------------------------------------------------------------ simulation de marche (acces aux cales)
FOOT, HEAD = 3, 8   # le joueur (0.6 x 1.8) en quarts de bloc : 3 x 3 cases, 8 de haut (2.0 : un plafond a 1.75 l'arrete)


def _solid_grid(colliders, margin=14):
    q = np.array(colliders, dtype=np.int64).reshape(-1, 6)
    lo = np.array([q[:, 0].min() - margin, 0, q[:, 2].min() - margin])
    hi = np.array([q[:, 3].max() + margin, q[:, 4].max() + HEAD + 6, q[:, 5].max() + margin])
    sh = hi - lo
    S = np.zeros(sh, dtype=bool)
    for b in q:
        a = np.maximum(b[:3] - lo, 0)
        c = np.minimum(b[3:] - lo, sh)
        if (c > a).all():
            S[a[0]:c[0], a[1]:c[1], a[2]:c[2]] = True
    return S, lo


def _footprint(S):
    X, Y, Z = S.shape
    occ = np.zeros((X - FOOT + 1, Y, Z - FOOT + 1), dtype=bool)
    for dx in range(FOOT):
        for dz in range(FOOT):
            occ |= S[dx:X - FOOT + 1 + dx, :, dz:Z - FOOT + 1 + dz]
    return occ


def _standables(S):
    """stand : le joueur tient debout (corps libre, appui dessous ou le sol) ; clear : le corps tient ; land : ou l'on
    retombe en tombant depuis cette hauteur (-1 : nulle part)."""
    occ = _footprint(S)
    Y = occ.shape[1]
    clear = np.ones_like(occ)
    for dy in range(HEAD):
        if dy >= Y:
            break
        sh = np.zeros_like(occ)
        sh[:, :Y - dy, :] = occ[:, dy:, :]
        clear &= ~sh
    sup = np.zeros_like(occ)
    sup[:, 1:, :] = occ[:, :-1, :]
    sup[:, 0, :] = True
    stand = clear & sup
    land = np.full(occ.shape, -1, dtype=np.int32)
    land[:, 0, :] = np.where(stand[:, 0, :], 0, -1)
    for y in range(1, Y):
        land[:, y, :] = np.where(stand[:, y, :], y, np.where(clear[:, y, :], land[:, y - 1, :], -1))
    return stand, clear, land


def _border_starts(stand):
    X, Y, Z = stand.shape
    xs = np.concatenate([np.arange(X), np.arange(X), np.zeros(Z, int), np.full(Z, X - 1)])
    zs = np.concatenate([np.zeros(X, int), np.full(X, Z - 1), np.arange(Z), np.arange(Z)])
    return xs, np.zeros_like(xs), zs


def _walk(stand, clear, land, starts, up, within=None):
    """Les cases atteignables a pied (monte de `up` quarts de bloc au plus, tombe librement) depuis `starts`."""
    X, Y, Z = stand.shape
    seen = np.zeros(stand.shape, dtype=bool)
    fx, fy, fz = (np.asarray(a, dtype=np.int64) for a in starts)
    ok = stand[fx, fy, fz] if within is None else within[fx, fy, fz]
    fx, fy, fz = fx[ok], fy[ok], fz[ok]
    seen[fx, fy, fz] = True
    while fx.size:
        ax, ay, az = [], [], []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = fx + dx, fz + dz
            m = (nx >= 0) & (nx < X) & (nz >= 0) & (nz < Z)
            x, y, z, nx, nz = fx[m], fy[m], fz[m], nx[m], nz[m]
            free = clear[nx, y, nz]
            ly = land[nx[free], y[free], nz[free]]
            k = ly >= 0
            ax.append(nx[free][k]); ay.append(ly[k]); az.append(nz[free][k])
            bx, by, bz, bnx, bnz = x[~free], y[~free], z[~free], nx[~free], nz[~free]
            done = np.zeros(bx.size, dtype=bool)
            for dy in range(1, up + 1):
                yy = np.minimum(by + dy, Y - 1)
                v = ~done & (by + dy < Y) & clear[bx, yy, bz] & stand[bnx, yy, bnz]
                ax.append(bnx[v]); ay.append(yy[v]); az.append(bnz[v])
                done |= v
        nx, ny, nz = np.concatenate(ax), np.concatenate(ay), np.concatenate(az)
        keep = ~seen[nx, ny, nz]
        if within is not None:
            keep &= within[nx, ny, nz]
        nx, ny, nz = nx[keep], ny[keep], nz[keep]
        if nx.size:
            key = np.unique((nx * Y + ny) * Z + nz)
            nz = key % Z
            ny = (key // Z) % Y
            nx = key // (Z * Y)
            seen[nx, ny, nz] = True
        fx, fy, fz = nx, ny, nz
    return seen


def _covered(S, stand, lo, colliders):
    """Les cases debout sous un plafond (une boite moins de 4 blocs au-dessus de la tete), dans l'emprise de l'epave."""
    occ = _footprint(S)
    Y = occ.shape[1]
    above = np.zeros_like(occ)
    for dy in range(HEAD, HEAD + 16):
        if dy >= Y:
            break
        sh = np.zeros_like(occ)
        sh[:, :Y - dy, :] = occ[:, dy:, :]
        above |= sh
    cov = stand & above
    q = np.array(colliders, dtype=np.int64).reshape(-1, 6)
    x0, z0 = q[:, 0].min() - lo[0], q[:, 2].min() - lo[2]
    x1, z1 = q[:, 3].max() - lo[0], q[:, 5].max() - lo[2]
    cov[:max(0, x0)] = False
    cov[:, :, :max(0, z0)] = False
    cov[max(0, x1 - FOOT + 1):] = False
    cov[:, :, max(0, z1 - FOOT + 1):] = False
    return cov


def _components(U, clear):
    """Les espaces (composantes reliees a pied, dans les deux sens) de U, du plus grand au plus petit."""
    out = []
    left = U.copy()
    landU = np.full(U.shape, -1, dtype=np.int32)
    Y = U.shape[1]
    landU[:, 0, :] = np.where(U[:, 0, :], 0, -1)
    for y in range(1, Y):
        landU[:, y, :] = np.where(U[:, y, :], y, np.where(clear[:, y, :], landU[:, y - 1, :], -1))
    while left.any():
        i = np.flatnonzero(left)[0]
        x, y, z = np.unravel_index(i, U.shape)
        r = _walk(left, clear, landU, ([x], [y], [z]), 2, within=left)
        left &= ~r
        out.append(np.nonzero(r))
    out.sort(key=lambda c: -len(c[0]))
    return out


def _best_path(comp, walk, max_run, banned=(), lo=None):
    """Le plus court passage droit (selon x ou z) d'une case atteignable a une case de l'espace : pente <= 1 (une marche
    de 1/4 de bloc par 1/4 de bloc), au moins 2 blocs de long s'il faut monter ou descendre."""
    X, Y, Z = walk.shape
    cx, cy, cz = (np.asarray(a) for a in comp)
    if cx.size > 2500:
        sel = np.linspace(0, cx.size - 1, 2500).astype(int)
        cx, cy, cz = cx[sel], cy[sel], cz[sel]
    Ys = np.arange(Y)
    best = None
    for L in range(3, max_run + 1):
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px, pz = cx + dx * L, cz + dz * L
            m = (px >= 0) & (px < X) & (pz >= 0) & (pz < Z)
            if not m.any():
                continue
            col = walk[px[m], :, pz[m]]                      # (n, Y)
            dy = np.abs(Ys[None, :] - cy[m][:, None])
            ok = col & (dy <= max(0, L - 2))
            if not ok.any():
                continue
            cost = np.where(ok, L + 0.6 * dy, 1e9)
            for bs, be, blo in banned:
                # un passage deja essaye sans succes (meme depart et meme arrivee a un blocs pres) : exclu
                sx, sz = bs[0] + blo[0] - lo[0], bs[2] + blo[2] - lo[2]
                ex, ez = be[0] + blo[0] - lo[0], be[2] + blo[2] - lo[2]
                near = (np.abs(px[m] - sx) <= 4) & (np.abs(pz[m] - sz) <= 4) & (np.abs(cx[m] - ex) <= 4) & (np.abs(cz[m] - ez) <= 4)
                cost[near] = 1e9
            if cost.min() >= 1e9:
                continue
            j = np.unravel_index(int(np.argmin(cost)), cost.shape)
            c = float(cost[j])
            if best is None or c < best[0]:
                k = np.nonzero(m)[0][j[0]]
                best = (c, (int(px[k]), int(j[1]), int(pz[k])), (int(cx[k]), int(cy[k]), int(cz[k])), (-dx, -dz), L)
        if best is not None and best[0] <= L:
            break
    if best is None:
        return None
    _, start, end, d, L = best
    cells = []
    for i in range(L + 1):
        h = int(round(start[1] + (end[1] - start[1]) * i / L))
        cells.append(((start[0] + d[0] * i, start[2] + d[1] * i), h))
    return dict(start=start, end=end, dir=d, cells=cells)


def _near_solid(S, c, h):
    X, Y, Z = S.shape
    return S[max(0, c[0] - 2):c[0] + 5, h:min(Y, h + 9), max(0, c[1] - 2):c[1] + 5].any()


def _reached(walk, path, lo):
    """L'arrivee du passage est-elle atteignable a pied (a une demi-marche pres) ?"""
    (cx, cy, cz), glo = path["end"], path["lo"]
    x, y, z = cx + glo[0] - lo[0], cy + glo[1] - lo[1], cz + glo[2] - lo[2]
    if not (0 <= x < walk.shape[0] and 0 <= z < walk.shape[2]):
        return False
    return bool(walk[x, max(0, y - 2):y + 3, z].any())


def _obb_hits(o, blo, bhi):
    """Une boite orientee (element, centre, axes, demi-tailles) coupe-t-elle la boite alignee [blo, bhi] ? (axes separateurs
    des deux boites : prudent, peut dire oui a tort pres d'une arete)"""
    _, wc, wa, hs = o
    bc, bh = (blo + bhi) / 2, (bhi - blo) / 2
    d = wc - bc
    if np.any(np.abs(d) > np.abs(wa) @ hs + bh):
        return False
    for i in range(3):
        a = wa[:, i]
        if abs(d @ a) > hs[i] + np.abs(a) @ bh:
            return False
    return True


def _straight_walk(S, lo, a, b, drop=0.65):
    """Un joueur (0.6 x 1.8, marche de 0.6, chute libre) lache au-dessus du point a et qui marche tout droit vers b, par pas
    de 0.05 bloc sur la grille des collisions : (chemin parcouru, longueur, hauteur des pieds a l'arret)."""
    X, Y, Z = S.shape

    def cols(x, z):
        return (max(0, int(np.floor((x - 0.3) * 4)) - lo[0]), min(X, int(np.ceil((x + 0.3) * 4)) - lo[0]),
                max(0, int(np.floor((z - 0.3) * 4)) - lo[2]), min(Z, int(np.ceil((z + 0.3) * 4)) - lo[2]))

    def top_below(x, z, y):
        i0, i1, k0, k1 = cols(x, z)
        nz = np.nonzero(S[i0:i1, :max(0, int(np.floor(y * 4 + 1e-6))), k0:k1].any(axis=(0, 2)))[0]
        return (nz.max() + 1) / 4 if nz.size else 0.0

    def body_free(x, z, y):
        i0, i1, k0, k1 = cols(x, z)
        return not S[i0:i1, max(0, int(np.floor(y * 4 + 1e-6))):min(Y, int(np.ceil((y + 1.8) * 4 - 1e-6))), k0:k1].any()

    x, z = a[0], a[2]
    y = top_below(x, z, a[1] + drop)
    L = float(np.hypot(b[0] - a[0], b[2] - a[2]))
    ux, uz = (b[0] - a[0]) / L, (b[2] - a[2]) / L
    done = 0.0
    while done < L:
        nx, nz = x + ux * 0.05, z + uz * 0.05
        ny = top_below(nx, nz, y + 0.6)
        if not body_free(nx, nz, ny):
            break
        x, z, y = nx, nz, ny
        done += 0.05
    return done, L, y
