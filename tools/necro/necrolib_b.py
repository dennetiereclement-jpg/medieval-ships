"""Bibliotheque du GROUPE B (ossements) des decorations necromantiques (1.36.0) : crane geant, crane de dragon,
cage thoracique, main squelettique, monticule d'ossements, colonne vertebrale. Utilisee par
tools/necro/generate_necro_b.py (un seul generateur pour les six decorations).

    import necrolib_b as nb
    m = nb.Model("necro_crane_geant")            # os racine = le nom, atlas du groupe B (4 variantes, meme disposition)
    b = m.bone("crane")                          # os (pivot en blocs)
    m.box(b, "voute", x0, y0, z0, x1, y1, z1, "bone")             # boite alignee, coordonnees en BLOCS
    m.box(b, "orbite", ..., {"all": "bone", "+z": None})           # faces par cle (+x -x +y -y +z -z), None = cachee
    m.rbox(b, "corne", center, size, rot=nb.dir_rot(d), pivot=p)   # boite tournee (angles Blockbench, repere modele)
    nb.crystal(m, pulse, "c0", base, h, w, tilt=(ax, az))           # cristal lumineux (cubes glow*)
    nb.bone_stick(m, b, "femur", p0, p1, d)                         # os long a deux tetes (cubes tournes)
    nb.rock_bed(m, b, seed, cx, cz, rx, rz, n)                      # lit de roches sombres
    m.collide(box); m.light = 9
    m.resolve()                                  # faces cachees retirees, aucune paire coplanaire / parallele < 1/64
    m.export()                                   # bbmodel (models/entity + blockbench), 4 atlas, 4 descripteurs, 4 icones

REPERE : blocs, origine = centre du bloc d'ancrage, y = 0 = dessus du sol, +z = face AVANT (vers le joueur), +x =
droite vue de face. Les boites alignees utilisent des tuiles de materiau de 64 px plaquees a 16 px par bloc, alignees
sur le monde (les boites voisines se raccordent) ; "stretch" etire une image entiere sur la face (face de petit
crane, lueur d'orbite).

OS ANIMES (contrat du rendu Java) : pulse_<n> (ses cubes glow* pulsent : orbites, cristaux), os VIDES fx_<type>_<n>
(soul : orbites, smoke / rise : pres des cristaux). Les cubes glow* sont pleine lumiere ; glow_cut_* = decoupe
pleine lumiere (runes).

DETAILS PAR VARIANTE (variant_details) : os only_<variante>_<nom> que le rendu n'affiche que pour cette variante :
only_necrotique_runes (runes lumineuses decoupees sur les flancs), only_sang_coulures (taches, trainees et gouttes de
sang), only_impie_mousse (plaques et trainees de mousse toxique, bave qui pend), only_spectral_givre (chapeaux et
trainees de givre, stalactites de glace). La geometrie commune reste la meme pour les 4 variantes.

LUMIERE CUITE (bake_light) : chaque face d'os ou de roche proche d'un cristal ou d'une orbite (m.lights) et tournee
vers lui prend une tuile eclairee (bone_l1/l2, rock_l1/l2, bone_moss_l1) peinte dans chaque atlas avec la couleur
magique de la variante (faux eclairage, sans cout au rendu).

CRISTAUX FACETTES (crystal) : fut en losange (cube tourne de 45 deg sur son axe) croise d'un fut carre plus fin
(8 facettes), vraie pointe = cube pose sur un sommet, grande diagonale dans l'axe du cristal.

RESOLUTION (zero defaut) : on reprend Model.resolve() de tools/forge/forgelib_deco.py (faces entierement cachees
retirees, faces paralleles a moins de 1/64 ecartees de 1/32), rendue DETERMINISTE (paires classees par numero de
boite) et sans conflit entre os only_* de variantes differentes (jamais dessines ensemble) ; les boites TOURNEES n'y participent pas : elles ont
toujours une inclinaison sur deux axes (aucune face parallele aux faces alignees) et des sections qui different
d'au moins 1/32 dans un meme groupe.

AUDIT (audit()) : methode de tools/forge/forge_audit.py / tools/doors/door_audit_large.py sur le .bbmodel exporte et
chacun des 4 atlas : paires de faces paralleles qui se recouvrent a moins de 1/64 (deux sens), cubes < 1/64, texels
alpha differents de 0 / 255 (atlas entier) et faces solides sur des texels transparents, trous parasites (vues
orthographiques face, dos, 3/4), boites hors limites, contrat des os (fx_* vides, pulse_* = cubes glow* seulement,
only_<variante>_* connus). Paires coplanaires et trous sont comptes pour CHAQUE variante, avec ses os only_* visibles
et ceux des autres variantes caches.
"""
import base64
import json
import math
import os
import random
import sys
import uuid as _uuid

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "forge"))
sys.path.insert(0, os.path.join(TOOLS, "doors"))
import forgelib_deco as fd  # noqa: E402
import forge_audit as FA  # noqa: E402
import door_audit_large as DA  # noqa: E402
import preview as pv  # noqa: E402

ROOT = os.path.abspath(os.path.join(TOOLS, ".."))
ASSETS = os.path.join(ROOT, "src/main/resources/assets/medievalships")
SCRATCH = "/tmp/claude-0/-home-user-medieval-ships/2a9b6be4-7c0a-5b40-ad8d-40cfe82b9e67/scratchpad"
OUT = os.path.join(SCRATCH, "necro_out")
REF = os.path.join(SCRATCH, "necro_ref/necro.png")
TEX = 512
PPB = 16
MIN_TH = 1.0 / 32
VARIANTS = ("necrotique", "sang", "impie", "spectral")
GROUP = "b"
S = np.diag([-1.0, 1.0, -1.0])
rgb, mix, shade = fd.rgb, fd.mix, fd.shade

# ---------------------------------------------------------------- palettes (relevees sur necro.png)
# bone / rock : zones neutres teintees par variante ; moss : mousse / sang seche / bave toxique / givre ;
# magic : cristaux, orbites, veines (base, clair, sombre, coeur).
PALETTES = {
    "necrotique": dict(
        bone=(rgb("c9b596"), rgb("e4d6b8"), rgb("8a7658")), rock=(rgb("3c3842"), rgb("5c5664"), rgb("1f1c24")),
        moss=(rgb("5f7f26"), rgb("8aa83a"), rgb("34481a")), stain=None,
        magic=(rgb("8a34f0"), rgb("c88cff"), rgb("44108a"), rgb("f2e0ff")), socket=rgb("170c22")),
    "sang": dict(
        bone=(rgb("c2a688"), rgb("dcc4a6"), rgb("82644a")), rock=(rgb("3c3232"), rgb("5c4c4a"), rgb("201818")),
        moss=(rgb("5e1612"), rgb("8a241c"), rgb("320a08")), stain=(rgb("6a1a14"), 0.55),
        magic=(rgb("d81c22"), rgb("ff7864"), rgb("6c060a"), rgb("ffd8c8")), socket=rgb("1e0808")),
    "impie": dict(
        bone=(rgb("c4bc8e"), rgb("ded8aa"), rgb("7e7650")), rock=(rgb("343a32"), rgb("525a4c"), rgb("1a1e18")),
        moss=(rgb("86ae1c"), rgb("b4d83a"), rgb("4a640c")), stain=(rgb("7a8a2a"), 0.35),
        magic=(rgb("2ed04c"), rgb("9cff88"), rgb("0a6a1e"), rgb("e2ffd2")), socket=rgb("0c160a")),
    "spectral": dict(
        bone=(rgb("c4c8c6"), rgb("e2eaec"), rgb("7e8890")), rock=(rgb("323a44"), rgb("505c6a"), rgb("181e26")),
        moss=(rgb("a6d4e2"), rgb("e2f6fc"), rgb("6a98ac")), stain=(rgb("dff4ff"), 0.45),
        magic=(rgb("22c8e2"), rgb("a2f6ff"), rgb("0a5a7c"), rgb("e8ffff")), socket=rgb("08121c")),
}


# ---------------------------------------------------------------- peintres (p = fd.Painter)
def _blobs(p, n, rmin, rmax, col, k, bias_top=0.0):
    for _ in range(n):
        cx, cy = p.rng.uniform(0, p.w), p.rng.uniform(0, p.h) * (1 - bias_top)
        r = p.rng.uniform(rmin, rmax)
        for j in range(int(cy - r - 1), int(cy + r + 2)):
            for i in range(int(cx - r - 1), int(cx + r + 2)):
                ii, jj = i % p.w, j
                if 0 <= jj < p.h and math.hypot(i + 0.5 - cx, (j + 0.5 - cy) * 1.2) < r * (0.75 + 0.35 * p.rng.random()):
                    p.put(ii, jj, mix(p.get(ii, jj), col, k))


def _walk(p, n, length, col, core=None, k=1.0):
    for _ in range(n):
        x, y = p.rng.randrange(p.w), p.rng.randrange(p.h)
        dx = p.rng.choice((-1, 1))
        for s in range(length):
            p.put(x % p.w, y % p.h, mix(p.get(x % p.w, y % p.h), col, k))
            if core and s % 3 == 1:
                p.put(x % p.w, y % p.h, core)
            if p.rng.random() < 0.55:
                y += 1
            else:
                x += dx
            if p.rng.random() < 0.12:
                dx = -dx


def p_bone(pal, extra=None):
    """Os a blocs : cellules 4 x 4 decalees (briques d'os), arete haute eclairee, joints sombres, fissures."""
    b, bl, bd = pal["bone"]

    def paint(p):
        p.cells(b, bl, bd, 8, 6, 10, 0.3, 0.32, True)
        for _ in range(p.w * p.h // 24):     # grain de l'os
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            p.put(i, j, mix(p.get(i, j), bl if p.rng.random() < 0.5 else bd, 0.25))
        _walk(p, 5, 7, bd, k=0.5)
        if pal["stain"]:
            col, k = pal["stain"]
            _blobs(p, 9, 0.8, 2.6, col, k)
            if col[0] > 200:      # givre : points clairs
                for _ in range(40):
                    p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), mix(col, (255, 255, 255), 0.4))
        if extra:
            extra(p)
    return paint


def p_bone_moss(pal):
    m, ml, md = pal["moss"]

    def extra(p):
        _blobs(p, 14, 2.0, 5.5, m, 0.9)
        _walk(p, 6, 12, md, k=0.9)
        for _ in range(60):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            c = p.get(i, j)
            if abs(c[1] - m[1]) < 30 and abs(c[0] - m[0]) < 30:
                p.put(i, j, p.jit(ml if p.rng.random() < 0.5 else md, 6))
    return p_bone(pal, extra)


def p_bone_vein(pal):
    g, gl, gd, gc = pal["magic"]

    def extra(p):
        _walk(p, 4, 18, gd, core=g, k=1.0)
        _walk(p, 3, 10, g, core=gl, k=1.0)
    return p_bone(pal, extra)


def p_bone_dark(pal):
    b, bl, bd = pal["bone"]
    return lambda p: p.cells(shade(b, 0.6), shade(bl, 0.62), shade(bd, 0.52), 8, 6, 6, 0.25, 0.3, True)


def p_rock(pal, extra=None):
    r, rl, rd = pal["rock"]

    def paint(p):
        p.cells(r, rl, rd, 8, 8, 8, 0.35, 0.5, True)
        for _ in range(p.w * p.h // 30):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            p.put(i, j, mix(p.get(i, j), rl if p.rng.random() < 0.5 else rd, 0.5))
        if extra:
            extra(p)
    return paint


def p_rock_moss(pal):
    m, ml, md = pal["moss"]

    def extra(p):
        _blobs(p, 10, 1.5, 4.5, m, 0.85)
        for _ in range(50):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            if abs(p.get(i, j)[1] - m[1]) < 25:
                p.put(i, j, ml if p.rng.random() < 0.5 else md)
    return p_rock(pal, extra)


def p_rock_vein(pal):
    g, gl, gd, gc = pal["magic"]

    def extra(p):
        _walk(p, 5, 14, gd, core=g, k=1.0)
        _walk(p, 3, 8, g, core=gl, k=1.0)
    return p_rock(pal, extra)


def p_socket(pal):
    c = pal["socket"]
    return lambda p: p.rect(0, p.w, 0, p.h, c, 3)


def p_moss(pal):
    m, ml, md = pal["moss"]
    return lambda p: p.cells(m, ml, md, 2, 2, 10, 0.4, 0.4, True)


def p_glow_eye(pal):
    g, gl, gd, gc = pal["magic"]

    def paint(p):
        for j in range(p.h):
            for i in range(p.w):
                d = math.hypot((i + 0.5 - p.w / 2) / (p.w / 2), (j + 0.5 - p.h / 2) / (p.h / 2))
                c = gc if d < 0.3 else gl if d < 0.55 else g if d < 0.85 else gd
                p.put(i, j, p.jit(c, 4))
    return paint


def p_crystal(pal, light=0.0):
    g, gl, gd, gc = pal["magic"]
    base = mix(g, gl, light)

    def paint(p):
        for i in range(p.w):
            band = (i // 4) % 4
            k = (0.0, 0.35, -0.3, 0.15)[band]
            col = mix(base, gl, k) if k > 0 else mix(base, gd, -k)
            for j in range(p.h):
                c = col
                if i % 4 == 0:
                    c = mix(col, gc, 0.45)
                if (i * 7 + j * 3) % 23 == 0:
                    c = gc
                p.put(i, j, p.jit(c, 5))
    return paint


def p_core(pal):
    g, gl, gd, gc = pal["magic"]
    return lambda p: p.cells(mix(gl, gc, 0.5), gc, gl, 2, 2, 6, 0.4, 0.3)


def p_skull_face(pal):
    """Face de petit crane (16 x 16, etiree) : os, deux orbites, nez, rangee de dents."""
    b, bl, bd = pal["bone"]
    s = pal["socket"]

    def paint(p):
        p.cells(b, bl, bd, 4, 4, 6, 0.3, 0.3)
        for (i0, i1) in ((3, 7), (9, 13)):
            p.rect(i0, i1, 5, 9, s, 2)
            p.rect(i0, i1, 4, 5, shade(b, 0.8))
        p.rect(7, 9, 9, 11, s, 2)
        p.rect(3, 13, 12, 13, shade(bd, 0.9))
        for i in range(3, 13):
            p.put(i, 13, bl if i % 2 else s)
            p.put(i, 14, b if i % 2 else shade(bd, 0.8))
        for i in range(16):
            p.put(i, 15, shade(bd, 0.9))
    return paint


def p_lit(base_painter, pal, k):
    """Faux eclairage cuit : la tuile de base baignee par la couleur magique (k = intensite), en nappes douces et
    paillettes de lumiere."""
    g, gl, gd, gc = pal["magic"]

    def paint(p):
        base_painter(p)
        ph = [p.rng.uniform(0, 6.3) for _ in range(4)]
        for j in range(p.h):
            for i in range(p.w):
                t = 0.62 + 0.38 * math.sin(i * 0.19 + ph[0] + math.sin(j * 0.13 + ph[1])) * math.sin(j * 0.17 + ph[2])
                c = mix(p.get(i, j), mix(g, gl, 0.35), k * t)
                p.put(i, j, shade(c, 1.0 + 0.25 * k))
        for _ in range(p.w * p.h // 40):
            i, j = p.rng.randrange(p.w), p.rng.randrange(p.h)
            p.put(i, j, mix(p.get(i, j), gl, 0.5 * k + 0.2))
    return paint


def p_blood(pal):
    """Sang frais (rouge sombre, reflets brillants) : coulures, taches (os only_sang_*)."""
    def paint(p):
        p.cells(rgb("7a0c0c"), rgb("c8282a"), rgb("3a0404"), 2, 2, 8, 0.4, 0.4)
        for _ in range(p.w * p.h // 16):
            p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("e85048"))
    return paint


def p_frost(pal):
    """Givre (blanc bleute, cristaux clairs) : chapeaux de givre, stalactites de glace (os only_spectral_*)."""
    def paint(p):
        p.cells(rgb("cfeaf4"), rgb("ffffff"), rgb("8ab8cc"), 2, 2, 8, 0.45, 0.35)
        for _ in range(p.w * p.h // 12):
            p.put(p.rng.randrange(p.w), p.rng.randrange(p.h), rgb("9ad8f0"))
    return paint


def p_rune(pal):
    """Rune lumineuse (decoupe : fond transparent, traits de la couleur magique) : os only_necrotique_runes."""
    g, gl, gd, gc = pal["magic"]
    glyph = ["................",
             "......####......",
             ".....#.##.#.....",
             "....#..##..#....",
             "...#...##...#...",
             "..#....##....#..",
             "..#.########.#..",
             "..#....##....#..",
             "...#..####..#...",
             "....#.#..#.#....",
             ".....##..##.....",
             "......#..#......",
             ".....#....#.....",
             "....#......#....",
             "...##......##...",
             "................"]

    def paint(p):
        for j in range(p.h):
            for i in range(p.w):
                p.a[p.v0 + j, p.u0 + i] = (0, 0, 0, 0)
        for j, row in enumerate(glyph):
            for i, ch in enumerate(row):
                if ch == "#":
                    p.put(i, j, gc if (i + j) % 3 == 0 else gl)
    return paint


def materials(pal):
    """Liste ORDONNEE (nom, largeur, hauteur, peintre, mode) : meme disposition pour les 4 variantes."""
    return [
        ("bone", 64, 64, p_bone(pal), "tile"),
        ("bone_moss", 64, 64, p_bone_moss(pal), "tile"),
        ("bone_vein", 64, 64, p_bone_vein(pal), "tile"),
        ("rock", 64, 64, p_rock(pal), "tile"),
        ("rock_moss", 64, 64, p_rock_moss(pal), "tile"),
        ("rock_vein", 64, 64, p_rock_vein(pal), "tile"),
        ("bone_dark", 64, 64, p_bone_dark(pal), "tile"),
        ("moss", 64, 64, p_moss(pal), "tile"),
        ("glow_crystal", 32, 32, p_crystal(pal, 0.0), "tile"),
        ("glow_crystal_l", 32, 32, p_crystal(pal, 0.45), "tile"),
        ("glow_core", 32, 32, p_core(pal), "tile"),
        ("socket", 32, 32, p_socket(pal), "tile"),
        ("glow_eye", 16, 16, p_glow_eye(pal), "stretch"),
        ("skull_face", 16, 16, p_skull_face(pal), "stretch"),
        ("bone_l1", 64, 64, p_lit(p_bone(pal), pal, 0.24), "tile"),
        ("bone_l2", 64, 64, p_lit(p_bone(pal), pal, 0.46), "tile"),
        ("rock_l1", 64, 64, p_lit(p_rock(pal), pal, 0.3), "tile"),
        ("rock_l2", 64, 64, p_lit(p_rock(pal), pal, 0.55), "tile"),
        ("bone_moss_l1", 64, 64, p_lit(p_bone_moss(pal), pal, 0.24), "tile"),
        ("blood", 32, 32, p_blood(pal), "tile"),
        ("frost", 32, 32, p_frost(pal), "tile"),
        ("rune", 16, 16, p_rune(pal), "stretch"),
    ]


MODES = {name: mode for name, w, h, pt, mode in materials(PALETTES["necrotique"])}


class Atlas:
    def __init__(self, variant):
        pal = PALETTES[variant]
        self.size = TEX
        self.arr = np.zeros((TEX, TEX, 4), np.uint8)
        self.regions = {}
        x = y = row = 0
        for i, (name, w, h, painter, mode) in enumerate(materials(pal)):
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            self.arr[y:y + h, x:x + w, 3] = 255
            painter(fd.Painter(self.arr, x, y, w, h, 101 + i * 37 + (900 if name.endswith(("_l1", "_l2")) else 0)))
            x += w
            row = max(row, h)
        self.used_h = y + row

    def png(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(self.arr, "RGBA").save(path)
        with open(path, "rb") as f:
            return f.read()


# ---------------------------------------------------------------- rotations (angles Blockbench du .bbmodel)
def rot_zyx(rot):
    return pv.rot_zyx(rot)


def xf(p, pivot, rot):
    """Point p (repere modele, blocs) apres la rotation `rot` (angles bbmodel) autour de pivot."""
    p, o = np.array(p, float), np.array(pivot, float)
    if rot is None:
        return p
    return o + S @ rot_zyx(rot) @ S @ (p - o)


def _safe(c):
    for k in (0.0, 90.0, 180.0, -90.0, -180.0):
        if abs(c - k) < 2.5:
            return c + (3.0 if c >= k else -3.0)
    return c


def dir_rot(d, roll=6.0):
    """Angles bbmodel qui couchent l'axe x local d'une boite selon la direction d (repere modele) ; roll autour de
    cet axe (jamais nul : aucune face ne reste parallele aux faces alignees)."""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    b = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
    c = math.degrees(math.atan2(d[1], -d[0]))
    if abs(roll) < 2.5:
        roll = 6.0
    return (roll, b, _safe(c))


def euler_of(R):
    """Angles bbmodel (a, b, c) tels que R = Rz(c) Ry(b) Rx(a) (repere bbmodel)."""
    b = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    if abs(math.cos(b)) > 1e-6:
        a = math.atan2(R[2, 1], R[2, 2])
        c = math.atan2(R[1, 0], R[0, 0])
    else:
        a, c = math.atan2(-R[1, 2], R[1, 1]), 0.0
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def RX(d):
    return rot_zyx((d, 0, 0))


def RY(d):
    return rot_zyx((0, d, 0))


def RZ(d):
    return rot_zyx((0, 0, d))


def compose(rot_bb, R_local_extra):
    """Angles bbmodel de : rotation `rot_bb` appliquee APRES une rotation locale (repere modele) R_local_extra."""
    return euler_of(rot_zyx(rot_bb) @ (S @ R_local_extra @ S))


def tilt_rot(ax, az, ay=0.0):
    """Inclinaison d'un objet vertical : ax autour de x (vers +z si > 0), az autour de z (vers -x si > 0) en degres
    (repere modele), torsion ay autour de y ; au moins 3 degres sur x et z."""
    ax = ax if abs(ax) >= 3 else (3.0 if ax >= 0 else -3.0)
    az = az if abs(az) >= 3 else (3.0 if az >= 0 else -3.0)
    return (-ax, ay, -az)


# ---------------------------------------------------------------- modele
class Box(fd.Box):
    def __init__(self, bone, name, lo, hi, faces, rot=None, pivot=None):
        super().__init__(bone, name, lo, hi, faces)
        self.rot = None if rot is None else tuple(float(v) for v in rot)
        self.pivot = None if pivot is None else np.array(pivot, float)
        if self.rot is not None:
            self.cover = False


class Model(fd.Model):
    def __init__(self, name):
        self.name = name
        self.atlases = {v: Atlas(v) for v in VARIANTS}
        self.atlas = self.atlases["necrotique"]
        self.root = fd.Bone(name)
        self.boxes = []
        self._uid = 0
        self.colliders = []
        self.light = 0
        self.bounds = ((-4, 0, -3), (4, 5, 3))
        self.icon_view = None
        self._n = {}
        self.lights = []          # (point, rayon) : faux eclairage cuit (bake_light)

    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        return fd.Bone(name, pivot, parent or self.root)

    def uniq(self, prefix):
        k = self._n.get(prefix, 0)
        self._n[prefix] = k + 1
        return "%s_%d" % (prefix, k)

    def _faces(self, mat):
        if isinstance(mat, str):
            mat = {"all": mat}
        faces = {}
        for k in fd.KEYS:
            mm = mat.get(k, mat.get("all"))
            faces[k] = None if mm is None else (mm, MODES[mm])
        return faces

    def box(self, bone, name, x0, y0, z0, x1, y1, z1, mat, rot=None, pivot=None):
        lo = (min(x0, x1), min(y0, y1), min(z0, z1))
        hi = (max(x0, x1), max(y0, y1), max(z0, z1))
        if min(hi[k] - lo[k] for k in range(3)) < MIN_TH - 1e-9:
            raise ValueError("%s trop fin: %s %s" % (name, lo, hi))
        if rot is not None and pivot is None:
            pivot = tuple((lo[k] + hi[k]) / 2 for k in range(3))
        b = Box(bone, name, lo, hi, self._faces(mat), rot, pivot)
        b.serial = self._serial = getattr(self, "_serial", 0) + 1
        bb_ = bone
        b.variant = None
        while bb_ is not None:
            if bb_.name.startswith("only_"):
                b.cover = False      # visible pour une seule variante : ne cache jamais rien
                b.variant = bb_.name.split("_")[1]
            bb_ = bb_.parent
        bone.boxes.append(b)
        self.boxes.append(b)
        return b

    def cbox(self, bone, name, c, s, mat, rot=None, pivot=None):
        return self.box(bone, name, c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2,
                        c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2, mat, rot=rot, pivot=pivot)

    def rbox(self, bone, name, c, s, mat, rot, pivot=None):
        return self.cbox(bone, name, c, s, mat, rot=rot, pivot=pivot if pivot is not None else c)

    def collide(self, box):
        x0, y0, z0, x1, y1, z1 = box
        self.colliders.append((min(x0, x1), max(0.0, min(y0, y1)), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    # ------------------------------------------------------------ resolution : seules les boites alignees
    def face_list(self, boxes=None, drawn_only=True):
        bs = [b for b in (self.boxes if boxes is None else boxes) if b.rot is None]
        return fd.Model.face_list(self, bs, drawn_only)

    def _cull(self):
        n = 0
        cov = [b for b in self.boxes if b.cover]
        e = 1e-7
        for b in self.boxes:
            b.culled = set()
            if b.rot is not None:
                continue
            for key in fd.KEYS:
                if b.faces[key] is None:
                    continue
                k, s = fd._axis(key)
                p = b.hi[k] if s > 0 else b.lo[k]
                lo, hi = b.lo.copy(), b.hi.copy()
                lo[k] = hi[k] = p
                for c in cov:
                    if c is b:
                        continue
                    if all(c.lo[j] - e <= lo[j] and hi[j] <= c.hi[j] + e for j in range(3)):
                        b.culled.add(key)
                        n += 1
                        break
        return n

    @staticmethod
    def _apart(a, b):
        """Deux boites de variantes differentes ne sont jamais dessinees ensemble."""
        va, vb = getattr(a, "variant", None), getattr(b, "variant", None)
        return va is not None and vb is not None and va != vb

    @staticmethod
    def _conflicts(fs_a, fs_b, same=False):
        """Comme forgelib_deco, mais deterministe : les paires sont dedoublonnees par numero de boite (et non par
        id() memoire), et deux boites de variantes differentes ne sont jamais en conflit."""
        buckets = {}
        for f in fs_b:
            buckets.setdefault((f[0], int(math.floor(f[2] * 64))), []).append(f)
        out = []
        for fa in fs_a:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is fa[7]:
                        continue
                    if same and (fb[7].serial, fb[8]) <= (fa[7].serial, fa[8]):
                        continue
                    if fb[7] is not None and Model._apart(fa[7], fb[7]):
                        continue
                    if abs(fa[2] - fb[2]) >= fd.MIN_GAP - 1e-7:
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        out.append((fa, fb))
        return out

    @staticmethod
    def _count(fs, buckets, exclude):
        n = 0
        for fa in fs:
            for d in (-1, 0, 1):
                for fb in buckets.get((fa[0], int(math.floor(fa[2] * 64)) + d), ()):
                    if fb[7] is exclude or abs(fa[2] - fb[2]) >= fd.MIN_GAP - 1e-7:
                        continue
                    if fb[7] is not None and Model._apart(fa[7], fb[7]):
                        continue
                    if min(fa[4], fb[4]) - max(fa[3], fb[3]) > 1e-6 and min(fa[6], fb[6]) - max(fa[5], fb[5]) > 1e-6:
                        n += 1
        return n

    def resolve(self, passes=60, verbose=False):
        return fd.Model.resolve(self, fixed=(), passes=passes, verbose=verbose)

    # ------------------------------------------------------------ export
    def to_bbmodel(self, variant="necrotique"):
        png_rel = "textures/entity/necro_%s_%s.png" % (GROUP, variant)
        with open(os.path.join(ASSETS, png_rel), "rb") as f:
            png = f.read()
        elements = []
        self._uid = 0

        def bb(p):
            return [round(-p[0] * 16, 4), round(p[1] * 16, 4), round(-p[2] * 16, 4)]

        def group(bone):
            children = []
            for b in bone.boxes:
                frm = [round(-b.hi[0] * 16, 4), round(b.lo[1] * 16, 4), round(-b.hi[2] * 16, 4)]
                to = [round(-b.lo[0] * 16, 4), round(b.hi[1] * 16, 4), round(-b.lo[2] * 16, 4)]
                faces = {}
                for key in fd.KEYS:
                    if b.faces[key] is None or key in b.culled:
                        faces[fd.FACE_BB[key]] = {"uv": [0, 0, 0, 0], "texture": None}
                    else:
                        faces[fd.FACE_BB[key]] = {"uv": self.face_uv(b, key), "texture": 0}
                u = self._uuid()
                c = (b.lo + b.hi) / 2 if b.rot is None else b.pivot
                el = {"name": b.name, "box_uv": False, "rescale": False, "locked": False, "render_order": "default",
                      "allow_mirror_modeling": True, "from": frm, "to": to, "autouv": 0, "color": 0,
                      "origin": bb(c), "faces": faces, "type": "cube", "uuid": u}
                if b.rot is not None:
                    el["rotation"] = [round(v, 3) for v in b.rot]
                elements.append(el)
                children.append(u)
            for ch in bone.children:
                children.append(group(ch))
            return {"name": bone.name, "origin": bb(bone.pivot), "color": 0, "uuid": self._uuid(), "export": True,
                    "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
                    "children": children}

        outliner = [group(self.root)]
        tname = "necro_%s_%s.png" % (GROUP, variant)
        texture = {"path": "", "name": tname, "folder": "entity", "namespace": "medievalships", "id": "0",
                   "group": "", "width": TEX, "height": TEX, "uv_width": TEX, "uv_height": TEX, "particle": False,
                   "use_as_default": True, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
                   "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
                   "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": self._uuid(),
                   "relative_path": "../src/main/resources/assets/medievalships/" + png_rel,
                   "source": "data:image/png;base64," + base64.b64encode(png).decode()}
        return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": self.name,
                "model_identifier": self.name, "visible_box": [10, 8, 0], "variable_placeholders": "",
                "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
                "resolution": {"width": TEX, "height": TEX}, "elements": elements, "outliner": outliner,
                "textures": [texture], "animations": []}

    def export(self, write=True):
        """Ecrit les 4 atlas du groupe, le .bbmodel (assets + blockbench), 4 descripteurs et 4 icones."""
        for v, a in self.atlases.items():
            a.png(os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v)))
        model = self.to_bbmodel()
        ext = model_extent(model)
        if write:
            for p in (os.path.join(ASSETS, "models/entity/%s.bbmodel" % self.name),
                      os.path.join(ROOT, "blockbench/%s.bbmodel" % self.name)):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    if "resources" in p:
                        json.dump(model, f, separators=(",", ":"))
                    else:
                        json.dump(model, f, indent=1)
            for v in VARIANTS:
                data = {"model": "models/entity/%s.bbmodel" % self.name,
                        "texture": "textures/entity/necro_%s_%s.png" % (GROUP, v),
                        "decor": None,
                        "extent": [round(float(x), 3) for x in ext],
                        "colliders": [[round(float(x), 3) for x in c] for c in self.colliders],
                        "light": int(max(0, min(15, self.light))),
                        "variant": v, "group": GROUP}
                path = os.path.join(ASSETS, "necro/%s_%s.json" % (self.name, v))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    json.dump(data, f, indent=1)
                make_icon(model, self.atlases[v].arr, os.path.join(ASSETS, "textures/item/%s_%s.png" % (self.name, v)),
                          self.icon_view, hide=variant_hide(model, v))
        print("%s: %d cubes, extent %s, %d colliders, light %d" % (self.name, len(model["elements"]),
                                                                   ["%.2f" % x for x in ext], len(self.colliders), self.light))
        return model


def model_extent(model, pad=0.05):
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    return (lo[0] - pad, max(0.0, lo[1]), lo[2] - pad, hi[0] + pad, hi[1] + pad, hi[2] + pad)


# ---------------------------------------------------------------- faces en repere modele (boites alignees ou tournees)
def box_frame(b):
    """(centre, R) : R = matrice (repere modele) qui oriente les axes locaux de la boite."""
    c = (b.lo + b.hi) / 2
    if b.rot is None:
        return c, np.eye(3)
    R = S @ rot_zyx(b.rot) @ S
    return b.pivot + R @ (c - b.pivot), R


def box_faces_world(b):
    """[(cle, centre, normale, (taille1, taille2))] pour les 6 faces de la boite, en repere modele."""
    c, R = box_frame(b)
    sz = b.hi - b.lo
    out = []
    for key in fd.KEYS:
        k, sg = fd._axis(key)
        n = R[:, k] * sg
        o = [j for j in range(3) if j != k]
        out.append((key, c + n * sz[k] / 2, n, (sz[o[0]], sz[o[1]])))
    return out


def box_aabb(b):
    c, R = box_frame(b)
    e = np.abs(R) @ ((b.hi - b.lo) / 2)
    return c - e, c + e


LIT = {"bone": "bone", "bone_vein": "bone", "bone_dark": "bone", "bone_moss": "bone_moss", "rock": "rock",
       "rock_moss": "rock", "rock_vein": "rock"}


def bake_light(m):
    """Faux eclairage cuit : chaque face d'os ou de roche proche d'un cristal / d'une orbite (m.lights) et tournee vers
    lui prend la tuile eclairee (bone_l1/l2, rock_l1/l2, bone_moss_l1) de la couleur magique de la variante."""
    n = 0
    for b in m.boxes:
        if b.name.startswith("glow"):
            continue
        for key, c, nrm, (s1, s2) in box_faces_world(b):
            f = b.faces[key]
            if f is None or f[0] not in LIT or max(s1, s2) > 1.6:     # grandes dalles : pas de nappe uniforme
                continue
            best = 0.0
            for p, R in m.lights:
                v = np.array(p, float) - c
                d = float(np.linalg.norm(v))
                if d >= R:
                    continue
                facing = float(np.dot(nrm, v / max(d, 1e-6)))
                best = max(best, (1 - d / R) * max(0.0, min(1.0, 0.45 + 0.75 * facing)))
            if best > 0.16:
                fam = LIT[f[0]]
                lvl = 2 if best > 0.42 and max(s1, s2) <= 0.9 else 1
                mat = "bone_moss_l1" if fam == "bone_moss" else "%s_l%d" % (fam, lvl)
                b.faces[key] = (mat, MODES[mat])
                n += 1
    return n


# ---------------------------------------------------------------- details propres a chaque variante (os only_*)
VARIANT_BONES = {"necrotique": "only_necrotique_runes", "sang": "only_sang_coulures", "impie": "only_impie_mousse",
                 "spectral": "only_spectral_givre"}


def _clear(m, lo, hi, skip=()):
    """Aucune boite (sauf skip) ne touche la boite (lo, hi) ?"""
    for b in m.boxes:
        if b in skip:
            continue
        a0, a1 = box_aabb(b)
        if np.all(a0 < hi) and np.all(a1 > lo):
            return False
    return True


def _rot_conflict(m, d):
    """La boite tournee d a-t-elle une face parallele a moins de 1/64 (et qui la recouvre) d'une boite de meme rotation
    et meme pivot ? (les autres rotations ne donnent jamais de faces paralleles)"""
    for b in m.boxes:
        if b is d or b.rot != d.rot or b.pivot is None or d.pivot is None or np.linalg.norm(b.pivot - d.pivot) > 1e-9:
            continue
        if Model._apart(b, d):
            continue
        for k in range(3):
            o = [j for j in range(3) if j != k]
            if not all(min(b.hi[j], d.hi[j]) - max(b.lo[j], d.lo[j]) > 1e-4 for j in o):
                continue
            for pa, ka in ((d.lo[k], "-"), (d.hi[k], "+")):
                if d.faces[ka + "xyz"[k]] is None:
                    continue
                for pb in (b.lo[k], b.hi[k]):
                    if abs(pa - pb) < 1.0 / 64 + 1e-4:
                        return True
    return False


def _drop(m, d):
    m.boxes.remove(d)
    d.bone.boxes.remove(d)


def _rbox_ok(m, *args, **kw):
    d = m.box(*args, **kw)
    if d.rot is not None and _rot_conflict(m, d):
        _drop(m, d)
        return None
    return d


def variant_details(m, seed, caps=8, drips=5, runes=4, streaks=6, exclude=(), drip_rotated=True):
    """Ajoute les os only_<variante>_* : impie = plaques de mousse toxique sur les dessus + bave qui pend ; spectral =
    chapeaux de givre + stalactites de glace ; sang = taches et coulures de sang ; necrotique = runes lumineuses
    (decoupe glow_cut_*) sur les flancs verticaux. Les supports sont choisis parmi les os / roches visibles."""
    rng = random.Random(seed)
    bones = {v: m.bone(nm) for v, nm in VARIANT_BONES.items()}
    litnames = set(LIT) | {"bone_l1", "bone_l2", "rock_l1", "rock_l2", "bone_moss_l1"}
    base = []
    for b in list(m.boxes):
        bn, only = b.bone, False
        while bn is not None:
            only = only or bn.name.startswith(("only_", "pulse_"))
            bn = bn.parent
        mats = {f[0] for f in b.faces.values() if f}
        if not only and not b.name.startswith("glow") and not any(e in b.name for e in exclude) and mats & litnames:
            base.append(b)
    ups, downs, sides, flanks = [], [], [], []
    for b in base:
        for key, c, nrm, (s1, s2) in box_faces_world(b):
            if b.faces[key] is None or key in b.culled:
                continue
            if nrm[1] > 0.8 and s1 > 0.2 and s2 > 0.2 and c[1] > 0.15:
                ups.append((b, key, c, nrm, s1, s2))
            elif nrm[1] < -0.8 and c[1] > 0.55 and s1 > 0.14 and s2 > 0.14 and (drip_rotated or b.rot is None):
                downs.append((b, key, c, nrm, s1, s2))
            elif abs(nrm[1]) < 0.1 and b.rot is None and s1 > 0.36 and s2 > 0.36 and c[1] > 0.3:
                sides.append((b, key, c, nrm, s1, s2))
            elif abs(nrm[1]) < 0.35 and c[1] > 0.4 and max(s1, s2) > 0.3:
                flanks.append((b, key, c, nrm, s1, s2))
    ups.sort(key=lambda u: -(u[2][1] * 0.6 + min(1.5, u[4] * u[5]) + rng.uniform(0, 0.8)))
    rng.shuffle(downs)
    rng.shuffle(sides)
    # chapeaux (mousse / givre / taches de sang) : dans le repere de la boite support, en retrait des aretes
    nc = 0
    for b, key, c, nrm, s1, s2 in ups:
        if nc >= caps:
            break
        k, sg = fd._axis(key)
        o = [j for j in range(3) if j != k]
        lo, hi = b.lo.copy(), b.hi.copy()
        for j in o:
            span = hi[j] - lo[j]
            w = min(span - 0.1, 1.3, max(0.18, span * rng.uniform(0.55, 0.9)))
            a = lo[j] + 0.05 + rng.uniform(0, span - 0.1 - w)
            lo[j], hi[j] = a, a + w
        top = b.hi[k] if sg > 0 else b.lo[k]
        for v, mat, th in (("impie", "moss", 0.06), ("spectral", "frost", 0.07), ("sang", "blood", 0.035)):
            l2, h2 = lo.copy(), hi.copy()
            if sg > 0:
                l2[k], h2[k] = top - 0.02, top + th
            else:
                l2[k], h2[k] = top - th, top + 0.02
            faces = {"all": mat, ("-" if sg > 0 else "+") + "xyz"[k]: None}
            _rbox_ok(m, bones[v], m.uniq("%s_chapeau" % v), l2[0], l2[1], l2[2], h2[0], h2[1], h2[2], faces,
                     rot=b.rot, pivot=b.pivot)
        nc += 1
    # trainees sur les flancs (sang qui coule, mousse qui pend, givre) : plaques fines partant de l'arete haute
    ns = 0
    cand = [x for x in sides] + [x for x in flanks if x not in sides]
    rng.shuffle(cand)
    for b, key, c, nrm, s1, s2 in cand:
        if ns >= streaks:
            break
        k, sg = fd._axis(key)
        _, R = box_frame(b)
        o = [j for j in range(3) if j != k]
        jup = max(o, key=lambda j: abs(R[1, j]))
        jh = [j for j in o if j != jup][0]
        up_sign = 1 if R[1, jup] > 0 else -1
        span_h = b.hi[jh] - b.lo[jh]
        span_v = b.hi[jup] - b.lo[jup]
        if span_h < 0.2 or span_v < 0.3:
            continue
        face = b.hi[k] if sg > 0 else b.lo[k]
        for v, mat, wk in (("sang", "blood", 0.09), ("impie", "moss", 0.12), ("spectral", "frost", 0.11)):
            w = min(span_h - 0.08, wk + rng.uniform(0, 0.05))
            ch = b.lo[jh] + 0.04 + w / 2 + rng.uniform(0, span_h - 0.08 - w)
            L = min(span_v - 0.04, rng.uniform(0.3, 0.7))
            lo, hi = b.lo.copy(), b.hi.copy()
            lo[jh], hi[jh] = ch - w / 2, ch + w / 2
            if up_sign > 0:
                lo[jup], hi[jup] = b.hi[jup] - L, b.hi[jup] + 0.02
            else:
                lo[jup], hi[jup] = b.lo[jup] - 0.02, b.lo[jup] + L
            lo[k], hi[k] = (face - 0.02, face + 0.032) if sg > 0 else (face - 0.032, face + 0.02)
            faces = {"all": mat, ("-" if sg > 0 else "+") + "xyz"[k]: None}
            _rbox_ok(m, bones[v], m.uniq("%s_trainee" % v), lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], faces,
                     rot=b.rot, pivot=b.pivot)
        ns += 1
    # coulures / bave / stalactites sous les faces tournees vers le bas, s'il y a du vide dessous
    nd = 0
    for b, key, c, nrm, s1, s2 in downs:
        if nd >= drips:
            break
        L = rng.uniform(0.22, 0.42)
        x, y, z = c + np.array([rng.uniform(-0.05, 0.05), 0, rng.uniform(-0.05, 0.05)])
        lo, hi = np.array([x - 0.2, y - L - 0.25, z - 0.2]), np.array([x + 0.2, y - 0.04, z + 0.2])
        if y - L < 0.3 or not _clear(m, lo, hi, skip=(b,)):
            continue
        q = 1.0 / 16
        m.box(bones["sang"], m.uniq("sang_coulure"), x - q * 0.6, y - L, z - q * 0.6, x + q * 0.6, y + 0.06, z + q * 0.6, "blood")
        m.box(bones["sang"], m.uniq("sang_goutte"), x - q * 1.1, y - L - 0.09, z - q * 1.1, x + q * 1.1, y - L + 0.03, z + q * 1.1, "blood")
        m.box(bones["impie"], m.uniq("impie_bave"), x - q * 0.9, y - L * 0.8, z - q * 0.9, x + q * 0.9, y + 0.06, z + q * 0.9, "moss")
        m.box(bones["impie"], m.uniq("impie_bave_g"), x - q * 1.4, y - L * 0.8 - 0.1, z - q * 1.4, x + q * 1.4, y - L * 0.8 + 0.03, z + q * 1.4, "moss")
        m.box(bones["spectral"], m.uniq("spectral_glacon"), x - q * 1.6, y - L * 0.55, z - q * 1.6, x + q * 1.6, y + 0.06, z + q * 1.6, "frost")
        m.box(bones["spectral"], m.uniq("spectral_glacon_p"), x - q * 0.7, y - L, z - q * 0.7, x + q * 0.7, y - L * 0.5, z + q * 0.7, "frost")
        nd += 1
    # runes lumineuses (necrotique) : plaques decoupees a 1/32 devant les flancs verticaux
    nr = 0
    for b, key, c, nrm, s1, s2 in sides:
        if nr >= runes:
            break
        k, sg = fd._axis(key)
        sz = min(0.42, s1 - 0.12, s2 - 0.12)
        lo, hi = c - sz / 2, c + sz / 2
        face = b.hi[k] if sg > 0 else b.lo[k]
        lo[k], hi[k] = (face, face + 0.035) if sg > 0 else (face - 0.035, face)
        if not _clear(m, lo + nrm * 0.04 - 0.02 * (1 - np.abs(nrm)), hi + nrm * 0.04 + 0.02 * (1 - np.abs(nrm)), skip=(b,)):
            continue
        faces = {kk: None for kk in fd.KEYS}
        faces[key] = "rune"
        m.box(bones["necrotique"], m.uniq("glow_cut_rune"), lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], faces)
        nr += 1
    return nc, nd, nr


def variant_hide(model, v):
    """Noms des os only_* qui ne sont PAS de la variante v (a masquer pour la rendre)."""
    return [g["name"] for g in FA.bone_names(model) if g["name"].startswith("only_") and not g["name"].startswith("only_%s_" % v)]


# ---------------------------------------------------------------- briques de modelisation
def crystal(m, bone, name, base, h, w, tilt=(0.0, 0.0), twist=0.0, mats=("glow_crystal", "glow_crystal_l", "glow_core"),
            sink=0.0):
    """Cristal facette : fut en losange (cube tourne de 45 deg sur son axe) croise d'un fut carre plus fin (section a
    8 facettes), vraie pointe = cube pose sur un sommet (diagonale dans l'axe) ; incline (ax, az) autour de sa base.
    Le pied s'enfonce de 0.06 sous `base`. Renvoie la position (repere modele) de la pointe."""
    x, y, z = base
    rot = tilt_rot(tilt[0], tilt[1], twist)
    r45 = compose(rot, RY(45.0))
    low = min(xf((x + sx * w / 2, y - 0.06, z + sz * w / 2), (x, y, z), r)[1] for sx in (-1, 1) for sz in (-1, 1)
              for r in (rot, r45))
    if low < 0.01:
        y += 0.01 - low
    piv = (x, y, z)
    s_tip = w * 0.86
    hs = max(h * 0.35, h - 0.75 * w)
    m.box(bone, "glow_%s_fut" % name, x - w / 2, y - 0.06, z - w / 2, x + w / 2, y + hs, z + w / 2,
          {"all": mats[0], "-y": None}, rot=r45, pivot=piv)
    w2 = w * 0.8
    m.box(bone, "glow_%s_facette" % name, x - w2 / 2, y - 0.06, z - w2 / 2, x + w2 / 2, y + hs - 0.07, z + w2 / 2,
          {"all": mats[1], "-y": None}, rot=rot, pivot=piv)
    # pointe : cube dont la grande diagonale suit l'axe du cristal (Rz(35.26) Rx(-45) amene (1,1,1) sur y)
    rtip = compose(rot, RZ(35.2644) @ RX(-45.0))
    yc = y + hs - sink * s_tip          # sink > 0 : la pointe s'enfonce davantage dans le fut
    c = (x, yc, z)
    m.box(bone, "glow_%s_pointe" % name, x - s_tip / 2, yc - s_tip / 2, z - s_tip / 2, x + s_tip / 2,
          yc + s_tip / 2, z + s_tip / 2, mats[2], rot=rtip, pivot=c)
    tip = xf((x, yc + s_tip * 0.866, z), piv, rot)
    m.lights.append((xf((x, y + h * 0.45, z), piv, rot), 0.9 + 0.8 * h))
    return tip


def cluster(m, bone, prefix, cx, y, cz, specs, sink=0.0):
    """Amas de cristaux : specs = [(dx, dz, h, w, ax, az), ...] relatifs a (cx, cz). Chaque cristal penche vers
    l'exterieur de l'amas (ax du signe de dz, az du signe oppose a dx) : les interstices s'ouvrent vers le haut ;
    deux pieds voisins se recouvrent (>= 0.06) ou s'ecartent (>= 0.16), sinon avertissement."""
    tips = []
    for k, (dx, dz, h, w, ax, az) in enumerate(specs):
        if abs(dz) > 1e-6:
            ax = abs(ax) * (1 if dz > 0 else -1)
        if abs(dx) > 1e-6:
            az = -abs(az) * (1 if dx > 0 else -1)
        tips.append(crystal(m, bone, "%s%d" % (prefix, k), (cx + dx, y, cz + dz), h, w, (ax, az), twist=17 * k + 5,
                            sink=sink))
    for i in range(len(specs)):
        for j in range(i + 1, len(specs)):
            a, b = specs[i], specs[j]
            gap = max(abs(a[0] - b[0]), abs(a[1] - b[1])) - (a[3] + b[3]) / 2
            if -0.06 < gap < 0.16:
                print("   avertissement amas %s: pieds %d/%d ecart %.3f" % (prefix, i, j, gap))
    return tips


def bone_stick(m, bone, name, p0, p1, d=0.16, mat="bone", roll=8.0, knob=1.0):
    """Os long (femur) de p0 a p1 : fut de section d, deux tetes doubles a chaque bout (cubes tournes)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    c = (p0 + p1) / 2
    L = float(np.linalg.norm(p1 - p0))
    rot = dir_rot(p1 - p0, roll)
    m.box(m_bone(bone), name + "_fut", c[0] - L / 2 + 0.08, c[1] - d / 2, c[2] - d / 2, c[0] + L / 2 - 0.08,
          c[1] + d / 2, c[2] + d / 2, mat, rot=rot, pivot=c)
    k = knob
    for s in (-1, 1):
        e = c[0] + s * L / 2
        # deux tetes : sections et longueurs differentes (aucune face parallele a moins de 1/32)
        for j, (zc, ln, hy, wz) in enumerate(((0.07 * k, 0.26 * k, 0.12 * k, 0.17 * k), (-0.07 * k, 0.21 * k, 0.15 * k, 0.15 * k))):
            x0, x1 = (e - ln, e + 0.02) if s > 0 else (e - 0.02, e + ln)
            if j == 1:
                x0, x1 = (x0 + 0.04, x1 + 0.04) if s > 0 else (x0 - 0.04, x1 - 0.04)
            m.box(bone, "%s_tete%d%d" % (name, (s + 1) // 2, j), x0, c[1] - hy, c[2] + zc - wz / 2, x1, c[1] + hy,
                  c[2] + zc + wz / 2, mat, rot=rot, pivot=c)
    return c


def m_bone(b):
    return b


def rock_bed(m, bone, seed, cx, cz, rx, rz, n=26, hmin=0.12, hmax=0.42, smin=0.32, smax=0.7, slab=True,
             mats=("rock", "rock", "rock_moss", "rock_vein"), avoid=(), slab_h=0.1):
    """Lit de roches sombres : une dalle basse (ellipse en 3 bandes) et n blocs aleatoires (grille de 1/16) sur
    l'ellipse (cx, cz, rx, rz) ; `avoid` = boites (x0, z0, x1, z1) ou ne pas poser de bloc."""
    rng = random.Random(seed)
    q = 1.0 / 16

    def g(v):
        return round(v / q) * q
    if slab:
        # dalle basse en croix (empreinte ~ ellipse), hauteurs differentes (aucun dessus coplanaire)
        for k, (fx, fz) in enumerate(((1.0, 0.62), (0.78, 0.88), (0.46, 1.0))):
            m.box(bone, m.uniq("dalle"), g(cx - rx * fx), 0.0, g(cz - rz * fz), g(cx + rx * fx), slab_h + 0.03 * k,
                  g(cz + rz * fz), {"all": "rock", "-y": None})
    placed = 0
    tries = 0
    while placed < n and tries < n * 30:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.15, 1.0))
        x, z = cx + rx * r * math.cos(a), cz + rz * r * math.sin(a)
        sx, sz = rng.uniform(smin, smax), rng.uniform(smin, smax)
        if any(ax0 - sx / 2 < x < ax1 + sx / 2 and az0 - sz / 2 < z < az1 + sz / 2 for ax0, az0, ax1, az1 in avoid):
            continue
        h = rng.uniform(hmin, hmax) * (1.25 - 0.6 * r)
        mat = mats[rng.randrange(len(mats))]
        m.box(bone, m.uniq("roche"), g(x - sx / 2), 0.0, g(z - sz / 2), g(x + sx / 2), max(slab_h + 0.12, g(h + 0.06)),
              g(z + sz / 2), {"all": mat, "-y": None})
        placed += 1


# ---------------------------------------------------------------- rendus
def quads_of(model, hide=()):
    return [(f["corners"], f["uvs"], f["glow"], 0) for f in DA.faces_of(model) if not any(h in f["chain"] for h in hide)]


def render_rgba(quads, tex, W, H, eye, target, fov=None, ortho=None):
    """pv.render + masque de couverture (alpha) : pour les icones et les planches."""
    img = np.asarray(pv.render(quads, tex, W, H, eye, target, fov=fov, ortho=ortho, bg=(255, 0, 255))).copy()
    img2 = np.asarray(pv.render(quads, tex, W, H, eye, target, fov=fov, ortho=ortho, bg=(0, 255, 0)))
    mask = ~((img == (255, 0, 255)).all(-1) & (img2 == (0, 255, 0)).all(-1))
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = img
    out[..., 3] = mask * 255
    return out


def cam_for(model, view=None, dist=1.0):
    """Camera 3/4 avant gauche legerement plongeante (comme l'image de reference), cadree sur le modele."""
    fs = DA.faces_of(model)
    pts = np.vstack([f["corners"] for f in fs])
    lo, hi = pts.min(0), pts.max(0)
    c = (lo + hi) / 2
    R = float(np.linalg.norm(hi - lo)) / 2
    d = np.array(view or (-0.42, 0.38, 0.82), float)
    d /= np.linalg.norm(d)
    return dict(eye=tuple(c + d * R * 3.1 * dist), target=tuple(c), fov=27.0)


def make_icon(model, tex, path, view=None, hide=()):
    """Icone 16 x 16 : rendu 3/4 a 128 px reduit par moyenne des pixels couverts, alpha 0 / 255, liseré sombre."""
    cam = cam_for(model, view, 0.8)
    big = render_rgba(quads_of(model, hide=("detail",) + tuple(hide)), tex.astype(float), 128, 128, **cam)
    out = np.zeros((16, 16, 4), np.uint8)
    for j in range(16):
        for i in range(16):
            blk = big[j * 8:(j + 1) * 8, i * 8:(i + 1) * 8]
            msk = blk[..., 3] > 0
            if msk.mean() >= 0.34:
                col = blk[..., :3][msk].astype(float)
                # pixels lumineux favorises (cristaux lisibles a 16 px)
                lum = col.sum(1)
                wts = 1.0 + (lum > np.percentile(lum, 70)) * 1.5
                c = (col * wts[:, None]).sum(0) / wts.sum()
                c = (c - c.mean()) * 1.35 + c.mean()          # couleurs plus franches a 16 px
                out[j, i, :3] = np.clip(c * 1.06, 0, 255)
                out[j, i, 3] = 255
    a = out[..., 3] > 0
    edge = a & ~(np.pad(a, 1)[2:, 1:-1] & np.pad(a, 1)[:-2, 1:-1] & np.pad(a, 1)[1:-1, 2:] & np.pad(a, 1)[1:-1, :-2])
    out[edge, :3] = (out[edge, :3] * 0.6).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)


REF_CELLS = {"necro_crane_geant": (412, 215, 684, 382), "necro_crane_dragon": (684, 215, 1006, 382),
             "necro_cage_thoracique": (1006, 215, 1328, 382), "necro_main_squelettique": (1328, 215, 1672, 382),
             "necro_monticule_ossements": (0, 420, 316, 572), "necro_colonne_vertebrale": (316, 420, 620, 572)}


def planche(model, name, out, title=""):
    """Reference (case de necro.png) + les 4 variantes cote a cote (camera 3/4) + vues face / dos / dessus."""
    W, H = 420, 300
    ref = Image.open(REF).convert("RGB").crop(REF_CELLS[name])
    ref = ref.resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
    q = quads_of(model)
    cam = cam_for(model)
    tiles = [("reference", ref)]
    for v in VARIANTS:
        tex = np.array(Image.open(os.path.join(ASSETS, "textures/entity/necro_%s_%s.png" % (GROUP, v))).convert("RGBA")).astype(float)
        tiles.append((v, pv.render(quads_of(model, hide=variant_hide(model, v)), tex, W, H, bg=(22, 20, 26), **cam)))
    q = quads_of(model, hide=variant_hide(model, "necrotique"))
    tex = np.array(Image.open(os.path.join(ASSETS, "textures/entity/necro_%s_necrotique.png" % GROUP)).convert("RGBA")).astype(float)
    row2 = [("face", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.0, 0.18, 1.0)))),
            ("3/4 droite", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.7, 0.4, 0.6)))),
            ("dos", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.35, 0.35, -0.87)))),
            ("dessus", pv.render(q, tex, W, H, bg=(22, 20, 26), **cam_for(model, (0.0, 1.0, 0.25))))]
    cw = max(ref.width, W)
    sheet = Image.new("RGB", (cw + 4 * (W + 6) + 6, 2 * (H + 22) + 30), (14, 13, 16))
    dr = ImageDraw.Draw(sheet)
    dr.text((8, 8), title or name, fill=(240, 230, 200))
    x = 0
    for k, (t, im) in enumerate(tiles):
        sheet.paste(im, (x, 30 + 20))
        dr.text((x + 6, 34), t, fill=(235, 225, 200))
        x += (cw if k == 0 else W) + 6
    x = cw + 6
    for t, im in row2:
        sheet.paste(im, (x, 30 + H + 42))
        dr.text((x + 6, 30 + H + 26), t + " (necrotique)", fill=(235, 225, 200))
        x += W + 6
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    return out


# ---------------------------------------------------------------- audit
def bones_of(model):
    return FA.bone_names(model)


def contract(model):
    probs = []
    elements = {e["uuid"]: e for e in model["elements"]}
    for g in bones_of(model):
        n = g["name"]
        cubes = [elements[c] for c in g["children"] if not isinstance(c, dict)]
        if n.startswith("fx_"):
            if cubes or any(isinstance(c, dict) for c in g["children"]):
                probs.append("os fx non vide: " + n)
            if not any(n.startswith("fx_%s_" % t) for t in ("soul", "smoke", "rise", "drip", "spore")):
                probs.append("type fx inconnu: " + n)
        if n.startswith("only_") and not any(n.startswith("only_%s_" % v) for v in VARIANTS):
            probs.append("os only_ de variante inconnue: " + n)
        if n.startswith("pulse_"):
            if not cubes:
                probs.append("os pulse vide: " + n)
            for e in cubes:
                if not e["name"].startswith("glow"):
                    probs.append("cube non glow dans %s: %s" % (n, e["name"]))
    return probs


def faces_variant(fs, v):
    """Faces dessinees pour la variante v : geometrie commune + os only_<v>_*."""
    return [f for f in fs if all(not nm.startswith("only_") or nm.startswith("only_%s_" % v) for nm in f["chain"])]


def audit(model, texs, bounds, verbose=True, dump=None, ppb=48, early=False):
    """texs = {variante: tableau RGBA}. Chaque variante est auditee avec SES os only_* visibles (et pas ceux des
    autres). Renvoie le rapport (cle 'defects' = total, doit valoir 0)."""
    rep = {"coplanar": {}, "holes": {}, "openings": {}}
    fs_all = DA.faces_of(model)
    for v in VARIANTS:
        fs = faces_variant(fs_all, v)
        prs = DA.parallel_pairs(fs)
        rep["coplanar"][v] = [(f["el"], f["fname"], g["el"], g["fname"], round(dd * 16, 4)) for f, g, dd in prs]
        solid = [f for f in fs if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
        h, ops = FA.holes(solid, texs[v], ppb, dump)
        rep["holes"][v], rep["openings"][v] = h, ops
        if early and (sum(h.values()) or rep["coplanar"][v]):
            rep["defects"] = sum(h.values()) + len(rep["coplanar"][v]) + 1000 * (3 - VARIANTS.index(v))
            return rep
    rep["thin"] = DA.thin_cubes(model)
    rep["alpha"] = {}
    rep["alpha_tex"] = {}
    for v, tex in texs.items():
        rep["alpha"][v] = DA.alpha_defects(model, tex)
        a = tex[..., 3]
        rep["alpha_tex"][v] = int(((a != 0) & (a != 255)).sum())
    pts = np.vstack([f["corners"] for f in fs_all])
    lo, hi = pts.min(0), pts.max(0)
    rep["bounds"] = (lo.round(3).tolist(), hi.round(3).tolist())
    rep["bounds_ok"] = bool(np.all(lo >= np.array(bounds[0]) - 1e-4) and np.all(hi <= np.array(bounds[1]) + 1e-4))
    rep["contract"] = contract(model)
    rep["cubes"] = len(model["elements"])
    ncop = sum(len(x) for x in rep["coplanar"].values())
    nhol = sum(sum(h.values()) for h in rep["holes"].values())
    rep["defects"] = (ncop + len(rep["thin"]) + sum(len(x) for x in rep["alpha"].values()) +
                      sum(rep["alpha_tex"].values()) + nhol + (0 if rep["bounds_ok"] else 1) + len(rep["contract"]))
    if verbose:
        print("  AUDIT cubes=%d coplanaires=%s minces=%d alpha_faces=%s alpha_texels=%s trous=%s bornes=%s ok=%s contrat=%s"
              % (rep["cubes"], {k: len(x) for k, x in rep["coplanar"].items()}, len(rep["thin"]),
                 {k: len(x) for k, x in rep["alpha"].items()}, rep["alpha_tex"],
                 {k: sum(h.values()) for k, h in rep["holes"].items()}, rep["bounds"], rep["bounds_ok"], rep["contract"]))
        for v, prs in rep["coplanar"].items():
            for p in prs[:8]:
                print("     coplanaire [%s] %s.%s ~ %s.%s d=%.4fpx" % ((v,) + p))
        print("  AUDIT DEFAUTS = %d" % rep["defects"])
    return rep


def hole_culprits(model, tex, ppb=48, margin=0.08, v="necrotique"):
    """Pour chaque trou parasite (vues de l'audit) : les cubes dont la silhouette passe a moins de `margin` du trou
    (aide au reglage, imprime)."""
    fs = [f for f in faces_variant(DA.faces_of(model), v) if not DA.is_cut(f["el"]) and "detail" not in f["chain"]]
    k = max(1, int(round(ppb / 32)))
    out = {}
    for view, d in FA.VIEW_DIRS.items():
        cov, frame = FA.coverage(fs, tex, d, ppb)
        enc = DA.enclosed(cov)
        thick = FA.erode(enc, k)
        _, r, u = FA.view_basis(d)
        for comp in FA.components(enc):
            area = len(comp) / ppb ** 2
            if not (area < FA.HOLE_AREA or not thick[comp[:, 0], comp[:, 1]].any()):
                continue
            j, i = comp.mean(0)
            U, V = frame[0] + i / ppb, frame[1] - j / ppb
            names = set()
            for f in fs:
                X, Y = f["corners"] @ r, f["corners"] @ u
                if X.min() - margin <= U <= X.max() + margin and Y.min() - margin <= V <= Y.max() + margin:
                    names.add(f["el"])
            out.setdefault(view, []).append((round(area, 4), round(U, 2), round(V, 2), sorted(names)))
    for v, lst in out.items():
        for a in lst:
            print("   TROU %s aire=%.4f (%.2f, %.2f): %s" % (v, a[0], a[1], a[2], a[3][:14]))
    return out
