#!/usr/bin/env python3
"""Rendus LOCAUX et vérification de non-traversée des armures de chevaux de caravane (1.42.0).

    python3 tools/caravanes_chevaux/rendu.py --externe <dossier assets/autonomous_colored_horses> --out <dossier>
           [--armures royale,guerrier,...] [--planches] [--verif] [--secours]

Le cheval externe (modèle, animations, robes) n'est LU qu'ici, depuis le chemin donné, pour dessiner les planches et
mesurer les traversées : rien de ce fichier n'est copié ni converti dans le dépôt. Sans --externe, seul le cheval de
secours (models/entity/caravane_cheval.bbmodel, à nous) est utilisé.
"""
import argparse
import copy
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import rig  # noqa: E402
import preview  # noqa: E402

ASSETS = os.path.abspath(os.path.join(HERE, "..", "..", "src/main/resources/assets/medievalships"))
IDS = ["royale", "guerrier", "druide", "arcanique", "ingenieur", "industrielle", "ruines", "corsaire", "archimage",
       "chasseur_dragons"]
NOMS = {"royale": "Royale", "guerrier": "Guerrier", "druide": "Druide", "arcanique": "Arcanique",
        "ingenieur": "Ingénieur", "industrielle": "Industrielle", "ruines": "Ruines", "corsaire": "Corsaire",
        "archimage": "Archimage", "chasseur_dragons": "Chasseur de dragons"}
ALLURES = ["StandIdle", "Walk", "Trot", "Canter", "Gallop"]
AUTRES = ["WalkingBackwards", "HeadShake", "TailSwish", "Sniff", "TurnLeftCycle", "TurnRightCycle"]
# réactions aux changements d'allure ; « nom@a » = animation jouée à l'amplitude a (le moteur joue Rear à 30 %)
REACTIONS = ["HeadToss", "SpeedUp", "SlowDown", "Rear", "Rear@0.3", "Pawning"]
# 1.46.0, le cheval compagnon : manger dans la main (le moteur joue EatingHalfHeight à 80 %), être flatté, prendre peur
COMPAGNON = ["EatingHalfHeight", "EatingHalfHeight@0.8", "Petted", "Spook"]
HAIR_PREFIX = ("Lock", "Mane", "Forelock", "Bang", "TailHair", "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6",
               "Tail7", "Tail8", "Crin")
HIDDEN_PREFIX = ("Saddle", "Wings")
BG = (40, 46, 60)


def robes():
    with open(os.path.join(HERE, "robes.json")) as f:
        return json.load(f)


class Horse:
    """Un cheval posable : squelette, cubes, animations, textures (externe ou secours)."""

    def __init__(self, rg, cubes, anims, texs, kind):
        self.rig, self.cubes, self.anims, self.texs, self.kind = rg, cubes, anims, texs, kind
        hidden = {b for b in rg.order if b.startswith(HIDDEN_PREFIX)}
        self.hidden = {c.bone for c in cubes if any(x in hidden for x in rg.chain(c.bone))}
        self.body = [c for c in cubes if c.bone not in self.hidden]

    def is_hair(self, c):
        return any(x.startswith(HAIR_PREFIX) for x in self.rig.chain(c.bone)) or c.name.startswith("crin")

    def mats(self, anim=None, t=0.0, pre_main=False, amp=1.0):
        ch = dict(self.anims[anim].channels(t)) if anim else {}
        if amp != 1.0:
            ch = {b: (r * amp, p * amp, 1.0 + (s - 1.0) * amp) for b, (r, p, s) in ch.items()}
        if pre_main:
            r, p, s = ch.get("Main", (np.zeros(3), np.zeros(3), np.ones(3)))
            ch["Main"] = (r + np.array([0, 90.0, 0]) if self.kind == "externe" else r, p, s)
        return self.rig.matrices(ch)


def load_external(path, coat):
    rg, cubes, _ = rig.load_geo(os.path.join(path, "geckolib/models/entity/swem_horse.geo.json"))
    anims = rig.load_bedrock_animations(os.path.join(path, "geckolib/animations/entity/swem_horse.animation.json"))
    tex = np.array(Image.open(os.path.join(path, "textures/entity/horse/coats/%s.png" % coat)).convert("RGBA")).astype(float)
    return Horse(rg, cubes, anims, [tex], "externe")


def load_fallback(robe):
    rg, cubes, anims, texs, _ = rig.load_bbmodel(os.path.join(ASSETS, "models/entity/caravane_cheval.bbmodel"))
    p = os.path.join(ASSETS, "textures/entity/caravane_cheval_%s.png" % robe)
    texs = [np.array(Image.open(p).convert("RGBA")).astype(float)]
    return Horse(rg, cubes, anims, texs, "secours")


def load_armor(aid):
    rg, cubes, _, texs, tops = rig.load_bbmodel(os.path.join(ASSETS, "models/entity/caravane_armure_%s.bbmodel" % aid))
    p = os.path.join(ASSETS, "textures/entity/caravane_armure_%s.png" % aid)
    if os.path.exists(p):
        texs = [np.array(Image.open(p).convert("RGBA")).astype(float)]
    return cubes, texs, tops


def quads(horse, mats, armor=None):
    q = rig.mesh(horse.body, mats)
    if armor:
        cubes, texs, _ = armor
        missing = {c.bone for c in cubes if c.bone not in mats}
        if missing:
            raise KeyError("os absents du cheval %s : %s" % (horse.kind, sorted(missing)))
        q += rig.mesh(cubes, mats, tex_offset=len(horse.texs))
    return q


def textures(horse, armor=None):
    return horse.texs + (list(armor[1]) if armor else [])


VIEWS = {
    # vues du cheval tel que posé (os Main compris : il regarde +z des blocs de preview.py)
    "3q": dict(eye=(6.2, 3.4, 6.0), target=(0.0, 1.45, 0.55), fov=34),
    "profil": dict(eye=(9.0, 1.55, 0.6), target=(0.0, 1.55, 0.6), ortho=4.6),
    # profil plus large pour le cheval cabré (tête haute, croupe reculée)
    "profil_cabre": dict(eye=(9.0, 2.0, -0.2), target=(0.0, 2.0, -0.2), ortho=5.9),
    # cadrages serrés des planches d'armure (cheval plus grand dans l'image)
    "3q_g": dict(eye=(5.6, 2.9, 5.0), target=(0.0, 1.35, 0.45), fov=27),
    "profil_g": dict(eye=(9.0, 1.3, 0.2), target=(0.0, 1.3, 0.2), ortho=4.45),
    "3q_av": dict(eye=(5.2, 2.6, 6.4), target=(0.0, 1.5, 0.9), fov=25),
    "face": dict(eye=(0.4, 2.0, 9.0), target=(0.0, 1.6, 0.0), ortho=3.6),
    "arriere": dict(eye=(-4.5, 2.6, -6.5), target=(0.0, 1.5, 0.0), fov=34),
    "dessus": dict(eye=(0.01, 9.0, 0.6), target=(0.0, 0.0, 0.6), ortho=5.0),
    "tete": dict(eye=(3.0, 2.6, 4.2), target=(0.0, 2.15, 1.55), fov=28),
}


def draw(horse, armor, anim, t, view, W=560, H=460):
    nom, _, amp = (anim or "").partition("@")
    mats = horse.mats(nom or None, t, amp=float(amp) if amp else 1.0)
    q = quads(horse, mats, armor)
    kw = dict(VIEWS[view])
    return preview.render(q, textures(horse, armor), W, H, bg=BG, **kw)


_FONT = []


def _font():
    if not _FONT:
        f = None
        for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"):
            if os.path.exists(path):
                f = ImageFont.truetype(path, 13)
                break
        _FONT.append(f or ImageFont.load_default())
    return _FONT[0]


def label(im, text, xy=(10, 8), col=(240, 228, 200)):
    ImageDraw.Draw(im).text(xy, text, fill=col, font=_font())
    return im


# ---------------------------------------------------------------- non-traversée


def sample_times(anim, n=24):
    ts = set(round(x, 4) for x in np.linspace(0, anim.length, n, endpoint=False))
    for k in anim.key_times():
        ts.add(k)
        ts.add(round(min(anim.length, k + 0.02), 4))
    return sorted(ts)


def _aabbs(obbs):
    c = np.array([o[0] for o in obbs])
    ext = np.array([np.abs(o[1]) @ o[2] for o in obbs])
    return c - ext, c + ext


def check(horse, armor, anims, tol=0.05, hair=True, armor_self=True):
    """{anim: {"corps": [(prof, pièce, os du corps, t)], "crins": [...], "armure": [...]}} (profondeur > tol en px)."""
    cubes = armor[0]
    body = [c for c in horse.body if not horse.is_hair(c)]
    hairs = [c for c in horse.body if horse.is_hair(c)]
    res = {}
    for an in anims:
        nom, _, amp = an.partition("@")
        amp = float(amp) if amp else 1.0
        if nom not in horse.anims:
            continue
        A = horse.anims[nom]
        out = {"corps": {}, "crins": {}, "armure": {}}
        for t in sample_times(A):
            mats = horse.mats(nom, t, amp=amp)
            ao = [rig.posed_obb(c, mats) for c in cubes]
            alo, ahi = _aabbs(ao)
            for kind, group in (("corps", body), ("crins", hairs if hair else [])):
                if not group:
                    continue
                bo = [rig.posed_obb(c, mats) for c in group]
                blo, bhi = _aabbs(bo)
                hit = np.all((alo[:, None, :] < bhi[None, :, :] - tol) & (ahi[:, None, :] > blo[None, :, :] + tol), axis=2)
                for i, j in zip(*np.nonzero(hit)):
                    d = rig.obb_depth(ao[i], bo[j])
                    if d > tol:
                        key = (cubes[i].bone + "/" + cubes[i].name, group[j].bone)
                        if d > out[kind].get(key, (0,))[0]:
                            out[kind][key] = (d, round(t, 3))
            if armor_self:
                hit = np.all((alo[:, None, :] < ahi[None, :, :] - tol) & (ahi[:, None, :] > alo[None, :, :] + tol), axis=2)
                for i, j in zip(*np.nonzero(hit)):
                    if i >= j or cubes[i].bone == cubes[j].bone:
                        continue
                    d = rig.obb_depth(ao[i], ao[j])
                    if d > tol:
                        key = (cubes[i].bone + "/" + cubes[i].name, cubes[j].bone + "/" + cubes[j].name)
                        if d > out["armure"].get(key, (0,))[0]:
                            out["armure"][key] = (d, round(t, 3))
        res[an] = out
    return res


# 1.48.0 : pans de tissu (éléments « pan_* ») à leurs angles extrêmes (ArmorCloth.java : évasement vers l'extérieur
# jusqu'à MAX_FLARE, x 0,55 pour les pans de devant, traîne de MIN_TRAIL à MAX_TRAIL dans leur plan)
MAX_FLARE, MAX_TRAIL, MIN_TRAIL, FRONT_X, FRONT_FLARE = 32.0, 26.0, -14.0, -5.0, 0.55
PAN_POSES = [(0.0, MIN_TRAIL), (0.0, MAX_TRAIL), (MAX_FLARE, MIN_TRAIL), (MAX_FLARE, 0.0), (MAX_FLARE, MAX_TRAIL)]


def pan_angles(c, flare, trail):
    """(rx, 0, rz) d'un pan de côté (mince en z) : rx = -côté x évasement, rz = traîne (comme ArmorCloth.angles)."""
    lo, hi = c._lo_hi()
    side = 1.0 if (lo[2] + hi[2]) > 0 else -1.0
    f = flare * (FRONT_FLARE if c.origin[0] < FRONT_X else 1.0)
    return (-side * f, 0.0, trail)


def posed_pans(armor, flare, trail):
    """Les pans de l'armure tournés autour de leur origine (copies), pour la vérification. 1.49.4 : un pan écrit déjà
    évasé (rotation (rx, 0, 0) de l'élément : la cloche) le reste ; le jeu compose Rz(traîne) Rx(évasement) Rx(rx),
    soit les angles (rx + évasement, 0, traîne)."""
    out = []
    for c in armor[0]:
        if c.name.startswith("pan_"):
            d = copy.copy(c)
            r = np.array(pan_angles(c, flare, trail), float)
            r[0] += float(c.rotation[0])
            d.rotation = r
            out.append(d)
    return out


def pan_check(horse, armor, anims, tol=0.05):
    """Traversées des pans aux angles extrêmes : {anim: {"corps": ..., "crins": ..., "armure": ...}} (le pire des
    poses)."""
    res = {}
    for f, t in PAN_POSES:
        pans = posed_pans(armor, f, t)
        if not pans:
            return {}
        others = [c for c in armor[0] if not c.name.startswith("pan_")]
        sub = check(horse, (pans + others,) + tuple(armor[1:]), anims, tol, armor_self=True)
        for an, out in sub.items():
            dst = res.setdefault(an, {"corps": {}, "crins": {}, "armure": {}})
            for kind in ("corps", "crins"):
                for key, v in out[kind].items():
                    if key[0].split("/")[-1].startswith("pan_") and v[0] > dst[kind].get(key, (0,))[0]:
                        dst[kind][key] = (v[0], "%s (évasement %g, traîne %g)" % (v[1], f, t))
            for key, v in out["armure"].items():
                if any(k.split("/")[-1].startswith("pan_") for k in key) and v[0] > dst["armure"].get(key, (0,))[0]:
                    dst["armure"][key] = (v[0], "%s (évasement %g, traîne %g)" % (v[1], f, t))
    return res


def rest_check(horse, armor, tol=0.05):
    """Traversées au repos (sans animation) : doit être vide."""
    cubes = armor[0]
    mats = horse.mats(None)
    body = [c for c in horse.body if not horse.is_hair(c)]
    out = []
    for c in cubes:
        a = rig.posed_obb(c, mats)
        for b in body:
            d = rig.obb_depth(a, rig.posed_obb(b, mats))
            if d > tol:
                out.append((round(d, 3), c.name, b.bone))
    return out


def summary(res):
    lines = []
    for an, out in res.items():
        parts = []
        for kind in ("corps", "crins", "armure"):
            v = out[kind]
            if v:
                worst = max(v.items(), key=lambda kv: kv[1][0])
                parts.append("%s %d (max %.2f px : %s / %s à t=%s)" % (kind, len(v), worst[1][0], worst[0][0], worst[0][1],
                                                                    worst[1][1]))
            else:
                parts.append("%s 0" % kind)
        lines.append("  %-16s %s" % (an, " ; ".join(parts)))
    return "\n".join(lines)


# ---------------------------------------------------------------- planches


def sheet(images, cols, cell, title=None):
    rows = (len(images) + cols - 1) // cols
    top = 34 if title else 0
    out = Image.new("RGB", (cols * cell[0], rows * cell[1] + top), BG)
    for i, im in enumerate(images):
        out.paste(im.resize(cell), ((i % cols) * cell[0], top + (i // cols) * cell[1]))
    if title:
        ImageDraw.Draw(out).text((12, 8), title, fill=(250, 238, 205), font=_font())
    return out


def planche_secours_nu(out):
    """Le cheval de secours sans armure, dans chacune de ses robes."""
    import cheval_secours as cs
    ims = []
    for r in cs.ROBES:
        h = load_fallback(r)
        ims.append(label(draw(h, None, None, 0, "3q"), "Cheval de secours - robe %s" % r))
    h = load_fallback(cs.ROBE_DEFAUT)
    for view in ("profil", "face", "dessus", "tete"):
        ims.append(label(draw(h, None, None, 0, view), "Cheval de secours - %s" % view))
    sheet(ims, 4, (420, 345), "Cheval de secours (à nous) : robes et vues").save(os.path.join(out, "chevaux_secours_nu.png"))


def planche_animations(out, horse, armor=None, name="chevaux_secours_animations.png", titre="Cheval de secours : animations"):
    """Quelques instants de chaque animation, de profil."""
    ims = []
    for an in ALLURES + ["WalkingBackwards", "HeadShake", "TailSwish"]:
        if an not in horse.anims:
            continue
        A = horse.anims[an]
        L = max(A.length, 1e-3)
        for k in range(4):
            t = L * k / 4
            ims.append(label(draw(horse, armor, an, t, "profil"), "%s  t=%.2f s" % (an, t)))
    sheet(ims, 4, (420, 345), titre).save(os.path.join(out, name))


# instants parlants de chaque réaction (en secondes)
INSTANTS_REACTIONS = {
    "HeadToss": (0.0, 0.25, 0.5, 0.72),
    "SpeedUp": (0.0, 0.3, 0.6, 0.85),
    "SlowDown": (0.0, 0.35, 0.85, 1.1),
    "Rear": (0.0, 0.45, 0.75, 1.25),
    "Rear@0.3": (0.0, 0.45, 0.75, 1.25),
    "Pawning": (0.0, 0.25, 0.48, 0.7),
    # 1.46.0
    "EatingHalfHeight": (0.0, 0.4, 0.8, 1.2),
    "Petted": (0.0, 0.3, 0.85, 1.4),
    "Spook": (0.0, 0.15, 0.7, 1.0),
}


def planche_reactions(out, horse, armor=None, name="chevaux_secours_reactions.png",
                      titre="Cheval de secours : réactions aux changements d'allure", reactions=REACTIONS):
    """Les réactions (HeadToss, SpeedUp, SlowDown, Rear entier et à 30 %, Pawning), de profil et de 3/4."""
    ims = []
    for an in reactions:
        if an.partition("@")[0] not in horse.anims:
            continue
        for k, t in enumerate(INSTANTS_REACTIONS[an]):
            view = "3q_g" if k == 2 and an == "HeadToss" else "profil_cabre" if an == "Rear" else "profil"
            ims.append(label(draw(horse, armor, an, t, view), "%s  t=%.2f s" % (an.replace("@0.3", " à 30 %"), t)))
    sheet(ims, 4, (420, 345), titre).save(os.path.join(out, name))


def instant(horse, anim, frac):
    """Instant (en secondes) à la fraction frac du cycle de l'animation."""
    A = horse.anims.get(anim)
    return (A.length if A else 1.0) * frac


# poses des planches d'armure : repos, trot et galop (jambes écartées)
POSES = [("repos", None, 0.0), ("trot", "Trot", 0.3), ("galop", "Gallop", 0.35)]


def planche_armure(out, aid, h, armor, vues=("3q_g", "profil_g")):
    """Une armure : repos, trot et galop, en 3/4 et de profil (cadrage serré)."""
    ims = []
    for view in vues:
        for nom, an, fr in POSES:
            t = instant(h, an, fr) if an else 0.0
            ims.append(label(draw(h, armor, an, t, view, W=640, H=512), "%s - %s - %s" % (NOMS[aid], nom, view)))
    sheet(ims, 3, (640, 512), "Armure %s sur le cheval %s : repos, trot, galop" % (NOMS[aid], h.kind)).save(
        os.path.join(out, "armure_%s_%s.png" % (aid, h.kind)))
    return ims


def planche_comparaison(out, refdir, externe):
    """Chevaux de référence 1 à 5 à côté de notre rendu à la même échelle (cheval externe en local)."""
    rb = robes()
    ims = []
    for k, aid in enumerate(IDS[:5], 1):
        cand = [f for f in sorted(os.listdir(refdir)) if f.startswith("ref_%d" % k)]
        if not cand:
            continue
        ref = Image.open(os.path.join(refdir, cand[0])).convert("RGB")
        ref.thumbnail((640, 512))
        cell = Image.new("RGB", (640, 512), BG)
        cell.paste(ref, ((640 - ref.width) // 2, (512 - ref.height) // 2))
        ims.append(label(cell, "Référence %d - %s" % (k, NOMS[aid])))
        armor = load_armor(aid)
        h = load_external(externe, rb["externe"][aid]) if externe else load_fallback(rb["secours"][aid])
        ims.append(label(draw(h, armor, None, 0, "3q_g", W=640, H=512), "Rendu - %s (repos, 3/4)" % NOMS[aid]))
        ims.append(label(draw(h, armor, None, 0, "profil_g", W=640, H=512), "Rendu - %s (profil)" % NOMS[aid]))
    sheet(ims, 3, (640, 512), "Comparaison avec les chevaux de référence 1 à 5 (même cadrage)").save(
        os.path.join(out, "chevaux_comparaison_references_1_5.png"))


def planche_ensemble(out, ims, kind):
    sheet(ims, 4, (560, 448), "Les 10 armures sur le cheval %s (repos / galop, 3/4)" % kind).save(
        os.path.join(out, "chevaux_ensemble_%s.png" % kind))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--externe", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--armures", default=",".join(IDS))
    ap.add_argument("--planches", action="store_true")
    ap.add_argument("--verif", action="store_true")
    ap.add_argument("--secours", action="store_true")
    ap.add_argument("--pans", action="store_true", help="avec --verif : aussi les pans de tissu aux angles extrêmes")
    ap.add_argument("--vues", default="3q_g,profil_g")
    ap.add_argument("--nu", action="store_true", help="planches du cheval de secours sans armure et de ses animations")
    ap.add_argument("--references", default=None, help="dossier des images ref_<n>_*.png (comparaison 1 à 5)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rb = robes()
    ids = [x for x in a.armures.split(",") if x]
    report = []
    ensemble = {}
    for aid in ids:
        armor = load_armor(aid)
        horses = []
        if a.externe:
            horses.append(load_external(a.externe, rb["externe"][aid]))
        if a.secours or not a.externe:
            horses.append(load_fallback(rb["secours"][aid]))
        for h in horses:
            if a.verif:
                rc = rest_check(h, armor)
                res = check(h, armor, ALLURES + AUTRES + REACTIONS + COMPAGNON)
                pres = pan_check(h, armor, ALLURES + AUTRES + REACTIONS + COMPAGNON) if a.pans else {}
                report.append("%s sur cheval %s : %d pièces, repos %s\n%s" % (aid, h.kind, len(armor[0]),
                                                                               "OK" if not rc else rc[:6], summary(res)))
                if pres:
                    report[-1] += "\n  pans aux angles extrêmes :\n" + summary(pres)
                print(report[-1], flush=True)
            if a.planches:
                ims = planche_armure(a.out, aid, h, armor, a.vues.split(","))
                ensemble.setdefault(h.kind, []).extend([ims[0], ims[2]])
    for kind, ims in ensemble.items():
        if len(ims) >= 20:
            # repos et galop en 3/4 de chaque armure, deux armures par ligne
            planche_ensemble(a.out, ims, kind)
    if a.nu:
        planche_secours_nu(a.out)
        planche_animations(a.out, load_fallback("bai"))
        planche_animations(a.out, load_fallback("bai"), load_armor("royale"), "chevaux_secours_animations_royale.png",
                           "Cheval de secours en armure royale : animations")
        planche_reactions(a.out, load_fallback("bai"))
        planche_reactions(a.out, load_fallback("bai"), load_armor("royale"), "chevaux_secours_reactions_royale.png",
                          "Cheval de secours en armure royale : réactions aux changements d'allure")
        # 1.46.0 : le cheval compagnon
        planche_reactions(a.out, load_fallback("bai"), load_armor("royale"), "chevaux_secours_compagnon_royale.png",
                          "Cheval de secours en armure royale : manger, flatté, peur (1.46.0)",
                          [x for x in COMPAGNON if "@" not in x])
    if a.references:
        planche_comparaison(a.out, a.references, a.externe)
    if report:
        with open(os.path.join(a.out, "chevaux_verification.txt"), "w") as f:
            f.write("\n\n".join(report) + "\n")


if __name__ == "__main__":
    main()
