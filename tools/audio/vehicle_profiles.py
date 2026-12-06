#!/usr/bin/env python3
"""Sound profiles of the piloted vehicles (1.42.0): assets/medievalships/vehicles/sounds/<id>.json.

Usage:  python3 tools/audio/vehicle_profiles.py      (rewrites the 16 profiles; deterministic)

The format is the one the client sound engine (client/vehicle/VehicleSounds) reads:

  {"include": [...], "cull_distance": n, "layers": [...], "impact": {"sound", "anchor", "min"}}

  layer: id, kind ("loop" | "random"), sound (an event "medievalships:vehicle.*", a vanilla "minecraft:*" event, or a
  token "@surface_step" / "@surface_step_heavy"), anchor, [spread [x, y, z]], [interval [min, max] ticks],
  [rate {curves}], volume {base, [jitter], curves}, [pitch {base, [jitter], curves}], [fade_ticks], [when {...}]

  curves: "speed" (|forward speed| / top speed), "turn" (|yaw rate| / 4 deg per tick), "accel" (smoothed change of
  speed, positive = speeding up; the curves below span -1..1 and stay flat at 1 around 0, so an engine that clamps
  accel to 0..1 only loses the slowing-down part), "rough" (roughness 0..1); points [x, y] linearly interpolated,
  multiplied together and with base.

What each situation of the user's table sounds like (every ship profile):
  immobile         lapping loop + rare creaks (rates scaled down at speed 0)
  slow             light creaks / squeaks ("grincements légers", max_speed 0.6)
  fast             wake, wind in the rigging, bow splashes, loud creaks (volume and rate curves on speed)
  turning          ropes, pulleys, rudder, deep strain of the structure (turn curves, min_turn on the rudder)
  speeding up      sails filling / engine shifting, loops rising with speed and accel ("accelerating": true layers)
  slowing down     structure settling, steam vented, oars braking ("accelerating": false layers, moving: true)
  collision        "impact" sound by size and material (light / medium / large wood, metal)
  rough sea        waves against the hull, splashes, creaks, chains ("rough" curves)

Caravans (1.42.0 gears: walk / trot / gallop): three wheel loops with their own character, cross-faded by speed bands
(when.min_speed / max_speed), gravel from the trot up, harder breathing at the gallop, lanterns that clink and rattle with
speed, turns and changes of speed. No hoof layer: the caravan code plays the steps at each animated hoof contact.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships", "vehicles", "sounds")


def S(name):
    return "medievalships:vehicle." + name


def curves(base=None, jitter=None, **kw):
    d = {}
    if base is not None:
        d["base"] = base
    if jitter is not None:
        d["jitter"] = jitter
    for k in ("speed", "turn", "accel", "rough"):
        if k in kw:
            d[k] = kw[k]
    return d


def loop(id, sound, anchor, volume, pitch=None, fade=20, when=None):
    l = {"id": id, "kind": "loop", "sound": sound, "anchor": anchor, "volume": volume}
    if pitch:
        l["pitch"] = pitch
    l["fade_ticks"] = fade
    if when:
        l["when"] = when
    return l


def rnd(id, sound, anchor, interval, volume, pitch=None, rate=None, spread=None, when=None):
    l = {"id": id, "kind": "random", "sound": sound, "anchor": anchor}
    if spread:
        l["spread"] = spread
    l["interval"] = interval
    if rate:
        l["rate"] = rate
    l["volume"] = volume
    if pitch:
        l["pitch"] = pitch
    if when:
        l["when"] = when
    return l


def when(min_speed=None, max_speed=None, min_turn=None, moving=None, accelerating=None):
    d = {}
    if min_speed is not None:
        d["min_speed"] = min_speed
    if max_speed is not None:
        d["max_speed"] = max_speed
    if min_turn is not None:
        d["min_turn"] = min_turn
    d["moving"] = moving
    d["accelerating"] = accelerating
    return d


ACCEL_UP = [[-1, 1], [0, 1], [1, 1.25]]
SPEEDING = when(moving=True, accelerating=True)
SLOWING = when(moving=True, accelerating=False)
ROUGH_WAVES = [[0, 0.35], [1, 3]]


# ------------------------------------------------------------------------------------------------ shared ship layers

def water_layers(pitch, lap_vol, wake_vol, wave_vol, splash_vol, bow_wake=None):
    ls = [
        loop("clapotis", S("water.lap_loop"), "waterline",
             curves(lap_vol, speed=[[0, 1], [0.6, 0.78], [1, 0.58]], rough=[[0, 1], [1, 1.7]]),
             curves(pitch, speed=[[0, 0.97], [1, 1.05]]), fade=20),
        loop("sillage", S("water.wake_loop"), "stern",
             curves(wake_vol, speed=[[0, 0], [0.1, 0.15], [0.6, 0.7], [1, 1]], rough=[[0, 1], [1, 1.3]]),
             curves(pitch, speed=[[0, 0.88], [1, 1.12]]), fade=20),
    ]
    if bow_wake:
        ls.append(loop("etrave", S("water.wake_loop"), "bow",
                       curves(bow_wake, speed=[[0, 0], [0.3, 0.2], [1, 1]], rough=[[0, 1], [1, 1.3]]),
                       curves(pitch * 1.1, speed=[[0, 0.9], [1, 1.1]]), fade=20))
    ls += [
        rnd("vagues", S("water.hull_wave"), "hull", [80, 200],
            curves(wave_vol, 0.2, rough=[[0, 0.8], [1, 1.4]]), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.8], [1, 1.5]], rough=ROUGH_WAVES), spread=[2.0, 0.0, 5.0]),
        rnd("eclaboussures", S("water.splash"), "bow", [50, 140],
            curves(splash_vol, 0.2, speed=[[0, 0.6], [1, 1.1]], rough=[[0, 1], [1, 1.3]]), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.1], [0.3, 0.35], [1, 1.2]], rough=[[0, 1], [1, 2.2]]), spread=[1.0, 0.2, 0.8]),
    ]
    return ls


def ship(cull, layers, impact, anchor="bow", minimum=0.1):
    return {"cull_distance": cull, "layers": layers, "impact": {"sound": S("impact." + impact), "anchor": anchor, "min": minimum}}


# ------------------------------------------------------------------------------------------------ ships

def navire_petit():
    ls = [
        loop("clapotis", S("water.lap_loop"), "waterline",
             curves(0.45, speed=[[0, 1], [0.5, 0.75], [1, 0.55]], rough=[[0, 1], [1, 1.8]]),
             curves(1.12, speed=[[0, 1], [1, 1.06]]), fade=20),
        loop("sillage", S("water.wake_loop"), "stern",
             curves(0.4, speed=[[0, 0], [0.15, 0.2], [0.6, 0.65], [1, 1]], rough=[[0, 1], [1, 1.3]]),
             curves(1.1, speed=[[0, 0.9], [1, 1.12]]), fade=15),
        rnd("rames", S("oar.stroke"), "hull", [24, 32],
            curves(0.55, 0.12, speed=[[0, 0.7], [1, 1.1]]), curves(1.0, 0.08),
            rate=curves(speed=[[0, 0.7], [0.5, 1], [1, 1.5]], accel=[[-1, 0.8], [0, 1], [1, 1.3]]),
            spread=[1.2, 0.2, 0.6], when=when(min_speed=0.04, moving=True)),
        rnd("tolets", S("oar.creak"), "hull", [60, 140],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.6], [1, 1.4]], turn=[[0, 1], [1, 1.8]]), spread=[1.2, 0.2, 0.4],
            when=when(min_speed=0.04, moving=True)),
        rnd("grincement", S("wood.creak_small"), "hull", [120, 320],
            curves(0.3, 0.2, rough=[[0, 1], [1, 1.3]]), curves(1.15, 0.12),
            rate=curves(speed=[[0, 0.5], [1, 1.3]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 2]]),
            spread=[0.8, 0.3, 1.5]),
        rnd("eclaboussures", S("water.splash"), "bow", [70, 180],
            curves(0.35, 0.2, speed=[[0, 0.6], [1, 1.1]], rough=[[0, 1], [1, 1.4]]), curves(1.15, 0.1),
            rate=curves(speed=[[0, 0.15], [0.4, 0.8], [1, 2.2]], rough=[[0, 1], [1, 2.5]]), spread=[0.6, 0.1, 0.4]),
        rnd("vagues", S("water.hull_wave"), "hull", [100, 240],
            curves(0.3, 0.2, rough=[[0, 0.8], [1, 1.5]]), curves(1.25, 0.1),
            rate=curves(speed=[[0, 1], [1, 1.4]], rough=ROUGH_WAVES), spread=[0.8, 0.0, 1.2]),
        rnd("virage", S("wood.creak_small"), "stern", [80, 160],
            curves(0.25, 0.15, turn=[[0, 0.8], [1, 1.2]]), curves(1.05, 0.1),
            rate=curves(turn=[[0.2, 0.5], [1, 2]]), spread=[0.5, 0.2, 0.5], when=when(min_turn=0.2)),
        rnd("freinage", S("oar.stroke"), "hull", [50, 100],
            curves(0.35, 0.15), curves(0.9, 0.08), spread=[1.2, 0.2, 0.6], when=SLOWING),
    ]
    return ship(32, ls, "wood_light", minimum=0.08)


def sail_rig_layers(pitch, wind, flutter, rope_vol, pulley_vol, flap_strong_vol, flap_light_vol, spread):
    sx, sy, sz = spread
    return [
        loop("vent", S("air.rigging_wind_loop"), "mast",
             curves(wind, speed=[[0, 0.25], [1, 1]], rough=[[0, 1], [1, 2]]),
             curves(pitch, speed=[[0, 0.92], [1, 1.1]], rough=[[0, 1], [1, 1.08]]), fade=30),
        loop("voiles", S("sail.flutter_loop"), "sail",
             curves(flutter, speed=[[0, 0.4], [0.3, 0.8], [1, 0.5]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 1.5]]),
             curves(pitch, speed=[[0, 0.95], [1, 1.08]]), fade=30),
        rnd("cordages", S("rope.tension"), "mast", [110, 260],
            curves(rope_vol, 0.15, turn=[[0, 1], [1, 1.25]]), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.2], [1, 1.1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 1.5]]),
            spread=[sx, sy, sz]),
        rnd("poulies", S("rope.pulley"), "mast", [200, 480],
            curves(pulley_vol, 0.2), curves(pitch, 0.12),
            rate=curves(speed=[[0, 0.3], [1, 1.1]], turn=[[0, 0.5], [1, 2.2]]), spread=[sx, sy, sz]),
        rnd("voiles_claquent", S("sail.flap_strong"), "sail", [140, 360],
            curves(flap_strong_vol, 0.15), curves(pitch * 1.05, 0.08),
            rate=curves(turn=[[0, 0.2], [1, 2.2]], rough=[[0, 1], [1, 2]]), spread=[sx * 0.6, sy, sz * 0.6]),
        rnd("voiles_battent", S("sail.flap_light"), "sail", [200, 480],
            curves(flap_light_vol, 0.2), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.6], [0.4, 0.6], [1, 0.35]], rough=[[0, 1], [1, 2.5]]), spread=[sx * 0.6, sy, sz * 0.6]),
        rnd("voiles_gonflent", S("sail.flap_strong"), "sail", [100, 220],
            curves(flap_strong_vol, 0.1, accel=[[0, 0.8], [1, 1.2]]), curves(pitch * 0.95, 0.06),
            rate=curves(accel=[[-1, 0.5], [0, 0.5], [0.5, 1], [1, 1.4]]), spread=[sx * 0.6, sy, sz * 0.6], when=SPEEDING),
    ]


def navire_moyen():
    ls = water_layers(1.0, 0.45, 0.5, 0.4, 0.35)
    ls += sail_rig_layers(1.0, 0.3, 0.22, 0.4, 0.35, 0.4, 0.3, [2.0, 3.0, 4.0])
    ls += [
        rnd("bois", S("wood.creak_large"), "hull", [80, 240],
            curves(0.5, 0.15, turn=[[0, 1], [1, 1.2]]), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.4]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[2.0, 1.0, 5.0]),
        rnd("grincements_legers", S("wood.creak_small"), "hull", [100, 260],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 1], [0.4, 1.3], [1, 0.8]]), spread=[2.0, 1.0, 5.0],
            when=when(max_speed=0.6, moving=True)),
        rnd("coque", S("wood.hull_groan"), "hull", [200, 500],
            curves(0.4, 0.15), curves(1.1, 0.08),
            rate=curves(speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2.5]]),
            spread=[1.5, 0.5, 3.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [90, 200],
            curves(0.4, 0.15, turn=[[0, 0.8], [1, 1.2]]), curves(1.0, 0.1),
            rate=curves(turn=[[0.1, 0.5], [1, 1.6]]), when=when(min_turn=0.1)),
        rnd("detente", S("wood.creak_large"), "hull", [140, 300],
            curves(0.35, 0.15), curves(0.95, 0.08), spread=[2.0, 1.0, 5.0], when=SLOWING),
    ]
    return ship(56, ls, "wood_medium")


def navire_grand():
    ls = water_layers(0.85, 0.5, 0.55, 0.5, 0.4, bow_wake=0.35)
    ls += sail_rig_layers(0.88, 0.35, 0.25, 0.45, 0.35, 0.5, 0.3, [3.0, 4.0, 6.0])
    ls += [
        loop("structure", S("wood.strain_loop"), "hull",
             curves(0.5, speed=[[0, 0.6], [1, 1]], turn=[[0, 0.15], [0.2, 0.4], [1, 1]], rough=[[0, 1], [1, 1.6]]),
             curves(0.9, turn=[[0, 1], [1, 0.92]]), fade=40),
        rnd("craquements_profonds", S("wood.creak_deep"), "hull", [100, 300],
            curves(0.6, 0.15, turn=[[0, 1], [1, 1.2]]), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.4]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[3.0, 1.5, 8.0]),
        rnd("bois", S("wood.creak_large"), "hull", [90, 240],
            curves(0.45, 0.15), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.3]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 1.8]]),
            spread=[3.0, 1.5, 8.0]),
        rnd("grincements_legers", S("wood.creak_small"), "hull", [110, 280],
            curves(0.25, 0.2), curves(0.9, 0.12),
            rate=curves(speed=[[0, 1], [0.4, 1.3], [1, 0.8]]), spread=[3.0, 1.5, 8.0],
            when=when(max_speed=0.6, moving=True)),
        rnd("coque", S("wood.hull_groan"), "hull", [220, 520],
            curves(0.5, 0.15), curves(0.85, 0.08),
            rate=curves(speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2.5]]),
            spread=[2.0, 0.5, 6.0]),
        rnd("mats", S("wood.mast_creak"), "mast", [140, 360],
            curves(0.45, 0.15), curves(0.9, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.3]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[1.0, 4.0, 6.0]),
        rnd("chaines", S("chain.clank"), "bow", [400, 1000],
            curves(0.35, 0.15), curves(0.85, 0.1),
            rate=curves(turn=[[0, 1], [1, 1.5]], rough=[[0, 0.6], [1, 3]]), spread=[1.5, 1.0, 1.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [90, 200],
            curves(0.45, 0.15, turn=[[0, 0.8], [1, 1.2]]), curves(0.8, 0.08),
            rate=curves(turn=[[0.1, 0.5], [1, 1.6]]), when=when(min_turn=0.1)),
        rnd("detente", S("wood.creak_deep"), "hull", [140, 300],
            curves(0.4, 0.15), curves(0.8, 0.08), spread=[3.0, 1.5, 8.0], when=SLOWING),
    ]
    return ship(80, ls, "wood_large")


def steam_layers(pitch, engine, piston, gears, exhaust_vol, clank_vol, whistle_interval, small=False):
    return [
        loop("machine", S("steam.engine_loop"), "engine",
             curves(engine, speed=[[0, 0.65], [1, 1]], accel=[[-1, 0.85], [0, 1], [1, 1.2]]),
             curves(pitch, speed=[[0, 0.85], [1, 1.15]], accel=[[-1, 0.95], [0, 1], [1, 1.04]]), fade=30),
        loop("pistons", S("steam.piston_loop"), "engine",
             curves(piston, speed=[[0, 0.15], [0.1, 0.5], [1, 1]], accel=[[-1, 1], [0, 1], [1, 1.2]]),
             curves(pitch, speed=[[0, 0.62], [1, 1.35]]), fade=20),
        loop("engrenages", S("steam.gears_loop"), "engine",
             curves(gears, speed=[[0, 0.3], [1, 0.9]]), curves(pitch, speed=[[0, 0.78], [1, 1.22]]), fade=20),
        rnd("echappement", S("steam.exhaust"), "chimney", [70, 150],
            curves(exhaust_vol, 0.15, accel=[[0, 1], [1, 1.3]]), curves(pitch * (1.15 if small else 1.0), 0.1),
            rate=curves(speed=[[0, 0.35], [1, 1.4]], accel=[[-1, 0.7], [0, 1], [1, 1.8]])),
        rnd("vapeur", S("steam.hiss"), "engine", [300, 800],
            curves(0.25 if not small else 0.18, 0.2), curves(pitch, 0.1), rate=curves(accel=[[-1, 1], [0, 1], [1, 1.8]])),
        rnd("cliquetis", S("steam.clank"), "engine", [120, 280],
            curves(clank_vol, 0.2), curves(pitch * (1.15 if small else 1.0), 0.12),
            rate=curves(speed=[[0, 0.4], [1, 1.5]], rough=[[0, 1], [1, 1.5]]), spread=[1.0, 0.5, 1.5]),
        rnd("sifflet", S("steam.whistle"), "chimney", whistle_interval,
            curves(0.45 if not small else 0.3, 0.1), curves(pitch * (1.5 if small else 1.0), 0.04)),
        rnd("changement_de_regime", S("steam.shift"), "engine", [100, 220],
            curves(0.35 if not small else 0.25, 0.1), curves(pitch * (1.2 if small else 1.0), 0.08),
            rate=curves(accel=[[-1, 0.4], [0, 0.4], [1, 1.6]]), when=SPEEDING),
        rnd("vapeur_relachee", S("steam.hiss"), "chimney", [140, 300],
            curves(0.3 if not small else 0.2, 0.15), curves(pitch * 0.9, 0.08), when=SLOWING),
    ]


def navire_vapeur():
    ls = water_layers(0.95, 0.4, 0.45, 0.4, 0.3)
    ls += steam_layers(1.0, 0.4, 0.4, 0.25, 0.35, 0.3, [3000, 7200])
    ls += [
        loop("roue_a_aubes", S("steam.paddle_wheel_loop"), "stern",
             curves(0.5, speed=[[0, 0], [0.08, 0.3], [1, 1]], rough=[[0, 1], [1, 1.2]]),
             curves(1.0, speed=[[0, 0.7], [1, 1.25]]), fade=20),
        rnd("regime_baisse", S("steam.shift"), "engine", [180, 360],
            curves(0.25, 0.1), curves(0.85, 0.08), when=SLOWING),
        rnd("bois", S("wood.creak_large"), "hull", [160, 400],
            curves(0.3, 0.15), curves(0.95, 0.1),
            rate=curves(speed=[[0, 0.4], [1, 1]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 2]]), spread=[2.0, 1.0, 5.0]),
        rnd("metal", S("metal.creak"), "hull", [150, 400],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.4], [1, 1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 1.8]]),
            spread=[2.0, 1.0, 5.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [90, 200],
            curves(0.35, 0.15, turn=[[0, 0.8], [1, 1.2]]), curves(0.95, 0.1),
            rate=curves(turn=[[0.1, 0.5], [1, 1.6]]), when=when(min_turn=0.1)),
    ]
    return ship(72, ls, "metal")


def navire_fantome():
    ls = [
        loop("clapotis", S("water.lap_loop"), "waterline",
             curves(0.3, speed=[[0, 1], [0.6, 0.8], [1, 0.6]], rough=[[0, 1], [1, 1.7]]),
             curves(0.85, speed=[[0, 0.97], [1, 1.03]]), fade=20),
        loop("sillage", S("water.wake_loop"), "stern",
             curves(0.3, speed=[[0, 0], [0.1, 0.15], [0.6, 0.7], [1, 1]], rough=[[0, 1], [1, 1.3]]),
             curves(0.8, speed=[[0, 0.9], [1, 1.1]]), fade=20),
        loop("ambiance", S("ghost.ambience_loop"), "hull",
             curves(0.35, speed=[[0, 1], [1, 1.15]], rough=[[0, 1], [1, 1.4]]), curves(1.0), fade=60),
        loop("voiles_en_lambeaux", S("sail.flutter_loop"), "sail",
             curves(0.12, speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 1.6]], rough=[[0, 1], [1, 1.5]]),
             curves(0.75, speed=[[0, 0.95], [1, 1.05]]), fade=40),
        rnd("bois_ancien", S("ghost.old_wood"), "hull", [90, 260],
            curves(0.45, 0.2), curves(0.9, 0.12),
            rate=curves(speed=[[0, 0.6], [1, 1.3]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 1.8]]),
            spread=[2.0, 1.0, 5.0]),
        rnd("grincements_inquietants", S("ghost.eerie_creak"), "hull", [300, 800],
            curves(0.35, 0.2), curves(0.9, 0.15),
            rate=curves(turn=[[0, 1], [1, 2.5]], rough=[[0, 1], [1, 1.5]]), spread=[2.0, 1.5, 5.0]),
        rnd("souffles", S("ghost.breath"), "sail", [400, 1100],
            curves(0.3, 0.2), curves(0.9, 0.15), rate=curves(rough=[[0, 1], [1, 1.5]]), spread=[3.0, 3.0, 6.0]),
        rnd("murmures", S("ghost.whisper"), "hull", [1600, 4000],
            curves(0.22, 0.1), curves(0.95, 0.12), spread=[6.0, 3.0, 10.0]),
        rnd("chaines", S("chain.rattle"), "bow", [500, 1300],
            curves(0.25, 0.2), curves(0.7, 0.1),
            rate=curves(turn=[[0, 1], [1, 1.5]], rough=[[0, 0.7], [1, 2.5]]), spread=[1.5, 1.0, 2.0]),
        rnd("cordages", S("rope.tension"), "mast", [160, 400],
            curves(0.28, 0.15), curves(0.8, 0.1),
            rate=curves(speed=[[0, 0.4], [1, 1.2]], turn=[[0, 1], [1, 3]]), spread=[2.0, 3.0, 4.0]),
        rnd("vagues", S("water.hull_wave"), "hull", [90, 220],
            curves(0.3, 0.2, rough=[[0, 0.8], [1, 1.4]]), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.8], [1, 1.4]], rough=ROUGH_WAVES), spread=[2.0, 0.0, 5.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [110, 240],
            curves(0.3, 0.15), curves(0.75, 0.08), rate=curves(turn=[[0.1, 0.5], [1, 1.5]]), when=when(min_turn=0.1)),
        rnd("soupir", S("ghost.breath"), "hull", [200, 400],
            curves(0.2, 0.15), curves(0.85, 0.1), spread=[3.0, 2.0, 6.0], when=SLOWING),
    ]
    return ship(48, ls, "wood_medium")


def airship_common(pitch, wind, spread):
    sx, sy, sz = spread
    return [
        loop("vent", S("air.rigging_wind_loop"), "mast",
             curves(wind, speed=[[0, 0.3], [1, 1]], rough=[[0, 1], [1, 2]]),
             curves(pitch, speed=[[0, 0.95], [1, 1.12]]), fade=30),
        rnd("cordages", S("rope.tension"), "mast", [120, 280],
            curves(0.4, 0.15, turn=[[0, 1], [1, 1.2]]), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 2]]), spread=[sx, sy, sz]),
        rnd("poulies", S("rope.pulley"), "mast", [180, 450],
            curves(0.3, 0.2), curves(pitch, 0.12), rate=curves(turn=[[0, 0.5], [1, 3]]), spread=[sx, sy, sz]),
        rnd("rafales", S("air.wind_gust"), "mast", [400, 1000],
            curves(0.35, 0.2), curves(pitch, 0.1),
            rate=curves(speed=[[0, 0.7], [1, 1.3]], rough=[[0, 0.5], [1, 3]]), spread=[sx * 1.5, sy, sz * 1.5]),
    ]


def dirigeable_vapeur():
    ls = [
        loop("helices", S("air.propeller_loop"), "engine",
             curves(0.4, speed=[[0, 0.35], [1, 1]], accel=[[-1, 0.85], [0, 1], [1, 1.15]]),
             curves(1.0, speed=[[0, 0.7], [1, 1.3]], accel=[[-1, 0.96], [0, 1], [1, 1.04]]), fade=30),
    ]
    ls += steam_layers(1.0, 0.32, 0.25, 0.2, 0.3, 0.28, [3600, 8400])
    ls += airship_common(1.0, 0.35, [3.0, 4.0, 5.0])
    ls += [
        rnd("nacelle", S("wood.creak_large"), "hull", [120, 320],
            curves(0.35, 0.15), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.6], [1, 1.2]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 2]]),
            spread=[2.0, 1.0, 4.0]),
        rnd("enveloppe", S("sail.flap_light"), "sail", [150, 400],
            curves(0.3, 0.2), curves(0.85, 0.1),
            rate=curves(turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 3]]), spread=[2.0, 2.0, 4.0]),
    ]
    return ship(72, ls, "metal")


def dirigeable_cristal():
    ls = [
        loop("bourdonnement", S("magic.hum_loop"), "engine",
             curves(0.4, speed=[[0, 0.7], [1, 1]], accel=[[-1, 0.9], [0, 1], [1, 1.15]], rough=[[0, 1], [1, 1.1]]),
             curves(1.0, speed=[[0, 0.95], [1, 1.1]], accel=[[-1, 0.97], [0, 1], [1, 1.03]]), fade=30),
        loop("helices", S("air.propeller_loop"), "engine",
             curves(0.25, speed=[[0, 0.2], [1, 1]]), curves(1.0, speed=[[0, 0.75], [1, 1.25]]), fade=30),
        loop("voiles", S("sail.flutter_loop"), "sail",
             curves(0.15, speed=[[0, 0.4], [0.3, 0.8], [1, 0.5]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 1.5]]),
             curves(0.95), fade=30),
        loop("structure", S("wood.strain_loop"), "hull",
             curves(0.35, speed=[[0, 0.6], [1, 1]], turn=[[0, 0.15], [0.2, 0.4], [1, 1]], rough=[[0, 1], [1, 1.5]]),
             curves(0.95, turn=[[0, 1], [1, 0.93]]), fade=40),
    ]
    ls += airship_common(0.95, 0.35, [4.0, 4.0, 8.0])
    ls += [
        rnd("tintements", S("magic.chime"), "mast", [120, 280],
            curves(0.35, 0.2), curves(1.0, 0.15),
            rate=curves(speed=[[0, 0.6], [1, 1.4]], turn=[[0, 1], [1, 1.5]], rough=[[0, 1], [1, 2]]),
            spread=[5.0, 4.0, 10.0]),
        rnd("energie", S("magic.energy"), "engine", [200, 500],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.7], [1, 1.3]], accel=[[-1, 1], [0, 1], [1, 2.5]]), spread=[3.0, 1.0, 3.0]),
        rnd("bois", S("wood.creak_large"), "hull", [100, 260],
            curves(0.4, 0.15), curves(0.9, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.3]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[3.0, 1.5, 8.0]),
        rnd("coque", S("wood.hull_groan"), "hull", [240, 560],
            curves(0.35, 0.15), curves(0.9, 0.08),
            rate=curves(speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2.5]]),
            spread=[2.0, 0.5, 6.0]),
        rnd("voiles_claquent", S("sail.flap_strong"), "sail", [140, 360],
            curves(0.35, 0.15), curves(0.95, 0.08),
            rate=curves(turn=[[0, 0.4], [1, 3]], rough=[[0, 1], [1, 2]]), spread=[2.0, 4.0, 4.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [90, 200],
            curves(0.35, 0.15), curves(0.9, 0.1), rate=curves(turn=[[0.1, 0.5], [1, 1.6]]), when=when(min_turn=0.1)),
        rnd("elan", S("magic.pulse"), "engine", [100, 220],
            curves(0.3, 0.1), curves(1.0, 0.1), rate=curves(accel=[[-1, 0.6], [0, 0.6], [1, 1.8]]), when=SPEEDING),
        rnd("ralentissement", S("magic.energy"), "engine", [160, 320],
            curves(0.2, 0.15), curves(0.85, 0.08), when=SLOWING),
    ]
    return ship(80, ls, "wood_large")


def montgolfiere():
    ls = [
        loop("vent", S("air.rigging_wind_loop"), "mast",
             curves(0.22, speed=[[0, 0.4], [1, 1]], rough=[[0, 1], [1, 2]]), curves(1.1, speed=[[0, 0.95], [1, 1.08]]),
             fade=30),
        rnd("bruleur", S("air.burner"), "engine", [120, 300],
            curves(0.45, 0.1), curves(1.0, 0.06),
            rate=curves(speed=[[0, 1], [1, 1.3]], accel=[[-1, 0.6], [0, 1], [1, 2.5]])),
        rnd("nacelle", S("wood.creak_small"), "hull", [100, 240],
            curves(0.35, 0.2), curves(1.25, 0.12),
            rate=curves(speed=[[0, 0.45], [1, 1.1]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 2]]),
            spread=[0.8, 0.2, 0.8]),
        rnd("cordages", S("rope.tension"), "mast", [110, 300],
            curves(0.35, 0.15), curves(1.1, 0.1),
            rate=curves(speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 2]]), spread=[1.5, 2.0, 1.5]),
        rnd("enveloppe", S("sail.flap_light"), "sail", [160, 420],
            curves(0.3, 0.2), curves(0.8, 0.1),
            rate=curves(speed=[[0, 0.8], [1, 1.5]], turn=[[0, 1], [1, 1.6]], rough=[[0, 1], [1, 3]]),
            spread=[3.0, 3.0, 3.0]),
        rnd("rafales", S("air.wind_gust"), "sail", [400, 1000],
            curves(0.3, 0.2), curves(1.05, 0.1), rate=curves(rough=[[0, 0.5], [1, 3]]), spread=[4.0, 3.0, 4.0]),
        rnd("elan", S("rope.tension"), "mast", [100, 220],
            curves(0.3, 0.1), curves(1.05, 0.1), spread=[1.5, 2.0, 1.5], when=SPEEDING),
        rnd("ralentissement", S("sail.flap_light"), "sail", [160, 340],
            curves(0.25, 0.15), curves(0.75, 0.08), spread=[3.0, 3.0, 3.0], when=SLOWING),
    ]
    return ship(48, ls, "wood_light", anchor="hull", minimum=0.08)


def leviathan():
    ls = [
        loop("vent", S("air.rigging_wind_loop"), "mast",
             curves(0.4, speed=[[0, 0.3], [1, 1]], rough=[[0, 1], [1, 2]]), curves(0.8, speed=[[0, 0.95], [1, 1.08]]),
             fade=40),
        loop("structure", S("wood.strain_loop"), "hull",
             curves(0.55, speed=[[0, 0.6], [1, 1]], turn=[[0, 0.2], [0.2, 0.45], [1, 1]], rough=[[0, 1], [1, 1.6]]),
             curves(0.85, turn=[[0, 1], [1, 0.92]]), fade=40),
        loop("engrenages", S("steam.gears_loop"), "engine",
             curves(0.12, speed=[[0, 0.4], [1, 1]]), curves(0.7, speed=[[0, 0.85], [1, 1.15]]), fade=30),
        rnd("craquements_profonds", S("wood.creak_deep"), "hull", [90, 260],
            curves(0.6, 0.15, turn=[[0, 1], [1, 1.2]]), curves(0.8, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.4]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[5.0, 3.0, 14.0]),
        rnd("coque", S("wood.hull_groan"), "hull", [200, 480],
            curves(0.5, 0.15), curves(0.8, 0.08),
            rate=curves(speed=[[0, 0.5], [1, 1]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2.5]]),
            spread=[4.0, 2.0, 12.0]),
        rnd("mat", S("wood.mast_creak"), "mast", [160, 380],
            curves(0.4, 0.15), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.3], [1, 1.3]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 2]]),
            spread=[1.0, 6.0, 6.0]),
        rnd("cordages", S("rope.tension"), "mast", [110, 260],
            curves(0.45, 0.15, turn=[[0, 1], [1, 1.25]]), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.2], [1, 1.1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 1.5]]),
            spread=[5.0, 6.0, 10.0]),
        rnd("poulies", S("rope.pulley"), "mast", [180, 450],
            curves(0.3, 0.2), curves(0.85, 0.12), rate=curves(turn=[[0, 0.5], [1, 3]]), spread=[5.0, 6.0, 10.0]),
        rnd("chaines", S("chain.clank"), "hull", [400, 1000],
            curves(0.35, 0.15), curves(0.8, 0.1),
            rate=curves(turn=[[0, 1], [1, 1.5]], rough=[[0, 0.6], [1, 3]]), spread=[4.0, 3.0, 8.0]),
        rnd("ailerons", S("sail.flap_strong"), "stern", [140, 360],
            curves(0.4, 0.15), curves(0.75, 0.08),
            rate=curves(turn=[[0, 0.5], [1, 3]], rough=[[0, 1], [1, 2]]), spread=[4.0, 4.0, 3.0]),
        rnd("souffle", S("creature.breath"), "hull", [500, 1400],
            curves(0.4, 0.15), curves(0.9, 0.1),
            rate=curves(speed=[[0, 0.8], [1, 1.3]], rough=[[0, 1], [1, 1.5]]), spread=[6.0, 4.0, 14.0]),
        rnd("plainte", S("creature.groan"), "hull", [3600, 9000],
            curves(0.3, 0.1), curves(0.9, 0.1), spread=[8.0, 6.0, 20.0]),
        rnd("rafales", S("air.wind_gust"), "mast", [300, 800],
            curves(0.35, 0.2), curves(0.85, 0.1),
            rate=curves(speed=[[0, 0.7], [1, 1.3]], rough=[[0, 0.5], [1, 3]]), spread=[8.0, 6.0, 15.0]),
        rnd("gouvernail", S("wood.rudder"), "rudder", [90, 200],
            curves(0.4, 0.15), curves(0.75, 0.08), rate=curves(turn=[[0.1, 0.5], [1, 1.6]]), when=when(min_turn=0.1)),
        rnd("elan", S("creature.breath"), "hull", [200, 400],
            curves(0.3, 0.1), curves(0.85, 0.1), spread=[6.0, 4.0, 14.0], when=SPEEDING),
        rnd("detente", S("wood.creak_deep"), "hull", [140, 300],
            curves(0.4, 0.15), curves(0.75, 0.08), spread=[5.0, 3.0, 14.0], when=SLOWING),
    ]
    return ship(112, ls, "wood_large")


def nautilus():
    ls = [
        loop("machine", S("steam.engine_loop"), "engine",
             curves(0.4, speed=[[0, 0.6], [1, 1]], accel=[[-1, 0.85], [0, 1], [1, 1.2]]),
             curves(0.8, speed=[[0, 0.85], [1, 1.15]], accel=[[-1, 0.95], [0, 1], [1, 1.04]]), fade=30),
        loop("pistons", S("steam.piston_loop"), "engine",
             curves(0.25, speed=[[0, 0.1], [0.1, 0.4], [1, 1]]), curves(0.8, speed=[[0, 0.65], [1, 1.3]]), fade=20),
        loop("engrenages", S("steam.gears_loop"), "engine",
             curves(0.15, speed=[[0, 0.3], [1, 0.9]]), curves(0.85, speed=[[0, 0.8], [1, 1.2]]), fade=20),
        loop("clapotis", S("water.lap_loop"), "waterline",
             curves(0.3, speed=[[0, 1], [0.6, 0.8], [1, 0.6]], rough=[[0, 1], [1, 1.7]]),
             curves(0.9, speed=[[0, 0.97], [1, 1.04]]), fade=20),
        loop("sillage", S("water.wake_loop"), "stern",
             curves(0.45, speed=[[0, 0], [0.1, 0.15], [0.6, 0.7], [1, 1]], rough=[[0, 1], [1, 1.3]]),
             curves(0.85, speed=[[0, 0.88], [1, 1.12]]), fade=20),
        rnd("pression", S("metal.pressure_groan"), "hull", [200, 600],
            curves(0.45, 0.15), curves(0.9, 0.1),
            rate=curves(speed=[[0, 0.7], [1, 1.2]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 2]]),
            spread=[2.0, 1.0, 8.0]),
        rnd("metal", S("metal.creak"), "hull", [160, 380],
            curves(0.35, 0.2), curves(1.0, 0.12),
            rate=curves(turn=[[0, 1], [1, 2.5]], rough=[[0, 1], [1, 1.8]]), spread=[2.0, 1.0, 8.0]),
        rnd("bulles", S("water.bubbles"), "stern", [90, 220],
            curves(0.35, 0.2), curves(1.0, 0.15),
            rate=curves(speed=[[0, 0.3], [1, 2]], accel=[[-1, 1], [0, 1], [1, 1.5]]), spread=[1.0, 1.0, 2.0]),
        rnd("ballasts", S("steam.hiss"), "engine", [400, 1000],
            curves(0.2, 0.15), curves(0.85, 0.1)),
        rnd("cliquetis", S("steam.clank"), "engine", [140, 320],
            curves(0.25, 0.2), curves(0.9, 0.12), rate=curves(speed=[[0, 0.4], [1, 1.5]]), spread=[1.0, 0.5, 1.5]),
        rnd("vagues", S("water.hull_wave"), "hull", [90, 220],
            curves(0.35, 0.2, rough=[[0, 0.8], [1, 1.4]]), curves(0.9, 0.1),
            rate=curves(speed=[[0, 0.8], [1, 1.4]], rough=ROUGH_WAVES), spread=[2.0, 0.0, 6.0]),
        rnd("changement_de_regime", S("steam.shift"), "engine", [100, 220],
            curves(0.3, 0.1), curves(0.85, 0.08), rate=curves(accel=[[-1, 0.4], [0, 0.4], [1, 1.6]]), when=SPEEDING),
        rnd("ralentissement", S("water.bubbles"), "stern", [100, 220],
            curves(0.3, 0.15), curves(0.85, 0.1), spread=[1.0, 1.0, 2.0], when=SLOWING),
        rnd("gouvernail", S("metal.creak"), "rudder", [100, 220],
            curves(0.3, 0.15), curves(0.85, 0.1), rate=curves(turn=[[0.1, 0.5], [1, 1.5]]), when=when(min_turn=0.1)),
    ]
    return ship(64, ls, "metal")


# ------------------------------------------------------------------------------------------------ caravans

MOVING = when(min_speed=0.03, moving=True)
# The gears of the caravans (1.42.0): speed is |forward speed| / topSpeed (0.26 b/t), so walk (~0.09 b/t) ~ 0.35, trot
# (~0.17) ~ 0.65, gallop (0.26) = 1, slow reverse in the walk band. The bands overlap a little: the loops cross-fade (their
# fade_ticks) while the caravan changes gear.
WALK = dict(max_speed=0.48)
TROT = dict(min_speed=0.42, max_speed=0.82)
GALLOP = dict(min_speed=0.78)
# a hanging lantern swings when the caravan speeds up or brakes (and in turns): the pendulum is excited, then damped
SWING = [[-1, 1.8], [-0.2, 1], [0.2, 1], [1, 1.8]]


def caravane_base():
    """No hoof layer: since 1.42.0 the caravan code plays @surface_step at each animated hoof contact (no doubled steps)."""
    ls = [
        # rolling: three loops with their own character (walk: slow creaking wheels; trot: steady rumble and thumps;
        # gallop: dense rumble, gravel spray, clattering body), cross-faded by speed bands
        loop("roues_pas", S("caravan.wheels_slow_loop"), "wheels_rear",
             curves(0.42, speed=[[0, 0.55], [0.15, 0.8], [0.35, 1], [0.48, 1.05]], rough=[[0, 1], [1, 1.4]]),
             curves(1.0, speed=[[0, 0.85], [0.35, 1.0], [0.48, 1.08]]), fade=12, when=when(moving=True, **WALK)),
        loop("roues_trot", S("caravan.wheels_medium_loop"), "wheels_rear",
             curves(0.5, speed=[[0.42, 0.85], [0.65, 1], [0.82, 1.08]], rough=[[0, 1], [1, 1.4]]),
             curves(1.0, speed=[[0.42, 0.9], [0.65, 1.0], [0.82, 1.08]]), fade=12, when=when(moving=True, **TROT)),
        loop("roues_galop", S("caravan.wheels_fast_loop"), "wheels_rear",
             curves(0.6, speed=[[0.78, 0.85], [1, 1]], rough=[[0, 1], [1, 1.4]]),
             curves(1.0, speed=[[0.78, 0.94], [1, 1.04]]), fade=12, when=when(moving=True, **GALLOP)),
        rnd("roues_sol", "@surface_step_heavy", "wheels_front", [10, 16],
            curves(0.3, 0.2), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.6], [1, 2]], rough=[[0, 1], [1, 1.5]]), spread=[1.0, 0.0, 0.3], when=MOVING),
        rnd("gravier", S("caravan.gravel"), "wheels_front", [90, 200],
            curves(0.3, 0.2, speed=[[0.42, 0.75], [1, 1.1]], rough=[[0, 1], [1, 1.3]]), curves(1.0, 0.1, speed=[[0.42, 0.95], [1, 1.05]]),
            rate=curves(speed=[[0.42, 0.9], [1, 1.2]], rough=[[0, 1], [1, 1.5]]), spread=[1.0, 0.0, 1.5],
            when=when(min_speed=0.42, moving=True)),
        rnd("grincement_au_pas", S("wood.wheel_creak"), "wheels_rear", [100, 220],
            curves(0.35, 0.2), curves(0.88, 0.1), rate=curves(speed=[[0, 0.6], [0.35, 1]], turn=[[0, 1], [1, 1.6]]),
            spread=[1.0, 0.0, 0.5], when=when(moving=True, **WALK)),
        rnd("roues_grincent", S("wood.wheel_creak"), "wheels_rear", [140, 320],
            curves(0.3, 0.2), curves(1.0, 0.12, speed=[[0.42, 0.95], [1, 1.12]]),
            rate=curves(speed=[[0.42, 0.9], [0.65, 1.0], [1, 0.8]], turn=[[0, 1], [1, 1.8]]), spread=[1.0, 0.0, 0.5],
            when=when(min_speed=0.42, moving=True)),
        rnd("essieux", S("wood.axle_squeak"), "axle", [120, 280],
            curves(0.3, 0.2), curves(1.0, 0.12, speed=[[0, 0.9], [1, 1.15]]),
            rate=curves(speed=[[0, 0.4], [1, 1.1]], turn=[[0, 1], [1, 1.8]], rough=[[0, 1], [1, 1.5]]),
            spread=[0.8, 0.0, 1.5], when=MOVING),
        # the horse: calm breathing up to the trot, harder breathing and snorts at the gallop, a neigh now and then
        rnd("respiration", S("caravan.horse_breath"), "horse", [80, 160],
            curves(0.4, 0.15, speed=[[0, 0.8], [0.65, 1.0], [0.82, 1.1]]), curves(1.0, 0.08),
            rate=curves(speed=[[0, 0.6], [0.35, 0.75], [0.65, 1.0], [0.82, 1.1]]), when=when(max_speed=0.82)),
        rnd("souffle_galop", S("caravan.horse_snort"), "horse", [60, 110],
            curves(0.5, 0.15, speed=[[0.78, 0.8], [1, 1]]), curves(1.05, 0.08),
            rate=curves(speed=[[0.78, 0.85], [1, 1.0]], accel=[[-1, 1], [0, 1], [1, 1.3]]), when=when(moving=True, **GALLOP)),
        rnd("hennissement", S("caravan.horse_neigh"), "horse", [2000, 5000],
            curves(0.45, 0.1), curves(1.0, 0.06)),
        rnd("sangles", S("caravan.strap"), "horse", [110, 240],
            curves(0.35, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.5], [1, 1.1]], turn=[[0, 1], [1, 1.8]]), spread=[0.5, 0.3, 1.0], when=MOVING),
        rnd("harnais", S("caravan.harness_jingle"), "horse", [110, 260],
            curves(0.25, 0.2), curves(1.0, 0.1), rate=curves(speed=[[0, 0.4], [1, 1.1]]), spread=[0.4, 0.3, 0.6],
            when=MOVING),
        # lanterns: glass and iron knock, the small chain rattles, more with speed, turns and changes of speed; the
        # flame flutters very quietly (a little more with the draught of speed)
        rnd("lanterne_tinte", S("lantern.clink"), "lanterns", [100, 240],
            curves(0.28, 0.25, speed=[[0, 0.7], [1, 1.1]]), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.15], [0.35, 0.6], [0.65, 0.9], [1, 1.1]], turn=[[0, 1], [1, 2.0]], accel=SWING,
                        rough=[[0, 1], [1, 1.8]]),
            spread=[0.6, 0.2, 0.8]),
        rnd("lanterne_chaine", S("lantern.chain"), "lanterns", [120, 280],
            curves(0.25, 0.25, speed=[[0, 0.7], [1, 1.1]]), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.15], [0.35, 0.5], [0.65, 0.8], [1, 1.0]], turn=[[0, 1], [1, 2.2]], accel=SWING,
                        rough=[[0, 1], [1, 1.8]]),
            spread=[0.6, 0.2, 0.8]),
        rnd("lanterne_crochet", S("caravan.lantern"), "lanterns", [240, 520],
            curves(0.22, 0.2), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.2], [1, 0.8]], turn=[[0, 1], [1, 2.0]], accel=SWING), spread=[0.6, 0.2, 0.8],
            when=MOVING),
        loop("flamme", S("lantern.flame"), "lanterns",
             curves(0.16, speed=[[0, 1], [1, 1.5]], turn=[[0, 1], [1, 1.2]]), curves(1.0, speed=[[0, 1], [1, 1.08]]), fade=40),
        rnd("bagages", S("caravan.luggage"), "luggage", [140, 320],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.4], [0.65, 1.1], [1, 0.9]], rough=[[0, 1], [1, 2.2]]), spread=[0.6, 0.2, 0.8], when=MOVING),
        rnd("tissus", S("caravan.fabric"), "fabric", [160, 360],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.4], [0.65, 1.0], [1, 1.0]], rough=[[0, 1], [1, 1.8]]), spread=[0.8, 0.3, 1.5], when=MOVING),
        rnd("caisse", S("caravan.body_rattle"), "body", [120, 280],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.4], [0.65, 1.1], [1, 0.9]], rough=[[0, 1], [1, 2.2]]), spread=[0.8, 0.4, 1.5], when=MOVING),
        rnd("bois", S("wood.creak_small"), "body", [180, 400],
            curves(0.25, 0.2), curves(1.1, 0.12),
            rate=curves(speed=[[0, 0.4], [1, 1]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 1.8]]),
            spread=[0.8, 0.5, 1.5]),
        rnd("depart", S("caravan.strap"), "horse", [60, 140],
            curves(0.35, 0.15), curves(0.95, 0.1), rate=curves(accel=[[-1, 0.6], [0, 0.6], [1, 1.2]]),
            spread=[0.5, 0.3, 1.0], when=SPEEDING),
        rnd("arret", S("caravan.horse_breath"), "horse", [100, 200],
            curves(0.3, 0.15), curves(0.9, 0.08), when=SLOWING),
    ]
    return {"cull_distance": 40, "layers": ls, "impact": {"sound": S("impact.wood_light"), "anchor": "body", "min": 0.08}}
def caravan(extra, impact="wood_light"):
    return {"include": ["caravane_base"], "cull_distance": 40, "layers": extra,
            "impact": {"sound": S("impact." + impact), "anchor": "body", "min": 0.08}}


def caravane_bois():
    return caravan([])


def caravane_magique():
    return caravan([
        loop("bourdonnement", S("magic.hum_loop"), "crystals",
             curves(0.3, speed=[[0, 0.8], [1, 1.1]], accel=[[-1, 0.9], [0, 1], [1, 1.1]]),
             curves(1.15, speed=[[0, 0.97], [1, 1.05]]), fade=30),
        rnd("tintements", S("magic.chime"), "crystals", [120, 300],
            curves(0.3, 0.2), curves(1.0, 0.15),
            rate=curves(speed=[[0, 0.5], [1, 1.6]], rough=[[0, 1], [1, 2]]), spread=[0.6, 0.4, 0.8]),
        rnd("energie", S("magic.energy"), "crystals", [220, 600],
            curves(0.25, 0.2), curves(1.0, 0.1),
            rate=curves(speed=[[0, 0.6], [1, 1.3]], accel=[[-1, 1], [0, 1], [1, 2]]), spread=[0.6, 0.4, 0.8]),
        rnd("elan", S("magic.pulse"), "crystals", [120, 260],
            curves(0.25, 0.1), curves(1.1, 0.1), when=SPEEDING),
    ])


def caravane_vapeur():
    return caravan([
        loop("engrenages", S("steam.gears_loop"), "engine",
             curves(0.25, speed=[[0, 0.3], [1, 1]]), curves(1.0, speed=[[0, 0.8], [1, 1.25]]), fade=20),
        loop("pistons", S("steam.piston_loop"), "engine",
             curves(0.25, speed=[[0, 0.15], [0.1, 0.45], [1, 1]]), curves(1.0, speed=[[0, 0.65], [1, 1.35]]), fade=20),
        loop("machine", S("steam.engine_loop"), "engine",
             curves(0.2, speed=[[0, 0.6], [1, 1]]), curves(1.25, speed=[[0, 0.9], [1, 1.12]]), fade=30),
        rnd("echappements", S("steam.exhaust"), "chimney", [80, 180],
            curves(0.3, 0.15), curves(1.15, 0.1), rate=curves(speed=[[0, 0.5], [1, 1.3]], accel=[[-1, 0.7], [0, 1], [1, 1.8]])),
        rnd("grincements_metalliques", S("steam.clank"), "engine", [140, 320],
            curves(0.25, 0.2), curves(1.15, 0.12), rate=curves(speed=[[0, 0.4], [1, 1.5]], rough=[[0, 1], [1, 1.8]]),
            spread=[0.6, 0.4, 0.8]),
        rnd("metal", S("metal.creak"), "body", [180, 400],
            curves(0.25, 0.2), curves(1.2, 0.12),
            rate=curves(speed=[[0, 0.4], [1, 1]], turn=[[0, 1], [1, 2.2]], rough=[[0, 1], [1, 2]]),
            spread=[0.8, 0.4, 1.5]),
        rnd("vapeur", S("steam.hiss"), "chimney", [300, 800],
            curves(0.18, 0.15), curves(1.1, 0.1)),
        rnd("changement_de_regime", S("steam.shift"), "engine", [100, 220],
            curves(0.25, 0.1), curves(1.2, 0.08), rate=curves(accel=[[-1, 0.4], [0, 0.4], [1, 1.6]]), when=SPEEDING),
        rnd("sifflet", S("steam.whistle"), "chimney", [4800, 9600],
            curves(0.3, 0.1), curves(1.5, 0.05)),
    ], impact="metal")


def caravane_ruines():
    return caravan([
        loop("magie_turquoise", S("magic.hum_loop"), "crystals",
             curves(0.25, speed=[[0, 0.8], [1, 1.1]]), curves(0.85, speed=[[0, 0.97], [1, 1.04]]), fade=30),
        rnd("pulsation", S("magic.pulse"), "crystals", [200, 500],
            curves(0.25, 0.2), curves(1.1, 0.1), rate=curves(speed=[[0, 0.7], [1, 1.3]]), spread=[0.6, 0.4, 0.8]),
        rnd("tintements", S("magic.chime"), "crystals", [120, 320],
            curves(0.22, 0.2), curves(0.8, 0.12), rate=curves(speed=[[0, 0.5], [1, 1.5]], rough=[[0, 1], [1, 2]]),
            spread=[0.6, 0.4, 0.8]),
        rnd("pierre_racle", S("stone.grind"), "body", [160, 420],
            curves(0.3, 0.2), curves(1.0, 0.12),
            rate=curves(speed=[[0, 0.4], [1, 1.4]], turn=[[0, 1], [1, 2]], rough=[[0, 1], [1, 2]]),
            spread=[0.8, 0.4, 1.5], when=MOVING),
        rnd("pierres", S("stone.knock"), "luggage", [140, 320],
            curves(0.3, 0.2), curves(1.0, 0.12), rate=curves(speed=[[0, 0.4], [1, 1.5]], rough=[[0, 1], [1, 2.5]]),
            spread=[0.6, 0.3, 0.8], when=MOVING),
    ])


def caravane_dragon():
    return caravan([
        rnd("ossements", S("bone.rattle"), "roof", [130, 300],
            curves(0.3, 0.2), curves(1.0, 0.12), rate=curves(speed=[[0, 0.4], [1, 1.6]], rough=[[0, 1], [1, 2]]),
            spread=[0.6, 0.3, 1.0], when=MOVING),
        rnd("chaines", S("chain.rattle"), "luggage", [140, 320],
            curves(0.28, 0.2), curves(1.0, 0.1), rate=curves(speed=[[0, 0.4], [1, 1.5]], rough=[[0, 1], [1, 2]]),
            spread=[0.6, 0.3, 0.8], when=MOVING),
        rnd("lourde_chaine", S("chain.clank"), "body", [300, 700],
            curves(0.25, 0.15), curves(1.1, 0.1), rate=curves(turn=[[0, 1], [1, 1.6]], rough=[[0, 1], [1, 2.5]]),
            spread=[0.8, 0.4, 1.2], when=MOVING),
    ])


PROFILES = {
    "navire_petit": navire_petit, "navire_moyen": navire_moyen, "navire_grand": navire_grand,
    "navire_vapeur": navire_vapeur, "navire_fantome": navire_fantome, "dirigeable_vapeur": dirigeable_vapeur,
    "dirigeable_cristal": dirigeable_cristal, "montgolfiere": montgolfiere, "leviathan": leviathan,
    "nautilus": nautilus,
    "caravane_base": caravane_base, "caravane_bois": caravane_bois, "caravane_magique": caravane_magique,
    "caravane_vapeur": caravane_vapeur, "caravane_ruines": caravane_ruines, "caravane_dragon": caravane_dragon,
}


# ------------------------------------------------------------------------------------------------ writing

def compact(v):
    return json.dumps(v, ensure_ascii=False, separators=(", ", ": "))


def dump_profile(p):
    lines = ["{"]
    keys = [k for k in ("include", "cull_distance", "layers", "impact") if k in p]
    for i, k in enumerate(keys):
        end = "," if i < len(keys) - 1 else ""
        if k == "layers":
            if not p["layers"]:
                lines.append('  "layers": []' + end)
                continue
            lines.append('  "layers": [')
            for j, layer in enumerate(p["layers"]):
                items = list(layer.items())
                body = ",\n     ".join("%s: %s" % (json.dumps(a), compact(b)) for a, b in items)
                lines.append("    {" + body + "}" + ("," if j < len(p["layers"]) - 1 else ""))
            lines.append("  ]" + end)
        else:
            lines.append("  %s: %s%s" % (json.dumps(k), compact(p[k]), end))
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in PROFILES.items():
        p = fn()
        text = dump_profile(p)
        assert json.loads(text) == json.loads(json.dumps(p))
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
            f.write(text)
    others = sorted(f for f in os.listdir(OUT) if f.endswith(".json") and f[:-5] not in PROFILES)
    if others:
        print("other profiles left as they are: " + ", ".join(others))
    print("%d profiles written to %s" % (len(PROFILES), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()
