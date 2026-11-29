#!/usr/bin/env python3
"""Ghost ship textures (1.35.0): ghost_viking (from medieval_galley) and ghost_sloop (from trade_sloop).

Usage:  python3 tools/ghost/generate_ghost_textures.py [--preview] [--out=DIR]

Reads (never writes) the original atlases and models:
  textures/entity/medieval_galley.png (256x256) + models/entity/medieval_galley.bbmodel
  textures/entity/trade_sloop.png     (512x512) + models/entity/trade_sloop.bbmodel
and repaints every zone of the atlas in the ghost style (same size, same UV layout):

  textures/entity/ghost_viking.png, ghost_viking_glow.png
  textures/entity/ghost_sloop.png,  ghost_sloop_glow.png
  textures/item/ghost_viking.png,   ghost_sloop.png          (16x16, from the original icons)

The zones come from the region tables of the original generators (tools/medieval_galley_texture.py,
tools/sloop_texture.py) and from the faces of the models: every face's UV rectangle is rasterised and
tagged with its cube and bone, so we know which texels are sampled only by the sails (the only ones that
may be translucent or torn), only by the flag (tattered with alpha 0), only by the dragon's mouth (glow)...

Base texture: alpha 255 (opaque, cut-out pass) or 0 (hole); 90..200 only on sail texels (translucent pass).
Glow mask: alpha 0 and RGB 0 everywhere except the glowing texels (RGB = glow colour, alpha = intensity),
meant to be drawn full bright over the base (additive, like spider eyes).

Then the script checks the contract (see check()) and exits with status 1 when a check fails.
"""
import hashlib
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import ghostlib as gl  # noqa: E402
from ghostlib import (BONE, CLOTH, IRON, NAVY, SCALES, SCALES_DARK, SPECTRAL_BLUE, SPECTRAL_TEAL, VERDIGRIS,  # noqa: E402
                      WOOD_BLACK, WOOD_DARK, WOOD_GREY, WOOD_MID, Atlas, mix, ramp, rgb)

TEX = os.path.join(gl.ASSETS, "textures")
MODELS = os.path.join(gl.ASSETS, "models/entity")
SCRATCH_DEFAULT = None


# ---------------------------------------------------------------- face classification


def classify_galley(f):
    cube, chain = f["cube"], f["chain"]
    if cube.startswith("sail") and "sail" in chain:
        return "sail"
    if cube.startswith("flag_"):
        return "flag"
    if cube == "dragon_bow_tongue" or (cube in ("dragon_bow_jaw", "dragon_bow_jaw_x") and f["face"] == "up"):
        return "mouth"
    if cube.startswith("dragon_bow_fang"):
        return "fang"
    if cube.startswith("glow_dragon_bow_eye"):
        return "eye"
    if "ropes" in chain or cube.startswith("rope"):
        return "rope"
    if cube.startswith("shield"):
        return "shield"
    return "solid"


def classify_sloop(f):
    cube, chain = f["cube"], f["chain"]
    if cube.startswith("sail_") and ("sail_main" in chain or "sail_jib" in chain):
        return "sail"
    if "ropes" in chain or cube.startswith("rope"):
        return "rope"
    if cube.startswith("glow_lantern"):
        return "lantern"
    return "solid"


# ---------------------------------------------------------------- special zone painters


def paint_trim(at, reg):
    """Blue band with its gilded beads and lozenges -> ink-blue band, verdigris beads, lozenges that
    shine like little spectral gems."""
    o = at.orig[at.sl(reg)]
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    gold = (o[..., 0] > 140) & (o[..., 2] < 120)
    col = ramp(NAVY, 0.25 + 0.6 * L + 0.15 * (at.noise(h, w, 6) - 0.5))
    col[gold] = ramp(VERDIGRIS, 0.3 + 0.6 * L)[gold]
    yy = np.mgrid[0:h, 0:w][0]
    loz = gold & (yy >= 2) & (yy <= h - 3)
    col[loz] = mix(col[loz], gl.GLOW_TURQ, 0.6)
    peel = at.noise(h, w, 5, 3) > 0.74
    col[peel & ~gold] = ramp(WOOD_BLACK, 0.4 + 0.3 * L)[peel & ~gold]
    at.put(reg, col)
    at.put_glow(reg, loz & (at.noise(h, w, 8, 1) > 0.3), gl.GLOW_TURQ, 0.6)


def paint_ivory(at, reg, glow=0.45):
    """Fangs: pale ghostly bone; they glow softly, so the open jaw reads as a luminous maw at night."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    col = ramp(BONE, 0.3 + 0.6 * L + 0.1 * (at.noise(h, w, 3) - 0.5))
    at.put(reg, col)
    at.put_glow(reg, np.ones((h, w), bool), gl.GLOW_PALE, glow)


def paint_eye(at, reg):
    """Dragon eye: a burning cyan-white iris, a black slit, a dark teal lid; the iris glows."""
    h, w = reg[3], reg[2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    d = np.hypot(xx - 7.5, yy - 7.5)
    col = np.empty((h, w, 3))
    col[:] = ramp(SCALES_DARK, 0.5)
    iris = d < 6.5
    col[iris] = mix(gl.GLOW_PALE, gl.GLOW_CYAN, np.clip(d / 6.5, 0, 1)[..., None])[iris]
    ring = (d >= 6.5) & (d < 7.3)
    col[ring] = rgb("0a3a44")
    slit = (np.abs(xx - 7.5) < 1.2) & (d < 6)
    col[slit] = rgb("02090c")
    at.put(reg, col)
    at.put_glow(reg, iris & ~slit, col, np.where(d < 3, 1.0, 0.85))


def paint_shield(at, reg, rng):
    """Round shield, tarnished: verdigris rim and boss, the red paint gone dull slate, the white cross
    faded to old bone and scratched; a glowing rune carved in each quarter."""
    o = at.orig[at.sl(reg)]
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    gold = (o[..., 0] > 150) & (o[..., 1] > 100) & (o[..., 2] < 110)
    white = (o[..., 0] > 200) & (o[..., 1] > 200) & (o[..., 2] > 190)
    red = (o[..., 0] > 120) & (o[..., 1] < 90)
    n = at.noise(h, w, 4)
    col = ramp(WOOD_DARK, 0.3 + 0.5 * L)
    col[red] = ramp([(0, "141c22"), (0.5, "26343c"), (1, "3c4e56")], 0.3 + 0.4 * L + 0.3 * n)[red]
    col[white] = ramp([(0, "50625e"), (0.5, "7d918a"), (1, "a9bab0")], 0.4 + 0.4 * n)[white]
    col[gold] = ramp(VERDIGRIS, 0.2 + 0.65 * L + 0.15 * (n - 0.5))[gold]
    scratch = gl.crack_mask(h, w, rng, 7, length=(3, 8)) > 0
    col[scratch & (red | white)] = col[scratch & (red | white)] * 0.6
    runes = np.zeros((h, w), bool)
    names = ["fehu", "algiz", "thurisaz", "othala"]
    for (cx, cy), nm in zip(((9.0, 9.0), (23.0, 9.0), (9.0, 23.0), (23.0, 23.0)), names):
        runes |= gl.rune_mask(h, w, cx, cy, 3.0, gl.RUNES[nm])
    runes &= red | white
    col[runes] = gl.GLOW_CYAN
    at.put(reg, col)
    at.put_glow(reg, runes, gl.GLOW_CYAN, 0.85)


def paint_bone_paint(at, reg):
    """Pale painted wood (the sloop's mast truck) gone the colour of old bone."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    col = ramp(BONE, 0.2 + 0.6 * L + 0.2 * (at.noise(h, w, 4) - 0.5))
    cm = gl.crack_mask(h, w, at.rng, 3, length=(3, 8)) > 0
    col[cm] = col[cm] * 0.5
    at.put(reg, col)


def paint_grating(at, reg):
    """Hatch grating: dark rotten bars over a hold that glows with a faint spectral light."""
    h, w = reg[3], reg[2]
    L = at.lum(reg)
    hole = L < 0.15
    col = ramp(WOOD_DARK, 0.25 + 0.6 * L + 0.15 * (at.noise(h, w, 2) - 0.5))
    lightc = mix(np.broadcast_to(rgb("0c3c3a"), (h, w, 3)), gl.GLOW_TURQ, (0.25 * at.noise(h, w, 6))[..., None])
    col[hole] = lightc[hole]
    sel = hole & (at.noise(h, w, 8, 1) > 0.45)
    at.put(reg, col)
    at.put_glow(reg, sel, gl.GLOW_TURQ, 0.35)


def paint_mouth(at, maps):
    """Texels sampled only by the inside of the dragon's mouth (tongue, upper faces of the lower jaw):
    a cold ectoplasmic light."""
    m = gl.only(maps, ["mouth"])
    full = (0, 0, at.W, at.H)
    ys, xs = np.nonzero(m)
    col = at.out[..., :3].copy()
    col[m] = mix(col[m], gl.GLOW_ECTO, 0.7)
    at.out[..., :3] = np.where(m[..., None] & (at.out[..., 3:] > 0), col, at.out[..., :3])
    at.put_glow(full, m, mix(gl.GLOW_ECTO, gl.GLOW_CYAN, 0.3), 0.8)
    return int(m.sum())


def emblem_rune(h, w, name, size):
    return gl.rune_mask(h, w, w / 2, h * 0.47, size, gl.RUNES[name])


# ---------------------------------------------------------------- ships


def build_viking():
    import medieval_galley_texture as mg
    R = mg.REGIONS
    orig = gl.load_rgba(os.path.join(TEX, "entity/medieval_galley.png"))
    model, faces = gl.model_faces(os.path.join(MODELS, "medieval_galley.bbmodel"))
    maps = gl.usage_maps(faces, orig.shape[1], orig.shape[0], classify_galley)
    at = Atlas(orig, maps, 6601)
    rng = at.rng
    gl.paint_wood(at, R["hull_dark"], WOOD_BLACK, cracks=9, crack_glow=0.1, barnacles=0.22, drips=6, drip_len=14)
    gl.paint_peeling(at, R["hull_red"], SPECTRAL_TEAL, WOOD_BLACK, peel=0.3, cracks=7, drips=10, drip_len=22,
                     joint_glow=0.1)
    paint_trim(at, R["blue_trim"])
    gl.paint_wood(at, R["wale"], WOOD_BLACK, cracks=5, crack_glow=0.25)
    gl.paint_metal(at, R["gold"], VERDIGRIS, patina=0.4)
    paint_ivory(at, R["ivory"])
    paint_eye(at, R["eye"])
    gl.paint_metal(at, R["iron"], IRON, patina=0.25)
    gl.paint_flame(at, R["glow"])
    gl.paint_wood(at, R["deck"], WOOD_GREY, cracks=12, crack_glow=0.12, joint_glow=0.025, worn=0.35)
    gl.paint_wood(at, R["dark_wood"], WOOD_DARK, cracks=4, crack_glow=0.2)
    gl.paint_wood(at, R["end_grain"], WOOD_MID, cracks=2, crack_glow=0.0)
    gl.paint_glass(at, R["lantern"])
    gl.paint_rope(at, R["rope"])
    gl.paint_cloth_roll(at, R["cloth_roll"], stripes=True)
    gl.paint_wood(at, R["oar"], WOOD_GREY, cracks=6, crack_glow=0.2)
    gl.paint_wood(at, R["mast"], WOOD_MID, cracks=6, crack_glow=0.3)
    gl.paint_scales(at, R["dragon"], SCALES, rim_glow=0.12)
    gl.paint_scales(at, R["dragon_dark"], SCALES_DARK, rim_glow=0.2, crest=True)
    paint_shield(at, R["shield"], rng)
    gl.paint_wood(at, R["hull_light"], WOOD_GREY, cracks=6, crack_glow=0.15)
    gl.paint_peeling(at, R["red_paint"], SPECTRAL_TEAL, WOOD_DARK, peel=0.25, cracks=4, drips=0, joint_glow=0.05)
    gl.paint_scales(at, R["dragon_neck"], SCALES, rim_glow=0.1)
    gl.paint_wood(at, R["shield_back"], WOOD_DARK, cracks=3, crack_glow=0.1)
    # flag (fly end towards u = 128: flag_b runs from the pole outwards) and the square sail
    sl = at.sl(R["flag"])
    gl.paint_ghost_flag(at, R["flag"], gl.only(maps, ["flag"])[sl], rng)
    sl = at.sl(R["sail"])
    h, w = R["sail"][3], R["sail"][2]
    tears = [(0.27, 0.56, 0.085, 0.12, 0.4), (0.71, 0.36, 0.065, 0.09, -0.3), (0.56, 0.77, 0.12, 0.075, 0.1),
             (0.15, 0.83, 0.06, 0.09, 0.0), (0.87, 0.7, 0.05, 0.12, 0.5), (0.43, 0.3, 0.016, 0.14, 0.55)]
    gl.paint_ghost_sail(at, R["sail"], gl.only(maps, ["sail"])[sl], rng, tears, foot_rag=10, keep_head=4,
                        stripes=True, emblem=emblem_rune(h, w, "algiz", 13))
    mouth = paint_mouth(at, maps)
    fallback(at)
    icon = ghost_icon(gl.load_rgba(os.path.join(TEX, "item/medieval_galley.png")), sail_rows=(3, 9), seed=7)
    return dict(name="ghost_viking", orig_name="medieval_galley", at=at, maps=maps, model=model,
                sail_ok=gl.only(maps, ["sail"]), hole_ok=gl.only(maps, ["sail", "flag"]), icon=icon,
                notes=dict(mouth_texels=mouth))


def build_sloop():
    import sloop_texture as st
    R = st.REGIONS
    orig = gl.load_rgba(os.path.join(TEX, "entity/trade_sloop.png"))
    model, faces = gl.model_faces(os.path.join(MODELS, "trade_sloop.bbmodel"))
    maps = gl.usage_maps(faces, orig.shape[1], orig.shape[0], classify_sloop)
    at = Atlas(orig, maps, 1721)
    rng = at.rng
    gl.paint_wood(at, R["hull_dark"], WOOD_BLACK, cracks=9, crack_glow=0.1, barnacles=0.25, drips=6, drip_len=14)
    gl.paint_peeling(at, R["hull_blue"], SPECTRAL_BLUE, WOOD_BLACK, peel=0.32, cracks=7, drips=10, drip_len=24,
                     joint_glow=0.1, gloss_rows=(8, (1, 2)))
    gl.paint_wood(at, R["hull_wale"], WOOD_DARK, cracks=7, crack_glow=0.25)
    gl.paint_wood(at, R["hull_light"], WOOD_GREY, cracks=6, crack_glow=0.12)
    gl.paint_wood(at, R["rail"], WOOD_MID, cracks=5, crack_glow=0.3)
    gl.paint_wood(at, R["frame"], WOOD_DARK, cracks=3, crack_glow=0.15, vertical=True)
    paint_bone_paint(at, R["truck"])
    gl.paint_flame(at, R["glow"])
    gl.paint_wood(at, R["deck"], WOOD_GREY, cracks=12, crack_glow=0.12, joint_glow=0.025, worn=0.35)
    gl.paint_wood(at, R["mast"], WOOD_MID, cracks=6, crack_glow=0.3, vertical=True)
    gl.paint_wood(at, R["dark_wood"], WOOD_DARK, cracks=4, crack_glow=0.15)
    gl.paint_rope(at, R["rope"])
    gl.paint_glass(at, R["lantern"])
    gl.paint_metal(at, R["gold"], VERDIGRIS, patina=0.4)
    gl.paint_metal(at, R["iron"], IRON, patina=0.25)
    gl.paint_wood(at, R["end_grain"], WOOD_MID, cracks=2, crack_glow=0.0)
    gl.paint_cloth_roll(at, R["cloth_roll"])
    paint_grating(at, R["grating"])
    gl.paint_cloth_roll(at, R["canvas"])
    ok = gl.only(maps, ["sail"])
    sl = at.sl(R["sail_main"])
    h, w = R["sail_main"][3], R["sail_main"][2]
    tears = [(0.36, 0.4, 0.075, 0.1, 0.3), (0.63, 0.63, 0.1, 0.065, -0.4), (0.3, 0.78, 0.06, 0.075, 0.0),
             (0.76, 0.3, 0.05, 0.09, 0.6), (0.52, 0.47, 0.013, 0.15, 0.8)]
    gl.paint_ghost_sail(at, R["sail_main"], ok[sl], rng, tears, foot_rag=7, leech_rag=14, keep_head=4, keep_luff=4,
                        emblem=emblem_rune(h, w, "othala", 26))
    sl = at.sl(R["sail_jib"])
    tears = [(0.42, 0.3, 0.07, 0.085, 0.3), (0.3, 0.14, 0.05, 0.05, 0.0), (0.56, 0.5, 0.035, 0.07, 0.5)]
    gl.paint_ghost_sail(at, R["sail_jib"], ok[sl], rng, tears, foot_rag=9, keep_head=3)
    fallback(at)
    icon = ghost_icon(gl.load_rgba(os.path.join(TEX, "item/trade_sloop.png")), sail_rows=(1, 10), seed=11)
    return dict(name="ghost_sloop", orig_name="trade_sloop", at=at, maps=maps, model=model,
                sail_ok=ok, hole_ok=ok, icon=icon, notes={})


def fallback(at):
    """Texels of the original outside every region (should be none): dark ghost wood, same alpha."""
    left = (at.orig[..., 3] > 0) & ~at.painted
    if left.any():
        L = 0.299 * at.orig[..., 0] + 0.587 * at.orig[..., 1] + 0.114 * at.orig[..., 2]
        col = ramp(WOOD_MID, L / 255)
        at.out[..., :3][left] = col[left]
        at.out[..., 3][left] = at.orig[..., 3][left]
    at.fallback_texels = int(left.sum())


# ---------------------------------------------------------------- item icons


def ghost_icon(src, sail_rows, seed):
    """16x16 icon from the original one: every colour family repainted (red/blue paint -> spectral teal,
    brown wood -> dark ghost wood, pale cloth -> ghost cloth), two rents in the sail, an ectoplasm run on
    the hull and a cyan eye/lantern spark. Alpha stays 0/255."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(src)
    r, g, b, a = (src[..., i] for i in range(4))
    vis = a > 0
    L = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    reddish = (r > g + 50) & (r > b + 50)
    blue = (b > r + 40)
    pale = (L > 0.72)
    col = ramp(WOOD_DARK, 0.2 + 0.9 * L)
    col[reddish] = ramp(SPECTRAL_TEAL, 0.35 + 0.8 * L)[reddish]
    col[blue] = ramp(SPECTRAL_BLUE, 0.5 + 0.6 * L)[blue]
    col[pale] = ramp(CLOTH, 0.5 + 0.5 * L)[pale]
    out[..., :3] = col
    out[..., 3] = np.where(vis, 255, 0)
    # cloth texels inside the sail rows: torn
    y0, y1 = sail_rows
    sail = np.zeros_like(vis)
    sail[y0:y1] = (vis & (pale | reddish))[y0:y1]
    ys, xs = np.nonzero(sail)
    if len(ys) > 6:
        for k in rng.choice(len(ys), 2, replace=False):
            out[ys[k], xs[k]] = 0
    # ectoplasm run on the hull: the lowest visible row's brightest column
    hull = vis.copy()
    hull[:11] = False
    hy, hx = np.nonzero(hull)
    if len(hy):
        x = int(np.median(hx)) + 2
        for y in range(11, 15):
            if out[y, x, 3] > 0:
                out[y, x, :3] = mix(out[y, x, :3], gl.ECTO, 0.75)
                break
    # spectral spark at the masthead
    ty, tx = np.nonzero(vis)
    top = np.argmin(ty)
    out[ty[top], tx[top], :3] = gl.GLOW_CYAN
    return out


# ---------------------------------------------------------------- checks


def check(ship):
    at = ship["at"]
    maps = ship["maps"]
    used = np.zeros((at.H, at.W), bool)
    for m in maps.values():
        used |= m
    a0 = at.orig[..., 3]
    a1 = at.out[..., 3]
    ga = at.glow[..., 3]
    res = {}
    res["size"] = (at.out.shape == at.orig.shape)
    partial = (a1 > 0) & (a1 < 255)
    res["partial_outside_sails"] = int((partial & ~ship["sail_ok"]).sum())
    res["partial_range"] = (int(a1[partial].min()), int(a1[partial].max())) if partial.any() else None
    new_holes = (a0 > 0) & (a1 == 0)
    res["holes_outside_sails_flags"] = int((new_holes & ~ship["hole_ok"]).sum())
    res["alpha_changed_on_solid"] = int((used & ~ship["hole_ok"] & (a1 != a0)).sum())
    res["uncovered_uv_texels"] = int((used & (a0 > 0) & ~at.painted).sum())
    res["used_texels_without_alpha_in_orig"] = int((used & (a0 == 0)).sum())
    res["glow_on_holes"] = int(((ga > 0) & (a1 == 0)).sum())
    res["glow_rgb_where_alpha0"] = int(((ga == 0) & (at.glow[..., :3].sum(-1) > 0)).sum())
    opaque_used = used & (a1 > 0)
    res["opaque_used_texels"] = int(opaque_used.sum())
    res["emissive_texels"] = int(((ga > 0) & used).sum())
    res["emissive_pct"] = 100.0 * res["emissive_texels"] / max(1, res["opaque_used_texels"])
    res["emissive_pct_all"] = 100.0 * int((ga > 0).sum()) / max(1, int((a1 > 0).sum()))
    res["translucent_texels"] = int((partial & used).sum())
    res["translucent_pct"] = 100.0 * res["translucent_texels"] / max(1, res["opaque_used_texels"])
    res["hole_texels"] = int((new_holes & used).sum())
    res["hole_pct_of_sail"] = 100.0 * res["hole_texels"] / max(1, int((ship["hole_ok"] & (a0 > 0)).sum()))
    res["fallback_texels"] = at.fallback_texels
    ia = ship["icon"][..., 3]
    res["icon_alpha_binary"] = bool(np.isin(ia, (0, 255)).all())
    ok = (res["size"] and res["partial_outside_sails"] == 0 and res["holes_outside_sails_flags"] == 0
          and res["alpha_changed_on_solid"] == 0 and res["uncovered_uv_texels"] == 0 and res["glow_on_holes"] == 0
          and res["glow_rgb_where_alpha0"] == 0 and res["emissive_pct"] <= 12.0 and res["icon_alpha_binary"]
          and (res["partial_range"] is None or (res["partial_range"][0] >= 90 and res["partial_range"][1] <= 200)))
    res["OK"] = ok
    return res


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    preview = "--preview" in sys.argv
    out_dir = None
    for a in sys.argv[1:]:
        if a.startswith("--out="):
            out_dir = a[6:]
    originals = [os.path.join(TEX, p) for p in ("entity/medieval_galley.png", "entity/trade_sloop.png",
                                                "item/medieval_galley.png", "item/trade_sloop.png")]
    originals += [os.path.join(MODELS, p) for p in ("medieval_galley.bbmodel", "trade_sloop.bbmodel")]
    before = {p: sha(p) for p in originals}
    ships = [build_viking(), build_sloop()]
    all_ok = True
    for s in ships:
        at = s["at"]
        gl.save_rgba(at.out, os.path.join(TEX, "entity", s["name"] + ".png"))
        gl.save_rgba(at.glow, os.path.join(TEX, "entity", s["name"] + "_glow.png"))
        gl.save_rgba(s["icon"], os.path.join(TEX, "item", s["name"] + ".png"))
        res = check(s)
        all_ok &= res["OK"]
        print("==", s["name"], "OK" if res["OK"] else "ECHEC")
        for k, v in res.items():
            print("   %-34s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v))
        for k, v in s["notes"].items():
            print("   %-34s %s" % (k, v))
    after = {p: sha(p) for p in originals}
    unchanged = before == after
    print("originaux inchanges:", unchanged)
    all_ok &= unchanged
    if preview:
        import ghost_preview
        ghost_preview.make_sheets(ships, out_dir)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
