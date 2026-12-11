#!/usr/bin/env python3
"""Validator of the vehicle sounds and their profiles (1.42.0). No dependency beyond the standard library.

Usage:  python3 tools/audio/check_profiles.py        (exit 0 when everything is right, 1 otherwise)

Checks
  sounds.json   every "vehicle.*" event: a subtitle key present in fr_fr and en_us; every file it names exists under
                sounds/ as an Ogg Vorbis file, MONO, 22050 or 44100 Hz; every "type": "event" entry names one of our
                events or a known vanilla event; every Ogg file under sounds/vehicle is referenced (no orphan); the
                whole folder stays within the 8 MB budget.
  profiles      the 16 profiles exist and parse; only the keys of the format; cull_distance > 0; every layer has a
                unique id (includes resolved, recursively, without cycles), kind loop | random, a sound that is an
                event of sounds.json, a known vanilla event or a token (@surface_step, @surface_step_heavy), a known
                anchor (ship anchors for ships, caravan anchors for caravans), a volume with a base; curves are lists
                of [x, y] points with x increasing (0..1; accel -1..1) and y >= 0 (> 0 for rates: an interval is
                divided by the rate); random layers have interval [min, max] ticks (1 <= min <= max) and no
                fade_ticks, loops have fade_ticks and no interval / rate / spread; when only holds min_speed,
                max_speed, min_turn (0..1), moving and accelerating (true / false / null); the impact names an event.
  moderation    the loudest a layer can get (base x the largest point of each curve x (1 + jitter)) stays <= 1.0; the
                pitch stays inside Minecraft's 0.5..2.0; no random layer fires more often than every 3 ticks; the rare
                sounds (boiler whistle, neigh, whispers, the creature's call) keep long intervals.
  caravans      (1.42.0 addendum) the driver's events (played by the caravan code at a change of speed) exist with 4 to 6
                variants, the lantern, gravel and three wheel events exist; no caravan profile has a hoof layer (the
                caravan code plays @surface_step at each animated hoof contact: a random hoof layer would double the
                steps); the wheel loops are gated by speed bands that cover the whole range (walk / trot / gallop); the
                lanterns clink, rattle their chain and flutter (loop) at the "lanterns" anchor; the gravel only plays
                from the trot up; the horse breathes harder at the gallop.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships")
PROFILE_DIR = os.path.join(ASSETS, "vehicles", "sounds")
SOUND_DIR = os.path.join(ASSETS, "sounds", "vehicle")

REQUIRED = ["navire_petit", "navire_moyen", "navire_grand", "navire_vapeur", "navire_fantome", "dirigeable_vapeur",
            "dirigeable_cristal", "montgolfiere", "leviathan", "nautilus", "caravane_base", "caravane_bois",
            "caravane_magique", "caravane_vapeur", "caravane_ruines", "caravane_dragon"]
SHIP_ANCHORS = {"hull", "mast", "sail", "engine", "waterline", "rudder", "bow", "stern", "chimney"}
CARAVAN_ANCHORS = {"horse", "hooves", "wheels_front", "wheels_rear", "axle", "body", "roof", "lanterns", "luggage",
                   "fabric", "chimney", "crystals", "engine"}
TOKENS = {"@surface_step", "@surface_step_heavy"}
# vanilla events referenced by sounds.json or the profiles (all long-standing events of 1.21.x); add a name here only
# after checking it exists in the game's sound list
VANILLA = {"minecraft:entity.horse.breathe", "minecraft:entity.horse.ambient", "minecraft:entity.horse.gallop",
           "minecraft:entity.horse.step", "minecraft:entity.horse.step_wood", "minecraft:entity.boat.paddle_water",
           "minecraft:block.piston.extend", "minecraft:block.piston.contract"}
RARE = {"medievalships:vehicle.steam.whistle": 2400, "medievalships:vehicle.caravan.horse_neigh": 1200,
        "medievalships:vehicle.ghost.whisper": 1200, "medievalships:vehicle.creature.groan": 2400}
PROFILE_KEYS = {"include", "cull_distance", "layers", "impact"}
LAYER_KEYS = {"id", "kind", "sound", "anchor", "spread", "interval", "rate", "volume", "pitch", "fade_ticks", "when"}
CURVE_KEYS = {"speed", "turn", "accel", "rough"}
WHEN_KEYS = {"min_speed", "max_speed", "min_turn", "max_turn", "min_rough", "max_rough", "moving", "accelerating"}
BUDGET = 8 * 1024 * 1024
# events played by code rather than by a profile (no "used by no profile" warning): the driver's reactions and the
# horse's gallop (kept for the caravan code)
PLAYED_BY_CODE = {"vehicle.driver.click", "vehicle.driver.kiss", "vehicle.driver.rein_snap", "vehicle.driver.whistle",
                  "vehicle.driver.whoa", "vehicle.caravan.horse_gallop"}
# events the 1.42.0 addendum asks for, with the number of own variants allowed
REQUIRED_EVENTS = {"vehicle.driver.click": (4, 6), "vehicle.driver.kiss": (4, 6), "vehicle.driver.rein_snap": (4, 6),
                   "vehicle.driver.whistle": (4, 6), "vehicle.driver.whoa": (4, 6), "vehicle.lantern.clink": (3, 6),
                   "vehicle.lantern.chain": (3, 6), "vehicle.lantern.flame": (3, 6), "vehicle.caravan.gravel": (3, 6),
                   "vehicle.caravan.wheels_slow_loop": (3, 6), "vehicle.caravan.wheels_medium_loop": (3, 6),
                   "vehicle.caravan.wheels_fast_loop": (3, 6)}
# a caravan profile must not play hooves itself
HOOF_SOUNDS = {"@surface_step", "minecraft:entity.horse.gallop", "minecraft:entity.horse.step",
               "minecraft:entity.horse.step_wood", "medievalships:vehicle.caravan.horse_gallop"}

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def ogg_info(path):
    """(channels, sample rate) from the Vorbis identification header of the first Ogg page, or None."""
    with open(path, "rb") as f:
        head = f.read(512)
    if head[:4] != b"OggS":
        return None
    nseg = head[26]
    off = 27 + nseg
    pkt = head[off:off + 30]
    if pkt[:7] != b"\x01vorbis":
        return None
    channels = pkt[11]
    rate = struct.unpack("<I", pkt[12:16])[0]
    return channels, rate


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_curve(where, name, c, positive=False):
    lo = -1.0 if name == "accel" else 0.0
    if not isinstance(c, list) or not c:
        err("%s: curve %s must be a non-empty list of [x, y]" % (where, name))
        return None
    xs = []
    for p in c:
        if not (isinstance(p, list) and len(p) == 2 and is_num(p[0]) and is_num(p[1])):
            err("%s: curve %s: bad point %r" % (where, name, p))
            return None
        if not lo <= p[0] <= 1.0:
            err("%s: curve %s: x %r outside %g..1" % (where, name, p[0], lo))
        if p[1] < 0 or (positive and p[1] <= 0):
            err("%s: curve %s: y %r must be %s" % (where, name, p[1], "> 0" if positive else ">= 0"))
        xs.append(p[0])
    if any(b <= a for a, b in zip(xs, xs[1:])):
        err("%s: curve %s: x must increase" % (where, name))
    return (min(p[1] for p in c), max(p[1] for p in c))


def check_block(where, name, b, need_base, positive=False):
    """volume / pitch / rate object; returns (min product, max product) over its curves and jitter."""
    if not isinstance(b, dict):
        err("%s: %s must be an object" % (where, name))
        return None
    allowed = CURVE_KEYS | ({"base", "jitter"} if name != "rate" else set())
    for k in b:
        if k not in allowed:
            err("%s: %s: unknown key %r" % (where, name, k))
    if need_base and not is_num(b.get("base")):
        err("%s: %s needs a numeric base" % (where, name))
    base = b.get("base", 1.0) if is_num(b.get("base", 1.0)) else 1.0
    jit = b.get("jitter", 0.0)
    if not is_num(jit) or not 0 <= jit < 1:
        err("%s: %s: jitter must be in 0..1" % (where, name))
        jit = 0.0
    lo, hi = base * (1 - jit), base * (1 + jit)
    for k in CURVE_KEYS:
        if k in b:
            r = check_curve(where + " " + name, k, b[k], positive)
            if r:
                lo *= r[0]
                hi *= r[1]
    return lo, hi


def band(layer):
    w = layer.get("when") or {}
    lo = w.get("min_speed") if is_num(w.get("min_speed")) else 0.0
    hi = w.get("max_speed") if is_num(w.get("max_speed")) else 1.0
    return lo, hi


def check_caravan(where, layers):
    """The 1.42.0 caravan rules (see the module doc)."""
    def sound(l):
        return l.get("sound") if isinstance(l.get("sound"), str) else ""

    for l in layers:
        if l.get("kind") == "random" and (sound(l) in HOOF_SOUNDS or l.get("anchor") == "hooves"):
            err("%s layer %s: hoof steps are played by the caravan code at each hoof contact, no hoof layer in a profile"
                % (where, l.get("id")))
    wheels = [l for l in layers if l.get("kind") == "loop" and sound(l).startswith("medievalships:vehicle.caravan.wheels_")]
    bands = [band(l) for l in wheels]
    if len(set(sound(l) for l in wheels)) < 3:
        err(where + ": the wheels need three loops (walk, trot, gallop)")
    gaps = [x / 100.0 for x in range(3, 101) if not any(lo <= x / 100.0 <= hi for lo, hi in bands)]
    if gaps:
        err("%s: no wheel loop between speed %.2f and %.2f" % (where, gaps[0], gaps[-1]))
    for snd, kind in (("lantern.clink", "random"), ("lantern.chain", "random"), ("lantern.flame", "loop")):
        if not any(sound(l) == "medievalships:vehicle." + snd and l.get("kind") == kind and l.get("anchor") == "lanterns"
                   for l in layers):
            err("%s: needs a %s layer of vehicle.%s at the lanterns anchor" % (where, kind, snd))
    for l in layers:
        if sound(l) == "medievalships:vehicle.caravan.gravel" and band(l)[0] < 0.4:
            err("%s layer %s: the gravel crunches from the trot up (when.min_speed >= 0.4)" % (where, l.get("id")))
    if not any(sound(l) in ("medievalships:vehicle.caravan.horse_snort", "medievalships:vehicle.caravan.horse_breath",
                            "minecraft:entity.horse.breathe") and band(l)[0] >= 0.75 for l in layers):
        err(where + ": the horse should breathe harder at the gallop (a breath layer with when.min_speed >= 0.75)")


def resolve(name, profiles, seen=()):
    if name in seen:
        err("profile %s: include cycle %s" % (name, " > ".join(seen + (name,))))
        return []
    p = profiles.get(name)
    if p is None:
        err("include of an unknown profile %r" % name)
        return []
    layers = []
    for inc in p.get("include", []):
        layers += resolve(inc, profiles, seen + (name,))
    return layers + [(name, l) for l in p.get("layers", [])]


def main():
    sounds = load(os.path.join(ASSETS, "sounds.json"))
    langs = {l: load(os.path.join(ASSETS, "lang", l + ".json")) for l in ("fr_fr", "en_us")}
    ours = {"medievalships:" + k for k in sounds}
    referenced_files = set()

    # ---------------------------------------------------------------- sounds.json
    nfiles = 0
    own_count = {}
    for key, ev in sounds.items():
        if not key.startswith("vehicle."):
            continue
        sub = ev.get("subtitle")
        if sub != "subtitles.medievalships." + key:
            err("sounds.json %s: subtitle should be subtitles.medievalships.%s" % (key, key))
        for l, d in langs.items():
            if sub not in d:
                err("%s: missing subtitle %s" % (l, sub))
        entries = ev.get("sounds", [])
        if not entries:
            err("sounds.json %s: no sound" % key)
        own = 0
        for s in entries:
            s = {"name": s} if isinstance(s, str) else s
            name = s.get("name", "")
            if s.get("type") == "event":
                if name not in VANILLA and name not in ours:
                    err("sounds.json %s: unknown event %s" % (key, name))
                continue
            own += 1
            ns, path = name.split(":", 1) if ":" in name else ("minecraft", name)
            f = os.path.join(ROOT, "src", "main", "resources", "assets", ns, "sounds", path + ".ogg")
            referenced_files.add(os.path.normpath(f))
            if not os.path.isfile(f):
                err("sounds.json %s: missing file %s" % (key, os.path.relpath(f, ROOT)))
                continue
            nfiles += 1
            info = ogg_info(f)
            if info is None:
                err("%s: not an Ogg Vorbis file" % os.path.relpath(f, ROOT))
            else:
                if info[0] != 1:
                    err("%s: %d channels (mono needed for positional sound)" % (os.path.relpath(f, ROOT), info[0]))
                if info[1] not in (22050, 44100):
                    err("%s: %d Hz" % (os.path.relpath(f, ROOT), info[1]))
        if own and not 3 <= own <= 6:
            warnings.append("sounds.json %s: %d variants (3 to 6 expected)" % (key, own))
        own_count[key] = own
    total = 0
    for d, _, fs in os.walk(SOUND_DIR):
        for f in fs:
            p = os.path.normpath(os.path.join(d, f))
            total += os.path.getsize(p)
            if p not in referenced_files:
                err("orphan file %s (not in sounds.json)" % os.path.relpath(p, ROOT))
    if total > BUDGET:
        err("sounds/vehicle holds %.2f MB, over the 8 MB budget" % (total / 1048576.0))
    for key, (lo, hi) in REQUIRED_EVENTS.items():
        if key not in sounds:
            err("sounds.json: missing event %s" % key)
        elif not lo <= own_count.get(key, 0) <= hi:
            err("sounds.json %s: %d own variants (%d to %d expected)" % (key, own_count.get(key, 0), lo, hi))

    # ---------------------------------------------------------------- profiles
    profiles = {}
    for name in sorted(os.listdir(PROFILE_DIR)) if os.path.isdir(PROFILE_DIR) else []:
        if name.endswith(".json"):
            try:
                profiles[name[:-5]] = load(os.path.join(PROFILE_DIR, name))
            except ValueError as e:
                err("profile %s: invalid JSON (%s)" % (name, e))
    for r in REQUIRED:
        if r not in profiles:
            err("missing profile %s" % r)
    used = set()
    for pname, p in sorted(profiles.items()):
        where = "profile " + pname
        if not isinstance(p, dict):
            err(where + ": not an object")
            continue
        for k in p:
            if k not in PROFILE_KEYS:
                err("%s: unknown key %r" % (where, k))
        if not is_num(p.get("cull_distance")) or p["cull_distance"] <= 0:
            err(where + ": cull_distance must be a positive number")
        if not isinstance(p.get("layers"), list):
            err(where + ": layers must be a list")
            continue
        if not isinstance(p.get("include", []), list):
            err(where + ": include must be a list")
            continue
        resolved = resolve(pname, profiles)
        caravan = pname.startswith("caravane") or any(o.startswith("caravane") for o, _ in resolved)
        # 1.50.0 (équipe F) : les profils des montures sont terrestres (les ancres des caravanes, sans leurs règles propres)
        monture = pname.startswith("monture")
        anchors = CARAVAN_ANCHORS if caravan or monture else SHIP_ANCHORS
        ids = set()
        for owner, layer in resolved:
            lw = "%s layer %s" % (where, layer.get("id", "?") if isinstance(layer, dict) else "?")
            if owner != pname:
                lw += " (from %s)" % owner
            if not isinstance(layer, dict):
                err(lw + ": not an object")
                continue
            for k in layer:
                if k not in LAYER_KEYS:
                    err("%s: unknown key %r" % (lw, k))
            lid = layer.get("id")
            if not isinstance(lid, str) or not lid:
                err(lw + ": id needed")
            elif lid in ids:
                err(lw + ": duplicate id (includes resolved)")
            ids.add(lid)
            kind = layer.get("kind")
            if kind not in ("loop", "random"):
                err("%s: kind %r (loop or random)" % (lw, kind))
            snd = layer.get("sound")
            if not isinstance(snd, str):
                err(lw + ": sound needed")
            elif snd in TOKENS:
                if kind != "random":
                    err(lw + ": a surface token plays one-shots (kind random)")
            elif snd.startswith("minecraft:"):
                if snd not in VANILLA:
                    err("%s: unknown vanilla event %s" % (lw, snd))
            elif snd not in ours:
                err("%s: sound %s is not in sounds.json" % (lw, snd))
            else:
                used.add(snd)
            if layer.get("anchor") not in anchors:
                err("%s: anchor %r unknown for a %s" % (lw, layer.get("anchor"), "caravan" if caravan else "ship"))
            vol = check_block(lw, "volume", layer.get("volume"), True) if "volume" in layer else None
            if vol is None:
                err(lw + ": volume needed")
            elif vol[1] > 1.0 + 1e-9:
                err("%s: volume can reach %.2f (> 1.0)" % (lw, vol[1]))
            if "pitch" in layer:
                pit = check_block(lw, "pitch", layer["pitch"], True)
                if pit and (pit[0] < 0.5 - 1e-9 or pit[1] > 2.0 + 1e-9):
                    err("%s: pitch spans %.2f..%.2f (Minecraft clamps to 0.5..2.0)" % (lw, pit[0], pit[1]))
            if kind == "random":
                iv = layer.get("interval")
                if not (isinstance(iv, list) and len(iv) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in iv)
                        and 1 <= iv[0] <= iv[1]):
                    err("%s: interval must be [min, max] ticks with 1 <= min <= max" % lw)
                    iv = None
                rate = check_block(lw, "rate", layer["rate"], False, positive=True) if "rate" in layer else (1.0, 1.0)
                if iv and rate:
                    if iv[0] / rate[1] < 3:
                        err("%s: can fire every %.1f ticks (< 3)" % (lw, iv[0] / rate[1]))
                    if snd in RARE and iv[0] / rate[1] < RARE[snd]:
                        err("%s: a rare sound, its interval must stay >= %d ticks" % (lw, RARE[snd]))
                if "fade_ticks" in layer:
                    err(lw + ": fade_ticks belongs to loops")
                sp = layer.get("spread")
                if sp is not None and not (isinstance(sp, list) and len(sp) == 3 and all(is_num(v) and v >= 0 for v in sp)):
                    err(lw + ": spread must be [x, y, z] >= 0")
            elif kind == "loop":
                for k in ("interval", "rate", "spread"):
                    if k in layer:
                        err("%s: %s belongs to random layers" % (lw, k))
                ft = layer.get("fade_ticks")
                if not (isinstance(ft, int) and not isinstance(ft, bool) and ft >= 0):
                    err(lw + ": fade_ticks must be an integer >= 0")
            w = layer.get("when")
            if w is not None:
                if not isinstance(w, dict):
                    err(lw + ": when must be an object")
                else:
                    for k, v in w.items():
                        if k not in WHEN_KEYS:
                            err("%s: when: unknown key %r" % (lw, k))
                        elif k in ("moving", "accelerating"):
                            if v not in (True, False, None):
                                err("%s: when.%s must be true, false or null" % (lw, k))
                        elif not (is_num(v) and 0 <= v <= 1):
                            err("%s: when.%s must be in 0..1" % (lw, k))
                    if is_num(w.get("min_speed")) and is_num(w.get("max_speed")) and w["min_speed"] > w["max_speed"]:
                        err(lw + ": when.min_speed > max_speed")
        if caravan:
            check_caravan(where, [l for _, l in resolved if isinstance(l, dict)])
        imp = p.get("impact")
        if imp is not None:
            if not isinstance(imp, dict) or set(imp) - {"sound", "anchor", "min"}:
                err(where + ": impact must be {sound, anchor, min}")
            else:
                if imp.get("sound") not in ours and imp.get("sound") not in VANILLA:
                    err("%s: impact sound %r unknown" % (where, imp.get("sound")))
                else:
                    used.add(imp.get("sound"))
                if imp.get("anchor") not in anchors:
                    err("%s: impact anchor %r unknown" % (where, imp.get("anchor")))
                if not (is_num(imp.get("min")) and 0 <= imp["min"] <= 1):
                    err(where + ": impact.min must be in 0..1")
        else:
            warnings.append(where + ": no impact sound")
    for key in sounds:
        if key.startswith("vehicle.") and "medievalships:" + key not in used and key not in PLAYED_BY_CODE:
            warnings.append("event vehicle.%s is used by no profile" % key[len("vehicle."):])

    nev = sum(1 for k in sounds if k.startswith("vehicle."))
    print("%d vehicle events, %d Ogg files (%.2f MB), %d profiles" % (nev, nfiles, total / 1048576.0, len(profiles)))
    for w in warnings:
        print("warning: " + w)
    for e in errors:
        print("ERROR: " + e)
    print("OK" if not errors else "%d error(s)" % len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
