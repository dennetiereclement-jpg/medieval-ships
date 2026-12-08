#!/usr/bin/env python3
"""Cheval de secours des caravanes (1.42.0) : modèle, robes et animations, entièrement à nous.

    python3 tools/caravanes_chevaux/cheval_secours.py

Écrit src/main/resources/assets/medievalships/models/entity/caravane_cheval.bbmodel (+ copie blockbench/) et une
texture par robe, textures/entity/caravane_cheval_<robe>.png (même disposition UV pour toutes ; le .bbmodel embarque
la robe « bai »).

Le squelette (squelette.py) reprend les NOMS et des pivots proches des os porteurs du cheval externe, avec la même
inclinaison de repos de l'encolure et de la tête, pour que les armures (contrat docs/CARAVANES_CHEVAUX.md) lui aillent
aussi. Les formes, les proportions, les robes (peintes en 3D : chaque texel est coloré d'après sa position sur le
cheval au repos) et les animations sont dessinées ici. Les volumes restent un peu en retrait de l'enveloppe que les
armures contournent.
"""
import math
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import rig  # noqa: E402
import squelette as sq  # noqa: E402
from armures import FACE, NECK  # noqa: E402

v3 = cl.v3
DENSITE = 1                    # texels par pixel (style Minecraft)
LARGEUR = 128
ROBES = ["bai", "bai_fonce", "blanc", "noir", "alezan", "gris", "isabelle", "rouan"]
ROBE_DEFAUT = "bai"


# ---------------------------------------------------------------- atlas : un rectangle par face


class FaceAtlas(cl.Atlas):
    """Chaque face reçoit son propre rectangle (rangement en étagères) ; la couleur des texels vient de la robe."""

    def __init__(self):
        super().__init__(LARGEUR, LARGEUR, DENSITE)
        self.sizes, self.parts, self.place = {}, {}, None

    def region_uv(self, name, fw, fh, key):
        tw, th = max(1, math.ceil(fw * DENSITE - 1e-6)), max(1, math.ceil(fh * DENSITE - 1e-6))
        if self.place is None:
            if key in self.sizes:
                raise ValueError("face en double : %s" % key)
            self.sizes[key] = (tw, th)
            self.parts[key] = name
            return (0, 0, tw, th)
        x, y = self.place[key]
        return (x, y, x + fw * DENSITE, y + fh * DENSITE)

    def pack(self):
        order = sorted(self.sizes, key=lambda k: (-self.sizes[k][1], -self.sizes[k][0], k))
        x = y = rowh = 0
        place = {}
        for k in order:
            w, h = self.sizes[k]
            if x + w > self.w:
                x, y, rowh = 0, y + rowh, 0
            place[k] = (x, y)
            x += w
            rowh = max(rowh, h)
        hgt = 32
        while hgt < y + rowh:
            hgt *= 2
        self.h = hgt
        self.img = np.zeros((self.h, self.w, 4), float)
        self.place = place


# ---------------------------------------------------------------- formes (repère brut, pose de repos, cotes à nous)


def build(atlas):
    m = cl.Model("caravane_cheval", atlas, "caravane_cheval_%s.png" % ROBE_DEFAUT,
                 "../src/main/resources/assets/medievalships/textures/entity/caravane_cheval_%s.png" % ROBE_DEFAUT)
    m.rest = sq.rest_matrices()
    for name, parent, pivot, r in sq.BONES:
        m.group(name, pivot, parent, r)

    def box(bone, name, lo, hi, part="corps"):
        m.cube(bone, name, lo, hi, part)

    def mirror(bone_l, bone_r, name, lo, hi, part="corps"):
        box(bone_l, name + "_g", lo, hi, part)
        box(bone_r, name + "_d", (lo[0], lo[1], -hi[2]), (hi[0], hi[1], -lo[2]), part)

    # tronc
    box("BaseFront", "garrot", (-11.8, 18.6, -5.7), (-5.2, 31.6, 5.7))
    box("BaseFront", "poitrail", (-13.6, 21.4, -2.8), (-11.8, 28.6, 2.8))
    box("BaseFront", "poitrine", (-14.0, 18.9, -4.4), (-11.8, 21.9, 4.4))
    box("Middle", "ventre", (-11.0, 20.6, -5.8), (6.6, 30.8, 5.8))
    box("Middle", "panse", (-6.0, 21.4, -6.6), (3.0, 28.6, 6.6))
    box("Base", "croupe", (6.2, 18.4, -6.9), (15.8, 30.9, 6.9))
    box("Base", "croupe_haut", (8.2, 30.9, -5.8), (14.8, 31.8, 5.8))
    box("Base", "cuisses", (7.2, 20.4, -7.8), (16.6, 29.6, 7.8))
    # membres antérieurs (gauche en -z)
    mirror("FrontLeft", "FrontRight", "epaule", (-12.8, 18.4, -6.8), (-5.3, 30.8, -1.2))
    mirror("FrontLeft", "FrontRight", "epaule_muscle", (-10.8, 21.4, -7.7), (-6.2, 28.6, -6.8))
    mirror("FrontLeft", "FrontRight", "epaule_avant", (-13.7, 21.6, -5.8), (-12.8, 28.4, -3.2))
    mirror("FrontLeftLeg", "FrontRightLeg", "avant_bras", (-11.5, 12.0, -5.8), (-7.0, 19.6, -2.2))
    mirror("FrontLeftKnee", "FrontRightKnee", "genou", (-10.5, 9.3, -5.7), (-7.0, 12.6, -2.3), "jambe")
    mirror("FrontLeftShin", "FrontRightShin", "canon_av", (-9.9, 2.6, -5.1), (-7.1, 10.0, -2.4), "jambe")
    mirror("HoofFrontLeft", "HoofFrontRight", "paturon_av", (-10.2, 2.2, -5.0), (-7.3, 3.4, -2.5), "jambe")
    mirror("HoofFrontLeft", "HoofFrontRight", "sabot_av", (-11.1, 0.0, -5.4), (-7.7, 2.2, -2.1), "sabot")
    # membres postérieurs
    mirror("BackLeft", "BackRight", "jambe_haut", (8.2, 16.2, -6.4), (14.8, 21.0, -1.6))
    mirror("Bone4", "Bone7", "jambe_bas", (10.8, 12.8, -5.8), (15.2, 17.0, -2.0))
    mirror("KneeLeft", "KneeRight", "jarret", (12.2, 10.2, -5.6), (15.8, 13.8, -1.9), "jambe")
    mirror("Bone6", "Bone13", "canon_ar", (12.7, 2.6, -4.9), (15.3, 10.8, -2.1), "jambe")
    mirror("HoofBackLeft", "HooftBackRight", "paturon_ar", (12.4, 2.2, -4.8), (15.1, 3.4, -2.2), "jambe")
    mirror("HoofBackLeft", "HooftBackRight", "sabot_ar", (11.4, 0.0, -5.15), (14.7, 2.2, -1.85), "sabot")
    # encolure (repère NECK : a de la nuque vers le garrot, b au-dessus du bord supérieur)
    NECK.box(m, "MainNeck1", "encolure", (0.4, -5.8, -2.8), (20.6, 0.0, 2.8), "corps")
    NECK.box(m, "ThickNeck1", "gorge", (3.2, -11.2, -1.9), (19.4, -2.2, 1.9), "corps")
    # crinière (os Mane) : crête sur le dessus, mèches tombant à droite
    NECK.box(m, "Mane", "crin_crete", (0.2, 0.0, -0.3), (19.0, 0.7, 3.0), "crin")
    for k, (a0, a1, b0) in enumerate(((0.5, 4.0, -2.0), (4.0, 8.0, -2.6), (8.0, 12.0, -2.3), (12.0, 16.0, -2.8),
                                      (16.0, 19.0, -1.8))):
        NECK.box(m, "Mane", "crin_meche%d" % k, (a0, b0, 3.0), (a1, 0.1, 3.4), "crin")
    # tête (repère FACE : a du haut du front vers le bout du nez, b au-dessus du chanfrein)
    FACE.box(m, "Skull", "crane", (-1.8, -5.5, -3.0), (2.6, 0.0, 3.0), "tete")
    FACE.box(m, "Skull", "chanfrein", (2.4, -3.95, -2.9), (10.9, 0.0, 2.9), "tete")
    FACE.box(m, "Skull", "bout_du_nez", (8.6, -5.0, -3.0), (13.6, 0.0, 3.0), "museau")
    FACE.box(m, "Skull", "crin_toupet", (-0.9, 0.0, -0.9), (1.2, 0.3, 0.9), "crin")
    for sg, suf in ((-1, "_g"), (1, "_d")):
        z0, z1 = sorted((3.0 * sg, 3.06 * sg))
        FACE.box(m, "Skull", "oeil" + suf, (2.35, -2.6, z0), (3.15, -1.6, z1), "oeil")
        z0, z1 = sorted((1.1 * sg, 2.7 * sg))
        FACE.box(m, "Ears", "oreille" + suf, (-2.3, 0.0, z0), (-0.8, 2.6, z1), "oreille")
    FACE.box(m, "Head", "ganaches", (0.2, -8.8, -3.8), (6.3, -2.8, 3.8), "tete")
    FACE.box(m, "Mouth", "machoire", (4.2, -6.6, -2.7), (11.4, -3.9, 2.7), "museau")
    # queue (os Bone11) : tronçon et crins
    box("Bone11", "queue", (15.8, 29.9, -1.0), (19.2, 31.1, 1.0), "crin")
    box("Bone11", "crin_queue", (17.4, 17.0, -1.3), (20.4, 30.2, 1.3), "crin")
    box("Bone11", "crin_queue_bout", (18.0, 14.5, -1.0), (20.0, 17.0, 1.0), "crin")
    return m


# ---------------------------------------------------------------- robes (peinture 3D)

ROBE = {
    #           corps            crins           bas des jambes  bout du nez     sabots         balzanes, liste
    "bai": dict(corps=(122, 72, 40), crin=(28, 20, 16), jambe=(34, 24, 18), museau=(64, 44, 32), sabot=(58, 48, 40),
                balzane=6.4, liste="liste"),
    "bai_fonce": dict(corps=(66, 40, 26), crin=(20, 15, 13), jambe=(24, 17, 14), museau=(38, 27, 21),
                      sabot=(50, 42, 36), balzane=5.6, liste="etoile"),
    "blanc": dict(corps=(228, 226, 220), crin=(238, 234, 226), jambe=(214, 212, 206), museau=(150, 136, 136),
                  sabot=(118, 108, 98), balzane=None, liste=None),
    "noir": dict(corps=(36, 32, 34), crin=(20, 18, 20), jambe=(30, 27, 28), museau=(46, 40, 40), sabot=(44, 40, 38),
                 balzane=5.4, liste="etoile"),
    "alezan": dict(corps=(152, 80, 40), crin=(128, 62, 30), jambe=(138, 70, 36), museau=(110, 62, 40),
                   sabot=(70, 56, 44), balzane=6.0, liste="liste"),
    "gris": dict(corps=(150, 152, 156), crin=(72, 74, 78), jambe=(92, 94, 98), museau=(64, 64, 68),
                 sabot=(60, 58, 58), balzane=None, liste=None, pommele=True),
    "isabelle": dict(corps=(204, 164, 104), crin=(30, 24, 20), jambe=(40, 32, 26), museau=(70, 56, 44),
                     sabot=(54, 46, 40), balzane=None, liste=None, raie=True),
    "rouan": dict(corps=(150, 88, 66), crin=(88, 48, 34), jambe=(96, 54, 40), museau=(84, 50, 38),
                  sabot=(62, 50, 42), balzane=None, liste=None, rouan=True),
}


def _hash(p, seed):
    """Bruit stable par texel (position 3D arrondie)."""
    q = np.floor(np.asarray(p) * 1.0 + 1e-6).astype(int)
    h = (q[0] * 73856093) ^ (q[1] * 19349663) ^ (q[2] * 83492791) ^ (seed * 2654435761)
    return ((h & 0xFFFFFF) / float(0xFFFFFF))


def couleur(robe, part, P, n, rng):
    R = ROBE[robe]
    x, y, z = P
    c = np.array(R["corps"], float)
    ombre = 1.0
    if part == "crin":
        c = np.array(R["crin"], float) * (0.85 + 0.3 * rng.uniform())
        return np.clip(c, 0, 255)
    if part == "sabot":
        c = np.array(R["sabot"], float) * (0.9 + 0.15 * rng.uniform())
        if y < 0.6:
            c *= 0.8
        return np.clip(c, 0, 255)
    if part == "oeil":
        return np.array((24, 18, 16), float)
    if part == "oreille":
        c = np.array(R["corps"], float) * 0.92
        if n[2] * np.sign(z) < -0.5:
            c = c * 0.55          # intérieur de l'oreille
    # bas des jambes (points noirs du bai, de l'isabelle...)
    if part == "jambe" or (y < 12.0 and part == "corps"):
        t = np.clip((13.0 - y) / 4.0, 0, 1) if part == "corps" else 1.0
        c = cl.mix(c, np.array(R["jambe"], float), t)
        if R.get("balzane") and y < R["balzane"]:
            c = np.array((232, 228, 220), float) * (0.94 + 0.08 * rng.uniform())
    if part == "museau":
        c = np.array(R["museau"], float)
    if R.get("pommele") and part in ("corps", "tete") and y > 12:
        d = math.sin(x * 0.9) * math.sin(y * 0.8 + 1.3) * math.sin(z * 0.9 + 0.7)
        c = c * (1.0 + 0.22 * np.clip(d * 2.2, -1, 1))
    if R.get("rouan") and part in ("corps",) and y > 12:
        if rng.uniform() < 0.42:
            c = cl.mix(c, np.array((226, 214, 206), float), 0.75)
    if R.get("raie") and part == "corps" and abs(z) < 0.9 and n[1] > 0.5:
        c = np.array(R["crin"], float) * 1.4
    if part == "tete":
        c = c * 0.96
    # liste / étoile : blanc sur le devant de la tête
    if R.get("liste") and part in ("tete", "museau") and abs(z) < 1.1 and n[1] > -0.2 and n[0] < 0.3:
        s = (FACE.R.T @ (np.asarray(P) - FACE.o))
        s_a = s[0] * FACE.fa
        if (R["liste"] == "liste" and 0.6 < s_a < 13.0) or (R["liste"] == "etoile" and 0.8 < s_a < 2.8):
            if s[1] > -0.4 or s_a > 12.9:
                c = np.array((234, 230, 222), float)
    # naseaux et bouche
    if part == "museau":
        s = (FACE.R.T @ (np.asarray(P) - FACE.o))
        s_a = s[0] * FACE.fa
        if s_a > 13.4 and 1.0 < abs(z) < 2.4 and -3.6 < s[1] < -1.6:
            c = np.array((22, 16, 14), float)
    # modelé : dessus plus clair, dessous plus sombre, grain du poil
    if n[1] < -0.5:
        ombre *= 0.82
    elif n[1] > 0.5:
        ombre *= 1.06
    ombre *= 0.94 + 0.1 * rng.uniform()
    return np.clip(c * ombre, 0, 255)


def paint(m, atlas, robe):
    img = np.zeros((atlas.h, atlas.w, 4), float)
    rmats = {b[0]: sq.rest_matrix(b[0]) for b in sq.BONES}
    rng = np.random.default_rng(sum(map(ord, robe)) * 7919)
    for el in m.elements:
        bone = None
        for gname, g in m.groups.items():
            if el["uuid"] in g["children"]:
                bone = gname
                break
        faces = {f: (fd["uv"] if fd.get("texture") is not None else None) for f, fd in el["faces"].items()}
        cube = rig.Cube(bone, el["from"], el["to"], faces, name=el["name"], rotation=el.get("rotation", [0, 0, 0]),
                        origin=el["origin"])
        M = rmats[bone]
        for fname, pts, uvs in cube.face_quads():
            key = "%s/%s/%s" % (m.name, el["name"], fname)
            part = atlas.parts[key]
            W = np.array([rig.apply(M, p) for p in pts])
            nrm = -np.cross(W[1] - W[0], W[3] - W[0])      # coins dans le sens indirect (repère brut miroir)
            nrm = nrm / (np.linalg.norm(nrm) + 1e-9)
            (u1, v1), (u2, v2) = uvs[0], uvs[2]
            x0, y0 = int(math.floor(min(u1, u2))), int(math.floor(min(v1, v2)))
            tw, th = atlas.sizes[key]
            for j in range(th):
                for i in range(tw):
                    cu = np.clip((x0 + i + 0.5 - u1) / (u2 - u1), 0, 1)
                    cv = np.clip((y0 + j + 0.5 - v1) / (v2 - v1), 0, 1)
                    P = (W[0] * (1 - cu) * (1 - cv) + W[1] * cu * (1 - cv) + W[2] * cu * cv + W[3] * (1 - cu) * cv)
                    img[y0 + j, x0 + i, :3] = couleur(robe, part, P, nrm, rng)
                    img[y0 + j, x0 + i, 3] = 255
    return img


# ---------------------------------------------------------------- animations (à nous : cycles de pas dessinés ici)

ANT = [("FrontLeft", "FrontLeftLeg", "FrontLeftKnee", "HoofFrontLeft"),
       ("FrontRight", "FrontRightLeg", "FrontRightKnee", "HoofFrontRight")]
POST = [("BackLeft", "Bone4", "KneeLeft", "HoofBackLeft"),
        ("BackRight", "Bone7", "KneeRight", "HooftBackRight")]


BIAIS_AR = 7.0      # degrés


def _bosse(ph, centre=0.5, largeur=0.5):
    """Bosse lisse 0..1 centrée sur centre (phase cyclique), nulle hors de la fenêtre."""
    d = ((ph - centre + 0.5) % 1.0) - 0.5
    w = largeur / 2
    return math.cos(math.pi * d / (2 * w)) ** 2 if abs(d) < w else 0.0


def allure(length, phases, amp_av, amp_ar, pli_av, pli_ar, bob=0.0, tangage=0.0, encolure=0.0, n=16, sens=1.0,
           queue=0.0):
    """Une allure cyclique. phases : (ant. g, ant. d, post. g, post. d), en fraction de cycle ; chaque membre est levé
    (genou plié) autour de la phase 0,5 et revient alors vers l'avant ; posé (autour de la phase 0), il recule sous le
    corps, ce qui fait avancer le cheval. Rotation z positive = membre vers l'arrière (le cheval regarde -X).
    sens = -1 : cycle parcouru à l'envers (reculer)."""
    tr = {}

    def key(bone, ch, t, val):
        tr.setdefault(bone, {}).setdefault(ch, []).append((t, val))

    for k in range(n + 1):
        t = length * k / n
        u = (k % n) / n
        for (sh, arm, knee, hoof), ph in zip(ANT, phases[:2]):
            p = (sens * u + ph) % 1.0
            a = amp_av * math.sin(2 * math.pi * p)           # posé : recule (rotation croissante) ; levé : revient
            pli = pli_av * _bosse(p, 0.5, 0.5)                # genou plié pendant le retour vers l'avant
            key(sh, "rotation", t, (0, 0, a))
            key(arm, "rotation", t, (0, 0, -0.35 * pli))
            key(knee, "rotation", t, (0, 0, pli))
            key(hoof, "rotation", t, (0, 0, 0.4 * pli))
        for (th, gas, hock, hoof), ph in zip(POST, phases[2:]):
            p = (sens * u + ph) % 1.0
            # le sabot postérieur est en arrière de la hanche au repos : on centre l'appui sous la hanche (biais vers
            # l'avant) pour que le sabot reste au sol pendant tout l'appui au lieu de remonter en reculant
            a = amp_ar * math.sin(2 * math.pi * p) - BIAIS_AR
            pli = pli_ar * _bosse(p, 0.5, 0.5)
            key(th, "rotation", t, (0, 0, a))
            key(gas, "rotation", t, (0, 0, 0.45 * pli))
            key(hock, "rotation", t, (0, 0, -pli))
            key(hoof, "rotation", t, (0, 0, 0.5 * pli))
        if bob or tangage:
            key("Body", "position", t, (0, bob * math.cos(4 * math.pi * u) if tangage == 0 else bob * math.cos(2 * math.pi * u), 0))
            key("Body", "rotation", t, (0, 0, tangage * math.sin(2 * math.pi * u)))
        if encolure:
            key("Neck", "rotation", t, (0, 0, encolure * math.sin(2 * math.pi * u + 0.6)))
            key("Head", "rotation", t, (0, 0, -0.5 * encolure * math.sin(2 * math.pi * u + 0.6)))
        if queue:
            key("Tail", "rotation", t, (0, queue * math.sin(2 * math.pi * u), queue * 0.3))
    return tr


def animations(m):
    m.add_animation("StandIdle", 4.0, _idle())
    m.add_animation("Walk", 1.2, allure(1.2, (0.25, 0.75, 0.5, 0.0), 15, 13, 40, 28, bob=0.25, encolure=3, queue=3))
    m.add_animation("Trot", 0.66, allure(0.66, (0.0, 0.5, 0.5, 0.0), 19, 16, 58, 36, bob=0.6, encolure=2, queue=4))
    m.add_animation("Canter", 0.6, allure(0.6, (0.55, 0.8, 0.8, 0.05), 22, 19, 66, 40, bob=0.7, tangage=2.5,
                                          encolure=5, queue=6))
    m.add_animation("Gallop", 0.46, allure(0.46, (0.45, 0.35, 0.2, 0.1), 22, 21, 78, 44, bob=0.9, tangage=3.5,
                                           encolure=6, queue=8, n=20))
    m.add_animation("WalkingBackwards", 1.4, allure(1.4, (0.25, 0.75, 0.5, 0.0), 12, 11, 32, 24, bob=0.2, sens=-1.0,
                                                    encolure=2))
    m.add_animation("HeadShake", 1.6, _headshake(), loop=False)
    m.add_animation("TailSwish", 1.4, _tailswish(), loop=False)
    # mêmes noms que ceux que le moteur joue sur le cheval externe : flairer, pas en virage
    m.add_animation("Sniff", 2.4, _sniff(), loop=False)
    for name, sg in (("TurnLeftCycle", -1.0), ("TurnRightCycle", 1.0)):
        tr = allure(1.2, (0.25, 0.75, 0.5, 0.0), 12, 10, 34, 24, bob=0.2, queue=3)
        for k in range(17):
            t = 1.2 * k / 16
            tr.setdefault("Neck", {}).setdefault("rotation", []).append((t, (0, 9.0 * sg, 1.0)))
            tr.setdefault("Head", {}).setdefault("rotation", []).append((t, (0, 5.0 * sg, 0)))
        m.add_animation(name, 1.2, tr)
    # réactions aux changements d'allure (mêmes noms que sur le cheval externe)
    m.add_animation("HeadToss", 1.0, _headtoss(), loop=False)
    m.add_animation("SpeedUp", 1.04, _speedup(), loop=False)
    m.add_animation("SlowDown", 1.2, _slowdown(), loop=False)
    m.add_animation("Rear", 2.5, _rear(), loop=False)
    m.add_animation("Pawning", 1.125, _pawning(), loop=False)
    # 1.46.0, le cheval compagnon : manger dans la main, être flatté, prendre peur (noms propres au mod, sauf
    # EatingHalfHeight, nom que le moteur joue aussi sur le cheval externe)
    m.add_animation("EatingHalfHeight", 1.6, _eating())
    m.add_animation("Petted", 1.8, _petted(), loop=False)
    m.add_animation("Spook", 1.2, _spook(), loop=False)


def _sniff():
    """Encolure baissée vers le sol, petits mouvements de tête, puis retour."""
    tr = {}
    keys = [(0.0, 0.0), (0.5, 1.0), (1.9, 1.0), (2.4, 0.0)]
    tr["Neck"] = {"rotation": [(t, (0, 0, 24.0 * a)) for t, a in keys]}
    head = []
    for k in range(13):
        t = 2.4 * k / 12
        a = min(1.0, t / 0.5, (2.4 - t) / 0.5)
        head.append((t, (0, 4.0 * a * math.sin(5 * math.pi * t), 3.0 * a)))
    tr["Head"] = {"rotation": head}
    return tr


def _idle():
    tr = {}
    n = 16
    for k in range(n + 1):
        t = 4.0 * k / n
        u = (k % n) / n
        s = math.sin(2 * math.pi * u)
        tr.setdefault("Body", {}).setdefault("position", []).append((t, (0, 0.15 * s, 0)))
        tr.setdefault("Neck", {}).setdefault("rotation", []).append((t, (0, 0, 1.5 * math.sin(2 * math.pi * u + 1.0))))
        tr.setdefault("Head", {}).setdefault("rotation", []).append((t, (0, 0, -1.0 * math.sin(2 * math.pi * u + 1.0))))
        tr.setdefault("Tail", {}).setdefault("rotation", []).append((t, (0, 4.0 * math.sin(4 * math.pi * u), 0)))
        tr.setdefault("Ears", {}).setdefault("rotation", []).append((t, (4.0 * max(0.0, math.sin(2 * math.pi * (u - 0.6))) ** 8,
                                                                         0, 0)))
    return tr


def _headshake():
    tr = {}
    n = 16
    for k in range(n + 1):
        t = 1.6 * k / n
        u = k / n
        env = math.sin(math.pi * u)
        tr.setdefault("Neck", {}).setdefault("rotation", []).append((t, (0, 9.0 * env * math.sin(6 * math.pi * u), 4.0 * env)))
        tr.setdefault("Head", {}).setdefault("rotation", []).append((t, (10.0 * env * math.sin(6 * math.pi * u + 0.8), 0, 0)))
    return tr


def _tailswish():
    tr = {}
    keys = [(0.0, 0), (0.35, 26), (0.75, -22), (1.1, 8), (1.4, 0)]
    tr["Tail"] = {"rotation": [(t, (0, a, 4.0 if 0 < t < 1.4 else 0)) for t, a in keys]}
    tr["Bone11"] = {"rotation": [(t, (0, 0.5 * a, 0)) for t, a in keys]}
    return tr


# ---------------------------------------------------------------- réactions aux changements d'allure (1.42.0)
# Mêmes noms que sur le cheval externe ; mouvements et durées dessinés ici. Conventions (repère brut, rotations
# ajoutées) : Neck / Head rz > 0 = encolure / nez vers le bas ; Body rz < 0 = avant qui se lève ; membres rz > 0 =
# vers l'arrière ; genou antérieur rz > 0 = plié ; Tail rz > 0 = queue relevée.
# Limites tirées de la vérification avec les 10 armures : la tête ne fléchit pas de plus de 5° sur l'encolure (avec
# les 3° du galop, au-delà de 8,5° le crinet entre dans la tête) ; au cabrage, épaules ≤ 22° vers l'avant (médaillon
# d'épaule contre le crinet).

SABOT_AR = (14.5, 0.0)          # appui des postérieurs au repos (x, y en px)
PIVOT_CORPS = (0.0, 12.0)       # pivot de l'os Body


def _lisse(keys, t):
    """Interpolation douce (smoothstep) entre des clés (t, valeur)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def _appui_ar(phi):
    """Translation du corps qui garde l'appui des postérieurs immobile quand le corps tourne de phi (rz, degrés)."""
    a = math.radians(phi)
    dx, dy = SABOT_AR[0] - PIVOT_CORPS[0], SABOT_AR[1] - PIVOT_CORPS[1]
    return (dx - (dx * math.cos(a) - dy * math.sin(a)), dy - (dx * math.sin(a) + dy * math.cos(a)), 0.0)


def _reaction(length, pistes, n, tangage=None):
    """pistes : {(os, canal): (clés x, clés y, clés z)}, chaque composante une liste de (t, valeur) ou None ;
    tangage : clés de la rotation du corps autour de l'appui des postérieurs (rz, degrés), qui s'ajoute à une
    éventuelle piste de position du corps."""
    tr = {}
    for k in range(n + 1):
        t = length * k / n
        vals = {}
        for (bone, ch), comps in pistes.items():
            vals[(bone, ch)] = tuple(_lisse(c, t) if c else 0.0 for c in comps)
        if tangage:
            phi = _lisse(tangage, t)
            r = vals.get(("Body", "rotation"), (0.0, 0.0, 0.0))
            p = vals.get(("Body", "position"), (0.0, 0.0, 0.0))
            vals[("Body", "rotation")] = (r[0], r[1], r[2] + phi)
            vals[("Body", "position")] = tuple(a + b for a, b in zip(p, _appui_ar(phi)))
        for (bone, ch), v in vals.items():
            tr.setdefault(bone, {}).setdefault(ch, []).append((t, v))
    return tr


def _jambe_av(cote, cles):
    """Pistes d'un antérieur : cles = [(t, épaule, avant-bras, genou, sabot)] (rz, degrés)."""
    sh, arm, knee, hoof = ANT[0 if cote == "g" else 1]
    out = {}
    for i, bone in enumerate((sh, arm, knee, hoof)):
        out[(bone, "rotation")] = (None, None, [(c[0], c[1 + i]) for c in cles])
    return out


def _headtoss():
    """Encolure qui se relève d'un coup, tête lancée en l'air puis rabattue (environ 1 s)."""
    return _reaction(1.0, {
        ("Neck", "rotation"): (None, [(0, 0), (0.25, 5), (0.55, -3), (0.8, 1), (1.0, 0)],
                               [(0, 0), (0.22, -14), (0.5, 11), (0.72, -2), (1.0, 0)]),
        ("Head", "rotation"): ([(0, 0), (0.3, 6), (0.55, -4), (0.8, 1), (1.0, 0)], None,
                               [(0, 0), (0.25, -16), (0.5, 5), (0.72, -3), (1.0, 0)]),
        ("Ears", "rotation"): ([(0, 0), (0.2, 6), (0.6, 0), (1.0, 0)], None, None),
        ("Tail", "rotation"): (None, None, [(0, 0), (0.3, 6), (0.7, 2), (1.0, 0)]),
    }, 24)


def _speedup():
    """Élan vers l'avant : le corps se porte en avant sur ses membres (sabots en place), l'encolure s'allonge, le nez
    se tend, la queue se relève."""
    jambes = {}
    for cote in ("g", "d"):
        jambes.update(_jambe_av(cote, [(0, 0, 0, 0, 0), (0.3, 2.2, 0, 0, 0), (0.7, 0.9, 0, 0, 0), (1.04, 0, 0, 0, 0)]))
    pistes = {
        ("Neck", "rotation"): (None, None, [(0, 0), (0.25, 9), (0.6, -4), (0.85, 1), (1.04, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.3, -10), (0.6, -4), (1.04, 0)]),
        ("Tail", "rotation"): (None, None, [(0, 0), (0.35, 22), (0.7, 12), (1.04, 0)]),
        ("Bone11", "rotation"): (None, None, [(0, 0), (0.4, 10), (0.75, 4), (1.04, 0)]),
        ("Ears", "rotation"): ([(0, 0), (0.25, -5), (0.8, -3), (1.04, 0)], None, None),
        ("BackLeft", "rotation"): (None, None, [(0, 0), (0.3, 2.6), (0.7, 1.0), (1.04, 0)]),
        ("BackRight", "rotation"): (None, None, [(0, 0), (0.3, 2.6), (0.7, 1.0), (1.04, 0)]),
        ("Body", "position"): ([(0, 0), (0.3, -1.1), (0.7, -0.45), (1.04, 0)], None, None),
    }
    pistes.update(jambes)
    return _reaction(1.04, pistes, 24)


def _slowdown():
    """Freinage : tête qui se relève (nez ramené), poids reporté sur l'arrière, postérieurs engagés sous le corps."""
    jambes = {}
    for cote in ("g", "d"):
        jambes.update(_jambe_av(cote, [(0, 0, 0, 0, 0), (0.35, -3.5, 0, 0, 0), (0.85, -2.5, 0, 0, 0), (1.2, 0, 0, 0, 0)]))
    pistes = {
        ("Neck", "rotation"): (None, None, [(0, 0), (0.35, -12), (0.8, -9), (1.2, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.4, 5), (0.85, 4), (1.2, 0)]),
        ("Ears", "rotation"): ([(0, 0), (0.3, 5), (0.9, 3), (1.2, 0)], None, None),
        ("Tail", "rotation"): (None, None, [(0, 0), (0.4, 4), (1.2, 0)]),
        ("BackLeft", "rotation"): (None, None, [(0, 0), (0.4, -2), (0.9, -1.5), (1.2, 0)]),
        ("BackRight", "rotation"): (None, None, [(0, 0), (0.4, -2), (0.9, -1.5), (1.2, 0)]),
        ("Body", "position"): ([(0, 0), (0.35, 0.9), (0.85, 0.6), (1.2, 0)], None, None),
    }
    pistes.update(jambes)
    tr = _reaction(1.2, pistes, 24, tangage=[(0, 0), (0.35, -0.6), (0.85, -0.45), (1.2, 0)])
    return tr


def _rear():
    """Cabrage (environ 2,5 s) : le corps pivote sur les postérieurs, antérieurs repliés qui battent l'air, encolure
    et tête ramenées ; le moteur le joue raccourci, à 30 % d'amplitude."""
    # épaules modérées (au-delà de 22°, le médaillon d'épaule des armures touche le crinet)
    g = [(0, 0, 0, 0, 0), (0.45, -14, -6, 60, 18), (0.75, -20, -10, 88, 26), (1.0, -17, -8, 62, 18),
         (1.25, -22, -10, 90, 26), (1.5, -17, -8, 64, 18), (1.75, -19, -10, 84, 24), (2.1, -7, -4, 22, 6),
         (2.35, 0, 0, 4, 1), (2.5, 0, 0, 0, 0)]
    d = [(0, 0, 0, 0, 0), (0.45, -10, -4, 48, 14), (0.75, -17, -8, 70, 20), (1.0, -22, -10, 90, 26),
         (1.25, -17, -8, 62, 18), (1.5, -22, -10, 88, 26), (1.75, -15, -8, 60, 18), (2.1, -5, -3, 16, 4),
         (2.35, 0, 0, 3, 1), (2.5, 0, 0, 0, 0)]
    pistes = {
        ("Neck", "rotation"): (None, None, [(0, 0), (0.6, 11), (1.7, 9), (2.2, -3), (2.5, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.6, 5), (1.7, 4.5), (2.2, -2), (2.5, 0)]),
        ("Ears", "rotation"): ([(0, 0), (0.5, 8), (1.9, 8), (2.5, 0)], None, None),
        ("Tail", "rotation"): (None, [(0, 0), (0.9, 6), (1.5, -6), (2.5, 0)], [(0, 0), (0.6, 14), (1.8, 12), (2.5, 0)]),
        ("KneeLeft", "rotation"): (None, None, [(0, 0), (0.7, -8), (1.8, -8), (2.5, 0)]),
        ("KneeRight", "rotation"): (None, None, [(0, 0), (0.7, -8), (1.8, -8), (2.5, 0)]),
        ("Bone4", "rotation"): (None, None, [(0, 0), (0.7, 5.5), (1.8, 5.5), (2.5, 0)]),
        ("Bone7", "rotation"): (None, None, [(0, 0), (0.7, 5.5), (1.8, 5.5), (2.5, 0)]),
    }
    pistes.update(_jambe_av("g", g))
    pistes.update(_jambe_av("d", d))
    return _reaction(2.5, pistes, 50, tangage=[(0, 0), (0.75, -38), (1.0, -35), (1.3, -39), (1.75, -36),
                                                (2.2, -4), (2.38, 0.3), (2.5, 0)])


def _pawning():
    """Un antérieur gratte le sol : il se lève, se tend vers l'avant, frappe puis racle vers l'arrière (environ 1,1 s)."""
    pistes = {
        ("Neck", "rotation"): (None, None, [(0, 0), (0.25, 10), (0.9, 10), (1.125, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.3, 4), (0.9, 3.5), (1.125, 0)]),
        ("FrontRight", "rotation"): (None, None, [(0, 0), (0.3, 2), (0.9, 2), (1.125, 0)]),
    }
    pistes.update(_jambe_av("g", [(0, 0, 0, 0, 0), (0.25, -10, -12, 68, 18), (0.48, -22, -16, 22, -8),
                                  (0.7, -9, -4, 8, -6), (0.9, 4, 0, 8, 6), (1.125, 0, 0, 0, 0)]))
    return _reaction(1.125, pistes, 27)


# ---------------------------------------------------------------- le cheval compagnon (1.46.0)
# Mêmes conventions et mêmes limites que les réactions : encolure et tête surtout (le moteur ne prend que l'encolure,
# la tête, les oreilles et la queue, attelage oblige), tête ≤ 5° sur l'encolure ; Ears rz > 0 = oreilles en avant.


def _eating():
    """Mange dans la main (boucle de 1,6 s) : encolure baissée à mi-hauteur (comme Sniff), la tête mâche par petits
    hochements, oreilles détendues, un coup de queue."""
    tr = {}
    n = 16
    for k in range(n + 1):
        t = 1.6 * k / n
        u = (k % n) / n
        mache = math.sin(4 * math.pi * u)
        tr.setdefault("Neck", {}).setdefault("rotation", []).append((t, (0, 0, 30.0 + 1.5 * math.sin(2 * math.pi * u))))
        tr.setdefault("Head", {}).setdefault("rotation", []).append((t, (0, 1.5 * math.sin(2 * math.pi * u), 2.0 + 2.0 * mache)))
        tr.setdefault("Ears", {}).setdefault("rotation", []).append((t, (0, 0, -6.0 + 2.0 * math.sin(2 * math.pi * u))))
        tr.setdefault("Tail", {}).setdefault("rotation", []).append((t, (0, 5.0 * math.sin(2 * math.pi * u), 0)))
    return tr


def _petted():
    """Flatté (1,8 s) : oreilles en avant, deux hochements de tête contents, la queue qui balance doucement."""
    return _reaction(1.8, {
        ("Neck", "rotation"): (None, [(0, 0), (0.5, -3), (1.2, 2), (1.8, 0)],
                               [(0, 0), (0.3, 8), (0.55, 1), (0.85, 7), (1.15, 0), (1.5, 1), (1.8, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.3, 3), (0.55, -2), (0.85, 3), (1.15, -1), (1.8, 0)]),
        ("Ears", "rotation"): (None, None, [(0, 0), (0.2, 12), (1.4, 12), (1.8, 0)]),
        ("Tail", "rotation"): (None, [(0, 0), (0.45, 10), (0.9, -8), (1.35, 5), (1.8, 0)], None),
    }, 36)


def _spook():
    """Peur (1,2 s) : encolure relevée d'un coup, nez levé, oreilles plaquées en arrière, queue serrée, puis retour."""
    return _reaction(1.2, {
        ("Neck", "rotation"): (None, None, [(0, 0), (0.15, -13), (0.7, -11), (1.2, 0)]),
        ("Head", "rotation"): (None, None, [(0, 0), (0.15, -4.5), (0.7, -4), (1.2, 0)]),
        ("Ears", "rotation"): (None, None, [(0, 0), (0.12, -26), (0.8, -24), (1.2, 0)]),
        ("Tail", "rotation"): (None, None, [(0, 0), (0.2, -5), (0.8, -4), (1.2, 0)]),
    }, 24)


# ---------------------------------------------------------------- écriture


def main():
    atlas = FaceAtlas()
    build(atlas)                    # 1er passage : tailles des faces
    atlas.pack()
    m = build(atlas)                # 2e passage : UV définitives
    animations(m)
    imgs = {r: paint(m, atlas, r) for r in ROBES}
    atlas.img = imgs[ROBE_DEFAUT]
    path = os.path.join(cl.ASSETS, "models/entity/caravane_cheval.bbmodel")
    m.save(path)
    shutil.copyfile(path, os.path.join(cl.ROOT, "blockbench/caravane_cheval.bbmodel"))
    from PIL import Image
    for r, img in imgs.items():
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(cl.ASSETS, "textures/entity/caravane_cheval_%s.png" % r))
    print("caravane_cheval : %d cubes, texture %dx%d, %d robes, %d animations" % (
        m.count(), atlas.w, atlas.h, len(imgs), len(m.animations)))


if __name__ == "__main__":
    main()
